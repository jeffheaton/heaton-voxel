"""CrammingPen, the later track's group 14's cow pen (DESIGN.md section
4.2): a cell one wide and two high of glass, open above, over a hopper into
a chest, where the game culls the 25th cow.

* the rule as a value: its cells held to the design's table and to the
  prototype ``farm1`` ran; its ports, its net, its pens and its volume; its
  twin, the hopper turned away, apart; its circuit and digests in eight
  frames; ``crammed``'s steps and bounds; and its cases compiled through
  the probe, none positional and none a stage;
* the route its net names: ``redstone.item_routes`` reaching the chest in
  every frame and refusing the twin, ``unreached``;
* standing in the stone scene, nothing written: ``survey.spawnable`` lists
  no cell of its claim and ``survey.unsupported`` nothing of it;
* written by ``Builder.machine`` in the scene at ``proof="static"`` and at
  ``run`` over a verdict made here, the cull named not judged, and the twin
  refused at ``proof="static"``.

No verdict of the game's is read: the run write patches ``proven``'s tables
with passes made here, pinned to each turned layout. Nothing here starts
the game.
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
from heaton_voxel.craft import Builder  # noqa: E402
from heaton_voxel.craft import redstone  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.build.machines import pens, proven  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import HAND  # noqa: E402
from heaton_voxel.craft.build.machines.mixin import _PENS_ASPECT  # noqa: E402
from heaton_voxel.craft.build.machines.pens import CrammingPen  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FRAMES, Holds, Present, Snapshot, Spawn, Unchanged, Wait, Wake)
from heaton_voxel.craft.build.machines.stock import (  # noqa: E402
    BEEF, COW, LEATHER)
from heaton_voxel.craft.contents import Occupant  # noqa: E402
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.survey import spawnable, unsupported  # noqa: E402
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
STONE = "minecraft:stone"
CHEST = "minecraft:chest[facing=south,type=single,waterlogged=false]"
CRAMMING = "minecraft:max_entity_cramming"

#: Where the pen is stood: the floor block under its (0, 0, 0).
AT = (8, FLOOR, 8)

#: The doorstep the chest's port is walked to from: the floor block south
#: of the chest's stand.
DOORSTEP = (9, FLOOR, 10)


def design_cells(*, twin: bool = False) -> dict:
    """DESIGN.md 4.2's pen, written out here, each cell its state's text:
    the hopper into the chest, and glass round the cell two high."""
    found = {
        (0, 0, 0): ("minecraft:hopper[enabled=true,facing="
                    + ("west" if twin else "east") + "]"),
        (1, 0, 0): CHEST,
    }
    for up in (1, 2):
        for across, out in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            found[(across, up, out)] = GLASS
    return found


def farm1_cells() -> dict:
    """``farm1``'s ``pen()`` (``later/group14/proto/cases/farm.py``), read
    off its own table: the hopper at (2, 1, 2) into the chest at (3, 1, 2)
    and glass round (2, y, 2) at y 2 and 3, over a stone floor at y 0,
    moved to the rule's local cells (``up=0`` its y 1)."""
    found = {(2, 1, 2): "minecraft:hopper[enabled=true,facing=east]",
             (3, 1, 2): CHEST}
    for y in (2, 3):
        for x, z in ((1, 2), (3, 2), (2, 1), (2, 3)):
            found[(x, y, z)] = GLASS
    return {(x - 2, y - 1, z - 2): text for (x, y, z), text in found.items()}


def said(circuit) -> dict:
    return {cell: str(state.canonical())
            for cell, state in circuit.blocks.items()}


def canonical(cells: dict) -> dict:
    return {cell: str(BlockState.parse(text).canonical())
            for cell, text in cells.items()}


def frames() -> list:
    return [Frame((0, 0, 0), facing, mirrored=mirrored)
            for facing, mirrored in FRAMES]


def routes(placed) -> list:
    """``redstone.unreached_items`` over ``placed`` alone, its declared
    nets in world cells, as the writer asks it."""
    cells = dict(placed.world_cells())
    nets = [(net.name, tuple(placed.world_cell(cell) for cell in net.sources),
             tuple(placed.world_cell(cell) for cell in net.sinks))
            for net in placed.nets if net.kind == "items"]
    return redstone.unreached_items(PlanView.of(cells), nets,
                                    cells=sorted(cells))


