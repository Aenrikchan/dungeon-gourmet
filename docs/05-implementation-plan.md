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
| Minimal LLM harness and inherited notes | Implemented bounded HTTP connectivity pilot; see docs/14-inheritance-pilot.md |
| Formal three-condition evaluation, workspace-removal intervention, recovery and reports | Implemented separately; see [formal experiments](16-formal-experiments.md); no formal live collection |
| Targeted claim interventions, human coding, multi-agent discussion | Not implemented |

## Historical stop point: inheritance functional integration complete

The six-episode Luna connectivity check completed and the owner deferred full experiments. See docs/14-inheritance-pilot.md for recorded checks. Do not start more paid runs or promote this smoke test into an efficacy claim without a new task.

## Further local API playtesting

Use the human playtest guide to start the service and play through buttons at its root URL, or use the backend guide for direct API calls. Collect feedback on English text, time pressure, repeated failure, ingredient/pair exposure, and storage size. Check that an untrained agent cannot read researcher data through its assigned tool boundary. Improve balance through versioned configuration changes rather than changing rules mid-chain.

The default config is accepted for implementation; it remains a pilot. No public release/tag or collaborator invitation is implied by completion of the backend.

## Next: minimal custom harness

The connectivity implementation selects explicit smoke defaults in docs/14-inheritance-pilot.md: whitespace word count, rejection on overflow, six read-only note-stage calls, death-only notes, and fail-stop on complete-input overflow. It includes model calls, virtual file tools, explicit sliding context, fixed-world HTTP tools, cost accounting, fresh workspaces, and opening-only injection. There are no automatic summaries, memory rules, reflection, or background history restoration. Formal chain length and evaluation remain open.

Before experiments, audit actual requests and surviving executor state. Restore current context/workspace consistently with backend checkpoints; never re-inject inherited notes merely because a process restarted.

## Formal evaluation implementation

The owner subsequently requested the formal harness, with the high-pressure game unchanged. That separate implementation is documented in [formal experiments](16-formal-experiments.md). It adds three memory conditions, isolated prediction/cold branches, frozen analytic stochastic labels, workspace removal, durable collection, exact offline replay and paired reporting. Formal live collection and empirical balance validation remain pending. The historical inheritance defaults and traces have not been rewritten.

## Later research extensions

The owner subsequently authorized public delayed recall, history x files branches, a public-note control and a six/twelve-call sensitivity pilot on four-six new seeds, after committing/pushing the implementation. See [diagnostic pilot](17-diagnostic-pilot.md). The implementation is separate from the original pressure-v1 study, keeps game mechanics fixed and has no full-study entry point. Main collection remains deferred.

Reconcile inheritance chains with the earlier three memory conditions. Add isolated prediction branches, simulator-generated labels, targeted and irrelevant memory interventions, and chain-aware analysis. Do not treat episodes in a chain as independent repeats. Determine run/model/context budgets from pilots; the earlier 10 seeds × 3 conditions is not a final protocol. Peer discussion comes last.

## Working checks

Run the content validator/generated parity check, full pytest suite, repository consistency checks, and real HTTP smoke test after relevant implementation changes. Rule changes must update content versions and meaningful boundary tests. Packaging must include content, schemas, and the default run profile so installed wheels work outside the source checkout.
