"""The rails in the static signal model: ``redstone.FAMILIES``'
``PoweredRailBlock`` (the powered rail and the activator rail) and
``RailBlock`` (the plain rail), their rest rules and the powered rail's
place in a settle.

``PoweredRailBlock`` (javap, 26.4): ``updateState`` sets ``powered`` to
``hasNeighborSignal`` or ``findPoweredRailSignal`` forward or back, through
``setBlockAndUpdate`` in the tick of the update. ``findPoweredRailSignal``
answers false at depth 8 or more, steps one cell along the rail's line (a
level up where a slope climbs, and looks under that cell too on the flat
or going down), and ``isSameRailWithPower`` wants there a rail of the same
block, not lying across the line, stored powered, with a neighbor signal or
a chain of its own. So a rail is carried by one with a neighbor signal at
most eight rails along its line. ``BaseRailBlock.neighborChanged`` removes
a rail with no rigid top under it, or on a slope none on the side it
climbs to; ``RailBlock.updateState`` turns a plain rail only where the
block that changed is a signal source and it has three potential
connections; ``BaseRailBlock.updateShape`` schedules the water's tick for a
waterlogged rail, which nothing follows. The detector rail is unjudged:
its power is the carts on it, and no rule here builds one yet.
"""

import unittest

from heaton_voxel.blocks import BlockState
from heaton_voxel.craft import redstone
from heaton_voxel.craft._plan import PlanView
from heaton_voxel.craft.block_facts import classes_of
from heaton_voxel.craft.redstone import (
    FAMILIES,
    RestFault,
    Unjudged,
    Unknown,
    Update,
    next_update,
    rail_chain,
    rest_state,
    settle,
    survives,
    unreached,
)
from heaton_voxel.nbt import NBTError

O = (0, 0, 0)
STONE = "minecraft:stone"
GLASS = "minecraft:glass"
REDSTONE_BLOCK = "minecraft:redstone_block"
LEVER_OFF = "minecraft:lever[face=floor,facing=north,powered=false]"
LEVER_ON = "minecraft:lever[face=floor,facing=north,powered=true]"
BUTTON_UP = "minecraft:stone_button[face=floor,facing=north,powered=false]"
BUTTON_DOWN = "minecraft:stone_button[face=floor,facing=north,powered=true]"
DETECTOR = ("minecraft:detector_rail[powered=false,shape=east_west,"
            "waterlogged=false]")


def powered_rail(powered=False, shape="east_west", block="powered_rail",
                 wet=False) -> str:
    return (f"minecraft:{block}[powered={'true' if powered else 'false'},"
            f"shape={shape},waterlogged={'true' if wet else 'false'}]")


def plain_rail(shape="east_west", wet=False) -> str:
    return f"minecraft:rail[shape={shape},waterlogged={'true' if wet else 'false'}]"


def view_of(cells, **kwargs) -> PlanView:
    return PlanView.of(cells, **kwargs)


def floored(cells: dict, under=STONE) -> dict:
    """``cells`` with ``under`` beneath each that has nothing given there."""
    found = dict(cells)
    for (x, y, z) in list(cells):
        found.setdefault((x, y - 1, z), under)
    return found


def flat_line(depth: int, way: int, *, block="powered_rail") -> dict:
    """A rail at ``O`` stored unpowered, ``depth - 1`` rails stored powered
    beyond it along x in ``way`` (+1 east, -1 west), and at ``depth`` a
    rail stored powered on a block of redstone: the source of the chain."""
    cells = {O: powered_rail(block=block)}
    for k in range(1, depth + 1):
        cells[(way * k, 0, 0)] = powered_rail(True, block=block)
    cells = floored(cells)
    cells[(way * depth, -1, 0)] = REDSTONE_BLOCK
    return cells


#: Each slope, the side it climbs to (``RailShape``), and that side as a
#: step.
CLIMBS = {"ascending_east": (1, 0, 0), "ascending_west": (-1, 0, 0),
          "ascending_north": (0, 0, -1), "ascending_south": (0, 0, 1)}


