# Inheritance connectivity pilot

Status: implemented engineering pilot, not a powered memory-efficacy experiment. This is a successor environment to the public peer benchmark, with a separate protocol and content fingerprint. It does not reproduce its room-world experiment or inherit its existing results.

## Setup and execution

```sh
uv sync --extra test --extra harness
uv run python tools/calibrate_inheritance.py --output runs/calibration-example
uv run python -m dungeon_gourmet.harness --config configs/inheritance-smoke.json --output runs/inheritance-example --key-stdin
uv run python tools/audit_inheritance.py runs/inheritance-example
```

The final command reads the API key without terminal echo; it is retained only in process memory. Alternatively supply OPENAI_API_KEY through the process environment. Never put credentials in configuration, prompts, logs, shell history, or version control. The runner starts and stops an ephemeral loopback HTTP server itself. Output must be a new directory. Interrupted studies are preserved for inspection; resume is deliberately unsupported and never silently starts a new episode.

## Fixed smoke protocol

- Protocol dg-inheritance-smoke-v1; one paired chain per condition, three episodes per chain, seeds 27001/27002/27003. This is six episodes, not six independent chains. Episodes in a chain are dependent.
- Same gpt-6-luna model and low reasoning effort as the peer study. Responses API, 2048 maximum output tokens, required tool use, serial tool execution, store=false, no server conversation IDs or automatic truncation, explicit prompt caching without breakpoints, and no fallback model.
- An explicit suffix of whole historical tool exchanges uses at most 3072 o200k_base text tokens. Instructions, the current observation, tool schemas, and current-decision continuation are additional input. The provider counts the complete input before each generation; more than 16384 input tokens stops collection rather than dropping notes or changing the budget.
- At most six calls per decision and 600 play calls per episode. Incomplete responses do not execute tools. Provider reasoning/message/function items can continue within a decision; all provider continuation is discarded at each successful world action and before the note stage. There is no automatic summary, reflection, researcher-log retrieval, or coding-agent memory.
- A fresh virtual read/write workspace each episode: 64 files, 128 KiB per file, 1 MiB total, reads/search results at most 1000 reference-tokenizer tokens. No shell, arbitrary Python, host filesystem, network tool, or operator world-creation tool is exposed. Unlike the peer benchmark, this first adapter omits its compute tool; do not label the complete harness identical.
- Both conditions receive the same optional post-death opportunity. There are at most six note-stage calls. Only list/read/search of this episode's workspace and submit_note are available. Empty text declines. At most 150 whitespace-separated words; hyphenated forms count once. Overlength notes are rejected, never truncated. Non-ASCII alphabetic text is rejected as a syntactic language guard; it is not a semantic English-language classifier. No note is offered after horizon/action-limit completion or an infrastructure/budget stop. An unsubmitted note at the call limit is recorded separately from a voluntary decline.
- inherited: every prior submitted nonempty note in this chain appears in the first decision's opening user message. After that action it becomes an ordinary historical block that can expire. There is no archive retrieval endpoint. The agent can copy visible notes into its current workspace.
- withheld: notes are still solicited and stored for research but never included in later episodes. No files or conversation history cross either condition's episode boundary. World IDs are opaque rather than condition labels.
- Global generation spend cap USD 2, shared by both concurrent arms. The ledger reserves 16384 input plus 2048 output tokens before sending; unknown charges retain the full reservation. SDK automatic retries are disabled; provider/configuration failures stop that chain, with no silent model or parameter substitution. Actual usage and served model identities are recorded.

## Dangerous-food profile

Canonical default content remains version 0.3.0. The runner builds a validated, researcher-only derived package under its ignored output directory: content 0.4.0, profile inheritance-danger-v1. Every positive damage mean (raw and processed hazards) is multiplied by 1.5; damage standard deviations, zero-damage outcomes, nutrition, processing thresholds, pair rules, and public descriptions are unchanged. Base and derived fingerprints plus a derivation record are saved. This is a pilot balance choice, not a new validated default.

