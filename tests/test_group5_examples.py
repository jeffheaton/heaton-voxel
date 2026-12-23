"""Tests for the four examples that lay the later track's group 5, the rest
of the doors: ``examples/jeb_door.py``, ``vault_door.py``,
``painting_door.py`` and ``book_key.py``.

Each is one call of ``examples/lamp_switch.py``'s ``lay``, so the worksite,
the protected ring, the name guards, the take-out and the exit status are
that example's and held there; what is held here is what each adds -- the
rule it makes and the arguments it hands on, its first line and its line
after the result, written out literally -- over ``tests/machine_scene.py``'s
5136 stone scene at the column (8, 8), where every one of them stands on an
interior site (``scenario.site_class`` not None).

The verdict table is the shipped one, with a pass made here for each
sample the four families' runs vendor, in all eight frames, wherever the
shipped table has none for its layout: until the game's runs are vendored
(``jebs``, ``vaults``, ``paintings``, ``bookkeys``), a pass made here stands
in for each, and once they are, the shipped verdict is the one read. No
number of the game's is in a pass made here, so what the proof line says
after ``run, 26.4.1`` is not held.

For each example (one class each, over :class:`_Group5Case`):

* its session is the lamp switch's: ``run`` is one call of ``lay`` with a
  function making the rule of its arguments, its label, its doorstep,
  every other argument handed on, and a ``then`` line made by its ``use``;
  its default ``--name`` is its label hyphenated;
* ``--write`` saves and accepts, saying its first line, its proof ``run,
  26.4`` and its ``use`` line, and read back from disk the machine stands
  as its rule says at rest: ``verify == []`` and every cell, and its
  passage over the world as saved holds;
* a second ``--write`` over itself, under another name with ``--y`` the
  floor the first stood on, saves and accepts and writes no block, every
  cell already standing;
* its ``use`` line names the world cells of what it speaks of in another
  frame, and the ticks the rule's arithmetic gives.

And beside them: a door at a seamed site, whose first line names the
shifts onto an interior one; a painting door other than the sample, handed
to ``lay`` at ``proof="static"`` and saying so in its first line; and a
book key with no ``--key``.
"""

from __future__ import annotations

import inspect
import io
import json
import os
import sys
import unittest
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)
sys.path.insert(0, os.path.join(_ROOT, "examples"))

import book_key  # noqa: E402
import jeb_door  # noqa: E402
import lamp_switch  # noqa: E402
import painting_door  # noqa: E402
import vault_door  # noqa: E402

from heaton_voxel.craft.build.machines import proven  # noqa: E402
from heaton_voxel.craft.build.machines.bookkey import BookKey  # noqa: E402
from heaton_voxel.craft.build.machines.flush import JebDoor  # noqa: E402
from heaton_voxel.craft.build.machines.gallery import (  # noqa: E402
    PaintingDoor)
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    POSITIONAL_BLOCKS, nearest_interior, site_class)
from heaton_voxel.craft.build.machines.staged import VaultDoor  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase, regions  # noqa: E402

STONE = "minecraft:stone"
BRICKS = "minecraft:stone_bricks"
SMOOTH = "minecraft:smooth_stone"
SHELF = "minecraft:bookshelf"
PAINTING = "minecraft:painting"

#: What the table says of each session here, first in its proof.
RUN = "run, 26.4.1"

#: The eight frames a pass made here covers.
FRAMES = tuple((facing, mirrored)
               for facing in ("south", "west", "north", "east")
               for mirrored in (False, True))

#: The samples each family's run vendors: the rules whose cases' passes
#: the table made here holds, and the family each is run in.
SAMPLES = (
    (JebDoor(casing=STONE, leaf=SMOOTH), "jebs"),
    (VaultDoor(casing=STONE, leaf=SMOOTH), "vaults"),
    (PaintingDoor(casing=STONE), "paintings"),
    (BookKey(casing=STONE, face=SHELF, leaf=SHELF), "bookkeys"),
)


def _positional(circuit) -> bool:
    return any(state.name in POSITIONAL_BLOCKS
               for state in circuit.turned(Frame((0, 0, 0), "south"))
               .world_cells().values())


