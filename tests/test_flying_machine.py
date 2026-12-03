"""FlyingMachine: the catalog's "slime and honey flying machines".

Held here, with no game: each circuit to group 4's design's tables (4.1)
and to the layouts the design's prototypes flew, its ports -- the top
lever of an upright machine not walked to -- its flights, its tiles, the
motion model's replay of every sample and of the twin, its arithmetic, its
one scenario, its refusals and its words; and the writer, under a verdict
and tiling table made here, writing it at ``run`` and at ``tiled`` from a
worksite's builder in all eight frames, and refusing it without
``allow_destruction`` and at ``proof="static"``.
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

from heaton_voxel.craft import motion  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.build.machines import flying, proven  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    HAND,
    Flight,
    Port,
)
from heaton_voxel.craft.build.machines.flying import (  # noqa: E402
    FlyingMachine,
)
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    Expect,
    Snapshot,
    Still,
    Unchanged,
    Use,
    Wake,
    site_class,
)
from heaton_voxel.craft.build.machines.standing import (  # noqa: E402
    motion_check,
)
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.worksite import Worksite  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase, regions  # noqa: E402

#: The eight turns and hands a rule is asked in.
FRAMES = tuple((facing, mirrored) for mirrored in (False, True)
               for facing in ("south", "west", "north", "east"))

HEADINGS = ("level", "up", "down")
STICKIES = ("slime", "honey")
SAMPLES = tuple((heading, sticky, d) for heading in HEADINGS
                for sticky in STICKIES for d in (1, 2, 3))

OBSIDIAN = "minecraft:obsidian"
AIR = "minecraft:air"
LAMP = "minecraft:redstone_lamp[lit=false]"
STICKY_BLOCKS = {"slime": "minecraft:slime_block",
                 "honey": "minecraft:honey_block"}


def lever(facing: str) -> str:
    return f"minecraft:lever[face=wall,facing={facing},powered=false]"


def observer(facing: str) -> str:
    return f"minecraft:observer[facing={facing},powered=false]"


def piston(facing: str, sticky: bool = True) -> str:
    block = "sticky_piston" if sticky else "piston"
    return f"minecraft:{block}[extended=false,facing={facing}]"


#: The layout digests of the design's prototypes (``core-set/group4/proto/
#: fly.py``'s ``level(d, sticky)`` and ``fly2.py``'s ``vertical(d, sticky,
#: rest=)``), which flew in the game on 2026-12-01 in all eight frames, as
#: today's library writes their cells. No run log records a digest; the
#: steward's vendoring run gives the pins it writes, and a change to any
#: here is a layout the prototypes did not fly.
LAYOUT_DIGESTS = {
    ("level", "slime", 1): ("76e8e222f2a05e63216e67da708ec3f8"
                            "03d94cfe89d0c2b9102d0fa587b77616"),
    ("level", "slime", 2): ("aee53eaa49ad03110aa59fbc546590cc"
                            "babfd9c111b4b283fff53e4bfbbb9bc3"),
    ("level", "slime", 3): ("ec92343d46a28d35b92f165c0eba0c7d"
                            "40dd0d605a99b98d051867a7c4baa15e"),
    ("level", "honey", 1): ("cb89a09ad094dd41fc001a6c37e041b4"
                            "dd83889fe7f2313ca554becb39a30c00"),
    ("level", "honey", 2): ("6825c2d0d0d7b21e6e661eb28aae1672"
                            "54451a2b2e658e3224038099ef3f4da1"),
    ("level", "honey", 3): ("b0d68bb3c1df8856618baf0f813a542e"
                            "ed8fa542ac84b9790f03a2cb244d634c"),
    ("up", "slime", 1): ("badbf2ab786291a3acfc8622b23201cb"
                         "d3982c5196ee06298327ee8e633a6d0b"),
    ("up", "slime", 2): ("dc75bd2c5fda64da8e394b024e665f58"
                         "0c9d125fc31eff3f70009dc89709bfe1"),
    ("up", "slime", 3): ("fd2e743a371c504a131a024b2876932f"
                         "566dfeacb3bab2ead871da619ac50a01"),
    ("up", "honey", 1): ("b711aaef57dffdb104629b0bc700a3ae"
                         "08b2f8d8a5f8d42769570eb35514ffe2"),
    ("up", "honey", 2): ("694078cf139f6a4a8201bc72da79c056"
                         "2b84b883a3a2743b479c3652fa62a5d9"),
    ("up", "honey", 3): ("68217458a505515000737677018aa57d"
                         "9b3c0add2974b483190890fe59f2ea7d"),
    ("down", "slime", 1): ("2adfce3e84d8004af88a6edb4a062046"
                           "5595df12af8fb9e6ae95f7f2e6a59f05"),
    ("down", "slime", 2): ("3b182b7022f7c1326d46bc12524d40ee"
                           "9e5a14516c19f41b17a0de238591b2a2"),
    ("down", "slime", 3): ("2ef41cc7e8dcdec2caf1c450b4f648eb"
                           "691d735eeaf58c5fbcf4bb998b803810"),
    ("down", "honey", 1): ("9e455099a7e82e884d4c3233eb1c0df2"
                           "08abcb838d746d9dfadd1b25b0f171b1"),
    ("down", "honey", 2): ("58f8add7405d09bfbd9080b00ef7eddd"
                           "54a327f48b0595ff978461d366ec8cd1"),
    ("down", "honey", 3): ("f6a006c68c5b2f589084b4614e66019c"
                           "f8a212662cc1585a5937987b9e1e85fc"),
}
#: ``fly.py``'s ``level(3, plain=True)``, the twin the game failed in
#: every copy of every frame.
TWIN_DIGEST = ("394af6fd721876bb9f3d3361166a3a58"
               "e91cc265304cbe7b58de5fbf6fd8b65d")


def engine_cells(heading: str, sticky: str, k: int, *,
                 plain: bool = False) -> dict:
    """The design's engine, 4.1's tables, ``k`` blocks along, as state
    text."""
    s = STICKY_BLOCKS[sticky]
    if heading == "level":
        return {(k + 1, 1, 0): s, (k + 2, 1, 0): s,
                (k + 1, 1, 1): observer("west"),
                (k + 2, 1, 1): piston("east"),
                (k + 3, 1, 0): piston("west", not plain),
                (k + 4, 1, 0): observer("east"),
                (k + 3, 1, 1): s, (k + 4, 1, 1): s}
    return {(0, k + 1, 0): s, (0, k + 2, 0): s,
            (1, k + 1, 0): observer("down"),
            (1, k + 2, 0): piston("up", not (plain and heading == "down")),
            (0, k + 3, 0): piston("down", not (plain and heading == "up")),
            (0, k + 4, 0): observer("up"),
            (1, k + 3, 0): s, (1, k + 4, 0): s}


def design_cells(heading: str, sticky: str, d: int, *,
                 plain: bool = False) -> dict:
    """4.1's tables, written out again by hand, as state text."""
    if heading == "level":
        cells = engine_cells(heading, sticky, 0, plain=plain)
        cells.update({(0, 1, 0): OBSIDIAN, (0, 1, 1): lever("south"),
                      (d + 5, 1, 1): OBSIDIAN,
                      (d + 5, 1, 0): lever("north")})
        return cells
    cells = engine_cells(heading, sticky, 0 if heading == "up" else d,
                         plain=plain)
    cells.update({(0, 0, 0): OBSIDIAN, (1, 0, 0): lever("east"),
                  (1, d + 5, 0): OBSIDIAN, (0, d + 5, 0): LAMP,
                  (1, d + 6, 0): OBSIDIAN, (0, d + 6, 0): lever("west")})
    return cells


