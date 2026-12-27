"""Tests for the two examples that lay the later track's group 16, the
spawner and the tower: ``examples/spawner_grinder.py`` and
``examples/mob_tower.py``, and for what ``examples/lamp_switch.py``'s ``lay``
gained for them, ``before=``.

``lay``'s own worksite, ring, name guards and take-out are held in
``tests/test_lamp_switch.py``; what is held here:

* ``before`` runs before the machine, its boxes audited and, after a save,
  read back: a cell and a block entity of one that the disk does not hold are
  each found and leave the save unaccepted; a session with none says what it
  always said;
* the grinder, in a dungeon of two unopened chests under a made hill: the
  chests' block entities the ones they had, in the alcove once the machine is
  written and again off the reread save, and none stored in the cells they
  came from; whatever is not the dungeon's, and any fluid not the rule's own,
  refused by name before anything is opened; a second session over a grinder
  with loot in its chest and hopper, and arrows and an orb in its drop,
  writing nothing and leaving all of it;
* the tower: no ``--y`` the parser's refusal, a seamed site the writer's, the
  lever on, water on a platform and a dispenser with an empty bucket each the
  example's; the ladder from the ground; a second session at rest writing
  nothing; and :func:`mob_tower.competing`, what it prints being what
  ``MobTower.competition`` returns.

The hill and the standing tower are each made once a process and copied.
"""

from __future__ import annotations

import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)
sys.path.insert(0, os.path.join(_ROOT, "examples"))

import lamp_switch  # noqa: E402
import mob_tower  # noqa: E402
import spawner_grinder  # noqa: E402

from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines.amenities import (  # noqa: E402
    LampSwitch)
from heaton_voxel.craft.build.machines.grinder import (  # noqa: E402
    SpawnerGrinder)
from heaton_voxel.craft.build.machines.mobtower import (  # noqa: E402
    Competition, MobTower)
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    site_class)
from heaton_voxel.craft.build.machines.stock import (  # noqa: E402
    ARROW, BONE, BUCKET, EXPERIENCE_ORB)
from heaton_voxel.craft.contents import Contents, Stack  # noqa: E402
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.nbt import (  # noqa: E402
    TagByte, TagCompound, TagInt, TagLong, TagString)
from heaton_voxel.snbt import parse_snbt  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from tests import machine_scene  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase, regions  # noqa: E402
from tests.test_group16_writer import level_difficulty  # noqa: E402

AIR = "minecraft:air"
STONE = "minecraft:stone"
CHEST = "minecraft:chest"
COBBLE, MOSSY = "minecraft:cobblestone", "minecraft:mossy_cobblestone"

RUN = "run, 26.4.1"

#: What a dry run says last.
DRY = "dry run: nothing was saved"


def store(save, cell, state, tag) -> None:
    """``state`` at ``cell`` with ``tag`` its one stored block entity."""
    x, y, z = cell
    save.set_block(x, y, z, state)
    data = save.dimension(None).chunk(x >> 4, z >> 4).data
    tiles = data["block_entities"]
    for index in reversed(range(len(tiles))):
        if tuple(int(tiles[index][axis]) for axis in "xyz") == cell:
            del tiles[index]
    tag.update({"x": TagInt(x), "y": TagInt(y), "z": TagInt(z),
                "keepPacked": TagByte(0)})
    tiles.append(tag)
    tiles.element_type = TagCompound.ID


def held(save, cell) -> list:
    """What is stored at ``cell``, each less its place and the mark a paste
    puts on it."""
    return lamp_switch.stored_block_entities(
        save, (cell, cell), less=("x", "y", "z", "keepPacked")).get(cell, [])


class _SessionCase(MachineSceneCase):
    """What the two examples' tests share."""

    #: The example module under test.
    example = None

    def main(self, *argv) -> tuple:
        """The example's ``main(argv)``: its exit status, and what it
        printed to stdout and to stderr."""
        with mock.patch("sys.stderr", new_callable=io.StringIO) as err, \
                mock.patch("sys.stdout", new_callable=io.StringIO) as said:
            try:
                code = self.example.main(list(map(str, argv)))
            except SystemExit as exc:   # argparse's own refusal
                code = exc.code
        return code, said.getvalue(), err.getvalue()

    def made(self, listing) -> str:
        """A fresh copy of a made world, removed when the test ends."""
        directory = tempfile.mkdtemp(prefix="group16-")
        self.addCleanup(shutil.rmtree, directory, ignore_errors=True)
        machine_scene._write(directory, listing)
        return directory

    def assertLeftAsFound(self, directory, before):
        after = regions(directory)
        self.assertEqual(sorted(after), sorted(before))
        for name in after:
            self.assertTrue(after[name] == before[name], name)
        self.assertEqual(sorted(after.entities), sorted(before.entities))
        for name in after.entities:
            self.assertTrue(after.entities[name] == before.entities[name],
                            name)

    def assertRefused(self, directory, *pieces, argv=(), first=False):
        """A session refused, exit 2, each of ``pieces`` in its words,
        nothing said before it unless ``first``, and nothing written."""
        before = regions(directory)
        code, said, err = self.main(directory, *argv, "--write")
        self.assertEqual(code, 2, said)
        if not first:
            self.assertEqual(said, "")
        for piece in pieces:
            self.assertIn(piece, err)
        self.assertLeftAsFound(directory, before)
        return err

    def assertSaved(self, directory, said, name):
        self.assertEqual(said.splitlines()[-1], (
            f"saved and accepted; Worksite.rollback(world, {name!r}) "
            f"undoes it"))
        with open(os.path.join(directory, "worksites", name,
                               "manifest.json"), encoding="utf-8") as handle:
            self.assertIsNotNone(json.load(handle).get("accepted"))


# -- lay's before -----------------------------------------------------------