def passes(samples=SAMPLES) -> dict:
    """A pass of each case of ``samples`` that must pass, at each of the
    eight frames, every class, pinned to each turned layout's own digest,
    as a run of the game would pin it: ``{layout digest: verdicts}``."""
    found = {}
    for rule, family in samples:
        for ident, circuit, scenarios, expect in rule.cases():
            if expect != "pass":
                continue
            positional = _positional(circuit)
            found[circuit.layout_digest()] = tuple(
                proven.Verdict(
                    facing=facing, mirrored=mirrored, outcome="pass",
                    classes=proven.ALL_CLASSES, seams=frozenset(),
                    positional=positional,
                    scenarios=tuple(each.name for each in scenarios),
                    scenario_digests=tuple(each.digest()
                                           for each in scenarios),
                    failed=None, rule=ident, family=family,
                    placed=circuit.turned(Frame(
                        (0, 0, 0), facing, mirrored=mirrored)).placed_digest(),
                    deterministic=True, launches=2, repeats=5,
                    game=proven.GAME_VERSION,
                    data_version=proven.DATA_VERSION)
                for facing, mirrored in FRAMES)
    return found


def _site(placed):
    """``scenario.site_class`` of a placed circuit's site."""
    low, high = placed.box(volume=False)
    size = tuple(top - bottom + 1 for bottom, top in zip(low, high))
    return site_class(placed.corner(), size)


class _Group5Case:
    """What the four examples' tests share: the verdict table, running the
    example's ``run`` and ``main`` over a world, and the tests each example
    is held to, by the class attributes a subclass names. A mixin, no test
    case itself, so that the tests run only in the classes that name an
    example, each beside :class:`~tests.machine_scene.MachineSceneCase`."""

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
    #: What its session says first at :data:`AT`, and right after its
    #: result there.
    FIRST = ""
    USE = ""
    #: Whether ``use`` walks a passage.
    PASSAGE = True
    #: The keywords ``run`` hands ``lay`` beyond the session's own.
    EXTRA = {}

    #: The column ``--at`` names.
    AT = (8, 8)

    def setUp(self):
        super().setUp()
        table = passes()
        table.update(proven.VERDICTS)
        patcher = mock.patch.object(proven, "VERDICTS", table)
        patcher.start()
        self.addCleanup(patcher.stop)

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

    def recorded(self, **given) -> tuple:
        """``run`` and ``main`` over ``lay`` recorded: the default CLI's
        call, then ``run``'s with ``given``, then the CLI's with
        :data:`GIVEN_ARGV`, each ``(world, rule, x, z, keywords)``."""
        calls = []

        def recorded(world, rule, x, z, **keywords):
            calls.append((world, rule, x, z, keywords))
            return {"problems": []}

        with mock.patch.object(self.example, "lay", recorded):
            default = self.main("a world", "--at", "3", "4")
            found = self.example.run("a world", 3, 4, y=70, facing="north",
                                     mirrored=True, write=True, name="n2",
                                     dimension="minecraft:the_nether",
                                     out=print, **given)
            cli = self.main("a world", "--at", "5", "6", "--y", "70",
                            "--facing", "north", "--mirrored",
                            *self.GIVEN_ARGV, "--write", "--name", "n")
        self.assertEqual((default, found, cli),
                         ((0, "", ""), {"problems": []}, (0, "", "")))
        return tuple(calls)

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
        default, given, cli = self.recorded(**self.GIVEN)
        _, cli_default, _, _, defaults = default
        self.assertEqual(cli_default(), self.RULE)
        self.assertEqual(defaults["name"], self.LABEL.replace(" ", "-"))
        world, rule, x, z, keywords = given
        self.assertEqual((world, x, z), ("a world", 3, 4))
        self.assertTrue(callable(rule))
        made = rule()
        self.assertEqual(made, self.GIVEN_RULE)
        then = keywords.pop("then")
        out = keywords.pop("out")
        self.assertEqual(keywords, {
            "label": self.LABEL, "doorstep": self.DOORSTEP, "y": 70,
            "facing": "north", "mirrored": True, "write": True, "name": "n2",
            "dimension": "minecraft:the_nether", **self.EXTRA})
        self.held_out(out)
        cli_world, cli_rule, cli_x, cli_z, cli_keywords = cli
        self.assertEqual((cli_world, cli_x, cli_z), ("a world", 5, 6))
        self.assertEqual(cli_rule(), self.GIVEN_RULE)
        placed = made.turned(Frame((3, 70, 4), "north", mirrored=True))
        if not self.PASSAGE:
            self.assertEqual(then(placed), example.use(placed, "a world",
                                                       made))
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

    def held_out(self, out):
        """The ``out`` ``run`` handed ``lay``: the one it was given."""
        self.assertIs(out, print)

    def test_its_site_here_is_interior(self):
        """The column every session here lays at puts the machine on an
        interior site -- a class, not None -- and the first line names that
        class."""
        index = _site(self.placed())
        self.assertIsNotNone(index)
        self.assertIn(f": hash class {index}", self.FIRST)

    def test_a_write_says_its_proof_and_use_and_reads_back(self):
        """``--write``: exit 0, its first line, the proof ``run, 26.4.1`` and
        its ``use`` line said, and last that it saved and accepted, the
        manifest accepted; read back from disk in a fresh load the machine
        stands as its rule says at rest -- ``verify`` finds nothing, and
        every cell is the rule's -- and, where it has one, its passage over
        the world as saved holds."""
        directory, _ = self.scene()
        name = self.LABEL.replace(" ", "-")
        code, said, err = self.main(directory, "--at", *map(str, self.AT),
                                    *self.ARGV, "--write")
        self.assertEqual((code, err), (0, ""))
        lines = said.splitlines()
        self.assertEqual(lines[0], self.FIRST)
        self.assertIn(f"proof: {RUN}: ", said)
        self.assertIn(self.USE, lines)
        self.assertEqual(lines[-1], (
            f"saved and accepted; Worksite.rollback(world, {name!r}) "
            f"undoes it"))
        with open(os.path.join(directory, "worksites", name,
                               "manifest.json"), encoding="utf-8") as handle:
            self.assertIsNotNone(json.load(handle).get("accepted"))
        back = MinecraftSave.load(directory)
        placed = self.placed()
        self.assertEqual(placed.verify(back, at_rest=True), [])
        self.assertEqual({cell: back.get_block(*cell).canonical()
                          for cell in placed.world_cells()},
                         placed.world_cells())
        if self.PASSAGE:
            self.assertEqual(self.RULE.passage(placed, back), [])
        self.read_back(back, placed)
        # Over itself: under another name, the floor the first stood on
        # named with --y, every cell already standing and none written.
        again = f"{name}-again"
        printed = []
        found = self.example.run(directory, *self.AT, y=FLOOR, write=True,
                                 name=again, out=printed.append,
                                 **self.RUN_GIVEN)
        self.assertEqual(found["problems"], [])
        self.assertTrue(found["saved"])
        result = found["result"]
        self.assertEqual((result.written, result.already, result.removed),
                         (0, len(placed.world_cells()), {}))
        self.assertEqual(str(result.proof).split(":")[0], RUN)
        self.assertEqual(printed[0], self.FIRST)
        self.assertIn(self.USE, printed)
        self.assertEqual(printed[-1], (
            f"saved and accepted; Worksite.rollback(world, {again!r}) "
            f"undoes it"))
        back = MinecraftSave.load(directory)
        self.assertEqual(placed.verify(back, at_rest=True), [])
        self.read_back(back, placed)

    #: The CLI arguments and ``run`` keywords the write tests add.
    ARGV = ()
    RUN_GIVEN = {}

    def read_back(self, back, placed):
        """What else a rule's write must read back as, beyond its cells:
        nothing more by default."""


