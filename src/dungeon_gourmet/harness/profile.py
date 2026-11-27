"""Versioned derived content; the default catalogue is never edited."""

from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import shutil

from ..content import ROOT, fingerprint, build_bundle, load_package
from ..rules import Catalogue


def prepare_profile(destination: Path, multiplier: float, source: Path = ROOT):
    if destination.exists():
        raise FileExistsError(
            "Profile output already exists; use a new study directory."
        )
    destination.mkdir(parents=True)
    for name in ("content", "schemas", "configs"):
        shutil.copytree(source / name, destination / name)
    manifest, ingredients, pairs, _ = load_package(source)
    before = fingerprint(build_bundle(manifest, ingredients, pairs))
    changed = []
    for relative, ingredient in zip(manifest["ingredients"], ingredients):
        record = deepcopy(ingredient)
        effects = [record["raw_effects"]] + [
            case["effects"] for case in record["effect_cases"]
        ]
        for effect in effects:
            if effect["damage"]["mean"] > 0:
                effect["damage"]["mean"] *= multiplier
        if record != ingredient:
            changed.append(record["id"])
        (destination / "content" / relative).write_text(
            json.dumps(record, indent=2) + "\n"
        )
    manifest["content_version"] = (
        "0.4.0" if multiplier != 1 else manifest["content_version"]
    )
    (destination / "content/catalogue.json").write_text(
        json.dumps(manifest, indent=2) + "\n"
    )
    cfg_path = destination / "configs/default.json"
    config = json.loads(cfg_path.read_text())
    config["profile"] = "inheritance-danger-v1"
    cfg_path.write_text(json.dumps(config, indent=2) + "\n")
    catalogue = Catalogue(
        destination
    )  # Full structural and semantic validation after transformation.
    provenance = {
        "base_content_fingerprint": before,
        "content_fingerprint": catalogue.fingerprint,
        "content_version": catalogue.content_version,
        "damage_mean_multiplier": multiplier,
        "damage_std_unchanged": True,
        "modified_ingredients": changed,
    }
    (destination / "derivation.json").write_text(
        json.dumps(provenance, indent=2) + "\n"
    )
    return provenance
