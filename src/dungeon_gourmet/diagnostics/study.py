"""Bounded collection and counterfactual evaluation; no full-study entry point."""

import json
import math
from pathlib import Path
import platform
import random
import subprocess
import sys
import tempfile

from ..config import RunConfig
from ..formal.config import CONDITIONS, PEER_COMMIT, digest, source_hashes
from ..formal.questions import generate_bank
from ..formal.session import initial_state
from ..formal.store import Store, durable_ledger
from ..formal.study import write_json
from ..harness.core import Tokenizer, canonical
from ..harness.profile import prepare_profile
from ..harness.provider import InputOverflow, Luna
from ..rules import Catalogue
from ..simulator import Simulator
from .config import DiagnosticConfig, VARIANTS
from .facts import generate_facts, public_trace
from .session import DiagnosticSession


def rule_bank(catalogue, cfg):
    original = generate_bank(catalogue, cfg.core())
    selected = []
    for stratum in ("basic", "sequential", "paired"):
        for risky in (False, True):
            selected.append(
                next(
                    q
                    for q in original["questions"]
                    if q["stratum"] == stratum
                    and (q["harm_probability"] >= 0.5) == risky
                )
            )
    return {
        "version": "dg-diagnostic-rule-subset-v1",
        "source_bank_hash": digest(original),
        "questions": [{**q, "task": "rule"} for q in selected],
    }


def freeze(directory, cfg):
    if directory.exists():
        raise FileExistsError("Freeze output must be a new directory")
    directory.mkdir(parents=True)
    provenance = prepare_profile(directory / "profile", cfg.damage_multiplier)
    catalogue, game = (
        Catalogue(directory / "profile"),
        RunConfig.load(directory / "profile"),
    )
    protocol = {
        "config": cfg.model_dump(mode="json"),
        "game_config": game.model_dump(mode="json"),
        "content": provenance,
        "rule_bank": rule_bank(catalogue, cfg),
        "source_hashes": source_hashes(),
        "python": platform.python_version(),
        "platform": sys.platform,
        "git_commit": subprocess.run(
            ["git", "rev-parse", "HEAD"], capture_output=True, text=True
        ).stdout.strip(),
        "peer_reference": f"https://github.com/Ryth0312/Dungeon_Gourmet_Public/tree/{PEER_COMMIT}",
        "design": "Terminal-state diagnostics: public delayed facts, history x files, public-note control, 6/12 calls. No efficacy inference or full collection.",
        "pricing": {
            "source": "existing harness/provider.py table checked 2026-11-27",
            "input_usd_per_million": 0.10,
            "cached_usd_per_million": 0.01,
            "output_usd_per_million": 0.50,
        },
    }
    protocol["hash"] = digest(protocol)
    write_json(directory / "protocol.json", protocol)
    return protocol


def load_protocol(path):
    protocol = json.loads(path.read_text(encoding="utf-8"))
    if digest({k: v for k, v in protocol.items() if k != "hash"}) != protocol["hash"]:
        raise ValueError("Diagnostic freeze hash mismatch")
    cfg = DiagnosticConfig.model_validate(protocol["config"])
    if protocol["source_hashes"] != source_hashes():
        raise ValueError("Code changed after diagnostic freeze")
    if (
        protocol["python"] != platform.python_version()
        or protocol["platform"] != sys.platform
    ):
        raise ValueError("Frozen runtime differs")
    catalogue, game = (
        Catalogue(path.parent / "profile"),
        RunConfig.load(path.parent / "profile"),
    )
    if (
        catalogue.fingerprint != protocol["content"]["content_fingerprint"]
        or game.model_dump(mode="json") != protocol["game_config"]
    ):
        raise ValueError("Frozen game or content changed")
    if digest(rule_bank(catalogue, cfg)) != digest(protocol["rule_bank"]):
        raise ValueError("Rule subset changed")
    return protocol, cfg, catalogue, game


def cells(cfg):
    result = [(seed, condition) for seed in cfg.seeds for condition in CONDITIONS]
    random.Random(cfg.ordering_seed).shuffle(result)
    return result


