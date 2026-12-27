"""MobTower, the later track's group 16's dark platforms (DESIGN.md section
4.2): two platforms of three lanes in the air, flushed at both edges of a
hopper clock by twelve dispensers into a drop onto hoppers.

* the rule as a value: its 1,419 blocks held to the design's table, written
  out here, and to the digests of the layouts the design ran (``t7``'s, with
  its last four cells); its volume, catches, ports and block entities;
  turned, mirrored and through a schematic; its twin one comparator turned
  round; every refusal by name; its scenarios step for step, compiled
  through the probe in eight frames with no stage or runnable fault;
* what may power a dispenser: nothing as designed but the feed of 21 dusts,
  and the clock moved back one cell refused, naming the four roof blocks
  that broke four dispensers in the design's run ``t1``;
* standing alone in the 26.4.1 stone scene, nothing written: the static
  signal model finds it at rest, ``survey.spawnable`` names its 96 cells and
  no other, the way to the lever and home holds and can fail, and
  ``competition`` counts what else is dark;
* written by ``Builder.machine`` where a verdict stands for it, and refused
  at ``proof="static"``.

Nothing here starts the game.
"""

from __future__ import annotations

import copy
import importlib
import itertools
import os
import pickle
import random
import subprocess
import sys
import unittest
from types import SimpleNamespace
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft import block_registry, redstone  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.block_facts import facts  # noqa: E402
from heaton_voxel.craft.build.machines import (  # noqa: E402
    mobtower, proven, stock)
from heaton_voxel.craft.build.machines.circuit import Circuit  # noqa: E402
from heaton_voxel.craft.build.machines.itemways import (  # noqa: E402
    HopperClock)
from heaton_voxel.craft.build.machines.mobtower import (  # noqa: E402
    Competition, MobTower)
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FRAMES, STAND_INS, AwaitClock, Biome, Expect, Holds, Plan, Present,
    SetTime, Snapshot, Spawn, Stand, Unchanged, Use, Wait, Wake)
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.style import Material, Mix  # noqa: E402
from heaton_voxel.craft.survey import spawnable  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from tests import test_machine  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase  # noqa: E402

_TOOLS = os.path.join(ROOT, "tools")


def _load(name: str):
    # The tools import their siblings by bare name, as they do when run as
    # scripts; tools/ is on the path only for that.
    sys.path.insert(0, _TOOLS)
    try:
        return importlib.import_module(name)
    finally:
        sys.path.remove(_TOOLS)


pm = _load("probe_machines")
#: The module: ``craft.survey`` names the function.
survey = importlib.import_module("heaton_voxel.craft.survey")

STONE = "minecraft:stone"
GLASS = "minecraft:glass"
AIR = "minecraft:air"
WATER = "minecraft:water"
GLOWSTONE = "minecraft:glowstone"
DUST = "minecraft:redstone_wire"
SLIT = "minecraft:smooth_stone_slab[type=top,waterlogged=false]"
RUNG = "minecraft:ladder[facing=south,waterlogged=false]"
MONSTER = "category:monster"

LANES = (0, 1, 3, 4, 6, 7)
FLOORS = (30, 33)

#: The layout digests of the design's prototype (``proto/cases/t7.py``) with
#: the four last cells its section 1 names, the rule's and the twin's.
PROTOTYPE = ("c6949752b948f7462a3720e06fbc0da1273040cb6a9b4eea73939b48c6ce30ea",
             "6f86d14cd374f925989e5c7f0f2652569cdeae0f9705cb9704fdc1bf9286af9d")

#: The roof blocks the clock's dust powers once it stands one cell back.
BROKE = ((1, 36, -1), (3, 36, -1), (4, 36, -1), (6, 36, -1))

#: Where a tower hangs in the scene, clear of the ground: its box, x 15..25
#: y 100..138 z 7..28 facing south.
HUNG = (16, 100, 16)
#: And where one stands on it, its deck level with the floor.
AT = (12, FLOOR, 14)


def box(low, high):
    return itertools.product(*(range(a, b + 1) for a, b in zip(low, high)))


