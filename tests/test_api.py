from concurrent.futures import ThreadPoolExecutor
import json

from fastapi.testclient import TestClient
import pytest

from dungeon_gourmet.api import create_app
from dungeon_gourmet.persistence import StorageError

CREATE = {"world_id": "demo", "chain_id": "chain", "episode_id": "episode", "seed": 42}


def keys(value):
    if isinstance(value, dict):
        return set(value).union(*(keys(v) for v in value.values()))
    if isinstance(value, list):
        return set().union(*(keys(v) for v in value))
    return set()


def act(client, request_id="r1", action=None):
    return client.post(
        "/v1/worlds/demo/actions",
        json={"request_id": request_id, "action": action or {"type": "gather"}},
    )


def test_routes_and_public_boundary(tmp_path):
    with TestClient(create_app(data_dir=tmp_path)) as client:
        assert client.get("/health").json()["status"] == "ok"
        assert client.post("/v1/worlds", json=CREATE).status_code == 200
        result = act(client)
        assert (
            result.status_code == 200
            and result.json()["observation"]["elapsed_minutes"] == 10
        )
        forbidden = {
            "health",
            "satiety",
            "flags",
            "base_cleared",
            "source_id",
            "ingredient_id",
            "nutrition",
            "damage",
            "mean",
            "std",
            "seed",
            "foraging_rng",
            "effect_rng",
            "content_fingerprint",
            "config_fingerprint",
            "internal",
        }
        assert not keys(result.json()) & forbidden
        schema = client.get("/openapi.json").json()
        assert "Snapshot" not in schema["components"]["schemas"]
        for path in (
            "/content/catalogue.json",
            "/v1/worlds/demo/snapshot",
            "/v1/worlds/demo/logs",
            "/v1/worlds/demo/notes",
        ):
            assert client.get(path).status_code == 404


def test_same_request_replays_original_result_and_conflicts_are_rejected(tmp_path):
    with TestClient(create_app(data_dir=tmp_path)) as client:
        initial = client.post("/v1/worlds", json=CREATE).json()
        first = act(client).json()
        assert act(client).json() == first
        assert client.get("/v1/worlds/demo").json()["successful_actions"] == 1
        assert client.post("/v1/worlds", json=CREATE).json() == initial
        assert act(client, action={"type": "wait", "duration": 1}).status_code == 409
        assert client.post("/v1/worlds", json={**CREATE, "seed": 43}).status_code == 409
        assert len((tmp_path / "demo/events.jsonl").read_text().splitlines()) == 2


def test_restart_restores_receipts_state_and_next_random_results(tmp_path):
    with TestClient(create_app(data_dir=tmp_path)) as client:
        client.post("/v1/worlds", json=CREATE)
        first = act(client).json()
        before = client.get("/v1/worlds/demo").json()
    with TestClient(create_app(data_dir=tmp_path)) as client:
        assert client.get("/v1/worlds/demo").json() == before
        assert act(client).json() == first
        assert (
            act(client, "r2", {"type": "eat", "item_id": "item-000001"}).status_code
            == 200
        )
        assert client.get("/v1/worlds/demo").json()["successful_actions"] == 2


@pytest.mark.parametrize(
    "body",
    [
        {"request_id": "r1", "action": {"type": "wait", "duration": "1"}},
        {"request_id": "r1", "action": {"type": "wait", "duration": True}},
        {"request_id": "r1", "action": {"type": "gather", "species": "mistcap"}},
        {
            "request_id": "r1",
            "action": {"type": "eat", "item_id": "item-000001", "damage": 0},
        },
        {"request_id": "r1", "action": {"type": "reset"}},
        {"request_id": "r1", "action": {"type": "wait", "duration": 1}, "extra": True},
    ],
)
def test_invalid_requests_do_not_advance_or_leak(body, tmp_path):
    with TestClient(create_app(data_dir=tmp_path)) as client:
        initial = client.post("/v1/worlds", json=CREATE).json()
        response = client.post("/v1/worlds/demo/actions", json=body)
        assert response.status_code == 422
        assert response.json() == {
            "error": {
                "code": "invalid_request",
                "message": "The request does not match the documented schema.",
            }
        }
        assert client.get("/v1/worlds/demo").json() == initial
        assert len((tmp_path / "demo/events.jsonl").read_text().splitlines()) == 1


def test_bad_world_identifiers_and_unknown_world(tmp_path):
    with TestClient(create_app(data_dir=tmp_path)) as client:
        assert (
            client.post(
                "/v1/worlds", json={**CREATE, "world_id": "../escape"}
            ).status_code
            == 422
        )
        assert (
            client.post("/v1/worlds", json={**CREATE, "seed": True}).status_code == 422
        )
        assert client.get("/v1/worlds/unknown").status_code == 404
        assert not (tmp_path.parent / "escape").exists()


def test_concurrent_duplicates_commit_once_and_distinct_actions_serialize(tmp_path):
    with TestClient(create_app(data_dir=tmp_path)) as client:
        client.post("/v1/worlds", json=CREATE)
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _: act(client).json(), range(12)))
        assert all(value == results[0] for value in results)
        with ThreadPoolExecutor(max_workers=8) as pool:
            responses = list(
                pool.map(
                    lambda i: act(client, f"wait-{i}", {"type": "wait", "duration": 1}),
                    range(8),
                )
            )
        assert all(response.status_code == 200 for response in responses)
        observation = client.get("/v1/worlds/demo").json()
        assert (
            observation["elapsed_minutes"] == 18
            and observation["successful_actions"] == 9
        )


