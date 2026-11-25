"""Pure flag-based content evaluation. No time, sampling, HTTP, or model calls."""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path

from .content import ROOT, build_bundle, fingerprint, load_package
from .models import Component, Processing


def matches(condition: dict, flags: list[str]) -> bool:
    present = set(flags)
    return (
        set(condition["all_flags"]) <= present
        and not set(condition["none_flags"]) & present
    )


class Catalogue:
    def __init__(self, root: Path = ROOT):
        manifest, ingredients, pairs, _ = load_package(root)
        self.fingerprint = fingerprint(build_bundle(manifest, ingredients, pairs))
        self.content_version = manifest["content_version"]
        self.ingredients = {item["id"]: item for item in ingredients}
        self.pairs = {frozenset(pair["ingredients"]): pair for pair in pairs}

    def process(self, component: Component, operation: str, duration: int) -> list[str]:
        item = self.ingredients[component.ingredient_id]
        # All conditions use the same pre-operation state, not rule-array order.
        before = component.flags[:]
        flags = set(before)
        triggered = []
        for rule in item["processing_rules"]:
            if (
                rule["operation"] == operation
                and duration >= rule["min_duration"]
                and matches(rule["requires"], before)
            ):
                flags.update(rule["set_flags"])
                triggered.append(rule["id"])
        component.flags = sorted(flags)
        component.history.append(Processing(operation=operation, duration=duration))
        return triggered

    def apply_pair(
        self, components: list[Component], operation: str, duration: int
    ) -> tuple[list[str], list[str]]:
        if len(components) != 2:
            return [], []
        pair = self.pairs.get(frozenset(c.ingredient_id for c in components))
        if (
            pair is None
            or pair["trigger"]["operation"] != operation
            or duration < pair["trigger"]["min_duration"]
        ):
            return [], []
        for effect in pair["effects"]:
            for component in components:
                if component.ingredient_id == effect["target_ingredient"]:
                    component.base_cleared = True
        return [pair["public_event"]], [pair["id"]]

    def effects(self, component: Component) -> dict:
        item = self.ingredients[component.ingredient_id]
        selected = next(
            (
                case
                for case in sorted(item["effect_cases"], key=lambda c: -c["priority"])
                if matches(case["when"], component.flags)
            ),
            None,
        )
        effects = deepcopy(selected["effects"] if selected else item["raw_effects"])
        source = selected["damage_source"] if selected else item["raw_damage_source"]
        if component.base_cleared and source == "base":
            effects["damage"] = {"mean": 0, "std": 0}
        return effects

    def describe(self, component: Component) -> str:
        public = self.ingredients[component.ingredient_id]["public"]
        selected = next(
            (
                case
                for case in sorted(
                    public["state_descriptions"], key=lambda c: -c["priority"]
                )
                if matches(case["when"], component.flags)
            ),
            None,
        )
        if selected:
            return selected["text"]
        if component.history:
            return public["operation_descriptions"][component.history[-1].operation]
        return public["raw_description"]