def plan(store, protocol, cfg, catalogue, game, tokenizer, persist=True):
    from .session import branch

    tasks = []
    for seed, condition in cells(cfg):
        pid = f"session:play:{seed}:0:{condition}"
        parent = store.get(pid)
        if parent is None or parent["status"] == "running":
            raise ValueError("Complete every exploration episode before diagnostics")
        initial = store.get("initial:" + pid)
        observation = (
            Simulator.restore(catalogue, game, initial["simulator"])
            .observe()
            .model_dump(mode="json")
        )
        trace = public_trace(store, pid)
        facts = generate_facts(observation, trace, parent, cfg, tokenizer)
        facts["parent_hash"] = digest(parent)
        facts["public_trace_hash"] = digest(trace)
        key = "facts:" + pid
        existing = store.get(key)
        if existing is not None and digest(existing) != digest(facts):
            raise ValueError("Frozen public fact bank changed on recovery")
        if persist:
            store.put(key, facts)
        elif existing is None:
            raise ValueError("Missing public fact bank")
        common = {
            "seed": seed,
            "condition": condition,
            "actual_step": parent["simulator"]["state"]["successful_actions"],
            "source_status": parent["status"],
            "parent_hash": digest(parent),
            "natural_files_available": bool(parent["files"]),
            "fact_bank_hash": facts["hash"],
        }
        for q in facts["questions"]:
            for variant in VARIANTS:
                for calls in cfg.evaluation_budgets:
                    identifier = (
                        f"session:recall:{seed}:{condition}:{q['id']}:{variant}:{calls}"
                    )
                    initial_branch = branch(
                        parent,
                        q,
                        variant,
                        calls,
                        cfg,
                        tokenizer,
                        facts["control_files"],
                    )
                    metadata = {
                        **common,
                        "task": "recall",
                        "variant": variant,
                        "budget": calls,
                        "question_id": q["id"],
                        "label": q["label"],
                        "source_action": q["source_action"],
                        "label_diversity": facts["label_diversity"],
                    }
                    tasks.append(
                        (identifier, initial_branch, cfg.core(calls), metadata)
                    )
        for q in protocol["rule_bank"]["questions"]:
            for calls in cfg.evaluation_budgets:
                identifier = (
                    f"session:rule:{seed}:{condition}:{q['id']}:history_files:{calls}"
                )
                metadata = {
                    **common,
                    "task": "rule",
                    "variant": "history_files",
                    "budget": calls,
                    "question_id": q["id"],
                    "truth": q["harm_probability"],
                    "stratum": q["stratum"],
                }
                tasks.append(
                    (
                        identifier,
                        branch(parent, q, "history_files", calls, cfg, tokenizer),
                        cfg.core(calls),
                        metadata,
                    )
                )
    for seed in cfg.seeds:
        parent = initial_state(
            catalogue, game, seed, "no_memory", cfg.seeds.index(seed), 0
        )
        for q in protocol["rule_bank"]["questions"]:
            for calls in cfg.evaluation_budgets:
                identifier = f"session:cold:{seed}:{q['id']}:{calls}"
                initial_branch = branch(
                    parent, q, "no_history_no_files", calls, cfg, tokenizer
                )
                initial_branch["condition"] = initial_branch["origin_condition"] = (
                    "no_experience"
                )
                metadata = {
                    "seed": seed,
                    "condition": "no_experience",
                    "task": "rule",
                    "variant": "no_history_no_files",
                    "budget": calls,
                    "question_id": q["id"],
                    "truth": q["harm_probability"],
                    "stratum": q["stratum"],
                    "actual_step": 0,
                    "natural_files_available": False,
                }
                tasks.append((identifier, initial_branch, cfg.core(calls), metadata))
    random.Random(cfg.ordering_seed + 1).shuffle(tasks)
    return tasks


