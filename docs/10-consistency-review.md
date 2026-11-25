# Documentation and asset consistency review

Reviewed on 2026-11-25. This review covers current repository documents and authored content, not historical Git revisions or gameplay behavior.

## Inventory and authority

- README and AGENTS.md define the repository map and development entry point.
- The ordered content manifest lists 20 ingredient files and 10 interaction files. Unlisted JSON assets are rejected.
- JSON Schema 1.0.0 and the semantic loader define structural and cross-record constraints.
- The ingredient catalogue is generated from canonical JSON; a check detects stale Markdown.
- The player reference is separate from developer/researcher documents and does not include recipe answers.
- Content tooling and its dependency are present; a gameplay simulator, HTTP service, and experimental harness are still absent.

## Corrections made

Removed the prose-only configuration sketch and replaced it with strict JSON records. Removed claims that no content loader exists. Aligned scope, interfaces, implementation plan, handoff, and decisions with the new asset paths and actual implementation status. Consolidated draft state/description precedence in the content contract. Added cross-harness onboarding and explicit separation of coding instructions from experimental player inputs.

## Validation performed

The package passes structural and semantic validation. The generated document matches its sources. The content contract suite contains 18 passing tests covering malformed parameters/fields/operations, duplicate keys/identities, invalid flags/priorities, bad pair references/targets, non-finite numbers, unlisted assets, frozen-status requirements, bundle roundtrip, and generated parity. Repository checks verify local document links, English-language lint, source/generated parity, and basic player-reference separation. Whitespace checks pass.

Manual review covers rule translation, source-of-truth consistency, English terminology, reading order, developer/player separation, and the distinction between implemented tooling and proposed gameplay. Existing raw parameters, named processing thresholds, pair identities, and target effects were preserved while formalizing the data model.

## Limits and remaining decisions

Validation cannot prove game balance, statistical identifiability, prose quality, future process isolation, or runtime correctness. Health/hunger intervals, survival/foraging budgets, same-species pairing, rounding/correlation, inherited-note overflow, and formal experiment conditions remain open in the decision register. The ruleset stays draft; no gameplay success or research result is claimed.

Run tools/check_repository.py and the checks in AGENTS.md after changes. This dated report records the review at this revision; current command results take precedence if the repository changes later.
