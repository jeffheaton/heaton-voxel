"""Tests for the four examples that lay the core set's second group, the
doors and the lock: ``examples/hatch_entrance.py``, ``hidden_door.py``,
``piston_door_3x3.py`` and ``combination_lock.py``.

Each is one call of ``examples/lamp_switch.py``'s ``lay``, so the worksite,
the protected ring, the name guards, the take-out and the exit status are
that example's and held there; what is held here is what each adds -- the
rule it makes and the arguments it hands on, its first line and its line
after the result, written out literally -- and that each session, over
``tests/machine_scene.py``'s 5136 stone scene at the column (8, 8), reads
the shipped verdict table as the writer does, nothing patched: ``proof:
run, 26.4.1``. Every positional machine laid here stands at an interior site
(``scenario.site_class`` not None), but the one the 3x3's seam test lays
on purpose.

For each example (one class each, over :class:`_Group2Case`):

* its session is the lamp switch's: ``run`` is one call of ``lay`` with a
  function making the rule of its arguments, its label, its doorstep,
  every other argument handed on, and a ``then`` line made by its ``use``
  -- for the three with a passage, walking it over a fresh read of the
  world it was handed, in the session's dimension; its default ``--name``
  is its label hyphenated;
* a dry run exits 0, says its first line, the proof ``run, 26.4.1``, its
  ``use`` line and that nothing was saved, and leaves the world's files
  byte for byte;
* ``--write`` saves and accepts, and read back from disk the machine
  stands as its rule says at rest: ``verify == []`` and every cell;
* one refusal exits 2 in the writer's words, the world as it was -- the
  3x3's at a seamed site, naming the shifts onto an interior one;
* its ``use`` line names the world cells of what it speaks of in another
  frame, and says what the rule is honest about.

And for the three passages: walked open over the world as saved, and,
broken by stone where the walk starts, refused as the writer refuses one --
the hidden door's and the 3x3's sessions exit 2 in the passage's words,
nothing saved; the hatch's walk starts on the lever's own stand, so stone
there is the writer's refusal first, and its ``use`` refuses it alone.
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

import combination_lock  # noqa: E402
import hatch_entrance  # noqa: E402
import hidden_door  # noqa: E402
import lamp_switch  # noqa: E402
import piston_door_3x3  # noqa: E402

from heaton_voxel.craft.build.machines.door3 import PistonDoor3  # noqa: E402
from heaton_voxel.craft.build.machines.hatches import (  # noqa: E402
    HatchEntrance)
from heaton_voxel.craft.build.machines.hidden import HiddenDoor  # noqa: E402
from heaton_voxel.craft.build.machines.locks import (  # noqa: E402
    CombinationLock)
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    nearest_interior, site_class)
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase, regions  # noqa: E402

STONE = "minecraft:stone"
BRICKS = "minecraft:stone_bricks"
SMOOTH = "minecraft:smooth_stone"
SHELF = "minecraft:bookshelf"
IRON = "minecraft:iron_trapdoor"
OAK = "minecraft:oak_trapdoor"

#: What the shipped table says of each session here, first in its proof.
RUN = "run, 26.4.1"

#: What a dry run says last.
DRY = "dry run: nothing was saved"

#: How the writer's refusal of a layout the game has not run begins, after
#: the machine's name.
NOT_RUN = ("has not been run in the game as it would stand here -- static, "
           "26.4.1: ")


def _site(placed):
    """``scenario.site_class`` of a placed circuit's site."""
    low, high = placed.box(volume=False)
    size = tuple(top - bottom + 1 for bottom, top in zip(low, high))
    return site_class(placed.corner(), size)


