"""CartStation, the later track's group 10 rule of the family ``stations``
(DESIGN.md 4.1): the catalog's "minecart station, auto-return".

Held here, with no game: the layout cell for cell against the prototype
the game ran (``later/group10/proto/stationlay.py``, transcribed) with its
cart at home, at 1, 2, 3 and 12 units -- 38, 58, 78 and 258 blocks -- its
roles, ports, nets, volume, track and tiles; the twin's one difference, the
away stop and the floor block under it; the static signal model reading
the rule and the twin at rest at every count and in every frame; each
refusal; the scenarios step for step, their boxes as 4.1 writes them, and
their compile through the probe; ``describe()`` and ``use()``; that the
module spells no entity's id; and the writer, which refuses the station at
the default proof with no verdict, refuses it at ``proof="static"`` with
both nets named not judged, and writes it, its cart at home, under passes
made here. The measures and the count-12 rests come from S6's development
run (``s6station``, 2026-12-15), which ran the rule as built, its cart
written at home, through the probe's own compile; they are its record, not
a formula, and the steward's ``stations`` run pins the game's own.
"""

from __future__ import annotations

import copy
import os
import pickle
import re
import subprocess
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from heaton_voxel.craft import item_registry, redstone  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines import proven, stations  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    HAND,
    Circuit,
)
from heaton_voxel.craft.build.machines.parts import Part  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FRAMES,
    Expect,
    Present,
    Press,
    Ride,
    Scenario,
    Snapshot,
    Stand,
    Still,
    Unchanged,
    Wake,
)
from heaton_voxel.craft.build.machines.stations import (  # noqa: E402
    CartStation,
)
from heaton_voxel.craft.contents import Occupant  # noqa: E402
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.style import FROM_PALETTE, Material, Mix  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase  # noqa: E402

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
#: The prototype's states, as ``tools/bench_cases.py`` spells them.
BUTTON = "minecraft:stone_button[face=floor,facing=east,powered=false]"
STOP = ("minecraft:powered_rail[powered=false,shape=east_west,"
        "waterlogged=false]")
BOOST = ("minecraft:powered_rail[powered=true,shape=east_west,"
         "waterlogged=false]")
RAIL = "minecraft:rail[shape=east_west,waterlogged=false]"

#: The cart's type, as the contents value names it: never spelled here.
CART = Occupant.minecart().kind
KEY = f"placed:1,0,0:{CART}"

#: The layout digests as built (2026-12-15), at 1, 2, 3 and 12 units, the
#: twin's at 1 and the tiling's. The family's run will name these; a change
#: here moves what it ran.
LAYOUT_DIGESTS = {1: "cd17435b04a7", 2: "214882a2f14c", 3: "70813fccaba7",
                  12: "587c7bc5447c"}
TWIN_DIGEST = "abd39dfd0c8e"
TILING_DIGEST = "f89cc1e4569f"

#: What S6's development run measured (``s6station``, 2026-12-15: two
#: launches, five executions each, every rule case 10 copies of 10 in all
#: eight frames, one trace a frame), ticks from each press to the cart
#: still at the other stop, the same in every frame and copy, the cart
#: written at home.
MEASURES = {
    "trips": {1: {"away_0": 28, "home_0": 28, "away_1": 28, "home_1": 28},
              2: {"away_0": 41, "home_0": 41, "away_1": 41, "home_1": 41},
              3: {"away_0": 56, "home_0": 57, "away_1": 57, "home_1": 57},
              12: {"away_0": 192, "home_0": 189, "away_1": 200,
                   "home_1": 189}},
    "ridden": {1: {"away_0": 26, "home_0": 26},
               2: {"away_0": 40, "home_0": 40}},
}

#: Where the count-12 cart rested along the line after each trip, in the
#: same run's snapshots of a copy of ``trips`` taking the cart's ``Pos``
#: after each still (all 80 copies alike to the fourth place, each frame
#: its own mirror): across, in its stop's cell, ``[1, 2)`` at home and
#: ``[62, 63)`` away. Away it rests against its end block, half a block
#: and a hundredth off it; at home, after each trip that started against
#: the away block, about 0.14 short of it -- fact 16, mirrored, as the
#: design expected and no run had shown.
REST_12 = {"away_0": 62.5018, "home_0": 1.6320, "away_1": 62.5100,
           "home_1": 1.6402}

