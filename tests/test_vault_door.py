"""Tests for craft.build.machines.staged's ``VaultDoor``: a doorway two
leaves deep in a wall three thick, shut inner layer first and opened outer
layer first, by one lever through a cascade of repeaters, and its twin.

Each layer is PistonDoor's geometry at its own ``out``: four sticky pistons
pushing two leaves a side into a doorway two wide and two high. The node
under the lever feeds three ways: ``RA`` (delay 4) into the outer line,
``RB1`` (delay 1) and ``RB3`` + ``RB2`` (delay 4 + 4) ORed into the inner
line. The twin is ``RB2`` turned round. What it lays is written out here
literally -- its 109 cells by block, the states of its pistons, repeaters
and lever, its port, net, strokes and volume, its layout digests, its
scenario -- never read back from the code under test, so a change to any of
them, which reruns its family in the game, fails here by name.

Nothing here reads a shipped verdict: the writer's tests patch the verdict
tables with passes made for the test.

* ``RuleTests`` hold the rule as a value: its cells, its twin, its port,
  net, strokes, roles and volume, its refusals, its value semantics, its
  scenario step for step, and its arithmetic, a function of its repeater
  delays that puts the four stages in their order with each at-once check
  between them.
* ``SignalTests`` hold the layout settling by the static signal model in
  every frame: no piston powered at rest, all eight with the lever thrown,
  each line 14 down to 9; and the inner line held by the long way alone in
  the door and not in its twin.
* ``MotionTests`` hold the motion check, the rest model, and ``passage``.
* ``WriteTests`` hold ``Builder.machine`` writing it at ``run`` under
  patched verdicts, dug into the stone scene, in all eight frames, and
  ``verify`` holding it; and refusing it with none and at
  ``proof="static"``.
"""

from __future__ import annotations

import copy
import os
import pickle
import sys
import unittest
from collections import Counter
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft import redstone  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines import proven, staged  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    Net,
    Port,
    Stroke,
)
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    Expect,
    FRAMES,
    Scenario,
    Snapshot,
    Still,
    Unchanged,
    Use,
    Wake,
)
from heaton_voxel.craft.build.machines.staged import (  # noqa: E402
    VaultDoor,
    _arithmetic,
)
from heaton_voxel.craft.build.machines.standing import motion_check  # noqa: E402
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.style import FROM_PALETTE, Material, Mix  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase, regions  # noqa: E402

AIR = "minecraft:air"
STONE = "minecraft:stone"
SMOOTH = "minecraft:smooth_stone"
GLASS = "minecraft:glass"
WIRE = "minecraft:redstone_wire"


def door(casing=STONE, leaf=SMOOTH) -> VaultDoor:
    return VaultDoor(casing=casing, leaf=leaf)


DOOR = door()

#: The named cells, local (across, up, out), designed facing south, from
#: the design's table (DESIGN.md 4.2).
OUTER = ((0, 0, 0), (0, 1, 0), (1, 0, 0), (1, 1, 0))
INNER = ((0, 0, 2), (0, 1, 2), (1, 0, 2), (1, 1, 2))
PISTONS = {"outer_low_left": (-2, 0, 0), "outer_high_left": (-2, 1, 0),
           "outer_low_right": (3, 0, 0), "outer_high_right": (3, 1, 0),
           "inner_low_left": (-2, 0, 2), "inner_high_left": (-2, 1, 2),
           "inner_low_right": (3, 0, 2), "inner_high_right": (3, 1, 2)}
HOMES = {name: (-1 if cell[0] < 0 else 2, cell[1], cell[2])
         for name, cell in PISTONS.items()}
OUTER_HOMES = ((-1, 0, 0), (-1, 1, 0), (2, 0, 0), (2, 1, 0))
INNER_HOMES = ((-1, 0, 2), (-1, 1, 2), (2, 0, 2), (2, 1, 2))
LEVER, MOUNT, STAND = (-6, 2, -1), (-6, 2, 0), (-6, -1, -3)
NEAR, FAR = (0, -1, -2), (0, -1, 4)
RA, RB1, RB3, RB2 = (-4, 2, 0), (-4, 2, 2), (-3, 2, 4), (-3, 2, 3)
NODE = ((-5, 2, 0), (-5, 2, 1), (-5, 2, 2), (-5, 2, 3), (-5, 2, 4),
        (-5, 2, 5), (-4, 2, 5), (-3, 2, 5))
LINES = {out: tuple((a, 3, out) for a in range(-2, 4)) for out in (0, 2)}
POST_DUST = {0: (-3, 2, 0), 2: (-3, 2, 2)}
DUST = NODE + LINES[0] + LINES[2] + tuple(POST_DUST.values())


def under(cell):
    return (cell[0], cell[1] - 1, cell[2])


#: The casing that carries or stands under the signal: the lintels, the
#: posts, the lever's block, and the casing under the node and the
#: repeaters.
LINE = (tuple((a, 2, out) for out in (0, 2) for a in range(-2, 4))
        + tuple((-3, up, out) for out in (0, 2) for up in (0, 1))
        + (MOUNT,) + tuple(under(cell) for cell in NODE + (RA, RB1, RB3,
                                                            RB2)))
