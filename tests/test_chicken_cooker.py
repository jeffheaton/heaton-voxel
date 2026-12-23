"""ChickenCooker, the later track's group 14's chicken cooker (DESIGN.md
section 4.1): hens over a hopper, a dispenser throwing their eggs down into
a run of water that carries what hatches onto a slab under lava, and a
hopper cart under the slab gathering the drops into a chest.

* the trough and its capture, built from nothing captured: the trough a
  subset of the cooker's own cells and states with no redstone, lava or
  cart; its one capture case, ``chicken_cooker_capture``; and every wake of
  every cooker scenario and of the capture settling 40 ticks or more, since
  lava's fluid tick is pending 30 ticks after a wake;
* the rule as a value: its cells held to the design's table and to the
  prototype ``farm6`` the review's ``rv3`` ran, but for the one cell over
  the chest; its ports, nets, pens, needs and bin; its twin, R1 turned
  round, apart and naming the rule's unit; its circuit and digests in eight
  frames; ``stages()`` met by ``fires`` and ``loaded``; the casing
  refusals, each in its own words; and its cases and capture compiled
  through the probe;
* what the game is asked: every scenario held step for step to the brief,
  written out here and never through the rule's helpers -- each opening, the
  fed-before-thrown order of ``fires``, the plans of the three with a
  chicken and none on the others, and the twin asked ``fires``;
* standing in the stone scene, nothing written: ``survey.settled`` names
  nothing over the whole circuit, ``survey.spawnable`` lists no cell of its
  claim, ``ecology.lava_faults`` is empty and gives one fault for each wall
  of the lava taken out, and stone over the chest would shut it.

Every circuit holding the flow is made with ``captured.UNITS`` patched to
:func:`table`, the trough as the design expects the game to settle it --
the one flow of level 1 -- since the shipped table is the game's and is
never read here. Nothing here starts the game.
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
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.build.machines import (  # noqa: E402
    captured, cooker, ecology)
from heaton_voxel.craft.build.machines.circuit import HAND  # noqa: E402
from heaton_voxel.craft.build.machines.cooker import ChickenCooker  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FRAMES, STAND_INS, Expect, Grow, Holds, Plan, Present, Put, Scenario,
    Snapshot, Spawn, Stand, Unchanged, Wait, Wake, unmet_stand_ins)
from heaton_voxel.craft.build.machines.stock import (  # noqa: E402
    COOKED_CHICKEN, EGG, FEATHER, HEN)
from heaton_voxel.craft.contents import Occupant  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.survey import (  # noqa: E402
    settled, spawnable, unsupported)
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

GLASS = "minecraft:glass"
STONE = "minecraft:stone"
SOURCE = "minecraft:water[level=0]"
FLOW = "minecraft:water[level=1]"
SLAB = "minecraft:smooth_stone_slab[type=bottom,waterlogged=false]"
LAVA = "minecraft:lava[level=0]"
DISPENSER = "minecraft:dispenser[facing=down,triggered=false]"
WIRE = "minecraft:redstone_wire[power=0,"

#: Where the cooker is stood: the floor block under its (0, 0, 0).
AT = (8, FLOOR, 8)


def table() -> dict:
    """The captured table the tests hand the parts: the trough's unit, keyed
    by its sources circuit's layout digest, which needs nothing captured to
    build, its one flow at level 1 as the design expects."""
    return {ChickenCooker.unit(): ("ChickenCooker", None, (),
                                   {ChickenCooker.FLOW: FLOW})}


def design_cells(*, twin: bool = False, casing: str = STONE) -> dict:
    """DESIGN.md 4.1's table, written out here, each cell its state's text,
    with glass over the chest where the design's casing ring stood."""
    found = {
        (2, 0, 2): "minecraft:hopper[enabled=true,facing=east]",
        (3, 0, 2): "minecraft:chest[facing=south,type=single,waterlogged=false]",
        (2, 1, 2): "minecraft:rail[shape=north_south,waterlogged=false]",
        (1, 1, 2): casing, (2, 1, 3): casing, (3, 1, 2): GLASS,
        (2, 1, 0): casing, (2, 1, 1): casing,
        (2, 2, 0): SOURCE, (2, 2, 1): FLOW, (2, 2, 2): SLAB,
        (2, 2, -1): GLASS, (2, 2, 3): GLASS,
        (0, 2, 0): casing, (0, 2, -1): casing, (1, 2, -1): casing,
        (0, 3, -1): WIRE + "east=side,north=none,south=side,west=none]",
        (1, 3, -1): WIRE + "east=side,north=none,south=side,west=side]",
        (2, 3, -1): WIRE + "east=none,north=none,south=up,west=side]",
        (2, 4, 0): WIRE + "east=none,north=side,south=side,west=none]",
        (0, 3, 0): ("minecraft:repeater[delay=1,facing="
                    + ("north" if twin else "south")
                    + ",locked=false,powered=false]"),
        (1, 3, 0): "minecraft:repeater[delay=1,facing=north,locked=false,powered=false]",
        (2, 3, 0): casing, (0, 3, 1): casing,
        (1, 3, 1): "minecraft:comparator[facing=east,mode=subtract,powered=false]",
        (2, 3, 1): DISPENSER,
        (2, 3, 2): LAVA,
        (1, 3, 2): GLASS, (3, 3, 2): GLASS, (2, 3, 3): GLASS, (2, 4, 2): GLASS,
        (2, 4, 1): "minecraft:hopper[enabled=true,facing=down]",
        (1, 5, 1): GLASS, (3, 5, 1): GLASS, (2, 5, 0): GLASS, (2, 5, 2): GLASS,
    }
    for out in (0, 1, 2):
        found[(1, 2, out)] = GLASS
        found[(3, 2, out)] = GLASS
    return found


