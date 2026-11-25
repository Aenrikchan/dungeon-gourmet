# Dungeon Gourmet

A text survival simulator for studying how LLM agents discover, organize, preserve, and use knowledge under limited context.

## Status

Specifications and content tooling are available. No gameplay simulator, FastAPI routes, experimental harness, or experiment results exist yet. Confirmed design choices are recorded in [Decisions](docs/07-decisions.md). Numerical values and ingredient rules remain draft content for review and playtesting. Canonical JSON is schema-validated; the human catalogue is generated from it.

All project documentation, ingredient names, descriptions, tool schemas, prompts, agent messages, simulator requests/responses, errors, and narrative feedback use English. Planning conversations with the project owner remain in Chinese.

## Current design

- Each teammate runs a local FastAPI service; the Python simulation core is independent of HTTP.
- One camp, random foraging, unlimited water and fuel, and no combat or map navigation.
- A fixed survival horizon; health never regenerates and death ends an episode.
- Cooking accepts one or two whole portions, produces one item, and supports explicit pair interactions.
- Health and hunger are described in words. Game time and action durations are exact.
- Nutrition and damage are sampled only when food is eaten, using zero-clipped Gaussian noise independently across components.
- A minimal custom harness provides tools and a sliding context window, without automatic memory or summarization.
- Each episode starts with an empty workspace. Optional notes of at most 150 words are the only cross-episode knowledge channel; earlier notes appear once at the next opening and cannot be retrieved afterward.

## Documents

| Document | Audience and purpose |
| --- | --- |
| [Coding agent onboarding](docs/09-coding-agent-onboarding.md) | Developers using any harness: start at [AGENTS.md](AGENTS.md) |
| [Content contract](docs/08-content-contract.md) | Developers: JSON fields, evaluation semantics, validation, and API bundle loading |
| [Scope](docs/01-scope.md) | Team: goals and implementation boundaries |
| [Simulator specification](docs/02-simulator-spec.md) | Developers: state, actions, timing, visibility, and lifecycle |
| [Ingredient catalogue](docs/03-ingredients-and-rules.md) | Researchers/developers: 20 ingredients, hidden rules, noise parameters, and 10 pair interactions |
| [Interfaces and reproducibility](docs/04-interfaces-and-reproducibility.md) | Developers: API boundaries, snapshots, RNG, and logs |
| [Implementation plan](docs/05-implementation-plan.md) | Team: ordered milestones and acceptance criteria |
| [Team handoff](docs/06-team-handoff.md) | Contributors: review and distribution workflow |
| [Decisions](docs/07-decisions.md) | Team: confirmed choices and unresolved questions |
| [Backend readiness](docs/11-backend-readiness.md) | Team: remaining blocking choices and recommended defaults |
| [Consistency review](docs/10-consistency-review.md) | Team: completed review, corrections, validation, and remaining limits |
| [Player reference](docs/player-reference.md) | Future agents: English task/tool reference without rule answers |

The ingredient catalogue and other developer documents contain hidden ground truth. Do not expose the repository to experimental agents. Only the player reference, approved tool schemas, and public observations belong in their interface.

## Technology direction

FastAPI and a separate Python simulation core are confirmed. Canonical content now uses JSON and JSON Schema 2020-12, with jsonschema-based validation and unittest contract checks. Content tooling supports Python 3.10+; Python 3.11+, Pydantic, pytest, and HTTPX remain proposed gameplay choices. Storage, packaging, gameplay versions, and routes are not finalized. Docker and SQLite are not requirements.

## Content checks

See the onboarding guide for isolated-environment setup. From the repository root:

```sh
python3 tools/content.py validate
python3 tools/content.py render --check
python3 -m unittest discover -s tests -v
python3 tools/check_repository.py
```

Use `python3 tools/content.py render` after editing JSON, and `python3 tools/content.py bundle` to create an API-ready bundle under ignored build/. Do not edit the generated catalogue by hand.
