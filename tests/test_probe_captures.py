"""The capture family of tools/probe_machines.py, gate 10 and the table.

A water rule lays only its sources, and the game makes the water: the
family ``captures`` runs each rule of ``CAPTURE_RULES`` that way, gate 10
holds what the game settled, and the run writes the capture fixture
(``fixtures/machines/captured/captures.json``) and the table
``heaton_voxel/craft/build/machines/captured.py`` -- and nothing else,
never a family fixture and never ``proven.py``. Every other run that
compiles a rule reading captured water is refused before its launch until
the capture names its game and driver.

Nothing here starts Java. The rules are a stub, a trough of glass whose
water the test plays the game for -- and SpawnerGrinder's sump, one real
rule's capture taken through gate 10 the same way -- and the results are
written by hand in the driver's format, as
``tests/test_probe_machines.py`` writes them.
"""

from __future__ import annotations

import ast
import contextlib
import importlib
import io
import json
import os
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

from heaton_voxel.blocks import BlockState
from heaton_voxel.craft import block_registry
from heaton_voxel.craft.block_facts import holds_water
from heaton_voxel.craft.build.machines import scenario as sc
from heaton_voxel.craft.build.machines.grinder import SpawnerGrinder
from heaton_voxel.craft.build.machines.layout import layout_digest
from heaton_voxel.craft.build.machines.scenario import (
    FRAMES, Drop, Scenario, Snapshot, Unchanged, Wake)
from heaton_voxel.craft.geometry import Frame
from heaton_voxel.schem import Schematic

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_TOOLS = os.path.join(_ROOT, "tools")


def _load(name: str):
    sys.path.insert(0, _TOOLS)
    try:
        return importlib.import_module(name)
    finally:
        sys.path.remove(_TOOLS)


pm = _load("probe_machines")
gh = _load("game_harness")

DV = 5141
VERSION = {"id": "26.4.1", "world_version": 5141,
           "pack_version": {"data_major": 129, "data_minor": 0}}
GLASS = "minecraft:glass"
SOURCE = "minecraft:water[level=0]"
FLOW = "minecraft:water[level=1]"
END = "minecraft:water[level=7]"
AIR = "minecraft:air"


@contextlib.contextmanager
def quiet():
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        yield out


class Tiles(SimpleNamespace):
    """Tiles as the probe reads them."""


class TroughCircuit:
    """A sources circuit as the probe reads one: a channel of glass along
    x, ``count`` copies two cells long of two glass floor blocks and two
    cells kept clear, between a head -- an end wall -- and a tail -- a
    source on glass, a cell kept clear past it and a back wall. Placed by a
    frame whose origin is the floor block under local ``(0, 0, 0)``.
    ``twin`` turns the source round to the head's end: another layout,
    untiled."""

    def __init__(self, count, twin=False, frame=None):
        self.count, self.twin, self.frame = count, twin, frame
        cells = {(-1, 0, 0): GLASS}
        volume = []
        for k in range(count):
            for x in (2 * k, 2 * k + 1):
                cells[(x, -1, 0)] = GLASS
                volume.append((x, 0, 0))
        tail = 2 * count
        cells.update({(tail, -1, 0): GLASS, (tail, 0, 0): SOURCE,
                      (tail + 1, -1, 0): GLASS, (tail + 2, 0, 0): GLASS})
        volume.append((tail + 1, 0, 0))
        if twin:
            cells[(-1, 0, 0)] = SOURCE
            cells[(-2, 0, 0)] = GLASS
            cells[(tail, 0, 0)] = GLASS
            cells[(tail + 2, 0, 0)] = GLASS
        self.cells = {cell: BlockState.parse(text).canonical()
                      for cell, text in cells.items()}
        self.volume = tuple(volume)
        self.tiles = None if twin else Tiles(
            count=count, step=(2, 0, 0),
            unit=((0, -1, 0), (1, -1, 0), (0, 0, 0), (1, 0, 0)),
            tail=((tail, -1, 0), (tail, 0, 0), (tail + 1, -1, 0), (tail + 1, 0, 0),
                  (tail + 2, 0, 0)),
            items=())

    def turned(self, frame):
        return TroughCircuit(self.count, self.twin, frame)

    def world_cell(self, cell):
        x, y, z = self.frame.cell(*cell)
        return (x, y + 1, z)

    def world_cells(self) -> dict:
        return {self.world_cell(cell): self.frame.state(state).canonical()
                for cell, state in self.cells.items()}

    def box(self):
        cells = list(self.world_cells()) + [self.world_cell(c) for c in self.volume]
        return (tuple(min(c[i] for c in cells) for i in range(3)),
                tuple(max(c[i] for c in cells) for i in range(3)))

    def to_schematic(self, data_version):
        low, high = self.box()
        size = [top - bottom + 1 for bottom, top in zip(low, high)]
        layout = Schematic.new(*size, data_version, fill="minecraft:structure_void")
        for cell in self.volume:
            x, y, z = self.world_cell(cell)
            layout.set_block(x - low[0], y - low[1], z - low[2], AIR)
        for (x, y, z), state in self.world_cells().items():
            layout.set_block(x - low[0], y - low[1], z - low[2], state)
        return layout

    def layout_digest(self):
        return layout_digest(self.cells)

    def placed_digest(self):
        return layout_digest(self.world_cells())

    def tiling_digest(self):
        return "e" * 64

    def placed_tiling_digest(self):
        return f"{self.frame.facing}{self.frame.mirrored}".ljust(64, "0")[:64]

    def water(self) -> dict:
        """What the game makes of the sources, local: every cell of every
        copy a flow, and the cell past the source the source's edge; the
        twin's source runs into its first copy alone."""
        if self.twin:
            return {(0, 0, 0): END}
        found = {}
        for k in range(self.count):
            found[(2 * k, 0, 0)] = FLOW
            found[(2 * k + 1, 0, 0)] = FLOW
        found[(2 * self.count + 1, 0, 0)] = END
        return found


