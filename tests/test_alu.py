"""``Alu``, the arithmetic unit of family ``alus``.

What is held here, from fixtures, the static signal model and ``logic``'s
replay, never the game:

* ``GateTests`` hold the gates themselves: a step cut short, a torch that
  would burn out and a slow repeater are each found.
* ``BurnoutTests`` hold every scenario of every case to them, and the changes
  that put a torch out most often to the number the rule's own words give.
* ``LayoutTests`` hold its box, blocks, levers, lamps, stands, ports, nets and
  tiles, one tiling text at every width, and that nothing of it is positional.
* ``FaultTests`` hold it to ``logic.faults``, each torch that powers a block
  over it declared, and the pairing of its levers and what is seen from its
  stands.
* ``LengthTests`` hold ``longest``, ``MOST`` and ``arithmetic`` to the parts.
* ``ShownTests`` hold ``shown`` to plain arithmetic.
* ``SettleTests`` settle it: at all 64 settings of one bit, through the
  replay, and at directed ones of 2, 3 and 8; its rest, its nets at ``MOST``
  and its twin.
* ``WalkTests`` hold each scenario's steps and every read of it to the replay,
  and the twin to its first failing read.
* ``DrivenTests`` drive one slice by ``inputs()`` in place of its levers and
  read ``outputs()``.
* ``WriteTests`` write two bits of it, walk its front and verify it.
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
from heaton_voxel.craft.build.machines import logic, proven  # noqa: E402
from heaton_voxel.craft.build.machines.alu import Alu  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    HAND, Circuit)
from heaton_voxel.craft.build.machines.parts import Part  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    POSITIONAL_BLOCKS, Expect, Scenario, Snapshot, Unchanged, Use, Wait, Wake)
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
FUNCTION_LEVERS = ("sub", "and", "xor", "carry")
REST = frozenset(("carry", "xor"))


def script_of(circuit, scenario) -> list:
    """``scenario`` as ``logic.turnoffs`` takes it: a step for every run of
    ``Use``s with no wait among them, which the game throws in one tick, and
    the ticks waited before the next. A read takes none, however long its
    window: it may be met at once, and what comes after it is then soonest."""
    steps = []
    for step in scenario.steps:
        if isinstance(step, Use):
            at = (circuit.ports[step.at].cell if isinstance(step.at, str)
                  else step.at)
            if not steps or steps[-1][1]:
                steps.append([[], 0])
            steps[-1][0].append(at)
        elif isinstance(step, Wait):
            if steps:
                steps[-1][1] += step.ticks
        elif not isinstance(step, (Snapshot, Wake, Expect, Unchanged)):
            raise AssertionError(f"{scenario.name} has a step no replay "
                                 f"follows: {step!r}")
    return [(tuple(levers), ticks) for levers, ticks in steps]


def turnoff_faults(circuit, scenario) -> list:
    """What ``logic.turnoffs`` finds wrong with ``scenario``: a torch that
    would burn out, and each step that ends with a tick still to come. Both
    are asked, since the counts are held to the static model only at the steps
    that do not."""
    found = logic.turnoffs(circuit, script_of(circuit, scenario))
    faults = [f"step {index} ends before the circuit has settled"
              for index in found.unsettled]
    if found.worst >= logic.BURNOUT:
        faults.append(f"a torch goes out {found.worst} times in "
                      f"{logic.BURNOUT_TICKS} ticks")
    return faults


def slow_repeaters(circuit) -> list:
    """The cells of ``circuit``'s repeaters slower than delay 1."""
    return [cell for cell, state in circuit.blocks.items()
            if state.name == "minecraft:repeater"
            and state.properties["delay"] != "1"]


class GateTests(unittest.TestCase):
    """The two gates find what they are for, over a lever, a repeater and a
    torch: 2 ticks to the torch's and 4 to its going out."""

    LEVER, REPEATER = (0, 1, 0), (2, 1, 0)

    def circuit(self, delay=1):
        parts = [part for up, row in enumerate(("#####", "6#>#R"))
                 for part in logic.deck([row], (0, up, 0))
                 if part.at != self.REPEATER]
        return Circuit(parts + [
            Part.repeater(self.REPEATER, toward="east", delay=delay)],
            name="torch")

    def scenario(self, *waits):
        steps = [Snapshot("rest"), Wake(changes=0)]
        for index, wait in enumerate(waits):
            steps += [Use(self.LEVER), Wait(wait),
                      Expect((4, 1, 0), {"lit": str(bool(index % 2)).lower()})]
        return Scenario("walk", steps)

    def test_a_step_cut_short_is_found(self):
        circuit = self.circuit()
        self.assertEqual(turnoff_faults(circuit, self.scenario(4, 4)), [])
        self.assertEqual(turnoff_faults(circuit, self.scenario(4, 3, 4)),
                         ["step 1 ends before the circuit has settled"])

    def test_a_torch_that_burns_out_is_found_though_each_step_settles(self):
        self.assertEqual(
            turnoff_faults(self.circuit(), self.scenario(*(4,) * 16)),
            ["a torch goes out 8 times in 60 ticks"])

    def test_levers_with_no_wait_between_them_are_one_step(self):
        other = (1, 1, 1)
        circuit = self.circuit()
        scenario = Scenario("walk", [Use(self.LEVER), Use(other), Wait(3),
                                     Wait(4), Use(other),
                                     Expect((4, 1, 0), {"lit": "true"},
                                            within=9)])
        self.assertEqual(script_of(circuit, scenario),
                         [((self.LEVER, other), 7), ((other,), 0)])

    def test_a_slow_repeater_is_found(self):
        self.assertEqual(slow_repeaters(self.circuit()), [])
        self.assertEqual(slow_repeaters(self.circuit(delay=2)),
                         [self.REPEATER])


