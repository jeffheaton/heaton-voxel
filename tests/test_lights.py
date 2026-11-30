"""Tests for craft.build.machines.amenities' two lights: ``NightLights``,
lamps an inverted daylight detector lights whenever the sky is darker than
full day, and ``SwitchedLights``, ceiling lamps a lever on a wall lights
through two torches -- each with its twin.

None of these reads a verdict: what the game answered for them is their
family's fixture's (``fixtures/machines/lights.json``, written by ``python
tools/probe_machines.py --version 26.3 --family lights``). What each lays
is written out here literally -- cell for cell from the design's tables
(core set, group 1, sections 4.2 and 4.3), the layouts rebuilt as the
design's private prototypes built them, their ports, stands, nets and
needs, and their scenarios step for step -- never read back from the code under test,
so a change to any of them, which reruns the family in the game, fails
here by name.

* ``NightLightsTests`` and ``SwitchedLightsTests`` hold each rule: its
  cells, its prototype's layout digest, its twin, its refusals, its value
  semantics and its placement.
* ``ScenarioTests`` hold each scenario step for step and the cases' ids,
  no two samples sharing one.
* ``FrameTests`` hold the eight frames against the schematic route, and
  every case compiling through ``probe_machines.compile_circuit_cases``.
* ``StandingTests`` hold what the static signal model says, and
  ``StaticWriteTests`` what the writer's static checks do on a scene:
  the switched lights' net judged reached and written at
  ``proof="static"``, their twin refused as unreached.
"""

from __future__ import annotations

import copy
import importlib
import os
import pickle
import sys
import unittest
from unittest import mock

from heaton_voxel.blocks import BlockState
from heaton_voxel.craft import redstone
from heaton_voxel.craft._plan import PlanView
from heaton_voxel.craft.build import Builder
from heaton_voxel.craft.build.machines import amenities, proven
from heaton_voxel.craft.build.machines.amenities import (
    NightLights,
    SwitchedLights,
)
from heaton_voxel.craft.build.machines.circuit import (
    Circuit,
    HAND,
    Net,
    Port,
)
from heaton_voxel.craft.build.machines.parts import Part
from heaton_voxel.craft.build.machines.scenario import (
    FRAMES,
    Expect,
    SetTime,
    Snapshot,
    Unchanged,
    Use,
    Wait,
    Wake,
    compile_cases,
    schematic_digest,
)
from heaton_voxel.craft.build.machines.sensors import ObserverTap
from heaton_voxel.craft.contents import Contents
from heaton_voxel.craft.errors import IllegalBlock, Refused
from heaton_voxel.craft.geometry import Frame
from heaton_voxel.craft.style import FROM_PALETTE, Material, Mix
from heaton_voxel.nbt import NBTError
from heaton_voxel.schem import Schematic
from tests.machine_scene import MachineSceneCase, regions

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
GLASS = "minecraft:glass"
DETECTOR = "minecraft:daylight_detector"
ORIGIN = (-41, 70, 12)

# -- NightLights' table (section 4.2) ---------------------------------------

#: The lamp, the detector over it, and the four lamps round the detector.
LAMP, EYE = (0, 0, 0), (0, 1, 0)
BESIDE = ((1, 1, 0), (-1, 1, 0), (0, 1, 1), (0, 1, -1))


def night_cells(n: int, *, twin: bool = False) -> dict:
    """NightLights' local cells as state text: inverted at power 0 with
    every lamp dark, or, for the twin, not inverted at 15 and lit."""
    lit = "true" if twin else "false"
    lamps = (LAMP,) + (BESIDE if n == 5 else ())
    found = {cell: f"minecraft:redstone_lamp[lit={lit}]" for cell in lamps}
    found[EYE] = (f"{DETECTOR}[inverted=false,power=15]" if twin
                  else f"{DETECTOR}[inverted=true,power=0]")
    return found


