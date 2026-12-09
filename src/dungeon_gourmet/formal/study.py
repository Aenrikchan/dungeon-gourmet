"""Freeze, collect, evaluate and audit an independent high-pressure study."""

from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import platform
import random
import sys
import tempfile

from ..config import RunConfig
from ..harness.core import Tokenizer, canonical, select_history
from ..harness.profile import prepare_profile
from ..harness.provider import Luna
from ..rules import Catalogue
from .config import CONDITIONS, FormalConfig, PEER_COMMIT, digest, source_hashes
from .questions import exposure, generate_bank
from .session import Session, evaluation_state, initial_state
from .store import Store, durable_ledger


def write_json(path, value):
    path.write_text(
        json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def freeze(directory, cfg):
    if directory.exists():
        raise FileExistsError("Freeze output must be a new directory")
    directory.mkdir(parents=True)
    provenance = prepare_profile(directory / "profile", cfg.damage_multiplier)
    catalogue, game = (
        Catalogue(directory / "profile"),
        RunConfig.load(directory / "profile"),
    )
    if cfg.checkpoints[-1] > game.action_limit:
        raise ValueError("Checkpoint exceeds the unchanged simulator action limit")
    bank = generate_bank(catalogue, cfg)
    protocol = {
        "config": cfg.model_dump(mode="json"),
        "game_config": game.model_dump(mode="json"),
        "content": provenance,
        "bank": bank,
        "source_hashes": source_hashes(),
        "python": platform.python_version(),
        "platform": sys.platform,
        "peer_reference": f"https://github.com/Ryth0312/Dungeon_Gourmet_Public/tree/{PEER_COMMIT}",
        "pricing": {
            "source": "inherited harness/provider.py Ledger table checked 2026-11-27",
            "input_usd_per_million": 0.10,
            "cached_usd_per_million": 0.01,
            "output_usd_per_million": 0.50,
        },
        "primary": "no_memory minus self_organized expected Brier loss at primary checkpoint; higher gain is better",
        "scope": "Independent episodes conditional on one fixed catalogue; seeds are stochastic trajectories, not rule worlds",
    }
    protocol["hash"] = digest(protocol)
    write_json(directory / "protocol.json", protocol)
    return protocol


def load_protocol(path):
    protocol = json.loads(path.read_text(encoding="utf-8"))
    if digest({k: v for k, v in protocol.items() if k != "hash"}) != protocol["hash"]:
        raise ValueError("Protocol hash mismatch")
    cfg = FormalConfig.model_validate(protocol["config"])
    catalogue, game = (
        Catalogue(path.parent / "profile"),
        RunConfig.load(path.parent / "profile"),
    )
    if protocol["source_hashes"] != source_hashes():
        raise ValueError("Code changed since freeze; create a new protocol and study")
    if (
        protocol["python"] != platform.python_version()
        or protocol["platform"] != sys.platform
    ):
        raise ValueError("Frozen runtime differs")
    if (
        catalogue.fingerprint != protocol["content"]["content_fingerprint"]
        or game.model_dump(mode="json") != protocol["game_config"]
    ):
        raise ValueError("Frozen content or game configuration changed")
    if digest(generate_bank(catalogue, cfg)) != digest(protocol["bank"]):
        raise ValueError("Frozen question bank is not reproducible")
    return protocol, cfg, catalogue, game


class Mock:
    """Synthetic plumbing adapter; no private truth and no learning claim."""

    def generate(self, payload, cap):
        del cap
        names = {t["name"] for t in payload["tools"]}
        if "submit_prediction" in names:
            name, args = "submit_prediction", {"harm_probability": 0.5}
        else:
            # Fixed waiting policy needs no researcher state; the horizon
            # boundary is visible in the current public observation.
            text = payload["input"][-1]["content"][0]["text"]
            observation = json.JSONDecoder().raw_decode(text)[0]
            name, args = "wait", {"duration": min(30, observation["remaining_minutes"])}
        return {
            "status": "completed",
            "model": "synthetic-mock",
            "output": [
                {
                    "type": "function_call",
                    "status": "completed",
                    "name": name,
                    "arguments": canonical(args),
                    "call_id": "mock-call",
                }
            ],
        }


def run(protocol_path, directory, adapter, max_cost=None, key=None, phase="all"):
    protocol, cfg, catalogue, game = load_protocol(protocol_path)
    if adapter == "luna" and (not key or max_cost is None or max_cost <= 0):
        raise ValueError(
            "Live collection requires a process-only key and explicit positive USD cap"
        )
    store = Store(directory)
    provider, ledger = None, None
    try:
        manifest = {
            "protocol_hash": protocol["hash"],
            "adapter": adapter,
            "synthetic": adapter == "mock",
            "max_cost_usd": max_cost if adapter == "luna" else 0,
            "pricing": protocol["pricing"],
        }
        existing = store.get("manifest")
        if existing is not None and existing != manifest:
            raise ValueError(
                "Study adapter/protocol/cap changed; existing study cannot be reused"
            )
        store.put("manifest", manifest)
        store.put("protocol", protocol)
        ledger = durable_ledger(store, max_cost or 1)
        provider = (
            Luna(key, ledger, lambda **row: None) if adapter == "luna" else Mock()
        )
        tokenizer = Tokenizer()

        def execute(identifier, initial):
            state = store.get(identifier)
            if state is None:
                store.commit({identifier: initial, "initial:" + identifier: initial})
                state = initial
            return Session(
                store, identifier, state, cfg, catalogue, game, tokenizer, provider
            ).run()

        cells = [
            (seed, rep, condition)
            for seed in cfg.seeds
            for rep in range(cfg.repetitions)
            for condition in CONDITIONS
        ]
        # Persisted deterministic interleaving avoids collecting one condition
        # entirely before the others. No episode inherits notes or files.
        random.Random(cfg.analysis_seed).shuffle(cells)
        if phase in {"all", "collect"}:
            for seed, rep, condition in cells:
                identifier = f"session:play:{seed}:{rep}:{condition}"
                execute(
                    identifier,
                    initial_state(
                        catalogue, game, seed, condition, cfg.seeds.index(seed), rep
                    ),
                )
                print(f"Collected {seed}/{rep}/{condition}", flush=True)
        if phase in {"all", "evaluate"}:
            for seed, rep, condition in cells:
                identifier = f"session:play:{seed}:{rep}:{condition}"
                terminal = store.get(identifier)
                if terminal is None or terminal["status"] == "running":
                    raise ValueError(
                        "Collect every planned trajectory before evaluation"
                    )
                for step in cfg.checkpoints:
                    parent = store.get(f"checkpoint:{identifier}:{step}")
                    substitute = parent is None
                    parent = deepcopy(parent or terminal)
                    parent_hash = digest(parent)
                    for variant in (
                        ["untouched", "workspace_removed"]
                        if cfg.interventions and condition == "self_organized"
                        else ["untouched"]
                    ):
                        if variant != "untouched" and not parent["files"]:
                            store.put(
                                f"intervention_na:{seed}:{rep}:{step}",
                                {"reason": "no_nonempty_files"},
                            )
                            continue
                        for q in protocol["bank"]["questions"]:
                            eid = f"session:eval:{seed}:{rep}:{condition}:{step}:{variant}:{q['id']}"
                            execute(eid, evaluation_state(parent, q, cfg, variant))
                            store.put(
                                "metadata:" + eid,
                                {
                                    "checkpoint": step,
                                    "actual_step": parent["simulator"]["state"][
                                        "successful_actions"
                                    ],
                                    "terminal_substitute": substitute,
                                    "parent_hash": parent_hash,
                                    "stratum": q["stratum"],
                                    "window_blocks": len(
                                        select_history(
                                            parent["history"],
                                            tokenizer,
                                            cfg.history_tokens,
                                        )
                                    ),
                                    "question_id": q["id"],
                                    "variant": variant,
                                    **exposure(
                                        parent,
                                        q,
                                        catalogue,
                                        tokenizer,
                                        cfg.history_tokens,
                                    ),
                                },
                            )
                    if digest(parent) != parent_hash:
                        raise RuntimeError("Evaluation changed its parent")
            # Matched cold probes have neither history nor files; no transfer
            # varieties or deterministic 96-rule certificates are claimed.
            for seed in cfg.seeds:
                for rep in range(cfg.repetitions):
                    parent = initial_state(
                        catalogue, game, seed, "no_memory", cfg.seeds.index(seed), rep
                    )
                    for q in protocol["bank"]["questions"]:
                        eid = f"session:cold:{seed}:{rep}:{q['id']}"
                        execute(eid, evaluation_state(parent, q, cfg, cold=True))
                        store.put(
                            "metadata:" + eid,
                            {
                                "checkpoint": 0,
                                "actual_step": 0,
                                "terminal_substitute": False,
                                "stratum": q["stratum"],
                                "question_id": q["id"],
                                "variant": "untouched",
                            },
                        )
        store.put(
            "ledger_summary",
            ledger.summary()
            if adapter == "luna"
            else {"synthetic": True, "spent_usd": 0},
        )
    except BaseException as exc:
        store.log("collection", kind="stopped", error_type=type(exc).__name__)
        raise
    finally:
        if ledger is not None:
            store.put(
                "ledger_summary",
                ledger.summary()
                if adapter == "luna"
                else {"synthetic": True, "spent_usd": 0},
            )
        if provider is not None and hasattr(provider, "close"):
            provider.close()
        store.close()


def audit(protocol_path, directory):
    """Replay exact outgoing payloads and local effects without any model calls."""
    protocol, cfg, catalogue, game = load_protocol(protocol_path)
    source = Store(directory)
    violations, requests = [], 0
    try:
        if source.get("manifest", {}).get("protocol_hash") != protocol["hash"]:
            violations.append("Study/protocol mismatch")
        if digest(source.get("protocol")) != digest(protocol):
            violations.append("Stored analysis protocol differs from the freeze")
        with tempfile.TemporaryDirectory(prefix="dg-replay-") as tmp:
            replay = Store(Path(tmp))
            try:
                for identifier, initial in source.items("initial:session:"):
                    identifier = identifier.removeprefix("initial:")
                    parts = identifier.split(":")
                    try:
                        seed, repetition = int(parts[2]), int(parts[3])
                        if seed not in cfg.seeds or repetition not in range(
                            cfg.repetitions
                        ):
                            raise ValueError("Unplanned seed/repetition")
                        if parts[1] == "play":
                            if parts[4] not in CONDITIONS or len(parts) != 5:
                                raise ValueError("Unplanned play condition")
                            expected = initial_state(
                                catalogue,
                                game,
                                seed,
                                parts[4],
                                cfg.seeds.index(seed),
                                repetition,
                            )
                        elif parts[1] == "eval":
                            condition, step, variant, qid = (
                                parts[4],
                                int(parts[5]),
                                parts[6],
                                parts[7],
                            )
                            if (
                                condition not in CONDITIONS
                                or step not in cfg.checkpoints
                                or len(parts) != 8
                            ):
                                raise ValueError("Unplanned evaluation")
                            if variant not in {"untouched", "workspace_removed"} or (
                                variant != "untouched"
                                and (
                                    condition != "self_organized"
                                    or not cfg.interventions
                                )
                            ):
                                raise ValueError("Unplanned intervention")
                            pid = f"session:play:{seed}:{repetition}:{condition}"
                            parent = source.get(
                                f"checkpoint:{pid}:{step}"
                            ) or source.get(pid)
                            question = next(
                                q
                                for q in protocol["bank"]["questions"]
                                if q["id"] == qid
                            )
                            expected = evaluation_state(parent, question, cfg, variant)
                            metadata = source.get("metadata:" + identifier)
                            checkpoint = source.get(f"checkpoint:{pid}:{step}")
                            expected_metadata = {
                                "checkpoint": step,
                                "actual_step": parent["simulator"]["state"][
                                    "successful_actions"
                                ],
                                "terminal_substitute": checkpoint is None,
                                "parent_hash": digest(parent),
                                "stratum": question["stratum"],
                                "window_blocks": len(
                                    select_history(
                                        parent["history"],
                                        Tokenizer(),
                                        cfg.history_tokens,
                                    )
                                ),
                                "question_id": question["id"],
                                "variant": variant,
                                **exposure(
                                    parent,
                                    question,
                                    catalogue,
                                    Tokenizer(),
                                    cfg.history_tokens,
                                ),
                            }
                            if metadata is not None and metadata != expected_metadata:
                                raise ValueError(
                                    "Evaluation annotations differ from public provenance"
                                )
                        elif parts[1] == "cold" and len(parts) == 5:
                            parent = initial_state(
                                catalogue,
                                game,
                                seed,
                                "no_memory",
                                cfg.seeds.index(seed),
                                repetition,
                            )
                            question = next(
                                q
                                for q in protocol["bank"]["questions"]
                                if q["id"] == parts[4]
                            )
                            expected = evaluation_state(
                                parent, question, cfg, cold=True
                            )
                        else:
                            raise ValueError("Unknown branch")
                        if digest(expected) != digest(initial):
                            raise ValueError(
                                "Initial branch differs from planned isolated branch"
                            )
                    except (
                        ValueError,
                        IndexError,
                        KeyError,
                        TypeError,
                        StopIteration,
                    ) as exc:
                        violations.append(f"{identifier}: invalid initial state: {exc}")
                        continue
                    rows = list(
                        source.db.execute(
                            "SELECT ordinal,payload,hash,response FROM requests WHERE session=? ORDER BY ordinal",
                            (identifier,),
                        )
                    )
                    if any(raw is None for _, _, _, raw in rows):
                        violations.append(f"{identifier}: unresolved request")
                        continue

                    class Replay:
                        def __init__(self):
                            self.index = 0

                        def generate(self, payload, cap):
                            ordinal, saved, fingerprint, raw = rows[self.index]
                            if (
                                ordinal != self.index
                                or digest(json.loads(saved)) != fingerprint
                                or digest(payload) != fingerprint
                            ):
                                raise ValueError(
                                    "Replay request differs from recorded payload"
                                )
                            self.index += 1
                            return json.loads(raw)

                    adapter = Replay()
                    session = Session(
                        replay,
                        identifier,
                        initial,
                        cfg,
                        catalogue,
                        game,
                        Tokenizer(),
                        adapter,
                    )
                    try:
                        for _ in rows:
                            session.tick()
                        final = source.get(identifier)
                        # A completed state may have a local budget-stop commit
                        # with no further generation.
                        if (
                            final["status"] != "running"
                            and session.state["status"] == "running"
                        ):
                            session.tick()
                        if adapter.index != len(rows) or digest(
                            session.state
                        ) != digest(final):
                            raise ValueError("Replayed state differs")
                        requests += len(rows)
                    except (ValueError, IndexError, KeyError, RuntimeError) as exc:
                        violations.append(f"{identifier}: {type(exc).__name__}: {exc}")
                for key, checkpoint in source.items("checkpoint:"):
                    if replay.get(key) != checkpoint:
                        violations.append(f"{key}: checkpoint differs from replay")
                for stream, raw in source.db.execute("SELECT stream,value FROM events"):
                    event = json.loads(raw)
                    if (
                        event.get("kind") == "request"
                        and event.get("counted_input_tokens", cfg.input_tokens + 1)
                        > cfg.input_tokens
                    ):
                        violations.append(f"{stream}: complete-input budget exceeded")
                if source.get("manifest", {}).get("adapter") == "luna":
                    cap = source.get("manifest")["max_cost_usd"]
                    ledger = durable_ledger(source, cap)
                    if ledger.spent + ledger.reserved > ledger.cap:
                        violations.append("Persisted cost exceeds the study cap")
            finally:
                replay.close()
        result = {
            "ok": not violations,
            "violations": violations,
            "requests_replayed": requests,
            "scope": "Frozen source/content/runtime, exact payload replay, local effects, decision isolation and checkpoint integrity; not provider authenticity or efficacy",
        }
        source.put("audit", result)
        write_json(directory / "audit.json", result)
        return result
    finally:
        source.close()
