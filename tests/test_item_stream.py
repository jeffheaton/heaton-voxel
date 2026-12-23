"""The later track's twelfth group, segment S5: ``ItemStream``
(``later/group12/DESIGN.md`` section 4.1 and section 1's table).

A channel of flowing water stepping down from one lidded source to a
hopper and a chest, ``count`` rows of seven flows over a bed of casing,
held here to the design's table cell for cell at 1, 2, 3 and 16 units:
its tiles, ports, net, volume, twin, sources-only layouts, captures and
scenarios; the bed's role ``course`` and its five rows of the rule's own,
each refusing its block by name; a count outside 1 to 16 refused. Laid
over the 26.4 stone scene (``tests.machine_scene``) as a plan it is
contained and settled, rule and twin alike, and no monster spawns in its
claim; written in all eight frames, the walk from a doorstep reaching the
chest's stand, and written again over itself writing nothing.

Every circuit holding water is made under ``captured.UNITS`` patched to
:data:`TABLE`, the water section 1 measured -- each rule unit's fall at
level 8 and its flows at levels 1 to 7 back from the source, and the
twin's running the other way -- keyed by the digests the rule itself
names (``ItemStream.unit()``, ``ItemStream.twin_unit()``), since the
shipped table is the capture run's and is held to these by S10. Nothing
here starts the game.
"""

from __future__ import annotations

import copy
import importlib
import os
import pickle
import sys
import unittest
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft import Builder  # noqa: E402
from heaton_voxel.craft.build.machines import (  # noqa: E402
    captured,
    proven,
    streams,
)
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    HAND,
    Net,
    Port,
    Tiles,
)
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FRAMES,
    Drop,
    Holds,
    Lying,
    Scenario,
    Snapshot,
    Unchanged,
    Wake,
)
from heaton_voxel.craft.build.machines.streams import ItemStream  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.style import FROM_PALETTE, Material, Mix  # noqa: E402
from heaton_voxel.craft.survey import contained, settled, spawnable  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase, regions  # noqa: E402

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
GLASS = "minecraft:glass"
IRON = "minecraft:iron_ingot"
HOPPER = "minecraft:hopper[enabled=true,facing=south]"
CHEST = "minecraft:chest[facing=south,type=single,waterlogged=false]"
SOURCE = "minecraft:water[level=0]"


def water(level: int) -> str:
    return f"minecraft:water[level={level}]"


#: What section 1 measured of the stream's capture, one unit: the fall over
#: the hopper at level 8 and the row's flows at levels 1 to 7, level L at
#: across 7 - L, back from the source at across 7.
RULE_CELLS = {(0, 1, 0): water(8),
              **{(7 - level, 2, 0): water(level) for level in range(1, 8)}}
#: And of the twin's: its source over the well, the flows running back up.
TWIN_CELLS = {(0, 1, 0): water(8),
              **{(level, 2, 0): water(level) for level in range(1, 8)}}

#: The captured table every circuit holding water is made under.
TABLE = {ItemStream.unit(): ("ItemStream", (7, 1, 0), (1, 2, 3), RULE_CELLS),
         ItemStream.twin_unit(): ("ItemStream", None, (), TWIN_CELLS)}

#: The counts the cells are held at: the three samples and the most.
COUNTS = (1, 2, 3, 16)


def design_table(n: int) -> dict:
    """DESIGN.md 4.1's table at ``n`` units, row by row: ``{cell: (state,
    casing role or None)}``."""
    cells: dict = {}

    def put(cell, state, role=None):
        assert cell not in cells, cell
        cells[cell] = (state, role)

    put((0, 0, 0), HOPPER)                                   # hopper
    put((0, 0, 1), CHEST)                                    # chest
    for r in range(n):
        put((7 * r, 1 + r, 0), water(8))                     # the fall
        for level in range(1, 8):                            # the flows
            put((7 * r + 7 - level, 2 + r, 0), water(level))
        for across in range(7 * r + 1, 7 * r + 8):           # the bed
            put((across, 1 + r, 0), STONE, "course")
        for side in (-1, 1):                                 # the cheeks
            put((7 * r - 1, 2 + r, side), GLASS)
    for cell, (state, _) in list(cells.items()):             # glass walls
        if state.startswith("minecraft:water"):
            for side in (-1, 1):
                put((cell[0], cell[1], side), GLASS)
    put((-1, 1, 0), GLASS)                                   # end walls
    put((-1, 2, 0), GLASS)
    put((7 * n, 1 + n, 0), SOURCE)                           # the source
    for side in (-1, 1):
        put((7 * n, 1 + n, side), GLASS)
    put((7 * n + 1, 1 + n, 0), GLASS)                        # back wall
    put((7 * n, 2 + n, 0), GLASS)                            # lid
    return cells


