"""Tests for the three examples that lay the later track's group 11, unload,
store and the bomber: ``examples/unload_station.py``,
``examples/storage_hall.py`` and ``examples/bomber.py``.

Each is one call of ``examples/lamp_switch.py``'s ``lay``, so the worksite,
the protected ring, the name guards, the take-out and the exit status are
that example's and held there; what is held here is what each adds -- the
rule it makes and the arguments it hands on, its doorstep, its first line
and its line after the result, written out literally where it names world
cells -- and that each session, over ``tests/machine_scene.py``'s 5136
stone scene, reads the shipped verdict table as the writer does, nothing
patched. Every session here stands at ``--at 8 8``, facing south.

The station (:class:`UnloadStationExampleTests`): three units are ``run,
26.4`` and a dry run leaves the world's files byte for byte; four are
``tiled, 26.4.1``, saved, accepted and read back at rest, and laid again with
``--y`` one above the box's low corner write nothing, while with no ``--y``
the session stands on the home end block and is refused.

The hall (:class:`StorageHallExampleTests`): the sample's three kinds are
``run, 26.4.1``; a fourth kind the load never sends is ``tiled, 26.4.1``,
written, read back, laid again with ``--y`` the box's low corner writing
nothing, and refused with no ``--y``.

The bomber (:class:`BomberExampleTests`), over a pit dug under its landing
so that rule S holds: distance 3 is ``run, 26.4.1``, distance 6 ``tiled,
26.4``; refused where rule S fails -- no pit -- and from any builder but a
worksite's, and over a drop with a floor 13 cells down, whose blast meets
the session's protected ring, while one 14 down is laid; its first line
names its obsidian shell's hash class, where its proof is read, so at a
site whose shell is seamed it names the writer's shifts; written, then
-- its worksite retired, since the writer refuses a blast box that meets
another worksite's box -- laid again over itself with ``--y`` writing
nothing, and, found home again with its charge spent and its levers
thrown, laid again at rest with a new charge.

No example spells an entity's id, and none takes ``--proof``
(:class:`SourceTests`).
"""

from __future__ import annotations

import ast
import io
import json
import os
import re
import sys
import unittest
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)
sys.path.insert(0, os.path.join(_ROOT, "examples"))

import bomber  # noqa: E402
import lamp_switch  # noqa: E402
import storage_hall  # noqa: E402
import unload_station  # noqa: E402

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft import item_registry  # noqa: E402
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines import stock  # noqa: E402
from heaton_voxel.craft.build.machines.bomber import Bomber  # noqa: E402
from heaton_voxel.craft.build.machines.itemways import (  # noqa: E402
    ItemSorter)
from heaton_voxel.craft.build.machines.storage import (  # noqa: E402
    StorageHall)
from heaton_voxel.craft.build.machines.unload import (  # noqa: E402
    UnloadStation)
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.worksite import Worksite  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from tests.machine_scene import (FLOOR, MachineSceneCase,  # noqa: E402
                                 regions)

STONE = "minecraft:stone"
ANDESITE = "minecraft:andesite"
AIR = "minecraft:air"
LEVER = "minecraft:lever"

#: What the shipped table says of a session, first in its proof.
RUN = "run, 26.4.1"
TILED = "tiled, 26.4.1"

#: What a dry run says last.
DRY = "dry run: nothing was saved"

#: What the first line ends with for a rule holding neither dust nor a
#: piston: a verdict of it covers every site.
EVERY_SITE = ("it holds no dust and no piston, so a verdict of it covers "
              "every site")

#: The column every example is laid at.
AT = (8, 8)

#: The writer's words for the one chunk border the station's track
#: crosses here.
TRACK_BORDER = ("it crosses the chunk border x=16 along its track: the "
                "game's test server force-loads chunks, and an unridden cart "
                "stops where a chunk nobody is near is not ticking, so a trip "
                "across it is not judged")


def placed(rule, y=FLOOR, facing="south", mirrored=False):
    """``rule`` placed at :data:`AT` on the floor ``y``."""
    return rule.turned(Frame((AT[0], y, AT[1]), facing, mirrored=mirrored))


