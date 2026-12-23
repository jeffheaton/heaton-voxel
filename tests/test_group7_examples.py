"""Tests for the three examples that lay the later track's group 7,
elevators, bolts and the big door: ``examples/piston_elevator.py``,
``piston_door_4x4.py`` and ``piston_bolt.py``.

Each is one call of ``examples/lamp_switch.py``'s ``lay``, so the worksite,
the protected ring, the name guards, the take-out and the exit status are
that example's and held there; what is held here is what each adds -- the
rule it makes and the arguments it hands on, its first line and its line
after the result -- and that each session, over ``tests/machine_scene.py``'s
5136 stone scene, reads the shipped verdict table as the writer does,
nothing patched. All three hold dust and pistons, so all three are
positional; every site a session here writes at is an interior one
(``scenario.site_class`` not None), found with ``site_class``, and the
seamed site, (8, -1) for all three, is laid at on purpose.

For each example (one class each, over :class:`_Group7Case`):

* its session is the lamp switch's: ``run`` is one call of ``lay`` with a
  function making the rule of its arguments, its label, its doorstep,
  every other argument handed on, and a line after the result made by its
  ``use`` -- the elevator's ``then_result``, with
  ``allow_destruction=True``, since it flies; the door's and the bolt's
  ``then``; its default ``--name`` is its label hyphenated, and none takes
  a ``--proof``;
* a dry run at its sampled size -- the elevator at rise 3, the bolt at
  length 8 -- says its first line, ``proof: run, 26.4.1`` and its ``use``
  line, and leaves the world's files byte for byte;
* ``--write`` saves and accepts, and read back from disk in a fresh load
  the machine stands as its rule says at rest: ``verify`` finds nothing,
  and every cell is the rule's;
* a second session over itself, under another name with ``--y`` the floor
  the first stood on, saves and accepts and writes nothing new -- no
  block, no block entity, no entity -- every cell already standing;
* at the seamed site the writer's refusal, exit 2, the first line and the
  refusal naming the shifts onto an interior site, nothing written.

And beside those: the elevator at rise 8 is ``tiled, 26.4.1``, written and
read back, and at rise 1 ``run, 26.4.1``, its line saying the deck is
boarded from the side and naming the step off the deck where no shaft
is kept; its ``use`` line names its buttons, deck, landing and open shaft
by their world cells and that the upper landing floats, then says once,
in the rule's own words, that a call from its own floor does nothing,
what the game's runs found of a press while it moves and that a player's
ride is not judged, and ends with each chunk border the result names; a
deck of slime is the rule's
refusal. The door walks its passage before it says its line, and a
passage that does not hold saves nothing; its line names the four sticky
blocks a shut door shows and the obsidian threshold and face, and why.
The bolt at length 16 is ``run`` and at 20 ``tiled``; its line names the
``--y`` to lay it again by.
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

import lamp_switch  # noqa: E402
import piston_bolt  # noqa: E402
import piston_door_4x4  # noqa: E402
import piston_elevator  # noqa: E402

from heaton_voxel.craft.build.machines.bolts import PistonBolt  # noqa: E402
from heaton_voxel.craft.build.machines.door4 import (  # noqa: E402
    PistonDoor4)
from heaton_voxel.craft.build.machines.lifts import (  # noqa: E402
    PistonElevator)
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    nearest_interior, site_class)
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase, regions  # noqa: E402

STONE = "minecraft:stone"
BRICKS = "minecraft:stone_bricks"
SMOOTH = "minecraft:smooth_stone"
POLISHED = "minecraft:polished_andesite"

#: What the shipped table says of a session at a size the game ran, and at
#: a count of a tiling it did not, first in its proof.
RUN = "run, 26.4.1"
TILED = "tiled, 26.4.1"

#: What a dry run says last.
DRY = "dry run: nothing was saved"


def _size(placed) -> tuple:
    low, high = placed.box(volume=False)
    return tuple(top - bottom + 1 for bottom, top in zip(low, high))


def _site(placed):
    """``scenario.site_class`` of a placed circuit's site."""
    return site_class(placed.corner(), _size(placed))


