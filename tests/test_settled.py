"""``survey.settled``: whether a plan's water is at rest.

Held to hand vectors drawn from the later track's twelfth group (its
DESIGN.md, sections 3 W1 and 4): the stream's unit of eight cells, laid
streams of one to five units and the stream's twin, the bubble lift's head
and its magma twin, each as the game settled it in that group's
development runs, every one at rest; and the mutations it names -- a flow
one level too strong or too weak, a source over soul sand, a column over
stone, a column of the wrong drag -- each named with what the game makes
of it. A chunk that cannot be read is never at rest. The two bubble tags
are copies, held to the vendored ones as ``_FARM_FOOTING`` is.

Every layout is laid in local ``(across, up, out)`` cells, designed facing
south, its ``(0, 0, 0)`` on the stone floor of a flat world; nothing is
written to the world, the plan is handed to ``settled`` as an overlay.
"""

from __future__ import annotations

import importlib
import os
import shutil
import sys
import tempfile
import unittest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

import fixtures  # noqa: E402
from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft.survey import Unsettled, contained, settled  # noqa: E402
from heaton_voxel.nbt import TagInt  # noqa: E402
from heaton_voxel.world import OVERWORLD, MinecraftSave  # noqa: E402
from tests.test_world import make_save  # noqa: E402

#: The module, not the function ``craft`` exports under its name.
survey = importlib.import_module("heaton_voxel.craft.survey")

GLASS = "minecraft:glass"
STONE = "minecraft:stone"
HOPPER = "minecraft:hopper[facing=south]"
CHEST = "minecraft:chest[facing=north]"
AIR = "minecraft:air"
SOUL_SAND = "minecraft:soul_sand"
MAGMA = "minecraft:magma_block"
SILL = ("minecraft:iron_trapdoor[facing=north,half=bottom,open=false,"
        "powered=false,waterlogged=false]")
SOURCE = "minecraft:water[level=0]"


def water(level: int) -> str:
    return f"minecraft:water[level={level}]"


def column(drag: bool) -> str:
    return f"minecraft:bubble_column[drag={'true' if drag else 'false'}]"


def stream(count: int, casing: str = STONE) -> dict:
    """``ItemStream(count)`` as laid: a hopper under a one-cell well, each
    row seven flows (levels 1 to 7) over a bed of casing, the next row's
    fall at each row's head, and one source under a lid at the top."""
    cells = {(0, 0, 0): HOPPER, (0, 0, 1): CHEST,
             (-1, 1, 0): GLASS, (-1, 2, 0): GLASS}
    wet = {}
    for r in range(count):
        wet[(7 * r, 1 + r, 0)] = water(8)
        for level in range(1, 8):
            wet[(7 * r + 7 - level, 2 + r, 0)] = water(level)
        for across in range(7 * r + 1, 7 * r + 8):
            cells[(across, 1 + r, 0)] = casing
        cells[(7 * r - 1, 2 + r, -1)] = GLASS
        cells[(7 * r - 1, 2 + r, 1)] = GLASS
    top = 7 * count
    wet[(top, 1 + count, 0)] = SOURCE
    cells[(top + 1, 1 + count, 0)] = GLASS
    cells[(top, 2 + count, 0)] = GLASS
    for a, u, o in wet:
        cells[(a, u, o - 1)] = GLASS
        cells[(a, u, o + 1)] = GLASS
    cells.update(wet)
    return cells


def stream_twin() -> dict:
    """The stream's twin, one unit: its source over the well, the levels
    running back up the row from it, so nothing reaches the hopper."""
    cells = {(0, 0, 0): HOPPER, (0, 0, 1): CHEST,
             (-1, 1, 0): GLASS, (-1, 2, 0): GLASS,
             (0, 3, 0): GLASS, (8, 2, 0): GLASS}
    wet = {(0, 1, 0): water(8), (0, 2, 0): SOURCE}
    for level in range(1, 8):
        wet[(level, 2, 0)] = water(level)
    for across in range(1, 8):
        cells[(across, 1, 0)] = STONE
    for a, u, o in wet:
        cells[(a, u, o - 1)] = GLASS
        cells[(a, u, o + 1)] = GLASS
    cells.update(wet)
    return cells


