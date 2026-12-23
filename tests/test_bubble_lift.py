"""BubbleLift, the later track's group 12's bubble lift (DESIGN.md section
4.2): a shaft of bubble columns over soul sand carrying a stack thrown in
over an iron trapdoor's sill up to a hopper and a chest.

* the rule as a value: its cells at rises 3, 4, 5 and 48 held to the
  design's table, written out here cell by cell; its tiles, one tiling
  digest at every rise; its ports, the ``in`` port on the sill's cell and
  never the foot cell, which ``Circuit._ports`` refuses; its net; its
  twin on magma; :meth:`~BubbleLift.sources` and
  :meth:`~BubbleLift.captures`, built from nothing captured; its scenario,
  whose ``Drop`` and the twin's name the foot cell; its measures; a rise
  of 2 or 49 refused by name; and its cases compiled through the probe;
* standing in the stone scene, nothing written: ``survey.contained`` and
  ``survey.settled`` find nothing over the rule or its twin, the sill is
  dry and unpowered at rest by ``redstone.rest_state``, and
  ``survey.spawnable`` lists no cell of its claim;
* written by ``Builder.machine`` under verdicts made for the test, in all
  eight frames, and written again over itself writing nothing.

Every circuit holding the head's flow is made with ``captured.UNITS``
patched to :func:`table`, the head the design's rounds measured -- the
columns and the one flow of level 1 -- since the shipped table is the
game's and is never read here. Nothing here starts the game.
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
from heaton_voxel.craft import redstone  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines import (  # noqa: E402
    bubbles, captured, proven)
from heaton_voxel.craft.build.machines.bubbles import BubbleLift  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    HAND, Circuit, Net, Port)
from heaton_voxel.craft.build.machines.parts import Part  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FRAMES, Drop, Holds, Lying, Snapshot, Unchanged, Wake)
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.survey import (  # noqa: E402
    contained, settled, spawnable)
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

GLASS = "minecraft:glass"
SOUL = "minecraft:soul_sand"
MAGMA = "minecraft:magma_block"
UP = "minecraft:bubble_column[drag=false]"
DOWN = "minecraft:bubble_column[drag=true]"
SOURCE = "minecraft:water[level=0]"
FLOW = "minecraft:water[level=1]"
SILL = ("minecraft:iron_trapdoor[facing=north,half=bottom,open=false,"
        "powered=false,waterlogged=false]")
HOPPER = "minecraft:hopper[enabled=true,facing=south]"
CHEST = "minecraft:chest[facing=south,type=single,waterlogged=false]"
INGOT = "minecraft:iron_ingot"

#: The rises the tests build at: the three samples and the most.
RISES = (3, 4, 5, 48)

#: Where the lift is stood: the floor block under its soul sand.
AT = (8, FLOOR, 8)


def head(drag: bool) -> dict:
    """The least lift's captured cells as the design's rounds measured
    them: every shaft cell a column, and the head's one flow, level 1."""
    found = {(0, up, 0): DOWN if drag else UP for up in (1, 2, 3)}
    found[(0, 4, 0)] = FLOW
    return found


def table() -> dict:
    """The captured table the tests hand the parts: the lift's unit and
    its twin's, keyed by their sources circuits' layout digests, which
    need nothing captured to build."""
    return {BubbleLift.unit(): ("BubbleLift", (0, 1, 0), (1, 2, 3),
                                head(False)),
            BubbleLift.unit(twin=True): ("BubbleLift", None, (), head(True))}


def design_cells(rise: int, *, twin: bool = False,
                 sources: bool = False) -> dict:
    """DESIGN.md 4.2's table at ``rise``, written out here, each cell its
    state's text: the soul sand (magma for the twin), its pedestal, the
    shaft and its walls, the sill, the hopper and chest, and the head row
    with its walls and ceiling. ``sources`` lays every shaft cell a source
    and leaves the head's flow out."""
    found = {(0, 0, 0): MAGMA if twin else SOUL}
    for cell in ((-1, 0, 0), (1, 0, 0), (0, 0, -1), (0, 0, 1)):
        found[cell] = GLASS
    for up in range(1, rise + 1):
        found[(0, up, 0)] = SOURCE if sources else (DOWN if twin else UP)
        for cell in ((-1, up, 0), (1, up, 0), (0, up, -1), (0, up, 1)):
            found[cell] = GLASS
    found[(0, 1, -1)] = SILL
    found[(1, rise, 0)] = HOPPER
    found[(1, rise, 1)] = CHEST
    top = rise + 1
    found[(-1, top, 0)] = SOURCE
    if not sources:
        found[(0, top, 0)] = FLOW
    for cell in ((-2, top, 0), (2, top, 0)):
        found[cell] = GLASS
    for across in (-1, 0, 1):
        found[(across, top, -1)] = GLASS
        found[(across, top, 1)] = GLASS
        found[(across, top + 1, 0)] = GLASS
    return found


