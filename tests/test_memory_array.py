"""MemoryArray: the catalog's "memory cells, T flip-flop arrays, RAM" for its
first two expressions, a row of toggle or latch cells declared as tiles
(``craft/build/machines/memory.py``).

What the rule must lay is written out literally here -- the latch's cells
from the group's design (its section 4.2 table), the toggle's digests as
``tests/test_t_flip_flop.py`` pins them, the scenario step for step --
never read back from the code under test.

* ``LatchLayoutTests`` hold the latch cell to the design's table, its
  ports, nets and kept center, and a row as copies of cell 0 seven
  across.
* ``TileTests`` hold the tilings: a toggle row of one is
  :class:`TFlipFlop`'s layout and tiling, each kind's counts 1 to 4 share
  one tiling digest, and no twin declares tiles.
* ``TwinTests`` hold each kind's twin: the latch's differs in ``Rr``
  alone, the toggle's is the flip-flop's twin.
* ``SignalTests`` hold the layouts to the static signal model: at rest no
  fault and only the buttons not judged, in several frames; the latch
  twin at rest; a latch at rest with its ring lit.
* ``ScenarioTests`` hold ``work`` to the design's ticks, step for step,
  no press within 25 ticks of another, and the cases offered only at the
  counts the family runs, compiling through the probe.
* ``WriterTests`` hold ``Builder.machine`` over it, the shipped tables
  patched empty: refused by the default proof as ``static``, refused at
  ``proof="static"`` as not judged, a toggle row of one written at
  ``run`` on the flip-flop's verdict, and a latch row written at ``run``
  under a table made here.
* ``ValueTests`` hold what it refuses as it is made, its value semantics
  and its words.

Nothing here reads a shipped verdict, so a run of the game that vendors
the ``memories`` family moves nothing here.
"""

from __future__ import annotations

import copy
import importlib
import os
import pickle
import subprocess
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from heaton_voxel.craft import redstone  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines import memory, proven  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    Circuit,
    Net,
    Port,
    Tiles,
)
from heaton_voxel.craft.build.machines.flipflops import TFlipFlop  # noqa: E402
from heaton_voxel.craft.contents import Contents  # noqa: E402
from heaton_voxel.craft.build.machines.memory import MemoryArray  # noqa: E402
from heaton_voxel.craft.build.machines.parts import Part  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FRAMES,
    Expect,
    Press,
    Scenario,
    Snapshot,
    Unchanged,
    Wait,
    Wake,
)
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.style import FROM_PALETTE, Material, Mix  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase, regions  # noqa: E402

_TOOLS = os.path.join(ROOT, "tools")


def _load(name: str):
    # The tools import their siblings by bare name, as they do when run as
    # scripts; tools/ is on the path only for that.
    sys.path.insert(0, _TOOLS)
    try:
        return importlib.import_module(name)
    finally:
        sys.path.remove(_TOOLS)


STONE = "minecraft:stone"
GLASS = "minecraft:glass"
DATA_VERSION = 5023

#: The toggle layout's digests, as ``tests/test_t_flip_flop.py`` pins them
#: (the group's design's ``dup.py``).
TOGGLE_LAYOUT = ("86bcebc9c706063c40b4caf4df511b1c"
                 "fd23d69bc4110bdca366554b0418d42a")
TOGGLE_TILING = ("68778b1f64bce4401d80a6b9b4acad06"
                 "d721e61d0bb04c524a6d5d31b3a9eb90")

#: The latch cell's named cells, local (across, up, out), designed facing
#: south (the design's section 4.2 table).
R1, X1, LAMP = (0, 0, 0), (1, 0, 0), (2, 0, 0)
R2, X2, R3, X3 = (1, 0, -1), (1, 0, -2), (0, 0, -2), (-1, 0, -2)
C, X4, SET = (-1, 0, -1), (-1, 0, 0), (-1, 0, 1)
RR, MR, RESET = (-2, 0, -1), (-3, 0, -1), (-3, 0, 0)
CENTER = (0, 0, -1)
UNDER = ((0, -1, 0), (1, -1, -1), (0, -1, -2), (-1, -1, -1), (-2, -1, -1))

