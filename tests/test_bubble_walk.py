"""The walk rises in a bubble column that pushes up (the later track's
thirteenth group, W1).

A body in a column over soul sand is carried up and nothing sinks there
(``BubbleColumnBlock.entityInside``), and the column's water drowns nothing
(``LivingEntity.baseTick``), so :class:`StepSpace` gives a walker whose feet
are in such a column, under another cell of it, a row up -- never a jump,
whatever it stands on -- and no row down. A column over magma drags, and is
read as it always was: a fall onto its floor.

Every scene here is a handful of blocks in a world of air, built by hand,
so nothing is read from a save and the game is never started.
"""

import unittest

from heaton_voxel.blocks import BlockState
from heaton_voxel.craft.survey import StepSpace, reachable

UP = "minecraft:bubble_column[drag=false]"
DOWN = "minecraft:bubble_column[drag=true]"
STONE = "minecraft:stone"
GLASS = "minecraft:glass"
SOUL = "minecraft:soul_sand"
MAGMA = "minecraft:magma_block"


def _state(text):
    name, _, rest = text.partition("[")
    properties = dict(item.split("=", 1) for item in rest.rstrip("]").split(",")
                      if item)
    return BlockState(name, properties)


class _World:
    """A save of air but for the cells it is given, which it answers as the
    save's own blocks, so the walk reads them as it reads a world's."""

    def __init__(self, cells=None):
        self.cells = {cell: _state(text) for cell, text in (cells or {}).items()}

    def get_block(self, x, y, z, dimension=None):
        return self.cells.get((x, y, z))


def shaft(rise, *, floor=SOUL, column=UP, ceiling=False):
    """A shaft at x = z = 0: ``floor`` at y = 0, ``rise`` cells of ``column``
    over it, walled in glass on the north and south and on the west above
    the doorway at its foot, the ground of stone west of it, and a landing
    east of its head -- a pillar of stone at x = 1 whose top cell is at
    ``rise - 1``, so you stand on it with your feet level with the column's
    top cell -- walled in glass but toward the shaft, so nothing falls off
    it. ``ceiling`` lays glass over the column's top cell."""
    top = rise + 1                                # the walls' last row
    cells = {}
    for x in range(-3, 1):
        for z in range(-2, 3):
            cells[(x, 0, z)] = STONE
    cells[(0, 0, 0)] = floor
    for y in range(1, rise + 1):
        cells[(0, y, 0)] = column
    for y in range(1, top + 1):
        cells[(0, y, 1)] = GLASS
        cells[(0, y, -1)] = GLASS
    for y in range(3, top + 1):
        cells[(-1, y, 0)] = GLASS
    for y in range(1, rise):
        cells[(1, y, 0)] = STONE                  # the landing's pillar
    for y in (rise, rise + 1):
        cells[(2, y, 0)] = GLASS
        cells[(1, y, 1)] = GLASS
        cells[(1, y, -1)] = GLASS
    if ceiling:
        cells[(0, rise + 1, 0)] = GLASS
    return cells


def box(rise):
    return (-3, 0, -2), (3, rise + 4, 2)


FOOT = (0, 0, 0)            # the block under the column


def head(rise):
    """The cell carried to last: the feet in the column's top cell."""
    return (0, rise - 1, 0)


def landing(rise):
    return (1, rise - 1, 0)


def space(cells, *, overlay=False):
    if overlay:
        return StepSpace(_World(), overlay=cells)
    return StepSpace(_World(cells))


def walk(cells, start, rise, *, overlay=False):
    return reachable(space(cells, overlay=overlay), start, *box(rise),
                     allow_jump=False)


