"""Tests for craft.build.machines.locks: ``CombinationLock``, the core set's
lock, and its twin.

A combination lock is one tumbler: a dial frame and a key frame, each read
by a comparator through a block, two comparators in subtract mode facing
one block from north and south, each fed the other frame's signal at its
side by a way of relaying comparators round that block, and a torch on it
lighting a lamp where the two frames stand at the same turn. No step of the
game's test server turns a frame, so each (dial, key) pair is a layout of
its own, and the rule is asked as a truth table. What it lays is written
out here literally -- its cells for every pair, from the design's table and
again from the prototype that ran in the game, its rest values by the
rule's arithmetic, its ports, its cases and scenario -- never read back
from the code under test.

* ``RuleTests`` hold the rule's cells to the design's table, cell for cell,
  and to the prototype's layout at all 64 pairs and the twin; its ports,
  holdings, box, casing marks, and its pinned layout digests.
* ``ArithmeticTests`` hold every rest value to the rule's arithmetic at all
  64 pairs, and to the static signal model's own reading of the layout:
  ``redstone.comparator_output`` agrees with every comparator but the two
  readers, which are ``Unknown``, and ``rest_state`` finds nothing to fault
  and leaves only the two readers unjudged, unplaced and in all eight
  frames.
* ``TwinTests`` hold the twin: the relay at (-1, 1, 1) turned round, every
  other difference a rest value it moves, standing at its own rest.
* ``CaseTests`` hold the cases the probe runs: eighteen, their ids, their
  scenarios step for step, their expectations, and the digests -- each
  pair its own layout, and every pair outside the seventeen another.
* ``WriteTests`` write it on the stone scene at ``run`` under verdicts made
  for the test, with exactly the two readers left unjudged, and refuse it
  with none, at the default proof and at ``proof="static"`` alike.
* ``RefusalTests`` and ``ValueTests`` hold what it refuses as it is made,
  and its value semantics.
"""

from __future__ import annotations

import copy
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
from heaton_voxel.craft.build.machines import proven  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    HAND, Circuit, Port)
from heaton_voxel.craft.build.machines.locks import CombinationLock  # noqa: E402
from heaton_voxel.craft.build.machines.parts import Part  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    Expect, Scenario, Snapshot, Unchanged, Wait, Wake)
from heaton_voxel.craft.contents import Contents, Occupant, Stack  # noqa: E402
from heaton_voxel.craft.errors import IllegalBlock, Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.style import FROM_PALETTE, Material, Mix  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase, regions  # noqa: E402

STONE = "minecraft:stone"
STICK = "minecraft:stick"

#: The eight frames, turn by turn, unmirrored then mirrored.
FRAMES = tuple((facing, mirrored) for mirrored in (False, True)
               for facing in ("south", "west", "north", "east"))

#: Every (dial, key) pair a lock is written at.
ALL_PAIRS = tuple((dial, key) for dial in range(8) for key in range(8))

#: The seventeen pairs the cases run, in their order: equal at 0, 3 and 7,
#: then every adjacent pair both ways.
PAIRS = ((0, 0), (3, 3), (7, 7), (0, 1), (1, 0), (1, 2), (2, 1), (2, 3),
         (3, 2), (3, 4), (4, 3), (4, 5), (5, 4), (5, 6), (6, 5), (6, 7),
         (7, 6))

#: The pairs the prototype ran at in the game on 2026-11-30, and its twin
#: at (0, 0): ``(dial, key, twin)``.
PROTOTYPE_RAN = ((0, 0, False), (3, 3, False), (7, 7, False),
                 (0, 1, False), (1, 0, False), (3, 4, False), (4, 3, False),
                 (6, 7, False), (7, 6, False), (0, 7, False), (7, 0, False),
                 (0, 0, True))

#: The eighteen case ids, in their order.
CASE_IDS = (
    "combination_lock_d0_k0", "combination_lock_d3_k3",
    "combination_lock_d7_k7", "combination_lock_d0_k1",
    "combination_lock_d1_k0", "combination_lock_d1_k2",
    "combination_lock_d2_k1", "combination_lock_d2_k3",
    "combination_lock_d3_k2", "combination_lock_d3_k4",
    "combination_lock_d4_k3", "combination_lock_d4_k5",
    "combination_lock_d5_k4", "combination_lock_d5_k6",
    "combination_lock_d6_k5", "combination_lock_d6_k7",
    "combination_lock_d7_k6", "combination_lock_twin")