def night_prototype(n: int, *, twin: bool = False) -> Schematic:
    """The layout as the design's private prototype built it: a
    schematic of the cells, local ``(0, 0, 0)`` at its cell ``(1, 0, 1)``
    for five lamps, ``(0, 0, 0)`` for one, the detector given the game's
    empty block entity at the schematic's DataVersion."""
    size, origin = ((3, 2, 3), (1, 0, 1)) if n == 5 else ((1, 2, 1),
                                                          (0, 0, 0))
    made = Schematic(*size, DATA_VERSION)
    for (x, y, z), text in night_cells(n, twin=twin).items():
        cell = (x + origin[0], y + origin[1], z + origin[2])
        state = BlockState.parse(text).canonical()
        made.set_block(*cell, state)
        if state.name == DETECTOR:
            made.set_block_entity(*cell, Contents.empty(DETECTOR)
                                  .nbt(DATA_VERSION))
    return made


# -- SwitchedLights' table (section 4.3) ------------------------------------

LEVER = (0, 1, 1)
LEVER_BLOCK = (0, 1, 0)
WALL = ((0, 0, 0), (0, 1, 0), (0, 2, 0), (0, 3, 0))
WALL_TORCH, TORCH_BLOCK, TORCH, TOP = ((0, 1, -1), (0, 2, -1), (0, 3, -1),
                                       (0, 4, -1))
STAND = (0, -1, 2)
WIRE = ("minecraft:redstone_wire[east=none,north=side,power=0,south=side,"
        "west=none]")


def switched_cells(n: int, *, wall: str = STONE) -> dict:
    """SwitchedLights' local cells as state text, the lever on ``wall``."""
    found = {cell: STONE for cell in WALL}
    found[LEVER_BLOCK] = wall
    found.update({
        LEVER: "minecraft:lever[face=wall,facing=south,powered=false]",
        WALL_TORCH: "minecraft:redstone_wall_torch[facing=north,lit=true]",
        TORCH_BLOCK: STONE,
        TORCH: "minecraft:redstone_torch[lit=false]",
        TOP: STONE,
    })
    found.update({(0, 4, k): WIRE for k in range(n + 1)})
    found.update({(0, 3, k): "minecraft:redstone_lamp[lit=false]"
                  for k in range(1, n + 1)})
    return found


def switched_prototype(n: int, wall: str = STONE) -> Circuit:
    """The layout as the design's private prototype built it, part for
    part."""
    parts = [Part.block((0, up, 0), STONE if up != 1 else wall)
             for up in range(0, 4)]
    parts.append(Part.lever((0, 1, 1), on="north"))
    parts.append(Part.torch((0, 1, -1), on="south", lit=True))
    parts.append(Part.block((0, 2, -1), STONE))
    parts.append(Part.torch((0, 3, -1), on="down", lit=False))
    parts.append(Part.block((0, 4, -1), STONE))
    parts += [Part.dust((0, 4, k)) for k in range(0, n + 1)]
    parts += [Part.lamp((0, 3, k)) for k in range(1, n + 1)]
    lamps = tuple((0, 3, k) for k in range(1, n + 1))
    return Circuit(parts, name="switched lights",
                   ports=[Port("switch", (0, 1, 1), "south", HAND,
                               stand=(0, -1, 2))],
                   nets=[Net("lights", ((0, 1, 1),), lamps)])


def lights(n: int = 4, casing=STONE) -> SwitchedLights:
    return SwitchedLights(n, casing=casing)


def texts(found) -> list:
    return sorted((cell, str(state)) for cell, state in found.items())


def canonical(found: dict) -> list:
    return sorted((cell, str(BlockState.parse(text).canonical()))
                  for cell, text in found.items())


def frames(origin=ORIGIN) -> list:
    return [Frame(origin, facing, mirrored=mirrored)
            for facing, mirrored in FRAMES]


def samples() -> tuple:
    """The rules of section 4.1 to 4.3 at the design's samples."""
    return (tuple(ObserverTap(side, casing=STONE)
                  for side in ObserverTap.WATCHING)
            + (NightLights(1), NightLights(5), lights(4)))