def design_cells(casing: str = STONE) -> dict:
    """DESIGN.md 4.2's table, each cell its state's text, a dust by its id
    alone, since the circuit settles its sides."""
    found = {}

    def lay(cells, what=casing):
        for cell in cells:
            found[cell] = what

    # The floors, the platforms' walls, the drop's and the roof.
    for floor in FLOORS:
        lay(box((-1, floor, -1), (8, floor + 2, 7)))
        lay(box((0, floor, -2), (8, floor, -2)))
        for x, y, z in box((0, floor + 1, 0), (7, floor + 2, 7)):
            if x in LANES:
                del found[x, y, z]
    lay(box((-1, 0, 7), (8, 29, 7)))
    lay(box((-1, 0, 8), (-1, 35, 8)))
    lay(box((8, 1, 8), (8, 35, 8)))
    lay(box((-1, 0, 9), (8, 35, 9)))
    lay(box((-1, 36, -1), (8, 36, 9)))
    for x in range(8):
        del found[x, 0, 7]
        found[x, 0, 8] = "minecraft:hopper[enabled=true,facing=east]"
        found[x, 1, 9] = SLIT
    found[8, 0, 8] = "minecraft:chest[facing=east,type=single,waterlogged=false]"
    found[8, 1, 8] = GLASS
    # The deck and the ladder.
    lay(box((-1, -1, 9), (8, -1, 12)))
    found[3, -1, 12] = GLOWSTONE
    lay(((8, up, 10) for up in range(-1, 37)), RUNG)
    # The dispensers and their lines.
    for floor in FLOORS:
        for x in LANES:
            found[x, floor + 1, -1] = ("minecraft:dispenser[facing=south,"
                                       "triggered=false]")
        lay(box((0, floor + 1, -2), (7, floor + 1, -2)))
        lay(box((0, floor + 2, -2), (7, floor + 2, -2)), DUST)
    # The edge circuit, each part on casing.
    dust = [(0, 37, -2), (0, 37, -3), (0, 36, -4), (0, 35, -5), (0, 35, -6),
            (0, 35, -7), (4, 35, -6), (2, 35, -8), (2, 35, -5),
            *box((2, 35, -4), (8, 35, -4)), *box((4, 35, -9), (6, 35, -9)),
            *box((6, 35, -8), (6, 35, -5)), (8, 35, -2), (9, 34, -2),
            (9, 33, -3), (8, 32, -3), (8, 32, -2)]
    line = dict.fromkeys(dust, DUST)

    def diode(kind, cell, facing, rest):
        line[cell] = f"minecraft:{kind}[{rest[0]}facing={facing},{rest[1]}]"

    for cell, facing, delay in (((0, 37, -1), "south", 4),
                                ((1, 35, -7), "west", 1),
                                ((3, 35, -7), "west", 3),
                                ((3, 35, -6), "east", 1),
                                ((3, 35, -8), "west", 1),
                                ((8, 35, -3), "north", 1)):
        diode("repeater", cell, facing,
              (f"delay={delay},", "locked=false,powered=false"))
    diode("comparator", (2, 35, -6), "north",
          ("", "mode=subtract,powered=false"))
    diode("comparator", (4, 35, -8), "south",
          ("", "mode=subtract,powered=false"))
    lay((x, y - 1, z) for x, y, z in line)
    found.update(line)
    lay(((2, 35, -7), (4, 35, -7)))
    found[5, 35, -7] = found[0, 37, 8] = GLOWSTONE
    # The clock, moved whole.
    for cell, state in HopperClock(64, casing=casing).circuit().moved(
            4, 37, 2).blocks.items():
        found[cell] = DUST if state.name == DUST else str(state)
    return found


def frames(at=HUNG):
    return [Frame(at, facing, mirrored=mirrored)
            for facing, mirrored in FRAMES]


def hung(frame, circuit=None) -> Circuit:
    return (circuit or MobTower().circuit()).turned(frame)


def around(placed, by=2):
    low, high = placed.box()
    return tuple(v - by for v in low), tuple(v + by for v in high)


