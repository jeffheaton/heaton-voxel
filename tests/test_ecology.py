"""Group 14's segment S3: ``ecology.lava_faults``, the box rule for a
``Part.lava`` source, and ``ecology.unwalled``, the circuit's own walls.

Each line of the rule is held on a hand view, a plan alone over air
(``PlanView.of``): a source walled in stone on its four sides and under
it, glass over it, has no fault; a side or the cell under it that lava
runs into is one, a slab beside it -- a container, which takes water
alone -- none; water over, beside or under it is one; a block lava lights
beside an air cell its random tick can reach -- one up within one across,
two up within two, the conservative walk -- is one, named once however
many such cells it stands beside, and one out of that reach is none; a
block lava lights beside the lava at its own level with air over it is
one, and with glass over it none; soul soil under it with blue ice over
it or beside it is one, either alone none; a cell that cannot be read is
one. Reads
only; nothing here starts the game.
"""

from __future__ import annotations

import os
import sys
import unittest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.build.machines import ecology  # noqa: E402
from heaton_voxel.craft.build.machines.ecology import (  # noqa: E402
    lava_faults,
    unwalled,
)

LAVA = BlockState("minecraft:lava", {"level": "0"})
FLOWING_LAVA = BlockState("minecraft:lava", {"level": "3"})
STONE = BlockState("minecraft:stone")
GLASS = BlockState("minecraft:glass")
PLANKS = BlockState("minecraft:oak_planks")
WOOL = BlockState("minecraft:white_wool")
WATER = BlockState("minecraft:water", {"level": "0"})
SLAB = BlockState("minecraft:smooth_stone_slab",
                  {"type": "bottom", "waterlogged": "false"})
AIR = BlockState("minecraft:air")

#: Where the lava stands in every hand view.
AT = (10, 70, 10)


def plus(step) -> tuple:
    return (AT[0] + step[0], AT[1] + step[1], AT[2] + step[2])


def box(**changes) -> dict:
    """The lava at :data:`AT`, stone on its four sides and under it, glass
    over it; each of ``changes`` -- ``{name: (step, state)}`` -- laid over
    that, a state of None taking the cell out of the plan."""
    cells = {AT: LAVA}
    for step in ((0, 0, -1), (0, 0, 1), (-1, 0, 0), (1, 0, 0), (0, -1, 0)):
        cells[plus(step)] = STONE
    cells[plus((0, 1, 0))] = GLASS
    for step, state in changes.values():
        if state is None:
            cells.pop(plus(step), None)
        else:
            cells[plus(step)] = state
    return cells


def faults_of(cells, **given) -> list:
    return lava_faults(PlanView.of(cells, **given), [AT])


class ClosedTests(unittest.TestCase):
    def test_a_walled_source_has_no_fault(self):
        self.assertEqual(faults_of(box()), [])

    def test_each_open_side_and_under_it_is_named(self):
        for name, step, words in (
                ("north", (0, 0, -1), "open on its north side"),
                ("south", (0, 0, 1), "open on its south side"),
                ("west", (-1, 0, 0), "open on its west side"),
                ("east", (1, 0, 0), "open on its east side"),
                ("under", (0, -1, 0), "open under it")):
            with self.subTest(side=name):
                faults = faults_of(box(side=(step, AIR)))
                self.assertEqual(len(faults), 1, faults)
                self.assertEqual(
                    faults[0],
                    f"the lava at {AT} is {words}: minecraft:air at "
                    f"{plus(step)} is a cell lava runs into -- wall it in "
                    f"with a block lava cannot enter")

    def test_flowing_lava_beside_it_is_open_and_a_slab_is_not(self):
        self.assertIn("is open on its east side",
                      faults_of(box(side=((1, 0, 0), FLOWING_LAVA)))[0])
        self.assertEqual(faults_of(box(side=((1, 0, 0), SLAB))), [])

    def test_open_over_it_is_no_fault(self):
        """Lava does not run up: over it is asked only for water and for
        what fire may take."""
        self.assertEqual(faults_of(box(over=((0, 1, 0), AIR))), [])

    def test_a_lava_source_beside_it_is_no_open_side(self):
        """Lava meets a lava source as itself: a source beside it is no
        cell it runs into."""
        self.assertEqual(faults_of(box(side=((1, 0, 0), LAVA))), [])
        self.assertEqual(unwalled(box(side=((1, 0, 0), LAVA)), AT), [])

    def test_faults_come_in_side_order(self):
        faults = faults_of(box(a=((0, -1, 0), AIR), b=((0, 0, -1), AIR)))
        self.assertEqual([f.split(":")[0] for f in faults],
                         [f"the lava at {AT} is open on its north side",
                          f"the lava at {AT} is open under it"])


