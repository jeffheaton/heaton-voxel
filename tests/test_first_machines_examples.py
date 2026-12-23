"""Tests for the two examples that lay the first machines of the trimmed
plan: ``examples/item_sorter.py`` and ``examples/piston_door.py``.

Each is one call of ``examples/lamp_switch.py``'s ``lay``, so the worksite,
the protected ring, the name guards, the take-out and the exit status are
that example's and held there; what is held here is what each adds -- the
rule it makes and the arguments it hands on, its first line and its line
after the result, written out literally -- and that each session, over a
stone scene (``tests/machine_scene.py``) at an interior site, reads the
shipped verdict table as the writer does, nothing patched: ``proof: run,
26.4``.

* ``ItemSorterExampleTests``: its session is the lamp switch's, with no
  doorstep, its rule ``ItemSorter(ItemSorter.SAMPLE[:kinds], casing=)``,
  ``--kinds`` 3 by default and refused past 3; a dry run exits 0 and
  leaves the world's files byte for byte; ``--write`` saves and accepts,
  and read back the sorter stands as its rule says, at rest, what its
  hoppers hold among it; a glass casing exits 2 in the rule's words; and
  the line after its result names the intake, each kind's chest and the
  overflow chest in another frame and for each count of kinds, with what
  it keeps and the first two things it is honest about.
* ``PistonDoorExampleTests``: its session is the lamp switch's, with the
  doorstep one beyond the lever's stand; a dry run exits 0 and leaves the
  world's files byte for byte; ``--write`` saves and accepts, and read
  back the door stands as its rule says and its passage still holds; an
  obsidian leaf exits 2 in the rule's words; a block over the floor before
  the doorway, where the passage starts, refuses the session, exit 2,
  nothing saved; and the line after its result walks the passage over a
  fresh read of the world in the session's dimension and names the lever,
  the leaves and the doorway in another frame.
"""

from __future__ import annotations

import io
import json
import os
import sys
import unittest
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)
sys.path.insert(0, os.path.join(_ROOT, "examples"))

import item_sorter  # noqa: E402
import lamp_switch  # noqa: E402
import piston_door  # noqa: E402

from heaton_voxel.craft.build.machines.itemways import ItemSorter  # noqa: E402
from heaton_voxel.craft.build.machines.pistons import PistonDoor  # noqa: E402
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase, regions  # noqa: E402

STONE = "minecraft:stone"
SMOOTH = "minecraft:smooth_stone"

#: What the shipped table says of each session here, first in its proof.
RUN = "run, 26.4.1"


class _ExampleCase(MachineSceneCase):
    """What both examples' tests share: running the example's ``run`` and
    ``main`` over a world, and the assertion that a session left it as it
    found it."""

    #: The example module under test.
    example = None

    #: The column ``--at`` names.
    AT = (8, 8)

    def run_example(self, directory, **arguments) -> tuple:
        """The example's ``run`` over the world at ``directory``: what it
        returned and what it printed."""
        printed: list = []
        found = self.example.run(directory, *self.AT, out=printed.append,
                                 **arguments)
        return found, printed

    def main(self, *argv) -> tuple:
        """The example's ``main(argv)``: its exit status, and what it
        printed to stdout and to stderr."""
        with mock.patch("sys.stderr", new_callable=io.StringIO) as err, \
                mock.patch("sys.stdout", new_callable=io.StringIO) as said:
            try:
                code = self.example.main(list(argv))
            except SystemExit as exc:   # argparse's own refusal
                code = exc.code
        return code, said.getvalue(), err.getvalue()

    def assertLeftAsFound(self, directory, before):
        """Every region file and entity file the bytes it held, and no
        worksite left in the world."""
        after = regions(directory)
        self.assertEqual(sorted(after), sorted(before))
        for name in after:
            self.assertTrue(after[name] == before[name], name)
        self.assertEqual(sorted(after.entities), sorted(before.entities))
        for name in after.entities:
            self.assertTrue(after.entities[name] == before.entities[name],
                            name)
        self.assertFalse(os.path.exists(os.path.join(directory, "worksites")),
                         "no snapshot left behind")

    def assertAccepted(self, directory, name):
        with open(os.path.join(directory, "worksites", name, "manifest.json"),
                  encoding="utf-8") as handle:
            self.assertIsNotNone(json.load(handle).get("accepted"))

    def assertRun(self, result):
        """The session's proof is the shipped table's ``run`` at 26.4."""
        self.assertEqual(result.proof.level, "run")
        self.assertTrue(str(result.proof).startswith(RUN), str(result.proof))
        self.assertIn(f"proof: {RUN}", result.describe())


