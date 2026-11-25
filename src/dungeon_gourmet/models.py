"""Strict request types and separate private/public state models."""

from __future__ import annotations

from typing import Annotated, Any, Literal
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, model_validator

Operation = Literal["soak", "boil", "roast"]
Status = Literal["active", "dead", "horizon_reached", "action_limit"]
Identity = Annotated[str, Field(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}$")]
Duration = Annotated[int, Field(ge=1, le=30)]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


class Gather(StrictModel):
    type: Literal["gather"]


class Inspect(StrictModel):
    type: Literal["inspect"]
    item_id: Identity


class Eat(StrictModel):
    type: Literal["eat"]
    item_id: Identity


class Discard(StrictModel):
    type: Literal["discard"]
    item_id: Identity


class Wait(StrictModel):
    type: Literal["wait"]
    duration: Duration


class Cook(StrictModel):
    type: Literal["cook"]
    item_ids: Annotated[list[Identity], Field(min_length=1, max_length=2)]
    operation: Operation
    duration: Duration

    @model_validator(mode="after")
    def distinct_inputs(self):
        if len(set(self.item_ids)) != len(self.item_ids):
            raise ValueError("Input item instances must be distinct")
        return self


Action = Annotated[
    Gather | Inspect | Eat | Discard | Wait | Cook, Field(discriminator="type")
]
ACTION_ADAPTER = TypeAdapter(Action)


class ActionRequest(StrictModel):
    request_id: Identity
    action: Action


class CreateWorld(StrictModel):
    world_id: Identity
    chain_id: Identity
    episode_id: Identity
    seed: Annotated[int, Field(ge=0, le=2**63 - 1)]


class Processing(StrictModel):
    operation: Operation
    duration: Duration


class Component(StrictModel):
    source_id: Identity
    ingredient_id: str
    flags: list[str] = Field(default_factory=list)
    base_cleared: bool = False
    history: list[Processing] = Field(default_factory=list)


class Item(StrictModel):
    item_id: Identity
    components: Annotated[list[Component], Field(min_length=1, max_length=2)]


class WorldState(StrictModel):
    world_id: Identity
    chain_id: Identity
    episode_id: Identity
    seed: int
    health: Annotated[float, Field(ge=0)]
    satiety: Annotated[float, Field(ge=0)]
    elapsed_minutes: Annotated[int, Field(ge=0)] = 0
    successful_actions: Annotated[int, Field(ge=0)] = 0
    status: Status = "active"
    next_item_id: Annotated[int, Field(ge=1)] = 1
    next_source_id: Annotated[int, Field(ge=1)] = 1
    inventory: list[Item] = Field(default_factory=list)


class PublicComponent(StrictModel):
    name: str
    description: str
    processing_history: list[Processing]


class PublicItem(StrictModel):
    item_id: str
    name: str
    components: list[PublicComponent]


class Observation(StrictModel):
    world_id: str
    chain_id: str
    episode_id: str
    status: Status
    elapsed_minutes: int
    remaining_minutes: int
    successful_actions: int
    health_description: str
    hunger_description: str
    inventory: list[PublicItem]


class StepResult(StrictModel):
    request_id: str
    action_duration: int
    events: list[str]
    observation: Observation


class Snapshot(StrictModel):
    snapshot_version: Literal["1.0.0"] = "1.0.0"
    engine_version: Literal["0.1.0"] = "0.1.0"
    python_version: str
    runtime_platform: str
    content_fingerprint: str
    config_fingerprint: str
    state: WorldState
    foraging_rng: list[Any]
    effect_rng: list[Any]


class ErrorBody(StrictModel):
    code: str
    message: str


class ErrorResponse(StrictModel):
    error: ErrorBody


class PlayRules(StrictModel):
    """Public action budgets only; no hidden health or ingredient parameters."""

    horizon_minutes: int
    action_limit: int
    inventory_capacity: int
    gather_count: int
    gather_minutes: int
    inspect_minutes: int
    eat_minutes: int
    discard_minutes: int
    min_duration: Literal[1] = 1
    max_duration: Literal[30] = 30
