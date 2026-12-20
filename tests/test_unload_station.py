"""UnloadStation, the later track's group 11 rule of the family ``unloads``
(DESIGN.md 4.1): the unloading stop of the catalog's "storage hall,
unloading station".

Held here, with no game: the layout cell for cell against 4.1's table,
transcribed here state by state, at 1, 2, 3 and 12 units, with its cart at
home holding ``SAMPLE``, its roles, ports, nets, volume, block entities,
track and tiles; the twin's one difference, Rb turned round; the static
signal model reading the rule and the twin at rest in every frame, and
the detector settled with H empty and holding one item (K2 0 both ways,
the torch dark); the cargo route from H to the chest judged and reached;
each refusal; the scenario step for step; the measured table and the
bound built on it; ``describe()`` and ``use()``; and that the module
spells no entity's id. The measures are S6's development run's record
(``s6unload``, 2026-12-16: the rule as built through the probe's own
compile, counts 1, 2, 3 and 12 and the twin at 1, all eight frames, five
executions each, one trace a frame), not a formula; the steward's
``unloads`` run pins the game's own.
"""

from __future__ import annotations

import copy
import os
import pickle
import re
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from heaton_voxel.craft import item_registry, redstone  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.build.machines import proven, unload  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import HAND  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FRAMES,
    Expect,
    Holds,
    Present,
    Press,
    Snapshot,
    Still,
    Unchanged,
    Wait,
    Wake,
)
from heaton_voxel.craft.build.machines.unload import (  # noqa: E402
    UnloadStation,
)
from heaton_voxel.craft.contents import Contents, Occupant, Stack  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.style import FROM_PALETTE, Material, Mix  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402

_TOOLS = os.path.join(ROOT, "tools")


def _probe():
    # The tools import their siblings by bare name, as they do when run as
    # scripts; tools/ is on the path only for that.
    sys.path.insert(0, _TOOLS)
    try:
        import probe_machines
    finally:
        sys.path.remove(_TOOLS)
    return probe_machines


pm = _probe()

STONE = "minecraft:stone"
ANDESITE = "minecraft:andesite"
REDSTONE = "minecraft:redstone_block"
IRON = "minecraft:iron_ingot"
GOLD = "minecraft:gold_ingot"
DUST = "minecraft:redstone"
BUTTON = "minecraft:stone_button[face=floor,facing=east,powered=false]"
STOP = ("minecraft:powered_rail[powered=false,shape=east_west,"
        "waterlogged=false]")
BOOST = ("minecraft:powered_rail[powered=true,shape=east_west,"
         "waterlogged=false]")
RAIL = "minecraft:rail[shape=east_west,waterlogged=false]"
HOPPER = "minecraft:hopper[enabled=true,facing=south]"
CHEST = "minecraft:chest[facing=south,type=single,waterlogged=false]"
K1 = "minecraft:comparator[facing=south,mode=compare,powered=false]"
K2 = "minecraft:comparator[facing=north,mode=subtract,powered=false]"
K3 = "minecraft:comparator[facing=east,mode=subtract,powered=true]"
TORCH = "minecraft:redstone_wall_torch[facing=south,lit=false]"


def repeater(facing, delay=1) -> str:
    """A repeater as the game spells it: ``facing`` its input side."""
    return (f"minecraft:repeater[delay={delay},facing={facing},locked=false,"
            f"powered=false]")


#: The cart's type, as the contents value names it: never spelled here.
CART = Occupant.minecart("chest").kind
KEY = f"placed:1,0,0:{CART}"

#: What S6's development run measured (``s6unload``), ticks from each
#: press, the same in every frame and copy.
MEASURES = {
    1: {"arrived": 19, "all_in_chest": 235, "home": 268,
        "away_empty": 24, "home_empty": 24},
    2: {"arrived": 31, "all_in_chest": 247, "home": 291,
        "away_empty": 35, "home_empty": 35},
    3: {"arrived": 44, "all_in_chest": 260, "home": 317,
        "away_empty": 48, "home_empty": 48},
    12: {"arrived": 156, "all_in_chest": 372, "home": 541,
         "away_empty": 160, "home_empty": 160},
}


def station(n=1, **given) -> UnloadStation:
    return UnloadStation(n, **given)


