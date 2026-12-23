"""DropperElevator: the catalog's "water streams, item elevators", for the
item elevator -- a column of droppers firing up into a chest, fed by a held
clock's wave climbing round it (``craft/build/machines/droppers.py``).

What it lays is written out here literally, as the prototype the game ran,
``later/group9/proto/liftlay.py``'s ``build(n)``, transcribed loop for loop
-- never read back from the code under test -- so a change to it, which
reruns its family in the game, fails here by name. Nothing here reads a
shipped verdict: the writer's tests patch the tables, empty or with passes
made for the test.

* ``LayoutTests`` hold the rule's cells against the prototype at 1, 2 and 3
  units and section 4.1's table cell by cell, its block count and box, its
  roles, ports and nets, the layout digests the development runs ran, one
  layout digest in eight frames, and the twin differing in one repeater.
* ``CountTests`` and ``CasingTests``: what it is made of.
* ``RuleTests`` hold the four refusals over its own parts, each by a layout
  built to break it, and the layout and the twin as they stand.
* ``SignalTests`` hold it at rest by the static signal model.
* ``TilingTests``, ``ArithmeticTests``, ``ScenarioTests``, ``ValueTests``
  and ``WordTests``.
* ``WriterTests`` hold ``Builder.machine`` in the stone scene: refused at
  the default proof with no verdict, and at ``proof="static"`` with both
  nets not judged in the words they come out in; written at ``run`` under
  passes made for the test, naming both nets not judged; and at ``tiled``
  at four units.
* ``ImportTests``: the module imports alone.
"""

from __future__ import annotations

import copy
import importlib
import os
import pickle
import subprocess
import sys
import unittest
from typing import NamedTuple
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft import redstone  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines import droppers, proven  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    HAND,
    Circuit,
)
from heaton_voxel.craft.build.machines.droppers import (  # noqa: E402
    DropperElevator,
)
from heaton_voxel.craft.build.machines.parts import Part  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FRAMES,
    Holds,
    Lying,
    Put,
    Snapshot,
    Still,
    Unchanged,
    Use,
    Wait,
    Wake,
    site_class,
    ticker_ordered,
)
from heaton_voxel.craft.build.machines.timing import (  # noqa: E402
    RepeaterClock,
)
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.style import FROM_PALETTE, Material, Mix  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase  # noqa: E402

_TOOLS = os.path.join(ROOT, "tools")


def _load(name: str):
    # The tools import their siblings by bare name, as they do when run as
    # scripts; tools/ is on the path only for that.
    sys.path.insert(0, _TOOLS)
    try:
        return importlib.import_module(name)
    finally:
        sys.path.remove(_TOOLS)


pm = _load("probe_machines")

STONE = "minecraft:stone"
ANDESITE = "minecraft:andesite"
IRON = "minecraft:iron_ingot"
DROPPER = "minecraft:dropper"
REPEATER = "minecraft:repeater"


def lift(n=1, **given) -> DropperElevator:
    return DropperElevator(n, **given)


# -- the prototype, transcribed ---------------------------------------------

_SIDES = ["east", "south", "west", "north"]
_CLOCK_AT = (-10, 0, 0)


def _rot(cell, turns):
    x, y, z = cell
    for _ in range(turns % 4):
        x, z = -z, x
    return (x, y, z)


def _turn_side(side, turns):
    return _SIDES[(_SIDES.index(side) + turns) % 4]


def _module(level, turns, parts, casing, c_reversed=False):
    def at(x, z, dy=0):
        px, _, pz = _rot((x, 0, z), turns)
        return (px, level + dy, pz)

    def block(x, z, dy=0):
        parts.append(Part.block(at(x, z, dy), casing, casing="line"))

    block(-1, 0)
    parts.append(Part.repeater(at(-2, 0), toward=_turn_side("east", turns),
                               delay=2))
    parts.append(Part.dust(at(-3, 0)))
    parts.append(Part.repeater(
        at(-1, -1),
        toward=_turn_side("south" if c_reversed else "north", turns),
        delay=2))
    parts.append(Part.dust(at(-1, -2)))
    for x, z in ((-2, 0), (-3, 0), (-1, -1), (-1, -2)):
        block(x, z, -1)


def prototype(n, casing=STONE, twin=False) -> Circuit:
    """``proto/liftlay.py``'s ``build(n)``, which the game ran on
    2026-12-14 (``lift2``, ``lift-full``, ``exact``): its parts, no port,
    net or tiles declared."""
    parts = []
    for j in range(n):
        base = 3 * j
        for level in range(3):
            parts.append(Part.dropper((0, base + level, 0), firing="up"))
        _module(base, 0, parts, casing, c_reversed=twin and j == 0)
        parts.append(Part.block((-1, base, -3), casing, casing="line"))
        parts.append(Part.dust((-1, base + 1, -3)))
        _module(base + 1, 1, parts, casing)
        parts.append(Part.block((3, base + 1, -1), casing, casing="line"))
        parts.append(Part.dust((3, base + 2, -1)))
        _module(base + 2, 2, parts, casing)
        for cell in ((1, 3), (0, 3), (-1, 3), (-2, 3), (-3, 3), (-3, 2),
                     (-3, 1)):
            parts.append(Part.dust((cell[0], base + 2, cell[1])))
            parts.append(Part.block((cell[0], base + 1, cell[1]), casing,
                                    casing="line"))
    parts.append(Part.chest((0, 3 * n, 0), front="south"))
    rule = RepeaterClock((1, 1), casing=casing)
    parts += list(rule.circuit().moved(*_CLOCK_AT).parts)
    parts.append(Part.repeater((-4, 0, 0), toward="east", delay=1))
    parts.append(Part.block((-4, -1, 0), casing, casing="line"))
    return Circuit(parts, name="dropper lift" + (" twin" if twin else ""))