#: The cooker ``farm6`` laid, the cells the review's ``rv3`` ran, copied
#: from ``later/group14/proto/cases/farm6.py``'s own table, a block lower
#: (its cells stand one higher in y, and its x and z offset by its site):
#: the design's ring of stone round the rail, stone over the chest
#: included. Its cart stood on the rail at (2, 1, 2).
FARM6 = {
    (2, 0, 2): "minecraft:hopper[enabled=true,facing=east]",
    (3, 0, 2): "minecraft:chest[facing=south,type=single,waterlogged=false]",
    (2, 1, 0): STONE, (2, 1, 1): STONE, (1, 1, 2): STONE,
    (2, 1, 2): "minecraft:rail[shape=north_south,waterlogged=false]",
    (3, 1, 2): STONE, (2, 1, 3): STONE,
    (0, 2, -1): STONE, (1, 2, -1): STONE, (2, 2, -1): GLASS,
    (0, 2, 0): STONE, (1, 2, 0): GLASS, (2, 2, 0): "minecraft:water[level=0]",
    (3, 2, 0): GLASS,
    (1, 2, 1): GLASS, (2, 2, 1): "minecraft:water[level=1]", (3, 2, 1): GLASS,
    (1, 2, 2): GLASS,
    (2, 2, 2): "minecraft:smooth_stone_slab[type=bottom,waterlogged=false]",
    (3, 2, 2): GLASS, (2, 2, 3): GLASS,
    (0, 3, -1): "minecraft:redstone_wire[power=0,east=side,north=none,south=side,west=none]",
    (1, 3, -1): "minecraft:redstone_wire[power=0,east=side,north=none,south=side,west=side]",
    (2, 3, -1): "minecraft:redstone_wire[power=0,east=none,north=none,south=up,west=side]",
    (0, 3, 0): "minecraft:repeater[delay=1,facing=south,locked=false,powered=false]",
    (1, 3, 0): "minecraft:repeater[delay=1,facing=north,locked=false,powered=false]",
    (2, 3, 0): STONE, (0, 3, 1): STONE,
    (1, 3, 1): "minecraft:comparator[facing=east,mode=subtract,powered=false]",
    (2, 3, 1): "minecraft:dispenser[facing=down,triggered=false]",
    (1, 3, 2): GLASS, (2, 3, 2): "minecraft:lava[level=0]", (3, 3, 2): GLASS,
    (2, 3, 3): GLASS,
    (2, 4, 0): "minecraft:redstone_wire[power=0,east=none,north=side,south=side,west=none]",
    (2, 4, 1): "minecraft:hopper[enabled=true,facing=down]",
    (2, 4, 2): GLASS,
    (2, 5, 0): GLASS, (1, 5, 1): GLASS, (3, 5, 1): GLASS, (2, 5, 2): GLASS,
}


