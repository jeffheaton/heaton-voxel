"""Tests for the two examples that lay the later track's group 13, a water
elevator and a field the water harvests: ``examples/bubble_elevator.py``
and ``examples/water_harvest_field.py``.

Each is one call of ``examples/lamp_switch.py``'s ``lay``, so the worksite,
the protected ring, the name guards, the take-out and the exit status are
that example's and held there; what is held here is what each adds -- the
rule it makes and the arguments it hands on, the passage it holds before
anything is saved, the refusals it makes in its own words, and its line
after the result, written out literally where it names world cells and
read from the rule's own ``describe()`` where it says the rest -- and that
each session, over ``tests/machine_scene.py``'s 26.4.1 stone scene, reads
the shipped verdict table as the writer does, nothing patched. Both stand
at (8, 8): the elevator's box at hash class 15, a verdict of it covering
every site since it holds no dust; the field's at 13, an interior class.

The elevator (:class:`BubbleElevatorExampleTests`):

* its session is the lamp switch's, no doorstep, its default rise 3 and
  name ``bubble-elevator``; it offers no ``--proof``;
* a dry run of rise 3 is ``run, 26.4.1`` and leaves the world's files byte
  for byte; rise 8 is ``tiled, 26.4.1``; its line names both foot
  openings, the landing and the way home by world cells, the sneak, the
  landing's missing rail and its drop, each chunk border, and the second
  session's ``--y`` -- the box's low corner -- under another ``--name``;
* a second session with ``--y`` under another name writes nothing; one
  with no ``--y`` reads the ground on the elevator's ceiling and is
  refused in the session's own words, naming ``--y``, exit 2, nothing
  written;
* a passage that does not hold saves nothing, in the walk's words;
* rises 2 and 33 are the rule's refusals.

The field (:class:`WaterHarvestFieldExampleTests`):

* its session is the lamp switch's, the rule handed to ``lay`` in a
  :class:`water_harvest_field.Laid`, its doorstep the rule's, its default
  crop wheat and name ``water-harvest-field``, stone at the writer's
  default proof and another casing at ``proof="static"``; it offers no
  ``--proof``, and a crop it does not name is argparse's refusal;
* dry runs in wheat and potatoes are ``run, 26.4.1``; its line names the
  lever, the chest and the step by world cells, the four throws, the two
  minutes, the bed not to be jumped on or left flooded, the freeze check by
  the biome's name, and the second session;
* a second session with ``--y`` under ``water-harvest-field-again`` over a
  cut field replants it and keeps the chest; one with no ``--y`` is refused
  in words naming ``--y`` and the floor;
* a bed found flooded is refused in the lever's words, never grade's; a
  field whose dispensers hold empty buckets is refused naming a dispenser;
  a site in a biome that freezes is refused by the biome's name; a way in
  that does not hold saves nothing; a seamed site names its shift; every
  refusal exit 2 with nothing written.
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

import bubble_elevator  # noqa: E402
import lamp_switch  # noqa: E402
import water_harvest_field  # noqa: E402

from heaton_voxel.craft.build.machines.fields import (  # noqa: E402
    WaterHarvestField)
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    site_class)
from heaton_voxel.craft.build.machines.shafts import (  # noqa: E402
    BubbleElevator)
from heaton_voxel.craft.build.machines.stock import (  # noqa: E402
    BUCKET, WHEAT)
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.nbt import TagCompound, TagInt, TagString  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase, regions  # noqa: E402

STONE = "minecraft:stone"
ANDESITE = "minecraft:andesite"

#: What the shipped table says of a session the game ran, of a count of a
#: tiling it did not, and of a layout it did not run.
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
          "force-loads chunks, so a ride across it is not judged")


def _site(placed):
    """``scenario.site_class`` of a placed circuit's site."""
    low, high = placed.box(volume=False)
    size = tuple(top - bottom + 1 for bottom, top in zip(low, high))
    return site_class(placed.corner(), size)


