"""Small in-memory asset trees exercise the compatibility report without a game."""

import json
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

from tools.minecraft_models import audit_models


class ModelAuditTests(unittest.TestCase):
    def setUp(self):
        self.files = {
            "blockstates/test": {"variants": {"": {"model": "block/test"}}},
            "models/block/test": {
                "parent": "minecraft:block/template",
                "textures": {"side": {"sprite": "block/alias", "force_translucent": True}},
            },
            "models/block/template": {
                "textures": {"particle": "#side", "side": "block/replaced"},
                "elements": [{"faces": {"east": {"texture": "side"},
                                        "west": {"texture": "#particle"}}}],
            },
            "items/test": {"model": {"type": "minecraft:model", "model": "item/test"}},
            "models/item/test": {"parent": "builtin/generated", "textures": {"layer0": "item/icon"}},
            "atlases/blocks": {"sources": [
                {"type": "minecraft:single", "resource": "entity/source", "sprite": "block/alias"}]},
            "atlases/items": {"sources": [
                {"type": "directory", "source": "icons", "prefix": "item/"}]},
            "textures/entity/source.png": b"",
            "textures/icons/icon.png": b"",
        }

    def audit(self, **registries):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "client.jar"
            with ZipFile(path, "w") as jar:
                for name, contents in self.files.items():
                    if not isinstance(contents, bytes):
                        name += ".json"
                        contents = json.dumps(contents)
                    jar.writestr("assets/minecraft/" + name, contents)
            return audit_models(path, **registries)

    def test_missing_roots_use_registry_ids(self):
        got = self.audit(block_ids=["minecraft:test", "missing"], item_ids=["other:missing"])
        self.assertEqual(got["definitions"], [
            "Missing assets/minecraft/blockstates/missing.json",
            "Missing assets/other/items/missing.json",
        ])

    def test_template_overrides_single_sprite_and_directory_prefix(self):
        self.assertEqual(self.audit(), {"models": [], "textures": [], "definitions": []})
        del self.files["textures/entity/source.png"]
        self.assertEqual(self.audit()["textures"], ["minecraft:block/test -> minecraft:block/alias"])

    def test_bad_parents_and_weighted_multipart_choices(self):
        self.files["blockstates/test"] = {"multipart": [
            {"apply": [{"model": "block/test"}, {"model": "custom:absent"}]},
            {"apply": {"model": "block/broken"}},
        ]}
        self.files["models/block/template"]["parent"] = "block/test"
        self.files["models/block/broken"] = {"parent": "block/absent"}
        self.assertEqual(self.audit()["models"], [
            "assets/minecraft/blockstates/test.json -> custom:absent",
            "assets/minecraft/models/block/broken.json -> minecraft:block/absent (missing parent)",
            "assets/minecraft/models/block/template.json -> minecraft:block/test (parent cycle)",
        ])

    def test_dispatch_branches_and_special_base(self):
        self.files["items/test"]["model"] = {
            "type": "select", "cases": [{"model": {"type": "special", "base": "item/test",
                                                     "model": {"type": "chest", "texture": "normal"}}}],
            "fallback": {"type": "composite", "models": [
                {"type": "bundle/selected_item"},
                {"type": "condition", "on_true": {"type": "empty"}, "on_false": {
                    "type": "range_dispatch",
                    "entries": [{"model": {"type": "model", "model": "item/missing"}}],
                }},
            ]},
        }
        self.assertEqual(self.audit(), {
            "definitions": [], "textures": [],
            "models": ["assets/minecraft/items/test.json -> minecraft:item/missing"],
        })

    def test_missing_face_binding_and_texture_cycle(self):
        self.files["models/block/test"]["textures"]["side"] = "#particle"
        self.files["models/block/template"]["elements"][0]["faces"]["up"] = {"texture": "#absent"}
        self.assertEqual(self.audit()["textures"], [
            "minecraft:block/test -> #absent",
            "minecraft:block/test -> #particle",
            "minecraft:block/test -> #side",
        ])

    def test_generated_trim_requires_base_sprite_and_palette_inputs(self):
        self.files["models/item/test"]["textures"]["layer1"] = "trims/boots_gold"
        self.files["atlases/items"]["sources"].append({
            "type": "minecraft:paletted_permutations", "palette_key": "minecraft:base",
            "textures": ["trims/boots"], "permutations": {"gold": "trim/gold"},
        })
        self.files["textures/trims/boots.png"] = b""
        self.files["textures/palettes/base.png"] = b""
        self.assertEqual(self.audit()["textures"], ["minecraft:item/test -> minecraft:trims/boots_gold"])
        for path in ("textures/palettes/trim/gold.png", "textures/trim/gold.png"):
            self.files[path] = b""
            self.assertFalse(self.audit()["textures"])
            del self.files[path]

    def test_unknown_shapes_and_bad_json_are_visible(self):
        self.files["atlases/items"]["sources"].insert(0, {"type": "unknown"})
        self.files["items/new"] = {"model": {"type": "minecraft:unknown"}}
        self.files["blockstates/new.json"] = b"not json"
        got = self.audit()
        self.assertEqual(len(got["definitions"]), 3)
        for word in ("unrecognized atlas source", "unrecognized item model type",
                     "blockstates/new.json"):
            self.assertIn(word, str(got["definitions"]))
        self.assertFalse(got["textures"])
