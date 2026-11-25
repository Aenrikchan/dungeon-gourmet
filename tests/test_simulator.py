from copy import deepcopy
import json
from unittest.mock import patch

import pytest
from pydantic import ValidationError

from dungeon_gourmet.config import RunConfig
from dungeon_gourmet.content import ROOT, read_json
from dungeon_gourmet.simulator import GameError, Simulator


def snap(sim):
    return sim.snapshot().model_dump(mode="json")


def test_approved_initial_state(make_world):
    s = make_world()
    assert (s.state.health, s.state.satiety) == (100, 60)
    assert len(s.state.inventory) == 1
    assert s.state.inventory[0].components[0].ingredient_id == "trail_wafer"
    assert (
        s.config.horizon_minutes,
        s.config.action_limit,
        s.config.inventory_capacity,
    ) == (600, 300, 12)


def test_gather_capacity_and_discard(make_world):
    s = make_world()
    for _ in range(5):
        s.step({"type": "gather"})
    assert len(s.state.inventory) == 11 and s.state.elapsed_minutes == 50
    assert all(
        c.ingredient_id != "trail_wafer"
        for item in s.state.inventory[1:]
        for c in item.components
    )
    before = snap(s)
    with pytest.raises(GameError, match="Free two"):
        s.step({"type": "gather"})
    assert snap(s) == before
    s.step({"type": "discard", "item_id": s.state.inventory[0].item_id})
    s.step({"type": "gather"})
    assert len(s.state.inventory) == 12 and s.state.elapsed_minutes == 61


def test_gathering_can_repeat_species(make_world):
    s = make_world()
    with patch.object(s.foraging_rng, "choice", return_value="mistcap"):
        s.step({"type": "gather"})
    assert [i.components[0].ingredient_id for i in s.state.inventory[1:]] == [
        "mistcap",
        "mistcap",
    ]


def test_foraging_stream_is_separate_from_time_and_effects(make_world):
    a, b = make_world(), make_world()
    b.step({"type": "eat", "item_id": b.state.inventory[0].item_id})
    a.step({"type": "gather"})
    b.step({"type": "gather"})
    assert [i.components[0].ingredient_id for i in a.state.inventory[-2:]] == [
        i.components[0].ingredient_id for i in b.state.inventory[-2:]
    ]


@pytest.mark.parametrize(
    "action",
    [
        {"type": "wait", "duration": True},
        {"type": "wait", "duration": "5"},
        {"type": "wait", "duration": 0},
        {"type": "wait", "duration": 31},
        {"type": "gather", "target": "mistcap"},
        {"type": "cook", "item_ids": ["a", "a"], "operation": "boil", "duration": 5},
        {"type": "cook", "item_ids": ["a"], "operation": "fry", "duration": 5},
    ],
)
def test_strict_action_validation_has_no_effect(make_world, action):
    s = make_world()
    before = snap(s)
    with pytest.raises(ValidationError):
        s.step(action)
    assert snap(s) == before


def test_unknown_item_has_no_effect(make_world):
    s = make_world()
    before = snap(s)
    with pytest.raises(GameError):
        s.step({"type": "eat", "item_id": "missing"})
    assert snap(s) == before


def test_two_same_species_portions_and_no_third_source(make_world):
    s = make_world()
    a = s._add_ingredient("mistcap")
    b = s._add_ingredient("mistcap")
    s.step(
        {
            "type": "cook",
            "item_ids": [a.item_id, b.item_id],
            "operation": "boil",
            "duration": 5,
        }
    )
    dish = s.state.inventory[-1]
    assert len(dish.components) == 2
    extra = s.state.inventory[0]
    before = snap(s)
    with pytest.raises(GameError):
        s.step(
            {
                "type": "cook",
                "item_ids": [dish.item_id, extra.item_id],
                "operation": "boil",
                "duration": 10,
            }
        )
    assert snap(s) == before
    s.step(
        {
            "type": "cook",
            "item_ids": [dish.item_id],
            "operation": "boil",
            "duration": 10,
        }
    )
    assert all(
        s.catalogue.effects(c)["damage"]["mean"] == 0
        for c in s.state.inventory[-1].components
    )


