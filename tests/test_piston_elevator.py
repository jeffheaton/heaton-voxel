"""PistonElevator: the catalog's "piston elevators" -- a deck stuck to an
upright slime engine, carried between two floors by four stone buttons.

Held here without the game: the layout, the volume and the plugs, at rest
in the static signal model; both flights replayed by the motion model from
rest to each dock and home; check 13 holding the rule and refusing its
twin; one tiling text at every rise; the arithmetic of its legs against
what the prototype's game runs measured; its scenario's shape; its seamed
shares; its refusals and its words; and the writer, which writes it at
``run`` and ``tiled`` from a worksite's builder only, with
``allow_destruction=True``, and never at ``proof="static"``.
"""

from __future__ import annotations

import copy
import os
import pickle
import sys
import unittest
from typing import NamedTuple
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from heaton_voxel.craft import motion, redstone  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines import lifts, proven  # noqa: E402
from heaton_voxel.craft.build.machines.lifts import (  # noqa: E402
    PistonElevator,
)
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    Drop,
    Expect,
    Lying,
    Press,
    Snapshot,
    Still,
    Unchanged,
    seamed_fraction,
    site_class,
)
from heaton_voxel.craft.build.machines.standing import (  # noqa: E402
    motion_check,
)
from heaton_voxel.craft.errors import IllegalBlock, Refused  # noqa: E402
from heaton_voxel.craft.survey import reachable  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.style import Material, Mix  # noqa: E402
from heaton_voxel.craft.worksite import Worksite  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase, regions  # noqa: E402

#: The eight turns and hands a rule is asked in.
FRAMES = tuple((facing, mirrored) for mirrored in (False, True)
               for facing in ("south", "west", "north", "east"))

STONE = "minecraft:stone"
DECK = "minecraft:smooth_stone"
OBSIDIAN = "minecraft:obsidian"
GLAZED = "minecraft:white_glazed_terracotta"


def made(rise: int) -> PistonElevator:
    return PistonElevator(rise, casing=STONE, deck=DECK)


#: What the prototype's game runs measured of each leg, from press to still,
#: in every copy of all eight frames (``later/group7/proto/lift.run3.log``,
#: 2026-12-10), and the built rule's own development run gave again at
#: rises 1 to 3 the same day.
MEASURED = {
    1: {"go_up": 24, "go_down": 26, "idle_low": 32, "go_up_2": 24,
        "idle_high": 30, "called_down": 32, "called_up": 30,
        "called_down_2": 32},
    2: {"go_up": 26, "go_down": 28, "idle_low": 34, "go_up_2": 26,
        "idle_high": 32, "called_down": 36, "called_up": 34,
        "called_down_2": 36},
    3: {"go_up": 36, "go_down": 38, "idle_low": 36, "go_up_2": 36,
        "idle_high": 34, "called_down": 48, "called_up": 46,
        "called_down_2": 48},
    4: {"go_up": 46, "go_down": 48, "idle_low": 38, "go_up_2": 46,
        "idle_high": 36, "called_down": 60, "called_up": 58,
        "called_down_2": 60},
}

_TRAVELS = {"extend": (True, False), "drop": (False, True),
            "retract": (False, False)}


def travels(flight) -> tuple:
    return tuple(motion.Travel(cell, *_TRAVELS[what])
                 for cell, what in flight.cycle)


def states(view, cells) -> dict:
    return {cell: str(view.state(cell)) for cell in cells}


