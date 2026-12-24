"""Tests for the two examples that lay the later track's group 15, honey and
timber: ``examples/honey_station.py`` and ``examples/tree_farm.py``.

Each is one call of ``examples/lamp_switch.py``'s ``lay``, so the worksite,
the protected ring, the name guards, the take-out and the exit status are
that example's and held there; what is held here is what each adds -- the
rule it makes, handed to ``lay`` in the example's ``Laid``, and the
arguments it hands on; its first line, the honey station's ending that no
bee is written; its line after the result, written out literally where it
names world cells and read from the rule's own ``describe()`` where it says
the rest; the refusal each makes in its own words of a second session with
no ``--y``, naming the floor -- and that each session, over
``tests/machine_scene.py``'s 26.4.1 stone scene, reads the shipped verdict
table as the writer does, nothing patched. Both stand at (8, 8), the station
at hash class 0 and the farm at 11, both interior and both ``run, 26.4.1``.

* a dry run says the first line, the proof and the line after the result,
  and leaves the world's files byte for byte;
* the station laid again with ``--y`` over a hive with bees in it and one at
  its door writes nothing and leaves both; with no ``--y`` it is refused,
  whatever the owner's bees are at;
* the farm laid again with ``--y`` over a standing tree, the rack full,
  emptied or part emptied, writes nothing, and with no ``--y`` is refused,
  naming the floor under the lowest log, one broken to start it again
  included; with no tree standing it is laid again with none;
* each at a seamed site is the writer's refusal, the first line naming the
  shifts.

A tree stood by hand is saved with its heightmaps rebuilt, as the game
leaves them, or the ground at ``--at`` would read as it did before the tree.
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

import honey_station  # noqa: E402
import lamp_switch  # noqa: E402
import tree_farm  # noqa: E402

from heaton_voxel.craft.build.machines.apiary import (  # noqa: E402
    HoneyStation)
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    site_class)
from heaton_voxel.craft.build.machines.stock import BEE  # noqa: E402
from heaton_voxel.craft.build.machines.timber import TreeFarm  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase, regions  # noqa: E402
from tests.test_group15_parts import bees, hive_of  # noqa: E402
from tests.test_tree_farm import (  # noqa: E402
    AIR, LOG, SAPLING, STANDING_LOG, laid, racked, tree)

#: What the shipped table says of a machine the game ran.
RUN = "run, 26.4.1"

#: What a dry run says last.
DRY = "dry run: nothing was saved"

#: How the writer refuses a positional machine at a seamed residue it did
#: not run at.
SEAMED = ("has not been run in the game as it would stand here -- static, "
          "26.4.1: this site is seamed")


def _site(placed):
    """``scenario.site_class`` of a placed circuit's site."""
    low, high = placed.box(volume=False)
    size = tuple(top - bottom + 1 for bottom, top in zip(low, high))
    return site_class(placed.corner(), size)


