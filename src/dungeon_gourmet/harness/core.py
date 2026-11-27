"""Public-only tools, explicit history, and optional post-death inheritance."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import PurePosixPath
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from ..models import ACTION_ADAPTER


class PilotConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    protocol: Literal["dg-inheritance-smoke-v1"] = "dg-inheritance-smoke-v1"
    model: Literal["gpt-6-luna"] = "gpt-6-luna"
    reasoning_effort: Literal["low"] = "low"
    max_output_tokens: int = Field(default=2048, ge=64, le=2048)
    history_tokens: int = Field(default=3072, ge=0, le=3072)
    input_tokens: int = Field(default=16384, ge=2048, le=16384)
    requests_per_decision: int = Field(default=6, ge=1, le=6)
    requests_per_episode: int = Field(default=600, ge=1, le=600)
    note_requests: int = Field(default=6, ge=1, le=6)
    episodes: int = Field(default=3, ge=1, le=10)
    seeds: list[int] = Field(default_factory=lambda: [27001, 27002, 27003])
    damage_multiplier: float = Field(default=1.5, ge=1, le=3)
    usd_cap: float = Field(default=2.0, gt=0, le=10)


def canonical(value):
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )


def message(role, text):
    return {"role": role, "content": [{"type": "input_text", "text": text}]}


class Tokenizer:
    def __init__(self):
        import tiktoken

        self.encoding = tiktoken.get_encoding("o200k_base")

    def count(self, text):
        return len(self.encoding.encode(text, disallowed_special=()))

    def clip(self, text, limit=1000):
        tokens = self.encoding.encode(text, disallowed_special=())
        if len(tokens) <= limit:
            return text
        marker = "\n[output truncated]"
        n = limit - self.count(marker)
        return self.encoding.decode(tokens[:n]).rstrip("\ufffd") + marker


def select_history(blocks, tokenizer, budget):
    selected = []
    for block in reversed(blocks):
        candidate = [block] + selected
        if tokenizer.count("\n\n".join(candidate)) > budget:
            break
        selected = candidate
    return selected


class Workspace:
    """Virtual UTF-8 files only. Paths never touch the operating-system filesystem."""

    def __init__(self, tokenizer):
        self.files = {}
        self.tokenizer = tokenizer

    def execute(self, name, args):
        if name == "files_list":
            prefix = args["prefix"] or ""
            return self.tokenizer.clip(
                canonical(sorted(p for p in self.files if p.startswith(prefix)))
            )
        if name == "files_search":
            words = set(re.findall(r"[a-z0-9]+", args["query"].lower()))
            matches = []
            for path, content in sorted(self.files.items()):
                for n, line in enumerate(content.splitlines(), 1):
                    score = len(words & set(re.findall(r"[a-z0-9]+", line.lower())))
                    if score:
                        matches.append((-score, path, n, line))
            return self.tokenizer.clip(
                canonical(
                    [
                        {"path": p, "line": n, "text": line}
                        for _, p, n, line in sorted(matches)[:10]
                    ]
                )
            )
        path = args["path"]
        if (
            not path
            or not re.fullmatch(r"[A-Za-z0-9_. /-]+", path)
            or PurePosixPath(path).is_absolute()
            or ".." in PurePosixPath(path).parts
        ):
            raise ValueError("Use a relative file path without parent traversal.")
        if str(PurePosixPath(path)) != path:
            raise ValueError("Use a canonical relative file path.")
        if name == "files_read":
            if path not in self.files:
                raise ValueError("File not found.")
            return self.tokenizer.clip(self.files[path])
        if name == "files_delete":
            self.files.pop(path, None)
            return "File deleted."
        if name == "files_write":
            content = args["content"]
            size = len(content.encode("utf-8"))
            if size > 131072 or (path not in self.files and len(self.files) >= 64):
                raise ValueError("File quota exceeded.")
            if (
                sum(len(v.encode("utf-8")) for p, v in self.files.items() if p != path)
                + size
                > 1048576
            ):
                raise ValueError("Workspace byte quota exceeded.")
            self.files[path] = content
            return "File written."
        raise ValueError("Unknown file tool.")


def function(name, description, properties):
    return {
        "type": "function",
        "name": name,
        "description": description,
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": properties,
            "required": list(properties),
            "additionalProperties": False,
        },
    }


STRING = {"type": "string"}
NULLABLE_STRING = {"type": ["string", "null"]}
PATH = {"path": STRING}
BASE_TOOLS = [
    function(
        "gather",
        "Gather two random wild portions. Takes 10 minutes; requires two free slots.",
        {},
    ),
    function(
        "inspect", "Inspect one inventory item. Takes one minute.", {"item_id": STRING}
    ),
    function(
        "eat", "Eat one entire inventory item. Takes one minute.", {"item_id": STRING}
    ),
    function(
        "discard",
        "Discard one entire inventory item. Takes one minute.",
        {"item_id": STRING},
    ),
    function(
        "wait",
        "Wait between 1 and 30 minutes.",
        {"duration": {"type": "integer", "minimum": 1, "maximum": 30}},
    ),
    function(
        "cook",
        "Process one or two different item instances into one dish. Water and fuel are unlimited. A two-source dish cannot receive another source.",
        {
            "item_ids": {
                "type": "array",
                "items": STRING,
                "minItems": 1,
                "maxItems": 2,
            },
            "operation": {"type": "string", "enum": ["soak", "boil", "roast"]},
            "duration": {"type": "integer", "minimum": 1, "maximum": 30},
        },
    ),
]
FILE_TOOLS = [
    function(
        "files_list",
        "List your files. Optional prefix filters paths.",
        {"prefix": NULLABLE_STRING},
    ),
    function("files_read", "Read one file, up to 1000 text tokens.", PATH),
    function(
        "files_search",
        "Find up to 10 lines matching query words in your files, ranked by word overlap, path and line.",
        {"query": STRING},
    ),
    function(
        "files_write",
        "Create or replace a UTF-8 file. Relative paths only. Limits: 64 files, 128 KiB per file, 1 MiB total.",
        {"path": STRING, "content": STRING},
    ),
    function("files_delete", "Delete one file.", PATH),
]
NOTE_TOOLS = FILE_TOOLS[:3] + [
    function(
        "submit_note",
        "Submit your optional final note. At most 150 whitespace-separated English words. Empty text declines. This ends the submission stage.",
        {"text": STRING},
    )
]


def validate_arguments(name, args, tools):
    from jsonschema import validate

    definition = next((t for t in tools if t["name"] == name), None)
    if definition is None:
        raise ValueError("Tool unavailable in this stage.")
    validate(args, definition["parameters"])


def validate_note(text):
    # Count whitespace-delimited tokens (hyphenated words count once); never silently truncate.
    if len(text.split()) > 150:
        raise ValueError(
            "Note exceeds 150 whitespace-separated words. Submit a shorter note."
        )
    if any(c.isalpha() and not ("a" <= c.lower() <= "z") for c in text):
        raise ValueError("Notes must use English text and Latin ASCII letters.")
    return text.strip()


class PublicWorld:
    """Only the orchestrator creates worlds; player tools cannot select another world."""

    def __init__(self, client, identity):
        self.client, self.world_id = client, identity["world_id"]
        response = client.post("/v1/worlds", json=identity)
        response.raise_for_status()
        self.observation = response.json()

    def act(self, name, args, request_id):
        action = ACTION_ADAPTER.validate_python({"type": name, **args}).model_dump(
            mode="json"
        )
        response = self.client.post(
            f"/v1/worlds/{self.world_id}/actions",
            json={"request_id": request_id, "action": action},
        )
        if response.status_code >= 500:
            # An ambiguous local commit is retried with the same id/body, never a new action id.
            response = self.client.post(
                f"/v1/worlds/{self.world_id}/actions",
                json={"request_id": request_id, "action": action},
            )
        if response.status_code >= 500:
            response.raise_for_status()
        result = response.json()
        if response.is_success:
            self.observation = result["observation"]
        return result, response.is_success


INSTRUCTIONS = """Survive until the allotted game-time horizon. Discover this world's food and processing effects using the available tools. Health never recovers. Health and hunger are described in words. Food effects may vary between servings. Actions take game time; file operations and thinking do not. Water and fuel are unlimited. Inventory holds 12 items. Gathering takes 10 minutes and returns two random portions. Inspecting, eating and discarding each take one minute. Cooking and waiting take 1-30 minutes. Cooking accepts at most two source portions; a two-source dish can only be processed alone. Actions cannot exceed the remaining game time. You have a private read/write file store, initially empty, lasting only for this episode. No other tools are available."""


