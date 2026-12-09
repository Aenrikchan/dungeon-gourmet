"""Exercise a real local server, stop/restart it, and verify persisted idempotency.

Uses temporary data and an ephemeral loopback port. No model calls are made.
"""

import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from urllib.error import URLError
from urllib.request import Request, urlopen


def request(base, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    with urlopen(
        Request(base + path, data=data, headers={"Content-Type": "application/json"}),
        timeout=3,
    ) as response:
        return json.load(response)


def start(directory, port):
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "dungeon_gourmet",
            "serve",
            "--port",
            str(port),
            "--data-dir",
            str(directory),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
    )
    base = f"http://127.0.0.1:{port}"
    for _ in range(100):
        if process.poll() is not None:
            raise RuntimeError("Local backend exited during startup")
        try:
            if request(base, "/health")["status"] == "ok":
                return process, base
        except (URLError, TimeoutError, ConnectionError):
            time.sleep(0.05)
    stop(process)
    raise RuntimeError("Local backend did not become ready")


def stop(process):
    if os.name == "nt":
        # A Windows venv interpreter may be a launcher with a child process.
        # Killing only the launcher leaks the server and its data-directory lock.
        if process.poll() is None:
            subprocess.run(
                ["taskkill", "/PID", str(process.pid), "/T", "/F"],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
        process.wait(timeout=5)
        return
    process.terminate()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=5)


def main():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    with tempfile.TemporaryDirectory() as temporary:
        directory = Path(temporary) / "runs"
        process, base = start(directory, port)
        try:
            for asset in (
                "/",
                "/play-assets/app.js",
                "/play-assets/state.mjs",
                "/play-assets/style.css",
            ):
                with urlopen(base + asset, timeout=3) as response:
                    assert response.status == 200 and response.read()
            assert request(base, "/v1/play-rules")["horizon_minutes"] == 600
            request(
                base,
                "/v1/worlds",
                {
                    "world_id": "smoke",
                    "chain_id": "smoke-chain",
                    "episode_id": "episode-1",
                    "seed": 42,
                },
            )
            action = {"request_id": "gather-1", "action": {"type": "gather"}}
            first = request(base, "/v1/worlds/smoke/actions", action)
            assert first == request(base, "/v1/worlds/smoke/actions", action)
            assert (
                first["observation"]["elapsed_minutes"] == 10
                and len(first["observation"]["inventory"]) == 3
            )
        finally:
            stop(process)
        process, base = start(directory, port)
        try:
            assert request(base, "/v1/worlds/smoke") == first["observation"]
            assert request(base, "/v1/worlds/smoke/actions", action) == first
            assert (
                request(
                    base,
                    "/v1/worlds/smoke/actions",
                    {"request_id": "wait-1", "action": {"type": "wait", "duration": 1}},
                )["observation"]["elapsed_minutes"]
                == 11
            )
        finally:
            stop(process)
    print(
        "Real HTTP smoke passed: create, gather, duplicate replay, restart, restore, and continuation."
    )


if __name__ == "__main__":
    main()
