"""Tests for craft.build.machines.timing: ``RepeaterClock``, a torch and
two repeaters in a ring of dust beating while a lever is on, and
``DaylightClock``, a lamp that blinks at dusk and at dawn -- and their
twins.

None of these reads a verdict: what the game answered for the clocks is
their family's fixture's. What each lays is written out here literally --
its cells by the design's tables (the core set's group-1 design, sections
4.4 and 4.6), built as the prototypes the development runs of 2026-11-30
ran were built (``proto/clocks2.py`` and ``proto/sensors2.py``), its ports,
nets and scenarios -- never read back from the code under test, so a
change to any of them, which reruns its family in the game, fails here by
name.

* ``RepeaterRuleTests`` hold the repeater clock: its 27 cells, the layout
  digest of the prototype built from the table, its ports and net, the twin
  one cell off, its refusals, its value semantics and its placement.
* ``RepeaterArithmeticTests`` hold its period, first rise, lit and dark
  spans and its stop to a tick-by-tick model of each part's delay, worked
  out here, for every pair of delays 1 to 4.
* ``RepeaterScenarioTests`` hold the ``run`` scenario: built from the
  edges, its stop inside the lit span, step for step at ``(1, 1)``.
* ``DaylightRuleTests``, ``DaylightScenarioTests`` hold the daylight clock:
  its cells, its sky need, its night stand differing in play alone, its
  twin, its two ``Delay`` steps and its three cases.
* ``StandingTests`` hold what the static model says of all five circuits,
  and ``CaseTests`` that every case compiles through the probe's own
  planner under the ids of the design's section 4.
"""

from __future__ import annotations

import copy
import importlib
import os
import pickle
import sys
import unittest
from unittest import mock

from heaton_voxel.blocks import BlockState
from heaton_voxel.craft import redstone
from heaton_voxel.craft._plan import PlanView
from heaton_voxel.craft.block_facts import CUBE
from heaton_voxel.craft.build.machines import timing
from heaton_voxel.craft.build.machines.circuit import Circuit, HAND, Net, Port
from heaton_voxel.craft.build.machines.parts import Part
from heaton_voxel.craft.build.machines.scenario import (
    Delay, Expect, Sample, SetTime, Snapshot, Unchanged, Use, Wait, Wake,
    layout_block_entities, layout_cells, schematic_digest)
from heaton_voxel.craft.build.machines.standing import played
from heaton_voxel.craft.build.machines.timing import (DaylightClock,
                                                      RepeaterClock)
from heaton_voxel.craft.contents import Contents
from heaton_voxel.craft.errors import IllegalBlock
from heaton_voxel.craft.geometry import Frame
from heaton_voxel.craft.style import FROM_PALETTE, Material, Mix
from heaton_voxel.nbt import NBTError
from heaton_voxel.schem import Schematic

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_TOOLS = os.path.join(_ROOT, "tools")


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
DETECTOR = "minecraft:daylight_detector"
VERSION = 5023
FRAMES = tuple((facing, mirrored) for facing in ("south", "west", "north",
                                                 "east")
               for mirrored in (False, True))
PAIRS = tuple((d1, d2) for d1 in range(1, 5) for d2 in range(1, 5))

# -- the repeater clock's cells, by the design's table (section 4.4) ---------

LOOP, TORCH, FIRST, SECOND = (0, 0, 0), (1, 0, 0), (2, 0, 0), (0, 0, 1)
RING = ((3, 0, 0), (3, 0, 1), (3, 0, 2), (2, 0, 2), (1, 0, 2), (0, 0, 2))
LAMP_DUST, LAMP = (4, 0, 0), (5, 0, 0)
HOLD_DUST, HOLD, LEVER_BLOCK, LEVER = ((0, 0, -1), (0, 0, -2), (0, 0, -3),
                                       (0, 0, -4))

#: The prototypes' layout digests (``proto/clocks2.py``'s
#: ``repeater_clock``, the circuits the development runs ran), 12 hex
#: digits, at (1, 1) and (4, 4), and their twins.
PROTOTYPE = {(1, 1): "1a98dad32a05", (4, 4): "e26076e7a7a8"}
PROTOTYPE_TWIN = {(1, 1): "60a029220169", (4, 4): "dc65cf983376"}


def prototype(d1: int, d2: int, *, toward: str = "east") -> Circuit:
    """The design's table, built part for part as the prototype the
    development runs ran was built (``proto/clocks2.py``)."""
    dust = list(RING) + [LAMP_DUST, HOLD_DUST]
    stand = [FIRST, SECOND, LAMP] + dust
    floor = sorted({(x, -1, z) for (x, _, z) in stand})
    parts = [Part.block(c, STONE, casing="line") for c in floor]
    parts += [Part.block(LOOP, STONE), Part.block(LEVER_BLOCK, STONE)]
    parts.append(Part.torch(TORCH, on="west", lit=False))
    parts.append(Part.repeater(FIRST, toward=toward, delay=d1))
    parts.append(Part.repeater(SECOND, toward="north", delay=d2))
    parts += [Part.dust(c) for c in dust]
    parts.append(Part.torch(HOLD, on="north", lit=True))
    parts.append(Part.lever(LEVER, on="south"))
    parts.append(Part.lamp(LAMP))
    return Circuit(parts, name="repeater clock",
                   ports=[Port("enable", LEVER, "north", HAND,
                               stand=(0, -1, -5)),
                          Port("out", LAMP, "east", "power_out")],
                   nets=[Net("clock", (LEVER,), (LAMP,))])