class BeforeTests(MachineSceneCase):
    """``lamp_switch.lay(before=)``, over a lamp switch at (8, 8), which the
    shipped table covers there."""

    #: A cell well clear of the switch and of its ring.
    SPOT = (30, FLOOR + 1, 30)

    def lay(self, directory, before=None, *, write=True, **given):
        lines = []
        given.setdefault("doorstep", lamp_switch.DOORSTEP)
        done = lamp_switch.lay(
            directory, LampSwitch(casing=STONE), 8, 8, label="lamp switch",
            write=write, name="lamp-switch", out=lines.append, before=before, **given)
        return done, lines

    def chest(self, b, placed) -> tuple:
        x, y, z = self.SPOT
        b.set(x, y, z, "minecraft:cobblestone")
        store(b.save, (x, y + 1, z), CHEST, parse_snbt(
            '{id:"minecraft:chest",LootTable:"minecraft:chests/simple_dungeon"'
            ',LootTableSeed:7L}'))
        return ((self.SPOT, (x, y + 1, z)),)

    def tampered(self, change):
        """``MinecraftSave.save`` that, once the session's world is on the
        disk, saves ``change`` over it: what a write that went astray leaves
        to be read back."""
        real = MinecraftSave.save

        def saved(save, *args, **kwargs):
            done = real(save, *args, **kwargs)
            other = MinecraftSave.load(save.path)
            change(other)
            real(other)
            return done
        return mock.patch.object(MinecraftSave, "save", saved)

    def test_it_runs_before_the_machine_and_is_said(self):
        directory, _ = self.scene()
        seen = []

        def before(b, placed):
            seen.append((b.blocks_set, len(b._machines),
                         placed.world_cells() != {}))
            return self.chest(b, placed)

        done, lines = self.lay(directory, before)
        self.assertEqual(seen, [(0, 0, True)])
        self.assertEqual((done["problems"], done["saved"]), ([], True))
        x, y, z = self.SPOT
        self.assertIn(f"  before the machine, in "
                      f"({self.SPOT}, {(x, y + 1, z)}): 2 blocks changed",
                      lines)
        back = MinecraftSave.load(directory)
        self.assertEqual(str(back.get_block(*self.SPOT)), COBBLE)
        self.assertEqual(len(held(back, (x, y + 1, z))), 1)

    def test_a_cell_the_disk_does_not_hold_is_found(self):
        directory, _ = self.scene()
        with self.tampered(lambda save: save.set_block(*self.SPOT, STONE)):
            done, lines = self.lay(directory, self.chest)
        self.assertEqual(done["problems"], [
            f"what reached the disk is not what was built: {self.SPOT} holds "
            f"{STONE}, which is not what the session left there"])
        self.assertIn(f"FOUND: {done['problems'][0]}", lines)
        self.assertTrue(done["saved"])
        with open(os.path.join(directory, "worksites", "lamp-switch",
                               "manifest.json"), encoding="utf-8") as handle:
            self.assertIsNone(json.load(handle).get("accepted"))

    def test_a_block_entity_the_disk_does_not_hold_is_found(self):
        x, y, z = self.SPOT
        cell = (x, y + 1, z)

        def reseed(save):
            (tag,) = [tag for tag in save.dimension(None).chunk(
                x >> 4, z >> 4).data["block_entities"]
                if tuple(int(tag[axis]) for axis in "xyz") == cell]
            tag["LootTableSeed"] = TagLong(8)

        directory, _ = self.scene()
        with self.tampered(reseed):
            done, _ = self.lay(directory, self.chest)
        self.assertEqual(done["problems"], [
            f"what reached the disk is not what was built: the block entity "
            f"stored at {cell} is not the one the session left there"])

    def test_its_boxes_are_audited(self):
        directory, _ = self.scene()
        before = regions(directory)
        x, y, z = self.SPOT
        torch = (x, y + 3, z)

        def hang(b, placed):
            b.save.set_block(*torch, "minecraft:torch")
            b.save.rebuild_heightmaps(torch, torch)
            return ((torch, torch),)

        done, _ = self.lay(directory, hang)
        self.assertTrue(any(problem.startswith("audit: the game will not "
                                               "keep ")
                            and str(torch) in problem
                            for problem in done["problems"]),
                        done["problems"])
        self.assertFalse(done["saved"])
        self.assertEqual(regions(directory), before)

    def test_what_it_returns_is_boxes(self):
        for given in (None, 7, ((1, 2, 3),)):
            with self.subTest(given=given):
                directory, _ = self.scene()
                before = regions(directory)
                with self.assertRaisesRegex(TypeError, "returns the boxes"):
                    self.lay(directory, lambda b, placed: given)
                self.assertEqual(regions(directory), before)

    def test_none_and_one_that_did_nothing_say_the_same(self):
        said = []
        for before in (None, lambda b, placed: ()):
            directory, _ = self.scene()
            done, lines = self.lay(directory, before, write=False)
            self.assertEqual(sorted(done), ["diff", "problems", "report",
                                            "result", "saved"])
            said.append(lines)
        self.assertEqual(said[0], said[1])
        self.assertFalse(any("before the machine" in line
                             for line in said[0]))

    def test_a_doorstep_may_be_asked_of_the_placed_circuit(self):
        directory, _ = self.scene()
        order = []

        def doorstep(placed):
            order.append("doorstep")
            return lamp_switch.DOORSTEP

        def before(b, placed):
            order.append("before")
            return ()

        with mock.patch.object(Builder, "machine", autospec=True,
                               side_effect=Builder.machine) as machine:
            self.lay(directory, before, write=False, doorstep=doorstep)
        self.assertEqual(order, ["before", "doorstep"])
        placed = LampSwitch(casing=STONE).turned(Frame((8, FLOOR, 8), "south"))
        self.assertEqual(machine.call_args.kwargs["doorstep"],
                         placed.world_cell(lamp_switch.DOORSTEP))


# -- the grinder ------------------------------------------------------------