def table(n, twin=False) -> dict:
    """4.1's layout at ``n`` units, written out from its table, ``{cell:
    state text}``: CartStation's line and floor course, the trench under
    the far stop, casing under each diode, and Rb toward north for the
    twin."""
    L = 5 * n + 2
    cells = {}
    for x in range(L + 2):
        for z in (-1, 0, 1):
            cells[(x, -1, z)] = STONE
    for k in range(n):
        cells[(4 + 5 * k, -1, 0)] = REDSTONE
    cells[(0, 0, 0)] = cells[(L + 1, 0, 0)] = STONE
    cells[(0, 1, 0)] = cells[(L + 1, 1, 0)] = BUTTON
    for x in range(1, L + 1):
        cells[(x, 0, 0)] = RAIL
    for k in range(n):
        cells[(4 + 5 * k, 0, 0)] = BOOST
    cells[(1, 0, 0)] = cells[(L, 0, 0)] = STOP
    trench = {
        (L, -1, 0): HOPPER,
        (L, -1, 1): CHEST,
        (L, -1, -1): K1,
        (L, -1, -2): STONE,
        (L + 1, -1, -2): repeater("west"),
        (L, -1, -3): repeater("south"),
        (L, -1, -4): STONE,
        (L + 1, -1, -4): repeater("west"),
        (L + 2, -1, -4): STONE,
        (L + 2, -1, -3): repeater("south" if twin else "north", 4),
        (L + 2, -1, -2): K2,
        (L + 3, -1, -1): REDSTONE,
        (L + 2, -1, -1): K3,
        (L + 1, -1, -1): STONE,
        (L + 1, -1, 0): TORCH,
    }
    cells.update(trench)
    for cell in ((L, -1, -1), (L + 1, -1, -2), (L, -1, -3), (L + 1, -1, -4),
                 (L + 2, -1, -3), (L + 2, -1, -2), (L + 2, -1, -1)):
        cells[(cell[0], -2, cell[2])] = STONE
    return cells


def texts(circuit) -> dict:
    return {cell: str(state) for cell, state in circuit.blocks.items()}


def frames() -> list:
    return [Frame((0, 0, 0), facing, mirrored=mirrored)
            for facing, mirrored in FRAMES]


def view(placed, *, hopper=None, chest=True) -> PlanView:
    """The placed circuit alone in air, its block entities as written, H
    holding ``hopper`` where given; with ``chest=False``, the chest's cell
    left out, so that H feeds nothing."""
    cells = placed.world_cells()
    tiles = {cell: held.tag()
             for cell, held in placed.world_block_entities().items()}
    if not chest:
        gone = [cell for cell, state in cells.items()
                if state.name == "minecraft:chest"]
        for cell in gone:
            del cells[cell]
            tiles.pop(cell, None)
    if hopper is not None:
        (cell,) = [cell for cell, state in cells.items()
                   if state.name == "minecraft:hopper"]
        tiles[cell] = Contents.hopper(hopper, cooldown=0).tag()
    return PlanView.of(cells, block_entities=tiles)


