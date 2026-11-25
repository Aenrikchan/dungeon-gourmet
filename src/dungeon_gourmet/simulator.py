"""Deterministic simulation core with explicitly seeded outcome noise."""

from __future__ import annotations

from copy import deepcopy
import hashlib
import json
import platform
import random
import sys

from .config import RunConfig
from .models import (
    ACTION_ADAPTER,
    Action,
    Component,
    CreateWorld,
    Item,
    Observation,
    PublicComponent,
    PublicItem,
    Snapshot,
    StepResult,
    WorldState,
)
from .rules import Catalogue


class GameError(ValueError):
    def __init__(self, code: str, message: str, status: int = 409):
        super().__init__(message)
        self.code, self.message, self.status = code, message, status


def _seed(seed: int, stream: str) -> int:
    return int.from_bytes(hashlib.sha256(f"{seed}:{stream}".encode()).digest(), "big")


def _tuples(value):
    return tuple(_tuples(x) for x in value) if isinstance(value, list) else value


class Simulator:
    def __init__(self, catalogue: Catalogue, config: RunConfig, create: CreateWorld):
        self.catalogue, self.config = catalogue, config
        self.gather_pool = [
            key for key in catalogue.ingredients if key not in config.gather_exclusions
        ]
        if (
            not self.gather_pool
            or set(config.gather_exclusions) - catalogue.ingredients.keys()
        ):
            raise ValueError("Invalid gathering pool")
        if any(
            food.ingredient_id not in catalogue.ingredients
            for food in config.starting_food
        ):
            raise ValueError("Unknown starting ingredient")
        self.foraging_rng = random.Random(_seed(create.seed, "foraging"))
        self.effect_rng = random.Random(_seed(create.seed, "effects"))
        self.state = WorldState(
            **create.model_dump(),
            health=config.initial_health,
            satiety=config.initial_satiety,
        )
        for food in config.starting_food:
            for _ in range(food.count):
                self._add_ingredient(food.ingredient_id)

    def _add_item(self, components: list[Component]) -> Item:
        item = Item(
            item_id=f"item-{self.state.next_item_id:06d}", components=components
        )
        self.state.next_item_id += 1
        self.state.inventory.append(item)
        return item

    def _add_ingredient(self, ingredient_id: str) -> Item:
        component = Component(
            source_id=f"source-{self.state.next_source_id:06d}",
            ingredient_id=ingredient_id,
        )
        self.state.next_source_id += 1
        return self._add_item([component])

    def _item(self, item_id: str) -> Item:
        item = next((x for x in self.state.inventory if x.item_id == item_id), None)
        if item is None:
            raise GameError("unknown_item", "That item is not in your inventory.", 404)
        return item

    def observe(self) -> Observation:
        inventory = []
        for item in sorted(self.state.inventory, key=lambda x: x.item_id):
            components = [
                PublicComponent(
                    name=self.catalogue.ingredients[c.ingredient_id]["display_name"],
                    description=self.catalogue.describe(c),
                    processing_history=deepcopy(c.history),
                )
                for c in item.components
            ]
            inventory.append(
                PublicItem(
                    item_id=item.item_id,
                    name=" + ".join(c.name for c in components),
                    components=components,
                )
            )
        health = (
            "You have died."
            if self.state.status == "dead"
            else self.config.health_bands.describe(self.state.health)
        )
        return Observation(
            world_id=self.state.world_id,
            chain_id=self.state.chain_id,
            episode_id=self.state.episode_id,
            status=self.state.status,
            elapsed_minutes=self.state.elapsed_minutes,
            remaining_minutes=self.config.horizon_minutes - self.state.elapsed_minutes,
            successful_actions=self.state.successful_actions,
            health_description=health,
            hunger_description=self.config.hunger_bands.describe(self.state.satiety),
            inventory=inventory,
        )

    def _validate(self, action: Action) -> int:
        if self.state.status != "active":
            raise GameError(
                "terminal",
                "This episode has ended. No further world actions are allowed.",
            )
        kind = action.type
        if kind in ("inspect", "eat", "discard"):
            self._item(action.item_id)
            duration = getattr(self.config, f"{kind}_minutes")
        elif kind in ("cook", "wait"):
            duration = action.duration
            if kind == "cook":
                portions = sum(
                    len(self._item(key).components) for key in action.item_ids
                )
                if portions > 2:
                    raise GameError(
                        "portion_limit",
                        "A dish may contain at most two source portions.",
                    )
        else:
            duration = self.config.gather_minutes
            if (
                len(self.state.inventory) + self.config.gather_count
                > self.config.inventory_capacity
            ):
                raise GameError(
                    "inventory_full", "Free two inventory slots before gathering."
                )
        if self.state.elapsed_minutes + duration > self.config.horizon_minutes:
            raise GameError(
                "insufficient_time", "That action would exceed the remaining game time."
            )
        return duration

    def _sample(self, parameters: dict) -> tuple[float, float]:
        raw = (
            float(parameters["mean"])
            if parameters["std"] == 0
            else self.effect_rng.gauss(parameters["mean"], parameters["std"])
        )
        return raw, max(0.0, raw)

    def step(
        self, action: Action | dict, request_id: str = "core"
    ) -> tuple[StepResult, dict]:
        action = ACTION_ADAPTER.validate_python(action)
        duration = self._validate(action)
        before = {"health": self.state.health, "satiety": self.state.satiety}
        events, draws, rules, pair_ids = [], [], [], []
        nutrition = food_damage = 0.0
        if action.type == "gather":
            for _ in range(self.config.gather_count):
                item = self._add_ingredient(self.foraging_rng.choice(self.gather_pool))
                name = self.catalogue.ingredients[item.components[0].ingredient_id][
                    "display_name"
                ]
                events.append(f"You bring back {name}.")
        elif action.type == "inspect":
            item = self._item(action.item_id)
            events.extend(self.catalogue.describe(c) for c in item.components)
        elif action.type == "discard":
            self.state.inventory.remove(self._item(action.item_id))
            events.append("You discard the item.")
        elif action.type == "cook":
            inputs = [self._item(key) for key in action.item_ids]
            components = sorted(
                [c for item in inputs for c in item.components],
                key=lambda c: c.source_id,
            )
            for component in components:
                rules.extend(
                    {"source_id": component.source_id, "rule_id": rule}
                    for rule in self.catalogue.process(
                        component, action.operation, duration
                    )
                )
            pair_events, pair_ids = self.catalogue.apply_pair(
                components, action.operation, duration
            )
            for item in inputs:
                self.state.inventory.remove(item)
            self._add_item(components)
            events.append(
                f"You finish processing the food ({action.operation}, {duration} minutes)."
            )
            events.extend(pair_events)
        elif action.type == "eat":
            item = self._item(action.item_id)
            for component in sorted(item.components, key=lambda c: c.source_id):
                parameters = self.catalogue.effects(component)
                nraw, n = self._sample(parameters["nutrition"])
                draw, damage = self._sample(parameters["damage"])
                nutrition += n
                food_damage += damage
                draws.append(
                    {
                        "source_id": component.source_id,
                        "parameters": parameters,
                        "raw_nutrition": nraw,
                        "raw_damage": draw,
                        "nutrition": n,
                        "damage": damage,
                    }
                )
            self.state.satiety = min(
                self.config.satiety_cap, self.state.satiety + nutrition
            )
            self.state.health = max(0.0, self.state.health - food_damage)
            self.state.inventory.remove(item)
            events.append("You finish eating.")
            if food_damage >= 15:
                events.append("A sharp cramp passes through your stomach.")
            elif food_damage >= 5:
                events.append("Your stomach aches.")
        else:
            events.append("Time passes at the camp.")
        starvation_minutes = max(
            0.0, duration - self.state.satiety / self.config.hunger_per_minute
        )
        starvation_damage = (
            starvation_minutes * self.config.starvation_damage_per_minute
        )
        self.state.health = max(0.0, self.state.health - starvation_damage)
        self.state.satiety = max(
            0.0, self.state.satiety - duration * self.config.hunger_per_minute
        )
        self.state.elapsed_minutes += duration
        self.state.successful_actions += 1
        if self.state.health == 0:
            self.state.status = "dead"
            events.append("Your body gives out. This episode has ended.")
        elif self.state.elapsed_minutes == self.config.horizon_minutes:
            self.state.status = "horizon_reached"
            events.append("The observation period has ended.")
        elif self.state.successful_actions >= self.config.action_limit:
            self.state.status = "action_limit"
            events.append("The episode's action limit has been reached.")
        result = StepResult(
            request_id=request_id,
            action_duration=duration,
            events=events,
            observation=self.observe(),
        )
        internal = {
            "before": before,
            "after": {"health": self.state.health, "satiety": self.state.satiety},
            "nutrition": nutrition,
            "food_damage": food_damage,
            "starvation_damage": starvation_damage,
            "draws": draws,
            "processing_rules": rules,
            "pair_rules": pair_ids,
        }
        return result, internal

    def snapshot(self) -> Snapshot:
        return Snapshot(
            python_version=platform.python_version(),
            runtime_platform=f"{sys.platform}:{platform.machine()}",
            content_fingerprint=self.catalogue.fingerprint,
            config_fingerprint=self.config.fingerprint(),
            state=self.state.model_copy(deep=True),
            foraging_rng=json.loads(json.dumps(self.foraging_rng.getstate())),
            effect_rng=json.loads(json.dumps(self.effect_rng.getstate())),
        )

    @classmethod
    def restore(cls, catalogue: Catalogue, config: RunConfig, value: Snapshot | dict):
        snapshot = Snapshot.model_validate(value)
        if (
            snapshot.content_fingerprint != catalogue.fingerprint
            or snapshot.config_fingerprint != config.fingerprint()
            or snapshot.python_version != platform.python_version()
            or snapshot.runtime_platform != f"{sys.platform}:{platform.machine()}"
        ):
            raise ValueError(
                "Snapshot runtime, content, or configuration does not match"
            )
        self = cls(
            catalogue,
            config,
            CreateWorld(
                world_id=snapshot.state.world_id,
                chain_id=snapshot.state.chain_id,
                episode_id=snapshot.state.episode_id,
                seed=snapshot.state.seed,
            ),
        )
        self.state = snapshot.state.model_copy(deep=True)
        s = self.state
        if (
            s.health > config.initial_health
            or s.satiety > config.satiety_cap
            or s.elapsed_minutes > config.horizon_minutes
            or s.successful_actions > config.action_limit
            or len(s.inventory) > config.inventory_capacity
        ):
            raise ValueError("Snapshot state exceeds run limits")
        expected = (
            "dead"
            if s.health == 0
            else "horizon_reached"
            if s.elapsed_minutes == config.horizon_minutes
            else "action_limit"
            if s.successful_actions == config.action_limit
            else "active"
        )
        if s.status != expected:
            raise ValueError("Snapshot terminal state is inconsistent")
        item_ids, sources = set(), set()
        for item in s.inventory:
            if item.item_id in item_ids or not item.item_id.startswith("item-"):
                raise ValueError("Invalid or duplicate item identity")
            item_ids.add(item.item_id)
            if int(item.item_id.removeprefix("item-")) >= s.next_item_id:
                raise ValueError("Item counter would reuse an identity")
            for c in item.components:
                if (
                    c.ingredient_id not in catalogue.ingredients
                    or c.source_id in sources
                ):
                    raise ValueError("Unknown ingredient or duplicate source")
                if (
                    not c.source_id.startswith("source-")
                    or int(c.source_id.removeprefix("source-")) >= s.next_source_id
                ):
                    raise ValueError("Source counter would reuse an identity")
                if len(c.flags) != len(set(c.flags)) or set(c.flags) - set(
                    catalogue.ingredients[c.ingredient_id]["flags"]
                ):
                    raise ValueError("Invalid component flags")
                sources.add(c.source_id)
        self.foraging_rng.setstate(_tuples(snapshot.foraging_rng))
        self.effect_rng.setstate(_tuples(snapshot.effect_rng))
        return self
