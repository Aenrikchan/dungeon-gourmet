# Approved backend defaults

The owner accepted this default set and authorized backend implementation on 2026-11-25. The backend is now implemented. Values are pilot defaults, not empirically validated balance.

| Group | Accepted setting |
| --- | --- |
| Survival clock | Health 100; initial satiety 60; satiety cap 100; horizon 600 minutes; 300 successful actions |
| Hunger | Drain 0.5 satiety per game minute; lose 1 health per starvation minute after depletion; no health regeneration |
| Timing | inspect/eat/discard 1 minute; gather 10; cook/wait integer duration 1–30 |
| Time boundary | Reject horizon overshoot; wait can reach the exact endpoint; death precedes completion, then the action guard |
| Numerical values | Floating-point internal state, no rounding; independent nutrition/damage draws within and across components |
| Same-species dishes | Two distinct single-source instances allowed; normal additive effects without an implicit bonus |
| Content | Adopt all 20 ingredient drafts and explicit content semantics for the first pilot; retain draft status until playtested |
| Observations | Four fixed health bands and four satiety bands with English wording; exact thresholds delegated as engineering detail |
| Gathering/inventory | Two independent uniform wild draws per trip; exclude Trail Wafer; one initial Wafer; 12 item slots; preflight capacity rejection; discard allowed; no spoilage |
| Backend | Single-process local FastAPI, in-memory current worlds, versioned JSON snapshots/journal, no extra database; idempotent action retries |

## Engineering choices made

Python 3.11 is pinned through .python-version and dependencies through uv.lock. State bands are defined in configs/default.json, with health boundaries 75/50/25 and satiety boundaries 60/30/0. Low food damage below 5 has no separate pain sentence; damage 5–15 and 15+ has deterministic symptoms. Exact interval inclusivity is documented in the simulator specification.

The authoritative journal persists full core RNG states and successful request receipts; a convenience snapshot is secondary. Public and private trace files are exported only through a trusted offline command. The API deliberately has no raw-state/history/content endpoint.

The atomic hunger calculation uses starvation_minutes=max(0,t-s/r) and final satiety=max(0,s-r*t), with post-effect satiety s. No partial action is performed at a horizon boundary.

## Decisions deferred to harness development

Word counting, note length enforcement, post-death tool budgets, notes on non-death endings, inherited-history overflow, chain length, and formal memory conditions. These did not block the simulator. The later connectivity harness selects explicit smoke defaults for note handling and budgets in docs/14-inheritance-pilot.md; formal conditions and chain length remain open. Preserve the approved 150-word, opening-only, fresh-workspace boundaries.
