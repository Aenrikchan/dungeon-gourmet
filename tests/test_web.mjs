import test from "node:test";
import assert from "node:assert/strict";
import {
  capabilities,
  parseSaved,
  pendingPath,
  selectedItems,
  terminalText,
  toggleSelection,
  validDuration,
} from "../src/dungeon_gourmet/web/state.mjs";

const rules = {
  horizon_minutes: 600,
  inventory_capacity: 12,
  gather_count: 2,
  gather_minutes: 10,
  inspect_minutes: 1,
  eat_minutes: 1,
  discard_minutes: 1,
  min_duration: 1,
  max_duration: 30,
};
const item = (id, count = 1) => ({
  item_id: id,
  name: id,
  components: Array.from({ length: count }, () => ({
    name: "Food",
    description: "A food item.",
    processing_history: [],
  })),
});
const camp = (inventory = [item("one"), item("two"), item("dish", 2)]) => ({
  status: "active",
  remaining_minutes: 600,
  inventory,
});

test("selection toggles and rejects a third source portion", () => {
  const obs = camp();
  assert.deepEqual(toggleSelection(obs, [], "one").selection, ["one"]);
  assert.deepEqual(toggleSelection(obs, ["one"], "one").selection, []);
  assert.deepEqual(toggleSelection(obs, ["one"], "two").selection, [
    "one",
    "two",
  ]);
  assert.ok(toggleSelection(obs, ["one"], "dish").error);
  assert.ok(toggleSelection(obs, ["dish"], "one").error);
  assert.deepEqual(toggleSelection(obs, ["dish"], "dish").selection, []);
});

test("selection removes stale consumed IDs", () => {
  assert.deepEqual(
    selectedItems(camp(), ["gone", "two"]).map((x) => x.item_id),
    ["two"],
  );
  assert.deepEqual(toggleSelection(camp(), ["gone"], "one").selection, ["one"]);
});

test("action capabilities enforce selection, portions, and time", () => {
  const obs = camp();
  const empty = capabilities(obs, [], rules, 5);
  assert.equal(empty.gather, true);
  assert.equal(empty.wait, true);
  assert.equal(empty.cook, false);
  assert.equal(empty.eat, false);
  const pair = capabilities(obs, ["one", "two"], rules, 5);
  assert.equal(pair.cook, true);
  assert.equal(pair.inspect, false);
  assert.equal(pair.eat, false);
  assert.equal(capabilities(obs, ["dish"], rules, 5).cook, true);
  assert.equal(capabilities(obs, ["dish", "one"], rules, 5).cook, false);
  assert.equal(
    capabilities({ ...obs, remaining_minutes: 4 }, ["one"], rules, 5).cook,
    false,
  );
  assert.equal(
    capabilities({ ...obs, remaining_minutes: 1 }, ["one"], rules, 1).eat,
    true,
  );
});

test("capacity and terminal states disable world actions", () => {
  assert.equal(
    capabilities(
      camp(Array.from({ length: 11 }, (_, i) => item(`i${i}`))),
      [],
      rules,
      5,
    ).gather,
    false,
  );
  for (const status of ["dead", "horizon_reached", "action_limit"])
    assert.ok(
      Object.values(
        capabilities({ ...camp(), status }, ["one"], rules, 5),
      ).every((x) => !x),
    );
  assert.ok(
    Object.values(capabilities(camp(), ["one"], rules, 5, true)).every(
      (x) => !x,
    ),
  );
  assert.ok(Object.values(capabilities(null, [], null, 5)).every((x) => !x));
});

test("durations are finite whole values in the advertised range", () => {
  for (const value of [0, 31, 2.5, NaN, Infinity, "5", true])
    assert.equal(validDuration(value, rules), false);
  for (const value of [1, 5, 30])
    assert.equal(validDuration(value, rules), true);
  assert.equal(capabilities(camp(), ["one"], rules, 0).wait, false);
});

test("pending actions preserve the exact request ID and cannot choose arbitrary URLs", () => {
  const pending = {
    kind: "action",
    worldId: "world-1",
    body: { request_id: "request-1", action: { type: "gather" } },
  };
  const saved = parseSaved(
    JSON.stringify({ worldId: "world-1", seed: 42, pending }),
  );
  assert.deepEqual(saved.pending, pending);
  assert.equal(pendingPath(saved.pending), "/v1/worlds/world-1/actions");
  assert.equal(
    parseSaved(
      JSON.stringify({ worldId: "../secrets", seed: 42, pending: null }),
    ),
    null,
  );
  assert.throws(() =>
    pendingPath({ ...pending, worldId: "https://example.com" }),
  );
  assert.throws(() => pendingPath({ ...pending, kind: "fetch" }));
});

test("creation can be retried without generating another expedition", () => {
  const pending = {
    kind: "create",
    worldId: "new-world",
    body: {
      world_id: "new-world",
      chain_id: "chain",
      episode_id: "episode",
      seed: 42,
    },
  };
  const saved = parseSaved(
    JSON.stringify({ worldId: null, seed: 42, pending }),
  );
  assert.equal(pendingPath(saved.pending), "/v1/worlds");
  assert.equal(saved.pending.body.world_id, "new-world");
  assert.throws(() =>
    pendingPath({ ...pending, body: { ...pending.body, world_id: "other" } }),
  );
});

test("malformed saved browser data is ignored", () => {
  for (const raw of [
    null,
    "{",
    "{}",
    "null",
    '{"worldId":null,"seed":-1}',
    '{"worldId":null,"seed":true}',
  ])
    assert.equal(parseSaved(raw), null);
  assert.deepEqual(parseSaved('{"worldId":null,"seed":42}'), {
    worldId: null,
    seed: 42,
    pending: null,
  });
});

test("terminal messages distinguish death from successful horizon completion", () => {
  assert.match(terminalText("dead")[0], /fire/);
  assert.match(terminalText("horizon_reached")[1], /survived/);
  assert.match(terminalText("action_limit")[1], /action limit/);
  assert.equal(terminalText("active"), null);
});