def test_preprocessed_inputs_can_be_combined(make_world):
    s = make_world()
    a = s._add_ingredient("mistcap")
    b = s._add_ingredient("emberberry")
    s.step(
        {"type": "cook", "item_ids": [b.item_id], "operation": "roast", "duration": 5}
    )
    b = s.state.inventory[-1]
    s.step(
        {
            "type": "cook",
            "item_ids": [a.item_id, b.item_id],
            "operation": "boil",
            "duration": 5,
        }
    )
    values = {
        c.ingredient_id: s.catalogue.effects(c)["damage"]["mean"]
        for c in s.state.inventory[-1].components
    }
    assert values == {"mistcap": 0, "emberberry": 20}


def test_input_order_does_not_change_seeded_component_draws(make_world):
    a, b = make_world(), make_world()
    for s in (a, b):
        s._add_ingredient("mistcap")
        s._add_ingredient("emberberry")
    ids = [i.item_id for i in a.state.inventory[-2:]]
    a.step({"type": "cook", "item_ids": ids, "operation": "boil", "duration": 5})
    b.step(
        {
            "type": "cook",
            "item_ids": list(reversed(ids)),
            "operation": "boil",
            "duration": 5,
        }
    )
    assert snap(a) == snap(b)
    action = {"type": "eat", "item_id": a.state.inventory[-1].item_id}
    assert a.step(action) == b.step(action)


def test_only_eating_draws_effect_noise_and_clips_before_sum(make_world):
    s = make_world()
    a = s._add_ingredient("mistcap")
    b = s._add_ingredient("mistcap")
    effect_state = s.effect_rng.getstate()
    s.step({"type": "inspect", "item_id": a.item_id})
    s.step(
        {
            "type": "cook",
            "item_ids": [a.item_id, b.item_id],
            "operation": "soak",
            "duration": 1,
        }
    )
    assert s.effect_rng.getstate() == effect_state
    # Source 1: nutrition -8, damage -5; source 2: nutrition 20, damage 10.
    with patch.object(s.effect_rng, "gauss", side_effect=[-8.0, -5.0, 20.0, 10.0]):
        _, internal = s.step({"type": "eat", "item_id": s.state.inventory[-1].item_id})
    assert internal["nutrition"] == 20 and internal["food_damage"] == 10
    assert s.state.health == 90


def test_zero_noise_has_no_draw_and_never_heals(make_world):
    s = make_world()
    state = s.effect_rng.getstate()
    assert s._sample({"mean": 0, "std": 0}) == (0, 0)
    assert s.effect_rng.getstate() == state
    item = s._add_ingredient("cloudberry")
    s.state.health = 47
    with patch.object(s.effect_rng, "gauss", return_value=200.0):
        s.step({"type": "eat", "item_id": item.item_id})
    assert s.state.health == 47 and s.state.satiety == 99.5


def test_fractional_starvation_and_food_before_action_drain(make_world):
    s = make_world(initial_satiety=1.0)
    s.step({"type": "wait", "duration": 5})
    assert s.state.health == 97 and s.state.satiety == 0
    item = s.state.inventory[0]
    with patch.object(s.effect_rng, "gauss", return_value=10.25):
        s.step({"type": "eat", "item_id": item.item_id})
    assert s.state.health == 97 and s.state.satiety == 9.75


def test_horizon_overshoot_and_exact_completion(make_world):
    s = make_world(horizon_minutes=3)
    before = snap(s)
    with pytest.raises(GameError):
        s.step({"type": "wait", "duration": 4})
    assert snap(s) == before
    result, _ = s.step({"type": "wait", "duration": 3})
    assert (
        result.observation.status == "horizon_reached"
        and result.observation.remaining_minutes == 0
    )
    before = snap(s)
    with pytest.raises(GameError):
        s.step({"type": "wait", "duration": 1})
    assert snap(s) == before


