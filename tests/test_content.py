"""Content contract checks; these do not implement or test gameplay."""

from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import content


class ContentContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.package = content.load_package()

    def setUp(self):
        self.manifest, self.ingredients, self.interactions, self.schema = deepcopy(
            self.package
        )

    def validate(self):
        content.validate_records(
            self.manifest, self.ingredients, self.interactions, self.schema
        )

    def test_current_catalogue_is_complete(self):
        self.validate()
        self.assertGreater(len(self.ingredients), 0)
        self.assertEqual(len(self.ingredients), len(self.manifest["ingredients"]))
        self.assertEqual(len(self.interactions), len(self.manifest["interactions"]))

    def test_negative_standard_deviation_rejected(self):
        self.ingredients[0]["raw_effects"]["nutrition"]["std"] = -1
        with self.assertRaises(content.ContentError):
            self.validate()

    def test_unknown_property_rejected(self):
        self.ingredients[0]["raw_effects"]["damage"]["stdev"] = 2
        with self.assertRaises(content.ContentError):
            self.validate()

    def test_unknown_operation_rejected(self):
        self.ingredients[0]["processing_rules"][0]["operation"] = "microwave"
        with self.assertRaises(content.ContentError):
            self.validate()

    def test_undeclared_flag_rejected(self):
        self.ingredients[0]["processing_rules"][0]["requires"]["all_flags"] = [
            "unknown"
        ]
        with self.assertRaises(content.ContentError):
            self.validate()

    def test_contradictory_condition_rejected(self):
        rule = self.ingredients[0]["processing_rules"][0]
        rule["requires"] = {"all_flags": ["charred"], "none_flags": ["charred"]}
        with self.assertRaises(content.ContentError):
            self.validate()

    def test_equal_effect_priorities_rejected(self):
        cases = self.ingredients[2]["effect_cases"]
        cases[1]["priority"] = cases[0]["priority"]
        with self.assertRaises(content.ContentError):
            self.validate()

    def test_duplicate_ingredient_identity_rejected(self):
        self.ingredients[1]["id"] = self.ingredients[0]["id"]
        with self.assertRaises(content.ContentError):
            self.validate()

    def test_unknown_pair_participant_rejected(self):
        self.interactions[0]["ingredients"][0] = "unknown"
        with self.assertRaises(content.ContentError):
            self.validate()

    def test_target_must_participate(self):
        self.interactions[0]["effects"][0]["target_ingredient"] = "copperroot"
        with self.assertRaises(content.ContentError):
            self.validate()

    def test_clearance_target_needs_base_hazard(self):
        self.interactions[0]["effects"][0]["target_ingredient"] = "emberberry"
        with self.assertRaises(content.ContentError):
            self.validate()

    def test_none_source_cannot_hide_damage(self):
        self.ingredients[0]["raw_effects"]["damage"]["std"] = 1
        with self.assertRaises(content.ContentError):
            self.validate()

    def test_nonfinite_numbers_rejected(self):
        self.ingredients[0]["raw_effects"]["nutrition"]["mean"] = float("inf")
        with self.assertRaises(content.ContentError):
            self.validate()

    def test_frozen_package_cannot_have_open_decisions(self):
        self.manifest["status"] = "frozen"
        self.manifest["open_decisions"] = ["An unresolved balance decision"]
        with self.assertRaises(content.ContentError):
            self.validate()

    def test_bundle_roundtrip_and_semantic_validation(self):
        bundle = content.build_bundle(
            self.manifest, self.ingredients, self.interactions
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bundle.json"
            path.write_text(json.dumps(bundle), encoding="utf-8")
            self.assertEqual(content.load_bundle(path), bundle)
            bundle["interactions"][0]["effects"][0]["target_ingredient"] = "copperroot"
            path.write_text(json.dumps(bundle), encoding="utf-8")
            with self.assertRaises(content.ContentError):
                content.load_bundle(path)

    def test_duplicate_json_keys_and_nan_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            for raw in ('{"id":"a","id":"b"}', '{"mean":NaN}', '{"mean":1e999}'):
                path.write_text(raw, encoding="utf-8")
                with self.assertRaises(content.ContentError):
                    content.read_json(path)

    def test_unlisted_asset_rejected(self):
        import shutil

        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            shutil.copytree(content.ROOT / "schemas", target / "schemas")
            shutil.copytree(content.ROOT / "content", target / "content")
            (target / "content/ingredients/forgotten.json").write_text(
                "{}", encoding="utf-8"
            )
            with self.assertRaises(content.ContentError):
                content.load_package(target)

    def test_generated_catalogue_matches_sources(self):
        expected = content.render_catalogue(
            self.manifest, self.ingredients, self.interactions
        )
        actual = (content.ROOT / "docs/03-ingredients-and-rules.md").read_text(
            encoding="utf-8"
        )
        self.assertEqual(expected, actual)


if __name__ == "__main__":
    unittest.main()
