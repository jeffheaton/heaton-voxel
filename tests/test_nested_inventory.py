"""Editing a container item replaces only that stack's inventory payload."""

import unittest

from heaton_voxel import NBTError, NestedInventory, parse_snbt
from heaton_voxel.nbt import TagByte, TagInt, encode


MODERN = 5136
LEGACY = 3817


def max_stack_size(item_id):
    return {
        "minecraft:apple": 64, "minecraft:stone": 64, "minecraft:ender_pearl": 16,
        "minecraft:bundle": 1, "minecraft:bee_nest": 64, "minecraft:shulker_box": 1,
    }[item_id]


class NestedInventoryTests(unittest.TestCase):
    def test_modern_shulker_keeps_sparse_slots_and_unrelated_data(self):
        stack = parse_snbt("""{id:'minecraft:blue_shulker_box',count:1,components:{
            'minecraft:custom_data':{owner:[I;1,2,3,4]},
            'minecraft:container':[
                {slot:26,item:{id:bow,components:{damage:7}}},
                {slot:2,item:{id:apple,count:3}},
                {slot:7,item:{id:stone}}]}}""")
        original = encode(stack)
        self.assertTrue(NestedInventory.can_open(stack, MODERN))
        before = NestedInventory.read(stack, MODERN)
        self.assertEqual(before.capacity, 27)
        self.assertFalse(before.is_bundle)
        self.assertEqual(set(before.slots), {2, 7, 26})
        self.assertEqual(encode(before.with_contents(before.copy())), original)
        draft = before.copy()
        draft.slots[26]["components"]["damage"] = TagInt(8)
        draft.slots[0] = draft.slots.pop(7)
        result = before.with_contents(draft)
        self.assertEqual(before.slots[26]["components"]["damage"], 7)
        rows = {row["slot"]: row for row in result["components"]["minecraft:container"]}
        self.assertEqual(set(rows), {0, 2, 26})
        self.assertIsInstance(rows[0]["slot"], TagInt)
        self.assertEqual(encode(rows[2]), encode(stack["components"]["minecraft:container"][1]))
        self.assertEqual(NestedInventory.read(result, MODERN).slots, draft.slots)
        draft.slots[26]["components"].clear()
        self.assertEqual(rows[26]["item"]["components"]["damage"], 8)
        result["components"]["minecraft:custom_data"]["owner"][1] = 99
        self.assertEqual(encode(stack), original)

    def test_compose_changes_inside_a_stack_of_chests(self):
        stack = parse_snbt("""{id:'minecraft:chest',count:12,components:{
            'minecraft:container':[{slot:9,item:{id:'minecraft:shulker_box'}}]}}""")
        outer = NestedInventory.read(stack, MODERN)
        child = NestedInventory.read(outer.slots[9], MODERN)
        inside = child.copy()
        inside.slots[25] = parse_snbt("{id:apple,count:8}")
        draft = outer.copy()
        draft.slots[9] = child.with_contents(inside)
        result = outer.with_contents(draft)
        self.assertEqual(result["count"], 12)
        self.assertNotIn("components", outer.slots[9])
        reopened = NestedInventory.read(result, MODERN)
        self.assertEqual(NestedInventory.read(reopened.slots[9], MODERN).slots, inside.slots)
        self.assertFalse(NestedInventory.can_open(inside.slots[25], MODERN))

    def test_invalid_edits_leave_the_parent_untouched(self):
        stack = parse_snbt("{id:'minecraft:shulker_box'}")
        original = encode(stack)
        before = NestedInventory.read(stack, MODERN)
        self.assertFalse(before.accepts(0, "minecraft:orange_shulker_box"))
        for slot, item in [(-1, "{id:stone}"), (27, "{id:stone}"),
                           (0, "{id:apple,count:0}"), (1, "{id:apple,Count:2b}"),
                           (3, "{id:'minecraft:orange_shulker_box'}")]:
            with self.subTest(slot=slot, item=item):
                draft = before.copy()
                draft.slots[4] = parse_snbt("{id:diamond}")
                draft.slots[slot] = parse_snbt(item)
                with self.assertRaises(NBTError):
                    before.with_contents(draft)
                self.assertEqual(encode(stack), original)

    def test_duplicate_slots_and_malformed_payloads_cannot_be_overwritten(self):
        for payload in ("[{slot:4,item:{id:stone}},{slot:4,item:{id:bread}}]",
                        "[{item:{id:apple}}]", "[{slot:4,item:2}]", "[1]", "{}"):
            with self.subTest(payload=payload):
                stack = parse_snbt("{id:barrel,components:{'minecraft:container':" + payload + "}}")
                original = encode(stack)
                with self.assertRaises(NBTError):
                    before = NestedInventory.read(stack, MODERN)
                    draft = before.copy()
                    draft.slots[4] = parse_snbt("{id:diamond}")
                    before.with_contents(draft)
                self.assertEqual(encode(stack), original)

    def test_loot_is_read_only_in_both_formats(self):
        for version, text in [
            (MODERN, """{id:'minecraft:chest',components:{'minecraft:container_loot':{
                loot_table:'minecraft:chests/simple_dungeon',seed:42L}}}"""),
            (LEGACY, """{id:'minecraft:chest',Count:1b,tag:{BlockEntityTag:{
                id:'minecraft:chest',LootTable:'minecraft:chests/simple_dungeon',LootTableSeed:42L}}}"""),
        ]:
            with self.subTest(version=version):
                stack = parse_snbt(text)
                original = encode(stack)
                before = NestedInventory.read(stack, version)
                self.assertTrue(before.read_only_reason)
                draft = before.copy()
                draft.slots[0] = parse_snbt("{id:apple,count:1}" if version == MODERN else "{id:apple,Count:1b}")
                with self.assertRaises(NBTError):
                    before.with_contents(draft)
                self.assertEqual(encode(stack), original)

    def test_legacy_shulker_uses_block_entity_items(self):
        stack = parse_snbt("""{id:'minecraft:shulker_box',Count:1b,tag:{
            display:{Name:'Supplies'},BlockEntityTag:{id:'minecraft:shulker_box',other:7s,
            Items:[{Slot:23b,id:bow,Count:1b,tag:{Damage:5}}]}}}""")
        before = NestedInventory.read(stack, LEGACY)
        draft = before.copy()
        draft.slots[0] = draft.slots.pop(23)
        result = before.with_contents(draft)
        self.assertNotIn("components", result)
        self.assertEqual(result["tag"]["display"]["Name"], "Supplies")
        data = result["tag"]["BlockEntityTag"]
        self.assertEqual(data["other"], 7)
        item, = data["Items"]
        self.assertIsInstance(item["Slot"], TagByte)
        self.assertEqual(item["Slot"], 0)
        self.assertIsInstance(item["Count"], TagByte)
        self.assertEqual(item["tag"]["Damage"], 5)

    def test_minecart_item_uses_entity_data(self):
        stack = parse_snbt("""{id:'minecraft:chest_minecart',components:{
            'minecraft:entity_data':{id:'minecraft:chest_minecart',CustomName:'Cart',
            Items:[{Slot:10b,id:apple,count:2}]}}}""")
        before = NestedInventory.read(stack, MODERN)
        self.assertEqual(before.capacity, 27)
        draft = before.copy()
        draft.slots[26] = draft.slots.pop(10)
        result = before.with_contents(draft)
        self.assertNotIn("minecraft:container", result["components"])
        data = result["components"]["minecraft:entity_data"]
        self.assertEqual(data["CustomName"], "Cart")
        item, = data["Items"]
        self.assertIsInstance(item["Slot"], TagByte)
        self.assertEqual(item["Slot"], 26)
        self.assertEqual(NestedInventory.read(result, MODERN).slots, draft.slots)

    def test_vehicle_item_uses_the_storage_version_and_checks_capacity(self):
        for version, wood, expected in [(4066, "dark_oak_chest_boat", "dark_oak"),
                                         (4066, "bamboo_chest_raft", "bamboo"),
                                         (4067, "oak_chest_boat", None)]:
            stack = parse_snbt("{id:'minecraft:" + wood + "'}")
            before = NestedInventory.read(stack, version)
            draft = before.copy()
            draft.slots[26] = parse_snbt("{id:torch}")
            result = before.with_contents(draft)
            data = result["components"]["minecraft:entity_data"]
            self.assertEqual(data["id"], "minecraft:chest_boat" if expected else stack["id"])
            self.assertEqual(data.get("Type"), expected)
            self.assertEqual(NestedInventory.read(result, version).slots, draft.slots)
        bad = parse_snbt("{id:chest_minecart,components:{entity_data:{id:hopper_minecart}}}")
        with self.assertRaisesRegex(NBTError, "capacity"):
            NestedInventory.read(bad, MODERN)

    def test_bundle_honors_removed_components(self):
        for item in ("{id:apple,components:{'!minecraft:max_stack_size':{}}}",
                     "{id:bundle,components:{'!bundle_contents':{}}}"):
            before = NestedInventory.read(parse_snbt("{id:bundle}"), MODERN)
            draft = before.copy()
            draft.slots[1] = parse_snbt(item)
            self.assertEqual(draft.bundle_weight(max_stack_size), 1)
            draft.slots[2] = parse_snbt("{id:stone}")
            with self.assertRaisesRegex(NBTError, "too full"):
                before.with_contents(draft, max_stack_size=max_stack_size)

    def test_bundle_weight_and_dense_compaction(self):
        stack = parse_snbt("""{id:'minecraft:blue_bundle',components:{
            'minecraft:bundle_contents':[{id:apple,count:16},{id:stone,count:8},
            {id:ender_pearl,count:8}]}}""")
        before = NestedInventory.read(stack, MODERN)
        self.assertTrue(before.is_bundle)
        self.assertAlmostEqual(before.bundle_weight(max_stack_size), 7 / 8)
        self.assertFalse(before.accepts(1, "minecraft:shulker_box"))
        draft = before.copy()
        del draft.slots[1]
        draft.slots[2]["count"] = TagInt(12)
        result = before.with_contents(draft, max_stack_size=max_stack_size)
        items = result["components"]["minecraft:bundle_contents"]
        self.assertEqual([item["id"] for item in items], ["apple", "ender_pearl"])
        self.assertTrue(all("Slot" not in item and "slot" not in item for item in items))
        self.assertEqual(NestedInventory.read(result, MODERN).bundle_weight(max_stack_size), 1)
        for item in ("{id:ender_pearl,count:13}", "{id:'minecraft:shulker_box'}"):
            with self.subTest(item=item):
                draft.slots[2] = parse_snbt(item)
                with self.assertRaises(NBTError):
                    before.with_contents(draft, max_stack_size=max_stack_size)

    def test_bundle_weight_accounts_for_nested_contents_bees_and_custom_limits(self):
        for item, weight in [
            ("{id:bundle,components:{'minecraft:bundle_contents':[{id:apple,count:8}]}}", 3 / 16),
            ("{id:bee_nest,components:{'minecraft:bees':[{ticks_in_hive:1}]}}", 1),
            ("{id:stone,count:2,components:{'minecraft:max_stack_size':8}}", 1 / 4),
        ]:
            with self.subTest(item=item):
                stack = parse_snbt("{id:bundle,components:{'minecraft:bundle_contents':[" + item + "]}}")
                self.assertAlmostEqual(NestedInventory.read(stack, MODERN).bundle_weight(max_stack_size), weight)

    def test_legacy_bundle_is_an_ordered_list_in_the_item_tag(self):
        stack = parse_snbt("""{id:'minecraft:bundle',Count:1b,tag:{
            Items:[{id:apple,Count:3b},{id:stone,Count:2b}],other:7}}""")
        before = NestedInventory.read(stack, LEGACY)
        draft = before.copy()
        del draft.slots[0]
        result = before.with_contents(draft, max_stack_size=max_stack_size)
        self.assertEqual(encode(result), encode(parse_snbt(
            "{id:'minecraft:bundle',Count:1b,tag:{Items:[{id:stone,Count:2b}],other:7}}")))
