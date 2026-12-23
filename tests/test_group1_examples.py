"""Tests for the five examples that lay the core set's first group, the
lighting and the clocks: ``examples/night_lights.py``,
``switched_lights.py``, ``repeater_clock.py``, ``hopper_clock.py`` and
``daylight_clock.py``.

Each is one call of ``examples/lamp_switch.py``'s ``lay``, so the worksite,
the protected ring, the name guards, the take-out and the exit status are
that example's and held there; what is held here is what each adds -- the
rule it makes and the arguments it hands on, its first line and its line
after the result, written out literally -- and that each session, over
``tests/machine_scene.py``'s 5136 stone scene at the column (8, 8), reads
the shipped verdict table as the writer does, nothing patched: ``proof:
run, 26.4.1``.

For each example (one class each, over :class:`_Group1Case`):

* its session is the lamp switch's: ``run`` is one call of ``lay`` with a
  function making the rule of its size and casing, its label, its
  doorstep where it has one, every other argument handed on, and a line
  after the result made by its ``use`` from the placed circuit and the
  writer's result; its default ``--name`` is its label hyphenated;
* a dry run exits 0, says its first line, its ``use`` line and that
  nothing was saved, and leaves the world's files byte for byte;
* ``--write`` saves and accepts, and read back from disk the machine
  stands as its rule says at rest: ``verify == []`` and every cell;
* one refusal exits 2 in the rule's words, the world as it was;
* its ``use`` line names the world cells of what it speaks of in another
  frame, and says each chunk border the result names after the rest.

Beside them, :class:`ChunkBorderTests`: each of the three clocks laid
astride the chunk border x=16 says the border in its ``use`` line, in the
writer's words, as its result names it, while one inside a chunk says none;
and :class:`LayTests`: ``lay`` says no casing for a rule with none
(night lights), and refuses ``then`` with ``then_result``.
"""

from __future__ import annotations

import io
import json
import os
import sys
import types
import unittest
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)
sys.path.insert(0, os.path.join(_ROOT, "examples"))

import daylight_clock  # noqa: E402
import hopper_clock  # noqa: E402
import lamp_switch  # noqa: E402
import night_lights  # noqa: E402
import repeater_clock  # noqa: E402
import switched_lights  # noqa: E402

from heaton_voxel.craft.build.machines.amenities import (  # noqa: E402
    NightLights, SwitchedLights)
from heaton_voxel.craft.build.machines.itemways import (  # noqa: E402
    HopperClock)
from heaton_voxel.craft.build.machines.timing import (  # noqa: E402
    DaylightClock, RepeaterClock)
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase, regions  # noqa: E402

STONE = "minecraft:stone"
BRICKS = "minecraft:stone_bricks"

#: What the shipped table says of each session here, first in its proof.
RUN = "run, 26.4.1"

#: What the writer names for a clock astride the chunk border x=16.
BORDER_16 = ("it crosses the chunk border x=16: the game's test server "
             "force-loads chunks, so a clock half in a chunk that has "
             "stopped ticking is not run")

#: What a dry run says last.
DRY = "dry run: nothing was saved"


def _result(*unjudged):
    """A stand-in for a machine's result, naming ``unjudged`` as not
    judged: what ``use`` reads of one."""
    return types.SimpleNamespace(unjudged=tuple(unjudged))