class NightLightsTests(unittest.TestCase):

    def test_it_lays_the_cells_of_its_table(self):
        for n in (1, 5):
            rule = NightLights(n)
            with self.subTest(n=n):
                self.assertEqual(texts(rule.circuit().blocks),
                                 canonical(night_cells(n)))
                self.assertEqual(texts(rule.twin().blocks),
                                 canonical(night_cells(n, twin=True)))
                self.assertEqual(rule.lamp_cells,
                                 (LAMP,) + (BESIDE if n == 5 else ()))
        self.assertEqual((NightLights.LAMP, NightLights.DETECTOR,
                          NightLights.BESIDE, NightLights.SIZES),
                         (LAMP, EYE, BESIDE, (1, 5)))

    def test_its_layout_is_the_prototypes_the_game_ran(self):
        for n in (1, 5):
            rule = NightLights(n)
            with self.subTest(n=n):
                self.assertEqual(rule.circuit().layout_digest(),
                                 schematic_digest(night_prototype(n)))
                self.assertEqual(
                    rule.twin().layout_digest(),
                    schematic_digest(night_prototype(n, twin=True)))

    def test_it_needs_the_sky_and_has_no_casing_port_or_lever(self):
        for n in (1, 5):
            rule = NightLights(n)
            for circuit in (rule.circuit(), rule.twin()):
                with self.subTest(n=n, name=circuit.name):
                    self.assertEqual(circuit.needs, (("sky", EYE),))
                    self.assertEqual(dict(circuit.ports), {})
                    self.assertEqual(circuit.nets, (Net(
                        "night", (EYE,), tuple(sorted(rule.lamp_cells))),))
                    self.assertEqual(dict(circuit.volume), {})
                    self.assertEqual(circuit.casing, frozenset())
                    self.assertEqual(circuit.block_entities,
                                     {EYE: Contents.empty(DETECTOR)})
            self.assertIsNone(rule.casing)
        placed = NightLights(5).at(3, 63, -2)
        self.assertEqual(placed.world_needs(), (("sky", (3, 65, -2)),))

    def test_the_twin_is_its_detector_not_inverted_at_its_noon_rest(self):
        for n in (1, 5):
            rule = NightLights(n)
            run, twin = rule.circuit().blocks, rule.twin().blocks
            with self.subTest(n=n):
                self.assertEqual(sorted(run), sorted(twin))
                self.assertEqual(twin[EYE], BlockState(DETECTOR, {
                    "inverted": "false", "power": "15"}))
                self.assertEqual(run[EYE], BlockState(DETECTOR, {
                    "inverted": "true", "power": "0"}))
                for cell in rule.lamp_cells:
                    self.assertEqual(twin[cell].properties["lit"], "true")
                    self.assertEqual(run[cell].properties["lit"], "false")
                self.assertEqual(rule.circuit().name, "night lights")
                self.assertEqual(rule.twin().name,
                                 "night lights, detector not inverted")

    def test_a_size_it_is_not_built_at_is_refused(self):
        for lamps in (0, 2, 3, 4, 6, -1):
            with self.subTest(lamps=lamps):
                with self.assertRaises(NBTError) as caught:
                    NightLights(lamps)
                self.assertIn("NightLights is built with 1 lamp",
                              str(caught.exception))
        for lamps in (True, 5.0, "5", None):
            with self.subTest(lamps=lamps):
                with self.assertRaises(TypeError) as caught:
                    NightLights(lamps)
                self.assertIn("a whole number of lamps",
                              str(caught.exception))
        with self.assertRaises(TypeError):
            NightLights(5, casing=STONE)
        with self.assertRaises(TypeError):
            NightLights()

    def test_value_semantics(self):
        rule = NightLights(5)
        self.assertEqual(rule, NightLights(lamps=5))
        self.assertEqual(hash(rule), hash(NightLights(5)))
        self.assertNotEqual(rule, NightLights(1))
        self.assertNotEqual(rule, lights(4))
        self.assertEqual(repr(rule), "<NightLights lamps=5>")
        with self.assertRaises(AttributeError):
            rule.lamps = 1
        self.assertIs(copy.copy(rule), rule)
        self.assertIs(copy.deepcopy(rule), rule)
        rule.circuit()
        self.assertEqual(pickle.loads(pickle.dumps(rule)), rule)
        self.assertIs(rule.circuit(), rule.circuit())
        self.assertIs(rule.twin(), rule.twin())

    def test_a_placement_is_the_circuits(self):
        rule = NightLights(5)
        frame = Frame((5, 64, -7), facing="east", mirrored=True)
        self.assertEqual(rule.turned(frame).world_cells(),
                         rule.circuit().turned(frame).world_cells())
        self.assertEqual(rule.at(5, 64, -7).world_cells(),
                         rule.circuit().at(5, 64, -7).world_cells())
        self.assertEqual(rule.at(0, 0, 0).world_cell(LAMP), (0, 1, 0))

    def test_the_docstring_cites_the_game_and_says_what_it_is_honest_about(
            self):
        doc = " ".join(NightLights.__doc__.split())
        for words in ("``DaylightDetectorBlock.ownSignal``", "``tickEntity``",
                      "``getTicker``", "``updateSignalStrength``",
                      "``Level.updateSkyBrightness``",
                      "``data/minecraft/timeline/day.json``",
                      "``WeatherAttributes``", "javap 26.3",
                      "``fixtures/machines/lights.json``",
                      "--family lights``", "10 of 10 copies",
                      "the lamps light in a storm",
                      "at ``run``"):
            with self.subTest(words=words):
                self.assertIn(words, doc)
        module = " ".join(amenities.__doc__.split())
        self.assertIn("The lamp under an inverted sensor is the commonest "
                      "night light there is", module)