class _PassageCase:
    """The broken-passage test for a door: stone over the floor block
    :data:`NEAR` names, where the walk starts. The writer lays the door;
    its passage does not hold, and the session is refused as the writer
    refuses one -- exit 2 with the first line said and the reason on
    stderr, the world as it was."""

    #: The fault the walk names at :data:`AT` with the start blocked.
    FAULT = ""

    def test_a_passage_that_does_not_hold_saves_nothing(self):
        directory, save = self.scene()
        start = self.placed().world_cell(self.RULE.NEAR)
        for up in (1, 2):
            save.set_block(start[0], start[1] + up, start[2], STONE)
        save.save()
        before = regions(directory)
        code, said, err = self.main(directory, "--at", *map(str, self.AT),
                                    *self.ARGV, "--write")
        self.assertEqual(code, 2)
        self.assertEqual(said.splitlines()[0], self.FIRST)
        self.assertNotIn(self.USE, said)
        name = self.LABEL.replace(" ", "-")
        self.assertEqual(err, (
            f"error: machine {name!r}: the passage it is laid for does not "
            f"hold -- {self.FAULT}. Nothing was saved\n"))
        after = regions(directory)
        self.assertEqual(sorted(after), sorted(before))
        for file in after:
            self.assertTrue(after[file] == before[file], file)
        self.assertFalse(os.path.exists(os.path.join(directory, "worksites")))