class _Group1Case:
    """What the five examples' tests share: running the example's ``run``
    and ``main`` over a world, the assertions a session left it as it found
    it, and the tests each example is held to, by the class attributes a
    subclass names. A mixin, no test case itself, so that the tests run
    only in the five classes that name an example, each beside
    :class:`~tests.machine_scene.MachineSceneCase`."""

    #: The example module under test.
    example = None
    #: Its label.
    LABEL = ""
    #: The rule its defaults make, and where it stands at :data:`AT`.
    RULE = None
    #: Its doorstep, or None for a rule worked by no hand.
    DOORSTEP = None
    #: ``run``'s size and casing arguments given, the CLI's, and the rule
    #: they make.
    GIVEN = {}
    GIVEN_ARGV = ()
    GIVEN_RULE = None
    #: A refusal: the CLI arguments, and how stderr begins.
    REFUSE_ARGV = ()
    REFUSED = ""
    #: What its session says first at :data:`AT`, and right after its
    #: result there.
    FIRST = ""
    USE = ""

    #: The column ``--at`` names.
    AT = (8, 8)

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
        self.assertEqual(sorted(after.entities), sorted(before.entities))
        for name in after.entities:
            self.assertTrue(after.entities[name] == before.entities[name],
                            name)
        self.assertFalse(os.path.exists(os.path.join(directory, "worksites")),
                         "no snapshot left behind")

    # -- the tests every example is held to ---------------------------------

    def test_its_session_is_the_lamp_switchs(self):
        """``run`` is one call of ``lay``: a function making the rule of
        its size and casing, its label, its doorstep where it has one,
        every other argument handed on, and ``then_result`` making
        ``use``'s line of the placed circuit and the writer's result; the
        CLI's defaults make :data:`RULE` and its default ``--name`` is its
        label hyphenated."""
        example = self.example
        self.assertIs(example.lay, lamp_switch.lay)
        self.assertIs(example.exit_status, lamp_switch.exit_status)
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
        made = rule()
        self.assertEqual(made, self.GIVEN_RULE)
        then = keywords.pop("then_result")
        door = {} if self.DOORSTEP is None else {"doorstep": self.DOORSTEP}
        self.assertEqual(keywords, {
            "label": self.LABEL, "y": 70, "facing": "north",
            "mirrored": True, "write": True, "name": "n2",
            "dimension": "minecraft:the_nether", "out": print, **door})
        placed = made.turned(Frame((3, 70, 4), "north", mirrored=True))
        result = _result("x: y", BORDER_16)
        self.assertEqual(then(placed, result),
                         example.use(placed, made, result))
        self.assertEqual(cli_default(), self.RULE)
        self.assertEqual(defaults["name"], self.LABEL.replace(" ", "-"))
        self.assertEqual((cli_world, cli_x, cli_z), ("a world", 5, 6))
        self.assertEqual(cli_rule(), self.GIVEN_RULE)
        cli.pop("then_result")
        self.assertEqual(cli.pop("out"), print)
        self.assertEqual(cli, {
            "label": self.LABEL, "y": 70, "facing": "north",
            "mirrored": True, "write": True, "name": "n", "dimension": None,
            **door})

    def test_a_dry_run_exits_0_and_leaves_the_world_as_it_was(self):
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.main(directory, "--at", *map(str, self.AT))
        self.assertEqual((code, err), (0, ""))
        lines = said.splitlines()
        self.assertEqual(lines[0], self.FIRST)
        self.assertIn(f"proof: {RUN}: ", said)
        self.assertIn(self.USE, lines)
        self.assertEqual(lines[-1], DRY)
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
        self.assertEqual(said.splitlines()[-1], (
            f"saved and accepted; Worksite.rollback(world, {name!r}) "
            f"undoes it"))
        with open(os.path.join(directory, "worksites", name,
                               "manifest.json"), encoding="utf-8") as handle:
            self.assertIsNotNone(json.load(handle).get("accepted"))
        back = MinecraftSave.load(directory)
        placed = self.placed()
        self.assertEqual(placed.verify(back, at_rest=True), [])
        self.assertEqual({cell: back.get_block(*cell).canonical()
                          for cell in placed.world_cells()},
                         placed.world_cells())

    def test_a_refusal_exits_2_in_the_rules_words(self):
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.main(directory, "--at", *map(str, self.AT),
                                    *self.REFUSE_ARGV, "--write")
        self.assertEqual((code, said), (2, ""))
        self.assertTrue(err.startswith(f"error: {self.REFUSED}"), err)
        self.assertLeftAsFound(directory, before)