class GrinderCase(_SessionCase):
    """A dungeon under a hill of stone whose top is y 95: nine by nine, its
    spawner at (12, 90, 12), a chest against its west wall and one against
    its south."""

    example = spawner_grinder

    SPAWNER = (12, 90, 12)
    TOP = 95
    CHESTS = ((9, 90, 12), (14, 90, 15))
    TABLES = ("LootTable:\"minecraft:chests/simple_dungeon\","
              "LootTableSeed:81L",
              "LootTable:\"minecraft:chests/simple_dungeon\","
              "LootTableSeed:-9L")

    _files = None

    @classmethod
    def _build(cls, directory) -> None:
        level_difficulty(directory, "normal")
        save = MinecraftSave.load(directory)
        save.fill((2, FLOOR + 1, 2), (26, cls.TOP, 28), STONE)
        x, y, z = cls.SPAWNER
        save.fill((x - 4, y - 1, z - 4), (x + 4, y + 3, z + 4), COBBLE)
        save.fill((x - 3, y - 1, z - 3), (x + 3, y - 1, z + 1), MOSSY)
        save.fill((x - 3, y, z - 3), (x + 3, y + 3, z + 3), AIR)
        store(save, cls.SPAWNER, "minecraft:spawner", parse_snbt(
            '{id:"minecraft:mob_spawner",MaxNearbyEntities:6s,'
            'RequiredPlayerRange:16s,SpawnCount:4s,SpawnData:{entity:{id:'
            '"minecraft:zombie"}},MaxSpawnDelay:800s,Delay:20s,SpawnRange:4s,'
            'MinSpawnDelay:200s,SpawnPotentials:[]}'))
        for cell, table, facing in zip(cls.CHESTS, cls.TABLES,
                                       ("east", "north")):
            store(save, cell, f"{CHEST}[facing={facing}]",
                  parse_snbt('{id:"minecraft:chest",%s}' % table))
        save.rebuild_heightmaps((2, 0, 2), (26, 0, 28))
        save.save()

    def dungeon(self) -> str:
        """The dungeon's world, a fresh copy."""
        if GrinderCase._files is None:
            directory, _ = self.scene()
            self._build(directory)
            GrinderCase._files = machine_scene._listing(directory)
        return self.made(GrinderCase._files)

    def session(self, directory, *argv, spawner=None) -> tuple:
        return self.main(directory, "--spawner", *(spawner or self.SPAWNER),
                         *argv)

    def placed(self, facing="south", mirrored=False):
        origin = spawner_grinder.origin_of(self.SPAWNER, facing, mirrored)
        return SpawnerGrinder().turned(Frame(origin, facing,
                                             mirrored=mirrored))

    def refused(self, directory, *pieces, argv=(), spawner=None,
                first=False):
        return self.assertRefused(
            directory, *pieces, first=first,
            argv=("--spawner", *(spawner or self.SPAWNER), *argv))

    def change(self, *cells) -> str:
        """The dungeon with each ``(cell, state)`` of ``cells`` stood."""
        directory = self.dungeon()
        save = MinecraftSave.load(directory)
        for cell, state in cells:
            save.set_block(*cell, state)
        save.save()
        return directory

    def shelves(self) -> list:
        placed = self.placed()
        return [placed.world_cell(cell) for cell in ((6, 13, 10),
                                                     (6, 13, 11))]


class GrinderTests(GrinderCase):
    """Laid, and found as it was meant."""

    def test_a_dry_run_says_what_it_takes_and_writes_nothing(self):
        directory = self.dungeon()
        before = regions(directory)
        code, said, err = self.session(directory)
        self.assertEqual((code, err), (0, ""), said)
        lines = said.splitlines()
        self.assertEqual(lines[0], (
            f"spawner grinder at {self.placed().box()}, facing south, on "
            f"{STONE}: hash class 14; it holds no dust and no piston, so a "
            f"verdict of it covers every site"))
        first, second = self.shelves()
        self.assertRegex(lines[1], (
            r"^taken of the dungeon round \(12, 90, 12\): \d+ minecraft:"
            r"cobblestone; \d+ minecraft:mossy_cobblestone; its chests, moved "
            r"unopened, "))
        self.assertTrue(lines[1].endswith(
            f"{self.CHESTS[0]} to {first}, {self.CHESTS[1]} to {second}"))
        self.assertEqual(lines[2], "a ladder hung from (17, 80, 19) to the "
                                   "surface, its top rung at (17, 95, 19)")
        self.assertIn(f"proof: {RUN}: ", said)
        self.assertIn(f"the dungeon's chests, unopened, are in the alcove off "
                      f"it, at {first} and {second}; ", said)
        self.assertIn("come in at (16, 95, 19), beside the ladder's top rung "
                      "at (17, 95, 19), ", said)
        self.assertEqual(lines[-1], DRY)
        self.assertLeftAsFound(directory, before)
        self.assertFalse(os.path.exists(os.path.join(directory,
                                                     "worksites")))

    def test_the_chests_come_whole_and_leave_nothing_behind(self):
        directory = self.dungeon()
        save = MinecraftSave.load(directory)
        was = [held(save, cell) for cell in self.CHESTS]
        self.assertEqual([len(found) for found in was], [1, 1])
        seen = []
        real = spawner_grinder.climbed

        def climbed(save, *args, **kwargs):     # after the machine is written
            seen.append([held(save, cell)
                         for cell in (*self.shelves(), *self.CHESTS)])
            return real(save, *args, **kwargs)

        with mock.patch.object(spawner_grinder, "climbed", climbed):
            code, said, err = self.session(directory, "--write")
        self.assertEqual((code, err), (0, ""), said)
        self.assertSaved(directory, said, "spawner-grinder")
        self.assertEqual(seen, [[*was, [], []]])
        back = MinecraftSave.load(directory)
        self.assertEqual([held(back, cell) for cell in self.shelves()], was)
        self.assertEqual([held(back, cell) for cell in self.CHESTS],
                         [[], []])
        for cell in self.shelves():
            self.assertEqual(
                str(back.get_block(*cell).canonical()),
                f"{CHEST}[facing=east,type=single,waterlogged=false]")
        placed = self.placed()
        self.assertEqual(placed.verify(back, at_rest=True), [])
        # The ladder, rung by rung, on a whole wall, and air over it.
        for y in range(80, 96):
            self.assertEqual(back.get_block(17, y, 19).name,
                             "minecraft:ladder")
            self.assertEqual(back.get_block(18, y, 19).name, STONE)
        self.assertEqual(back.get_block(17, 96, 19).name, AIR)

    def test_only_the_stone_in_its_cells_is_taken(self):
        """The dungeon reaches past the grinder's claim nowhere the session
        touches: every cell outside it, the alcove and the shaft is as it
        was."""
        directory = self.dungeon()
        was = MinecraftSave.load(directory)
        self.assertEqual(self.session(directory, "--write")[0], 0)
        back = MinecraftSave.load(directory)
        placed = self.placed()
        own = placed.claim() | {placed.world_cell(cell)
                                for cell in SpawnerGrinder.ALCOVE}
        own |= {(x, y, z) for x in (16, 17, 18) for z in (18, 19, 20)
                for y in range(80, 98)}
        x, y, z = self.SPAWNER
        for cell in spawner_grinder._within(((x - 5, y - 2, z - 5),
                                             (x + 5, y + 4, z + 5))):
            if cell not in own:
                self.assertEqual(back.get_block(*cell),
                                 was.get_block(*cell), cell)

    def test_a_copy_that_is_not_the_chest_is_refused(self):
        real = spawner_grinder.Schematic.from_save

        def from_save(*args, **kwargs):
            made = real(*args, **kwargs)
            for tag in made.block_entities.values():
                tag["LootTableSeed"] = TagLong(5)
            return made

        directory = self.dungeon()
        with mock.patch.object(spawner_grinder.Schematic, "from_save",
                               from_save):
            self.refused(directory, f"the chest at {self.CHESTS[0]} did not "
                                    f"come whole to {self.shelves()[0]}",
                         first=True)

    def test_a_chest_block_set_over_leaves_nothing_stored(self):
        """What the plain-air stamp is for: a ``set`` there leaves the
        chest's block entity stored in the empty cell."""
        directory = self.dungeon()
        b = Builder(MinecraftSave.load(directory))
        b.set(*self.CHESTS[0], AIR)
        self.assertEqual(len(held(b.save, self.CHESTS[0])), 1)
        spawner_grinder.move_chest(b, self.CHESTS[1], self.CHESTS[0], "east")
        self.assertEqual(held(b.save, self.CHESTS[1]), [])

    def test_another_casing_is_written_at_static(self):
        directory = self.dungeon()
        code, said, err = self.session(directory, "--casing",
                                       "minecraft:andesite")
        self.assertEqual((code, err), (0, ""), said)
        self.assertTrue(said.splitlines()[0].endswith(
            f"; {spawner_grinder.STATIC}"))
        self.assertIn("proof: static, 26.4.1", said)

    def test_every_turn_stands_on_the_spawner(self):
        for facing in ("south", "west", "north", "east"):
            for mirrored in (False, True):
                with self.subTest(facing=facing, mirrored=mirrored):
                    placed = self.placed(facing, mirrored)
                    self.assertEqual(
                        placed.world_cell(SpawnerGrinder.SPAWNER),
                        self.SPAWNER)

    def test_a_turned_one_is_laid(self):
        directory = self.dungeon()
        code, said, err = self.session(directory, "--facing", "south",
                                       "--mirrored")
        self.assertEqual((code, err), (0, ""), said)
        self.assertIn("facing south mirrored", said.splitlines()[0])