class LayoutTests(unittest.TestCase):

    def test_its_cells_are_the_designs_table(self):
        made = {cell: DUST if state.name == DUST else str(state)
                for cell, state in MobTower().circuit().blocks.items()}
        self.assertEqual(len(made), 1419)
        want = design_cells()
        self.assertEqual({cell: (made.get(cell), want.get(cell))
                          for cell in {*made, *want}
                          if made.get(cell) != want.get(cell)}, {})

    def test_its_digests_are_the_prototypes_the_design_ran(self):
        rule = MobTower()
        self.assertEqual((rule.circuit().layout_digest(),
                          rule.twin().layout_digest()), PROTOTYPE)

    def test_its_block_entities_and_its_box(self):
        circuit = MobTower().circuit()
        self.assertEqual(len(circuit.block_entities), 27)
        self.assertEqual(sorted(cell for cell, state in circuit.blocks.items()
                                if state.name == "minecraft:dispenser"),
                         sorted((x, floor + 1, -1) for x in LANES
                                for floor in FLOORS))
        for cell in MobTower().dispensers:
            self.assertIn(stock.WATER_BUCKET,
                          str(circuit.block_entities[cell].canonical()))
        placed = circuit.at(0, 0, 0)
        # up=0 is the course over the block a frame's origin names.
        self.assertEqual(placed.box(), ((-1, 0, -9), (9, 38, 12)))

    def test_its_volume_and_catches(self):
        rule = MobTower()
        circuit = rule.circuit()
        platforms = {cell for floor in FLOORS
                     for cell in box((0, floor + 1, 0), (7, floor + 2, 7))
                     if cell[0] in LANES}
        drop = set(box((0, 1, 8), (7, 35, 8)))
        self.assertEqual({cell for cell, kind in circuit.volume.items()
                          if kind == "spawn"}, platforms)
        self.assertEqual({cell for cell, kind in circuit.volume.items()
                          if kind == "drop"}, drop)
        self.assertEqual(len(circuit.volume), 192 + 280)
        self.assertEqual(set(circuit.catches),
                         platforms | drop | set(rule.hoppers))
        self.assertEqual((circuit.spawners, circuit.nets, circuit.needs),
                         ({}, (), ()))
        self.assertEqual(len(rule.spawn_cells), 96)
        self.assertLessEqual(set(rule.spawn_cells), platforms)

    def test_its_ports(self):
        ports = MobTower().circuit().ports
        self.assertEqual(set(ports), {"enable", "loot"})
        self.assertEqual(
            (ports["enable"].cell, ports["enable"].stand),
            ((5, 37, 7), (5, 36, 8)))
        self.assertEqual((ports["loot"].cell, ports["loot"].face,
                          ports["loot"].stand),
                         ((8, 0, 8), "east", (8, -1, 11)))

    def test_every_casing_cell_plays_line_but_the_levers_block(self):
        circuit = MobTower(casing="minecraft:andesite").circuit()
        andesite = {cell for cell, state in circuit.blocks.items()
                    if state.name == "minecraft:andesite"}
        self.assertEqual(andesite - set(circuit.casing), {(5, 37, 6)})
        self.assertEqual(set(circuit.roles.values()), {"line"})
        self.assertNotIn(STONE, {state.name
                                 for state in circuit.blocks.values()})

    def test_the_post_is_over_24_and_under_40_from_every_cell(self):
        rule = MobTower()
        apart = [sum((a - b) ** 2 for a, b in zip(cell, rule.POST)) ** 0.5
                 for cell in rule.spawn_cells]
        self.assertGreater(min(apart), 24)
        self.assertLess(max(apart), 40)

    def test_the_twin_is_one_comparator_turned_round(self):
        rule = MobTower()
        mine, twin = rule.circuit().blocks, rule.twin().blocks
        self.assertEqual({cell: (mine[cell].properties["facing"],
                                 twin[cell].properties["facing"])
                          for cell in mine if mine[cell] != twin[cell]},
                         {(4, 35, -8): ("south", "north")})
        self.assertEqual(set(mine), set(twin))

    def test_eight_frames_each_its_own_and_the_twin_apart(self):
        rule = MobTower()
        found = [hung(frame, made).placed_digest() for frame in frames()
                 for made in (rule.circuit(), rule.twin())]
        self.assertEqual(len(set(found)), 16)

    def test_through_a_schematic_with_its_catches(self):
        placed = hung(Frame(HUNG, "west", mirrored=True))
        back = Circuit.from_schematic(
            placed.to_schematic(proven.DATA_VERSION)).at(*HUNG)
        self.assertEqual(back.world_cells(), placed.world_cells())
        self.assertEqual(back.world_catches(), placed.world_catches())
        self.assertEqual(back.world_volume(), placed.world_volume())


class DispenserTests(unittest.TestCase):
    """What may power a dispenser, by power."""

    def states(self, **given):
        return {cell: part.cells[cell] for cell, part in mobtower._layout(
            BlockState(STONE), given.pop("twin", False), **given).items()}

    def test_the_feed_is_21_dusts_and_nothing_else_is_heard(self):
        for twin in (False, True):
            states = self.states(twin=twin)
            feed = mobtower._feed(states)
            self.assertEqual(len(feed), mobtower._FEED_DUSTS)
            for floor in FLOORS:
                self.assertLessEqual(
                    set(box((0, floor + 2, -2), (8, floor + 2, -2))), feed)
            self.assertEqual(mobtower._overheard(states), [])

    def test_the_clock_a_cell_back_is_refused_naming_the_four_blocks(self):
        with self.assertRaises(NBTError) as caught:
            MobTower()._made("mob tower", False, clock=(4, 37, 1))
        said = str(caught.exception)
        for cell in BROKE:
            above = (cell[0], 37, -1)
            self.assertIn(f"the dispenser at {(cell[0], 34, -1)} is powered "
                          f"through {STONE} at {cell} by {DUST} at {above}",
                          said)
        self.assertEqual(said.count("the dispenser at"), 4)

    def test_every_other_way_in_is_heard(self):
        for cell, block, piece in (
                # Beside a dispenser, and beside the cell over one.
                ((2, 31, -1), "minecraft:redstone_block",
                 "(1, 31, -1) is powered at (1, 31, -1) by "),
                # A repeater facing into a conductor beside one.
                ((-2, 31, -1), "minecraft:repeater[facing=west]",
                 "(0, 31, -1) is powered through minecraft:stone at "
                 "(-1, 31, -1) by minecraft:repeater at (-2, 31, -1)"),
                # A lever on the casing behind the row's end.
                ((-1, 31, -2), "minecraft:lever[face=wall,facing=west]",
                 "(0, 31, -1) is powered through minecraft:stone at "
                 "(0, 31, -2) by minecraft:lever at (-1, 31, -2)")):
            with self.subTest(block=block):
                states = self.states()
                states[cell] = BlockState.parse(block)
                self.assertIn(piece, "; ".join(mobtower._overheard(states)))

    def test_what_faces_away_or_lies_under_gives_nothing(self):
        for cell, block in (
                ((-2, 31, -1), "minecraft:repeater[facing=east]"),
                ((-2, 31, -1), "minecraft:observer[facing=east]"),
                ((0, 32, -1), AIR)):
            with self.subTest(block=block):
                states = self.states()
                states[cell] = BlockState.parse(block)
                self.assertEqual(mobtower._overheard(states), [])

    def test_the_cell_over_one_left_open_hears_what_stands_beside_it(self):
        states = self.states()
        states[0, 32, -1] = BlockState(AIR)
        states[-1, 32, -1] = BlockState("minecraft:redstone_block")
        self.assertIn(
            "the dispenser at (0, 31, -1) is powered at (0, 32, -1) by "
            "minecraft:redstone_block at (-1, 32, -1)",
            mobtower._overheard(states))