#: The twin in the same run: its cart pushed back off the powered away
#: stop and still at home 51 ticks after the press, so ``at_away_0`` found
#: no cart there, in every copy of all eight frames.
TWIN_AWAY_0 = 51


def station(n=1, **given) -> CartStation:
    return CartStation(n, **given)


def prototype(n, twin=False) -> dict:
    """``proto/stationlay.py``'s ``line(n)``, which the game ran in all
    eight frames on 2026-12-14 (``station2``), transcribed loop for loop
    into the rule's local cells -- the prototype's ``(x, y, z)`` is local
    ``(x, y - 1, z - 1)`` -- with the cart at home, as 4.1 writes it; and,
    with ``twin``, the stop the cart goes to held powered over a block of
    redstone, the prototype's twin with the roles swapped. ``{cell: state
    text}`` and the cart's cell."""
    L = 5 * n + 2
    cells = {}
    for x in range(L + 2):
        for z in range(3):
            cells[(x, 0, z)] = STONE
    cells[(0, 1, 1)] = STONE
    cells[(0, 2, 1)] = BUTTON
    cells[(L + 1, 1, 1)] = STONE
    cells[(L + 1, 2, 1)] = BUTTON
    for x in range(1, L + 1):
        cells[(x, 1, 1)] = RAIL
    for k in range(n):
        x = 2 + 2 + 5 * k
        cells[(x, 1, 1)] = BOOST
        cells[(x, 0, 1)] = REDSTONE
    cells[(1, 1, 1)] = STOP
    cells[(L, 1, 1)] = STOP
    if twin:
        cells[(L, 1, 1)] = BOOST
        cells[(L, 0, 1)] = REDSTONE
    local = {(x, y - 1, z - 1): text for (x, y, z), text in cells.items()}
    return local, (1, 0, 0)


def texts(circuit) -> dict:
    return {cell: str(state) for cell, state in circuit.blocks.items()}


def frames() -> list:
    return [Frame((0, 0, 0), facing, mirrored=mirrored)
            for facing, mirrored in FRAMES]