class NightLightsExampleTests(_Group1Case, MachineSceneCase):
    """``examples/night_lights.py``: five lamps round the detector over the
    column (8, 8), from (7, 64, 7) to (9, 65, 9)."""

    example = night_lights
    LABEL = "night lights"
    RULE = NightLights(5)
    GIVEN = {"lamps": 1}
    GIVEN_ARGV = ("--lamps", "1")
    GIVEN_RULE = NightLights(1)
    REFUSE_ARGV = ("--lamps", "3")
    REFUSED = ("NightLights is built with 1 lamp, under its detector, or 5, "
               "the four beside it as well, not 3")
    FIRST = ("night lights at ((7, 64, 7), (9, 65, 9)), facing south: hash "
             "class 14; it holds no dust and no piston, so a verdict of it "
             "covers every site")
    USE = ("nothing to pull: the lamps at (8, 64, 8), (9, 65, 8), "
           "(7, 65, 8), (8, 65, 9), (8, 65, 7) light whenever the sky over "
           "the daylight detector at (8, 65, 8) is darker than full day -- "
           "within 20 game ticks of it darkening, since the detector reads "
           "the sky once every 20, and dark within 24 of it brightening, 4 "
           "more for a lamp's own hold; the detector reads 6 at the game's "
           "night, 13000, and 11 at midnight, 18000; it keeps no items; keep "
           "every cell over the detector to the world's top empty -- the "
           "writer refuses glass there, which the game lets the sky through; "
           "night is the sky, not the clock: rain and thunder darken the sky "
           "toward night, so the lamps light in a storm")

    def test_its_first_line_names_no_casing(self):
        """It has no casing, so ``lay``'s first line says none: no ``on``
        phrase, and no ``None``."""
        self.assertIsNone(NightLights(5).casing)
        self.assertNotIn(" on ", self.FIRST.split(":")[0])
        self.assertNotIn("None", self.FIRST)

    def test_its_use_line_names_the_cells(self):
        """In another frame, for each size, the line names each lamp's and
        the detector's world cell, and says each border the result names
        last."""
        for lamps in NightLights.SIZES:
            rule = NightLights(lamps)
            placed = rule.turned(Frame((20, FLOOR, 30), "west",
                                       mirrored=True))
            with self.subTest(lamps=lamps):
                line = night_lights.use(placed, rule, _result())
                cells = ", ".join(str(placed.world_cell(cell))
                                  for cell in rule.lamp_cells)
                noun = "lamp" if lamps == 1 else "lamps"
                self.assertTrue(line.startswith(
                    f"nothing to pull: the {noun} at {cells} light whenever "
                    f"the sky over the daylight detector at "
                    f"{placed.world_cell((0, 1, 0))} is darker than full "
                    f"day"), line)
                self.assertIn("rain and thunder", line)
                bordered = night_lights.use(placed, rule,
                                            _result("x: y", BORDER_16))
                self.assertEqual(bordered, f"{line}; {BORDER_16}")


