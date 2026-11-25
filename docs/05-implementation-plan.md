# Implementation plan

Content standardization is complete: canonical JSON, JSON Schema, package/bundle validation, generated documentation, and contract tests exist. Gameplay simulation remains unimplemented. Work proceeds in dependency order; no calendar dates are committed.

## 0. Review and freeze the first ruleset

Review the 20-ingredient draft and pair rules. Use the confirmed gathering/inventory baseline; decide global survival numbers, symptom intervals, same-species pairing, rounding, field correlation, and timing boundaries. Separate approved mechanics from candidate content. Begin integration with a small representative subset, then enable all 20.

Acceptance: every action and rule has hand-computable examples; no outcome requires an LLM judgment; unresolved choices are not silently implemented as facts.

## 1. Establish the minimal project

Create the Python package, local FastAPI entry point, validated state/action/result types, runtime content integration using the existing validated loader, stable IDs, and installation instructions. Prefer a single process initially. Finalize dependency versions and storage without adding a separate database service or frontend.

Acceptance: install/import in a clean environment; reject missing fields, invalid parameters, unknown handlers, and broken references; public responses are separate from internal state.

## 2. Build the survival state machine

Implement reset, inspect, gather, eat, wait, discard, inventory, hunger, irreversible health damage, clock, and terminal states. Use a simple control ingredient first. Unlimited water/fuel require no balances or collection actions.

Acceptance: a scripted path reaches the horizon; death, action limits, invalid requests, and capacity boundaries are reproducible. Timing matches the reviewed settlement convention.

## 3. Add processing and ingredient content

Implement soak/boil/roast, persistent histories and flags, one/two-portion cooking, provenance, and explicit pair handlers. Introduce the small mechanism set first, then all 20 ingredients and the reviewed pair table. Cooking updates distributions only; eating performs seeded Gaussian sampling, per-component zero-clipping, and summation.

Acceptance: threshold/order/irreversibility checks, pair input-order checks, repeated processing, zero-noise behavior, full clearance, harmful helpers, and the two-source limit all match the frozen catalogue.

## 4. Expose English observations and local API

Implement sensory and symptom templates, exact game time, public field allowlists, documented routes, and a player guide. Use FastAPI's generated API documentation for manual debugging. No hosted multi-user system is needed.

Acceptance: a teammate can complete an episode through the API. All player-facing language is English; hidden values/flags never appear in public objects, errors, or tools.

## 5. Implement persistence and replay

Add versioned snapshots, config fingerprints, independent RNG state, and private/public event streams. Confirm that save/restore and uninterrupted runs yield identical continuations.

Acceptance: mismatched versions/configs fail clearly; restored events are not re-applied; inspections/restoration do not draw new effects.

## 6. Playtest and distribute simulator v0.1.0

Provide clean installation/startup instructions, one reviewed world configuration, player reference, developer catalogue, known limitations, and example public traces. Test survival difficulty and ingredient/pair exposure across seeds. Tag/release only after validation.

Acceptance: another member can install, run, save/restore, and add an ingredient using an existing handler. Confirm that a safe-food policy does not trivialize the research task and rare pairs do not make it unlearnable.

## 7. Build the minimal custom harness

Add provider calls, neutral file/search tools, explicit context trimming, budgets, and action tools. No automatic summaries, reflection, memory injection, or hidden history continuation. Inspect actual model request contents, SDK/provider session behavior, and surviving executor state.

Implement chain/episode IDs, fresh workspaces, optional post-death English notes, and opening-only inheritance. Resolve word counting, note-stage budgets, non-death endings, and total archive overflow before running chains.

Acceptance: only submitted notes cross episode boundaries; opening notes cannot be re-read once outside context unless the agent saved them itself; restore does not repeat opening injection.

## 8. Freeze evaluation and memory experiments

Reconcile inherited notes with self-organized memory, searchable raw experience, and no-persistent-memory comparisons. Add isolated prediction branches, simulator labels, targeted/irrelevant memory edits, and chain-aware analysis. Do not treat episodes in one chain as independent repeats.

The earlier proposal's 10 seeds × 3 conditions is a resource-planning candidate, not a committed protocol. Additional models and peer discussion come last.

## Team task boundaries

One owner maintains state/settlement interfaces. After they stabilize, contributors can extend ingredient data and cues, improve English player documentation, or validate independent trajectories. No team size or named assignments are assumed.