def expected(bits: int, on) -> dict:
    """The lamps lit with the levers named in ``on`` on, worked out a bit at a
    time and not as ``Alu.shown`` does."""
    sub, carry, xor, and_ = (name in on for name in ("sub", "carry", "xor",
                                                     "and"))
    chain = sub and carry
    lit = {}
    for bit in range(bits):
        a, b = f"a{bit}" in on, (f"b{bit}" in on) != sub
        lit[f"r{bit}"] = ((xor and a != b) or (and_ and a and b)) != chain
        chain = carry and a + b + chain >= 2
    lit["carry"] = chain
    lit["zero"] = not any(lit[f"r{bit}"] for bit in range(bits))
    return lit


def view_of(circuit):
    return PlanView.of(circuit.blocks, block_entities={
        cell: held.tag() for cell, held in circuit.block_entities.items()})


def settled(alu, on, circuit=None):
    """The unit, or ``circuit`` of it, settled with the levers named in ``on``
    on and every other off."""
    circuit = circuit or alu.circuit()
    view = view_of(circuit)
    return redstone.settle(view, list(circuit.blocks), forced={
        alu.levers[name]: redstone.worked(view.state(alu.levers[name]))
        for name in REST ^ frozenset(on)})


def lamps_of(alu, found) -> dict:
    return {name: found.states[cell].properties["lit"] == "true"
            for name, cell in alu.lamps.items()}


def unknown_in(found) -> list:
    return [cell for cell, state in found.states.items()
            if isinstance(state, redstone.Unknown)] + list(found.unjudged)


def replayed(circuit, scenario) -> tuple:
    """``scenario`` run through ``logic``'s tick-by-tick replay of the parts:
    the indexes of the reads that do not hold, and the measures. The replay is
    held to the static settle where it stands still, by ``logic.turnoffs``, in
    ``BurnoutTests``."""
    replay = logic._Replay(logic._Wired(circuit, "a test"))
    failed, measures, thrown = [], {}, 0
    for index, step in enumerate(scenario.steps):
        if isinstance(step, Use):
            replay.throw(step.at)
            thrown = replay.now
        elif isinstance(step, Wait):
            replay.run(replay.now + step.ticks)
        elif isinstance(step, Expect):
            want = dict(step.props)["lit"] == "true"
            while (replay.on[step.at] != want
                   and replay.now < thrown + step.within):
                replay.run(replay.now + 1)
            if replay.on[step.at] != want:
                failed.append(index)
            elif step.name:
                measures[step.name] = replay.now - thrown
    return failed, measures


class BurnoutTests(unittest.TestCase):

    def test_no_torch_burns_out_and_every_step_settles(self):
        """At one bit with each step held to the static settle too, which at
        the wider units ``SettleTests`` samples: the settles are all the time
        it takes."""
        seen = 0
        for bits in Alu.SAMPLES:
            for name, circuit, scenarios, _expect in Alu(bits).cases():
                for scenario in scenarios:
                    with self.subTest(case=name, scenario=scenario.name):
                        held = (logic._held_to_the_settle
                                if name == "alu_1" else lambda *_args: None)
                        with mock.patch.object(logic, "_held_to_the_settle",
                                               held):
                            self.assertEqual(turnoff_faults(circuit, scenario),
                                             [])
                        seen += 1
        self.assertEqual(seen, 5)

    def most_offs(self, bits, before, after) -> tuple:
        """How often a torch goes out at most, and which, where the settings
        ``before`` and ``after`` are each thrown in one tick from the rest,
        the second once the first has settled."""
        alu = Alu(bits)
        script, on = [], REST
        for setting in (before, after):
            script.append((tuple(alu.levers[name] for name in on ^ setting),
                           Alu.settle(bits)))
            on = setting
        with mock.patch.object(logic, "_held_to_the_settle",
                               lambda *_args: None):
            found = logic.turnoffs(alu.circuit(), script)
        self.assertEqual(found.unsettled, ())
        return found.worst, [cell for cell, most in found.most.items()
                             if most == found.worst]

    def test_the_most_met_under_the_named_functions_is_six(self):
        """The worst of a search by hill climbing and over every pattern
        two bits long: what it found and no bound."""
        alu = Alu(8)
        for before, after, most in (
                (("subtract", 146, 146), ("and", 1, 254), 6),
                (("add", 165, 91), ("subtract", 128, 129), 6),
                (("subtract", 170, 170), ("or", 245, 243), 5),
                (("add", 0, 85), ("add", 255, 0), 5)):
            with self.subTest(before=before, after=after):
                found, torches = self.most_offs(
                    8, alu.setting(*before), alu.setting(*after))
                self.assertEqual(found, most)
                self.assertLess(found, logic.BURNOUT)
                if most == 6:
                    self.assertEqual(torches, [(1, 3, 14)])

    def test_one_setting_nobody_names_burns_the_zero_torch(self):
        """A blink a bit, 8 ticks apart: 8 bits are just enough."""
        odd = frozenset(("and", "carry", "xor"))
        self.assertNotIn(odd, map(frozenset, Alu.FUNCTIONS.values()))
        for bits in (7, 8):
            every = Alu(bits).setting("none", (1 << bits) - 1,
                                      (1 << bits) - 1)
            with self.subTest(bits=bits):
                self.assertEqual(self.most_offs(bits, odd, odd | every),
                                 (bits, [(1, 3, 14)]))
        self.assertEqual(logic.BURNOUT, 8)

    def test_every_repeater_is_at_delay_1(self):
        """``Alu.longest``, and so ``Alu.settle`` and ``Alu.MOST``, is the
        slowest way from a lever to a lamp, which bounds what a throw does
        only where no repeater holds a hazard past it."""
        for bits in (1, 2, Alu.MOST):
            for circuit in (Alu(bits).circuit(), Alu(bits).twin()):
                with self.subTest(circuit.name):
                    self.assertEqual(slow_repeaters(circuit), [])


