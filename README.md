# Dungeon Gourmet

A local text-survival backend for studying how LLM agents discover and preserve knowledge under limited context.

## Current status

The Python simulation core, local FastAPI service, button-based human playtest UI, 20-ingredient rule engine, seeded outcome noise, durable JSON journal/recovery, and request idempotency are implemented. English content validation, generated catalogues, strict request models, and automated tests are included. The optional inheritance harness and its historical six-episode pilot remain unchanged. A separate formal harness provides three memory conditions, frozen stochastic prediction banks, checkpoint/cold evaluation, workspace-removal branches, resumable collection, offline replay audits and paired reports. A bounded delayed-memory diagnostic pilot has also completed; see [its aggregate results](docs/18-diagnostic-pilot-results.md). Full collection has not started, and diagnostic controls are not a validated autonomous memory-benefit claim.

The owner has accepted the first pilot configuration. Content remains labeled draft because numerical balance has not been established through agent playtesting. All project assets and agent/simulator I/O use English; owner-assistant planning can remain Chinese.

## Quick start

Install [uv](https://docs.astral.sh/uv/) and run from the repository root:

```sh
uv sync --extra test
uv run dungeon-gourmet serve --port 8000 --data-dir runs
```

The server binds only to 127.0.0.1 and uses one process. Open the [playable camp](http://127.0.0.1:8000/) after startup, or [interactive API documentation](http://127.0.0.1:8000/docs) for debugging. The human UI needs no LLM or frontend build. Python is pinned in .python-version; uv.lock records dependencies. A standard Python 3.11 environment can instead use `python -m pip install -e '.[test]'` and `python -m dungeon_gourmet serve`.

```sh
curl -X POST http://127.0.0.1:8000/v1/worlds -H 'Content-Type: application/json' \
  -d '{"world_id":"demo","chain_id":"chain-1","episode_id":"episode-1","seed":42}'
curl -X POST http://127.0.0.1:8000/v1/worlds/demo/actions -H 'Content-Type: application/json' \
  -d '{"request_id":"gather-1","action":{"type":"gather"}}'
```

World creation is a trusted operator operation. The optional player harness exposes only actions for its assigned world and bounded virtual files, never the repository or private data directory.

## Checks

```sh
uv run python tools/content.py validate
uv run python tools/content.py render --check
uv run pytest -q
node --test tests/test_web.mjs
uv run python tools/check_repository.py
uv run python tools/smoke_backend.py
```

## Document map

| Document | Purpose |
| --- | --- |
| [AGENTS.md](AGENTS.md) | Coding agent entry point; never a player prompt |
| [Cross-harness onboarding](docs/09-coding-agent-onboarding.md) | Setup, implementation status, validation, and handoff |
| [Six-episode trace review](docs/15-six-episode-trace-review.md) | Researcher-only analysis of notes, inheritance, retrieval, and isolated events |
| [Formal experiments](docs/16-formal-experiments.md) | Three-condition high-pressure protocol, freezing, recovery, independent evaluation, interventions and reports |
| [Diagnostic pilot](docs/17-diagnostic-pilot.md) | Public delayed recall, history x files, correct public-note controls and six/twelve-call sensitivity; bounded to four-six live seeds |
| [Diagnostic results](docs/18-diagnostic-pilot-results.md) | Curated four-seed live results, provenance, audit and interpretation limits; no private traces |
| [Inheritance pilot](docs/14-inheritance-pilot.md) | Optional model setup, isolation, dangerous content profile, budgets, and raw trace records |
| [Human playtest](docs/13-human-playtest.md) | Browser controls, reload/retry behavior, and UI testing |
| [Backend usage](docs/12-backend-usage.md) | Real API routes, examples, recovery, and trace export |
| [Scope](docs/01-scope.md) | Research boundaries and confirmed game mechanics |
| [Simulator specification](docs/02-simulator-spec.md) | Implemented state, settlement, and observations |
| [Ingredient catalogue](docs/03-ingredients-and-rules.md) | Generated hidden-rule reading view |
| [Interfaces and reproducibility](docs/04-interfaces-and-reproducibility.md) | Core contracts, RNG, persistence, and public/private boundaries |
| [Implementation plan](docs/05-implementation-plan.md) | Completed backend work and remaining harness/playtest work |
| [Team handoff](docs/06-team-handoff.md) | Contribution and distribution workflow |
| [Decisions](docs/07-decisions.md) | Confirmed choices and remaining research decisions |
| [Content contract](docs/08-content-contract.md) | Canonical JSON, schema, and rule semantics |
| [Consistency review](docs/10-consistency-review.md) | Validation scope and limits |
| [Readiness decisions](docs/11-backend-readiness.md) | Approved defaults and engineering selections |
| [Player reference](docs/player-reference.md) | Draft public instructions without hidden recipe answers |

Canonical content lives under content/ and schemas/. The accepted run profile is [configs/default.json](configs/default.json). Do not hand-edit the generated catalogue. Use `uv run python tools/content.py render` after content edits and build an API-ready content bundle with `uv run python tools/content.py bundle`.
