"""Tests for the two examples that lay the core set's fourth group, the
flying machine and the display: ``examples/flying_machine.py`` and
``seven_segment.py``.

Each is one call of ``examples/lamp_switch.py``'s ``lay``, so the worksite,
the protected ring, the name guards, the take-out and the exit status are
that example's and held there; what is held here is what each adds -- the
rule it makes and the arguments it hands on, its first line and its line
after the result -- and that each session, over ``tests/machine_scene.py``'s
5136 stone scene, reads the shipped verdict table as the writer does,
nothing patched. Both are positional, and every site either is laid at
here is an interior one (``scenario.site_class`` not None), but the one the
display's seam test lays on purpose.

For the flying machine, at the column (8, 8):

* ``lay`` hands ``allow_destruction`` to the writer, False unless given:
  a flying machine laid through it without the flag is refused, with it
  laid;
* its session is the lamp switch's, with ``allow_destruction=True``, its
  first line ending with the compass heading it flies, and its line after
  the result made by ``use`` of the result;
* a dry run, level and up, at distance 3 says ``proof: run, 26.4.1`` and at
  8 ``proof: tiled, 26.4.1``, and leaves the world's files byte for byte;
  up, the writer names the top lever as not walked to;
* ``--write``, level at 8 and up at 3, saves and accepts, and read back
  from disk in a fresh load the machine stands as its rule says at rest;
* a block in its corridor is the writer's refusal, exit 2, nothing
  written;
* its ``use`` line names its levers, their stands and its corridor by
  their world cells, the unwalked top lever of an upright machine and
  what a block left in its corridor does, ends with the rule's own words
  and each chunk border the result names its flight crossing.

For the display, at the column (8, 24):

* its session is the lamp switch's;
* a dry run says ``proof: run, 26.4.1`` and leaves the world as it was;
* ``--write`` saves and accepts, and read back it stands as its rule says;
* at a seamed site no verdict covers, (8, 12), the writer's refusal, exit
  2, naming the shifts onto an interior site, nothing written;
* its ``use`` line names each lever by its world cell with its value,
  that 10 to 15 show 2 to 7 and that a segment may blink.

Neither example offers ``proof='static'``: neither takes a ``--proof``.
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

import flying_machine  # noqa: E402
import lamp_switch  # noqa: E402
import seven_segment  # noqa: E402

from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines.displays import (  # noqa: E402
    SevenSegment)
from heaton_voxel.craft.build.machines.flying import (  # noqa: E402
    FlyingMachine)
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    nearest_interior, site_class)
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase, regions  # noqa: E402

STONE = "minecraft:stone"

#: What the shipped table says of a session at a distance the game ran,
#: and at one it did not, first in its proof.
RUN = "run, 26.4.1"
TILED = "tiled, 26.4.1"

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


class _ExampleCase:
    """What both examples' tests share: running ``main`` over a world, the
    assertions a session left it as it found it or saved what it built, and
    the test both are held to. A mixin, no test case itself, so that its
    test runs only in the two classes that name an example, each beside
    :class:`~tests.machine_scene.MachineSceneCase`."""

    example = None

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

    def assertSavedAndReadBack(self, directory, said, name, placed):
        """The session said last that it saved and accepted, its manifest
        is accepted, and read back from disk in a fresh load the machine
        stands as its rule says at rest: ``verify`` finds nothing, and
        every cell is the rule's."""
        self.assertEqual(said.splitlines()[-1], (
            f"saved and accepted; Worksite.rollback(world, {name!r}) "
            f"undoes it"))
        with open(os.path.join(directory, "worksites", name,
                               "manifest.json"), encoding="utf-8") as handle:
            self.assertIsNotNone(json.load(handle).get("accepted"))
        back = MinecraftSave.load(directory)
        self.assertEqual(placed.verify(back, at_rest=True), [])
        self.assertEqual(placed.verify(back), [])
        self.assertEqual({cell: back.get_block(*cell).canonical()
                          for cell in placed.world_cells()},
                         placed.world_cells())

    def test_it_offers_no_static_proof(self):
        """Neither example takes ``--proof``: a machine below ``run`` is
        the writer's refusal, never an example's option."""
        code, said, err = self.main("a world", "--at", "8", "8", "--proof",
                                    "static")
        self.assertEqual((code, said), (2, ""))
        self.assertIn("unrecognized arguments: --proof static", err)