def twin_table() -> dict:
    """The twin at one unit: the rule's cells with its source over the
    well, its lid over that, and levels 1 to 7 running back up to the top,
    whose cell beside the back wall is walled as the source's was."""
    cells = {cell: entry for cell, entry in design_table(1).items()
             if not entry[0].startswith("minecraft:water")
             and cell != (7, 3, 0)}
    cells[(0, 2, 0)] = (SOURCE, None)
    cells[(0, 3, 0)] = (GLASS, None)
    cells[(0, 1, 0)] = (water(8), None)
    for level in range(1, 8):
        cells[(level, 2, 0)] = (water(level), None)
    return cells


def laid(circuit) -> dict:
    """``{cell: (state as given, casing role)}`` of each part."""
    found = {}
    for part in circuit.parts:
        for cell, state in part.cells.items():
            found[cell] = (str(state), part.role)
    return found


def ride_steps(n: int, first: int) -> tuple:
    """The ``ride`` scenario at ``n`` units, as the design writes it."""
    return (Snapshot("rest"), Wake(), Unchanged("rest", name="at_rest"),
            Drop((7 * n - 1, 1 + n, 0), IRON, 64),
            Holds((0, 0, 1), IRON, 1, within=first, name="first"),
            Holds((0, 0, 1), IRON, 64, within=first + 504, name="all"),
            Holds((0, 0, 0), None, 0),
            Lying((-2, -1, -2), (7 * n + 2, n + 3, 2), None, 0,
                  name="none_left"),
            Unchanged("rest", name="water_as_it_was"))


def capture_steps(n: int) -> tuple:
    return (Wake(settle=40 * n + 20, changes=8 * n), Snapshot("settled"),
            Wake(settle=40), Unchanged("settled", name="rewoken"))


class TableCase(unittest.TestCase):
    """A test with :data:`TABLE` as the captured table."""

    def setUp(self):
        super().setUp()
        patcher = mock.patch.object(captured, "UNITS", TABLE)
        patcher.start()
        self.addCleanup(patcher.stop)


