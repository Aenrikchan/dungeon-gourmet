# Diagnostic pilot results (2026-12-09)

This is a curated aggregate summary of the authorized bounded pilot, not a full experiment or a memory-efficacy claim. Raw run data, credentials, checkpoints and provider continuation are not committed.

## Provenance and execution

- Collection code: [1287eba](https://github.com/Aenrikchan/dungeon-gourmet/commit/1287eba0d71fea1869ca4b8e338ada7f72ff5f1a).
- Protocol: `dg-pressure-diagnostic-v1`, hash `1857b16f3dd702f3f2035189ea94f5bea186d8b5572db7a14799bb62347bc4e2`.
- Four new seeds: 41001, 41002, 41003, 41004; three conditions, one episode per seed/condition, twelve episodes total.
- All 2,543 served model identities were `gpt-6-luna`; requested reasoning effort was low.
- The game configuration and derived content fingerprint matched the previous pressure-v1 pilot. The existing 1.5 damage-mean profile was reused; mechanics were not changed.
- All twelve episodes ended: ten simulator deaths and two exploration decision-budget stops. No episode reached the 600-minute horizon. Four self-organized episodes emitted no file-tool calls and wrote no notes.
- Twelve parents supplied 44 delayed public facts; eleven parents had multiple answer labels. The remaining one-class bank is explicitly marked in the report.
- All 632 evaluation branches completed: 616 submitted predictions and sixteen call-budget unanswered branches. Thirteen unanswered branches were raw-archive rule probes at six calls; three were raw-archive empty-history/retained-file recall probes at six calls. There were no input-limit stops.
- Offline audit exactly replayed 2,543 requests and local effects, regenerated public facts/control notes and found zero violations. Separate input checks found no evaluation-boundary violations.
- Recorded generation cost was USD 0.6605198 under the existing frozen price table, with zero unknown/in-flight reservations against a USD 5 cap. This is usage-priced accounting, not an invoice guarantee.

The private study is `runs/diagnostic-live-2026-12-09`; its separate freeze is `runs/diagnostic-live-2026-12-09-freeze`. See [diagnostic design and commands](17-diagnostic-pilot.md) for reproduction boundaries.

## Delayed recall matrix

The same 44 parent-specific facts appear in each row and each call budget. Counts are correct answers, with unsubmitted answers counted incorrect. These pooled matched-parent results describe the sampled facts; they are not 44 independent experiment replicates or randomized comparisons between different source conditions.

| History and file treatment | Six calls | Twelve calls |
| --- | ---: | ---: |
| Recent history, natural files retained | 27/44 (61.4%) | 29/44 (65.9%) |
| Recent history, files removed | 25/44 (56.8%) | 23/44 (52.3%) |
| Empty history, natural files retained | 17/44 (38.6%) | 23/44 (52.3%) |
| Empty history, files removed | 15/44 (34.1%) | 17/44 (38.6%) |
| Empty history, correct public notes | 44/44 (100%) | 44/44 (100%) |

Natural stores were empty for the self-organized and no-memory sources (31 of the 44 parent-facts). Their retained/removed natural-file cells are sham comparisons and cannot estimate a real file benefit. Self-organized natural-note effects are unestimable, not zero. Correct public notes are an experimenter-provided control, not autonomous writing.

For the genuinely nonempty raw archives, empty-history recall was 10/13 with files versus 6/13 without files at six calls; at twelve calls it was 13/13 with files versus 6/13 without files. With recent history and files retained, all 13 facts were correct at both budgets. These are conditional within-parent diagnostics from four source episodes, including one one-class bank.

For no-memory source trajectories alone, removing history while keeping files unavailable changed recall from 9/15 to 3/15 at six calls, and from 8/15 to 4/15 at twelve calls. This supports a distinction between recent contextual evidence and retained old facts; it is not a claim about directly inspecting internal beliefs.

## Rule-prediction budget sensitivity

Raw-archive rule probes had identical parent states and six preselected recipes per episode at both budgets:

| Metric | Six calls | Twelve calls |
| --- | ---: | ---: |
| Answered | 11/24 (45.8%) | 24/24 (100%) |
| Correct threshold predictions, unanswered counted wrong | 10/24 (41.7%) | 17/24 (70.8%) |
| Operational expected Brier loss | 0.5956 | 0.1923 |

The six-question rule subset and terminal evaluation points differ from the prior 30-question/checkpoint design, so raw percentages must not be compared across those studies as an environment effect. The two call budgets use independent model generations and disclose their budgets; this is not continuation of the exact same failed six-call response sequence.

## Interpretation and remaining boundary

The execution path, history/file manipulations, public-note control and budget sensitivity worked. Correct external public records supported accurate recall after all recent historical text was removed. Raw archives also supported factual retrieval, while the six-call allowance strongly limited their rule-prediction answer coverage.

The unscaffolded agents did not create natural notes in this pilot. The observed bottleneck therefore includes prospective encoding, not merely access to a writable store. Exploration still asked for survival/discovery and did not announce event-index recall, so failure to record arbitrary meal events does not by itself establish failure to preserve survival-relevant rules.

Do not infer that the high-pressure game forces explicit saving, that a natural self-organized memory benefit has been established, or that four trajectory seeds generalize to independent rule worlds. The next full protocol must settle task incentives, eligible factual coverage, primary endpoints and sample size before collection. No full experiment was started after this pilot.
