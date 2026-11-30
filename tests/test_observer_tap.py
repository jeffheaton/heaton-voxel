"""Tests for craft.build.machines.sensors' ``ObserverTap``: a floor lever in
the cell an observer watches and a lamp behind it, laid watching north, up
and down -- and its twin, the observer turned round.

None of these reads a verdict: what the game answered for the tap is its
family's fixture's (``fixtures/machines/sensors.json``, written by ``python
tools/probe_machines.py --version 26.3 --family sensors``). What it lays
is written out here literally -- each layout cell for cell from the
design's table (core set, group 1, section 4.1), the layout rebuilt as the
design's private prototype built it, its port, stand and net, and its
scenario step for step -- never read
back from the code under test, so a change to any of them, which reruns
its family in the game, fails here by name.

* ``RuleTests`` hold each layout, its twin one cell off, its refusals, its
  value semantics and its placement.
* ``ScenarioTests`` hold ``pulse`` step for step and the cases' ids.
* ``FrameTests`` hold the eight frames: each lays the local cells through
  it, the schematic route agrees with the circuit's turn, and every case
  compiles through ``probe_machines.compile_circuit_cases``.
* ``StandingTests`` hold what the static model says: at rest with no
  fault, the rule's net unjudged (an observer's pulse is play) and the
  twin's unreached.
"""

from __future__ import annotations

import copy
import importlib
import os
import pickle
import sys
import unittest

from heaton_voxel.blocks import BlockState
from heaton_voxel.craft import redstone
from heaton_voxel.craft._plan import PlanView
from heaton_voxel.craft.build.machines import sensors
from heaton_voxel.craft.build.machines.circuit import HAND, Net, Port
from heaton_voxel.craft.build.machines.scenario import (
    FRAMES,
    Expect,
    Sample,
    Snapshot,
    Unchanged,
    Use,
    Wait,
    Wake,
    compile_cases,
    schematic_digest,
)
from heaton_voxel.craft.build.machines.sensors import ObserverTap
from heaton_voxel.craft.errors import IllegalBlock
from heaton_voxel.craft.geometry import Frame
from heaton_voxel.craft.style import FROM_PALETTE, Material, Mix
from heaton_voxel.nbt import NBTError
from heaton_voxel.schem import Schematic

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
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

DATA_VERSION = 5023
STONE = "minecraft:stone"
LAMP_OFF = "minecraft:redstone_lamp[lit=false]"
LEVER_OFF = "minecraft:lever[face=floor,facing=north,powered=false]"
ORIGIN = (-41, 70, 12)
SIDES = ("north", "up", "down")


def observer(facing: str) -> str:
    return f"minecraft:observer[facing={facing},powered=false]"


#: The design's table (section 4.1): ``{watching: (lever, observer, lamp,
#: casing cells)}``, local, designed facing south.
TABLE = {
    "north": ((0, 0, 0), (0, 0, 1), (0, 0, 2),
              ((0, -1, 0), (0, -1, 1), (0, -1, 2))),
    "up": ((0, 1, 0), (0, 0, 0), (0, -1, 0), ()),
    "down": ((0, 0, 0), (0, 1, 0), (0, 2, 0), ((0, -1, 0),)),
}

#: The observer's facing in the twin: turned round, watching its lamp.
TURNED = {"north": "south", "up": "down", "down": "up"}


def cells(watching: str, *, twin: bool = False) -> dict:
    """The local cells of the layout watching ``watching``, as state
    text, written out from the table."""
    lever, eye, lamp, casing = TABLE[watching]
    found = {cell: STONE for cell in casing}
    found.update({lever: LEVER_OFF, lamp: LAMP_OFF,
                  eye: observer(TURNED[watching] if twin else watching)})
    return found


def prototype(watching: str, *, twin: bool = False) -> Schematic:
    """The layout as the design's private prototype built it: a
    schematic of the cells, each state's
    defaults filled in, local ``(0, 0, 0)`` at its cell ``(0, 1, 0)``."""
    size = {"north": (1, 2, 3), "up": (1, 3, 1), "down": (1, 4, 1)}[watching]
    made = Schematic(*size, DATA_VERSION)
    for (x, y, z), text in cells(watching, twin=twin).items():
        made.set_block(x, y + 1, z, BlockState.parse(text).canonical())
    return made