class CellTests(TableCase):

    def test_it_lays_the_design_table_at_1_2_3_and_16(self):
        for n in COUNTS:
            with self.subTest(n=n):
                made = ItemStream(n).circuit()
                self.assertEqual(laid(made), design_table(n))
                self.assertEqual(len(made.blocks), 33 * n + 9)
                self.assertEqual(made.bounds(),
                                 ((-1, 0, -1), (7 * n + 1, n + 2, 1)))

    def test_each_cell_of_water_is_a_stream_of_the_captured_unit(self):
        unit = ItemStream.unit()
        for n in (1, 3):
            made = ItemStream(n).circuit()
            streamed = {part.at: part.intent for part in made.parts
                        if part.kind == "stream"}
            self.assertEqual(len(streamed), 8 * n)
            for at, intent in streamed.items():
                with self.subTest(n=n, at=at):
                    row = at[0] // 7
                    self.assertEqual(intent["unit"], unit)
                    self.assertEqual(intent["cell"],
                                     (at[0] - 7 * row, at[1] - row, at[2]))
            sources = [part.at for part in made.parts if part.kind == "water"]
            self.assertEqual(sources, [(7 * n, 1 + n, 0)])

    def test_another_bed_names_the_stone_capture(self):
        stone = ItemStream(2).circuit()
        andesite = ItemStream(2, casing="minecraft:andesite").circuit()
        self.assertEqual(
            {part.at: part.intent for part in andesite.parts
             if part.kind == "stream"},
            {part.at: part.intent for part in stone.parts
             if part.kind == "stream"})
        self.assertEqual(
            {cell for cell, role in andesite.roles.items()},
            {(across, 1 + r, 0) for r in range(2)
             for across in range(7 * r + 1, 7 * r + 8)})
        self.assertNotEqual(andesite.layout_digest(), stone.layout_digest())

    def test_its_tiles_are_row_0_between_its_head_and_its_source(self):
        made = ItemStream(1).circuit()
        unit = tuple(sorted(
            [cell for cell in made.blocks
             if cell not in {(0, 0, 0), (0, 0, 1), (-1, 1, 0), (-1, 2, 0),
                             (7, 2, 0), (7, 2, -1), (7, 2, 1), (8, 2, 0),
                             (7, 3, 0)}]
            + [(across, 3, 0) for across in range(7)]))
        self.assertEqual(len(unit), 33 + 7)
        for n in COUNTS:
            with self.subTest(n=n):
                tail = tuple(sorted(
                    [(7 * n, 1 + n, 0), (7 * n, 1 + n, -1),
                     (7 * n, 1 + n, 1), (7 * n + 1, 1 + n, 0),
                     (7 * n, 2 + n, 0)]))
                self.assertEqual(ItemStream(n).circuit().tiles,
                                 Tiles(n, (7, 1, 0), unit, tail))
        self.assertEqual(
            len({ItemStream(n).circuit().tiling_digest() for n in COUNTS}),
            1)
        self.assertEqual(
            len({ItemStream(n).circuit().layout_digest() for n in COUNTS}),
            len(COUNTS))

    def test_its_ports_net_and_volume(self):
        for n in COUNTS:
            with self.subTest(n=n):
                made = ItemStream(n).circuit()
                self.assertEqual(
                    dict(made.ports),
                    {"in": Port("in", (7 * n - 1, 1 + n, 0), "up",
                                "item_in"),
                     "chest": Port("chest", (0, 0, 1), "south", HAND,
                                   stand=(0, -1, 2))})
                self.assertEqual(made.nets, (Net("catch", ((0, 0, 0),),
                                                 ((0, 0, 1),),
                                                 kind="items"),))
                self.assertEqual(
                    dict(made.volume),
                    {(7 * r + 7 - level, 3 + r, 0): "clear"
                     for r in range(n) for level in range(1, 8)})
                self.assertEqual(made.strokes, ())
                rule = ItemStream(n)
                self.assertEqual(
                    (rule.first_flow, rule.inlet, rule.source),
                    ((7 * n - 1, 1 + n, 0), (7 * n - 1, 2 + n, 0),
                     (7 * n, 1 + n, 0)))

    def test_the_twin_runs_its_water_back_up_and_declares_no_tiles(self):
        for n in (1, 3):
            with self.subTest(n=n):
                twin = ItemStream(n).twin()
                self.assertEqual(laid(twin), twin_table())
                self.assertIsNone(twin.tiles)
                self.assertEqual(twin.name,
                                 "item stream, its source over the well")
                self.assertEqual(dict(twin.ports),
                                 dict(ItemStream(1).circuit().ports))
                self.assertEqual(twin.nets, ItemStream(1).circuit().nets)
                self.assertEqual(
                    {part.intent["unit"] for part in twin.parts
                     if part.kind == "stream"}, {ItemStream.twin_unit()})
        self.assertNotEqual(ItemStream.twin_unit(), ItemStream.unit())

    def test_the_eighth_cell_past_each_row_is_an_open_joint(self):
        """Past each row's level-7 flow is open air over the row below,
        kept clear, the two cheeks beside it."""
        made = ItemStream(3).circuit()
        for r in range(1, 3):
            joint = (7 * r - 1, 2 + r, 0)
            with self.subTest(row=r):
                self.assertNotIn(joint, made.blocks)
                self.assertEqual(made.volume[joint], "clear")
                for side in (-1, 1):
                    self.assertEqual(str(made.blocks[(joint[0], joint[1],
                                                      side)]), GLASS)


