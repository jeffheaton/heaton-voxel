"""PlanView: a plan laid over the world, read as the game would load it.

Every reader the machine program adds -- the signal model, the writer's
checks, the text view -- reads cells through one view, so the rules it
answers by are held here: a block as the game loads it (``loads_as``, the
one rule survey and light each held half of), the world under a plan and
what cannot be read of it, block entities by the paste's rule, entities,
and what ``level.dat`` turns on.
"""

from __future__ import annotations

import ast
import importlib
import math
import os
import shutil
import tempfile
import types
import unittest
from unittest import mock

from fixtures import (
    FIXTURE_LEVEL_DAT,
    LEGACY_LEVEL_DAT,
    LEGACY_REGION,
    MODERN_LEVEL_DAT,
)
from heaton_voxel.blocks import Blocks, BlockState
from heaton_voxel.nbt import (
    NBT,
    TAG_COMPOUND,
    TAG_DOUBLE,
    TAG_INT,
    TAG_STRING,
    NBTError,
    TagCompound,
    TagDouble,
    TagInt,
    TagList,
    TagString,
)
from heaton_voxel.world import OVERWORLD, MinecraftSave
from heaton_voxel.craft import _plan, light
from heaton_voxel.craft._plan import (
    VANILLA_FLAGS,
    PlanView,
    WorldFlags,
    loads_as,
    read_flags,
)
from heaton_voxel.craft.block_facts import known
from heaton_voxel.craft.block_registry import BLOCK_IDS, properties_of
from heaton_voxel.craft.blockinfo import RENAMED, _current
from heaton_voxel.craft.style import Material, Mix
from heaton_voxel.block_defaults import BLOCK_DEFAULTS
from tests.test_world import make_save

# craft.survey is the function; the module is wanted here.
survey = importlib.import_module("heaton_voxel.craft.survey")

AIR = BlockState("minecraft:air")


def _strings(*names) -> TagList:
    return TagList([TagString(name) for name in names], element_type=TAG_STRING)


def _entity(ident, x, y, z) -> TagCompound:
    return TagCompound({"id": TagString(ident),
                        "Pos": TagList([TagDouble(x), TagDouble(y), TagDouble(z)],
                                       element_type=TAG_DOUBLE)})


def _tile(ident, x, y, z, **more) -> TagCompound:
    tag = TagCompound({"id": TagString(ident), "x": TagInt(x), "y": TagInt(y),
                       "z": TagInt(z)})
    tag.update(more)
    return tag


class _Scene(unittest.TestCase):
    """A flat save of two chunks, (0, 0) and (1, 0), all air, read fresh by
    every test: what a test writes into it stays in memory."""

    CHUNKS = [(0, 0), (1, 0)]

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="plan-view-")
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        make_save(self.dir, self.CHUNKS)
        self.save = MinecraftSave.load(self.dir)
        self.dim = self.save.dimension(OVERWORLD)