class LayoutTests(unittest.TestCase):
    """The parts, the volume, the ports and the flights as section 4.1 of
    the group's design draws them."""

    def test_the_engine_the_deck_the_docks_and_the_plugs(self):
        for d in (1, 2, 3, 8):
            with self.subTest(rise=d):
                blocks = made(d).circuit().blocks
                for cell in ((0, -1, 0), (0, 0, 0), (1, 1, 0), (1, 2, 0)):
                    self.assertEqual(blocks[cell].name,
                                     "minecraft:slime_block")
                self.assertEqual(str(blocks[(1, 0, 0)]),
                                 "minecraft:sticky_piston[extended=false,"
                                 "facing=up]")
                self.assertEqual(str(blocks[(0, 1, 0)]),
                                 "minecraft:sticky_piston[extended=false,"
                                 "facing=down]")
                self.assertEqual(blocks[(0, -1, 1)].name, DECK)
                for cell in ((0, -2, 0), (1, d + 3, 0), (-1, -1, 0),
                             (0, -1, -1)):
                    self.assertEqual(blocks[cell].name, OBSIDIAN, cell)
                self.assertEqual(PistonElevator.PLUGS,
                                 ((-1, -1, 0), (0, -1, -1)))

    def test_four_stone_buttons_and_no_observer_watches_one(self):
        for d in (1, 3):
            circuit = made(d).circuit()
            blocks = circuit.blocks
            buttons = sorted(cell for cell, state in blocks.items()
                             if state.name == "minecraft:stone_button")
            self.assertEqual(buttons, sorted(
                [(3, 0, 1), (-2, 0, 2), (-2, d + 1, 1), (3, d + 1, 2)]))
            step = {"north": (0, 0, -1), "south": (0, 0, 1),
                    "east": (1, 0, 0), "west": (-1, 0, 0), "up": (0, 1, 0),
                    "down": (0, -1, 0)}
            watched = set()
            for cell, state in blocks.items():
                if state.name == "minecraft:observer":
                    dx, dy, dz = step[state.properties["facing"]]
                    watched.add((cell[0] + dx, cell[1] + dy, cell[2] + dz))
            self.assertFalse(watched & set(buttons))

    def test_no_clear_cell_beside_the_upper_slime_column_below_y_1(self):
        """The cells beside the upper column's path are kept clear only
        from ``y`` 1 up, so the lower floor beside the lift stays the
        owner's."""
        for d in (1, 2, 3, 8):
            volume = made(d).circuit().volume
            beside = [cell for cell, kind in volume.items()
                      if kind == "clear" and cell[1] < 1 and (
                          cell[0] == 1 or cell[0] == 2)]
            self.assertEqual(beside, [], d)
            for y in range(1, d + 3):
                for cell in ((2, y, 0), (1, y, -1), (1, y, 1)):
                    self.assertEqual(volume.get(cell), "clear", cell)
            for y in range(0, d + 1):
                for cell in ((-1, y, 0), (0, y, -1)):
                    self.assertEqual(volume.get(cell), "clear", cell)
            flight = sorted(c for c, k in volume.items() if k == "flight")
            self.assertEqual(flight, sorted(
                [(x, y, 0) for x in (0, 1) for y in range(3, d + 3)]
                + [(0, y, 1) for y in range(0, d + 2)]))

    def test_ports_flights_and_doorstep(self):
        d = 3
        circuit = made(d).circuit()
        ports = circuit.ports
        self.assertEqual(sorted(ports),
                         ["call_high", "call_low", "go_high", "go_low"])
        self.assertEqual((ports["go_low"].cell, ports["go_low"].stand),
                         ((3, 0, 1), (0, -1, 1)))
        self.assertEqual((ports["call_low"].cell, ports["call_low"].stand),
                         ((-2, 0, 2), (-2, -1, 3)))
        self.assertTrue(ports["go_low"].walked)
        self.assertTrue(ports["call_low"].walked)
        self.assertFalse(ports["go_high"].walked)
        self.assertFalse(ports["call_high"].walked)
        up, down = circuit.flight("up"), circuit.flight("down")
        self.assertEqual((up.port, up.step, up.cycles, up.after),
                         ("go_low", (0, 1, 0), d, None))
        self.assertEqual((down.port, down.step, down.cycles, down.after),
                         ("go_high", (0, -1, 0), d, "up"))
        self.assertEqual(set(up.carries),
                         set(PistonElevator.engine(0)) | {(0, -1, 1)})
        self.assertTrue(circuit.destructive)
        self.assertEqual(made(d).doorstep, (0, -1, 3))

    def test_at_rest_in_the_static_model_but_its_buttons(self):
        for d in (1, 2, 3):
            for circuit in (made(d).circuit(), made(d).twin()):
                blocks = circuit.blocks
                report = redstone.rest_state(PlanView.of(blocks),
                                             list(blocks))
                self.assertEqual((report.faults, report.jammed), ((), ()))
                self.assertEqual(
                    sorted(u.cell for u in report.unjudged),
                    sorted([(3, 0, 1), (-2, 0, 2), (-2, d + 1, 1),
                            (3, d + 1, 2)]))

    def test_the_twin_differs_only_in_its_deck_and_has_no_tiles(self):
        elevator = made(3)
        rule, twin = elevator.circuit(), elevator.twin()
        differ = [cell for cell in rule.blocks
                  if rule.blocks[cell] != twin.blocks[cell]]
        self.assertEqual(differ, [(0, -1, 1)])
        self.assertEqual(twin.blocks[(0, -1, 1)].name, GLAZED)
        self.assertIsNone(twin.tiles)
        self.assertEqual(twin.flights, rule.flights)