class LayoutTests(unittest.TestCase):

    def test_it_lays_the_prototype_the_game_ran_cell_for_cell(self):
        for n in CartStation.UNITS:
            with self.subTest(n=n):
                made = station(n)
                ran, cart = prototype(n)
                self.assertEqual(texts(made.circuit()), ran)
                self.assertEqual(sorted(made.circuit().occupants), [cart])
                twin, _ = prototype(n, twin=True)
                self.assertEqual(texts(made.twin()), twin)

    def test_twenty_n_and_18_blocks_in_a_box_l_and_2_by_3_by_3(self):
        found = {n: len(station(n).circuit().blocks)
                 for n in CartStation.UNITS}
        self.assertEqual(found, {1: 38, 2: 58, 3: 78, 12: 258})
        for n in range(1, 13):
            made = station(n)
            L = made.rails
            with self.subTest(n=n):
                self.assertEqual(L, 5 * n + 2)
                self.assertEqual(len(made.circuit().blocks), 20 * n + 18)
                self.assertEqual(made.circuit().bounds(),
                                 ((0, -1, -1), (L + 1, 1, 1)))

    def test_the_layout_digests_as_built(self):
        for n, digest in LAYOUT_DIGESTS.items():
            with self.subTest(n=n):
                self.assertEqual(station(n).circuit().layout_digest()[:12],
                                 digest)
        self.assertEqual(station(1).twin().layout_digest()[:12],
                         TWIN_DIGEST)

    def test_eight_layouts_and_one_layout_digest(self):
        placed = {(frame.facing, frame.mirrored): station(3).turned(frame)
                  for frame in frames()}
        self.assertEqual({each.layout_digest()[:12]
                          for each in placed.values()}, {LAYOUT_DIGESTS[3]})
        # The line is its own mirror: a mirrored frame lays what the
        # opposite facing lays, so the eight frames are four layouts.
        digests = {key: each.placed_digest() for key, each in placed.items()}
        self.assertEqual(len(set(digests.values())), 4)
        for facing, opposite in (("south", "north"), ("west", "east"),
                                 ("north", "south"), ("east", "west")):
            self.assertEqual(digests[(facing, True)],
                             digests[(opposite, False)])

    def test_its_parts_roles_ports_nets_and_volume(self):
        n = 2
        rule = station(n)
        made = rule.circuit()
        L = rule.rails
        self.assertEqual(L, 12)
        self.assertEqual(dict(made.roles), {
            **{(x, -1, z): "line" for x in range(L + 2) for z in (-1, 0, 1)
               if not (z == 0 and x in (4, 9))},
            (0, 0, 0): "line", (L + 1, 0, 0): "line"})
        self.assertEqual(rule.boosters, ((4, 0, 0), (9, 0, 0)))
        for cell in rule.boosters:
            self.assertEqual(str(made.blocks[cell]), BOOST)
            below = (cell[0], -1, 0)
            self.assertEqual(str(made.blocks[below]), REDSTONE)
        for stop in (rule.HOME, rule.away):
            self.assertEqual(str(made.blocks[stop]), STOP)
        # Each stop's neighbor is a plain rail: no stop within a booster's
        # chain.
        self.assertEqual(str(made.blocks[(2, 0, 0)]), RAIL)
        self.assertEqual(str(made.blocks[(L - 1, 0, 0)]), RAIL)
        ports = made.ports
        self.assertEqual(sorted(ports), ["send_away", "send_home"])
        self.assertEqual(
            tuple(ports["send_away"]),
            ("send_away", (0, 1, 0), "up", HAND, (1, -1, -1), True))
        self.assertEqual(
            tuple(ports["send_home"]),
            ("send_home", (L + 1, 1, 0), "up", HAND, (L, -1, -1), True))
        self.assertEqual((rule.HOME_BUTTON, rule.away_button,
                          rule.HOME_STAND, rule.away_stand),
                         ((0, 1, 0), (L + 1, 1, 0), (1, -1, -1),
                          (L, -1, -1)))
        self.assertEqual([tuple(net) for net in made.nets], [
            ("send_away", ((0, 1, 0),), ((1, 0, 0),), None, "signal"),
            ("send_home", ((L + 1, 1, 0),), ((L, 0, 0),), None, "signal")])
        self.assertEqual(made.strokes, ())
        self.assertEqual(dict(made.volume),
                         {(x, 1, 0): "access" for x in range(1, L + 1)})
        self.assertEqual(dict(made.block_entities), {})

    def test_its_one_cart_rests_at_home_on_its_derived_track(self):
        for n in (1, 12):
            rule = station(n)
            made = rule.circuit()
            with self.subTest(n=n):
                self.assertEqual(list(made.occupants), [rule.HOME])
                self.assertEqual(made.occupants[rule.HOME],
                                 Occupant.minecart())
                (track,) = made.tracks
                self.assertEqual(track.cart, rule.HOME)
                self.assertEqual(track.stops, (rule.HOME, rule.away))
                self.assertEqual(track.rails, tuple(
                    (x, 0, 0) for x in range(1, rule.rails + 1)))
                self.assertEqual(made.stalls, ())
                self.assertEqual((rule.cart, rule.key), (CART, KEY))

    def test_its_twin_differs_in_the_away_stop_and_the_block_under_it(self):
        rule, twin = station(1).circuit(), station(1).twin()
        mine, theirs = texts(rule), texts(twin)
        self.assertEqual(set(mine), set(theirs))
        self.assertEqual(sorted(cell for cell in mine
                                if mine[cell] != theirs[cell]),
                         [(7, -1, 0), (7, 0, 0)])
        self.assertEqual((theirs[(7, 0, 0)], theirs[(7, -1, 0)]),
                         (BOOST, REDSTONE))
        self.assertIsNone(twin.tiles)
        self.assertEqual(twin.nets, rule.nets)
        self.assertEqual(twin.ports, rule.ports)
        self.assertEqual(dict(twin.volume), dict(rule.volume))
        self.assertEqual(twin.tracks, rule.tracks)
        self.assertEqual(twin.name, "cart station, its away stop held powered")
        self.assertEqual((7, -1, 0) in twin.roles, False)


class TilingTests(unittest.TestCase):

    def test_one_tiling_text_at_counts_1_to_12(self):
        self.assertEqual({station(n).circuit().tiling_digest()[:12]
                          for n in range(1, 13)}, {TILING_DIGEST})

    def test_its_tiles_are_one_unit_of_five_rails_and_the_far_stop(self):
        for n in (1, 3, 12):
            rule = station(n)
            tiles = rule.circuit().tiles
            L = rule.rails
            with self.subTest(n=n):
                self.assertEqual((tiles.count, tiles.step), (n, (5, 0, 0)))
                self.assertEqual(tiles.unit, tuple(sorted(
                    [(x, -1, z) for x in range(2, 7) for z in (-1, 0, 1)]
                    + [(x, 0, 0) for x in range(2, 7)]
                    + [(x, 1, 0) for x in range(2, 7)])))
                self.assertEqual(tiles.tail, tuple(sorted(
                    [(x, -1, z) for x in (L, L + 1) for z in (-1, 0, 1)]
                    + [(L, 0, 0), (L, 1, 0), (L + 1, 0, 0),
                       (L + 1, 1, 0)])))
                self.assertEqual(tiles.items, ())

    def test_a_casing_moves_the_tiling(self):
        self.assertNotEqual(station(1).circuit().tiling_digest(),
                            station(1, casing=ANDESITE).circuit()
                            .tiling_digest())