#: The casing that only stands: the sill, the vestibule's walls and its
#: ceiling.
COURSE = (tuple((a, -1, out) for a in range(-3, 4) for out in range(3))
          + tuple((a, up, 1) for a in (-3, -2, -1, 2, 3) for up in (0, 1))
          + tuple((a, 2, 1) for a in range(-2, 4)))
LEAVES = OUTER_HOMES + INNER_HOMES

#: The states the table names beyond a plain block.
STATES = {
    **{cell: "minecraft:sticky_piston[extended=false,facing=east]"
       for cell in PISTONS.values() if cell[0] < 0},
    **{cell: "minecraft:sticky_piston[extended=false,facing=west]"
       for cell in PISTONS.values() if cell[0] > 0},
    RA: "minecraft:repeater[delay=4,facing=west,locked=false,powered=false]",
    RB1: "minecraft:repeater[delay=1,facing=west,locked=false,powered=false]",
    RB3: ("minecraft:repeater[delay=4,facing=south,locked=false,"
          "powered=false]"),
    RB2: ("minecraft:repeater[delay=4,facing=south,locked=false,"
          "powered=false]"),
    LEVER: "minecraft:lever[face=wall,facing=north,powered=false]",
}

#: The clear cells: over each post's dust, then over the vestibule's
#: ceiling.
DUST_CUTS = ((-3, 3, 0), (-3, 3, 2))
CEILING_CLEAR = tuple((a, 3, 1) for a in range(-2, 4))

#: What the game's verdicts for it will be pinned to, and its twin's: the
#: digests of the prototype the first development run used, cell for cell.
LAYOUT_DIGEST = ("85c0db69256a3943b0f8ad9f2008994a"
                 "54b7277343edbc5b65deb1b8049063b3")
TWIN_DIGEST = ("115ce2070284fcc9e4fa9be94e621612"
               "e8c50b74d87c0842def98662a7ce0aa0")


def each(cells, name, *, block=SMOOTH, within=0):
    return tuple(Expect(cell, block=block, within=within,
                        name=name if index == 0 else None)
                 for index, cell in enumerate(cells))


def stages(leaf: str = SMOOTH) -> Scenario:
    """The door's one scenario, written out again by hand from the
    design's 4.2."""
    return Scenario("stages", (
        Snapshot("rest"), Wake(), Unchanged("rest"),
        Use(LEVER),
        *each(INNER, "inner_shut", block=leaf, within=8),
        *each(OUTER, "outer_waits", block=AIR),
        *each(OUTER, "outer_shut", block=leaf, within=16),
        Still(timeout=40, name="closed"),
        *(Expect(cell, {"extended": "true"}) for cell in PISTONS.values()),
        Snapshot("shut"),
        Use(LEVER),
        *each(OUTER, "outer_clear", block=AIR, within=16),
        *each(OUTER_HOMES, "outer_open", block=leaf, within=16),
        *each(INNER, "inner_held", block=leaf),
        *each(INNER, "inner_clear", block=AIR, within=24),
        *each(INNER_HOMES, "inner_open", block=leaf, within=24),
        Still(timeout=40),
        *(Expect(cell, block=leaf) for cell in OUTER_HOMES + INNER_HOMES),
        Unchanged("rest", name="restored"),
        Snapshot("back"),
    ))


def frames(origin=(0, 0, 0)):
    return [Frame(origin, facing, mirrored=mirrored)
            for facing, mirrored in FRAMES]


def measured(scenario) -> dict:
    """Each named step's index in ``scenario``."""
    return {step.name: index for index, step in enumerate(scenario.steps)
            if getattr(step, "name", None)}