class SwitchedLightsTests(unittest.TestCase):

    def test_it_lays_the_cells_of_its_table(self):
        for n in (1, 4, 14):
            rule = lights(n)
            with self.subTest(n=n):
                self.assertEqual(texts(rule.circuit().blocks),
                                 canonical(switched_cells(n)))
                self.assertEqual(texts(rule.twin().blocks),
                                 canonical(switched_cells(n, wall=GLASS)))
                self.assertEqual(len(rule.circuit().blocks), 10 + 2 * n)
                self.assertEqual(rule.lamp_cells,
                                 tuple((0, 3, k) for k in range(1, n + 1)))
        self.assertEqual(
            (SwitchedLights.WALL, SwitchedLights.LEVER_BLOCK,
             SwitchedLights.LEVER, SwitchedLights.WALL_TORCH,
             SwitchedLights.TORCH_BLOCK, SwitchedLights.TORCH,
             SwitchedLights.TOP, SwitchedLights.STAND, SwitchedLights.MOST),
            (WALL, LEVER_BLOCK, LEVER, WALL_TORCH, TORCH_BLOCK, TORCH, TOP,
             STAND, 14))

    def test_its_layout_is_the_prototypes_the_game_ran(self):
        for n in (1, 4, 14):
            rule = lights(n)
            with self.subTest(n=n):
                self.assertEqual(rule.circuit().layout_digest(),
                                 switched_prototype(n).layout_digest())
                self.assertEqual(
                    rule.twin().layout_digest(),
                    switched_prototype(n, GLASS).layout_digest())

    def test_its_port_stand_net_and_casing_marks(self):
        circuit = lights(4).circuit()
        lamps = tuple((0, 3, k) for k in range(1, 5))
        self.assertEqual(dict(circuit.ports), {
            "switch": Port("switch", LEVER, "south", HAND, STAND)})
        self.assertEqual(circuit.nets, (Net("lights", (LEVER,), lamps),))
        self.assertEqual(dict(circuit.volume), {})
        self.assertEqual(circuit.needs, ())
        self.assertEqual(circuit.block_entities, {})
        self.assertEqual(circuit.casing,
                         frozenset(WALL + (TORCH_BLOCK, TOP)))
        self.assertEqual(circuit.roles, dict.fromkeys(WALL, "line"))
        self.assertEqual(lights(4).twin().casing, circuit.casing)

    def test_the_twin_is_one_cell_off_its_lever_on_glass(self):
        for n in (1, 4):
            rule = lights(n)
            run, twin = rule.circuit().blocks, rule.twin().blocks
            with self.subTest(n=n):
                self.assertEqual(sorted(run), sorted(twin))
                self.assertEqual([cell for cell in run
                                  if run[cell] != twin[cell]], [LEVER_BLOCK])
                self.assertEqual(twin[LEVER_BLOCK], BlockState(GLASS))
                self.assertEqual(rule.circuit().name, "switched lights")
                self.assertEqual(rule.twin().name,
                                 "switched lights, lever on glass")
                self.assertEqual(dict(rule.twin().ports),
                                 dict(rule.circuit().ports))

    def test_a_count_out_of_range_is_refused(self):
        for lamps in (0, -1, 15, 100):
            with self.subTest(lamps=lamps):
                with self.assertRaises(NBTError) as caught:
                    lights(lamps)
                self.assertIn("SwitchedLights lights 1 to 14 lamps",
                              str(caught.exception))
        for lamps in (True, 4.0, "4", None):
            with self.subTest(lamps=lamps):
                with self.assertRaises(TypeError):
                    lights(lamps)
        self.assertEqual(lights(1).lamps, 1)
        self.assertEqual(lights(14).lamps, 14)
        with self.assertRaises(TypeError):
            SwitchedLights(4)
        with self.assertRaises(TypeError):
            SwitchedLights(4, STONE)

    def test_a_casing_that_carries_it_is_taken(self):
        for casing in (STONE, "minecraft:smooth_stone",
                       "minecraft:stone_bricks", "minecraft:oak_planks",
                       BlockState(STONE), (STONE, {})):
            with self.subTest(casing=casing):
                name = casing if isinstance(casing, str) else STONE
                taken = lights(4, casing)
                self.assertEqual(taken.casing, BlockState(name).canonical())
                for cell in WALL + (TORCH_BLOCK, TOP):
                    self.assertEqual(taken.circuit().blocks[cell].name, name)
                self.assertEqual(taken.twin().blocks[LEVER_BLOCK].name, GLASS)

    def test_a_casing_that_carries_no_signal_or_cannot_stand_is_refused(self):
        for casing, words in (
                (GLASS, "it carries no signal, and the lever's block is the "
                        "casing"),
                ("minecraft:tinted_glass", "it carries no signal"),
                ("minecraft:sand", "it falls"),
                ("minecraft:redstone_block", ""),
                ("minecraft:oak_slab", "")):
            with self.subTest(casing=casing):
                with self.assertRaises(NBTError) as caught:
                    lights(4, casing)
                self.assertIn(f"SwitchedLights refuses casing={casing}",
                              str(caught.exception))
                self.assertIn(words, str(caught.exception))

    def test_a_palette_none_a_mix_a_material_or_no_block_is_refused(self):
        for casing in (FROM_PALETTE, None,
                       Mix([(STONE, 1), ("minecraft:andesite", 1)]),
                       Material(STONE), 5, (STONE,)):
            with self.subTest(casing=casing):
                with self.assertRaises(TypeError):
                    lights(4, casing)
        # The rule's own refusal, made before the role is asked: no block
        # is offered a Mix or a Material, which the lights take neither of,
        # and a Mix is refused as one even where an entry is no casing.
        for casing in (5, (STONE,)):
            with self.subTest(casing=casing):
                with self.assertRaises(TypeError) as raised:
                    lights(4, casing)
                self.assertEqual(str(raised.exception),
                                 f"SwitchedLights's casing is a block -- an "
                                 f"id, a BlockState or (name, properties) -- "
                                 f"not {casing!r}")
        with self.assertRaises(TypeError) as raised:
            lights(4, Mix([(STONE, 1), ("minecraft:oak_leaves", 1)]))
        self.assertIn("is a Mix", str(raised.exception))
        with self.assertRaises(IllegalBlock):
            lights(4, "minecraft:no_such_block")
        with self.assertRaises(ValueError):
            lights(4, "minecraft:stone[")

    def test_value_semantics(self):
        rule = lights(4)
        self.assertEqual(rule, SwitchedLights(lamps=4,
                                              casing=BlockState(STONE)))
        self.assertEqual(hash(rule), hash(lights(4, (STONE, {}))))
        self.assertNotEqual(rule, lights(5))
        self.assertNotEqual(rule, lights(4, "minecraft:smooth_stone"))
        self.assertEqual(repr(rule),
                         "<SwitchedLights lamps=4 casing=minecraft:stone>")
        with self.assertRaises(AttributeError):
            rule.lamps = 5
        with self.assertRaises(AttributeError):
            del rule.casing
        self.assertIs(copy.copy(rule), rule)
        self.assertIs(copy.deepcopy(rule), rule)
        rule.circuit()
        self.assertEqual(pickle.loads(pickle.dumps(rule)), rule)
        self.assertIs(rule.circuit(), rule.circuit())
        self.assertIs(rule.twin(), rule.twin())

    def test_a_placement_is_the_circuits(self):
        rule = lights(4)
        frame = Frame((5, 64, -7), facing="north", mirrored=True)
        self.assertEqual(rule.turned(frame).world_cells(),
                         rule.circuit().turned(frame).world_cells())
        self.assertEqual(rule.at(5, 64, -7).world_cells(),
                         rule.circuit().at(5, 64, -7).world_cells())
        self.assertEqual(rule.at(0, 0, 0).world_cell(LEVER), (0, 2, 1))

    def test_the_docstring_cites_the_game_and_says_why_no_observer(self):
        doc = " ".join(SwitchedLights.__doc__.split())
        for words in ("``LeverBlock.getDirectSignal``",
                      "``RedstoneWallTorchBlock.getSignal``",
                      "``RedstoneTorchBlock.getDirectSignal``",
                      "**Why no observer**", "``ObserverBlock.tick``",
                      "never a level", "javap 26.3",
                      "``fixtures/machines/lights.json``",
                      "2,720 of 2,720 copies", "Ceiling only"):
            with self.subTest(words=words):
                self.assertIn(words, doc)
        module = " ".join(amenities.__doc__.split())
        self.assertIn("A two-torch tower is the standard way up a wall",
                      module)