class LayoutTests(unittest.TestCase):

    def test_it_lays_4_1s_table_cell_for_cell(self):
        for n in UnloadStation.UNITS:
            with self.subTest(n=n):
                made = station(n)
                self.assertEqual(texts(made.circuit()), table(n))
                self.assertEqual(texts(made.twin()), table(n, twin=True))

    def test_its_blocks_and_box(self):
        for n in range(1, 13):
            made = station(n)
            L = made.rails
            with self.subTest(n=n):
                self.assertEqual(L, 5 * n + 2)
                self.assertEqual(len(made.circuit().blocks), 20 * n + 35)
                self.assertEqual(made.circuit().bounds(),
                                 ((0, -2, -4), (L + 3, 1, 1)))

    def test_its_cart_rests_at_home_holding_the_sample(self):
        for n in (1, 12):
            rule = station(n)
            made = rule.circuit()
            with self.subTest(n=n):
                self.assertEqual(dict(made.occupants), {
                    rule.HOME: Occupant.minecart("chest", [
                        Stack(IRON, 16), Stack(GOLD, 8), Stack(DUST, 3)])})
                (track,) = made.tracks
                self.assertEqual((track.cart, track.stops),
                                 (rule.HOME, (rule.HOME, rule.away)))
                self.assertEqual(rule.SAMPLE, (
                    Stack(IRON, 16), Stack(GOLD, 8), Stack(DUST, 3)))
                self.assertEqual((rule.cart, rule.key), (CART, KEY))

    def test_its_roles_ports_nets_volume_and_block_entities(self):
        rule = station(2)
        made = rule.circuit()
        L = rule.rails
        self.assertEqual(L, 12)
        stone = {cell for cell, text in table(2).items() if text == STONE}
        self.assertEqual(set(dict(made.roles)), stone)
        self.assertEqual(set(dict(made.roles).values()), {"line"})
        ports = made.ports
        self.assertEqual(
            tuple(ports["send_away"]),
            ("send_away", (0, 1, 0), "up", HAND, (1, -1, -1), True))
        self.assertEqual(
            tuple(ports["send_home"]),
            ("send_home", (L + 1, 1, 0), "up", HAND, (L + 1, -1, 1), True))
        self.assertEqual(sorted(tuple(net) for net in made.nets), [
            ("cargo", ((L, -1, 0),), ((L, -1, 1),), None, "items"),
            ("send_away", ((0, 1, 0),), ((1, 0, 0),), None, "signal"),
            ("send_home", ((L + 1, 1, 0),), ((L, 0, 0),), None, "signal")])
        self.assertEqual(made.strokes, ())
        clear = {(L, 0, -1), (L, 0, -2), (L + 1, 0, -2), (L, 0, -3),
                 (L, 0, -4), (L + 1, 0, -4), (L + 2, 0, -4), (L + 2, 0, -3),
                 (L + 2, 0, -2), (L + 3, 0, -1), (L + 2, 0, -1),
                 (L + 1, 0, -1)}
        self.assertEqual(dict(made.volume), {
            **{(x, 1, 0): "access" for x in range(1, L + 1)},
            (L, 0, 1): "access",
            **{cell: "clear" for cell in clear}})
        self.assertEqual(dict(made.block_entities), {
            (L, -1, 0): Contents.hopper((), cooldown=0),
            (L, -1, 1): Contents.chest(()),
            (L, -1, -1): Contents.comparator(0),
            (L + 2, -1, -2): Contents.comparator(0),
            (L + 2, -1, -1): Contents.comparator(15)})
        self.assertEqual(dict(rule.detector)["torch"], (L + 1, -1, 0))
        self.assertEqual((rule.hopper, rule.chest, rule.torch),
                         ((L, -1, 0), (L, -1, 1), (L + 1, -1, 0)))

    def test_its_twin_differs_in_rb_alone(self):
        rule, twin = station(1).circuit(), station(1).twin()
        mine, theirs = texts(rule), texts(twin)
        self.assertEqual(set(mine), set(theirs))
        self.assertEqual([cell for cell in mine
                          if mine[cell] != theirs[cell]], [(9, -1, -3)])
        self.assertEqual(theirs[(9, -1, -3)], repeater("south", 4))
        self.assertIsNone(twin.tiles)
        self.assertEqual((twin.nets, twin.ports, dict(twin.volume),
                          dict(twin.occupants)),
                         (rule.nets, rule.ports, dict(rule.volume),
                          dict(rule.occupants)))
        self.assertEqual(twin.name,
                         "unload station, its late repeater turned round")


class TilingTests(unittest.TestCase):

    def test_one_tiling_digest_at_counts_1_to_12(self):
        found = {n: station(n).circuit().tiling_digest()
                 for n in range(1, 13)}
        self.assertEqual(len(set(found.values())), 1)
        self.assertEqual(len({found[1], found[2], found[3]}), 1)

    def test_the_unit_is_five_rails_and_the_tail_the_far_stop_and_trench(
            self):
        for n in (1, 2, 3):
            rule = station(n)
            tiles = rule.circuit().tiles
            L = rule.rails
            with self.subTest(n=n):
                self.assertEqual((tiles.count, tiles.step), (n, (5, 0, 0)))
                self.assertEqual(tiles.unit, tuple(sorted(
                    [(x, -1, z) for x in range(2, 7) for z in (-1, 0, 1)]
                    + [(x, 0, 0) for x in range(2, 7)]
                    + [(x, 1, 0) for x in range(2, 7)])))
                cells = (set(rule.circuit().blocks)
                         | set(dict(rule.circuit().volume)))
                self.assertEqual(set(tiles.tail),
                                 {c for c in cells if c[0] >= L})
                # The head, with the cart and its load, is the same at
                # every count.
                self.assertEqual(
                    {c for c in cells if c[0] < 2},
                    {c for c in set(station(1).circuit().blocks)
                     | set(dict(station(1).circuit().volume)) if c[0] < 2})

    def test_a_casing_moves_the_tiling(self):
        self.assertNotEqual(station(1).circuit().tiling_digest(),
                            station(1, casing=ANDESITE).circuit()
                            .tiling_digest())


