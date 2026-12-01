"""Tests for craft.build.machines.canes' ``CaneFarm``: a row of sugar cane
columns, each cut by its own piston as an observer sees it grow three
high, the harvest carried by hoppers to a chest, and its twin.

What it lays is written out here literally, twice -- as the group's design
tables it (``DESIGN.md`` 4.2) and as the prototype the game ran,
``proto/revise/rev.py``'s ``cane(n)``, transcribed loop for loop -- never
read back from the code under test, so a change to either, which reruns
its family in the game, fails here by name. Nothing here reads a shipped
verdict: the writer's tests patch the verdict and tiling tables with
passes made for the test.

* ``RuleTests`` hold the rule as a value: its cells against both tables at
  counts 1 to 4, its block count, its box, its volume, growth, port and
  tiles; the twin; the open cells either side of every cane cell; its
  refusals; its value semantics; ``describe``; its scenarios step for step,
  their measures and its cases, compiled through the probe.
* ``StandingTests`` lay the placed farm over the stone scene as a plan and
  ask the readers: no spawnable cell in its claim, block light 14 in each
  first cane cell, nothing the game will not keep, the chest open, and the
  water check, passed whole and failed with any one casing cell round the
  water taken out.
* ``WriteTests`` hold ``Builder.machine`` writing it at ``run`` under
  verdicts of its own in all eight frames, ``verify`` reading a first cane
  whose ``age`` moved as the rule's under a play table that names it, and a
  row of four written at ``tiled`` under a tiling table made for the test.
"""

from __future__ import annotations

import copy
import importlib
import os
import pickle
import sys
import unittest
from typing import NamedTuple
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

import fixtures  # noqa: E402
from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines import canes, proven  # noqa: E402
from heaton_voxel.craft.build.machines.canes import CaneFarm  # noqa: E402
from heaton_voxel.craft.build.machines.casing import keep, unfit  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    HAND,
    Circuit,
    Port,
    Tiles,
)
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FRAMES,
    Expect,
    Grow,
    Holds,
    Lying,
    Scenario,
    Snapshot,
    Unchanged,
    Wait,
    Wake,
)
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.light import simulate_block_light  # noqa: E402
from heaton_voxel.craft.style import FROM_PALETTE, Material, Mix  # noqa: E402
from heaton_voxel.craft.survey import spawnable, unsupported  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase  # noqa: E402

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

AIR = "minecraft:air"
STONE = "minecraft:stone"
GLASS = "minecraft:glass"
CANE = "minecraft:sugar_cane"
LAMP = "minecraft:glowstone"

#: Each part's state as it is given, by what the design's table calls it.
HOPPER = "minecraft:hopper[enabled=true,facing=south]"
MUD = "minecraft:mud"
WATER = "minecraft:water[level=0]"
FIRST = "minecraft:sugar_cane[age=0]"
PISTON = "minecraft:piston[extended=false,facing=east]"
OBSERVER = "minecraft:observer[facing={},powered=false]"
DUST = ("minecraft:redstone_wire[east=side,north=side,power=0,south=side,"
        "west=side]")
CHEST = "minecraft:chest[facing=east,type=single,waterlogged=false]"


def farm(n=1, **given) -> CaneFarm:
    given.setdefault("casing", STONE)
    return CaneFarm(n, **given)


