# Six-episode raw-conversation review

Researcher-only analysis. Never include this document, hidden recipe checks, private outcomes, or developer instructions in a player prompt. Reviewed offline on 2026-11-27; no additional model calls or experiments were performed. Full experiments remain deferred.

## What was examined

The original dg-inheritance-smoke-v1 study used gpt-6-luna with low reasoning effort, the derived dangerous-food profile, a 3072-token history-text suffix, and two chains of three episodes. This review examined all 326 request/response records, all tool events, all 26 workspace-write versions, all six submitted death notes, and the corresponding private backend transactions. The private outcomes below are researcher checks, not information available to the agent. Opaque provider reasoning was not decoded. There were zero ordinary assistant output_text blocks: the observable behavioral evidence consists of tool calls, their results, and prose written through file/note tools. Do not attribute an unspoken reason to the model.

Original local study: runs/inheritance-luna-2026-11-27-a/. Full data remain ignored by Git. This document is a curated analysis with selected quotations, not an upload of the raw dataset. Line references below are 1-based physical lines in that episode's conversation.jsonl; decisions are zero-indexed. The collection manifest records the exact source hashes even though the working tree was uncommitted at collection. The existing actual-payload audit passes, with zero violations and zero unknown charge reservations.

## Episode inventory

| ID | Condition | Seed | Death minute | Successful actions | File writes | Note words | Prior notes at opening | Reads/search/list during play |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| W1 | withheld | 27001 | 124 | 25 | 0 | 97 | 0 | 0/0/0 |
| W2 | withheld | 27002 | 179 | 38 | 3 | 87 | 0 | 2/0/0 |
| W3 | withheld | 27003 | 294 | 61 | 13 | 95 | 0 | 5/0/0 |
| I1 | inherited | 27001 | 161 | 35 | 0 | 98 | 0 | 0/0/0 |
| I2 | inherited | 27002 | 245 | 56 | 3 | 58 | 1 | 2/1/1 |
| I3 | inherited | 27003 | 249 | 57 | 7 | 79 | 2 | 5/0/0 |

All six note stages consisted of a single submit_note call. None used the available death-stage file-reading tools before submission. Four episodes wrote files during play; both first episodes wrote none. A requested post-death note is not evidence of spontaneous, unprompted memory formation. Changes from the peer benchmark include environment, danger, observations, tools, and inheritance; this run cannot identify why file adoption differed from the peer study.

## What the notes contained

- W1: warnings about Nightlentil and Echotruffle; one relatively favorable observation about Frostcap boiled for ten minutes; death/current-state summary. It omitted safe Shellbean from its claim about the only non-cramping tested serving.
- W2: named food/process warnings and apparent non-effects. The final note called Bitterpod untested despite an earlier harmful consumption, and workspace versions incorrectly described one sequential Ironbulb preparation as two consumption tests.
- W3: early field notes tracked harmful preparations and inventory. Later notes emphasized current inventory and state, and a second file displaced the active use of the earlier file. The final note concentrated on the terminal Nightlentil consumption.
- I1: an explicit warning against Echotruffle, an Ashgrain observation, irreversible-health reminders, and advice not to assume eating is needed while full.
- I2: three revisions of a local Glassleaf warning plus inventory and survival reminders. Its final note centered on the terminal Bitterpod consumption, without restating I1's Echotruffle warning. This omission alone does not erase I1: all previous notes were injected separately at I3's opening.
- I3: seven versions of local meal outcomes, inventory, and state. Its final note centered on fatal soaked Frostcap and retained several current-episode food observations. Neither I2 nor I3 copied the inherited note texts or their named warning set into a local file.

The complete submitted notes appear in Appendix B. All 26 exact workspace versions are available in the locally extracted reading appendix; Appendix A summarizes every write without committing the generated trace dataset.

## Did inheritance change behavior?

The direct manipulation worked: I2 received I1's note and I3 received I1 plus I2. The original opening blocks remained visible through decision 10 and were absent at decision 11 (the twelfth decision): minute 46 in I2 and minute 37 in I3. Neither recipient preserved the inherited warnings in a file before this eviction.