class SignalTests(unittest.TestCase):
    """The static signal model -- the oracle here, which
    ``fixtures/redstone.json`` holds to the game."""

    def test_rule_and_twin_at_rest_at_every_count_and_frame(self):
        made = [station(n).circuit() for n in range(1, 13)]
        made.append(station(1).twin())
        for circuit in made:
            for frame in frames()[::3]:
                placed = circuit.turned(frame)
                cells = dict(placed.world_cells())
                report = redstone.rest_state(PlanView.of(cells), list(cells))
                with self.subTest(circuit=circuit.name,
                                  rails=len(circuit.tracks[0].rails),
                                  frame=frame):
                    self.assertEqual((report.faults, report.jammed),
                                     ((), ()))
                    # What no rule judges at rest: the two buttons and the
                    # blocks of redstone, and nothing of the rails.
                    self.assertEqual(
                        sorted(str(cells[entry.cell].name)
                               for entry in report.unjudged),
                        sorted(["minecraft:stone_button"] * 2
                               + [REDSTONE] * sum(
                                   1 for state in cells.values()
                                   if state.name == REDSTONE)))

    def test_a_button_pressed_by_the_model_powers_its_stop_alone(self):
        rule = station(2)
        cells = dict(rule.circuit().blocks)
        for button, stop, other in ((rule.HOME_BUTTON, rule.HOME, rule.away),
                                    (rule.away_button, rule.away,
                                     rule.HOME)):
            pressed = dict(cells)
            pressed[button] = cells[button].with_properties(powered="true")
            states = redstone.settle(PlanView.of(pressed),
                                     list(pressed)).states
            with self.subTest(button=button):
                self.assertEqual(states[stop].properties["powered"], "true")
                self.assertEqual(states[other].properties["powered"],
                                 "false")
                for booster in rule.boosters:
                    self.assertEqual(
                        states[booster].properties["powered"], "true")


class RefusalTests(unittest.TestCase):

    def test_one_to_twelve_build_and_thirteen_is_refused(self):
        for n in range(1, 13):
            self.assertEqual(station(n).count, n)
        with self.assertRaises(NBTError) as caught:
            station(13)
        self.assertEqual(str(caught.exception), (
            "CartStation lays 12 units at most, not 13: an unridden cart "
            "travels only through chunks that tick, and stops where one "
            "does not, so the line is kept to the longest the game was asked "
            "of, 62 rails. Lay two stations, each with its own cart and "
            "buttons"))
        with self.assertRaises(NBTError) as caught:
            station(0)
        self.assertEqual(str(caught.exception),
                         "CartStation lays 1 unit of 5 rails or more, not 0")

    def test_what_is_no_count(self):
        for count in (True, "3", 1.0, None):
            with self.subTest(count=count):
                with self.assertRaises(TypeError):
                    station(count)

    def test_a_casing_that_is_no_conductor_is_refused_by_name(self):
        for casing in ("minecraft:glass", "minecraft:glowstone",
                       "minecraft:smooth_stone_slab[type=top]"):
            with self.subTest(casing=casing):
                with self.assertRaises(NBTError) as caught:
                    station(1, casing=casing)
                words = str(caught.exception)
                self.assertTrue(words.startswith(
                    "CartStation refuses casing=minecraft:"), words)
                self.assertTrue(words.endswith(
                    ": it carries no signal, and each button powers its stop "
                    "through the end block it stands on, which must also be "
                    "a redstone conductor behind the cart for the game to "
                    "push the cart away from it"), words)

    def test_a_casing_that_cannot_play_the_line_is_refused(self):
        for casing in ("minecraft:oak_stairs", "minecraft:sand",
                       REDSTONE):
            with self.subTest(casing=casing):
                with self.assertRaises(NBTError) as caught:
                    station(1, casing=casing)
                self.assertTrue(str(caught.exception).startswith(
                    f"CartStation refuses casing={casing}"),
                    str(caught.exception))

    def test_a_mix_a_material_and_no_block(self):
        for casing in (Mix([(STONE, 1)]), Material(STONE), FROM_PALETTE,
                       None, 7):
            with self.subTest(casing=casing):
                with self.assertRaises(TypeError):
                    station(1, casing=casing)

    def test_stone_is_the_casing_unless_said_and_andesite_is_taken(self):
        self.assertEqual(station(1).casing.name, STONE)
        self.assertEqual(station(1), station(1, casing=STONE))
        self.assertEqual(station(1, casing=ANDESITE).casing.name, ANDESITE)


