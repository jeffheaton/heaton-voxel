"""PlanView: a plan laid over the world, read as the game would load it.

Every reader the machine program adds -- the signal model, the writer's
checks, the text view -- reads cells through one view, so the rules it
answers by are held here: a block as the game loads it (``loads_as``, the
one rule survey and light each held half of), the world under a plan and
what cannot be read of it, block entities by the paste's rule, what a
container holds as the game loads it (``stored_items``) and the DataVersion
of the chunk it stands in, entities, and what ``level.dat`` turns on.
What a container holds is held to the game twice: rule by rule on
hand-written block entities, and over every container the game loaded and
saved in ``fixtures/contents.json`` (``tools/probe_contents.py``) and what
a comparator read of each, where the values of ``craft.contents``
(``Contents.read``) read the same stacks.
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
    FIXTURE_REGION,
    LEGACY_LEVEL_DAT,
    LEGACY_REGION,
    MODERN_LEVEL_DAT,
    MODERN_REGION,
    contents_cases,
)
from heaton_voxel.blocks import Blocks, BlockState
from heaton_voxel.nbt import (
    COMPRESSION_GZIP,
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
    TagLong,
    TagString,
)
from heaton_voxel.snbt import parse_snbt
from heaton_voxel.world import OVERWORLD, MinecraftSave
from heaton_voxel.craft import _plan, contents, item_registry, light, motion, redstone
from heaton_voxel.craft._plan import (
    VANILLA_FLAGS,
    PlanView,
    StoredItems,
    StoredStack,
    WorldFlags,
    loads_as,
    read_flags,
    stored_items,
)
from heaton_voxel.craft.block_facts import block_entity_of, known
from heaton_voxel.craft.block_registry import BLOCK_IDS, properties_of
from heaton_voxel.craft.blockinfo import RENAMED, _current
from heaton_voxel.craft.redstone import container_strength
from heaton_voxel.craft.style import Material, Mix
from heaton_voxel.block_defaults import BLOCK_DEFAULTS
from tests.machine_scene import MachineSceneCase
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
        names: 10,249 states in 26.4."""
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
        self.assertEqual(len(states), 10249)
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


class BlockEntityWhyTests(_Scene):
    """Why the block entity a view answers at a cell is not read
    (``block_entity_why``), so that a ``None`` there is never taken for the
    fresh block entity the game makes where none is stored: what stands
    under the plan is answered there -- at a cell the plan does not lay,
    under a block a set lays that holds a block entity with none of the
    plan's, and at a cell a view made by ``with_cells`` lays -- and the
    world's chunk there is not read, or a plan alone reads nothing there.
    Wherever the answer is read, there is no why. The scene's chunk (5, 5)
    is never generated. The words are this library's own text."""

    CHEST = "minecraft:chest[facing=north,type=single,waterlogged=false]"
    COMPARATOR = "minecraft:comparator[facing=north,mode=compare,powered=true]"
    FAR = (80, 64, 80)
    NOT_KNOWN = ("what the block entity at (80, 64, 80) holds is not read: the "
                 "plan keeps the world's there, and chunk (5, 5) is not "
                 "generated")

    def setUp(self):
        super().setUp()
        self.save.set_block(3, 64, 3, self.CHEST)
        self.save.set_block(4, 64, 3, self.COMPARATOR)
        self.chest = _tile("minecraft:chest", 3, 64, 3, Items=TagList())
        self.comparator = _tile("minecraft:comparator", 4, 64, 3,
                                OutputSignal=TagInt(7))
        self.dim.chunk(0, 0).data["block_entities"] = TagList(
            [self.chest, self.comparator], element_type=TAG_COMPOUND)

    def test_the_worlds_in_a_chunk_not_read_is_not_read(self):
        """A set (``paste=False``) keeps the world's block entity under the
        plan's block, and a view made by ``with_cells`` keeps the one its
        view answered under a cell it lays: where the world's chunk is not
        read, whether one is stored there is not known."""
        kept = PlanView.over(self.save, overlay={self.FAR: self.COMPARATOR},
                             paste=False)
        laid = PlanView.over(self.save).with_cells({self.FAR: self.COMPARATOR})
        for name, view in (("set", kept), ("laid", laid)):
            with self.subTest(view=name):
                self.assertEqual(view.state(self.FAR).name, "minecraft:comparator")
                self.assertIsNone(view.block_entity(self.FAR))
                self.assertEqual(view.block_entity_why(self.FAR), self.NOT_KNOWN)

    def test_a_cell_no_plan_lays_names_its_chunks_reason(self):
        view = PlanView.over(self.save)
        self.assertIsNone(view.block_entity((80, 64, 81)))
        self.assertEqual(view.why((80, 64, 81)), "chunk (5, 5) is not generated")
        self.assertEqual(view.block_entity_why((80, 64, 81)),
                         "what the block entity at (80, 64, 81) holds is not "
                         "read: chunk (5, 5) is not generated")

    def test_a_chunk_that_cannot_be_read_is_named_as_why_names_it(self):
        self.dim.chunk(1, 0).data = TagCompound(
            {"DataVersion": TagInt(1493), "Level": TagCompound({})})
        kept = PlanView.over(self.save, overlay={(20, 64, 1): self.COMPARATOR},
                             paste=False)
        reason = kept.why((20, 64, 2))
        self.assertTrue(reason.startswith("chunk (1, 0) could not be read: "),
                        reason)
        self.assertEqual(kept.block_entity_why((20, 64, 1)),
                         "what the block entity at (20, 64, 1) holds is not "
                         "read: the plan keeps the world's there, and " + reason)

    def test_wherever_the_answer_is_read_there_is_no_why(self):
        """The plan's own block entity, or none where a paste clears the
        world's or a set lays a block that holds none, its chunk read or
        not; the world's from a chunk that was read, stored or not, past
        the world's top too; and a view made by ``with_cells`` keeps
        whichever of those its view answered."""
        planned = TagCompound({"id": TagString("minecraft:comparator"),
                               "OutputSignal": TagInt(3)})
        pasted = PlanView.over(self.save, overlay={
            self.FAR: self.COMPARATOR, (80, 64, 81): self.COMPARATOR,
            (4, 64, 3): self.COMPARATOR}, block_entities={(80, 64, 81): planned})
        given = PlanView.over(self.save, paste=False,
                              overlay={self.FAR: self.COMPARATOR},
                              block_entities={self.FAR: planned})
        holding_none = PlanView.over(self.save, paste=False, overlay={
            self.FAR: "minecraft:stone", (4, 64, 3): "minecraft:stone"})
        kept = PlanView.over(self.save, paste=False, overlay={
            (3, 64, 3): self.CHEST, (4, 64, 3): self.COMPARATOR,
            (5, 64, 3): self.CHEST})
        world = PlanView.over(self.save)
        answers = (
            ("pasted", pasted, self.FAR, None),
            ("pasted", pasted, (80, 64, 81), planned),
            ("pasted", pasted, (4, 64, 3), None),
            ("given", given, self.FAR, planned),
            ("holding none", holding_none, self.FAR, None),
            ("holding none", holding_none, (4, 64, 3), None),
            ("kept", kept, (3, 64, 3), self.chest),
            ("kept", kept, (4, 64, 3), self.comparator),
            ("kept", kept, (5, 64, 3), None),
            ("world", world, (3, 64, 3), self.chest),
            ("world", world, (4, 64, 3), self.comparator),
            ("world", world, (5, 64, 3), None),
            ("world", world, (3, 400, 3), None),
        )
        for name, view, cell, expected in answers:
            laid = view.with_cells({cell: view.state(cell)})
            for asked, how in ((view, name), (laid, f"{name}, laid again")):
                with self.subTest(view=how, cell=cell):
                    self.assertIs(asked.block_entity(cell), expected)
                    self.assertIsNone(asked.block_entity_why(cell))

    def test_a_plan_alone_told_to_read_nothing_else_says_so(self):
        """``elsewhere=None``: outside its plan a plan alone reads nothing,
        so the block entity there is not read either, and a view made by
        ``with_cells`` keeps that under a cell it lays; with an
        ``elsewhere`` block every answer is read."""
        alone = PlanView.of({(0, 0, 0): self.COMPARATOR}, elsewhere=None)
        self.assertIsNone(alone.block_entity_why((0, 0, 0)))
        self.assertEqual(alone.block_entity_why((1, 0, 0)),
                         "what the block entity at (1, 0, 0) holds is not read: "
                         "(1, 0, 0) is not in the plan, and a view of a plan "
                         "alone reads nothing else")
        child = alone.with_cells({(0, 0, 0): self.COMPARATOR,
                                  (1, 0, 0): self.COMPARATOR})
        self.assertIsNone(child.block_entity_why((0, 0, 0)))
        self.assertIsNone(child.block_entity((1, 0, 0)))
        self.assertEqual(child.block_entity_why((1, 0, 0)),
                         "what the block entity at (1, 0, 0) holds is not read: "
                         "the plan keeps what stands there, and a view of a "
                         "plan alone reads nothing outside the plan it was "
                         "made with")
        air = PlanView.of({(0, 0, 0): self.COMPARATOR})
        for name, view in (("alone", air),
                           ("laid", air.with_cells({(1, 0, 0): self.COMPARATOR}))):
            for cell in ((0, 0, 0), (1, 0, 0), (9, -70, 9)):
                with self.subTest(view=name, cell=cell):
                    self.assertIsNone(view.block_entity_why(cell))

    def test_what_a_container_holds_is_not_read_in_the_same_words(self):
        """``stored_items`` reads a container whose block entity is not read
        as not read, in ``block_entity_why``'s words, and as the fresh
        empty one wherever that says nothing."""
        kept = PlanView.over(self.save, overlay={self.FAR: self.CHEST},
                             paste=False)
        self.assertEqual(kept.stored_items(self.FAR), StoredItems(
            27, (), (), (kept.block_entity_why(self.FAR),)))
        alone = PlanView.of({}, elsewhere=None).with_cells({(1, 0, 0): self.CHEST})
        self.assertEqual(alone.stored_items((1, 0, 0)), StoredItems(
            27, (), (), (alone.block_entity_why((1, 0, 0)),)))
        pasted = PlanView.over(self.save, overlay={self.FAR: self.CHEST})
        self.assertIsNone(pasted.block_entity_why(self.FAR))
        self.assertEqual(pasted.stored_items(self.FAR), StoredItems(27, (), (), ()))

    def test_a_malformed_cell_is_refused(self):
        for name, view in (("over", PlanView.over(self.save)),
                           ("of", PlanView.of({}, elsewhere=None))):
            for cell in ((1, 2), "cell", (1.0, 2, 3)):
                with self.subTest(view=name, cell=cell):
                    with self.assertRaises(NBTError):
                        view.block_entity_why(cell)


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


#: The words for a container in a chunk at a DataVersion the item registry
#: was not read at: this library's own text.
def _unprobed(version) -> str:
    return (f"a container in a chunk at DataVersion {version}: stored items "
            f"are read only at 4903 (26.2), 5023 (26.3), 5136 (26.4), 5141 (26.4.1)")


#: The words for a stack stored in the form before item components: this
#: library's own text.
LEGACY = ("entry 0 is an item stack stored as before 1.20.5 (Count, tag), "
          "which the game's own fixer reads, not this model")

#: The words for a block entity with a loot table: this library's own text.
LOOT = ("it rolls its items from the loot table "
        "minecraft:chests/simple_dungeon the first time anything reads it in "
        "the game, which no rule here follows")


