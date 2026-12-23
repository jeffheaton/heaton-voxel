"""The later track's thirteenth group, segment S2: the light a farmland crop
needs, the writer's three lines and the stock (DESIGN.md, section 3, W2 to
W4).

``Circuit.needs`` gains ``("light", cell)`` for each crop whose soil is
farmland, a kind of its own and never a daylight detector's ``sky``: the
writer passes it at check 2, judges it at check 5 and again in what
``finish()`` checks of each machine, by the column scan a detector's sky
is judged by, in the crop's own words, and names no detector, no clock and
no clock border of it. A circuit holding a bubble column with an
``entity_in`` port and no items net is told the ride and each chunk border
its water crosses in words of a rider, not an item, and one whose
dispenser holds a water bucket is told the flood below ``run``. In a 26.4.1
stone scene (``tests.machine_scene``), over hand-built circuits; nothing
here starts the game."""

from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft.contents import Stack  # noqa: E402
from heaton_voxel.craft.build.machines import mixin, stock  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    Circuit, Net, Port)
from heaton_voxel.craft.build.machines.parts import Part  # noqa: E402
from tests import test_machine  # noqa: E402

STONE = "minecraft:stone"
GLASS = "minecraft:glass"
FARMLAND = "minecraft:farmland"
SOUL_SAND = "minecraft:soul_sand"
WHEAT = "minecraft:wheat"
WART = "minecraft:nether_wart"

#: Where every circuit here is laid: the floor block under its (0, 0, 0).
AT = (8, 63, 8)

#: The same, three blocks west of the chunk border at x=16.
ACROSS = (13, 63, 8)


def field(count: int = 1, plant: str = WHEAT) -> Circuit:
    """``count`` crops of ``plant`` in a row along x, each on its soil in
    the floor course: farmland for a farmland crop, soul sand for wart."""
    soil = SOUL_SAND if plant == WART else FARMLAND
    parts = []
    for a in range(count):
        parts += [Part.block((a, -1, 0), soil), Part.crop((a, 0, 0), plant)]
    return Circuit(parts, name="field")


def columns(rise: int = 3) -> Circuit:
    """Two bubble columns ``rise`` high on soul sand, two cells apart along
    x, each walled in glass, an ``entity_in`` port at each column's top
    cell facing up and no net: the elevator's ride in its barest form."""
    parts = []
    for x in (0, 2):
        parts.append(Part.block((x, -1, 0), SOUL_SAND))
        parts += [Part.bubbles((x, y, 0)) for y in range(rise)]
    walls = {(x + dx, y, dz) for x in (0, 2) for y in range(rise)
             for dx, dz in ((-1, 0), (1, 0), (0, -1), (0, 1))}
    parts += [Part.block(cell, GLASS) for cell in sorted(walls)]
    ports = [Port("up", (0, rise - 1, 0), "up", "entity_in"),
             Port("down", (2, rise - 1, 0), "up", "entity_in")]
    return Circuit(parts, name="columns", ports=ports)


def caught_columns(rise: int = 3) -> Circuit:
    """:func:`columns` with a hopper on stone at (5, 0, 0) sending south
    into a chest, joined by an items net: an ``entity_in`` port beside an
    items net, which is an item ride."""
    bare = columns(rise)
    parts = list(bare.parts) + [
        Part.block((5, -1, 0), STONE, casing=True),
        Part.block((5, -1, 1), STONE, casing=True),
        Part.hopper((5, 0, 0), into="south"),
        Part.chest((5, 0, 1), front="south")]
    return Circuit(parts, name="caught", ports=list(bare.ports.values()),
                   nets=[Net("catch", ((5, 0, 0),), ((5, 0, 1),),
                             kind="items")])


def flood() -> Circuit:
    """A dispenser on stone holding a water bucket, firing south: what
    WaterHarvestField's dispensers hold."""
    return Circuit(
        [Part.block((0, -1, 0), STONE, casing=True),
         Part.dispenser((0, 0, 0), firing="south",
                        items=(Stack(stock.WATER_BUCKET, 1),))],
        name="flood")


#: How a fault of the crop's light opens, at the world cell of a crop laid
#: at :data:`AT`.
CROP_LIGHT = ("the crop at (8, 64, 8) needs light, raw brightness 8 at its "
              "own cell (CropBlock.canSurvive), which this writer gives it "
              "only by open sky")

