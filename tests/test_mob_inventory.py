"""Equipment, pack chests and ordered inventories on stored mobs."""

from heaton_voxel.nbt import NBTError, TagByte, TagInt, encode
from heaton_voxel.snbt import parse_snbt
from heaton_voxel.world import MinecraftSave, MobInventory, NestedInventory, OVERWORLD
from tests.test_schem import make_entity
from tests.test_world import SaveBase


class MobInventoryTests(SaveBase):
    CHUNKS = [(-1, 0)]
    CELL = (-1, 64, 1)

    def add(self, kind, fields="{}", version=5136):
        chunk = self.save.dimension().entity_chunk(-1, 0, create=True, data_version=version)
        stored = chunk.data["Entities"]
        mob = make_entity("minecraft:" + kind, (-0.25, 64.75, 1.125),
                          [1, 2, 3, len(stored) + 4], **parse_snbt(fields))
        stored.append(mob)
        return mob

    def records(self, save=None):
        found = (save or self.save).entities_in(self.CELL, self.CELL)
        self.assertTrue(found.complete)
        return [encode(tag) for *_, tag in found.entities]

    def test_horse_gear_is_separate_from_other_equipment(self):
        horse = self.add("horse", """{Tame:1b,Variant:513,equipment:{
            saddle:{id:'minecraft:saddle',components:{custom_data:{keep:[I;7,8]}}},
            head:{id:'mod:hat'}},drop_chances:{body:0.25f}}""")
        self.assertTrue(MobInventory.can_open(horse["id"]))
        before = self.save.mob_inventory(horse, dimension=OVERWORLD)
        self.assertEqual(before.position, self.CELL)
        self.assertEqual(before.equipment_slots, ("saddle", "body"))
        self.assertEqual(before.capacity, 2)
        self.assertFalse(before.can_carry_chest)
        self.assertEqual(before.slot_limit(1), 1)
        self.assertTrue(before.accepts(1, "minecraft:diamond_horse_armor"))
        self.assertFalse(before.accepts(1, "minecraft:diamond_chestplate"))
        self.assertIsNone(self.save.set_mob_inventory(before, before.copy()))
        original = encode(horse)
        for slot, item in ((0, "{id:apple}"), (1, "{id:blue_carpet}"),
                           (1, "{id:iron_horse_armor,count:2}"), (2, "{id:stone}")):
            with self.subTest(slot=slot, item=item):
                draft = before.copy()
                draft.slots.clear()
                draft.slots[slot] = parse_snbt(item)
                with self.assertRaises(NBTError):
                    self.save.set_mob_inventory(before, draft)
                self.assertEqual(self.records(), [original])
        draft = before.copy()
        draft.slots[0]["components"]["custom_data"]["keep"][0] = 6
        draft.slots[1] = parse_snbt("{id:'minecraft:diamond_horse_armor',count:1}")
        self.assertEqual(encode(horse), original)
        edited = self.save.set_mob_inventory(before, draft)
        self.assertEqual(edited["equipment"]["head"], horse["equipment"]["head"])
        self.assertEqual(edited["drop_chances"], horse["drop_chances"])
        self.assertEqual(edited["equipment"]["body"], draft.slots[1])
        self.assertNotIn("Items", edited)
        self.assertEqual(self.save.mob_inventory(edited).slots, draft.slots)

    def test_attach_and_fill_a_pack_chest_as_one_reversible_edit(self):
        donkey = self.add("donkey", """{ChestedHorse:0b,Health:15f,extra:[B;7b,-1b],
            Passengers:[{id:'minecraft:chicken',UUID:[I;9,10,11,12],Pos:[-0.25d,65.5d,1.125d]}]}""")
        other = self.add("mule")
        self.save.save()
        original = [encode(donkey), encode(other)]
        before = self.save.mob_inventory(donkey)
        self.assertTrue(before.can_carry_chest)
        self.assertFalse(before.has_chest)
        self.assertEqual(before.equipment_slots, ("saddle",))
        self.assertEqual(before.cargo_capacity, 15)
        self.assertEqual(before.slot_limit(1), 0)
        draft = before.copy()
        draft.slots[0] = parse_snbt("{id:'minecraft:saddle'}")
        draft.slots[1] = parse_snbt("{id:apple,count:3}")
        box = NestedInventory.read(parse_snbt("{id:blue_shulker_box}"), before.data_version)
        inside = box.copy()
        inside.slots[26] = parse_snbt("{id:bow,components:{damage:4}}")
        draft.slots[15] = box.with_contents(inside)
        with self.assertRaises(NBTError):
            self.save.set_mob_inventory(before, draft)
        self.assertEqual(self.records(), original)
        draft.has_chest = True
        record = self.save.begin_edit()
        edited = self.save.set_mob_inventory(before, draft)
        record.complete()
        self.assertEqual(len(record.paths), 1)
        self.assertIn("entities", record.paths[0])
        self.assertEqual(edited["ChestedHorse"], 1)
        self.assertIsInstance(edited["ChestedHorse"], TagByte)
        self.assertEqual([row["Slot"] for row in edited["Items"]], [0, 14])
        self.assertEqual(edited["equipment"]["saddle"], draft.slots[0])
        for key in ("UUID", "Pos", "Health", "Passengers", "extra"):
            self.assertEqual(edited[key], donkey[key])
        current = self.save.mob_inventory(edited)
        self.assertEqual(current.slots, draft.slots)
        self.assertEqual(NestedInventory.read(current.slots[15], current.data_version).slots, inside.slots)
        wanted = [encode(edited), encode(other)]
        draft.slots[15].clear()
        edited["Items"].clear()
        self.assertEqual(self.records(), wanted)
        self.assertEqual(self.save.save(), 1)
        self.assertEqual(self.records(MinecraftSave.load(self.dir)), wanted)
        record.undo()
        self.assertEqual(self.records(), original)
        record.redo()
        self.assertEqual(self.records(), wanted)

    def test_mule_chest_removal_requires_empty_cargo(self):
        mule = self.add("mule", """{ChestedHorse:1b,equipment:{saddle:{id:saddle}},
            Items:[{Slot:5b,id:diamond,count:4}]}""")
        original = encode(mule)
        before = self.save.mob_inventory(mule)
        self.assertEqual(before.slots[6]["count"], 4)
        draft = before.copy()
        draft.has_chest = False
        with self.assertRaises(NBTError):
            self.save.set_mob_inventory(before, draft)
        self.assertEqual(self.records(), [original])
        del draft.slots[6]
        edited = self.save.set_mob_inventory(before, draft)
        self.assertFalse(edited.get("ChestedHorse"))
        self.assertFalse(edited.get("Items"))
        self.assertEqual(self.save.mob_inventory(edited).slots, {0: before.slots[0]})

    def test_llama_strength_sizes_cargo_and_carpet_uses_body(self):
        for kind, strength in (("llama", 1), ("llama", 5), ("trader_llama", 3)):
            with self.subTest(kind=kind, strength=strength):
                mob = self.add(kind, "{ChestedHorse:1b,Strength:%d}" % strength)
                before = self.save.mob_inventory(mob)
                self.assertEqual(before.strength, strength)
                self.assertEqual(before.equipment_slots, ("body",))
                self.assertEqual(before.cargo_capacity, strength * 3)
                self.assertEqual(before.capacity, strength * 3 + 1)
                self.assertFalse(before.accepts(0, "minecraft:saddle"))
                self.assertTrue(before.accepts(0, "minecraft:light_blue_carpet"))
                draft = before.copy()
                draft.slots[0] = parse_snbt("{id:'minecraft:light_blue_carpet'}")
                draft.slots[before.capacity - 1] = parse_snbt("{id:bread,count:2}")
                edited = self.save.set_mob_inventory(before, draft)
                self.assertEqual(edited["Strength"], strength)
                self.assertEqual(edited["Items"][0]["Slot"], strength * 3 - 1)
                self.assertEqual(edited["equipment"]["body"], draft.slots[0])
                self.assertEqual(self.save.mob_inventory(edited).slots, draft.slots)

    def test_special_equipment_uses_the_correct_body_slot(self):
        for kind, index, gear in (("wolf", 0, "wolf_armor"), ("happy_ghast", 0, "cyan_harness"),
                                  ("nautilus", 1, "golden_nautilus_armor"),
                                  ("zombie_nautilus", 1, "diamond_nautilus_armor"),
                                  ("zombie_horse", 1, "netherite_horse_armor")):
            with self.subTest(kind=kind):
                before = self.save.mob_inventory(self.add(kind))
                self.assertEqual(before.equipment_slots[index], "body")
                self.assertFalse(before.accepts(index, "minecraft:blue_carpet"))
                draft = before.copy()
                draft.slots[index] = parse_snbt("{id:'minecraft:" + gear + "'}")
                edited = self.save.set_mob_inventory(before, draft)
                self.assertEqual(edited["equipment"]["body"], draft.slots[index])
        baby = self.save.mob_inventory(self.add("happy_ghast", "{Age:-1}"))
        self.assertFalse(baby.accepts(0, "minecraft:cyan_harness"))

    def test_malformed_storage_is_never_rewritten_as_empty(self):
        for kind, data in (("donkey", "{Items:[{Slot:0b,id:apple}]}"),
                           ("mule", "{ChestedHorse:1b,Items:[{Slot:1b,id:apple},{Slot:1b,id:torch}]}"),
                           ("llama", "{Strength:1,ChestedHorse:1b,Items:[{Slot:3b,id:apple}]}"),
                           ("allay", "{Inventory:[{id:apple},{id:bread}]}"),
                           ("piglin", "{Inventory:[{Slot:1b,id:apple}]}"),
                           ("horse", "{equipment:[],SaddleItem:{id:saddle}}")):
            with self.subTest(kind=kind):
                tag = self.add(kind, data)
                original = encode(tag)
                with self.assertRaises(NBTError):
                    self.save.mob_inventory(tag)
                self.assertEqual(encode(tag), original)

    def test_harness_predates_copper_equipment(self):
        ghast = self.add("happy_ghast", "{equipment:{body:{id:lime_harness}}}", version=4435)
        before = self.save.mob_inventory(ghast)
        self.assertEqual(before.slots[0]["id"], "lime_harness")
        self.assertTrue(before.accepts(0, "minecraft:orange_harness"))

    def test_inventory_carriers_compact_only_cargo_and_keep_equipment(self):
        for kind, gear, size in (
            ("allay", ("mainhand",), 1), ("villager", (), 8), ("wandering_trader", (), 8),
            ("pillager", ("mainhand", "offhand"), 5),
            ("piglin", ("head", "chest", "legs", "feet", "mainhand", "offhand"), 8),
        ):
            with self.subTest(kind=kind):
                tag = self.add(kind, """{Inventory:[{id:apple,count:2}],
                    equipment:{mainhand:{id:stick,components:{custom_data:{keep:1b}}}}}""")
                before = self.save.mob_inventory(tag)
                self.assertTrue(before.ordered)
                self.assertEqual(before.equipment_slots, gear)
                self.assertEqual(before.equipment_count, len(gear))
                self.assertEqual(before.cargo_capacity, size)
                self.assertEqual(before.slots[len(gear)], tag["Inventory"][0])
                if gear:
                    self.assertEqual(before.slots[gear.index("mainhand")], tag["equipment"]["mainhand"])
                draft = before.copy()
                if size > 1:
                    draft.slots[before.capacity - 2] = draft.slots.pop(len(gear))
                draft.slots[before.capacity - 1] = parse_snbt("{id:bread,count:3}")
                edited = self.save.set_mob_inventory(before, draft)
                items = edited["Inventory"]
                self.assertEqual([s["id"] for s in items], ["bread"] if size == 1 else ["apple", "bread"])
                self.assertTrue(all("Slot" not in s for s in items))
                self.assertEqual(edited["equipment"], tag["equipment"])
                self.assertNotIn("Items", edited)
                reopened = self.save.mob_inventory(edited)
                for i, item in enumerate(items, start=len(gear)):
                    self.assertEqual(reopened.slots[i], item)

    def test_legacy_cargo_numbering_and_decor(self):
        llama = self.add("llama", """{ChestedHorse:1b,Strength:2,
            DecorItem:{id:red_carpet,Count:1b},Items:[{Slot:2b,id:bread,Count:3b}]}""", version=3807)
        before = self.save.mob_inventory(llama)
        self.assertTrue(before.legacy_counts)
        self.assertEqual(before.slots[0]["id"], "red_carpet")
        draft = before.copy()
        draft.slots[0] = parse_snbt("{id:blue_carpet,Count:1b}")
        draft.slots[6] = draft.slots.pop(1)
        edited = self.save.set_mob_inventory(before, draft)
        self.assertEqual(edited["DecorItem"], draft.slots[0])
        self.assertNotIn("equipment", edited)
        self.assertEqual(edited["Items"][0]["Slot"], 7)
        self.assertIsInstance(edited["Items"][0]["Count"], TagByte)

    def test_version_boundaries_for_chest_offsets_and_horse_equipment(self):
        for version, offset, saddle, armor in (
            (3807, 2, "SaddleItem", "ArmorItem"),
            (3808, 2, "SaddleItem", "body_armor_item"),
            (3809, 0, "SaddleItem", "body_armor_item"),
            (4299, 0, "SaddleItem", "body_armor_item"),
            (4300, 0, "saddle", "body_armor_item"),
            (4301, 0, "saddle", "body"),
        ):
            with self.subTest(version=version):
                horse = self.add("horse")
                mule = self.add("mule", "{ChestedHorse:1b}")
                self.save.dimension().entity_chunk(-1, 0).data["DataVersion"] = TagInt(version)
                before = self.save.mob_inventory(horse)
                self.assertEqual(before.data_version, version)
                count = "Count:1b" if version < 3818 else "count:1"
                draft = before.copy()
                draft.slots[0] = parse_snbt("{id:saddle," + count + "}")
                draft.slots[1] = parse_snbt("{id:iron_horse_armor," + count + "}")
                edited = self.save.set_mob_inventory(before, draft)
                gear = edited["equipment"] if version >= 4301 else edited
                self.assertEqual(gear[saddle], draft.slots[0])
                self.assertEqual(gear[armor], draft.slots[1])
                self.assertEqual(self.save.mob_inventory(edited).slots, draft.slots)
                before = self.save.mob_inventory(mule)
                draft = before.copy()
                draft.slots[1] = parse_snbt("{id:apple," + count + "}")
                edited = self.save.set_mob_inventory(before, draft)
                self.assertEqual(edited["Items"][0]["Slot"], offset)

    def test_legacy_boolean_saddle(self):
        for kind in ("pig", "strider"):
            with self.subTest(kind=kind):
                pig = self.add(kind, "{Saddle:1b}", version=4299)
                before = self.save.mob_inventory(pig)
                self.assertEqual(before.slots[0]["id"], "minecraft:saddle")
                draft = before.copy()
                draft.slots[0]["components"] = parse_snbt("{custom_data:{keep:1b}}")
                with self.assertRaises(NBTError):
                    self.save.set_mob_inventory(before, draft)
                del draft.slots[0]
                edited = self.save.set_mob_inventory(before, draft)
                self.assertFalse(edited.get("Saddle"))
                self.assertNotIn("equipment", edited)

    def test_legacy_hands_and_armor_keep_empty_positions(self):
        mob = self.add("piglin", """{HandItems:[{id:crossbow},{}],
            ArmorItems:[{id:golden_boots},{},{},{id:iron_helmet}],
            Inventory:[{id:gold_ingot,count:7}]}""", version=4299)
        before = self.save.mob_inventory(mob)
        self.assertEqual(before.slots[0]["id"], "iron_helmet")
        self.assertEqual(before.slots[3]["id"], "golden_boots")
        draft = before.copy()
        draft.slots[5] = draft.slots.pop(4)
        draft.slots[2] = parse_snbt("{id:diamond_leggings}")
        edited = self.save.set_mob_inventory(before, draft)
        self.assertEqual(edited["HandItems"], parse_snbt("[{},{id:crossbow}]"))
        self.assertEqual(edited["ArmorItems"], parse_snbt(
            "[{id:golden_boots},{id:diamond_leggings},{},{id:iron_helmet}]"))
        self.assertEqual(edited["Inventory"], mob["Inventory"])

    def test_stale_or_mismatched_mob_and_read_only_records_are_protected(self):
        left = self.add("donkey")
        right = self.add("donkey")
        before = self.save.mob_inventory(left)
        wrong = self.save.mob_inventory(right).copy()
        wrong.has_chest = True
        with self.assertRaises(NBTError):
            self.save.set_mob_inventory(before, wrong)
        changed = self.save.copy_entity(left)
        changed["Tame"] = TagByte(1)
        updated = self.save.update_entity(left, changed)
        draft = before.copy()
        draft.has_chest = True
        with self.assertRaises(NBTError):
            self.save.set_mob_inventory(before, draft)
        self.save.dimension().read_only = self.save.read_only = "old layout"
        before = self.save.mob_inventory(updated)
        self.assertTrue(before.read_only_reason)
        draft = before.copy()
        draft.has_chest = True
        with self.assertRaises(NBTError):
            self.save.set_mob_inventory(before, draft)
        self.assertEqual(self.records(), [encode(updated), encode(right)])
