# Coding agent entry point

These instructions are for agents developing this repository. They are not experimental player instructions and must never be injected into Dungeon Gourmet play sessions.

## Read first

1. [README](README.md): current status and document map.
2. [Cross-harness onboarding](docs/09-coding-agent-onboarding.md): setup, validation, and handoff.
3. [Decision register](docs/07-decisions.md): confirmed design versus open choices.
4. [Implementation plan](docs/05-implementation-plan.md): next milestone and acceptance criteria.
5. For content work, [content contract](docs/08-content-contract.md) and [manifest](content/catalogue.json).

## Current boundary

The repository contains a working Python/FastAPI backend, bundled button-based human UI, canonical content, strict schemas, durable world journals, idempotent requests, generated documentation, and content/core/API/UI tests. The historical inheritance harness is documented in docs/14-inheritance-pilot.md. A separate formal three-condition harness now implements frozen stochastic probes, checkpoint/cold evaluation, workspace removal, durable recovery and reporting; read docs/16-formal-experiments.md before formal harness work. These are implementation capabilities, not completed live efficacy experiments. Read docs/12-backend-usage.md for real commands/routes and docs/13-human-playtest.md for the browser UI. The human client is not the experimental harness. Do not confuse core feasibility tests with an agent learning. Work within the requested milestone.

## Working rules

For the separately authorized delayed-memory diagnostic pilot, read docs/17-diagnostic-pilot.md. Preserve the previous pressure-v1 checkout/freeze and game mechanics. Diagnostics are not authorization to start the main template or expose private simulator labels in recall notes.

- Use English in all committed documents, code-facing descriptions, names, assets, schemas, prompts, agent messages, and simulator I/O. The owner's planning conversation may be Chinese.
- Canonical content is content/catalogue.json plus its listed ingredient/interaction files. Edit those JSON files, then regenerate docs/03-ingredients-and-rules.md; never hand-edit that generated file.
- Preserve confirmed decisions. New defaults remain labeled proposals until approved. Do not silently resolve open research or balance choices.
- Keep the FastAPI service local and its simulation core independent. Do not add a hosted platform or extra services without scope justification.
- Protect public/private boundaries: player agents receive only approved schemas, player instructions, and public observations. Never expose developer docs, canonical content, internal states, private logs, or this file.
- The experimental harness must not inherit this coding harness's memory rules, summaries, filesystem, or conversation history. Neutral workspace tools are the intended execution boundary.
- Do not commit credentials, generated run data, checkpoints, virtual environments, or build bundles. Do not invite collaborators or send messages without a user request.
- Preserve content versions/fingerprints and source provenance. Meaningful rule changes require a content version change and a new experimental chain; contract changes require schema/engine version review.

## Required content checks

```sh
python3 tools/content.py validate
python3 tools/content.py render --check
python3 -m unittest discover -s tests -v
python3 tools/check_repository.py
git diff --check
```

Use uv sync --extra test for the pinned backend environment (or install -e ".[test]" in Python 3.11). Run uv run pytest -q, uv run ruff check src tests tools, and uv run python tools/smoke_backend.py for relevant backend changes. For frontend changes, also run node --test tests/test_web.mjs and manually check the browser. Runtime assets are buildless and bundled with the Python package; Node is only a developer test dependency. Content-only tools can still use requirements-content.txt. After changing JSON, run python3 tools/content.py render before the checks. Inspect generated output and relevant diffs. Report changes, validation, unresolved decisions, and the next concrete step in the handoff. Do not claim any tests that were not run.