class RuleTests(unittest.TestCase):

    def test_its_cells_are_the_designs_table(self):
        """109 blocks: 66 casing, 22 dust, 8 sticky pistons, 8 leaves, 4
        repeaters and a lever, each where the table puts it."""
        blocks = DOOR.circuit().blocks
        self.assertEqual(len(blocks), 109)
        self.assertEqual(Counter(state.name for state in blocks.values()),
                         Counter({STONE: 66, WIRE: 22,
                                  "minecraft:sticky_piston": 8, SMOOTH: 8,
                                  "minecraft:repeater": 4,
                                  "minecraft:lever": 1}))
        expected = dict.fromkeys(LINE + COURSE, STONE)
        self.assertEqual(len(expected), 66)
        expected.update(dict.fromkeys(DUST, WIRE))
        expected.update(dict.fromkeys(LEAVES, SMOOTH))
        expected.update({cell: text.split("[")[0]
                         for cell, text in STATES.items()})
        self.assertEqual({cell: state.name for cell, state in blocks.items()},
                         expected)
        for cell, text in STATES.items():
            self.assertEqual(str(blocks[cell]), text, cell)

    def test_its_layout_digests(self):
        self.assertEqual(DOOR.circuit().layout_digest(), LAYOUT_DIGEST)
        self.assertEqual(DOOR.twin().layout_digest(), TWIN_DIGEST)

    def test_the_twin_differs_in_rb2_alone_turned_round(self):
        made, twin = DOOR.circuit(), DOOR.twin()
        self.assertEqual([cell for cell in made.blocks
                          if made.blocks[cell] != twin.blocks.get(cell)],
                         [RB2])
        self.assertEqual(sorted(made.blocks), sorted(twin.blocks))
        self.assertEqual(str(twin.blocks[RB2]),
                         "minecraft:repeater[delay=4,facing=north,"
                         "locked=false,powered=false]")
        self.assertEqual((twin.ports, twin.nets, twin.volume, twin.strokes,
                          twin.casing, twin.roles),
                         (made.ports, made.nets, made.volume, made.strokes,
                          made.casing, made.roles))
        self.assertEqual((made.name, twin.name),
                         ("vault door", "vault door, a repeater turned "
                                        "round"))

    def test_its_port_net_strokes_and_roles(self):
        made = DOOR.circuit()
        self.assertEqual(dict(made.ports), {"switch": Port(
            "switch", LEVER, "north", "hand", stand=STAND)})
        net, = made.nets
        self.assertEqual((net.name, net.sources, sorted(net.sinks),
                          net.kind, net.level),
                         ("switch", (LEVER,), sorted(PISTONS.values()),
                          "signal", None))
        self.assertIsInstance(net, Net)
        self.assertEqual(sorted(made.strokes), sorted(
            Stroke(name, cell, (HOMES[name],), True)
            for name, cell in PISTONS.items()))
        self.assertEqual(made.roles, {**dict.fromkeys(LINE, "line"),
                                      **dict.fromkeys(COURSE, "course"),
                                      **dict.fromkeys(LEAVES, "leaf")})
        self.assertEqual(dict(VaultDoor.PISTONS), PISTONS)
        self.assertEqual(dict(VaultDoor.HOMES), HOMES)

    def test_its_volume(self):
        volume = dict(DOOR.circuit().volume)
        expected = dict.fromkeys(OUTER + INNER, "sweep")
        for a, u, _ in OUTER:
            for out in (-1, 1, 3):
                expected[(a, u, out)] = "access"
        expected.update(dict.fromkeys(DUST_CUTS + CEILING_CLEAR, "clear"))
        self.assertEqual(volume, expected)

    def test_the_clear_list_is_the_computed_cuts_and_the_ceiling(self):
        """Stone stood in each empty cell of the box grown by one, each
        dust's shape read again: the cells that change one are the two
        over the posts' dust, and the clear list is they and the six over
        the vestibule's ceiling."""
        blocks = dict(DOOR.circuit().blocks)
        dust = [cell for cell, state in blocks.items() if state.name == WIRE]
        base = PlanView.of(blocks)
        shapes = {cell: redstone._shaped(base, cell, blocks[cell])
                  for cell in dust}
        stone = BlockState(STONE)
        low = [min(cell[i] for cell in blocks) - 1 for i in range(3)]
        high = [max(cell[i] for cell in blocks) + 1 for i in range(3)]
        cuts = []
        for x in range(low[0], high[0] + 1):
            for y in range(low[1], high[1] + 1):
                for z in range(low[2], high[2] + 1):
                    cell = (x, y, z)
                    if cell in blocks:
                        continue
                    view = PlanView.of({**blocks, cell: stone})
                    if any(max(abs(a - b) for a, b in zip(cell, wire)) <= 1
                           and redstone._shaped(view, wire, blocks[wire])
                           != shapes[wire] for wire in dust):
                        cuts.append(cell)
        self.assertEqual(sorted(cuts), sorted(DUST_CUTS))
        self.assertEqual(VaultDoor.CLEAR, DUST_CUTS + CEILING_CLEAR)

    # -- what it takes and refuses -------------------------------------------

    def refused(self, words: str, error=NBTError, *args, **given):
        given.setdefault("casing", STONE)
        given.setdefault("leaf", SMOOTH)
        with self.assertRaises(error) as caught:
            VaultDoor(*args, **given)
        self.assertEqual(str(caught.exception), words)

    def test_it_is_built_two_layers_deep(self):
        self.assertEqual(VaultDoor(2, casing=STONE, leaf=SMOOTH), DOOR)
        self.assertEqual(DOOR.layers, 2)
        self.refused("VaultDoor is built 2 layers deep: a door 3 layers deep "
                     "has not been run in the game", NBTError, 3)
        for layers in (0, -1, True, 2.0, "2"):
            with self.subTest(layers=layers):
                self.refused(f"VaultDoor's layers is a whole number of 1 or "
                             f"more, the door's depth in leaves, not "
                             f"{layers!r}", NBTError, layers)

    def test_a_casing_that_carries_no_signal_is_refused_by_its_own_row(self):
        self.refused("VaultDoor refuses casing=minecraft:glass: it carries "
                     "no signal, and the lever's power must pass through the "
                     "block it hangs on to the node's dust, and each post's "
                     "and lintel's power from the dust on it to the pistons "
                     "beside and under it", casing=GLASS)

    def test_a_leaf_the_role_refuses_is_refused_in_the_roles_words(self):
        for leaf in ("minecraft:obsidian", "minecraft:honey_block",
                     "minecraft:sand"):
            with self.subTest(leaf=leaf):
                with self.assertRaises(NBTError) as caught:
                    VaultDoor(casing=STONE, leaf=leaf)
                self.assertTrue(str(caught.exception).startswith(
                    f"VaultDoor refuses leaf={leaf}: "), caught.exception)

    def test_a_palette_none_a_mix_a_material_or_no_block_is_refused(self):
        mix = Mix([(STONE, 1), ("minecraft:andesite", 1)])
        for argument in ("casing", "leaf"):
            for given in (FROM_PALETTE, None, mix, Material(STONE), 3):
                with self.subTest(argument=argument, given=given):
                    with self.assertRaises(TypeError):
                        VaultDoor(**{"casing": STONE, "leaf": SMOOTH,
                                     argument: given})

    def test_other_blocks_are_taken(self):
        made = door("minecraft:stone_bricks", GLASS)
        self.assertEqual((made.casing, made.leaf),
                         (BlockState("minecraft:stone_bricks"),
                          BlockState(GLASS)))
        self.assertNotEqual(made.circuit().layout_digest(), LAYOUT_DIGEST)

    def test_it_is_a_value(self):
        self.assertEqual(door(), DOOR)
        self.assertEqual(hash(door()), hash(DOOR))
        self.assertNotEqual(door(leaf=GLASS), DOOR)
        self.assertIs(copy.copy(DOOR), DOOR)
        self.assertIs(copy.deepcopy(DOOR), DOOR)
        self.assertEqual(pickle.loads(pickle.dumps(DOOR)), DOOR)
        self.assertEqual(repr(DOOR), "<VaultDoor 2 layers "
                                     "casing=minecraft:stone "
                                     "leaf=minecraft:smooth_stone>")
        with self.assertRaises(AttributeError):
            DOOR.casing = STONE
        self.assertIs(DOOR.circuit(), DOOR.circuit())
        self.assertIs(DOOR.twin(), DOOR.twin())

    def test_a_placement_is_the_circuits(self):
        frame = Frame((5, 70, 5), "west", mirrored=True)
        self.assertEqual(DOOR.turned(frame), DOOR.circuit().turned(frame))
        self.assertEqual(DOOR.at(5, 70, 5).world_cell((0, -1, 0)),
                         (5, 70, 5))

    # -- what the game is asked ----------------------------------------------

    def test_its_scenario_step_for_step(self):
        found, = DOOR.scenarios()
        self.assertEqual(found, stages())
        self.assertEqual(len(found.steps), 58)
        self.assertEqual(door(leaf=GLASS).scenarios(), (stages(GLASS),))
        self.assertIs(door(casing="minecraft:stone_bricks").scenarios()[0],
                      found)

    def test_its_poses_are_shut_and_back_alone(self):
        """No pose between stages: the only snapshots after a Still are
        ``shut`` and ``back``."""
        self.assertEqual(DOOR.scenarios()[0].poses(),
                         ((16, 25, "shut"), (47, 57, "back")))

    def test_its_cases(self):
        made = DOOR.cases()
        self.assertEqual([(case[0], case[3]) for case in made],
                         [("vault_door", "pass"),
                          ("vault_door_twin", "fail")])
        self.assertIs(made[0][1], DOOR.circuit())
        self.assertIs(made[1][1], DOOR.twin())
        self.assertEqual(made[0][2], (stages(),))
        self.assertEqual(made[1][2], (stages(),))

    # -- the arithmetic ------------------------------------------------------

    def test_its_arithmetic_is_a_function_of_its_delays(self):
        """Read off the circuit's own repeaters -- RA 4, RB1 1, RB3 and RB2
        4 each -- the arithmetic gives the stages at 4 and 10 shutting and
        10 and 18 opening, the doorways clearing at 8 and 16."""
        blocks = DOOR.circuit().blocks

        def delay(cell):
            return int(blocks[cell].properties["delay"])

        timing = _arithmetic(delay(RA), delay(RB1), delay(RB3) + delay(RB2))
        self.assertEqual(dict(timing), dict(VaultDoor.arithmetic()))
        self.assertEqual(dict(timing["stages"]), {
            "inner_shut": 4, "outer_shut": 10, "outer_clear": 8,
            "outer_open": 10, "inner_clear": 16, "inner_open": 18})
        self.assertEqual([tick for tick, _ in timing["shutting"]],
                         [2, 4, 8, 10, 16])
        self.assertEqual([tick for tick, _ in timing["opening"]],
                         [2, 8, 10, 16, 18])

    def test_the_arithmetic_gives_the_stage_order(self):
        """Shut, the inner layer before the outer; open, the outer before
        the inner -- and each at-once check of the scenario falls between
        them: the outer doorway still air when the inner layer is set down
        (its block event, which puts a moving piston there, comes at
        ``2 RA``), and the inner doorway still holding its leaves when the
        outer ones are home."""
        found = VaultDoor.arithmetic()["stages"]
        self.assertLess(found["inner_shut"], found["outer_shut"])
        self.assertLess(found["outer_open"], found["inner_open"])
        self.assertLess(found["inner_shut"], 2 * 4)
        self.assertLess(found["outer_open"], found["inner_clear"])
        self.assertGreaterEqual(found["outer_shut"] - found["inner_shut"], 3)
        self.assertGreaterEqual(found["inner_open"] - found["outer_open"], 3)
        steps = measured(DOOR.scenarios()[0])
        self.assertLess(steps["inner_shut"], steps["outer_waits"])
        self.assertLess(steps["outer_waits"], steps["outer_shut"])
        self.assertLess(steps["outer_open"], steps["inner_held"])
        self.assertLess(steps["inner_held"], steps["inner_clear"])
        self.assertLess(steps["inner_clear"], steps["inner_open"])

    def test_each_window_holds_its_stage(self):
        windows = {step.name: step.within
                   for step in DOOR.scenarios()[0].steps
                   if isinstance(step, Expect) and step.name}
        stages_ = VaultDoor.arithmetic()["stages"]
        for name in ("inner_shut", "outer_shut", "outer_clear", "outer_open",
                     "inner_clear", "inner_open"):
            with self.subTest(stage=name):
                self.assertLess(stages_[name], windows[name])
        self.assertEqual((windows["outer_waits"], windows["inner_held"]),
                         (0, 0))
        timeouts = [step.timeout for step in DOOR.scenarios()[0].steps
                    if isinstance(step, Still)]
        self.assertEqual(timeouts, [40, 40])
        timing = VaultDoor.arithmetic()
        self.assertLess(timing["shutting"][-1][0], timeouts[0])
        self.assertLess(timing["opening"][-1][0], timeouts[1])

    @staticmethod
    def delays_of(circuit):
        """The delays ``_arithmetic`` takes, read off ``circuit`` itself:
        ``RA`` and ``RB1`` from their states, and ``held`` from whether the
        long way reaches the inner line -- the static signal model settled
        with ``RB1`` cut. Where it does, the line falls with ``RB3`` +
        ``RB2``; where it reaches nothing, with ``RB1`` alone."""
        blocks = circuit.blocks

        def delay(cell):
            return int(blocks[cell].properties["delay"])

        placed, cells, _, _, on = SignalTests.settled(
            circuit, frames((0, 70, 0))[0], cut=(RB1,))
        long_way = any(
            redstone.quasi_powered(on, placed.world_cell(local),
                                   cells[placed.world_cell(local)]
                                   .properties["facing"])
            for name, local in PISTONS.items() if name.startswith("inner"))
        held = delay(RB3) + delay(RB2) if long_way else delay(RB1)
        return delay(RA), delay(RB1), held

    def test_the_twins_inner_layer_opens_first(self):
        """Read off the twin, ``RB2`` turned round leaves the inner line its
        short way alone, which rises and falls with ``RB1``: held is 1, the
        inner layer would clear at 2 and be home at 4, before the outer one,
        so ``inner_held`` fails -- what ``_arithmetic`` refuses as an order
        it does not hold for. Read off the door, the same reading gives the
        long way's 8 and the stages the scenario measures."""
        self.assertEqual(self.delays_of(DOOR.circuit()), (4, 1, 8))
        self.assertEqual(
            dict(_arithmetic(*self.delays_of(DOOR.circuit()))),
            dict(VaultDoor.arithmetic()))
        twin = self.delays_of(DOOR.twin())
        self.assertEqual(twin, (4, 1, 1))
        with self.assertRaises(NBTError) as caught:
            _arithmetic(*twin)
        self.assertIn("inner + 2 <= outer and outer + 2 <= held",
                      str(caught.exception))

    def test_delays_out_of_order_are_refused(self):
        for delays in ((2, 1, 8), (4, 3, 8), (4, 1, 5), (4, 1, 4), (0, 1, 8),
                       (4, True, 8), (4, 1, 8.0), (3, 2, 5), (3, 1, 4)):
            with self.subTest(delays=delays):
                with self.assertRaises(NBTError):
                    _arithmetic(*delays)
        later = _arithmetic(5, 1, 8)
        self.assertEqual(later["stages"]["outer_shut"], 12)
        self.assertEqual(later["stages"]["inner_open"], 18)

    def test_the_tightest_delays_the_order_allows_are_taken(self):
        """At ``inner + 2 == outer`` and ``outer + 2 == held`` each at-once
        check still falls between its stages: the inner leaves are home at
        ``2 inner + 2``, two ticks before the outer block event at ``2
        outer``, and the outer ones at ``2 outer + 2``, two before the inner
        one's at ``2 held``. ``(3, 2, 5)`` and ``(3, 1, 4)``, a step past
        either bound, are refused above."""
        tight = _arithmetic(3, 1, 5)
        self.assertEqual(dict(tight["stages"]), {
            "inner_shut": 4, "outer_shut": 8, "outer_clear": 6,
            "outer_open": 8, "inner_clear": 10, "inner_open": 12})