def repeater_table(d1: int, d2: int) -> dict:
    """``{cell: (name, props)}``: the parts of section 4.4's table above
    the floor, each with the properties the table names."""
    cells = {LOOP: (STONE, {}), LEVER_BLOCK: (STONE, {}),
             TORCH: ("minecraft:redstone_wall_torch",
                     {"facing": "east", "lit": "false"}),
             FIRST: ("minecraft:repeater",
                     {"facing": "west", "delay": str(d1), "powered": "false",
                      "locked": "false"}),
             SECOND: ("minecraft:repeater",
                      {"facing": "south", "delay": str(d2),
                       "powered": "false", "locked": "false"}),
             HOLD: ("minecraft:redstone_wall_torch",
                    {"facing": "south", "lit": "true"}),
             LEVER: ("minecraft:lever",
                     {"face": "wall", "facing": "north", "powered": "false"}),
             LAMP: ("minecraft:redstone_lamp", {"lit": "false"})}
    for cell in RING + (LAMP_DUST, HOLD_DUST):
        cells[cell] = ("minecraft:redstone_wire", {})
    return cells


def repeater_floor() -> list:
    """The 11 cells of the floor course: under every dust, repeater and
    the lamp."""
    standing = (FIRST, SECOND, LAMP, LAMP_DUST, HOLD_DUST) + RING
    return sorted({(x, -1, z) for (x, _, z) in standing})


def repeater(d1: int = 1, d2: int = 1, **kw) -> RepeaterClock:
    kw.setdefault("casing", STONE)
    return RepeaterClock((d1, d2), **kw)


# -- a tick-by-tick model of the repeater clock's parts -----------------------

def simulate(d1: int, d2: int, ticks: int, stop: int | None = None) -> dict:
    """The clock's signals at each tick from the pull at 0 to ``ticks``,
    worked out from each part's own delay and nothing of the rule: the
    lever on from 0 to ``stop``; the hold, a torch, out 2 ticks after its
    block is powered; the loop block powered by the hold or the second
    repeater; the loop's torch out 2 ticks after its block is powered and
    lit 2 after it is not; each repeater ``2 delay`` ticks behind its
    input, the ring's dust carrying at once; and the lamp lit while the
    first repeater is on and for 4 ticks after. Before 0 every signal is
    at rest. ``{name: [value at tick 0, 1, ...]}``."""
    start = -40
    span = range(start, ticks + 1)
    lever, hold, block, torch, first, second, lamp = ({} for _ in range(7))

    for t in span:
        lever[t] = 0 <= t and (stop is None or t < stop)
        hold[t] = not lever.get(t - 2, False)
        torch[t] = not block.get(t - 2, True)
        first[t] = torch.get(t - 2 * d1, False)
        second[t] = first.get(t - 2 * d2, False)
        block[t] = hold[t] or second[t]
        lamp[t] = any(first.get(s, False) for s in range(t - 4, t + 1))
    window = range(0, ticks + 1)
    return {name: [table[t] for t in window]
            for name, table in (("lever", lever), ("hold", hold),
                                ("block", block), ("torch", torch),
                                ("first", first), ("second", second),
                                ("lamp", lamp))}


def rises(signal: list) -> list:
    return [t for t in range(1, len(signal))
            if signal[t] and not signal[t - 1]]


def falls(signal: list) -> list:
    return [t for t in range(1, len(signal))
            if signal[t - 1] and not signal[t]]


def at_rest(signals: dict, since: int) -> bool:
    """Every signal of the clock as it stands at rest from tick ``since``
    on: the hold lit, its block powered, the loop's torch out, both
    repeaters off and the lamp dark."""
    return all(signals["hold"][t] and signals["block"][t]
               and not signals["torch"][t] and not signals["first"][t]
               and not signals["second"][t] and not signals["lamp"][t]
               for t in range(since, len(signals["lamp"])))


# -- the daylight clock's cells, by the design's table (section 4.6) ---------

D_DETECTOR, D_REPEATER, D_OBSERVER, D_LAMP = ((0, 0, 0), (1, 0, 0),
                                              (2, 0, 0), (3, 0, 0))

#: The prototype's schematic digests (``proto/sensors2.py``'s ``clock``,
#: the layouts the development runs ran), 12 hex digits: by day, at night
#: and the twin.
PROTOTYPE_DAYLIGHT = {"day": "dea62e97d0a6", "night": "bd6c9b3f94dc",
                      "twin": "e1695deb5778"}


def daylight_prototype(night: bool = False, watching: str = "west"):
    """The prototype's raw layout as ``proto/sensors2.py`` wrote it: a
    4 x 2 x 1 schematic, the floor at y 0, the detector holding the empty
    block entity the game reads."""
    schematic = Schematic(4, 2, 1, VERSION)
    for x in range(4):
        schematic.set_block(x, 0, 0, BlockState(STONE))
    cells = {
        0: BlockState(DETECTOR, {"inverted": "true",
                                 "power": "11" if night else "0"}),
        1: BlockState("minecraft:repeater",
                      {"facing": "west", "delay": "1", "locked": "false",
                       "powered": "true" if night else "false"}),
        2: BlockState("minecraft:observer",
                      {"facing": watching, "powered": "false"}),
        3: BlockState("minecraft:redstone_lamp", {"lit": "false"}),
    }
    for x, state in cells.items():
        schematic.set_block(x, 1, 0, state.canonical())
    schematic.set_block_entity(0, 1, 0, Contents.empty(DETECTOR).nbt(VERSION))
    return schematic


def daylight_table(night: bool = False, watching: str = "west") -> dict:
    """``{cell: (name, props)}``: section 4.6's table, the floor
    included."""
    cells = {(x, -1, 0): (STONE, {}) for x in range(4)}
    cells.update({
        D_DETECTOR: (DETECTOR, {"inverted": "true",
                                "power": "11" if night else "0"}),
        D_REPEATER: ("minecraft:repeater",
                     {"facing": "west", "delay": "1", "locked": "false",
                      "powered": "true" if night else "false"}),
        D_OBSERVER: ("minecraft:observer",
                     {"facing": watching, "powered": "false"}),
        D_LAMP: ("minecraft:redstone_lamp", {"lit": "false"}),
    })
    return cells


