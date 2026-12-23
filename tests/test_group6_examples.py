"""Tests for the four examples that lay the later track's group 6, memory
and arithmetic: ``examples/t_flip_flop.py``, ``memory_array.py``,
``ram.py`` and ``calculator.py``.

Each is one call of ``examples/lamp_switch.py``'s ``lay``, so the worksite,
the protected ring, the name guards, the take-out and the exit status are
that example's and held there; what is held here is what each adds -- the
rule it makes and the arguments it hands on, its first line and its line
after the result -- and that each session, over ``tests/machine_scene.py``'s
5136 stone scene, reads the shipped verdict table as the writer does,
nothing patched. Every site a session here writes at is an interior one
(``scenario.site_class`` not None), found with ``site_class``; the seamed
sites are laid at on purpose.

For each example (one class each, over :class:`_Group6Case`):

* its session is the lamp switch's: ``run`` is one call of ``lay`` with a
  function making the rule of its arguments, its label, its doorstep,
  every other argument handed on, and a ``then`` line made by its ``use``;
  its default ``--name`` is its label hyphenated;
* a dry run says its first line, its proof -- ``run, 26.4.1``, but a toggle
  row of four, ``tiled, 26.4.1`` -- and its ``use`` line, and leaves the
  world's files byte for byte;
* ``--write`` saves and accepts, and read back from disk in a fresh load
  the machine stands as its rule says at rest: ``verify`` finds nothing,
  and every cell is the rule's;
* a second session over itself, under another name with ``--y`` the floor
  the first stood on, saves and accepts and writes no block, every cell
  already standing;
* at a seamed site: the RAM and the calculator, which hold dust, are the
  writer's refusal, exit 2, the first line and the refusal naming the
  shifts onto an interior site, nothing written; the flip-flop and the
  memory array hold no dust and no piston, so their verdicts cover every
  site and a seamed one is laid as any other, the first line saying so;
* its ``use`` line names the world cells of what it speaks of, and says
  what the design asks of each: the latch row's not to press set and
  reset together and how to clear one that was, the RAM's to hold address
  and data still for two seconds after the press, and the
  calculator's that a lamp may blink.

The memory array is laid as a toggle row of three, its default; a latch
row of three, at ``run``; a toggle row of four, at ``tiled``; and a toggle
row of one, which is the flip-flop's layout and is written on the
flip-flop's own verdict. The calculator is 42 blocks across, and the
writer reads the chunks round each lever, so it is laid in the scene with
a column of air chunks west of it, as ``tests/test_calculator.py`` lays
it.

None of the four takes a ``--proof``: a machine below what the game has
run is the writer's refusal, never an example's option.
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

import calculator  # noqa: E402
import lamp_switch  # noqa: E402
import memory_array  # noqa: E402
import ram  # noqa: E402
import t_flip_flop  # noqa: E402

from heaton_voxel.craft.build.machines import proven  # noqa: E402
from heaton_voxel.craft.build.machines.adders import Calculator  # noqa: E402
from heaton_voxel.craft.build.machines.flipflops import (  # noqa: E402
    TFlipFlop)
from heaton_voxel.craft.build.machines.memory import (  # noqa: E402
    MemoryArray)
from heaton_voxel.craft.build.machines.ram import Ram  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    nearest_interior, site_class)
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase, regions  # noqa: E402

STONE = "minecraft:stone"
BRICKS = "minecraft:stone_bricks"

#: What the shipped table says of a session at a count or layout the game
#: ran, and at a count of a tiling it did not, first in its proof.
RUN = "run, 26.4.1"
TILED = "tiled, 26.4.1"

#: What a dry run says last.
DRY = "dry run: nothing was saved"

#: What the first line says of a site of a rule that holds no dust and no
#: piston.
COVERS = ("; it holds no dust and no piston, so a verdict of it covers "
          "every site")


def _size(placed) -> tuple:
    low, high = placed.box(volume=False)
    return tuple(top - bottom + 1 for bottom, top in zip(low, high))


def _site(placed):
    """``scenario.site_class`` of a placed circuit's site."""
    return site_class(placed.corner(), _size(placed))


