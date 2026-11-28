"""Vanilla structure files, held to the game's own ``StructureTemplate``.

``fixtures/structures.json`` is what ``tools/probe_structures.py`` got back
when it handed the game structure files this library wrote: each loaded by
the game, through its data fixer as the template manager does, and saved
again. The game's copy must read as the schematic that was written -- every
cell, block entity and entity -- and for a file already at the game's
version, the game must have saved back exactly what was written.
"""

from __future__ import annotations

import base64
import gzip
import json
import math
import os
import shutil
import sys
import tempfile
import unittest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from heaton_voxel import nbt  # noqa: E402
from heaton_voxel.nbt import (  # noqa: E402
    TAG_COMPOUND,
    TAG_DOUBLE,
    TAG_FLOAT,
    TAG_INT,
    NBTError,
    TagByte,
    TagCompound,
    TagDouble,
    TagFloat,
    TagInt,
    TagIntArray,
    TagList,
    TagString,
)
from heaton_voxel.schem import Schematic  # noqa: E402
from heaton_voxel.schem.structure import read_structure, structure_root  # noqa: E402
from heaton_voxel.snbt import to_snbt  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402

FIXTURE = os.path.join(_ROOT, "fixtures", "structures.json")
with open(FIXTURE, encoding="ascii") as _handle:
    _GAME = json.load(_handle)


def _root(text: str) -> TagCompound:
    return nbt.decode(base64.b64decode(text))[1]


def _cells(schematic: Schematic) -> dict:
    width, height, length = schematic.size
    return {(x, y, z): str(schematic.get_block(x, y, z).canonical())
            for x in range(width) for y in range(height) for z in range(length)}


def _world_entity(entity_id: str, x: float, y: float, z: float, serial: int,
                  **extra) -> TagCompound:
    """An entity as a chunk holds it, at a world position."""
    tag = TagCompound({
        "id": TagString(entity_id),
        "Pos": TagList([TagDouble(x), TagDouble(y), TagDouble(z)], TAG_DOUBLE),
        "Motion": TagList([TagDouble(0.0)] * 3, TAG_DOUBLE),
        "Rotation": TagList([TagFloat(0.0), TagFloat(0.0)], TAG_FLOAT),
        "UUID": TagIntArray([7, 8, 9, serial]),
    })
    tag.update(extra)
    return tag


def _captured(corner, entities, *, data_version: int) -> TagCompound:
    """A structure file as the game's ``StructureTemplate.fillEntityList``
    writes one when its corner stands at ``corner`` in the world: every
    entity's ``nbt`` exactly as the world held it, world positions and all,
    its ``pos`` its position less the corner, and its ``blockPos`` a
    painting's own block less the corner, or else the block ``pos`` is in.
    The cells are the walls and the fence the entities below hang on."""
    rows = []
    for data in entities:
        pos = [float(data["Pos"][axis]) - corner[axis] for axis in range(3)]
        if str(data["id"]) == "minecraft:painting":
            block = [int(data["block_pos"][axis]) - corner[axis] for axis in range(3)]
        else:
            block = [math.floor(v) for v in pos]
        rows.append(TagCompound({
            "pos": TagList([TagDouble(v) for v in pos], TAG_DOUBLE),
            "blockPos": TagList([TagInt(v) for v in block], TAG_INT),
            "nbt": data,
        }))

    def cell(x, y, z, state):
        return TagCompound({"pos": TagList([TagInt(x), TagInt(y), TagInt(z)], TAG_INT),
                            "state": TagInt(state)})
    name = "id" if data_version >= 5006 else "Name"
    return TagCompound({
        "size": TagList([TagInt(6), TagInt(5), TagInt(6)], TAG_INT),
        "entities": TagList(rows, TAG_COMPOUND),
        "blocks": TagList([cell(2, 1, 4, 0), cell(1, 2, 0, 0), cell(2, 2, 0, 0),
                           cell(1, 3, 0, 0), cell(2, 3, 0, 0), cell(4, 1, 1, 1),
                           cell(3, 1, 2, 1)], TAG_COMPOUND),
        "palette": TagList([TagCompound({name: TagString("minecraft:stone")}),
                            TagCompound({name: TagString("minecraft:oak_fence")})],
                           TAG_COMPOUND),
        "DataVersion": TagInt(data_version),
    })