def texts(circuit) -> dict:
    return {cell: str(state) for cell, state in circuit.blocks.items()}


#: The layout digests the development runs ran, the prototype's and the
#: rule's alike, at 1, 2 and 3 units; and the twin's at 1.
LAYOUT_DIGESTS = {1: "5cdbc9be6d61", 2: "abce9c3df929", 3: "6575908745b6"}
TWIN_DIGEST = "53ca8a80b582"
TILING_DIGEST = "fee189cc962b"


def frames() -> list:
    return [Frame((0, 0, 0), facing, mirrored=mirrored)
            for facing, mirrored in FRAMES]


class LayoutTests(unittest.TestCase):

    def test_it_lays_the_prototype_the_game_ran_cell_for_cell(self):
        for n in (1, 2, 3):
            made = lift(n)
            with self.subTest(n=n):
                self.assertEqual(texts(made.circuit()), texts(prototype(n)))
                self.assertEqual(dict(made.circuit().roles),
                                 dict(prototype(n).roles))
                self.assertEqual(texts(made.twin()),
                                 texts(prototype(n, twin=True)))

    def test_section_4_1s_table_cell_for_cell(self):
        n = 2
        blocks = lift(n).circuit().blocks

        def name(cell):
            return blocks[cell].name

        def toward(cell):
            # A repeater's facing is its input side.
            opposite = {"north": "south", "south": "north", "east": "west",
                        "west": "east"}
            return opposite[blocks[cell].properties["facing"]]

        for j in range(n):
            b = 3 * j
            for level in range(3):
                self.assertEqual(str(blocks[(0, b + level, 0)]),
                                 "minecraft:dropper[facing=up,"
                                 "triggered=false]")
            # (tap, R, R toward, feed, C, C toward, output) per level.
            table = (
                (b, (-1, 0), (-2, 0), "east", (-3, 0), (-1, -1), "north",
                 (-1, -2)),
                (b + 1, (0, -1), (0, -2), "south", (0, -3), (1, -1),
                 "east", (2, -1)),
                (b + 2, (1, 0), (2, 0), "west", (3, 0), (1, 1), "south",
                 (1, 2)),
            )
            for (level, tap, r, r_toward, feed, c, c_toward,
                 out) in table:
                at = (lambda xz, lv=level: (xz[0], lv, xz[1]))
                with self.subTest(j=j, level=level):
                    self.assertEqual(name(at(tap)), STONE)
                    self.assertEqual((name(at(r)), toward(at(r)),
                                      blocks[at(r)].properties["delay"]),
                                     (REPEATER, r_toward, "2"))
                    self.assertEqual(name(at(feed)),
                                     "minecraft:redstone_wire")
                    self.assertEqual((name(at(c)), toward(at(c)),
                                      blocks[at(c)].properties["delay"]),
                                     (REPEATER, c_toward, "2"))
                    self.assertEqual(name(at(out)),
                                     "minecraft:redstone_wire")
                    for under in (r, feed, c, out):
                        self.assertEqual(
                            name((under[0], level - 1, under[1])), STONE)
            # The links, dust on a block.
            for dust, block in (((-1, b + 1, -3), (-1, b, -3)),
                                ((3, b + 2, -1), (3, b + 1, -1))):
                self.assertEqual((name(dust), name(block)),
                                 ("minecraft:redstone_wire", STONE))
            # The return run, three cells out.
            for x, z in ((1, 3), (0, 3), (-1, 3), (-2, 3), (-3, 3), (-3, 2),
                         (-3, 1)):
                self.assertEqual((name((x, b + 2, z)), name((x, b + 1, z))),
                                 ("minecraft:redstone_wire", STONE))
        self.assertEqual(str(blocks[(0, 3 * n, 0)]),
                         "minecraft:chest[facing=south,type=single,"
                         "waterlogged=false]")
        # The head: the clock at (-10, 0, 0), its lamp at (-5, 0, 0), and
        # the repeater reading it.
        self.assertEqual(name((-5, 0, 0)), "minecraft:redstone_lamp")
        self.assertEqual((name((-4, 0, 0)), toward((-4, 0, 0)),
                          blocks[(-4, 0, 0)].properties["delay"]),
                         (REPEATER, "east", "1"))
        self.assertEqual(name((-4, -1, 0)), STONE)
        self.assertEqual(name((-10, 0, -4)), "minecraft:lever")

    def test_thirty_and_48_n_blocks_in_a_box_14_by_3n_2_by_8(self):
        for n, count in ((1, 78), (2, 126), (3, 174)):
            made = lift(n).circuit()
            with self.subTest(n=n):
                self.assertEqual(len(made.blocks), count)
                self.assertEqual(len(made.blocks), 30 + 48 * n)
                self.assertEqual(made.at(0, 63, 0).box(volume=False),
                                 ((-10, 63, -4), (3, 64 + 3 * n, 3)))

    def test_the_layout_digests_the_development_runs_ran(self):
        for n, digest in LAYOUT_DIGESTS.items():
            with self.subTest(n=n):
                self.assertEqual(lift(n).circuit().layout_digest()[:12],
                                 digest)
                self.assertEqual(prototype(n).layout_digest()[:12], digest)
        self.assertEqual(lift(1).twin().layout_digest()[:12], TWIN_DIGEST)

    def test_eight_layouts_and_one_layout_digest(self):
        placed = [lift(2).turned(frame) for frame in frames()]
        self.assertEqual({each.layout_digest()[:12] for each in placed},
                         {LAYOUT_DIGESTS[2]})
        self.assertEqual(len({each.placed_digest() for each in placed}), 8)

    def test_every_casing_cell_plays_line_but_the_clocks_two(self):
        made = lift(2).circuit()
        stone = {cell for cell, state in made.blocks.items()
                 if state.name == STONE}
        self.assertEqual(set(made.roles.values()), {"line"})
        self.assertEqual(stone - set(made.roles),
                         {(-10, 0, 0), (-10, 0, -3)})

    def test_its_ports_and_nets(self):
        rule = lift(3)
        made = rule.circuit()
        found = {name: (port.cell, port.face, port.kind, port.stand,
                        port.walked)
                 for name, port in made.ports.items()}
        self.assertEqual(found, {
            "enable": ((-10, 0, -4), "north", HAND, (-10, -1, -5), True),
            "in": ((0, 0, 0), "south", "item_in", None, True),
            "out": ((0, 9, 0), "south", "item_out", None, True)})
        self.assertEqual(
            [(net.name, net.sources, net.sinks, net.kind)
             for net in made.nets],
            [("lift", ((0, 0, 0),), ((0, 9, 0),), "items"),
             ("wave", ((-10, 0, -4),),
              tuple((0, level, 0) for level in range(9)), "signal")])
        self.assertEqual(made.strokes, ())
        self.assertEqual(rule.droppers,
                         tuple((0, level, 0) for level in range(9)))
        self.assertEqual(rule.chest, (0, 9, 0))
        self.assertEqual(rule.taps[:3], ((-1, 0, 0), (0, 1, -1), (1, 2, 0)))
        self.assertEqual(rule.taps[3:6], ((-1, 3, 0), (0, 4, -1), (1, 5, 0)))

    def test_every_container_is_written_empty(self):
        made = lift(2).circuit()
        for cell, contents in made.block_entities.items():
            with self.subTest(cell=cell):
                self.assertEqual(contents.items, ())
        self.assertEqual(
            sorted(made.block_entities),
            sorted([(0, level, 0) for level in range(7)]))

    def test_its_twin_differs_in_one_repeater_alone(self):
        for n in (1, 2, 3):
            rule, twin = lift(n).circuit(), lift(n).twin()
            with self.subTest(n=n):
                differ = {cell for cell in rule.blocks
                          if rule.blocks[cell] != twin.blocks.get(cell)}
                self.assertEqual(set(twin.blocks), set(rule.blocks))
                self.assertEqual(differ, {(-1, 0, -1)})
                self.assertEqual(rule.blocks[(-1, 0, -1)].properties
                                 ["facing"], "south")
                self.assertEqual(twin.blocks[(-1, 0, -1)].properties
                                 ["facing"], "north")
                self.assertEqual(twin.blocks[(-1, 0, -1)].name, REPEATER)
                self.assertIsNone(twin.tiles)
                self.assertEqual((twin.nets, twin.ports),
                                 (rule.nets, rule.ports))