class _Group6Case:
    """What the four examples' tests share: running the example's ``run``
    and ``main`` over a world, and the tests each example is held to, by
    the class attributes a subclass names. A mixin, no test case itself,
    so that the tests run only in the classes that name an example, each
    beside :class:`~tests.machine_scene.MachineSceneCase`."""

    #: The example module under test.
    example = None
    #: Its label, and so -- hyphenated -- its default name.
    LABEL = ""
    #: The rule its defaults make.
    RULE = None
    #: Its doorstep.
    DOORSTEP = None
    #: The column ``--at`` names, an interior site of :data:`RULE`.
    AT = (8, 8)
    #: What its session says first at :data:`AT`.
    FIRST = ""
    #: A seamed site of :data:`RULE`.
    SEAMED = (8, -1)
    #: ``run``'s rule arguments given, the CLI's, and the rule they make.
    GIVEN = {}
    GIVEN_ARGV = ()
    GIVEN_RULE = None

    def world(self) -> str:
        """The scene a session here lays the rule in: the stone scene."""
        directory, _ = self.scene()
        return directory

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
        self.assertEqual(after.entities, before.entities)
        self.assertFalse(os.path.exists(os.path.join(directory, "worksites")),
                         "no snapshot left behind")

    def assertStandsAtRest(self, directory, placed):
        """Read back from disk in a fresh load, the machine stands as its
        rule says at rest: ``verify`` finds nothing, and every cell is the
        rule's."""
        back = MinecraftSave.load(directory)
        self.assertEqual(placed.verify(back, at_rest=True), [])
        self.assertEqual(placed.verify(back), [])
        self.assertEqual({cell: back.get_block(*cell).canonical()
                          for cell in placed.world_cells()},
                         placed.world_cells())

    # -- its session -------------------------------------------------------

    def test_its_session_is_the_lamp_switchs(self):
        """``run`` is one call of ``lay``: a function making the rule of
        its arguments, its label, its doorstep, every other argument handed
        on, and ``then`` making ``use``'s line of the placed circuit; the
        CLI's defaults make :data:`RULE`, and its default ``--name`` is its
        label hyphenated."""
        calls = []

        def recorded(world, rule, x, z, **keywords):
            calls.append((world, rule, x, z, keywords))
            return {"problems": []}

        with mock.patch.object(self.example, "lay", recorded):
            found = self.example.run(
                "a world", 3, 4, y=70, facing="north", mirrored=True,
                write=True, name="n2", dimension="minecraft:the_nether",
                out=print, **self.GIVEN)
            self.example.run("a world", 1, 2, out=print)
            bare = calls.pop()
            default = self.main("a world", "--at", "3", "4")
            given = self.main("a world", "--at", "5", "6", "--y", "70",
                              "--facing", "west", *self.GIVEN_ARGV,
                              "--write", "--name", "n")
        self.assertIs(self.example.lay, lamp_switch.lay)
        self.assertIs(self.example.exit_status, lamp_switch.exit_status)
        self.assertEqual(found, {"problems": []})
        self.assertEqual((default, given), ((0, "", ""), (0, "", "")))
        self.assertEqual(bare[1](), self.RULE)
        self.assertEqual((bare[4]["name"], bare[4]["write"]),
                         (self.LABEL.replace(" ", "-"), False))
        (world, rule, x, z, keywords), (_, cli_rule, _, _, defaults), \
            (_, given_rule, gx, gz, cli) = calls
        self.assertEqual((world, x, z), ("a world", 3, 4))
        made = rule()
        self.assertEqual(made, self.GIVEN_RULE)
        then = keywords.pop("then")
        self.assertEqual(keywords, {
            "label": self.LABEL, "doorstep": self.GIVEN_DOORSTEP, "y": 70,
            "facing": "north", "mirrored": True, "write": True, "name": "n2",
            "dimension": "minecraft:the_nether", "out": print})
        self.assertEqual(cli_rule(), self.RULE)
        self.assertEqual((defaults["name"], defaults["doorstep"],
                          defaults["write"], defaults["y"]),
                         (self.LABEL.replace(" ", "-"), self.DOORSTEP, False,
                          None))
        self.assertNotIn("proof", defaults)
        self.assertNotIn("allow_destruction", defaults)
        self.assertEqual((gx, gz), (5, 6))
        self.assertEqual(given_rule(), self.GIVEN_RULE)
        self.assertEqual((cli["y"], cli["facing"], cli["name"], cli["write"]),
                         (70, "west", "n", True))
        placed = made.turned(Frame((3, 70, 4), "north", mirrored=True))
        self.assertEqual(then(placed), self.example.use(placed, made))

    def test_it_offers_no_static_proof(self):
        code, said, err = self.main("a world", "--at", "8", "8", "--proof",
                                    "static")
        self.assertEqual((code, said), (2, ""))
        self.assertIn("unrecognized arguments: --proof static", err)

    # -- in the scene ------------------------------------------------------

    def test_its_site_here_is_interior(self):
        """The column every write here lays at puts the machine on an
        interior site -- a class, not None -- and the first line names that
        class."""
        index = _site(self.placed())
        self.assertIsNotNone(index)
        self.assertTrue(self.FIRST.endswith(f": hash class {index}")
                        or f": hash class {index};" in self.FIRST,
                        self.FIRST)

    def test_a_dry_run_says_its_proof_and_leaves_the_world_as_it_was(self):
        directory = self.world()
        before = regions(directory)
        code, said, err = self.main(directory, "--at", *map(str, self.AT))
        self.assertEqual((code, err), (0, ""))
        lines = said.splitlines()
        self.assertEqual(lines[0], self.FIRST)
        self.assertIn(f"proof: {RUN}: ", said)
        self.assertIn(self.example.use(self.placed(), self.RULE), lines)
        self.assertEqual(lines[-1], DRY)
        self.assertLeftAsFound(directory, before)

    def test_a_write_reads_back_and_a_second_over_itself_writes_none(self):
        """``--write``: exit 0, its first line, the proof ``run, 26.4.1`` and
        its ``use`` line said, saved and accepted, the manifest accepted,
        and read back the machine stands at rest as its rule says. Then a
        session over itself, under another name with ``--y`` the floor the
        first stood on: saved and accepted, no block written, every cell
        already standing."""
        directory = self.world()
        name = self.LABEL.replace(" ", "-")
        code, said, err = self.main(directory, "--at", *map(str, self.AT),
                                    "--write")
        self.assertEqual((code, err), (0, ""))
        lines = said.splitlines()
        self.assertEqual(lines[0], self.FIRST)
        self.assertIn(f"proof: {RUN}: ", said)
        placed = self.placed()
        self.assertIn(self.example.use(placed, self.RULE), lines)
        self.assertEqual(lines[-1], (
            f"saved and accepted; Worksite.rollback(world, {name!r}) "
            f"undoes it"))
        with open(os.path.join(directory, "worksites", name,
                               "manifest.json"), encoding="utf-8") as handle:
            self.assertIsNotNone(json.load(handle).get("accepted"))
        self.assertStandsAtRest(directory, placed)
        again = f"{name}-again"
        printed = []
        found = self.example.run(directory, *self.AT, y=FLOOR, write=True,
                                 name=again, out=printed.append)
        self.assertEqual(found["problems"], [])
        self.assertTrue(found["saved"])
        result = found["result"]
        self.assertEqual((result.written, result.already, result.removed),
                         (0, len(placed.world_cells()), {}))
        self.assertEqual(len(found["diff"]), 0)
        self.assertEqual(str(result.proof).split(":")[0], RUN)
        self.assertEqual(printed[0], self.FIRST)
        self.assertEqual(printed[-1], (
            f"saved and accepted; Worksite.rollback(world, {again!r}) "
            f"undoes it"))
        self.assertStandsAtRest(directory, placed)