class JebDoorExampleTests(_Group5Case, _PassageCase, MachineSceneCase):
    """``examples/jeb_door.py``: the doorway's low west cell in the column
    (8, 8), from (4, 61, 6) to (10, 68, 10)."""

    example = jeb_door
    LABEL = "jeb door"
    RULE = JebDoor(casing=STONE, leaf=SMOOTH)
    DOORSTEP = (0, -1, -3)
    GIVEN = {"casing": BRICKS, "leaf": STONE}
    GIVEN_ARGV = ("--casing", BRICKS, "--leaf", STONE)
    GIVEN_RULE = JebDoor(casing=BRICKS, leaf=STONE)
    FIRST = ("jeb door at ((4, 61, 6), (10, 68, 10)), facing south, on "
             "minecraft:stone: hash class 13")
    USE = ("the door stands open: press either button -- the near one at "
           "(8, 65, 7), standing on (8, 63, 6), or the far one at (8, 65, 9), "
           "standing on (8, 63, 10) -- and four sticky pistons, two buried "
           "under the floor at (8, 62, 8)..(9, 62, 8) and two over the "
           "ceiling at (8, 67, 8)..(9, 67, 8), push its leaves into the "
           "doorway at (8, 64, 8)..(9, 65, 8), shut flush 6 game ticks after "
           "the press; press either again and the doorway is clear 4 ticks "
           "later, every leaf home in the floor and the ceiling at 6; the "
           "waxed copper bulb at (4, 65, 8) keeps which it is, so the two "
           "buttons are one toggle, and two pressed together are one press; "
           "open, a walk passes from (8, 63, 6) to (8, 63, 10) and back with "
           "no jump; shut, it does not pass, jump or not; it stands open at "
           "rest, since a piston is written retracted and the bulb unlit; "
           "a press while it moves changes nothing, since the stone button "
           "pressed first holds the line for 20 ticks; it walks the doorway's "
           "west column alone, and the passage's walls round it are the "
           "builder's")
    FAULT = ("with the door open nobody walks through from (8, 63, 6) to "
             "(8, 63, 10) and back")
    #: A seamed site: --at 8 -4.
    SEAMED = (8, -4)

    def test_a_passage_that_does_not_hold_saves_nothing(self):
        """Both buttons stand on the passage, so stone on it stops the
        writer's walk to a button before the passage is asked; the passage
        is made to fail here instead, by its own words, so the session's
        refusal of it is what is held."""
        faults = [self.FAULT]
        with mock.patch.object(JebDoor, "passage",
                               lambda *args, **kw: faults):
            directory, _ = self.scene()
            before = regions(directory)
            code, said, err = self.main(directory, "--at",
                                        *map(str, self.AT), "--write")
        self.assertEqual(code, 2)
        self.assertEqual(said.splitlines()[0], self.FIRST)
        self.assertNotIn(self.USE, said)
        self.assertEqual(err, (
            f"error: machine 'jeb-door': the passage it is laid for does not "
            f"hold -- {self.FAULT}. Nothing was saved\n"))
        self.assertEqual(regions(directory), before)
        self.assertFalse(os.path.exists(os.path.join(directory, "worksites")))

    def read_back(self, back, placed):
        """The doorway clear, every leaf at home in the floor and the
        ceiling, the bulb unlit."""
        for cell in JebDoor.DOORWAY:
            self.assertEqual(back.get_block(*placed.world_cell(cell)).name,
                             "minecraft:air")
        for cell in JebDoor.HOMES.values():
            self.assertEqual(back.get_block(*placed.world_cell(cell)).name,
                             SMOOTH)
        self.assertEqual(back.get_block(*placed.world_cell(JebDoor.BULB))
                         .properties["lit"], "false")

    def test_its_use_line_names_the_buttons_and_the_ticks(self):
        """In another frame the line names both buttons, their stands, the
        bulb and the doorway by their world cells, and the arithmetic's
        ticks: shut 6 after a press."""
        directory, _ = self.scene()
        placed = self.RULE.turned(Frame((20, FLOOR, 30), "west",
                                        mirrored=True))
        cell = placed.world_cell
        line = jeb_door.use(placed, directory, self.RULE)
        measures = JebDoor.arithmetic()["measures"]
        self.assertEqual(measures["shut"], 6)
        self.assertTrue(line.startswith(
            f"the door stands open: press either button -- the near one at "
            f"{cell(JebDoor.BUTTONS['near'])}, standing on "
            f"{cell(JebDoor.NEAR)}, or the far one at "
            f"{cell(JebDoor.BUTTONS['far'])}, standing on "
            f"{cell(JebDoor.FAR)} -- "), line)
        self.assertIn(f"the waxed copper bulb at {cell(JebDoor.BULB)} ",
                      line)
        doorway = [cell(local) for local in JebDoor.DOORWAY]
        self.assertIn(
            f"the doorway at {tuple(map(min, zip(*doorway)))}.."
            f"{tuple(map(max, zip(*doorway)))}, ", line)
        self.assertIn(f"shut flush {measures['shut']} game ticks after the "
                      f"press", line)
        self.assertIn(f"clear {measures['opened']} ticks later", line)

    def test_a_seamed_site_names_the_shifts(self):
        """At a seamed site the first line names the residue and the shifts
        onto an interior site, and a door no verdict covers there is
        refused, naming the same shifts, with nothing written; moved by the
        first shift, it stands on an interior site and a dry run exits 0.
        The table is the passes made here alone, which cover no seam."""
        placed = self.placed(frame=Frame((self.SEAMED[0], FLOOR,
                                          self.SEAMED[1]), "south"))
        self.assertIsNone(_site(placed))
        low, high = placed.box(volume=False)
        size = tuple(top - bottom + 1 for bottom, top in zip(low, high))
        shifts = nearest_interior(placed.corner(), size)
        directory, _ = self.scene()
        before = regions(directory)
        with mock.patch.object(proven, "VERDICTS", passes()):
            code, said, err = self.main(directory, "--at",
                                        *map(str, self.SEAMED), "--write")
            self.assertEqual(code, 2)
            first, = said.splitlines()
            self.assertTrue(first.startswith(
                f"jeb door at {placed.box()}, facing south, on "
                f"minecraft:stone: hash seamed, residue "), first)
            self.assertTrue(first.endswith(
                f"; moved by any of {list(shifts)} it stands on an interior "
                f"site, which a verdict can cover"), first)
            self.assertTrue(err.startswith(
                "error: machine 'jeb-door' has not been run in the game as "
                "it would stand here -- static, 26.4.1: this site is seamed"),
                err)
            self.assertEqual(regions(directory), before)
            # The first shift that keeps the door's box in the scene's
            # chunks at x and z 0..31, well clear of their edge, since the
            # writer reads what stands beside it.
            shift = next(
                each for each in shifts if each[1] == 0
                and all(0 <= low[i] + each[i] and high[i] + each[i] <= 31
                        for i in (0, 2)))
            moved = (self.SEAMED[0] + shift[0], self.SEAMED[1] + shift[2])
            self.assertIsNotNone(_site(self.placed(frame=Frame(
                (moved[0], FLOOR, moved[1]), "south"))))
            code, said, err = self.main(directory, "--at", *map(str, moved),
                                        "--y", str(FLOOR))
        self.assertEqual((code, err), (0, ""))
        self.assertIn(f"proof: {RUN}: ", said)


