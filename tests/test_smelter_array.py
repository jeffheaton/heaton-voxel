"""SmelterArray: the catalog's "auto-smelters", a row of furnaces each fed
at its own two hoppers, emptied by one line of hoppers into a chest
(``craft/build/machines/smelters.py``).

* ``RuleTests`` hold the rule as a value: the cells of the design's table
  (``core-set/group3/DESIGN.md`` 4.1) at counts 1 to 4, written out here;
  at 1, 2 and 3 the cells of the scratch prototype that ran in the game on
  2026-12-01 (``proto/smelter.py``) less the inert casing that file laid
  at ``up=-1``, pinned by layout digest; its tiles, ports and volume,
  nothing held in any block entity; the twin differing in one hopper's
  facing and declaring no tiles; what it refuses as it is made, an ore
  outside ``stock.SMELTS`` named; and what :meth:`describe` says.
* ``ScenarioTests`` hold the scenario the game is asked, step for step,
  and the measures to the arithmetic and to the development run's numbers
  frame by frame.
* ``TickerTests`` hold that no structure of it is ticker-ordered: a
  furnace fed on its three faces is no race (``scenario.ticker_ordered``).
* ``StockTests`` hold ``stock.SMELTS`` to the game's item registry.
* ``WriterTests`` hold ``Builder.machine`` over it on the stone scene:
  written at ``run`` under verdicts made here at counts 1, 2 and 3 in all
  eight frames; and at four units at ``tiled`` under a tiling table made
  here, which with no tiling in the table is refused.

Nothing here reads a shipped verdict: the writer's tests patch the shipped
tables empty, as ``tests/test_machine.py``'s ``WriterCase`` does, so a run
of the game that vendors the ``smelters`` family moves nothing here.
"""

from __future__ import annotations

import copy
import pickle
import unittest
from typing import NamedTuple
from unittest import mock

from heaton_voxel.craft import item_registry
from heaton_voxel.craft.build import Builder
from heaton_voxel.craft.build.machines import proven, scenario, smelters, stock
from heaton_voxel.craft.build.machines.circuit import Port, Tiles
from heaton_voxel.craft.build.machines.proof import proof_of, unit_fillings
from heaton_voxel.craft.build.machines.scenario import (
    FRAMES,
    Holds,
    Put,
    Scenario,
    Snapshot,
    Unchanged,
    Wait,
    Wake,
)
from heaton_voxel.craft.build.machines.smelters import SmelterArray
from heaton_voxel.craft.errors import IllegalBlock, IllegalItem, Refused
from heaton_voxel.craft.geometry import Frame
from heaton_voxel.craft.iteminfo import check_item
from heaton_voxel.craft.style import FROM_PALETTE, Material, Mix
from heaton_voxel.nbt import NBTError
from tests.machine_scene import FLOOR, MachineSceneCase, regions

STONE = "minecraft:stone"
HOPPER = "minecraft:hopper"
COAL = "minecraft:coal"
RAW_IRON = "minecraft:raw_iron"
RAW_GOLD = "minecraft:raw_gold"
RAW_COPPER = "minecraft:raw_copper"
IRON = "minecraft:iron_ingot"
GOLD = "minecraft:gold_ingot"
COPPER = "minecraft:copper_ingot"
VERSION = 5023

#: The layout digest at counts 1, 2 and 3 of ``proto/smelter.py``'s
#: ``array(n)`` less its parts at ``up=-1``, and of its twin
#: (``feed="west"``) at 1, read on 2026-12-01: the cells that ran, but the
#: inert casing under them, which the rule drops. A change reruns the
#: family in the game.
PROTO_LESS_CASING = {
    1: "e257a31074babffc3aa7a92902bb2ecee39efd4d1b3c12c794254d022da467a3",
    2: "b7df33c8f2c897f366aca912dfecb9b3eb1a93af9438c6e87e1a45eabb326ed5",
    3: "da052780b157084fa253b669ee92611d53cf42c85fee2abdbac8cf9a5b13ee7d",
}
PROTO_TWIN_LESS_CASING = (
    "1b762deeb49334f708bc6c4a6d5a26be60bf8f77a16429e7aaacc9efce9352c3")

#: The tiling digest, one at every count.
TILING_DIGEST = (
    "5e95592a49b911b914246955f089ac6816eff8c14f215e44191620f5eab7173c")

