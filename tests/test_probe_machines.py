"""The pure halves of tools/probe_machines.py and of the harness's protocol 2.

The probe runs the game's own test server, so it runs on the steward's
machine and nowhere else. Everything around the launches is plain Python
over values -- the cases a circuit or a layout compiles to, where every
copy stands and who stands near it, the steps the driver is handed, the
trace a copy's result normalizes to, the verdict over every copy, the seven
gates, the fixture and ``proven.py`` it composes, and the write that puts
them on disk -- and a refusal there could quietly become a verdict nobody
earned. Each of those is driven here over inputs built in the test: stub
cases, a stub circuit with the six methods the probe calls, result dicts
written by hand in the driver's format, synthetic judgments. Nothing here
starts Java: a test that reaches ``main()`` patches the version read and
makes the launcher fail the test if it is called.

The other halves read what the game answered, still without starting it.
The canned run G3 captured (``fixtures/machines/canned/``: one launch of
``bench.lamp_line`` facing south, two copies in each of two repeats) is
read by the harness's own readers and held to gate 1, its pack to what
``write_pack`` writes now, its steps to ``protocol_steps``, its copies'
trace to a golden digest, its copies judged as passing and, edited, as the
hand-built copies they mirror, and held to gate 2 as they came and as
edited. The shipped fixtures and ``proven.py`` compose again byte for
byte, every self-test rebuilt here finds the verdict ``bench.json`` holds
for it, one block changed finds none, and the play table is the union of
what the passing cases played.
"""

from __future__ import annotations

import contextlib
import dataclasses
import functools
import importlib
import io
import json
import os
import random
import stat
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

from heaton_voxel.blocks import BlockState
from heaton_voxel.craft.build.machines import proven
from heaton_voxel.craft.build.machines import scenario as sc
from heaton_voxel.craft.build.machines.layout import layout_digest
from heaton_voxel.craft.build.machines.scenario import (
    FACINGS, FRAMES, Delay, Drop, Expect, Press, Pulse, Sample, Scenario, SetTime,
    Snapshot, Unchanged, Use, Wait, WaitUntil, Wake)
from heaton_voxel.craft.geometry import Frame
from heaton_voxel.nbt import NBTError, TagCompound, TagInt, TagList, TagString
from heaton_voxel.schem import Schematic
from heaton_voxel.snbt import parse_snbt, to_snbt
from tests.test_machine_words import scan_source, unexcused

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
gh = _load("game_harness")

DV = 5023
VERSION = {"id": "26.3", "world_version": 5023,
           "pack_version": {"data_major": 121, "data_minor": 0}}
DUST = "minecraft:redstone_wire[east=side,north=side,power=0,south=side,west=side]"
LEVER_OFF = "minecraft:lever[face=floor,facing=east,powered=false]"
LEVER_ON = "minecraft:lever[face=floor,facing=east,powered=true]"
LAMP_OFF = "minecraft:redstone_lamp[lit=false]"
LAMP_ON = "minecraft:redstone_lamp[lit=true]"
HEADER = {"game": "26.3", "data_version": 5023,
          "features": ["trade_rebalance", "vanilla"],
          "disabled": ["minecart_improvements", "redstone_experiments"],
          "bench": "b" * 64, "protocol": 2}

SELF_TESTS = pm.self_tests()


def bench(rule: str, facing: str = "south", mirrored: bool = False):
    return next(case for case in SELF_TESTS
                if case.rule == rule and case.facing == facing and case.mirrored == mirrored)


def box_case(size, *, dust=True, family="bench", steps=None, name="rest",
             expect="pass", data_version=DV, block="minecraft:stone"):
    """A case whose layout's cells span ``size``: two corner blocks, and a
    dust cell where ``dust`` (so it is positional)."""
    width, height, length = size
    layout = Schematic(width, height, length, data_version)
    layout.set_block(0, 0, 0, block)
    layout.set_block(width - 1, height - 1, length - 1, "minecraft:stone")
    if dust:
        layout.set_block(0, 0, length - 1, DUST)
    scenario = Scenario(name, steps or (Wake(),))
    return pm.compile_layout_cases("plan.test", family, layout, (scenario,),
                                   expect=expect, frames=(("south", False),))[0]


def snapshot(texts, tick, entities=None) -> dict:
    """A snapshot as the driver writes one: the palette in the order its
    states are first met."""
    palette, cells, seen = [], [], {}
    for text in texts:
        if text not in seen:
            seen[text] = len(palette)
            palette.append(text)
        cells.append(seen[text])
    return {"tick": tick, "palette": palette, "cells": cells,
            "block_entities": dict(entities or {})}


_PLACED: dict = {}


def box(case, changes=None) -> list:
    """Every cell of ``case``'s structure box, as placed, with ``changes``
    ``{layout cell: state}`` over it: a fresh list each call."""
    key = (case.rule, case.facing, case.mirrored, case.placed)
    if key not in _PLACED:
        _PLACED[key] = pm.placement_expectation(case)
    texts = list(_PLACED[key])
    width, _, length = pm._structure_size(case)
    for (x, y, z), text in (changes or {}).items():
        index = (y + 1) * width * length + (z + 1) * width + (x + 1)
        texts[index] = text
    return texts


def driver_copy(case, reference, label=None, events=(), snapshots=None, samples=None):
    """One copy of ``case`` as the driver writes it, standing at
    ``reference``, placed as the layout says."""
    site = sc.hash_class(reference, case.size)
    if label is None:
        label = f"c{site.index:03d}" if site.interior else "s00"
    at = [r - c - 1 for r, c in zip(reference, case.reference)]
    shots = {"_placed": snapshot(box(case), 0)}
    shots.update(snapshots or {})
    return {"label": label, "at": at, "reference": list(reference),
            "hash": sc.position_hash(*reference),
            "set_order": list(sc.wire_set_order(*reference)), "occupied_before": 0,
            "events": [dict(event) for event in events], "snapshots": shots,
            "samples": dict(samples or {})}


def toggle_events(*, lit=22, dark=28, found=LEVER_OFF, done=True, lamp=(5, 1, 2),
                  lever=(0, 1, 1)):
    """The events of ``toggle`` as the driver records them."""
    return [
        {"tick": 0, "op": "wake", "immediate": [], "settle": [], "pending": 0},
        {"tick": 20, "op": "use", "at": list(lever), "done": done, "found": found},
        {"tick": 20, "op": "wait_until", "label": "lit", "at": list(lamp), "since": 20,
         "satisfied": lit, "state": LAMP_ON if lit is not None else LAMP_OFF},
        {"tick": 22, "op": "use", "at": list(lever), "done": True, "found": LEVER_ON},
        {"tick": 22, "op": "wait_until", "label": "dark", "at": list(lamp), "since": 22,
         "satisfied": dark, "state": LAMP_OFF}]


def interior_reference(case, index=0):
    """The reference of interior class ``index`` in the plan."""
    sweep = pm.plan_sweep(case, (0, 5 + case.reference[1], 0))
    return next(copy.reference for copy in sweep.copies
                if copy.hash_class.index == index)


def seamed_reference(case):
    sweep = pm.plan_sweep(case, (0, 5 + case.reference[1], 0))
    return next(copy.reference for copy in sweep.copies if not copy.hash_class.interior)


def lamp_line_copy(case=None, *, index=0, **toggle):
    case = case or bench("bench.lamp_line")
    reference = interior_reference(case, index)
    end = snapshot(box(case), 28)
    return driver_copy(case, reference, events=toggle_events(**toggle),
                       snapshots={"end": end})


def outcome(trace="a", *, held=True, failures=(), measures=None, wake=0, played=()):
    return pm.Outcome(trace * 64 if len(trace) == 1 else trace, held, tuple(failures),
                      dict(measures or {}), wake, frozenset(played), frozenset())


class StubCircuit:
    """A circuit, as 1c 8.1 states the six methods the probe calls: local
    cells and their states, placed by a frame whose origin is the floor
    block under local ``(0, 0, 0)`` (so a cell lands one row up), with a
    volume of air; ``to_schematic`` writes the box of cells and volume,
    structure voids in every other cell of it."""

    def __init__(self, cells, volume=(), frame=None):
        self.cells = {cell: BlockState.parse(text).canonical()
                      for cell, text in cells.items()}
        self.volume = tuple(volume)
        self.frame = frame
        self.calls = []

    def turned(self, frame):
        return StubCircuit({cell: str(state) for cell, state in self.cells.items()},
                           self.volume, frame)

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
            layout.set_block(x - low[0], y - low[1], z - low[2], "minecraft:air")
        for (x, y, z), state in self.world_cells().items():
            layout.set_block(x - low[0], y - low[1], z - low[2], state)
        return layout

    def layout_digest(self):
        return layout_digest(self.cells)

    def placed_digest(self):
        return layout_digest(self.world_cells())


def stub_circuit():
    """A lever, two dust and a repeater facing north on a casing course,
    with a cell of volume over the lever: chiral enough that every frame
    lays a different layout."""
    return StubCircuit({
        (0, -1, 0): "minecraft:stone", (1, -1, 0): "minecraft:stone",
        (1, -1, 1): "minecraft:stone", (2, -1, 1): "minecraft:stone",
        (0, 0, 0): LEVER_OFF, (1, 0, 0): DUST, (1, 0, 1): DUST,
        (2, 0, 1): "minecraft:repeater[delay=1,facing=north,locked=false,powered=false]"},
        volume=((0, 1, 0),))


@contextlib.contextmanager
def quiet():
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        yield out


# -- what the game answered: the committed fixtures and the canned run -------

#: The committed family fixtures, and the canned run G3 captured.
MACHINES = os.path.join(_ROOT, "fixtures", "machines")
CANNED = os.path.join(MACHINES, "canned")
#: The trace every copy of ``bench.lamp_line`` facing south left, G2's
#: 2,720 and the canned run's four alike, and the hand-built copy too.
GOLDEN = "c630df4ecfebaa42c9ac809e8d79f595b44487d6319b34c693e9906af94f360d"


@functools.lru_cache(maxsize=None)
def committed(path: str) -> bytes:
    """A committed file's bytes, read once per module."""
    with open(path, "rb") as handle:
        return handle.read()


def shipped(*parts: str):
    """``fixtures/machines/<parts...>``, JSON parsed afresh from the bytes
    :func:`committed` read, so a test may change what it is handed."""
    return json.loads(committed(os.path.join(MACHINES, *parts)).decode("utf-8"))


#: The family fixtures committed: the three phase 1 vendored. A phase that
#: vendors a family adds it here.
FAMILIES = ("amenities", "bench", "parts")


def shipped_families() -> dict:
    """``{family: fixture}`` for every committed family fixture, each of
    :data:`FAMILIES` among them: a family gone fails the test that asked,
    never shortens its loop, since nothing reads a fixture's absence as a
    pass (D7)."""
    found = {name[:-len(".json")]: shipped(name) for name in sorted(os.listdir(MACHINES))
             if name.endswith(".json")}
    missing = [family for family in FAMILIES if family not in found]
    if missing:
        raise AssertionError(f"fixtures/machines/ holds no {', '.join(missing)}.json: "
                             f"a committed family fixture is gone")
    return found


def shipped_case(data, rule, facing="south", mirrored=False) -> dict:
    """A family fixture's record of one case."""
    return next(case for case in data["cases"]
                if (case["rule"], case["facing"], case["mirrored"]) == (rule, facing, mirrored))


@functools.lru_cache(maxsize=None)
def _canned_read() -> tuple:
    """The canned run's report and results, read once per module by the
    harness's own readers."""
    return (tuple(gh.read_report(os.path.join(CANNED, "report.xml"))),
            gh.read_results(os.path.join(CANNED, "out")))


def canned_results() -> list:
    """The canned run's two results, as the driver wrote them: afresh."""
    return json.loads(json.dumps(_canned_read()[1]["canned"]))


def canned_test(case_id="canned"):
    """The canned run's protocol-2 case as the harness was handed it:
    ``bench.lamp_line`` facing south in its margin, ``toggle``'s steps, in
    the bench's first batch, standing the copies ``canned/in/canned.json``
    planned."""
    case = bench("bench.lamp_line")
    return gh.CopiesCase(id=case_id, structure=pm.with_margin(case.layout),
                         steps=pm.protocol_steps(case.scenario),
                         runs=shipped("canned", "in", "canned.json")["runs"],
                         environment=pm.BATCH.format(0))


def canned_run() -> gh.HarnessRun:
    """The canned launch as the harness reads one back, its report and its
    results handed out afresh."""
    return gh.HarnessRun(returncode=0, seconds=0.0, workdir="",
                         report=[dataclasses.replace(entry) for entry in _canned_read()[0]],
                         results={"canned": canned_results()})


def schematic_content(schematic) -> tuple:
    """What a schematic holds, its palette's order aside: its size and
    DataVersion, every cell's state in ``y, z, x`` order, its block
    entities and its entities as SNBT."""
    width, height, length = schematic.size
    return (schematic.size, schematic.data_version,
            [str(schematic.get_block(x, y, z)) for y in range(height)
             for z in range(length) for x in range(width)],
            {cell: to_snbt(data) for cell, data in sorted(schematic.block_entities.items())},
            [to_snbt(entity) for entity in schematic.entities])


# --------------------------------------------------------------------------


class CircuitCaseTests(unittest.TestCase):
    def setUp(self):
        self.circuit = stub_circuit()
        self.scenario = Scenario("probe", (
            Wake(), Use((0, 0, 0)),
            Expect((2, 0, 1), {"facing": "north"}, name="kept"),
            Delay(((2, 0, 1), {"facing": "north"}), ((1, 0, 1), {"east": "side"}), 2,
                  timeout=42, name="delay_1")))

    def test_eight_cases_pinned_to_the_unturned_layout(self):
        cases = pm.compile_circuit_cases("stub.rule", "stubs", self.circuit,
                                         (self.scenario,), expect="pass")
        self.assertEqual([(c.facing, c.mirrored) for c in cases], list(FRAMES))
        self.assertEqual({c.pin for c in cases}, {self.circuit.layout_digest()})
        for case in cases:
            placed = self.circuit.turned(Frame((0, 0, 0), case.facing,
                                               mirrored=case.mirrored))
            self.assertEqual(case.placed, placed.placed_digest())
            self.assertEqual(case.placed, sc.schematic_digest(case.layout))
            self.assertEqual(case.family, "stubs")
            self.assertEqual(case.local, self.scenario)
        self.assertEqual(len({c.placed for c in cases}), 8)

    def test_cells_go_through_the_world_cell_less_the_box(self):
        for case in pm.compile_circuit_cases("stub.rule", "stubs", self.circuit,
                                             (self.scenario,), expect="pass"):
            placed = self.circuit.turned(Frame((0, 0, 0), case.facing,
                                               mirrored=case.mirrored))
            low = placed.box()[0]
            wanted = [tuple(w - l for w, l in zip(placed.world_cell(cell), low))
                      for cell in self.scenario.cells()]
            self.assertEqual(list(case.scenario.cells()), wanted)
            for local, turned in zip(self.scenario.cells(), case.scenario.cells()):
                self.assertEqual(pm.local_cell(case, turned), local)

    def test_a_delays_halves_turn_as_an_expects_props_do(self):
        repeater = BlockState.parse(
            "minecraft:repeater[delay=1,facing=north,locked=false,powered=false]")
        dust = BlockState.parse(DUST.replace("east=side", "east=side"))
        for case in pm.compile_circuit_cases("stub.rule", "stubs", self.circuit,
                                             (self.scenario,), expect="pass"):
            frame = Frame((0, 0, 0), case.facing, mirrored=case.mirrored)
            expect, delay = case.scenario.steps[2], case.scenario.steps[3]
            self.assertEqual(delay.first[1], expect.props)
            self.assertEqual(expect.props["facing"],
                             frame.state(repeater).properties["facing"])
            turned_dust = frame.state(BlockState(
                "minecraft:redstone_wire", {"east": "side", "north": "none",
                                            "south": "none", "west": "none",
                                            "power": "0"}))
            side = next(k for k, v in turned_dust.properties.items() if v == "side")
            self.assertEqual(delay.then[1], {side: "side"}, (case.facing, case.mirrored))
        self.assertTrue(dust)

    def test_the_identity_frame_alone(self):
        cases = pm.compile_circuit_cases("stub.rule", "stubs", self.circuit,
                                         self.scenario, expect="fail",
                                         frames=(("south", False),))
        self.assertEqual(len(cases), 1)
        self.assertEqual(cases[0].expect, "fail")

    def test_refusals(self):
        for frames in ((), (("up", False),), (("south", 0),),
                       (("south", False), ("south", False))):
            with self.subTest(frames=frames), self.assertRaises(NBTError):
                pm.compile_circuit_cases("stub.rule", "stubs", self.circuit,
                                         (self.scenario,), expect="pass", frames=frames)
        with self.assertRaises(NBTError):
            pm.compile_circuit_cases("stub.rule", "stubs", self.circuit, (),
                                     expect="pass")
        with self.assertRaises(NBTError):  # a stimulus before the wake
            pm.compile_circuit_cases("stub.rule", "stubs", self.circuit,
                                     Scenario("early", (Use((0, 0, 0)), Wake())),
                                     expect="pass")

    def test_no_catalog_gives_no_cases_and_says_so(self):
        name = "heaton_voxel.craft.build.machines.catalog"
        with mock.patch.dict(sys.modules, {name: None}), quiet() as out:
            self.assertEqual(pm.catalog_cases(), ())
            self.assertIsNone(pm.catalog_entries())
        self.assertIn("no catalog yet", out.getvalue())

    def test_no_rigs_gives_no_cases_and_says_so(self):
        name = "heaton_voxel.craft.build.machines.rigs"
        with mock.patch.dict(sys.modules, {name: None}), quiet() as out:
            self.assertEqual(pm.rig_cases(), ())
        self.assertIn("no part rigs yet", out.getvalue())

    def test_a_rig_compiles_its_steps_in_the_identity_frame(self):
        rig = SimpleNamespace(id="part_stub", circuit=self.circuit, outcome="pass",
                              steps=(("wake", 0), ("use", (0, 0, 0)),
                                     ("delay", (0, 0, 0), {"powered": "true"},
                                      (1, 0, 0), {"power": "15"}, 0)))
        fake = SimpleNamespace(cases=lambda: (rig,))
        with mock.patch.object(pm, "_module", lambda name: fake):
            cases = pm.rig_cases()
        self.assertEqual(len(cases), 1)
        case = cases[0]
        self.assertEqual((case.rule, case.family, case.facing, case.mirrored),
                         ("part_stub", "parts", "south", False))
        self.assertEqual(case.local, sc.compile_rig_steps(rig.steps))
        self.assertEqual(case.local.steps[2].name, "delay_1")


