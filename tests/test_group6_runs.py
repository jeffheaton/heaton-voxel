"""What the game did with the later track's sixth group, memory and
arithmetic, as the probe vendored it: four rules, in all eight frames, and
the seeded run of the four written into one world.

``tools/probe_machines.py`` ran each family in the game's own test server
and vendored what each copy did under ``fixtures/machines/``:
``flipflops.json``, TFlipFlop with its lamp and without and the lamp's twin
(``--family flipflops``); ``memories.json``, MemoryArray's toggle rows of
two and three, its latch rows of one, two and three and the latch of one's
twin (``--family memories``); ``rams.json``, Ram and its twin (``--family
rams``); and ``adders.json``, Calculator and its twin (``--family
adders``). Every record read here through a trace is judged again from that
trace, against the case the code compiles now, by
``tests/test_probe_machines.py``'s ``vendored_judgment``, once a process and
shared with ``PinTests``. Nothing here starts the game; the fixtures and
``proven.py`` are read, never written.

* ``RecordTests``: each family as the catalog's samples compile it, every
  case in eight frames, pinned to its circuit, run in 26.4 at DataVersion
  5136 with the shipped bench; every rule passing in every frame, every
  copy holding, its wake changing nothing; every twin failing, no copy
  holding; the shipped table holding the group's 104 verdicts over 13
  layouts.
* ``ReadTests``: every read of every passing record's trace at the tick
  DESIGN.md section 4 gives it, written out here: the flip-flop's bulb in
  the press's own tick and its lamp at 1 and 2, and at 5 and 6; a latch's
  lamp at 1, 2 and 40 after its set and at 9 and 10 after its reset; the
  RAM's lamps 24 ticks after a lever and 40 after the write, holding the
  words its scenario stores; and the calculator's five lamps 66 ticks after
  each of the 256 levers of its Gray walk, showing the sum.
* ``TwinTests``: each twin's failures, the same in every frame.
* ``TilingTests``: ``proven.TILINGS``' two new tilings, the toggle row's at
  counts 1 (``flipflops``), 2 and 3 (``memories``) and the latch row's at
  1, 2 and 3, and the tiling keys every record carries.
* ``PlayTests``: the play table unchanged, its eighteen entries and the
  repeater's ``powered``.
* ``SeededTests``: ``fixtures/machines/seeded/memories.json``, the seeded
  run the steward's G-5 vendored, judged again over the world
  ``bm.memories_world`` makes now.
"""

from __future__ import annotations

import functools
import importlib
import json
import os
import shlex
import shutil
import sys
import tempfile
import unittest

from heaton_voxel.blocks import BlockState
from heaton_voxel.craft.build.machines import catalog, proven
from heaton_voxel.craft.build.machines import scenario as sc
from heaton_voxel.craft.build.machines.adders import Calculator
from heaton_voxel.craft.build.machines.flipflops import TFlipFlop
from heaton_voxel.craft.build.machines.memory import MemoryArray
from heaton_voxel.craft.build.machines.ram import Ram
from heaton_voxel.craft.build.machines.scenario import FRAMES
from heaton_voxel.craft.geometry import Frame
from heaton_voxel.nbt import TagCompound
from heaton_voxel.snbt import to_snbt
from heaton_voxel.world import OVERWORLD, MinecraftSave

# One judgment of each record a process: the probe's tests are imported
# under the name the runner gave this module, as tests/test_group5_runs.py
# imports them, so this module and ``PinTests`` read one memo.
if __package__:
    from tests import test_group3_runs as group3
    from tests import test_probe_machines as probe_tests
else:
    import test_group3_runs as group3
    import test_probe_machines as probe_tests

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load(name: str, directory: str = os.path.join(_ROOT, "tools")):
    # The tools import their siblings by bare name, as they do when run as
    # scripts; the directory is on the path only for the import.
    sys.path.insert(0, directory)
    try:
        return importlib.import_module(name)
    finally:
        sys.path.remove(directory)


bm = _load("bench_machine")

MACHINES = probe_tests.MACHINES
compiled_cases = probe_tests.compiled_cases
pm = probe_tests.pm
vendored_judgment = probe_tests.vendored_judgment

#: The sixth group's four rules, by the family each is vendored in.
GROUP6 = {"TFlipFlop": "flipflops", "MemoryArray": "memories", "Ram": "rams",
          "Calculator": "adders"}

#: The four families, and how many records each holds: every case of every
#: sample, its twin's beside it, in eight frames, one record a scenario --
#: the flip-flop with its lamp, without it, and the lamp's twin; the toggle
#: rows of two and three, the latch rows of one, two and three, and the
#: latch of one's twin; the RAM and its twin; the calculator and its twin.
FAMILIES = {"flipflops": 24, "memories": 48, "rams": 16, "adders": 16}

#: The layouts the group adds to the shipped table, and the verdicts, one a
#: frame: three for the flip-flop, six for the rows, two each for the RAM
#: and the calculator.
LAYOUTS, VERDICTS = 3 + 6 + 2 + 2, 8 * (3 + 6 + 2 + 2)

#: The shipped table's size before the group: the core set's and group 5's,
#: 1,237 verdicts over 334 layouts (``tests/test_probe_machines.py``).
BEFORE = (1237, 334)

#: A case whose layout holds dust or a piston stands every copy at every
#: hash class and sixteen seamed residues, two launches of five repeats;
#: any other, one copy an execution.
POSITIONAL_COPIES = pm.LAUNCHES * pm.REPEATS * (256 + pm.SEAMS)
ONE_A_RUN = pm.LAUNCHES * pm.REPEATS

#: The cases that hold dust or a piston: the RAM and the calculator and
#: their twins. The flip-flop and the rows hold a button, a bulb,
#: repeaters, comparators and lamps, and no dust.
POSITIONAL = {"ram", "ram_twin", "calculator", "calculator_twin"}

#: The twins, each its rule's one.
TWINS = {"t_flip_flop_twin", "memory_array_latch_1_twin", "ram_twin",
         "calculator_twin"}

#: The game and DataVersion every record of the group ran at.
GAME, DATA_VERSION = "26.4.1", 5141

#: What each passing case's record says it played, written out here: the
#: flip-flop and the toggle rows a lamp and a bulb; the latch rows a lamp,
#: the comparator and the repeaters of their rings; the RAM and the
#: calculator a lever and a lamp.
LAMP = "minecraft:redstone_lamp"
BULB = "minecraft:waxed_copper_bulb"
LEVER = "minecraft:lever"
COMPARATOR = "minecraft:comparator"
REPEATER = "minecraft:repeater"
_TOGGLE_PLAY = {LAMP: ["lit"], BULB: ["lit", "powered"]}
_LATCH_PLAY = {COMPARATOR: ["powered"], LAMP: ["lit"], REPEATER: ["powered"]}
PLAYED = {"t_flip_flop": _TOGGLE_PLAY, "t_flip_flop_no_lamp": {BULB: ["lit", "powered"]},
          "memory_array_toggle_2": _TOGGLE_PLAY, "memory_array_toggle_3": _TOGGLE_PLAY,
          "memory_array_latch_1": _LATCH_PLAY, "memory_array_latch_2": _LATCH_PLAY,
          "memory_array_latch_3": _LATCH_PLAY,
          "ram": {LEVER: ["powered"], LAMP: ["lit"]},
          "calculator": {LEVER: ["powered"], LAMP: ["lit"]}}


def lamp(lit) -> str:
    return f"{LAMP}[lit={'true' if lit else 'false'}]"


def bulb(lit: bool, powered: bool) -> str:
    return (f"{BULB}[lit={'true' if lit else 'false'},"
            f"powered={'true' if powered else 'false'}]")


#: The flip-flop's cells, written out from DESIGN.md 4.1: the mount, the
#: button on its north face, the bulb east of the mount and the lamp two
#: further east, past the comparator.
FLIP_BUTTON, FLIP_BULB, FLIP_LAMP = (0, 0, -1), (1, 0, 0), (3, 0, 0)