class CountTests(unittest.TestCase):

    def test_one_to_twenty_and_twenty_one_refused(self):
        for n in (1, 4, 20):
            self.assertEqual(lift(n).count, n)
        with self.assertRaises(NBTError) as caught:
            lift(21)
        self.assertIn("20 units at most, 60 levels", str(caught.exception))
        with self.assertRaises(NBTError):
            lift(0)

    def test_what_is_no_count(self):
        for count in (True, 2.0, "2", None):
            with self.subTest(count=count):
                with self.assertRaises(TypeError):
                    lift(count)

    def test_the_units_the_game_runs(self):
        self.assertEqual(DropperElevator.UNITS, (1, 2, 3))
        self.assertEqual(DropperElevator.MOST, 20)


class CasingTests(unittest.TestCase):

    def test_a_mix_a_material_and_no_block(self):
        for casing in (Mix([(STONE, 1)]), Material(STONE), FROM_PALETTE,
                       None, 7):
            with self.subTest(casing=casing):
                with self.assertRaises(TypeError):
                    lift(1, casing=casing)

    def test_a_casing_that_cannot_carry_it_is_refused_by_name(self):
        for casing in ("minecraft:glass", "minecraft:sand",
                       "minecraft:oak_stairs"):
            with self.subTest(casing=casing):
                with self.assertRaises(NBTError) as caught:
                    lift(1, casing=casing)
                self.assertTrue(str(caught.exception).startswith(
                    f"DropperElevator refuses casing={casing}"),
                    str(caught.exception))

    def test_stone_unless_said_and_andesite_carries_it(self):
        self.assertEqual(lift(1).casing.name, STONE)
        self.assertEqual(lift(1), lift(1, casing=STONE))
        made = lift(1, casing=ANDESITE).circuit()
        self.assertEqual(made.blocks[(-1, 0, 0)].name, ANDESITE)
        self.assertEqual(made.blocks[(-10, 0, 0)].name, ANDESITE)


