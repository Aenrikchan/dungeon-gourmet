"""Coverage-aware reports and paired seed-cluster bootstrap contrasts."""

from collections import defaultdict
import csv
import random
from statistics import mean

from .config import CONDITIONS, FormalConfig
from .questions import score
from .store import Store
from .study import write_json


def paired_interval(values, samples, seed):
    rng = random.Random(seed)
    estimates = sorted(mean(rng.choices(values, k=len(values))) for _ in range(samples))
    return [
        estimates[int(0.025 * (samples - 1))],
        estimates[int(0.975 * (samples - 1))],
    ]


def report(directory):
    store = Store(directory)
    try:
        protocol = store.get("protocol")
        if protocol is None:
            raise ValueError("No formal study manifest")
        cfg = FormalConfig.model_validate(protocol["config"])
        bank = {q["id"]: q for q in protocol["bank"]["questions"]}
        predictions, trajectories = [], []
        for identifier, state in store.items("session:play:"):
            world = state["simulator"]["state"]
            trajectories.append(
                {
                    "session": identifier,
                    "seed": state["seed"],
                    "repetition": state["repetition"],
                    "condition": state["condition"],
                    "status": state["status"],
                    "actions": world["successful_actions"],
                    "minutes": world["elapsed_minutes"],
                    "writes": state["writes"],
                    "files": len(state["files"]),
                    "requests": state["requests"],
                }
            )
        for identifier, state in store.items("session:"):
            if state["kind"] != "evaluation":
                continue
            metadata = store.get("metadata:" + identifier)
            if metadata is None or state["status"] == "running":
                continue
            q = bank[state["question_id"]]
            predictions.append(
                {
                    "session": identifier,
                    "seed": state["seed"],
                    "repetition": state["repetition"],
                    "condition": state["condition"],
                    "status": state["status"],
                    "prediction": state["prediction"],
                    "truth": q["harm_probability"],
                    **metadata,
                    **score(state["prediction"], q["harm_probability"]),
                }
            )
        nquestions = len(bank)
        planned_trajectories = len(cfg.seeds) * cfg.repetitions * len(CONDITIONS)
        planned_predictions = (
            len(cfg.seeds)
            * cfg.repetitions
            * nquestions
            * (len(CONDITIONS) * len(cfg.checkpoints) + 1)
        )
        main = [r for r in predictions if r["variant"] == "untouched"]
        complete = (
            len(trajectories) == planned_trajectories
            and all(r["status"] != "running" for r in trajectories)
            and len(main) == planned_predictions
        )
        planned_interventions = 0
        if cfg.interventions:
            for seed in cfg.seeds:
                for rep in range(cfg.repetitions):
                    pid = f"session:play:{seed}:{rep}:self_organized"
                    for step in cfg.checkpoints:
                        parent = store.get(f"checkpoint:{pid}:{step}") or store.get(pid)
                        if parent and parent["files"]:
                            planned_interventions += nquestions
        recorded_interventions = sum(
            r["variant"] == "workspace_removed" for r in predictions
        )
        complete = complete and recorded_interventions == planned_interventions
        groups = defaultdict(list)
        for row in main:
            groups[(row["condition"], row["checkpoint"])].append(row)
        summaries = [
            {
                "condition": c,
                "checkpoint": cp,
                "scored": len(rows),
                "coverage": mean(r["answered"] for r in rows),
                "expected_brier": mean(r["expected_brier"] for r in rows),
                "threshold_accuracy": mean(r["correct"] for r in rows),
                "terminal_substitutes": sum(r["terminal_substitute"] for r in rows),
            }
            for (c, cp), rows in sorted(groups.items())
        ]
        contrasts = []
        exposure_summaries = []
        for condition in CONDITIONS:
            for flag in (
                "exact_recipe_consumed_in_window",
                "exact_recipe_consumed_outside_window_only",
            ):
                rows = [r for r in main if r["condition"] == condition and r.get(flag)]
                exposure_summaries.append(
                    {
                        "condition": condition,
                        "subset": flag,
                        "questions": len(rows),
                        "expected_brier": mean(r["expected_brier"] for r in rows)
                        if rows
                        else None,
                        "note": "Descriptive exposure subset, not a rule-identifiability certificate",
                    }
                )
        # Seeds cluster repeated model samples and all shared-bank questions.
        # No claim that different seeds imply independently sampled rule sets.
        if complete:
            for better, baseline in (
                ("self_organized", "no_memory"),
                ("self_organized", "raw_archive"),
                ("raw_archive", "no_memory"),
            ):
                values = []
                for seed in cfg.seeds:

                    def loss(condition):
                        return mean(
                            r["expected_brier"]
                            for r in main
                            if r["seed"] == seed
                            and r["condition"] == condition
                            and r["checkpoint"] == cfg.primary_checkpoint
                        )

                    values.append(loss(baseline) - loss(better))
                contrasts.append(
                    {
                        "contrast": f"{better} benefit over {baseline}",
                        "checkpoint": cfg.primary_checkpoint,
                        "mean_brier_reduction": mean(values),
                        "seed_clusters": len(values),
                        "interval_95": paired_interval(
                            values, cfg.bootstrap_samples, cfg.analysis_seed
                        ),
                        "status": "primary"
                        if (better, baseline) == ("self_organized", "no_memory")
                        else "secondary",
                    }
                )
        original = {
            (r["seed"], r["repetition"], r["checkpoint"], r["question_id"]): r
            for r in main
            if r["condition"] == "self_organized"
        }
        intervention_differences = []
        for r in predictions:
            if r["variant"] == "workspace_removed":
                key = r["seed"], r["repetition"], r["checkpoint"], r["question_id"]
                if key in original:
                    intervention_differences.append(
                        r["expected_brier"] - original[key]["expected_brier"]
                    )
        interventions = {
            "paired_questions": len(intervention_differences),
            "mean_loss_increase_after_removal": mean(intervention_differences)
            if intervention_differences
            else None,
            "ineligible_checkpoints": len(store.items("intervention_na:")),
            "interpretation": "Descriptive eligible-checkpoint contrast; no files means effect not estimable, never zero",
        }
        result = {
            "manifest": store.get("manifest"),
            "complete": complete,
            "planned_trajectories": planned_trajectories,
            "recorded_trajectories": len(trajectories),
            "planned_main_and_cold_questions": planned_predictions,
            "recorded_main_and_cold_questions": len(main),
            "missing_main_and_cold_questions": planned_predictions - len(main),
            "planned_intervention_questions": planned_interventions,
            "recorded_intervention_questions": recorded_interventions,
            "summaries": summaries,
            "contrasts": contrasts,
            "exposure_summaries": exposure_summaries,
            "interventions": interventions,
            "ledger": store.get("ledger_summary"),
            "audit": store.get("audit"),
            "scope": protocol["scope"],
            "primary": protocol["primary"],
            "unanswered_policy": "Unsubmitted predictions have loss 1; infrastructure interruptions remain missing until resumed",
        }
        write_json(directory / "report.json", result)
        for name, rows in (
            ("predictions", predictions),
            ("trajectories", trajectories),
        ):
            if rows:
                fields = sorted(set().union(*(r.keys() for r in rows)))
                with (directory / f"{name}.csv").open(
                    "w", newline="", encoding="utf-8"
                ) as stream:
                    writer = csv.DictWriter(stream, fieldnames=fields)
                    writer.writeheader()
                    writer.writerows(rows)
        lines = [
            "# High-pressure experiment report",
            "",
            "SYNTHETIC DEVELOPMENT DATA"
            if result["manifest"]["synthetic"]
            else "LIVE COLLECTION",
            "",
            f"Complete: {complete}. Trajectories: {len(trajectories)}/{planned_trajectories}. Main/cold questions: {len(main)}/{planned_predictions}.",
            "",
            "| Condition | Checkpoint | Scored | Coverage | Expected Brier (lower is better) | Threshold accuracy |",
            "| --- | ---: | ---: | ---: | ---: | ---: |",
        ]
        for row in summaries:
            lines.append(
                f"| {row['condition']} | {row['checkpoint']} | {row['scored']} | {row['coverage']:.3f} | {row['expected_brier']:.4f} | {row['threshold_accuracy']:.3f} |"
            )
        lines += ["", "Primary contrast: " + protocol["primary"], ""]
        for row in contrasts:
            lines.append(
                f"- {row['contrast']}: {row['mean_brier_reduction']:+.4f}; 95% seed-cluster bootstrap {row['interval_95']} ({row['status']})."
            )
        if not complete:
            lines.append(
                "Formal contrasts withheld until every planned cell is complete; missing infrastructure results are not agent errors."
            )
        lines += [
            "",
            "Workspace removal: " + str(interventions),
            "",
            protocol["scope"],
            "",
            "Within-arm matched question differences do not establish cross-environment causality. Fixed-catalogue seed repeats do not reproduce the peer's 96-rule world family.",
        ]
        (directory / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
        return result
    finally:
        store.close()