#: A toggle row's step along across, and a latch row's, from DESIGN.md 4.2.
TOGGLE_STEP, LATCH_STEP = 5, 7

#: A latch's cells, unit 0, from DESIGN.md 4.2: its lamp, its set button on
#: the south face of ``X4`` and its reset button on the south face of
#: ``Mr``.
LATCH_LAMP, LATCH_SET, LATCH_RESET = (2, 0, 0), (-1, 0, 1), (-3, 0, 0)

#: The RAM's figures, from DESIGN.md 4.3: the four patterns its scenario
#: stores at addresses 0 to 3, the data it reads them back with, and the
#: ticks a read waits after a lever and after the write button.
RAM_PATTERNS = (0b0101, 0b1010, 0b0011, 0b1100)
RAM_RECALL = 0b1001
RAM_SETTLE, RAM_WRITE = 24, 40

#: The RAM's lamps and its ports, written out from DESIGN.md 4.3 and its
#: appendix A: lamp ``q<i>`` showing bit ``i`` at ``LAMP(b) = (6 b + 4, 2,
#: 25)`` for slot ``b = 3 - i``; levers ``a0`` and ``a1`` at the word strip's
#: front, the write button on the south face of its block, and data lever
#: ``d<i>`` at ``(X, 0, 24)``, ``X`` six a bit from ``d3`` at 0.
RAM_LAMPS = {"q3": (4, 2, 25), "q2": (10, 2, 25), "q1": (16, 2, 25), "q0": (22, 2, 25)}
RAM_PORTS = {"a0": (-9, 0, 22), "a1": (-7, 0, 23), "write": (-3, 1, 23),
             "d3": (0, 0, 24), "d2": (6, 0, 24), "d1": (12, 0, 24), "d0": (18, 0, 24)}

#: The ticks a read of the calculator waits after a lever: the longest path
#: from a lever to a lamp, 60, and 2 for a hazard and 4 for a lamp going
#: dark (DESIGN.md 4.4).
CALC_SETTLE = 66


def _expected(cases: list) -> list:
    """``[(stimulus, ticks, local cell, state), ...]`` from a list whose
    items are a stimulus, ``("press" | "use", cell)``, ``("wait", ticks)``
    or ``("read", cell, state)``: each read numbered by the stimuli before
    it and timed from the last, as a trace's events count them. Reads
    before any stimulus carry ``None`` for their ticks, which are the
    wake's to say."""
    found, stimulus, clock, since = [], 0, 0, None
    for item in cases:
        if item[0] in ("press", "use"):
            stimulus += 1
            since = clock
        elif item[0] == "wait":
            clock += item[1]
        else:
            found.append((stimulus, None if since is None else clock - since,
                          item[1], item[2]))
    return found


def _stimuli(cases: list) -> list:
    return [item for item in cases if item[0] in ("press", "use")]


def flip_flop_steps(with_lamp: bool) -> list:
    """The flip-flop's ``toggle``, as DESIGN.md 4.1 writes it: twice over,
    a press and the bulb lit and powered in its tick, the lamp dark at 1
    and lit at 2, at 25 the bulb lit and unpowered and the lamp lit; a
    press and the bulb dark, still powered by the button, in its tick, the
    lamp lit at 5 and dark at 6. Without the lamp, the bulb alone."""
    steps = []
    for _ in range(2):
        steps += [("press", FLIP_BUTTON), ("read", FLIP_BULB, bulb(True, True))]
        if with_lamp:
            steps += [("wait", 1), ("read", FLIP_LAMP, lamp(False)),
                      ("wait", 1), ("read", FLIP_LAMP, lamp(True)), ("wait", 23)]
        else:
            steps.append(("wait", 25))
        steps.append(("read", FLIP_BULB, bulb(True, False)))
        if with_lamp:
            steps.append(("read", FLIP_LAMP, lamp(True)))
        steps += [("press", FLIP_BUTTON), ("read", FLIP_BULB, bulb(False, True))]
        if with_lamp:
            steps += [("wait", 5), ("read", FLIP_LAMP, lamp(True)),
                      ("wait", 1), ("read", FLIP_LAMP, lamp(False)), ("wait", 19)]
        else:
            steps.append(("wait", 25))
    return steps


def _moved(cell, across: int) -> tuple:
    return (cell[0] + across, cell[1], cell[2])


def toggle_row_steps(count: int) -> list:
    """A toggle row's ``work``, from DESIGN.md 4.2: each cell turned on in
    order, cell 0 timed as the flip-flop is, every lamp read 25 ticks after
    the press, those up to the cell lit; then each turned off in order,
    every lamp read 25 on, those past the cell lit."""
    lamps = [_moved(FLIP_LAMP, TOGGLE_STEP * j) for j in range(count)]
    steps = []
    for off in (False, True):
        for i in range(count):
            steps.append(("press", _moved(FLIP_BUTTON, TOGGLE_STEP * i)))
            if i == 0 and not off:
                steps += [("read", FLIP_BULB, bulb(True, True)),
                          ("wait", 1), ("read", lamps[0], lamp(False)),
                          ("wait", 1), ("read", lamps[0], lamp(True)), ("wait", 23),
                          ("read", FLIP_BULB, bulb(True, False))]
            elif i == 0:
                steps += [("read", FLIP_BULB, bulb(False, True)),
                          ("wait", 5), ("read", lamps[0], lamp(True)),
                          ("wait", 1), ("read", lamps[0], lamp(False)), ("wait", 19)]
            else:
                steps.append(("wait", 25))
            steps += [("read", cell, lamp(j > i if off else j <= i))
                      for j, cell in enumerate(lamps)]
    return steps


def latch_row_steps(count: int) -> list:
    """A latch row's ``work``, from DESIGN.md 4.2: for each cell in order,
    its reset pressed while it is clear, and nothing read; its set pressed
    -- cell 0's lamp dark at 1, lit at 2 and still lit at 40, every lamp
    read then, any other cell's every lamp read at 25 -- those up to the
    cell lit; its set pressed again and nothing read. Then each reset in
    order, cell 0's lamp lit at 9 and dark at 10, every lamp read 25 ticks
    on, those past the cell lit."""
    lamps = [_moved(LATCH_LAMP, LATCH_STEP * j) for j in range(count)]
    steps = []
    for i in range(count):
        set_ = _moved(LATCH_SET, LATCH_STEP * i)
        steps += [("press", _moved(LATCH_RESET, LATCH_STEP * i)), ("wait", 25),
                  ("press", set_)]
        if i == 0:
            steps += [("wait", 1), ("read", lamps[0], lamp(False)),
                      ("wait", 1), ("read", lamps[0], lamp(True)),
                      ("wait", 38), ("read", lamps[0], lamp(True))]
        else:
            steps.append(("wait", 25))
        steps += [("read", cell, lamp(j <= i)) for j, cell in enumerate(lamps)]
        steps += [("press", set_), ("wait", 25)]
    for i in range(count):
        steps.append(("press", _moved(LATCH_RESET, LATCH_STEP * i)))
        if i == 0:
            steps += [("wait", 9), ("read", lamps[0], lamp(True)),
                      ("wait", 1), ("read", lamps[0], lamp(False)), ("wait", 15)]
        else:
            steps.append(("wait", 25))
        steps += [("read", cell, lamp(j > i)) for j, cell in enumerate(lamps)]
    return steps