#: The comparators of the design's table (section 4.4): ``(cell, the side
#: its signal leaves by, mode, which value it rests at)``.
TABLE_COMPARATORS = (
    ((0, 1, -3), "south", "compare", "a"),
    ((0, 1, -1), "south", "subtract", "a-b"),
    ((0, 1, 3), "north", "compare", "b"),
    ((0, 1, 1), "north", "subtract", "b-a"),
    ((-1, 1, -2), "west", "compare", "a"),
    ((-2, 1, -1), "south", "compare", "a"),
    ((-2, 1, 0), "south", "compare", "a"),
    ((-1, 1, 1), "east", "compare", "a"),
    ((1, 1, 2), "east", "compare", "b"),
    ((2, 1, 1), "north", "compare", "b"),
    ((2, 1, 0), "north", "compare", "b"),
    ((1, 1, -1), "west", "compare", "b"),
)

#: The casing cells at eye level in the design's table: X, the block each
#: frame hangs on, Na and Nb, and the four corners.
TABLE_BLOCKS = ((0, 1, 0), (0, 1, -4), (0, 1, -2), (0, 1, 4), (0, 1, 2),
                (-2, 1, -2), (-2, 1, 1), (2, 1, 2), (2, 1, -1))

#: The game's ``facing`` of a comparator whose signal leaves by a side: its
#: input side, the opposite one.
FACING = {"north": "south", "south": "north", "east": "west",
          "west": "east"}

#: The readers, the twin's relay, and the south subtracting comparator.
DIAL_READER, KEY_READER = (0, 1, -3), (0, 1, 3)
TWIN_RELAY = (-1, 1, 1)
SOUTH_SUBTRACTOR = (0, 1, 1)
X, TORCH, LAMP = (0, 1, 0), (0, 2, 0), (0, 3, 0)

#: The layout digests of the sample at (0, 0) and of its twin: a change to
#: either is a new layout, which reruns the family in the game.
SAMPLE_DIGEST = ("a341e9ed7f19d0e9c3a69b0d0e6a77883c5e01e7edf76e6e978c6"
                 "dacb93a438d")
TWIN_DIGEST = ("580eb4f80c80e89e706dbfb1b57823830739c020673d96796640d3e9"
               "1940915d")

DATA_VERSION = proven.DATA_VERSION


def lock(dial=0, key=0, casing=STONE) -> CombinationLock:
    return CombinationLock(dial, key, casing=casing)


def rest_values(dial: int, key: int, twin: bool = False) -> dict:
    """The rule's arithmetic, written out: each comparator's rest output,
    by the design's table, ``a = dial + 1`` and ``b = key + 1``; for the
    twin, its turned relay at 0 and the south subtracting comparator at
    ``b``."""
    a, b = dial + 1, key + 1
    value = {"a": a, "b": b, "a-b": max(a - b, 0), "b-a": max(b - a, 0)}
    found = {cell: value[which] for cell, _, _, which in TABLE_COMPARATORS}
    if twin:
        found[TWIN_RELAY] = 0
        found[SOUTH_SUBTRACTOR] = b
    return found


def table_cells(dial: int, key: int, twin: bool = False) -> dict:
    """The design's table as block states, ``{local cell: state text}``,
    written out from section 4.4 alone."""
    outputs = rest_values(dial, key, twin)
    cells = {cell: STONE for cell in TABLE_BLOCKS}
    for cell, toward, mode, _ in TABLE_COMPARATORS:
        if twin and cell == TWIN_RELAY:
            toward = "west"
        powered = "true" if outputs[cell] > 0 else "false"
        cells[cell] = (f"minecraft:comparator[facing={FACING[toward]},"
                       f"mode={mode},powered={powered}]")
        cells[(cell[0], 0, cell[2])] = STONE
    lit = "true" if dial == key and not twin else "false"
    cells[TORCH] = f"minecraft:redstone_torch[lit={lit}]"
    cells[LAMP] = f"minecraft:redstone_lamp[lit={lit}]"
    return cells