class UpShaftTests(unittest.TestCase):
    RISES = (3, 8, 32)

    def test_a_walk_from_the_block_under_the_column_reaches_its_head(self):
        for rise in self.RISES:
            for overlay in (False, True):
                with self.subTest(rise=rise, overlay=overlay):
                    reached = walk(shaft(rise), FOOT, rise,
                                   overlay=overlay).reached
                    self.assertIn(head(rise), reached)
                    self.assertIn(landing(rise), reached)
                    for y in range(rise):
                        self.assertIn((0, y, 0), reached,
                                      "every row of the shaft on the way up")

    def test_the_way_up_is_never_a_jump(self):
        for rise in self.RISES:
            with self.subTest(rise=rise):
                result = walk(shaft(rise), (-2, 0, 0), rise)
                self.assertIn(landing(rise), result.reached)
                self.assertFalse(result.jumped)

    def test_a_walk_from_the_head_does_not_reach_the_foot(self):
        for rise in self.RISES:
            with self.subTest(rise=rise):
                result = walk(shaft(rise), landing(rise), rise)
                self.assertIn(head(rise), result.reached,
                              "the step back into the shaft is caught")
                self.assertNotIn(FOOT, result.reached)
                self.assertNotIn((-2, 0, 0), result.reached)
                self.assertEqual({c for c in result.reached if c[0] == 0},
                                 {head(rise)})

    def test_so_the_landing_is_stranded_from_the_foot(self):
        """One shaft up and none down is a one-way trip, and the round trip
        says so."""
        for rise in self.RISES:
            with self.subTest(rise=rise):
                result = walk(shaft(rise), FOOT, rise)
                self.assertIn(landing(rise), result.stranded)
                self.assertNotIn((-2, 0, 0), result.stranded)

    def test_a_step_into_the_top_of_the_shaft_is_caught_there(self):
        for rise in self.RISES:
            with self.subTest(rise=rise):
                moves = [cell for cell, _ in space(shaft(rise)).steps(
                    landing(rise), box(rise))]
                self.assertIn(head(rise), moves)
                self.assertNotIn(FOOT, moves, "no fall to its foot")

    def test_the_row_up_is_keyed_on_the_feet_whatever_is_stood_on(self):
        """The foot is soul sand, a solid block, and still carries you."""
        steps = list(space(shaft(3)).steps(FOOT, box(3)))
        self.assertIn(((0, 1, 0), False), steps)

    def test_there_is_no_row_down(self):
        for rise in self.RISES:
            with self.subTest(rise=rise):
                for y in range(1, rise):
                    moves = [cell for cell, _ in space(shaft(rise)).steps(
                        (0, y, 0), box(rise))]
                    self.assertNotIn((0, y - 1, 0), moves)

    def test_an_open_top_carries_you_to_its_top_cell_and_no_further(self):
        """The column's top cell has air over it: the feet reach it, and the
        air over it carries nobody."""
        for rise in self.RISES:
            with self.subTest(rise=rise):
                cells = shaft(rise)
                moves = [cell for cell, _ in space(cells).steps(
                    head(rise), box(rise))]
                self.assertNotIn((0, rise, 0), moves)
                reached = walk(cells, FOOT, rise).reached
                self.assertEqual(max(y for x, y, z in reached if x == 0),
                                 rise - 1)

    def test_a_ceiling_over_the_top_cell_stops_the_ride_a_row_short(self):
        """Head room is asked of the two cells over the footing, as for any
        footing: under glass the last row the feet reach is the one under
        the column's top, and the landing is a jump."""
        rise = 8
        result = walk(shaft(rise, ceiling=True), FOOT, rise)
        self.assertIn((0, rise - 2, 0), result.reached)
        self.assertNotIn(head(rise), result.reached)
        self.assertNotIn(landing(rise), result.reached)

    def test_a_column_one_cell_high_yields_no_row_up(self):
        cells = shaft(1)
        steps = [cell for cell, _ in space(cells).steps(FOOT, box(1))]
        self.assertNotIn((0, 1, 0), steps)
        self.assertNotIn((0, 1, 0), walk(cells, FOOT, 1).reached)

    def test_the_top_cell_alone_is_no_footing(self):
        """A rising cell is a footing only under another: the column's top
        cell, with air over it, holds nobody, and the cell under it does."""
        for rise in self.RISES:
            with self.subTest(rise=rise):
                here = space(shaft(rise))
                self.assertIsNone(here.stand_top(0, rise, 0))
                self.assertEqual(here.stand_top(0, rise - 1, 0), rise)

    def test_a_fall_into_an_open_top_lands_a_row_under_its_top_cell(self):
        """From a ledge over the landing, a step west over the column falls
        through its top cell and is caught by the one under it."""
        for rise in self.RISES:
            with self.subTest(rise=rise):
                cells = shaft(rise)
                ledge = (1, rise + 1, 0)
                cells[ledge] = STONE
                moves = [cell for cell, _ in space(cells).steps(
                    ledge, box(rise))]
                self.assertIn(head(rise), moves)
                self.assertNotIn((0, rise, 0), moves)

    def test_one_column_cell_under_a_ladder_yields_no_row_up(self):
        """The row up asks the cell over the feet to rise too, so a single
        column cell under a ladder is a column one cell high: no row up
        from the soul sand under it."""
        ladder = "minecraft:ladder[facing=north]"
        cells = {FOOT: SOUL, (0, 1, 0): UP, (0, 2, 0): ladder,
                 (0, 3, 0): ladder}
        for y in (1, 2, 3):
            cells[(0, y, 1)] = GLASS
        moves = [cell for cell, _ in space(cells).steps(FOOT, box(3))]
        self.assertNotIn((0, 1, 0), moves)

    def test_a_column_named_without_its_drag_is_the_games_default(self):
        """An omitted ``drag`` is ``true``: a column that drags."""
        bare = shaft(8, column="minecraft:bubble_column")
        self.assertNotIn(head(8), walk(bare, FOOT, 8).reached)
        self.assertFalse(space(bare).rises(0, 3, 0))
        self.assertTrue(space(shaft(8)).rises(0, 3, 0))