class MotionTests(unittest.TestCase):
    """Both flights replayed by ``motion.flight`` from rest, to each dock
    and home; check 13 over the rule and the twin."""

    def test_up_to_the_top_dock_down_and_home(self):
        for d in (1, 2, 3, 8):
            with self.subTest(rise=d):
                circuit = made(d).circuit()
                view = PlanView.of(circuit.blocks)
                for name in ("up", "down"):
                    flight = circuit.flight(name)
                    flown = motion.flight(view, travels(flight), flight.step,
                                          limit=flight.cycles + 1)
                    self.assertEqual(flown.cycles, d)
                    self.assertFalse(flown.torn)
                    self.assertIsNotNone(flown.stop)
                    pose = circuit.flight_pose(name, d)
                    self.assertEqual(states(flown.view, pose),
                                     {c: str(s) for c, s in pose.items()})
                    view = flown.view
                self.assertEqual(states(view, circuit.blocks),
                                 {c: str(s) for c, s in
                                  circuit.blocks.items()})

    def test_the_deck_rides_up_to_the_upper_floor(self):
        d = 3
        pose = made(d).circuit().flight_pose("up", d)
        self.assertEqual(pose[(0, d - 1, 1)].name, DECK)
        self.assertNotIn((0, -1, 1), pose)

    def test_check_13_holds_the_rule_and_refuses_the_twin(self):
        for d in (1, 3, 8):
            found = motion_check(made(d).circuit().at(0, 63, 0))
            self.assertEqual((found.faults, found.unjudged), ((), ()), d)
        found = motion_check(made(3).twin().at(0, 63, 0))
        self.assertEqual(len(found.faults), 1)
        self.assertIn("flight 'up': after cycle 1", found.faults[0])
        self.assertIn(GLAZED, found.faults[0])


class TilingTests(unittest.TestCase):

    def test_one_tiling_text_at_every_rise(self):
        digests = {d: made(d).circuit().tiling_digest()
                   for d in (1, 2, 3, 4, 8)}
        self.assertEqual(len(set(digests.values())), 1, digests)
        layouts = {d: made(d).circuit().layout_digest() for d in digests}
        self.assertEqual(len(set(layouts.values())), len(layouts))

    def test_the_tiles_count_the_rise(self):
        for d in (1, 3, 8):
            tiles = made(d).circuit().tiles
            self.assertEqual((tiles.count, tiles.step), (d, (0, 1, 0)))
            self.assertEqual(len(tiles.unit), 10)

    def test_a_casing_or_a_deck_moves_the_tiling(self):
        base = made(3).circuit().tiling_digest()
        other = PistonElevator(3, casing="minecraft:andesite",
                               deck=DECK).circuit().tiling_digest()
        self.assertNotEqual(base, other)


class ArithmeticTests(unittest.TestCase):

    def test_it_is_what_the_game_measured_at_rises_1_to_4(self):
        for d, legs in MEASURED.items():
            self.assertEqual(dict(made(d).arithmetic()), legs, d)

    def test_its_closed_forms_from_rise_2(self):
        for d in (2, 3, 4, 8, 20):
            legs = made(d).arithmetic()
            self.assertEqual(legs["go_up"], 6 + 10 * d)
            self.assertEqual(legs["go_down"], 8 + 10 * d)
            self.assertEqual(legs["called_up"], max(10 + 12 * d, 28 + 2 * d))
            self.assertEqual(legs["called_down"], max(12 + 12 * d,
                                                      30 + 2 * d))
            self.assertEqual(legs["idle_low"], 30 + 2 * d)
            self.assertEqual(legs["idle_high"], 28 + 2 * d)

    def test_measures_are_the_arithmetic(self):
        elevator = made(3)
        self.assertEqual(elevator.measures(),
                         {"trip": dict(elevator.arithmetic())})