class LoadsAsTests(unittest.TestCase):
    """One reading of a block as the game loads it."""

    def test_an_id_with_no_namespace_is_minecrafts(self):
        self.assertEqual(loads_as(BlockState("stone")), BlockState("minecraft:stone"))
        self.assertEqual(loads_as("stone"), BlockState("minecraft:stone"))
        self.assertEqual(loads_as(":stone"), BlockState("minecraft:stone"))

    def test_a_retired_name_reads_as_the_block_it_became(self):
        """Whatever the chunk's version: craft's reading, as survey's is
        (a chunk saved after a rename loads the old id as air; the rename
        by version is recorded for phase 4)."""
        self.assertEqual(loads_as("minecraft:chain").name, "minecraft:iron_chain")
        self.assertEqual(loads_as("chain[axis=x]"),
                         BlockState("minecraft:iron_chain",
                                    {"axis": "x", "waterlogged": "false"}))
        for old, (new, _) in RENAMED.items():
            self.assertEqual(loads_as(old).name, new)

    def test_an_id_the_game_lacks_is_air(self):
        for name in ("minecraft:quartz_wall", "somemod:gizmo", "quartz_wall",
                     "minecraft:Stone"):
            with self.subTest(name=name):
                self.assertEqual(loads_as(name), AIR)

    def test_a_left_out_property_takes_its_default(self):
        self.assertEqual(
            str(loads_as("minecraft:repeater")),
            "minecraft:repeater[delay=1,facing=north,locked=false,powered=false]")
        self.assertEqual(
            str(loads_as("minecraft:repeater[delay=3,facing=east]")),
            "minecraft:repeater[delay=3,facing=east,locked=false,powered=false]")

    def test_a_value_the_block_does_not_take_reads_as_its_default(self):
        self.assertEqual(
            str(loads_as("minecraft:repeater[delay=9,facing=west]")),
            "minecraft:repeater[delay=1,facing=west,locked=false,powered=false]")
        self.assertEqual(loads_as("minecraft:redstone_wire[power=16]")
                         .properties["power"], "0")

    def test_a_number_is_read_as_the_games_parse_int_reads_it(self):
        """An integer property reads its text with ``Integer.parseInt`` and
        holds it to its range (``IntegerProperty.getValue``, javap, 26.3):
        a sign and leading zeros are read through, and any decimal digit of
        the Basic Multilingual Plane is a digit, as the launcher's JDK 25
        answered for each text here. A space, an underscore, a digit past
        that plane, a hex prefix, a superscript and a number out of range
        are read as nothing, and the default stands: the default, and not a
        0. Dust's power stands at 0, where the two readings agree, so each
        text is read on a light block's level as well, which takes 0 and
        stands at 15. A name or a boolean is taken exactly."""
        arabic = chr(0x661) + chr(0x665)       # Arabic-Indic one, five
        fullwidth = chr(0xFF11) + chr(0xFF15)  # fullwidth one, five
        devanagari = chr(0x967)                # Devanagari one
        bold = chr(0x1D7CF)                    # mathematical bold one, past the plane
        superscript = chr(0xB2)                # superscript two: no decimal digit
        # The number each text is read as, and None where it is read as
        # nothing and the property's default stands.
        numbers = {"015": 15, "+7": 7, "-0": 0, "0" * 40 + "9": 9,
                   arabic: 15, fullwidth: 15, devanagari: 1,
                   "+" + chr(0x661): 1, " 5": None, "5 ": None, "1_5": None,
                   "16": None, "-1": None, "+": None, "-": None, "": None,
                   bold: None, "0x5": None, superscript: None,
                   "99999999999": None}
        for block, key, default in (("minecraft:redstone_wire", "power", "0"),
                                    ("minecraft:light", "level", "15")):
            self.assertEqual(BLOCK_DEFAULTS[block][key], default)
            self.assertIn("0", properties_of(block)[key])
            for text, number in numbers.items():
                with self.subTest(block=block, text=text):
                    state = loads_as((block, {key: text}))
                    self.assertEqual(state.properties[key],
                                     default if number is None else str(number))
                    self.assertIs(state.canonical(), state)
        self.assertEqual(loads_as("minecraft:repeater[delay=+2]").properties["delay"], "2")
        self.assertEqual(loads_as("minecraft:repeater[delay=0004]").properties["delay"], "4")
        self.assertEqual(loads_as("minecraft:repeater[delay=0]").properties["delay"], "1")
        exact = loads_as("minecraft:lever[face=FLOOR,facing=East,powered=TRUE]")
        self.assertEqual(exact, loads_as("minecraft:lever"))

    def test_the_properties_read_as_numbers_are_the_games_integer_ones(self):
        """A property is read as a number exactly where every value it takes
        is one. In 26.3 those are the names ``BlockStateProperties`` creates
        as ``IntegerProperty`` (javap, its static initializer), each a run of
        whole numbers written plainly; a game update that adds another fails
        here by name, to be read in the jar before it is taken for one."""
        numeric: dict = {}
        for name in sorted(BLOCK_IDS):
            for key, values in properties_of(name).items():
                if all(value.isdecimal() for value in values):
                    numeric.setdefault(key, set()).add(values)
        self.assertEqual(sorted(numeric), [
            "age", "bites", "candles", "charges", "delay", "distance", "dusted",
            "eggs", "flower_amount", "hatch", "honey_level", "hydration", "layers",
            "level", "moisture", "note", "pickles", "power", "rotation",
            "segment_amount", "stage"])
        for key, runs in sorted(numeric.items()):
            for values in sorted(runs):
                numbers = [int(value) for value in values]
                with self.subTest(property=key, values=values):
                    self.assertEqual(numbers, list(range(numbers[0], numbers[-1] + 1)))
                    self.assertEqual([str(number) for number in numbers], list(values))

    def test_a_property_that_is_not_text_is_refused_naming_it(self):
        """A ``(name, properties)`` pair can hold a number or a bool where a
        chunk holds text. The game reads a value it cannot read as the
        block's default, so ``{"delay": 3}`` would be a repeater at delay 1
        and ``{"powered": True}`` a lever off: another block than the one
        meant, which ``check_state`` refuses too."""
        for block, named in (
                (("minecraft:repeater", {"delay": 3, "facing": "east"}),
                 "minecraft:repeater[delay=3]: 3 is an int, not text"),
                (("minecraft:lever", {"face": "floor", "powered": True}),
                 "minecraft:lever[powered=True]: True is a bool, not text"),
                (("stone", {"lit": None}), "stone[lit=None]: None is a NoneType"),
                (("minecraft:nonesuch", {"a": 1.5}), "1.5 is a float, not text"),
                (("minecraft:stone", {2: "x"}), "2 is an int, not text")):
            with self.subTest(block=block):
                with self.assertRaises(NBTError) as caught:
                    loads_as(block)
                self.assertIn(named, str(caught.exception))
        with self.assertRaises(NBTError):
            PlanView.of({(0, 0, 0): ("minecraft:repeater", {"delay": 2})})
        with self.assertRaises(NBTError):
            survey._loads_as(BlockState("minecraft:repeater", {"delay": 2}))
        self.assertEqual(loads_as(("minecraft:repeater", {"delay": "3"}))
                         .properties["delay"], "3")

    def test_a_key_the_block_does_not_have_is_dropped(self):
        self.assertEqual(loads_as("minecraft:stone[lit=true]"),
                         BlockState("minecraft:stone"))
        self.assertNotIn("bogus", loads_as("minecraft:repeater[bogus=1]").properties)

    def test_the_answer_is_complete_canonical_and_kept(self):
        for text in ("minecraft:lever[powered=true]", "redstone_wire",
                     "minecraft:stone", "minecraft:nonesuch[a=b]"):
            with self.subTest(text=text):
                found = loads_as(text)
                self.assertIs(found.canonical(), found, "complete, in name order")
                self.assertEqual(list(found.properties), sorted(found.properties))
                self.assertIs(loads_as(text), found, "kept")
                takes = properties_of(found.name) or {}
                self.assertEqual(set(found.properties), set(takes))

    def test_many_blocks_are_refused_where_one_is_wanted(self):
        with self.assertRaises(TypeError):
            loads_as(Mix([("minecraft:stone", 1), ("minecraft:andesite", 1)]))
        with self.assertRaises(TypeError):
            loads_as(Material("minecraft:bricks"))

    def test_the_two_tables_it_reads_agree(self):
        """Every block the registry gives properties has a default for
        each of them, one of the values it takes, and no other."""
        faults = []
        for name in sorted(BLOCK_IDS):
            takes = properties_of(name)
            defaults = BLOCK_DEFAULTS.get(name, {})
            if set(takes) != set(defaults):
                faults.append(f"{name}: {sorted(takes)} against {sorted(defaults)}")
            faults.extend(f"{name}: default {key}={value} is no value it takes"
                          for key, value in defaults.items()
                          if value not in takes.get(key, ()))
        self.assertEqual(faults, [])

    def test_it_agrees_with_the_older_reading_on_every_legal_state(self):
        """survey's reading before the move -- the namespace, the rename,
        air for an id the game lacks, the defaults filled -- and this one
        part only where a value is one the block does not take. Every
        block's default state, bare and namespaced, and one state per value
        of each of its properties, the rest left out, and the retired
        names: 10,001 states."""
        def older(state):
            read = _plan._game_reads(state)
            name = _current(read.name)
            if not known(name):
                return AIR
            return _plan._as_loaded(BlockState(name, read.properties))

        states = []
        for name in sorted(BLOCK_IDS):
            states += [BlockState(name), BlockState(name.partition(":")[2])]
            for key, values in properties_of(name).items():
                states += [BlockState(name, {key: value}) for value in values]
        states += [BlockState(old) for old in RENAMED]
        disagree = [(state, older(state), loads_as(state)) for state in states
                    if older(state) != loads_as(state)]
        self.assertEqual(len(states), 10001)
        self.assertEqual(disagree[:1], [], f"{len(disagree)} states disagree")
        delegated = [state for state in states
                     if survey._loads_as(state) != loads_as(state)]
        self.assertEqual(delegated[:1], [], "survey's reading is this one")

    def test_survey_reads_what_the_older_reading_kept_as_this_one_does(self):
        """Where the readings part -- a value the block does not take, a
        number written otherwise than the game writes it -- survey's
        reading is this one, and no longer the older one, which kept the
        value as given."""
        def older(state):
            return _plan._as_loaded(BlockState(_current(_plan._game_reads(state).name),
                                               state.properties))

        for text in ("minecraft:repeater[delay=9,facing=west]",
                     "minecraft:redstone_wire[power=16]",
                     "minecraft:redstone_wire[power=015]",
                     "minecraft:repeater[delay=+2]",
                     "minecraft:stone[lit=true]", "chain[axis=q]"):
            with self.subTest(state=text):
                state = BlockState.parse(text)
                self.assertEqual(survey._loads_as(state), loads_as(state))
                self.assertNotEqual(older(state), loads_as(state),
                                    "a state the two readings part on")

    def test_survey_reads_none_and_the_void_as_themselves(self):
        self.assertIsNone(survey._loads_as(None))
        self.assertIs(survey._loads_as(survey._VOID), survey._VOID)


