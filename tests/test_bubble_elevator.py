"""BubbleElevator, the later track's group 13's water elevator (DESIGN.md
section 4.1): two shafts of bubble columns side by side, one over soul sand
that carries a body up and one over a magma block that takes it down, each
opening two ladders hung on the glass between them.

* the rule as a value: its cells at rises 3, 5, 8 and 32 held to the
  design's table, written out here cell by cell from the review's
  ``final.py`` ``elevator()``, the layout its development run ``rlift1``
  rode -- never read back from the code under test -- ``11 rise + 38``
  blocks; its volume, ports and no net; its tiles, one tiling digest at
  every rise from 3 to 32 and one placed tiling digest a frame; its eight
  frames, its mirror and a schematic and back; its twin on magma; a rise
  of 2 or 33 refused by name;
* its passage, over the stone scene: held for the rule at 3, 8 and 32 in
  two frames; failing for the twin at its first clause; and
  ``_ride_faults`` over an overlay with soul sand and rising columns under
  both shafts failing at its second, at 3, 8 and 32 -- the way home gone,
  which a walk over open ground would find off the landing's edge;
* its scenario step for step, the rider's tag composed from
  ``stock.RIDER``, and its cases compiled through the probe in eight
  frames under a plan with entities;
* its words: ``describe()`` names the missing rail and the drop, and the
  module spells no entity's id;
* written by ``Builder.machine`` at ``proof="static"`` over the 26.4.1
  scene, every check passing and the rider's ride named not judged.

Nothing here starts the game or reads a shipped verdict.
"""

from __future__ import annotations

import copy
import importlib
import inspect
import os
import pickle
import re
import sys
import unittest
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build._common import AIR  # noqa: E402
from heaton_voxel.craft.build.machines import (  # noqa: E402
    mixin, proven, shafts, stock)
from heaton_voxel.craft.build.machines.circuit import Circuit  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FRAMES, Present, Snapshot, Spawn, Unchanged, Wait, Wake)
from heaton_voxel.craft.build.machines.shafts import (  # noqa: E402
    BubbleElevator, _ride_faults)
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.survey import StepSpace, contained, settled  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from tests import test_machine  # noqa: E402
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

GLASS = "minecraft:glass"
SOUL = "minecraft:soul_sand"
MAGMA = "minecraft:magma_block"
UP = "minecraft:bubble_column[drag=false]"
DOWN = "minecraft:bubble_column[drag=true]"
LADDER_WEST = "minecraft:ladder[facing=west,waterlogged=false]"
LADDER_EAST = "minecraft:ladder[facing=east,waterlogged=false]"

#: The rises the layout is held at: the least, a sample, the seeded lift's
#: and the most.
RISES = (3, 5, 8, 32)

#: The rises the passage is walked at.
WALKED = (3, 8, 32)

#: Where the elevator is stood: the floor block under its (0, 0, 0).
AT = (8, FLOOR, 8)

#: The frames the passage is walked in: as designed, and turned and
#: mirrored.
PASSAGE_FRAMES = (Frame(AT, "south"), Frame(AT, "east", mirrored=True))

#: What the writer names, below run, of a body's ride.
RIDE = ("the ride: what its water carries from one opening to the other, "
        "and when -- nothing here follows a body in water, and the proof "
        "line says the game has not run this layout")


def design_cells(rise: int, *, twin: bool = False) -> dict:
    """DESIGN.md 4.1's table at ``rise``, transcribed loop for loop from the
    review's ``final.py`` ``elevator()``, each cell its state's text."""
    found = {(0, -1, 0): MAGMA if twin else SOUL, (2, -1, 0): MAGMA}
    opens = {0, 1, rise, rise + 1}
    for y in range(0, rise + 2):
        found[(0, y, 0)] = DOWN if twin else UP
        found[(2, y, 0)] = DOWN
        for cell in ((-1, y, 0), (1, y, 0), (3, y, 0),
                     (0, y, -1), (1, y, -1), (2, y, -1)):
            found[cell] = GLASS
        found[(0, y, 1)] = LADDER_WEST if y in opens else GLASS
        found[(2, y, 1)] = LADDER_EAST if y in opens else GLASS
        found[(1, y, 1)] = GLASS
    for x in (0, 2):
        found[(x, rise + 2, 0)] = GLASS
        found[(x, rise + 2, 1)] = GLASS
    found[(1, -1, 0)] = GLASS
    for x in range(3):
        found[(x, -1, 1)] = GLASS
        found[(x, rise - 1, 2)] = GLASS
        found[(x, rise - 1, 3)] = GLASS
    return found