class ScenarioTests(unittest.TestCase):

    def test_one_trip_its_stills_named_as_the_arithmetic(self):
        elevator = made(3)
        trip, = elevator.scenarios()
        self.assertEqual(trip.name, "trip")
        stills = [s for s in trip.steps if isinstance(s, Still)]
        self.assertEqual([s.name for s in stills],
                         list(elevator.arithmetic()))
        self.assertTrue(all(s.timeout == 80 + 14 * 3 for s in stills))

    def test_a_flight_pose_follows_the_still_of_its_first_leg(self):
        trip, = made(2).scenarios()
        steps = list(trip.steps)
        names = [s.name for s in steps if isinstance(s, Snapshot)]
        self.assertEqual(names, ["rest", "up", "down", "up_2", "down_2",
                                 "up_3", "down_3"])
        for still, pose in (("go_up", "up"), ("go_down", "down"),
                            ("go_up_2", "up_2"), ("called_down", "down_2"),
                            ("called_up", "up_3"),
                            ("called_down_2", "down_3")):
            at = next(i for i, s in enumerate(steps)
                      if isinstance(s, Still) and s.name == still)
            self.assertIsInstance(steps[at + 1], Snapshot)
            self.assertEqual(steps[at + 1].name, pose)
            self.assertIsInstance(steps[at + 2], Expect)

    def test_presses_rest_and_the_rider(self):
        elevator = made(3)
        trip, = elevator.scenarios()
        presses = [s.at for s in trip.steps if isinstance(s, Press)]
        self.assertEqual(presses, [
            (3, 0, 1), (-2, 4, 1), (-2, 0, 2), (3, 0, 1), (3, 4, 2),
            (-2, 0, 2), (3, 4, 2), (-2, 0, 2)])
        drops = [s for s in trip.steps if isinstance(s, Drop)]
        self.assertEqual(len(drops), 1)
        self.assertEqual(drops[0].at, (0, 0, 1))
        lying = [s.name for s in trip.steps if isinstance(s, Lying)]
        self.assertEqual(lying, ["aboard", "rode_up", "rode_down",
                                 "rode_called_down", "rode_called_up"])
        self.assertIsInstance(trip.steps[-1], Unchanged)
        self.assertEqual(trip.steps[-1].name, "restored")

    def test_cases(self):
        self.assertEqual([c[0] for c in made(1).cases()],
                         ["piston_elevator_1"])
        cases = made(3).cases()
        self.assertEqual([(c[0], c[3]) for c in cases],
                         [("piston_elevator_3", "pass"),
                          ("piston_elevator_3_twin", "fail")])
        self.assertEqual(cases[1][1], made(3).twin())


class SeamTests(unittest.TestCase):

    def test_the_shares_are_seamed_fraction_of_the_built_box(self):
        for d in (1, 3, 8):
            elevator = made(d)
            shares = elevator.seamed()
            for facing, key in (("south", "south"), ("north", "south"),
                                ("east", "east"), ("west", "east")):
                placed = elevator.turned(Frame((0, 63, 0), facing))
                low, high = placed.box(volume=False)
                size = tuple(b - a + 1 for a, b in zip(low, high))
                self.assertEqual(shares[key], seamed_fraction(size))
        shares = made(3).seamed()
        self.assertEqual(round(shares["south"] * 100, 2), 7.86)
        self.assertEqual(round(shares["east"] * 100, 2), 10.79)


