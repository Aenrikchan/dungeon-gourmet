"""Decision isolation and checkpoint branches adapted from the peer runner.

Peer design: Ryth0312/Dungeon_Gourmet_Public, commit 25181c5c,
agent/context.py, agent/runner.py and evaluation/runner.py. This adapter uses
the owner's unchanged simulator and existing tool/file/transport contracts.
"""

from __future__ import annotations

from copy import deepcopy
import json
import math

from jsonschema import ValidationError as SchemaError
from pydantic import ValidationError

from ..harness.core import (
    BASE_TOOLS,
    FILE_TOOLS,
    INSTRUCTIONS,
    canonical,
    function,
    message,
    select_history,
    validate_arguments,
)
from ..models import CreateWorld
from ..simulator import GameError, Simulator
from .config import digest
from .memory import CAPABILITIES, Memory
from .questions import public_recipe_hash

PREDICTION_TOOL = function(
    "submit_prediction",
    "Submit the probability of strictly positive food damage, excluding starvation. Ends this question.",
    {"harm_probability": {"type": "number", "minimum": 0, "maximum": 1}},
)
EVALUATION_INSTRUCTIONS = INSTRUCTIONS.split(
    "You have a private read/write file store"
)[0] + (
    "This is an isolated question. No game actions or file edits are possible. "
    "No answer feedback is provided. Use available tools, then submit_prediction."
)
# Same file definitions in every arm; permissions are enforced by Memory.
TOOLS_PLAY = BASE_TOOLS + FILE_TOOLS
TOOLS_EVAL = FILE_TOOLS[:3] + [PREDICTION_TOOL]


def initial_state(catalogue, game_config, seed, condition, seed_index, repetition):
    # Opaque, matched identities: they do not encode the condition or seed.
    identity = digest([seed_index, repetition])[:16]
    sim = Simulator(
        catalogue,
        game_config,
        CreateWorld(
            world_id="w" + identity,
            chain_id="c" + identity,
            episode_id="episode",
            seed=seed,
        ),
    )
    return {
        "kind": "play",
        "condition": condition,
        "seed": seed,
        "repetition": repetition,
        "simulator": sim.snapshot().model_dump(mode="json"),
        "history": [],
        "files": {},
        "requests": 0,
        "writes": 0,
        "decision": 0,
        "status": "running",
        "base": None,
        "turn": [],
        "pending": [],
        "decision_calls": 0,
        "public_recipes": {
            item.item_id: {
                "components": [
                    {"name": c.name, "operations": []} for c in item.components
                ],
                "joint_operations": [],
            }
            for item in sim.observe().inventory
        },
        "consumption_trials": [],
    }


def evaluation_state(parent, question, cfg, variant="untouched", cold=False):
    history = (
        []
        if cold
        else select_history(parent["history"], cfg_tokenizer(cfg), cfg.history_tokens)
    )
    return {
        "kind": "evaluation",
        "condition": "no_experience" if cold else parent["condition"],
        "seed": parent["seed"],
        "repetition": parent["repetition"],
        "history": history,
        "files": {}
        if cold or variant == "workspace_removed"
        else deepcopy(parent["files"]),
        "requests": 0,
        "decision": 0,
        "status": "running",
        "base": None,
        "turn": [],
        "pending": [],
        "decision_calls": 0,
        "question_id": question["id"],
        "question_text": question["text"],
        "variant": variant,
        "prediction": None,
    }


def cfg_tokenizer(cfg):
    # Tokenizer encoding is cached by tiktoken; never consults run history.
    from ..harness.core import Tokenizer

    return Tokenizer()