def prototype(dial, key, name="combination lock", twin=False) -> Circuit:
    """``lock()`` of the design's ``proto/small.py``, the layout that ran in
    the game at eleven pairs on 2026-11-30, as it stands there."""
    a, b = dial + 1, key + 1
    ab, ba = max(a - b, 0), (b if twin else max(b - a, 0))
    same = ab == 0 and ba == 0
    parts = []

    def comp(at, toward, out, mode="compare"):
        parts.append(Part.comparator(at, toward=toward, mode=mode,
                                     powered=out > 0, output=out))
        parts.append(Part.block((at[0], 0, at[2]), STONE, casing="line"))

    def block(at):
        parts.append(Part.block(at, STONE))
    for at in [X, (0, 1, -2), (0, 1, 2), (-2, 1, -2), (-2, 1, 1), (2, 1, 2),
               (2, 1, -1), (0, 1, -4), (0, 1, 4)]:
        block(at)
    comp((0, 1, -3), "south", a)
    comp((0, 1, 3), "north", b)
    comp((0, 1, -1), "south", ab, "subtract")
    comp((0, 1, 1), "north", ba, "subtract")
    comp((-1, 1, -2), "west", a)
    comp((-2, 1, -1), "south", a)
    comp((-2, 1, 0), "south", a)
    if twin:
        comp((-1, 1, 1), "west", 0)
    else:
        comp((-1, 1, 1), "east", a)
    comp((1, 1, 2), "east", b)
    comp((2, 1, 1), "north", b)
    comp((2, 1, 0), "north", b)
    comp((1, 1, -1), "west", b)
    parts.append(Part.torch(TORCH, on="down", lit=same))
    parts.append(Part.lamp(LAMP, lit=same))
    parts.append(Part.frame((0, 1, -5), on="south", item=Stack(STICK),
                            turns=dial))
    parts.append(Part.frame((0, 1, 5), on="north", item=Stack(STICK),
                            turns=key))
    return Circuit(parts, name=name,
                   ports=[Port("dial", (0, 1, -5), "north", HAND,
                               stand=(0, -1, -6)),
                          Port("key", (0, 1, 5), "south", HAND,
                               stand=(0, -1, 6))])


def texts(cells) -> dict:
    return {cell: str(state) for cell, state in cells.items()}


def view_of(circuit) -> PlanView:
    """``circuit`` as the writer's static checks read a plan alone: its
    blocks, and its block entities and entities as the game is given them
    at the shipped table's DataVersion, each entity at its cell."""
    return PlanView.of(
        dict(circuit.blocks),
        block_entities={cell: held.nbt(DATA_VERSION)
                        for cell, held in circuit.block_entities.items()},
        entities=[occupant.nbt(DATA_VERSION, cell=cell)
                  for cell, occupant in circuit.occupants.items()])


def placed_view(placed) -> PlanView:
    """``placed`` as :func:`view_of` reads it, at its world cells."""
    return PlanView.of(
        placed.world_cells(),
        block_entities={cell: held.nbt(DATA_VERSION)
                        for cell, held in placed.world_block_entities().items()},
        entities=[occupant.nbt(DATA_VERSION, cell=cell)
                  for cell, occupant in placed.world_entities().items()])


def lock_verdicts(rule: CombinationLock, frames=FRAMES) -> dict:
    """A verdict table as a run of the game would ship one for ``rule``'s
    circuit: a pass of its scenario at each of the eight frames, at every
    site -- it holds no dust and no piston, so no verdict of it is
    positional -- each pinned to the turned layout's own placed digest, or
    at each of ``frames``. No number of the game's is in it."""
    made = rule.circuit()
    scenario, = rule.scenarios()
    found = []
    for facing, mirrored in frames:
        turned = made.turned(Frame((0, 0, 0), facing, mirrored=mirrored))
        found.append(proven.Verdict(
            facing=facing, mirrored=mirrored, outcome="pass",
            classes=proven.ALL_CLASSES, seams=frozenset(), positional=False,
            scenarios=(scenario.name,), scenario_digests=(scenario.digest(),),
            failed=None,
            rule=f"combination_lock_d{rule.dial}_k{rule.key}",
            family="locks", placed=turned.placed_digest(),
            deterministic=True, launches=2, repeats=5,
            game=proven.GAME_VERSION, data_version=DATA_VERSION))
    return {made.layout_digest(): tuple(found)}


