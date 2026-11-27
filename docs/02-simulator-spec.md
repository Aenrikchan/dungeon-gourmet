# Simulator specification

Implemented backend v0.1.0. The owner accepted the default pilot configuration; numerical balance still requires playtesting. The canonical run profile is [default.json](../configs/default.json), validated by [RunConfig](../src/dungeon_gourmet/config.py) and its [generated JSON Schema](../schemas/run-config.schema.json).

## Default state and actions

Health starts at 100 and never regenerates. Satiety starts at 60, is capped at 100, and drains by 0.5 per game minute. Once depleted, health decreases by one per starvation minute. Internal values remain floating point without rounding.

The horizon is 600 game minutes with a separate 300-successful-action guard. Inventory holds 12 items and begins with one Trail Wafer. Water, fuel, and equipment are available without consumable balances. Food does not spoil.

| Action | Valid input | Duration and effect |
| --- | --- | --- |
| inspect | One inventory item ID | 1 minute; report sensory descriptions |
| gather | No target/category | 10 minutes; two independent uniform draws with replacement from the 19 wild species, excluding Trail Wafer |
| cook | One/two distinct item IDs; soak/boil/roast; integer duration 1–30 | Requested minutes; consume inputs and generate one new item |
| eat | One item ID | 1 minute; sample/apply effects and consume the entire item |
| wait | Integer duration 1–30 | Advance game time |
| discard | One item ID | 1 minute; remove the entire item |

Require two free inventory slots before gathering; insufficient capacity rejects the entire action before drawing RNG or advancing time. Same-species pairing is allowed for distinct source portions, without an implicit pair bonus. Single-source processed food can be paired; a two-source dish can only be reprocessed alone. Provenance and processing histories survive new item IDs.

## Atomic settlement

1. Strictly validate action shape and world preconditions. Reject terminal actions, unknown items, duplicate inputs, more than two source portions, capacity violations, and actions longer than the remaining horizon. No state, counters, IDs, or RNG change on rejection.
2. Apply the immediate action effect: gather, process component flags and pair clearance, consume/discard, or inspect. Eating applies nutrition and food damage at the start of the action, before time drain.
3. For post-effect satiety s, duration t, drain r=0.5, and starvation rate d=1, compute starvation_minutes=max(0,t-s/r). Deduct d*starvation_minutes health and set satiety=max(0,s-r*t). Nutrition is capped at the satiety ceiling; health is floored at zero and never increases.
4. Advance time and successful-action count. Record internal results and generate public English text.
5. Death has first priority, exact horizon completion second, and action_limit third. Completing the horizon is not a failure. Terminal worlds reject new actions; replaying an already committed request is not a new action.

Actions are atomic: no mid-action interruption or delayed poisoning. If an action would overshoot the horizon it is rejected, not shortened; wait can reach the exact endpoint. Thinking, model/file calls, network latency, and retries do not consume game time.

## Food rules and noise

The content contract fixes pre-operation flag conditions, simultaneous union of matching transitions, highest-priority effect selection, persistent base-only pair clearance, and deterministic sensory descriptions. Thresholds use one operation's duration, not accumulated short operations.

Cooking changes effect parameters only. Successful eating draws nutrition then damage for each component in stable source-ID order. Draws are independent within and across components. Use Normal(mean,std); std=0 returns the mean without advancing RNG. Clip each value at zero, then sum nutrition/damage separately. Do not cap positive effect draws or merge distributions before clipping. Full neutralization sets damage mean and std to zero; processing-created hazards survive base clearance.

## Public observations

Public responses contain world/chain/episode IDs, exact elapsed/remaining game time, successful-action count, inventory IDs/names, sensory descriptions, and component processing histories. They never contain exact health/satiety, effect values, damage sources, flags, source IDs, seeds, random states, fingerprints, or hidden recipes.

Engineering-selected default bands are explicit in the run profile. These choices are configurable, not claims that food effects are directly identifiable.

| Internal health | English description |
| --- | --- |
| greater than 75 | You feel steady. |
| greater than 50 through 75 | Your body feels strained. |
| greater than 25 through 50 | Your body feels weak. |
| greater than 0 through 25 | You can barely stay upright. |
| dead | You have died. |

| Internal satiety | English description |
| --- | --- |
| greater than 60 | You feel full. |
| greater than 30 through 60 | You feel slightly hungry. |
| greater than 0 through 30 | You feel very hungry. |
| 0 | Your stomach feels painfully empty. |

Food-damage symptoms use no extra sentence below 5, “Your stomach aches.” from 5 up to 15, and “A sharp cramp passes through your stomach.” from 15 upward. Low damage and zero damage can therefore share immediate symptom wording. Current condition bands may still change. Sensory cues never state safe/toxic/neutralized.

## Lifecycle and inheritance boundary

The backend manages one persisted world per episode and records chain/episode labels. It does not itself implement notes, workspace resets, or context windows; the separate optional harness now implements these for a connectivity pilot. World creation is an operator operation, not an agent reset tool. Backend restarts restore worlds without generating a new episode or injecting any text.

The confirmed inheritance protocol remains: fresh workspace each episode, one optional agent-authored post-death English note of at most 150 words, and opening-only insertion of all prior notes. The connectivity harness selects explicit word-count, overflow, budget, and death-only defaults in docs/14-inheritance-pilot.md; formal protocol choices remain separate. Do not infer that those features exist from the backend's identifiers.

## Reproducibility and acceptance

Independent foraging/effect RNG streams, stable component order, exact Python patch version and platform, content/config fingerprints, counters, histories, and complete RNG states (including Gaussian cache) are persisted. Restore rejects incompatible versions or invalid state. Invalid actions are side-effect free. Tests cover full-horizon feasibility, irreversible damage/death, exact boundaries, two-source provenance, seeded continuations, and public/private separation. Feasibility tests use researcher knowledge; they do not demonstrate an agent learning.