class VaultDoorExampleTests(_Group5Case, _PassageCase, MachineSceneCase):
    """``examples/vault_door.py``: the outer doorway's low west cell in the
    column (8, 8), from (2, 63, 7) to (11, 67, 13)."""

    example = vault_door
    LABEL = "vault door"
    RULE = VaultDoor(casing=STONE, leaf=SMOOTH)
    DOORSTEP = (-6, -1, -4)
    GIVEN = {"casing": BRICKS, "leaf": STONE}
    GIVEN_ARGV = ("--casing", BRICKS, "--leaf", STONE)
    GIVEN_RULE = VaultDoor(casing=BRICKS, leaf=STONE)
    FIRST = ("vault door at ((2, 63, 7), (11, 67, 13)), facing south, on "
             "minecraft:stone: hash class 10")
    USE = ("the door stands open: pull the lever at (2, 66, 7), standing on "
           "(2, 63, 5), and it shuts in two stages -- the inner layer at "
           "(8, 64, 10)..(9, 65, 10) 4 game ticks after the pull, then the "
           "outer layer at (8, 64, 8)..(9, 65, 8) at 10; push it back and it "
           "opens the other way round -- the outer layer 10 ticks after the "
           "push, then the inner one last, at 18; open, a walk passes from "
           "(8, 63, 6) through the vestibule to (8, 63, 12) and back with no "
           "jump; shut, it does not pass, jump or not; it stands open at rest "
           "and the lever shuts it, since a piston is written retracted; its "
           "one lever is on the near side, and nobody behind the door can "
           "work it; it walks the doorway's west column alone, and the wall "
           "round it is the builder's")
    FAULT = ("with the door open nobody walks through from (8, 63, 6) to "
             "(8, 63, 12) and back")

    def read_back(self, back, placed):
        """Both doorways clear, every leaf at home."""
        for cells in VaultDoor.DOORWAYS.values():
            for cell in cells:
                self.assertEqual(
                    back.get_block(*placed.world_cell(cell)).name,
                    "minecraft:air")
        for cell in VaultDoor.HOMES.values():
            self.assertEqual(back.get_block(*placed.world_cell(cell)).name,
                             SMOOTH)

    def test_its_use_line_names_the_stages_and_their_ticks(self):
        """In another frame the line names the lever, its stand and both
        layers' doorways by their world cells, and each stage at the tick
        the rule's arithmetic gives it: 4 and 10 shutting, 10 and 18
        opening."""
        directory, _ = self.scene()
        placed = self.RULE.turned(Frame((20, FLOOR, 30), "east",
                                        mirrored=True))
        cell = placed.world_cell
        line = vault_door.use(placed, directory, self.RULE)
        stages = VaultDoor.arithmetic()["stages"]
        self.assertEqual((stages["inner_shut"], stages["outer_shut"],
                          stages["outer_open"], stages["inner_open"]),
                         (4, 10, 10, 18))
        self.assertTrue(line.startswith(
            f"the door stands open: pull the lever at "
            f"{cell(VaultDoor.LEVER)}, standing on {cell(VaultDoor.STAND)}, "
            f"and it shuts in two stages -- the inner layer at "), line)
        for layer in ("outer", "inner"):
            for local in VaultDoor.DOORWAYS[layer][::3]:
                self.assertIn(str(cell(local)), line)
        self.assertIn(f" {stages['inner_shut']} game ticks after the pull, "
                      f"then the outer layer at ", line)
        self.assertIn(f" at {stages['outer_shut']}; push it back", line)
        self.assertIn(f"the outer layer {stages['outer_open']} ticks after "
                      f"the push, then the inner one last, at "
                      f"{stages['inner_open']};", line)