def said(circuit) -> dict:
    """A circuit's blocks, each state's canonical text."""
    return {cell: str(state.canonical())
            for cell, state in circuit.blocks.items()}


def canonical(cells: dict) -> dict:
    return {cell: str(BlockState.parse(text).canonical())
            for cell, text in cells.items()}


class Captured(unittest.TestCase):
    """A test with :func:`table` as the captured table."""

    def setUp(self):
        super().setUp()
        patcher = mock.patch.object(captured, "UNITS", table())
        patcher.start()
        self.addCleanup(patcher.stop)


class RuleTests(Captured):

    def test_it_lays_the_design_table_at_rises_3_4_5_and_48(self):
        for rise in RISES:
            with self.subTest(rise=rise):
                made = BubbleLift(rise).circuit()
                self.assertEqual(said(made), canonical(design_cells(rise)))
                self.assertEqual(len(made.blocks), 5 * rise + 19)
                (x0, y0, z0), (x1, y1, z1) = made.at(0, 0, 0).box()
                self.assertEqual((x1 - x0 + 1, y1 - y0 + 1, z1 - z0 + 1),
                                 (5, rise + 3, 4))
                self.assertEqual(y0, 1, "the soul sand stands on the floor")

    def test_the_shaft_and_the_head_are_the_parts_they_are(self):
        made = BubbleLift(4).circuit()
        kinds = {part.at: part.kind for part in made.parts}
        self.assertEqual({kinds[(0, up, 0)] for up in range(1, 5)},
                         {"bubbles"})
        self.assertEqual(kinds[(0, 5, 0)], "stream")
        self.assertEqual(kinds[(-1, 5, 0)], "water")
        self.assertEqual(kinds[(0, 1, -1)], "trapdoor")
        stream = next(part for part in made.parts if part.kind == "stream")
        self.assertEqual(stream.intent["unit"], BubbleLift.unit())
        self.assertEqual(stream.intent["cell"], (0, 4, 0))

    def test_its_volume(self):
        for rise in (3, 48):
            with self.subTest(rise=rise):
                self.assertEqual(dict(BubbleLift(rise).circuit().volume),
                                 {(0, 1, -2): "clear",
                                  (1, rise + 1, 0): "clear"})

    def test_its_tiles_are_one_tiling_at_every_rise(self):
        unit = ((-1, 2, 0), (0, 2, -1), (0, 2, 0), (0, 2, 1), (1, 2, 0))
        digests = set()
        for rise in RISES:
            with self.subTest(rise=rise):
                made = BubbleLift(rise).circuit()
                tiles = made.tiles
                self.assertEqual((tiles.count, tuple(tiles.step)),
                                 (rise - 2, (0, 1, 0)))
                self.assertEqual(tuple(sorted(tiles.unit)), unit)
                cells = set(made.blocks) | set(made.volume)
                self.assertEqual(set(tiles.tail),
                                 {cell for cell in cells if cell[1] >= rise})
                copies = {(a, u + k, o) for a, u, o in unit
                          for k in range(rise - 2)}
                headed = cells - copies - set(tiles.tail)
                self.assertEqual(headed, {
                    (0, 0, 0), (-1, 0, 0), (1, 0, 0), (0, 0, -1), (0, 0, 1),
                    (0, 1, 0), (-1, 1, 0), (1, 1, 0), (0, 1, 1), (0, 1, -1),
                    (0, 1, -2)})
                digests.add(made.tiling_digest())
        self.assertEqual(len(digests), 1)

    def test_its_ports_stand_on_the_sill_and_the_chest(self):
        for rise in (3, 48):
            with self.subTest(rise=rise):
                ports = BubbleLift(rise).circuit().ports
                self.assertEqual(ports["in"], Port("in", (0, 1, -1), "north",
                                                   "item_in"))
                self.assertEqual(ports["chest"],
                                 Port("chest", (1, rise, 1), "south", HAND,
                                      None, False))
                self.assertNotEqual(ports["in"].cell, BubbleLift.FOOT)

    def test_a_port_on_the_foot_cell_faces_into_the_circuit(self):
        """Why the port is on the sill: every side of the foot cell is a
        cell the circuit holds, so a port there is refused."""
        made = BubbleLift(3).circuit()
        with self.assertRaises(NBTError) as caught:
            Circuit(made.parts, name="foot",
                    ports=[Port("in", BubbleLift.FOOT, "north", "item_in")])
        self.assertIn("a port faces out of it", str(caught.exception))

    def test_its_net_is_the_hopper_to_the_chest(self):
        for rise in (3, 48):
            with self.subTest(rise=rise):
                self.assertEqual(
                    tuple(BubbleLift(rise).circuit().nets),
                    (Net("catch", ((1, rise, 0),), ((1, rise, 1),), None,
                         "items"),))

    def test_the_twin_stands_on_magma_at_rise_3_with_no_tiles(self):
        for rise in (3, 5):
            with self.subTest(rise=rise):
                twin = BubbleLift(rise).twin()
                self.assertEqual(said(twin),
                                 canonical(design_cells(3, twin=True)))
                self.assertIsNone(twin.tiles)
                self.assertEqual(twin.name, "bubble lift, on magma")
        stream = next(part for part in BubbleLift(3).twin().parts
                      if part.kind == "stream")
        self.assertEqual(stream.intent["unit"], BubbleLift.unit(twin=True))
        self.assertNotEqual(BubbleLift.unit(twin=True), BubbleLift.unit())

    def test_the_circuit_is_refused_until_the_table_holds_its_unit(self):
        with mock.patch.object(captured, "UNITS", {}):
            with self.assertRaises(NBTError) as caught:
                BubbleLift(5).circuit()
        self.assertIn("--family captures", str(caught.exception))
        self.assertIn(BubbleLift.unit(), str(caught.exception))