class SignalTests(unittest.TestCase):
    """The static signal model -- the oracle here, which
    ``fixtures/redstone.json`` holds to the game."""

    def test_rule_and_twin_at_rest_at_every_count_and_frame(self):
        made = [station(n).circuit()
                for n in range(1, UnloadStation.MOST + 1)]
        made.append(station(1).twin())
        for circuit in made:
            for frame in frames():
                placed = circuit.turned(frame)
                report = redstone.rest_state(view(placed))
                with self.subTest(circuit=circuit.name, frame=frame):
                    self.assertEqual((report.faults, report.jammed),
                                     ((), ()))
                    cells = placed.world_cells()
                    self.assertEqual(
                        sorted({cells[entry.cell].name
                                for entry in report.unjudged}),
                        ["minecraft:redstone_block",
                         "minecraft:stone_button"])

    def settled(self, circuit, hopper):
        placed = circuit.at(0, 63, 0)
        rule = station(1)
        found = redstone.settle(view(placed, hopper=hopper, chest=False),
                                list(placed.world_cells()))
        outputs = dict(found.outputs)
        at = {name: placed.world_cell(cell)
              for name, cell in rule.detector.items()}
        return found, outputs, at

    def test_the_detector_settles_dark_with_h_empty_and_holding_one(self):
        # The chest is left out of the view: the model counts no items, so
        # a hopper facing a container moves items "on its own" and every
        # comparator reading it is unknown whatever it holds; with nothing
        # to feed, H's contents stand still and K1 reads them.
        for circuit in (station(1).circuit(), station(1).twin()):
            for hopper, k1 in (((), 0), ([Stack(IRON, 1)], 1)):
                found, outputs, at = self.settled(circuit, hopper)
                with self.subTest(circuit=circuit.name, hopper=hopper):
                    self.assertEqual(outputs[at["k1"]], k1)
                    self.assertEqual(outputs[at["k2"]], 0)
                    self.assertEqual(outputs[at["k3"]], 15)
                    states = found.states
                    self.assertEqual(states[at["torch"]].properties["lit"],
                                     "false")
                    self.assertEqual(
                        states[at["hopper"]].properties["enabled"], "true")
                    # The prompt copy and the late one both up while H holds
                    # anything; in the twin the late copy never reaches K2.
                    for name in ("ra", "rc", "rd"):
                        self.assertEqual(
                            states[at[name]].properties["powered"],
                            "true" if k1 else "false")
                    late = k1 and not circuit.name.endswith("round")
                    self.assertEqual(states[at["rb"]].properties["powered"],
                                     "true" if late else "false")

    def test_with_the_chest_the_model_calls_k1_unknown(self):
        # What the whole circuit reads as: the cargo net, judged over the
        # whole of it, is unjudged, since K1 reads H; the rule is written
        # at run or tiled only (4.1's proof).
        placed = station(1).circuit().at(0, 63, 0)
        found = redstone.settle(view(placed), list(placed.world_cells()))
        k1 = placed.world_cell(station(1).detector["k1"])
        self.assertIsInstance(dict(found.outputs)[k1], redstone.Unknown)

    def test_the_cargo_route_from_h_to_the_chest_is_judged_and_reached(self):
        for frame in frames():
            placed = station(1).circuit().turned(frame)
            (net,) = [n for n in placed.world_nets() if n.kind == "items"]
            # The net's own containers, the detector read as it stands:
            # its torch written dark, H enabled.
            cells = [*net.sources, *net.sinks]
            report = redstone.item_routes(view(placed), cells,
                                          [(net.name, net.sources,
                                            net.sinks)])
            with self.subTest(frame=frame):
                (route,) = report.routes
                self.assertIs(route.reached, True)
                self.assertEqual((route.source, route.sink),
                                 (net.sources[0], net.sinks[0]))
                self.assertEqual(report.findings, ())

    def test_a_button_pressed_by_the_model_powers_its_stop_alone(self):
        rule = station(2)
        cells = dict(rule.circuit().blocks)
        for button, stop, other in ((rule.HOME_BUTTON, rule.HOME, rule.away),
                                    (rule.away_button, rule.away,
                                     rule.HOME)):
            pressed = dict(cells)
            pressed[button] = cells[button].with_properties(powered="true")
            states = redstone.settle(PlanView.of(pressed), [
                cell for cell in pressed
                if cell not in rule.detector.values()]).states
            with self.subTest(button=button):
                self.assertEqual(states[stop].properties["powered"], "true")
                self.assertEqual(states[other].properties["powered"],
                                 "false")


