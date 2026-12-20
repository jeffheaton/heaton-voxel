"""The motion model, held to the game's own answers with no game.

``craft.motion`` gives the ports of ``PistonBaseBlock.isPushable`` and
``PistonStructureResolver`` their public names (:func:`motion.pushable`,
:func:`motion.structure`); their bodies are ``craft.redstone``'s. Each
vector here is the game's own answer, asked of the 26.3 jar over the
grid level of ``tools/probe_level.py``, whose hand cases write the same
shapes down with the answers the game gives (gate L2 holds them to it), or
a fact read off the bytecode and cited beside it; none is taken from the
code. The level stage (``tools/probe_level.py``,
``fixtures/level_stage.json``) holds both ports to the game over generated
sweeps.

A piston stands at the origin facing east unless a test says otherwise, so
"at 3" is the cell ``(3, 0, 0)``. Every class is defined once
(``DefinedOnceTests``): a later task adds methods to the class that holds
its subject.
"""

from __future__ import annotations

import ast
import os
import unittest

from heaton_voxel.blocks import BlockState
from heaton_voxel.nbt import NBTError
from heaton_voxel.craft import motion, redstone
from heaton_voxel.craft._plan import PlanView
from heaton_voxel.craft.block_facts import MAX_PUSH_DEPTH, mechanics
from heaton_voxel.craft.redstone import Unknown

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOTION_PY = os.path.join(ROOT, "heaton_voxel", "craft", "motion.py")

O = (0, 0, 0)
STONE = "minecraft:stone"
SLIME = "minecraft:slime_block"
HONEY = "minecraft:honey_block"
OBSIDIAN = "minecraft:obsidian"
TORCH = "minecraft:torch"
CHEST = "minecraft:chest[facing=north,type=single,waterlogged=false]"
GLAZED = "minecraft:white_glazed_terracotta[facing=north]"
PISTON = "minecraft:piston[extended=false,facing=east]"
PISTON_OUT = "minecraft:piston[extended=true,facing=east]"
STICKY_OUT = "minecraft:sticky_piston[extended=true,facing=east]"
ARM_EAST = "minecraft:piston_head[facing=east,short=false,type=sticky]"
MOVING_EAST = "minecraft:moving_piston[facing=east,type=normal]"

#: The overworld's floor and top, as a plan alone states them.
WORLD = (-64, 319)


def at(x, y=0, z=0):
    return (x, y, z)


def view_of(cells, **kwargs) -> PlanView:
    return PlanView.of(cells, **kwargs)


def resolved(cells, *, facing="east", extending=True, piston=O,
             piston_state=PISTON, **kwargs):
    """The structure of the piston at ``piston`` over ``cells``, the piston
    laid there unless ``cells`` lays that cell itself."""
    laid = {piston: piston_state, **cells}
    return motion.structure(view_of(laid, **kwargs), piston, facing,
                            extending=extending)


def cells_of(text: str) -> tuple:
    """``"1,0,0;2,0,0"`` as cells, the level stage's token form."""
    if not text:
        return ()
    return tuple(tuple(int(v) for v in each.split(",")) for each in text.split(";"))


def line(n, block=STONE, *, start=1):
    """``n`` of ``block`` in a line east of the origin, from ``start``."""
    return {at(x): block for x in range(start, start + n)}


#: The U (``tools/probe_level.py``'s hand case
#: ``a_line_that_meets_its_own_list``): a line the piston
#: pushes, a sticky block at its end, and a sticky arm that comes back round
#: to push a second line into a cell already listed.
U_SHAPE = {at(1): STONE, at(2): STONE, at(3): SLIME, at(3, 1): STONE,
           at(3, 0, -1): SLIME, at(3, 1, -1): SLIME, at(2, 1, -1): SLIME,
           at(1, 1, -1): SLIME, at(1, 1): STONE, at(2, 1): STONE}


class _Recording:
    """A view that records every cell whose block is asked for, in order,
    and may say a border is not known; every other member is the view's."""

    def __init__(self, view, *, border=True):
        self.view = view
        self.asked: list = []
        self.border = border

    @property
    def experimental(self):
        return self.view.experimental

    def state(self, cell):
        self.asked.append(cell)
        return self.view.state(cell)

    def why(self, cell):
        return self.view.why(cell)

    def y_range(self, cell):
        return self.view.y_range(cell)

    def in_border(self, cell):
        if self.border is None:
            return None
        return self.view.in_border(cell)

    def border_why(self):
        if self.border is None:
            return "the overworld's border is on the move"
        return self.view.border_why()


class DefinedOnceTests(unittest.TestCase):
    """A second class of one name replaces the first without a word, and
    its tests stop running; this file is written by several tasks."""

    def test_every_class_here_is_defined_once(self):
        with open(__file__, encoding="utf-8") as handle:
            tree = ast.parse(handle.read())
        names = [node.name for node in tree.body if isinstance(node, ast.ClassDef)]
        twice = sorted({name for name in names if names.count(name) > 1})
        self.assertEqual(twice, [], "add methods to the class that is there")


class ImportTests(unittest.TestCase):
    """What the module names, where each name comes from, and what it
    imports."""

    def test_every_public_name_is_there_once(self):
        self.assertEqual(len(motion.__all__), len(set(motion.__all__)))
        for name in motion.__all__:
            self.assertTrue(hasattr(motion, name), name)

    def test_each_name_is_defined_here_but_the_three_ids_redstone_holds(self):
        """The three ids are the signal model's, re-exported, since its rest
        rules name them; every other public name is this module's own."""
        for name in ("PISTONS", "ARM", "MOVING"):
            self.assertIs(getattr(motion, name), getattr(redstone, name), name)
            self.assertIn(name, redstone.__all__)
        for name in motion.__all__:
            value = getattr(motion, name)
            if name in ("PISTONS", "ARM", "MOVING") or isinstance(value, (str, tuple)):
                continue
            self.assertEqual(value.__module__, motion.__name__, name)

    def test_the_ids_are_the_games(self):
        self.assertEqual(motion.PISTONS, ("minecraft:piston", "minecraft:sticky_piston"))
        self.assertEqual(motion.ARM, "minecraft:piston_head")
        self.assertEqual(motion.MOVING, "minecraft:moving_piston")
        self.assertEqual(motion.STICKY, ("minecraft:slime_block", "minecraft:honey_block"))

    def test_the_sticky_ids_are_the_resolvers_own(self):
        """The resolver cannot import this module, so the two sticky ids
        have a home in each, held equal here."""
        self.assertEqual(motion.STICKY, (redstone._SLIME, redstone._HONEY))

    def test_d7_says_nothing_here_has_run_it(self):
        self.assertTrue(motion.D7.endswith("Nothing here has run it."))

    def test_it_imports_by_name_and_only_what_stands_below_it(self):
        """Each import is ``from .module import name`` (or of the lower tier,
        ``from ..module``), of a module the signal model may stand on or of
        the signal model itself: never ``survey``, ``blockinfo``, the
        builders or ``connect``, and never ``import heaton_voxel...``."""
        with open(MOTION_PY, encoding="utf-8") as handle:
            tree = ast.parse(handle.read())
        found = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertFalse(alias.name.startswith("heaton_voxel"), alias.name)
            elif isinstance(node, ast.ImportFrom):
                if node.module == "__future__" or node.module == "typing":
                    continue
                self.assertGreaterEqual(node.level, 1, node.module)
                self.assertIsNotNone(node.module, "from . import ...")
                found.add("." * node.level + node.module)
        self.assertLessEqual(found, {"..blocks", "..nbt", "._plan", ".block_facts",
                                     ".block_registry", ".errors", ".redstone"})
        self.assertIn(".redstone", found)

    def test_the_resolver_is_a_class_of_the_signal_model_with_its_reorder(self):
        """The level stage swaps ``redstone._Resolver.reorder`` to say which
        cases the reorder changed, so it is a method of its own on a class
        at the module's top level."""
        self.assertTrue(isinstance(redstone._Resolver, type))
        self.assertTrue(callable(redstone._Resolver.reorder))


class ArmTests(unittest.TestCase):
    """``arm_of``: the arm a piston's extension sets (javap, 26.3,
    ``moveBlocks`` 473-518)."""

    def test_the_arm_faces_the_pistons_way_and_takes_its_type(self):
        self.assertEqual(
            str(motion.arm_of(BlockState.parse(PISTON))),
            "minecraft:piston_head[facing=east,short=false,type=normal]")
        self.assertEqual(
            str(motion.arm_of("minecraft:sticky_piston[extended=true,facing=up]")),
            "minecraft:piston_head[facing=up,short=false,type=sticky]")

    def test_a_facing_left_out_is_the_blocks_default(self):
        self.assertEqual(motion.arm_of("minecraft:piston").properties["facing"],
                         "north")

    def test_a_block_that_is_no_piston_is_refused(self):
        with self.assertRaises(NBTError) as caught:
            motion.arm_of(STONE)
        self.assertIn("not a piston", str(caught.exception))
        with self.assertRaises(NBTError):
            motion.arm_of(motion.ARM)


class PushableTests(unittest.TestCase):
    """``isPushable``, one row a test, each the game's answer (run, 26.3)
    but where a row cites the bytecode."""

    def ask(self, block, push="east", *, allow=False, facing="east", cell=O,
            **kwargs):
        view = view_of({cell: block}, **kwargs)
        return motion.pushable(view, cell, push, allow_destroy=allow,
                               piston_facing=facing)

    def test_stone_moves(self):
        self.assertIs(self.ask(STONE), True)

    def test_air_moves(self):
        self.assertIs(self.ask("minecraft:air"), True)
        self.assertIs(self.ask("minecraft:cave_air"), True)

    def test_the_four_blocks_26_2_names_never_move(self):
        """Obsidian, crying obsidian, a respawn anchor and reinforced
        deepslate: refused by name in 26.2's ``isPushable`` (javap, 26.2,
        44-85), each ``IMMOVEABLE`` in 26.3's facts."""
        for block in (OBSIDIAN, "minecraft:crying_obsidian",
                      "minecraft:respawn_anchor[charges=0]",
                      "minecraft:reinforced_deepslate"):
            with self.subTest(block=block):
                self.assertEqual(mechanics(*_split(block)).push, "IMMOVEABLE")
                self.assertIs(self.ask(block), False)

    def test_bedrock_never_moves(self):
        self.assertIs(self.ask("minecraft:bedrock"), False)

    def test_a_torch_moves_only_where_a_line_may_pop_it(self):
        self.assertIs(self.ask(TORCH, allow=True), True)
        self.assertIs(self.ask(TORCH, allow=False), False)

    def test_glazed_terracotta_moves_only_the_way_the_piston_faces(self):
        self.assertIs(self.ask(GLAZED, "east", facing="east"), True)
        self.assertIs(self.ask(GLAZED, "east", facing="north"), False)

    def test_a_chest_holds_a_block_entity_and_never_moves(self):
        self.assertIs(self.ask(CHEST), False)

    def test_a_piston_moves_only_retracted(self):
        self.assertIs(self.ask(PISTON), True)
        self.assertIs(self.ask(PISTON_OUT), False)

    def test_a_sticky_piston_moves_only_retracted(self):
        """Either piston, by identity (84-121)."""
        self.assertIs(self.ask("minecraft:sticky_piston[extended=false,facing=up]"), True)
        self.assertIs(self.ask("minecraft:sticky_piston[extended=true,facing=up]"), False)

    def test_a_moving_piston_never_moves(self):
        self.assertIs(self.ask(MOVING_EAST), False)

    def test_at_the_top_it_moves_any_way_but_up(self):
        top = at(0, 319)
        self.assertIs(self.ask(STONE, "up", cell=top, y_range=WORLD), False)
        self.assertIs(self.ask(STONE, "east", cell=top, y_range=WORLD), True)

    def test_past_the_top_nothing_moves(self):
        self.assertIs(self.ask(STONE, "east", cell=at(0, 320), y_range=WORLD), False)
        self.assertIs(self.ask("minecraft:air", cell=at(0, 320), y_range=WORLD), False)

    def test_on_the_floor_it_moves_any_way_but_down(self):
        floor = at(0, -64)
        self.assertIs(self.ask(STONE, "down", cell=floor, y_range=WORLD), False)
        self.assertIs(self.ask(STONE, "up", cell=floor, y_range=WORLD), True)

    def test_below_the_floor_nothing_moves(self):
        self.assertIs(self.ask(STONE, cell=at(0, -65), y_range=WORLD), False)

    def test_air_on_the_floor_moves_even_down(self):
        """From the bytecode (javap, 26.3): air answers yes at 35-43,
        before the floor is asked at 44-63."""
        floor = at(0, -64)
        self.assertIs(self.ask("minecraft:air", "down", cell=floor, y_range=WORLD), True)
        self.assertIs(self.ask("minecraft:air", "up", cell=at(0, 319), y_range=WORLD),
                      True)

    def test_outside_the_border_nothing_moves(self):
        """From the bytecode alone (22-34, ``isWithinBounds``): no border
        but the default was run. A border of size 5 about ``(0.5, 0.5)``
        holds x 2 and not 3."""
        border = (0.5, 0.5, 5.0)
        self.assertIs(self.ask(STONE, cell=at(2), border=border), True)
        self.assertIs(self.ask(STONE, cell=at(3), border=border), False)
        self.assertIs(self.ask("minecraft:air", cell=at(3), border=border), False)

    def test_a_border_not_known_is_unknown(self):
        view = _Recording(view_of({O: STONE}), border=None)
        found = motion.pushable(view, O, "east", allow_destroy=False,
                                piston_facing="east")
        self.assertIsInstance(found, Unknown)
        self.assertEqual((found.low, found.high, found.cells), (0, 1, (O,)))
        self.assertIn("inside the world border is not known", found.reason)
        self.assertIn("on the move", found.reason)

    def test_a_cell_not_read_is_unknown(self):
        found = motion.pushable(view_of({}, elsewhere=None), O, "east",
                                allow_destroy=False, piston_facing="east")
        self.assertIsInstance(found, Unknown)
        self.assertEqual((found.high, found.cells), (1, (O,)))

    def test_a_plan_alone_with_no_heights_has_no_top_and_no_floor(self):
        self.assertIs(self.ask(STONE, "up", cell=at(0, 319)), True)
        self.assertIs(self.ask(STONE, "up", cell=at(0, 10_000)), True)
        self.assertIs(self.ask(STONE, "down", cell=at(0, -10_000)), True)

    def test_over_a_world_a_chunk_not_read_leaves_its_heights_unknown(self):
        """A plan laid over a chunk the world does not hold: its floor and
        top are not known, so a yes is unknown and a no the heights do not
        decide stands. Over a chunk the world holds, the heights are its
        own."""
        from tests import machine_scene
        _, save = machine_scene.scene(self)
        near, far = (5, 319, 5), (5000, 319, 5000)
        chest = (5000, 64, 5001)
        view = PlanView.over(save, overlay={near: STONE, far: STONE, chest: CHEST})
        self.assertEqual(view.y_range(near), WORLD)
        self.assertIsNone(view.y_range(far))

        def ask(cell, push):
            return motion.pushable(view, cell, push, allow_destroy=False,
                                   piston_facing=push)

        self.assertIs(ask(near, "up"), False)
        self.assertIs(ask(near, "east"), True)
        for push in ("up", "east"):
            with self.subTest(push=push):
                found = ask(far, push)
                self.assertIsInstance(found, Unknown)
                self.assertEqual((found.low, found.high, found.cells), (0, 1, (far,)))
                self.assertIn("floor and top at (5000, 319, 5000) are not known",
                              found.reason)
        self.assertIs(ask(chest, "east"), False)
        # The structure stops where the game would read the heights.
        piston = (5000, 318, 5000)
        view = PlanView.over(save, overlay={
            piston: "minecraft:piston[extended=false,facing=up]", far: STONE})
        found = motion.structure(view, piston, "up", extending=True)
        self.assertIsInstance(found, Unknown)
        # Through a settle's view the same.
        unsure = redstone._Unsure(PlanView.over(save, overlay={far: STONE}), {})
        self.assertIsInstance(motion.pushable(unsure, far, "east", allow_destroy=False,
                                              piston_facing="east"), Unknown)

    def test_a_piston_whose_pose_a_settle_could_not_say_is_unknown(self):
        """``isPushable`` reads one play property, a piston's ``extended``;
        where a settle could not say it, the answer is not known."""
        unsure = Unknown("not settled", cells=(O,))
        view = redstone._Unsure(view_of({O: PISTON}), {O: unsure})
        found = motion.pushable(view, O, "east", allow_destroy=False,
                                piston_facing="east")
        self.assertIsInstance(found, Unknown)
        self.assertIn("whether the piston at (0, 0, 0) is extended", found.reason)
        # A stone the settle could not say is still stone.
        view = redstone._Unsure(view_of({O: STONE}), {O: unsure})
        self.assertIs(motion.pushable(view, O, "east", allow_destroy=False,
                                      piston_facing="east"), True)

    def test_what_it_is_given_is_checked(self):
        view = view_of({O: STONE})
        with self.assertRaises(NBTError):
            motion.pushable(view, O, "sideways", allow_destroy=False,
                            piston_facing="east")
        with self.assertRaises(NBTError):
            motion.pushable(view, O, "east", allow_destroy=False,
                            piston_facing="nowhere")
        with self.assertRaises(NBTError) as caught:
            motion.pushable(view, O, "east", allow_destroy=1, piston_facing="east")
        self.assertEqual(str(caught.exception), "allow_destroy=1: say True or False")
        with self.assertRaises(NBTError):
            motion.pushable(view, (0, 0), "east", allow_destroy=False,
                            piston_facing="east")