def ram_steps() -> list:
    """The RAM's ``store``, from DESIGN.md 4.3 and its appendix B: for each
    address 0 to 3, the address set a lever at a time, ``a1`` before
    ``a0``, each followed by 24 ticks; the data set, its changed levers
    ``d3`` first, then 24; the lamps read as the word the address already
    holds; the write pressed and the lamps read 40 on as the word written.
    Then the data moved to 1001 and addresses 3, 1, 0 and 2 read back; the
    complement of each pattern written at 0 to 3 and read back at 2, 0, 1
    and 3; 0 written at 3, 2, 1 and 0; and the address and data returned.
    The lamps ``q3`` to ``q0`` show bit 3 to bit 0 of a word."""
    steps, held = [], [0] * 4
    now = {"addr": 0, "data": 0}

    def read(word):
        steps.extend(("read", RAM_LAMPS[f"q{i}"], lamp(word >> i & 1))
                     for i in (3, 2, 1, 0))

    def address(to):
        for bit, name in ((2, "a1"), (1, "a0")):
            if (now["addr"] ^ to) & bit:
                steps.extend([("use", RAM_PORTS[name]), ("wait", RAM_SETTLE)])
        now["addr"] = to

    def data(word):
        moved = [i for i in (3, 2, 1, 0) if (now["data"] ^ word) >> i & 1]
        steps.extend(("use", RAM_PORTS[f"d{i}"]) for i in moved)
        if moved:
            steps.append(("wait", RAM_SETTLE))
        now["data"] = word

    def write(to, word):
        address(to)
        data(word)
        read(held[to])
        steps.extend([("press", RAM_PORTS["write"]), ("wait", RAM_WRITE)])
        read(word)
        held[to] = word

    for to, word in enumerate(RAM_PATTERNS):
        write(to, word)
    data(RAM_RECALL)
    for to in (3, 1, 0, 2):
        address(to)
        read(held[to])
    for to, word in enumerate(RAM_PATTERNS):
        write(to, word ^ 0b1111)
    for to in (2, 0, 1, 3):
        address(to)
        read(held[to])
    for to in (3, 2, 1, 0):
        write(to, 0)
    address(0)
    data(0)
    return steps


def calculator_sum(a: int, b: int) -> dict:
    """``{lamp name: lit}`` of ``a + b``: ``c`` the 16, ``s3`` to ``s0`` the
    8 to 1."""
    total = a + b
    return {"c": bool(total >> 4 & 1),
            **{f"s{k}": bool(total >> k & 1) for k in range(4)}}


#: The calculator's walk, written out: the cyclic Gray path over its eight
#: levers, ``a0`` to ``a3`` the word's low four bits and ``b0`` to ``b3``
#: its high four, back to 0 + 0.
GRAY_WALK = tuple(i ^ (i >> 1) for i in range(256)) + (0,)


def calculator_steps() -> list:
    """The calculator's ``sums``, from DESIGN.md 4.4: its five lamps read
    at rest, dark; then for each step of :data:`GRAY_WALK` the one lever
    that changes used and, 66 ticks on, its five lamps read ``c`` to
    ``s0``, showing the sum. The steps, the ticks and the sums are written
    out here; the cells of the levers and lamps are the rule's own
    (``Calculator.LEVERS``, ``Calculator.LAMPS``), since DESIGN.md leaves
    the slice's literal cells to its build, and what holds them is the
    trace: each cell it read or used is the game's, taken back to the
    scenario's own cells."""
    def read(word):
        shown = calculator_sum(word & 15, word >> 4)
        return [("read", Calculator.LAMPS[name], lamp(shown[name]))
                for name in ("c", "s3", "s2", "s1", "s0")]

    steps = read(0)
    for before, after in zip(GRAY_WALK, GRAY_WALK[1:]):
        (k,) = [k for k in range(8) if (before ^ after) >> k & 1]
        name = f"a{k}" if k < 4 else f"b{k - 4}"
        steps += [("use", Calculator.LEVERS[name]), ("wait", CALC_SETTLE)] + read(after)
    return steps


#: Each passing case's scenario as this module writes it out, by case id.
STEPS = {"t_flip_flop": lambda: flip_flop_steps(True),
         "t_flip_flop_no_lamp": lambda: flip_flop_steps(False),
         "memory_array_toggle_2": lambda: toggle_row_steps(2),
         "memory_array_toggle_3": lambda: toggle_row_steps(3),
         "memory_array_latch_1": lambda: latch_row_steps(1),
         "memory_array_latch_2": lambda: latch_row_steps(2),
         "memory_array_latch_3": lambda: latch_row_steps(3),
         "ram": ram_steps, "calculator": calculator_steps}


@functools.lru_cache(maxsize=None)
def cases_by_rule() -> dict:
    """``{catalog rule: ((sample, case id, circuit, scenarios, expect),
    ...)}`` for the sixth group's four rules, each sample's cases in the
    catalog's order, built once a process."""
    found: dict = {}
    for entry in catalog.RULES:
        if entry.rule not in GROUP6:
            continue
        found[entry.rule] = tuple(
            (sample, case_id, circuit, scenarios, expect)
            for sample in catalog.samples(entry)
            for case_id, circuit, scenarios, expect in sample.cases())
    return found


@functools.lru_cache(maxsize=None)
def owner() -> dict:
    """``{case id: catalog rule}`` for every case of the four."""
    return {case_id: rule for rule, made in cases_by_rule().items()
            for _, case_id, _, _, _ in made}


@functools.lru_cache(maxsize=None)
def circuits() -> dict:
    """``{case id: unplaced circuit}`` for every case of the four."""
    return {case_id: circuit for made in cases_by_rule().values()
            for _, case_id, circuit, _, _ in made}


@functools.lru_cache(maxsize=None)
def document(family: str) -> dict:
    """``fixtures/machines/<family>.json`` as the file holds it, parsed once
    a process: a test reads it and changes nothing."""
    with open(os.path.join(MACHINES, f"{family}.json"), encoding="utf-8") as handle:
        return json.load(handle)


def raw(family: str) -> list:
    return document(family)["cases"]


def records_of(case_id: str) -> list:
    """The raw records of ``case_id``, in the fixture's order."""
    family = GROUP6[owner()[case_id]]
    return [record for record in raw(family) if record["rule"] == case_id]


def judged(family: str, record: dict):
    """``record``'s judgment from its own trace, made once a process."""
    return vendored_judgment(family, record["rule"], record["facing"],
                             record["mirrored"], record["scenario_name"]).traced()


def compiled_of(record: dict):
    """The case the code compiles now for ``record``."""
    return compiled_cases()[(record["rule"], record["facing"], record["mirrored"],
                             record["scenario_name"])]


def frame_of(record: dict) -> tuple:
    return (record["facing"], record["mirrored"])


def first_trace(family: str, record: dict) -> dict:
    """The first trace ``record`` keeps, in the record's order."""
    digest = (record["trace"] if record["trace"] is not None
              else record["groups"][0]["trace"])
    return document(family)["traces"][digest]


def _canonical(text: str) -> str:
    return str(BlockState.parse(text).canonical())


def traced(family: str, record: dict) -> tuple:
    """``(stimuli, reads)`` of ``record``'s first trace, each cell taken
    back to the scenario's own cells: ``stimuli`` ``[(kind, cell), ...]``,
    each press or use in order; ``reads`` ``[(stimulus, ticks, cell,
    state), ...]``, each read the trace recorded, numbered by the stimuli
    before it and timed from the last -- ``None`` before the first -- its
    state as the game held it."""
    case = compiled_of(record)
    local: dict = {}

    def cell_of(at) -> tuple:
        # ``local_cell`` finds the frame's origin afresh each call, from the
        # scenario's cells, which the calculator's 1,285 reads make slow.
        at = tuple(at)
        if at not in local:
            local[at] = pm.local_cell(case, at)
        return local[at]

    stimuli, reads, since = [], [], None
    for tick, kind, data in first_trace(family, record)["events"]:
        if kind in ("press", "use"):
            stimuli.append((kind, cell_of(data["at"])))
            since = tick
        elif kind == "record":
            reads.append((len(stimuli), None if since is None else tick - since,
                          cell_of(data["at"]), _canonical(data["state"])))
    return stimuli, reads