class _Group2Case:
    """What the four examples' tests share: running the example's ``run``
    and ``main`` over a world, the assertions a session left it as it found
    it, and the tests each example is held to, by the class attributes a
    subclass names. A mixin, no test case itself, so that the tests run
    only in the four classes that name an example, each beside
    :class:`~tests.machine_scene.MachineSceneCase`."""

    #: The example module under test.
    example = None
    #: Its label.
    LABEL = ""
    #: The rule its defaults make.
    RULE = None
    #: Its doorstep.
    DOORSTEP = None
    #: ``run``'s rule arguments given, the CLI's, and the rule they make.
    GIVEN = {}
    GIVEN_ARGV = ()
    GIVEN_RULE = None
    #: A refusal: the CLI arguments, and what stderr says, whole.
    REFUSE_ARGV = ()
    REFUSED = ""
    #: What its session says first at :data:`AT`, and right after its
    #: result there.
    FIRST = ""
    USE = ""
    #: Whether ``use`` walks a passage.
    PASSAGE = True

    #: The column ``--at`` names.
    AT = (8, 8)

    @classmethod
    def placed(cls, rule=None, frame=None):
        rule = cls.RULE if rule is None else rule
        return rule.turned(frame or Frame((cls.AT[0], FLOOR, cls.AT[1]),
                                          "south"))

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

    # -- the tests every example is held to ---------------------------------

    def test_its_session_is_the_lamp_switchs(self):
        """``run`` is one call of ``lay``: a function making the rule of
        its arguments, its label, its doorstep, every other argument handed
        on, and ``then`` making ``use``'s line of the placed circuit; the
        CLI's defaults make :data:`RULE` and its default ``--name`` is its
        label hyphenated."""
        example = self.example
        self.assertIs(example.lay, lamp_switch.lay)
        self.assertIs(example.exit_status, lamp_switch.exit_status)
        self.assertEqual(example.DOORSTEP, self.DOORSTEP)
        calls = []

        def recorded(world, rule, x, z, **keywords):
            calls.append((world, rule, x, z, keywords))
            return {"problems": []}

        with mock.patch.object(example, "lay", recorded):
            found = example.run("a world", 3, 4, y=70, facing="north",
                                mirrored=True, write=True, name="n2",
                                dimension="minecraft:the_nether", out=print,
                                **self.GIVEN)
            default = self.main("a world", "--at", "3", "4")
            given = self.main("a world", "--at", "5", "6", "--y", "70",
                              "--facing", "north", "--mirrored",
                              *self.GIVEN_ARGV, "--write", "--name", "n")
        self.assertEqual(found, {"problems": []})
        self.assertEqual(default, (0, "", ""))
        self.assertEqual(given, (0, "", ""))
        (world, rule, x, z, keywords), (_, cli_default, _, _, defaults), \
            (cli_world, cli_rule, cli_x, cli_z, cli) = calls
        self.assertEqual((world, x, z), ("a world", 3, 4))
        self.assertTrue(callable(rule))
        self.assertNotIsInstance(rule, type(self.RULE))
        made = rule()
        self.assertEqual(made, self.GIVEN_RULE)
        then = keywords.pop("then")
        self.assertEqual(keywords, {
            "label": self.LABEL, "doorstep": self.DOORSTEP, "y": 70,
            "facing": "north", "mirrored": True, "write": True, "name": "n2",
            "dimension": "minecraft:the_nether", "out": print})
        self.assertEqual(cli_default(), self.RULE)
        self.assertEqual(defaults["name"], self.LABEL.replace(" ", "-"))
        self.assertEqual((cli_world, cli_x, cli_z), ("a world", 5, 6))
        self.assertEqual(cli_rule(), self.GIVEN_RULE)
        cli.pop("then")
        self.assertEqual(cli.pop("out"), print)
        self.assertEqual(cli, {
            "label": self.LABEL, "doorstep": self.DOORSTEP, "y": 70,
            "facing": "north", "mirrored": True, "write": True, "name": "n",
            "dimension": None})
        placed = made.turned(Frame((3, 70, 4), "north", mirrored=True))
        if not self.PASSAGE:
            self.assertEqual(then(placed), example.use(placed, made))
            return
        # The line walks the passage of the rule made, over a fresh read of
        # the world handed to run, in the session's dimension.
        asked = []

        def passage(self_, seen, save, *, dimension=None):
            asked.append((self_, seen, save, dimension))
            return []

        with mock.patch.object(type(made), "passage", passage), \
                mock.patch.object(example.MinecraftSave, "load",
                                  lambda path: ("read", path)):
            line = then(placed)
        (rule_asked, seen, save, dimension), = asked
        self.assertEqual(rule_asked, self.GIVEN_RULE)
        self.assertIs(seen, placed)
        self.assertEqual(save, ("read", os.path.abspath("a world")))
        self.assertEqual(dimension, "minecraft:the_nether")
        self.assertTrue(line, line)

    def test_its_site_here_is_interior(self):
        """The column every session here lays at puts the machine on an
        interior site: a class, not None, so a positional verdict covers
        it -- and the first line names that class."""
        index = _site(self.placed())
        self.assertIsNotNone(index)
        self.assertIn(f": hash class {index}", self.FIRST)

    def test_a_dry_run_exits_0_and_leaves_the_world_as_it_was(self):
        directory, _ = self.scene()
        before = regions(directory)
        printed = []
        found = self.example.run(directory, *self.AT, out=printed.append)
        self.assertEqual(found["problems"], [])
        self.assertFalse(found["saved"])
        self.assertEqual(found["result"].proof.level, "run")
        self.assertTrue(str(found["result"].proof).startswith(RUN))
        self.assertEqual(printed[:3], [self.FIRST,
                                       found["result"].describe(), self.USE])
        self.assertEqual(printed[-1], DRY)
        self.assertLeftAsFound(directory, before)
        code, said, err = self.main(directory, "--at", *map(str, self.AT))
        self.assertEqual((code, err), (0, ""))
        lines = said.splitlines()
        self.assertEqual(lines[0], self.FIRST)
        self.assertIn(f"proof: {RUN}: ", said)
        self.assertIn(self.USE, lines)
        self.assertEqual(lines[-1], DRY)
        self.assertLeftAsFound(directory, before)

    def test_a_write_saves_accepts_and_reads_back(self):
        """``--write``: exit 0, saying last that it saved and accepted, the
        manifest accepted; read back from disk in a fresh load the machine
        stands as its rule says at rest -- ``verify`` finds nothing, and
        every cell is the rule's -- and, where it has one, its passage over
        the world as saved still holds."""
        directory, _ = self.scene()
        name = self.LABEL.replace(" ", "-")
        code, said, err = self.main(directory, "--at", *map(str, self.AT),
                                    "--write")
        self.assertEqual((code, err), (0, ""))
        self.assertIn(f"proof: {RUN}: ", said)
        self.assertIn(self.USE, said.splitlines())
        self.assertEqual(said.splitlines()[-1], (
            f"saved and accepted; Worksite.rollback(world, {name!r}) "
            f"undoes it"))
        with open(os.path.join(directory, "worksites", name,
                               "manifest.json"), encoding="utf-8") as handle:
            self.assertIsNotNone(json.load(handle).get("accepted"))
        back = MinecraftSave.load(directory)
        placed = self.placed()
        self.assertEqual(placed.verify(back, at_rest=True), [])
        self.assertEqual(placed.verify(back), [])
        self.assertEqual({cell: back.get_block(*cell).canonical()
                          for cell in placed.world_cells()},
                         placed.world_cells())
        if self.PASSAGE:
            self.assertEqual(self.RULE.passage(placed, back), [])
        self.read_back(back, placed)

    def read_back(self, back, placed):
        """What else a rule's write must read back as, beyond its cells:
        nothing more by default."""

    def test_a_refusal_exits_2_in_the_writers_words(self):
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.main(directory, "--at", *map(str, self.AT),
                                    *self.REFUSE_ARGV, "--write")
        self.assertEqual(code, 2)
        self.assertEqual(said.splitlines(), [self.FIRST])
        self.assertNotIn(DRY, said)
        self.assertTrue(err.startswith(self.REFUSED), err)
        self.assertTrue(err.endswith(". Nothing was written\n"), err)
        self.assertLeftAsFound(directory, before)