def _split(text):
    state = BlockState.parse(text)
    return state.name, state.properties


class StructureTests(unittest.TestCase):
    """The resolver, each vector the game's (run, 26.3, over
    ``tools/probe_level.py``'s grid level; the U and the U less its stone
    at ``3,1,0`` are its hand cases ``a_line_that_meets_its_own_list`` and
    ``the_same_arm_meeting_nothing_listed``), its lists in the game's
    order, compared on failure too."""

    def assertStructure(self, found, resolves, pushed, destroyed="",
                        reason="", at_cell=None):
        self.assertIsInstance(found, motion.Structure)
        self.assertEqual((found.resolves, found.to_push, found.to_destroy),
                         (resolves, cells_of(pushed), cells_of(destroyed)))
        self.assertEqual((found.reason, found.at), (reason, at_cell))

    def test_twelve_stone_in_a_line_move(self):
        self.assertStructure(resolved(line(12)), True,
                             ";".join(f"{x},0,0" for x in range(1, 13)))

    def test_thirteen_do_not(self):
        self.assertStructure(resolved(line(13)), False,
                             ";".join(f"{x},0,0" for x in range(1, 13)),
                             reason="limit", at_cell=at(13))

    def test_slime_drags_what_stands_beside_it_and_its_line(self):
        cells = {at(1): SLIME, at(1, 1): STONE, at(1, 0, 1): STONE, at(2, 1): STONE}
        self.assertStructure(resolved(cells), True, "1,0,0;1,1,0;2,1,0;1,0,1")

    def test_a_sticky_start_lists_what_sticks_behind_it_first(self):
        cells = {at(1): STONE, at(2): SLIME, at(2, 1): SLIME, at(1, 1): STONE}
        self.assertStructure(resolved(cells), True, "1,0,0;2,0,0;1,1,0;2,1,0")

    def test_the_walk_back_stops_at_a_block_that_does_not_stick(self):
        cells = {at(1): STONE, at(2): STONE, at(3): SLIME, at(3, 1): SLIME,
                 at(2, 1): SLIME, at(1, 1): STONE, at(0, 1): STONE}
        self.assertStructure(resolved(cells), True,
                             "1,0,0;2,0,0;3,0,0;1,1,0;2,1,0;3,1,0")

    def test_honey_does_not_hold_slime(self):
        cells = {at(1): STONE, at(2): SLIME, at(2, 1): SLIME, at(1, 1): HONEY}
        self.assertStructure(resolved(cells), True, "1,0,0;2,0,0;2,1,0")

    def test_honey_above_slime_is_left_with_what_stands_on_it(self):
        cells = {at(1): SLIME, at(1, 1): HONEY, at(1, 2): STONE}
        self.assertStructure(resolved(cells), True, "1,0,0")

    def test_glazed_terracotta_is_pushed_in_a_line_and_never_dragged(self):
        cells = {at(1): SLIME, at(1, 1): GLAZED, at(2): GLAZED}
        self.assertStructure(resolved(cells), True, "1,0,0;2,0,0")

    def test_an_immovable_block_ahead_blocks_the_line(self):
        self.assertStructure(resolved({at(1): STONE, at(2): OBSIDIAN}), False,
                             "1,0,0", reason="blocked", at_cell=at(2))

    def test_an_immovable_block_beside_slime_is_left_and_blocks_nothing(self):
        self.assertStructure(resolved({at(1): SLIME, at(1, 1): OBSIDIAN}), True,
                             "1,0,0")

    def test_a_block_that_pops_ends_a_line_and_pops(self):
        self.assertStructure(resolved({at(1): STONE, at(2): TORCH}), True,
                             "1,0,0", "2,0,0")

    def test_a_block_that_pops_at_the_start_pops_alone(self):
        self.assertStructure(resolved({at(1): TORCH}), True, "", "1,0,0")

    def test_a_block_that_pops_beside_slime_is_neither_dragged_nor_popped(self):
        self.assertStructure(resolved({at(1): SLIME, at(1, 1): TORCH}), True,
                             "1,0,0")

    def test_a_block_entity_at_the_start_cannot_be_pushed(self):
        self.assertStructure(resolved({at(1): CHEST}), False, "",
                             reason="start", at_cell=at(1))

    def test_a_retracted_piston_is_pushed(self):
        self.assertStructure(resolved({at(1): PISTON}), True, "1,0,0")

    def test_an_extended_piston_ahead_blocks(self):
        self.assertStructure(resolved({at(1): PISTON, at(2): PISTON_OUT}), False,
                             "1,0,0", reason="blocked", at_cell=at(2))

    def test_a_dragged_block_off_the_twelfth_passes_the_count(self):
        """``count + size > 12`` as a line gathers: eleven stone and slime
        at 12 are twelve, and the stone above the slime one more."""
        cells = {**line(11), at(12): SLIME, at(12, 1): STONE}
        self.assertStructure(resolved(cells), False,
                             ";".join(f"{x},0,0" for x in range(1, 13)),
                             reason="limit", at_cell=at(12, 1))

    def test_ten_and_a_dragged_block_move(self):
        cells = {**line(10), at(11): SLIME, at(11, 1): STONE}
        self.assertStructure(resolved(cells), True,
                             ";".join(f"{x},0,0" for x in range(1, 12)) + ";11,1,0")

    def test_a_branch_that_reaches_the_piston_leaves_it_and_goes_on(self):
        """Facing up: the walk back from the slime at ``0,1,0`` stops at the
        piston's own cell."""
        cells = {at(0, 1): SLIME, at(1, 1): SLIME, at(1): SLIME}
        found = resolved(cells, facing="up",
                         piston_state="minecraft:piston[extended=false,facing=up]")
        self.assertStructure(found, True, "0,1,0;1,0,0;1,1,0")

    def test_a_line_that_meets_its_own_list_is_moved_in_before_it(self):
        """The U: the arm's line of ``1,1,0``, ``2,1,0`` walks into
        ``3,1,0``, already listed, and ``reorderListAtCollision`` moves the
        two in before it (the game's list, run, 26.3; ``tools/probe_level.py``'s
        hand case ``a_line_that_meets_its_own_list``)."""
        self.assertStructure(resolved(U_SHAPE), True,
                             "1,0,0;2,0,0;3,0,0;1,1,0;2,1,0;3,1,0;"
                             "3,0,-1;1,1,-1;2,1,-1;3,1,-1")

    def test_the_same_arm_meeting_nothing_listed_appends(self):
        """The U less its stone at ``3,1,0``: the arm's line runs out into
        air and is listed where the walk reaches it (``tools/probe_level.py``'s
        hand case ``the_same_arm_meeting_nothing_listed``, whose answer is
        the port's until gate L2 holds it to the game)."""
        cells = dict(U_SHAPE)
        del cells[at(3, 1)]
        self.assertStructure(resolved(cells), True,
                             "1,0,0;2,0,0;3,0,0;3,0,-1;1,1,-1;2,1,-1;3,1,-1;"
                             "1,1,0;2,1,0")

    def test_the_u_passes_through_the_reorder_and_its_twin_does_not(self):
        """With ``reorder`` made the identity the U's list is the append-only
        walk's, and its twin's is unchanged: the reorder is what makes the
        two differ."""
        twin = dict(U_SHAPE)
        del twin[at(3, 1)]
        before = (resolved(U_SHAPE), resolved(twin))
        calls = []
        original = redstone._Resolver.reorder

        def identity(self, added, hit):
            calls.append((added, hit))

        redstone._Resolver.reorder = identity
        try:
            after = (resolved(U_SHAPE), resolved(twin))
        finally:
            redstone._Resolver.reorder = original
        self.assertEqual(len(calls), 1)
        self.assertNotEqual(after[0].to_push, before[0].to_push)
        self.assertEqual(sorted(after[0].to_push), sorted(before[0].to_push))
        self.assertEqual(after[1], before[1])

    def test_the_u_turned_every_way_and_mirrored_meets_its_own_list(self):
        """In all six facings and both hands the U, turned with its piston,
        moves its ten cells turned the same way and passes through the
        reorder once, and its twin never does. In the four level facings
        its list is the east one's turned; facing up or down the branches
        are taken in ``Direction.values()`` order from other sides, so the
        order is the walk's own there, and the set is the same."""
        turns = {"east": lambda x, y, z: (x, y, z),
                 "west": lambda x, y, z: (-x, y, -z),
                 "south": lambda x, y, z: (-z, y, x),
                 "north": lambda x, y, z: (z, y, -x),
                 "up": lambda x, y, z: (-y, x, z),
                 "down": lambda x, y, z: (y, -x, z)}
        want = cells_of("1,0,0;2,0,0;3,0,0;1,1,0;2,1,0;3,1,0;"
                        "3,0,-1;1,1,-1;2,1,-1;3,1,-1")
        twin_of = dict(U_SHAPE)
        del twin_of[at(3, 1)]
        calls = []
        original = redstone._Resolver.reorder

        def counted(self, added, hit):
            calls.append((added, hit))
            original(self, added, hit)

        redstone._Resolver.reorder = counted
        try:
            for facing, turn in turns.items():
                for hand in (1, -1):
                    with self.subTest(facing=facing, hand=hand):
                        def laid(cells):
                            return {turn(x, y, hand * z): block
                                    for (x, y, z), block in cells.items()}
                        piston = f"minecraft:piston[extended=false,facing={facing}]"
                        del calls[:]
                        found = resolved(laid(U_SHAPE), facing=facing,
                                         piston_state=piston)
                        self.assertEqual(len(calls), 1)
                        turned = tuple(turn(x, y, hand * z) for x, y, z in want)
                        self.assertTrue(found.resolves)
                        self.assertEqual(sorted(found.to_push), sorted(turned))
                        if facing not in ("up", "down"):
                            self.assertEqual(found.to_push, turned)
                        del calls[:]
                        twin = resolved(laid(twin_of), facing=facing,
                                        piston_state=piston)
                        self.assertEqual(calls, [])
                        self.assertEqual(len(twin.to_push), 9)
        finally:
            redstone._Resolver.reorder = original

    def test_retracting_raw_the_arm_blocks_the_pull(self):
        """The raw resolver with the arm in place: ``moveBlocks`` clears it
        before the game asks, and asked here it is blocked there."""
        cells = {O: STICKY_OUT, at(1): ARM_EAST, at(2): STONE}
        self.assertStructure(resolved(cells, extending=False), False, "2,0,0",
                             reason="blocked", at_cell=at(1))

    def test_retracting_with_the_arm_cleared_a_sticky_start_drags(self):
        cells = {O: STICKY_OUT, at(2): SLIME, at(2, 1): STONE, at(3): STONE}
        self.assertStructure(resolved(cells, extending=False), True,
                             "3,0,0;2,0,0;2,1,0")

    def test_a_retractions_branch_line_pushes_glazed_terracotta_ahead_of_it(self):
        """The resolver's forward ask is ``isPushable(state, level, pos,
        pushDirection, true, pushDirection)`` (``addBlockLine`` 374-409,
        javap, 26.3): its last argument is the push, not the piston's
        facing, so on a retraction glazed terracotta ahead of a branch line
        is pushed toward the piston, which a ``PUSH`` block asked with the
        piston's facing would refuse. The smallest witness of resolver
        sweep case 476 of ``tools/probe_level.py``, which the tool's run
        compares with the game (gates L1 and L3) and
        ``fixtures/level_stage.json`` does not keep, so from the fixture
        alone nothing tells the two apart."""
        cells = {O: STICKY_OUT, at(2): SLIME, at(2, 1): SLIME, at(1, 1): GLAZED}
        self.assertStructure(resolved(cells, extending=False), True,
                             "2,0,0;2,1,0;1,1,0")

    def test_retracting_stone_drags_nothing_behind_it(self):
        cells = {O: STICKY_OUT, at(2): STONE, at(3): STONE}
        self.assertStructure(resolved(cells, extending=False), True, "2,0,0")

    def test_retracting_a_torch_is_neither_pulled_nor_popped(self):
        cells = {O: STICKY_OUT, at(2): TORCH}
        self.assertStructure(resolved(cells, extending=False), False, "",
                             reason="start", at_cell=at(2))

    def test_at_the_worlds_top_and_floor_nothing_starts(self):
        up = "minecraft:piston[extended=false,facing=up]"
        down = "minecraft:piston[extended=false,facing=down]"
        found = resolved({at(0, 319): STONE}, facing="up", piston=at(0, 318),
                         piston_state=up, y_range=WORLD)
        self.assertStructure(found, False, "", reason="start", at_cell=at(0, 319))
        found = resolved({}, facing="up", piston=at(0, 319), piston_state=up,
                         y_range=WORLD)
        self.assertStructure(found, False, "", reason="start", at_cell=at(0, 320))
        found = resolved({at(0, -64): STONE}, facing="down", piston=at(0, -63),
                         piston_state=down, y_range=WORLD)
        self.assertStructure(found, False, "", reason="start", at_cell=at(0, -64))

    def test_a_walk_back_of_twelve_moves_and_of_thirteen_does_not(self):
        """A slime start and a row of slime over it running back past the
        piston: the branch's walk back lists eleven behind the start, twelve
        in all, and stops at the thirteenth, where nothing is appended (run,
        26.3)."""
        def row(n):
            return {at(1 - k, 1): SLIME for k in range(n)}

        self.assertStructure(
            resolved({at(1): SLIME, **row(11)}), True,
            "1,0,0;" + ";".join(f"{1 - k},1,0" for k in range(10, -1, -1)))
        self.assertStructure(resolved({at(1): SLIME, **row(12)}), False, "1,0,0",
                             reason="limit", at_cell=at(-10, 1))

    def test_a_line_moved_in_at_a_collision_branches_there(self):
        """The U with its arm's first block slime and a stone on it: the
        main walk has passed the place the reorder moves that slime to, and
        only the branching after the collision lists the stone (run, 26.3)."""
        cells = {**U_SHAPE, at(1, 1): SLIME, at(1, 2): STONE}
        self.assertStructure(resolved(cells), True,
                             "1,0,0;2,0,0;3,0,0;1,1,0;2,1,0;3,1,0;"
                             "3,0,-1;1,1,-1;2,1,-1;3,1,-1;1,2,0")

    def test_a_branch_whose_line_walks_into_the_piston_blocks(self):
        """A branch of slime over the piston and back down to a stone behind
        it: that stone's line ahead meets the piston's own cell (run, 26.3;
        ``tools/probe_level.py``'s hand case
        ``a_branch_that_meets_the_piston_blocks``)."""
        cells = {at(1): SLIME, at(1, 1): SLIME, at(0, 1): SLIME, at(-1, 1): SLIME,
                 at(-1): STONE}
        self.assertStructure(resolved(cells), False, "1,0,0;-1,1,0;0,1,0;1,1,0;-1,0,0",
                             reason="blocked", at_cell=O)

    def test_a_walk_back_asks_with_the_side_it_walks(self):
        """Glazed terracotta behind a branch's slime is asked as moved the
        way the walk goes back, which it is not, so it stays; stone in its
        place comes (run, 26.3)."""
        glazed = {at(1): SLIME, at(1, 1): SLIME, at(0, 1): GLAZED}
        self.assertStructure(resolved(glazed), True, "1,0,0;1,1,0")
        stone = {at(1): SLIME, at(1, 1): SLIME, at(0, 1): STONE}
        self.assertStructure(resolved(stone), True, "1,0,0;0,1,0;1,1,0")

    def test_retracting_glazed_terracotta_is_not_pulled(self):
        """The start is asked with the piston's facing, which a pull is
        not (run, 26.3; ``tools/probe_level.py``'s hand case
        ``glazed_terracotta_is_not_pulled``)."""
        cells = {O: STICKY_OUT, at(2): GLAZED}
        self.assertStructure(resolved(cells, extending=False), False, "",
                             reason="start", at_cell=at(2))

    def test_a_honey_start_drags_stone(self):
        """Honey is sticky as slime is (run, 26.3; ``tools/probe_level.py``'s
        hand case ``honey_does_not_drag_slime``)."""
        self.assertStructure(resolved({at(1): HONEY, at(1, 1): STONE}), True,
                             "1,0,0;1,1,0")

    def test_an_extended_sticky_piston_ahead_blocks(self):
        cells = {at(1): "minecraft:sticky_piston[extended=true,facing=up]"}
        self.assertStructure(resolved(cells), False, "", reason="start",
                             at_cell=at(1))

    def test_the_count_is_the_games(self):
        self.assertEqual(MAX_PUSH_DEPTH, 12)

    def test_what_it_is_given_is_checked(self):
        view = view_of({O: PISTON})
        with self.assertRaises(NBTError) as caught:
            motion.structure(view, O, "east", extending="yes")
        self.assertEqual(str(caught.exception), "extending='yes': say True or False")
        with self.assertRaises(NBTError):
            motion.structure(view, O, "sideways", extending=True)
        with self.assertRaises(NBTError):
            motion.structure(view, "origin", "east", extending=True)

    def test_it_asks_whatever_stands_at_the_piston(self):
        """The raw resolver reads no block at the piston's own cell: asked
        of a cell holding stone, it answers as of a piston."""
        cells = {O: STONE, at(1): STONE}
        found = motion.structure(view_of(cells), O, "east", extending=True)
        self.assertStructure(found, True, "1,0,0")


