"""Tests for craft.build.machines.door3's ``PistonDoor3``: a doorway three
wide and three high shut by nine sticky pistons, and its twin.

The rows over and under the doorway and the east piston each push one
leaf; the center leaf rides a double extender on the west, carried by a
honey block between four obsidian anchors. Open at rest, the lever shuts
it. Its twin is the same parts with the front piston not sticky, built to
fail. What it lays is written out here literally -- its 113 cells by block,
the states of its pistons, repeaters, observer and lever, its port, net and
volume, its layout digest, its scenario -- never read back from the code
under test, so a change to any of them, which reruns its family in the
game, fails here by name.

Nothing here reads a shipped verdict: the writer's tests patch the verdict
tables with passes made for the test.

* ``RuleTests`` hold the rule as a value: its cells against the design's
  table, by block and by count; the twin differing in the front piston's
  block alone; its volume, the ``clear`` list against the computation that
  found it; its port, net, roles and no strokes; its refusals; its value
  semantics; its scenario step for step and its cases; and its arithmetic,
  a function of its three repeater delays held to the scenario's
  timeouts.
* ``MotionTests`` hold the motion check (no fault, ten unjudged lines), the
  rest model (at rest, nothing jammed), and ``passage``.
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
from heaton_voxel.craft import redstone  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines import door3, proven  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    Net,
    Port,
)
from heaton_voxel.craft.build.machines.door3 import (  # noqa: E402
    PistonDoor3,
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
GLASS = "minecraft:glass"
WIRE = "minecraft:redstone_wire"


def door(casing=STONE, leaf=SMOOTH) -> PistonDoor3:
    return PistonDoor3(casing=casing, leaf=leaf)


DOOR = door()

#: The named cells, local (across, up, out), designed facing south.
DOORWAY = tuple((a, u, 0) for a in range(3) for u in range(3))
TOP = tuple((a, 4, 0) for a in range(3))
BOTTOM = tuple((a, -2, 0) for a in range(3))
EAST, BACK, FRONT = (4, 1, 0), (-4, 1, 0), (-3, 1, 0)
CARRIER, CENTER = (-2, 1, 0), (-1, 1, 0)
LEVER, SWITCH, STAND = (-7, 1, 2), (-6, 1, 2), (-8, -1, 2)
NEAR, FAR = (1, -1, -2), (1, -1, 2)
PISTONS = TOP + BOTTOM + (EAST, BACK, FRONT)
LEAVES = (tuple((a, 3, 0) for a in range(3))
          + tuple((a, -1, 0) for a in range(3)) + ((3, 1, 0), CENTER))
ANCHORS = ((-2, 0, 0), (-2, 2, 0), (-1, 0, 0), (-1, 2, 0))

#: The design's table (DESIGN.md 4.3), the dust and the casing under it.
BUS = ((-6, 0, 2), (-6, 0, 1), (-6, 0, 3), (-6, 0, 4), (-5, 0, 4),
       (-4, 0, 4), (-3, 0, 4), (-2, 0, 4), (-2, 0, 3), (-2, 0, 2))
CLIMB = ((-6, 2, 2), (-5, 3, 2), (-4, 4, 2), (-3, 5, 2), (-2, 5, 2),
         (-1, 5, 2))
TOP_LINE = ((-1, 5, 0), (0, 5, 0), (1, 5, 0), (2, 5, 0), (3, 5, 0),
            (4, 5, 0))
STEP_EAST = ((5, 4, 0), (5, 3, 1), (4, 2, 1))
STEP_DOWN = ((-1, -1, 3), (-1, -2, 2), (0, -2, 2), (1, -2, 2), (2, -2, 2))
DUST = (BUS + ((-6, 1, 0), (-3, 1, 2)) + CLIMB + TOP_LINE + STEP_EAST
        + STEP_DOWN)


def under(cell):
    return (cell[0], cell[1] - 1, cell[2])


#: The fifty casing cells: the frame, the lever's block, the bus's floor,
#: the extender's feeds, the observer's neighbors, the cap, the casing
#: under the climb, the top line, the steps and the repeater, the cellar,
#: the walkway's floor.
CASING = (((3, 0, 0), (3, 2, 0), (-1, 3, 0), (3, 3, 0), (-1, -1, 0),
           (3, -1, 0), SWITCH)
          + tuple(under(cell) for cell in BUS) + ((-2, -1, 1),)
          + ((-6, 0, 0), (-5, 0, 0), (-3, 0, 2), (-4, 1, 2), (-3, 1, 1),
             (-2, 1, 2))
          + tuple(under(cell) for cell in CLIMB[1:])
          + ((-1, 4, 0), (3, 4, 0), (4, 4, 0))
          + tuple(under(cell) for cell in STEP_EAST)
          + tuple(under(cell) for cell in STEP_DOWN if cell != (-1, -1, 3))
          + ((-1, -2, 3), (-1, 4, 1))
          + tuple((a, -3, 1) for a in range(3))
          + tuple((a, -1, out) for a in range(3) for out in (1, 2)))

#: The states the table names beyond a plain block.
STATES = {
    **{cell: "minecraft:sticky_piston[extended=false,facing=down]"
       for cell in TOP},
    **{cell: "minecraft:sticky_piston[extended=false,facing=up]"
       for cell in BOTTOM},
    EAST: "minecraft:sticky_piston[extended=false,facing=west]",
    BACK: "minecraft:sticky_piston[extended=false,facing=east]",
    FRONT: "minecraft:sticky_piston[extended=false,facing=east]",
    (-5, 1, 0): ("minecraft:repeater[delay=4,facing=west,locked=false,"
                 "powered=false]"),
    (-2, 0, 1): ("minecraft:repeater[delay=2,facing=south,locked=false,"
                 "powered=false]"),
    (-1, 5, 1): ("minecraft:repeater[delay=1,facing=south,locked=false,"
                 "powered=false]"),
    **{(a, -2, 1): ("minecraft:repeater[delay=1,facing=south,locked=false,"
                    "powered=false]") for a in range(3)},
    (-4, 1, 1): "minecraft:observer[facing=north,powered=false]",
    LEVER: "minecraft:lever[face=wall,facing=west,powered=false]",
}

#: The volume: the doorway swept, the cells before and behind it for
#: access, and the twelve clear cells.
HONEY_LINE = ((-2, 1, -1), (-1, 1, -1), (-2, 1, 1), (-1, 1, 1))
DUST_CUTS = ((-6, 1, 1), (-6, 3, 2), (-5, 4, 2), (-4, 5, 2), (-1, 0, 3),
             (4, 3, 1), (5, 4, 1), (5, 5, 0))

#: What the game's verdicts for it will be pinned to, and its twin's: the
#: digests of the prototype the design's runs used, cell for cell.
LAYOUT_DIGEST = ("f77b8b834699a569436bbda5b8674e19"
                 "c8467dca8469975551a5e7cb3a769642")
TWIN_DIGEST = ("83a953ba97c9d9cbdf9bd9969dd61a69"
               "960c7087cd763ad6b3dd7c14a8e41bf6")


def toggle(leaf: str = SMOOTH) -> Scenario:
    """The door's one scenario, written out again by hand from the
    design's 4.3."""
    return Scenario("toggle", (
        Snapshot("rest"), Wake(), Unchanged("rest"),
        Use(LEVER), Still(timeout=80, name="closed"),
        Expect((0, 1, 0), block=HONEY),
        *(Expect(cell, block=leaf) for cell in DOORWAY if cell != (0, 1, 0)),
        *(Expect(cell, {"extended": "true"})
          for cell in TOP + BOTTOM + (EAST, BACK)),
        Expect(CARRIER, {"extended": "true"}),
        Use(LEVER), Still(timeout=100, name="opened"),
        *(Expect(cell, block=AIR) for cell in DOORWAY),
        *(Expect(cell, block=leaf) for cell in LEAVES),
        Expect(CARRIER, block=HONEY),
        Unchanged("rest", name="restored"),
    ))


