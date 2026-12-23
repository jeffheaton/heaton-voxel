"""Tests for the two examples that lay the later track's group 12, streams
and bubble lifts: ``examples/item_stream.py`` and
``examples/bubble_lift.py``.

Each is one call of ``examples/lamp_switch.py``'s ``lay``, so the worksite,
the protected ring, the name guards, the take-out and the exit status are
that example's and held there; what is held here is what each adds -- the
rule it makes and the arguments it hands on, its first line where it adds
to it and its line after the result, written out literally where it names
world cells and read from the rule's own ``describe()`` where it says the
rest -- and that each session, over ``tests/machine_scene.py``'s 5136
stone scene, reads the shipped verdict table as the writer does, nothing
patched. Neither holds dust or a piston, so a verdict of either covers
every site; both stand at (8, 8), the stream's box at hash class 14 and the
lift's at 13.

The stream (:class:`ItemStreamExampleTests`):

* its session is the lamp switch's, its doorstep the chest's stand, its
  default count 3 and name ``item-stream``, stone written at the writer's
  default proof and any other bed at ``proof="static"``; it offers no
  ``--proof``;
* a dry run of three units is ``run, 26.4.1`` and leaves the world's files
  byte for byte; its line names the inlet by world cell and its height
  over the ground, that it is fed from above, the chest and its stand, and
  the ``--y`` a second session names, one under the box's low corner;
* four units are ``tiled, 26.4.1``; a bed of andesite is ``static, 26.4.1``,
  its first line saying so;
* a second session over a stream with ``--y`` its floor writes nothing;
  one with no ``--y`` stands in the water over its hopper and is refused,
  exit 2, nothing written; facing south and west;
* on andesite its line claims no tick of the game's as this stream's;
* 0 and 17 units are the rule's refusals, exit 2, nothing written.

The lift (:class:`BubbleLiftExampleTests`):

* its session is the lamp switch's, the rule handed to ``lay`` with a
  casing of None, no doorstep, its default rise 3 and name
  ``bubble-lift``; it offers no ``--proof``;
* a dry run of rise 3 is ``run, 26.4.1``; its line names the sill, where to
  stand to throw and which way to face, turned with the lift, that an item
  left on the sill may stay there, to be thrown again, the chest and the floor it serves, and
  the ``--y`` a second session names;
* rise 6 is ``tiled, 26.4.1``;
* a second session over a lift with ``--y`` its floor writes nothing; one
  with no ``--y`` stands on its ceiling and is refused for the throw stand
  in the air, exit 2, nothing written; facing south and east;
* leaves before the sill are taken out of its way, never refused;
* rises 2 and 49 are the rule's refusals.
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

import bubble_lift  # noqa: E402
import item_stream  # noqa: E402
import lamp_switch  # noqa: E402

from heaton_voxel.craft.build.machines.bubbles import (  # noqa: E402
    BubbleLift)
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    site_class)
from heaton_voxel.craft.build.machines.streams import (  # noqa: E402
    ItemStream)
from heaton_voxel.craft.geometry import OPPOSITE, Frame  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase, regions  # noqa: E402

STONE = "minecraft:stone"
ANDESITE = "minecraft:andesite"

#: What the shipped table says of a session at a count the game ran, at a
#: count of a tiling it did not, and of a layout it did not run.
RUN = "run, 26.4.1"
TILED = "tiled, 26.4.1"
STATIC = "static, 26.4.1"

#: What a dry run says last.
DRY = "dry run: nothing was saved"

#: How a session's first line ends for a machine holding no dust and no
#: piston.
ANY_SITE = ("; it holds no dust and no piston, so a verdict of it covers "
            "every site")

#: A chunk border as the writer names one, for the lines' own tests.
BORDER = (lamp_switch.BORDER + "x=16 in its water: the game's test server "
          "force-loads chunks, and an item stops where a chunk nobody is "
          "near does not tick entities, so a ride across it is not judged")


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
    #: The column ``--at`` names.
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

    def assertLeftAsFound(self, directory, before, *, worksites=False):
        """Every region file and entity file the bytes it held, and -- where
        not ``worksites``, a world that held none before -- no worksite
        left in the world."""
        after = regions(directory)
        self.assertEqual(sorted(after), sorted(before))
        for name in after:
            self.assertTrue(after[name] == before[name], name)
        self.assertEqual(sorted(after.entities), sorted(before.entities))
        for name in after.entities:
            self.assertTrue(after.entities[name] == before.entities[name],
                            name)
        if not worksites:
            self.assertFalse(os.path.exists(os.path.join(directory,
                                                         "worksites")),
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

    def assertDryRun(self, argv, first, proof):
        """A dry run of ``argv`` after the world and ``--at``: exit 0, the
        first line ``first``, the proof ``proof``, the dry run's last line,
        and the world's files byte for byte. Returns what it said."""
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.main(directory, "--at", *map(str, self.AT),
                                    *argv)
        self.assertEqual((code, err), (0, ""), said)
        lines = said.splitlines()
        self.assertEqual(lines[0], first)
        self.assertIn(f"proof: {proof}: ", said)
        self.assertEqual(lines[-1], DRY)
        self.assertLeftAsFound(directory, before)
        return said

    def assertRerun(self, argv, *, floor, rule, refusal, facing="south"):
        """Written with ``argv`` facing ``facing``, saved, accepted and read
        back at rest; a second session over it with ``--y`` the floor it
        stood on saves and writes nothing; one with no ``--y`` is refused,
        exit 2, its error beginning ``refusal``, nothing written and no
        worksite of its name left."""
        directory, _ = self.scene()
        at = tuple(map(str, self.AT))
        argv = (*argv, "--facing", facing)
        name = self.LABEL.replace(" ", "-")
        code, said, err = self.main(directory, "--at", *at, *argv,
                                    "--write")
        self.assertEqual((code, err), (0, ""), said)
        self.assertSaved(directory, said, name)
        placed = self.placed(rule, frame=Frame((self.AT[0], FLOOR,
                                                self.AT[1]), facing))
        self.assertStandsAtRest(directory, placed)
        before = regions(directory)
        code, said, err = self.main(directory, "--at", *at, *argv,
                                    "--y", str(floor), "--name", "again",
                                    "--write")
        self.assertEqual((code, err), (0, ""), said)
        self.assertIn(f"machine 'again' at {placed.box()[0]}.."
                      f"{placed.box()[1]}, facing {facing}: 0 written, "
                      f"{len(placed.world_cells())} already standing, 0 "
                      f"cleared", said)
        self.assertIn("the session changed 0 blocks", said)
        self.assertSaved(directory, said, "again")
        self.assertLeftAsFound(directory, before, worksites=True)
        before = regions(directory)
        code, said, err = self.main(directory, "--at", *at, *argv,
                                    "--name", "third", "--write")
        self.assertEqual(code, 2)
        self.assertTrue(err.startswith(f"error: {refusal}"), err)
        self.assertLeftAsFound(directory, before, worksites=True)
        self.assertFalse(os.path.exists(os.path.join(
            directory, "worksites", "third")))
        self.assertStandsAtRest(directory, placed)

    def test_it_offers_no_static_proof(self):
        """No example takes ``--proof``: a machine below what the game has
        run is the writer's refusal or the example's own choice, never an
        option."""
        code, said, err = self.main("a world", "--at", "8", "8", "--proof",
                                    "static")
        self.assertEqual((code, said), (2, ""))
        self.assertIn("unrecognized arguments: --proof static", err)