class StructureReadTests(unittest.TestCase):
    """Cells are read where, and in the order, the game reads them: a cell
    not read where the game reads it makes the answer unknown, and one the
    game never reads is never asked for."""

    def test_a_cell_not_read_in_the_line_is_unknown(self):
        view = view_of({O: PISTON, at(1): STONE}, elsewhere=None)
        found = motion.structure(view, O, "east", extending=True)
        self.assertIsInstance(found, Unknown)
        self.assertEqual((found.low, found.high), (0, 1))
        self.assertIn(at(2), found.cells)

    def test_a_cell_not_read_beside_slime_is_unknown(self):
        view = view_of({O: PISTON, at(1): SLIME, at(2): "minecraft:air"},
                       elsewhere=None)
        found = motion.structure(view, O, "east", extending=True)
        self.assertIsInstance(found, Unknown)
        self.assertEqual(found.cells, (at(1, -1),))

    def test_past_the_air_that_ends_a_line_nothing_is_read(self):
        cells = {O: PISTON, at(1): STONE, at(2): "minecraft:air"}
        view = _Recording(view_of(cells, elsewhere=None))
        found = motion.structure(view, O, "east", extending=True)
        self.assertEqual((found.resolves, found.to_push), (True, (at(1),)))
        self.assertNotIn(at(3), view.asked)
        # Nothing beside the stone, which is not sticky, is asked for.
        self.assertEqual(sorted(set(view.asked)), [at(1), at(2)])

    def test_a_block_that_does_not_stick_starts_no_walk_back(self):
        cells = {O: PISTON, at(1): STONE, at(2): "minecraft:air"}
        view = _Recording(view_of(cells, elsewhere=None))
        motion.structure(view, O, "east", extending=True)
        self.assertNotIn(O, view.asked)

    def test_a_border_not_known_is_unknown_where_the_game_asks_it(self):
        view = _Recording(view_of({O: PISTON, at(1): STONE}), border=None)
        found = motion.structure(view, O, "east", extending=True)
        self.assertIsInstance(found, Unknown)
        self.assertEqual(found.cells, (at(1),))

    def test_a_known_answer_is_given_though_cells_beyond_it_are_not_read(self):
        """A chest at the start stops the resolver before anything else is
        read."""
        view = _Recording(view_of({O: PISTON, at(1): CHEST}, elsewhere=None))
        found = motion.structure(view, O, "east", extending=True)
        self.assertEqual((found.resolves, found.reason), (False, "start"))
        self.assertEqual(view.asked, [at(1)])


# --------------------------------------------------------------------------
# The travel: resolve, apply, replay, working_volume, check, describe
# --------------------------------------------------------------------------

STICKY_IN = "minecraft:sticky_piston[extended=false,facing=east]"
PLAIN_ARM = "minecraft:piston_head[facing=east,short=false,type=normal]"
AIR = "minecraft:air"


def state(text) -> BlockState:
    """``text`` as the view reads it: every property, defaults filled."""
    return PlanView.of({O: text}).state(O)


def travel_of(cells, *, extending=True, piston=O, piston_state=PISTON, **kwargs):
    """What ``motion.resolve`` answers for the piston at ``piston`` over
    ``cells``, the piston laid there unless ``cells`` lays that cell."""
    laid = {piston: piston_state, **cells}
    return motion.resolve(view_of(laid, **kwargs), piston, extending=extending)


def pulled(ahead):
    """The return of an extended sticky piston facing east with its arm at
    1 and ``ahead`` two before it."""
    return travel_of({at(1): ARM_EAST, at(2): ahead}, extending=False,
                     piston_state=STICKY_OUT)


#: The layout of ``rigs.motion_cases()``'s ``part_sticky_pull_blocked``,
#: pushing east from the origin: slime at ``u``, obsidian over it, stone
#: over ``2u``.
PULL_BLOCKED = {at(1): SLIME, at(1, 1): OBSIDIAN, at(2, 1): STONE}