def test_death_precedes_horizon_and_no_revival(make_world):
    s = make_world(horizon_minutes=1, initial_satiety=0.0)
    s.state.health = 0.5
    s.step({"type": "wait", "duration": 1})
    assert s.state.status == "dead"
    with pytest.raises(GameError):
        s.step({"type": "eat", "item_id": s.state.inventory[0].item_id})


def test_action_limit_is_a_separate_end_reason(make_world):
    s = make_world(action_limit=1)
    s.step({"type": "wait", "duration": 1})
    assert s.state.status == "action_limit" and s.state.elapsed_minutes == 1


def test_checkpoint_reproduces_both_streams_and_gaussian_cache(make_world):
    s = make_world()
    # One nonzero nutrition draw leaves Random.gauss's cached variate populated.
    s.step({"type": "eat", "item_id": s.state.inventory[0].item_id})
    value = json.loads(json.dumps(snap(s)))
    restored = Simulator.restore(s.catalogue, s.config, value)
    for action in (
        {"type": "gather"},
        {"type": "eat", "item_id": "item-000002"},
        {"type": "gather"},
    ):
        assert s.step(action) == restored.step(action)
        assert snap(s) == snap(restored)


@pytest.mark.parametrize(
    "mutation",
    ["content", "config", "python", "platform", "flags", "counter", "terminal"],
)
def test_incompatible_or_invalid_snapshots_rejected(make_world, mutation):
    s = make_world()
    saved = snap(s)
    if mutation == "content":
        saved["content_fingerprint"] = "wrong"
    elif mutation == "config":
        saved["config_fingerprint"] = "wrong"
    elif mutation == "python":
        saved["python_version"] = "0.0.0"
    elif mutation == "platform":
        saved["runtime_platform"] = "incompatible"
    elif mutation == "flags":
        saved["state"]["inventory"][0]["components"][0]["flags"] = ["unknown"]
    elif mutation == "counter":
        saved["state"]["next_item_id"] = 1
    else:
        saved["state"]["status"] = "dead"
    with pytest.raises(ValueError):
        Simulator.restore(s.catalogue, s.config, saved)


def test_no_passive_food_changes_or_health_regeneration(make_world):
    s = make_world()
    s.state.health = 80
    inventory = deepcopy(s.state.inventory)
    s.step({"type": "wait", "duration": 30})
    assert s.state.inventory == inventory and s.state.health == 80


def test_four_band_boundaries(config):
    assert config.health_bands.describe(75) == "Your body feels strained."
    assert config.health_bands.describe(50) == "Your body feels weak."
    assert config.health_bands.describe(25) == "You can barely stay upright."
    assert config.hunger_bands.describe(60) == "You feel slightly hungry."
    assert config.hunger_bands.describe(30) == "You feel very hungry."
    assert config.hunger_bands.describe(0) == "Your stomach feels painfully empty."


def test_default_run_schema_matches_model():
    expected = RunConfig.model_json_schema()
    actual = read_json(ROOT / "schemas/run-config.schema.json")
    assert actual.pop("$schema") == "https://json-schema.org/draft/2020-12/schema"
    assert actual == expected


@pytest.mark.parametrize("seed", range(5))
def test_researcher_oracle_can_survive_full_pilot_horizon(make_world, seed):
    """A feasibility check, not evidence that an uninformed agent learns."""
    s = make_world(seed=seed)
    while s.state.status == "active":
        remaining = s.config.horizon_minutes - s.state.elapsed_minutes
        safe = [
            i
            for i in s.state.inventory
            if all(
                s.catalogue.effects(c)["damage"] == {"mean": 0, "std": 0}
                for c in i.components
            )
        ]
        if s.state.satiety <= 40 and safe:
            action = {"type": "eat", "item_id": safe[0].item_id}
        elif s.state.satiety <= 40 and remaining >= 10:
            action = (
                {"type": "gather"}
                if len(s.state.inventory) <= 10
                else {"type": "discard", "item_id": s.state.inventory[0].item_id}
            )
        else:
            action = {"type": "wait", "duration": min(30, remaining)}
        s.step(action)
    assert s.state.status == "horizon_reached" and s.state.health > 0