class _SeamRefusedCase:
    """A rule holding dust: at a seamed site no verdict covers, the first
    line names the residue and the shifts onto an interior site, and the
    writer's refusal, passed on whole, names the same shifts; nothing
    written, no snapshot left."""

    def test_a_seamed_site_is_refused_naming_the_shifts(self):
        placed = self.placed(frame=Frame((self.SEAMED[0], FLOOR,
                                          self.SEAMED[1]), "south"))
        self.assertIsNone(_site(placed))
        shifts = nearest_interior(placed.corner(), _size(placed))
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.main(directory, "--at",
                                    *map(str, self.SEAMED), "--write")
        self.assertEqual(code, 2)
        first, = said.splitlines()
        self.assertTrue(first.startswith(
            f"{self.LABEL} at {placed.box()}, facing south, on {STONE}: "
            f"hash seamed, residue 0x"), first)
        self.assertTrue(first.endswith(
            f"; moved by any of {list(shifts)} it stands on an interior "
            f"site, which a verdict can cover"), first)
        named = " or ".join([", ".join(map(str, shifts[:-1])),
                             str(shifts[-1])])
        name = self.LABEL.replace(" ", "-")
        self.assertTrue(err.startswith(
            f"error: machine {name!r} has not been run in the game as it "
            f"would stand here -- static, 26.4.1: this site is seamed, "
            f"residue 0x"), err)
        self.assertIn(f"; moved by {named} it stands on an interior site. ",
                      err)
        self.assertTrue(err.endswith(". Nothing was written\n"), err)
        self.assertLeftAsFound(directory, before)