class GrinderShaftTests(GrinderCase):
    """The way up."""

    def test_open_ground_is_walled_and_a_bank_is_cut(self):
        """A hollow beside the shaft walled in the casing, and the ladder
        out on the side whose ground stands level with it."""
        directory = self.dungeon()
        save = MinecraftSave.load(directory)
        save.fill((17, 85, 20), (17, 87, 22), AIR)
        save.save()
        code, said, err = self.session(directory, "--write")
        self.assertEqual((code, err), (0, ""), said)
        back = MinecraftSave.load(directory)
        for y in (85, 86, 87):
            self.assertEqual(back.get_block(17, y, 20).name, STONE)
            self.assertEqual(back.get_block(17, y, 21).name, AIR)

    def test_the_doorstep_is_level_with_the_top_rung(self):
        """Ground two lower on every side but one, which is level."""
        directory = self.dungeon()
        save = MinecraftSave.load(directory)
        for x, z in ((16, 19), (17, 20), (18, 19)):
            save.fill((x, 94, z), (x, 95, z), AIR)
        save.rebuild_heightmaps((2, 0, 2), (26, 0, 28))
        save.save()
        code, said, err = self.session(directory)
        self.assertEqual((code, err), (0, ""), said)
        self.assertIn("come in at (17, 95, 18), beside the ladder's top rung "
                      "at (17, 95, 19), ", said)

    def test_a_broken_rung_is_found_by_the_walk(self):
        directory = self.dungeon()
        self.assertEqual(self.session(directory, "--write")[0], 0)
        save, placed = MinecraftSave.load(directory), self.placed()
        rule = SpawnerGrinder()
        shaft = spawner_grinder.read_site(save, placed, rule).shaft
        self.assertEqual((shaft.top, shaft.doorstep, shaft.writes),
                         ((17, 95, 19), (16, 95, 19), {}))
        self.assertEqual(
            spawner_grinder.climbed(save, placed, rule, shaft), [])
        for y in range(86, 90):
            save.set_block(17, y, 19, AIR)
        faults = spawner_grinder.climbed(save, placed, rule, shaft)
        self.assertEqual(len(faults), 4, faults)
        self.assertTrue(all(fault.startswith("nobody climbs ")
                            for fault in faults), faults)

    def test_a_walk_that_fails_saves_nothing(self):
        with mock.patch.object(spawner_grinder, "climbed",
                               return_value=["nobody climbs"]):
            self.refused(self.dungeon(), "the way in it is laid for does not "
                                         "hold -- nobody climbs", first=True)

    def test_what_stands_in_it_is_refused(self):
        for cell, block in (((17, 90, 19), "minecraft:oak_planks"),
                            ((17, 94, 20), "minecraft:oak_door"),
                            ((17, 88, 19), "minecraft:water"),
                            ((18, 95, 19), "minecraft:lava")):
            with self.subTest(block=block):
                self.refused(self.change((cell, block)),
                             "in the ladder's way up to (17, 95, 19) is ",
                             f"{block} at {cell}")

    def rim(self, *, pond=False) -> str:
        """The dungeon with the ground over the ladder's column stood six
        blocks over every side of it, and, with ``pond``, two rows of water
        behind that rim, held on every other side."""
        directory = self.dungeon()
        save = MinecraftSave.load(directory)
        if pond:
            save.fill((16, 96, 20), (18, 101, 22), STONE)
            save.fill((17, 100, 20), (17, 101, 21), "minecraft:water")
        save.fill((17, 96, 19), (17, 101, 19), STONE)
        save.rebuild_heightmaps((2, 0, 2), (26, 0, 28))
        save.save()
        return directory

    def test_a_rim_over_the_column_is_cleared_and_audited_to_its_top(self):
        directory = self.rim()
        code, said, err = self.session(directory, "--write")
        self.assertEqual((code, err), (0, ""), said)
        self.assertIn("  before the machine, in ((16, 80, 18), "
                      "(18, 101, 20)): ", said)
        back = MinecraftSave.load(directory)
        for y in range(96, 102):
            self.assertEqual(back.get_block(17, y, 19).name, AIR)

    def test_a_cleared_cell_the_disk_does_not_hold_is_found(self):
        """The highest cell cleared, four over the two a body needs."""
        directory = self.rim()
        real = MinecraftSave.save

        def saved(save, *args, **kwargs):
            done = real(save, *args, **kwargs)
            other = MinecraftSave.load(save.path)
            other.set_block(17, 101, 19, STONE)
            real(other)
            return done

        with mock.patch.object(MinecraftSave, "save", saved):
            code, said, _ = self.session(directory, "--write")
        self.assertEqual(code, 1, said)
        self.assertIn(f"what reached the disk is not what was built: "
                      f"(17, 101, 19) holds {STONE}", said)

    def test_a_pond_the_clearing_would_open_is_refused(self):
        self.refused(self.rim(pond=True),
                     "in the ladder's way up to (17, 95, 19) is minecraft:"
                     "water at (17, 100, 20), minecraft:water at "
                     "(17, 101, 20); ", "drain what is wet")

    def test_a_pond_over_the_cleared_cells_is_refused(self):
        """Its bed two over the top rung, the last cell cleared: the column's
        surface is water, so it is cleared no higher than a body needs."""
        directory = self.dungeon()
        save = MinecraftSave.load(directory)
        save.fill((17, 96, 18), (18, 98, 20), STONE)
        save.set_block(17, 98, 19, "minecraft:water")
        save.rebuild_heightmaps((2, 0, 2), (26, 0, 28))
        save.save()
        self.refused(directory, "in the ladder's way up to (17, 95, 19) is "
                                "minecraft:water at (17, 98, 19); ")

    def test_too_near_the_surface(self):
        directory = self.dungeon()
        save = MinecraftSave.load(directory)
        save.fill((16, 70, 18), (24, 95, 20), AIR)
        save.rebuild_heightmaps((2, 0, 2), (26, 0, 28))
        save.save()
        self.refused(directory, "is at y 69, under the way out of the "
                                "grinder at (17, 80, 19): this spawner is too "
                                "near the surface")


