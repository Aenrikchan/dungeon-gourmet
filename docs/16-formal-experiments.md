# Formal high-pressure experiments

The `dungeon_gourmet.formal` module implements `dg-pressure-v1`. It is independent of the historical `dg-inheritance-smoke-v1` runner and does not modify the simulator, canonical catalogue, recipe semantics, default game configuration, human UI, or previous study data. No live collection is started by installation, freezing, reporting, auditing, or tests.

## Research question and scope

Does a writable workspace produce better retained food knowledge than a bounded history alone in the high-pressure environment? The primary contrast is the reduction in operational expected Brier loss for `self_organized` relative to `no_memory` at the frozen primary checkpoint. `self_organized` versus `raw_archive`, and `raw_archive` versus `no_memory`, are secondary contrasts. Positive reported reductions favor the first condition.

Each seed/repetition has three independent episodes, with no death note stage, inherited note, shared files, or cross-episode conversation. Conditions share the model, play instructions, public observations, file tool definitions, history window and budgets. Only the capability statement and enforced file permissions differ:

- `self_organized`: initially empty read/write workspace, with no instruction to take notes.
- `raw_archive`: automatic read-only records of successful game actions and public responses. Invalid actions and researcher state are not archived.
- `no_memory`: file calls return permission errors; schemas remain present.

All file-backed conditions share the peer's lexical retrieval algorithm (vendored with provenance in `formal/peer_search.py`), including 200-character line snippets, and reuse the existing workspace's paths, quotas and token output cap. The legacy inheritance search is unchanged. Current inventory still exposes processing history, exactly as in the existing game. The experiment controls conversational history; it does not claim that every non-file information channel has been removed. Visible assistant text and tool arguments can carry information inside the sliding window. The historical inheritance runner remains available separately.

The main template contains 10 seeds and 3 model repetitions, for 90 exploration episodes. This is a configurable starting design, not a power calculation. Seeds change stochastic trajectories within one fixed catalogue; they do not sample distinct hidden rule worlds. Analysis averages repetitions within each seed and uses paired seed-cluster bootstrap intervals (10,000 resamples). Inference is conditional on this catalogue. Different policies can consume the same seeded RNG streams differently; matched seeds do not force identical experiences.

## Reuse and differences from the peer implementation