class PlanTests(unittest.TestCase):
    #: The self-tests' sizes and LampSwitch's, in its two turns.
    SIZES = ((6, 2, 3), (3, 2, 6), (3, 2, 3), (3, 4, 3), (11, 2, 12), (12, 2, 11))

    @classmethod
    def setUpClass(cls):
        cls.cases = [box_case(size) for size in cls.SIZES]
        cls.plans = [pm.plan_launch(cls.cases, launch, repeats=5, reach="none")[1]
                     for launch in (1, 2)]

    def executions(self):
        """Every execution's copies of every case, by case."""
        for case in self.cases:
            for plan in self.plans:
                for copies in plan["cases"][case.id].runs:
                    yield case, copies

    def test_every_interior_class_once_an_execution(self):
        for case, copies in self.executions():
            inside = [c for c in copies if c.hash_class.interior]
            self.assertEqual(sorted(c.hash_class.index for c in inside), list(range(256)))
            self.assertEqual(len(copies) - len(inside), pm.SEAMS)

    def test_labels_say_the_site(self):
        for case, copies in self.executions():
            for copy in copies:
                site = sc.hash_class(copy.reference, case.size)
                if copy.label.startswith("c"):
                    self.assertTrue(site.interior, copy)
                    self.assertEqual(copy.label, f"c{site.index:03d}")
                else:
                    self.assertFalse(site.interior, copy)

    def test_a_label_keeps_its_residue_in_every_execution(self):
        for case in self.cases:
            residues = {}
            for plan in self.plans:
                for copies in plan["cases"][case.id].runs:
                    for copy in copies:
                        residues.setdefault(copy.label, set()).add(
                            sc.hash_class(copy.reference, case.size).residue)
            self.assertEqual(len(residues), 256 + pm.SEAMS)
            self.assertTrue(all(len(found) == 1 for found in residues.values()))

    def test_ten_executions_at_ten_places(self):
        for case in self.cases:
            places = {copies[0].reference for plan in self.plans
                      for copies in plan["cases"][case.id].runs}
            self.assertEqual(len(places), 10)

    def test_no_two_structures_within_the_gap(self):
        for plan in self.plans:
            boxes = []
            for case in self.cases:
                width, height, length = pm._structure_size(case)
                for copies in plan["cases"][case.id].runs:
                    for copy in copies:
                        x, y, z = copy.at
                        self.assertEqual(y, pm.FLOOR)
                        boxes.append((x, z, x + width - 1, z + length - 1))
            grid = {}
            for number, (x0, z0, x1, z1) in enumerate(boxes):
                for cx in range(x0 >> 4, (x1 >> 4) + 1):
                    for cz in range(z0 >> 4, (z1 >> 4) + 1):
                        grid.setdefault((cx, cz), []).append(number)
            for members in grid.values():
                for i, a in enumerate(members):
                    for b in members[i + 1:]:
                        ax0, az0, ax1, az1 = boxes[a]
                        bx0, bz0, bx1, bz1 = boxes[b]
                        apart = ax1 + 1 < bx0 or bx1 + 1 < ax0 or az1 + 1 < bz0 \
                            or bz1 + 1 < az0
                        self.assertTrue(apart, (boxes[a], boxes[b]))

    def test_rows_inside_the_stride(self):
        for plan in self.plans:
            stride = plan["stride"][2]
            self.assertEqual(plan["stride"], pm.STRIDE)
            for case in self.cases:
                length = pm._structure_size(case)[2]
                for copies in plan["cases"][case.id].runs:
                    zs = [copy.at[2] for copy in copies]
                    self.assertLess(max(zs) + length - min(zs), stride)

    def test_the_stride_is_whole_powers_of_two_of_hash(self):
        x, _, z = pm.STRIDE
        self.assertEqual(x + 961 * z, 1 << 21)

    def test_a_case_that_reaches_no_ordered_collection_runs_one_copy(self):
        case = box_case((3, 2, 3), dust=False)
        self.assertFalse(case.positional)
        classes = []
        for launch in (1, 2):
            plan = pm.plan_launch([case], launch, repeats=5, reach="none")[1]
            for copies in plan["cases"][case.id].runs:
                self.assertEqual(len(copies), 1)
                classes.append(copies[0].hash_class.index)
        self.assertEqual(classes, [(37 * p + 11) % 256 for p in range(10)])

    def test_the_unsweepable_fallback(self):
        case = box_case((3, 3, 70))
        sweep = pm.plan_sweep(case, (0, 5, 0))
        self.assertFalse(sweep.sweepable)
        self.assertEqual(len(sweep.copies), 64)
        self.assertTrue(all(not c.hash_class.interior for c in sweep.copies))
        self.assertEqual(len({c.hash_class.residue for c in sweep.copies}), 64)
        self.assertEqual(sc.seamed_fraction(case.size), 1.0)

    def test_a_layout_too_wide_in_hash_for_a_row_takes_a_row_a_class(self):
        case = box_case((3, 3, 67))
        sweep = pm.plan_sweep(case, (0, 5, 0))
        self.assertTrue(sweep.sweepable)
        inside = [c for c in sweep.copies if c.hash_class.interior]
        self.assertEqual(sorted(c.hash_class.index for c in inside), list(range(256)))
        self.assertEqual(len({c.reference[2] for c in inside}), 256)

    def test_a_case_that_meets_no_ordered_collection_stands_a_copy_every_execution(self):
        # Too wide in hash for a row of sixteen, its band holds no site of
        # some classes (17 x 4 x 67); no interior site at all (2 x 2 x 70):
        # either way every execution stands one copy, so every repeat a
        # verdict counts placed something.
        for size in ((17, 4, 67), (2, 2, 70)):
            case = box_case(size, dust=False)
            self.assertFalse(case.positional)
            for launch in (1, 2):
                plan = pm.plan_launch([case], launch, repeats=5, reach="none")[1]
                with self.subTest(size=size, launch=launch):
                    self.assertEqual([len(c) for c in plan["cases"][case.id].runs],
                                     [1] * 5)

    def test_an_execution_that_would_stand_no_copy_is_refused(self):
        # 17 x 4 x 67 with dust: too wide in hash for a row of sixteen, its
        # band holds no site of a class whose low nibble is 0. Asked for
        # class 0 alone and no seams, an execution would stand nothing, and
        # a verdict would count a run that placed nothing.
        case = box_case((17, 4, 67))
        self.assertTrue(case.positional)
        sweep = pm.plan_sweep(case, (0, 5 + case.reference[1], 0), seams=0)
        self.assertNotIn(0, {copy.hash_class.index for copy in sweep.copies})
        with self.assertRaises(NBTError) as caught:
            pm.plan_launch([case], 2, repeats=3, reach="none", classes=frozenset({0}),
                           seams=0)
        self.assertIn("plan.test (south): repeat 1 of launch 2 would stand no copy",
                      str(caught.exception))
        # A class its band holds stands that one copy every execution.
        plan = pm.plan_launch([case], 2, repeats=3, reach="none", classes=frozenset({17}),
                              seams=0)[1]
        self.assertEqual([len(copies) for copies in plan["cases"][case.id].runs], [1] * 3)

    def test_three_seams_in_four_carry_and_the_rest_borrow(self):
        for case in self.cases:
            reach = case.size[0] + 31 * case.size[1] + 961 * case.size[2]
            sweep = pm.plan_sweep(case, (0, 5 + case.reference[1], 0))
            words = [sc.position_hash(*copy.reference) & 0xFFFF for copy in sweep.copies
                     if not copy.hash_class.interior]
            with self.subTest(size=case.size):
                self.assertEqual((sum(w + reach > 0xFFFF for w in words),
                                  sum(w < 993 for w in words)), (12, 4))

    def test_a_row_deeper_than_the_players_reach_is_refused(self):
        # A structure 25 deep standing at z 8 spans chunk rows 0, 1 and 2;
        # the free lines beside it are in rows 0 and 2.
        case = box_case((3, 3, 23))
        size = pm._structure_size(case)
        row = [pm._place(case, (1 + 4 * j, 5, 9), "s00") for j in range(2)]
        self.assertEqual({copy.at[2] for copy in row}, {8})
        with self.assertRaises(NBTError) as caught:
            pm._stands(row, size, 0)
        self.assertIn("reaches chunk row 1, more than 0 from either free line",
                      str(caught.exception))
        self.assertTrue(pm._stands(row, size, 1))

    def test_a_batch_is_split_where_its_ticks_would_pass_half_the_budget(self):
        def lamps(name, lit):
            layout = Schematic.new(11, 1, 11, DV)
            for x in range(11):
                for z in range(11):
                    layout.set_block(x, 0, z, "minecraft:redstone_lamp[lit=false]" if lit
                                     else "minecraft:stone")
            layout.set_block(0, 0, 0, DUST)
            return pm.compile_layout_cases(name, "bench", layout,
                                           (Scenario("rest", (Wake(),)),),
                                           frames=(("south", False),))[0]

        heavy = [lamps("plan.heavy_a", True), lamps("plan.heavy_b", True)]
        light = [lamps("plan.light_a", False), lamps("plan.light_b", False)]
        # 120 lamps a copy, 272 copies: 32,640 ticks alone, past half the
        # budget with another such case beside it.
        self.assertEqual(pm._load(heavy[0]) * 272, 32640)
        for cases, batches in ((heavy, 2), (light, 1)):
            plan = pm.plan_launch(cases, 1, repeats=1, reach="none")[1]
            with self.subTest(cases=[c.rule for c in cases]):
                self.assertEqual(len(plan["batches"]), batches)
                self.assertLessEqual(sum(sum(p.chunks) for p in plan["cases"].values()),
                                     pm.CHUNKS_PER_BATCH)

    def test_quick_runs_the_diagonal(self):
        plan = pm.plan_launch(self.cases[:1], 1, repeats=1, reach="none",
                              classes=pm.DIAGONAL)[1]
        copies = plan["cases"][self.cases[0].id].runs[0]
        inside = sorted(c.hash_class.index for c in copies if c.hash_class.interior)
        self.assertEqual(inside, [17 * k for k in range(16)])
        self.assertEqual(sorted(c.hash_class.index % 17 for c in copies
                                if c.hash_class.interior), [0] * 16)

    def test_batches_within_their_chunk_and_case_limits(self):
        cases = list(SELF_TESTS) + [box_case((11, 2, 12)), box_case((12, 2, 11))]
        clock = box_case((3, 2, 3), steps=(Wake(), SetTime(13000)), name="clock")
        cases.insert(3, clock)
        for repeats in (5, 1):
            plan = pm.plan_launch(cases, 1, repeats=repeats, reach="none")[1]
            for environment, ids in plan["batches"].items():
                self.assertTrue(environment.startswith("heaton_voxel:bench_"))
                chunks = sum(sum(plan["cases"][i].chunks) for i in ids)
                self.assertLessEqual(len(ids), 50 // repeats)
                if len(ids) > 1:
                    self.assertLessEqual(chunks, pm.CHUNKS_PER_BATCH)
            self.assertEqual(plan["batches"][plan["cases"][clock.id].environment],
                             [clock.id])
            for case in cases:
                self.assertEqual(len(plan["cases"][case.id].test.runs), repeats)

    def test_the_tests_carry_the_plan(self):
        tests, plan = pm.plan_launch(self.cases[:2], 2, repeats=5, reach="none")
        for test in tests:
            planned = plan["cases"][test.id]
            self.assertIs(planned.test, test)
            self.assertEqual(test.environment, planned.environment)
            self.assertEqual(test.structure.size, pm._structure_size(planned.case))
            self.assertEqual(test.steps, pm.protocol_steps(planned.case.scenario))
            for run, copies in zip(test.runs, planned.runs):
                self.assertEqual([c["label"] for c in run["copies"]],
                                 [c.label for c in copies])
                self.assertEqual([tuple(c["at"]) for c in run["copies"]],
                                 [c.at for c in copies])

    def test_two_cases_that_are_one_test_are_refused(self):
        case = self.cases[0]
        with self.assertRaises(NBTError):
            pm.plan_launch([case, case], 1, repeats=1, reach="none")

    def stands(self, reach):
        case = self.cases[4]
        plan = pm.plan_launch([case], 1, repeats=2, reach=reach)[1]
        planned = plan["cases"][case.id]
        return case, planned

    def test_no_player_where_none_is_needed(self):
        _, planned = self.stands("none")
        self.assertEqual([run["players"] for run in planned.test.runs], [[], []])

    def test_one_player_west_of_the_region_where_one_anywhere_is_enough(self):
        case, planned = self.stands("anywhere")
        for run, copies in zip(planned.test.runs, planned.runs):
            self.assertEqual(len(run["players"]), 1)
            x, y, z = run["players"][0]
            self.assertEqual(y, pm.FLOOR)
            self.assertEqual(x, min(c.at[0] for c in copies) - pm.PLAYER_OFFSET)

    def test_players_reach_every_chunk_of_every_row(self):
        for reach in (0, 2, None):
            case, planned = self.stands(reach)
            radius = 0 if reach is None else reach
            width, _, length = pm._structure_size(case)
            for run, copies in zip(planned.test.runs, planned.runs):
                stands = [tuple(p) for p in run["players"]]
                self.assertTrue(stands)
                chunks = {(cx, cz) for c in copies
                          for cx in range(c.at[0] >> 4, ((c.at[0] + width - 1) >> 4) + 1)
                          for cz in range(c.at[2] >> 4, ((c.at[2] + length - 1) >> 4) + 1)}
                for cx, cz in chunks:
                    self.assertTrue(any(max(abs(cx - (x >> 4)), abs(cz - (z >> 4))) <= radius
                                        for x, _, z in stands), (reach, cx, cz))
                for x, y, z in stands:
                    self.assertEqual(y, pm.FLOOR)
                    for c in copies:
                        inside = c.at[0] <= x < c.at[0] + width and \
                            c.at[2] <= z < c.at[2] + length
                        self.assertFalse(inside, (x, z, c))
            if reach is None:
                self.assertGreater(len(planned.test.runs[0]["players"]), 16)

    def test_a_vendoring_run_refuses_until_the_reach_is_measured(self):
        with tempfile.TemporaryDirectory() as scratch, \
                mock.patch.object(pm, "read_version", lambda version: VERSION), \
                mock.patch.object(pm.game_harness, "run", side_effect=AssertionError), \
                mock.patch.object(pm, "FIXTURES", os.path.join(scratch, "machines")), \
                mock.patch.object(pm, "PROVEN", os.path.join(scratch, "proven.py")), \
                mock.patch.object(pm, "PLAYER_REACH", None), quiet() as out:
            self.assertEqual(pm.main(["--version", "26.3", "--family", "bench"]), 1)
            self.assertEqual(os.listdir(scratch), [])
        self.assertIn("--calibrate", out.getvalue())

    def test_a_dry_run_plans_and_runs_nothing(self):
        with mock.patch.object(pm, "read_version", lambda version: VERSION), \
                mock.patch.object(pm.game_harness, "run", side_effect=AssertionError), \
                mock.patch.object(pm, "PLAYER_REACH", None), quiet() as out:
            self.assertEqual(pm.main(["--version", "26.3", "--rule", "bench.observer_rest",
                                      "--dry-run"]), 0)
        text = out.getvalue()
        self.assertIn("a player stands in every chunk", text)
        self.assertIn("launch 2", text)
        self.assertIn("nothing run, nothing written", text)


class WriterTests(unittest.TestCase):
    def setUp(self):
        self.scratch = tempfile.mkdtemp()
        self.addCleanup(lambda: __import__("shutil").rmtree(self.scratch, True))

    def listing(self):
        found = []
        for folder, _, names in os.walk(self.scratch):
            found += [os.path.relpath(os.path.join(folder, n), self.scratch) for n in names]
        return sorted(found)

    def test_text_and_bytes_into_directories_not_yet_there(self):
        text_path = os.path.join(self.scratch, "a", "b", "fixture.json")
        blob_path = os.path.join(self.scratch, "c", "pack", "case.nbt")
        pm.write_files([(text_path, "{\"x\": \"é\"}\n"), (blob_path, b"\x1f\x8b\x00\xff")])
        with open(text_path, "rb") as handle:
            self.assertEqual(handle.read(), "{\"x\": \"é\"}\n".encode("utf-8"))
        with open(blob_path, "rb") as handle:
            self.assertEqual(handle.read(), b"\x1f\x8b\x00\xff")
        self.assertEqual(self.listing(), [os.path.join("a", "b", "fixture.json"),
                                          os.path.join("c", "pack", "case.nbt")])

    def test_a_replaced_target_keeps_its_mode(self):
        path = os.path.join(self.scratch, "kept.txt")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("old")
        os.chmod(path, 0o640)
        pm.write_files([(path, "new")])
        with open(path, encoding="utf-8") as handle:
            self.assertEqual(handle.read(), "new")
        if os.name != "nt":
            self.assertEqual(stat.S_IMODE(os.stat(path).st_mode), 0o640)

    def test_a_failure_before_the_renames_leaves_every_target(self):
        first = os.path.join(self.scratch, "first.txt")
        second = os.path.join(self.scratch, "second.txt")
        for path in (first, second):
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("as it stood")
        real = os.fsync
        calls = []

        def failing(fd):
            calls.append(fd)
            if len(calls) == 2:
                raise OSError("the disk is full")
            return real(fd)

        with mock.patch.object(pm.os, "fsync", failing), self.assertRaises(OSError):
            pm.write_files([(first, "new"), (second, "new")])
        for path in (first, second):
            with open(path, encoding="utf-8") as handle:
                self.assertEqual(handle.read(), "as it stood")
        self.assertEqual(self.listing(), ["first.txt", "second.txt"])

    def test_a_directory_that_cannot_be_made_writes_nothing(self):
        first = os.path.join(self.scratch, "first.txt")
        blocker = os.path.join(self.scratch, "file")
        with open(blocker, "w", encoding="utf-8") as handle:
            handle.write("a file where a directory would go")
        with self.assertRaises(OSError):
            pm.write_files([(first, "new"), (os.path.join(blocker, "x.json"), "new")])
        self.assertFalse(os.path.exists(first))


class PackTests(unittest.TestCase):
    def layout(self):
        layout = Schematic.new(3, 2, 2, DV)
        layout.set_block(0, 0, 0, "minecraft:stone")
        layout.set_block(1, 0, 0, "minecraft:structure_void")
        layout.set_block(2, 1, 1, "minecraft:chest[facing=north,type=single,waterlogged=false]")
        layout.set_block_entity(2, 1, 1, parse_snbt(
            '{id:"minecraft:chest",Items:[{Slot:0b,id:"minecraft:stick",count:3}]}'))
        return layout

    def test_with_margin_moves_block_entities_and_refuses_entities(self):
        layout = self.layout()
        structure = pm.with_margin(layout)
        self.assertEqual(structure.size, (5, 4, 4))
        for x in range(5):
            for y in range(4):
                for z in range(4):
                    inner = all(1 <= c <= n for c, n in zip((x, y, z), layout.size))
                    want = (layout.get_block(x - 1, y - 1, z - 1) if inner
                            else BlockState("minecraft:air"))
                    self.assertEqual(structure.get_block(x, y, z), want, (x, y, z))
        self.assertEqual(sorted(structure.block_entities), [(3, 2, 2)])
        self.assertEqual(to_snbt(structure.block_entities[(3, 2, 2)]),
                         to_snbt(layout.block_entities[(2, 1, 1)]))
        self.assertIsNot(structure.block_entities[(3, 2, 2)],
                         layout.block_entities[(2, 1, 1)])
        layout.entities.append(parse_snbt('{id:"minecraft:pig",Pos:[0.5d,0.0d,0.5d]}'))
        with self.assertRaises(NBTError):
            pm.with_margin(layout)

    def test_a_pack_reads_back_as_it_was_written(self):
        structure = pm.with_margin(self.layout())
        test = gh.CopiesCase(id="stub", structure=structure, steps=[], runs=[],
                             environment="heaton_voxel:bench_0")
        with tempfile.TemporaryDirectory() as work:
            packs = gh.write_pack(work, [test], VERSION)
            files = []
            for folder, _, names in os.walk(packs):
                files += [os.path.relpath(os.path.join(folder, n), packs).replace(os.sep, "/")
                          for n in names]
            root = "heaton_voxel_bench"
            self.assertEqual(sorted(files), sorted([
                f"{root}/pack.mcmeta",
                f"{root}/data/heaton_voxel/structure/stub.nbt",
                f"{root}/data/heaton_voxel/test_instance/stub.json",
                f"{root}/data/heaton_voxel/test_environment/bench_0.json"]))

            def read(path):
                with open(os.path.join(packs, *path.split("/")), encoding="utf-8") as handle:
                    return json.load(handle)

            self.assertEqual(read(f"{root}/pack.mcmeta"), {"pack": {
                "description": "heaton-voxel machine bench", "min_format": 121,
                "max_format": 121}})
            self.assertEqual(read(f"{root}/data/heaton_voxel/test_instance/stub.json"), {
                "type": "minecraft:function", "environment": "heaton_voxel:bench_0",
                "function": "heaton_voxel:stub", "structure": "minecraft:empty",
                "max_ticks": 1000000, "setup_ticks": 0, "required": True})
            self.assertEqual(read(f"{root}/data/heaton_voxel/test_environment/bench_0.json"), {
                "type": "minecraft:all_of", "definitions": [
                    {"type": "minecraft:game_rules", "rules": {
                        "minecraft:advance_time": False, "minecraft:advance_weather": False,
                        "minecraft:random_tick_speed": 0, "minecraft:spawn_mobs": False,
                        "minecraft:spawn_monsters": False, "minecraft:spawn_patrols": False,
                        "minecraft:spawn_phantoms": False,
                        "minecraft:spawn_wandering_traders": False,
                        "minecraft:spawn_wardens": False}},
                    {"type": "minecraft:clock_time", "clock": "minecraft:overworld",
                     "time": 6000},
                    {"type": "minecraft:weather", "weather": "clear"}]})
            loaded = Schematic.load(os.path.join(
                packs, root, "data", "heaton_voxel", "structure", "stub.nbt"))
        self.assertEqual(loaded.size, structure.size)
        for x in range(5):
            for y in range(4):
                for z in range(4):
                    self.assertEqual(loaded.get_block(x, y, z).canonical(),
                                     structure.get_block(x, y, z).canonical(), (x, y, z))
        self.assertEqual(loaded.get_block(2, 1, 1).name, "minecraft:structure_void")
        self.assertEqual({k: to_snbt(v) for k, v in loaded.block_entities.items()},
                         {k: to_snbt(v) for k, v in structure.block_entities.items()})

    def test_a_planned_case_writes_its_structure_and_its_input(self):
        tests, _ = pm.plan_launch([bench("bench.observer_rest")], 1, repeats=1,
                                  reach="none")
        test = tests[0]
        scenario = test.scenario()
        self.assertEqual(scenario["protocol"], 2)
        self.assertEqual(scenario["mode"], "copies")
        self.assertEqual(scenario["size"], [5, 4, 5])
        self.assertEqual(scenario["structure"], f"heaton_voxel:{test.id}")
        self.assertEqual(test.instance()["structure"], "minecraft:empty")
        self.assertEqual(json.loads(json.dumps(scenario))["steps"],
                         [{"op": "wake", "settle": 10}])

    def test_the_canned_pack_is_what_write_pack_writes(self):
        """The pack G3 handed the game, by content and never by its bytes,
        which zlib writes differently from one implementation to the next
        (``PORTING.md``): ``write_pack`` for the canned case writes the
        same files, every JSON and ``.mcmeta`` equal as parsed, the
        structure loading to the same schematic -- the lamp line in its
        margin, block entities and entities included."""
        def listing(root):
            return sorted(os.path.relpath(os.path.join(folder, name), root).replace(os.sep, "/")
                          for folder, _, names in os.walk(root) for name in names)

        captured = os.path.join(CANNED, "pack")
        files = listing(captured)
        structure = "heaton_voxel_bench/data/heaton_voxel/structure/canned.nbt"
        self.assertEqual(files, [
            structure,
            "heaton_voxel_bench/data/heaton_voxel/test_environment/bench_0.json",
            "heaton_voxel_bench/data/heaton_voxel/test_instance/canned.json",
            "heaton_voxel_bench/pack.mcmeta"])
        loaded = Schematic.load(os.path.join(captured, *structure.split("/")))
        self.assertEqual(schematic_content(loaded),
                         schematic_content(pm.with_margin(bench("bench.lamp_line").layout)))
        with tempfile.TemporaryDirectory() as work:
            packs = gh.write_pack(work, [canned_test()], VERSION)
            self.assertEqual(listing(packs), files)
            for name in files:
                written = os.path.join(packs, *name.split("/"))
                with self.subTest(file=name):
                    if name == structure:
                        self.assertEqual(schematic_content(Schematic.load(written)),
                                         schematic_content(loaded))
                        continue
                    with open(written, encoding="utf-8") as handle:
                        self.assertEqual(json.load(handle),
                                         shipped("canned", "pack", *name.split("/")))


class ProtocolTests(unittest.TestCase):
    def test_each_step(self):
        steps = (Snapshot("rest"), Wake(), Wake(settle=0, changes=None),
                 Expect((1, 2, 3), {"lit": "false"}),
                 Expect((1, 2, 3), {"lit": "true"}, block="minecraft:redstone_lamp",
                        within=4, name="lit_after"),
                 Expect((1, 2, 3), {"lit": "true"}, within=6),
                 WaitUntil((4, 5, 6), {"powered": "true"}, timeout=9, name="fired"),
                 WaitUntil((4, 5, 6), None, timeout=2, name="any",
                           block="minecraft:observer"),
                 Delay(((0, 0, 0), {"powered": "true"}), ((1, 0, 0), {"lit": "true"}), 2,
                       timeout=42, name="delay_1"),
                 Delay(((0, 0, 0), {"powered": "true"}), ((1, 0, 0), {"lit": "true"}), 2,
                       timeout=42),
                 Unchanged("rest"), Use((0, 0, 0)), Press((0, 1, 0)), Pulse((2, 0, 0), 4),
                 Drop((0, 0, 1), "minecraft:stone"), Drop((0, 0, 1), "minecraft:stick", 3),
                 SetTime(13000), Wait(20),
                 Sample([(0, 0, 0), (1, 0, 0)], every=5, ticks=40, name="clock"))
        self.assertEqual(pm.protocol_steps(Scenario("every", steps)), [
            {"op": "snapshot", "name": "rest"},
            {"op": "wake", "settle": 20},
            {"op": "wake", "settle": 0},
            {"op": "record", "label": "_expect_3", "at": [1, 2, 3]},
            {"op": "wait_until", "label": "lit_after", "at": [1, 2, 3],
             "props": {"lit": "true"}, "block": "minecraft:redstone_lamp", "timeout": 4},
            {"op": "wait_until", "label": "_expect_5", "at": [1, 2, 3],
             "props": {"lit": "true"}, "timeout": 6},
            {"op": "wait_until", "label": "fired", "at": [4, 5, 6],
             "props": {"powered": "true"}, "timeout": 9},
            {"op": "wait_until", "label": "any", "at": [4, 5, 6],
             "block": "minecraft:observer", "timeout": 2},
            {"op": "watch", "label": "delay_1",
             "first": {"at": [0, 0, 0], "props": {"powered": "true"}},
             "then": {"at": [1, 0, 0], "props": {"lit": "true"}}, "timeout": 42},
            {"op": "watch", "label": "_delay_9",
             "first": {"at": [0, 0, 0], "props": {"powered": "true"}},
             "then": {"at": [1, 0, 0], "props": {"lit": "true"}}, "timeout": 42},
            {"op": "snapshot", "name": "_unchanged_10"},
            {"op": "use", "at": [0, 0, 0]},
            {"op": "press", "at": [0, 1, 0]},
            {"op": "pulse", "at": [2, 0, 0], "ticks": 4},
            {"op": "drop", "at": [0, 0, 1], "item": "minecraft:stone", "count": 1},
            {"op": "drop", "at": [0, 0, 1], "item": "minecraft:stick", "count": 3},
            {"op": "time", "time": 13000},
            {"op": "wait", "ticks": 20},
            {"op": "sample", "name": "clock", "cells": [[0, 0, 0], [1, 0, 0]],
             "every": 5, "ticks": 40}])

    def test_toggle(self):
        self.assertEqual(pm.protocol_steps(pm.toggle()), [
            {"op": "wake", "settle": 20},
            {"op": "use", "at": [0, 1, 1]},
            {"op": "wait_until", "label": "lit", "at": [5, 1, 2],
             "props": {"lit": "true"}, "timeout": 8},
            {"op": "use", "at": [0, 1, 1]},
            {"op": "wait_until", "label": "dark", "at": [5, 1, 2],
             "props": {"lit": "false"}, "timeout": 12},
            {"op": "snapshot", "name": "end"}])

    def test_toggle_as_the_canned_run_was_handed_it(self):
        """``canned/in/canned.json``, the input G3's driver read: its steps
        are ``protocol_steps(toggle)``, and the rest of it what the canned
        case writes -- the protocol, the mode, the structure and its size
        in its margin -- but for where the copies stood, which the plan
        decided: classes 0 and 255 in each repeat, each copy one cell in
        from its structure's corner, a repeat's shift moving no class."""
        handed = shipped("canned", "in", "canned.json")
        self.assertEqual(handed["steps"], pm.protocol_steps(pm.toggle()))
        self.assertEqual(json.loads(json.dumps(canned_test().scenario())), handed)
        self.assertEqual((handed["protocol"], handed["mode"], handed["size"], handed["margin"]),
                         (2, "copies", [8, 4, 5], 1))
        case = bench("bench.lamp_line")
        self.assertEqual(len(handed["runs"]), 2)
        for run in handed["runs"]:
            self.assertEqual([copy["label"] for copy in run["copies"]], ["c000", "c255"])
            for copy in run["copies"]:
                site = sc.hash_class(copy["reference"], case.size)
                self.assertEqual(copy["label"], f"c{site.index:03d}")
                self.assertEqual([r - a for r, a in zip(copy["reference"], copy["at"])],
                                 [1, 1, 1])

    def test_every_op_is_one_the_driver_takes(self):
        steps = pm.protocol_steps(Scenario("every", (
            Snapshot("a"), Wake(), Expect((0, 0, 0), {"lit": "true"}), Use((0, 0, 0)),
            Unchanged("a"), Sample([(0, 0, 0)], every=1, ticks=1, name="s"))))
        self.assertLessEqual({step["op"] for step in steps}, set(gh.STEP_OPS))
        self.assertFalse({step["op"] for step in steps} & set(gh.RESERVED_OPS))

    def test_a_port_left_unresolved_is_refused(self):
        with self.assertRaises(NBTError):
            pm.protocol_steps(Scenario("ports", (Wake(), Use("lever"))))


class TraceTests(unittest.TestCase):
    def copy(self):
        case = bench("bench.lamp_line")
        copy = lamp_line_copy(case)
        # A block entity as the driver records it, saveWithoutMetadata's
        # text: no id, which its block's state carries.
        copy["events"].insert(3, {"tick": 21, "op": "record", "label": "x",
                                  "at": [5, 1, 2], "state": LAMP_ON,
                                  "be": '{ Items : [ ] , components : { } }'})
        copy["samples"] = {"clock": {"every": 2, "cells": [[5, 1, 2]],
                                     "palette": [LAMP_OFF, LAMP_ON],
                                     "rows": [[20, [0]], [22, [1]], [24, [1]], [26, [0]]]}}
        return copy

    def test_normalize(self):
        trace = pm.normalize(self.copy())
        self.assertEqual(sorted(trace), ["events", "samples", "snapshots"])
        self.assertEqual(trace["events"][0], [0, "wake", {"immediate": [], "pending": 0,
                                                          "settle": []}])
        self.assertEqual(trace["events"][1], [20, "use", {
            "at": [0, 1, 1], "done": True, "found": LEVER_OFF}])
        self.assertEqual(trace["events"][3][2]["be"], '{Items:[],components:{}}')
        self.assertEqual(list(trace["snapshots"]), ["end"])
        end = trace["snapshots"]["end"]
        self.assertEqual(end["palette"], sorted(end["palette"]))
        self.assertEqual([end["palette"][i] for i in end["cells"]],
                         box(bench("bench.lamp_line")))
        self.assertEqual(trace["samples"]["clock"]["runs"],
                         [[20, 1, [0]], [22, 2, [1]], [26, 1, [0]]])
        self.assertEqual(trace["samples"]["clock"]["palette"], [LAMP_OFF, LAMP_ON])

    def test_a_snapshot_that_records_no_block_entities_is_unread(self):
        copy = self.copy()
        del copy["snapshots"]["end"]["block_entities"]
        with self.assertRaises(ValueError) as caught:
            pm.normalize(copy)
        self.assertIn("no block entities", str(caught.exception))

    def test_where_a_copy_stood_leaves_its_digest(self):
        copy = self.copy()
        digest = pm.trace_digest(pm.normalize(copy))
        for key, value in (("at", [9, 9, 9]), ("reference", [1, 2, 3]), ("label", "s07"),
                           ("hash", 12345), ("set_order", ["self"] * 7),
                           ("occupied_before", 3)):
            other = json.loads(json.dumps(copy))
            other[key] = value
            self.assertEqual(pm.trace_digest(pm.normalize(other)), digest, key)
        other = json.loads(json.dumps(copy))
        other["snapshots"]["_placed"] = snapshot(["minecraft:stone"] * 10, 0)
        self.assertEqual(pm.trace_digest(pm.normalize(other)), digest)

    def test_the_runs_own_identity_is_no_part_of_a_trace(self):
        # Two executions whose results differ in all a run's identity -- the
        # run, the test's origin, the await, the players, the header -- and
        # whose copies are one: judged together, one trace.
        case = bench("bench.lamp_line")
        copy = lamp_line_copy(case)
        results = [{"protocol": 2, "id": case.id, "run": run, "test_origin": origin,
                    "await": {"ticks": ticks, "seconds": ticks / 20}, "players": players,
                    "game": "26.3", "features": features,
                    "copies": [json.loads(json.dumps(copy))]}
                   for run, origin, ticks, players, features in (
                       (1, [1, 2, 3], 5, [], ["minecraft:vanilla"]),
                       (2, [7, 4, -9], 900, [[0, 4, 0]], []))]
        judgment = pm.judge(case, [(1, 1, results[0]), (2, 2, results[1])])
        self.assertEqual((judgment.verdict, judgment.deterministic, judgment.copies),
                         ("pass", True, 2))
        self.assertEqual(list(judgment.traces), [pm.trace_digest(pm.normalize(copy))])
        self.assertEqual(sorted(pm.normalize(copy)), ["events", "samples", "snapshots"])

    def test_a_palette_in_another_order_is_one_trace(self):
        copy = self.copy()
        digest = pm.trace_digest(pm.normalize(copy))
        end = copy["snapshots"]["end"]
        palette = list(reversed(end["palette"]))
        end["cells"] = [palette.index(end["palette"][i]) for i in end["cells"]]
        end["palette"] = palette
        self.assertEqual(pm.trace_digest(pm.normalize(copy)), digest)

    def test_a_state_at_a_tick_moves_it(self):
        copy = self.copy()
        digest = pm.trace_digest(pm.normalize(copy))
        for edit in ("tick", "state", "snapshot", "sample"):
            other = json.loads(json.dumps(copy))
            if edit == "tick":
                other["events"][2]["satisfied"] = 23
            elif edit == "state":
                other["events"][1]["found"] = LEVER_ON
            elif edit == "snapshot":
                other["snapshots"]["end"]["cells"][0] = len(other["snapshots"]["end"]["palette"])
                other["snapshots"]["end"]["palette"].append(LAMP_ON)
            else:
                other["samples"]["clock"]["rows"][1][0] = 23
            self.assertNotEqual(pm.trace_digest(pm.normalize(other)), digest, edit)

    def test_the_digest_is_the_canonical_text_hashed(self):
        trace = {"events": [[0, "wake", {"pending": 0}]], "snapshots": {}, "samples": {}}
        import hashlib
        text = b'heaton-voxel trace 1\n{"events":[[0,"wake",{"pending":0}]],' \
               b'"samples":{},"snapshots":{}}'
        self.assertEqual(pm.trace_digest(trace), hashlib.sha256(text).hexdigest())

    def test_a_canned_copy_normalizes_to_its_golden_digest(self):
        """Every copy of the canned run -- classes 0 and 255, in two
        repeats, each with its own reference, hash and wire-set order --
        leaves one trace, whose digest is pinned: the trace every copy of
        ``bench.lamp_line`` facing south left in G2, which ``bench.json``
        keeps key for key, and the trace of the hand-built copy above."""
        traces = [pm.normalize(copy) for result in canned_results()
                  for copy in result["copies"]]
        self.assertEqual(len(traces), 4)
        self.assertEqual({pm.trace_digest(trace) for trace in traces}, {GOLDEN})
        data = shipped("bench.json")
        self.assertEqual(shipped_case(data, "bench.lamp_line")["trace"], GOLDEN)
        self.assertEqual(data["traces"][GOLDEN], traces[0])
        self.assertEqual(pm.trace_digest(pm.normalize(lamp_line_copy())), GOLDEN)


class JudgeTests(unittest.TestCase):
    def setUp(self):
        self.case = bench("bench.lamp_line")

    def test_the_runs_a_verdict_records_are_the_fewest_any_launch_had(self):
        copies = [lamp_line_copy(self.case, index=i) for i in (0, 1, 2)]
        judgment = pm.judge(self.case, [(1, 1, {"copies": copies[:1]}),
                                        (1, 2, {"copies": copies[1:2]}),
                                        (2, 1, {"copies": copies[2:]})])
        self.assertEqual((judgment.launches, judgment.repeats, judgment.copies), (2, 1, 3))
        self.assertEqual(pm.count_faults(judgment, 3, 2, 1), [])
        found = pm.count_faults(judgment, 4, 2, 2)
        self.assertEqual(len(found), 1)
        self.assertIn("3 copies came back judged over 2 launches of 1 repeats, and the "
                      "plan stood 4 over 2 of 2", found[0])
        # Each count is held on its own: the copies can come back as many as
        # the plan stood while the launches or the repeats do not.
        for planned, launches, repeats in ((2, 2, 1), (3, 1, 1), (3, 2, 2)):
            with self.subTest(planned=planned, launches=launches, repeats=repeats):
                found = pm.count_faults(judgment, planned, launches, repeats)
                self.assertEqual(len(found), 1)
                self.assertIn(f"and the plan stood {planned} over {launches} of {repeats}",
                              found[0])

    def test_a_pass(self):
        copies = [lamp_line_copy(self.case, index=i) for i in (0, 77, 255)]
        judgment = pm.judge(self.case, [(1, 1, {"copies": copies[:2]}),
                                        (2, 3, {"copies": copies[2:]})])
        self.assertEqual(judgment.verdict, "pass")
        self.assertTrue(judgment.deterministic)
        self.assertEqual(judgment.measures, {"dark": 6, "lit": 2})
        self.assertEqual(judgment.played, {"minecraft:lever": ["powered"],
                                           "minecraft:redstone_lamp": ["lit"]})
        self.assertEqual(judgment.build_changes, {})
        self.assertEqual(judgment.classes, frozenset({0, 77, 255}))
        self.assertEqual((judgment.copies, judgment.held, judgment.launches,
                          judgment.repeats), (3, 3, 2, 1))
        self.assertEqual(list(judgment.traces), [judgment.trace])
        record = pm.case_record(judgment)
        self.assertEqual((record["verdict"], record["groups"], record["failures"],
                          record["spread"]), ("pass", None, None, None))
        self.assertEqual(record["runs"], {"launches": 2, "repeats": 1, "copies": 3})

    def test_traces_that_split_by_class_vary(self):
        early = [lamp_line_copy(self.case, index=i) for i in (0, 1)]
        late = [lamp_line_copy(self.case, index=i, dark=29) for i in (2, 3)]
        for copy in late:
            copy["snapshots"]["end"]["tick"] = 29
        seam = driver_copy(self.case, seamed_reference(self.case),
                           events=toggle_events(dark=29),
                           snapshots={"end": snapshot(box(self.case), 29)})
        judgment = pm.judge(self.case, [(1, 1, {"copies": early + late + [seam]})])
        self.assertEqual(judgment.verdict, "varies")
        self.assertFalse(judgment.deterministic)
        self.assertIsNone(judgment.trace)
        groups = {g.classes: g for g in judgment.groups}
        self.assertEqual(sorted(groups, key=min), [frozenset({0, 1}), frozenset({2, 3})])
        self.assertEqual(groups[frozenset({2, 3})].seams,
                         frozenset({sc.hash_class(seamed_reference(self.case),
                                                  self.case.size).residue}))
        self.assertEqual(judgment.spread["dark"], [6, 7])
        self.assertEqual(judgment.measures, {"lit": 2})
        record = pm.case_record(judgment)
        self.assertEqual(len(record["groups"]), 2)
        self.assertIsNone(record["failures"])
        text = sc.failed_text(record)
        self.assertTrue(text.startswith("toggle: every copy held, and the traces split "
                                        "into 2 groups by site"))

    def test_a_case_that_may_differ_by_chance_passes_split(self):
        case = box_case((3, 2, 3), dust=False, steps=(
            Wake(), Drop((1, 1, 1), "minecraft:stone"),
            WaitUntil((0, 0, 0), {"lit": "true"}, timeout=5, name="seen")),
            family="stubs")
        copies = []
        for number, satisfied in enumerate((3, 4)):
            copies.append(driver_copy(case, interior_reference(case, number), events=[
                {"tick": 0, "op": "wake", "immediate": [], "settle": [], "pending": 0},
                {"tick": 20, "op": "drop", "at": [1, 1, 1], "item": "minecraft:stone",
                 "count": 1, "entity": "minecraft:item"},
                {"tick": 20, "op": "wait_until", "label": "seen", "at": [0, 0, 0],
                 "since": 20, "satisfied": None, "state": "minecraft:stone"}]))
            copies[-1]["events"][2]["satisfied"] = None
            copies[-1]["events"][2]["state"] = f"minecraft:stone_{satisfied}"
        judgment = pm.judge(case, [(1, 1, {"copies": copies})])
        self.assertFalse(pm.deterministic_required(case))
        self.assertEqual(judgment.verdict, "pass")
        self.assertFalse(judgment.deterministic)
        self.assertEqual(judgment.spread, {"seen": [None, None]})

    def test_a_failure_names_its_local_cell(self):
        case = bench("bench.lamp_line", "west", True)
        lamp = case.scenario.steps[2].at
        lever = case.scenario.steps[1].at
        self.assertNotEqual(lamp, (5, 1, 2))
        copy = driver_copy(case, interior_reference(case, 5),
                           events=toggle_events(lit=None, lamp=lamp, lever=lever),
                           snapshots={"end": snapshot(box(case), 28)})
        judgment = pm.judge(case, [(1, 2, {"copies": [copy]})])
        self.assertEqual(judgment.verdict, "fail")
        self.assertEqual(judgment.held, 0)
        first = judgment.failures[0]
        self.assertEqual(first, {"scenario": "toggle", "launch": 1, "repeat": 2,
                                 "copy": "c005", "tick": 28, "observed": LAMP_OFF,
                                 "expect": "lit at (5, 1, 2) asked {lit: true}"})
        record = pm.case_record(judgment)
        self.assertEqual(sc.failed_text(record), "toggle: lit at (5, 1, 2) asked "
                         "{lit: true}, found minecraft:redstone_lamp[lit=false] at tick 28")
        self.assertEqual(record["measures"], {"dark": 6, "lit": None})

    def test_a_use_that_found_no_lever_is_a_failure_not_a_fault(self):
        copy = lamp_line_copy(self.case, found="minecraft:air", done=False, lit=None)
        result = pm.evaluate(self.case, copy)
        self.assertFalse(result.held)
        self.assertEqual(result.failures[0].kind, "stimulus")
        record = pm.failure_record(result.failures[0], 1, 1, "c000")
        self.assertEqual(record["expect"], "the use at (0, 1, 1) found minecraft:air")
        self.assertIsNone(record["observed"])
        self.assertIsNone(record["tick"])
        self.assertEqual(pm.placement_faults(self.case, copy), [])

    def test_the_wake_counts_cells_and_pending_ticks(self):
        copy = lamp_line_copy(self.case)
        copy["events"][0] = {
            "tick": 0, "op": "wake", "pending": 0,
            "immediate": [{"at": [3, 1, 1], "was": "a", "now": "b"}],
            "settle": [{"at": [3, 1, 1], "was": "b", "now": "c", "tick": 2},
                       {"at": [-1, 0, 0], "was": "x", "now": "y", "tick": 4}]}
        result = pm.evaluate(self.case, copy)
        self.assertEqual(result.wake_changes, 2)
        self.assertFalse(result.held)
        record = pm.failure_record(result.failures[0], 1, 1, "c000")
        self.assertEqual(record["expect"], "the wake changed 2 cells, first (3, 1, 1) "
                                           "from a to b")
        copy["events"][0] = {"tick": 0, "op": "wake", "immediate": [], "settle": [],
                             "pending": 3}
        result = pm.evaluate(self.case, copy)
        self.assertEqual(result.wake_changes, 0)
        self.assertEqual(pm.failure_record(result.failures[0], 1, 1, "c")["expect"],
                         "the wake changed 0 cells and left 3 scheduled ticks pending")
        case = bench("bench.observer_fires")
        fired = driver_copy(case, interior_reference(case), events=[
            {"tick": 0, "op": "wake", "pending": 1, "settle": [],
             "immediate": [{"at": [1, 1, 0], "was": "a", "now": "b"}]},
            {"tick": 0, "op": "wait_until", "label": "fired", "at": [1, 1, 1],
             "since": 0, "satisfied": 2,
             "state": "minecraft:observer[facing=north,powered=true]"}])
        result = pm.evaluate(case, fired)
        self.assertTrue(result.held)
        self.assertEqual((result.wake_changes, result.measures), (1, {"fired": 2}))

    def test_measures_count_from_the_last_stimulus(self):
        case = box_case((3, 2, 3), dust=False, family="stubs", steps=(
            Wake(), Use((0, 0, 0)), Wait(5),
            Expect((0, 0, 0), {"powered": "true"}, name="at_once"),
            Pulse((2, 0, 0), 2),
            WaitUntil((1, 1, 1), {"lit": "true"}, timeout=10, name="later"),
            Delay(((0, 0, 0), {"powered": "true"}), ((1, 1, 1), {"lit": "true"}), 2,
                  timeout=40, name="gap")))
        events = [
            {"tick": 0, "op": "wake", "immediate": [], "settle": [], "pending": 0},
            {"tick": 20, "op": "use", "at": [0, 0, 0], "done": True, "found": "minecraft:lever"},
            {"tick": 25, "op": "record", "label": "at_once", "at": [0, 0, 0],
             "state": "minecraft:lever[powered=true]"},
            {"tick": 25, "op": "pulse", "at": [2, 0, 0], "ticks": 2, "was": "minecraft:air",
             "done": True},
            {"tick": 25, "op": "wait_until", "label": "later", "at": [1, 1, 1],
             "since": 25, "satisfied": 26, "state": LAMP_ON},
            {"tick": 27, "op": "pulse_end", "at": [2, 0, 0], "now": "minecraft:air"},
            {"tick": 26, "op": "watch", "label": "gap", "since": 25, "first": 27,
             "then": 29}]

        def judged(first, then):
            events[6].update(first=first, then=then)
            return pm.evaluate(case, driver_copy(case, interior_reference(case),
                                                 events=events))

        result = judged(27, 29)
        self.assertEqual(result.measures, {"at_once": 5, "later": 1, "gap": 2})
        self.assertTrue(result.held)
        result = judged(27, 30)
        self.assertEqual(result.measures["gap"], 3)
        self.assertFalse(result.held)
        self.assertEqual(result.failures[0].found, "3 ticks later")
        result = judged(27, None)
        self.assertIsNone(result.measures["gap"])
        self.assertEqual(result.failures[0].found, "the second never held")
        result = judged(28, 27)
        self.assertIsNone(result.measures["gap"])
        self.assertEqual(result.failures[0].found, "the second held 1 tick before the first")
        # The watch began at 26, a tick after the pulse: a condition its
        # first reading found holding held from some tick of the two.
        for first, then, which in ((26, 28, "first"), (27, 26, "second")):
            with self.subTest(first=first, then=then):
                result = judged(first, then)
                self.assertIsNone(result.measures["gap"])
                self.assertFalse(result.held)
                self.assertEqual(result.failures[0].found,
                                 f"the {which} already holding on the watch's first reading")

    def test_a_window_read_after_it_closed_shows_nothing(self):
        """An ``Expect`` whose step began after its window closed and found
        the cell holding on its first reading shows nothing about the
        window: it fails, and its count is no measure."""
        case = box_case((6, 2, 3), dust=False, family="stubs", steps=(
            Wake(), Use((0, 1, 1)), Wait(20),
            Expect((5, 1, 2), {"lit": "true"}, within=4, name="lit_late")))
        events = [{"tick": 0, "op": "wake", "immediate": [], "settle": [], "pending": 0},
                  {"tick": 20, "op": "use", "at": [0, 1, 1], "done": True,
                   "found": LEVER_OFF},
                  {"tick": 40, "op": "wait_until", "label": "lit_late", "at": [5, 1, 2],
                   "since": 20, "satisfied": 40, "state": LAMP_ON}]
        result = pm.evaluate(case, driver_copy(case, interior_reference(case),
                                               events=events))
        self.assertFalse(result.held)
        self.assertEqual(result.measures, {"lit_late": None})
        record = pm.failure_record(result.failures[0], 1, 1, "c000")
        self.assertEqual(sc.failed_text(dict(
            scenario_name="rest", verdict="fail", failures=[record])),
            "rest: lit_late at (5, 1, 2) asked {lit: true} within 4 ticks of the stimulus "
            "at tick 20, found minecraft:redstone_lamp[lit=true] on the step's first "
            "reading at tick 40")
        self.assertEqual(unexcused(scan_source(f"x = {record['expect']!r}\n"
                                               f"y = {record['observed']!r}\n")), [])
        # Read inside its window and holding at once: it holds, and when it
        # first held is unknown, so no measure.
        case = box_case((6, 2, 3), dust=False, family="stubs", steps=(
            Wake(), Use((0, 1, 1)), Wait(2),
            Expect((5, 1, 2), {"lit": "true"}, within=4, name="lit_late")))
        events[2].update(tick=22, satisfied=22)
        result = pm.evaluate(case, driver_copy(case, interior_reference(case),
                                               events=events))
        self.assertTrue(result.held)
        self.assertEqual(result.measures, {"lit_late": None})
        # At the window's edge: first read on its last tick, 4 after the
        # stimulus, it holds, still with no measure; first read one tick
        # later, it fails.
        for wait, held in ((4, True), (5, False)):
            with self.subTest(wait=wait):
                case = box_case((6, 2, 3), dust=False, family="stubs", steps=(
                    Wake(), Use((0, 1, 1)), Wait(wait),
                    Expect((5, 1, 2), {"lit": "true"}, within=4, name="lit_late")))
                events[2].update(tick=20 + wait, satisfied=20 + wait)
                result = pm.evaluate(case, driver_copy(case, interior_reference(case),
                                                       events=events))
                self.assertEqual(result.held, held)
                self.assertEqual(result.measures, {"lit_late": None})
                self.assertEqual([failure.tick for failure in result.failures],
                                 [] if held else [20 + wait])
        # A WaitUntil is no assertion: read late it holds the steps, and
        # measures nothing.
        case = box_case((6, 2, 3), dust=False, family="stubs", steps=(
            Wake(), Use((0, 1, 1)), Wait(20),
            WaitUntil((5, 1, 2), {"lit": "true"}, timeout=4, name="lit_late")))
        events[2].update(tick=40, satisfied=40)
        result = pm.evaluate(case, driver_copy(case, interior_reference(case),
                                               events=events))
        self.assertTrue(result.held)
        self.assertEqual(result.measures, {"lit_late": None})
        # Begun on the stimulus's own tick, a reading that holds at once is
        # a count of 0.
        case = box_case((6, 2, 3), dust=False, family="stubs", steps=(
            Wake(), Use((0, 1, 1)),
            Expect((5, 1, 2), {"lit": "true"}, within=4, name="lit_late")))
        events[2].update(tick=20, satisfied=20)
        result = pm.evaluate(case, driver_copy(case, interior_reference(case),
                                               events=events))
        self.assertTrue(result.held)
        self.assertEqual(result.measures, {"lit_late": 0})

    def test_a_delay_whose_watch_began_late_is_no_delay(self):
        """A ``Delay`` read from a watch that began a tick after the
        stimulus, its first condition already holding, shows no gap: the
        lever went on at 20, the lamp at 23, three ticks, and the watch's
        first reading at 21 would have called it two."""
        steps = (Wake(), Use((0, 1, 1)), Wait(1),
                 Delay(((0, 1, 1), {"powered": "true"}), ((5, 1, 2), {"lit": "true"}), 2,
                       timeout=40, name="d"))
        case = box_case((6, 2, 3), dust=False, family="stubs", steps=steps)
        events = [{"tick": 0, "op": "wake", "immediate": [], "settle": [], "pending": 0},
                  {"tick": 20, "op": "use", "at": [0, 1, 1], "done": True,
                   "found": LEVER_OFF},
                  {"tick": 21, "op": "watch", "label": "d", "since": 20, "first": 21,
                   "then": 23}]
        result = pm.evaluate(case, driver_copy(case, interior_reference(case),
                                               events=events))
        self.assertFalse(result.held)
        self.assertEqual(result.measures, {"d": None})
        record = pm.failure_record(result.failures[0], 1, 1, "c000")
        self.assertEqual(record["expect"], "d at (0, 1, 1) asked {powered: true}, then "
                                           "(5, 1, 2) {lit: true} 2 ticks later, after "
                                           "the stimulus at tick 20")
        self.assertEqual((record["observed"], record["tick"]),
                         ("the first already holding on the watch's first reading", 21))
        # The same watch begun on the stimulus's tick: the lever's first
        # reading is the stimulus's own, and the gap is the delay.
        case = box_case((6, 2, 3), dust=False, family="stubs",
                        steps=steps[:2] + steps[3:])
        events[2].update(tick=20, first=20, then=22)
        result = pm.evaluate(case, driver_copy(case, interior_reference(case),
                                               events=events))
        self.assertTrue(result.held)
        self.assertEqual(result.measures, {"d": 2})

    def test_what_the_driver_did_not_record_is_the_harnesss(self):
        """A key the driver writes for a step, left out, is no value: the
        wake's changes and pending ticks; a use's or press's ``at``,
        ``found`` and ``done``; a pulse's ``done``, and its ``was`` when a
        block entity kept it from standing; a record's ``state``; a
        window's ``since``, ``satisfied`` and ``state``; a watch's
        ``since``, ``first`` and ``then``. Each is the harness's fault,
        never a default: a record read as some state where none was
        recorded would judge the machine failed at every ``Expect`` read at
        once."""
        copy = lamp_line_copy(self.case)
        self.assertTrue(pm.evaluate(self.case, copy).held)
        for event, key in ((0, "pending"), (0, "immediate"), (0, "settle"), (1, "at"),
                           (1, "done"), (1, "found"), (2, "since"), (2, "satisfied"),
                           (2, "state")):
            with self.subTest(op=copy["events"][event]["op"], key=key):
                broken = json.loads(json.dumps(copy))
                del broken["events"][event][key]
                with self.assertRaises(ValueError) as caught:
                    pm.evaluate(self.case, broken)
                self.assertIn(f"recorded no {key!r}", str(caught.exception))
        case = box_case((3, 2, 3), dust=False, family="stubs", steps=(
            Wake(), Use((0, 0, 0)),
            Expect((0, 0, 0), {"powered": "true"}, name="on"),
            Pulse((2, 0, 0), 2),
            Delay(((0, 0, 0), {"powered": "true"}), ((1, 1, 1), {"lit": "true"}), 2,
                  timeout=40, name="d")))
        events = [{"tick": 0, "op": "wake", "immediate": [], "settle": [], "pending": 0},
                  {"tick": 20, "op": "use", "at": [0, 0, 0], "done": True,
                   "found": "minecraft:lever"},
                  {"tick": 20, "op": "record", "label": "on", "at": [0, 0, 0],
                   "state": "minecraft:lever[powered=true]"},
                  {"tick": 20, "op": "pulse", "at": [2, 0, 0], "ticks": 2,
                   "was": "minecraft:air", "done": True},
                  {"tick": 20, "op": "watch", "label": "d", "since": 20, "first": 20,
                   "then": 22},
                  {"tick": 22, "op": "pulse_end", "at": [2, 0, 0], "now": "minecraft:air"}]

        def evaluated(events):
            return pm.evaluate(case, driver_copy(case, interior_reference(case),
                                                 events=events))

        self.assertTrue(evaluated(events).held)
        # A pulse that met a block entity at its cell did not stand, and
        # then records what stood there, which the failure says.
        chest ="minecraft:chest[facing=north,type=single,waterlogged=false]"
        stopped = [dict(event) for event in events]
        stopped[3].update(done=False, was=chest)
        self.assertEqual([(failure.kind, failure.found)
                          for failure in evaluated(stopped).failures], [("stimulus", chest)])
        for written, event, key in ((events, 2, "state"), (events, 3, "done"),
                                    (stopped, 3, "was"), (events, 4, "since"),
                                    (events, 4, "first"), (events, 4, "then")):
            with self.subTest(op=written[event]["op"], key=key):
                broken = [dict(item) for item in written]
                del broken[event][key]
                with self.assertRaises(ValueError) as caught:
                    evaluated(broken)
                self.assertIn(f"recorded no {key!r}", str(caught.exception))

    def test_a_trace_that_does_not_follow_the_scenario_is_the_harnesss(self):
        copy = lamp_line_copy(self.case)
        del copy["events"][3]
        with self.assertRaises(ValueError):
            pm.evaluate(self.case, copy)
        copy = lamp_line_copy(self.case)
        copy["events"][2]["since"] = 3
        with self.assertRaises(ValueError):
            pm.evaluate(self.case, copy)
        copy = lamp_line_copy(self.case)
        copy["events"][2]["state"] = LAMP_OFF
        with self.assertRaises(ValueError):
            pm.evaluate(self.case, copy)

    def test_an_unchanged_snapshot_is_compared_whole(self):
        case = box_case((3, 2, 3), dust=False, family="stubs", steps=(
            Snapshot("rest"), Wake(), Use((0, 0, 0)), Unchanged("rest")))
        texts = box(case)
        events = [{"tick": 0, "op": "wake", "immediate": [], "settle": [], "pending": 0},
                  {"tick": 20, "op": "use", "at": [0, 0, 0], "done": True,
                   "found": "minecraft:stone"}]
        same = driver_copy(case, interior_reference(case), events=events, snapshots={
            "rest": snapshot(texts, 0), "_unchanged_3": snapshot(texts, 20)})
        self.assertTrue(pm.evaluate(case, same).held)
        moved = box(case, {(1, 1, 1): "minecraft:stone"})
        other = driver_copy(case, interior_reference(case), events=events, snapshots={
            "rest": snapshot(texts, 0), "_unchanged_3": snapshot(moved, 20)})
        result = pm.evaluate(case, other)
        self.assertFalse(result.held)
        record = pm.failure_record(result.failures[0], 1, 1, "c000")
        self.assertEqual(record["expect"], "expect #3 asked every cell as snapshot rest "
                                           "held it")
        self.assertEqual(record["observed"], "minecraft:stone at (1, 1, 1), where it "
                                             "held minecraft:air")

    def test_play_is_what_changes_after_the_wake(self):
        copy = lamp_line_copy(self.case)
        # A correction inside the wake is rest, not play; a repeater's delay
        # changed after it is the build, never play.
        copy["events"][0]["settle"] = [{"at": [5, 1, 2], "was": LAMP_OFF, "now": LAMP_ON,
                                        "tick": 3}]
        copy["events"][0]["settle"].append(
            {"at": [5, 1, 2], "was": LAMP_ON, "now": LAMP_OFF, "tick": 4})
        slower = "minecraft:repeater[delay=2,facing=west,locked=false,powered=false]"
        copy["snapshots"]["end"] = snapshot(box(self.case, {(4, 1, 2): slower}), 28)
        result = pm.evaluate(self.case, copy)
        self.assertEqual(result.played, frozenset({("minecraft:lever", "powered"),
                                                   ("minecraft:redstone_lamp", "lit")}))
        self.assertEqual(result.build_changes, frozenset({("minecraft:repeater", "delay")}))
        self.assertEqual(result.wake_changes, 1)
        self.assertFalse(result.held)

    def test_a_wake_that_records_without_judging_teaches_no_play(self):
        # bench.observer_fires: its wake turns the line next to the observer
        # into a cross, and the observer fires two ticks later. That is the
        # wake's doing, never play, and nothing such a case shows after its
        # wake is the build's either. Read here as firing with its facing
        # turned too, a property the build owns, the same events under a
        # judged wake show the observer's powered as play and its facing as
        # a build change; under the bench's own wake, neither.
        case = bench("bench.observer_fires")
        turned = OBSERVER_ON.replace("facing=north", "facing=south")
        events = [{"tick": 0, "op": "wake", "pending": 1, "settle": [],
                   "immediate": [{"at": [1, 1, 0], "was": DUST_LINE, "now": CROSS}]},
                  {"tick": 0, "op": "wait_until", "label": "fired", "at": [1, 1, 1],
                   "since": 0, "satisfied": 2, "state": turned}]
        result = pm.evaluate(case, driver_copy(case, interior_reference(case),
                                               events=events))
        self.assertTrue(result.held)
        self.assertEqual((result.played, result.build_changes), (frozenset(), frozenset()))
        judged = pm.compile_layout_cases(
            "bench.observer_judged", "bench", case.layout,
            (Scenario("fires", (Wake(settle=0, changes=1),
                                Expect((1, 1, 1), {"powered": "true"}, within=4,
                                       name="fired"))),), frames=(("south", False),))[0]
        result = pm.evaluate(judged, driver_copy(judged, interior_reference(judged),
                                                 events=events))
        self.assertEqual((result.played, result.build_changes),
                         (frozenset({("minecraft:observer", "powered")}),
                          frozenset({("minecraft:observer", "facing")})))

    def test_a_failing_case_plays_nothing(self):
        copy = lamp_line_copy(self.case, lit=None)
        judgment = pm.judge(self.case, [(1, 1, {"copies": [copy]})])
        self.assertEqual(judgment.verdict, "fail")
        self.assertIsNone(judgment.played)
        self.assertIsNone(pm.case_record(judgment)["played"])

    def test_deterministic_required(self):
        def dropper(*counts):
            layout = Schematic.new(1, 1, 1, DV)
            layout.set_block(0, 0, 0, "minecraft:dropper[facing=up,triggered=false]")
            items = TagList([TagCompound({"Slot": TagInt(i), "id": TagString(
                "minecraft:stone"), "count": TagInt(c)}) for i, c in enumerate(counts)], 10)
            layout.set_block_entity(0, 0, 0, TagCompound({
                "id": TagString("minecraft:dropper"), "Items": items}))
            return layout
        quiet_scenario = Scenario("s", (Wake(),))
        self.assertFalse(pm.deterministic_required(
            SimpleNamespace(layout=dropper(1, 2), scenario=quiet_scenario)))
        self.assertTrue(pm.deterministic_required(
            SimpleNamespace(layout=dropper(5), scenario=quiet_scenario)))
        self.assertTrue(pm.deterministic_required(
            SimpleNamespace(layout=dropper(5, 0), scenario=quiet_scenario)))
        self.assertFalse(pm.deterministic_required(SimpleNamespace(
            layout=dropper(), scenario=Scenario("d", (Wake(), Drop((0, 0, 0),
                                                                   "minecraft:stone"))))))
        self.assertTrue(pm.deterministic_required(self.case))

    def test_a_case_that_is_not_positional_covers_every_site(self):
        case = bench("bench.observer_rest")
        self.assertFalse(case.positional)
        copies = [driver_copy(case, interior_reference(case, i), events=[
            {"tick": 0, "op": "wake", "immediate": [], "settle": [], "pending": 0}])
            for i in (11, 48)]
        judgment = pm.judge(case, [(1, 1, {"copies": copies[:1]}),
                                   (1, 2, {"copies": copies[1:]})])
        self.assertEqual(judgment.verdict, "pass")
        record = pm.case_record(judgment)
        self.assertEqual((record["classes"], record["seams"], record["positional"]),
                         ([11, 48], [], False))
        data = {"format": 1, "family": "bench", **HEADER, "cases": [record],
                "traces": dict(judgment.traces)}
        verdict = sc.fixture_verdicts(data)[case.pin][0]
        self.assertEqual(verdict.classes, proven.ALL_CLASSES)
        for reference in ((0, 0, 0), seamed_reference(case), (123, 45, -678)):
            self.assertTrue(sc.covers(verdict, reference, case.size))

    def test_the_canned_copies_judge_a_pass(self):
        """The canned run judged as a vendoring run judges it: a pass, one
        trace (the golden one), the lamp lit 2 ticks and dark 6 after each
        use, the lever and the lamp played and nothing of the build
        changed, at classes 0 and 255 over one launch of two repeats."""
        judgment = pm.judge(self.case, [(1, result["run"], result)
                                        for result in canned_results()])
        self.assertEqual((judgment.verdict, judgment.deterministic, judgment.trace,
                          list(judgment.traces)), ("pass", True, GOLDEN, [GOLDEN]))
        self.assertEqual(judgment.measures, {"dark": 6, "lit": 2})
        self.assertEqual(judgment.played, {"minecraft:lever": ["powered"],
                                           "minecraft:redstone_lamp": ["lit"]})
        self.assertEqual(judgment.build_changes, {})
        self.assertEqual((judgment.classes, judgment.seams), (frozenset({0, 255}), frozenset()))
        self.assertEqual((judgment.launches, judgment.repeats, judgment.copies, judgment.held,
                          judgment.wake_changes), (1, 2, 4, 4, 0))
        self.assertEqual(pm.count_faults(judgment, 4, 1, 2), [])
        record = pm.case_record(judgment)
        self.assertEqual((record["verdict"], record["classes"], record["seams"], record["runs"],
                          record["groups"], record["failures"]),
                         ("pass", [0, 255], [], {"launches": 1, "repeats": 2, "copies": 4},
                          None, None))
        self.assertIsNone(sc.failed_text(record))

    def test_an_edited_canned_copy_judges_as_the_hand_built_copy_it_mirrors(self):
        """One edit made to a canned copy and to the hand-built copy above
        gives one outcome, trace and all, since the two copies leave one
        trace: the lamp never lit; no lever where the use was, a failure
        and no fault; the lamp dark a tick late, which still holds; the
        wake moving a cell, or leaving ticks pending. A record left out or
        an event missing is the harness's fault in both."""
        canned = canned_results()[0]["copies"][0]
        built = lamp_line_copy(self.case)
        moved = {"at": [3, 1, 1], "was": pm._DUST_WS, "now": pm._DUST_CROSS, "tick": 2}
        for name, edit, first, measures in (
                ("the lamp never lit",
                 lambda c: c["events"][2].update(satisfied=None, state=LAMP_OFF),
                 "lit at (5, 1, 2) asked {lit: true}", {"dark": 6, "lit": None}),
                ("no lever where the use was",
                 lambda c: c["events"][1].update(found="minecraft:air", done=False),
                 "the use at (0, 1, 1) found minecraft:air", {"dark": 6, "lit": 2}),
                ("the lamp dark a tick late",
                 lambda c: (c["events"][4].update(satisfied=29),
                            c["snapshots"]["end"].update(tick=29)),
                 None, {"dark": 7, "lit": 2}),
                ("the wake moved a cell",
                 lambda c: c["events"][0]["settle"].append(dict(moved)),
                 f"the wake changed 1 cells, first (3, 1, 1) from {pm._DUST_WS} to "
                 f"{pm._DUST_CROSS}", {"dark": 6, "lit": 2}),
                ("the wake left ticks pending",
                 lambda c: c["events"][0].update(pending=3),
                 "the wake changed 0 cells and left 3 scheduled ticks pending",
                 {"dark": 6, "lit": 2})):
            with self.subTest(name):
                edited, hand = json.loads(json.dumps(canned)), json.loads(json.dumps(built))
                edit(edited)
                edit(hand)
                found = pm.evaluate(self.case, edited)
                self.assertEqual(found, pm.evaluate(self.case, hand))
                self.assertEqual([pm.failure_record(f, 1, 1, "c000")["expect"]
                                  for f in found.failures], [first] if first else [])
                self.assertEqual((found.held, found.measures), (first is None, measures))
        for name, edit, words in (
                ("an event missing", lambda c: c["events"].pop(3), "is use"),
                ("a window's since left out", lambda c: c["events"][2].pop("since"),
                 "recorded no 'since'"),
                ("a use's found left out", lambda c: c["events"][1].pop("found"),
                 "recorded no 'found'")):
            for source, copy in (("canned", json.loads(json.dumps(canned))),
                                 ("hand-built", json.loads(json.dumps(built)))):
                with self.subTest(name, copy=source):
                    edit(copy)
                    with self.assertRaises(ValueError) as caught:
                        pm.evaluate(self.case, copy)
                    self.assertIn(words, str(caught.exception))

    def test_the_canned_run_edited_judges_as_the_game_judged_the_bench(self):
        """Edits across the whole canned run: the lamp dark a tick late at
        class 255 alone splits the traces by class, and a case that must
        be identical varies; the lamp never lit fails every copy, its line
        the one the game gave ``bench.lamp_line_twin`` in G2, and what a
        failing case played reaches no table."""
        late = canned_results()
        for result in late:
            for copy in result["copies"]:
                if copy["label"] == "c255":
                    copy["events"][4]["satisfied"] = 29
                    copy["snapshots"]["end"]["tick"] = 29
        judgment = pm.judge(self.case, [(1, r["run"], r) for r in late])
        self.assertEqual((judgment.verdict, judgment.deterministic, judgment.trace),
                         ("varies", False, None))
        self.assertEqual(sorted((sorted(g.classes), sorted(g.seams), g.copies, g.held)
                                for g in judgment.groups),
                         [([0], [], 2, True), ([255], [], 2, True)])
        self.assertEqual((judgment.measures, judgment.spread),
                         ({"lit": 2}, {"dark": [6, 7], "lit": [2, 2]}))
        never = canned_results()
        for result in never:
            for copy in result["copies"]:
                copy["events"][2].update(satisfied=None, state=LAMP_OFF)
        judgment = pm.judge(self.case, [(1, r["run"], r) for r in never])
        self.assertEqual((judgment.verdict, judgment.held, judgment.copies, judgment.played),
                         ("fail", 0, 4, None))
        record = pm.case_record(judgment)
        self.assertEqual(len(record["failures"]), 4)
        twin = sc.verdict_for(bench("bench.lamp_line_twin").pin, "south", False)
        self.assertEqual(sc.failed_text(record), twin.failed)


class GateTests(unittest.TestCase):
    def setUp(self):
        self.case = bench("bench.lamp_line")
        self.copy = lamp_line_copy(self.case, index=137)

    def test_placement_holds_as_placed(self):
        self.assertEqual(pm.placement_faults(self.case, self.copy), [])
        seam = driver_copy(self.case, seamed_reference(self.case))
        self.assertEqual(pm.placement_faults(self.case, seam), [])

    def test_a_hash_off_by_one(self):
        self.copy["hash"] += 1
        found = pm.placement_faults(self.case, self.copy)
        self.assertEqual(len(found), 1)
        self.assertIn("hashed", found[0])

    def test_a_set_order_permuted(self):
        order = self.copy["set_order"]
        order[0], order[1] = order[1], order[0]
        found = pm.placement_faults(self.case, self.copy)
        self.assertEqual(len(found), 1)
        self.assertIn("wire set", found[0])

    def test_a_label_the_site_is_not(self):
        self.copy["label"] = "c138"
        self.assertIn("planned as c138", pm.placement_faults(self.case, self.copy)[0])
        self.copy["label"] = "s00"
        self.assertIn("planned seamed", pm.placement_faults(self.case, self.copy)[0])

    def test_a_placed_cell_changed(self):
        placed = self.copy["snapshots"]["_placed"]
        placed["palette"].append("minecraft:granite")
        placed["cells"][-1] = len(placed["palette"]) - 1
        found = pm.placement_faults(self.case, self.copy)
        self.assertEqual(len(found), 1)
        self.assertIn("placed minecraft:granite at (6, 2, 3)", found[0])

    def test_a_void_reads_as_air_and_a_block_there_is_refused(self):
        circuit = stub_circuit()
        case = pm.compile_circuit_cases("stub.rule", "stubs", circuit,
                                        Scenario("s", (Wake(),)), expect="pass",
                                        frames=(("east", True),))[0]
        voids = [cell for cell in ((x, y, z) for x in range(case.layout.size[0])
                                   for y in range(case.layout.size[1])
                                   for z in range(case.layout.size[2]))
                 if case.layout.get_block(*cell).name == "minecraft:structure_void"]
        self.assertTrue(voids)
        reference = interior_reference(case)
        copy = driver_copy(case, reference)
        self.assertNotIn("minecraft:structure_void", copy["snapshots"]["_placed"]["palette"])
        self.assertEqual(pm.placement_faults(case, copy), [])
        texts = box(case, {voids[0]: "minecraft:stone"})
        copy["snapshots"]["_placed"] = snapshot(texts, 0)
        found = pm.placement_faults(case, copy)
        self.assertEqual(len(found), 1)
        self.assertIn(f"placed minecraft:stone at {voids[0]}", found[0])
        self.assertIn("leaves it void", found[0])

    def test_a_block_entity_is_held_by_its_place_and_its_state(self):
        """The driver records a block entity as ``saveWithoutMetadata``
        writes it, with no id (javap 26.3): gate 2 holds one to be there,
        and readable, wherever the layout holds one, its type being its
        block's, which the states compared hold."""
        layout = Schematic.new(1, 1, 1, DV)
        layout.set_block(0, 0, 0, "minecraft:chest[facing=north,type=single,waterlogged=false]")
        layout.set_block_entity(0, 0, 0, parse_snbt('{id:"minecraft:chest",Items:[]}'))
        case = SimpleNamespace(rule="stub.chest", facing="south", mirrored=False,
                               layout=layout, size=(1, 1, 1), reference=(0, 0, 0))
        reference = (993 + 37, 0, 0)

        def placed(entities):
            shot = snapshot(pm.placement_expectation(case), 0, entities)
            if entities is None:
                del shot["block_entities"]
            return {"label": f"c{sc.site_class(reference, (1, 1, 1)):03d}",
                    "reference": list(reference), "hash": sc.position_hash(*reference),
                    "set_order": list(sc.wire_set_order(*reference)),
                    "snapshots": {"_placed": shot}}

        self.assertEqual(pm.placement_faults(case, placed({"0,0,0": "{Items:[]}"})), [])
        for entities, words in (({}, "placed none there"),
                                ({"1,0,0": "{Items:[]}"}, "placed none there"),
                                ({"0,0,0": "{Items:["}, "does not read"),
                                (None, "records no block entities")):
            with self.subTest(entities=entities):
                found = pm.placement_faults(case, placed(entities))
                self.assertEqual(len(found), 1)
                self.assertIn(words, found[0])

    def judgment(self, case, outcomes):
        observed = []
        for number, (reference, result) in enumerate(outcomes):
            label = sc.hash_class(reference, case.size)
            observed.append(pm.Observed(1 + number % 2, 1 + number % 5,
                                        f"c{label.index:03d}" if label.interior else "s00",
                                        reference, result))
        return pm.verdict_of(case, observed, {o.outcome.trace: {"events": []}
                                              for o in observed})

    def references(self, case, count):
        sweep = pm.plan_sweep(case, (0, 5 + case.reference[1], 0))
        return [c.reference for c in sweep.copies[:count]]

    def test_a_twin_that_passes(self):
        twin = bench("bench.lamp_line_twin")
        judgment = self.judgment(twin, [(r, outcome()) for r in self.references(twin, 3)])
        faults, findings = pm.expectation_faults(judgment)
        self.assertEqual(judgment.verdict, "pass")
        self.assertEqual(len(faults), 2)
        self.assertIn("expects fail", faults[0])
        self.assertIn("proves nothing there", faults[1])
        self.assertEqual(findings, [])

    def test_a_twin_failing_at_one_class_and_holding_at_the_rest(self):
        twin = bench("bench.lamp_line_twin")
        failure = pm.Failure("toggle", "lit", (5, 1, 2), "{lit: true}", LAMP_OFF, 28,
                             "assertion")
        references = self.references(twin, 4)
        results = [outcome("f", held=False, failures=[failure])] + [outcome()] * 3
        judgment = self.judgment(twin, list(zip(references, results)))
        self.assertEqual(judgment.verdict, "fail")
        self.assertEqual(judgment.held, 3)
        faults, _ = pm.expectation_faults(judgment)
        self.assertEqual(len(faults), 1)
        held = sorted(sc.hash_class(r, twin.size).index for r in references[1:])
        self.assertIn(f"classes {sc._ranges(held)}", faults[0])
        self.assertIn("the twin held in 3 of 4 copies", faults[0])
        all_failing = self.judgment(twin, [(r, outcome("f", held=False, failures=[failure]))
                                           for r in references])
        self.assertEqual(pm.expectation_faults(all_failing), ([], []))

    def test_a_parts_rig_that_fails(self):
        rig = box_case((3, 2, 3), family="parts")
        failure = pm.Failure("rest", "the wake", None, "the wake changed 1 cells, first "
                             "(0, 0, 2) from a to b", None, None, "wake")
        judgment = self.judgment(rig, [(r, outcome("f", held=False, failures=[failure]))
                                       for r in self.references(rig, 2)])
        faults, findings = pm.expectation_faults(judgment)
        self.assertEqual(len(faults), 1)
        self.assertIn("expects pass", faults[0])

    def test_a_catalog_case_that_fails_is_a_finding_not_a_fault(self):
        rule = box_case((3, 2, 3), family="amenities")
        failure = pm.Failure("rest", "the wake", None, "the wake changed 1 cells, first "
                             "(0, 0, 2) from a to b", None, None, "wake")
        judgment = self.judgment(rule, [(r, outcome("f", held=False, failures=[failure]))
                                        for r in self.references(rule, 2)])
        faults, findings = pm.expectation_faults(judgment)
        self.assertEqual(faults, [])
        self.assertEqual(len(findings), 1)
        self.assertIn("the game's verdict is fail", findings[0])
        text = pm.compose_family("amenities", HEADER, [judgment])
        record = json.loads(text)["cases"][0]
        self.assertEqual(record["verdict"], "fail")
        with quiet() as out:
            self.assertEqual(pm.conclude([], [], findings, vendor=False), 0)
        self.assertIn("findings:", out.getvalue())

    def locational(self, flip=(), third=()):
        case = bench("bench.locational")
        sweep = pm.plan_sweep(case, (0, 5, 0))
        size = pm._structure_size(case)
        observed, traces = [], {}
        for number, copy in enumerate(sweep.copies[:40]):
            winner = pm.predict_locational(copy.reference)
            if number in flip:
                winner = {"east": "west", "west": "east"}[winner]
            head = "east" if winner == "west" else "west"
            texts = box(case, {(1, 1, 0): f"minecraft:piston_head[facing={head},"
                                          f"short=false,type=normal]"})
            # A copy of ``third`` leaves the same winner in another trace.
            trace = {"events": [[4, "pulse_end", {}]] if number in third else [],
                     "samples": {}, "snapshots": {"after": pm._snapshot(
                         snapshot(texts, 12))}}
            digest = pm.trace_digest(trace)
            traces[digest] = trace
            observed.append(pm.Observed(1, 1, copy.label, copy.reference,
                                        outcome(digest)))
        self.assertEqual(pm._structure_size(case), size)
        return pm.verdict_of(case, observed, traces), observed

    def test_locational_split_as_predicted(self):
        judgment, observed = self.locational()
        self.assertEqual(judgment.verdict, "varies")
        self.assertEqual(len(judgment.groups), 2)
        self.assertEqual(pm.locational_faults(judgment, observed), [])
        self.assertEqual(pm.expectation_faults(judgment), ([], []))

    def test_locational_in_more_traces_than_the_split(self):
        judgment, observed = self.locational(third=(5,))
        self.assertEqual(len(judgment.groups), 3)
        found = pm.locational_faults(judgment, observed)
        self.assertEqual(len(found), 1)
        self.assertIn("3 traces, where the race splits into exactly 2", found[0])

    def test_locational_split_against_the_prediction(self):
        judgment, observed = self.locational(flip=(3,))
        found = pm.locational_faults(judgment, observed)
        self.assertEqual(len(found), 1)
        self.assertIn("1 copies split against the prediction", found[0])

    def test_locational_sampled_where_one_piston_wins_passes_as_one_trace(self):
        case = bench("bench.locational")
        sweep = pm.plan_sweep(case, (0, 5, 0))
        diagonal = [c for c in sweep.copies if c.hash_class.index in pm.DIAGONAL]
        self.assertEqual({pm.predict_locational(c.reference) for c in diagonal}, {"west"})
        texts = box(case, {(1, 1, 0): "minecraft:piston_head[facing=east,short=false,"
                                      "type=normal]"})
        trace = {"events": [], "samples": {},
                 "snapshots": {"after": pm._snapshot(snapshot(texts, 12))}}
        digest = pm.trace_digest(trace)
        observed = [pm.Observed(1, 1, c.label, c.reference, outcome(digest))
                    for c in diagonal]
        judgment = pm.verdict_of(case, observed, {digest: trace})
        self.assertEqual(judgment.verdict, "pass")
        self.assertEqual(pm.locational_faults(judgment, observed), [])
        self.assertEqual(pm.expectation_faults(judgment), ([], []))
        forced = judgment._replace(verdict="varies")
        self.assertIn("make it pass", pm.locational_faults(forced, observed)[0])

    def test_the_prediction_is_the_wire_sets_order(self):
        for reference in ((0, 5, 0), (17, 5, 999), (-40, 5, 12345)):
            order = sc.wire_set_order(*(c + 1 for c in reference))
            east = order.index("east") < min(order.index("north"), order.index("west"))
            self.assertEqual(pm.predict_locational(reference), "east" if east else "west")
        # At a seam north and west of the dust fall in buckets apart, and
        # east can stand between them, so each half of the rule decides: an
        # east piston needs the east update before both.
        size = bench("bench.locational").size
        for reference, order in (((-1147, 5, 0), "up west self south east down north"),
                                 ((-1132, 5, 0), "self north south east down up west")):
            with self.subTest(reference=reference):
                self.assertFalse(sc.hash_class(reference, size).interior)
                self.assertEqual(" ".join(sc.wire_set_order(*(c + 1 for c in reference))),
                                 order)
                self.assertEqual(pm.predict_locational(reference), "west")

    def test_the_calibration_and_the_reach(self):
        ready = {"without_player": {"16": True, "256": True, "4096": True},
                 "with_player": {str(d): True for d in pm.PLAYER_DISTANCES}}
        self.assertEqual(pm.supported_reach(ready), "none")
        lonely = dict(ready, without_player={"16": False, "256": False, "4096": False})
        self.assertEqual(pm.supported_reach(lonely), "anywhere")
        near = dict(lonely, with_player={str(d): d <= 4 for d in pm.PLAYER_DISTANCES})
        self.assertEqual(pm.supported_reach(near), 4)
        dead = dict(lonely, with_player={str(d): False for d in pm.PLAYER_DISTANCES})
        self.assertIsNone(pm.supported_reach(dead))
        for table, reach, ok in ((ready, "none", True), (ready, "anywhere", True),
                                 (ready, 3, True), (lonely, "none", False),
                                 (lonely, "anywhere", True), (lonely, 16, True),
                                 (near, "anywhere", False), (near, 4, True),
                                 (near, 5, False), (near, 8, False), (dead, 0, False),
                                 (ready, None, False)):
            with self.subTest(table=table, reach=reach):
                self.assertEqual(pm.calibration_faults(table, reach) == [], ok)
        self.assertIn("--calibrate", pm.calibration_faults(near, "none")[0])

    def test_calibration_results_make_the_table(self):
        alone, near = pm.calibration_cases()
        self.assertEqual(alone.players, [])
        self.assertEqual([len(c["chunks"]) for c in alone.clusters], [4, 4, 4])
        self.assertEqual(len(near.players), 1)
        result_alone = {"clusters": [{"label": "d16", "ready_tick": 4, "ready_seconds": 0.5},
                                     {"label": "d256", "ready_tick": None},
                                     {"label": "d4096", "ready_tick": None}]}
        result_near = {"clusters": [{"label": f"d{d}", "ready_tick": 3}
                                    for d in pm.PLAYER_DISTANCES]}
        table = pm.calibration_table(result_alone, result_near)
        self.assertEqual(table["without_player"], {"16": True, "256": False, "4096": False})
        self.assertEqual(pm.supported_reach(table), "anywhere")

    def test_the_environment_a_test_ran_in(self):
        rules = {rule: str(value).lower() for rule, value in gh.BENCH_RULES.items()}
        environment = {"rules": rules, "clock": 6000, "raining": False,
                       "thundering": False}
        result = {"id": "m0", "run": 1, "mode": "copies", "dimension": "minecraft:overworld",
                  "environment": environment}
        self.assertEqual(gh.BENCH_CLOCK, 6000)
        self.assertEqual(pm.environment_faults(result), [])
        self.assertEqual(pm.environment_faults(dict(result, mode="calibrate")), [])
        self.assertEqual(pm.environment_faults(dict(result, mode="sweep", environment=None)),
                         [])

        def without(key):
            return {k: v for k, v in environment.items() if k != key}

        for edit, words in (
                ({"dimension": "minecraft:the_nether"}, "the_nether"),
                ({"environment": dict(environment, rules=dict(rules, **{
                    "minecraft:random_tick_speed": "3"}))}, "random_tick_speed"),
                ({"environment": dict(environment, raining=True)}, "raining stood at True"),
                ({"environment": dict(environment, thundering=True)}, "thundering"),
                ({"environment": dict(environment, clock=13000)}, "clock stood at 13000"),
                # What the driver left out is no value, never the bench's.
                ({"environment": without("clock")}, "clock stood at None"),
                ({"environment": without("raining")}, "raining stood at None"),
                ({"environment": without("thundering")}, "thundering stood at None"),
                ({"environment": without("rules")}, "records no game rules"),
                ({"environment": {"error": "IllegalStateException"}}, "did not read"),
                ({"environment": None}, "records no environment")):
            with self.subTest(edit=edit):
                found = pm.environment_faults(dict(result, **edit))
                self.assertEqual(len(found), 1, found)
                self.assertIn(words, found[0])

    def records(self, verdict="pass", trace="t"):
        judgment = pm.judge(self.case, [(1, 1, {"copies": [lamp_line_copy(self.case)]})])
        record = pm.case_record(judgment)
        record["verdict"] = verdict
        record["trace"] = trace * 64
        return record

    def test_a_same_game_case_whose_verdict_moved(self):
        committed = {"game": "26.3", "cases": [self.records()]}
        moved = self.records(trace="u")
        found = pm.same_case_faults([moved], committed, "26.3")
        self.assertEqual(len(found), 1)
        self.assertIn("--replace bench.lamp_line:south:toggle", found[0])
        allowed = {("bench.lamp_line", "south", False, "toggle")}
        self.assertEqual(pm.same_case_faults([moved], committed, "26.3", allowed), [])
        self.assertEqual(pm.same_case_faults([moved], committed, "26.4"), [])
        self.assertEqual(pm.same_case_faults([self.records()], committed, "26.3"), [])
        self.assertEqual(pm._parse_replace(["bench.lamp_line:south:toggle",
                                            "a.b:west:mirrored:rest"]),
                         {("bench.lamp_line", "south", False, "toggle"),
                          ("a.b", "west", True, "rest")})
        for bad in ("bench.lamp_line:toggle", "a:up:s", "a:west:left:s"):
            with self.assertRaises(NBTError):
                pm._parse_replace([bad])

    def test_fixtures_of_two_games_or_two_drivers(self):
        other = dict(HEADER, bench="c" * 64)
        found = pm.driver_faults({"bench": HEADER, "parts": other})
        self.assertEqual(len(found), 1)
        self.assertIn("bench", found[0])
        self.assertIn("--all", found[0])
        newer = dict(HEADER, game="26.4", data_version=5100)
        self.assertEqual(len(pm.driver_faults({"a": HEADER, "b": newer})), 2)
        self.assertEqual(pm.driver_faults({"a": HEADER, "b": dict(HEADER)}), [])
        self.assertEqual(set(pm._HEADER_KEYS), {"game", "data_version", "features",
                                                "disabled", "bench", "protocol"})
        for key, value in (("game", "26.4"), ("data_version", 5100),
                           ("features", ["vanilla"]),
                           ("disabled", ["redstone_experiments"]),
                           ("bench", "c" * 64), ("protocol", 3)):
            with self.subTest(key=key):
                found = pm.driver_faults({"bench": HEADER, "parts": dict(HEADER, **{key: value})})
                self.assertEqual(len(found), 1)
                self.assertIn(f"disagree on {key}:", found[0])
        early = pm.prelaunch_faults({"parts": other}, "26.3", "b" * 64)
        self.assertEqual(len(early), 1)
        self.assertIn("--all", early[0])

    def test_a_committed_fixture_of_another_driver_refuses_before_the_launch(self):
        with tempfile.TemporaryDirectory() as scratch:
            fixtures = os.path.join(scratch, "machines")
            os.makedirs(fixtures)
            with open(os.path.join(fixtures, "parts.json"), "w", encoding="utf-8") as handle:
                json.dump(dict(HEADER, format=1, family="parts", cases=[], traces={}), handle)
            with mock.patch.object(pm, "read_version", lambda version: VERSION), \
                    mock.patch.object(pm.game_harness, "run", side_effect=AssertionError), \
                    mock.patch.object(pm, "FIXTURES", fixtures), \
                    mock.patch.object(pm, "PROVEN", os.path.join(scratch, "proven.py")), \
                    mock.patch.object(pm, "PLAYER_REACH", "none"), quiet() as out:
                self.assertEqual(pm.main(["--version", "26.3", "--family", "bench"]), 1)
            self.assertEqual(sorted(os.listdir(fixtures)), ["parts.json"])
            self.assertFalse(os.path.exists(os.path.join(scratch, "proven.py")))
        self.assertIn("rerun every family, --all", out.getvalue())

    def refused_through_main(self, case):
        with tempfile.TemporaryDirectory() as scratch, \
                mock.patch.object(pm, "read_version", lambda version: VERSION), \
                mock.patch.object(pm.game_harness, "run", side_effect=AssertionError), \
                mock.patch.object(pm, "rig_cases", lambda data_version=None: (case,)), \
                mock.patch.object(pm, "FIXTURES", os.path.join(scratch, "machines")), \
                mock.patch.object(pm, "PROVEN", os.path.join(scratch, "proven.py")), \
                quiet() as out:
            self.assertEqual(pm.main(["--version", "26.3", "--family", "parts"]), 1)
            self.assertEqual(os.listdir(scratch), [])
        return out.getvalue()

    def test_a_parts_case_holding_a_piston_is_refused_before_any_launch(self):
        case = box_case((3, 2, 3), family="parts",
                        block="minecraft:piston[extended=false,facing=up]")
        printed = self.refused_through_main(case)
        self.assertIn("plan.test (south): its layout holds minecraft:piston", printed)
        self.assertIn("before any launch", printed)

    def test_a_layout_of_another_data_version_is_refused_before_any_launch(self):
        case = box_case((3, 2, 3), family="parts", data_version=4903)
        printed = self.refused_through_main(case)
        self.assertIn("plan.test (south): its layout is at DataVersion 4903", printed)

    def test_the_bench_may_hold_a_piston(self):
        self.assertEqual(pm.runnable_faults(bench("bench.locational"), DV), [])
        self.assertEqual(pm.runnable_faults(self.case, DV), [])

    def test_a_plan_no_player_reaches_is_refused_before_any_launch(self):
        # 23 cells deep, a row of copies spans three rows of chunks, and a
        # player on either line beside it is a chunk from the middle one.
        case = box_case((3, 3, 23), family="parts")
        for reach, argv in ((None, ("--dry-run",)), (0, ())):
            with self.subTest(reach=reach), tempfile.TemporaryDirectory() as scratch, \
                    mock.patch.object(pm, "read_version", lambda version: VERSION), \
                    mock.patch.object(pm.game_harness, "run", side_effect=AssertionError), \
                    mock.patch.object(pm, "rig_cases", lambda data_version=None: (case,)), \
                    mock.patch.object(pm, "FIXTURES", os.path.join(scratch, "machines")), \
                    mock.patch.object(pm, "PROVEN", os.path.join(scratch, "proven.py")), \
                    mock.patch.object(pm, "PLAYER_REACH", reach), quiet() as out:
                self.assertEqual(pm.main(["--version", "26.3", "--family", "parts", *argv]),
                                 1)
                self.assertEqual(os.listdir(scratch), [])
                printed = out.getvalue()
                self.assertIn("refused: plan.test (south): a row of copies", printed)
                self.assertIn("refused before any launch", printed)
                self.assertEqual("--calibrate" in printed, reach is None)

    def test_a_new_games_first_run_builds_its_cases_at_its_data_version(self):
        newer = dict(VERSION, id="26.4", world_version=5100)
        cases = pm.self_tests(5100)
        self.assertEqual({case.layout.data_version for case in cases}, {5100})
        self.assertEqual([(c.pin, c.placed, c.id) for c in cases],
                         [(c.pin, c.placed, c.id) for c in SELF_TESTS])
        self.assertEqual(pm.runnable_faults(cases[0], 5100), [])
        circuit = pm.compile_circuit_cases("stub.rule", "stubs", stub_circuit(),
                                           Scenario("s", (Wake(),)), expect="pass",
                                           data_version=5100)
        self.assertEqual({case.layout.data_version for case in circuit}, {5100})
        with tempfile.TemporaryDirectory() as scratch, \
                mock.patch.object(pm, "read_version", lambda version: newer), \
                mock.patch.object(pm.game_harness, "run", side_effect=AssertionError), \
                mock.patch.object(pm, "FIXTURES", os.path.join(scratch, "machines")), \
                mock.patch.object(pm, "PROVEN", os.path.join(scratch, "proven.py")), \
                mock.patch.object(pm, "PLAYER_REACH", "none"), quiet() as out:
            code = pm.main(["--version", "26.4", "--rule", "bench.observer_rest",
                            "--dry-run"])
        self.assertEqual(code, 0, out.getvalue())
        self.assertNotIn("refused", out.getvalue())

    def test_the_canned_copies_stand_as_planned(self):
        """Gates 1 and 2 over the canned run as it came: each test ran in
        the overworld under the bench's rules, clock and weather, and each
        copy hashed and ordered its wire set where the model says, at the
        class its label names, its box placed as the layout holds it."""
        expected = pm.placement_expectation(self.case)
        for result in canned_results():
            self.assertEqual(pm.environment_faults(result), [])
            for copy in result["copies"]:
                with self.subTest(run=result["run"], copy=copy["label"]):
                    self.assertEqual(pm.placement_faults(self.case, copy, expected), [])

    def test_a_canned_copy_edited_is_refused_by_gate_two(self):
        """Each canned copy with its hash off by one, its wire set's order
        permuted, its label another class's, or one cell of its ``_placed``
        snapshot changed -- the lamp made granite -- is refused, by that
        alone."""
        width, _, length = pm._structure_size(self.case)
        lamp = 2 * width * length + 3 * width + 6     # layout cell (5, 1, 2)

        def granite(copy):
            placed = copy["snapshots"]["_placed"]
            placed["palette"].append("minecraft:granite")
            placed["cells"][lamp] = len(placed["palette"]) - 1

        for result in canned_results():
            for copy in result["copies"]:
                other = "c001" if copy["label"] == "c000" else "c254"
                for name, edit, words in (
                        ("hash", lambda c: c.update(hash=c["hash"] + 1), "hashed"),
                        ("set order", lambda c: c["set_order"].reverse(), "wire set"),
                        ("label", lambda c: c.update(label=other), f"planned as {other}"),
                        ("placed", granite, "placed minecraft:granite at (5, 1, 2), where "
                                            "the layout holds minecraft:redstone_lamp[lit=false]")):
                    with self.subTest(name, run=result["run"], copy=copy["label"]):
                        edited = json.loads(json.dumps(copy))
                        edit(edited)
                        found = pm.placement_faults(self.case, edited)
                        self.assertEqual(len(found), 1, found)
                        self.assertIn(words, found[0])
                        self.assertIn(f"copy {edited['label']}", found[0])


class ComposeTests(unittest.TestCase):
    """What the composer makes of synthetic judgments, and of the shipped
    fixtures: each composed again, and ``proven.py`` from them all, byte
    for byte."""

    def judgments(self, name="toggle"):
        failures = {
            "south": pm.Failure(name, "lit", (5, 1, 2), "{lit: true}", LAMP_OFF, 28,
                                "assertion"),
            "west": pm.Failure(name, "the use", (0, 1, 1), "a lever", "minecraft:air", 20,
                               "stimulus"),
            "north": pm.Failure(name, "the wake", None, "the wake changed 2 cells, first "
                                "(3, 1, 1) from a to b", None, None, "wake"),
            "east": pm.Failure(name, "expect #5", (5, 1, 2), "every cell as snapshot rest "
                               "held it", f"{LAMP_ON} at (5, 1, 2), where it held "
                               f"{LAMP_OFF}", 30, "unchanged")}
        toggle = pm.toggle() if name == "toggle" else Scenario(name, pm.toggle().steps)
        cases = pm.compile_layout_cases("bench.lamp_line", "bench", pm._lamp_line("west"),
                                        (toggle,), frames=FRAMES[:4])
        judgments = []
        for case in cases:
            references = [c.reference for c in pm.plan_sweep(case, (0, 5, 0)).copies[:3]]
            observed = [pm.Observed(1, 1, f"c{n}", r, outcome(
                "f", held=False, failures=[failures[case.facing]])) for n, r in
                enumerate(references)]
            judgments.append(pm.verdict_of(case, observed, {"f" * 64: {"events": []}}))
        varies = bench("bench.locational")
        references = [c.reference for c in pm.plan_sweep(varies, (0, 5, 0)).copies[:4]]
        observed = [pm.Observed(1, 1, "c0", r, outcome("a" if n % 2 else "b"))
                    for n, r in enumerate(references)]
        judgments.append(pm.verdict_of(varies, observed, {"a" * 64: {"events": []},
                                                          "b" * 64: {"events": []}}))
        return judgments

    def compose(self, judgments):
        text = pm.compose_family("bench", dict(HEADER, calibration={}, hash_samples=[]),
                                 judgments)
        data = json.loads(text)
        return text, data, pm.compose_proven({"bench": data}, HEADER)

    def test_every_failed_form_passes_the_word_scan(self):
        _, data, text = self.compose(self.judgments())
        failed = {sc.failed_text(case) for case in data["cases"]}
        self.assertEqual(len(failed), 5)
        self.assertIn("toggle: the use at (0, 1, 1) found minecraft:air", failed)
        self.assertIn("toggle: the wake changed 2 cells, first (3, 1, 1) from a to b",
                      failed)
        self.assertIn("toggle: lit at (5, 1, 2) asked {lit: true}, found "
                      "minecraft:redstone_lamp[lit=false] at tick 28", failed)
        self.assertEqual(unexcused(scan_source(text, path=pm.PROVEN_PATH)), [])
        self.assertEqual(pm.readback_faults(text, {"bench": data}), [])
        module = pm._composed(text)
        self.assertEqual(module.Verdict._fields, proven.Verdict._fields)
        verdicts = module.VERDICTS[data["cases"][0]["pin"]]
        self.assertEqual([(v.facing, v.mirrored) for v in verdicts], list(FRAMES[:4]))
        self.assertTrue(all(v.outcome == "fail" for v in verdicts))
        for verdict in verdicts:
            self.assertIn(verdict.failed, failed)
        self.assertEqual(module.GAME_VERSION, "26.3")
        self.assertEqual(module.FEATURES, ("trade_rebalance", "vanilla"))
        self.assertEqual(module.PLAYED, {})

    def test_a_barred_name_of_a_passing_case_is_refused(self):
        # A pass composes no failed line, so its names reach the text only
        # as names -- a scenario, a rule id, a family -- and a name holds no
        # space, so the text's own scan reads no word of it. Gate 7 reads
        # each with its dots and underscores as spaces: to the scan, a word
        # after a dot is an attribute (bench.works), and one after an
        # underscore part of a longer word (bench.lamp_ok).
        case = bench("bench.lamp_line")
        for family, rule, name, kind, word in (
                ("bench", "bench.lamp_line", "works", "scenario", "works"),
                ("bench", "bench.lamp_ok", "toggle", "rule", "ok"),
                ("bench", "bench.works", "toggle", "rule", "works"),
                ("bench", "bench.ok", "toggle", "rule", "ok"),
                ("tested", "bench.lamp_line", "toggle", "family", "tested")):
            named = {"family": family, "rule": rule, "scenario": name}[kind]
            with self.subTest(family=family, rule=rule, name=name):
                renamed = pm.compile_layout_cases(
                    rule, family, pm._lamp_line("west"),
                    (Scenario(name, pm.toggle().steps),), frames=(("south", False),))[0]
                judgment = pm.judge(renamed, [(1, 1, {"copies": [lamp_line_copy(case)]})])
                self.assertEqual(judgment.verdict, "pass")
                data = json.loads(pm.compose_family(family, HEADER, [judgment]))
                text = pm.compose_proven({family: data}, HEADER)
                self.assertEqual(unexcused(scan_source(text, path=pm.PROVEN_PATH)), [])
                faults = pm.readback_faults(text, {family: data})
                self.assertEqual(len(faults), 1, faults)
                self.assertIn(f"names the {kind} {named!r}, which says the barred word "
                              f"{word!r}", faults[0])

    def test_a_composed_text_that_answers_otherwise_is_refused(self):
        case = bench("bench.lamp_line")
        judgment = pm.judge(case, [(1, 1, {"copies": [lamp_line_copy(case)]})])
        data = json.loads(pm.compose_family("bench", HEADER, [judgment]))
        text = pm.compose_proven({"bench": data}, HEADER)
        self.assertEqual(pm.readback_faults(text, {"bench": data}), [])
        for old, new in (('outcome="pass"', 'outcome="fail"'),
                         ("seams=frozenset()", "seams=frozenset({17})"),
                         ('    "minecraft:lever": frozenset({"powered"}),\n', ""),
                         ("PLAYED: dict = {", "PLAYED = None\nPLAYED_: dict = {")):
            with self.subTest(old=old):
                self.assertEqual(text.count(old), 1)
                self.assertTrue(pm.readback_faults(text.replace(old, new),
                                                   {"bench": data}))

    def test_the_fixture_and_the_table_are_written_in_their_format(self):
        # Every class of 256: "all" in the fixture, ALL_CLASSES in the
        # table. Four frames: south, west, north, east, whatever order they
        # came in. The hash samples are the header's.
        cases = pm.compile_layout_cases("bench.lamp_line", "bench", pm._lamp_line("west"),
                                        (pm.toggle(),), frames=FRAMES[:4])
        judgments = []
        for case in reversed(cases):
            references = [c.reference for c in pm.plan_sweep(case, (0, 5, 0)).copies]
            observed = [pm.Observed(1, 1, "c", r, outcome()) for r in references]
            judgments.append(pm.verdict_of(case, observed, {"a" * 64: {"events": []}}))
        self.assertEqual(len(judgments[0].classes), 256)
        samples = [[1, 2, 3, 4, "self down up north south west east"]]
        text = pm.compose_family("bench", dict(HEADER, calibration={}, hash_samples=samples),
                                 judgments)
        data = json.loads(text)
        self.assertEqual([c["facing"] for c in data["cases"]],
                         ["south", "west", "north", "east"])
        self.assertTrue(all(c["classes"] == "all" for c in data["cases"]))
        self.assertEqual(data["hash_samples"], samples)
        self.assertEqual(text, json.dumps(data, indent=1, sort_keys=True) + "\n")
        proven_text = pm.compose_proven({"bench": data}, HEADER)
        self.assertEqual(proven_text.count("classes=ALL_CLASSES"), 4)
        self.assertNotIn("frozenset({0, 1, 2", proven_text)

    def test_a_barred_scenario_name_is_refused_and_nothing_written(self):
        _, data, text = self.compose(self.judgments("ran"))
        faults = pm.readback_faults(text, {"bench": data})
        self.assertTrue(faults)
        self.assertTrue(all("'ran'" in fault for fault in faults))
        with tempfile.TemporaryDirectory() as scratch, quiet():
            target = os.path.join(scratch, "machines", "bench.json")
            self.assertEqual(pm.conclude([(target, text)], faults, [], vendor=True), 1)
            self.assertEqual(os.listdir(scratch), [])

    def test_the_text_is_a_function_of_the_fixtures(self):
        judgments = self.judgments()
        first, data, proven_text = self.compose(judgments)
        again, _, _ = self.compose(list(reversed(judgments)))
        self.assertEqual(first, again)
        self.assertEqual(pm.compose_proven({"bench": json.loads(first)}, HEADER), proven_text)
        kept = [(case, {d: data["traces"][d] for d in pm._traces_of(case)})
                for case in data["cases"]]
        self.assertEqual(pm.compose_family("bench", dict(HEADER, calibration={},
                                                         hash_samples=[]), [], kept), first)

    def test_one_layout_at_one_frame_in_two_families_is_refused(self):
        _, data, _ = self.compose(self.judgments())
        other = dict(data, family="parts")
        with self.assertRaises(NBTError):
            pm.compose_proven({"bench": data, "parts": other}, HEADER)

    def test_play_is_the_union_of_passing_cases(self):
        case = bench("bench.lamp_line")
        judgment = pm.judge(case, [(1, 1, {"copies": [lamp_line_copy(case)]})])
        text = pm.compose_family("bench", HEADER, [judgment])
        data = json.loads(text)
        # A failing and a varying case each carry play that would count:
        # a broken machine's changes must not make another's verify laxer.
        # (The failing one held in none of its copies, as a failure must.)
        data["cases"].append(dict(data["cases"][0], verdict="fail", facing="west",
                                  held=0,
                                  played={"minecraft:redstone_torch": ["lit"],
                                          "minecraft:stone": ["axis"]},
                                  failures=[{"scenario": "toggle", "expect": "x",
                                             "launch": 1, "repeat": 1, "copy": "c",
                                             "observed": None, "tick": None}]))
        data["cases"].append(dict(data["cases"][0], verdict="varies", facing="north",
                                  trace=None, played={"minecraft:observer": ["powered"]},
                                  groups=[{"classes": [0], "seams": []},
                                          {"classes": [1], "seams": []}]))
        played = pm.played_union({"bench": data})
        self.assertEqual(played, {"minecraft:lever": frozenset({"powered"}),
                                  "minecraft:redstone_lamp": frozenset({"lit"})})
        proven_text = pm.compose_proven({"bench": data}, HEADER)
        self.assertEqual(pm._composed(proven_text).PLAYED, played)
        self.assertNotIn("redstone_torch", proven_text)
        self.assertNotIn("observer", proven_text)
        self.assertEqual(pm.readback_faults(proven_text, {"bench": data}), [])

    def test_the_composed_table_reads_back_as_the_fixture(self):
        case = bench("bench.lamp_line")
        judgment = pm.judge(case, [(1, 1, {"copies": [lamp_line_copy(case)]})])
        data = json.loads(pm.compose_family("bench", HEADER, [judgment]))
        text = pm.compose_proven({"bench": data}, HEADER)
        self.assertEqual(pm._composed(text).VERDICTS, sc.fixture_verdicts(data))
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False,
                                         encoding="utf-8") as handle:
            handle.write(json.dumps(data))
        self.addCleanup(os.remove, handle.name)
        records = sc.read_cases(handle.name)
        self.assertEqual(records[0].measures, {"dark": 6, "lit": 2})
        self.assertEqual((records[0].held, records[0].copies, records[0].wake_changes),
                         (1, 1, 0))
        broken = text.replace("FORMAT = 1", "FORMAT = 1\nVERDICTS_ = 1\nraise SystemExit")
        self.assertTrue(pm.readback_faults(broken, {"bench": data}))

    def test_each_shipped_fixture_composes_again_from_its_own_cases(self):
        """Every committed family fixture, its cases shuffled first so no
        order leaks in, composes from its own header, cases and traces to
        its own bytes: the bytes the tool wrote in binary mode, compared
        whole."""
        rng = random.Random(29)
        families = shipped_families()
        self.assertIn("bench", families)
        for family, data in families.items():
            with self.subTest(family=family):
                header = {key: value for key, value in data.items()
                          if key not in ("format", "family", "cases", "traces")}
                records = list(data["cases"])
                rng.shuffle(records)
                text = pm.compose_family(family, header, [],
                                         [(record, data["traces"]) for record in records])
                self.assertEqual(text.encode("utf-8"),
                                 committed(os.path.join(MACHINES, f"{family}.json")))

    def test_the_shipped_table_composes_again_from_the_shipped_fixtures(self):
        """``proven.py`` is ``compose_proven`` over every committed fixture
        and the header they share, byte for byte, and the readback gate
        passes on it: the table answers every case, its play is the
        fixtures' union, and it says no barred word."""
        families = shipped_families()
        headers = {family: {key: data[key] for key in ("game", "data_version", "features",
                                                         "disabled", "bench", "protocol")}
                   for family, data in families.items()}
        self.assertEqual(pm.driver_faults(headers), [])
        text = pm.compose_proven(families, headers["bench"])
        self.assertEqual(text.encode("utf-8"), committed(pm.PROVEN))
        self.assertEqual(pm.readback_faults(text, families), [])

    def test_the_shipped_fixtures_name_one_game_and_the_frozen_driver(self):
        """Every committed fixture names the game, flags and protocol the
        shipped table names, and the driver as it stands: ``Bench.java`` is
        frozen from G2, and a change to it is a rerun of every family."""
        for family, data in shipped_families().items():
            with self.subTest(family=family):
                self.assertEqual(
                    (data["format"], data["family"], data["game"], data["data_version"],
                     tuple(data["features"]), tuple(data["disabled"]), data["bench"],
                     data["protocol"]),
                    (1, family, proven.GAME_VERSION, proven.DATA_VERSION, proven.FEATURES,
                     proven.DISABLED, proven.BENCH, gh.PROTOCOL))
        self.assertEqual((proven.GAME_VERSION, proven.DATA_VERSION, proven.FORMAT),
                         ("26.3", 5023, 1))
        self.assertEqual(proven.BENCH, pm.bench_digest())

    def test_the_shipped_files_are_written_in_their_format(self):
        """The format the contract fixes, read off the committed files
        rather than the composer: each fixture is its own JSON at indent 1,
        keys sorted, and a newline; its cases in rule, hand, ``FACINGS``
        and scenario order; ``"all"`` wherever a case ran every class;
        every trace keyed by its own digest and named by a case. The bench
        keeps its hash samples, one execution of 272 copies, and its
        calibration at the distances the tool measures; the table names
        ``ALL_CLASSES`` wherever a verdict ran every class."""
        every = 0
        for family, data in shipped_families().items():
            with self.subTest(family=family):
                self.assertEqual(committed(os.path.join(MACHINES, f"{family}.json")),
                                 (json.dumps(data, indent=1, sort_keys=True) + "\n")
                                 .encode("utf-8"))
                order = [(c["rule"], c["mirrored"], FACINGS.index(c["facing"]),
                          c["scenario_name"]) for c in data["cases"]]
                self.assertEqual(order, sorted(order))
                named = set()
                for case in data["cases"]:
                    if case["classes"] != "all":
                        self.assertLess(len(set(case["classes"])), 256, case["rule"])
                    named.add(case["trace"])
                    named.update(group["trace"] for group in case["groups"] or ())
                named.discard(None)
                self.assertEqual(named, set(data["traces"]))
                wrong = [digest for digest, trace in data["traces"].items()
                         if pm.trace_digest(trace) != digest]
                self.assertEqual(wrong, [])
            every += sum(1 for found in sc.fixture_verdicts(data).values() for verdict in found
                         if verdict.classes == proven.ALL_CLASSES)
        data = shipped("bench.json")
        self.assertEqual(len(data["hash_samples"]), 256 + pm.SEAMS)
        self.assertEqual({key: sorted(table, key=int) for key, table in
                          data["calibration"].items()},
                         {"without_player": [str(d) for d in pm.ALONE_DISTANCES],
                          "with_player": [str(d) for d in pm.PLAYER_DISTANCES]})
        self.assertEqual(committed(pm.PROVEN).decode("utf-8").count("classes=ALL_CLASSES"),
                         every)


