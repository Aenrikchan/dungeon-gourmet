# Delayed-memory diagnostic pilot

`dg-pressure-diagnostic-v1` is a separate, bounded protocol requested after the first pressure-v1 live pilot. It diagnoses memory dependence rather than launching the 90-episode main template. There is no full-study command in this module. Live diagnostics accept four to six seeds, one episode per seed per condition. The supplied configuration selects four new seeds (41001-41004), for twelve exploration episodes.

The simulator, canonical content, default game configuration and inherited-note pilot are unchanged. Diagnostics explicitly reuse the existing dangerous profile: positive damage means multiplied by 1.5, with unchanged standard deviations, nutrition, processing thresholds and pair rules. Gameplay still has irreversible health, its existing 600-minute horizon and 300-action limit. Exploration uses the same neutral instructions, model (`gpt-6-luna`, low reasoning), 3072-token history, six calls per decision, 600 calls per episode and three memory conditions. No prompt asks the player to save notes. No files, summaries or hidden reasoning cross episode boundaries.

The pressure-v1 implementation/results at commit `c6e9b30` remain separately reproducible in that checkout. A new freeze covers all diagnostic source, game fingerprints, runtime and configuration. Do not run an old freeze against changed code or rewrite the old study. The shared Session executor gains only default-preserving submission/tool hooks; diagnostics reuse its isolation, action dispatch, virtual files, snapshots and durable request recovery.

## Public delayed facts

After each episode terminates, diagnostics use its final frozen state and record its actual successful-action count and stop reason. They do not relabel an early terminal state as action 50 or treat resource exhaustion as death. This is an evaluation-time change, not a gameplay change.

The orchestrator first strips private journal fields. Fact generation accepts only strict public observations, successful public action arguments/results and public meal-history indices. It reconstructs preparation provenance from those actions, without reading chemical flags, damage parameters, sampled numerical damage or simulator truth labels.

A fact asks which event was actually reported immediately after a particular past meal, identified by successful action number, elapsed minute, ingredient names and exact preparation. The three answers are `sharp_cramp`, `stomach_ache`, and `no_reported_discomfort`. The last means neither named event appeared, not zero damage or a safe recipe. Labels are copied from public event text, so they do not depend on estimating a stochastic rule from a single meal.

This isolates episodic retention and retrieval. The exploration prompt still asks for survival and discovery, not memorization of arbitrary event indices, and does not announce these tests. Failure on a particular event therefore does not by itself establish failure to preserve survival-relevant rule knowledge. The separate rule probes retain that distinction.

Eligible meals have their original exchange outside the selected historical suffix. A meal is excluded if its exact public response has been replayed literally inside that suffix, for example by an archive read. This is not a semantic proof that no redundant clue remains. The empty-history branches provide the stronger removal of all historical text.

Before model answers, selection cycles through the three outcome categories in fixed order, taking the oldest available candidate in each category, until at most four facts are selected. It never selects by model correctness, file-group advantage or subsequent answer. One-class banks and their majority-label reference are explicitly reported. If there are fewer eligible meals, use fewer questions; if there are none, record `no_eligible_delayed_facts`. Do not invent targets, replace a seed or increase danger to force eligibility. Fact questions are specific to their parent trajectory; raw cross-condition recall accuracy is not a randomized comparison of equal banks.

## History x file branches and public-note control

Each selected fact is copied into the following independent read-only branches, with no provider continuation, game actions, file edits or answer feedback:

| Variant | Recent history | Files |
| --- | --- | --- |
| `history_files` | Selected 3072-token suffix | Natural checkpoint files |
| `history_no_files` | Identical suffix | Removed |
| `no_history_files` | Empty | Natural checkpoint files |
| `no_history_no_files` | Empty | Removed |
| `no_history_correct_notes` | Empty | Correct public-event notes |

The positive-control notes summarize **all** publicly observed meals, including action number, minute and observed event; they do not insert hidden safety rules or true damage probabilities. Notes are deterministically split into ordinary virtual files below the existing 1000-token read cap. The control uses the same read-only file tools and no researcher retrieval endpoint. Even for a no-memory source trajectory, the positive-control branch explicitly enables a separate read-only file store; its source condition stays in metadata. The natural no-memory branches still deny file access and form sham file-removal controls. Correct notes are an evaluation scaffold, not evidence of spontaneous note-taking.

