# Human playtest interface

Package v0.1.1 adds a button-based browser interface to the existing simulator. It uses ordinary structured API requests and does not call an LLM, interpret natural-language actions, or implement the later research harness. The simulation engine and existing world snapshots remain at engine version 0.1.0.

## Start and play

```sh
uv sync --extra test
uv run dungeon-gourmet serve --port 8000 --data-dir runs
```

Open http://127.0.0.1:8000/ in a modern browser. No npm install, JavaScript build, separate server, model key, external font, or third-party image is required. The HTML/CSS/JavaScript assets are served by FastAPI and included in the Python wheel.

1. Click Start expedition. The optional Expedition settings section chooses a seed for the next expedition; the default is 42.
2. Click Gather supplies to bring back two random ingredients.
3. Click a food card to select it. Select at most two source portions for cooking.
4. Choose Soak, Boil, or Roast, set a whole-number duration from 1 to 30, and click Cook selected. The new dish is selected automatically.
5. Select exactly one item to Inspect, Eat, or Discard. A two-portion dish is one item but cannot receive another ingredient.
6. Use Wait at camp to advance time without another effect. Read condition descriptions and recent events; hidden numerical effects are never displayed.

Health never regenerates. Time advances only for successful world actions. The UI disables actions that lack a selection, exceed two source portions, need more inventory space, or exceed remaining time. The backend independently validates every action.

At death, horizon completion, or the action limit, world-action buttons are disabled and an ending message appears. New expedition creates a new saved world; it does not delete or reset the old world. The interface does not offer inherited-note submission or pretend to implement cross-episode learning.

## Refresh and uncertain requests

The browser stores only the current world ID, next seed, and a pending request identity/body in localStorage. It does not store observations, health values, recipe knowledge, or an action archive. Reload uses the current-observation API to resume the same world. If the world is unavailable on this server, start a new expedition.

Before a state-changing request, the UI creates and retains its ID/body. A transport/server error keeps that exact request and blocks further actions until Retry recovers it. The existing backend idempotency ledger prevents repeated successful effects. Pending creation similarly keeps the same world ID, so retrying does not create another world. Browser storage being unavailable does not prevent play, but recovery across a page close is then unavailable.

Recent events are a maximum of 12 message groups in the current page's memory only. They clear on reload/new expedition and are not fetched from researcher logs. This is a human convenience, not experimental persistent memory. Multi-tab play is not coordinated; use one tab per current expedition.

## Files and API boundary

| Path | Purpose |
| --- | --- |
| src/dungeon_gourmet/web/index.html | Semantic English page and controls |
| src/dungeon_gourmet/web/style.css | Responsive, offline styling |
| src/dungeon_gourmet/web/app.js | API calls, current page state, pending-request recovery, and safe DOM rendering |
| src/dungeon_gourmet/web/state.mjs | Pure selection/capability/storage-validation helpers |
| GET / | Human page; excluded from the machine OpenAPI operation list |
| GET /play-assets/... | Only bundled UI assets, never repository/configuration files |
| GET /v1/play-rules | Public action costs, time limits, and capacity; no hidden health or food parameters |

The UI derives capacity/costs from the public rules response, not hard-coded food data. It never imports the researcher catalogue. Public text is inserted through textContent rather than HTML parsing. Assets use same-origin requests, no-cache revalidation, and a restrictive document content policy.

Human Start expedition is an operator action. Do not expose this whole UI, its localStorage, recent events, or world-creation control as the future experimental player harness. That harness must explicitly manage its assigned world, context window, workspace, and inheritance rules.

## Checks

```sh
uv run pytest -q
node --test tests/test_web.mjs
uv run python tools/check_repository.py
uv run python tools/smoke_backend.py
uv build
```

Node 18+ is needed only for the dependency-free helper tests, not for running the simulator or page. Browser QA checks start, gathering, selection, two-portion cooking, eating/textual symptoms, input validation, reload recovery, and narrow-screen overflow. TestClient checks static asset boundaries and public rule projection; helper tests check terminal/capacity restrictions and exact pending-request identity. Forced browser network loss is not part of the manual QA; transport recovery is covered by helper contracts and backend retry/failure tests.
