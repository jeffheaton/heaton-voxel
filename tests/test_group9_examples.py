"""Tests for the two examples that lay the later track's group 9, up and
across a row: ``examples/dropper_elevator.py`` and
``examples/piston_harvester.py``.

Each is one call of ``examples/lamp_switch.py``'s ``lay``, so the worksite,
the protected ring, the name guards, the take-out and the exit status are
that example's and held there; what is held here is what each adds -- the
rule it makes and the arguments it hands on, its doorstep, its first line
and its line after the result, written out literally where it names world
cells and read from the rule's own ``describe()`` where it says the rest --
and that each session, over ``tests/machine_scene.py``'s 5136 stone scene,
reads the shipped verdict table as the writer does, nothing patched. Both
hold dust, so both are positional: every site a session here writes at is
an interior one (``scenario.site_class`` not None), found with
``site_class``, and a seamed site is laid at on purpose.

The lift's lever stands ten blocks west and four north of ``--at``, and the
writer reads the chunks sixteen blocks round it, so every lift site keeps
the lever sixteen blocks inside the scene -- (20, 20), the lever at (10,
16) -- or uses the scene widened with a row of finished air chunks north of
it, as ``tests/test_calculator.py`` widens its own: the seamed site, (20,
1), whose lever's reach runs past the scene's north edge, is laid in the
widened scene, so the refusal held there is the seam's and never the
ungenerated chunk's.

The lift (:class:`DropperElevatorExampleTests`):

* its session is the lamp switch's, its doorstep the clock's stand, its
  line after the result made by ``use`` of the writer's result, its
  default count 2 and name ``dropper-elevator``; it offers no
  ``--proof``;
* at (20, 20), hash class 11, a dry run of two units is ``run, 26.4.1`` and
  leaves the world's files byte for byte; its line says, by world cells,
  the way to the bottom dropper -- from the north between the clock and
  the column, over the feed dust or the repeater west of it, into the
  pocket south of the dropper, its compass words turned with the lift in
  every frame -- and the ``--y`` a second session names;
* five units are ``tiled, 26.4.1``, saved, accepted and read back at rest;
* a second session over a lift with ``--y`` its floor writes nothing; one
  with no ``--y`` stands on its chest and is refused for it -- a chest
  under a dropper opens for nobody -- exit 2, nothing written;
* at the seamed site the writer's refusal for the seam, exit 2, naming the
  shifts, nothing written; and 21 units the rule's refusal.

The row (:class:`PistonHarvesterExampleTests`):

* its session is the lamp switch's, its doorstep one beyond the chest's
  stand, its default count 6, crop nether wart and name
  ``piston-harvester``; it offers no ``--proof``;
* at (8, 8), hash class 13 at every count, a dry run of six plants is
  ``tiled, 26.4.1``, three plants ``run, 26.4.1``; its line names the plants,
  the lever, the chest and the gutter's wall by world cells and the
  ``--y`` a second session names;
* fifteen plants and a farmland crop are the rule's refusals, exit 2,
  nothing written;
* at the seamed site (8, -1) the writer's refusal for the seam, exit 2;
* written, then one plant cut and one young, a second session over it with
  ``--y`` writes the cut one ripe and leaves the young one as it stands;
  one with no ``--y`` stands on its own top and is refused, its cells
  taken by the row's, exit 2, nothing written.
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

import dropper_elevator  # noqa: E402
import lamp_switch  # noqa: E402
import piston_harvester  # noqa: E402

from heaton_voxel.craft.build.machines.droppers import (  # noqa: E402
    DropperElevator)
from heaton_voxel.craft.build.machines.harvester import (  # noqa: E402
    PistonHarvester)
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    nearest_interior, site_class)
from heaton_voxel.craft.geometry import (  # noqa: E402
    OPPOSITE, Frame, heading_of)
from heaton_voxel.world import MinecraftSave  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase, regions  # noqa: E402

STONE = "minecraft:stone"
BRICKS = "minecraft:stone_bricks"
WART = "minecraft:nether_wart"

#: What the shipped table says of a session at a count the game ran, and
#: at a count of a tiling it did not, first in its proof.
RUN = "run, 26.4.1"
TILED = "tiled, 26.4.1"

#: What a dry run says last.
DRY = "dry run: nothing was saved"

#: The scene's blocks on x and z: chunks -1 to 2 (``machine_scene.CHUNKS``).
SCENE = (-16, 47)

#: How far round the lift's lever the writer reads.
REACH = 16


def _size(placed) -> tuple:
    low, high = placed.box(volume=False)
    return tuple(top - bottom + 1 for bottom, top in zip(low, high))


def _site(placed):
    """``scenario.site_class`` of a placed circuit's site."""
    return site_class(placed.corner(), _size(placed))


