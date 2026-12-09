"""Matched file schemas and permissions, following the peer memory conditions."""

from ..harness.core import Workspace, canonical
from .peer_search import search

CAPABILITIES = {
    "self_organized": "File access: read/write. Your private file store starts empty and contains only what you write; files last for this episode.",
    "raw_archive": "File access: read-only. The store contains automatic records of completed game actions and public results, one file per action under steps/.",
    "no_memory": "File access: unavailable in this episode.",
    "no_experience": "File access: unavailable in this question.",
}


class Memory:
    def __init__(self, tokenizer, condition, files=None, readonly=False):
        self.workspace = Workspace(tokenizer)
        self.workspace.files = dict(files or {})
        self.condition, self.readonly = condition, readonly

    @property
    def files(self):
        return self.workspace.files

    def execute(self, name, args):
        if self.condition in {"no_memory", "no_experience"}:
            raise ValueError("File access unavailable.")
        if name in {"files_write", "files_delete"} and (
            self.readonly or self.condition != "self_organized"
        ):
            raise ValueError("File store is read-only.")
        if name == "files_search":
            return self.workspace.tokenizer.clip(
                canonical(
                    [
                        {"path": hit.path, "line": hit.line_no, "text": hit.line_text}
                        for hit in search(self.files, args["query"], limit=10)
                    ]
                )
            )
        # Identical peer lexical retrieval for both file-backed conditions;
        # file quotas, paths and output clipping reuse the pilot workspace.
        return self.workspace.execute(name, args)

    def archive(self, step, action, result):
        if self.condition == "raw_archive":
            self.files[f"steps/step_{step:04d}.txt"] = canonical(
                {
                    "action": action,
                    "result": result,
                }
            )