class StoredItemsTests(unittest.TestCase):
    """What a container holds, as the game loads it: each rule of
    ``ContainerHelper.loadAllItems`` and the stack codec, on hand-written
    block entities; and the vendored half, every container the game loaded
    and saved in ``fixtures/contents.json``, read as the game read it.

    A row the game answered names its vendored case and expects the game's
    answer: a hand case of ``fixtures/redstone.json``, what a comparator
    read of the block entity the game loaded, or a witness or a stack of
    ``fixtures/contents.json``, what the game loaded and saved; a row read
    off the jar expects the bytecode's (javap, 26.3); a stack's default
    size is the generated item registry's, which the game's own components
    gave; and a row nothing here has asked the game about expects ``unread``,
    refused rather than guessed. Which block entity type loads what,
    ``Items`` or a key of its own, after a loot table or not, is read off
    each type's ``loadAdditional`` (javap, 26.3 and 26.2). The ``dropped``
    and ``unread`` words are this library's own text, pinned here as its
    words, never as the game's.
    """

    def read(self, snbt, slots=5, data_version=None) -> StoredItems:
        return stored_items(parse_snbt(snbt), slots=slots,
                            data_version=data_version)

    def stacks(self, snbt, slots=5) -> tuple:
        """The stacks a block entity holds, holding it to being read."""
        found = self.read(snbt, slots)
        self.assertEqual((found.slots, found.unread), (slots, ()), snbt)
        return found.stacks

    def unread(self, snbt, slots=5) -> tuple:
        """Why a block entity is not read, holding it to saying nothing
        else: no stack and no drop."""
        found = self.read(snbt, slots)
        self.assertEqual((found.slots, found.stacks, found.dropped),
                         (slots, (), ()), snbt)
        self.assertNotEqual(found.unread, (), snbt)
        return found.unread

    def test_a_container_that_stores_no_items_holds_none(self):
        """Bytecode: ``listOrEmpty("Items", ...)`` reads a list left out as
        empty (``ContainerHelper.loadAllItems``, 0-63); and a block entity
        the game makes fresh holds nothing, at any version."""
        for snbt in ('{id:"minecraft:hopper"}', "{Items:[]}", "{}"):
            with self.subTest(snbt=snbt):
                self.assertEqual(self.read(snbt), StoredItems(5, (), (), ()))
        for version in (None, 4903, 5023, 4671):
            with self.subTest(version=version):
                self.assertEqual(
                    stored_items(None, slots=27, data_version=version),
                    StoredItems(27, (), (), ()))

    def test_each_stack_reads_its_slot_item_count_and_size(self):
        """``a_comparator_reads_a_hopper_by_the_formula``
        (``fixtures/redstone.json``): 41 iron ingots and four single stones
        in a hopper are kept as stored, each stack with its item's own size
        -- the game's comparator read them as 2, and 3 with one ingot
        more, which these stacks give."""
        self.assertEqual(
            self.stacks('{Items:[{Slot:0b,id:"minecraft:iron_ingot",count:41},'
                        '{Slot:1b,id:"minecraft:stone",count:1},'
                        '{Slot:2b,id:"minecraft:stone",count:1},'
                        '{Slot:3b,id:"minecraft:stone",count:1},'
                        '{Slot:4b,id:"minecraft:stone",count:1}]}'),
            (StoredStack(0, "minecraft:iron_ingot", 41, 64),)
            + tuple(StoredStack(slot, "minecraft:stone", 1, 64)
                    for slot in range(1, 5)))

    def test_with_no_components_a_stack_is_its_items_size(self):
        """A stack with no components holds as many as its item's default
        ``max_stack_size``: the generated registry's, the game's own."""
        for item, size in (("minecraft:iron_ingot", 64),
                           ("minecraft:ender_pearl", 16),
                           ("minecraft:diamond_sword", 1)):
            with self.subTest(item=item):
                self.assertEqual(item_registry.max_stack_size(item), size)
                self.assertEqual(
                    self.stacks(f'{{Items:[{{Slot:0b,id:"{item}",count:1}}]}}'),
                    (StoredStack(0, item, 1, size),))

    def test_an_id_with_no_namespace_is_minecrafts(self):
        """``Identifier.parse``, as the game reads every id: no namespace,
        or an empty one, is minecraft's."""
        for ident in ("iron_ingot", ":iron_ingot", "minecraft:iron_ingot"):
            with self.subTest(ident=ident):
                self.assertEqual(
                    self.stacks(f'{{Items:[{{Slot:0b,id:"{ident}",count:2}}]}}'),
                    (StoredStack(0, "minecraft:iron_ingot", 2, 64),))

    def test_a_slot_left_out_is_0_and_a_slot_is_an_unsigned_byte(self):
        """Bytecode: ``ItemStackWithSlot.CODEC`` reads ``Slot`` with
        ``ExtraCodecs.UNSIGNED_BYTE``, 0 where it is left out (0-44)."""
        self.assertEqual(self.stacks('{Items:[{id:"minecraft:stone",count:3}]}'),
                         (StoredStack(0, "minecraft:stone", 3, 64),))
        for byte, slot in (("127b", 127), ("-128b", 128), ("-1b", 255)):
            with self.subTest(byte=byte):
                self.assertEqual(
                    self.stacks(f'{{Items:[{{Slot:{byte},id:"minecraft:stone",'
                                f'count:3}}]}}', slots=256),
                    (StoredStack(slot, "minecraft:stone", 3, 64),))

    def test_a_slot_past_the_container_is_dropped(self):
        """``an_unknown_item_and_a_slot_past_the_container_are_dropped``
        (``fixtures/redstone.json``: slot 9 of a hopper's 5) and
        ``w.slot_past_size`` (``fixtures/contents.json``: slot 7 of 5): a
        slot past the container is dropped, since ``isValidInContainer``
        (0-20) is ``0 <= slot < size`` -- ``Slot:30b`` in a chest, and
        ``Slot:-1b``, slot 255, in a container of one."""
        self.assertEqual(
            self.read('{Items:[{Slot:30b,id:"minecraft:stone",count:3},'
                      '{Slot:26b,id:"minecraft:stone",count:2}]}', slots=27),
            StoredItems(27, (StoredStack(26, "minecraft:stone", 2, 64),),
                        ("entry 0: slot 30 is outside the container's 27 "
                         "slots",), ()))
        self.assertEqual(
            self.read('{Items:[{Slot:-1b,id:"minecraft:stone"}]}',
                      slots=1).dropped,
            ("entry 0: slot 255 is outside the container's 1 slot",))

    def test_the_first_slot_past_the_container_is_dropped_and_the_last_kept(self):
        """Bytecode: ``isValidInContainer`` (0-20) is ``0 <= slot < size``,
        so the first slot past a container -- slot 27 of a chest's 27, slot
        5 of a hopper's 5 -- is left out, and its last slot is kept. The
        game left out exactly those slots of a chest minecart's 27 and a
        hopper minecart's 5 (``w.chest_cart_slot_past_size`` and
        ``w.hopper_cart_slot_past_size`` of ``fixtures/contents.json``),
        whose ``Items`` load through the same ``ContainerHelper.loadAllItems``
        (``ContainerEntity.readChestVehicleSaveData``, 47-58, javap, 26.3):
        read in a container of as many slots, each is dropped as the game
        dropped it. The words are this library's own text."""
        for slots in (27, 5):
            with self.subTest(slots=slots):
                self.assertEqual(
                    self.read(f'{{Items:[{{Slot:{slots}b,id:"minecraft:stone",'
                              f'count:3}},{{Slot:{slots - 1}b,'
                              f'id:"minecraft:stone",count:2}}]}}', slots=slots),
                    StoredItems(slots,
                                (StoredStack(slots - 1, "minecraft:stone", 2, 64),),
                                (f"entry 0: slot {slots} is outside the "
                                 f"container's {slots} slots",), ()))
        fixture = contents_cases.read_contents()
        for name, kind in (("w.chest_cart_slot_past_size", "minecraft:chest_minecart"),
                           ("w.hopper_cart_slot_past_size",
                            "minecraft:hopper_minecart")):
            witness = fixture.witnesses[name]
            given = parse_snbt(witness.given)
            slots = fixture.entities.kinds[kind].slots
            with self.subTest(witness=name):
                self.assertEqual((given["id"], witness.effect),
                                 (kind, ("dropped", "Items/0", None)))
                self.assertEqual([int(entry["Slot"]) for entry in given["Items"]],
                                 [slots])
                self.assertNotEqual(dict(witness.game), {})
                for version, saved in witness.game.items():
                    self.assertEqual(len(parse_snbt(saved)["Items"]), 0, version)
                    self.assertEqual(
                        stored_items(TagCompound({"Items": given["Items"]}),
                                     slots=slots, data_version=version),
                        StoredItems(slots, (), (f"entry 0: slot {slots} is "
                                                f"outside the container's "
                                                f"{slots} slots",), ()))

    def test_a_later_entry_at_one_slot_replaces_the_first(self):
        """``a_later_entry_at_one_slot_replaces_the_first``
        (``fixtures/redstone.json``, these two entries): of two entries at
        one slot the game keeps the later, since ``loadAllItems`` sets each
        in turn (47-59) -- an entry with no ``Slot`` among them, which is
        slot 0."""
        self.assertEqual(
            self.read('{Items:[{id:"minecraft:iron_ingot",count:64},'
                      '{Slot:0b,id:"minecraft:stone",count:1}]}'),
            StoredItems(5, (StoredStack(0, "minecraft:stone", 1, 64),),
                        ("entry 0: entry 1 at slot 0 replaces it",), ()))

    def test_an_item_the_game_lacks_is_dropped_and_replaces_nothing(self):
        """``w.unknown_item`` (``fixtures/contents.json``) and
        ``an_unknown_item_and_a_slot_past_the_container_are_dropped``
        (``fixtures/redstone.json``): a stack of an item the game does not
        have is dropped. Bytecode: its codec fails with no partial stack,
        which the list skips (``TagValueInput$TypedListWrapper$1.computeNext``,
        122-159), so it sets no slot and an earlier entry there stands; an
        id the game cannot parse, upper case and all (``Identifier``'s
        ``validPathChar``), is one too."""
        found = self.read('{Items:[{Slot:0b,id:"minecraft:stone",count:3},'
                          '{Slot:0b,id:"minecraft:no_such_item",count:64},'
                          '{Slot:1b,id:"minecraft:Stone",count:5}]}')
        self.assertEqual(found.stacks, (StoredStack(0, "minecraft:stone", 3, 64),))
        self.assertEqual(found.dropped, (
            "entry 1: the game has no item minecraft:no_such_item",
            "entry 2: the game has no item minecraft:Stone"))
        self.assertEqual(found.unread, ())

    def test_the_empty_stacks_item_is_dropped_and_replaces_nothing(self):
        """Bytecode: ``Item.CODEC`` refuses ``minecraft:air``
        (``Item.lambda$static$0``, 0-30), so an entry of it sets no slot,
        and an earlier entry there stands."""
        found = self.read('{Items:[{Slot:0b,id:"minecraft:stone",count:3},'
                          '{Slot:0b,id:"minecraft:air",count:1},'
                          '{Slot:1b,id:"air"}]}')
        self.assertEqual(found.stacks, (StoredStack(0, "minecraft:stone", 3, 64),))
        refused = "the game refuses a stack of minecraft:air, the empty stack's item"
        self.assertEqual(found.dropped, (f"entry 1: {refused}", f"entry 2: {refused}"))
        self.assertNotIn(item_registry.EMPTY_ITEM, item_registry.ITEM_IDS)

    def test_a_count_left_out_or_out_of_range_is_one(self):
        """Bytecode: the codec's count field is
        ``optionalAlwaysPresentFieldOf(intRange(1, 99), "count", 1)``
        (``ItemStack.lambda$static$1``, 20-33), so a count left out is its
        default, 1. Its range refuses 0, -5, 100 and 120 alike, one refusal
        either side (``ExtraCodecs.lambda$intRangeWithMessage$0``, 0-37),
        with no partial value (27-37), so the field's partial value is the
        field left out, its default again (DataFixerUpper 10.0.21's
        ``OptionalFieldCodec.decode``, 59-83), and the list keeps an entry's
        partial value (``TagValueInput$TypedListWrapper$1.computeNext``,
        122-159): 1. Within 1 to 99 a count is its value.
        ``the_game_loads_a_lenient_count`` (``fixtures/redstone.json``) is
        consistent with this -- four full stacks of iron ingots and a count
        of 120 read 12, as with a count of 1 -- but does not single 1 out:
        with that entry dropped they read 12 as well."""
        for count, held in (("", 1), (",count:120", 1), (",count:100", 1),
                            (",count:0", 1), (",count:-5", 1), (",count:1", 1),
                            (",count:64", 64), (",count:99", 99)):
            with self.subTest(count=count):
                self.assertEqual(
                    self.stacks(f'{{Items:[{{Slot:0b,id:"minecraft:stone"'
                                f'{count}}}]}}'),
                    (StoredStack(0, "minecraft:stone", held, 64),))

    def test_a_stack_over_its_size_is_kept_whole(self):
        """``w.overstack`` (``fixtures/contents.json``) and
        ``a_stack_over_its_size_counts_whole`` (``fixtures/redstone.json``):
        64 ender pearls in one slot are kept as 64, in a stack that holds 16
        when full."""
        self.assertEqual(
            self.stacks('{Items:[{Slot:0b,id:"minecraft:ender_pearl",count:64}]}'),
            (StoredStack(0, "minecraft:ender_pearl", 64, 16),))

    def test_a_size_component_sets_the_size_and_a_removed_one_is_one(self):
        """``the_stack_size_component_rounds_as_float32`` (stacks of 7 and
        12) and ``a_removed_stack_size_is_one`` (``fixtures/redstone.json``):
        a ``max_stack_size`` sets the size, so 5 read 5 of 5, and the
        component removed 5 of 1 (``ItemInstance.getMaxStackSize``, 0-19: 1
        where the stack has none); bare or namespaced, as the game parses a
        key (``Identifier.tryParse`` past a leading ``!``,
        ``DataComponentPatch$PatchKey.lambda$static$0``, 0-30)."""
        for key in ('"minecraft:max_stack_size"', "max_stack_size"):
            with self.subTest(key=key):
                self.assertEqual(
                    self.stacks(f'{{Items:[{{Slot:0b,id:"minecraft:stone",'
                                f'count:5,components:{{{key}:5}}}}]}}'),
                    (StoredStack(0, "minecraft:stone", 5, 5),))
        for key in ('"!minecraft:max_stack_size"', '"!max_stack_size"'):
            with self.subTest(key=key):
                self.assertEqual(
                    self.stacks(f'{{Items:[{{Slot:0b,id:"minecraft:stone",'
                                f'count:5,components:{{{key}:{{}}}}}}]}}'),
                    (StoredStack(0, "minecraft:stone", 5, 1),))

    def test_any_other_component_is_ignored(self):
        """Bytecode: the stack codec validates nothing --
        ``ItemStack.MAP_CODEC`` is ``MapCodec.recursive`` over the record
        codec (``<clinit>``, 85-96), whose constructor,
        ``ItemStack(Holder, int, DataComponentPatch)``, applies the
        components as given (0-16), and ``validateComponents``, which
        refuses a stack that has ``max_damage`` and stacks past 1 (0-43),
        runs only through ``validateStrict`` -- so a damageable stack given
        a size of 64 is kept, at 64. A component that sets no size leaves
        the item's own (``getMaxStackSize`` reads ``max_stack_size``
        alone), as a named stick or paper held its item's 64 in
        ``fixtures/contents.json`` (``stack.named``, and
        ``test_each_stack_case_is_the_size_the_game_gave_it``)."""
        self.assertEqual(
            self.stacks('{Items:[{Slot:0b,id:"minecraft:diamond_sword",count:1,'
                        'components:{"minecraft:max_stack_size":64,'
                        '"minecraft:damage":5}}]}'),
            (StoredStack(0, "minecraft:diamond_sword", 1, 64),))
        self.assertEqual(
            self.stacks('{Items:[{Slot:0b,id:"minecraft:iron_ingot",count:2,'
                        'components:{"minecraft:custom_name":"Key"}}]}'),
            (StoredStack(0, "minecraft:iron_ingot", 2, 64),))

    def test_a_size_component_of_1_or_99_is_the_size(self):
        """Bytecode: ``max_stack_size`` is registered as ``intRange(1, 99)``
        (``DataComponents.lambda$static$1``, 0-16, javap, 26.3), and
        ``ItemInstance.getMaxStackSize`` (0-19) gives the component's
        value: a size of 1 holds one when full, and five of it are kept
        whole, since the stack codec checks no count against its size (as
        ``a_removed_stack_size_is_one`` of ``fixtures/redstone.json`` reads
        five at the size a removed component leaves, 1); a size of 99 holds
        99. One past either end, 0 or 100, is unread
        (``test_what_no_rule_here_reads_is_unread_and_nothing_else_is``)."""
        for size, count in ((1, 1), (1, 5), (99, 99), (99, 1)):
            for key in ('"minecraft:max_stack_size"', "max_stack_size"):
                with self.subTest(size=size, count=count, key=key):
                    self.assertEqual(
                        self.stacks(f'{{Items:[{{Slot:0b,id:"minecraft:stone",'
                                    f'count:{count},components:{{{key}:{size}}}}}]}}'),
                        (StoredStack(0, "minecraft:stone", count, size),))

    def test_each_stack_case_is_the_size_the_game_gave_it(self):
        """Every stack case of ``fixtures/contents.json``, held in a
        container's slot 0 and read at every DataVersion the game read it
        at, is the size the game's own ``getMaxStackSize`` gave it there
        (its ``max``): a bucket and a sword 1, a pearl 16, an ingot 64, and
        a named stick or paper its item's 64, since a component that sets
        no size leaves the item's own."""
        fixture = contents_cases.read_contents()
        named = [name for name, answer in fixture.stacks.items()
                 if "components:" in answer.given]
        self.assertGreater(len(named), 0)
        for name, answer in fixture.stacks.items():
            self.assertEqual(answer.given[:1], "{", name)
            text = "{Items:[{Slot:0b," + answer.given[1:] + "]}"
            for version, size in answer.max.items():
                with self.subTest(case=name, version=version):
                    found = stored_items(parse_snbt(text), slots=1,
                                         data_version=version)
                    self.assertEqual((found.dropped, found.unread), ((), ()))
                    self.assertEqual([stack.size for stack in found.stacks], [size])

    def test_a_loot_table_a_type_rolls_loads_no_items(self):
        """Bytecode: a chest with a loot table loads no items -- the game
        loads them only where ``tryLoadLootTable`` reads no table (0-50;
        ``ChestBlockEntity.loadAdditional``, 19-32) -- and it rolls them at
        the first read, which no rule here follows; every type of
        ``_ROLLS_LOOT`` asks it first so (javap, 26.3 and 26.2). The type
        and the table are each named as the game parses its id."""
        for kind in sorted(_plan._ROLLS_LOOT):
            for table in ('"minecraft:chests/simple_dungeon"',
                          '"chests/simple_dungeon"'):
                with self.subTest(kind=kind, table=table):
                    self.assertEqual(
                        self.unread(f'{{id:"{kind}",LootTable:{table},Items:['
                                    f'{{Slot:0b,id:"minecraft:stone",count:3}}]}}',
                                    slots=27),
                        (LOOT,))

    def test_a_type_that_reads_no_loot_table_loads_its_items_beside_one(self):
        """Bytecode: the furnace family, the brewing stand, the chiseled
        bookshelf and the shelf never read ``LootTable`` --
        ``BaseContainerBlockEntity.loadAdditional`` reads only ``lock`` and
        ``CustomName`` (0-23), ``BlockEntity``'s nothing -- and load their
        ``Items`` through ``loadAllItems`` with no ``tryLoadLootTable``
        before it (javap, 26.3 and 26.2), so beside a table of any form
        their stacks are read as ever."""
        self.assertEqual(sorted(_plan._LOADS_ITEMS - _plan._ROLLS_LOOT),
                         ["blast_furnace", "brewing_stand", "chiseled_bookshelf",
                          "furnace", "shelf", "smoker"])
        for kind in sorted(_plan._LOADS_ITEMS - _plan._ROLLS_LOOT):
            for table in ('"minecraft:chests/simple_dungeon"', "5",
                          '"Chests/Dungeon"'):
                with self.subTest(kind=kind, table=table):
                    self.assertEqual(
                        self.stacks(f'{{id:"minecraft:{kind}",LootTable:{table},'
                                    f'Items:[{{Slot:0b,id:"minecraft:stone",'
                                    f'count:3}}]}}'),
                        (StoredStack(0, "minecraft:stone", 3, 64),))

    def test_a_loot_table_the_game_reads_as_no_id_is_unread(self):
        """Bytecode: ``tryLoadLootTable`` reads ``LootTable`` with the loot
        table's key codec, an id by ``Identifier``'s rules (javap, 26.3:
        ``bySeparator`` splits at the first ``:``, a namespace of
        ``validNamespaceChar`` that is not ``..``, a path of
        ``validPathChar``), and a value it cannot read sets no table. What
        the game loads beside one nothing here has asked, so it is unread --
        the words claim no roll -- for a type that rolls a table and for a
        block entity naming no type alike."""
        for table, shown in (("5", "a TAG_Int"), ("{}", "a TAG_Compound"),
                             ('"Chests/Dungeon"', "'Chests/Dungeon'"),
                             ('"minecraft:chests/simple dungeon"',
                              "'minecraft:chests/simple dungeon'"),
                             ('"a:b:c"', "'a:b:c'"), ('"..:chests/x"', "'..:chests/x'")):
            for kind in ('id:"minecraft:chest",', ""):
                with self.subTest(table=table, kind=kind):
                    self.assertEqual(
                        self.unread(f"{{{kind}LootTable:{table},Items:[{{Slot:0b,"
                                    f'id:"minecraft:stone",count:3}}]}}', slots=27),
                        (f"its LootTable is {shown}, not a loot table's id: what "
                         f"the game loads beside it is not read here",))

    def test_an_id_is_read_by_the_games_rules(self):
        """``Identifier.parse`` by ``bySeparator`` (javap, 26.3): split at
        the first ``:``, nothing before it minecraft's, a namespace of
        a-z, 0-9, ``_``, ``-`` and ``.`` that is not ``..``, and a path of
        those and ``/``; an empty path passes, as ``isValidPath`` passes
        it."""
        for text in ("minecraft:chests/simple_dungeon", "chests/simple_dungeon",
                     ":chests/x", "a.b-c_d:e/f.g-h_i", "minecraft:", "",
                     ".:x", "...:x"):
            with self.subTest(text=text):
                self.assertTrue(_plan._readable(text))
        for text in ("Chests/x", "minecraft:Chests", "a:b:c", "..:x", "a b",
                     "minecraft:chests\\x", "caf\u00e9:x", "x:caf\u00e9", "a/b:c"):
            with self.subTest(text=text):
                self.assertFalse(_plan._readable(text))

    def test_a_loot_table_beside_no_type_is_unread(self):
        """A block entity naming no type may be one that rolls its table or
        one that reads none, so what it holds is not read, and the words
        claim neither."""
        for table in ('"minecraft:chests/simple_dungeon"', '"chests/simple_dungeon"'):
            with self.subTest(table=table):
                self.assertEqual(
                    self.unread(f'{{LootTable:{table},Items:[{{Slot:0b,'
                                f'id:"minecraft:stone",count:3}}]}}', slots=27),
                    ("it names the loot table minecraft:chests/simple_dungeon "
                     "and no block entity type: whether the game rolls its "
                     "items from it or loads its Items is not read here",))

    def test_a_version_the_registry_was_not_read_at_is_not_read(self):
        """A chunk at a DataVersion outside ``item_registry.VERSIONS`` --
        26.2's 4903, 26.3's 5023, 26.4's 5136 and 26.4.1's 5141 -- is not read, its words
        this library's own; at any of them, or for a plan alone, it is."""
        snbt = '{Items:[{Slot:0b,id:"minecraft:stone",count:3}]}'
        self.assertEqual(item_registry.VERSIONS, (4903, 5023, 5136, 5141))
        for version in (4671, 2730, 5100, 0):
            with self.subTest(version=version):
                self.assertEqual(self.read(snbt, data_version=version),
                                 StoredItems(5, (), (), (_unprobed(version),)))
        for version in (None, 4903, 5023, 5136, 5141):
            with self.subTest(version=version):
                self.assertEqual(self.read(snbt, data_version=version),
                                 StoredItems(5, (StoredStack(0, "minecraft:stone",
                                                             3, 64),), (), ()))

    def test_a_stack_stored_before_item_components_is_not_read(self):
        """Bytecode: the codec reads ``count`` (``ItemStack.lambda$static$1``,
        20-33), so a raw read takes ``Count:5b`` as count 1, where the
        game's own fixer converts the stack:
        ``ItemStackComponentizationFix$ItemStackData.read`` takes ``Count``
        (15-21) and ``write`` writes it as ``count`` (23-36). Nothing here
        converts one, so the entry is unread -- and so is the container,
        its other stacks unsaid."""
        for entry in ('{Slot:0b,id:"minecraft:stone",Count:5b}',
                      '{Slot:0b,id:"minecraft:stone",count:5,tag:{}}'):
            with self.subTest(entry=entry):
                self.assertEqual(
                    self.unread(f'{{Items:[{entry},{{Slot:1b,'
                                f'id:"minecraft:stone",count:2}}]}}'),
                    (LEGACY,))

    def test_what_no_rule_here_reads_is_unread_and_nothing_else_is(self):
        """Each tag kind the codec rows refuse -- nothing here has asked the
        game what it makes of one -- leaves the container unread: a stack
        beside it, and an entry the game would drop, are unsaid."""
        not_read = "what the game makes of it is not read here"
        whole = {
            "{Items:{}}": f"its Items is a TAG_Compound, not a TAG_List: {not_read}",
            '{Items:"x"}': f"its Items is a TAG_String, not a TAG_List: {not_read}",
        }
        for snbt, why in whole.items():
            with self.subTest(snbt=snbt):
                self.assertEqual(self.unread(snbt), (why,))
        entries = {
            "1": f"entry 0 is a TAG_Int, not a compound: {not_read}",
            '{Slot:0,id:"minecraft:stone"}':
                f"entry 0's Slot is a TAG_Int, not a TAG_Byte: {not_read}",
            '{Slot:0s,id:"minecraft:stone"}':
                f"entry 0's Slot is a TAG_Short, not a TAG_Byte: {not_read}",
            '{Slot:"0",id:"minecraft:stone"}':
                f"entry 0's Slot is a TAG_String, not a TAG_Byte: {not_read}",
            "{Slot:0b,count:3}": f"entry 0 has no id: {not_read}",
            "{Slot:0b,id:5}": f"entry 0's id is a TAG_Int, not a string: {not_read}",
            '{Slot:0b,id:"minecraft:stone",count:5b}':
                f"entry 0's count is a TAG_Byte, not a TAG_Int: {not_read}",
            '{Slot:0b,id:"minecraft:stone",count:5s}':
                f"entry 0's count is a TAG_Short, not a TAG_Int: {not_read}",
            '{Slot:0b,id:"minecraft:stone",count:5L}':
                f"entry 0's count is a TAG_Long, not a TAG_Int: {not_read}",
            '{Slot:0b,id:"minecraft:stone",components:[]}':
                "entry 0's components are a TAG_List, not a compound: what "
                "the game makes of them is not read here",
            '{Slot:0b,id:"minecraft:stone",components:{"minecraft:max_stack_size":0}}':
                f"entry 0's minecraft:max_stack_size is 0, not a TAG_Int from 1 "
                f"to 99: {not_read}",
            '{Slot:0b,id:"minecraft:stone",components:{max_stack_size:100}}':
                f"entry 0's max_stack_size is 100, not a TAG_Int from 1 to 99: "
                f"{not_read}",
            '{Slot:0b,id:"minecraft:stone",components:{max_stack_size:5b}}':
                f"entry 0's max_stack_size is a TAG_Byte, not a TAG_Int from 1 "
                f"to 99: {not_read}",
            '{Slot:0b,id:"minecraft:stone",components:{"!max_stack_size":1b}}':
                f"entry 0's !max_stack_size is a TAG_Byte, not a compound: "
                f"{not_read}",
            '{Slot:0b,id:"minecraft:stone",components:{max_stack_size:5,'
            '"minecraft:max_stack_size":5}}':
                "entry 0 gives max_stack_size as max_stack_size and "
                "minecraft:max_stack_size: which of them the game keeps is not "
                "read here",
            '{Slot:0b,id:"minecraft:stone",components:{max_stack_size:5,'
            '"!max_stack_size":{}}}':
                "entry 0 gives max_stack_size as max_stack_size and "
                "!max_stack_size: which of them the game keeps is not read here",
        }
        beside = ('{Slot:1b,id:"minecraft:stone",count:2},'
                  '{Slot:9b,id:"minecraft:stone",count:1}')
        for entry, why in entries.items():
            with self.subTest(entry=entry):
                if entry == "1":
                    tag = TagCompound({"Items": TagList([TagInt(1)],
                                                        element_type=TAG_INT)})
                    found = stored_items(tag, slots=5)
                    self.assertEqual(found, StoredItems(5, (), (), (why,)))
                    continue
                self.assertEqual(self.unread(f"{{Items:[{entry},{beside}]}}"),
                                 (why,))

    def test_unread_names_every_entry_it_cannot_read_sorted(self):
        """Every entry that cannot be read is named, once, and the reasons
        are sorted -- as text, so entry 10 comes between entry 1 and entry
        2."""
        tag = parse_snbt("{Items:[" + ",".join(
            f'{{Slot:{slot}s,id:"minecraft:stone"}}' for slot in range(11)) + "]}")
        found = stored_items(tag, slots=27)
        expected = {f"entry {n}'s Slot is a TAG_Short, not a TAG_Byte: what the "
                    f"game makes of it is not read here" for n in range(11)}
        self.assertEqual(set(found.unread), expected)
        self.assertEqual(len(found.unread), 11)
        self.assertEqual(found.unread, tuple(sorted(expected)))
        self.assertEqual([why.split("'")[0] for why in found.unread[:4]],
                         ["entry 0", "entry 1", "entry 10", "entry 2"])

    def test_stacks_come_in_slot_order_and_drops_in_entry_order(self):
        """Stacks are in slot order whatever order their entries stand in,
        and the entries dropped are in entry order, one replaced by a later
        entry among them."""
        found = self.read('{Items:[{Slot:3b,id:"minecraft:stone",count:1},'
                          '{Slot:9b,id:"minecraft:stone",count:1},'
                          '{Slot:0b,id:"minecraft:iron_ingot",count:2},'
                          '{Slot:1b,id:"minecraft:no_such_item"},'
                          '{Slot:3b,id:"minecraft:iron_ingot",count:5}]}')
        self.assertEqual(found, StoredItems(
            5, (StoredStack(0, "minecraft:iron_ingot", 2, 64),
                StoredStack(3, "minecraft:iron_ingot", 5, 64)),
            ("entry 0: entry 4 at slot 3 replaces it",
             "entry 1: slot 9 is outside the container's 5 slots",
             "entry 3: the game has no item minecraft:no_such_item"), ()))

    def test_drops_come_in_entry_order_by_number(self):
        """``dropped`` is in entry order by the entry's number, never as
        text: entry 2 before entry 10."""
        entries = ['{Slot:0b,id:"minecraft:no_such_item"}' if n in (2, 10)
                   else f'{{Slot:{n + 1}b,id:"minecraft:stone"}}' for n in range(12)]
        found = stored_items(parse_snbt("{Items:[" + ",".join(entries) + "]}"),
                             slots=27)
        self.assertEqual(found.dropped, (
            "entry 2: the game has no item minecraft:no_such_item",
            "entry 10: the game has no item minecraft:no_such_item"))
        self.assertEqual(len(found.stacks), 10)
        self.assertEqual(found.unread, ())

    def test_an_entry_the_game_drops_is_dropped_whatever_else_it_says(self):
        """Bytecode: an item ``Item.CODEC`` refuses -- one the game lacks, or
        the empty stack's (``Item.lambda$static$0``, 0-30) -- fails the entry
        with no partial stack, and the list it is read through skips an
        entry whose error carries none
        (``TagValueInput$TypedListWrapper$1.computeNext``, 122-159): so a
        ``Slot`` or a ``count`` no rule here reads leaves such an entry
        dropped, never unread. And ``isValidInContainer`` (0-20) leaves out
        an entry at a slot past the container however its stack reads."""
        air = item_registry.EMPTY_ITEM
        unknown = "entry 0: the game has no item minecraft:no_such_item"
        empty = f"entry 0: the game refuses a stack of {air}, the empty stack's item"
        past = "entry 0: slot 30 is outside the container's 27 slots"
        for entry, slots, why in (
                ('{Slot:0s,id:"minecraft:no_such_item"}', 5, unknown),
                ('{Slot:0b,id:"minecraft:no_such_item",count:5b}', 5, unknown),
                ('{Slot:0b,id:"minecraft:no_such_item",components:[]}', 5, unknown),
                (f'{{Slot:0b,id:"{air}",count:5b}}', 5, empty),
                (f'{{Slot:"0",id:"{air}"}}', 5, empty),
                ('{Slot:30b,id:"minecraft:stone",count:5b}', 27, past),
                ('{Slot:30b,id:"minecraft:stone",components:[]}', 27, past)):
            with self.subTest(entry=entry):
                self.assertEqual(self.read("{Items:[" + entry + "]}", slots),
                                 StoredItems(slots, (), (why,), ()))

    def test_an_item_an_older_game_had_is_unread_where_its_fixer_runs(self):
        """The current game reads a chunk of an older game only once its own
        fixer has upgraded it, and that fixer may rename an item the older
        game had and the current one lacks (``item_registry.last_held``):
        in a chunk of that game or an older one such an item is unread,
        never dropped, and the container with it. Where no fixer runs -- a
        chunk of the current game, a plan alone -- and where only a game
        older than the chunk's had it, it is dropped as any item the game
        lacks is. No item of an older game read is missing from the current
        game's registry today, so one naming such an item stands in here;
        the words are this library's own text."""
        older, current = item_registry.VERSIONS[0], item_registry.DATA_VERSION
        self.assertLess(older, current)
        old = "minecraft:no_longer_an_item"
        self.assertNotIn(old, item_registry.ITEM_IDS)
        snbt = (f'{{Items:[{{Slot:0b,id:"{old}",count:3}},'
                f'{{Slot:1b,id:"minecraft:stone",count:2}}]}}')
        dropped = StoredItems(5, (StoredStack(1, "minecraft:stone", 2, 64),),
                              (f"entry 0: the game has no item {old}",), ())
        real = item_registry.last_held
        for had, version, expected in (
                (older, older, StoredItems(5, (), (), (
                    f"entry 0 holds {old}, which Minecraft "
                    f"{item_registry.game_of(older)} (DataVersion {older}) had "
                    f"and Minecraft {item_registry.GAME_VERSION} does not: what "
                    f"the game's own fixer makes of it is not read here",))),
                (older, current, dropped), (older, None, dropped),
                (older - 1, older, dropped)):
            def last_held(kind, name, had=had):
                return had if (kind, name) == ("item", old) else real(kind, name)

            with self.subTest(had=had, version=version):
                with mock.patch.object(item_registry, "last_held", last_held):
                    self.assertEqual(self.read(snbt, data_version=version),
                                     expected)
        self.assertIsNone(item_registry.last_held("item", old))
        self.assertEqual(self.read(snbt, data_version=older), dropped,
                         "no game read had it: dropped")

    def test_a_type_that_keeps_what_it_holds_elsewhere_is_not_read(self):
        """Bytecode: a jukebox keeps its disc in ``RecordItem``
        (``JukeboxBlockEntity.loadAdditional`` 5-25) and a decorated pot its
        stack in ``item`` (``DecoratedPotBlockEntity.loadAdditional``
        29-58), and neither calls ``loadAllItems`` (javap, 26.3 and 26.2).
        Read as ``Items`` either would hold nothing, so a stored one is not
        read -- with an ``Items`` beside it, which neither loads, or a loot
        table -- and the type is named as the game parses it. A fresh one
        holds nothing."""
        jukebox = ("a minecraft:jukebox keeps what it holds in RecordItem, not "
                   "in Items: what it holds is not read before phase 4")
        pot = ("a minecraft:decorated_pot keeps what it holds in item, not in "
               "Items: what it holds is not read before phase 4")
        for snbt, why in (
                ('{id:"minecraft:jukebox",RecordItem:{id:"minecraft:music_disc_cat",'
                 'count:1}}', jukebox),
                ('{id:"jukebox",Items:[{Slot:0b,id:"minecraft:stone",count:1}]}',
                 jukebox),
                ('{id:"minecraft:decorated_pot",item:{id:"minecraft:iron_ingot",'
                 'count:64}}', pot),
                ('{id:"decorated_pot",LootTable:"chests/simple_dungeon"}', pot)):
            with self.subTest(snbt=snbt):
                self.assertEqual(self.unread(snbt, slots=1), (why,))
        self.assertEqual(stored_items(None, slots=1), StoredItems(1, (), (), ()))

    def test_a_type_no_rule_reads_is_not_read(self):
        """A block entity whose type is no container read here -- a lectern,
        a sign, a type of another namespace or one the game cannot parse --
        or whose id is no string is not read, rather than read as holding
        nothing."""
        for snbt, why in (
                ('{id:"minecraft:lectern",Items:[]}',
                 "a minecraft:lectern is no container whose Items any rule here "
                 "reads: what it holds is not read here"),
                ('{id:"sign",Items:[{Slot:0b,id:"minecraft:stone",count:1}]}',
                 "a minecraft:sign is no container whose Items any rule here "
                 "reads: what it holds is not read here"),
                ('{id:"mod:crate",Items:[{Slot:0b,id:"minecraft:stone",count:1}]}',
                 "a mod:crate is no container whose Items any rule here reads: "
                 "what it holds is not read here"),
                ('{id:"minecraft:Chest",Items:[]}',
                 "a minecraft:Chest is no container whose Items any rule here "
                 "reads: what it holds is not read here"),
                ("{id:5,Items:[]}",
                 "its id is a TAG_Int, not a block entity's type: what the game "
                 "makes of it is not read here")):
            with self.subTest(snbt=snbt):
                self.assertEqual(self.unread(snbt, slots=5), (why,))

    def test_every_container_type_is_named_by_how_it_loads(self):
        """Each block entity type the generated facts count slots for
        (``block_entity_of``) loads what it holds through ``loadAllItems``
        or under a key of its own, and is named here by which (javap, 26.3
        and 26.2: each type's ``loadAdditional``, a shulker box's
        ``loadFromTag``). A type a game update adds fails by name until its
        ``loadAdditional`` is read, and a name no container type has is
        stale. Which of them ask ``tryLoadLootTable`` first, and the keys of
        the two that hold elsewhere, are read off the same methods."""
        found = {block_entity_of(block) for block in BLOCK_IDS} - {None}
        containers = sorted(kind for kind, slots in found
                            if slots is not None and slots >= 1)
        named = {f"minecraft:{bare}"
                 for bare in _plan._LOADS_ITEMS | set(_plan._HELD_ELSEWHERE)}
        self.assertEqual([kind for kind in containers if kind not in named], [],
                         "a container type no rule here names: read its "
                         "loadAdditional and name it")
        self.assertEqual(sorted(named - set(containers)), [],
                         "a named type the facts count no slots for")
        self.assertEqual(_plan._LOADS_ITEMS & set(_plan._HELD_ELSEWHERE),
                         frozenset())
        self.assertEqual(sorted(_plan._ROLLS_LOOT),
                         ["barrel", "chest", "crafter", "dispenser", "dropper",
                          "hopper", "shulker_box", "trapped_chest"])
        self.assertLessEqual(_plan._ROLLS_LOOT, _plan._LOADS_ITEMS)
        self.assertEqual(dict(_plan._HELD_ELSEWHERE),
                         {"decorated_pot": "item", "jukebox": "RecordItem"})

    def test_refusals(self):
        """A container of no slots, a block entity that is no compound and a
        DataVersion that is no whole number are refused, never read."""
        for slots in (0, -1, True, 27.0, "27", None):
            with self.subTest(slots=slots):
                with self.assertRaises(NBTError) as caught:
                    stored_items(TagCompound(), slots=slots)
                self.assertIn("a container has at least one slot",
                              str(caught.exception))
        for tag in ({"Items": TagList()}, TagList(), "Items", 5):
            with self.subTest(tag=tag):
                with self.assertRaises(NBTError) as caught:
                    stored_items(tag, slots=5)
                self.assertIn("a block entity is a TagCompound",
                              str(caught.exception))
        for version in ("5023", 5023.0, True):
            with self.subTest(version=version):
                with self.assertRaises(NBTError) as caught:
                    stored_items(TagCompound(), slots=5, data_version=version)
                self.assertIn("is no DataVersion", str(caught.exception))

    # -- The vendored half: every container the game loaded and saved in
    # -- fixtures/contents.json, at every DataVersion it was asked at, and
    # -- what a comparator read of each -------------------------------------

    #: What a chunk stores beside a block entity, which the game's saves in
    #: the fixture leave out: its position and ``keepPacked``.
    POSITION = "{keepPacked:0b,x:7,y:-60,z:3}"

    def container_cases(self) -> list:
        """``(name, answer, slots)`` for every block entity case of
        ``fixtures/contents.json`` whose kind holds items
        (``contents.CONTAINERS``), in the corpus's order: its answer
        (``contents_cases.BlockEntityAnswer``) and its slots as the game
        counted them, held equal to the generated facts' for its block
        (``block_facts.block_entity_of``). Every such kind has a case, its
        empty one at least."""
        fixture = contents_cases.read_contents()
        found = []
        for case in contents_cases.BLOCK_ENTITY_CASES:
            answer = fixture.block_entities[case.name]
            if answer.kind not in contents.CONTAINERS:
                continue
            slots = fixture.kinds[answer.kind].slots
            self.assertEqual(block_entity_of(answer.block), (answer.kind, slots),
                             case.name)
            found.append((case.name, answer, slots))
        self.assertEqual(sorted({answer.kind for _name, answer, _slots in found}),
                         sorted(contents.CONTAINERS))
        return found

    def test_every_contents_case_reads_the_game_s_signal(self):
        """Every container case of ``fixtures/contents.json``, at every
        DataVersion the game read it at, both as it was given and as the
        game saved it: read at that version, nothing is dropped and nothing
        left unread, and the container formula
        (``redstone.container_strength``) over the stacks read is what a
        comparator read of the block entity the game loaded
        (``AbstractContainerMenu.getRedstoneSignalFromBlockEntity``, the
        fixture's ``signal``). A plan alone, read through the view's own
        slot count, holds what the text read as the current game's holds."""
        checked = 0
        for name, answer, slots in self.container_cases():
            for version, signal in answer.signal.items():
                for read, text in (("given", answer.given),
                                   ("saved", answer.game[version])):
                    with self.subTest(case=name, version=version, read=read):
                        held = stored_items(parse_snbt(text), slots=slots,
                                            data_version=version)
                        self.assertEqual((held.slots, held.dropped, held.unread),
                                         (slots, (), ()))
                        self.assertEqual(container_strength(
                            [(stack.count, stack.size) for stack in held.stacks], slots),
                            signal)
                        checked += 1
            view = PlanView.of({(0, 0, 0): answer.block},
                               block_entities={(0, 0, 0): parse_snbt(answer.given)})
            self.assertEqual(view.stored_items((0, 0, 0)),
                             stored_items(parse_snbt(answer.given), slots=slots), name)
        self.assertGreaterEqual(checked, 4 * len(contents.CONTAINERS))

    def test_what_it_reads_of_what_the_game_was_given_is_what_the_game_saved(self):
        """The game loaded each container case, and each witness of a block
        entity, from the text it was given, and saved what it loaded
        (``fixtures/contents.json``): read at that DataVersion, the given
        text holds the stacks the saved one holds, stack for stack, and drops
        as many entries as the game left out -- each witness's effect among
        them, an entry the game dropped dropped here, a count it kept kept.
        A witness may drop only a part of a stack the game keeps -- a
        component, or an element of one, its effect's path running past
        ``Items/<n>`` -- and there the entry is kept here too, whole, at
        its slot and count, and counted apart from the entries dropped.
        A witness of a block entity that holds no slots -- a lectern's, whose
        book is no ``Items`` list -- is no container's, and not read here."""
        fixture = contents_cases.read_contents()
        read = [(name, answer.given, answer.game, slots, None)
                for name, answer, slots in self.container_cases()]
        for name, witness in fixture.witnesses.items():
            if (witness.section == "block_entity"
                    and block_entity_of(witness.block)[0] in contents.CONTAINERS):
                read.append((name, witness.given, witness.game,
                             block_entity_of(witness.block)[1], witness.effect))
        dropped = kept = partial = 0
        for name, given, saved, slots, effect in read:
            entries = parse_snbt(given).get("Items", TagList())
            for version, text in saved.items():
                with self.subTest(case=name, version=version):
                    one = stored_items(parse_snbt(given), slots=slots, data_version=version)
                    other = stored_items(parse_snbt(text), slots=slots,
                                         data_version=version)
                    self.assertEqual((one.unread, other.unread, other.dropped),
                                     ((), (), ()))
                    self.assertEqual(one.stacks, other.stacks)
                    self.assertEqual(len(one.dropped), len(entries)
                                     - len(parse_snbt(text).get("Items", TagList())))
                    if effect is None or not effect[1].startswith("Items/"):
                        continue
                    path = effect[1].split("/")
                    entry = int(path[1])
                    if effect[0] == "dropped" and len(path) > 2:
                        # A part of a stack -- a component, or an element
                        # within one -- that the game left out of a stack
                        # it kept: the entry is kept whole, at its slot
                        # and count.
                        slot = int(entries[entry].get("Slot", 0))
                        self.assertEqual(one.dropped, ())
                        self.assertEqual([stack.count for stack in one.stacks
                                          if stack.slot == slot],
                                         [int(entries[entry].get("count", 1))])
                        partial += 1
                    elif effect[0] == "dropped":
                        self.assertTrue(any(why.startswith(f"entry {entry}:")
                                            for why in one.dropped), one.dropped)
                        dropped += 1
                    elif effect[0] == "kept":
                        slot = int(entries[entry].get("Slot", 0))
                        self.assertEqual([stack.count for stack in one.stacks
                                          if stack.slot == slot], [int(effect[2])])
                        kept += 1
        self.assertGreater(dropped, 0)
        self.assertGreater(kept, 0)
        self.assertGreater(partial, 0)

    def test_the_values_read_every_container_case_as_this_reads_it(self):
        """The values of ``craft.contents`` and this reading read one
        container alike, so the writer and the signal model never see two
        contents in one cell: every container case the game saved, at every
        DataVersion it was read at, as a chunk stores it, is read by
        ``Contents.read`` as the case's value -- never raw -- and its stacks
        by slot, item and count are the ones ``stored_items`` reads, which
        drops nothing and leaves nothing unread."""
        checked = 0
        for name, answer, slots in self.container_cases():
            for version, text in answer.game.items():
                with self.subTest(case=name, version=version):
                    tag = parse_snbt(text)
                    tag.update(parse_snbt(self.POSITION))
                    value = contents.Contents.read(tag, version)
                    held = stored_items(tag, slots=slots, data_version=version)
                    self.assertFalse(value.raw)
                    self.assertEqual(value.slots, slots)
                    self.assertEqual((held.dropped, held.unread), ((), ()))
                    self.assertEqual([(slot, stack.item, stack.count)
                                      for slot, stack in value.items],
                                     [(stack.slot, stack.item, stack.count)
                                      for stack in held.stacks])
                    checked += 1
        self.assertGreaterEqual(checked, 2 * len(contents.CONTAINERS))