class ItemStreamExampleTests(_SessionCase, MachineSceneCase):
    """``examples/item_stream.py``: its hopper in the column (8, 8), from
    (7, 64, 7) to (7 count + 9, count + 66, 9)."""

    example = item_stream
    LABEL = "item stream"

    #: What a session of three units says first at :data:`AT`.
    FIRST = ("item stream at ((7, 64, 7), (30, 69, 9)), facing south, on "
             "minecraft:stone: hash class 14" + ANY_SITE)

    def test_its_session_is_the_lamp_switchs(self):
        """``run`` is one call of ``lay``: a function making the rule of
        its arguments, its label, the chest's stand for its doorstep, every
        other argument handed on, a first line said through ``out``, and
        ``then_result`` making ``use``'s line of the placed stream and the
        writer's result; a stream on stone at the writer's default proof
        and one on another bed at ``proof="static"``; the CLI's defaults
        make a stream of three units on stone, and its default ``--name``
        is ``item-stream``."""
        self.assertIs(item_stream.lay, lamp_switch.lay)
        self.assertIs(item_stream.exit_status, lamp_switch.exit_status)
        self.assertEqual(item_stream.DOORSTEP, (0, -1, 2))
        self.assertEqual(item_stream.DOORSTEP, ItemStream.STAND)
        calls = []

        def recorded(world, rule, x, z, **keywords):
            calls.append((world, rule, x, z, keywords))
            return {"problems": []}

        printed = []
        with mock.patch.object(item_stream, "lay", recorded):
            found = item_stream.run(
                "a world", 3, 4, y=70, facing="north", count=2,
                casing=ANDESITE, write=True, name="n2",
                dimension="minecraft:the_nether", out=printed.append)
            default = self.main("a world", "--at", "3", "4")
            given = self.main("a world", "--at", "5", "6", "--y", "70",
                              "--facing", "west", "--count", "5",
                              "--write", "--name", "n")
        self.assertEqual(found, {"problems": []})
        self.assertEqual((default, given), ((0, "", ""), (0, "", "")))
        (world, rule, x, z, keywords), (_, cli_default, _, _, defaults), \
            (cli_world, cli_rule, cli_x, cli_z, cli) = calls
        self.assertEqual((world, x, z), ("a world", 3, 4))
        self.assertTrue(callable(rule))
        made = rule()
        self.assertEqual(made, ItemStream(2, casing=ANDESITE))
        then = keywords.pop("then_result")
        out = keywords.pop("out")
        self.assertEqual(keywords, {
            "label": "item stream", "doorstep": (0, -1, 2), "y": 70,
            "facing": "north", "mirrored": False, "write": True,
            "name": "n2", "dimension": "minecraft:the_nether",
            "proof": "static"})
        # The first line said through out carries the static words, once.
        out("first")
        out("second")
        self.assertEqual(printed, ["first; " + item_stream.STATIC, "second"])
        self.assertEqual(cli_default(), ItemStream(3, casing=STONE))
        self.assertEqual(defaults["name"], "item-stream")
        self.assertNotIn("proof", defaults)
        self.assertNotIn("then", defaults)
        self.assertEqual((cli_world, cli_x, cli_z), ("a world", 5, 6))
        self.assertEqual(cli_rule(), ItemStream(5, casing=STONE))
        self.assertNotIn("proof", cli)
        self.assertEqual((cli["y"], cli["facing"], cli["write"], cli["name"],
                          cli["dimension"]), (70, "west", True, "n", None))
        placed = made.turned(Frame((3, 70, 4), "north"))
        result = mock.Mock(unjudged=[])
        self.assertEqual(then(placed, result),
                         item_stream.use(placed, made, result))
        self.assertTrue(item_stream.sample(ItemStream(16)))
        self.assertFalse(item_stream.sample(ItemStream(1, casing=ANDESITE)))

    def test_its_line_names_the_inlet_and_the_chest(self):
        """At (8, 8) on the scene's floor, facing south, three units: the
        line names the inlet by its world cell, 5 blocks over the ground,
        over the top row's first flow beside the lidded source; that it is
        fed from above; the chest and its stand; the ride in the game's own
        ticks; the ``--y`` a second session names, one under the box's low
        corner. Then each chunk border the result names, and the rule's own
        words, less the two lines it has said."""
        rule = ItemStream(3)
        placed = self.placed(rule)
        result = mock.Mock(unjudged=["something else", BORDER])
        line = item_stream.use(placed, rule, result)
        said = item_stream.described(rule)
        self.assertEqual(line, (
            "the inlet is the open cell at (28, 69, 8), 5 blocks over the "
            "ground, over the top row's first flow at (28, 68, 8) beside the "
            "lidded source at (29, 68, 8); the stream is fed from above -- "
            "drop items into the open channel there, from a dropper or a "
            "floor at the inlet's level, or from over the channel; a hopper "
            "beside it feeds nothing, since a hopper passes items only into "
            "a container; nothing thrown from the ground clears its walls -- "
            "and they ride the water down into the chest at (8, 64, 9), opened "
            "standing on (8, 63, 10), the first item 69 ticks after the drop "
            "and all 64 of a stack in 573 ticks, about 29 seconds; a second "
            "session over this stream names --y 63, one under the low corner "
            "of the box the first line printed, since once it stands the "
            "ground here is the water over its hopper; " + BORDER + ". "
            + said))
        self.assertEqual(placed.box()[0][1] - 1, FLOOR)
        lines = rule.describe().splitlines()
        self.assertEqual([one for one in lines if one not in said],
                         [one for one in lines
                          if one.startswith(("An item stream of",
                                             "It is fed from above"))])
        self.assertEqual(len(lines) - 2,
                         len([one for one in lines if one in said]))
        alone = item_stream.use(placed, rule, mock.Mock(unjudged=[]))
        self.assertTrue(alone.endswith("the water over its hopper. " + said))

    def test_its_line_past_the_counts_the_game_ran_is_a_bound(self):
        """At four units the ride is the rule's bound, no measure."""
        rule = ItemStream(4)
        line = item_stream.use(self.placed(rule), rule,
                               mock.Mock(unjudged=[]))
        self.assertIn("6 blocks over the ground", line)
        self.assertIn("the first item within 100 ticks of the drop, a bound "
                      "and no measure, and each next one 8 ticks behind it",
                      line)

    def test_its_line_in_another_frame(self):
        """Turned west, at one unit and at sixteen, the line names each
        cell it speaks of by its world cell, the inlet ``count + 2`` over
        the ground, and the floor a second session names."""
        for count in (1, 16):
            rule = ItemStream(count)
            placed = rule.turned(Frame((30, FLOOR, 30), "west"))
            with self.subTest(count=count):
                line = item_stream.use(placed, rule, mock.Mock(unjudged=[]))
                for local in (rule.inlet, rule.first_flow, rule.source,
                              rule.CHEST, rule.STAND):
                    self.assertIn(str(placed.world_cell(local)), line)
                self.assertIn(f", {count + 2} blocks over the ground, ",
                              line)
                self.assertIn(f"names --y {FLOOR}, one under the low corner",
                              line)

    def test_its_site_here(self):
        """(8, 8) stands the stream at hash class 14 at three and four
        units, a class a verdict covers since it holds no dust."""
        for count in (3, 4):
            with self.subTest(count=count):
                self.assertEqual(_site(self.placed(ItemStream(count))), 14)

    def test_a_dry_run_of_three_is_run_and_leaves_the_world(self):
        said = self.assertDryRun((), self.FIRST, RUN)
        rule = ItemStream(3)
        printed = []
        directory, _ = self.scene()
        found = item_stream.run(directory, *self.AT, out=printed.append)
        self.assertEqual(found["problems"], [])
        line = item_stream.use(self.placed(rule), rule, found["result"])
        self.assertIn(line, printed)
        self.assertIn(line, said.splitlines())
        self.assertIn("; it crosses the chunk border x=16 in its water: ",
                      line)

    def test_four_units_are_tiled(self):
        self.assertDryRun(("--count", "4"), self.FIRST.replace(
            "(30, 69, 9)", "(37, 70, 9)"), TILED)

    def test_another_bed_is_static_and_says_so_first(self):
        """A bed of andesite is a layout the game has not run: written at
        ``proof="static"``, the first line saying so."""
        first = (self.FIRST.replace(STONE, ANDESITE) + "; "
                 + item_stream.STATIC)
        said = self.assertDryRun(("--casing", ANDESITE), first, STATIC)
        self.assertIn("proof: static, 26.4.1: nothing here has run this "
                      "layout in the game", said)

    def test_a_second_session_with_y_writes_nothing(self):
        """Written at three units; a second session with ``--y 63`` writes
        nothing; one with no ``--y`` reads the ground in the water over the
        hopper, three over the floor, and is refused for the chest's stand
        in the air, exit 2, nothing written."""
        self.assertRerun((), floor=FLOOR, rule=ItemStream(3), refusal=(
            "there is nothing to stand on at (8, 66, 10)"))

    def test_a_second_session_facing_west(self):
        """The same, turned west: the rerun with ``--y`` writes nothing, and
        one with no ``--y`` reads the ground in the water over the hopper
        and is refused for the chest's stand in the air."""
        stand = ItemStream(3).turned(Frame((self.AT[0], FLOOR + 3,
                                            self.AT[1]), "west")
                                     ).world_cell(ItemStream.STAND)
        self.assertRerun((), floor=FLOOR, rule=ItemStream(3), refusal=(
            f"there is nothing to stand on at {stand}"), facing="west")

    def test_its_line_on_another_bed_claims_no_measure(self):
        """On andesite, a bed the game never ran, the line claims no tick
        of the game's for this stream: it says the ride is not judged, and
        the stone stream's ticks only as the stone stream's; the rule's own
        line of the stone stream's ticks, which says them as stone's
        measure and no measure of this bed, is kept, and at a count the
        game did not run its line of a bound is left out."""
        rule = ItemStream(3, casing=ANDESITE)
        line = item_stream.use(self.placed(rule), rule,
                               mock.Mock(unjudged=[]))
        self.assertIn(
            "how long the ride takes is not judged on a bed of "
            "minecraft:andesite, which the game was never given: its "
            "verdicts are of the stream on minecraft:stone alone, where at "
            "this count it gave the first item 69 ticks after the drop and "
            "all 64 of a stack in 573", line)
        self.assertNotIn("The game gave", line)
        self.assertNotIn("seconds", line)
        # On another bed the rule's line of the game's ticks begins "The
        # game was asked the stone stream" and says them as stone's measure
        # and no measure of this bed, which the example keeps (API.md, "The
        # examples": the line ends with describe()).
        said = item_stream.described(rule)
        self.assertIn(
            "The game was asked the stone stream of 3 units and gave the "
            "first item in the chest 69 ticks after it was dropped and each "
            "next one 8 ticks behind it, 64 by 573; on minecraft:andesite "
            "the game has not run it, so that is stone's measure and no "
            "measure of this bed.", said)
        self.assertTrue(line.endswith(said))
        kept = [one for one in rule.describe().splitlines()
                if not one.startswith(("An item stream of",
                                       "It is fed from above"))]
        self.assertEqual(said, " ".join(kept))
        # At a tiled count on andesite there is no measure to name, and no
        # bound is said as this stream's either: the rule's line of a bound
        # is left out.
        rule = ItemStream(5, casing=ANDESITE)
        line = item_stream.use(self.placed(rule), rule,
                               mock.Mock(unjudged=[]))
        self.assertIn("is not judged on a bed of minecraft:andesite", line)
        self.assertNotIn("ticks of the drop", line)
        self.assertNotIn("The game was asked", line)
        self.assertNotIn("a bound and no measure", line)
        kept = [one for one in rule.describe().splitlines()
                if not one.startswith(("An item stream of",
                                       "It is fed from above",
                                       "The game was asked"))]
        self.assertEqual(item_stream.described(rule), " ".join(kept))

    def test_counts_out_of_range_are_refused_in_the_rules_words(self):
        for count in (0, 17):
            try:
                ItemStream(count)
            except Exception as exc:   # the rule's own words
                words = str(exc)
            else:
                self.fail(f"ItemStream({count}) was not refused")
            with self.subTest(count=count):
                self.assertIn(str(count), words)
                self.assertRefusedInTheRulesWords(words, "--count",
                                                  str(count))

    def test_a_bed_the_rule_refuses_is_refused_in_its_words(self):
        try:
            ItemStream(3, casing="minecraft:soul_sand")
        except Exception as exc:
            words = str(exc)
        else:
            self.fail("a soul sand bed was not refused")
        self.assertRefusedInTheRulesWords(words, "--casing",
                                          "minecraft:soul_sand")