def capture_scenario(circuit) -> Scenario:
    changes = len(circuit.water())
    return Scenario("capture", (Wake(settle=40 * circuit.count + 20, changes=changes),
                                Snapshot(pm.CAPTURE_SNAPSHOT), Wake(settle=40),
                                Unchanged(pm.CAPTURE_SNAPSHOT, name="rewoken")))


class Trough:
    """A capture rule, as ``CAPTURE_RULES`` names one: its ``captures()`` a
    classmethod giving each sample's sources and its twin's."""

    COUNTS = (1, 2, 3)

    @classmethod
    def captures(cls):
        out = []
        for count in cls.COUNTS:
            circuit = TroughCircuit(count)
            out.append((f"trough_{count}.capture", circuit, capture_scenario(circuit),
                        "pass"))
        twin = TroughCircuit(1, twin=True)
        out.append(("trough_twin.capture", twin, capture_scenario(twin), "pass"))
        return out


FAKE = SimpleNamespace(Trough=Trough)
RULES = (("fake_troughs", "Trough"),)
_REAL_MODULE = pm._module


def fake_module(name):
    return FAKE if name == "fake_troughs" else _REAL_MODULE(name)


@contextlib.contextmanager
def troughs():
    """``CAPTURE_RULES`` the trough alone."""
    with mock.patch.object(pm, "CAPTURE_RULES", RULES), \
            mock.patch.object(pm, "_module", fake_module):
        yield


def capture_cases():
    with troughs(), quiet():
        return pm.capture_cases(DV)


def circuit_of(case) -> TroughCircuit:
    count = int(case.rule.split("_")[1].split(".")[0]) if "twin" not in case.rule else 1
    return TroughCircuit(count, twin="twin" in case.rule)


def layout_cell(case, local) -> tuple:
    """The layout cell of a local one: what ``pm.local_cell`` undoes."""
    origin = pm._LOCAL_ORIGINS[case.id]
    x, y, z = Frame((0, 0, 0), case.facing, mirrored=case.mirrored).cell(*local)
    return (x + origin[0], y + origin[1], z + origin[2])


def snapshot(texts, tick) -> dict:
    palette, cells, seen = [], [], {}
    for text in texts:
        if text not in seen:
            seen[text] = len(palette)
            palette.append(text)
        cells.append(seen[text])
    return {"tick": tick, "palette": palette, "cells": cells, "block_entities": {}}


def box(case, changes) -> list:
    texts = pm.placement_expectation(case)
    width, _, length = pm._structure_size(case)
    for (x, y, z), text in changes.items():
        texts[(y + 1) * width * length + (z + 1) * width + (x + 1)] = text
    return texts


def capture_copy(case, reference, label, water=None):
    """One copy of a capture case as the driver writes it: the water
    ``water`` (local, the circuit's own by default) made in the first wake,
    nothing in the second."""
    water = circuit_of(case).water() if water is None else water
    placed = pm.placement_expectation(case)
    changes = {layout_cell(case, cell): state for cell, state in water.items()}
    width, _, length = pm._structure_size(case)
    immediate = [{"at": list(cell), "was": placed[(cell[1] + 1) * width * length
                                                  + (cell[2] + 1) * width + cell[0] + 1],
                  "now": state} for cell, state in sorted(changes.items())]
    settle = case.scenario.steps[0].settle
    settled = snapshot(box(case, changes), settle)
    at = [r - c - 1 for r, c in zip(reference, case.reference)]
    return {"label": label, "at": at, "reference": list(reference),
            "hash": sc.position_hash(*reference),
            "set_order": list(sc.wire_set_order(*reference)), "occupied_before": 0,
            "events": [{"tick": 0, "op": "wake", "immediate": immediate, "settle": [],
                        "pending": 0},
                       {"tick": settle, "op": "wake", "immediate": [], "settle": [],
                        "pending": 0}],
            "snapshots": {"_placed": snapshot(box(case, {}), 0),
                          pm.CAPTURE_SNAPSHOT: settled,
                          "_unchanged_3": snapshot(box(case, changes), settle + 40)},
            "samples": {}}


REFERENCE = (8, 5, 8)


def judged(case, *waters):
    """``case`` judged over one copy for each of ``waters`` (the circuit's
    own water where none is given)."""
    copies = [capture_copy(case, REFERENCE, f"c{i:03d}", water)
              for i, water in enumerate(waters or (None,))]
    return pm.judge(case, [(1, 1, {"copies": copies})])


