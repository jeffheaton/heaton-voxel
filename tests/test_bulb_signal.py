"""The waxed copper bulb in the static signal model: its rest rule
(``redstone.BULB_RESTS``) and its place in a settle.

``CopperBulbBlock`` (javap, 26.3) declares no ``updateShape``; its
``neighborChanged`` runs ``checkAndFlip``, which does nothing where
``hasNeighborSignal`` is the bulb's ``powered``, cycles ``lit`` and sets
``powered`` where the signal rises, and only clears ``powered`` where it
falls. A flip is play, so a settle that raises a bulb's signal leaves the
bulb, what a comparator reads of it and all that feeds on that unknown,
naming the bulb. The four bulbs that are not waxed have their weathering
class for their own, and are not judged at rest; they flip as a waxed one
does (``WeatheringCopperBulbBlock`` inherits ``checkAndFlip``), so a
settle follows their signal the same way.
"""

import importlib
import os
import sys
import unittest

from heaton_voxel.blocks import BlockState
from heaton_voxel.craft import redstone
from heaton_voxel.craft._plan import PlanView
from heaton_voxel.craft.block_facts import classes_of
from heaton_voxel.craft.errors import Refused
from heaton_voxel.craft.redstone import (
    BULB_RESTS,
    Unjudged,
    Unknown,
    analog_signal,
    next_update,
    rest_state,
    rest_states,
    settle,
)

O = (0, 0, 0)
STONE = "minecraft:stone"
LEVER_OFF = "minecraft:lever[face=floor,facing=north,powered=false]"
LEVER_ON = "minecraft:lever[face=floor,facing=north,powered=true]"
COMPARATOR = "minecraft:comparator[facing=west,mode=compare,powered=false]"
LAMP = "minecraft:redstone_lamp[lit=false]"
WAXED = ("minecraft:waxed_copper_bulb", "minecraft:waxed_exposed_copper_bulb",
         "minecraft:waxed_weathered_copper_bulb", "minecraft:waxed_oxidized_copper_bulb")
UNWAXED = ("minecraft:copper_bulb", "minecraft:exposed_copper_bulb",
           "minecraft:weathered_copper_bulb", "minecraft:oxidized_copper_bulb")
_TOOLS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                      "tools")


def bulb(lit: bool, powered: bool, block: str = WAXED[0]) -> str:
    return f"{block}[lit={str(lit).lower()},powered={str(powered).lower()}]"


def state(text: str) -> BlockState:
    return BlockState.parse(text)


class TableTests(unittest.TestCase):

    def test_the_waxed_bulbs_alone_are_judged_by_a_table_of_their_own(self):
        self.assertEqual(dict(BULB_RESTS), {"CopperBulbBlock": "bulb"})
        self.assertIn("BULB_RESTS", redstone.__all__)
        for block in WAXED:
            self.assertEqual(classes_of(block)[0], "CopperBulbBlock")
            self.assertEqual(redstone._kind_of(state(bulb(False, False, block))), "bulb")
        for table in (redstone.FAMILIES, redstone.CONTAINER_RESTS, redstone.ARM_RESTS,
                      redstone.SENSOR_RESTS, redstone.LECTERN_RESTS):
            self.assertEqual(set(table) & set(BULB_RESTS), set())

    def test_a_bulb_that_is_not_waxed_is_not_judged(self):
        for block in UNWAXED:
            with self.subTest(block=block):
                found = next_update(PlanView.of({O: bulb(True, False, block)}), O)
                self.assertIsInstance(found, Unjudged)
                self.assertIn("phase 4", found.reason)


