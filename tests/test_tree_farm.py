"""TreeFarm, the later track's group 15's tree farm (DESIGN.md section 4.2):
a birch whose own base log switches a bank of seven pistons, which push the
trunk one column west into a rack three deep and go home.

* the rule as a value: its 86 cells held to the design's table, written out
  here, and to the 77 of the prototype ``treefull`` and ``tree3full`` ran;
  its floor course, its port, its growth and what it keeps clear; its twin,
  the receiver turned round, apart; eight frames; the casing refusals;
* the room and the light a birch asks for: every cell of the 3 by 3 round
  the trunk clear or a log of the game's own tag, every cell a leaf may
  hang in named in ``grows``, 12 over the sapling, no cell of the claim one
  a monster spawns in;
* the switch, the pulse and the bank by the static models: at rest with the
  sapling and with a trunk standing, every piston powered while the late
  copy is on its way and none after, and what each piston pushes for trunks
  of 5 to 7 over 0 to 3 racked;
* the scenarios and the batches they are planned in;
* written in the stone scene under a verdict made for it, and laid again
  over a standing tree with the rack full, emptied and part emptied.

Nothing here starts the game.
"""

from __future__ import annotations

import copy
import importlib
import os
import pickle
import sys
import unittest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

import fixtures  # noqa: E402
from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft import Builder, motion, redstone  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.build.machines import (proven, standing,  # noqa: E402
                                               timber)
from heaton_voxel.craft.build.machines.circuit import HAND  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FRAMES, Expect, Grow, Place, Snapshot, Unchanged, Wait, Wake)
from heaton_voxel.craft.build.machines.timber import TreeFarm  # noqa: E402
from heaton_voxel.craft.errors import IllegalBlock, Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.light import simulate_block_light  # noqa: E402
from heaton_voxel.craft.style import Material, Mix  # noqa: E402
from heaton_voxel.craft.survey import spawnable, unsupported  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase  # noqa: E402
from tests.test_machine import WriterCase, switch_verdicts  # noqa: E402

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

AIR = "minecraft:air"
STONE = "minecraft:stone"
GLASS = "minecraft:glass"
STEM = "minecraft:crimson_stem"
OBSIDIAN = "minecraft:obsidian"
DIRT = "minecraft:coarse_dirt"
SAPLING = "minecraft:birch_sapling"
LOG = "minecraft:birch_log"
LEAVES = "minecraft:birch_leaves"
STANDING_LOG = f"{LOG}[axis=y]"
LEAF = f"{LEAVES}[distance=1]"

#: Where the farm is stood: its soil, a block of the scene's floor.
AT = (8, FLOOR, 8)

#: The shipped play table, before a ``WriterCase`` patches it empty.
SHIPPED_PLAY = dict(proven.PLAYED)

#: The fewest and the most logs a birch stands.
HEIGHTS = (5, 6, 7)

#: The cells a standing trunk's signal changes, once the pulse is over
#: (DESIGN.md 4.2): the receiver and the late copy's repeater on, and the
#: dust between them one less a cell.
LIT = {
    (0, 0, 1): {"powered": "true"},
    (1, 0, 3): {"powered": "true"},
    (0, 0, 2): {"power": "15"},
    (0, 0, 3): {"power": "14"},
    (0, 0, 4): {"power": "13"},
    (1, 0, 4): {"power": "12"},
}


def floor_course() -> set:
    """DESIGN.md 4.2's floor course: the 5 by 5 but its middle, and the
    cells under the wiring and the rack's far end."""
    found = {(x, -1, z) for x in range(-2, 3) for z in range(-2, 3)}
    found |= {(0, -1, 3), (0, -1, 4), (1, -1, 3), (1, -1, 4)}
    found |= {(x, -1, z) for x in (3, 4) for z in (0, 1, 2)}
    found |= {(-3, -1, 0), (-4, -1, 0)}
    return found - {(0, -1, 0)}


def design_blocks(*, casing: str = STONE) -> dict:
    """DESIGN.md 4.2's table, ``{cell: block id}``, the dust apart."""
    found = {
        (0, 0, 0): SAPLING, (0, -1, 0): DIRT,
        (0, 0, -2): "minecraft:redstone_block",
        (0, 0, -1): "minecraft:repeater", (0, 0, 1): "minecraft:repeater",
        (1, 0, 2): "minecraft:comparator", (1, 0, 3): "minecraft:repeater",
        (1, 0, 0): "minecraft:piston", (1, 0, -1): "minecraft:glowstone",
        (2, 0, 0): casing, (3, 1, 0): casing, (4, 0, 0): casing,
        (4, 2, 0): GLASS, (3, 3, 0): GLASS, (4, 4, 0): GLASS,
        (3, 5, 0): GLASS,
    }
    for k in range(1, 7):
        found[(1, k, 0)] = STEM
        found[(2, k, 0)] = "minecraft:sticky_piston"
    for k in range(7):
        found[(-4, k, 0)] = OBSIDIAN
    for cell in ((0, 0, 2), (0, 0, 3), (0, 0, 4), (1, 0, 4),
                 (2, 0, 2), (2, 0, 1), (3, 0, 2), (4, 0, 2), (4, 0, 1),
                 (4, 1, 0), (3, 2, 0), (4, 3, 0), (3, 4, 0), (4, 5, 0),
                 (3, 6, 0)):
        found[cell] = "minecraft:redstone_wire"
    found.update(dict.fromkeys(floor_course(), casing))
    return found


