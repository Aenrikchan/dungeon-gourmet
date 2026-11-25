"""Validate, render, and bundle researcher-only Dungeon Gourmet content.

This is content tooling, not a simulator or an agent memory system.
"""

from __future__ import annotations

import argparse
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import sys

from jsonschema import Draft202012Validator

_SOURCE_ROOT = Path(__file__).resolve().parents[2]
ROOT = (
    _SOURCE_ROOT
    if (_SOURCE_ROOT / "content/catalogue.json").exists()
    else Path(__file__).resolve().parent / "data"
)


class ContentError(ValueError):
    pass


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ContentError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def read_json(path):
    def reject_constant(value):
        raise ContentError(f"Non-finite JSON number: {value}")

    try:
        result = json.loads(
            Path(path).read_text(encoding="utf-8"),
            object_pairs_hook=_unique_pairs,
            parse_constant=reject_constant,
        )
    except (ValueError, OSError) as exc:
        raise ContentError(f"{path}: {exc}") from exc
    _finite(result)
    return result


def _finite(value):
    if isinstance(value, float) and not math.isfinite(value):
        raise ContentError("Non-finite numeric value")
    if isinstance(value, dict):
        for child in value.values():
            _finite(child)
    elif isinstance(value, list):
        for child in value:
            _finite(child)


def check_schema(document, kind, schema):
    _finite(document)
    specific = {
        "$schema": schema["$schema"],
        "$defs": schema["$defs"],
        "$ref": f"#/$defs/{kind}",
    }
    errors = sorted(
        Draft202012Validator(specific).iter_errors(document),
        key=lambda error: str(list(error.absolute_path)),
    )
    if errors:
        detail = "; ".join(
            f"/{'/'.join(map(str, e.absolute_path))}: {e.message}" for e in errors[:5]
        )
        raise ContentError(f"Invalid {kind} {document.get('id', '')}: {detail}")


def _unique(values, label):
    if len(values) != len(set(values)):
        raise ContentError(f"Duplicate {label}")


def _condition(value, flags, label):
    yes, no = set(value["all_flags"]), set(value["none_flags"])
    if yes & no:
        raise ContentError(f"Contradictory flag condition: {label}")
    if (yes | no) - flags:
        raise ContentError(f"Unknown flag reference: {label}")


def _source(effects, source, label):
    damage = effects["damage"]
    if source == "none" and (damage["mean"] != 0 or damage["std"] != 0):
        raise ContentError(f"Nonzero damage with source=none: {label}")


