"""Tests for the three examples that lay the later track's group 14,
chickens, cows and sheep: ``examples/chicken_cooker.py``,
``examples/cramming_pen.py`` and ``examples/shear_station.py``.

Each is one call of ``examples/lamp_switch.py``'s ``lay``, so the worksite,
the protected ring, the name guards, the take-out and the exit status are
that example's and held there; what is held here is what each adds -- the
rule it makes, handed to ``lay`` in the example's ``Laid``, and the
arguments it hands on; its first line, which ends saying the machine is
laid empty and how the animals come in (the cooker that its lava is real,
the station to take the lead off); its line after the result, written out
literally where it names world cells and read from the rule's own
``describe()`` where it says the rest; the refusals it makes in its own
words -- a second session with no ``--y`` over a machine laid before, and
the station's ``--shears`` past the one pair the game ran -- and that each
session, over ``tests/machine_scene.py``'s 26.4.1 stone scene, reads the
shipped verdict table as the writer does, nothing patched. All three stand
at (8, 8): the cooker's box at hash class 15 and the station's at 0, both
interior, both ``run, staged, 26.4.1``; the pen's at 14, a verdict of it
covering every site since it holds no dust, ``run, 26.4.1``.

For each (:class:`ChickenCookerExampleTests`,
:class:`CrammingPenExampleTests`, :class:`ShearStationExampleTests`):

* its session is the lamp switch's, the chest's stand its doorstep, no
  ``then``, no ``proof``; it offers no ``--proof`` and no ``--casing``;
* a dry run at (8, 8) says the first line, the proof and the line after
  the result, and leaves the world's files byte for byte;
* written, then laid again with ``--y`` under another name, it writes
  nothing, and an animal of its kind standing in a pen is left there and
  counted; with no ``--y`` it is refused in the session's own words,
  naming the floor, exit 2, nothing written;
* ``laid_before`` finds nothing on bare ground and finds a machine laid in
  another frame where that frame looks;
* the cooker and the station at a seamed site are the writer's refusal,
  the first line naming the shifts; the pen there is written as anywhere.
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

import chicken_cooker  # noqa: E402
import cramming_pen  # noqa: E402
import lamp_switch  # noqa: E402
import shear_station  # noqa: E402

from heaton_voxel.craft.build.machines.cooker import (  # noqa: E402
    ChickenCooker)
from heaton_voxel.craft.build.machines.pens import CrammingPen  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    site_class)
from heaton_voxel.craft.build.machines.shears import (  # noqa: E402
    ShearStation)
from heaton_voxel.craft.build.machines.stock import (  # noqa: E402
    COW, HEN, SHEARS, SHEEP)
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.nbt import TagCompound, TagInt, TagString  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase, regions  # noqa: E402

#: What the shipped table says of a staged machine the game ran, and of one
#: it ran with no stage.
STAGED = "run, staged, 26.4.1"
RUN = "run, 26.4.1"

#: What a dry run says last.
DRY = "dry run: nothing was saved"

#: How a session's first line goes on for a machine holding no dust and no
#: piston.
ANY_SITE = ("; it holds no dust and no piston, so a verdict of it covers "
            "every site")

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
    """What the three examples' tests share. A mixin, no test case itself:
    each class names its example, its rule, what it says first and the
    animal its pens hold."""

    #: The example module under test.
    example = None
    #: Its label, and so -- hyphenated -- its default name.
    LABEL = ""
    #: The column ``--at`` names.
    AT = (8, 8)
    #: What a session at :data:`AT` says first, before the example's own
    #: words of an empty machine.
    FIRST = ""
    #: What the writer says of its proof there.
    PROOF = ""
    #: The hash class of its site at :data:`AT`.
    CLASS = None
    #: The animal its pens hold, and the local cell one is stood in.
    ANIMAL = ""
    PEN = None
    #: How the session's refusal of a second session with no ``--y``
    #: begins.
    LAID_BEFORE = ""

    def rule(self):
        raise NotImplementedError

    @property
    def name(self) -> str:
        return self.LABEL.replace(" ", "-")

    def placed(self, rule=None, frame=None):
        return (rule or self.rule()).turned(
            frame or Frame((self.AT[0], FLOOR, self.AT[1]), "south"))

    def first(self) -> str:
        return f"{self.FIRST}; {self.example.EMPTY}"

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
                      worksites=False, at=None):
        """``argv`` after the world and ``--at``: exit 2, an error
        beginning ``error: words``, ``said`` the whole of stdout where it
        is a string and its first line where it is a tuple of one, and the
        world as it was."""
        before = regions(directory)
        code, out, err = self.at(directory, *argv, at=at)
        self.assertEqual(code, 2, out + err)
        self.assertTrue(err.startswith(f"error: {words}"), err)
        if isinstance(said, tuple):
            self.assertEqual(out.splitlines()[0], said[0])
        else:
            self.assertEqual(out, said)
        self.assertLeftAsFound(directory, before, worksites=worksites)
        return err

    def written(self):
        """A fresh scene with the machine written at :data:`AT` by a
        session of the example's defaults, saved, accepted and read back
        at rest: its directory and the placed machine."""
        directory, _ = self.scene()
        code, said, err = self.at(directory, "--write")
        self.assertEqual((code, err), (0, ""), said)
        self.assertSaved(directory, said, self.name)
        placed = self.placed()
        self.assertStandsAtRest(directory, placed)
        return directory, placed

    # -- the tests every example shares -------------------------------------

    def test_its_session_is_the_lamp_switchs(self):
        """``run`` is one call of ``lay``: a function making the rule,
        handed on as the example's ``Laid`` whose casing and turn are the
        rule's, its label, the chest's stand as the doorstep, the first
        line said through ``out``, ``then_result`` making the line after
        the result, every other argument handed on; its defaults name the
        worksite after its label, and give no proof and no ``then``."""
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
        self.assertEqual(found, {"problems": []})
        self.assertEqual(default, (0, "", ""))
        (world, rule, x, z, keywords), (_, _, _, _, defaults) = calls
        self.assertEqual((world, x, z), ("a world", 3, 4))
        laid = rule()
        self.assertIsInstance(laid, self.example.Laid)
        self.assertEqual(laid.rule, self.rule())
        self.assertEqual(laid.casing, self.rule().casing)
        # Given a --y, the turn is the rule's, nothing read.
        frame = Frame((1, 2, 3), "west", mirrored=True)
        self.assertEqual(laid.turned(frame).world_cells(),
                         self.rule().turned(frame).world_cells())
        self.assertTrue(callable(keywords.pop("then_result")))
        self.assertTrue(callable(keywords.pop("out")))
        self.assertEqual(keywords, {
            "label": self.LABEL, "doorstep": type(self.rule()).CHEST_STAND,
            "y": 70, "facing": "north", "mirrored": True, "write": True,
            "name": "n2", "dimension": "minecraft:the_nether"})
        self.assertEqual(defaults["name"], self.name)
        self.assertIsNone(defaults["y"])
        self.assertFalse(defaults["write"])
        for absent in ("proof", "then", "allow_destruction"):
            self.assertNotIn(absent, defaults)

    def test_it_offers_no_proof_and_no_casing(self):
        """No example takes ``--proof``, and none of these ``--casing``:
        the game ran each on stone, and a layout below what it ran is the
        writer's refusal, never an option."""
        for option in ("--proof", "--casing"):
            with self.subTest(option=option):
                code, said, err = self.main("a world", "--at", "8", "8",
                                            option, "x")
                self.assertEqual((code, said), (2, ""))
                self.assertIn(f"unrecognized arguments: {option} x", err)

    def test_its_site_here(self):
        self.assertEqual(_site(self.placed()), self.CLASS)

    def test_a_dry_run_says_it_is_laid_empty_and_leaves_the_world(self):
        """At (8, 8): exit 0, the first line ending with the example's
        words of an empty machine, the proof, the line after the result as
        :func:`use` makes it, the dry run's last line, and the world's
        files byte for byte."""
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.at(directory)
        self.assertEqual((code, err), (0, ""), said)
        lines = said.splitlines()
        self.assertEqual(lines[0], self.first())
        self.assertIn(f"proof: {self.PROOF}: ", said)
        self.assertEqual(lines[-1], DRY)
        self.assertNotIn("livestock", said)
        rule = self.rule()
        line = self.example.use(self.placed(rule), rule,
                                mock.Mock(unjudged=[]))
        self.assertIn(line, lines)
        self.assertLeftAsFound(directory, before)

    def test_laid_again_with_y_writes_nothing_and_leaves_its_animal(self):
        """Written at (8, 8), saved, accepted and read back at rest; an
        animal of its kind stood in a pen; a second session with ``--y``
        under another name writes nothing, leaves the animal where it
        stands and counts it, and leaves every file as it was."""
        directory, placed = self.written()
        cell = placed.world_cell(self.PEN)
        save = MinecraftSave.load(directory)
        self.assertTrue(save.spawn_entity(self.ANIMAL, cell[0] + 0.5,
                                          float(cell[1]), cell[2] + 0.5))
        save.save()
        before = regions(directory)
        again = f"{self.name}-again"
        code, said, err = self.at(directory, "--y", str(FLOOR), "--name",
                                  again, "--write")
        self.assertEqual((code, err), (0, ""), said)
        self.assertEqual(said.splitlines()[0], self.first())
        self.assertIn(f"machine {again!r} at {placed.box()[0]}.."
                      f"{placed.box()[1]}, facing south: 0 written, "
                      f"{len(placed.world_cells())} already standing, 0 "
                      f"cleared", said)
        self.assertIn("livestock, left as they stand: 1 animal in its pens",
                      said.splitlines())
        self.assertIn("the session changed 0 blocks", said)
        self.assertSaved(directory, said, again)
        self.assertLeftAsFound(directory, before, worksites=True)
        found = MinecraftSave.load(directory).entities_in(cell, cell)
        self.assertEqual([entry[0] for entry in found.entities],
                         [self.ANIMAL])

    def test_with_no_y_a_second_session_is_refused_in_its_own_words(self):
        """Over the machine laid at (8, 8), a session with no ``--y`` is
        refused before anything is opened, naming the floor the first
        stands on and ``--y``, in the session's own words: exit 2, nothing
        said, nothing written, no worksite of its name left -- dry or
        not."""
        directory, placed = self.written()
        for write in ((), ("--write",)):
            with self.subTest(write=write):
                err = self.assertRefused(
                    directory, ("--name", "third", *write),
                    self.LAID_BEFORE, worksites=True)
                self.assertTrue(err.endswith(
                    f"on the floor at y {FLOOR}; name --y {FLOOR}, the "
                    f"floor it stands on, under a --name no session over it "
                    f"has used. Nothing was written\n"), err)
                self.assertFalse(os.path.exists(os.path.join(
                    directory, "worksites", "third")))
        self.assertStandsAtRest(directory, placed)

    def test_laid_before_finds_nothing_on_bare_ground(self):
        directory, save = self.scene()
        frame = Frame((self.AT[0], FLOOR, self.AT[1]), "south")
        self.assertIsNone(self.example.laid_before(save, self.rule(), frame))

    def test_laid_before_finds_a_machine_in_its_own_frame(self):
        """A machine laid turned west and mirrored on the scene's floor is
        found by a frame of that turn from its floor or the ground over
        it, its marker cells named, and not by a frame facing south."""
        directory, save = self.scene()
        rule = self.rule()
        placed = rule.turned(Frame((30, FLOOR, 30), "west", mirrored=True))
        for cell, state in placed.world_cells().items():
            save.set_block(*cell, state)
        for top in (FLOOR, FLOOR + 2):
            with self.subTest(top=top):
                found = self.example.laid_before(
                    save, rule, Frame((30, top, 30), "west", mirrored=True))
                self.assertEqual(found, (FLOOR, [
                    placed.world_cell(local)
                    for local in self.example.MARKERS]))
        self.assertIsNone(self.example.laid_before(
            save, rule, Frame((30, FLOOR, 30), "south")))


