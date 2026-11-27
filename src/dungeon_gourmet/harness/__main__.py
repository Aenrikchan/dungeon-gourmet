"""Run a bounded two-arm connectivity pilot over the real local HTTP API."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
import getpass
import hashlib
import json
import os
from pathlib import Path
import platform
import socket
import subprocess
import threading
import time
import uuid

from .core import Episode, PilotConfig, PublicWorld, Tokenizer, canonical
from .profile import prepare_profile
from .provider import JsonLog, Ledger, Luna


def source_hashes():
    root = Path(__file__).resolve().parents[3]
    paths = [
        *sorted((root / "src").rglob("*.py")),
        root / "uv.lock",
        root / "pyproject.toml",
    ]
    return {
        str(p.relative_to(root)): hashlib.sha256(
            p.read_bytes().replace(b"\r\n", b"\n")
        ).hexdigest()
        for p in paths
        if p.exists()
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--config", type=Path)
    parser.add_argument(
        "--key-stdin",
        action="store_true",
        help="Read a key without echoing it; otherwise use OPENAI_API_KEY",
    )
    args = parser.parse_args()
    cfg = (
        PilotConfig.model_validate_json(args.config.read_text())
        if args.config
        else PilotConfig()
    )
    if len(cfg.seeds) < cfg.episodes:
        parser.error("Provide one seed per episode.")
    if args.output.exists():
        parser.error(
            "Output exists. This smoke runner deliberately refuses resume/overwrite."
        )
    key = (
        getpass.getpass("API key (not stored): ")
        if args.key_stdin
        else os.environ.get("OPENAI_API_KEY", "")
    )
    if not key:
        parser.error("No API key provided.")
    args.output.mkdir(parents=True)
    provenance = prepare_profile(args.output / "profile", cfg.damage_multiplier)
    from ..config import RunConfig

    run_config = RunConfig.load(args.output / "profile")
    manifest = {
        "config": cfg.model_dump(mode="json"),
        "content": provenance,
        "run_config_fingerprint": run_config.fingerprint(),
        "source_hashes": source_hashes(),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "git_commit": subprocess.run(
            ["git", "rev-parse", "HEAD"], capture_output=True, text=True
        ).stdout.strip(),
        "git_dirty": bool(
            subprocess.run(
                ["git", "status", "--porcelain"], capture_output=True, text=True
            ).stdout.strip()
        ),
        "started_at": time.time(),
        "purpose": "Engineering connectivity pilot; not a powered efficacy experiment",
        "pricing": {
            "source": "https://developers.openai.com/api/docs/models/gpt-6-luna",
            "checked": "2026-11-27",
            "input_per_million_usd": 0.10,
            "cached_per_million_usd": 0.01,
            "output_per_million_usd": 0.50,
        },
        "peer_reference": "https://github.com/Ryth0312/Dungeon_Gourmet_Public/tree/25181c5c21859e1b3cfe1316c9070a766d9afea6",
    }
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    ledger = Ledger(cfg.usd_cap, JsonLog(args.output / "ledger.jsonl"))
    tokenizer = Tokenizer()  # Warm tokenizer before any model request.
    from ..api import create_app
    import uvicorn

    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    server = uvicorn.Server(
        uvicorn.Config(
            create_app(args.output / "profile", args.output / "worlds"),
            log_level="error",
        )
    )
    thread = threading.Thread(
        target=server.run, kwargs={"sockets": [sock]}, daemon=True
    )
    thread.start()
    for _ in range(300):
        if server.started:
            break
        if not thread.is_alive():
            raise RuntimeError("Local server failed to start.")
        time.sleep(0.1)
    if not server.started:
        raise RuntimeError("Local server startup timed out.")

    def chain(condition):
        import httpx

        directory = args.output / condition
        directory.mkdir()
        notes, rows = [], []
        chain_id = "chain-" + uuid.uuid4().hex[:12]
        with httpx.Client(
            base_url=f"http://127.0.0.1:{port}", timeout=30, trust_env=False
        ) as client:
            for index in range(cfg.episodes):
                directory_episode = directory / f"episode-{index + 1}"
                directory_episode.mkdir()
                log = JsonLog(directory_episode / "conversation.jsonl")
                provider = Luna(key, ledger, log)
                world_id = "world-" + uuid.uuid4().hex[:12]
                identity = {
                    "world_id": world_id,
                    "chain_id": chain_id,
                    "episode_id": f"episode-{index + 1}",
                    "seed": cfg.seeds[index],
                }
                try:
                    world = PublicWorld(client, identity)
                    inherited = list(notes) if condition == "inherited" else []
                    log(
                        kind="episode_opening",
                        identity=identity,
                        inherited=inherited,
                        workspace={},
                    )
                    result = Episode(
                        world, provider, tokenizer, cfg, inherited, log
                    ).run()
                    row = {
                        **asdict(result),
                        **identity,
                        "condition": condition,
                        "inherited_notes": len(inherited),
                        "episode": index + 1,
                    }
                    if result.note:
                        notes.append({"episode": index + 1, "text": result.note})
                    rows.append(row)
                    log(kind="episode_end", result=row)
                    (directory_episode / "result.json").write_text(
                        json.dumps(row, indent=2) + "\n"
                    )
                    print(
                        canonical(
                            {
                                "condition": condition,
                                "episode": index + 1,
                                "status": result.status,
                                "minutes": result.minutes,
                                "note_words": len((result.note or "").split()),
                                "writes": result.writes,
                                "ledger": ledger.summary(),
                            }
                        ),
                        flush=True,
                    )
                    if result.status not in {"dead", "horizon_reached", "action_limit"}:
                        break
                except Exception as exc:
                    # Provider error messages are not echoed; some SDK errors contain request headers.
                    failure = {
                        "condition": condition,
                        "episode": index + 1,
                        "status": "infrastructure_stopped",
                        "error_type": type(exc).__name__,
                    }
                    log(kind="collection_stopped", **failure)
                    rows.append(failure)
                    print(canonical(failure), flush=True)
                    break
                finally:
                    provider.close()
        return rows

    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            # Independent paired arms; episodes remain sequential within their own chain.
            futures = [pool.submit(chain, c) for c in ("withheld", "inherited")]
            rows = [row for future in futures for row in future.result()]
    finally:
        server.should_exit = True
        thread.join(timeout=30)
        sock.close()
    summary = {"episodes": rows, "ledger": ledger.summary(), "finished_at": time.time()}
    (args.output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(
        canonical(
            {"summary": str(args.output / "summary.json"), "ledger": ledger.summary()}
        ),
        flush=True,
    )
    return (
        0
        if len(rows) == cfg.episodes * 2
        and all(
            r["status"] in {"dead", "horizon_reached", "action_limit"} for r in rows
        )
        else 2
    )


if __name__ == "__main__":
    raise SystemExit(main())
