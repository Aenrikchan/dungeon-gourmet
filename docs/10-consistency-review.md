# Documentation and asset consistency review

Reviewed on 2026-11-25 after backend v0.1.0 implementation. This report covers the current source, documentation, configuration, and authored assets, not historical Git revisions or formal research outcomes.

## Implemented inventory

The repository contains a pure Python simulation core, strict FastAPI adapter, approved run configuration, 20 canonical ingredient records, 10 pair rules, JSON Schemas, shared validated content loading, generated catalogue/OpenAPI, durable journal/recovery, and tests. The experimental LLM harness and inherited-note orchestration are absent and explicitly labeled as future work.

AGENTS.md and cross-harness onboarding define the coding-agent entry point. Player instructions are separate from developer/researcher materials. All project text, names, cues, errors, and agent/simulator I/O are English. Owner-assistant planning remains Chinese.

## Consistency corrections

Specifications and the decision register now reflect approved 600-minute/300-action survival limits, hunger drain 0.5, starvation damage 1 per minute, same-species combinations, independent floating-point effects, exact horizon rejection, and the engineering-selected text bands. Canonical content schema 1.1.0/content 0.3.0 records the accepted independence/no-rounding semantics. The default run profile and generated schema are distinct from ingredient content.

Moved the shared content library into the installable package while retaining tools/content.py compatibility. Removed obsolete claims that no simulator or service exists. Added real startup, route, snapshot/retry, log-export, and package instructions. No existing harness or automatic memory is implied by backend chain/episode labels.

## Validation performed

- Full suite: 101 passing content, rule, state-machine, API, recovery, concurrency, and generated-contract tests.
- All 10 pair rules checked at their trigger boundary and with reversed input order. Sequence errors, irreversible states, harmful helpers, and reprocessing are covered.
- Gaussian cache/RNG recovery, independent streams, eating-only draws, zero noise, per-component clipping, no regeneration, fractional starvation, exact horizon and death precedence are covered.
- Concurrent duplicate requests commit once; conflicting bodies fail. Restart receipts survive. Invalid actions publish no candidate state. Ambiguous fsync failure, secondary snapshot failure, incomplete tail repair, and corrupt-complete-record rejection are covered.
- Generated catalogue, run schema, and OpenAPI match their canonical sources. English/language lint, local links, private/public field boundaries, whitespace, and Ruff checks pass.
- Real loopback HTTP smoke verifies creation, actions, duplicate replay, stop/restart, restoration, and continuation. The same smoke is run from an installed wheel outside the checkout to check packaged assets.
- Five seeded researcher-oracle trajectories reach the full default horizon. Some incur starvation damage. This proves a basic feasible trajectory, not that an uninformed agent learns or that balance is adequate.

## Limits

This implementation has been exercised on WSL/Linux with the pinned Python environment. A Windows-compatible ownership-lock branch exists but has not been run here. Snapshot compatibility requires the same Python patch, runtime platform, engine version, and content/config fingerprints. Hash chaining detects journal corruption but is not protection against a trusted operator rewriting files. Filesystem durability cannot cover every power-loss scenario.

The service is local and single-process, without tenant authentication. A later harness must restrict players to the assigned world and exclude operator/file/log access. No model API, notes, automatic memory, chain scheduling, agent-learning experiment, public release, or teammate playtest is claimed. Balance calibration and harness-specific decisions remain in the implementation plan and decision register.

This is a dated review snapshot. Re-run the checks in AGENTS.md after relevant changes; current command results take precedence over this report.