class RefusalTests(unittest.TestCase):

    def test_a_rise_that_is_no_whole_number_or_under_1(self):
        for rise in (True, 1.0, "2", None):
            with self.assertRaises(TypeError):
                PistonElevator(rise, casing=STONE, deck=DECK)
        for rise in (0, -1):
            with self.assertRaises(NBTError):
                PistonElevator(rise, casing=STONE, deck=DECK)

    def test_a_mix_or_a_material_for_either(self):
        mix = Mix([(STONE, 1), ("minecraft:andesite", 1)])
        for given in ({"casing": mix}, {"deck": mix},
                      {"casing": Material("minecraft:stone")},
                      {"casing": None}, {"deck": None}):
            arguments = {"casing": STONE, "deck": DECK, **given}
            with self.subTest(given=given):
                with self.assertRaises(TypeError):
                    PistonElevator(3, **arguments)

    def test_a_block_the_game_lacks(self):
        with self.assertRaises(IllegalBlock):
            PistonElevator(3, casing="minecraft:stonee", deck=DECK)
        with self.assertRaises(IllegalBlock):
            PistonElevator(3, casing=STONE, deck="minecraft:smooth_stonee")

    def test_a_deck_of_slime_or_honey_by_name(self):
        for deck, words in (("minecraft:slime_block", "thrown off"),
                            ("minecraft:honey_block",
                             "slime does not stick to honey")):
            with self.assertRaises(NBTError) as caught:
                PistonElevator(3, casing=STONE, deck=deck)
            self.assertIn(words, str(caught.exception))

    def test_a_deck_slime_does_not_carry(self):
        with self.assertRaises(NBTError):
            PistonElevator(3, casing=STONE, deck=GLAZED)

    def test_a_deck_with_no_full_top_is_refused_by_its_own_row(self):
        slab = "minecraft:smooth_stone_slab[type=bottom]"
        with self.assertRaises(NBTError) as caught:
            PistonElevator(3, casing=STONE, deck=slab)
        self.assertIn("its top is not full", str(caught.exception))
        self.assertTrue(str(caught.exception).startswith(
            "PistonElevator refuses deck=minecraft:smooth_stone_slab"),
            caught.exception)

    def test_a_casing_that_carries_no_signal(self):
        with self.assertRaises(NBTError):
            PistonElevator(3, casing="minecraft:glass", deck=DECK)


class ValueTests(unittest.TestCase):

    def test_equal_hashable_immutable_copied_and_pickled(self):
        one, two = made(3), made(3)
        self.assertEqual(one, two)
        self.assertEqual(hash(one), hash(two))
        self.assertNotEqual(one, made(2))
        self.assertIs(copy.copy(one), one)
        self.assertIs(copy.deepcopy(one), one)
        self.assertEqual(pickle.loads(pickle.dumps(one)), one)
        with self.assertRaises(AttributeError):
            one.rise = 4
        self.assertIs(one.circuit(), one.circuit())
        self.assertEqual(one.rise, 3)
        self.assertEqual(one.deck.name, DECK)
        self.assertEqual(one.casing.name, STONE)
        self.assertEqual(lifts.__all__, ["PistonElevator"])


class WordTests(unittest.TestCase):

    def test_it_says_what_it_does_not_judge(self):
        words = made(3).describe()
        for phrase in ("open shaft", "floats", "3 blocks",
                       "A press while it moves",
                       "came to rest whole", "not judged",
                       "plugs"):
            self.assertIn(phrase, words)
        self.assertNotIn("Placed by this frame", words)
        self.assertNotIn("cannot be stood on", words)

    def test_the_two_wires_are_not_what_names_a_side(self):
        # There is a wire on each side of the deck, so go_high and the
        # open shaft are named by the buttons beside them.
        words = made(3).describe()
        self.assertNotIn("wires", words)
        self.assertIn("on the side of the lower wall button (call_low) "
                      "and away from the open shaft (go_high)", words)
        self.assertIn("on the side of the floor button (go_low) and the "
                      "upper wall button (call_high)", words)

    def test_below_rise_3_it_says_the_lower_landing_is_covered(self):
        for rise, phrase in ((1, "a block's step in the way"),
                             (2, "at head height")):
            with self.subTest(rise=rise):
                words = made(rise).describe()
                self.assertIn(phrase, words)
                self.assertIn("the lower landing cannot be stood on: board "
                              "the deck from beside it", words)

    def test_the_cell_beside_the_deck_at_the_upper_floor_is_worded_by_rise(self):
        # Only where the rule keeps (1, d - 1, 1) clear do the words say
        # nothing may stand in it; at rise 1 it is in no volume, the air
        # over the lower floor, and the step is a 1-block drop onto it.
        for rise in (1, 2, 3):
            with self.subTest(rise=rise):
                rule = made(rise)
                words = rule.describe()
                kept = rule.circuit().volume.get((1, rise - 1, 1))
                if rise == 1:
                    self.assertIsNone(kept)
                    self.assertIn("is a 1-block drop onto the lower floor",
                                  words)
                    self.assertNotIn("nothing may stand in it", words)
                else:
                    self.assertEqual(kept, "clear")
                    self.assertIn("is open shaft down to the lower floor: "
                                  "it is beside the slime's path, so "
                                  "nothing may stand in it", words)
                    self.assertNotIn("1-block drop", words)

    def test_a_frame_names_the_sides(self):
        words = made(1).describe(Frame((0, 63, 0), "south"))
        self.assertIn("1 block between", words)
        self.assertIn("steps off the deck south onto the landing", words)
        self.assertIn("the 1-block drop at the upper floor is east of the "
                      "deck, and go_high is west of it", words)
        words = made(1).describe(Frame((0, 63, 0), "west"))
        self.assertIn("steps off the deck west", words)
        self.assertIn("is south of the deck, and go_high is north of it",
                      words)
        words = made(3).describe(Frame((0, 63, 0), "south"))
        self.assertIn("the open shaft at the upper floor is east of the "
                      "deck, and go_high is west of it", words)

    def test_at_rise_1_nothing_calls_the_boarding_cell_shaft(self):
        # At rise 1 the cell beside the deck at the upper floor is the air
        # over the lower floor a rider boards from, which the rise-1 words
        # tell the owner to keep open: no line, framed or not, calls it
        # open shaft, and go_high is named away from the drop.
        for frame in (None, Frame((0, 63, 0), "south"),
                      Frame((0, 63, 0), "east", mirrored=True)):
            with self.subTest(frame=frame):
                words = made(1).describe(frame)
                self.assertNotIn("open shaft", words)
                self.assertIn("away from the 1-block drop (go_high)", words)
                self.assertIn("board the deck from beside it", words)