def validate_records(manifest, ingredients, interactions, schema):
    """Structural validation plus cross-record checks JSON Schema cannot express."""
    check_schema(manifest, "catalogue", schema)
    if manifest["status"] == "frozen" and manifest["open_decisions"]:
        raise ContentError("Frozen content cannot have open decisions")
    if len(manifest["ingredients"]) != len(ingredients) or len(
        manifest["interactions"]
    ) != len(interactions):
        raise ContentError("Manifest record count mismatch")
    for record in ingredients:
        check_schema(record, "ingredient", schema)
    for record in interactions:
        check_schema(record, "interaction", schema)
    _unique([x["id"] for x in ingredients], "ingredient IDs")
    _unique(
        [x["display_name"].casefold() for x in ingredients], "ingredient display names"
    )
    _unique([x["id"] for x in interactions], "interaction IDs")
    by_id = {x["id"]: x for x in ingredients}
    for path, item in zip(manifest["ingredients"], ingredients):
        if Path(path).stem != item["id"]:
            raise ContentError(f"Ingredient filename/ID mismatch: {path}")
        flags = set(item["flags"])
        assigned = set()
        _source(item["raw_effects"], item["raw_damage_source"], item["id"])
        for collection in (
            item["processing_rules"],
            item["effect_cases"],
            item["public"]["state_descriptions"],
        ):
            _unique([x["id"] for x in collection], f"local rule IDs in {item['id']}")
        for collection in (item["effect_cases"], item["public"]["state_descriptions"]):
            _unique([x["priority"] for x in collection], f"priorities in {item['id']}")
        for rule in item["processing_rules"]:
            _condition(rule["requires"], flags, rule["id"])
            if set(rule["set_flags"]) - flags:
                raise ContentError(f"Unknown output flag: {item['id']}/{rule['id']}")
            assigned.update(rule["set_flags"])
        if assigned != flags:
            raise ContentError(f"Declared flag has no setter: {item['id']}")
        for case in item["effect_cases"]:
            _condition(case["when"], flags, case["id"])
            _source(case["effects"], case["damage_source"], case["id"])
        for case in item["public"]["state_descriptions"]:
            _condition(case["when"], flags, case["id"])
    seen_pairs = set()
    for path, pair in zip(manifest["interactions"], interactions):
        if Path(path).stem != pair["id"]:
            raise ContentError(f"Interaction filename/ID mismatch: {path}")
        members = set(pair["ingredients"])
        if members - by_id.keys():
            raise ContentError(f"Unknown ingredient in interaction: {pair['id']}")
        key = tuple(sorted(members))
        if key in seen_pairs:
            raise ContentError(
                f"Multiple interactions for the same unordered pair: {pair['id']}"
            )
        seen_pairs.add(key)
        _unique(
            [effect["target_ingredient"] for effect in pair["effects"]],
            f"interaction targets in {pair['id']}",
        )
        for effect in pair["effects"]:
            target = effect["target_ingredient"]
            if target not in members:
                raise ContentError(
                    f"Interaction target is not a participant: {pair['id']}"
                )
            if by_id[target]["raw_damage_source"] != "base":
                raise ContentError(
                    f"Neutralization target has no base hazard: {pair['id']}"
                )


def load_package(root=ROOT):
    root = Path(root)
    schema = read_json(root / "schemas/content.schema.json")
    Draft202012Validator.check_schema(schema)
    manifest = read_json(root / "content/catalogue.json")
    check_schema(manifest, "catalogue", schema)
    content_root = (root / "content").resolve()

    def records(paths):
        result = []
        for relative in paths:
            path = (content_root / relative).resolve()
            if content_root not in path.parents:
                raise ContentError(f"Content path escapes package: {relative}")
            result.append(read_json(path))
        return result

    ingredients, interactions = (
        records(manifest["ingredients"]),
        records(manifest["interactions"]),
    )
    expected = {(content_root / "catalogue.json").resolve()}
    expected.update(
        (content_root / p).resolve()
        for p in manifest["ingredients"] + manifest["interactions"]
    )
    actual = {p.resolve() for p in content_root.rglob("*.json")}
    if actual != expected:
        raise ContentError(
            f"Unlisted/missing content JSON files: {sorted(map(str, actual ^ expected))}"
        )
    validate_records(manifest, ingredients, interactions, schema)
    return manifest, ingredients, interactions, schema


def build_bundle(manifest, ingredients, interactions):
    bundle = deepcopy(manifest)
    bundle.pop("$schema", None)
    bundle["kind"] = "bundle"
    bundle["ingredients"] = [
        {k: v for k, v in x.items() if k != "$schema"} for x in ingredients
    ]
    bundle["interactions"] = [
        {k: v for k, v in x.items() if k != "$schema"} for x in interactions
    ]
    return bundle


def load_bundle(path, schema_path=ROOT / "schemas/content.schema.json"):
    """Load an API-ready bundle with structural AND cross-record validation."""
    schema = read_json(schema_path)
    Draft202012Validator.check_schema(schema)
    bundle = read_json(path)
    check_schema(bundle, "bundle", schema)
    manifest = {k: deepcopy(v) for k, v in bundle.items() if k != "$schema"}
    manifest["kind"] = "catalogue"
    manifest["ingredients"] = [
        f"ingredients/{x['id']}.json" for x in bundle["ingredients"]
    ]
    manifest["interactions"] = [
        f"interactions/{x['id']}.json" for x in bundle["interactions"]
    ]
    validate_records(manifest, bundle["ingredients"], bundle["interactions"], schema)
    return bundle