class RuleTests(unittest.TestCase):

    def test_its_cells_are_the_designs_table_at_every_pair(self):
        for dial, key in ALL_PAIRS:
            with self.subTest(dial=dial, key=key):
                self.assertEqual(texts(lock(dial, key).circuit().blocks),
                                 table_cells(dial, key))

    def test_its_layout_is_the_prototypes_where_the_game_ran_it(self):
        """At the eleven pairs the prototype ran at and its twin at (0,
        0): the same blocks, block entities, frames and layout digest."""
        for dial, key, twin in PROTOTYPE_RAN:
            rule = lock(dial, key)
            mine = rule.twin() if twin else rule.circuit()
            theirs = prototype(dial, key, twin=twin)
            with self.subTest(dial=dial, key=key, name=mine.name):
                self.assertEqual(dict(mine.blocks), dict(theirs.blocks))
                self.assertEqual(dict(mine.block_entities),
                                 dict(theirs.block_entities))
                self.assertEqual(dict(mine.occupants), dict(theirs.occupants))
                self.assertEqual(mine.layout_digest(), theirs.layout_digest())

    def test_its_frames_hang_where_the_table_says_turned_dial_and_key(self):
        for dial, key in ((0, 0), (3, 4), (7, 2)):
            with self.subTest(dial=dial, key=key):
                self.assertEqual(dict(lock(dial, key).circuit().occupants), {
                    (0, 1, -5): Occupant.item_frame(Stack(STICK), on="south",
                                                    rotation=dial),
                    (0, 1, 5): Occupant.item_frame(Stack(STICK), on="north",
                                                   rotation=key)})

    def test_thirty_five_blocks_twelve_block_entities_two_frames(self):
        circuit = lock(3, 4).circuit()
        self.assertEqual(len(circuit.blocks), 35)
        self.assertEqual(len(circuit.block_entities), 12)
        self.assertEqual(len(circuit.occupants), 2)
        self.assertEqual(circuit.at(0, 63, 0).box(),
                         ((-2, 64, -5), (2, 67, 5)))

    def test_its_ports_and_no_net_and_no_volume(self):
        circuit = lock().circuit()
        self.assertEqual(dict(circuit.ports), {
            "dial": Port("dial", (0, 1, -5), "north", HAND, (0, -1, -6)),
            "key": Port("key", (0, 1, 5), "south", HAND, (0, -1, 6)),
            "out": Port("out", (0, 3, 0), "up", "power_out", None)})
        self.assertEqual(tuple(circuit.nets), ())
        self.assertEqual(dict(circuit.volume), {})

    def test_every_casing_cell_is_marked_in_the_role_line(self):
        circuit = lock().circuit()
        casing = sorted(part.at for part in circuit.parts
                        if part.kind == "block")
        self.assertEqual(len(casing), 21)
        for part in circuit.parts:
            if part.kind == "block":
                with self.subTest(cell=part.at):
                    self.assertTrue(part.casing)
                    self.assertEqual(part.role, "line")
        self.assertEqual(
            casing,
            sorted(TABLE_BLOCKS + tuple((cell[0], 0, cell[2])
                                        for cell, _, _, _
                                        in TABLE_COMPARATORS)))

    def test_its_layout_digests_are_pinned(self):
        self.assertEqual(lock().circuit().layout_digest(), SAMPLE_DIGEST)
        self.assertEqual(lock().twin().layout_digest(), TWIN_DIGEST)

    def test_its_names(self):
        self.assertEqual(lock(3, 4).circuit().name,
                         "combination lock, dial 3, key 4")
        self.assertEqual(lock(3, 4).twin().name,
                         "combination lock, dial 3, key 4, a relay turned "
                         "round")

    def test_at_and_turned_place_the_circuit(self):
        rule = lock(2, 5)
        self.assertEqual(rule.at(4, 63, -7), rule.circuit().at(4, 63, -7))
        frame = Frame((4, 63, -7), "east", mirrored=True)
        self.assertEqual(rule.turned(frame), rule.circuit().turned(frame))
        self.assertIs(rule.circuit(), rule.circuit())
        self.assertIs(rule.twin(), rule.twin())