class RuleTests(unittest.TestCase):

    def test_it_lays_the_design_table_and_farm1s_pen(self):
        made = CrammingPen().circuit()
        self.assertEqual(said(made), canonical(design_cells()))
        self.assertEqual(said(made), canonical(farm1_cells()))
        self.assertEqual(len(made.blocks), 10)
        (x0, y0, z0), (x1, y1, z1) = made.at(0, 0, 0).box()
        self.assertEqual((x1 - x0 + 1, y1 - y0 + 1, z1 - z0 + 1), (3, 4, 3))
        self.assertEqual(len(made.blocks) + len(made.volume), 13)

    def test_it_holds_no_redstone_and_no_entity(self):
        made = CrammingPen().circuit()
        self.assertEqual(sorted({part.kind for part in made.parts}),
                         ["block", "chest", "hopper"])
        self.assertFalse(any("redstone" in state.name or "repeater" in state.name
                             or "comparator" in state.name
                             for state in made.blocks.values()))
        self.assertEqual(dict(made.occupants), {})
        self.assertEqual((made.strokes, made.flights, made.tiles, made.needs),
                         ((), (), None, ()))
        self.assertFalse(hasattr(CrammingPen(), "stages"))

    def test_its_ports_net_pens_and_volume(self):
        made = CrammingPen().circuit()
        ports = made.ports
        self.assertEqual(sorted(ports), ["chest", "herd"])
        herd, chest = ports["herd"], ports["chest"]
        self.assertEqual((herd.cell, herd.face, herd.kind),
                         (CrammingPen.HOPPER, "up", "entity_in"))
        self.assertEqual((chest.cell, chest.face, chest.kind, chest.stand),
                         (CrammingPen.CHEST, "south", HAND,
                          CrammingPen.CHEST_STAND))
        (net,) = made.nets
        self.assertEqual((net.name, net.kind, net.sources, net.sinks),
                         ("drops", "items", (CrammingPen.HOPPER,),
                          (CrammingPen.CHEST,)))
        self.assertEqual(dict(made.volume), {(0, 1, 0): "clear",
                                             (0, 2, 0): "clear",
                                             (0, 3, 0): "clear"})
        self.assertEqual(CrammingPen.OVER, (0, 3, 0))
        self.assertEqual(dict(made.pens), {(0, 0, 0): COW, (0, 1, 0): COW,
                                           (0, 2, 0): COW})

    def test_the_twin_is_the_hopper_turned_away(self):
        rule = CrammingPen()
        made, twin = rule.circuit(), rule.twin()
        self.assertEqual(said(twin), canonical(design_cells(twin=True)))
        self.assertEqual({cell for cell in made.blocks
                          if made.blocks[cell] != twin.blocks[cell]},
                         {CrammingPen.HOPPER})
        self.assertNotEqual(made.layout_digest(), twin.layout_digest())
        self.assertEqual((made.name, twin.name),
                         ("cramming pen", "cramming pen, its hopper turned away"))
        self.assertEqual(dict(twin.pens), dict(made.pens))

    def test_its_circuit_and_digests_in_eight_frames(self):
        rule = CrammingPen()
        placed, twins = set(), set()
        for frame in frames():
            with self.subTest(frame=frame):
                turned = rule.circuit().turned(frame)
                twin = rule.twin().turned(frame)
                self.assertEqual(len(turned.world_cells()), 10)
                self.assertEqual(turned.layout_digest(),
                                 rule.circuit().layout_digest())
                self.assertEqual(rule.turned(frame), turned)
                placed.add(turned.placed_digest())
                twins.add(twin.placed_digest())
        self.assertEqual(len(placed), 8)
        self.assertEqual(len(twins), 8)
        self.assertFalse(placed & twins)
        self.assertEqual(rule.at(3, 64, -5), rule.circuit().at(3, 64, -5))

    def test_crammed_steps_and_bounds(self):
        (crammed,) = CrammingPen().scenarios()
        self.assertEqual(crammed.name, "crammed")
        self.assertEqual(CrammingPen().twin_scenarios(), (crammed,))
        steps = crammed.steps
        self.assertEqual([type(step) for step in steps],
                         [Snapshot, Wake, Unchanged, Spawn, Wait, Present,
                          Holds, Spawn, Present, Wait, Present, Holds, Holds])
        herd, one = steps[3], steps[7]
        cow = Occupant.cow().summon()
        self.assertEqual((herd.at, herd.count, herd.free_will, herd.nbt),
                         (CrammingPen.FLOOR, 24, False, Spawn("x", (0, 0, 0), cow).nbt))
        self.assertEqual((one.at, one.count, one.free_will),
                         (CrammingPen.FLOOR, 1, False))
        self.assertEqual(steps[4].ticks, 200)
        self.assertEqual(steps[9].ticks, 200)
        counts = {step.name: step for step in steps
                  if isinstance(step, Present)}
        self.assertEqual(sorted(counts), ["culled", "herd_lives", "stays"])
        for step in counts.values():
            self.assertEqual((step.what, step.low, step.high, step.count),
                             (COW, CrammingPen.LOW, CrammingPen.HIGH, 24))
        self.assertEqual(counts["culled"].within, 600)
        self.assertEqual((counts["herd_lives"].within, counts["stays"].within),
                         (0, 0))
        held = {step.name: step for step in steps if isinstance(step, Holds)}
        self.assertEqual((held["none_yet"].item, held["none_yet"].count),
                         (BEEF, 0))
        self.assertEqual((held["beef"].item, held["beef"].at_least,
                          held["beef"].at_most), (BEEF, 1, 3))
        self.assertEqual((held["leather"].item, held["leather"].at_least,
                          held["leather"].at_most), (LEATHER, 0, 2))
        for step in held.values():
            self.assertEqual(step.at, CrammingPen.CHEST)
        self.assertEqual(crammed.plan.leaves, ("minecraft:item",))
        self.assertTrue(crammed.entities)
        self.assertGreater(counts["culled"].within, max(CrammingPen.CULLED))

    def test_the_cull_is_read_by_its_spread_and_window_never_a_measure(self):
        # The cull's tick is chance, so the family's run records it as a
        # measure only where a frame's copies happened to agree; what is
        # held is each record's spread inside the scenario's window, and
        # CULLED is the spread over every record of the rule. The fixture
        # is vendored, so a missing one fails here rather than skipping.
        import json
        path = os.path.join(_ROOT, "fixtures", "machines", "pens.json")
        with open(path, encoding="utf-8") as f:
            records = json.load(f)["cases"]
        (crammed,) = CrammingPen().scenarios()
        window = {step.name: step for step in crammed.steps
                  if isinstance(step, Present)}["culled"].within
        rules = [r for r in records if r.get("rule") == "cramming_pen"]
        self.assertEqual(len(rules), 8)
        spreads = []
        for record in rules:
            low, high = record["spread"]["culled"]
            self.assertLessEqual(1, low)
            self.assertLessEqual(low, high)
            self.assertLessEqual(high, window)
            spreads.append((low, high))
        self.assertEqual((min(low for low, _ in spreads),
                          max(high for _, high in spreads)),
                         CrammingPen.CULLED)
        low, high = CrammingPen.CULLED
        self.assertLessEqual(1, low)
        self.assertLessEqual(low, high)
        self.assertLess(high, window)

    def test_its_cases_compile_none_positional_none_a_stage(self):
        rule = CrammingPen()
        cases = []
        for name, circuit, scenarios, expect in rule.cases():
            cases += pm.compile_circuit_cases(name, "pens", circuit,
                                              scenarios, expect=expect)
        self.assertEqual(len(cases), 16)
        self.assertEqual(sorted({case.rule for case in cases}),
                         ["cramming_pen", "cramming_pen_twin"])
        self.assertFalse(any(case.positional for case in cases))
        self.assertFalse(any(pm.is_stage(case) for case in cases))
        self.assertEqual(pm.stage_faults(cases), [])
        self.assertEqual([expect for *_, expect in rule.cases()],
                         ["pass", "fail"])

    def test_a_value(self):
        rule = CrammingPen()
        self.assertEqual(rule, CrammingPen())
        self.assertEqual(hash(rule), hash(CrammingPen()))
        self.assertIs(copy.copy(rule), rule)
        self.assertIs(copy.deepcopy(rule), rule)
        self.assertEqual(pickle.loads(pickle.dumps(rule)), rule)
        self.assertIsNone(rule.casing)
        self.assertIs(rule.circuit(), CrammingPen().circuit())
        with self.assertRaises(AttributeError):
            rule.casing = None
        with self.assertRaises(AttributeError):
            rule.hopper = (0, 0, 0)
        with self.assertRaises(TypeError):
            CrammingPen(24)
        self.assertNotIn("\n", rule.use())
        described = rule.describe()
        for piece in ("chance", "calf", "by hand", "wheat",
                      "max_entity_cramming"):
            self.assertIn(piece, described)
        self.assertEqual(pens.__all__, ["CrammingPen"])