class LayoutTests(unittest.TestCase):

    def test_its_box_and_its_blocks(self):
        for bits in range(1, Alu.MOST + 1):
            cells = list(Alu(bits).circuit().blocks)
            with self.subTest(bits=bits):
                self.assertEqual(
                    [(min(cell[i] for cell in cells),
                      max(cell[i] for cell in cells)) for i in range(3)],
                    [(0, 7 * bits + 9), (-1, 4), (0, 15)])
                self.assertEqual(len(cells), 230 * bits + 127)

    def test_it_is_inside_the_ceilings_of_its_design(self):
        cells = list(Alu(8).circuit().blocks)
        self.assertLessEqual(max(cell[0] for cell in cells) + 1, 70)
        self.assertLessEqual(len(cells), 2900)
        self.assertLessEqual(Alu.PITCH, 7)

    def test_nothing_of_it_is_positional(self):
        for bits in Alu.SAMPLES:
            for name, circuit, _scenarios, _expect in Alu(bits).cases():
                with self.subTest(name):
                    self.assertEqual(
                        {state.name for state in circuit.blocks.values()}
                        & set(POSITIONAL_BLOCKS), set())

    def test_nine_subtracting_comparators_a_slice_and_none_elsewhere(self):
        for bits in (1, 3):
            modes = [state.properties["mode"]
                     for state in Alu(bits).circuit().blocks.values()
                     if state.name == "minecraft:comparator"]
            self.assertEqual(modes, ["subtract"] * 9 * bits)

    def test_every_slice_is_the_same_cells_and_one_tiling(self):
        texts = {Alu(bits).circuit().tiling_text()
                 for bits in Alu.SAMPLES + (Alu.MOST,)}
        self.assertEqual(len(texts), 1)
        self.assertNotEqual(texts, {None})
        tiles = Alu(3).circuit().tiles
        self.assertEqual((tiles.count, tiles.step), (3, (-7, 0, 0)))
        self.assertEqual(len(tiles.unit), 230)
        self.assertIsNone(Alu(3).twin().tiles)

    def test_levers_and_lamps_stand_where_it_says(self):
        for bits in (1, 3, 8):
            alu = Alu(bits)
            blocks = alu.circuit().blocks
            with self.subTest(bits=bits):
                self.assertEqual(
                    sorted(alu.levers.values()),
                    sorted(cell for cell, state in blocks.items()
                           if state.name == "minecraft:lever"))
                self.assertEqual(
                    sorted(alu.lamps.values()),
                    sorted(cell for cell, state in blocks.items()
                           if state.name == "minecraft:redstone_lamp"))
                self.assertEqual(
                    {name for name, cell in alu.levers.items()
                     if blocks[cell].properties["powered"] == "true"}, REST)
                self.assertEqual(
                    {name for name, cell in alu.lamps.items()
                     if blocks[cell].properties["lit"] == "true"}, {"zero"})

    def test_a_number_reads_as_it_is_written(self):
        """From the left as the operator faces it, which is from the west:
        the highest bit first, then the function levers."""
        alu = Alu(8)
        for row in "ab":
            across = [alu.levers[f"{row}{bit}"][0] for bit in range(8)]
            self.assertEqual(across, sorted(across, reverse=True))
            self.assertEqual(len({alu.levers[f"{row}{bit}"][1:]
                                  for bit in range(8)}), 1)
        across = [alu.levers[name][0] for name in FUNCTION_LEVERS]
        self.assertEqual(across, sorted(across))
        self.assertGreater(across[0], alu.levers["b0"][0])
        lamps = [alu.lamps[f"r{bit}"] for bit in range(8)]
        for bit, lamp in enumerate(lamps):
            self.assertEqual(lamp[::2], alu.levers[f"a{bit}"][::2])
        # the carry lamp is the next lamp of the row, the zero lamp under it
        x, y, z = lamps[7]
        self.assertEqual(alu.lamps["carry"], (x - 7, y, z))
        self.assertEqual(alu.lamps["zero"], (x - 7, y - 1, z))

    def test_its_ports_stands_and_nets(self):
        alu = Alu(3)
        circuit = alu.circuit()
        self.assertEqual(len(circuit.ports), 2 * 3 + 4)
        for name, port in circuit.ports.items():
            self.assertEqual((port.cell, port.kind, port.stand),
                             (alu.levers[name], HAND, alu.stands[name]))
            self.assertEqual(port.stand[1:], (-1, 16))
            # in front of the lever, but a b's in front of its own a
            own = name.replace("b", "a") if name[1:].isdigit() else name
            self.assertEqual(port.stand[0], alu.levers[own][0])
            self.assertLessEqual(
                max(abs(a - b) for a, b in zip(port.cell, port.stand)), 3)
        x, up, out = alu.stands["carry"]
        self.assertEqual(alu.doorstep, (x, up, out + 1))
        for cell in set(alu.stands.values()) | {alu.doorstep}:
            for up in range(-1, 5):
                self.assertNotIn((cell[0], up, cell[2]), circuit.blocks)
        self.assertEqual(
            {net.name: (net.sources, tuple(net.sinks))
             for net in circuit.nets},
            {**{f"r{bit}": ((alu.levers[f"a{bit}"],),
                            (alu.lamps[f"r{bit}"],)) for bit in range(3)},
             "carry": ((alu.levers["sub"],), (alu.lamps["carry"],)),
             "zero": ((alu.levers["a0"],), (alu.lamps["zero"],))})

    def test_the_twin_is_bit_0s_result_block_of_glass(self):
        for bits in (1, 3):
            alu = Alu(bits)
            rule, twin = alu.circuit().blocks, alu.twin().blocks
            self.assertEqual(set(rule), set(twin))
            self.assertEqual(
                [(cell, rule[cell].name, twin[cell].name) for cell in rule
                 if rule[cell] != twin[cell]],
                [(alu.outputs()["r0"], STONE, GLASS)])


