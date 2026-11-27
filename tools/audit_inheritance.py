"""Offline actual-payload audit for the bounded inheritance pilot."""

import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from dungeon_gourmet.models import Observation
from dungeon_gourmet.harness.core import (
    INSTRUCTIONS,
    BASE_TOOLS,
    FILE_TOOLS,
    NOTE_TOOLS,
    PilotConfig,
    Tokenizer,
    canonical,
    validate_note,
)


def audit(root):
    manifest = json.loads((root / "manifest.json").read_text())
    cfg = PilotConfig.model_validate(manifest["config"])
    summary = json.loads((root / "summary.json").read_text())
    tokenizer, violations = Tokenizer(), []
    counts = {"requests": 0, "responses": 0, "episodes": 0, "notes": 0}
    code_root = Path(__file__).resolve().parents[1]
    for relative, digest in manifest["source_hashes"].items():
        current = hashlib.sha256(
            (code_root / relative).read_bytes().replace(b"\r\n", b"\n")
        ).hexdigest()
        if current != digest:
            violations.append(f"Collection source differs: {relative}")
    notes = {"inherited": [], "withheld": []}
    for result in sorted(
        summary["episodes"], key=lambda r: (r["condition"], r["episode"])
    ):
        arm, number = result["condition"], result["episode"]
        path = root / arm / f"episode-{number}" / "conversation.jsonl"
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        label = f"{arm}/{number}"
        counts["episodes"] += 1
        opening = rows[0]
        expected = list(notes[arm]) if arm == "inherited" else []
        if opening.get("inherited") != expected or opening.get("workspace") != {}:
            violations.append(f"{label}: opening inheritance/workspace mismatch")
        if "note" in result and result["note"]:
            validate_note(result["note"])
            if result["status"] != "dead":
                violations.append(f"{label}: non-death note")
            notes[arm].append({"episode": number, "text": result["note"]})
            counts["notes"] += 1
        decision, first, base, histories, stage = -1, False, None, [], "play"
        old_ids, current_ids = set(), set()
        for row in rows:
            if row["kind"] == "decision":
                old_ids.update(current_ids)
                current_ids = set()
                decision, first, base = row["index"], True, None
                stage, histories = row["stage"], row["history"]
                public_observation = Observation.model_validate(
                    row["observation"]
                ).model_dump(mode="json")
                if tokenizer.count("\n\n".join(histories)) > cfg.history_tokens:
                    violations.append(f"{label}: history overflow")
                if row["opening_notes_present"] != (decision == 0 and bool(expected)):
                    violations.append(f"{label}: repeated or missing opening injection")
            elif row["kind"] == "request":
                counts["requests"] += 1
                payload = row["payload"]
                if (
                    hashlib.sha256(canonical(payload).encode()).hexdigest()
                    != row["payload_sha256"]
                ):
                    violations.append(f"{label}: payload hash mismatch")
                expected_params = {
                    "model": cfg.model,
                    "reasoning": {"effort": cfg.reasoning_effort},
                    "max_output_tokens": cfg.max_output_tokens,
                    "parallel_tool_calls": False,
                    "tool_choice": "required",
                    "store": False,
                    "prompt_cache_options": {"mode": "explicit"},
                    "include": ["reasoning.encrypted_content"],
                }
                if {
                    k: v for k, v in payload.items() if k not in {"input", "tools"}
                } != expected_params:
                    violations.append(f"{label}: unexpected provider parameters")
                if row["counted_input_tokens"] > cfg.input_tokens:
                    violations.append(f"{label}: complete-input overflow")
                if payload["tools"] != (
                    NOTE_TOOLS if stage == "note" else BASE_TOOLS + FILE_TOOLS
                ):
                    violations.append(f"{label}: wrong stage tools")
                items = payload["input"]
                if any(i.get("id") in old_ids for i in items if i.get("id")):
                    violations.append(
                        f"{label}: previous-decision provider continuation"
                    )
                if first:
                    expected_roles = (
                        ["developer", "user", "user"]
                        if histories
                        else ["developer", "user"]
                    )
                    if [i.get("role") for i in items] != expected_roles:
                        violations.append(f"{label}: unexpected base input roles")
                    if items[0].get("content") != [
                        {"type": "input_text", "text": INSTRUCTIONS}
                    ]:
                        violations.append(f"{label}: altered developer instructions")
                    if histories and items[1].get("content") != [
                        {
                            "type": "input_text",
                            "text": "Earlier in this episode:\n"
                            + "\n\n".join(histories),
                        }
                    ]:
                        violations.append(
                            f"{label}: history selection differs from actual input"
                        )
                    current_text = items[-1]["content"][0]["text"]
                    if not current_text.startswith(
                        canonical(public_observation) + "\n"
                    ):
                        violations.append(
                            f"{label}: observation differs from public projection"
                        )
                    suffix = (
                        "\n\nPrior notes supplied at this opening only:\n"
                        + canonical(expected)
                    )
                    if decision == 0 and expected and not current_text.endswith(suffix):
                        violations.append(f"{label}: opening note content mismatch")
                    if (
                        not (decision == 0 and expected)
                        and "Prior notes supplied at this opening only:" in current_text
                    ):
                        violations.append(f"{label}: notes reinjected outside opening")
                    if any(
                        i.get("type")
                        in {"reasoning", "function_call", "function_call_output"}
                        for i in items
                    ):
                        violations.append(f"{label}: continuation at decision start")
                    base = items
                    first = False
                elif items[: len(base)] != base:
                    violations.append(f"{label}: decision prefix changed")
            elif row["kind"] == "response":
                counts["responses"] += 1
                current_ids.update(
                    i["id"] for i in row["response"].get("output", []) if i.get("id")
                )
    if counts["requests"] != counts["responses"]:
        violations.append("Some requests have no recorded response")
    if (
        summary["ledger"]["spent_usd"] + summary["ledger"]["unknown_or_inflight_usd"]
        > cfg.usd_cap
    ):
        violations.append("Spend cap exceeded")
    return {
        "counts": counts,
        "violations": violations,
        "ok": not violations,
        "scope": "Actual payloads, continuation boundaries, history budgets, stage tools, opening inheritance, and source identity; not an authenticity or efficacy proof",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", type=Path)
    args = parser.parse_args()
    result = audit(args.study)
    print(json.dumps(result, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