class _PassageCase:
    """The broken-passage test for the two doors whose walk starts away
    from the lever: stone over the floor block :data:`NEAR` names, outside
    the door's cells and volume. The writer lays the door; its passage does
    not hold, and the session is refused as the writer refuses one -- a
    ``Refused`` naming the fault, exit 2 with the first line said and the
    reason on stderr, the snapshot the write took taken back."""

    #: The fault the walk names at :data:`AT` with the start blocked.
    FAULT = ""

    def test_a_passage_that_does_not_hold_saves_nothing(self):
        directory, save = self.scene()
        start = self.placed().world_cell(self.RULE.NEAR)
        for up in (1, 2):
            save.set_block(start[0], start[1] + up, start[2], STONE)
        save.save()
        before = regions(directory)
        with self.assertRaises(Refused) as caught:
            self.example.run(directory, *self.AT, write=True,
                             out=lambda line: None)
        self.assertEqual(caught.exception.faults, [self.FAULT])
        self.assertLeftAsFound(directory, before)
        code, said, err = self.main(directory, "--at", *map(str, self.AT),
                                    "--write")
        self.assertEqual(code, 2)
        self.assertEqual(said.splitlines()[0], self.FIRST)
        self.assertNotIn(self.USE, said)
        name = self.LABEL.replace(" ", "-")
        self.assertEqual(err, (
            f"error: machine {name!r}: the passage it is laid for does not "
            f"hold -- {self.FAULT}. Nothing was saved\n"))
        self.assertLeftAsFound(directory, before)