def design_volume(rise: int) -> dict:
    """The cells the design keeps clear: two over each landing cell and two
    before each foot opening."""
    found = {}
    for x in range(3):
        for z in (2, 3):
            found[(x, rise, z)] = "clear"
            found[(x, rise + 1, z)] = "clear"
    for x in (0, 2):
        found[(x, 0, 2)] = "clear"
        found[(x, 1, 2)] = "clear"
    return found


def said(circuit) -> dict:
    """A circuit's blocks, each state's canonical text."""
    return {cell: str(state.canonical())
            for cell, state in circuit.blocks.items()}


def canonical(cells: dict) -> dict:
    return {cell: str(BlockState.parse(text).canonical())
            for cell, text in cells.items()}


def laid(placed) -> dict:
    """A placed circuit over the world: its volume as air, its cells."""
    found = dict.fromkeys(placed.world_volume(), AIR)
    found.update(placed.world_cells())
    return found


def walk_box(placed, rise: int) -> tuple:
    """The box of the rule's own columns, world corners: across 0..2, out
    0..3, up -2..rise + 4."""
    a = placed.world_cell((0, -2, 0))
    b = placed.world_cell((2, rise + 4, 3))
    return (tuple(map(min, a, b)), tuple(map(max, a, b)))


def both_rising(placed, rise: int) -> dict:
    """``placed`` laid over the world with soul sand and rising columns
    under the down shaft too: two ways up and none down."""
    found = laid(placed)
    found[placed.world_cell((2, -1, 0))] = BlockState(SOUL)
    for y in range(rise + 2):
        found[placed.world_cell((2, y, 0))] = BlockState.parse(UP)
    return found


def both_sinking(placed, rise: int) -> dict:
    """``placed`` laid over the world with magma and dragging columns under
    the up shaft too: the twin at any rise."""
    found = laid(placed)
    found[placed.world_cell((0, -1, 0))] = BlockState(MAGMA)
    for y in range(rise + 2):
        found[placed.world_cell((0, y, 0))] = BlockState.parse(DOWN)
    return found