class Mock:
    """Synthetic, label-blind adapter; exercises expiry by using varied public actions."""

    def generate(self, payload, cap):
        del cap
        names = {t["name"] for t in payload["tools"]}
        if "submit_recall" in names:
            name, args = (
                "submit_recall",
                {"outcome": "no_reported_discomfort", "confidence": 0.5},
            )
        elif "submit_prediction" in names:
            name, args = "submit_prediction", {"harm_probability": 0.5}
        else:
            users = [i for i in payload["input"] if i.get("role") == "user"]
            observation = json.JSONDecoder().raw_decode(
                users[-1]["content"][0]["text"]
            )[0]
            if observation["successful_actions"] >= 18:
                name, args = (
                    "wait",
                    {"duration": min(30, observation["remaining_minutes"])},
                )
            elif observation["successful_actions"] == 0:
                name, args = "eat", {"item_id": observation["inventory"][0]["item_id"]}
            elif observation["inventory"]:
                name, args = (
                    "inspect",
                    {"item_id": observation["inventory"][0]["item_id"]},
                )
            else:
                name, args = "gather", {}
        return {
            "status": "completed",
            "model": "synthetic-mock",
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


def execute(store, identifier, initial, core, catalogue, game, tokenizer, provider):
    state = store.get(identifier)
    if state is None:
        store.commit({identifier: initial, "initial:" + identifier: initial})
        state = initial
    return DiagnosticSession(
        store, identifier, state, core, catalogue, game, tokenizer, provider
    ).run()


def run(protocol_path, directory, adapter, max_cost=None, key=None, phase="all"):
    protocol, cfg, catalogue, game = load_protocol(protocol_path)
    if adapter == "luna" and (
        not key
        or max_cost is None
        or not math.isfinite(max_cost)
        or max_cost <= 0
        or not 4 <= len(cfg.seeds) <= 6
    ):
        raise ValueError(
            "Live diagnostics require 4-6 seeds, process-only key and explicit positive finite USD cap"
        )
    store, provider, ledger = Store(directory), None, None
    try:
        manifest = {
            "protocol_hash": protocol["hash"],
            "adapter": adapter,
            "synthetic": adapter == "mock",
            "max_cost_usd": max_cost if adapter == "luna" else 0,
            "purpose": "bounded diagnostic pilot, not full study",
        }
        existing = store.get("manifest")
        if existing is not None and existing != manifest:
            raise ValueError("Study identity or cap changed")
        store.commit({"manifest": manifest, "protocol": protocol})
        ledger = durable_ledger(store, max_cost or 1)
        provider = (
            Luna(key, ledger, lambda **row: None) if adapter == "luna" else Mock()
        )
        tokenizer = Tokenizer()
        if phase in {"all", "collect"}:
            for seed, condition in cells(cfg):
                identifier = f"session:play:{seed}:0:{condition}"
                state = initial_state(
                    catalogue, game, seed, condition, cfg.seeds.index(seed), 0
                )
                final = execute(
                    store,
                    identifier,
                    state,
                    cfg.core(),
                    catalogue,
                    game,
                    tokenizer,
                    provider,
                )
                print(
                    f"Collected {seed}/{condition}: {final['status']}, actions={final['simulator']['state']['successful_actions']}, writes={final['writes']}",
                    flush=True,
                )
        if phase in {"all", "evaluate"}:
            tasks = plan(store, protocol, cfg, catalogue, game, tokenizer)
            store.put("planned_evaluations", len(tasks))
            for index, (identifier, state, core, metadata) in enumerate(tasks, 1):
                execute(
                    store, identifier, state, core, catalogue, game, tokenizer, provider
                )
                store.put("metadata:" + identifier, metadata)
                if index % 20 == 0 or index == len(tasks):
                    print(f"Diagnostic evaluations {index}/{len(tasks)}", flush=True)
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
    protocol, cfg, catalogue, game = load_protocol(protocol_path)
    source = Store(directory)
    violations, replayed, known_unsent = [], 0, 0
    try:
        if source.get("manifest", {}).get("protocol_hash") != protocol[
            "hash"
        ] or digest(source.get("protocol")) != digest(protocol):
            violations.append("Study/freeze identity mismatch")
        expected = {}
        for seed, condition in cells(cfg):
            identifier = f"session:play:{seed}:0:{condition}"
            expected[identifier] = (
                initial_state(
                    catalogue, game, seed, condition, cfg.seeds.index(seed), 0
                ),
                cfg.core(),
                None,
            )
        all_play_complete = all(
            source.get(k) is not None and source.get(k)["status"] != "running"
            for k in expected
        )
        if all_play_complete:
            try:
                for identifier, state, core, metadata in plan(
                    source, protocol, cfg, catalogue, game, Tokenizer(), persist=False
                ):
                    expected[identifier] = (state, core, metadata)
            except ValueError as exc:
                violations.append(str(exc))
        with tempfile.TemporaryDirectory(prefix="dg-diagnostic-replay-") as temporary:
            replay = Store(Path(temporary))
            try:
                for key, initial in source.items("initial:session:"):
                    identifier = key.removeprefix("initial:")
                    if identifier not in expected or digest(initial) != digest(
                        expected[identifier][0]
                    ):
                        violations.append(f"{identifier}: unplanned or altered branch")
                        continue
                    _, core, metadata = expected[identifier]
                    saved_metadata = source.get("metadata:" + identifier)
                    if saved_metadata is not None and saved_metadata != metadata:
                        violations.append(f"{identifier}: altered scoring metadata")
                    rows = list(
                        source.db.execute(
                            "SELECT ordinal,payload,hash,status,response FROM requests WHERE session=? ORDER BY ordinal",
                            (identifier,),
                        )
                    )
                    if any(
                        raw is None and status != "input_limit"
                        for _, _, _, status, raw in rows
                    ):
                        violations.append(f"{identifier}: unresolved request")
                        continue

                    class Replay:
                        index = 0

                        def generate(self, payload, cap):
                            ordinal, saved, fingerprint, status, raw = rows[self.index]
                            if (
                                ordinal != self.index
                                or digest(json.loads(saved)) != fingerprint
                                or digest(payload) != fingerprint
                            ):
                                raise ValueError("Replay payload mismatch")
                            self.index += 1
                            if status == "input_limit":
                                raise InputOverflow("Recorded undispatched input limit")
                            return json.loads(raw)

                    adapter = Replay()
                    session = DiagnosticSession(
                        replay,
                        identifier,
                        initial,
                        core,
                        catalogue,
                        game,
                        Tokenizer(),
                        adapter,
                    )
                    try:
                        for _ in rows:
                            session.tick()
                        final = source.get(identifier)
                        if (
                            final["status"] != "running"
                            and session.state["status"] == "running"
                        ):
                            session.tick()
                        if adapter.index != len(rows) or digest(
                            session.state
                        ) != digest(final):
                            raise ValueError("Replayed state differs")
                        replayed += sum(raw is not None for _, _, _, _, raw in rows)
                        known_unsent += sum(
                            status == "input_limit" for _, _, _, status, _ in rows
                        )
                    except (ValueError, RuntimeError, IndexError, KeyError) as exc:
                        violations.append(f"{identifier}: {exc}")
                for key, checkpoint in source.items("checkpoint:"):
                    if replay.get(key) != checkpoint:
                        violations.append(f"{key}: checkpoint differs")
            finally:
                replay.close()
        actual_hashes = {}
        for stream, raw in source.db.execute(
            "SELECT stream,value FROM events ORDER BY id"
        ):
            event = json.loads(raw)
            if event.get("kind") == "request":
                actual_hashes.setdefault(stream, []).append(event["payload_sha256"])
                if event["counted_input_tokens"] > cfg.core().input_tokens:
                    violations.append(f"{stream}: complete-input budget exceeded")
        if source.get("manifest", {}).get("adapter") == "luna":
            for identifier, hashes in actual_hashes.items():
                saved = [
                    h
                    for (h,) in source.db.execute(
                        "SELECT hash FROM requests WHERE session=? AND status!='input_limit' ORDER BY ordinal",
                        (identifier,),
                    )
                ]
                if hashes != saved:
                    violations.append(f"{identifier}: transport payload differs")
            ledger = durable_ledger(source, source.get("manifest")["max_cost_usd"])
            if ledger.spent + ledger.reserved > ledger.cap:
                violations.append("Study cap exceeded")
        result = {
            "ok": not violations,
            "violations": violations,
            "requests_replayed": replayed,
            "known_unsent_input_limits": known_unsent,
            "scope": "Frozen source/content/runtime, public-only fact/control regeneration, branch/metadata identity, exact request/effect/checkpoint replay and cost cap; not provider authenticity or efficacy",
        }
        source.put("audit", result)
        write_json(directory / "audit.json", result)
        return result
    finally:
        source.close()