def design_volume(heading: str, d: int) -> dict:
    """4.1's volume, written out again by hand."""
    volume = {}
    if heading == "level":
        for x in range(0, d + 6):
            for cell in ((x, 0, 0), (x, 0, 1), (x, 2, 0), (x, 2, 1),
                         (x, 1, -1), (x, 1, 2)):
                volume[cell] = "clear"
        for x in range(5, d + 5):
            volume[(x, 1, 0)] = volume[(x, 1, 1)] = "flight"
        return volume
    for y in range(0, d + 6):
        for cell in ((-1, y, 0), (2, y, 0), (0, y, -1), (1, y, -1),
                     (0, y, 1), (1, y, 1)):
            volume[cell] = "clear"
    corridor = range(5, d + 5) if heading == "up" else range(1, d + 1)
    for y in corridor:
        volume[(0, y, 0)] = volume[(1, y, 0)] = "flight"
    return volume


def design_flights(heading: str, d: int) -> tuple:
    """4.1's flights, written out again by hand."""
    if heading == "level":
        rest = tuple(sorted(engine_cells("level", "slime", 0)))
        return (Flight("out", "launch",
                       (((2, 1, 1), "extend"), ((2, 1, 1), "drop"),
                        ((4, 1, 0), "extend"), ((4, 1, 0), "retract")),
                       (1, 0, 0), d, carries=rest),
                Flight("back", "recall",
                       (((d + 3, 1, 0), "extend"), ((d + 3, 1, 0), "drop"),
                        ((d + 1, 1, 1), "extend"),
                        ((d + 1, 1, 1), "retract")),
                       (-1, 0, 0), d, after="out"))
    climb = (((1, 2, 0), "extend"), ((1, 2, 0), "drop"),
             ((0, 4, 0), "extend"), ((0, 4, 0), "retract"))
    descend = (((0, d + 3, 0), "extend"), ((0, d + 3, 0), "drop"),
               ((1, d + 1, 0), "extend"), ((1, d + 1, 0), "retract"))
    if heading == "up":
        rest = tuple(sorted(engine_cells("up", "slime", 0)))
        return (Flight("out", "launch", climb, (0, 1, 0), d, carries=rest),
                Flight("back", "recall", descend, (0, -1, 0), d,
                       after="out"))
    rest = tuple(sorted(engine_cells("down", "slime", d)))
    return (Flight("out", "launch", descend, (0, -1, 0), d, carries=rest),
            Flight("back", "recall", climb, (0, 1, 0), d, after="out"))