#: The nine floor cells the design added to the 77 blocks that ran: what
#: ``lay.tree_parts``'s own floor left open of the 5 by 5.
ADDED_FLOOR = {(x, -1, z) for x in range(-2, 3) for z in range(-2, 3)} - (
    {(0, -1, z) for z in range(-2, 3)} | {(1, -1, z) for z in range(-1, 3)}
    | {(2, -1, z) for z in range(0, 3)}
    | {(-1, -1, -1), (-1, -1, 0), (-1, -1, 1), (-2, -1, 0)})


def room(height: int) -> set:
    """The cells a birch of ``height`` logs asks to be free before it
    places anything (``TreeFeature.getMaxFreeTreeHeight``): 3 by 3 from one
    over the sapling to one over the top."""
    return {(x, up, z) for x in (-1, 0, 1) for z in (-1, 0, 1)
            for up in range(1, height + 2)}


def leaf_cells(height: int) -> set:
    """Where that birch may hang a leaf: rows ``h`` and ``h - 1`` within 1
    of the trunk, ``h - 2`` and ``h - 3`` within 2, but where a log is."""
    found = set()
    for up, reach in ((height, 1), (height - 1, 1), (height - 2, 2),
                      (height - 3, 2)):
        found |= {(x, up, z) for x in range(-reach, reach + 1)
                  for z in range(-reach, reach + 1)}
    return {cell for cell in found
            if not (cell[0] == cell[2] == 0 and cell[1] < height)}


def trunk(height: int) -> dict:
    return {(0, k, 0): STANDING_LOG for k in range(height)}


def racked(*heights) -> dict:
    """The rack after trunks of ``heights`` were felled into it in that
    order: each row filling by itself, the last trunk's log nearest."""
    found = {}
    for row in range(7):
        logs = sum(1 for height in heights if height > row)
        found.update({(-1 - n, row, 0): STANDING_LOG for n in range(logs)})
    return found


def tree(height: int) -> dict:
    """A whole birch as the game may leave it: every leaf it may hang where
    nothing stands, and its trunk."""
    laid = design_blocks()
    return {**{cell: LEAF for cell in leaf_cells(height)
               if cell not in laid}, **trunk(height)}


def names(circuit) -> dict:
    return {cell: state.name for cell, state in circuit.blocks.items()}


def laid(placed, *layers, lit: bool = False) -> dict:
    """The placed farm's world cells with each of ``layers``, ``{local
    cell: block}``, over them, and its wiring as a standing trunk leaves it
    where ``lit``."""
    cells = dict(placed.world_cells())
    for layer in layers:
        for cell, block in layer.items():
            cells[placed.world_cell(cell)] = BlockState.parse(block)
    if lit:
        for cell, props in LIT.items():
            at = placed.world_cell(cell)
            cells[at] = cells[at].with_properties(**props)
    return cells


