# Scope and system structure

## Research purpose

Study whether an agent records experiences, turns them into reusable knowledge, and relies on that knowledge in later decisions. Survival alone is not proof of learning. Hidden numerical rules provide researcher ground truth; prediction tests and memory interventions belong to the later experimental harness.

The backend implements the simulation environment; the custom harness and formal study remain pending. The core study is single-agent. Multi-agent discussion is a later extension. Model weights remain fixed.

## Confirmed simulator scope

The agent lives at one camp and forages through a single action that leaves and returns without simulating routes. Each trip produces a fixed number of randomly selected portions; the agent cannot request a species or category. Each trip costs ten minutes and yields two independent uniform draws with replacement from the 19 wild ingredients; Trail Wafer is initial food only.

The objective is to survive a fixed experimental horizon while maintaining health. There is no escape objective or prescribed recipe. Health never recovers. Hunger and harmful food can cause permanent damage within an episode. Water and fuel are unlimited; cooking costs game time only.

Actions are inspect, gather, cook, eat, wait, and discard. Inventory holds 12 items, starts with one Trail Wafer, and food does not spoil. Cooking uses soak, boil, or roast. One or two whole portions are consumed to produce one item. A two-portion dish can be processed again but cannot receive more ingredients. Explicit pair handlers support effects such as targeted neutralization; there is no general chemistry engine.

## Observations and language

Health, hunger, symptoms, and changes are communicated through deterministic English text, without exact values or deltas. Sensory descriptions include color, smell, texture, and processing changes but never direct safety labels. Elapsed time, remaining horizon, and action duration are exact. All project documents and simulator/agent interfaces use English; owner-assistant planning conversations remain Chinese.

## Content scope

The draft catalogue contains 20 fictional ingredients and 10 explicit pair interactions. Their values, durations, and sensory mappings are proposed content, not validated balance or implemented gameplay. JSON content, schema validation/loading, and catalogue rendering exist; the runtime transition engine and local API are also implemented. Pilot a small subset first, then enable the full catalogue. No real-world food advice is implied.

## Harness and inheritance

Build a minimal harness for model calls, explicit recent-context management, and tool execution. It must not automatically summarize, reflect, retrieve memories, restore discarded history, or import a coding agent's memory instructions. File tools provide capability without a prescribed note schema.

Every episode begins with an empty workspace. After death, the agent may read its surviving context and current files and submit one optional English note of at most 150 words, or skip. It cannot act in the dead world, access hidden truth, or replay discarded history. This submission phase may require bounded tool exchanges; its budget is still open.

All previous submitted notes in the same chain are inserted once at the next opening, then become ordinary sliding-window context. They are not separately searchable. The agent may voluntarily copy useful information into its new workspace. Reconnection and restoration are not new openings.

Ingredient identities and rules stay fixed within an inheritance chain; episode foraging seeds may differ. Episodes in a chain are dependent observations, not independent experimental repetitions.

## Layers

1. Validated configuration and explicit rule handlers.
2. Pure simulation state transitions and internal events.
3. Public projection and fixed English feedback templates.
4. Local FastAPI adapter, bound to 127.0.0.1 by default.
5. Minimal inheritance harness connectivity pilot implemented; formal evaluation branches and interventions remain later work.

The simulation core makes no model calls. Research logs and hidden configurations stay outside agent-accessible files and tools. Teammates can see the developer repository, but experimental agents cannot.

The [content contract](08-content-contract.md) defines canonical JSON and deterministic transition/observation semantics. The [coding agent entry](../AGENTS.md) is exclusively for development and must not enter player sessions.

## Human playtest UI

A buildless English browser client is served at the local service root. It exposes buttons and bounded duration input for existing structured actions, without natural-language parsing or model calls. The current-page event list and operator world creation are for human testing only; they are not part of the future experimental harness or its memory policy.

## Excluded from the first simulator release

Combat, route planning, multiplayer, more than two source portions, fractional servings, delayed poisoning, tool durability, automatic memory, LLM narration, and formal experiment execution. A hosted multi-user service, Redis, and message queues are unnecessary for the current scope.

## Research limits

Gaussian noise and coarse descriptions can obscure individual outcomes, but do not guarantee that rules remain unidentifiable with many samples. Check task difficulty, food exposure, trivial safe strategies, and transfer opportunities before freezing experiments. The inherited-note design changes the earlier three-memory-condition proposal; the comparison protocol must be revised explicitly rather than assumed unchanged.