def design_table(n, watching="east") -> dict:
    """DESIGN.md 4.2's table at ``n`` columns, row by row: ``{cell: (state,
    casing role or None)}``."""
    cells: dict = {}

    def put(cell, state, role=None):
        assert cell not in cells, cell
        cells[cell] = (state, role)

    for k in range(-1, n + 1):
        put((0, 0, k), HOPPER)                                # hopper
        put((0, 1, k), MUD)                                   # mud
        put((-1, 1, k), WATER)                                # water
        for cell in ((-1, 0, k), (-2, 1, k), (1, 1, k)):     # casing
            put(cell, STONE, "course")
        put((-1, 2, k), LAMP)                                 # the lamp
        for up in (2, 3, 4):                                  # wall
            put((1, up, k), GLASS)
        put((0, 5, k), GLASS)                                 # the cap
        if 0 <= k < n:                                        # unit
            put((0, 2, k), FIRST)
            put((-1, 3, k), PISTON)
            put((-1, 4, k), OBSERVER.format(watching))
            put((-2, 3, k), STONE, "line")
            put((-2, 4, k), DUST)
        else:                                                 # buffer
            put((-1, 3, k), STONE, "course")
            put((-1, 4, k), STONE, "course")
    for z in (-2, n + 1):                                     # the ends
        for up in (2, 3, 4):
            put((0, up, z), GLASS)
        put((-1, 1, z), STONE, "course")
        if z == -2:
            put((0, 1, z), STONE, "course")
        else:
            put((0, 1, z), GLASS)
    put((0, 0, n + 1), CHEST)                                 # the tail
    return cells


def prototype(n, watching="east"):
    """``proto/revise/rev.py``'s ``cane(n)``, transcribed loop for loop
    (its water written there as a plain block, the source ``Part.water``
    writes): ``({cell: (state, role)}, {cell: volume kind})``."""
    cells: dict = {}
    volume: dict = {}

    def put(c, p):
        assert c not in cells, c
        cells[c] = p

    def block(c, b=STONE, role="course"):
        put(c, (b, role) if b == STONE else (b, None))

    for k in range(-1, n + 1):
        unit = 0 <= k < n
        put((0, 0, k), (HOPPER, None))
        put((0, 1, k), (MUD, None))
        put((-1, 1, k), (WATER, None))
        block((-1, 0, k)); block((-2, 1, k)); block((1, 1, k))  # noqa: E702
        block((-1, 2, k), LAMP)
        for y in (2, 3, 4):
            block((1, y, k), GLASS)
        block((0, 5, k), GLASS)
        if unit:
            put((0, 2, k), (FIRST, None))
            put((-1, 3, k), (PISTON, None))
            put((-1, 4, k), (OBSERVER.format(watching), None))
            put((-2, 3, k), (STONE, "line"))
            put((-2, 4, k), (DUST, None))
            volume[(0, 3, k)] = "sweep"
            volume[(0, 4, k)] = "clear"
        else:
            block((-1, 3, k)); block((-1, 4, k))  # noqa: E702
            for y in (2, 3, 4):
                volume[(0, y, k)] = "clear"
    for z in (-2, n + 1):
        for y in (2, 3, 4):
            block((0, y, z), GLASS)
        block((-1, 1, z))
        block((0, 1, z), STONE if z == -2 else GLASS)
    put((0, 0, n + 1), (CHEST, None))
    volume[(1, 0, n + 1)] = "access"
    volume[(1, 1, n + 1)] = "access"
    return cells, volume


def laid(circuit) -> dict:
    """``{cell: (state as given, casing role)}`` of each part."""
    found = {}
    for part in circuit.parts:
        for cell, state in part.cells.items():
            found[cell] = (str(state), part.role)
    return found


def steps_harvest(n) -> tuple:
    """The ``harvest`` scenario at ``n`` columns, as the design and the
    prototype write it."""
    chest, window = (0, 0, n + 1), 220 + 24 * n
    low, high = (0, 2, 0), (0, 4, n - 1)
    return ((Snapshot("rest"), Wake(), Unchanged("rest"), Grow(low, high, 40),
             Expect((0, 4, 0), block=CANE, within=36, name="grown"),
             Holds(chest, CANE, 2 * n, within=window, name="first_harvest"))
            + tuple(Expect((0, 3, k), block=AIR) for k in range(n))
            + tuple(Expect((0, 2, k), block=CANE) for k in range(n))
            + (Grow(low, high, 40),
               Holds(chest, CANE, 4 * n, within=window,
                     name="second_harvest"),
               Wait(40),
               Lying((-3, -1, -3), (2, 6, n + 2), None, 0, name="none_loose"),
               Holds(chest, None, 4 * n)))


