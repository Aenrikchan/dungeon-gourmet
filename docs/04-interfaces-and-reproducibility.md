# Interfaces and reproducibility

Status: proposed module/API structure, confirmed behavioral boundaries. Content tooling exists under tools/; no gameplay application or HTTP routes exist.

## Suggested modules

```text
src/dungeon_gourmet/
  models.py         Actions, state, public observations, errors
  config.py         Validated content/world configuration
  rules.py          Explicit ingredient and pair handlers
  simulator.py      Validation and atomic settlement
  observation.py    English public projections and templates
  persistence.py    Snapshots and separate event streams
  api.py            Local FastAPI routes
content/            Canonical researcher-only ingredient and pair JSON
schemas/            Machine-checkable content format
tools/              Existing validation, rendering, and bundle loading
configs/            Future world/run configuration (not created yet)
tests/              Rules, transitions, visibility, and reproducibility
```

## Core contract

- reset(config, seed) -> public Observation.
- step(Action) -> public StepResult containing observation, public events, terminal status, and errors.
- snapshot()/restore(): trusted researcher/runtime operations, not agent tools.
- export_trace(): researcher-only internal data.

The canonical content contract is documented in [Content format](08-content-contract.md); use tools.content.load_package or load_bundle rather than parsing prose. Route paths, public field names, storage, and packaging remain open. FastAPI uses explicit public response models; never serialize an internal state object and rely on a client to hide fields. All schemas, prompts, errors, names, text, and agent I/O use English.

Example request:

```json
{"type":"cook","item_ids":["item-003","item-004"],"operation":"boil","duration":5}
```

One or two accessible, distinct input instances are consumed and one new item is created. source_portion_count persists across processing. Two-source dishes may be cooked alone but never combined with another input. Validate before removing inputs, assigning IDs, or drawing randomness.

Suggested errors: invalid_action, unknown_item, not_accessible, inventory_full, terminal. Invalid requests cannot change the world. Parser failures and narration failures are separate from learning failures.

## RNG and snapshots

Use explicit independent foraging and eating-effect RNG streams. Non-gather actions do not consume the foraging stream. Only successful eat consumes effect draws; zero std needs no draw. Fixed draw order must be documented before implementation. Never use wall-clock randomness.

Snapshots contain schema/ruleset versions, config fingerprint, chain/episode IDs, all mutable world/component states and histories, RNG states, next instance/event IDs, elapsed time, and counters. JSON is proposed; do not use pickle for distributed saves. Reject incompatible fingerprints rather than silently changing rules.

Continue with A+B directly and compare with A, save/restore, then B. States and gameplay events must match exactly, excluding wall-clock log metadata. Ordinary restore must restore the matching episode workspace/context and must not inject inherited notes again.

## Eating effects

Apply component processing and explicit pair rules before deriving eating distributions. Sample components independently, clip each result at zero, and sum nutrition/damage separately. Complete clearance uses damage mean=std=0. Do not replace this with one combined normal draw followed by clipping.

The internal trace records distribution parameters, actual draws, clipped effects, and actual state changes after bounds. Public events expose none of those numbers.

## Public/private events

Record run/chain/episode identity, action/event indices, game time, config fingerprint, input and validation outcomes. Private events add rule matches, exact state/effect changes, and sampling metadata. Public events contain only what the agent actually saw. IDs must be stable counters rather than timestamps.

Health/satiety and deltas are English descriptions. Game time and action cost are exact. inspect provides sensory cues but not safety, hidden toxicity, neutralization flags, thresholds, or effect distributions. Error details and debugging endpoints must obey the same boundary.

## Inheritance lifecycle

1. Start a chain with immutable rules; start each episode with a fresh world and empty agent workspace.
2. Insert all prior submitted notes once at the opening, as ordinary context.
3. Run with an explicit sliding window. No automatic summary or history restoration.
4. On death, stop world tools. Offer one optional note stage; allow bounded reads of current files but not discarded history or hidden truth.
5. Accept one agent-authored English note of at most 150 words, or skip. Archive privately and destroy agent-accessible episode state.
6. Start a new episode. Do not expose old files, caches, process sessions, logs, or the note archive as tools.

The exact word counter, overflow policy, note-stage budget, non-death behavior, retry/idempotency rules, and history-over-context-limit behavior remain open. Do not silently truncate or summarize an ever-growing note archive.