def tap(watching: str = "north", casing=STONE) -> ObserverTap:
    return ObserverTap(watching, casing=casing)


def texts(found) -> list:
    return sorted((cell, str(state)) for cell, state in found.items())


def frames(origin=ORIGIN) -> list:
    return [Frame(origin, facing, mirrored=mirrored)
            for facing, mirrored in FRAMES]


def pulse(watching: str):
    """``pulse`` written out again by hand from the design (section 4.1)
    and its private prototype's scenario."""
    lever, eye, lamp, _ = TABLE[watching]
    dark, lit = {"lit": "false"}, {"lit": "true"}
    return (Snapshot("rest"), Wake(), Expect(lamp, dark), Use(lever),
            Sample([lamp, eye], every=1, ticks=12, name="on"),
            Wait(1), Expect(lamp, dark), Wait(1), Expect(lamp, lit),
            Wait(1), Expect(eye, {"powered": "true"}), Snapshot("fired"),
            Wait(4), Expect(lamp, lit), Wait(1), Expect(lamp, dark),
            Wait(4), Use(lever),
            Wait(1), Expect(lamp, dark), Wait(1), Expect(lamp, lit),
            Wait(5), Expect(lamp, lit), Wait(1), Expect(lamp, dark),
            Wait(4), Unchanged("rest"))