class ScenarioTests(unittest.TestCase):

    @staticmethod
    def every(cells, lit: bool) -> list:
        return [Expect(cell, {"lit": "true" if lit else "false"})
                for cell in cells]

    def test_night_lights_scenarios_step_for_step(self):
        for n in (1, 5):
            cells = (LAMP,) + (BESIDE if n == 5 else ())
            noon = ([Snapshot("rest"), Wake(), Wait(22)]
                    + self.every(cells, False) + [Unchanged("rest")])

            def after(time, power):
                return ([SetTime(time), Wait(21)] + self.every(cells, True)
                        + [Expect(EYE, {"power": str(power)}),
                           Snapshot("night"), Wake(), Wait(22),
                           Unchanged("night")])

            found = NightLights(n).scenarios()
            with self.subTest(n=n):
                self.assertEqual([s.name for s in found],
                                 ["noon", "midnight", "night"])
                self.assertEqual(found[0].steps, tuple(noon))
                self.assertEqual(found[1].steps, tuple(after(18000, 11)))
                self.assertEqual(found[2].steps, tuple(after(13000, 6)))
                self.assertEqual(NightLights(n).twin_scenarios(), found[:2])
        self.assertEqual((NightLights.MIDNIGHT, NightLights.NIGHT),
                         ((18000, 11), (13000, 6)))

    def test_night_lights_set_the_clock_once_and_first(self):
        for scenario in NightLights(5).scenarios():
            times = [i for i, step in enumerate(scenario.steps)
                     if isinstance(step, SetTime)]
            with self.subTest(scenario=scenario.name):
                self.assertIn(times, ([], [0]))

    def test_switched_lights_on_off_step_for_step(self):
        cells = tuple((0, 3, k) for k in range(1, 5))
        steps = ([Snapshot("rest"), Wake()] + self.every(cells, False)
                 + [Use(LEVER), Wait(3)] + self.every(cells, False)
                 + [Wait(1)] + self.every(cells, True)
                 + [Wait(20), Snapshot("on"), Use(LEVER), Wait(7)]
                 + self.every(cells, True) + [Wait(1)]
                 + self.every(cells, False) + [Wait(4), Unchanged("rest")])
        found = lights(4).scenarios()
        self.assertEqual([s.name for s in found], ["on_off"])
        self.assertEqual(found[0].steps, tuple(steps))

    def test_switched_lights_are_read_at_the_two_torches_ticks(self):
        """Two torches of 2 ticks each: dark at 3 and lit at 4 from the
        pull; the lamps' 4 more: lit at 7 and dark at 8 from the push."""
        now, reads = 0, []
        for step in lights(4).scenarios()[0].steps:
            if isinstance(step, Wait):
                now += step.ticks
            elif isinstance(step, Use):
                now = 0
                reads.append([])
            elif isinstance(step, Expect) and reads \
                    and step.at == (0, 3, 1):
                reads[-1].append((now, dict(step.props)["lit"] == "true"))
        self.assertEqual(reads, [[(3, False), (4, True)],
                                 [(7, True), (8, False)]])

    def test_the_cases_have_the_ids_of_section_four(self):
        expected = {
            NightLights(1): [("night_lights_1", "pass"),
                             ("night_lights_1_twin", "fail")],
            NightLights(5): [("night_lights_5", "pass"),
                             ("night_lights_5_twin", "fail")],
            lights(4): [("switched_lights_4", "pass"),
                        ("switched_lights_4_twin", "fail")],
        }
        for rule, ids in expected.items():
            found = rule.cases()
            with self.subTest(rule=rule):
                self.assertEqual([(case, expect)
                                  for case, _, _, expect in found], ids)
                self.assertIs(found[0][1], rule.circuit())
                self.assertIs(found[1][1], rule.twin())
                self.assertEqual(found[0][2], rule.scenarios())
        self.assertEqual(NightLights(5).cases()[1][2],
                         NightLights(5).twin_scenarios())
        self.assertEqual(lights(4).cases()[1][2], lights(4).scenarios())

    def test_no_two_samples_share_an_id(self):
        ids = [case for rule in samples() for case, _, _, _ in rule.cases()]
        self.assertEqual(len(ids), 12)
        self.assertEqual(len(ids), len(set(ids)))