class GateTenTests(unittest.TestCase):
    """Gate 10 over captures judged from hand-written copies."""

    @classmethod
    def setUpClass(cls):
        cls.cases = capture_cases()
        cls.clean = {case.id: judged(case) for case in cls.cases}

    def judgments(self, **changed):
        """Every case's clean judgment, ``changed`` ``{case id: judgment}``
        put in their place."""
        found = dict(self.clean)
        found.update(changed)
        return [found[case.id] for case in self.cases]

    def find(self, rule, frame=FRAMES[0]):
        return next(case for case in self.cases
                    if case.rule == rule and (case.facing, case.mirrored) == frame)

    def test_the_family_is_each_capture_in_eight_frames(self):
        self.assertEqual(len(self.cases), 4 * 8)
        self.assertEqual({case.family for case in self.cases}, {pm.CAPTURES})
        self.assertEqual({(case.facing, case.mirrored) for case in self.cases},
                         set(FRAMES))

    def test_a_clean_capture_passes_and_makes_one_unit_a_tiling(self):
        for judgment in self.clean.values():
            self.assertEqual(judgment.verdict, "pass", judgment.failures)
        faults, units = pm.capture_faults(self.judgments())
        self.assertEqual(faults, [])
        self.assertEqual(len(units), 2)
        first = self.find("trough_1.capture")
        twin = self.find("trough_twin.capture")
        self.assertEqual(units[first.pin], pm.CaptureUnit(
            "Trough", (2, 0, 0), (1, 2, 3),
            {(0, 0, 0): FLOW, (1, 0, 0): FLOW, (3, 0, 0): END}))
        self.assertEqual(units[twin.pin], pm.CaptureUnit("Trough", None, (),
                                                         {(0, 0, 0): END}))
        self.assertEqual(pm.gate10_line(len(self.cases), len(units)),
                         "gate 10: 32 captures, 2 units")

    def test_a_wet_margin_is_refused(self):
        case = self.find("trough_1.capture")
        water = dict(circuit_of(case).water())
        water[(-2, 0, 0)] = END  # past the end wall: the margin
        judgment = judged(case, water)
        faults, _ = pm.capture_faults(self.judgments(**{case.id: judgment}))
        self.assertIn("gate 10: Trough_1.capture (south) capture: the margin cell "
                      "(-2, 0, 0) holds minecraft:water[level=7]: the water left the "
                      "layout", [fault.replace("trough", "Trough") for fault in faults])
        # Its wake changed a cell more than the capture's count, too.
        self.assertTrue(any("is fail" in fault for fault in faults), faults)

    def test_water_where_the_layout_laid_a_block_is_refused(self):
        case = self.find("trough_2.capture")
        water = dict(circuit_of(case).water())
        water[(0, -1, 0)] = FLOW  # the glass floor
        faults, _ = pm.capture_faults(self.judgments(**{case.id: judged(case, water)}))
        self.assertTrue(any("(0, -1, 0) holds minecraft:water[level=1], where the layout "
                            "laid minecraft:glass, which is neither air nor a source"
                            in fault for fault in faults), faults)

    def test_a_frame_that_is_not_frame_zeros_turn_is_refused(self):
        case = self.find("trough_2.capture", ("west", True))
        water = dict(circuit_of(case).water())
        water[(1, 0, 0)] = END
        faults, _ = pm.capture_faults(self.judgments(**{case.id: judged(case, water)}))
        self.assertEqual(len(faults), 1, faults)
        self.assertIn("west, mirrored", faults[0])
        self.assertIn(f"left {END} at (1, 0, 0), where frame 0's turned leaves {FLOW}",
                      faults[0])

    def test_two_traces_are_refused(self):
        case = self.find("trough_1.capture", ("north", False))
        water = dict(circuit_of(case).water())
        water[(0, 0, 0)] = END
        judgment = judged(case, None, water)
        self.assertEqual(len(judgment.traces), 2)
        faults, _ = pm.capture_faults(self.judgments(**{case.id: judgment}))
        self.assertEqual(len(faults), 1, faults)
        self.assertIn("left 2 traces, and a capture leaves one", faults[0])

    def test_a_count_that_is_not_its_unit_tiled_is_refused(self):
        for rule, cell in (("trough_3.capture", (4, 0, 0)), ("trough_2.capture", (3, 0, 0))):
            with self.subTest(rule=rule):
                case = self.find(rule)
                water = dict(circuit_of(case).water())
                water[cell] = END
                faults, _ = pm.capture_faults(
                    self.judgments(**{case.id: judged(case, water)}))
                # Every other frame is held to frame 0, so the frame-0 case
                # of the count alone moves its own frames' turn as well.
                tiled = [fault for fault in faults if "tiled" in fault]
                self.assertEqual(len(tiled), 1, faults)
                self.assertIn(f"left {END} at {pm._cell_text(cell)}", tiled[0])

    def recompile_after(self):
        """Compile the troughs again once a test that compiled them its own
        way is done, so the side tables hold the class's own cases."""
        self.addCleanup(capture_cases)

    def test_a_tiling_digest_that_moves_with_the_count_is_refused(self):
        # A head or tail that says something of its count: three tilings
        # of one step and unit, each of which alone would be a unit nobody
        # compares.
        self.recompile_after()
        with mock.patch.object(TroughCircuit, "tiling_digest",
                               lambda circuit: f"{circuit.count}".ljust(64, "e")):
            cases = capture_cases()
            judgments = [judged(case) for case in cases]
        faults, units = pm.capture_faults(judgments)
        self.assertEqual(len(faults), 1, faults)
        self.assertIn("gate 10: Trough's captures of one step and unit name 3 tiling "
                      "digests (1eeeeeeeeeee at 1; 2eeeeeeeeeee at 2; 3eeeeeeeeeee at "
                      "3): its head or tail differs by count", faults[0])
        self.assertEqual(sorted(unit.counts for unit in units.values()),
                         [(), (1, 2, 3)])
        # And the water is still held: count 3's, not count 1's tiled.
        with mock.patch.object(TroughCircuit, "tiling_digest",
                               lambda circuit: f"{circuit.count}".ljust(64, "e")):
            cases = capture_cases()
            judgments = []
            for case in cases:
                if case.rule == "trough_3.capture":
                    water = dict(circuit_of(case).water())
                    water[(4, 0, 0)] = END
                    judgments.append(judged(case, water))
                else:
                    judgments.append(judged(case))
        faults, _ = pm.capture_faults(judgments)
        self.assertEqual(len(faults), 2, faults)

    def test_the_least_counts_own_copies_must_be_its_first(self):
        # Captured at 2 and 3, never at 1: the table keeps copy 0 of the
        # least capture, so copy 1 must agree with it.
        self.recompile_after()
        with mock.patch.object(Trough, "COUNTS", (2, 3)):
            cases = capture_cases()
        judgments = []
        for case in cases:
            if case.rule == "trough_2.capture" and (case.facing, case.mirrored) \
                    == FRAMES[0]:
                water = dict(circuit_of(case).water())
                water[(2, 0, 0)] = END  # copy 1's first cell
                judgments.append(judged(case, water))
            else:
                judgments.append(judged(case))
        faults, _ = pm.capture_faults(judgments)
        self.assertIn("gate 10: trough_2.capture (south) at 2 left "
                      "minecraft:water[level=7] at (2, 0, 0), where its first copy, "
                      "tiled, leaves minecraft:water[level=1]", faults)
        clean = [judged(case) for case in cases]
        faults, units = pm.capture_faults(clean)
        self.assertEqual(faults, [])
        self.assertIn((2, 3), [unit.counts for unit in units.values()])

    def test_a_tail_moves_on_with_the_count(self):
        tiles = TroughCircuit(1).tiles
        one = {(0, 0, 0): FLOW, (1, 0, 0): FLOW, (3, 0, 0): END, (-1, 0, 0): GLASS}
        self.assertEqual(pm.tiled_capture(one, tiles, 3), {
            (0, 0, 0): FLOW, (1, 0, 0): FLOW, (2, 0, 0): FLOW, (3, 0, 0): FLOW,
            (4, 0, 0): FLOW, (5, 0, 0): FLOW, (7, 0, 0): END, (-1, 0, 0): GLASS})

    def test_a_capture_that_fails_is_refused(self):
        case = self.find("trough_1.capture", ("east", False))
        judgment = judged(case, {})  # no water made: the wake changed none
        self.assertEqual(judgment.verdict, "fail")
        faults, _ = pm.capture_faults(self.judgments(**{case.id: judgment}))
        self.assertTrue(any("is fail, and a capture must pass" in f for f in faults), faults)


