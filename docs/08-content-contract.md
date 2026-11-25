# Content format and loading contract

Schema version: 1.1.0. Content version: 0.3.0 (draft pilot). This is the data/authoring contract used by the implemented simulator. All documents, names, cues, and tool I/O use English.

## Canonical assets

```text
content/catalogue.json             Version, semantics, open decisions, ordered file manifest
content/ingredients/<id>.json      One ingredient per file
content/interactions/<id>.json     One explicit unordered pair rule per file
schemas/content.schema.json       JSON Schema Draft 2020-12
src/dungeon_gourmet/content.py    Shared validation/loading/rendering library
tools/content.py                  Compatibility authoring CLI
docs/03-ingredients-and-rules.md   Generated reading view; never edit by hand
```

The manifest, ingredient files, and interaction files are the only authored content truth. The generated catalogue is a review view, not a second rule source. Do not parse Markdown or interpret research_notes as code.

One ingredient per file minimizes merge conflicts and keeps state rules beside the item's English cues. A single compiled bundle removes file-path handling from an eventual API consumer. Manifest order is the stable display order, not a rule priority or gathering weight. Adding an asset without listing it is an error, not silent discovery.

## Versioning and strict parsing

schema_version describes the structure/semantics understood by the loader. content_version describes a particular authored ruleset. They are separate semantic-version strings. A change to evaluation semantics or field meanings needs a new compatible schema/engine version; a rule or parameter change needs a content version change and a new experiment chain. Do not silently reinterpret an old version.

Package status is draft or frozen. A frozen package cannot list open decisions. Validation does not make draft balance final. No production ruleset has been frozen.

The schema rejects unknown fields, invalid operations, negative means/stds, missing required fields, malformed IDs, and wrong document kinds. The loader additionally rejects non-finite numbers (including exponent overflow), duplicate JSON keys, unlisted files, escaping paths, duplicate IDs/names/priorities, unknown flags, contradictory conditions, invalid pair references/targets, and duplicate unordered pair rules.

Use plain JSON: no comments, trailing commas, NaN/Infinity, executable expressions, or stringified formulas. Distribution fields are explicit numeric mean/std pairs. Zero std returns the mean without consuming randomness. JSON Schema structural validation alone cannot enforce cross-file invariants; use the semantic loader as well.

## Ingredient structure

| Field | Meaning |
| --- | --- |
| kind / schema_version | ingredient and the exact supported format version |
| id / display_name / category | Stable machine identity, English public name, and descriptive category |
| research_notes | Developer-only rationale; never executed or sent to an agent |
| raw_effects | Nutrition and damage Normal(mean,std) parameters before processing |
| raw_damage_source | none, base, or processing; used to scope neutralization |
| flags | Declared initially-false flags; all are persistent within a source component |
| processing_rules | Explicit operation/duration/flag conditions and latched flag changes |
| effect_cases | Conditions, unique numeric priority, complete effect parameters, and damage source |
| public | Raw description, operation fallback descriptions, and prioritized state descriptions |

Conditions have all_flags and none_flags arrays: every required flag must be set and every excluded flag unset. Empty arrays impose no condition. There is no arbitrary Boolean/expression language.

Example: [Mistcap](../content/ingredients/mistcap.json) provides a minimal threshold rule. [Thornroot](../content/ingredients/thornroot.json) demonstrates sequence conditions and irreversible flags. [Frostcap](../content/ingredients/frostcap.json) demonstrates two thresholds with explicit harmful-state precedence.

## Transition and effect evaluation

The manifest's semantics object fixes these choices explicitly:

1. Evaluate all processing-rule conditions against the same pre-operation component flags and the current operation's duration. Durations are single-action thresholds, not accumulated time.
2. Union all matching set_flags results into the persistent state simultaneously. Array order cannot make a new flag satisfy another rule in the same operation. There are no clear_flags operations in flags_v1.
3. Select the highest-priority matching effect_case, or raw_effects if no case matches. Higher numbers win; ties are rejected. Derive parameters from persistent state rather than applying arithmetic bonuses repeatedly.
4. Apply a matching pair after both source components have been processed. Latch base-hazard clearance on the target source component. If its currently selected damage_source is base, override damage to mean=0/std=0. A processing-source hazard takes precedence and survives clearance; nutrition and the helper's effects remain unchanged.
5. On successful eating, draw component outcomes independently, clip each draw at zero, then sum nutrition and damage separately. Cooking/inspection do not sample effects. Nutrition/damage are independent within and across components. Values remain floating point without rounding; these choices are explicit in schema 1.1.0 semantics.