class MovedHelperTests(unittest.TestCase):
    """The two halves the older readers held moved into _plan, one copy
    each, and answer as they did."""

    def test_one_copy_of_each(self):
        self.assertIs(survey._as_loaded, _plan._as_loaded)
        self.assertIs(light._game_reads, _plan._game_reads)
        self.assertIs(survey._game_reads, _plan._game_reads)
        for module in (survey, light):
            with open(module.__file__, encoding="utf-8") as handle:
                source = handle.read()
            self.assertNotIn("def _as_loaded", source, module.__name__)
            self.assertNotIn("def _game_reads", source, module.__name__)

    def test_they_answer_as_they_did(self):
        torch = _plan._as_loaded(BlockState("minecraft:wall_torch"))
        self.assertEqual(torch.properties, {"facing": "north"})
        stated = BlockState("minecraft:wall_torch", {"facing": "east"})
        self.assertIs(_plan._as_loaded(stated), stated)
        self.assertEqual(_plan._as_loaded(BlockState("somemod:x", {"a": "b"})),
                         BlockState("somemod:x", {"a": "b"}))
        self.assertEqual(_plan._game_reads(BlockState("stone")).name, "minecraft:stone")
        self.assertEqual(_plan._game_reads(BlockState(":stone")).name, "minecraft:stone")
        named = BlockState("somemod:stone")
        self.assertIs(_plan._game_reads(named), named)


