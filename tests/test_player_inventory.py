"""One player-file edit includes both hands, worn gear and the ender chest."""

from heaton_voxel import NBTError, TagInt, parse_snbt
from heaton_voxel.nbt import TagByte, TagCompound, encode
from heaton_voxel.world import MinecraftSave, ReadOnlySave

from tests.test_world import SaveBase


class PlayerInventoryTests(SaveBase):
    def setUp(self):
        super().setUp()
        self.player = self.save._load_player()
        self.player.update(parse_snbt("""{
          DataVersion:4903, SelectedItemSlot:7,
          Inventory:[{id:stone,count:12},{Slot:7b,id:apple,count:2},
            {Slot:35b,id:bow,components:{custom_data:{numbers:[I;3,4,5]}}},
            {Slot:84b,id:extra},{Slot:102b,id:ignored}],
          equipment:{head:{id:iron_helmet},chest:{id:elytra},body:{id:extra}},
          EnderItems:[{Slot:0b,id:diamond}]
        }"""))
        self.save.save()

    def test_round_trip_changes_only_the_requested_fields(self):
        original = encode(self.player)
        before = self.save.player_inventory()
        self.assertEqual(set(before.slots), {0, 7, 35, 102, 103})
        after = before.copy()
        after.slots[0]["count"] = TagInt(64)
        after.slots[35]["components"]["custom_data"]["numbers"][1] = 8
        after.slots[8] = after.slots.pop(35)
        after.slots[150] = after.slots.pop(7)
        after.slots[102] = parse_snbt("{id:diamond_chestplate}")
        del after.slots[103]
        after.selected_slot = 8
        self.assertEqual(encode(self.player), original)
        self.assertFalse(self.save.set_player_inventory(before, before.copy()))
        self.assertEqual(encode(self.player), original)
        record = self.save.begin_edit()
        self.assertTrue(self.save.set_player_inventory(before, after))
        record.complete()
        after.slots[8].clear()
        now = self.save._load_player()
        self.assertNotIn("Slot", now["Inventory"][0])
        self.assertEqual([item.get("Slot") for item in now["Inventory"]], [None, 84, 102, 8])
        self.assertEqual(now["equipment"]["body"]["id"], "extra")
        self.assertEqual(now["EnderItems"][0]["id"], "diamond")
        self.assertNotIn("head", now["equipment"])
        self.assertEqual(self.save.player_equipment()["offhand"]["id"], "apple")
        self.assertEqual(self.save.player_equipment()["mainhand"]["components"]
                         ["custom_data"]["numbers"][1], 8)
        with self.assertRaisesRegex(NBTError, "changed"):
            self.save.set_player_inventory(before, before)
        changed = encode(now)
        paths = []
        self.save.save(before_write=paths.append)
        self.assertEqual(paths, [self.save._player_path])
        self.assertEqual(encode(MinecraftSave.load(self.dir)._load_player()), changed)
        record.undo()
        self.assertEqual(encode(self.save._load_player()), original)
        record.redo()
        self.assertEqual(encode(self.save._load_player()), changed)

    def test_legacy_slot_layout_inside_a_current_world(self):
        self.player["DataVersion"] = TagInt(3817)
        self.player.pop("equipment")
        self.player["Inventory"] = parse_snbt(
            "[{Slot:-106b,id:shield,Count:1b,tag:{Damage:7}},{Slot:100b,id:iron_boots,Count:1b}]")
        before = self.save.player_inventory()
        self.assertTrue(before.legacy_counts)
        after = before.copy()
        after.selected_slot = 0
        after.slots[0] = after.slots.pop(150)
        after.slots[103] = parse_snbt("{id:golden_helmet,Count:1b}")
        self.save.set_player_inventory(before, after)
        self.assertNotIn("equipment", self.player)
        self.assertEqual([s["Slot"] for s in self.player["Inventory"]], [100, 0, 103])
        gear = self.save.player_equipment()
        self.assertEqual(gear["mainhand"]["tag"]["Damage"], 7)
        self.assertIsInstance(gear["head"]["Count"], TagByte)
        next_read = self.save.player_inventory()
        after.slots[150] = after.slots.pop(0)
        self.save.set_player_inventory(next_read, after)
        self.assertEqual(self.player["Inventory"][-1]["Slot"], -106)

    def test_empty_inventory_selection_and_last_slot(self):
        self.player.pop("Inventory")
        self.player.pop("equipment")
        before = self.save.player_inventory()
        after = before.copy()
        after.selected_slot = 0
        self.save.set_player_inventory(before, after)
        self.assertNotIn("Inventory", self.player)
        before = after.copy()
        after.slots[35] = parse_snbt("{id:apple}")
        self.save.set_player_inventory(before, after)
        self.save.set_player_inventory(after, before)
        self.assertEqual(self.save.player_inventory().slots, {})
        self.save.save()
        self.assertEqual(MinecraftSave.load(self.dir).player_inventory().slots, {})

    def test_invalid_draft_is_atomic(self):
        before = self.save.player_inventory()
        original = encode(self.player)
        for slot, text in [(36, "{id:apple}"), (-106, "{id:apple}"), (2, "{id:air}"),
                           (3, "{id:bread,count:0}"), (3, "{id:bread,count:100}"),
                           (3, "{id:bread,Slot:8b}"), (1, "{id:bread,Count:1b}"),
                           (2, "{id:bread,components:0}"), (1, "{id:'bad path'}")]:
            with self.subTest(slot=slot, text=text):
                after = before.copy()
                after.slots.pop(103)
                after.selected_slot = 8
                after.slots[slot] = parse_snbt(text)
                with self.assertRaises(NBTError):
                    self.save.set_player_inventory(before, after)
                self.assertEqual(encode(self.player), original)

    def test_duplicate_slot_and_read_only(self):
        self.player["Inventory"].append(parse_snbt("{Slot:7b,id:bow}"))
        before = self.save.player_inventory()
        self.assertEqual(before.slots[7]["id"], "bow")
        after = before.copy()
        after.slots.clear()
        original = encode(self.player)
        with self.assertRaisesRegex(NBTError, "more than once"):
            self.save.set_player_inventory(before, after)
        self.assertEqual(encode(self.player), original)
        self.save.read_only = "old layout"
        with self.assertRaises(ReadOnlySave):
            self.save.set_player_inventory(before, after)

    def test_ender_chest_only_preserves_the_rest_of_the_player(self):
        self.player["EnderItems"] = parse_snbt("""[
            {id:stone,Slot:26b,count:12},{Slot:27b,id:'mod:extra'},
            {id:apple,count:3},{Slot:8b,id:diamond},{Slot:-106b,id:shield}]""")
        expected = TagCompound(self.player)
        expected["EnderItems"] = parse_snbt("""[
            {id:stone,Slot:26b,count:6},{Slot:27b,id:'mod:extra'},
            {id:apple,count:5},{Slot:-106b,id:shield},
            {Slot:1b,id:gold_ingot},{Slot:22b,id:emerald}]""")
        expected_bytes = encode(expected)
        before = self.save.player_inventory()
        self.assertEqual(set(before.ender_chest), {0, 8, 26})
        self.assertNotIn("Slot", before.ender_chest[26])
        draft = before.copy()
        draft.ender_chest[26]["count"] = TagInt(6)
        draft.ender_chest[0]["count"] = TagInt(5)
        del draft.ender_chest[8]
        draft.ender_chest[22] = parse_snbt("{id:emerald}")
        draft.ender_chest[1] = parse_snbt("{id:gold_ingot}")
        self.assertTrue(self.save.set_player_inventory(before, draft))
        self.assertEqual(encode(self.player), expected_bytes)
        with self.assertRaisesRegex(NBTError, "changed"):
            self.save.set_player_inventory(before, before)
        self.save.save()
        self.assertEqual(encode(MinecraftSave.load(self.dir)._load_player()), expected_bytes)

    def test_ender_chest_transfer_is_one_undo_step(self):
        original = encode(self.player)
        before = self.save.player_inventory()
        draft = before.copy()
        draft.slots[7], draft.ender_chest[0] = draft.ender_chest[0], draft.slots[7]
        draft.ender_chest[26] = draft.slots.pop(35)
        record = self.save.begin_edit()
        self.assertTrue(self.save.set_player_inventory(before, draft))
        record.complete()
        changed = encode(self.player)
        draft.ender_chest[26]["components"]["custom_data"]["numbers"][0] = 99
        now = self.save.player_inventory()
        now.copy().ender_chest[26]["components"]["custom_data"]["numbers"][1] = 99
        self.assertEqual(encode(now.ender_chest[26]), encode(before.slots[35]))
        self.assertEqual(now.ender_chest[0]["id"], "apple")
        self.assertEqual(self.save.player_equipment()["mainhand"]["id"], "diamond")
        self.assertNotIn(35, now.slots)
        record.undo()
        self.assertEqual(encode(self.save._load_player()), original)
        record.redo()
        self.assertEqual(encode(self.save._load_player()), changed)

    def test_missing_ender_chest_and_legacy_stacks(self):
        del self.player["EnderItems"]
        self.player["DataVersion"] = TagInt(3817)
        self.player["Inventory"] = parse_snbt("[]")
        before = self.save.player_inventory()
        self.assertEqual(before.ender_chest, {})
        self.assertFalse(self.save.set_player_inventory(before, before.copy()))
        self.assertNotIn("EnderItems", self.player)
        draft = before.copy()
        draft.ender_chest[0] = parse_snbt("{id:bow,count:1}")
        with self.assertRaises(NBTError):
            self.save.set_player_inventory(before, draft)
        draft.ender_chest[0] = parse_snbt("{id:bow,Count:1b,tag:{Damage:7}}")
        self.save.set_player_inventory(before, draft)
        stored = self.player["EnderItems"][0]
        self.assertIsInstance(stored["Count"], TagByte)
        self.assertEqual(stored["tag"]["Damage"], 7)
        self.save.set_player_inventory(draft, before)
        self.save.save()
        self.assertEqual(MinecraftSave.load(self.dir).player_inventory().ender_chest, {})

    def test_invalid_ender_chest_edit_cannot_partially_transfer(self):
        self.player["EnderItems"].append(parse_snbt("{Slot:0b,id:bow}"))
        before = self.save.player_inventory()
        self.assertEqual(before.ender_chest[0]["id"], "bow")
        original = encode(self.player)
        for slot, text in [(0, "{id:apple}"), (27, "{id:apple}"), (-1, "{id:apple}"),
                           (100, "{id:iron_boots}"), (150, "{id:shield}"),
                           (5, "{id:bread,count:0}"), (26, "{id:stone,Slot:26b}"),
                           (8, "{id:apple,Count:2b}")]:
            with self.subTest(slot=slot, text=text):
                draft = before.copy()
                draft.slots.pop(7)
                draft.ender_chest[slot] = parse_snbt(text)
                with self.assertRaises(NBTError):
                    self.save.set_player_inventory(before, draft)
                self.assertEqual(encode(self.player), original)
        self.save.read_only = "old layout"
        draft = before.copy()
        draft.ender_chest[1] = parse_snbt("{id:apple}")
        with self.assertRaises(ReadOnlySave):
            self.save.set_player_inventory(before, draft)
        self.assertEqual(encode(self.player), original)

    def test_corrupt_ender_chest_does_not_hide_equipment(self):
        for text in ("{}", "[1]", "[{Slot:1b,id:4}]"):
            with self.subTest(text=text):
                self.player["EnderItems"] = parse_snbt(text)
                with self.assertRaises(NBTError):
                    self.save.player_inventory()
                self.assertEqual(self.save.player_equipment()["mainhand"]["id"], "apple")