class FaultTests(unittest.TestCase):

    #: A slice's torches that power the block over them, by that block.
    SLICE = {"k_c, in the chain": (0, 2, 4), "q's pad": (2, 3, 7),
             "k_x, in np": (4, 2, 8), "k_g": (5, 2, 9),
             "the lift of w": (7, 2, 13), "the carry's pad": (7, 3, 3),
             "the lamp's lift": (8, 4, 12)}
    HEAD = {"not carry, in nc_0": (7, 2, 4), "sub, lifted": (11, 2, 11)}
    TAIL = {"the carry, lifted": (0, 4, 4)}

    def declared(self, alu) -> dict:
        outputs = [alu._slice(cell, bit) for cell in self.SLICE.values()
                   for bit in range(alu.bits)]
        outputs += [alu._in_head(cell) for cell in self.HEAD.values()]
        outputs += self.TAIL.values()
        feeds = {alu.lamps[f"r{bit}"]: [alu._slice((8, 4, 14), bit)]
                 for bit in range(alu.bits)}
        feeds[alu.lamps["carry"]] = [alu.outputs()["carry"]]
        feeds[alu.lamps["zero"]] = [(1, 3, 14)]
        return {"outputs": outputs, "feeds": feeds}

    def test_it_keeps_every_rule_of_a_layout_with_no_dust(self):
        for bits in (1, 2, 8):
            alu = Alu(bits)
            with self.subTest(bits=bits):
                self.assertEqual(
                    logic.faults(alu.circuit(), **self.declared(alu)), ())

    def test_every_declaration_is_wanted(self):
        """With none of them made, each is a fault of its own."""
        alu = Alu(2)
        declared = self.declared(alu)
        self.assertEqual(
            sorted(fault.cell for fault in logic.faults(alu.circuit())),
            sorted([*declared["outputs"], *declared["feeds"]]))

    def test_each_a_lever_is_nearer_its_own_b_than_any_other(self):
        levers = Alu(8).levers

        def apart(one, other):
            return sum((a - b) ** 2 for a, b in zip(levers[one],
                                                    levers[other]))
        for bit in range(8):
            for row, across in ("ab", "ba"):
                near = sorted(range(8), key=lambda k: apart(
                    f"{row}{bit}", f"{across}{k}"))
                self.assertEqual(near[0], bit)
                self.assertLess(apart(f"{row}{bit}", f"{across}{near[0]}"),
                                apart(f"{row}{bit}", f"{across}{near[1]}"))

    def test_every_lever_is_seen_from_its_stand_and_every_lamp_from_all(self):
        for bits in (1, 3, 8):
            alu = Alu(bits)
            circuit = alu.circuit()
            for name, cell in alu.levers.items():
                with self.subTest(bits=bits, lever=name):
                    self.assertTrue(logic.sight(circuit, alu.stands[name],
                                                cell))
            stands = set(alu.stands.values()) if bits < 8 else {
                alu.stands["a0"], alu.stands["a7"], alu.stands["carry"]}
            for stand in stands | {alu.doorstep}:
                for name, cell in alu.lamps.items():
                    with self.subTest(bits=bits, lamp=name, stand=stand):
                        self.assertTrue(logic.sight(circuit, stand, cell))

    def test_a_b_lever_is_hidden_from_straight_in_front(self):
        """Which is why its stand is its ``a``'s."""
        alu = Alu(2)
        x, _up, _out = alu.levers["b0"]
        self.assertFalse(logic.sight(alu.circuit(), (x, -1, 16),
                                     alu.levers["b0"]))


class LengthTests(unittest.TestCase):

    def test_the_longest_way_is_a_line_in_the_width(self):
        for bits in range(1, Alu.MOST + 1):
            alu = Alu(bits)
            found = logic.longest(alu.circuit(), alu.levers.values(),
                                  alu.lamps.values())
            with self.subTest(bits=bits):
                self.assertEqual(found.ticks, Alu.longest(bits))
                self.assertEqual(found.ticks, Alu.HEAD + Alu.STEP * bits)
                self.assertEqual(found.elements, 31 + 4 * bits)
                self.assertEqual(Alu.settle(bits), found.ticks + 6)

    def test_most_is_the_widest_the_static_settle_follows(self):
        self.assertEqual(Alu.MOST, 8)
        self.assertLessEqual(31 + 4 * Alu.MOST, logic.SETTLED_ELEMENTS)
        self.assertGreater(31 + 4 * (Alu.MOST + 1), logic.SETTLED_ELEMENTS)
        self.assertLessEqual(max(Alu.SAMPLES), Alu.MOST)

    def test_the_measures_are_the_replays(self):
        for bits in range(1, Alu.MOST + 1):
            alu = Alu(bits)
            scenario = Scenario("ripple", alu.scenarios()[0].steps[
                :alu.scenarios()[0].steps.index(Use(alu.levers["b0"])) + 3])
            with self.subTest(bits=bits):
                self.assertEqual(replayed(alu.circuit(), scenario),
                                 ([], Alu.arithmetic(bits)))