# --------------------------------------------------------------------------
# main(), end to end, over a harness that answers as the driver does
# --------------------------------------------------------------------------

OBSERVER_ON = "minecraft:observer[facing=north,powered=true]"
DUST_LINE = "minecraft:redstone_wire[east=none,north=side,power=0,south=side,west=none]"
CROSS = "minecraft:redstone_wire[east=side,north=side,power=0,south=side,west=side]"


class FakeHarness:
    """``game_harness.run``, answered from scripts: each copy of each case
    as the driver would write it, the calibration all ready."""

    def __init__(self, fired=2, extra=None):
        self.fired = fired
        self.extra = extra
        self.calls = []
        self.cases = {case.id: case for case in SELF_TESTS}

    def result(self, case_id, run, mode, **body):
        rules = {rule: str(value).lower() for rule, value in gh.BENCH_RULES.items()}
        return {"protocol": 2, "id": case_id, "run": run, "mode": mode, "game": "26.3",
                "data_version": 5023,
                "features": ["minecraft:trade_rebalance", "minecraft:vanilla"],
                "disabled": ["minecraft:minecart_improvements",
                             "minecraft:redstone_experiments"],
                "dimension": "minecraft:overworld", "test_origin": [0, 4, 0],
                "environment": {"rules": rules, "clock": 6000, "raining": False,
                                "thundering": False},
                "faults": [], "players": [], "await": {"ticks": 1, "seconds": 0.1},
                **body}

    def copy(self, case, plan):
        reference = tuple(plan["reference"])
        if case.rule == "bench.observer_rest":
            events = [{"tick": 0, "op": "wake", "immediate": [], "settle": [],
                       "pending": 0}]
            if self.extra is not None:  # something more the driver recorded
                events[0]["extra"] = self.extra
        elif case.rule == "bench.observer_fires":
            events = [{"tick": 0, "op": "wake", "settle": [], "pending": 1,
                       "immediate": [{"at": [1, 1, 0], "was": DUST_LINE, "now": CROSS}]},
                      {"tick": 0, "op": "wait_until", "label": "fired", "at": [1, 1, 1],
                       "since": 0, "satisfied": self.fired, "state": OBSERVER_ON}]
        elif case.rule == "bench.lamp_line" and (case.facing, case.mirrored) == FRAMES[0]:
            return driver_copy(case, reference, label=plan["label"],
                               events=toggle_events(),
                               snapshots={"end": snapshot(box(case), 28)})
        else:
            raise AssertionError(f"no script for {case.rule}")
        return driver_copy(case, reference, label=plan["label"], events=events)

    def __call__(self, cases, version="26.3", *, repeat=1, keep=False, **_):
        self.calls.append([case.id for case in cases])
        results = {}
        for test in cases:
            if isinstance(test, gh.CalibrationCase):
                clusters = [{"label": c["label"], "ready_tick": 3, "ready_seconds": 0.5,
                             "chunks": len(c["chunks"]), "ticking": len(c["chunks"]),
                             "entities": len(c["chunks"])} for c in test.clusters]
                results[test.id] = [self.result(test.id, 1, "calibrate", clusters=clusters)]
                continue
            case = self.cases[test.id]
            results[test.id] = [
                self.result(test.id, run, "copies", copies=[
                    self.copy(case, plan) for plan in test.runs[run - 1]["copies"]])
                for run in range(1, repeat + 1)]
        return gh.HarnessRun(returncode=0, seconds=0.1, workdir="", results=results)


