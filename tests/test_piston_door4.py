"""Tests for craft.build.machines.door4's ``PistonDoor4``: a doorway four
wide and four high shut by sixteen sticky pistons, and its twin.

Eight side pistons fill the doorway's west and east columns; its middle
columns are filled from over and under the doorway by four double
extenders, each a back piston, a front piston, a carrier -- honey or slime,
alternating so that neighbors never stick -- and a leaf, between obsidian
the carriers cannot drag: eight anchors in the door's plane and sixteen
cells before and behind it, the threshold and the lintel's face. Open at
rest, the lever shuts it. Its twin is the same parts with the lower east
front piston not sticky, built to fail. What it lays is written out here
literally -- its 220 cells by block, the states of its pistons, repeaters,
observers and lever, its port, net and volume, its layout digest, its
scenario -- never read back from the code under test, so a change to any
of them, which reruns its family in the game, fails here by name.

Nothing here reads a shipped verdict: the writer's tests patch the verdict
tables with passes made for the test.

* ``RuleTests`` hold the rule as a value: its cells by block and by count;
  the twin differing in the lower east front piston's block alone; its
  volume, the ``clear`` list against the computation that found it; its
  port, net, roles and no strokes; its refusals; its value semantics; its
  scenario step for step and its cases; and its arithmetic, a function of
  its three repeater totals read off its own repeaters.
* ``PowerMapTests`` hold the static model over it, standing free and boxed
  in stone in every empty cell of its box grown by one that is no volume
  cell: at rest; the lever's settle reaching every feed and nothing else;
  the pull; no threshold or face cell powered at either lever position or
  in the pulse, and no dust pointing into one; and each back and front
  piston, at home and pushed, moving only its own column's carrier and
  leaf.
* ``MotionTests`` hold the motion check (no fault, every piston named not
  judged), the rest model, and ``passage``.
* ``WriteTests`` hold ``Builder.machine`` writing it at ``run`` under
  patched verdicts, dug into the stone scene, in all eight frames, and
  refusing it with none and at ``proof="static"``.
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
from heaton_voxel.craft import motion, redstone  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines import door4, proven  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    Circuit,
    Net,
    Port,
)
from heaton_voxel.craft.build.machines.door4 import (  # noqa: E402
    PistonDoor4,
    _arithmetic,
)
from heaton_voxel.craft.build.machines.pistons import PistonDoor  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    Expect,
    FRAMES,
    Scenario,
    Snapshot,
    Still,
    Unchanged,
    Use,
    Wake,
    seamed_fraction,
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
OBSIDIAN = "minecraft:obsidian"
HONEY = "minecraft:honey_block"
SLIME = "minecraft:slime_block"
GLASS = "minecraft:glass"
WIRE = "minecraft:redstone_wire"
STICKY = "minecraft:sticky_piston"


def door(casing=STONE, leaf=SMOOTH) -> PistonDoor4:
    return PistonDoor4(casing=casing, leaf=leaf)


DOOR = door()

#: The named cells, local (across, up, out), designed facing south.
DOORWAY = tuple((a, u, 0) for a in range(4) for u in range(4))
WEST = tuple((-2, r, 0) for r in range(4))
EAST = tuple((5, r, 0) for r in range(4))
TOP_BACKS = ((1, 7, 0), (2, 7, 0))
TOP_FRONTS = ((1, 6, 0), (2, 6, 0))
BOTTOM_BACKS = ((1, -4, 0), (2, -4, 0))
BOTTOM_FRONTS = ((1, -3, 0), (2, -3, 0))
BACKS = TOP_BACKS + BOTTOM_BACKS
FRONTS = TOP_FRONTS + BOTTOM_FRONTS
PISTONS = WEST + EAST + BACKS + FRONTS
TWIN_FRONT = (2, -3, 0)
LEVER, SWITCH, STAND = (-4, 0, 2), (-4, -1, 2), (-5, -1, 2)
NEAR, FAR = (1, -1, -2), (1, -1, 2)
LEAVES = (tuple((-1, r, 0) for r in range(4))
          + tuple((4, r, 0) for r in range(4))
          + ((1, 4, 0), (2, 4, 0), (1, -1, 0), (2, -1, 0)))
CARRIERS = {(1, 5, 0): HONEY, (2, 5, 0): SLIME,
            (1, -2, 0): SLIME, (2, -2, 0): HONEY}
#: Where each carrier stands with the door shut.
CARRIED = {(1, 3, 0): HONEY, (2, 3, 0): SLIME,
           (1, 0, 0): SLIME, (2, 0, 0): HONEY}
ANCHORS = ((0, 4, 0), (0, 5, 0), (3, 4, 0), (3, 5, 0),
           (0, -1, 0), (0, -2, 0), (3, -1, 0), (3, -2, 0))
THRESHOLD = ((1, -2, -1), (1, -2, 1), (1, -1, -1), (1, -1, 1),
             (2, -2, -1), (2, -2, 1), (2, -1, -1), (2, -1, 1))
FACE = ((1, 4, -1), (1, 4, 1), (1, 5, -1), (1, 5, 1),
        (2, 4, -1), (2, 4, 1), (2, 5, -1), (2, 5, 1))
OBSERVERS = ((1, 7, 1), (2, 7, 1), (1, -4, 1), (2, -4, 1))
SIDE_BLOCKS = ((-3, 1, 0), (-3, 3, 0), (6, 1, 0), (6, 3, 0))


def under(cell):
    return (cell[0], cell[1] - 1, cell[2])


#: The dust, by run: the pulls; the stair from the lever; the top and
#: bottom lines; the risers, out 2 at odd ``up`` and 3 at even; the holds'
#: runs off the risers.
PULLS = ((1, 6, 2), (2, 6, 2), (0, 6, 2), (0, 6, 1), (3, 6, 2), (3, 6, 1),
         (1, -3, 2), (2, -3, 2), (0, -3, 2), (0, -2, 1), (3, -3, 2),
         (3, -2, 1))
STAIR = ((-4, -2, 2), (-3, -3, 2), (-2, -4, 2), (-1, -5, 2))
TOP_LINE = ((-1, 8, 3), (0, 8, 3), (1, 8, 3), (2, 8, 3))
BOTTOM_LINE = ((-1, -5, 3), (0, -5, 3), (1, -5, 3), (2, -5, 3),
               (4, -5, 3), (5, -5, 3))
WEST_RISER = ((-3, -1, 2), (-3, 0, 3), (-3, 1, 2), (-3, 2, 3), (-3, 3, 2),
              (-3, 4, 3), (-3, 5, 2), (-3, 6, 3), (-3, 7, 2), (-3, 8, 3))
EAST_RISER = ((6, -4, 3), (6, -3, 2), (6, -2, 3), (6, -1, 2), (6, 0, 3),
              (6, 1, 2), (6, 2, 3), (6, 3, 2), (6, 4, 3), (6, 5, 2))
HOLD_RUNS = ((-3, 5, 0), (-3, 5, 1), (-3, -1, 0), (-3, -1, 1),
             (6, 5, 0), (6, 5, 1), (6, -1, 0), (6, -1, 1))
DUST = PULLS + STAIR + TOP_LINE + BOTTOM_LINE + WEST_RISER + EAST_RISER \
    + HOLD_RUNS

#: Each repeater: its facing (the side it reads from, opposite the way its
#: signal leaves) and its delay.
REPEATERS = {
    (1, 8, 2): ("south", 1), (2, 8, 2): ("south", 1),
    (1, 8, 1): ("south", 3), (2, 8, 1): ("south", 3),
    (1, -5, 2): ("south", 1), (2, -5, 2): ("south", 1),
    (1, -5, 1): ("south", 4), (2, -5, 1): ("south", 4),
    (-2, 8, 3): ("west", 1), (3, -5, 3): ("west", 1),
    (-3, 1, 1): ("south", 2), (-3, 3, 1): ("south", 2),
    (6, 1, 1): ("south", 1), (6, 3, 1): ("south", 1),
    (-2, 5, 0): ("west", 1), (-1, 5, 0): ("west", 2),
    (-2, -1, 0): ("west", 1), (-1, -1, 0): ("west", 2),
    (5, 5, 0): ("east", 1), (4, 5, 0): ("east", 1),
    (5, -1, 0): ("east", 1), (4, -1, 0): ("east", 1),
}

#: The obsidian under each bottom back piston.
BASES = ((1, -5, 0), (2, -5, 0))

#: The fifty-three casing cells: the side blocks; the observers' output
#: blocks and the pulls' blocks; the lever's block and the stair's; the
#: back pistons' feeds; the lines' blocks; the side and hold feeds'.
CASING = (SIDE_BLOCKS
          + ((1, 7, 2), (2, 7, 2), (1, 5, 2), (2, 5, 2), (1, -4, 2),
             (2, -4, 2))
          + ((0, -4, 2), (0, -3, 1), (0, 6, 0), (0, 5, 2), (0, 5, 1),
             (3, -4, 2), (3, -3, 1), (3, 6, 0), (3, 5, 2), (3, 5, 1))
          + (SWITCH,) + tuple(under(cell) for cell in STAIR)
          + ((1, -6, 2), (2, -6, 2), (1, -6, 1), (2, -6, 1))
          + tuple((a, 7, 3) for a in range(-2, 3))
          + tuple((a, -6, 3) for a in range(-1, 6))
          + ((-3, 0, 1), (-3, 2, 1), (6, 0, 1), (6, 2, 1))
          + ((-2, 4, 0), (-1, 4, 0), (-2, -2, 0), (-1, -2, 0),
             (5, 4, 0), (4, 4, 0), (5, -2, 0), (4, -2, 0)))
GLASS_STEPS = tuple(under(cell) for cell in WEST_RISER + EAST_RISER
                    + HOLD_RUNS)

#: The states the table names beyond a plain block.
STATES = {
    **{cell: f"{STICKY}[extended=false,facing=east]" for cell in WEST},
    **{cell: f"{STICKY}[extended=false,facing=west]" for cell in EAST},
    **{cell: f"{STICKY}[extended=false,facing=down]"
       for cell in TOP_BACKS + TOP_FRONTS},
    **{cell: f"{STICKY}[extended=false,facing=up]"
       for cell in BOTTOM_BACKS + BOTTOM_FRONTS},
    **{cell: "minecraft:observer[facing=north,powered=false]"
       for cell in OBSERVERS},
    **{cell: (f"minecraft:repeater[delay={delay},facing={facing},"
              f"locked=false,powered=false]")
       for cell, (facing, delay) in REPEATERS.items()},
    LEVER: "minecraft:lever[face=floor,facing=north,powered=false]",
}

#: The volume's clear cells: where a conductor would cut a dust's climb or
#: step, and the air over each top back piston.
DUST_CUTS = ((-3, 8, 2), (-2, -3, 2), (-1, -4, 2), (0, -2, 2), (3, -2, 2),
             (5, -4, 3), (6, 5, 3))
OVER_BACKS = ((1, 8, 0), (2, 8, 0))

#: What the game's verdicts for it will be pinned to, and its twin's: the
#: digest of the layout the design's fourth round ran, cell for cell.
LAYOUT_DIGEST = ("41c7a5fad0e0ea3878fcb61972919afd"
                 "84b7790df302ad8d1bd35e7b58598e74")
TWIN_DIGEST = ("1267c403fd2d21f0e82695edb238f985"
               "472f28a1e9c4c8056ceba0e54683ba3c")


def toggle(leaf: str = SMOOTH) -> Scenario:
    """The door's one scenario, written out again by hand from the
    design's 4.2."""
    return Scenario("toggle", (
        Snapshot("rest"), Wake(), Unchanged("rest"),
        Use(LEVER), Still(timeout=80, name="closed"),
        *(Expect(cell, block=CARRIED.get(cell, leaf)) for cell in DOORWAY),
        Use(LEVER), Still(timeout=100, name="opened"),
        *(Expect(cell, block=AIR) for cell in DOORWAY),
        *(Expect(cell, block=leaf) for cell in LEAVES),
        *(Expect(cell, block=block) for cell, block in CARRIERS.items()),
        *(Expect(cell, {"extended": "false"}) for cell in FRONTS),
        Unchanged("rest", name="restored"),
    ))


