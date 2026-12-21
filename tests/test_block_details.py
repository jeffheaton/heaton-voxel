"""Structured edits preserve data that the form does not own."""
import unittest

from heaton_voxel.blocks import BlockState
from heaton_voxel.nbt import NBTError, TagShort, encode
from heaton_voxel.snbt import parse_snbt
from heaton_voxel.world import BlockDetails, DetailRow


def draft(name, tag="{}", levels=0):
    return BlockDetails.read(BlockState.parse("minecraft:" + name), parse_snbt(tag), 5136, levels)


class DetailTests(unittest.TestCase):
    def test_sign(self):
        before = parse_snbt('{id:"minecraft:sign",front_text:{messages:[{text:"one",bold:1b},'
                            '{text:"two",italic:1b},{text:"three"},{text:"four"}],'
                            'filtered_messages:["1","2","3","4"]},other:23L}')
        snapshot = encode(before)
        d = BlockDetails.read(BlockState("minecraft:oak_sign"), before, 5136)
        self.assertEqual(encode(d.build()[1]), snapshot)
        d.fields.update(front1="town", front_color="red", back_glow="true", waxed="true")
        after = d.build()[1]
        self.assertEqual(encode(before), snapshot)
        self.assertEqual(after["front_text"]["messages"][1], {"text": "town", "italic": 1})
        self.assertEqual(after["front_text"]["filtered_messages"], ["1", "town", "3", "4"])
        self.assertEqual(after["back_text"]["messages"], [""] * 4)
        self.assertEqual(after["other"], 23)
        self.assertEqual(after["is_waxed"], 1)

    def test_banner_and_shield(self):
        d = draft("white_wall_banner[facing=north]", '{patterns:[{color:"red",pattern:"minecraft:cross",unknown:42}]}')
        d.fields["base"] = "light_blue"
        d.rows.insert(0, DetailRow("minecraft:bricks", "pink"))
        state, tag = d.build()
        self.assertEqual(str(state), "minecraft:light_blue_wall_banner[facing=north]")
        self.assertEqual(tag["patterns"][1]["unknown"], 42)
        d = draft("shield", '{id:"minecraft:shield",count:1,components:{"minecraft:damage":12}}')
        d.fields["base"] = "gray"
        d.rows.append(DetailRow("minecraft:border", "black"))
        self.assertEqual(d.build()[1]["components"]["minecraft:damage"], 12)
        d.rows *= 7
        with self.assertRaises(NBTError):
            d.build()

    def test_empty_spawner(self):
        d = draft("spawner")
        self.assertEqual(d.fields["entity"], "")
        d.fields["count"] = "2"
        self.assertNotIn("SpawnData", d.build()[1])
        d.fields["entity"] = "minecraft:pig"
        self.assertEqual(d.build()[1]["SpawnData"]["entity"]["id"], "minecraft:pig")

    def test_weighted_spawner(self):
        d = draft("spawner", '{SpawnData:{entity:{id:"minecraft:cow",Health:7f}},'
                  'SpawnPotentials:[{data:{entity:{id:"minecraft:pig"},custom_spawn_rules:{}},weight:1}]}')
        d.fields.update(entity="minecraft:chicken", delay="-1", count="3")
        d.rows[0].value = "5"
        d.rows.append(DetailRow("minecraft:sheep", "2"))
        result = d.build()[1]
        self.assertIsInstance(result["SpawnCount"], TagShort)
        self.assertEqual(result["SpawnData"]["entity"]["Health"], 7)
        self.assertIn("custom_spawn_rules", result["SpawnPotentials"][0]["data"])
        self.assertEqual(result["SpawnPotentials"][1]["weight"], 2)
        for key, value in (("min_delay", "900"), ("count", "-1"), ("range", "32768")):
            old = d.fields[key]
            d.fields[key] = value
            with self.assertRaises(NBTError):
                d.build()
            d.fields[key] = old
        d.rows[1].value = "0"
        with self.assertRaises(NBTError):
            d.build()

    def test_command_mode_preserves_position_and_output(self):
        d = draft("command_block[facing=north]", '{LastOutput:{text:"ok"},x:12}')
        d.fields.update(command="say hello", mode="chain", conditional="true", auto="true")
        state, tag = d.build()
        self.assertEqual(state.name, "minecraft:chain_command_block")
        self.assertEqual(state.properties["facing"], "north")
        self.assertEqual((tag["auto"], tag["Command"], tag["x"]), (1, "say hello", 12))
        self.assertEqual(tag["LastOutput"], {"text": "ok"})

    def test_beacon(self):
        d = draft("beacon", levels=2)
        d.fields.update(primary="minecraft:strength")
        with self.assertRaises(NBTError):
            d.build()
        d.fields.update(primary="minecraft:resistance", secondary="minecraft:regeneration")
        with self.assertRaises(NBTError):
            d.build()
        d = draft("beacon", levels=4)
        d.fields.update(primary="minecraft:strength", secondary="minecraft:strength", name="Home")
        self.assertEqual(d.build()[1]["secondary_effect"], "minecraft:strength")