def frames(origin=(0, 0, 0)):
    return [Frame(origin, facing, mirrored=mirrored)
            for facing, mirrored in FRAMES]


class RuleTests(unittest.TestCase):

    def test_its_cells_are_the_designs_table(self):
        """113 blocks: 50 casing, 32 dust, 9 sticky pistons, 8 leaves, 6
        repeaters, 4 anchors, a lever, an observer, the honey and the
        cover, each where the table puts it."""
        blocks = DOOR.circuit().blocks
        self.assertEqual(len(blocks), 113)
        self.assertEqual(Counter(state.name for state in blocks.values()),
                         Counter({STONE: 50, WIRE: 32,
                                  "minecraft:sticky_piston": 9, SMOOTH: 8,
                                  "minecraft:repeater": 6, OBSIDIAN: 4,
                                  "minecraft:lever": 1,
                                  "minecraft:observer": 1, HONEY: 1,
                                  GLASS: 1}))
        expected = dict.fromkeys(CASING, STONE)
        self.assertEqual(len(expected), 50)
        expected.update(dict.fromkeys(DUST, WIRE))
        expected.update(dict.fromkeys(LEAVES, SMOOTH))
        expected.update(dict.fromkeys(ANCHORS, OBSIDIAN))
        expected.update({CARRIER: HONEY, (-1, -1, 2): GLASS})
        expected.update({cell: text.split("[")[0]
                         for cell, text in STATES.items()})
        self.assertEqual({cell: state.name for cell, state in blocks.items()},
                         expected)
        for cell, text in STATES.items():
            self.assertEqual(str(blocks[cell]), text, cell)

    def test_its_layout_digests(self):
        self.assertEqual(DOOR.circuit().layout_digest(), LAYOUT_DIGEST)
        self.assertEqual(DOOR.twin().layout_digest(), TWIN_DIGEST)

    def test_the_twin_differs_in_the_front_pistons_block_alone(self):
        made, twin = DOOR.circuit(), DOOR.twin()
        self.assertEqual([cell for cell in made.blocks
                          if made.blocks[cell] != twin.blocks.get(cell)],
                         [FRONT])
        self.assertEqual(sorted(made.blocks), sorted(twin.blocks))
        self.assertEqual(str(twin.blocks[FRONT]),
                         "minecraft:piston[extended=false,facing=east]")
        self.assertEqual((twin.ports, twin.nets, twin.volume, twin.strokes,
                          twin.casing, twin.roles),
                         (made.ports, made.nets, made.volume, made.strokes,
                          made.casing, made.roles))
        self.assertEqual((made.name, twin.name),
                         ("piston door 3x3",
                          "piston door 3x3, front piston not sticky"))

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
        expected.update(dict.fromkeys(HONEY_LINE + DUST_CUTS, "clear"))
        self.assertEqual(volume, expected)
        self.assertEqual(len([v for v in volume.values() if v == "clear"]),
                         12)

    def test_the_clear_list_is_the_honey_line_and_the_computed_cuts(self):
        """Stone stood in each empty cell of the box grown by one, each
        dust's shape read again: the cells that change one are the dust
        cuts, and the clear list is they and the honey line's four."""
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
        self.assertEqual(sorted(PistonDoor3.CLEAR),
                         sorted(HONEY_LINE + tuple(cuts)))

    # -- what it takes and refuses -------------------------------------------

    def refused(self, words: str, error=NBTError, **given):
        given.setdefault("casing", STONE)
        given.setdefault("leaf", SMOOTH)
        with self.assertRaises(error) as caught:
            PistonDoor3(**given)
        self.assertEqual(str(caught.exception), words)

    def test_a_casing_that_carries_no_signal_is_refused_by_its_own_row(self):
        self.refused("PistonDoor3 refuses casing=minecraft:glass: it carries "
                     "no signal, and the lever's power must pass through the "
                     "block it hangs on to the dust on it and under it, the "
                     "east line's through the block behind the east piston, "
                     "and the observer's pulse through the block behind the "
                     "front piston's home", casing=GLASS)

    def test_a_leaf_with_no_full_top_is_refused_by_its_own_row(self):
        slab = "minecraft:smooth_stone_slab[type=bottom]"
        self.refused("PistonDoor3 refuses leaf=minecraft:smooth_stone_slab"
                     "[type=bottom,waterlogged=false]: a walker crosses the "
                     "bottom row's leaves, the doorway's floor at rest: its "
                     "top is not full", leaf=slab)

    def test_a_leaf_the_role_refuses_is_refused_in_the_roles_words(self):
        for leaf in (OBSIDIAN, HONEY, "minecraft:sand"):
            with self.subTest(leaf=leaf):
                with self.assertRaises(NBTError) as caught:
                    PistonDoor3(casing=STONE, leaf=leaf)
                self.assertTrue(str(caught.exception).startswith(
                    f"PistonDoor3 refuses leaf={leaf}: "), caught.exception)

    def test_a_palette_none_a_mix_a_material_or_no_block_is_refused(self):
        mix = Mix([(STONE, 1), ("minecraft:andesite", 1)])
        for argument in ("casing", "leaf"):
            for given in (FROM_PALETTE, None, mix, Material(STONE), 3):
                with self.subTest(argument=argument, given=given):
                    with self.assertRaises(TypeError):
                        PistonDoor3(**{"casing": STONE, "leaf": SMOOTH,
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
        self.assertEqual(repr(DOOR), "<PistonDoor3 casing=minecraft:stone "
                                     "leaf=minecraft:smooth_stone>")
        with self.assertRaises(AttributeError):
            DOOR.casing = STONE
        self.assertIs(DOOR.circuit(), DOOR.circuit())

    def test_the_2x2_rule_names_it_for_3_by_3(self):
        with self.assertRaises(NBTError) as caught:
            PistonDoor(3, 3, casing=STONE, leaf=SMOOTH)
        self.assertIn("PistonDoor3(casing=, leaf=)", str(caught.exception))

    # -- what the game is asked ----------------------------------------------

    def test_its_scenario_step_for_step(self):
        self.assertEqual(DOOR.scenarios(), (toggle(),))
        self.assertEqual(door(leaf=GLASS).scenarios(), (toggle(GLASS),))
        steps = toggle().steps
        stills = [i for i, step in enumerate(steps)
                  if isinstance(step, Still)]
        self.assertFalse(any(isinstance(step, Snapshot)
                             for step in steps[stills[0]:]))

    def test_its_cases(self):
        made = DOOR.cases()
        self.assertEqual([(case[0], case[3]) for case in made],
                         [("piston_door_3x3", "pass"),
                          ("piston_door_3x3_twin", "fail")])
        self.assertIs(made[0][1], DOOR.circuit())
        self.assertIs(made[1][1], DOOR.twin())
        self.assertEqual(made[0][2], (toggle(),))

    def test_its_arithmetic_is_a_function_of_its_delays(self):
        """Read off the circuit's own repeaters -- delay 1 before the rows,
        2 before the anchor, 4 before the back piston -- the arithmetic is
        shut at 13 and open at 14, each under its scenario's timeout; and
        it moves with the delays: the back piston's sets both."""
        blocks = DOOR.circuit().blocks

        def delay(cell):
            return int(blocks[cell].properties["delay"])

        rows = {delay(cell) for cell in ((-1, 5, 1),)
                + tuple((a, -2, 1) for a in range(3))}
        self.assertEqual(rows, {1})
        timing = _arithmetic(1, delay((-2, 0, 1)), delay((-5, 1, 0)))
        self.assertEqual(dict(timing), dict(PistonDoor3.arithmetic()))
        self.assertEqual((timing["closed"], timing["opened"]), (13, 14))
        self.assertEqual([tick for tick, _ in timing["shutting"]],
                         [2, 4, 8, 10, 11, 13])
        self.assertEqual([tick for tick, _ in timing["opening"]],
                         [2, 4, 8, 10, 11, 12, 14])
        timeouts = {step.name: step.timeout for step in toggle().steps
                    if isinstance(step, Still)}
        self.assertEqual(timeouts, {"closed": 80, "opened": 100})
        self.assertLess(timing["closed"], timeouts["closed"])
        self.assertLess(timing["opened"], timeouts["opened"])
        # Only (1, 2, 4) has been run; what the arithmetic claims beyond
        # it is that the back piston's delay moves both ends alike.
        later = _arithmetic(1, 2, 5)
        self.assertEqual((later["closed"] - timing["closed"],
                          later["opened"] - timing["opened"]), (2, 2))
        for rows, front, back in ((1, 2, 2), (2, 2, 4), (0, 2, 4),
                                  (1, 4, 2)):
            with self.subTest(delays=(rows, front, back)):
                with self.assertRaises(NBTError) as caught:
                    _arithmetic(rows, front, back)
                self.assertIn("0 < rows < front < back",
                              str(caught.exception))


class MotionTests(MachineSceneCase):

    AT = (8, FLOOR, 8)

    def test_the_motion_check_finds_no_fault_and_names_ten_lines(self):
        """No piston declares a stroke, so each is named as not judged, and
        the back and front pistons as moving through one cell."""
        for frame in frames((0, 70, 0))[:2]:
            with self.subTest(frame=frame):
                placed = DOOR.turned(frame)
                found = motion_check(placed)
                self.assertEqual(found.faults, ())
                self.assertEqual(len(found.unjudged), 10)
                for local in PISTONS:
                    cell = placed.world_cell(local)
                    self.assertTrue(any(
                        line.startswith(f"the piston at {cell} declares no "
                                        f"stroke") for line in found.unjudged),
                        local)
                self.assertTrue(any(
                    line.startswith(f"the piston at {placed.world_cell(BACK)} "
                                    f"and the piston at "
                                    f"{placed.world_cell(FRONT)} move through "
                                    f"one cell") for line in found.unjudged))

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

    def test_the_shut_pose_fills_the_nine_doorway_cells(self):
        placed = DOOR.turned(Frame(self.AT, "east", mirrored=True))
        shut = DOOR.shut(placed)
        names = {cell: shut[placed.world_cell(cell)].name
                 for cell in DOORWAY}
        self.assertEqual(names, {**dict.fromkeys(DOORWAY, SMOOTH),
                                 (0, 1, 0): HONEY})
        self.assertEqual(str(shut[placed.world_cell(CENTER)]),
                         str(BlockState("minecraft:piston_head", {
                             "facing": placed.world_cells()[
                                 placed.world_cell(FRONT)].properties[
                                     "facing"],
                             "short": "false", "type": "sticky"})))

    def test_a_block_over_the_far_floor_is_the_first_alone(self):
        def blocked(save, placed):
            save.set_block(*placed.world_cell((1, 0, 2)), STONE)

        faults, placed = self.passage(prepare=blocked)
        self.assertEqual(faults, [self.words(self.OPEN, placed)])

    def test_a_far_floor_reached_with_no_way_back_is_the_first(self):
        """An iron door nothing opens over the near floor: a walk steps out
        of it and through the doorway, and nothing lets it back in."""
        def one_way(save, placed):
            x, y, z = placed.world_cell(NEAR)
            save.set_block(x, y + 1, z, "minecraft:iron_door[facing=north,"
                           "half=lower,hinge=left,open=false,powered=false]")
            save.set_block(x, y + 2, z, "minecraft:iron_door[facing=north,"
                           "half=upper,hinge=left,open=false,powered=false]")

        faults, placed = self.passage(prepare=one_way)
        self.assertEqual(faults, [self.words(self.OPEN, placed)])

    def test_the_open_walk_takes_no_jump_and_the_shut_one_any(self):
        """Pinned by the calls themselves, as the hidden door's are: the
        open walk with ``allow_jump=False``, the shut one with
        ``allow_jump=True``."""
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
        with mock.patch.object(PistonDoor3, "shut", lambda self, placed: {}):
            faults, placed = self.passage()
        self.assertEqual(faults, [self.words(self.SHUT, placed)])

    def test_it_reads_a_placed_circuit_of_its_own_value_alone(self):
        _, save = self.scene()
        for given in (door(leaf=GLASS).at(*self.AT), "a door"):
            with self.subTest(given=given):
                with self.assertRaises(NBTError) as caught:
                    DOOR.passage(given, save)
                self.assertTrue(str(caught.exception).startswith(
                    "passage reads a placed circuit of <PistonDoor3 "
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
            rule="piston_door_3x3", family="doors3",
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
        the nine pistons as a sink of ``switch`` it does not judge."""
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
                     result.entities), (113, 0, 0))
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
                prefix = "machine 'piston door 3x3': not judged: net switch: "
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
            "machine 'piston door 3x3' has not been run in the game as it "
            "would stand here"), str(caught.exception))
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)
        with self.assertRaises(Refused) as caught:
            b.machine(placed, walk=False, dig=True, proof="static")
        self.assertIn("whether the net reaches the piston at "
                      f"{placed.world_cell(BACK)} is not judged",
                      str(caught.exception))
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)


class ExportTests(unittest.TestCase):

    def test_the_module_exports_its_rule(self):
        self.assertEqual(door3.__all__, ["PistonDoor3"])


if __name__ == "__main__":
    unittest.main()