class WaterTests(unittest.TestCase):
    def test_water_over_it_is_named(self):
        faults = faults_of(box(over=((0, 1, 0), WATER)))
        self.assertEqual(faults, [
            f"the lava at {AT} has water over it, minecraft:water[level=0] "
            f"at {plus((0, 1, 0))}, which turns it to obsidian or "
            f"cobblestone where they meet (LiquidBlock.shouldSpreadLiquid)"])

    def test_water_beside_and_under_it_is_named_too(self):
        faults = faults_of(box(side=((0, 0, 1), WATER)))
        self.assertIn(f"the lava at {AT} has water on its south side", "\n"
                      .join(faults))
        # Water is a cell lava runs into as well, so the side is open.
        self.assertIn("is open on its south side", faults[0])
        faults = faults_of(box(under=((0, -1, 0), WATER)))
        self.assertIn(f"the lava at {AT} has water under it", "\n"
                      .join(faults))

    def test_a_waterlogged_slab_beside_it_holds_water(self):
        wet = BlockState("minecraft:smooth_stone_slab",
                         {"type": "bottom", "waterlogged": "true"})
        faults = faults_of(box(side=((1, 0, 0), wet)))
        self.assertEqual(len(faults), 1, faults)
        self.assertIn("has water on its east side", faults[0])


SOUL_SOIL = BlockState("minecraft:soul_soil")
BLUE_ICE = BlockState("minecraft:blue_ice")


class BasaltTests(unittest.TestCase):
    """Soul soil under the lava and blue ice over it or on one of its
    four sides turn it to basalt (``LiquidBlock.shouldSpreadLiquid``)."""

    def test_soul_soil_under_and_blue_ice_beside_or_over_is_named(self):
        for name, step, where in (
                ("over", (0, 1, 0), "over it"),
                ("north", (0, 0, -1), "on its north side"),
                ("south", (0, 0, 1), "on its south side"),
                ("west", (-1, 0, 0), "on its west side"),
                ("east", (1, 0, 0), "on its east side")):
            with self.subTest(side=name):
                faults = faults_of(box(soil=((0, -1, 0), SOUL_SOIL),
                                       ice=(step, BLUE_ICE)))
                self.assertEqual(faults, [
                    f"the lava at {AT} stands on minecraft:soul_soil with "
                    f"minecraft:blue_ice {where}, at {plus(step)}, which "
                    f"turns it to basalt (LiquidBlock.shouldSpreadLiquid)"])

    def test_either_alone_passes(self):
        self.assertEqual(faults_of(box(soil=((0, -1, 0), SOUL_SOIL))), [])
        self.assertEqual(faults_of(box(ice=((1, 0, 0), BLUE_ICE))), [])
        self.assertEqual(faults_of(box(ice=((0, 1, 0), BLUE_ICE))), [])

    def test_blue_ice_out_of_the_cells_it_reads_passes(self):
        """Two over, or diagonal, is no cell the game reads."""
        for step in ((0, 2, 0), (1, 0, 1), (1, 1, 0)):
            with self.subTest(step=step):
                self.assertEqual(faults_of(box(soil=((0, -1, 0), SOUL_SOIL),
                                               ice=(step, BLUE_ICE))), [])