class SignalTests(unittest.TestCase):
    """The layout settles by the static signal model -- the oracle here,
    which ``fixtures/redstone.json`` holds to the game."""

    @staticmethod
    def settled(circuit, frame, *, cut=()):
        placed = circuit.turned(frame)
        cells = dict(placed.world_cells())
        for local in cut:
            cells[placed.world_cell(local)] = BlockState(AIR)
        lever = placed.world_cell(LEVER)
        rest = PlanView.of(cells)
        thrown = BlockState(cells[lever].name, {
            **cells[lever].properties, "powered": "true"})
        settled = redstone.settle(rest, list(cells), forced={lever: thrown})
        states = dict(cells)
        states.update(settled.states)
        return placed, cells, rest, states, PlanView.of(states)

    def test_the_lever_powers_every_piston_and_rest_powers_none(self):
        for frame in frames((0, 70, 0)):
            with self.subTest(frame=frame):
                placed, cells, rest, states, on = self.settled(
                    DOOR.circuit(), frame)
                for out in (0, 2):
                    self.assertEqual(
                        states[placed.world_cell(POST_DUST[out])]
                        .properties["power"], "15")
                    self.assertEqual(
                        [states[placed.world_cell(cell)].properties["power"]
                         for cell in LINES[out]],
                        ["14", "13", "12", "11", "10", "9"])
                self.assertEqual(
                    [states[placed.world_cell(cell)].properties["power"]
                     for cell in NODE],
                    ["15", "14", "13", "12", "11", "10", "9", "8"])
                for name, local in PISTONS.items():
                    piston = placed.world_cell(local)
                    facing = cells[piston].properties["facing"]
                    self.assertIs(redstone.quasi_powered(rest, piston,
                                                         facing), False, name)
                    self.assertIs(redstone.quasi_powered(on, piston, facing),
                                  True, name)

    def test_the_long_way_alone_holds_the_inner_line_in_the_door_only(self):
        """With RB1 taken out, the door's inner pistons are still powered,
        through RB3 and RB2, and its twin's are not; the outer ones are in
        both, through RA. This is the whole of the difference, and no
        static check of the writer reads it: with RB1 in place both power
        every piston."""
        for frame in frames((0, 70, 0))[::3]:
            for circuit, inner in ((DOOR.circuit(), True),
                                   (DOOR.twin(), False)):
                with self.subTest(frame=frame, circuit=circuit.name):
                    placed, cells, _, _, on = self.settled(circuit, frame,
                                                           cut=(RB1,))
                    for name, local in PISTONS.items():
                        piston = placed.world_cell(local)
                        facing = cells[piston].properties["facing"]
                        self.assertIs(
                            redstone.quasi_powered(on, piston, facing),
                            inner or name.startswith("outer"), name)
                    placed, cells, _, _, on = self.settled(circuit, frame)
                    self.assertTrue(all(
                        redstone.quasi_powered(
                            on, placed.world_cell(local),
                            cells[placed.world_cell(local)]
                            .properties["facing"])
                        for local in PISTONS.values()))

    def test_the_rest_model_finds_both_at_rest_with_nothing_jammed(self):
        for circuit in (DOOR.circuit(), DOOR.twin()):
            with self.subTest(circuit=circuit.name):
                cells = dict(circuit.at(0, 70, 0).world_cells())
                report = redstone.rest_state(PlanView.of(cells), list(cells))
                self.assertEqual(
                    (report.faults, report.unjudged, report.jammed),
                    ((), (), ()))