class FrameTests(unittest.TestCase):

    @staticmethod
    def laid(frame: Frame, cell) -> tuple:
        x, y, z = frame.cell(*cell)
        return (x, y + 1, z)

    def test_every_frame_lays_the_local_cells_through_it(self):
        made = ((NightLights(5).circuit(), night_cells(5)),
                (NightLights(5).twin(), night_cells(5, twin=True)),
                (lights(4).circuit(), switched_cells(4)),
                (lights(4).twin(), switched_cells(4, wall=GLASS)))
        for circuit, cells in made:
            for frame in frames():
                with self.subTest(name=circuit.name, frame=frame):
                    placed = circuit.turned(frame)
                    expected = sorted(
                        (self.laid(frame, cell),
                         str(frame.state(BlockState.parse(text))
                             .canonical()))
                        for cell, text in cells.items())
                    self.assertEqual(texts(placed.world_cells()), expected)
        for frame in frames():
            with self.subTest(frame=frame):
                self.assertEqual(lights(4).turned(frame).world_ports(), {
                    "switch": Port("switch", self.laid(frame, LEVER),
                                   frame.heading("south"), "hand",
                                   self.laid(frame, STAND))})
                self.assertEqual(NightLights(5).turned(frame).world_needs(),
                                 (("sky", self.laid(frame, EYE)),))

    def test_the_schematic_route_lays_what_the_circuits_turn_places(self):
        """``scenario.compile_cases`` over each unturned schematic, local
        ``(0, 0, 0)`` at its cell less the box's low corner: one case a
        frame and scenario, pinned to the layout digest, its placed layout
        the circuit's own turn; the switched lights' dust makes theirs
        positional, and the night lights' none."""
        for rule in (NightLights(1), NightLights(5), lights(4)):
            for case_id, made, scenarios, expect in rule.cases():
                low = made.bounds(volume=False)[0]
                compiled = compile_cases(
                    case_id, "lights", made.to_schematic(DATA_VERSION),
                    scenarios, origin=tuple(-c for c in low), expect=expect)
                self.assertEqual(len(compiled), 8 * len(scenarios))
                turns = [frame for frame in FRAMES for _ in scenarios]
                for case, (facing, mirrored) in zip(compiled, turns):
                    with self.subTest(case=case_id, facing=facing,
                                      mirrored=mirrored,
                                      scenario=case.scenario.name):
                        self.assertEqual((case.facing, case.mirrored),
                                         (facing, mirrored))
                        self.assertEqual(case.pin, made.layout_digest())
                        self.assertEqual(case.placed, made.turned(
                            Frame((0, 0, 0), facing, mirrored=mirrored))
                            .placed_digest())
                        self.assertEqual(case.positional,
                                         isinstance(rule, SwitchedLights))
                        self.assertEqual(case.expect, expect)

    def test_its_cases_compile_through_the_probe(self):
        counts = {}
        for rule in (NightLights(1), NightLights(5), lights(4)):
            for case_id, made, scenarios, expect in rule.cases():
                compiled = pm.compile_circuit_cases(
                    case_id, "lights", made, scenarios, expect=expect,
                    data_version=DATA_VERSION)
                with self.subTest(case=case_id):
                    self.assertEqual({case.rule for case in compiled},
                                     {case_id})
                    self.assertEqual({case.pin for case in compiled},
                                     {made.layout_digest()})
                counts[case_id] = len(compiled)
        self.assertEqual(counts, {
            "night_lights_1": 24, "night_lights_1_twin": 16,
            "night_lights_5": 24, "night_lights_5_twin": 16,
            "switched_lights_4": 8, "switched_lights_4_twin": 8})