class LayoutTests(unittest.TestCase):

    def test_it_lays_the_design_table_at_rises_3_5_8_and_32(self):
        for rise in RISES:
            with self.subTest(rise=rise):
                made = BubbleElevator(rise).circuit()
                self.assertEqual(said(made), canonical(design_cells(rise)))
                self.assertEqual(len(made.blocks), 11 * rise + 38)
                self.assertEqual(len(made.parts), 11 * rise + 38)
                (x0, y0, z0), (x1, y1, z1) = made.at(0, 0, 0).box()
                self.assertEqual((x0, y0, z0), (-1, 0, -1),
                                 "the soul sand stands in the floor course")
                self.assertEqual((x1, y1, z1), (3, rise + 3, 3))

    def test_the_columns_are_bubbles_and_the_ladders_plain_blocks(self):
        made = BubbleElevator(5).circuit()
        kinds = {part.at: part.kind for part in made.parts}
        self.assertEqual({kinds[(x, y, 0)] for x in (0, 2)
                          for y in range(7)}, {"bubbles"})
        self.assertEqual({kinds[(x, y, 1)] for x in (0, 2)
                          for y in (0, 1, 5, 6)}, {"block"})
        self.assertFalse([part for part in made.parts
                          if part.kind in ("stream", "water")])

    def test_its_volume(self):
        for rise in (3, 32):
            with self.subTest(rise=rise):
                self.assertEqual(dict(BubbleElevator(rise).circuit().volume),
                                 design_volume(rise))

    def test_its_four_entity_ports_and_no_net(self):
        rise = 8
        made = BubbleElevator(rise).circuit()
        self.assertEqual(
            {name: (port.cell, port.face, port.kind)
             for name, port in made.ports.items()},
            {"up": ((0, 0, 1), "south", "entity_in"),
             "top": ((0, rise, 1), "south", "entity_out"),
             "down": ((2, rise, 1), "south", "entity_in"),
             "out": ((2, 0, 1), "south", "entity_out")})
        self.assertEqual(tuple(made.nets), ())
        self.assertEqual(tuple(made.strokes), ())

    def test_its_tiles_are_one_tiling_at_every_rise(self):
        unit = tuple(sorted(
            [(0, 2, 0), (2, 2, 0), (-1, 2, 0), (1, 2, 0), (3, 2, 0),
             (0, 2, -1), (1, 2, -1), (2, 2, -1),
             (0, 2, 1), (1, 2, 1), (2, 2, 1)]))
        digests = set()
        for rise in range(BubbleElevator.LEAST, BubbleElevator.MOST + 1):
            with self.subTest(rise=rise):
                made = BubbleElevator(rise).circuit()
                tiles = made.tiles
                self.assertEqual((tiles.count, tuple(tiles.step)),
                                 (rise - 2, (0, 1, 0)))
                self.assertEqual(tuple(tiles.unit), unit)
                cells = set(made.blocks) | set(made.volume)
                tail = {c for c in cells if c[1] >= rise
                        or (c[1] == rise - 1 and c[2] >= 2)}
                self.assertEqual(set(tiles.tail), tail)
                self.assertEqual(tuple(tiles.items), ())
                digests.add(made.tiling_digest())
        self.assertEqual(len(digests), 1)

    def test_each_frame_has_one_placed_tiling_at_every_rise(self):
        for facing, mirrored in FRAMES:
            frame = Frame(AT, facing, mirrored=mirrored)
            with self.subTest(facing=facing, mirrored=mirrored):
                self.assertEqual(
                    len({BubbleElevator(rise).turned(frame)
                         .placed_tiling_digest() for rise in RISES}), 1)

    def test_its_eight_frames_and_its_mirror(self):
        made = BubbleElevator(5).circuit()
        placed = {}
        for facing, mirrored in FRAMES:
            turned = made.turned(Frame(AT, facing, mirrored=mirrored))
            self.assertEqual(turned.unplaced(), made)
            self.assertEqual(len(turned.world_cells()), 11 * 5 + 38)
            placed[(facing, mirrored)] = turned.placed_digest()
        self.assertEqual(len(set(placed.values())), 8)
        mirror = made.mirrored()
        self.assertNotEqual(mirror, made)
        self.assertEqual(mirror.mirrored(), made)
        self.assertEqual(mirror.layout_digest(),
                         placed[("south", True)])

    def test_it_goes_through_a_schematic_and_back(self):
        made = BubbleElevator(5).circuit()
        read = Circuit.from_schematic(made.to_schematic(proven.DATA_VERSION),
                                      name=made.name)
        self.assertEqual(read.layout_digest(), made.layout_digest())
        self.assertEqual((read.parts, dict(read.volume), read.ports),
                         (made.parts, dict(made.volume), made.ports))
        # A schematic keeps the cells, the ports and the volume; its tiles
        # are the rule's to say again.
        self.assertIsNone(read.tiles)
        self.assertEqual(read, shafts._made(5, twin=False, tiled=False,
                                            name=made.name))
        for facing, mirrored in FRAMES:
            with self.subTest(facing=facing, mirrored=mirrored):
                turned = made.turned(Frame(AT, facing, mirrored=mirrored))
                again = Circuit.from_schematic(
                    turned.to_schematic(proven.DATA_VERSION))
                self.assertEqual(again.layout_digest(),
                                 turned.placed_digest())

    def test_the_twin_stands_on_magma_at_rise_3_with_no_tiles(self):
        for rise in (3, 8):
            with self.subTest(rise=rise):
                twin = BubbleElevator(rise).twin()
                self.assertEqual(said(twin),
                                 canonical(design_cells(3, twin=True)))
                self.assertIsNone(twin.tiles)
                self.assertEqual(twin.name, "bubble elevator, on magma")
        rule = said(BubbleElevator(3).circuit())
        twin = said(BubbleElevator(3).twin())
        self.assertEqual(
            sorted(cell for cell in rule if rule[cell] != twin[cell]),
            [(0, y, 0) for y in range(-1, 5)])