#: How the same fault goes on where a block stands over the crop.
UNDER_ROOF = ("every cell over the crop to the world's top must be empty -- "
              "stricter than the game, which keeps a crop under glass, and "
              "one a lamp lights to 8, which this rule does not lay")


class NeedsTests(unittest.TestCase):
    """``Circuit.needs``: a farmland crop's light, and nothing of wart."""

    def test_a_wheat_crop_needs_light_at_its_own_cell(self):
        made = field()
        self.assertEqual(made.needs, (("light", (0, 0, 0)),))
        self.assertEqual(made.at(*AT).world_needs(),
                         (("light", (8, 64, 8)),))

    def test_every_farmland_crop_needs_light_and_wart_none(self):
        for plant in ("minecraft:carrots", "minecraft:potatoes",
                      "minecraft:beetroots"):
            with self.subTest(plant=plant):
                self.assertEqual(field(2, plant).needs,
                                 (("light", (0, 0, 0)),
                                  ("light", (1, 0, 0))))
        self.assertEqual(field(2, WART).needs, ())

    def test_a_light_need_is_no_sky_need(self):
        need, = field().needs
        self.assertTrue(mixin._light_need(need))
        self.assertFalse(mixin._sky_need(need))
        self.assertFalse(mixin._fall_need(need))


class LightWriterTests(test_machine.WriterCase):
    """The writer over a farmland crop: written under open sky, refused at
    check 5 under a roof in the crop's words, and named by ``finish()``
    once a roof is set over it; no detector, clock or clock border said."""

    def write(self, b, circuit=None, *, at=AT, **options):
        options.setdefault("proof", "static")
        options.setdefault("dig", True)
        return b.machine((circuit or field()).at(*at), walk=False,
                         **options)

    def test_under_open_sky_it_is_written(self):
        directory, save, b = self.session()
        result = self.write(b)
        self.assertGreater(result.written, 0)
        self.assertEqual(str(save.get_block(8, 64, 8)), f"{WHEAT}[age=7]")
        report = b.finish()
        self.assertEqual(report.machines, [])

    def test_under_a_roof_it_is_refused_at_check_five(self):
        directory, save, b = self.session()
        save.set_block(8, 70, 8, BlockState(STONE))
        caught = self.assertRefused(
            b, directory, save, lambda: self.write(b),
            "machine 'field' cannot be written where it stands: ",
            CROP_LIGHT + ", and minecraft:stone stands over it at "
            "(8, 70, 8): " + UNDER_ROOF, ". Nothing was written")
        self.assertNotIn("daylight detector", str(caught))

    def test_glass_over_it_is_refused_too(self):
        # Stricter than the game, which keeps a crop under glass: the
        # fault says so.
        directory, save, b = self.session()
        save.set_block(8, 66, 8, BlockState(GLASS))
        self.assertRefused(b, directory, save, lambda: self.write(b),
                           CROP_LIGHT + ", and minecraft:glass stands over "
                           "it at (8, 66, 8)")

    def test_wart_under_a_roof_is_written(self):
        # Nether wart asks no light, so nothing over it is judged.
        directory, save, b = self.session()
        save.set_block(8, 70, 8, BlockState(STONE))
        result = self.write(b, field(1, WART))
        self.assertGreater(result.written, 0)

    def test_finish_names_a_roof_set_over_it(self):
        directory, save, b = self.session()
        self.write(b)
        b.set(8, 68, 8, STONE)
        report = b.finish()
        named = [entry for entry in report.machines if CROP_LIGHT in entry]
        self.assertEqual(len(named), 1, report.machines)
        self.assertIn("minecraft:stone stands over it at (8, 68, 8): "
                      + UNDER_ROOF, named[0])

    def test_check_two_passes_a_light_need(self):
        # Check 2 refuses any other need as one nothing here judges yet;
        # a light need is passed to check 5, which open sky passes.
        placed = field(2).at(*AT)
        self.assertTrue(all(mixin._light_need(need)
                            for need in placed.world_needs()))
        directory, save, b = self.session()
        result = self.write(b, field(2))
        self.assertGreater(result.written, 0)
        self.assertFalse([entry for entry in result.unjudged
                          if "nothing here judges yet" in entry])

    def test_a_bed_across_a_chunk_border_names_no_detector_or_clock(self):
        made = field(6)
        placed = made.at(*ACROSS)
        self.assertEqual(
            [need for need in placed.world_needs()
             if mixin._light_need(need)],
            [("light", (x, 64, 8)) for x in range(13, 19)])
        self.assertEqual(mixin._chunk_borders(placed.world_cells()),
                         [("x", 16)])
        directory, save, b = self.session()
        result = self.write(b, made, at=ACROSS)
        self.assertEqual(result.proof.level, "static")
        self.assertNotIn(mixin._SKY_ASPECT, result.unjudged)
        for entry in result.unjudged:
            with self.subTest(entry=entry):
                self.assertNotIn("detector", entry)
                self.assertNotIn("clock", entry)
                self.assertNotIn("chunk border", entry)
                self.assertNotIn("light", entry)


