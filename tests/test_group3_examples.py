"""Tests for the three examples that lay the core set's third group, the
smelter and the farms: ``examples/smelter_array.py``, ``cane_farm.py`` and
``gourd_farm.py``.

Each is one call of ``examples/lamp_switch.py``'s ``lay``, so the worksite,
the protected ring, the name guards, the take-out and the exit status are
that example's and held there; what is held here is what each adds -- the
rule it makes and the arguments it hands on, its doorstep at each count,
its first line and its line after the result, written out literally where
it names world cells and read from the rule's own ``describe()`` where it
says what is by hand -- and that each session, over
``tests/machine_scene.py``'s 5136 stone scene at the column (8, 8), reads
the shipped verdict table as the writer does, nothing patched: ``proof:
run, 26.4.1`` at the counts the game ran and ``proof: tiled, 26.4.1`` at four.
Both farms are positional, and every site either is laid at here is an
interior one (``scenario.site_class`` not None) at every count it is laid
at.

For each example (one class each, over :class:`_Group3Case`):

* its session is the lamp switch's: ``run`` is one call of ``lay`` with a
  function making the rule of its arguments, its label, its doorstep for
  the count asked, every other argument handed on, and a ``then`` line
  made by its ``use``; its default ``--name`` is its label hyphenated;
* a dry run exits 0, says its first line, the proof ``run, 26.4.1``, its
  ``use`` line and that nothing was saved, and leaves the world's files
  byte for byte;
* ``--write`` saves and accepts, and read back from disk the machine
  stands as its rule says at rest: ``verify == []`` and every cell;
* one refusal exits 2 in the writer's words -- a casing the game did not
  run -- the world as it was;
* at four units a dry run exits 0 at ``proof: tiled, 26.4.1``;
* its ``use`` line names the world cells of what it speaks of in another
  frame, and ends with the rule's own ``describe()``.

And for the two farms: written, then grown by the test -- a cane set in
the first column's second cell, a pumpkin in the first fruit cell and its
stem attached to it -- and written a second time over themselves under
another name, which saves and accepts, writes nothing and leaves both
standing, counted grown.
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

import cane_farm  # noqa: E402
import gourd_farm  # noqa: E402
import lamp_switch  # noqa: E402
import smelter_array  # noqa: E402

from heaton_voxel.craft.build.machines import stock  # noqa: E402
from heaton_voxel.craft.build.machines.canes import CaneFarm  # noqa: E402
from heaton_voxel.craft.build.machines.gourds import GourdFarm  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    site_class)
from heaton_voxel.craft.build.machines.smelters import (  # noqa: E402
    SmelterArray)
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase, regions  # noqa: E402

STONE = "minecraft:stone"
BRICKS = "minecraft:stone_bricks"
PLANKS = "minecraft:oak_planks"

#: What the shipped table says of each session here at a count it ran,
#: first in its proof, and at four units.
RUN = "run, 26.4.1"
TILED = "tiled, 26.4.1"

#: What a dry run says last.
DRY = "dry run: nothing was saved"

#: How the writer's refusal of a layout the game has not run begins, after
#: the machine's name.
NOT_RUN = ("has not been run in the game as it would stand here -- static, "
           "26.4.1: nothing here has run this layout in the game")


def _site(placed):
    """``scenario.site_class`` of a placed circuit's site."""
    low, high = placed.box(volume=False)
    size = tuple(top - bottom + 1 for bottom, top in zip(low, high))
    return site_class(placed.corner(), size)