class RefusalTests(unittest.TestCase):

    def test_a_rise_outside_3_to_32_is_refused_by_name(self):
        for rise, piece in ((2, "rises 3 to 32 blocks, not 2"),
                            (0, "rises 3 to 32 blocks, not 0"),
                            (33, "rises 32 blocks at most, not 33")):
            with self.subTest(rise=rise):
                with self.assertRaises(NBTError) as caught:
                    BubbleElevator(rise)
                self.assertIn(piece, str(caught.exception))
                self.assertIn("BubbleElevator", str(caught.exception))
        for rise in (True, 3.0, "3", None):
            with self.subTest(rise=rise):
                with self.assertRaises(TypeError):
                    BubbleElevator(rise)

    def test_its_bounds(self):
        self.assertEqual((BubbleElevator.LEAST, BubbleElevator.MOST,
                          BubbleElevator.UNITS),
                         (3, 32, (3, 4, 5)))
        BubbleElevator(3)
        BubbleElevator(32)


class ValueTests(unittest.TestCase):

    def test_it_is_a_value(self):
        a, b = BubbleElevator(5), BubbleElevator(5)
        self.assertEqual(a, b)
        self.assertEqual(hash(a), hash(b))
        self.assertNotEqual(a, BubbleElevator(6))
        self.assertIs(copy.copy(a), a)
        self.assertIs(copy.deepcopy(a), a)
        self.assertEqual(pickle.loads(pickle.dumps(a)), a)
        self.assertEqual(repr(a), "<BubbleElevator rise=5>")
        with self.assertRaises(AttributeError):
            a.rise = 6
        with self.assertRaises(AttributeError):
            del a._rise
        self.assertIs(a.circuit(), a.circuit())

    def test_it_has_no_casing(self):
        self.assertIsNone(BubbleElevator(3).casing)

    def test_at_and_turned_place_its_circuit(self):
        rule = BubbleElevator(4)
        self.assertEqual(rule.at(*AT), rule.circuit().at(*AT))
        frame = Frame(AT, "west", mirrored=True)
        self.assertEqual(rule.turned(frame), rule.circuit().turned(frame))
        self.assertEqual(rule.landing, (0, 3, 2))
        self.assertEqual(BubbleElevator.DOORSTEP, (0, -1, 2))