def said(circuit) -> dict:
    return {cell: str(state.canonical()) for cell, state in circuit.blocks.items()}


def canonical(cells: dict) -> dict:
    return {cell: str(BlockState.parse(text).canonical())
            for cell, text in cells.items()}


def every_scenario() -> tuple:
    rule = ChickenCooker()
    return rule.scenarios() + rule.twin_scenarios() + tuple(
        scenario for capture in ChickenCooker.captures() for scenario in capture[2])


class TroughTests(unittest.TestCase):
    """What the capture run asks, which builds from nothing captured."""

    def test_sources_and_captures_build_from_nothing_captured(self):
        with mock.patch.object(captured, "UNITS", {}):
            trough = ChickenCooker.sources()
            found = ChickenCooker.captures()
        self.assertEqual(len(found), 1)
        name, circuit, scenarios, expect = found[0]
        self.assertEqual((name, expect), ("chicken_cooker_capture", "pass"))
        self.assertEqual(circuit, trough)
        self.assertEqual([s.name for s in scenarios], ["capture"])
        self.assertEqual(dict(trough.volume), {ChickenCooker.FLOW: "flow"})

    def test_captures_is_asked_of_the_class(self):
        self.assertEqual(ChickenCooker.captures(), ChickenCooker().captures())
        self.assertIn(("cooker", "ChickenCooker"), pm.CAPTURE_RULES)
        self.assertNotIn("ChickenCooker", " ".join(pm.capture_missing_faults()))

    def test_the_trough_is_a_subset_of_the_cookers_own_cells(self):
        trough = said(ChickenCooker.sources())
        with mock.patch.object(captured, "UNITS", table()):
            whole = said(ChickenCooker().circuit())
        for cell, state in trough.items():
            with self.subTest(cell=cell):
                self.assertEqual(whole.get(cell), state)
        self.assertNotIn(ChickenCooker.FLOW, trough)
        self.assertEqual(len(trough), 14)

    def test_the_trough_holds_no_redstone_lava_or_cart(self):
        trough = ChickenCooker.sources()
        names = {state.name for state in trough.blocks.values()}
        for name in ("minecraft:redstone_wire", "minecraft:repeater",
                     "minecraft:comparator", "minecraft:lava", "minecraft:rail",
                     "minecraft:hopper"):
            self.assertNotIn(name, names)
        self.assertEqual(dict(trough.occupants), {})
        self.assertEqual(trough.needs, ())
        # Its source stands under B and its flow's cell under the dispenser.
        self.assertEqual(said(trough)[ChickenCooker.DISPENSER],
                         str(BlockState.parse(DISPENSER).canonical()))
        self.assertEqual(said(trough)[ChickenCooker.SOURCE], SOURCE)

    def test_the_unit_is_the_troughs_digest_whatever_the_casing(self):
        self.assertEqual(ChickenCooker.unit(),
                         ChickenCooker.sources().layout_digest())
        self.assertEqual(ChickenCooker("minecraft:andesite").sources(),
                         ChickenCooker.sources())

    def test_every_wake_settles_forty_or_more(self):
        for scenario in every_scenario():
            wakes = [step for step in scenario.steps if isinstance(step, Wake)]
            with self.subTest(scenario=scenario.name):
                self.assertTrue(wakes)
                for wake in wakes:
                    self.assertGreaterEqual(wake.settle, 40)

    def test_the_capture_changes_one_cell(self):
        first = ChickenCooker.capture_scenario().steps[0]
        self.assertEqual((first.settle, first.changes), (40, 1))

    def test_its_capture_compiles_through_the_probe(self):
        with mock.patch.object(captured, "UNITS", {}):
            cases = [case for case in pm.capture_cases()
                     if case.rule == "chicken_cooker_capture"]
        self.assertEqual(len(cases), len(FRAMES))
        self.assertFalse(any(case.positional for case in cases))