class SourcesTests(unittest.TestCase):
    """What a player lays: no table is patched, and none is needed."""

    def test_the_sources_hold_no_flow_and_build_with_the_empty_table(self):
        with mock.patch.object(captured, "UNITS", {}):
            for n in COUNTS:
                with self.subTest(n=n):
                    rule = ItemStream(n)
                    sources = rule.sources()
                    self.assertEqual(
                        laid(sources),
                        {cell: entry
                         for cell, entry in design_table(n).items()
                         if not (entry[0].startswith("minecraft:water")
                                 and entry[0] != SOURCE)})
                    flows = {cell for cell, _ in rule.water}
                    self.assertEqual(len(flows), 8 * n)
                    self.assertEqual(
                        dict(sources.volume),
                        {**{cell: "flow" for cell in flows},
                         **{(7 * r + 7 - level, 3 + r, 0): "clear"
                            for r in range(n) for level in range(1, 8)}})
                    self.assertEqual((dict(sources.ports), sources.nets),
                                     ({}, ()))
                    self.assertEqual(sources.tiles.step, (7, 1, 0))
                    self.assertTrue(flows & set(sources.tiles.unit)
                                    == {cell for cell in flows
                                        if cell[0] < 7})
            twin = ItemStream(1).twin_sources()
            self.assertEqual(
                laid(twin), {cell: entry for cell, entry in twin_table().items()
                             if not (entry[0].startswith("minecraft:water")
                                     and entry[0] != SOURCE)})
            self.assertIsNone(twin.tiles)
            with self.assertRaises(NBTError) as caught:
                ItemStream(1).circuit()
            self.assertIn("python tools/probe_machines.py --version 26.4.1 "
                          "--family captures", str(caught.exception))

    def test_the_units_are_the_stone_sources_digests(self):
        self.assertEqual(ItemStream.unit(),
                         ItemStream(1).sources().layout_digest())
        self.assertEqual(ItemStream.twin_unit(),
                         ItemStream(1).twin_sources().layout_digest())
        self.assertEqual(
            ItemStream.unit(),
            ItemStream(1, casing="minecraft:stone").sources().layout_digest())
        self.assertEqual(
            len({ItemStream(n).sources().tiling_digest() for n in COUNTS}), 1)

    def test_its_captures(self):
        found = ItemStream.captures()
        self.assertEqual(
            [(case_id, circuit, scenarios, expect)
             for case_id, circuit, scenarios, expect in found],
            [(f"item_stream_{n}_sources", ItemStream(n).sources(),
              (Scenario("capture", capture_steps(n)),), "pass")
             for n in (1, 2, 3)]
            + [("item_stream_1_twin_sources", ItemStream(1).twin_sources(),
                (Scenario("capture", capture_steps(1)),), "pass")])

    def test_its_captured_water_tiles_from_one_unit(self):
        """What gate 10 asks of the capture: the water of one unit tiled by
        the sources' own tiles is the water of every count."""
        one = ItemStream(1).sources().tiles
        for n in (2, 3, 16):
            with self.subTest(n=n):
                self.assertEqual(
                    pm.tiled_capture(RULE_CELLS, one, n),
                    {cell: water(level)
                     for cell, level in ItemStream(n).water})

    def test_its_captures_compile_through_the_probe(self):
        with mock.patch.object(pm, "CAPTURE_RULES",
                               (("streams", "ItemStream"),)):
            compiled = pm.capture_cases(proven.DATA_VERSION)
        self.assertEqual(len(compiled), 4 * 8)
        self.assertEqual({case.family for case in compiled}, {"captures"})