#: Each count's scenario digest (``Scenario.digest``), this library's own.
SCENARIO_DIGESTS = {
    1: "1bbdead18844e5b407abdb0145d6ebad6998a3c91bea5a0562d7d394201bf52d",
    2: "78fc96f7996f4eb3905a4bdc29c53f5f0f3a376835ddc2bfa5f34c246eeae32f",
    3: "6f4735cba5eba145cab76c361c79c0b8bfe09a3538fa48c5502b4f200563d49e",
}

#: ``all`` as the development run of 2026-12-01 measured it
#: (``proto/smelter.run1.log``), at counts 1, 2 and 3 in FRAMES order --
#: south, west, north, east, then the same mirrored -- raw iron in every
#: unit; ``first`` was 210 in every one.
RAN_ALL = {
    1: (610,) * 8,
    2: (618, 618, 617, 617, 617, 617, 618, 618),
    3: (626, 626, 624, 624, 624, 624, 626, 626),
}


def array(n: int, casing=STONE, **given) -> SmelterArray:
    return SmelterArray(n, casing=casing, **given)


def table(n: int, twin: bool = False) -> dict:
    """The design's table (4.1), ``{cell: block state text}``, written out
    for ``n`` units; the twin's unit-0 ore hopper into west."""
    cells = {}
    for k in range(n):
        ore_into = "west" if twin and k == 0 else "down"
        cells.update({
            (k, 0, 0): f"{HOPPER}[enabled=true,facing=east]",
            (k, 1, 0): "minecraft:furnace[facing=south,lit=false]",
            (k, 2, 0): f"{HOPPER}[enabled=true,facing={ore_into}]",
            (k, 1, -1): f"{HOPPER}[enabled=true,facing=south]",
            (k, 0, -1): STONE,
        })
    cells[(n, 0, 0)] = ("minecraft:chest[facing=south,type=single,"
                        "waterlogged=false]")
    return cells


def texts(circuit) -> dict:
    return {cell: str(state) for cell, state in circuit.blocks.items()}


def frames(origin) -> list:
    return [Frame(origin, facing, mirrored=mirrored)
            for facing, mirrored in FRAMES]


