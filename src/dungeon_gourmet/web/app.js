import {
  capabilities,
  parseSaved,
  pendingPath,
  selectedItems,
  terminalText,
  toggleSelection,
  validDuration,
} from "./state.mjs";

const $ = (id) => document.getElementById(id);
const STORAGE_KEY = "dungeon-gourmet-human-v1";
const saved = (() => {
  try {
    return parseSaved(localStorage.getItem(STORAGE_KEY));
  } catch {
    return null;
  }
})();
const state = {
  observation: null,
  rules: null,
  selection: [],
  operation: "boil",
  busy: false,
  pending: saved?.pending ?? null,
  worldId: saved?.worldId ?? null,
  seed: saved?.seed ?? 42,
  events: [],
};
$("seed").value = String(state.seed);

function persist() {
  try {
    localStorage.setItem(
      STORAGE_KEY,
      JSON.stringify({
        worldId: state.worldId,
        seed: state.seed,
        pending: state.pending,
      }),
    );
  } catch {
    /* Play still works in browsers with storage disabled; requests retain IDs in memory. */
  }
}

function notice(message = "", retry = false) {
  $("message").hidden = !message;
  $("message-text").textContent = message;
  $("retry").hidden = !retry;
  $("retry").textContent =
    state.pending?.kind === "create"
      ? "Retry expedition"
      : state.pending
        ? "Retry last action"
        : "Reconnect";
}

function element(tag, className, text) {
  const value = document.createElement(tag);
  if (className) value.className = className;
  if (text !== undefined) value.textContent = text;
  return value;
}

function log(title, messages, time) {
  state.events.unshift({ title, messages, time });
  state.events = state.events.slice(0, 12);
  const entries = state.events.map((entry) => {
    const li = element("li", "event-entry");
    li.append(element("span", "event-time", `${entry.time} min`));
    const body = element("div");
    body.append(
      element("p", "event-title", entry.title),
      element("p", "event-copy", entry.messages.join("\n")),
    );
    li.append(body);
    return li;
  });
  $("events").replaceChildren(...entries);
}

function duration() {
  return Number($("duration").value);
}