class RuleTests(TableCase):

    def test_a_count_is_a_whole_number_of_one_to_sixteen(self):
        for count in (True, 1.0, "2", None):
            with self.subTest(count=count):
                with self.assertRaises(TypeError):
                    ItemStream(count)
        for count in (0, 17, -1):
            with self.subTest(count=count):
                with self.assertRaises(NBTError) as caught:
                    ItemStream(count)
                self.assertEqual(
                    str(caught.exception),
                    f"ItemStream lays 1 to 16 units, not {count}: past 16, "
                    f"lay two streams, the first's chest fed into the "
                    f"second's inlet")
        self.assertEqual(ItemStream.MOST, 16)

    def test_each_of_the_five_rows_refuses_its_block_by_name(self):
        rows = (
            ("minecraft:magma_block", "bubble column tags"),
            ("minecraft:soul_sand", "bubble column tags"),
            ("minecraft:mud", "does not close every face"),
            ("minecraft:waxed_copper_grate", "waterlogged property"),
            ("minecraft:mangrove_roots", "waterlogged property"),
            ("minecraft:blue_ice", "would close the fall"),
            ("minecraft:brittle_ice", "BrittleIceBlock.stepOn"),
            ("minecraft:brittle_ice[age=2]", "BrittleIceBlock.stepOn"),
        )
        for block, words in rows:
            with self.subTest(block=block):
                with self.assertRaises(NBTError) as caught:
                    ItemStream(1, casing=block)
                said = str(caught.exception)
                self.assertTrue(
                    said.startswith(f"ItemStream refuses casing={block}"),
                    said)
                self.assertIn(words, said)

    def test_the_role_course_refuses_first(self):
        with self.assertRaises(NBTError) as caught:
            ItemStream(1, casing="minecraft:ice")
        self.assertIn("ItemStream refuses casing=minecraft:ice",
                      str(caught.exception))
        self.assertIn("random ticks", str(caught.exception))

    def test_stone_andesite_and_glass_carry_it(self):
        for block in (STONE, "minecraft:andesite", GLASS,
                      "minecraft:stone_bricks"):
            with self.subTest(block=block):
                made = ItemStream(2, casing=block).circuit()
                self.assertEqual({str(made.blocks[cell])
                                  for cell in made.roles}, {block})

    def test_a_casing_that_is_no_one_block_is_a_type_error(self):
        for casing in (FROM_PALETTE, None, Mix([(STONE, 1)]),
                       Material("minecraft:stone"), 3):
            with self.subTest(casing=casing):
                with self.assertRaises(TypeError):
                    ItemStream(1, casing=casing)

    def test_it_is_a_value(self):
        one = ItemStream(2)
        self.assertEqual(one, ItemStream(2, casing=STONE))
        self.assertEqual(hash(one), hash(ItemStream(2)))
        self.assertNotEqual(one, ItemStream(3))
        self.assertNotEqual(one, ItemStream(2, casing="minecraft:andesite"))
        self.assertIs(copy.copy(one), one)
        self.assertIs(copy.deepcopy(one), one)
        self.assertEqual(pickle.loads(pickle.dumps(one)), one)
        self.assertIs(one.circuit(), one.circuit())
        with self.assertRaises(AttributeError):
            one.count = 3
        with self.assertRaises(AttributeError):
            del one.casing
        self.assertEqual(repr(one),
                         "<ItemStream count=2 casing=minecraft:stone>")
        self.assertEqual((ItemStream.UNITS, ItemStream.HOPPER,
                          ItemStream.CHEST, ItemStream.STAND),
                         ((1, 2, 3), (0, 0, 0), (0, 0, 1), (0, -1, 2)))

    def test_its_arithmetic_measures_and_bound(self):
        self.assertEqual(
            {n: dict(row) for n, row in ItemStream.arithmetic().items()},
            {1: {"first": 35, "all": 539}, 2: {"first": 52, "all": 556},
             3: {"first": 69, "all": 573}})
        for n in (1, 2, 3):
            self.assertEqual(ItemStream(n).measures(),
                             {"ride": dict(ItemStream.arithmetic()[n])})
            self.assertGreaterEqual(ItemStream(n).bound(),
                                    ItemStream.arithmetic()[n]["first"])
        self.assertEqual(ItemStream(4).measures(), {})
        self.assertEqual(ItemStream(16).bound(), 340)

    def test_its_scenarios_step_for_step(self):
        for n, first in ((1, 35), (2, 52), (3, 69), (16, 340)):
            with self.subTest(n=n):
                self.assertEqual(ItemStream(n).scenarios(),
                                 (Scenario("ride", ride_steps(n, first)),))
        self.assertEqual(ItemStream(3).twin_scenarios(),
                         (Scenario("ride", ride_steps(1, 35)),))

    def test_its_cases(self):
        one = ItemStream(1)
        self.assertEqual(
            [(case_id, circuit, scenarios, expect)
             for case_id, circuit, scenarios, expect in one.cases()],
            [("item_stream_1", one.circuit(), one.scenarios(), "pass"),
             ("item_stream_1_twin", one.twin(), one.twin_scenarios(),
              "fail")])
        for n in (2, 3):
            made = ItemStream(n)
            self.assertEqual(
                [(case_id, expect) for case_id, _, _, expect in made.cases()],
                [(f"item_stream_{n}", "pass")])

    def test_its_cases_compile_through_the_probe(self):
        for n in (1, 3):
            for case_id, made, scenarios, expect in ItemStream(n).cases():
                with self.subTest(case=case_id):
                    compiled = pm.compile_circuit_cases(
                        case_id, "streams", made, scenarios, expect=expect,
                        data_version=proven.DATA_VERSION)
                    self.assertEqual(len(compiled), 8)
                    self.assertFalse(any(case.positional
                                         for case in compiled))
                    self.assertEqual({case.pin for case in compiled},
                                     {made.layout_digest()})

    def test_describe_and_use_name_the_inlet_and_say_it_is_fed_from_above(
            self):
        for n in (1, 3, 9):
            with self.subTest(n=n):
                rule = ItemStream(n)
                said = rule.describe()
                self.assertIn(f"at {rule.inlet}", said)
                self.assertIn(f"its inlet is {n + 2} blocks over the ground, "
                              f"count + 2", said)
                self.assertIn("It is fed from above", said)
                self.assertIn("nothing thrown from the ground clears them",
                              said)
                used = rule.use()
                self.assertIn("Feed it from above", used)
                self.assertIn(f"{n + 2} blocks over the ground", used)
                self.assertNotIn("\n", used)
        self.assertIn("a bound and no measure", ItemStream(9).describe())
        self.assertIn("each next one 8 ticks", ItemStream(2).describe())

    def test_describe_says_the_game_gave_a_measure_only_on_stone(self):
        stone = ItemStream(2).describe()
        self.assertIn("The game gave the first item in the chest 52 ticks",
                      stone)
        other = ItemStream(2, casing="minecraft:andesite").describe()
        self.assertNotIn("The game gave", other)
        self.assertIn("The game was asked the stone stream of 2 units", other)
        self.assertIn("that is stone's measure and no measure of this bed",
                      other)
        self.assertIn("1, 2 and 3 units on stone",
                      ItemStream(9, casing="minecraft:andesite").describe())
        self.assertNotIn("on stone", ItemStream(9).describe())

    def test_no_hopper_is_offered_as_a_feed(self):
        # A hopper ejects nothing into an open cell: 26.4's
        # HopperBlockEntity.ejectItems returns false where it has no
        # attached container, so a hopper over the inlet feeds nothing.
        for n in (1, 3, 9):
            with self.subTest(n=n):
                rule = ItemStream(n)
                self.assertIn("a dropper or a floor", rule.describe())
                self.assertIn("a dropper or a floor", rule.use())
                self.assertNotIn("from a hopper", rule.use())
                self.assertNotIn("a hopper, a dropper", rule.describe())
        self.assertNotIn("hopper, a dropper", ItemStream.__doc__)
        self.assertIn("dropper or a floor", ItemStream.__doc__)

    def test_at_and_turned_place_the_circuit(self):
        one = ItemStream(2)
        self.assertEqual(one.at(4, 63, 5), one.circuit().at(4, 63, 5))
        frame = Frame((4, 63, 5), "west", mirrored=True)
        self.assertEqual(one.turned(frame), one.circuit().turned(frame))

    def test_the_module_exports_its_rule(self):
        self.assertEqual(streams.__all__, ["ItemStream"])