class _SeamCoveredCase:
    """A rule holding no dust and no piston: its verdict covers every site,
    so a seamed one is laid as any other, its first line naming the
    residue and saying the verdict covers it, its proof ``run, 26.4.1``:
    nothing is refused, the done-when's "refuses a seamed site" being the
    two rules that hold dust."""

    def test_a_seamed_site_is_covered(self):
        placed = self.placed(frame=Frame((self.SEAMED[0], FLOOR,
                                          self.SEAMED[1]), "south"))
        self.assertIsNone(_site(placed))
        # A seam of these small boxes lies at z -1..0, sixteen blocks from
        # the scene's north edge, and the writer reads the chunks round a
        # button: a row of finished air chunks north of the scene puts
        # every one of them there to read.
        directory, save = self.scene()
        save.create_chunks((-16, 0, -32), (47, 0, -17))
        save.save()
        before = regions(directory)
        code, said, err = self.main(directory, "--at",
                                    *map(str, self.SEAMED))
        self.assertEqual((code, err), (0, ""))
        lines = said.splitlines()
        self.assertTrue(lines[0].startswith(
            f"{self.LABEL} at {placed.box()}, facing south, on {STONE}: "
            f"hash seamed, residue 0x"), lines[0])
        self.assertTrue(lines[0].endswith(COVERS), lines[0])
        self.assertIn(f"proof: {RUN}: ", said)
        self.assertEqual(lines[-1], DRY)
        self.assertLeftAsFound(directory, before)


class TFlipFlopExampleTests(_Group6Case, _SeamCoveredCase, MachineSceneCase):
    """``examples/t_flip_flop.py``: the button's block in the column
    (8, 8), from (8, 63, 7) to (11, 64, 8)."""

    example = t_flip_flop
    LABEL = "t flip-flop"
    RULE = TFlipFlop(STONE)
    DOORSTEP = (0, -1, -3)
    GIVEN_DOORSTEP = DOORSTEP
    FIRST = ("t flip-flop at ((8, 63, 7), (11, 64, 8)), facing south, on "
             "minecraft:stone: hash class 0" + COVERS)
    GIVEN = {"casing": BRICKS, "lamp": False}
    GIVEN_ARGV = ("--casing", BRICKS, "--no-lamp")
    GIVEN_RULE = TFlipFlop(BRICKS, lamp=False)

    def test_without_its_lamp_it_is_run_too(self):
        """``--no-lamp``: the bulb alone, a sample the game ran, at
        ``run``; the ``use`` line names the bulb as the read-out."""
        directory = self.world()
        before = regions(directory)
        code, said, err = self.main(directory, "--at", *map(str, self.AT),
                                    "--no-lamp")
        self.assertEqual((code, err), (0, ""))
        self.assertIn(f"proof: {RUN}: ", said)
        rule = TFlipFlop(STONE, lamp=False)
        line = t_flip_flop.use(self.placed(rule), rule)
        self.assertIn(line, said.splitlines())
        self.assertIn("shining at 15, and stays lit", line)
        self.assertNotIn("lamp at", line)
        self.assertLeftAsFound(directory, before)

    def test_its_use_line(self):
        placed = self.placed(frame=Frame((20, FLOOR, 30), "west",
                                         mirrored=True))
        cell = placed.world_cell
        self.assertEqual(t_flip_flop.use(placed, self.RULE), (
            f"press the stone button at {cell((0, 0, -1))}, standing on "
            f"{cell((0, -1, -2))}, and the waxed copper bulb at "
            f"{cell((1, 0, 0))} lights in the tick of the press and the lamp "
            f"at {cell((3, 0, 0))} 2 game ticks after it; press it again and "
            f"the bulb goes out at once and the lamp 6 ticks after the "
            f"press; a second press within the button's 20 game ticks of the "
            f"last does nothing, and anything else that powers the button's "
            f"block at {cell((0, 0, 0))} flips it too; it is laid with the "
            f"bulb dark, and which way it stands is play, kept in the world "
            f"like a lever's position"))
        ports = placed.world_ports()
        self.assertEqual((ports["toggle"].cell, ports["toggle"].stand),
                         (cell((0, 0, -1)), cell((0, -1, -2))))