def frames(origin=(0, 0, 0)):
    return [Frame(origin, facing, mirrored=mirrored)
            for facing, mirrored in FRAMES]


def boxed(made: Circuit) -> dict:
    """``made``'s cells with stone in every empty cell of its box grown by
    one that is no volume cell: the second case of every development
    round."""
    blocks = dict(made.blocks)
    low = [min(cell[i] for cell in blocks) - 1 for i in range(3)]
    high = [max(cell[i] for cell in blocks) + 1 for i in range(3)]
    stone = BlockState(STONE)
    for x in range(low[0], high[0] + 1):
        for y in range(low[1], high[1] + 1):
            for z in range(low[2], high[2] + 1):
                if (x, y, z) not in blocks and (x, y, z) not in made.volume:
                    blocks[(x, y, z)] = stone
    return blocks


class RuleTests(unittest.TestCase):

    def test_its_cells_are_the_designs_table(self):
        """220 blocks: 53 casing, 54 dust, 28 glass, 26 obsidian, 22
        repeaters, 16 sticky pistons, 12 leaves, 4 observers, 2 honey, 2
        slime and a lever, each where the table puts it."""
        blocks = DOOR.circuit().blocks
        self.assertEqual(len(blocks), 220)
        self.assertEqual(Counter(state.name for state in blocks.values()),
                         Counter({STONE: 53, WIRE: 54, GLASS: 28,
                                  OBSIDIAN: 26, "minecraft:repeater": 22,
                                  STICKY: 16, SMOOTH: 12,
                                  "minecraft:observer": 4, HONEY: 2,
                                  SLIME: 2, "minecraft:lever": 1}))
        expected = dict.fromkeys(CASING, STONE)
        self.assertEqual(len(expected), 53)
        expected.update(dict.fromkeys(DUST, WIRE))
        expected.update(dict.fromkeys(GLASS_STEPS, GLASS))
        expected.update(dict.fromkeys(ANCHORS + THRESHOLD + FACE + BASES,
                                      OBSIDIAN))
        expected.update(dict.fromkeys(LEAVES, SMOOTH))
        expected.update(CARRIERS)
        expected.update({cell: text.split("[")[0]
                         for cell, text in STATES.items()})
        self.assertEqual({cell: state.name for cell, state in blocks.items()},
                         expected)
        for cell, text in STATES.items():
            self.assertEqual(str(blocks[cell]), text, cell)

    def test_its_box_and_seamed_share(self):
        """11 across by 15 up by 5 out: seamed at 9.6% of sites facing
        south or north and 18.4% facing east or west."""
        made = DOOR.circuit()
        self.assertEqual(made.bounds(), ((-4, -6, -1), (6, 8, 3)))
        for facing, share in (("south", 0.0957), ("north", 0.0957),
                              ("east", 0.1836), ("west", 0.1836)):
            with self.subTest(facing=facing):
                cells = DOOR.turned(Frame((0, 0, 0), facing)).world_cells()
                size = tuple(max(c[i] for c in cells)
                             - min(c[i] for c in cells) + 1
                             for i in range(3))
                self.assertAlmostEqual(seamed_fraction(size), share,
                                       places=4)

    def test_its_layout_digests(self):
        self.assertEqual(DOOR.circuit().layout_digest(), LAYOUT_DIGEST)
        self.assertEqual(DOOR.twin().layout_digest(), TWIN_DIGEST)

    def test_the_twin_differs_in_the_lower_east_front_pistons_block_alone(
            self):
        made, twin = DOOR.circuit(), DOOR.twin()
        self.assertEqual([cell for cell in made.blocks
                          if made.blocks[cell] != twin.blocks.get(cell)],
                         [TWIN_FRONT])
        self.assertEqual(sorted(made.blocks), sorted(twin.blocks))
        self.assertEqual(str(twin.blocks[TWIN_FRONT]),
                         "minecraft:piston[extended=false,facing=up]")
        self.assertEqual((twin.ports, twin.nets, twin.volume, twin.strokes,
                          twin.casing, twin.roles),
                         (made.ports, made.nets, made.volume, made.strokes,
                          made.casing, made.roles))
        self.assertEqual((made.name, twin.name),
                         ("piston door 4x4",
                          "piston door 4x4, lower east front piston not "
                          "sticky"))

    def test_its_port_net_roles_and_no_strokes(self):
        made = DOOR.circuit()
        self.assertEqual(dict(made.ports), {"switch": Port(
            "switch", LEVER, "west", "hand", stand=STAND)})
        net, = made.nets
        self.assertEqual((net.name, net.sources, sorted(net.sinks),
                          net.kind, net.level),
                         ("switch", (LEVER,), sorted(PISTONS), "signal",
                          None))
        self.assertIsInstance(net, Net)
        self.assertEqual(made.strokes, ())
        self.assertEqual(made.roles, {**dict.fromkeys(CASING, "line"),
                                      **dict.fromkeys(LEAVES, "leaf")})

    def test_its_volume(self):
        volume = dict(DOOR.circuit().volume)
        expected = dict.fromkeys(DOORWAY, "sweep")
        for a, u, _ in DOORWAY:
            expected[(a, u, -1)] = expected[(a, u, 1)] = "access"
        expected.update(dict.fromkeys(DUST_CUTS + OVER_BACKS, "clear"))
        self.assertEqual(volume, expected)
        self.assertEqual(len([v for v in volume.values() if v == "clear"]),
                         9)
        self.assertFalse(set(volume) & set(THRESHOLD + FACE))

    def test_the_dust_cuts_are_the_computed_ones(self):
        """Stone stood in each empty cell of the box grown by one that is
        not swept or accessed, each dust's shape read again: the cells that
        change one are the dust cuts, seven of the nine clear cells."""
        made = DOOR.circuit()
        blocks = dict(made.blocks)
        dust = [cell for cell, state in blocks.items() if state.name == WIRE]
        base = PlanView.of(blocks)
        shapes = {cell: redstone._shaped(base, cell, blocks[cell])
                  for cell in dust}
        stone = BlockState(STONE)
        low = [min(cell[i] for cell in blocks) - 1 for i in range(3)]
        high = [max(cell[i] for cell in blocks) + 1 for i in range(3)]
        walked = {cell for cell, kind in made.volume.items()
                  if kind != "clear"}
        cuts = []
        for x in range(low[0], high[0] + 1):
            for y in range(low[1], high[1] + 1):
                for z in range(low[2], high[2] + 1):
                    cell = (x, y, z)
                    if cell in blocks or cell in walked:
                        continue
                    view = PlanView.of({**blocks, cell: stone})
                    if any(max(abs(a - b) for a, b in zip(cell, wire)) <= 1
                           and redstone._shaped(view, wire, blocks[wire])
                           != shapes[wire] for wire in dust):
                        cuts.append(cell)
        self.assertEqual(sorted(cuts), sorted(DUST_CUTS))
        self.assertEqual(sorted(PistonDoor4.CLEAR),
                         sorted(DUST_CUTS + OVER_BACKS))

    def test_a_conductor_over_a_top_back_would_power_its_front_at_home(self):
        """The other two clear cells: with stone over a top back piston,
        the lever's settle powers the front piston under it at home, which
        would go out before its back piston pushed it."""
        made = DOOR.circuit()
        for over, front in zip(OVER_BACKS, TOP_FRONTS):
            with self.subTest(over=over):
                cells = {**made.blocks, over: BlockState(STONE)}
                on = _settled(cells, thrown=True)
                self.assertTrue(redstone.quasi_powered(
                    PlanView.of(on), front, "down"))
                self.assertFalse(redstone.quasi_powered(
                    PlanView.of(_settled(dict(made.blocks), thrown=True)),
                    front, "down"))

    # -- what it takes and refuses -------------------------------------------

    def refused(self, words: str, error=NBTError, **given):
        given.setdefault("casing", STONE)
        given.setdefault("leaf", SMOOTH)
        with self.assertRaises(error) as caught:
            PistonDoor4(**given)
        self.assertEqual(str(caught.exception), words)

    def test_a_casing_that_carries_no_signal_is_refused_by_its_own_row(self):
        self.refused("PistonDoor4 refuses casing=minecraft:glass: it carries "
                     "no signal, and the lever's power must pass through the "
                     "block it stands on to the dust beside it and under it, "
                     "each side feed's through the block behind its side "
                     "pistons, and each observer's pulse through the block "
                     "it faces and the block beside its front piston's home",
                     casing=GLASS)

    def test_a_leaf_with_no_full_top_is_refused_by_its_own_row(self):
        slab = "minecraft:smooth_stone_slab[type=bottom]"
        self.refused("PistonDoor4 refuses leaf=minecraft:smooth_stone_slab"
                     "[type=bottom,waterlogged=false]: a walker crosses the "
                     "bottom row's leaves, the doorway's floor at rest: its "
                     "top is not full", leaf=slab)

    def test_a_leaf_the_role_refuses_is_refused_in_the_roles_words(self):
        for leaf in (OBSIDIAN, HONEY, "minecraft:sand"):
            with self.subTest(leaf=leaf):
                with self.assertRaises(NBTError) as caught:
                    PistonDoor4(casing=STONE, leaf=leaf)
                self.assertTrue(str(caught.exception).startswith(
                    f"PistonDoor4 refuses leaf={leaf}: "), caught.exception)

    def test_a_palette_none_a_mix_a_material_or_no_block_is_refused(self):
        mix = Mix([(STONE, 1), ("minecraft:andesite", 1)])
        for argument in ("casing", "leaf"):
            for given in (FROM_PALETTE, None, mix, Material(STONE), 3):
                with self.subTest(argument=argument, given=given):
                    with self.assertRaises(TypeError):
                        PistonDoor4(**{"casing": STONE, "leaf": SMOOTH,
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
        self.assertEqual(repr(DOOR), "<PistonDoor4 casing=minecraft:stone "
                                     "leaf=minecraft:smooth_stone>")
        with self.assertRaises(AttributeError):
            DOOR.casing = STONE
        self.assertIs(DOOR.circuit(), DOOR.circuit())

    def test_the_2x2_rule_names_it_for_4_by_4(self):
        with self.assertRaises(NBTError) as caught:
            PistonDoor(4, 4, casing=STONE, leaf=SMOOTH)
        self.assertIn("PistonDoor4(casing=, leaf=)", str(caught.exception))
        self.assertIn("heaton_voxel.craft.build.machines.door4",
                      str(caught.exception))

    # -- what the game is asked ----------------------------------------------

    def test_its_scenario_step_for_step(self):
        self.assertEqual(DOOR.scenarios(), (toggle(),))
        self.assertEqual(door(leaf=GLASS).scenarios(), (toggle(GLASS),))
        steps = toggle().steps
        stills = [i for i, step in enumerate(steps)
                  if isinstance(step, Still)]
        self.assertFalse(any(isinstance(step, Snapshot)
                             for step in steps[stills[0]:]))
        shut = [step for step in steps[stills[0] + 1:stills[1]]
                if isinstance(step, Expect)]
        self.assertEqual(len(shut), 16)

    def test_its_cases(self):
        made = DOOR.cases()
        self.assertEqual([(case[0], case[3]) for case in made],
                         [("piston_door_4x4", "pass"),
                          ("piston_door_4x4_twin", "fail")])
        self.assertIs(made[0][1], DOOR.circuit())
        self.assertIs(made[1][1], DOOR.twin())
        self.assertEqual(made[0][2], (toggle(),))

    def test_its_arithmetic_is_a_function_of_its_delays(self):
        """Read off the circuit's own repeaters along each feed -- 2 before
        each side block, 3 before each hold anchor, 5 before each back
        piston, the refreshers counted -- the arithmetic is shut at 15 and
        open at 16, as the game measured in every copy, each under its
        scenario's timeout; and it moves with the delays: the back
        pistons' set both."""
        blocks = DOOR.circuit().blocks

        def delay(*cells):
            return sum(int(blocks[cell].properties["delay"])
                       for cell in cells)

        sides = {delay((-3, 1, 1)), delay((-3, 3, 1)),
                 delay((3, -5, 3), (6, 1, 1)), delay((3, -5, 3), (6, 3, 1))}
        holds = {delay((-2, 5, 0), (-1, 5, 0)), delay((-2, -1, 0), (-1, -1, 0)),
                 delay((3, -5, 3), (5, 5, 0), (4, 5, 0)),
                 delay((3, -5, 3), (5, -1, 0), (4, -1, 0))}
        backs = {delay((-2, 8, 3), (c, 8, 2), (c, 8, 1)) for c in (1, 2)} \
            | {delay((c, -5, 2), (c, -5, 1)) for c in (1, 2)}
        self.assertEqual((sides, holds, backs), ({2}, {3}, {5}))
        timing = _arithmetic(2, 3, 5)
        self.assertEqual(dict(timing), dict(PistonDoor4.arithmetic()))
        self.assertEqual((timing["closed"], timing["opened"]), (15, 16))
        self.assertEqual([tick for tick, _ in timing["shutting"]],
                         [4, 6, 10, 12, 13, 15])
        self.assertEqual([tick for tick, _ in timing["opening"]],
                         [4, 6, 10, 12, 13, 14, 16])
        timeouts = {step.name: step.timeout for step in toggle().steps
                    if isinstance(step, Still)}
        self.assertEqual(timeouts, {"closed": 80, "opened": 100})
        self.assertLess(timing["closed"], timeouts["closed"])
        self.assertLess(timing["opened"], timeouts["opened"])
        later = _arithmetic(2, 3, 6)
        self.assertEqual((later["closed"] - timing["closed"],
                          later["opened"] - timing["opened"]), (2, 2))
        for side, hold, back in ((2, 2, 5), (3, 3, 5), (0, 3, 5),
                                 (2, 5, 3)):
            with self.subTest(delays=(side, hold, back)):
                with self.assertRaises(NBTError) as caught:
                    _arithmetic(side, hold, back)
                self.assertIn("0 < side < hold < back",
                              str(caught.exception))


#: The blocks a settle leaves where they stand: a piston would travel, and
#: an observer, honey and slime are no part of the signal's way.
_HELD = ("piston", "observer", "honey", "slime")


def _settled(cells: dict, *, thrown=False, pulse=False) -> dict:
    """``cells`` as the static model settles them, the lever thrown or
    each observer's output on, every piston, observer and carrier held
    where it stands. An ``Unknown`` fails the test that asked."""
    forced = {}
    if thrown:
        lever = cells[LEVER]
        forced[LEVER] = BlockState(lever.name, {**lever.properties,
                                                "powered": "true"})
    if pulse:
        for cell in OBSERVERS:
            state = cells[cell]
            forced[cell] = BlockState(state.name, {**state.properties,
                                                   "powered": "true"})
    settling = [cell for cell, state in cells.items()
                if cell in forced
                or not any(held in state.name for held in _HELD)]
    settled = redstone.settle(PlanView.of(cells), settling, forced=forced)
    found = dict(cells)
    for cell, state in settled.states.items():
        if isinstance(state, redstone.Unknown):
            raise AssertionError(f"the settle left {cell} unknown: {state}")
        found[cell] = state
    return found


def _pushed(cells: dict, top: bool) -> dict:
    """``cells`` with both back pistons of the top or bottom extended,
    each front piston, carrier and leaf a cell on: the pose a front piston
    meets its hold anchor in."""
    found = dict(cells)
    step = -1 if top else 1
    for across in (1, 2):
        up = 7 if top else -4
        back, front = (across, up, 0), (across, up + step, 0)
        carrier, leaf = (across, up + 2 * step, 0), (across, up + 3 * step, 0)
        found[(across, up + 4 * step, 0)] = cells[leaf]
        found[leaf] = cells[carrier]
        found[carrier] = cells[front]
        found[front] = BlockState("minecraft:piston_head", {
            "facing": cells[back].properties["facing"], "short": "false",
            "type": "sticky"})
        found[back] = BlockState(cells[back].name,
                                 {**cells[back].properties,
                                  "extended": "true"})
    return found


class PowerMapTests(unittest.TestCase):
    """The power map of the class docstring, standing free and boxed."""

    def layouts(self):
        made = DOOR.circuit()
        return (("free", dict(made.blocks)), ("boxed", boxed(made)))

    def test_at_rest_with_nothing_jammed(self):
        for label, cells in self.layouts():
            with self.subTest(layout=label):
                report = redstone.rest_state(PlanView.of(cells), list(cells))
                self.assertEqual((report.faults, report.unjudged,
                                  report.jammed), ((), (), ()))

    def test_the_lever_powers_every_feed_and_nothing_else(self):
        """Thrown, the lever powers each side piston and each back piston,
        and no front piston at home; off, none of them."""
        for label, cells in self.layouts():
            with self.subTest(layout=label):
                on = PlanView.of(_settled(cells, thrown=True))
                off = PlanView.of(cells)
                for piston in PISTONS:
                    facing = cells[piston].properties["facing"]
                    self.assertIs(redstone.quasi_powered(off, piston, facing),
                                  False, piston)
                    self.assertIs(redstone.quasi_powered(on, piston, facing),
                                  piston not in FRONTS, piston)

    def test_each_front_piston_pushed_meets_a_powered_hold(self):
        for label, cells in self.layouts():
            on = _settled(cells, thrown=True)
            for top, fronts in ((True, TOP_FRONTS), (False, BOTTOM_FRONTS)):
                for front in fronts:
                    pushed = (front[0], front[1] + (-1 if top else 1), 0)
                    facing = cells[front].properties["facing"]
                    with self.subTest(layout=label, front=front):
                        self.assertIs(redstone.quasi_powered(
                            PlanView.of(_pushed(on, top)), pushed, facing),
                            True)
                        self.assertIs(redstone.quasi_powered(
                            PlanView.of(_pushed(cells, top)), pushed,
                            facing), False)

    def test_the_pull_powers_each_front_at_home_and_nothing_else(self):
        for label, cells in self.layouts():
            with self.subTest(layout=label):
                pulled = PlanView.of(_settled(cells, pulse=True))
                for piston in PISTONS:
                    facing = cells[piston].properties["facing"]
                    self.assertIs(redstone.quasi_powered(pulled, piston,
                                                         facing),
                                  piston in FRONTS, piston)

    def test_no_threshold_or_face_cell_is_powered_or_pointed_into(self):
        """At either lever position and in the pulse, none of the sixteen
        obsidian cells before and behind the carriers is strongly powered,
        nor any dust shaped to point into one; at either lever position,
        none is powered at all."""
        sides = {"north": (0, 0, -1), "south": (0, 0, 1),
                 "west": (-1, 0, 0), "east": (1, 0, 0)}
        for label, cells in self.layouts():
            for name, settled in (("off", cells),
                                  ("on", _settled(cells, thrown=True)),
                                  ("pulse", _settled(cells, pulse=True))):
                with self.subTest(layout=label, lever=name):
                    view = PlanView.of(settled)
                    self.assertEqual([cell for cell in THRESHOLD + FACE
                                      if redstone.strong_into(view, cell)],
                                     [])
                    # At either lever position not even weakly. In the
                    # pulse the top pull's dust strongly powers the block
                    # it lies on, (c, 5, 2), which weakly powers the face
                    # cell (c, 5, 1) beside it: a weakly powered block
                    # gives no signal, so that is held by the strong test
                    # above.
                    if name != "pulse":
                        self.assertEqual([cell for cell in THRESHOLD + FACE
                                          if redstone.powered(view, cell)],
                                         [])
                    pointing = []
                    for cell, state in settled.items():
                        if state.name != WIRE:
                            continue
                        shaped = redstone._shaped(view, cell, cells[cell])
                        for side, (dx, dy, dz) in sides.items():
                            if (shaped.properties[side] != "none"
                                    and (cell[0] + dx, cell[1] + dy,
                                         cell[2] + dz) in THRESHOLD + FACE):
                                pointing.append((cell, side))
                    self.assertEqual(pointing, [])

    def test_each_piston_moves_its_own_column_alone(self):
        """Each back piston pushes its front piston, carrier and leaf; each
        front piston, at home and pushed, its carrier and leaf; and no
        anchor, threshold or face cell, nor the other column's blocks."""
        for label, cells in self.layouts():
            for top, backs in ((True, TOP_BACKS), (False, BOTTOM_BACKS)):
                step = -1 if top else 1
                pushed = _pushed(cells, top)
                for back in backs:
                    across, up, _ = back
                    front = (across, up + step, 0)
                    carrier = (across, up + 2 * step, 0)
                    leaf = (across, up + 3 * step, 0)
                    beyond = (across, up + 4 * step, 0)
                    with self.subTest(layout=label, back=back):
                        found = motion.resolve(PlanView.of(cells), back,
                                               extending=True)
                        self.assertEqual(sorted(found.to_push),
                                         sorted((front, carrier, leaf)))
                        found = motion.resolve(PlanView.of(cells), front,
                                               extending=True)
                        self.assertEqual(sorted(found.to_push),
                                         sorted((carrier, leaf)))
                        found = motion.resolve(PlanView.of(pushed), carrier,
                                               extending=True)
                        self.assertEqual(sorted(found.to_push),
                                         sorted((leaf, beyond)))


class MotionTests(MachineSceneCase):

    AT = (8, FLOOR, 8)

    def test_the_motion_check_finds_no_fault_and_names_every_piston(self):
        """No piston declares a stroke, so each of the sixteen is named as
        not judged, and each back and front pair as moving through one
        cell, as are the top pistons of the two columns, whose carriers'
        returns the model lets reach the other column; nothing is
        written outside the door, since a bottom carrier's return dragging
        the other column down meets obsidian under its back piston."""
        for frame in frames((0, 70, 0))[:2]:
            with self.subTest(frame=frame):
                placed = DOOR.turned(frame)
                found = motion_check(placed)
                self.assertEqual(found.faults, ())
                self.assertEqual(len(found.unjudged), 23)
                for local in PISTONS:
                    cell = placed.world_cell(local)
                    self.assertTrue(any(
                        line.startswith(f"the piston at {cell} declares no "
                                        f"stroke") for line in found.unjudged),
                        local)
                for back, front in zip(BACKS, FRONTS):
                    pair = sorted((placed.world_cell(back),
                                   placed.world_cell(front)),
                                  key=lambda cell: (cell[1], cell[2], cell[0]))
                    self.assertTrue(any(
                        line.startswith(
                            f"the piston at {pair[0]} and the piston at "
                            f"{pair[1]} move through one cell")
                        for line in found.unjudged), back)

    def test_the_rest_model_finds_it_at_rest_with_nothing_jammed(self):
        cells = dict(DOOR.at(0, 70, 0).world_cells())
        report = redstone.rest_state(PlanView.of(cells), list(cells))
        self.assertEqual((report.faults, report.unjudged, report.jammed),
                         ((), (), ()))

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

    def test_the_open_walk_crosses_the_threshold_as_laid(self):
        """The near and far floor cells are the world's; the floor between
        them, under the doorway's middle columns, is the threshold's
        obsidian and the bottom leaves, laid by the door."""
        placed = DOOR.turned(Frame(self.AT, "south"))
        cells = placed.world_cells()
        for local in ((1, -1, -1), (1, -1, 1), (2, -1, -1), (2, -1, 1)):
            self.assertEqual(cells[placed.world_cell(local)].name, OBSIDIAN)
        for local in ((1, -1, 0), (2, -1, 0)):
            self.assertEqual(cells[placed.world_cell(local)].name, SMOOTH)
        for local in (NEAR, FAR):
            self.assertNotIn(placed.world_cell(local), cells)

    def test_the_shut_pose_fills_the_sixteen_doorway_cells(self):
        placed = DOOR.turned(Frame(self.AT, "east", mirrored=True))
        shut = DOOR.shut(placed)
        names = {cell: shut[placed.world_cell(cell)].name
                 for cell in DOORWAY}
        self.assertEqual(names, {**dict.fromkeys(DOORWAY, SMOOTH),
                                 **CARRIED})
        for back, front in zip(BACKS, FRONTS):
            facing = placed.world_cells()[
                placed.world_cell(front)].properties["facing"]
            self.assertEqual(str(shut[placed.world_cell(front)]),
                             str(BlockState("minecraft:piston_head", {
                                 "facing": facing, "short": "false",
                                 "type": "sticky"})))
            self.assertEqual(
                shut[placed.world_cell(back)].properties["extended"], "true")

    def test_a_block_over_the_far_floor_is_the_first_alone(self):
        def blocked(save, placed):
            save.set_block(*placed.world_cell((1, 0, 2)), STONE)

        faults, placed = self.passage(prepare=blocked)
        self.assertEqual(faults, [self.words(self.OPEN, placed)])

    def test_a_far_cell_reached_one_way_is_the_first_alone(self):
        """Reaching :attr:`FAR` is half the open walk: a walk that gets
        there and cannot come back with no jump -- the far cell reached
        and stranded -- is the open walk's fault, the shut walk's answer
        as it was."""
        survey = sys.modules["heaton_voxel.craft.survey"]
        real = survey.reachable
        placed = DOOR.circuit().turned(Frame(self.AT, "south"))
        far = placed.world_cell(FAR)

        def one_way(*args, **kwargs):
            found = real(*args, **kwargs)
            if kwargs.get("allow_jump"):
                return found
            self.assertIn(far, found.reached)
            return survey.ReachMap(found.start, found.box, found.reached,
                                   found.jumped, found.stranded | {far},
                                   found.allow_jump)

        with mock.patch.object(survey, "reachable", one_way):
            faults, placed = self.passage()
        self.assertEqual(faults, [self.words(self.OPEN, placed)])

    def test_the_open_walk_takes_no_jump_and_the_shut_one_any(self):
        survey = sys.modules["heaton_voxel.craft.survey"]
        calls = []
        real = survey.reachable

        def recorded(*args, **kwargs):
            calls.append(kwargs.get("allow_jump"))
            return real(*args, **kwargs)

        with mock.patch.object(survey, "reachable", recorded):
            faults, _ = self.passage()
        self.assertEqual(faults, [])
        self.assertEqual(calls, [False, True])

    def test_a_shut_pose_that_leaves_the_doorway_open_is_the_second(self):
        with mock.patch.object(PistonDoor4, "shut", lambda self, placed: {}):
            faults, placed = self.passage()
        self.assertEqual(faults, [self.words(self.SHUT, placed)])

    def test_it_reads_a_placed_circuit_of_its_own_value_alone(self):
        _, save = self.scene()
        for given in (door(leaf=GLASS).at(*self.AT), "a door"):
            with self.subTest(given=given):
                with self.assertRaises(NBTError) as caught:
                    DOOR.passage(given, save)
                self.assertTrue(str(caught.exception).startswith(
                    "passage reads a placed circuit of <PistonDoor4 "
                    "casing=minecraft:stone leaf=minecraft:smooth_stone>"))

    def test_a_box_over_chunks_that_are_not_there_is_refused(self):
        _, save = self.scene()
        with self.assertRaises(NBTError) as caught:
            DOOR.passage(DOOR.at(100000, FLOOR, 8), save)
        self.assertTrue(str(caught.exception).startswith(
            "passage walks blocks that are not there yet"))


def run_verdicts(made) -> dict:
    """Passes of ``toggle`` at each of the eight frames over every class,
    pinned to each turned layout's own digest: what the writer's tests
    patch ``proven.VERDICTS`` with. No number of the game's is in it."""
    found = []
    digest = toggle().digest()
    for facing, mirrored in FRAMES:
        turned = made.turned(Frame((0, 0, 0), facing, mirrored=mirrored))
        found.append(proven.Verdict(
            facing=facing, mirrored=mirrored, outcome="pass",
            classes=proven.ALL_CLASSES, seams=frozenset(), positional=True,
            scenarios=("toggle",), scenario_digests=(digest,), failed=None,
            rule="piston_door_4x4", family="doors4",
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

    def test_written_at_run_dug_in_and_left_as_written(self):
        """Under passes made for the test, in all eight frames, dug into
        the stone: written at ``run``, every cell as planned; ``finish()``
        finds nothing of it, changes none of its cells, and names each of
        the sixteen pistons as a sink of ``switch`` it does not judge."""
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
                     result.entities), (220, 0, 0))
                self.assertEqual(result.strokes, ())
                lead = "net switch: "
                self.assertEqual(
                    {said[len(lead):].split(": ")[0]
                     for said in result.unjudged if said.startswith(lead)},
                    {str(placed.world_cell(local)) for local in PISTONS})
                standing = {cell: save.get_block(*cell) for cell in planned}
                self.assertEqual({cell: str(state.canonical())
                                  for cell, state in standing.items()},
                                 {cell: str(state)
                                  for cell, state in planned.items()})
                self.assertEqual(placed.verify(save, at_rest=True), [])
                report = b.finish()
                self.assertEqual((report.machines, report.machines_not_at_rest,
                                  report.unsupported, report.machines_checked),
                                 ([], [], [], 1))
                prefix = "machine 'piston door 4x4': not judged: net switch: "
                named = {said[len(prefix):].split(": ")[0]
                         for said in report.machines_unjudged
                         if said.startswith(prefix)}
                self.assertEqual(named, {str(placed.world_cell(local))
                                         for local in PISTONS})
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
            "machine 'piston door 4x4' has not been run in the game as it "
            "would stand here"), str(caught.exception))
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)
        with self.assertRaises(Refused) as caught:
            b.machine(placed, walk=False, dig=True, proof="static")
        self.assertIn("is not judged", str(caught.exception))
        self.assertIn("whether the net reaches the piston at ",
                      str(caught.exception))
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)


class ExportTests(unittest.TestCase):

    def test_the_module_exports_its_rule(self):
        self.assertEqual(door4.__all__, ["PistonDoor4"])


if __name__ == "__main__":
    unittest.main()