class ShownTests(unittest.TestCase):

    def test_it_is_plain_arithmetic_at_eight_bits(self):
        alu = Alu(8)
        shown = alu.shown
        for a in (0, 1, 85, 127, 128, 170, 200, 255):
            for b in (0, 1, 7, 85, 128, 170, 255):
                with self.subTest(a=a, b=b):
                    self.assertEqual(shown(a, b), (
                        (a + b) % 256, a + b > 255, (a + b) % 256 == 0))
                    self.assertEqual(shown(a, b, sub=True), (
                        (a - b) % 256, a >= b, a == b))
                    for answer, levers in (
                            (a ^ b, {"carry": False}),
                            (a & b, {"carry": False, "xor": False,
                                     "and_": True}),
                            (a | b, {"carry": False, "and_": True}),
                            (a ^ b ^ 255, {"sub": True, "carry": False}),
                            (a & ~b, {"sub": True, "carry": False,
                                      "xor": False, "and_": True}),
                            ((a | ~b) & 255, {"sub": True, "carry": False,
                                              "and_": True}),
                            (0, {"carry": False, "xor": False})):
                        self.assertEqual(shown(a, b, **levers),
                                         (answer, False, answer == 0))

    def test_it_agrees_with_the_slice_a_bit_at_a_time(self):
        """At every setting of two bits, the odd ones too."""
        alu = Alu(2)
        names = list(alu.levers)
        for word in range(1 << len(names)):
            on = {name for bit, name in enumerate(names) if word >> bit & 1}
            self.assertEqual(alu._lit(on), expected(2, on), on)

    def test_a_setting_is_its_functions_levers_and_its_numbers(self):
        alu = Alu(3)
        self.assertEqual(alu.setting("add"), REST)
        self.assertEqual(alu.setting("subtract", 5, 2),
                         {"sub", "carry", "xor", "a0", "a2", "b1"})
        self.assertEqual(alu.setting("none", 0, 1), {"b0"})
        with self.assertRaisesRegex(NBTError, "functions are add, subtract"):
            alu.setting("nand")
        for bad in ((8, 0), (0, 8), (-1, 0), (True, 0), (1.0, 0)):
            with self.subTest(bad), self.assertRaisesRegex(
                    NBTError, "from 0 to 7"):
                alu.setting("add", *bad)


class SettleTests(unittest.TestCase):

    #: ``(bits, function, a, b)`` past the one bit ``BurnoutTests`` settles at
    #: every setting.
    DIRECTED = (
        (2, "add", 3, 1), (2, "add", 1, 1), (2, "subtract", 0, 1),
        (2, "subtract", 2, 2), (2, "xor", 3, 1), (2, "or", 2, 1),
        (2, "and", 3, 2), (3, "add", 7, 1), (3, "add", 2, 6),
        (3, "subtract", 4, 1), (3, "subtract", 1, 4), (3, "or", 5, 0),
        (8, "add", 255, 1), (8, "add", 85, 85), (8, "subtract", 0, 1),
        (8, "subtract", 200, 200), (8, "xor", 240, 60),
        (8, "and", 170, 255))

    def test_directed_settings(self):
        for bits, function, a, b in self.DIRECTED:
            alu = Alu(bits)
            on = alu.setting(function, a, b)
            with self.subTest(bits=bits, function=function, a=a, b=b):
                found = settled(alu, on)
                self.assertEqual(unknown_in(found), [])
                self.assertEqual(lamps_of(alu, found), expected(bits, on))

    def test_it_is_laid_at_rest(self):
        for bits in (1, 3, 8):
            for circuit in (Alu(bits).circuit(), Alu(bits).twin()):
                found = redstone.rest_state(view_of(circuit),
                                            list(circuit.blocks))
                with self.subTest(circuit.name):
                    self.assertEqual((found.faults, found.unjudged,
                                      found.jammed), ((), (), ()))

    def unreached(self, circuit):
        return [(each.net, each.kind) for each in redstone.unreached(
            view_of(circuit),
            [(net.name, net.sources, net.sinks) for net in circuit.nets],
            cells=list(circuit.blocks))]

    def test_its_nets_are_reached_and_judged_at_the_widest(self):
        for bits in (1, Alu.MOST):
            with self.subTest(bits=bits):
                self.assertEqual(self.unreached(Alu(bits).circuit()), [])

    def test_the_twins_are_not(self):
        """``zero`` with ``r0``: ``a0`` darkens the zero lamp through the very
        block the twin breaks."""
        self.assertEqual(self.unreached(Alu(1).twin()),
                         [("r0", "unreached"), ("zero", "unreached")])

    def test_a_b_lever_reaches_its_lamp_too(self):
        alu = Alu(3)
        for bit in range(3):
            found = settled(alu, REST | {f"b{bit}"})
            self.assertEqual({name for name, lit in lamps_of(
                alu, found).items() if lit}, {f"r{bit}"})


