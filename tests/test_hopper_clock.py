"""Tests for craft.build.machines.itemways' ``HopperClock``: two hoppers
passing their items back and forth, one locked at a time, a lamp lit while
they cross one way -- and its twin.

None of these reads a verdict: what the game answered for the clock is its
family's fixture's. What it lays is written out here literally -- its cells
by the design's table, built as the prototype the development runs ran was
built, what its block entities hold, its ports and net, and its scenario
for one and five items -- never read back from the code under test, so a
change to any of them, which reruns its family in the game, fails here by
name.

* ``RuleTests`` hold the rule: its 53 cells, the layout digest of the
  prototype built from the design's table, what its block entities hold,
  its ports and net, the twin one cell off, its refusals, its value
  semantics and its placement.
* ``ArithmeticTests`` hold its period, lit and dark spans, settling wait
  and stop to the bytecode's timing, worked out here from each part's
  delay, for every count from 1 to 64.
* ``ScenarioTests`` hold the ``run`` scenario step for step for one and
  five items, and its cases.
* ``StandingTests`` hold what the static model says of it: at rest with no
  fault, the rule's net unjudged (a loop) and the twin's unreached; and
  ``scenario.ticker_ordered`` None for its schematic in all eight frames.
"""

from __future__ import annotations

import copy
import pickle
import unittest
from unittest import mock

from heaton_voxel.blocks import BlockState
from heaton_voxel.craft import redstone
from heaton_voxel.craft._plan import PlanView
from heaton_voxel.craft.block_facts import CUBE
from heaton_voxel.craft.build.machines import itemways, scenario, stock
from heaton_voxel.craft.build.machines.circuit import Circuit, HAND, Net, Port
from heaton_voxel.craft.build.machines.itemways import HopperClock
from heaton_voxel.craft.build.machines.parts import Part
from heaton_voxel.craft.build.machines.scenario import (
    Expect,
    Holds,
    Sample,
    Snapshot,
    Unchanged,
    Use,
    Wait,
    Wake,
)
from heaton_voxel.craft.contents import Stack
from heaton_voxel.craft.errors import IllegalBlock, IllegalItem
from heaton_voxel.craft.geometry import Frame
from heaton_voxel.craft.style import FROM_PALETTE, Material, Mix
from heaton_voxel.nbt import NBTError

STONE = "minecraft:stone"
NUGGET = "minecraft:iron_nugget"
VERSION = 5023
FRAMES = tuple((facing, mirrored) for facing in ("south", "west", "north",
                                                 "east")
               for mirrored in (False, True))

A, B = (0, 0, 0), (1, 0, 0)
CA, CB = (-1, 0, 0), (2, 0, 0)
LAMP = (-4, 0, -2)
LEVER = (1, 0, 5)
LEVER_BLOCK = (1, 0, 4)
TORCH = (1, 0, 3)
LA, LB = (0, 0, 1), (1, 0, -1)
RN, RS = (-2, 0, -1), (3, 0, 1)

#: The prototype's layout digest at five items (``proto/hopper_clock.py``,
#: printed by its ``describe``): the 12 hex digits the design read off it.
PROTOTYPE_5 = "62261b0ff138"


def prototype(n: int, *, reverse: bool = False) -> Circuit:
    """The design's table, built part for part as the prototype the
    development runs ran (``proto/hopper_clock.py``'s ``made``)."""
    dust = [(-2, 0, 0), (3, 0, 0)]
    dust += [(x, 0, -2) for x in range(-3, 3)] + [(2, 0, -1)]
    dust += [(x, 0, 2) for x in range(-1, 4)] + [(-1, 0, 1)]
    functional = [A, B, CA, CB, LA, LB, RN, RS, TORCH, LAMP] + dust
    floor = sorted({(x, -1, z) for (x, _, z) in functional} | {(1, -1, 4)})
    parts = [Part.block(cell, STONE, casing="line") for cell in floor]
    parts.append(Part.hopper(A, into="east", items=[Stack(NUGGET, n)],
                             enabled=False))
    parts.append(Part.hopper(B, into="west"))
    parts.append(Part.comparator(CA, toward="west", mode="subtract"))
    parts.append(Part.comparator(CB, toward="east", mode="subtract"))
    parts += [Part.dust(cell) for cell in dust]
    parts.append(Part.repeater(RN, toward="south" if reverse else "north"))
    parts.append(Part.repeater(RS, toward="south"))
    parts.append(Part.repeater(LB, toward="south", delay=3))
    parts.append(Part.repeater(LA, toward="north", delay=3, powered=True))
    parts.append(Part.block(LEVER_BLOCK, STONE))
    parts.append(Part.torch(TORCH, on="south", lit=True))
    parts.append(Part.lever(LEVER, on="north"))
    parts.append(Part.lamp(LAMP))
    return Circuit(parts, name="prototype",
                   ports=[Port("enable", LEVER, "south", HAND,
                               stand=(1, -1, 6))])