class _SessionCase:
    """What the three examples' tests share: running the example's
    ``main``, and the assertions a session's world is held to. A mixin, no
    test case itself."""

    #: The example module under test.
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

    def at(self, directory, *argv) -> tuple:
        """:meth:`main` over ``directory`` at :data:`AT`."""
        return self.main(directory, "--at", *map(str, AT), *argv)

    def assertLeftAsFound(self, directory, before, worksites=False):
        """Every region file and entity file the bytes it held, and -- where
        ``worksites`` is not said -- no worksite left in the world."""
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

    def assertStandsAtRest(self, directory, laid):
        """Read back from disk in a fresh load, the machine stands as its
        rule says at rest: ``verify`` finds nothing, and every cell is the
        rule's."""
        back = MinecraftSave.load(directory)
        self.assertEqual(laid.verify(back, at_rest=True), [])
        self.assertEqual({cell: back.get_block(*cell).canonical()
                          for cell in laid.world_cells()},
                         laid.world_cells())

    def assertLaidAgainWritesNothing(self, directory, *argv, name="again"):
        """Laid again over itself with ``argv`` -- ``--y`` among them -- the
        session saves and accepts, writes no block and no entity, and
        leaves every region and entity file byte for byte."""
        before = regions(directory)
        code, said, err = self.at(directory, *argv, "--write", "--name",
                                  name)
        self.assertEqual((code, err), (0, ""), said)
        self.assertSaved(directory, said, name)
        self.assertIn("the session changed 0 blocks", said)
        self.assertRegex(said, r"facing [a-z]+: 0 written, \d+ already "
                               r"standing, 0 cleared\n")
        self.assertLeftAsFound(directory, before, worksites=True)

    def assertRefusedWithoutY(self, directory, *argv):
        """Laid again with no ``--y``: the ground at ``--at`` is now the
        machine's own, so the session plans a machine on top of it and the
        writer refuses, exit 2, nothing written."""
        before = regions(directory)
        code, said, err = self.at(directory, *argv, "--write", "--name",
                                  "third")
        self.assertEqual(code, 2, said)
        self.assertTrue(err.startswith("error: machine 'third' "), err)
        self.assertTrue(err.endswith("Nothing was written\n"), err)
        self.assertLeftAsFound(directory, before, worksites=True)
        self.assertFalse(os.path.exists(os.path.join(directory, "worksites",
                                                     "third")))

    def test_it_offers_no_proof_option(self):
        """No example takes ``--proof``: a machine below what the game has
        run is the writer's refusal, never an option."""
        code, said, err = self.main("a world", "--at", "8", "8", "--proof",
                                    "static")
        self.assertEqual((code, said), (2, ""))
        self.assertIn("unrecognized arguments: --proof static", err)


def recorded_calls(example, *calls):
    """Run each of ``calls`` -- a function of nothing -- with ``example``'s
    ``lay`` recording its arguments in place of laying anything: the list
    ``(world, rule, x, z, keywords)`` of each call made."""
    made = []

    def recorded(world, rule, x, z, **keywords):
        made.append((world, rule, x, z, keywords))
        return {"problems": []}

    with mock.patch.object(example, "lay", recorded):
        for call in calls:
            call()
    return made


