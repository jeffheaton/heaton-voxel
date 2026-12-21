"""Single-entity writes preserve identity, relationships and unrelated bytes."""

from heaton_voxel.nbt import (
    NBTError, TAG_INT, TagByte, TagDouble, TagFloat, TagInt, TagIntArray,
    TagList, TagString, encode,
)
from heaton_voxel.schem import Schematic
from heaton_voxel.snbt import parse_snbt
from heaton_voxel.world import MinecraftSave
from tests.test_schem import TempSaveBase, install_entities, make_entity


class EntityEditTests(TempSaveBase):
    SOURCE = (-1, 64, 1)
    TARGET = (17, 70, -1)

    def setUp(self):
        super().setUp()
        # Two entities share a cell. The pig's leash points outside its
        # tree and the chicken's leash points back inside it.
        self.pig = parse_snbt(
            '{id:"minecraft:pig",UUID:[I;1,2,3,4],Pos:[-0.25d,64.0d,1.125d],'
            'Health:6.0f,leash:{UUID:[I;5,6,7,8]},extra:{data:[B;1b,-2b]},'
            'Passengers:[{id:"minecraft:chicken",UUID:[I;9,10,11,12],'
            'Pos:[-0.25d,64.875d,1.125d],leash:{UUID:[I;1,2,3,4]}}]}'
        )
        self.cow = make_entity("minecraft:cow", (-0.5, 64, 1.5), [5, 6, 7, 8])
        install_entities(self.dir, {(-1, 0): [self.pig, self.cow]})
        self.save = MinecraftSave.load(self.dir)

    def at(self, cell, save=None):
        result = (save or self.save).entities_in(cell, cell)
        self.assertTrue(result.complete)
        return [encode(tag) for *_, tag in result.entities]

    def test_transformed_tree_moves_from_schematic_coordinates_once(self):
        box = Schematic.from_save(self.save, self.SOURCE, self.SOURCE, entities=True)
        local = box.rotated(90).entities[0]
        snapshot = encode(local)
        with self.assertRaises(NBTError):
            self.save.update_entity(self.cow, local, relative_to=self.TARGET)
        edit = self.save.begin_edit()
        moved = self.save.update_entity(self.pig, local, relative_to=self.TARGET)
        edit.complete()
        self.assertEqual(encode(local), snapshot)
        self.assertEqual(moved["Pos"], [17.875, 70.0, -0.25])
        rider = moved["Passengers"][0]
        self.assertEqual(rider["Pos"], [17.875, 70.875, -0.25])
        self.assertEqual(moved["UUID"], self.pig["UUID"])
        self.assertEqual(rider["leash"]["UUID"], moved["UUID"])
        self.assertEqual(moved["leash"]["UUID"], self.cow["UUID"])
        self.assertEqual(self.at(self.TARGET), [encode(moved)])
        self.assertEqual(self.at(self.SOURCE), [encode(self.cow)])
        edit.undo()
        self.assertEqual(self.at(self.SOURCE), list(map(encode, [self.pig, self.cow])))
        self.assertFalse(self.at(self.TARGET))

    def test_copy_and_update_are_detached_and_preserve_other_fields(self):
        before = self.save.entities_in(self.SOURCE, self.SOURCE).entities[0][-1]
        draft = self.save.copy_entity(before)
        draft["Health"] = TagFloat(9)
        draft["extra"]["data"][0] = 5
        self.assertEqual(encode(before), encode(self.pig))
        self.assertEqual(self.save.save(), 0)
        after = self.save.update_entity(before, draft)
        self.assertEqual(encode(after), encode(draft))
        expected = [encode(after), encode(self.cow)]
        after["extra"]["data"][0] = 3
        draft["Passengers"].clear()
        self.assertEqual(self.at(self.SOURCE), expected)

    def test_paste_twice_refreshes_only_owned_identities_and_saves_no_terrain(self):
        snapshot = self.save.copy_entity(self.pig)
        edit = self.save.begin_edit()
        copies = [self.save.paste_entity(snapshot, self.TARGET) for _ in range(2)]
        edit.complete()
        self.assertEqual(len(edit.paths), 1)
        self.assertIn("entities", edit.paths[0])
        self.assertEqual(encode(snapshot), encode(self.pig))
        ids = {tuple(e["UUID"]) for e in (self.pig, self.cow, self.pig["Passengers"][0])}
        for pig in copies:
            rider = pig["Passengers"][0]
            self.assertEqual(pig["Pos"], [17.75, 70, -0.875])
            self.assertEqual(rider["Pos"], [17.75, 70.875, -0.875])
            self.assertEqual(pig["leash"]["UUID"], self.cow["UUID"])
            self.assertEqual(rider["leash"]["UUID"], pig["UUID"])
            self.assertEqual(encode(pig["extra"]), encode(self.pig["extra"]))
            ids.update((tuple(pig["UUID"]), tuple(rider["UUID"])))
        self.assertEqual(len(ids), 7)
        self.assertEqual(self.save.save(), 1)
        fresh = MinecraftSave.load(self.dir)
        self.assertEqual(self.at(self.TARGET, fresh), list(map(encode, copies)))
        self.assertEqual(self.at(self.SOURCE, fresh), list(map(encode, [self.pig, self.cow])))

    def test_move_crosses_regions_in_one_edit_with_undo_after_save(self):
        edit = self.save.begin_edit()
        moved = self.save.move_entity(self.pig, self.TARGET)
        edit.complete()
        self.assertEqual(len(edit.paths), 2)
        self.assertTrue(all("entities" in path for path in edit.paths))
        self.assertEqual(moved["UUID"], self.pig["UUID"])
        self.assertEqual(moved["Passengers"][0]["UUID"], self.pig["Passengers"][0]["UUID"])
        self.assertEqual(moved["Passengers"][0]["Pos"], [17.75, 70.875, -0.875])
        self.assertEqual(self.at(self.SOURCE), [encode(self.cow)])
        self.assertEqual(self.at(self.TARGET), [encode(moved)])
        self.save.save()
        edit.undo()
        self.assertEqual(self.at(self.SOURCE), [encode(self.pig), encode(self.cow)])
        self.assertFalse(self.at(self.TARGET))
        edit.redo()
        self.assertEqual(self.at(self.TARGET), [encode(moved)])
        self.save.delete_entity(moved)
        self.assertFalse(self.at(self.TARGET))
        with self.assertRaises(NBTError):
            self.save.delete_entity(moved)

    def test_exact_pos_edits_shift_anchors_by_cell_and_riders_by_exact_delta(self):
        dim = self.save.dimension()
        stored = dim.entity_chunk(-1, 0).data["Entities"][0]
        stored["sleeping_pos"] = TagIntArray([-3, 64, 0])
        before = self.save.copy_entity(stored)
        draft = self.save.copy_entity(before)
        draft["Pos"][0] = TagDouble(0.25)
        moved = self.save.update_entity(before, draft)
        self.assertEqual(moved["Passengers"][0]["Pos"][0], 0.25)
        self.assertEqual(list(moved["sleeping_pos"]), [-2, 64, 0])
        self.assertEqual(self.at((0, 64, 1)), [encode(moved)])
        self.assertEqual(self.at(self.SOURCE), [encode(self.cow)])

    def test_exact_pos_edits_leave_explicit_rider_positions_alone(self):
        draft = self.save.copy_entity(self.pig)
        draft["Pos"][1] = TagDouble(66.25)
        draft["Passengers"][0]["Pos"][1] = TagDouble(67.5)
        updated = self.save.update_entity(self.pig, draft)
        self.assertEqual(encode(updated), encode(draft))
        self.assertEqual(self.at((-1, 66, 1)), [encode(updated)])

    def test_stale_reads_are_refused_even_when_only_the_nbt_type_changed(self):
        draft = self.save.copy_entity(self.pig)
        draft["Health"] = TagInt(6)
        updated = self.save.update_entity(self.pig, draft)
        for method, args in (
            (self.save.copy_entity, ()),
            (self.save.update_entity, (draft,)),
            (self.save.move_entity, (self.TARGET,)),
            (self.save.delete_entity, ()),
        ):
            with self.subTest(method=method.__name__), self.assertRaises(NBTError):
                method(self.pig, *args)
        self.assertEqual(self.at(self.SOURCE), [encode(updated), encode(self.cow)])
        self.assertFalse(self.at(self.TARGET))

    def test_ambiguous_identity_and_ambiguous_uuidless_tags_are_refused(self):
        entities = self.save.dimension().entity_chunk(-1, 0).data["Entities"]
        duplicate = self.save.copy_entity(self.pig)
        entities.append(duplicate)
        with self.assertRaises(NBTError):
            self.save.delete_entity(self.pig)
        for tag in (entities[0], duplicate):
            del tag["UUID"]
        with self.assertRaises(NBTError):
            self.save.delete_entity(duplicate)
        entities.pop()
        snapshot = self.save.copy_entity(duplicate)
        pasted = self.save.paste_entity(snapshot, self.TARGET)
        self.assertEqual(len(pasted["UUID"]), 4)
        self.assertNotIn("UUID", snapshot)

    def test_invalid_identity_and_position_changes_leave_no_edit(self):
        for key, value in (
            ("id", TagString("minecraft:cow")),
            ("UUID", self.cow["UUID"]),
            ("Pos", TagIntArray([0, 0, 0])),
            ("Pos", parse_snbt("[0.0d,1.0d]")),
        ):
            draft = self.save.copy_entity(self.pig)
            draft[key] = value
            with self.subTest(key=key), self.assertRaises(NBTError):
                self.save.update_entity(self.pig, draft)
        draft = self.save.copy_entity(self.pig)
        draft["Pos"][1] = TagDouble(float("nan"))
        with self.assertRaises(NBTError):
            self.save.update_entity(self.pig, draft)
        draft = self.save.copy_entity(self.pig)
        draft["Passengers"][0]["UUID"] = self.cow["UUID"]
        with self.assertRaises(NBTError):
            self.save.update_entity(self.pig, draft)
        draft["Passengers"][0]["UUID"] = self.pig["UUID"]
        with self.assertRaises(NBTError):
            self.save.paste_entity(draft, self.TARGET)
        self.assertEqual(self.save.save(), 0)

    def test_unavailable_targets_refuse_before_removing_source_or_creating_storage(self):
        dim = self.save.dimension()
        dim.chunk(1, -1).data["Status"] = TagString("minecraft:noise")
        for target in (self.TARGET, (500, 80, 500), (0, 320, 0), (0, -65, 0)):
            for write in (self.save.move_entity, self.save.paste_entity):
                with self.subTest(method=write.__name__, target=target), self.assertRaises(NBTError):
                    write(self.pig, target)
                self.assertIsNone(dim.entity_chunk(target[0] >> 4, target[2] >> 4))
        self.assertEqual(self.at(self.SOURCE), [encode(self.pig), encode(self.cow)])

    def test_corrupt_destination_is_not_replaced_by_an_empty_list(self):
        chunk = self.save.dimension().entity_chunk(1, -1, create=True, data_version=4903)
        for corrupt in (TagByte(7), TagList(element_type=TAG_INT)):
            chunk.data["Entities"] = corrupt
            original = encode(chunk.data)
            for write in (self.save.move_entity, self.save.paste_entity):
                with self.subTest(method=write.__name__, corrupt=corrupt), self.assertRaises(NBTError):
                    write(self.pig, self.TARGET)
                self.assertEqual(encode(chunk.data), original)
        self.assertEqual(self.at(self.SOURCE), [encode(self.pig), encode(self.cow)])

    def test_a_rider_identity_already_in_the_destination_refuses_the_whole_move(self):
        chunk = self.save.dimension().entity_chunk(1, -1, create=True, data_version=4903)
        chicken = make_entity("minecraft:chicken", self.TARGET, [9, 10, 11, 12])
        chunk.data["Entities"].append(chicken)
        with self.assertRaises(NBTError):
            self.save.move_entity(self.pig, self.TARGET)
        self.assertEqual(self.at(self.TARGET), [encode(chicken)])
        self.assertEqual(self.at(self.SOURCE), [encode(self.pig), encode(self.cow)])
