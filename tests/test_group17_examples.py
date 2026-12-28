"""Tests for the two examples that lay the later track's group 17, the iron
farm and the portal: ``examples/iron_farm.py`` and
``examples/portal_gold_farm.py``.

Each is one call of ``examples/lamp_switch.py``'s ``lay``, so the worksite,
the protected ring, the name guards, the take-out and the exit status are
that example's and held there; what is held here is what each adds, over
``tests/machine_scene.py``'s 26.4.1 stone scene at (8, 8), against the
shipped verdict table, nothing patched:

* the iron farm, stocked: its three villagers and its zombie on the disk
  where ``IronFarm.stock`` stands them, each villager of its biome's type and
  its ``last_slept`` the scene's own ``Data.Time``; ``--empty``, none; a
  second session with ``--y`` writing nothing and bringing nobody, or only
  who is missing; and its refusals -- a farm at ``--at`` with no ``--y``, a
  bed, a bell or a villager within 64 blocks or loose in its own box, a chunk
  of that reach that cannot be read, a ``level.dat`` with no ``Time`` -- each
  exit 2 with nothing said before it and nothing written;
* the portal farm at 21 (``run``) and 6 (``tiled``): the portal said to be
  real, the world's own rate, the ``/summon`` line at the portal's far bottom
  corner; and the same second session.

Unless a test says it stands in the farm's own box, a bed, a villager or a
broken chunk is stood in chunk (2, 2), past anything the farm writes or its
worksite holds, so nothing but the example's own reading of the 64 blocks
round it finds one.
"""

from __future__ import annotations

import os
import sys
import unittest
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)
sys.path.insert(0, os.path.join(_ROOT, "examples"))

import iron_farm  # noqa: E402
import portal_gold_farm  # noqa: E402

from heaton_voxel.craft.block_registry import BLOCK_IDS  # noqa: E402
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines.goldfarm import (  # noqa: E402
    PortalGoldFarm)
from heaton_voxel.craft.build.machines.ironfarm import (  # noqa: E402
    IronFarm)
from heaton_voxel.craft.build.machines.stock import (  # noqa: E402
    IRON_GOLEM, VILLAGER, ZOMBIE, ZOMBIFIED_PIGLIN)
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.nbt import (  # noqa: E402
    NBT, TagCompound, TagInt, TagList, TagLong, TagString)
from heaton_voxel.world import MinecraftSave  # noqa: E402
from tests import machine_scene  # noqa: E402
from tests.machine_scene import (  # noqa: E402
    ENTITY_DIR, FLOOR, REGION_DIR, regions)
from tests.test_group11_writer import rules_file  # noqa: E402
from tests.test_group16_examples import DRY, _SessionCase  # noqa: E402
from tests.test_group16_writer import level_difficulty  # noqa: E402

STONE, AIR = "minecraft:stone", "minecraft:air"
ANDESITE = "minecraft:andesite"

TURNS = [(facing, mirrored) for facing in ("south", "west", "north", "east")
         for mirrored in (False, True)]


def level_data(directory, change) -> None:
    """The scene's ``level.dat`` saved with ``change`` made to its
    ``Data``."""
    path = os.path.join(directory, "level.dat")
    level = NBT.load(path)
    change(level.root["Data"])
    level.save(path)


def spoil(directory, folder, chunk) -> None:
    """The stored bytes of ``chunk``, in the region file of ``folder`` that
    holds it, written over: a chunk that is there and does not read."""
    x, z = chunk
    path = os.path.join(directory, folder, f"r.{x >> 5}.{z >> 5}.mca")
    with open(path, "r+b") as handle:
        handle.seek(4 * ((x & 31) + 32 * (z & 31)))
        offset = int.from_bytes(handle.read(3), "big")
        assert offset
        handle.seek(offset * 4096 + 5)
        handle.write(b"\xff" * 64)