class UnloadStationExampleTests(_SessionCase, MachineSceneCase):
    """``examples/unload_station.py``: its home end block in the column (8,
    8), from (8, 62, 4) to (5 count + 13, 65, 9), the floor course at
    y=63 and the trench a block under it."""

    example = unload_station

    #: What a session of three units says first at :data:`AT`.
    FIRST = ("unload station at ((8, 62, 4), (28, 65, 9)), facing south, "
             "on minecraft:stone: hash class 14; " + EVERY_SITE)

    def test_its_session_is_the_lamp_switchs(self):
        """``run`` is one call of ``lay``: a function making the rule of its
        arguments, its label, its doorstep, every other argument handed
        on, no ``proof`` and ``then_result`` making ``use``'s line; the
        CLI's defaults make a station of three units on stone, named
        ``unload-station``."""
        self.assertIs(unload_station.lay, lamp_switch.lay)
        self.assertIs(unload_station.exit_status, lamp_switch.exit_status)
        self.assertEqual(unload_station.DOORSTEP, (-1, -1, -1))
        outs = []
        calls = recorded_calls(
            unload_station,
            lambda: outs.append(unload_station.run(
                "a world", 3, 4, y=70, facing="north", mirrored=True,
                count=5, casing=ANDESITE, write=True, name="n2",
                dimension="minecraft:the_nether", out=print)),
            lambda: outs.append(self.main("a world", "--at", "3", "4")))
        self.assertEqual(outs, [{"problems": []}, (0, "", "")])
        (world, rule, x, z, keywords), (_, cli_rule, _, _, defaults) = calls
        self.assertEqual((world, x, z), ("a world", 3, 4))
        self.assertNotIsInstance(rule, UnloadStation)
        made = rule()
        self.assertEqual(made, UnloadStation(5, casing=ANDESITE))
        then = keywords.pop("then_result")
        self.assertEqual(keywords, {
            "label": "unload station", "doorstep": (-1, -1, -1), "y": 70,
            "facing": "north", "mirrored": True, "write": True, "name": "n2",
            "dimension": "minecraft:the_nether", "out": print})
        self.assertEqual(cli_rule(), UnloadStation(3, casing=STONE))
        self.assertEqual(defaults["name"], "unload-station")
        self.assertNotIn("proof", defaults)
        self.assertNotIn("then", defaults)
        laid = made.turned(Frame((3, 70, 4), "north", mirrored=True))
        result = mock.Mock(unjudged=[])
        self.assertEqual(then(laid, result),
                         unload_station.use(laid, made, result))

    def test_its_line_names_stops_buttons_chest_and_the_floor(self):
        """At (8, 8), three units: the line names the stops, the hopper,
        the chest, each button and its stand by world cells, that an empty
        cart stays out, the ``--y`` a second session names -- one above the
        box's low corner -- each chunk border the result names, what the
        full cart's development run showed, and the rule's ``use()``."""
        rule = UnloadStation(3)
        laid = placed(rule)
        result = mock.Mock(unjudged=["something else", TRACK_BORDER])
        full = unload_station.full_cart(rule)
        self.assertTrue(full.startswith("A full cart, 27 stacks of 64, made "
                                        "the trip in a development run"))
        self.assertIn(full, rule.describe().splitlines())
        self.assertEqual(unload_station.use(laid, rule, result), (
            "the cart rests loaded at the home stop, (9, 64, 8), and the far "
            "stop is (25, 64, 8), 17 rails along, its rail on the hopper at "
            "(25, 63, 8), which empties the cart into the chest at (25, 63, "
            "9): standing on (9, 63, 7), press the button at (8, 65, 8) to "
            "send it away, and it comes home on its own once the hopper has "
            "passed the last of its load; an empty cart sent out stays at "
            "the far stop, and standing on (26, 63, 9), the button at (26, "
            "65, 8) sends it home; a second session over this station names "
            "--y 63, one above the low corner of the box the first line "
            "printed, since its detector's trench is a block under its floor "
            "course and once it stands the ground here is its home end "
            "block; " + TRACK_BORDER + ". " + full + " " + rule.use()))
        self.assertEqual(laid.box()[0][1] + unload_station.TRENCH, FLOOR)

    def test_its_line_in_another_frame(self):
        """Turned west and mirrored, at one unit and at twelve, the line
        names each cell it speaks of by its world cell, and the floor."""
        for count in (1, 12):
            rule = UnloadStation(count)
            laid = rule.turned(Frame((30, FLOOR, 30), "west", mirrored=True))
            with self.subTest(count=count):
                line = unload_station.use(laid, rule, mock.Mock(unjudged=[]))
                for local in (rule.HOME, rule.away, rule.hopper, rule.chest,
                              rule.HOME_BUTTON, rule.away_button,
                              rule.HOME_STAND, rule.away_stand):
                    self.assertIn(str(laid.world_cell(local)), line)
                self.assertIn(f"names --y {FLOOR}, one above", line)

    def test_a_dry_run_of_three_is_run_and_leaves_the_world(self):
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.at(directory)
        self.assertEqual((code, err), (0, ""))
        lines = said.splitlines()
        self.assertEqual(lines[0], self.FIRST)
        self.assertIn(f"proof: {RUN}: ", said)
        self.assertIn("cart: written at (9, 64, 8), its stop", lines)
        self.assertEqual(lines[-1], DRY)
        rule = UnloadStation(3)
        printed = []
        found = unload_station.run(directory, *AT, out=printed.append)
        self.assertEqual(found["problems"], [])
        self.assertIn(unload_station.use(placed(rule), rule,
                                         found["result"]), lines)
        self.assertLeftAsFound(directory, before)

    def test_three_units_are_written_at_run_and_read_back_at_rest(self):
        directory, _ = self.scene()
        code, said, err = self.at(directory, "--write")
        self.assertEqual((code, err), (0, ""), said)
        self.assertEqual(said.splitlines()[0], self.FIRST)
        self.assertIn(f"proof: {RUN}: ", said)
        self.assertSaved(directory, said, "unload-station")
        self.assertStandsAtRest(directory, placed(UnloadStation(3)))

    def test_four_units_are_tiled_and_laid_again_write_nothing(self):
        """``--count 4``, a count of the tiling the game did not run, is
        written at ``tiled, 26.4.1``, saved, accepted and read back at rest,
        its cart at home; laid again with ``--y`` one above the box's low
        corner it writes nothing, the cart left as it stands; with no
        ``--y`` it is refused."""
        directory, _ = self.scene()
        code, said, err = self.at(directory, "--count", "4", "--write")
        self.assertEqual((code, err), (0, ""), said)
        self.assertEqual(said.splitlines()[0], self.FIRST.replace(
            "(28, 65, 9)", "(33, 65, 9)"))
        self.assertIn(f"proof: {TILED}: ", said)
        self.assertIn("this count, 4, did not run", said)
        self.assertSaved(directory, said, "unload-station")
        rule = UnloadStation(4)
        laid = placed(rule)
        self.assertStandsAtRest(directory, laid)
        floor = laid.box()[0][1] + 1
        self.assertEqual(floor, FLOOR)
        self.assertLaidAgainWritesNothing(directory, "--count", "4", "--y",
                                          str(floor))
        self.assertRefusedWithoutY(directory, "--count", "4")

    def test_thirteen_units_are_refused_in_the_rules_words(self):
        with self.assertRaises(NBTError) as caught:
            UnloadStation(13)
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.at(directory, "--count", "13", "--write")
        self.assertEqual((code, said), (2, ""))
        self.assertEqual(err, f"error: {caught.exception}\n")
        self.assertLeftAsFound(directory, before)