class RuleTests(unittest.TestCase):

    def test_each_layout_is_its_table_cell_for_cell(self):
        for watching in SIDES:
            rule = tap(watching)
            with self.subTest(watching=watching):
                expected = sorted(
                    (cell, str(BlockState.parse(text).canonical()))
                    for cell, text in cells(watching).items())
                self.assertEqual(texts(rule.circuit().blocks), expected)
                lever, eye, lamp, casing = TABLE[watching]
                self.assertEqual((rule.lever, rule.observer, rule.lamp,
                                  rule.casing_cells),
                                 (lever, eye, lamp, casing))
        self.assertEqual(len(tap("north").circuit().blocks), 6)
        self.assertEqual(len(tap("up").circuit().blocks), 3)
        self.assertEqual(len(tap("down").circuit().blocks), 4)

    def test_each_layout_is_the_prototypes_the_game_ran(self):
        for watching in SIDES:
            rule = tap(watching)
            with self.subTest(watching=watching):
                self.assertEqual(rule.circuit().layout_digest(),
                                 schematic_digest(prototype(watching)))
                self.assertEqual(
                    rule.twin().layout_digest(),
                    schematic_digest(prototype(watching, twin=True)))

    def test_its_port_stand_net_and_casing_marks(self):
        for watching in SIDES:
            circuit = tap(watching).circuit()
            lever, _, lamp, casing = TABLE[watching]
            with self.subTest(watching=watching):
                self.assertEqual(dict(circuit.ports), {
                    "switch": Port("switch", lever, "north", HAND,
                                   (0, -1, -1))})
                self.assertEqual(circuit.nets,
                                 (Net("switch", (lever,), (lamp,)),))
                self.assertEqual(dict(circuit.volume), {})
                self.assertEqual(circuit.needs, ())
                self.assertEqual(circuit.block_entities, {})
                self.assertEqual(sorted(circuit.casing), sorted(casing))
                self.assertEqual(circuit.roles,
                                 dict.fromkeys(sorted(casing), "line"))
        self.assertEqual(ObserverTap.STAND, (0, -1, -1))
        self.assertEqual(ObserverTap.WATCHING, SIDES)

    def test_the_twin_is_the_observer_turned_round(self):
        for watching in SIDES:
            rule = tap(watching)
            run, twin = rule.circuit().blocks, rule.twin().blocks
            eye = TABLE[watching][1]
            with self.subTest(watching=watching):
                self.assertEqual(sorted(run), sorted(twin))
                self.assertEqual([cell for cell in run
                                  if run[cell] != twin[cell]], [eye])
                self.assertEqual(twin[eye].properties["facing"],
                                 TURNED[watching])
                self.assertEqual(rule.circuit().name,
                                 f"observer tap, watching {watching}")
                self.assertEqual(rule.twin().name,
                                 f"observer tap, watching {watching}, "
                                 f"turned round")
                self.assertEqual(dict(rule.twin().ports),
                                 dict(rule.circuit().ports))

    def test_a_watching_it_is_not_laid_at_is_refused(self):
        for watching in ("south", "east", "west", "sideways", "North"):
            with self.subTest(watching=watching):
                with self.assertRaises(NBTError) as caught:
                    tap(watching)
                self.assertIn("is laid watching north, up, down",
                              str(caught.exception))
        for watching in (None, 0, ("north",)):
            with self.subTest(watching=watching):
                with self.assertRaises(TypeError) as caught:
                    tap(watching)
                self.assertIn("the side its observer watches",
                              str(caught.exception))
        with self.assertRaises(TypeError):
            ObserverTap(casing=STONE)
        with self.assertRaises(TypeError):
            ObserverTap("north")
        with self.assertRaises(TypeError):
            ObserverTap("north", STONE)

    def test_a_casing_that_carries_it_is_taken(self):
        for casing in (STONE, "minecraft:smooth_stone",
                       "minecraft:stone_bricks", "minecraft:glass",
                       BlockState(STONE), (STONE, {})):
            with self.subTest(casing=casing):
                taken = tap("down", casing)
                name = casing if isinstance(casing, str) else STONE
                self.assertEqual(taken.casing,
                                 BlockState(name).canonical())
                self.assertEqual(taken.circuit().blocks[(0, -1, 0)],
                                 BlockState(name).canonical())

    def test_a_casing_it_cannot_stand_on_is_refused_in_its_words(self):
        for casing, words in (("minecraft:sand", "it falls"),
                              ("minecraft:redstone_block", ""),
                              ("minecraft:oak_slab", "")):
            for watching in SIDES:
                with self.subTest(casing=casing, watching=watching):
                    with self.assertRaises(NBTError) as caught:
                        tap(watching, casing)
                    self.assertIn(f"ObserverTap refuses casing={casing}",
                                  str(caught.exception))
                    self.assertIn(words, str(caught.exception))

    def test_a_palette_none_a_mix_a_material_or_no_block_is_refused(self):
        for casing in (FROM_PALETTE, None,
                       Mix([(STONE, 1), ("minecraft:andesite", 1)]),
                       Material(STONE), 5, (STONE,)):
            with self.subTest(casing=casing):
                with self.assertRaises(TypeError):
                    tap("north", casing)
        with self.assertRaises(IllegalBlock):
            tap("north", "minecraft:no_such_block")
        with self.assertRaises(IllegalBlock):
            tap("north", "stone")
        with self.assertRaises(ValueError):
            tap("north", "minecraft:stone[")

    def test_equal_by_watching_and_casing_however_spelled(self):
        self.assertEqual(tap("up"), ObserverTap("up",
                                                casing=BlockState(STONE)))
        self.assertEqual(hash(tap("up")), hash(tap("up", (STONE, {}))))
        self.assertNotEqual(tap("up"), tap("down"))
        self.assertNotEqual(tap("up"), tap("up", "minecraft:smooth_stone"))
        self.assertEqual(repr(tap("down")),
                         "<ObserverTap watching=down casing=minecraft:stone>")

    def test_immutable_copied_as_itself_and_pickled_through_its_constructor(
            self):
        rule = tap("north")
        with self.assertRaises(AttributeError):
            rule.watching = "up"
        with self.assertRaises(AttributeError):
            del rule.casing
        self.assertIs(copy.copy(rule), rule)
        self.assertIs(copy.deepcopy(rule), rule)
        rule.circuit()
        back = pickle.loads(pickle.dumps(rule))
        self.assertEqual(back, rule)
        self.assertEqual(back.circuit().layout_digest(),
                         rule.circuit().layout_digest())
        self.assertIs(rule.circuit(), rule.circuit())
        self.assertIs(rule.twin(), rule.twin())

    def test_a_placement_is_the_circuits(self):
        rule = tap("up")
        self.assertEqual(rule.at(5, 64, -7).world_cells(),
                         rule.circuit().at(5, 64, -7).world_cells())
        frame = Frame((5, 64, -7), facing="west", mirrored=True)
        self.assertEqual(rule.turned(frame).world_cells(),
                         rule.circuit().turned(frame).world_cells())
        self.assertEqual(rule.at(0, 0, 0).world_cell(rule.lever), (0, 2, 0))

    def test_the_docstring_cites_the_game_and_says_its_origin(self):
        doc = " ".join(ObserverTap.__doc__.split())
        module = " ".join(sensors.__doc__.split())
        for words in ("``updateShape``", "(``startSignal``)", "``tick``",
                      "javap 26.3", "``RedstoneLampBlock.neighborChanged``",
                      "``fixtures/machines/sensors.json``",
                      "--family sensors``", "10 of 10 copies",
                      "the rule's net is unjudged"):
            with self.subTest(words=words):
                self.assertIn(words, doc)
        for words in ("Where the design came from", "``ObserverBlock``",
                      "``LeverBlock``", "Ours: the three layouts"):
            with self.subTest(words=words):
                self.assertIn(words, module)


