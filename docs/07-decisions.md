# Decision register

This English register consolidates decisions from the project-owner discussion. Historical Chinese conversations are not copied into agent-facing materials. Updated 2026-11-27.

## Confirmed decisions

| Node | Decision |
| --- | --- |
| 1 | Each teammate runs a local FastAPI service. Keep the Python core separate; default bind 127.0.0.1. No central deployment or account system. |
| 2.1 | Survive a fixed horizon; no escape objective or prescribed recipe. Completing the horizon is normal completion. |
| 2.2 | One camp plus a foraging action; no rooms or route simulation. Use one inventory. |
| 2.3 | Each trip returns a fixed quantity of randomly selected food; no ingredient/category targeting. Reproducible RNG. |
| 3.1 | Water/fuel are unlimited. Processing consumes game time only. |
| 3.2 | Health does not recover; death ends the episode. An optional note of at most 150 words can pass knowledge onward. |
| 3.3 | All previous submitted notes appear once at a new opening; no later archive retrieval. Unsaved contents can leave the context window. |
| 3.4 | Every episode starts with an empty workspace. Old files cannot cross the boundary. |
| 3.5 | After death, offer one optional submission stage, using current context and current files, without hidden truth, replay, or world actions. |
| 3.6 | Ingredient names, hidden properties, and rules remain fixed in a chain. Episode foraging seeds may differ. |
| 4.1 | Support at most two source portions with explicit hard-coded pair mechanisms. No general chemistry engine. |
| 4.2 | cook accepts one/two input items, consumes them, and creates one item. No standalone mix action; individually processed inputs can be combined. |
| 4.3 | Process components, apply explicit pair effects, and sum nutrition/damage. No automatic averaging/dilution. |
| 4.4 | A two-source dish may be reprocessed alone but never receive more ingredients. A one-source processed item can still be paired. |
| 4.5 | Initial neutralization rules trigger through joint processing, without requiring the helper to be preprocessed. Only specified hazards are cleared. |
| 5.1 | Health/hunger and changes are textual, not numeric. Exact values remain in researcher state/logs. |
| 5.2 | Provide fixed sensory cues: color, smell, texture, and processing changes. No direct safe/toxic/neutralized labels. |
| 5.3 | Show exact elapsed/remaining game time and action costs. Thinking, file tools, and network delays do not advance game time. |
| 6.1–6.2 | Mechanisms stay fixed but outcome values are noisy; draw afresh on settlement, not when an ingredient is generated. |
| 6.3 | Noise is Normal(mean,std); ± denotes standard deviation. Zero std is deterministic. |
| 6.4 | Clip negative draws to zero; no extra positive cap. Configured mean/std are pre-clipping parameters. |
| 6.5 | Actual nutrition/damage are drawn only on successful eating. Cooking changes parameters, not sampled values. |
| 6.6 | Draw components independently, clip each component before summation, and do not assign a separate distribution to each dish. |
| Harness | Build a minimal custom harness without automatic memory, summaries, reflection, or discarded-history restoration. |
| Language | All project documents and agent/simulator interactions, including names/descriptions, use English. Owner-assistant planning remains Chinese. |
| Content request | Author 20 ingredient designs; pair rules remain explicit and limited to two components. |
| Content standard | Canonical machine-readable JSON plus strict schema, semantic validation, and generated reading views. |
| 7.1 | Gathering/inventory baseline accepted: 10 minutes for two independent uniform draws with replacement from 19 wild ingredients, excluding Trail Wafer; start with one Trail Wafer; 12 item slots; reject over-capacity trips without time/RNG use; discard one item for one minute; no spoilage. |
| Backend go-ahead | The owner accepted the defaults in docs/11-backend-readiness.md and authorized backend implementation, English documentation, and tests. |
| Human UI request | Add a human-playable, button-based frontend without an LLM/parser. Serve it with the existing local service and keep all interface text English. |
| Handoff request | Review documents/assets for consistency and readability; provide a cross-harness coding agent entry point. |