def _stack(item: str, count: int) -> TagCompound:
    return TagCompound([("id", TagString(item)), ("count", TagInt(count))])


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

    def placed(self, rule, frame=None):
        return rule.turned(frame or Frame((self.AT[0], FLOOR, self.AT[1]),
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

    def at(self, directory, *argv) -> tuple:
        """:meth:`main` over ``directory`` at :data:`AT`."""
        return self.main(directory, "--at", *map(str, self.AT), *argv)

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
        self.assertEqual({cell: back.get_block(*cell).canonical()
                          for cell in placed.world_cells()},
                         placed.world_cells())

    def assertRefused(self, directory, argv, words, *, said="",
                      worksites=False):
        """``argv`` after the world and ``--at``: exit 2, an error
        beginning ``error: words``, ``said`` the whole of stdout where it
        is a string and its first line where it is a tuple of one, and the
        world as it was, with no worksite of the session's left."""
        before = regions(directory)
        code, out, err = self.at(directory, *argv)
        self.assertEqual(code, 2, out + err)
        self.assertTrue(err.startswith(f"error: {words}"), err)
        if isinstance(said, tuple):
            self.assertEqual(out.splitlines()[0], said[0])
        else:
            self.assertEqual(out, said)
        self.assertLeftAsFound(directory, before, worksites=worksites)
        return err

    def assertRefusedInTheRulesWords(self, words, *argv):
        """``argv`` after the world and ``--at``: exit 2, the rule's own
        ``words`` on stderr, nothing said on stdout, and the world as it
        was, with or without ``--write``."""
        directory, _ = self.scene()
        for write in ((), ("--write",)):
            with self.subTest(argv=argv, write=write):
                err = self.assertRefused(directory, (*argv, *write), words)
                self.assertEqual(err, f"error: {words}\n")

    def assertDryRun(self, argv, first, proof):
        """A dry run of ``argv`` after the world and ``--at``: exit 0, the
        first line ``first``, the proof ``proof``, the dry run's last line,
        and the world's files byte for byte. Returns what it said."""
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.at(directory, *argv)
        self.assertEqual((code, err), (0, ""), said)
        lines = said.splitlines()
        self.assertEqual(lines[0], first)
        self.assertIn(f"proof: {proof}: ", said)
        self.assertEqual(lines[-1], DRY)
        self.assertLeftAsFound(directory, before)
        return said

    def test_it_offers_no_proof(self):
        """No example takes ``--proof``: a machine below what the game has
        run is the writer's refusal or the example's own choice, never an
        option."""
        code, said, err = self.main("a world", "--at", "8", "8", "--proof",
                                    "static")
        self.assertEqual((code, said), (2, ""))
        self.assertIn("unrecognized arguments: --proof static", err)


class BubbleElevatorExampleTests(_SessionCase, MachineSceneCase):
    """``examples/bubble_elevator.py``: its up shaft in the column (8, 8),
    from (7, 63, 7) to (11, rise + 66, 11)."""

    example = bubble_elevator
    LABEL = "bubble elevator"

    #: What a session of rise 3 says first at :data:`AT`: no casing.
    FIRST = ("bubble elevator at ((7, 63, 7), (11, 69, 11)), facing south: "
             "hash class 15" + ANY_SITE)

    def test_its_session_is_the_lamp_switchs(self):
        """``run`` is one call of ``lay``: a function making the rule of
        its arguments, its label, no doorstep, every other argument handed
        on, and ``then_result`` holding the passage and making ``use``'s
        line; the CLI's defaults make an elevator of rise 3, and its
        default ``--name`` is ``bubble-elevator``."""
        self.assertIs(bubble_elevator.lay, lamp_switch.lay)
        self.assertIs(bubble_elevator.exit_status, lamp_switch.exit_status)
        calls = []

        def recorded(world, rule, x, z, **keywords):
            calls.append((world, rule, x, z, keywords))
            return {"problems": []}

        with mock.patch.object(bubble_elevator, "lay", recorded):
            found = bubble_elevator.run(
                "a world", 3, 4, y=70, facing="north", mirrored=True,
                rise=5, write=True, name="n2",
                dimension="minecraft:the_nether", out=print)
            default = self.main("a world", "--at", "3", "4")
            given = self.main("a world", "--at", "5", "6", "--y", "70",
                              "--facing", "east", "--rise", "9", "--write",
                              "--name", "n")
        self.assertEqual(found, {"problems": []})
        self.assertEqual((default, given), ((0, "", ""), (0, "", "")))
        (world, rule, x, z, keywords), (_, cli_default, _, _, defaults), \
            (cli_world, cli_rule, cli_x, cli_z, cli) = calls
        self.assertEqual((world, x, z), ("a world", 3, 4))
        # Given a --y, the rule is made without reading the world.
        self.assertEqual(rule(), BubbleElevator(5))
        self.assertTrue(callable(keywords.pop("then_result")))
        self.assertEqual(keywords, {
            "label": "bubble elevator", "y": 70, "facing": "north",
            "mirrored": True, "write": True, "name": "n2",
            "dimension": "minecraft:the_nether", "out": print})
        self.assertEqual(defaults["name"], "bubble-elevator")
        self.assertIsNone(defaults["y"])
        self.assertNotIn("doorstep", defaults)
        self.assertNotIn("proof", defaults)
        self.assertNotIn("then", defaults)
        self.assertEqual((cli_world, cli_x, cli_z), ("a world", 5, 6))
        self.assertEqual(cli_rule(), BubbleElevator(9))
        self.assertEqual((cli["y"], cli["facing"], cli["mirrored"],
                          cli["write"], cli["name"], cli["dimension"]),
                         (70, "east", False, True, "n", None))
        # With no --y, the rule is made once the ground at --at is read,
        # which on the scene's stone is no elevator's ceiling.
        directory, _ = self.scene()
        with mock.patch.object(bubble_elevator, "lay", recorded):
            self.main(directory, "--at", *map(str, self.AT))
        self.assertEqual(calls[-1][1](), BubbleElevator(3))
        self.assertEqual(cli_default.__name__, "rule")

    def test_its_line_names_the_openings_the_landing_and_the_way_home(self):
        """At (8, 8) on the scene's floor, facing south, rise 3: the line
        names both foot openings, the floor block before the up shaft's
        and the soul sand under it, the top opening, the landing, its
        missing rail and its drop, the way home east along it, the sneak
        onto the magma block, each chunk border the result names, and the
        ``--y`` a second session names -- the box's low corner -- under
        another ``--name``. Then the rule's own words, less the three lines
        it has said."""
        rule = BubbleElevator(3)
        placed = self.placed(rule)
        result = mock.Mock(unjudged=["something else", BORDER])
        line = bubble_elevator.use(placed, rule, result)
        said = bubble_elevator.described(rule)
        self.assertEqual(line, (
            "walk in at the up shaft's foot opening at (8, 64, 9), from (8, "
            "63, 10) before it, over the soul sand at (8, 63, 8): the "
            "bubbles carry you up 3 blocks to stop under the glass in its "
            "top opening at (8, 67, 9); step out over the sill onto the "
            "landing at (8, 66, 10)..(10, 66, 11), which has no rail: its "
            "edges -- beside each top opening on the side away from the "
            "other, and along its front -- are a drop of 3 blocks to the "
            "ground the elevator stands on; the way home is east two cells "
            "along the landing to the down shaft's top opening at (10, 67, "
            "9): step in, hold sneak on the way down, and the bubbles set "
            "you on the magma block at (10, 63, 8), which burns what stands "
            "on it unless it sneaks; walk out of the down shaft's foot "
            "opening at (10, 64, 9); " + BORDER + "; a second session over "
            "this elevator names --y 63, the low corner of the box the "
            "first line printed, since once it stands the ground here is "
            "its glass ceiling, and another --name -- bubble-elevator-"
            "again, say -- since under bubble-elevator it finds its own "
            "saved build as drift and is refused. " + said))
        self.assertEqual(placed.box()[0][1], FLOOR)
        lines = rule.describe().splitlines()
        self.assertEqual([one for one in lines if one not in said],
                         [one for one in lines
                          if one.startswith(bubble_elevator._NOT_SAID)])
        self.assertEqual(len(lines) - 3,
                         len([one for one in lines if one in said]))
        # The cells it names are the rule's ports.
        ports = placed.world_ports()
        for port in ("up", "top", "down", "out"):
            self.assertIn(str(ports[port].cell), line)
        alone = bubble_elevator.use(placed, rule, mock.Mock(unjudged=[]),
                                    name="lift")
        self.assertIn("(10, 64, 9); a second session", alone)
        self.assertIn("--name -- lift-again, say -- since under lift", alone)

    def test_its_line_in_another_frame(self):
        """Turned west and mirrored, at rise 8: the cells it names are the
        turned rule's, the way home by the turned compass word, and the
        drop the rise."""
        rule = BubbleElevator(8)
        placed = rule.turned(Frame((30, FLOOR, 30), "west", mirrored=True))
        line = bubble_elevator.use(placed, rule, mock.Mock(unjudged=[]))
        top, down = (placed.world_cell((0, 8, 1)),
                     placed.world_cell((2, 8, 1)))
        self.assertEqual((top[0], top[1]), (down[0], down[1]))
        word = "south" if down[2] > top[2] else "north"
        self.assertIn(f"the way home is {word} two cells along", line)
        for local in (rule.UP_ENTRY, rule.DOWN_EXIT, rule.DOORSTEP,
                      (0, -1, 0), (2, -1, 0)):
            self.assertIn(str(placed.world_cell(local)), line)
        self.assertIn("a drop of 8 blocks", line)
        self.assertIn(f"names --y {FLOOR}, the low corner", line)

    def test_its_site_here(self):
        for rise in (3, 8):
            with self.subTest(rise=rise):
                self.assertEqual(_site(self.placed(BubbleElevator(rise))), 15)

    def test_a_dry_run_of_rise_three_is_run_and_leaves_the_world(self):
        said = self.assertDryRun((), self.FIRST, RUN)
        rule = BubbleElevator(3)
        line = bubble_elevator.use(self.placed(rule), rule,
                                   mock.Mock(unjudged=[]))
        self.assertIn(line, said.splitlines())

    def test_rise_eight_is_tiled(self):
        said = self.assertDryRun(("--rise", "8"), self.FIRST.replace(
            "(11, 69, 11)", "(11, 74, 11)"), TILED)
        self.assertIn("a drop of 8 blocks", said)

    def test_a_second_session_with_y_writes_nothing(self):
        """Written at rise 3, saved, accepted and read back at rest; a
        second session with ``--y 63`` under another name writes nothing;
        one with no ``--y`` reads the ground on the elevator's glass
        ceiling and is refused in the session's own words, naming ``--y``,
        before anything is opened: exit 2, nothing written, no worksite of
        its name left."""
        directory, _ = self.scene()
        code, said, err = self.at(directory, "--write")
        self.assertEqual((code, err), (0, ""), said)
        self.assertSaved(directory, said, "bubble-elevator")
        placed = self.placed(BubbleElevator(3))
        self.assertStandsAtRest(directory, placed)
        before = regions(directory)
        code, said, err = self.at(directory, "--y", str(FLOOR), "--name",
                                  "bubble-elevator-again", "--write")
        self.assertEqual((code, err), (0, ""), said)
        self.assertIn(f"machine 'bubble-elevator-again' at "
                      f"{placed.box()[0]}..{placed.box()[1]}, facing south: "
                      f"0 written, {len(placed.world_cells())} already "
                      f"standing, 0 cleared", said)
        self.assertIn("the session changed 0 blocks", said)
        self.assertSaved(directory, said, "bubble-elevator-again")
        self.assertLeftAsFound(directory, before, worksites=True)
        self.assertRefused(directory, ("--name", "third", "--write"), (
            "the ground at --at is minecraft:glass at y 69: an elevator "
            "laid before stands here, perhaps, its glass ceiling the ground "
            "there; name --y, the low corner of the box the first session's "
            "first line printed, under a --name no session over it has "
            "used. Nothing was written"), worksites=True)
        self.assertFalse(os.path.exists(os.path.join(
            directory, "worksites", "third")))
        self.assertStandsAtRest(directory, placed)

    def test_a_passage_that_does_not_hold_saves_nothing(self):
        """The floor block before the up shaft's foot opening taken out:
        the writer lays the elevator, which writes nothing there, and the
        session's walk finds nobody can rise from it -- refused in the
        walk's words, exit 2, nothing written."""
        directory, save = self.scene()
        rule = BubbleElevator(3)
        placed = self.placed(rule)
        doorstep = placed.world_cell(rule.DOORSTEP)
        save.set_block(*doorstep, "minecraft:air")
        save.save()
        self.assertRefused(directory, ("--y", str(FLOOR), "--write"), (
            f"machine 'bubble-elevator': the passage it is laid for does "
            f"not hold -- nobody rises from {doorstep} to the landing at "
            f"{placed.world_cell(rule.landing)}"), said=(self.FIRST,))

    def test_rises_out_of_range_are_refused_in_the_rules_words(self):
        for rise in (2, 33):
            try:
                BubbleElevator(rise)
            except Exception as exc:   # the rule's own words
                words = str(exc)
            else:
                self.fail(f"BubbleElevator({rise}) was not refused")
            with self.subTest(rise=rise):
                self.assertIn(str(rise), words)
                self.assertRefusedInTheRulesWords(words, "--rise", str(rise))


class WaterHarvestFieldExampleTests(_SessionCase, MachineSceneCase):
    """``examples/water_harvest_field.py``: its first farmland in the
    column (8, 8), the box from (6, 63, 6) to (17, 66, 18)."""

    example = water_harvest_field
    LABEL = "water harvest field"

    #: What a session on stone says first at :data:`AT`.
    FIRST = ("water harvest field at ((6, 63, 6), (17, 66, 18)), facing "
             "south, on minecraft:stone: hash class 13")

    def rule(self, crop="wheat"):
        return WaterHarvestField(crop)

    def written(self, *argv):
        """A fresh scene with the field written at :data:`AT` by a session
        of ``argv``, saved and accepted: its directory and the placed
        field."""
        directory, _ = self.scene()
        code, said, err = self.at(directory, *argv, "--write")
        self.assertEqual((code, err), (0, ""), said)
        self.assertSaved(directory, said, "water-harvest-field")
        return directory, self.placed(self.rule())

    def fill(self, directory, cell, item, count):
        """The container at ``cell`` holding ``count`` of ``item`` in its
        first slot and nothing else, saved."""
        save = MinecraftSave.load(directory)
        held = save.container_inventory(*cell)
        after = held.copy()
        after.slots = {0: _stack(item, count)}
        self.assertTrue(save.set_container_inventory(held, after))
        save.save()

    def set_cells(self, directory, cells, state):
        save = MinecraftSave.load(directory)
        for cell in cells:
            save.set_block(*cell, state)
        save.save()

    def test_its_session_is_the_lamp_switchs(self):
        """``run`` is one call of ``lay``: a function making the rule of
        its arguments, handed on as a :class:`water_harvest_field.Laid`
        whose casing is the rule's and whose turn is the rule's, its label,
        the rule's doorstep, every other argument handed on, the first line
        said through ``out`` -- with the static words on another casing --
        and ``then_result`` holding the way in and making ``use``'s line;
        stone at the writer's default proof and andesite at
        ``proof="static"``; the CLI's defaults make a wheat field on stone,
        its default ``--name`` ``water-harvest-field``, and a crop it does
        not name is argparse's refusal."""
        self.assertIs(water_harvest_field.lay, lamp_switch.lay)
        self.assertIs(water_harvest_field.exit_status,
                      lamp_switch.exit_status)
        calls = []

        def recorded(world, rule, x, z, **keywords):
            calls.append((world, rule, x, z, keywords))
            return {"problems": []}

        printed = []
        with mock.patch.object(water_harvest_field, "lay", recorded):
            found = water_harvest_field.run(
                "a world", 3, 4, y=70, facing="north", mirrored=True,
                crop="carrots", casing=ANDESITE, write=True, name="n2",
                dimension="minecraft:the_nether", out=printed.append)
            default = self.main("a world", "--at", "3", "4")
            given = self.main("a world", "--at", "5", "6", "--y", "70",
                              "--facing", "west", "--crop", "potatoes",
                              "--write", "--name", "n")
        self.assertEqual(found, {"problems": []})
        self.assertEqual((default, given), ((0, "", ""), (0, "", "")))
        (world, rule, x, z, keywords), (_, cli_default, _, _, defaults), \
            (cli_world, cli_rule, cli_x, cli_z, cli) = calls
        self.assertEqual((world, x, z), ("a world", 3, 4))
        made = rule()
        self.assertIsInstance(made, water_harvest_field.Laid)
        self.assertEqual(made.rule, WaterHarvestField("carrots",
                                                      casing=ANDESITE))
        self.assertEqual(made.casing, made.rule.casing)
        self.assertTrue(callable(keywords.pop("then_result")))
        out = keywords.pop("out")
        self.assertEqual(keywords, {
            "label": "water harvest field",
            "doorstep": WaterHarvestField.DOORSTEP, "y": 70,
            "facing": "north", "mirrored": True, "write": True,
            "name": "n2", "dimension": "minecraft:the_nether",
            "proof": "static"})
        out("first")
        out("second")
        self.assertEqual(printed, ["first; " + water_harvest_field.STATIC,
                                   "second"])
        self.assertEqual(cli_default().rule, WaterHarvestField())
        self.assertEqual(defaults["name"], "water-harvest-field")
        self.assertNotIn("proof", defaults)
        self.assertEqual((cli_world, cli_x, cli_z), ("a world", 5, 6))
        self.assertEqual(cli_rule().rule, WaterHarvestField("potatoes"))
        self.assertNotIn("proof", cli)
        self.assertEqual((cli["y"], cli["facing"], cli["mirrored"],
                          cli["write"], cli["name"], cli["dimension"]),
                         (70, "west", False, True, "n", None))
        self.assertTrue(water_harvest_field.sample(WaterHarvestField()))
        self.assertFalse(water_harvest_field.sample(
            WaterHarvestField(casing=ANDESITE)))
        self.assertFalse(water_harvest_field.sample(
            WaterHarvestField("beetroots")))
        code, said, err = self.main("a world", "--at", "3", "4", "--crop",
                                    "beetroots")
        self.assertEqual((code, said), (2, ""))
        self.assertIn("invalid choice: 'beetroots'", err)

    def test_its_line_names_the_lever_the_chest_and_the_step(self):
        """At (8, 8) on the scene's floor, facing south, in wheat: the line
        names the lever and its stand, the dispensers, the hoppers, the
        chest and its stand, the step and the ground south of it by world
        cells; the four throws; the two minutes; not to jump on the bed;
        never to leave it flooded, the freeze check by the biome's name and
        the block light in row 0's own cells, where its sources stand; each chunk border; and the second session,
        ``--y`` the box's low corner and ``--name
        water-harvest-field-again``, which replants what was cut and keeps
        the chest. Then the rule's own words, less the five lines it has
        said."""
        rule = self.rule()
        placed = self.placed(rule)
        result = mock.Mock(unjudged=["something else", BORDER])
        line = water_harvest_field.use(placed, rule, result,
                                       biomes=["minecraft:plains"])
        said = water_harvest_field.described(rule)
        self.assertEqual(line, (
            "pull the lever at (7, 66, 6), standing on (6, 63, 6): the eight "
            "dispensers at (8, 65, 7)..(15, 65, 7) lay their water 4 ticks "
            "after the pull, it runs to the far row, breaks every crop and "
            "floats what drops onto the hoppers at (8, 64, 16)..(15, 64, "
            "16); wait until nothing floats, push it back, pull it again -- "
            "the dispensers take their water back and the bed is dry two "
            "seconds later -- and push it back: four throws in all; the "
            "chest at (16, 64, 16), opened standing on (17, 63, 16), fills "
            "over about two minutes; climb in from (11, 63, 19) by the "
            "glass step at (11, 64, 18): the step, the south wall, down "
            "onto the hoppers, onto the bed -- never jump on the bed, since "
            "a landing body tramples farmland; never leave the bed flooded: "
            "in the cold its eight sources freeze, and a dispenser cannot "
            "take ice back; this session's freeze check is by the biome's "
            "name alone -- minecraft:plains here -- while the game freezes "
            "by the temperature at the cell's height, so high in a cold "
            "biome the table does not name a bed left flooded can freeze, "
            "and a block light of 10 or more in row 0's own cells, at (8, 65, "
            "8)..(15, 65, 8), where its sources stand and the game reads it, "
            "stops it; " + BORDER + "; a second session over this "
            "field, --y 63 --name water-harvest-field-again -- --y the low "
            "corner of the box the first line printed, since once it stands "
            "the ground here is its farmland, and another name, since under "
            "water-harvest-field it finds its own saved build as drift and "
            "is refused -- replants what was cut and keeps the chest. "
            + said))
        self.assertEqual(placed.box()[0][1], FLOOR)
        lines = rule.describe().splitlines()
        self.assertEqual([one for one in lines if one not in said],
                         [one for one in lines
                          if one.startswith(water_harvest_field._NOT_SAID)])
        self.assertEqual(len(lines) - 5,
                         len([one for one in lines if one in said]))
        ports = placed.world_ports()
        self.assertIn(str(ports["flood"].cell), line)
        self.assertIn(str(ports["out"].cell), line)
        alone = water_harvest_field.use(placed, rule, mock.Mock(unjudged=[]))
        self.assertIn("by the biome's name alone while the game", alone)
        self.assertIn("stops it; a second session", alone)

    def test_its_line_names_the_wall_by_the_turned_compass(self):
        """In each of the eight frames the wall the step stands before is
        named by the compass word turned with the field -- the side of the
        step the ground beyond it is on -- never the designed south alone,
        and the step and that ground by their world cells."""
        rule = self.rule()
        for facing in ("south", "west", "north", "east"):
            for mirrored in (False, True):
                with self.subTest(facing=facing, mirrored=mirrored):
                    placed = self.placed(rule, Frame(
                        (30, FLOOR, 30), facing, mirrored=mirrored))
                    line = water_harvest_field.use(
                        placed, rule, mock.Mock(unjudged=[]))
                    step = placed.world_cell(rule.STEP)
                    ground = placed.world_cell(rule.GROUND)
                    dx, dz = ground[0] - step[0], ground[2] - step[2]
                    self.assertEqual(abs(dx) + abs(dz), 1)
                    side = ({(0, 1): "south", (0, -1): "north",
                             (1, 0): "east", (-1, 0): "west"})[(dx, dz)]
                    self.assertIn(f"climb in from {ground} by the glass "
                                  f"step at {step}: the step, the {side} "
                                  f"wall, down onto the hoppers", line)
                    others = {"south", "north", "east", "west"} - {side}
                    for other in others:
                        self.assertNotIn(f"the {other} wall", line)

    def test_its_site_here(self):
        """(8, 8) stands the field at hash class 13, an interior class its
        verdicts cover; (8, -4) on a seamed residue."""
        self.assertEqual(_site(self.placed(self.rule())), 13)
        seamed = self.rule().turned(Frame((8, FLOOR, -4), "south"))
        self.assertIsNone(_site(seamed))

    def test_a_dry_run_in_wheat_is_run_and_leaves_the_world(self):
        said = self.assertDryRun((), self.FIRST, RUN)
        rule = self.rule()
        line = water_harvest_field.use(self.placed(rule), rule,
                                       mock.Mock(unjudged=[]),
                                       biomes=["minecraft:plains"])
        self.assertIn(line, said.splitlines())

    def test_a_dry_run_in_potatoes_is_run(self):
        said = self.assertDryRun(("--crop", "potatoes"), self.FIRST, RUN)
        self.assertIn("The game runs it in wheat, carrots and potatoes on "
                      "stone", said)

    def test_another_casing_is_static_and_says_so_first(self):
        first = (self.FIRST.replace(STONE, ANDESITE) + "; "
                 + water_harvest_field.STATIC)
        self.assertDryRun(("--casing", ANDESITE), first, STATIC)

    def test_a_casing_the_rule_refuses_is_refused_in_its_words(self):
        try:
            WaterHarvestField(casing="minecraft:soul_sand")
        except Exception as exc:
            words = str(exc)
        else:
            self.fail("a soul sand casing was not refused")
        self.assertRefusedInTheRulesWords(words, "--casing",
                                          "minecraft:soul_sand")

    def test_a_second_session_replants_a_cut_field_and_keeps_its_chest(self):
        """Written in wheat; its crops cut, as a harvest leaves them, and
        its chest holding 10 wheat; a second session with ``--y 63`` under
        ``water-harvest-field-again`` plants the 64 crops again, writes
        nothing else and keeps the chest's 10; one with no ``--y`` finds
        the ground at ``--at`` farmland and is refused in words naming
        ``--y`` and the floor, exit 2, nothing written."""
        directory, placed = self.written()
        rule = self.rule()
        self.assertStandsAtRest(directory, placed)
        crops = [placed.world_cell(cell) for cell in rule.crops]
        self.set_cells(directory, crops, "minecraft:air")
        chest = placed.world_cell(rule.CHEST)
        self.fill(directory, chest, WHEAT, 10)
        code, said, err = self.at(directory, "--y", str(FLOOR), "--name",
                                  "water-harvest-field-again", "--write")
        self.assertEqual((code, err), (0, ""), said)
        self.assertIn(f"machine 'water-harvest-field-again' at "
                      f"{placed.box()[0]}..{placed.box()[1]}, facing south: "
                      f"64 written", said)
        self.assertIn("the session changed 64 blocks", said)
        self.assertSaved(directory, said, "water-harvest-field-again")
        back = MinecraftSave.load(directory)
        self.assertEqual({str(back.get_block(*cell).canonical())
                          for cell in crops},
                         {"minecraft:wheat[age=7]"})
        self.assertEqual(back.container_inventory(*chest).slots,
                         {0: _stack(WHEAT, 10)})
        self.assertRefused(directory, ("--name", "third", "--write"), (
            "a field laid before stands at --at, farmland at (8, 64, 8), its "
            "farmland at y 64; name --y 63, the floor it stands on. Nothing "
            "was written"), worksites=True)
        self.assertFalse(os.path.exists(os.path.join(
            directory, "worksites", "third")))

    def test_a_trampled_corner_does_not_hide_the_field_below(self):
        """The field's corner farmland trampled to dirt and its crop gone,
        then a session with no ``--y``: still refused naming ``--y`` and
        the floor, by the next farmland of the bed, never in the writer's
        words, exit 2, nothing written."""
        directory, placed = self.written()
        self.set_cells(directory, [(8, 64, 8)], "minecraft:dirt")
        self.set_cells(directory, [(8, 65, 8)], "minecraft:air")
        err = self.assertRefused(directory, ("--name", "b", "--write"), (
            "a field laid before stands at --at, farmland at (8, 64, 9), its "
            "farmland at y 64; name --y 63, the floor it stands on. Nothing "
            "was written"), worksites=True)
        self.assertNotIn("grade", err)

    def test_a_dispenser_holding_something_else_is_told_to_keep_one(self):
        """A dispenser holding wheat: refused naming it and what it holds,
        and told to leave exactly one water bucket, never that its water
        went back into it; one holding two water buckets, a stack the
        contents values do not read: refused saying so, never by the raw
        description; each exit 2, nothing written."""
        directory, placed = self.written()
        rule = self.rule()
        second = placed.world_cell(rule.dispensers[2])
        self.fill(directory, second, WHEAT, 3)
        err = self.assertRefused(
            directory, ("--y", str(FLOOR), "--name", "again", "--write"), (
                f"the dispenser at {second} holds 3 wheat in slot 0, where "
                f"the rule keeps one water bucket; leave exactly one water "
                f"bucket in it and run this again. Nothing was written"),
            worksites=True)
        self.assertNotIn("went some way", err)
        self.fill(directory, second, "minecraft:water_bucket", 2)
        err = self.assertRefused(
            directory, ("--y", str(FLOOR), "--name", "again", "--write"), (
                f"what the dispenser at {second} holds does not read here, "
                f"where the rule keeps one water bucket; empty it, leave "
                f"exactly one water bucket in it and run this again. "
                f"Nothing was written"), worksites=True)
        self.assertNotIn("block entity", err)

    def test_a_flooded_bed_is_refused_in_the_levers_words(self):
        """Water standing in five of the bed's crop cells, as a flood left
        there would: refused in the lever's words, never ``grade``'s, exit
        2, nothing written."""
        directory, placed = self.written()
        rule = self.rule()
        wet = [placed.world_cell(cell) for cell in rule.crops[:5]]
        self.set_cells(directory, wet, "minecraft:water[level=3]")
        err = self.assertRefused(
            directory, ("--y", str(FLOOR), "--name", "again", "--write"), (
                f"the bed is flooded, 5 of its cells holding water, the "
                f"first at {wet[0]}: push the lever at "
                f"{placed.world_cell(rule.LEVER)} back and pull it once "
                f"more, and the dispensers take their water back; the bed "
                f"is dry two seconds later; push back, then run this again. "
                f"Nothing was written"), worksites=True)
        self.assertNotIn("grade", err)
        self.assertNotIn("drain", err)

    def test_empty_buckets_in_its_dispensers_are_refused(self):
        """Every dispenser holding an empty bucket, the rule's own twin:
        refused naming the first dispenser and what it holds, exit 2,
        nothing written."""
        directory, placed = self.written()
        rule = self.rule()
        for local in rule.dispensers:
            self.fill(directory, placed.world_cell(local), BUCKET, 1)
        first = placed.world_cell(rule.dispensers[0])
        self.assertRefused(
            directory, ("--y", str(FLOOR), "--name", "again", "--write"), (
                f"the dispenser at {first} holds 1 bucket in slot 0, where "
                f"the rule keeps one water bucket: its water went some way "
                f"but back into it; put a water bucket back in each such "
                f"dispenser and run this again. Nothing was written"),
            worksites=True)

    def test_a_site_in_a_biome_that_freezes_is_refused_by_its_name(self):
        """The site filled with snowy plains: refused by the biome's name,
        exit 2, nothing written."""
        directory, save = self.scene()
        low, high = self.placed(self.rule()).box()
        save.fill_biome(low, high, "minecraft:snowy_plains")
        save.save()
        self.assertRefused(directory, ("--write",), (
            "the field would stand in minecraft:snowy_plains, at (8, 65, 8), "
            "a biome the game freezes water in (craft.biomes.freezes): a bed "
            "left flooded there freezes, and a dispenser cannot take ice "
            "back; lay it in a biome that does not freeze. Nothing was "
            "written"))

    def test_a_way_in_that_does_not_hold_saves_nothing(self):
        """The ground south of the glass step taken out: the writer lays
        the field, and the session's walk finds nobody climbs in -- refused
        in the walk's words, exit 2, nothing written."""
        directory, save = self.scene()
        rule = self.rule()
        placed = self.placed(rule)
        ground = placed.world_cell(rule.GROUND)
        save.set_block(*ground, "minecraft:air")
        save.save()
        self.assertRefused(directory, ("--y", str(FLOOR), "--write"), (
            f"machine 'water-harvest-field': the passage it is laid for "
            f"does not hold -- nobody climbs in over the step from {ground} "
            f"onto the bed and back"), said=(self.FIRST,))

    def test_a_seamed_site_names_its_shift(self):
        """At (8, -4) the field stands on a seamed residue its verdicts do
        not cover: the first line names the shifts onto an interior site,
        and the writer's refusal the same, exit 2, nothing written."""
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.main(directory, "--at", "8", "-4", "--write")
        self.assertEqual(code, 2, said + err)
        self.assertIn("hash seamed, residue 0xff121; moved by any of [(0, 0, "
                      "5), ", said.splitlines()[0])
        self.assertIn("moved by (0, 0, 5), ", err)
        self.assertTrue(err.startswith(
            "error: machine 'water-harvest-field' has not been run in the "
            "game as it would stand here"), err)
        self.assertLeftAsFound(directory, before)


if __name__ == "__main__":
    unittest.main()
