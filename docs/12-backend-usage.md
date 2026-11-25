# Backend usage and API examples

Backend package v0.1.1 (simulation engine 0.1.0) runs locally without a model API or external database. All player-facing content is English. This guide is for teammates and coding agents; experimental players receive only the assigned action/observation tools and approved public instructions.

## Install and start

From a source checkout:

```sh
uv sync --extra test
uv run dungeon-gourmet serve --port 8000 --data-dir runs
```

The server listens on 127.0.0.1, with one worker and an exclusive data-directory ownership lock. The pinned interpreter is recorded in .python-version. For a Python 3.11 virtual environment without uv, use `python -m pip install -e '.[test]'` and `python -m dungeon_gourmet serve --port 8000 --data-dir runs`. Installed wheels include content, schemas, and run configuration.

The default state directory is runs/ relative to the startup working directory. It is ignored by Git and contains hidden researcher data. Do not mount it inside a player workspace. The CLI --data-dir is preferred; when launching uvicorn directly, DG_DATA_DIR is also recognized. Running multiple workers against one directory is unsupported and blocked by the ownership lock.

The button-based human UI is available at http://127.0.0.1:8000/ (see the [playtest guide](13-human-playtest.md)). It requires no LLM parsing. Interactive API documentation is available at http://127.0.0.1:8000/docs; a static generated [OpenAPI file](openapi.json) is committed for clients. No server is automatically left running after tests.

## Create an episode

```http
POST /v1/worlds
Content-Type: application/json

{"world_id":"demo","chain_id":"chain-1","episode_id":"episode-1","seed":42}
```

All fields are required. IDs contain 1–64 letters/digits/underscores/hyphens and start with a letter/digit. Seeds are integers from 0 through 2^63-1; strings and booleans are rejected. Use a new world ID for a new episode. This operator endpoint cannot override hidden rules or run settings. The backend records chain/episode labels but does not yet orchestrate chains or inherited documents.

Creation returns the opening public observation, with one Trail Wafer. Repeating the same body returns that original observation. A changed body with the same world ID returns 409 world_conflict. GET /v1/worlds/demo returns the current observation.

## Act

```json
{"request_id":"gather-1","action":{"type":"gather"}}
```

Send this to POST /v1/worlds/demo/actions. The result contains request_id, action_duration, English events, and the updated observation. GET /v1/play-rules returns the public time/capacity/action budgets used by the human UI without hidden health or ingredient parameters. Reuse the exact body and request ID if transport fails; a successful request is committed at most once.

Other action bodies:

```json
{"request_id":"inspect-1","action":{"type":"inspect","item_id":"item-000002"}}
```

```json
{"request_id":"cook-1","action":{"type":"cook","item_ids":["item-000002","item-000003"],"operation":"boil","duration":5}}
```

```json
{"request_id":"eat-1","action":{"type":"eat","item_id":"item-000004"}}
```

```json
{"request_id":"discard-1","action":{"type":"discard","item_id":"item-000003"}}
```

```json
{"request_id":"wait-1","action":{"type":"wait","duration":10}}
```

These are independent shape examples, not one guaranteed sequential play script. Always use item IDs from the current observation. Cooking consumes inputs and creates a new item ID, including single-input reprocessing. Two-source dishes cannot receive more food, even of the same species.

## Response visibility

Public observations report exact game time, status, action count, inventory names and sensory text, and processing histories. Health/hunger and symptoms are words only. Seeds, private source IDs/flags, distribution parameters, exact health/satiety, damage, and fingerprints are absent. Current observations do not replay old action outcomes.

inspect is a world action costing one minute. A GET observation is a side-effect-free read and never resamples effects or reveals additional inspection information. Thinking, HTTP time, and repeated responses do not advance game time.

## Errors

All error bodies use `{ "error": { "code": "...", "message": "..." } }`.

| HTTP status | Typical code | Meaning |
| --- | --- | --- |
| 422 | invalid_request | Schema/type/unknown-field error; includes strings/booleans passed as durations |
| 404 | unknown_world / unknown_item | Referenced identity is unavailable |
| 409 | inventory_full / portion_limit / insufficient_time / terminal | Valid request shape, illegal world action |
| 409 | request_conflict / world_conflict | Identity reused with different content |
| 503 | storage_unavailable | Persistence or compatibility problem; operator review may be needed |

Invalid actions do not consume time, successful-action count, IDs, or RNG and are not persisted as successful receipts. No hidden validator input or filesystem paths appear in error responses. A future harness should still count attempted calls toward its own budget.

## Restart and recovery

Stop and restart the same command with the same data directory, interpreter, content, and run profile. Worlds load lazily on first access. RNG states and receipts survive restart, so a retried successful action returns its original response. State compatibility is checked against exact Python patch version and platform, engine/snapshot versions, and content/config fingerprints.

Each world's private events.jsonl is authoritative; snapshot.json is a secondary checkpoint. A final incomplete append is repaired on loading. A corrupt complete transaction or incompatible snapshot yields a storage error rather than silent reset. Back up the entire world directory before changing configuration or runtime. Changing a frozen experiment's content/profile requires new worlds/chains, not rewriting old state.

## Trusted trace export

Stop the server first, then run:

```sh
uv run dungeon-gourmet export-traces --data-dir runs --world-id demo --output-dir local_data/demo-export
```

public.jsonl contains only original public responses. private.jsonl includes inputs, internal effects, snapshots, and hidden values. Neither is available through HTTP. A public trace is for analysis, not an automatic player retrieval tool. Server/operator access is trusted; this local service has no tenant authentication, so player tool allowlists must restrict access to the assigned world.

## Validation

```sh
uv run python tools/content.py validate
uv run python tools/content.py render --check
uv run pytest -q
uv run python tools/check_repository.py
uv run python tools/smoke_backend.py
uv build
```

The smoke command starts a loopback server with temporary data, exercises real HTTP, stops/restarts it, verifies receipts/recovery, and terminates the process. Unit/API tests include all pair rules, threshold/order boundaries, Gaussian clipping/zero-noise behavior, state recovery, concurrent retries, persistence failures, and hidden-data projection. A researcher-oracle feasibility policy can reach the full default horizon; it uses privileged knowledge and does not demonstrate autonomous learning.