class UpdateTests(unittest.TestCase):

    def test_powered_as_its_signal_it_is_at_rest_lit_or_not(self):
        for lit in (False, True):
            with self.subTest(lit=lit):
                self.assertTrue(next_update(PlanView.of({O: bulb(lit, False)}), O).at_rest)
                cells = {O: bulb(lit, True), (1, 0, 0): "minecraft:redstone_block"}
                self.assertTrue(next_update(PlanView.of(cells), O).at_rest)

    def test_a_rising_signal_flips_it(self):
        for lit in (False, True):
            with self.subTest(lit=lit):
                cells = {O: bulb(lit, False), (1, 0, 0): "minecraft:redstone_block"}
                found = next_update(PlanView.of(cells), O)
                self.assertFalse(found.at_rest)
                self.assertEqual(found.after, state(bulb(not lit, True)))
                self.assertEqual(found.shape, ())

    def test_a_falling_signal_only_clears_powered(self):
        for lit in (False, True):
            with self.subTest(lit=lit):
                found = next_update(PlanView.of({O: bulb(lit, True)}), O)
                self.assertFalse(found.at_rest)
                self.assertEqual(found.after, state(bulb(lit, False)))

    def test_a_report_counts_and_names_it(self):
        cells = {O: bulb(False, False), (1, 0, 0): "minecraft:redstone_block",
                 (4, 0, 0): bulb(True, True)}
        report = rest_state(PlanView.of(cells))
        self.assertTrue(report.text().startswith("read 3 cells: 2 copper bulbs; 1 other"))
        words = {fault.cell: fault.reason for fault in report.faults}
        self.assertIn("would light", words[O])
        self.assertIn("would set powered=false", words[(4, 0, 0)])
        self.assertIn("a waxed copper bulb", redstone._JUDGED_WORDS)

    def test_a_comparator_reads_its_light(self):
        self.assertEqual(analog_signal(PlanView.of({O: bulb(True, False)}), O, "north"), 15)
        self.assertEqual(analog_signal(PlanView.of({O: bulb(False, True)}), O, "north"), 0)


