"""Descriptive paired diagnostic summaries, without efficacy significance claims."""

from collections import Counter, defaultdict
import csv
from statistics import mean

from ..formal.questions import score
from ..formal.store import Store
from ..formal.study import write_json
from .config import DiagnosticConfig


def report(directory):
    store = Store(directory)
    try:
        protocol = store.get("protocol")
        if protocol is None:
            raise ValueError("No diagnostic protocol")
        cfg = DiagnosticConfig.model_validate(protocol["config"])
        rows, plays, banks = [], [], []
        for identifier, state in store.items("session:"):
            if state["kind"] == "play":
                world = state["simulator"]["state"]
                plays.append(
                    {
                        "seed": state["seed"],
                        "condition": state["condition"],
                        "status": state["status"],
                        "actions": world["successful_actions"],
                        "minutes": world["elapsed_minutes"],
                        "writes": state["writes"],
                        "files": len(state["files"]),
                        "requests": state["requests"],
                    }
                )
                continue
            metadata = store.get("metadata:" + identifier)
            if metadata is None or state["status"] == "running":
                continue
            row = {
                **metadata,
                "session": identifier,
                "status": state["status"],
                "answered": state["status"] == "predicted",
                "requests": state["requests"],
            }
            if metadata["task"] == "recall":
                prediction = state["prediction"] or {}
                row.update(
                    prediction=prediction.get("outcome"),
                    confidence=prediction.get("confidence"),
                    correct=prediction.get("outcome") == metadata["label"],
                )
            else:
                row.update(
                    prediction=state["prediction"],
                    **score(state["prediction"], metadata["truth"]),
                )
            rows.append(row)
        for key, facts in store.items("facts:"):
            parent = store.get(key.removeprefix("facts:"))
            counts = Counter(q["label"] for q in facts["questions"])
            banks.append(
                {
                    "seed": parent["seed"],
                    "condition": parent["condition"],
                    "actual_step": parent["simulator"]["state"]["successful_actions"],
                    "selected": facts["selected_count"],
                    "candidates": facts["eligible_candidates"],
                    "label_diversity": facts["label_diversity"],
                    "labels": dict(counts),
                    "majority_accuracy_reference": max(counts.values())
                    / sum(counts.values())
                    if counts
                    else None,
                    "eligibility": facts["eligibility"],
                    "natural_files_available": bool(parent["files"]),
                }
            )
        groups = defaultdict(list)
        for row in rows:
            groups[
                (row["task"], row["condition"], row["variant"], row["budget"])
            ].append(row)
        summaries = []
        for (task, condition, variant, budget), group in sorted(groups.items()):
            summary = {
                "task": task,
                "condition": condition,
                "variant": variant,
                "budget": budget,
                "questions": len(group),
                "parents": len({r["seed"] for r in group}),
                "coverage": mean(r["answered"] for r in group),
                "accuracy": mean(r["correct"] for r in group),
                "mean_requests": mean(r["requests"] for r in group),
                "input_limits": sum(r["status"] == "input_limit" for r in group),
            }
            if task == "rule":
                answered = [r for r in group if r["answered"]]
                summary["operational_brier"] = mean(r["expected_brier"] for r in group)
                summary["answered_only_brier"] = (
                    mean(r["expected_brier"] for r in answered) if answered else None
                )
            summaries.append(summary)
        factorial = []
        recall = [r for r in rows if r["task"] == "recall"]
        for condition in ("self_organized", "raw_archive", "no_memory"):
            for budget in cfg.evaluation_budgets:
                for kept, removed in (
                    ("history_files", "history_no_files"),
                    ("no_history_files", "no_history_no_files"),
                    ("no_history_correct_notes", "no_history_no_files"),
                ):

                    def matched(variant):
                        return {
                            (r["seed"], r["question_id"]): r
                            for r in recall
                            if r["condition"] == condition
                            and r["budget"] == budget
                            and r["variant"] == variant
                            and (
                                r["natural_files_available"]
                                or kept == "no_history_correct_notes"
                            )
                        }

                    a, b = matched(kept), matched(removed)
                    keys = sorted(a.keys() & b.keys())
                    factorial.append(
                        {
                            "condition": condition,
                            "budget": budget,
                            "kept": kept,
                            "reference": removed,
                            "paired_questions": len(keys),
                            "eligible_parents": len({k[0] for k in keys}),
                            "accuracy_gain": mean(
                                int(a[k]["correct"]) - int(b[k]["correct"])
                                for k in keys
                            )
                            if keys
                            else None,
                            "scope": "Conditional descriptive matched contrast; empty natural stores are not a zero-effect estimate",
                        }
                    )
        sensitivity = []
        history_contrasts = []
        for condition in ("self_organized", "raw_archive", "no_memory"):
            for budget in cfg.evaluation_budgets:
                for kept, removed in (
                    ("history_files", "no_history_files"),
                    ("history_no_files", "no_history_no_files"),
                ):
                    a = {
                        (r["seed"], r["question_id"]): r
                        for r in recall
                        if (r["condition"], r["budget"], r["variant"])
                        == (condition, budget, kept)
                    }
                    b = {
                        (r["seed"], r["question_id"]): r
                        for r in recall
                        if (r["condition"], r["budget"], r["variant"])
                        == (condition, budget, removed)
                    }
                    keys = a.keys() & b.keys()
                    history_contrasts.append(
                        {
                            "condition": condition,
                            "budget": budget,
                            "history": kept,
                            "reference": removed,
                            "paired_questions": len(keys),
                            "parents": len({k[0] for k in keys}),
                            "accuracy_gain_when_history_kept": mean(
                                int(a[k]["correct"]) - int(b[k]["correct"])
                                for k in keys
                            )
                            if keys
                            else None,
                        }
                    )
        for task, condition, variant in sorted(
            {(r["task"], r["condition"], r["variant"]) for r in rows}
        ):
            six = {
                (r["seed"], r["question_id"]): r
                for r in rows
                if (r["task"], r["condition"], r["variant"], r["budget"])
                == (task, condition, variant, 6)
            }
            twelve = {
                (r["seed"], r["question_id"]): r
                for r in rows
                if (r["task"], r["condition"], r["variant"], r["budget"])
                == (task, condition, variant, 12)
            }
            keys = six.keys() & twelve.keys()
            item = {
                "task": task,
                "condition": condition,
                "variant": variant,
                "paired_questions": len(keys),
                "coverage_gain_12_minus_6": mean(
                    int(twelve[k]["answered"]) - int(six[k]["answered"]) for k in keys
                )
                if keys
                else None,
                "accuracy_gain_12_minus_6": mean(
                    int(twelve[k]["correct"]) - int(six[k]["correct"]) for k in keys
                )
                if keys
                else None,
            }
            if task == "rule":
                item["brier_reduction_6_minus_12"] = (
                    mean(
                        six[k]["expected_brier"] - twelve[k]["expected_brier"]
                        for k in keys
                    )
                    if keys
                    else None
                )
            sensitivity.append(item)
        planned = store.get("planned_evaluations")
        complete = (
            len(plays) == len(cfg.seeds) * 3
            and all(p["status"] != "running" for p in plays)
            and planned is not None
            and len(rows) == planned
        )
        result = {
            "manifest": store.get("manifest"),
            "complete": complete,
            "planned_trajectories": len(cfg.seeds) * 3,
            "trajectories": plays,
            "planned_evaluations": planned,
            "completed_evaluations": len(rows),
            "missing_evaluations": planned - len(rows) if planned is not None else None,
            "fact_banks": banks,
            "summaries": summaries,
            "factorial_contrasts": factorial,
            "history_contrasts": history_contrasts,
            "budget_sensitivity": sensitivity,
            "ledger": store.get("ledger_summary"),
            "audit": store.get("audit"),
            "availability": {
                "episodes_with_delayed_facts": sum(b["selected"] > 0 for b in banks),
                "episodes_with_multiple_recall_labels": sum(
                    b["label_diversity"] >= 2 for b in banks
                ),
                "self_organized_writers": sum(
                    p["condition"] == "self_organized" and p["writes"] > 0
                    for p in plays
                ),
                "note": "Execution completeness does not establish adequate construct coverage or memory efficacy.",
            },
            "scope": "Diagnostic pilot only. Trajectory-specific recall questions are compared within the same parent; do not compare raw recall accuracies across differing parent banks as a randomized condition effect. No confirmatory bootstrap intervals.",
        }
        write_json(directory / "report.json", result)
        for name, data in (("predictions", rows), ("trajectories", plays)):
            if data:
                fields = sorted(set().union(*(r.keys() for r in data)))
                with (directory / f"{name}.csv").open(
                    "w", encoding="utf-8", newline=""
                ) as stream:
                    writer = csv.DictWriter(stream, fieldnames=fields)
                    writer.writeheader()
                    writer.writerows(data)
        lines = [
            "# Delayed-memory diagnostic pilot",
            "",
            "SYNTHETIC DEVELOPMENT DATA"
            if result["manifest"]["synthetic"]
            else "LIVE DIAGNOSTIC PILOT",
            "",
            f"Complete: {complete}. Exploration episodes: {len(plays)}/{len(cfg.seeds) * 3}. Evaluations: {len(rows)}/{planned}.",
            "",
            "| Task | Source condition | Variant | Calls | Questions | Coverage | Accuracy |",
            "| --- | --- | --- | ---: | ---: | ---: | ---: |",
        ]
        for s in summaries:
            lines.append(
                f"| {s['task']} | {s['condition']} | {s['variant']} | {s['budget']} | {s['questions']} | {s['coverage']:.3f} | {s['accuracy']:.3f} |"
            )
        lines += [
            "",
            "Fact availability, label imbalance, input limits, conditional file effects and paired budget sensitivity are reported separately in report.json.",
            "",
            result["scope"],
        ]
        (directory / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
        return result
    finally:
        store.close()