class RefusalTests(unittest.TestCase):

    def test_one_to_twelve_build_and_thirteen_is_refused(self):
        self.assertEqual(UnloadStation.MOST, 12)
        self.assertEqual(UnloadStation.UNITS, (1, 2, 3, 12))
        for n in range(1, 13):
            self.assertEqual(station(n).count, n)
        self.assertEqual(UnloadStation().count, 1)
        with self.assertRaises(NBTError) as caught:
            station(13)
        self.assertEqual(
            str(caught.exception),
            "UnloadStation lays 12 units at most, not 13: an unridden cart "
            "travels only through chunks that tick, so the line is kept to "
            "the longest the game was asked of, 62 rails. Lay two stations, "
            "each with its own cart, buttons and chest")
        with self.assertRaises(NBTError):
            station(0)
        for count in (True, "3", 1.0, None):
            with self.subTest(count=count):
                with self.assertRaises(TypeError):
                    station(count)

    def test_a_load_is_no_parameter(self):
        for load in (UnloadStation.SAMPLE, (), [Stack(IRON, 64)] * 27):
            with self.subTest(load=load):
                with self.assertRaises(TypeError) as caught:
                    station(1, load=load)
                self.assertTrue(str(caught.exception).startswith(
                    "UnloadStation takes no load=: its cart is always "
                    "written holding UnloadStation.SAMPLE"),
                    str(caught.exception))
        with self.assertRaises(TypeError) as caught:
            station(1, kinds=3)
        self.assertIn("'kinds'", str(caught.exception))

    def test_a_casing_that_carries_no_signal_is_refused_by_name(self):
        for casing in ("minecraft:glass", "minecraft:glowstone"):
            with self.subTest(casing=casing):
                with self.assertRaises(NBTError) as caught:
                    station(1, casing=casing)
                words = str(caught.exception)
                self.assertTrue(words.startswith(
                    f"UnloadStation refuses casing={casing}: it carries no "
                    f"signal"), words)

    def test_a_casing_that_cannot_play_the_line_is_refused(self):
        for casing in ("minecraft:oak_stairs", "minecraft:sand", REDSTONE):
            with self.subTest(casing=casing):
                with self.assertRaises(NBTError) as caught:
                    station(1, casing=casing)
                self.assertTrue(str(caught.exception).startswith(
                    f"UnloadStation refuses casing={casing}"),
                    str(caught.exception))

    def test_a_mix_a_material_and_no_block(self):
        for casing in (Mix([(STONE, 1)]), Material(STONE), FROM_PALETTE,
                       None, 7):
            with self.subTest(casing=casing):
                with self.assertRaises(TypeError):
                    station(1, casing=casing)

    def test_stone_unless_said_and_andesite_taken(self):
        self.assertEqual(station(1).casing.name, STONE)
        self.assertEqual(station(1, casing=ANDESITE).casing.name, ANDESITE)