class RuleTests(unittest.TestCase):

    def test_it_lays_the_design_table(self):
        made = TreeFarm().circuit()
        self.assertEqual(names(made), design_blocks())
        self.assertEqual(len(made.blocks), 86)
        (x0, y0, z0), (x1, y1, z1) = made.at(0, 0, 0).box()
        self.assertEqual((x1 - x0 + 1, y1 - y0 + 1, z1 - z0 + 1), (9, 10, 7))
        self.assertEqual(made.bounds(), (TreeFarm.LOW, TreeFarm.HIGH))

    def test_its_directions_are_the_mechanisms(self):
        blocks = TreeFarm().circuit().blocks
        # A repeater's and a comparator's facing is the side it reads.
        said = {cell: dict(blocks[cell].properties) for cell in (
            TreeFarm.FEEDER, TreeFarm.RECEIVER, TreeFarm.PULSE,
            TreeFarm.LATE)}
        self.assertEqual(
            [(said[c]["facing"], said[c]["delay"], said[c]["powered"])
             for c in (TreeFarm.FEEDER, TreeFarm.RECEIVER, TreeFarm.LATE)],
            [("north", "1", "true"), ("north", "2", "false"),
             ("south", "4", "false")])
        self.assertEqual((said[TreeFarm.PULSE]["facing"],
                          said[TreeFarm.PULSE]["mode"]), ("west", "subtract"))
        for cell in TreeFarm.PISTONS:
            self.assertEqual(blocks[cell].properties,
                             {"facing": "west", "extended": "false"})
        self.assertEqual(blocks[TreeFarm.PISTONS[0]].name, "minecraft:piston")

    def test_it_is_the_prototype_and_nine_cells_of_floor(self):
        """``treefull`` and ``tree3full`` ran 77 blocks; what the design
        added is floor of the 5 by 5, which touches no wire."""
        self.assertEqual(len(ADDED_FLOOR), 9)
        made = TreeFarm().circuit().blocks
        self.assertEqual(len(set(made) - ADDED_FLOOR), 77)
        for cell in ADDED_FLOOR:
            self.assertEqual(made[cell].name, STONE)
            self.assertNotIn((cell[0], 0, cell[2]), made)

    def test_row_minus_one_is_floor_and_never_kept_clear(self):
        made = TreeFarm().circuit()
        self.assertEqual([c for c in made.volume if c[1] < 0], [])
        for x in range(-2, 3):
            for z in range(-2, 3):
                self.assertEqual(made.blocks[(x, -1, z)].name,
                                 DIRT if x == z == 0 else STONE)
        self.assertEqual(set(TreeFarm.FLOOR), floor_course())

    def test_flowers_are_kept_out_within_two(self):
        """``TreeGrower.hasFlowers`` looks 2 across and 1 up or down: each
        of those cells holds a block of the farm's or is kept clear."""
        made = TreeFarm().circuit()
        for x in range(-2, 3):
            for z in range(-2, 3):
                for up in (-1, 0, 1):
                    cell = (x, up, z)
                    self.assertTrue(cell in made.blocks or cell in made.volume,
                                    cell)

    def test_the_birch_has_its_room(self):
        """Every cell a birch looks at is clear or a log, by the game's own
        tag: one piston or observer there and no tree ever grows."""
        logs = fixtures.block_tags()["logs"]
        made = TreeFarm().circuit()
        rams = 0
        for cell in room(7):
            if cell in made.blocks:
                self.assertIn(made.blocks[cell].name, logs, cell)
                rams += 1
            else:
                self.assertIn(made.volume.get(cell), ("clear", "access"),
                              cell)
        self.assertEqual(rams, 6)
        self.assertTrue(room(5) < room(6) < room(7))

    def test_every_leaf_and_log_a_tree_leaves_is_named(self):
        made = TreeFarm().circuit()
        for height in HEIGHTS:
            for cell in leaf_cells(height) - set(made.blocks):
                self.assertIn(LEAVES, made.grows.get(cell, ()), cell)
                self.assertIn(cell, made.volume)
            for cell in trunk(height):
                self.assertIn(LOG, made.grows[cell])
        # And no cell more than a birch reaches, the bank pushes into, or
        # the design's table names.
        reach = set().union(*(leaf_cells(h) | set(trunk(h))
                              for h in HEIGHTS)) - set(made.blocks)
        rack = {(x, k, 0) for x in (-1, -2, -3) for k in range(7)}
        self.assertEqual(set(made.grows), reach | rack | {TreeFarm.SAPLING})
        for cell in rack | {(0, k, 0) for k in range(1, 8)}:
            self.assertEqual(made.grows[cell], (LEAVES, LOG))
        self.assertEqual(made.grows[TreeFarm.SAPLING], (LOG, SAPLING))
        self.assertEqual({cell[1] for cell in leaf_cells(5) | leaf_cells(7)},
                         set(range(2, 8)))

    def test_its_port_and_what_it_declares(self):
        made = TreeFarm().circuit()
        (port,) = made.ports.values()
        self.assertEqual((port.name, port.cell, port.face, port.kind,
                          port.stand, port.walked),
                         ("plant", (0, 0, 0), "west", HAND, (-1, -1, -1),
                          True))
        self.assertEqual({cell for cell, use in made.volume.items()
                          if use == "access"}, {(-1, 0, -1), (-1, 1, -1)})
        self.assertEqual((tuple(made.nets), tuple(made.strokes),
                          tuple(made.flights), made.tiles, made.needs),
                         ((), (), (), None, ()))
        self.assertFalse(made.destructive)
        self.assertEqual(made.name, "tree farm")

    def test_the_twin_is_the_receiver_turned_round(self):
        rule = TreeFarm()
        made, twin = rule.circuit(), rule.twin()
        self.assertEqual({cell for cell in made.blocks
                          if made.blocks[cell] != twin.blocks[cell]},
                         {TreeFarm.RECEIVER})
        self.assertEqual(twin.blocks[TreeFarm.RECEIVER].properties["facing"],
                         "south")
        self.assertEqual(twin.name, "tree farm, its receiver turned round")
        self.assertNotEqual(made.layout_digest(), twin.layout_digest())

    def test_its_circuit_and_digests_in_eight_frames(self):
        rule = TreeFarm()
        placed, twins = set(), set()
        for facing, mirrored in FRAMES:
            with self.subTest(facing=facing, mirrored=mirrored):
                frame = Frame((0, 0, 0), facing, mirrored=mirrored)
                turned = rule.turned(frame)
                twin = rule.twin().turned(frame)
                self.assertEqual(len(turned.world_cells()), 86)
                self.assertEqual(turned.layout_digest(),
                                 rule.circuit().layout_digest())
                placed.add(turned.placed_digest())
                twins.add(twin.placed_digest())
        self.assertEqual((len(placed), len(twins)), (8, 8))
        self.assertFalse(placed & twins)

    def test_the_casing(self):
        andesite = TreeFarm("minecraft:andesite")
        self.assertEqual(names(andesite.circuit()),
                         design_blocks(casing="minecraft:andesite"))
        self.assertEqual(set(andesite.circuit().roles.values()), {"line"})
        with self.assertRaisesRegex(NBTError, "it carries no signal"):
            TreeFarm(GLASS)
        for casing in ("minecraft:sand", "minecraft:oak_stairs",
                       "minecraft:redstone_block", "minecraft:chest"):
            with self.subTest(casing=casing):
                with self.assertRaises(NBTError):
                    TreeFarm(casing)
        with self.assertRaises(IllegalBlock):
            TreeFarm("minecraft:stonne")
        for casing in (None, 3, Mix([(STONE, 1), ("minecraft:andesite", 1)]),
                       Material("minecraft:stone")):
            with self.subTest(casing=casing):
                with self.assertRaises(TypeError):
                    TreeFarm(casing)

    def test_a_value(self):
        rule = TreeFarm()
        self.assertEqual(rule, TreeFarm(STONE))
        self.assertNotEqual(rule, TreeFarm("minecraft:andesite"))
        self.assertEqual(hash(rule), hash(TreeFarm()))
        self.assertIs(copy.deepcopy(rule), rule)
        self.assertEqual(pickle.loads(pickle.dumps(rule)), rule)
        self.assertIs(rule.circuit(), rule.circuit())
        with self.assertRaises(AttributeError):
            rule.casing = None
        self.assertEqual(timber.__all__, ["TreeFarm"])

    def test_what_it_says(self):
        rule = TreeFarm()
        words = rule.describe()
        for said in ("plant a birch sapling on the coarse dirt",
                     "take the logs out of the rack",
                     "take every log out of the rack",
                     "break the standing trunk's lowest log and set a birch "
                     "log back", "Keep flowers at least three blocks",
                     "Before a second session", "a loose sapling"):
            with self.subTest(said=said):
                self.assertIn(said, words)
        use = rule.use()
        self.assertNotIn("\n", use)
        for said in ("flowers", "loose saplings", "set back"):
            self.assertIn(said, use)