class SourcesTests(unittest.TestCase):
    """What the family ``captures`` lays: built with the empty table."""

    def setUp(self):
        patcher = mock.patch.object(captured, "UNITS", {})
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_sources_lays_the_shaft_as_water_and_leaves_the_flow_out(self):
        for rise in RISES:
            with self.subTest(rise=rise):
                made = BubbleLift(rise).sources()
                self.assertEqual(said(made),
                                 canonical(design_cells(rise, sources=True)))
                kinds = {part.at: part.kind for part in made.parts}
                self.assertEqual({kinds[(0, up, 0)]
                                  for up in range(1, rise + 1)}, {"water"})
                self.assertNotIn("stream", kinds.values())
                self.assertNotIn("bubbles", kinds.values())
                self.assertEqual(made.volume[(0, rise + 1, 0)], "flow")
                self.assertEqual(made.tiles.count, rise - 2)
                self.assertEqual(set(made.tiles.tail),
                                 {cell for cell in
                                  set(made.blocks) | set(made.volume)
                                  if cell[1] >= rise})

    def test_the_sources_are_one_tiling_and_the_unit_their_least(self):
        self.assertEqual(len({BubbleLift(rise).sources().tiling_digest()
                              for rise in RISES}), 1)
        self.assertEqual(BubbleLift.unit(),
                         BubbleLift(3).sources().layout_digest())
        self.assertEqual(BubbleLift.unit(twin=True),
                         BubbleLift(4).twin_sources().layout_digest())
        twin = BubbleLift(3).twin_sources()
        self.assertEqual(said(twin),
                         canonical(design_cells(3, twin=True, sources=True)))
        self.assertIsNone(twin.tiles)

    def test_captures_lays_each_sample_and_the_twin(self):
        found = BubbleLift.captures()
        self.assertEqual([name for name, _, _, _ in found],
                         ["bubble_lift_3_capture", "bubble_lift_4_capture",
                          "bubble_lift_5_capture",
                          "bubble_lift_3_twin_capture"])
        wanted = [(r, BubbleLift(r).sources()) for r in (3, 4, 5)]
        wanted.append((3, BubbleLift(3).twin_sources()))
        for (name, made, scenarios, expect), (rise, sources) in zip(found,
                                                                    wanted):
            with self.subTest(case=name):
                self.assertEqual(expect, "pass")
                self.assertEqual(made.layout_digest(), sources.layout_digest())
                (scenario,) = scenarios
                self.assertEqual(scenario.name, "capture")
                self.assertEqual(
                    scenario.steps,
                    (Wake(settle=40, changes=rise + 1), Snapshot("settled"),
                     Wake(settle=40), Unchanged("settled", name="rewoken")))

    def test_captures_compile_through_the_probe(self):
        cases = pm.capture_cases(proven.DATA_VERSION)
        lifts = [case for case in cases if case.rule.startswith("bubble")]
        self.assertEqual(len(lifts), 4 * len(FRAMES))
        self.assertEqual({case.pin for case in lifts},
                         {BubbleLift(r).sources().layout_digest()
                          for r in (3, 4, 5)}
                         | {BubbleLift.unit(twin=True)})