BUTTON_SOUTH = "minecraft:stone_button[face=wall,facing=south,powered=false]"


def repeater(facing: str) -> str:
    """A repeater at rest whose input side is ``facing``."""
    return (f"minecraft:repeater[delay=1,facing={facing},locked=false,"
            f"powered=false]")


def latch_cells(rr_facing: str = "west") -> list:
    """The latch cell of the design's table as sorted ``(cell, text)``:
    each diode's ``facing`` its input side, the opposite of the way its
    signal leaves; ``Rr`` toward east reads from the west."""
    cells = {cell: STONE for cell in UNDER + (X1, X2, X3, X4, MR)}
    cells.update({
        R1: repeater("west"), R2: repeater("south"), R3: repeater("east"),
        C: "minecraft:comparator[facing=north,mode=subtract,powered=false]",
        RR: repeater(rr_facing), SET: BUTTON_SOUTH, RESET: BUTTON_SOUTH,
        LAMP: "minecraft:redstone_lamp[lit=false]"})
    return sorted(cells.items())


def moved(cell, across: int) -> tuple:
    return (cell[0] + across, cell[1], cell[2])


def texts(cells) -> list:
    """``{cell: state}`` as sorted ``(cell, text)`` pairs."""
    return sorted((cell, str(state)) for cell, state in cells.items())


def frames(origin=(20, FLOOR, 20)) -> list:
    """The eight frames, each with its origin the floor block ``origin``."""
    return [Frame(origin, facing, mirrored=mirrored)
            for facing, mirrored in FRAMES]


def latch(count: int) -> MemoryArray:
    return MemoryArray(count, STONE, cell="latch")


def toggle(count: int) -> MemoryArray:
    return MemoryArray(count, STONE, cell="toggle")


class LatchLayoutTests(unittest.TestCase):
    """The latch cell, as the design's table lays it."""

    def test_one_latch_lays_the_designs_table(self):
        made = latch(1).circuit()
        self.assertEqual(made.name, "memory array, 1 latch cell")
        self.assertEqual(texts(made.blocks), latch_cells())

    def test_its_center_is_kept_clear_and_its_casing_plays_the_line(self):
        made = latch(1).circuit()
        self.assertEqual(dict(made.volume), {CENTER: "clear"})
        self.assertEqual(dict(made.roles),
                         {cell: "line"
                          for cell in UNDER + (X1, X2, X3, X4, MR)})

    def test_its_ports_and_nets(self):
        made = latch(1).circuit()
        self.assertEqual(dict(made.ports), {
            "reset_0": Port("reset_0", RESET, "south", "hand",
                            stand=(-3, -1, 1)),
            "set_0": Port("set_0", SET, "south", "hand", stand=(-1, -1, 2))})
        self.assertEqual(tuple(made.nets), (
            Net("reset_0", (RESET,), (RR,)), Net("set_0", (SET,), (LAMP,))))

    def test_its_comparator_is_written_at_output_0(self):
        made = latch(1).circuit()
        self.assertEqual(list(made.block_entities), [C])
        self.assertEqual(made.block_entities[C], Contents.comparator(0))

    def test_a_row_is_cell_0_moved_seven_across(self):
        made = latch(3).circuit()
        want = sorted((moved(cell, 7 * k), text)
                      for k in range(3) for cell, text in latch_cells())
        self.assertEqual(texts(made.blocks), want)
        self.assertEqual(sorted(made.ports), [
            "reset_0", "reset_1", "reset_2", "set_0", "set_1", "set_2"])
        self.assertEqual(made.ports["set_2"],
                         Port("set_2", (13, 0, 1), "south", "hand",
                              stand=(13, -1, 2)))
        self.assertEqual(made.ports["reset_1"],
                         Port("reset_1", (4, 0, 0), "south", "hand",
                              stand=(4, -1, 1)))
        self.assertEqual(dict(made.volume),
                         {(0, 0, -1): "clear", (7, 0, -1): "clear",
                          (14, 0, -1): "clear"})
        self.assertEqual(latch(3).lamps, ((2, 0, 0), (9, 0, 0), (16, 0, 0)))

    def test_its_buttons_by_port(self):
        self.assertEqual(latch(2).buttons, (
            ("set_0", SET), ("reset_0", RESET),
            ("set_1", (6, 0, 1)), ("reset_1", (4, 0, 0))))
        self.assertEqual(toggle(2).buttons, (
            ("toggle_0", (0, 0, -1)), ("toggle_1", (5, 0, -1))))