def steps_staggered(n) -> tuple:
    chest = (0, 0, n + 1)
    return ((Snapshot("rest"), Wake(), Unchanged("rest"),
             Grow((0, 2, 0), (0, 4, 0), 8), Wait(8),
             Grow((0, 2, 0), (0, 4, n - 1), 40),
             Expect((0, 4, 0), block=CANE, within=30, name="grown"),
             Holds(chest, CANE, n + 1, within=220 + 24 * n, name="harvest"))
            + tuple(Expect((0, 3, k), block=AIR) for k in range(n))
            + tuple(Expect((0, 2, k), block=CANE) for k in range(n))
            + (Wait(60),
               Lying((-3, -1, -3), (2, 6, n + 2), None, 0, name="none_loose"),
               Holds(chest, None, n + 1)))


class RuleTests(unittest.TestCase):

    def test_it_lays_the_design_table_at_counts_1_to_4(self):
        for n in range(1, 5):
            with self.subTest(n=n):
                self.assertEqual(laid(farm(n).circuit()), design_table(n))

    def test_it_lays_the_prototype_the_game_ran_cell_for_cell(self):
        for n in range(1, 5):
            with self.subTest(n=n):
                made = farm(n).circuit()
                cells, volume = prototype(n)
                self.assertEqual(laid(made), cells)
                self.assertEqual(dict(made.volume), volume)
                self.assertEqual(laid(farm(n).twin()),
                                 prototype(n, watching="west")[0])

    def test_sixteen_n_and_37_blocks_six_high_on_the_ground_as_it_is(self):
        for n in range(1, 5):
            with self.subTest(n=n):
                made = farm(n).circuit()
                self.assertEqual(len(made.blocks), 16 * n + 37)
                cells = list(made.blocks)
                self.assertEqual(
                    (min(c[0] for c in cells), max(c[0] for c in cells),
                     min(c[1] for c in cells), max(c[1] for c in cells),
                     min(c[2] for c in cells), max(c[2] for c in cells)),
                    (-2, 1, 0, 5, -2, n + 1))
                for k in range(-1, n + 1):
                    self.assertNotIn((-2, 2, k), made.blocks)

    def test_its_volume_growth_port_and_roles(self):
        made = farm(3).circuit()
        self.assertEqual(
            dict(made.grows),
            {(0, up, k): (CANE,) for up in (3, 4) for k in range(3)})
        self.assertEqual(dict(made.ports), {
            "out": Port("out", (0, 0, 4), "east", HAND, stand=(1, -1, 4))})
        self.assertEqual(made.nets, ())
        self.assertEqual(made.strokes, ())
        self.assertEqual(
            {cell for cell, role in made.roles.items() if role == "line"},
            {(-2, 3, k) for k in range(3)})

    def test_its_tiles_are_column_0_and_the_far_end(self):
        for n in range(1, 5):
            with self.subTest(n=n):
                made = farm(n).circuit()
                tiles = made.tiles
                cells = set(made.blocks) | set(made.volume)
                self.assertEqual(tiles, Tiles(
                    n, (0, 0, 1),
                    tuple(sorted(c for c in cells if c[2] == 0)),
                    tuple(sorted(c for c in cells if c[2] in (n, n + 1))),
                    ()))
        digests = {farm(n).circuit().tiling_digest() for n in range(1, 5)}
        self.assertEqual(len(digests), 1)
        self.assertIsNotNone(digests.pop())

    def test_the_twin_turns_every_observer_away_and_declares_no_tiles(self):
        for n in (1, 2, 3):
            with self.subTest(n=n):
                rule, twin = laid(farm(n).circuit()), laid(farm(n).twin())
                differ = {cell for cell in rule if rule[cell] != twin[cell]}
                self.assertEqual(differ, {(-1, 4, k) for k in range(n)})
                self.assertEqual(set(rule), set(twin))
                made = farm(n).twin()
                self.assertIsNone(made.tiles)
                self.assertIsNone(made.tiling_digest())
                self.assertEqual(made.name, "cane farm, observers turned away")
        self.assertEqual(farm().circuit().name, "cane farm")

    def test_every_cane_cell_has_an_open_cell_on_both_sides_along_the_row(self):
        """A cut cane caught against a wall on both sides rises out of the
        farm; so every cell cane stands or grows in has, along the row, a
        cell holding no block of the circuit's or only cane, which has no
        collision, on each side."""
        for n in range(1, 5):
            made = farm(n).circuit()
            canes_ = [cell for cell, state in made.blocks.items()
                      if state.name == CANE] + list(made.grows)
            self.assertEqual(len(canes_), 3 * n)
            for x, y, z in canes_:
                for side in (z - 1, z + 1):
                    with self.subTest(n=n, cell=(x, y, z), side=side):
                        there = made.blocks.get((x, y, side))
                        self.assertTrue(there is None or there.name == CANE,
                                        there)

    def test_a_casing_that_cannot_carry_it_is_refused_by_name(self):
        for casing, words in (
                (GLASS, "CaneFarm refuses casing=minecraft:glass: it carries "
                        "no signal"),
                ("minecraft:mud", "CaneFarm refuses casing=minecraft:mud: its "
                                  "collision shape does not close every "
                                  "face"),
                ("minecraft:sand", "CaneFarm refuses casing=minecraft:sand: "),
                ("minecraft:magma_block", "CaneFarm refuses "
                                          "casing=minecraft:magma_block: it "
                                          "stands under each column's water, "
                                          "and the game turns a water source "
                                          "over it into a bubble column"),
                ("minecraft:soul_sand", "CaneFarm refuses "
                                        "casing=minecraft:soul_sand: it "
                                        "stands under each column's water, "
                                        "and the game turns a water source "
                                        "over it into a bubble column"),
                ("minecraft:redstone_block", "CaneFarm refuses "
                                             "casing=minecraft:redstone_block"
                                             ": ")):
            with self.subTest(casing=casing):
                with self.assertRaises(NBTError) as caught:
                    farm(casing=casing)
                self.assertTrue(str(caught.exception).startswith(words),
                                str(caught.exception))
        for casing in (None, FROM_PALETTE, Mix([(STONE, 1)]),
                       Material("minecraft:stone_bricks"), 3, ("minecraft:stone",)):
            with self.subTest(casing=casing):
                with self.assertRaises(TypeError):
                    farm(casing=casing)

    def test_the_bubble_column_floors_are_the_games_two_tags(self):
        tags = fixtures.block_tags()
        self.assertEqual(
            canes._BUBBLE_COLUMN_FLOORS,
            frozenset(tags["enables_bubble_column_push_up"])
            | frozenset(tags["enables_bubble_column_drag_down"]))

    def test_a_casing_fit_for_line_and_not_course_is_refused_by_course(self):
        # Azalea is the one id in the registry that plays ``line`` and not
        # ``course``; the course row is asked before the farm's own rows,
        # so its words are the refusal's.
        kept = keep("minecraft:azalea", "line", rule="CaneFarm",
                    stands="its dust lies on", probe=CaneFarm.LINE)
        why = unfit(kept, "course")
        self.assertIsNotNone(why)
        with self.assertRaises(NBTError) as caught:
            farm(casing="minecraft:azalea")
        self.assertEqual(str(caught.exception),
                         f"CaneFarm refuses casing=minecraft:azalea: {why}")

    def test_a_wall_that_cannot_close_it_is_refused_by_name(self):
        for wall, words in (
                (STONE, "CaneFarm refuses wall=minecraft:stone: it conducts "
                        "power"),
                ("minecraft:glass_pane", "CaneFarm refuses "
                                         "wall=minecraft:glass_pane"),
                ("minecraft:sand", "CaneFarm refuses wall=minecraft:sand: ")):
            with self.subTest(wall=wall):
                with self.assertRaises(NBTError) as caught:
                    farm(wall=wall)
                self.assertTrue(str(caught.exception).startswith(words),
                                str(caught.exception))
        for wall in (None, Mix([(GLASS, 1)]), 7):
            with self.subTest(wall=wall):
                with self.assertRaises(TypeError):
                    farm(wall=wall)
        tinted = farm(wall="minecraft:tinted_glass").circuit()
        self.assertEqual(str(tinted.blocks[(0, 5, 0)]),
                         "minecraft:tinted_glass")

    def test_a_count_is_a_whole_number_of_one_or_more(self):
        for count in (True, 1.0, "2", None):
            with self.subTest(count=count):
                with self.assertRaises(TypeError):
                    CaneFarm(count, casing=STONE)
        for count in (0, -1):
            with self.subTest(count=count):
                with self.assertRaises(NBTError):
                    CaneFarm(count, casing=STONE)
        self.assertEqual(len(CaneFarm(9, casing=STONE).circuit().blocks),
                         16 * 9 + 37)

    def test_it_is_a_value(self):
        one = farm(2)
        self.assertEqual(one, farm(2))
        self.assertEqual(hash(one), hash(farm(2)))
        self.assertNotEqual(one, farm(3))
        self.assertNotEqual(one, farm(2, casing="minecraft:stone_bricks"))
        self.assertNotEqual(one, farm(2, wall="minecraft:tinted_glass"))
        self.assertIs(copy.copy(one), one)
        self.assertIs(copy.deepcopy(one), one)
        self.assertEqual(pickle.loads(pickle.dumps(one)), one)
        self.assertIs(one.circuit(), one.circuit())
        with self.assertRaises(AttributeError):
            one.count = 3
        with self.assertRaises(AttributeError):
            del one.casing
        self.assertEqual(
            repr(one), "<CaneFarm count=2 casing=minecraft:stone "
                       "wall=minecraft:glass>")
        self.assertEqual((one.count, one.chest, one.canes),
                         (2, (0, 0, 3), ((0, 2, 0), (0, 2, 1))))
        self.assertEqual(CaneFarm.UNITS, (1, 2, 3))
        self.assertEqual(CaneFarm.LAMP, LAMP)

    def test_describe_says_what_is_by_hand_and_what_a_later_earthwork_takes(
            self):
        said = farm(3).describe()
        for words in ("nothing is planted by hand",
                      "Break a column's first cane or the mud under it",
                      "until a cane is planted on its mud by hand",
                      "fires every piston within 15 dust of it",
                      "mud is natural ground and sugar cane is vegetation",
                      "without overwrite="):
            with self.subTest(words=words):
                self.assertIn(words, said)

    def test_the_docstring_says_what_is_standard_and_what_is_ours(self):
        doc = " ".join(canes.__doc__.split())
        self.assertIn("the standard sugar cane farm", doc)
        ours = doc[doc.index("Ours:"):]
        for words in ("the empty buffer column at each end of the row",
                      "the lamp over each column's water", "the levels",
                      "the tiling"):
            with self.subTest(words=words):
                self.assertIn(words, ours)

    def test_its_scenarios_step_for_step(self):
        for n in range(1, 5):
            with self.subTest(n=n):
                found = farm(n).scenarios()
                expected = (Scenario("harvest", steps_harvest(n)),)
                if n >= 2:
                    expected += (Scenario("staggered", steps_staggered(n)),)
                self.assertEqual(found, expected)

    def test_at_four_columns_growth_is_read_on_column_0_alone(self):
        harvest, staggered = farm(4).scenarios()
        for scenario in (harvest, staggered):
            with self.subTest(scenario=scenario.name):
                grown = [step for step in scenario.steps
                         if isinstance(step, Expect) and step.within]
                self.assertEqual([(step.at, step.name) for step in grown],
                                 [((0, 4, 0), "grown")])
                reads = {step.at for step in scenario.steps
                         if isinstance(step, Expect)}
                self.assertFalse({(0, 4, k) for k in range(1, 4)} & reads)
                grows = [step for step in scenario.steps
                         if isinstance(step, Grow)]
                self.assertEqual(grows[-1].low, (0, 2, 0))
                self.assertEqual(grows[-1].high, (0, 4, 3))
                self.assertTrue(all(step.until is None for step in grows))
        self.assertEqual(
            [(step.count, step.within) for step in harvest.steps
             if isinstance(step, Holds) and step.item == CANE],
            [(8, 316), (16, 316)])
        self.assertEqual(
            [(step.count, step.within) for step in staggered.steps
             if isinstance(step, Holds)], [(5, 316), (5, 0)])

    def test_its_measures(self):
        self.assertEqual(farm(1).measures(), {"harvest": {"grown": 31}})
        for n in (2, 3, 4):
            self.assertEqual(farm(n).measures(),
                             {"harvest": {"grown": 31},
                              "staggered": {"grown": 24}})

    def test_its_cases(self):
        one = farm(1)
        self.assertEqual(
            [(case_id, circuit, tuple(s.name for s in scenarios), expect)
             for case_id, circuit, scenarios, expect in one.cases()],
            [("cane_farm_1", one.circuit(), ("harvest",), "pass"),
             ("cane_farm_1_twin", one.twin(), ("harvest",), "fail")])
        for n in (2, 3):
            made = farm(n)
            self.assertEqual(
                [(case_id, circuit, tuple(s.name for s in scenarios),
                  expect) for case_id, circuit, scenarios, expect
                 in made.cases()],
                [(f"cane_farm_{n}", made.circuit(),
                  ("harvest", "staggered"), "pass")])

    def test_its_cases_compile_through_the_probe_at_one_to_four(self):
        for n in (1, 4):
            for case_id, made, scenarios, expect in farm(n).cases():
                with self.subTest(case=case_id):
                    compiled = pm.compile_circuit_cases(
                        case_id, "canes", made, scenarios, expect=expect,
                        data_version=proven.DATA_VERSION)
                    self.assertEqual(len(compiled), 8 * len(scenarios))
                    self.assertTrue(all(case.positional
                                        for case in compiled))
                    self.assertEqual({case.pin for case in compiled},
                                     {made.layout_digest()})

    def test_at_and_turned_place_the_circuit(self):
        one = farm(2)
        self.assertEqual(one.at(4, 63, 5), one.circuit().at(4, 63, 5))
        frame = Frame((4, 63, 5), "west", mirrored=True)
        self.assertEqual(one.turned(frame), one.circuit().turned(frame))

    def test_the_module_exports_its_rule(self):
        self.assertEqual(canes.__all__, ["CaneFarm"])