class MainTests(unittest.TestCase):
    """``main()`` over the fake harness: what it composes, keeps and
    writes, and what it refuses, with every target in a temporary tree."""

    def setUp(self):
        scratch = tempfile.mkdtemp()
        self.addCleanup(lambda: __import__("shutil").rmtree(scratch, True))
        self.fixtures = os.path.join(scratch, "machines")
        self.proven = os.path.join(scratch, "proven.py")

    def main(self, harness, *argv):
        with mock.patch.object(pm, "read_version", lambda version: VERSION), \
                mock.patch.object(pm.game_harness, "run", harness), \
                mock.patch.object(pm, "FIXTURES", self.fixtures), \
                mock.patch.object(pm, "PROVEN", self.proven), \
                mock.patch.object(pm, "PLAYER_REACH", "none"), quiet() as out:
            code = pm.main(["--version", "26.3", *argv])
        return code, out.getvalue()

    def bench_fixture(self):
        return os.path.join(self.fixtures, "bench.json")

    def test_a_vendoring_run_writes_the_fixture_and_the_table(self):
        harness = FakeHarness()
        code, printed = self.main(harness, "--rule", "bench.observer_rest")
        self.assertEqual(code, 0, printed)
        self.assertEqual(len(harness.calls), 4)  # two calibrations, two launches
        case = bench("bench.observer_rest")
        table = sc.read_verdicts(self.bench_fixture())
        verdict = table[case.pin][0]
        self.assertEqual((verdict.outcome, verdict.launches, verdict.repeats,
                          verdict.positional, verdict.rule),
                         ("pass", 2, 5, False, "bench.observer_rest"))
        record = sc.read_cases(self.bench_fixture())[0]
        self.assertEqual((record.held, record.copies, record.wake_changes), (10, 10, 0))
        with open(self.bench_fixture(), encoding="utf-8") as handle:
            data = json.load(handle)
        self.assertEqual(data["calibration"]["without_player"],
                         {"16": True, "256": True, "4096": True})
        self.assertEqual(data["bench"], pm.bench_digest())
        self.assertEqual((data["features"], data["disabled"]),
                         (HEADER["features"], HEADER["disabled"]))
        with open(self.proven, encoding="utf-8") as handle:
            module = pm._composed(handle.read())
        self.assertEqual(module.VERDICTS, table)
        self.assertEqual(module.BENCH, pm.bench_digest())
        self.assertIn("wrote", printed)
        code, printed = self.main(FakeHarness(), "--rule", "bench.observer_rest")
        self.assertEqual(code, 0, printed)
        self.assertIn("every file already as composed", printed)

    def test_a_later_run_keeps_the_cases_it_did_not_rerun(self):
        self.assertEqual(self.main(FakeHarness(), "--rule", "bench.observer_rest")[0], 0)
        code, printed = self.main(FakeHarness(), "--rule", "bench.observer_fires")
        self.assertEqual(code, 0, printed)
        records = sc.read_cases(self.bench_fixture())
        self.assertEqual([r.rule for r in records],
                         ["bench.observer_fires", "bench.observer_rest"])
        fires = records[0]
        self.assertEqual((fires.verdict, fires.copies, fires.measures, fires.wake_changes),
                         ("pass", 2720, {"fired": 2}, 1))
        self.assertIn("unproven: bench.lamp_line (south) toggle", printed)
        with open(self.proven, encoding="utf-8") as handle:
            module = pm._composed(handle.read())
        # The observer fires two ticks after a wake that records without
        # judging: the wake's doing, so no play (contract 1.5, R16).
        self.assertEqual(module.PLAYED, {})
        with open(self.bench_fixture(), encoding="utf-8") as handle:
            data = json.load(handle)
        fired = next(c for c in data["cases"] if c["rule"] == "bench.observer_fires")
        self.assertEqual((fired["played"], fired["build_changes"]), ({}, {}))
        self.assertEqual(module.VERDICTS[bench("bench.observer_fires").pin][0].classes,
                         proven.ALL_CLASSES)

    def test_a_moved_trace_of_this_game_is_refused_unless_replaced(self):
        self.assertEqual(self.main(FakeHarness(), "--rule", "bench.observer_rest")[0], 0)
        with open(self.bench_fixture(), encoding="utf-8") as handle:
            before = handle.read()
        code, printed = self.main(FakeHarness(extra=1), "--rule", "bench.observer_rest")
        self.assertEqual(code, 1, printed)
        self.assertIn("--replace bench.observer_rest:south:rest", printed)
        with open(self.bench_fixture(), encoding="utf-8") as handle:
            self.assertEqual(handle.read(), before)
        code, printed = self.main(FakeHarness(extra=1), "--rule", "bench.observer_rest",
                                  "--replace", "bench.observer_rest:south:rest")
        self.assertEqual(code, 0, printed)
        with open(self.bench_fixture(), encoding="utf-8") as handle:
            data = json.load(handle)
        self.assertEqual(data["traces"][data["cases"][0]["trace"]]["events"][0][2]["extra"],
                         1)

    def test_a_copy_that_never_came_back_refuses(self):
        harness = FakeHarness()
        real = harness.__call__

        def short(tests, *args, **kwargs):
            found = real(tests, *args, **kwargs)
            for results in found.results.values():
                for result in results:
                    if result["mode"] == "copies" and result["run"] == 3:
                        result["copies"] = []
            return found

        code, printed = self.main(short, "--rule", "bench.observer_rest")
        self.assertEqual(code, 1, printed)
        self.assertIn("8 copies came back judged over 2 launches of 4 repeats, and the "
                      "plan stood 10 over 2 of 5", printed)
        self.assertFalse(os.path.exists(self.fixtures))

    def test_the_hash_samples_are_the_lamp_lines_first_execution(self):
        """``bench.json``'s ``hash_samples``: every copy of launch 1, repeat 1
        of ``bench.lamp_line`` facing south -- its reference, and the hash
        and set order the driver recorded there."""
        case = bench("bench.lamp_line")
        with mock.patch.object(pm.game_harness, "run", FakeHarness()), quiet():
            ran = pm.run_launches([case], SimpleNamespace(version="26.3"), VERSION, "none",
                                  launches=1, repeats=1, classes=None, seams=pm.SEAMS,
                                  keep=False)
        self.assertEqual(ran["faults"], [])
        self.assertEqual(ran["planned"], {case.id: 256 + pm.SEAMS})
        copies = pm.plan_launch([case], 1, repeats=1, reach="none")[1]["cases"][case.id].runs[0]
        self.assertEqual(len(ran["samples"]), 272)
        self.assertEqual(ran["samples"], [
            [*copy.reference, sc.position_hash(*copy.reference),
             " ".join(sc.wire_set_order(*copy.reference))] for copy in copies])

    def test_the_samples_a_run_took_are_its_fixtures_hash_samples(self):
        # run_launches takes them (above); main hands them to bench.json.
        real = pm.run_launches
        samples = [[1, 5, 1, 1147, "self down up north south west east"]]

        def sampled(*args, **kwargs):
            ran = real(*args, **kwargs)
            ran["samples"] = samples
            return ran

        with mock.patch.object(pm, "run_launches", sampled):
            code, printed = self.main(FakeHarness(), "--rule", "bench.observer_rest")
        self.assertEqual(code, 0, printed)
        with open(self.bench_fixture(), encoding="utf-8") as handle:
            self.assertEqual(json.load(handle)["hash_samples"], samples)

    def test_a_development_run_writes_nothing(self):
        # Fewer seams than the vendoring sixteen would narrow every
        # positional verdict it wrote, and nothing else would notice.
        for argv in (("--quick",), ("--launches", "1"), ("--repeats", "2"),
                     ("--seams", "15"), ("--seams", "0")):
            with self.subTest(argv=argv):
                code, printed = self.main(FakeHarness(), "--rule", "bench.observer_rest",
                                          *argv)
                self.assertEqual(code, 0, printed)
                self.assertIn("a development run: nothing written", printed)
                self.assertFalse(os.path.exists(self.fixtures))
                self.assertFalse(os.path.exists(self.proven))

    def test_a_calibration_that_does_not_support_the_reach_refuses(self):
        harness = FakeHarness()
        real = harness.__call__

        def lonely(tests, *args, **kwargs):
            found = real(tests, *args, **kwargs)
            for results in found.results.values():
                for result in results:
                    for cluster in result.get("clusters") or []:
                        cluster["ready_tick"] = None
            return found

        code, printed = self.main(lonely, "--rule", "bench.observer_rest")
        self.assertEqual(code, 1, printed)
        self.assertIn("the calibration supports PLAYER_REACH None", printed)
        self.assertFalse(os.path.exists(self.fixtures))

    def test_a_harness_fault_refuses(self):
        harness = FakeHarness()
        real = harness.__call__

        def faulty(tests, *args, **kwargs):
            found = real(tests, *args, **kwargs)
            if not any(isinstance(t, gh.CalibrationCase) for t in tests):
                found.faults.append("m0: 4 result files, expected 5")
            return found

        code, printed = self.main(faulty, "--rule", "bench.observer_rest")
        self.assertEqual(code, 1)
        self.assertIn("m0: 4 result files, expected 5", printed)
        self.assertFalse(os.path.exists(self.fixtures))

    def test_calibrate_alone_writes_only_a_temporary_table(self):
        with mock.patch.object(pm, "read_version", lambda version: VERSION), \
                mock.patch.object(pm.game_harness, "run", FakeHarness()), \
                mock.patch.object(pm, "FIXTURES", self.fixtures), \
                mock.patch.object(pm, "PROVEN", self.proven), quiet() as out:
            self.assertEqual(pm.main(["--version", "26.3", "--calibrate"]), 0)
        printed = out.getvalue()
        self.assertIn("supports PLAYER_REACH = 'none'", printed)
        path = printed.split("the table is kept at ")[1].splitlines()[0]
        self.addCleanup(os.remove, path)
        with open(path, encoding="utf-8") as handle:
            kept = json.load(handle)
        self.assertEqual(kept["supports"], "none")
        self.assertEqual(kept["table"]["with_player"]["256"], True)
        self.assertFalse(os.path.exists(self.fixtures))
        self.assertFalse(os.path.exists(self.proven))