class StandingTests(MachineSceneCase):
    """Standing alone in the scene, laid over it and never written."""

    def test_at_rest_in_every_frame_the_twin_too(self):
        rule = MobTower()
        for frame in frames():
            for made in (rule.circuit(), rule.twin()):
                with self.subTest(frame=frame, name=made.name):
                    cells = dict(hung(frame, made).world_cells())
                    report = redstone.rest_state(PlanView.of(cells),
                                                 list(cells))
                    self.assertEqual((report.faults, report.jammed,
                                      report.unjudged), ((), (), ()))

    def test_the_last_repeater_reaches_every_dispenser(self):
        for frame in frames()[::3]:
            with self.subTest(frame=frame):
                placed = hung(frame)
                cells = dict(placed.world_cells())
                last = placed.world_cell((8, 35, -3))
                on = BlockState(cells[last].name, {
                    **cells[last].properties, "powered": "true"})
                found = redstone.settle(PlanView.of(cells), list(cells),
                                        forced={last: on})
                for cell in MobTower().dispensers:
                    state = found.states[placed.world_cell(cell)]
                    self.assertEqual(state.properties["triggered"], "true")

    def test_spawnable_names_its_96_cells_and_no_other(self):
        _, save = self.scene()
        rule = MobTower()
        for frame in frames()[::3]:
            with self.subTest(frame=frame):
                placed = hung(frame)
                found = spawnable(save, *around(placed),
                                  overlay=placed.world_cells())
                self.assertEqual({cell[:3] for cell in found},
                                 set(map(placed.world_cell,
                                         rule.spawn_cells)))
                self.assertEqual(len(found), 96)

    def test_a_lamp_taken_out_names_more(self):
        """The check can fail: without its roof lamp the roof is dark."""
        _, save = self.scene()
        placed = hung(frames()[0])
        cells = dict(placed.world_cells())
        cells[placed.world_cell((0, 37, 8))] = BlockState(AIR)
        self.assertGreater(len(spawnable(save, *around(placed),
                                         overlay=cells)), 96)

    def test_the_way_to_the_lever_and_home_holds(self):
        _, save = self.scene()
        rule = MobTower()
        for frame in frames():
            with self.subTest(frame=frame):
                self.assertEqual(rule.passage(hung(frame), save), [])
        self.assertEqual(rule.passage(hung(frame, rule.twin()), save), [])

    def test_a_block_in_the_way_shuts_it_and_says_where(self):
        placed = hung(frames()[0])
        w = placed.world_cell
        deck, stand = w((3, -1, 11)), w((8, -1, 11))
        roof, lever = w((8, 36, 9)), w((5, 36, 8))
        for cell, faults in (
                ((5, 37, 8), [(roof, lever)]),
                ((8, 38, 9), [(stand, roof), (roof, lever)]),
                ((8, 0, 11), [(deck, stand), (stand, roof)])):
            with self.subTest(cell=cell):
                _, save = self.scene()
                save.set_block(*w(cell), BlockState(STONE))
                self.assertEqual(
                    MobTower().passage(placed, save),
                    [f"nobody walks from {a} to {b} and back"
                     for a, b in faults])

    def test_a_rung_out_shuts_the_ladder_both_ways(self):
        """The ladder is what the walk climbs: no way round stands in for a
        rung on the way up, and no fall from the roof on the way home."""
        _, save = self.scene()
        rule = MobTower()
        whole = rule.circuit()
        rule._memo["circuit"] = Circuit(
            [part for part in whole.parts if part.at != (8, 20, 10)],
            name=whole.name, ports=whole.ports.values())
        placed = rule.at(*HUNG)
        with mock.patch.object(survey, "reachable",
                               wraps=survey.reachable) as walked:
            faults = rule.passage(placed, save)
        deck, roof = map(placed.world_cell, ((8, -1, 11), (8, 36, 9)))
        self.assertEqual(faults,
                         [f"nobody walks from {deck} to {roof} and back"])
        space, start, low, high = walked.call_args_list[1].args
        self.assertEqual(start, deck)
        home = survey.reachable(space, roof, low, high, allow_jump=False)
        self.assertIn(roof, home.reached)
        self.assertNotIn(deck, home.reached)

    def test_each_walk_is_asked_home_again(self):
        """A way there with none back is a fault, all three times."""
        _, save = self.scene()

        walk = survey.reachable

        def one_way(*args, **options):
            found = walk(*args, **options)
            return SimpleNamespace(reached=found.reached,
                                   stranded=found.reached)

        with mock.patch.object(survey, "reachable", one_way):
            faults = MobTower().passage(hung(frames()[0]), save)
        self.assertEqual(len(faults), 3)

    def test_passage_reads_only_a_placed_circuit_of_its_own(self):
        _, save = self.scene()
        rule = MobTower()
        other = MobTower("minecraft:andesite")
        for wrong in (rule.circuit(), other.at(*HUNG), None):
            with self.subTest(wrong=wrong):
                with self.assertRaises(NBTError):
                    rule.passage(wrong, save)
        with self.assertRaises(NBTError) as caught:
            rule.passage(rule.at(400, 100, 400), save)
        self.assertIn("never been generated", str(caught.exception))