class TableTests(unittest.TestCase):
    """The composed ``captured.py``: data alone, read back before it is
    written."""

    UNITS = {"a" * 64: pm.CaptureUnit("Trough", (2, 0, 0), (1, 2, 3), {
        (0, 0, 0): FLOW, (1, 0, 0): FLOW, (3, 0, 0): END, (0, 1, 0): "minecraft:water[level=8]"}),
        "b" * 64: pm.CaptureUnit("Lift", (0, 1, 0), (1, 2, 3), {
            (0, 1, 0): "minecraft:bubble_column[drag=false]"}),
        "c" * 64: pm.CaptureUnit("Trough", None, (), {(0, 0, 0): END})}

    def test_the_table_reads_back(self):
        text = pm.compose_captured("26.4.1", self.UNITS)
        self.assertEqual(pm.captured_readback_faults(text, "26.4.1", self.UNITS), [])

    def test_it_imports_nothing_and_binds_game_and_units_once_each(self):
        text = pm.compose_captured("26.4.1", self.UNITS)
        tree = ast.parse(text)
        self.assertFalse([node for node in ast.walk(tree)
                          if isinstance(node, (ast.Import, ast.ImportFrom))])
        bound = [target.id for node in tree.body if isinstance(node, ast.Assign)
                 for target in node.targets]
        self.assertEqual(bound, ["GAME", "UNITS"])
        self.assertEqual(len(tree.body), 3)  # its docstring, GAME and UNITS
        namespace: dict = {}
        exec(compile(text, "captured.py", "exec"), namespace)  # nosec B102
        self.assertEqual(namespace["GAME"], "26.4.1")
        self.assertEqual(namespace["UNITS"]["a" * 64],
                         ("Trough", (2, 0, 0), (1, 2, 3), dict(self.UNITS["a" * 64].cells)))

    def test_it_holds_only_water_states_the_block_list_has(self):
        text = pm.compose_captured("26.4.1", self.UNITS)
        namespace: dict = {}
        exec(compile(text, "captured.py", "exec"), namespace)  # nosec B102
        for _, _, _, cells in namespace["UNITS"].values():
            for state in cells.values():
                parsed = BlockState.parse(state)
                self.assertTrue(holds_water(parsed.name, parsed.properties), state)
                allowed = block_registry.properties_of(parsed.name)
                self.assertIsNotNone(allowed, state)
                for key, value in parsed.properties.items():
                    self.assertIn(value, allowed[key], state)

    def test_every_cell_is_three_ints_and_every_water_state_says_its_level(self):
        # Part.stream looks a cell up by its tuple and reads the text
        # through check_state, so a cell is keyed as three ints and a water
        # state is never written bare.
        text = pm.compose_captured("26.4.1", self.UNITS)
        namespace: dict = {}
        exec(compile(text, "captured.py", "exec"), namespace)  # nosec B102
        for _, _, _, cells in namespace["UNITS"].values():
            for cell, state in cells.items():
                self.assertIsInstance(cell, tuple)
                self.assertEqual(len(cell), 3)
                self.assertTrue(all(type(value) is int for value in cell), cell)
                parsed = BlockState.parse(state)
                self.assertEqual(state, str(parsed.canonical()))
                if parsed.name == "minecraft:water":
                    self.assertIn("level", parsed.properties, state)

    def test_a_bare_water_id_is_refused_naming_its_level(self):
        units = {"a" * 64: pm.CaptureUnit("Trough", None, (), {(0, 0, 0): "minecraft:water"})}
        text = pm.compose_captured("26.4.1", units)
        faults = pm.captured_readback_faults(text, "26.4.1", units)
        self.assertTrue(any("level is said, never left a bare id" in fault
                            for fault in faults), faults)

    def test_a_cell_that_is_no_three_ints_is_refused(self):
        for cell in ((0, 0), (0, 0, 0, 0), (0.0, 0, 0), (True, 0, 0), "abc"):
            with self.subTest(cell=cell):
                units = {"a" * 64: pm.CaptureUnit("Trough", None, (), {cell: FLOW})}
                with self.assertRaisesRegex(pm.NBTError, "three whole numbers"):
                    pm.compose_captured("26.4.1", units)

    def test_a_bool_cell_read_back_is_refused(self):
        # A hand-edited key of False compares equal to 0, so the table's
        # UNITS would still equal the capture's: the type is asked besides.
        units = {"a" * 64: pm.CaptureUnit("Trough", None, (), {(0, 0, 0): FLOW})}
        text = pm.compose_captured("26.4.1", units).replace("(0, 0, 0):", "(False, 0, 0):")
        self.assertIn("(False, 0, 0):", text)
        faults = pm.captured_readback_faults(text, "26.4.1", units)
        self.assertTrue(any("three whole numbers" in fault for fault in faults), faults)

    def test_a_state_that_is_no_text_is_refused(self):
        units = {"a" * 64: pm.CaptureUnit("Trough", None, (), {(0, 0, 0): 8})}
        with self.assertRaisesRegex(pm.NBTError, "a state's text"):
            pm.compose_captured("26.4.1", units)

    def test_the_empty_table(self):
        text = pm.compose_captured("26.4.1", {})
        self.assertIn("UNITS = {}", text)
        self.assertEqual(pm.captured_readback_faults(text, "26.4.1", {}), [])

    def test_a_table_that_is_not_data_alone_is_refused(self):
        text = pm.compose_captured("26.4.1", self.UNITS)
        for edited, said in (
                ("import os\n" + text, "binds GAME and UNITS alone"),
                (text + "UNITS = {}\n", "once each"),
                (text + "OTHER = 1\n", "once each"),
                (text.replace('"26.4.1"', '"26.3"'), "names the game '26.3'")):
            with self.subTest(said=said):
                faults = pm.captured_readback_faults(edited, "26.4.1", self.UNITS)
                self.assertTrue(any(said in fault for fault in faults), faults)

    def test_a_state_that_is_no_water_the_game_has_is_refused(self):
        for state in ("minecraft:water[level=16]", "minecraft:lava[level=0]",
                      "minecraft:glass", "minecraft:water"):
            with self.subTest(state=state):
                units = {"a" * 64: pm.CaptureUnit("Trough", None, (), {(0, 0, 0): state})}
                text = pm.compose_captured("26.4.1", units)
                faults = pm.captured_readback_faults(text, "26.4.1", units)
                self.assertTrue(faults)