class ResolveTests(unittest.TestCase):
    """``resolve``: the travel, as ``triggerEvent`` and ``moveBlocks``
    take the resolver's answer (javap, 26.3). Each pull row is the
    bytecode's, ``PistonBaseBlock.triggerEvent`` 425-500 (javap, 26.3),
    with what the resolver asks of each block the level stage's push
    asks."""

    def test_an_extension_is_the_structures(self):
        for cells, sticky, piston_state in ((U_SHAPE, False, PISTON),
                                            ({at(1): STONE, at(2): TORCH}, True,
                                             STICKY_IN)):
            with self.subTest(cells=sorted(cells)):
                found = travel_of(cells, piston_state=piston_state)
                raw = resolved(cells, piston_state=piston_state)
                self.assertEqual(found, motion.PushSet(
                    O, "east", True, raw.to_push, raw.to_destroy, sticky))
                self.assertEqual(found.unpulled, "")

    def test_a_start_that_cannot_be_pushed_is_blocked_in_its_words(self):
        found = travel_of({at(1): CHEST})
        self.assertEqual(found, motion.Blocked(O, "start", at(1), state(CHEST)))
        self.assertEqual(
            str(found),
            "the piston at (0, 0, 0) cannot push minecraft:chest[facing=north,"
            "type=single,waterlogged=false] at (1, 0, 0): it holds a block entity")
        self.assertEqual(str(travel_of({at(1): "minecraft:bedrock"})),
                         "the piston at (0, 0, 0) cannot push minecraft:bedrock at "
                         "(1, 0, 0): nothing breaks it")
        self.assertEqual(
            str(travel_of({at(1): "minecraft:sticky_piston[extended=true,facing=up]"})),
            "the piston at (0, 0, 0) cannot push minecraft:sticky_piston[extended=true,"
            "facing=up] at (1, 0, 0): an extended piston does not move")

    def test_a_line_that_meets_what_it_cannot_push_is_blocked_in_its_words(self):
        found = travel_of({at(1): STONE, at(2): OBSIDIAN})
        self.assertEqual(found, motion.Blocked(O, "blocked", at(2), state(OBSIDIAN)))
        self.assertEqual(str(found), "the line the piston at (0, 0, 0) pushes meets "
                                     "minecraft:obsidian at (2, 0, 0): it is IMMOVEABLE")

    def test_a_line_that_meets_the_piston_says_so(self):
        """``tools/probe_level.py``'s hand case
        ``a_branch_that_meets_the_piston_blocks``."""
        cells = {at(1): SLIME, at(1, 1): SLIME, at(0, 1): SLIME, at(-1, 1): SLIME,
                 at(-1): STONE}
        found = travel_of(cells)
        self.assertEqual((found.reason, found.at), ("blocked", O))
        self.assertEqual(str(found), "the line the piston at (0, 0, 0) pushes meets "
                                     "the piston itself")

    def test_thirteen_blocks_are_the_limit_in_its_words(self):
        found = travel_of(line(13))
        self.assertEqual(found, motion.Blocked(O, "limit", at(13), state(STONE)))
        self.assertEqual(str(found), "the piston at (0, 0, 0) would move more than 12 "
                                     "blocks: the count passes 12 at (13, 0, 0)")
        self.assertIsInstance(travel_of(line(12)), motion.PushSet)

    def test_the_worlds_heights_and_border_say_why(self):
        up = "minecraft:piston[extended=false,facing=up]"
        down = "minecraft:piston[extended=false,facing=down]"
        self.assertEqual(
            str(travel_of({at(0, 319): STONE}, piston=at(0, 318), piston_state=up,
                          y_range=WORLD)),
            "the piston at (0, 318, 0) cannot push minecraft:stone at (0, 319, 0): "
            "it stands at the world's top")
        self.assertEqual(
            str(travel_of({}, piston=at(0, 319), piston_state=up, y_range=WORLD)),
            "the piston at (0, 319, 0) cannot push minecraft:air at (0, 320, 0): "
            "it is outside the world's heights")
        self.assertEqual(
            str(travel_of({at(0, -64): STONE}, piston=at(0, -63), piston_state=down,
                          y_range=WORLD)),
            "the piston at (0, -63, 0) cannot push minecraft:stone at (0, -64, 0): "
            "it stands on the world's floor")
        # A border five wide about (0.5, 0.5) holds x -2 to 2.
        self.assertEqual(
            str(travel_of({}, piston=at(2), border=(0.5, 0.5, 5.0))),
            "the piston at (2, 0, 0) cannot push minecraft:air at (3, 0, 0): it is "
            "outside the world border")

    def test_a_blocked_travel_is_the_blocked_of_its_four_fields(self):
        found = travel_of({at(1): STONE, at(2): OBSIDIAN})
        made = motion.Blocked(*found)
        self.assertEqual(found, made)
        self.assertEqual(hash(found), hash(made))
        self.assertIsInstance(found, motion.Blocked)
        self.assertEqual(repr(found), repr(made))
        self.assertTrue(repr(found).startswith("Blocked(piston=(0, 0, 0), reason="))
        piston, reason, cell, block = found
        self.assertEqual((piston, reason, cell, block.name), (O, "blocked", at(2), OBSIDIAN))
        # Made by hand, it says what the block alone says.
        self.assertEqual(str(made), str(found))
        self.assertIn("outside the world's heights or its border",
                      str(motion.Blocked(O, "start", at(1), state(STONE))))
        # A block that cannot be pushed wherever it stands says so by hand
        # in the resolver's own words, for both reasons: obsidian, a chest,
        # bedrock, an extended piston, and a torch only at the start.
        for block, reason, why in (
                (OBSIDIAN, "blocked", "it is IMMOVEABLE"),
                (OBSIDIAN, "start", "it is IMMOVEABLE"),
                (CHEST, "blocked", "it holds a block entity"),
                ("minecraft:bedrock", "start", "nothing breaks it"),
                (PISTON_OUT, "blocked", "an extended piston does not move"),
                (TORCH, "start", "it pops only where a line ends")):
            with self.subTest(block=block, reason=reason):
                made = motion.Blocked(O, reason, at(2), state(block))
                self.assertTrue(str(made).endswith(": " + why), str(made))
                self.assertEqual(str(made), redstone._blocked_words(
                    view_of({at(2): block}), O, "east", True, reason, at(2)))
        # One the block alone lets move was stopped by the world, which a
        # Blocked made by hand cannot say: a torch at the end of a line pops.
        self.assertIn("outside the world's heights or its border",
                      str(motion.Blocked(O, "blocked", at(2), state(TORCH))))
        self.assertIn("nothing read at (1, 0, 0)",
                      str(motion.Blocked(O, "start", at(1), None)))
        # The limit and the piston itself read no block: by hand, the same.
        found = travel_of(line(13))
        self.assertEqual(str(motion.Blocked(*found)), str(found))
        self.assertEqual(str(motion.Blocked(O, "blocked", O, None)),
                         "the line the piston at (0, 0, 0) pushes meets the piston "
                         "itself")

    def test_a_piston_asked_to_go_where_it_is_is_blocked(self):
        out = view_of({O: PISTON_OUT, at(1): PLAIN_ARM})
        found = motion.resolve(out, O, extending=True)
        self.assertEqual(found, motion.Blocked(O, "extended", O, state(PISTON_OUT)))
        self.assertEqual(str(found), "the piston at (0, 0, 0) is extended already: "
                                     "there is nothing to extend")
        found = motion.resolve(view_of({O: PISTON}), O, extending=False)
        self.assertEqual(found, motion.Blocked(O, "retracted", O, state(PISTON)))
        self.assertEqual(str(found), "the piston at (0, 0, 0) is retracted already: "
                                     "there is nothing to retract")

    def test_no_piston_there_is_refused(self):
        with self.assertRaises(NBTError) as caught:
            motion.resolve(view_of({O: STONE}), O, extending=True)
        self.assertEqual(str(caught.exception),
                         "(0, 0, 0) holds minecraft:stone, not a piston: a travel is "
                         "asked of a piston's own cell")
        with self.assertRaises(NBTError):
            motion.resolve(view_of({O: motion.ARM}), O, extending=False)

    def test_what_it_is_given_is_checked(self):
        view = view_of({O: PISTON})
        with self.assertRaises(NBTError) as caught:
            motion.resolve(view, O, extending=1)
        self.assertEqual(str(caught.exception), "extending=1: say True or False")
        with self.assertRaises(NBTError):
            motion.resolve(view, (0, 0), extending=True)

    def test_a_cell_not_read_is_unknown(self):
        found = motion.resolve(view_of({}, elsewhere=None), O, extending=True)
        self.assertIsInstance(found, Unknown)
        self.assertEqual((found.low, found.high, found.cells), (0, 1, (O,)))
        view = view_of({O: STICKY_OUT}, elsewhere=None)
        found = motion.resolve(view, O, extending=False)
        self.assertEqual(found.cells, (at(1),))
        view = view_of({O: STICKY_OUT, at(1): ARM_EAST}, elsewhere=None)
        self.assertEqual(motion.resolve(view, O, extending=False).cells, (at(2),))

    def test_a_plain_pistons_return_moves_nothing_and_takes_its_arm(self):
        """``triggerEvent`` 519-530: a piston that is not sticky removes
        what stands before it and pulls nothing, whatever stands two before
        it."""
        for arm in (PLAIN_ARM, AIR):
            with self.subTest(arm=arm):
                found = travel_of({at(1): arm, at(2): STONE}, extending=False,
                                  piston_state=PISTON_OUT)
                self.assertEqual(found, motion.PushSet(O, "east", False, (), (), False))
                self.assertEqual(found.unpulled, "")

    def test_the_sticky_returns_six_pull_rows(self):
        """Each asked two before an extended sticky piston (run, 26.3):
        glazed terracotta 0, a torch 0, a retracted piston 1, an extended
        one 0, a chest 0, obsidian 0. The pull test is ``isPushable`` toward
        the piston with the piston's own facing (439-455)."""
        rows = (
            (GLAZED, "it is pushed only the way a line runs, never dragged or pulled"),
            (TORCH, "it pops only where a line ends"),
            ("minecraft:piston[extended=true,facing=up]",
             "an extended piston does not move"),
            (CHEST, "it holds a block entity"),
            (OBSIDIAN, "it is IMMOVEABLE"),
        )
        for ahead, why in rows:
            with self.subTest(ahead=ahead):
                found = pulled(ahead)
                self.assertEqual((found.to_push, found.to_destroy, found.sticky),
                                 ((), (), True))
                self.assertEqual(found.unpulled,
                                 f"{state(ahead)} at (2, 0, 0) is not pulled: {why}")
        found = pulled("minecraft:piston[extended=false,facing=up]")
        self.assertEqual(found, motion.PushSet(O, "east", False, (at(2),), (), True))

    def test_the_arm_is_read_as_air(self):
        """The two retracting vectors of the raw resolver with the arm
        cleared (run, 26.3), asked through ``resolve`` with the arm in
        place: ``moveBlocks`` 0-42 clears it before it asks."""
        found = travel_of({at(1): ARM_EAST, at(2): SLIME, at(2, 1): STONE,
                           at(3): STONE}, extending=False, piston_state=STICKY_OUT)
        self.assertEqual(found.to_push, cells_of("3,0,0;2,0,0;2,1,0"))
        found = travel_of({at(1): ARM_EAST, at(2): STONE, at(3): STONE},
                          extending=False, piston_state=STICKY_OUT)
        self.assertEqual(found.to_push, cells_of("2,0,0"))
        self.assertEqual(found.unpulled, "")

    def test_the_pull_has_four_outcomes(self):
        """``triggerEvent`` 427-527 (javap, 26.3): nothing two before it; a
        block that is not pulled; a pull that resolves; and a block that
        passes the pull test whose structure does not resolve, where the arm
        goes and nothing comes (``moveBlocks``' false, dropped at
        491-500)."""
        nothing = pulled(AIR)
        self.assertEqual((nothing.to_push, nothing.unpulled),
                         ((), "nothing stands two before it"))
        unpulled = pulled(GLAZED)
        self.assertEqual(unpulled.to_push, ())
        self.assertIn("is not pulled", unpulled.unpulled)
        pulls = pulled(STONE)
        self.assertEqual((pulls.to_push, pulls.unpulled), ((at(2),), ""))
        # Thirteen slime-joined blocks: the pull test passes and the
        # structure passes the count.
        cells = {at(1): ARM_EAST, **line(13, SLIME, start=2)}
        found = travel_of(cells, extending=False, piston_state=STICKY_OUT)
        self.assertEqual((found.to_push, found.to_destroy, found.sticky), ((), (), True))
        self.assertEqual(found.unpulled,
                         "the pull does not resolve: the piston at (0, 0, 0) would "
                         "move more than 12 blocks: the count passes 12 at (14, 0, 0)")

    def test_part_sticky_pull_blocked_goes_out_alone_and_comes_back_with_nothing(self):
        """``part_sticky_pull_blocked``: the extension pushes the
        slime alone, the obsidian stuck to it and left; the return finds the
        slime pullable, and its structure fails where the stone the slime
        drags meets the obsidian. Its twin, with no obsidian, pulls both
        back."""
        view = view_of({O: STICKY_IN, **PULL_BLOCKED})
        out = motion.resolve(view, O, extending=True)
        self.assertEqual(out, motion.PushSet(O, "east", True, (at(1),), (), True))
        view = view.with_cells(motion.apply(view, out))
        back = motion.resolve(view, O, extending=False)
        self.assertEqual((back.to_push, back.to_destroy), ((), ()))
        self.assertEqual(back.unpulled,
                         "the pull does not resolve: the line the piston at (0, 0, 0) "
                         "pushes meets minecraft:obsidian at (1, 1, 0): it is "
                         "IMMOVEABLE")
        after = view.with_cells(motion.apply(view, back))
        self.assertEqual(after.state(at(2)).name, SLIME)
        self.assertEqual(after.state(at(2, 1)).name, STONE)
        self.assertEqual(after.state(at(1)).name, AIR)
        twin = {O: STICKY_IN, at(1): SLIME, at(2, 1): STONE}
        replayed = motion.replay(view_of(twin), ((O, True), (O, False)))
        self.assertEqual(replayed[1].result.to_push, (at(2), at(2, 1)))
        self.assertEqual(replayed[1].view.state(at(1)).name, SLIME)
        self.assertEqual(replayed[1].view.state(at(1, 1)).name, STONE)
        self.assertEqual(replayed[1].view.state(at(2)).name, AIR)

    def test_a_travel_in_progress_or_a_headless_return_is_unknown(self):
        found = travel_of({at(1): MOVING_EAST}, extending=False,
                          piston_state=STICKY_OUT)
        self.assertIsInstance(found, Unknown)
        self.assertEqual(found.reason, "a moving piston at (1, 0, 0): a travel in "
                                       "progress, which nothing here follows")
        self.assertEqual((found.low, found.high, found.cells), (0, 1, (at(1),)))
        found = pulled(MOVING_EAST)
        self.assertEqual(found.reason, "a moving piston at (2, 0, 0): a travel in "
                                       "progress, which nothing here follows")
        found = travel_of({at(1): STONE}, extending=False, piston_state=PISTON_OUT)
        self.assertEqual(found.reason,
                         "the piston at (0, 0, 0) is extended with minecraft:stone "
                         "before it at (1, 0, 0), not its arm: what its return leaves "
                         "there is not ported")
        # A plain piston's return never reads two before it.
        found = travel_of({at(1): PLAIN_ARM, at(2): MOVING_EAST}, extending=False,
                          piston_state=PISTON_OUT)
        self.assertIsInstance(found, motion.PushSet)

    def test_the_words_are_the_jam_notes_own(self):
        """One home a rule: a resolved :class:`motion.Blocked`
        says ``redstone._blocked_words`` over the view the resolver was
        asked over, the words a jammed piston's note says; a pull that does
        not resolve says them over the view with the arm read as air; and a
        block not pulled is ``redstone._unpushable_why``'s. ``motion``
        keeps no copy of either."""
        up = "minecraft:piston[extended=false,facing=up]"
        cases = (
            ({at(1): CHEST}, O, PISTON, "east", {}),
            ({at(1): STONE, at(2): OBSIDIAN}, O, PISTON, "east", {}),
            ({at(1): SLIME, at(1, 1): SLIME, at(0, 1): SLIME, at(-1, 1): SLIME,
              at(-1): STONE}, O, PISTON, "east", {}),
            (line(13), O, PISTON, "east", {}),
            ({at(0, 319): STONE}, at(0, 318), up, "up", {"y_range": WORLD}),
            ({}, at(2), PISTON, "east", {"border": (0.5, 0.5, 5.0)}),
        )
        for cells, piston, piston_state, facing, kwargs in cases:
            with self.subTest(cells=sorted(cells), piston=piston):
                view = view_of({piston: piston_state, **cells}, **kwargs)
                found = motion.resolve(view, piston, extending=True)
                self.assertIsInstance(found, motion.Blocked)
                self.assertEqual(str(found), redstone._blocked_words(
                    view, piston, facing, True, found.reason, found.at))
        view = view_of({O: STICKY_IN, **PULL_BLOCKED})
        view = view.with_cells(motion.apply(view, motion.resolve(view, O,
                                                                 extending=True)))
        back = motion.resolve(view, O, extending=False)
        cleared = view.with_cells({at(1): AIR})
        self.assertEqual(back.unpulled, "the pull does not resolve: " +
                         redstone._blocked_words(cleared, O, "east", False,
                                                 "blocked", at(1, 1)))
        view = view_of({O: STICKY_OUT, at(1): ARM_EAST, at(2): GLAZED})
        self.assertEqual(motion.resolve(view, O, extending=False).unpulled,
                         f"{state(GLAZED)} at (2, 0, 0) is not pulled: " +
                         redstone._unpushable_why(view, at(2), state(GLAZED), "west",
                                                  False, "east"))
        self.assertFalse(hasattr(motion, "_why_not"))
        with open(MOTION_PY, encoding="utf-8") as handle:
            source = handle.read()
        self.assertNotIn("def _unpushable_why", source)
        self.assertNotIn("def _blocked_words", source)
        # Nor any of the reasons ``isPushable`` gives, which a Blocked made
        # by hand asks of the block alone through the same two.
        self.assertFalse(hasattr(motion, "_intrinsic_why"))
        for why in ("an extended piston does not move", "nothing breaks it",
                    "it is IMMOVEABLE", "it pops only where a line ends",
                    "it holds a block entity\"", "never dragged or pulled"):
            self.assertNotIn(why, source)


    def test_a_dropped_sticky_return_takes_its_arm_and_pulls_nothing(self):
        """``checkIfExtend``'s event 2 (97-201) and ``triggerEvent``
        360-420 (javap, 26.3): a sticky piston whose power ends while what
        it pushed is still moving ends that block's travel where it is and
        pulls nothing. The same pose without ``dropping`` pulls."""
        cells = {O: STICKY_OUT, at(1): ARM_EAST, at(2): STONE}
        view = view_of(cells)
        self.assertEqual(motion.resolve(view, O, extending=False),
                         motion.PushSet(O, "east", False, (at(2),), (), True))
        found = motion.resolve(view, O, extending=False, dropping=True)
        self.assertEqual((found.piston, found.facing, found.extending, found.to_push,
                          found.to_destroy, found.sticky),
                         (O, "east", False, (), (), True))
        self.assertTrue(found.unpulled.startswith(
            "left where its extension put it: a dropped return"), found.unpulled)
        self.assertEqual(found.swept(), (at(1),))
        after = view.with_cells(motion.apply(view, found))
        self.assertEqual((after.state(O), after.state(at(1)).name,
                          after.state(at(2)).name), (state(STICKY_IN), AIR, STONE))
        # Whatever stands two before it is not read: obsidian, a moving
        # piston, air, a cell not read.
        for ahead in (OBSIDIAN, MOVING_EAST, AIR):
            with self.subTest(ahead=ahead):
                dropped = motion.resolve(view_of({O: STICKY_OUT, at(1): ARM_EAST,
                                                  at(2): ahead}), O,
                                         extending=False, dropping=True)
                self.assertEqual(dropped.to_push, ())
                self.assertTrue(dropped.unpulled.startswith("left where"))
        view = view_of({O: STICKY_OUT, at(1): ARM_EAST}, elsewhere=None)
        self.assertIsInstance(motion.resolve(view, O, extending=False), Unknown)
        self.assertTrue(motion.resolve(view, O, extending=False, dropping=True)
                        .unpulled.startswith("left where"))

    def test_a_dropped_return_is_otherwise_a_return(self):
        """A plain piston's dropped return is its ordinary return; a
        retracted piston is retracted already; the arm is read as before."""
        for arm in (PLAIN_ARM, AIR):
            with self.subTest(arm=arm):
                cells = {O: PISTON_OUT, at(1): arm, at(2): STONE}
                self.assertEqual(
                    motion.resolve(view_of(cells), O, extending=False, dropping=True),
                    motion.resolve(view_of(cells), O, extending=False))
        found = travel_of({}, extending=False, piston_state=STICKY_IN)
        self.assertEqual(motion.resolve(view_of({O: STICKY_IN}), O, extending=False,
                                        dropping=True), found)
        self.assertEqual(found.reason, "retracted")
        view = view_of({O: STICKY_OUT, at(1): MOVING_EAST})
        self.assertIsInstance(motion.resolve(view, O, extending=False, dropping=True),
                              Unknown)

    def test_only_a_return_drops(self):
        view = view_of({O: STICKY_IN})
        with self.assertRaises(NBTError):
            motion.resolve(view, O, extending=True, dropping=True)
        for dropping in (1, "yes", None):
            with self.subTest(dropping=dropping):
                with self.assertRaises(NBTError):
                    motion.resolve(view, O, extending=False, dropping=dropping)