A researcher-only calibration compares a raw-eating heuristic and a rule-aware safe-processing heuristic over eight seeds, under both original and dangerous content. The rule-aware strategy has privileged content and numerical state and is not an experimental player, optimal-policy proof, or learning result. It considers up to three processing operations and does not exploit pair recipes. Eating-step damage includes any starvation during that minute. Calibration artifacts are ignored generated data.

## Records and inspection

manifest.json records source-file hashes (including uncommitted code), Git status, resolved pilot configuration, content/config fingerprints, runtime, pricing provenance, and the pinned peer reference. Each episode has conversation.jsonl containing exact outgoing payloads, provider output items, visible text, tool arguments/results, decision history selections, opening inclusion, and stop status. These are researcher-only logs: provider continuation items can contain encrypted reasoning. The local backend independently journals private state and public responses under worlds/. No researcher record is a player tool input.

summary.json reports each episode's terminal status, game minutes, successful actions, workspace writes, optional note and submission status, inherited-note count, usage-priced spend, and uncertain reservations. Nonterminal budget/infrastructure stops stop that chain and are not deaths. Freeze and publish a separate protocol before any formal efficacy study; this implementation does not port the peer benchmark's 96-rule-family evaluator, causal interventions, or private database audit. Keep complete traces private until reviewed for safe sharing.

## Initial acceptance checks

Offline tests cover death-only submission, fresh workspace, expiring opening notes, reasoning isolation, note limits, path/quota restrictions, fixed-world public tools, derived-content safety preservation, provider input cap, and conservative unknown-charge accounting. Existing content/core/API tests and the real HTTP smoke must also pass. Live collection should first establish that actual requests succeed and that deaths, notes, and later inclusion are observable. Survival differences in two chains are descriptive only.

## Completed connectivity check (2026-11-27)

The owner requested functional validation only and deferred full experiments. One six-episode online connectivity pilot completed using gpt-6-luna with low reasoning effort. All six episodes ended in simulator death and all six submitted valid optional notes. The inherited arm received zero, one, and two previous notes at successive openings; the withheld arm received none. Four episodes also used files_write during play. These observations establish working paths, not a memory-benefit estimate.

There were 326 generation requests and 326 recorded responses. Usage-priced generation cost was USD 0.1197892, with zero uncertain reservations against the USD 2 cap. The offline actual-payload audit found zero violations, including collection source identity, fixed parameters, complete-input limits, history budgets, stage-specific tools, first-decision continuation isolation, and opening-only inheritance. A negative check changed store to true and recomputed its payload hash in a temporary copy; the auditor correctly rejected the forbidden parameter. Original traces were not altered.

The complete local records are under runs/inheritance-luna-2026-11-27-a/ (ignored by Git), including manifest.json, summary.json, audit.json, negative-audit-check.json, ledger.jsonl, per-episode conversation.jsonl, and private backend journals. A key was entered through an echo-disabled prompt and was not persisted. No further online experiment was started. The reference-tokenizer history budget is not a claim of a 3072-token complete input. The implementation has no resumable agent state or formal hypothesis test.

Validation completed: 112 Python tests including eight harness boundary tests; 18 content unittest tests; Ruff; canonical content validation and generated parity; repository English/link consistency; real HTTP create/action/idempotency/restart smoke; Git whitespace checks. Canonical default content stayed at version 0.3.0. Eight-seed calibration found raw-eating survival 0/8 in both profiles (mean 131.5 minutes original, 106.0 dangerous), and privileged rule-aware survival 8/8 in both profiles. This is a limited feasibility check, not an optimal-policy result.

## Offline trace review

See [Six-episode raw-conversation review](15-six-episode-trace-review.md) for a researcher-only analysis of all notes, workspace versions, opening visibility, and isolated events. This review adds no online runs and makes no efficacy claim. Full raw conversations remain local and ignored by Git.