class RecordTests(unittest.TestCase):
    """The four families as the catalog's samples compile them: every case
    recorded in eight frames, pinned to its circuit, in 26.4; the rules
    passing and their twins failing in every copy."""

    def test_each_family_records_its_rules_cases_in_eight_frames(self):
        """Each family holds exactly the cases its rules' catalog samples
        make -- each case id, its one scenario, in all eight frames -- each
        record pinned to the unturned circuit it was compiled from and
        standing as many copies as its layout asks: 2,720 at every class
        and sixteen seamed residues where it holds dust or a piston (the
        RAM, the calculator and their twins), ten where it holds neither
        (the flip-flops and the rows)."""
        wanted = {family: set() for family in FAMILIES}
        pins = {}
        for rule, made in cases_by_rule().items():
            for _, case_id, circuit, scenarios, _ in made:
                pins[case_id] = circuit.layout_digest()
                self.assertEqual(len(scenarios), 1, case_id)
                for facing, mirrored in FRAMES:
                    wanted[GROUP6[rule]].add((case_id, facing, mirrored, scenarios[0].name))
        self.assertEqual(set(owner().values()), set(GROUP6))
        self.assertEqual(set(owner()), set(STEPS) | TWINS)
        self.assertEqual(len(owner()), LAYOUTS)
        positional = set()
        for family, count in FAMILIES.items():
            with self.subTest(family=family):
                found = [(r["rule"], r["facing"], r["mirrored"], r["scenario_name"])
                         for r in raw(family)]
                self.assertEqual(len(found), count)
                self.assertEqual(set(found), wanted[family])
                for record in raw(family):
                    case = compiled_of(record)
                    copies = POSITIONAL_COPIES if case.positional else ONE_A_RUN
                    self.assertEqual(
                        (record["pin"], record["placed"], record["runs"]["copies"],
                         record["positional"], case.family),
                        (pins[record["rule"]], case.placed, copies, case.positional,
                         family), record["rule"])
                    if case.positional:
                        positional.add(record["rule"])
                        self.assertEqual((record["classes"], len(record["seams"])),
                                         ("all", pm.SEAMS), record["rule"])
                    else:
                        self.assertEqual((len(record["classes"]), record["seams"]),
                                         (ONE_A_RUN, []), record["rule"])
        self.assertEqual(positional, POSITIONAL)

    def test_every_record_ran_in_26_4_with_the_shipped_bench(self):
        """Each fixture names 26.4 at DataVersion 5136, the shipped table's
        game, its bench the shipped driver's digest and protocol 2; and
        every record, read through ``scenario.read_cases``, names 26.4."""
        for family in FAMILIES:
            with self.subTest(family=family):
                data = document(family)
                self.assertEqual(
                    (data["family"], data["game"], data["data_version"], data["bench"],
                     data["protocol"]),
                    (family, GAME, DATA_VERSION, proven.BENCH, 2))
                records = sc.read_cases(os.path.join(MACHINES, f"{family}.json"))
                self.assertEqual(len(records), FAMILIES[family])
                self.assertEqual({record.game for record in records}, {GAME})
        self.assertEqual((proven.GAME_VERSION, proven.DATA_VERSION), (GAME, DATA_VERSION))

    def test_every_rule_passes_in_every_frame_and_every_twin_fails(self):
        """Every case a rule is expected to pass passed in each of the eight
        frames, every copy holding, its wake changing nothing, its trace one
        and no measure named; every twin's failed, no copy holding, its wake
        changing nothing, with one trace. Its verdicts, read off the fixture
        and the shipped table alike, are one a frame in ``FRAMES`` order,
        each run in 26.4 at DataVersion 5136, two launches of five repeats
        -- so a rule's sample written in a 26.4 world, at an interior site
        where it is positional, is ``run``."""
        twins = []
        for rule, made in sorted(cases_by_rule().items()):
            family = GROUP6[rule]
            table = sc.read_verdicts(os.path.join(MACHINES, f"{family}.json"))
            for _, case_id, circuit, scenarios, expect in made:
                if expect == "fail":
                    twins.append(case_id)
                with self.subTest(case=case_id):
                    found = records_of(case_id)
                    self.assertEqual(len(found), 8)
                    for record in found:
                        copies = record["runs"]["copies"]
                        held = copies if expect == "pass" else 0
                        self.assertEqual(
                            (record["verdict"], record["held"], record["wake_changes"],
                             record["deterministic"], record["measures"]),
                            (expect, held, 0, True, {}))
                        judgment = judged(family, record)
                        self.assertEqual(
                            (judgment.verdict, judgment.copies, judgment.held,
                             judgment.deterministic, judgment.wake_changes),
                            (expect, copies, held, True, 0))
                        self.assertEqual(len(judgment.digests), 1)
                        self.assertEqual(judgment.digests[0], judgment.groups[0].trace)
                    pin = circuit.layout_digest()
                    for verdicts in (table[pin], proven.VERDICTS[pin]):
                        self.assertEqual([(v.facing, v.mirrored) for v in verdicts],
                                         list(FRAMES))
                        for verdict in verdicts:
                            self.assertEqual(
                                (verdict.rule, verdict.family, verdict.outcome,
                                 verdict.scenarios, verdict.game, verdict.data_version,
                                 verdict.launches, verdict.repeats),
                                (case_id, family, expect,
                                 tuple(s.name for s in scenarios), GAME, DATA_VERSION,
                                 pm.LAUNCHES, pm.REPEATS))
        self.assertEqual(set(twins), TWINS)

    def test_each_passing_record_played_what_its_rule_plays(self):
        """Each passing record names what its trace shows played, as
        :data:`PLAYED` writes it out; a twin's names nothing."""
        for family in FAMILIES:
            for record in raw(family):
                with self.subTest(case=record["rule"], frame=frame_of(record)):
                    if record["rule"] in TWINS:
                        self.assertIsNone(record["played"])
                    else:
                        self.assertEqual(record["played"], PLAYED[record["rule"]])

    def test_the_shipped_table_holds_the_groups_104_verdicts_over_13_layouts(self):
        """The shipped table holds the group's verdicts, eight a layout over
        its thirteen layouts -- each a case of the four families', and each
        pinned by one family alone, since the memories run no toggle row of
        one, the flip-flop's layout -- and the 1,237 over 334 before
        them."""
        pins = {circuit.layout_digest() for made in cases_by_rule().values()
                for _, _, circuit, _, _ in made}
        self.assertEqual(len(pins), LAYOUTS)
        self.assertEqual(sum(len(proven.VERDICTS[pin]) for pin in pins), VERDICTS)
        self.assertEqual({verdict.family for pin in pins for verdict in proven.VERDICTS[pin]},
                         set(FAMILIES))
        for pin in pins:
            self.assertEqual(len({verdict.family for verdict in proven.VERDICTS[pin]}), 1)
        # What stood before the group is counted over the families named
        # before it, never as everything not the group's, so a family a
        # later group vendors moves nothing here.
        before = probe_tests.FAMILIES_BEFORE_GROUP6
        self.assertEqual(set(FAMILIES) & before, set())
        earlier = {pin: found for pin, found in proven.VERDICTS.items()
                   if {verdict.family for verdict in found} <= before
                   and probe_tests.before_h1(found)}
        self.assertEqual((sum(len(found) for found in earlier.values()), len(earlier)), BEFORE)
        self.assertEqual(set(earlier) & pins, set())
        # The probe's pins count the same group the same way.
        self.assertEqual(probe_tests.BEFORE_GROUP6, BEFORE)
        self.assertEqual({family: n for family, (n, _) in
                          probe_tests.GROUP6_FAMILIES.items()},
                         {family: 8 * len({record["pin"] for record in raw(family)})
                          for family in FAMILIES})
        self.assertEqual(sum(n for n, _ in probe_tests.GROUP6_FAMILIES.values()), VERDICTS)
        self.assertEqual(sum(n for _, n in probe_tests.GROUP6_FAMILIES.values()), LAYOUTS)
        # Each family's layouts, not only their sum: three, six, two and two.
        self.assertEqual({family: n for family, (_, n) in
                          probe_tests.GROUP6_FAMILIES.items()},
                         {family: len({record["pin"] for record in raw(family)})
                          for family in FAMILIES})
        self.assertEqual({family: n for family, (_, n) in
                          probe_tests.GROUP6_FAMILIES.items()},
                         {"flipflops": 3, "memories": 6, "rams": 2, "adders": 2})
        # Held to the group's own fixed size, never to the moving whole
        # table, which the next group's families grow.
        self.assertEqual(probe_tests.AFTER_GROUP6,
                         (BEFORE[0] + VERDICTS, BEFORE[1] + LAYOUTS))
        self.assertEqual(probe_tests.AFTER_GROUP6, (1341, 347))
        self.assertLessEqual(set(FAMILIES), set(probe_tests.FAMILIES))