AT = (12, FLOOR, 12)


def placed_at(n=2, frame=None, **given) -> Circuit:
    return farm(n, **given).turned(frame or Frame(AT, "south"))


class StandingTests(MachineSceneCase):
    """The placed farm laid over the stone scene as a plan, nothing
    written."""

    def box(self, placed, *, above=0):
        (x0, y0, z0), (x1, y1, z1) = placed.box()
        return (x0, y0, z0), (x1, y1 + above, z1)

    def test_no_monster_spawns_in_its_claim_and_without_lamps_one_does(self):
        _, save = self.scene()
        placed = placed_at(3)
        cells = placed.world_cells()
        claim = placed.claim()
        low, high = self.box(placed, above=1)
        found = spawnable(save, low, high, overlay=cells)
        self.assertEqual([s for s in found if (s.x, s.y, s.z) in claim], [])
        dark = {cell: (STONE if state.name == LAMP else state)
                for cell, state in cells.items()}
        found = spawnable(save, low, high, overlay=dark)
        self.assertTrue([s for s in found if (s.x, s.y, s.z) in claim])

    def test_block_light_is_14_in_each_first_cane_cell(self):
        _, save = self.scene()
        for n in (1, 3):
            placed = placed_at(n)
            low, high = self.box(placed)
            field = simulate_block_light(save, low, high,
                                         overlay=placed.world_cells())
            for local in farm(n).canes:
                with self.subTest(n=n, cane=local):
                    self.assertEqual(field.level(*placed.world_cell(local)),
                                     14)

    def test_nothing_it_lays_is_unsupported_and_its_chest_opens(self):
        _, save = self.scene()
        for frame in (Frame(AT, "south"), Frame(AT, "east", mirrored=True)):
            placed = placed_at(2, frame)
            cells = placed.world_cells()
            low, high = self.box(placed, above=1)
            with self.subTest(frame=frame):
                self.assertEqual(unsupported(save, low, high,
                                                    overlay=cells), [])
            # A conductor over the chest shuts it, which the wall keeps
            # from happening.
            over = placed.world_cell((0, 1, 3))
            shut = dict(cells)
            shut[over] = BlockState(STONE)
            found = unsupported(save, low, high, overlay=shut)
            self.assertEqual([fault.cell for fault in found],
                             [placed.world_cell((0, 0, 3))])

    def ops(self, cells):
        return [("set", cell, cells[cell])
                for cell in sorted(cells, key=lambda c: (c[1], c[2], c[0]))]

    def test_the_water_check_passes_it_and_fails_with_a_casing_cell_gone(
            self):
        _, save = self.scene()
        n = 2
        placed = placed_at(n)
        cells = placed.world_cells()
        b = Builder(save)
        self.assertEqual(b._contain_plan(self.ops(cells), what="the farm",
                                         sealing=False, spilling="spill="),
                         [])
        made = farm(n).circuit()
        waters = [cell for cell, state in made.blocks.items()
                  if state.name == "minecraft:water"]
        round_water = sorted(
            {(x + dx, y + dy, z + dz) for x, y, z in waters
             for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, -1, 0),
                                (0, 0, 1), (0, 0, -1))}
            & set(made.roles))
        self.assertEqual(
            round_water,
            sorted([(-1, 0, k) for k in range(-1, n + 1)]
                   + [(-2, 1, k) for k in range(-1, n + 1)]
                   + [(-1, 1, -2), (-1, 1, n + 1)]))
        for local in round_water:
            with self.subTest(gone=local):
                less = dict(cells)
                del less[placed.world_cell(local)]
                with self.assertRaises(Refused) as caught:
                    b._contain_plan(self.ops(less), what="the farm",
                                    sealing=False, spilling="spill=")
                self.assertIn(placed.world_cell(local),
                              [leak.cell for leak in caught.exception.faults])