class PassageTests(MachineSceneCase):
    """The placed elevator laid over the stone scene as a plan, nothing
    written."""

    def test_its_water_is_at_rest_and_held_and_the_twins(self):
        _, save = self.scene()
        for rise, twin in ((3, False), (32, False), (3, True)):
            for frame in PASSAGE_FRAMES:
                with self.subTest(rise=rise, twin=twin, frame=frame):
                    rule = BubbleElevator(rise)
                    made = rule.twin() if twin else rule.circuit()
                    cells = made.turned(frame).world_cells()
                    found = contained(save, cells)
                    self.assertEqual((found.leaks, found.standing), ([], []))
                    self.assertEqual(settled(save, cells), [])

    def test_the_rule_rides_up_and_home_at_3_8_and_32(self):
        _, save = self.scene()
        for rise in WALKED:
            for frame in PASSAGE_FRAMES:
                with self.subTest(rise=rise, frame=frame):
                    rule = BubbleElevator(rise)
                    self.assertEqual(rule.passage(rule.turned(frame), save),
                                     [])

    def test_the_twin_fails_at_its_first_clause(self):
        _, save = self.scene()
        for rise in WALKED:
            for frame in PASSAGE_FRAMES:
                with self.subTest(rise=rise, frame=frame):
                    rule = BubbleElevator(rise)
                    twin = rule.twin().turned(frame)
                    door = twin.world_cell(BubbleElevator.DOORSTEP)
                    landing = twin.world_cell((0, 2, 2))
                    self.assertEqual(rule.passage(twin, save), [
                        f"nobody rises from {door} to the landing at "
                        f"{landing}"])

    def test_both_columns_sinking_fail_at_the_first_clause(self):
        _, save = self.scene()
        for rise in WALKED:
            with self.subTest(rise=rise):
                placed = BubbleElevator(rise).turned(PASSAGE_FRAMES[1])
                space = StepSpace(save, overlay=both_sinking(placed, rise))
                door = placed.world_cell(BubbleElevator.DOORSTEP)
                landing = placed.world_cell((0, rise - 1, 2))
                self.assertEqual(
                    _ride_faults(space, door, landing, walk_box(placed, rise)),
                    [f"nobody rises from {door} to the landing at "
                     f"{landing}"])

    def test_both_columns_rising_fail_at_the_second_clause(self):
        _, save = self.scene()
        for rise in WALKED:
            for frame in PASSAGE_FRAMES:
                with self.subTest(rise=rise, frame=frame):
                    placed = BubbleElevator(rise).turned(frame)
                    space = StepSpace(save,
                                      overlay=both_rising(placed, rise))
                    door = placed.world_cell(BubbleElevator.DOORSTEP)
                    landing = placed.world_cell((0, rise - 1, 2))
                    box = walk_box(placed, rise)
                    self.assertEqual(
                        _ride_faults(space, door, landing, box),
                        [f"a rider reaches {landing} and has no way back "
                         f"down"])
                    # The rule's own overlay, through the same function,
                    # holds: the fault is the columns'.
                    space = StepSpace(save, overlay=laid(placed))
                    self.assertEqual(
                        _ride_faults(space, door, landing, box), [])

    def test_off_its_own_columns_the_way_home_is_a_fall(self):
        """Why the box: walked over open ground, a rider with no way down
        either shaft comes home off the landing's open edge, so the second
        clause would pass a shaft with both columns rising."""
        _, save = self.scene()
        rise = 8
        placed = BubbleElevator(rise).turned(PASSAGE_FRAMES[0])
        space = StepSpace(save, overlay=both_rising(placed, rise))
        door = placed.world_cell(BubbleElevator.DOORSTEP)
        landing = placed.world_cell((0, rise - 1, 2))
        low, high = walk_box(placed, rise)
        wide = ((low[0] - 3, low[1], low[2] - 3),
                (high[0] + 3, high[1], high[2] + 3))
        self.assertEqual(_ride_faults(space, door, landing, wide), [])

    def test_nowhere_to_stand_on_the_doorstep_is_the_first_fault(self):
        _, save = self.scene()
        rise = 3
        placed = BubbleElevator(rise).turned(PASSAGE_FRAMES[0])
        cells = laid(placed)
        cells[placed.world_cell((0, 0, 2))] = BlockState(GLASS)
        door = placed.world_cell(BubbleElevator.DOORSTEP)
        landing = placed.world_cell((0, rise - 1, 2))
        self.assertEqual(
            _ride_faults(StepSpace(save, overlay=cells), door, landing,
                         walk_box(placed, rise)),
            [f"nobody rises from {door} to the landing at {landing}"])

    def test_passage_walks_the_box_of_its_own_columns_from_the_doorstep(
            self):
        """What passage hands its walk: the doorstep's world cell, the
        landing's, and the box across 0..2, out 0..3, up -2..rise + 4,
        turned with the frame -- in both frames."""
        _, save = self.scene()
        for rise in (3, 8):
            for frame in PASSAGE_FRAMES:
                with self.subTest(rise=rise, frame=frame):
                    rule = BubbleElevator(rise)
                    placed = rule.turned(frame)
                    with mock.patch.object(shafts, "_ride_faults",
                                           return_value=[]) as walk:
                        self.assertEqual(rule.passage(placed, save), [])
                    walk.assert_called_once()
                    space, near, landing, box = walk.call_args.args
                    self.assertIsInstance(space, StepSpace)
                    self.assertEqual(
                        near, placed.world_cell(BubbleElevator.DOORSTEP))
                    self.assertEqual(
                        landing, placed.world_cell(rule.landing))
                    self.assertEqual(box, walk_box(placed, rise))

    def test_passage_lays_its_volume_as_air_over_the_world(self):
        """A block of the world's in a clear cell before a foot opening is
        read as the air the rule keeps there, so the walk reads the same
        before the machine is written and after."""
        _, save = self.scene()
        rule = BubbleElevator(5)
        for frame in PASSAGE_FRAMES:
            with self.subTest(frame=frame):
                placed = rule.turned(frame)
                cell = placed.world_cell((0, 0, 2))
                self.assertIn(cell, placed.world_volume())
                save.set_block(*cell, "minecraft:stone")
                try:
                    self.assertEqual(rule.passage(placed, save), [])
                finally:
                    save.set_block(*cell, AIR)

    def test_a_way_to_the_landing_that_needs_a_jump_is_no_way(self):
        """The walk is made with no jump: the doorstep sunk a block, so
        every way out of it is a jump, fails at the first clause, where a
        walk that may jump reaches the landing."""
        from heaton_voxel.craft.survey import reachable

        _, save = self.scene()
        for rise in WALKED:
            with self.subTest(rise=rise):
                placed = BubbleElevator(rise).turned(PASSAGE_FRAMES[0])
                cells = laid(placed)
                door = placed.world_cell(BubbleElevator.DOORSTEP)
                cells[door] = BlockState(AIR)
                pit = (door[0], door[1] - 1, door[2])
                landing = placed.world_cell((0, rise - 1, 2))
                space = StepSpace(save, overlay=cells)
                low, high = walk_box(placed, rise)
                jumping = reachable(space, pit, low, high, allow_jump=True)
                self.assertIn(landing, jumping.reached)
                self.assertEqual(
                    _ride_faults(space, pit, landing, (low, high)),
                    [f"nobody rises from {pit} to the landing at "
                     f"{landing}"])

    def test_it_reads_a_placed_circuit_of_its_own_and_nothing_else(self):
        _, save = self.scene()
        rule = BubbleElevator(5)
        with self.assertRaises(NBTError) as caught:
            rule.passage(rule.circuit(), save)
        self.assertIn("is not placed yet", str(caught.exception))
        for other in (BubbleElevator(6).turned(PASSAGE_FRAMES[0]),
                      "elevator"):
            with self.subTest(other=other):
                with self.assertRaises(NBTError) as caught:
                    rule.passage(other, save)
                self.assertIn("passage reads a placed circuit of "
                              "<BubbleElevator rise=5>",
                              str(caught.exception))

    def test_a_box_over_ungenerated_chunks_is_refused(self):
        _, save = self.scene()
        rule = BubbleElevator(3)
        with self.assertRaises(NBTError) as caught:
            rule.passage(rule.turned(Frame((200, FLOOR, 200), "south")),
                         save)
        self.assertIn("passage walks blocks that are not there yet",
                      str(caught.exception))
        self.assertIn("has never been generated", str(caught.exception))