class Harness:
    """``game_harness.run``, playing the game for the troughs: each copy
    makes its circuit's own water."""

    def __init__(self, cases):
        self.cases = {case.id: case for case in cases}
        self.calls = []

    def __call__(self, tests, version="26.4.1", *, repeat=1, keep=False, **_):
        self.calls.append([test.id for test in tests])
        results = {}
        rules = {rule: str(value).lower() for rule, value in gh.BENCH_RULES.items()}
        for test in tests:
            case = self.cases[test.id]
            results[test.id] = [{
                "protocol": 2, "id": test.id, "run": run, "mode": "copies",
                "game": VERSION["id"], "data_version": VERSION["world_version"],
                "features": ["minecraft:trade_rebalance", "minecraft:vanilla"],
                "disabled": ["minecraft:minecart_improvements",
                             "minecraft:redstone_experiments"],
                "dimension": "minecraft:overworld", "test_origin": [0, 4, 0],
                "environment": {"rules": rules, "clock": 6000, "raining": False,
                                "thundering": False},
                "faults": [], "players": [], "await": {"ticks": 1, "seconds": 0.1},
                "copies": [capture_copy(case, tuple(plan["reference"]), plan["label"])
                           for plan in test.runs[run - 1]["copies"]]}
                for run in range(1, repeat + 1)]
        return gh.HarnessRun(returncode=0, seconds=0.1, workdir="", results=results)


OTHER_HEADER = {"game": "26.3", "data_version": 5023, "features": ["vanilla"],
                "disabled": [], "bench": "c" * 64, "protocol": 2}