class SwitchedLightsExampleTests(_Group1Case, MachineSceneCase):
    """``examples/switched_lights.py``: four lamps, the wall in the column
    (8, 8), from (8, 64, 7) to (8, 68, 12)."""

    example = switched_lights
    LABEL = "switched lights"
    RULE = SwitchedLights(4, casing=STONE)
    DOORSTEP = (0, -1, 3)
    GIVEN = {"lamps": 6, "casing": BRICKS}
    GIVEN_ARGV = ("--lamps", "6", "--casing", BRICKS)
    GIVEN_RULE = SwitchedLights(6, casing=BRICKS)
    REFUSE_ARGV = ("--casing", "minecraft:glass")
    REFUSED = "SwitchedLights refuses casing=minecraft:glass: "
    FIRST = ("switched lights at ((8, 64, 7), (8, 68, 12)), facing south, "
             "on minecraft:stone: hash class 15")
    USE = ("pull the lever at (8, 65, 9), standing on (8, 63, 10), and the 4 "
           "lamps in the ceiling at (8, 67, 9)..(8, 67, 12) light 4 game "
           "ticks later; push it back and they go dark 8 ticks later; it "
           "keeps no items; no dust is in sight from under them -- it lies "
           "on top of the ceiling at (8, 68, 8)..(8, 68, 12); it is the "
           "ceiling setting alone, and holds no observer, whose output is a "
           "pulse and never a level")

    def test_its_use_line_names_the_cells(self):
        rule = SwitchedLights(3, casing=STONE)
        placed = rule.turned(Frame((20, FLOOR, 30), "east", mirrored=True))
        line = switched_lights.use(placed, rule, _result())
        cell = placed.world_cell
        self.assertTrue(line.startswith(
            f"pull the lever at {cell((0, 1, 1))}, standing on "
            f"{cell((0, -1, 2))}, and the 3 lamps in the ceiling at "), line)
        for k in (1, 3):
            self.assertIn(str(cell((0, 3, k))), line)
        self.assertEqual(switched_lights.use(placed, rule,
                                             _result(BORDER_16)),
                         f"{line}; {BORDER_16}")


class RepeaterClockExampleTests(_Group1Case, MachineSceneCase):
    """``examples/repeater_clock.py``: delays (4, 4), the loop block in the
    column (8, 8), from (8, 63, 4) to (13, 64, 10)."""

    example = repeater_clock
    LABEL = "repeater clock"
    RULE = RepeaterClock((4, 4), casing=STONE)
    DOORSTEP = (0, -1, -6)
    GIVEN = {"delays": (1, 2), "casing": BRICKS}
    GIVEN_ARGV = ("--delays", "1", "2", "--casing", BRICKS)
    GIVEN_RULE = RepeaterClock((1, 2), casing=BRICKS)
    REFUSE_ARGV = ("--casing", "minecraft:glass")
    REFUSED = "RepeaterClock refuses casing=minecraft:glass: "
    FIRST = ("repeater clock at ((8, 63, 4), (13, 64, 10)), facing south, on "
             "minecraft:stone: hash class 13")
    USE = ("pull the lever at (8, 64, 4), standing on (8, 63, 3), and the "
           "lamp at (13, 64, 8) lights 12 game ticks later and every 36 "
           "after, lit 22 and dark 14; push it back at any moment and within "
           "48 ticks it stands dark and at rest; it keeps no items; the "
           "loop's torch goes out once a period, under the eight in sixty "
           "ticks at which a torch burns out")

    def test_its_use_line_names_the_cells(self):
        """At (1, 1) in another frame: the lever, its stand and the lamp
        by their world cells, and the rule's own arithmetic."""
        rule = RepeaterClock((1, 1), casing=STONE)
        placed = rule.turned(Frame((20, FLOOR, 30), "west"))
        cell = placed.world_cell
        line = repeater_clock.use(placed, rule, _result())
        self.assertTrue(line.startswith(
            f"pull the lever at {cell((0, 0, -4))}, standing on "
            f"{cell((0, -1, -5))}, and the lamp at {cell((5, 0, 0))} lights "
            f"6 game ticks later and every 12 after, lit 10 and dark 2; push "
            f"it back at any moment and within 24 ticks"), line)

    def test_the_delays_are_two(self):
        code, said, err = self.main("a world", "--at", "3", "4", "--delays",
                                    "4")
        self.assertEqual((code, said), (2, ""))
        self.assertIn("argument --delays: expected 2 arguments", err)