class ScenarioTests(unittest.TestCase):

    def test_its_scenario_step_for_step(self):
        for rise in (3, 8):
            with self.subTest(rise=rise):
                (ride,) = BubbleElevator(rise).scenarios()
                tag = f'{{id:"{stock.RIDER}",Invulnerable:1b}}'
                bound = 40 + 8 * rise
                up, down = {"key": "spawned:up"}, {"key": "spawned:down"}
                head = ((0, rise, 0), (0, rise + 1, 0))
                foot = ((2, 0, 0), (2, 0, 0))
                self.assertEqual(ride.name, "ride")
                self.assertEqual(ride.steps, (
                    Snapshot("rest"), Wake(),
                    Unchanged("rest", name="at_rest"),
                    Spawn("up", (0, 0, 0), tag, free_will=False),
                    Present(stock.RIDER, *head, up, count=1, within=bound,
                            name="risen"),
                    Spawn("down", (2, rise, 0), tag, free_will=False),
                    Present(stock.RIDER, *foot, down, count=1, within=bound,
                            name="sunk"),
                    Wait(200),
                    Present(stock.RIDER, *head, up, count=1,
                            name="stays_up"),
                    Present(stock.RIDER, *foot, down, count=1,
                            name="stays_down"),
                    Unchanged("rest", name="water_as_it_was")))
                spawns = [step for step in ride.steps
                          if isinstance(step, Spawn)]
                self.assertEqual({step.type for step in spawns},
                                 {stock.RIDER})
                self.assertEqual({step.free_will for step in spawns},
                                 {False})
                self.assertTrue(ride.entities)

    def test_its_bound_arithmetic_and_measures(self):
        self.assertEqual([BubbleElevator(r).bound() for r in (3, 8, 32)],
                         [64, 104, 296])
        self.assertEqual(dict(BubbleElevator.arithmetic()),
                         {3: (9, 12), 4: (11, 15), 5: (13, 19)})
        self.assertEqual(BubbleElevator(4).measures(),
                         {"ride": {"risen": 11, "sunk": 15}})
        self.assertEqual(BubbleElevator(8).measures(), {})
        for rise, (risen, sunk) in BubbleElevator.arithmetic().items():
            self.assertLess(max(risen, sunk), BubbleElevator(rise).bound())

    def test_its_cases(self):
        ids = [case_id for rise in (3, 4, 5)
               for case_id, _, _, _ in BubbleElevator(rise).cases()]
        self.assertEqual(ids, ["bubble_elevator_3", "bubble_elevator_3_twin",
                               "bubble_elevator_4", "bubble_elevator_5"])
        (_, rule, _, expect), (_, twin, scenarios, twin_expect) = (
            BubbleElevator(3).cases())
        self.assertEqual((rule, expect),
                         (BubbleElevator(3).circuit(), "pass"))
        self.assertEqual((twin, twin_expect),
                         (BubbleElevator(3).twin(), "fail"))
        self.assertEqual([s.name for s in scenarios], ["ride"])

    def test_its_cases_compile_in_eight_frames_under_a_plan_with_entities(
            self):
        total = 0
        for rise in BubbleElevator.UNITS:
            for case_id, made, scenarios, expect in (
                    BubbleElevator(rise).cases()):
                with self.subTest(case=case_id):
                    compiled = pm.compile_circuit_cases(
                        case_id, "elevators", made, scenarios, expect=expect,
                        data_version=proven.DATA_VERSION)
                    self.assertEqual(len(compiled), 8 * len(scenarios))
                    self.assertEqual({case.pin for case in compiled},
                                     {made.layout_digest()})
                    self.assertFalse(any(case.positional
                                         for case in compiled))
                    for case in compiled:
                        self.assertEqual(pm.driver_plan(case.scenario),
                                         {"entities": True})
                        self.assertEqual(pm.runnable_faults(
                            case, proven.DATA_VERSION, repeats=5), [])
                    total += len(compiled)
        self.assertEqual(total, 32)


