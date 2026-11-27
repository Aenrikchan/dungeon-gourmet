"""Pinned Responses transport with exact payload logs and a conservative spend cap."""

from __future__ import annotations

import hashlib
from pathlib import Path
import re
import threading
import time

from .core import canonical


class SpendLimit(RuntimeError):
    pass


class InputOverflow(RuntimeError):
    pass


class JsonLog:
    def __init__(self, path: Path):
        self.path = path
        self.lock = threading.Lock()

    def __call__(self, **row):
        row["timestamp"] = time.time()
        text = canonical(row)
        if re.search(r"sk-(?:proj-)?[A-Za-z0-9_-]{20,}", text):
            raise ValueError("Credential-like text refused by trace writer.")
        with self.lock, self.path.open("a", encoding="utf-8") as stream:
            stream.write(text + "\n")
            stream.flush()
            import os

            os.fsync(stream.fileno())


class Ledger:
    # Standard USD/token rates verified against the official model page on 2026-11-27.
    # Integer nano-USD per token: $0.10 / 1M, cached $0.01 / 1M, output $0.50 / 1M.
    def __init__(self, cap, log):
        from decimal import Decimal

        self.cap = int(Decimal(str(cap)) * 10**9)
        self.spent = self.reserved = self.requests = 0
        self.lock, self.log = threading.Lock(), log

    def reserve(self, input_cap, output_cap):
        amount = input_cap * 100 + output_cap * 500
        with self.lock:
            if self.spent + self.reserved + amount > self.cap:
                raise SpendLimit("Study spend cap reached before sending a request.")
            self.reserved += amount
            self.requests += 1
            attempt = self.requests
            self.log(kind="reservation", attempt=attempt, nano_usd=amount)
        return attempt, amount

    def settle(self, attempt, reservation, usage=None):
        if (
            usage is None
            or not isinstance(usage.get("input_tokens"), int)
            or not isinstance(usage.get("output_tokens"), int)
        ):
            self.log(
                kind="unknown_charge", attempt=attempt, reserved_nano_usd=reservation
            )
            return  # Retain full reservation; never pretend an unknown charge was free.
        cached = (usage.get("input_tokens_details") or {}).get("cached_tokens", 0)
        writes = (usage.get("input_tokens_details") or {}).get("cache_write_tokens", 0)
        if cached < 0 or writes or cached > usage["input_tokens"]:
            self.log(kind="unpriceable_usage", attempt=attempt)
            raise RuntimeError(
                "Unexpected cache usage; collection stopped with reservation retained."
            )
        cost = (
            (usage["input_tokens"] - cached) * 100
            + cached * 10
            + usage["output_tokens"] * 500
        )
        with self.lock:
            self.reserved -= reservation
            self.spent += cost
            self.log(
                kind="settlement",
                attempt=attempt,
                nano_usd=cost,
                total_nano_usd=self.spent,
            )
        if cost > reservation:
            raise RuntimeError(
                "Provider usage exceeded reservation; collection stopped."
            )

    def summary(self):
        with self.lock:
            return {
                "generation_requests": self.requests,
                "spent_usd": self.spent / 10**9,
                "unknown_or_inflight_usd": self.reserved / 10**9,
                "cap_usd": self.cap / 10**9,
            }


class Luna:
    def __init__(self, key, ledger, log):
        from openai import OpenAI

        self.client = OpenAI(
            api_key=key, base_url="https://api.openai.com/v1", max_retries=0, timeout=90
        )
        self.ledger, self.log = ledger, log

    def generate(self, payload, input_cap):
        counted = self.client.responses.input_tokens.count(
            **{
                k: v
                for k, v in payload.items()
                if k
                in {
                    "model",
                    "reasoning",
                    "parallel_tool_calls",
                    "tool_choice",
                    "input",
                    "tools",
                }
            }
        )
        if (
            not isinstance(counted.input_tokens, int)
            or counted.input_tokens > input_cap
        ):
            raise InputOverflow("Complete request input exceeds the configured cap.")
        attempt, reservation = self.ledger.reserve(
            input_cap, payload["max_output_tokens"]
        )
        self.log(
            kind="request",
            attempt=attempt,
            payload=payload,
            payload_sha256=hashlib.sha256(canonical(payload).encode()).hexdigest(),
            counted_input_tokens=counted.input_tokens,
        )
        started = time.monotonic()
        try:
            result = self.client.responses.create(**payload).model_dump(
                mode="json", exclude_none=True
            )
        except Exception as exc:
            self.ledger.settle(attempt, reservation)
            self.log(
                kind="provider_error", attempt=attempt, error_type=type(exc).__name__
            )
            raise RuntimeError(
                f"Provider request stopped: {type(exc).__name__}"
            ) from None
        self.log(
            kind="response",
            attempt=attempt,
            response=result,
            latency_seconds=time.monotonic() - started,
        )
        self.ledger.settle(attempt, reservation, result.get("usage"))
        actual = result.get("model", "")
        if actual != payload["model"] and not re.fullmatch(
            re.escape(payload["model"]) + r"-\d{4}-\d{2}-\d{2}", actual
        ):
            raise RuntimeError(
                "Served model identity differs from the requested family."
            )
        if result.get("status") == "failed":
            raise RuntimeError("Provider returned a failed response.")
        return result

    def close(self):
        self.client.close()