class PushSetTests(unittest.TestCase):
    """What a push set says of its cells, each worked out by hand from
    ``moveBlocks`` (javap, 26.3)."""

    def bridge(self):
        """``RetractableBridge(span=1)``'s shape: a sticky piston at ``p``
        facing up under a deck block at ``p + 1``."""
        p = at(0, 64)
        return p, view_of({p: "minecraft:sticky_piston[extended=false,facing=up]",
                           at(0, 65): "minecraft:smooth_stone"})

    def test_the_bridge(self):
        p, view = self.bridge()
        out = motion.resolve(view, p, extending=True)
        self.assertEqual((out.direction, out.arm), ("up", at(0, 65)))
        self.assertEqual(out.moved(), ((at(0, 65), at(0, 66)),))
        self.assertEqual(out.swept(), (at(0, 65), at(0, 66)))
        self.assertEqual(out.vacated(), ())
        view = view.with_cells(motion.apply(view, out))
        back = motion.resolve(view, p, extending=False)
        self.assertEqual((back.direction, back.arm), ("down", at(0, 65)))
        self.assertEqual(back.moved(), ((at(0, 66), at(0, 65)),))
        self.assertEqual(back.swept(), (at(0, 65), at(0, 66)))
        self.assertEqual(back.vacated(), (at(0, 66),))

    def test_the_u(self):
        found = travel_of(U_SHAPE)
        self.assertEqual(found.moved(), tuple((cell, (cell[0] + 1, cell[1], cell[2]))
                                              for cell in found.to_push))
        self.assertEqual(found.swept(), cells_of(
            "1,0,0;1,1,-1;1,1,0;2,0,0;2,1,-1;2,1,0;3,0,-1;3,0,0;3,1,-1;3,1,0;"
            "4,0,-1;4,0,0;4,1,-1;4,1,0"))
        self.assertEqual(found.vacated(), cells_of("1,1,-1;1,1,0;3,0,-1"))

    def test_a_pop(self):
        found = travel_of({at(1): STONE, at(2): TORCH})
        self.assertEqual((found.to_push, found.to_destroy), ((at(1),), (at(2),)))
        self.assertEqual(found.moved(), ((at(1), at(2)),))
        self.assertEqual(found.swept(), (at(1), at(2)))
        self.assertEqual(found.vacated(), ())
        alone = travel_of({at(1): TORCH})
        self.assertEqual((alone.swept(), alone.vacated()), ((at(1),), ()))

    def test_a_return_that_pulls_nothing_sweeps_its_arm(self):
        found = pulled(AIR)
        self.assertEqual((found.direction, found.arm), ("west", at(1)))
        self.assertEqual((found.moved(), found.swept(), found.vacated()),
                         ((), (at(1),), (at(1),)))


class ApplyTests(unittest.TestCase):
    """``apply``: the cells ``moveBlocks`` (javap, 26.3, 67-923) and its
    moving pistons leave."""

    def applied(self, cells, *, piston_state=PISTON, extending=True):
        view = view_of({O: piston_state, **cells})
        return view, motion.apply(view, motion.resolve(view, O, extending=extending))

    def test_an_extension_sets_the_base_and_its_arm(self):
        _, out = self.applied({})
        self.assertEqual(out, {O: state(PISTON_OUT), at(1): state(PLAIN_ARM)})
        _, out = self.applied({}, piston_state=STICKY_IN)
        self.assertEqual(out[O], state(STICKY_OUT))
        self.assertEqual(str(out[at(1)]),
                         "minecraft:piston_head[facing=east,short=false,type=sticky]")

    def test_each_block_moves_one_on_and_the_vacated_cells_are_air(self):
        view, out = self.applied(U_SHAPE)
        found = motion.resolve(view, O, extending=True)
        for start, end in found.moved():
            self.assertEqual(out[end], view.state(start))
        for cell in found.vacated():
            self.assertEqual(out[cell].name, AIR)
        self.assertEqual(sorted(out), sorted({*found.swept(), O}))

    def test_a_popped_cell_takes_the_block_that_lands_in_it(self):
        _, out = self.applied({at(1): STONE, at(2): TORCH})
        self.assertEqual(out[at(2)].name, STONE)
        self.assertEqual(out[at(1)], state(PLAIN_ARM))

    def test_a_popped_cell_no_block_lands_in_is_air(self):
        view = view_of({O: PISTON, at(5): TORCH})
        pushset = motion.PushSet(O, "east", True, (), (at(5),), False)
        self.assertEqual(motion.apply(view, pushset)[at(5)].name, AIR)

    def test_a_carried_block_is_set_down_dry(self):
        """``PistonMovingBlockEntity.tick`` 123-166 sets ``waterlogged``
        false where the block has it."""
        slab = "minecraft:oak_slab[type=bottom,waterlogged=true]"
        _, out = self.applied({at(1): STONE, at(2): slab})
        self.assertEqual(out[at(3)],
                         state("minecraft:oak_slab[type=bottom,waterlogged=false]"))
        self.assertEqual(out[at(2)].name, STONE)

    def test_a_return_leaves_its_arm_cell_air_or_the_pulled_block(self):
        _, out = self.applied({at(1): PLAIN_ARM, at(2): STONE},
                              piston_state=PISTON_OUT, extending=False)
        self.assertEqual(out, {O: state(PISTON), at(1): state(AIR)})
        _, out = self.applied({at(1): ARM_EAST, at(2): STONE},
                              piston_state=STICKY_OUT, extending=False)
        self.assertEqual(out, {O: state(STICKY_IN), at(1): state(STONE),
                               at(2): state(AIR)})

    def test_its_cells_are_sorted(self):
        _, out = self.applied(U_SHAPE)
        self.assertEqual(list(out), sorted(out))

    def test_a_push_set_of_another_view_is_refused(self):
        view = view_of({O: PISTON, at(1): STONE})
        pushset = motion.resolve(view, O, extending=True)
        moved = view.with_cells(motion.apply(view, pushset))
        with self.assertRaises(NBTError) as caught:
            motion.apply(moved, pushset)
        self.assertIn("not the piston this travel was resolved for", str(caught.exception))
        for other in ({O: STICKY_IN, at(1): STONE},
                      {O: "minecraft:piston[extended=false,facing=west]", at(1): STONE},
                      {O: STONE, at(1): STONE}):
            with self.subTest(other=other):
                with self.assertRaises(NBTError):
                    motion.apply(view_of(other), pushset)
        with self.assertRaises(NBTError) as caught:
            motion.apply(view_of({O: PISTON}), pushset)
        self.assertIn("(1, 0, 0) holds minecraft:air, not a block the travel",
                      str(caught.exception))
        with self.assertRaises(NBTError):
            motion.apply(view, tuple(pushset))


def _grid(seed: int, facing: str, piston_state: str) -> dict:
    """A grid drawn by ``noise.cell_hash``: the piston at the origin and,
    round it, mostly air with stone, slime, honey, obsidian, a torch,
    glazed terracotta, a chest and a retracted piston."""
    from heaton_voxel.craft.noise import cell_hash
    blocks = _GRID_BLOCKS
    cells = {}
    for x in range(-3, 5):
        for y in range(-3, 4):
            for z in range(-3, 4):
                roll = cell_hash(x, y, z, seed)
                if roll % 100 < 55:
                    continue
                cells[(x, y, z)] = blocks[(roll >> 8) % len(blocks)]
    turns = {"east": lambda x, y, z: (x, y, z), "west": lambda x, y, z: (-x, y, -z),
             "south": lambda x, y, z: (-z, y, x), "north": lambda x, y, z: (z, y, -x),
             "up": lambda x, y, z: (-y, x, z), "down": lambda x, y, z: (y, -x, z)}
    laid = {turns[facing](*cell): block for cell, block in sorted(cells.items())}
    laid[O] = BlockState.parse(piston_state)
    return laid


#: The blocks :func:`_grid` draws from, parsed once: a grid lays these
#: states, so a view of it reads no text again.
_GRID_BLOCKS = tuple(BlockState.parse(text) for text in (
    STONE, STONE, SLIME, SLIME, HONEY, OBSIDIAN, TORCH, GLAZED, CHEST,
    "minecraft:piston[extended=false,facing=north]"))