class MotionTests(MachineSceneCase):

    AT = (12, FLOOR, 12)

    def test_the_motion_check_finds_every_stroke_at_rest(self):
        """No fault and nothing unjudged, every stroke at rest, for the
        door and its twin alike: the twin's strokes are the door's."""
        for circuit in (DOOR.circuit(), DOOR.twin()):
            for frame in frames((0, 70, 0))[::3]:
                with self.subTest(circuit=circuit.name, frame=frame):
                    placed = circuit.turned(frame)
                    found = motion_check(placed)
                    self.assertEqual(
                        (found.faults, found.unjudged, found.judged),
                        ((), (), ("motion",)))
                    self.assertEqual(found.poses, tuple(
                        (name, "rest") for name in sorted(PISTONS)))
                    self.assertEqual(found.swept, frozenset(
                        placed.world_cell(cell)
                        for cell in OUTER + INNER + LEAVES))

    def passage(self, frame=None, *, prepare=None, made=None):
        circuit = made or DOOR.circuit()
        placed = circuit.turned(frame or Frame(self.AT, "south"))
        _, save = self.scene()
        if prepare is not None:
            prepare(save, placed)
        return DOOR.passage(placed, save), placed

    OPEN = ("with the door open nobody walks through from {near} to {far} "
            "and back")
    SHUT = "with the door shut a walk passes from {near} to {far}"

    @staticmethod
    def words(template, placed):
        return template.format(near=placed.world_cell(NEAR),
                               far=placed.world_cell(FAR))

    def test_on_flat_stone_it_passes_open_and_not_shut(self):
        for frame in frames(self.AT)[::3]:
            with self.subTest(frame=frame):
                self.assertEqual(self.passage(frame)[0], [])
        self.assertEqual(self.passage(made=DOOR.twin())[0], [])

    def test_a_block_over_the_far_floor_is_the_first_alone(self):
        def blocked(save, placed):
            save.set_block(*placed.world_cell((0, 0, 4)), STONE)

        faults, placed = self.passage(prepare=blocked)
        self.assertEqual(faults, [self.words(self.OPEN, placed)])

    def test_a_shut_pose_that_leaves_the_doorways_open_is_the_second(self):
        from heaton_voxel.craft.build.machines.circuit import Circuit
        with mock.patch.object(Circuit, "world_pose",
                               lambda self, *names: {}):
            faults, placed = self.passage()
        self.assertEqual(faults, [self.words(self.SHUT, placed)])

    @staticmethod
    def every_walk(allow_jump):
        """Every walk ``passage`` makes asked with ``allow_jump`` as given,
        whatever it asks: how a scene shows that a jump is what decides
        it."""
        survey = sys.modules["heaton_voxel.craft.survey"]
        real = survey.reachable

        def walk(space, start, low, high, *, allow_jump=None, **rest):
            return real(space, start, low, high, allow_jump=jumps, **rest)

        jumps = allow_jump
        return mock.patch.object(survey, "reachable", walk)

    def test_an_open_way_that_takes_a_jump_is_the_first(self):
        """A block on the floor in front of the outer doorway, with the
        lintel over it gone so there is room to get up and down: through
        the open door is a jump up onto it, which the open walk does not
        take. Every walk allowed a jump, the same door passes, so a jump
        is all the fault is."""
        from heaton_voxel.craft.build._common import AIR as AIR_STATE
        from heaton_voxel.craft.build.machines.circuit import Circuit
        real = Circuit.world_cells

        def stepped(self):
            cells = dict(real(self))
            cells[self.world_cell((0, 0, -1))] = cells[
                self.world_cell((0, -1, 0))]
            cells[self.world_cell((0, 2, 0))] = AIR_STATE
            return cells

        with mock.patch.object(Circuit, "world_cells", stepped):
            faults, placed = self.passage()
            self.assertEqual(faults, [self.words(self.OPEN, placed)])
            with self.every_walk(True):
                self.assertEqual(self.passage()[0], [])

    def test_a_shut_gap_that_takes_a_jump_is_the_second(self):
        """A shut pose leaving each layer's lower leaves alone, with the
        lintels and the stone between them gone: over the shut door is a
        jump up onto each lower leaf, which the shut walk takes. Every walk
        refused a jump, the same pose seals it, so the shut walk must be
        the one that jumps."""
        from heaton_voxel.craft.build._common import AIR as AIR_STATE
        from heaton_voxel.craft.build.machines.circuit import Circuit
        real = Circuit.world_pose

        def gapped(self, *names):
            pose = dict(real(self, *names))
            for out in (0, 2):
                for up in (1, 2, 3):
                    pose[self.world_cell((0, up, out))] = AIR_STATE
            pose[self.world_cell((0, 2, 1))] = AIR_STATE
            return pose

        with mock.patch.object(Circuit, "world_pose", gapped):
            faults, placed = self.passage()
            self.assertEqual(faults, [self.words(self.SHUT, placed)])
            with self.every_walk(False):
                self.assertEqual(self.passage()[0], [])

    def test_either_layer_alone_seals_it(self):
        """The shut walk is sealed by the outer layer out alone and by the
        inner layer out alone: each is a door."""
        _, save = self.scene()
        placed = DOOR.turned(Frame(self.AT, "south"))
        from heaton_voxel.craft.survey import StepSpace, reachable
        from heaton_voxel.craft.build._common import AIR as AIR_STATE
        near, far = placed.world_cell(NEAR), placed.world_cell(FAR)
        corners = [placed.world_cell((0, up, out)) for up in (-1, 3)
                   for out in (-2, 4)]
        low = tuple(min(c[i] for c in corners) for i in range(3))
        high = tuple(max(c[i] for c in corners) for i in range(3))
        for layer in ("outer", "inner"):
            with self.subTest(layer=layer):
                overlay = dict.fromkeys(placed.world_volume(), AIR_STATE)
                overlay.update(placed.world_cells())
                overlay.update(placed.world_pose(
                    *[name for name in PISTONS if name.startswith(layer)]))
                walked = reachable(StepSpace(save, overlay=overlay), near,
                                   low, high, allow_jump=True)
                self.assertNotIn(far, walked.reached)

    def test_it_reads_a_placed_circuit_of_its_own_value_alone(self):
        _, save = self.scene()
        for given in (door(leaf=GLASS).at(*self.AT), "a door"):
            with self.subTest(given=given):
                with self.assertRaises(NBTError) as caught:
                    DOOR.passage(given, save)
                self.assertTrue(str(caught.exception).startswith(
                    "passage reads a placed circuit of <VaultDoor 2 layers "
                    "casing=minecraft:stone leaf=minecraft:smooth_stone>"))

    def test_a_box_over_chunks_that_are_not_there_is_refused(self):
        _, save = self.scene()
        with self.assertRaises(NBTError) as caught:
            DOOR.passage(DOOR.at(100000, FLOOR, 8), save)
        self.assertTrue(str(caught.exception).startswith(
            "passage walks blocks that are not there yet"))