class StoredItemsViewTests(_Scene):
    """What the container at a cell holds once the plan is written: the
    view's block entity there, read by ``stored_items`` at the DataVersion
    of its chunk (the scene's are 26.2's, 4903); a container with none
    stored, the fresh one the game makes; and what cannot be read, said.
    The words are this library's own text."""

    CHEST = "minecraft:chest[facing=north,type=single,waterlogged=false]"
    IRON = '{id:"minecraft:chest",Items:[{Slot:4b,id:"minecraft:iron_ingot",count:64}]}'
    STONE = '{id:"minecraft:chest",Items:[{Slot:0b,id:"minecraft:stone",count:3}]}'

    @staticmethod
    def tile(snbt, x, y, z) -> TagCompound:
        """A block entity as a chunk stores it: ``snbt`` at its cell."""
        tag = parse_snbt(snbt)
        tag.update({"x": TagInt(x), "y": TagInt(y), "z": TagInt(z)})
        return tag

    def store(self, *tiles):
        """``tiles`` as chunk (0, 0)'s block entities."""
        self.dim.chunk(0, 0).data["block_entities"] = TagList(
            list(tiles), element_type=TAG_COMPOUND)

    def test_a_block_holding_no_container_is_none(self):
        """No block entity, or one that is no ``Container``: a comparator's
        and a lectern's hold no slots (``block_entity_of``'s -1)."""
        self.save.set_block(3, 64, 3, "minecraft:stone")
        self.save.set_block(4, 64, 3, "minecraft:comparator")
        self.save.set_block(5, 64, 3, "minecraft:lectern")
        view = PlanView.over(self.save)
        for cell in ((3, 64, 3), (4, 64, 3), (5, 64, 3), (6, 64, 3), (6, 400, 3)):
            with self.subTest(cell=cell):
                self.assertIsNone(view.stored_items(cell))

    def test_a_container_with_none_stored_is_the_fresh_empty_one(self):
        """Bytecode: the game makes a fresh block entity the first time
        anything asks the level for one where none is stored
        (``Level.getBlockEntity`` 29-41, ``LevelChunk.getBlockEntity``
        55-81, ``IMMEDIATE``), and a fresh one is empty -- at the slots the
        generated facts give its type, a copper chest's a chest's."""
        for x, block, slots in ((3, "minecraft:chest", 27),
                                (4, "minecraft:hopper", 5),
                                (5, "minecraft:furnace", 3),
                                (6, "minecraft:copper_chest", 27)):
            self.save.set_block(x, 64, 3, block)
        view = PlanView.over(self.save)
        for x, slots in ((3, 27), (4, 5), (5, 3), (6, 27)):
            with self.subTest(x=x):
                self.assertEqual(view.stored_items((x, 64, 3)),
                                 StoredItems(slots, (), (), ()))

    def test_a_stored_one_is_read_at_its_chunks_version(self):
        self.save.set_block(3, 64, 3, self.CHEST)
        self.store(self.tile(self.IRON, 3, 64, 3))
        view = PlanView.over(self.save)
        self.assertEqual(view.chunk_version((3, 64, 3)), 4903)
        self.assertEqual(view.stored_items((3, 64, 3)), StoredItems(
            27, (StoredStack(4, "minecraft:iron_ingot", 64, 64),), (), ()))
        self.assertEqual(view.stored_items([3, 64, 3]),
                         view.stored_items((3, 64, 3)))

    def test_a_chunk_at_a_version_not_read_is_not_read(self):
        """The chunk's own DataVersion is the one read at: restamped before
        anything reads it, a container there is not read."""
        self.dim.chunk(0, 0).data["DataVersion"] = TagInt(4671)
        self.save.set_block(3, 64, 3, self.CHEST)
        self.store(self.tile(self.IRON, 3, 64, 3))
        view = PlanView.over(self.save)
        self.assertEqual(view.chunk_version((3, 64, 3)), 4671)
        self.assertEqual(view.stored_items((3, 64, 3)),
                         StoredItems(27, (), (), (_unprobed(4671),)))

    def test_a_cell_not_read_says_why(self):
        view = PlanView.over(self.save)
        self.assertEqual(view.stored_items((80, 64, 80)), StoredItems(
            0, (), (), ("chunk (5, 5) is not generated",)))
        alone = PlanView.of({(0, 0, 0): "minecraft:stone"}, elsewhere=None)
        self.assertEqual(alone.stored_items((1, 0, 0)), StoredItems(
            0, (), (), ("(1, 0, 0) is not in the plan, and a view of a plan "
                        "alone reads nothing else",)))

    def test_a_stored_one_of_another_type_is_not_read(self):
        """A block entity whose type is not the one its block holds is
        block-entity integrity, which no rule judges before phase 4; a bare
        type is minecraft's, as the game parses it."""
        self.save.set_block(3, 64, 3, self.CHEST)
        self.save.set_block(4, 64, 3, self.CHEST)
        self.save.set_block(5, 64, 3, self.CHEST)
        hopper = self.tile('{id:"minecraft:hopper",Items:[]}', 3, 64, 3)
        nameless = self.tile("{Items:[]}", 4, 64, 3)
        bare = self.tile('{id:"chest",Items:[{Slot:0b,id:"minecraft:stone",'
                         'count:3}]}', 5, 64, 3)
        self.store(hopper, nameless, bare)
        view = PlanView.over(self.save)
        self.assertEqual(view.stored_items((3, 64, 3)), StoredItems(27, (), (), (
            "the block entity at (3, 64, 3) is a minecraft:hopper, and a "
            "minecraft:chest holds a minecraft:chest: what the game makes of "
            "that is not judged before phase 4",)))
        self.assertEqual(view.stored_items((4, 64, 3)), StoredItems(27, (), (), (
            "the block entity at (4, 64, 3) has no id, and a minecraft:chest "
            "holds a minecraft:chest: what the game makes of that is not judged "
            "before phase 4",)))
        self.assertEqual(view.stored_items((5, 64, 3)).stacks,
                         (StoredStack(0, "minecraft:stone", 3, 64),))

    def test_the_plans_block_entity_where_it_lays_the_cell(self):
        """The plan's block entity where it lays the cell, by the paste's
        rule: with none given the paste clears the world's, and the game
        makes a fresh one; a set (``paste=False``) keeps the world's under a
        block of its type."""
        self.save.set_block(3, 64, 3, self.CHEST)
        self.store(self.tile(self.IRON, 3, 64, 3))
        planned = PlanView.over(self.save, overlay={(3, 64, 3): self.CHEST},
                                block_entities={(3, 64, 3): parse_snbt(self.STONE)})
        self.assertEqual(planned.stored_items((3, 64, 3)).stacks,
                         (StoredStack(0, "minecraft:stone", 3, 64),))
        cleared = PlanView.over(self.save, overlay={(3, 64, 3): self.CHEST})
        self.assertEqual(cleared.stored_items((3, 64, 3)),
                         StoredItems(27, (), (), ()))
        kept = PlanView.over(self.save, overlay={(3, 64, 3): self.CHEST},
                             paste=False)
        self.assertEqual(kept.stored_items((3, 64, 3)).stacks,
                         (StoredStack(4, "minecraft:iron_ingot", 64, 64),))
        child = planned.with_cells(
            {(3, 64, 3): "minecraft:chest[facing=east,type=single]"})
        self.assertEqual(child.stored_items((3, 64, 3)),
                         planned.stored_items((3, 64, 3)))

    def test_a_plan_alone_is_read_as_the_current_game_writes_it(self):
        view = PlanView.of({(0, 0, 0): "minecraft:hopper"},
                           block_entities={(0, 0, 0): parse_snbt(
                               '{id:"minecraft:hopper",Items:[{Slot:2b,'
                               'id:"minecraft:ender_pearl",count:64}]}')})
        self.assertIsNone(view.chunk_version((0, 0, 0)))
        self.assertEqual(view.stored_items((0, 0, 0)), StoredItems(
            5, (StoredStack(2, "minecraft:ender_pearl", 64, 16),), (), ()))
        self.assertIsNone(view.stored_items((1, 0, 0)), "air, by default")

    def test_a_planned_block_entity_in_a_chunk_not_read_is_not_read(self):
        """The plan lays it, but no chunk says the DataVersion it would be
        stored at, so what it holds is not read -- never read as the
        current game's; with no block entity, the fresh one is empty at any
        version."""
        laid = PlanView.over(self.save, overlay={(80, 64, 80): self.CHEST},
                             block_entities={(80, 64, 80): parse_snbt(self.STONE)})
        self.assertIsNone(laid.chunk_version((80, 64, 80)))
        self.assertEqual(laid.stored_items((80, 64, 80)), StoredItems(27, (), (), (
            "what the block entity at (80, 64, 80) holds is not read: chunk "
            "(5, 5) is not generated, so the DataVersion it is stored at is not "
            "known",)))
        bare = PlanView.over(self.save, overlay={(80, 64, 80): self.CHEST})
        self.assertEqual(bare.stored_items((80, 64, 80)),
                         StoredItems(27, (), (), ()))

    def test_a_stored_jukebox_or_decorated_pot_is_not_read(self):
        """A jukebox keeps its disc in ``RecordItem`` and a decorated pot its
        stack in ``item``, neither through ``loadAllItems`` (javap, 26.3 and
        26.2), so one stored holding something is not read, rather than read
        as empty; with none stored, the fresh one the game makes holds
        nothing."""
        self.save.set_block(3, 64, 3, "minecraft:jukebox[has_record=true]")
        self.save.set_block(4, 64, 3, "minecraft:decorated_pot")
        self.save.set_block(5, 64, 3, "minecraft:jukebox")
        self.save.set_block(6, 64, 3, "minecraft:decorated_pot")
        self.store(
            self.tile('{id:"minecraft:jukebox",RecordItem:{'
                      'id:"minecraft:music_disc_cat",count:1}}', 3, 64, 3),
            self.tile('{id:"minecraft:decorated_pot",item:{'
                      'id:"minecraft:iron_ingot",count:64}}', 4, 64, 3))
        view = PlanView.over(self.save)
        self.assertEqual(view.stored_items((3, 64, 3)), StoredItems(1, (), (), (
            "a minecraft:jukebox keeps what it holds in RecordItem, not in "
            "Items: what it holds is not read before phase 4",)))
        self.assertEqual(view.stored_items((4, 64, 3)), StoredItems(1, (), (), (
            "a minecraft:decorated_pot keeps what it holds in item, not in "
            "Items: what it holds is not read before phase 4",)))
        for x in (5, 6):
            with self.subTest(x=x):
                self.assertEqual(view.stored_items((x, 64, 3)),
                                 StoredItems(1, (), (), ()))

    def test_the_worlds_block_entity_in_a_chunk_not_read_is_not_read(self):
        """A set (``paste=False``) keeps the world's block entity under the
        plan's block, and a view made by ``with_cells`` keeps the one its
        view answered under a cell it lays: where the world's chunk is not
        read, whether one is stored there is not known, so what the cell
        holds is not read -- never read as the fresh, empty one. A paste
        clears whatever stands there, so with no block entity of the plan's
        the game makes a fresh one, the chunk read or not."""
        self.dim.chunk(1, 0).data = TagCompound(
            {"DataVersion": TagInt(1493), "Level": TagCompound({})})
        kept = PlanView.over(self.save, overlay={(20, 64, 1): self.CHEST},
                             paste=False)
        found = kept.stored_items((20, 64, 1))
        self.assertEqual((found.slots, found.stacks, found.dropped, len(found.unread)),
                         (27, (), (), 1))
        self.assertTrue(found.unread[0].startswith(
            "what the block entity at (20, 64, 1) holds is not read: the plan "
            "keeps the world's there, and chunk (1, 0) could not be read: "),
            found.unread)
        far = ("what the block entity at (80, 64, 80) holds is not read: the "
               "plan keeps the world's there, and chunk (5, 5) is not generated",)
        set_there = PlanView.over(self.save, overlay={(80, 64, 80): self.CHEST},
                                  paste=False)
        self.assertEqual(set_there.stored_items((80, 64, 80)),
                         StoredItems(27, (), (), far))
        laid = PlanView.over(self.save).with_cells({(80, 64, 80): self.CHEST})
        self.assertEqual(laid.stored_items((80, 64, 80)),
                         StoredItems(27, (), (), far))
        pasted = PlanView.over(self.save, overlay={(20, 64, 1): self.CHEST,
                                                   (80, 64, 80): self.CHEST})
        for cell in ((20, 64, 1), (80, 64, 80)):
            with self.subTest(cell=cell):
                self.assertEqual(pasted.stored_items(cell),
                                 StoredItems(27, (), (), ()))
                turned = pasted.with_cells(
                    {cell: "minecraft:chest[facing=east,type=single]"})
                self.assertEqual(turned.stored_items(cell),
                                 StoredItems(27, (), (), ()))

    def test_a_malformed_cell_is_refused(self):
        view = PlanView.over(self.save)
        for cell in ((1, 2), "cell", (1.0, 2, 3)):
            with self.subTest(cell=cell):
                with self.assertRaises(NBTError):
                    view.stored_items(cell)
                with self.assertRaises(NBTError):
                    view.chunk_version(cell)