class ConservationTests(unittest.TestCase):
    """Over 400 grids drawn by ``noise.cell_hash`` and 100 U shapes, in
    six facings, what ``moveBlocks`` makes true of any answer (javap,
    26.3), none of it the port's: no cell listed twice, at most 12, the
    piston never listed, every listed block not air, every popped block
    ``POPPED``; ``apply`` writes exactly the swept cells and the piston,
    and carries what it took; and the plan laid in reversed order answers
    the same."""

    def hold(self, cells, facing):
        view = view_of(cells)
        raw = motion.structure(view, O, facing, extending=True)
        self.assertEqual(len(set(raw.to_push)), len(raw.to_push))
        self.assertEqual(len(set(raw.to_destroy)), len(raw.to_destroy))
        self.assertLessEqual(len(raw.to_push), MAX_PUSH_DEPTH)
        self.assertNotIn(O, raw.to_push + raw.to_destroy)
        for cell in raw.to_push:
            self.assertNotEqual(view.state(cell).name, AIR)
        for cell in raw.to_destroy:
            self.assertEqual(mechanics(*_split(str(view.state(cell)))).push, "POPPED")
        reversed_view = view_of(dict(reversed(list(cells.items()))))
        replayed = motion.replay(view, ((O, True), (O, False)))
        again = motion.replay(reversed_view, ((O, True), (O, False)))
        self.assertEqual([done.result for done in replayed],
                         [done.result for done in again])
        self.assertEqual([done.cells for done in replayed], [done.cells for done in again])
        before = view
        for done in replayed:
            result = done.result
            if isinstance(result, motion.PushSet):
                self.assertEqual(sorted(done.cells), sorted({*result.swept(), O}))
                taken = sorted(before.state(cell).name for cell in result.to_push)
                landed = sorted(done.view.state(end).name for _, end in result.moved())
                self.assertEqual(taken, landed)
                for cell in result.to_push + result.to_destroy:
                    self.assertNotEqual(before.state(cell).name, AIR)
            before = done.view
        return replayed

    def test_drawn_grids(self):
        moved = blocked = 0
        for seed in range(400):
            facing = redstone.SIDES[seed % 6]
            kind = "sticky_piston" if seed % 2 else "piston"
            piston = f"minecraft:{kind}[extended=false,facing={facing}]"
            with self.subTest(seed=seed, facing=facing):
                first = self.hold(_grid(seed, facing, piston), facing)[0].result
                moved += isinstance(first, motion.PushSet) and len(first.to_push) > 1
                blocked += isinstance(first, motion.Blocked)
        # The draw reaches both outcomes often.
        self.assertGreater(moved, 40)
        self.assertGreater(blocked, 40)

    def test_u_shapes(self):
        from heaton_voxel.craft.noise import cell_hash
        turns = {"east": lambda x, y, z: (x, y, z), "west": lambda x, y, z: (-x, y, -z),
                 "south": lambda x, y, z: (-z, y, x), "north": lambda x, y, z: (z, y, -x),
                 "up": lambda x, y, z: (-y, x, z), "down": lambda x, y, z: (y, -x, z)}
        keys = sorted(U_SHAPE)
        for k in range(100):
            facing = redstone.SIDES[k % 6]
            hand = (1, -1)[(k // 6) % 2]
            shape = dict(U_SHAPE)
            dropped = cell_hash(k, 0, 0, 7) % (len(keys) + 2)
            if dropped < len(keys):
                del shape[keys[dropped]]
            laid = {turns[facing](x, y, hand * z): block
                    for (x, y, z), block in sorted(shape.items())}
            laid[O] = f"minecraft:sticky_piston[extended=false,facing={facing}]"
            with self.subTest(k=k, facing=facing, hand=hand):
                self.hold(laid, facing)


class ReplayTests(unittest.TestCase):
    """``replay``: each travel over the view the last one left."""

    def test_a_sticky_pistons_extension_and_return_leave_the_view_as_it_was(self):
        cells = {O: STICKY_IN, at(1): STONE, at(1, 1): STONE}
        view = view_of(cells)
        replayed = motion.replay(view, ((O, True), (O, False)))
        self.assertEqual([type(done.result) for done in replayed],
                         [motion.PushSet, motion.PushSet])
        for cell in (*cells, at(2), at(2, 1)):
            self.assertEqual(replayed[-1].view.state(cell), view.state(cell), cell)

    def test_a_plain_pistons_leave_the_block_one_on(self):
        replayed = motion.replay(view_of({O: PISTON, at(1): STONE}),
                                 (motion.Travel(O, True), motion.Travel(O, False)))
        last = replayed[-1].view
        self.assertEqual((last.state(O), last.state(at(1)).name, last.state(at(2)).name),
                         (state(PISTON), AIR, STONE))
        self.assertEqual(replayed[0].travel, motion.Travel(O, True))

    def test_each_travel_reads_the_last_ones_view(self):
        replayed = motion.replay(view_of({O: PISTON}), ((O, True), (O, True), (O, False)))
        self.assertIsInstance(replayed[0].result, motion.PushSet)
        self.assertEqual(replayed[1].result.reason, "extended")
        self.assertIsInstance(replayed[2].result, motion.PushSet)
        self.assertEqual(replayed[2].view.state(O), state(PISTON))

    def test_a_blocked_travel_changes_nothing_and_the_next_still_goes(self):
        view = view_of({O: PISTON, at(1): STONE})
        replayed = motion.replay(view, ((O, False), (O, True)))
        self.assertEqual(replayed[0].result.reason, "retracted")
        self.assertEqual(replayed[0].cells, {})
        self.assertIs(replayed[0].view, view)
        self.assertEqual(replayed[1].result.to_push, (at(1),))
        self.assertEqual(replayed[1].cells, motion.apply(view, replayed[1].result))

    def test_an_unknown_names_itself_in_every_later_travel(self):
        view = view_of({O: STICKY_OUT, at(1): MOVING_EAST})
        replayed = motion.replay(view, ((O, False), (O, True), (O, False)))
        first = replayed[0].result
        self.assertIsInstance(first, Unknown)
        for done in replayed[1:]:
            self.assertIsInstance(done.result, Unknown)
            self.assertEqual(done.result.reason,
                             "follows the travel of the piston at (0, 0, 0), which could "
                             "not be judged: a moving piston at (1, 0, 0): a travel in "
                             "progress, which nothing here follows")
            self.assertEqual(done.result.cells, (O, at(1)))
            self.assertEqual((done.cells, done.view), ({}, view))

    def test_what_is_no_sequence_of_travels_is_refused(self):
        view = view_of({O: PISTON})
        for travels in ("ab", {(O, True)}, 5, [(O,)], [(O, "yes")], [("a", True)],
                        [O]):
            with self.subTest(travels=travels):
                with self.assertRaises(NBTError):
                    motion.replay(view, travels)
        self.assertEqual(motion.replay(view, ()), [])
        self.assertEqual(len(motion.replay(view, iter([(O, True)]))), 1)


    def test_a_travel_has_a_third_field_that_defaults_to_no_drop(self):
        self.assertEqual(motion.Travel._fields, ("piston", "extending", "dropping"))
        self.assertEqual(motion.Travel(O, True), (O, True, False))

    def test_a_triple_or_a_travel_drops_and_a_pair_reads_as_before(self):
        cells = {O: STICKY_IN, at(1): STONE}
        view = view_of(cells)
        pairs = motion.replay(view, ((O, True), (O, False)))
        self.assertEqual(pairs[1].travel, motion.Travel(O, False, False))
        self.assertEqual(pairs[1].result.to_push, (at(2),))
        for travels in (((O, True), (O, False, True)),
                        (motion.Travel(O, True), motion.Travel(O, False, True))):
            with self.subTest(travels=travels):
                done = motion.replay(view, travels)
                self.assertEqual(done[1].travel, motion.Travel(O, False, True))
                self.assertEqual(done[1].result.to_push, ())
                self.assertEqual(done[1].view.state(at(2)).name, STONE)
                self.assertEqual(done[1].view.state(O), state(STICKY_IN))
        self.assertEqual(motion.check(view, ((O, True), (O, False, True)),
                                      claimed={at(1), at(2)}), [])

    def test_an_extension_that_drops_and_a_fourth_field_are_refused(self):
        view = view_of({O: STICKY_IN})
        for travels in ([(O, True, True)], [motion.Travel(O, True, True)],
                        [(O, False, "yes")], [(O, False, False, False)]):
            with self.subTest(travels=travels):
                with self.assertRaises(NBTError):
                    motion.replay(view, travels)


class VolumeTests(unittest.TestCase):
    """``working_volume``: every cell the travels write but the pistons'."""

    def test_the_bridge_sweeps_its_two_cells(self):
        p = at(0, 64)
        view = view_of({p: "minecraft:sticky_piston[extended=false,facing=up]",
                        at(0, 65): "minecraft:smooth_stone"})
        self.assertEqual(motion.working_volume(view, ((p, True), (p, False))),
                         frozenset({at(0, 65), at(0, 66)}))

    def test_a_blocked_travel_adds_none(self):
        view = view_of({O: PISTON, at(1): OBSIDIAN})
        self.assertEqual(motion.working_volume(view, ((O, True), (O, False))),
                         frozenset())
        view = view_of({O: PISTON, at(1): STONE})
        self.assertEqual(motion.working_volume(view, ((O, False), (O, True))),
                         frozenset({at(1), at(2)}))

    def test_an_unknown_is_refused_with_its_faults(self):
        from heaton_voxel.craft.errors import Refused
        view = view_of({O: STICKY_OUT, at(1): MOVING_EAST})
        with self.assertRaises(Refused) as caught:
            motion.working_volume(view, ((O, False), (O, True)))
        self.assertEqual(str(caught.exception),
                         "2 of these travels cannot be judged, first: a moving piston "
                         "at (1, 0, 0): a travel in progress, which nothing here follows")
        self.assertEqual(len(caught.exception.faults), 2)
        self.assertTrue(caught.exception.faults[1].startswith("follows the travel"))


class CheckTests(unittest.TestCase):
    """``check``: the model's faults of the travels, in travel order and
    then cell order, each in ``motion.py``'s words."""

    def test_each_kind_in_its_words(self):
        view = view_of({O: PISTON, at(1): STONE, at(2): OBSIDIAN})
        self.assertEqual(motion.check(view, ((O, True),), claimed=()), [
            motion.MotionFault(0, "blocked", at(2),
                               "the line the piston at (0, 0, 0) pushes meets "
                               "minecraft:obsidian at (2, 0, 0): it is IMMOVEABLE")])
        found = motion.check(view_of({O: PISTON, **line(13)}), ((O, True),), claimed=())
        self.assertEqual([(f.kind, f.cell) for f in found], [("blocked", at(13))])
        self.assertIn("would move more than 12 blocks", found[0].words)
        view = view_of({O: STICKY_OUT, at(1): MOVING_EAST})
        self.assertEqual(motion.check(view, ((O, False),), claimed=()), [
            motion.MotionFault(0, "unjudged", O,
                               "a moving piston at (1, 0, 0): a travel in progress, "
                               "which nothing here follows")])
        view = view_of({O: PISTON, at(1): STONE, at(2): TORCH})
        found = motion.check(view, ((O, True),), claimed=(at(1),))
        self.assertEqual(found, [
            motion.MotionFault(0, "unclaimed", at(2),
                               "the piston at (0, 0, 0) pushes into (2, 0, 0), which "
                               "the rule does not claim"),
            motion.MotionFault(0, "pops", at(2),
                               "the piston at (0, 0, 0) would pop minecraft:torch at "
                               "(2, 0, 0), which the rule does not say its strokes pop")])
        self.assertEqual(str(found[0]), found[0].words)

    def test_the_order_is_travel_then_cell(self):
        view = view_of({O: PISTON, at(1): STONE, at(2): STONE})
        found = motion.check(view, ((O, True), (O, False), (O, False), (O, True)),
                             claimed=())
        self.assertEqual([(f.travel, f.kind, f.cell) for f in found], [
            (0, "unclaimed", at(1)), (0, "unclaimed", at(2)), (0, "unclaimed", at(3)),
            (1, "unclaimed", at(1)),
            (2, "blocked", O),
            (3, "unclaimed", at(1))])
        # Within a travel, cell order, whichever kind found it first: facing
        # west, the popped torch at -3 comes before the unclaimed -2 and -1.
        west = "minecraft:piston[extended=false,facing=west]"
        view = view_of({O: west, at(-1): STONE, at(-2): STONE, at(-3): TORCH})
        found = motion.check(view, ((O, True),), claimed=(at(-3),))
        self.assertEqual([(f.cell, f.kind) for f in found], [
            (at(-3), "pops"), (at(-2), "unclaimed"), (at(-1), "unclaimed")])

    def test_a_claimed_sweep_and_a_declared_pop_are_silent(self):
        view = view_of({O: PISTON, at(1): STONE, at(2): TORCH})
        self.assertEqual(motion.check(view, ((O, True), (O, False)),
                                      claimed={at(1), at(2)}, pops=[at(2)]), [])

    def test_what_is_no_collection_of_cells_is_refused(self):
        view = view_of({O: PISTON})
        with self.assertRaises(NBTError):
            motion.check(view, ((O, True),), claimed="cells")
        with self.assertRaises(NBTError):
            motion.check(view, ((O, True),), claimed=(), pops=[(1, 2)])


LEVER_SOUTH = "minecraft:lever[face=wall,facing=south,powered=false]"
LEVER_NORTH = "minecraft:lever[face=wall,facing=north,powered=false]"
LEVER_EAST = "minecraft:lever[face=wall,facing=east,powered=false]"
LEVER_WEST = "minecraft:lever[face=wall,facing=west,powered=false]"
COBBLE = "minecraft:cobblestone"


def _engine(k, sticky=SLIME, *, plain=False):
    """The level engine of the flying machine (DESIGN 4.1, core set group
    4), its trailing slime at ``x = k + 1``: as the game left it docked at
    every offset in ``proto/fly.py``'s runs (2026-12-01)."""
    lead = "minecraft:piston" if plain else "minecraft:sticky_piston"
    return {at(k + 1, 1, 0): sticky, at(k + 2, 1, 0): sticky,
            at(k + 1, 1, 1): "minecraft:observer[facing=west,powered=false]",
            at(k + 2, 1, 1): "minecraft:sticky_piston[extended=false,facing=east]",
            at(k + 3, 1, 0): f"{lead}[extended=false,facing=west]",
            at(k + 4, 1, 0): "minecraft:observer[facing=east,powered=false]",
            at(k + 3, 1, 1): sticky, at(k + 4, 1, 1): sticky}


def _level(d, sticky=SLIME, *, plain=False, extra=None):
    """The level layout at rest: obsidian and a lever at each dock, the
    corridor ``x`` 5 to ``d + 4`` empty."""
    cells = {at(0, 1, 0): OBSIDIAN, at(0, 1, 1): LEVER_SOUTH,
             at(d + 5, 1, 1): OBSIDIAN, at(d + 5, 1, 0): LEVER_NORTH,
             **_engine(0, sticky, plain=plain)}
    cells.update(extra or {})
    return cells


def _upright_engine(k, sticky=SLIME):
    return {at(0, k + 1): sticky, at(0, k + 2): sticky,
            at(1, k + 1): "minecraft:observer[facing=down,powered=false]",
            at(1, k + 2): "minecraft:sticky_piston[extended=false,facing=up]",
            at(0, k + 3): "minecraft:sticky_piston[extended=false,facing=down]",
            at(0, k + 4): "minecraft:observer[facing=up,powered=false]",
            at(1, k + 3): sticky, at(1, k + 4): sticky}


def _upright(d, sticky=SLIME):
    """The upright layout resting low: obsidian on the floor and its lever,
    the top stop, the lamp the top observer watches, and the top lever."""
    return {at(0, 0): OBSIDIAN, at(1, 0): LEVER_EAST,
            at(1, d + 5): OBSIDIAN, at(0, d + 5): "minecraft:redstone_lamp[lit=false]",
            at(1, d + 6): OBSIDIAN, at(0, d + 6): LEVER_WEST,
            **_upright_engine(0, sticky)}


#: Each cycle: the trailing half's piston pushes the lead half and drops
#: its return; the lead half's piston reaches back and pulls the trailing
#: half up (DESIGN 4.1's flights, the cells as each travel finds its
#: piston in the first cycle).
LEVEL_OUT = (((2, 1, 1), True), ((2, 1, 1), False, True),
             ((4, 1, 0), True), ((4, 1, 0), False))
UPRIGHT_UP = (((1, 2, 0), True), ((1, 2, 0), False, True),
              ((0, 4, 0), True), ((0, 4, 0), False))


def _level_back(d):
    return (((d + 3, 1, 0), True), ((d + 3, 1, 0), False, True),
            ((d + 1, 1, 1), True), ((d + 1, 1, 1), False))


def _upright_down(d):
    return (((0, d + 3, 0), True), ((0, d + 3, 0), False, True),
            ((1, d + 1, 0), True), ((1, d + 1, 0), False))


class FlightTests(unittest.TestCase):
    """``flight``: the flying machine's engine replayed cycle by cycle
    until a stop holds it, the vectors of the group's ``proto/model_fly.py``
    and ``review/mv.py`` (the scratch flight, no game), each the pose the
    game left in ``proto/fly.py``, ``fly2.py`` and ``review/rv.py``."""

    def holds(self, view, cells, box):
        """Every cell of ``box`` holds what ``cells`` lays, and air else."""
        want = view_of(cells)
        wrong = [cell for cell in box if view.state(cell) != want.state(cell)]
        self.assertEqual(wrong, [])

    def jammed(self, flown, piston, at_cell):
        """The stop is the resolver's, in a jammed piston's words over the
        view the flight stopped over."""
        stop = flown.stop
        self.assertIsInstance(stop, motion.Blocked)
        self.assertEqual((stop.piston, stop.reason, stop.at), (piston, "blocked", at_cell))
        facing = redstone._properties(flown.view.state(piston))["facing"]
        self.assertEqual(str(stop), redstone._blocked_words(
            flown.view, piston, facing, True, "blocked", at_cell))
        self.assertEqual(str(stop), f"the line the piston at {piston} pushes meets "
                                    f"minecraft:obsidian at {at_cell}: it is IMMOVEABLE")
        self.assertEqual(flown.torn, "")

    def test_the_level_engine_flies_to_the_far_stop_and_back(self):
        for d, sticky in ((1, SLIME), (3, SLIME), (8, SLIME), (3, HONEY)):
            with self.subTest(d=d, sticky=sticky):
                cells = _level(d, sticky)
                box = [at(x, y, z) for x in range(-1, d + 8) for y in range(0, 3)
                       for z in range(-1, 3)]
                out = motion.flight(view_of(cells), LEVEL_OUT, (1, 0, 0), limit=d + 4)
                self.assertEqual(out.cycles, d)
                self.jammed(out, at(d + 2, 1, 1), at(d + 5, 1, 1))
                self.assertEqual(len(out.replayed), 4 * d + 1)
                self.assertIsInstance(out.replayed[-1].result, motion.Blocked)
                docked = {**{c: b for c, b in cells.items()
                             if c not in _engine(0, sticky)}, **_engine(d, sticky)}
                self.holds(out.view, docked, box)
                back = motion.flight(out.view, _level_back(d), (-1, 0, 0),
                                     limit=d + 4)
                self.assertEqual(back.cycles, d)
                self.jammed(back, at(3, 1, 0), at(0, 1, 0))
                self.holds(back.view, cells, box)

    def test_the_upright_engine_flies_to_the_top_and_back(self):
        for d in (1, 3, 8):
            with self.subTest(d=d):
                cells = _upright(d)
                box = [at(x, y, z) for x in range(-1, 3) for y in range(-1, d + 8)
                       for z in range(-1, 2)]
                up = motion.flight(view_of(cells), UPRIGHT_UP, (0, 1, 0), limit=d + 4)
                self.assertEqual(up.cycles, d)
                self.jammed(up, at(1, d + 2), at(1, d + 5))
                docked = {**{c: b for c, b in cells.items()
                             if c not in _upright_engine(0)}, **_upright_engine(d)}
                self.holds(up.view, docked, box)
                down = motion.flight(up.view, _upright_down(d), (0, -1, 0),
                                     limit=d + 4)
                self.assertEqual(down.cycles, d)
                self.jammed(down, at(0, 3), at(0, 0))
                self.holds(down.view, cells, box)

    def test_the_twin_flies_one_whole_cycle_and_tears(self):
        """The lead half's piston plain: it reaches back and pulls nothing,
        so the trailing half is left behind and cycle 2 finds no piston."""
        flown = motion.flight(view_of(_level(3, plain=True)), LEVEL_OUT, (1, 0, 0),
                              limit=8)
        self.assertEqual((flown.cycles, flown.stop), (1, None))
        self.assertEqual(flown.torn, "cycle 2, travel 1: no piston stands at "
                                     "(3, 1, 1), where the cycle names one: it holds "
                                     "minecraft:air")
        self.assertEqual(len(flown.replayed), 4)
        self.assertEqual(flown.replayed[-1].result.unpulled, "")
        self.assertEqual(flown.view.state(at(2, 1, 1)).name, "minecraft:sticky_piston")

    def test_a_block_ahead_of_the_slime_row_strands_the_engine_short(self):
        """Pushed to the far stop, the cobblestone holds the engine one
        block short of its dock: ``d - 1`` cycles."""
        d = 3
        flown = motion.flight(view_of(_level(d, extra={at(6, 1, 1): COBBLE})),
                              LEVEL_OUT, (1, 0, 0), limit=8)
        self.assertEqual(flown.cycles, d - 1)
        self.jammed(flown, at(d + 1, 1, 1), at(d + 5, 1, 1))
        self.assertEqual(flown.view.state(at(7, 1, 1)).name, COBBLE)
        self.assertEqual(flown.view.state(at(8, 1, 0)), state(LEVER_NORTH))
        for cell, block in _engine(d - 1).items():
            self.assertEqual(flown.view.state(cell), state(block), cell)

    def test_a_block_ahead_of_the_observer_row_pops_the_far_lever(self):
        d = 3
        flown = motion.flight(view_of(_level(d, extra={at(6, 1, 0): COBBLE})),
                              LEVEL_OUT, (1, 0, 0), limit=8)
        self.assertEqual(flown.cycles, d)
        self.jammed(flown, at(d + 2, 1, 1), at(d + 5, 1, 1))
        self.assertEqual(flown.view.state(at(8, 1, 0)).name, COBBLE)
        last = flown.replayed[4 * (d - 1):4 * d]
        self.assertEqual([done.result.to_destroy for done in last],
                         [(at(8, 1, 0),), (), (), ()])
        earlier = [done.result.to_destroy for done in flown.replayed[:4 * (d - 1)]]
        self.assertEqual(earlier, [()] * (4 * (d - 1)))

    def test_upright_a_block_ahead_of_the_sticky_column_strands_it_short(self):
        """The upright engine flying up, as ``describe()`` words it: the
        motion model's answer alone, since no run put a block in an upright
        corridor."""
        d = 3
        for y in range(5, d + 5):
            with self.subTest(y=y):
                flown = motion.flight(view_of({**_upright(d), at(1, y): COBBLE}),
                                      UPRIGHT_UP, (0, 1, 0), limit=8)
                self.assertEqual(flown.cycles, d - 1)
                self.jammed(flown, at(1, d + 1), at(1, d + 5))
                self.assertEqual(flown.view.state(at(1, d + 4)).name, COBBLE)
                self.assertEqual(flown.view.state(at(0, d + 6)), state(LEVER_WEST))
                for cell, block in _upright_engine(d - 1).items():
                    self.assertEqual(flown.view.state(cell), state(block), cell)

    def test_upright_a_block_ahead_of_the_observer_column_moves_the_lamp(self):
        """Flying up, a block ahead of the observer column takes the lamp's
        cell and pushes the lamp into the top lever's, which pops: the
        motion model's answer alone, as ``describe()`` says."""
        d = 3
        lamp = "minecraft:redstone_lamp[lit=false]"
        for y in range(5, d + 5):
            with self.subTest(y=y):
                flown = motion.flight(view_of({**_upright(d), at(0, y): COBBLE}),
                                      UPRIGHT_UP, (0, 1, 0), limit=8)
                self.assertEqual(flown.cycles, d)
                self.jammed(flown, at(1, d + 2), at(1, d + 5))
                self.assertEqual(flown.view.state(at(0, d + 6)), state(lamp))
                self.assertEqual(flown.view.state(at(0, d + 5)).name, COBBLE)
                self.assertIsInstance(flown.replayed[-1].result, motion.Blocked)
                destroyed = [done.result.to_destroy
                             for done in flown.replayed[:-1]]
                self.assertEqual(destroyed[4 * (d - 1)], (at(0, d + 6),))
                self.assertEqual([cells for i, cells in enumerate(destroyed)
                                  if i != 4 * (d - 1)], [()] * (len(destroyed) - 1))
                for cell, block in _upright_engine(d).items():
                    self.assertEqual(flown.view.state(cell), state(block), cell)

    def test_upright_down_a_block_ahead_of_the_observer_column_pops_the_lever(self):
        """Flying down from the top dock, a block ahead of the observer
        column is pushed into the bottom lever's cell and pops it: the
        motion model's answer alone, as ``describe()`` says."""
        d = 3
        high = {**{c: b for c, b in _upright(d).items()
                   if c not in _upright_engine(0)}, **_upright_engine(d)}
        for y in range(1, d + 1):
            with self.subTest(y=y):
                flown = motion.flight(view_of({**high, at(1, y): COBBLE}),
                                      _upright_down(d), (0, -1, 0), limit=8)
                self.assertEqual(flown.cycles, d)
                self.jammed(flown, at(0, 3), at(0, 0))
                self.assertEqual(flown.view.state(at(1, 0)).name, COBBLE)
                self.assertIsInstance(flown.replayed[-1].result, motion.Blocked)
                destroyed = [done.result.to_destroy
                             for done in flown.replayed[:-1]]
                self.assertEqual(destroyed[4 * (d - 1)], (at(1, 0),))
                self.assertEqual(sum(1 for cells in destroyed if cells), 1)

    def test_a_chest_in_the_corridor_stops_it_short(self):
        flown = motion.flight(view_of(_level(3, extra={at(6, 1, 1): CHEST})),
                              LEVEL_OUT, (1, 0, 0), limit=8)
        self.assertEqual(flown.cycles, 1)
        self.assertEqual((flown.stop.piston, flown.stop.reason, flown.stop.at),
                         (at(3, 1, 1), "blocked", at(6, 1, 1)))
        self.assertEqual(str(flown.stop),
                         f"the line the piston at (3, 1, 1) pushes meets {state(CHEST)} "
                         f"at (6, 1, 1): it holds a block entity")
        self.assertEqual(flown.view.state(at(6, 1, 1)), state(CHEST))

    def test_the_limit_ends_an_unstopped_flight(self):
        flown = motion.flight(view_of(_level(8)), LEVEL_OUT, (1, 0, 0), limit=3)
        self.assertEqual((flown.cycles, flown.stop, flown.torn), (3, None, ""))
        self.assertEqual(len(flown.replayed), 12)
        for cell, block in _engine(3).items():
            self.assertEqual(flown.view.state(cell), state(block), cell)

    def test_what_tears_it_is_said_and_never_refused(self):
        # A travel that cannot be judged: the cells beside the slime unread.
        flown = motion.flight(view_of(_level(3), elsewhere=None), LEVEL_OUT,
                              (1, 0, 0), limit=8)
        self.assertEqual((flown.cycles, flown.stop), (0, None))
        self.assertTrue(flown.torn.startswith(
            "cycle 1, travel 1: what it moves cannot be judged: "), flown.torn)
        self.assertIsInstance(flown.replayed[-1].result, Unknown)
        # A piston already where its first travel would take it tears it:
        # the cycle does not fit the engine; no dock stopped it.
        flown = motion.flight(view_of(_level(3)), (((2, 1, 1), False),), (1, 0, 0),
                              limit=8)
        self.assertEqual((flown.cycles, flown.stop), (0, None))
        self.assertEqual(flown.torn, "cycle 1, travel 1: the piston at (2, 1, 1) is "
                                     "retracted already: there is nothing to retract")
        # A later travel blocked: the lead piston asked to retract first.
        flown = motion.flight(view_of(_level(3)),
                              (((2, 1, 1), True), ((4, 1, 0), False)), (1, 0, 0),
                              limit=8)
        self.assertEqual(flown.torn, "cycle 1, travel 2: the piston at (4, 1, 0) is "
                                     "retracted already: there is nothing to retract")
        self.assertEqual(flown.view.state(at(2, 1, 1)).name, "minecraft:sticky_piston")
        self.assertEqual(flown.view.state(at(3, 1, 1)), state(ARM_EAST))
        # A later travel blocked by the resolver itself tears it too: only a
        # cycle's first travel stops on a block in the way.
        flown = motion.flight(view_of({O: "minecraft:sticky_piston[extended=false,"
                                          "facing=east]",
                                       at(0, 0, 1): PISTON, at(1, 0, 1): OBSIDIAN}),
                              ((O, True), ((0, 0, 1), True)), (1, 0, 0), limit=3)
        self.assertEqual((flown.cycles, flown.stop), (0, None))
        self.assertEqual(flown.torn, "cycle 1, travel 2: the piston at (0, 0, 1) cannot "
                                     "push minecraft:obsidian at (1, 0, 1): it is "
                                     "IMMOVEABLE")
        self.assertEqual(flown.replayed[-1].result.reason, "start")

    def test_what_it_is_given_is_checked(self):
        view = view_of(_level(3))
        for cycle, step, limit in (((), (1, 0, 0), 3), ("ab", (1, 0, 0), 3),
                                   (LEVEL_OUT, (1, 0), 3), (LEVEL_OUT, (1, 0, 0), 0),
                                   (LEVEL_OUT, (1, 0, 0), True),
                                   (LEVEL_OUT, (1, 0, 0), 2.0),
                                   ([((2, 1, 1), True, True)], (1, 0, 0), 3),
                                   # refused before anything replays, though the
                                   # first travel would tear the flight
                                   ([((9, 9, 9), True), ((2, 1, 1), True, True)],
                                    (1, 0, 0), 3)):
            with self.subTest(cycle=cycle, step=step, limit=limit):
                with self.assertRaises(NBTError):
                    motion.flight(view, cycle, step, limit=limit)


TNT = "minecraft:tnt[unstable=false]"
REDSTONE_BLOCK = "minecraft:redstone_block"
#: The bomber's fuse repeater (DESIGN 4.3, later group 11): toward north,
#: so its input is south (its ``facing``) and it powers the obsidian north
#: of it, and the twin's, turned round, unpowered.
FUSE = "minecraft:repeater[delay=1,facing=south,locked=false,powered=true]"
FUSE_TURNED = "minecraft:repeater[delay=1,facing=north,locked=false,powered=false]"


def _bomber(d, *, twin=False):
    """The bomber's cells written by hand (DESIGN 4.3): the level layout,
    a charge under the lead half's far slime at ``(4, 0, 1)``, and at the
    far dock the fuse -- obsidian at ``(d + 4, 0, 2)`` beside the cell the
    charge lands in, a repeater powering it from ``(d + 4, 0, 3)`` on
    obsidian, and a block of redstone feeding the repeater; the twin's
    repeater turned round."""
    return _level(d, extra={at(4, 0, 1): TNT, at(d + 4, 0, 2): OBSIDIAN,
                            at(d + 4, 0, 3): FUSE_TURNED if twin else FUSE,
                            at(d + 4, -1, 3): OBSIDIAN,
                            at(d + 4, 0, 4): REDSTONE_BLOCK})


def _box(d):
    return [at(x, y, z) for x in range(-1, d + 8) for y in range(-2, 4)
            for z in range(-1, 6)]


class ChargeTests(unittest.TestCase):
    """``flight`` primes a charge a travel sets down beside a cell a
    neighbor signal reaches (``TntBlock.onPlace`` 13-35, javap, 26.4): its
    cell becomes air and ``Flown.primed`` names the cycle, the travel and
    the cell. ``apply`` is unchanged."""

    def holds(self, view, cells, box):
        want = view_of(cells)
        wrong = [cell for cell in box if view.state(cell) != want.state(cell)]
        self.assertEqual(wrong, [])

    def test_a_flown_primes_nothing_unless_it_says_so(self):
        self.assertEqual(motion.Flown._field_defaults, {"primed": ()})
        self.assertEqual(motion.Flown._fields[-1], "primed")
        flown = motion.flight(view_of(_level(3)), LEVEL_OUT, (1, 0, 0), limit=8)
        self.assertEqual(flown.primed, ())

    def test_a_charge_pushed_beside_a_block_of_redstone_is_primed_there(self):
        """A piston pushes a charge one cell, beside a block of redstone:
        primed at that travel, its cell air in the travel's view and the
        flight's, while the cells ``apply`` wrote still hold it."""
        cells = {O: PISTON, at(1): TNT, at(2, 0, 1): REDSTONE_BLOCK}
        flown = motion.flight(view_of(cells), ((O, True),), (0, 0, 0), limit=1)
        self.assertEqual((flown.cycles, flown.torn, flown.stop), (1, "", None))
        self.assertEqual(flown.primed, ((1, 1, at(2)),))
        done = flown.replayed[0]
        self.assertEqual(done.cells[at(2)], state(TNT))
        self.assertEqual(done.view.state(at(2)).name, "minecraft:air")
        self.assertEqual(flown.view.state(at(2)).name, "minecraft:air")
        self.assertEqual(flown.view.state(at(1)), state(
            "minecraft:piston_head[facing=east,short=false,type=normal]"))
        # apply is unchanged: it sets the charge down and primes nothing.
        pushset = motion.resolve(view_of(cells), O, extending=True)
        self.assertEqual(motion.apply(view_of(cells), pushset)[at(2)], state(TNT))

    def test_a_charge_beside_unpowered_obsidian_or_none_is_not_primed(self):
        """Obsidian beside a block of redstone is not powered by it, so a
        charge beside that obsidian stays; and a charge set down where no
        signal reaches stays."""
        for extra in ({at(2, 0, 1): OBSIDIAN, at(2, 0, 2): REDSTONE_BLOCK}, {}):
            with self.subTest(extra=extra):
                cells = {O: PISTON, at(1): TNT, **extra}
                flown = motion.flight(view_of(cells), ((O, True),), (0, 0, 0),
                                      limit=1)
                self.assertEqual(flown.primed, ())
                self.assertEqual(flown.view.state(at(2)), state(TNT))

    def test_a_charge_resting_beside_a_signal_is_not_primed_by_a_travel_that_leaves_it(self):
        """Only a cell a travel sets a charge down in is asked: a charge the
        flight does not move is not, though a signal reaches it (the
        signal model's rest rule names it ``primed``; the flight follows
        no update)."""
        cells = {O: PISTON, at(1): STONE, at(5): TNT, at(6): REDSTONE_BLOCK}
        flown = motion.flight(view_of(cells), ((O, True),), (0, 0, 0), limit=1)
        self.assertEqual(flown.primed, ())
        self.assertEqual(flown.view.state(at(5)), state(TNT))

    def test_the_bomber_flies_out_spent_and_home_empty(self):
        """The charge rides under the lead slime and lands beside the
        powered obsidian at the first travel of the last cycle: primed
        there and at no other travel. The engine docks with its charge
        gone, flies home, and stands at rest less the charge's cell."""
        for d in (2, 3, 4, 6):
            with self.subTest(d=d):
                cells = _bomber(d)
                out = motion.flight(view_of(cells), LEVEL_OUT, (1, 0, 0), limit=d + 4)
                self.assertEqual((out.cycles, out.torn), (d, ""))
                self.assertEqual(out.stop.at, at(d + 5, 1, 1))
                self.assertEqual(out.primed, ((d, 1, at(d + 4, 0, 1)),))
                lands = 4 * (d - 1)
                self.assertEqual(out.replayed[lands].cells[at(d + 4, 0, 1)], state(TNT))
                for c in range(1, d):
                    carried = out.replayed[4 * c - 1].view
                    self.assertEqual(carried.state(at(4 + c, 0, 1)), state(TNT), c)
                docked = {c: b for c, b in cells.items()
                          if c not in _engine(0) and c != at(4, 0, 1)}
                self.holds(out.view, {**docked, **_engine(d)}, _box(d))
                back = motion.flight(out.view, _level_back(d), (-1, 0, 0),
                                     limit=d + 4)
                self.assertEqual((back.cycles, back.torn, back.primed), (d, "", ()))
                rest = {c: b for c, b in cells.items() if c != at(4, 0, 1)}
                self.holds(back.view, rest, _box(d))

    def test_the_twin_carries_its_charge_out_and_home(self):
        """The fuse's repeater turned round: the obsidian is never powered,
        so the charge rides to the far dock and home again, primed nowhere."""
        for d in (2, 3, 6):
            with self.subTest(d=d):
                cells = _bomber(d, twin=True)
                out = motion.flight(view_of(cells), LEVEL_OUT, (1, 0, 0), limit=d + 4)
                self.assertEqual((out.cycles, out.torn, out.primed), (d, "", ()))
                docked = {c: b for c, b in cells.items()
                          if c not in _engine(0) and c != at(4, 0, 1)}
                self.holds(out.view, {**docked, **_engine(d),
                                      at(d + 4, 0, 1): TNT}, _box(d))
                back = motion.flight(out.view, _level_back(d), (-1, 0, 0),
                                     limit=d + 4)
                self.assertEqual((back.cycles, back.torn, back.primed), (d, "", ()))
                self.holds(back.view, cells, _box(d))

    def test_a_charge_whose_signal_cannot_be_said_tears_the_flight(self):
        """The twin's charge lands beside a cell not read, and nothing
        known gives it a signal: the flight is torn at that travel, as by
        a travel that cannot be judged, the charge left where it landed."""
        d = 3
        cells = _bomber(d, twin=True)
        box = {cell: "minecraft:air" for cell in _box(d)}
        del box[at(d + 4, -1, 1)]
        flown = motion.flight(view_of({**box, **cells}, elsewhere=None),
                              LEVEL_OUT, (1, 0, 0), limit=8)
        self.assertEqual((flown.cycles, flown.stop, flown.primed), (d - 1, None, ()))
        self.assertTrue(flown.torn.startswith(
            f"cycle {d}, travel 1: whether the charge it sets down at "
            f"{at(d + 4, 0, 1)} is primed cannot be judged: "), flown.torn)
        self.assertIn(f"{at(d + 4, -1, 1)} is not in the plan", flown.torn)
        self.assertEqual(flown.view.state(at(d + 4, 0, 1)), state(TNT))
        self.assertIsInstance(flown.replayed[-1].result, motion.PushSet)
        # Where a powered neighbor is known, an unread one does not matter.
        rule = motion.flight(view_of({**box, **_bomber(d)}, elsewhere=None),
                             LEVEL_OUT, (1, 0, 0), limit=8)
        self.assertEqual((rule.torn, rule.primed), ("", ((d, 1, at(d + 4, 0, 1)),)))


class FlightSignalTests(unittest.TestCase):
    """``flight_signals``: at every pose of a flight, no piston of the
    engine and no cell over one is beside a cell a signal of the world's
    reaches (DESIGN W3, the pilot's ``fuse_faults`` asked of the model)."""

    def test_the_flyer_and_the_bomber_find_nothing(self):
        """The engine's own observers power its pistons, which is how it
        flies; with the engine taken out, nothing of the world's reaches
        them, and the bomber's fuse is beside no piston nor cell over one,
        out or home."""
        for name, cells in (("slime", _level(3)), ("honey", _level(3, HONEY)),
                            ("bomber 2", _bomber(2)), ("bomber 6", _bomber(6)),
                            ("twin 3", _bomber(3, twin=True))):
            with self.subTest(name):
                view = view_of(cells)
                out = motion.flight(view, LEVEL_OUT, (1, 0, 0), limit=12)
                self.assertEqual(out.torn, "")
                self.assertEqual(motion.flight_signals(view, out), {})
                back = motion.flight(out.view, _level_back(out.cycles), (-1, 0, 0),
                                     limit=12)
                self.assertEqual(back.torn, "")
                self.assertEqual(motion.flight_signals(out.view, back), {})
        view = view_of(_upright(3))
        up = motion.flight(view, UPRIGHT_UP, (0, 1, 0), limit=8)
        self.assertEqual(motion.flight_signals(view, up), {})

    def test_a_block_of_redstone_beside_a_pistons_quasi_cell_is_found(self):
        """A block of redstone at ``(4, 2, 2)``, beside ``(4, 2, 1)``: the
        cell over the trailing piston once it stands at ``(4, 1, 1)``,
        after the second cycle. Nothing else of the engine comes beside it."""
        d = 3
        view = view_of(_level(d, extra={at(4, 2, 2): REDSTONE_BLOCK}))
        flown = motion.flight(view, LEVEL_OUT, (1, 0, 0), limit=8)
        self.assertEqual((flown.cycles, flown.torn), (d, ""))
        self.assertEqual(motion.flight_signals(view, flown), {
            at(4, 2, 1): "(4, 2, 1) is over a piston of the engine at (4, 1, 1) at "
                         "a pose of its flight, and a signal of the world's reaches "
                         "(4, 2, 1), which powers that piston"})

    def test_a_signal_beside_a_pistons_own_cell_is_found(self):
        """Obsidian at ``(4, 1, 2)`` powered by a lever on it, beside
        ``(4, 1, 1)``, where the trailing piston stands after the second
        cycle: the slime passing beside it drags nothing immovable, so the
        engine flies as before and the piston's cell is found."""
        d = 3
        view = view_of(_level(d, extra={
            at(4, 1, 2): OBSIDIAN,
            at(4, 1, 3): "minecraft:lever[face=wall,facing=south,powered=true]"}))
        flown = motion.flight(view, LEVEL_OUT, (1, 0, 0), limit=8)
        self.assertEqual((flown.cycles, flown.torn), (d, ""))
        faults = motion.flight_signals(view, flown)
        self.assertEqual(list(faults), [at(4, 1, 1)])
        self.assertEqual(faults[at(4, 1, 1)],
                         "a piston of the engine stands at (4, 1, 1) at a pose of its "
                         "flight, and a signal of the world's reaches (4, 1, 1)")

    def test_a_lever_on_is_a_signal_of_the_worlds(self):
        """The launch lever thrown on before the flight powers its obsidian,
        which is beside no piston: still nothing. Moved so that its
        obsidian stands under the cell the lead piston rests in, it is
        found there."""
        d = 3
        on = "minecraft:lever[face=wall,facing=south,powered=true]"
        cells = _level(d, extra={at(0, 1, 1): on})
        view = view_of(cells)
        flown = motion.flight(view, LEVEL_OUT, (1, 0, 0), limit=8)
        self.assertEqual(motion.flight_signals(view, flown), {})
        under = _level(d, extra={at(3, 0, 0): OBSIDIAN,
                                 at(3, 0, -1): "minecraft:lever[face=wall,"
                                               "facing=north,powered=true]"})
        view = view_of(under)
        flown = motion.flight(view, LEVEL_OUT, (1, 0, 0), limit=8)
        self.assertEqual((flown.cycles, flown.torn), (d, ""))
        self.assertEqual(list(motion.flight_signals(view, flown)), [at(3, 1, 0)])

    def test_a_signal_through_the_engines_own_slime_is_found(self):
        """A lit torch on stone at ``(6, 0, 1)`` powers the slime the lead
        half carries over it, strongly, and slime conducts, so the pistons
        beside that slime are powered as it passes: the engine's slime is
        asked where it stands, never taken out with the engine."""
        d = 3
        view = view_of(_level(d, extra={
            at(6, -1, 1): STONE, at(6, 0, 1): "minecraft:redstone_torch[lit=true]"}))
        flown = motion.flight(view, LEVEL_OUT, (1, 0, 0), limit=8)
        self.assertEqual((flown.cycles, flown.torn), (d, ""))
        faults = motion.flight_signals(view, flown)
        self.assertEqual(list(faults), [at(5, 1, 1), at(6, 1, 0)])
        self.assertEqual(faults[at(6, 1, 0)],
                         "a piston of the engine stands at (6, 1, 0) at a pose of its "
                         "flight, and a signal of the world's reaches (6, 1, 0)")

    def test_a_source_the_engine_carries_is_its_own(self):
        """A block of redstone the piston pushes stands before it at the
        start: a source of the engine's, taken out, so nothing is found.
        Beside the piston, where no travel moves it, it is the world's."""
        carried = {O: PISTON, at(1): REDSTONE_BLOCK}
        view = view_of(carried)
        flown = motion.flight(view, ((O, True),), (0, 0, 0), limit=1)
        self.assertEqual((flown.cycles, flown.torn), (1, ""))
        self.assertEqual(motion.flight_signals(view, flown), {})
        beside = {O: PISTON, at(1): STONE, at(0, 0, 1): REDSTONE_BLOCK}
        view = view_of(beside)
        flown = motion.flight(view, ((O, True),), (0, 0, 0), limit=1)
        self.assertEqual(list(motion.flight_signals(view, flown)), [O])

    def test_a_block_a_later_travel_lands_in_is_the_worlds_until_then(self):
        """A piston pushes an upright piston beside a lit torch; a second
        travel then pushes stone into the torch's cell. The torch stands
        beside the pushed piston after the first travel, and is found
        there: the cell a later travel lands in is not the engine's before
        it does."""
        north = at(2, 0, 3)
        cells = {O: PISTON, at(1): "minecraft:piston[extended=false,facing=up]",
                 at(2, 0, 1): "minecraft:redstone_torch[lit=true]",
                 at(2, 0, 2): STONE,
                 north: "minecraft:piston[extended=false,facing=north]"}
        view = view_of(cells)
        flown = motion.flight(view, ((O, True), (north, True)), (0, 0, 0), limit=1)
        self.assertEqual((flown.cycles, flown.torn), (1, ""))
        self.assertEqual(flown.replayed[1].result.to_destroy, (at(2, 0, 1),))
        self.assertEqual(list(motion.flight_signals(view, flown)), [at(2)])

    def test_a_flight_blocked_at_once_still_asks_its_piston(self):
        """Obsidian in the lead half's way stops the flight before its
        first travel goes; the trailing piston that travel names is still
        asked at the start, and a block of redstone beside it found."""
        view = view_of(_level(3, extra={at(5, 1, 1): OBSIDIAN,
                                        at(2, 1, 2): REDSTONE_BLOCK}))
        flown = motion.flight(view, LEVEL_OUT, (1, 0, 0), limit=8)
        self.assertEqual(flown.cycles, 0)
        self.assertIsNotNone(flown.stop)
        self.assertEqual(list(motion.flight_signals(view, flown)), [at(2, 1, 1)])

    def test_what_cannot_be_said_is_a_fault_with_why(self):
        d = 3
        cells = _bomber(d)
        box = {cell: "minecraft:air" for cell in _box(d)}
        del box[at(4, 3, 1)]
        view = view_of({**box, **cells}, elsewhere=None)
        flown = motion.flight(view, LEVEL_OUT, (1, 0, 0), limit=8)
        self.assertEqual(flown.torn, "")
        faults = motion.flight_signals(view, flown)
        self.assertEqual(list(faults), [at(4, 2, 1)])
        self.assertTrue(faults[at(4, 2, 1)].startswith(
            "(4, 2, 1) is over a piston of the engine at (4, 1, 1) at a pose of its "
            "flight: whether a signal of the world's reaches (4, 2, 1) cannot be "
            "said: (4, 3, 1) is not in the plan"), faults[at(4, 2, 1)])

    def test_what_is_no_flown_is_refused(self):
        view = view_of(_level(3))
        for given in (None, [], motion.replay(view, LEVEL_OUT)):
            with self.subTest(given=type(given).__name__):
                with self.assertRaises(NBTError):
                    motion.flight_signals(view, given)


class DescribeTests(unittest.TestCase):
    """``describe``: a replay in words, ending with ``D7``."""

    def said(self, cells, travels=((O, True),)):
        return motion.describe(motion.replay(view_of({O: PISTON, **cells}), travels))

    def test_it_ends_with_d7(self):
        text = self.said({at(1): STONE}, ((O, True), (O, False)))
        self.assertTrue(text.endswith(motion.D7))
        self.assertEqual(text.splitlines()[:2], [
            "travel 0: the piston at (0, 0, 0) extends, moving 1 block and popping "
            "0 blocks",
            "travel 1: the piston at (0, 0, 0) retracts, moving 0 blocks and popping "
            "0 blocks"])
        self.assertEqual(motion.describe([]), "no travels\n" + motion.D7)

    def test_it_names_a_carried_signal_source_and_a_block_on_a_footing(self):
        text = self.said({at(1): "minecraft:observer[facing=up]",
                          at(2): "minecraft:white_carpet"})
        self.assertIn("carried from (1, 0, 0) to (2, 0, 0), is a signal source", text)
        self.assertIn("minecraft:white_carpet, carried from (2, 0, 0) to (3, 0, 0), is "
                      "a block that stands only on a footing", text)

    def test_the_three_signal_notes_are_the_rest_reports_own(self):
        """A carried block gets a signal note just where the signal model's
        rest report names it (``redstone.considered``), over every block the
        game has as it loads."""
        from heaton_voxel.craft._plan import loads_as
        from heaton_voxel.craft.block_registry import BLOCK_IDS
        signal = ("a signal source", "a block that reads a signal",
                  "a block a comparator reads")
        differ = []
        for name in sorted(BLOCK_IDS):
            loaded = loads_as(BlockState(name))
            notes = motion._carried_notes(loaded)
            if any(note in notes for note in signal) != redstone.considered(loaded):
                differ.append(name)
        self.assertEqual(differ, [])

    def test_it_names_no_carried_stone(self):
        text = self.said({at(1): STONE})
        self.assertNotIn("carried", text)
        self.assertEqual(len(text.splitlines()), 2)

    def test_a_blocked_travel_an_unknown_and_an_unpulled_return_in_words(self):
        self.assertIn("travel 0: the piston at (0, 0, 0) does not extend: the line the "
                      "piston at (0, 0, 0) pushes meets minecraft:obsidian",
                      self.said({at(1): STONE, at(2): OBSIDIAN}))
        text = motion.describe(motion.replay(
            view_of({O: STICKY_OUT, at(1): MOVING_EAST}), ((O, False),)))
        self.assertIn("would retract, and what it moves cannot be judged: a moving "
                      "piston at (1, 0, 0)", text)
        text = motion.describe(motion.replay(
            view_of({O: STICKY_OUT, at(1): ARM_EAST}), ((O, False),)))
        self.assertIn("retracts and pulls nothing: nothing stands two before it", text)

    def test_a_dropped_return_says_what_it_left(self):
        view = view_of({O: STICKY_OUT, at(1): ARM_EAST, at(2): STONE})
        text = motion.describe(motion.replay(view, ((O, False, True),)))
        self.assertIn("travel 0: the piston at (0, 0, 0) retracts and pulls nothing: "
                      "left where its extension put it", text)
        self.assertTrue(text.endswith(motion.D7))

    def test_a_flight_says_how_it_ended(self):
        flown = motion.flight(view_of(_level(1)), LEVEL_OUT, (1, 0, 0), limit=4)
        lines = motion.describe(flown).splitlines()
        self.assertEqual(lines[0],
                         "a flight of 1 whole cycle, then stopped: the first travel of "
                         "cycle 2 (travel 4 below) does not go: the line the piston at (3, 1, 1) pushes "
                         "meets minecraft:obsidian at (6, 1, 1): it is IMMOVEABLE")
        self.assertEqual(lines[1], "travel 0: the piston at (2, 1, 1) extends, moving "
                                   "4 blocks and popping 0 blocks")
        self.assertTrue(any(line.startswith("travel 4: the piston at (3, 1, 1) does "
                                            "not extend: the line") for line in lines))
        self.assertEqual(lines[-1], motion.D7)
        twin = motion.flight(view_of(_level(3, plain=True)), LEVEL_OUT, (1, 0, 0),
                             limit=4)
        self.assertEqual(motion.describe(twin).splitlines()[0],
                         "a flight of 1 whole cycle, then torn at cycle 2, travel 1: no "
                         "piston stands at (3, 1, 1), where the cycle names one: it "
                         "holds minecraft:air")
        far = motion.flight(view_of(_level(8)), LEVEL_OUT, (1, 0, 0), limit=2)
        self.assertEqual(motion.describe(far).splitlines()[0],
                         "a flight of 2 whole cycles, then not stopped within the limit "
                         "of cycles asked")
        later = motion.flight(view_of(_level(3)),
                              (((2, 1, 1), True), ((4, 1, 0), False)), (1, 0, 0),
                              limit=8)
        lines = motion.describe(later).splitlines()
        self.assertEqual(lines[0], "a flight of 0 whole cycles, then torn at cycle 1, "
                                   "travel 2 (travel 1 below): the piston at (4, 1, 0) "
                                   "is retracted already: there is nothing to retract")
        self.assertEqual([line for line in lines if line.startswith("travel ")][-1],
                         "travel 1: the piston at (4, 1, 0) does not retract: the "
                         "piston at (4, 1, 0) is retracted already: there is nothing "
                         "to retract")
        torn = motion.flight(view_of(_level(3)), (((3, 1, 1), True),), (1, 0, 0),
                             limit=2)
        self.assertEqual(motion.describe(torn).splitlines()[1:],
                         ["no travels", motion.D7])

    def test_a_flight_names_each_charge_it_primed(self):
        """One line a primed charge, before ``D7``, counted as the first
        line counts; a flight that primes none has none."""
        flown = motion.flight(view_of(_bomber(3)), LEVEL_OUT, (1, 0, 0), limit=8)
        lines = motion.describe(flown).splitlines()
        self.assertEqual(lines[-2], "cycle 3, travel 1: the charge set down at "
                                    "(7, 0, 1) is primed: a neighbor signal reaches "
                                    "it, so the game takes the block away, a primed "
                                    "TNT in its place, which nothing here follows")
        self.assertEqual(lines[-1], motion.D7)
        twin = motion.flight(view_of(_bomber(3, twin=True)), LEVEL_OUT, (1, 0, 0),
                             limit=8)
        self.assertFalse(any("primed" in line for line in
                             motion.describe(twin).splitlines()))

    def test_what_is_no_replay_is_refused(self):
        for given in ("text", 5, [1]):
            with self.subTest(given=given):
                with self.assertRaises(NBTError):
                    motion.describe(given)


if __name__ == "__main__":
    unittest.main()