class LayDestructionTests(MachineSceneCase):
    """``lay`` hands ``allow_destruction`` to the writer as it is given,
    False by default, so every session before this group's is unchanged."""

    def test_a_flyer_is_refused_without_the_flag_and_laid_with_it(self):
        directory, _ = self.scene()
        before = regions(directory)
        with self.assertRaises(NBTError) as caught:
            lamp_switch.lay(directory, FlyingMachine(3), 8, 8,
                            label="flying machine", doorstep=(0, -1, 3),
                            name="flyer", out=lambda line: None)
        self.assertIn("allow_destruction=True", str(caught.exception))
        self.assertEqual(regions(directory), before)
        found = lamp_switch.lay(directory, FlyingMachine(3), 8, 8,
                                label="flying machine", doorstep=(0, -1, 3),
                                name="flyer", out=lambda line: None,
                                allow_destruction=True)
        self.assertEqual((found["problems"], found["saved"]), ([], False))

    def test_the_flag_reaches_the_writer_false_by_default(self):
        """Every earlier session hands the writer ``allow_destruction``
        False: the lamp switch's, laid as it always was."""
        seen = []
        real = Builder.machine

        def machine(builder, placed, **keywords):
            seen.append(keywords.get("allow_destruction"))
            return real(builder, placed, **keywords)

        directory, _ = self.scene()
        with mock.patch.object(Builder, "machine", machine):
            found = lamp_switch.run(directory, 8, 8, out=lambda line: None)
        self.assertEqual(found["problems"], [])
        self.assertEqual(seen, [False])


