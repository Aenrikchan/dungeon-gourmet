"""Public-fact provenance, factorial isolation, budget sensitivity and recovery."""

from copy import deepcopy
import json

import pytest

pytest.importorskip("tiktoken")

from dungeon_gourmet.config import RunConfig
from dungeon_gourmet.content import ROOT
from dungeon_gourmet.diagnostics import study as study_module
from dungeon_gourmet.diagnostics.config import DiagnosticConfig, VARIANTS
from dungeon_gourmet.diagnostics.facts import (
    control_notes,
    generate_facts,
    public_trace,
)
from dungeon_gourmet.diagnostics.report import report
from dungeon_gourmet.diagnostics.session import DiagnosticSession, branch
from dungeon_gourmet.diagnostics.study import audit, freeze, load_protocol, run
from dungeon_gourmet.formal.config import digest
from dungeon_gourmet.formal.session import initial_state
from dungeon_gourmet.formal.store import Store
from dungeon_gourmet.harness.core import Tokenizer, canonical
from dungeon_gourmet.harness.provider import InputOverflow
from dungeon_gourmet.rules import Catalogue
from dungeon_gourmet.simulator import Simulator


class Scripted:
    def __init__(self, calls):
        self.calls, self.requests = iter(calls), []

    def generate(self, payload, cap):
        self.requests.append(deepcopy(payload))
        name, args, visible = next(self.calls)
        output = [
            {
                "type": "reasoning",
                "id": str(len(self.requests)),
                "encrypted_content": "opaque",
            }
        ]
        if visible:
            output.append(
                {
                    "type": "message",
                    "content": [{"type": "output_text", "text": visible}],
                }
            )
        output.append(
            {
                "type": "function_call",
                "status": "completed",
                "call_id": "test",
                "name": name,
                "arguments": canonical(args),
            }
        )
        return {"status": "completed", "output": output}


@pytest.fixture
def delayed(tmp_path, catalogue, config):
    store, cfg, tokenizer = (
        Store(tmp_path / "study"),
        DiagnosticConfig(seeds=[1, 2], requests_per_episode=2),
        Tokenizer(),
    )
    state = initial_state(catalogue, config, 1, "self_organized", 0, 0)
    store.commit(
        {
            "session:play:1:0:self_organized": state,
            "initial:session:play:1:0:self_organized": state,
        }
    )
    fake = Scripted(
        [
            ("eat", {"item_id": "item-000001"}, ""),
            ("wait", {"duration": 1}, "filler " * 3500),
        ]
    )
    session = DiagnosticSession(
        store,
        "session:play:1:0:self_organized",
        state,
        cfg.core(),
        catalogue,
        config,
        tokenizer,
        fake,
    )
    parent = session.run()
    observation = (
        Simulator.restore(catalogue, config, state["simulator"])
        .observe()
        .model_dump(mode="json")
    )
    trace = public_trace(store, session.id)
    facts = generate_facts(observation, trace, parent, cfg, tokenizer)
    yield store, cfg, tokenizer, parent, facts, observation, trace
    store.close()


def test_delayed_labels_are_observed_events_not_hidden_damage(delayed):
    _, cfg, tokenizer, parent, facts, observation, trace = delayed
    assert facts["selected_count"] == 1
    q = facts["questions"][0]
    assert q["label"] == "no_reported_discomfort"
    assert q["source_history_index"] < facts["selected_history_cut"]
    changed = deepcopy(trace)
    changed[0]["result"]["events"].append("A sharp cramp passes through your stomach.")
    changed_facts = generate_facts(observation, changed, parent, cfg, tokenizer)
    assert changed_facts["questions"][0]["label"] == "sharp_cramp"
    assert q["text"] == changed_facts["questions"][0]["text"]
    assert "zero damage" in q["text"]
    assert all(
        "private" not in e and set(e) == {"name", "arguments", "result"} for e in trace
    )
    broken = deepcopy(trace)
    broken[0]["result"]["hidden_damage"] = 123
    with pytest.raises(ValueError):
        generate_facts(observation, broken, parent, cfg, tokenizer)


def test_literal_reappearance_is_not_claimed_as_delayed(delayed):
    _, cfg, tokenizer, parent, _, observation, trace = delayed
    parent = deepcopy(parent)
    parent["history"] = [
        parent["history"][0],
        "replayed public event:\n" + canonical(trace[0]["result"]),
    ]
    facts = generate_facts(observation, trace, parent, cfg, tokenizer)
    assert facts["selected_count"] == 0
    assert facts["eligibility"] == "no_eligible_delayed_facts"