class _Group3Case:
    """What the three examples' tests share: running the example's ``run``
    and ``main`` over a world, the assertion a session left it as it found
    it, and the tests each example is held to, by the class attributes a
    subclass names. A mixin, no test case itself, so that the tests run
    only in the three classes that name an example, each beside
    :class:`~tests.machine_scene.MachineSceneCase`."""

    #: The example module under test.
    example = None
    #: Its label.
    LABEL = ""
    #: The rule its defaults make, at three units.
    RULE = None
    #: Its doorstep at counts 1 and 4, local.
    DOORSTEPS = {}
    #: ``run``'s rule arguments given, the CLI's, and the rule they make.
    GIVEN = {}
    GIVEN_ARGV = ()
    GIVEN_RULE = None
    #: What its session says first at :data:`AT`, and the start of its
    #: line right after the result there -- the rest is the rule's own
    #: ``describe()``.
    FIRST = ""
    WHERE = ""
    #: Whether a seam moves its site: it holds dust or pistons.
    POSITIONAL = True

    #: The column ``--at`` names.
    AT = (8, 8)

    @classmethod
    def placed(cls, rule=None, frame=None):
        rule = cls.RULE if rule is None else rule
        return rule.turned(frame or Frame((cls.AT[0], FLOOR, cls.AT[1]),
                                          "south"))

    @classmethod
    def rule_at(cls, count: int):
        """The default rule at ``count`` units."""
        raise NotImplementedError

    def described(self, placed, rule) -> str:
        """The rule's own words, as its ``use`` line ends with them."""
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
        self.assertEqual(sorted(after.entities), sorted(before.entities))
        for name in after.entities:
            self.assertTrue(after.entities[name] == before.entities[name],
                            name)
        self.assertFalse(os.path.exists(os.path.join(directory, "worksites")),
                         "no snapshot left behind")

    # -- the tests every example is held to ---------------------------------

    def test_its_session_is_the_lamp_switchs(self):
        """``run`` is one call of ``lay``: a function making the rule of
        its arguments, its label, its doorstep for the count asked, every
        other argument handed on, and ``then`` making ``use``'s line of
        the placed circuit; the CLI's defaults make :data:`RULE`, at three
        units, and its default ``--name`` is its label hyphenated."""
        example = self.example
        self.assertIs(example.lay, lamp_switch.lay)
        self.assertIs(example.exit_status, lamp_switch.exit_status)
        for count, doorstep in self.DOORSTEPS.items():
            self.assertEqual(example.doorstep(count), doorstep)
        calls = []

        def recorded(world, rule, x, z, **keywords):
            calls.append((world, rule, x, z, keywords))
            return {"problems": []}

        with mock.patch.object(example, "lay", recorded):
            found = example.run("a world", 3, 4, y=70, facing="north",
                                mirrored=True, write=True, name="n2",
                                dimension="minecraft:the_nether", out=print,
                                **self.GIVEN)
            default = self.main("a world", "--at", "3", "4")
            given = self.main("a world", "--at", "5", "6", "--y", "70",
                              "--facing", "north", "--mirrored",
                              *self.GIVEN_ARGV, "--write", "--name", "n")
        self.assertEqual(found, {"problems": []})
        self.assertEqual(default, (0, "", ""))
        self.assertEqual(given, (0, "", ""))
        (world, rule, x, z, keywords), (_, cli_default, _, _, defaults), \
            (cli_world, cli_rule, cli_x, cli_z, cli) = calls
        self.assertEqual((world, x, z), ("a world", 3, 4))
        self.assertTrue(callable(rule))
        self.assertNotIsInstance(rule, type(self.RULE))
        made = rule()
        self.assertEqual(made, self.GIVEN_RULE)
        then = keywords.pop("then")
        given_step = example.doorstep(self.GIVEN_RULE.count)
        self.assertEqual(keywords, {
            "label": self.LABEL, "doorstep": given_step, "y": 70,
            "facing": "north", "mirrored": True, "write": True, "name": "n2",
            "dimension": "minecraft:the_nether", "out": print})
        self.assertEqual(cli_default(), self.RULE)
        self.assertEqual(defaults["doorstep"],
                         example.doorstep(self.RULE.count))
        self.assertEqual(defaults["name"], self.LABEL.replace(" ", "-"))
        self.assertEqual((cli_world, cli_x, cli_z), ("a world", 5, 6))
        self.assertEqual(cli_rule(), self.GIVEN_RULE)
        cli.pop("then")
        self.assertEqual(cli.pop("out"), print)
        self.assertEqual(cli, {
            "label": self.LABEL, "doorstep": given_step, "y": 70,
            "facing": "north", "mirrored": True, "write": True, "name": "n",
            "dimension": None})
        placed = made.turned(Frame((3, 70, 4), "north", mirrored=True))
        self.assertEqual(then(placed), example.use(placed, made))

    def test_its_site_here_is_interior(self):
        """The column every session here lays at puts the machine on an
        interior site at each count from 1 to 4 -- a class, not None, so a
        positional verdict covers it -- and the first line names that
        class; a smelter, holding no dust and no piston, says a verdict of
        it covers every site."""
        for count in (1, 2, 3, 4):
            with self.subTest(count=count):
                self.assertIsNotNone(_site(self.placed(self.rule_at(count))))
        index = _site(self.placed())
        self.assertIn(f": hash class {index}", self.FIRST)
        self.assertEqual(self.FIRST.endswith(
            "; it holds no dust and no piston, so a verdict of it covers "
            "every site"), not self.POSITIONAL)

    def test_a_dry_run_exits_0_and_leaves_the_world_as_it_was(self):
        directory, _ = self.scene()
        before = regions(directory)
        printed = []
        found = self.example.run(directory, *self.AT, out=printed.append)
        self.assertEqual(found["problems"], [])
        self.assertFalse(found["saved"])
        self.assertEqual(found["result"].proof.level, "run")
        self.assertTrue(str(found["result"].proof).startswith(RUN))
        use = self.WHERE + " " + self.described(self.placed(), self.RULE)
        self.assertEqual(printed[:3], [self.FIRST,
                                       found["result"].describe(), use])
        self.assertEqual(printed[-1], DRY)
        self.assertLeftAsFound(directory, before)
        code, said, err = self.main(directory, "--at", *map(str, self.AT))
        self.assertEqual((code, err), (0, ""))
        lines = said.splitlines()
        self.assertEqual(lines[0], self.FIRST)
        self.assertIn(f"proof: {RUN}: ", said)
        self.assertIn(use, lines)
        self.assertEqual(lines[-1], DRY)
        self.assertLeftAsFound(directory, before)
        # The other counts the game ran, over the same world: each a dry run
        # at run.
        for count in (1, 2):
            with self.subTest(count=count):
                found = self.example.run(directory, *self.AT, count=count,
                                         out=lambda line: None)
                self.assertEqual((found["problems"], found["saved"]),
                                 ([], False))
                self.assertTrue(str(found["result"].proof).startswith(
                    f"{RUN}: the game ran this exact layout "))
        self.assertLeftAsFound(directory, before)

    def test_a_write_saves_accepts_and_reads_back(self):
        """``--write``: exit 0, saying last that it saved and accepted, the
        manifest accepted; read back from disk in a fresh load the machine
        stands as its rule says at rest -- ``verify`` finds nothing, and
        every cell is the rule's."""
        directory, _ = self.scene()
        name = self.LABEL.replace(" ", "-")
        code, said, err = self.main(directory, "--at", *map(str, self.AT),
                                    "--write")
        self.assertEqual((code, err), (0, ""))
        self.assertIn(f"proof: {RUN}: ", said)
        self.assertIn(self.WHERE, said)
        self.assertEqual(said.splitlines()[-1], (
            f"saved and accepted; Worksite.rollback(world, {name!r}) "
            f"undoes it"))
        with open(os.path.join(directory, "worksites", name,
                               "manifest.json"), encoding="utf-8") as handle:
            self.assertIsNotNone(json.load(handle).get("accepted"))
        back = MinecraftSave.load(directory)
        placed = self.placed()
        self.assertEqual(placed.verify(back, at_rest=True), [])
        self.assertEqual(placed.verify(back), [])
        self.assertEqual({cell: back.get_block(*cell).canonical()
                          for cell in placed.world_cells()},
                         placed.world_cells())

    def test_a_refusal_exits_2_in_the_writers_words(self):
        """A casing the game did not run: the first line, then the
        writer's refusal on stderr, nothing written and no snapshot
        left."""
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.main(directory, "--at", *map(str, self.AT),
                                    "--casing", BRICKS, "--write")
        self.assertEqual(code, 2)
        self.assertEqual(said.splitlines(),
                         [self.FIRST.replace(f"on {STONE}:", f"on {BRICKS}:")])
        self.assertNotIn(DRY, said)
        name = self.LABEL.replace(" ", "-")
        self.assertTrue(err.startswith(f"error: machine {name!r} {NOT_RUN}"),
                        err)
        self.assertTrue(err.endswith(". Nothing was written\n"), err)
        self.assertLeftAsFound(directory, before)

    def test_four_units_are_tiled(self):
        """``--count 4``: a count the game did not run, written at
        ``tiled`` under the shipped table, the proof saying so; a dry run
        exits 0 and leaves the world as it was, and a write saves and
        accepts, the machine read back as its rule says at rest."""
        directory, _ = self.scene()
        before = regions(directory)
        rule = self.rule_at(4)
        for write in ((), ("--write",)):
            with self.subTest(write=write):
                code, said, err = self.main(
                    directory, "--at", *map(str, self.AT), "--count", "4",
                    *write)
                self.assertEqual((code, err), (0, ""))
                proof, = [line for line in said.splitlines()
                          if line.startswith("proof: ")]
                self.assertTrue(proof.startswith(
                    f"proof: {TILED}: the game ran this tiling "), proof)
                self.assertTrue(proof.endswith(
                    "; this count, 4, did not run"), proof)
                self.assertIn(self.described(self.placed(rule), rule), said)
                if not write:
                    self.assertEqual(said.splitlines()[-1], DRY)
                    self.assertLeftAsFound(directory, before)
        self.assertTrue(said.splitlines()[-1].startswith(
            "saved and accepted; "))
        self.assertEqual(
            self.placed(rule).verify(MinecraftSave.load(directory),
                                     at_rest=True), [])

    def test_its_use_line_names_the_world_cells_and_ends_with_describe(self):
        """In another frame the line names, by their world cells, what it
        speaks of, and ends with the rule's own words."""
        for count in (1, 3):
            rule = self.rule_at(count)
            placed = rule.turned(Frame((20, FLOOR, 30), "west",
                                       mirrored=True))
            with self.subTest(count=count):
                line = self.example.use(placed, rule)
                self.assertTrue(line.endswith(
                    " " + self.described(placed, rule)), line)
                out = placed.world_ports()["out"]
                self.assertIn(f"the chest at {out.cell}, taken from it "
                              f"standing on {out.stand}", line)
                for local in self.named(rule):
                    self.assertIn(str(placed.world_cell(local)), line)
                self.said(line, rule)

    def named(self, rule) -> tuple:
        """The local cells a ``use`` line names: the first and the last of
        each row it names."""
        raise NotImplementedError

    def said(self, line, rule) -> None:
        """What else a rule's ``use`` line must say."""