class Captured(unittest.TestCase):
    """A test with :func:`table` as the captured table."""

    def setUp(self):
        super().setUp()
        patcher = mock.patch.object(captured, "UNITS", table())
        patcher.start()
        self.addCleanup(patcher.stop)


class RuleTests(Captured):

    def test_it_lays_the_design_table(self):
        made = ChickenCooker().circuit()
        self.assertEqual(said(made), canonical(design_cells()))
        self.assertEqual(len(made.blocks), 42)
        (x0, y0, z0), (x1, y1, z1) = made.at(0, 0, 0).box()
        self.assertEqual((x1 - x0 + 1, y1 - y0 + 1, z1 - z0 + 1), (4, 6, 5))

    def test_it_lays_the_prototype_but_for_the_cell_over_the_chest(self):
        """``farm6``'s cooker, the cells ``rv3`` ran (:data:`FARM6`): the
        design's ring of casing round the rail stood stone over the chest,
        which a block that conducts shuts (``ChestBlock``), so the rule
        lays glass there and differs from it in that cell alone."""
        made = said(ChickenCooker().circuit())
        prototype = canonical(FARM6)
        self.assertEqual(len(prototype), 42)
        differs = {cell for cell in set(made) | set(prototype)
                   if made.get(cell) != prototype.get(cell)}
        self.assertEqual(differs, {(3, 1, 2)})
        self.assertEqual(made[(3, 1, 2)], GLASS)
        self.assertEqual(ChickenCooker().circuit().bins, ((2, 1, 2),))

    def test_the_parts_are_the_parts_they_are(self):
        made = ChickenCooker().circuit()
        kinds = {part.at: part.kind for part in made.parts if part.kind != "cart"}
        self.assertEqual(kinds[ChickenCooker.FLOW], "stream")
        self.assertEqual(kinds[ChickenCooker.SOURCE], "water")
        self.assertEqual(kinds[ChickenCooker.LAVA], "lava")
        stream = next(part for part in made.parts if part.kind == "stream")
        self.assertEqual(stream.intent, {"unit": ChickenCooker.unit(),
                                         "cell": ChickenCooker.FLOW})
        self.assertEqual(made.bins, (ChickenCooker.BIN,))

    def test_its_ports_nets_pens_and_needs(self):
        made = ChickenCooker().circuit()
        ports = made.ports
        self.assertEqual(ports["hens"].cell, ChickenCooker.HEN_HOPPER)
        self.assertEqual((ports["hens"].face, ports["hens"].kind), ("up", "entity_in"))
        self.assertEqual((ports["chest"].kind, ports["chest"].stand),
                         (HAND, ChickenCooker.CHEST_STAND))
        nets = {net.name: net for net in made.nets}
        self.assertEqual(sorted(nets), ["clock", "drops", "eggs"])
        self.assertEqual(nets["clock"].kind, "signal")
        self.assertEqual((nets["eggs"].kind, nets["drops"].kind), ("items", "items"))
        self.assertEqual(dict(made.pens), dict.fromkeys(
            sorted((ChickenCooker.HEN_CELL, ChickenCooker.HEN_HOPPER,
                    ChickenCooker.SOURCE, ChickenCooker.FLOW, ChickenCooker.SLAB)),
            HEN))
        self.assertEqual(made.needs, (("box", ChickenCooker.LAVA),))
        self.assertEqual(dict(made.volume),
                         {ChickenCooker.HEN_CELL: "clear", (3, 0, 3): "clear",
                          (3, 1, 3): "clear"})

    def test_the_twin_is_r1_turned_round_and_names_the_rules_unit(self):
        rule = ChickenCooker()
        made, twin = rule.circuit(), rule.twin()
        self.assertEqual(said(twin), canonical(design_cells(twin=True)))
        self.assertEqual({cell for cell in made.blocks
                          if made.blocks[cell] != twin.blocks[cell]},
                         {ChickenCooker.R1})
        self.assertNotEqual(made.layout_digest(), twin.layout_digest())
        stream = next(part for part in twin.parts if part.kind == "stream")
        self.assertEqual(stream.intent["unit"], ChickenCooker.unit())

    def test_its_circuit_and_digests_in_eight_frames(self):
        rule = ChickenCooker()
        placed, twins = set(), set()
        for facing, mirrored in FRAMES:
            with self.subTest(facing=facing, mirrored=mirrored):
                frame = Frame((0, 0, 0), facing, mirrored=mirrored)
                turned = rule.circuit().turned(frame)
                twin = rule.twin().turned(frame)
                self.assertEqual(len(turned.world_cells()), 42)
                placed.add(turned.placed_digest())
                twins.add(twin.placed_digest())
        self.assertEqual(len(placed), 8)
        self.assertEqual(len(twins), 8)
        self.assertFalse(placed & twins)

    def test_stages_are_declared_and_met_by_fires_and_loaded(self):
        rule = ChickenCooker()
        by_name = {scenario.name: scenario for scenario in rule.scenarios()}
        stages = rule.stages()
        self.assertEqual(sorted(stages), ["boxed", "brood", "cooks", "lays"])
        self.assertEqual(stages["lays"], (Put(ChickenCooker.HEN_HOPPER, EGG, 1),))
        signals = [by_name["fires"], by_name["loaded"]]
        for name, declared in stages.items():
            with self.subTest(stage=name):
                self.assertTrue(by_name[name].entities)
                self.assertEqual(unmet_stand_ins(by_name[name], declared, signals), ())
        for name in ("fires", "loaded"):
            self.assertFalse(by_name[name].entities)
            self.assertNotIn(name, stages)
        # Without loaded, brood's puts into the dispenser stand for nothing.
        self.assertTrue(unmet_stand_ins(by_name["brood"], (), [by_name["fires"]]))
        self.assertTrue(all(isinstance(step, STAND_INS) for step in stages["lays"]))

    def test_every_stimulus_is_named_by_its_local_cell(self):
        # stand_in_key matches `at` as written, and a port's name never
        # matches a cell: so the stand-ins and every scenario's stimuli
        # name theirs one way, by local cell, none by the port "hens".
        rule = ChickenCooker()
        steps = [step for declared in rule.stages().values() for step in declared]
        steps += [step for scenario in rule.scenarios() + rule.twin_scenarios()
                  for step in scenario.steps if isinstance(step, STAND_INS)]
        self.assertTrue(steps)
        for step in steps:
            with self.subTest(step=step):
                self.assertIsInstance(step.at, tuple)
                self.assertEqual(len(step.at), 3)

    def test_its_cases_compile_and_its_stages_raise_no_fault(self):
        rule = ChickenCooker()
        cases = []
        for name, circuit, scenarios, expect in rule.cases():
            cases += pm.compile_circuit_cases(
                name, "cookers", circuit, scenarios, expect=expect,
                stages=rule.stages() if expect == "pass" else None)
        self.assertEqual(len(cases), 56)
        self.assertEqual(pm.stage_faults(cases), [])
        staged = {case.local.name for case in cases if pm.is_stage(case)}
        self.assertEqual(staged, {"lays", "cooks", "brood", "boxed"})
        self.assertTrue(all(case.positional for case in cases))

    def test_its_arithmetic_is_the_development_runs(self):
        found = {name: dict(ticks) for name, ticks in ChickenCooker.arithmetic().items()}
        self.assertEqual(found, {"fires": {"first_fire": 5, "fed": 179, "thrown": 189},
                                 "loaded": {"first_fire": 4, "thrown": 188}})
        self.assertEqual(ChickenCooker().measures(), found)
        # Every measure names a step of its scenario.
        by_name = {scenario.name: scenario for scenario in ChickenCooker().scenarios()}
        for name, ticks in found.items():
            steps = {getattr(step, "name", None) for step in by_name[name].steps}
            self.assertLessEqual(set(ticks), steps)

    def test_casing_refusals(self):
        words = {"minecraft:glass": "it carries no signal",
                 "minecraft:soul_sand": "bubble column tags",
                 "minecraft:magma_block": "bubble column tags",
                 "minecraft:mud": "its collision shape does not close every face",
                 "minecraft:blue_ice": "blue ice turns water horizontally "
                                       "beside it to brittle ice"}
        for casing, said_ in words.items():
            with self.subTest(casing=casing):
                with self.assertRaises(NBTError) as caught:
                    ChickenCooker(casing)
                self.assertIn(said_, str(caught.exception))
        # The cooker's own casing touches its run only from under and over,
        # which is what its blue ice refusal says.
        self.assertIn("only from under and over",
                      str(self._refusal("minecraft:blue_ice")))
        self.assertIn("0.625", str(self._refusal("minecraft:mud")))
        with self.assertRaises(TypeError):
            ChickenCooker(None)
        andesite = ChickenCooker("minecraft:andesite").circuit()
        self.assertEqual(said(andesite), canonical(design_cells(
            casing="minecraft:andesite")))

    def _refusal(self, casing):
        try:
            ChickenCooker(casing)
        except NBTError as refused:
            return refused
        self.fail(f"{casing} was kept")

    def test_a_value(self):
        rule = ChickenCooker()
        self.assertEqual(rule, ChickenCooker("minecraft:stone"))
        self.assertIs(copy.deepcopy(rule), rule)
        self.assertEqual(pickle.loads(pickle.dumps(rule)), rule)
        with self.assertRaises(AttributeError):
            rule.casing = None
        self.assertNotIn("\n", rule.use())
        self.assertIn("lava", rule.describe())
        self.assertEqual(cooker.__all__, ["ChickenCooker"])