def texts(cells) -> dict:
    return {cell: str(state) for cell, state in cells.items()}


def travels(flight: Flight) -> tuple:
    """A flight's cycle as the motion model's travels."""
    word = {"extend": (True, False), "drop": (False, True),
            "retract": (False, False)}
    return tuple(motion.Travel(cell, *word[travel])
                 for cell, travel in flight.cycle)


class LayoutTests(unittest.TestCase):
    """Each circuit is 4.1's tables and the prototypes' layout."""

    def test_each_circuit_is_the_designs_table_and_the_prototypes(self):
        for heading, sticky, d in SAMPLES:
            with self.subTest(heading=heading, sticky=sticky, d=d):
                circuit = FlyingMachine(d, heading=heading,
                                        sticky=sticky).circuit()
                self.assertEqual(texts(circuit.blocks),
                                 design_cells(heading, sticky, d))
                self.assertEqual(dict(circuit.volume),
                                 design_volume(heading, d))
                self.assertEqual(circuit.layout_digest(),
                                 LAYOUT_DIGESTS[(heading, sticky, d)])
                self.assertEqual(circuit.name, "flying machine")
                self.assertEqual(dict(circuit.nets), {})
                self.assertEqual(dict(circuit.strokes), {})
                self.assertTrue(circuit.destructive)
                self.assertEqual(circuit.block_entities, {})

    def test_its_twin_is_the_lead_piston_plain_and_the_prototypes(self):
        twin = FlyingMachine(3).twin()
        self.assertEqual(texts(twin.blocks),
                         design_cells("level", "slime", 3, plain=True))
        self.assertEqual(twin.layout_digest(), TWIN_DIGEST)
        self.assertEqual(twin.name, "flying machine, lead piston not sticky")
        self.assertIsNone(twin.tiles)
        self.assertEqual(twin.flights, FlyingMachine(3).circuit().flights)
        changed = {cell for cell, state in twin.blocks.items()
                   if FlyingMachine(3).circuit().blocks[cell] != state}
        self.assertEqual(changed, {(3, 1, 0)})
        for heading in ("up", "down"):
            made = FlyingMachine(2, heading=heading)
            self.assertEqual(texts(made.twin().blocks),
                             design_cells(heading, "slime", 2, plain=True))

    def test_its_ports_the_top_lever_unwalked_every_other_stood(self):
        for heading, sticky, d in SAMPLES:
            with self.subTest(heading=heading, sticky=sticky, d=d):
                ports = FlyingMachine(d, heading=heading,
                                      sticky=sticky).circuit().ports
                self.assertEqual(set(ports), {"launch", "recall"})
                self.assertTrue(all(port.kind == HAND
                                    for port in ports.values()))
                if heading == "level":
                    self.assertEqual(
                        ports["launch"],
                        Port("launch", (0, 1, 1), "south", HAND,
                             stand=(0, -1, 2)))
                    self.assertEqual(
                        ports["recall"],
                        Port("recall", (d + 5, 1, 0), "north", HAND,
                             stand=(d + 5, -1, -1)))
                    continue
                low, high = (("launch", "recall") if heading == "up"
                             else ("recall", "launch"))
                self.assertEqual(ports[low],
                                 Port(low, (1, 0, 0), "south", HAND,
                                      stand=(1, -1, 1)))
                self.assertEqual(ports[high],
                                 Port(high, (0, d + 6, 0), "west", HAND,
                                      walked=False))
        for heading, doorstep in (("level", (0, -1, 3)),
                                  ("up", (1, -1, 2)), ("down", (1, -1, 2))):
            self.assertEqual(FlyingMachine(3, heading=heading).doorstep,
                             doorstep)

    def test_its_flights_are_the_designs(self):
        for heading in HEADINGS:
            for d in (1, 3, 8):
                with self.subTest(heading=heading, d=d):
                    made = FlyingMachine(d, heading=heading)
                    self.assertEqual(made.circuit().flights,
                                     design_flights(heading, d))

    def test_its_flight_poses_put_the_engine_at_each_dock(self):
        for heading, sticky, d in SAMPLES:
            made = FlyingMachine(d, heading=heading, sticky=sticky)
            circuit = made.circuit()
            far = d - made.rest
            for name, k, at in (("out", d, far), ("back", d, made.rest)):
                pose = texts(circuit.flight_pose(name, k))
                for cell, text in engine_cells(heading, sticky, at).items():
                    self.assertEqual(pose[cell], text,
                                     (heading, sticky, d, name, cell))

    def test_one_tiling_text_at_distances_1_2_3_and_7(self):
        for heading in HEADINGS:
            for sticky in STICKIES:
                with self.subTest(heading=heading, sticky=sticky):
                    circuits = [FlyingMachine(d, heading=heading,
                                              sticky=sticky).circuit()
                                for d in (1, 2, 3, 7)]
                    self.assertEqual(
                        len({c.tiling_text() for c in circuits}), 1)
                    self.assertEqual(
                        len({c.tiling_digest() for c in circuits}), 1)
                    self.assertEqual(
                        [c.tiles.count for c in circuits], [1, 2, 3, 7])

    def test_its_unit_is_one_slice_of_corridor_and_its_tail_the_far_end(self):
        for heading, axis, at in (("level", 0, 5), ("up", 1, 5),
                                  ("down", 1, 1)):
            for d in (1, 3):
                tiles = FlyingMachine(d, heading=heading).circuit().tiles
                volume = design_volume(heading, d)
                self.assertEqual(tiles.step,
                                 (1, 0, 0) if axis == 0 else (0, 1, 0))
                self.assertEqual(sorted(tiles.unit), sorted(
                    cell for cell in volume if cell[axis] == at))
                self.assertEqual(
                    sorted(kind for cell, kind in volume.items()
                           if cell in tiles.unit),
                    ["clear"] * 6 + ["flight"] * 2)
                cells = set(design_cells(heading, "slime", d)) | set(volume)
                edge = d + 5 if at == 5 else d + 1
                self.assertEqual(sorted(tiles.tail), sorted(
                    cell for cell in cells if cell[axis] >= edge))

    def test_it_has_no_casing(self):
        self.assertIsNone(FlyingMachine(3).casing)
        self.assertEqual(FlyingMachine(3).circuit().casing, frozenset())