AT = (16, FLOOR, 16)

#: A floor block south of the stream, five across from its hopper: where
#: the walk to the chest's stand starts.
DOORSTEP = (5, -1, 3)


class StandingTests(MachineSceneCase):
    """The placed stream laid over the stone scene as a plan, nothing
    written."""

    def setUp(self):
        super().setUp()
        patcher = mock.patch.object(captured, "UNITS", TABLE)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_contained_and_settled_over_the_rule_and_its_twin(self):
        _, save = self.scene()
        frames = (Frame(AT, "south"), Frame(AT, "west", mirrored=True))
        for frame in frames:
            for label, made in [(f"rule {n}", ItemStream(n).circuit())
                                for n in (1, 2, 3)] + [
                                    ("twin", ItemStream(1).twin())]:
                with self.subTest(frame=frame, made=label):
                    cells = made.turned(frame).world_cells()
                    self.assertEqual(list(contained(save, cells).leaks), [])
                    self.assertEqual(settled(save, cells), [])

    def test_a_flow_off_its_level_and_a_wall_out_are_found(self):
        """The two checks find what they are for, over this layout: a flow
        one level off is unsettled, and a wall taken out lets water out."""
        _, save = self.scene()
        placed = ItemStream(2).turned(Frame(AT, "south"))
        cells = dict(placed.world_cells())
        off = placed.world_cell((3, 2, 0))
        wrong = dict(cells)
        wrong[off] = BlockState.parse(water(3))
        self.assertIn(off, [found.cell for found in settled(save, wrong)])
        wall = placed.world_cell((3, 2, 1))
        less = dict(cells)
        del less[wall]
        self.assertIn(wall, [leak.cell
                             for leak in contained(save, less).leaks])

    def test_no_monster_spawns_in_its_claim(self):
        _, save = self.scene()
        for n in (1, 3):
            with self.subTest(n=n):
                placed = ItemStream(n).turned(Frame(AT, "south"))
                cells = placed.world_cells()
                (x0, y0, z0), (x1, y1, z1) = placed.box()
                claim = placed.claim()
                found = spawnable(save, (x0, y0, z0), (x1, y1 + 1, z1),
                                  overlay=cells)
                self.assertEqual(
                    [s for s in found if (s.x, s.y, s.z) in claim], [])