class PaintingDoorExampleTests(_Group5Case, _PassageCase, MachineSceneCase):
    """``examples/painting_door.py``: the doorway in the column (8, 8),
    from (6, 63, 6) to (10, 66, 10)."""

    example = painting_door
    LABEL = "painting door"
    RULE = PaintingDoor(casing=STONE)
    DOORSTEP = None
    #: Given: another casing and pair, which run hands lay at static.
    GIVEN = {"casing": BRICKS, "low": "bomb", "high": "plant"}
    GIVEN_ARGV = ("--casing", BRICKS, "--low", "bomb", "--high", "plant")
    GIVEN_RULE = PaintingDoor(casing=BRICKS, low="bomb", high="plant")
    EXTRA = {"proof": "static"}
    FIRST = ("painting door at ((6, 63, 6), (10, 66, 10)), facing south, on "
             "minecraft:stone: hash class 13; it holds no dust and no "
             "piston, so a verdict of it covers every site")
    USE = ("walk through the paintings: from (8, 63, 6), before the near "
           "face, where kebab hangs at (8, 64, 7) under aztec at (8, 65, 7), "
           "through the doorway at (8, 64, 8)..(8, 65, 8) to (8, 63, 10), "
           "before the far face, where the same pair hangs at (8, 64, 9) and "
           "(8, 65, 9), and back with no jump; each painting hangs on the "
           "dead tube coral wall fan in the doorway behind it, which a body "
           "passes through as through the painting; there is no redstone and "
           "nothing moves; the walk reads blocks alone, so that a body passes "
           "through a painting is the community's door and your hand test, "
           "which no run walks; a painting comes down to a hand, an arrow or "
           "an explosion and drops as an item, and nothing puts it back; the "
           "doorway shows from the side, and the wall it stands in is the "
           "builder's")
    FAULT = ("nobody walks through the paintings from (8, 63, 6) to "
             "(8, 63, 10) and back")

    def held_out(self, out):
        """A door other than the sample says so in the first line lay says,
        and every other line as it is."""
        with mock.patch("sys.stdout", new_callable=io.StringIO) as said:
            out("first")
            out("second")
        self.assertEqual(said.getvalue(),
                         f"first; {painting_door.STATIC}\nsecond\n")

    def test_the_sample_is_handed_to_lay_at_its_default_proof(self):
        """The sample's arguments hand ``lay`` no ``proof``: the writer's
        default, ``run`` once the game has run it; and its first line is
        as lay says it."""
        default, _, _ = self.recorded(**self.GIVEN)
        _, rule, _, _, keywords = default
        self.assertNotIn("proof", keywords)
        rule()
        with mock.patch("sys.stdout", new_callable=io.StringIO) as said:
            keywords["out"]("first")
        self.assertEqual(said.getvalue(), "first\n")
        for given in ({"fan": "minecraft:dead_horn_coral_wall_fan"},
                      {"low": "aztec2"}, {"casing": BRICKS}):
            with self.subTest(given=given):
                self.assertFalse(painting_door.sample(
                    PaintingDoor(**{"casing": STONE, **given})))
        self.assertTrue(painting_door.sample(self.RULE))

    def read_back(self, back, placed):
        """The four paintings hang where the rule hangs them, the doorway's
        fans standing."""
        for cell in PaintingDoor.DOORWAY:
            self.assertEqual(back.get_block(*placed.world_cell(cell)).name,
                             "minecraft:dead_tube_coral_wall_fan")
        low, high = placed.box()
        found = back.entities_in(low, high, ids=PAINTING)
        self.assertEqual(len(found), 4)

    def test_another_pair_is_written_at_static_and_says_so(self):
        """``--low bomb --high plant``: a layout the game has not run,
        written at ``proof="static"``, the first line saying so, and read
        back from disk at rest. It fails, never skips, while
        ``lamp_switch.lay`` hands the writer no ``proof=``."""
        self.assertIn("proof", inspect.signature(lamp_switch.lay).parameters,
                      "lamp_switch.lay hands the writer no proof=, so the "
                      "painting door cannot be written at proof='static'")
        directory, _ = self.scene()
        code, said, err = self.main(directory, "--at", *map(str, self.AT),
                                    "--low", "bomb", "--high", "plant",
                                    "--write")
        self.assertEqual((code, err), (0, ""))
        lines = said.splitlines()
        self.assertEqual(lines[0], f"{self.FIRST}; {painting_door.STATIC}")
        self.assertIn("proof: static, 26.4.1", said)
        rule = PaintingDoor(casing=STONE, low="bomb", high="plant")
        placed = self.placed(rule)
        self.assertEqual(placed.verify(MinecraftSave.load(directory),
                                       at_rest=True), [])

    def test_a_variant_that_is_not_one_block_square_is_argparses(self):
        code, said, err = self.main("a world", "--at", "8", "8", "--low",
                                    "skull_and_roses")
        self.assertEqual((code, said), (2, ""))
        self.assertIn("argument --low: invalid choice: 'skull_and_roses'",
                      err)

    def test_a_fan_that_is_none_is_the_rules_words(self):
        directory, _ = self.scene()
        code, said, err = self.main(directory, "--at", "8", "8", "--fan",
                                    "minecraft:tube_coral_wall_fan")
        self.assertEqual((code, said), (2, ""))
        self.assertTrue(err.startswith(
            "error: PaintingDoor refuses fan=minecraft:tube_coral_wall_fan"),
            err)