class _GrownCase:
    """The second write over a farm the test has grown: what a farm's
    class names in :meth:`grow` stands after a write over itself under
    another name, which saves and accepts, writes nothing, and counts each
    grown cell."""

    def grow(self, save, placed) -> dict:
        """Set what grows in the farm, ``{world cell: state}``."""
        raise NotImplementedError

    def test_a_second_write_over_a_grown_farm_leaves_what_grew(self):
        directory, _ = self.scene()
        code, said, err = self.main(directory, "--at", *map(str, self.AT),
                                    "--write")
        self.assertEqual((code, err), (0, ""))
        save = MinecraftSave.load(directory)
        placed = self.placed()
        grown = self.grow(save, placed)
        save.save()
        name = self.LABEL.replace(" ", "-") + "-again"
        printed = []
        found = self.example.run(directory, *self.AT, y=FLOOR, write=True,
                                 name=name, out=printed.append)
        self.assertEqual(found["problems"], [])
        self.assertTrue(found["saved"])
        result = found["result"]
        self.assertEqual((result.written, result.grown, result.removed),
                         (0, len(grown), {}))
        self.assertEqual(str(result.proof).split(":")[0], RUN)
        self.assertEqual(printed[-1], (
            f"saved and accepted; Worksite.rollback(world, {name!r}) "
            f"undoes it"))
        back = MinecraftSave.load(directory)
        for cell, state in grown.items():
            self.assertEqual(str(back.get_block(*cell)), state)
        self.assertEqual(placed.verify(back), [])
        self.assertEqual(placed.verify(back, at_rest=True), [
            f"grown: {cell} holds {state}, which its rule lets grow there"
            for cell, state in sorted(grown.items())])