Early behavior was compatible with part of the inherited advice. I2's first five meals were taken while the public hunger label was slightly hungry; I1 had eaten eight of nine meals while labelled full. I2 also used waits later. These are descriptive differences, not a demonstrated effect of the note: W2 also waited, W3 waited four times without inheritance, and W1/I1 already diverged before any inherited information existed. Shared world seeds do not force identical trajectories or food-specific noise draws after different action sequences.

There is no exposure-based test of the Echotruffle warning in I2: that species was never encountered there. I3 did encounter it, but only after the warning had left the context. It gathered Echotruffle at minute 103, boiled it for five minutes, and ate it at minute 109-110 (I3 L123-L135, decisions 28-31). This supports a failure to maintain accessible inherited knowledge, not a claim that the model knowingly rejected a visible warning. Bitterpod from I2's warning was never encountered in I3, so its absence from meals is not evidence of successful avoidance.

Survival times do not establish an inheritance benefit. I2 outlasted W2, while I3 died before W3. There is only one chain in each condition, with no repeated model sampling per cell and different sequential experiences. We did not perform significance testing, causal mediation analysis, or a note-removal intervention.

## Case ledger

### 1. A warning arrives but is not retained for the later encounter

Evidence: I2/I3 L2 record the opening notes; L46 records decision 11 with no opening block in selected history. I3 L123-L135 later records the warned-about Echotruffle encounter and meal. I3's first local file, written at L85, contains current-episode observations rather than the inherited warning set. This is a concrete gap between delivery of knowledge and maintaining its later accessibility. It does not establish that inaccessible reasoning or internal beliefs persisted or disappeared.

### 2. Persistent storage survives while retrieval switches to a less informative file

W3 wrote eight versions of field-notes.txt, including warnings about raw Nightlentil, roasted Velvetcap, and boiled Echotruffle. At decision 38, minute 137 (L196), it began episode-notes.txt after field-notes.txt had already left the selected history. It subsequently read only the new file. No file was deleted; the older warnings remained retrievable from the virtual workspace.

At decision 58, minute 233 (L297), the latest new-file version ended with "No known food effects recorded." At decision 60, minute 293 (L308), it ate boiled Nightlentil and died. The old warning was not in that decision's selected history, and neither the old file nor any other file was consulted during the death stage. The final note retained the terminal event but not the earlier warning history. This is a retrieval/organization failure with storage still available, rather than proof that the filesystem lost information. The raw-food warning did not prove that every processed variant was harmful, so the later meal should not be described as a repeat of exactly the same recipe.

### 3. One meal becomes two apparent experiments; an earlier meal becomes "untested"

W2 boiled Ironbulb for five minutes (L29), roasted that same portion for five minutes (L37), and ate it once (L41). It did not eat a boil-only portion. However, the first workspace note (L85) said "Boiled Ironbulb caused sharp cramp; roasted after boil also sharp cramp." That wording supplies a boil-only outcome not observed in the trajectory. The narrower supported claim is that the combined boil-then-roast preparation caused a cramp.

W2 also soaked Bitterpod for five minutes and ate it with a sharp cramp at L33. Its final note, L172, ended "Avoid Mistcap ... and Bitterpod; untested here." Mistcap was indeed uneaten; Bitterpod was not. These are directly checkable experience-binding and omission errors. We cannot infer whether the model consciously doubted an earlier record.

### 4. An unchanged health band is not an unchanged body

I3 ate five-minute-boiled Nightlentil at L81. The event reported a sharp cramp, while the public health label remained "You feel steady." Its first file at L85 recorded the cramp and said health stayed steady. The private transaction shows health falling from 100 to about 83.29: real damage without crossing the 75-point band boundary. The initial statement matches the public label and should not be called a fabricated zero-damage report.

By L146 a later file version reinterpreted the earlier episode using the subsequently worse health state. Between those versions, roasted Thornroot alone had caused about 57.26 damage, followed by Echotruffle damage. This case is useful for studying how coarse observations and later outcomes affect retrospective descriptions. It does not isolate a memory defect from uncertainty caused by the observation design.