class SettleTests(unittest.TestCase):
    """A lever beside a bulb, a comparator reading the bulb and a lamp the
    comparator lights, on stone."""

    def cells(self, lever: str, lamp_bulb: str):
        return {(-1, 0, 0): lever, O: lamp_bulb, (1, 0, 0): COMPARATOR,
                (2, 0, 0): LAMP, (-1, -1, 0): STONE, (0, -1, 0): STONE,
                (1, -1, 0): STONE, (2, -1, 0): STONE}

    def test_a_rising_signal_leaves_the_bulb_and_all_it_feeds_unknown_naming_it(self):
        cells = self.cells(LEVER_OFF, bulb(False, False))
        found = settle(PlanView.of(cells), sorted(cells), forced={(-1, 0, 0): LEVER_ON})
        for cell in (O, (1, 0, 0), (2, 0, 0)):
            with self.subTest(cell=cell):
                self.assertIsInstance(found.states[cell], Unknown)
                self.assertIn(f"the copper bulb at {O}", found.states[cell].reason)
        self.assertIsInstance(dict(found.outputs)[(1, 0, 0)], Unknown)
        named = {each.cell for each in found.unjudged}
        self.assertLessEqual({O, (1, 0, 0), (2, 0, 0)}, named)

    def test_a_falling_signal_is_followed(self):
        cells = self.cells(LEVER_ON, bulb(True, True))
        found = settle(PlanView.of(cells), sorted(cells), forced={(-1, 0, 0): LEVER_OFF})
        self.assertEqual(found.states[O], state(bulb(True, False)))
        self.assertEqual(dict(found.outputs)[(1, 0, 0)], 15)
        self.assertEqual(found.states[(2, 0, 0)],
                         state("minecraft:redstone_lamp[lit=true]"))

    def test_with_nothing_changing_it_settles_as_it_stands(self):
        cells = self.cells(LEVER_OFF, bulb(True, False))
        found = rest_states(PlanView.of(cells), sorted(cells))
        self.assertEqual(found[O], state(bulb(True, False)))
        self.assertEqual(found[(2, 0, 0)], state("minecraft:redstone_lamp[lit=true]"))

    def test_a_bulb_written_unpowered_beside_power_has_no_rest(self):
        cells = self.cells(LEVER_ON, bulb(False, False))
        with self.assertRaises(Refused) as refused:
            rest_states(PlanView.of(cells), sorted(cells))
        self.assertIn("copper bulb", str(refused.exception))

    def test_a_signal_that_cannot_be_said_may_flip_an_unpowered_bulb(self):
        """A trapped chest beside the bulb gives a signal the model cannot
        say: stored unpowered, the bulb may rise and flip, so it and all it
        feeds are unknown naming it; stored powered, it can only fall or
        stay, and nothing names it as a flip."""
        trapped = "minecraft:trapped_chest[facing=north,type=single,waterlogged=false]"
        cells = self.cells(trapped, bulb(False, False))
        found = settle(PlanView.of(cells), sorted(cells))
        for cell in (O, (1, 0, 0), (2, 0, 0)):
            with self.subTest(cell=cell):
                self.assertIsInstance(found.states[cell], Unknown)
                self.assertIn(f"the copper bulb at {O} may be powered",
                              found.states[cell].reason)
        cells = self.cells(trapped, bulb(False, True))
        found = settle(PlanView.of(cells), sorted(cells))
        self.assertIsInstance(found.states[O], Unknown)
        self.assertNotIn("copper bulb", found.states[O].reason)

    def test_a_bulb_outside_the_cells_that_a_change_would_flip_is_a_fault(self):
        cells = {(-1, 0, 0): LEVER_OFF, O: STONE, (1, 0, 0): bulb(False, False),
                 (-1, -1, 0): STONE, (0, -1, 0): STONE, (1, -1, 0): STONE}
        # A lever on the floor strongly powers the block under it alone; this
        # one hangs on the stone at O, which it then powers strongly.
        cells[(-1, 0, 0)] = "minecraft:lever[face=wall,facing=west,powered=false]"
        found = settle(PlanView.of(cells), [(-1, 0, 0)], forced={
            (-1, 0, 0): "minecraft:lever[face=wall,facing=west,powered=true]"})
        self.assertIn((1, 0, 0), {fault.cell for fault in found.outside})

    def test_a_bulb_that_is_not_waxed_flips_in_a_settle_as_a_waxed_one_does(self):
        """``WeatheringCopperBulbBlock`` inherits ``neighborChanged`` and
        ``checkAndFlip`` (javap, 26.3), and weathering moves neither its
        ``lit`` nor what a comparator reads of it: a rising signal leaves it
        and all it feeds unknown, never a lamp read as a constant, and it is
        named besides, since no rest rule judges it."""
        for block in UNWAXED:
            with self.subTest(block=block):
                cells = self.cells(LEVER_OFF, bulb(False, False, block))
                found = settle(PlanView.of(cells), sorted(cells),
                               forced={(-1, 0, 0): LEVER_ON})
                for cell in (O, (1, 0, 0), (2, 0, 0)):
                    self.assertIsInstance(found.states[cell], Unknown)
                    self.assertIn(f"the copper bulb at {O}", found.states[cell].reason)
                named = {each.cell: each.reason for each in found.unjudged}
                self.assertTrue(any("phase 4" in each.reason for each in found.unjudged
                                    if each.cell == O), named)
                findings = redstone.unreached(PlanView.of(cells),
                                              [("n", [(-1, 0, 0)], [(2, 0, 0)])],
                                              cells=sorted(cells))
                self.assertEqual([each.kind for each in findings], ["unjudged"])
                self.assertIn("flips it", findings[0].reason)
                cells = self.cells(LEVER_ON, bulb(True, True, block))
                found = settle(PlanView.of(cells), sorted(cells),
                               forced={(-1, 0, 0): LEVER_OFF})
                self.assertEqual(found.states[O], state(bulb(True, False, block)))
                self.assertEqual(found.states[(2, 0, 0)],
                                 state("minecraft:redstone_lamp[lit=true]"))

    def test_a_bulb_that_is_not_waxed_outside_the_cells_is_a_fault_as_well(self):
        cells = {(-1, 0, 0): "minecraft:lever[face=wall,facing=west,powered=false]",
                 O: STONE, (1, 0, 0): bulb(False, False, UNWAXED[0]),
                 (-1, -1, 0): STONE, (0, -1, 0): STONE, (1, -1, 0): STONE}
        found = settle(PlanView.of(cells), [(-1, 0, 0)], forced={
            (-1, 0, 0): "minecraft:lever[face=wall,facing=west,powered=true]"})
        faults = {fault.cell: fault.reason for fault in found.outside}
        self.assertIn((1, 0, 0), faults)
        self.assertIn("would light", faults[(1, 0, 0)])