class BookKeyExampleTests(_Group5Case, _PassageCase, MachineSceneCase):
    """``examples/book_key.py``: the opening in the column (8, 8), from
    (1, 63, 7) to (9, 66, 17)."""

    example = book_key
    LABEL = "book key"
    RULE = BookKey(casing=STONE, face=SHELF, leaf=SHELF)
    DOORSTEP = (-5, -1, -3)
    GIVEN = {"casing": BRICKS, "face": BRICKS, "leaf": SMOOTH}
    GIVEN_ARGV = ("--casing", BRICKS, "--face", BRICKS, "--leaf", SMOOTH)
    GIVEN_RULE = BookKey(casing=BRICKS, face=BRICKS, leaf=SMOOTH)
    FIRST = ("book key at ((1, 63, 7), (9, 66, 17)), facing south, on "
             "minecraft:stone: hash class 9")
    USE = ("the door stands open: its dial lectern at (3, 64, 7) is open at "
           "its key, page 8 of 15 as the book's screen shows it; turn the "
           "page, standing on (3, 63, 6), and two sticky pistons push its "
           "leaves from (7, 64, 9)..(7, 65, 9) into (8, 64, 9)..(8, 65, 9), "
           "across the back of the opening at (8, 64, 8)..(8, 65, 8), "
           "shutting it, 8 game ticks after a page turned up past the key and "
           "16 after one turned down, by the arithmetic, which no run shows, "
           "since no step of the game's test server turns a page; turn it "
           "back to page 8 and it opens as long after; open, a walk passes "
           "from (8, 63, 6) to (8, 63, 11) and back with no jump; shut, it "
           "does not pass, jump or not; the key is a second lectern at "
           "(3, 64, 17), behind the face, holding the same book open at page "
           "8 of 15: any book that reads the same as the key opens the door, "
           "and taking the dial's book out shuts it; another key waits on a "
           "run of its own, since the key is in the layout and the game has "
           "run this one alone; shut, it is a niche one block deep in the "
           "face, not flush")
    FAULT = ("with the door open nobody walks through from (8, 63, 6) to "
             "(8, 63, 11) and back")

    def read_back(self, back, placed):
        """Both lecterns hold their book, the opening clear."""
        for cell in (BookKey.DIAL, BookKey.KEY):
            state = back.get_block(*placed.world_cell(cell))
            self.assertEqual(state.properties["has_book"], "true")
        for cell in BookKey.OPENING:
            self.assertEqual(back.get_block(*placed.world_cell(cell)).name,
                             "minecraft:air")

    def test_there_is_no_key_to_name(self):
        """No ``--key``: the one door the game ran is its key, and argparse
        refuses one."""
        code, said, err = self.main("a world", "--at", "8", "8", "--key",
                                    "3")
        self.assertEqual((code, said), (2, ""))
        self.assertIn("unrecognized arguments: --key 3", err)