class CaptureRunTests(unittest.TestCase):
    """``main()`` over the fake harness, every target in a temporary tree."""

    def setUp(self):
        scratch = tempfile.mkdtemp()
        self.addCleanup(lambda: __import__("shutil").rmtree(scratch, True))
        self.fixtures = os.path.join(scratch, "machines")
        os.makedirs(self.fixtures)
        self.proven = os.path.join(scratch, "proven.py")
        self.captured = os.path.join(scratch, "captured.py")

    def main(self, harness, *argv, **patches):
        with troughs(), \
                mock.patch.object(pm, "read_version", lambda version: VERSION), \
                mock.patch.object(pm.game_harness, "run", harness), \
                mock.patch.object(pm, "FIXTURES", self.fixtures), \
                mock.patch.object(pm, "PROVEN", self.proven), \
                mock.patch.object(pm, "CAPTURED", self.captured), \
                mock.patch.object(pm, "PLAYER_REACH", "none"), \
                contextlib.ExitStack() as stack, quiet() as out:
            for name, value in patches.items():
                stack.enter_context(mock.patch.object(pm, name, value))
            code = pm.main(["--version", "26.4.1", *argv])
        return code, out.getvalue()

    def write_parts(self):
        """A family fixture of another game and driver, which a capture
        run is not held to."""
        path = os.path.join(self.fixtures, "parts.json")
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(dict(OTHER_HEADER, format=1, family="parts", cases=[], traces={}),
                      handle)
        with open(path, "rb") as handle:
            return path, handle.read()

    def test_a_capture_run_writes_the_capture_and_the_table_alone(self):
        path, before = self.write_parts()
        harness = Harness(capture_cases())

        def no_proven(*args, **kwargs):
            raise AssertionError("a capture run composed proven.py")

        composed = []
        real = pm.compose_family

        def family(name, *args, **kwargs):
            composed.append(name)
            return real(name, *args, **kwargs)

        code, printed = self.main(harness, "--family", "captures",
                                  compose_proven=no_proven, compose_family=family)
        self.assertEqual(code, 0, printed)
        self.assertEqual(composed, [pm.CAPTURES])
        self.assertNotIn("rerun every family", printed)
        self.assertIn("gate 10: 32 captures, 2 units", printed)
        self.assertIn("proven.py and 1 family fixtures stood as they were", printed)
        with open(path, "rb") as handle:
            self.assertEqual(handle.read(), before)
        self.assertFalse(os.path.exists(self.proven))
        self.assertEqual(sorted(os.listdir(self.fixtures)), ["captured", "parts.json"])
        with open(os.path.join(self.fixtures, "captured", "captures.json"),
                  encoding="utf-8") as handle:
            fixture = json.load(handle)
        self.assertEqual((fixture["family"], fixture["game"], fixture["bench"]),
                         (pm.CAPTURES, "26.4.1", pm.bench_digest()))
        self.assertEqual(len(fixture["cases"]), 32)
        self.assertTrue(all(record["trace"] for record in fixture["cases"]))
        with open(self.captured, encoding="utf-8") as handle:
            text = handle.read()
        namespace: dict = {}
        exec(compile(text, "captured.py", "exec"), namespace)  # nosec B102
        self.assertEqual(namespace["GAME"], "26.4.1")
        self.assertEqual(len(namespace["UNITS"]), 2)
        # What the game left is written as Part.stream reads it: each cell
        # a tuple of three ints, each water state its level said.
        for _, _, _, cells in namespace["UNITS"].values():
            self.assertTrue(cells)
            for cell, state in cells.items():
                self.assertTrue(isinstance(cell, tuple) and len(cell) == 3
                                and all(type(value) is int for value in cell), cell)
                self.assertRegex(state, r"^minecraft:water\[level=([1-9]|1[0-5])\]$")
        # A rerun of the same game writes nothing: every file as composed.
        code, printed = self.main(Harness(capture_cases()), "--family", "captures")
        self.assertEqual(code, 0, printed)
        self.assertIn("every file already as composed: nothing written", printed)

    def test_a_rerun_capture_of_the_same_game_is_held_to_its_trace(self):
        code, printed = self.main(Harness(capture_cases()), "--family", "captures")
        self.assertEqual(code, 0, printed)
        target = os.path.join(self.fixtures, "captured", "captures.json")
        with open(target, encoding="utf-8") as handle:
            fixture = json.load(handle)
        record = fixture["cases"][0]
        old = record["trace"]
        record["trace"] = "f" * 64
        fixture["traces"]["f" * 64] = fixture["traces"][old]
        with open(target, "w", encoding="utf-8") as handle:
            json.dump(fixture, handle)
        with open(target, "rb") as handle:
            before = handle.read()
        code, printed = self.main(Harness(capture_cases()), "--family", "captures")
        self.assertEqual(code, 1, printed)
        self.assertIn("pass --replace", printed)
        with open(target, "rb") as handle:
            self.assertEqual(handle.read(), before)

    def test_a_development_capture_run_writes_nothing(self):
        code, printed = self.main(Harness(capture_cases()), "--family", "captures",
                                  "--quick")
        self.assertEqual(code, 0, printed)
        self.assertIn("a development run: nothing written (2 files would change)", printed)
        self.assertEqual(os.listdir(self.fixtures), [])
        self.assertFalse(os.path.exists(self.captured))

    def test_a_vendoring_capture_run_refuses_a_rule_that_is_not_there(self):
        rules = RULES + (("no_such_capture_module", "Lift"),)
        harness = Harness(capture_cases())
        code, printed = self.main(harness, "--family", "captures", CAPTURE_RULES=rules)
        self.assertEqual(code, 1, printed)
        self.assertIn("refused: no Lift yet: heaton_voxel.craft.build.machines."
                      "no_such_capture_module is not there", printed)
        self.assertIn("Lift's units would be dropped", printed)
        self.assertIn("refused before any launch", printed)
        self.assertEqual(harness.calls, [])
        self.assertEqual(os.listdir(self.fixtures), [])
        # A development run says so and runs the rest.
        code, printed = self.main(Harness(capture_cases()), "--family", "captures",
                                  "--quick", CAPTURE_RULES=rules)
        self.assertEqual(code, 0, printed)
        self.assertIn("note: no Lift yet", printed)
        self.assertEqual(os.listdir(self.fixtures), [])

    def test_a_family_fixture_that_moves_during_a_capture_run_is_a_fault(self):
        path, _ = self.write_parts()
        real = pm.compose_family

        def touching(name, *args, **kwargs):
            with open(path, "ab") as handle:
                handle.write(b" ")
            return real(name, *args, **kwargs)

        code, printed = self.main(Harness(capture_cases()), "--family", "captures",
                                  compose_family=touching)
        self.assertEqual(code, 1, printed)
        self.assertIn("parts.json moved during a capture run, which composes it never",
                      printed)
        self.assertNotIn("stood as they were", printed)

    def other_family(self):
        """The troughs as a family that reads no captured water, compiled
        as a catalog family's cases are."""
        cases = []
        with troughs(), quiet():
            for name, circuit, scenario, expect in Trough.captures():
                cases += pm.compile_circuit_cases(
                    name.replace("capture", "run"), "troughs", circuit, scenario,
                    expect=expect, data_version=DV)
        cases = tuple(cases)
        entries = (Entry(rule="Other", module="other", family="troughs"),)
        patches = {"catalog_entries": lambda: entries,
                   "family_cases": lambda family, data_version=None:
                       cases if family == "troughs" else ()}
        return cases, patches

    def edit_capture(self, **header):
        target = os.path.join(self.fixtures, "captured", "captures.json")
        with open(target, encoding="utf-8") as handle:
            fixture = json.load(handle)
        fixture.update(header)
        with open(target, "w", encoding="utf-8") as handle:
            json.dump(fixture, handle)

    def test_another_family_vendoring_beside_a_capture_of_another_driver_is_refused(self):
        code, printed = self.main(Harness(capture_cases()), "--family", "captures")
        self.assertEqual(code, 0, printed)
        self.edit_capture(bench="c" * 64)
        cases, patches = self.other_family()
        harness = Harness(cases)
        code, printed = self.main(harness, "--family", "troughs", **patches)
        self.assertEqual(code, 1, printed)
        self.assertIn(f"refused: fixtures/machines/captured/captures.json names bench "
                      f"'{'c' * 64}'", printed)
        self.assertIn("--family captures first", printed)
        self.assertIn("refused before any launch", printed)
        self.assertEqual(harness.calls, [])

    def test_gate_six_counts_the_capture_fixture_in_a_run(self):
        code, printed = self.main(Harness(capture_cases()), "--family", "captures")
        self.assertEqual(code, 0, printed)
        # The same game, driver and protocol, so nothing refuses it before
        # the launches; another feature set, which gate 6 holds after them.
        self.edit_capture(features=["minecraft:vanilla"])
        cases, patches = self.other_family()

        def no_proven(*args, **kwargs):
            raise AssertionError("composed proven.py past gate 6")

        code, printed = self.main(Harness(cases), "--family", "troughs",
                                  compose_proven=no_proven, **patches)
        self.assertEqual(code, 1, printed)
        self.assertIn("the fixtures disagree on features: captured/captures "
                      "['minecraft:vanilla']", printed)
        self.assertFalse(os.path.exists(self.proven))
        self.assertFalse(os.path.exists(os.path.join(self.fixtures, "troughs.json")))

    def test_a_capture_that_fails_gate_ten_writes_nothing(self):
        cases = capture_cases()
        harness = Harness(cases)
        real = capture_copy

        def wet(case, reference, label, water=None):
            water = dict(circuit_of(case).water())
            water[(-2, 0, 0)] = END
            return real(case, reference, label, water)

        with mock.patch(f"{__name__}.capture_copy", wet):
            code, printed = self.main(harness, "--family", "captures")
        self.assertEqual(code, 1, printed)
        self.assertIn("the water left the layout", printed)
        self.assertEqual(os.listdir(self.fixtures), [])
        self.assertFalse(os.path.exists(self.captured))