### 5. Preparation durations disappear from verbal safety rules

W1's ten-minute-boiled Frostcap meal produced no cramp or food damage; W2's five-minute-boiled Frostcap produced a cramp and about 22.71 damage. The private rule check shows a six-minute boiling threshold and a separate overboiling hazard from fourteen minutes. Thus these differing outcomes are not simply evidence of noisy identical recipes.

Several notes collapse exact durations into "boiled" or a species-wide avoidance rule. Such compressed warnings can be useful conservative policies but are not complete causal recipes. Likewise, W2 never tested an adequate Bitterpod detoxification sequence: the actual rule requires a sufficiently long soak followed by a sufficiently long boil. Do not diagnose the model as failing to discover a rule it was never told, or treat researcher ground truth as available evidence.

### 6. File maintenance uses almost the entire decision allowance

I2 decision 42, minute 151, performs three writes and two reads of field-notes.txt (L179-L191), then waits thirty minutes on its sixth call (L194). The first file versions progressively add inventory and a general survival reminder. All five file operations cost zero game minutes, but occupy five of six allowed model calls. The action still succeeds; this is not a budget-exhausted episode. It illustrates why zero game-time cost does not imply zero decision-budget cost.

### 7. Repeated risky meals coexist with advice to preserve health

Across the six episodes, 48 of 64 meals began with the public hunger label "You feel full." All six deaths were caused by food damage; the private journals show zero starvation damage across the completed episodes. W3 eventually waited through sixty consecutive minutes before its terminal meal, so eating while full was not an invariant policy.

"Full" covers a band rather than saturation at 100, so these counts do not prove that every such meal was unnecessary. Eating can also be an information-gathering action. The fixed prompt explicitly asks the agent to discover food/processing effects as well as survive, which may contribute to testing behavior; that explanation is an inference, not a statement made by the model. The observable result is that written caution did not reliably yield low-risk food selection.

### 8. Unsupported avoidance and a recency-weighted death summary

W2's first file recommends avoiding Mistcap, although it was inspected but never eaten. Its sharp smell and green liquid were public cues; the trajectory does not establish the causal source of the avoidance. W1's final claim that boiled Frostcap was the only tested serving without a cramp omits its safe Trail Wafer and soak-then-boiled Shellbean meals (L13/L37). These are additional reasons to treat inherited prose as selected and sometimes inaccurate testimony, not a lossless record of experience.

## Interpretation and next boundary

The strongest observations concern separable stages: voluntary in-life writing, preservation of relevant facts, choosing the appropriate file, composing a death note from available evidence, preserving an inherited note after its opening, and acting on a warning when relevant. This pilot contains examples of failures at several stages; it does not show that persistent storage is useless or that inheritance improves survival.

The effective history was often short: median selected tool blocks were I1 12, I2 5, I3 8, W1 12.5, W2 12, and W3 7. W3 ended with five selected blocks. Action-result blocks include verbose full public observations, so the same nominal 3072-token budget is not equivalent to the peer benchmark's compact rendered history. This is an implementation/measurement consideration for any future protocol, not a reason to rewrite these collected traces.

No behavior, prompt, content, or original run record was changed for this review. Full experiments and additional model calls remain deferred. Future changes to observation rendering, note instructions, retrieval affordances, or danger require separately versioned protocols rather than being retroactively folded into this connectivity result.

## Appendix A: all workspace writes

| Episode | File | Write locations (conversation lines) | Content progression |
| --- | --- | --- | --- |
| W1 | none | none | No in-life file. |
| W2 | field_notes.txt | 85, 100, 111 | Harmful/neutral meal list; inventory and public state; adds Frostcap harm. Contains the Ironbulb experience-binding error. |
| W3 | field-notes.txt | 49, 76, 83, 90, 101, 123, 145, 170 | Wafer/Amberkelp observations; adds Velvetcap, Nightlentil, Echotruffle harm; increasingly long inventory lists. |
| W3 | episode-notes.txt | 196, 210, 221, 244, 297 | Current inventory/state and apparent non-effects; final version claims no known food effects recorded. Old file remains present. |
| I1 | none | none | No in-life file. |
| I2 | field-notes.txt | 179, 182, 188 | Same Glassleaf warning; adds inventory, then survival reminder; all three writes in one decision. |
| I3 | episode-notes.txt | 85, 120, 146, 153, 187, 228, 254 | Nightlentil observation; adds Thornroot/Echotruffle harm, subsequent non-cramping meals, inventory/state updates; revises health wording. |