#: The cooker's cells the scenarios name, written out here.
HEN_CELL, HEN_HOPPER, DISP = (2, 5, 1), (2, 4, 1), (2, 3, 1)
COMPARATOR, FLOW_CELL, SLAB_CELL = (1, 3, 1), (2, 2, 1), (2, 2, 2)
LAVA_CELL, CHEST_CELL = (2, 3, 2), (3, 0, 2)
LOW, HIGH = (0, 0, -1), (3, 5, 3)
LEAVES = Plan(leaves=("minecraft:chicken", "minecraft:egg", "item"))


def opening() -> tuple:
    return (Snapshot("rest"), Wake(settle=40), Unchanged("rest", name="at_rest"))


def expected() -> dict:
    """The six scenarios as DESIGN.md 4.1's table and the brief give them,
    written out here step for step, never through the rule's own
    helpers."""
    fired = Expect(DISP, {"triggered": "true"}, within=60, name="first_fire")
    off = (Expect(DISP, {"triggered": "false"}, name="disarmed"),
           Expect(COMPARATOR, {"powered": "false"}, name="comparator_off"),
           Holds(DISP, EGG, 0, name="dispenser_empty"))
    return {
        "fires": Scenario("fires", opening() + (
            Put(HEN_HOPPER, EGG, 16), fired,
            Holds(HEN_HOPPER, EGG, 0, within=400, name="fed"),
            Holds(DISP, EGG, 0, within=400, name="thrown"),
            Wait(60)) + off + (
            Holds(HEN_HOPPER, EGG, 0, name="hen_empty"),
            Unchanged("rest", name="rest_again"))),
        "loaded": Scenario("loaded", opening() + (
            Put(DISP, EGG, 16), fired,
            Holds(DISP, EGG, 0, within=400, name="thrown"),
            Wait(60)) + off + (Unchanged("rest", name="rest_again"),)),
        "lays": Scenario("lays", opening() + (
            Spawn("hen", HEN_CELL, Occupant.chicken(lays_in=1).summon(),
                  free_will=False),
            Expect(DISP, {"triggered": "true"}, within=200, name="fired"),
            Wait(100),
            Holds(DISP, EGG, 0, name="thrown"),
            Holds(HEN_HOPPER, EGG, 0, name="fed"),
            Expect(DISP, {"triggered": "false"}, name="disarmed"),
            Present(HEN, HEN_HOPPER, HEN_CELL,
                    {"nbt": {"EggLayTime": {"at_least": 5000, "at_most": 12000}}},
                    count=1, name="laid_again")), plan=LEAVES),
        "cooks": Scenario("cooks", opening() + (
            Spawn("chick", FLOW_CELL, Occupant.chicken(age=-400).summon(),
                  free_will=False),
            Present(HEN, SLAB_CELL, SLAB_CELL, {"key": "spawned:chick"}, count=1,
                    within=300, name="on_slab"),
            Present(HEN, LOW, HIGH, count=0, within=500, name="gone"),
            Wait(100),
            Holds(CHEST_CELL, COOKED_CHICKEN, 1, name="cooked"),
            Holds(CHEST_CELL, FEATHER, at_least=0, at_most=2, name="feathers")),
            plan=LEAVES),
        "brood": Scenario("brood", opening() + tuple(
            Put(DISP, EGG, 16, slot=slot) for slot in range(9)) + (
            Wait(2000),
            Holds(DISP, EGG, 0, within=4000, name="thrown"),
            Present(HEN, SLAB_CELL, SLAB_CELL, {"baby": True}, at_least=1,
                    name="hatched"),
            Wait(24200),
            Present(HEN, LOW, HIGH, count=0, name="gone"),
            Wait(400),
            Holds(CHEST_CELL, COOKED_CHICKEN, at_least=1, name="cooked")),
            plan=LEAVES),
        "boxed": Scenario("boxed", (Stand(HEN_CELL),) + opening() + (
            Grow(LAVA_CELL, LAVA_CELL, 600), Wait(600),
            Unchanged("rest", name="held"))),
    }