class ChunkVersionTests(MachineSceneCase):
    """The DataVersion of the chunk a cell stands in, in a world played
    across an update: chunk (1, 0) made at 26.2's 4903 under 26.3's
    ``level.dat``, every other chunk at 26.3's 5023 -- the scene's own
    making, which the reading must give back."""

    def test_each_chunk_answers_its_own(self):
        _, save = self.scene(5023, older=[(1, 0)])
        view = PlanView.over(save, overlay={(20, 64, 4): "minecraft:stone"})
        self.assertEqual(view.chunk_version((4, 64, 4)), 5023)
        self.assertEqual(view.chunk_version((20, 64, 4)), 4903,
                         "a cell the plan lays is its chunk's too")
        self.assertEqual(view.chunk_version((31, -64, 15)), 4903)
        self.assertEqual(view.chunk_version((-16, 400, -16)), 5023,
                         "past the top, still the chunk's")
        self.assertIsNone(view.chunk_version((100, 64, 100)), "not generated")

    def test_a_container_in_either_is_read_at_its_chunks_version(self):
        """26.2's and 26.3's are both versions the item registry was read
        at, so the same chest reads the same in each."""
        _, save = self.scene(5023, older=[(1, 0)])
        chest = "minecraft:chest[facing=north,type=single,waterlogged=false]"
        stone = '{id:"minecraft:chest",Items:[{Slot:0b,id:"minecraft:stone",count:3}]}'
        view = PlanView.over(save, overlay={(4, 64, 4): chest, (20, 64, 4): chest},
                             block_entities={(4, 64, 4): parse_snbt(stone),
                                             (20, 64, 4): parse_snbt(stone)})
        held = StoredItems(27, (StoredStack(0, "minecraft:stone", 3, 64),), (), ())
        self.assertEqual(view.stored_items((4, 64, 4)), held)
        self.assertEqual(view.stored_items((20, 64, 4)), held)

    def test_a_plan_alone_stands_in_no_chunk(self):
        view = PlanView.of({(0, 0, 0): "minecraft:stone"})
        self.assertIsNone(view.chunk_version((0, 0, 0)))
        self.assertIsNone(view.chunk_version((900, 0, 900)))


