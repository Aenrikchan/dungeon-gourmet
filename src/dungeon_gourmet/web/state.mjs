// Pure public-observation logic. Never import the researcher catalogue.
export function validId(value) {
  return (
    typeof value === "string" && /^[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}$/.test(value)
  );
}

export function validDuration(value, rules) {
  return (
    Number.isInteger(value) &&
    value >= rules.min_duration &&
    value <= rules.max_duration
  );
}

export function selectedItems(observation, selection) {
  return (observation?.inventory ?? []).filter((item) =>
    selection.includes(item.item_id),
  );
}

export function toggleSelection(observation, selection, itemId) {
  const current = selectedItems(observation, selection).map(
    (item) => item.item_id,
  );
  if (current.includes(itemId))
    return { selection: current.filter((id) => id !== itemId), error: null };
  const item = observation?.inventory.find((value) => value.item_id === itemId);
  if (!item)
    return {
      selection: current,
      error: "That item is no longer on the table.",
    };
  const portions = selectedItems(observation, current).reduce(
    (total, value) => total + value.components.length,
    0,
  );
  if (portions + item.components.length > 2)
    return {
      selection: current,
      error:
        "Select at most two portions. A combined dish must be processed on its own.",
    };
  return { selection: [...current, itemId], error: null };
}

export function capabilities(
  observation,
  selection,
  rules,
  duration,
  blocked = false,
) {
  const items = selectedItems(observation, selection);
  const active = Boolean(
    observation && observation.status === "active" && rules && !blocked,
  );
  const remaining = observation?.remaining_minutes ?? 0;
  const timed = active && validDuration(duration, rules);
  const single = items.length === 1;
  return {
    gather:
      active &&
      observation.inventory.length + rules.gather_count <=
        rules.inventory_capacity &&
      remaining >= rules.gather_minutes,
    inspect: active && single && remaining >= rules.inspect_minutes,
    eat: active && single && remaining >= rules.eat_minutes,
    discard: active && single && remaining >= rules.discard_minutes,
    cook:
      timed &&
      items.length > 0 &&
      items.reduce((n, item) => n + item.components.length, 0) <= 2 &&
      remaining >= duration,
    wait: timed && remaining >= duration,
  };
}

export function pendingPath(pending) {
  if (
    !pending ||
    !validId(pending.worldId) ||
    !pending.body ||
    typeof pending.body !== "object"
  )
    throw new Error("Invalid saved request.");
  if (
    pending.kind === "create" &&
    pending.body.world_id === pending.worldId &&
    validId(pending.body.chain_id) &&
    validId(pending.body.episode_id) &&
    Number.isSafeInteger(pending.body.seed) &&
    pending.body.seed >= 0 &&
    pending.body.seed <= 4294967295
  )
    return "/v1/worlds";
  if (
    pending.kind === "action" &&
    validId(pending.body.request_id) &&
    ["gather", "inspect", "eat", "discard", "cook", "wait"].includes(
      pending.body.action?.type,
    )
  )
    return `/v1/worlds/${pending.worldId}/actions`;
  throw new Error("Invalid saved request.");
}

export function parseSaved(raw) {
  try {
    const saved = JSON.parse(raw);
    if (!saved || typeof saved !== "object") return null;
    if (saved.worldId !== null && !validId(saved.worldId)) return null;
    if (
      !Number.isSafeInteger(saved.seed) ||
      saved.seed < 0 ||
      saved.seed > 4294967295
    )
      return null;
    if (saved.pending) pendingPath(saved.pending);
    return {
      worldId: saved.worldId,
      seed: saved.seed,
      pending: saved.pending ?? null,
    };
  } catch {
    return null;
  }
}

export function terminalText(status) {
  if (status === "dead")
    return [
      "The fire burns on.",
      "Your expedition is over. Start a fresh one when you are ready.",
    ];
  if (status === "horizon_reached")
    return [
      "You made it through.",
      "You survived the full observation period.",
    ];
  if (status === "action_limit")
    return [
      "Time to leave the camp.",
      "This expedition reached its action limit.",
    ];
  return null;
}