def _broken(extra, n=1) -> list:
    """The rule's own parts at ``n`` units, with ``extra`` parts added."""
    parts = droppers._layout(n, BlockState(STONE), False)[0]
    return list(parts) + list(extra)


class RuleTests(unittest.TestCase):
    """The four refusals over its own parts, each shown by a layout built
    to break it."""

    def refused(self, extra, n=1) -> str:
        with self.assertRaises(NBTError) as caught:
            droppers._checked(_broken(extra, n))
        words = str(caught.exception)
        self.assertTrue(words.startswith(
            "DropperElevator refuses its layout: "), words)
        return words

    def test_its_layout_and_every_count_meet_all_four(self):
        for n in (1, 2, 3, 5):
            droppers._checked(_broken((), n))

    def test_the_nearest_dust_is_3_off_and_the_nearest_torch_9(self):
        made = lift(3).circuit()
        drops = [cell for cell, state in made.blocks.items()
                 if state.name == DROPPER]

        def nearest(names):
            return min(sum(abs(a - b) for a, b in zip(cell, d))
                       for cell, state in made.blocks.items()
                       if state.name in names for d in drops)

        self.assertEqual(nearest({"minecraft:redstone_wire"}), 3)
        self.assertEqual(nearest({"minecraft:redstone_torch",
                                  "minecraft:redstone_wall_torch"}), 9)

    def test_1_a_repeater_or_a_comparator_facing_into_a_dropper(self):
        for part, word in ((Part.repeater((0, 0, 1), toward="north"),
                            "repeater"),
                           (Part.comparator((0, 0, 1), toward="north"),
                            "comparator")):
            with self.subTest(word=word):
                words = self.refused([part])
                self.assertIn(f"the {word} at (0, 0, 1) faces into the "
                              f"dropper at (0, 0, 0)", words)

    def test_2_a_tap_that_touches_a_second_dropper(self):
        words = self.refused([Part.dropper((-1, 0, 1), firing="up")])
        self.assertIn("the tap at (-1, 0, 0), which the repeater at "
                      "(-2, 0, 0) powers", words)
        self.assertIn("touches a second dropper", words)

    def test_2_a_stray_repeater_facing_a_cell_beside_a_dropper(self):
        words = self.refused([Part.repeater((1, 0, 1), toward="west")])
        self.assertIn("the repeater at (1, 0, 1) faces (0, 0, 1), beside "
                      "the dropper at (0, 0, 0), and is not that dropper's "
                      "own tap repeater", words)
        # A comparator there is refused the same way.
        words = self.refused([Part.comparator((1, 0, 1), toward="west")])
        self.assertIn("the comparator at (1, 0, 1) faces (0, 0, 1)", words)

    def test_2_a_stray_facing_the_chest_is_the_one_named(self):
        # It faces a cell beside the top dropper, the chest's, and sorts
        # before the dropper's own tap repeater at (2, 2, 0): a tap is level
        # with its dropper and conducts, so the stray is the one named.
        words = self.refused([Part.repeater((0, 3, 1), toward="north")])
        self.assertIn("the repeater at (0, 3, 1) faces (0, 3, 0), beside "
                      "the dropper at (0, 2, 0), and is not that dropper's "
                      "own tap repeater", words)
        self.assertNotIn("(2, 2, 0)", words)

    def test_2_a_diode_into_a_block_that_conducts_beside_the_chest(self):
        for n in (1, 2):
            top = 3 * n
            for part, word in (
                    (Part.repeater((2, top, 0), toward="west"), "repeater"),
                    (Part.comparator((2, top, 0), toward="west"),
                     "comparator")):
                with self.subTest(n=n, word=word):
                    words = self.refused(
                        [Part.block((1, top, 0), STONE), part], n)
                    self.assertIn(
                        f"the {word} at (2, {top}, 0) faces into "
                        f"(1, {top}, 0), which conducts, beside the cell "
                        f"(0, {top}, 0) over the top dropper at "
                        f"(0, {top - 1}, 0)", words)
                    self.assertIn("held on it fires once", words)
        # Facing air beside the chest, it powers nothing there.
        droppers._checked(_broken([Part.repeater((2, 3, 0),
                                                 toward="west")]))

    def test_3_a_torch_or_a_block_of_redstone_that_powers_the_chest(self):
        words = self.refused([Part.block((0, 3, 1),
                                         "minecraft:redstone_block")])
        self.assertIn("the block of redstone at (0, 3, 1) stands beside the "
                      "cell (0, 3, 0) over the top dropper", words)
        words = self.refused([Part.block((0, 3, 1), STONE),
                              Part.torch((0, 3, 2), on="down")])
        self.assertIn("the redstone torch at (0, 3, 2) can power the cell "
                      "(0, 3, 0) over the top dropper", words)

    def test_4_dust_that_powers_the_chest(self):
        # Three off the top dropper, beside a block that conducts beside
        # the chest, which it points into.
        words = self.refused([Part.block((0, 3, 1), STONE),
                              Part.dust((0, 3, 2))])
        self.assertIn("the dust at (0, 3, 2) can power the cell (0, 3, 0) "
                      "over the top dropper", words)
        # And on top of that block.
        words = self.refused([Part.block((0, 3, 1), STONE),
                              Part.dust((0, 4, 1))])
        self.assertIn("the dust at (0, 4, 1) can power the cell (0, 3, 0)",
                      words)
        # Only the top dropper reads the cell over it as the chest's: at
        # 2 units the chest is at (0, 6, 0).
        words = self.refused([Part.block((0, 6, 1), STONE),
                              Part.dust((0, 6, 2))], 2)
        self.assertIn("the cell (0, 6, 0) over the top dropper", words)

    def test_2_the_twins_turned_repeater_breaks_it_on_purpose(self):
        with self.assertRaises(NBTError) as caught:
            droppers._checked(
                droppers._layout(1, BlockState(STONE), True)[0])
        self.assertIn("the repeater at (-1, 0, -1) faces (-1, 0, 0)",
                      str(caught.exception))
        # And the twin is still built: it is not held to the rules.
        self.assertEqual(lift(1).twin().blocks[(-1, 0, -1)].name, REPEATER)

    def test_3_a_torch_within_two_and_a_block_of_redstone_beside(self):
        for part in (Part.torch((1, 0, 1), on="down"),
                     Part.torch((2, 0, 0), on="down")):
            with self.subTest(part=part):
                words = self.refused([part])
                self.assertIn(f"the redstone torch at {part.at} is within "
                              "taxicab distance 2 of the dropper at "
                              "(0, 0, 0)", words)
        words = self.refused([Part.block((1, 0, 0),
                                         "minecraft:redstone_block")])
        self.assertIn("the block of redstone at (1, 0, 0) stands beside the "
                      "dropper at (0, 0, 0)", words)
        # Two off, a block of redstone is let be: it changes nothing.
        droppers._checked(_broken([Part.block((2, 0, 0),
                                              "minecraft:redstone_block")]))

    def test_4_dust_two_off_in_a_straight_line(self):
        words = self.refused([Part.dust((2, 0, 0))])
        self.assertIn("the dust at (2, 0, 0) is within taxicab distance 2 "
                      "of the dropper at (0, 0, 0)", words)

    def test_4_dust_diagonal_at_the_droppers_level(self):
        words = self.refused([Part.dust((1, 0, 1))])
        self.assertIn("the dust at (1, 0, 1) is within taxicab distance 2 "
                      "of the dropper at (0, 0, 0)", words)

    def test_4_dust_a_level_up_and_one_aside(self):
        # Over the top dropper, so no nearer dropper is what refuses it.
        words = self.refused([Part.dust((1, 3, 0))])
        self.assertIn("the dust at (1, 3, 0) is within taxicab distance 2 "
                      "of the dropper at (0, 2, 0)", words)

    def test_4_dust_a_knights_move_away_is_let_be(self):
        # (2, 3, 0) and (0, 4, 1) are two from the chest's cell, with air
        # between, so they power nothing the top dropper reads.
        for cell in ((3, 0, 0), (2, 0, 1), (2, 1, 1), (2, 3, 0), (0, 4, 1)):
            with self.subTest(cell=cell):
                droppers._checked(_broken([Part.dust(cell)]))

    def test_the_constructor_holds_its_layout_to_them(self):
        made = droppers._layout

        def broken(n, casing, twin):
            parts, unit, tail = made(n, casing, twin)
            return list(parts) + [Part.dust((2, 0, 0))], unit, tail

        with mock.patch.object(droppers, "_layout", broken):
            with self.assertRaises(NBTError) as caught:
                DropperElevator(1)
        self.assertIn("the dust at (2, 0, 0)", str(caught.exception))