Entry = SimpleNamespace


def stream_case():
    layout = Schematic.new(3, 2, 3, DV, fill=AIR)
    layout.set_block(0, 0, 0, GLASS)
    return pm.compile_layout_cases("item_stream", "streams", layout,
                                   (Scenario("ride", (Wake(),)),),
                                   frames=(("south", False),))[0]


class ReaderTests(unittest.TestCase):
    """A run that compiles a rule reading captured water is refused before
    its launch unless the capture names its game, driver and protocol."""

    ENTRIES = (Entry(rule="Trough", module="fake_troughs", family="streams"),
               Entry(rule="Other", module="other", family="others"))

    def setUp(self):
        scratch = tempfile.mkdtemp()
        self.addCleanup(lambda: __import__("shutil").rmtree(scratch, True))
        self.fixtures = os.path.join(scratch, "machines")
        os.makedirs(os.path.join(self.fixtures, "captured"))
        self.captured = os.path.join(scratch, "captured.py")
        self.proven = os.path.join(scratch, "proven.py")

    def write(self, game="26.4.1", bench=None, table="26.4.1"):
        header = {"game": game, "data_version": 5141, "features": [], "disabled": [],
                  "bench": bench or pm.bench_digest(), "protocol": pm.PROTOCOL}
        with open(os.path.join(self.fixtures, "captured", "captures.json"), "w",
                  encoding="utf-8") as handle:
            json.dump(dict(header, format=1, family=pm.CAPTURES, cases=[], traces={}),
                      handle)
        if table is not None:
            with open(self.captured, "w", encoding="utf-8") as handle:
                handle.write(pm.compose_captured(table, {}))
        elif os.path.exists(self.captured):
            os.remove(self.captured)

    def main(self, *argv):
        case = stream_case()

        def cases(family, data_version=None):
            return (case,) if family == "streams" else ()

        with troughs(), \
                mock.patch.object(pm, "read_version", lambda version: VERSION), \
                mock.patch.object(pm.game_harness, "run", side_effect=AssertionError), \
                mock.patch.object(pm, "catalog_entries", lambda: self.ENTRIES), \
                mock.patch.object(pm, "family_cases", cases), \
                mock.patch.object(pm, "FIXTURES", self.fixtures), \
                mock.patch.object(pm, "PROVEN", self.proven), \
                mock.patch.object(pm, "CAPTURED", self.captured), \
                mock.patch.object(pm, "PLAYER_REACH", "none"), quiet() as out:
            code = pm.main(["--version", "26.4.1", *argv])
        return code, out.getvalue()

    def test_a_streams_case_is_refused_where_the_capture_names_another_game(self):
        for kwargs, said in (({"game": "26.3"}, "names game '26.3'"),
                             ({"bench": "c" * 64}, f"names bench '{'c' * 64}'"),
                             ({"table": "26.3"}, "captured.py names the game '26.3'"),
                             ({"table": None}, "captured.py names the game None")):
            with self.subTest(**kwargs):
                self.write(**kwargs)
                code, printed = self.main("--family", "streams", "--dry-run")
                self.assertEqual(code, 1, printed)
                self.assertIn(said, printed)
                self.assertIn("--family captures first", printed)
                self.assertIn("refused before any launch", printed)

    def test_no_capture_at_all_is_refused(self):
        code, printed = self.main("--family", "streams", "--dry-run")
        self.assertEqual(code, 1, printed)
        self.assertIn("captured/captures.json is not there", printed)

    def test_a_capture_of_the_runs_game_and_driver_plans(self):
        self.write()
        code, printed = self.main("--family", "streams", "--dry-run")
        self.assertEqual(code, 0, printed)
        self.assertIn("a dry run: nothing run, nothing written", printed)

    def test_only_the_families_of_capture_rules_are_asked(self):
        with troughs(), mock.patch.object(pm, "FIXTURES", self.fixtures), \
                mock.patch.object(pm, "CAPTURED", self.captured), \
                mock.patch.object(pm, "catalog_entries", lambda: self.ENTRIES):
            self.assertEqual(pm.capture_families(), frozenset({"streams"}))
            self.assertEqual(pm.capture_reader_faults({"others", "bench"}, "26.4.1", "b"),
                             [])
            self.assertEqual(pm.capture_reader_faults({pm.CAPTURES}, "26.4.1", "b"), [])
            self.assertTrue(pm.capture_reader_faults({"streams"}, "26.4.1", "b"))

    def test_gate_six_counts_the_capture_fixture(self):
        self.write(game="26.3")
        with mock.patch.object(pm, "FIXTURES", self.fixtures):
            faults = pm.capture_header_faults("26.4.1", pm.bench_digest())
        self.assertEqual(len(faults), 1)
        self.assertIn("names game '26.3', and this run '26.4.1'", faults[0])