def lift(rise: int, twin: bool = False) -> dict:
    """``BubbleLift(rise)`` as laid, or its twin on magma: the floor block,
    its glass pedestal, a shaft of ``rise`` columns in glass with the sill
    in the foot's north wall and the hopper beside the top, and the head
    row -- a source, one flow of level 1, a dry cell over the hopper --
    under a glass ceiling."""
    cells = {(0, 0, 0): MAGMA if twin else SOUL_SAND}
    for side in ((-1, 0, 0), (1, 0, 0), (0, 0, -1), (0, 0, 1)):
        cells[side] = GLASS
    for up in range(1, rise + 1):
        cells[(0, up, 0)] = column(twin)
        for a, o in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            cells[(a, up, o)] = GLASS
    cells[(0, 1, -1)] = SILL
    cells[(1, rise, 0)] = HOPPER
    cells[(1, rise, 1)] = CHEST
    head = rise + 1
    cells[(-1, head, 0)] = SOURCE
    cells[(0, head, 0)] = water(1)
    cells[(1, head, 0)] = AIR
    cells[(-2, head, 0)] = GLASS
    cells[(2, head, 0)] = GLASS
    for across in (-1, 0, 1):
        cells[(across, head, -1)] = GLASS
        cells[(across, head, 1)] = GLASS
        cells[(across, head + 1, 0)] = GLASS
    return cells


#: The floor's top is y=61; a layout's (0, 0, 0) is the cell over it.
FLOOR = 61


def placed(cells: dict, origin=(4, FLOOR + 1, 8)) -> dict:
    x0, y0, z0 = origin
    return {(x0 + a, y0 + u, z0 + o): state
            for (a, u, o), state in cells.items()}


def flat_world(test, chunks=((0, 0), (1, 0), (2, 0))):
    """Stone from y=50 to the floor at y=61 over ``chunks``, air above,
    every chunk finished."""
    directory = tempfile.mkdtemp(prefix="settled-")
    test.addCleanup(shutil.rmtree, directory, ignore_errors=True)
    make_save(directory, list(chunks))
    save = MinecraftSave.load(directory)
    xs = [x for x, _ in chunks]
    zs = [z for _, z in chunks]
    save.fill((min(xs) * 16, 50, min(zs) * 16),
              (max(xs) * 16 + 15, FLOOR, max(zs) * 16 + 15), STONE)
    return save


def at(cells: dict, origin=(4, FLOOR + 1, 8)):
    """World cell of a local one."""
    return lambda a, u, o: (origin[0] + a, origin[1] + u, origin[2] + o)


class _World(unittest.TestCase):

    def setUp(self):
        self.save = flat_world(self)

    def found(self, cells, origin=(4, FLOOR + 1, 8)):
        return settled(self.save, placed(cells, origin))

    def becomes(self, cells, origin=(4, FLOOR + 1, 8)):
        return {u.cell: (str(u.becomes) if u.becomes is not None else None)
                for u in self.found(cells, origin)}


class AtRestTests(_World):
    """What the game settled and left so: every one at rest."""

    def test_the_units_eight_cells(self):
        cells = stream(1)
        wet = {cell for cell, state in cells.items()
               if state.startswith("minecraft:water") and state != SOURCE}
        self.assertEqual(sorted(wet),
                         sorted([(0, 1, 0)] + [(a, 2, 0) for a in range(7)]))
        self.assertEqual(self.found(cells), [])

    def test_laid_streams_of_one_to_five_units(self):
        for count in range(1, 6):
            with self.subTest(count=count):
                cells = stream(count)
                self.assertEqual(
                    sum(1 for s in cells.values()
                        if s.startswith("minecraft:water")), 8 * count + 1)
                self.assertEqual(self.found(cells), [])
                self.assertEqual(
                    contained(self.save, placed(cells)).leaks, [])

    def test_the_streams_twin(self):
        self.assertEqual(self.found(stream_twin()), [])

    def test_both_lift_heads(self):
        for rise in (3, 4, 5):
            with self.subTest(rise=rise):
                self.assertEqual(self.found(lift(rise)), [])
        self.assertEqual(self.found(lift(3, twin=True)), [])

    def test_falling_water_at_any_level_past_eight_is_falling_water(self):
        """``LiquidBlock.getFluidState`` reads ``min(level, 8)``: a well
        written at level 9 is the same water as one at level 8."""
        cells = stream(1)
        cells[(0, 1, 0)] = water(9)
        self.assertEqual(self.found(cells), [])

    def test_the_worlds_own_water_is_not_judged(self):
        """A stale flow the world holds beside the plan is the world's: the
        plan's water is what is asked."""
        self.assertTrue(self.save.set_block(40, FLOOR + 1, 2, water(3)))
        cells = {(0, 0, 0): GLASS}
        self.assertEqual(settled(self.save, placed(cells, (39, FLOOR + 1, 2))),
                         [])

    def test_a_waterlogged_block_is_not_asked(self):
        cells = {(0, 0, 0): "minecraft:oak_stairs[waterlogged=true]",
                 (1, 0, 0): MAGMA}
        cells[(1, 1, 0)] = "minecraft:oak_slab[waterlogged=true]"
        self.assertEqual(self.found(cells), [])


