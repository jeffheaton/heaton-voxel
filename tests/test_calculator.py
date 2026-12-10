"""``Calculator``, the four-bit adder of family ``adders``.

What is held here, from fixtures and the static signal model alone, never
the game:

* ``LayoutTests`` hold its parts, box, levers, lamps, stands, ports, nets
  and twin: 24 subtracting comparators and no torch, a box 42 across, 3 up
  and 15 out, the twin bit 1's carry repeater turned round and nothing
  else.
* ``SideRuleTests`` hold the module's rule over every comparator: each
  side is fed by a repeater facing into it, or by dust six or more cells
  nearer its source than the rear -- none is -- and, settled, no side is
  weaker than the rear wherever both are on; and a layout with one side
  fed by dust is caught.
* ``SliceTests`` settle bit 0's slice alone, a lever standing for its
  carry in, at all eight ``(a, b, c_in)``.
* ``SettleTests`` settle the twelve sample sums of the design with nothing
  unknown or unjudged, the rest with no fault, the nets reached in the
  rule and in the twin, and the twin wrong where a carry leaves bit 1;
  and an independent walker gives the longest path ``SETTLE`` is built
  on.
* ``ScenarioTests`` hold ``sums`` step for step along the cyclic Gray path,
  and the cases compiling through ``probe_machines.compile_circuit_cases``.
* ``WriteTests`` write the rule and the twin at ``proof="static"`` on the
  stone scene, the walk reaching every lever's stand, and verify the rule.
* ``ValueTests`` hold its refusals and its value semantics.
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
from heaton_voxel.craft.build.machines import adders, proven  # noqa: E402
from heaton_voxel.craft.build.machines.adders import Calculator  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    HAND, Circuit)
from heaton_voxel.craft.build.machines.parts import Part  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    Expect, Snapshot, Unchanged, Use, Wait, Wake)
from heaton_voxel.craft.build.machines.standing import motion_check  # noqa: E402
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
LAMP_ORDER = ("c", "s3", "s2", "s1", "s0")

#: The design's twelve sample sums.
SAMPLES = ((0, 0), (1, 1), (3, 1), (7, 1), (15, 1), (8, 8), (5, 10),
           (15, 15), (9, 6), (12, 4), (2, 13), (10, 11))

#: Where the samples stand in the scene: local (0, 0, 0) on this floor
#: block, facing south, the box x -5..36 and z 8..22, the doorstep z 24.
#: Its levers span 33 blocks along x, and the writer reads the chunks 16
#: round each lever (a sculk sensor's hearing), one block past the
#: scene's 64: :meth:`WriteTests.wider` adds the column of air chunks west
#: of it.
AT = (-5, FLOOR, 8)

#: What the writer says it never judges of a control.
ASPECT = ("what a control powers inside the machine beyond its declared "
          "nets: not judged until phase 4 (the surroundings rule judges the "
          "world beside it)")

_SIDES = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0),
          "west": (-1, 0, 0)}
_OPP = {"north": "south", "south": "north", "east": "west", "west": "east"}
_N6 = ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (0, 1, 0), (0, -1, 0))


def _add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def expected(a: int, b: int) -> dict:
    total = a + b
    return {"c": total >= 16, "s3": bool(total & 8), "s2": bool(total & 4),
            "s1": bool(total & 2), "s0": bool(total & 1)}


def levers_for(a: int, b: int) -> list:
    return ([f"a{k}" for k in range(4) if a >> k & 1]
            + [f"b{k}" for k in range(4) if b >> k & 1])


def settle(blocks, on_cells):
    view = PlanView.of(blocks)
    forced = {cell: redstone.worked(view.state(cell)) for cell in on_cells}
    return redstone.settle(view, list(blocks), forced=forced)


def lamps_of(settled) -> dict:
    return {name: settled.states[cell].properties["lit"] == "true"
            for name, cell in Calculator.LAMPS.items()}


def merged(blocks, settled) -> dict:
    return {**blocks, **settled.states}


# -- an independent walker of the longest lever-to-lamp path ------------


def longest_path(blocks) -> int:
    """The most game ticks from a lever to a lamp, 2 a repeater or a
    comparator: power followed from each lever and diode into the block or
    dust it powers, through the dust as the game's wire joins it, into each
    block a dust lies on or points into, and from a powered block to the
    diodes reading it and the lamps beside it -- a strongly powered one
    into the dust beside it -- and from a diode into a comparator whose
    side it faces."""
    kind = {cell: state.name.split(":")[1] for cell, state in blocks.items()}

    def diode(c):
        return kind.get(c) in ("repeater", "comparator")

    def dust(c):
        return kind.get(c) == "redstone_wire"

    def block(c):
        return c in kind and kind[c] not in (
            "repeater", "comparator", "redstone_wire", "lever",
            "redstone_lamp")

    def rear(c):
        return _add(c, _SIDES[blocks[c].properties["facing"]])

    def front(c):
        return _add(c, _SIDES[_OPP[blocks[c].properties["facing"]]])

    def side_cells(c):
        f = blocks[c].properties["facing"]
        return [_add(c, _SIDES[s]) for s in _SIDES if s not in (f, _OPP[f])]

    def links(c):
        out = []
        for d in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1)):
            for dy in (0, 1, -1):
                q = (c[0] + d[0], c[1] + dy, c[2] + d[2])
                if not dust(q):
                    continue
                if dy and block(_add(c if dy > 0 else q, (0, 1, 0))):
                    continue
                out.append(q)
        return out

    def readers(b, strong):
        found, more = set(), []
        for d in _N6:
            q = _add(b, d)
            if diode(q) and rear(q) == b:
                found.add(q)
            if kind.get(q) == "redstone_lamp":
                found.add(q)
            if strong and dust(q):
                more.append(q)
        return found, more

    def through(start):
        found, seen, todo = set(), set(), [start]
        while todo:
            c = todo.pop()
            if c in seen:
                continue
            seen.add(c)
            todo += links(c)
            points = [_add(c, (0, -1, 0))] + [
                _add(c, _SIDES[s]) for s in _SIDES
                if blocks[c].properties.get(s, "none") != "none"]
            for p in points:
                if block(p):
                    found |= readers(p, False)[0]
                elif kind.get(p) == "redstone_lamp":
                    found.add(p)
            for d in _N6:
                q = _add(c, d)
                if diode(q) and rear(q) == c:
                    found.add(q)
                if kind.get(q) == "comparator" and c in side_cells(q):
                    found.add(q)
        return found

    def feeds(e):
        found, dusts = set(), []
        if kind[e] == "lever":
            got, more = readers(_add(e, (0, -1, 0)), True)
            found |= got
            dusts += more
            for d in _N6:
                q = _add(e, d)
                if diode(q) and rear(q) == e:
                    found.add(q)
                if kind.get(q) == "redstone_lamp":
                    found.add(q)
                if dust(q):
                    dusts.append(q)
        else:
            q = front(e)
            if diode(q) and (rear(q) == e or (kind[q] == "comparator"
                                              and e in side_cells(q))):
                found.add(q)
            elif kind.get(q) == "redstone_lamp":
                found.add(q)
            elif dust(q):
                dusts.append(q)
            elif block(q):
                got, more = readers(q, True)
                found |= got
                dusts += more
        for d in dusts:
            found |= through(d)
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
        best = max((depth(f, path + (e,)) + (2 if diode(f) else 0)
                    for f in feeds(e)), default=-10 ** 6)
        memo[e] = best
        return best

    return max(depth(c) for c, k in kind.items() if k == "lever")


# -- the side rule --------------------------------------------------------


def dust_distance(blocks, start, goal):
    """The fewest dust cells from ``start`` to ``goal`` along one run of
    dust on one level, or None where no run joins them."""
    seen, frontier, steps = {start}, [start], 0
    while frontier:
        if goal in frontier:
            return steps
        steps += 1
        nxt = []
        for c in frontier:
            for d in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1)):
                q = _add(c, d)
                if q not in seen and blocks.get(q) is not None \
                        and blocks[q].name == "minecraft:redstone_wire":
                    seen.add(q)
                    nxt.append(q)
        frontier = nxt
    return None


def side_faults(blocks) -> list:
    """Every side of a subtracting comparator outside the module's rule:
    fed by nothing that signals, by a repeater facing into it, or by dust
    on the same run as the rear dust, the rear six or more cells further
    along it."""
    faults = []
    for cell, state in sorted(blocks.items()):
        if state.name != "minecraft:comparator":
            continue
        if state.properties["mode"] != "subtract":
            faults.append((cell, "compare"))
            continue
        facing = state.properties["facing"]
        back = _add(cell, _SIDES[facing])
        for side in _SIDES:
            if side in (facing, _OPP[facing]):
                continue
            q = _add(cell, _SIDES[side])
            there = blocks.get(q)
            if there is None or there.name in (STONE,
                                               "minecraft:redstone_lamp"):
                continue
            if there.name == "minecraft:repeater" \
                    and there.properties["facing"] == side:
                continue  # a repeater's facing is its input side
            if there.name == "minecraft:redstone_wire" \
                    and blocks.get(back) is not None \
                    and blocks[back].name == "minecraft:redstone_wire":
                found = dust_distance(blocks, q, back)
                if found is not None and found >= 6:
                    continue
            faults.append((cell, side, there.name))
    return faults


def weak_sides(blocks, settled) -> list:
    """Every comparator whose side, settled, arrives weaker than its rear
    while both are on."""
    view = PlanView.of(merged(blocks, settled))
    found = []
    for cell, state in blocks.items():
        if state.name != "minecraft:comparator":
            continue
        facing = state.properties["facing"]
        rear = redstone.diode_input(view, cell)
        side = 0
        for name, step in _SIDES.items():
            if name in (facing, _OPP[facing]):
                continue
            side = max(side, redstone.control_input(
                view, _add(cell, step), _OPP[name], diodes_only=False))
        if rear > 0 and side > 0 and side < rear:
            found.append((cell, rear, side))
    return found


class LayoutTests(unittest.TestCase):

    def setUp(self):
        self.made = Calculator()
        self.blocks = self.made.circuit().blocks

    def test_its_parts_are_six_kinds_and_no_torch(self):
        names = {state.name for state in self.blocks.values()}
        self.assertEqual(names, {
            STONE, "minecraft:redstone_wire", "minecraft:repeater",
            "minecraft:comparator", "minecraft:redstone_lamp",
            "minecraft:lever"})

    def test_six_subtracting_comparators_a_bit_every_repeater_at_one(self):
        comparators = [s for s in self.blocks.values()
                       if s.name == "minecraft:comparator"]
        self.assertEqual(len(comparators), 24)
        self.assertTrue(all(s.properties["mode"] == "subtract"
                            for s in comparators))
        for cell, state in self.blocks.items():
            if state.name == "minecraft:repeater":
                self.assertEqual(state.properties["delay"], "1", cell)

    def test_its_box(self):
        cells = list(self.blocks)
        span = [max(c[i] for c in cells) - min(c[i] for c in cells) + 1
                for i in range(3)]
        self.assertEqual(span, [42, 3, 15])
        self.assertEqual(len(cells), 572)
        self.assertEqual(min(c[1] for c in cells), -1)
        self.assertEqual(min(c[0] for c in cells), 0)
        self.assertEqual(min(c[2] for c in cells), 0)

    def test_levers_in_two_rows_at_the_front_high_bits_west(self):
        levers = Calculator.LEVERS
        for ab, out in (("a", 12), ("b", 14)):
            xs = [levers[f"{ab}{k}"][0] for k in (3, 2, 1, 0)]
            self.assertEqual(xs, sorted(xs))
            for k in range(4):
                cell = levers[f"{ab}{k}"]
                self.assertEqual(cell[1:], (1, out))
                self.assertEqual(self.blocks[cell].name, "minecraft:lever")
                self.assertEqual(self.blocks[(cell[0], 0, cell[2])].name,
                                 STONE)
        self.assertEqual(max(c[2] for c in self.blocks), 14)

    def test_lamps_at_the_back_carry_west(self):
        lamps = Calculator.LAMPS
        xs = [lamps[n][0] for n in LAMP_ORDER]
        self.assertEqual(xs, sorted(xs))
        self.assertTrue(all(lamps[n][2] <= 3 for n in LAMP_ORDER))
        for cell in lamps.values():
            self.assertEqual(self.blocks[cell].name,
                             "minecraft:redstone_lamp")

    def test_stands_and_doorstep(self):
        for name, cell in Calculator.LEVERS.items():
            stand = Calculator.STANDS[name]
            self.assertEqual(stand, (cell[0], -1, cell[2] + 1))
            for up in (0, 1, 2):
                self.assertNotIn((stand[0], up, stand[2]), self.blocks)
            if name.startswith("a"):
                self.assertEqual(self.blocks[stand].name, STONE)
            else:
                self.assertNotIn(stand, self.blocks)
        self.assertEqual(self.made.doorstep, (21, -1, 16))
        self.assertNotIn(Calculator.DOORSTEP, self.blocks)

    def test_its_ports_and_nets(self):
        circuit = self.made.circuit()
        self.assertEqual(
            [(p.name, p.cell, p.face, p.kind, p.stand)
             for p in circuit.ports.values()],
            [(n, Calculator.LEVERS[n], "south", HAND, Calculator.STANDS[n])
             for n in sorted(Calculator.LEVERS)])
        self.assertEqual(
            [(n.name, n.sources, tuple(n.sinks)) for n in circuit.nets],
            [(lever, (Calculator.LEVERS[lever],),
              (Calculator.LAMPS[f"s{lever[1]}"],))
             for lever in sorted(Calculator.LEVERS)])

    def test_every_block_is_casing_of_role_line(self):
        for part in self.made.circuit().parts:
            if part.kind == "block":
                self.assertEqual(part.role, "line")

    def test_the_twin_differs_in_bit_ones_carry_repeater_alone(self):
        twin = self.made.twin().blocks
        self.assertEqual(set(twin), set(self.blocks))
        differ = [c for c in self.blocks if self.blocks[c] != twin[c]]
        self.assertEqual(differ, [Calculator.TWIN_REPEATER])
        cell = Calculator.TWIN_REPEATER
        rule, turned = self.blocks[cell], twin[cell]
        self.assertEqual(rule.name, "minecraft:repeater")
        self.assertEqual(turned.name, "minecraft:repeater")
        self.assertEqual(turned.properties["facing"],
                         _OPP[rule.properties["facing"]])
        # the carry repeater reads the block bit 1's G and K face
        behind = _add(cell, _SIDES[rule.properties["facing"]])
        facing_it = [c for c, s in self.blocks.items()
                     if s.name == "minecraft:comparator"
                     and _add(c, _SIDES[_OPP[s.properties["facing"]]])
                     == behind]
        self.assertEqual(len(facing_it), 2)
        self.assertEqual(Calculator.CARRY_REPEATERS[1], cell)


class SideRuleTests(unittest.TestCase):

    def test_every_side_is_a_repeater_facing_in_or_nothing(self):
        blocks = Calculator().circuit().blocks
        self.assertEqual(side_faults(blocks), [])
        sides = 0
        for cell, state in blocks.items():
            if state.name != "minecraft:comparator":
                continue
            facing = state.properties["facing"]
            fed = [blocks.get(_add(cell, _SIDES[s])) for s in _SIDES
                   if s not in (facing, _OPP[facing])]
            fed = [s for s in fed if s is not None]
            self.assertEqual(len(fed), 1, cell)
            self.assertEqual(fed[0].name, "minecraft:repeater", cell)
            sides += 1
        self.assertEqual(sides, 24)

    def test_a_side_fed_by_dust_beside_a_stronger_rear_is_caught(self):
        blocks = dict(Calculator().circuit().blocks)
        cell = next(c for c, s in sorted(blocks.items())
                    if s.name == "minecraft:comparator")
        facing = blocks[cell].properties["facing"]
        side = next(s for s in _SIDES if s not in (facing, _OPP[facing])
                    and _add(cell, _SIDES[s]) in blocks)
        q = _add(cell, _SIDES[side])
        blocks[q] = BlockState("minecraft:redstone_wire", {
            "east": "side", "north": "side", "power": "0", "south": "side",
            "west": "side"})
        self.assertEqual(side_faults(blocks), [(cell, side,
                                                "minecraft:redstone_wire")])

    def test_settled_no_side_is_weaker_than_its_rear(self):
        blocks = Calculator().circuit().blocks
        for a, b in SAMPLES:
            on = [Calculator.LEVERS[n] for n in levers_for(a, b)]
            with self.subTest(a=a, b=b):
                self.assertEqual(weak_sides(blocks, settle(blocks, on)), [])


class SliceTests(unittest.TestCase):
    """Bit 0's slice alone, a lever on its carry-in block standing for the
    carry of a slice east of it."""

    @classmethod
    def setUpClass(cls):
        blocks = {c: s for c, s in Calculator().circuit().blocks.items()
                  if c[0] >= 31}
        cin = (41, 1, 3)
        (lever,) = Part.lever(cin, on="down").cells.values()
        blocks[cin] = lever
        cls.blocks = blocks
        cls.cin = cin
        cls.carry = Calculator.CARRY_REPEATERS[0]

    def test_the_slice_is_bit_zero_whole(self):
        self.assertEqual(self.blocks[(41, 0, 3)].name, STONE)
        for name in ("a0", "b0"):
            self.assertIn(Calculator.LEVERS[name], self.blocks)
        self.assertIn(Calculator.LAMPS["s0"], self.blocks)
        # bit 1's carry dust starts at x 30, beside bit 0's carry-out block
        whole = Calculator().circuit().blocks
        self.assertEqual(whole[(30, 0, 3)].name, "minecraft:redstone_wire")
        self.assertEqual(whole[(31, 0, 3)].name, STONE)

    def test_its_eight_inputs(self):
        levers = {"a": Calculator.LEVERS["a0"],
                  "b": Calculator.LEVERS["b0"], "c": self.cin}
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1):
                    on = [levers[n] for n, v in (("a", a), ("b", b),
                                                 ("c", c)) if v]
                    with self.subTest(a=a, b=b, c_in=c):
                        found = settle(self.blocks, on)
                        self.assertEqual(found.unjudged, ())
                        self.assertFalse(any(
                            isinstance(s, redstone.Unknown)
                            for s in found.states.values()))
                        lit = found.states[Calculator.LAMPS["s0"]]
                        self.assertEqual(lit.properties["lit"] == "true",
                                         bool((a + b + c) & 1))
                        out = found.states[self.carry]
                        self.assertEqual(
                            out.properties["powered"] == "true",
                            a + b + c >= 2)


class SettleTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.made = Calculator()
        cls.blocks = cls.made.circuit().blocks
        cls.view = PlanView.of(cls.blocks)
        cls.cells = list(cls.blocks)

    def test_the_twelve_sample_sums(self):
        for a, b in SAMPLES:
            on = [Calculator.LEVERS[n] for n in levers_for(a, b)]
            with self.subTest(a=a, b=b):
                found = settle(self.blocks, on)
                self.assertEqual(found.unjudged, ())
                self.assertEqual(
                    [c for c, s in found.states.items()
                     if isinstance(s, redstone.Unknown)], [])
                self.assertEqual(lamps_of(found), expected(a, b))
                self.assertEqual(adders.shown(a, b), expected(a, b))

    def test_the_circuit_as_written_is_a_fixed_point_all_dark(self):
        rest = redstone.rest_state(self.view, self.cells)
        self.assertEqual(rest.faults, ())
        self.assertEqual(rest.unjudged, ())
        self.assertEqual(rest.jammed, ())
        for cell in Calculator.LAMPS.values():
            self.assertEqual(self.blocks[cell].properties["lit"], "false")

    def test_its_nets_are_reached_in_the_rule_and_the_twin(self):
        for circuit in (self.made.circuit(), self.made.twin()):
            placed = circuit.at(0, FLOOR, 0)
            view = PlanView.of(placed.world_cells())
            nets = [(net.name, net.sources, net.sinks)
                    for net in placed.world_nets()]
            with self.subTest(circuit=circuit.name):
                self.assertEqual(len(nets), 8)
                self.assertEqual(redstone.unreached(
                    view, nets, cells=list(placed.world_cells())), [])

    def test_the_twin_rests_and_reads_wrong_when_a_carry_leaves_bit_one(self):
        blocks = self.made.twin().blocks
        rest = redstone.rest_state(PlanView.of(blocks), list(blocks))
        self.assertEqual((rest.faults, rest.unjudged, rest.jammed),
                         ((), (), ()))
        for (a, b), right in (((1, 1), True), ((2, 2), False),
                              ((3, 1), False), ((8, 8), True)):
            on = [Calculator.LEVERS[n] for n in levers_for(a, b)]
            with self.subTest(a=a, b=b):
                shown = lamps_of(settle(blocks, on))
                self.assertEqual(shown == expected(a, b), right)

    def test_the_longest_path_is_the_rules_figure(self):
        self.assertEqual(longest_path(self.blocks), Calculator.LONGEST)
        self.assertEqual(Calculator.SETTLE,
                         max(20, Calculator.LONGEST + 2 + 4))

    def test_motion_and_water_have_nothing_to_say(self):
        placed = self.made.circuit().at(0, FLOOR, 0)
        self.assertEqual(motion_check(placed).faults, ())


class ScenarioTests(unittest.TestCase):

    def setUp(self):
        self.made = Calculator()
        (self.sums,) = self.made.scenarios()

    def test_the_gray_path_visits_every_sum_once_one_lever_a_step(self):
        gray = Calculator.GRAY
        self.assertEqual(len(gray), 257)
        self.assertEqual(gray[0], 0)
        self.assertEqual(gray[-1], 0)
        self.assertEqual(sorted(gray[:-1]), list(range(256)))
        for before, after in zip(gray, gray[1:]):
            flip = before ^ after
            self.assertEqual(flip & (flip - 1), 0)
            self.assertNotEqual(flip, 0)

    def test_sums_step_for_step(self):
        steps = self.sums.steps
        self.assertEqual(self.sums.name, "sums")
        self.assertEqual(steps[:3], (Snapshot("rest"), Wake(),
                                     Unchanged("rest")))
        self.assertEqual(steps[-1], Unchanged("rest", name="restored"))
        self.assertEqual(len(steps), 3 + 5 + 256 * 7 + 1)

        def reads(word):
            a, b = word & 15, word >> 4
            want = expected(a, b)
            return [Expect(Calculator.LAMPS[n],
                           {"lit": "true" if want[n] else "false"})
                    for n in LAMP_ORDER]

        self.assertEqual(list(steps[3:8]), reads(0))
        at = 8
        seen = []
        gray = Calculator.GRAY
        for before, after in zip(gray, gray[1:]):
            flip = before ^ after
            bit = flip.bit_length() - 1
            lever = f"a{bit}" if bit < 4 else f"b{bit - 4}"
            self.assertEqual(steps[at], Use(Calculator.LEVERS[lever]))
            self.assertEqual(steps[at + 1], Wait(Calculator.SETTLE))
            self.assertEqual(list(steps[at + 2:at + 7]), reads(after))
            seen.append((after & 15, after >> 4))
            at += 7
        self.assertEqual(sorted(seen[:-1] + [(0, 0)]),
                         [(a, b) for a in range(16) for b in range(16)])
        self.assertGreaterEqual(Calculator.SETTLE, 20)

    def test_its_cases_are_the_adder_to_pass_and_the_twin_to_fail(self):
        cases = self.made.cases()
        self.assertEqual([(c[0], c[3]) for c in cases],
                         [("calculator", "pass"), ("calculator_twin",
                                                   "fail")])
        self.assertIs(cases[0][1], self.made.circuit())
        self.assertIs(cases[1][1], self.made.twin())
        self.assertEqual(cases[0][2], (self.sums,))

    def test_its_cases_compile_through_the_probe(self):
        for case_id, made, scenarios, expect in self.made.cases():
            compiled = pm.compile_circuit_cases(
                case_id, "adders", made, scenarios, expect=expect,
                data_version=DATA_VERSION)
            with self.subTest(case=case_id):
                self.assertEqual(len(compiled), 8)
                self.assertEqual({case.rule for case in compiled}, {case_id})
                self.assertEqual({case.pin for case in compiled},
                                 {made.layout_digest()})
                self.assertTrue(all(case.positional for case in compiled))


class WriteTests(MachineSceneCase):
    """``Builder.machine`` over the adder, the shipped verdict, play and
    class tables patched empty: written at ``proof="static"`` facing south,
    the rule and the twin each, since no static check refuses the twin."""

    def setUp(self):
        super().setUp()
        for name in ("VERDICTS", "PLAYED", "CLASSES"):
            patcher = mock.patch.object(proven, name, {}, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)

    def wider(self):
        """The stone scene with a column of finished air chunks west of
        it, blocks -32..-17, so that every chunk within hearing of a lever
        is there to read."""
        _, save = self.scene()
        save.create_chunks((-32, 0, -16), (-17, 0, 47))
        return save

    def test_it_is_written_at_static_walked_and_verified(self):
        made = Calculator()
        mixin = sys.modules["heaton_voxel.craft.build.machines.mixin"]
        real = mixin.reachable
        save = self.wider()
        placed = made.turned(Frame(AT, "south"))
        b = Builder(save)
        walked = []

        def recorded(*args, **kwargs):
            found = real(*args, **kwargs)
            walked.append(found)
            return found

        with mock.patch.object(mixin, "reachable", recorded):
            result = b.machine(placed, proof="static", dig=True,
                               doorstep=placed.world_cell(made.DOORSTEP))
        self.assertEqual(result.proof.level, "static")
        self.assertEqual(result.unjudged, (ASPECT,))
        self.assertTrue(walked)
        last = walked[-1]
        for name in made.LEVERS:
            stand = placed.world_cell(made.STANDS[name])
            above = (stand[0], stand[1] + 1, stand[2])
            self.assertTrue(stand in last.reached or above in last.reached,
                            name)
        self.assertEqual(set(last.stranded), set())
        self.assertEqual(placed.verify(save, at_rest=True), [])
        finished = b.finish()
        self.assertEqual(list(finished.machines_not_at_rest), [])

    def test_the_twin_is_written_at_static_too(self):
        made = Calculator()
        save = self.wider()
        placed = made.twin().turned(Frame(AT, "south"))
        result = Builder(save).machine(
            placed, proof="static", dig=True,
            doorstep=placed.world_cell(made.DOORSTEP))
        self.assertEqual(result.proof.level, "static")


class ValueTests(unittest.TestCase):

    def test_four_bits_alone(self):
        self.assertEqual(Calculator().bits, 4)
        self.assertEqual(Calculator(bits=4), Calculator())
        self.assertEqual(Calculator(4), Calculator())
        for bad in (3, 5, 8, 0, True, 4.0, "4", None):
            with self.subTest(bits=bad), self.assertRaises(NBTError) as caught:
                Calculator(bits=bad)
            self.assertIn("bits=4", str(caught.exception))

    def test_stone_by_default_and_any_conducting_line_casing(self):
        self.assertEqual(Calculator().casing, BlockState(STONE))
        for casing in (STONE, "minecraft:stone_bricks",
                       "minecraft:smooth_stone", "minecraft:oak_planks"):
            with self.subTest(casing=casing):
                self.assertEqual(Calculator(casing=casing).casing.name,
                                 casing)

    def test_glass_is_refused_as_no_conductor(self):
        with self.assertRaises(NBTError) as caught:
            Calculator(casing=GLASS)
        self.assertIn("must conduct", str(caught.exception))

    def test_a_casing_a_comparator_reads_as_itself_is_refused(self):
        """A respawn anchor conducts and plays the role ``line``, but a
        comparator reads its charge in place of the power into it, and
        every comparator of the adder reads a casing block behind it."""
        with self.assertRaises(NBTError) as caught:
            Calculator(casing="minecraft:respawn_anchor")
        self.assertIn("analog signal", str(caught.exception))
        self.assertIn("respawn_anchor", str(caught.exception))

    def test_a_palette_none_a_mix_a_material_or_no_block_is_refused(self):
        for bad in (FROM_PALETTE, None, Mix([(STONE, 1)]),
                    Material("minecraft:stone_bricks"), 3):
            with self.subTest(casing=bad), self.assertRaises(TypeError):
                Calculator(casing=bad)

    def test_a_number_out_of_range_is_refused(self):
        for a, b in ((16, 0), (0, -1), (True, 0), (0, 1.0)):
            with self.subTest(a=a, b=b), self.assertRaises(NBTError):
                adders.shown(a, b)

    def test_value_semantics(self):
        made = Calculator()
        self.assertEqual(made, Calculator(casing=STONE))
        self.assertEqual(hash(made), hash(Calculator(casing=STONE)))
        self.assertNotEqual(made,
                            Calculator(casing="minecraft:stone_bricks"))
        self.assertIs(copy.copy(made), made)
        self.assertIs(copy.deepcopy(made), made)
        self.assertEqual(pickle.loads(pickle.dumps(made)), made)
        with self.assertRaises(AttributeError):
            made.x = 1
        self.assertIs(made.circuit(), made.circuit())
        self.assertIsInstance(made.circuit(), Circuit)
        self.assertEqual(repr(made),
                         "<Calculator bits=4 casing=minecraft:stone>")

    def test_describe_says_it_ripples_and_how_long_it_takes(self):
        words = Calculator().describe()
        self.assertIn("ripples", words)
        self.assertIn(f"{Calculator.SETTLE} game ticks", words)
        # The seconds a wrong bit can show are LONGEST's, rounded up.
        self.assertEqual(Calculator.LONGEST, 60)
        self.assertIn("for up to three seconds", words)
        self.assertNotIn("two seconds", words)
        self.assertIn("no carry-in lever and no subtraction", words)


if __name__ == "__main__":
    unittest.main()