class OverTests(_Scene):
    """A plan over a world: the plan first, the world as the game loads it,
    and what cannot be read named."""

    def setUp(self):
        super().setUp()
        self.save.set_block(1, 64, 1, "minecraft:stone")
        self.save.set_block(2, 64, 1, "minecraft:repeater[delay=2]")
        self.save.set_block(3, 64, 1, "stone")
        self.save.set_block(4, 64, 1, "minecraft:quartz_wall")

    def test_the_overlay_wins_over_the_world(self):
        view = PlanView.over(self.save, overlay={(1, 64, 1): "minecraft:glass",
                                                 (9, 64, 9): "minecraft:air"})
        self.assertEqual(view.state((1, 64, 1)), BlockState("minecraft:glass"))
        self.assertEqual(view.state((9, 64, 9)), AIR)
        self.assertTrue(view.written((1, 64, 1)))
        self.assertFalse(view.written((2, 64, 1)))
        self.assertEqual(view.cells, ((1, 64, 1), (9, 64, 9)))

    def test_a_world_cell_reads_as_the_game_loads_it(self):
        view = PlanView.over(self.save)
        self.assertEqual(
            str(view.state((2, 64, 1))),
            "minecraft:repeater[delay=2,facing=north,locked=false,powered=false]")
        self.assertEqual(view.state((3, 64, 1)), BlockState("minecraft:stone"))
        self.assertEqual(view.state((4, 64, 1)), AIR, "an id the game lacks")
        self.assertEqual(view.state((1, 64, 1)), BlockState("minecraft:stone"))
        self.assertIsNone(view.why((1, 64, 1)))

    def test_a_cell_in_a_chunk_never_generated_is_none_and_why_says_so(self):
        view = PlanView.over(self.save)
        self.assertIsNone(view.state((5, 64, 20)))
        self.assertEqual(view.why((5, 64, 20)), "chunk (0, 1) is not generated")
        laid = PlanView.over(self.save, overlay={(5, 64, 20): "minecraft:stone"})
        self.assertEqual(laid.state((5, 64, 20)), BlockState("minecraft:stone"))
        self.assertIsNone(laid.why((5, 64, 20)))

    def test_a_chunk_that_cannot_be_read_is_none_and_why_says_why(self):
        self.dim.chunk(1, 0).data = TagCompound(
            {"DataVersion": TagInt(1493), "Level": TagCompound({})})
        view = PlanView.over(self.save)
        self.assertIsNone(view.state((20, 64, 1)))
        why = view.why((20, 64, 1))
        self.assertTrue(why.startswith("chunk (1, 0) could not be read: "), why)
        self.assertIn("1493", why)
        self.assertIsNone(view.block_entity((20, 64, 1)))

    def test_past_the_world_reads_air(self):
        view = PlanView.over(self.save)
        for cell in ((1, 320, 1), (1, 1000, 1), (1, -65, 1), (1, -1000, 1)):
            with self.subTest(cell=cell):
                self.assertEqual(view.state(cell), AIR)
                self.assertIsNone(view.why(cell))

    def test_reads_are_kept(self):
        """A view is a snapshot: a cell is read from its chunk once."""
        calls = []
        original = Blocks.get

        def counted(accessor, x, y, z):
            calls.append((x, y, z))
            return original(accessor, x, y, z)

        view = PlanView.over(self.save)
        with mock.patch.object(Blocks, "get", counted):
            first = view.state((2, 64, 1))
            again = view.state((2, 64, 1))
            child = view.with_cells({(7, 64, 7): "minecraft:stone"})
            third = child.state((2, 64, 1))
        self.assertEqual(calls, [(2, 64, 1)])
        self.assertIs(again, first)
        self.assertIs(third, first)
        self.save.set_block(2, 64, 1, "minecraft:stone")
        self.assertIs(view.state((2, 64, 1)), first, "a snapshot")
        self.assertEqual(PlanView.over(self.save).state((2, 64, 1)),
                         BlockState("minecraft:stone"))

    def test_a_malformed_cell_is_refused_naming_it(self):
        view = PlanView.over(self.save)
        for cell in ((1, 2), (1.5, 64, 1), "abc", (1, 64, None), (True, 64, 1)):
            with self.subTest(cell=cell):
                with self.assertRaises(NBTError) as caught:
                    view.state(cell)
                self.assertIn(repr(cell), str(caught.exception))
        self.assertEqual(view.state([1, 64, 1]), BlockState("minecraft:stone"))
        self.assertEqual(view.state((TagInt(1), TagInt(64), TagInt(1))),
                         BlockState("minecraft:stone"))

    def test_what_the_view_is(self):
        view = PlanView.over(self.save, overlay={(1, 64, 1): "minecraft:glass"},
                             block_entities=None)
        self.assertIs(view.save, self.save)
        self.assertEqual(view.dimension, OVERWORLD)
        self.assertEqual(view.flags, VANILLA_FLAGS)
        self.assertFalse(view.experimental)
        self.assertEqual(
            repr(view), f"<PlanView over {self.save.path} {OVERWORLD}, "
                        f"1 planned cell, 0 block entities, 0 entities>")

    def test_a_plan_of_many_blocks_or_a_hole_is_refused(self):
        for block in (Mix([("minecraft:stone", 1), ("minecraft:andesite", 1)]),
                      Material("minecraft:bricks")):
            with self.subTest(block=block):
                with self.assertRaises(TypeError):
                    PlanView.over(self.save, overlay={(1, 64, 1): block})
        for block in ("minecraft:structure_void", "structure_void"):
            with self.subTest(block=block):
                with self.assertRaises(NBTError) as caught:
                    PlanView.over(self.save, overlay={(1, 64, 1): block,
                                                      (2, 64, 2): block})
                self.assertIn("(1, 64, 1), (2, 64, 2)", str(caught.exception))
                self.assertIn("a paste's hole", str(caught.exception))

    def test_a_save_with_nothing_loaded_is_refused(self):
        with self.assertRaises(NBTError) as caught:
            PlanView.over(MinecraftSave(self.dir))
        self.assertIn("nothing is loaded", str(caught.exception))
        with self.assertRaises(NBTError):
            PlanView.over(self.save, paste="no")

    def test_with_cells_lays_more_and_leaves_the_view_it_came_from(self):
        view = PlanView.over(self.save, overlay={(1, 64, 1): "minecraft:glass"})
        child = view.with_cells({(1, 64, 1): "minecraft:dirt",
                                 (2, 64, 1): "minecraft:repeater[delay=4]"})
        self.assertEqual(child.state((1, 64, 1)), BlockState("minecraft:dirt"))
        self.assertEqual(child.state((2, 64, 1)).properties["delay"], "4")
        self.assertEqual(child.cells, ((1, 64, 1), (2, 64, 1)))
        self.assertEqual(view.state((1, 64, 1)), BlockState("minecraft:glass"))
        self.assertEqual(view.cells, ((1, 64, 1),))
        self.assertEqual((child.save, child.dimension, child.flags),
                         (view.save, view.dimension, view.flags))
        with self.assertRaises(NBTError):
            view.with_cells({(3, 64, 3): "minecraft:structure_void"})
        with self.assertRaises(TypeError):
            view.with_cells({(3, 64, 3): Material("minecraft:bricks")})