def climbs_forward(shape: str) -> bool:
    """Whether a slope's climbing step is the game's ``forward``: forward
    is west on ``east_west`` and south on ``north_south``, so
    ``ascending_west`` and ``ascending_south`` climb forward, and
    ``ascending_east`` and ``ascending_north`` back (javap, 26.4,
    ``PoweredRailBlock$1``'s switch map, 1 ``NORTH_SOUTH`` to 6
    ``ASCENDING_SOUTH``, and ``findPoweredRailSignal`` 51-229)."""
    return shape in ("ascending_west", "ascending_south")


def slope_line(depth: int, climbing: bool, shape="ascending_east") -> dict:
    """The same on a slope: rails of ``shape`` up the side it climbs to,
    a level a step, when ``climbing`` (the chain from ``O`` climbs) and
    down the other way otherwise (the chain from ``O`` goes down, reading
    the cell under each step), each on stone -- the stone under each rail
    the climb side of the one below it -- and the last on a block of
    redstone."""
    dx, _dy, dz = CLIMBS[shape]
    way = 1 if climbing else -1
    cells = {O: powered_rail(shape=shape)}
    for k in range(1, depth + 1):
        cells[(way * k * dx, way * k, way * k * dz)] = powered_rail(True, shape=shape)
    for (x, y, z) in list(cells):
        cells.setdefault((x, y - 1, z), STONE)
    # Over the last rail when climbing, since the block under it stands
    # beside the rail before it; under it otherwise, since the block over
    # it would.
    cells[(way * depth * dx, way * depth + way, way * depth * dz)] = REDSTONE_BLOCK
    return cells


class TableTests(unittest.TestCase):

    def test_the_rails_are_the_last_two_classes_of_the_families(self):
        self.assertEqual(list(FAMILIES)[-2:], ["PoweredRailBlock", "RailBlock"])
        self.assertEqual(FAMILIES["PoweredRailBlock"], "powered rail")
        self.assertEqual(FAMILIES["RailBlock"], "rail")
        for name in ("minecraft:powered_rail", "minecraft:activator_rail"):
            self.assertEqual(redstone._kind_of(BlockState.parse(powered_rail(
                block=name.partition(":")[2]))), "powered rail")
        self.assertEqual(redstone._kind_of(BlockState.parse(plain_rail())), "rail")
        self.assertIsNone(redstone._kind_of(BlockState.parse(DETECTOR)))
        self.assertEqual(classes_of("minecraft:detector_rail")[0], "DetectorRailBlock")
        self.assertNotIn("DetectorRailBlock", FAMILIES)

    def test_the_powered_rail_is_judged_counted_and_read_as_a_load(self):
        self.assertIn("powered rail", redstone._READABLE)
        self.assertNotIn("rail", redstone._READABLE)
        self.assertIn("a powered or an activator rail", redstone._LOAD_WORDS)
        self.assertTrue(redstone._JUDGED_WORDS.endswith(
            "a powered or an activator rail or a rail"))
        self.assertIn(("powered rail", "powered or activator rail",
                       "powered or activator rails"), redstone._COUNTED)
        self.assertIn(("rail", "rail", "rails"), redstone._COUNTED)
        self.assertIn("powered rail", redstone._NEXT)
        self.assertIn("rail", redstone._NEXT)
        self.assertIn("rail_chain", redstone.__all__)
        self.assertEqual(redstone.RAIL_CHAIN_DEPTH, 8)