class WalkTests(unittest.TestCase):

    def reads(self, alu):
        """The settings a scenario reads, in order, each read checked to be of
        every lamp."""
        (scenario,) = alu.scenarios()
        names = {cell: name for name, cell in alu.levers.items()}
        on, found, together = set(REST), [], 0
        steps = list(scenario.steps)
        self.assertEqual(steps[:2], [Snapshot("rest"), Wake(changes=0)])
        self.assertEqual(steps[-1], Unchanged(
            "rest", block_entities=True, name="restored"))
        index = 2
        while index < len(steps) - 1:
            step = steps[index]
            if isinstance(step, Use):
                on ^= {names[step.at]}
                index += 1
                continue
            if isinstance(step, Wait):
                self.assertEqual(step.ticks, Alu.settle(alu.bits))
                index += 1
                continue
            if step.name:
                self.assertEqual(steps[index:index + 2], [
                    Expect(alu.lamps[lamp], {"lit": "true"},
                           within=Alu.longest(alu.bits), name=measure)
                    for measure, lamp in (("ripple", "carry"),
                                          ("zero", "zero"))])
                index += 2
                continue
            want = expected(alu.bits, on)
            self.assertEqual(
                steps[index:index + len(want)],
                [Expect(alu.lamps[name], {"lit": str(lit).lower()})
                 for name, lit in want.items()])
            found.append(frozenset(on))
            index += len(want)
        return found

    def test_the_frame_of_each(self):
        for bits in Alu.SAMPLES:
            alu = Alu(bits)
            with self.subTest(bits=bits):
                found = self.reads(alu)
                ones = frozenset(f"a{bit}" for bit in range(bits))
                self.assertEqual(found[:4], [
                    REST, REST | ones, REST | ones | {"b0"}, REST])
                self.assertEqual(found[-1], REST)
                self.assertEqual(
                    [step.name for step in alu.scenarios()[0].steps
                     if isinstance(step, Expect) and step.name],
                    ["ripple", "zero"])

    def test_one_bit_walks_every_setting_one_lever_a_step(self):
        walk = self.reads(Alu(1))[3:]
        self.assertEqual(len(walk), 65)
        self.assertEqual(len(set(walk)), 64)
        for before, after in zip(walk, walk[1:]):
            self.assertEqual(len(before ^ after), 1)

    def pairs(self, walk, function):
        levers = set(Alu.FUNCTIONS[function])
        return {on - levers for on in walk
                if on & set(FUNCTION_LEVERS) == levers}

    def test_two_bits_walk_every_pair_under_five_functions(self):
        walk = self.reads(Alu(2))[3:]
        self.assertEqual(len(walk) - 1, 5 * 16 + 8)
        for before, after in zip(walk, walk[1:]):
            self.assertEqual(len(before ^ after), 1)
        for function in ("add", "subtract", "xor", "or", "and"):
            self.assertEqual(len(self.pairs(walk, function)), 16, function)

    def test_three_bits_walk_160_steps_or_328(self):
        alu = Alu(3)
        walk = self.reads(alu)[3:]
        self.assertEqual(len(walk) - 1, 160)
        for function, count in (("add", 64), ("subtract", 64), ("xor", 8),
                                ("or", 8), ("and", 8)):
            self.assertEqual(len(self.pairs(walk, function)), count, function)
        self.assertEqual(len(alu.table(exhaustive=True)), 328)
        self.assertEqual(alu.scenarios(exhaustive=False), alu.scenarios())

    def test_eight_bits_walk_the_directed_vectors(self):
        alu = Alu(8)
        walk = self.reads(alu)[4:]
        self.assertEqual(len(walk), 30)
        self.assertEqual(tuple(walk), alu.vectors())
        for function in ("add", "subtract", "xor", "or", "and"):
            zero = [not any(lit for name, lit in expected(8, on).items()
                            if name[0] == "r")
                    for on in walk
                    if on & set(FUNCTION_LEVERS)
                    == set(Alu.FUNCTIONS[function])]
            self.assertIn(True, zero, function)
            self.assertIn(False, zero, function)

    def test_every_read_holds_in_the_replay(self):
        for bits in range(1, Alu.MOST + 1):
            alu = Alu(bits)
            for exhaustive in (False, True) if bits == 3 else (False,):
                (scenario,) = alu.scenarios(exhaustive=exhaustive)
                with self.subTest(bits=bits, exhaustive=exhaustive):
                    self.assertEqual(replayed(alu.circuit(), scenario),
                                     ([], Alu.arithmetic(bits)))

    def test_the_twin_fails_first_where_it_says(self):
        for bits in (1, 3):
            alu = Alu(bits)
            (scenario,) = alu.scenarios()
            failed, _measures = replayed(alu.twin(), scenario)
            self.assertEqual(failed[0], alu.twin_read())
            self.assertEqual(scenario.steps[failed[0]],
                             Expect(alu.lamps["r0"], {"lit": "true"}))
        # every a lever on, the first thing any walk does
        self.assertEqual(Alu(1).twin_read(), 7)

    def test_the_cases_are_the_four_widths_and_the_twin(self):
        found = [(case[0], case[3]) for bits in range(1, Alu.MOST + 1)
                 for case in Alu(bits).cases()]
        self.assertEqual(found, [
            ("alu_1", "pass"), ("alu_1_twin", "fail"), ("alu_2", "pass"),
            ("alu_3", "pass"), ("alu_8", "pass")])
        alu = Alu(1)
        self.assertIs(alu.cases()[0][1], alu.circuit())
        self.assertIs(alu.cases()[1][1], alu.twin())

    def test_they_compile_through_the_probe_and_none_is_positional(self):
        for bits in (1, 2):
            for name, circuit, scenarios, expect in Alu(bits).cases():
                with self.subTest(name):
                    compiled = pm.compile_circuit_cases(
                        name, "alus", circuit, scenarios, expect=expect,
                        data_version=5141)
                    self.assertEqual(len(compiled), 8)
                    self.assertFalse(any(case.positional
                                         for case in compiled))

    def test_the_walks_past_their_widths_are_refused(self):
        with self.assertRaisesRegex(NBTError, "1 to 3 bits, not 4"):
            Alu(4).table()
        with self.assertRaisesRegex(NBTError, "1 to 3 bits, not 8"):
            Alu(8).scenarios(exhaustive=True)