class BubbleLiftExampleTests(_SessionCase, MachineSceneCase):
    """``examples/bubble_lift.py``: its shaft in the column (8, 8), from
    (6, 64, 6) to (10, rise + 66, 9)."""

    example = bubble_lift
    LABEL = "bubble lift"

    #: What a session of rise 3 says first at :data:`AT`: no casing.
    FIRST = ("bubble lift at ((6, 64, 6), (10, 69, 9)), facing south: hash "
             "class 13" + ANY_SITE)

    def test_its_session_is_the_lamp_switchs(self):
        """``run`` is one call of ``lay``: a function making the rule of
        its arguments, handed on as :class:`bubble_lift.Laid` with a casing
        of None, its label, no doorstep, every other argument handed on,
        and ``then_result`` making ``use``'s line; the CLI's defaults make
        a lift of rise 3, and its default ``--name`` is ``bubble-lift``."""
        self.assertIs(bubble_lift.lay, lamp_switch.lay)
        self.assertIs(bubble_lift.exit_status, lamp_switch.exit_status)
        calls = []

        def recorded(world, rule, x, z, **keywords):
            calls.append((world, rule, x, z, keywords))
            return {"problems": []}

        with mock.patch.object(bubble_lift, "lay", recorded):
            found = bubble_lift.run(
                "a world", 3, 4, y=70, facing="north", rise=5, write=True,
                name="n2", dimension="minecraft:the_nether", out=print)
            default = self.main("a world", "--at", "3", "4")
            given = self.main("a world", "--at", "5", "6", "--y", "70",
                              "--facing", "east", "--rise", "9", "--write",
                              "--name", "n")
        self.assertEqual(found, {"problems": []})
        self.assertEqual((default, given), ((0, "", ""), (0, "", "")))
        (world, rule, x, z, keywords), (_, cli_default, _, _, defaults), \
            (cli_world, cli_rule, cli_x, cli_z, cli) = calls
        self.assertEqual((world, x, z), ("a world", 3, 4))
        made = rule()
        self.assertIsInstance(made, bubble_lift.Laid)
        self.assertIsNone(made.casing)
        self.assertEqual(made.rule, BubbleLift(5))
        frame = Frame((3, 70, 4), "north")
        self.assertEqual(made.turned(frame), BubbleLift(5).turned(frame))
        self.assertTrue(callable(keywords.pop("then_result")))
        self.assertEqual(keywords, {
            "label": "bubble lift", "y": 70, "facing": "north",
            "mirrored": False, "write": True, "name": "n2",
            "dimension": "minecraft:the_nether", "out": print})
        self.assertEqual(cli_default().rule, BubbleLift(3))
        self.assertEqual(defaults["name"], "bubble-lift")
        self.assertNotIn("doorstep", defaults)
        self.assertNotIn("proof", defaults)
        self.assertEqual((cli_world, cli_x, cli_z), ("a world", 5, 6))
        self.assertEqual(cli_rule().rule, BubbleLift(9))
        self.assertEqual((cli["y"], cli["facing"], cli["write"], cli["name"],
                          cli["dimension"]), (70, "east", True, "n", None))

    def test_its_line_names_the_sill_the_stand_and_the_chest(self):
        """At (8, 8) on the scene's floor, facing south, rise 3: the line
        names the sill and the foot by world cells, the floor block to
        stand on and the way to face, that an item left on the sill may
        stay there, to be thrown again, the chest and the floor it serves 3 blocks up, the
        ride in the game's own ticks, and the ``--y`` a second session
        names. Then each chunk border, and the rule's own words less the
        four lines it has said."""
        rule = BubbleLift(3)
        placed = self.placed(rule)
        result = mock.Mock(unjudged=["something else", BORDER])
        line = bubble_lift.use(placed, rule, result)
        said = bubble_lift.described(rule)
        self.assertEqual(line, (
            "the sill is the iron trapdoor at (8, 65, 7), one block over the "
            "ground at the foot of the shaft at (8, 65, 8): stand on (8, 63, "
            "6), before the sill, face south toward it and throw a stack "
            "level or a little up, and it goes in over the sill -- nothing "
            "dropped at your feet reaches it; an item left lying on the sill "
            "may stay there: pick it up and throw it again; the stack comes up 3 blocks into "
            "the chest at (9, 67, 9), beside the top of the shaft, which "
            "serves the floor whose blocks are at y 66, 3 blocks over the "
            "ground, and is reached from it and never from below, the first "
            "item 22 ticks after it goes in and all 64 of a stack in 526 "
            "ticks, about 26 seconds; a second session over this lift names "
            "--y 63, one under the low corner of the box the first line "
            "printed, since once it stands the ground here is the lift's "
            "ceiling; " + BORDER + ". " + said))
        lines = rule.describe().splitlines()
        self.assertEqual([one for one in lines if one not in said],
                         [one for one in lines
                          if one.startswith(bubble_lift._NOT_SAID)])
        self.assertEqual(len(lines) - 4,
                         len([one for one in lines if one in said]))
        # The sill, the foot and the stand are the rule's cells.
        parts = {part.at: part.kind for part in rule.circuit().parts}
        self.assertEqual(parts[rule.SILL], "trapdoor")
        self.assertNotIn(rule.BEFORE_SILL, parts)
        self.assertEqual(placed.world_ports()["in"].cell,
                         placed.world_cell(rule.SILL))

    def test_its_line_past_the_rises_the_game_ran_is_a_bound(self):
        rule = BubbleLift(6)
        line = bubble_lift.use(self.placed(rule), rule,
                               mock.Mock(unjudged=[]))
        self.assertIn("the stack comes up 6 blocks into the chest at (9, 70, "
                      "9)", line)
        self.assertIn("serves the floor whose blocks are at y 69, 6 blocks "
                      "over the ground", line)
        self.assertIn("the first item within 28 ticks of going in, a bound "
                      "and no measure", line)

    def test_its_compass_word_turns_in_every_frame(self):
        """In each of the eight frames the thrower faces from the stand
        toward the sill, the opposite of the way the lift's ``in`` port
        meets the outside."""
        rule = BubbleLift(4)
        for facing in ("south", "west", "north", "east"):
            for mirrored in (False, True):
                placed = rule.turned(Frame((30, FLOOR, 30), facing,
                                           mirrored=mirrored))
                face = placed.world_ports()["in"].face
                with self.subTest(facing=facing, mirrored=mirrored):
                    line = bubble_lift.use(placed, rule,
                                           mock.Mock(unjudged=[]))
                    self.assertIn(
                        f"stand on {placed.world_cell(rule.THROW_STAND)}, "
                        f"before the sill, face {OPPOSITE[face]} toward it",
                        line)
                    self.assertIn(str(placed.world_cell(rule.chest)), line)

    def test_its_site_here(self):
        for rise in (3, 6):
            with self.subTest(rise=rise):
                self.assertEqual(_site(self.placed(BubbleLift(rise))), 13)

    def test_a_dry_run_of_rise_three_is_run_and_leaves_the_world(self):
        said = self.assertDryRun((), self.FIRST, RUN)
        rule = BubbleLift(3)
        printed = []
        directory, _ = self.scene()
        found = bubble_lift.run(directory, *self.AT, out=printed.append)
        self.assertEqual(found["problems"], [])
        line = bubble_lift.use(self.placed(rule), rule, found["result"])
        self.assertIn(line, printed)
        self.assertIn(line, said.splitlines())

    def test_rise_six_is_tiled(self):
        self.assertDryRun(("--rise", "6"), self.FIRST.replace(
            "(10, 69, 9)", "(10, 72, 9)"), TILED)

    def test_a_second_session_with_y_writes_nothing(self):
        """Written at rise 3; a second session with ``--y 63`` writes
        nothing; one with no ``--y`` reads the ground on the lift's ceiling
        and plans a second lift on it, whose throw stand is air: refused,
        exit 2, nothing written."""
        self.assertRerun((), floor=FLOOR, rule=BubbleLift(3), refusal=(
            "machine 'third' cannot be used as laid: nobody can stand at "
            "(8, 69, 6), the floor block before the sill at (8, 71, 7), to "
            "throw a stack in"))

    def test_a_second_session_facing_east(self):
        """The same, turned east: the rerun with ``--y`` writes nothing, and
        one with no ``--y`` plans a lift on the first one's ceiling, whose
        throw stand is air: refused."""
        frame = Frame((self.AT[0], FLOOR, self.AT[1]), "east")
        top = BubbleLift(3).turned(frame).box()[1][1]
        second = BubbleLift(3).turned(Frame((self.AT[0], top, self.AT[1]),
                                            "east"))
        self.assertRerun((), floor=FLOOR, rule=BubbleLift(3), refusal=(
            f"machine 'third' cannot be used as laid: nobody can stand at "
            f"{second.world_cell(BubbleLift.THROW_STAND)}"), facing="east")

    def test_cover_before_the_sill_is_taken_and_not_refused(self):
        """Leaves in the cell the lift keeps clear before its sill are cover
        the writer takes out of its way (``dig=True``), so the throw stand
        is judged with them gone: the session writes the lift, and
        :func:`bubble_lift.throwable`, asked of the world with the leaves
        still on the disk, finds the stand by the lift laid over it."""
        directory, save = self.scene()
        rule = BubbleLift(3)
        placed = self.placed(rule)
        before_sill = placed.world_cell(BubbleLift.BEFORE_SILL)
        save.set_block(*before_sill, "minecraft:oak_leaves")
        save.save()
        self.assertIsNone(bubble_lift.throwable(placed, directory, rule))
        code, said, err = self.main(directory, "--at", *map(str, self.AT),
                                    "--y", str(FLOOR), "--write")
        self.assertEqual((code, err), (0, ""), said)
        self.assertIn("taken out of its way", said)
        self.assertSaved(directory, said, "bubble-lift")
        self.assertStandsAtRest(directory, placed)

    def test_a_throw_stand_over_a_hole_is_refused(self):
        """A lift whose floor block before the sill is air is refused,
        whatever else stands, nothing written: the writer walks to nothing
        of a lift, so the session asks it."""
        directory, save = self.scene()
        stand = self.placed(BubbleLift(3)).world_cell(BubbleLift.THROW_STAND)
        save.set_block(*stand, "minecraft:air")
        save.save()
        before = regions(directory)
        code, said, err = self.main(directory, "--at", *map(str, self.AT),
                                    "--y", str(FLOOR), "--write")
        self.assertEqual(code, 2)
        self.assertEqual(said.splitlines()[0], self.FIRST)
        self.assertTrue(err.startswith(
            f"error: machine 'bubble-lift' cannot be used as laid: nobody "
            f"can stand at {stand}"), err)
        self.assertTrue(err.endswith("Nothing was saved\n"), err)
        self.assertLeftAsFound(directory, before)

    def test_rises_out_of_range_are_refused_in_the_rules_words(self):
        for rise in (2, 49):
            try:
                BubbleLift(rise)
            except Exception as exc:   # the rule's own words
                words = str(exc)
            else:
                self.fail(f"BubbleLift({rise}) was not refused")
            with self.subTest(rise=rise):
                self.assertIn(str(rise), words)
                self.assertRefusedInTheRulesWords(words, "--rise", str(rise))


if __name__ == "__main__":
    unittest.main()