def _fixture_save(test, region, level_dat) -> MinecraftSave:
    """A save of one fixture region under the ``level.dat`` the game wrote
    beside it, in a directory the test removes."""
    directory = tempfile.mkdtemp(prefix="plan-view-bounds-")
    test.addCleanup(shutil.rmtree, directory, ignore_errors=True)
    region_dir = os.path.join(directory, "dimensions", "minecraft",
                              "overworld", "region")
    os.makedirs(region_dir)
    shutil.copyfile(region, os.path.join(region_dir, os.path.basename(region)))
    shutil.copyfile(level_dat, os.path.join(directory, "level.dat"))
    return MinecraftSave.load(directory, dimensions=[OVERWORLD])


def _border_file(directory, *, center=(0.0, 0.0), size=100.0,
                 lerp_target=None, lerp_time=0,
                 dimension="overworld") -> None:
    """A world border written into ``dimension`` of the world at
    ``directory`` where the game keeps one --
    ``dimensions/minecraft/<dimension>/data/minecraft/world_border.dat``,
    gzipped, its nine figures under ``data`` as the game's codec names them
    (``WorldBorder.Settings``, javap 26.3) beside a DataVersion. A figure
    given as a tag is written as that tag."""
    def double(value):
        return value if isinstance(value, (TagString, TagDouble)) else TagDouble(value)

    data = TagCompound()
    data["center_x"] = double(center[0])
    data["center_z"] = double(center[1])
    data["damage_per_block"] = TagDouble(0.2)
    data["safe_zone"] = TagDouble(5.0)
    data["warning_blocks"] = TagInt(5)
    data["warning_time"] = TagInt(15)
    data["size"] = double(size)
    data["lerp_time"] = (lerp_time if isinstance(lerp_time, TagDouble)
                         else TagLong(lerp_time))
    data["lerp_target"] = double(size if lerp_target is None else lerp_target)
    handle = NBT()
    handle.kind = "nbt"
    handle.compression = COMPRESSION_GZIP
    handle.root = TagCompound({"data": data, "DataVersion": TagInt(5023)})
    folder = os.path.join(directory, "dimensions", "minecraft", dimension,
                          "data", "minecraft")
    os.makedirs(folder, exist_ok=True)
    handle.save(os.path.join(folder, "world_border.dat"))