class FlyingMachineExampleTests(_ExampleCase, MachineSceneCase):
    """``examples/flying_machine.py`` at the column (8, 8): level, from
    (8, 64, 7) to (8 + d + 5, 66, 10); up, from (7, 64, 7) to
    (10, 64 + d + 6, 9)."""

    example = flying_machine
    AT = (8, 8)

    #: What its session says first at :data:`AT`, level and up, at both
    #: distances.
    FIRST = {
        ("level", 3): ("flying machine at ((8, 64, 7), (16, 66, 10)), facing "
                       "south: hash class 15; it flies out east and back "
                       "west"),
        ("level", 8): ("flying machine at ((8, 64, 7), (21, 66, 10)), facing "
                       "south: hash class 15; it flies out east and back "
                       "west"),
        ("up", 3): ("flying machine at ((7, 64, 7), (10, 73, 9)), facing "
                    "south: hash class 0; it flies straight up and back down"),
        ("up", 8): ("flying machine at ((7, 64, 7), (10, 78, 9)), facing "
                    "south: hash class 0; it flies straight up and back down"),
    }

    @classmethod
    def placed(cls, rule, frame=None):
        return rule.turned(frame or Frame((cls.AT[0], FLOOR, cls.AT[1]),
                                          "south"))

    def test_its_session_is_the_lamp_switchs(self):
        """``run`` is one call of ``lay``: a function making the rule of
        its arguments, its label, the rule's own doorstep,
        ``allow_destruction=True``, every other argument handed on, ``out``
        ending its first line with the compass heading, and
        ``then_result`` making ``use``'s line of the placed circuit and the
        result; the CLI's defaults make ``FlyingMachine(8)`` and its
        default ``--name`` is ``flying-machine``."""
        calls = []

        def recorded(world, rule, x, z, **keywords):
            made = rule()
            keywords["out"]("first")
            keywords["out"]("second")
            calls.append((world, made, x, z, keywords))
            return {"problems": []}

        printed = []
        with mock.patch.object(flying_machine, "lay", recorded):
            found = flying_machine.run(
                "a world", 3, 4, y=70, facing="north", mirrored=True,
                distance=2, heading="down", sticky="honey", write=True,
                name="n2", dimension="minecraft:the_nether",
                out=printed.append)
            flying_machine.run("a world", 1, 2, out=printed.append)
            bare = calls.pop()
            printed[2:] = []
            default = self.main("a world", "--at", "3", "4")
            given = self.main("a world", "--at", "5", "6", "--y", "70",
                              "--facing", "west", "--distance", "5",
                              "--heading", "level", "--sticky", "honey",
                              "--write", "--name", "n")
        self.assertIs(flying_machine.lay, lamp_switch.lay)
        self.assertIs(flying_machine.exit_status, lamp_switch.exit_status)
        self.assertIs(flying_machine.crossings, lamp_switch.crossings)
        self.assertEqual(found, {"problems": []})
        self.assertEqual(printed, ["first; it flies straight down and back up",
                                   "second"])
        self.assertEqual(default[0], 0)
        self.assertEqual(default[1].splitlines(), [
            "first; it flies out east and back west", "second"])
        self.assertEqual(given[1].splitlines(), [
            "first; it flies out south and back north", "second"])
        (world, rule, x, z, keywords), (_, default_rule, _, _, defaults), \
            (_, given_rule, gx, gz, cli) = calls
        self.assertEqual((world, x, z), ("a world", 3, 4))
        self.assertEqual(rule, FlyingMachine(2, heading="down",
                                             sticky="honey"))
        then = keywords.pop("then_result")
        keywords.pop("out")
        self.assertEqual(keywords, {
            "label": "flying machine", "doorstep": (1, -1, 2), "y": 70,
            "facing": "north", "mirrored": True, "write": True, "name": "n2",
            "dimension": "minecraft:the_nether", "allow_destruction": True})
        self.assertEqual(default_rule, FlyingMachine(8))
        self.assertEqual(bare[1], FlyingMachine(8))
        self.assertEqual((bare[4]["name"], bare[4]["write"]),
                         ("flying-machine", False))
        self.assertEqual((defaults["name"], defaults["doorstep"],
                          defaults["allow_destruction"], defaults["write"]),
                         ("flying-machine", (0, -1, 3), True, False))
        self.assertEqual((gx, gz), (5, 6))
        self.assertEqual(given_rule, FlyingMachine(5, sticky="honey"))
        self.assertEqual((cli["y"], cli["facing"], cli["name"], cli["write"]),
                         (70, "west", "n", True))
        placed = rule.turned(Frame((3, 70, 4), "north", mirrored=True))
        result = mock.Mock(unjudged=[])
        self.assertEqual(then(placed, result),
                         flying_machine.use(placed, rule, result))

    def test_a_rule_it_refuses_is_exit_2(self):
        """A distance under 1 is the rule's own refusal, said once the
        world is checked, nothing written."""
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.main(directory, "--at", "8", "8",
                                    "--distance", "0", "--write")
        self.assertEqual((code, said), (2, ""))
        self.assertEqual(err, "error: FlyingMachine flies 1 block or more, "
                              "not 0\n")
        self.assertLeftAsFound(directory, before)

    def test_its_sites_here_are_interior(self):
        for heading in ("level", "up"):
            for distance in (3, 8):
                with self.subTest(heading=heading, distance=distance):
                    placed = self.placed(FlyingMachine(distance,
                                                       heading=heading))
                    index = _site(placed)
                    self.assertIsNotNone(index)
                    self.assertIn(f": hash class {index};",
                                  self.FIRST[(heading, distance)])

    def test_a_dry_run_at_3_is_run_and_at_8_is_tiled(self):
        """Level and up, at the distances the game ran and at one it did
        not: exit 0, the first line, the proof, the ``use`` line and that
        nothing was saved, the world as it was; up, the writer names the
        top lever as not walked to."""
        directory, _ = self.scene()
        before = regions(directory)
        for (heading, distance), first in self.FIRST.items():
            with self.subTest(heading=heading, distance=distance):
                code, said, err = self.main(
                    directory, "--at", *map(str, self.AT), "--heading",
                    heading, "--distance", str(distance))
                self.assertEqual((code, err), (0, ""))
                lines = said.splitlines()
                self.assertEqual(lines[0], first)
                proof = RUN if distance == 3 else TILED
                self.assertIn(f"proof: {proof}: ", said)
                rule = FlyingMachine(distance, heading=heading)
                self.assertIn(" ".join(rule.describe(
                    self.placed(rule).frame).splitlines()), said)
                # Level, its flight crosses x=16, which the writer names
                # and the use line says last; up, it crosses none.
                border = ("It crosses the chunk border x=16 in its flight: "
                          "the game's test server force-loads chunks, so a "
                          "half pushed into a chunk the game has not loaded "
                          "is not judged.")
                use, = [line for line in lines
                        if line.startswith(("pull the launch", "the engine"))]
                self.assertEqual(use.endswith(" " + border),
                                 heading == "level", use)
                if heading == "up":
                    top = self.placed(rule).world_ports()["recall"].cell
                    self.assertIn(f"  the walk to port 'recall' at {top}: "
                                  f"its rule gives it no stand", lines)
                self.assertEqual(lines[-1], DRY)
        self.assertLeftAsFound(directory, before)

    def test_a_write_saves_accepts_and_reads_back(self):
        """``--write``, level at the default distance 8 and up at 3: exit
        0, saved and accepted, and read back from disk the machine stands
        at rest as its rule says."""
        for heading, distance, at in (("level", 8, self.AT),
                                      ("up", 3, self.AT)):
            with self.subTest(heading=heading):
                directory, _ = self.scene()
                code, said, err = self.main(
                    directory, "--at", *map(str, at), "--heading", heading,
                    "--distance", str(distance), "--write")
                self.assertEqual((code, err), (0, ""))
                self.assertEqual(said.splitlines()[0],
                                 self.FIRST[(heading, distance)])
                rule = FlyingMachine(distance, heading=heading)
                self.assertSavedAndReadBack(directory, said, "flying-machine",
                                            self.placed(rule))

    def test_a_block_in_its_corridor_is_refused(self):
        """Cobblestone in a corridor cell: the first line, then the
        writer's refusal on stderr, exit 2, nothing written and no
        snapshot left."""
        directory, save = self.scene()
        rule = FlyingMachine(3)
        cell = self.placed(rule).world_cell((6, 1, 0))
        self.assertEqual(self.placed(rule).world_volume()[cell], "flight")
        save.set_block(*cell, "minecraft:cobblestone")
        save.save()
        before = regions(directory)
        code, said, err = self.main(directory, "--at", *map(str, self.AT),
                                    "--distance", "3", "--write")
        self.assertEqual(code, 2)
        self.assertEqual(said.splitlines(), [self.FIRST[("level", 3)]])
        self.assertEqual(err, (
            f"error: machine 'flying-machine' cannot be written: {cell} "
            f"holds minecraft:cobblestone, in the space the machine keeps "
            f"clear (flight). Nothing was written\n"))
        self.assertLeftAsFound(directory, before)

    def test_its_use_line_level(self):
        """Level, in another frame: each lever, its stand and the corridor
        by their world cells, the compass heading, what a block left in
        the corridor does, the rule's own words, and each chunk border the
        result names."""
        rule = FlyingMachine(4, sticky="honey")
        placed = rule.turned(Frame((20, FLOOR, 36), "west", mirrored=True))
        border = ("it crosses the chunk border z=32 in its flight: the "
                  "game's test server force-loads chunks, so a half pushed "
                  "into a chunk the game has not loaded is not judged")
        result = mock.Mock(unjudged=["declared nets: none", border])
        line = flying_machine.use(placed, rule, result)
        cell = placed.world_cell
        way = flying_machine.outward(rule, "west", True)
        self.assertEqual(way, "north")
        self.assertTrue(line.startswith(
            f"pull the launch lever at {cell((0, 1, 1))}, standing on "
            f"{cell((0, -1, 2))}, and the engine flies 4 blocks north to the "
            f"far dock, standing still 44 game ticks later; pull the recall "
            f"lever at {cell((9, 1, 0))}, standing on {cell((9, -1, -1))}, "
            f"and it flies back south to the near dock; keep its corridor, "),
            line)
        corridor = sorted(c for c, role in placed.world_volume().items()
                          if role == "flight")
        self.assertIn(f"keep its corridor, {corridor[0]}..{corridor[-1]}, "
                      f"empty: a block left there is not pushed along -- it "
                      f"strands the engine one block short of the far dock, "
                      f"where neither lever reaches it, or knocks the far "
                      f"lever off. ", line)
        words = " ".join(rule.describe(placed.frame).splitlines())
        self.assertTrue(line.endswith(
            f" {words} It crosses the chunk border z=32 in its flight: the "
            f"game's test server force-loads chunks, so a half pushed into a "
            f"chunk the game has not loaded is not judged."), line)
        self.assertIn("Placed by this frame it flies out north and back "
                      "south.", line)
        self.assertNotIn("no stand", line)

    def test_its_use_line_upright(self):
        """Up and down: the top lever's cell, that it has no stand and is
        reached from the air or the owner's own way up, clear of the kept
        cells -- resting high, as the launch lever -- and the corridor."""
        for heading, top in (("up", "recall"), ("down", "launch")):
            rule = FlyingMachine(3, heading=heading)
            placed = self.placed(rule)
            ports = placed.world_ports()
            lever = ports[top].cell
            self.assertIsNone(ports[top].stand)
            with self.subTest(heading=heading):
                line = flying_machine.use(placed, rule,
                                          mock.Mock(unjudged=[]))
                unwalked = (f"the {top} lever at {lever}, over the lamp at "
                            f"{placed.world_cell((0, 8, 0))}, hangs 9 blocks "
                            f"up with no stand: reach it from the air or by "
                            f"your own way up, clear of the cells the "
                            f"machine keeps")
                self.assertIn(unwalked, line)
                bottom = ports["launch" if top == "recall" else "recall"]
                self.assertIn(f"lever at {bottom.cell}, standing on "
                              f"{bottom.stand}", line)
                ticks = rule.arithmetic()["out_1"]
                if heading == "up":
                    self.assertTrue(line.startswith(
                        f"pull the launch lever at {bottom.cell}, standing "
                        f"on {bottom.stand}, and the engine climbs 3 blocks "
                        f"to the top dock, standing still {ticks} game "
                        f"ticks later; {unwalked}, and pulled it sends the "
                        f"engine back down; keep its corridor, "), line)
                else:
                    self.assertTrue(line.startswith(
                        f"the engine rests at the top dock, so it is "
                        f"started from the top: {unwalked}, and pulled it "
                        f"sends the engine down 3 blocks to the bottom "
                        f"dock, standing still {ticks} game ticks later; "
                        f"pull the recall lever at {bottom.cell}, standing "
                        f"on {bottom.stand}, and it climbs back; keep its "
                        f"corridor, "), line)
                self.assertIn("keep its corridor, ", line)
                self.assertIn("knocks the far lever off", line)
                self.assertTrue(line.endswith(" ".join(
                    rule.describe(placed.frame).splitlines())), line)

    def test_its_heading_is_the_rules_in_every_frame(self):
        """The compass heading the first line says is the one the rule's
        own words give of the frame, in all eight frames."""
        rule = FlyingMachine(3)
        for facing in ("south", "west", "north", "east"):
            for mirrored in (False, True):
                frame = Frame((0, FLOOR, 0), facing, mirrored=mirrored)
                said = flying_machine.flies(rule, facing, mirrored)
                with self.subTest(facing=facing, mirrored=mirrored):
                    way = said.split()[3]
                    self.assertIn(
                        f"Placed by this frame it flies out {way} and back ",
                        rule.describe(frame))