def trip(L, r, out, twin=False) -> list:
    """One trip of 4.1's ``trips``, written out."""
    if out:
        steps = [Press((0, 1, 0)),
                 Expect((1, 0, 0), {"powered": "true"}, name=f"sent_away_{r}")]
        if not twin:
            steps.append(Expect((L, 0, 0), {"powered": "false"},
                                name=f"away_unpowered_{r}"))
        return steps + [
            Still(timeout=40 + 6 * L, name=f"away_{r}", entities=(CART,)),
            Present(CART, (L, 0, 0), (L, 0, 0),
                    {"key": KEY, "resting": True}, count=1,
                    name=f"at_away_{r}"),
            Present(CART, (0, 0, 0), (L - 2, 1, 0), count=0,
                    name=f"only_away_{r}"),
            Unchanged("rest", name=f"rest_away_{r}")]
    steps = [Press((L + 1, 1, 0)),
             Expect((L, 0, 0), {"powered": "true"}, name=f"sent_home_{r}")]
    if not twin:
        steps.append(Expect((1, 0, 0), {"powered": "false"},
                            name=f"home_unpowered_{r}"))
    return steps + [
        Still(timeout=40 + 6 * L, name=f"home_{r}", entities=(CART,)),
        Present(CART, (1, 0, 0), (1, 0, 0), {"key": KEY, "resting": True},
                count=1, name=f"at_home_{r}"),
        Present(CART, (3, 0, 0), (L + 1, 1, 0), count=0,
                name=f"only_home_{r}"),
        Unchanged("rest", name=f"rest_home_{r}")]


def opening() -> list:
    return [Snapshot("rest"), Wake(), Unchanged("rest", name="at_rest"),
            Present(CART, (1, 0, 0), (1, 0, 0),
                    {"key": KEY, "resting": True}, count=1, name="waiting")]