def daylight(**kw) -> DaylightClock:
    kw.setdefault("casing", STONE)
    return DaylightClock(**kw)


def lays(test, circuit, table) -> None:
    """``circuit`` lays exactly ``table``'s cells, each with the block and
    every property the table names."""
    test.assertEqual(sorted(circuit.blocks), sorted(table))
    for cell, (name, props) in table.items():
        state = circuit.blocks[cell]
        test.assertEqual(state.name, name, cell)
        for key, value in props.items():
            test.assertEqual(state.properties[key], value, (cell, key))


class RepeaterRuleTests(unittest.TestCase):

    def test_its_layout_is_the_prototypes_built_from_the_design(self):
        for d1, d2 in PAIRS:
            rule = repeater(d1, d2)
            with self.subTest(delays=(d1, d2)):
                self.assertEqual(rule.circuit().layout_digest(),
                                 prototype(d1, d2).layout_digest())
                self.assertEqual(rule.twin().layout_digest(),
                                 prototype(d1, d2,
                                           toward="west").layout_digest())
                self.assertEqual(rule.circuit().class_digest(),
                                 prototype(d1, d2).class_digest())
        for pair, digest in PROTOTYPE.items():
            with self.subTest(ran=pair):
                self.assertTrue(repeater(*pair).circuit().layout_digest()
                                .startswith(digest))
                self.assertTrue(repeater(*pair).twin().layout_digest()
                                .startswith(PROTOTYPE_TWIN[pair]))

    def test_it_lays_the_cells_of_its_table(self):
        for d1, d2 in ((1, 1), (4, 4), (2, 3)):
            circuit = repeater(d1, d2).circuit()
            expected = repeater_table(d1, d2)
            expected.update({cell: (STONE, {}) for cell in repeater_floor()})
            with self.subTest(delays=(d1, d2)):
                self.assertEqual(len(repeater_floor()), 11)
                self.assertEqual(len(expected), 27)
                lays(self, circuit, expected)
                self.assertEqual(circuit.bounds(volume=False),
                                 ((0, -1, -4), (5, 0, 2)))
                self.assertEqual(circuit.block_entities, {})

    def test_its_dust_runs_round_the_ring_into_the_loop_block_and_lamp(self):
        blocks = repeater().circuit().blocks
        self.assertEqual(blocks[HOLD_DUST].properties["north"], "side")
        self.assertEqual(blocks[HOLD_DUST].properties["south"], "side")
        self.assertEqual(blocks[LAMP_DUST].properties["east"], "side")
        self.assertEqual(blocks[LAMP_DUST].properties["west"], "side")
        self.assertEqual(blocks[(0, 0, 2)].properties["north"], "side")
        for cell in RING + (LAMP_DUST,):
            self.assertEqual(blocks[cell].properties["power"], "0", cell)
        # the hold is lit at rest, and its dust carries its 15
        self.assertEqual(blocks[HOLD_DUST].properties["power"], "15")

    def test_its_ports_net_and_casing_marks(self):
        circuit = repeater().circuit()
        self.assertEqual(dict(circuit.ports), {
            "enable": Port("enable", LEVER, "north", "hand", (0, -1, -5)),
            "out": Port("out", LAMP, "east", "power_out")})
        self.assertEqual(circuit.nets, (Net("clock", (LEVER,), (LAMP,)),))
        self.assertEqual(dict(circuit.volume), {})
        self.assertEqual(sorted(circuit.casing), repeater_floor())
        self.assertEqual(circuit.roles, dict.fromkeys(repeater_floor(),
                                                      "line"))
        self.assertNotIn(LOOP, circuit.casing)
        self.assertNotIn(LEVER_BLOCK, circuit.casing)
        self.assertEqual(circuit.needs, ())

    def test_its_named_cells(self):
        c = RepeaterClock
        self.assertEqual((c.LOOP, c.TORCH, c.FIRST, c.SECOND),
                         (LOOP, TORCH, FIRST, SECOND))
        self.assertEqual(c.RING, RING)
        self.assertEqual((c.LAMP_DUST, c.LAMP, c.HOLD_DUST, c.HOLD,
                          c.LEVER_BLOCK, c.LEVER, c.STAND),
                         (LAMP_DUST, LAMP, HOLD_DUST, HOLD, LEVER_BLOCK,
                          LEVER, (0, -1, -5)))
        self.assertEqual((c.DELAYS, c.TORCH_LIT), ((1, 2, 3, 4), 4))
        self.assertEqual(repeater(2, 3).delays, (2, 3))

    def test_the_twin_is_one_cell_off_and_at_rest_as_written(self):
        for d1, d2 in ((1, 1), (4, 4), (3, 1)):
            rule = repeater(d1, d2)
            run, twin = rule.circuit().blocks, rule.twin().blocks
            with self.subTest(delays=(d1, d2)):
                self.assertEqual(sorted(run), sorted(twin))
                self.assertEqual([cell for cell in run
                                  if run[cell] != twin[cell]], [FIRST])
                self.assertEqual(twin[FIRST].properties["facing"], "east")
                self.assertEqual(twin[FIRST].properties["delay"], str(d1))
                self.assertEqual(rule.circuit().name, "repeater clock")
                self.assertEqual(rule.twin().name,
                                 "repeater clock, first repeater reversed")
                self.assertEqual(rule.circuit().ports, rule.twin().ports)
                self.assertEqual(rule.circuit().nets, rule.twin().nets)

    def test_delays_that_are_no_pair_of_repeater_delays_are_refused(self):
        for delays in ((0, 1), (1, 5), (5, 5), (-1, 2)):
            with self.subTest(delays=delays):
                with self.assertRaises(NBTError) as caught:
                    RepeaterClock(delays, casing=STONE)
                self.assertIn("take a delay of 1 to 4", str(caught.exception))
        for delays in ((1,), (1, 2, 3), (True, 1), (1, 2.0), "11", 11, None,
                       ("1", 1)):
            with self.subTest(delays=delays):
                with self.assertRaises(TypeError):
                    RepeaterClock(delays, casing=STONE)
        self.assertEqual(RepeaterClock([2, 3], casing=STONE).delays, (2, 3))

    def test_a_casing_that_carries_it_is_taken(self):
        for casing in (STONE, "minecraft:smooth_stone",
                       "minecraft:stone_bricks", "minecraft:oak_planks",
                       BlockState(STONE), (STONE, {})):
            with self.subTest(casing=casing):
                self.assertEqual(repeater(casing=casing).casing,
                                 BlockState(casing if isinstance(casing, str)
                                            else STONE).canonical())

    def test_a_casing_it_cannot_stand_on_is_refused_in_its_words(self):
        for casing, words in (
                ("minecraft:glass", "it carries no signal"),
                ("minecraft:sand", ""),
                ("minecraft:redstone_block", ""),
                ("minecraft:oak_slab", "dust does not stand on it")):
            with self.subTest(casing=casing):
                with self.assertRaises(NBTError) as caught:
                    repeater(casing=casing)
                self.assertIn("RepeaterClock refuses casing=minecraft:",
                              str(caught.exception))
                self.assertIn(words, str(caught.exception))

    def test_a_casing_no_torch_or_no_lever_hangs_on_is_refused_by_its_row(
            self):
        """No block the game has conducts, plays the role ``line`` and
        holds no torch or lever where these hang, so each row is reached
        with the facts made to say so."""
        sides = ("down", "up", "north", "south", "west", "east")
        for side, words in (
                ("east", "the loop's torch hangs on the east side"),
                ("south", "the hold's torch hangs on the south side"),
                ("north", "the lever hangs on the north side")):
            lame = CUBE._replace(sturdy=CUBE.sturdy
                                 & ~(1 << sides.index(side)))
            self.assertFalse(lame.holds(side))
            with self.subTest(side=side):
                with mock.patch.object(timing, "facts",
                                       lambda *a, **k: lame):
                    with self.assertRaises(NBTError) as caught:
                        repeater()
                self.assertIn(f"RepeaterClock refuses casing={STONE}: ",
                              str(caught.exception))
                self.assertIn(words, str(caught.exception))

    def test_a_palette_none_a_mix_a_material_or_no_block_is_refused(self):
        for casing in (FROM_PALETTE, None,
                       Mix([(STONE, 1), ("minecraft:andesite", 1)]),
                       Material(STONE), 5, (STONE,)):
            with self.subTest(casing=casing):
                with self.assertRaises(TypeError):
                    repeater(casing=casing)
        for casing in (5, [STONE, {}]):
            with self.subTest(casing=casing):
                # The rule's own words, which offer no Mix or Material:
                # casing.keep's begin alike and go on to offer both.
                with self.assertRaisesRegex(
                        TypeError,
                        r"^RepeaterClock's casing is a block -- an id, a "
                        r"BlockState or \(name, properties\) -- not "):
                    repeater(casing=casing)
        with self.assertRaises(IllegalBlock):
            repeater(casing="minecraft:no_such_block")
        with self.assertRaises(ValueError):
            repeater(casing="minecraft:stone[")

    def test_equal_by_delays_and_casing_however_spelled(self):
        self.assertEqual(repeater(1, 2),
                         RepeaterClock([1, 2], casing=BlockState(STONE)))
        self.assertEqual(hash(repeater(1, 2)),
                         hash(repeater(1, 2, casing=(STONE, {}))))
        self.assertNotEqual(repeater(1, 2), repeater(2, 1))
        self.assertNotEqual(repeater(),
                            repeater(casing="minecraft:smooth_stone"))
        self.assertEqual(repr(repeater(4, 4)),
                         "<RepeaterClock delays=(4, 4) "
                         "casing=minecraft:stone>")

    def test_immutable_copied_as_itself_and_pickled_through_its_constructor(
            self):
        rule = repeater(4, 4)
        with self.assertRaises(AttributeError):
            rule.delays = (1, 1)
        with self.assertRaises(AttributeError):
            del rule.casing
        self.assertIs(copy.copy(rule), rule)
        self.assertIs(copy.deepcopy(rule), rule)
        rule.circuit()
        back = pickle.loads(pickle.dumps(rule))
        self.assertEqual(back, rule)
        self.assertEqual(back.circuit().layout_digest(),
                         prototype(4, 4).layout_digest())
        self.assertIs(rule.circuit(), rule.circuit())
        self.assertIs(rule.twin(), rule.twin())

    def test_a_placement_is_the_circuits(self):
        rule = repeater(2, 3)
        self.assertEqual(rule.at(5, 64, -7).world_cells(),
                         rule.circuit().at(5, 64, -7).world_cells())
        frame = Frame((5, 64, -7), facing="west", mirrored=True)
        self.assertEqual(rule.turned(frame).world_cells(),
                         rule.circuit().turned(frame).world_cells())
        self.assertEqual(rule.at(0, 0, 0).world_cell(LOOP), (0, 1, 0))