class ArithmeticTests(unittest.TestCase):

    def test_every_rest_value_is_the_rules_arithmetic_at_every_pair(self):
        for dial, key in ALL_PAIRS:
            circuit = lock(dial, key).circuit()
            outputs = rest_values(dial, key)
            with self.subTest(dial=dial, key=key):
                self.assertEqual(dict(lock(dial, key).outputs), outputs)
                self.assertEqual(lock(dial, key).opens, dial == key)
                self.assertEqual(
                    dict(circuit.block_entities),
                    {cell: Contents.comparator(out)
                     for cell, out in outputs.items()})
                for part in circuit.parts:
                    if part.kind == "comparator":
                        self.assertEqual(part.intent["output"],
                                         outputs[part.at])
                        self.assertEqual(part.intent["powered"],
                                         outputs[part.at] > 0)
                    elif part.kind in ("torch", "lamp"):
                        self.assertEqual(part.intent["lit"], dial == key)

    def test_the_model_works_out_every_output_but_the_two_readers(self):
        """``redstone.comparator_output`` over the plan with its block
        entities and its frames gives the stored output of every comparator
        but the two readers, which read an entity and so are ``Unknown``,
        within the 0 to 8 a frame can give; and ``rest_state`` faults
        nothing and leaves the two readers alone unjudged."""
        for dial, key in ALL_PAIRS:
            circuit = lock(dial, key).circuit()
            view = view_of(circuit)
            outputs = rest_values(dial, key)
            with self.subTest(dial=dial, key=key):
                for cell, out in outputs.items():
                    found = redstone.comparator_output(view, cell)
                    if cell in (DIAL_READER, KEY_READER):
                        self.assertIsInstance(found, redstone.Unknown)
                    else:
                        self.assertEqual(found, out, cell)
                rest = redstone.rest_state(view)
                self.assertEqual((rest.faults, rest.jammed), ((), ()))
                self.assertEqual([entry.cell for entry in rest.unjudged],
                                 [DIAL_READER, KEY_READER])

    def test_in_every_frame_it_stands_at_rest_but_its_two_readers(self):
        for dial, key in ((0, 0), (3, 4)):
            rule = lock(dial, key)
            for facing, mirrored in FRAMES:
                placed = rule.turned(Frame((0, 63, 0), facing,
                                           mirrored=mirrored))
                view = placed_view(placed)
                with self.subTest(dial=dial, key=key, facing=facing,
                                  mirrored=mirrored):
                    rest = redstone.rest_state(view)
                    self.assertEqual((rest.faults, rest.jammed), ((), ()))
                    self.assertEqual(
                        sorted(entry.cell for entry in rest.unjudged),
                        sorted([placed.world_cell(DIAL_READER),
                                placed.world_cell(KEY_READER)]))

    def test_with_its_frames_left_out_the_readers_are_faulted(self):
        """What the frames are for: without them each reader reads 0 and
        the model faults it stale, its stored output what a frame gives."""
        circuit = lock(3, 4).circuit()
        view = PlanView.of(
            dict(circuit.blocks),
            block_entities={cell: held.nbt(DATA_VERSION)
                            for cell, held in circuit.block_entities.items()})
        rest = redstone.rest_state(view)
        self.assertEqual(sorted(fault.cell for fault in rest.faults),
                         [DIAL_READER, KEY_READER])


class TwinTests(unittest.TestCase):

    @staticmethod
    def bare(state) -> tuple:
        """A state less its rest values, ``powered`` and ``lit``."""
        return (state.name, tuple(sorted(
            (key, value) for key, value in state.properties.items()
            if key not in ("powered", "lit"))))

    def test_it_turns_the_one_relay_and_moves_only_rest_values(self):
        for dial, key in ALL_PAIRS:
            rule = lock(dial, key)
            mine, twin = rule.circuit().blocks, rule.twin().blocks
            with self.subTest(dial=dial, key=key):
                self.assertEqual(set(mine), set(twin))
                turned = [cell for cell in mine
                          if self.bare(mine[cell]) != self.bare(twin[cell])]
                self.assertEqual(turned, [TWIN_RELAY])
                self.assertEqual(
                    str(twin[TWIN_RELAY]),
                    "minecraft:comparator[facing=east,mode=compare,"
                    "powered=false]")
                moved = sorted(cell for cell in mine
                               if mine[cell] != twin[cell])
                expected = {TWIN_RELAY}
                if dial >= key:
                    expected.add(SOUTH_SUBTRACTOR)
                if dial == key:
                    expected |= {TORCH, LAMP}
                self.assertEqual(moved, sorted(expected))
                self.assertEqual(texts(twin), table_cells(dial, key, True))
                self.assertEqual(
                    dict(rule.twin().block_entities),
                    {cell: Contents.comparator(out) for cell, out
                     in rest_values(dial, key, twin=True).items()})
                self.assertEqual(dict(rule.twin().occupants),
                                 dict(rule.circuit().occupants))

    def test_it_stands_at_its_own_rest(self):
        for dial, key in ALL_PAIRS:
            twin = lock(dial, key).twin()
            view = view_of(twin)
            with self.subTest(dial=dial, key=key):
                for cell, out in rest_values(dial, key, twin=True).items():
                    if cell not in (DIAL_READER, KEY_READER):
                        self.assertEqual(
                            redstone.comparator_output(view, cell), out, cell)
                rest = redstone.rest_state(view)
                self.assertEqual((rest.faults, rest.jammed), ((), ()))
                self.assertEqual([entry.cell for entry in rest.unjudged],
                                 [DIAL_READER, KEY_READER])