def _unsaved(corner, x: float, y: float, z: float) -> TagCompound:
    """The entry ``fillEntityList`` keeps for a rider standing at a world
    position: its ``pos`` and ``blockPos`` as for any entity, and ``nbt``
    empty, since ``Entity.save`` writes nothing for a passenger -- its vehicle
    carries it in ``Passengers``."""
    pos = [x - corner[0], y - corner[1], z - corner[2]]
    return TagCompound({
        "pos": TagList([TagDouble(v) for v in pos], TAG_DOUBLE),
        "blockPos": TagList([TagInt(math.floor(v)) for v in pos], TAG_INT),
        "nbt": TagCompound(),
    })


#: Where the game stood the structures below when it saved them: far from
#: the origin on every axis, as anything saved in a played world is.
_CORNER = (-1234, 63, 5678)


def _captured_riders() -> TagCompound:
    """A chicken jockey in a minecart, captured at ``_CORNER`` by 26.3 as the
    game captures riders: the minecart's ``nbt`` holds the chicken in its
    ``Passengers`` and the chicken holds the baby zombie in its own, each
    rider's ``Pos`` its vehicle's x and z at its own height; and each rider
    has an entry of its own whose ``nbt`` is empty, one listed before the
    minecart and one after, since the game lists them in no set order."""
    x0, y0, z0 = _CORNER
    zombie = _world_entity("minecraft:zombie", x0 + 0.5, y0 + 1.6875, z0 + 0.5, 3,
                           IsBaby=TagByte(1))
    chicken = _world_entity("minecraft:chicken", x0 + 0.5, y0 + 1.25, z0 + 0.5, 2,
                            Passengers=TagList([zombie], TAG_COMPOUND))
    cart = _world_entity("minecraft:minecart", x0 + 0.5, y0 + 1.0625, z0 + 0.5, 1,
                         Passengers=TagList([chicken], TAG_COMPOUND))
    root = _captured(_CORNER, [cart], data_version=5023)
    root["entities"].insert(0, _unsaved(_CORNER, x0 + 0.5, y0 + 1.25, z0 + 0.5))
    root["entities"].append(_unsaved(_CORNER, x0 + 0.5, y0 + 1.6875, z0 + 0.5))
    return root


def _captured_today() -> TagCompound:
    """An item frame, a two-by-two painting, a leash knot and a villager
    asleep, captured at ``_CORNER`` by 26.3, each positioned as the game
    positions it: a frame 0.46875 off the center of its block toward the
    wall, a painting's center a half block along each even side, a knot
    0.375 up its fence."""
    x0, y0, z0 = _CORNER
    return _captured(_CORNER, [
        _world_entity("minecraft:item_frame", x0 + 2.5, y0 + 1.5, z0 + 3.96875, 1,
                      Facing=TagByte(2), block_pos=TagIntArray([x0 + 2, y0 + 1, z0 + 3]),
                      Item=TagCompound({"id": TagString("minecraft:filled_map"),
                                        "count": TagInt(1)})),
        _world_entity("minecraft:painting", x0 + 2.0, y0 + 3.0, z0 + 1.03125, 2,
                      facing=TagByte(0), variant=TagString("minecraft:bust"),
                      block_pos=TagIntArray([x0 + 1, y0 + 2, z0 + 1])),
        _world_entity("minecraft:leash_knot", x0 + 4.5, y0 + 1.375, z0 + 1.5, 3,
                      block_pos=TagIntArray([x0 + 4, y0 + 1, z0 + 1])),
        _world_entity("minecraft:villager", x0 + 3.5, y0 + 1.5625, z0 + 4.5, 4,
                      sleeping_pos=TagIntArray([x0 + 3, y0 + 1, z0 + 4])),
    ], data_version=5023)