def feeds(cells: dict) -> dict:
    """``redstone._feeds`` over every family cell of ``cells``."""
    view = PlanView.of(cells)
    kinds = {}
    for cell in sorted(cells):
        found = redstone._family(view.state(cell)) or redstone._bulb_rest(view.state(cell))
        if found is not None:
            kinds[cell] = found
    region = sorted(kinds)
    return region, kinds, redstone._feeds(view, region, kinds, {})


class FeedTests(unittest.TestCase):
    """The edges of the dependency graph a bulb stands in: it reads its six
    neighbors, and a comparator reads its light, a play property, behind it
    or past a conductor there."""

    def test_a_bulb_reads_each_of_its_six_neighbors(self):
        for side, step in (("east", (1, 0, 0)), ("west", (-1, 0, 0)),
                           ("up", (0, 1, 0)), ("down", (0, -1, 0)),
                           ("south", (0, 0, 1)), ("north", (0, 0, -1))):
            with self.subTest(side=side):
                _region, _kinds, found = feeds({O: bulb(False, False), step: LEVER_OFF})
                self.assertIn(O, found.get(step, ()))

    def test_a_comparator_reads_the_bulb_behind_it(self):
        cells = {(-1, 0, 0): LEVER_OFF, O: bulb(False, False), (1, 0, 0): COMPARATOR,
                 (2, 0, 0): LAMP}
        _region, _kinds, found = feeds(cells)
        self.assertIn((1, 0, 0), found[O])

    def test_a_comparator_reads_the_bulb_past_a_conductor(self):
        cells = {(-1, 0, 0): bulb(False, False), O: STONE, (1, 0, 0): COMPARATOR}
        _region, _kinds, found = feeds(cells)
        self.assertIn((1, 0, 0), found[(-1, 0, 0)])

    def test_a_loop_through_a_bulb_and_a_repeater_is_found(self):
        """The bulb read by a comparator whose line comes back into the bulb
        through a repeater: one strongly connected set holding all of it."""
        dust = "minecraft:redstone_wire[east=side,north=side,power=0,south=side,west=side]"
        cells = {O: bulb(False, False), (1, 0, 0): COMPARATOR,
                 (2, 0, 0): dust, (2, 0, 1): dust, (2, 0, 2): dust, (1, 0, 2): dust,
                 (0, 0, 2): dust,
                 (0, 0, 1): "minecraft:repeater[delay=1,facing=south,locked=false,powered=false]"}
        for cell in list(cells):
            cells[(cell[0], -1, cell[2])] = STONE
        region, kinds, found = feeds(cells)
        loops = redstone._loops(region, kinds, found)
        self.assertTrue(any(O in loop and (1, 0, 0) in loop for loop in loops))


class ProbeTests(unittest.TestCase):
    """The bulb sweep the probe asks the game, held here to the model with
    no game."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, _TOOLS)
        try:
            cls.probe = importlib.import_module("probe_redstone")
        finally:
            sys.path.remove(_TOOLS)

    def test_the_sweep_is_a_sweep_and_asks_no_neighbor_update(self):
        from fixtures import redstone_cases
        self.assertIn("bulb_update", redstone_cases.SWEEPS)
        pools = self.probe.make_pools()
        made = [self.probe.case("bulb_update", index, pools) for index in range(64)]
        self.assertTrue(all("neighbor" not in each.asks for each in made))
        self.assertTrue(all("has" in each.asks for each in made))
        poses = self.probe.bulb_poses(made)
        self.assertEqual(poses["unknown"], 0)
        self.assertGreater(poses["rising"], 0)
        self.assertGreater(poses["resting"], 0)

    def test_the_falling_pose_is_drawn_about_half_as_often_as_the_rising(self):
        """Every odd neighborhood is quiet beside its bulb, so the sweep
        finds a fair share of its bulbs unpowered."""
        pools = self.probe.make_pools()
        made = [self.probe.case("bulb_update", index, pools) for index in range(1024)]
        poses = self.probe.bulb_poses(made)
        self.assertGreater(poses["falling"], poses["rising"] // 3)


if __name__ == "__main__":
    unittest.main()