class HeightTests(_Scene):
    """``y_range``: the level's floor and top where a cell's chunk is read,
    the game's ``Level.getMinY`` and ``getMaxY`` (``LevelHeightAccessor``,
    a property of the dimension: javap, 26.3, ``PistonBaseBlock.isPushable``
    0-19, 44-63 and 64-83 ask the level), read off what the view has read
    and nothing else -- the vanilla heights, or a data pack's as the
    finished chunks read state them -- and a plan alone's only where it is
    given them."""

    def test_a_finished_chunk_of_each_fixture_world_answers_the_overworlds(self):
        for name, region, level_dat, cell in (
                ("26.2", FIXTURE_REGION, FIXTURE_LEVEL_DAT, (-32 * 16 + 3, 70, 2 * 16 + 5)),
                ("26.3", MODERN_REGION, MODERN_LEVEL_DAT, (-31 * 16 + 3, 70, 5))):
            with self.subTest(world=name):
                save = _fixture_save(self, region, level_dat)
                chunk = (cell[0] >> 4, cell[2] >> 4)
                self.assertEqual(save.dimension(OVERWORLD).chunk_status(*chunk),
                                 "minecraft:full")
                view = PlanView.over(save)
                self.assertEqual(view.y_range(cell), (-64, 319))
                self.assertEqual(view.y_range((cell[0], -1000, cell[2])),
                                 (-64, 319), "the chunk's, whatever the y")

    def test_a_chunk_minecraft_1_17_saved_answers_the_levels_not_its_own(self):
        """The chunk stores 0..255, and the 26.3 game loading it stands the
        overworld's -64 floor and 319 top."""
        save = _fixture_save(self, LEGACY_REGION, LEGACY_LEVEL_DAT)
        cell = (2725, 70, -460)
        accessor = save.dimension(OVERWORLD).blocks(cell[0] >> 4, cell[2] >> 4)
        self.assertEqual((accessor.min_y, accessor.max_y), (0, 255))
        self.assertEqual(PlanView.over(save).y_range(cell), (-64, 319))

    def _strip_chunk_above(self, chunk_xz, top_section):
        """Leave out chunk ``chunk_xz``'s sections above ``top_section``, as
        a tool other than the game might store it."""
        chunk = self.dim.chunk(*chunk_xz)
        data = chunk.data
        sections = data["sections"]
        data["sections"] = TagList(
            [section for section in sections
             if section["Y"] <= top_section], sections.element_type)
        chunk.data = data

    def test_a_chunk_stored_without_its_upper_sections_answers_the_levels(self):
        """Another tool's chunk, its sections above Y=4 left out: the lower
        tier's top is the highest it stored, and the level's is still 319."""
        self._strip_chunk_above((1, 0), 4)
        self.assertEqual(self.dim.blocks(1, 0).max_y, 79)
        view = PlanView.over(self.save)
        self.assertEqual(view.y_range((20, 79, 1)), (-64, 319))
        self.assertEqual(view.y_range((4, 64, 1)), (-64, 319))

    def test_a_dimension_with_no_vanilla_height_is_what_its_chunks_say(self):
        """A dimension a data pack made: the finished chunks the view has
        read state its heights, the lowest floor and the highest top among
        them, so a chunk another tool stored short says less than the
        level until a whole one is read beside it."""
        self._strip_chunk_above((1, 0), 4)
        with mock.patch.object(_plan, "_VANILLA_HEIGHTS", {}):
            view = PlanView.over(self.save)
            self.assertEqual(view.y_range((20, 64, 1)), (-64, 79))
            self.assertIsNone(view.y_range_why((20, 64, 1)))
            self.assertEqual(view.y_range((4, 64, 1)), (-64, 319))
            self.assertEqual(view.y_range((20, 64, 1)), (-64, 319))

    def test_with_no_finished_chunk_read_a_new_chunk_answers_its_own(self):
        """A dimension a data pack made, the view having read no finished
        chunk of the 1.18 or later game's: a chunk that game saved, though
        unfinished, answers its own heights, all there is."""
        self._strip_chunk_above((1, 0), 4)
        chunk = self.dim.chunk(1, 0)
        data = chunk.data
        data["Status"] = TagString("minecraft:features")
        chunk.data = data
        self.assertFalse(self.dim.blocks(1, 0).finished)
        with mock.patch.object(_plan, "_VANILLA_HEIGHTS", {}):
            view = PlanView.over(self.save)
            self.assertEqual(view.y_range((20, 64, 1)), (-64, 79))
            self.assertIsNone(view.y_range_why((20, 64, 1)))

    def test_an_old_chunk_in_a_dimension_with_no_vanilla_height_is_unknown(self):
        """A chunk Minecraft 1.17 saved stores 0..255, which is no level's
        height but that game's: in a dimension a data pack made, with no
        finished chunk of the 1.18 or later game's read, the heights are
        not known, said so, and a push the heights decide is unknown."""
        save = _fixture_save(self, LEGACY_REGION, LEGACY_LEVEL_DAT)
        cell = (2725, 70, -460)
        floor = (cell[0], 0, cell[2])
        with mock.patch.object(_plan, "_VANILLA_HEIGHTS", {}):
            view = PlanView.over(save, overlay={floor: "minecraft:stone"})
            self.assertIsNone(view.y_range(cell))
            why = view.y_range_why(cell)
            self.assertIn("minecraft:overworld has no vanilla height", why)
            self.assertIn("stores its own 0 to 255", why)
            found = motion.pushable(view, floor, "east",
                                    allow_destroy=False, piston_facing="east")
            self.assertIsInstance(found, redstone.Unknown)
            self.assertIn(f"floor and top at {floor} are not known: {why}",
                          found.reason)
        self.assertEqual(PlanView.over(save).y_range(cell), (-64, 319))

    def test_a_data_packs_floor_is_what_the_chunks_read_say(self):
        """A vanilla dimension whose finished chunks stand on another floor:
        a data pack moved it, and the chunks are all there is."""
        for (x, z) in self.CHUNKS:
            chunk = self.dim.chunk(x, z)
            data = chunk.data
            data["yPos"] = TagInt(0)
            data["sections"] = TagList(
                [section for section in data["sections"]
                 if 0 <= section["Y"] <= 15], data["sections"].element_type)
            chunk.data = data
        view = PlanView.over(self.save)
        self.assertEqual(view.y_range((4, 64, 1)), (0, 255))

    def test_the_heights_open_no_region_the_view_did_not_read(self):
        """A world of chunks Minecraft 1.13 to 1.17 saved holds none to read
        its heights off, so a search for one would read the whole world:
        the heights are read off nothing the view did not open, the vanilla
        overworld's here, and an unreadable region elsewhere says nothing
        of them."""
        save = _fixture_save(self, LEGACY_REGION, LEGACY_LEVEL_DAT)
        region_dir = save.dimension(OVERWORLD).region_dir
        for rx in (6, 7, 8):
            shutil.copyfile(LEGACY_REGION, os.path.join(region_dir, f"r.{rx}.-1.mca"))
        with open(os.path.join(region_dir, "r.0.0.mca"), "wb") as handle:
            handle.write(b"\x00\x01 not a region file")
        save = MinecraftSave.load(save.path, dimensions=[OVERWORLD])
        dim = save.dimension(OVERWORLD)
        self.assertEqual(len(dim.available), 5)
        cell = (2725, 70, -460)
        low, zero = (cell[0], -64, cell[2]), (cell[0], 0, cell[2])
        view = PlanView.over(save, overlay={low: "minecraft:stone",
                                            zero: "minecraft:stone"})
        self.assertEqual(view.y_range(cell), (-64, 319))
        self.assertIsNone(view.y_range_why(cell))
        for at, moves in ((low, False), (zero, True)):
            with self.subTest(at=at):
                self.assertIs(motion.pushable(view, at, "down", allow_destroy=False,
                                              piston_facing="down"), moves)
        self.assertEqual(len(list(dim.loaded_regions())), 1)

    def test_a_chunk_not_generated_or_not_read_is_none(self):
        save = _fixture_save(self, FIXTURE_REGION, FIXTURE_LEVEL_DAT)
        self.assertIsNone(save.dimension(OVERWORLD).blocks(-32, 0))
        self.assertIsNone(PlanView.over(save).y_range((-32 * 16, 64, 0)))
        self.assertEqual(PlanView.over(save).y_range_why((-32 * 16, 64, 0)),
                         "the chunk holding it is not read")
        self.dim.chunk(1, 0).data = TagCompound(
            {"DataVersion": TagInt(1493), "Level": TagCompound({})})
        view = PlanView.over(self.save)
        self.assertIsNone(view.y_range((20, 64, 1)))
        self.assertIsNotNone(view.y_range((4, 64, 1)))

    def test_the_vanilla_heights_are_the_lower_tiers(self):
        """The table the view falls back on is the lower tier's own
        fallback, ``Dimension.section_range``'s, in blocks."""
        from heaton_voxel.world import dimension
        self.assertEqual(
            dict(_plan._VANILLA_HEIGHTS),
            {name: (low * 16, high * 16 + 15)
             for name, (low, high) in dimension._VANILLA_SECTIONS.items()})

    def test_a_cell_the_plan_lays_is_its_chunks_too(self):
        save = _fixture_save(self, MODERN_REGION, MODERN_LEVEL_DAT)
        view = PlanView.over(save, overlay={(-31 * 16, 400, 0): "minecraft:stone"})
        self.assertEqual(view.y_range((-31 * 16, 400, 0)), (-64, 319))

    def test_a_plan_alone_has_none_unless_it_is_given_one(self):
        self.assertIsNone(PlanView.of({(0, 0, 0): "minecraft:stone"}).y_range((0, 0, 0)))
        self.assertIsNone(PlanView.of({(0, 0, 0): "minecraft:stone"})
                          .y_range_why((0, 0, 0)), "no floor is no unknown floor")
        given = PlanView.of({(0, 0, 0): "minecraft:stone"}, y_range=(-64, 319))
        for cell in ((0, 0, 0), (900, -900, 900)):
            with self.subTest(cell=cell):
                self.assertEqual(given.y_range(cell), (-64, 319))
        self.assertEqual(PlanView.of({}, y_range=[0, 0]).y_range((0, 0, 0)), (0, 0))

    def test_with_cells_keeps_it(self):
        given = PlanView.of({(0, 0, 0): "minecraft:stone"}, y_range=(0, 255))
        laid = given.with_cells({(1, 0, 0): "minecraft:glass"})
        self.assertEqual(laid.y_range((1, 0, 0)), (0, 255))
        self.assertIsNone(PlanView.of({}).with_cells(
            {(1, 0, 0): "minecraft:glass"}).y_range((1, 0, 0)))
        save = _fixture_save(self, MODERN_REGION, MODERN_LEVEL_DAT)
        over = PlanView.over(save).with_cells({(-31 * 16, 70, 0): "minecraft:glass"})
        self.assertEqual(over.y_range((-31 * 16, 70, 0)), (-64, 319))

    def test_a_malformed_y_range_is_refused_in_its_words(self):
        for given in ((1,), (0, 1, 2), (0.0, 10), (0.5, 10), (True, 10),
                      (5, 4), "0,10", 10, (None, 10)):
            with self.subTest(given=given):
                with self.assertRaises(NBTError) as caught:
                    PlanView.of({}, y_range=given)
                self.assertEqual(str(caught.exception),
                                 f"y_range={given!r}: give the world's lowest "
                                 f"and highest y, two whole numbers")

    def test_a_malformed_cell_is_refused(self):
        with self.assertRaises(NBTError):
            PlanView.of({}, y_range=(0, 1)).y_range((0, 0))