class CaseTests(unittest.TestCase):

    @staticmethod
    def scenario(lit: bool) -> Scenario:
        word = {"lit": "true" if lit else "false"}
        return Scenario("opens" if lit else "refuses", (
            Snapshot("rest"), Wake(), Wait(30), Expect(LAMP, word),
            Expect(TORCH, word), Unchanged("rest")))

    def test_its_scenario_step_for_step(self):
        self.assertEqual(lock(4, 4).scenarios(), (self.scenario(True),))
        self.assertEqual(lock(4, 5).scenarios(), (self.scenario(False),))
        self.assertEqual(lock(4, 5).scenarios()[0].digest(),
                         self.scenario(False).digest())

    def test_eighteen_cases_with_their_ids_scenarios_and_expectations(self):
        for rule in (lock(), lock(3, 4), lock(6, 1)):
            found = rule.cases()
            with self.subTest(rule=rule):
                self.assertEqual([case for case, _, _, _ in found],
                                 list(CASE_IDS))
                self.assertEqual(CombinationLock.PAIRS, PAIRS)
                for (case, circuit, scenarios, expect), pair in zip(
                        found, PAIRS):
                    self.assertEqual(circuit, lock(*pair).circuit())
                    self.assertEqual(scenarios,
                                     (self.scenario(pair[0] == pair[1]),))
                    self.assertEqual(expect, "pass")
                case, circuit, scenarios, expect = found[-1]
                self.assertEqual(circuit, lock().twin())
                self.assertEqual(scenarios, (self.scenario(True),))
                self.assertEqual(expect, "fail")
                self.assertIs(rule.cases(), found)

    def test_the_sample_at_its_own_pair_hands_over_its_own_circuit(self):
        rule = lock(3, 4)
        found = {case: circuit for case, circuit, _, _ in rule.cases()}
        self.assertIs(found["combination_lock_d3_k4"], rule.circuit())

    def test_every_case_is_its_own_layout(self):
        digests = [circuit.layout_digest()
                   for _, circuit, _, _ in lock().cases()]
        self.assertEqual(len(set(digests)), 18)

    def test_a_pair_outside_the_seventeen_is_another_layout(self):
        ran = {circuit.layout_digest() for _, circuit, _, _ in lock().cases()}
        outside = [pair for pair in ALL_PAIRS if pair not in PAIRS]
        self.assertEqual(len(outside), 47)
        for pair in outside:
            with self.subTest(pair=pair):
                self.assertNotIn(lock(*pair).circuit().layout_digest(), ran)

    def test_another_casing_is_another_layout(self):
        ran = {circuit.layout_digest() for _, circuit, _, _ in lock().cases()}
        for _, circuit, _, _ in lock(casing="minecraft:stone_bricks").cases():
            self.assertNotIn(circuit.layout_digest(), ran)