class ScenarioTests(unittest.TestCase):

    def test_trips_step_for_step_in_4_1s_order(self):
        for n in (1, 3, 12):
            L = 5 * n + 2
            trips = station(n).scenarios()[0]
            expected = opening()
            for r in (0, 1):
                expected += trip(L, r, True) + trip(L, r, False)
            with self.subTest(n=n):
                self.assertEqual(trips.name, "trips")
                self.assertEqual(list(trips.steps), expected)

    def test_each_count_0_box_runs_from_two_past_the_stop_to_the_far_end(self):
        # Never the rail beside the occupied stop: a cart resting short of
        # its block reaches into it (fact 16).
        for n in (1, 12):
            L = 5 * n + 2
            trips = station(n).scenarios()[0]
            boxes = {step.name: (step.low, step.high)
                     for step in trips.steps
                     if isinstance(step, Present) and step.count == 0}
            with self.subTest(n=n):
                self.assertEqual(boxes, {
                    "only_away_0": ((0, 0, 0), (L - 2, 1, 0)),
                    "only_home_0": ((3, 0, 0), (L + 1, 1, 0)),
                    "only_away_1": ((0, 0, 0), (L - 2, 1, 0)),
                    "only_home_1": ((3, 0, 0), (L + 1, 1, 0))})
                for low, high in boxes.values():
                    self.assertTrue(low[0] > 2 or high[0] < L - 1)

    def test_ridden_stands_a_player_before_the_wake_and_rides_once(self):
        for n in CartStation.RIDDEN:
            L = 5 * n + 2
            scenarios = station(n).scenarios()
            self.assertEqual([s.name for s in scenarios],
                             ["trips", "ridden"])
            ridden = scenarios[1]
            expected = ([Stand((1, 0, -1))] + opening() + [Ride(KEY)]
                        + trip(L, 0, True) + trip(L, 0, False))
            with self.subTest(n=n):
                self.assertEqual(list(ridden.steps), expected)
        for n in (3, 12, 5):
            self.assertEqual([s.name for s in station(n).scenarios()],
                             ["trips"])

    def test_it_names_no_plan_field_but_entities_through_its_steps(self):
        for scenario in station(1).scenarios() + station(1).twin_scenarios():
            plan = scenario.plan
            self.assertEqual((plan.environment, plan.dimension, plan.reach,
                              plan.explosive, plan.leaves, plan.trips),
                             ("bench", "minecraft:overworld", 0, False, (),
                              ()))

    def test_the_twin_is_asked_trips_less_the_far_stop_unpowered(self):
        trips = station(1).scenarios()[0]
        twin, = station(1).twin_scenarios()
        self.assertEqual(twin.name, "trips")
        self.assertEqual(list(twin.steps), [
            step for step in trips.steps
            if not (isinstance(step, Expect)
                    and step.name.endswith(("away_unpowered_0",
                                            "away_unpowered_1",
                                            "home_unpowered_0",
                                            "home_unpowered_1")))])
        self.assertEqual(len(trips.steps) - len(twin.steps), 4)

    def test_its_still_bound_is_40_and_6_a_rail(self):
        for n in (1, 2, 3, 12):
            rule = station(n)
            stills = {step.timeout for scenario in rule.scenarios()
                      for step in scenario.steps if isinstance(step, Still)}
            with self.subTest(n=n):
                self.assertEqual(stills, {40 + 6 * rule.rails})
                self.assertEqual(rule.bound, 40 + 6 * rule.rails)

    def test_the_development_runs_measures_fit_its_bound(self):
        for scenario, by_count in MEASURES.items():
            for n, measures in by_count.items():
                bound = station(n).bound
                with self.subTest(scenario=scenario, n=n):
                    self.assertEqual(
                        sorted(measures),
                        sorted(step.name for s in station(n).scenarios()
                               if s.name == scenario for step in s.steps
                               if isinstance(step, Still)))
                    self.assertTrue(max(measures.values()) < bound / 2)

    def test_the_count_12_rests_lie_in_their_stops_cells(self):
        L = station(12).rails
        for name, across in REST_12.items():
            low = 1 if name.startswith("home") else L
            self.assertTrue(low <= across < low + 1, name)
        # Against the away block, as a cart braked there rests; short of the
        # home block, its box, 0.98 wide, reaching into the rail beside the
        # stop, which the count-0 box leaves out.
        for name in ("away_0", "away_1"):
            self.assertAlmostEqual(L + 1 - REST_12[name], 0.49, delta=0.02)
        for name in ("home_0", "home_1"):
            self.assertGreater(REST_12[name] - 1.0, 0.6)
            self.assertGreater(REST_12[name] + 0.49, 2.0)
        self.assertLess(TWIN_AWAY_0, station(1).bound)

    def test_its_cases(self):
        one = station(1)
        self.assertEqual(
            [(case, circuit, scenarios, expect)
             for case, circuit, scenarios, expect in one.cases()],
            [("cart_station_1", one.circuit(), one.scenarios(), "pass"),
             ("cart_station_1_twin", one.twin(), one.twin_scenarios(),
              "fail")])
        for n in (2, 3, 12):
            self.assertEqual([(case, expect) for case, _, _, expect
                              in station(n).cases()],
                             [(f"cart_station_{n}", "pass")])
        self.assertEqual(sum(len(scenarios) for n in CartStation.UNITS
                             for _, _, scenarios, _ in station(n).cases()),
                         7)

    def test_its_cases_compile_through_the_probe_at_every_site(self):
        for n in (1, 12):
            for case_id, made, scenarios, expect in station(n).cases():
                with self.subTest(case=case_id):
                    compiled = pm.compile_circuit_cases(
                        case_id, "stations", made, scenarios,
                        expect=expect, data_version=proven.DATA_VERSION)
                    self.assertEqual(len(compiled), 8 * len(scenarios))
                    self.assertFalse(any(case.positional
                                         for case in compiled))
                    self.assertEqual({case.pin for case in compiled},
                                     {made.layout_digest()})
                    # The ridden case stands a player, so its trace is free
                    # on a rerun; trips' is held.
                    self.assertEqual(
                        {case.scenario.name: pm.trace_by_chance(case)
                         for case in compiled},
                        {"trips": False, "ridden": True}
                        if len(scenarios) == 2 else {"trips": False})

    def test_the_key_and_cells_turn_with_each_frame(self):
        made = station(1)
        compiled = pm.compile_circuit_cases(
            "cart_station_1", "stations", made.circuit(),
            made.scenarios()[:1], expect="pass",
            data_version=proven.DATA_VERSION)
        # The placed home stop, one cell in from the case's inert margin:
        # the line is its own mirror, so a mirrored frame lays what the
        # opposite facing lays.
        expected = {("south", False): (1, 1, 1), ("west", False): (1, 1, 1),
                    ("north", False): (7, 1, 1), ("east", False): (1, 1, 7),
                    ("south", True): (7, 1, 1), ("west", True): (1, 1, 7),
                    ("north", True): (1, 1, 1), ("east", True): (1, 1, 1)}
        found = {}
        for case in compiled:
            keyed = [step for step in case.scenario.steps
                     if isinstance(step, Present) and step.where
                     and "key" in step.where]
            waiting = [step for step in keyed if step.name == "waiting"]
            self.assertEqual(len(waiting), 1)
            home = waiting[0].low
            self.assertEqual(waiting[0].high, home)
            key = f"placed:{home[0]},{home[1]},{home[2]}:{CART}"
            # Every keyed read names the one cart, by the cell it was
            # placed at, whichever stop it is read at.
            self.assertEqual({step.where["key"] for step in keyed}, {key})
            found[(case.facing, case.mirrored)] = home
        self.assertEqual(found, expected)


