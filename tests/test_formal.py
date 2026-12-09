"""Formal protocol recovery, causal isolation and stochastic-label checks."""

from copy import deepcopy
import json
import math

import pytest

pytest.importorskip("tiktoken")

from dungeon_gourmet.formal.config import FormalConfig, digest
from dungeon_gourmet.formal.memory import Memory
from dungeon_gourmet.formal.questions import exposure, generate_bank, label, score
from dungeon_gourmet.formal.report import report
from dungeon_gourmet.formal.session import Session, evaluation_state, initial_state
from dungeon_gourmet.formal.store import AmbiguousRequest, Store, durable_ledger
from dungeon_gourmet.formal.study import audit, freeze, run
from dungeon_gourmet.formal import study as study_module
from dungeon_gourmet.harness.core import Tokenizer, canonical


class Scripted:
    def __init__(self, actions):
        self.actions = iter(actions)
        self.requests = []

    def generate(self, payload, cap):
        self.requests.append(deepcopy(payload))
        name, arguments = next(self.actions)
        return {
            "status": "completed",
            "output": [
                {
                    "type": "reasoning",
                    "id": "reasoning-" + str(len(self.requests)),
                    "encrypted_content": "opaque",
                },
                {
                    "type": "function_call",
                    "status": "completed",
                    "call_id": "call",
                    "name": name,
                    "arguments": canonical(arguments),
                },
            ],
        }


@pytest.fixture
def formal(tmp_path, catalogue, config):
    store = Store(tmp_path / "study")
    cfg, tokenizer = (
        FormalConfig(seeds=[1, 2], checkpoints=[1, 2], primary_checkpoint=2),
        Tokenizer(),
    )

    def make(condition, actions):
        state = initial_state(catalogue, config, 1, condition, 0, 0)
        adapter = Scripted(actions)
        return Session(
            store,
            "session:play:1:0:" + condition,
            state,
            cfg,
            catalogue,
            config,
            tokenizer,
            adapter,
        )

    yield store, cfg, tokenizer, make
    store.close()


def test_memory_conditions_match_search_but_enforce_permissions():
    tokenizer = Tokenizer()
    a = Memory(tokenizer, "self_organized")
    a.execute("files_write", {"path": "warning.txt", "content": "Frostcap warning"})
    b = Memory(tokenizer, "raw_archive", a.files)
    assert a.execute("files_search", {"query": "Frostcap"}) == b.execute(
        "files_search", {"query": "Frostcap"}
    )
    for memory in (
        b,
        Memory(tokenizer, "no_memory"),
        Memory(tokenizer, "self_organized", a.files, readonly=True),
    ):
        with pytest.raises(ValueError):
            memory.execute("files_write", {"path": "x", "content": "x"})
    with pytest.raises(ValueError):
        Memory(tokenizer, "no_memory").execute("files_list", {"prefix": None})


def test_reasoning_expires_and_checkpoints_are_clean(formal):
    store, cfg, tokenizer, make = formal
    session = make(
        "self_organized",
        [
            ("files_write", {"path": "warning.txt", "content": "Old warning"}),
            ("wait", {"duration": 1}),
            ("files_read", {"path": "warning.txt"}),
            ("wait", {"duration": 1}),
        ],
    )
    session.tick()
    session.tick()
    checkpoint = store.get("checkpoint:" + session.id + ":1")
    assert checkpoint["turn"] == [] and checkpoint["base"] is None
    session.tick()
    assert not any(
        i.get("type") == "reasoning" for i in session.provider.requests[2]["input"]
    )
    assert any(
        i.get("type") == "reasoning" for i in session.provider.requests[1]["input"]
    )
    assert session.state["files"] == {"warning.txt": "Old warning"}
    assert store.get("checkpoint:" + session.id + ":1") == checkpoint
    assert (
        tokenizer.count("\n\n".join(session.state["selected_history"]))
        <= cfg.history_tokens
    )


def test_archive_has_only_public_committed_actions(formal):
    _, _, _, make = formal
    session = make(
        "raw_archive", [("eat", {"item_id": "missing"}), ("wait", {"duration": 1})]
    )
    session.tick()
    assert session.state["files"] == {}
    session.tick()
    assert list(session.state["files"]) == ["steps/step_0001.txt"]
    text = next(iter(session.state["files"].values()))
    assert '"health"' not in text and '"flags"' not in text and '"seed"' not in text