class DrivenTests(unittest.TestCase):
    """One slice with no lever of its own: a block in place of each number's
    lever, driven as another machine would."""

    def driven(self):
        """The unit driven by stand-ins, and each port's new levers, each with
        whether it stands on while the port is off."""
        alu = Alu(1)
        gone = set(alu.levers.values())
        parts = {part.at: part for part in alu.circuit().parts
                 if part.at not in gone}

        def put(part):
            self.assertNotIn(part.at, parts)
            parts[part.at] = part

        def block(cell):
            parts.setdefault(cell, Part.block(cell, STONE, casing="line"))

        def fed(cell, step, on):
            """A lever, a diode and the cell, in a line along ``step``."""
            x, up, out = cell
            dx, dz = {"north": (0, 1), "east": (-1, 0)}[step]
            for far in (1, 2):
                block((x + far * dx, up - 1, out + far * dz))
            put(Part.repeater((x + dx, up, out + dz), toward=step,
                              powered=on))
            put(Part.lever((x + 2 * dx, up, out + 2 * dz), on="down",
                           powered=on))
            return (x + 2 * dx, up, out + 2 * dz)

        levers = {}
        for name, drive in alu.inputs().items():
            for cell in drive.on + drive.off:
                block(cell)
            if name == "b0":    # a torch under each, which inverts
                levers[name] = []
                for x, up, out in drive.on:
                    block((x, up - 2, out))
                    put(Part.torch((x, up - 1, out), on="down", lit=False))
                    put(Part.lever((x - 1, up - 2, out), on="east",
                                   powered=True))
                    levers[name].append((x - 1, up - 2, out))
                continue
            levers[name] = [
                fed(cell, "east" if name == "sub" else "north", name in REST)
                for cell in drive.on]
            for x, up, out in drive.off:
                self.assertEqual((x, up, out - 1), alu.levers[name])
                put(Part.torch((x, up, out - 1), on="south", lit=False))
                levers[name].append(fed((x, up, out), "north", True))
        return alu, Circuit(parts.values(), name="driven"), levers

    def read(self, alu, circuit, levers, on, but=None):
        """The lamps with every port as ``on`` has it, less the lever
        ``but``, which stays as laid."""
        view = view_of(circuit)
        found = redstone.settle(view, list(circuit.blocks), forced={
            cell: redstone.worked(view.state(cell)) for name in REST ^ on
            for cell in levers[name] if cell != but})
        self.assertEqual(unknown_in(found), [])
        return lamps_of(alu, found)

    def test_every_function_of_every_pair_reads_as_by_hand(self):
        alu, circuit, levers = self.driven()
        found = redstone.rest_state(view_of(circuit), list(circuit.blocks))
        self.assertEqual((found.faults, found.unjudged), ((), ()))
        for function in Alu.FUNCTIONS:
            for a, b in ((0, 0), (1, 0), (0, 1), (1, 1)):
                on = alu.setting(function, a, b)
                with self.subTest(function=function, a=a, b=b):
                    self.assertEqual(self.read(alu, circuit, levers, on),
                                     expected(1, on))

    def test_half_of_a_numbers_input_is_not_it(self):
        """Each number is read in two places, and either alone is wrong."""
        alu, circuit, levers = self.driven()
        for name in ("a0", "b0"):
            self.assertEqual(len(levers[name]), 2)
            for left_out in levers[name]:
                with self.subTest(name=name, left_out=left_out):
                    self.assertTrue(any(
                        self.read(alu, circuit, levers, on, left_out)
                        != expected(1, on)
                        for on in (REST | {name}, REST | {"a0", "b0"},
                                   REST | {"sub", name})))

    def test_its_outputs_are_strongly_powered_with_their_tops_free(self):
        alu = Alu(2)
        circuit = alu.circuit()
        outputs = alu.outputs()
        self.assertEqual(set(outputs), set(alu.lamps))
        for x, up, out in outputs.values():
            self.assertEqual(circuit.blocks[(x, up, out)].name, STONE)
            self.assertNotIn((x, up + 1, out), circuit.blocks)
            self.assertGreaterEqual(up, 3)
        entities = {cell: held.tag()
                    for cell, held in circuit.block_entities.items()}
        for function, a, b in (("add", 0, 0), ("add", 1, 1), ("add", 3, 1),
                               ("subtract", 1, 2), ("or", 1, 2)):
            on = alu.setting(function, a, b)
            found = settled(alu, on)
            tiles = dict(entities)
            for cell, output in dict(found.outputs).items():
                tiles[cell] = type(circuit.block_entities[cell]).comparator(
                    output).tag()
            view = PlanView.of({**circuit.blocks, **found.states},
                               block_entities=tiles)
            want = expected(2, on)
            want["zero"] = not want["zero"]
            with self.subTest(function=function, a=a, b=b):
                self.assertEqual(
                    {name: redstone.strong_into(view, cell) == 15
                     for name, cell in outputs.items()}, want)