class GrinderRefusalTests(GrinderCase):
    """What the session does not take, said by name before anything is
    opened."""

    WHERE = "where the grinder would stand is "

    def test_a_barrel_in_the_box(self):
        for cell in ((12, 70, 12), (10, 90, 10)):      # below, and inside it
            with self.subTest(cell=cell):
                self.refused(self.change((cell, "minecraft:barrel")),
                             f"{self.WHERE}minecraft:barrel at {cell}")

    def test_a_fluid(self):
        for block in ("minecraft:water", "minecraft:lava"):
            with self.subTest(block=block):
                self.refused(self.change(((14, 72, 14), block)),
                             f"{self.WHERE}{block} at (14, 72, 14)",
                             "drain what is wet")

    def test_the_rules_own_water_is_its_own_only_in_its_cells(self):
        """Water where the rule lays water, of the state it lays there, is
        no stranger's; the same state one cell on is."""
        placed = self.placed()
        planned = placed.world_cells()
        cell, state = min((cell, state) for cell, state in planned.items()
                          if state.name == "minecraft:water")
        self.assertIsNotNone(spawner_grinder.read_site(
            MinecraftSave.load(self.change((cell, state))), placed,
            SpawnerGrinder()))
        beside = next(one for one in sorted(planned)
                      if planned[one].name == STONE)
        with self.assertRaisesRegex(Refused, "minecraft:water at "):
            spawner_grinder.read_site(
                MinecraftSave.load(self.change((beside, state))), placed,
                SpawnerGrinder())

    def test_dungeon_stone_and_chests_past_the_dungeon(self):
        for block in (COBBLE, MOSSY, CHEST):
            with self.subTest(block=block):
                self.refused(self.change(((14, 72, 14), block)),
                             f"{self.WHERE}{block} at (14, 72, 14)")

    def test_a_third_chest(self):
        self.refused(self.change(((15, 90, 10), CHEST)), "3 chests, at ",
                     "where a dungeon has 2 at the most")

    def test_the_spawner(self):
        self.refused(self.dungeon(), "no spawner stands at (12, 91, 12)",
                     "of a zombie or a skeleton", spawner=(12, 91, 12))
        directory = self.dungeon()
        save = MinecraftSave.load(directory)
        store(save, self.SPAWNER, "minecraft:spawner", parse_snbt(
            '{id:"minecraft:mob_spawner",MaxNearbyEntities:6s,'
            'RequiredPlayerRange:16s,SpawnCount:4s,SpawnData:{entity:{id:'
            '"minecraft:spider"}},MaxSpawnDelay:800s,Delay:20s,SpawnRange:4s,'
            'MinSpawnDelay:200s,SpawnPotentials:[]}'))
        save.save()
        self.refused(directory, "the spawner at (12, 90, 12) makes "
                                "minecraft:spider")

    def test_a_spawner_of_other_ranges(self):
        """The room is closed round a reach of 4 and the landing stands
        within 16, so a spawner storing either otherwise is refused, by the
        range it stores; one that stores neither is a dungeon's."""
        reach = ("the spawner at (12, 90, 12) tries within 8 blocks across "
                 "of it, its SpawnRange, where a dungeon's tries within 4")
        near = ("the spawner at (12, 90, 12) works with a player within 8 "
                "blocks, its RequiredPlayerRange, where a dungeon's works "
                "within 16")

        def stored(ranges) -> str:
            directory = self.dungeon()
            save = MinecraftSave.load(directory)
            store(save, self.SPAWNER, "minecraft:spawner", parse_snbt(
                '{id:"minecraft:mob_spawner",%sSpawnData:{entity:{id:'
                '"minecraft:zombie"}}}' % ranges))
            save.save()
            return directory

        for ranges, said, unsaid in (
                ("SpawnRange:8s,RequiredPlayerRange:16s,", [reach], [near]),
                ("SpawnRange:4s,RequiredPlayerRange:8s,", [near], [reach]),
                ("SpawnRange:8s,RequiredPlayerRange:8s,", [reach, near],
                 [])):
            with self.subTest(ranges=ranges):
                err = self.refused(stored(ranges), *said)
                for words in unsaid:
                    self.assertNotIn(words, err)
        for ranges in ("", "RequiredPlayerRange:16,"):
            with self.subTest(ranges=ranges):
                self.assertFalse(spawner_grinder.read_site(
                    MinecraftSave.load(stored(ranges)), self.placed(),
                    SpawnerGrinder()).standing)

    def test_past_the_world_or_what_is_generated(self):
        for spot in ((12, -45, 12), (46, 90, 12)):
            with self.subTest(spot=spot):
                directory = self.dungeon()
                save = MinecraftSave.load(directory)
                store(save, spot, "minecraft:spawner", parse_snbt(
                    '{id:"minecraft:mob_spawner",MaxNearbyEntities:6s,'
                    'RequiredPlayerRange:16s,SpawnCount:4s,SpawnData:{entity:'
                    '{id:"minecraft:zombie"}},MaxSpawnDelay:800s,Delay:20s,'
                    'SpawnRange:4s,MinSpawnDelay:200s,SpawnPotentials:[]}'))
                save.save()
                self.refused(directory, "which cannot be read", spawner=spot)

    def test_a_long_list_is_cut_and_counted(self):
        cells = [((x, 72, 14), "minecraft:oak_planks") for x in range(8, 17)]
        self.refused(self.change(*cells), " and 3 more; this session takes")