class ScenarioTests(unittest.TestCase):

    def expected(self, n) -> list:
        L = 5 * n + 2
        wait = {name: ticks + 20 for name, ticks in MEASURES[
            min(u for u in UnloadStation.UNITS if u >= n)].items()}
        resting = {"key": KEY, "resting": True}
        home, away = (1, 0, 0), (L, 0, 0)
        kinds = ((IRON, 16), (GOLD, 8), (DUST, 3))
        return [
            Snapshot("rest"), Wake(), Unchanged("rest", name="at_rest"),
            Present(CART, home, home, resting, count=1, name="waiting"),
            *[Holds(None, item, total, entity=KEY) for item, total in kinds],
            Press((0, 1, 0)),
            Present(CART, away, away, {"key": KEY}, count=1,
                    within=wait["arrived"], name="arrived"),
            Holds((L, -1, 1), IRON, 16, within=wait["all_in_chest"]),
            Holds((L, -1, 1), GOLD, 8, within=wait["all_in_chest"]),
            Holds((L, -1, 1), DUST, 3, within=wait["all_in_chest"],
                  name="all_in_chest"),
            Still(timeout=wait["home"], name="home", entities=(CART,)),
            Present(CART, home, home, resting, count=1, name="home_again"),
            Present(CART, (3, 0, 0), (L + 1, 1, 0), count=0,
                    name="only_home"),
            *[Holds(None, item, 0, entity=KEY) for item, _ in kinds],
            Holds((L, -1, 0), None, 0),
            Expect((L + 1, -1, 0), {"lit": "false"}, name="torch_dark"),
            Expect(away, {"powered": "false"}, name="stop_dark"),
            Expect((L, -1, 0), {"enabled": "true"}, name="hopper_open"),
            Press((0, 1, 0)),
            Still(timeout=wait["away_empty"], name="away_empty",
                  entities=(CART,)),
            Present(CART, away, away, resting, count=1,
                    name="at_away_empty"),
            Wait(60),
            Present(CART, away, away, resting, count=1, name="stays"),
            Press((L + 1, 1, 0)),
            Still(timeout=wait["home_empty"], name="home_empty",
                  entities=(CART,)),
            Present(CART, home, home, resting, count=1,
                    name="at_home_empty")]

    def test_unload_step_for_step_in_4_1s_order(self):
        for n in (1, 2, 3, 5, 12):
            (unloaded,) = station(n).scenarios()
            with self.subTest(n=n):
                self.assertEqual(unloaded.name, "unload")
                self.assertEqual(list(unloaded.steps), self.expected(n))

    def test_the_twin_is_asked_the_same(self):
        self.assertEqual(station(1).twin_scenarios(),
                         station(1).scenarios())

    def test_it_names_no_plan_field_but_entities_through_its_steps(self):
        (scenario,) = station(1).scenarios()
        plan = scenario.plan
        self.assertEqual((plan.environment, plan.dimension, plan.reach,
                          plan.explosive, plan.leaves, plan.trips),
                         ("bench", "minecraft:overworld", 0, False, (), ()))

    def test_its_table_is_the_development_runs_and_its_bound_a_wait(self):
        self.assertEqual({n: dict(row) for n, row
                          in UnloadStation.arithmetic().items()}, MEASURES)
        for n, row in MEASURES.items():
            # The last of the 27 items 216 ticks after the cart arrives.
            self.assertEqual(row["all_in_chest"] - row["arrived"], 8 * 27)
            self.assertEqual(station(n).measures(), {"unload": row})
            self.assertEqual(station(n).bound(), row["home"] + 20)
        for n in range(4, 12):
            self.assertEqual(station(n).measures(), {})
            self.assertEqual(station(n).bound(), MEASURES[12]["home"] + 20)
        self.assertEqual(station(1).bound(3), MEASURES[3]["home"] + 20)
        with self.assertRaises(NBTError):
            station(1).bound(13)

    def test_its_cases(self):
        one = station(1)
        self.assertEqual(
            list(one.cases()),
            [("unload_station_1", one.circuit(), one.scenarios(), "pass"),
             ("unload_station_1_twin", one.twin(), one.twin_scenarios(),
              "fail")])
        for n in (2, 3, 12):
            self.assertEqual([(case, expect) for case, _, _, expect
                              in station(n).cases()],
                             [(f"unload_station_{n}", "pass")])

    def test_its_cases_compile_through_the_probe_at_every_site(self):
        for n in (1, 12):
            for case_id, made, scenarios, expect in station(n).cases():
                with self.subTest(case=case_id):
                    compiled = pm.compile_circuit_cases(
                        case_id, "unloads", made, scenarios,
                        expect=expect, data_version=proven.DATA_VERSION)
                    self.assertEqual(len(compiled), 8)
                    self.assertFalse(any(case.positional
                                         for case in compiled))
                    self.assertEqual({case.pin for case in compiled},
                                     {made.layout_digest()})