class MemoryArrayExampleTests(_Group6Case, _SeamCoveredCase,
                              MachineSceneCase):
    """``examples/memory_array.py``, a toggle row of three by default: cell
    0's button block in the column (8, 8), from (8, 63, 7) to (21, 64,
    8)."""

    example = memory_array
    LABEL = "memory array"
    RULE = MemoryArray(3, STONE)
    DOORSTEP = (0, -1, -3)
    GIVEN_DOORSTEP = (-1, -1, 3)
    FIRST = ("memory array at ((8, 63, 7), (21, 64, 8)), facing south, on "
             "minecraft:stone: hash class 0" + COVERS)
    GIVEN = {"casing": BRICKS, "cell": "latch", "count": 5}
    GIVEN_ARGV = ("--casing", BRICKS, "--cell", "latch", "--count", "5")
    GIVEN_RULE = MemoryArray(5, BRICKS, cell="latch")

    def lay_row(self, rule, argv, *, write=False) -> tuple:
        """A session laying ``rule``, a variant of the default, through the
        CLI with ``argv``: exit 0 and the proof said, returned with what it
        said and the scene's directory."""
        directory = self.world()
        code, said, err = self.main(directory, "--at", *map(str, self.AT),
                                    *argv, *(("--write",) if write else ()))
        self.assertEqual((code, err), (0, ""))
        self.assertIn(memory_array.use(self.placed(rule), rule),
                      said.splitlines())
        return directory, said

    def test_a_latch_row_of_three_is_run_and_reads_back(self):
        rule = MemoryArray(3, STONE, cell="latch")
        index = _site(self.placed(rule))
        self.assertIsNotNone(index)
        directory, said = self.lay_row(rule, ("--cell", "latch"),
                                       write=True)
        self.assertEqual(said.splitlines()[0], (
            f"memory array at ((5, 63, 6), (24, 64, 9)), facing south, on "
            f"minecraft:stone: hash class {index}" + COVERS))
        self.assertIn(f"proof: {RUN}: ", said)
        self.assertStandsAtRest(directory, self.placed(rule))

    def test_a_toggle_row_of_four_is_tiled(self):
        rule = MemoryArray(4, STONE)
        self.assertIsNotNone(_site(self.placed(rule)))
        directory, said = self.lay_row(rule, ("--count", "4"), write=True)
        self.assertIn(f"proof: {TILED}: ", said)
        self.assertIn("this count, 4, did not run", said)
        self.assertStandsAtRest(directory, self.placed(rule))

    def test_a_toggle_row_of_one_is_written_on_the_flip_flops_verdict(self):
        """A toggle row of one is the flip-flop's layout, which the family
        ``memories`` does not run: it is written at ``run`` on the
        flip-flop's own verdict, the family ``flipflops``'."""
        rule = MemoryArray(1, STONE)
        digest = rule.circuit().layout_digest()
        self.assertEqual(digest, TFlipFlop(STONE).circuit().layout_digest())
        self.assertEqual({each.family for each in proven.VERDICTS[digest]},
                         {"flipflops"})
        directory = self.world()
        found = memory_array.run(directory, *self.AT, count=1, write=True,
                                 out=lambda line: None)
        self.assertEqual(found["problems"], [])
        proof = found["result"].proof
        self.assertEqual((proof.level, proof.game, proof.digest,
                          proof.scenarios), ("run", "26.4.1", digest,
                                             ("toggle",)))
        self.assertStandsAtRest(directory, self.placed(rule))

    def test_a_count_under_one_is_the_rules_refusal(self):
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.main(directory, "--at", "8", "8", "--count",
                                    "0", "--write")
        self.assertEqual((code, said), (2, ""))
        self.assertEqual(err, "error: MemoryArray lays 1 cell or more, not "
                              "0\n")
        self.assertLeftAsFound(directory, before)

    def test_its_toggle_use_line(self):
        rule = MemoryArray(2, STONE)
        placed = self.placed(rule, Frame((20, FLOOR, 30), "west"))
        ports = placed.world_ports()
        line = memory_array.use(placed, rule)
        self.assertTrue(line.startswith(
            f"the buttons -- cell 0: toggle at {ports['toggle_0'].cell}, "
            f"standing on {ports['toggle_0'].stand}, lamp at "
            f"{placed.world_cell(rule.lamps[0])}; cell 1: toggle at "
            f"{ports['toggle_1'].cell}, standing on "
            f"{ports['toggle_1'].stand}, lamp at "
            f"{placed.world_cell(rule.lamps[1])} -- each toggle its own "
            f"cell's lamp. "), line)
        self.assertTrue(line.endswith(" ".join(rule.describe().splitlines())),
                        line)
        self.assertNotIn("together", line)

    def test_its_latch_use_line_says_not_to_press_both_and_how_to_clear(self):
        rule = MemoryArray(2, STONE, cell="latch")
        placed = self.placed(rule, Frame((20, FLOOR, 30), "north",
                                         mirrored=True))
        ports = placed.world_ports()
        line = memory_array.use(placed, rule)
        for k in range(2):
            self.assertIn(
                f"cell {k}: set at {ports[f'set_{k}'].cell}, standing on "
                f"{ports[f'set_{k}'].stand}, reset at "
                f"{ports[f'reset_{k}'].cell}, standing on "
                f"{ports[f'reset_{k}'].stand}, lamp at "
                f"{placed.world_cell(rule.lamps[k])}", line)
        self.assertIn(" -- set and reset a cell's lamp; do not press a "
                      "cell's set and reset buttons together, which leaves "
                      "its lamp lit on a pulse going round its ring for "
                      "good; one more press of its reset button clears it. ",
                      line)
        self.assertTrue(line.endswith(" ".join(rule.describe().splitlines())),
                        line)