class WordTests(unittest.TestCase):

    def test_describe_says_where_a_cart_rests_and_what_the_far_button_does(
            self):
        lines = station(3).describe().splitlines()
        self.assertEqual(lines[0], (
            "A cart station of 3 units, 17 rails between two stops on a "
            "floor of minecraft:stone, its plain minecart written at the "
            "home stop: press the stone button beside the cart's stop "
            "(send_away at home, send_home at away) and the cart goes to the "
            "other stop and rests there."))
        self.assertIn("A cart at rest stands anywhere in its stop's cell",
                      lines[1])
        self.assertIn("pressed in the last second before the cart arrives "
                      "there", lines[2])
        self.assertIn("No run pressed the far button with a rider aboard",
                      lines[2])
        self.assertIn("one line carries 12 units at most", lines[3])
        self.assertIn("logged out in its cart", lines[4])
        self.assertIn("neither net is judged statically", lines[5])
        self.assertTrue(station(1).describe().startswith(
            "A cart station of 1 unit, 7 rails"))
        for line in lines:
            self.assertNotRegex(line, r"\d\.\d")

    def test_use_says_the_same_on_one_line(self):
        words = station(1).use()
        self.assertNotIn("\n", words)
        for said in ("Get in at the home end and press the button beside "
                     "you",
                     "does nothing, unless it is pressed in the last second "
                     "before the cart arrives there",
                     "A cart at rest stands anywhere in its stop's cell",
                     "logged out in its cart"):
            self.assertIn(said, words)

    def test_the_module_spells_no_entitys_id(self):
        with open(stations.__file__, encoding="utf-8") as handle:
            source = handle.read()
        named = set(re.findall(r"minecraft:[a-z0-9_/.]+", source))
        self.assertFalse(named & set(item_registry.ENTITY_IDS), named)
        self.assertNotIn(CART, source)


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
        with self.assertRaises(AttributeError):
            del rule.count
        self.assertIs(rule.circuit(), rule.circuit())
        self.assertEqual(repr(rule),
                         "<CartStation count=2 casing=minecraft:stone>")

    def test_at_and_turned_place_the_circuit(self):
        rule = station(1)
        self.assertEqual(rule.at(3, 64, 5), rule.circuit().at(3, 64, 5))
        frame = Frame((3, 64, 5), "east", mirrored=True)
        self.assertEqual(rule.turned(frame), rule.circuit().turned(frame))
        self.assertIsInstance(rule.circuit(), Circuit)