class ScenarioTests(Captured):

    def test_its_scenario_step_for_step(self):
        for rise, first in ((3, 22), (4, 24), (5, 25), (48, 112)):
            with self.subTest(rise=rise):
                (scenario,) = BubbleLift(rise).scenarios()
                self.assertEqual(scenario.name, "rise")
                self.assertEqual(scenario.steps, (
                    Snapshot("rest"), Wake(), Unchanged("rest", name="at_rest"),
                    Drop((0, 1, 0), INGOT, 64),
                    Holds((1, rise, 1), INGOT, 1, within=first, name="first"),
                    Holds((1, rise, 1), INGOT, 64, within=first + 504,
                          name="all"),
                    Holds((1, rise, 0), None, 0),
                    Lying((-3, -1, -3), (3, rise + 3, 2), None, 0,
                          name="none_left"),
                    Unchanged("rest", name="water_as_it_was")))

    def test_the_drops_name_the_foot_cell_and_never_the_port(self):
        rule = BubbleLift(3)
        for scenario in rule.scenarios() + rule.twin_scenarios():
            drops = [step for step in scenario.steps
                     if isinstance(step, Drop)]
            self.assertEqual([step.at for step in drops], [(0, 1, 0)])
            self.assertNotEqual(drops[0].at, rule.circuit().ports["in"].cell)
            self.assertNotEqual(drops[0].at, "in")

    def test_its_measures_and_arithmetic(self):
        self.assertEqual({rise: dict(row) for rise, row
                          in BubbleLift.arithmetic().items()},
                         {3: {"first": 22, "all": 526},
                          4: {"first": 24, "all": 528},
                          5: {"first": 25, "all": 529}})
        self.assertEqual(BubbleLift(4).measures(),
                         {"rise": {"first": 24, "all": 528}})
        self.assertEqual(BubbleLift(6).measures(), {})
        self.assertEqual([BubbleLift(r).bound() for r in (3, 5, 6, 10, 48)],
                         [22, 25, 28, 36, 112])

    def test_its_cases(self):
        found = BubbleLift(3).cases()
        self.assertEqual([(name, expect) for name, _, _, expect in found],
                         [("bubble_lift_3", "pass"),
                          ("bubble_lift_3_twin", "fail")])
        self.assertEqual([(name, expect) for name, _, _, expect
                          in BubbleLift(5).cases()],
                         [("bubble_lift_5", "pass")])

    def test_its_cases_compile_through_the_probe(self):
        for rise in (3, 6):
            for case_id, made, scenarios, expect in BubbleLift(rise).cases():
                with self.subTest(case=case_id):
                    compiled = pm.compile_circuit_cases(
                        case_id, "bubbles", made, scenarios, expect=expect,
                        data_version=proven.DATA_VERSION)
                    self.assertEqual(len(compiled), 8 * len(scenarios))
                    self.assertEqual({case.pin for case in compiled},
                                     {made.layout_digest()})