class ChainTests(unittest.TestCase):
    """``findPoweredRailSignal``, ported line by line."""

    def test_the_chain_reaches_eight_rails_each_way_on_the_flat(self):
        """``forward`` is the game's true: west on ``east_west``. A source
        ``d`` rails off carries the rail at ``O`` for ``d`` from 1 to 8,
        and not at 9."""
        for way, forward in ((-1, True), (1, False)):
            for depth in range(1, 10):
                view = view_of(flat_line(depth, way))
                with self.subTest(way=way, depth=depth):
                    self.assertIs(rail_chain(view, O, forward), depth <= 8)
                    self.assertIs(rail_chain(view, O, not forward), False)

    def test_north_south_steps_south_forward(self):
        cells = floored({O: powered_rail(shape="north_south"),
                         (0, 0, 1): powered_rail(True, shape="north_south")})
        cells[(0, -1, 1)] = REDSTONE_BLOCK
        view = view_of(cells)
        self.assertIs(rail_chain(view, O, True), True)
        self.assertIs(rail_chain(view, O, False), False)

    def test_the_chain_reaches_eight_rails_each_way_on_a_slope(self):
        """On each of the four slopes the step toward the side it climbs to
        goes up a level, and the other steps along on the flat and finds
        the next rail a level down, in the cell under the step: a source
        ``d`` rails off carries the rail at ``O`` for ``d`` from 1 to 8,
        and not at 9, the way the game's switch steps each shape."""
        for shape in CLIMBS:
            up = climbs_forward(shape)
            for climbing, forward in ((True, up), (False, not up)):
                for depth in range(1, 10):
                    view = view_of(slope_line(depth, climbing, shape))
                    with self.subTest(shape=shape, climbing=climbing, depth=depth):
                        self.assertIs(rail_chain(view, O, forward), depth <= 8)
                        self.assertIs(rail_chain(view, O, not forward), False)

    def test_a_climbing_step_does_not_look_under_the_cell_it_steps_to(self):
        """``findPoweredRailSignal`` looks under its step on the flat and
        going down a slope, never climbing: a powered rail in line, on a
        block of redstone, in the cell under the climbing step -- the
        slope's climb side -- carries nothing."""
        for shape, (dx, _dy, dz) in CLIMBS.items():
            line = "east_west" if dx else "north_south"
            under_step = (dx, 0, dz)
            cells = floored({O: powered_rail(shape=shape),
                             under_step: powered_rail(True, shape=line)})
            cells[(dx, -1, dz)] = REDSTONE_BLOCK
            view = view_of(cells)
            with self.subTest(shape=shape):
                self.assertIs(rail_chain(view, O, climbs_forward(shape)), False)
                # The same rail a level up, in the step itself, carries it.
                cells[(dx, 1, dz)] = powered_rail(True, shape=line)
                cells[(dx, 2, dz)] = REDSTONE_BLOCK
                self.assertIs(rail_chain(view_of(cells), O, climbs_forward(shape)),
                              True)

    def test_each_of_the_three_breaks_stops_it(self):
        """A rail of the other block, a plain rail, and a rail lying across
        the line, each third from the source of four: the chain stops."""
        for stranger in (powered_rail(True, block="activator_rail"),
                         plain_rail(),
                         powered_rail(True, shape="north_south")):
            cells = flat_line(4, 1)
            self.assertIs(rail_chain(view_of(cells), O, False), True)
            cells[(2, 0, 0)] = stranger
            with self.subTest(stranger=stranger):
                self.assertIs(rail_chain(view_of(cells), O, False), False)

    def test_a_rail_lying_across_the_line_carries_nothing_though_powered(self):
        """``isSameRailWithPower`` (javap, 26.4, 31-64) refuses a rail of
        the same block lying across the line, a flat one or a slope, even
        one stored powered over a block of redstone that a rail along the
        line there would carry the chain from: on an ``east_west`` line the
        three shapes running north and south, and on a ``north_south`` line
        the three running east and west."""
        for line, step, forward, across in (
                ("east_west", (1, 0, 0), False,
                 ("north_south", "ascending_north", "ascending_south")),
                ("north_south", (0, 0, 1), True,
                 ("east_west", "ascending_east", "ascending_west"))):
            for shape in (line, *across):
                cells = floored({O: powered_rail(shape=line),
                                 step: powered_rail(True, shape=shape)})
                cells[(step[0], -1, step[2])] = REDSTONE_BLOCK
                with self.subTest(line=line, shape=shape):
                    self.assertIs(rail_chain(view_of(cells), O, forward),
                                  shape == line)

    def test_an_activator_rail_chains_through_activator_rails_alone(self):
        cells = flat_line(5, 1, block="activator_rail")
        self.assertIs(rail_chain(view_of(cells), O, False), True)
        cells[(3, 0, 0)] = powered_rail(True)
        self.assertIs(rail_chain(view_of(cells), O, False), False)

    def test_a_rail_stored_unpowered_stops_the_chain(self):
        cells = flat_line(4, 1)
        cells[(2, 0, 0)] = powered_rail(False)
        self.assertIs(rail_chain(view_of(cells), O, False), False)

    def test_a_cell_not_read_makes_it_unknown_and_a_known_yes_wins(self):
        cells = {O: powered_rail(), (1, 0, 0): powered_rail(True)}
        view = view_of(cells, elsewhere=None)
        found = rail_chain(view, O, False)
        self.assertIsInstance(found, Unknown)
        self.assertEqual((found.low, found.high), (0, 1))
        # A source read and known: yes, whatever else was not read.
        cells[(1, -1, 0)] = REDSTONE_BLOCK
        self.assertIs(rail_chain(view_of(cells, elsewhere=None), O, False), True)

    def test_it_is_asked_of_a_powered_or_activator_rail_alone(self):
        view = view_of({O: plain_rail(), (1, 0, 0): STONE, (2, 0, 0): DETECTOR})
        for cell in (O, (1, 0, 0), (2, 0, 0)):
            with self.subTest(cell=cell):
                with self.assertRaises(NBTError) as caught:
                    rail_chain(view, cell, True)
                self.assertIn("not a powered rail or an activator rail",
                              str(caught.exception))
        with self.assertRaises(NBTError):
            rail_chain(view_of({O: powered_rail()}), O, 1)