class ToggleLayoutTests(unittest.TestCase):
    """A toggle row's ports and nets, each cell five across."""

    def test_its_ports_and_nets(self):
        made = toggle(2).circuit()
        self.assertEqual(dict(made.ports), {
            "toggle_0": Port("toggle_0", (0, 0, -1), "north", "hand",
                             stand=(0, -1, -2)),
            "toggle_1": Port("toggle_1", (5, 0, -1), "north", "hand",
                             stand=(5, -1, -2))})
        self.assertEqual(tuple(made.nets), (
            Net("toggle_0", ((0, 0, -1),), ((3, 0, 0),)),
            Net("toggle_1", ((5, 0, -1),), ((8, 0, 0),))))


class TileTests(unittest.TestCase):

    def test_a_toggle_row_of_one_is_the_flip_flops_layout_and_tiling(self):
        row, flip = toggle(1).circuit(), TFlipFlop(STONE).circuit()
        self.assertEqual(row.layout_digest(), flip.layout_digest())
        self.assertEqual(row.layout_digest(), TOGGLE_LAYOUT)
        self.assertEqual(row.tiling_digest(), flip.tiling_digest())
        self.assertEqual(row.tiles, flip.tiles)

    def test_each_kinds_counts_one_to_four_share_one_tiling_digest(self):
        for kind in ("toggle", "latch"):
            with self.subTest(kind=kind):
                made = [MemoryArray(n, STONE, cell=kind).circuit()
                        for n in range(1, 5)]
                self.assertEqual(
                    [circuit.tiles.count for circuit in made], [1, 2, 3, 4])
                self.assertEqual(
                    len({circuit.tiling_digest() for circuit in made}), 1)
                self.assertEqual(
                    len({circuit.layout_digest() for circuit in made}), 4)
        self.assertEqual(toggle(4).circuit().tiling_digest(), TOGGLE_TILING)
        self.assertNotEqual(latch(1).circuit().tiling_digest(),
                            TOGGLE_TILING)

    def test_the_latch_tiles_are_cell_0_its_center_and_a_step_of_7(self):
        unit = tuple(sorted({cell for cell, _ in latch_cells()} | {CENTER}))
        self.assertEqual(latch(2).circuit().tiles,
                         Tiles(2, (7, 0, 0), unit))
        self.assertEqual(toggle(2).circuit().tiles.step, (5, 0, 0))

    def test_a_placed_row_has_a_placed_tiling(self):
        for frame in frames()[::3]:
            with self.subTest(frame=frame):
                placed = latch(2).turned(frame)
                self.assertEqual(placed.tiling_digest(),
                                 latch(2).circuit().tiling_digest())
                self.assertIsNotNone(placed.placed_tiling_digest())


class TwinTests(unittest.TestCase):

    def test_the_latch_twin_differs_in_rr_alone(self):
        for count in (1, 3):
            with self.subTest(count=count):
                made, twin = latch(count).circuit(), latch(count).twin()
                self.assertEqual(set(made.blocks), set(twin.blocks))
                changed = {cell for cell in made.blocks
                           if made.blocks[cell] != twin.blocks[cell]}
                self.assertEqual(changed, {RR})
                self.assertEqual(str(twin.blocks[RR]), repeater("east"))
                self.assertIsNone(twin.tiles)
                self.assertEqual(dict(twin.ports), dict(made.ports))
                self.assertEqual(dict(twin.volume), dict(made.volume))
        self.assertEqual(texts(latch(1).twin().blocks),
                         latch_cells(rr_facing="east"))
        self.assertEqual(latch(1).twin().name, "memory array, 1 latch "
                         "cell, reset repeater turned round")

    def test_the_toggle_twin_is_the_flip_flops(self):
        twin = toggle(1).twin()
        self.assertEqual(twin.layout_digest(),
                         TFlipFlop(STONE).twin().layout_digest())
        self.assertIsNone(twin.tiles)
        two = toggle(2)
        changed = {cell for cell in two.circuit().blocks
                   if two.circuit().blocks[cell] != two.twin().blocks[cell]}
        self.assertEqual(changed, {(0, 0, 0)})
        self.assertEqual(str(two.twin().blocks[(0, 0, 0)]), GLASS)


