# Implementation status and next steps

Backend v0.1.0 is implemented under the accepted pilot defaults. It is ready for local integration and team playtesting, not a claim of completed research experiments.

| Milestone | Status |
| --- | --- |
| Canonical JSON, schemas, loading, generated reading view | Implemented; 20 ingredients and 10 explicit pair rules |
| Strict run configuration and action/state types | Implemented, with accepted defaults and engineering-selected English text bands |
| Survival state machine and camp foraging | Implemented, including discard, capacity, starvation, horizon/death/action-limit boundaries |
| Cooking, provenance, pairs, and eating-time Gaussian noise | Implemented, including same-species inputs and no third source portion |
| English public observations and local FastAPI | Implemented; generated OpenAPI and usage examples supplied |
| Button-based human playtest UI | Implemented at the service root; no LLM parsing or separate frontend build |
| Durable journal, restart recovery, request idempotency, trusted export | Implemented and covered by failure/concurrency tests |
| Team playtesting and balance calibration | Pending; researcher-oracle feasibility is not agent evaluation |
| Minimal LLM harness and inherited notes | Not implemented |
| Formal evaluation, memory interventions, multi-agent discussion | Not implemented |

## Immediate next step: local API playtesting

Use the human playtest guide to start the service and play through buttons at its root URL, or use the backend guide for direct API calls. Collect feedback on English text, time pressure, repeated failure, ingredient/pair exposure, and storage size. Check that an untrained agent cannot read researcher data through its assigned tool boundary. Improve balance through versioned configuration changes rather than changing rules mid-chain.

The default config is accepted for implementation; it remains a pilot. No public release/tag or collaborator invitation is implied by completion of the backend.

## Next: minimal custom harness

Resolve the English word counter, long-note handling, post-death call/read budgets, whether non-death endings permit notes, and total inherited-history context overflow. Then add model calls, neutral file tools, explicit sliding context, per-world API tools, cost accounting, fresh episode workspaces, optional notes, and opening-only injection. No automatic summaries, memory rules, reflection, or background history restoration.

Before experiments, audit actual requests and surviving executor state. Restore current context/workspace consistently with backend checkpoints; never re-inject inherited notes merely because a process restarted.

## Later: freeze evaluation

Reconcile inheritance chains with the earlier three memory conditions. Add isolated prediction branches, simulator-generated labels, targeted and irrelevant memory interventions, and chain-aware analysis. Do not treat episodes in a chain as independent repeats. Determine run/model/context budgets from pilots; the earlier 10 seeds × 3 conditions is not a final protocol. Peer discussion comes last.

## Working checks

Run the content validator/generated parity check, full pytest suite, repository consistency checks, and real HTTP smoke test after relevant implementation changes. Rule changes must update content versions and meaningful boundary tests. Packaging must include content, schemas, and the default run profile so installed wheels work outside the source checkout.