class StorageHallExampleTests(_SessionCase, MachineSceneCase):
    """``examples/storage_hall.py``: its first bay in the column (8, 8),
    from (3, 63, 0) to (n + 8, 69, 12)."""

    example = storage_hall

    #: What a session of the sample's three kinds says first at :data:`AT`.
    FIRST = ("storage hall at ((3, 63, 0), (11, 69, 12)), facing south, on "
             "minecraft:stone: hash class 4")

    #: A fourth kind, which the load never sends: a hall of four is tiled.
    FOUR = ItemSorter.SAMPLE + (stock.STRAY_ELSE,)

    def test_its_session_is_the_lamp_switchs(self):
        """``run`` is one call of ``lay``: a function making the rule of its
        kinds and casing, its label, its doorstep -- one beyond the home
        button's stand -- every other argument handed on, no ``proof`` and
        ``then_result`` making ``use``'s line; the CLI's defaults make the
        sample's three kinds on stone, named ``storage-hall``, and
        ``--kinds`` names each bay's item."""
        self.assertIs(storage_hall.lay, lamp_switch.lay)
        self.assertEqual(storage_hall.DOORSTEP, (-1, -1, -10))
        self.assertEqual(StorageHall.HOME_STAND, (-1, -1, -9))
        outs = []
        two = list(ItemSorter.SAMPLE[:2])
        calls = recorded_calls(
            storage_hall,
            lambda: outs.append(storage_hall.run(
                "a world", 3, 4, y=70, facing="north", mirrored=True,
                kinds=two, casing=ANDESITE, write=True, name="n2",
                dimension="minecraft:the_nether", out=print)),
            lambda: outs.append(self.main("a world", "--at", "3", "4")),
            lambda: outs.append(self.main("a world", "--at", "3", "4",
                                          "--kinds", *self.FOUR)))
        self.assertEqual(outs, [{"problems": []}, (0, "", ""), (0, "", "")])
        (world, rule, x, z, keywords), (_, cli_rule, _, _, defaults), \
            (_, four, _, _, _) = calls
        self.assertEqual((world, x, z), ("a world", 3, 4))
        self.assertNotIsInstance(rule, StorageHall)
        made = rule()
        self.assertEqual(made, StorageHall(tuple(two), casing=ANDESITE))
        then = keywords.pop("then_result")
        self.assertEqual(keywords, {
            "label": "storage hall", "doorstep": (-1, -1, -10), "y": 70,
            "facing": "north", "mirrored": True, "write": True, "name": "n2",
            "dimension": "minecraft:the_nether", "out": print})
        self.assertEqual(cli_rule(), StorageHall(ItemSorter.SAMPLE,
                                                 casing=STONE))
        self.assertEqual(four(), StorageHall(self.FOUR))
        self.assertEqual(defaults["name"], "storage-hall")
        self.assertNotIn("proof", defaults)
        laid = made.turned(Frame((3, 70, 4), "north", mirrored=True))
        result = mock.Mock(unjudged=[])
        self.assertEqual(then(laid, result),
                         storage_hall.use(laid, made, result))

    def test_its_line_names_each_bay_the_overflow_and_both_buttons(self):
        """At (8, 8), the sample's three kinds: the line names the stops,
        each button and its stand, each bay's chest and kind and the
        overflow chest by world cells, the 42 each bay keeps -- read off
        what the rule writes -- the ``--y`` a second session names, and
        the rule's ``use()``."""
        rule = StorageHall()
        laid = placed(rule)
        self.assertEqual(storage_hall.kept(laid, rule), (41, 1, 4))
        line = storage_hall.use(laid, rule, mock.Mock(unjudged=[]))
        self.assertEqual(line, (
            "the cart rests loaded at the home stop, (7, 68, 2), and the far "
            "stop is (7, 68, 8), its rail on the sorter's intake: standing "
            "on (7, 63, -1), press the button at (7, 68, 0) to send it away, "
            "and it comes home on its own once the intake has passed the "
            "last of its load; an empty cart sent out stays at the far stop, "
            "and standing on (7, 63, 12), the button at (7, 68, 10) sends it "
            "home; its bays sort minecraft:iron_ingot into the chest at (8, "
            "65, 7), minecraft:gold_ingot into the chest at (9, 65, 7), "
            "minecraft:redstone into the chest at (10, 65, 7), and "
            "everything else goes into the overflow chest at (11, 67, 8); "
            "each bay keeps 42 of its kind, 41 in its filter hopper and 1 in "
            "the locked gate hopper under it, and 4 minecraft:stick named "
            "'filter' in its filter, all written with it: leave them there; "
            "a second session over this hall names --y 63, the low corner of "
            "the box the first line printed, since once it stands the ground "
            "here is the top of its first bay. " + rule.use()))
        self.assertEqual(laid.box()[0][1], FLOOR)
        bordered = storage_hall.use(laid, rule, mock.Mock(
            unjudged=["it crosses the chunk border z=0 somewhere"]))
        self.assertIn("its first bay; it crosses the chunk border z=0 "
                      "somewhere. ", bordered)

    def test_a_dry_run_of_three_is_run_and_leaves_the_world(self):
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.at(directory)
        self.assertEqual((code, err), (0, ""))
        lines = said.splitlines()
        self.assertEqual(lines[0], self.FIRST)
        self.assertIn(f"proof: {RUN}: ", said)
        self.assertIn("cart: written at (7, 68, 2), its stop", lines)
        rule = StorageHall()
        self.assertIn(storage_hall.use(placed(rule), rule,
                                       mock.Mock(unjudged=[])), lines)
        self.assertEqual(lines[-1], DRY)
        self.assertLeftAsFound(directory, before)

    def test_the_samples_three_are_written_at_run_and_read_back(self):
        directory, _ = self.scene()
        code, said, err = self.at(directory, "--write")
        self.assertEqual((code, err), (0, ""), said)
        self.assertEqual(said.splitlines()[0], self.FIRST)
        self.assertIn(f"proof: {RUN}: ", said)
        self.assertSaved(directory, said, "storage-hall")
        self.assertStandsAtRest(directory, placed(StorageHall()))

    def test_the_samples_three_in_another_order_are_equivalent(self):
        """The sample's three kinds in another order are a hall the game
        did not run, by the item class it ran: ``equivalent``, as the
        docstring says."""
        directory, _ = self.scene()
        code, said, err = self.at(directory, "--kinds",
                                  *ItemSorter.SAMPLE[1::-1],
                                  ItemSorter.SAMPLE[2])
        self.assertEqual((code, err), (0, ""), said)
        self.assertIn("proof: equivalent, 26.4.1: ", said)

    def test_four_kinds_are_tiled_and_laid_again_write_nothing(self):
        """A fourth kind the load never sends is a hall of the tiling the
        game did not run: written at ``tiled, 26.4.1``, saved, accepted and
        read back at rest; laid again with ``--y`` the box's low corner it
        writes nothing, the cart and the bays left as they stand; with no
        ``--y`` it is refused."""
        directory, _ = self.scene()
        code, said, err = self.at(directory, "--kinds", *self.FOUR,
                                  "--write")
        self.assertEqual((code, err), (0, ""), said)
        self.assertEqual(said.splitlines()[0], self.FIRST.replace(
            "(11, 69, 12)", "(12, 69, 12)"))
        self.assertIn(f"proof: {TILED}: ", said)
        self.assertIn("this count, 4, did not run", said)
        self.assertIn(f"{stock.STRAY_ELSE} into the chest at (11, 65, 7)",
                      said)
        self.assertSaved(directory, said, "storage-hall")
        rule = StorageHall(self.FOUR)
        laid = placed(rule)
        self.assertStandsAtRest(directory, laid)
        floor = laid.box()[0][1]
        self.assertEqual(floor, FLOOR)
        self.assertLaidAgainWritesNothing(directory, "--kinds", *self.FOUR,
                                          "--y", str(floor))
        self.assertRefusedWithoutY(directory, "--kinds", *self.FOUR)

    def test_a_kind_the_sorter_cannot_sort_is_refused(self):
        """A block that is no item a stack holds is the rule's refusal,
        exit 2, nothing said but the refusal and nothing written."""
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.at(directory, "--kinds", "minecraft:water",
                                  "--write")
        self.assertEqual((code, said), (2, ""))
        self.assertTrue(err.startswith("error: "), err)
        self.assertLeftAsFound(directory, before)