function render() {
  const observation = state.observation;
  const blocked = state.busy || Boolean(state.pending);
  const focusedItem = document.activeElement?.dataset.itemId;
  $("new-game").disabled = blocked || !state.rules;
  $("next-game").disabled = blocked || !state.rules;
  $("new-game").textContent = observation
    ? "New expedition"
    : "Start expedition";
  $("seed").disabled = blocked;
  $("retry").disabled = state.busy;
  if (observation) {
    $("health-description").textContent = observation.health_description;
    $("hunger-description").textContent = observation.hunger_description;
    $("remaining-time").textContent = `${observation.remaining_minutes} min`;
    $("time-progress").max =
      state.rules?.horizon_minutes ??
      observation.elapsed_minutes + observation.remaining_minutes;
    $("time-progress").value = observation.remaining_minutes;
    $("elapsed-time").textContent =
      `${observation.elapsed_minutes} min elapsed · ${observation.successful_actions} actions`;
    $("world-label").textContent =
      `Current expedition: ${observation.world_id}`;
    state.selection = selectedItems(observation, state.selection).map(
      (item) => item.item_id,
    );
    if (observation.inventory.length) {
      const cards = observation.inventory.map((item) => {
        const card = element("button", "item-card");
        card.type = "button";
        card.dataset.itemId = item.item_id;
        card.setAttribute("aria-label", `Select ${item.name}`);
        card.setAttribute(
          "aria-pressed",
          String(state.selection.includes(item.item_id)),
        );
        card.disabled = blocked;
        const top = element("span", "item-top");
        const processed = item.components.some(
          (component) => component.processing_history.length,
        );
        top.append(
          element(
            "span",
            "item-mark",
            item.name
              .split(" ")
              .map((part) => part[0])
              .slice(0, 2)
              .join(""),
          ),
          element(
            "span",
            "item-tag",
            item.components.length === 2
              ? "TWO PORTIONS"
              : processed
                ? "PROCESSED"
                : "ONE PORTION",
          ),
        );
        card.append(top, element("span", "item-name", item.name));
        for (const component of item.components) {
          card.append(
            element(
              "span",
              "item-description",
              item.components.length > 1
                ? `${component.name}: ${component.description}`
                : component.description,
            ),
          );
        }
        const history = item.components
          .map((component) =>
            component.processing_history
              .map(
                (operation) => `${operation.operation} ${operation.duration}m`,
              )
              .join(" · "),
          )
          .filter(Boolean)
          .join(" / ");
        card.append(element("span", "item-history", history || "Unprocessed"));
        if (state.selection.includes(item.item_id))
          card.append(element("span", "item-selected", "SELECTED"));
        card.addEventListener("click", () => {
          const next = toggleSelection(
            state.observation,
            state.selection,
            item.item_id,
          );
          state.selection = next.selection;
          notice(next.error ?? "");
          render();
        });
        return card;
      });
      $("inventory").replaceChildren(...cards);
    } else {
      const empty = element("div", "empty-state");
      empty.append(
        element("h3", null, "The table is empty."),
        element("p", null, "Gather supplies to bring back new ingredients."),
      );
      $("inventory").replaceChildren(empty);
    }
  }
  if (focusedItem)
    [...$("inventory").querySelectorAll("button")]
      .find((button) => button.dataset.itemId === focusedItem)
      ?.focus({ preventScroll: true });
  $("inventory-count").textContent =
    `${observation?.inventory.length ?? 0} / ${state.rules?.inventory_capacity ?? "—"} slots`;
  const items = selectedItems(observation, state.selection);
  $("selected-summary").textContent = items.length
    ? items.map((item) => item.name).join(" + ")
    : "No ingredients selected.";
  $("selection-hint").textContent = items.length
    ? `${items.length} item${items.length === 1 ? "" : "s"} selected. ${items.reduce((n, item) => n + item.components.length, 0)} of 2 portions.`
    : "Select one item to inspect or eat, or up to two portions to cook.";
  $("clear-selection").disabled = !items.length || blocked;
  const enabled = capabilities(
    observation,
    state.selection,
    state.rules,
    duration(),
    blocked,
  );
  for (const action of ["gather", "inspect", "eat", "discard", "cook", "wait"])
    $(action).disabled = !enabled[action];
  const minutes = Number.isInteger(duration()) ? duration() : "—";
  $("cook").textContent = `Cook selected · ${minutes} min`;
  $("wait").textContent = `Wait at camp · ${minutes} min`;
  for (const action of ["gather", "inspect", "eat", "discard"]) {
    if (state.rules)
      $(action).textContent =
        `${{ gather: "Gather supplies", inspect: "Inspect", eat: "Eat", discard: "Discard selected" }[action]} · ${state.rules[`${action}_minutes`]} min`;
  }
  const terminal = terminalText(observation?.status);
  $("end-banner").hidden = !terminal;
  if (terminal) {
    $("end-title").textContent = terminal[0];
    $("end-copy").textContent = terminal[1];
  }
  $("activity").textContent = state.busy
    ? "Tending to camp…"
    : state.pending
      ? "Last request needs recovery"
      : observation
        ? observation.status === "active"
          ? "Your move"
          : "Expedition complete"
        : state.rules
          ? "Ready when you are"
          : "Connecting to camp…";
  $("action-hint").textContent =
    state.rules &&
    observation &&
    observation.inventory.length + state.rules.gather_count >
      state.rules.inventory_capacity
      ? `Free ${state.rules.gather_count} slots before gathering.`
      : state.rules
        ? `Foraging brings back ${state.rules.gather_count} random ingredients.`
        : "Foraging brings back random ingredients.";
}

async function api(path, body) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 12000);
  try {
    const response = await fetch(path, {
      method: body ? "POST" : "GET",
      headers: body ? { "Content-Type": "application/json" } : {},
      body: body ? JSON.stringify(body) : undefined,
      signal: controller.signal,
      cache: "no-store",
    });
    const result = await response.json();
    if (!response.ok) {
      const error = new Error(
        result.error?.message ?? "Camp could not complete that request.",
      );
      error.definite = response.status >= 400 && response.status < 500;
      error.status = response.status;
      throw error;
    }
    return result;
  } finally {
    clearTimeout(timer);
  }
}

function id(prefix) {
  const bytes = new Uint8Array(16);
  crypto.getRandomValues(bytes);
  return `${prefix}-${[...bytes].map((value) => value.toString(16).padStart(2, "0")).join("")}`;
}