class RouteTests(unittest.TestCase):

    def test_item_routes_reach_the_chest_in_every_frame(self):
        for frame in frames():
            with self.subTest(frame=frame):
                self.assertEqual(routes(CrammingPen().circuit().turned(frame)),
                                 [])

    def test_item_routes_refuse_the_twin_unreached(self):
        for frame in frames():
            with self.subTest(frame=frame):
                twin = CrammingPen().twin().turned(frame)
                found = routes(twin)
                unreached = [f for f in found if f.kind == "unreached"]
                self.assertEqual([f.cell for f in unreached],
                                 [twin.world_cell(CrammingPen.CHEST)])
                self.assertIn("where it finds no container",
                              unreached[0].reason)


def placed(frame=None, *, twin=False):
    rule = CrammingPen()
    made = rule.twin() if twin else rule.circuit()
    return made.turned(frame or Frame(AT, "south"))


class StandingTests(MachineSceneCase):
    """The placed pen laid over the stone scene as a plan, nothing
    written."""

    def test_no_monster_spawns_in_its_claim(self):
        _, save = self.scene()
        for frame in (Frame(AT, "south"), Frame(AT, "west", mirrored=True)):
            with self.subTest(frame=frame):
                pen = placed(frame)
                (x0, y0, z0), (x1, y1, z1) = pen.box()
                found = spawnable(save, (x0 - 1, y0 - 1, z0 - 1),
                                  (x1 + 1, y1 + 1, z1 + 1),
                                  overlay=pen.world_cells())
                claim = pen.claim()
                self.assertEqual([s for s in found
                                  if (s.x, s.y, s.z) in claim], [])

    def test_a_spawn_floor_in_the_cell_would_be_found(self):
        # The test can fail: stone for the hopper makes the cell a floor.
        _, save = self.scene()
        pen = placed()
        cells = dict(pen.world_cells())
        cells[pen.world_cell(CrammingPen.HOPPER)] = BlockState(STONE)
        (x0, y0, z0), (x1, y1, z1) = pen.box()
        found = spawnable(save, (x0 - 1, y0 - 1, z0 - 1),
                          (x1 + 1, y1 + 1, z1 + 1), overlay=cells)
        self.assertIn(pen.world_cell(CrammingPen.FLOOR),
                      [(s.x, s.y, s.z) for s in found])

    def test_nothing_of_it_is_unsupported(self):
        _, save = self.scene()
        pen = placed()
        (x0, y0, z0), (x1, y1, z1) = pen.box()
        found = unsupported(save, (x0 - 1, y0 - 1, z0 - 1),
                            (x1 + 1, y1 + 1, z1 + 1),
                            overlay=pen.world_cells())
        self.assertEqual(found, [])