class HatchEntranceExampleTests(_Group2Case, MachineSceneCase):
    """``examples/hatch_entrance.py``: an iron hatch one wide, its trapdoor
    in the column (8, 8), from (8, 60, 7) to (9, 65, 9)."""

    example = hatch_entrance
    LABEL = "hatch entrance"
    RULE = HatchEntrance(1, trapdoor=IRON, casing=STONE)
    DOORSTEP = (0, -1, 2)
    GIVEN = {"width": 2, "trapdoor": OAK, "casing": BRICKS}
    GIVEN_ARGV = ("--width", "2", "--trapdoor", OAK, "--casing", BRICKS)
    GIVEN_RULE = HatchEntrance(2, trapdoor=OAK, casing=BRICKS)
    REFUSE_ARGV = ("--trapdoor", "minecraft:birch_trapdoor")
    REFUSED = f"error: machine 'hatch-entrance' {NOT_RUN}nothing here has run"
    FIRST = ("hatch entrance at ((8, 60, 7), (9, 65, 9)), facing south, on "
             "minecraft:stone: hash class 3; it holds no dust and no piston, "
             "so a verdict of it covers every site")
    USE = ("pull the lever at (9, 64, 8), standing on (8, 63, 9), and the "
           "trapdoor at (8, 63, 8) opens in the same game tick; push it back "
           "and it shuts; open, a climb passes from (8, 63, 9) down the "
           "ladder to (8, 60, 8) and back with no jump; shut, nothing passes, "
           "jump or not; an iron trapdoor opens to the lever alone, never to "
           "a hand; the game's verdicts are of iron and oak trapdoors, and a "
           "trapdoor of another kind is static and, once opened, reads as off "
           "its rule to verify until a run records it; a sculk sensor hears "
           "it open and shut, which the writer does not count; nobody below "
           "can work the lever")

    #: The two-wide sample at :data:`AT`, which holds dust.
    WIDE = HatchEntrance(2, trapdoor=IRON, casing=STONE)

    def test_its_site_here_is_interior(self):
        """Width 1 holds no dust and no piston, so the first line says a
        verdict covers every site; width 2 is positional, and at (8, 8) it
        stands on an interior site, class 2."""
        super().test_its_site_here_is_interior()
        self.assertEqual(_site(self.placed(self.WIDE)), 2)

    def test_a_wide_hatch_writes_and_reads_back(self):
        """``--width 2``: its first line names class 2, its proof is the
        shipped ``run`` at every class, and read back the hatch stands at
        rest, its two trapdoors shut and its passage holding."""
        directory, _ = self.scene()
        code, said, err = self.main(directory, "--at", "8", "8", "--width",
                                    "2", "--write")
        self.assertEqual((code, err), (0, ""))
        lines = said.splitlines()
        self.assertEqual(lines[0], (
            "hatch entrance at ((7, 60, 7), (9, 65, 9)), facing south, on "
            "minecraft:stone: hash class 2"))
        self.assertIn(f"proof: {RUN}: ", said)
        self.assertIn(
            "pull the lever at (9, 64, 7), standing on (8, 63, 9), and the "
            "trapdoors at (7, 63, 8)..(8, 63, 8) open in the same game tick; "
            "push it back and they shut; ", said)
        back = MinecraftSave.load(directory)
        placed = self.placed(self.WIDE)
        self.assertEqual(placed.verify(back, at_rest=True), [])
        self.assertEqual(self.WIDE.passage(placed, back), [])

    def test_its_use_line_names_the_cells_and_the_hand(self):
        """In another frame the line names the lever, its stand, the
        trapdoor and the climb's two ends by their world cells; an oak
        trapdoor opens to a hand too, which no run has shown, and an iron
        one to the lever alone."""
        directory, _ = self.scene()
        for rule in (HatchEntrance(1, trapdoor=OAK, casing=STONE), self.WIDE):
            placed = rule.turned(Frame((20, FLOOR, 30), "west",
                                       mirrored=True))
            cell = placed.world_cell
            with self.subTest(rule=rule):
                line = hatch_entrance.use(placed, directory, rule)
                doors = (f"the trapdoor at {cell((0, -1, 0))} opens"
                         if rule.width == 1 else
                         f"the trapdoors at ")
                self.assertTrue(line.startswith(
                    f"pull the lever at {cell(rule.lever)}, standing on "
                    f"{cell((0, -1, 1))}, and {doors}"), line)
                self.assertIn(
                    f"a climb passes from {cell((0, -1, 1))} down the ladder "
                    f"to {cell((0, -4, 0))} and back with no jump", line)
                hand = "a hand opens it too, which no run has shown"
                self.assertEqual(hand in line, rule.trapdoor.name == OAK)
                self.assertEqual("opens to the lever alone" in line,
                                 rule.trapdoor.name == IRON)
                self.assertIn("a sculk sensor hears it", line)
                self.assertIn("a trapdoor of another kind is static", line)

    def test_its_passage_refuses_a_blocked_rim(self):
        """Stone over the near rim, where the climb starts: the walk starts
        on the lever's own stand, so the writer refuses it first, in its
        walk's words, nothing saved; ``use`` over the same world, the hatch
        laid in the plan, refuses it alone in the passage's words."""
        directory, save = self.scene()
        near = self.placed().world_cell(HatchEntrance.NEAR)
        save.set_block(near[0], near[1] + 1, near[2], STONE)
        save.save()
        before = regions(directory)
        code, said, err = self.main(directory, "--at", "8", "8", "--write")
        self.assertEqual(code, 2)
        self.assertEqual(err, (
            "error: machine 'hatch-entrance' cannot be written: a player "
            "cannot come to its controls from the doorstep and go back -- "
            "nobody can get from the doorstep (8, 63, 10) to (8, 63, 9), "
            "where a player stands to work port 'switch'. Nothing was "
            "written\n"))
        self.assertLeftAsFound(directory, before)
        with self.assertRaises(Refused) as caught:
            hatch_entrance.use(self.placed(), directory, self.RULE,
                               name="hatch-entrance")
        fault = ("with the hatch open nobody climbs from (8, 63, 9) down to "
                 "(8, 60, 8) and back")
        self.assertEqual(caught.exception.faults, [fault])
        self.assertEqual(str(caught.exception), (
            f"machine 'hatch-entrance': the passage it is laid for does not "
            f"hold -- {fault}. Nothing was saved"))

    def test_a_width_the_rule_has_not_is_its_own_words(self):
        code, said, err = self.main("a world", "--at", "8", "8", "--width",
                                    "3")
        self.assertEqual((code, said), (2, ""))
        self.assertEqual(err, (
            "error: HatchEntrance is built 1 or 2 wide: a hatch 3 wide is a "
            "layout the game has not run\n"))