class CannedCaptureTests(unittest.TestCase):
    """``--canned`` over a harness whose work directory is built here: what
    it zeroes, and where it writes."""

    def test_the_canned_run_is_written_with_its_times_zeroed(self):
        case = bench("bench.lamp_line")
        work = tempfile.mkdtemp()
        canned = os.path.join(tempfile.mkdtemp(), "canned")
        self.addCleanup(lambda: __import__("shutil").rmtree(os.path.dirname(canned), True))

        def run(tests, version="26.3", *, repeat=1, keep=False, **_):
            test = tests[0]
            self.assertEqual((test.id, repeat, keep), ("canned", 2, True))
            gh.write_pack(work, tests, VERSION)
            os.makedirs(os.path.join(work, "in"))
            with open(os.path.join(work, "in", "canned.json"), "w", encoding="utf-8",
                      newline="\n") as handle:
                json.dump(test.scenario(), handle)
            os.makedirs(os.path.join(work, "out"))
            results = []
            for number, plan in enumerate(test.runs, 1):
                copies = []
                for copy_plan in plan["copies"]:
                    copy = lamp_line_copy(case)
                    copy.update(driver_copy(case, tuple(copy_plan["reference"]),
                                            label=copy_plan["label"],
                                            events=copy["events"],
                                            snapshots={"end": copy["snapshots"]["end"]}))
                    copies.append(copy)
                result = FakeHarness().result("canned", number, "copies", copies=copies)
                result["await"] = {"ticks": 512, "seconds": 2.25, "chunks": 4}
                result["test_origin"] = [123, 4, -567]
                with open(os.path.join(work, "out", f"canned#{number}.json"), "w",
                          encoding="utf-8") as handle:
                    json.dump(result, handle, separators=(",", ":"))
                results.append(result)
            with open(os.path.join(work, "report.xml"), "w", encoding="utf-8") as handle:
                handle.write('<testsuite time="4.3" timestamp="2026-11-23T10:00:00">'
                             '<testcase name="heaton_voxel:canned" time="0.7"/>'
                             '<testcase name="heaton_voxel:canned" time="0.8"/>'
                             '</testsuite>\n')
            return gh.HarnessRun(returncode=0, seconds=1.0, workdir=work,
                                 results={"canned": results})

        with mock.patch.object(pm, "read_version", lambda version: VERSION), \
                mock.patch.object(pm.game_harness, "run", run), \
                mock.patch.object(pm, "CANNED", canned), \
                mock.patch.object(pm, "PLAYER_REACH", "none"), quiet() as out:
            self.assertEqual(pm.main(["--version", "26.3", "--canned"]), 0, out.getvalue())
        self.assertFalse(os.path.exists(work))
        files = sorted(os.path.relpath(os.path.join(folder, name), canned).replace(os.sep, "/")
                       for folder, _, names in os.walk(canned) for name in names)
        self.assertEqual(files, [
            "in/canned.json", "out/canned#1.json", "out/canned#2.json",
            "pack/heaton_voxel_bench/data/heaton_voxel/structure/canned.nbt",
            "pack/heaton_voxel_bench/data/heaton_voxel/test_environment/bench_0.json",
            "pack/heaton_voxel_bench/data/heaton_voxel/test_instance/canned.json",
            "pack/heaton_voxel_bench/pack.mcmeta", "report.xml"])
        with open(os.path.join(canned, "report.xml"), encoding="utf-8") as handle:
            report = handle.read()
        self.assertNotIn("4.3", report)
        self.assertNotIn("2026", report)
        self.assertEqual(report.count('time="0"'), 3)
        with open(os.path.join(canned, "out", "canned#2.json"), encoding="utf-8") as handle:
            result = json.load(handle)
        self.assertEqual(result["test_origin"], [0, 0, 0])
        self.assertEqual(result["await"], {"ticks": 0, "seconds": 0, "chunks": 0})
        self.assertEqual([c["label"] for c in result["copies"]], ["c000", "c255"])
        with open(os.path.join(canned, "in", "canned.json"), encoding="utf-8") as handle:
            steps = json.load(handle)["steps"]
        self.assertEqual(steps, pm.protocol_steps(pm.toggle()))

    def canned_over(self, copies) -> str:
        """``--canned`` over a harness whose every run places what
        ``copies(plan)`` gives; what it printed. It must refuse, writing
        nothing."""
        canned = os.path.join(tempfile.mkdtemp(), "canned")
        self.addCleanup(lambda: __import__("shutil").rmtree(os.path.dirname(canned), True))

        def run(tests, version="26.3", *, repeat=1, keep=False, **_):
            results = [FakeHarness().result("canned", number, "copies", copies=copies(plan))
                       for number, plan in enumerate(tests[0].runs, 1)]
            return gh.HarnessRun(returncode=0, seconds=1.0, workdir=tempfile.mkdtemp(),
                                 results={"canned": results})

        with mock.patch.object(pm, "read_version", lambda version: VERSION), \
                mock.patch.object(pm.game_harness, "run", run), \
                mock.patch.object(pm, "CANNED", canned), \
                mock.patch.object(pm, "PLAYER_REACH", "none"), quiet() as out:
            self.assertEqual(pm.main(["--version", "26.3", "--canned"]), 1)
        self.assertFalse(os.path.exists(canned))
        self.assertIn("refused: nothing written", out.getvalue())
        return out.getvalue()

    def test_a_canned_run_the_judge_cannot_read_writes_nothing(self):
        case = bench("bench.lamp_line")
        self.assertIn("the canned case: no copy came back", self.canned_over(lambda plan: []))

        def unpending(plan):
            copies = [driver_copy(case, tuple(c["reference"]), label=c["label"],
                                  events=toggle_events(),
                                  snapshots={"end": snapshot(box(case), 28)})
                      for c in plan["copies"]]
            del copies[0]["events"][0]["pending"]
            return copies

        self.assertIn("the canned case, copy c000 of run 1: toggle: step 0, wake, "
                      "recorded no 'pending'", self.canned_over(unpending))

    def test_the_canned_run_refuses_until_the_reach_is_measured(self):
        with mock.patch.object(pm, "read_version", lambda version: VERSION), \
                mock.patch.object(pm.game_harness, "run", side_effect=AssertionError), \
                mock.patch.object(pm, "PLAYER_REACH", None), quiet() as out:
            self.assertEqual(pm.main(["--version", "26.3", "--canned"]), 1)
        self.assertIn("--calibrate", out.getvalue())


