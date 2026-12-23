"""Offline release report tests. No installed client or network required."""

from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import fixtures
from heaton_voxel import compatibility
from heaton_voxel.craft import biomes, block_registry, item_registry
from tools import check_minecraft_version as report


class VersionReportTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.client = self.folder / "client.jar"
        self.info = dict(id=compatibility.LATEST_GAME_VERSION,
                         world_version=compatibility.LATEST_DATA_VERSION,
                         series_id="main", stable=True)

    def test_biome_ids_and_freezing_come_from_the_requested_client(self):
        with ZipFile(self.client, "w") as jar:
            for key, data in [
                ("new/valley", {"temperature": 0.15}),
                ("meadow", {"temperature": 0.14}),
                ("ocean", {"temperature": 0.5, "temperature_modifier": "frozen"}),
            ]:
                jar.writestr(f"data/minecraft/worldgen/biome/{key}.json", json.dumps(data))
        self.assertEqual(biomes.client_biomes(self.client), {
            "minecraft:new/valley": False, "minecraft:meadow": True, "minecraft:ocean": True})
        with ZipFile(self.client, "a") as jar:
            jar.writestr("data/minecraft/worldgen/biome/invalid.json", "{}")
        with self.assertRaisesRegex(ValueError, "unknown temperature"):
            biomes.client_biomes(self.client)

    def test_compares_values_even_if_counts_match(self):
        before = {"kept": {"half": ["upper"]}, "gone": {}}
        after = {"kept": {"half": ["lower", "upper"]}, "new": {}}
        delta = report.difference(before, after)
        self.assertEqual(delta["added"], ["new"])
        self.assertEqual(delta["removed"], ["gone"])
        self.assertEqual(delta["changed"], {"kept": {"before": before["kept"], "after": after["kept"]}})
        self.assertEqual(report.difference(before, after, values_only=True), {"changed": delta["changed"]})

    def test_target_is_more_than_a_version_number(self):
        self.assertTrue(report.covered(self.info))
        for changes in [dict(id="future"), dict(world_version=self.info["world_version"] + 1),
                        dict(series_id="experiment"), dict(stable=False)]:
            self.assertFalse(report.covered({**self.info, **changes}))
        with patch.object(item_registry, "DATA_VERSION", 123):
            with self.assertRaisesRegex(ValueError, "item_registry"):
                report.registry_versions()
        with self.assertRaisesRegex(ValueError, "Invalid client"):
            report.inspect("../elsewhere")

    def test_incomplete_report_is_not_an_empty_registry(self):
        with patch.object(report.items, "read_reports", return_value=report.items.Reports({}, {}, {})):
            with self.assertRaisesRegex(ValueError, "minecraft:block"):
                report.load_reports(self.folder, self.info["id"])

    def _compare(self, *, change_tables=False, change_craft=False):
        # Reconstruct a report from public registry values so only the requested
        # changes differ. Exercise both the strict gate and the action list.
        blocks = {}
        for name in block_registry.BLOCK_IDS:
            props = block_registry.properties_of(name)
            defaults = report.block_defaults.default_properties(name)
            blocks[name] = {"properties": props, "states": [{"default": True, "properties": defaults}]}
        ids = {kind: set(item_registry.ids(kind)) for kind in item_registry.KINDS}
        ids["block"] = set(blocks)
        stacks = {name: item_registry.max_stack_size(name) for name in ids["item"]}
        climates = {name: biomes.freezes(name) for name in biomes.BIOME_COLORS}
        tags = fixtures.block_tags()
        if change_tables:
            name = "minecraft:grass_block"
            blocks[name]["properties"]["snowy"] = ("true", "false", "maybe")
            blocks[name]["states"][0]["properties"]["snowy"] = "true"
            ids["entity"].add("minecraft:new_mob")
            ids["item"].add("minecraft:new_item")
            stacks["minecraft:torch"] = 3
            climates["minecraft:new_biome"] = True
        if change_craft:
            tags["logs"] = frozenset()
        with ZipFile(self.client, "w"):
            pass
        with (patch.object(report, "load_reports", return_value=(blocks, ids, stacks, "minecraft:air")),
              patch.object(report.biomes, "client_biomes", return_value=climates),
              patch.object(report, "read_tags", return_value=tags),
              patch.object(report, "read_dimension_types", return_value=fixtures.dimension_types()),
              patch.object(report, "audit_models", return_value={})):
            return report.compare(self.info, self.client, self.folder)

    def test_dappled_forest_style_gap_is_a_release_failure(self):
        result = self._compare(change_tables=True)
        self.assertFalse(result["matches_editor"])
        rows = {r["category"]: r["changes"] for r in result["checks"] if r["changes"]}
        self.assertEqual(set(rows), {"Block properties", "Block defaults", "Entity types",
                                     "Items", "Stack sizes", "Biomes", "Freezing biomes"})
        self.assertEqual(rows["Biomes"]["added"], ["minecraft:new_biome"])
        self.assertIn("regenerate the Unity palette", report.format_report(result))
        with patch.object(report, "inspect", return_value=result), redirect_stdout(StringIO()) as text:
            self.assertEqual(report.main(["--version", self.info["id"], "--strict", "--json"]), 1)
            self.assertEqual(json.loads(text.getvalue()), result)

    def test_python_only_drift_is_visible_but_does_not_block_the_editor(self):
        result = self._compare(change_craft=True)
        self.assertTrue(result["matches_editor"])
        self.assertEqual([(r["scope"], r["category"]) for r in result["checks"] if r["changes"]],
                         [("craft", "Construction tags")])
        self.info["id"] = "future"
        result = self._compare()
        self.assertFalse(result["matches_editor"])
        self.assertTrue(all("unverified" in v for v in result["storage"].values()))


if __name__ == "__main__":
    unittest.main()