class SevenSegmentExampleTests(_ExampleCase, MachineSceneCase):
    """``examples/seven_segment.py``: lever ``d`` in the column (8, 24),
    from (-12, 63, 3) to (16, 70, 24)."""

    example = seven_segment
    AT = (8, 24)
    RULE = SevenSegment()
    FIRST = ("seven segment at ((-12, 63, 3), (16, 70, 24)), facing south, "
             "on minecraft:stone: hash class 8")
    #: A seamed site no verdict covers: --at 8 12.
    SEAMED = (8, 12)

    @classmethod
    def placed(cls, frame=None):
        return cls.RULE.turned(frame or Frame((cls.AT[0], FLOOR, cls.AT[1]),
                                              "south"))

    def test_its_session_is_the_lamp_switchs(self):
        calls = []

        def recorded(world, rule, x, z, **keywords):
            calls.append((world, rule, x, z, keywords))
            return {"problems": []}

        with mock.patch.object(seven_segment, "lay", recorded):
            found = seven_segment.run(
                "a world", 3, 4, y=70, facing="north", mirrored=True,
                casing="minecraft:stone_bricks", write=True, name="n2",
                dimension="minecraft:the_nether", out=print)
            seven_segment.run("a world", 1, 2, out=print)
            bare = calls.pop()
            default = self.main("a world", "--at", "3", "4")
        self.assertIs(seven_segment.lay, lamp_switch.lay)
        self.assertEqual(bare[1](), self.RULE)
        self.assertEqual((bare[4]["name"], bare[4]["write"]),
                         ("seven-segment", False))
        self.assertEqual(found, {"problems": []})
        self.assertEqual(default, (0, "", ""))
        (world, rule, x, z, keywords), (_, cli_rule, _, _, defaults) = calls
        self.assertEqual((world, x, z), ("a world", 3, 4))
        self.assertEqual(rule(),
                         SevenSegment(casing="minecraft:stone_bricks"))
        then = keywords.pop("then")
        self.assertEqual(keywords, {
            "label": "seven segment", "doorstep": (3, -1, 2), "y": 70,
            "facing": "north", "mirrored": True, "write": True, "name": "n2",
            "dimension": "minecraft:the_nether", "out": print})
        self.assertEqual(cli_rule(), self.RULE)
        self.assertEqual(defaults["name"], "seven-segment")
        self.assertNotIn("allow_destruction", defaults)
        placed = self.placed(Frame((3, 70, 4), "north", mirrored=True))
        self.assertEqual(then(placed), seven_segment.use(placed, self.RULE))

    def test_a_dry_run_exits_0_and_leaves_the_world_as_it_was(self):
        self.assertEqual(_site(self.placed()), 8)
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.main(directory, "--at", *map(str, self.AT))
        self.assertEqual((code, err), (0, ""))
        lines = said.splitlines()
        self.assertEqual(lines[0], self.FIRST)
        self.assertIn(f"proof: {RUN}: ", said)
        self.assertIn(seven_segment.use(self.placed(), self.RULE), lines)
        self.assertEqual(lines[-1], DRY)
        self.assertLeftAsFound(directory, before)

    def test_a_write_saves_accepts_and_reads_back(self):
        directory, _ = self.scene()
        code, said, err = self.main(directory, "--at", *map(str, self.AT),
                                    "--write")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(said.splitlines()[0], self.FIRST)
        self.assertIn(f"proof: {RUN}: ", said)
        self.assertSavedAndReadBack(directory, said, "seven-segment",
                                    self.placed())

    def test_a_seamed_site_is_refused(self):
        """At a seamed site no verdict covers: the first line names the
        residue and the shifts onto an interior site, and the writer's
        refusal, passed on whole, names the same shifts; nothing
        written."""
        placed = self.placed(Frame((self.SEAMED[0], FLOOR, self.SEAMED[1]),
                                   "south"))
        self.assertIsNone(_site(placed))
        low, high = placed.box(volume=False)
        size = tuple(top - bottom + 1 for bottom, top in zip(low, high))
        shifts = nearest_interior(placed.corner(), size)
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.main(directory, "--at",
                                    *map(str, self.SEAMED), "--write")
        self.assertEqual(code, 2)
        self.assertEqual(said.splitlines(), [
            f"seven segment at ((-12, 63, -9), (16, 70, 12)), facing south, "
            f"on minecraft:stone: hash seamed, residue 0xfe5cc; moved by any "
            f"of {list(shifts)} it stands on an interior site, which a "
            f"verdict can cover"])
        named = " or ".join([", ".join(map(str, shifts[:-1])),
                             str(shifts[-1])])
        self.assertTrue(err.startswith(
            f"error: machine 'seven-segment' {NOT_RUN}this site is seamed, "
            f"residue 0xfe5cc: its footprint crosses a hash seam, where the "
            f"game did not run this layout facing south; moved by {named} it "
            f"stands on an interior site. "), err)
        self.assertTrue(err.endswith(". Nothing was written\n"), err)
        self.assertLeftAsFound(directory, before)

    def test_its_use_line_names_the_levers_and_the_blink(self):
        placed = self.placed(Frame((20, FLOOR, 30), "west", mirrored=True))
        line = seven_segment.use(placed, self.RULE)
        ports = placed.world_ports()
        self.assertTrue(line.startswith(
            f"the levers -- d at {ports['d'].cell}, standing on "
            f"{ports['d'].stand}, is 8; c at {ports['c'].cell}, standing on "
            f"{ports['c'].stand}, is 4; b at {ports['b'].cell}, standing on "
            f"{ports['b'].stand}, is 2; a at {ports['a'].cell}, standing on "
            f"{ports['a'].stand}, is 1 -- set a code, the sum of the levers "
            f"pulled, and the seven lamps at "), line)
        lamps = [placed.world_cell(c) for c in SevenSegment.LAMPS.values()]
        low = tuple(min(lamp[i] for lamp in lamps) for i in range(3))
        high = tuple(max(lamp[i] for lamp in lamps) for i in range(3))
        self.assertIn(f"the seven lamps at {low}..{high}, ", line)
        self.assertIn(f", the top one at "
                      f"{placed.world_cell(SevenSegment.LAMPS['a'])}, show "
                      f"it, all off showing 0; codes 10 to 15 show 2 to 7; a "
                      f"segment may blink for a fraction of a second while a "
                      f"lever changes, and every lamp has settled 20 game "
                      f"ticks after it. ", line)
        self.assertTrue(line.endswith(self.RULE.describe()), line)


if __name__ == "__main__":
    unittest.main()