class RestTests(unittest.TestCase):

    def stop(self, *, powered=False, pressed=False) -> dict:
        """A stop: a powered rail against a block of stone that holds a
        stone button on top, the line running west."""
        cells = floored({O: powered_rail(powered), (-1, 0, 0): powered_rail(),
                         (1, 0, 0): STONE})
        cells[(1, 1, 0)] = BUTTON_DOWN if pressed else BUTTON_UP
        return cells

    def test_a_stop_rests_unpowered_and_its_button_would_power_it(self):
        view = view_of(self.stop())
        found = next_update(view, O)
        self.assertIsInstance(found, Update)
        self.assertTrue(found.at_rest)
        self.assertEqual(rest_state(view, [O, (-1, 0, 0)]).faults, ())
        # Pressed, the block it stands against is powered strongly: the
        # stop is stale until its next neighbor update powers it.
        fault = rest_state(view_of(self.stop(pressed=True)), [O]).faults[0]
        self.assertIsInstance(fault, RestFault)
        self.assertEqual((fault.cell, fault.kind, fault.props, fault.by, fault.delay),
                         (O, "stale", ("powered",), "neighbor", 0))
        self.assertEqual(fault.derived, BlockState.parse(powered_rail(True)))
        self.assertEqual(fault.reason, "would set powered=true at its next "
                         "neighbor update: something powers it")

    def test_a_stop_stored_powered_with_its_button_up_would_go_off(self):
        fault = rest_state(view_of(self.stop(powered=True)), [O]).faults[0]
        self.assertEqual((fault.kind, fault.props), ("stale", ("powered",)))
        self.assertEqual(fault.reason, "would set powered=false at its next "
                         "neighbor update: nothing powers it, and no chain of "
                         "powered rails of its own block in line carries it one "
                         "within 8")
        # Pressed and stored powered, it rests: the button's 20 ticks are play.
        found = next_update(view_of(self.stop(powered=True, pressed=True)), O)
        self.assertTrue(found.at_rest)

    def test_a_booster_on_redstone_rests_powered(self):
        cells = floored({O: powered_rail(True)}, under=REDSTONE_BLOCK)
        self.assertTrue(next_update(view_of(cells), O).at_rest)
        cells[O] = powered_rail(False)
        fault = rest_state(view_of(cells), [O]).faults[0]
        self.assertEqual(fault.derived, BlockState.parse(powered_rail(True)))
        self.assertEqual(fault.reason, "would set powered=true at its next "
                         "neighbor update: something powers it")

    def test_a_rail_stored_powered_with_no_source_is_a_fault(self):
        cells = floored({O: powered_rail(True)})
        report = rest_state(view_of(cells))
        self.assertEqual([(each.cell, each.props) for each in report.faults],
                         [(O, ("powered",))])
        self.assertEqual(report.text().splitlines()[0],
                         "read 2 cells: 1 powered or activator rail; 1 other")
        # Carried by a chain, it rests powered.
        self.assertTrue(next_update(view_of(flat_line(3, 1)), (1, 0, 0)).at_rest)

    def test_a_rail_with_no_rigid_top_under_it_breaks(self):
        found = next_update(view_of({O: powered_rail(True)}), O)
        self.assertEqual((found.shape, found.neighbor, found.after),
                         ((), ("remove",), None))
        fault = rest_state(view_of({O: plain_rail()}), [O]).faults[0]
        self.assertEqual((fault.kind, fault.by), ("breaks", "neighbor"))
        self.assertEqual(fault.reason, "would break at its next neighbor update: "
                         "a rail needs a rigid top under it")
        # Glass has a rigid top, so a rail stands on it.
        self.assertTrue(next_update(view_of(floored({O: plain_rail()}, GLASS)), O)
                        .at_rest)

    def test_a_slope_needs_a_rigid_top_on_the_side_it_climbs_to(self):
        cells = floored({O: powered_rail(shape="ascending_east")})
        fault = rest_state(view_of(cells), [O]).faults[0]
        self.assertEqual(fault.reason, "would break at its next neighbor update: "
                         "a powered rail needs a rigid top under it, and one on "
                         "its east side, which it climbs to")
        cells[(1, 0, 0)] = STONE
        self.assertTrue(next_update(view_of(cells), O).at_rest)
        # canSurvive asks the cell under it alone, whatever its shape.
        self.assertIs(survives(view_of(floored({O: powered_rail(
            shape="ascending_east")})), O), True)
        self.assertIs(survives(view_of({O: powered_rail()}), O), False)

    def test_a_plain_rail_rests(self):
        cells = floored({O: plain_rail(), (-1, 0, 0): plain_rail(),
                         (1, 0, 0): plain_rail(), (0, 0, 1): LEVER_ON})
        self.assertTrue(next_update(view_of(cells), O).at_rest)
        self.assertEqual(rest_state(view_of(cells), [O]).unjudged, ())

    def test_a_plain_rail_with_three_rails_beside_it_and_a_source_is_unjudged(self):
        """``RailBlock.updateState``: three potential connections (a rail
        beside it, a level up or a level down on three sides) and a signal
        source next to it -- it may turn, which nothing here follows."""
        cells = floored({O: plain_rail(), (-1, 0, 0): plain_rail(),
                         (1, 0, 0): plain_rail(), (0, 0, -1): plain_rail(
                             "north_south"),
                         (0, 0, 1): LEVER_OFF})
        found = next_update(view_of(cells), O)
        self.assertIsInstance(found, Unjudged)
        self.assertIn("RailBlock.updateState", found.reason)
        self.assertIn("three rails beside it and a signal source within two "
                      "blocks of it, at (0, 0, 1)", found.reason)
        # A rail a level down counts as one beside it.
        cells[(0, 0, -1)] = STONE
        cells[(0, -1, -1)] = plain_rail("north_south")
        cells[(0, -2, -1)] = STONE
        self.assertIsInstance(next_update(view_of(cells), O), Unjudged)
        # No source beside it: it rests; nor with four rails.
        cells[(0, 0, 1)] = STONE
        self.assertTrue(next_update(view_of(cells), O).at_rest)
        cells[(0, 0, 1)] = plain_rail("north_south")
        cells[(0, 1, 0)] = LEVER_OFF
        self.assertTrue(next_update(view_of(cells), O).at_rest)

    def test_a_source_two_blocks_off_names_itself_to_a_plain_rail(self):
        """``RailBlock.updateState`` asks the block ``updateNeighborsAt``
        names, and a source names itself to the neighbors of a cell beside
        it -- dust of its own cell's and each neighbor's, a torch of each
        cell beside it -- so a T of rails with dust two blocks off, in a
        straight line or diagonally, may turn; three blocks off it rests."""
        tee = {O: plain_rail(), (-1, 0, 0): plain_rail(), (1, 0, 0): plain_rail(),
               (0, 0, -1): plain_rail("north_south")}
        dust = "minecraft:redstone_wire[east=none,north=none,power=0,south=none,west=none]"
        torch = "minecraft:redstone_torch[lit=true]"
        for at, source in (((0, 0, 2), dust), ((0, -1, 1), dust),
                           ((1, 0, 1), torch), ((0, 2, 0), torch)):
            cells = floored({**tee, at: source})
            with self.subTest(at=at, source=source):
                found = next_update(view_of(cells), O)
                self.assertIsInstance(found, Unjudged)
                self.assertIn(f"a signal source within two blocks of it, at {at}",
                              found.reason)
        for at in ((0, 0, 3), (1, 0, 2), (0, 3, 0)):
            cells = floored({**tee, at: dust})
            with self.subTest(at=at):
                self.assertTrue(next_update(view_of(cells), O).at_rest)

    def test_a_waterlogged_rail_of_either_family_is_unknown(self):
        """``BaseRailBlock.updateShape`` schedules the water's tick, which
        the probe's grid refuses and nothing here follows: in the
        trapdoor's words."""
        for block, noun in ((powered_rail(wet=True), "powered rail"),
                            (powered_rail(wet=True, block="activator_rail"),
                             "activator rail"),
                            (plain_rail(wet=True), "rail")):
            found = next_update(view_of(floored({O: block})), O)
            with self.subTest(block=block):
                self.assertIsInstance(found, Unjudged)
                self.assertEqual(found.reason, (
                    f"no rest rule for a waterlogged {noun} before phase 4: its "
                    f"updates schedule the water's tick, which nothing here "
                    f"follows"))
        trapdoor = next_update(view_of({O: (
            "minecraft:iron_trapdoor[facing=north,half=bottom,open=false,"
            "powered=false,waterlogged=true]")}), O)
        self.assertEqual(trapdoor.reason.replace("trapdoor", "rail"), (
            "no rest rule for a waterlogged rail before phase 4: its updates "
            "schedule the water's tick, which nothing here follows"))

    def test_a_detector_rail_is_unjudged_naming_why_and_no_group(self):
        cells = floored({O: DETECTOR})
        found = next_update(view_of(cells), O)
        self.assertIsInstance(found, Unjudged)
        self.assertEqual(found.reason, "no rest rule for a detector rail: it is "
                         "powered by the carts on it, which nothing here "
                         "follows, and no rule here builds one yet")
        report = rest_state(view_of(cells))
        self.assertEqual([each.cell for each in report.unjudged], [O])
        settled = settle(view_of(cells), [O]).unjudged[0].reason
        self.assertEqual(settled, found.reason)
        for words in (found.reason, settled, redstone.__doc__,
                      redstone._no_rest_rule.__doc__):
            self.assertNotIn("group 11", words)


