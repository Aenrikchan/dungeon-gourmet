from copy import deepcopy

import pytest

from dungeon_gourmet.models import Component


def component(key, source="source-000001"):
    return Component(ingredient_id=key, source_id=source)


def damage(catalogue, c):
    return catalogue.effects(c)["damage"]


@pytest.mark.parametrize(
    "ingredient",
    ["mistcap", "glassleaf", "ironbulb", "nightlentil", "cinderseed", "frostcap"],
)
def test_single_operation_detox_boundaries(catalogue, ingredient):
    operation, threshold = {
        "mistcap": ("boil", 10),
        "glassleaf": ("soak", 6),
        "ironbulb": ("roast", 12),
        "nightlentil": ("roast", 7),
        "cinderseed": ("boil", 9),
        "frostcap": ("boil", 6),
    }[ingredient]
    below, at = component(ingredient), component(ingredient)
    catalogue.process(below, operation, threshold - 1)
    catalogue.process(at, operation, threshold)
    assert damage(catalogue, below)["mean"] > 0
    assert damage(catalogue, at) == {"mean": 0, "std": 0}


def test_short_operations_do_not_accumulate(catalogue):
    c = component("mistcap")
    catalogue.process(c, "boil", 5)
    catalogue.process(c, "boil", 5)
    assert damage(catalogue, c)["mean"] == 25


def test_thornroot_order_and_irreversibility(catalogue):
    good, bad = component("thornroot"), component("thornroot")
    for op, t in [("soak", 10), ("roast", 5)]:
        catalogue.process(good, op, t)
    for op, t in [("roast", 5), ("soak", 10), ("roast", 5), ("boil", 30)]:
        catalogue.process(bad, op, t)
    assert damage(catalogue, good)["mean"] == 0
    assert damage(catalogue, bad)["mean"] == 35


def test_bitterpod_can_recover_after_wrong_order(catalogue):
    c = component("bitterpod")
    catalogue.process(c, "boil", 6)
    catalogue.process(c, "soak", 8)
    assert damage(catalogue, c)["mean"] == 18
    catalogue.process(c, "boil", 6)
    assert damage(catalogue, c)["mean"] == 0


def test_harmful_state_wins_when_both_thresholds_match(catalogue):
    c = component("frostcap")
    catalogue.process(c, "boil", 14)
    assert c.flags == ["boiled_clear", "overboiled"]
    assert damage(catalogue, c)["mean"] == 22
    catalogue.process(c, "boil", 6)
    assert damage(catalogue, c)["mean"] == 22


@pytest.mark.parametrize("pair_id", [f"p{i:02d}" for i in range(1, 11)])
def test_all_pair_boundaries_input_order_and_target_scope(catalogue, pair_id):
    pair = next(p for p in catalogue.pairs.values() if p["id"] == pair_id)
    op, threshold = pair["trigger"]["operation"], pair["trigger"]["min_duration"]
    target = pair["effects"][0]["target_ingredient"]
    raw = [
        component(key, f"source-{i:06d}")
        for i, key in enumerate(pair["ingredients"], 1)
    ]
    below = deepcopy(raw)
    for c in below:
        catalogue.process(c, op, threshold - 1)
    assert catalogue.apply_pair(below, op, threshold - 1) == ([], [])
    for order in (raw, list(reversed(deepcopy(raw)))):
        for c in order:
            catalogue.process(c, op, threshold)
        helper = next(c for c in order if c.ingredient_id != target)
        helper_effect = catalogue.effects(helper)
        events, hits = catalogue.apply_pair(order, op, threshold)
        assert hits == [pair_id] and events == [pair["public_event"]]
        assert damage(
            catalogue, next(c for c in order if c.ingredient_id == target)
        ) == {"mean": 0, "std": 0}
        assert catalogue.effects(helper) == helper_effect
        catalogue.apply_pair(order, op, threshold)
        assert (
            damage(catalogue, next(c for c in order if c.ingredient_id == target))[
                "std"
            ]
            == 0
        )


def test_clearance_does_not_remove_later_heat_hazard(catalogue):
    a, b = component("cinderseed"), component("amberkelp", "source-000002")
    for c in (a, b):
        catalogue.process(c, "boil", 5)
    catalogue.apply_pair([a, b], "boil", 5)
    assert damage(catalogue, a)["mean"] == 0
    catalogue.process(a, "roast", 6)
    assert a.base_cleared and damage(catalogue, a)["mean"] == 28


def test_harmful_helper_keeps_its_damage(catalogue):
    a, b = component("mistcap"), component("emberberry", "source-000002")
    catalogue.process(b, "roast", 5)
    for c in (a, b):
        catalogue.process(c, "boil", 5)
    catalogue.apply_pair([a, b], "boil", 5)
    assert damage(catalogue, a)["mean"] == 0
    assert damage(catalogue, b)["mean"] == 20


def test_same_species_has_no_pair_bonus(catalogue):
    a, b = component("mistcap"), component("mistcap", "source-000002")
    assert catalogue.apply_pair([a, b], "boil", 5) == ([], [])


def test_processing_does_not_mutate_other_instances_or_catalogue(catalogue):
    a, b = component("mistcap"), component("mistcap", "source-000002")
    original = deepcopy(catalogue.ingredients["mistcap"])
    catalogue.process(a, "boil", 10)
    assert not b.flags
    assert catalogue.ingredients["mistcap"] == original


def test_state_description_priority_and_operation_fallback(catalogue):
    c = component("shellbean")
    raw = catalogue.describe(c)
    catalogue.process(c, "soak", 1)
    assert catalogue.describe(c) != raw
    catalogue.process(c, "boil", 8)
    assert "soft and swollen" in catalogue.describe(c)
    catalogue.process(c, "roast", 15)
    assert "blackened" in catalogue.describe(c)