class CompetitionTests(MachineSceneCase):
    """What else is dark, over the scene's own 64 by 64 stone floor, every
    cell of it one a monster could spawn in."""

    #: A post over the middle of the floor, 36 up.
    POST = (16, 100, 16)

    def test_the_dark_floor_is_counted_and_what_is_not_there_is_named(self):
        _, save = self.scene()
        found = MobTower().competition(save, self.POST)
        self.assertIsInstance(found, Competition)
        self.assertEqual(found.count, 64 * 64)
        self.assertEqual(found.highest[:3], (-16, 64, -16))
        # x and z -112..144 are chunks -7..9, and 16 of them are made.
        self.assertEqual(len(found.unread), 17 * 17 - 16)
        self.assertNotIn((0, 0), found.unread)
        self.assertIn((-7, -7), found.unread)

    def test_nearer_than_24_and_past_128_are_left_out(self):
        _, save = self.scene()
        rule = MobTower()
        near = rule.competition(save, (16, 64, 16)).count
        want = sum((x - 16) ** 2 + (z - 16) ** 2 > 24 ** 2
                   for x in range(-16, 48) for z in range(-16, 48))
        self.assertEqual(near, want)
        self.assertEqual(rule.competition(save, (16, 192, 16)).count, 1)
        self.assertEqual(rule.competition(save, (16, 193, 16))[:2], (0, None))

    def test_the_lowest_height_with_none(self):
        _, save = self.scene()
        rule = MobTower()
        self.assertEqual(rule.clear_height(save, (16, 64, 16)), 193)
        # Off to the side, the floor's near edge decides it.
        side = rule.clear_height(save, (16 + 131, 64, 16))
        self.assertEqual(rule.competition(save, (147, side, 16)).count, 0)
        self.assertGreater(rule.competition(save, (147, side - 1, 16)).count,
                           0)
        self.assertIsNone(rule.clear_height(save, (400, 64, 400)))

    def test_the_highest_and_a_light(self):
        _, save = self.scene()
        rule = MobTower()
        save.set_block(20, 64, 20, BlockState(STONE))
        save.set_block(20, 65, 20, BlockState(STONE))
        found = rule.competition(save, self.POST)
        self.assertEqual((found.count, found.highest[:3]),
                         (64 * 64, (20, 66, 20)))
        save.set_block(-8, 64, -8, BlockState(GLOWSTONE))
        self.assertLess(rule.competition(save, self.POST).count, 64 * 64 - 100)

    def test_the_tower_that_stands_there_is_left_out(self):
        rule = MobTower()
        _, save = self.scene()
        placed = hung(Frame(HUNG, "west", mirrored=True))
        post = placed.world_cell(rule.POST)
        before = rule.competition(save, post)
        for cell, state in placed.world_cells().items():
            save.set_block(*cell, state)
        self.assertEqual(rule.competition(save, post), before)
        # From anywhere else it is a tower like any other.
        aside = (post[0], post[1] + 1, post[2])
        self.assertEqual(rule.competition(save, aside).count,
                         before.count + 96)

    def test_a_tower_is_known_in_every_frame(self):
        rule = MobTower()
        for frame in frames():
            with self.subTest(frame=frame):
                placed = hung(frame)
                cells = placed.world_cells()
                world = SimpleNamespace(
                    get_block=lambda *cell, dimension=None: cells.get(cell))
                self.assertEqual(
                    rule._standing_cells(world, placed.world_cell(rule.POST),
                                         None),
                    set(map(placed.world_cell, rule.spawn_cells)))

    def test_a_post_that_is_no_cell_is_refused(self):
        _, save = self.scene()
        for wrong in (None, (1, 2), (1, 2.5, 3), "abc", (1, True, 3)):
            with self.subTest(wrong=wrong):
                with self.assertRaises(NBTError):
                    MobTower().competition(save, wrong)

    def test_rectangles_cover_each_chunk_once(self):
        dice = random.Random(16)
        for _ in range(200):
            chunks = {(x, z) for x in range(-3, 4) for z in range(-3, 4)
                      if dice.random() < 0.8}
            covered = [cell for (x0, z0), (x1, z1)
                       in mobtower._rectangles(chunks)
                       for cell in itertools.product(range(x0, x1 + 1),
                                                     range(z0, z1 + 1))]
            self.assertEqual(sorted(covered), sorted(chunks))
        whole = set(itertools.product(range(4), range(5)))
        self.assertEqual(mobtower._rectangles(whole), [((0, 0), (3, 4))])


