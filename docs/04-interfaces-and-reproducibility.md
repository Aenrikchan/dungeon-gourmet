# Interfaces and reproducibility

Implemented v0.1.0 interfaces. See [backend usage](12-backend-usage.md) and the generated [OpenAPI document](openapi.json) for the HTTP contract.

## Modules

| Module | Responsibility |
| --- | --- |
| src/dungeon_gourmet/content.py | Canonical content validation, bundle loading/rendering; tools/content.py remains a source-checkout compatibility CLI |
| config.py / models.py | Strict run settings, discriminated actions, private state and separate public response models |
| rules.py | Pure flag transitions, pair effects, effect parameters, and sensory cues |
| simulator.py | World state, seeded randomness, settlement, observations, trusted snapshots/restoration |
| persistence.py | Per-world serialization, process ownership lock, idempotency receipts, durable journal, recovery/export |
| api.py / __main__.py | Local FastAPI routes, server CLI, trusted offline trace export |

The core has no FastAPI or LLM dependency. It uses Pydantic types and the validated content library. No model provider or memory framework is installed.

## Core interface

```python
from dungeon_gourmet.config import RunConfig
from dungeon_gourmet.models import CreateWorld
from dungeon_gourmet.rules import Catalogue
from dungeon_gourmet.simulator import Simulator

catalogue, config = Catalogue(), RunConfig.load()
world = Simulator(catalogue, config,
    CreateWorld(world_id="demo", chain_id="chain-1", episode_id="episode-1", seed=42))
public_observation = world.observe()
public_result, private_event = world.step({"type": "gather"}, request_id="gather-1")
checkpoint = world.snapshot()
restored = Simulator.restore(catalogue, config, checkpoint)
```

The Python core is trusted researcher code: it exposes private state/snapshots. A player receives only public response models through its assigned API tools. Core calls have no request receipt ledger; HTTP WorldService adds persistence and idempotency.

## HTTP routes

- GET /: human browser client, with only bundled assets under /play-assets.
- GET /health: readiness and backend version.
- GET /v1/play-rules: public action budgets, horizon, and capacity only.
- POST /v1/worlds: trusted creation with world_id, chain_id, episode_id, seed.
- GET /v1/worlds/{world_id}: current public observation.
- POST /v1/worlds/{world_id}/actions: request_id plus a strict action.

No route exposes raw researcher content, snapshots, logs, full action history, reset, notes, or configuration overrides. The human UI assembles structured actions and does not interpret language. The API is a local service without tenant authentication; the harness must restrict tools to the assigned world and withhold operator creation. It must not expose repository files or the data directory.

## RNG contract

Derive separate random.Random seeds using SHA-256 of seed:foraging and seed:effects. The gathering pool follows manifest ingredient order, excluding configured IDs. Each draw uses uniform choice with replacement. Non-gathering actions do not consume that stream.

Only successful eating draws effects. Components are sorted by stable source ID; draw nutrition then damage independently. Zero std consumes no RNG. Use zero-clipped draws, not a truncated-normal resampling loop. The complete Python RNG states include the Gaussian cache. Restore requires the exact Python patch version and platform, engine/snapshot versions, and matching content/config fingerprints. Reproducibility across different interpreters is not promised.

## Persistence and retries

The single-process service uses a process-level ownership lock on its data directory and per-world thread locks. Do not start multiple workers against the same directory.

Each successful creation/action appends and fsyncs one complete hash-linked transaction in a private events.jsonl. It includes the validated input, public response, internal effects, and full core snapshot. A secondary snapshot.json is written atomically for researcher convenience; the journal remains authoritative. A secondary snapshot failure does not undo a committed transaction.

Startup loads worlds lazily from their journals. It validates the hash chain, sequence, last snapshot, and successful-request receipts. A final incomplete append is truncated; a corrupt complete record causes an explicit operator-visible failure rather than silent rollback. The hash chain detects corruption; it is not a defense against an operator who can rewrite all local files. Fsync behavior provides local process-crash recovery, not a guarantee against every filesystem/power-loss scenario.

Within one world, the same successful request_id and body replays its original response without applying effects, advancing clocks, or drawing randomness again, even after restart. Reusing the ID with a different body returns 409 request_conflict. Invalid actions are not committed and do not reserve a request ID. After an ambiguous I/O error, retry the identical ID/body; the service reloads committed state before deciding whether to execute.

Repeated identical world creation replays the original opening observation. A different creation body using the same world ID is rejected. Read the current state with GET; replayed responses intentionally remain historical. Input-array order is part of an idempotency body even though cooking effects ignore order.

## Logs and visibility

The journal and snapshots contain hidden values and are researcher-only. Trusted export produces separate public.jsonl and private.jsonl from committed transactions. Public exports contain only original public responses; private exports include state and parameters. There is no HTTP export endpoint. A public response uses explicit allowlisted models and never serializes a private object for the client to hide.

The service restores only world state and receipts. Any resumable harness must separately restore matching current context/workspace on an interrupted episode; the current connectivity runner instead refuses resume; a backend restart is not permission to repeat opening-only inheritance.