class DragShaftTests(unittest.TestCase):
    """A column over magma drags, and stays a fall onto its floor."""

    def drag(self, rise):
        return shaft(rise, floor=MAGMA, column=DOWN)

    def as_air(self, rise):
        cells = self.drag(rise)
        for y in range(1, rise + 1):
            del cells[(0, y, 0)]
        return cells

    def test_it_reads_as_the_same_shaft_of_air_does(self):
        for rise in (3, 8, 32):
            for start in (FOOT, landing(rise), (-2, 0, 0)):
                with self.subTest(rise=rise, start=start):
                    drag = walk(self.drag(rise), start, rise)
                    air = walk(self.as_air(rise), start, rise)
                    self.assertEqual(drag.reached, air.reached)
                    self.assertEqual(drag.stranded, air.stranded)

    def test_a_step_into_its_top_falls_to_its_floor(self):
        moves = [cell for cell, _ in space(self.drag(8)).steps(
            landing(8), box(8))]
        self.assertIn(FOOT, moves)
        self.assertNotIn(head(8), moves)

    def test_nothing_carries_you_up_it(self):
        reached = walk(self.drag(8), FOOT, 8).reached
        self.assertNotIn(landing(8), reached)
        self.assertEqual({c for c in reached if c[0] == c[2] == 0}, {FOOT})

    def test_a_drag_column_beside_an_up_shaft_is_still_a_fall(self):
        """The two side by side, as an elevator stands them: one up, one
        down, the landing between their heads."""
        rise = 8
        cells = shaft(rise)
        for x in (3, 4):                          # ground east of them
            for z in range(-2, 3):
                cells[(x, 0, z)] = STONE
        for x in (1, 2):                          # and the ground between
            for z in range(-2, 3):
                cells.setdefault((x, 0, z), STONE)
        cells[(2, 0, 0)] = MAGMA
        for y in range(1, rise + 2):
            cells.pop((2, y, 0), None)            # the landing opens east
            cells[(2, y, 1)] = GLASS
            cells[(2, y, -1)] = GLASS
            if y >= 3:
                cells[(3, y, 0)] = GLASS          # a doorway at its foot
        for y in range(1, rise + 1):
            cells[(2, y, 0)] = DOWN
        here = StepSpace(_World(cells))
        self.assertTrue(here.rises(0, 3, 0))
        self.assertFalse(here.rises(2, 3, 0))
        result = reachable(here, FOOT, (-3, 0, -2), (4, rise + 4, 2),
                           allow_jump=False)
        self.assertIn(landing(rise), result.reached)
        self.assertIn((2, 0, 0), result.reached, "down the drag shaft")
        self.assertNotIn((2, rise - 1, 0), result.reached)
        self.assertEqual({c for c in result.reached if c[0] == 2 and c[2] == 0},
                         {(2, 0, 0)})
        self.assertFalse(result.stranded,
                         "up one shaft and down the other is a round trip")

if __name__ == "__main__":
    unittest.main()