class SignalTests(unittest.TestCase):
    """The static signal model -- the oracle here, which
    ``fixtures/redstone.json`` holds to the game."""

    def test_at_rest_no_fault_in_any_frame(self):
        for n in (1, 2, 3):
            for made in (lift(n).circuit(), lift(n).twin()):
                for frame in frames()[::3]:
                    with self.subTest(circuit=made.name, n=n, frame=frame):
                        placed = made.turned(frame)
                        cells = dict(placed.world_cells())
                        report = redstone.rest_state(PlanView.of(cells),
                                                     list(cells))
                        self.assertEqual(
                            (report.faults, report.jammed, report.unjudged),
                            ((), (), ()))

    def test_it_is_not_ticker_ordered(self):
        placed = lift(2).turned(Frame((0, 63, 0), "south"))
        self.assertIsNone(ticker_ordered(
            placed.to_schematic(proven.DATA_VERSION)))


class TilingTests(unittest.TestCase):

    def test_one_tiling_text_at_counts_1_2_3_and_5(self):
        made = [lift(n).circuit() for n in (1, 2, 3, 5)]
        self.assertEqual(len({each.tiling_text() for each in made}), 1)
        self.assertEqual({each.tiling_digest()[:12] for each in made},
                         {TILING_DIGEST})

    def test_its_tiles_are_one_unit_of_three_levels_and_the_chest(self):
        for n in (1, 3):
            tiles = lift(n).circuit().tiles
            with self.subTest(n=n):
                self.assertEqual((tiles.count, tiles.step), (n, (0, 3, 0)))
                self.assertEqual(len(tiles.unit), 48)
                self.assertEqual({cell[1] for cell in tiles.unit},
                                 {-1, 0, 1, 2})
                self.assertEqual(tiles.tail, ((0, 3 * n, 0),))
                self.assertEqual(tiles.items, ())

    def test_a_casing_moves_the_tiling(self):
        self.assertNotEqual(
            lift(2, casing=ANDESITE).circuit().tiling_digest()[:12],
            TILING_DIGEST)


