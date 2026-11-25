"""Single-process durable transactions, restart recovery, and idempotent actions.

The private JSONL journal is authoritative. snapshot.json is a convenience copy.
Public/private trace exports are derived from committed records, not a second log.
"""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path
import tempfile
import threading

from .config import RunConfig
from .models import ActionRequest, CreateWorld, Observation, StepResult
from .rules import Catalogue
from .simulator import GameError, Simulator


class StorageError(RuntimeError):
    pass


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def record_hash(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


class ProcessLock:
    """Fail fast if another process owns this local data directory."""

    def __init__(self, directory: Path):
        directory.mkdir(parents=True, exist_ok=True)
        self.file = (directory / ".server.lock").open("a+b")
        try:
            if os.name == "nt":
                import msvcrt

                if self.file.seek(0, 2) == 0:
                    self.file.write(b"0")
                    self.file.flush()
                self.file.seek(0)
                msvcrt.locking(self.file.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(self.file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            self.file.close()
            raise StorageError(
                "This data directory is already owned by another server."
            ) from exc

    def close(self):
        self.file.close()


@dataclass
class Record:
    simulator: Simulator
    sequence: int
    last_hash: str
    creation: dict
    creation_response: Observation
    receipts: dict = field(default_factory=dict)


class WorldService:
    def __init__(self, catalogue: Catalogue, config: RunConfig, directory: Path):
        self.catalogue, self.config, self.directory = catalogue, config, Path(directory)
        self.process_lock = ProcessLock(self.directory)
        self.records = {}
        self.locks = {}
        self.lock_guard = threading.Lock()

    def close(self):
        self.process_lock.close()

    @contextmanager
    def locked(self, world_id):
        with self.lock_guard:
            lock = self.locks.setdefault(world_id, threading.RLock())
        with lock:
            yield

    def _directory(self, world_id):
        # API identities are strictly validated; trusted Python callers get the same check.
        from .models import Identity
        from pydantic import TypeAdapter

        TypeAdapter(Identity).validate_python(world_id)
        path = (self.directory / world_id).resolve()
        if path.parent != self.directory.resolve():
            raise StorageError("Invalid world storage path")
        return path

    def _journal(self, world_id):
        return self._directory(world_id) / "events.jsonl"

    def _read_entries(self, world_id):
        path = self._journal(world_id)
        if not path.exists():
            return []
        entries = []
        previous = ""
        # A crash can leave only the final append incomplete. Never ignore a corrupt complete record.
        with path.open("r+b") as stream:
            while line := stream.readline():
                start = stream.tell() - len(line)
                if not line.endswith(b"\n"):
                    stream.truncate(start)
                    stream.flush()
                    os.fsync(stream.fileno())
                    break
                try:
                    entry = json.loads(line)
                    stored_hash = entry.pop("hash")
                    if set(entry) != {
                        "sequence",
                        "previous_hash",
                        "kind",
                        "input",
                        "response",
                        "internal",
                        "snapshot",
                    }:
                        raise ValueError("Unknown journal fields")
                    if (
                        entry["sequence"] != len(entries)
                        or entry["previous_hash"] != previous
                        or stored_hash != record_hash(entry)
                    ):
                        raise ValueError("Journal integrity check failed")
                    previous = stored_hash
                    entry["hash"] = stored_hash
                    entries.append(entry)
                except (ValueError, KeyError, TypeError) as exc:
                    raise StorageError(
                        "The world journal is corrupt; operator review is required."
                    ) from exc
        return entries

    def _load(self, world_id):
        if world_id in self.records:
            return self.records[world_id]
        try:
            entries = self._read_entries(world_id)
            if not entries:
                raise GameError("unknown_world", "That world does not exist.", 404)
            if entries[0]["kind"] != "created":
                raise ValueError("Missing world creation record")
            creation = CreateWorld.model_validate(entries[0]["input"])
            initial = Observation.model_validate(entries[0]["response"])
            if creation.world_id != world_id:
                raise ValueError("World identity mismatch")
            sim = Simulator.restore(
                self.catalogue, self.config, entries[-1]["snapshot"]
            )
            if (
                sim.state.world_id != world_id
                or sim.state.chain_id != creation.chain_id
                or sim.state.episode_id != creation.episode_id
                or sim.state.seed != creation.seed
            ):
                raise ValueError("Snapshot identity mismatch")
            if sim.state.successful_actions != len(entries) - 1:
                raise ValueError("Journal action sequence mismatch")
            receipts = {}
            for entry in entries[1:]:
                if entry["kind"] != "action":
                    raise ValueError("Unexpected journal event")
                request = ActionRequest.model_validate(entry["input"])
                response = StepResult.model_validate(entry["response"])
                if (
                    request.request_id in receipts
                    or request.request_id != response.request_id
                ):
                    raise ValueError("Invalid request receipt")
                receipts[request.request_id] = (
                    canonical(request.model_dump(mode="json")),
                    response,
                )
            record = Record(
                sim,
                len(entries) - 1,
                entries[-1]["hash"],
                creation.model_dump(),
                initial,
                receipts,
            )
            self.records[world_id] = record
            return record
        except GameError:
            raise
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise StorageError(
                "Could not restore this world with the current runtime and configuration."
            ) from exc

    def _write_snapshot(self, world_id, snapshot):
        directory = self._directory(world_id)
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=directory, delete=False
            ) as stream:
                temporary = Path(stream.name)
                stream.write(canonical(snapshot) + "\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, directory / "snapshot.json")
        finally:
            if temporary is not None and temporary.exists():
                temporary.unlink()

    def _commit(self, world_id, entry):
        directory = self._directory(world_id)
        entry["hash"] = record_hash(entry)
        try:
            directory.mkdir(parents=True, exist_ok=True)
            with self._journal(world_id).open("ab") as stream:
                stream.write((canonical(entry) + "\n").encode())
                stream.flush()
                os.fsync(stream.fileno())
        except OSError as exc:
            # The append may or may not have reached disk. Retry must recover, not execute blindly.
            self.records.pop(world_id, None)
            raise StorageError(
                "Could not persist this request. Retry with the same request ID."
            ) from exc
        try:
            self._write_snapshot(world_id, entry["snapshot"])
        except OSError:
            # Journal is already committed; its replay remains authoritative.
            pass

    def create(self, request: CreateWorld):
        with self.locked(request.world_id):
            try:
                record = self._load(request.world_id)
            except GameError as exc:
                if exc.code != "unknown_world":
                    raise
            else:
                if record.creation != request.model_dump():
                    raise GameError(
                        "world_conflict",
                        "That world ID is already used by a different episode.",
                    )
                return record.creation_response.model_copy(deep=True)
            sim = Simulator(self.catalogue, self.config, request)
            observation = sim.observe()
            entry = {
                "sequence": 0,
                "previous_hash": "",
                "kind": "created",
                "input": request.model_dump(mode="json"),
                "response": observation.model_dump(mode="json"),
                "internal": {},
                "snapshot": sim.snapshot().model_dump(mode="json"),
            }
            self._commit(request.world_id, entry)
            self.records[request.world_id] = Record(
                sim, 0, entry["hash"], request.model_dump(), observation
            )
            return observation.model_copy(deep=True)

    def observe(self, world_id):
        with self.locked(world_id):
            return self._load(world_id).simulator.observe()

    def act(self, world_id, request: ActionRequest):
        with self.locked(world_id):
            record = self._load(world_id)
            body = canonical(request.model_dump(mode="json"))
            if request.request_id in record.receipts:
                previous_body, response = record.receipts[request.request_id]
                if previous_body != body:
                    raise GameError(
                        "request_conflict",
                        "That request ID was used with a different action.",
                    )
                return response.model_copy(deep=True)
            # Work on a candidate. Failed validation/persistence must not change the live world.
            candidate = Simulator.restore(
                self.catalogue, self.config, record.simulator.snapshot()
            )
            result, internal = candidate.step(request.action, request.request_id)
            entry = {
                "sequence": record.sequence + 1,
                "previous_hash": record.last_hash,
                "kind": "action",
                "input": request.model_dump(mode="json"),
                "response": result.model_dump(mode="json"),
                "internal": internal,
                "snapshot": candidate.snapshot().model_dump(mode="json"),
            }
            self._commit(world_id, entry)
            record.simulator = candidate
            record.sequence = entry["sequence"]
            record.last_hash = entry["hash"]
            record.receipts[request.request_id] = (body, result)
            return result.model_copy(deep=True)

    def export_traces(self, world_id, output_directory):
        """Trusted researcher operation. Never expose this through a player route."""
        with self.locked(world_id):
            self._load(world_id)
            entries = self._read_entries(world_id)
            output = Path(output_directory)
            output.mkdir(parents=True, exist_ok=True)
            with (
                (output / "public.jsonl").open("w", encoding="utf-8") as public,
                (output / "private.jsonl").open("w", encoding="utf-8") as private,
            ):
                for entry in entries:
                    shared = {
                        "world_id": world_id,
                        "sequence": entry["sequence"],
                        "kind": entry["kind"],
                    }
                    public.write(
                        canonical({**shared, "response": entry["response"]}) + "\n"
                    )
                    private.write(
                        canonical(
                            {
                                **shared,
                                "input": entry["input"],
                                "internal": entry["internal"],
                                "snapshot": entry["snapshot"],
                            }
                        )
                        + "\n"
                    )
