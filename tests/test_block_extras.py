"""Specialized drafts preserve unedited blocks, stacks, residents and pages."""

import unittest

from fixtures.extra_cases import extra_cases
from heaton_voxel.blocks import BlockState
from heaton_voxel.nbt import NBTError, TagInt, TagLong, encode
from heaton_voxel.snbt import parse_snbt
from heaton_voxel.world.block_details import BlockDetails, DetailRow


def read(block, data="{}", version=5136):
    return BlockDetails.read(BlockState.parse("minecraft:" + block), parse_snbt(data), version)


class ExtraTests(unittest.TestCase):
    def test_no_op_and_repeated_build(self):
        for state, tag, changes in extra_cases():
            with self.subTest(block=str(state)):
                before = encode(tag)
                draft = BlockDetails.read(state, tag, 5136)
                same, original = draft.build()
                self.assertEqual((state, before), (same, encode(original)))
                draft.fields.update(changes)
                new, updated = draft.build()
                again, second = draft.build()
                self.assertEqual((new, encode(updated)), (again, encode(second)))
                self.assertEqual(encode(tag), before)
                reread = BlockDetails.read(new, updated, 5136)
                for k, v in changes.items():
                    self.assertEqual(reread.fields[k], v)

    def test_book_styled_and_filtered_pages(self):
        state, tag, _ = extra_cases()[0]
        draft = BlockDetails.read(state, tag, 5136)
        self.assertEqual([p.value for p in draft.rows], ["Day 1", "Day 2"])
        draft.rows[0].value = "A new first page"
        draft.rows.append(DetailRow("page", "Three"))
        draft.fields["open_page"] = "3"
        changed, result = draft.build()
        self.assertEqual(changed, state)
        self.assertEqual(result["Page"], 2)
        old = tag["Book"]["components"]["minecraft:written_book_content"]
        content = result["Book"]["components"]["minecraft:written_book_content"]
        self.assertEqual(content["title"], old["title"])
        self.assertEqual(content["pages"][0], {"raw": "A new first page"})
        self.assertEqual(content["pages"][1], old["pages"][1])
        self.assertEqual(content["pages"][2], {"raw": "Three"})

        state, tag, _ = extra_cases()[1]
        draft = BlockDetails.read(state, tag, 5136)
        draft.rows[0].value = "Changed"
        _, item = draft.build()
        self.assertEqual(item["components"]["minecraft:written_book_content"]["pages"][0],
                         {"raw": "Changed"})

    def test_unqualified_components_keep_spelling_and_untouched_filters(self):
        for kind in ("written_book", "writable_book"):
            key = kind + "_content"
            draft = read(kind, "{id:" + kind + ",count:1,components:{" + key +
                         ':{pages:[{raw:"Keep",filtered:"Hidden"},{raw:"Old"}]}}}')
            draft.rows[1].value = "New"
            _, item = draft.build()
            self.assertEqual(list(item["components"]), [key])
            self.assertEqual(item["components"][key]["pages"],
                             [{"raw": "Keep", "filtered": "Hidden"}, {"raw": "New"}])
        with self.assertRaises(NBTError):
            read("written_book", '{id:written_book,components:{written_book_content:{},'
                 '"minecraft:written_book_content":{}}}')

    def test_add_and_remove_lectern_book(self):
        draft = read("lectern[has_book=false,facing=east]")
        draft.fields.update(book="minecraft:written_book", title="Letters", author="Ada")
        draft.rows.append(DetailRow("page", "Hello"))
        state, tag = draft.build()
        self.assertEqual(state.properties, {"has_book": "true", "facing": "east"})
        self.assertEqual(tag["Book"]["count"], 1)
        self.assertEqual(tag["Page"], 0)
        draft = BlockDetails.read(state, tag, 5136)
        draft.fields["book"] = ""
        empty, removed = draft.build()
        self.assertEqual(empty.properties, {"has_book": "false", "facing": "east"})
        self.assertEqual(removed, {})

    def test_writable_book_preserves_other_components_and_stack(self):
        draft = read("writable_book", '{id:"minecraft:writable_book",count:1,Slot:3b,components:{other:11b}}')
        draft.rows.append(DetailRow("page", "Diary"))
        _, stack = draft.build()
        self.assertEqual(stack["Slot"], 3)
        self.assertEqual(stack["components"]["other"], 11)
        self.assertEqual(stack["components"]["minecraft:writable_book_content"]["pages"], [{"raw": "Diary"}])
        draft.rows[0].value = "x" * 1025
        with self.assertRaises(NBTError):
            draft.build()

    def test_pot_version_transition_and_contents(self):
        draft = read("decorated_pot", '{sherds:["minecraft:brick","minecraft:brick",'
                     '"minecraft:brick","minecraft:heart_pottery_sherd"]}', 4995)
        self.assertEqual(draft.fields["front"], "minecraft:heart_pottery_sherd")
        draft.fields["right"] = "minecraft:flow_pottery_sherd"
        self.assertEqual(draft.build()[1]["sherds"][2], "minecraft:flow_pottery_sherd")
        state, tag, updates = extra_cases()[2]
        draft = BlockDetails.read(state, tag, 4996)
        draft.fields.update(updates)
        new = draft.build()[1]
        self.assertEqual(new["sherds"]["front"], tag["sherds"]["front"])
        self.assertEqual(new["sherds"]["back"], "minecraft:flow_pottery_sherd")
        self.assertEqual(new["item"], tag["item"])
        draft.fields["front"] = "minecraft:brick"
        self.assertNotIn("front", draft.build()[1]["sherds"])

    def test_record_and_playback(self):
        state, tag, updates = extra_cases()[3]
        draft = BlockDetails.read(state, tag, 5136)
        draft.fields.update(updates)
        changed, data = draft.build()
        self.assertEqual(changed.properties["has_record"], "true")
        self.assertEqual(data, {"RecordItem": {"id": "minecraft:music_disc_cat", "count": 1}})
        draft = BlockDetails.read(changed, data, 5136)
        draft.fields["record"] = ""
        self.assertEqual(draft.build(), (state, {}))

    def test_bee_count_keeps_occupants(self):
        state, tag, updates = extra_cases()[4]
        draft = BlockDetails.read(state, tag, 5136)
        draft.fields.update(updates)
        changed, hive = draft.build()
        self.assertEqual(changed.properties, {"facing": "east", "honey_level": "4"})
        self.assertEqual(hive["bees"][0], tag["bees"][0])
        self.assertEqual(hive["bees"][2], {"entity_data": {"id": "minecraft:bee"},
                                            "min_ticks_in_hive": 600, "ticks_in_hive": 0})

    def test_structure_enums_and_seed(self):
        state, tag, updates = extra_cases()[5]
        draft = BlockDetails.read(state, tag, 5136)
        draft.fields.update(updates)
        changed, data = draft.build()
        self.assertEqual(changed.properties, {"mode": "save"})
        self.assertEqual(data["mode"], "SAVE")
        self.assertEqual(data["rotation"], "CLOCKWISE_90")
        self.assertIsInstance(data["seed"], TagLong)
        self.assertEqual(data["seed"], 4294967297)
        self.assertIsInstance(data["sizeY"], TagInt)
        self.assertEqual(data["powered"], 1)

    def test_refusals(self):
        for block, key, value in (
                ("structure_block", "name", "foo:../escape"),
                ("structure_block", "posX", "-49"),
                ("structure_block", "sizeZ", "49"),
                ("structure_block", "integrity", "NaN"),
                ("structure_block", "seed", "9223372036854775808"),
                ("structure_block", "mirror", "vertical"),
                ("decorated_pot", "back", "minecraft:stone"),
                ("jukebox", "record", "minecraft:stone"),
                ("jukebox", "record", "minecraft:music_disc_flurry"),
                ("beehive", "honey", "6"), ("bee_nest", "bees", "4")):
            with self.subTest(field=key):
                draft = read(block, version=4903)
                draft.fields[key] = value
                with self.assertRaises(NBTError):
                    draft.build()