class Session:
    def __init__(
        self, store, session_id, state, cfg, catalogue, game_config, tokenizer, provider
    ):
        self.store, self.id, self.state = store, session_id, deepcopy(state)
        self.cfg, self.catalogue, self.game_config = cfg, catalogue, game_config
        self.tokenizer, self.provider = tokenizer, provider

    def stage_tools(self, play):
        return TOOLS_PLAY if play else TOOLS_EVAL

    def is_submission(self, name):
        return name == "submit_prediction"

    def accept_submission(self, args):
        probability = args["harm_probability"]
        if not math.isfinite(probability):
            raise ValueError("Prediction must be finite")
        self.state["prediction"], self.state["status"] = probability, "predicted"
        return "Prediction submitted."

    def record_public_action(self, name, args, response):
        """Annotate exact exposure from public action provenance, never labels."""
        s = self.state
        recipes = s["public_recipes"]
        if name == "eat":
            recipe = recipes.pop(args["item_id"])
            s["consumption_trials"].append(
                {
                    "public_recipe_hash": public_recipe_hash(recipe),
                    "history_index": len(s["history"]) + len(s["pending"]),
                }
            )
        elif name == "discard":
            recipes.pop(args["item_id"])
        elif name == "cook":
            inputs = [recipes.pop(i) for i in args["item_ids"]]
            if len(inputs) == 2:
                recipe = {
                    "components": [c for r in inputs for c in r["components"]],
                    "joint_operations": [],
                }
            else:
                recipe = inputs[0]
            operation = [args["operation"], args["duration"]]
            if len(recipe["components"]) == 1:
                recipe["components"][0]["operations"].append(operation)
            else:
                recipe["joint_operations"].append(operation)
            created = [
                item
                for item in response.observation.inventory
                if item.item_id not in recipes
            ]
            if len(created) != 1:
                raise RuntimeError("Public cooking provenance is inconsistent")
            recipes[created[0].item_id] = recipe
        elif name == "gather":
            for item in response.observation.inventory:
                if item.item_id not in recipes:
                    recipes[item.item_id] = {
                        "components": [
                            {"name": c.name, "operations": []} for c in item.components
                        ],
                        "joint_operations": [],
                    }

    def prepare(self):
        s, cfg = self.state, self.cfg
        play = s["kind"] == "play"
        selected = select_history(s["history"], self.tokenizer, cfg.history_tokens)
        capability = CAPABILITIES[s["condition"]]
        if play:
            sim = Simulator.restore(self.catalogue, self.game_config, s["simulator"])
            current = canonical(sim.observe().model_dump(mode="json"))
            instructions = INSTRUCTIONS.split(
                "You have a private read/write file store"
            )[0]
            current += (
                f"\nRemaining model calls: {cfg.requests_per_episode - s['requests']}."
            )
        else:
            current, instructions = s["question_text"], EVALUATION_INSTRUCTIONS
            capability = capability.replace(
                "read/write", "read-only during this question"
            )
            current += f"\nYou have at most {cfg.evaluation_calls} calls; no submitted answer counts as unanswered."
        s["selected_history"] = selected
        s["base"] = [message("developer", instructions)]
        if selected:
            s["base"].append(
                message("user", "Earlier in this episode:\n" + "\n\n".join(selected))
            )
        s["base"].append(message("user", current + "\n" + capability))
        s["turn"], s["pending"], s["decision_calls"] = [], [], 0

    def tick(self):
        s, cfg = self.state, self.cfg
        if s["status"] != "running":
            return
        play = s["kind"] == "play"
        if play and s["requests"] >= cfg.requests_per_episode:
            s["status"] = "request_limit"
            self.store.put(self.id, s)
            return
        if s["base"] is None:
            self.prepare()
        tools = self.stage_tools(play)
        payload = dict(
            model=cfg.model,
            reasoning={"effort": cfg.reasoning_effort},
            max_output_tokens=cfg.max_output_tokens,
            parallel_tool_calls=False,
            tool_choice="required",
            store=False,
            prompt_cache_options={"mode": "explicit"},
            include=["reasoning.encrypted_content"],
            input=s["base"] + s["turn"],
            tools=tools,
        )
        result = self.store.generate(
            self.id, s["requests"], payload, self.provider, cfg.input_tokens
        )
        s["requests"] += 1
        s["decision_calls"] += 1
        events, records = [], {}
        if result.get("status") == "failed":
            raise RuntimeError(
                "Provider failed; cached response retained for inspection"
            )
        if result.get("status") == "completed":
            output = [
                i
                for i in result.get("output", [])
                if i.get("type") in {"reasoning", "message", "function_call"}
            ]
            s["turn"].extend(output)
            visible = "\n".join(
                p.get("text", "")
                for i in output
                if i.get("type") == "message"
                for p in i.get("content", [])
                if p.get("type") == "output_text"
            )
            calls = [i for i in output if i.get("type") == "function_call"]
            memory = Memory(
                self.tokenizer, s["condition"], s["files"], readonly=not play
            )
            ended = False
            for index, call in enumerate(calls):
                name, args, success = call.get("name", ""), None, False
                try:
                    if index or call.get("status") != "completed":
                        raise ValueError(
                            "Only the first completed tool call is executable"
                        )
                    args = json.loads(call["arguments"])
                    validate_arguments(name, args, tools)
                    if self.is_submission(name):
                        answer, ended = self.accept_submission(args), True
                    elif name.startswith("files_"):
                        answer = memory.execute(name, args)
                        if name == "files_write":
                            s["writes"] += 1
                    else:
                        sim = Simulator.restore(
                            self.catalogue, self.game_config, s["simulator"]
                        )
                        # Same core as HTTP, no researcher wrapper/rules exposed to player.
                        response, private = sim.step(
                            {"type": name, **args}, f"d{s['decision']}"
                        )
                        self.record_public_action(name, args, response)
                        answer = response.model_dump(mode="json")
                        s["simulator"] = sim.snapshot().model_dump(mode="json")
                        memory.archive(
                            sim.state.successful_actions, {"type": name, **args}, answer
                        )
                        success, ended = True, True
                        events.append(
                            {"private": private, "action": {"type": name, **args}}
                        )
                        if sim.state.status != "active":
                            s["status"] = sim.state.status
                except (
                    ValueError,
                    KeyError,
                    TypeError,
                    ValidationError,
                    SchemaError,
                    GameError,
                ) as exc:
                    answer = {"error": str(exc)[:300]}
                text = answer if isinstance(answer, str) else canonical(answer)
                s["pending"].append(
                    f"[decision {s['decision']}]\nYou wrote: {visible}\n> {name}({call.get('arguments', '')})\n{text}"
                )
                s["turn"].append(
                    {
                        "type": "function_call_output",
                        "call_id": call["call_id"],
                        "output": text,
                    }
                )
                events.append(
                    {
                        "name": name,
                        "arguments": args,
                        "result": answer,
                        "success": success,
                    }
                )
            s["files"] = memory.files
            if ended:
                s["history"].extend(s["pending"])
                s["decision"] += 1
                # All reasoning/message/provider items expire at the action boundary.
                s["base"], s["turn"], s["pending"] = None, [], []
                s["decision_calls"] = 0
                if play:
                    step = s["simulator"]["state"]["successful_actions"]
                    if step in cfg.checkpoints:
                        records[f"checkpoint:{self.id}:{step}"] = deepcopy(s)
        limit = cfg.requests_per_decision if play else cfg.evaluation_calls
        if s["status"] == "running" and s["decision_calls"] >= limit:
            s["status"] = "decision_budget_exhausted" if play else "unanswered"
        records[self.id] = s
        self.store.commit(
            records,
            {"session": self.id, "ordinal": s["requests"] - 1, "events": events},
        )

    def run(self):
        while self.state["status"] == "running":
            self.tick()
        return self.state