class ReadTests(unittest.TestCase):
    """Every read of every passing record's trace, at the tick DESIGN.md
    section 4 gives it and as the arithmetic says, in every frame, and
    every stimulus in the order written out. Each scenario's steps, ticks
    and states are written out here, never read from the code, and so are
    its cells, the calculator's excepted: DESIGN.md draws no literal cell
    of its slices, so its levers and lamps are named by the rule's own
    tables, and the RAM's hand-written cells are held to the rule's."""

    def check(self, case_id: str):
        steps = STEPS[case_id]()
        family = GROUP6[owner()[case_id]]
        expected = _expected(steps)
        stimuli = _stimuli(steps)
        found = records_of(case_id)
        self.assertEqual(len(found), 8)
        for record in found:
            with self.subTest(case=case_id, frame=frame_of(record)):
                got_stimuli, reads = traced(family, record)
                self.assertEqual(got_stimuli, stimuli)
                self.assertEqual(len(reads), len(expected))
                for at, (got, want) in enumerate(zip(reads, expected)):
                    if got != (*want[:3], _canonical(want[3])):
                        self.fail(f"read {at}: the game held {got}, written out {want}")
        return expected

    def test_the_flip_flop_flips_in_the_press_tick_and_its_lamp_follows_at_2_and_6(self):
        """With its lamp: four presses; the bulb lit and powered in the
        press's own tick, the lamp dark at 1 and lit at 2, the bulb lit and
        unpowered and the lamp lit at 25; the bulb dark in the next press's
        tick, the lamp lit at 5 and dark at 6."""
        expected = self.check("t_flip_flop")
        self.assertEqual(sorted({ticks for _, ticks, _, _ in expected}), [0, 1, 2, 5, 6, 25])
        self.assertEqual(max(stimulus for stimulus, _, _, _ in expected), 4)

    def test_the_bulb_alone_flips_in_the_press_tick(self):
        expected = self.check("t_flip_flop_no_lamp")
        self.assertEqual(sorted({ticks for _, ticks, _, _ in expected}), [0, 25])

    def test_each_toggle_row_lights_its_lamps_up_to_the_cell_pressed(self):
        for count in (2, 3):
            with self.subTest(count=count):
                self.check(f"memory_array_toggle_{count}")

    def test_each_latch_holds_from_2_to_40_and_clears_at_10(self):
        """Cell 0's lamp dark at 1 and lit at 2 after its set and still lit
        at 40; lit at 9 and dark at 10 after its reset; a reset pressed
        while clear and a set pressed while set read nothing and change
        nothing (the scenario's ``Unchanged``, which a pass holds)."""
        for count in (1, 2, 3):
            with self.subTest(count=count):
                expected = self.check(f"memory_array_latch_{count}")
                first = [(stimulus, ticks) for stimulus, ticks, cell, _ in expected
                         if cell == LATCH_LAMP and stimulus in (2, 3 * count + 1)]
                self.assertEqual(first, [(2, 1), (2, 2), (2, 40), (2, 40),
                                         (3 * count + 1, 9), (3 * count + 1, 10),
                                         (3 * count + 1, 25)])

    def test_the_ram_reads_24_after_a_lever_and_40_after_the_write(self):
        """Every read 24 ticks after a lever or 40 after the write button,
        its four lamps the word the address holds: 0101, 1010, 0011 and 1100
        stored, read back at 3, 1, 0 and 2 with the data at 1001; their
        complements stored and read back; 0 stored everywhere."""
        expected = self.check("ram")
        stimuli = _stimuli(ram_steps())
        after = {(stimuli[stimulus - 1][0], ticks) for stimulus, ticks, _, _ in expected}
        self.assertEqual(after, {("use", RAM_SETTLE), ("press", RAM_WRITE)})
        self.assertEqual((Ram.SETTLE, Ram.WRITE), (RAM_SETTLE, RAM_WRITE))
        self.assertEqual((Ram.LAMPS, Ram.PORTS), (RAM_LAMPS, RAM_PORTS))
        self.assertEqual(Ram.PATTERNS, RAM_PATTERNS)
        self.assertEqual(len(expected), 4 * (8 + 4 + 8 + 4 + 8))

    def test_the_calculator_shows_every_sum_66_after_its_lever(self):
        """The five lamps dark at rest, and after each of the 256 levers of
        the Gray walk the sum the levers then stand at, read 66 ticks on:
        every sum from 0 + 0 to 15 + 15 read once, and 0 + 0 again."""
        expected = self.check("calculator")
        self.assertEqual(len(expected), 5 * 257)
        self.assertEqual({ticks for stimulus, ticks, _, _ in expected if stimulus},
                         {CALC_SETTLE})
        self.assertEqual(Calculator.SETTLE, CALC_SETTLE)
        self.assertEqual(sorted(GRAY_WALK[1:]), list(range(256)))


