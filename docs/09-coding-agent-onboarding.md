# Coding agent onboarding across harnesses

Audience: teammates and their coding agents, regardless of vendor, editor, or agent framework. This guide is a developer handoff. It is never an experimental agent prompt.

## Starting in another harness

Clone the private repository with an authorized account and open its root. Some harnesses discover AGENTS.md automatically; others do not. In either case explicitly direct the coding agent to read AGENTS.md and follow its reading order. Do not assume that project instructions, hidden memories, or provider sessions transfer between tools.

A portable task opener:

> Read AGENTS.md, README.md, and docs/07-decisions.md in this repository before making changes. Report the current implementation status, relevant confirmed decisions, unresolved choices, and the checks for the requested task. For content work, read docs/08-content-contract.md. Keep committed material and agent/simulator I/O in English. Work only on the task below; do not invent simulator features or silently finalize draft balance. Task: [describe the requested change].

Replace the bracketed task with a concrete assignment. The opener supplies a reading path, not automatic memory for experimental agents.

## What exists

| Asset | Status and authority |
| --- | --- |
| AGENTS.md and this guide | Developer onboarding/instructions |
| content/catalogue.json | Canonical ordered manifest, versions, semantics, open content decisions |
| content/ingredients/*.json | 20 canonical draft ingredient records |
| content/interactions/*.json | 10 canonical draft explicit pair rules |
| schemas/content.schema.json | Strict format version 1.1.0, JSON Schema 2020-12 |
| configs/default.json / schemas/run-config.schema.json | Accepted pilot run profile and strict run schema |
| src/dungeon_gourmet/content.py / tools/content.py | Shared validated loading/rendering/export library and compatibility CLI |
| tests/test_content.py | Structural and semantic rejection/roundtrip checks |
| tools/check_repository.py | Document links, language lint, generated parity, and basic boundary checks |
| docs/03-ingredients-and-rules.md | Generated human reading view; not a second source |
| docs/player-reference.md | Draft public reference without recipe answers |
| Gameplay simulator / FastAPI / persistence | Implemented; see docs/12-backend-usage.md |
| Button-based human UI | Implemented; see docs/13-human-playtest.md; no model parsing |
| Experimental LLM harness / inherited notes | Historical connectivity pilot; see docs/14-inheritance-pilot.md |
| Formal LLM harness | Three memory conditions, frozen prediction/cold evaluation, removal, recovery and reports; see docs/16-formal-experiments.md; full collection pending |
| Delayed-memory diagnostics | Public fact recall, history x files, public-note positive control and six/twelve-call sensitivity; see docs/17-diagnostic-pilot.md; no main-study entry point |
| Diagnostic live results | Four-seed bounded pilot completed; see docs/18-diagnostic-pilot-results.md; keep private run traces ignored |

## Setup and commands

Use WSL/Linux, macOS, or Windows with a Python environment. Content tools support Python 3.10+ and pin their only direct dependency in requirements-content.txt. The backend uses pinned Python 3.11; install the complete environment with uv sync --extra test.

```sh
git clone https://github.com/Aenrikchan/dungeon-gourmet.git
cd dungeon-gourmet
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-content.txt
.venv/bin/python tools/content.py validate
.venv/bin/python tools/content.py render --check
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python tools/check_repository.py
```

Windows uses .venv/Scripts/python.exe instead. For the full backend, use uv sync --extra test and uv run dungeon-gourmet serve --port 8000 --data-dir runs. Open the service root URL to play through buttons. For UI changes run node --test tests/test_web.mjs (Node 18+, no npm dependencies). uv run pytest -q runs the Python tests; the unittest command above is only the content subset. Docker, SQLite, and provider-specific agent packages are not prerequisites.

## Common tasks

For a new ingredient, follow the content contract's checklist. Add a JSON file and manifest entry; use an existing flag-based rule pattern where possible. Generate the reading view and run checks. Extending the allowed effect language requires a schema/semantics review, not a new sentence in research_notes.

For a simulator task, first read the simulator specification, interfaces, and implementation plan. Use the validated catalogue as researcher data; keep world configuration and runtime state separate. Implement the smallest requested milestone with meaningful behavior checks. The accepted hunger, timing, inventory, and sampling policies are implemented; empirical balance remains a playtest question.

For an API consumer, build an ignored bundle with tools/content.py bundle. Use load_bundle for structural and semantic validation at startup. Do not parse Markdown or return complete hidden records to a player. The shared dungeon_gourmet.content library can be imported without invoking a CLI. See backend usage for real routes and the local server.

## Development agent versus experimental agent

A coding agent may read rules and tests to develop the simulator. A player agent must not. A coding harness's AGENTS instructions, memory, summaries, shared workspace, and old chats are not part of the research environment. The optional custom harness constructs player prompts/context explicitly, controls file access, and provides only the approved public API. Running player experiments directly inside an unrestricted coding session would violate this separation.

The inheritance protocol is intentional experiment behavior: one optional post-death note, at most 150 English words, opening-only presentation of prior notes, and a fresh workspace each episode. It is not permission to enable framework memory or automatic summaries.

## Handoff format

Conclude work with: concrete changes and authoritative paths, checks actually run, any remaining decisions or limitations, and the next actionable task. Commit reviewable content with a focused description when requested/authorized. Do not report runtime success from schema validation or statistical effectiveness from static content checks.