def clock(n: int, **kw) -> HopperClock:
    kw.setdefault("casing", STONE)
    return HopperClock(n, **kw)


def table() -> dict:
    """The design's table, ``{cell: (block id, properties it names)}``,
    the floor course aside."""
    wire = ("minecraft:redstone_wire", {})
    cells = {
        A: ("minecraft:hopper", {"facing": "east", "enabled": "false"}),
        B: ("minecraft:hopper", {"facing": "west", "enabled": "true"}),
        CA: ("minecraft:comparator", {"facing": "east", "mode": "subtract",
                                      "powered": "false"}),
        CB: ("minecraft:comparator", {"facing": "west", "mode": "subtract",
                                      "powered": "false"}),
        RN: ("minecraft:repeater", {"facing": "south", "delay": "1"}),
        RS: ("minecraft:repeater", {"facing": "north", "delay": "1"}),
        LB: ("minecraft:repeater", {"facing": "north", "delay": "3",
                                    "powered": "false"}),
        LA: ("minecraft:repeater", {"facing": "south", "delay": "3",
                                    "powered": "true"}),
        LAMP: ("minecraft:redstone_lamp", {"lit": "false"}),
        TORCH: ("minecraft:redstone_wall_torch", {"facing": "north",
                                                  "lit": "true"}),
        LEVER_BLOCK: (STONE, {}),
        LEVER: ("minecraft:lever", {"face": "wall", "facing": "south",
                                    "powered": "false"}),
    }
    for cell in ([(-2, 0, 0), (3, 0, 0), (2, 0, -1), (-1, 0, 1)]
                 + [(x, 0, -2) for x in range(-3, 3)]
                 + [(x, 0, 2) for x in range(-1, 4)]):
        cells[cell] = wire
    return cells


def floor() -> list:
    """The 26 cells of the floor course: under every part but the
    lever."""
    return sorted((x, -1, z) for (x, _, z) in table() if (x, z) != (1, 5))