class MotionTests(unittest.TestCase):
    """The writer's check 13 over every sample, and the motion model's
    replay of the twin."""

    def test_the_motion_check_finds_nothing_against_any_sample(self):
        for heading, sticky, d in SAMPLES + (("level", "slime", 8),
                                             ("up", "honey", 8),
                                             ("down", "slime", 8)):
            with self.subTest(heading=heading, sticky=sticky, d=d):
                placed = FlyingMachine(d, heading=heading,
                                       sticky=sticky).at(0, 63, 0)
                found = motion_check(placed)
                self.assertEqual((found.faults, found.unjudged), ((), ()))
                self.assertEqual(found.judged, ("motion",))

    def test_the_twin_flies_one_whole_cycle_and_is_torn_at_cycle_2(self):
        twin = FlyingMachine(3).twin()
        out = twin.flight("out")
        flown = motion.flight(PlanView.of(twin.blocks), travels(out),
                              out.step, limit=out.cycles + 1)
        self.assertEqual(flown.cycles, 1)
        self.assertIsNone(flown.stop)
        self.assertTrue(flown.torn.startswith("cycle 2, travel 1"),
                        flown.torn)
        found = motion_check(twin.at(0, 63, 0))
        self.assertEqual(found.faults[0],
                         "flight 'out' is torn: cycle 2, travel 1: no piston "
                         "stands at (3, 65, 1), where the cycle names one: "
                         "it holds minecraft:air")
        self.assertIn("flight 'out': after cycle 1, (1, 65, 0) holds "
                      "minecraft:slime_block, where its rule's pose has "
                      "nothing", found.faults)
        self.assertTrue(any(entry.startswith("flight 'back': it starts "
                                             "where flight 'out' ends")
                            for entry in found.unjudged), found.unjudged)

    def test_every_sample_flies_its_distance_to_a_stop_each_way(self):
        for heading, sticky, d in SAMPLES:
            with self.subTest(heading=heading, sticky=sticky, d=d):
                circuit = FlyingMachine(d, heading=heading,
                                        sticky=sticky).circuit()
                view = PlanView.of(circuit.blocks)
                for name in ("out", "back"):
                    flight = circuit.flight(name)
                    flown = motion.flight(view, travels(flight), flight.step,
                                          limit=flight.cycles + 1)
                    self.assertEqual((flown.cycles, flown.torn), (d, ""))
                    self.assertIsNotNone(flown.stop)
                    view = flown.view
                self.assertEqual(
                    {cell: str(view.state(cell)) for cell in circuit.blocks},
                    texts(circuit.blocks))