class ValueTests(unittest.TestCase):

    def test_a_rise_outside_3_to_48_is_refused_by_name(self):
        for rise, words in ((2, "not 2"), (49, "not 49"), (0, "not 0"),
                            (-3, "not -3")):
            with self.subTest(rise=rise):
                with self.assertRaises(NBTError) as caught:
                    BubbleLift(rise)
                self.assertIn("BubbleLift", str(caught.exception))
                self.assertIn(words, str(caught.exception))
        for rise in (True, 3.0, "3", None):
            with self.subTest(rise=rise):
                with self.assertRaises(TypeError) as caught:
                    BubbleLift(rise)
                self.assertIn("BubbleLift", str(caught.exception))
        self.assertEqual((BubbleLift(3).rise, BubbleLift(48).rise), (3, 48))
        self.assertEqual((BubbleLift.LEAST, BubbleLift.MOST,
                          BubbleLift.UNITS), (3, 48, (3, 4, 5)))

    def test_it_is_a_value(self):
        one = BubbleLift(4)
        self.assertEqual(one, BubbleLift(4))
        self.assertNotEqual(one, BubbleLift(5))
        self.assertEqual(hash(one), hash(BubbleLift(4)))
        self.assertIs(copy.copy(one), one)
        self.assertIs(copy.deepcopy(one), one)
        self.assertEqual(pickle.loads(pickle.dumps(one)), one)
        with self.assertRaises(AttributeError):
            one.rise = 5
        with self.assertRaises(AttributeError):
            del one._rise
        self.assertEqual(repr(one), "<BubbleLift rise=4>")
        self.assertEqual((one.hopper, one.chest, one.flow),
                         ((1, 4, 0), (1, 4, 1), (0, 5, 0)))

    def test_it_has_no_casing(self):
        # lamp_switch.lay reads rule.casing for its first line; the lift
        # has none, every block of it the mechanism's.
        for rise in (3, 48):
            with self.subTest(rise=rise):
                self.assertIsNone(BubbleLift(rise).casing)
        with self.assertRaises(AttributeError):
            BubbleLift(3).casing = "minecraft:stone"

    def test_describe_and_use_say_where_to_throw_and_the_sill(self):
        rule = BubbleLift(4)
        for text in (rule.describe(), rule.use()):
            with self.subTest(text=text[:30]):
                self.assertIn("within a block of it", text)
                self.assertIn("level or a little up", text)
                self.assertNotIn("two blocks out", text)
                self.assertIn("throw it again", text)
                self.assertIn("sill", text)
        self.assertIn("4 blocks", rule.describe())
        self.assertNotIn("\n", rule.use())

    def test_the_thrower_stands_under_the_cell_kept_clear_by_the_sill(self):
        # Every throw the game was given left the hand 0.3 to 0.9 north of
        # the sill's face: from the cell before the sill, never two out.
        x, y, z = BubbleLift.BEFORE_SILL
        self.assertEqual(BubbleLift.THROW_STAND, (x, -1, z))
        self.assertEqual(BubbleLift.THROW_STAND, (0, -1, -2))
        self.assertEqual(BubbleLift.SILL[2] - 1, z)

    def test_the_module_exports_its_rule(self):
        self.assertEqual(bubbles.__all__, ["BubbleLift"])


def placed(rise=3, frame=None, *, twin=False) -> Circuit:
    rule = BubbleLift(rise)
    made = rule.twin() if twin else rule.circuit()
    return made.turned(frame or Frame(AT, "south"))