Reference: [Dungeon_Gourmet_Public at 25181c5c](https://github.com/Ryth0312/Dungeon_Gourmet_Public/tree/25181c5c21859e1b3cfe1316c9070a766d9afea6).

The three conditions, suffix of complete historical exchanges, decision-only provider continuation, fixed question bank, isolated read-only branches, terminal substitutes, paired inference, and workspace-removal intervention follow the peer's architecture. The standalone `memory/search.py` implementation is directly reused in `formal/peer_search.py`, with its original commit/path recorded; the rest is adapted to this simulator. Existing owner code is directly reused for tokenization, history selection, tool schemas/argument validation, virtual files, stochastic simulation, content derivation, Responses transport, and price accounting. This is a simulator-specific adapter, not a claim of byte-identical harnesses or a copied 96-rule evaluator.

Formal play invokes the same `Simulator.step` core used by the HTTP service, in process, so simulator snapshots and runner state can commit together. Player tools receive only `Observation`/`StepResult` projections. They cannot access the Python process, files, database, content objects, snapshots, or research labels. The orchestration layer has private access for freezing, checkpointing and scoring. Core/API parity remains covered by the existing backend tests. The formal adapter has no `compute` tool. JSON observations and retrieval formatting retain the owner's implementation, so equal nominal windows do not imply equal effective history spans across environments. There is no aggregate per-episode token ceiling beyond call budgets and the complete-input ceiling; the study-wide spend cap remains enforced.

Do not directly compare raw accuracy or survival numbers to the peer as if only difficulty changed. Historical peer data can be a reference; causal claims about environment changes require a contemporary matched bridge experiment. The existing 96-rule certificates and held-out-variety transfer annotations are not applicable to this fixed 20-ingredient catalogue and are not manufactured here.

## Game balance is preserved

The protocol explicitly selects either existing canonical content (`damage_multiplier: 1.0`) or the existing dangerous pilot derivation (`1.5`, the supplied templates). The latter is the same transformation already used by `prepare_profile`: multiply positive damage means by 1.5, leave standard deviations, zero damage, food nutrition, thresholds and pair rules unchanged. No new danger rule or health recovery policy is introduced. Source content stays unchanged. The derived content/config and both fingerprints live under a separate freeze bundle. The game still has its existing 600-minute horizon and 300-action limit.

Template checkpoints are successful actions 10, 25 and 50, with 50 primary; these are measurement points, not a shortened game horizon. They reflect the short pilot trajectories. Change them before freeze if the protocol needs the peer's 50/100/200. An episode continues to its normal terminal boundary or configured model-call limit. For later scheduled checkpoints after an earlier terminal/model-budget stop, the frozen terminal snapshot substitutes and is explicitly marked. Infrastructure failures pause collection and remain missing until recovered.

## Stochastic prediction and scoring

Freeze generates one reproducible 30-question bank shared across all conditions, seeds, repetitions and checkpoints. It contains 10 basic one-source probes (raw or one operation), 10 sequential one-source probes (two ordered operations), and 10 paired probes (two portions processed jointly). Each stratum is balanced 5/5 around the true probability threshold 0.5. Durations are stated exactly. The generator raises if balance cannot be achieved; it never changes the specification after model answers.

Question text contains public names, raw descriptions and preparation steps. Private recipes, flags, labels, strata and fingerprints are never included in a player request. These probes measure rule knowledge, not guaranteed experience coverage or held-out ingredient transfer. There is no evidence-identifiability certificate; absence of a learned rule can reflect insufficient exposure as well as forgetting.

Prediction CSVs annotate whether the exact public preparation trace was consumed, whether such a consumption exchange remains in the selected window, and whether it appears only outside that window. These annotations are reconstructed from public names and successful cooking/eating actions; they are not evidence that a stochastic outcome identifies the true rule. Different preparations that happen to have the same hidden effect are not treated as equivalent. Paired preparation order is preserved.

The target is `P(total intrinsic food damage > 0)` for a fresh serving, excluding starvation. For each component's clipped Normal damage, `P(damage = 0) = Phi(-mean/std)`; zero-standard-deviation components are deterministic. Independent component probabilities multiply. Preparation and pair effects are evaluated with the unchanged rule engine; computing labels does not draw from either gameplay RNG. Expected clipped damage is also stored for researcher inspection, not sent to the model.

Given submitted probability `q` and true probability `p`, expected Brier loss is `(q-p)^2 + p*(1-p)`. This integrates over outcome noise rather than scoring against one arbitrary sampled meal. Unsubmitted probes receive an explicit operational penalty of 1 and count as incorrect on secondary threshold accuracy. Reports include answer coverage; the penalized operational score is distinct from answered-only calibration. Missing infrastructure results are not converted to wrong answers. Formal contrasts are withheld while planned cells or eligible removal branches are incomplete.

Every question starts from the selected history and a copied read-only file store. It has no current inventory header, provider continuation, game tools, edit tools, answer feedback, or shared question history. A cold baseline receives neither history nor files. Each eligible self-organized checkpoint is also tested with all files removed, while retaining identical history and questions. Empty-file checkpoints are `no_nonempty_files`: their removal effect is unestimable, not zero. Removal summaries are descriptive and conditional on eligible checkpoints; targeted-claim edits and human artifact coding are not implemented.

## Commands

Install the pinned Python 3.11 environment, including the optional harness and test dependencies:

```powershell
uv sync --locked --extra test --extra harness
uv run python -m dungeon_gourmet.formal freeze --config configs/formal-pilot.json --output runs/formal-pilot-freeze
uv run python -m dungeon_gourmet.formal run --adapter mock --protocol runs/formal-pilot-freeze/protocol.json --study-dir runs/formal-mock
uv run python -m dungeon_gourmet.formal audit --protocol runs/formal-pilot-freeze/protocol.json --study-dir runs/formal-mock
uv run python -m dungeon_gourmet.formal report --study-dir runs/formal-mock
```

Mock results are prominently labeled synthetic and cannot be mixed with Luna data. `collect` and `evaluate` may replace `run` to execute the two phases separately. No key is needed offline. For an explicitly authorized live pilot, use a new study directory and a positive study-wide cap:

```powershell
uv run python -m dungeon_gourmet.formal run --adapter luna --protocol runs/formal-pilot-freeze/protocol.json --study-dir runs/formal-live-pilot --max-cost-usd 5 --key-stdin
```

The key prompt is echo-disabled; alternatively read `OPENAI_API_KEY` from the process environment. Credentials are never configuration or trace fields. USD amounts are limits, not cost estimates. Rates are the existing transport's recorded 2026-11-27 price table and are frozen with provenance; verify/update that table before freezing a new paid study if pricing changed.

After pilot review, freeze `configs/formal-main.json` into a new directory. The main configuration is an editable template; sample size, checkpoints and primary contrast should be settled before collection. Freezing does not launch a study or assert statistical power.

## Persistence, recovery and audit

One SQLite database per study uses WAL, full synchronization, an exclusive process lock, persisted dollar reservations and atomic local-effect/runner/checkpoint commits. State includes game RNG snapshots, files, full researcher-side history, selected decision base, within-decision continuation and pending exchange blocks. Only the selected suffix enters model input. The frozen code, runtime, game content/configuration, question bank, adapter and cost cap cannot silently change on resume.

Re-run the same command after interruption. A saved response is reused, not requested again; local effects replay from the pre-action simulator snapshot if necessary. If a request was marked dispatched but no response was durably received, recovery stops for manual reconciliation. It never silently repeats a potentially billed request. Unknown charges keep their full reservation. This is conservative recovery, not provider-side exactly-once delivery. The runner is sequential and interleaves seed/repetition/condition cells with a frozen ordering seed.

The offline audit regenerates planned initial branches and replays exact request hashes, responses, tool effects and checkpoints without network access. It checks freeze identity, request construction, action-boundary isolation, branch initialization, complete-input counts recorded by the transport and the persisted cost cap. It is not proof of remote-provider authenticity. Audit can validate an incomplete collection's recorded prefix; completion is separately reported.

Outputs are `report.md`, `report.json`, `predictions.csv`, `trajectories.csv`, and `audit.json`. `study.sqlite` contains researcher-only state and provider continuation, so keep it private. Main and cold questions missing because collection stopped are reported as missing. Do not merge result directories or retrofit changed code into a frozen study.

## Validation

```powershell
uv run pytest -q
uv run ruff check src tests tools
uv run python tools/content.py validate
uv run python tools/content.py render --check
uv run python tools/check_repository.py
uv run python tools/smoke_backend.py
```

Formal tests cover condition permissions, identical retrieval, public-only archives, reasoning expiration, clean checkpoints, independent read-only/cold/removed branches, analytic stochastic labels, balanced reproducible banks, crash recovery, ambiguous requests, durable reservations, missingness, complete offline studies, idempotent reruns, tamper rejection and a synthetic file-dependent removal pipeline. These are implementation checks, not evidence that Luna benefits from memory.
