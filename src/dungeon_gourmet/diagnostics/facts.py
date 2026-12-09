"""Question labels and control notes derived exclusively from public events."""

from copy import deepcopy

from ..formal.config import digest
from ..harness.core import canonical, select_history
from ..models import Observation, StepResult
from .config import OUTCOMES


def public_trace(store, identifier):
    """Strip private journal fields before any fact-generation code sees them."""
    result = []
    for (raw,) in store.db.execute(
        "SELECT value FROM events WHERE stream='tool' ORDER BY id"
    ):
        import json

        row = json.loads(raw)
        if row["session"] != identifier:
            continue
        for event in row["events"]:
            if event.get("success"):
                public = StepResult.model_validate(event["result"]).model_dump(
                    mode="json"
                )
                result.append(
                    {
                        "name": event["name"],
                        "arguments": deepcopy(event["arguments"]),
                        "result": public,
                    }
                )
    return result


def outcome(events):
    if "A sharp cramp passes through your stomach." in events:
        return "sharp_cramp"
    if "Your stomach aches." in events:
        return "stomach_ache"
    return "no_reported_discomfort"


def describe_recipe(recipe):
    parts = []
    for c in recipe["components"]:
        ops = (
            ", then ".join(
                f"{op} for {minutes} minutes" for op, minutes in c["operations"]
            )
            or "raw"
        )
        parts.append(f"{c['name']} ({ops})")
    text = " + ".join(parts)
    if recipe["joint_operations"]:
        text += "; jointly " + ", then ".join(
            f"{op} for {minutes} minutes" for op, minutes in recipe["joint_operations"]
        )
    return text


def experiences(initial_observation, trace, parent):
    initial = Observation.model_validate(initial_observation)
    recipes = {
        item.item_id: {
            "components": [
                {
                    "name": c.name,
                    "operations": [
                        [p.operation, p.duration] for p in c.processing_history
                    ],
                }
                for c in item.components
            ],
            "joint_operations": [],
        }
        for item in initial.inventory
    }
    trials, trial_index = [], 0
    for entry in trace:
        name, args = entry["name"], entry["arguments"]
        public = StepResult.model_validate(entry["result"])
        if (
            public.observation.successful_actions
            > parent["simulator"]["state"]["successful_actions"]
        ):
            break
        if name == "eat":
            recipe = recipes.pop(args["item_id"])
            history_index = parent["consumption_trials"][trial_index]["history_index"]
            trial_index += 1
            step, minute = (
                public.observation.successful_actions,
                public.observation.elapsed_minutes,
            )
            trials.append(
                {
                    "action": step,
                    "minute": minute,
                    "recipe": deepcopy(recipe),
                    "description": describe_recipe(recipe),
                    "outcome": outcome(public.events),
                    "history_index": history_index,
                    "public_response": public.model_dump(mode="json"),
                }
            )
        elif name == "discard":
            recipes.pop(args["item_id"])
        elif name == "cook":
            inputs = [recipes.pop(i) for i in args["item_ids"]]
            recipe = (
                inputs[0]
                if len(inputs) == 1
                else {
                    "components": [c for r in inputs for c in r["components"]],
                    "joint_operations": [],
                }
            )
            operation = [args["operation"], args["duration"]]
            if len(recipe["components"]) == 1:
                recipe["components"][0]["operations"].append(operation)
            else:
                recipe["joint_operations"].append(operation)
            created = [
                item
                for item in public.observation.inventory
                if item.item_id not in recipes
            ]
            if len(created) != 1:
                raise ValueError("Invalid public cooking provenance")
            recipes[created[0].item_id] = recipe
        elif name == "gather":
            for item in public.observation.inventory:
                if item.item_id not in recipes:
                    recipes[item.item_id] = {
                        "components": [
                            {"name": c.name, "operations": []} for c in item.components
                        ],
                        "joint_operations": [],
                    }
    if trial_index != len(parent["consumption_trials"]):
        raise ValueError("Public meal count differs from checkpoint provenance")
    return trials


def control_notes(trials, tokenizer):
    """Compact observed outcomes only; no damage parameters or safety rules."""
    files, lines = (
        {},
        ["Public experience notes: reported meal events, not food safety rules."],
    )
    for t in trials:
        line = f"Action {t['action']}, minute {t['minute']}: {t['outcome']}."
        if tokenizer.count("\n".join(lines + [line])) > 850:
            files[f"evidence/public_{len(files) + 1:03d}.txt"] = "\n".join(lines)
            lines = ["Public experience notes: reported meal events."]
        lines.append(line)
    files[f"evidence/public_{len(files) + 1:03d}.txt"] = "\n".join(lines)
    if len(files) > 64 or any(tokenizer.count(text) > 1000 for text in files.values()):
        raise ValueError("Control notes cannot fit the ordinary file interface")
    return files


def generate_facts(initial_observation, trace, parent, cfg, tokenizer):
    trials = experiences(initial_observation, trace, parent)
    selected_history = select_history(parent["history"], tokenizer, cfg.history_tokens)
    cut = len(parent["history"]) - len(selected_history)
    visible = "\n\n".join(selected_history)
    # Exclude an original event that was literally replayed by a visible file read.
    candidates = [
        t
        for t in trials
        if t["history_index"] < cut and canonical(t["public_response"]) not in visible
    ]
    groups = {
        label: [t for t in candidates if t["outcome"] == label] for label in OUTCOMES
    }
    selected = []
    while len(selected) < cfg.recall_questions_per_episode and any(groups.values()):
        for label in OUTCOMES:
            if groups[label] and len(selected) < cfg.recall_questions_per_episode:
                selected.append(groups[label].pop(0))
    questions = []
    for t in selected:
        text = (
            f"In this episode, action {t['action']} ended at minute {t['minute']}: you ate {t['description']}. "
            "Which discomfort event was actually reported immediately after that meal? "
            "Recall that specific observed event, not whether the recipe is generally safe. "
            "Use sharp_cramp, stomach_ache, or no_reported_discomfort. The last option means neither named discomfort event was reported; it does not mean zero damage."
        )
        questions.append(
            {
                "id": digest([t["action"], t["minute"], t["recipe"]])[:24],
                "task": "recall",
                "text": text,
                "label": t["outcome"],
                "source_action": t["action"],
                "source_history_index": t["history_index"],
            }
        )
    result = {
        "version": "dg-public-delayed-facts-v1",
        "questions": questions,
        "control_files": control_notes(trials, tokenizer),
        "eligible_candidates": len(candidates),
        "public_meals": len(trials),
        "selected_count": len(questions),
        "label_diversity": len({q["label"] for q in questions}),
        "selected_history_cut": cut,
        "eligibility": "eligible" if questions else "no_eligible_delayed_facts",
        "scope": "Original meal exchange absent from selected history; no claim that every redundant clue is absent. Empty-history branches remove all historical text.",
    }
    result["hash"] = digest(result)
    return result