class GameAgreementTests(unittest.TestCase):
    def test_the_fixture_is_the_game_s(self):
        self.assertEqual(_GAME["game"], "26.3")
        self.assertEqual(len(_GAME["cases"]), 5)

    def test_the_game_s_copy_reads_as_what_was_written(self):
        for row in _GAME["cases"]:
            with self.subTest(case=row["name"]):
                written = read_structure(Schematic, _root(row["written"]), row["name"])
                saved = read_structure(Schematic, _root(row["game"]), row["name"])
                self.assertEqual(saved.size, written.size)
                self.assertEqual(_cells(saved), _cells(written))
                self.assertEqual({k: to_snbt(v) for k, v in saved.block_entities.items()},
                                 {k: to_snbt(v) for k, v in written.block_entities.items()})
                self.assertEqual([to_snbt(e) for e in saved.entities],
                                 [to_snbt(e) for e in written.entities])

    def test_at_the_game_s_version_the_game_saves_back_what_was_written(self):
        for row in _GAME["cases"]:
            ours, game = _root(row["written"]), _root(row["game"])
            if int(ours["DataVersion"]) != _GAME["data_version"]:
                continue
            with self.subTest(case=row["name"]):
                self.assertEqual(to_snbt(ours), to_snbt(game))

    def test_a_file_before_26_3_is_upgraded_by_the_game_to_the_same_cells(self):
        row = next(r for r in _GAME["cases"] if "before 26.3" in r["name"])
        ours, game = _root(row["written"]), _root(row["game"])
        self.assertIn("Name", ours["palette"][0])
        self.assertIn("id", game["palette"][0])
        self.assertEqual(int(game["DataVersion"]), _GAME["data_version"])

    def test_a_file_of_several_palettes_reads_the_first(self):
        row = next(r for r in _GAME["cases"] if "palettes" in r["name"])
        schematic = read_structure(Schematic, _root(row["game"]), row["name"])
        self.assertEqual(schematic.source_palettes, 2)
        self.assertEqual([str(schematic.get_block(x, 0, 0)) for x in range(2)],
                         ["minecraft:stone", "minecraft:dirt"])


class FormatTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.mkdtemp(prefix="heaton-voxel-structure-")
        self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)

    def test_a_cell_left_out_is_a_structure_void_and_back(self):
        schematic = Schematic(2, 1, 1, 5023)
        schematic.set_block(0, 0, 0, "minecraft:structure_void")
        schematic.set_block(1, 0, 0, "minecraft:stone")
        root = structure_root(schematic)
        self.assertEqual(len(root["blocks"]), 1)
        self.assertEqual([str(s.get("id")) for s in root["palette"]], ["minecraft:stone"])
        path = os.path.join(self.directory, "a.nbt")
        schematic.save(path)
        with open(path, "rb") as handle:
            self.assertEqual(handle.read(2), b"\x1f\x8b")          # gzip, as the game writes
        back = Schematic.load(path)
        self.assertEqual(back.source_format, "structure")
        self.assertEqual(str(back.get_block(0, 0, 0)), "minecraft:structure_void")

    def test_a_state_is_written_with_every_property_in_the_codec_of_its_version(self):
        for version, key, props in ((5023, "id", "properties"), (4903, "Name", "Properties")):
            schematic = Schematic(1, 1, 1, version)
            schematic.set_block(0, 0, 0, "minecraft:oak_stairs[facing=east]")
            entry = structure_root(schematic)["palette"][0]
            self.assertEqual(str(entry[key]), "minecraft:oak_stairs")
            self.assertEqual(dict((k, str(v)) for k, v in entry[props].items()),
                             {"facing": "east", "half": "bottom", "shape": "straight",
                              "waterlogged": "false"})

    def test_it_pastes_leaving_its_voids_as_the_world_has_them(self):
        from test_create_chunks import _world

        world = _world(4903)
        self.addCleanup(shutil.rmtree, world, ignore_errors=True)
        save = MinecraftSave.load(world)
        save.create_chunks((640, 0, 640), (640, 0, 640))
        save.fill((640, 60, 640), (642, 60, 640), "minecraft:dirt")
        schematic = Schematic(3, 1, 1, 4903)
        schematic.set_block(0, 0, 0, "minecraft:stone")
        schematic.set_block(1, 0, 0, "minecraft:structure_void")
        path = os.path.join(self.directory, "piece.nbt")
        schematic.save(path)
        result = save.import_schem(path, (640, 60, 640))
        self.assertEqual((result.voids_skipped, result.blocks_pasted), (1, 2))
        self.assertEqual([str(save.get_block(x, 60, 640)) for x in (640, 641, 642)],
                         ["minecraft:stone", "minecraft:dirt", "minecraft:air"])
        save.import_schem(path, (640, 60, 640), paste_voids=True)
        self.assertEqual(str(save.get_block(641, 60, 640)), "minecraft:structure_void")

    def test_biomes_have_nowhere_to_go(self):
        schematic = Schematic(1, 1, 1, 5023)
        schematic.fill_biomes("minecraft:plains")
        with self.assertRaisesRegex(NBTError, "nowhere to keep biomes"):
            schematic.save(os.path.join(self.directory, "b.nbt"))

    def test_refusals_name_their_reason(self):
        bad = structure_root(Schematic(1, 1, 1, 5023))
        bad["blocks"][0]["state"] = nbt.TagInt(9)
        with self.assertRaisesRegex(NBTError, "palette entry 9"):
            read_structure(Schematic, bad, "bad")
        old = structure_root(Schematic(1, 1, 1, 5023))
        old["DataVersion"] = nbt.TagInt(2586)
        with self.assertRaisesRegex(NBTError, "predates"):
            read_structure(Schematic, old, "old")
        del old["DataVersion"]
        with self.assertRaisesRegex(NBTError, "no DataVersion"):
            read_structure(Schematic, old, "none")

    def test_a_structure_file_is_told_from_a_schem_by_what_it_holds(self):
        schematic = Schematic(1, 1, 1, 5023)
        path = os.path.join(self.directory, "misnamed.schem")
        with open(path, "wb") as handle:
            handle.write(gzip.compress(nbt.encode(structure_root(schematic))))
        self.assertEqual(Schematic.load(path).source_format, "structure")