class ArithmeticTests(unittest.TestCase):

    def test_a_leg_is_4_plus_10_d_and_4_more_for_the_top_levers_push_back(
            self):
        for d in (1, 2, 3, 12):
            leg = 4 + 10 * d
            self.assertEqual(dict(FlyingMachine(d).arithmetic()), {
                "out_1": leg, "back_1": leg, "out_2": leg, "back_2": leg})
            self.assertEqual(dict(FlyingMachine(d, heading="up")
                                  .arithmetic()),
                             {"out_1": leg, "back_1": leg, "out_2": leg,
                              "back_2": leg + 4})
            self.assertEqual(dict(FlyingMachine(d, heading="down",
                                                sticky="honey")
                                  .arithmetic()),
                             {"out_1": leg, "back_1": leg,
                              "out_2": leg + 4, "back_2": leg})
        made = FlyingMachine(2, heading="up")
        self.assertEqual(made.measures(), {"trip": dict(made.arithmetic())})

    def test_each_still_of_the_trip_is_a_measure_of_the_arithmetic(self):
        for heading in HEADINGS:
            made = FlyingMachine(2, heading=heading)
            scenario, = made.scenarios()
            stills = [step.name for step in scenario.steps
                      if isinstance(step, Still)]
            self.assertEqual(stills, list(made.arithmetic()))


class ScenarioTests(unittest.TestCase):

    def expected(self, heading: str, sticky: str, d: int) -> tuple:
        """The trip of 4.1, written out again by hand."""
        made = FlyingMachine(d, heading=heading, sticky=sticky)
        if heading == "level":
            launch, recall, rest, far = (0, 1, 1), (d + 5, 1, 0), 0, d
            timeout = 40 + 12 * d
        elif heading == "up":
            launch, recall, rest, far = (1, 0, 0), (0, d + 6, 0), 0, d
            timeout = 60 + 12 * d
        else:
            launch, recall, rest, far = (0, d + 6, 0), (1, 0, 0), d, 0
            timeout = 60 + 12 * d
        circuit = made.circuit()

        def whole(at):
            return [Expect(cell, dict(circuit.flight_pose("out", d)[cell]
                                      .properties)
                           if at == far else
                           dict(circuit.blocks[cell].properties),
                           block=text.split("[")[0])
                    for cell, text in sorted(
                        engine_cells(heading, sticky, at).items())]

        resting = engine_cells(heading, sticky, rest)
        away = whole(far) + [
            Expect(cell, block=AIR) for cell in sorted(resting)
            if cell not in engine_cells(heading, sticky, far)]
        steps = [Snapshot("rest"), Wake(), Unchanged("rest")]
        for n in (1, 2):
            steps += [Use(launch), Still(timeout=timeout, name=f"out_{n}")]
            steps += [Snapshot("out_1")] if n == 1 else []
            steps += away
            steps += [Use(recall), Still(timeout=timeout, name=f"back_{n}")]
            steps += [Snapshot("back_1")] if n == 1 else []
            steps += whole(rest)
        steps.append(Unchanged("rest", name="restored"))
        return tuple(steps)

    def test_its_one_scenario_is_the_trip_step_for_step(self):
        for heading, sticky, d in (("level", "slime", 1),
                                   ("level", "honey", 3),
                                   ("up", "slime", 2), ("down", "honey", 3)):
            with self.subTest(heading=heading, sticky=sticky, d=d):
                scenario, = FlyingMachine(d, heading=heading,
                                          sticky=sticky).scenarios()
                self.assertEqual(scenario.name, "trip")
                self.assertEqual(scenario.steps,
                                 self.expected(heading, sticky, d))

    def test_the_far_dock_is_read_whole_and_the_cells_it_leaves_air(self):
        scenario, = FlyingMachine(1).scenarios()
        expects = [step for step in scenario.steps
                   if isinstance(step, Expect)]
        observer_at = [step for step in expects if step.at == (5, 1, 0)]
        self.assertEqual(observer_at[0].props,
                         {"facing": "east", "powered": "false"})
        self.assertEqual(observer_at[0].block, "minecraft:observer")
        piston_at = [step for step in expects if step.at == (3, 1, 1)][0]
        self.assertEqual((piston_at.block, piston_at.props),
                         ("minecraft:sticky_piston",
                          {"extended": "false", "facing": "east"}))
        left = [step.at for step in expects if step.block == AIR]
        self.assertEqual(left, [(1, 1, 0), (1, 1, 1)] * 2)