class ItemSorterExampleTests(_ExampleCase):
    """``examples/item_sorter.py`` on a stone scene, its first kind's filter
    in the column (8, 8): the sorter of three kinds stands from (7, 63, 7)
    to (11, 68, 12), in hash class 15."""

    example = item_sorter

    #: What its session says first at :data:`AT`.
    FIRST = ("item sorter at ((7, 63, 7), (11, 68, 12)), facing south, on "
             "minecraft:stone: hash class 15")

    #: What it says right after its result at :data:`AT`.
    USE = ("put items in the hopper at (7, 67, 8) from above: "
           "minecraft:iron_ingot into the chest at (8, 65, 7), "
           "minecraft:gold_ingot into the chest at (9, 65, 7), "
           "minecraft:redstone into the chest at (10, 65, 7), and everything "
           "else into the overflow chest at (11, 67, 8); it keeps 42 of each "
           "kind it sorts, 41 in its filter hopper and 1 in the locked hopper "
           "under it, and 4 minecraft:stick named 'filter' in each filter, "
           "all written with it: leave them there; it sorts while the line "
           "runs free -- with a full sort chest the locked hopper beside it "
           "takes that kind, up to five stacks, and keeps them once the chest "
           "has room, and with a full overflow chest the stream backs up and "
           "a kind can slip past its filter; items go in at the intake "
           "only -- a stack put straight into a stream hopper over a filter "
           "is half pushed on, and which half the order the game ticks block "
           "entities in decides")

    #: Where it stands at :data:`AT`, facing south.
    PLACED = ItemSorter(ItemSorter.SAMPLE, casing=STONE).turned(
        Frame((8, FLOOR, 8), "south"))

    def said(self, found, last: str) -> list:
        """What a session at :data:`AT` says, line for line: its first
        line, the result described, :data:`USE`, the aftercare's report,
        the 55 blocks it changed, and ``last``."""
        return [self.FIRST, found["result"].describe(), self.USE,
                f"  {found['report']!r}", "the session changed 55 blocks",
                last]

    def test_its_session_is_the_lamp_switchs(self):
        """``run`` is one call of ``lay``: a function making the sorter of
        the first ``kinds`` sample kinds on its casing, its label, no
        doorstep, every other argument handed on, and a line after its
        result; ``--kinds`` is 3 by default, refused past 3, and its
        default ``--name`` is its label hyphenated."""
        self.assertIs(item_sorter.lay, lamp_switch.lay)
        self.assertIs(item_sorter.exit_status, lamp_switch.exit_status)
        calls = []

        def recorded(world, rule, x, z, **keywords):
            calls.append((world, rule, x, z, keywords))
            return {"problems": []}

        with mock.patch.object(item_sorter, "lay", recorded):
            found = item_sorter.run(
                "a world", 3, 4, y=70, facing="north", mirrored=True,
                casing="minecraft:stone_bricks", kinds=2, write=True,
                name="sorter-two", dimension="minecraft:the_nether",
                out=print)
            default = self.main("a world", "--at", "3", "4")
            given = self.main(
                "a world", "--at", "5", "6", "--y", "70", "--facing",
                "north", "--mirrored", "--kinds", "1", "--casing",
                "minecraft:stone_bricks", "--write", "--name", "n")
        self.assertEqual(found, {"problems": []})
        self.assertEqual(default, (0, "", ""))
        self.assertEqual(given, (0, "", ""))
        (world, rule, x, z, keywords), (_, cli_default, _, _, defaults), \
            (cli_world, cli_rule, cli_x, cli_z, cli) = calls
        self.assertEqual((world, x, z), ("a world", 3, 4))
        self.assertNotIsInstance(rule, ItemSorter)
        made = rule()
        self.assertEqual(made, ItemSorter(ItemSorter.SAMPLE[:2],
                                          casing="minecraft:stone_bricks"))
        then = keywords.pop("then")
        self.assertEqual(keywords, {
            "label": "item sorter", "y": 70, "facing": "north",
            "mirrored": True, "write": True, "name": "sorter-two",
            "dimension": "minecraft:the_nether", "out": print})
        self.assertNotIn("doorstep", keywords)
        placed = made.turned(Frame((3, 70, 4), "north", mirrored=True))
        self.assertEqual(then(placed), item_sorter.use(placed, made))
        self.assertEqual(cli_default(),
                         ItemSorter(ItemSorter.SAMPLE, casing=STONE))
        self.assertEqual(defaults["name"], "item-sorter")
        self.assertEqual(defaults["name"],
                         defaults["label"].replace(" ", "-"))
        self.assertEqual((cli_world, cli_x, cli_z), ("a world", 5, 6))
        self.assertEqual(cli_rule(), ItemSorter(
            ItemSorter.SAMPLE[:1], casing="minecraft:stone_bricks"))
        cli.pop("then")
        self.assertEqual(cli.pop("out"), print)
        self.assertEqual(cli, {
            "label": "item sorter", "y": 70, "facing": "north",
            "mirrored": True, "write": True, "name": "n", "dimension": None})
        code, said, err = self.main("a world", "--at", "3", "4", "--kinds",
                                    "4")
        self.assertEqual((code, said), (2, ""))
        # argparse's quoting moves between versions: 3.10 and 3.11 print
        # 4 and (choose from 1, 2, 3), 3.12 '4' and (choose from 1, 2, 3),
        # 3.14 '4' and (choose from '1', '2', '3'), so either is held.
        self.assertRegex(
            err, r"argument --kinds: invalid choice: ('4'|4) "
                 r"\(choose from ('1'|1), ('2'|2), ('3'|3)\)")

    def test_a_dry_run_exits_0_and_leaves_the_world_as_it_was(self):
        directory, _ = self.scene()
        before = regions(directory)
        found, printed = self.run_example(directory)
        self.assertEqual(found["problems"], [])
        self.assertFalse(found["saved"])
        self.assertRun(found["result"])
        self.assertEqual(printed,
                         self.said(found, "dry run: nothing was saved"))
        self.assertLeftAsFound(directory, before)
        code, said, err = self.main(directory, "--at", "8", "8")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(said.splitlines()[0], self.FIRST)
        self.assertIn(self.USE, said.splitlines())
        self.assertEqual(said.splitlines()[-1], "dry run: nothing was saved")
        self.assertLeftAsFound(directory, before)

    def test_a_write_saves_accepts_and_reads_back(self):
        """``--write``: exit 0, saying last that it saved and accepted, the
        manifest accepted; read back from disk the sorter stands as its
        rule says at rest -- every cell, and what each hopper holds, the
        filters' 41 and named sticks and the gates' one among it."""
        directory, _ = self.scene()
        code, said, err = self.main(directory, "--at", "8", "8", "--write")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(said.splitlines()[-1], (
            "saved and accepted; Worksite.rollback(world, 'item-sorter') "
            "undoes it"))
        self.assertIn(f"proof: {RUN}: ", said)
        self.assertAccepted(directory, "item-sorter")
        back = MinecraftSave.load(directory)
        self.assertEqual(self.PLACED.verify(back, at_rest=True), [])
        self.assertEqual(
            {cell: back.get_block(*cell).canonical()
             for cell in self.PLACED.world_cells()},
            self.PLACED.world_cells())

    def test_a_glass_casing_exits_2_in_the_rules_words(self):
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.main(directory, "--at", "8", "8", "--casing",
                                    "minecraft:glass", "--write")
        self.assertEqual((code, said), (2, ""))
        self.assertTrue(err.startswith(
            "error: ItemSorter refuses casing=minecraft:glass: "), err)
        self.assertLeftAsFound(directory, before)

    def test_its_use_line_names_where_items_go(self):
        """In another frame, for each count of kinds, the line names the
        intake's, each kind's chest's and the overflow chest's world cells,
        each kind by its id in stream order, and says what it keeps."""
        for kinds in ItemSorter.KINDS:
            rule = ItemSorter(ItemSorter.SAMPLE[:kinds], casing=STONE)
            placed = rule.turned(Frame((20, FLOOR, 20), "west",
                                       mirrored=True))
            with self.subTest(kinds=kinds):
                line = item_sorter.use(placed, rule)
                chests = ", ".join(
                    f"{item} into the chest at {placed.world_cell(chest)}"
                    for item, chest in zip(ItemSorter.SAMPLE[:kinds],
                                           rule.chests))
                self.assertTrue(line.startswith(
                    f"put items in the hopper at "
                    f"{placed.world_cell((-1, 3, 0))} from above: {chests}, "
                    f"and everything else into the overflow chest at "
                    f"{placed.world_cell((kinds, 3, 0))}; it keeps 42 of "
                    f"each kind it sorts, "), line)
                self.assertIn("it sorts while the line runs free", line)
                self.assertIn("items go in at the intake only", line)
                for item in ItemSorter.SAMPLE[kinds:]:
                    self.assertNotIn(item, line)