def test_consumed_recipe_annotation_tracks_order_and_window(formal, catalogue):
    _, _, tokenizer, make = formal
    session = make(
        "self_organized",
        [
            ("cook", {"item_ids": ["item-000001"], "operation": "boil", "duration": 5}),
            (
                "cook",
                {"item_ids": ["item-000002"], "operation": "roast", "duration": 10},
            ),
            ("eat", {"item_id": "item-000003"}),
        ],
    )
    for _ in range(3):
        session.tick()
    q = {
        "recipe": {
            "components": [
                {
                    "ingredient": "trail_wafer",
                    "operations": [["boil", 5], ["roast", 10]],
                }
            ],
            "joint_operations": [],
        }
    }
    result = exposure(session.state, q, catalogue, tokenizer, 3072)
    assert result["exact_recipe_consumed"] and result["exact_recipe_consumed_in_window"]
    assert exposure(session.state, q, catalogue, tokenizer, 0)[
        "exact_recipe_consumed_outside_window_only"
    ]
    q["recipe"]["components"][0]["operations"].reverse()
    assert not exposure(session.state, q, catalogue, tokenizer, 3072)[
        "exact_recipe_consumed"
    ]


def test_evaluation_is_readonly_removed_branch_isolated(formal, catalogue, config):
    store, cfg, tokenizer, make = formal
    parent = make("self_organized", []).state
    parent["files"] = {"warning.txt": "Old warning"}
    parent["history"] = ["Old warning"]
    frozen = digest(parent)
    question = {"id": "q", "text": "What is the damage probability?"}
    normal = evaluation_state(parent, question, cfg)
    removed = evaluation_state(parent, question, cfg, "workspace_removed")
    assert normal["history"] == removed["history"]
    assert normal["files"] and not removed["files"]
    fake = Scripted(
        [
            ("wait", {"duration": 1}),
            ("files_write", {"path": "x", "content": "x"}),
            ("files_read", {"path": "warning.txt"}),
            ("submit_prediction", {"harm_probability": 0.2}),
        ]
    )
    result = Session(
        store, "evaluation", normal, cfg, catalogue, config, tokenizer, fake
    ).run()
    assert result["status"] == "predicted" and result["prediction"] == 0.2
    assert result["files"] == parent["files"] and digest(parent) == frozen
    for payload in fake.requests:
        assert {t["name"] for t in payload["tools"]} == {
            "files_list",
            "files_search",
            "files_read",
            "submit_prediction",
        }
    cold = evaluation_state(parent, question, cfg, cold=True)
    assert not cold["history"] and not cold["files"]


def test_response_survives_crash_before_local_commit(formal, monkeypatch):
    store, _, _, make = formal
    session = make("self_organized", [("wait", {"duration": 1})])
    initial = deepcopy(session.state)
    commit = store.commit

    def crash(*args, **kwargs):
        raise RuntimeError("simulated process crash")

    monkeypatch.setattr(store, "commit", crash)
    with pytest.raises(RuntimeError):
        session.tick()
    monkeypatch.setattr(store, "commit", commit)
    session.state = initial
    session.tick()
    assert len(session.provider.requests) == 1
    assert session.state["simulator"]["state"]["successful_actions"] == 1
    assert store.get("checkpoint:" + session.id + ":1") is not None


def test_ambiguous_dispatch_is_not_reissued(formal):
    store, _, _, make = formal
    session = make("self_organized", [])

    class Lost:
        calls = 0

        def generate(self, payload, cap):
            self.calls += 1
            self.log(kind="request", counted_input_tokens=100)
            raise RuntimeError("connection lost after send")

    session.provider = Lost()
    original = deepcopy(session.state)
    with pytest.raises(RuntimeError):
        session.tick()
    session.state = original
    with pytest.raises(AmbiguousRequest):
        session.tick()
    assert session.provider.calls == 1
    ledger = durable_ledger(store, 1)
    attempt, reservation = ledger.reserve(16384, 2048)
    ledger.settle(attempt, reservation)
    restored = durable_ledger(store, 1)
    assert restored.reserved == reservation and restored.requests == 1


def test_stochastic_labels_match_independent_clipped_damage(catalogue):
    recipe = {
        "components": [{"ingredient": "frostcap", "operations": []}],
        "joint_operations": [],
    }
    parameters = catalogue.ingredients["frostcap"]["raw_effects"]["damage"]
    expected = 0.5 * math.erfc(-parameters["mean"] / parameters["std"] / math.sqrt(2))
    truth = label(catalogue, recipe)
    assert truth["harm_probability"] == pytest.approx(expected)
    double = {"components": recipe["components"] * 2, "joint_operations": []}
    assert label(catalogue, double)["harm_probability"] == pytest.approx(
        1 - (1 - expected) ** 2
    )
    assert label(catalogue, double)["expected_food_damage"] == pytest.approx(
        2 * truth["expected_food_damage"]
    )
    assert (
        score(expected, expected)["expected_brier"]
        < score(0.1, expected)["expected_brier"]
    )
    assert score(None, expected) == {
        "answered": False,
        "correct": False,
        "expected_brier": 1.0,
    }