Persistent clearance is tracked by the engine separately from ingredient flags; a new component starts uncleared. Reprocessing never removes provenance. For example, Cinderseed may be cleared and later develop a roasting hazard; that new processing-source distribution is not removed by the stored base clearance.

## Pair structure

An interaction lists exactly two distinct ingredient IDs, a current-operation trigger, an effect list, an English public event, and research notes. The current effect allowlist contains only neutralize_base_damage with a target_ingredient. The target must be a participant with a declared raw base hazard. There is one rule per unordered pair in schema 1.1.0; add new effect types through an explicit contract change, not free text.

Example: [p01](../content/interactions/p01.json). Pair matching ignores input order. Both ingredients must be in the same dish during the triggering operation; separate previous processing is insufficient. The public event is emitted on each qualifying operation, but repeated matches only retain the same clearance flag and never subtract more damage.

The two-source-portion game constraint remains separate from the two distinct identities used in interaction definitions. A dish can initially contain two distinct portions of the same species, with normal additive effects and no implicit pair bonus.

## Deterministic public descriptions

Select the highest-priority matching public.state_descriptions entry. If none matches, use operation_descriptions for the component's last operation; if it has no operation, use raw_description. Pair public events are separate observations, not safety labels. A later state cue describes the current state, rather than promising that a transition just happened.

This replaces the earlier catalogue's incomplete fallback-cue dispatch with an explicit proposal. Exact health/hunger templates and dish-level wording are still outside the ingredient package. No internal flag, priority, distribution, or damage_source may leak through the public API. Public fields are selectively projected by the observation layer; do not return an entire ingredient object because it contains a public subsection.

## Commands

From the repository root, using Python 3.10+ for the content tools:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-content.txt
.venv/bin/python tools/content.py validate
.venv/bin/python tools/content.py render
.venv/bin/python tools/content.py render --check
.venv/bin/python tools/content.py bundle --output build/catalogue.bundle.json
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python tools/check_repository.py
```

On Windows use the corresponding interpreter at .venv/Scripts/python.exe. If your environment already provides the pinned dependency, python3 can run the same tools directly. The simulator requires Python 3.11. These commands install content-only dependencies; use uv sync --extra test for the full backend.

## API loading boundary

The bundle has kind=bundle and embeds complete ingredients/interactions instead of file paths. It preserves schema_version, content_version, status, language, semantics, and open_decisions. The same compound schema validates it. SHA-256 fingerprints are computed from canonical sorted JSON; source file layout and editor schema hints are not part of the bundle.

```python
# Trusted developer loading example; never expose this content to a player.
from dungeon_gourmet.content import load_bundle

catalogue = load_bundle("build/catalogue.bundle.json")
ingredients_by_id = {item["id"]: item for item in catalogue["ingredients"]}
mistcap = ingredients_by_id["mistcap"]
nutrition_parameters = mistcap["raw_effects"]["nutrition"]
```

load_bundle validates both the schema and semantic references. Load once at service startup, before accepting play requests; fail clearly on incompatible/invalid data. Treat the result as immutable researcher data. The simulator uses this shared loader and implements the documented transition semantics. tools/content.py remains compatible for authoring workflows. The API does not expose raw content.

## Adding content

1. Copy a representative ingredient JSON and assign a unique stable id/display_name.
2. Define raw parameters, declared flags, transitions, full effect cases, priorities, and English sensory descriptions.
3. Add its relative path to catalogue.json. Pair rules live in their own listed files and reference IDs, not names.
4. Update the content version when committing a behavior-changing revision. Keep status=draft until review and playtesting resolve the listed decisions.
5. Validate, regenerate the reading view, run contract tests/repository checks, and inspect the generated document.

Do not add unrelated world configuration, gathering weights, full run state, memories, or agent instructions to ingredient records. Those assets need their own contracts when their design is settled.

## Standards references

The schema uses [JSON Schema Draft 2020-12](https://json-schema.org/draft/2020-12). Tooling uses the documented [jsonschema validator API](https://python-jsonschema.readthedocs.io/en/stable/validate/) plus explicit cross-record checks. Neither source specifies this project's game rules.