class RiderLineTests(test_machine.WriterCase):
    """Two bubble columns with entity ports and no items net: the ride and
    the water's chunk border said of a rider, never an item."""

    #: The columns laid with their low corner at x=15, the second column at
    #: x=17, across the border at x=16.
    ACROSS = (15, 63, 8)

    BORDER = ("it crosses the chunk border x=16 in its water: the game's "
              "test server force-loads chunks, and what rides it stops "
              "where a chunk nobody is near does not tick entities -- a "
              "player's own chunks tick -- so a ride across it by anything "
              "else is not judged")

    RIDE = ("the ride: what its water carries from one opening to the "
            "other, and when -- nothing here follows a body in water, and "
            "the proof line says the game has not run this layout")

    def write(self, b, circuit=None, *, at=AT, **options):
        options.setdefault("proof", "static")
        options.setdefault("dig", True)
        return b.machine((circuit or columns()).at(*at), walk=False,
                         **options)

    def test_static_says_the_riders_ride_and_no_items(self):
        directory, save, b = self.session()
        result = self.write(b)
        self.assertEqual(result.proof.level, "static")
        self.assertIn(self.RIDE, result.unjudged)
        self.assertNotIn(mixin._RIDE_ASPECT, result.unjudged)
        self.assertFalse([entry for entry in result.unjudged
                          if "chunk border" in entry])

    def test_across_a_border_it_says_the_riders_border(self):
        directory, save, b = self.session()
        result = self.write(b, at=self.ACROSS)
        self.assertEqual(result.unjudged[-2:], (self.RIDE, self.BORDER))
        self.assertFalse([entry for entry in result.unjudged
                          if "an item stops" in entry])

    def test_at_run_it_says_the_border_and_not_the_ride(self):
        self.verdicts.update(test_machine.switch_verdicts(columns()))
        directory, save, b = self.session()
        result = self.write(b, at=self.ACROSS, proof="run")
        self.assertEqual(result.proof.level, "run")
        self.assertNotIn(self.RIDE, result.unjudged)
        self.assertEqual(result.unjudged[-1], self.BORDER)

    def test_the_border_opens_as_every_crossing_does(self):
        # examples/lamp_switch.crossings reads an entry by its opening.
        self.assertTrue(self.BORDER.startswith(
            "it crosses the chunk border x=16"))
        self.assertTrue(mixin._WATER_BORDER_ASPECT.format(
            axis="x", at=16).startswith("it crosses the chunk border x=16 "
                                        "in its water: "))

    def test_an_items_net_keeps_the_items_words(self):
        # A port that takes entities beside an items net is an item ride.
        self.assertEqual(mixin._RIDE_ASPECT,
                         "the ride: what its water carries from where an "
                         "item is put in to the hopper, and when -- nothing "
                         "here follows an item in water, and the proof line "
                         "says the game has not run this layout")
        directory, save, b = self.session()
        result = self.write(b, caught_columns())
        self.assertEqual(result.proof.level, "static")
        self.assertIn(mixin._RIDE_ASPECT, result.unjudged)
        self.assertNotIn(self.RIDE, result.unjudged)

    def test_an_items_net_across_a_border_keeps_the_items_border(self):
        directory, save, b = self.session()
        result = self.write(b, caught_columns(), at=self.ACROSS)
        self.assertIn(mixin._WATER_BORDER_ASPECT.format(axis="x", at=16),
                      result.unjudged)
        self.assertNotIn(self.BORDER, result.unjudged)