class StandingTests(MachineSceneCase):
    """The placed lift laid over the stone scene as a plan, nothing
    written."""

    def setUp(self):
        super().setUp()
        patcher = mock.patch.object(captured, "UNITS", table())
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_its_water_is_contained_and_settled_and_the_twins(self):
        _, save = self.scene()
        frames = (Frame(AT, "south"), Frame(AT, "west", mirrored=True))
        for rise, twin in ((3, False), (4, False), (48, False), (3, True)):
            for frame in frames:
                with self.subTest(rise=rise, twin=twin, frame=frame):
                    cells = placed(rise, frame, twin=twin).world_cells()
                    found = contained(save, cells)
                    self.assertEqual((found.leaks, found.standing), ([], []))
                    self.assertEqual(settled(save, cells), [])

    def test_settled_names_a_column_off_its_floor(self):
        """The check can fail: the lift's columns over the twin's magma are
        unsettled, and a wall out is a leak."""
        _, save = self.scene()
        lift = placed(3)
        cells = dict(lift.world_cells())
        cells[lift.world_cell((0, 0, 0))] = BlockState(MAGMA)
        self.assertTrue(settled(save, cells))
        cells = dict(lift.world_cells())
        del cells[lift.world_cell((-1, 2, 0))]
        self.assertTrue(contained(save, cells).leaks)

    def test_the_sill_is_dry_and_unpowered_at_rest(self):
        for frame in (Frame(AT, "south"), Frame(AT, "east", mirrored=True)):
            with self.subTest(frame=frame):
                lift = placed(3, frame)
                cells = dict(lift.world_cells())
                sill = lift.world_cell(BubbleLift.SILL)
                state = cells[sill]
                self.assertEqual(
                    (state.name, state.properties["powered"],
                     state.properties["waterlogged"],
                     state.properties["open"]),
                    ("minecraft:iron_trapdoor", "false", "false", "false"))
                view = PlanView.of(cells)
                report = redstone.rest_state(view, [sill])
                self.assertEqual((report.faults, report.unjudged), ((), ()))
                self.assertEqual(report.judged, 1)
                whole = redstone.rest_state(view, list(cells))
                self.assertEqual((whole.faults, whole.jammed, whole.unjudged),
                                 ((), (), ()))

    def test_a_powered_sill_is_a_fault_at_rest(self):
        """The check can fail: a block of redstone under the sill leaves it
        stored unpowered, which its next update changes."""
        lift = placed(3)
        cells = dict(lift.world_cells())
        sill = lift.world_cell(BubbleLift.SILL)
        cells[(sill[0], sill[1] - 1, sill[2])] = BlockState(
            "minecraft:redstone_block")
        report = redstone.rest_state(PlanView.of(cells), [sill])
        self.assertEqual([fault.cell for fault in report.faults], [sill])

    def test_no_monster_spawns_in_its_claim(self):
        _, save = self.scene()
        for rise in (3, 5):
            with self.subTest(rise=rise):
                lift = placed(rise)
                claim = lift.claim()
                (x0, y0, z0), (x1, y1, z1) = lift.box()
                found = spawnable(save, (x0 - 1, y0 - 1, z0 - 1),
                                  (x1 + 1, y1 + 1, z1 + 1),
                                  overlay=lift.world_cells())
                self.assertEqual([s for s in found
                                  if (s.x, s.y, s.z) in claim], [])
                # Floored under the cell kept clear before the sill, that
                # cell is room on stone: the check reads the claim.
                floored = dict(lift.world_cells())
                floored[lift.world_cell((0, 0, -2))] = BlockState(
                    "minecraft:stone")
                found = spawnable(save, (x0 - 1, y0 - 1, z0 - 1),
                                  (x1 + 1, y1 + 1, z1 + 1), overlay=floored)
                self.assertIn(lift.world_cell(BubbleLift.BEFORE_SILL),
                              [(s.x, s.y, s.z) for s in found])


def run_verdicts(rise: int) -> dict:
    """Passes of the lift at ``rise`` at each of the eight frames, pinned
    to each turned layout's own digest: what the writer's tests patch
    ``proven.VERDICTS`` with. No number of the game's is in it."""
    rule = BubbleLift(rise)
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
            failed=None, rule=f"bubble_lift_{rise}", family="bubbles",
            placed=turned.placed_digest(), deterministic=True, launches=2,
            repeats=5, game=proven.GAME_VERSION,
            data_version=proven.DATA_VERSION))
    return {made.layout_digest(): tuple(found)}


class WriteTests(MachineSceneCase):

    def setUp(self):
        super().setUp()
        self.verdicts: dict = {}
        for name, value in (("VERDICTS", self.verdicts), ("PLAYED", {}),
                            ("CLASSES", {}), ("TILINGS", {})):
            patcher = mock.patch.object(proven, name, value, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)
        patcher = mock.patch.object(captured, "UNITS", table())
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_written_in_all_eight_frames_and_again_writing_nothing(self):
        rise = 3
        self.verdicts.update(run_verdicts(rise))
        for facing, mirrored in FRAMES:
            frame = Frame(AT, facing, mirrored=mirrored)
            with self.subTest(frame=frame):
                directory, save = self.scene()
                b = Builder(save)
                lift = BubbleLift(rise).turned(frame)
                result = b.machine(lift, walk=False)
                self.assertEqual(result.proof.level, "run",
                                 str(result.proof))
                self.assertEqual(result.written + result.already,
                                 5 * rise + 19)
                planned = lift.world_cells()
                self.assertEqual(
                    {cell: str(save.get_block(*cell).canonical())
                     for cell in planned},
                    {cell: str(state) for cell, state in planned.items()})
                self.assertEqual(lift.verify(save, at_rest=True), [])
                report = b.finish()
                self.assertEqual((report.machines, report.machines_not_at_rest,
                                  report.unsupported, report.machines_checked),
                                 ([], [], [], 1))
                save.save()
                before = regions(directory)
                save = MinecraftSave.load(directory)
                again = Builder(save).machine(lift, walk=False)
                self.assertEqual(again.written, 0)
                save.save()
                self.assertEqual(regions(directory), before)


if __name__ == "__main__":
    unittest.main()