class Tiling(NamedTuple):
    """``proven.TILINGS``'s entry, as the tiled path reads it."""

    counts: tuple
    placed: tuple
    fillings: tuple


def run_verdicts(n) -> dict:
    """Passes of the farm of ``n`` columns at each of the eight frames over
    every class and residue, pinned to each turned layout's own digest:
    what the writer's tests patch ``proven.VERDICTS`` with. No number of
    the game's is in it."""
    rule = farm(n)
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
            failed=None, rule=f"cane_farm_{n}", family="canes",
            placed=turned.placed_digest(), deterministic=False, launches=2,
            repeats=5, game=proven.GAME_VERSION,
            data_version=proven.DATA_VERSION))
    return {made.layout_digest(): tuple(found)}


def tilings() -> dict:
    """Counts 1, 2 and 3 of the farm's tiling, as each stood in every
    frame: what the tiled write patches ``proven.TILINGS`` with."""
    made = farm(1).circuit()
    placed = tuple(
        (facing, mirrored,
         made.turned(Frame((0, 0, 0), facing, mirrored=mirrored))
         .placed_tiling_digest()) for facing, mirrored in FRAMES)
    counts = tuple((n, farm(n).circuit().layout_digest()) for n in (1, 2, 3))
    return {made.tiling_digest(): Tiling(counts, placed, ())}