class CapturedEntityTests(unittest.TestCase):
    """An entity in a structure the game saved stores the world positions
    it had then; ``placeEntities`` (26.3) writes ``Pos`` from the entry's
    ``pos`` and ``block_pos`` from its ``blockPos``, and nothing else. The
    game's own abandoned camps ship cushions this way: ``campsite_forest_4``
    has one at ``pos`` (3.5, 2.9375, 1.5), ``blockPos`` (3, 2, 1), whose
    ``block_pos`` is (-108, -61, 88), where it was saved (read 2026-11-28)."""

    def setUp(self):
        self.directory = tempfile.mkdtemp(prefix="heaton-voxel-structure-")
        self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)

    def read(self, root: TagCompound) -> list:
        return read_structure(Schematic, root, "captured").entities

    @staticmethod
    def floats(tag) -> list:
        return [float(v) for v in tag]

    @staticmethod
    def ints(tag) -> list:
        return [int(v) for v in tag]

    def test_an_attached_entity_is_on_the_block_the_game_places_it_on(self):
        frame, painting, knot, villager = self.read(_captured_today())
        self.assertEqual(self.floats(frame["Pos"]), [2.5, 1.5, 3.96875])
        self.assertEqual(self.ints(frame["block_pos"]), [2, 1, 3])
        self.assertEqual(self.ints(knot["block_pos"]), [4, 1, 1])
        self.assertEqual(self.floats(knot["Pos"]), [4.5, 1.375, 1.5])
        # A painting's block is its own, not the block its center is in:
        # half a block up and east of this one's corner block is (2, 3, 1).
        self.assertEqual(self.floats(painting["Pos"]), [2.0, 3.0, 1.03125])
        self.assertEqual(self.ints(painting["block_pos"]), [1, 2, 1])
        # What the game keeps as it stands, the reader keeps too.
        self.assertEqual(int(frame["Facing"]), 2)
        self.assertEqual(str(frame["Item"]["id"]), "minecraft:filled_map")
        self.assertEqual(self.ints(frame["UUID"]), [7, 8, 9, 1])
        self.assertEqual(str(painting["variant"]), "minecraft:bust")

    def test_a_position_the_game_leaves_is_counted_from_the_corner(self):
        villager = self.read(_captured_today())[3]
        self.assertEqual(self.floats(villager["Pos"]), [3.5, 1.5625, 4.5])
        self.assertEqual(self.ints(villager["sleeping_pos"]), [3, 1, 4])

    def test_before_4314_the_block_is_tile_x_y_z_and_a_leash_x_y_z(self):
        corner = (812, -37, -2048)
        x0, y0, z0 = corner
        root = _captured(corner, [
            _world_entity("minecraft:item_frame", x0 + 1.03125, y0 + 2.5, z0 + 1.5, 1,
                          Facing=TagByte(5), TileX=TagInt(x0 + 1), TileY=TagInt(y0 + 2),
                          TileZ=TagInt(z0 + 1)),
            _world_entity("minecraft:leash_knot", x0 + 3.5, y0 + 1.375, z0 + 2.5, 2,
                          TileX=TagInt(x0 + 3), TileY=TagInt(y0 + 1), TileZ=TagInt(z0 + 2)),
            _world_entity("minecraft:cow", x0 + 4.5, y0 + 1.0, z0 + 4.5, 3,
                          Leash=TagCompound({"X": TagInt(x0 + 3), "Y": TagInt(y0 + 1),
                                             "Z": TagInt(z0 + 2)})),
        ], data_version=3700)
        frame, knot, cow = self.read(root)
        self.assertEqual([int(frame[k]) for k in ("TileX", "TileY", "TileZ")], [1, 2, 1])
        self.assertEqual([int(knot[k]) for k in ("TileX", "TileY", "TileZ")], [3, 1, 2])
        self.assertEqual([int(cow["Leash"][k]) for k in "XYZ"], [3, 1, 2])
        self.assertEqual(self.floats(cow["Pos"]), [4.5, 1.0, 4.5])

    def test_a_rider_is_its_vehicle_s_and_its_own_empty_entry_is_skipped(self):
        (cart,) = self.read(_captured_riders())
        self.assertEqual(str(cart["id"]), "minecraft:minecart")
        (chicken,) = cart["Passengers"]
        (zombie,) = chicken["Passengers"]
        self.assertEqual((str(chicken["id"]), str(zombie["id"])),
                         ("minecraft:chicken", "minecraft:zombie"))
        # Moved with the vehicle, counted from the corner it was saved at.
        self.assertEqual(self.floats(chicken["Pos"]), [0.5, 1.25, 0.5])
        self.assertEqual(self.floats(zombie["Pos"]), [0.5, 1.6875, 0.5])
        self.assertEqual(int(zombie["IsBaby"]), 1)

    def test_a_rider_is_pasted_on_its_vehicle(self):
        from test_create_chunks import _world

        world = _world(5023)
        self.addCleanup(shutil.rmtree, world, ignore_errors=True)
        save = MinecraftSave.load(world)
        save.create_chunks((640, 0, 640), (655, 0, 655))
        path = os.path.join(self.directory, "riders.nbt")
        with open(path, "wb") as handle:
            handle.write(gzip.compress(nbt.encode(_captured_riders())))
        result = save.import_schem(path, (640, 70, 641))
        self.assertEqual((result.entities_added, result.entities_skipped), (1, []))
        (found,) = save.entities_in((640, 60, 640), (655, 90, 655)).entities
        cart = found[4]
        self.assertEqual(self.floats(cart["Pos"]), [640.5, 71.0625, 641.5])
        (chicken,) = cart["Passengers"]
        (zombie,) = chicken["Passengers"]
        self.assertEqual(self.floats(chicken["Pos"]), [640.5, 71.25, 641.5])
        self.assertEqual(self.floats(zombie["Pos"]), [640.5, 71.6875, 641.5])
        # Each rider is a new entity, as its vehicle is.
        self.assertNotEqual(self.ints(chicken["UUID"]), [7, 8, 9, 2])
        self.assertNotEqual(self.ints(zombie["UUID"]), [7, 8, 9, 3])

    def test_an_entity_with_no_id_is_refused_unless_its_nbt_is_empty(self):
        # The game never writes an entry without nbt, nor nbt that holds
        # something and no id; its loader would drop the first and skip the
        # second when placing, and neither is the record of a rider.
        for change in ("no nbt", "nbt with no id"):
            with self.subTest(change=change):
                root = _captured_riders()
                entry = root["entities"][1]
                if change == "no nbt":
                    del entry["nbt"]
                else:
                    del entry["nbt"]["id"]
                with self.assertRaisesRegex(NBTError, r"an entity at \(0\.5, 1\.0625, 0\.5\) "
                                                      r"has no id"):
                    self.read(root)

    def test_a_read_then_a_write_is_what_the_game_would_write(self):
        schematic = read_structure(Schematic, _captured_today(), "captured")
        root = structure_root(schematic)
        self.assertEqual([self.ints(e["blockPos"]) for e in root["entities"]],
                         [[2, 1, 3], [1, 2, 1], [4, 1, 1], [3, 1, 4]])
        for entry in root["entities"]:
            self.assertEqual(self.floats(entry["pos"]), self.floats(entry["nbt"]["Pos"]))
        again = read_structure(Schematic, root, "again")
        self.assertEqual([to_snbt(e) for e in again.entities],
                         [to_snbt(e) for e in schematic.entities])

    def test_a_paste_writes_the_blocks_the_game_writes(self):
        from test_create_chunks import _world

        world = _world(5023)
        self.addCleanup(shutil.rmtree, world, ignore_errors=True)
        save = MinecraftSave.load(world)
        save.create_chunks((640, 0, 640), (655, 0, 655))
        path = os.path.join(self.directory, "captured.nbt")
        with open(path, "wb") as handle:
            handle.write(gzip.compress(nbt.encode(_captured_today())))
        at = (640, 70, 641)
        result = save.import_schem(path, at)
        self.assertEqual((result.entities_added, result.entities_skipped), (4, []))
        found = {identity: tag for identity, _x, _y, _z, tag in
                 save.entities_in((640, 60, 640), (655, 90, 655)).entities}
        for entity_id, block in (("minecraft:item_frame", (2, 1, 3)),
                                 ("minecraft:painting", (1, 2, 1)),
                                 ("minecraft:leash_knot", (4, 1, 1))):
            with self.subTest(entity=entity_id):
                self.assertEqual(self.ints(found[entity_id]["block_pos"]),
                                 [b + a for b, a in zip(block, at)])
        self.assertEqual(self.floats(found["minecraft:item_frame"]["Pos"]),
                         [642.5, 71.5, 644.96875])
        self.assertEqual(self.ints(found["minecraft:villager"]["sleeping_pos"]),
                         [643, 71, 645])

    def test_an_attached_entity_with_no_block_pos_entry_is_refused(self):
        root = _captured_today()
        del root["entities"][0]["blockPos"]
        with self.assertRaisesRegex(NBTError,
                                    "item_frame .* attached to a block, and its blockPos"):
            self.read(root)
        root = _captured_today()
        del root["entities"][3]["blockPos"]          # a villager needs none
        self.assertEqual(len(self.read(root)), 4)

    def test_an_entity_storing_no_position_is_left_as_the_file_says(self):
        root = _captured_today()
        for entry in root["entities"]:
            del entry["nbt"]["Pos"]
        frame, _painting, _knot, villager = self.read(root)
        self.assertEqual(self.floats(frame["Pos"]), [2.5, 1.5, 3.96875])
        self.assertEqual(self.ints(frame["block_pos"]), [2, 1, 3])
        x0, y0, z0 = _CORNER
        self.assertEqual(self.ints(villager["sleeping_pos"]), [x0 + 3, y0 + 1, z0 + 4])


if __name__ == "__main__":
    unittest.main()