class WriteTests(MachineSceneCase):
    """``Builder.machine`` over two bits of it, the shipped tables patched
    empty, at ``proof="static"``."""

    def setUp(self):
        super().setUp()
        for name in ("VERDICTS", "PLAYED", "CLASSES", "TILINGS"):
            patcher = mock.patch.object(proven, name, {}, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_it_is_written_walked_and_verified(self):
        alu = Alu(2, "minecraft:smooth_stone")
        _, save = self.scene()
        placed = alu.turned(Frame((4, FLOOR, 8), "south"))
        self.assertEqual(alu.passage(placed, save), [])
        b = Builder(save)
        result = b.machine(placed, proof="static", dig=True,
                           doorstep=placed.world_cell(alu.doorstep))
        self.assertEqual(result.proof.level, "static")
        self.assertEqual(placed.verify(save, at_rest=True), [])
        self.assertEqual(alu.passage(placed, save), [])
        finished = b.finish()
        self.assertEqual(list(finished.machines_not_at_rest), [])

    def test_the_twin_is_refused(self):
        alu = Alu(1)
        _, save = self.scene()
        placed = alu.twin().turned(Frame((4, FLOOR, 8), "south"))
        with self.assertRaisesRegex(NBTError, "r0"):
            Builder(save).machine(placed, proof="static", dig=True,
                                  doorstep=placed.world_cell(alu.doorstep))

    def test_a_wall_across_its_front_is_named(self):
        alu = Alu(2)
        _, save = self.scene()
        placed = alu.turned(Frame((4, FLOOR, 8), "south"))
        x, y, z = placed.world_cell(alu.stands["a1"])
        save.fill((x + 1, y + 1, z), (x + 1, y + 2, z + 1), STONE)
        found = alu.passage(placed, save)
        self.assertEqual(len(found), 1)
        self.assertIn(f"to {(x, y, z)} and back, the stand of a1 and b1",
                      found[0])
        with self.assertRaisesRegex(NBTError, "passage reads a placed"):
            alu.passage(Alu(1).at(4, FLOOR, 8), save)

    def test_a_ledge_it_comes_down_and_not_back_up_is_named(self):
        # a whole block across both rows with a slab up to it on the
        # doorstep's side alone: a walk with no jump steps down off it onto
        # the stand's own floor, reaches it and cannot come home
        alu = Alu(2)
        _, save = self.scene()
        placed = alu.turned(Frame((4, FLOOR, 8), "south"))
        x, y, z = placed.world_cell(alu.stands["a1"])
        self.assertGreater(placed.world_cell(alu.stands["a0"])[0], x + 3)
        slab = "minecraft:stone_slab[type=bottom]"
        save.fill((x + 2, y + 1, z), (x + 2, y + 1, z + 1), STONE)
        save.fill((x + 3, y + 1, z), (x + 3, y + 1, z + 1), slab)
        found = alu.passage(placed, save)
        self.assertEqual(len(found), 1)
        self.assertIn(f"to {(x, y, z)} and back, the stand of a1 and b1",
                      found[0])
        # a slab on its other side too is the way home, and nothing else
        # was wrong: the stand was reached all along
        save.fill((x + 1, y + 1, z), (x + 1, y + 1, z + 1), slab)
        self.assertEqual(alu.passage(placed, save), [])


class ValueTests(unittest.TestCase):

    def test_bits_are_1_to_most(self):
        self.assertEqual(Alu().bits, 8)
        self.assertEqual(Alu(), Alu(8, STONE))
        for bad in (0, -1, Alu.MOST + 1, 64):
            with self.subTest(bad), self.assertRaises(NBTError) as caught:
                Alu(bad)
            self.assertIn("1 to 8 bits wide", str(caught.exception))
            self.assertIn("does not chain two units", str(caught.exception))
        for bad in (True, 3.0, "3", None):
            with self.subTest(bad), self.assertRaises(TypeError):
                Alu(bad)
        for asked in (Alu.longest, Alu.settle, Alu.arithmetic):
            with self.assertRaises(NBTError):
                asked(Alu.MOST + 1)

    def test_any_conducting_line_casing(self):
        for casing in (STONE, "minecraft:stone_bricks",
                       "minecraft:smooth_stone", "minecraft:oak_planks"):
            with self.subTest(casing):
                alu = Alu(1, casing)
                self.assertEqual(alu.casing, BlockState(casing))
                self.assertEqual(
                    {part.role for part in alu.circuit().parts
                     if part.kind == "block"}, {"line"})
                self.assertEqual(
                    sum(state.name == casing
                        for state in alu.circuit().blocks.values()),
                    sum(part.kind == "block"
                        for part in alu.circuit().parts))

    def test_a_casing_that_cannot_play_it_is_refused(self):
        for casing, words in ((GLASS, "must conduct"),
                              ("minecraft:respawn_anchor", "analog signal"),
                              ("minecraft:chest", "casing"),
                              ("minecraft:stone_slab", "casing")):
            with self.subTest(casing), self.assertRaisesRegex(NBTError, words):
                Alu(1, casing)
        for casing in (None, FROM_PALETTE, Mix([(STONE, 1)]),
                       Material(STONE), 7):
            with self.subTest(casing=casing), self.assertRaises(TypeError):
                Alu(1, casing)

    def test_it_is_a_value(self):
        alu = Alu(3)
        self.assertEqual(alu, Alu(3))
        self.assertEqual(hash(alu), hash(Alu(3)))
        self.assertNotEqual(alu, Alu(2))
        self.assertNotEqual(alu, Alu(3, "minecraft:andesite"))
        self.assertNotEqual(alu, "alu")
        self.assertIs(copy.copy(alu), alu)
        self.assertIs(copy.deepcopy(alu), alu)
        self.assertEqual(pickle.loads(pickle.dumps(alu)), alu)
        for change in (lambda: setattr(alu, "bits", 4),
                       lambda: delattr(alu, "_bits")):
            with self.assertRaises(AttributeError):
                change()
        self.assertEqual(repr(alu), "<Alu bits=3 casing=minecraft:stone>")

    def test_what_it_says_of_itself(self):
        alu = Alu(8)
        said = alu.describe()
        self.assertIn("from 0 to 255", said)
        self.assertIn("wait 7 seconds", said)
        self.assertIn(f"settled {Alu.settle(8)} game ticks", said)
        self.assertIn("burns out", said)
        self.assertIn("no borrow", said)
        self.assertNotIn("\n", alu.use())
        self.assertIn("wait 7 seconds", alu.use())
        # the words are the layout's: b is to the right of its a, and the
        # function lever nearest the numbers subtracts
        levers = alu.levers
        self.assertGreater(levers["b0"][0], levers["a0"][0])
        self.assertLess(levers["b0"][1], levers["a0"][1])
        self.assertEqual(min(FUNCTION_LEVERS, key=lambda name: levers[name]),
                         "sub")


if __name__ == "__main__":
    unittest.main()