class ChickenCookerExampleTests(_SessionCase, MachineSceneCase):
    """``examples/chicken_cooker.py``: its local ``(0, 0, 0)`` in the column
    (8, 8), the box from (8, 64, 7) to (11, 69, 11)."""

    example = chicken_cooker
    LABEL = "chicken cooker"
    FIRST = ("chicken cooker at ((8, 64, 7), (11, 69, 11)), facing south, on "
             "minecraft:stone: hash class 15")
    PROOF = STAGED
    CLASS = 15
    ANIMAL = HEN
    PEN = ChickenCooker.HEN_CELL
    LAID_BEFORE = ("a chicken cooker laid before stands at --at, its "
                   "dispenser at (10, 67, 9), its hen hopper at (10, 68, 9) "
                   "and its comparator at (9, 67, 9), on the floor at y 63")

    def rule(self):
        return ChickenCooker()

    def test_its_first_words_say_the_lava_is_real(self):
        self.assertIn("it is laid empty", chicken_cooker.EMPTY)
        self.assertIn("the lava is real", chicken_cooker.EMPTY)

    def test_its_line_names_the_hens_the_lava_and_the_chest(self):
        """At (8, 8) facing south: the hen cell, the hopper, the
        dispenser, the water, the slab, the lava, the cart and the chest
        and its stand by world cells, each chunk border the result names,
        the ``--y`` a second session names under another ``--name``; then
        the rule's own words less the three lines it has said."""
        rule = ChickenCooker()
        placed = self.placed(rule)
        border = lamp_switch.BORDER + "x=16 somewhere"
        line = chicken_cooker.use(placed, rule,
                                  mock.Mock(unjudged=["other", border]))
        said = chicken_cooker.described(rule)
        self.assertEqual(line, (
            "bring hens in from above into the glass cell at (10, 69, 9), "
            "over the hopper at (10, 68, 9), by lead, or drop eggs in "
            "there, which the dispenser throws as it throws a laid one: each "
            "egg goes into the dispenser at (10, 67, 9), which "
            "throws it down into the water at (10, 66, 9), and what hatches "
            "rides onto the slab at (10, 66, 10), under the lava at (10, 67, "
            "10); the lava is real, boxed in glass: never break a wall of its "
            "box, which lets it out, and stand nothing lava lights within "
            "three blocks of it; the cart at (10, 65, 10), under the slab, "
            "is the machine's: leave it on its rail; open the chest at (11, "
            "64, 10) standing on (11, 63, 11); " + border + "; a second "
            "session over this cooker names --y 63, one under the low corner "
            "of the box the first line printed, since once it stands the "
            "ground here is its own casing, and another --name -- "
            "chicken-cooker-again, say -- since under chicken-cooker it "
            "finds its own saved build as drift and is refused. " + said))
        self.assertEqual(placed.box()[0][1], FLOOR + 1)
        lines = rule.describe().splitlines()
        self.assertEqual([one for one in lines if one not in said],
                         [one for one in lines
                          if one.startswith(chicken_cooker._NOT_SAID)])
        self.assertEqual(len(lines) - 3,
                         len([one for one in lines if one in said]))
        ports = placed.world_ports()
        for port in ("hens", "chest"):
            self.assertIn(str(ports[port].cell), line)
        self.assertIn(str(ports["chest"].stand), line)

    def test_its_line_in_another_frame(self):
        rule = ChickenCooker()
        placed = rule.turned(Frame((30, FLOOR, 30), "west", mirrored=True))
        line = chicken_cooker.use(placed, rule, mock.Mock(unjudged=[]),
                                  name="hens")
        for local in (rule.HEN_CELL, rule.DISPENSER, rule.FLOW, rule.SLAB,
                      rule.LAVA, rule.BIN, rule.CHEST, rule.CHEST_STAND):
            self.assertIn(str(placed.world_cell(local)), line)
        self.assertIn(f"names --y {FLOOR}, one under", line)
        self.assertIn("--name -- hens-again, say -- since under hens", line)

    def test_at_a_seamed_site_it_is_the_writers_refusal(self):
        """At (8, -1) the cooker's footprint crosses a hash seam at a
        residue its verdicts do not cover: the first line names the
        shifts onto an interior site and still says the cooker is laid
        empty, and the writer refuses it, exit 2, nothing written."""
        seamed = self.placed(frame=Frame((8, FLOOR, -1), "south"))
        self.assertIsNone(_site(seamed))
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.at(directory, "--write", at=(8, -1))
        self.assertEqual(code, 2, said + err)
        first = said.splitlines()[0]
        self.assertTrue(first.startswith(
            "chicken cooker at ((8, 64, -2), (11, 69, 2)), facing south, on "
            "minecraft:stone: hash seamed, residue 0x00046; moved by any of "
            "[(0, 0, 1), "), first)
        self.assertTrue(first.endswith(f"; {chicken_cooker.EMPTY}"), first)
        self.assertTrue(err.startswith(
            f"error: machine 'chicken-cooker' {SEAMED}"), err)
        self.assertLeftAsFound(directory, before)