class ArithmeticTests(unittest.TestCase):

    def test_first_all_and_stopped(self):
        self.assertEqual(lift(1).arithmetic(),
                         {"first": 32, "all": 212, "stopped": 30})
        self.assertEqual(lift(2).arithmetic(),
                         {"first": 56, "all": 236, "stopped": 54})
        self.assertEqual(lift(3).arithmetic(),
                         {"first": 80, "all": 260, "stopped": 78})
        for n in (1, 4, 20):
            h = 3 * n
            self.assertEqual(lift(n).arithmetic(),
                             {"first": 8 * h + 8, "all": 8 * h + 188,
                              "stopped": 8 * h + 6})

    def test_its_measures(self):
        for n in (1, 2, 3):
            self.assertEqual(lift(n).measures(),
                             {"lift": lift(n).arithmetic()})


class ScenarioTests(unittest.TestCase):

    def test_lift_step_for_step(self):
        for n in (1, 3):
            h = 3 * n
            scenario = lift(n).scenarios()[0]
            with self.subTest(n=n):
                self.assertEqual(scenario.name, "lift")
                self.assertEqual(list(scenario.steps), [
                    Snapshot("rest"), Wake(),
                    Unchanged("rest", name="at_rest"),
                    Put((0, 0, 0), IRON, 16), Use((-10, 0, -4)),
                    Holds((0, h, 0), IRON, 1, within=8 * h + 8,
                          name="first"),
                    Holds((0, h, 0), IRON, 16, within=8 * h + 188,
                          name="all"),
                    *[Holds((0, level, 0), None, 0, name=f"empty_{level}")
                      for level in range(h)],
                    Lying((-11, -2, -5), (4, h + 1, 4), None, 0,
                          name="none_loose"),
                    Use((-10, 0, -4)),
                    Still(timeout=8 * h + 26, name="stopped"),
                    Unchanged("rest", name="restored")])

    def test_its_loose_box_is_the_box_grown_by_one(self):
        for n in (1, 2, 3):
            # Placed on the floor block y -1, so its cells are its own.
            low, high = lift(n).at(0, -1, 0).box(volume=False)
            step = [step for step in lift(n).scenarios()[0].steps
                    if isinstance(step, Lying)][0]
            self.assertEqual((step.low, step.high),
                             (tuple(c - 1 for c in low),
                              tuple(c + 1 for c in high)))

    def test_restart_at_two_units_alone(self):
        self.assertEqual([s.name for s in lift(1).scenarios()], ["lift"])
        self.assertEqual([s.name for s in lift(3).scenarios()], ["lift"])
        lifted, restart = lift(2).scenarios()
        self.assertEqual(lifted.name, "lift")
        lever, chest = (-10, 0, -4), (0, 6, 0)
        self.assertEqual(list(restart.steps), [
            Snapshot("rest"), Wake(), Unchanged("rest", name="at_rest"),
            Put((0, 0, 0), IRON, 8), Use(lever), Wait(67), Use(lever),
            Still(timeout=300, name="halted"),
            Unchanged("rest", name="rest_again"),
            Use(lever), Holds(chest, IRON, 8, within=400, name="all"),
            Use(lever), Still(timeout=300, name="stopped"),
            Unchanged("rest", name="restored"),
            Lying((-11, -2, -5), (4, 7, 4), None, 0, name="none_loose")])

    def test_its_cases(self):
        one = lift(1)
        self.assertEqual(
            [(case, circuit, expect)
             for case, circuit, _, expect in one.cases()],
            [("dropper_elevator_1", one.circuit(), "pass"),
             ("dropper_elevator_1_twin", one.twin(), "fail")])
        for n in (2, 3):
            self.assertEqual([(case, expect) for case, _, _, expect
                              in lift(n).cases()],
                             [(f"dropper_elevator_{n}", "pass")])
        self.assertEqual(one.cases()[1][2], one.twin_scenarios())
        self.assertEqual([s.name for s in one.twin_scenarios()], ["lift"])
        # At 2 units, where the rule also runs its restart, the twin is
        # asked the lift alone.
        self.assertEqual([s.name for s in lift(2).twin_scenarios()],
                         ["lift"])

    def test_its_cases_compile_through_the_probe(self):
        for n in (1, 2):
            for case_id, made, scenarios, expect in lift(n).cases():
                with self.subTest(case=case_id):
                    compiled = pm.compile_circuit_cases(
                        case_id, "droppers", made, scenarios, expect=expect,
                        data_version=proven.DATA_VERSION)
                    self.assertEqual(len(compiled), 8 * len(scenarios))
                    self.assertTrue(all(case.positional
                                        for case in compiled))
                    self.assertEqual({case.pin for case in compiled},
                                     {made.layout_digest()})
                    self.assertTrue(all(pm.deterministic_required(case)
                                        for case in compiled))
                    self.assertFalse(any(pm.trace_by_chance(case)
                                         for case in compiled))