class StandingTests(unittest.TestCase):

    @staticmethod
    def findings(circuit) -> tuple:
        placed = circuit.at(0, 63, 0)
        tiles = {cell: held.tag()
                 for cell, held in placed.world_block_entities().items()}
        view = PlanView.of(placed.world_cells(), block_entities=tiles)
        nets = [(net.name, net.sources, net.sinks)
                for net in placed.world_nets()]
        rest = redstone.rest_state(view)
        found = redstone.unreached(view, nets,
                                   cells=list(placed.world_cells()))
        return placed, rest, found

    def test_switched_lights_stand_at_rest_and_reach_every_lamp(self):
        for n in (1, 4, 14):
            _, rest, found = self.findings(lights(n).circuit())
            with self.subTest(n=n):
                self.assertEqual(rest.faults, ())
                self.assertEqual(rest.unjudged, ())
                self.assertEqual(found, [])

    def test_the_switched_twin_reaches_no_lamp(self):
        for n in (1, 4):
            placed, rest, found = self.findings(lights(n).twin())
            with self.subTest(n=n):
                self.assertEqual(rest.faults, ())
                self.assertEqual(
                    [(f.kind, f.net, f.cell) for f in found],
                    [("unreached", "lights", placed.world_cell((0, 3, k)))
                     for k in range(1, n + 1)])

    def test_night_lights_rest_with_the_detector_the_worlds(self):
        """The detector is the world's to the model -- unjudged, never a
        fault -- and the night net is reached at the weakest night."""
        for n in (1, 5):
            placed, rest, found = self.findings(NightLights(n).circuit())
            with self.subTest(n=n):
                self.assertEqual(rest.faults, ())
                self.assertEqual([entry.cell for entry in rest.unjudged],
                                 [placed.world_cell(EYE)])
                self.assertEqual(found, [])