class BorderTests(_Scene):
    """``in_border``: the game's ``WorldBorder.isWithinBounds(BlockPos)``
    (javap 26.3, ``isWithinBounds(DDD)`` 0-53: ``minX <= x < maxX`` and
    ``minZ <= z < maxZ``), each wall clamped to 29,999,984
    (``StaticBorderExtent.updateBox``), from the dimension's border as the
    lower tier reads it; and ``None`` with ``border_why`` where that is not
    known."""

    def test_the_default_border_holds_up_to_its_walls_half_open(self):
        view = PlanView.over(self.save)
        self.assertTrue(view.in_border((29_999_983, 64, 0)))
        self.assertFalse(view.in_border((29_999_984, 64, 0)))
        self.assertTrue(view.in_border((-29_999_984, 64, 0)))
        self.assertFalse(view.in_border((-29_999_985, 64, 0)))
        self.assertTrue(view.in_border((0, 64, 29_999_983)))
        self.assertFalse(view.in_border((0, 64, 29_999_984)))
        self.assertTrue(view.in_border((0, 64, -29_999_984)))
        self.assertIsNone(view.border_why())

    def test_a_border_the_scene_moved_excludes_a_cell_past_it(self):
        _border_file(self.dir, center=(20.0, 8.0), size=10.0)
        view = PlanView.over(MinecraftSave.load(self.dir))
        # Walls at x 15..25 and z 3..13.
        for cell, inside in (((15, 64, 3), True), ((24, 64, 12), True),
                             ((25, 64, 8), False), ((14, 64, 8), False),
                             ((20, 64, 13), False), ((20, 64, 2), False),
                             ((20, -500, 8), True)):
            with self.subTest(cell=cell):
                self.assertIs(view.in_border(cell), inside)
        self.assertIsNone(view.border_why())

    def test_a_cell_the_plan_lays_is_judged_the_same(self):
        _border_file(self.dir, center=(0.0, 0.0), size=10.0)
        view = PlanView.over(MinecraftSave.load(self.dir),
                             overlay={(9, 64, 0): "minecraft:stone"})
        self.assertFalse(view.in_border((9, 64, 0)))
        self.assertFalse(view.with_cells({(1, 64, 1): "minecraft:glass"})
                         .in_border((9, 64, 0)), "with_cells keeps it")

    def test_a_border_on_the_move_is_none_and_border_why_says_so(self):
        _border_file(self.dir, size=100.0, lerp_target=20.0, lerp_time=6000)
        view = PlanView.over(MinecraftSave.load(self.dir))
        self.assertIsNone(view.in_border((0, 64, 0)))
        self.assertIsNone(view.in_border((90, 64, 0)))
        why = view.border_why()
        self.assertIn("minecraft:overworld", why)
        self.assertIn("on the move", why)
        self.assertIn("x -50 to 50 and z -50 to 50", why)
        self.assertIn("x -10 to 10 and z -10 to 10", why)

    def test_a_moving_border_toward_no_number_is_none_naming_it(self):
        _border_file(self.dir, size=100.0, lerp_target=float("nan"),
                     lerp_time=6000)
        view = PlanView.over(MinecraftSave.load(self.dir))
        self.assertIsNone(view.in_border((0, 64, 0)))
        why = view.border_why()
        self.assertIn("lerp_target nan", why)
        self.assertIn("no number", why)

    def test_the_border_read_is_the_views_own_dimensions(self):
        """The nether's border file, not the overworld's, for a view of
        the nether; the overworld keeps the default border."""
        os.makedirs(os.path.join(self.dir, "dimensions", "minecraft",
                                 "the_nether", "region"))
        _border_file(self.dir, size=10.0, dimension="the_nether")
        save = MinecraftSave.load(self.dir)
        nether = PlanView.over(save, dimension="minecraft:the_nether")
        self.assertTrue(nether.in_border((4, 64, 0)))
        self.assertFalse(nether.in_border((6, 64, 0)))
        self.assertTrue(PlanView.over(save).in_border((6, 64, 0)))
        _border_file(self.dir, size=100.0, lerp_target=20.0, lerp_time=6000,
                     dimension="the_nether")
        why = PlanView.over(MinecraftSave.load(self.dir),
                            dimension="minecraft:the_nether").border_why()
        self.assertIn("minecraft:the_nether", why)
        self.assertNotIn("minecraft:overworld", why)

    def test_a_lerp_toward_the_size_it_has_is_a_border_standing_still(self):
        """``WorldBorder.lerpSizeBetween`` 0-33 stands a
        ``StaticBorderExtent`` where the two sizes are equal (javap,
        26.3)."""
        _border_file(self.dir, size=10.0, lerp_target=10.0, lerp_time=6000)
        view = PlanView.over(MinecraftSave.load(self.dir))
        self.assertTrue(view.in_border((4, 64, 0)))
        self.assertFalse(view.in_border((5, 64, 0)))
        self.assertIsNone(view.border_why())

    def test_a_center_past_the_reach_the_game_reads_is_none(self):
        """The codec reads a center only within 29,999,984 either way
        (``WorldBorder.Settings.CODEC``, ``Codec.doubleRange``), and stands
        its default border in place of a file it refuses: the view does
        not read that default as the save's."""
        for figure, center in (("center_x", (30_000_000.0, 0.0)),
                               ("center_z", (0.0, -29_999_985.0)),
                               ("center_x", (float("inf"), 0.0))):
            with self.subTest(center=center):
                _border_file(self.dir, center=center, size=10.0)
                view = PlanView.over(MinecraftSave.load(self.dir))
                self.assertIsNone(view.in_border((0, 64, 0)))
                why = view.border_why()
                self.assertIn(figure, why)
                self.assertIn(repr(center[0] if figure == "center_x"
                                   else center[1]), why)
                self.assertIn("refuses", why)
        _border_file(self.dir, center=(29_999_984.0, -29_999_984.0), size=10.0)
        view = PlanView.over(MinecraftSave.load(self.dir))
        self.assertIsNone(view.border_why(), "both ends are read")
        self.assertTrue(view.in_border((29_999_983, 64, -29_999_984)))

    def test_a_size_that_is_no_number_is_none_naming_it(self):
        _border_file(self.dir, size=float("nan"))
        view = PlanView.over(MinecraftSave.load(self.dir))
        self.assertIsNone(view.in_border((0, 64, 0)))
        why = view.border_why()
        self.assertIn("size nan", why)
        self.assertIn("no number", why)

    def test_a_center_that_is_no_number_is_none_naming_it(self):
        _border_file(self.dir, center=(0.0, float("nan")))
        view = PlanView.over(MinecraftSave.load(self.dir))
        self.assertIsNone(view.in_border((0, 64, 0)))
        self.assertIn("center_z nan", view.border_why())

    def test_the_first_figure_the_codec_reads_is_named(self):
        _border_file(self.dir, center=(float("nan"), 40_000_000.0),
                     size=float("nan"))
        self.assertIn("center_x nan",
                      PlanView.over(MinecraftSave.load(self.dir)).border_why())

    def test_a_border_that_cannot_be_read_is_none_in_the_lower_tiers_words(self):
        folder = os.path.join(self.dir, "dimensions", "minecraft", "overworld",
                              "data", "minecraft")
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, "world_border.dat")
        handle = NBT()
        handle.kind = "nbt"
        handle.compression = COMPRESSION_GZIP
        handle.root = TagCompound({"DataVersion": TagInt(5023)})
        handle.save(path)
        for kind, error in (("no data compound", NBTError), ("no gzip", OSError)):
            with self.subTest(kind=kind):
                if kind == "no gzip":
                    with open(path, "wb") as raw:
                        raw.write(b"\x1f\x8b not a border")
                save = MinecraftSave.load(self.dir)
                with self.assertRaises(error) as caught:
                    save.world_border(OVERWORLD)
                view = PlanView.over(MinecraftSave.load(self.dir))
                self.assertIsNone(view.in_border((0, 64, 0)))
                self.assertEqual(view.border_why(),
                                 f"the world border of minecraft:overworld "
                                 f"could not be read: {caught.exception}")

    def test_a_lerp_time_stored_as_an_infinite_double_cannot_be_read(self):
        _border_file(self.dir, size=10.0, lerp_time=TagDouble(float("inf")))
        view = PlanView.over(MinecraftSave.load(self.dir))
        self.assertIsNone(view.in_border((0, 64, 0)))
        self.assertTrue(view.border_why().startswith(
            "the world border of minecraft:overworld could not be read: "))

    def test_a_figure_stored_as_text_cannot_be_read(self):
        _border_file(self.dir, size=TagString("wide"))
        view = PlanView.over(MinecraftSave.load(self.dir))
        self.assertIsNone(view.in_border((0, 64, 0)))
        self.assertTrue(view.border_why().startswith(
            "the world border of minecraft:overworld could not be read: "))

    def test_the_border_is_read_once(self):
        _border_file(self.dir, size=10.0)
        save = MinecraftSave.load(self.dir)
        view = PlanView.over(save)
        original = save.world_border
        with mock.patch.object(save, "world_border",
                               side_effect=original) as counted:
            view.in_border((0, 64, 0))
            view.border_why()
            view.with_cells({(1, 64, 1): "minecraft:glass"}).in_border((9, 64, 0))
        self.assertEqual(counted.call_count, 1)

    def test_a_view_that_never_asks_never_reads_it(self):
        save = MinecraftSave.load(self.dir)
        with mock.patch.object(save, "world_border",
                               side_effect=AssertionError("read")):
            PlanView.over(save).state((1, 64, 1))

    def test_a_plan_alone_has_no_border(self):
        view = PlanView.of({(0, 0, 0): "minecraft:stone"})
        for cell in ((0, 0, 0), (29_999_984, 0, 0), (10 ** 12, 0, -10 ** 12)):
            with self.subTest(cell=cell):
                self.assertIs(view.in_border(cell), True)
        self.assertIsNone(view.border_why())

    def test_a_malformed_cell_is_refused(self):
        with self.assertRaises(NBTError):
            PlanView.over(self.save).in_border((0, 64))