class HiddenDoorExampleTests(_Group2Case, _PassageCase, MachineSceneCase):
    """``examples/hidden_door.py``: a bookshelf face, its opening in the
    column (8, 8), from (6, 63, 7) to (9, 66, 10)."""

    example = hidden_door
    LABEL = "hidden door"
    RULE = HiddenDoor(face=SHELF, leaf=SHELF, casing=STONE)
    DOORSTEP = (-2, -1, -3)
    GIVEN = {"face": BRICKS, "leaf": SMOOTH, "casing": BRICKS}
    GIVEN_ARGV = ("--face", BRICKS, "--leaf", SMOOTH, "--casing", BRICKS)
    GIVEN_RULE = HiddenDoor(face=BRICKS, leaf=SMOOTH, casing=BRICKS)
    REFUSE_ARGV = ("--leaf", "minecraft:oak_planks")
    REFUSED = f"error: machine 'hidden-door' {NOT_RUN}nothing here has run"
    FIRST = ("hidden door at ((6, 63, 7), (9, 66, 10)), facing south, on "
             "minecraft:stone: hash class 14")
    USE = ("the door stands open: pull the lever at (6, 65, 7), standing on "
           "(6, 63, 6), and two sticky pistons push its leaves from "
           "(7, 64, 9)..(7, 65, 9) into (8, 64, 9)..(8, 65, 9), across the "
           "back of the opening at (8, 64, 8)..(8, 65, 8), shutting it; pull "
           "it again and they pull them home, opening it; open, a walk passes "
           "from (8, 63, 6) to (8, 63, 11) and back with no jump; shut, it "
           "does not pass, jump or not; it stands open at rest and the lever "
           "hides it, since a piston is written retracted; shut, it is a "
           "niche one block deep in the face, not flush; its one lever is on "
           "the room side, in sight, and nobody behind the face can work it")
    FAULT = ("with the door open nobody walks through from (8, 63, 6) to "
             "(8, 63, 11) and back")

    def read_back(self, back, placed):
        """The opening and the sweep behind it clear, the leaves at
        home."""
        for cell in HiddenDoor.OPENING + HiddenDoor.SWEEP:
            self.assertEqual(back.get_block(*placed.world_cell(cell)).name,
                             "minecraft:air")
        for cell in HiddenDoor.HOMES.values():
            self.assertEqual(back.get_block(*placed.world_cell(cell)).name,
                             SHELF)

    def test_its_use_line_names_the_lever_and_the_opening(self):
        placed = self.RULE.turned(Frame((20, FLOOR, 30), "east",
                                        mirrored=True))
        directory, _ = self.scene()
        cell = placed.world_cell
        line = hidden_door.use(placed, directory, self.RULE)
        self.assertTrue(line.startswith(
            f"the door stands open: pull the lever at {cell((-2, 1, -1))}, "
            f"standing on {cell((-2, -1, -2))}, and two sticky pistons push "
            f"its leaves from "), line)
        for local in ((-1, 0, 1), (0, 1, 1), (0, 0, 0), (0, -1, -2),
                      (0, -1, 3)):
            self.assertIn(str(cell(local)), line)
        self.assertIn("it stands open at rest and the lever hides it", line)
        self.assertIn("in sight", line)