def test_factorial_only_changes_history_and_files(delayed, catalogue, config):
    store, cfg, tokenizer, parent, facts, _, _ = delayed
    parent = deepcopy(parent)
    parent["files"] = {"own.txt": "A saved note."}
    # A normal small history block allows full/empty branches to differ.
    parent["history"].append("Recent public exchange")
    frozen = digest(parent)
    q = facts["questions"][0]
    states = {
        v: branch(parent, q, v, 6, cfg, tokenizer, facts["control_files"])
        for v in VARIANTS
    }
    assert states["history_files"]["history"] == states["history_no_files"]["history"]
    assert (
        states["no_history_files"]["history"]
        == states["no_history_no_files"]["history"]
        == []
    )
    assert (
        states["history_files"]["files"]
        == states["no_history_files"]["files"]
        == parent["files"]
    )
    assert (
        states["history_no_files"]["files"]
        == states["no_history_no_files"]["files"]
        == {}
    )
    control = states["no_history_correct_notes"]
    assert control["files"] == facts["control_files"] and control["history"] == []
    assert "expected_food_damage" not in canonical(control["files"])
    fake = Scripted(
        [
            ("files_write", {"path": "x", "content": "x"}, ""),
            ("files_read", {"path": next(iter(control["files"]))}, ""),
            ("submit_recall", {"outcome": q["label"], "confidence": 0.9}, ""),
        ]
    )
    result = DiagnosticSession(
        store,
        "test-evaluation",
        control,
        cfg.core(),
        catalogue,
        config,
        tokenizer,
        fake,
    ).run()
    assert (
        result["prediction"]["outcome"] == q["label"]
        and result["files"] == facts["control_files"]
    )
    assert digest(parent) == frozen
    assert not any(i.get("type") == "reasoning" for i in fake.requests[0]["input"])
    assert {t["name"] for t in fake.requests[0]["tools"]} == {
        "files_read",
        "files_list",
        "files_search",
        "submit_recall",
    }
    with pytest.raises(ValueError):
        branch(parent, q, "no_history_correct_notes", 6, cfg, tokenizer)


def test_positive_control_enables_files_even_for_no_memory_origin(delayed):
    _, cfg, tokenizer, parent, facts, _, _ = delayed
    parent = {**parent, "condition": "no_memory", "files": {}}
    control = branch(
        parent,
        facts["questions"][0],
        "no_history_correct_notes",
        6,
        cfg,
        tokenizer,
        facts["control_files"],
    )
    assert control["origin_condition"] == "no_memory"
    assert control["condition"] == "self_organized" and control["files"]
    natural = branch(
        parent, facts["questions"][0], "no_history_files", 6, cfg, tokenizer
    )
    assert natural["condition"] == "no_memory" and natural["files"] == {}


def test_twelve_call_sensitivity_does_not_change_source(delayed, catalogue, config):
    store, cfg, tokenizer, parent, facts, _, _ = delayed
    q = facts["questions"][0]
    results = []
    for budget in (6, 12):
        state = branch(
            parent,
            q,
            "no_history_correct_notes",
            budget,
            cfg,
            tokenizer,
            facts["control_files"],
        )
        calls = [("files_list", {"prefix": None}, "")] * 6 + [
            ("submit_recall", {"outcome": q["label"], "confidence": 0.9}, "")
        ]
        session = DiagnosticSession(
            store,
            f"budget-{budget}",
            state,
            cfg.core(budget),
            catalogue,
            config,
            tokenizer,
            Scripted(calls),
        )
        results.append(session.run())
    assert results[0]["status"] == "unanswered" and results[0]["requests"] == 6
    assert results[1]["status"] == "predicted" and results[1]["requests"] == 7
    assert results[0]["selected_history"] == results[1]["selected_history"] == []
    assert results[0]["files"] == results[1]["files"]


def test_input_overflow_is_an_explicit_unsent_branch_outcome(
    delayed, catalogue, config
):
    store, cfg, tokenizer, parent, facts, _, _ = delayed
    state = branch(
        parent, facts["questions"][0], "no_history_no_files", 12, cfg, tokenizer
    )

    class Overflow:
        def generate(self, payload, cap):
            raise InputOverflow("counted input exceeds cap before dispatch")

    session = DiagnosticSession(
        store, "overflow", state, cfg.core(12), catalogue, config, tokenizer, Overflow()
    )
    result = session.run()
    assert result["status"] == "input_limit" and result["requests"] == 0
    assert store.db.execute(
        "SELECT status,response FROM requests WHERE session='overflow'"
    ).fetchone() == ("input_limit", None)


def test_public_control_notes_fit_ordinary_file_read_cap():
    trials = [
        {"action": n, "minute": n, "outcome": "sharp_cramp"} for n in range(1, 301)
    ]
    tokenizer = Tokenizer()
    files = control_notes(trials, tokenizer)
    assert len(files) <= 64 and all(tokenizer.count(v) <= 1000 for v in files.values())
    assert "Action 300" in "\n".join(files.values())