class SignalTests(unittest.TestCase):
    """The static signal model -- the oracle here, which
    ``fixtures/redstone.json`` holds to the game."""

    def rest(self, placed):
        cells = dict(placed.world_cells())
        view = PlanView.of(cells, block_entities={
            placed.world_cell(cell): held.tag()
            for cell, held in placed.block_entities.items()})
        return redstone.rest_state(view, list(cells))

    def test_at_rest_no_fault_and_only_its_buttons_not_judged(self):
        for rule in (latch(1), latch(3), toggle(2)):
            for frame in frames()[::3]:
                with self.subTest(rule=rule, frame=frame):
                    placed = rule.turned(frame)
                    report = self.rest(placed)
                    self.assertEqual((report.faults, report.jammed),
                                     ((), ()))
                    self.assertEqual(
                        sorted(entry.cell for entry in report.unjudged),
                        sorted(placed.world_cell(cell)
                               for _, cell in rule.buttons))

    def test_the_latch_twin_is_at_rest(self):
        for frame in frames()[::3]:
            with self.subTest(frame=frame):
                placed = latch(1).twin().turned(frame)
                report = self.rest(placed)
                self.assertEqual((report.faults, report.jammed), ((), ()))
                self.assertEqual(
                    sorted(entry.cell for entry in report.unjudged),
                    sorted(placed.world_cell(cell) for cell in (SET, RESET)))

    def test_a_latch_rests_with_its_ring_lit(self):
        """The other state it rests in: every diode of the ring on, the
        comparator giving 15, the lamp lit, no fault."""
        parts = [Part.block(cell, STONE)
                 for cell in UNDER + (X1, X2, X3, X4, MR)]
        parts += [
            Part.repeater(R1, toward="east", powered=True),
            Part.repeater(R2, toward="north", powered=True),
            Part.repeater(R3, toward="west", powered=True),
            Part.comparator(C, toward="south", mode="subtract",
                            powered=True, output=15),
            Part.repeater(RR, toward="east"),
            Part.button(SET, on="north", block="minecraft:stone_button"),
            Part.button(RESET, on="north", block="minecraft:stone_button"),
            Part.lamp(LAMP, lit=True)]
        # Stood on (0, -1, 0), so its world cells are its own.
        report = self.rest(Circuit(parts, name="latch, set").at(0, -1, 0))
        self.assertEqual(report.faults, ())
        self.assertEqual(sorted(entry.cell for entry in report.unjudged),
                         sorted((SET, RESET)))


LIT, DARK = {"lit": "true"}, {"lit": "false"}


def latch_work_of_one() -> Scenario:
    """``work`` for a latch of one, written out again by hand: the review's
    ticks -- lit at 2, still lit at 40, after reset lit at 9 and dark at
    10."""
    return Scenario("work", (
        Snapshot("rest"), Wake(), Unchanged("rest"),
        Snapshot("clear_0"), Press(RESET), Wait(25),
        Unchanged("clear_0", name="reset_on_clear_0"),
        Press(SET), Wait(1), Expect(LAMP, DARK), Wait(1), Expect(LAMP, LIT),
        Wait(38), Expect(LAMP, LIT), Expect(LAMP, LIT),
        Snapshot("set_0"), Press(SET), Wait(25),
        Unchanged("set_0", name="set_on_set_0"),
        Press(RESET), Wait(9), Expect(LAMP, LIT), Wait(1),
        Expect(LAMP, DARK), Wait(15), Expect(LAMP, DARK),
        Unchanged("rest", name="restored")))