class RuleTests(unittest.TestCase):

    def test_it_lays_the_cells_of_its_table_at_counts_1_to_4(self):
        for n in (1, 2, 3, 4):
            with self.subTest(n=n):
                circuit = array(n).circuit()
                self.assertEqual(texts(circuit), table(n))
                self.assertEqual(len(circuit.blocks), 5 * n + 1)
                self.assertEqual(circuit.name, "smelter array")

    def test_its_cells_are_the_prototypes_that_ran_less_its_casing_under(self):
        for n, digest in PROTO_LESS_CASING.items():
            with self.subTest(n=n):
                self.assertEqual(array(n).circuit().layout_digest(), digest)
        self.assertEqual(array(1).twin().layout_digest(),
                         PROTO_TWIN_LESS_CASING)

    def test_nothing_is_written_under_it(self):
        for n in (1, 2, 3, 4):
            cells = array(n).circuit().blocks
            self.assertEqual(min(up for _, up, _ in cells), 0, n)

    def test_nothing_is_held_in_any_block_entity(self):
        for n in (1, 3):
            held = array(n).circuit().block_entities
            self.assertEqual(len(held), 4 * n + 1)
            for cell, value in held.items():
                with self.subTest(n=n, cell=cell):
                    self.assertFalse(value.raw)
                    self.assertNotIn("Items", value.intent())

    def test_its_ports_volume_and_casing_and_no_net(self):
        n = 2
        circuit = array(n).circuit()
        expected = {"out": Port("out", (n, 0, 0), "south", "hand",
                                (n, -1, 1))}
        for k in range(n):
            expected[f"ore[{k}]"] = Port(f"ore[{k}]", (k, 2, 0), "up",
                                         "item_in", None)
            expected[f"fuel[{k}]"] = Port(f"fuel[{k}]", (k, 1, -1), "up",
                                          "item_in", None)
        self.assertEqual(dict(circuit.ports), expected)
        self.assertEqual(circuit.nets, ())
        volume = {}
        for k in range(n):
            for cell in ((k, 3, 0), (k, 2, -1), (k, 0, 1), (k, 1, 1)):
                volume[cell] = "access"
        volume[(n, 1, 0)] = volume[(n, 0, 1)] = "access"
        self.assertEqual(dict(circuit.volume), volume)
        self.assertEqual(dict(circuit.roles),
                         {(k, 0, -1): "course" for k in range(n)})
        self.assertEqual(circuit.strokes, ())

    def test_its_named_cells(self):
        rule = array(3)
        self.assertEqual(rule.furnaces, ((0, 1, 0), (1, 1, 0), (2, 1, 0)))
        self.assertEqual(rule.ore_hoppers, ((0, 2, 0), (1, 2, 0), (2, 2, 0)))
        self.assertEqual(rule.fuel_hoppers,
                         ((0, 1, -1), (1, 1, -1), (2, 1, -1)))
        self.assertEqual(rule.line, ((0, 0, 0), (1, 0, 0), (2, 0, 0)))
        self.assertEqual(rule.chest, (3, 0, 0))
        self.assertEqual(rule.count, 3)
        self.assertEqual(SmelterArray.UNITS, (1, 2, 3))

    def test_it_declares_its_tiles_one_tiling_at_every_count(self):
        for n in (1, 2, 3, 4):
            with self.subTest(n=n):
                circuit = array(n).circuit()
                self.assertEqual(circuit.tiles, Tiles(
                    n, (1, 0, 0),
                    tuple(sorted(((0, 0, 0), (0, 1, 0), (0, 2, 0),
                                  (0, 1, -1), (0, 0, -1), (0, 3, 0),
                                  (0, 2, -1), (0, 0, 1), (0, 1, 1)))),
                    ((n, 0, 0), (n, 0, 1), (n, 1, 0)), ()))
                self.assertEqual(circuit.tiling_digest(), TILING_DIGEST)

    def test_another_casing_is_another_tiling(self):
        self.assertNotEqual(
            array(2, "minecraft:stone_bricks").circuit().tiling_digest(),
            TILING_DIGEST)

    def test_the_twin_differs_in_one_hoppers_facing_and_declares_no_tiles(self):
        for n in (1, 2, 3):
            with self.subTest(n=n):
                rule = array(n)
                made, twin = texts(rule.circuit()), texts(rule.twin())
                differs = sorted(cell for cell in made
                                 if made[cell] != twin.get(cell))
                self.assertEqual(differs, [(0, 2, 0)])
                self.assertEqual(sorted(made), sorted(twin))
                self.assertEqual(twin, table(n, twin=True))
                self.assertIsNone(rule.twin().tiles)
                self.assertIsNone(rule.twin().tiling_digest())
                self.assertIsNone(rule.twin().placed_tiling_digest())
                self.assertEqual(rule.twin().name,
                                 "smelter array, the ore hopper turned away")

    def test_the_ore_is_held_to_stock_smelts(self):
        for ore, ingot in stock.SMELTS:
            rule = array(2, ore=ore)
            self.assertEqual((rule.ore, rule.ingot), (ore, ingot))
            self.assertEqual(rule.circuit(), array(2).circuit(),
                             "the ore is the value's, never the layout's")
        self.assertEqual(array(1).ore, RAW_IRON)
        self.assertEqual(array(1, ore="raw_gold").ore, RAW_GOLD)

    def test_an_ore_outside_stock_smelts_is_refused_naming_the_three(self):
        for ore in ("minecraft:stick", "minecraft:iron_ore",
                    "minecraft:iron_ingot", "minecraft:cobblestone"):
            with self.subTest(ore=ore):
                with self.assertRaises(NBTError) as caught:
                    array(1, ore=ore)
                said = str(caught.exception)
                self.assertIn(f"not {ore}", said)
                self.assertIn("minecraft:raw_iron, minecraft:raw_gold or "
                              "minecraft:raw_copper", said)
                self.assertIn("one it cannot smelt stays there and stops "
                              "it", said)
        with self.assertRaises(IllegalItem):
            array(1, ore="minecraft:raw_tin")
        for ore in (None, 3, (RAW_IRON,)):
            with self.subTest(ore=ore):
                with self.assertRaises(TypeError):
                    array(1, ore=ore)

    def test_a_count_of_one_or_more(self):
        self.assertEqual(array(20).count, 20)
        self.assertEqual(array(25).count, 25)
        for count in (0, -1):
            with self.subTest(count=count):
                with self.assertRaises(NBTError) as caught:
                    array(count)
                self.assertIn("1 furnace or more", str(caught.exception))
        for count in (True, 2.0, "2", None):
            with self.subTest(count=count):
                with self.assertRaises(TypeError):
                    array(count)

    def test_at_most_the_furnaces_its_line_carries(self):
        """A hopper passes one item every 8 ticks, 25 in a furnace's 200,
        and every ingot crosses the last one: 25 units are laid, 26 are
        refused saying why."""
        self.assertEqual(SmelterArray.MOST, 25)
        self.assertEqual(SmelterArray.MOST,
                         SmelterArray.COOK // SmelterArray.PERIOD)
        for count in (26, 40):
            with self.subTest(count=count):
                with self.assertRaises(NBTError) as caught:
                    array(count)
                said = str(caught.exception)
                self.assertIn(f"lays 25 furnaces at most, not {count}", said)
                self.assertIn("one item every 8 ticks, 25 in the 200 a "
                              "furnace takes to smelt one", said)
        doc = " ".join(SmelterArray.__doc__.split())
        self.assertIn("so the rule lays 25 furnaces at most", doc)

    def test_a_casing_that_carries_it_is_taken(self):
        for casing in ("minecraft:smooth_stone", "minecraft:stone_bricks",
                       "minecraft:oak_planks", "minecraft:glass"):
            with self.subTest(casing=casing):
                self.assertEqual(array(1, casing).casing.name, casing)

    def test_a_palette_none_a_mix_a_material_or_no_block_is_refused(self):
        for casing in (FROM_PALETTE, None, Mix([(STONE, 1)]),
                       Material("minecraft:stone_bricks"), 3):
            with self.subTest(casing=casing):
                with self.assertRaises(TypeError):
                    array(1, casing)

    def test_a_block_the_game_lacks_or_one_the_role_refuses(self):
        with self.assertRaises(IllegalBlock):
            array(1, "minecraft:stone_brick")
        with self.assertRaises(NBTError) as caught:
            array(1, "minecraft:sand")
        self.assertTrue(str(caught.exception).startswith(
            "SmelterArray refuses casing=minecraft:sand: "),
            str(caught.exception))

    def test_every_argument_but_the_count_is_named(self):
        with self.assertRaises(TypeError):
            SmelterArray(1, STONE)  # noqa: the casing is named
        with self.assertRaises(TypeError):
            SmelterArray(1)

    def test_equal_by_count_casing_and_ore(self):
        self.assertEqual(array(2), array(2, (STONE, {})))
        self.assertEqual(hash(array(2)), hash(array(2, (STONE, {}))))
        self.assertNotEqual(array(2), array(3))
        self.assertNotEqual(array(2), array(2, "minecraft:smooth_stone"))
        self.assertNotEqual(array(2), array(2, ore=RAW_GOLD))
        self.assertEqual(
            repr(array(2)),
            "<SmelterArray count=2 casing=minecraft:stone "
            "ore=minecraft:raw_iron>")

    def test_immutable_copied_as_itself_and_pickled_through_its_constructor(
            self):
        rule = array(2, ore=RAW_COPPER)
        with self.assertRaises(AttributeError):
            rule.count = 3
        with self.assertRaises(AttributeError):
            del rule.count
        self.assertIs(copy.copy(rule), rule)
        self.assertIs(copy.deepcopy(rule), rule)
        again = pickle.loads(pickle.dumps(rule))
        self.assertEqual(again, rule)
        self.assertEqual(again.ore, RAW_COPPER)

    def test_its_circuits_are_built_once_a_value(self):
        rule = array(2)
        self.assertIs(rule.circuit(), rule.circuit())
        self.assertIs(rule.twin(), rule.twin())

    def test_a_placement_is_the_circuits(self):
        rule = array(2)
        self.assertEqual(rule.at(5, 63, 7), rule.circuit().at(5, 63, 7))
        frame = Frame((5, 63, 7), "east", mirrored=True)
        self.assertEqual(rule.turned(frame), rule.circuit().turned(frame))
        self.assertEqual(rule.turned(frame).placed_tiling_digest(),
                         rule.circuit().turned(frame).placed_tiling_digest())

    def test_describe_says_how_it_is_fed_and_what_stops_a_furnace(self):
        said = array(3, ore=RAW_GOLD).describe()
        self.assertTrue(said.startswith(
            "smelter array: 3 furnaces in a row, each fed by hand at its own "
            "two hoppers -- raw gold into the hopper on top of the furnace, "
            "coal into the hopper behind it, one coal for every eight "
            "items"), said)
        for words in ("every gold ingot carried by the line of hoppers",
                      "the chest at the end of the row the line runs to",
                      "Only raw iron, raw gold or raw copper goes into the "
                      "top hoppers",
                      "one it cannot smelt stays there and stops that "
                      "furnace for good",
                      "There is no single intake",
                      "burns its fuel for nothing"):
            self.assertIn(words, said)
        one = array(1).describe()
        self.assertTrue(one.startswith(
            "smelter array: 1 furnace, fed by hand at its two hoppers -- raw "
            "iron into the hopper on top of the furnace, "), one)
        self.assertIn("the line of hoppers under the furnace to the chest",
                      one)
        self.assertIn("goes into the top hopper:", one)
        for word in ("north", "south", "east", "west"):
            self.assertNotIn(word, said)

    def test_describe_given_a_frame_names_the_side_the_chest_is_at(self):
        """The chest is east only facing south unmirrored or north
        mirrored; each frame's words name where its chest stands."""
        rule = array(3)
        for facing, mirrored in FRAMES:
            frame = Frame((7, 64, -2), facing, mirrored=mirrored)
            with self.subTest(facing=facing, mirrored=mirrored):
                unit0 = frame.cell(0, 0, 0)
                chest = frame.cell(*rule.chest)
                dx, dz = chest[0] - unit0[0], chest[2] - unit0[2]
                side = ("east" if dx > 0 else "west" if dx < 0
                        else "south" if dz > 0 else "north")
                self.assertIn(f"to the chest at the {side} end of the row, ",
                              rule.describe(frame))
        self.assertIn("the east end", rule.describe(Frame((0, 0, 0))))
        self.assertIn("the west end", rule.describe(
            Frame((0, 0, 0), "north")))

    def test_the_docstring_says_where_it_came_from_and_what_it_is_honest_about(
            self):
        doc = " ".join(SmelterArray.__doc__.split())
        for words in ("``AbstractFurnaceBlockEntity`` gives each face its "
                      "own slots",
                      "What stops a furnace.",
                      "What it is honest about.",
                      "There is no single intake",
                      "It declares no tiles"):
            self.assertIn(words, doc)
        module = " ".join(smelters.__doc__.split())
        self.assertIn("is the standard furnace arrangement any player "
                      "would name", module)
        self.assertIn("Ours: the shared collecting line under the row, the "
                      "chest at its end, the casing under each fuel hopper, "
                      "and the tiling.", module)


class ScenarioTests(unittest.TestCase):

    def test_its_one_scenario_is_smelt_step_for_step(self):
        """At three units: each unit fed its own of the three recipes."""
        found, = array(3).scenarios()
        chest = (3, 0, 0)
        steps = [Snapshot("rest"), Wake(), Unchanged("rest"),
                 Put((0, 1, -1), COAL, 1), Put((0, 2, 0), RAW_IRON, 3),
                 Put((1, 1, -1), COAL, 1), Put((1, 2, 0), RAW_GOLD, 3),
                 Put((2, 1, -1), COAL, 1), Put((2, 2, 0), RAW_COPPER, 3),
                 Holds(chest, None, 1, within=284, name="first"),
                 Holds(chest, None, 9, within=704, name="all"),
                 Wait(1700),
                 Holds(chest, IRON, 3), Holds(chest, GOLD, 3),
                 Holds(chest, COPPER, 3), Holds(chest, None, 9)]
        for k in range(3):
            steps += [Holds((k, 1, 0), None, 0), Holds((k, 2, 0), None, 0),
                      Holds((k, 1, -1), None, 0), Holds((k, 0, 0), None, 0)]
        steps.append(Unchanged("rest", name="restored"))
        self.assertEqual(found, Scenario("smelt", tuple(steps)))
        self.assertEqual(found.steps, tuple(steps))

    def test_unit_k_is_fed_the_k_mod_3_th_ore_whatever_the_value_names(self):
        found, = array(4, ore=RAW_COPPER).scenarios()
        fed = [(step.at, step.item) for step in found.steps
               if isinstance(step, Put) and step.item != COAL]
        self.assertEqual(fed, [((0, 2, 0), RAW_IRON), ((1, 2, 0), RAW_GOLD),
                               ((2, 2, 0), RAW_COPPER), ((3, 2, 0), RAW_IRON)])
        held = [(step.item, step.count) for step in found.steps
                if isinstance(step, Holds) and step.at == (4, 0, 0)
                and step.name is None]
        self.assertEqual(held, [(IRON, 6), (GOLD, 3), (COPPER, 3),
                                (None, 12)])

    def test_its_scenarios_are_pinned(self):
        for n, digest in SCENARIO_DIGESTS.items():
            with self.subTest(n=n):
                found, = array(n).scenarios()
                self.assertEqual(found.digest(), digest)
                self.assertEqual(len(found.steps), 8 + 2 * n + 4 * n
                                 + len({k % 3 for k in range(n)}))

    def test_its_windows_are_the_designs(self):
        for n in (1, 2, 3, 7):
            found, = array(n).scenarios()
            windows = {step.name: step.within for step in found.steps
                       if getattr(step, "name", None) in ("first", "all")}
            self.assertEqual(windows, {"first": 260 + 8 * n,
                                       "all": 680 + 8 * n})

    def test_its_measures_are_the_arithmetic_and_what_the_game_gave(self):
        for n, ran in RAN_ALL.items():
            rule = array(n)
            for (facing, mirrored), all_ in zip(FRAMES, ran):
                frame = Frame((3, 64, -9), facing, mirrored=mirrored)
                with self.subTest(n=n, facing=facing, mirrored=mirrored):
                    self.assertEqual(list(rule.measures(frame).items()),
                                     [("first", 210), ("all", all_)])
        self.assertEqual(array(3).measures(), {"first": 210, "all": 626})

    def test_all_lies_between_seven_and_eight_ticks_a_hop(self):
        for n in (1, 2, 3, 4, 9, 24, 25):
            for facing, mirrored in FRAMES:
                found = array(n).measures(Frame((0, 0, 0), facing,
                                                mirrored=mirrored))
                self.assertIn(found["all"],
                              (610 + 7 * (n - 1), 610 + 8 * (n - 1)))
                self.assertEqual(found["first"], 210)

    def test_at_25_units_the_measures_and_windows_hold(self):
        """The most the rule lays: a tick model of the line (the
        checker's, ``HopperBlockEntity``'s cooldowns, which gives the run's
        610, 617 or 618 and 624 or 626 at 1 to 3) puts ``all`` at 778 in
        the frames of 7 and 802 in the frames of 8, the arithmetic's, and
        later than it only from 26 units; both inside the window."""
        rule = array(25)
        found = {rule.measures(Frame((0, 0, 0), facing,
                                     mirrored=mirrored))["all"]
                 for facing, mirrored in FRAMES}
        self.assertEqual(found, {778, 802})
        smelt, = rule.scenarios()
        window = {step.name: step.within for step in smelt.steps
                  if getattr(step, "name", None) == "all"}
        self.assertEqual(window, {"all": 880})
        self.assertLess(max(found), window["all"])

    def test_its_cases_are_the_array_to_pass_and_one_units_twin_to_fail(self):
        rule = array(1)
        scenarios = rule.scenarios()
        self.assertEqual(rule.cases(), (
            ("smelter_array_1", rule.circuit(), scenarios, "pass"),
            ("smelter_array_1_twin", rule.twin(), scenarios, "fail")))
        three = array(3)
        self.assertEqual(three.cases(), (
            ("smelter_array_3", three.circuit(), three.scenarios(), "pass"),))


class TickerTests(unittest.TestCase):

    def test_its_structures_are_not_ticker_ordered(self):
        for n in (1, 2, 3, 4):
            rule = array(n)
            for circuit in (rule.circuit(), rule.twin()):
                with self.subTest(n=n, name=circuit.name):
                    self.assertIsNone(scenario.ticker_ordered(
                        circuit.to_schematic(VERSION)))

    def test_nor_is_one_turned(self):
        for frame in frames((0, 64, 0)):
            with self.subTest(frame=frame):
                placed = array(3).turned(frame)
                self.assertIsNone(scenario.ticker_ordered(
                    placed.to_schematic(VERSION)))


class StockTests(unittest.TestCase):

    def test_smelts_is_the_three_raw_ores_each_with_its_ingot(self):
        self.assertEqual(stock.SMELTS, ((RAW_IRON, IRON), (RAW_GOLD, GOLD),
                                        (RAW_COPPER, COPPER)))
        self.assertEqual(stock.SMELTS[0], (stock.SMELTABLE, stock.SMELTED))
        self.assertIn("SMELTS", stock.__all__)

    def test_each_is_an_item_both_games_have_stacking_to_64(self):
        for pair in stock.SMELTS:
            for value in pair:
                with self.subTest(value=value):
                    self.assertIn(value, item_registry.ITEM_IDS)
                    self.assertEqual(check_item(value), value)
                    for version in item_registry.VERSIONS:
                        self.assertEqual(
                            check_item(value, data_version=version), value)
                        self.assertEqual(item_registry.max_stack_size(
                            value, version), 64)


class Tiling(NamedTuple):
    """``proven.TILINGS``'s entry, as the tiled path reads it
    (``proof.py``'s module docstring)."""

    counts: tuple
    placed: tuple
    fillings: tuple


class WriterTests(MachineSceneCase):
    """``Builder.machine`` over the array on the stone scene, the shipped
    verdict, play, class and tiling tables patched empty."""

    #: Where it stands: the floor block under unit 0's collecting hopper,
    #: on the scene's top course.
    AT = (20, FLOOR, 20)

    def setUp(self):
        super().setUp()
        for name in ("VERDICTS", "PLAYED", "CLASSES", "TILINGS"):
            patcher = mock.patch.object(proven, name, {}, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)

    @staticmethod
    def verdicts(rule: SmelterArray) -> dict:
        """A pass of ``smelt`` for ``rule`` at each of the eight frames, at
        every site -- it holds no dust and no piston -- each pinned to its
        turned layout's own digest, as a run of the game would pin it."""
        made = rule.circuit()
        smelt, = rule.scenarios()
        found = []
        for facing, mirrored in FRAMES:
            turned = made.turned(Frame((0, 0, 0), facing, mirrored=mirrored))
            found.append(proven.Verdict(
                facing=facing, mirrored=mirrored, outcome="pass",
                classes=proven.ALL_CLASSES, seams=frozenset(),
                positional=False, scenarios=("smelt",),
                scenario_digests=(smelt.digest(),), failed=None,
                rule=f"smelter_array_{rule.count}", family="smelters",
                placed=turned.placed_digest(), deterministic=True,
                launches=2, repeats=5, game=proven.GAME_VERSION,
                data_version=proven.DATA_VERSION))
        return {made.layout_digest(): tuple(found)}

    @staticmethod
    def tilings() -> dict:
        """The tiling of counts 1, 2 and 3, each standing at every frame
        as its own turn of the tiling, no fillings: its units hold no
        items."""
        made = array(1).circuit()
        placed = tuple(
            (facing, mirrored, made.turned(Frame(
                (0, 0, 0), facing, mirrored=mirrored)).placed_tiling_digest())
            for facing, mirrored in FRAMES)
        counts = tuple((n, array(n).circuit().layout_digest())
                       for n in SmelterArray.UNITS)
        return {made.tiling_digest(): Tiling(counts, placed, ())}

    def write(self, b, placed, rule):
        return b.machine(placed, doorstep=placed.world_cell(
            (rule.count, -1, 1)))

    def assertWrittenAsPlanned(self, b, save, placed, rule, result):
        n = rule.count
        self.assertEqual((result.written, result.already, result.cleared,
                          result.block_entities, result.entities),
                         (5 * n + 1, 0, 0, 4 * n + 1, 0))
        self.assertEqual(result.strokes, ())
        for cell, state in placed.world_cells().items():
            self.assertEqual(save.get_block(*cell).canonical(), state, cell)
        self.assertEqual(placed.verify(save, at_rest=True), [])
        finished = b.finish()
        self.assertEqual((finished.machines, finished.machines_not_at_rest,
                          finished.machines_checked), ([], [], 1))
        self.assertEqual(placed.verify(save, at_rest=True), [])

    def test_it_is_written_at_run_in_all_eight_frames(self):
        """Counts 1, 2 and 3, each under its own verdicts, at every frame:
        written at ``run``, every cell as planned, nothing cleared, every
        block entity its rule's, no fault through ``finish()``."""
        for n in SmelterArray.UNITS:
            rule = array(n)
            table = self.verdicts(rule)
            for frame in frames(self.AT):
                with self.subTest(n=n, frame=frame):
                    _, save = self.scene()
                    b = Builder(save, verdicts=table)
                    placed = rule.turned(frame)
                    result = self.write(b, placed, rule)
                    self.assertEqual(
                        (result.proof.level, result.proof.digest,
                         result.proof.facing, result.proof.mirrored),
                        ("run", rule.circuit().layout_digest(),
                         frame.facing, frame.mirrored), str(result.proof))
                    self.assertWrittenAsPlanned(b, save, placed, rule, result)

    def test_four_units_are_written_at_tiled_under_a_tiling_table(self):
        """Four units, a count the game never ran, under the verdicts of
        counts 1, 2 and 3 and a tiling table made here: ``tiled`` in every
        frame, written as planned."""
        table = {}
        for n in SmelterArray.UNITS:
            table.update(self.verdicts(array(n)))
        rule = array(4)
        with mock.patch.object(proven, "TILINGS", self.tilings(),
                               create=True):
            for frame in frames(self.AT):
                with self.subTest(frame=frame):
                    _, save = self.scene()
                    b = Builder(save, verdicts=table)
                    placed = rule.turned(frame)
                    result = self.write(b, placed, rule)
                    self.assertEqual(result.proof.level, "tiled",
                                     str(result.proof))
                    self.assertWrittenAsPlanned(b, save, placed, rule, result)

    def test_four_units_with_no_tiling_in_the_table_are_refused(self):
        """The same verdicts and no tiling: four units are a layout the game
        never ran, ``static``, which the default proof refuses, nothing
        written."""
        table = {}
        for n in SmelterArray.UNITS:
            table.update(self.verdicts(array(n)))
        rule = array(4)
        directory, save = self.scene()
        b = Builder(save, verdicts=table)
        placed = rule.at(*self.AT)
        save.save()
        before = regions(directory)
        drawn = b.rng.getstate()
        with self.assertRaises(Refused):
            self.write(b, placed, rule)
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)

    def test_with_no_verdict_it_is_written_at_static_said_out_loud(self):
        """No verdict at all -- a casing, say, the game never ran: the
        default proof refuses it, nothing written, and ``proof="static"``
        writes it, since it holds no signal source and no net to declare,
        its result naming among what it did not judge where items go
        outside its declared item nets, the route from each furnace to the
        chest; ``finish()`` finds no fault in it. The two farms are refused
        even there, since with no declared net what reaches what is not
        judged (``tests/test_gourd_farm.py`` holds the gourd farm to it)."""
        rule = array(2)
        directory, save = self.scene()
        b = Builder(save)
        placed = rule.at(*self.AT)
        save.save()
        before = regions(directory)
        drawn = b.rng.getstate()
        with self.assertRaises(Refused):
            self.write(b, placed, rule)
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)
        result = b.machine(placed, doorstep=placed.world_cell((2, -1, 1)),
                           proof="static")
        self.assertEqual((result.proof.level, result.written),
                         ("static", 11))
        self.assertTrue(any(line.startswith(
            "where items go outside the circuit's declared item nets")
            for line in result.unjudged), result.unjudged)
        finished = b.finish()
        self.assertEqual((finished.machines, finished.machines_checked),
                         ([], 1))