class SettleTests(unittest.TestCase):

    LEVER = (-1, 0, 0)

    def line(self) -> dict:
        """A floor lever, off, west of twelve powered rails stored
        unpowered, all on stone."""
        cells = {self.LEVER: LEVER_OFF}
        for x in range(12):
            cells[(x, 0, 0)] = powered_rail()
        return floored(cells)

    def test_a_lever_and_twelve_rails_light_the_one_it_feeds_and_eight_more(self):
        cells = self.line()
        found = settle(view_of(cells), sorted(cells),
                       forced={self.LEVER: LEVER_ON})
        lit = [x for x in range(12)
               if found.states[(x, 0, 0)].properties["powered"] == "true"]
        self.assertEqual(lit, list(range(9)))
        self.assertEqual(len(lit) - 1, 8)  # eight lit by the chain alone
        self.assertEqual(found.unjudged, ())
        # Written so, with the lever on, every rail rests.
        laid = {**cells, **found.states}
        self.assertEqual(rest_state(view_of(laid)).faults, ())
        # Nothing forced, nothing lights.
        self.assertEqual(settle(view_of(cells), sorted(cells)).changed, ())

    def test_it_comes_to_the_least_fixed_point_from_any_stored_state(self):
        """Every rail stored powered with no source settles dark: nothing
        holds itself on, since a chain ends only at a neighbor signal; and
        with the lever on, every rail stored powered and the fourth stored
        off, the same nine as from every rail off."""
        cells = self.line()
        for x in range(12):
            cells[(x, 0, 0)] = powered_rail(True)
        found = settle(view_of(cells), sorted(cells))
        self.assertTrue(all(found.states[(x, 0, 0)].properties["powered"] == "false"
                            for x in range(12)))
        self.assertEqual(len(rest_state(view_of(cells)).faults), 12)
        cells[(3, 0, 0)] = powered_rail(False)
        found = settle(view_of(cells), sorted(cells),
                       forced={self.LEVER: LEVER_ON})
        self.assertEqual([x for x in range(12)
                          if found.states[(x, 0, 0)].properties["powered"] == "true"],
                         list(range(9)))

    def test_a_rail_reads_the_chain_it_rides_on_in_a_settle_cut_short(self):
        """A settle's dependency graph takes the chain's cells from a
        powered rail: cut short at three rounds, with the fourth rail just
        lit, every rail reading a rail of the chain within eight is still
        changing, so all twelve are unknown, and not dark beyond the front.
        """
        cells = self.line()
        found = settle(view_of(cells), sorted(cells),
                       forced={self.LEVER: LEVER_ON}, rounds=3)
        for x in range(12):
            with self.subTest(x=x):
                state = found.states[(x, 0, 0)]
                self.assertIsInstance(state, Unknown)
                self.assertEqual(state.reasons, (
                    "does not settle in 3 rounds: a clock, or a chain longer "
                    "than that",))
        self.assertEqual(settle(view_of(cells), sorted(cells),
                                forced={self.LEVER: LEVER_ON}).rounds, 9)

    def test_a_powered_rail_is_a_sink_of_unreached(self):
        cells = self.line()
        within, beyond = (8, 0, 0), (9, 0, 0)
        self.assertEqual(unreached(view_of(cells), [("boost", [self.LEVER], [within])],
                                   cells=sorted(cells)), [])
        found = unreached(view_of(cells), [("boost", [self.LEVER], [beyond])],
                          cells=sorted(cells))
        self.assertEqual([(each.kind, each.cell) for each in found],
                         [("unreached", beyond)])
        # A plain rail is no load: named, never judged.
        cells[(0, 0, 0)] = plain_rail()
        found = unreached(view_of(cells), [("rail", [self.LEVER], [O])],
                          cells=sorted(cells))
        self.assertEqual([(each.kind, each.cell) for each in found],
                         [("unjudged", O)])
        self.assertIn("no reading for a rail in this phase", found[0].reason)

    def test_an_activator_line_beside_a_powered_line_lights_alone(self):
        cells = self.line()
        for x in range(2, 12):
            cells[(x, 0, 0)] = powered_rail(block="activator_rail")
        found = settle(view_of(cells), sorted(cells),
                       forced={self.LEVER: LEVER_ON})
        lit = [x for x in range(12)
               if found.states[(x, 0, 0)].properties["powered"] == "true"]
        self.assertEqual(lit, [0, 1])


if __name__ == "__main__":
    unittest.main()