def latch_work_of_two() -> Scenario:
    """``work`` for a latch row of two, written out again by hand: cell 0
    at the review's ticks, cell 1 (seven across) read 25 ticks after each
    press, every lamp read after every press that changes one, and each
    cell pressed reset while clear and set while set, changing nothing."""
    lamp1 = moved(LAMP, 7)
    set1, reset1 = moved(SET, 7), moved(RESET, 7)
    return Scenario("work", (
        Snapshot("rest"), Wake(), Unchanged("rest"),
        Snapshot("clear_0"), Press(RESET), Wait(25),
        Unchanged("clear_0", name="reset_on_clear_0"),
        Press(SET), Wait(1), Expect(LAMP, DARK), Wait(1), Expect(LAMP, LIT),
        Wait(38), Expect(LAMP, LIT), Expect(LAMP, LIT), Expect(lamp1, DARK),
        Snapshot("set_0"), Press(SET), Wait(25),
        Unchanged("set_0", name="set_on_set_0"),
        Snapshot("clear_1"), Press(reset1), Wait(25),
        Unchanged("clear_1", name="reset_on_clear_1"),
        Press(set1), Wait(25), Expect(LAMP, LIT), Expect(lamp1, LIT),
        Snapshot("set_1"), Press(set1), Wait(25),
        Unchanged("set_1", name="set_on_set_1"),
        Press(RESET), Wait(9), Expect(LAMP, LIT), Wait(1),
        Expect(LAMP, DARK), Wait(15), Expect(LAMP, DARK), Expect(lamp1, LIT),
        Press(reset1), Wait(25), Expect(LAMP, DARK), Expect(lamp1, DARK),
        Unchanged("rest", name="restored")))


def toggle_work_of_two() -> Scenario:
    """``work`` for a toggle row of two, written out again by hand: cell 0
    at the flip-flop's ticks, cell 1 read 25 ticks after its press."""
    bulb, lamp0, lamp1 = (1, 0, 0), (3, 0, 0), (8, 0, 0)
    b0, b1 = (0, 0, -1), (5, 0, -1)
    return Scenario("work", (
        Snapshot("rest"), Wake(), Unchanged("rest"),
        Press(b0), Expect(bulb, {"lit": "true", "powered": "true"}),
        Wait(1), Expect(lamp0, DARK), Wait(1), Expect(lamp0, LIT),
        Wait(23), Expect(bulb, {"lit": "true", "powered": "false"}),
        Expect(lamp0, LIT), Expect(lamp1, DARK),
        Press(b1), Wait(25), Expect(lamp0, LIT), Expect(lamp1, LIT),
        Press(b0), Expect(bulb, {"lit": "false"}),
        Wait(5), Expect(lamp0, LIT), Wait(1), Expect(lamp0, DARK),
        Wait(19), Expect(lamp0, DARK), Expect(lamp1, LIT),
        Press(b1), Wait(25), Expect(lamp0, DARK), Expect(lamp1, DARK),
        Unchanged("rest", name="restored")))


def _ticks_between_presses(scenario) -> list:
    """The ticks of ``Wait`` between each press and the next."""
    gaps, since = [], None
    for step in scenario.steps:
        if isinstance(step, Press):
            if since is not None:
                gaps.append(since)
            since = 0
        elif isinstance(step, Wait) and since is not None:
            since += step.ticks
    return gaps