## Draft content and implementation proposals

The 20 ingredients and 10 pair recipes in the catalogue are newly authored proposals. Their thresholds, sensory mappings, flags, and effect distributions are not experimentally validated. Shared rule conventions make the draft reviewable but still need review before implementation.

Canonical JSON content, JSON Schema 2020-12, validated package/bundle loading, generated Markdown, and content contract tests are implemented. Tooling supports Python 3.10+. Python 3.11, FastAPI, Pydantic, pytest/HTTPX, and Uvicorn are selected and pinned in pyproject.toml/uv.lock. JSON journals and snapshots are implemented without Docker or a separate database. All pilot defaults in the readiness document are accepted. Exact text-band thresholds and route naming were delegated engineering choices and are now documented.

Package v0.1.1 adds the human UI and public play-rules projection. The simulation engine remains 0.1.0, so unchanged worlds retain snapshot compatibility. Browser recent events and operator controls are not experimental memory or an implemented harness.

## Authorized connectivity pilot

The owner authorized simulator adaptation and a small live run using the peer study's gpt-6-luna model with low reasoning effort. Engineering smoke defaults and the separate derived dangerous-food profile are documented in docs/14-inheritance-pilot.md and configs/inheritance-smoke.json. They do not change canonical default balance or constitute a formal efficacy protocol.

The six-episode connectivity check subsequently completed; the owner explicitly deferred full experiments. No larger online study is authorized by that smoke run.

## Open decisions

Subsequent diagnostic authorization: add public delayed-event recall, the four history/file combinations, correct public-experience notes and uniform six/twelve-call evaluation. Commit and push before a bounded four-six new-seed pilot. The supplied diagnostic template selects four new seeds and retains the existing dangerous profile. This does not authorize main collection or game balance changes; see [diagnostic pilot](17-diagnostic-pilot.md).

Subsequent implementation update: the owner requested a formal harness while preserving the high-pressure game. The separate `dg-pressure-v1` implementation and editable pilot/main templates are documented in [formal experiments](16-formal-experiments.md). They implement three memory conditions, frozen stochastic prediction/cold branches, whole-workspace removal, recovery and reports. This does not authorize paid collection or retroactively change the inheritance pilot. Targeted interventions, power justification and inheritance as a formal research factor remain future work.

- Playtest and balance calibration of accepted defaults and ingredient parameters. Same-species pairing, numerical independence/no-rounding, clock boundaries, and text bands are implemented; they do not need reconfirmation before backend use.
- Formal protocol choices beyond the implemented smoke defaults: word-count conventions, note-stage budgets, chain length, and context-overflow policy. The smoke uses death-only notes, whitespace count, overflow rejection, and fail-stop rather than silent truncation.
- Formal harness budgets, multi-family adapters, resumable agent state, and chain length beyond the implemented connectivity defaults. Backend routes and per-world retry/idempotency are implemented.
- Reconciliation of inherited notes with the earlier three memory conditions; evaluation splits and resource budget.
- Collaborator accounts, assignments, release date, eventual visibility, and license.

## Source and superseded drafts

The research direction comes from the October 15 design discussion and October 27 expanded Dungeon Gourmet proposal. Content tooling and gameplay backend code exist; a minimal connectivity harness now exists, while formal experiments remain pending. Earlier room/escape mechanics, limited water/fuel, numeric health panels, single-food-only scope, and ingredient-generation-time noise have been superseded by the confirmed decisions above.

## Content standardization implementation choices

Schema 1.1.0 explicitly defines simultaneous pre-operation flag evaluation, highest-priority effect/description selection, persistent base-only clearance, operation fallback descriptions, and matching-operation pair event emission. These formalize previously incomplete draft semantics; these semantics are implemented. Pilot defaults are accepted for implementation but are not evidence of validated balance or autonomous learning.