class BlockEntityTests(_Scene):
    """The block entity a cell holds once the plan is written: the paste
    clears the world's under every cell it writes."""

    def setUp(self):
        super().setUp()
        self.save.set_block(3, 64, 3, "minecraft:chest[facing=north,type=single,"
                                      "waterlogged=false]")
        self.save.set_block(5, 64, 3, "minecraft:furnace")
        self.chest = _tile("minecraft:chest", 3, 64, 3, Items=TagList())
        self.furnace = _tile("furnace", 5, 64, 3)
        self.dim.chunk(0, 0).data["block_entities"] = TagList(
            [self.chest, self.furnace], element_type=TAG_COMPOUND)

    def test_the_worlds_where_nothing_is_laid(self):
        view = PlanView.over(self.save, overlay={(9, 64, 9): "minecraft:stone"})
        self.assertIs(view.block_entity((3, 64, 3)), self.chest)
        self.assertIs(view.block_entity((5, 64, 3)), self.furnace)
        self.assertIsNone(view.block_entity((4, 64, 3)))

    def test_the_plans_where_it_writes_one(self):
        planned = TagCompound({"id": TagString("minecraft:chest")})
        view = PlanView.over(self.save,
                             overlay={(3, 64, 3): "minecraft:chest[facing=east]"},
                             block_entities={(3, 64, 3): planned})
        self.assertIs(view.block_entity((3, 64, 3)), planned)
        self.assertIn("1 block entity", repr(view))

    def test_the_paste_clears_the_worlds_under_an_overlay_cell(self):
        view = PlanView.over(self.save, overlay={(3, 64, 3): "minecraft:chest",
                                                 (5, 64, 3): "minecraft:air"})
        self.assertIsNone(view.block_entity((3, 64, 3)))
        self.assertIsNone(view.block_entity((5, 64, 3)))

    def test_a_set_keeps_one_under_a_block_of_the_same_type(self):
        same = PlanView.over(self.save, paste=False,
                             overlay={(3, 64, 3): "minecraft:chest[facing=east]",
                                      (5, 64, 3): "minecraft:furnace[lit=true]"})
        self.assertIs(same.block_entity((3, 64, 3)), self.chest)
        self.assertIs(same.block_entity((5, 64, 3)), self.furnace,
                      "a bare type is minecraft's")
        other = PlanView.over(self.save, paste=False,
                              overlay={(3, 64, 3): "minecraft:barrel",
                                       (5, 64, 3): "minecraft:stone"})
        self.assertIsNone(other.block_entity((3, 64, 3)), "another type")
        self.assertIsNone(other.block_entity((5, 64, 3)), "no block entity")

    def test_one_at_a_cell_the_plan_does_not_write_is_refused(self):
        with self.assertRaises(NBTError) as caught:
            PlanView.over(self.save, overlay={(3, 64, 3): "minecraft:chest"},
                          block_entities={(4, 64, 3): TagCompound()})
        self.assertIn("a block entity at (4, 64, 3) where the plan writes no "
                      "block", str(caught.exception))
        with self.assertRaises(NBTError):
            PlanView.over(self.save, overlay={(3, 64, 3): "minecraft:chest"},
                          block_entities={(3, 64, 3): {"id": "minecraft:chest"}})

    def test_a_view_made_from_another_keeps_its_answers(self):
        planned = TagCompound({"id": TagString("minecraft:chest")})
        view = PlanView.over(self.save, overlay={(3, 64, 3): "minecraft:chest"},
                             block_entities={(3, 64, 3): planned})
        child = view.with_cells({(3, 64, 3): "minecraft:chest[facing=west]",
                                 (5, 64, 3): "minecraft:furnace[lit=true]"})
        self.assertIs(child.block_entity((3, 64, 3)), planned)
        self.assertIs(child.block_entity((5, 64, 3)), self.furnace)
        self.assertTrue(child.written((5, 64, 3)))

    def test_where_nothing_is_read_there_is_none(self):
        view = PlanView.over(self.save)
        self.assertIsNone(view.block_entity((5, 64, 20)))

    def test_of_two_at_one_cell_the_later_stands(self):
        """The game's chunk load keys block entities by position, so the
        later of two stored at one cell replaces the earlier."""
        later = _tile("minecraft:chest", 3, 64, 3, CustomName=TagString("later"))
        self.dim.chunk(0, 0).data["block_entities"] = TagList(
            [self.chest, later, self.furnace], element_type=TAG_COMPOUND)
        view = PlanView.over(self.save)
        self.assertIs(view.block_entity((3, 64, 3)), later)
        self.assertIs(view.block_entity((5, 64, 3)), self.furnace)

    def test_storage_that_is_no_list_is_refused(self):
        self.dim.chunk(0, 0).data["block_entities"] = TagCompound()
        with self.assertRaises(NBTError) as caught:
            PlanView.over(self.save).block_entity((3, 64, 3))
        self.assertIn("chunk (0, 0)", str(caught.exception))

    def test_a_chunk_saved_by_1_17_keeps_them_under_its_level(self):
        directory = tempfile.mkdtemp(prefix="plan-view-legacy-")
        self.addCleanup(shutil.rmtree, directory, ignore_errors=True)
        region_dir = os.path.join(directory, "dimensions", "minecraft",
                                  "overworld", "region")
        os.makedirs(region_dir)
        shutil.copyfile(LEGACY_REGION,
                        os.path.join(region_dir, os.path.basename(LEGACY_REGION)))
        shutil.copyfile(LEGACY_LEVEL_DAT, os.path.join(directory, "level.dat"))
        save = MinecraftSave.load(directory, dimensions=[OVERWORLD])
        terrain = save.dimension(OVERWORLD).chunk(170, -29)
        tile = _tile("minecraft:chest", 2725, 70, -460)
        terrain.data["Level"]["TileEntities"] = TagList([tile],
                                                        element_type=TAG_COMPOUND)
        view = PlanView.over(save)
        self.assertTrue(save.dimension(OVERWORLD).blocks(170, -29).legacy)
        self.assertIs(view.block_entity((2725, 70, -460)), tile)
        self.assertIsNotNone(view.state((2725, 70, -460)))