class ScenarioTests(unittest.TestCase):

    def test_a_latch_of_one_is_worked_at_the_designs_ticks(self):
        scenario, = latch(1).scenarios()
        self.assertEqual(scenario.digest(), latch_work_of_one().digest())
        self.assertEqual(scenario.steps, latch_work_of_one().steps)

    def test_a_latch_row_of_two_is_worked_cell_by_cell(self):
        scenario, = latch(2).scenarios()
        self.assertEqual(scenario.steps, latch_work_of_two().steps)
        self.assertEqual(scenario.digest(), latch_work_of_two().digest())

    def test_a_latch_row_of_three_checks_every_cell_and_reads_every_lamp(self):
        rule = latch(3)
        scenario, = rule.scenarios()
        names = {step.name for step in scenario.steps
                 if isinstance(step, Unchanged)}
        for i in range(3):
            self.assertIn(f"reset_on_clear_{i}", names)
            self.assertIn(f"set_on_set_{i}", names)
        # Between each press and the next (or the end), either an
        # Unchanged that the press changed nothing, or a read of every
        # lamp at the state the presses so far give it.
        lamps = rule.lamps
        lit = [False] * 3
        steps = list(scenario.steps)
        presses = [k for k, step in enumerate(steps)
                   if isinstance(step, Press)]
        for at, nxt in zip(presses, presses[1:] + [len(steps)]):
            press = steps[at].at
            span = steps[at + 1:nxt]
            for i in range(3):
                if press == moved(SET, 7 * i):
                    changed, lit[i] = not lit[i], True
                elif press == moved(RESET, 7 * i):
                    changed, lit[i] = lit[i], False
            with self.subTest(press=at):
                if changed:
                    final = {}
                    for step in span:
                        if isinstance(step, Expect) and step.at in lamps:
                            final[step.at] = step
                    self.assertEqual(final, {
                        lamp: Expect(lamp, LIT if on else DARK)
                        for lamp, on in zip(lamps, lit)})
                else:
                    self.assertTrue(any(isinstance(step, Unchanged)
                                        for step in span))
        self.assertEqual(lit, [False] * 3)

    def test_a_toggle_row_of_two_is_worked_at_the_flip_flops_ticks(self):
        scenario, = toggle(2).scenarios()
        self.assertEqual(scenario.digest(), toggle_work_of_two().digest())

    def test_no_press_is_within_25_ticks_of_another(self):
        for rule in (latch(1), latch(3), toggle(2), toggle(3)):
            with self.subTest(rule=rule):
                scenario, = rule.scenarios()
                presses = [step for step in scenario.steps
                           if isinstance(step, Press)]
                n = rule.count
                self.assertEqual(len(presses), 4 * n if rule.cell == "latch"
                                 else 2 * n)
                self.assertEqual(
                    {step.at for step in presses},
                    {cell for _, cell in rule.buttons})
                self.assertGreaterEqual(min(_ticks_between_presses(scenario)),
                                        25)

    def test_exact_ticks_are_asked_of_cell_0_alone(self):
        for rule in (latch(3), toggle(3)):
            with self.subTest(rule=rule):
                scenario, = rule.scenarios()
                lamps = rule.lamps
                waits = [step.ticks for step in scenario.steps
                         if isinstance(step, Wait)]
                self.assertTrue(all(ticks == 25 for ticks in waits
                                    if ticks not in (1, 5, 9, 15, 19, 23,
                                                     38)))
                read = {step.at for step in scenario.steps
                        if isinstance(step, Expect)}
                self.assertTrue(set(lamps) <= read)

    def test_cases_are_offered_only_at_the_counts_the_family_runs(self):
        offered = {}
        for kind in ("toggle", "latch"):
            for n in range(1, 5):
                rule = MemoryArray(n, STONE, cell=kind)
                offered[(kind, n)] = [(case[0], case[3])
                                      for case in rule.cases()]
        self.assertEqual(offered, {
            ("toggle", 1): [], ("toggle", 4): [], ("latch", 4): [],
            ("toggle", 2): [("memory_array_toggle_2", "pass")],
            ("toggle", 3): [("memory_array_toggle_3", "pass")],
            ("latch", 1): [("memory_array_latch_1", "pass"),
                           ("memory_array_latch_1_twin", "fail")],
            ("latch", 2): [("memory_array_latch_2", "pass")],
            ("latch", 3): [("memory_array_latch_3", "pass")]})
        self.assertEqual(MemoryArray.UNITS,
                         {"toggle": (2, 3), "latch": (1, 2, 3)})

    def test_its_cases_compile_through_the_probe(self):
        pm = _load("probe_machines")
        rule = latch(1)
        cases = rule.cases()
        self.assertIs(cases[0][1], rule.circuit())
        self.assertIs(cases[1][1], rule.twin())
        for rule in (latch(1), latch(3), toggle(2)):
            for case_id, made, scenarios, expect in rule.cases():
                with self.subTest(case=case_id):
                    compiled = pm.compile_circuit_cases(
                        case_id, "memories", made, scenarios, expect=expect,
                        data_version=DATA_VERSION)
                    self.assertEqual(len(compiled), 8)
                    self.assertEqual({case.pin for case in compiled},
                                     {made.layout_digest()})
                    self.assertFalse(any(case.positional
                                         for case in compiled))