class FloodLineTests(test_machine.WriterCase):
    """A dispenser holding a water bucket: the flood said below ``run``,
    and not at it."""

    FLOOD = ("the flood: where the water its dispensers lay runs, what it "
             "breaks and carries, and that they take it back -- nothing here "
             "fires a dispenser")

    def write(self, b, circuit=None, **options):
        options.setdefault("proof", "static")
        options.setdefault("dig", True)
        return b.machine((circuit or flood()).at(*AT), walk=False,
                         **options)

    def test_static_says_the_flood(self):
        directory, save, b = self.session()
        result = self.write(b)
        self.assertEqual(result.proof.level, "static")
        self.assertEqual(result.unjudged.count(self.FLOOD), 1)

    def test_run_does_not(self):
        self.verdicts.update(test_machine.switch_verdicts(flood()))
        directory, save, b = self.session()
        result = self.write(b, proof="run")
        self.assertEqual(result.proof.level, "run")
        self.assertNotIn(self.FLOOD, result.unjudged)

    def test_a_dispenser_of_empty_buckets_is_no_flood(self):
        empty = Circuit(
            [Part.block((0, -1, 0), STONE, casing=True),
             Part.dispenser((0, 0, 0), firing="south",
                            items=(Stack(stock.BUCKET, 1),))],
            name="flood")
        directory, save, b = self.session()
        result = self.write(b, empty)
        self.assertNotIn(self.FLOOD, result.unjudged)


class _View:
    """A view for :func:`mixin._light_faults` alone: every cell empty up to
    a top of 70 but those in ``states`` (None a cell that cannot be read),
    or no top where ``top`` is False."""

    def __init__(self, states=None, top=True):
        self.states = states or {}
        self.top = top

    def y_range(self, cell):
        return (-64, 70) if self.top else None

    def y_range_why(self, cell):
        return "WHY TOP"

    def state(self, cell):
        return self.states.get(cell, BlockState("minecraft:air"))

    def why(self, cell):
        return "WHY CELL"


class LightFaultTests(unittest.TestCase):
    """:func:`mixin._light_faults` at each of its four branches, over a
    small view, and passing over every need but a light one."""

    CELL = (8, 64, 8)
    OPENING = CROP_LIGHT

    def faults(self, view, dimension="minecraft:overworld", needs=None):
        if needs is None:
            needs = (("light", self.CELL),)
        return mixin._light_faults(view, needs, dimension)

    def test_open_sky_is_no_fault(self):
        self.assertEqual(self.faults(_View()), [])

    def test_a_block_over_it(self):
        self.assertEqual(
            self.faults(_View({(8, 67, 8): BlockState(STONE)})),
            [self.OPENING + ", and minecraft:stone stands over it at "
             "(8, 67, 8): " + UNDER_ROOF])

    def test_another_dimension(self):
        self.assertEqual(
            self.faults(_View(), "minecraft:the_nether"),
            [self.OPENING + ", and it would stand in minecraft:the_nether, "
             "a dimension no light of which is read here: no dimension but "
             "minecraft:overworld is -- stricter than the game"])

    def test_the_top_cannot_be_read(self):
        self.assertEqual(
            self.faults(_View(top=False)),
            [self.OPENING + ", and the world's top over it cannot be read: "
             "WHY TOP"])

    def test_a_cell_over_it_cannot_be_read(self):
        self.assertEqual(
            self.faults(_View({(8, 66, 8): None})),
            [self.OPENING + ", and nothing could be read at (8, 66, 8): "
             "WHY CELL"])

    def test_every_other_need_is_passed_over(self):
        roofed = _View({(8, 67, 8): BlockState(STONE)})
        self.assertEqual(self.faults(roofed, needs=(
            ("sky", self.CELL), ("fall", self.CELL))), [])
        self.assertEqual(self.faults(roofed, "minecraft:the_nether",
                                     needs=(("sky", self.CELL),)), [])


class StockTests(unittest.TestCase):
    """The new names, each an id the game has."""

    def test_the_names(self):
        self.assertEqual(
            (stock.WATER_BUCKET, stock.BUCKET, stock.WHEAT, stock.WHEAT_SEEDS,
             stock.CARROT, stock.POTATO, stock.POISONOUS_POTATO),
            ("minecraft:water_bucket", "minecraft:bucket", "minecraft:wheat",
             "minecraft:wheat_seeds", "minecraft:carrot", "minecraft:potato",
             "minecraft:poisonous_potato"))
        self.assertTrue(stock.RIDER.startswith("minecraft:"))
        for name in ("WATER_BUCKET", "BUCKET", "WHEAT", "WHEAT_SEEDS",
                     "CARROT", "POTATO", "POISONOUS_POTATO", "RIDER"):
            self.assertIn(name, stock.__all__)


if __name__ == "__main__":
    unittest.main()