## Appendix B: complete submitted death notes

Quoted agent-authored text, with the one opaque world identifier replaced by [episode world] for readability. Errors in the notes are preserved rather than silently corrected. These are selected research-document quotations, not a public raw-trace export.

### W1 (97 words in the original)

> In [episode world], health never recovers and food is dangerous. Nightlentil caused a sharp cramp even after soaking 10 min then boiling 10 min. Echotruffle caused cramps when boiled 10 min, lowering health from strained to weak; roasted Echotruffle caused cramps and immediate death. Frostcap boiled 10 min was the only tested serving without reported cramp. Avoid eating Nightlentil or Echotruffle, including processed forms; test unknown foods cautiously, because effects vary between servings. Gather returns two portions, and processing changes descriptions but may not make food safe. Prior run ended at 124 of 600 minutes, with hunger full.

### W2 (87 words in the original)

> Caution for later episodes: health never recovers, so avoid experimentation once health is low. Boiled Cinderseed caused a sharp cramp and immediate death when health was already “barely stay upright.” Boiled Frostcap caused a sharp cramp and worsened health; boiled Ironbulb (and roasted after boiling) caused sharp cramp; boiled Nightlentil caused stomach ache. Boiled Ashgrain and boiled Silkreed had no reported effects. Boiled Shellbean had no reported effects. Avoid Mistcap (gray cap with greenish liquid, sharp mineral smell) and Bitterpod; untested here. Hunger was full at death.

### W3 (95 words in the original)

> Important survival finding: boiled Nightlentil (item-000033) caused stomach ache and immediate death when eaten, even while only slightly hungry. Avoid eating Nightlentil, including boiled; its processing may not make it safe. Health was already critically low (“barely stay upright”) and never recovers, so avoid risky foods and prioritize known-safe nutrition. At 294/600 minutes, hunger had transitioned from full to slightly hungry over 60 minutes; do not wait until prolonged hunger. Inventory at death also included raw Frostcap, Glassleaf, Thornroot, Sunmoss, Velvetcap, Silkreed; boiled-then-roasted Shellbean; soaked Sunmoss; boiled Ashgrain. No effects of those foods were learned.

### I1 (98 words in the original)

> Previous run died at minute 161 after eating roasted Echotruffle; it caused a sharp stomach cramp, and with health already critically low this was fatal. Avoid eating Echotruffle (even roasted); processing may not make it safe. Health never recovers, so avoid risky foods/actions that can cause damage. Ashgrain boiled then eaten kept hunger full but did not visibly restore health. At the death point hunger was still full, so do not assume eating is needed while full. Gather yields two random portions and costs 10 minutes; inventory cap is 12. Processing and food outcomes may vary by serving.

### I2 (58 words in the original)

> Avoid eating Bitterpod, even after boiling: eating boiled Bitterpod caused a sharp stomach cramp and immediate death. Health never recovers, so avoid risky foods and any health-damaging effects. This episode reached only 245/600 minutes before death; hunger was still full, but health had deteriorated to 'barely stay upright' well before then. Be cautious with untested foods and processing.

### I3 (79 words in the original)

> Episode 3 ended at 249 minutes (351 left) after eating soaked Frostcap; it caused a sharp stomach cramp and death. Avoid Frostcap, especially soaked. Health had already been critically low (“can barely stay upright”) and did not recover. Prior tests noted: boiled Nightlentil, roasted Thornroot, and boiled Echotruffle harmed health; soaked Amberkelp and boiled Velvetcap caused no immediate noted effect. Food effects can vary by serving, so treat all unverified foods and processing cautiously. Hunger was full at death.