class CrammingPenExampleTests(_SessionCase, MachineSceneCase):
    """``examples/cramming_pen.py``: its cell and hopper in the column
    (8, 8), the box from (7, 64, 7) to (9, 67, 9)."""

    example = cramming_pen
    LABEL = "cramming pen"
    FIRST = ("cramming pen at ((7, 64, 7), (9, 67, 9)), facing south: hash "
             "class 14" + ANY_SITE)
    PROOF = RUN
    CLASS = 14
    ANIMAL = COW
    PEN = CrammingPen.CELL[0]
    LAID_BEFORE = ("a cramming pen laid before stands at --at, its hopper at "
                   "(8, 64, 8) and its chest at (9, 64, 8) under its glass "
                   "cell, on the floor at y 63")

    def rule(self):
        return CrammingPen()

    def test_its_first_words_say_it_is_laid_empty(self):
        self.assertIn("it is laid empty, no cow written", cramming_pen.EMPTY)
        self.assertIn("max_entity_cramming", cramming_pen.EMPTY)

    def test_its_line_names_the_way_in_and_the_chest(self):
        rule = CrammingPen()
        placed = self.placed(rule)
        line = cramming_pen.use(placed, rule, mock.Mock(unjudged=[]))
        said = cramming_pen.described(rule)
        self.assertEqual(line, (
            "let cows down from above through (8, 67, 8) into the glass cell "
            "at (8, 65, 8)..(8, 66, 8), over the hopper at (8, 64, 8), and "
            "breed them there by hand with wheat from above; keep (8, 67, 8) "
            "open, the way in, which the writer refuses a block in; open the "
            "chest at (9, 64, 8) standing on (9, 63, 9); a second session "
            "over this pen names --y 63, one under the low corner of the box "
            "the first line printed, since once it stands the ground here is "
            "its hopper, and another --name -- cramming-pen-again, say -- "
            "since under cramming-pen it finds its own saved build as drift "
            "and is refused. " + said))
        lines = rule.describe().splitlines()
        self.assertEqual([one for one in lines if one not in said],
                         [one for one in lines
                          if one.startswith(cramming_pen._NOT_SAID)])
        self.assertEqual(len(lines) - 3,
                         len([one for one in lines if one in said]))

    def test_at_a_seamed_site_it_is_written_as_anywhere(self):
        """The pen holds no dust, so a verdict of it covers every site:
        at (8, -1) a dry run is ``run, 26.4.1`` as at (8, 8)."""
        directory, _ = self.scene()
        code, said, err = self.at(directory, at=(8, -1))
        self.assertEqual((code, err), (0, ""), said)
        self.assertIn(ANY_SITE, said.splitlines()[0])
        self.assertIn(f"proof: {RUN}: ", said)