class RepeaterArithmeticTests(unittest.TestCase):
    """The clock's timing worked out from each part's delay by
    :func:`simulate`, never from the rule, for every pair of delays."""

    def test_period_first_rise_lit_and_dark_for_every_pair(self):
        for d1, d2 in PAIRS:
            rule = repeater(d1, d2)
            h = 2 * (d1 + d2) + 2
            signals = simulate(d1, d2, 5 * rule.period() + 40)
            up, down = rises(signals["lamp"]), falls(signals["lamp"])
            with self.subTest(delays=(d1, d2)):
                self.assertEqual(rule.period(), 4 * (1 + d1 + d2))
                self.assertEqual(rule.period(), 2 * h)
                self.assertEqual(rule.first_lit(), 4 + 2 * d1)
                self.assertEqual(rule.lit(), h + 4)
                self.assertEqual(rule.dark(), h - 4)
                self.assertEqual(rule.settle(), rule.period() + 12)
                self.assertEqual(up[0], rule.first_lit())
                self.assertEqual({b - a for a, b in zip(up, up[1:])},
                                 {rule.period()})
                self.assertEqual({off - on for on, off in zip(up, down)},
                                 {rule.lit()})
                self.assertEqual({on - off for off, on in zip(down, up[1:])},
                                 {rule.dark()})
                self.assertEqual(rises(signals["torch"])[0],
                                 RepeaterClock.TORCH_LIT)

    def test_the_edges_are_the_models_read_on_both_sides(self):
        for d1, d2 in PAIRS:
            rule = repeater(d1, d2)
            signals = simulate(d1, d2, 3 * rule.period())
            up, down = rises(signals["lamp"]), falls(signals["lamp"])
            expected = []
            for k in range(2):
                expected += [(up[k] - 1, False), (up[k], True),
                             (down[k] - 1, True), (down[k], False)]
            expected += [(up[2] - 1, False), (up[2], True)]
            with self.subTest(delays=(d1, d2)):
                self.assertEqual(rule.edges(), tuple(expected))
                for tick, lit in rule.edges():
                    self.assertEqual(signals["lamp"][tick], lit, tick)

    def test_stopped_in_any_phase_it_comes_to_rest_within_its_settle(self):
        for d1, d2 in PAIRS:
            rule = repeater(d1, d2)
            period = rule.period()
            for stop in range(1, rule.first_lit() + 2 * period):
                signals = simulate(d1, d2, stop + rule.settle() + 20,
                                   stop=stop)
                with self.subTest(delays=(d1, d2), stop=stop):
                    self.assertTrue(at_rest(signals, stop + rule.settle()))

    def test_the_loop_torch_stays_under_its_burnout(self):
        """A redstone torch burns out at its eighth going-out within the
        game's window, which counts ages 0 to 60 both (javap 26.3:
        ``tick`` drops a toggle only past 60, ``isToggledTooFrequently``
        counts the new one and trips at 8). The loop torch goes out once
        a period, 6 times in that window at the fastest."""
        most = {}
        for d1, d2 in PAIRS:
            signals = simulate(d1, d2, 400)
            out = falls(signals["torch"])
            most[(d1, d2)] = max(sum(1 for t in out if s <= t <= s + 60)
                                 for s in range(0, 340))
        self.assertEqual(most[(1, 1)], 6)
        self.assertLess(max(most.values()), 8)

    def test_the_model_is_at_rest_before_the_pull(self):
        signals = simulate(1, 1, 1)
        self.assertTrue(signals["hold"][0] and signals["block"][0])
        self.assertFalse(signals["torch"][0] or signals["first"][0]
                         or signals["lamp"][0])