def run_verdicts(made) -> dict:
    """Passes of ``stages`` at each of the eight frames over every class,
    pinned to each turned layout's own digest: what the writer's tests
    patch ``proven.VERDICTS`` with. No number of the game's is in it."""
    found = []
    digest = stages().digest()
    for facing, mirrored in FRAMES:
        turned = made.turned(Frame((0, 0, 0), facing, mirrored=mirrored))
        found.append(proven.Verdict(
            facing=facing, mirrored=mirrored, outcome="pass",
            classes=proven.ALL_CLASSES, seams=frozenset(), positional=True,
            scenarios=("stages",), scenario_digests=(digest,), failed=None,
            rule="vault_door", family="vaults",
            placed=turned.placed_digest(), deterministic=True, launches=2,
            repeats=5, game=proven.GAME_VERSION,
            data_version=proven.DATA_VERSION))
    return {made.layout_digest(): tuple(found)}


class WriteTests(MachineSceneCase):

    AT = (12, FLOOR, 12)

    def setUp(self):
        super().setUp()
        self.verdicts: dict = {}
        for name, table in (("VERDICTS", self.verdicts), ("PLAYED", {}),
                            ("CLASSES", {})):
            patcher = mock.patch.object(proven, name, table, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_written_at_run_dug_in_verified_and_left_as_written(self):
        """Under passes made for the test, in all eight frames, dug into
        the stone: written at ``run``, every cell as planned, every stroke
        at rest; ``verify`` holds it at rest; ``finish()`` finds nothing of
        it, changes none of its cells, and names each of the eight pistons
        as a sink of ``switch`` it does not judge."""
        self.verdicts.update(run_verdicts(DOOR.circuit()))
        for frame in frames(self.AT):
            with self.subTest(frame=frame):
                _, save = self.scene()
                b = Builder(save)
                placed = DOOR.turned(frame)
                result = b.machine(placed, walk=False, dig=True)
                self.assertEqual(result.proof.level, "run")
                planned = placed.world_cells()
                self.assertEqual(
                    (result.written + result.already, result.block_entities,
                     result.entities), (109, 0, 0))
                self.assertEqual(dict(result.strokes),
                                 dict.fromkeys(PISTONS, "rest"))
                lead = "net switch: "
                self.assertEqual(
                    {said[len(lead):].split(": ")[0]
                     for said in result.unjudged if said.startswith(lead)},
                    {str(placed.world_cell(local))
                     for local in PISTONS.values()})
                standing = {cell: save.get_block(*cell) for cell in planned}
                self.assertEqual({cell: str(state.canonical())
                                  for cell, state in standing.items()},
                                 {cell: str(state)
                                  for cell, state in planned.items()})
                self.assertEqual(placed.verify(save, at_rest=True), [])
                self.assertEqual(DOOR.passage(placed, save), [])
                report = b.finish()
                self.assertEqual((report.machines, report.machines_not_at_rest,
                                  report.unsupported, report.machines_checked),
                                 ([], [], [], 1))
                self.assertEqual({cell: save.get_block(*cell)
                                  for cell in planned}, standing)

    def test_refused_with_no_verdict_and_at_static(self):
        directory, save = self.scene()
        b = Builder(save)
        placed = DOOR.turned(Frame(self.AT, "south"))
        before = regions(directory)
        drawn = b.rng.getstate()
        with self.assertRaises(Refused) as caught:
            b.machine(placed, walk=False, dig=True)
        self.assertTrue(str(caught.exception).startswith(
            "machine 'vault door' has not been run in the game as it would "
            "stand here"), str(caught.exception))
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)
        with self.assertRaises(Refused) as caught:
            b.machine(placed, walk=False, dig=True, proof="static")
        self.assertIn("is not judged", str(caught.exception))
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)

    def test_the_twin_is_refused_by_no_static_check(self):
        """The twin's settle, strokes and motion are the door's, so under
        passes made for it the writer writes it: only the game fails it."""
        self.verdicts.update(run_verdicts(DOOR.twin()))
        _, save = self.scene()
        b = Builder(save)
        placed = DOOR.twin().turned(Frame(self.AT, "south"))
        result = b.machine(placed, walk=False, dig=True)
        self.assertEqual(result.proof.level, "run")
        self.assertEqual(placed.verify(save, at_rest=True), [])


class ExportTests(unittest.TestCase):

    def test_the_module_exports_its_rule(self):
        self.assertEqual(staged.__all__, ["VaultDoor"])


if __name__ == "__main__":
    unittest.main()