class _SessionCase:
    """What the two examples' tests share: running the example's ``main``,
    and the assertions a session's world is held to. A mixin, no test case
    itself."""

    #: The example module under test.
    example = None
    #: Its label, and so -- hyphenated -- its default name.
    LABEL = ""
    #: The column ``--at`` names, an interior site.
    AT = (8, 8)

    def placed(self, rule, at=None, frame=None):
        at = self.AT if at is None else at
        return rule.turned(frame or Frame((at[0], FLOOR, at[1]), "south"))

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

    def assertSaved(self, directory, said, name):
        """The session's last line says it saved and accepted under
        ``name``, and the worksite's manifest is accepted."""
        self.assertEqual(said.splitlines()[-1], (
            f"saved and accepted; Worksite.rollback(world, {name!r}) "
            f"undoes it"))
        with open(os.path.join(directory, "worksites", name,
                               "manifest.json"), encoding="utf-8") as handle:
            self.assertIsNotNone(json.load(handle).get("accepted"))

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

    def assertRefusedInTheRulesWords(self, words, *argv):
        """``argv`` after the world and ``--at``: exit 2, the rule's own
        ``words`` on stderr, nothing said on stdout -- the rule is made
        before the first line -- and the world as it was, with or without
        ``--write``."""
        directory, _ = self.scene()
        before = regions(directory)
        for write in ((), ("--write",)):
            with self.subTest(argv=argv, write=write):
                code, said, err = self.main(directory, "--at",
                                            *map(str, self.AT), *argv,
                                            *write)
                self.assertEqual((code, said), (2, ""))
                self.assertEqual(err, f"error: {words}\n")
                self.assertLeftAsFound(directory, before)

    def assertSeamRefused(self, directory, placed, at, *argv):
        """At ``at``, a seamed site, the first line names the residue and
        the shifts onto an interior site, and the writer's refusal, passed
        on whole, is the seam's and names the same shifts; exit 2, nothing
        written, no snapshot left."""
        self.assertIsNone(_site(placed))
        shifts = nearest_interior(placed.corner(), _size(placed))
        before = regions(directory)
        code, said, err = self.main(directory, "--at", *map(str, at),
                                    *argv, "--write")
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
        self.assertNotIn("generated", err)
        self.assertTrue(err.endswith(". Nothing was written\n"), err)
        self.assertLeftAsFound(directory, before)

    def test_it_offers_no_static_proof(self):
        """No example takes ``--proof``: a machine below what the game has
        run is the writer's refusal, never an example's option."""
        code, said, err = self.main("a world", "--at", "8", "8", "--proof",
                                    "static")
        self.assertEqual((code, said), (2, ""))
        self.assertIn("unrecognized arguments: --proof static", err)


