# Team handoff and contribution guide

## Current handoff

This repository contains a playable local simulator backend with a bundled button UI, plus content tooling, specifications, and tests. All 20 ingredient entries and 10 pair interactions are draft developer content. Each teammate will run a local FastAPI instance; no central service is planned. Backend installation uses the pinned uv/Python environment or a Python 3.11 package install; see the backend usage and onboarding guides.

The repository is private. No collaborators have been invited and no messages or release announcements have been sent. A public license has not been selected.

## Language policy

Use English for developer/research documents, ingredient IDs/names/descriptions, rule explanations, prompts, schemas, tool descriptions, requests/responses, agent messages, symptoms, errors, and release instructions. Owner-assistant planning can remain Chinese. Do not put Chinese aliases into experimental observations as an extra clue.

## Coding agent entry

Direct any coding harness to read [AGENTS.md](../AGENTS.md), then the [cross-harness onboarding guide](09-coding-agent-onboarding.md). These development instructions are never player prompts.

The human playtest guide is docs/13-human-playtest.md. The page uses no model API or frontend build. For UI work, keep assets in the bundled web/ directory, use only public response data, and run the dependency-free Node helper tests in addition to Python checks.

## Contribution workflow

Branch from main for a focused change, such as feat/simulator-core, feat/ingredient-rules, or docs/player-reference. A PR states behavioral changes, affected rules, and validation. Review changes to settlement or rule semantics before merging. A frozen experiment configuration is immutable; rule changes start a new ruleset/chain.

## Ingredient contribution checklist

1. Stable English key and display name; exactly one source portion per ingredient component.
2. Raw nutrition/damage mean/std and every state-dependent override.
3. Explicit allowed operations, single-action thresholds, flag priority, and irreversibility.
4. English sensory cues that do not reveal safety or numerical effects.
5. Pair target, current operation, trigger duration, helper costs, persistence, and heat-hazard exceptions.
6. Boundary, order reversal, repeated processing, pair-input order, and save/restore examples.
7. Clear separation of hidden rule data and public text.

Author JSON according to the [content contract](08-content-contract.md), list it in the manifest, validate, then regenerate the catalogue. Do not hand-edit the generated Markdown. Use the allowlisted flag/effect semantics; do not add eval expressions, free-form judges, or model-based outcomes. A new effect type needs a schema/engine review and meaningful checks.

## First release checklist

- Clean local installation and startup, dependency versions, and API usage.
- Separate player reference and hidden developer catalogue.
- Reviewed content, world configuration, survival/failure trajectories, and public trace examples.
- Save/restore and seeded determinism checks.
- Known limits: atomic actions, no delayed toxicity, two source portions maximum, coarse health/hunger text, and draft balance until piloted.
- Tag/release notes match the tested commit; no credentials, personal data, or generated run archives are committed.

Agents receive public tools and the player reference, not repository access. Developer access to truth must not become an agent filesystem or debugging endpoint.