class TwinTests(unittest.TestCase):
    """Each twin's failures, the same in every frame and every copy, as
    DESIGN.md section 4 names them. The step a failure names is a number
    in the rule's own scenario, so the RAM's and the calculator's tests read
    that scenario to say which step it is; the cell and the state each
    failure holds are written out here."""

    def failures(self, case_id: str) -> list:
        family = GROUP6[owner()[case_id]]
        found = set()
        for record in records_of(case_id):
            judgment = judged(family, record)
            (outcome,) = judgment.outcomes
            # An ``Unchanged`` names the first cell it found moved, which is
            # the frame's own order of its box: only its step is held.
            found.add(tuple((f.step, f.cell, f.asked, f.found, f.kind)
                            if f.kind == "assertion" else (f.step, f.kind)
                            for f in outcome.failures))
        self.assertEqual(len(found), 1, case_id)
        return list(found.pop())

    def test_the_flip_flops_twin_never_lights_its_bulb(self):
        """The mount of glass carries nothing: the bulb is unlit at the
        first press's read, and at every read after it that asks it lit,
        and the lamp at every read that asks it lit -- ten in all."""
        failures = self.failures("t_flip_flop_twin")
        self.assertEqual(failures[0], ("expect #4", FLIP_BULB, "{lit: true, powered: true}",
                                       bulb(False, False), "assertion"))
        self.assertEqual(len(failures), 10)
        self.assertEqual({f[1] for f in failures}, {FLIP_BULB, FLIP_LAMP})
        self.assertEqual({f[3] for f in failures}, {bulb(False, False), lamp(False)})

    def test_the_latch_twin_stays_lit_past_its_reset(self):
        """With its reset repeater turned round the reset never reaches the
        comparator: the lamp still lit at the reset's dark read, 10 ticks on,
        and at 25, and the box not at rest at the end."""
        failures = self.failures("memory_array_latch_1_twin")
        self.assertEqual([f[:4] for f in failures[:2]],
                         [("expect #23", LATCH_LAMP, "{lit: false}", lamp(True)),
                          ("expect #25", LATCH_LAMP, "{lit: false}", lamp(True))])
        self.assertEqual(failures[2:], [("restored", "unchanged")])

    def test_the_rams_twin_shows_q2_at_the_first_held_read(self):
        """The latch at word 0, bit ``d2``, written unlocked follows its data
        lever, so the first read of address 0 with data 0101 and no write
        finds ``q2`` lit; ``q2`` is then dark where the complement and the
        recall ask it lit."""
        failures = self.failures("ram_twin")
        q2 = RAM_LAMPS["q2"]
        self.assertEqual(failures[0], ("expect #7", q2, "{lit: false}", lamp(True),
                                       "assertion"))
        self.assertEqual([(f[0], f[1], f[3]) for f in failures[1:]],
                         [("expect #83", q2, lamp(False)), ("expect #98", q2, lamp(False))])
        # The step the first names is the first held read's q2.
        (store,) = Ram(casing="minecraft:stone").scenarios()
        step = store.steps[7]
        self.assertEqual((type(step).__name__, step.at), ("Expect", q2))

    def test_the_calculators_twin_fails_at_the_first_carry_out_of_bit_1(self):
        """Slice 1's carry repeater turned round: every read before the
        walk's first sum whose two low bits carry -- 11 + 1, its eighteenth
        step -- holds, and that read's ``s2`` is dark where 12 lights it;
        168 reads fail in all, every one an assertion."""
        failures = self.failures("calculator_twin")
        first = next(k for k in range(1, len(GRAY_WALK))
                     if (GRAY_WALK[k] & 3) + (GRAY_WALK[k] >> 4 & 3) >= 4)
        self.assertEqual((first, GRAY_WALK[first] & 15, GRAY_WALK[first] >> 4), (18, 11, 1))
        # Three steps of rest and five reads, then seven a step: the lever,
        # the wait and five reads, c to s0, s2 the third.
        index = 3 + 5 + 7 * (first - 1) + 2 + 2
        (sums,) = Calculator(casing="minecraft:stone").scenarios()
        self.assertEqual((type(sums.steps[index]).__name__, sums.steps[index].at),
                         ("Expect", Calculator.LAMPS["s2"]))
        self.assertEqual(failures[0], (f"expect #{index}", Calculator.LAMPS["s2"],
                                       "{lit: true}", lamp(False), "assertion"))
        self.assertEqual(len(failures), 168)
        self.assertEqual({f[4] for f in failures}, {"assertion"})


class TilingTests(unittest.TestCase):
    """``proven.TILINGS``' two tilings of the group, and the tiling keys of
    every record of the four families."""

    def tiling(self, samples, families):
        """Hold the tiling ``samples`` share -- ``[(count, circuit), ...]``,
        count 1 first -- to the shipped table: keyed by their tiling digest,
        each count's pin a layout ``families`` pinned, each frame's placed
        digest the turned tiling the code makes, no unit holding an item."""
        digest = samples[0][1].tiling_digest()
        self.assertEqual({circuit.tiling_digest() for _, circuit in samples}, {digest})
        self.assertEqual([circuit.tiles.count for _, circuit in samples],
                         [count for count, _ in samples])
        tiling = proven.TILINGS[digest]
        self.assertEqual(tiling.counts, tuple((count, circuit.layout_digest())
                                              for count, circuit in samples))
        for (count, pin), family in zip(tiling.counts, families):
            self.assertEqual({verdict.family for verdict in proven.VERDICTS[pin]},
                             {family}, count)
        one = samples[0][1]
        self.assertEqual(tiling.placed, tuple(
            (facing, mirrored, one.turned(Frame((0, 0, 0), facing, mirrored=mirrored))
             .placed_tiling_digest()) for facing, mirrored in FRAMES))
        self.assertEqual(tiling.fillings, ())
        return digest

    def test_the_toggle_rows_tiling_is_the_flip_flops_at_1_and_the_rows_at_2_and_3(self):
        """One tiling for the toggle: the flip-flop with its lamp is the row
        at count 1, which ``flipflops`` ran, and the toggle rows of 2 and 3
        are counts 2 and 3, which ``memories`` ran; a toggle row of one is
        the flip-flop's layout, pinned once."""
        stone = "minecraft:stone"
        samples = [(1, TFlipFlop(stone, lamp=True).circuit()),
                   (2, MemoryArray(2, stone, cell="toggle").circuit()),
                   (3, MemoryArray(3, stone, cell="toggle").circuit())]
        self.assertEqual(MemoryArray(1, stone, cell="toggle").circuit().layout_digest(),
                         samples[0][1].layout_digest())
        self.tiling(samples, ("flipflops", "memories", "memories"))

    def test_the_latch_rows_tiling_is_counts_1_2_and_3(self):
        stone = "minecraft:stone"
        samples = [(count, MemoryArray(count, stone, cell="latch").circuit())
                   for count in (1, 2, 3)]
        self.tiling(samples, ("memories",) * 3)

    def test_the_table_holds_thirteen_tilings_two_of_them_the_groups(self):
        """Thirteen tilings of the families named up to this group: the
        eleven before it and its two, which no twin and no flip-flop without
        its lamp is a count of. Counted over those families by name, never
        as the whole table, so a tiling a later group vendors -- group 7's
        lift shaft and bolt -- moves nothing here."""
        stone = "minecraft:stone"
        ours = {TFlipFlop(stone).circuit().tiling_digest(),
                MemoryArray(1, stone, cell="latch").circuit().tiling_digest()}
        self.assertEqual(len(ours), 2)
        named = probe_tests.FAMILIES_BEFORE_GROUP6 | set(probe_tests.GROUP6_FAMILIES)
        upto = {digest for digest, tiling in proven.TILINGS.items()
                if {verdict.family for _, pin in tiling.counts
                    for verdict in proven.VERDICTS[pin]} <= named}
        self.assertLessEqual(ours, upto)
        self.assertEqual(len(upto), 13)
        counted = {pin for tiling in proven.TILINGS.values() for _, pin in tiling.counts}
        for case_id in sorted(TWINS | {"t_flip_flop_no_lamp", "ram", "calculator"}):
            with self.subTest(case=case_id):
                self.assertIsNone(circuits()[case_id].tiles)
                self.assertNotIn(circuits()[case_id].layout_digest(), counted)

    def test_every_tiled_record_carries_its_circuits_tiling_keys(self):
        """Every record of a tiled case carries ``tiling``,
        ``placed_tiling``, ``tiles`` and ``items`` -- its tiling digest, the
        turned circuit's at the record's frame, its count and no filling a
        unit -- and the twins', the bulb alone's, the RAM's and the
        calculator's none."""
        carried = 0
        for family in FAMILIES:
            for record in raw(family):
                with self.subTest(case=record["rule"], frame=frame_of(record)):
                    circuit = circuits()[record["rule"]]
                    if circuit.tiles is None:
                        self.assertFalse({"tiling", "placed_tiling", "tiles", "items"}
                                         & set(record))
                        continue
                    carried += 1
                    turned = circuit.turned(Frame((0, 0, 0), record["facing"],
                                                  mirrored=record["mirrored"]))
                    self.assertEqual(
                        (record["tiling"], record["placed_tiling"], record["tiles"],
                         record["items"]),
                        (circuit.tiling_digest(), turned.placed_tiling_digest(),
                         circuit.tiles.count, []))
        self.assertEqual(carried, 8 * (1 + 5))