class FireTests(unittest.TestCase):
    def test_a_plank_in_reach_is_refused(self):
        for step in ((3, 2, 0), (0, 3, 0), (-2, 3, 2), (2, 1, 0),
                     (0, 2, -3)):
            with self.subTest(step=step):
                faults = faults_of(box(plank=(step, PLANKS)))
                self.assertEqual(len(faults), 1, faults)
                self.assertTrue(faults[0].startswith(
                    f"the lava at {AT} can set fire beside "
                    f"minecraft:oak_planks at {plus(step)}: its random tick "
                    f"reaches the air at "), faults[0])
                self.assertIn("(LavaFluid.randomTick)", faults[0])

    def test_a_plank_out_of_reach_passes(self):
        for step in ((0, 4, 0), (4, 1, 0), (3, 3, 0), (4, 2, 0),
                     (3, 0, 3), (0, -2, 0)):
            with self.subTest(step=step):
                self.assertEqual(faults_of(box(plank=(step, PLANKS))), [])

    def test_glass_and_stone_light_nothing(self):
        for state in (GLASS, STONE):
            with self.subTest(state=state):
                self.assertEqual(faults_of(box(near=((2, 2, 0), state))), [])

    def test_a_block_between_is_no_shelter_the_walk_is_conservative(self):
        """Glass over every cell one up would stop the game's walk at its
        first step; the rule takes every cell two up within two as
        reached all the same."""
        roof = {f"g{dx}{dz}": ((dx, 1, dz), GLASS)
                for dx in (-1, 0, 1) for dz in (-1, 0, 1)}
        faults = faults_of(box(plank=((0, 3, 0), PLANKS), **roof))
        self.assertEqual(len(faults), 1, faults)

    def test_one_block_is_named_once(self):
        faults = faults_of(box(wool=((2, 2, 2), WOOL)))
        self.assertEqual(len(faults), 1, faults)
        self.assertIn("minecraft:white_wool at", faults[0])

    def test_beside_it_at_its_level_with_air_over_it(self):
        """The tick's other branch, three tries beside the lava at its own
        level, lights the air over a block lava lights; that air is one
        up within one across, so the walk names it first, once."""
        step = (1, 0, 1)
        faults = faults_of(box(plank=(step, PLANKS)))
        self.assertEqual(faults, [
            f"the lava at {AT} can set fire beside minecraft:oak_planks at "
            f"{plus(step)}: its random tick reaches the air at "
            f"{plus((1, 1, 1))} (LavaFluid.randomTick) -- keep what lava "
            f"lights out of the box three across and three up of it"])
        # Glass over it: nothing the tick reaches is air beside it.
        self.assertEqual(faults_of(box(plank=(step, PLANKS),
                                       roof=((1, 1, 1), GLASS))), [])

    def test_a_plank_as_a_wall_beside_it_is_lit_from_over_it(self):
        """A plank on its east side closes the box and still burns, from
        the air over it its random tick reaches."""
        faults = faults_of(box(side=((1, 0, 0), PLANKS)))
        self.assertEqual(len(faults), 1, faults)
        self.assertIn(f"minecraft:oak_planks at {plus((1, 0, 0))}",
                      faults[0])


class UnreadTests(unittest.TestCase):
    def test_a_cell_that_cannot_be_read_is_a_fault(self):
        cells = box()
        faults = faults_of(cells, elsewhere=None)
        self.assertTrue(faults)
        self.assertTrue(all(f.startswith(f"the lava at {AT}: nothing can be "
                                         f"said of ") for f in faults), faults)
        # Every cell of the box is in the plan: nothing to say.
        whole = dict(cells)
        for dx in range(-3, 4):
            for dz in range(-3, 4):
                for dy in range(-1, 4):
                    whole.setdefault(plus((dx, dy, dz)), AIR)
        self.assertEqual(faults_of(whole, elsewhere=None), [])

    def test_an_open_side_that_cannot_be_read_is_said_so(self):
        cells = box(side=((1, 0, 0), None))
        whole = dict(cells)
        for dx in range(-3, 4):
            for dz in range(-3, 4):
                for dy in range(-1, 4):
                    if (dx, dy, dz) != (1, 0, 0):
                        whole.setdefault(plus((dx, dy, dz)), AIR)
        faults = faults_of(whole, elsewhere=None)
        self.assertEqual(len(faults), 1, faults)
        self.assertTrue(faults[0].startswith(
            f"the lava at {AT}: nothing can be said of {plus((1, 0, 0))}, "
            f"within its box -- "), faults[0])


class ManyTests(unittest.TestCase):
    def test_each_source_its_own_faults_in_cell_order(self):
        other = (AT[0] + 10, AT[1], AT[2])
        cells = box()
        cells[other] = LAVA
        view = PlanView.of(cells)
        faults = lava_faults(view, [other, AT, other])
        self.assertTrue(faults)
        self.assertTrue(all(f.startswith(f"the lava at {other}")
                            for f in faults), faults)
        self.assertEqual(lava_faults(view, []), [])


class UnwalledTests(unittest.TestCase):
    def test_walled_by_its_own_cells(self):
        self.assertEqual(unwalled(box(), AT), [])

    def test_a_side_it_does_not_hold_or_holds_open(self):
        self.assertEqual(unwalled(box(side=((0, -1, 0), None)), AT),
                         [("under", plus((0, -1, 0)), None)])
        self.assertEqual(unwalled(box(side=((1, 0, 0), AIR)), AT),
                         [("east", plus((1, 0, 0)), AIR)])
        self.assertEqual(unwalled(box(side=((1, 0, 0), SLAB)), AT), [])

    def test_exports(self):
        self.assertEqual(ecology.__all__, ["lava_faults", "unwalled"])


if __name__ == "__main__":
    unittest.main()