def run_verdicts(n: int) -> dict:
    """Passes of the stream of ``n`` units at each of the eight frames,
    pinned to each turned layout's own digest: what a write at ``run`` is
    patched with. No number of the game's is in it."""
    rule = ItemStream(n)
    made = rule.circuit()
    scenarios = rule.scenarios()
    found = []
    for facing, mirrored in FRAMES:
        turned = made.turned(Frame((0, 0, 0), facing, mirrored=mirrored))
        found.append(proven.Verdict(
            facing=facing, mirrored=mirrored, outcome="pass",
            classes=proven.ALL_CLASSES, seams=frozenset(range(16)),
            positional=False, scenarios=tuple(s.name for s in scenarios),
            scenario_digests=tuple(s.digest() for s in scenarios),
            failed=None, rule=f"item_stream_{n}", family="streams",
            placed=turned.placed_digest(), deterministic=True, launches=2,
            repeats=5, game=proven.GAME_VERSION,
            data_version=proven.DATA_VERSION))
    return {made.layout_digest(): tuple(found)}


class WriteTests(MachineSceneCase):

    def setUp(self):
        super().setUp()
        self.verdicts: dict = {}
        patchers = [mock.patch.object(captured, "UNITS", TABLE)]
        for name, table in (("VERDICTS", self.verdicts), ("PLAYED", {}),
                            ("CLASSES", {}), ("TILINGS", {})):
            patchers.append(mock.patch.object(proven, name, table,
                                              create=True))
        for patcher in patchers:
            patcher.start()
            self.addCleanup(patcher.stop)

    def write(self, b, placed, **options):
        options.setdefault("proof", "static")
        return b.machine(placed,
                         doorstep=placed.world_cell(DOORSTEP), **options)

    def test_written_in_all_eight_frames_and_again_writing_nothing(self):
        """In all eight frames, at ``proof="static"``: every cell as
        planned, the walk from a doorstep south of it reaching the chest's
        stand, ``finish()`` naming nothing of it; and a later session
        writing it again over itself writes nothing and moves no region
        file."""
        n = 2
        for facing, mirrored in FRAMES:
            frame = Frame(AT, facing, mirrored=mirrored)
            with self.subTest(frame=frame):
                directory, save = self.scene()
                b = Builder(save)
                placed = ItemStream(n).turned(frame)
                result = self.write(b, placed)
                self.assertEqual(result.proof.level, "static")
                self.assertEqual(result.written, 33 * n + 9)
                stand = placed.world_cell(ItemStream.STAND)
                self.assertIsNotNone(result.reach)
                self.assertIn(stand, result.reach.walked)
                self.assertEqual(result.reach.stranded, set())
                self.assertTrue([line for line in result.unjudged
                                 if line.startswith("the ride")])
                planned = placed.world_cells()
                self.assertEqual(
                    {cell: str(save.get_block(*cell).canonical())
                     for cell in planned},
                    {cell: str(state) for cell, state in planned.items()})
                self.assertEqual(placed.verify(save, at_rest=True), [])
                report = b.finish()
                self.assertEqual((report.machines,
                                  report.machines_not_at_rest,
                                  report.machines_checked), ([], [], 1))
                save.save()
                save = MinecraftSave.load(directory)
                before = regions(directory)
                again = self.write(Builder(save), placed)
                self.assertEqual(again.written, 0)
                save.save()
                self.assertTrue(regions(directory) == before)

    def test_written_at_run_on_a_verdict(self):
        self.verdicts.update(run_verdicts(1))
        _, save = self.scene()
        placed = ItemStream(1).turned(Frame(AT, "east", mirrored=True))
        result = self.write(Builder(save), placed, proof="model")
        self.assertEqual(result.proof.level, "run")
        self.assertFalse([line for line in result.unjudged
                          if line.startswith("the ride")])


if __name__ == "__main__":
    unittest.main()