class WriteTests(MachineSceneCase):

    def setUp(self):
        super().setUp()
        self.verdicts: dict = {}
        self.played: dict = {}
        self.tilings: dict = {}
        for name, table in (("VERDICTS", self.verdicts),
                            ("PLAYED", self.played), ("CLASSES", {}),
                            ("TILINGS", self.tilings)):
            patcher = mock.patch.object(proven, name, table, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_written_at_run_in_all_eight_frames_and_left_as_written(self):
        """Under passes made for the test, in all eight frames: written at
        ``run``, every cell as planned; ``finish()`` finds nothing of it
        and changes none of its cells."""
        n = 1
        self.verdicts.update(run_verdicts(n))
        for facing, mirrored in FRAMES:
            frame = Frame(AT, facing, mirrored=mirrored)
            with self.subTest(frame=frame):
                _, save = self.scene()
                b = Builder(save)
                placed = farm(n).turned(frame)
                result = b.machine(placed, walk=False)
                self.assertEqual(result.proof.level, "run")
                self.assertEqual(
                    (result.written + result.already, result.block_entities,
                     result.grown),
                    (16 * n + 37, n + 3, 0))
                planned = placed.world_cells()
                standing = {cell: save.get_block(*cell) for cell in planned}
                self.assertEqual({cell: str(state.canonical())
                                  for cell, state in standing.items()},
                                 {cell: str(state)
                                  for cell, state in planned.items()})
                self.assertEqual(placed.verify(save, at_rest=True), [])
                report = b.finish()
                self.assertEqual((report.machines, report.machines_not_at_rest,
                                  report.unsupported, report.machines_checked),
                                 ([], [], [], 1))
                self.assertEqual({cell: save.get_block(*cell)
                                  for cell in planned}, standing)

    def test_verify_reads_a_first_cane_whose_age_moved_as_the_rules(self):
        n = 2
        self.verdicts.update(run_verdicts(n))
        _, save = self.scene()
        placed = farm(n).turned(Frame(AT, "west"))
        Builder(save).machine(placed, walk=False)
        first = placed.world_cell((0, 2, 1))
        save.set_block(*first, "minecraft:sugar_cane[age=9]")
        moved = placed.verify(save)
        self.assertEqual(len(moved), 1)
        self.assertIn(str(first), moved[0])
        self.played[CANE] = frozenset({"age"})
        self.assertEqual(placed.verify(save), [])

    def test_four_columns_are_written_at_tiled(self):
        for n in (1, 2, 3):
            self.verdicts.update(run_verdicts(n))
        self.tilings.update(tilings())
        for frame in (Frame(AT, "south"), Frame(AT, "north", mirrored=True)):
            with self.subTest(frame=frame):
                _, save = self.scene()
                b = Builder(save)
                placed = farm(4).turned(frame)
                result = b.machine(placed, walk=False)
                self.assertEqual(result.proof.level, "tiled",
                                 str(result.proof))
                self.assertEqual(result.written + result.already,
                                 16 * 4 + 37)

    def test_refused_with_no_verdict(self):
        _, save = self.scene()
        b = Builder(save)
        with self.assertRaises(Refused) as caught:
            b.machine(farm(2).turned(Frame(AT, "south")), walk=False)
        self.assertTrue(str(caught.exception).startswith(
            "machine 'cane farm' has not been run in the game as it would "
            "stand here"), str(caught.exception))


if __name__ == "__main__":
    unittest.main()