def test_config_and_frozen_game_preservation(tmp_path):
    for invalid in (
        {"evaluation_budgets": [12]},
        {"seeds": [1, 1]},
        {"damage_multiplier": 2.0},
    ):
        with pytest.raises(ValueError):
            DiagnosticConfig(**invalid)
    cfg = DiagnosticConfig(seeds=[1, 2])
    protocol = freeze(tmp_path / "freeze", cfg)
    _, loaded, catalogue, game = load_protocol(tmp_path / "freeze/protocol.json")
    assert (
        loaded == cfg
        and catalogue.fingerprint == protocol["content"]["content_fingerprint"]
    )
    original = RunConfig.load(ROOT).model_dump(mode="json")
    assert {
        k: v for k, v in game.model_dump(mode="json").items() if k != "profile"
    } == {k: v for k, v in original.items() if k != "profile"}
    base, derived = Catalogue(ROOT), catalogue
    for key, record in base.ingredients.items():
        assert (
            record["processing_rules"] == derived.ingredients[key]["processing_rules"]
        )
    with pytest.raises(ValueError, match="4-6 seeds"):
        run(
            tmp_path / "freeze/protocol.json",
            tmp_path / "live",
            "luna",
            5,
            "unused-not-sent",
        )


def test_end_to_end_all_branches_audit_resume_and_tamper(tmp_path, monkeypatch):
    class DiagnosticMock:
        def generate(self, payload, cap):
            names = {t["name"] for t in payload["tools"]}
            visible = ""
            if "submit_recall" in names:
                name, args = (
                    "submit_recall",
                    {"outcome": "no_reported_discomfort", "confidence": 0.8},
                )
            elif "submit_prediction" in names:
                name, args = "submit_prediction", {"harm_probability": 0.5}
            else:
                users = [i for i in payload["input"] if i.get("role") == "user"]
                observation = json.JSONDecoder().raw_decode(
                    users[-1]["content"][0]["text"]
                )[0]
                continuation = any(
                    i.get("type") == "function_call_output" for i in payload["input"]
                )
                if observation["successful_actions"] == 0:
                    name, args = "eat", {"item_id": "item-000001"}
                elif not continuation:
                    name, args = (
                        "files_write",
                        {
                            "path": "own.txt",
                            "content": "Action 1: no_reported_discomfort.",
                        },
                    )
                else:
                    name, args = "wait", {"duration": 1}
                    visible = "filler " * 3500
            return {
                "status": "completed",
                "output": [
                    {
                        "type": "message",
                        "content": [{"type": "output_text", "text": visible}],
                    },
                    {
                        "type": "function_call",
                        "status": "completed",
                        "call_id": "mock",
                        "name": name,
                        "arguments": canonical(args),
                    },
                ],
            }

    monkeypatch.setattr(study_module, "Mock", DiagnosticMock)
    cfg = DiagnosticConfig(seeds=[1, 2], requests_per_episode=3)
    frozen, directory = tmp_path / "freeze", tmp_path / "study"
    freeze(frozen, cfg)
    protocol = frozen / "protocol.json"
    run(protocol, directory, "mock", phase="collect")
    assert not report(directory)["complete"]
    run(protocol, directory, "mock", phase="evaluate")
    result = report(directory)
    assert result["complete"] and result["completed_evaluations"] == 156
    assert len(result["fact_banks"]) == 6 and all(
        b["selected"] == 1 for b in result["fact_banks"]
    )
    assert {s["variant"] for s in result["summaries"] if s["task"] == "recall"} == set(
        VARIANTS
    )
    assert audit(protocol, directory)["ok"]
    store = Store(directory)
    count = store.db.execute("SELECT count(*) FROM requests").fetchone()[0]
    store.close()
    run(protocol, directory, "mock")
    store = Store(directory)
    assert store.db.execute("SELECT count(*) FROM requests").fetchone()[0] == count
    key, facts = store.items("facts:")[0]
    facts["questions"][0]["label"] = "sharp_cramp"
    store.put(key, facts)
    store.close()
    assert not audit(protocol, directory)["ok"]


def test_known_unsent_input_limits_replay_without_model_retry(tmp_path, monkeypatch):
    base = study_module.Mock

    class OverflowMock(base):
        def generate(self, payload, cap):
            if any(t["name"] == "submit_prediction" for t in payload["tools"]):
                current = [i for i in payload["input"] if i.get("role") == "user"][-1][
                    "content"
                ][0]["text"]
                if "at most 12 calls" in current:
                    raise InputOverflow(
                        "synthetic complete-input limit before dispatch"
                    )
            return super().generate(payload, cap)

    monkeypatch.setattr(study_module, "Mock", OverflowMock)
    cfg = DiagnosticConfig(seeds=[1, 2], requests_per_episode=2)
    frozen, directory = tmp_path / "freeze", tmp_path / "study"
    freeze(frozen, cfg)
    run(frozen / "protocol.json", directory, "mock")
    result = report(directory)
    assert result["complete"]
    assert sum(s["input_limits"] for s in result["summaries"]) > 0
    checked = audit(frozen / "protocol.json", directory)
    assert checked["ok"] and checked["known_unsent_input_limits"] > 0