class DropperElevatorExampleTests(_SessionCase, MachineSceneCase):
    """``examples/dropper_elevator.py``: its bottom dropper in the column
    (20, 20), from (10, 63, 16) to (23, 63 + 3 count + 1, 23), its lever
    at (10, 64, 16)."""

    example = dropper_elevator
    LABEL = "dropper elevator"
    AT = (20, 20)
    #: A seamed site, its lever's reach past the scene's north edge.
    SEAMED = (20, 1)

    #: What a session of two units says first at :data:`AT`.
    FIRST = ("dropper elevator at ((10, 63, 16), (23, 70, 23)), facing "
             "south, on minecraft:stone: hash class 11")

    def widened(self) -> str:
        """The stone scene with a row of finished air chunks north of it,
        blocks z -48..-17, so that every chunk the writer reads round the
        lever of a lift at :data:`SEAMED` is there to read."""
        directory, save = self.scene()
        save.create_chunks((SCENE[0], 0, -48), (SCENE[1], 0, -17))
        save.save()
        return directory

    def assertReachGenerated(self, directory, lever, expected=True):
        """Every chunk within :data:`REACH` blocks of ``lever`` on x and z
        is in the world at ``directory`` -- or, where not ``expected``,
        some is not."""
        dim = MinecraftSave.load(directory).dimension()
        x, _, z = lever
        found = all(dim.chunk_status(cx, cz) is not None
                    for cx in range((x - REACH) >> 4, ((x + REACH) >> 4) + 1)
                    for cz in range((z - REACH) >> 4, ((z + REACH) >> 4) + 1))
        self.assertEqual(found, expected, lever)

    def test_its_session_is_the_lamp_switchs(self):
        """``run`` is one call of ``lay``: a function making the rule of
        its arguments, its label, the clock's stand for its doorstep, every
        other argument handed on, and ``then_result`` making ``use``'s line
        of the placed lift and the writer's result; the CLI's defaults
        make a lift of two units on stone, and its default ``--name`` is
        ``dropper-elevator``."""
        self.assertIs(dropper_elevator.lay, lamp_switch.lay)
        self.assertIs(dropper_elevator.exit_status, lamp_switch.exit_status)
        self.assertEqual(dropper_elevator.DOORSTEP, (-10, -1, -5))
        self.assertEqual(dropper_elevator.DOORSTEP, DropperElevator.STAND)
        calls = []

        def recorded(world, rule, x, z, **keywords):
            calls.append((world, rule, x, z, keywords))
            return {"problems": []}

        with mock.patch.object(dropper_elevator, "lay", recorded):
            found = dropper_elevator.run(
                "a world", 3, 4, y=70, facing="north", mirrored=True,
                count=3, casing=BRICKS, write=True, name="n2",
                dimension="minecraft:the_nether", out=print)
            default = self.main("a world", "--at", "3", "4")
            given = self.main("a world", "--at", "5", "6", "--y", "70",
                              "--facing", "north", "--mirrored",
                              "--count", "3", "--casing", BRICKS,
                              "--write", "--name", "n")
        self.assertEqual(found, {"problems": []})
        self.assertEqual((default, given), ((0, "", ""), (0, "", "")))
        (world, rule, x, z, keywords), (_, cli_default, _, _, defaults), \
            (cli_world, cli_rule, cli_x, cli_z, cli) = calls
        self.assertEqual((world, x, z), ("a world", 3, 4))
        self.assertTrue(callable(rule))
        self.assertNotIsInstance(rule, DropperElevator)
        made = rule()
        self.assertEqual(made, DropperElevator(3, casing=BRICKS))
        then = keywords.pop("then_result")
        self.assertEqual(keywords, {
            "label": "dropper elevator", "doorstep": (-10, -1, -5), "y": 70,
            "facing": "north", "mirrored": True, "write": True, "name": "n2",
            "dimension": "minecraft:the_nether", "out": print})
        self.assertEqual(cli_default(), DropperElevator(2, casing=STONE))
        self.assertEqual(defaults["name"], "dropper-elevator")
        self.assertNotIn("then", defaults)
        self.assertEqual((cli_world, cli_x, cli_z), ("a world", 5, 6))
        self.assertEqual(cli_rule(), DropperElevator(3, casing=BRICKS))
        cli.pop("then_result")
        self.assertEqual(cli.pop("out"), print)
        self.assertEqual(cli, {
            "label": "dropper elevator", "doorstep": (-10, -1, -5),
            "y": 70, "facing": "north", "mirrored": True, "write": True,
            "name": "n", "dimension": None})
        placed = made.turned(Frame((3, 70, 4), "north", mirrored=True))
        result = mock.Mock(unjudged=[])
        self.assertEqual(then(placed, result),
                         dropper_elevator.use(placed, made, result))

    def test_its_line_says_the_way_to_the_bottom_dropper(self):
        """At (20, 20) on the scene's floor, facing south: the line says,
        by world cells, that the bottom dropper is filled from the pocket
        south of it, come into from the north between the clock and the
        column over the feed dust or the repeater just west of the column,
        which walking breaks neither of; to put a stack in, pull the lever
        standing on its stand, find the stack in the chest, the first item
        and all 64 in the rule's ticks, about 41 seconds, and push the
        lever back; and the ``--y`` a second session names, the box's low
        corner. Then the rule's own words, less the two lines it has said
        -- each chunk border the result names between."""
        rule = DropperElevator(2)
        placed = self.placed(rule)
        border = ("it crosses the chunk border x=16: the game's test server "
                  "force-loads chunks, so a clock half in a chunk that has "
                  "stopped ticking is not run")
        result = mock.Mock(unjudged=["something else", border])
        line = dropper_elevator.use(placed, rule, result)
        self.assertEqual(line, (
            "the bottom dropper at (20, 64, 20) is filled from the pocket "
            "south of it, at (20, 64, 21): come in from the north between "
            "the clock and the column, step over the feed dust at (17, 64, "
            "20) or the repeater at (18, 64, 20) just west of the column, "
            "which walking breaks neither of, into the pocket, and open the "
            "dropper's south face -- its other faces cannot be stood at; "
            "put a stack in it, pull the lever at (10, 64, 16), standing on "
            "(10, 63, 15), and find the stack in the chest at (20, 70, 20), "
            "6 blocks up, the first item 56 ticks after the pull and all 64 "
            "in 812 ticks, about 41 seconds; then push the lever back; a "
            "second session over this lift names --y 63, the low corner of "
            "the box the first line printed, since its box begins at its "
            "floor course and once it stands the ground here is its chest; "
            + border + ". " + dropper_elevator.described(rule)))
        # The cells it names are the rule's: the feed dust and the first
        # repeater west of the column, the pocket south of the dropper.
        parts = {part.at: part.kind for part in rule.circuit().parts}
        self.assertEqual((parts[dropper_elevator.FEED_DUST],
                          parts[dropper_elevator.FIRST_R]),
                         ("dust", "repeater"))
        self.assertNotIn(dropper_elevator.POCKET, parts)
        port = placed.world_ports()["in"]
        self.assertEqual((port.cell, port.face), ((20, 64, 20), "south"))
        self.assertEqual(placed.box()[0][1], FLOOR)
        said = dropper_elevator.described(rule)
        lines = rule.describe().splitlines()
        self.assertEqual([one for one in lines if one not in said],
                         [one for one in lines
                          if one.startswith(("A dropper elevator of",
                                             "The bottom dropper is"))])
        self.assertEqual(len(lines) - 2, len([one for one in lines
                                              if one in said]))
        # With no border named, nothing between the line and the rule's.
        alone = dropper_elevator.use(placed, rule, mock.Mock(unjudged=[]))
        self.assertTrue(alone.endswith(
            "the ground here is its chest. " + said))

    def test_its_line_in_another_frame(self):
        """Turned west and mirrored, at one unit and at twenty, the line
        names each cell it speaks of by its world cell, the chest ``3
        count`` blocks up, and the floor a second session names; and its
        compass words are turned with it: the pocket west of the dropper,
        come in from the east, the feed dust just south of the column, the
        dropper's west face."""
        for count in (1, 20):
            rule = DropperElevator(count)
            placed = rule.turned(Frame((30, FLOOR, 30), "west",
                                       mirrored=True))
            with self.subTest(count=count):
                line = dropper_elevator.use(placed, rule,
                                            mock.Mock(unjudged=[]))
                for local in (rule.BOTTOM, rule.chest, rule.LEVER,
                              rule.STAND, dropper_elevator.FEED_DUST,
                              dropper_elevator.FIRST_R,
                              dropper_elevator.POCKET):
                    self.assertIn(str(placed.world_cell(local)), line)
                self.assertIn(f", {3 * count} blocks up, ", line)
                self.assertIn(f"names --y {FLOOR}, the low corner", line)
                self.assertTrue(line.startswith(
                    "the bottom dropper at (30, 64, 30) is filled from the "
                    "pocket west of it, at (29, 64, 30): come in from the "
                    "east between the clock and the column, step over the "
                    "feed dust at (30, 64, 33) or the repeater at (30, 64, "
                    "32) just south of the column, which walking breaks "
                    "neither of, into the pocket, and open the dropper's "
                    "west face -- its other faces cannot be stood at; "),
                    line)

    def test_its_compass_words_turn_in_every_frame(self):
        """In each of the eight frames the line's compass words are the
        world's: the pocket and the face to open are the side of the
        dropper the pocket's cell is on, which is its world port's face;
        one comes in from the side opposite; and the feed dust lies on the
        side of the column its world cell is."""
        rule = DropperElevator(2)
        for facing in ("south", "west", "north", "east"):
            for mirrored in (False, True):
                placed = rule.turned(Frame((30, FLOOR, 30), facing,
                                           mirrored=mirrored))
                cell = placed.world_cell
                bottom = cell(rule.BOTTOM)
                pocket = cell(dropper_elevator.POCKET)
                dust = cell(dropper_elevator.FEED_DUST)
                face = heading_of(pocket[0] - bottom[0],
                                  pocket[2] - bottom[2])
                beside = heading_of(dust[0] - bottom[0], dust[2] - bottom[2])
                with self.subTest(facing=facing, mirrored=mirrored):
                    self.assertEqual(placed.world_ports()["in"].face, face)
                    line = dropper_elevator.use(placed, rule,
                                                mock.Mock(unjudged=[]))
                    self.assertIn(f"from the pocket {face} of it, at "
                                  f"{pocket}: come in from the "
                                  f"{OPPOSITE[face]} between", line)
                    self.assertIn(f"at {dust} or the repeater at "
                                  f"{cell(dropper_elevator.FIRST_R)} just "
                                  f"{beside} of the column", line)
                    self.assertIn(f"open the dropper's {face} face", line)

    def test_its_sites_here(self):
        """(20, 20) stands the lift on an interior site, hash class 11, at
        two and five units, its lever sixteen blocks inside the scene; (20,
        1) is seamed, its lever's reach past the scene's north edge and
        inside the widened scene."""
        for count in (2, 5):
            placed = self.placed(DropperElevator(count))
            with self.subTest(count=count):
                self.assertEqual(_site(placed), 11)
                x, _, z = placed.world_ports()["enable"].cell
                self.assertEqual((x, z), (10, 16))
                for v in (x, z):
                    self.assertTrue(SCENE[0] + REACH <= v <= SCENE[1] - REACH)
        self.assertTrue(self.FIRST.endswith(": hash class 11"))
        seamed = self.placed(DropperElevator(2), at=self.SEAMED)
        self.assertIsNone(_site(seamed))
        lever = seamed.world_ports()["enable"].cell
        directory, _ = self.scene()
        self.assertReachGenerated(directory, lever, expected=False)
        self.assertReachGenerated(self.widened(), lever)

    def test_a_dry_run_of_two_is_run_and_leaves_the_world(self):
        """The default lift, two units: its first line, ``proof: run,
        26.4``, its ``use`` line of the writer's result, the dry run's last
        line, and the world's files byte for byte."""
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.main(directory, "--at", *map(str, self.AT))
        self.assertEqual((code, err), (0, ""))
        lines = said.splitlines()
        self.assertEqual(lines[0], self.FIRST)
        self.assertIn(f"proof: {RUN}: ", said)
        self.assertEqual(lines[-1], DRY)
        self.assertLeftAsFound(directory, before)
        printed = []
        found = dropper_elevator.run(directory, *self.AT,
                                     out=printed.append)
        self.assertEqual(found["problems"], [])
        rule = DropperElevator(2)
        line = dropper_elevator.use(self.placed(rule), rule, found["result"])
        self.assertIn(line, printed)
        self.assertIn(line, lines)
        self.assertIn("; it crosses the chunk border x=16: ", line)

    def test_five_units_are_tiled_and_a_second_over_them_writes_none(self):
        """``--count 5``, a count of the tiling the game did not run, is
        written at ``tiled, 26.4.1``, saved, accepted and read back at rest.
        A second session over it with ``--y`` the floor it stood on saves
        and writes nothing; one with no ``--y`` stands on its chest and is
        refused, exit 2, nothing written."""
        directory, _ = self.scene()
        code, said, err = self.main(directory, "--at", *map(str, self.AT),
                                    "--count", "5", "--write")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(said.splitlines()[0], self.FIRST.replace(
            "(23, 70, 23)", "(23, 79, 23)"))
        self.assertIn(f"proof: {TILED}: ", said)
        self.assertIn("this count, 5, did not run", said)
        self.assertSaved(directory, said, "dropper-elevator")
        placed = self.placed(DropperElevator(5))
        self.assertStandsAtRest(directory, placed)
        printed = []
        found = dropper_elevator.run(directory, *self.AT, count=5, y=FLOOR,
                                     write=True, name="again",
                                     out=printed.append)
        self.assertEqual(found["problems"], [])
        self.assertTrue(found["saved"])
        result = found["result"]
        self.assertEqual((result.written, result.already, result.removed,
                          result.block_entities, result.entities),
                         (0, len(placed.world_cells()), {}, 0, 0))
        self.assertEqual(len(found["diff"]), 0)
        before = regions(directory)
        code, said, err = self.main(directory, "--at", *map(str, self.AT),
                                    "--count", "5", "--name", "third",
                                    "--write")
        self.assertEqual(code, 2)
        first = said.splitlines()[0]
        self.assertTrue(first.startswith(
            "dropper elevator at ((10, 79, 16), "), first)
        self.assertTrue(err.startswith("error: machine 'third' "), err)
        # Refused for the lift standing there: the second lift's bottom
        # dropper would stand on the first one's chest, which then opens
        # for nobody.
        self.assertIn("would leave a block the game will not keep or "
                      "nobody can open: (20, 79, 20): minecraft:chest", err)
        self.assertIn("a chest will not open under minecraft:dropper", err)
        self.assertTrue(err.endswith("Nothing was written\n"), err)
        after = regions(directory)
        self.assertEqual(sorted(after), sorted(before))
        for name in after:
            self.assertTrue(after[name] == before[name], name)
        self.assertFalse(os.path.exists(os.path.join(
            directory, "worksites", "third")))
        self.assertStandsAtRest(directory, placed)

    def test_a_seamed_site_is_refused_for_the_seam(self):
        """At (20, 1), in the scene widened north so that every chunk round
        the lever is there, the writer's refusal is the seam's: exit 2,
        naming the shifts, nothing written."""
        directory = self.widened()
        placed = self.placed(DropperElevator(2), at=self.SEAMED)
        self.assertSeamRefused(directory, placed, self.SEAMED)

    def test_twenty_one_units_are_refused_in_the_rules_words(self):
        try:
            DropperElevator(21)
        except Exception as exc:   # the rule's own words
            words = str(exc)
        else:
            self.fail("DropperElevator(21) was not refused")
        self.assertIn("21", words)
        self.assertRefusedInTheRulesWords(words, "--count", "21")