class FlowTests(_World):

    def test_a_flow_one_level_too_strong_names_both_cells(self):
        cells = stream(1)
        self.assertEqual(cells[(2, 2, 0)], water(5))
        cells[(2, 2, 0)] = water(3)
        p = at(cells)
        self.assertEqual(self.becomes(cells), {
            p(2, 2, 0): water(5),
            p(1, 2, 0): water(4),
        })

    def test_a_flow_one_level_too_weak_names_both_cells(self):
        cells = stream(1)
        self.assertEqual(cells[(4, 2, 0)], water(3))
        cells[(4, 2, 0)] = water(5)
        p = at(cells)
        self.assertEqual(self.becomes(cells), {
            p(4, 2, 0): water(3),
            p(3, 2, 0): water(6),
        })

    def test_a_flow_with_nothing_feeding_it_becomes_air(self):
        cells = {(0, 0, 0): water(1)}
        (only,) = self.found(cells)
        self.assertEqual(only.becomes, BlockState("minecraft:air"))
        self.assertIn("getNewLiquid", only.reason)

    def test_a_flow_where_water_falls_becomes_falling_water(self):
        # FlowingFluid.getLegacyLevel writes falling water at level 8: a
        # source in a well would be infinite water nobody laid. The well
        # under the row's last flow, written as a flow of any level 1 to 7,
        # is the one cell named, and what it becomes is ``_water_of`` of
        # falling water -- the one case that holds that answer.
        for level in range(1, 8):
            with self.subTest(level=level):
                cells = stream(1)
                self.assertEqual(cells[(0, 2, 0)], water(7))
                cells[(0, 1, 0)] = water(level)
                p = at(cells)
                found = self.found(cells)
                self.assertEqual(self.becomes(cells), {p(0, 1, 0): water(8)})
                (only,) = found
                self.assertEqual(only.becomes,
                                 BlockState("minecraft:water", {"level": "8"}))
                self.assertIn("level=8", only.reason)
                self.assertIn("falling water", only.reason)
                self.assertIn(f"a flow of amount {8 - level}", only.reason)

    def test_a_well_with_nothing_over_it_stops_falling(self):
        cells = stream(1)
        cells[(0, 2, 0)] = GLASS
        p = at(cells)
        self.assertEqual(self.becomes(cells)[p(0, 1, 0)], AIR)

    def test_an_unsettled_cell_carries_the_plans_block(self):
        cells = stream(1)
        cells[(2, 2, 0)] = water(3)
        laid = placed(cells)
        found = self.found(cells)
        self.assertEqual(len(found), 2)
        for u in found:
            self.assertIsInstance(u, Unsettled)
            self.assertEqual(str(u.block), laid[u.cell])