class RuleTests(unittest.TestCase):

    def test_its_layout_is_the_prototypes_built_from_the_design(self):
        for n in (1, 2, 5, 64):
            with self.subTest(n=n):
                self.assertEqual(clock(n).circuit().layout_digest(),
                                 prototype(n).layout_digest())
                self.assertEqual(clock(n).twin().layout_digest(),
                                 prototype(n, reverse=True).layout_digest())
                self.assertEqual(clock(n).circuit().class_digest(),
                                 prototype(n).class_digest())
        self.assertTrue(clock(5).circuit().layout_digest().startswith(
            PROTOTYPE_5))

    def test_it_lays_the_cells_of_its_table(self):
        circuit = clock(5).circuit()
        expected = table()
        expected.update({cell: (STONE, {}) for cell in floor()})
        self.assertEqual(len(floor()), 26)
        self.assertEqual(len(expected), 53)
        self.assertEqual(sorted(circuit.blocks), sorted(expected))
        for cell, (name, props) in expected.items():
            state = circuit.blocks[cell]
            self.assertEqual(state.name, name, cell)
            for key, value in props.items():
                self.assertEqual(state.properties[key], value, (cell, key))
        self.assertEqual(circuit.bounds(volume=False),
                         ((-4, -1, -2), (3, 0, 5)))

    def test_what_its_block_entities_hold(self):
        for n in (1, 5, 64):
            held = clock(n).circuit().block_entities
            with self.subTest(n=n):
                self.assertEqual(sorted(held), sorted([A, B, CA, CB]))
                self.assertEqual(held[A].items, ((0, Stack(NUGGET, n)),))
                self.assertEqual(held[B].items, ())
                self.assertEqual(held[A].cooldown, 0)
                self.assertEqual(held[B].cooldown, 0)
                for cell in (CA, CB):
                    self.assertEqual(held[cell].kind, "minecraft:comparator")
                    self.assertEqual(held[cell].output, 0)

    def test_its_ports_net_and_casing_marks(self):
        circuit = clock(5).circuit()
        self.assertEqual(dict(circuit.ports), {
            "enable": Port("enable", LEVER, "south", "hand", (1, -1, 6)),
            "out": Port("out", LAMP, "west", "power_out")})
        self.assertEqual(circuit.nets, (Net("clock", (LEVER,), (LAMP,)),))
        self.assertEqual(dict(circuit.volume), {})
        self.assertEqual(sorted(circuit.casing), floor())
        self.assertEqual(circuit.roles, dict.fromkeys(floor(), "line"))
        self.assertNotIn(LEVER_BLOCK, circuit.casing)

    def test_its_named_cells(self):
        self.assertEqual((HopperClock.A, HopperClock.B), (A, B))
        self.assertEqual((HopperClock.COMPARATOR_A, HopperClock.COMPARATOR_B),
                         (CA, CB))
        self.assertEqual((HopperClock.LOCK_A, HopperClock.LOCK_B), (LA, LB))
        self.assertEqual((HopperClock.LAMP, HopperClock.TORCH,
                          HopperClock.LEVER_BLOCK, HopperClock.LEVER,
                          HopperClock.TURNED),
                         (LAMP, TORCH, LEVER_BLOCK, LEVER, RN))
        self.assertEqual((HopperClock.LOCK_DELAY, HopperClock.FIRST_LIT,
                          HopperClock.MOST), (3, 6, 64))
        self.assertEqual(stock.COUNTER, NUGGET)
        self.assertEqual(clock(5).item, NUGGET)

    def test_the_twin_is_one_cell_off(self):
        for n in (1, 5):
            rule = clock(n)
            run, twin = rule.circuit().blocks, rule.twin().blocks
            with self.subTest(n=n):
                self.assertEqual(sorted(run), sorted(twin))
                self.assertEqual([cell for cell in run
                                  if run[cell] != twin[cell]], [RN])
                self.assertEqual(twin[RN].properties["facing"], "north")
                self.assertEqual(rule.circuit().block_entities,
                                 rule.twin().block_entities)
                self.assertEqual(rule.circuit().name, "hopper clock")
                self.assertEqual(rule.twin().name,
                                 "hopper clock, repeater reversed")

    def test_a_count_out_of_range_is_refused(self):
        for items in (0, -1, 65, 1000):
            with self.subTest(items=items):
                with self.assertRaises(NBTError) as caught:
                    clock(items)
                self.assertIn("passes 1 to 64 items", str(caught.exception))
        for items in (True, 5.0, "5", None):
            with self.subTest(items=items):
                with self.assertRaises(TypeError):
                    clock(items)
        self.assertEqual(clock(1).items, 1)
        self.assertEqual(clock(64).items, 64)

    def test_an_item_that_does_not_stack_to_64_is_refused(self):
        refused = (("minecraft:ender_pearl", NBTError, "stacks to 16"),
                   ("minecraft:diamond_sword", NBTError, "stacks to 1"),
                   ("minecraft:no_such_thing", IllegalItem, ""),
                   (5, TypeError, "an item id"))
        for item, error, words in refused:
            with self.subTest(item=item):
                with self.assertRaises(error) as caught:
                    clock(5, item=item)
                self.assertIn(words, str(caught.exception))
        taken = clock(5, item="gold_nugget")
        self.assertEqual(taken.item, "minecraft:gold_nugget")
        self.assertEqual(taken.circuit().block_entities[A].items,
                         ((0, Stack("minecraft:gold_nugget", 5)),))

    def test_a_casing_that_carries_it_is_taken(self):
        for casing in (STONE, "minecraft:smooth_stone",
                       "minecraft:stone_bricks", "minecraft:oak_planks",
                       BlockState(STONE), (STONE, {})):
            with self.subTest(casing=casing):
                self.assertEqual(clock(1, casing=casing).casing,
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
                    clock(1, casing=casing)
                self.assertIn("HopperClock refuses casing=minecraft:",
                              str(caught.exception))
                self.assertIn(words, str(caught.exception))

    def test_a_casing_no_torch_or_no_lever_hangs_on_is_refused_by_its_row(
            self):
        """No block the game has conducts, plays the role ``line`` and
        holds no torch or lever where these hang, so each row is reached
        with the facts made to say so."""
        for side, words in (("north", "a wall torch does not hang on it"),
                            ("south", "a lever does not hang on it")):
            lame = CUBE._replace(sturdy=CUBE.sturdy
                                 & ~(1 << ("down", "up", "north", "south",
                                           "west", "east").index(side)))
            self.assertFalse(lame.holds(side))
            with self.subTest(side=side):
                with mock.patch.object(itemways, "facts",
                                       lambda *a, **k: lame):
                    with self.assertRaises(NBTError) as caught:
                        clock(1)
                self.assertIn(f"HopperClock refuses casing={STONE}: {words}",
                              str(caught.exception))

    def test_a_palette_none_a_mix_a_material_or_no_block_is_refused(self):
        for casing in (FROM_PALETTE, None,
                       Mix([(STONE, 1), ("minecraft:andesite", 1)]),
                       Material(STONE), 5, (STONE,)):
            with self.subTest(casing=casing):
                with self.assertRaises(TypeError):
                    clock(1, casing=casing)
        with self.assertRaises(IllegalBlock):
            clock(1, casing="minecraft:no_such_block")
        with self.assertRaises(ValueError):
            clock(1, casing="minecraft:stone[")

    def test_equal_by_items_item_and_casing_however_spelled(self):
        self.assertEqual(clock(5), HopperClock(5, casing=BlockState(STONE),
                                               item="iron_nugget"))
        self.assertEqual(hash(clock(5)), hash(clock(5, casing=(STONE, {}))))
        self.assertNotEqual(clock(5), clock(4))
        self.assertNotEqual(clock(5), clock(5, item="gold_nugget"))
        self.assertNotEqual(clock(5),
                            clock(5, casing="minecraft:smooth_stone"))
        self.assertEqual(repr(clock(5)),
                         "<HopperClock items=5 item=minecraft:iron_nugget "
                         "casing=minecraft:stone>")

    def test_immutable_copied_as_itself_and_pickled_through_its_constructor(
            self):
        rule = clock(5)
        with self.assertRaises(AttributeError):
            rule.items = 4
        with self.assertRaises(AttributeError):
            del rule.casing
        self.assertIs(copy.copy(rule), rule)
        self.assertIs(copy.deepcopy(rule), rule)
        rule.circuit()
        back = pickle.loads(pickle.dumps(rule))
        self.assertEqual(back, rule)
        self.assertEqual(back.circuit().layout_digest(),
                         prototype(5).layout_digest())
        self.assertIs(rule.circuit(), rule.circuit())
        self.assertIs(rule.twin(), rule.twin())

    def test_a_placement_is_the_circuits(self):
        rule = clock(5)
        self.assertEqual(rule.at(5, 64, -7).world_cells(),
                         rule.circuit().at(5, 64, -7).world_cells())
        frame = Frame((5, 64, -7), facing="west", mirrored=True)
        self.assertEqual(rule.turned(frame).world_cells(),
                         rule.circuit().turned(frame).world_cells())
        self.assertEqual(rule.at(0, 0, 0).world_cell(A), (0, 1, 0))

    def test_the_docstring_says_the_tick_order_and_the_delays(self):
        doc = " ".join(HopperClock.__doc__.split())
        for words in ("Why the lock repeaters are at delay 3",
                      "two ticks after comparator A's side is high",
                      "With the lock repeaters at delay 2",
                      ":func:`.scenario.ticker_ordered` gives None for it",
                      "the rule does not widen that test",
                      "in any tick at most one hopper holds an item it may "
                      "move",
                      "cooldown ``8 - k``",
                      "the eight frames run both orders",
                      "At a lamp rise every item is home in A",
                      "``16 items + 4``", "``8 items + 2``",
                      "``70 + 16 items``",
                      "two sticky pistons"):
            with self.subTest(words=words):
                self.assertIn(words, doc)


class ArithmeticTests(unittest.TestCase):
    """The clock's timing worked out here from each part's delay, by the
    bytecode (javap 26.3): a torch answers 2 ticks on, a comparator 2, a
    repeater twice its delay, a lamp goes out 4 ticks after its power; a
    hopper pushes every 8 ticks, and one that was empty when an item came
    acts 7 or 8 ticks after it."""

    TORCH, COMPARATOR, LAMP_HOLD, PUSH = 2, 2, 4, 8
    TAP = 2 * 1                       # the delay-1 repeater to each tap
    LOCK = 2 * HopperClock.LOCK_DELAY  # 6

    def timeline(self, n: int) -> dict:
        released_comparator_a = self.TORCH           # A's lock line falls
        rise = released_comparator_a + self.COMPARATOR + self.TAP
        a_unlocked = self.TORCH + self.LOCK
        b_locked = rise + self.LOCK
        e = a_unlocked + self.PUSH * (n - 1)          # A's last push
        b_line_falls = e + self.COMPARATOR + self.TAP
        a_side_rises = b_line_falls + self.COMPARATOR + self.TAP
        b_unlocked = b_line_falls + self.LOCK
        a_locked = a_side_rises + self.LOCK
        e2 = b_unlocked + self.PUSH * (n - 1)         # B's last push
        next_rise = e2 + self.COMPARATOR + self.TAP + self.COMPARATOR \
            + self.TAP
        return dict(rise=rise, a_unlocked=a_unlocked, b_locked=b_locked,
                    e=e, dark=b_line_falls + self.LAMP_HOLD,
                    a_side_rises=a_side_rises, b_unlocked=b_unlocked,
                    a_locked=a_locked, next_rise=next_rise)

    def test_period_lit_and_dark_for_every_count(self):
        for n in range(1, 65):
            rule = clock(n, item=NUGGET)
            t = self.timeline(n)
            with self.subTest(n=n):
                self.assertEqual(t["rise"], HopperClock.FIRST_LIT)
                self.assertEqual(rule.period, 16 * n + 4)
                self.assertEqual(rule.period, t["next_rise"] - t["rise"])
                self.assertEqual(rule.lit, 8 * n + 2)
                self.assertEqual(rule.lit, t["dark"] - t["rise"])
                self.assertEqual(rule.dark, 8 * n + 2)
                self.assertEqual(rule.period, rule.lit + rule.dark)
                self.assertEqual(rule.settle, 70 + 16 * n)
                self.assertEqual(rule.stop_after, 12 if n >= 2 else 3)

    def test_the_latch_side_rises_before_the_item_comes(self):
        """The delay-3 lock: comparator A's side is high two ticks before
        B's first item reaches A, and A is locked before that item could
        leave it; at enable, B's lock line is up before A's first item
        reaches B, and B is locked before it could send it on."""
        for n in range(1, 65):
            t = self.timeline(n)
            with self.subTest(n=n):
                self.assertEqual(t["b_unlocked"] - t["a_side_rises"], 2)
                self.assertLess(t["a_locked"], t["b_unlocked"] + 7)
                self.assertLess(t["rise"], t["a_unlocked"])
                self.assertLess(t["b_locked"], t["a_unlocked"] + 7)

    def test_at_a_rise_every_item_is_home_and_the_stop_is_mid_phase(self):
        for n in range(1, 65):
            rule = clock(n)
            t = self.timeline(n)
            third = HopperClock.FIRST_LIT + 2 * rule.period
            # A pushes 2 ticks after each rise and every 8 after that
            pushed = sum(1 for k in range(n)
                         if third + 2 + self.PUSH * k <= third
                         + rule.stop_after)
            with self.subTest(n=n):
                self.assertEqual(t["a_unlocked"] - t["rise"], 2)
                self.assertLess(rule.stop_after, rule.lit)
                if n >= 2:
                    self.assertEqual(pushed, 2)
                else:
                    self.assertEqual(pushed, 1)
                # the wave covers the stop
                self.assertGreater(3 * rule.period + 40,
                                   third + rule.stop_after)

    def test_the_edges_are_read_on_both_sides(self):
        self.assertEqual(clock(5).edges(),
                         ((5, False), (6, True), (47, True), (48, False),
                          (89, False), (90, True), (131, True), (132, False),
                          (173, False), (174, True)))
        self.assertEqual(clock(1).edges(),
                         ((5, False), (6, True), (15, True), (16, False),
                          (25, False), (26, True), (35, True), (36, False),
                          (45, False), (46, True)))
        for n in range(1, 65):
            rule = clock(n)
            first, p, lit = HopperClock.FIRST_LIT, rule.period, rule.lit
            with self.subTest(n=n):
                self.assertEqual(rule.edges(), (
                    (first - 1, False), (first, True),
                    (first + lit - 1, True), (first + lit, False),
                    (first + p - 1, False), (first + p, True),
                    (first + p + lit - 1, True), (first + p + lit, False),
                    (first + 2 * p - 1, False), (first + 2 * p, True)))


class ScenarioTests(unittest.TestCase):

    @staticmethod
    def head(n: int, ticks: int) -> list:
        return [Snapshot("rest"), Wake(), Holds(A, NUGGET, n),
                Expect(LAMP, {"lit": "false"}), Use(LEVER),
                Sample([LAMP, LA, LB, CA, CB, A, B], every=1, ticks=ticks,
                       name="wave")]

    @staticmethod
    def edges(waits) -> list:
        steps = []
        lit = False
        for wait in waits:
            lit = not lit if wait == 1 else lit
            steps += [Wait(wait), Expect(LAMP, {"lit": "true" if lit
                                                else "false"})]
        return steps

    def test_five_items_stop_twelve_ticks_after_the_third_rise(self):
        steps = self.head(5, 3 * 84 + 40)
        steps += self.edges((5, 1, 41, 1, 41, 1, 41, 1, 41, 1))
        steps += [Holds(A, NUGGET, 5), Holds(B, NUGGET, 0), Wait(12),
                  Holds(A, NUGGET, 3), Holds(B, NUGGET, 2), Use(LEVER),
                  Wait(150), Holds(A, NUGGET, 5), Holds(B, NUGGET, 0),
                  Unchanged("rest", block_entities=True)]
        found = clock(5).scenarios()
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].name, "run")
        self.assertEqual(found[0].steps, tuple(steps))

    def test_one_item_stops_three_ticks_after_with_no_claim(self):
        steps = self.head(1, 3 * 20 + 40)
        steps += self.edges((5, 1, 9, 1, 9, 1, 9, 1, 9, 1))
        steps += [Holds(A, NUGGET, 1), Holds(B, NUGGET, 0), Wait(3),
                  Use(LEVER), Wait(86), Holds(A, NUGGET, 1),
                  Holds(B, NUGGET, 0),
                  Unchanged("rest", block_entities=True)]
        found = clock(1).scenarios()
        self.assertEqual(found[0].name, "run")
        self.assertEqual(found[0].steps, tuple(steps))

    def test_the_lamp_readings_alternate_as_the_edges_say(self):
        """The hand-written waits above read dark, lit, lit, dark, ...:
        the edges' own lit values, in order."""
        for n in (1, 5):
            expects = [step for step in clock(n).scenarios()[0].steps
                       if isinstance(step, Expect)][1:]
            with self.subTest(n=n):
                self.assertEqual(
                    [dict(step.props)["lit"] == "true" for step in expects],
                    [lit for _, lit in clock(n).edges()])

    def test_its_scenario_is_built_once_and_names_its_item(self):
        self.assertIs(clock(5).scenarios()[0], clock(5).scenarios()[0])
        gold = clock(2, item="gold_nugget").scenarios()[0]
        held = {step.item for step in gold.steps if isinstance(step, Holds)}
        self.assertEqual(held, {"minecraft:gold_nugget"})

    def test_its_cases_are_the_clock_to_pass_and_its_twin_to_fail(self):
        for n in (1, 5):
            rule = clock(n)
            found = rule.cases()
            with self.subTest(n=n):
                self.assertEqual([(case, expect) for case, _, _, expect
                                  in found],
                                 [(f"hopper_clock_{n}", "pass"),
                                  (f"hopper_clock_{n}_twin", "fail")])
                self.assertIs(found[0][1], rule.circuit())
                self.assertIs(found[1][1], rule.twin())
                self.assertEqual(found[0][2], rule.scenarios())
                self.assertEqual(found[1][2], rule.scenarios())