class PistonDoor3ExampleTests(_Group2Case, _PassageCase, MachineSceneCase):
    """``examples/piston_door_3x3.py``: the doorway's low west cell in the
    column (8, 8), from (1, 61, 7) to (13, 69, 12)."""

    example = piston_door_3x3
    LABEL = "piston door 3x3"
    RULE = PistonDoor3(casing=STONE, leaf=SMOOTH)
    DOORSTEP = (-9, -1, 2)
    GIVEN = {"casing": BRICKS, "leaf": STONE}
    GIVEN_ARGV = ("--casing", BRICKS, "--leaf", STONE)
    GIVEN_RULE = PistonDoor3(casing=BRICKS, leaf=STONE)
    #: A seamed site: --at 8 -4, its box's low corner (1, 61, -4).
    SEAMED = (8, -4)
    REFUSE_ARGV = ()
    FIRST = ("piston door 3x3 at ((1, 61, 7), (13, 69, 12)), facing south, "
             "on minecraft:stone: hash class 12")
    USE = ("the door stands open: pull the lever at (1, 65, 10), standing on "
           "(0, 63, 10), and nine sticky pistons shut the doorway at "
           "(8, 64, 8)..(10, 66, 8) 13 game ticks later -- the rows and the "
           "east leaf first, then the honey block, which carries the center "
           "leaf and stands at (8, 65, 8) once it is shut; pull it again and "
           "it opens 14 ticks later; open, a walk passes from (9, 63, 6) to "
           "(9, 63, 10) and back with no jump; shut, it does not pass, jump "
           "or not; it stands open at rest and the lever shuts it, since a "
           "piston is written retracted; a honey block is one of the nine "
           "cells shut; the motion model replays nothing of it -- its front "
           "piston's second travel starts where its first ended -- so the "
           "game's run is all that speaks for its strokes, and verify reads "
           "it as its rule only open")
    FAULT = ("with the door open nobody walks through from (9, 63, 6) to "
             "(9, 63, 10) and back")

    def test_a_refusal_exits_2_in_the_writers_words(self):
        """At a seamed site: the first line names the residue and the
        shifts onto an interior site, and the writer's refusal, passed on
        whole, names the same shifts; moved by the first, the door stands
        on an interior site and a dry run exits 0."""
        placed = self.placed(frame=Frame((self.SEAMED[0], FLOOR,
                                          self.SEAMED[1]), "south"))
        self.assertIsNone(_site(placed))
        low, high = placed.box(volume=False)
        size = tuple(top - bottom + 1 for bottom, top in zip(low, high))
        shifts = nearest_interior(placed.corner(), size)
        self.assertEqual(shifts[0], (0, 0, 4))
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.main(directory, "--at",
                                    *map(str, self.SEAMED), "--write")
        self.assertEqual(code, 2)
        self.assertEqual(said.splitlines(), [
            f"piston door 3x3 at ((1, 61, -5), (13, 69, 0)), facing south, "
            f"on minecraft:stone: hash seamed, residue 0xff860; moved by any "
            f"of {list(shifts)} it stands on an interior site, which a "
            f"verdict can cover"])
        named = " or ".join([", ".join(map(str, shifts[:-1])),
                             str(shifts[-1])])
        self.assertTrue(err.startswith(
            f"error: machine 'piston-door-3x3' {NOT_RUN}this site is seamed, "
            f"residue 0xff860: its footprint crosses a hash seam, where the "
            f"game did not run this layout facing south; moved by {named} it "
            f"stands on an interior site. "), err)
        self.assertTrue(err.endswith(". Nothing was written\n"), err)
        self.assertLeftAsFound(directory, before)
        moved = (self.SEAMED[0] + shifts[0][0], self.SEAMED[1] + shifts[0][2])
        self.assertIsNotNone(_site(self.placed(frame=Frame(
            (moved[0], FLOOR, moved[1]), "south"))))
        code, said, err = self.main(directory, "--at", *map(str, moved))
        self.assertEqual((code, err), (0, ""))
        self.assertIn(f"proof: {RUN}: ", said)

    def read_back(self, back, placed):
        """The doorway clear, the honey and every leaf at home."""
        for cell in PistonDoor3.DOORWAY:
            self.assertEqual(back.get_block(*placed.world_cell(cell)).name,
                             "minecraft:air")
        self.assertEqual(
            back.get_block(*placed.world_cell(PistonDoor3.CARRIER)).name,
            PistonDoor3.HONEY)
        for cell in PistonDoor3.HOMES.values():
            self.assertEqual(back.get_block(*placed.world_cell(cell)).name,
                             SMOOTH)

    def test_its_use_line_names_the_lever_and_the_doorway(self):
        placed = self.RULE.turned(Frame((20, FLOOR, 30), "north",
                                        mirrored=True))
        directory, _ = self.scene()
        cell = placed.world_cell
        line = piston_door_3x3.use(placed, directory, self.RULE)
        self.assertTrue(line.startswith(
            f"the door stands open: pull the lever at {cell((-7, 1, 2))}, "
            f"standing on {cell((-8, -1, 2))}, and nine sticky pistons shut "
            f"the doorway at "), line)
        for local in ((0, 0, 0), (2, 2, 0), (0, 1, 0), (1, -1, -2),
                      (1, -1, 2)):
            self.assertIn(str(cell(local)), line)
        ticks = PistonDoor3.arithmetic()
        self.assertIn(f" {ticks['closed']} game ticks later", line)
        self.assertIn(f"it opens {ticks['opened']} ticks later", line)
        self.assertIn("a honey block is one of the nine cells shut", line)
        self.assertIn("the motion model replays nothing of it", line)