class ValueTests(unittest.TestCase):

    def test_equal_hashable_immutable_copied_and_pickled(self):
        one, two = lift(2), lift(2)
        self.assertEqual(one, two)
        self.assertEqual(hash(one), hash(two))
        self.assertNotEqual(one, lift(3))
        self.assertNotEqual(one, lift(2, casing=ANDESITE))
        self.assertIs(copy.copy(one), one)
        self.assertIs(copy.deepcopy(one), one)
        self.assertEqual(pickle.loads(pickle.dumps(one)), one)
        with self.assertRaises(AttributeError):
            one.count = 3
        self.assertIs(one.circuit(), one.circuit())
        self.assertIs(one.twin(), one.twin())
        self.assertEqual(repr(one),
                         "<DropperElevator count=2 casing=minecraft:stone>")
        self.assertEqual(droppers.__all__, ["DropperElevator"])

    def test_at_and_turned_place_the_circuit(self):
        one = lift(2)
        self.assertEqual(one.at(4, 63, 5), one.circuit().at(4, 63, 5))
        frame = Frame((4, 63, 5), "west", mirrored=True)
        self.assertEqual(one.turned(frame), one.circuit().turned(frame))


class WordTests(unittest.TestCase):

    def test_describe_says_how_the_bottom_dropper_is_reached(self):
        words = lift(2).describe()
        self.assertIn("A dropper elevator of 2 units, 6 droppers", words)
        self.assertIn("The bottom dropper is reached from the north, "
                      "between the clock and the column: step over the feed "
                      "dust or the repeater just west of the column", words)
        self.assertIn("into the pocket south of the bottom dropper, and "
                      "open its south face", words)
        self.assertIn("pull the lever on the clock (enable)", words)
        self.assertIn("the first item 56 ticks after the pull", words)
        self.assertIn("64 in 812 ticks", words)
        self.assertIn("proof='static' writes none", words)
        self.assertIn("1 unit, 3 droppers", lift(1).describe())
        self.assertIn("power reaching the chest's cell holds the top "
                      "dropper on", words)


class Tiling(NamedTuple):
    """``proven.TILINGS``'s entry, as the tiled path reads it."""

    counts: tuple
    placed: tuple
    fillings: tuple


def run_verdicts(n) -> dict:
    """Passes of the lift of ``n`` units at each of the eight frames over
    every class and residue, pinned to each turned layout's own digest:
    what the writer's tests patch ``proven.VERDICTS`` with. No number of
    the game's is in it."""
    rule = lift(n)
    made = rule.circuit()
    scenarios = rule.scenarios()
    found = []
    for facing, mirrored in FRAMES:
        turned = made.turned(Frame((0, 0, 0), facing, mirrored=mirrored))
        found.append(proven.Verdict(
            facing=facing, mirrored=mirrored, outcome="pass",
            classes=proven.ALL_CLASSES, seams=frozenset(range(16)),
            positional=True, scenarios=tuple(s.name for s in scenarios),
            scenario_digests=tuple(s.digest() for s in scenarios),
            failed=None, rule=f"dropper_elevator_{n}", family="droppers",
            placed=turned.placed_digest(), deterministic=True, launches=2,
            repeats=5, game=proven.GAME_VERSION,
            data_version=proven.DATA_VERSION))
    return {made.layout_digest(): tuple(found)}


def tilings() -> dict:
    """Counts 1, 2 and 3 of the lift's tiling, as each stood in every
    frame: what the tiled write patches ``proven.TILINGS`` with."""
    made = lift(1).circuit()
    placed = tuple(
        (facing, mirrored,
         made.turned(Frame((0, 0, 0), facing, mirrored=mirrored))
         .placed_tiling_digest()) for facing, mirrored in FRAMES)
    counts = tuple((n, lift(n).circuit().layout_digest())
                   for n in DropperElevator.UNITS)
    return {made.tiling_digest(): Tiling(counts, placed, ((),))}