class _FarmCase(_SessionCase):
    """A session at (8, 8), and one laid there before."""

    #: ``{the rule's arguments: the world it saved}``, once a process.
    _files: dict = {}

    def at(self, directory, *argv) -> tuple:
        return self.main(directory, "--at", 8, 8, *argv)

    def refused(self, directory, *pieces, argv=(), first=False):
        return self.assertRefused(directory, *pieces,
                                  argv=("--at", 8, 8, *argv), first=first)

    def standing(self, *argv) -> str:
        """A fresh copy of the scene with the farm of ``argv`` saved in
        it."""
        key = (self.example.__name__, argv)
        if key not in self._files:
            directory, _ = self.scene()
            code, said, err = self.at(directory, *argv, "--write")
            self.assertEqual((code, err), (0, ""), said)
            self._files[key] = machine_scene._listing(directory)
        return self.made(self._files[key])

    def doorstep(self, *argv) -> tuple:
        """The world cell of the floor block a dry run has the writer walk
        from."""
        directory, _ = self.scene()
        with mock.patch.object(Builder, "machine", autospec=True,
                               side_effect=Builder.machine) as machine:
            code, said, err = self.at(directory, *argv)
        self.assertEqual((code, err), (0, ""), said)
        (call,) = machine.call_args_list
        return call.kwargs["doorstep"]

    def assertWritesNothing(self, directory, *argv) -> str:
        """A second session with ``argv``, saved, changing no region file and
        no entity file."""
        before = regions(directory)
        code, said, err = self.at(directory, *argv, "--name", "again",
                                  "--write")
        self.assertEqual((code, err), (0, ""), said)
        self.assertIn(": 0 written, ", said)
        self.assertIn("entities written: 0 (0 already standing)", said)
        self.assertIn("the session changed 0 blocks", said)
        self.assertSaved(directory, said, "again")
        self.assertLeftAsFound(directory, before)
        return said


# -- the iron farm ----------------------------------------------------------