def run_verdicts(circuit, rule: str) -> dict:
    """Passes of ``crammed`` for ``circuit`` at each of the eight frames,
    at every site, as a layout holding no dust is judged, pinned to each
    turned layout's own digest: what the run write patches
    ``proven.VERDICTS`` with. No number of the game's is in it."""
    scenarios = CrammingPen().scenarios()
    found = []
    for frame in frames():
        found.append(proven.Verdict(
            facing=frame.facing, mirrored=frame.mirrored, outcome="pass",
            classes=proven.ALL_CLASSES, seams=frozenset(), positional=False,
            scenarios=tuple(s.name for s in scenarios),
            scenario_digests=tuple(s.digest() for s in scenarios),
            failed=None, rule=rule, family="pens",
            placed=circuit.turned(frame).placed_digest(), deterministic=False,
            launches=2, repeats=5, game=proven.GAME_VERSION,
            data_version=proven.DATA_VERSION))
    return {circuit.layout_digest(): tuple(found)}


class WriterTests(MachineSceneCase):
    """``Builder.machine`` over the pen in the stone scene."""

    def setUp(self):
        super().setUp()
        self.verdicts: dict = {}
        for name, table in (("VERDICTS", self.verdicts), ("PLAYED", {}),
                            ("CLASSES", {}), ("TILINGS", {}), ("STAGED", {})):
            patcher = mock.patch.object(proven, name, table, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)

    def write(self, made, frame=None, **given):
        directory, save = self.scene()
        b = Builder(save)
        pen = made.turned(frame or Frame(AT, "south"))
        given.setdefault("doorstep", DOORSTEP)
        return directory, save, b, pen, b.machine(pen, **given)

    def assert_cull_not_judged(self, result):
        cull = [entry for entry in result.unjudged if CRAMMING in entry]
        self.assertEqual(len(cull), 1, result.unjudged)
        self.assertIn("its pen culls where more than 24 mobs meet, at random "
                      "(LivingEntity.pushEntities), which nothing here runs",
                      cull[0])
        self.assertIn(_PENS_ASPECT, result.unjudged)

    def test_written_at_static_the_cull_named_not_judged(self):
        directory, save, b, pen, result = self.write(
            CrammingPen().circuit(), proof="static")
        self.assertEqual(result.proof.level, "static")
        self.assertEqual(result.written + result.already, 10)
        self.assert_cull_not_judged(result)
        self.assertEqual(result.livestock, 0)
        done = b.finish()
        self.assertEqual((done.machines, done.machines_not_at_rest), ([], []))
        self.assertEqual(pen.verify(save, at_rest=True), [])

    def test_written_at_run_on_its_verdicts(self):
        made = CrammingPen().circuit()
        self.verdicts.update(run_verdicts(made, "cramming_pen"))
        for frame in (Frame(AT, "south"), Frame(AT, "east", mirrored=True)):
            with self.subTest(frame=frame):
                directory, save, b, pen, result = self.write(made, frame)
                self.assertEqual(result.proof.level, "run", str(result.proof))
                self.assertEqual(result.proof.staged, ())
                self.assert_cull_not_judged(result)

    def test_not_at_run_without_a_verdict(self):
        directory, save = self.scene()
        save.save()
        before = regions(directory)
        b = Builder(save)
        drawn = b.rng.getstate()
        with self.assertRaises(Refused):
            b.machine(placed(), doorstep=DOORSTEP)
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)

    def test_the_twin_is_refused_at_static_unreached(self):
        directory, save = self.scene()
        save.save()
        before = regions(directory)
        b = Builder(save)
        drawn = b.rng.getstate()
        with self.assertRaises(Refused) as caught:
            b.machine(placed(twin=True), proof="static", doorstep=DOORSTEP)
        faults = "\n".join(str(f) for f in caught.exception.faults)
        self.assertIn("unreached: items from", faults)
        self.assertIn("never the chest", faults)
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)

    def test_a_block_over_the_pen_is_refused(self):
        # Open above, held: the cell over the pen is kept clear, so a block
        # somebody laid there stops the write, nothing written.
        directory, save = self.scene()
        pen = placed()
        x, y, z = pen.world_cell(CrammingPen.OVER)
        save.set_block(x, y, z, "minecraft:oak_planks")
        save.save()
        before = regions(directory)
        b = Builder(save)
        drawn = b.rng.getstate()
        with self.assertRaises(Refused) as caught:
            b.machine(pen, proof="static", doorstep=DOORSTEP)
        self.assertIn(f"{(x, y, z)} holds minecraft:oak_planks, in the "
                      f"space the machine keeps clear", str(caught.exception))
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)

    def stocked(self):
        directory, save = self.scene()
        pen = placed()
        for cell in pen.world_pens():
            if cell != pen.world_cell(CrammingPen.HOPPER):
                self.assertTrue(save.spawn_entity(
                    COW, cell[0] + 0.5, float(cell[1]), cell[2] + 0.5))
        return directory, save, pen

    def test_cows_in_the_pen_are_left_and_counted_at_run(self):
        self.verdicts.update(run_verdicts(CrammingPen().circuit(),
                                          "cramming_pen"))
        directory, save, pen = self.stocked()
        b = Builder(save)
        result = b.machine(pen, doorstep=DOORSTEP)
        self.assertEqual(result.proof.level, "run")
        self.assertEqual(result.livestock, 2)
        self.assert_cull_not_judged(result)
        done = b.finish()
        self.assertEqual((done.machines, done.machines_not_at_rest), ([], []))

    def test_a_stocked_pen_is_not_written_at_static(self):
        # The signal model judges no entity where the game looks for a
        # container entity (redstone.item_routes), so the cows over the
        # hopper leave its route unjudged, which proof="static" refuses.
        directory, save, pen = self.stocked()
        save.save()
        before = regions(directory)
        b = Builder(save)
        drawn = b.rng.getstate()
        with self.assertRaises(Refused) as caught:
            b.machine(pen, proof="static", doorstep=DOORSTEP)
        self.assertIn("where the game looks for a container entity",
                      str(caught.exception))
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)


if __name__ == "__main__":
    unittest.main()