class PlayTests(unittest.TestCase):
    """What the sixth group's runs taught the shipped play table: nothing."""

    def test_the_play_table_keeps_its_eighteen_entries_and_the_repeaters_powered(self):
        """``proven.PLAYED`` holds the eighteen entries group 5 left, besides
        those groups after this one added (``group3.PLAYED_LATER`` less the
        bulb, which is group 5's), the repeater's still ``powered`` alone --
        no scenario of the group reads a repeater's ``locked`` -- and every
        block any passing record of the four families played is in the
        table with what it played."""
        later = group3.PLAYED_LATER - {BULB}
        self.assertEqual(len(set(proven.PLAYED) - later), 18)
        self.assertEqual(set(proven.PLAYED),
                         group3.PLAYED_BEFORE | {group3.CANE} | group3.PLAYED_LATER)
        self.assertEqual(proven.PLAYED[REPEATER], frozenset({"powered"}))
        played: dict = {}
        for family in FAMILIES:
            for record in raw(family):
                for block, names in (record["played"] or {}).items():
                    played.setdefault(block, set()).update(names)
        self.assertEqual(played, {LAMP: {"lit"}, BULB: {"lit", "powered"},
                                  COMPARATOR: {"powered"}, REPEATER: {"powered"},
                                  LEVER: {"powered"}})
        for block, names in played.items():
            self.assertLessEqual(names, proven.PLAYED[block], block)


#: The memories' seeded run, as the steward's G-5 vendored it.
SEEDED_RESULT = os.path.join(_ROOT, *bm.MEMORIES_VENDOR.split("/"))

#: What a chunk stores of a block entity beside what the block entity saves
#: of itself, which is all the driver's snapshot holds of one: its id and
#: cell, and ``keepPacked`` (``tests/test_bench_machine.py``'s
#: ``_CHUNK_KEYS``).
_CHUNK_KEYS = ("id", "x", "y", "z", "keepPacked")

#: The machine each box of the run belongs to, in the order the run read
#: them: the four read at every read, then the RAM's and the calculator's
#: whole boxes, read only at ``first`` and ``last``.
SEEDED_LABELS = ("flip-flop", "latch row", "ram", "calculator", "ram", "calculator")

#: The latch row's three lamps at each of its reads, written out: each set
#: in turn, then each reset.
SEEDED_LATCH = ((1, 0, 0), (1, 1, 0), (1, 1, 1), (0, 1, 1), (0, 0, 1), (0, 0, 0))

#: The word the RAM's lamps show at each of its reads, written out from
#: the run DESIGN.md section 6 gives: 0101 stored at 0 and 1100 at 3, each
#: read before its write and after; the data moved to 1001 and both read
#: back, 1100 at 3 and 0101 at 0; then 0 stored at 0 and at 3, each read
#: before and after, and the address returned to 0.
SEEDED_RAM = (0b0000, 0b0101, 0b0000, 0b1100, 0b1100, 0b0101, 0b0101, 0b0000,
              0b1100, 0b0000, 0b0000)

#: The sums the calculator's run sets, ``(a, b)``, each lever moved alone.
SEEDED_SUMS = ((7, 9), (15, 15), (0, 0))


def _seeded_words() -> list:
    """``[(a, b), ...]`` the calculator's levers stand at at each of its
    reads: for each of :data:`SEEDED_SUMS`, each lever that differs moved
    alone, ``a0`` to ``a3`` then ``b0`` to ``b3``, a read after each."""
    word, found = 0, []
    for a, b in SEEDED_SUMS:
        after = a | b << 4
        for k in range(8):
            if (word ^ after) >> k & 1:
                word ^= 1 << k
                found.append((word & 15, word >> 4))
    return found