class Tiling(NamedTuple):
    """An entry of ``proven.TILINGS``' shape, as ``proof.proof_of`` reads
    one; the generated table's own type is used where it has one."""

    counts: tuple
    placed: tuple
    fillings: tuple


class WriterTests(MachineSceneCase):
    """``Builder.machine`` over the elevator, the shipped tables patched
    with tables made here: written at ``run`` at rise 3 in all eight
    frames and at ``tiled`` at rise 8 from a worksite's builder; refused
    without ``allow_destruction``, from a builder no worksite made, and at
    ``proof="static"``."""

    #: The floor block under its local (0, 0, 0), on the scene's top
    #: course, inside one chunk and at an interior site in every frame.
    AT = (8, FLOOR, 8)

    def setUp(self):
        super().setUp()
        self.verdicts: dict = {}
        self.tilings: dict = {}
        for name, table in (("VERDICTS", self.verdicts), ("PLAYED", {}),
                            ("CLASSES", {}), ("TILINGS", self.tilings)):
            patcher = mock.patch.object(proven, name, table, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)

    def table(self, *elevators) -> None:
        for each in elevators:
            circuit = each.circuit()
            scenario, = each.scenarios()
            found = []
            for facing, mirrored in FRAMES:
                turned = circuit.turned(Frame((0, 0, 0), facing,
                                              mirrored=mirrored))
                found.append(proven.Verdict(
                    facing=facing, mirrored=mirrored, outcome="pass",
                    classes=proven.ALL_CLASSES, seams=frozenset(range(16)),
                    positional=True, scenarios=("trip",),
                    scenario_digests=(scenario.digest(),), failed=None,
                    rule=each.cases()[0][0], family="lifts",
                    placed=turned.placed_digest(), deterministic=True,
                    launches=2, repeats=5, game=proven.GAME_VERSION,
                    data_version=proven.DATA_VERSION))
            self.verdicts[circuit.layout_digest()] = tuple(found)

    def tile(self, count: int) -> None:
        ran = [made(d) for d in PistonElevator.RISES]
        self.table(*ran)
        circuit = made(count).circuit()
        tiling_type = getattr(proven, "Tiling", Tiling)
        self.tilings[circuit.tiling_digest()] = tiling_type(
            counts=tuple((each.rise, each.circuit().layout_digest())
                         for each in ran),
            placed=tuple(
                (facing, mirrored, circuit.turned(Frame(
                    (0, 0, 0), facing,
                    mirrored=mirrored)).placed_tiling_digest())
                for facing, mirrored in FRAMES),
            fillings=((),))

    def site(self):
        directory, save = self.scene()
        site = Worksite.open(directory, (-16, -16), (47, 47), name="lift")
        return directory, site, site.builder()

    def write(self, elevator, frame, **given):
        directory, site, b = self.site()
        placed = elevator.turned(frame)
        low, high = placed.box(volume=False)
        self.assertIsNotNone(site_class(low, tuple(
            top - bottom + 1 for bottom, top in zip(low, high))),
            "an interior site")
        given.setdefault("allow_destruction", True)
        result = b.machine(placed, doorstep=placed.world_cell(
            elevator.doorstep), dig=True, **given)
        return site, b, placed, result

    def test_at_rise_3_it_is_written_at_run_in_all_eight_frames(self):
        elevator = made(3)
        self.table(elevator)
        for facing, mirrored in FRAMES:
            frame = Frame(self.AT, facing, mirrored=mirrored)
            with self.subTest(frame=frame):
                site, b, placed, result = self.write(elevator, frame)
                self.assertEqual(result.proof.level, "run",
                                 str(result.proof))
                self.assertEqual(result.flights, ("rest", 0))
                for port in ("go_high", "call_high"):
                    cell = placed.world_cell(elevator.circuit()
                                             .ports[port].cell)
                    self.assertIn(f"the walk to port {port!r} at {cell}: "
                                  f"its rule gives it no stand",
                                  result.unjudged)
                self.assertEqual(placed.verify(site.save, at_rest=True,
                                               motion=True), [])
                finished = b.finish()
                self.assertEqual((finished.machines,
                                  finished.machines_not_at_rest), ([], []))

    def test_the_lower_floor_walks_onto_the_deck_at_every_rise_run(self):
        # The upper landing lies over the lower one, rise apart, so below
        # rise 3 the lower landing has no room to stand on and the deck is
        # boarded from beside it; from rise 3 the landing is walked onto.
        # Both halves are walked here, with no jump, from the doorstep.
        frame_of = {1: ("south", False), 2: ("west", True),
                    3: ("east", False)}
        for rise in PistonElevator.RISES:
            elevator = made(rise)
            self.table(elevator)
            facing, mirrored = frame_of[rise]
            frame = Frame(self.AT, facing, mirrored=mirrored)
            with self.subTest(rise=rise, frame=frame):
                site, _, placed, _ = self.write(elevator, frame)
                low, high = placed.box(volume=True)
                walked = reachable(
                    site.save, placed.world_cell(elevator.doorstep),
                    tuple(v - 3 for v in low), tuple(v + 3 for v in high),
                    allow_jump=False)
                self.assertIn(placed.world_cell(elevator.DECK),
                              walked.reached)
                self.assertEqual(
                    placed.world_cell((0, -1, 2)) in walked.reached,
                    rise >= 3)
                self.assertEqual(walked.stranded, frozenset())

    def test_at_rise_8_it_is_written_tiled(self):
        self.tile(8)
        for facing, mirrored in (("south", False), ("east", True)):
            frame = Frame(self.AT, facing, mirrored=mirrored)
            with self.subTest(frame=frame):
                _, _, _, result = self.write(made(8), frame)
                self.assertEqual(result.proof.level, "tiled",
                                 str(result.proof))

    def refused(self, b, directory, save, call, kind, words):
        save.save()
        before = regions(directory)
        drawn = b.rng.getstate()
        with self.assertRaises(kind) as caught:
            call()
        self.assertIn(words, str(caught.exception))
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)

    def test_refused_without_allow_destruction_or_a_worksite_or_at_static(
            self):
        elevator = made(3)
        frame = Frame(self.AT, "south")
        placed = elevator.turned(frame)
        doorstep = placed.world_cell(elevator.doorstep)
        self.table(elevator)
        directory, site, b = self.site()
        self.refused(b, directory, site.save,
                     lambda: b.machine(placed, doorstep=doorstep, dig=True),
                     NBTError,
                     "so it is written only with allow_destruction=True")
        directory, save = self.scene()
        plain = Builder(save)
        self.refused(plain, directory, save,
                     lambda: plain.machine(placed, doorstep=doorstep,
                                           dig=True,
                                           allow_destruction=True),
                     Refused,
                     "a destructive machine is built only from a "
                     "worksite's site.builder()")
        self.verdicts.clear()
        directory, site, b = self.site()
        self.refused(b, directory, site.save,
                     lambda: b.machine(placed, doorstep=doorstep, dig=True,
                                       allow_destruction=True,
                                       proof="static"),
                     Refused,
                     "not judged, and the game has not run this layout")


if __name__ == "__main__":
    unittest.main()
