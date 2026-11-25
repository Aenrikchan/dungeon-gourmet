# Simulator specification

Status: confirmed behavior plus explicitly marked draft defaults. Content validation/loading and documentation generation exist; no gameplay runtime exists yet. Time units are fictional game minutes.

## State

| Entity | Required information |
| --- | --- |
| World | Schema/ruleset versions, configuration fingerprint, elapsed time, successful-action count, terminal status, RNG states |
| Player | Internal health and satiety; both numeric and hidden from public responses |
| Inventory item | Stable instance ID, one or two source components, processing histories, state flags, effect parameters |
| Component | Ingredient ID, source ID, persistent flags, operation history, pair-effect flags |
| Episode | Chain ID, episode ID, seeds, counters, public and internal events |

Confirmed inventory baseline: capacity 12 item slots and one initial Trail Wafer. A raw portion or a cooked item occupies one slot. Draft survival values remain health 100, satiety 60, satiety ceiling 100, horizon 120, and action guard 60; these survival values are not frozen or tested. Updated candidate defaults are listed in the backend readiness checklist.

Water and fuel have no consumable balances. Tools are assumed available. An item is indivisible; eating consumes the entire item. Cooking removes input items and creates one new item while retaining their component provenance.

## Actions

| Action | Input and validation | Game cost | Result |
| --- | --- | --- | --- |
| inspect | One accessible inventory instance ID | Draft: 1 | Sensory description and observable processing state |
| gather | No requested ingredient/category; at least two free inventory slots | 10 | Draw two independent portions uniformly from the 19 wild ingredients, with replacement |
| discard | One inventory item ID | 1 | Remove the entire item |
| cook | One or two distinct item IDs; soak/boil/roast; integer duration | Requested duration; draft allowed range 1–30 | Consume inputs, update component states, apply pair rules, create one item |
| eat | One inventory item ID | Draft: 1 | Sample and apply nutrition/damage, then consume the item |
| wait | Integer duration | Requested duration; draft range 1–30 | Advance time only |

Reject unknown fields, invalid types, duplicate instance IDs, inaccessible items, invalid durations, capacity violations, and actions after termination. A rejected request changes no world state, counters, IDs, or RNG states. Harness call budgets still account for rejected requests.

Confirmed gathering baseline: two portions per trip, ten minutes, independent uniform draws with replacement from all ingredients except Trail Wafer. Trail Wafer is initial food only. If fewer than two inventory slots are free, reject the trip before consuming time or RNG. Food does not spoil or passively change state. Discarding one item takes one minute. These balance values are configurable pilot defaults, not empirical results.

## Source portion limit

A one-component processed item may be cooked with another one-component item. A two-component dish may only be cooked alone; it cannot receive another item, even one of an existing ingredient type. Track original source portions, not item IDs or merely distinct species. Whether two different portions of the same species may be combined remains open.

## Effect distributions

Nutrition and damage use Normal(mean, std), with nonnegative finite configuration parameters. The notation 10±2 means mean 10 and standard deviation 2, not a bounded interval. A zero standard deviation returns the mean without consuming RNG.

Cooking changes state and distribution parameters; it never samples actual nutrition/damage. Successful eating samples each component independently after pair effects. Each sampled value is clipped with max(0, x), and the resulting nutrition and damage are separately summed. There is no additional positive cap on effect values. Health/satiety state bounds are applied afterward.

Complete neutralization sets the target damage mean and std to zero. Removing only the mean would leave positive damage after clipping. The distribution after zero-clipping is not a normal distribution; configured mean/std describe the underlying draw.

Nutrition-versus-damage correlation within a component and rounding policy remain open. The catalogue proposes explicit parameters but does not silently resolve those global choices.

## Game clock and settlement

Only successful world actions advance game time. Model thinking, file operations, HTTP delays, and retries do not. Record wall-clock cost separately. Public responses expose exact elapsed/remaining game time and action duration.

Proposed atomic settlement, retaining the earlier draft timing convention:

1. Validate the complete action before any mutation or draw.
2. Execute the action effect: update cooking parameters, sample eating effects, or draw gathered items.
3. For duration t and post-effect satiety s, apply hunger damage max(0, t-s), then set satiety=max(0,s-t). Health cannot fall below zero. Eating therefore replenishes satiety before its action-time drain.
4. Advance time and successful-action count; record private events and public text.
5. Check death first, then horizon completion, then the action guard. Death is terminal; horizon completion is normal observation completion, not failure. Distinguish action_limit from horizon_reached.

The satiety drain of one unit per minute is a draft balance value. Actions are atomic, with no mid-action interruption or delayed toxicity in v0.1. Horizon overshoot behavior needs a final decision before implementation.

## Public observations

Return camp/inventory identifiers and names, processing history, exact game time, and deterministic English descriptions. Do not return exact health, satiety, nutrition, damage, hidden thresholds, safety labels, neutralization flags, or hidden configuration.

Example state wording: “You feel hungry.” / “Your body feels weak.” / “A sharp cramp passes through your stomach.” These are draft phrases; health/hunger intervals and symptom mappings must be defined before coding. Sensory cues describe appearance, smell, and texture, not whether an item is safe. The ingredient catalogue is researcher-only.

## Death and inheritance

Health never regenerates. Death ends world actions immediately. The harness then offers one optional note-submission stage, using terminal feedback, surviving context, and current files. It provides no hidden truth, replay of old experiences, or world actions. Submit at most 150 English words or skip, then archive/reset the workspace.

At a new episode opening, show all previous submitted notes from the same chain exactly once. Do not expose their original archive as a file/search tool. The agent must save useful information itself before it leaves context. Ordinary restore/reconnect does not repeat the injection.

Each new episode has an empty workspace. Hidden rules and ingredient names remain fixed across the chain; collection seeds may change. Rule changes start a new chain. Word counting, overflow handling, terminal-stage budget, and whether non-death endings permit a note are unresolved.

## Acceptance criteria

Identical configuration, seeds, and actions produce identical states/events. Invalid actions have no effects. Provenance and inventory IDs remain consistent. Terminal worlds cannot resume actions. At least one validated trajectory survives the chosen horizon, and poisoning, starvation, capacity, and termination boundaries have meaningful checks. Restoring a checkpoint reproduces the same continuation without repeating draws or opening notes.