class EntityTests(_Scene):
    """The plan's entities in a box, then the world's; storage that cannot
    be read refuses rather than answering with nobody."""

    def setUp(self):
        super().setUp()
        self.assertTrue(self.save.spawn_entity("minecraft:pig", 4.5, 64.0, 4.5))
        self.assertTrue(self.save.spawn_entity("minecraft:cow", 20.5, 64.0, 4.5))

    def test_the_plans_in_the_box_then_the_worlds(self):
        sheep = _entity("minecraft:sheep", 6.25, 64.0, 2.75)
        away = _entity("minecraft:goat", 40.0, 64.0, 2.0)
        edge = _entity("minecraft:cat", -0.25, 64.0, 2.0)
        view = PlanView.over(self.save, entities=[sheep, away, edge])
        found = view.entities((0, 60, 0), (15, 70, 15))
        self.assertEqual([entry[0] for entry in found],
                         ["minecraft:sheep", "minecraft:pig"])
        self.assertIs(found[0][4], sheep)
        self.assertEqual(found[0][1:4], (6.25, 64.0, 2.75))
        self.assertEqual([entry[0] for entry in view.entities((-1, 60, 0), (0, 70, 3))],
                         ["minecraft:cat"], "a Pos is floored")
        self.assertEqual([entry[0] for entry in view.entities((31, 70, 15), (16, 60, 0))],
                         ["minecraft:cow"], "corners in any order")
        self.assertIn("3 entities", repr(view))

    def test_unreadable_entity_storage_is_refused_naming_it(self):
        self.dim.entity_chunk(0, 0).data["Entities"] = TagCompound()
        view = PlanView.over(self.save)
        with self.assertRaises(NBTError) as caught:
            view.entities((0, 60, 0), (31, 70, 15))
        self.assertIn("chunk (0, 0)", str(caught.exception))
        self.assertEqual(len(view.entities((16, 60, 0), (31, 70, 15))), 1)

    def test_an_entity_with_no_id_or_no_place_is_refused(self):
        bad = [TagCompound({"Pos": _entity("x", 1, 2, 3)["Pos"]}),
               TagCompound({"id": TagString("minecraft:pig")}),
               _entity("minecraft:pig", 1, 2, 3) | {"Pos": TagList([TagDouble(1)])},
               _entity("minecraft:pig", math.nan, 2, 3),
               "minecraft:pig"]
        for entity in bad:
            with self.subTest(entity=entity):
                with self.assertRaises(NBTError):
                    PlanView.over(self.save, entities=[entity])
        with self.assertRaises(NBTError):
            PlanView.over(self.save, entities=_entity("minecraft:pig", 1, 2, 3))

    def test_a_plan_alone_answers_its_own(self):
        pig = _entity("minecraft:pig", 1.5, 0.0, 1.5)
        view = PlanView.of({(1, 0, 1): "minecraft:stone"}, entities=[pig])
        self.assertEqual(view.entities((0, 0, 0), (2, 2, 2)),
                         (("minecraft:pig", 1.5, 0.0, 1.5, pig),))
        self.assertEqual(view.entities((5, 0, 5), (6, 1, 6)), ())