async function executePending() {
  if (!state.pending || state.busy) return;
  const pending = state.pending;
  state.busy = true;
  notice();
  render();
  try {
    const result = await api(pendingPath(pending), pending.body);
    const previousIds = new Set(
      state.observation?.inventory.map((item) => item.item_id) ?? [],
    );
    state.observation = pending.kind === "create" ? result : result.observation;
    state.worldId = pending.worldId;
    if (pending.kind === "create") {
      state.selection = [];
      state.events = [];
      log(
        "Expedition started",
        ["Your camp is ready. Gather supplies or select an item on the table."],
        0,
      );
    } else {
      const titles = {
        gather: "Back from foraging",
        inspect: "A closer look",
        cook: "From the campfire",
        eat: "A meal at camp",
        discard: "Supplies set aside",
        wait: "A quiet moment",
      };
      log(
        titles[pending.body.action.type],
        result.events,
        result.observation.elapsed_minutes,
      );
      if (pending.body.action.type === "cook")
        state.selection = state.observation.inventory
          .filter((item) => !previousIds.has(item.item_id))
          .map((item) => item.item_id);
    }
    state.pending = null;
    persist();
  } catch (error) {
    if (error.definite) {
      state.pending = null;
      persist();
      notice(error.message);
    } else {
      notice(
        "Camp could not confirm the last request. Retry to recover it without taking an extra turn.",
        true,
      );
    }
  } finally {
    state.busy = false;
    render();
  }
}

async function startExpedition() {
  if (state.busy || state.pending || !state.rules) return;
  const seed = Number($("seed").value);
  if (
    !Number.isSafeInteger(seed) ||
    seed < 0 ||
    seed > 4294967295 ||
    $("seed").value === ""
  ) {
    notice("Choose a whole-number seed between 0 and 4294967295.");
    return;
  }
  state.seed = seed;
  const worldId = id("human");
  state.pending = {
    kind: "create",
    worldId,
    body: {
      world_id: worldId,
      chain_id: id("human-chain"),
      episode_id: id("episode"),
      seed,
    },
  };
  persist();
  await executePending();
}

async function action(kind) {
  const enabled = capabilities(
    state.observation,
    state.selection,
    state.rules,
    duration(),
    state.busy || Boolean(state.pending),
  );
  if (!enabled[kind]) return;
  let body = { type: kind };
  if (["inspect", "eat", "discard"].includes(kind))
    body.item_id = state.selection[0];
  if (kind === "cook")
    body = {
      ...body,
      item_ids: [...state.selection],
      operation: state.operation,
      duration: duration(),
    };
  if (kind === "wait") body.duration = duration();
  state.pending = {
    kind: "action",
    worldId: state.worldId,
    body: { request_id: id("action"), action: body },
  };
  persist();
  await executePending();
}

async function boot() {
  state.busy = true;
  notice();
  render();
  try {
    state.rules = await api("/v1/play-rules");
    if (!state.pending && state.worldId) {
      try {
        state.observation = await api(`/v1/worlds/${state.worldId}`);
        log(
          "Back at camp",
          ["Welcome back. Your expedition is ready to continue."],
          state.observation.elapsed_minutes,
        );
      } catch (error) {
        if (error.status !== 404) throw error;
        state.worldId = null;
        persist();
        notice(
          "Your previous camp is not available on this server. Start a new expedition.",
        );
      }
    }
  } catch {
    notice(
      "Could not connect to camp. Check that the local server is running, then reconnect.",
      true,
    );
  } finally {
    state.busy = false;
    render();
  }
  if (state.rules && state.pending) await executePending();
}

$("new-game").addEventListener("click", startExpedition);
$("next-game").addEventListener("click", startExpedition);
$("retry").addEventListener("click", () =>
  state.pending && state.rules ? executePending() : boot(),
);
$("clear-selection").addEventListener("click", () => {
  state.selection = [];
  notice();
  render();
});
for (const kind of ["gather", "inspect", "eat", "discard", "cook", "wait"])
  $(kind).addEventListener("click", () => action(kind));
for (const button of document.querySelectorAll("[data-operation]"))
  button.addEventListener("click", () => {
    state.operation = button.dataset.operation;
    for (const method of document.querySelectorAll("[data-operation]"))
      method.setAttribute("aria-pressed", String(method === button));
  });
$("duration").addEventListener("input", render);
$("duration").addEventListener("change", () => {
  if (state.rules && !validDuration(duration(), state.rules))
    notice("Choose a whole-number duration from 1 to 30 minutes.");
  else notice();
});
for (const [key, delta] of [
  ["decrease-duration", -1],
  ["increase-duration", 1],
])
  $(key).addEventListener("click", () => {
    $("duration").value = String(
      Math.max(
        1,
        Math.min(30, (Number.isFinite(duration()) ? duration() : 5) + delta),
      ),
    );
    notice();
    render();
  });
boot();
