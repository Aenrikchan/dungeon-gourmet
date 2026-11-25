# Backend readiness checklist

The gathering/inventory baseline is accepted. All recommendations below are still proposals until the owner confirms them; no gameplay implementation has started.

## Decisions that block the simulator

| Group | Proposed v0.1 default | Why it matters |
| --- | --- | --- |
| Survival clock | Health 100, initial satiety 60, satiety cap 100, 600-minute horizon, 300-successful-action guard | Defines a sufficiently long pilot trajectory; balance still requires testing |
| Hunger | Drain 0.5 satiety per game minute; after depletion lose 1 health per starvation minute | Prevents long processing operations from exhausting the initial food budget immediately |
| Action timing | inspect/eat/discard 1 minute; gather 10; cook/wait integer durations 1..30 | Makes costs and legality consistent |
| Boundary | Reject actions whose duration exceeds the remaining horizon; wait can reach the exact boundary; death takes precedence over completion | Avoids free post-horizon effects and ambiguous partial actions |
| Numerical values | Keep floating-point internal state, no integer rounding; independent nutrition/damage draws within and across components | Makes seeded sampling simple and avoids implicit rounding bias |
| Same-species dishes | Allow two distinct single-portion instances of the same species; normal additive effects, no pair bonus unless an explicit rule exists | Completes a common randomly gathered case without new mechanics |
| Content | Adopt the 20-ingredient draft and explicit schema semantics as the first pilot ruleset, retaining draft status until playtested | Gives the interpreter a fixed target without claiming validated balance |
| Text state | Four fixed health bands and four fixed satiety bands, with deterministic English wording; precise band thresholds need approval | Makes the observation layer reproducible without revealing numeric truth |

Hunger should be settled using time to depletion: for post-effect satiety s, action duration t, and drain r, starvation minutes=max(0,t-s/r), final satiety=max(0,s-r*t). Food effects occur at action start under the proposed atomic convention. Health never regenerates. These proposals replace earlier draft values only after approval.

## Routine backend recommendations

Use a single-process local FastAPI service, trusted Python core, in-memory active worlds with versioned JSON snapshots and append-only researcher/public event logs. No external database or service is required. Select pinned supported dependencies during implementation. Freeze request/response models before building routes, serialize actions per world, and use request IDs so retries do not execute the same action twice. Public responses contain no researcher state. These recommendations still need the owner's overall go-ahead, but individual route names do not require repeated product decisions.

## Later harness decisions

Word counting, overlength-note handling, post-death call budgets, notes after non-death endings, full-history context overflow, chain length, and the three-condition experiment protocol need confirmation before the harness is built. They do not block the simulator core. Preserve the confirmed 150-word, opening-only, fresh-workspace boundaries in the meantime.