class ScenarioTests(unittest.TestCase):
    """What the game is asked, held step for step to the brief: a weakened
    scenario passes the game too, and would be vendored as the proof."""

    def test_each_scenario_is_the_briefs(self):
        found = {scenario.name: scenario for scenario in ChickenCooker().scenarios()}
        want = expected()
        self.assertEqual([s.name for s in ChickenCooker().scenarios()],
                         ["fires", "loaded", "lays", "cooks", "brood", "boxed"])
        for name, scenario in want.items():
            with self.subTest(scenario=name):
                self.assertEqual(found[name].steps, scenario.steps)
                self.assertEqual(found[name].plan, scenario.plan)
                self.assertEqual(found[name], scenario)

    def test_every_scenario_opens_at_rest_after_a_long_wake(self):
        for scenario in ChickenCooker().scenarios():
            steps = scenario.steps
            if scenario.name == "boxed":
                self.assertEqual(steps[0], Stand(HEN_CELL))
                steps = steps[1:]
            with self.subTest(scenario=scenario.name):
                self.assertEqual(steps[:3], opening())

    def test_fed_is_asked_before_thrown(self):
        # Each window counts from the put, so thrown, asked second, is met
        # only once the hen hopper has run dry: asked first, the dispenser
        # is empty between two hopper beats and it is met 9 ticks in (rv1).
        names = [getattr(step, "name", None) for step in
                 {s.name: s for s in ChickenCooker().scenarios()}["fires"].steps]
        self.assertLess(names.index("first_fire"), names.index("fed"))
        self.assertLess(names.index("fed"), names.index("thrown"))
        self.assertEqual(names[-1], "rest_again")

    def test_the_chickens_plan_is_on_the_three_with_a_chicken(self):
        for scenario in ChickenCooker().scenarios():
            with self.subTest(scenario=scenario.name):
                if scenario.name in ("lays", "cooks", "brood"):
                    self.assertEqual(scenario.plan, LEAVES)
                else:
                    self.assertEqual(scenario.plan, Plan())

    def test_the_twin_is_asked_fires(self):
        self.assertEqual(ChickenCooker().twin_scenarios(), (expected()["fires"],))