class _SessionCase:
    """What the two examples' tests share. A mixin, no test case itself:
    each class names its example, its rule and what it says first."""

    #: The example module under test, its rule's class and its label.
    example = None
    RULE = None
    LABEL = ""
    #: The doorstep it hands ``lay``.
    DOORSTEP = None
    #: The column ``--at`` names, and the hash class of the site there.
    AT = (8, 8)
    CLASS = None
    #: The whole first line of a session there.
    FIRST = ""
    #: A ``--at`` whose site is seamed, and how the first line there begins
    #: and ends.
    SEAM_AT = None
    SEAM_FIRST = ""
    SEAM_ENDS = ""

    @property
    def name(self) -> str:
        return self.LABEL.replace(" ", "-")

    def placed(self, frame=None):
        return self.RULE().turned(
            frame or Frame((self.AT[0], FLOOR, self.AT[1]), "south"))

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

    def at(self, directory, *argv, at=None) -> tuple:
        """:meth:`main` over ``directory`` at ``at``, :data:`AT` by
        default."""
        return self.main(directory, "--at", *map(str, at or self.AT), *argv)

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

    def written(self):
        """A fresh scene with the machine written at :data:`AT` by a
        session of the example's defaults, saved, accepted and read back at
        rest: its directory and the placed machine."""
        directory, _ = self.scene()
        code, said, err = self.at(directory, "--write")
        self.assertEqual((code, err), (0, ""), said)
        self.assertSaved(directory, said, self.name)
        placed = self.placed()
        back = MinecraftSave.load(directory)
        self.assertEqual(placed.verify(back, at_rest=True), [])
        self.assertEqual({cell: back.get_block(*cell).canonical()
                          for cell in placed.world_cells()},
                         placed.world_cells())
        return directory, placed

    def assertWritesNothing(self, directory, placed, *argv, name="again"):
        """A session over ``directory`` with ``argv`` under ``name`` saves
        with nothing written and every region and entity file as it was;
        what it said."""
        before = regions(directory)
        code, said, err = self.at(directory, *argv, "--name", name,
                                  "--write")
        self.assertEqual((code, err), (0, ""), said)
        low, high = placed.box()
        self.assertIn(f"machine {name!r} at {low}..{high}, facing south: 0 "
                      f"written, ", said)
        self.assertIn("the session changed 0 blocks", said)
        self.assertIn(f"proof: {RUN}: ", said)
        self.assertSaved(directory, said, name)
        self.assertLeftAsFound(directory, before, worksites=True)
        return said

    def assertRefusedWithNoY(self, directory, words):
        """A session with no ``--y`` over ``directory``, dry or not: exit 2
        and ``words`` the whole refusal, nothing said before it, nothing
        written, no worksite of its name left."""
        before = regions(directory)
        for write in ((), ("--write",)):
            with self.subTest(write=write):
                self.assertEqual(
                    self.at(directory, "--name", "third", *write),
                    (2, "", f"error: {words}. Nothing was written\n"))
                self.assertLeftAsFound(directory, before, worksites=True)
                self.assertFalse(os.path.exists(os.path.join(
                    directory, "worksites", "third")))

    # -- the tests both examples share --------------------------------------

    def test_its_session_is_the_lamp_switchs(self):
        """``run`` is one call of ``lay``: a function making the example's
        ``Laid``, whose casing and turn are the rule's; its label, its
        doorstep, ``then`` making the line after the result, every other
        argument handed on; its defaults name the worksite after its label
        and give no proof."""
        self.assertIs(self.example.lay, lamp_switch.lay)
        self.assertIs(self.example.exit_status, lamp_switch.exit_status)
        calls = []

        def recorded(world, rule, x, z, **keywords):
            calls.append((world, rule, x, z, keywords))
            return {"problems": []}

        with mock.patch.object(self.example, "lay", recorded):
            found = self.example.run(
                "a world", 3, 4, y=70, facing="north", mirrored=True,
                write=True, name="n2", dimension="minecraft:the_nether",
                out=print)
            default = self.main("a world", "--at", "5", "6")
            asked = self.main("a world", "--at", "5", "6", "--y", "70",
                              "--facing", "west", "--mirrored", "--write",
                              "--name", "n3")
        self.assertEqual(found, {"problems": []})
        self.assertEqual((default, asked), ((0, "", ""),) * 2)
        (world, rule, x, z, keywords), (_, _, *there, defaults), (
            _, _, _, _, given) = calls
        self.assertEqual((world, x, z, there), ("a world", 3, 4, [5, 6]))
        made = rule()
        self.assertIsInstance(made, self.example.Laid)
        self.assertEqual((made.rule, made.casing),
                         (self.RULE(), self.RULE().casing))
        # Given a --y, the turn is the rule's, nothing read.
        frame = Frame((1, 2, 3), "west", mirrored=True)
        self.assertEqual(made.turned(frame).world_cells(),
                         self.placed(frame).world_cells())
        placed = self.placed(frame)
        self.assertEqual(keywords.pop("then")(placed),
                         self.example.use(placed, self.RULE(), name="n2"))
        self.assertTrue(callable(keywords.pop("out")))
        self.assertEqual(keywords, {
            "label": self.LABEL, "doorstep": self.DOORSTEP, "y": 70,
            "facing": "north", "mirrored": True, "write": True,
            "name": "n2", "dimension": "minecraft:the_nether"})
        self.assertEqual({key: defaults[key] for key in (
            "y", "facing", "mirrored", "write", "name")}, {
            "y": None, "facing": "south", "mirrored": False, "write": False,
            "name": self.name})
        self.assertEqual({key: given[key] for key in (
            "y", "facing", "mirrored", "write", "name")}, {
            "y": 70, "facing": "west", "mirrored": True, "write": True,
            "name": "n3"})
        for absent in ("proof", "then_result", "allow_destruction"):
            self.assertNotIn(absent, defaults)

    def test_it_offers_no_proof_and_no_casing(self):
        """The game ran each on stone, and no static check writes either:
        a layout it did not run is the writer's refusal, never an
        option."""
        for option in ("--proof", "--casing"):
            with self.subTest(option=option):
                code, said, err = self.main("a world", "--at", "8", "8",
                                            option, "x")
                self.assertEqual((code, said), (2, ""))
                self.assertIn(f"unrecognized arguments: {option} x", err)

    def test_a_dry_run_says_its_lines_and_leaves_the_world(self):
        """At (8, 8): exit 0, the first line, the proof, the line after the
        result as ``use`` makes it, the dry run's last line, and the world's
        files byte for byte."""
        self.assertEqual(_site(self.placed()), self.CLASS)
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.at(directory)
        self.assertEqual((code, err), (0, ""), said)
        lines = said.splitlines()
        self.assertEqual(lines[0], self.FIRST)
        self.assertIn(f"proof: {RUN}: ", said)
        self.assertIn(self.example.use(self.placed(), self.RULE()), lines)
        self.assertEqual(lines[-1], DRY)
        self.assertLeftAsFound(directory, before)

    def test_turned_it_is_written_at_run(self):
        """Every side it can face, one of them mirrored: the doorstep and
        the walk from it turn with it."""
        directory, _ = self.scene()
        for facing, hand in (("west", ("--mirrored",)), ("north", ()),
                             ("east", ())):
            with self.subTest(facing=facing):
                code, said, err = self.at(directory, "--facing", facing,
                                          *hand, at=(20, 20))
                self.assertEqual((code, err), (0, ""), said)
                turned = f"{facing} mirrored" if hand else facing
                self.assertIn(f", facing {turned}, on ",
                              said.splitlines()[0])
                self.assertIn(f"proof: {RUN}: ", said)

    def test_its_line_says_the_rest_in_the_rules_words(self):
        """What the line says itself it leaves out of the rule's
        ``describe()``, and nothing else."""
        rule = self.RULE()
        said = self.example.described(rule)
        lines = rule.describe().splitlines()
        self.assertTrue(self.example.use(self.placed(), rule).endswith(said))
        left_out = [line for line in lines if line not in said]
        self.assertEqual(len(left_out), len(self.example._NOT_SAID))
        for line, start in zip(left_out, self.example._NOT_SAID):
            self.assertTrue(line.startswith(start), line)

    def test_at_a_seamed_site_it_is_the_writers_refusal(self):
        """The first line names the shifts onto an interior site, and the
        writer refuses: exit 2, nothing written."""
        x, z = self.SEAM_AT
        self.assertIsNone(_site(self.placed(Frame((x, FLOOR, z), "south"))))
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.at(directory, "--write", at=self.SEAM_AT)
        self.assertEqual(code, 2, said + err)
        first = said.splitlines()[0]
        self.assertTrue(first.startswith(self.SEAM_FIRST), first)
        self.assertTrue(first.endswith(self.SEAM_ENDS), first)
        self.assertTrue(err.startswith(
            f"error: machine {self.name!r} {SEAMED}"), err)
        self.assertLeftAsFound(directory, before)