class BubbleTests(_World):

    def test_a_source_over_soul_sand_becomes_a_rising_column(self):
        cells = lift(3)
        cells[(0, 1, 0)] = SOURCE
        p = at(cells)
        # The column over it, over a source and no column, goes with it.
        self.assertEqual(self.becomes(cells), {
            p(0, 1, 0): column(False),
            p(0, 2, 0): SOURCE,
        })

    def test_a_source_over_magma_becomes_a_dragging_column(self):
        cells = {(0, 0, 0): MAGMA, (0, 1, 0): SOURCE}
        p = at(cells)
        self.assertEqual(self.becomes(cells), {p(0, 1, 0): column(True)})

    def test_a_source_over_a_column_becomes_one(self):
        """The head's flow written a source stands over the top column."""
        cells = lift(3)
        cells[(0, 4, 0)] = SOURCE
        p = at(cells)
        self.assertEqual(self.becomes(cells), {p(0, 4, 0): column(False)})

    def test_the_lifts_sources_only_layout_is_unsettled(self):
        cells = lift(3)
        for up in (1, 2, 3):
            cells[(0, up, 0)] = SOURCE
        cells[(0, 4, 0)] = AIR
        p = at(cells)
        self.assertEqual(self.becomes(cells), {p(0, 1, 0): column(False)})

    def test_a_column_over_stone_becomes_a_source(self):
        cells = lift(3)
        cells[(0, 0, 0)] = STONE
        p = at(cells)
        self.assertEqual(self.becomes(cells), {p(0, 1, 0): SOURCE})

    def test_a_column_over_nothing_becomes_a_source(self):
        cells = {(0, 1, 0): column(False)}
        p = at(cells)
        self.assertEqual(self.becomes(cells), {p(0, 1, 0): SOURCE})

    def test_a_column_of_the_wrong_drag_is_named(self):
        cells = lift(3)
        cells[(0, 2, 0)] = column(True)
        p = at(cells)
        self.assertEqual(self.becomes(cells), {
            p(0, 2, 0): column(False),
            p(0, 3, 0): column(True),
        })

    def test_a_rising_column_on_magma_is_named(self):
        cells = lift(3)
        cells[(0, 0, 0)] = MAGMA
        p = at(cells)
        self.assertEqual(self.becomes(cells), {p(0, 1, 0): column(True)})

    def test_a_column_left_at_its_default_drags(self):
        """A column written bare is ``drag=true``, its default, and so wrong
        over soul sand."""
        cells = lift(3)
        cells[(0, 1, 0)] = "minecraft:bubble_column"
        p = at(cells)
        self.assertEqual(self.becomes(cells), {
            p(0, 1, 0): column(False),
            p(0, 2, 0): column(True),
        })

    def test_the_reason_names_the_floor(self):
        cells = lift(3)
        cells[(0, 0, 0)] = STONE
        (only,) = self.found(cells)
        self.assertIn("minecraft:stone", only.reason)
        self.assertIn("BubbleColumnBlock", only.reason)


class TagTests(unittest.TestCase):

    def test_the_two_tag_copies_are_the_vendored_tags(self):
        tags = fixtures.block_tags()
        self.assertEqual(survey._BUBBLES_UP,
                         frozenset(tags["enables_bubble_column_push_up"]))
        self.assertEqual(survey._BUBBLES_DOWN,
                         frozenset(tags["enables_bubble_column_drag_down"]))

    def test_settled_is_listed(self):
        self.assertIn("settled", survey.__all__)
        self.assertIn("Unsettled", survey.__all__)


class UnreadTests(unittest.TestCase):
    """Could not read is never at rest."""

    def world(self, chunks=((0, 0), (1, 0))):
        save = flat_world(self, chunks)
        return save

    def test_an_unreadable_chunk_is_unsettled(self):
        save = self.world()
        save.dimension(OVERWORLD).chunk(1, 0).data["DataVersion"] = TagInt(100)
        inside = (20, FLOOR + 1, 8)
        border = (15, FLOOR + 1, 8)
        found = settled(save, {inside: water(1), border: water(1),
                               (5, FLOOR + 1, 8): water(1)})
        by_cell = {u.cell: u for u in found}
        for cell in (inside, border):
            with self.subTest(cell=cell):
                self.assertIn(cell, by_cell)
                self.assertIsNone(by_cell[cell].becomes)
                self.assertIn("unreadable", by_cell[cell].reason)
        # The cell whose neighborhood reads is judged as any other.
        self.assertEqual(by_cell[(5, FLOOR + 1, 8)].becomes,
                         BlockState("minecraft:air"))

    def test_an_unreadable_chunk_under_a_column_is_unsettled(self):
        save = self.world()
        save.dimension(OVERWORLD).chunk(1, 0).data["DataVersion"] = TagInt(100)
        (only,) = settled(save, {(20, FLOOR + 1, 8): column(False)})
        self.assertIsNone(only.becomes)

    def test_an_ungenerated_chunk_is_unsettled(self):
        save = self.world(((0, 0),))
        border = (15, FLOOR + 1, 8)
        outside = (16, FLOOR + 1, 8)
        found = {u.cell: u for u in settled(
            save, {border: SOURCE, outside: column(False)})}
        self.assertEqual(sorted(found), [border, outside])
        for u in found.values():
            self.assertIsNone(u.becomes)
            self.assertIn("never generated", u.reason)

    def test_a_settled_stream_beside_an_unread_chunk_is_unsettled(self):
        """The stream of one unit, at rest in the open, laid so that its
        source's back wall stands in a chunk never generated: the source is
        unsettled, every other cell judged and at rest."""
        save = self.world(((0, 0),))
        cells = stream(1)
        found = settled(save, placed(cells, (8, FLOOR + 1, 8)))
        self.assertEqual([u.cell for u in found], [(15, FLOOR + 3, 8)])
        self.assertIsNone(found[0].becomes)

if __name__ == "__main__":
    unittest.main()