class StaticTests(unittest.TestCase):
    """The switch, the pulse and the bank by the models of ``redstone``,
    ``motion`` and ``standing``, over the farm alone."""

    def setUp(self):
        self.placed = TreeFarm().at(*AT)

    def test_it_rests_with_a_sapling_and_with_a_trunk(self):
        """With any trunk standing the pulse is over: nothing changes, and
        no piston is powered and held back."""
        for facing, mirrored in FRAMES:
            placed = TreeFarm().turned(Frame(AT, facing, mirrored=mirrored))
            source = placed.world_cell(TreeFarm.SOURCE)
            for cells in (laid(placed),
                          *(laid(placed, tree(h), racked(5, 5, 5), lit=True)
                            for h in HEIGHTS)):
                with self.subTest(facing=facing, mirrored=mirrored):
                    found = redstone.rest_state(PlanView.of(cells))
                    self.assertEqual((found.faults, found.jammed), ((), ()))
                    self.assertEqual([each.cell for each in found.unjudged],
                                     [source])

    def test_the_wiring_settles_as_a_standing_trunk_leaves_it(self):
        """What ``LIT`` says is what the signal model settles to with the
        base log in place, and the twin's wiring hears nothing."""
        cells = laid(self.placed, trunk(5))
        wiring = [cell for cell, state in cells.items()
                  if "piston" not in state.name]
        found = redstone.settle(PlanView.of(cells), wiring).states
        want = laid(self.placed, trunk(5), lit=True)
        self.assertEqual({cell: str(state) for cell, state in found.items()},
                         {cell: str(redstone.loads_as(want[cell]))
                          for cell in found})
        twin = TreeFarm().twin().at(*AT)
        cells = laid(twin, trunk(5))
        found = redstone.settle(PlanView.of(cells), wiring).states
        self.assertEqual({cell: str(state) for cell, state in found.items()},
                         {cell: str(redstone.loads_as(cells[cell]))
                          for cell in found})

    def pulse(self, placed, swap=None):
        """The rows whose piston is powered while the late copy is on its
        way: the late repeater held off with the base log in place."""
        cells = laid(placed, trunk(5), swap or {})
        late = placed.world_cell(TreeFarm.LATE)
        wiring = [cell for cell, state in cells.items()
                  if "piston" not in state.name]
        view = PlanView.of(cells)
        states = redstone.settle(view, wiring,
                                 forced={late: cells[late]}).states
        cells.update(states)
        view = PlanView.of(cells)
        return [row for row, piston in enumerate(TreeFarm.PISTONS)
                if redstone.quasi_powered(
                    view, placed.world_cell(piston), "west")]

    def test_the_pulse_powers_the_whole_bank_and_leaves_none_on(self):
        self.assertEqual(self.pulse(self.placed), list(range(7)))
        after = PlanView.of(laid(self.placed, trunk(5), lit=True))
        self.assertEqual([row for row, piston in enumerate(TreeFarm.PISTONS)
                          if redstone.quasi_powered(
                              after, self.placed.world_cell(piston),
                              "west")], [])
        self.assertEqual(self.pulse(TreeFarm().twin().at(*AT)), [])

    def test_a_casing_that_carries_nothing_leaves_the_foot_unfired(self):
        """Why a casing that conducts nothing is refused: with glass for
        the blocks the line powers, the lowest pistons never fire."""
        rows = self.pulse(self.placed, dict.fromkeys(TreeFarm.FEEDS, GLASS))
        self.assertNotIn(0, rows)
        self.assertLess(len(rows), 7)

    def test_what_each_piston_pushes(self):
        """Trunks of 5 to 7 over 0 to 3 racked: a row pushes its ram, the
        trunk's log and the logs racked in it, never more than four; a row
        over the trunk its ram alone; and a full row nothing."""
        for height in HEIGHTS:
            for stored in range(4):
                rack = racked(*(height,) * stored)
                cells = laid(self.placed, tree(height), rack, lit=True)
                view = PlanView.of(cells)
                for row, piston in enumerate(TreeFarm.PISTONS):
                    with self.subTest(height=height, stored=stored, row=row):
                        found = motion.resolve(
                            view, self.placed.world_cell(piston),
                            extending=True)
                        if row < height and stored == 3:
                            self.assertIsInstance(found, motion.Blocked)
                            self.assertEqual(
                                found.at, self.placed.world_cell(
                                    (-4, row, 0)))
                            continue
                        self.assertIsInstance(found, motion.PushSet)
                        want = [] if row == 0 else [(1, row, 0)]
                        if row < height:
                            want += [(-n, row, 0) for n in range(stored + 1)]
                        self.assertEqual(
                            set(found.to_push),
                            {self.placed.world_cell(cell) for cell in want})
                        self.assertLessEqual(len(found.to_push), 4)

    def test_a_short_rack_row_takes_a_tall_trunks_top(self):
        """Rows fill by themselves: over three trunks of 5 a trunk of 7
        pushes its two top logs and nothing else."""
        view = PlanView.of(laid(self.placed, trunk(7), racked(5, 5, 5)))
        moves = [isinstance(motion.resolve(
            view, self.placed.world_cell(piston), extending=True),
            motion.PushSet) for piston in TreeFarm.PISTONS]
        self.assertEqual(moves, [False] * 5 + [True] * 2)

    def test_a_ram_comes_home_with_its_log(self):
        """Out, the ram stands where the trunk did; its piston pulls it
        back and leaves the trunk's cell and the racked log as they are."""
        placed = self.placed
        for row in range(1, 5):
            piston = placed.world_cell(TreeFarm.PISTONS[row])
            view = PlanView.of(laid(placed, trunk(5)))
            home = motion.replay(view, [(piston, True),
                                        (piston, False)])[-1].view
            self.assertEqual(
                [home.state(placed.world_cell((x, row, 0))).name
                 for x in (1, 0, -1)], [STEM, AIR, LOG])

    def test_the_motion_check_finds_no_fault(self):
        """At rest, with the rack full and the fourth tree standing, with
        that rack emptied, and with it part emptied."""
        lower = {cell: block for cell, block in racked(5, 5, 5).items()
                 if cell[1] > 2}
        for what, layers in (
                ("at rest", ({},)),
                ("rack full", (tree(5), racked(5, 5, 5))),
                ("rack full, a tall tree", (tree(7), racked(7, 7, 7))),
                ("rack emptied", (tree(5),)),
                ("rack part emptied", (tree(6), lower)),
                ("one trunk racked", (tree(7), racked(6)))):
            with self.subTest(what):
                cells = laid(self.placed, *layers, lit=what != "at rest")
                check = standing.motion_check(self.placed, overlay=cells)
                self.assertEqual(check.faults, ())
        # A block of nobody's in the trunk's place is still a fault.
        check = standing.motion_check(self.placed, overlay=laid(
            self.placed, {(0, 3, 0): STONE}))
        self.assertTrue([fault for fault in check.faults if STONE in fault])