class PlanBorderTests(unittest.TestCase):
    """A plan alone given its world's border (``PlanView.of(border=)``):
    judged by the same walls as a save's."""

    def test_the_default_border_holds_up_to_its_walls(self):
        view = PlanView.of({}, border=(0, 0, 59999968))
        self.assertTrue(view.in_border((29_999_983, 0, 0)))
        self.assertTrue(view.in_border((-29_999_984, 0, 0)))
        self.assertFalse(view.in_border((29_999_984, 0, 0)))
        self.assertFalse(view.in_border((0, 0, 29_999_984)))
        self.assertIsNone(view.border_why())

    def test_a_small_fractional_border(self):
        """Walls at -2.0 and 3.0 on each axis: a block is in where its own
        coordinate is, the bytecode's ``>=`` and ``<``."""
        view = PlanView.of({}, border=(0.5, 0.5, 5.0))
        for x, inside in ((-2, True), (2, True), (-3, False), (3, False)):
            with self.subTest(x=x):
                self.assertIs(view.in_border((x, 0, 0)), inside)
                self.assertIs(view.in_border((0, 0, x)), inside)

    def test_with_cells_keeps_it(self):
        view = PlanView.of({}, border=(0.5, 0.5, 5.0))
        laid = view.with_cells({(1, 0, 1): "minecraft:stone"})
        self.assertFalse(laid.in_border((3, 0, 0)))
        self.assertTrue(laid.in_border((2, 0, 0)))

    def test_a_border_past_the_reach_is_clamped(self):
        view = PlanView.of({}, border=(29_999_000, 0, 10_000))
        self.assertTrue(view.in_border((29_999_983, 0, 0)))
        self.assertFalse(view.in_border((29_999_984, 0, 0)))
        self.assertFalse(view.in_border((29_993_999, 0, 0)))
        self.assertTrue(view.in_border((29_994_000, 0, 0)))

    def test_a_malformed_border_is_refused_in_its_words(self):
        for given in ((0, 0), (0, 0, 5, 1), (0, 0, 0), (0, 0, -5),
                      (float("nan"), 0, 5), (0, float("inf"), 5),
                      (0, 0, float("inf")), ("0", 0, 5), (True, 0, 5),
                      (0, None, 5), 5, "0,0,5", (0, 0, 10 ** 400),
                      (10 ** 400, 0, 5), (0, -10 ** 400, 5)):
            with self.subTest(given=given):
                with self.assertRaises(NBTError) as caught:
                    PlanView.of({}, border=given)
                self.assertEqual(str(caught.exception),
                                 f"border={given!r}: give the border's center "
                                 f"x, center z and size, three numbers")


class BorderWallsTests(unittest.TestCase):
    """``border_walls``: each wall half the size from the center, clamped
    to ``BORDER_REACH`` (``StaticBorderExtent.updateBox``, ``Mth.clamp``;
    javap 26.3), the one home of where a border's walls stand."""

    def test_the_reaches_are_the_games(self):
        self.assertEqual(_plan.BORDER_REACH, 29_999_984)
        self.assertEqual(_plan.BORDER_CENTER_REACH, 29_999_984)

    def test_unclamped_at_all_four_walls(self):
        self.assertEqual(_plan.border_walls(20.0, 8.0, 10.0),
                         (15.0, 25.0, 3.0, 13.0))
        self.assertEqual(_plan.border_walls(0.5, 0.5, 5.0),
                         (-2.0, 3.0, -2.0, 3.0))
        self.assertEqual(_plan.border_walls(-100, 7, 1),
                         (-100.5, -99.5, 6.5, 7.5))

    def test_clamped_at_all_four_walls(self):
        reach = float(_plan.BORDER_REACH)
        self.assertEqual(_plan.border_walls(0.0, 0.0, 59_999_968.0),
                         (-reach, reach, -reach, reach))
        self.assertEqual(_plan.border_walls(0.0, 0.0, 1e9),
                         (-reach, reach, -reach, reach))
        self.assertEqual(_plan.border_walls(29_999_000.0, -29_999_000.0, 10_000.0),
                         (29_994_000.0, reach, -reach, -29_994_000.0))
        self.assertEqual(_plan.border_walls(0.0, 0.0, float("inf")),
                         (-reach, reach, -reach, reach))

    def test_a_wall_at_nan_stays_nan(self):
        """``Mth.clamp`` is ``value < min ? min : Math.min(value, max)``,
        and ``Math.min`` of NaN is NaN: nothing here judges a figure."""
        walls = _plan.border_walls(0.0, 0.0, float("nan"))
        self.assertTrue(all(math.isnan(wall) for wall in walls))


class ImportTests(unittest.TestCase):
    """The plan reader stands below every reader that uses it: it imports
    nothing from the signal model, survey, light, the builders or
    geometry; blockinfo only at first use, and the generated item registry
    only inside ``stored_items``, at first use. The plan-entry reader it
    re-exports is a leaf of its own (``_plan_entry``), which geometry and
    blockinfo import instead, so neither is pulled above it."""

    def test_it_imports_only_what_stands_below_it(self):
        with open(_plan.__file__, encoding="utf-8") as handle:
            tree = ast.parse(handle.read())
        found = {"." * node.level + (node.module or "") for node in ast.walk(tree)
                 if isinstance(node, ast.ImportFrom) and node.level}
        late: dict[str, set] = {}
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                functions = [(node.name, node)]
            elif isinstance(node, ast.ClassDef):
                functions = [(f"{node.name}.{inner.name}", inner)
                             for inner in node.body
                             if isinstance(inner, (ast.FunctionDef,
                                                   ast.AsyncFunctionDef))]
            else:
                functions = []
            for name, function in functions:
                for inner in ast.walk(function):
                    if isinstance(inner, ast.ImportFrom) and inner.level:
                        late.setdefault("." * inner.level + (inner.module or ""),
                                        set()).add(name)
        self.assertLessEqual(found, {"..blocks", "..block_defaults", "..nbt",
                                     ".block_facts", ".block_registry", ".errors",
                                     "..schem.structure", ".blockinfo",
                                     "._plan_entry", ".item_registry"})
        self.assertEqual(late, {".blockinfo": {"_loaded"},
                                ".item_registry": {"stored_items"}})
        registry = [node for node in ast.walk(tree)
                    if isinstance(node, ast.ImportFrom) and node.level == 1
                    and node.module == "item_registry"]
        inside = [node for node in tree.body
                  if isinstance(node, ast.FunctionDef) and node.name == "stored_items"]
        self.assertEqual(len(inside), 1)
        self.assertEqual(
            len(registry),
            len([node for node in ast.walk(inside[0])
                 if isinstance(node, ast.ImportFrom) and node.level == 1
                 and node.module == "item_registry"]),
            "the item registry is read inside stored_items alone")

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