class HopperClockExampleTests(_Group1Case, MachineSceneCase):
    """``examples/hopper_clock.py``: five iron nuggets, hopper A in the
    column (8, 8), from (4, 63, 6) to (11, 64, 13)."""

    example = hopper_clock
    LABEL = "hopper clock"
    RULE = HopperClock(5, casing=STONE)
    DOORSTEP = (1, -1, 7)
    GIVEN = {"items": 2, "casing": BRICKS}
    GIVEN_ARGV = ("--items", "2", "--casing", BRICKS)
    GIVEN_RULE = HopperClock(2, casing=BRICKS)
    REFUSE_ARGV = ("--casing", "minecraft:glass")
    REFUSED = "HopperClock refuses casing=minecraft:glass: "
    FIRST = ("hopper clock at ((4, 63, 6), (11, 64, 13)), facing south, on "
             "minecraft:stone: hash class 11")
    USE = ("pull the lever at (9, 64, 13), standing on (9, 63, 14), and the "
           "lamp at (4, 64, 6) lights 6 game ticks later and every 84 after, "
           "lit 42 and dark 42, while 5 minecraft:iron_nugget cross between "
           "the hoppers at (8, 64, 8) and (9, 64, 8); push it back at any "
           "moment and within 150 ticks all 5 are home in the hopper at "
           "(8, 64, 8) and nothing moves; it keeps 5 minecraft:iron_nugget in "
           "the hopper at (8, 64, 8), written with it: leave them there -- a "
           "clock missing items keeps a shorter period, and empty never "
           "lights; wait 150 ticks after pushing it back before pulling it "
           "again: the game has run no restart sooner")

    def test_its_use_line_names_the_cells(self):
        """At one item in another frame: the lever, its stand, the lamp and
        both hoppers by their world cells, what A holds as the rule writes
        it, and the rule's own arithmetic."""
        rule = HopperClock(1, casing=STONE)
        placed = rule.turned(Frame((20, FLOOR, 30), "north", mirrored=True))
        cell = placed.world_cell
        line = hopper_clock.use(placed, rule, _result())
        self.assertTrue(line.startswith(
            f"pull the lever at {cell((1, 0, 5))}, standing on "
            f"{cell((1, -1, 6))}, and the lamp at {cell((-4, 0, -2))} lights "
            f"6 game ticks later and every 20 after, lit 10 and dark 10, "
            f"while 1 minecraft:iron_nugget cross between the hoppers at "
            f"{cell((0, 0, 0))} and {cell((1, 0, 0))}; push it back at any "
            f"moment and within 86 ticks all 1 are home in the hopper at "
            f"{cell((0, 0, 0))}"), line)


class DaylightClockExampleTests(_Group1Case, MachineSceneCase):
    """``examples/daylight_clock.py``: the detector in the column (8, 8),
    from (8, 63, 8) to (11, 64, 8)."""

    example = daylight_clock
    LABEL = "daylight clock"
    RULE = DaylightClock(casing=STONE)
    GIVEN = {"casing": BRICKS}
    GIVEN_ARGV = ("--casing", BRICKS)
    GIVEN_RULE = DaylightClock(casing=BRICKS)
    REFUSE_ARGV = ("--casing", "minecraft:sand")
    REFUSED = ("DaylightClock refuses casing=minecraft:sand: it falls where "
               "nothing holds it up")
    FIRST = ("daylight clock at ((8, 63, 8), (11, 64, 8)), facing south, on "
             "minecraft:stone: hash class 1; it holds no dust and no piston, "
             "so a verdict of it covers every site")
    USE = ("nothing to pull: the lamp at (11, 64, 8) blinks once at dusk and "
           "once at dawn, when the daylight detector at (8, 64, 8) turns -- "
           "within 20 game ticks of the sky's change, since the detector "
           "reads the sky once every 20; the repeater at (9, 64, 8) turns 2 "
           "ticks after the detector, and the lamp is lit 4 ticks after it "
           "and dark again at 10; the repeater stands powered by night and "
           "unpowered by day, which says which blink was which; it keeps no "
           "items; keep every cell over the detector to the world's top "
           "empty -- the writer refuses glass there, which the game lets the "
           "sky through; night is the sky, not the clock: rain and thunder "
           "darken the sky toward night, so it blinks as a storm starts and "
           "as it ends")

    def test_its_use_line_names_the_cells(self):
        rule = DaylightClock(casing=STONE)
        placed = rule.turned(Frame((20, FLOOR, 30), "east", mirrored=True))
        cell = placed.world_cell
        line = daylight_clock.use(placed, rule, _result())
        self.assertTrue(line.startswith(
            f"nothing to pull: the lamp at {cell((3, 0, 0))} blinks once at "
            f"dusk and once at dawn, when the daylight detector at "
            f"{cell((0, 0, 0))} turns"), line)
        self.assertIn(f"the repeater at {cell((1, 0, 0))} turns 2 ticks", line)