class FlagTests(unittest.TestCase):
    """What level.dat turns on: the experimental redstone is a world the
    model does not follow, so it must be read and never guessed."""

    @staticmethod
    def flags(**data):
        root = TagCompound({"Data": TagCompound(data)})
        return read_flags(types.SimpleNamespace(level=types.SimpleNamespace(root=root)))

    def test_both_fixture_worlds_are_vanilla(self):
        for path in (FIXTURE_LEVEL_DAT, MODERN_LEVEL_DAT):
            with self.subTest(path=path):
                flags = read_flags(types.SimpleNamespace(level=NBT.load(path)))
                self.assertEqual(flags.features, VANILLA_FLAGS.features)
                self.assertEqual(flags.packs_enabled, ("vanilla",))
                self.assertEqual(flags.packs_disabled, (
                    "minecart_improvements", "redstone_experiments", "trade_rebalance"))
                self.assertEqual(flags.experiments, frozenset())
                self.assertFalse(flags.experimental)

    def test_a_world_that_names_none_is_vanilla(self):
        self.assertEqual(self.flags(), VANILLA_FLAGS)
        self.assertEqual(VANILLA_FLAGS, WorldFlags(frozenset({"minecraft:vanilla"}),
                                                   ("vanilla",), ()))
        self.assertEqual(self.flags(DataPacks=TagCompound()), VANILLA_FLAGS)

    def test_the_experimental_feature_is_experimental(self):
        flags = self.flags(enabled_features=_strings(
            "minecraft:vanilla", "minecraft:redstone_experiments"))
        self.assertTrue(flags.experimental)
        self.assertEqual(flags.experiments, frozenset({"redstone_experiments"}))
        bare = self.flags(enabled_features=_strings("vanilla", "redstone_experiments"))
        self.assertTrue(bare.experimental, "the game parses a bare id as minecraft's")
        self.assertEqual(bare.features, flags.features)

    def test_flags_made_by_hand_read_a_bare_feature_as_the_game_does(self):
        """``WorldFlags`` built by hand, as ``PlanView.of(flags=)`` takes
        them, are read by the same rule as ``level.dat``'s: a feature with
        no namespace, or an empty one, is minecraft's."""
        for feature in ("redstone_experiments", ":redstone_experiments",
                        "minecraft:redstone_experiments"):
            with self.subTest(feature=feature):
                flags = WorldFlags(frozenset({feature}), ("vanilla",), ())
                self.assertEqual(flags.experiments, frozenset({"redstone_experiments"}))
                self.assertTrue(flags.experimental)
                self.assertTrue(PlanView.of({}, flags=flags).experimental)
        other = WorldFlags(frozenset({"somemod:redstone_experiments"}), ("vanilla",), ())
        self.assertFalse(other.experimental, "another namespace's flag is not the game's")

    def test_the_experimental_pack_alone_is_experimental(self):
        flags = self.flags(DataPacks=TagCompound(
            {"Enabled": _strings("vanilla", "redstone_experiments"),
             "Disabled": _strings()}))
        self.assertTrue(flags.experimental)
        self.assertEqual(flags.features, VANILLA_FLAGS.features)

    def test_minecart_improvements_is_an_experiment_and_not_the_redstone_one(self):
        for flags in (self.flags(enabled_features=_strings(
                          "minecraft:vanilla", "minecraft:minecart_improvements")),
                      self.flags(DataPacks=TagCompound(
                          {"Enabled": _strings("vanilla", "minecart_improvements")}))):
            self.assertEqual(flags.experiments, frozenset({"minecart_improvements"}))
            self.assertFalse(flags.experimental)

    def test_a_wrong_tag_is_refused_naming_its_key(self):
        cases = {
            "Data.enabled_features": {"enabled_features": TagString("minecraft:vanilla")},
            "Data.DataPacks": {"DataPacks": _strings("vanilla")},
            "Data.DataPacks.Enabled": {"DataPacks": TagCompound({"Enabled": TagInt(1)})},
            "Data.DataPacks.Disabled": {"DataPacks": TagCompound(
                {"Disabled": TagList([TagInt(1)], element_type=TAG_INT)})},
        }
        for key, data in cases.items():
            with self.subTest(key=key):
                with self.assertRaises(NBTError) as caught:
                    self.flags(**data)
                self.assertIn(f"level.dat's {key} is a ", str(caught.exception))
        for root in (TagCompound(), TagCompound({"Data": TagInt(3)})):
            with self.assertRaises(NBTError) as caught:
                read_flags(types.SimpleNamespace(level=types.SimpleNamespace(root=root)))
            self.assertIn("Data", str(caught.exception))

    def test_a_save_with_nothing_loaded_is_refused(self):
        with self.assertRaises(NBTError) as caught:
            read_flags(MinecraftSave(tempfile.gettempdir()))
        self.assertIn("nothing is loaded", str(caught.exception))

    def test_a_view_reads_its_worlds_flags_once(self):
        directory = tempfile.mkdtemp(prefix="plan-view-flags-")
        self.addCleanup(shutil.rmtree, directory, ignore_errors=True)
        make_save(directory, [(0, 0)])
        save = MinecraftSave.load(directory)
        data = save.level.root["Data"]
        data["enabled_features"] = _strings("minecraft:vanilla",
                                            "minecraft:redstone_experiments")
        view = PlanView.over(save)
        self.assertTrue(view.experimental)
        self.assertEqual(view.flags.experiments, frozenset({"redstone_experiments"}))
        del data["enabled_features"]
        self.assertTrue(view.experimental, "read once, when the view was made")
        self.assertFalse(PlanView.over(save).experimental)