class StandingTests(unittest.TestCase):

    @staticmethod
    def view(placed) -> PlanView:
        tiles = {cell: held.tag()
                 for cell, held in placed.world_block_entities().items()}
        return PlanView.of(placed.world_cells(), block_entities=tiles)

    def findings(self, circuit) -> tuple:
        placed = circuit.at(0, 63, 0)
        view = self.view(placed)
        nets = [(net.name, net.sources, net.sinks)
                for net in placed.world_nets()]
        rest = redstone.rest_state(view)
        found = redstone.unreached(view, nets,
                                   cells=list(placed.world_cells()))
        return rest, found

    def test_it_and_its_twin_stand_at_rest(self):
        for n in (1, 5, 64):
            rule = clock(n)
            for circuit in (rule.circuit(), rule.twin()):
                rest, _ = self.findings(circuit)
                with self.subTest(n=n, name=circuit.name):
                    self.assertEqual(rest.faults, ())
                    self.assertEqual(rest.jammed, ())
                    self.assertEqual(rest.unjudged, ())

    def test_the_rules_net_is_unjudged_a_loop(self):
        for n in (1, 5):
            _, found = self.findings(clock(n).circuit())
            with self.subTest(n=n):
                self.assertEqual([(f.kind, f.net, f.cell) for f in found],
                                 [("unjudged", "clock", (-4, 64, -2))])
                self.assertIn("a loop through", found[0].reason)
                self.assertIn("a clock or a latch", found[0].reason)

    def test_the_twins_net_is_unreached(self):
        for n in (1, 5):
            _, found = self.findings(clock(n).twin())
            with self.subTest(n=n):
                self.assertEqual([(f.kind, f.net, f.cell) for f in found],
                                 [("unreached", "clock", (-4, 64, -2))])

    def test_its_structures_are_not_ticker_ordered_in_any_frame(self):
        for n in (1, 5):
            rule = clock(n)
            for facing, mirrored in FRAMES:
                frame = Frame((0, 64, 0), facing=facing, mirrored=mirrored)
                for placed in (rule.turned(frame),
                               rule.twin().turned(frame)):
                    with self.subTest(n=n, facing=facing, mirrored=mirrored,
                                      name=placed.name):
                        self.assertIsNone(scenario.ticker_ordered(
                            placed.to_schematic(VERSION)))

    def test_its_hoppers_tick_in_both_orders_across_the_frames(self):
        """The two hoppers stand level, so ``(y, x, z)`` order of the
        turned layout puts A first in some frames and B first in others."""
        firsts = set()
        for facing, mirrored in FRAMES:
            placed = clock(5).turned(Frame((0, 64, 0), facing=facing,
                                           mirrored=mirrored))
            a, b = placed.world_cell(A), placed.world_cell(B)
            key = lambda cell: (cell[1], cell[0], cell[2])  # noqa: E731
            firsts.add("A" if key(a) < key(b) else "B")
        self.assertEqual(firsts, {"A", "B"})


if __name__ == "__main__":
    unittest.main()