class HoneyStationExampleTests(_SessionCase, MachineSceneCase):
    """``examples/honey_station.py``: its local ``(0, 0, 0)`` in the column
    (8, 8), the box from (8, 64, 8) to (10, 66, 12)."""

    example = honey_station
    RULE = HoneyStation
    LABEL = "honey station"
    DOORSTEP = HoneyStation.CHEST_STAND
    CLASS = 0
    FIRST = ("honey station at ((8, 64, 8), (10, 66, 12)), facing south, on "
             "minecraft:stone: hash class 0; it is laid empty, no bee "
             "written: bring up to three bees and let them in by the hive's "
             "front, and plant flowers near it")
    SEAM_AT = (8, -2)
    SEAM_FIRST = ("honey station at ((8, 64, -2), (10, 66, 2)), facing "
                  "south, on minecraft:stone: hash seamed, residue 0x00046; "
                  "moved by any of [(0, 0, 1), ")
    SEAM_ENDS = f"; {honey_station.EMPTY}"

    LAID_BEFORE = ("a honey station laid before stands at --at, its hive at "
                   "(8, 65, 11) and its dispenser at (9, 65, 11), on the "
                   "floor at y 63; name --y 63, the floor it stands on, "
                   "under a --name no session over it has used")

    def stand(self, directory, placed, *, home=False, door=False):
        """The station's hive given bees where ``home``, and one spawned at
        its door where ``door``, saved."""
        save = MinecraftSave.load(directory)
        if home:
            hive_of(save, placed.world_cell(HoneyStation.HIVE)).update(bees())
        if door:
            x, y, z = placed.world_cell(HoneyStation.DOOR)
            self.assertTrue(save.spawn_entity(BEE, x + 0.5, y + 0.3, z + 0.5))
        save.save()

    def test_its_line_names_the_bees_the_shears_and_the_chest(self):
        placed = self.placed()
        line = honey_station.use(placed, HoneyStation())
        self.assertEqual(line, (
            "bring bees, up to three, and let them into the hive at (8, 65, "
            "11) by its south front, through (8, 65, 12), which must stay "
            "open, and plant flowers within reach of them; each time they "
            "fill the hive the dispenser at (9, 65, 11) cuts it and three "
            "honeycomb go into the chest at (8, 64, 12), opened standing on "
            "(8, 63, 13); no bee is angered; the dispenser is laid holding 1 "
            "pair of shears, 238 cuts a pair: put more in by hand from (9, "
            "65, 12), on its south side, up to nine pairs, before the last "
            "one breaks: if the dispenser has run out with the hive full, "
            "fresh shears alone do not start it again, so put a pair in, "
            "then break the dust at (10, 65, 10) and lay it back; a second "
            "session over this station names --y 63, one under the low "
            "corner of the "
            "box the first line printed, since once it stands the ground "
            "here is its own casing, and another --name -- "
            "honey-station-again, say -- since under honey-station it finds "
            "its own saved build as drift and is refused, and is best run at "
            "night. " + honey_station.described(HoneyStation())))
        self.assertEqual(placed.box()[0][1], FLOOR + 1)
        # Of the weather and the night, in the rule's words.
        self.assertIn("the bees stay in at night and while it rains anywhere "
                      "in the overworld", line)
        self.assertIn("Run a second session at night", line)

    def test_its_line_in_another_frame(self):
        """The cell more shears go in from is beside the dispenser on the
        side its port names, whatever the turn, and open."""
        for facing, mirrored in (("west", True), ("north", False)):
            with self.subTest(facing=facing):
                placed = self.placed(Frame((30, FLOOR, 30), facing,
                                           mirrored=mirrored))
                line = honey_station.use(placed, HoneyStation(), name="hum")
                port = placed.world_ports()["shears"]
                step = {"east": (1, 0, 0), "west": (-1, 0, 0),
                        "north": (0, 0, -1), "south": (0, 0, 1)}[port.face]
                beside = tuple(a + b for a, b in zip(port.cell, step))
                self.assertNotIn(beside, placed.world_cells())
                self.assertIn(f"from {beside}, on its {port.face} side", line)
                for local in (HoneyStation.HIVE, HoneyStation.DOOR,
                              HoneyStation.CHEST, HoneyStation.CHEST_STAND):
                    self.assertIn(str(placed.world_cell(local)), line)
                self.assertIn("--name -- hum-again, say -- since under hum ",
                              line)

    def test_laid_again_over_its_bees_it_writes_nothing(self):
        """Bees at home and one at the door: a second session with ``--y``
        writes nothing, counts the one at the door and leaves both."""
        directory, placed = self.written()
        self.stand(directory, placed, home=True, door=True)
        said = self.assertWritesNothing(directory, placed, "--y", str(FLOOR))
        self.assertEqual(said.splitlines()[0], self.FIRST)
        self.assertIn("livestock, left as they stand: 1 animal in its pens",
                      said.splitlines())
        back = MinecraftSave.load(directory)
        hive = hive_of(back, placed.world_cell(HoneyStation.HIVE))
        self.assertEqual(hive["bees"], bees()["bees"])
        door = placed.world_cell(HoneyStation.DOOR)
        self.assertEqual([entry[0] for entry in back.entities_in(
            door, door).entities], [BEE])

    def test_with_no_y_a_second_session_is_refused_in_its_own_words(self):
        """Over the station as it was laid, and over one with bees at home
        and at the door."""
        directory, placed = self.written()
        self.assertRefusedWithNoY(directory, self.LAID_BEFORE)
        self.stand(directory, placed, home=True, door=True)
        self.assertRefusedWithNoY(directory, self.LAID_BEFORE)

    def test_a_bee_beside_it_is_the_writers_refusal(self):
        """Why a second session is best run at night: a bee over the hive,
        outside the station's own cells, is refused by name."""
        directory, placed = self.written()
        save = MinecraftSave.load(directory)
        x, y, z = placed.world_cell((0, 2, 3))
        self.assertTrue(save.spawn_entity(BEE, x + 0.5, y + 0.3, z + 0.5))
        save.save()
        before = regions(directory)
        code, said, err = self.at(directory, "--y", str(FLOOR), "--name",
                                  "again", "--write")
        self.assertEqual(code, 2, said)
        self.assertEqual(said.splitlines(), [self.FIRST])
        self.assertIn(BEE, err)
        self.assertLeftAsFound(directory, before, worksites=True)

    def test_with_no_y_a_station_of_another_turn_is_named_with_its_turn(self):
        """A session asked for another facing or hand than the station it
        would stand over has: the floor and the turn to name, and named so
        a second session writes nothing."""
        directory, placed = self.written()
        before = regions(directory)
        for turn in (("--facing", "west"), ("--mirrored",),
                     ("--facing", "north", "--mirrored")):
            with self.subTest(turn=turn):
                code, said, err = self.at(directory, *turn)
                self.assertEqual((code, said), (2, ""))
                self.assertIn(self.LAID_BEFORE.split("; name")[0], err)
                self.assertIn(
                    "name --y 63, the floor it stands on and --facing south, "
                    "without --mirrored, as it was laid, under a --name no "
                    "session over it has used. Nothing was written", err)
                self.assertLeftAsFound(directory, before, worksites=True)
        self.assertWritesNothing(directory, placed, "--y", str(FLOOR),
                                 "--facing", "south")

    def test_laid_before_finds_a_station_in_any_frame(self):
        """None on bare ground; a station of each of the eight turns is
        found from its floor or the ground over it, in its own frame and
        from one facing south."""
        _, save = self.scene()
        rule = HoneyStation()
        self.assertIsNone(honey_station.laid_before(
            save, rule, Frame((30, FLOOR, 30), "south")))
        for facing in ("south", "west", "north", "east"):
            for mirrored in (False, True):
                there = Frame((30, FLOOR, 30), facing, mirrored=mirrored)
                placed = rule.turned(there)
                for cell, state in placed.world_cells().items():
                    save.set_block(*cell, state)
                want = (there, [placed.world_cell(local)
                                for local in honey_station.MARKERS])
                for asked in (
                        there,
                        Frame((30, FLOOR + 2, 30), facing, mirrored=mirrored),
                        Frame((30, FLOOR + 1, 30), "south")):
                    with self.subTest(facing=facing, mirrored=mirrored,
                                      asked=asked):
                        self.assertEqual(honey_station.laid_before(
                            save, rule, asked), want)
                for cell in placed.world_cells():
                    save.set_block(*cell, AIR)