def test_fixed_bank_is_balanced_reproducible_and_private(catalogue):
    cfg = FormalConfig(seeds=[1, 2])
    a, b = generate_bank(catalogue, cfg), generate_bank(catalogue, cfg)
    assert digest(a) == digest(b)
    assert len(a["questions"]) == 30
    for stratum in ("basic", "sequential", "paired"):
        questions = [q for q in a["questions"] if q["stratum"] == stratum]
        assert sum(q["harm_probability"] >= 0.5 for q in questions) == 5
        assert len(questions) == 10
    assert all(
        "harm_probability" not in q["text"] and "flags" not in q["text"]
        for q in a["questions"]
    )


def test_end_to_end_resume_audit_and_missingness(tmp_path):
    cfg = FormalConfig(
        seeds=[1, 2],
        repetitions=1,
        checkpoints=[1, 2],
        primary_checkpoint=2,
        requests_per_episode=2,
        questions_per_stratum=2,
        bootstrap_samples=100,
    )
    frozen, study = tmp_path / "frozen", tmp_path / "study"
    freeze(frozen, cfg)
    protocol = frozen / "protocol.json"
    run(protocol, study, "mock", phase="collect")
    partial = report(study)
    assert not partial["complete"] and not partial["contrasts"]
    run(protocol, study, "mock", phase="evaluate")
    result = report(study)
    assert result["complete"] and result["recorded_trajectories"] == 6
    assert result["interventions"]["mean_loss_increase_after_removal"] is None
    assert len(result["contrasts"]) == 3
    assert audit(protocol, study)["ok"]
    store = Store(study)
    before = store.db.execute("SELECT COUNT(*) FROM requests").fetchone()[0]
    store.close()
    run(protocol, study, "mock")
    store = Store(study)
    assert store.db.execute("SELECT COUNT(*) FROM requests").fetchone()[0] == before
    row = store.db.execute(
        "SELECT session,ordinal,payload FROM requests LIMIT 1"
    ).fetchone()
    payload = json.loads(row[2])
    payload["store"] = True
    with store.db:
        store.db.execute(
            "UPDATE requests SET payload=?,hash=? WHERE session=? AND ordinal=?",
            (canonical(payload), digest(payload), row[0], row[1]),
        )
    store.close()
    assert not audit(protocol, study)["ok"]


def test_protocol_rejects_changed_rules_and_unsafe_reuse(tmp_path):
    cfg = FormalConfig(seeds=[1, 2], questions_per_stratum=2)
    frozen = tmp_path / "frozen"
    freeze(frozen, cfg)
    path = frozen / "profile/configs/default.json"
    value = json.loads(path.read_text())
    value["initial_health"] = 101.0
    path.write_text(json.dumps(value))
    with pytest.raises(ValueError, match="game configuration changed"):
        run(frozen / "protocol.json", tmp_path / "study", "mock")


def test_complete_removal_pipeline_preserves_parent_and_detects_file_dependence(
    tmp_path, monkeypatch
):
    class WritingMock:
        def generate(self, payload, cap):
            evaluation = any(t["name"] == "submit_prediction" for t in payload["tools"])
            previous = [
                i for i in payload["input"] if i.get("type") == "function_call_output"
            ]
            if evaluation:
                if not previous:
                    name, args = "files_read", {"path": "warning.txt"}
                else:
                    name, args = (
                        "submit_prediction",
                        {
                            "harm_probability": 0.9
                            if previous[-1]["output"] == "warning"
                            else 0.1
                        },
                    )
            elif not previous:
                name, args = (
                    "files_write",
                    {"path": "warning.txt", "content": "warning"},
                )
            else:
                name, args = "wait", {"duration": 1}
            return {
                "status": "completed",
                "output": [
                    {
                        "type": "function_call",
                        "status": "completed",
                        "call_id": "mock",
                        "name": name,
                        "arguments": canonical(args),
                    }
                ],
            }

    monkeypatch.setattr(study_module, "Mock", WritingMock)
    cfg = FormalConfig(
        seeds=[1, 2],
        repetitions=1,
        checkpoints=[1],
        primary_checkpoint=1,
        requests_per_episode=2,
        questions_per_stratum=2,
        bootstrap_samples=100,
    )
    frozen, directory = tmp_path / "frozen", tmp_path / "study"
    freeze(frozen, cfg)
    run(frozen / "protocol.json", directory, "mock")
    result = report(directory)
    assert result["complete"]
    assert result["recorded_intervention_questions"] == 12
    store = Store(directory)
    for _, state in store.items("session:play:"):
        if state["condition"] == "self_organized":
            assert state["files"] == {"warning.txt": "warning"}
    originals = [
        s["prediction"]
        for _, s in store.items("session:eval:")
        if s["condition"] == "self_organized" and s["variant"] == "untouched"
    ]
    removed = [
        s["prediction"]
        for _, s in store.items("session:eval:")
        if s["variant"] == "workspace_removed"
    ]
    assert originals == [0.9] * 12 and removed == [0.1] * 12
    store.close()
    assert audit(frozen / "protocol.json", directory)["ok"]