# --------------------------------------------------------------------------
# The canned run and the shipped fixtures, read with no game
# --------------------------------------------------------------------------

REPEATER = "minecraft:repeater[delay=1,facing=west,locked=false,powered=false]"


class CannedReportTests(unittest.TestCase):
    """The harness's readers and gate 1 over the canned run G3 captured,
    one launch of two repeats, and over variants of it built in memory,
    each of which gate 1 must find by itself alone."""

    def test_the_files_are_read_once_and_handed_out_afresh(self):
        """The memos the shipped halves read through stand in for the
        files: every JSON file under ``fixtures/machines/`` parsed as
        ``json.load`` parses it, and the canned run's results as each
        result file parses; each handed out afresh, so what one test
        changes the next never sees."""
        for folder, _, names in os.walk(MACHINES):
            for name in names:
                if name.endswith((".json", ".mcmeta")):
                    path = os.path.join(folder, name)
                    with open(path, encoding="utf-8") as handle:
                        self.assertEqual(shipped(*os.path.relpath(path, MACHINES).split(os.sep)),
                                         json.load(handle), path)
        results = []
        for run in (1, 2):
            with open(os.path.join(CANNED, "out", f"canned#{run}.json"),
                      encoding="utf-8") as handle:
                results.append(json.load(handle))
        handed = canned_run()
        self.assertEqual(handed.results, {"canned": results})
        handed.report[0].failure = "changed"
        handed.results["canned"][0]["copies"].clear()
        shipped("bench.json")["cases"].clear()
        again = canned_run()
        self.assertIsNone(again.report[0].failure)
        self.assertEqual(again.results, {"canned": results})
        self.assertTrue(shipped("bench.json")["cases"])

    def test_the_report_and_the_results_read_as_the_run_wrote_them(self):
        """``read_report`` gives one entry an execution, named exactly,
        neither failed nor skipped, its time zeroed for recapture;
        ``read_results`` the two results by id in run order, each in
        protocol 2 from 26.3, faultless, its two copies at classes 0 and
        255, its origin and await zeroed."""
        report, results = _canned_read()
        self.assertEqual(list(report), [gh.TestReport("heaton_voxel:canned", 0.0)] * 2)
        self.assertEqual(list(results), ["canned"])
        self.assertEqual([result["run"] for result in results["canned"]], [1, 2])
        for result in results["canned"]:
            with self.subTest(run=result["run"]):
                self.assertEqual((result["protocol"], result["id"], result["mode"],
                                  result["game"], result["data_version"],
                                  result["dimension"], result["faults"]),
                                 (2, "canned", "copies", "26.3", 5023, "minecraft:overworld",
                                  []))
                self.assertEqual([copy["label"] for copy in result["copies"]],
                                 ["c000", "c255"])
                self.assertEqual((result["test_origin"], result["await"]),
                                 ([0, 0, 0], {"chunks": 0, "seconds": 0, "ticks": 0}))

    def test_gate_one_finds_nothing_in_the_canned_run(self):
        self.assertEqual(gh.check_run(canned_run(), [canned_test()], 2, VERSION), [])
        self.assertEqual([pm.environment_faults(r) for r in canned_results()], [[], []])

    def test_gate_one_finds_each_variant_and_nothing_else(self):
        planned = shipped("canned", "in", "canned.json")["runs"][0]["copies"][1]
        moved = [planned["at"][0], planned["at"][1], planned["at"][2] + 1]

        def misplaced(run):
            run.results["canned"][0]["copies"][1]["at"] = list(moved)

        variants = (
            ("the server's exit", lambda run: setattr(run, "returncode", 1),
             ["the server exited 1"]),
            ("a result file missing", lambda run: run.results["canned"].pop(),
             ["canned: 1 result files, expected 2"]),
            ("a report entry missing", lambda run: run.report.pop(),
             ["canned: 1 entries named heaton_voxel:canned in the server's report, "
              "expected 2"]),
            ("an entry failed", lambda run: setattr(run.report[0], "failure", "timed out"),
             ["heaton_voxel:canned: failed: timed out"]),
            ("an entry skipped", lambda run: setattr(run.report[1], "skipped", "not run"),
             ["heaton_voxel:canned: skipped: not run"]),
            ("a driver fault", lambda run: run.results["canned"][0]["faults"].append(
                "copy c255: 3 cells of its box stood occupied"),
             ["canned#1: copy c255: 3 cells of its box stood occupied"]),
            ("another protocol", lambda run: run.results["canned"][1].update(protocol=1),
             ["canned#2: protocol 1, not 2"]),
            ("another game", lambda run: run.results["canned"][0].update(game="26.2"),
             ["canned#1: the driver ran '26.2' at DataVersion 5023, the jar is '26.3' "
              "at 5023"]),
            ("another DataVersion",
             lambda run: run.results["canned"][1].update(data_version=4903),
             ["canned#2: the driver ran '26.3' at DataVersion 4903, the jar is '26.3' "
              "at 5023"]),
            ("another mode", lambda run: run.results["canned"][0].update(mode="calibrate"),
             ["canned#1: mode 'calibrate', not 'copies'"]),
            ("a copy that stood elsewhere", misplaced,
             [f"canned#1: copy 1 stood as {('c255', moved, planned['reference'])}, "
              f"planned as {('c255', planned['at'], planned['reference'])}"]),
            ("a copy missing", lambda run: run.results["canned"][1]["copies"].pop(),
             ["canned#2: 1 copies placed, 2 planned"]),
            ("results of no case", lambda run: run.results.update(stray=[]),
             ["stray: result files, but no such case was run"]),
            ("an entry of no case",
             lambda run: run.report.append(gh.TestReport("heaton_voxel:stray", 0.0)),
             ["heaton_voxel:stray: in the server's report, but no such case was run"]))
        for name, edit, faults in variants:
            with self.subTest(name):
                run = canned_run()
                edit(run)
                self.assertEqual(gh.check_run(run, [canned_test()], 2, VERSION), faults)

    def test_an_id_inside_another_is_not_that_id(self):
        """``canned`` is inside ``canned_1``: gate 1 counts a case's report
        entries by their whole name, so either case's missing entries are
        found though the other's stand in the report."""
        tests = [canned_test(), canned_test("canned_1")]

        def reported(*names):
            run = canned_run()
            twins = canned_results()
            for result in twins:
                result["id"] = "canned_1"
            run.results["canned_1"] = twins
            run.report = [gh.TestReport(f"heaton_voxel:{name}", 0.0) for name in names]
            return gh.check_run(run, tests, 2, VERSION)

        missing = "{0}: 0 entries named heaton_voxel:{0} in the server's report, expected 2"
        self.assertEqual(reported("canned", "canned", "canned_1", "canned_1"), [])
        self.assertEqual(reported("canned_1", "canned_1"), [missing.format("canned")])
        self.assertEqual(reported("canned", "canned"), [missing.format("canned_1")])
        self.assertEqual(reported(*["canned_1"] * 4), [
            missing.format("canned"),
            "canned_1: 4 entries named heaton_voxel:canned_1 in the server's report, "
            "expected 2"])

    def test_the_readers_keep_a_failure_and_refuse_a_misnamed_result(self):
        """The canned files as the game would have written them otherwise:
        an entry that failed keeps its message and time, and a result file
        named for another run than it holds is the harness's fault."""
        with tempfile.TemporaryDirectory() as scratch:
            path = os.path.join(scratch, "report.xml")
            text = committed(os.path.join(CANNED, "report.xml")).decode("utf-8")
            self.assertEqual(text.count('time="0"/>'), 2)
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(text.replace('time="0"/>', 'time="1.5"><failure message='
                                          '"the copy timed out"/></testcase>', 1))
            self.assertEqual(gh.read_report(path), [
                gh.TestReport("heaton_voxel:canned", 1.5, "the copy timed out"),
                gh.TestReport("heaton_voxel:canned", 0.0)])
            out = os.path.join(scratch, "out")
            os.makedirs(out)
            with open(os.path.join(out, "canned#2.json"), "wb") as handle:
                handle.write(committed(os.path.join(CANNED, "out", "canned#1.json")))
            with self.assertRaises(ValueError) as caught:
                gh.read_results(out)
            self.assertIn("holds canned#1", str(caught.exception))