class OfTests(unittest.TestCase):
    """A plan alone: no world, and every cell outside it air or unread."""

    def test_elsewhere_is_air_unless_told(self):
        view = PlanView.of({(0, 0, 0): "minecraft:stone"})
        self.assertEqual(view.state((0, 0, 0)), BlockState("minecraft:stone"))
        self.assertEqual(view.state((5, -70, 5)), AIR)
        self.assertIsNone(view.why((5, -70, 5)))
        stone = PlanView.of({}, elsewhere="stone")
        self.assertEqual(stone.state((1, 1, 1)), BlockState("minecraft:stone"))

    def test_elsewhere_none_reads_nothing_outside_the_plan(self):
        view = PlanView.of({(0, 0, 0): "minecraft:stone"}, elsewhere=None)
        self.assertIsNone(view.state((1, 0, 0)))
        self.assertIn("not in the plan", view.why((1, 0, 0)))
        self.assertIsNone(view.why((0, 0, 0)))
        child = view.with_cells({(1, 0, 0): "minecraft:dirt"})
        self.assertEqual(child.state((1, 0, 0)), BlockState("minecraft:dirt"))
        self.assertIsNone(child.state((2, 0, 0)))

    def test_states_are_read_as_the_game_loads_them(self):
        view = PlanView.of({(0, 0, 0): "repeater[delay=7]", (1, 0, 0): ("lever", None)})
        self.assertEqual(
            str(view.state((0, 0, 0))),
            "minecraft:repeater[delay=1,facing=north,locked=false,powered=false]")
        self.assertEqual(view.state((1, 0, 0)).properties["face"], "wall")

    def test_what_a_plan_alone_is(self):
        view = PlanView.of({(0, 0, 0): "minecraft:stone", (2, 0, 0): "minecraft:dirt"})
        self.assertEqual(repr(view), "<PlanView of 2 cells>")
        self.assertIsNone(view.save)
        self.assertIsNone(view.dimension)
        self.assertEqual(view.flags, VANILLA_FLAGS)
        self.assertFalse(view.experimental)
        self.assertEqual(view.cells, ((0, 0, 0), (2, 0, 0)))
        self.assertIsNone(view.block_entity((0, 0, 0)))
        self.assertEqual(view.entities((0, 0, 0), (9, 9, 9)), ())
        experimental = WorldFlags(frozenset({"minecraft:vanilla"}),
                                  ("vanilla", "redstone_experiments"), ())
        self.assertTrue(PlanView.of({}, flags=experimental).experimental)

    def test_a_cell_laid_later_keeps_the_plans_block_entity(self):
        tile = TagCompound({"id": TagString("minecraft:chest")})
        view = PlanView.of({(0, 0, 0): "minecraft:chest"},
                           block_entities={(0, 0, 0): tile})
        child = view.with_cells({(0, 0, 0): "minecraft:chest[facing=east]"})
        self.assertIs(child.block_entity((0, 0, 0)), tile)
        self.assertIs(view.block_entity((0, 0, 0)), tile)

    def test_refusals(self):
        for cells in ({(0, 0, 0): Mix([("minecraft:stone", 1), ("minecraft:dirt", 1)])},
                      {(0, 0, 0): Material("minecraft:bricks")}):
            with self.assertRaises(TypeError):
                PlanView.of(cells)
        with self.assertRaises(NBTError):
            PlanView.of({(0, 0, 0): "minecraft:structure_void"})
        with self.assertRaises(TypeError):
            PlanView.of({}, elsewhere=Material("minecraft:bricks"))
        for elsewhere in (42, "[[[", ("minecraft:stone",), "structure_void"):
            with self.subTest(elsewhere=elsewhere):
                with self.assertRaises(NBTError):
                    PlanView.of({}, elsewhere=elsewhere)
        with self.assertRaises(NBTError):
            PlanView.of({}, flags=("minecraft:vanilla",))
        with self.assertRaises(NBTError):
            PlanView.of({}, block_entities={(0, 0, 0): TagCompound()})
        for cells in ([(0, 0, 0)], "minecraft:stone"):
            with self.assertRaises(NBTError) as caught:
                PlanView.of(cells)
            self.assertIn("a plan is a mapping of cells to blocks", str(caught.exception))
        with self.assertRaises(NBTError):
            PlanView.of({(0, 0, 0): "minecraft:chest"},
                        block_entities=[TagCompound()])


class ImportTests(unittest.TestCase):
    """The plan reader stands below every reader that uses it: it imports
    nothing from the signal model, survey, light, the builders or
    geometry, and blockinfo only at first use. The plan-entry reader it
    re-exports is a leaf of its own (``_plan_entry``), which geometry and
    blockinfo import instead, so neither is pulled above it."""

    def test_it_imports_only_what_stands_below_it(self):
        with open(_plan.__file__, encoding="utf-8") as handle:
            tree = ast.parse(handle.read())
        found, late = set(), set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.level:
                found.add("." * node.level + (node.module or ""))
        for node in tree.body:
            for inner in ast.walk(node) if isinstance(node, (ast.FunctionDef, ast.ClassDef)) else ():
                if isinstance(inner, ast.ImportFrom) and inner.level:
                    late.add("." * inner.level + (inner.module or ""))
        self.assertLessEqual(found, {"..blocks", "..block_defaults", "..nbt",
                                     ".block_facts", ".block_registry", ".errors",
                                     "..schem.structure", ".blockinfo",
                                     "._plan_entry"})
        self.assertEqual(late, {".blockinfo"})

    def test_the_plan_entry_reader_is_a_leaf(self):
        """``_plan_entry`` reads a plan's blocks with nothing of craft under
        it -- the lower tier's ``BlockState`` alone -- so geometry and
        blockinfo can stand on it and stay leaves."""
        from heaton_voxel.craft import _plan_entry

        with open(_plan_entry.__file__, encoding="utf-8") as handle:
            tree = ast.parse(handle.read())
        found = {"." * node.level + (node.module or "") for node in ast.walk(tree)
                 if isinstance(node, ast.ImportFrom) and node.level}
        absolute = {alias.name for node in ast.walk(tree)
                    if isinstance(node, ast.Import) for alias in node.names}
        self.assertEqual(found, {"..blocks"})
        self.assertEqual(absolute, set())
        for name in ("as_state", "read_overlay", "refuse_many"):
            self.assertIs(getattr(_plan, name), getattr(_plan_entry, name), name)


if __name__ == "__main__":
    unittest.main()