def test_worlds_are_independent(tmp_path):
    with TestClient(create_app(data_dir=tmp_path)) as client:
        client.post("/v1/worlds", json=CREATE)
        other = client.post(
            "/v1/worlds", json={**CREATE, "world_id": "other", "episode_id": "other"}
        ).json()
        act(client)
        assert client.get("/v1/worlds/other").json() == other


def test_only_one_process_can_own_data_directory(tmp_path):
    with TestClient(create_app(data_dir=tmp_path)):
        with pytest.raises(StorageError):
            with TestClient(create_app(data_dir=tmp_path)):
                pass


def test_incomplete_final_journal_append_is_recovered(tmp_path):
    with TestClient(create_app(data_dir=tmp_path)) as client:
        client.post("/v1/worlds", json=CREATE)
        before = act(client).json()
    with (tmp_path / "demo/events.jsonl").open("ab") as stream:
        stream.write(b'{"incomplete":')
    with TestClient(create_app(data_dir=tmp_path)) as client:
        assert act(client).json() == before
        assert act(client, "next", {"type": "wait", "duration": 1}).status_code == 200
    assert len((tmp_path / "demo/events.jsonl").read_text().splitlines()) == 3


def test_complete_corrupt_journal_is_not_silently_ignored(tmp_path):
    with TestClient(create_app(data_dir=tmp_path)) as client:
        client.post("/v1/worlds", json=CREATE)
    with (tmp_path / "demo/events.jsonl").open("ab") as stream:
        stream.write(b"{}\n")
    with TestClient(create_app(data_dir=tmp_path)) as client:
        response = client.get("/v1/worlds/demo")
        assert response.status_code == 503 and str(tmp_path) not in response.text


def test_secondary_snapshot_failure_does_not_repeat_a_committed_action(
    tmp_path, monkeypatch
):
    with TestClient(create_app(data_dir=tmp_path)) as client:
        client.post("/v1/worlds", json=CREATE)

        def unavailable(*args):
            raise OSError("disk unavailable")

        monkeypatch.setattr(client.app.state.service, "_write_snapshot", unavailable)
        first = act(client)
        assert first.status_code == 200 and act(client).json() == first.json()
    with TestClient(create_app(data_dir=tmp_path)) as client:
        assert act(client).json() == first.json()


def test_trace_exports_keep_private_state_out_of_public_file(tmp_path):
    with TestClient(create_app(data_dir=tmp_path / "runs")) as client:
        client.post("/v1/worlds", json=CREATE)
        act(client)
        client.app.state.service.export_traces("demo", tmp_path / "exports")
    public = [
        json.loads(x)
        for x in (tmp_path / "exports/public.jsonl").read_text().splitlines()
    ]
    private = [
        json.loads(x)
        for x in (tmp_path / "exports/private.jsonl").read_text().splitlines()
    ]
    assert not keys(public) & {"health", "satiety", "snapshot", "mean", "std", "seed"}
    assert "health" in keys(private) and "foraging_rng" in keys(private)


def test_ambiguous_fsync_failure_recovers_committed_receipt(tmp_path, monkeypatch):
    import dungeon_gourmet.persistence as persistence

    with TestClient(create_app(data_dir=tmp_path)) as client:
        client.post("/v1/worlds", json=CREATE)
        original = persistence.os.fsync
        calls = 0

        def flushed_then_error(fd):
            nonlocal calls
            original(fd)
            calls += 1
            if calls == 1:
                raise OSError("ambiguous flush failure")

        monkeypatch.setattr(persistence.os, "fsync", flushed_then_error)
        assert act(client).status_code == 503
        retry = act(client)
        assert (
            retry.status_code == 200
            and retry.json()["observation"]["elapsed_minutes"] == 10
        )
        assert len((tmp_path / "demo/events.jsonl").read_text().splitlines()) == 2


def test_failed_commit_does_not_publish_candidate_state(tmp_path, monkeypatch):
    with TestClient(create_app(data_dir=tmp_path)) as client:
        before = client.post("/v1/worlds", json=CREATE).json()
        service = client.app.state.service
        original = service._commit

        def unavailable(*args):
            raise StorageError("unavailable")

        monkeypatch.setattr(service, "_commit", unavailable)
        assert act(client).status_code == 503
        assert client.get("/v1/worlds/demo").json() == before
        monkeypatch.setattr(service, "_commit", original)
        assert act(client).json()["observation"]["successful_actions"] == 1


def test_unknown_item_request_does_not_create_a_receipt(tmp_path):
    with TestClient(create_app(data_dir=tmp_path)) as client:
        before = client.post("/v1/worlds", json=CREATE).json()
        result = act(client, action={"type": "eat", "item_id": "missing"})
        assert result.status_code == 404
        assert client.get("/v1/worlds/demo").json() == before
        assert len((tmp_path / "demo/events.jsonl").read_text().splitlines()) == 1


def test_generated_openapi_is_current():
    from dungeon_gourmet.content import ROOT, read_json

    assert create_app().openapi() == read_json(ROOT / "docs/openapi.json")