class ScenarioTests(unittest.TestCase):

    def test_pulse_step_for_step(self):
        for watching in SIDES:
            found = tap(watching).scenarios()
            with self.subTest(watching=watching):
                self.assertEqual(len(found), 1)
                self.assertEqual(found[0].name, "pulse")
                self.assertEqual(found[0].steps, pulse(watching))

    def test_its_lamp_is_read_at_the_observers_ticks(self):
        """Ticks from each throw: dark at 1, lit at 2, the observer powered
        at 3, lit at 7, dark at 8 -- a pulse of 2 the lamp holds for 4
        more -- and the lever thrown back 12 after the first."""
        steps = tap("north").scenarios()[0].steps
        lamp = TABLE["north"][2]
        now, reads, throws = 0, [], []
        for step in steps:
            if isinstance(step, Wait):
                now += step.ticks
            elif isinstance(step, Use):
                throws.append(now)
                now = 0
            elif isinstance(step, Expect) and step.at == lamp \
                    and throws:
                reads.append((len(throws), now,
                              dict(step.props)["lit"] == "true"))
        self.assertEqual(throws, [0, 12])
        for throw in (1, 2):
            self.assertEqual([(t, lit) for n, t, lit in reads if n == throw],
                             [(1, False), (2, True), (7, True), (8, False)])

    def test_its_cases_have_the_ids_of_section_four(self):
        ids = []
        for watching in SIDES:
            rule = tap(watching)
            found = rule.cases()
            with self.subTest(watching=watching):
                self.assertEqual([(case, expect) for case, _, _, expect
                                  in found],
                                 [(f"observer_tap_{watching}", "pass"),
                                  (f"observer_tap_{watching}_twin", "fail")])
                self.assertIs(found[0][1], rule.circuit())
                self.assertIs(found[1][1], rule.twin())
                self.assertEqual(found[0][2], rule.scenarios())
                self.assertEqual(found[1][2], rule.scenarios())
            ids += [case for case, _, _, _ in found]
        self.assertEqual(len(ids), len(set(ids)))

    def test_its_scenario_is_built_once_a_side(self):
        self.assertIs(tap("up").scenarios()[0],
                      tap("up", "minecraft:smooth_stone").scenarios()[0])