class BookKeyLampExampleTests(BookKeyExampleTests):
    """``examples/book_key.py --lamp``: the lock alone in the same frame,
    from (1, 63, 7) to (5, 66, 17), lit at its key page."""

    RULE = BookKey("lamp", casing=STONE, face=SHELF)
    GIVEN = {"casing": BRICKS, "face": BRICKS, "lamp": True}
    GIVEN_ARGV = ("--casing", BRICKS, "--face", BRICKS, "--lamp")
    GIVEN_RULE = BookKey("lamp", casing=BRICKS, face=BRICKS)
    ARGV = ("--lamp",)
    RUN_GIVEN = {"lamp": True}
    PASSAGE = False
    FIRST = ("book key at ((1, 63, 7), (5, 66, 17)), facing south, on "
             "minecraft:stone: hash class 9; it holds no dust and no piston, "
             "so a verdict of it covers every site")
    USE = ("the lamp at (3, 66, 12) is lit: the dial lectern at (3, 64, 7) "
           "and the key lectern at (3, 64, 17) are both open at page 8 of 15, "
           "as the book's screen shows it; turn the dial's page, standing on "
           "(3, 63, 6), and the lamp goes dark; turn it back to page 8 and it "
           "lights again; by the arithmetic the block under the torch is "
           "powered 4 game ticks after a page turned up past the key and 12 "
           "after one turned down, and the torch and the lamp go out after "
           "it, which no run shows, since no step of the game's test server "
           "turns a page; it is the lock and a lamp, with power out at the "
           "lamp's cell, not a door; another key waits on a run of its own, "
           "since the key is in the layout and the game has run this one "
           "alone")

    def test_its_session_is_the_lamp_switchs(self):
        """As the door's, the CLI's defaults with ``--lamp`` making the
        lamp: a ``--lamp`` the default call does not give."""
        example = self.example
        calls = []

        def recorded(world, rule, x, z, **keywords):
            calls.append(rule)
            return {"problems": []}

        with mock.patch.object(example, "lay", recorded):
            self.assertEqual(self.main("a world", "--at", "3", "4", "--lamp"),
                             (0, "", ""))
            self.assertEqual(self.main("a world", "--at", "3", "4"),
                             (0, "", ""))
        lamp, door = calls
        self.assertEqual(lamp(), self.RULE)
        self.assertEqual(door(), BookKeyExampleTests.RULE)
        placed = self.placed()
        self.assertEqual(book_key.use(placed, "no world read", self.RULE),
                         self.USE)

    def read_back(self, back, placed):
        """Both lecterns hold their book, the lamp lit."""
        for cell in (BookKey.DIAL, BookKey.KEY):
            state = back.get_block(*placed.world_cell(cell))
            self.assertEqual(state.properties["has_book"], "true")
        self.assertEqual(back.get_block(*placed.world_cell(BookKey.LAMP))
                         .properties["lit"], "true")

    def test_a_passage_that_does_not_hold_saves_nothing(self):
        """A lamp has no passage, and is walked to its dial alone."""

    test_there_is_no_key_to_name = None


if __name__ == "__main__":
    unittest.main()