def fingerprint(bundle):
    canonical = json.dumps(
        bundle, sort_keys=True, separators=(",", ":"), allow_nan=False
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _pipe(text):
    return str(text).replace("|", "\\|").replace("\n", " ")


def _dist(value):
    return f"{value['mean']} ± {value['std']}"


def _condition_text(value):
    chunks = [f"{x}=true" for x in value["all_flags"]] + [
        f"{x}=false" for x in value["none_flags"]
    ]
    return " and ".join(chunks) or "always"


def render_catalogue(manifest, ingredients, interactions):
    lines = [
        "# Ingredient catalogue and hidden rules",
        "",
        "<!-- Generated by tools/content.py render. Edit content/*.json, not this file. -->",
        "",
        f"Content version: {manifest['content_version']}. Status: **{manifest['status']}**. "
        f"{len(ingredients)} ingredients and {len(interactions)} pair interactions.",
        "",
        "Developer/researcher material only. This document contains hidden ground truth and must not be exposed to experimental agents. Values and sensory mappings are draft designs, not validated balance or real-world food advice.",
        "",
        "Canonical source: [content manifest](../content/catalogue.json). Format and rule evaluation are defined in the [content contract](08-content-contract.md).",
        "",
        "## Evaluation rules",
        "",
        "1. Conditions read pre-operation flags. All matching transitions latch their output flags simultaneously; durations are not cumulative.",
        "2. Select the highest-priority matching effect case, or raw effects if no case matches. A larger priority wins; ties are invalid.",
        "3. Match an unordered pair after both components are processed. Clearance persists but only overrides damage whose active source is base. Processing-created hazards remain.",
        "4. On eating only, independently sample components from Normal(mean,std), clip each draw at zero, then sum. Zero std returns the mean without a draw. No positive effect cap is added.",
        "5. Public descriptions select the highest-priority state cue; otherwise use the last operation cue, or the raw description. Pair events are emitted on matching operations and do not constitute safety labels.",
        "",
        "Nutrition and damage are independent within each component; internal values remain floating point without rounding. Content remains a pilot ruleset, not validated balance.",
        "",
        "## Index",
        "",
        "| Ingredient | Category | Raw nutrition | Raw damage | Mechanism |",
        "| --- | --- | --- | --- | --- |",
    ]
    for x in ingredients:
        anchor = x["display_name"].lower().replace(" ", "-")
        lines.append(
            f"| [{x['display_name']}](#{anchor}) | {x['category']} | {_dist(x['raw_effects']['nutrition'])} | {_dist(x['raw_effects']['damage'])} | {_pipe(x['research_notes'])} |"
        )
    for x in ingredients:
        lines += [
            "",
            f"## {x['display_name']}",
            "",
            f"Source: [JSON](../content/ingredients/{x['id']}.json). Stable ID: `{x['id']}`.",
            "",
            x["research_notes"] + ".",
            "",
            f"Raw effects: nutrition {_dist(x['raw_effects']['nutrition'])}; damage {_dist(x['raw_effects']['damage'])}; damage source `{x['raw_damage_source']}`.",
            "",
            "### Processing transitions",
            "",
        ]
        if x["processing_rules"]:
            lines += [
                "| Rule | Current operation | Pre-operation condition | Latched flags |",
                "| --- | --- | --- | --- |",
            ]
            for rule in x["processing_rules"]:
                lines.append(
                    f"| `{rule['id']}` | {rule['operation']} >= {rule['min_duration']} | {_condition_text(rule['requires'])} | {', '.join(rule['set_flags'])} |"
                )
        else:
            lines.append(
                "No solo processing transitions; operations do not change effect parameters."
            )
        lines += ["", "### Effect selection", ""]
        if x["effect_cases"]:
            lines += [
                "| Priority | Condition | Nutrition | Damage | Damage source |",
                "| --- | --- | --- | --- | --- |",
            ]
            for case in sorted(x["effect_cases"], key=lambda c: -c["priority"]):
                lines.append(
                    f"| {case['priority']} | {_condition_text(case['when'])} | {_dist(case['effects']['nutrition'])} | {_dist(case['effects']['damage'])} | {case['damage_source']} |"
                )
            lines += [
                "",
                "If no condition matches, use raw effects. Persistent pair clearance overrides an active base damage distribution to 0 ± 0 after case selection.",
            ]
        else:
            lines.append(
                "Use raw effects; persistent pair clearance can override base damage to 0 ± 0."
            )
        lines += [
            "",
            "### English sensory descriptions",
            "",
            f"Raw: {x['public']['raw_description']}",
            "",
            "| Priority | State condition | Description |",
            "| --- | --- | --- |",
        ]
        for case in sorted(
            x["public"]["state_descriptions"], key=lambda c: -c["priority"]
        ):
            lines.append(
                f"| {case['priority']} | {_condition_text(case['when'])} | {_pipe(case['text'])} |"
            )
        for op, text in x["public"]["operation_descriptions"].items():
            lines.append(f"| fallback | Last operation: {op} | {_pipe(text)} |")
    names = {x["id"]: x["display_name"] for x in ingredients}
    lines += [
        "",
        "## Pair interactions",
        "",
        "Both components must be present during the current operation. No helper preprocessing is required. Only the target base hazard is cleared; the helper retains its own effects and nutrition is unchanged.",
        "",
        "| ID | Unordered pair | Current operation | Target base hazard | English public event |",
        "| --- | --- | --- | --- | --- |",
    ]
    for pair in interactions:
        targets = ", ".join(names[e["target_ingredient"]] for e in pair["effects"])
        trigger = pair["trigger"]
        lines.append(
            f"| [{pair['id']}](../content/interactions/{pair['id']}.json) | {' + '.join(names[x] for x in pair['ingredients'])} | {trigger['operation']} >= {trigger['min_duration']} | {targets} | {_pipe(pair['public_event'])} |"
        )
    lines += ["", "## Unresolved package decisions", ""] + [
        "- " + x + "." for x in manifest["open_decisions"]
    ]
    lines += [
        "",
        "The accepted world/run settings are separate in configs/default.json. See the [decision register](07-decisions.md) for remaining harness and research choices.",
        "",
    ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("validate")
    render = sub.add_parser("render")
    render.add_argument("--check", action="store_true")
    bundle = sub.add_parser("bundle")
    bundle.add_argument(
        "--output", type=Path, default=ROOT / "build/catalogue.bundle.json"
    )
    args = parser.parse_args()
    try:
        manifest, ingredients, interactions, schema = load_package()
        payload = build_bundle(manifest, ingredients, interactions)
        check_schema(payload, "bundle", schema)
        if args.command == "render":
            path = ROOT / "docs/03-ingredients-and-rules.md"
            expected = render_catalogue(manifest, ingredients, interactions)
            if args.check:
                if not path.exists() or path.read_text(encoding="utf-8") != expected:
                    raise ContentError(
                        "Generated catalogue is stale; run python tools/content.py render"
                    )
                print("Generated catalogue matches canonical JSON.")
            else:
                path.write_text(expected, encoding="utf-8")
                print(f"Rendered {path.relative_to(ROOT)}")
        elif args.command == "bundle":
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(
                json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False)
                + "\n",
                encoding="utf-8",
            )
            print(f"Wrote {args.output}")
        print(
            f"Valid {manifest['status']} content: {len(ingredients)} ingredients, {len(interactions)} interactions; SHA-256 {fingerprint(payload)}"
        )
        return 0
    except (ContentError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