class ScenarioTests(unittest.TestCase):

    def test_flushes_step_for_step(self):
        flushes = MobTower().scenarios()[0]
        self.assertEqual(flushes.name, "flushes")
        lever, near, far = (5, 37, 7), (0, 31, 0), (7, 31, 7)
        near_up, far_up = (0, 34, 0), (7, 34, 7)

        def wet(cell, level, within, **name):
            return Expect(cell, {"level": level}, block=WATER, within=within,
                          **name)

        def dry(cell, within, **name):
            return Expect(cell, block=AIR, within=within, **name)

        self.assertEqual(flushes.steps, (
            SetTime(12000),
            Snapshot("rest"), Wake(changes=0),
            Unchanged("rest", name="at_rest"), Use(lever),
            wet(near, "0", 60, name="flood"), wet(near_up, "0", 60),
            wet(far, "7", 140, name="far"), wet(far_up, "7", 140),
            dry(near, 700, name="back"), dry(near_up, 700),
            dry(far, 800, name="dry"), dry(far_up, 800),
            wet(near, "0", 1200, name="again"), wet(near_up, "0", 1200),
            Wait(200), Use(lever),
            dry(near, 60, name="stopped"), dry(near_up, 60),
            Wait(1200), Unchanged("rest", name="home")))
        self.assertEqual(flushes.plan, Plan(environment="turning"))

    def test_flushes_takes_turns_and_awaits_no_clock(self):
        """Its executions take turns (``Scenario.clock``), and it holds no
        clock wait. The driver writes the game time into that wait's own
        event, outside ``detail``, and the probe keeps it, so with one each
        of ten executions left a trace of its own and gate 11 refused every
        frame (the first ``--family towers`` run, 2026-12-24), though every
        copy held at the same ticks. ``--quick`` runs one execution a case,
        so it cannot show this."""
        def trace(game_time):
            return pm.trace_digest(pm.normalize({"events": [
                {"tick": 0, "op": "wait_until", "asks": "clock",
                 "clock": 6000, "game_time": game_time, "satisfied": 0,
                 "detail": {"clock": 6000, "game_time": game_time}}]}))
        self.assertNotEqual(trace(3006742), trace(3009240))
        rule = MobTower()
        signals = [scenario for scenario in rule.scenarios()
                   if scenario.name not in rule.stages()]
        self.assertEqual([scenario.name for scenario in signals],
                         ["flushes"])
        for scenario in (*signals, *rule.twin_scenarios()):
            with self.subTest(scenario=scenario.name):
                self.assertTrue(scenario.clock)
                self.assertIsInstance(scenario.steps[0], SetTime)
                self.assertFalse(
                    [step for step in pm.protocol_steps(scenario)
                     if "clock" in step])

    def test_sweeps_stands_ten_a_platform_and_kills_them_all(self):
        rule = MobTower()
        sweeps = rule.scenarios()[1]
        self.assertEqual(sweeps.name, "sweeps")
        self.assertEqual(sweeps.steps[:5], (
            SetTime(6000), AwaitClock(6000, 0), Snapshot("rest"),
            Wake(changes=0), Unchanged("rest", name="at_rest")))
        stood = [step for step in sweeps.steps if isinstance(step, Spawn)]
        cells = {step.at for step in stood}
        self.assertEqual(len(cells), 20)
        self.assertLessEqual(cells, set(rule.spawn_cells))
        for floor in FLOORS:
            self.assertEqual(sum(cell[1] == floor + 1 for cell in cells), 10)
            self.assertLessEqual({(0, floor + 1, 0), (7, floor + 1, 7)},
                                 cells)
        self.assertEqual(sweeps.steps[-6:], (
            Use(rule.LEVER),
            Present(MONSTER, (-1, -1, -9), (9, 37, 12), count=0, within=600,
                    name="dead"),
            Use(rule.LEVER), Wait(700),
            Holds(rule.CHEST, stock.ROTTEN_FLESH, at_least=1, name="flesh"),
            Unchanged("rest", name="home")))

    def test_the_yields_stand_a_player_and_keep_the_world_out(self):
        rule = MobTower()
        for scenario, name, environment in zip(
                rule.scenarios()[2:], ("noon", "midnight"),
                ("noon_spawn", "night_spawn")):
            with self.subTest(name=name):
                self.assertEqual(scenario.name, name)
                self.assertEqual(scenario.steps, (
                    Biome("minecraft:mushroom_fields", (-129, -3, -137),
                          (137, 4, 140)),
                    Stand((3, 0, 11)), Snapshot("rest"), Wake(changes=0),
                    Unchanged("rest", name="at_rest"), Use(rule.LEVER),
                    Wait(12000), Snapshot("yield"),
                    Holds(rule.CHEST, None, at_least=1, within=24000,
                          name="gathered")))
                self.assertEqual((scenario.plan.environment,
                                  scenario.plan.reach), (environment, 128))
                self.assertEqual(set(scenario.plan.leaves), {
                    MONSTER, stock.HEN, stock.ARROW, stock.BAT,
                    stock.ITEM_ENTITY, stock.EXPERIENCE_ORB})

    def test_its_measures_name_steps(self):
        rule = MobTower()
        self.assertEqual(rule.measures(), {
            "flushes": {"flood": 24, "far": 59, "back": 536, "dry": 571,
                        "again": 1052, "stopped": 26},
            "sweeps": {"dead": 177}})
        self.assertEqual({name: dict(found) for name, found
                          in rule.arithmetic().items()}, rule.measures())
        # The flood after the first comes one clock period on.
        self.assertEqual(1052 - 24, HopperClock(64, casing=STONE).period)
        by_name = {scenario.name: scenario for scenario in rule.scenarios()}
        for name, ticks in rule.measures().items():
            steps = {getattr(step, "name", None)
                     for step in by_name[name].steps}
            self.assertLessEqual(set(ticks), steps)

    def test_its_cases_compile_and_no_run_refuses_them(self):
        rule = MobTower()
        self.assertEqual([(name, expect, tuple(s.name for s in scenarios))
                          for name, _, scenarios, expect in rule.cases()],
                         [("mob_tower", "pass",
                           ("flushes", "sweeps", "noon", "midnight")),
                          ("mob_tower_twin", "fail", ("flushes",))])
        cases = []
        for name, made, scenarios, expect in rule.cases():
            cases += pm.compile_circuit_cases(
                name, "towers", made, scenarios, expect=expect,
                data_version=proven.DATA_VERSION,
                stages=rule.stages() if expect == "pass" else None)
        self.assertEqual(len(cases), 40)
        self.assertEqual(pm.stage_faults(cases), [])
        self.assertEqual({case.local.name for case in cases
                          if pm.is_stage(case)},
                         {"sweeps", "noon", "midnight"})
        for case in cases:
            self.assertTrue(case.positional)
            self.assertTrue(pm._alone(case))
            self.assertEqual(pm.runnable_faults(case, proven.DATA_VERSION),
                             [])

    def test_every_stimulus_is_named_by_its_local_cell(self):
        for scenario in MobTower().scenarios():
            for step in scenario.steps:
                if isinstance(step, STAND_INS):
                    self.assertEqual(step.at, MobTower.LEVER)