class SmelterArrayExampleTests(_Group3Case, MachineSceneCase):
    """``examples/smelter_array.py``: three furnaces, the first in the
    column (8, 8), from (8, 64, 7) to (11, 67, 9)."""

    example = smelter_array
    LABEL = "smelter array"
    RULE = SmelterArray(3, casing=STONE)
    DOORSTEPS = {1: (1, -1, 2), 4: (4, -1, 2)}
    GIVEN = {"count": 2, "ore": "minecraft:raw_gold", "casing": PLANKS}
    GIVEN_ARGV = ("--count", "2", "--ore", "minecraft:raw_gold",
                  "--casing", PLANKS)
    GIVEN_RULE = SmelterArray(2, casing=PLANKS, ore="minecraft:raw_gold")
    POSITIONAL = False
    FIRST = ("smelter array at ((8, 64, 7), (11, 67, 9)), facing south, on "
             "minecraft:stone: hash class 15; it holds no dust and no "
             "piston, so a verdict of it covers every site")
    WHERE = ("feed raw iron into the hoppers on top of the furnaces at "
             "(8, 66, 8)..(10, 66, 8) and coal into the hoppers behind them "
             "at (8, 65, 7)..(10, 65, 7); the iron ingot comes out in the "
             "chest at (11, 64, 8), taken from it standing on (11, 63, 9).")

    @classmethod
    def rule_at(cls, count):
        return SmelterArray(count, casing=STONE)

    def described(self, placed, rule):
        return rule.describe(placed.frame)

    def named(self, rule):
        n = rule.count
        return ((0, 2, 0), (n - 1, 2, 0), (0, 1, -1), (n - 1, 1, -1))

    def said(self, line, rule):
        """One furnace is said as one, and the rule's words name the
        compass side of the chest in the frame it is placed by."""
        if rule.count == 1:
            self.assertIn("the hopper on top of the furnace at ", line)
            self.assertIn("the hopper behind it at ", line)
        else:
            self.assertIn("the hoppers on top of the furnaces at ", line)
        self.assertNotIn("the end of the row the line runs to", line)

    def test_an_ore_it_does_not_smelt_is_the_rules_words(self):
        """``--ore`` outside the three it smelts: the rule's own refusal,
        before the world is read."""
        code, said, err = self.main("a world", "--at", "8", "8", "--ore",
                                    "minecraft:cobblestone")
        self.assertEqual((code, said), (2, ""))
        ores = [raw for raw, _ in stock.SMELTS]
        self.assertEqual(err, (
            f"error: SmelterArray smelts {', '.join(ores[:-1])} or "
            f"{ores[-1]}, not minecraft:cobblestone: a furnace takes any "
            f"item into what it smelts, and one it cannot smelt stays there "
            f"and stops it, so only the ores whose recipes were read off the "
            f"game and run are fed to it\n"))

    def test_the_ore_named_is_the_lines(self):
        """``--ore`` is said in the line, with what it smelts into; the
        array is the same blocks whatever it is fed."""
        rule = SmelterArray(2, casing=STONE, ore="minecraft:raw_copper")
        placed = self.placed(rule)
        line = smelter_array.use(placed, rule)
        self.assertTrue(line.startswith(
            "feed raw copper into the hoppers on top of the furnaces at "), line)
        self.assertIn("the copper ingot comes out in the chest at ", line)
        self.assertEqual(placed.world_cells(),
                         self.placed(SmelterArray(2, casing=STONE))
                         .world_cells())