class SelectTests(unittest.TestCase):
    def test_all_plans_no_capture_case(self):
        asked = []
        entries = (Entry(rule="Trough", module="fake_troughs", family="streams"),)

        def cases(family, data_version=None):
            asked.append(family)
            return (stream_case(),) if family == "streams" else ()

        args = SimpleNamespace(all=True, family=None, rule=None, facing=None,
                               mirrored=False)
        with troughs(), mock.patch.object(pm, "catalog_entries", lambda: entries), \
                mock.patch.object(pm, "family_cases", cases):
            found, families = pm.select(args, DV)
        self.assertNotIn(pm.CAPTURES, families)
        self.assertNotIn(pm.CAPTURES, asked)
        self.assertNotIn(pm.CAPTURES, {case.family for case in found})

    def test_family_captures_is_a_family(self):
        args = SimpleNamespace(all=False, family=pm.CAPTURES, rule=None, facing=None,
                               mirrored=False)
        with troughs(), quiet():
            found, families = pm.select(args, DV)
        self.assertEqual(families, (pm.CAPTURES,))
        self.assertEqual(len(found), 32)

    def test_the_capture_fixture_is_no_family_fixture(self):
        with tempfile.TemporaryDirectory() as scratch:
            fixtures = os.path.join(scratch, "machines")
            os.makedirs(os.path.join(fixtures, "captured"))
            with open(os.path.join(fixtures, "captured", "captures.json"), "w") as handle:
                handle.write("{}")
            with mock.patch.object(pm, "FIXTURES", fixtures):
                self.assertEqual(pm.committed_families(), [])
                self.assertEqual(pm.capture_fixture_path(),
                                 os.path.join(fixtures, "captured", "captures.json"))


class SumpTests(unittest.TestCase):
    """SpawnerGrinder's own captured unit, the sump, through gate 10: a rule
    of ``CAPTURE_RULES`` and not the stub, its seventy flows played as the
    design expects the game to make them."""

    @classmethod
    def setUpClass(cls):
        rules = (("grinder", "SpawnerGrinder"),)
        assert rules[0] in pm.CAPTURE_RULES, pm.CAPTURE_RULES
        with mock.patch.object(pm, "CAPTURE_RULES", rules), quiet():
            cls.cases = pm.capture_cases(DV)
        cls.flows = {(x, 23, z): f"minecraft:water[level={z}]"
                     for x in range(9) for z in range(1, 8)}
        cls.flows.update({(x, 22, 8): f"minecraft:water[level={x}]"
                          for x in range(1, 8)})

    def test_the_sump_is_one_unit_of_seventy_flows(self):
        self.assertEqual(len(self.cases), 8)
        self.assertEqual({case.rule for case in self.cases},
                         {"spawner_grinder_capture"})
        judgments = [judged(case, self.flows) for case in self.cases]
        for judgment in judgments:
            self.assertEqual(judgment.verdict, "pass", judgment.failures)
        faults, units = pm.capture_faults(judgments)
        self.assertEqual(faults, [])
        self.assertEqual(units, {SpawnerGrinder.unit(): pm.CaptureUnit(
            "SpawnerGrinder", None, (), self.flows)})
        self.assertEqual(len(self.flows), 70)

    def test_water_into_the_hole_is_refused(self):
        # An eighth cell of the trench over the hole: 71 changes, and a fall.
        water = {**self.flows, (8, 22, 8): "minecraft:water[level=8]"}
        judgments = [judged(case, water) for case in self.cases]
        self.assertEqual({judgment.verdict for judgment in judgments}, {"fail"})
        faults, units = pm.capture_faults(judgments)
        self.assertEqual(len(faults), 8)
        self.assertEqual(units, {})


class OneTraceTests(unittest.TestCase):
    """A drop frees a case of one trace, but in a family of
    ``ONE_TRACE_DROPS``."""

    def case(self, family):
        layout = Schematic.new(3, 2, 3, DV, fill=AIR)
        layout.set_block(0, 0, 0, GLASS)
        steps = (Wake(), Drop((1, 1, 1), "minecraft:iron_ingot"))
        return pm.compile_layout_cases("drop.test", family, layout,
                                       (Scenario("drop", steps),),
                                       frames=(("south", False),))[0]

    def test_a_drop_in_streams_or_bubbles_is_held_to_one_trace(self):
        self.assertEqual(pm.ONE_TRACE_DROPS, frozenset({"streams", "bubbles"}))
        for family in ("streams", "bubbles"):
            with self.subTest(family=family):
                self.assertTrue(pm.deterministic_required(self.case(family)))
        for family in ("bench", "droppers", "harvesters"):
            with self.subTest(family=family):
                self.assertFalse(pm.deterministic_required(self.case(family)))

    def test_its_trace_is_still_no_chance(self):
        self.assertFalse(pm.trace_by_chance(self.case("streams")))


if __name__ == "__main__":
    unittest.main()