def pit(directory, distance: int, at=AT, depth: int = 9,
        floored: bool = False) -> None:
    """Dig the nine columns round the landing of a bomber of ``distance``
    laid at ``at`` facing south, the ``depth`` cells under its level --
    by default 9, rule S's reach, through the scene's stone to the air
    under it, so the charge falls past the world's floor and bursts 80
    under -- and, ``floored``, stone the course under them."""
    rule = Bomber(distance)
    laid = rule.turned(Frame((at[0], FLOOR, at[1]), "south"))
    x, y, z = laid.world_cell(rule.landing)
    save = MinecraftSave.load(directory)
    save.fill((x - 1, y - depth, z - 1), (x + 1, y - 1, z + 1), AIR)
    if floored:
        save.fill((x - 1, y - depth - 1, z - 1),
                  (x + 1, y - depth - 1, z + 1), STONE)
    save.save()


class BomberExampleTests(_SessionCase, MachineSceneCase):
    """``examples/bomber.py``: its near dock in the column (8, 8), from (8,
    63, 7) to (d + 13, 66, 12), over a pit dug under its landing."""

    example = bomber

    def first(self, d: int) -> str:
        """What a session at distance ``d`` says first at :data:`AT`."""
        return (f"bomber at ((8, 63, 7), ({d + 13}, 66, 12)), facing south: "
                f"hash class 1 at its obsidian shell's site, the box the game "
                f"ran it in and its proof is read at; " + bomber.REAL)

    def pitted(self, distance: int) -> str:
        directory, _ = self.scene()
        pit(directory, distance)
        return directory

    def test_its_session_is_the_lamp_switchs_with_destruction_allowed(self):
        """``run`` is one call of ``lay``: a function making ``Bomber`` of
        its distance, its label, the rule's doorstep, ``allow_destruction``
        True, its first line ending with :data:`bomber.REAL`, every other
        argument handed on, no ``proof``; the CLI flies 6 blocks by
        default, named ``bomber``."""
        self.assertIs(bomber.lay, lamp_switch.lay)
        self.assertEqual(bomber.DISTANCE, 6)
        self.assertEqual(bomber.REAL, (
            "the charge is real: once primed it blows 80 game ticks later, "
            "at power 4"))
        printed = []
        outs = []
        calls = recorded_calls(
            bomber,
            lambda: outs.append(bomber.run(
                "a world", 3, 4, y=70, facing="north", mirrored=True,
                distance=4, write=True, name="n2",
                dimension="minecraft:the_nether", out=printed.append)),
            lambda: outs.append(self.main("a world", "--at", "3", "4")))
        self.assertEqual(outs, [{"problems": []}, (0, "", "")])
        (world, rule, x, z, keywords), (_, cli_rule, _, _, defaults) = calls
        self.assertEqual((world, x, z), ("a world", 3, 4))
        self.assertEqual(rule(), Bomber(4))
        self.assertEqual(cli_rule(), Bomber(6))
        first = keywords.pop("out")
        keywords.pop("then_result")
        self.assertEqual(keywords, {
            "label": "bomber", "doorstep": Bomber(4).doorstep, "y": 70,
            "facing": "north", "mirrored": True, "write": True, "name": "n2",
            "dimension": "minecraft:the_nether", "allow_destruction": True})
        self.assertEqual(defaults["name"], "bomber")
        self.assertIs(defaults["allow_destruction"], True)
        self.assertNotIn("proof", defaults)
        first("the first line")
        first("the second line")
        self.assertEqual(printed, ["the first line; " + bomber.REAL,
                                   "the second line"])

    def test_its_line_names_the_priming_cell_the_fall_and_the_blast(self):
        """At (8, 8), distance 3: the launch lever and its stand, the cell
        the charge is primed in, how far it falls and where it bursts, the
        blast box, the recall lever reached by flying, how it flies again
        -- its worksite retired, then ``--y`` the box's low corner -- then
        the rule's own words and each chunk border."""
        rule = Bomber(3)
        laid = placed(rule)
        result = mock.Mock(blast=((6, -24, 0), (24, -8, 18)),
                           unjudged=["it crosses the chunk border x=16 in "
                                     "its flight: so"])
        result.name = "bomber"
        line = bomber.use(laid, rule, result)
        said = (
            "pull the launch lever at (8, 65, 9), standing on (8, 63, 10), "
            "and the engine flies 3 blocks out with its charge; the charge is "
            "primed in (15, 64, 9) as it lands beside the fuse at the far "
            "dock, and here it falls 80 blocks and bursts at y=-16: S, a "
            "static rule, never run, bounds the blast by the box (6, -24, "
            "0)..(24, -8, 18); the recall lever at (16, 65, 8) stands over "
            "the drop with nothing to stand on, so reach it by flying, and "
            "pulled it brings the engine home empty; to fly again once it is "
            "home, first retire this session's worksite -- python -m "
            "heaton_voxel worksite retire <world> bomber --delete, which "
            "removes the way back to before this build -- since the writer "
            "refuses a blast box that meets another worksite's box, then run "
            "this example again with --y 63, the low corner of the box the "
            "first line printed, and the writer lays it again at rest, its "
            "levers off and a new charge hung.")
        self.assertEqual(line, " ".join([
            said, " ".join(rule.describe(laid.frame).splitlines()),
            "It crosses the chunk border x=16 in its flight: so."]))
        self.assertIn("flies out east and back west.", line)
        # Burst points at two heights: a range.
        ranged = mock.Mock(blast=((6, 47, 0), (24, 67, 18)), unjudged=[])
        self.assertEqual(bomber.fall(laid, rule, ranged),
                         "falls 5 to 9 blocks and bursts between y=55 and "
                         "y=59")

    def test_a_site_that_fails_rule_s_is_refused(self):
        """No pit: the stone under the landing is no fall, so the writer
        refuses by rule S, exit 2, nothing written, with or without
        ``--write``."""
        directory, _ = self.scene()
        before = regions(directory)
        for write in ((), ("--write",)):
            with self.subTest(write=write):
                code, said, err = self.at(directory, "--distance", "3",
                                          *write)
                self.assertEqual(code, 2)
                self.assertEqual(said.splitlines(), [self.first(3)])
                self.assertTrue(err.startswith(
                    "error: machine 'bomber' cannot be written where it "
                    "stands: a charge it spends falls from (15, 64, 9), and "
                    "minecraft:stone stands at "), err)
                self.assertIn("rule S wants the 9 cells under that level "
                              "empty in the nine columns round it", err)
                self.assertLeftAsFound(directory, before)

    def test_a_floored_drop_must_be_fourteen_deep(self):
        """A drop with a floor: 13 cells under the priming cell bursts 13
        down, and its blast box reaches the session's protected ring four
        under the floor block, so the writer refuses it naming the ring's
        strip, nothing written; 14 is laid at ``run``, falling 14, and
        written it reads back at rest. :data:`bomber.DROP` is that 14."""
        self.assertEqual(bomber.DROP, 14)
        directory, _ = self.scene()
        pit(directory, 3, depth=13, floored=True)
        before = regions(directory)
        code, said, err = self.at(directory, "--distance", "3", "--write")
        self.assertEqual(code, 2, said)
        self.assertIn("error: machine 'bomber' cannot be written where it "
                      "stands: 3 faults, first: the blast box (6, 43, "
                      "0)..(24, 59, 18) meets protected zone 'beside the "
                      "bomber, north' at (6, 59, 3)..(20, 59, 4)", err)
        self.assertLeftAsFound(directory, before)
        directory, _ = self.scene()
        pit(directory, 3, depth=14, floored=True)
        code, said, err = self.at(directory, "--distance", "3", "--write")
        self.assertEqual((code, err), (0, ""), said)
        self.assertIn(f"proof: {RUN}: ", said)
        self.assertIn("primed in (15, 64, 9) as it lands beside the fuse at "
                      "the far dock, and here it falls 14 blocks and bursts "
                      "at y=50: S, a static rule, never run, bounds the "
                      "blast by the box (6, 42, 0)..(24, 58, 18);", said)
        self.assertSaved(directory, said, "bomber")
        self.assertStandsAtRest(directory, placed(Bomber(3)))

    def test_its_first_line_names_its_shells_site(self):
        """At (8, -1) the bare box is at class 8 and its obsidian shell,
        where the game ran it and its proof is read, is across a seam: the
        first line names the shell's residue and the shifts the writer's
        refusal names, and the session is refused there, nothing
        written."""
        at = (8, -1)
        rule = Bomber(3)
        laid = rule.turned(Frame((at[0], FLOOR, at[1]), "south"))
        self.assertEqual(str(lamp_switch.hash_class(
            laid.corner(), tuple(top - bottom + 1 for bottom, top in zip(
                *laid.box(volume=False))))), "class 8")
        directory, _ = self.scene()
        pit(directory, 3, at=at)
        before = regions(directory)
        shifts = ("(0, 0, 3), (0, 0, -8), (0, 65, 0), (0, -224, 0), (2009, "
                  "0, 0), (-6932, 0, 0)")
        code, said, err = self.main(directory, "--at", *map(str, at),
                                    "--distance", "3", "--write")
        self.assertEqual(code, 2)
        self.assertEqual(said.splitlines(), [
            "bomber at ((8, 63, -2), (16, 66, 3)), facing south: hash "
            "seamed, residue 0xffc08 at its obsidian shell's site, the box "
            "the game ran it in and its proof is read at; moved by any of "
            f"[{shifts}] the shell stands on an interior site, which a "
            f"verdict can cover; " + bomber.REAL])
        self.assertIn("this site is seamed, residue 0xffc08", err)
        self.assertIn(f"moved by {shifts.rsplit(', (', 1)[0]} or (-6932, 0, "
                      f"0) it stands on an interior site, in an obsidian "
                      f"shell", err)
        self.assertLeftAsFound(directory, before)

    def test_it_is_refused_without_a_worksites_builder(self):
        """The same placed bomber, over the same pit, written from a Builder
        no worksite made is refused -- and without ``allow_destruction``
        too -- nothing written: the example's session, whose builder is a
        worksite's, is the way to lay it."""
        directory = self.pitted(3)
        rule = Bomber(3)
        laid = placed(rule)
        before = regions(directory)
        b = Builder(MinecraftSave.load(directory))
        doorstep = laid.world_cell(rule.doorstep)
        with self.assertRaises(Refused) as caught:
            b.machine(laid, doorstep=doorstep, dig=True, name="bomber",
                      allow_destruction=True)
        self.assertIn("a destructive machine is built only from a "
                      "worksite's site.builder()", str(caught.exception))
        with self.assertRaises(NBTError) as caught:
            b.machine(laid, doorstep=doorstep, dig=True, name="bomber")
        self.assertIn("allow_destruction=True", str(caught.exception))
        with self.assertRaises(NBTError) as caught:
            lamp_switch.lay(directory, rule, *AT, label="bomber",
                            doorstep=rule.doorstep, name="bomber",
                            out=lambda line: None)
        self.assertIn("allow_destruction=True", str(caught.exception))
        self.assertLeftAsFound(directory, before)

    def test_a_dry_run_at_three_is_run_and_leaves_the_world(self):
        directory = self.pitted(3)
        before = regions(directory)
        code, said, err = self.at(directory, "--distance", "3")
        self.assertEqual((code, err), (0, ""), said)
        lines = said.splitlines()
        self.assertEqual(lines[0], self.first(3))
        self.assertIn(f"proof: {RUN}: ", said)
        self.assertIn("blast (S, a static rule, never run): its charge "
                      "bursts at y=-16, 80 under it at most; the box 8 round "
                      "it is (6, -24, 0)..(24, -8, 18)", lines)
        self.assertIn("flights: at rest", lines)
        self.assertTrue(any(line.startswith(
            "pull the launch lever at (8, 65, 9)") for line in lines))
        self.assertEqual(lines[-1], DRY)
        self.assertLeftAsFound(directory, before)

    def test_six_is_tiled_laid_again_writes_nothing_and_a_spent_one_rearms(
            self):
        """The default distance, 6, is written at ``tiled, 26.4.1``, saved,
        accepted and read back at rest. Laid again while its worksite
        stands, its blast box meets that worksite's box and it is refused;
        with that worksite retired, laid again with ``--y`` it writes
        nothing. Then found home again with its charge spent and both
        levers thrown, as a sortie leaves it, laid again -- that session's
        worksite retired too -- it is rearmed: its levers off and a new
        charge hung, at rest. With no ``--y`` the session stands on its
        dock and is refused."""
        directory = self.pitted(6)
        code, said, err = self.at(directory, "--write")
        self.assertEqual((code, err), (0, ""), said)
        self.assertEqual(said.splitlines()[0], self.first(6))
        self.assertIn(f"proof: {TILED}: ", said)
        self.assertIn("this count, 5, did not run", said)
        self.assertSaved(directory, said, "bomber")
        rule = Bomber(6)
        laid = placed(rule)
        self.assertStandsAtRest(directory, laid)
        floor = laid.box()[0][1]
        self.assertEqual(floor, FLOOR)
        # Its own worksite's box meets its blast box: refused.
        before = regions(directory)
        code, said, err = self.at(directory, "--y", str(floor), "--write",
                                  "--name", "early")
        self.assertEqual(code, 2)
        self.assertIn("meets worksite 'bomber''s box", err)
        self.assertLeftAsFound(directory, before, worksites=True)
        Worksite.retire(directory, "bomber", dry_run=False)
        self.assertLaidAgainWritesNothing(directory, "--y", str(floor))
        # Home again, its charge spent and its levers thrown.
        save = MinecraftSave.load(directory)
        charge = laid.world_cell(rule.CHARGE)
        save.set_block(*charge, AIR)
        levers = sorted(cell for cell, state in laid.world_cells().items()
                        if state.name == LEVER)
        self.assertEqual(len(levers), 2)
        for cell in levers:
            off = laid.world_cells()[cell]
            save.set_block(*cell, BlockState(off.name, {**off.properties,
                                                        "powered": "true"}))
        save.save()
        Worksite.retire(directory, "again", dry_run=False)
        code, said, err = self.at(directory, "--y", str(floor), "--write",
                                  "--name", "rearm")
        self.assertEqual((code, err), (0, ""), said)
        self.assertIn("\nflights: rearmed -- found home again with its charge "
                      "spent, and laid again at rest, its levers off and its "
                      "charge hung\n", said)
        self.assertRegex(said, r"facing south: 3 written, \d+ already "
                               r"standing")
        self.assertSaved(directory, said, "rearm")
        self.assertStandsAtRest(directory, laid)
        back = MinecraftSave.load(directory)
        self.assertEqual(back.get_block(*charge).name, "minecraft:tnt")
        for cell in levers:
            self.assertEqual(back.get_block(*cell).properties["powered"],
                             "false", cell)
        self.assertRefusedWithoutY(directory)