class GrinderAgainTests(GrinderCase):
    """A second session over a grinder that has been worked."""

    def test_it_writes_nothing_and_leaves_the_loot(self):
        directory = self.dungeon()
        self.assertEqual(self.session(directory, "--write")[0], 0)
        save, placed = MinecraftSave.load(directory), self.placed()
        rule, version = SpawnerGrinder(), machine_scene.NEWEST
        planned = placed.world_cells()
        chest, hopper = (placed.world_cell(one)
                         for one in (rule.CHEST, rule.HOPPER))
        store(save, chest, planned[chest],
              Contents.chest([Stack(BONE, 40), Stack(ARROW, 12)]).nbt(version))
        store(save, hopper, planned[hopper],
              Contents.hopper([Stack(BONE, 3)]).nbt(version))
        # A chest opened and emptied but for one stack, and a slab the
        # owner stood over it in the alcove.
        shelf = self.shelves()[0]
        store(save, shelf, f"{CHEST}[facing=east]",
              Contents.chest([Stack(BONE, 1)]).nbt(version))
        x, y, z = placed.world_cell((8, 1, 8))
        for kind, up in ((ARROW, 0.1), (ARROW, 0.4), (EXPERIENCE_ORB, 0.2)):
            self.assertTrue(save.spawn_entity(kind, x + 0.5, y + up, z + 0.5))
        save.set_block(shelf[0], shelf[1] + 1, shelf[2],
                       "minecraft:oak_slab")
        save.save()
        before = regions(directory)
        self.assertTrue(before.entities)
        code, said, err = self.session(directory, "--write", "--name",
                                       "again")
        self.assertEqual((code, err), (0, ""), said)
        self.assertIn(": 0 written, ", said)
        self.assertIn("the session changed 0 blocks", said)
        self.assertNotIn("taken of the dungeon", said)
        self.assertNotIn("unopened", said)
        self.assertNotIn("before the machine", said)
        self.assertSaved(directory, said, "again")
        self.assertLeftAsFound(directory, before)

    def test_under_the_first_ones_name_it_is_drift(self):
        directory = self.dungeon()
        self.assertEqual(self.session(directory, "--write")[0], 0)
        self.refused(directory, "the world has changed since the snapshot",
                     first=True)


# -- the tower --------------------------------------------------------------