class ValueTests(unittest.TestCase):

    def test_equal_hashable_immutable_copied_and_pickled(self):
        rule = MobTower("minecraft:andesite")
        self.assertEqual(rule, MobTower(casing=BlockState(
            "minecraft:andesite")))
        self.assertEqual(hash(rule), hash(MobTower("minecraft:andesite")))
        self.assertNotEqual(rule, MobTower())
        self.assertEqual(str(MobTower().casing), STONE)
        self.assertIs(copy.copy(rule), rule)
        self.assertIs(copy.deepcopy(rule), rule)
        self.assertEqual(pickle.loads(pickle.dumps(rule)), rule)
        with self.assertRaises(AttributeError):
            rule.casing = STONE
        with self.assertRaises(AttributeError):
            del rule._casing

    def test_at_and_turned_place_the_circuit(self):
        rule = MobTower()
        self.assertEqual(rule.at(*HUNG), rule.circuit().at(*HUNG))
        frame = Frame(HUNG, "north", mirrored=True)
        self.assertEqual(rule.turned(frame), rule.circuit().turned(frame))
        self.assertIs(rule.circuit(), rule.circuit())

    def test_casing_refusals(self):
        for casing, words in (
                ("minecraft:glass", "it carries no signal"),
                ("minecraft:soul_sand", "bubble column tags"),
                ("minecraft:magma_block", "bubble column tags"),
                ("minecraft:blue_ice", "brittle ice"),
                ("minecraft:brittle_ice", "cracks under a mob"),
                ("minecraft:mud", "does not close every face"),
                ("minecraft:waxed_copper_grate", "waterlogged property"),
                ("minecraft:shroomlight", "it gives light of its own, 15"),
                ("minecraft:crying_obsidian", "it gives light of its own"),
                ("minecraft:redstone_ore", "redstone_ore[lit=true]"),
                ("minecraft:deepslate_redstone_ore",
                 "RedStoneOreBlock.stepOn"),
                ("minecraft:respawn_anchor", "respawn_anchor[charges=1]"),
                ("minecraft:bedrock", "no monster spawns on it"),
                ("minecraft:sand", "it falls"),
                ("minecraft:redstone_block", "signal of its own")):
            with self.subTest(casing=casing):
                with self.assertRaises(NBTError) as caught:
                    MobTower(casing)
                self.assertIn(words, str(caught.exception))
                self.assertIn("MobTower", str(caught.exception))
        for wrong in (None, 7, Mix([(STONE, 1)]), Material(STONE)):
            with self.subTest(wrong=wrong):
                with self.assertRaises(TypeError):
                    MobTower(wrong)

    def test_no_casing_the_game_has_lets_light_through(self):
        """The row that refuses light through is met by no block of the
        game's: the rows before it take every one, so what holds it is
        every casing the rule takes."""
        taken = []
        for name in sorted(block_registry.BLOCK_IDS):
            try:
                casing = MobTower(name).casing
            except (NBTError, TypeError):
                continue
            taken.append(name)
            self.assertEqual(facts(casing.name, casing.properties).dampening,
                             15, name)
        self.assertIn(STONE, taken)
        self.assertGreater(len(taken), 200)

    def test_describe_says_what_the_design_asks(self):
        said = MobTower().describe()
        for piece in ("monsters are real", "open at night",
                      "128 blocks above every dark place",
                      "The lever is on the roof", "every 51 seconds",
                      "neither lower nor away", "27 health",
                      "through the slit", "one water bucket"):
            self.assertIn(piece, said)
        # 51 seconds is the clock's period.
        self.assertEqual(HopperClock(64, casing=STONE).period // 20, 51)
        self.assertNotIn("\n", MobTower().use())
        # It is laid in eight frames, so neither names a compass side.
        for side in ("north", "south", "east", "west"):
            self.assertNotIn(side, said + MobTower().use())

    def test_ids_come_from_stock_alone(self):
        path = os.path.join(ROOT, "heaton_voxel", "craft", "build",
                            "machines", "mobtower.py")
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        for item in (stock.WATER_BUCKET, stock.ROTTEN_FLESH, stock.ZOMBIE,
                     stock.HEN, stock.BAT, stock.ARROW,
                     stock.EXPERIENCE_ORB, stock.ITEM_ENTITY):
            self.assertNotIn(f'"{item}"', text, item)


class WriteTests(test_machine.WriterCase):
    """Written over the scene, its deck level with the floor."""

    def write(self, b, made=None, **options):
        placed = (made or MobTower().circuit()).at(*AT)
        # The ground beside the deck's east end.
        doorstep = placed.world_cell((9, -1, 11))
        return b.machine(placed, doorstep=doorstep, dig=True, **options)

    def test_refused_at_static_and_at_the_default_with_no_verdict(self):
        for options, piece in (
                ({"proof": "static"},
                 "would not be wired as its rule says -- not judged, and the "
                 "game has not run this layout: declared nets: none"),
                ({}, "has not been run in the game as it would stand here")):
            with self.subTest(options=options):
                directory, save, b = self.session()
                self.assertRefused(b, directory, save,
                                   lambda: self.write(b, **options),
                                   "machine 'mob tower' ", piece)

    def test_the_twin_is_refused_by_no_other_static_check(self):
        said = []
        for made in (MobTower().circuit(), MobTower().twin()):
            directory, save, b = self.session()
            caught = self.assertRefused(
                b, directory, save,
                lambda: self.write(b, made, proof="static"))
            said.append([str(fault) for fault in caught.faults])
        self.assertEqual(*said)

    def test_written_where_a_verdict_stands_for_it(self):
        made = MobTower().circuit()
        self.verdicts[made.layout_digest()] = (test_machine.verdict(
            scenarios=("flushes",), rule="mob_tower", family="towers",
            placed=made.at(*AT).placed_digest()),)
        directory, save, b = self.session()
        result = self.write(b)
        self.assertEqual(result.proof.level, "run")
        self.assertEqual(result.written + result.already, 1419)
        report = b.finish()
        self.assertEqual((report.machines, report.machines_not_at_rest,
                          report.unsupported), ([], [], []))
        placed = made.at(*AT)
        self.assertEqual(placed.verify(save, at_rest=True), [])
        self.assertEqual(MobTower().passage(placed, save), [])


class ImportTests(unittest.TestCase):

    def test_the_module_imports_alone(self):
        done = subprocess.run(
            [sys.executable, "-c",
             "import heaton_voxel.craft.build.machines.mobtower as m; "
             "print(m.MobTower.__name__)"],
            cwd=ROOT, capture_output=True, text=True, timeout=120)
        self.assertEqual((done.returncode, done.stdout.strip()),
                         (0, "MobTower"), done.stderr)


if __name__ == "__main__":
    unittest.main()