class StaticWriteTests(MachineSceneCase):
    """The writer's static checks on a scene, over empty verdict, play and
    class tables, so no shipped verdict decides it: the switched lights
    are judged whole and written at ``proof="static"``; their twin is
    refused as unreached, and nothing is written."""

    AT = (8, 63, 8)

    def setUp(self):
        super().setUp()
        for name in ("VERDICTS", "PLAYED", "CLASSES"):
            patcher = mock.patch.object(proven, name, {}, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_the_rule_is_judged_reached_and_written(self):
        placed = lights(4).at(*self.AT)
        _, save = self.scene()
        result = Builder(save).machine(
            placed, doorstep=placed.world_cell((0, -1, 5)), proof="static")
        self.assertEqual(result.proof.level, "static")
        named = [entry for entry in result.unjudged
                 if "net lights" in entry
                 or any(str(cell) in entry for cell in placed.world_cells())]
        self.assertEqual(named, [])
        made, = [line for line in result.describe().splitlines()
                 if line.startswith("checks made: ")]
        self.assertIn("declared nets", made)
        self.assertEqual(result.written, len(placed.world_cells()))
        self.assertEqual(placed.verify(save, at_rest=True), [])

    def test_the_twin_is_refused_as_unreached(self):
        twin = lights(4).twin().at(*self.AT)
        directory, save = self.scene()
        b = Builder(save)
        before = regions(directory)
        drawn = b.rng.getstate()
        with self.assertRaises(Refused) as caught:
            b.machine(twin, doorstep=twin.world_cell((0, -1, 5)),
                      proof="static")
        self.assertEqual(str(caught.exception).split(" -- ")[0],
                         "machine 'switched lights, lever on glass' would "
                         "not be wired as its rule says")
        self.assertEqual(
            [(f.kind, f.net, f.cell) for f in caught.exception.faults],
            [("unreached", "lights", twin.world_cell((0, 3, k)))
             for k in range(1, 5)])
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)


if __name__ == "__main__":
    unittest.main()