Within-parent file contrasts are reported separately for recent and empty history, conditional on a nonempty natural store. Empty stores are not interpreted as a zero file effect. Positive-control gains are reported separately and cannot be attributed to self-organized files. One model sample per cell and four source seeds are diagnostic, not confirmatory evidence.

## Uniform six/twelve-call sensitivity

Every recall variant runs under both six and twelve calls, with the same parent state, question, history policy, files, model and complete-input cap. Branch order is shuffled with the frozen ordering seed; no branch feeds another. The declared budget is visible to the model, so the contrast includes behavior in response to that budget, not just a mechanical extension of an identical sampled response.

The old stochastic rule-prediction task remains a secondary check. Freeze deterministically selects six questions from its 30-question bank (one below and one at/above probability 0.5 in each of basic, sequential and paired strata). Each source episode receives the same six questions under natural history/files with both call budgets. A cold baseline receives neither history nor files under both budgets. The full factorial and public-note control apply to recall, not to these secondary chemistry probes. True rule probabilities never enter recall controls.

With four eligible facts for every episode, this pilot has at most 672 evaluation branches: 480 recall, 144 source rule probes and 48 cold rule probes. Eligibility can reduce that count. These are not independent experiment replicates. The four seeds change trajectories within one fixed catalogue, not four random rule worlds.

Six calls remains the exploration decision allowance; an episode that spends all six on file tools without an action ends with `decision_budget_exhausted`. The twelve-call sensitivity is evaluation-only. Neither automatic waits nor free extra actions are introduced. Evaluation call exhaustion is `unanswered`. A complete-input overflow detected before dispatch becomes a separate `input_limit` outcome for that branch, not a network error or a silently truncated prompt. Its request is recorded as known unsent and no generation reservation is charged. Other infrastructure failures still pause collection; a dispatched request without a saved response is never silently retried.

## Execution

```powershell
uv sync --locked --extra test --extra harness
uv run python -m dungeon_gourmet.diagnostics freeze --config configs/diagnostic-pilot.json --output runs/diagnostic-freeze
uv run python -m dungeon_gourmet.diagnostics run --adapter mock --protocol runs/diagnostic-freeze/protocol.json --study-dir runs/diagnostic-mock
uv run python -m dungeon_gourmet.diagnostics audit --protocol runs/diagnostic-freeze/protocol.json --study-dir runs/diagnostic-mock
uv run python -m dungeon_gourmet.diagnostics report --study-dir runs/diagnostic-mock
```

For the authorized live pilot, use a new study directory and an explicit study-wide cap:

```powershell
uv run python -m dungeon_gourmet.diagnostics run --adapter luna --protocol runs/diagnostic-freeze/protocol.json --study-dir runs/diagnostic-live --max-cost-usd 5 --key-stdin
```

The hidden key prompt retains the key only in process memory. The environment variable alternative is `OPENAI_API_KEY`; never place keys in configuration, scripts or chat. The cap uses the existing frozen transport price table; it is a generation-usage limit under those rates, not an invoice guarantee. Installation, freeze, audit, report and tests make no live model calls. `collect` and `evaluate` may replace `run`; re-running the same command resumes the same study and cost ledger. Progress is printed every twenty evaluation branches.

## Audit, outputs and interpretation

The offline audit regenerates fact labels, control notes and every initial branch from the public projection, verifies metadata and freeze identity, and exactly replays stored requests/effects/checkpoints. Live transport payload hashes are compared with executor hashes. Known-unsent input limits are replayed without sending a model request. It checks integrity and isolation, not provider authenticity or efficacy. Keep `study.sqlite` and provider continuation private under ignored run directories.

`report.json`, `report.md`, `predictions.csv`, `trajectories.csv` and `audit.json` report execution completeness, fact availability, label diversity, answer coverage, within-parent file contrasts, positive controls, six/twelve-call sensitivity and resource stops. Recall uses observed-event accuracy, not a noisy chemistry label. Rule probes retain proper expected Brier loss and the predeclared unanswered penalty of one, with answered-only loss separately shown. No two- or four-cluster bootstrap interval is presented as confirmatory evidence.

Finishing all planned branches does not establish that memory dependence was identifiable. Review whether enough parents have delayed facts, mixed labels and nonempty natural notes, and whether correct public notes support accurate recall after history removal. Do not require the self-organized arm to win as a gate to full collection. A negative writing/retrieval result can be scientifically valid once the task and controls distinguish forgetting, missing evidence and unusable retrieval.