class SceneTests(MachineSceneCase):
    """The placed farm laid over the stone scene as a plan, nothing
    written."""

    def _box(self, farm):
        (x0, y0, z0), (x1, y1, z1) = farm.box()
        return (x0 - 1, y0 - 1, z0 - 1), (x1 + 1, y1 + 1, z1 + 1)

    def test_the_light_over_the_sapling_is_twelve(self):
        _, save = self.scene()
        for frame in (Frame(AT, "south"), Frame(AT, "east", mirrored=True)):
            farm = TreeFarm().turned(frame)
            low, high = self._box(farm)
            over = farm.world_cell((0, 1, 0))
            field = simulate_block_light(save, low, high,
                                         overlay=farm.world_cells())
            self.assertEqual(field.level(*over), 12)
            # The glowstone's, and no other block's.
            cells = dict(farm.world_cells())
            cells[farm.world_cell(TreeFarm.LAMP)] = BlockState(GLASS)
            dark = simulate_block_light(save, low, high, overlay=cells)
            self.assertLess(dark.level(*over), 9)

    def test_no_monster_spawns_in_its_claim(self):
        _, save = self.scene()
        for farm in (TreeFarm().at(*AT), TreeFarm().twin().at(*AT)):
            claim = farm.claim()
            found = spawnable(save, *self._box(farm),
                              overlay=farm.world_cells())
            self.assertEqual([s for s in found
                              if (s.x, s.y, s.z) in claim], [])

    def test_nothing_it_lays_is_unsupported(self):
        _, save = self.scene()
        for frame in (Frame(AT, "south"), Frame(AT, "north", mirrored=True)):
            farm = TreeFarm().turned(frame)
            for cells in (farm.world_cells(),
                          laid(farm, trunk(7), racked(7, 6, 5), lit=True)):
                self.assertEqual(unsupported(save, *self._box(farm),
                                             overlay=cells), [])


