# Coding agent entry point

These instructions are for agents developing this repository. They are not experimental player instructions and must never be injected into Dungeon Gourmet play sessions.

## Read first

1. [README](README.md): current status and document map.
2. [Cross-harness onboarding](docs/09-coding-agent-onboarding.md): setup, validation, and handoff.
3. [Decision register](docs/07-decisions.md): confirmed design versus open choices.
4. [Implementation plan](docs/05-implementation-plan.md): next milestone and acceptance criteria.
5. For content work, [content contract](docs/08-content-contract.md) and [manifest](content/catalogue.json).

## Current boundary

The repository contains specifications, canonical JSON content, schema validation/loading, a generated catalogue, and content tests. It has no gameplay simulator, FastAPI routes, experimental harness, or experiment results yet. Do not describe tooling checks as gameplay validation. Start implementation only within the task the user actually requests.

## Working rules

- Use English in all committed documents, code-facing descriptions, names, assets, schemas, prompts, agent messages, and simulator I/O. The owner's planning conversation may be Chinese.
- Canonical content is content/catalogue.json plus its listed ingredient/interaction files. Edit those JSON files, then regenerate docs/03-ingredients-and-rules.md; never hand-edit that generated file.
- Preserve confirmed decisions. New defaults remain labeled proposals until approved. Do not silently resolve open research or balance choices.
- Keep the future FastAPI service local and its simulation core independent. Do not add a hosted platform or extra services without scope justification.
- Protect public/private boundaries: player agents receive only approved schemas, player instructions, and public observations. Never expose developer docs, canonical content, internal states, private logs, or this file.
- The future experimental harness must not inherit this coding harness's memory rules, summaries, filesystem, or conversation history. Neutral workspace tools are the intended execution boundary.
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

Install requirements-content.txt in an isolated environment if jsonschema is missing. After changing JSON, run python3 tools/content.py render before the checks. Inspect generated output and relevant diffs. Report changes, validation, unresolved decisions, and the next concrete step in the handoff. Do not claim any tests that were not run.