class PistonHarvesterExampleTests(_SessionCase, MachineSceneCase):
    """``examples/piston_harvester.py``: its first plant's soul sand in the
    column (8, 8), from (6, 64, 7) to (10, 67, 8 + count)."""

    example = piston_harvester
    LABEL = "piston harvester"
    AT = (8, 8)
    #: A seamed site.
    SEAMED = (8, -1)

    #: What a session of six plants says first at :data:`AT`.
    FIRST = ("piston harvester at ((6, 64, 7), (10, 67, 14)), facing south, "
             "on minecraft:stone: hash class 13")

    def test_its_session_is_the_lamp_switchs(self):
        """``run`` is one call of ``lay``: a function making the rule of
        its arguments, its label, its doorstep for the count asked, every
        other argument handed on, and ``then`` making ``use``'s line of the
        placed circuit; the CLI's defaults make a row of six plants of
        nether wart on stone, and its default ``--name`` is
        ``piston-harvester``."""
        self.assertIs(piston_harvester.lay, lamp_switch.lay)
        self.assertIs(piston_harvester.exit_status, lamp_switch.exit_status)
        for count in (1, 6, 14):
            self.assertEqual(piston_harvester.doorstep(count),
                             (-3, -1, count))
        calls = []

        def recorded(world, rule, x, z, **keywords):
            calls.append((world, rule, x, z, keywords))
            return {"problems": []}

        with mock.patch.object(piston_harvester, "lay", recorded):
            found = piston_harvester.run(
                "a world", 3, 4, y=70, facing="north", mirrored=True,
                count=2, casing=BRICKS, crop="nether_wart", write=True,
                name="n2", dimension="minecraft:the_nether", out=print)
            default = self.main("a world", "--at", "3", "4")
            given = self.main("a world", "--at", "5", "6", "--y", "70",
                              "--facing", "north", "--mirrored",
                              "--count", "2", "--casing", BRICKS,
                              "--crop", WART, "--write", "--name", "n")
        self.assertEqual(found, {"problems": []})
        self.assertEqual((default, given), ((0, "", ""), (0, "", "")))
        (world, rule, x, z, keywords), (_, cli_default, _, _, defaults), \
            (cli_world, cli_rule, cli_x, cli_z, cli) = calls
        self.assertEqual((world, x, z), ("a world", 3, 4))
        self.assertTrue(callable(rule))
        self.assertNotIsInstance(rule, PistonHarvester)
        made = rule()
        self.assertEqual(made, PistonHarvester(2, casing=BRICKS))
        then = keywords.pop("then")
        self.assertEqual(keywords, {
            "label": "piston harvester", "doorstep": (-3, -1, 2), "y": 70,
            "facing": "north", "mirrored": True, "write": True, "name": "n2",
            "dimension": "minecraft:the_nether", "out": print})
        self.assertEqual(cli_default(), PistonHarvester(6, casing=STONE))
        self.assertEqual(defaults["doorstep"], (-3, -1, 6))
        self.assertEqual(defaults["name"], "piston-harvester")
        self.assertEqual((cli_world, cli_x, cli_z), ("a world", 5, 6))
        self.assertEqual(cli_rule(), PistonHarvester(2, casing=BRICKS))
        cli.pop("then")
        self.assertEqual(cli.pop("out"), print)
        self.assertEqual(cli, {
            "label": "piston harvester", "doorstep": (-3, -1, 2), "y": 70,
            "facing": "north", "mirrored": True, "write": True, "name": "n",
            "dimension": None})
        placed = made.turned(Frame((3, 70, 4), "north", mirrored=True))
        self.assertEqual(then(placed), piston_harvester.use(placed, made))

    def test_its_use_line(self):
        """At (8, 8) on the scene's floor, facing south: the line names the
        plants, the lever, the chest, its stand and the gutter's wall by
        their world cells; says the row is planted ripe, to pull the lever
        and push it back, to take the wart from the chest, to replant by
        hand on the soul sand from the gutter side, and that laying it
        again with ``--y`` one under the box replants what was cut and
        keeps what is growing; then the rule's own words, less the two
        lines it has said."""
        rule = PistonHarvester(6)
        placed = self.placed(rule)
        line = piston_harvester.use(placed, rule)
        self.assertEqual(line, (
            "the plants stand at (8, 65, 8)..(8, 65, 13), on soul sand under "
            "glowstone, planted ripe; the lever stands at (10, 67, 14), "
            "three blocks up at the row's end, with nothing to stand on "
            "beside it: reach it from the ground beside the chest -- its "
            "port, harvest, is walked=False, so the writer names the walk to "
            "it not judged; pull it, push it back, and take the wart from "
            "the chest at (7, 64, 14), standing at (6, 64, 14); a cut leaves "
            "each plant's cell empty: replant by hand on the soul sand from "
            "the gutter side, breaking the gutter's glass wall beside them, "
            "at (6, 65, 8)..(6, 65, 13), planting through the gutter and "
            "putting the glass back, or lay the row again with --y 63, one "
            "under the low corner of the box the first line printed, which "
            "replants what was cut and keeps what is growing. "
            + piston_harvester.described(rule)))
        port = placed.world_ports()["harvest"]
        self.assertEqual((port.cell, port.stand, port.walked),
                         ((10, 67, 14), None, False))
        self.assertEqual(placed.box()[0][1] - 1, FLOOR)
        self.assertEqual(str(placed.world_cell((-2, 1, 0))), "(6, 65, 8)")
        said = piston_harvester.described(rule)
        lines = rule.describe().splitlines()
        self.assertEqual([one for one in lines if one not in said],
                         [one for one in lines
                          if one.startswith(piston_harvester._NOT_SAID)])
        self.assertEqual(len([one for one in lines if one not in said]), 2)
        single = PistonHarvester(1)
        one = piston_harvester.use(self.placed(single), single)
        self.assertTrue(one.startswith(
            "the plant stands at (8, 65, 8), on soul sand"), one)
        self.assertIn("breaking the gutter's glass wall beside it, at "
                      "(6, 65, 8), ", one)

    def test_its_site_here_is_interior_at_every_count(self):
        """(8, 8) stands the row on an interior site, hash class 13, at
        every count it lays; (8, -1) is seamed at six plants and three."""
        for count in range(1, PistonHarvester.MOST + 1):
            with self.subTest(count=count):
                self.assertEqual(_site(self.placed(PistonHarvester(count))),
                                 13)
        for count in (3, 6):
            self.assertIsNone(_site(self.placed(PistonHarvester(count),
                                                at=self.SEAMED)))

    def test_a_dry_run_of_six_is_tiled_and_three_run(self):
        """The default row, six plants, a count of the tiling the game did
        not run, is ``tiled, 26.4.1``; three plants ``run, 26.4.1``: each its
        first line, its ``use`` line, the dry run's last line, and the
        world's files byte for byte."""
        directory, _ = self.scene()
        before = regions(directory)
        for count, proof in ((6, TILED), (3, RUN)):
            with self.subTest(count=count):
                code, said, err = self.main(directory, "--at",
                                            *map(str, self.AT), "--count",
                                            str(count))
                self.assertEqual((code, err), (0, ""))
                lines = said.splitlines()
                self.assertEqual(lines[0], self.FIRST.replace(
                    "(10, 67, 14)", f"(10, 67, {8 + count})"))
                self.assertIn(f"proof: {proof}: ", said)
                if proof == TILED:
                    self.assertIn("this count, 6, did not run", said)
                rule = PistonHarvester(count)
                self.assertIn(piston_harvester.use(self.placed(rule), rule),
                              lines)
                self.assertEqual(lines[-1], DRY)
                self.assertLeftAsFound(directory, before)

    def test_fifteen_plants_are_refused_in_the_rules_words(self):
        try:
            PistonHarvester(15)
        except Exception as exc:   # the rule's own words
            words = str(exc)
        else:
            self.fail("PistonHarvester(15) was not refused")
        self.assertIn("lays 14 plants at most, not 15", words)
        self.assertRefusedInTheRulesWords(words, "--count", "15")

    def test_a_farmland_crop_is_refused_in_the_rules_words(self):
        for crop in ("minecraft:wheat", "carrots"):
            try:
                PistonHarvester(6, crop=crop)
            except Exception as exc:   # the rule's own words
                words = str(exc)
            else:
                self.fail(f"PistonHarvester(crop={crop!r}) was not refused")
            self.assertIn("stands on farmland", words)
            self.assertRefusedInTheRulesWords(words, "--crop", crop)

    def test_a_seamed_site_is_refused_for_the_seam(self):
        """At (8, -1), six plants and three: the writer's refusal for the
        seam, exit 2, naming the shifts, nothing written."""
        directory, _ = self.scene()
        for count in (6, 3):
            with self.subTest(count=count):
                placed = self.placed(PistonHarvester(count), at=self.SEAMED)
                self.assertSeamRefused(directory, placed, self.SEAMED,
                                       "--count", str(count))

    def test_laid_again_it_replants_the_cut_and_keeps_the_young(self):
        """``--write`` of six: ``tiled, 26.4.1``, saved, accepted, read back
        at rest, every plant ripe. Then one plant cut and one young, a
        session over itself under another name with ``--y`` the floor the
        first stood on: saved and accepted, one block written -- the cut
        plant, ripe -- the young one left as it stands, at its age, and
        every other cell already standing. And one with no ``--y`` stands
        on the row's top and is refused, exit 2, nothing written."""
        directory, _ = self.scene()
        code, said, err = self.main(directory, "--at", *map(str, self.AT),
                                    "--write")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(said.splitlines()[0], self.FIRST)
        self.assertIn(f"proof: {TILED}: ", said)
        self.assertSaved(directory, said, "piston-harvester")
        rule = PistonHarvester(6)
        placed = self.placed(rule)
        self.assertStandsAtRest(directory, placed)
        cut, young = (placed.world_cell(plant) for plant in rule.plants[:2])
        save = MinecraftSave.load(directory)
        for plant in rule.plants:
            self.assertEqual(str(save.get_block(*placed.world_cell(plant))),
                             f"{WART}[age=3]")
        save.set_block(*cut, "minecraft:air")
        save.set_block(*young, f"{WART}[age=1]")
        save.save()
        code, said, err = self.main(directory, "--at", *map(str, self.AT),
                                    "--y", str(FLOOR), "--name",
                                    "piston-harvester-again", "--write")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(said.splitlines()[0], self.FIRST)
        self.assertIn(f": 1 written, {len(placed.world_cells()) - 1} "
                      f"already standing, 0 cleared", said)
        self.assertNotIn("grown, left as they stand", said)
        self.assertIn("the session changed 1 blocks", said)
        self.assertSaved(directory, said, "piston-harvester-again")
        back = MinecraftSave.load(directory)
        self.assertEqual((str(back.get_block(*cut)),
                          str(back.get_block(*young))),
                         (f"{WART}[age=3]", f"{WART}[age=1]"))
        self.assertEqual(placed.verify(back), [])
        before = regions(directory)
        code, said, err = self.main(directory, "--at", *map(str, self.AT),
                                    "--name", "third", "--write")
        self.assertEqual(code, 2)
        self.assertNotEqual(said.splitlines()[0], self.FIRST)
        self.assertTrue(err.startswith("error: machine 'third' "), err)
        # Refused for the row standing there: its cells are the first
        # row's, the lever's line of dust among them.
        self.assertIn("cannot be written: 6 cells are taken, first: "
                      "(9, 67, 8) holds minecraft:redstone_wire", err)
        self.assertIn("pass overwrite=True to write over it", err)
        self.assertTrue(err.endswith("Nothing was written\n"), err)
        after = regions(directory)
        self.assertEqual(sorted(after), sorted(before))
        for name in after:
            self.assertTrue(after[name] == before[name], name)
        self.assertFalse(os.path.exists(os.path.join(
            directory, "worksites", "third")))


if __name__ == "__main__":
    unittest.main()