class CombinationLockExampleTests(_Group2Case, MachineSceneCase):
    """``examples/combination_lock.py``: dial and key at 0, its middle in
    the column (8, 8), from (6, 64, 3) to (10, 67, 13)."""

    example = combination_lock
    LABEL = "combination lock"
    RULE = CombinationLock(0, 0, casing=STONE)
    DOORSTEP = (0, -1, -7)
    GIVEN = {"dial": 3, "key": 4, "casing": BRICKS}
    GIVEN_ARGV = ("--dial", "3", "--key", "4", "--casing", BRICKS)
    GIVEN_RULE = CombinationLock(3, 4, casing=BRICKS)
    REFUSE_ARGV = ("--dial", "2", "--key", "5")
    REFUSED = (f"error: machine 'combination-lock' {NOT_RUN}nothing here has "
               f"run")
    PASSAGE = False
    FIRST = ("combination lock at ((6, 64, 3), (10, 67, 13)), facing south, "
             "on minecraft:stone: hash class 10; it holds no dust and no "
             "piston, so a verdict of it covers every site")
    USE = ("the lamp at (8, 67, 8) is lit: the dial at (8, 65, 3) and the key "
           "at (8, 65, 13) both stand at 0 turns; to set the code, turn the "
           "key frame, standing on (8, 63, 14), and the lamp goes dark; then "
           "turn the dial frame, standing on (8, 63, 2), the same number of "
           "clicks, and it lights again; every other dial position leaves it "
           "dark; it is written lit, its dial and key at one turn; the lamp "
           "follows the frames about 14 game ticks behind by the arithmetic, "
           "which no run shows, since no step of the game's test server turns "
           "a frame; it is one tumbler of eight combinations and a lamp, with "
           "power out at the lamp's cell, not a door, and no try lever; "
           "verify names a frame turned since it was written")

    def read_back(self, back, placed):
        """The lamp and the torch lit."""
        for cell in (CombinationLock.LAMP, CombinationLock.TORCH):
            self.assertEqual(
                back.get_block(*placed.world_cell(cell)).properties["lit"],
                "true")

    def test_a_turn_past_7_is_the_rules_words(self):
        code, said, err = self.main("a world", "--at", "8", "8", "--dial",
                                    "9")
        self.assertEqual((code, said), (2, ""))
        self.assertEqual(err, (
            "error: CombinationLock's dial is a whole number from 0 to 7, the "
            "eighth turns its frame is written at, not 9\n"))

    def test_its_use_line_names_the_frames_and_how_to_set_the_code(self):
        """In another frame, lit where the dial and the key agree and dark,
        with the clicks to turn, where they do not."""
        for dial, key in ((3, 3), (1, 0), (0, 1)):
            rule = CombinationLock(dial, key, casing=STONE)
            placed = rule.turned(Frame((20, FLOOR, 30), "west",
                                       mirrored=True))
            cell = placed.world_cell
            with self.subTest(dial=dial, key=key):
                line = combination_lock.use(placed, rule)
                word = "lit" if dial == key else "dark"
                self.assertTrue(line.startswith(
                    f"the lamp at {cell((0, 3, 0))} is {word}: the dial at "
                    f"{cell((0, 1, -5))} "), line)
                self.assertIn(str(cell((0, 1, 5))), line)
                self.assertIn(str(cell((0, -1, -6))), line)
                self.assertIn(str(cell((0, -1, 6))), line)
                self.assertIn(f"it is written {word}", line)
                if dial != key:
                    clicks = (key - dial) % 8
                    self.assertIn(
                        f"{clicks} {'click' if clicks == 1 else 'clicks'} "
                        f"and it lights", line)
                self.assertIn("about 14 game ticks behind", line)
                self.assertIn("not a door", line)


if __name__ == "__main__":
    unittest.main()