class CaneFarmExampleTests(_Group3Case, _GrownCase, MachineSceneCase):
    """``examples/cane_farm.py``: three columns, the first column's hopper
    in the column (8, 8), from (6, 64, 6) to (9, 69, 12)."""

    example = cane_farm
    LABEL = "cane farm"
    RULE = CaneFarm(3, casing=STONE)
    DOORSTEPS = {1: (2, -1, 2), 4: (2, -1, 5)}
    GIVEN = {"count": 2, "casing": BRICKS}
    GIVEN_ARGV = ("--count", "2", "--casing", BRICKS)
    GIVEN_RULE = CaneFarm(2, casing=BRICKS)
    FIRST = ("cane farm at ((6, 64, 6), (9, 69, 12)), facing south, on "
             "minecraft:stone: hash class 12")
    WHERE = ("the first canes stand at (8, 66, 8)..(8, 66, 10), behind "
             "glass, and the glowstone lamps over their water at "
             "(7, 66, 8)..(7, 66, 10) light them, so that no monster spawns "
             "in the farm: leave the lamps where they are; each cane is cut "
             "as it grows three high and the cane comes out in the chest at "
             "(8, 64, 12), taken from it standing on (9, 63, 12).")

    @classmethod
    def rule_at(cls, count):
        return CaneFarm(count, casing=STONE)

    def described(self, placed, rule):
        return " ".join(rule.describe().splitlines())

    def named(self, rule):
        n = rule.count
        return ((0, 2, 0), (0, 2, n - 1), (-1, 2, 0), (-1, 2, n - 1))

    def said(self, line, rule):
        """The lamps are glowstone, the rule's own, and the line says what
        they are for."""
        self.assertEqual(CaneFarm.LAMP, "minecraft:glowstone")
        if rule.count == 1:
            self.assertIn("the glowstone lamp over its water at ", line)
            self.assertIn("lights it, so that no monster spawns", line)
            self.assertIn("leave the lamp where it is;", line)
        else:
            self.assertIn("the glowstone lamps over their water at ", line)
            self.assertIn("light them, so that no monster spawns", line)
            self.assertIn("leave the lamps where they are;", line)
        self.assertIn("so that no monster spawns in the farm", line)
        self.assertIn("nothing is planted by hand", line)
        self.assertIn("the harvest is taken from the chest", line)

    def grow(self, save, placed):
        """A cane in the first column's second cell, over its first."""
        cell = placed.world_cell((0, 3, 0))
        save.set_block(*cell, "minecraft:sugar_cane")
        return {cell: "minecraft:sugar_cane[age=0]"}