def _lift(rise: int = 3, casing: str = STONE,
          deck: str = SMOOTH) -> PistonElevator:
    return PistonElevator(rise, casing=casing, deck=deck)


class _Group7Case:
    """What the three examples' tests share: running the example's ``run``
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
    #: The column ``--at`` names, an interior site of :data:`RULE`.
    AT = (8, 8)
    #: What its session says first at :data:`AT`.
    FIRST = ""
    #: A seamed site of :data:`RULE`, whose residue no verdict ran at.
    SEAMED = (8, -1)

    @classmethod
    def placed(cls, rule=None, frame=None):
        rule = cls.RULE if rule is None else rule
        return rule.turned(frame or Frame((cls.AT[0], FLOOR, cls.AT[1]),
                                          "south"))

    def use_line(self, placed, rule, directory) -> str:
        """The line the session says after its result, for ``placed`` of
        ``rule`` in the world at ``directory``."""
        raise NotImplementedError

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

    def test_it_offers_no_static_proof(self):
        """No example takes ``--proof``: a machine below what the game has
        run is the writer's refusal, never an example's option."""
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
        self.assertTrue(self.FIRST.endswith(f": hash class {index}"),
                        self.FIRST)

    def test_a_dry_run_says_its_proof_and_leaves_the_world_as_it_was(self):
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.main(directory, "--at", *map(str, self.AT))
        self.assertEqual((code, err), (0, ""))
        lines = said.splitlines()
        self.assertEqual(lines[0], self.FIRST)
        self.assertIn(f"proof: {RUN}: ", said)
        self.assertIn(self.use_line(self.placed(), self.RULE, directory),
                      lines)
        self.assertEqual(lines[-1], DRY)
        self.assertLeftAsFound(directory, before)

    def test_a_write_reads_back_and_a_second_over_itself_writes_none(self):
        """``--write``: exit 0, its first line, the proof ``run, 26.4.1`` and
        its ``use`` line said, saved and accepted, the manifest accepted,
        and read back the machine stands at rest as its rule says. Then a
        session over itself, under another name with ``--y`` the floor the
        first stood on: saved and accepted, nothing written -- no block, no
        block entity, no entity -- every cell already standing."""
        directory, _ = self.scene()
        name = self.LABEL.replace(" ", "-")
        code, said, err = self.main(directory, "--at", *map(str, self.AT),
                                    "--write")
        self.assertEqual((code, err), (0, ""))
        lines = said.splitlines()
        self.assertEqual(lines[0], self.FIRST)
        self.assertIn(f"proof: {RUN}: ", said)
        placed = self.placed()
        self.assertIn(self.use_line(placed, self.RULE, directory), lines)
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
        self.assertEqual((result.written, result.already, result.removed,
                          result.block_entities, result.entities),
                         (0, len(placed.world_cells()), {}, 0, 0))
        self.assertEqual(len(found["diff"]), 0)
        self.assertEqual(str(result.proof).split(":")[0], RUN)
        self.assertEqual(printed[0], self.FIRST)
        self.assertEqual(printed[-1], (
            f"saved and accepted; Worksite.rollback(world, {again!r}) "
            f"undoes it"))
        self.assertStandsAtRest(directory, placed)

    def test_a_seamed_site_is_refused_naming_the_shifts(self):
        """At a seamed site whose residue no verdict ran at, the first line
        names the residue and the shifts onto an interior site, and the
        writer's refusal, passed on whole, names the same shifts; exit 2,
        nothing written, no snapshot left."""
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


class PistonElevatorExampleTests(_Group7Case, MachineSceneCase):
    """``examples/piston_elevator.py``: its lowest slime in the column (8,
    8), from (6, 61, 7) to (11, 63 + rise + 4, 10)."""

    example = piston_elevator
    LABEL = "piston elevator"
    RULE = _lift(3)
    FIRST = ("piston elevator at ((6, 61, 7), (11, 70, 10)), facing south, "
             "on minecraft:stone: hash class 0")

    def use_line(self, placed, rule, directory) -> str:
        # Its shaft stands in one chunk here, so the writer names no border.
        return piston_elevator.use(placed, rule, mock.Mock(unjudged=[]))

    def test_its_session_is_the_lamp_switchs(self):
        """``run`` is one call of ``lay``: a function making the rule of
        its arguments, its label, the rule's own doorstep,
        ``allow_destruction=True``, every other argument handed on, and
        ``then_result`` making ``use``'s line of the placed circuit and the
        result; the CLI's defaults make ``PistonElevator(3, casing=stone,
        deck=smooth_stone)``, and its default ``--name`` is
        ``piston-elevator``."""
        calls = []

        def recorded(world, rule, x, z, **keywords):
            calls.append((world, rule, x, z, keywords))
            return {"problems": []}

        with mock.patch.object(piston_elevator, "lay", recorded):
            found = piston_elevator.run(
                "a world", 3, 4, y=70, facing="north", mirrored=True,
                rise=5, casing=BRICKS, deck=POLISHED, write=True, name="n2",
                dimension="minecraft:the_nether", out=print)
            default = self.main("a world", "--at", "3", "4")
            given = self.main("a world", "--at", "5", "6", "--y", "70",
                              "--facing", "west", "--rise", "1",
                              "--casing", BRICKS, "--deck", POLISHED,
                              "--write", "--name", "n")
        self.assertIs(piston_elevator.lay, lamp_switch.lay)
        self.assertIs(piston_elevator.exit_status, lamp_switch.exit_status)
        self.assertIs(piston_elevator.crossings, lamp_switch.crossings)
        self.assertEqual(found, {"problems": []})
        self.assertEqual((default, given), ((0, "", ""), (0, "", "")))
        (world, rule, x, z, keywords), (_, cli_rule, _, _, defaults), \
            (_, given_rule, gx, gz, cli) = calls
        self.assertEqual((world, x, z), ("a world", 3, 4))
        made = rule()
        self.assertEqual(made, _lift(5, BRICKS, POLISHED))
        then = keywords.pop("then_result")
        self.assertEqual(keywords, {
            "label": self.LABEL, "doorstep": (0, -1, 3), "y": 70,
            "facing": "north", "mirrored": True, "write": True, "name": "n2",
            "dimension": "minecraft:the_nether", "out": print,
            "allow_destruction": True})
        self.assertEqual(cli_rule(), self.RULE)
        self.assertEqual((defaults["name"], defaults["doorstep"],
                          defaults["allow_destruction"], defaults["write"],
                          defaults["y"]),
                         ("piston-elevator", (0, -1, 3), True, False, None))
        self.assertNotIn("proof", defaults)
        self.assertNotIn("then", defaults)
        self.assertEqual((gx, gz), (5, 6))
        self.assertEqual(given_rule(), _lift(1, BRICKS, POLISHED))
        self.assertEqual((cli["y"], cli["facing"], cli["name"], cli["write"]),
                         (70, "west", "n", True))
        placed = made.turned(Frame((3, 70, 4), "north", mirrored=True))
        result = mock.Mock(unjudged=[])
        self.assertEqual(then(placed, result),
                         piston_elevator.use(placed, made, result))

    def test_a_deck_of_slime_is_the_rules_refusal(self):
        """A deck of slime throws its rider: the rule's refusal, said once
        the world is checked, exit 2, nothing written."""
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.main(directory, "--at", "8", "8", "--deck",
                                    "minecraft:slime_block", "--write")
        self.assertEqual((code, said), (2, ""))
        self.assertTrue(err.startswith(
            "error: PistonElevator refuses deck=minecraft:slime_block: a "
            "rider on slime is thrown off it"), err)
        self.assertLeftAsFound(directory, before)

    def test_at_rise_8_it_is_tiled_and_reads_back(self):
        """Rise 8, a count of its tiling the game did not run: ``proof:
        tiled, 26.4.1``, saying the count did not run, saved and accepted,
        and read back it stands at rest as its rule says."""
        rule = _lift(8)
        placed = self.placed(rule)
        index = _site(placed)
        self.assertIsNotNone(index)
        directory, _ = self.scene()
        code, said, err = self.main(directory, "--at", *map(str, self.AT),
                                    "--rise", "8", "--write")
        self.assertEqual((code, err), (0, ""))
        lines = said.splitlines()
        self.assertEqual(lines[0], (
            f"piston elevator at ((6, 61, 7), (11, 75, 10)), facing south, "
            f"on minecraft:stone: hash class {index}"))
        self.assertIn(f"proof: {TILED}: ", said)
        self.assertIn("this count, 8, did not run", said)
        self.assertIn(self.use_line(placed, rule, directory), lines)
        self.assertEqual(lines[-1], (
            "saved and accepted; Worksite.rollback(world, 'piston-elevator') "
            "undoes it"))
        self.assertStandsAtRest(directory, placed)

    def test_at_rise_1_it_is_run_and_boarded_from_the_side(self):
        rule = _lift(1)
        self.assertIsNotNone(_site(self.placed(rule)))
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.main(directory, "--at", *map(str, self.AT),
                                    "--rise", "1")
        self.assertEqual((code, err), (0, ""))
        self.assertIn(f"proof: {RUN}: ", said)
        line = self.use_line(self.placed(rule), rule, directory)
        self.assertIn(line, said.splitlines())
        self.assertIn("board the deck from beside it", line)
        self.assertLeftAsFound(directory, before)

    def test_its_use_line(self):
        """Its buttons, deck, landing and open shaft by their world cells,
        the walked buttons by their stands, and the floating upper landing;
        then the rule's own words, which alone say that a call from its own
        floor does nothing, what a press while it moves did in the game's
        runs and that a player's ride is not judged, each once; and each
        chunk border the result names, capitalized and stopped."""
        rule = _lift(3)
        placed = self.placed(rule, Frame((20, FLOOR, 30), "west",
                                         mirrored=True))
        cell = placed.world_cell
        ports = placed.world_ports()
        border = ("it crosses the chunk border z=32 in its flight: the "
                  "game's test server force-loads chunks, so a half pushed "
                  "into a chunk the game has not loaded is not judged")
        result = mock.Mock(unjudged=["something else", border])
        line = piston_elevator.use(placed, rule, result)
        upper = [cell((x, 2, 2)) for x in (-1, 0, 1)]
        low = tuple(min(c[i] for c in upper) for i in range(3))
        high = tuple(max(c[i] for c in upper) for i in range(3))
        self.assertTrue(line.startswith(
            f"stand on the deck at {cell((0, -1, 1))} and press the floor "
            f"button at {cell((3, 0, 1))} to ride up 3 blocks: the deck "
            f"stands at {cell((0, 2, 1))}, still, 36 game ticks after the "
            f"press, and a rider steps off west onto the upper landing at "
            f"{low}..{high}; there the ceiling button at "
            f"{cell((-2, 4, 1))} sends it down, still 38 ticks after the "
            f"press; the wall buttons call it to their floor -- the lower "
            f"one at {cell((-2, 0, 2))}, standing on {cell((-2, -1, 3))}, "
            f"the upper one at {cell((3, 4, 2))}; at the upper floor the cell "
            f"{cell((1, 2, 1))}, north of the deck, is open shaft down to "
            f"the lower floor, a fall of 3 blocks; the upper landing and the "
            f"upper buttons float until a story is built up to them, so the "
            f"writer walks to neither upper button. "), line)
        self.assertEqual((ports["go_low"].cell, ports["go_low"].stand),
                         (cell((3, 0, 1)), cell((0, -1, 1))))
        self.assertEqual((ports["call_high"].cell, ports["go_high"].cell),
                         (cell((3, 4, 2)), cell((-2, 4, 1))))
        self.assertEqual(placed.world_volume()[cell((1, 2, 1))], "clear")
        words = " ".join(rule.describe(placed.frame).splitlines())
        self.assertIn("the open shaft at the upper floor is north of the "
                      "deck", words)
        self.assertTrue(line.endswith(
            f" {words} It crosses the chunk border z=32 in its flight: the "
            f"game's test server force-loads chunks, so a half pushed into a "
            f"chunk the game has not loaded is not judged."), line)
        self.assertNotIn("something else", line)
        # What the rule's own words say is said once, by them.
        self.assertEqual(line.count(PistonElevator.PRESS_WHILE_MOVING), 1)
        self.assertEqual(line.count("does nothing"), 1)
        self.assertEqual(line.count("A rider is not judged"), 1)
        self.assertIn(PistonElevator.PRESS_WHILE_MOVING, words)
        self.assertIn("A call from the floor it already stands at does "
                      "nothing", words)
        self.assertIn("A rider is not judged", words)

    def test_at_rise_1_its_line_names_the_step_and_no_shaft(self):
        """At a rise of 1 the cell beside the deck at the upper floor is no
        cell the rule keeps clear -- it is the air over the lower floor a
        rider boards from -- so the line names the step off the deck and
        the cell it drops into, and calls nothing shaft."""
        rule = _lift(1)
        placed = self.placed(rule, Frame((20, FLOOR, 30), "west",
                                         mirrored=True))
        cell = placed.world_cell
        self.assertIsNone(placed.world_volume().get(cell((1, 0, 1))))
        line = piston_elevator.use(placed, rule, mock.Mock(unjudged=[]))
        said = line.split(". ", 1)[0]
        self.assertIn(
            f"; at the upper floor a step north off the deck is a drop of "
            f"1 block into {cell((1, 0, 1))}, over the lower floor; ", said)
        self.assertNotIn("shaft", said)


class PistonDoor4ExampleTests(_Group7Case, MachineSceneCase):
    """``examples/piston_door_4x4.py``: the doorway's low west cell in the
    column (8, 8), from (4, 58, 7) to (14, 72, 11)."""

    example = piston_door_4x4
    LABEL = "piston door 4x4"
    RULE = PistonDoor4(casing=STONE, leaf=SMOOTH)
    FIRST = ("piston door 4x4 at ((4, 58, 7), (14, 72, 11)), facing south, "
             "on minecraft:stone: hash class 1")

    def use_line(self, placed, rule, directory) -> str:
        return piston_door_4x4.use(placed, directory, rule)

    def test_its_session_is_the_lamp_switchs(self):
        """``run`` is one call of ``lay``: a function making the rule of
        its arguments, its label, :data:`~piston_door_4x4.DOORSTEP`, every
        other argument handed on, and ``then`` making ``use``'s line of the
        placed circuit, which walks the passage of the rule made over a
        fresh read of the world handed to ``run``, in the session's
        dimension; the CLI's defaults make ``PistonDoor4(casing=stone,
        leaf=smooth_stone)``, and its default ``--name`` is
        ``piston-door-4x4``."""
        calls = []

        def recorded(world, rule, x, z, **keywords):
            calls.append((world, rule, x, z, keywords))
            return {"problems": []}

        with mock.patch.object(piston_door_4x4, "lay", recorded):
            found = piston_door_4x4.run(
                "a world", 3, 4, y=70, facing="north", mirrored=True,
                casing=BRICKS, leaf=POLISHED, write=True, name="n2",
                dimension="minecraft:the_nether", out=print)
            default = self.main("a world", "--at", "3", "4")
            given = self.main("a world", "--at", "5", "6", "--y", "70",
                              "--facing", "west", "--casing", BRICKS,
                              "--leaf", POLISHED, "--write", "--name", "n")
        self.assertIs(piston_door_4x4.lay, lamp_switch.lay)
        self.assertIs(piston_door_4x4.exit_status, lamp_switch.exit_status)
        self.assertEqual(found, {"problems": []})
        self.assertEqual((default, given), ((0, "", ""), (0, "", "")))
        (world, rule, x, z, keywords), (_, cli_rule, _, _, defaults), \
            (_, given_rule, gx, gz, cli) = calls
        self.assertEqual((world, x, z), ("a world", 3, 4))
        made = rule()
        self.assertEqual(made, PistonDoor4(casing=BRICKS, leaf=POLISHED))
        then = keywords.pop("then")
        self.assertEqual(keywords, {
            "label": self.LABEL, "doorstep": (-6, -1, 2), "y": 70,
            "facing": "north", "mirrored": True, "write": True, "name": "n2",
            "dimension": "minecraft:the_nether", "out": print})
        self.assertEqual(piston_door_4x4.DOORSTEP, (-6, -1, 2))
        self.assertEqual(cli_rule(), self.RULE)
        self.assertEqual((defaults["name"], defaults["doorstep"],
                          defaults["write"], defaults["y"]),
                         ("piston-door-4x4", (-6, -1, 2), False, None))
        self.assertNotIn("proof", defaults)
        self.assertNotIn("allow_destruction", defaults)
        self.assertEqual((gx, gz), (5, 6))
        self.assertEqual(given_rule(), PistonDoor4(casing=BRICKS,
                                                   leaf=POLISHED))
        self.assertEqual((cli["y"], cli["facing"], cli["name"], cli["write"]),
                         (70, "west", "n", True))
        # The doorstep is one beyond the lever's stand.
        stand, lever = PistonDoor4.STAND, PistonDoor4.LEVER
        self.assertEqual(piston_door_4x4.DOORSTEP,
                         (2 * stand[0] - lever[0], stand[1], stand[2]))
        placed = made.turned(Frame((3, 70, 4), "north", mirrored=True))
        asked = []

        def passage(self_, seen, save, *, dimension=None):
            asked.append((self_, seen, save, dimension))
            return []

        with mock.patch.object(PistonDoor4, "passage", passage), \
                mock.patch.object(piston_door_4x4.MinecraftSave, "load",
                                  lambda path: ("read", path)):
            line = then(placed)
        (rule_asked, seen, save, dimension), = asked
        self.assertEqual(rule_asked, made)
        self.assertIs(seen, placed)
        self.assertEqual(save, ("read", os.path.abspath("a world")))
        self.assertEqual(dimension, "minecraft:the_nether")
        self.assertTrue(line.startswith("the door stands open: "), line)

    def test_a_passage_that_does_not_hold_saves_nothing(self):
        """Stone over the floor block the walk starts on, two before the
        doorway, outside the door's cells and volume: the writer lays the
        door, its passage does not hold, and the session is refused as the
        writer refuses one -- a ``Refused`` naming the fault, exit 2 with
        the first line said and the reason on stderr, the snapshot the
        write took taken back."""
        directory, save = self.scene()
        placed = self.placed()
        start = placed.world_cell(PistonDoor4.NEAR)
        far = placed.world_cell(PistonDoor4.FAR)
        for up in (1, 2):
            cell = (start[0], start[1] + up, start[2])
            self.assertNotIn(cell, placed.world_cells())
            self.assertNotIn(cell, placed.world_volume())
            save.set_block(*cell, STONE)
        save.save()
        before = regions(directory)
        fault = (f"with the door open nobody walks through from {start} to "
                 f"{far} and back")
        with self.assertRaises(Refused) as caught:
            piston_door_4x4.run(directory, *self.AT, write=True,
                                out=lambda line: None)
        self.assertEqual(caught.exception.faults, [fault])
        self.assertLeftAsFound(directory, before)
        code, said, err = self.main(directory, "--at", *map(str, self.AT),
                                    "--write")
        self.assertEqual(code, 2)
        self.assertEqual(said.splitlines()[0], self.FIRST)
        self.assertNotIn("the door stands open", said)
        self.assertEqual(err, (
            f"error: machine 'piston-door-4x4': the passage it is laid for "
            f"does not hold -- {fault}. Nothing was saved\n"))
        self.assertLeftAsFound(directory, before)

    def test_its_use_line_names_the_sticky_face_and_the_obsidian(self):
        """Over a world where the passage holds: the lever and its stand,
        the doorway and the ticks by their world cells and the rule's
        arithmetic; the four sticky blocks the shut face shows, two honey
        and two slime, each where it stands shut; and the obsidian
        threshold and face, and why they are obsidian."""
        directory, _ = self.scene()
        rule = self.RULE
        placed = self.placed(rule, Frame((20, FLOOR, 20), "east",
                                         mirrored=True))
        cell = placed.world_cell
        line = piston_door_4x4.use(placed, directory, rule)

        def span(cells):
            cells = [cell(each) for each in cells]
            low = tuple(min(c[i] for c in cells) for i in range(3))
            high = tuple(max(c[i] for c in cells) for i in range(3))
            return f"{low}..{high}"

        self.assertTrue(line.startswith(
            f"the door stands open: pull the lever at {cell((-4, 0, 2))}, "
            f"standing on {cell((-5, -1, 2))}, and sixteen sticky pistons "
            f"shut the doorway at {span(PistonDoor4.DOORWAY)} 15 game ticks "
            f"later -- "), line)
        self.assertIn("push it back and it opens 16 ticks later; ", line)
        self.assertIn(
            f"open, a walk passes from {cell((1, -1, -2))} to "
            f"{cell((1, -1, 2))} and back with no jump; shut, it does not "
            f"pass, jump or not; ", line)
        self.assertIn(
            f"shut, its face shows four sticky blocks among its leaves -- "
            f"honey block at {cell((1, 3, 0))}; slime block at "
            f"{cell((2, 3, 0))}; slime block at {cell((1, 0, 0))}; honey "
            f"block at {cell((2, 0, 0))}; ", line)
        self.assertIn(
            f"the threshold under the doorway's middle columns, "
            f"{span(PistonDoor4.THRESHOLD)}, and the face over them, "
            f"{span(PistonDoor4.FACE)}, are obsidian whatever the casing, "
            f"since honey and slime drag any block they can move and would "
            f"drag the floor a walker steps on and the wall over the "
            f"doorway; ", line)
        self.assertEqual(line.count("honey block at"), 2)
        self.assertEqual(line.count("slime block at"), 2)
        self.assertTrue(line.endswith(
            "and verify reads it as its rule only open"), line)
        self.assertEqual({PistonDoor4.CARRIED[home]: block for home, block
                          in PistonDoor4.CARRIERS.items()},
                         {(1, 3, 0): PistonDoor4.HONEY,
                          (2, 3, 0): PistonDoor4.SLIME,
                          (1, 0, 0): PistonDoor4.SLIME,
                          (2, 0, 0): PistonDoor4.HONEY})


class PistonBoltExampleTests(_Group7Case, MachineSceneCase):
    """``examples/piston_bolt.py``: the cart's start cell in the column
    (8, 8), from (3, 63, 5) to (12, 66, 13) at length 8."""

    example = piston_bolt
    LABEL = "piston bolt"
    RULE = PistonBolt(8, casing=STONE)
    FIRST = ("piston bolt at ((3, 63, 5), (12, 66, 13)), facing south, on "
             "minecraft:stone: hash class 9")

    def use_line(self, placed, rule, directory) -> str:
        return piston_bolt.use(placed, rule)

    def test_its_session_is_the_lamp_switchs(self):
        """``run`` is one call of ``lay``: a function making the rule of
        its arguments, its label, the rule's own doorstep, every other
        argument handed on, and ``then`` making ``use``'s line of the
        placed circuit; the CLI's defaults make ``PistonBolt(8,
        casing=stone)``, and its default ``--name`` is ``piston-bolt``."""
        calls = []

        def recorded(world, rule, x, z, **keywords):
            calls.append((world, rule, x, z, keywords))
            return {"problems": []}

        with mock.patch.object(piston_bolt, "lay", recorded):
            found = piston_bolt.run(
                "a world", 3, 4, y=70, facing="north", mirrored=True,
                length=12, casing=BRICKS, write=True, name="n2",
                dimension="minecraft:the_nether", out=print)
            default = self.main("a world", "--at", "3", "4")
            given = self.main("a world", "--at", "5", "6", "--y", "70",
                              "--facing", "west", "--length", "16",
                              "--casing", BRICKS, "--write", "--name", "n")
        self.assertIs(piston_bolt.lay, lamp_switch.lay)
        self.assertIs(piston_bolt.exit_status, lamp_switch.exit_status)
        self.assertEqual(found, {"problems": []})
        self.assertEqual((default, given), ((0, "", ""), (0, "", "")))
        (world, rule, x, z, keywords), (_, cli_rule, _, _, defaults), \
            (_, given_rule, gx, gz, cli) = calls
        self.assertEqual((world, x, z), ("a world", 3, 4))
        made = rule()
        self.assertEqual(made, PistonBolt(12, casing=BRICKS))
        then = keywords.pop("then")
        self.assertEqual(keywords, {
            "label": self.LABEL, "doorstep": PistonBolt.DOORSTEP, "y": 70,
            "facing": "north", "mirrored": True, "write": True, "name": "n2",
            "dimension": "minecraft:the_nether", "out": print})
        self.assertEqual(cli_rule(), self.RULE)
        self.assertEqual((defaults["name"], defaults["doorstep"],
                          defaults["write"], defaults["y"]),
                         ("piston-bolt", PistonBolt.DOORSTEP, False, None))
        self.assertNotIn("proof", defaults)
        self.assertNotIn("allow_destruction", defaults)
        self.assertEqual((gx, gz), (5, 6))
        self.assertEqual(given_rule(), PistonBolt(16, casing=BRICKS))
        self.assertEqual((cli["y"], cli["facing"], cli["name"], cli["write"]),
                         (70, "west", "n", True))
        placed = made.turned(Frame((3, 70, 4), "north", mirrored=True))
        self.assertEqual(then(placed), piston_bolt.use(placed, made))

    def test_at_16_it_is_run_and_at_20_tiled(self):
        """Length 16, the tiling's count 3, which the game ran: ``run``;
        length 20, a count it did not: ``tiled``, saying so. Each at an
        interior site, a dry run, the world as it was."""
        directory, _ = self.scene()
        before = regions(directory)
        for length, proof in ((16, RUN), (20, TILED)):
            with self.subTest(length=length):
                rule = PistonBolt(length, casing=STONE)
                self.assertIsNotNone(_site(self.placed(rule)))
                code, said, err = self.main(directory, "--at",
                                            *map(str, self.AT), "--length",
                                            str(length))
                self.assertEqual((code, err), (0, ""))
                self.assertIn(f"proof: {proof}: ", said)
                self.assertEqual(proof == TILED,
                                 "this count, 4, did not run" in said)
                self.assertIn(piston_bolt.use(self.placed(rule), rule),
                              said.splitlines())
        self.assertLeftAsFound(directory, before)

    def test_a_length_it_refuses_is_exit_2(self):
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.main(directory, "--at", "8", "8", "--length",
                                    "10", "--write")
        self.assertEqual((code, said), (2, ""))
        self.assertEqual(err, (
            "error: PistonBolt's length is 8 or more and a multiple of 4 -- "
            "a head and a tail of four pushers between them, and tiles of "
            "four -- not 10\n"))
        self.assertLeftAsFound(directory, before)

    def test_its_use_line_names_the_floor_to_lay_it_again_on(self):
        rule = PistonBolt(12, casing=STONE)
        placed = self.placed(rule, Frame((20, 70, 30), "west", mirrored=True))
        cell = placed.world_cell
        line = piston_bolt.use(placed, rule)
        go = placed.world_ports()["go"]
        self.assertTrue(line.startswith(
            f"pull the lever at {go.cell}, standing on {go.stand}, and the "
            f"cart at {cell((0, 0, 0))} is pushed 12 blocks down the "
            f"staircase, the hopper at {cell((6, -1, 6))} taking its item 13 "
            f"game ticks after the pull; keep the track, the staircase of "
            f"cells from {cell((0, 0, 0))} to {cell((6, 0, 6))} over the "
            f"hopper, empty; "), line)
        self.assertIn("run this example again at the same --at, --length, "
                      "--facing, --mirrored and --casing with --y 70 and "
                      "another --name", line)
        self.assertTrue(line.endswith(
            " " + " ".join(rule.describe(placed.frame).splitlines())), line)


if __name__ == "__main__":
    unittest.main()