class TreeFarmExampleTests(_SessionCase, MachineSceneCase):
    """``examples/tree_farm.py``: its sapling in the column (8, 8), the box
    from (4, 63, 6) to (12, 72, 12), its lowest row the floor."""

    example = tree_farm
    RULE = TreeFarm
    LABEL = "tree farm"
    DOORSTEP = (-1, -1, -3)
    CLASS = 11
    FIRST = ("tree farm at ((4, 63, 6), (12, 72, 12)), facing south, on "
             "minecraft:stone: hash class 11")
    SEAM_AT = (8, -1)
    SEAM_FIRST = ("tree farm at ((4, 63, -3), (12, 72, 3)), facing south, on "
                  "minecraft:stone: hash seamed, residue 0xffc62; moved by "
                  "any of [(0, 0, 2), ")
    SEAM_ENDS = "it stands on an interior site, which a verdict can cover"

    def stand(self, directory, placed, *layers, lit=True):
        """The farm's cells as ``layers``, ``{local cell: block}``, leave
        them, a standing trunk's signal on where ``lit``, saved with the
        heightmaps rebuilt."""
        save = MinecraftSave.load(directory)
        for cell, state in laid(placed, *layers, lit=lit).items():
            if save.get_block(*cell).canonical() != state.canonical():
                save.set_block(*cell, state)
        save.rebuild_heightmaps(*placed.box())
        save.save()

    def refusal(self, lowest: int, top: int, floor: int = FLOOR) -> str:
        return (f"a birch stands at --at, its lowest log at (8, {lowest}, "
                f"8), so the ground there is the top of its trunk, y {top}, "
                f"and no floor; if it grew in a tree farm laid before, name "
                f"--y {floor}, the floor under that log, under a --name no "
                f"session over it has used, and if it is no farm's, fell it "
                f"first")

    def test_its_line_says_how_it_is_worked(self):
        placed = self.placed()
        line = tree_farm.use(placed, TreeFarm())
        self.assertEqual(line, (
            "use bone meal on the birch sapling at (8, 64, 8), or leave it "
            "about a quarter of an hour at the game's own random tick speed "
            "of 3, three times that at 1, and the grown trunk "
            "switches the bank beside it, which pushes the whole trunk one "
            "block into the rack, in under a second, and goes home; plant "
            "the next at (8, 64, 8), on the coarse dirt, standing "
            "on (7, 63, 7), under the leaves; "
            "harvest the logs from the rack, (5, 64, 8)..(7, 70, 8), by its "
            "open sides: it holds three trunks, and with it full the fourth "
            "tree stands, though the top logs of one taller than those "
            "stored still go in; to start it again take every log out of "
            "the rack, "
            "then break the standing trunk's lowest log, at (8, 64, 8), and "
            "set a birch log back there; keep flowers at least three blocks "
            "from the sapling, since one nearer can give the tree a bee "
            "nest, which no piston moves; a second session over this farm "
            "names --y 63, the low corner of the box the first line printed, "
            "since with a tree standing the ground here is the top of its "
            "trunk, and another --name -- tree-farm-again, say -- since "
            "under tree-farm it finds its own saved build as drift and is "
            "refused; pick up any loose sapling or log lying in the farm "
            "before it, or wait five minutes for them to vanish. "
            + tree_farm.described(TreeFarm())))
        self.assertEqual(placed.box()[0][1], FLOOR)

    def test_its_line_in_another_frame(self):
        placed = self.placed(Frame((30, FLOOR, 30), "west", mirrored=True))
        line = tree_farm.use(placed, TreeFarm(), name="birches")
        port = placed.world_ports()["plant"]
        self.assertIn(f"sapling at {port.cell}, or leave", line)
        self.assertIn(f"standing on {port.stand}", line)
        rack = [placed.world_cell(cell) for column in TreeFarm.RACK
                for cell in column]
        self.assertIn(f"the rack, {min(rack)}..{max(rack)}, by", line)
        self.assertIn("birches-again, say -- since under birches it", line)
        # No side of the unturned farm is said of a turned one.
        for side in ("north", "south", "east", "west"):
            self.assertNotIn(f" {side}", line)

    def test_laid_again_over_a_standing_tree_it_writes_nothing(self):
        """With ``--y``, a tree standing over a full rack, over that rack
        emptied, and over one part emptied: nothing written, every log and
        leaf counted and left."""
        full = racked(5, 5, 5)
        for what, height, rack in (
                ("full", 5, full), ("emptied", 7, {}),
                ("part emptied", 6, {cell: block for cell, block
                                     in full.items() if cell[1] > 2})):
            with self.subTest(rack=what):
                directory, placed = self.written()
                grown = {**tree(height), **rack}
                self.stand(directory, placed, grown)
                said = self.assertWritesNothing(directory, placed, "--y",
                                                str(FLOOR))
                self.assertEqual(said.splitlines()[0], self.FIRST)
                self.assertIn(f"grown, left as they stand: {len(grown)} cells "
                              f"holding what its rule lets grow there",
                              said.splitlines())

    def test_with_no_y_a_standing_tree_is_refused_in_its_own_words(self):
        """The ground at ``--at`` is the trunk's top, whatever the rack
        holds: refused, naming the floor under the lowest log -- and the
        farm's own floor still where that log was broken to start a full
        rack again, the spot bare or a sapling in it."""
        for what, height, over, lowest in (
                ("full", 5, racked(5, 5, 5), 64),
                ("emptied", 7, {}, 64),
                ("lowest log broken", 5, {(0, 0, 0): AIR}, 65),
                ("a sapling in its place", 5, {(0, 0, 0): SAPLING}, 65)):
            with self.subTest(tree=what):
                directory, placed = self.written()
                self.stand(directory, placed, tree(height), over,
                           lit=lowest == 64)
                self.assertRefusedWithNoY(directory, self.refusal(
                    lowest, FLOOR + height))

    def test_with_no_tree_standing_it_needs_no_y(self):
        """A sapling in its spot, logs in the rack and leaves left hanging
        over the farm: the ground at ``--at`` is the coarse dirt still, so a
        second session with no ``--y`` writes nothing. With the spot bare it
        plants, one block, and leaves the rack."""
        directory, placed = self.written()
        leaves = {cell: block for cell, block in tree(5).items()
                  if block != STANDING_LOG}
        self.stand(directory, placed, racked(5, 7), leaves, lit=False)
        self.assertWritesNothing(directory, placed)
        self.stand(directory, placed, racked(5, 7), leaves,
                   {(0, 0, 0): AIR}, lit=False)
        code, said, err = self.at(directory, "--name", "planted", "--write")
        self.assertEqual((code, err), (0, ""), said)
        self.assertIn("facing south: 1 written, ", said)
        self.assertIn("the session changed 1 blocks", said)
        back = MinecraftSave.load(directory)
        self.assertEqual(back.get_block(8, 64, 8).name, SAPLING)
        self.assertEqual(back.get_block(6, 64, 8).name, LOG)

    def test_a_loose_sapling_is_the_writers_refusal(self):
        """What its line says to pick up before a second session."""
        directory, _ = self.written()
        save = MinecraftSave.load(directory)
        self.assertTrue(save.spawn_entity("minecraft:item", 7.5, 64.0, 9.5))
        save.save()
        before = regions(directory)
        code, said, err = self.at(directory, "--y", str(FLOOR), "--name",
                                  "again", "--write")
        self.assertEqual(code, 2, said)
        self.assertIn("minecraft:item", err)
        self.assertLeftAsFound(directory, before, worksites=True)

    def test_standing_trunk_reads_birch_alone(self):
        """No birch log at the top, none found: bare ground, an oak's
        trunk, a birch's leaf. A trunk over a gap names the first block
        under it."""
        _, save = self.scene()
        self.assertIsNone(tree_farm.standing_trunk(save, 30, FLOOR, 30))
        for x, block in ((30, "minecraft:oak_log"),
                         (32, "minecraft:birch_leaves")):
            save.set_block(x, FLOOR + 1, 30, block)
            self.assertIsNone(tree_farm.standing_trunk(
                save, x, FLOOR + 1, 30))
        for y in (66, 67, 68):
            save.set_block(34, y, 30, STANDING_LOG)
        self.assertEqual(tree_farm.standing_trunk(save, 34, 68, 30),
                         (66, FLOOR))


if __name__ == "__main__":
    unittest.main()