def placed(frame=None, *, twin=False):
    rule = ChickenCooker()
    made = rule.twin() if twin else rule.circuit()
    return made.turned(frame or Frame(AT, "south"))


class StandingTests(MachineSceneCase):
    """The placed cooker laid over the stone scene as a plan, nothing
    written."""

    def setUp(self):
        super().setUp()
        patcher = mock.patch.object(captured, "UNITS", table())
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_its_water_is_settled_over_the_whole_circuit(self):
        _, save = self.scene()
        for frame in (Frame(AT, "south"), Frame(AT, "west", mirrored=True)):
            for twin in (False, True):
                with self.subTest(frame=frame, twin=twin):
                    self.assertEqual(settled(save, placed(frame, twin=twin)
                                             .world_cells()), [])

    def test_settled_names_a_flow_off_its_level(self):
        _, save = self.scene()
        cooker_ = placed()
        cells = dict(cooker_.world_cells())
        cells[cooker_.world_cell(ChickenCooker.FLOW)] = BlockState.parse(
            "minecraft:water[level=3]")
        self.assertTrue(settled(save, cells))

    def test_no_monster_spawns_in_its_claim(self):
        _, save = self.scene()
        cooker_ = placed()
        (x0, y0, z0), (x1, y1, z1) = cooker_.box()
        found = spawnable(save, (x0 - 1, y0 - 1, z0 - 1), (x1 + 1, y1 + 1, z1 + 1),
                          overlay=cooker_.world_cells())
        claim = cooker_.claim()
        self.assertEqual([s for s in found if (s.x, s.y, s.z) in claim], [])

    def test_its_lava_box_is_closed_and_each_wall_counts(self):
        cooker_ = placed()
        cells = dict(cooker_.world_cells())
        lava = [cell for kind, cell in cooker_.world_needs() if kind == "box"]
        self.assertEqual(lava, [cooker_.world_cell(ChickenCooker.LAVA)])
        self.assertEqual(ecology.lava_faults(PlanView.of(cells), lava), [])
        for wall in ((2, 3, 1), (2, 3, 3), (1, 3, 2), (3, 3, 2), (2, 2, 2)):
            with self.subTest(wall=wall):
                opened = dict(cells)
                del opened[cooker_.world_cell(wall)]
                self.assertEqual(len(ecology.lava_faults(PlanView.of(opened), lava)), 1)

    def test_stone_over_the_chest_would_shut_it(self):
        _, save = self.scene()
        cooker_ = placed()
        (x0, y0, z0), (x1, y1, z1) = cooker_.box()
        corners = ((x0 - 1, y0 - 1, z0 - 1), (x1 + 1, y1 + 1, z1 + 1))
        chest = cooker_.world_cell(ChickenCooker.CHEST)
        found = unsupported(save, *corners, overlay=cooker_.world_cells())
        self.assertEqual([f for f in found if f.kind == "blocked chest"], [])
        shut = dict(cooker_.world_cells())
        shut[cooker_.world_cell((3, 1, 2))] = BlockState(STONE)
        found = unsupported(save, *corners, overlay=shut)
        self.assertIn((tuple(chest), "blocked chest"),
                      [(tuple(f.cell), f.kind) for f in found])


if __name__ == "__main__":
    unittest.main()