class WordTests(unittest.TestCase):

    def test_describe_says_how_it_is_worked_and_what_an_empty_cart_does(self):
        lines = station(3).describe().splitlines()
        self.assertTrue(lines[0].startswith(
            "An unload station of 3 units, 17 rails between two stops on a "
            "floor of minecraft:stone"), lines[0])
        self.assertIn("An empty cart sent out stays out", lines[1])
        self.assertIn("another load would be a layout with no verdict",
                      lines[2])
        self.assertIn("a development run", lines[3])
        self.assertIn("one line carries 12 units at most", lines[4])
        self.assertIn("at run or tiled", lines[5])
        self.assertTrue(station(1).describe().startswith(
            "An unload station of 1 unit, 7 rails"))

    def test_use_says_the_same_on_one_line(self):
        words = station(1).use()
        self.assertNotIn("\n", words)
        for said in ("Press the button at the home end",
                     "comes home on its own",
                     "An empty cart sent out stays at the far end",
                     "a development run"):
            self.assertIn(said, words)

    def test_the_module_spells_no_entitys_id(self):
        with open(unload.__file__, encoding="utf-8") as handle:
            source = handle.read()
        named = set(re.findall(r"minecraft:[a-z0-9_/.]+", source))
        self.assertFalse(named & set(item_registry.ENTITY_IDS), named)
        self.assertNotIn(CART, source)
        self.assertNotIn("chest_minecart", source)


class ValueTests(unittest.TestCase):

    def test_equal_hashable_immutable_copied_and_pickled(self):
        rule = station(2)
        self.assertEqual(rule, station(2))
        self.assertNotEqual(rule, station(3))
        self.assertNotEqual(rule, station(2, casing=ANDESITE))
        self.assertEqual(hash(rule), hash(station(2)))
        self.assertIs(copy.copy(rule), rule)
        self.assertIs(copy.deepcopy(rule), rule)
        self.assertEqual(pickle.loads(pickle.dumps(rule)), rule)
        with self.assertRaises(AttributeError):
            rule.count = 3
        self.assertIs(rule.circuit(), rule.circuit())
        self.assertEqual(repr(rule),
                         "<UnloadStation count=2 casing=minecraft:stone>")

    def test_at_and_turned_place_the_circuit(self):
        rule = station(1)
        self.assertEqual(rule.at(3, 64, 5), rule.circuit().at(3, 64, 5))
        frame = Frame((3, 64, 5), "east", mirrored=True)
        self.assertEqual(rule.turned(frame), rule.circuit().turned(frame))

    def test_the_module_imports_alone(self):
        done = subprocess.run(
            [sys.executable, "-c",
             "import heaton_voxel.craft.build.machines.unload as m; "
             "print(m.UnloadStation.__name__)"],
            cwd=ROOT, capture_output=True, text=True, timeout=120)
        self.assertEqual((done.returncode, done.stdout.strip()),
                         (0, "UnloadStation"), done.stderr)


class StorageNamesTests(unittest.TestCase):
    """The private names ``storage.py`` imports from this rule and its
    neighbors, held so a rename here fails by name rather than as an
    import error or a ``KeyError`` in ``StorageHall.bound``."""

    def test_the_names_storage_imports_are_kept(self):
        from heaton_voxel.craft.build.machines import itemways, pistons
        for module, names in ((unload, ("_LATE_DELAY", "_trench")),
                              (itemways, ("_SLICE_CELLS", "_sorted_items")),
                              (pistons, ("_one_block", "_written"))):
            for name in names:
                with self.subTest(module=module.__name__, name=name):
                    self.assertTrue(hasattr(module, name))
        self.assertIsInstance(UnloadStation.HOLD, int)
        self.assertLessEqual({"arrived", "all_in_chest", "home"},
                             set(UnloadStation.arithmetic()[1]))
        self.assertLessEqual({"hopper", "chest"}, set(unload._trench(0)))


if __name__ == "__main__":
    unittest.main()