class FrameTests(unittest.TestCase):

    @staticmethod
    def laid(frame: Frame, cell) -> tuple:
        x, y, z = frame.cell(*cell)
        return (x, y + 1, z)

    def test_every_frame_lays_the_local_cells_through_it(self):
        for watching in SIDES:
            rule = tap(watching)
            for twin, made in ((False, rule.circuit()), (True, rule.twin())):
                for frame in frames():
                    with self.subTest(watching=watching, twin=twin,
                                      frame=frame):
                        placed = made.turned(frame)
                        expected = sorted(
                            (self.laid(frame, cell),
                             str(frame.state(BlockState.parse(text))
                                 .canonical()))
                            for cell, text in cells(watching,
                                                    twin=twin).items())
                        self.assertEqual(texts(placed.world_cells()),
                                         expected)
                        lever = TABLE[watching][0]
                        self.assertEqual(placed.world_ports(), {
                            "switch": Port(
                                "switch", self.laid(frame, lever),
                                frame.heading("north"), "hand",
                                self.laid(frame, (0, -1, -1)))})

    def test_the_schematic_route_lays_what_the_circuits_turn_places(self):
        """``scenario.compile_cases`` over the unturned schematic, local
        ``(0, 0, 0)`` at its cell less the box's low corner: one case a
        frame, pinned to the layout digest, its placed layout the
        circuit's own turn; no dust, so no case is positional."""
        for watching in SIDES:
            for case_id, made, scenarios, expect in tap(watching).cases():
                low = made.bounds(volume=False)[0]
                compiled = compile_cases(
                    case_id, "sensors", made.to_schematic(DATA_VERSION),
                    scenarios, origin=tuple(-c for c in low), expect=expect)
                self.assertEqual(len(compiled), 8)
                for case, (facing, mirrored) in zip(compiled, FRAMES):
                    with self.subTest(case=case_id, facing=facing,
                                      mirrored=mirrored):
                        self.assertEqual(case.pin, made.layout_digest())
                        self.assertEqual(case.placed, made.turned(
                            Frame((0, 0, 0), facing, mirrored=mirrored))
                            .placed_digest())
                        self.assertFalse(case.positional)
                        self.assertEqual(case.expect, expect)

    def test_its_cases_compile_through_the_probe(self):
        ids = set()
        for watching in SIDES:
            for case_id, made, scenarios, expect in tap(watching).cases():
                compiled = pm.compile_circuit_cases(
                    case_id, "sensors", made, scenarios, expect=expect,
                    data_version=DATA_VERSION)
                with self.subTest(case=case_id):
                    self.assertEqual(len(compiled), 8)
                    self.assertEqual({case.rule for case in compiled},
                                     {case_id})
                    self.assertEqual({case.pin for case in compiled},
                                     {made.layout_digest()})
                    self.assertFalse(any(case.positional
                                         for case in compiled))
                ids.add(case_id)
        self.assertEqual(len(ids), 6)


class StandingTests(unittest.TestCase):

    @staticmethod
    def findings(circuit) -> tuple:
        placed = circuit.at(0, 63, 0)
        view = PlanView.of(placed.world_cells())
        nets = [(net.name, net.sources, net.sinks)
                for net in placed.world_nets()]
        rest = redstone.rest_state(view)
        found = redstone.unreached(view, nets,
                                   cells=list(placed.world_cells()))
        return placed, rest, found

    def test_it_and_its_twin_stand_at_rest(self):
        for watching in SIDES:
            rule = tap(watching)
            for circuit in (rule.circuit(), rule.twin()):
                _, rest, _ = self.findings(circuit)
                with self.subTest(watching=watching, name=circuit.name):
                    self.assertEqual(rest.faults, ())
                    self.assertEqual(rest.jammed, ())
                    self.assertEqual(rest.unjudged, ())

    def test_the_rules_net_is_unjudged_and_the_twins_unreached(self):
        for watching in SIDES:
            rule = tap(watching)
            lamp = TABLE[watching][2]
            with self.subTest(watching=watching):
                placed, _, found = self.findings(rule.circuit())
                self.assertEqual([(f.kind, f.net, f.cell) for f in found],
                                 [("unjudged", "switch",
                                   placed.world_cell(lamp))])
                placed, _, found = self.findings(rule.twin())
                self.assertEqual([(f.kind, f.net, f.cell) for f in found],
                                 [("unreached", "switch",
                                   placed.world_cell(lamp))])


if __name__ == "__main__":
    unittest.main()