class RepeaterScenarioTests(unittest.TestCase):

    @staticmethod
    def readings(scenario) -> tuple:
        """``(lamp readings, stop tick, steps after the stop)``: the
        lamp's ``Expect`` steps between the two ``Use`` steps as
        ``(tick, lit)``, ticks counted from the first ``Use`` by the
        ``Wait`` steps between, the tick of the second ``Use``, and the
        steps that follow it."""
        steps = scenario.steps
        uses = [i for i, step in enumerate(steps) if isinstance(step, Use)]
        assert len(uses) == 2, uses
        now, found = 0, []
        for step in steps[uses[0] + 1:uses[1]]:
            if isinstance(step, Wait):
                now += step.ticks
            elif isinstance(step, Expect):
                assert step.at == LAMP and step.within == 0, step
                found.append((now, step.props["lit"] == "true"))
        return tuple(found), now, steps[uses[1] + 1:]

    def test_its_readings_are_its_edges_and_its_stop_falls_inside_the_lit_span(
            self):
        for d1, d2 in PAIRS:
            rule = repeater(d1, d2)
            found, stop, after = self.readings(rule.scenarios()[0])
            third = rule.first_lit() + 2 * rule.period()
            signals = simulate(d1, d2, stop + 1)
            with self.subTest(delays=(d1, d2)):
                self.assertEqual(found, rule.edges())
                self.assertEqual(rule.stop_after(), d1 + d2 + 3)
                self.assertEqual(stop, third + rule.stop_after())
                self.assertLess(third, stop)
                self.assertLess(stop, third + rule.lit())
                self.assertTrue(signals["lamp"][stop])
                self.assertEqual(after, (Wait(rule.period() + 12),
                                         Expect(LAMP, {"lit": "false"}),
                                         Unchanged("rest"), Wait(20),
                                         Unchanged("rest")))

    def test_its_head_and_its_wave(self):
        for d1, d2 in ((1, 1), (4, 4), (1, 4)):
            period = 4 * (1 + d1 + d2)
            steps = repeater(d1, d2).scenarios()[0].steps
            with self.subTest(delays=(d1, d2)):
                self.assertEqual(steps[:5], (
                    Snapshot("rest"), Wake(), Expect(LAMP, {"lit": "false"}),
                    Use(LEVER),
                    Sample([LAMP, TORCH, FIRST, SECOND], every=1,
                           ticks=3 * period + 30, name="wave")))

    def test_its_run_at_one_one_step_for_step(self):
        """At (1, 1): period 12, first rise 6, lit 10, dark 2, stopped 5
        ticks after the third rise, at 35."""
        lit, dark = {"lit": "true"}, {"lit": "false"}
        self.assertEqual(repeater(1, 1).scenarios()[0].steps, (
            Snapshot("rest"), Wake(), Expect(LAMP, dark), Use(LEVER),
            Sample([LAMP, TORCH, FIRST, SECOND], every=1, ticks=66,
                   name="wave"),
            Wait(5), Expect(LAMP, dark), Wait(1), Expect(LAMP, lit),
            Wait(9), Expect(LAMP, lit), Wait(1), Expect(LAMP, dark),
            Wait(1), Expect(LAMP, dark), Wait(1), Expect(LAMP, lit),
            Wait(9), Expect(LAMP, lit), Wait(1), Expect(LAMP, dark),
            Wait(1), Expect(LAMP, dark), Wait(1), Expect(LAMP, lit),
            Wait(5), Use(LEVER), Wait(24), Expect(LAMP, dark),
            Unchanged("rest"), Wait(20), Unchanged("rest")))
        self.assertEqual(repeater(4, 4).edges(), (
            (11, False), (12, True), (33, True), (34, False),
            (47, False), (48, True), (69, True), (70, False),
            (83, False), (84, True)))
        self.assertEqual(repeater(4, 4).stop_after(), 11)

    def test_its_scenario_is_built_once_a_pair(self):
        self.assertIs(repeater(2, 3).scenarios()[0],
                      repeater(2, 3).scenarios()[0])
        self.assertEqual(repeater(2, 3).scenarios()[0].name, "run")
        self.assertNotEqual(repeater(2, 3).scenarios(),
                            repeater(3, 2).scenarios())

    def test_its_cases_are_the_clock_to_pass_and_its_twin_to_fail(self):
        for d1, d2 in ((1, 1), (4, 4)):
            rule = repeater(d1, d2)
            found = rule.cases()
            with self.subTest(delays=(d1, d2)):
                self.assertEqual([(case, expect) for case, _, _, expect
                                  in found],
                                 [(f"repeater_clock_{d1}{d2}", "pass"),
                                  (f"repeater_clock_{d1}{d2}_twin", "fail")])
                self.assertIs(found[0][1], rule.circuit())
                self.assertIs(found[1][1], rule.twin())
                self.assertEqual(found[0][2], rule.scenarios())
                self.assertEqual(found[1][2], rule.scenarios())


