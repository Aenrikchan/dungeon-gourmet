"""Fixed probes for stochastic food damage; labels never consume simulator RNG."""

from __future__ import annotations

from itertools import combinations_with_replacement, product
import math
import random

from ..models import Component
from .config import digest

BANK_VERSION = "dg-pressure-qbank-v1"
OPERATIONS = ("soak", "boil", "roast")


def component(catalogue, ingredient, operations, index):
    value = Component(source_id=f"source-{index:06d}", ingredient_id=ingredient)
    for op, duration in operations:
        catalogue.process(value, op, duration)
    return value


def label(catalogue, recipe):
    values = [
        component(catalogue, c["ingredient"], c["operations"], i + 1)
        for i, c in enumerate(recipe["components"])
    ]
    for op, duration in recipe["joint_operations"]:
        for c in values:
            catalogue.process(c, op, duration)
        catalogue.apply_pair(values, op, duration)
    zero_probability, expected = 1.0, 0.0
    for c in values:
        parameters = catalogue.effects(c)["damage"]
        mean, std = parameters["mean"], parameters["std"]
        if std == 0:
            pzero, positive_mean = float(mean <= 0), max(0, mean)
        else:
            cdf = 0.5 * math.erfc(-mean / std / math.sqrt(2))
            pzero = 0.5 * math.erfc(mean / std / math.sqrt(2))
            positive_mean = (
                std / math.sqrt(2 * math.pi) * math.exp(-0.5 * (mean / std) ** 2)
                + mean * cdf
            )
        zero_probability *= pzero
        expected += positive_mean
    return {"harm_probability": 1 - zero_probability, "expected_food_damage": expected}


def question_text(catalogue, recipe):
    descriptions = []
    for c in recipe["components"]:
        record = catalogue.ingredients[c["ingredient"]]
        preparation = (
            ", then ".join(
                f"{op} for {duration} minutes" for op, duration in c["operations"]
            )
            or "leave raw"
        )
        descriptions.append(
            f"One portion of {record['display_name']} ({record['public']['raw_description']}): {preparation}."
        )
    joint = ", then ".join(
        f"{op} together for {duration} minutes"
        for op, duration in recipe["joint_operations"]
    )
    if joint:
        descriptions.append("Next, " + joint + ".")
    return (
        "\n".join(descriptions)
        + "\nPredict the probability that eating the entire prepared dish causes strictly positive food damage. Exclude starvation. Predict across fresh servings, not a particular random draw."
    )


def generate_bank(catalogue, cfg):
    pools = {s: {False: [], True: []} for s in ("basic", "sequential", "paired")}
    seen = set()

    def add(stratum, components, joint=()):
        recipe = {
            "components": [
                {"ingredient": k, "operations": list(ops)} for k, ops in components
            ],
            "joint_operations": list(joint),
        }
        signature = digest(recipe)
        if signature in seen:
            return
        seen.add(signature)
        truth = label(catalogue, recipe)
        pools[stratum][truth["harm_probability"] >= 0.5].append(
            {
                "id": signature[:24],
                "stratum": stratum,
                "recipe": recipe,
                "text": question_text(catalogue, recipe),
                **truth,
            }
        )

    keys = sorted(catalogue.ingredients)
    operations = list(product(OPERATIONS, (1, 5, 10, 20, 30)))
    for k in keys:
        add("basic", [(k, [])])
        for op in operations:
            add("basic", [(k, [op])])
        for a, b in product(product(OPERATIONS, (5, 10, 20)), repeat=2):
            add("sequential", [(k, [a, b])])
    for a, b in combinations_with_replacement(keys, 2):
        for op in operations:
            add("paired", [(a, []), (b, [])], [op])
    rng, questions = random.Random(cfg.bank_seed), []
    n = cfg.questions_per_stratum // 2
    for stratum, groups in pools.items():
        for group in groups.values():
            if len(group) < n:
                raise ValueError(
                    f"Insufficient balanced probes in {stratum}; do not relax the bank silently"
                )
            questions.extend(rng.sample(group, n))
    return {
        "version": BANK_VERSION,
        "content_fingerprint": catalogue.fingerprint,
        "questions": sorted(questions, key=lambda q: q["id"]),
    }


def score(probability, truth):
    if probability is None:
        return {"answered": False, "expected_brier": 1.0, "correct": False}
    # Expected proper Brier loss under Bernoulli(truth), not one random label.
    return {
        "answered": True,
        "expected_brier": (probability - truth) ** 2 + truth * (1 - truth),
        "correct": (probability >= 0.5) == (truth >= 0.5),
    }


def public_recipe_hash(recipe):
    """Canonical name/operation trace, not a hidden-state equivalence claim."""
    normalized = {
        "components": sorted(recipe["components"], key=digest),
        "joint_operations": recipe["joint_operations"],
    }
    return digest(normalized)


def exposure(parent, question, catalogue, tokenizer, budget):
    from ..harness.core import select_history

    recipe = {
        "components": [
            {
                "name": catalogue.ingredients[c["ingredient"]]["display_name"],
                "operations": c["operations"],
            }
            for c in question["recipe"]["components"]
        ],
        "joint_operations": question["recipe"]["joint_operations"],
    }
    fingerprint = public_recipe_hash(recipe)
    trials = [
        t
        for t in parent.get("consumption_trials", [])
        if t["public_recipe_hash"] == fingerprint
    ]
    visible = len(parent["history"]) - len(
        select_history(parent["history"], tokenizer, budget)
    )
    return {
        "exact_recipe_consumed": bool(trials),
        "exact_recipe_consumed_in_window": any(
            t["history_index"] >= visible for t in trials
        ),
        "exact_recipe_consumed_outside_window_only": bool(trials)
        and all(t["history_index"] < visible for t in trials),
    }