class GourdFarmExampleTests(_Group3Case, _GrownCase, MachineSceneCase):
    """``examples/gourd_farm.py``: three pumpkin stems, the first in the
    column (8, 8), from (7, 64, 7) to (17, 68, 10)."""

    example = gourd_farm
    LABEL = "gourd farm"
    RULE = GourdFarm(3, gourd="pumpkin", casing=STONE)
    DOORSTEPS = {1: (3, -1, 2), 4: (12, -1, 2)}
    GIVEN = {"count": 2, "gourd": "melon", "casing": BRICKS}
    GIVEN_ARGV = ("--count", "2", "--gourd", "melon", "--casing", BRICKS)
    GIVEN_RULE = GourdFarm(2, gourd="melon", casing=BRICKS)
    FIRST = ("gourd farm at ((7, 64, 7), (17, 68, 10)), facing south, on "
             "minecraft:stone: hash class 14")
    #: The caution on the tick speed, section 8's, in every line.
    CAUTION = ("do not set random_tick_speed far past 100: at 1,000 a stem "
               "fruits again about six seconds after it is cut, and well "
               "past that one can fruit over what the last fruit dropped "
               "before the hoppers have taken it, which then rises out of "
               "the farm and is lost.")
    WHERE = ("the stems stand at (8, 66, 8)..(14, 66, 8), grown, lit by the "
             "glowstone lamps beside them at (8, 66, 7)..(14, 66, 7), so "
             "that a stem grows under a roof and no monster spawns in the "
             "farm: leave the lamps where they are; each fruit is cut as it "
             "grows and the pumpkins come out in the chest at (17, 64, 8), "
             "taken from it standing on (17, 63, 9); " + CAUTION)

    @classmethod
    def rule_at(cls, count):
        return GourdFarm(count, gourd="pumpkin", casing=STONE)

    def described(self, placed, rule):
        return rule.describe(placed.frame)

    def named(self, rule):
        return (rule.stems[0], rule.stems[-1], rule.lamps[0],
                rule.lamps[-1])

    def said(self, line, rule):
        self.assertIn(self.CAUTION, line)
        self.assertIn("glowstone lamp", line)
        self.assertIn("leave the lamp where it is;" if rule.count == 1
                      else "leave the lamps where they are;", line)
        self.assertIn("Nothing is planted by hand", line)
        self.assertIn("Take the harvest from the chest", line)

    def grow(self, save, placed):
        """A pumpkin in the first fruit cell, east of its stem, and the
        stem attached to it."""
        stem = placed.world_cell(self.RULE.stems[0])
        fruit = placed.world_cell(self.RULE.fruits[0])
        self.assertEqual((fruit[0] - stem[0], fruit[2] - stem[2]), (1, 0))
        save.set_block(*stem, "minecraft:attached_pumpkin_stem[facing=east]")
        save.set_block(*fruit, "minecraft:pumpkin")
        return {stem: "minecraft:attached_pumpkin_stem[facing=east]",
                fruit: "minecraft:pumpkin"}

    def test_a_melon_farm_says_melon_slices(self):
        """``--gourd melon``: the line says what comes out as melon slices,
        with the caution and the melon farm's own words."""
        rule = GourdFarm(1, gourd="melon", casing=STONE)
        placed = self.placed(rule)
        line = gourd_farm.use(placed, rule)
        self.assertTrue(line.startswith(
            f"the stem stands at {placed.world_cell(rule.stems[0])}, grown, "
            f"lit by the glowstone lamp beside it at "
            f"{placed.world_cell(rule.lamps[0])}, "), line)
        self.assertIn("the melon slices come out in the chest at ", line)
        self.assertIn(self.CAUTION, line)
        self.assertTrue(line.endswith(" " + rule.describe(placed.frame)), line)

    def test_a_gourd_it_does_not_grow_is_argparses(self):
        code, said, err = self.main("a world", "--at", "8", "8", "--gourd",
                                    "beetroot")
        self.assertEqual((code, said), (2, ""))
        self.assertIn("argument --gourd: invalid choice: 'beetroot'", err)


if __name__ == "__main__":
    unittest.main()