class RamExampleTests(_Group6Case, _SeamRefusedCase, MachineSceneCase):
    """``examples/ram.py``: its local (0, 0, 0) in the column (12, 2), from
    (3, 63, 0) to (34, 67, 27)."""

    example = ram
    LABEL = "ram"
    RULE = Ram(casing=STONE)
    DOORSTEP = Ram.DOORSTEP
    GIVEN_DOORSTEP = Ram.DOORSTEP
    AT = (12, 2)
    FIRST = ("ram at ((3, 63, 0), (34, 67, 27)), facing south, on "
             "minecraft:stone: hash class 4")
    SEAMED = (12, -6)
    GIVEN = {"casing": BRICKS}
    GIVEN_ARGV = ("--casing", BRICKS)
    GIVEN_RULE = Ram(casing=BRICKS)

    def test_its_use_line_says_to_hold_still_for_two_seconds(self):
        placed = self.placed(frame=Frame((20, FLOOR, 30), "east",
                                         mirrored=True))
        ports = placed.world_ports()
        line = ram.use(placed, self.RULE)
        # Two seconds is the wait every run read after; the second and a
        # half to the relock is the arithmetic's, said once, in describe().
        self.assertEqual(Ram.WRITE, 40)
        self.assertEqual(Ram.HOLD + Ram.arithmetic()["relock"], 30)

        def at(names):
            return "; ".join(f"{name} at {ports[name].cell}, standing on "
                             f"{ports[name].stand}" for name in names)

        lamps = "; ".join(f"q{k} at {placed.world_cell(Ram.LAMPS[f'q{k}'])}"
                          for k in (3, 2, 1, 0))
        self.assertTrue(line.startswith(
            f"the address levers -- {at(('a1', 'a0'))} -- name a word, and "
            f"the lamps -- {lamps} -- show it; the data levers -- "
            f"{at(('d3', 'd2', 'd1', 'd0'))} -- set a word, and the write "
            f"button at {ports['write'].cell}, standing on "
            f"{ports['write'].stand}, stores it at the address named; hold "
            f"the address and data levers still from a press of the write "
            f"button until the lamps show what was stored, 40 game ticks -- "
            f"two seconds -- after it, or what is stored is not what was "
            f"set. "), line)
        self.assertTrue(line.endswith(" ".join(
            self.RULE.describe().splitlines())), line)
        self.assertNotIn("a second and a half", line)
        self.assertEqual(line.count("two seconds"), 2, line)
        self.assertEqual(line.count("30 game ticks after the press"), 1,
                         line)