class DaylightRuleTests(unittest.TestCase):

    def test_it_lays_the_cells_of_its_table(self):
        rule = daylight()
        lays(self, rule.circuit(), daylight_table())
        lays(self, rule.night(), daylight_table(night=True))
        lays(self, rule.twin(), daylight_table(watching="north"))
        self.assertEqual(rule.circuit().bounds(volume=False),
                         ((0, -1, 0), (3, 0, 0)))

    def test_its_layouts_are_the_prototypes(self):
        rule = daylight()
        for key, circuit, built in (
                ("day", rule.circuit(), daylight_prototype()),
                ("night", rule.night(), daylight_prototype(night=True)),
                ("twin", rule.twin(), daylight_prototype(watching="north"))):
            mine = circuit.at(0, 0, 0).to_schematic(VERSION)
            with self.subTest(layout=key):
                self.assertEqual(layout_cells(mine), layout_cells(built))
                self.assertEqual(sorted(layout_block_entities(mine)),
                                 [(0, 1, 0)])
                self.assertEqual(schematic_digest(mine),
                                 schematic_digest(built))
                self.assertTrue(schematic_digest(mine).startswith(
                    PROTOTYPE_DAYLIGHT[key]))

    def test_it_needs_the_sky_over_its_detector(self):
        rule = daylight()
        for circuit in (rule.circuit(), rule.night(), rule.twin()):
            with self.subTest(name=circuit.name):
                self.assertEqual(circuit.needs, (("sky", D_DETECTOR),))
        placed = rule.turned(Frame((10, 64, -3), facing="west"))
        self.assertEqual(placed.world_needs(),
                         (("sky", placed.world_cell(D_DETECTOR)),))

    def test_its_port_net_block_entity_and_casing_marks(self):
        circuit = daylight().circuit()
        self.assertEqual(dict(circuit.ports), {
            "pulse": Port("pulse", D_LAMP, "east", "power_out")})
        self.assertFalse(any(port.kind == HAND
                             for port in circuit.ports.values()))
        self.assertEqual(circuit.nets,
                         (Net("night", (D_DETECTOR,), (D_REPEATER,)),))
        self.assertEqual(sorted(circuit.block_entities), [D_DETECTOR])
        self.assertEqual(circuit.block_entities[D_DETECTOR],
                         Contents.empty(DETECTOR))
        floor = [(x, -1, 0) for x in range(4)]
        self.assertEqual(sorted(circuit.casing), floor)
        self.assertEqual(circuit.roles, dict.fromkeys(floor, "line"))
        self.assertEqual(circuit.wire_cells, ())

    def test_its_named_cells_and_figures(self):
        c = DaylightClock
        self.assertEqual((c.DETECTOR, c.REPEATER, c.OBSERVER, c.LAMP),
                         (D_DETECTOR, D_REPEATER, D_OBSERVER, D_LAMP))
        self.assertEqual((c.NIGHT_POWER, c.NIGHT_TIME, c.BEAT),
                         (11, 18000, 20))

    def test_night_differs_from_the_day_in_play_properties_alone(self):
        rule = daylight()
        day, night = rule.circuit(), rule.night()
        self.assertEqual(sorted(day.blocks), sorted(night.blocks))
        moved = {}
        for cell in day.blocks:
            a, b = day.blocks[cell], night.blocks[cell]
            self.assertEqual(a.name, b.name, cell)
            keys = {key for key in a.properties
                    if a.properties[key] != b.properties[key]}
            if keys:
                moved[cell] = keys
                self.assertLessEqual(keys, played(a.name), cell)
        self.assertEqual(moved, {D_DETECTOR: {"power"},
                                 D_REPEATER: {"powered"}})
        self.assertEqual(night.blocks[D_DETECTOR].properties["power"], "11")
        self.assertEqual(night.blocks[D_REPEATER].properties["powered"],
                         "true")
        self.assertEqual(day.block_entities, night.block_entities)
        self.assertEqual((day.ports, day.nets, day.casing, day.needs),
                         (night.ports, night.nets, night.casing, night.needs))
        self.assertEqual(night.name, "daylight clock, as it stands at night")

    def test_the_twin_is_one_cell_off(self):
        rule = daylight()
        run, twin = rule.circuit().blocks, rule.twin().blocks
        self.assertEqual([cell for cell in run if run[cell] != twin[cell]],
                         [D_OBSERVER])
        self.assertEqual(twin[D_OBSERVER].properties["facing"], "north")
        self.assertEqual(run[D_OBSERVER].properties["facing"], "west")
        self.assertEqual(rule.circuit().name, "daylight clock")
        self.assertEqual(rule.twin().name, "daylight clock, observer turned")

    def test_a_casing_it_cannot_stand_on_or_no_block_is_refused(self):
        for casing in ("minecraft:sand", "minecraft:oak_slab"):
            with self.subTest(casing=casing):
                with self.assertRaises(NBTError) as caught:
                    daylight(casing=casing)
                self.assertIn("DaylightClock refuses casing=minecraft:",
                              str(caught.exception))
        for casing in (FROM_PALETTE, None,
                       Mix([(STONE, 1), ("minecraft:andesite", 1)]),
                       Material(STONE), 5, (STONE,)):
            with self.subTest(casing=casing):
                with self.assertRaises(TypeError):
                    daylight(casing=casing)
        with self.assertRaises(IllegalBlock):
            daylight(casing="minecraft:no_such_block")
        with self.assertRaises(TypeError):
            DaylightClock(STONE)

    def test_a_value(self):
        rule = daylight()
        self.assertEqual(rule, DaylightClock(casing=(STONE, {})))
        self.assertEqual(hash(rule),
                         hash(DaylightClock(casing=BlockState(STONE))))
        self.assertNotEqual(rule, daylight(casing="minecraft:smooth_stone"))
        self.assertEqual(repr(rule), "<DaylightClock casing=minecraft:stone>")
        with self.assertRaises(AttributeError):
            rule.casing = STONE
        self.assertIs(copy.copy(rule), rule)
        self.assertIs(copy.deepcopy(rule), rule)
        self.assertEqual(pickle.loads(pickle.dumps(rule)), rule)
        self.assertIs(rule.night(), rule.night())
        self.assertEqual(rule.at(1, 2, 3).world_cells(),
                         rule.circuit().at(1, 2, 3).world_cells())
        frame = Frame((1, 2, 3), facing="north", mirrored=True)
        self.assertEqual(rule.turned(frame).world_cells(),
                         rule.circuit().turned(frame).world_cells())