class WordTests(unittest.TestCase):

    def test_describe_says_the_landing_has_no_rail_and_the_drop(self):
        for rise in (3, 8, 32):
            with self.subTest(rise=rise):
                words = BubbleElevator(rise).describe()
                self.assertIn(f"A bubble elevator of rise {rise}", words)
                self.assertIn("The landing is the stub of an upper floor "
                              "and has no rail", words)
                self.assertIn(f"a drop of {rise} blocks", words)
                self.assertIn("hold sneak as you land", words)
                self.assertIn("two ladders", words)
                use = BubbleElevator(rise).use()
                self.assertNotIn("\n", use)
                self.assertIn("no rail", use)
                self.assertIn(f"a drop of {rise} blocks", use)

    def test_its_words_name_no_compass_side(self):
        """``use()`` and ``describe()`` take no frame, so they say the
        openings by what is under them and the landing by what it joins,
        never by a side of the compass, which is the designed frame's in
        one turn of eight."""
        sides = re.compile(r"\b(north|south|east|west)\b", re.IGNORECASE)
        for rise in (3, 8, 32):
            for words in (BubbleElevator(rise).use(),
                          BubbleElevator(rise).describe()):
                with self.subTest(rise=rise, words=words[:40]):
                    self.assertIsNone(sides.search(words))

    def test_the_module_spells_no_entity_id(self):
        source = inspect.getsource(shafts)
        self.assertNotIn(stock.RIDER, source)
        self.assertNotIn(stock.RIDER.partition(":")[2] + '"', source)
        self.assertIn("from .stock import RIDER", source)


class WriteTests(test_machine.WriterCase):

    def test_written_at_static_with_the_ride_named_not_judged(self):
        for frame_args, rise in ((("south",), 3), (("east", True), 8)):
            facing = frame_args[0]
            mirrored = len(frame_args) > 1
            with self.subTest(rise=rise, facing=facing, mirrored=mirrored):
                directory, save, b = self.session()
                rule = BubbleElevator(rise)
                placed = rule.turned(Frame(AT, facing, mirrored=mirrored))
                self.assertEqual(rule.passage(placed, save), [])
                result = b.machine(placed, proof="static", dig=True)
                self.assertEqual(result.proof.level, "static",
                                 str(result.proof))
                self.assertEqual(result.written + result.already,
                                 11 * rise + 38)
                self.assertIn(RIDE, result.unjudged)
                self.assertNotIn(mixin._RIDE_ASPECT, result.unjudged)
                planned = placed.world_cells()
                self.assertEqual(
                    {cell: str(save.get_block(*cell).canonical())
                     for cell in planned},
                    {cell: str(state) for cell, state in planned.items()})
                found = contained(save, planned)
                self.assertEqual((found.leaks, found.standing), ([], []))
                self.assertEqual(placed.verify(save, at_rest=True), [])
                self.assertEqual(rule.passage(placed, save), [])
                report = b.finish()
                self.assertEqual(
                    (report.machines, report.machines_not_at_rest,
                     report.unsupported, report.machines_checked),
                    ([], [], [], 1))


if __name__ == "__main__":
    unittest.main()
