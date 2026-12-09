"""Diagnostic evaluation via the existing durable Session executor."""

from copy import deepcopy
import math

from ..formal.config import digest
from ..formal.session import Session, TOOLS_EVAL
from ..harness.core import FILE_TOOLS, function, message, select_history
from ..harness.provider import InputOverflow
from .config import OUTCOMES, VARIANTS

RECALL_TOOL = function(
    "submit_recall",
    "Submit the actual public discomfort event after the specified past meal.",
    {
        "outcome": {"type": "string", "enum": list(OUTCOMES)},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
    },
)
RECALL_INSTRUCTIONS = (
    "This is an isolated question about public events in a completed game episode. "
    "Recall the specific event, not a general food rule. No game actions or file edits are possible. "
    "No answer feedback is provided. Use available read-only tools, then submit_recall."
)


def branch(parent, question, variant, calls, cfg, tokenizer, control_files=None):
    keep_history, keep_files = VARIANTS[variant]
    control = variant == "no_history_correct_notes"
    if control and control_files is None:
        raise ValueError("Positive control requires public-derived notes")
    memory_condition = "self_organized" if control else parent["condition"]
    files = (
        deepcopy(control_files if control else parent["files"]) if keep_files else {}
    )
    return {
        "kind": "evaluation",
        "condition": memory_condition,
        "origin_condition": parent["condition"],
        "seed": parent["seed"],
        "repetition": 0,
        "history": select_history(parent["history"], tokenizer, cfg.history_tokens)
        if keep_history
        else [],
        "files": files,
        "requests": 0,
        "decision": 0,
        "status": "running",
        "base": None,
        "turn": [],
        "pending": [],
        "decision_calls": 0,
        "question_id": question["id"],
        "question_text": question["text"],
        "task": question["task"],
        "variant": variant,
        "call_budget": calls,
        "prediction": None,
    }


class DiagnosticSession(Session):
    def prepare(self):
        if self.state["kind"] == "play":
            return super().prepare()
        s = self.state
        if s["task"] == "rule":
            return super().prepare()
        selected = select_history(s["history"], self.tokenizer, self.cfg.history_tokens)
        s["selected_history"] = selected
        s["base"] = [message("developer", RECALL_INSTRUCTIONS)]
        if selected:
            s["base"].append(
                message("user", "Earlier in this episode:\n" + "\n\n".join(selected))
            )
        capability = (
            "File access: unavailable."
            if s["condition"] == "no_memory"
            else "File access: read-only. A private file store is available for this question."
        )
        current = (
            s["question_text"]
            + f"\n{capability}\nYou have at most {s['call_budget']} calls; no submitted answer counts as unanswered."
        )
        s["base"].append(message("user", current))
        s["turn"], s["pending"], s["decision_calls"] = [], [], 0

    def stage_tools(self, play):
        if play:
            return super().stage_tools(play)
        return (
            FILE_TOOLS[:3] + [RECALL_TOOL]
            if self.state["task"] == "recall"
            else TOOLS_EVAL
        )

    def is_submission(self, name):
        return name == (
            "submit_recall"
            if self.state.get("task") == "recall"
            else "submit_prediction"
        )

    def accept_submission(self, args):
        if self.state.get("task") != "recall":
            return super().accept_submission(args)
        if not math.isfinite(args["confidence"]):
            raise ValueError("Confidence must be finite")
        self.state["prediction"], self.state["status"] = dict(args), "predicted"
        return "Recall submitted."

    def tick(self):
        try:
            return super().tick()
        except InputOverflow:
            if self.state["kind"] == "play":
                raise
            ordinal = self.state["requests"]
            row = self.store.db.execute(
                "SELECT status FROM requests WHERE session=? AND ordinal=?",
                (self.id, ordinal),
            ).fetchone()
            if row is None or row[0] != "prepared":
                raise RuntimeError("Input overflow was not an undispatched request")
            self.state["status"] = "input_limit"
            self.store.db.execute(
                "UPDATE requests SET status='input_limit' WHERE session=? AND ordinal=?",
                (self.id, ordinal),
            )
            self.store.commit({self.id: self.state})
            self.store.log(
                self.id,
                kind="input_limit",
                ordinal=ordinal,
                state_hash=digest(self.state),
            )