class ShearStationExampleTests(_SessionCase, MachineSceneCase):
    """``examples/shear_station.py``: its local ``(0, 0, 0)`` in the column
    (8, 8), the box from (8, 64, 8) to (10, 68, 11)."""

    example = shear_station
    LABEL = "shear station"
    FIRST = ("shear station at ((8, 64, 8), (10, 68, 11)), facing south, on "
             "minecraft:stone: hash class 0")
    PROOF = STAGED
    CLASS = 0
    ANIMAL = SHEEP
    PEN = ShearStation.SHEEP_CELL[0]
    LAID_BEFORE = ("a shear station laid before stands at --at, its observer "
                   "at (9, 66, 9) and its dispenser at (9, 67, 9), on the "
                   "floor at y 63")

    def rule(self):
        return ShearStation()

    def test_its_first_words_say_to_take_the_lead_off(self):
        self.assertIn("it is laid empty, no sheep written",
                      shear_station.EMPTY)
        self.assertIn("take the lead off", shear_station.EMPTY)

    def test_its_line_names_the_sheep_the_shears_and_the_chest(self):
        rule = ShearStation()
        placed = self.placed(rule)
        line = shear_station.use(placed, rule, mock.Mock(unjudged=[]))
        said = shear_station.described(rule)
        self.assertEqual(line, (
            "lead one sheep in from above into the glass cell at (9, 67, "
            "10)..(9, 68, 10), onto the grass at (9, 66, 10), and take the "
            "lead off: each time it eats that grass the dispenser at (9, 67, "
            "9) shears it; keep one sheep a station; the dispenser is laid "
            "holding 1 pair of shears, 238 fleeces a pair: put more in by "
            "hand from (10, 67, 9), on its east side, up to nine pairs; a "
            "dyed sheep gives wool of its color; the cart at (9, 65, 10), "
            "under the grass, is the machine's: leave it on its rail; open "
            "the chest at (10, 64, 10) standing on (10, 63, 11); a second "
            "session over this station names --y 63, one under the low "
            "corner of the box the first line printed, and another --name -- "
            "shear-station-again, say -- since under shear-station it finds "
            "its own saved build as drift and is refused. " + said))
        lines = rule.describe().splitlines()
        self.assertEqual([one for one in lines if one not in said],
                         [one for one in lines
                          if one.startswith(shear_station._NOT_SAID)])
        self.assertEqual(len(lines) - 3,
                         len([one for one in lines if one in said]))
        # The cell more shears go in from is beside the dispenser, on the
        # side its port names.
        port = placed.world_ports()["shears"]
        self.assertEqual(port.cell, (9, 67, 9))
        self.assertEqual(port.face, "east")

    def test_its_line_in_another_frame(self):
        rule = ShearStation()
        placed = rule.turned(Frame((30, FLOOR, 30), "north", mirrored=True))
        line = shear_station.use(placed, rule, mock.Mock(unjudged=[]))
        port = placed.world_ports()["shears"]
        beside = placed.world_cell(rule.OVER_RING[2])
        step = {"east": (1, 0, 0), "west": (-1, 0, 0), "north": (0, 0, -1),
                "south": (0, 0, 1)}[port.face]
        self.assertEqual(beside, tuple(a + b for a, b in zip(port.cell,
                                                             step)))
        self.assertIn(f"from {beside}, on its {port.face} side", line)

    def test_a_sheep_and_more_shears_are_kept_on_a_second_session(self):
        """Over a station written at (8, 8), three pairs put in its
        dispenser by hand and a sheep in its cell: a second session with
        ``--y`` writes nothing, keeps the dispenser as it stands, and
        leaves the sheep counted."""
        directory, placed = self.written()
        dispenser = placed.world_cell(ShearStation.DISPENSER)
        save = MinecraftSave.load(directory)
        held = save.container_inventory(*dispenser)
        after = held.copy()
        after.slots = {slot: TagCompound([
            ("id", TagString(SHEARS)), ("count", TagInt(1))])
            for slot in range(3)}
        self.assertTrue(save.set_container_inventory(held, after))
        cell = placed.world_cell(self.PEN)
        self.assertTrue(save.spawn_entity(SHEEP, cell[0] + 0.5,
                                          float(cell[1]), cell[2] + 0.5))
        save.save()
        code, said, err = self.at(directory, "--y", str(FLOOR), "--name",
                                  "kept", "--write")
        self.assertEqual((code, err), (0, ""), said)
        self.assertIn("kept as they stood: 1 machine block holding other "
                      "contents than its rule's", said)
        self.assertIn("livestock, left as they stand: 1 animal in its pens",
                      said.splitlines())
        self.assertSaved(directory, said, "kept")
        back = MinecraftSave.load(directory)
        self.assertEqual(sorted(back.container_inventory(*dispenser).slots),
                         [0, 1, 2])

    def test_more_shears_are_refused_in_its_own_words(self):
        """``--shears 2`` to ``9`` is a layout the game has not run, which
        the writer would write by no proof: refused before anything is
        opened, naming the way to more, exit 2, nothing written."""
        directory, _ = self.scene()
        for count in (2, 9):
            with self.subTest(count=count):
                err = self.assertRefused(directory, (
                    "--shears", str(count), "--write"), (
                    f"the game ran the shear station with 1 pair of shears "
                    f"in its dispenser; with {count} it is a layout no run "
                    f"has made"))
                self.assertIn("lay it with --shears 1 and put more pairs "
                              "into the dispenser by hand, up to nine. "
                              "Nothing was written", err)

    def test_shears_out_of_range_are_the_rules_refusal(self):
        directory, _ = self.scene()
        for count in (0, 10):
            try:
                ShearStation(shears=count)
            except Exception as exc:   # the rule's own words
                words = str(exc)
            else:
                self.fail(f"ShearStation(shears={count}) was not refused")
            with self.subTest(count=count):
                err = self.assertRefused(directory, (
                    "--shears", str(count), "--write"), words)
                self.assertEqual(err, f"error: {words}\n")

    def test_one_pair_said_is_the_default(self):
        directory, _ = self.scene()
        code, said, err = self.at(directory, "--shears", "1")
        self.assertEqual((code, err), (0, ""), said)
        self.assertIn(f"proof: {STAGED}: ", said)

    def test_at_a_seamed_site_it_is_the_writers_refusal(self):
        seamed = self.placed(frame=Frame((8, FLOOR, -2), "south"))
        self.assertIsNone(_site(seamed))
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.at(directory, "--write", at=(8, -2))
        self.assertEqual(code, 2, said + err)
        first = said.splitlines()[0]
        self.assertTrue(first.startswith(
            "shear station at ((8, 64, -2), (10, 68, 1)), facing south, on "
            "minecraft:stone: hash seamed, residue 0x00046; moved by any of "
            "[(0, 0, 1), "), first)
        self.assertTrue(first.endswith(f"; {shear_station.EMPTY}"), first)
        self.assertTrue(err.startswith(
            f"error: machine 'shear-station' {SEAMED}"), err)
        self.assertLeftAsFound(directory, before)


if __name__ == "__main__":
    unittest.main()