class DaylightScenarioTests(unittest.TestCase):

    def test_its_figures_are_its_parts_delays(self):
        """From the detector's change: the repeater, delay 1, turns 2
        ticks on; the observer's tick comes 2 after the shape update; its
        pulse is 2 and the lamp holds 4 past it."""
        delay = int(daylight().circuit().blocks[D_REPEATER]
                    .properties["delay"])
        c = DaylightClock
        self.assertEqual(c.REPEATER_AFTER_BEAT, 2 * delay)
        self.assertEqual(c.LIT_AFTER_BEAT, c.REPEATER_AFTER_BEAT + 2)
        self.assertEqual(c.DARK_AFTER_BEAT, c.LIT_AFTER_BEAT + 2 + 4)
        self.assertEqual((c.REPEATER_AFTER_BEAT, c.LIT_AFTER_BEAT,
                          c.DARK_AFTER_BEAT), (2, 4, 10))

    def test_noon_and_midnight(self):
        noon, _ = daylight().scenarios()
        midnight, _ = daylight().night_scenarios()
        dark = Expect(D_LAMP, {"lit": "false"})
        self.assertEqual(noon.name, "noon")
        self.assertEqual(noon.steps, (Snapshot("rest"), Wake(), Wait(25),
                                      dark, Unchanged("rest")))
        self.assertEqual(midnight.name, "midnight")
        self.assertEqual(midnight.steps, (SetTime(18000), Snapshot("rest"),
                                          Wake(), Wait(25), dark,
                                          Unchanged("rest")))

    def test_dusk_carries_its_delay_before_its_pulse_and_over_bounds(self):
        _, dusk = daylight().scenarios()
        self.assertEqual(dusk.name, "dusk")
        self.assertEqual(dusk.steps, (
            SetTime(18000),
            Delay((D_DETECTOR, {"power": "11"}),
                  (D_REPEATER, {"powered": "true"}), 2, timeout=30,
                  name="repeater_after_beat"),
            Expect(D_LAMP, {"lit": "true"}, within=24, name="pulse"),
            Expect(D_LAMP, {"lit": "false"}, within=34, name="over"),
            Wait(12),
            Expect(D_REPEATER, {"powered": "true"}),
            Expect(D_DETECTOR, {"power": "11"}),
            Expect(D_LAMP, {"lit": "false"}),
            Snapshot("night"), Wake(), Unchanged("night")))

    def test_dawn_carries_its_delay_then_twenty_ticks(self):
        _, dawn = daylight().night_scenarios()
        self.assertEqual(dawn.name, "dawn")
        self.assertEqual(dawn.steps, (
            Delay((D_DETECTOR, {"power": "0"}), (D_LAMP, {"lit": "true"}), 4,
                  timeout=30, name="lit_after_beat"),
            Wait(20),
            Expect(D_REPEATER, {"powered": "false"}),
            Expect(D_DETECTOR, {"power": "0"}),
            Expect(D_LAMP, {"lit": "false"}),
            Snapshot("day"), Wake(), Unchanged("day")))
        self.assertFalse(any(step.stimulus for step in dawn.steps))

    def test_one_delay_a_scenario_and_the_clock_set_once_and_first(self):
        rule = daylight()
        for scenario in rule.scenarios() + rule.night_scenarios():
            steps = scenario.steps
            delays = [step for step in steps if isinstance(step, Delay)]
            times = [i for i, step in enumerate(steps)
                     if isinstance(step, SetTime)]
            with self.subTest(scenario=scenario.name):
                self.assertLessEqual(len(delays), 1)
                self.assertIn(times, ([], [0]))
        self.assertEqual([step.name for scenario in
                          rule.scenarios() + rule.night_scenarios()
                          for step in scenario.steps
                          if isinstance(step, Delay)],
                         ["repeater_after_beat", "lit_after_beat"])

    def test_its_cases_under_the_ids_of_the_design(self):
        rule = daylight()
        noon, dusk = rule.scenarios()
        found = rule.cases()
        self.assertEqual([(case, expect, tuple(s.name for s in scenarios))
                          for case, _, scenarios, expect in found],
                         [("daylight_clock", "pass", ("noon", "dusk")),
                          ("daylight_clock_night", "pass",
                           ("midnight", "dawn")),
                          ("daylight_clock_twin", "fail", ("dusk",))])
        self.assertIs(found[0][1], rule.circuit())
        self.assertIs(found[1][1], rule.night())
        self.assertIs(found[2][1], rule.twin())
        self.assertIs(found[2][2][0], dusk)
        self.assertIs(rule.scenarios()[1], dusk)


