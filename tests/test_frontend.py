"""Integration checks for the bundled, public-only human playtest page."""

from fastapi.testclient import TestClient

from dungeon_gourmet.api import create_app


def test_root_and_only_bundled_web_assets_are_public(tmp_path):
    with TestClient(create_app(data_dir=tmp_path)) as client:
        page = client.get("/")
        assert page.status_code == 200
        assert 'lang="en"' in page.text and "Dungeon Gourmet" in page.text
        assert page.headers["content-type"].startswith("text/html")
        assert "default-src 'self'" in page.headers["content-security-policy"]
        for asset in ["app.js", "state.mjs", "style.css"]:
            response = client.get(f"/play-assets/{asset}")
            assert response.status_code == 200
            assert "no-cache" in response.headers["cache-control"]
        for path in [
            "/play-assets/catalogue.json",
            "/play-assets/content/catalogue.json",
            "/play-assets/../configs/default.json",
            "/configs/default.json",
            "/src/dungeon_gourmet/simulator.py",
        ]:
            assert client.get(path).status_code == 404


def test_play_rules_follow_run_profile_without_private_values(tmp_path):
    with TestClient(create_app(data_dir=tmp_path)) as client:
        response = client.get("/v1/play-rules")
        assert response.status_code == 200
        assert response.json() == {
            "horizon_minutes": 600,
            "action_limit": 300,
            "inventory_capacity": 12,
            "gather_count": 2,
            "gather_minutes": 10,
            "inspect_minutes": 1,
            "eat_minutes": 1,
            "discard_minutes": 1,
            "min_duration": 1,
            "max_duration": 30,
        }
        assert not (tmp_path / "human").exists()


def test_human_flow_uses_existing_structured_actions(tmp_path):
    with TestClient(create_app(data_dir=tmp_path)) as client:
        opened = client.post(
            "/v1/worlds",
            json={
                "world_id": "human",
                "chain_id": "human-chain",
                "episode_id": "human-episode",
                "seed": 42,
            },
        )
        assert opened.status_code == 200
        selected = opened.json()["inventory"][0]["item_id"]
        cooked = client.post(
            "/v1/worlds/human/actions",
            json={
                "request_id": "cook-1",
                "action": {
                    "type": "cook",
                    "item_ids": [selected],
                    "operation": "boil",
                    "duration": 5,
                },
            },
        )
        assert cooked.status_code == 200
        cooked_id = cooked.json()["observation"]["inventory"][0]["item_id"]
        assert cooked_id != selected
        eaten = client.post(
            "/v1/worlds/human/actions",
            json={
                "request_id": "eat-1",
                "action": {"type": "eat", "item_id": cooked_id},
            },
        )
        assert eaten.status_code == 200 and not eaten.json()["observation"]["inventory"]
