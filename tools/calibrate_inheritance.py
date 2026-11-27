"""Researcher-only balance smoke checks, not evidence of agent learning."""

from copy import deepcopy
from dataclasses import asdict, dataclass
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from dungeon_gourmet.config import RunConfig
from dungeon_gourmet.harness.profile import prepare_profile
from dungeon_gourmet.models import CreateWorld
from dungeon_gourmet.rules import Catalogue
from dungeon_gourmet.simulator import Simulator


def safe_meal(catalogue, item):
    component = item.components[0]
    record = catalogue.ingredients[component.ingredient_id]
    durations = sorted({1, *[r["min_duration"] for r in record["processing_rules"]]})
    frontier = [(deepcopy(component), [], 0)]
    visited, candidates = {}, []
    for depth in range(4):
        upcoming = []
        for current, plan, minutes in frontier:
            key = tuple(current.flags)
            if visited.get(key, 10**9) <= minutes:
                continue
            visited[key] = minutes
            effect = catalogue.effects(current)
            if effect["damage"] == {"mean": 0, "std": 0}:
                gain = effect["nutrition"]["mean"] - (minutes + 1) * 0.5
                candidates.append((gain, plan))
            if depth == 3:
                continue
            for operation in ("soak", "boil", "roast"):
                for duration in durations:
                    if duration > 30:
                        continue
                    changed = deepcopy(current)
                    catalogue.process(changed, operation, duration)
                    upcoming.append(
                        (
                            changed,
                            plan
                            + [
                                {
                                    "type": "cook",
                                    "operation": operation,
                                    "duration": duration,
                                }
                            ],
                            minutes + duration,
                        )
                    )
        frontier = upcoming
    return max(candidates, key=lambda x: x[0]) if candidates else None


@dataclass
class Outcome:
    policy: str
    seed: int
    status: str
    minutes: int
    actions: int
    food_damage: float


def trial(catalogue, config, seed, policy):
    simulator = Simulator(
        catalogue,
        config,
        CreateWorld(
            world_id="calibration",
            chain_id="calibration",
            episode_id="calibration",
            seed=seed,
        ),
    )
    plans, damage = {}, 0.0
    for key, record in catalogue.ingredients.items():
        from dungeon_gourmet.models import Component, Item

        plans[key] = safe_meal(
            catalogue,
            Item(item_id="x", components=[Component(source_id="x", ingredient_id=key)]),
        )
    while simulator.state.status == "active":
        state = simulator.state
        remaining = config.horizon_minutes - state.elapsed_minutes
        if state.inventory and (
            state.satiety < 50 or len(state.inventory) > config.inventory_capacity - 2
        ):
            if policy == "raw_eating":
                action = {"type": "eat", "item_id": state.inventory[0].item_id}
            else:
                candidates = []
                for item in state.inventory:
                    c = item.components[0]
                    candidate = (
                        safe_meal(catalogue, item)
                        if c.history
                        else plans[c.ingredient_id]
                    )
                    if (
                        candidate
                        and candidate[0] > 2.5
                        and sum(a["duration"] for a in candidate[1]) + 1 <= remaining
                    ):
                        candidates.append((candidate[0], item, candidate[1]))
                if candidates:
                    _, item, plan = max(candidates, key=lambda x: x[0])
                    action = (
                        {**plan[0], "item_ids": [item.item_id]}
                        if plan
                        else {"type": "eat", "item_id": item.item_id}
                    )
                elif len(state.inventory) > config.inventory_capacity - 2:
                    action = {"type": "discard", "item_id": state.inventory[0].item_id}
                elif remaining >= config.gather_minutes:
                    action = {"type": "gather"}
                else:
                    action = {"type": "wait", "duration": min(30, remaining)}
        elif (
            remaining >= config.gather_minutes
            and len(state.inventory) <= config.inventory_capacity - 2
        ):
            action = {"type": "gather"}
        else:
            action = {"type": "wait", "duration": min(30, remaining)}
        before = simulator.state.health
        simulator.step(action)
        if action["type"] == "eat":
            # Includes at most one minute of starvation; reported conservatively as eating-step damage.
            damage += before - simulator.state.health
    return Outcome(
        policy,
        seed,
        simulator.state.status,
        simulator.state.elapsed_minutes,
        simulator.state.successful_actions,
        damage,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    result = {}
    for multiplier in (1.0, 1.5):
        root = args.output / f"profile-{multiplier}"
        prepare_profile(root, multiplier)
        catalogue, config = Catalogue(root), RunConfig.load(root)
        rows = [
            asdict(trial(catalogue, config, seed, policy))
            for seed in range(27001, 27009)
            for policy in ("raw_eating", "rule_aware")
        ]
        result[str(multiplier)] = rows
        for policy in ("raw_eating", "rule_aware"):
            group = [r for r in rows if r["policy"] == policy]
            print(
                json.dumps(
                    {
                        "multiplier": multiplier,
                        "policy": policy,
                        "survived": sum(
                            r["status"] == "horizon_reached" for r in group
                        ),
                        "runs": len(group),
                        "mean_minutes": sum(r["minutes"] for r in group) / len(group),
                    }
                ),
                flush=True,
            )
    (args.output / "calibration.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