class ScenarioTests(unittest.TestCase):

    @staticmethod
    def named(steps, name):
        (found,) = [step for step in steps
                    if getattr(step, "name", None) == name]
        return found

    @staticmethod
    def asked(steps) -> list:
        """The steps with each run of ``Expect``s as one mapping, ``{(cell,
        block, props): name}``, in order: what is asked at one moment."""
        found = []
        for step in steps:
            if not isinstance(step, Expect):
                found.append(step)
                continue
            if step.name is not None or not (
                    found and isinstance(found[-1], dict)):
                found.append({})
            block = None if step.block is None else str(step.block)
            found[-1][step.at, block,
                      tuple(sorted(dict(step.props or {}).items()))
                      ] = step.name
        return found

    def moment(self, steps, name) -> tuple:
        """``(index, what is asked)`` of the group ``name`` opens."""
        ((index, group),) = [
            (n, set(group)) for n, group in enumerate(steps)
            if isinstance(group, dict) and name in group.values()]
        return index, group

    #: The bank at rest: every ram in its cell and all seven pistons in.
    HOME = {((1, k, 0), STEM, ()) for k in range(1, 7)} | {
        (cell, None, (("extended", "false"),))
        for cell in [(1, 0, 0)] + [(2, k, 0) for k in range(1, 7)]}
    #: No log over the soil, whatever the tree's height.
    EMPTY = {((0, k, 0), AIR, ()) for k in range(7)}

    @staticmethod
    def holding(cells, block=LOG) -> set:
        return {(cell, block, ()) for cell in cells}

    def test_what_is_asked(self):
        rule = TreeFarm()
        self.assertEqual([s.name for s in rule.scenarios()],
                         ["fells", "full", "grows"])
        self.assertEqual([s.name for s in rule.twin_scenarios()], ["fells"])
        self.assertEqual([(name, len(asked), expect)
                          for name, _, asked, expect in rule.cases()],
                         [("tree_farm", 3, "pass"),
                          ("tree_farm_twin", 1, "fail")])
        self.assertFalse(hasattr(rule, "stages"))
        for scenario in rule.scenarios():
            with self.subTest(scenario=scenario.name):
                steps = scenario.steps
                self.assertEqual(steps[:3], (
                    Snapshot("rest"), Wake(),
                    Unchanged("rest", name="at_rest")))
                # A second snapshot, or a leaf read, would put a leaf's
                # distance in the play table.
                self.assertEqual([s.name for s in steps
                                  if isinstance(s, Snapshot)], ["rest"])
                self.assertEqual([s for s in steps if isinstance(s, Expect)
                                  and s.block is not None
                                  and "leaves" in str(s.block)], [])
                self.assertFalse(scenario.entities)

    def test_fells_stands_each_trunk_from_the_top(self):
        steps = TreeFarm().scenarios()[0].steps
        found, height = [], 0
        for step in steps:
            if isinstance(step, Place) and LOG in str(step.block):
                height = height or step.at[1] + 1
                if step.at == TreeFarm.SAPLING:
                    found.append(height)
                    height = 0
        self.assertEqual(found, [5, 7, 6])
        # Leaves only in the bank's own plane, before the first trunk.
        leaves = [step.at for step in steps if isinstance(step, Place)
                  and LEAVES in str(step.block)]
        self.assertTrue(leaves)
        self.assertEqual({z for _, _, z in leaves}, {0})
        self.assertLessEqual(set(leaves), leaf_cells(5))
        self.assertEqual(steps[-2:], (Wait(40), Unchanged("rest",
                                                          name="again")))

    def test_every_felling_brings_the_whole_bank_home(self):
        """Each round of ``fells``, ``full`` and ``grows``: all seven
        pistons out, then every piston and ram home over an empty column,
        and still so once all is settled."""
        self.assertEqual(len(self.HOME), 13)
        fells, full, grows = TreeFarm().scenarios()
        for scenario, heights in ((fells, (5, 7, 6)), (full, (5, 5, 5))):
            steps = self.asked(scenario.steps)
            for n, height in enumerate(heights):
                with self.subTest(scenario=scenario.name, round=n):
                    out = self.moment(steps, f"out_{n}")[1]
                    self.assertEqual(out, {
                        (cell, None, (("extended", "true"),))
                        for cell, _, props in self.HOME if props})
                    logs = self.holding((-1, k, 0) for k in range(height))
                    self.assertEqual(self.moment(steps, f"stored_{n}")[1],
                                     logs)
                    index, home = self.moment(steps, f"home_{n}")
                    self.assertEqual(home, self.HOME | self.EMPTY)
                    self.assertEqual(steps[index + 1], Wait(40))
                    self.assertLessEqual(self.HOME | self.EMPTY | logs,
                                         set(steps[index + 2]))
        steps = self.asked(grows.steps)
        for n in range(3):
            with self.subTest(scenario="grows", round=n):
                self.assertLessEqual(
                    self.HOME | self.EMPTY
                    | self.holding((-1, k, 0) for k in range(5)),
                    self.moment(steps, f"felled_{n}")[1])

    def test_full_leaves_the_fourth_tree_and_starts_again(self):
        """Over three trunks of 5 a fourth, of 7, stands: its rows 0 to 4
        where they were, its top two logs racked, the bank home and the
        line dark. The rack cleared, it waits; its base log taken out and
        set back, it is felled."""
        full = TreeFarm().scenarios()[1]
        placed = [step for step in full.steps if isinstance(step, Place)]
        trunks, height = [], 0
        for step in placed:
            if LOG in str(step.block):
                height = height or step.at[1] + 1
                if step.at == (0, 0, 0):
                    trunks.append(height)
                    height = 0
        # The last is the base log alone, set back.
        self.assertEqual(trunks, [5, 5, 5, 7, 1])

        steps = self.asked(full.steps)
        trunk_rows = self.holding((0, k, 0) for k in range(5))
        index, stands = self.moment(steps, "stands")
        self.assertEqual(steps[index - 1], Wait(40))
        self.assertEqual(stands, trunk_rows | self.HOME
                         | self.holding([(-1, 5, 0), (-1, 6, 0)]))
        self.assertEqual(self.moment(steps, "dark"), (
            index + 1, {((2, 0, 2), None, (("power", "0"),))}))

        # Nothing but the whole rack is cleared, and nothing moves for it.
        waits, still = self.moment(steps, "waits")
        cleared = steps[index + 2:waits - 1]
        self.assertEqual({(step.at, str(step.block)) for step in cleared},
                         {((x, k, 0), AIR) for x in (-3, -2, -1)
                          for k in range(7)})
        self.assertEqual(steps[waits - 1], Wait(20))
        self.assertEqual(still, trunk_rows | self.HOME)

        out, wait, back = steps[waits + 1:waits + 4]
        self.assertEqual((out.at, str(out.block)), ((0, 0, 0), AIR))
        self.assertEqual(wait, Wait(40))
        self.assertEqual(back.at, (0, 0, 0))
        self.assertIn(LOG, str(back.block))
        freed, racked_again = self.moment(steps, "freed")
        self.assertEqual(freed, waits + 4)
        self.assertEqual(racked_again,
                         self.holding((-1, k, 0) for k in range(5)))
        self.assertEqual(steps[freed + 1], Wait(40))
        self.assertEqual(self.moment(steps, "restarted"),
                         (freed + 2, self.HOME | self.EMPTY))
        self.assertEqual(len(steps), freed + 3)

    def test_the_rack_it_expects_is_the_three_trunks(self):
        """The logs ``fells`` reads last are the rack that pushing 5, 7
        and 6 fills, worked out here a row at a time."""
        steps = TreeFarm().scenarios()[0].steps
        first_clear = next(n for n, step in enumerate(steps)
                           if isinstance(step, Place)
                           and AIR in str(step.block))
        last = []
        for step in reversed(steps[:first_clear]):
            if not (isinstance(step, Expect) and step.block == LOG):
                break
            last.append(step.at)
        self.assertLessEqual(set(racked(5, 7, 6)), set(last))
        self.assertLessEqual(set(last), set(racked(5, 7, 6)))

    def test_grows_waits_out_every_tree(self):
        steps = TreeFarm().scenarios()[2].steps
        grown = [step for step in steps if isinstance(step, Grow)]
        self.assertEqual(len(grown), 3)
        for step in grown:
            self.assertEqual((step.low, step.high, step.ticks),
                             (TreeFarm.SAPLING, TreeFarm.SAPLING, 400))
        waits = [step.ticks for step in steps if isinstance(step, Wait)]
        self.assertEqual([ticks for ticks in waits if ticks > 400],
                         [440] * 3)
        self.assertEqual(sum(1 for step in steps if isinstance(step, Place)),
                         3)

    def test_the_measures_are_named_steps_that_wait(self):
        rule = TreeFarm()
        self.assertEqual(dict(rule.arithmetic()),
                         {"out": 6, "stored": 8, "cut": 12, "home": 14})
        self.assertEqual(set(rule.measures()), {"fells", "full"})
        by_name = {s.name: s for s in rule.scenarios()}
        for scenario, measures in rule.measures().items():
            for name, ticks in measures.items():
                with self.subTest(scenario=scenario, measure=name):
                    step = self.named(by_name[scenario].steps, name)
                    self.assertGreater(step.within, ticks)
        self.assertEqual(rule.measures()["full"]["freed"], 8)

    def test_its_cases_compile_and_no_batch_holds_two_grows(self):
        cases = []
        for name, circuit, asked, expect in TreeFarm().cases():
            cases += pm.compile_circuit_cases(name, "timbers", circuit,
                                              asked, expect=expect)
        self.assertEqual(len(cases), 32)
        self.assertEqual([fault for case in cases for fault
                          in pm.runnable_faults(case, 5141)], [])
        self.assertTrue(all(case.positional for case in cases))
        # One trace a case where nothing grows.
        self.assertEqual({(case.scenario.name, pm.deterministic_required(case),
                           pm.trace_by_chance(case)) for case in cases},
                         {("fells", True, False), ("full", True, False),
                          ("grows", False, True)})
        _, plan = pm.plan_launch(cases, 1, repeats=pm.REPEATS,
                                 reach=pm.PLAYER_REACH)
        asked = {case.id: case.scenario.name for case in cases}
        batches = [[asked[i] for i in ids]
                   for ids in plan["batches"].values()]
        self.assertEqual(sum(batch.count("grows") for batch in batches), 8)
        self.assertLessEqual(max(batch.count("grows") for batch in batches),
                             1)