@dataclass
class EpisodeResult:
    status: str
    actions: int
    minutes: int
    note: str | None
    requests: int
    writes: int
    note_status: str


class Episode:
    def __init__(
        self, world, provider, tokenizer, cfg, inherited=(), log=lambda **kw: None
    ):
        self.world, self.provider, self.tokenizer, self.cfg, self.log = (
            world,
            provider,
            tokenizer,
            cfg,
            log,
        )
        self.workspace = Workspace(tokenizer)
        self.blocks = []
        self.requests = self.writes = self.decision = 0
        self.opening = (
            "\n\nPrior notes supplied at this opening only:\n"
            + canonical(list(inherited))
            if inherited
            else ""
        )

    def decision_base(self, note_stage=False):
        history = select_history(self.blocks, self.tokenizer, self.cfg.history_tokens)
        current = canonical(self.world.observation)
        if note_stage:
            current += (
                "\nThis episode ended in death. You may leave one optional English note of at most 150 words for a later episode, using only your current context and files. World actions are unavailable. Call submit_note with empty text to decline. You have at most "
                + str(self.cfg.note_requests)
                + " calls in this stage."
            )
        else:
            current += f"\nRemaining model calls in this episode: {self.cfg.requests_per_episode - self.requests}."
        items = [message("developer", INSTRUCTIONS)]
        if history:
            items.append(
                message("user", "Earlier in this episode:\n" + "\n\n".join(history))
            )
        items.append(message("user", current + self.opening))
        self.log(
            kind="decision",
            index=self.decision,
            history=history,
            observation=self.world.observation,
            opening_notes_present=bool(self.opening),
            stage="note" if note_stage else "play",
        )
        return items

    def run_decision(self, note_stage=False):
        tools = NOTE_TOOLS if note_stage else BASE_TOOLS + FILE_TOOLS
        base, turn, pending = self.decision_base(note_stage), [], []
        limit = self.cfg.note_requests if note_stage else self.cfg.requests_per_decision
        for index in range(limit):
            if not note_stage and self.requests >= self.cfg.requests_per_episode:
                return "request_limit", None
            payload = dict(
                model=self.cfg.model,
                reasoning={"effort": self.cfg.reasoning_effort},
                max_output_tokens=self.cfg.max_output_tokens,
                parallel_tool_calls=False,
                tool_choice="required",
                store=False,
                prompt_cache_options={"mode": "explicit"},
                include=["reasoning.encrypted_content"],
                input=base + turn,
                tools=tools,
            )
            result = self.provider.generate(payload, self.cfg.input_tokens)
            self.requests += 1
            if result.get("status") != "completed":
                continue
            output = [
                i
                for i in result.get("output", [])
                if i.get("type") in {"reasoning", "message", "function_call"}
            ]
            calls = [i for i in output if i.get("type") == "function_call"]
            turn.extend(output)
            visible = "\n".join(
                part.get("text", "")
                for i in output
                if i.get("type") == "message"
                for part in i.get("content", [])
                if part.get("type") == "output_text"
            )
            ended = None
            for k, call in enumerate(calls):
                name = call.get("name", "")
                try:
                    if k:
                        raise ValueError(
                            "Only the first tool call is executed per response."
                        )
                    if call.get("status") != "completed":
                        raise ValueError("Incomplete tool call.")
                    args = json.loads(call["arguments"])
                    validate_arguments(name, args, tools)
                    if name == "submit_note":
                        text = validate_note(args["text"])
                        answer = "Note submitted." if text else "Note declined."
                        ended = ("submitted", text or None)
                    elif name.startswith("files_"):
                        answer = self.workspace.execute(name, args)
                        self.writes += name == "files_write"
                    else:
                        answer, success = self.world.act(
                            name, args, f"d{self.decision}-r{index}"
                        )
                        if success:
                            ended = ("action", None)
                except (ValueError, KeyError, TypeError, ValidationError) as exc:
                    answer = {"error": str(exc)[:300]}
                except __import__("jsonschema").ValidationError:
                    answer = {"error": "Arguments do not match the tool schema."}
                text = answer if isinstance(answer, str) else canonical(answer)
                self.log(
                    kind="tool",
                    decision=self.decision,
                    name=name,
                    arguments=call.get("arguments"),
                    result=answer,
                )
                pending.append(
                    f"[decision {self.decision}]\nYou wrote: {visible}\n> {name}({call.get('arguments', '')})\n{text}"
                )
                turn.append(
                    {
                        "type": "function_call_output",
                        "call_id": call["call_id"],
                        "output": text,
                    }
                )
            if ended:
                if self.opening:
                    # The opening is an ordinary expiring history block, not a permanent prefix.
                    self.blocks.append("Opening notes:\n" + self.opening)
                    self.opening = ""
                self.blocks.extend(pending)
                self.decision += 1
                return ended
        return "note_unsubmitted" if note_stage else "decision_budget_exhausted", None

    def run(self):
        stopped = None
        while self.world.observation["status"] == "active":
            status, _ = self.run_decision()
            if status != "action":
                stopped = status
                break
        note = None
        note_status = "not_offered"
        status = stopped or self.world.observation["status"]
        if status == "dead":
            note_status, note = self.run_decision(note_stage=True)
            if note_status == "submitted" and note is None:
                note_status = "declined"
        obs = self.world.observation
        return EpisodeResult(
            status,
            obs["successful_actions"],
            obs["elapsed_minutes"],
            note,
            self.requests,
            self.writes,
            note_status,
        )