class PinTests(unittest.TestCase):
    """The verdicts, pinned to their layouts: each self-test rebuilt here,
    in pure Python, finds the verdict the shipped ``proven.py`` holds for
    it; every case of every family fixture -- the bench's, the part rigs',
    LampSwitch's -- is the case the code compiles now, and its record is
    what its traces, judged again, say, at sites the planner stands copies
    at; one block changed finds no verdict, and says so by name."""

    def test_every_self_test_finds_the_verdict_the_fixture_holds(self):
        """Each case ``self_tests()`` builds finds, by its pin and frame,
        the verdict for the rule, turned layout and scenario it is: the
        lamp line a pass in all eight frames over every class, its twin a
        fail, the observer pair passes, the race a fail in the table and
        ``varies`` in the fixture; each two launches of five repeats."""
        records = {(r.rule, r.facing, r.mirrored, r.scenario_name): r
                   for r in sc.fixture_cases(shipped("bench.json"))}
        self.assertEqual(sorted(records), sorted((case.rule, case.facing, case.mirrored,
                                                  case.local.name) for case in SELF_TESTS))
        for case in SELF_TESTS:
            with self.subTest(rule=case.rule, frame=(case.facing, case.mirrored)):
                verdict = sc.verdict_for(case.pin, case.facing, case.mirrored)
                self.assertIsNotNone(verdict, sc.pin_message(case))
                self.assertEqual((verdict.rule, verdict.family, verdict.placed,
                                  verdict.scenarios, verdict.scenario_digests,
                                  verdict.positional),
                                 (case.rule, "bench", case.placed, (case.local.name,),
                                  (case.local.digest(),), case.positional))
                record = records[(case.rule, case.facing, case.mirrored, case.local.name)]
                self.assertEqual(record.verdict, case.expect)
                self.assertEqual(verdict.outcome, "pass" if case.expect == "pass" else "fail")
                self.assertEqual((verdict.launches, verdict.repeats, verdict.game,
                                  verdict.data_version), (pm.LAUNCHES, pm.REPEATS, "26.3", 5023))
                if case.positional:
                    self.assertEqual((verdict.classes, len(verdict.seams)),
                                     (proven.ALL_CLASSES, pm.SEAMS))
        self.assertEqual([(v.facing, v.mirrored, v.outcome)
                          for v in sc.verdicts(bench("bench.lamp_line").pin)],
                         [(facing, mirrored, "pass") for facing, mirrored in FRAMES])

    def test_one_changed_block_fails_the_pin_by_name(self):
        """The stone at (5, 0, 0) of ``bench.lamp_line`` made granite:
        nothing the lamp does moves, and still no verdict pins the layout
        at any frame, and the message names the rule, the frame and the
        command that would vendor one."""
        layout = pm._lamp_line("west")
        self.assertEqual(layout.get_block(5, 0, 0), BlockState("minecraft:stone"))
        layout.set_block(5, 0, 0, BlockState("minecraft:granite"))
        cases = sc.compile_cases("bench.lamp_line", "bench", layout, (pm.toggle(),))
        self.assertEqual([(case.facing, case.mirrored) for case in cases], list(FRAMES))
        self.assertNotEqual(cases[0].pin, bench("bench.lamp_line").pin)
        for case in cases:
            self.assertEqual(sc.verdicts(case.pin), ())
            self.assertIsNone(sc.verdict_for(case.pin, case.facing, case.mirrored))
        message = sc.pin_message(cases[0])
        for words in ("bench.lamp_line facing south,", "no verdict pins this layout",
                      "python tools/probe_machines.py --version 26.3 --rule bench.lamp_line"):
            self.assertIn(words, message)
        self.assertEqual(sc.verdict_for(bench("bench.lamp_line").pin, "south", False).outcome,
                         "pass")

    def test_every_case_ran_two_launches_of_five_repeats(self):
        """Every case of every family fixture: two launches of five repeats,
        272 copies an execution for a positional layout and one for any
        other."""
        for family, data in sorted(shipped_families().items()):
            for record in data["cases"]:
                with self.subTest(family=family, rule=record["rule"],
                                  facing=record["facing"], mirrored=record["mirrored"]):
                    each = 256 + pm.SEAMS if record["positional"] else 1
                    self.assertEqual(record["runs"], {
                        "launches": pm.LAUNCHES, "repeats": pm.REPEATS,
                        "copies": pm.LAUNCHES * pm.REPEATS * each})

    def test_the_vendored_traces_judge_as_their_records_say(self):
        """Every case of every family fixture -- the bench's self-tests,
        the part rigs and LampSwitch, whose records are where
        ``Builder.machine``'s run proofs come from -- is the case the code
        compiles now (its pin, the layout placed, its scenario local and
        compiled, its size, what it was expected to come out as, and
        whether it is positional), and every trace it keeps, its groups'
        included, judged again, says what its record says: how many of its
        copies held, its measures and their spread, its wake's count, what
        it played and changed of the build, the sites each group stood at,
        and its failures, the first among them. A record no case answers,
        a case no record answers, or a record its traces contradict, fails
        naming the command that runs its rule again."""
        compiled = {(c.rule, c.facing, c.mirrored, c.local.name): c
                    for c in SELF_TESTS + pm.rig_cases()
                    + pm.catalog_cases(pm.catalog_entries())}
        families = shipped_families()
        self.assertEqual(sorted(families), sorted(FAMILIES))
        recorded = {(r["rule"], r["facing"], r["mirrored"], r["scenario_name"])
                    for data in families.values() for r in data["cases"]}
        unrecorded = sorted(set(compiled) - recorded)
        self.assertEqual(unrecorded, [], sc.pin_message(compiled[unrecorded[0]])
                         if unrecorded else "")
        for family, data in sorted(families.items()):
            for record in data["cases"]:
                with self.subTest(family=family, rule=record["rule"],
                                  frame=(record["facing"], record["mirrored"]),
                                  scenario=record["scenario_name"]):
                    self.assertJudgedAsRecorded(record, data["traces"], compiled)

    def assertJudgedAsRecorded(self, record, traces, compiled):
        """``record``, a family fixture's case, held to the case
        ``compiled`` holds for it and to its traces judged again."""
        key = (record["rule"], record["facing"], record["mirrored"],
               record["scenario_name"])
        case = compiled.get(key)
        self.assertIsNotNone(case, sc.pin_message(SimpleNamespace(
            rule=record["rule"], facing=record["facing"], mirrored=record["mirrored"],
            pin=record["pin"])) + ": and no case the code compiles now is this one")
        said = sc.pin_message(case)
        self.assertEqual(
            {name: record[name] for name in ("pin", "placed", "scenario", "compiled",
                                             "size", "expect", "positional")},
            {"pin": case.pin, "placed": case.placed, "scenario": case.local.digest(),
             "compiled": case.scenario.digest(), "size": list(case.size),
             "expect": case.expect, "positional": case.positional}, said)
        # The traces it keeps, and how many copies each stands for: a
        # failure or a split keeps its groups, a deterministic case its one
        # trace, and a pass that may differ by chance no trace at all.
        groups = record["groups"]
        if groups:
            kept = [(group["trace"], group["copies"]) for group in groups]
            if record["trace"] is not None:
                self.assertEqual([digest for digest, _ in kept], [record["trace"]], said)
            every = set(range(256))
            ran = [every if group["classes"] == "all" else set(group["classes"])
                   for group in groups]
            classes = every if record["classes"] == "all" else set(record["classes"])
            self.assertEqual(set().union(*ran), classes, said)
            self.assertEqual(sorted({s for group in groups for s in group["seams"]}),
                             record["seams"], said)
        elif record["trace"] is not None:
            kept = [(record["trace"], record["runs"]["copies"])]
        else:
            self.assertEqual((record["verdict"], record["deterministic"]),
                             ("pass", False), said)
            return
        self.assertEqual(record["deterministic"], len(kept) == 1, said)
        self.assertEqual(sum(copies for _, copies in kept), record["runs"]["copies"],
                         said)
        outcomes = [(pm._outcome(case, traces[digest], digest, None), copies)
                    for digest, copies in kept]
        judged = [outcome for outcome, _ in outcomes]
        self.assertEqual(sum(copies for outcome, copies in outcomes if outcome.held),
                         record["held"], said)
        if record["deterministic"]:
            measures, spread = dict(judged[0].measures), None
        else:
            measures, spread = {}, {}
            for name in sorted({name for outcome in judged for name in outcome.measures}):
                values = [outcome.measures.get(name) for outcome in judged]
                if all(value == values[0] for value in values):
                    measures[name] = values[0]
                whole = [value for value in values if value is not None]
                spread[name] = [min(whole) if whole else None,
                                None if None in values or not whole else max(whole)]
        self.assertEqual((record["measures"], record["spread"]), (measures, spread), said)
        self.assertEqual(record["wake_changes"],
                         max(outcome.wake_changes for outcome in judged), said)
        if record["verdict"] == "pass":
            self.assertEqual(
                (record["played"], record["build_changes"]),
                (pm._by_block(p for outcome in judged for p in outcome.played),
                 pm._by_block(p for outcome in judged for p in outcome.build_changes)),
                said)
        else:
            self.assertEqual((record["played"], record["build_changes"]), (None, None),
                             said)
        if record["verdict"] != "fail":
            self.assertIsNone(record["failures"], said)
            return
        # The failures it lists are the first eight the copies met, each a
        # failure some trace that did not hold meets, and the first of them
        # the first of such a trace's.
        fields = ("scenario", "expect", "observed", "tick")

        def shown(failure) -> tuple:
            made = pm.failure_record(failure, 1, 1, "")
            return tuple(made[name] for name in fields)

        failing = [(outcome, copies) for outcome, copies in outcomes if not outcome.held]
        listed = record["failures"]
        self.assertEqual(len(listed), min(8, sum(copies * len(outcome.failures)
                                                for outcome, copies in failing)), said)
        self.assertIn(tuple(listed[0][name] for name in fields),
                      {shown(outcome.failures[0]) for outcome, _ in failing}, said)
        met = {shown(failure) for outcome, _ in failing for failure in outcome.failures}
        for entry in listed:
            self.assertIn(tuple(entry[name] for name in fields), met, said)

    def test_every_record_names_the_sites_the_planner_stands_its_copies_at(self):
        """The sites a record says its copies stood at, which no trace
        keeps, held to the planner: a layout that meets no
        position-ordered collection stands one copy an execution, at the
        classes ``_one_copy`` picks, exactly; a positional one stands the
        interior classes its sweep holds (all 256 for every layout so far)
        and as many seamed residues as the sweep lays, each seamed for the
        layout's size, the carry side's and the borrow side's apart, and
        each side in rows stepping by the sweep's pitch, in the lengths the
        sweep lays them. A positional record's residues themselves follow
        where its launch laid its cases out, which a rerun of one rule
        moves, so their shape is what is held here: gate 2 held each
        copy's own hash when it ran. A record whose sites the planner
        would not stand fails naming the command that runs its rule
        again."""
        compiled = {(c.rule, c.facing, c.mirrored, c.local.name): c
                    for c in SELF_TESTS + pm.rig_cases()
                    + pm.catalog_cases(pm.catalog_entries())}
        # A sweep's sites follow the layout's size and reference alone (a
        # layout's box is its cells' box), so records of one size share one.
        sweeps: dict = {}
        held = {True: 0, False: 0}
        for family, data in sorted(shipped_families().items()):
            for record in data["cases"]:
                key = (record["rule"], record["facing"], record["mirrored"],
                       record["scenario_name"])
                with self.subTest(family=family, rule=record["rule"],
                                  frame=(record["facing"], record["mirrored"])):
                    case = compiled.get(key)
                    self.assertIsNotNone(case, f"no case the code compiles now is {key}")
                    shape = (tuple(case.size), tuple(case.reference))
                    if shape not in sweeps:
                        sweeps[shape] = pm.plan_sweep(
                            case, (0, pm.FLOOR + pm.MARGIN + case.reference[1], 0))
                    self.assertSitesAsPlanned(record, case, sweeps[shape])
                    held[record["positional"]] += 1
        self.assertTrue(held[True] and held[False], held)

    def assertSitesAsPlanned(self, record, case, sweep):
        """``record``'s classes and residues, held to where ``sweep``, the
        planner's sweep of ``case``, stands its copies (see the test
        above)."""
        said = sc.pin_message(case)
        self.assertEqual(sweep.size, tuple(case.size), said)
        ran = list(range(256)) if record["classes"] == "all" else record["classes"]
        if not case.positional:
            standing = [copy for p in range(pm.LAUNCHES * pm.REPEATS)
                        for copy in pm._one_copy(sweep, p)]
            self.assertEqual(
                (ran, record["seams"]),
                (sorted({copy.hash_class.index for copy in standing
                         if copy.hash_class.interior}),
                 sorted({copy.hash_class.residue for copy in standing
                         if not copy.hash_class.interior})), said)
            return
        interior = {copy.hash_class.index for copy in sweep.copies
                    if copy.hash_class.interior}
        self.assertEqual((sorted(interior - set(ran)), sorted(set(ran) - interior),
                          len(ran)), ([], [], len(interior)),
                         f"{said}: the classes it names that the sweep does not "
                         f"stand, and those the sweep stands that it does not name")
        seams = record["seams"]
        for residue in seams:
            # (residue - 31 * 64, 64, 0) hashes to the residue itself.
            site = sc.hash_class((residue - 31 * 64, 64, 0), case.size)
            self.assertEqual((site.interior, site.residue), (False, residue),
                             f"{said}: residue {residue:#07x} is no seamed site "
                             f"of a layout of size {case.size}")

        def side(residue: int) -> str:
            if not sweep.sweepable:
                return "every copy seamed"
            return "borrow" if residue & 0xFFFF <= 992 else "carry"

        planned: dict = {}
        rows: dict = {}
        for copy in sweep.copies:
            if not copy.hash_class.interior:
                rows.setdefault(copy.reference[2], []).append(copy.hash_class.residue)
        for row in rows.values():
            planned.setdefault(side(row[0]), []).append(len(row))
        found: dict = {}
        for residue in seams:
            found.setdefault(side(residue), set()).add(residue)
        self.assertEqual(sorted(found), sorted(planned), said)
        mask = 0xFFFFF
        for name, lengths in sorted(planned.items()):
            # Each row a run of residues ``pitch`` apart, started where the
            # residue before it is no member.
            left, runs = set(found[name]), []
            while left:
                start = min((residue for residue in left
                             if (residue - sweep.pitch) & mask not in left),
                            default=min(left))
                run, step = 0, start
                while step in left and run < max(lengths):
                    left.remove(step)
                    run += 1
                    step = (step + sweep.pitch) & mask
                runs.append(run)
            self.assertEqual(sorted(runs), sorted(lengths),
                             f"{said}: its {name} residues stand in rows of "
                             f"{sorted(runs)}, and the planner lays rows of "
                             f"{sorted(lengths)}, {sweep.pitch} apart")

    def test_the_race_split_where_its_sites_predict(self):
        """``bench.locational`` varied in exactly the two traces the race
        has, each piston winning at the 128 classes and the residues where
        the wire set's order says it wins: every copy as
        ``predict_locational`` names it."""
        data = shipped("bench.json")
        record = shipped_case(data, "bench.locational")
        size = pm._structure_size(bench("bench.locational"))
        groups = record["groups"]
        self.assertEqual((record["verdict"], len(groups)), ("varies", 2))
        winners = [pm.locational_winner(data["traces"][group["trace"]], size)
                   for group in groups]
        self.assertEqual(sorted(winners), ["east", "west"])
        classes, residues = [], []
        for group, winner in zip(groups, winners):
            ran = list(range(256)) if group["classes"] == "all" else group["classes"]
            wrong = [index for index in ran if pm.predict_locational(
                (4096 + 65536 * (index >> 4) + (index & 15), 0, 0)) != winner]
            wrong += [residue for residue in group["seams"]
                      if pm.predict_locational((residue, 0, 0)) != winner]
            self.assertEqual((len(ran), wrong), (128, []), winner)
            classes += ran
            residues += group["seams"]
        self.assertEqual(sorted(classes), list(range(256)))
        self.assertEqual(sorted(residues), record["seams"])
        self.assertEqual(sum(group["copies"] for group in groups), record["runs"]["copies"])

    def test_the_calibration_supports_the_planners_reach(self):
        """G2's own calibration launches, as ``bench.json`` keeps them, at
        the distances the tool measures, support ``PLAYER_REACH``, which B9
        set from G1's table: gate 4 finds nothing."""
        table = shipped("bench.json")["calibration"]
        alone, near = pm.calibration_cases()
        self.assertEqual({key: sorted(found, key=int) for key, found in table.items()},
                         {"without_player": [c["label"][1:] for c in alone.clusters],
                          "with_player": [c["label"][1:] for c in near.clusters]})
        self.assertIsNotNone(pm.PLAYER_REACH)
        self.assertEqual(pm.calibration_faults(table, pm.PLAYER_REACH), [])