class CaseTests(unittest.TestCase):

    def test_its_cases_and_only_one_twin(self):
        found = []
        for heading, sticky, d in SAMPLES:
            found += FlyingMachine(d, heading=heading, sticky=sticky).cases()
        self.assertEqual(len(found), 19)
        ids = [case for case, _, _, _ in found]
        self.assertIn("flying_machine_level_slime_3", ids)
        self.assertIn("flying_machine_down_honey_2", ids)
        twins = [entry for entry in found if entry[3] == "fail"]
        self.assertEqual([entry[0] for entry in twins],
                         ["flying_machine_level_slime_3_twin"])
        self.assertEqual(twins[0][1], FlyingMachine(3).twin())
        self.assertEqual(twins[0][2], FlyingMachine(3).scenarios())


class ValueTests(unittest.TestCase):

    def test_a_distance_heading_or_sticky_it_does_not_have_is_refused(self):
        for distance in (0, -1):
            with self.assertRaises(NBTError) as caught:
                FlyingMachine(distance)
            self.assertIn("flies 1 block or more", str(caught.exception))
        for distance in (1.0, True, "3", None):
            with self.assertRaises(TypeError):
                FlyingMachine(distance)
        with self.assertRaises(NBTError) as caught:
            FlyingMachine(3, heading="sideways")
        self.assertIn("has no heading 'sideways'", str(caught.exception))
        with self.assertRaises(NBTError) as caught:
            FlyingMachine(3, sticky="glue")
        self.assertIn("has no sticky 'glue'", str(caught.exception))
        for given in ({"heading": 1}, {"sticky": None}):
            with self.assertRaises(TypeError):
                FlyingMachine(3, **given)
        with self.assertRaises(TypeError):
            FlyingMachine(3, "up")

    def test_equal_hashable_immutable_copied_and_pickled_as_itself(self):
        made = FlyingMachine(2, heading="up", sticky="honey")
        same = FlyingMachine(2, heading="up", sticky="honey")
        self.assertEqual(made, same)
        self.assertEqual(hash(made), hash(same))
        self.assertNotEqual(made, FlyingMachine(2, heading="down",
                                                sticky="honey"))
        self.assertNotEqual(made, FlyingMachine(3, heading="up",
                                                sticky="honey"))
        with self.assertRaises(AttributeError):
            made.distance = 3
        with self.assertRaises(AttributeError):
            del made.heading
        self.assertIs(copy.copy(made), made)
        self.assertIs(copy.deepcopy(made), made)
        self.assertEqual(pickle.loads(pickle.dumps(made)), made)
        self.assertIs(made.circuit(), made.circuit())
        self.assertIs(made.twin(), made.twin())

    def test_a_placement_is_the_circuits(self):
        made = FlyingMachine(3, heading="down")
        frame = Frame((5, 63, 7), "west", mirrored=True)
        self.assertEqual(made.turned(frame), made.circuit().turned(frame))
        self.assertEqual(made.at(5, 63, 7), made.circuit().at(5, 63, 7))


