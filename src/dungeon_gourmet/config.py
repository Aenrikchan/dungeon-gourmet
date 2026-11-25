"""Validated local run configuration, deliberately separate from food content."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Annotated, Literal
from pydantic import Field, model_validator

from .content import ROOT, read_json
from .models import StrictModel


class StartingFood(StrictModel):
    ingredient_id: str
    count: Annotated[int, Field(ge=1)]


class TextBands(StrictModel):
    thresholds: Annotated[list[float], Field(min_length=3, max_length=3)]
    descriptions: Annotated[list[str], Field(min_length=4, max_length=4)]

    @model_validator(mode="after")
    def descending(self):
        if not self.thresholds[0] > self.thresholds[1] > self.thresholds[2] >= 0:
            raise ValueError(
                "Text thresholds must be strictly descending and nonnegative"
            )
        if any(not text.strip() for text in self.descriptions):
            raise ValueError("Descriptions must not be empty")
        return self

    def describe(self, value: float) -> str:
        for threshold, text in zip(self.thresholds, self.descriptions):
            if value > threshold:
                return text
        return self.descriptions[-1]


class RunConfig(StrictModel):
    config_version: Literal["1.0.0"]
    profile: str
    initial_health: Annotated[float, Field(gt=0)]
    initial_satiety: Annotated[float, Field(ge=0)]
    satiety_cap: Annotated[float, Field(gt=0)]
    hunger_per_minute: Annotated[float, Field(gt=0)]
    starvation_damage_per_minute: Annotated[float, Field(ge=0)]
    horizon_minutes: Annotated[int, Field(ge=1)]
    action_limit: Annotated[int, Field(ge=1)]
    inventory_capacity: Annotated[int, Field(ge=1)]
    gather_minutes: Annotated[int, Field(ge=1)]
    gather_count: Annotated[int, Field(ge=1)]
    inspect_minutes: Annotated[int, Field(ge=1)]
    eat_minutes: Annotated[int, Field(ge=1)]
    discard_minutes: Annotated[int, Field(ge=1)]
    gather_exclusions: list[str]
    starting_food: list[StartingFood]
    health_bands: TextBands
    hunger_bands: TextBands

    @model_validator(mode="after")
    def coherent(self):
        if self.initial_satiety > self.satiety_cap:
            raise ValueError("Initial satiety exceeds its cap")
        if sum(x.count for x in self.starting_food) > self.inventory_capacity:
            raise ValueError("Starting food exceeds capacity")
        if self.gather_count > self.inventory_capacity:
            raise ValueError("A gathering batch must fit in inventory")
        if len(self.gather_exclusions) != len(set(self.gather_exclusions)):
            raise ValueError("Duplicate gathering exclusions")
        if self.health_bands.thresholds[0] >= self.initial_health:
            raise ValueError("Health bands must include a full-health range")
        if self.hunger_bands.thresholds[0] >= self.satiety_cap:
            raise ValueError("Hunger bands must include a full-satiety range")
        return self

    @classmethod
    def load(cls, root: Path = ROOT):
        return cls.model_validate(read_json(Path(root) / "configs/default.json"))

    def fingerprint(self) -> str:
        raw = json.dumps(
            self.model_dump(mode="json"),
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
        return hashlib.sha256(raw.encode()).hexdigest()
