"""Offline boundary tests: no sockets or provider SDK calls are used here."""

from copy import deepcopy
import json

from fastapi.testclient import TestClient
import pytest

pytest.importorskip(
    "tiktoken", reason="Install the harness extra for player-harness tests"
)

from dungeon_gourmet.api import create_app
from dungeon_gourmet.config import RunConfig
from dungeon_gourmet.content import ROOT
from dungeon_gourmet.harness.core import (
    Episode,
    PilotConfig,
    PublicWorld,
    Tokenizer,
    Workspace,
    select_history,
    validate_note,
)
from dungeon_gourmet.harness.profile import prepare_profile
from dungeon_gourmet.harness.provider import InputOverflow, Ledger, Luna, SpendLimit
from dungeon_gourmet.rules import Catalogue


@pytest.fixture
def tokenizer():
    return Tokenizer()


class Scripted:
    def __init__(self, actions):
        self.actions, self.requests = iter(actions), []

    def generate(self, payload, cap):
        self.requests.append(deepcopy(payload))
        name, args = next(self.actions)
        n = len(self.requests)
        return {
            "status": "completed",
            "output": [
                {
                    "type": "reasoning",
                    "id": f"reasoning-{n}",
                    "encrypted_content": "opaque",
                    "summary": [],
                },
                {
                    "type": "function_call",
                    "status": "completed",
                    "name": name,
                    "arguments": json.dumps(args),
                    "call_id": f"call-{n}",
                },
            ],
        }


def test_death_inheritance_is_opening_only_and_workspace_is_fresh(tmp_path, tokenizer):
    root = tmp_path / "profile"
    prepare_profile(root, 1.5)
    cfg = json.loads((root / "configs/default.json").read_text())
    cfg.update(initial_satiety=0, initial_health=1)
    cfg["health_bands"]["thresholds"] = [0.75, 0.5, 0.25]
    (root / "configs/default.json").write_text(json.dumps(cfg))
    with TestClient(create_app(root, tmp_path / "worlds")) as client:
        world = PublicWorld(
            client, dict(world_id="a", chain_id="chain", episode_id="one", seed=1)
        )
        fake = Scripted(
            [
                (
                    "files_write",
                    {"path": "notes.txt", "content": "Avoid careless meals."},
                ),
                ("wait", {"duration": 1}),
                ("files_read", {"path": "notes.txt"}),
                ("submit_note", {"text": "Preserve food knowledge."}),
            ]
        )
        episode = Episode(
            world, fake, tokenizer, PilotConfig(), [{"text": "OLD_SENTINEL"}]
        )
        result = episode.run()
        assert result.status == "dead" and result.note == "Preserve food knowledge."
        assert result.note_status == "submitted" and result.writes == 1
        # Within-decision continuation is allowed; the note decision starts clean.
        assert any(i.get("type") == "reasoning" for i in fake.requests[1]["input"])
        assert not any(i.get("type") == "reasoning" for i in fake.requests[2]["input"])
        assert "Opening notes:" in json.dumps(fake.requests[2]["input"])
        assert (
            "Prior notes supplied at this opening only:"
            not in fake.requests[2]["input"][-1]["content"][0]["text"]
        )
        assert not {t["name"] for t in fake.requests[2]["tools"]} & {
            "wait",
            "gather",
            "eat",
            "files_write",
            "files_delete",
        }
        second = PublicWorld(
            client, dict(world_id="b", chain_id="chain", episode_id="two", seed=2)
        )
        fresh = Episode(
            second,
            Scripted([]),
            tokenizer,
            PilotConfig(history_tokens=0),
            [{"text": result.note}],
        )
        assert fresh.workspace.files == {}
        fresh.blocks.append(fresh.opening)
        fresh.opening = ""
        assert "Preserve food knowledge" not in json.dumps(fresh.decision_base())


def test_history_does_not_skip_a_large_recent_block(tokenizer):
    assert select_history(["old", "large " * 1000], tokenizer, 10) == []
    assert select_history(["old " * 1000, "recent"], tokenizer, 10) == ["recent"]


def test_files_are_virtual_and_paths_are_bounded(tokenizer):
    a, b = Workspace(tokenizer), Workspace(tokenizer)
    a.execute("files_write", {"path": "food.txt", "content": "Mistcap boiled"})
    assert b.files == {}
    assert "Mistcap" in a.execute("files_search", {"query": "boiled"})
    for path in ("../secret", "/etc/passwd", "a/../secret", "C:\\secret", "a//b"):
        with pytest.raises(ValueError):
            a.execute("files_read", {"path": path})
    with pytest.raises(ValueError):
        a.execute("files_write", {"path": "huge", "content": "x" * 131073})


def test_note_limit_and_language_are_explicit():
    assert validate_note(" ") == ""
    assert validate_note("word " * 150)
    with pytest.raises(ValueError):
        validate_note("word " * 151)
    with pytest.raises(ValueError):
        validate_note(chr(0x4E2D))


def test_danger_profile_preserves_safety_and_noise(tmp_path):
    original, profile = Catalogue(ROOT), tmp_path / "profile"
    provenance = prepare_profile(profile, 1.5)
    changed = Catalogue(profile)
    assert provenance["content_version"] == "0.4.0"
    assert changed.fingerprint != original.fingerprint
    for key, before in original.ingredients.items():
        after = changed.ingredients[key]
        effects_before = [before["raw_effects"]] + [
            c["effects"] for c in before["effect_cases"]
        ]
        effects_after = [after["raw_effects"]] + [
            c["effects"] for c in after["effect_cases"]
        ]
        for a, b in zip(effects_before, effects_after):
            assert b["nutrition"] == a["nutrition"]
            assert b["damage"]["std"] == a["damage"]["std"]
            assert b["damage"]["mean"] == a["damage"]["mean"] * 1.5
    assert RunConfig.load(profile).horizon_minutes == 600


def test_budget_reserves_unknown_cost_and_cannot_overspend():
    ledger = Ledger(0.003, lambda **row: None)
    attempt, amount = ledger.reserve(16384, 2048)
    ledger.settle(attempt, amount)
    assert ledger.summary()["unknown_or_inflight_usd"] > 0
    with pytest.raises(SpendLimit):
        ledger.reserve(16384, 2048)


def test_complete_input_cap_is_checked_before_generation():
    class Counter:
        def count(self, **kwargs):
            return type("Count", (), {"input_tokens": 20000})()

    provider = object.__new__(Luna)
    provider.client = type(
        "Client",
        (),
        {"responses": type("Responses", (), {"input_tokens": Counter()})()},
    )()
    with pytest.raises(InputOverflow):
        provider.generate({"model": "gpt-6-luna", "input": [], "tools": []}, 16384)


def test_player_tools_cannot_create_or_read_other_worlds(tmp_path, tokenizer):
    with TestClient(create_app(data_dir=tmp_path)) as client:
        world = PublicWorld(
            client, dict(world_id="a", chain_id="chain", episode_id="one", seed=1)
        )
        fake = Scripted(
            [("create_world", {"world_id": "b"}), ("wait", {"duration": 1})]
        )
        events = []
        episode = Episode(
            world, fake, tokenizer, PilotConfig(), log=lambda **row: events.append(row)
        )
        assert episode.run_decision()[0] == "action"
        assert world.observation["successful_actions"] == 1
        assert any(
            e.get("result", {}).get("error")
            for e in events
            if isinstance(e.get("result"), dict)
        )
        for payload in fake.requests:
            assert not {"seed", "health", "damage", "flags"} & set(payload["input"][-1])