class WordTests(unittest.TestCase):

    def test_describe_says_what_starts_and_stops_it_and_what_it_is_honest(
            self):
        said = FlyingMachine(8).describe()
        for words in ("the lever at the near dock (launch) sends it out",
                      "the lever at the far dock (recall) sends it back",
                      "meets the far obsidian",
                      "strands the engine one block short of the dock, "
                      "where neither lever reaches it",
                      "pushed into the far lever and pops it off",
                      "is dragged along with the engine or stops it",
                      "Nothing may be hung on it by this rule",
                      "A chunk border in its path is not judged",
                      "A level flight of 62 blocks or more heading north or "
                      "south cannot be written from the shipped table"):
            self.assertIn(words, said)
        self.assertNotIn("nothing to stand on", said)
        self.assertNotIn("Placed by this frame", said)

    def test_describe_says_a_stray_block_moves_the_up_machines_lamp(self):
        up = FlyingMachine(3, heading="up").describe()
        self.assertIn("one ahead of the observer column is pushed into the "
                      "lamp's place and the lamp into the top lever's, "
                      "which pops off, so the lamp must be put back under "
                      "the lever as well", up)
        self.assertNotIn("pushed into the far lever", up)
        down = FlyingMachine(3, heading="down").describe()
        self.assertIn("one ahead of the observer column is pushed into the "
                      "far lever and pops it off", down)
        self.assertNotIn("lamp's place", down)

    def test_describe_says_the_top_lever_has_no_stand(self):
        up = FlyingMachine(6, heading="up").describe()
        self.assertIn("The top lever, the recall lever, hangs 12 blocks up "
                      "with nothing to stand on", up)
        self.assertIn("reach it from the air or by your own way up", up)
        down = FlyingMachine(2, heading="down").describe()
        self.assertIn("The top lever, the launch lever, hangs 8 blocks up",
                      down)

    def test_describe_names_the_compass_heading_by_the_frame(self):
        made = FlyingMachine(3)
        for facing, mirrored, out, back in (
                ("south", False, "east", "west"),
                ("west", False, "south", "north"),
                ("north", False, "west", "east"),
                ("east", False, "north", "south"),
                ("south", True, "west", "east")):
            said = made.describe(Frame((0, 0, 0), facing, mirrored=mirrored))
            self.assertIn(f"Placed by this frame it flies out {out} and "
                          f"back {back}.", said)
        said = FlyingMachine(3, heading="up").describe(
            Frame((0, 0, 0), "west"))
        self.assertIn("flies straight up and down, and its bottom lever is "
                      "pulled from its west side", said)

    def test_the_docstring_cites_the_family_and_says_what_is_ours(self):
        doc = flying.__doc__
        self.assertIn('"Tutorial:Flying\nmachines"', doc)
        self.assertIn("no grid of it was consulted or copied", doc)
        self.assertIn("Ours, from the\nparts' own code", doc)


class Tiling(NamedTuple):
    """An entry of ``proven.TILINGS``' shape, as ``proof.proof_of`` reads
    one; the generated table's own type is used where it has one."""

    counts: tuple
    placed: tuple
    fillings: tuple


