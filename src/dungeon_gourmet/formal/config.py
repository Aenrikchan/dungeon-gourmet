"""Frozen experimental choices, never simulator balance changes."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from ..harness.core import canonical

PEER_COMMIT = "25181c5c21859e1b3cfe1316c9070a766d9afea6"
CONDITIONS = ("self_organized", "raw_archive", "no_memory")


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


class FormalConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, allow_inf_nan=False)
    protocol: Literal["dg-pressure-v1"] = "dg-pressure-v1"
    model: Literal["gpt-6-luna"] = "gpt-6-luna"
    reasoning_effort: Literal["low"] = "low"
    seeds: list[int] = Field(
        default_factory=lambda: list(range(1000, 1010)), min_length=2
    )
    repetitions: int = Field(default=3, ge=1, le=100)
    checkpoints: list[int] = Field(default_factory=lambda: [10, 25, 50], min_length=1)
    primary_checkpoint: int = Field(default=50, ge=1)
    history_tokens: int = Field(default=3072, ge=0, le=3072)
    input_tokens: int = Field(default=16384, ge=2048, le=16384)
    max_output_tokens: int = Field(default=2048, ge=64, le=2048)
    requests_per_decision: int = Field(default=6, ge=1, le=6)
    requests_per_episode: int = Field(default=600, ge=1)
    evaluation_calls: int = Field(default=6, ge=1)
    questions_per_stratum: int = Field(default=10, ge=2, le=30)
    bank_seed: int = Field(default=271828, ge=0)
    # Explicitly select the existing dangerous pilot profile, not new rules.
    damage_multiplier: Literal[1.0, 1.5] = 1.5
    interventions: bool = True
    bootstrap_samples: int = Field(default=10000, ge=100)
    analysis_seed: int = 20261208

    @model_validator(mode="after")
    def coherent(self):
        if any(s < 0 or s >= 2**63 for s in self.seeds) or len(set(self.seeds)) != len(
            self.seeds
        ):
            raise ValueError("Seeds must be distinct nonnegative 63-bit integers")
        if self.checkpoints != sorted(set(self.checkpoints)) or self.checkpoints[0] < 1:
            raise ValueError("Checkpoints must be positive, unique and increasing")
        if self.primary_checkpoint not in self.checkpoints:
            raise ValueError("Primary checkpoint must be scheduled")
        if self.questions_per_stratum % 2:
            raise ValueError("Each stratum needs equal low/high-risk counts")
        return self


def source_hashes():
    root = Path(__file__).resolve().parents[3]
    paths = [
        *sorted((root / "src").rglob("*.py")),
        root / "pyproject.toml",
        root / "uv.lock",
    ]
    return {
        str(p.relative_to(root)).replace("\\", "/"): hashlib.sha256(
            p.read_bytes().replace(b"\r\n", b"\n")
        ).hexdigest()
        for p in paths
        if p.exists()
    }