class ChunkBorderTests(MachineSceneCase):
    """Each clock laid astride the chunk border x=16 -- its column at
    (14, 8), the box running from x=14 or below to x=17 or above -- says
    that border last in its ``use`` line, in the writer's words, and its
    result names it; laid at (8, 8), inside the chunk (0, 0), neither
    does. Both sites are ones the shipped verdicts cover, so the dry runs
    exit as sessions that found nothing."""

    CLOCKS = ((repeater_clock, "repeater clock"),
              (hopper_clock, "hopper clock"),
              (daylight_clock, "daylight clock"))

    def test_a_clock_astride_a_border_says_it_and_one_inside_does_not(self):
        directory, _ = self.scene()
        for example, label in self.CLOCKS:
            for at, crossed in (((14, 8), True), ((8, 8), False)):
                with self.subTest(example=label, at=at):
                    printed = []
                    found = example.run(directory, *at, out=printed.append)
                    self.assertEqual(found["problems"], [])
                    first = printed[0]
                    low, high = found["result"].box
                    self.assertTrue(first.startswith(f"{label} at "), first)
                    self.assertEqual(low[0] < 16 <= high[0], crossed)
                    line = printed[2]
                    self.assertTrue(line.startswith(("pull the lever",
                                                     "nothing to pull")),
                                    line)
                    self.assertEqual(BORDER_16 in found["result"].unjudged,
                                     crossed)
                    if crossed:
                        self.assertTrue(line.endswith(f"; {BORDER_16}"),
                                        line)
                    else:
                        self.assertNotIn("chunk border", line)
                    self.assertEqual(printed[-1], DRY)


class LayTests(MachineSceneCase):
    """What ``lay`` gained for these examples."""

    def test_a_rule_with_no_casing_is_said_with_none(self):
        """Night lights' first line has no ``on`` phrase; every other
        example's names its casing, as before."""
        directory, _ = self.scene()
        printed = []
        lamp_switch.lay(directory, NightLights(1), 8, 8, label="night lights",
                        name="night-lights", out=printed.append)
        self.assertEqual(printed[0], (
            "night lights at ((8, 64, 8), (8, 65, 8)), facing south: hash "
            "class 0; it holds no dust and no piston, so a verdict of it "
            "covers every site"))
        printed = []
        lamp_switch.lay(directory, DaylightClock(casing=STONE), 8, 8,
                        label="daylight clock", name="daylight-clock",
                        out=printed.append)
        self.assertIn(", on minecraft:stone: ", printed[0])

    def test_then_and_then_result_are_one_line_or_the_other(self):
        with self.assertRaisesRegex(TypeError, "not both"):
            lamp_switch.lay("a world", NightLights(1), 0, 0, label="x",
                            name="x", then=str,
                            then_result=lambda placed, result: "")

    def test_crossings_are_the_borders_a_result_names(self):
        self.assertEqual(lamp_switch.crossings(_result(
            "x: y", BORDER_16, "it crosses the chunk border z=32: why")),
            [BORDER_16, "it crosses the chunk border z=32: why"])
        self.assertEqual(lamp_switch.crossings(_result("x: y")), [])


if __name__ == "__main__":
    unittest.main()