class WriterTests(WriterCase):
    """The farm written by ``Builder.machine`` under a verdict made for it,
    and laid again over what grows in it."""

    DOORSTEP = (3, FLOOR, 2)

    def setUp(self):
        super().setUp()
        self.played.update(SHIPPED_PLAY)

    def written(self):
        circuit = TreeFarm().circuit()
        self.verdicts.update(switch_verdicts(circuit))
        directory, save, b = self.session()
        placed = circuit.at(*AT)
        result = b.machine(placed, doorstep=self.DOORSTEP, dig=True)
        return save, b, placed, result

    def test_it_is_written_on_level_ground_at_run_alone(self):
        circuit = TreeFarm().circuit()
        directory, save, b = self.session()
        self.assertRefused(b, directory, save, lambda: b.machine(
            circuit.at(*AT), doorstep=self.DOORSTEP, dig=True,
            proof="static"), "not judged")
        save, b, placed, result = self.written()
        self.assertEqual((result.proof.level, result.grown), ("run", 0))
        # Nothing is cleared but the floor it replaces: the scene's stone
        # under the sapling, its floor course being stone already.
        self.assertEqual(result.removed, {STONE: 1})
        self.assertEqual(result.written + result.already, 86)
        self.assertEqual(result.already, len(floor_course()))
        self.assertEqual(placed.verify(save, at_rest=True), [])
        report = b.finish()
        self.assertEqual((report.machines, report.machines_not_at_rest),
                         ([], []))
        self.assertEqual(report.unsupported, [])

    def stand(self, save, placed, *layers):
        """The farm's world cells as ``layers`` leave them with a trunk's
        signal on, set in the world."""
        for cell, state in laid(placed, *layers, lit=True).items():
            save.set_block(*cell, state)

    def test_a_standing_tree_is_left_whatever_the_rack_holds(self):
        full = racked(5, 5, 5)
        part = {cell: block for cell, block in full.items() if cell[1] > 2}
        for what, height, rack in (("full", 5, full), ("emptied", 5, {}),
                                   ("part emptied", 6, part)):
            with self.subTest(rack=what):
                save, _, placed, _ = self.written()
                grown = {**tree(height), **rack}
                self.stand(save, placed, grown)
                self.assertEqual(placed.verify(save), [])
                said = placed.verify(save, at_rest=True)
                self.assertEqual(len([line for line in said
                                      if line.startswith("grown: ")]),
                                 len(grown))
                self.assertEqual([line for line in placed.verify(
                    save, motion=True) if not line.startswith(
                        "not judged: ")], [])
                before = {cell: str(save.get_block(*cell))
                          for cell in placed.claim()}
                session = Builder(save)
                again = session.machine(placed, doorstep=self.DOORSTEP,
                                        dig=True)
                self.assertEqual((again.written, again.removed, again.grown),
                                 (0, {}, len(grown)))
                self.assertEqual({cell: str(save.get_block(*cell))
                                  for cell in placed.claim()}, before)
                self.assertEqual(session.finish().machines, [])

    def test_a_felled_spot_is_planted_again(self):
        save, _, placed, _ = self.written()
        cell = placed.world_cell(TreeFarm.SAPLING)
        for at, block in racked(7).items():
            save.set_block(*placed.world_cell(at), block)
        save.set_block(*cell, AIR)
        self.assertEqual(placed.verify(save), [])
        self.assertIn(f"cut: {cell} is empty, where its rule plants "
                      f"{SAPLING}", placed.verify(save, at_rest=True))
        again = Builder(save).machine(placed, doorstep=self.DOORSTEP)
        self.assertEqual((again.written, again.grown), (1, 7))
        self.assertEqual(save.get_block(*cell).name, SAPLING)

    def test_a_loose_sapling_refuses_a_second_session(self):
        """What ``describe()`` tells its owner to pick up first."""
        save, _, placed, _ = self.written()
        x, y, z = placed.world_cell((-1, 0, 1))
        save.spawn_entity("minecraft:item", x + 0.5, y, z + 0.5)
        with self.assertRaises(Refused) as caught:
            Builder(save).machine(placed, doorstep=self.DOORSTEP, dig=True)
        self.assertIn("minecraft:item", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