class WriterTests(MachineSceneCase):
    """``Builder.machine`` over the flying machine, the shipped verdict,
    play, class and tiling tables patched with tables made here, from a
    worksite's builder: written at ``run`` at distance 3 and at ``tiled``
    at distance 8 in all eight frames, refused without
    ``allow_destruction`` and at ``proof="static"``."""

    #: Where it stands: the floor block under its local (0, 0, 0), on the
    #: scene's top course, at an interior site in every frame at distances
    #: 3 and 8, and in the middle of the scene, so that what a machine's
    #: play reaches -- the signal check reads 16 blocks round it -- stays
    #: inside the chunks the scene holds.
    AT = (16, FLOOR, 16)

    def setUp(self):
        super().setUp()
        self.verdicts: dict = {}
        self.tilings: dict = {}
        for name, table in (("VERDICTS", self.verdicts), ("PLAYED", {}),
                            ("CLASSES", {}), ("TILINGS", self.tilings)):
            patcher = mock.patch.object(proven, name, table, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)

    def table(self, *made) -> None:
        """A pass of ``trip`` for each of ``made`` at each of the eight
        frames, over every class, pinned to its turned layout's own
        digest, as a run of the game would pin it."""
        for each in made:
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
                    rule=each.cases()[0][0], family="flyers",
                    placed=turned.placed_digest(), deterministic=True,
                    launches=2, repeats=5, game=proven.GAME_VERSION,
                    data_version=proven.DATA_VERSION))
            self.verdicts[circuit.layout_digest()] = tuple(found)

    def tile(self, heading: str, count: int) -> None:
        """Verdicts for distances 1, 2 and 3, and the tiling, as the game's
        runs would table them."""
        ran = [FlyingMachine(d, heading=heading) for d in (1, 2, 3)]
        self.table(*ran)
        made = FlyingMachine(count, heading=heading).circuit()
        tiling_type = getattr(proven, "Tiling", Tiling)
        self.tilings[made.tiling_digest()] = tiling_type(
            counts=tuple((each.distance, each.circuit().layout_digest())
                         for each in ran),
            placed=tuple(
                (facing, mirrored, made.turned(Frame(
                    (0, 0, 0), facing,
                    mirrored=mirrored)).placed_tiling_digest())
                for facing, mirrored in FRAMES),
            fillings=((),))

    def site(self):
        """``(directory, site, b)``: a fresh scene, a worksite over the
        whole of it, and its builder."""
        directory, save = self.scene()
        site = Worksite.open(directory, (-16, -16), (47, 47), name="flyer")
        return directory, site, site.builder()

    def write(self, made, frame, **given):
        directory, site, b = self.site()
        placed = made.turned(frame)
        low, high = placed.box(volume=False)
        index = site_class(low, tuple(top - bottom + 1
                                      for bottom, top in zip(low, high)))
        self.assertIsNotNone(index, "an interior site")
        given.setdefault("allow_destruction", True)
        result = b.machine(placed,
                           doorstep=placed.world_cell(made.doorstep),
                           **given)
        return site, b, placed, result

    def test_at_distance_3_it_is_written_at_run_in_all_eight_frames(self):
        made = FlyingMachine(3)
        self.table(made)
        for facing, mirrored in FRAMES:
            frame = Frame(self.AT, facing, mirrored=mirrored)
            with self.subTest(frame=frame):
                site, b, placed, result = self.write(made, frame)
                self.assertEqual(result.proof.level, "run",
                                 str(result.proof))
                self.assertEqual(result.proof.digest,
                                 LAYOUT_DIGESTS[("level", "slime", 3)])
                self.assertEqual((result.written, result.already,
                                  result.cleared), (12, 0, 0))
                self.assertEqual(result.flights, ("rest", 0))
                self.assertEqual(placed.verify(site.save, at_rest=True,
                                               motion=True), [])
                finished = b.finish()
                self.assertEqual((finished.machines,
                                  finished.machines_not_at_rest), ([], []))

    def test_at_distance_8_it_is_written_tiled_in_all_eight_frames(self):
        self.tile("level", 8)
        made = FlyingMachine(8)
        for facing, mirrored in FRAMES:
            frame = Frame(self.AT, facing, mirrored=mirrored)
            with self.subTest(frame=frame):
                site, b, placed, result = self.write(made, frame)
                self.assertEqual(result.proof.level, "tiled",
                                 str(result.proof))
                self.assertEqual(result.written, 12)

    def test_upright_both_ways_at_run_and_tiled(self):
        """Up and down at distance 3 at ``run`` and at 8 at ``tiled``, one
        frame each: the top lever's port is left out of the walk and named
        in the result."""
        for heading in ("up", "down"):
            self.tile(heading, 8)
            for d, level in ((3, "run"), (8, "tiled")):
                made = FlyingMachine(d, heading=heading)
                frame = Frame(self.AT, "west", mirrored=True)
                with self.subTest(heading=heading, d=d):
                    site, b, placed, result = self.write(made, frame)
                    self.assertEqual(result.proof.level, level,
                                     str(result.proof))
                    self.assertEqual(result.written, 14)
                    top = placed.world_cell((0, d + 6, 0))
                    name = "recall" if heading == "up" else "launch"
                    self.assertIn(f"the walk to port {name!r} at {top}: its "
                                  f"rule gives it no stand", result.unjudged)

    def test_it_is_refused_without_allow_destruction_and_at_static(self):
        """Under a pass in every frame, without ``allow_destruction``;
        and with no verdict, at ``proof="static"``, since what its
        observers start is not judged by any static check."""
        made = FlyingMachine(3)
        frame = Frame(self.AT, "south")
        for given, kind, words in (
                ({"allow_destruction": False}, NBTError,
                 "so it is written only with allow_destruction=True"),
                ({"proof": "static"}, Refused,
                 "not judged, and the game has not run this layout")):
            with self.subTest(given=given):
                self.verdicts.clear()
                if "allow_destruction" in given:
                    self.table(made)
                directory, site, b = self.site()
                placed = made.turned(frame)
                site.save.save()
                before = regions(directory)
                drawn = b.rng.getstate()
                with self.assertRaises(kind) as caught:
                    b.machine(placed,
                              doorstep=placed.world_cell(made.doorstep),
                              **{"allow_destruction": True, **given})
                self.assertIn(words, str(caught.exception))
                self.assertNothingWritten(directory, site.save, b,
                                          before=before, drawn=drawn)


if __name__ == "__main__":
    unittest.main()