class PistonDoorExampleTests(_ExampleCase):
    """``examples/piston_door.py`` on a stone scene, the doorway's low west
    cell in the column (8, 8): the door stands from (5, 63, 7) to
    (11, 67, 9), in hash class 14."""

    example = piston_door

    #: What its session says first at :data:`AT`.
    FIRST = ("piston door at ((5, 63, 7), (11, 67, 9)), facing south, on "
             "minecraft:stone: hash class 14")

    #: What it says right after its result at :data:`AT`.
    USE = ("the door stands open: pull the lever at (5, 65, 9), standing on "
           "(5, 63, 10), and four sticky pistons push its leaves from "
           "(7, 64, 8)..(7, 65, 8) and (10, 64, 8)..(10, 65, 8) into the "
           "doorway at (8, 64, 8)..(9, 65, 8), shutting it; pull it again and "
           "they pull them home, opening it; open, a walk passes from "
           "(8, 63, 6) to (8, 63, 10) and back with no jump; shut, it does "
           "not pass, jump or not")

    RULE = PistonDoor(2, 2, casing=STONE, leaf=SMOOTH)

    #: Where it stands at :data:`AT`, facing south.
    PLACED = RULE.turned(Frame((8, FLOOR, 8), "south"))

    def said(self, found, last: str) -> list:
        """What a session at :data:`AT` says, line for line: its first
        line, the result described, :data:`USE`, the aftercare's report,
        the 24 blocks it changed, and ``last``."""
        return [self.FIRST, found["result"].describe(), self.USE,
                f"  {found['report']!r}", "the session changed 24 blocks",
                last]

    def test_its_session_is_the_lamp_switchs(self):
        """``run`` is one call of ``lay``: a function making the door of
        its casing and leaf, its label, the doorstep one beyond the lever's
        stand, every other argument handed on, and a line after its result
        that walks the passage in the session's dimension over a fresh
        read of the world it was handed; its default ``--name`` is its
        label hyphenated."""
        self.assertIs(piston_door.lay, lamp_switch.lay)
        self.assertIs(piston_door.exit_status, lamp_switch.exit_status)
        self.assertEqual(piston_door.DOORSTEP, (-3, -1, 3))
        calls = []

        def recorded(world, rule, x, z, **keywords):
            calls.append((world, rule, x, z, keywords))
            return {"problems": []}

        with mock.patch.object(piston_door, "lay", recorded):
            found = piston_door.run(
                "a world", 3, 4, y=70, facing="north", mirrored=True,
                casing="minecraft:stone_bricks", leaf="minecraft:glass",
                write=True, name="door-two",
                dimension="minecraft:the_nether", out=print)
            default = self.main("a world", "--at", "3", "4")
            given = self.main(
                "a world", "--at", "5", "6", "--y", "70", "--facing",
                "north", "--mirrored", "--casing", "minecraft:stone_bricks",
                "--leaf", "minecraft:glass", "--write", "--name", "n")
        self.assertEqual(found, {"problems": []})
        self.assertEqual(default, (0, "", ""))
        self.assertEqual(given, (0, "", ""))
        (world, rule, x, z, keywords), (_, cli_default, _, _, defaults), \
            (cli_world, cli_rule, cli_x, cli_z, cli) = calls
        glass = PistonDoor(2, 2, casing="minecraft:stone_bricks",
                           leaf="minecraft:glass")
        self.assertEqual((world, x, z), ("a world", 3, 4))
        self.assertNotIsInstance(rule, PistonDoor)
        self.assertEqual(rule(), glass)
        then = keywords.pop("then")
        self.assertEqual(keywords, {
            "label": "piston door", "doorstep": (-3, -1, 3), "y": 70,
            "facing": "north", "mirrored": True, "write": True,
            "name": "door-two", "dimension": "minecraft:the_nether",
            "out": print})
        self.assertEqual(cli_default(), self.RULE)
        self.assertEqual(defaults["name"], "piston-door")
        self.assertEqual(defaults["name"],
                         defaults["label"].replace(" ", "-"))
        self.assertEqual((cli_world, cli_x, cli_z), ("a world", 5, 6))
        self.assertEqual(cli_rule(), glass)
        cli.pop("then")
        self.assertEqual(cli.pop("out"), print)
        self.assertEqual(cli, {
            "label": "piston door", "doorstep": (-3, -1, 3), "y": 70,
            "facing": "north", "mirrored": True, "write": True, "name": "n",
            "dimension": None})
        asked = []

        def passage(self_, placed, save, *, dimension=None):
            asked.append((self_, placed, save, dimension))
            return []

        placed = glass.turned(Frame((3, 70, 4), "north", mirrored=True))
        with mock.patch.object(PistonDoor, "passage", passage), \
                mock.patch.object(piston_door.MinecraftSave, "load",
                                  lambda path: ("read", path)):
            line = then(placed)
        (made, seen, save, dimension), = asked
        self.assertEqual(made, glass)
        self.assertIs(seen, placed)
        self.assertEqual(save, ("read", os.path.abspath("a world")))
        self.assertEqual(dimension, "minecraft:the_nether")
        self.assertTrue(line.startswith("the door stands open: pull the "
                                        "lever at "), line)

    def test_a_dry_run_exits_0_and_leaves_the_world_as_it_was(self):
        directory, _ = self.scene()
        before = regions(directory)
        found, printed = self.run_example(directory)
        self.assertEqual(found["problems"], [])
        self.assertFalse(found["saved"])
        self.assertRun(found["result"])
        self.assertEqual(printed,
                         self.said(found, "dry run: nothing was saved"))
        self.assertLeftAsFound(directory, before)
        code, said, err = self.main(directory, "--at", "8", "8")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(said.splitlines()[0], self.FIRST)
        self.assertIn(self.USE, said.splitlines())
        self.assertLeftAsFound(directory, before)

    def test_a_write_saves_accepts_and_reads_back(self):
        """``--write``: exit 0, saying last that it saved and accepted, the
        manifest accepted; read back from disk the door stands as its rule
        says at rest and in play, every cell as planned and the doorway
        clear, and its passage over the world as saved still holds."""
        directory, _ = self.scene()
        code, said, err = self.main(directory, "--at", "8", "8", "--write")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(said.splitlines()[-1], (
            "saved and accepted; Worksite.rollback(world, 'piston-door') "
            "undoes it"))
        self.assertIn(f"proof: {RUN}: ", said)
        self.assertIn(self.USE, said.splitlines())
        self.assertAccepted(directory, "piston-door")
        back = MinecraftSave.load(directory)
        self.assertEqual(self.PLACED.verify(back, at_rest=True), [])
        self.assertEqual(self.PLACED.verify(back), [])
        self.assertEqual(
            {cell: back.get_block(*cell).canonical()
             for cell in self.PLACED.world_cells()},
            self.PLACED.world_cells())
        for cell in PistonDoor.DOORWAY:
            self.assertEqual(
                back.get_block(*self.PLACED.world_cell(cell)).name,
                "minecraft:air")
        self.assertEqual(self.RULE.passage(self.PLACED, back), [])

    def test_an_obsidian_leaf_exits_2_in_the_rules_words(self):
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.main(directory, "--at", "8", "8", "--leaf",
                                    "minecraft:obsidian", "--write")
        self.assertEqual((code, said), (2, ""))
        self.assertTrue(err.startswith(
            "error: PistonDoor refuses leaf=minecraft:obsidian: "), err)
        self.assertLeftAsFound(directory, before)

    def test_a_passage_that_does_not_hold_saves_nothing(self):
        """Two blocks of stone over the floor two before the doorway, where
        the walk starts, outside the door's cells and volume: the writer
        lays the door, the passage does not hold, and the session is
        refused as the writer refuses one -- a ``Refused`` naming the fault,
        exit 2 with the first line said and the reason on stderr, the
        snapshot the write took taken back."""
        directory, save = self.scene()
        for up in (1, 2):
            save.set_block(8, FLOOR + up, 6, STONE)
        save.save()
        before = regions(directory)
        fault = ("with the door open nobody walks through from (8, 63, 6) "
                 "to (8, 63, 10) and back")
        with self.assertRaises(Refused) as caught:
            self.run_example(directory, write=True)
        self.assertEqual(caught.exception.faults, [fault])
        self.assertLeftAsFound(directory, before)
        code, said, err = self.main(directory, "--at", "8", "8", "--write")
        self.assertEqual(code, 2)
        self.assertEqual(said.splitlines()[0], self.FIRST)
        self.assertNotIn(self.USE, said)
        self.assertEqual(err, (
            f"error: machine 'piston-door': the passage it is laid for does "
            f"not hold -- {fault}. Nothing was saved\n"))
        self.assertLeftAsFound(directory, before)

    def test_its_use_line_names_the_lever_and_the_doorway(self):
        """In another frame the line names the lever's world cell, the
        stand's, both pairs of leaves and the doorway, and the walk's two
        ends."""
        placed = self.RULE.turned(Frame((20, FLOOR, 20), "west",
                                        mirrored=True))
        directory, _ = self.scene()
        line = piston_door.use(placed, directory, self.RULE)

        def span(*cells):
            world = [placed.world_cell(cell) for cell in cells]
            low = tuple(min(c[i] for c in world) for i in range(3))
            high = tuple(max(c[i] for c in world) for i in range(3))
            return f"{low}..{high}"

        self.assertEqual(line, (
            f"the door stands open: pull the lever at "
            f"{placed.world_cell((-3, 1, 1))}, standing on "
            f"{placed.world_cell((-3, -1, 2))}, and four sticky pistons push "
            f"its leaves from {span((-1, 0, 0), (-1, 1, 0))} and "
            f"{span((2, 0, 0), (2, 1, 0))} into the doorway at "
            f"{span((0, 0, 0), (1, 1, 0))}, shutting it; pull it again and "
            f"they pull them home, opening it; open, a walk passes from "
            f"{placed.world_cell((0, -1, -2))} to "
            f"{placed.world_cell((0, -1, 2))} and back with no jump; shut, "
            f"it does not pass, jump or not"))


if __name__ == "__main__":
    unittest.main()