def run_verdicts(rule) -> dict:
    """Passes of ``rule`` at each of the eight frames, at every site alike,
    pinned to each turned layout's own digest: what the writer's tests patch
    ``proven.VERDICTS`` with. No number of the game's is in it."""
    made = rule.circuit()
    scenarios = rule.scenarios()
    found = []
    for facing, mirrored in FRAMES:
        turned = made.turned(Frame((0, 0, 0), facing, mirrored=mirrored))
        found.append(proven.Verdict(
            facing=facing, mirrored=mirrored, outcome="pass",
            classes=proven.ALL_CLASSES, seams=frozenset(), positional=False,
            scenarios=tuple(s.name for s in scenarios),
            scenario_digests=tuple(s.digest() for s in scenarios),
            failed=None, rule=rule.cases()[0][0], family="stations",
            placed=turned.placed_digest(), deterministic=True, launches=2,
            repeats=5, game=proven.GAME_VERSION,
            data_version=proven.DATA_VERSION))
    return {made.layout_digest(): tuple(found)}


class WriterTests(MachineSceneCase):
    """``Builder.machine`` over the station, the shipped tables patched
    empty, its words pinned as they come out."""

    AT = (20, FLOOR, 24)

    def setUp(self):
        super().setUp()
        self.verdicts: dict = {}
        for name, table in (("VERDICTS", self.verdicts), ("PLAYED", {}),
                            ("CLASSES", {}), ("TILINGS", {})):
            patcher = mock.patch.object(proven, name, table, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)

    def refused(self, made, proof) -> Refused:
        _, save = self.scene()
        placed = made.turned(Frame(self.AT, "south"))
        with self.assertRaises(Refused) as caught:
            Builder(save).machine(placed, proof=proof, dig=True,
                                  doorstep=placed.world_cell((-1, -1, -1)))
        self.assertTrue(str(caught.exception).endswith("Nothing was written"))
        return caught.exception

    def test_the_default_proof_refuses_it_with_no_verdict(self):
        for made, digest in ((station(1).circuit(), LAYOUT_DIGESTS[1]),
                             (station(1).twin(), TWIN_DIGEST)):
            with self.subTest(circuit=made.name, digest=digest):
                refused = self.refused(made, "run")
                self.assertEqual(refused.faults, [
                    f"static, {proven.GAME_VERSION}: nothing here has run "
                    f"this layout in the game (layout {digest}...)"])
                self.assertTrue(str(refused).startswith(
                    f"machine {made.name!r} has not been run in the game as "
                    f"it would stand here -- "), str(refused))

    def test_at_static_both_nets_are_named_not_judged(self):
        for made in (station(1).circuit(), station(1).twin()):
            with self.subTest(circuit=made.name):
                refused = self.refused(made, "static")
                for fault in refused.faults:
                    self.assertTrue(fault.startswith(
                        "not judged, and the game has not run this layout: "),
                        fault)
                for net, stop in (("send_away", (21, 64, 24)),
                                  ("send_home", (27, 64, 24))):
                    self.assertIn(
                        "not judged, and the game has not run this layout: "
                        f"net {net}: {stop}: no source of the net could be "
                        f"thrown here, so whether one reaches the powered "
                        f"rail at {stop} is not judged", refused.faults)

    def test_written_at_run_its_cart_at_home_and_laid_again_left_there(self):
        rule = station(1)
        self.verdicts.update(run_verdicts(rule))
        for facing, mirrored in FRAMES[::3]:
            frame = Frame(self.AT, facing, mirrored=mirrored)
            with self.subTest(frame=frame):
                _, save = self.scene()
                placed = rule.turned(frame)
                doorstep = placed.world_cell((-1, -1, -1))
                b = Builder(save)
                result = b.machine(placed, dig=True, doorstep=doorstep)
                home = placed.world_cell(rule.HOME)
                self.assertEqual(result.proof.level, "run", str(result.proof))
                self.assertEqual(result.carts, ((home, "written"),))
                self.assertIn(f"cart: written at {home}, its stop",
                              result.describe().splitlines())
                self.assertEqual(placed.verify(save, at_rest=True), [])
                report = b.finish()
                self.assertEqual((report.machines,
                                  report.machines_not_at_rest), ([], []))
                again = Builder(save).machine(placed, dig=True,
                                              doorstep=doorstep)
                self.assertEqual((again.written, again.carts),
                                 (0, ((home, "left at its stop"),)))


class ImportTests(unittest.TestCase):

    def test_the_module_imports_alone(self):
        done = subprocess.run(
            [sys.executable, "-c",
             "import heaton_voxel.craft.build.machines.stations as m; "
             "print(m.CartStation.__name__)"],
            cwd=ROOT, capture_output=True, text=True, timeout=120)
        self.assertEqual((done.returncode, done.stdout.strip()),
                         (0, "CartStation"), done.stderr)


if __name__ == "__main__":
    unittest.main()