class SeededTests(unittest.TestCase):
    """The memories' seeded run the game made, judged again. The world
    ``bm.memories_world`` makes -- a copy of the 26.4 fixture into which
    ``Builder.machine`` wrote the flip-flop, a latch row of three, the RAM
    and the calculator, each its catalog sample, at the default
    ``proof=``, ``finish()`` run -- was seeded into the game's test
    server by the command ``--make-memories`` printed and worked in place:
    the flip-flop pressed twice, the latch row set and reset, the RAM
    written at 0 and 3, read back and cleared, the calculator moved a lever
    at a time to 7 + 9, 15 + 15 and 0 + 0. The result, less its timings, is
    ``fixtures/machines/seeded/memories.json``.

    The oracle is that file alone: wherever it is not there every test here
    is red, by name, naming the command that makes it. The world is made
    again here under the shipped tables, and the run's arguments are those
    ``bm.memories_command`` prints for it, read by the bench's own readers:
    so the first read is held byte for byte to what the writer stores now,
    and every lamp and bulb to what the game did then."""

    @classmethod
    def setUpClass(cls):
        cls.text = None
        if os.path.exists(SEEDED_RESULT):
            with open(SEEDED_RESULT, encoding="utf-8") as handle:
                cls.text = handle.read()
        cls.directory = tempfile.mkdtemp(prefix="group6-memories-seeded-")
        cls.addClassCleanup(shutil.rmtree, cls.directory, ignore_errors=True)
        cls.given = bm.memories_world(cls.directory)
        cls.save = MinecraftSave.load(cls.directory)
        parser = bm._parser()
        command = bm.memories_command(cls.directory, cls.given)
        cls.args = parser.parse_args(shlex.split(command)[2:])
        cls.then = bm._then(cls.args.then, parser)
        cls.names = bm.read_names(cls.then)
        cls.boxes = [bm._box(box[:3], box[3:]) for box in cls.args.box]
        cls.ends = [bm._box(box[:3], box[3:]) for box in cls.args.box_ends]
        cls.expects = bm._expects(cls.args.expect, cls.names, parser)
        cls.same = bm._sames(cls.args.same, cls.names, parser)
        cls.buttons = {cell: cls.given[label]["placed"].world_cells()[cell]
                       for label, _ in bm.MEMORIES_AT
                       for cell in cls.given[label]["cells"].get("buttons", ())}

    def setUp(self):
        if self.text is None:
            self.fail(f"{bm.MEMORIES_VENDOR} is not there: the memories' seeded run has "
                      f"not been vendored (python tools/bench_machine.py --make-memories "
                      f"DIR, then the --seeded command it prints)")
        self.result = json.loads(self.text)

    def cells(self, word: str, index: int) -> dict:
        return bm._snapshot_cells(self.result["snapshots"][f"{word}_{index}"])

    def held(self, label: str, word: str, cell) -> BlockState:
        index = SEEDED_LABELS.index(label)
        return BlockState.parse(self.cells(word, index)[cell])

    def test_the_vendored_result_is_the_seeded_run_the_command_names(self):
        """The result is what the bench vendors of the seeded run of the
        printed command: its id and dimension, no timing kept; each event
        the step the bench handed the driver, in order -- each box's chunks
        forced, the player stood, each press a lever stood in its button's
        place, pulled on and off and the button put back, each use a lever
        pulled -- and a snapshot of each box at each read, the four small
        boxes at every read and the RAM's and the calculator's whole boxes
        only at ``first`` and ``last``, with no entity in any."""
        self.assertEqual((self.result["id"], self.result["dimension"]),
                         (bm.SEEDED_ID, OVERWORLD))
        self.assertEqual(bm.seeded_record(self.result), self.result)
        self.assertEqual(self.boxes, [self.given[label]["read"]
                                      for label, _ in bm.MEMORIES_AT])
        self.assertEqual(self.ends, [self.given[label]["box"]
                                     for label in bm.MEMORIES_ENDS])
        self.assertEqual(len(self.names), 2 + 2 + 6 + 11 + 16)
        self.assertEqual((self.names[0], self.names[-1]), ("first", "last"))
        steps = [step for step in bm.seeded_steps(self.boxes, then=self.then,
                                                  wait=self.args.wait, ends=self.ends,
                                                  buttons=self.buttons)
                 if step["op"] not in ("snapshot_abs", "wait")]
        events = self.result["events"]
        self.assertEqual([event["op"] for event in events], [step["op"] for step in steps])
        for order, (event, step) in enumerate(zip(events, steps)):
            with self.subTest(event=order, op=event["op"]):
                for key in sorted(set(event) & set(step)):
                    self.assertEqual(event[key], step[key], key)
        places = [(tuple(event["at"]), BlockState.parse(event["state"]).name)
                  for event in events if event["op"] == "place_abs"]
        self.assertEqual(len(places), 2 * (2 + 6 + 4))
        self.assertEqual({name for _, name in places},
                         {"minecraft:lever", "minecraft:stone_button"})
        reads = [event for event in events if event["op"] == "entities_abs"]
        self.assertEqual(len(reads), len(self.names) * len(self.boxes) + 2 * len(self.ends))
        self.assertTrue(all(event["entities"] == [] for event in reads))
        self.assertEqual(sorted(self.result["snapshots"]), sorted(
            [f"{word}_{index}" for word in self.names for index in range(len(self.boxes))]
            + [f"{word}_{len(self.boxes) + k}" for word in ("first", "last")
               for k in range(len(self.ends))]))
        for name, shot in self.result["snapshots"].items():
            word, index = name.rsplit("_", 1)
            low, high = (self.boxes + self.ends)[int(index)]
            self.assertEqual((shot["from"], shot["to"]), (list(low), list(high)), name)

    def test_seeded_faults_finds_nothing_again_and_finds_what_is_asked_otherwise(self):
        """The judge the run was held by finds nothing in the game's result
        over the world made again. Asked otherwise, it finds what the game
        held, in this code's words: the flip-flop's lamp dark after the
        first press, where the game held it lit."""
        asked = {"dimension": OVERWORLD, "then": self.then, "expects": self.expects,
                 "same": self.same, "ends": self.ends}
        self.assertEqual(bm.seeded_faults(self.result, self.save, self.boxes, **asked), [])
        cell = self.given["flip-flop"]["cells"]["lamp"]
        dark = BlockState.parse(lamp(False))
        held = self.held("flip-flop", "flip_1", cell)
        self.assertEqual(bm.seeded_faults(self.result, self.save, self.boxes,
                                          **{**asked, "expects": [("flip_1", cell, dark)]}),
                         [f"{cell}: --expect asked {dark} in the read flip_1, and the game "
                          f"held {held} there"])

    def test_the_first_read_is_byte_for_byte_what_the_writer_stored(self):
        """Before any use, the game held every box it read as the writer
        stored it, byte for byte: every cell's state the game's own text of
        the state stored there, and that state the one the circuit settled,
        air where it writes none; every block entity stored, less the keys a
        chunk adds, the game's text of it, and every one the placed
        circuit declares in the box -- the comparators of the flip-flop, the
        latch row and the calculator, each at ``OutputSignal`` 0, the RAM
        holding none."""
        compared = {"cells": 0, "block entities": 0}
        declared = 0
        dim = self.save.dimension(OVERWORLD)
        for index, label in enumerate(SEEDED_LABELS):
            placed = self.given[label]["placed"]
            written = placed.world_cells()
            shot = self.result["snapshots"][f"first_{index}"]
            low, high = tuple(shot["from"]), tuple(shot["to"])
            with self.subTest(machine=label, box=index):
                for cell, text in self.cells("first", index).items():
                    stored = self.save.get_block(*cell, dimension=OVERWORLD)
                    self.assertEqual(str(stored.canonical()), text, cell)
                    want = written.get(cell, BlockState.parse("minecraft:air"))
                    self.assertEqual(stored.canonical(), want.canonical(), cell)
                    compared["cells"] += 1
                stored = {}
                for chunk in bm._chunks(low, high):
                    found, unplaced = bm._stored_block_entities(dim, chunk, low, high)
                    self.assertEqual(unplaced, [])
                    stored.update(found)
                inside = {cell for cell in placed.world_block_entities()
                          if all(low[k] <= cell[k] <= high[k] for k in range(3))}
                self.assertEqual(set(stored), inside)
                declared += len(inside)
                texts = shot["block_entities"]
                self.assertEqual(sorted(texts), sorted(
                    ",".join(str(c) for c in cell) for cell in stored))
                for cell, tag in sorted(stored.items()):
                    self.assertEqual(self.save.get_block(*cell, dimension=OVERWORLD).name,
                                     COMPARATOR, cell)
                    self.assertEqual(int(tag["OutputSignal"]), 0, cell)
                    self.assertEqual(to_snbt(TagCompound(
                        (key, value) for key, value in tag.items()
                        if key not in _CHUNK_KEYS)), texts[",".join(str(c) for c in cell)],
                        cell)
                    compared["block entities"] += 1
        whole = {label: len(self.given[label]["placed"].world_block_entities())
                 for label in ("flip-flop", "latch row", "ram", "calculator")}
        self.assertEqual((whole["flip-flop"], whole["latch row"], whole["ram"]), (1, 3, 0))
        self.assertGreater(whole["calculator"], 0)
        self.assertEqual(compared, {
            "cells": sum(len(self.result["snapshots"][f"first_{index}"]["cells"])
                         for index in range(len(SEEDED_LABELS))),
            "block entities": declared})
        self.assertGreaterEqual(declared, sum(whole.values()))

    def test_the_flip_flop_and_the_latch_row_hold_what_they_were_set_to(self):
        """The flip-flop's bulb lit and unpowered with its lamp lit after the
        first press, and dark, its lamp dark, after the second; the latch
        row's lamps at each read as :data:`SEEDED_LATCH` writes them out."""
        flip = self.given["flip-flop"]["cells"]
        self.assertEqual([(str(self.held("flip-flop", word, flip["bulb"]).canonical()),
                           str(self.held("flip-flop", word, flip["lamp"]).canonical()))
                          for word in ("first", "flip_1", "flip_2", "last")],
                         [(_canonical(bulb(lit, False)), _canonical(lamp(lit)))
                          for lit in (False, True, False, False)])
        lamps = self.given["latch row"]["cells"]["lamps"]
        for count, lit in enumerate(SEEDED_LATCH, 1):
            with self.subTest(read=f"latch_{count}"):
                self.assertEqual(
                    [self.held("latch row", f"latch_{count}", cell).properties["lit"]
                     for cell in lamps],
                    ["true" if on else "false" for on in lit])

    def test_the_ram_shows_the_words_it_was_given(self):
        """At each of its reads the RAM's lamps ``q3`` to ``q0`` show the
        word :data:`SEEDED_RAM` writes out, every lamp dark at ``first`` and
        ``last``."""
        lamps = self.given["ram"]["cells"]["lamps"]
        words = [("first", 0)] + [(f"ram_{count}", word)
                                  for count, word in enumerate(SEEDED_RAM, 1)] + [("last", 0)]
        for name, word in words:
            with self.subTest(read=name):
                self.assertEqual(
                    [self.held("ram", name, cell).properties["lit"] for cell in lamps],
                    ["true" if word >> i & 1 else "false" for i in range(4)])

    def test_the_calculator_shows_each_sum_its_levers_stand_at(self):
        """At each of its reads the calculator's lamps ``s0`` to ``s3`` and
        ``c`` show the sum the levers stand at, 7 + 9 = 16 and 15 + 15 = 30
        among them, and every lamp dark at ``first`` and ``last``."""
        lamps = self.given["calculator"]["cells"]["lamps"]
        sums = _seeded_words()
        self.assertEqual(len(sums), 16)
        self.assertEqual((sums[4], sums[7], sums[-1]), SEEDED_SUMS)
        for name, (a, b) in [("first", (0, 0))] + [
                (f"calc_{count}", pair) for count, pair in enumerate(sums, 1)] + [
                ("last", (0, 0))]:
            with self.subTest(read=name, sum=(a, b)):
                self.assertEqual(
                    [self.held("calculator", name, cell).properties["lit"] for cell in lamps],
                    ["true" if (a + b) >> k & 1 else "false" for k in range(5)])


if __name__ == "__main__":
    unittest.main()