class WriteTests(MachineSceneCase):
    """``Builder.machine`` writing a lock on the stone scene, over patched
    verdict, play and class tables -- empty unless the test fills them, so
    no shipped verdict decides it -- in two frames, its frames' stands on
    the scene's floor and its walk from the dial's."""

    FRAMES = (Frame((20, FLOOR, 20), "south"),
              Frame((20, FLOOR, 20), "west", mirrored=True))

    def setUp(self):
        super().setUp()
        self.verdicts: dict = {}
        for name, table in (("VERDICTS", self.verdicts), ("PLAYED", {}),
                            ("CLASSES", {})):
            patcher = mock.patch.object(proven, name, table, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)

    @staticmethod
    def cells_named(result) -> list:
        """The unjudged lines of ``result`` that name a cell."""
        return [entry for entry in result.unjudged if entry.startswith("(")]

    def test_written_at_run_with_exactly_its_two_readers_unjudged(self):
        for dial, key in ((0, 0), (3, 4)):
            rule = lock(dial, key)
            self.verdicts.update(lock_verdicts(rule))
            for frame in self.FRAMES:
                with self.subTest(dial=dial, key=key, frame=frame):
                    _, save = self.scene()
                    b = Builder(save)
                    placed = rule.turned(frame)
                    result = b.machine(
                        placed, doorstep=placed.world_cell((0, -1, -6)))
                    self.assertEqual(result.proof.level, "run")
                    self.assertEqual(
                        (result.written, result.already, result.cleared,
                         result.block_entities, result.entities),
                        (35, 0, 0, 12, 2))
                    named = self.cells_named(result)
                    self.assertEqual(
                        sorted(entry.split(" minecraft:")[0]
                               for entry in named),
                        sorted(str(placed.world_cell(cell))
                               for cell in (DIAL_READER, KEY_READER)))
                    for entry in named:
                        self.assertIn("where the game looks for an item "
                                      "frame", entry)
                    self.assertEqual(
                        texts({cell: save.get_block(*cell).canonical()
                               for cell in placed.world_cells()}),
                        texts(placed.world_cells()))
                    self.assertEqual(placed.verify(save, at_rest=True), [])
                    report = b.finish()
                    self.assertEqual(report.machines, [])
                    self.assertEqual(report.machines_not_at_rest, [])

    def test_refused_at_the_default_proof_with_no_verdict(self):
        frame = self.FRAMES[0]
        directory, save = self.scene()
        b = Builder(save)
        placed = lock(3, 4).turned(frame)
        before = regions(directory)
        drawn = b.rng.getstate()
        with self.assertRaises(Refused) as caught:
            b.machine(placed, doorstep=placed.world_cell((0, -1, -6)))
        self.assertTrue(str(caught.exception).startswith(
            "machine 'combination lock, dial 3, key 4' has not been run in "
            "the game as it would stand here"), str(caught.exception))
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)

    def test_a_pair_outside_the_seventeen_is_static_beside_their_verdicts(
            self):
        for pair in PAIRS:
            self.verdicts.update(lock_verdicts(lock(*pair), FRAMES[:1]))
        _, save = self.scene()
        placed = lock(0, 2).turned(self.FRAMES[0])
        with self.assertRaises(Refused):
            Builder(save).machine(placed,
                                  doorstep=placed.world_cell((0, -1, -6)))

    def test_refused_at_proof_static_too_with_no_verdict(self):
        """A layout the game has not run counts every cell it leaves
        unjudged as a fault, so ``proof="static"`` refuses the lock as well
        -- a pair outside the seventeen beside their verdicts, and the lock
        with none at all -- naming a reader, and writes nothing."""
        for pair in PAIRS:
            self.verdicts.update(lock_verdicts(lock(*pair), FRAMES[:1]))
        for dial, key, filled in ((0, 2, True), (3, 3, False)):
            if not filled:
                self.verdicts.clear()
            with self.subTest(dial=dial, key=key, filled=filled):
                directory, save = self.scene()
                b = Builder(save)
                placed = lock(dial, key).turned(self.FRAMES[0])
                before = regions(directory)
                drawn = b.rng.getstate()
                with self.assertRaises(Refused) as caught:
                    b.machine(placed, doorstep=placed.world_cell((0, -1, -6)),
                              proof="static")
                said = str(caught.exception)
                self.assertTrue(said.startswith(
                    f"machine 'combination lock, dial {dial}, key {key}' "
                    f"would not be wired as its rule says"), said)
                self.assertIn("not judged, and the game has not run this "
                              "layout: ", said)
                self.assertIn("where the game looks for an item frame", said)
                self.assertNothingWritten(directory, save, b, before=before,
                                          drawn=drawn)


