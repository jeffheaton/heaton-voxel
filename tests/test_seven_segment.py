"""Tests for craft.build.machines.displays: ``SevenSegment``, the core set's
display, and its twin.

One digit: four floor levers d, c, b, a (8, 4, 2, 1) and seven lamps flat on
the floor, driven by section 4.2's network of twenty torches -- four
inverters, nine terms, seven outputs. Every part is one the static signal
model judges, so the truth table is held here with no game. What the rule
must show is written out literally here -- the netlist, the table, the Gray
path, the nets -- never read back from the code under test, and the layout's
longest lever-to-lamp path is walked over the settled circuit by a walker of
this file's own.

* ``NetlistTests`` hold the netlist as boolean logic to the declared table
  at all sixteen codes, and the nets to what each lever alone changes.
* ``LayoutTests`` hold the literal table: its parts and their counts, the
  lamps in the 3 by 5 pattern with the top away from the player, the
  levers in a row two apart with their stands, the box.
* ``SettleTests`` hold the circuit alone to the table: for each code,
  ``redstone.settle`` with those levers thrown gives the seven lamps as
  ``TABLE`` says, no ``Unknown`` and nothing unjudged; ``rest_state`` finds
  the circuit as written a fixed point; ``unreached`` over the four nets is
  empty, and names ``g`` on the nets ``b``, ``c`` and ``d`` for the twin;
  ``motion_check`` and the water check have nothing to say.
* ``ScenarioTests`` hold ``count`` step for step: its seventeen reads equal
  ``TABLE`` at rest and along the Gray path, every lever ``Use`` the one the
  step flips, ``SETTLE`` the rule's figure for the layout, and the cases
  compiling through ``probe_machines.compile_circuit_cases``.
* ``WriteTests`` write it at ``proof="static"`` on the stone scene in all
  eight frames, the walk reaching every lever from the doorstep and back,
  and refuse the twin as unreached.
* ``ValueTests`` hold its casing refusals and its value semantics.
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
from heaton_voxel.craft.build.machines import displays, proven  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import HAND  # noqa: E402
from heaton_voxel.craft.build.machines.displays import SevenSegment  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    Expect, Snapshot, Unchanged, Use, Wait, Wake)
from heaton_voxel.craft.build.machines.standing import motion_check  # noqa: E402
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.style import FROM_PALETTE, Material, Mix  # noqa: E402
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

STONE = "minecraft:stone"
GLASS = "minecraft:glass"
DATA_VERSION = 5023

#: The eight frames, turn by turn, unmirrored then mirrored.
FRAMES = tuple((facing, mirrored) for mirrored in (False, True)
               for facing in ("south", "west", "north", "east"))

#: Section 4.2's netlist, written out again here.
TERMS = {"P1": ("D", "C", "B", "A'"), "P2": ("C'", "B", "A"),
         "P3": ("C'", "B", "A'"), "P4": ("C'", "B'", "A"),
         "P5": ("C", "B'", "A"), "P6": ("C'", "B'", "A'"),
         "P8": ("C'", "B"), "P9": ("C", "B'"), "P10": ("D", "C", "B")}
OUTPUTS = {"a": ("P1", "P2"), "b": ("P3", "P4"), "c": ("P5",),
           "d": ("P1", "P2", "P6"), "e": ("A", "P8"), "f": ("P1", "P9", "P6"),
           "g": ("P10", "P6")}

#: The declared table: 0 to 9 the digits, 10 to 15 as 2 to 7.
DIGITS = {0: "abcdef", 1: "bc", 2: "abdeg", 3: "abcdg", 4: "bcfg",
          5: "acdfg", 6: "acdefg", 7: "abc", 8: "abcdefg", 9: "abcdfg"}
TABLE = {code: DIGITS[code if code < 10 else code - 8] for code in range(16)}

#: The cyclic Gray path of the scenario.
GRAY = (0, 1, 3, 2, 6, 7, 5, 4, 12, 13, 15, 14, 10, 11, 9, 8, 0)

#: Each lever's value, and the lamps it alone changes from code 0.
VALUES = {"d": 8, "c": 4, "b": 2, "a": 1}
NETS = {"a": "adef", "b": "cfg", "c": "adeg", "d": "g"}

#: Where the lamps lie: the 3 by 5 pattern, top (a) away from the player.
PATTERN = {"a": (1, 0), "f": (0, 1), "b": (2, 1), "g": (1, 2), "e": (0, 3),
           "c": (2, 3), "d": (1, 4)}

#: Where the samples stand in the scene: lever d on this floor block.
AT = (16, FLOOR, 16)

#: What the writer says it never judges of a control.
ASPECT = ("what a control powers inside the machine beyond its declared "
          "nets: not judged until phase 4 (the surroundings rule judges the "
          "world beside it)")


def logic(code: int) -> dict:
    s = {}
    for bit, rail in enumerate("ABCD"):
        s[rail] = bool(code >> bit & 1)
        s[rail + "'"] = not s[rail]
    for term, reads in TERMS.items():
        s[term] = not any(s[x] for x in reads)
    for seg, reads in OUTPUTS.items():
        s[seg] = not any(s[x] for x in reads)
    return s


def lit(code: int) -> str:
    s = logic(code)
    return "".join(seg for seg in "abcdefg" if s[seg])


# -- an independent walker of the longest lever-to-lamp path ------------

_SIDES = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0),
          "west": (-1, 0, 0)}
_OPP = {"north": "south", "south": "north", "east": "west", "west": "east"}
_N6 = ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (0, 1, 0), (0, -1, 0))


def _add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def longest_path(blocks) -> int:
    """The most game ticks from a lever to a lamp over the settled
    ``blocks``, 2 a torch and 2 a repeater: power followed from each lever,
    torch and repeater through the dust (as the game's wire joins it), into
    each block a dust lies on or points into, and from a powered block into
    the torches on it, the repeaters reading it and the lamps beside it --
    and from a block a torch, a lever or a repeater powers strongly into
    the dust beside it."""
    kind = {cell: state.name.split(":")[1] for cell, state in blocks.items()}
    plain = ("redstone_wire", "redstone_torch", "redstone_wall_torch",
             "repeater", "lever", "redstone_lamp")

    def dust(c):
        return kind.get(c) == "redstone_wire"

    def block(c):
        return c in kind and kind[c] not in plain

    def support(c):
        if kind[c] == "redstone_torch":
            return _add(c, (0, -1, 0))
        return _add(c, _SIDES[_OPP[blocks[c].properties["facing"]]])

    def reads(r, b):
        return _add(r, _SIDES[blocks[r].properties["facing"]]) == b

    def links(c):
        found = []
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            for dy in (0, 1, -1):
                q = (c[0] + dx, c[1] + dy, c[2] + dz)
                if not dust(q):
                    continue
                if dy and block(_add(c if dy > 0 else q, (0, 1, 0))):
                    continue
                found.append(q)
        return found

    def feeds(e):
        todo, found, seen = [], set(), set()
        k = kind[e]
        if k == "lever":
            todo += [("dust", _add(e, d)) for d in _N6]
            todo.append(("strong", _add(e, (0, -1, 0))))
        elif k == "repeater":
            todo.append(("strong", _add(e, _SIDES[_OPP[blocks[e].properties[
                "facing"]]])))
            todo.append(("dust", _add(e, _SIDES[_OPP[blocks[e].properties[
                "facing"]]])))
        else:
            todo.append(("strong", _add(e, (0, 1, 0))))
            for d in _N6:
                q = _add(e, d)
                if q == support(e) or (k == "redstone_torch"
                                       and d == (0, -1, 0)):
                    continue
                todo.append(("dust", q))
                if kind.get(q) == "redstone_lamp":
                    found.add(q)
        while todo:
            how, c = todo.pop()
            if (how, c) in seen:
                continue
            seen.add((how, c))
            if how == "dust":
                if not dust(c):
                    continue
                todo += [("dust", q) for q in links(c)]
                out = [_add(c, (0, -1, 0))] + [
                    _add(c, d) for side, d in _SIDES.items()
                    if blocks[c].properties.get(side, "none") != "none"]
                for b in out:
                    if block(b):
                        todo.append(("weak", b))
                    elif kind.get(b) == "repeater" and reads(b, c):
                        found.add(b)
                    elif kind.get(b) == "redstone_lamp":
                        found.add(b)
                continue
            if kind.get(c) == "redstone_lamp":
                found.add(c)
                continue
            if not block(c):
                continue
            above = _add(c, (0, 1, 0))
            if kind.get(above) == "redstone_torch":
                found.add(above)
            for d in _N6:
                q = _add(c, d)
                if kind.get(q) == "redstone_wall_torch" and support(q) == c:
                    found.add(q)
                if kind.get(q) == "repeater" and reads(q, c):
                    found.add(q)
                if kind.get(q) == "redstone_lamp":
                    found.add(q)
                if how == "strong" and dust(q):
                    todo.append(("dust", q))
        found.discard(e)
        return found

    memo = {}

    def depth(e, path=()):
        if kind[e] == "redstone_lamp":
            return 0
        if e in memo:
            return memo[e]
        if e in path:
            raise AssertionError(f"a loop through {e}")
        best = -1
        for f in feeds(e):
            best = max(best, depth(f, path + (e,)))
        memo[e] = -1 if best < 0 else best + (0 if kind[e] == "lever" else 2)
        return memo[e]

    return max(depth(c) for c, k in kind.items() if k == "lever")


def frames(origin=AT) -> list:
    return [Frame(origin, facing, mirrored=mirrored)
            for facing, mirrored in FRAMES]


def findings(circuit):
    placed = circuit.at(0, FLOOR, 0)
    view = PlanView.of(placed.world_cells())
    nets = [(net.name, net.sources, net.sinks) for net in placed.world_nets()]
    found = redstone.unreached(view, nets, cells=list(placed.world_cells()))
    return placed, view, found


class NetlistTests(unittest.TestCase):

    def test_the_netlist_shows_the_declared_table_at_every_code(self):
        for code in range(16):
            with self.subTest(code=code):
                self.assertEqual(lit(code), TABLE[code])

    def test_the_rule_declares_the_same_table_netlist_and_path(self):
        self.assertEqual(dict(SevenSegment.TABLE), TABLE)
        self.assertEqual(SevenSegment.GRAY, GRAY)
        self.assertEqual({k: tuple(v) for k, v in displays.TERMS.items()},
                         TERMS)
        self.assertEqual({k: tuple(v) for k, v in displays.OUTPUTS.items()},
                         OUTPUTS)
        for code in range(16):
            self.assertEqual(displays.signals(code), logic(code))

    def test_each_net_is_what_its_lever_alone_changes(self):
        rest = lit(0)
        for lever, value in VALUES.items():
            with self.subTest(lever=lever):
                alone = lit(value)
                changed = "".join(s for s in "abcdefg"
                                  if (s in rest) != (s in alone))
                self.assertEqual(changed, NETS[lever])
                self.assertEqual(displays.NETS[lever], NETS[lever])

    def test_the_gray_path_flips_one_lever_a_step_and_comes_home(self):
        self.assertEqual(sorted(GRAY[:-1]), list(range(16)))
        for before, after in zip(GRAY, GRAY[1:]):
            self.assertIn(before ^ after, VALUES.values())

    def test_a_code_that_is_no_whole_number_from_0_to_15_is_refused(self):
        for bad in (-1, 16, True, 1.0, "3"):
            with self.subTest(code=bad), self.assertRaises(NBTError):
                displays.signals(bad)


class LayoutTests(unittest.TestCase):

    def setUp(self):
        self.cells = displays.CELLS

    def kinds(self, what):
        return {c: k for c, k in self.cells.items() if k[0] == what}

    def test_its_parts_are_blocks_dust_torches_levers_lamps_repeaters(self):
        names = {state.name for state in SevenSegment().circuit().blocks
                 .values()}
        self.assertEqual(names, {
            STONE, "minecraft:redstone_wire", "minecraft:redstone_torch",
            "minecraft:redstone_wall_torch", "minecraft:lever",
            "minecraft:redstone_lamp", "minecraft:repeater"})

    def test_twenty_torches_four_inverters_nine_terms_seven_outputs(self):
        torches = self.kinds("torch")
        self.assertEqual(len(torches), 20)
        self.assertEqual(sorted(k[2] for k in torches.values()),
                         sorted(["A'", "B'", "C'", "D'"] + list(TERMS)
                                + list(OUTPUTS)))

    def test_every_repeater_is_at_delay_one_and_carries_a_signal(self):
        for cell, state in SevenSegment().circuit().blocks.items():
            if state.name == "minecraft:repeater":
                self.assertEqual(state.properties["delay"], "1", cell)
        for kind in self.kinds("repeater").values():
            self.assertIn(kind[2], logic(0))

    def test_the_lamps_lie_in_the_pattern_top_away_from_the_player(self):
        lamps = SevenSegment.LAMPS
        x0 = min(c[0] for c in lamps.values())
        z0 = min(c[2] for c in lamps.values())
        for seg, (dx, dz) in PATTERN.items():
            self.assertEqual(lamps[seg], (x0 + dx, 0, z0 + dz), seg)
        # the player is out of it, +z: a is the far row, d the near one
        self.assertLess(lamps["a"][2], lamps["d"][2])
        # f, the upper left, is west of b as the player faces north
        self.assertLess(lamps["f"][0], lamps["b"][0])

    def test_the_levers_stand_in_a_row_two_apart_d_to_a_west_to_east(self):
        levers = SevenSegment.LEVERS
        self.assertEqual([levers[n] for n in "dcba"],
                         [(0, 0, 0), (2, 0, 0), (4, 0, 0), (6, 0, 0)])
        for name, cell in levers.items():
            self.assertEqual(self.cells[cell], ("lever", name))
            self.assertEqual(self.cells[(cell[0], -1, cell[2])], ("block",))
            self.assertEqual(SevenSegment.STANDS[name], (cell[0], -1, 1))
        self.assertEqual(SevenSegment.DOORSTEP, (3, -1, 2))
        self.assertEqual(SevenSegment().doorstep, (3, -1, 2))

    def test_the_display_is_beside_the_levers_on_the_floor(self):
        lamps = SevenSegment.LAMPS.values()
        self.assertTrue(all(c[1] == 0 for c in lamps))
        self.assertTrue(all(c[0] < 0 for c in lamps))
        self.assertEqual(max(c[2] for c in lamps), 0)

    def test_nothing_stands_on_the_stands_or_the_doorstep(self):
        for cell in list(SevenSegment.STANDS.values()) + [
                SevenSegment.DOORSTEP]:
            for up in (-1, 0, 1, 2):
                self.assertNotIn((cell[0], up, cell[2]), self.cells)

    def test_its_box_and_parts(self):
        circuit = SevenSegment().circuit()
        cells = list(circuit.blocks)
        span = [max(c[i] for c in cells) - min(c[i] for c in cells) + 1
                for i in range(3)]
        self.assertEqual(span, [29, 8, 22])
        self.assertEqual(len(cells), 1165)
        self.assertEqual(min(c[1] for c in cells), -1)

    def test_its_ports_and_nets(self):
        circuit = SevenSegment().circuit()
        self.assertEqual(
            [(p.name, p.cell, p.face, p.kind, p.stand)
             for p in circuit.ports.values()],
            [(n, SevenSegment.LEVERS[n], "south", HAND,
              SevenSegment.STANDS[n]) for n in sorted("dcba")])
        self.assertEqual(
            [(n.name, n.sources, sorted(n.sinks)) for n in circuit.nets],
            [(lever, (SevenSegment.LEVERS[lever],),
              sorted(SevenSegment.LAMPS[s] for s in NETS[lever]))
             for lever in "abcd"])

    def test_every_casing_cell_is_marked_line_and_the_twin_block_glass(self):
        made = SevenSegment()
        for circuit, twin in ((made.circuit(), False), (made.twin(), True)):
            for part in circuit.parts:
                if part.kind != "block":
                    continue
                ((cell, state),) = part.cells.items()
                with self.subTest(twin=twin, cell=cell):
                    if twin and cell == SevenSegment.TWIN_BLOCK:
                        self.assertEqual(state.name, GLASS)
                        self.assertIsNone(part.role)
                    else:
                        self.assertEqual(part.role, "line")

    def test_the_twin_differs_in_g_alone(self):
        made = SevenSegment()
        rule, twin = made.circuit().blocks, made.twin().blocks
        self.assertEqual(set(rule), set(twin))
        differ = {c for c in rule if rule[c] != twin[c]}
        g_torch = next(c for c, k in displays.CELLS.items()
                       if k[0] == "torch" and k[2] == "g")
        self.assertIn(SevenSegment.TWIN_BLOCK, differ)
        self.assertIn(g_torch, differ)
        self.assertIn(SevenSegment.LAMPS["g"], differ)
        self.assertEqual(twin[SevenSegment.TWIN_BLOCK].name, GLASS)
        self.assertEqual(twin[g_torch].properties["lit"], "true")
        self.assertEqual(rule[g_torch].properties["lit"], "false")
        # the rest of the difference is g's own line, powered in the twin
        for cell in differ - {SevenSegment.TWIN_BLOCK, g_torch,
                              SevenSegment.LAMPS["g"]}:
            self.assertEqual(rule[cell].name, "minecraft:redstone_wire", cell)


class SettleTests(unittest.TestCase):
    """The circuit alone, unplaced, as the static signal model reads it."""

    @classmethod
    def setUpClass(cls):
        cls.made = SevenSegment()
        cls.blocks = cls.made.circuit().blocks
        cls.view = PlanView.of(cls.blocks)
        cls.cells = list(cls.blocks)

    def test_each_code_settles_to_the_table(self):
        for code in range(16):
            forced = {}
            for lever, value in VALUES.items():
                if code & value:
                    cell = SevenSegment.LEVERS[lever]
                    forced[cell] = redstone.worked(self.view.state(cell))
            with self.subTest(code=code):
                settled = redstone.settle(self.view, self.cells,
                                          forced=forced)
                self.assertEqual(settled.unjudged, ())
                unknown = [c for c, s in settled.states.items()
                           if isinstance(s, redstone.Unknown)]
                self.assertEqual(unknown, [])
                shown = "".join(
                    seg for seg in "abcdefg"
                    if settled.states[SevenSegment.LAMPS[seg]]
                    .properties["lit"] == "true")
                self.assertEqual(shown, TABLE[code])

    def test_the_circuit_as_written_is_a_fixed_point(self):
        rest = redstone.rest_state(self.view, self.cells)
        self.assertEqual(rest.faults, ())
        self.assertEqual(rest.unjudged, ())
        self.assertEqual(rest.jammed, ())

    def test_it_shows_zero_at_rest(self):
        shown = "".join(seg for seg in "abcdefg"
                        if self.blocks[SevenSegment.LAMPS[seg]]
                        .properties["lit"] == "true")
        self.assertEqual(shown, TABLE[0])

    def test_every_torch_rests_as_the_netlist_says_at_code_zero(self):
        rest = logic(0)
        for cell, kind in displays.CELLS.items():
            if kind[0] == "torch":
                self.assertEqual(self.blocks[cell].properties["lit"],
                                 "true" if rest[kind[2]] else "false", cell)

    def test_its_four_nets_are_reached(self):
        _, _, found = findings(self.made.circuit())
        self.assertEqual(found, [])

    def test_the_twin_leaves_g_unreached_on_b_c_and_d(self):
        placed, _, found = findings(self.made.twin())
        g = placed.world_cell(SevenSegment.LAMPS["g"])
        self.assertEqual([(f.kind, f.net, f.cell) for f in found],
                         [("unreached", net, g) for net in "bcd"])

    def test_the_twin_is_at_rest_and_shows_g_lit_at_code_zero(self):
        """The twin wakes with no change, so the game's first fault is the
        read of ``g`` at rest, not the ``Unchanged`` before it."""
        blocks = self.made.twin().blocks
        view = PlanView.of(blocks)
        rest = redstone.rest_state(view, list(blocks))
        self.assertEqual(rest.faults, ())
        self.assertEqual(rest.unjudged, ())
        self.assertEqual(rest.jammed, ())
        shown = "".join(seg for seg in "abcdefg"
                        if blocks[SevenSegment.LAMPS[seg]]
                        .properties["lit"] == "true")
        self.assertEqual(shown, "".join(sorted(TABLE[0] + "g")))

    def test_motion_and_water_have_nothing_to_say(self):
        placed = self.made.circuit().at(0, FLOOR, 0)
        self.assertEqual(motion_check(placed).faults, ())
        self.assertFalse(any("water" in s.name or "lava" in s.name
                             for s in self.blocks.values()))

    def test_the_longest_path_is_the_rules_figure(self):
        self.assertEqual(longest_path(self.blocks), SevenSegment.LONGEST)
        self.assertEqual(SevenSegment.SETTLE,
                         max(20, SevenSegment.LONGEST + 2 + 4))


class ScenarioTests(unittest.TestCase):

    def setUp(self):
        self.made = SevenSegment()
        (self.count,) = self.made.scenarios()

    def test_its_one_scenario_is_count_step_for_step(self):
        steps = self.count.steps
        self.assertEqual(self.count.name, "count")
        self.assertEqual(steps[:3], (Snapshot("rest"), Wake(),
                                     Unchanged("rest")))
        self.assertEqual(steps[-1], Unchanged("rest", name="restored"))
        self.assertEqual(len(steps), 3 + 7 + 16 * 9 + 1)
        at = 3 + 7
        for before, after in zip(GRAY, GRAY[1:]):
            lever = next(n for n, v in VALUES.items() if v == before ^ after)
            self.assertEqual(steps[at], Use(SevenSegment.LEVERS[lever]))
            self.assertEqual(steps[at + 1], Wait(SevenSegment.SETTLE))
            at += 9

    def test_its_seventeen_reads_equal_the_table(self):
        groups, current = [], []
        for step in self.count.steps:
            if isinstance(step, Expect):
                current.append(step)
            elif current:
                groups.append(current)
                current = []
        self.assertEqual(len(groups), 17)
        for code, group in zip(GRAY, groups):
            with self.subTest(code=code):
                self.assertEqual(
                    sorted(group, key=lambda e: repr(e)),
                    sorted((Expect(SevenSegment.LAMPS[seg], {
                        "lit": "true" if seg in TABLE[code] else "false"})
                        for seg in "abcdefg"), key=lambda e: repr(e)))

    def test_settle_is_at_least_twenty(self):
        self.assertGreaterEqual(SevenSegment.SETTLE, 20)

    def test_its_cases_are_the_digit_to_pass_and_the_twin_to_fail(self):
        cases = self.made.cases()
        self.assertEqual([(c[0], c[3]) for c in cases],
                         [("seven_segment", "pass"),
                          ("seven_segment_twin", "fail")])
        self.assertIs(cases[0][1], self.made.circuit())
        self.assertIs(cases[1][1], self.made.twin())
        self.assertEqual(cases[0][2], (self.count,))

    def test_its_cases_compile_through_the_probe(self):
        for case_id, made, scenarios, expect in self.made.cases():
            compiled = pm.compile_circuit_cases(
                case_id, "displays", made, scenarios, expect=expect,
                data_version=DATA_VERSION)
            with self.subTest(case=case_id):
                self.assertEqual(len(compiled), 8)
                self.assertEqual({case.rule for case in compiled}, {case_id})
                self.assertEqual({case.pin for case in compiled},
                                 {made.layout_digest()})
                self.assertTrue(all(case.positional for case in compiled))


class WriteTests(MachineSceneCase):
    """``Builder.machine`` over the digit, the shipped verdict, play and
    class tables patched empty: written at ``proof="static"`` in every
    frame, and the twin refused."""

    def setUp(self):
        super().setUp()
        for name in ("VERDICTS", "PLAYED", "CLASSES"):
            patcher = mock.patch.object(proven, name, {}, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_it_is_written_at_static_in_all_eight_frames(self):
        """Written in every frame, held to itself at rest, and walked from
        the doorstep to every lever's stand and back; ``finish()``, which
        checks every machine of the session again, is asked of the first
        frame alone, since the same rest is held by ``verify(at_rest=True)``
        in each, and a write here costs about 0.7 s and a finish 0.3 s."""
        made = SevenSegment()
        mixin = sys.modules["heaton_voxel.craft.build.machines.mixin"]
        real = mixin.reachable
        for n, frame in enumerate(frames()):
            with self.subTest(frame=frame):
                _, save = self.scene()
                placed = made.turned(frame)
                b = Builder(save)
                walked = []

                def recorded(*args, **kwargs):
                    found = real(*args, **kwargs)
                    walked.append(found)
                    return found

                with mock.patch.object(mixin, "reachable", recorded):
                    result = b.machine(
                        placed, proof="static", dig=True,
                        doorstep=placed.world_cell(made.DOORSTEP))
                self.assertEqual(result.proof.level, "static")
                self.assertEqual(result.unjudged, (ASPECT,))
                self.assertTrue(walked)
                last = walked[-1]
                for name in "dcba":
                    stand = placed.world_cell(made.STANDS[name])
                    above = (stand[0], stand[1] + 1, stand[2])
                    self.assertTrue(stand in last.reached
                                    or above in last.reached, name)
                self.assertEqual(set(last.stranded), set())
                self.assertEqual(placed.verify(save, at_rest=True), [])
                if n == 0:
                    finished = b.finish()
                    self.assertEqual(list(finished.machines_not_at_rest),
                                     [])

    def test_the_twin_is_refused_as_unreached(self):
        made = SevenSegment()
        placed = made.twin().turned(Frame(AT, "south"))
        _, save = self.scene()
        with self.assertRaises(Refused) as caught:
            Builder(save).machine(placed, proof="static", dig=True,
                                  doorstep=placed.world_cell(made.DOORSTEP))
        self.assertIn("unreached", str(caught.exception))


class ValueTests(unittest.TestCase):

    def test_stone_by_default_and_any_conducting_line_casing(self):
        self.assertEqual(SevenSegment().casing, BlockState(STONE))
        for casing in (STONE, "minecraft:stone_bricks",
                       "minecraft:smooth_stone", "minecraft:oak_planks"):
            with self.subTest(casing=casing):
                self.assertEqual(SevenSegment(casing=casing).casing.name,
                                 casing)

    def test_glass_is_refused_as_no_conductor(self):
        with self.assertRaises(NBTError) as caught:
            SevenSegment(casing=GLASS)
        self.assertIn("must conduct", str(caught.exception))

    def test_a_palette_none_a_mix_a_material_or_no_block_is_refused(self):
        for bad in (FROM_PALETTE, None, Mix([(STONE, 1)]),
                    Material("minecraft:stone_bricks"), 3):
            with self.subTest(casing=bad), self.assertRaises(TypeError):
                SevenSegment(casing=bad)

    def test_value_semantics(self):
        made = SevenSegment()
        self.assertEqual(made, SevenSegment(casing=STONE))
        self.assertEqual(hash(made), hash(SevenSegment(casing=STONE)))
        self.assertNotEqual(
            made, SevenSegment(casing="minecraft:stone_bricks"))
        self.assertIs(copy.copy(made), made)
        self.assertIs(copy.deepcopy(made), made)
        self.assertEqual(pickle.loads(pickle.dumps(made)), made)
        with self.assertRaises(AttributeError):
            made.x = 1
        self.assertIs(made.circuit(), made.circuit())
        self.assertEqual(repr(made), "<SevenSegment casing=minecraft:stone>")

    def test_describe_says_it_may_blink_and_how_long_it_takes(self):
        words = SevenSegment().describe()
        self.assertIn("may blink", words)
        self.assertIn(f"{SevenSegment.SETTLE} game ticks", words)
        self.assertIn("10 to 15 show 2 to 7", words)


if __name__ == "__main__":
    unittest.main()