class StandingTests(unittest.TestCase):

    @staticmethod
    def findings(circuit) -> tuple:
        placed = circuit.at(0, 63, 0)
        tiles = {cell: held.tag()
                 for cell, held in placed.world_block_entities().items()}
        view = PlanView.of(placed.world_cells(), block_entities=tiles)
        nets = [(net.name, net.sources, net.sinks)
                for net in placed.world_nets()]
        return (redstone.rest_state(view),
                redstone.unreached(view, nets,
                                   cells=list(placed.world_cells())))

    def test_the_repeater_clock_and_its_twin_stand_at_rest(self):
        for d1, d2 in ((1, 1), (4, 4), (2, 3)):
            rule = repeater(d1, d2)
            for circuit in (rule.circuit(), rule.twin()):
                rest, _ = self.findings(circuit)
                with self.subTest(delays=(d1, d2), name=circuit.name):
                    self.assertEqual(rest.faults, ())
                    self.assertEqual(rest.jammed, ())
                    self.assertEqual(rest.unjudged, ())

    def test_the_repeater_clocks_net_is_unjudged_a_loop(self):
        for d1, d2 in ((1, 1), (4, 4)):
            _, found = self.findings(repeater(d1, d2).circuit())
            with self.subTest(delays=(d1, d2)):
                self.assertEqual([(f.kind, f.net, f.cell) for f in found],
                                 [("unjudged", "clock", (5, 64, 0))])
                self.assertIn("a loop through", found[0].reason)
                self.assertIn("a clock or a latch", found[0].reason)

    def test_the_repeater_twins_net_is_unreached(self):
        for d1, d2 in ((1, 1), (4, 4)):
            _, found = self.findings(repeater(d1, d2).twin())
            with self.subTest(delays=(d1, d2)):
                self.assertEqual([(f.kind, f.net, f.cell) for f in found],
                                 [("unreached", "clock", (5, 64, 0))])

    def test_the_daylight_clock_leaves_only_its_detector_unjudged(self):
        rule = daylight()
        for circuit in (rule.circuit(), rule.night(), rule.twin()):
            rest, found = self.findings(circuit)
            with self.subTest(name=circuit.name):
                self.assertEqual(rest.faults, ())
                self.assertEqual(rest.jammed, ())
                self.assertEqual([u.cell for u in rest.unjudged],
                                 [(0, 64, 0)])
                self.assertEqual(found, [])


class CaseTests(unittest.TestCase):
    """Every case compiles through the probe's own planner, in all eight
    frames and in the family ``clocks``: so the at-rest rule takes each
    scenario, ``dawn`` among them."""

    def compiled(self, rule) -> dict:
        found = {}
        for case_id, circuit, scenarios, expect in rule.cases():
            found[case_id] = pm.compile_circuit_cases(
                case_id, "clocks", circuit, scenarios, expect=expect,
                data_version=VERSION)
        return found

    def test_the_repeater_clocks_compile_positional_and_held_to_one_trace(
            self):
        for d1, d2 in ((1, 1), (4, 4)):
            found = self.compiled(repeater(d1, d2))
            with self.subTest(delays=(d1, d2)):
                self.assertEqual(sorted(found),
                                 [f"repeater_clock_{d1}{d2}",
                                  f"repeater_clock_{d1}{d2}_twin"])
                for case_id, cases in found.items():
                    self.assertEqual(sorted((c.facing, c.mirrored)
                                            for c in cases), sorted(FRAMES))
                    for case in cases:
                        self.assertEqual(case.rule, case_id)
                        self.assertEqual(case.family, "clocks")
                        self.assertEqual(case.scenario.name, "run")
                        self.assertTrue(case.positional)
                        self.assertTrue(pm.deterministic_required(case))

    def test_the_daylight_clock_compiles_judged_on_its_assertions(self):
        found = self.compiled(daylight())
        self.assertEqual({case_id: sorted({c.scenario.name for c in cases})
                          for case_id, cases in found.items()},
                         {"daylight_clock": ["dusk", "noon"],
                          "daylight_clock_night": ["dawn", "midnight"],
                          "daylight_clock_twin": ["dusk"]})
        self.assertEqual([len(found[k]) for k in sorted(found)], [16, 16, 8])
        for cases in found.values():
            for case in cases:
                self.assertFalse(case.positional)
                self.assertFalse(pm.deterministic_required(case))
        self.assertEqual({c.expect for c in found["daylight_clock_twin"]},
                         {"fail"})


if __name__ == "__main__":
    unittest.main()