class RefusalTests(unittest.TestCase):

    def test_a_dial_or_a_key_out_of_range_or_no_whole_number(self):
        for bad in (-1, 8, 3.0, True, "3", None):
            for argument in ("dial", "key"):
                given = {"dial": 0, "key": 0, argument: bad}
                with self.subTest(argument=argument, bad=bad):
                    with self.assertRaises(NBTError) as caught:
                        CombinationLock(given["dial"], given["key"],
                                        casing=STONE)
                    self.assertEqual(
                        str(caught.exception),
                        f"CombinationLock's {argument} is a whole number "
                        f"from 0 to 7, the eighth turns its frame is written "
                        f"at, not {bad!r}")

    def test_a_casing_that_cannot_conduct(self):
        with self.assertRaises(NBTError) as caught:
            lock(casing="minecraft:glass")
        self.assertEqual(
            str(caught.exception),
            "CombinationLock refuses casing=minecraft:glass: it carries no "
            "signal, and each comparator reading a frame reads through it, "
            "each comparator powers the block in front of it, and the torch "
            "reads the block it stands on")

    def test_a_casing_a_comparator_reads_as_itself(self):
        """A respawn anchor conducts and plays the role ``line``, but a
        comparator reads its charges ahead of the power into it and of a
        frame behind it, so no reader or relay behind it reads the
        signal."""
        with self.assertRaises(NBTError) as caught:
            lock(casing="minecraft:respawn_anchor")
        self.assertEqual(
            str(caught.exception),
            "CombinationLock refuses casing=minecraft:respawn_anchor"
            "[charges=0]: a comparator reads an analog signal of it, which "
            "ComparatorBlock.getInputSignal takes ahead of the power into "
            "the block and of a frame hung behind it, so a reader or a relay "
            "behind it would read the block and not the signal")

    def test_a_casing_that_cannot_play_the_role_line(self):
        with self.assertRaises(NBTError) as caught:
            lock(casing="minecraft:sand")
        self.assertTrue(str(caught.exception).startswith(
            "CombinationLock refuses casing=minecraft:sand: "),
            str(caught.exception))

    def test_a_mix_and_a_material(self):
        for given, said in (
                (Mix([(STONE, 1), ("minecraft:cobblestone", 1)]),
                 "is a Mix, many blocks picked by position, not one state"),
                (Material("minecraft:stone_bricks"),
                 "is a Material, a family of blocks, not one state")):
            with self.subTest(given=given):
                with self.assertRaises(TypeError) as caught:
                    lock(casing=given)
                self.assertIn(said, str(caught.exception))

    def test_no_block_in_the_lock_s_own_words(self):
        """Refused before ``casing.keep`` is asked, whose words would offer
        a Mix or a Material the lock refuses."""
        for given in (7, ("minecraft:stone",)):
            with self.subTest(given=given):
                with self.assertRaises(TypeError) as caught:
                    lock(casing=given)
                self.assertEqual(
                    str(caught.exception),
                    f"CombinationLock's casing is a block -- an id, a "
                    f"BlockState or (name, properties) -- not {given!r}")

    def test_no_block(self):
        for given in (FROM_PALETTE, None, 7, ("minecraft:stone",)):
            with self.subTest(given=given):
                with self.assertRaises(TypeError):
                    lock(casing=given)
        with self.assertRaises(IllegalBlock):
            lock(casing="minecraft:stoen")

    def test_the_casings_it_takes(self):
        for given in (STONE, "minecraft:smooth_stone",
                      "minecraft:stone_bricks", "minecraft:oak_planks",
                      BlockState("minecraft:stone"), (STONE, {})):
            with self.subTest(given=given):
                self.assertIsInstance(lock(casing=given).casing, BlockState)


class ValueTests(unittest.TestCase):

    def test_equal_by_dial_key_and_casing(self):
        self.assertEqual(lock(3, 4), lock(3, 4, (STONE, {})))
        self.assertEqual(hash(lock(3, 4)), hash(lock(3, 4)))
        self.assertNotEqual(lock(3, 4), lock(4, 3))
        self.assertNotEqual(lock(3, 4), lock(3, 4, "minecraft:stone_bricks"))
        self.assertEqual(repr(lock(3, 4)),
                         "<CombinationLock dial=3 key=4 "
                         "casing=minecraft:stone>")

    def test_immutable_copied_as_itself_and_pickled_through_its_constructor(
            self):
        rule = lock(5, 2)
        with self.assertRaises(AttributeError):
            rule.dial = 1
        with self.assertRaises(AttributeError):
            del rule.key
        self.assertIs(copy.copy(rule), rule)
        self.assertIs(copy.deepcopy(rule), rule)
        again = pickle.loads(pickle.dumps(rule))
        self.assertEqual(again, rule)
        self.assertEqual(again.circuit().layout_digest(),
                         rule.circuit().layout_digest())


if __name__ == "__main__":
    unittest.main()
