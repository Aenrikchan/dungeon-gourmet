"""SQLite commits, exclusive ownership and cached-response recovery."""

from __future__ import annotations

import json
from pathlib import Path
import re
import sqlite3
import time

from ..harness.core import canonical
from ..harness.provider import Ledger
from ..persistence import ProcessLock
from .config import digest


class AmbiguousRequest(RuntimeError):
    """A dispatched request without a durable response must never be reissued."""


class Store:
    def __init__(self, directory: Path):
        directory.mkdir(parents=True, exist_ok=True)
        self.lock = ProcessLock(directory)
        self.db = sqlite3.connect(directory / "study.sqlite")
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS records (key TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS requests (
                session TEXT, ordinal INTEGER, payload TEXT NOT NULL, hash TEXT NOT NULL,
                status TEXT NOT NULL, response TEXT, PRIMARY KEY(session, ordinal));
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY, stream TEXT NOT NULL, value TEXT NOT NULL);
        """)

    def close(self):
        self.db.close()
        self.lock.close()

    def get(self, key, default=None):
        row = self.db.execute(
            "SELECT value FROM records WHERE key=?", (key,)
        ).fetchone()
        return json.loads(row[0]) if row else default

    def put(self, key, value):
        self.commit({key: value})

    def commit(self, records, event=None):
        with self.db:
            self.db.executemany(
                "INSERT OR REPLACE INTO records VALUES (?, ?)",
                [(k, canonical(v)) for k, v in records.items()],
            )
            if event is not None:
                self.db.execute(
                    "INSERT INTO events(stream,value) VALUES (?,?)",
                    ("tool", canonical(event)),
                )

    def items(self, prefix):
        return [
            (k, json.loads(v))
            for k, v in self.db.execute(
                "SELECT key,value FROM records WHERE key LIKE ? ORDER BY key",
                (prefix + "%",),
            )
        ]

    def log(self, stream, **row):
        with self.db:
            self.db.execute(
                "INSERT INTO events(stream,value) VALUES (?,?)",
                (stream, canonical({"timestamp": time.time(), **row})),
            )

    def generate(self, session, ordinal, payload, provider, input_cap):
        row = self.db.execute(
            "SELECT payload,hash,status,response FROM requests WHERE session=? AND ordinal=?",
            (session, ordinal),
        ).fetchone()
        if row:
            if row[1] != digest(payload):
                raise ValueError("Recovery payload differs from the recorded request")
            if row[3]:
                result = json.loads(row[3])
                # Reception precedes transport validation. Apply the same
                # served-model guard on recovery, too.
                from ..harness.provider import Luna

                if isinstance(provider, Luna):
                    actual = result.get("model", "")
                    if actual != payload["model"] and not re.fullmatch(
                        re.escape(payload["model"]) + r"-\d{4}-\d{2}-\d{2}", actual
                    ):
                        raise ValueError("Cached served model differs from protocol")
                return result
            if row[2] == "dispatched":
                raise AmbiguousRequest(
                    "Dispatched request has no saved response; manual reconciliation required"
                )
        else:
            with self.db:
                self.db.execute(
                    "INSERT INTO requests VALUES (?,?,?,?,?,NULL)",
                    (session, ordinal, canonical(payload), digest(payload), "prepared"),
                )

        def log(**event):
            self.log(session, **event)
            # The transport logs a response before returning. Persist it here,
            # so a crash between reception and local execution does not resend.
            with self.db:
                if event["kind"] == "request":
                    self.db.execute(
                        "UPDATE requests SET status='dispatched' WHERE session=? AND ordinal=?",
                        (session, ordinal),
                    )
                elif event["kind"] == "response":
                    self.db.execute(
                        "UPDATE requests SET status='responded',response=? WHERE session=? AND ordinal=?",
                        (canonical(event["response"]), session, ordinal),
                    )

        provider.log = log
        result = provider.generate(payload, input_cap)
        # Scripted/mock adapters need not implement transport logging.
        log(kind="response_saved", response_hash=digest(result))
        with self.db:
            self.db.execute(
                "UPDATE requests SET status='responded',response=? WHERE session=? AND ordinal=?",
                (canonical(result), session, ordinal),
            )
        return result


def durable_ledger(store, cap):
    ledger = Ledger(cap, lambda **row: store.log("ledger", **row))
    reservations, settlements = {}, {}
    for (raw,) in store.db.execute(
        "SELECT value FROM events WHERE stream='ledger' ORDER BY id"
    ):
        row = json.loads(raw)
        if row["kind"] == "reservation":
            reservations[row["attempt"]] = row["nano_usd"]
        elif row["kind"] == "settlement":
            settlements[row["attempt"]] = row["nano_usd"]
    ledger.requests = max(reservations, default=0)
    ledger.spent = sum(settlements.values())
    ledger.reserved = sum(v for k, v in reservations.items() if k not in settlements)
    return ledger