class IronCase(_FarmCase):
    example = iron_farm

    #: What a session with no ``--y`` over the farm at (8, 8) is told.
    LAID_BEFORE = ("an iron farm laid before stands at --at, its chest at "
                   "(7, 64, 17), on the floor at y 63; name --y 63, the "
                   "floor it stands on")
    #: Where the stock stands at (8, 8), facing south.
    VILLAGERS = [(9, 72, 11), (10, 72, 13), (10, 72, 14)]
    ZOMBIE_AT = (9, 72, 8)
    #: A cell on the scene's floor in chunk (2, 2), 35 blocks off the farm.
    FAR = (40, FLOOR + 1, 40)
    #: A cell on that floor inside the farm's box, under its room, which the
    #: farm neither lays nor claims.
    UNDER = (7, FLOOR + 1, 7)

    def placed(self, facing="south", mirrored=False):
        return IronFarm().turned(Frame((8, FLOOR, 8), facing,
                                       mirrored=mirrored))

    def lives(self, directory) -> dict:
        """``{kind: [(cell, tag), ...]}`` of everything on the disk of the
        scene, each by the cell it stands in."""
        found: dict = {}
        for kind, x, y, z, tag in MinecraftSave.load(directory).entities_in(
                (-16, -64, -16), (47, 319, 47), keep_loaded=True).entities:
            cell = (int(x // 1), int(y // 1), int(z // 1))
            found.setdefault(kind, []).append((cell, tag))
        return found

    def cells(self, directory) -> dict:
        return {kind: sorted(cell for cell, _ in stood)
                for kind, stood in self.lives(directory).items()}


class IronFarmTests(IronCase):
    def test_a_dry_run_says_it_all_and_writes_nothing(self):
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.at(directory)
        self.assertEqual((code, err), (0, ""), said)
        lines = said.splitlines()
        self.assertEqual(lines[0], (
            "iron farm at ((7, 63, 7), (12, 78, 18)), facing south, on "
            "minecraft:stone: hash class 15; it holds no dust and no piston, "
            "so a verdict of it covers every site; it is laid stocked: the "
            "session brings in what its pens lack of three villagers and a "
            "zombie with no AI, and the zombie is real: never open its cell"))
        self.assertIn("proof: run, 26.4.1: ", said)
        self.assertIn(
            "brought a plains villager at (9, 72, 11), a plains villager at "
            "(10, 72, 13), a plains villager at (10, 72, 14), a zombie at "
            "(9, 72, 8); each villager is stored as having slept", said)
        self.assertIn("open the chest at (7, 64, 17) standing on "
                      "(6, 63, 17); ", said)
        self.assertIn("a second session over this farm names --y 63, ", said)
        self.assertIn("another --name -- iron-farm-again, say -- ", said)
        for line in IronFarm().describe().splitlines():
            (self.assertNotIn if line.startswith("It is laid empty")
             else self.assertIn)(line, said)
        self.assertEqual(lines[-1], DRY)
        self.assertLeftAsFound(directory, before)
        self.assertFalse(os.path.exists(os.path.join(directory,
                                                     "worksites")))

    def test_it_is_laid_stocked(self):
        """Who is on the disk, where, and with which tags: every key of the
        stock's own, and the scene's game time on each villager."""
        directory = self.standing()
        time = NBT.load(os.path.join(directory, "level.dat")).root[
            "Data"]["Time"]
        lives = self.lives(directory)
        self.assertEqual(self.cells(directory),
                         {VILLAGER: self.VILLAGERS, ZOMBIE: [self.ZOMBIE_AT]})
        for _, tag in lives[VILLAGER]:
            slept = tag["Brain"]["memories"]["minecraft:last_slept"]["value"]
            self.assertIsInstance(slept, TagLong)
            self.assertEqual(int(slept), int(time))
            self.assertEqual(
                {key: str(value) for key, value in
                 tag["VillagerData"].items()},
                {"profession": "minecraft:none", "level": "1",
                 "type": "minecraft:plains"})
            self.assertEqual([float(v) % 1 for v in tag["Pos"]],
                             [0.5, 0.0, 0.5])
        ((_, tag),) = lives[ZOMBIE]
        self.assertEqual({key: int(tag[key]) for key in (
            "NoAI", "PersistenceRequired", "IsBaby", "CanPickUpLoot")},
            {"NoAI": 1, "PersistenceRequired": 1, "IsBaby": 0,
             "CanPickUpLoot": 0})
        self.assertEqual(
            self.placed().verify(MinecraftSave.load(directory),
                                 at_rest=True), [])

    def test_each_is_typed_by_the_biome_at_its_own_feet(self):
        directory, save = self.scene()
        save.fill_biome((8, 72, 12), (11, 75, 15), "minecraft:desert")
        save.save()
        code, said, err = self.at(directory, "--write")
        self.assertEqual((code, err), (0, ""), said)
        self.assertEqual(
            sorted((cell, str(tag["VillagerData"]["type"]))
                   for cell, tag in self.lives(directory)[VILLAGER]),
            [((9, 72, 11), "minecraft:plains"),
             ((10, 72, 13), "minecraft:desert"),
             ((10, 72, 14), "minecraft:desert")])
        self.assertIn("a desert villager at (10, 72, 13)", said)

    def test_it_is_laid_empty(self):
        """``--empty`` brings nobody and asks no game time; a second session
        without it, as its words say, brings all four and changes no
        block."""
        directory, _ = self.scene()
        level_data(directory, lambda data: data.pop("Time"))
        code, said, err = self.at(directory, "--empty", "--write")
        self.assertEqual((code, err), (0, ""), said)
        self.assertIn("; it is laid empty, no villager and no zombie "
                      "brought: ", said.splitlines()[0])
        self.assertIn("the zombie is real", said.splitlines()[0])
        self.assertIn("proof: run, 26.4.1: ", said)
        self.assertNotIn("\nbrought ", said)
        self.assertEqual(self.lives(directory), {})

        level_data(directory, lambda data: data.update(Time=TagLong(77)))
        blocks = dict(regions(directory))
        code, said, err = self.at(directory, "--y", FLOOR, "--name", "again",
                                  "--write")
        self.assertEqual((code, err), (0, ""), said)
        self.assertEqual(self.cells(directory),
                         {VILLAGER: self.VILLAGERS, ZOMBIE: [self.ZOMBIE_AT]})
        self.assertIn("at the save's own game time, 77, ", said)
        self.assertTrue(dict(regions(directory)) == blocks)

    def test_a_second_session_writes_nothing_and_brings_nobody(self):
        directory = self.standing()
        said = self.assertWritesNothing(directory, "--y", FLOOR)
        self.assertIn("livestock, left as they stand: 4 mobs in its pens",
                      said)
        self.assertIn("brought nobody: 3 villagers and 1 zombie stand in "
                      "its pens already", said)
        self.assertEqual(len(self.lives(directory)[VILLAGER]), 3)

    def test_a_fourth_villager_in_its_pens_is_counted(self):
        directory = self.standing()
        save = MinecraftSave.load(directory)
        self.assertTrue(save.spawn_entity(VILLAGER, 9.5, 72.0, 12.5))
        save.save()
        code, said, err = self.at(directory, "--y", FLOOR, "--name", "again")
        self.assertEqual((code, err), (0, ""), said)
        self.assertIn("brought nobody: 4 villagers and 1 zombie stand in its "
                      "pens already", said)

    def test_one_is_brought_back_to_the_cell_it_left(self):
        """The last of the stock's cells, the others' still stood in."""
        directory = self.standing()
        save = MinecraftSave.load(directory)
        chunk = save.dimension(None).entity_chunk(0, 0)
        kept = [tag for tag in chunk.data["Entities"]
                if float(tag["Pos"][2]) != 14.5]
        self.assertEqual(len(kept), 3)
        chunk.data["Entities"] = TagList(kept, element_type=TagCompound.ID)
        save.save()
        code, said, err = self.at(directory, "--y", FLOOR, "--name", "again")
        self.assertEqual((code, err), (0, ""), said)
        self.assertIn("\nbrought a plains villager at (10, 72, 14); each",
                      said)

    def test_a_zombie_under_the_room_is_none_of_its_stock(self):
        directory, save = self.scene()
        x, y, z = self.UNDER
        self.assertTrue(save.spawn_entity(ZOMBIE, x + 0.5, float(y), z + 0.5))
        save.save()
        code, said, err = self.at(directory)
        self.assertEqual((code, err), (0, ""), said)
        self.assertIn(", a zombie at (9, 72, 8); each villager", said)

    def test_it_is_walked_from_west_of_the_chests_stand(self):
        self.assertEqual(self.doorstep(),
                         self.placed().world_cell((-3, -1, 9)))

    def test_a_second_session_brings_only_who_is_missing(self):
        """A villager gone, one that walked onto another's spot, a golem in
        the drop: one more villager, where nobody stands."""
        directory = self.standing()
        save = MinecraftSave.load(directory)
        for _, x, y, z, tag in save.entities_in(
                *self.placed().box(), ids=VILLAGER,
                keep_loaded=True).entities:
            if z == 11.5:
                tag["Pos"] = type(tag["Pos"])(
                    [type(tag["Pos"][0])(v) for v in (10.5, 72.0, 14.3)],
                    element_type=tag["Pos"].element_type)
        chunk = save.dimension(None).entity_chunk(0, 0)
        kept = [tag for tag in chunk.data["Entities"]
                if float(tag["Pos"][2]) != 13.5]
        self.assertEqual(len(kept), 3)
        chunk.data["Entities"] = TagList(kept, element_type=TagCompound.ID)
        self.assertTrue(save.spawn_entity(IRON_GOLEM, 9.5, 68.0, 17.0))
        save.save()
        code, said, err = self.at(directory, "--y", FLOOR, "--name", "again",
                                  "--write")
        self.assertEqual((code, err), (0, ""), said)
        self.assertIn("\nbrought a plains villager at (9, 72, 11); each",
                      said)
        self.assertEqual(self.cells(directory), {
            VILLAGER: [(9, 72, 11), (10, 72, 14), (10, 72, 14)],
            ZOMBIE: [self.ZOMBIE_AT], IRON_GOLEM: [(9, 68, 17)]})

    def test_only_a_zombie_brought_says_nothing_of_sleep(self):
        directory = self.standing()
        save = MinecraftSave.load(directory)
        chunk = save.dimension(None).entity_chunk(0, 0)
        chunk.data["Entities"] = TagList(
            [tag for tag in chunk.data["Entities"]
             if str(tag["id"]) != ZOMBIE], element_type=TagCompound.ID)
        save.save()
        code, said, err = self.at(directory, "--y", FLOOR, "--name", "again")
        self.assertEqual((code, err), (0, ""), said)
        self.assertIn("brought a zombie at (9, 72, 8)", said.splitlines())

    def test_with_no_y_a_second_session_is_refused(self):
        """Over the farm as it was laid, and asked of another turn, which
        names the one it was laid at."""
        directory = self.standing()
        self.refused(directory, f"error: {self.LAID_BEFORE}, under a --name "
                                f"no session over it has used. Nothing was "
                                f"written")
        self.refused(directory, self.LAID_BEFORE + " and --facing south, "
                     "without --mirrored, as it was laid, under a --name",
                     argv=("--facing", "west", "--mirrored"))

    def test_laid_before_finds_a_farm_in_any_frame(self):
        _, save = self.scene()
        rule = IronFarm()
        roof = FLOOR + 1 + IronFarm.HIGH[1]
        self.assertIsNone(iron_farm.laid_before(
            save, rule, Frame((20, FLOOR, 20), "south")))
        for facing, mirrored in TURNS:
            there = Frame((20, FLOOR, 20), facing, mirrored=mirrored)
            placed = rule.turned(there)
            for cell in iron_farm.MARKERS:
                at = placed.world_cell(cell)
                save.set_block(*at, placed.world_cells()[at])
            for y in (FLOOR, roof):
                with self.subTest(facing=facing, mirrored=mirrored, y=y):
                    found, cells = iron_farm.laid_before(
                        save, rule, Frame((20, y, 20), "south"))
                    self.assertEqual(found, there)
                    self.assertEqual(cells[0],
                                     placed.world_cell(IronFarm.CHEST))
            for cell in iron_farm.MARKERS:
                save.set_block(*placed.world_cell(cell), AIR)

    def test_another_casing_is_static_and_said(self):
        directory, _ = self.scene()
        code, said, err = self.at(directory, "--casing", ANDESITE)
        self.assertEqual((code, err), (0, ""), said)
        self.assertTrue(said.splitlines()[0].endswith(iron_farm.STATIC))
        self.assertIn("proof: static, 26.4.1: ", said)
        self.assertIn(f"names --y 63 --casing {ANDESITE}, ", said)
        self.refused(directory, "IronFarm refuses casing=minecraft:sand",
                     argv=("--casing", "minecraft:sand"))

    def test_a_turned_farm_is_worked_from_its_own_cells(self):
        directory, _ = self.scene()
        code, said, err = self.main(directory, "--at", 20, 20, "--facing",
                                    "west", "--mirrored", "--write")
        self.assertEqual((code, err), (0, ""), said)
        placed = IronFarm().turned(Frame((20, FLOOR, 20), "west",
                                         mirrored=True))
        self.assertIn("names --y 63 --facing west --mirrored, ", said)
        self.assertEqual(self.cells(directory), {
            kind: sorted(placed.world_cell(cell)
                         for cell, of, _ in IronFarm.stock() if of == kind)
            for kind in (VILLAGER, ZOMBIE)})


class IronFarmRefusalTests(IronCase):
    """What the 64 blocks round it and ``level.dat`` refuse."""

    def test_a_bed_or_a_bell_within_64_blocks(self):
        x, y, z = self.FAR
        for state, name in (
                ("minecraft:lime_bed[part=head]", "minecraft:lime_bed"),
                ("minecraft:bell", "minecraft:bell")):
            with self.subTest(name=name):
                directory, save = self.scene()
                save.set_block(x, y, z, state)
                save.save()
                self.refused(
                    directory, f"within 64 blocks of the farm is {name} at "
                               f"{self.FAR}, 36 blocks off: ",
                    "try another --at")
                self.refused(directory, name, argv=("--empty",))

    def test_a_bed_is_what_a_villager_calls_home(self):
        """The game's ``HOME`` is ``Blocks.BED``, the sixteen colors, by
        their heads alone (``PoiTypes``, javap 26.4.1): one bed is named
        once, and a straw bed is nobody's."""
        self.assertEqual(
            {name for name in BLOCK_IDS if name.endswith("_bed")}
            - set(iron_farm.BEDS), {"minecraft:straw_bed"})
        self.assertEqual(len(iron_farm.BEDS), 16)
        _, save = self.scene()
        x, y, z = self.FAR
        for dz, name in ((0, "red_bed"), (4, "straw_bed")):
            for step, part in enumerate(("foot", "head")):
                save.set_block(x, y, z + dz + step,
                               f"minecraft:{name}[facing=south,part={part}]")
        self.assertEqual(
            [entry[1:] for entry in
             iron_farm.neighbors(save, self.placed())[0]],
            [((x, y, z + 1), "minecraft:red_bed")])

    def test_a_villager_within_64_blocks_riding_or_not(self):
        x, y, z = self.FAR
        for what in ("standing", "riding"):
            with self.subTest(what=what):
                directory, save = self.scene()
                extra = {}
                if what == "riding":
                    extra["Passengers"] = TagList(
                        [TagCompound({"id": TagString(VILLAGER)})],
                        element_type=TagCompound.ID)
                self.assertTrue(save.spawn_entity(
                    VILLAGER if what == "standing" else "minecraft:oak_boat",
                    x + 0.5, float(y), z + 0.5, extra=extra))
                save.save()
                self.refused(directory, f"{VILLAGER} at {self.FAR}, 36 "
                                        f"blocks off")

    def test_one_past_64_blocks_is_no_ones(self):
        """Measured to the farm's box, not to a cube round it: 36 blocks
        across and 60 up is in the cube and 70 off."""
        directory, save = self.scene()
        x, _, z = self.FAR
        save.set_block(x, 138, z, "minecraft:bell")
        placed = self.placed()
        found, unread, missing = iron_farm.neighbors(save, placed)
        self.assertEqual((found, unread), ([], []))
        save.set_block(x, 130, z, "minecraft:bell")
        self.assertEqual([entry[1:] for entry in
                          iron_farm.neighbors(save, placed)[0]],
                         [((x, 130, z), "minecraft:bell")])
        self.assertNotIn((2, 2), missing)
        self.assertIn((3, 0), missing)

    def test_64_blocks_off_is_in_reach(self):
        _, save = self.scene()
        top = self.placed().box()[1][1]
        save.set_block(8, top + 65, 8, "minecraft:bell")
        self.assertEqual(iron_farm.neighbors(save, self.placed())[0], [])
        save.set_block(8, top + 64, 8, "minecraft:bell")
        self.assertEqual(iron_farm.neighbors(save, self.placed())[0],
                         [(64.0, (8, top + 64, 8), "minecraft:bell")])

    def test_a_bed_or_a_bell_inside_its_box(self):
        """Under the room, in a cell the farm neither lays nor claims, so
        that the writer has nothing to say of it."""
        x, y, z = self.UNDER
        placed = self.placed()
        self.assertNotIn(self.UNDER, placed.world_cells())
        for states, name in (
                (("red_bed[part=head]", "red_bed[part=foot]"),
                 "minecraft:red_bed"),
                (("bell",), "minecraft:bell")):
            with self.subTest(name=name):
                directory, save = self.scene()
                for step, state in enumerate(states):
                    save.set_block(x, y, z + step, f"minecraft:{state}")
                save.save()
                self.refused(directory, f"is {name} at {self.UNDER}, inside "
                                        f"the farm's own box and no part of "
                                        f"it: ")

    def test_a_villager_inside_its_box_and_in_no_pen(self):
        """The world's, on a first session; the farm's own, got out of its
        room, on a second, which brings no fourth."""
        x, y, z = self.UNDER
        fault = (f"is {VILLAGER} at {self.UNDER}, inside the farm's own box "
                 f"and no part of it: ")
        directory, save = self.scene()
        self.assertTrue(save.spawn_entity(VILLAGER, x + 0.5, float(y),
                                          z + 0.5))
        save.save()
        self.refused(directory, fault)

        directory = self.standing()
        save = MinecraftSave.load(directory)
        tag = save.entities_in(*self.placed().box(), ids=VILLAGER,
                               keep_loaded=True).entities[0][-1]
        tag["Pos"] = type(tag["Pos"])(
            [type(tag["Pos"][0])(v) for v in (x + 0.5, float(y), z + 0.5)],
            element_type=tag["Pos"].element_type)
        save.save()
        self.refused(directory, fault, argv=("--y", FLOOR, "--name", "again"))

    def test_chunks_never_generated_hold_none_and_are_said(self):
        directory, _ = self.scene()
        code, said, err = self.at(directory)
        self.assertEqual((code, err), (0, ""), said)
        low, high = self.placed().box()
        reach = {(x, z)
                 for x in range(low[0] - 64 >> 4, (high[0] + 64 >> 4) + 1)
                 for z in range(low[2] - 64 >> 4, (high[2] + 64 >> 4) + 1)}
        unseen = len(reach - set(machine_scene.CHUNKS))
        self.assertGreater(unseen, 0)
        self.assertIn(f"not looked at: {unseen} chunks in the 64 blocks "
                      f"round the farm the game never generated", said)

    def test_a_chunk_that_cannot_be_read(self):
        directory, _ = self.scene()
        spoil(directory, REGION_DIR, (2, 2))
        self.refused(directory, "whether a bed, a bell or a villager stands "
                                "within 64 blocks of the farm cannot be "
                                "said: chunk (2, 2) cannot be read (")

    def test_entities_that_cannot_be_read(self):
        directory, save = self.scene()
        x, y, z = self.FAR
        save.spawn_entity("minecraft:pig", x + 0.5, float(y), z + 0.5)
        save.save()
        spoil(directory, ENTITY_DIR, (2, 2))
        self.refused(directory, "chunk (2, 2) cannot be read (entity "
                                "storage: ")

    def test_a_level_with_no_time(self):
        directory, _ = self.scene()
        level_data(directory, lambda data: data.pop("Time"))
        self.refused(directory, "level.dat's Data holds no Time, so when the "
                                "farm's villagers last slept cannot be said. "
                                "Nothing was written")

    def test_a_level_whose_time_does_not_read(self):
        directory, save = self.scene()
        level_data(directory, lambda data: data.update(Time=TagInt(5)))
        with self.assertRaisesRegex(Refused, "no long"):
            iron_farm.game_time(save)
        path = os.path.join(directory, "level.dat")
        with open(path, "rb") as handle:
            whole = handle.read()
        with open(path, "wb") as handle:
            handle.write(whole[:len(whole) // 2])
        with self.assertRaisesRegex(Refused, "level.dat does not read"):
            iron_farm.game_time(save)

    def test_a_peaceful_world_is_the_writers_refusal_and_nobody_is_brought(
            self):
        directory, _ = self.scene()
        level_difficulty(directory, "peaceful")
        self.refused(directory, "difficulty is peaceful", first=True)
        self.assertFalse(os.path.exists(os.path.join(directory,
                                                     "worksites")))


# -- the portal gold farm ---------------------------------------------------


class PortalFarmTests(_FarmCase):
    example = portal_gold_farm

    LAID_BEFORE = ("a portal gold farm 6 wide laid before stands at --at, "
                   "its chest at (14, 64, 17), on the floor at y 63; name "
                   "--y 63, the floor it stands on")

    def test_21_wide_is_run(self):
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.at(directory)
        self.assertEqual((code, err), (0, ""), said)
        lines = said.splitlines()
        self.assertEqual(lines[0], (
            "portal gold farm at ((7, 63, 7), (29, 112, 19)), facing south, "
            "on minecraft:stone: hash class 15; it holds no dust and no "
            "piston, so a verdict of it covers every site; its portal is "
            "real, and sealed in: whoever breaks into the tower and stands "
            "in it goes to the nether"))
        self.assertIn("proof: run, 26.4.1: ", said)
        (command,) = [line for line in lines if "/summon" in line]
        self.assertTrue(command.endswith(
            f": /summon {ZOMBIFIED_PIGLIN} 28 91 8 {{PortalCooldown:300}}"))
        self.assertIn("within about 128 blocks of the portal", said)
        self.assertIn("open the chest at (29, 64, 17) standing on "
                      "(30, 63, 17); a second session over this farm names "
                      "--y 63, ", said)
        self.assertEqual(lines[-1], DRY)
        self.assertLeftAsFound(directory, before)

    def test_it_is_walked_from_east_of_the_chests_stand(self):
        for width in (6, 21):
            with self.subTest(width=width):
                placed = PortalGoldFarm(width).turned(
                    Frame((8, FLOOR, 8), "south"))
                self.assertEqual(self.doorstep("--width", width),
                                 placed.world_cell((width + 2, -1, 9)))

    def test_the_command_stands_a_piglin_in_the_portal(self):
        """In the bottom cell furthest from the egg, in every turn."""
        for facing, mirrored in TURNS:
            for width in (6, 21):
                rule = PortalGoldFarm(width)
                placed = rule.turned(Frame((8, FLOOR, 8), facing,
                                           mirrored=mirrored))
                cell = tuple(map(int, portal_gold_farm.summon(
                    placed, rule).split()[2:5]))
                portal = [at for at, state in placed.world_cells().items()
                          if state.name == "minecraft:nether_portal"]
                egg = placed.world_cell(PortalGoldFarm.EGG)
                bottom = min(y for _, y, _ in portal)

                def away(at):
                    return (at[0] - egg[0]) ** 2 + (at[2] - egg[2]) ** 2

                with self.subTest(facing=facing, mirrored=mirrored,
                                  width=width):
                    self.assertEqual(cell, max(
                        (at for at in portal if at[1] == bottom), key=away))

    def test_the_rate_is_the_worlds_own(self):
        for speed, every in ((1, "9,288"), (3, "3,096")):
            directory, _ = self.scene()
            rules_file(directory, data={
                "minecraft:random_tick_speed": TagInt(speed)})
            rules = os.path.join(directory, "data", "minecraft",
                                 "game_rules.dat")
            with open(rules, "rb") as handle:
                before = handle.read()
            code, said, err = self.at(directory, "--write")
            self.assertEqual((code, err), (0, ""), said)
            (line,) = [line for line in said.splitlines()
                       if "open the chest at " in line]
            self.assertTrue(line.startswith(
                f"the world's minecraft:random_tick_speed is {speed}, read "
                f"from data/minecraft/game_rules.dat -- its 441 portal cells "
                f"then make about one piglin every {every} ticks at "
                f"normal"), line)
            with open(rules, "rb") as handle:
                self.assertEqual(handle.read(), before,
                                 "no game rule is written")

    def test_6_wide_is_tiled_and_a_second_session_writes_nothing(self):
        directory = self.standing("--width", 6)
        said = self.assertWritesNothing(directory, "--width", 6, "--y",
                                        FLOOR)
        self.assertIn("proof: tiled, 26.4.1: ", said)
        self.assertIn("a second session over this farm names --y 63 "
                      "--width 6, ", said)
        placed = PortalGoldFarm(6).turned(Frame((8, FLOOR, 8), "south"))
        self.assertEqual(
            placed.verify(MinecraftSave.load(directory), at_rest=True), [])

    def test_21_wide_a_second_session_writes_nothing(self):
        self.assertIn("proof: run, 26.4.1: ", self.assertWritesNothing(
            self.standing(), "--y", FLOOR))

    def test_with_no_y_a_second_session_is_refused(self):
        directory = self.standing("--width", 6)
        self.refused(directory, f"error: {self.LAID_BEFORE}, under a --name "
                                f"no session over it has used. Nothing was "
                                f"written", argv=("--width", 6))
        self.refused(directory, f"{self.LAID_BEFORE}, --width 6, as it was "
                                f"laid, under a --name")
        self.refused(directory, f"{self.LAID_BEFORE}, --width 6, --facing "
                                f"south, without --mirrored, as it was laid, "
                                f"under", argv=("--facing", "east"))

    def test_laid_before_finds_a_farm_in_any_frame(self):
        _, save = self.scene()
        rule = PortalGoldFarm(21)
        top = FLOOR + 1 + portal_gold_farm.TOP
        self.assertIsNone(portal_gold_farm.laid_before(
            save, rule, Frame((20, FLOOR, 20), "south")))
        for index, (facing, mirrored) in enumerate(TURNS):
            laid = PortalGoldFarm((2, 5, 21)[index % 3])
            there = Frame((20, FLOOR, 20), facing, mirrored=mirrored)
            placed = laid.turned(there)
            cells = [placed.world_cell(cell) for cell in (
                *portal_gold_farm.MARKERS, laid.chest)]
            for cell in cells:
                save.set_block(*cell, placed.world_cells()[cell])
            for y in (FLOOR, top):
                with self.subTest(facing=facing, mirrored=mirrored, y=y):
                    self.assertEqual(
                        portal_gold_farm.laid_before(
                            save, rule, Frame((20, y, 20), "south")),
                        (there, laid.width, cells[-1]))
            for cell in cells:
                save.set_block(*cell, AIR)

    def test_the_markers_are_the_tops(self):
        """The frame's top course is the farm's highest, which is what the
        ground at ``--at`` reads once it stands."""
        blocks = PortalGoldFarm(2).circuit().blocks
        self.assertEqual(max(up for _, up, _ in blocks),
                         portal_gold_farm.TOP)
        self.assertIn((0, portal_gold_farm.TOP, 0), blocks)
        self.assertEqual(max(up for across, up, out in IronFarm().circuit()
                             .blocks if (across, out) == (0, 0)),
                         IronFarm.HIGH[1])

    def test_another_casing_is_static_and_said(self):
        directory, _ = self.scene()
        code, said, err = self.at(directory, "--width", 6, "--casing",
                                  ANDESITE)
        self.assertEqual((code, err), (0, ""), said)
        self.assertTrue(said.splitlines()[0].endswith(
            portal_gold_farm.STATIC))
        self.assertIn("proof: static, 26.4.1: ", said)
        self.assertIn(f"names --y 63 --width 6 --casing {ANDESITE}, ", said)

    def test_a_width_the_game_keeps_no_portal_of(self):
        directory, _ = self.scene()
        for width in (1, 22):
            with self.subTest(width=width):
                self.refused(directory, f"lays a portal 2 to 21 wide, not "
                                        f"{width}", argv=("--width", width))

    def test_mob_griefing_off_is_the_writers_refusal(self):
        directory, _ = self.scene()
        rules_file(directory, data={
            "minecraft:mob_griefing": machine_scene.nbt.TagByte(0)})
        self.refused(directory, "mob_griefing is off", first=True)


if __name__ == "__main__":
    unittest.main()
