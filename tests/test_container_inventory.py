"""World container edits preserve sparse item lists and both halves of a chest."""

from heaton_voxel.nbt import (
    NBTError, TAG_COMPOUND, TagByte, TagCompound, TagInt, TagList, TagShort, TagString, encode,
)
from heaton_voxel.snbt import parse_snbt
from heaton_voxel.world import MinecraftSave, OVERWORLD, ReadOnlySave
from tests.test_world import DATA_VERSION, SaveBase


class ContainerInventoryTests(SaveBase):
    CHUNKS = [(-1, 0), (0, 0)]
    # For a north-facing chest the right half is east of the left half.
    # These two halves share neither a chunk nor a region file.
    RIGHT = (0, 70, 0)
    LEFT = (-1, 70, 0)

    def data(self, at, save=None):
        x, _, z = at
        return (save or self.save).dimension().chunk(x >> 4, z >> 4).data

    def place(self, at, state, fields="{}", entity=None):
        self.assertTrue(self.save.set_block(*at, "minecraft:" + state))
        tag = parse_snbt(fields)
        tag["id"] = TagString("minecraft:" + (entity or state.split("[")[0]))
        for key, value in zip("xyz", at):
            tag[key] = TagInt(value)
        self.data(at).setdefault("block_entities", TagList(element_type=TAG_COMPOUND)).append(tag)
        return tag

    def pair(self):
        self.place(self.RIGHT, "chest[type=right,facing=north]",
                   "{Items:[{Slot:26b,id:apple,count:3}]}")
        self.place(self.LEFT, "chest[type=left,facing=north]",
                   "{Items:[{Slot:0b,id:bow,components:{damage:7}}]}")

    def test_supported_blocks_create_the_right_record_only_on_edit(self):
        sizes = {"barrel": 27, "chest": 27, "trapped_chest": 27, "shulker_box": 27,
                 "blue_shulker_box": 27, "hopper": 5, "dropper": 9, "dispenser": 9,
                 "furnace": 3, "smoker": 3, "blast_furnace": 3, "brewing_stand": 5,
                 "crafter": 9}
        for x, (name, size) in enumerate(sizes.items()):
            with self.subTest(name=name):
                at = (x, 70, 0)
                self.assertTrue(self.save.set_block(*at, "minecraft:" + name))
                original = encode(self.data(at))
                before = self.save.container_inventory(*at, dimension=OVERWORLD)
                self.assertEqual(before.block_name, "minecraft:" + name)
                self.assertEqual(before.capacity, size)
                self.assertEqual(before.slots, {})
                self.assertEqual(before.data_version, DATA_VERSION)
                self.assertFalse(self.save.set_container_inventory(before, before.copy()))
                self.assertEqual(encode(self.data(at)), original)
                draft = before.copy()
                draft.slots[size - 1] = parse_snbt("{id:'minecraft:blaze_powder',count:1}")
                self.assertTrue(self.save.set_container_inventory(before, draft))
                record, = (t for t in self.data(at)["block_entities"] if t["x"] == x)
                expected_id = "shulker_box" if name.endswith("shulker_box") else name
                self.assertEqual(record["id"], "minecraft:" + expected_id)
                self.assertEqual(tuple(record[k] for k in "xyz"), at)
                self.assertEqual(record["Items"][0]["Slot"], size - 1)
                self.assertIsInstance(record["Items"][0]["Slot"], TagByte)

    def test_barrel_changes_only_requested_slots(self):
        self.place((1, 70, 0), "hopper", "{TransferCooldown:3,Items:[]}")
        barrel = self.place(self.RIGHT, "barrel", """{
            CustomName:"Supplies",other:[B;7b,-1b],Items:[
                {id:stone,Slot:26b,count:12},{Slot:27b,id:'mod:extra'},
                {id:apple,count:3},{Slot:8b,id:diamond},
                {Slot:4b,id:book,components:{x:[I;2,4]}}]}""")
        expected = TagCompound(self.data(self.RIGHT))
        replacement = TagCompound(barrel)
        replacement["Items"] = parse_snbt("""[
            {id:stone,Slot:26b,count:6},{Slot:27b,id:'mod:extra'},
            {id:apple,count:5},{Slot:4b,id:book,components:{x:[I;2,4]}},
            {Slot:1b,id:torch},{Slot:22b,id:emerald}]""")
        expected["block_entities"] = TagList([expected["block_entities"][0], replacement],
                                            element_type=TAG_COMPOUND)
        wanted = encode(expected)
        before = self.save.container_inventory(*self.RIGHT)
        self.assertEqual(set(before.slots), {0, 4, 8, 26})
        self.assertNotIn("Slot", before.slots[26])
        draft = before.copy()
        draft.slots[26]["count"] = TagInt(6)
        draft.slots[0]["count"] = TagInt(5)
        del draft.slots[8]
        draft.slots[22] = parse_snbt("{id:emerald}")
        draft.slots[1] = parse_snbt("{id:torch}")
        self.assertTrue(self.save.set_container_inventory(before, draft))
        draft.slots[22].clear()
        self.assertEqual(encode(self.data(self.RIGHT)), wanted)
        self.save.save()
        self.assertEqual(encode(self.data(self.RIGHT, MinecraftSave.load(self.dir))), wanted)

    def test_double_chest_has_one_order_and_one_history_entry_across_regions(self):
        self.pair()
        self.save.save()
        before = self.save.container_inventory(*self.LEFT)
        self.assertEqual(before.positions, (self.RIGHT, self.LEFT))
        self.assertEqual(before.capacity, 54)
        self.assertEqual(before.slots, self.save.container_inventory(*self.RIGHT).slots)
        self.assertEqual(before.slots[26]["id"], "apple")
        self.assertEqual(before.slots[27]["id"], "bow")
        draft = before.copy()
        draft.slots[0] = draft.slots.pop(27)
        draft.slots[0]["components"]["damage"] = TagInt(8)
        draft.slots[53] = draft.slots.pop(26)
        self.assertEqual(before.slots[27]["components"]["damage"], 7)
        edit = self.save.begin_edit()
        self.assertTrue(self.save.set_container_inventory(before, draft))
        edit.complete()
        self.assertEqual(len(edit.paths), 2)
        self.assertEqual(self.save.save(), 2)
        reopened = MinecraftSave.load(self.dir)
        self.assertEqual(reopened.container_inventory(*self.RIGHT).slots, draft.slots)
        for at, slot in ((self.RIGHT, 0), (self.LEFT, 26)):
            items = self.data(at, reopened)["block_entities"][0]["Items"]
            self.assertEqual([item["Slot"] for item in items], [slot])
        edit.undo()
        self.assertEqual(self.save.container_inventory(*self.RIGHT).slots, before.slots)
        edit.redo()
        self.assertEqual(self.save.container_inventory(*self.LEFT).slots, draft.slots)

    def test_both_missing_halves_created_together_in_one_chunk(self):
        right, left = (8, 70, 8), (8, 70, 9)
        for at, side in ((right, "right"), (left, "left")):
            state = f"minecraft:trapped_chest[facing=west,type={side}]"
            self.assertTrue(self.save.set_block(*at, state))
        self.data(right)["block_entities"] = TagList()
        before = self.save.container_inventory(*left)
        self.assertEqual(before.positions, (right, left))
        draft = before.copy()
        draft.slots[0] = parse_snbt("{id:torch}")
        draft.slots[27] = parse_snbt("{id:bread}")
        self.save.set_container_inventory(before, draft)
        self.assertEqual(len(self.data(right)["block_entities"]), 2)
        self.save.save()
        reopened = MinecraftSave.load(self.dir)
        self.assertEqual(reopened.container_inventory(*right).slots, draft.slots)

    def test_stale_or_invalid_second_half_cannot_partially_edit_the_first(self):
        self.pair()
        before = self.save.container_inventory(*self.RIGHT)
        draft = before.copy()
        del draft.slots[26]
        for slot, item in [(-1, "{id:bread}"), (54, "{id:bread}"), (27, "{id:bread,count:0}"),
                           (53, "{id:bread,count:100}"), (28, "{Slot:1b,id:bread}")]:
            with self.subTest(slot=slot, item=item):
                invalid = draft.copy()
                invalid.slots[slot] = parse_snbt(item)
                with self.assertRaises(NBTError):
                    self.save.set_container_inventory(before, invalid)
                self.assertEqual(self.save.container_inventory(*self.RIGHT).slots, before.slots)
        newer = before.copy()
        newer.slots[30] = parse_snbt("{id:torch}")
        self.save.set_container_inventory(before, newer)
        with self.assertRaises(NBTError):
            self.save.set_container_inventory(before, draft)
        self.assertEqual(self.save.container_inventory(*self.LEFT).slots, newer.slots)

    def test_legacy_counts_follow_chunk_data_version(self):
        self.data(self.RIGHT)["DataVersion"] = TagInt(3817)
        self.place(self.RIGHT, "barrel", "{Items:[{Slot:3b,id:bow,Count:1b,tag:{Damage:7}}]}")
        before = self.save.container_inventory(*self.RIGHT)
        self.assertEqual(before.data_version, 3817)
        draft = before.copy()
        draft.slots[0] = parse_snbt("{id:stone,count:4}")
        with self.assertRaises(NBTError):
            self.save.set_container_inventory(before, draft)
        draft.slots[0] = parse_snbt("{id:stone,Count:4b}")
        draft.slots[26] = draft.slots.pop(3)
        self.save.set_container_inventory(before, draft)
        self.save.save()
        stacks = MinecraftSave.load(self.dir).container_inventory(*self.RIGHT).slots
        self.assertIsInstance(stacks[0]["Count"], TagByte)
        self.assertEqual(stacks[26]["tag"]["Damage"], 7)

    def test_loot_table_and_read_only_save_cannot_be_overwritten(self):
        self.place(self.RIGHT, "chest",
                   "{LootTable:'minecraft:chests/simple_dungeon',LootTableSeed:11L,Items:[{id:stale}]}")
        original = encode(self.data(self.RIGHT))
        before = self.save.container_inventory(*self.RIGHT)
        self.assertTrue(before.read_only_reason)
        self.assertEqual(before.slots, {})
        draft = before.copy()
        draft.slots[0] = parse_snbt("{id:diamond}")
        with self.assertRaises(NBTError):
            self.save.set_container_inventory(before, draft)
        self.assertEqual(encode(self.data(self.RIGHT)), original)
        self.place(self.LEFT, "barrel")
        before = self.save.container_inventory(*self.LEFT)
        draft = before.copy()
        draft.slots[0] = parse_snbt("{id:diamond}")
        self.save.read_only = "old layout"
        with self.assertRaises(ReadOnlySave):
            self.save.set_container_inventory(before, draft)

    def test_new_furnace_input_resets_cooking_but_quantity_preserves_progress(self):
        tag = self.place(self.RIGHT, "smoker", "{cooking_time_spent:0s,cooking_total_time:0s}")
        before = self.save.container_inventory(*self.RIGHT)
        draft = before.copy()
        draft.slots[0] = parse_snbt("{id:beef,count:3}")
        self.save.set_container_inventory(before, draft)
        self.assertIsInstance(tag["cooking_total_time"], TagShort)
        self.assertEqual(tag["cooking_total_time"], 100)
        tag["cooking_time_spent"] = TagShort(44)
        before = self.save.container_inventory(*self.RIGHT)
        draft = before.copy()
        draft.slots[0]["count"] = TagInt(4)
        self.save.set_container_inventory(before, draft)
        self.assertEqual(tag["cooking_time_spent"], 44)
        before = self.save.container_inventory(*self.RIGHT)
        draft = before.copy()
        draft.slots[0] = parse_snbt("{id:chicken}")
        self.save.set_container_inventory(before, draft)
        self.assertEqual(tag["cooking_time_spent"], 0)

    def test_ambiguous_or_incompatible_records_are_refused(self):
        self.place(self.RIGHT, "barrel", entity="chest")
        self.place(self.LEFT, "hopper")
        self.place(self.LEFT, "hopper")
        for at in (self.RIGHT, self.LEFT, (1, 70, 0)):
            with self.subTest(at=at), self.assertRaises(NBTError):
                self.save.container_inventory(*at)

    def test_incomplete_or_mismatched_double_chest_is_refused(self):
        self.place(self.RIGHT, "chest[facing=north,type=right]")
        for block in ("air", "trapped_chest[facing=north,type=left]",
                      "chest[facing=south,type=left]", "chest[facing=north,type=single]"):
            self.assertTrue(self.save.set_block(*self.LEFT, "minecraft:" + block))
            with self.subTest(block=block), self.assertRaises(NBTError):
                self.save.container_inventory(*self.RIGHT)

    def test_shelf_and_copper_chest_use_shared_block_entity_ids(self):
        for at, block, entity, size in (
            (self.RIGHT, "oak_shelf", "shelf", 3),
            (self.LEFT, "waxed_oxidized_copper_chest", "chest", 27),
        ):
            with self.subTest(block=block):
                self.place(at, block, "{Items:[{Slot:0b,id:torch,count:32}]}", entity)
                before = self.save.container_inventory(*at)
                self.assertEqual(before.capacity, size)
                draft = before.copy()
                draft.slots[size - 1] = draft.slots.pop(0)
                self.save.set_container_inventory(before, draft)
                record, = self.data(at)["block_entities"]
                self.assertEqual(record["id"], "minecraft:" + entity)
                self.assertEqual(record["Items"][0]["Slot"], size - 1)
                self.assertEqual(self.save.get_block(*at).name, "minecraft:" + block)

    def test_bookshelf_and_brewing_stand_update_visible_slots(self):
        self.place(self.RIGHT, "chiseled_bookshelf[facing=east,slot_0_occupied=true]",
                   "{Items:[{Slot:0b,id:book}],last_interacted_slot:0}")
        self.place(self.LEFT, "brewing_stand[has_bottle_0=true]",
                   "{Items:[{Slot:0b,id:potion},{Slot:4b,id:blaze_powder,count:5}],Fuel:13b}")
        for at, last, flags in ((self.RIGHT, 5, "slot_{}_occupied"),
                                (self.LEFT, 2, "has_bottle_{}")):
            with self.subTest(at=at):
                before = self.save.container_inventory(*at)
                draft = before.copy()
                draft.slots[last] = draft.slots.pop(0)
                self.save.set_container_inventory(before, draft)
                self.save.save()
                fresh = MinecraftSave.load(self.dir)
                self.assertEqual(fresh.container_inventory(*at).slots, draft.slots)
                props = fresh.get_block(*at).canonical().properties
                for i in range(last + 1):
                    self.assertEqual(props[flags.format(i)], "true" if i == last else "false")
        self.assertEqual(self.save.get_block(*self.RIGHT).properties["facing"], "east")
        self.assertEqual(self.data(self.LEFT)["block_entities"][0]["Fuel"], 13)

    def test_decorated_pot_is_one_item_compound(self):
        self.place(self.RIGHT, "decorated_pot",
                   "{item:{id:emerald,count:12},sherds:[brick,brick,brick,brick]}")
        before = self.save.container_inventory(*self.RIGHT)
        self.assertEqual(before.capacity, 1)
        self.assertEqual(before.slots[0]["count"], 12)
        draft = before.copy()
        draft.slots[0]["count"] = TagInt(7)
        self.save.set_container_inventory(before, draft)
        current = self.save.container_inventory(*self.RIGHT)
        record, = self.data(self.RIGHT)["block_entities"]
        self.assertEqual(record["item"], parse_snbt("{id:emerald,count:7}"))
        self.assertNotIn("Items", record)
        empty = current.copy()
        empty.slots.clear()
        self.save.set_container_inventory(current, empty)
        self.save.save()
        fresh = MinecraftSave.load(self.dir)
        record, = self.data(self.RIGHT, fresh)["block_entities"]
        self.assertNotIn("item", record)
        self.assertEqual(record["sherds"], ["brick"] * 4)
        self.assertEqual(fresh.container_inventory(*self.RIGHT).slots, {})

    def test_campfire_resets_only_changed_food_and_checks_both_timers(self):
        self.place(self.RIGHT, "soul_campfire", """{
            Items:[{Slot:0b,id:beef},{Slot:1b,id:cod},{Slot:2b,id:chicken}],
            CookingTimes:[I;27,120,64,0],CookingTotalTimes:[I;600,700,600,0]}""", "campfire")
        before = self.save.container_inventory(*self.RIGHT)
        draft = before.copy()
        del draft.slots[0]
        draft.slots[2] = parse_snbt("{id:salmon}")
        draft.slots[3] = parse_snbt("{id:potato}")
        self.save.set_container_inventory(before, draft)
        record, = self.data(self.RIGHT)["block_entities"]
        self.assertEqual(list(record["CookingTimes"]), [0, 120, 0, 0])
        self.assertEqual(list(record["CookingTotalTimes"]), [0, 700, 600, 600])
        record["CookingTotalTimes"] = parse_snbt("[I;1,2]")
        original = encode(self.data(self.RIGHT))
        with self.assertRaises(NBTError):
            before = self.save.container_inventory(*self.RIGHT)
            draft = before.copy()
            draft.slots.clear()
            self.save.set_container_inventory(before, draft)
        self.assertEqual(encode(self.data(self.RIGHT)), original)

    def test_crafter_keeps_disabled_slots_while_editing_enabled_ones(self):
        self.place(self.RIGHT, "crafter",
                   "{disabled_slots:[I;0,5],Items:[{Slot:1b,id:iron_ingot}]}")
        before = self.save.container_inventory(*self.RIGHT)
        self.assertEqual(before.disabled_slots, (0, 5))
        for slot in (-1, 0, 5, 9):
            self.assertEqual(before.slot_limit(slot), 0)
            self.assertFalse(before.accepts(slot, "minecraft:iron_ingot"))
        self.assertTrue(before.accepts(8, "minecraft:iron_ingot"))
        draft = before.copy()
        draft.slots[8] = draft.slots.pop(1)
        self.save.set_container_inventory(before, draft)
        self.save.save()
        crafter = MinecraftSave.load(self.dir).container_inventory(*self.RIGHT)
        self.assertEqual(crafter.disabled_slots, before.disabled_slots)
        self.assertEqual(crafter.slots, draft.slots)

    def test_slot_filters_and_writes_agree_on_invalid_stacks(self):
        cases = (
            ("crafter", "crafter", "{disabled_slots:[I;1,8]}", 8, "torch", 1),
            ("red_shulker_box", "shulker_box", "{}", 26, "shulker_box", 1),
            ("shulker_box", "shulker_box", "{}", 26, "blue_shulker_box", 1),
            ("chiseled_bookshelf", "chiseled_bookshelf", "{}", 5, "stone", 1),
            ("chiseled_bookshelf", "chiseled_bookshelf", "{}", 4, "book", 2),
            ("brewing_stand", "brewing_stand", "{}", 2, "glass_bottle", 2),
            ("brewing_stand", "brewing_stand", "{}", 1, "stone", 1),
            ("campfire", "campfire", "{}", 1, "torch", 1),
            ("campfire", "campfire", "{}", 2, "salmon", 2),
        )
        for x, (block, entity, fields, slot, item, count) in enumerate(cases):
            with self.subTest(block=block, item=item, count=count):
                at = (x, 70, 0)
                self.place(at, block, fields, entity)
                original = encode(self.data(at))
                before = self.save.container_inventory(*at)
                if count == 1:
                    self.assertFalse(before.accepts(slot, "minecraft:" + item))
                else:  # A valid item in an oversized stack.
                    self.assertTrue(before.accepts(slot, "minecraft:" + item))
                    self.assertEqual(before.slot_limit(slot), 1)
                draft = before.copy()
                draft.slots[slot] = parse_snbt(f"{{id:'minecraft:{item}',count:{count}}}")
                with self.assertRaises(NBTError):
                    self.save.set_container_inventory(before, draft)
                self.assertEqual(encode(self.data(at)), original)
