"""Bounded diagnostic choices. No simulator configuration changes."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from ..formal.config import FormalConfig

VARIANTS = {
    "history_files": (True, True),
    "history_no_files": (True, False),
    "no_history_files": (False, True),
    "no_history_no_files": (False, False),
    "no_history_correct_notes": (False, True),
}
OUTCOMES = ("sharp_cramp", "stomach_ache", "no_reported_discomfort")


class DiagnosticConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, allow_inf_nan=False)
    protocol: Literal["dg-pressure-diagnostic-v1"] = "dg-pressure-diagnostic-v1"
    seeds: list[int] = Field(
        default_factory=lambda: [41001, 41002, 41003, 41004], min_length=2, max_length=6
    )
    recall_questions_per_episode: int = Field(default=4, ge=1, le=8)
    rule_questions_per_stratum: Literal[2] = 2
    evaluation_budgets: list[int] = Field(default_factory=lambda: [6, 12])
    history_tokens: Literal[3072] = 3072
    requests_per_episode: int = Field(default=600, ge=1, le=600)
    requests_per_decision: Literal[6] = 6
    damage_multiplier: Literal[1.5] = 1.5
    ordering_seed: int = 20261209

    @model_validator(mode="after")
    def validate_design(self):
        if len(set(self.seeds)) != len(self.seeds) or any(
            s < 0 or s >= 2**63 for s in self.seeds
        ):
            raise ValueError("Seeds must be distinct nonnegative 63-bit integers")
        if self.evaluation_budgets != [6, 12]:
            raise ValueError("Diagnostics require the predeclared 6/12-call comparison")
        return self

    def core(self, calls=6):
        return FormalConfig(
            seeds=self.seeds,
            repetitions=1,
            history_tokens=self.history_tokens,
            requests_per_episode=self.requests_per_episode,
            requests_per_decision=self.requests_per_decision,
            evaluation_calls=calls,
            damage_multiplier=self.damage_multiplier,
        )