class PlayTests(unittest.TestCase):
    """The play table: every property a passing case changed after its
    wake, the build's own properties left out, and nothing from a case
    that failed or varied, whatever its traces show."""

    def test_the_shipped_table_plays_the_union_of_the_shipped_passes(self):
        families = shipped_families()
        union: dict = {}
        for data in families.values():
            for case in data["cases"]:
                if case["verdict"] == "pass":
                    for block, props in (case["played"] or {}).items():
                        union.setdefault(block, set()).update(set(props) - sc.NEVER_PLAY)
        expected = {block: frozenset(props) for block, props in union.items() if props}
        self.assertEqual(proven.PLAYED, expected)
        self.assertEqual(pm.played_union(families), expected)
        # The levers' found states and the lamps' records of the bench's
        # lamp line, whatever later families add (contract R16).
        self.assertLessEqual({"powered"}, proven.PLAYED["minecraft:lever"])
        self.assertLessEqual({"lit"}, proven.PLAYED["minecraft:redstone_lamp"])

    def test_what_a_failing_or_varying_case_showed_plays_nothing(self):
        """The twin's copies met the lever off and then on, and the race's
        pistons extended: play their traces show, judged again, and none
        of it counts, since a broken machine's changes must not make
        another machine's ``verify`` laxer."""
        data = shipped("bench.json")
        failing = []
        for rule, shown in (("bench.lamp_line_twin", ("minecraft:lever", "powered")),
                            ("bench.locational", ("minecraft:piston", "extended"))):
            record = shipped_case(data, rule)
            self.assertIsNone(record["played"])
            for group in record["groups"]:
                digest = group["trace"]
                self.assertIn(shown, pm._outcome(bench(rule), data["traces"][digest], digest,
                                                 None).played)
            failing.append(record)
        self.assertEqual(pm.played_union({"bench": dict(data, cases=failing)}), {})
        self.assertNotIn("minecraft:piston", pm.played_union({"bench": data}))

    def test_a_use_met_twice_plays_the_levers_powered(self):
        """The canned copies with their end snapshot left out: the lever is
        seen only where the two uses met it, off and then on, which is
        ``lever.powered``; met off by both, it plays nothing."""
        unwatched = pm.compile_layout_cases(
            "bench.lamp_line", "bench", pm._lamp_line("west"),
            (Scenario("toggle", pm.toggle().steps[:-1]),), frames=(("south", False),))[0]
        lever, lamp = ("minecraft:lever", "powered"), ("minecraft:redstone_lamp", "lit")
        for result in canned_results():
            for copy in result["copies"]:
                with self.subTest(run=result["run"], copy=copy["label"]):
                    del copy["snapshots"]["end"]
                    found = pm.evaluate(unwatched, copy)
                    self.assertTrue(found.held)
                    self.assertEqual(found.played, frozenset({lever, lamp}))
                    copy["events"][3]["found"] = LEVER_OFF
                    self.assertEqual(pm.evaluate(unwatched, copy).played, frozenset({lamp}))

    def test_a_wake_corrects_and_a_build_change_is_no_play(self):
        """A canned copy whose wake flickered the repeater teaches no play
        of it -- the wake's change is counted, and the copy fails for it --
        and a canned run whose end snapshot shows the repeater at another
        delay passes with the delay among its build changes, and plays only
        the lever and the lamp."""
        case = bench("bench.lamp_line")
        powered = REPEATER.replace("powered=false", "powered=true")
        flicker = canned_results()[0]["copies"][0]
        flicker["events"][0]["settle"] = [
            {"at": [4, 1, 2], "was": REPEATER, "now": powered, "tick": 2},
            {"at": [4, 1, 2], "was": powered, "now": REPEATER, "tick": 4}]
        found = pm.evaluate(case, flicker)
        self.assertEqual((found.held, found.wake_changes), (False, 1))
        self.assertEqual(found.played, frozenset({("minecraft:lever", "powered"),
                                                  ("minecraft:redstone_lamp", "lit")}))
        slower = canned_results()
        for result in slower:
            for copy in result["copies"]:
                palette = copy["snapshots"]["end"]["palette"]
                palette[palette.index(REPEATER)] = REPEATER.replace("delay=1", "delay=2")
        judgment = pm.judge(case, [(1, r["run"], r) for r in slower])
        self.assertEqual((judgment.verdict, judgment.build_changes, judgment.played),
                         ("pass", {"minecraft:repeater": ["delay"]},
                          {"minecraft:lever": ["powered"], "minecraft:redstone_lamp": ["lit"]}))
        self.assertEqual(pm.played_union({"bench": {"cases": [pm.case_record(judgment)]}}),
                         {"minecraft:lever": frozenset({"powered"}),
                          "minecraft:redstone_lamp": frozenset({"lit"})})


if __name__ == "__main__":
    unittest.main()