class WriterTests(MachineSceneCase):
    """``Builder.machine`` over it, the shipped tables patched empty."""

    AT = (20, FLOOR, 20)

    def setUp(self):
        super().setUp()
        for name in ("VERDICTS", "PLAYED", "CLASSES", "TILINGS"):
            patcher = mock.patch.object(proven, name, {}, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)

    @staticmethod
    def doorstep(rule, placed) -> tuple:
        if rule.cell == "latch":
            return placed.world_cell((-1, -1, 3))
        return placed.world_cell((0, -1, -3))

    def refused(self, rule, proof) -> Refused:
        directory, save = self.scene()
        placed = rule.at(*self.AT)
        b = Builder(save)
        save.save()
        before = regions(directory)
        drawn = b.rng.getstate()
        with self.assertRaises(Refused) as caught:
            b.machine(placed, proof=proof,
                      doorstep=self.doorstep(rule, placed))
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)
        return caught.exception

    def test_the_default_proof_refuses_it_as_static(self):
        for rule in (latch(1), toggle(2)):
            with self.subTest(rule=rule):
                refused = self.refused(rule, "run")
                digest = rule.circuit().layout_digest()
                self.assertEqual(refused.faults, [
                    f"static, {proven.GAME_VERSION}: nothing here has run "
                    f"this layout in the game (layout {digest[:12]}...)"])

    def test_at_static_a_write_is_refused_as_not_judged(self):
        for rule, nets in ((latch(1), ("set_0", "reset_0")),
                           (toggle(2), ("toggle_0", "toggle_1"))):
            with self.subTest(rule=rule):
                refused = self.refused(rule, "static")
                self.assertTrue(refused.faults)
                for fault in refused.faults:
                    self.assertTrue(fault.startswith(
                        "not judged, and the game has not run this "
                        "layout: "), fault)
                for net in nets:
                    self.assertTrue(any(f"net {net}: " in fault
                                        for fault in refused.faults), net)

    @staticmethod
    def table(made, scenario, case_id: str, family: str) -> dict:
        """A pass of ``scenario`` for ``made`` at each of the eight frames,
        each pinned to its turned layout's own digest, as a run of the
        game would pin it."""
        found = []
        for facing, mirrored in FRAMES:
            turned = made.turned(Frame((0, 0, 0), facing, mirrored=mirrored))
            found.append(proven.Verdict(
                facing=facing, mirrored=mirrored, outcome="pass",
                classes=proven.ALL_CLASSES, seams=frozenset(),
                positional=False, scenarios=(scenario.name,),
                scenario_digests=(scenario.digest(),), failed=None,
                rule=case_id, family=family,
                placed=turned.placed_digest(), deterministic=True,
                launches=2, repeats=5, game=proven.GAME_VERSION,
                data_version=proven.DATA_VERSION))
        return {made.layout_digest(): tuple(found)}

    def written(self, rule, verdicts):
        _, save = self.scene()
        placed = rule.turned(Frame(self.AT, "west", mirrored=True))
        b = Builder(save, verdicts=verdicts)
        result = b.machine(placed, doorstep=self.doorstep(rule, placed))
        self.assertEqual(result.proof.level, "run", str(result.proof))
        self.assertEqual(result.written + result.already,
                         len(placed.blocks))
        self.assertEqual(placed.verify(save, at_rest=True), [])
        finished = b.finish()
        self.assertEqual(
            (finished.machines, finished.machines_not_at_rest,
             finished.machines_checked), ([], [], 1))

    def test_a_toggle_row_of_one_is_written_on_the_flip_flops_verdict(self):
        flip = TFlipFlop(STONE)
        scenario, = flip.scenarios()
        verdicts = self.table(flip.circuit(), scenario, "t_flip_flop",
                              "flipflops")
        self.written(toggle(1), verdicts)

    def test_a_latch_row_is_written_at_run_under_a_made_table(self):
        rule = latch(2)
        scenario, = rule.scenarios()
        self.written(rule, self.table(rule.circuit(), scenario,
                                      "memory_array_latch_2", "memories"))