class CompetingTests(MachineSceneCase):
    """Over the scene's 64 by 64 stone floor at y 63, every cell over it one
    a monster could spawn in, and nothing else generated round it."""

    def setUp(self):
        _, self.save = self.scene()
        self.rule = MobTower()

    def said(self, y: int) -> list[str]:
        return mob_tower.competing(self.save, self.rule,
                                   self.rule.at(16, y, 16))

    def test_it_says_what_competition_returns(self):
        placed = self.rule.at(16, 99, 16)
        post = placed.world_cell(self.rule.POST)
        found = self.rule.competition(self.save, post)
        self.assertGreater(found.count, mob_tower.POOR)
        lines = self.said(99)
        self.assertEqual(len(lines), 3)
        self.assertEqual(
            lines[0],
            f"competition: {found.count:,} other cells a monster may spawn "
            f"in within 128 blocks of the post at {post}, the highest at "
            f"{tuple(found.highest[:3])}")
        self.assertEqual(
            lines[2],
            f"not counted: {len(found.unread)} chunks round the post never "
            f"generated, or only partly, and what will spawn there is not "
            f"known: {found.unread[0]}, {found.unread[1]}, "
            f"{found.unread[2]} and {len(found.unread) - 3} more")

    def test_the_lowest_y_it_names_has_none_and_one_lower_has_some(self):
        named = int(self.said(99)[1].rsplit(" ", 1)[1])
        post = self.rule.at(16, named, 16).world_cell(self.rule.POST)
        self.assertEqual(named, self.rule.clear_height(self.save, post) - 1)
        self.assertIn("competition: 0 other cells", self.said(named)[0])
        self.assertNotIn("competition: 0 other", self.said(named - 1)[0])

    def test_few_or_none_is_no_poor_site(self):
        for count, words in ((0, "0 other cells"), (1, "1 other cell a"),
                             (mob_tower.POOR, "1,000 other cells")):
            with self.subTest(count=count), mock.patch.object(
                    MobTower, "competition",
                    return_value=Competition(count, None, ())):
                lines = self.said(99)
                self.assertEqual(len(lines), 1)
                self.assertIn(words, lines[0])

    def test_a_tower_that_fits_nowhere_here_is_said_to(self):
        """The scene's world ends at y 319. The floor named at which its
        top is that last row is named, and one higher is not offered."""
        high = self.rule.at(16, 99, 16).box()[1][1] - 99
        for floor, fits in ((319 - high, True), (320 - high, False)):
            with self.subTest(floor=floor), mock.patch.object(
                    MobTower, "clear_height", return_value=floor + 1):
                line = self.said(99)[1]
                self.assertEqual(
                    line.endswith(f"the lowest --y here with none is "
                                  f"{floor}"), fits)
                self.assertEqual("try another --at" in line, not fits)

    def test_nothing_unread_says_nothing_and_one_is_named_alone(self):
        for unread, last in (((), None), (((3, -4),), "known: (3, -4)")):
            with self.subTest(unread=unread), mock.patch.object(
                    MobTower, "competition",
                    return_value=Competition(0, None, unread)):
                lines = self.said(99)
                self.assertEqual(len(lines), 1 + len(unread))
                if last:
                    self.assertTrue(lines[1].endswith(last))
                    self.assertIn("1 chunk round", lines[1])


class TowerCase(_SessionCase):
    """A tower over the scene's floor, its deck at y 99, the count of what it
    competes with -- which takes seconds, and :class:`CompetingTests` holds --
    given as none."""

    example = mob_tower

    AT, Y = (8, 8), 99

    _files = None

    def setUp(self):
        patcher = mock.patch.object(MobTower, "competition",
                                    return_value=Competition(0, None, ()))
        patcher.start()
        self.addCleanup(patcher.stop)

    def field(self) -> str:
        """The scene, at a difficulty monsters come at."""
        directory, _ = self.scene()
        level_difficulty(directory, "normal")
        return directory

    def session(self, directory, *argv, at=None, y=None) -> tuple:
        return self.main(directory, *self.where(at, y), *argv)

    def where(self, at=None, y=None) -> tuple:
        return ("--at", *(at or self.AT), "--y", y or self.Y)

    def placed(self, at=None, y=None):
        x, z = at or self.AT
        return MobTower().at(x, y or self.Y, z)

    def standing(self) -> str:
        """A fresh copy of the scene with the tower a session wrote."""
        if TowerCase._files is None:
            directory = self.field()
            code, said, err = self.session(directory, "--write")
            self.assertEqual((code, err), (0, ""), said)
            self.assertSaved(directory, said, "mob-tower")
            TowerCase._files = machine_scene._listing(directory)
        return self.made(TowerCase._files)

    def refused(self, directory, *pieces, first=False, **where):
        return self.assertRefused(directory, *pieces, first=first, argv=(
            *self.where(**where), "--name", "again"))


class TowerTests(TowerCase):
    """Laid, its ladder with it."""

    def test_the_height_is_asked_for(self):
        directory = self.field()
        before = regions(directory)
        code, said, err = self.main(directory, "--at", *self.AT, "--write")
        self.assertEqual((code, said), (2, ""))
        self.assertIn("the following arguments are required: --y", err)
        self.assertLeftAsFound(directory, before)

    def test_a_dry_run_says_the_competition_first_and_writes_nothing(self):
        directory = self.field()
        before = regions(directory)
        code, said, err = self.session(directory)
        self.assertEqual((code, err), (0, ""), said)
        lines = said.splitlines()
        placed = self.placed()
        self.assertTrue(lines[0].startswith(
            f"mob tower at {placed.box()}, facing south, on {STONE}: hash "
            f"class "))
        self.assertTrue(lines[1].startswith("competition: 0 other cells"))
        self.assertEqual(lines[2], "a ladder hung from (16, 63, 19) to the "
                                   "deck at y 99")
        self.assertIn("proof: run, staged, 26.4.1: ", said)
        self.assertIn("climb the ladder from (16, 63, 19) to the deck", said)
        self.assertEqual(lines[-1], DRY)
        self.assertLeftAsFound(directory, before)
        self.assertFalse(os.path.exists(os.path.join(directory,
                                                     "worksites")))

    def test_it_stands_with_its_ladder_on_a_pier(self):
        back = MinecraftSave.load(self.standing())
        placed = self.placed()
        self.assertEqual(placed.verify(back, at_rest=True), [])
        for y in range(64, 99):
            self.assertEqual(str(back.get_block(16, y, 18).canonical()),
                             "minecraft:ladder[facing=south,waterlogged="
                             "false]")
            self.assertEqual(back.get_block(16, y, 17).name, STONE)
        self.assertEqual(back.get_block(16, 64, 19).name, AIR)

    def test_a_seamed_site_is_the_writers_refusal(self):
        def seamed(at):
            placed = self.placed(at)
            low, high = placed.box(volume=False)
            return site_class(placed.corner(), tuple(
                top - bottom + 1
                for bottom, top in zip(low, high))) is None

        self.assertFalse(seamed(self.AT))
        at = next((x, z) for z in range(-5, 20) for x in range(-8, 30)
                  if seamed((x, z)))
        self.refused(self.field(), "has not been run in the game as it would "
                                   "stand here", "seamed", at=at, first=True)

    def test_the_ladders_way(self):
        """A pier cell somebody built in, or a fluid runs in, is refused by
        name; one whole on every side is the pier as it stands."""
        for block in ("minecraft:oak_fence", "minecraft:water", STONE,
                      "minecraft:oak_planks"):
            with self.subTest(block=block):
                directory = self.field()
                save = MinecraftSave.load(directory)
                save.set_block(16, 80, 17, block)
                save.save()
                if block in ("minecraft:oak_fence", "minecraft:water"):
                    self.refused(directory,
                                 f"in the ladder's way from the ground at "
                                 f"(16, 63, 18) to the deck is {block} at "
                                 f"(16, 80, 17): move what is yours")
                    continue
                code, said, err = self.session(directory, "--write")
                self.assertEqual((code, err), (0, ""), said)
                self.assertEqual(MinecraftSave.load(directory).get_block(
                    16, 80, 17).name, block)

    def test_a_roof_under_the_deck_is_said(self):
        """Over a building the ladder comes down on its roof, named, in the
        session that lays it and in one over it; over ground nobody built
        nothing is said."""
        line = ("the ladder comes down on minecraft:oak_planks at "
                "(16, 74, 18), which is not natural ground: ")
        directory = self.field()
        code, said, err = self.session(directory)
        self.assertEqual((code, err), (0, ""), said)
        self.assertNotIn("comes down on", said)
        save = MinecraftSave.load(directory)
        save.fill((12, 74, 14), (20, 74, 22), "minecraft:oak_planks")
        save.rebuild_heightmaps((12, 0, 14), (20, 0, 22))
        save.save()
        for name in ("mob-tower", "again"):
            code, said, err = self.session(directory, "--write", "--name",
                                           name)
            self.assertEqual((code, err), (0, ""), said)
            self.assertIn(line, said)
        self.assertIn("the session changed 0 blocks", said)

    def test_a_foot_nobody_can_stand_at(self):
        for cell, block, words in (
                ((16, 63, 18), "minecraft:water",
                 "the ladder would stand in water, at (16, 63, 18)"),
                ((16, 75, 18), "minecraft:lava",
                 "the ladder would stand in lava, at (16, 75, 18)"),
                ((16, 70, 18), STONE,
                 "nobody can step onto the tower's ladder at (16, 71, 18)")):
            with self.subTest(block=block):
                directory = self.field()
                save = MinecraftSave.load(directory)
                save.set_block(*cell, block)
                save.save()
                self.refused(directory, words, "try another --at")


