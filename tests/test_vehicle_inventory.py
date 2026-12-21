"""Vehicle cargo edits are sparse, reversible edits to one stored entity."""

from heaton_voxel.nbt import NBTError, TagByte, TagCompound, TagInt, encode
from heaton_voxel.snbt import parse_snbt
from heaton_voxel.world import MinecraftSave, OVERWORLD, VehicleInventory
from tests.test_schem import make_entity
from tests.test_world import SaveBase


class VehicleInventoryTests(SaveBase):
    CHUNKS = [(-1, 0)]
    CELL = (-1, 64, 1)

    def add(self, kind, fields="{}", version=5136):
        chunk = self.save.dimension().entity_chunk(-1, 0, create=True, data_version=version)
        stored = chunk.data["Entities"]
        vehicle = make_entity("minecraft:" + kind, (-0.25, 64.75, 1.125),
                              [1, 2, 3, len(stored) + 4], **parse_snbt(fields))
        stored.append(vehicle)
        return vehicle

    def records(self, save=None):
        found = (save or self.save).entities_in(self.CELL, self.CELL)
        self.assertTrue(found.complete)
        return [encode(tag) for *_, tag in found.entities]

    def test_capacity_and_first_stack_on_each_cargo_vehicle(self):
        for kind in ("chest_minecart", "hopper_minecart", "oak_chest_boat",
                     "bamboo_chest_raft", "pale_oak_chest_boat", "poplar_chest_boat"):
            with self.subTest(kind=kind):
                tag = self.add(kind)
                size = 5 if kind == "hopper_minecart" else 27
                self.assertEqual(VehicleInventory.capacity_for(tag["id"]), size)
                before = self.save.vehicle_inventory(tag, dimension=OVERWORLD)
                self.assertEqual(before.storage_id, tag["id"])
                self.assertEqual(before.position, self.CELL)
                self.assertEqual(before.capacity, size)
                self.assertEqual(before.slots, {})
                self.assertIsNone(before.read_only_reason)
                self.assertIsNone(self.save.set_vehicle_inventory(before, before.copy()))
                self.assertNotIn("Items", tag)
                draft = before.copy()
                draft.slots[size - 1] = parse_snbt("{id:'minecraft:iron_ingot',count:8}")
                after = self.save.set_vehicle_inventory(before, draft)
                self.assertIsInstance(after, TagCompound)
                self.assertEqual(after["Items"][0]["Slot"], size - 1)
                self.assertIsInstance(after["Items"][0]["Slot"], TagByte)
                self.assertEqual(self.save.vehicle_inventory(after).slots, draft.slots)

    def test_raft_edit_preserves_rider_and_unknown_data_across_undo_and_reopen(self):
        raft = self.add("bamboo_chest_raft", """{
            Passengers:[{id:'minecraft:chicken',UUID:[I;9,10,11,12],Pos:[-0.25d,65.5d,1.125d]}],
            Motion:[0.5d,0d,-0.25d],extra:[B;7b,-1b],
            Items:[{id:apple,count:3},{Slot:61b,id:'mod:keep'},
                   {id:bow,Slot:8b,components:{custom_data:{x:[I;1,2]}}}]}""")
        other = self.add("chest_minecart", "{Items:[{Slot:0b,id:iron_ingot}]}")
        self.save.save()
        original = encode(raft)
        before = self.save.vehicle_inventory(raft)
        self.assertEqual(set(before.slots), {0, 8})
        self.assertNotIn("Slot", before.slots[8])
        draft = before.copy()
        draft.slots[0]["count"] = TagInt(5)
        draft.slots[26] = draft.slots.pop(8)
        draft.slots[26]["components"]["custom_data"]["x"][0] = 3
        self.assertEqual(before.slots[8]["components"]["custom_data"]["x"][0], 1)
        self.assertEqual(encode(raft), original)
        expected = TagCompound(raft)
        expected["Items"] = parse_snbt("""[
            {id:apple,count:5},{Slot:61b,id:'mod:keep'},
            {Slot:26b,id:bow,components:{custom_data:{x:[I;3,2]}}}]""")
        wanted = [encode(expected), encode(other)]
        record = self.save.begin_edit()
        result = self.save.set_vehicle_inventory(before, draft)
        record.complete()
        self.assertEqual(len(record.paths), 1)
        self.assertIn("entities", record.paths[0])
        self.assertEqual(encode(result), wanted[0])
        draft.slots[26].clear()
        result["Passengers"].clear()
        result["Items"].clear()
        self.assertEqual(self.records(), wanted)
        self.assertEqual(self.save.save(), 1)
        self.assertEqual(self.records(MinecraftSave.load(self.dir)), wanted)
        record.undo()
        self.assertEqual(self.records(), [original, encode(other)])
        record.redo()
        self.assertEqual(self.records(), wanted)

    def test_legacy_boat_stacks_follow_entity_chunk_version(self):
        boat = self.add("chest_boat", """{
            Type:bamboo,Items:[{Slot:1b,id:bow,Count:1b,tag:{Damage:7}}]}""", version=3700)
        before = self.save.vehicle_inventory(boat)
        self.assertEqual(before.capacity, 27)
        self.assertEqual(before.data_version, 3700)
        self.assertTrue(before.legacy_counts)
        draft = before.copy()
        draft.slots[26] = draft.slots.pop(1)
        draft.slots[2] = parse_snbt("{id:torch,count:4}")
        with self.assertRaises(NBTError):
            self.save.set_vehicle_inventory(before, draft)
        draft.slots[2] = parse_snbt("{id:torch,Count:4b}")
        updated = self.save.set_vehicle_inventory(before, draft)
        self.assertEqual(updated["Type"], "bamboo")
        stored = self.save.vehicle_inventory(updated)
        self.assertEqual(stored.slots[26]["tag"]["Damage"], 7)
        self.assertIsInstance(stored.slots[2]["Count"], TagByte)

    def test_hopper_rules_and_stale_edit_do_not_overwrite_other_fields(self):
        cart = self.add("hopper_minecart", "{Enabled:0b,Items:[{Slot:4b,id:diamond}]}")
        original = encode(cart)
        before = self.save.vehicle_inventory(cart)
        for slot, item in ((5, "{id:torch}"), (-1, "{id:stone}"), (0, "{id:bread,count:0}"),
                           (1, "{id:bread,Slot:2b}"), (1, "{id:bread,Count:2b}")):
            with self.subTest(slot=slot, item=item):
                draft = before.copy()
                draft.slots.clear()
                draft.slots[slot] = parse_snbt(item)
                with self.assertRaises(NBTError):
                    self.save.set_vehicle_inventory(before, draft)
                self.assertEqual(self.records(), [original])
        draft = before.copy()
        draft.slots.clear()
        updated = self.save.set_vehicle_inventory(before, draft)
        self.assertEqual(updated["Enabled"], 0)
        current = self.save.vehicle_inventory(updated)
        self.assertEqual(current.slots, {})
        different = self.save.copy_entity(updated)
        different["Enabled"] = TagByte(1)
        changed = self.save.update_entity(updated, different)
        draft = current.copy()
        draft.slots[2] = parse_snbt("{id:apple}")
        with self.assertRaises(NBTError):
            self.save.set_vehicle_inventory(current, draft)
        self.assertEqual(self.records(), [encode(changed)])

    def test_same_cell_vehicles_and_changed_storage_version_are_distinct(self):
        left = self.add("chest_minecart")
        right = self.add("chest_minecart")
        original = [encode(left), encode(right)]
        before = self.save.vehicle_inventory(left)
        wrong = self.save.vehicle_inventory(right).copy()
        wrong.slots[1] = parse_snbt("{id:diamond}")
        with self.assertRaises(NBTError):
            self.save.set_vehicle_inventory(before, wrong)
        draft = before.copy()
        draft.slots[1] = parse_snbt("{id:apple}")
        self.save.dimension().entity_chunk(-1, 0).data["DataVersion"] = TagInt(3700)
        with self.assertRaises(NBTError):
            self.save.set_vehicle_inventory(before, draft)
        self.assertEqual(self.records(), original)

    def test_unopened_loot_and_read_only_world_are_protected(self):
        cart = self.add("chest_minecart", """{
            LootTable:'minecraft:chests/abandoned_mineshaft',LootTableSeed:71L,
            Items:[{Slot:0b,id:obsolete}]}""")
        boat = self.add("birch_chest_boat")
        original = self.records()
        before = self.save.vehicle_inventory(cart)
        self.assertTrue(before.read_only_reason)
        self.assertEqual(before.slots, {})
        draft = before.copy()
        draft.slots[0] = parse_snbt("{id:apple}")
        with self.assertRaises(NBTError):
            self.save.set_vehicle_inventory(before, draft)
        self.save.dimension().read_only = "old layout"
        self.save.read_only = "old layout"
        before = self.save.vehicle_inventory(boat)
        self.assertTrue(before.read_only_reason)
        draft = before.copy()
        draft.slots[0] = parse_snbt("{id:diamond}")
        with self.assertRaises(NBTError):
            self.save.set_vehicle_inventory(before, draft)
        self.assertEqual(self.records(), original)

    def test_unsupported_vehicles_and_malformed_storage(self):
        for kind in ("minecart", "furnace_minecart", "oak_boat", "bamboo_raft", "boat", "pig"):
            with self.subTest(kind=kind):
                tag = self.add(kind)
                self.assertEqual(VehicleInventory.capacity_for(tag["id"]), 0)
                with self.assertRaises(NBTError):
                    self.save.vehicle_inventory(tag)
        cart = self.add("chest_minecart", "{Items:[1]}")
        with self.assertRaises(NBTError):
            self.save.vehicle_inventory(cart)
        cart["Items"] = parse_snbt("[{Slot:1b,id:bow},{Slot:1b,id:bread}]")
        original = encode(cart)
        before = self.save.vehicle_inventory(cart)
        draft = before.copy()
        draft.slots[1] = parse_snbt("{id:apple}")
        with self.assertRaises(NBTError):
            self.save.set_vehicle_inventory(before, draft)
        self.assertEqual(encode(cart), original)