class ValueTests(unittest.TestCase):

    def refused(self, error, words=None, *, count=1, casing=STONE,
                cell="latch"):
        with self.assertRaises(error) as caught:
            MemoryArray(count, casing, cell=cell)
        if words is not None:
            self.assertEqual(str(caught.exception), words)

    def test_a_count_that_is_no_whole_number_or_under_one(self):
        for count in (True, 1.0, "2", None):
            with self.subTest(count=count):
                self.refused(TypeError, count=count)
        self.refused(NBTError, "MemoryArray lays 1 cell or more, not 0",
                     count=0)

    def test_a_cell_that_is_neither_kind(self):
        self.refused(TypeError, cell=None)
        self.refused(NBTError, cell="dropper")

    def test_a_latch_casing_that_carries_no_signal(self):
        self.refused(NBTError,
                     "MemoryArray refuses casing=minecraft:glass: it "
                     "carries no signal, and each button's power must pass "
                     "through the block it hangs on, and the ring's signal "
                     "through each block between two of its diodes, to the "
                     "diode behind it", casing=GLASS)

    def test_a_latch_casing_a_comparator_reads_as_itself(self):
        self.refused(NBTError,
                     "MemoryArray refuses casing=minecraft:respawn_anchor"
                     "[charges=0]: a comparator reads an analog signal of "
                     "it, which ComparatorBlock.getInputSignal takes ahead "
                     "of the power into the block, so the ring's "
                     "comparator, set behind a cell of it, would read the "
                     "block and not the signal",
                     casing="minecraft:respawn_anchor")

    def test_a_toggle_casing_is_held_as_the_flip_flop_holds_it(self):
        with self.assertRaises(NBTError) as caught:
            MemoryArray(2, GLASS, cell="toggle")
        self.assertTrue(str(caught.exception).startswith(
            "MemoryArray refuses casing=minecraft:glass: it carries no "
            "signal, and the button's power must pass through"))

    def test_a_palette_none_a_mix_a_material_or_no_block(self):
        for kind in ("toggle", "latch"):
            for casing in (Mix([(STONE, 1)]), Material(STONE), FROM_PALETTE,
                           None, 7):
                with self.subTest(kind=kind, casing=casing):
                    self.refused(TypeError, casing=casing, cell=kind)
        self.refused(NBTError, casing="minecraft:oak_stairs")

    def test_it_is_a_value(self):
        rule = latch(2)
        self.assertEqual(rule, latch(2))
        self.assertEqual(hash(rule), hash(latch(2)))
        self.assertNotEqual(rule, toggle(2))
        self.assertNotEqual(rule, latch(3))
        self.assertNotEqual(rule, MemoryArray(2, "minecraft:smooth_stone",
                                              cell="latch"))
        self.assertIs(copy.copy(rule), rule)
        self.assertIs(copy.deepcopy(rule), rule)
        self.assertEqual(pickle.loads(pickle.dumps(rule)), rule)
        with self.assertRaises(AttributeError):
            rule.count = 3
        with self.assertRaises(AttributeError):
            del rule.count
        self.assertIs(rule.circuit(), rule.circuit())
        self.assertEqual((rule.count, rule.cell, str(rule.casing)),
                         (2, "latch", STONE))
        self.assertEqual(MemoryArray(2, STONE), toggle(2))

    def test_describe_says_set_and_reset_together_in_the_designs_words(self):
        said = latch(2).describe()
        self.assertIn(
            "Set and reset pressed in the same tick do not end clear: they "
            "leave a pulse going round the ring for good, on 4 ticks and "
            "off 4, with the lamp lit. One more press of reset clears it. "
            "Six ticks apart the later press wins; closer than that is not "
            "promised.", said)
        self.assertNotIn("reset", toggle(2).describe())
        self.assertIn("play", toggle(2).describe())


class ImportTests(unittest.TestCase):

    def test_the_module_imports_alone(self):
        done = subprocess.run(
            [sys.executable, "-c",
             "import heaton_voxel.craft.build.machines.memory as m; "
             "print(m.MemoryArray.__name__)"],
            cwd=ROOT, capture_output=True, text=True, timeout=120)
        self.assertEqual((done.returncode, done.stdout.strip()),
                         (0, "MemoryArray"), done.stderr)

    def test_the_module_exports_its_rule(self):
        self.assertEqual(memory.__all__, ["MemoryArray"])


if __name__ == "__main__":
    unittest.main()