class TowerAgainTests(TowerCase):
    """A session over a tower that stands."""

    def worked(self, change) -> str:
        directory = self.standing()
        save = MinecraftSave.load(directory)
        change(save)
        save.save()
        return directory

    def test_at_rest_it_writes_nothing(self):
        def loot(save):
            placed, rule = self.placed(), MobTower()
            chest = placed.world_cell(rule.CHEST)
            store(save, chest, placed.world_cells()[chest],
                  Contents.chest([Stack(BONE, 9)]).nbt(machine_scene.NEWEST))
            x, y, z = placed.world_cell((0, 3, 8))
            self.assertTrue(save.spawn_entity(ARROW, x + .5, y, z + .5))

        directory = self.worked(loot)
        before = regions(directory)
        code, said, err = self.session(directory, "--write", "--name",
                                       "again")
        self.assertEqual((code, err), (0, ""), said)
        self.assertIn(": 0 written, ", said)
        self.assertIn("the session changed 0 blocks", said)
        self.assertNotIn("a ladder hung", said)
        self.assertIn("climb the ladder from (16, 63, 19) to the deck", said)
        self.assertSaved(directory, said, "again")
        self.assertLeftAsFound(directory, before)

    def test_the_lever_on(self):
        cell = self.placed().world_cell(MobTower.LEVER)

        def pull(save):
            state = save.get_block(*cell)
            save.set_block(*cell, str(state.canonical()).replace(
                "powered=false", "powered=true"))

        self.refused(self.worked(pull),
                     f"error: the lever at {cell} is on: {mob_tower.STOP}. "
                     f"Nothing was written")

    def test_a_flooded_platform(self):
        rule = MobTower()
        for local in (rule.spawn_cells[0], rule.spawn_cells[-1],
                      (2, 10, 8)):
            with self.subTest(local=local):
                cell = self.placed().world_cell(local)
                err = self.refused(
                    self.worked(lambda save: save.set_block(
                        *cell, "minecraft:water[level=3]")),
                    f"error: water stands at {cell}, ", mob_tower.STOP)
                self.assertNotIn("grade", err)

    def test_a_clock_still_running_down(self):
        rule, placed = MobTower(), self.placed()
        cell = placed.world_cell(rule.FALLING)
        state = placed.world_cells()[cell].canonical()
        text = str(state).replace("powered=false", "powered=true")
        self.assertNotEqual(text, str(state))
        self.refused(self.worked(lambda save: save.set_block(*cell, text)),
                     f"{state.name} at {cell} is not at rest, so the tower's "
                     f"clock is still running down: {mob_tower.STOP}")

    def test_a_dispenser_with_anything_but_a_water_bucket(self):
        placed, rule = self.placed(), MobTower()
        cells = [placed.world_cell(one) for one in rule.dispensers[:2]]
        planned = placed.world_cells()
        for held_, words in (([Stack(BUCKET, 1)],
                              "an empty bucket, its water gone"),
                             ([], "nothing"), ([Stack(BONE, 2)], "2 bone")):
            with self.subTest(words=words):
                def spoil(save):
                    for cell in cells:
                        store(save, cell, planned[cell],
                              Contents.dispenser(held_).nbt(
                                  machine_scene.NEWEST))
                self.refused(
                    self.worked(spoil),
                    f"error: the dispenser at {cells[0]} holds {words}",
                    f"the dispenser at {cells[1]} holds {words}",
                    "leave exactly one water bucket in each and run it "
                    "again")

    def test_a_broken_rung_is_hung_again(self):
        directory = self.worked(
            lambda save: save.set_block(16, 80, 18, AIR))
        code, said, err = self.session(directory, "--write", "--name",
                                       "again")
        self.assertEqual((code, err), (0, ""), said)
        self.assertIn(": 0 written, ", said)
        self.assertIn("  before the machine, in ((16, 80, 18), "
                      "(16, 80, 18)): 1 block changed", said)
        self.assertEqual(MinecraftSave.load(directory).get_block(
            16, 80, 18).name, "minecraft:ladder")


if __name__ == "__main__":
    unittest.main()