class ProofTests(unittest.TestCase):
    """The tiled path over the array itself (``proof.proof_of``), with the
    writer left out: four units under the verdicts of counts 1, 2 and 3
    and the tiling table :meth:`WriterTests.tilings` makes."""

    def look(self, frame, tilings):
        placed = array(4).turned(frame)
        low, high = placed.box(volume=False)
        table = {}
        for n in SmelterArray.UNITS:
            table.update(WriterTests.verdicts(array(n)))
        return proof_of(
            placed.layout_digest(), facing=frame.facing,
            mirrored=frame.mirrored, placed=placed.placed_digest(),
            reference=placed.corner(),
            size=tuple(top - bottom + 1 for bottom, top in zip(low, high)),
            world_version=proven.DATA_VERSION, verdicts=table,
            tiling=placed.tiling_digest(),
            placed_tiling=placed.placed_tiling_digest(),
            tiles=(4, unit_fillings(placed)), tilings=tilings)

    def test_four_units_are_tiled_in_every_frame(self):
        for frame in frames((20, FLOOR, 20)):
            with self.subTest(frame=frame):
                found = self.look(frame, WriterTests.tilings())
                self.assertEqual((found.level, found.reason), ("tiled", ""),
                                 str(found))
                self.assertIn("this count, 4, did not run", str(found))

    def test_with_no_tiling_four_units_are_static(self):
        found = self.look(Frame((20, FLOOR, 20)), {})
        self.assertEqual(found.level, "static", str(found))


class ExportTests(unittest.TestCase):

    def test_the_module_exports_its_rule(self):
        self.assertEqual(smelters.__all__, ["SmelterArray"])


if __name__ == "__main__":
    unittest.main()