#: The bottom dropper's floor block: facing south the lever stands 10 west
#: and 4 north of it, at (2, 64, 8), and the writer reads 16 blocks round
#: it, all inside the scene's chunks (-16..47).
AT = (12, FLOOR, 12)

#: The words the writer says of each net, as they came out.
_LIFT_STEP = ("net lift: (12, 64, 12): the dropper at (12, 64, 12) would "
              "pass items into the dropper at (12, 65, 12), but a dropper "
              "passes an item on only when it is fired, and what fires it is "
              "not followed")
_LIFT_CHEST = ("net lift: (12, {top}, 12): whether items from (12, 64, 12) "
               "reach the chest at (12, {top}, 12) cannot be said: the "
               "dropper at (12, 64, 12) would pass items into the dropper at "
               "(12, 65, 12), but a dropper passes an item on only when it "
               "is fired, and what fires it is not followed")
_WAVE = ("net wave: (12, {y}, 12): whether throwing the lever at "
         "(2, 64, 8) changes the dropper at (12, {y}, 12) cannot be said: a "
         "loop through (2, 64, 11), (2, 64, 13), (2, 64, 14), (3, 64, 12), "
         "(3, 64, 14), (4, 64, 12), (4, 64, 14), (5, 64, 12) and 3 more: a "
         "clock or a latch, whose state depends on timing this model does "
         "not follow")
_NOT_JUDGED = "not judged, and the game has not run this layout: "


def net_words(n) -> list:
    """What the writer says of both nets of the lift of ``n`` units at
    :data:`AT`, facing south: the lift's two lines, then the wave's, one a
    dropper."""
    top = 64 + 3 * n
    return ([_LIFT_STEP, _LIFT_CHEST.format(top=top)]
            + [_WAVE.format(y=64 + level) for level in range(3 * n)])


class WriterTests(MachineSceneCase):
    """``Builder.machine`` over the lift."""

    def setUp(self):
        super().setUp()
        self.verdicts: dict = {}
        self.tilings: dict = {}
        for name, table in (("VERDICTS", self.verdicts), ("PLAYED", {}),
                            ("CLASSES", {}), ("TILINGS", self.tilings)):
            patcher = mock.patch.object(proven, name, table, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)

    def write(self, made, frame=None, **given):
        _, save = self.scene()
        placed = made.turned(frame or Frame(AT, "south"))
        low, high = placed.box(volume=False)
        self.assertIsNotNone(site_class(low, tuple(
            top - bottom + 1 for bottom, top in zip(low, high))),
            "an interior site")
        b = Builder(save)
        return save, b, placed, b.machine(
            placed, dig=True,
            doorstep=placed.world_cell(DropperElevator.STAND), **given)

    def test_the_default_proof_refuses_it_with_no_verdict(self):
        with self.assertRaises(Refused) as caught:
            self.write(lift(1).circuit())
        self.assertEqual(
            list(caught.exception.faults),
            [f"static, 26.4.1: nothing here has run this layout in the game "
             f"(layout {LAYOUT_DIGESTS[1]}...)"])

    def test_static_refuses_it_naming_both_nets_not_judged(self):
        for n in (1, 2):
            with self.subTest(n=n):
                with self.assertRaises(Refused) as caught:
                    self.write(lift(n).circuit(), proof="static")
                self.assertEqual(
                    list(caught.exception.faults),
                    [_NOT_JUDGED + words for words in net_words(n)])

    def test_written_at_run_naming_both_nets_not_judged(self):
        self.verdicts.update(run_verdicts(2))
        save, b, placed, result = self.write(lift(2).circuit())
        self.assertEqual(result.proof.level, "run", str(result.proof))
        self.assertEqual(result.written + result.already, 126)
        for words in net_words(2):
            self.assertIn(words, result.unjudged)
        self.assertEqual(placed.verify(save, at_rest=True), [])
        report = b.finish()
        self.assertEqual((report.machines, report.machines_not_at_rest,
                          report.unsupported), ([], [], []))

    def test_written_at_run_in_all_eight_frames(self):
        self.verdicts.update(run_verdicts(1))
        for facing, mirrored in FRAMES:
            frame = Frame(AT, facing, mirrored=mirrored)
            with self.subTest(frame=frame):
                _, _, _, result = self.write(lift(1).circuit(), frame)
                self.assertEqual(result.proof.level, "run",
                                 str(result.proof))

    def test_four_units_are_written_at_tiled(self):
        for n in DropperElevator.UNITS:
            self.verdicts.update(run_verdicts(n))
        self.tilings.update(tilings())
        _, _, _, result = self.write(lift(4).circuit())
        self.assertEqual(result.proof.level, "tiled", str(result.proof))


class ImportTests(unittest.TestCase):

    def test_the_module_imports_alone(self):
        done = subprocess.run(
            [sys.executable, "-c",
             "import heaton_voxel.craft.build.machines.droppers as m; "
             "print(m.DropperElevator.__name__)"],
            cwd=ROOT, capture_output=True, text=True, timeout=120)
        self.assertEqual((done.returncode, done.stdout.strip()),
                         (0, "DropperElevator"), done.stderr)


if __name__ == "__main__":
    unittest.main()