class CalculatorExampleTests(_Group6Case, _SeamRefusedCase, MachineSceneCase):
    """``examples/calculator.py``: its local (0, 0, 0) in the column
    (-5, 8), from (-5, 63, 8) to (36, 65, 22), in the stone scene with a
    column of air chunks west of it."""

    example = calculator
    LABEL = "calculator"
    RULE = Calculator(casing=STONE)
    DOORSTEP = Calculator.DOORSTEP
    GIVEN_DOORSTEP = Calculator.DOORSTEP
    AT = (-5, 8)
    FIRST = ("calculator at ((-5, 63, 8), (36, 65, 22)), facing south, on "
             "minecraft:stone: hash class 4")
    SEAMED = (8, -6)
    GIVEN = {"casing": BRICKS}
    GIVEN_ARGV = ("--casing", BRICKS)
    GIVEN_RULE = Calculator(casing=BRICKS)

    def world(self) -> str:
        """The stone scene with a column of finished air chunks west of it,
        blocks -32..-17, so that every chunk the writer reads round a lever
        is there to read."""
        directory, save = self.scene()
        save.create_chunks((-32, 0, -16), (-17, 0, 47))
        save.save()
        return directory

    def test_another_casing_is_the_writers_refusal(self):
        """In stone bricks the game has not run it: the writer's refusal,
        which names ``proof='static'``, exit 2, nothing written."""
        directory = self.world()
        before = regions(directory)
        code, said, err = self.main(directory, "--at", *map(str, self.AT),
                                    "--casing", BRICKS, "--write")
        self.assertEqual(code, 2)
        self.assertEqual(said.splitlines(), [self.FIRST.replace(STONE,
                                                                BRICKS)])
        self.assertTrue(err.startswith(
            "error: machine 'calculator' has not been run in the game as it "
            "would stand here -- static, 26.4.1: "), err)
        self.assertIn("pass proof='static'", err)
        self.assertLeftAsFound(directory, before)

    def test_its_use_line_names_the_levers_lamps_and_the_blink(self):
        placed = self.placed(frame=Frame((20, FLOOR, 30), "west"))
        ports = placed.world_ports()
        line = calculator.use(placed, self.RULE)

        def levers(row):
            return "; ".join(
                f"{row}{k} at {ports[f'{row}{k}'].cell}, standing on "
                f"{ports[f'{row}{k}'].stand}, is {1 << k}"
                for k in (3, 2, 1, 0))

        lamps = "; ".join(
            f"{name} at {placed.world_cell(Calculator.LAMPS[name])} is "
            f"{value}" for name, value in (("c", 16), ("s3", 8), ("s2", 4),
                                           ("s1", 2), ("s0", 1)))
        self.assertEqual(line, (
            f"the levers -- {levers('a')} -- set the first number, and the "
            f"levers -- {levers('b')} -- the second, each the sum of its "
            f"levers pulled; the lamps -- {lamps} -- show their sum, all off "
            f"showing 0. {self.RULE.describe()}"))
        self.assertIn("a lamp may blink", line)


if __name__ == "__main__":
    unittest.main()