class SourceTests(unittest.TestCase):
    """No example spells an entity's id: each cart is its rule's, and the
    bomber's charge a block."""

    def test_no_example_spells_an_entity_id(self):
        ids = set(item_registry.ENTITY_IDS)
        paths = {i.split(":", 1)[1] for i in ids}
        for example in (unload_station, storage_hall, bomber):
            with self.subTest(example=example.__name__):
                with open(example.__file__, encoding="utf-8") as handle:
                    source = handle.read()
                spelled = set(re.findall(r"minecraft:[a-z0-9_/.]+", source))
                self.assertEqual(spelled & ids, set())
                found = [text for text in _code_strings(source)
                         if text in paths or text in ("minecraft",
                                                      "minecraft:")]
                self.assertEqual(found, [])


def _code_strings(source):
    """Every string constant in ``source``'s code, the pieces of its
    f-strings among them, but not its docstrings."""
    tree = ast.parse(source)
    docs = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef,
                             ast.AsyncFunctionDef)) and node.body:
            head = node.body[0]
            if (isinstance(head, ast.Expr)
                    and isinstance(head.value, ast.Constant)):
                docs.add(id(head.value))
    return [node.value for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and isinstance(node.value, str)
            and id(node) not in docs]


if __name__ == "__main__":
    unittest.main()
