"""The static signal model, held to the game's own rules with no game.

``craft.redstone`` ports the game's signal code for twelve families -- the
nine of phase 2, the piston (``PistonBaseBlock``), with its arm
(``PistonHeadBlock``) and the moving piston (``MovingPistonBlock``) in a
table of their own, the trapdoor (``TrapDoorBlock``) and the note block
(``NoteBlock``, held in ``tests/test_note_signal.py``) -- and the rest
rules of five containers beside them.
What is held here:
:class:`Unknown`, a value that refuses to be read as a number; the compass
and the families; local power (``SignalGetter``'s defaults, which
``Level`` overrides none of); the wire (``RedstoneWireBlock``'s connection
rule and its default evaluator's power rule), the one rule dust settles
by; what a comparator reads of a container and of the block behind it, and
the comparator's, the hopper's, the dispenser's and the containers' rest
rules, each read off the jar's bytecode and held to the values the game
gave where it was asked (``ComparatorTests``, ``HopperTests``,
``DispenserTests``, ``ContainerRestTests``); where they settle with the
other families, a comparator's output carried as it settles and contents
a hopper or a firing moves read as unknown (``SettleItemTests``); and
where a declared item net's items go by the hoppers' routes
(``ItemRouteTests``).

The answers the game gave when the cases were run against it (26.3, the
hand cases of ``tools/probe_redstone.py``, whose answers
``fixtures/redstone.json`` holds) are asserted here as numbers, case by
case, each beside the twin that must come out the other way.
``tools/probe_redstone.py`` holds the whole rule to the game over
generated sweeps, and vendors a sample of them with the game's answers,
``fixtures/redstone.json``, read here once (``_committed``):
``CommittedSampleTests`` holds every committed case to the game's answers
token for token, and the sample to the sweeps it was drawn from;
``HandTests`` says each hand case in words, as the game answered it;
``PerturbationTests`` holds the rest rule from the other side, every play
property it constrains moved off what the game found at rest. A case that
holds block entities carries the tag of each (its tiles), which the game
loaded before each question and every test reads it with. What a
container holds is held to the game's contents probe as well
(``fixtures/contents.json``): the values of ``craft.contents`` read each
container the sample holds as the model does, or raw, and every block a
route of items runs through takes and gives any item by any slot.

Every class is defined once: a later task adds methods to the class that
holds its subject, and ``DefinedOnceTests`` fails if a second class of one
name would silently replace the first.
"""

from __future__ import annotations

import ast
import contextlib
import copy
import functools
import importlib
import importlib.util
import inspect
import io
import itertools
import math
import os
import pickle
import random
import re
import shutil
import sys
import tempfile
import unittest
from unittest import mock
from fractions import Fraction
from types import MappingProxyType
from typing import NamedTuple

from fixtures import (
    MODERN_LEVEL_DAT,
    MODERN_REGION,
    contents_cases,
    machine_facts,
    redstone_cases,
)
from heaton_voxel.blocks import AIR_BLOCKS, BlockState
from heaton_voxel.nbt import (
    TAG_COMPOUND,
    TAG_DOUBLE,
    TAG_STRING,
    NBTError,
    TagByte,
    TagCompound,
    TagDouble,
    TagInt,
    TagList,
    TagLong,
    TagShort,
    TagString,
)
from heaton_voxel.snbt import parse_snbt, to_snbt
from heaton_voxel.world import OVERWORLD, MinecraftSave
from heaton_voxel.craft import contents, redstone
from heaton_voxel.craft._plan import (
    VANILLA_FLAGS,
    PlanView,
    WorldFlags,
    loads_as,
    stored_items,
)
from heaton_voxel.craft.block_facts import (
    DATA_VERSION,
    FACES,
    GAME_VERSION,
    WIRE_SIDES,
    WORLD,
    analog_of,
    block_entity_of,
    classes_of,
    facts,
    family_of,
    footing,
    mechanics,
)
from heaton_voxel.craft.block_registry import BLOCK_IDS, properties_of
from heaton_voxel.craft.errors import Refused
from heaton_voxel.craft.redstone import (
    ANALOG_RULES,
    ARM_RESTS,
    BULB_RESTS,
    LECTERN_RESTS,
    SENSOR_RESTS,
    CLOCKWISE,
    CONTAINER_RESTS,
    FAMILIES,
    HORIZONTAL,
    OPPOSITE,
    ROUTED_CONTAINERS,
    SIDES,
    STEP,
    WIRE,
    Driver,
    Finding,
    Jammed,
    ItemContainer,
    ItemRoute,
    Reach,
    ReachReport,
    RestFault,
    RestReport,
    RouteReport,
    Settled,
    Trial,
    Unjudged,
    Unknown,
    Update,
    _any_positive,
    _family,
    _minus_one,
    _not,
    _positive,
    _text,
    _top,
    alternate,
    analog_signal,
    comparator_output,
    comparator_reads,
    comparator_tick,
    considered,
    container_strength,
    control_input,
    diode_input,
    emission,
    incoming_wire,
    item_container,
    item_routes,
    known,
    least_count,
    locked,
    next_update,
    output_sides,
    power_into,
    power_level,
    powered,
    prioritized,
    reach,
    rest_outputs,
    rest_state,
    rest_states,
    settle,
    settle_wires,
    signal,
    stored_output,
    strong,
    strong_into,
    survives,
    ticker,
    torch_fed,
    turns_on,
    unreached,
    unreached_items,
    wire_side,
    wire_sides,
    wire_target,
    worked,
    other_reading,
)
from heaton_voxel.craft.style import Mix
from tests.test_machine_words import barred_words
from tests.test_world import make_save

O = (0, 0, 0)
STONE = "minecraft:stone"
GLASS = "minecraft:glass"
AIR = "minecraft:air"
LAMP = "minecraft:redstone_lamp[lit=false]"
LAMP_LIT = "minecraft:redstone_lamp[lit=true]"
BLOCK = "minecraft:redstone_block"
LEVER_ON = "minecraft:lever[face=floor,facing=north,powered=true]"
#: The lever each spine of the settle grammar starts with (the ``settle``
#: sweep of ``tools/probe_redstone.py``), at rest.
LEVER_OFF = "minecraft:lever[face=floor,facing=east,powered=false]"
TORCH = "minecraft:redstone_torch[lit=true]"
#: A lit wall torch facing east: it hangs on the block west of it.
WALL_TORCH_EAST = "minecraft:redstone_wall_torch[facing=east,lit=true]"
#: A stone button on the floor, unpressed: a signal source no rule here
#: judges, which a rest report names as not judged.
BUTTON = "minecraft:stone_button[face=floor,facing=north,powered=false]"

#: The six blocks of the five families phase 1 judged.
FAMILY_IDS = ("minecraft:redstone_wire", "minecraft:repeater",
              "minecraft:redstone_torch", "minecraft:redstone_wall_torch",
              "minecraft:redstone_lamp", "minecraft:lever")

#: The four blocks of the families that read and hold items.
ITEM_FAMILY_IDS = ("minecraft:comparator", "minecraft:hopper",
                   "minecraft:dispenser", "minecraft:dropper")

HOPPER = "minecraft:hopper[enabled=true,facing=down]"
CHEST = "minecraft:chest[facing=north,type=single,waterlogged=false]"
OBSIDIAN = "minecraft:obsidian"
#: A moving piston facing east, with no block entity unless one is given.
MOVING_EAST = "minecraft:moving_piston[facing=east,type=normal]"

#: The woods 26.3 makes a trapdoor of, each ``minecraft:<wood>_trapdoor``,
#: whose own class is ``TrapDoorBlock`` (``block_facts.classes_of``).
WOODEN_TRAPDOORS = ("acacia", "bamboo", "birch", "cherry", "crimson", "dark_oak",
                    "jungle", "mangrove", "oak", "pale_oak", "poplar", "spruce",
                    "warped")


def piston_of(facing="east", *, extended=False, sticky=False):
    """A piston, or with ``sticky=True`` a sticky one, facing ``facing``."""
    block = "sticky_piston" if sticky else "piston"
    return f"minecraft:{block}[extended={_text(extended)},facing={facing}]"


def arm_of(facing="east", *, sticky=False, short=False):
    """A piston's arm facing ``facing``, of the sticky piston's type with
    ``sticky=True``."""
    kind = "sticky" if sticky else "normal"
    return f"minecraft:piston_head[facing={facing},short={_text(short)},type={kind}]"

#: A world that runs the experimental redstone, as level.dat would say it.
EXPERIMENTAL = WorldFlags(VANILLA_FLAGS.features,
                          ("vanilla", "redstone_experiments"), ())


def dust(power=0, *, north="side", south="side", west="side", east="side"):
    """Dust stored with these sides: a cross unless told otherwise."""
    return (f"minecraft:redstone_wire[east={east},north={north},power={power},"
            f"south={south},west={west}]")


def dot(power=0):
    """Dust stored as a dot, all four sides ``none``."""
    return dust(power, north="none", south="none", west="none", east="none")


def repeater(facing, *, delay=1, locked=False, powered=False):
    """A repeater facing ``facing``: its input side (it gives out of the
    opposite one)."""
    return (f"minecraft:repeater[delay={delay},facing={facing},"
            f"locked={_text(locked)},powered={_text(powered)}]")


def comparator(facing="north", *, mode="compare", powered=False):
    """A comparator facing ``facing``: its input side, the block it reads
    standing there (it gives out of the opposite side)."""
    return (f"minecraft:comparator[facing={facing},mode={mode},"
            f"powered={_text(powered)}]")


def hopper_into(into="down", *, enabled=True):
    """A hopper facing ``into``, the side it pushes into: enabled unless
    told otherwise."""
    return f"minecraft:hopper[enabled={_text(enabled)},facing={into}]"


def held(kind, *stacks) -> TagCompound:
    """A block entity of ``kind`` (a bare type) holding ``stacks``, each
    ``(slot, item, count)`` or ``(slot, item, count, size)`` -- a size given
    by a ``max_stack_size`` component -- as a chunk stores one."""
    entries = []
    for slot, item, count, *size in stacks:
        entry = f'{{Slot:{slot}b,id:"minecraft:{item}",count:{count}'
        if size:
            entry += f',components:{{"minecraft:max_stack_size":{size[0]}}}'
        entries.append(entry + "}")
    return parse_snbt(f'{{id:"minecraft:{kind}",Items:[{",".join(entries)}]}}')


def output(value) -> TagCompound:
    """A comparator's block entity storing ``value`` as its output."""
    return parse_snbt(f'{{id:"minecraft:comparator",OutputSignal:{value}}}')


def bare(kind) -> TagCompound:
    """A block entity of ``kind`` (a bare type) holding nothing but its
    type, which the game's loader fills with its defaults."""
    return parse_snbt(f'{{id:"minecraft:{kind}"}}')


def chest(facing="north", kind="single", *, block="chest"):
    """A dry chest of ``block`` facing ``facing``, ``single`` or the
    ``left`` or ``right`` half of a double chest."""
    return f"minecraft:{block}[facing={facing},type={kind},waterlogged=false]"


def standing(kind, x, y, z) -> TagCompound:
    """An entity of ``kind`` (a bare id) standing at ``(x, y, z)``, as
    entity storage holds one: its id and its position."""
    return TagCompound({"id": TagString(f"minecraft:{kind}"),
                        "Pos": TagList([TagDouble(x), TagDouble(y), TagDouble(z)],
                                       element_type=TAG_DOUBLE)})


#: A trapped chest: its signal is how many players have it open, which
#: reads its block entity (``block_facts``' ``WORLD``), so whatever reads
#: its signal is unknown.
TRAPPED = "minecraft:trapped_chest[facing=north,type=single,waterlogged=false]"


def floored(cells):
    """``cells`` with stone under every cell at ``y = 0`` that has nothing
    under it: the hand cases' "floor"."""
    out = dict(cells)
    for (x, y, z) in cells:
        if y == 0:
            out.setdefault((x, -1, z), STONE)
    return out


def view_of(cells, **kwargs) -> PlanView:
    return PlanView.of(cells, **kwargs)


def _view(case) -> PlanView:
    """A committed case, or one the probe made, as the game's grid level
    held it: its cells with air round them, and its tiles as the block
    entities the game loaded before each question (none for a case that
    holds none)."""
    return PlanView.of(case.cells, block_entities=case.tiles)


_TOOLS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                      "tools")


@functools.lru_cache(maxsize=None)
def _probe():
    """``tools/probe_redstone.py``, for its hand cases and its drawing of
    the sweeps, imported as ``tests/test_probe_redstone.py`` imports it:
    ``tools/`` on the path for the import alone, since the probe imports
    its sibling ``generate_block_defaults`` by bare name."""
    sys.path.insert(0, _TOOLS)
    try:
        return importlib.import_module("probe_redstone")
    finally:
        sys.path.remove(_TOOLS)


class _Spy:
    """A view that records every cell it is asked for, in order."""

    def __init__(self, view):
        self.view = view
        self.asked: list = []

    @property
    def experimental(self):
        return self.view.experimental

    def state(self, cell):
        self.asked.append(cell)
        return self.view.state(cell)

    def why(self, cell):
        return self.view.why(cell)


class _Seeing:
    """A view that keeps a ``seen`` list, as the probe's dispatcher's does:
    every place the model asks it for entities, as ``(kind, cell)``."""

    def __init__(self, view):
        self.view = view
        self.seen: list = []

    def __getattr__(self, name):
        return getattr(self.view, name)


class DefinedOnceTests(unittest.TestCase):
    """A second class of one name replaces the first without a word, and
    its tests stop running; this file is written by several tasks."""

    def test_every_class_here_is_defined_once(self):
        with open(__file__, encoding="utf-8") as handle:
            tree = ast.parse(handle.read())
        names = [node.name for node in tree.body if isinstance(node, ast.ClassDef)]
        twice = sorted({name for name in names if names.count(name) > 1})
        self.assertEqual(twice, [], "add methods to the class that is there")


class ConstantTests(unittest.TestCase):
    """The compass: the game's ``Direction`` and its order."""

    def test_the_sides_are_the_games_direction_order(self):
        self.assertIs(SIDES, FACES)
        self.assertEqual(SIDES, ("down", "up", "north", "south", "west", "east"))

    def test_each_step_is_one_block_and_its_opposite_steps_back(self):
        self.assertEqual(STEP["north"], (0, 0, -1))
        self.assertEqual(STEP["east"], (1, 0, 0))
        self.assertEqual(STEP["up"], (0, 1, 0))
        for side in SIDES:
            with self.subTest(side=side):
                step, back = STEP[side], STEP[OPPOSITE[side]]
                self.assertEqual(sorted(map(abs, step)), [0, 0, 1])
                self.assertEqual(tuple(a + b for a, b in zip(step, back)), (0, 0, 0))
                self.assertNotEqual(OPPOSITE[side], side)
                self.assertEqual(OPPOSITE[OPPOSITE[side]], side)
        self.assertEqual(set(STEP), set(SIDES))

    def test_the_horizontal_sides_are_the_wires_without_its_climb(self):
        self.assertEqual(HORIZONTAL, ("north", "south", "west", "east"))
        self.assertEqual(HORIZONTAL, tuple(side for side in WIRE_SIDES if side))

    def test_clockwise_turns_north_to_east_seen_from_above(self):
        self.assertEqual(CLOCKWISE["north"], "east")
        self.assertEqual(CLOCKWISE["east"], "south")
        for side in HORIZONTAL:
            with self.subTest(side=side):
                dx, _, dz = STEP[side]
                # A quarter turn clockwise seen from above, x east, z south.
                self.assertEqual(STEP[CLOCKWISE[side]], (-dz, 0, dx))
                turned = side
                for _ in range(4):
                    turned = CLOCKWISE[turned]
                self.assertEqual(turned, side)

    def test_the_tables_cannot_be_changed(self):
        for table in (STEP, OPPOSITE, CLOCKWISE, FAMILIES, CONTAINER_RESTS,
                      ANALOG_RULES):
            self.assertIsInstance(table, MappingProxyType)
            with self.assertRaises(TypeError):
                table["north"] = "south"

    def test_dust_is_the_block_the_game_names(self):
        self.assertEqual(WIRE, "minecraft:redstone_wire")
        self.assertIn(WIRE, BLOCK_IDS)
        self.assertEqual(classes_of(WIRE)[0], "RedstoneWireBlock")

    def test_every_public_name_is_there_once(self):
        self.assertEqual(len(redstone.__all__), len(set(redstone.__all__)))
        for name in redstone.__all__:
            self.assertTrue(hasattr(redstone, name), name)


class FamilyTests(unittest.TestCase):
    """The twelve families, the trapdoor and the note block among them, the five containers
    judged at rest beside them, and the arm and the moving piston in a
    table of their own, each by its block's own class."""

    def test_each_family_class_makes_exactly_one_block_but_the_pistons(self):
        """Read off ``block_facts.classes_of``: the dropper's chain holds
        ``DispenserBlock`` too, whose family its own class shadows. The
        piston's family is the stated exception: ``PistonBaseBlock`` is the
        own class of exactly the two pistons, which one rule judges. And
        the piston is the one family ``fixtures/redstone.json`` holds no
        block of: its cases are ``fixtures/level_stage.json``'s. The
        trapdoor's is the second: ``TrapDoorBlock`` is the own class of the
        iron trapdoor, the wooden ones and the four waxed copper ones, which
        one rule judges; the four copper ones that are not waxed have a
        class of their own (``test_no_other_block_is_made_by_a_family_class``).
        The note block's makes the note block alone. The rails' come last:
        ``PoweredRailBlock`` is the own class of the powered rail and the
        activator rail, which one rule judges, and ``RailBlock`` of the
        plain rail; the detector rail's own class is no family."""
        found = {}
        for name in sorted(BLOCK_IDS):
            chain = classes_of(name)
            if chain and chain[0] in FAMILIES:
                found.setdefault(chain[0], []).append(name)
        self.assertEqual(found, {
            "RedstoneWireBlock": ["minecraft:redstone_wire"],
            "RepeaterBlock": ["minecraft:repeater"],
            "RedstoneTorchBlock": ["minecraft:redstone_torch"],
            "RedstoneWallTorchBlock": ["minecraft:redstone_wall_torch"],
            "RedstoneLampBlock": ["minecraft:redstone_lamp"],
            "LeverBlock": ["minecraft:lever"],
            "ComparatorBlock": ["minecraft:comparator"],
            "HopperBlock": ["minecraft:hopper"],
            "DispenserBlock": ["minecraft:dispenser"],
            "DropperBlock": ["minecraft:dropper"],
            "PistonBaseBlock": ["minecraft:piston", "minecraft:sticky_piston"],
            "TrapDoorBlock": sorted(
                ["minecraft:iron_trapdoor"]
                + [f"minecraft:{wood}_trapdoor" for wood in WOODEN_TRAPDOORS]
                + [f"minecraft:waxed_{age}copper_trapdoor"
                   for age in ("", "exposed_", "weathered_", "oxidized_")]),
            "NoteBlock": ["minecraft:note_block"],
            "PoweredRailBlock": ["minecraft:activator_rail",
                                 "minecraft:powered_rail"],
            "RailBlock": ["minecraft:rail"],
        })
        self.assertEqual(len(FAMILIES), 15)
        self.assertEqual(len(set(FAMILIES.values())), 15)
        self.assertEqual(FAMILIES["PistonBaseBlock"], "piston")
        self.assertEqual(FAMILIES["TrapDoorBlock"], "trapdoor")
        self.assertEqual(FAMILIES["NoteBlock"], "note")
        self.assertEqual(redstone.PISTONS, tuple(found["PistonBaseBlock"]))
        self.assertIn("DispenserBlock", classes_of("minecraft:dropper"))
        held = {cell_state.name for case in _committed().document.cases
                for cell_state in case.cells.values()}
        self.assertEqual(held & set(redstone.PISTONS), set())

    def test_the_arm_and_the_moving_piston_are_a_table_of_their_own(self):
        """``ARM_RESTS``: each class the own class of one block, neither a
        signal reader (``family_of`` None, so no family), and no class or
        word in two tables."""
        found = {}
        for name in sorted(BLOCK_IDS):
            chain = classes_of(name)
            if chain and chain[0] in ARM_RESTS:
                found.setdefault(chain[0], []).append(name)
        self.assertEqual(found, {"PistonHeadBlock": [redstone.ARM],
                                 "MovingPistonBlock": [redstone.MOVING]})
        self.assertEqual(dict(ARM_RESTS), {"PistonHeadBlock": "piston arm",
                                           "MovingPistonBlock": "moving piston"})
        self.assertIsInstance(ARM_RESTS, MappingProxyType)
        for name in (redstone.ARM, redstone.MOVING):
            self.assertIsNone(family_of(name), name)
        tables = (FAMILIES, CONTAINER_RESTS, ARM_RESTS)
        classes = [key for table in tables for key in table]
        words = [word for table in tables for word in set(table.values())]
        self.assertEqual(len(classes), len(set(classes)))
        self.assertEqual(len(words), len(set(words)))
        # Read by a block's own class: no block's chain holds either class
        # without it being its own.
        strays = sorted(name for name in BLOCK_IDS
                        if classes_of(name) and classes_of(name)[0] not in ARM_RESTS
                        and set(classes_of(name)) & set(ARM_RESTS))
        self.assertEqual(strays, [])

    def test_no_other_block_is_made_by_a_family_class(self):
        """A block whose classes hold a family's, its own class being none
        of them, would be judged by a family's rule it may not keep: a game
        update that adds one fails here by name. (The wall torch's own
        class is a family's, and its chain holds the standing torch's.)
        The four copper trapdoors that are not waxed are the named
        exception, each with its reason: their own class is
        ``WeatheringCopperTrapDoorBlock``, with ``TrapDoorBlock`` behind it,
        so each stays unjudged, naming phase 4, as the copper chests do
        beside the chest. Each stage but the oxidized one weathers on a
        random tick (``isRandomlyTicking`` is whether
        ``WeatheringCopper.getNext`` has a next stage, javap, 26.3), which
        its reason says and ``block_facts`` is held to. An exception that
        excuses nothing fails as stale."""
        own = ("its own class, WeatheringCopperTrapDoorBlock, is no family's: "
               "{}, and is not judged before phase 4")
        excused = {
            f"minecraft:{age}copper_trapdoor": own.format(
                "it is the last stage and weathers no further"
                if age == "oxidized_"
                else "it weathers on a random tick, which no rule here follows")
            for age in ("", "exposed_", "weathered_", "oxidized_")}
        strays = sorted(
            name for name in BLOCK_IDS
            if classes_of(name) and classes_of(name)[0] not in FAMILIES
            and set(classes_of(name)) & set(FAMILIES))
        self.assertEqual([name for name in strays if name not in excused], [])
        self.assertEqual(sorted(name for name in excused if name not in strays), [],
                         "an exception that excuses nothing is stale")
        for name in sorted(excused):
            with self.subTest(block=name):
                self.assertEqual(classes_of(name)[:2],
                                 ("WeatheringCopperTrapDoorBlock", "TrapDoorBlock"))
                self.assertIsNone(_family(BlockState.parse(name)))
                state = (f"{name}[facing=north,half=top,open=false,powered=false,"
                         f"waterlogged=false]")
                found = next_update(view_of({O: state}), O)
                self.assertIsInstance(found, Unjudged)
                self.assertEqual(_phases(found.reason), {"4"})
                # The reason given: the oxidized stage alone does not tick.
                weathers = "weathers on a random tick" in excused[name]
                self.assertIs(mechanics(name, {
                    "facing": "north", "half": "top", "open": "false",
                    "powered": "false", "waterlogged": "false"}).random_ticks,
                    weathers)
                self.assertIs(weathers, "oxidized" not in name)

    def test_each_container_rest_class_makes_exactly_one_block(self):
        found = {}
        for name in sorted(BLOCK_IDS):
            chain = classes_of(name)
            if chain and chain[0] in CONTAINER_RESTS:
                found.setdefault(chain[0], []).append(name)
        self.assertEqual(found, {
            "ChestBlock": ["minecraft:chest"],
            "BarrelBlock": ["minecraft:barrel"],
            "FurnaceBlock": ["minecraft:furnace"],
            "SmokerBlock": ["minecraft:smoker"],
            "BlastFurnaceBlock": ["minecraft:blast_furnace"],
        })
        # A table of their own: no class and no word is in both.
        self.assertEqual(set(CONTAINER_RESTS) & set(FAMILIES), set())
        self.assertEqual(set(CONTAINER_RESTS.values()) & set(FAMILIES.values()),
                         set())

    def test_a_block_whose_chain_holds_a_container_rest_class_is_not_judged_as_one(self):
        """The trapped chest and the copper chests hold ``ChestBlock`` among
        their classes without it being their own: each stays unjudged,
        naming phase 4, rather than being judged as a chest. A game update
        that adds another fails here by name."""
        strays = sorted(
            name for name in BLOCK_IDS
            if classes_of(name) and classes_of(name)[0] not in CONTAINER_RESTS
            and set(classes_of(name)) & set(CONTAINER_RESTS))
        self.assertEqual(strays, sorted(
            ["minecraft:trapped_chest"]
            + [f"minecraft:{waxed}{age}copper_chest" for waxed in ("", "waxed_")
               for age in ("", "exposed_", "weathered_", "oxidized_")]))
        for name in strays:
            with self.subTest(block=name):
                state = f"{name}[facing=north,type=single,waterlogged=false]"
                found = next_update(view_of(floored({O: state})), O)
                self.assertIsInstance(found, Unjudged)
                self.assertEqual(_phases(found.reason), {"4"})

    def test_the_five_phase_1_families_hold_no_block_entity_and_none_of_the_nine_ticks_at_random(self):
        """So nothing but an update changes them, and the four that hold a
        block entity hold the type and the slots the generated facts give
        it (``block_entity_of``): a comparator its output alone, a hopper 5
        slots, a dispenser and a dropper 9."""
        for name in FAMILY_IDS + ITEM_FAMILY_IDS:
            for props in _states_of(name):
                with self.subTest(block=name, props=props):
                    record = mechanics(name, props)
                    self.assertFalse(record.random_ticks)
                    self.assertEqual(record.block_entity, name in ITEM_FAMILY_IDS)
        for name in FAMILY_IDS:
            self.assertIsNone(block_entity_of(name))
        self.assertEqual([block_entity_of(name) for name in ITEM_FAMILY_IDS], [
            ("minecraft:comparator", -1), ("minecraft:hopper", 5),
            ("minecraft:dispenser", 9), ("minecraft:dropper", 9)])

    def test_every_footing_of_the_nine_is_one_the_model_reads(self):
        """``survives`` reads four kinds, and a game update that gives one
        of the nine another kind fails here by name: the comparator stands
        on a rigid top as the repeater does, and the hopper, the dispenser
        and the dropper anywhere."""
        for name in FAMILY_IDS + ITEM_FAMILY_IDS:
            for props in _states_of(name):
                rule = footing(name, props)
                with self.subTest(block=name, props=props, rule=rule):
                    self.assertIsInstance(rule, tuple)
                    self.assertLessEqual(len(rule), 1)
                    for side, kind in rule:
                        self.assertIn(kind, ("dust", "rigid", "center", "full"))
                        if kind in ("dust", "rigid"):
                            self.assertEqual(side, "down")
        self.assertEqual({footing("minecraft:comparator", props)
                          for props in _states_of("minecraft:comparator")},
                         {(("down", "rigid"),)})
        for name in ITEM_FAMILY_IDS[1:]:
            self.assertEqual({footing(name, props) for props in _states_of(name)},
                             {()}, name)
        # Read as survives reads them: a comparator on glass stands, on a
        # bottom slab it does not; a hopper, a dispenser and a dropper over
        # air stand.
        self.assertIs(survives(view_of({O: comparator(), (0, -1, 0): GLASS}), O), True)
        self.assertIs(survives(view_of({O: comparator(), (0, -1, 0):
                                        "minecraft:smooth_stone_slab[type=bottom]"}), O),
                      False)
        for name in ITEM_FAMILY_IDS[1:]:
            self.assertIs(survives(view_of({O: name}), O), True, name)

    def test_survival_agrees_with_surveys_footing_verdict(self):
        """``survives`` and ``survey.unsupported``'s footing check judge the
        same thing two ways (the generated footing, and survey's adopted and
        hand rules): every footing the six take, against every neighbor of
        a pool that holds them some ways and not others."""
        survey = importlib.import_module("heaton_voxel.craft.survey")
        checked = 0
        for name, props in _FOOTED:
            state = BlockState(name, props)
            (side, _kind), = footing(name, props)
            for neighbor in _NEIGHBORS:
                cells = {O: state, STEP[side]: neighbor}
                view = view_of(cells)
                found = survey._check(lambda x, y, z: view.state((x, y, z)), O,
                                      view.state(O))
                footless = any(each.kind == "no footing" for each in found)
                with self.subTest(block=str(state), neighbor=neighbor):
                    self.assertIs(survives(view, O), not footless)
                checked += 1
        self.assertGreater(checked, 400)
        # A lamp stands anywhere, as survey has it.
        self.assertIs(survives(view_of({O: LAMP}), O), True)

    def test_survival_agrees_with_survey_over_the_hand_and_update_cases(self):
        """The same two verdicts over every cell of the families in the
        probe's hand cases, and over the center of each of the update
        sweep's first 512 cases as the probe draws them -- its
        neighbors drawn from the side, signal and footing pools. The
        committed cases, where the game's own answer joins them, are the
        next test's."""
        survey = importlib.import_module("heaton_voxel.craft.survey")
        probe = _probe()
        pools = probe.make_pools()
        asked = [(made, sorted(made.cells)) for made in probe.hand_cases()]
        asked += [(made, [made.center]) for made in
                  (probe.update_case(index, pools) for index in range(512))]
        checked = 0
        for made, cells in asked:
            view = _view(made)
            for cell in cells:
                state = view.state(cell)
                if _family(state) is None:
                    continue
                found = survey._check(lambda x, y, z: view.state((x, y, z)), cell, state)
                footless = any(each.kind == "no footing" for each in found)
                with self.subTest(case=f"{made.sweep} {made.index}", cell=cell):
                    self.assertIs(survives(view, cell), not footless, str(state))
                checked += 1
        self.assertGreater(checked, 550)

    def test_survival_agrees_with_survey_and_the_game_over_the_committed_cases(self):
        """Over the committed sample: every cell of the families in each
        hand case of either hand sweep, and the center of each update case
        of the families -- the items' among them -- which the game was asked
        about: there the game's answer to ``survives``, the model's and
        survey's footing verdict (no ``"no footing"`` fault) are one
        answer, and elsewhere the model's and survey's."""
        survey = importlib.import_module("heaton_voxel.craft.survey")
        checked = asked = centers = 0
        for case in (_sweep("hand") + _sweep("update") + _sweep("hand_items")
                     + _sweep("item_update")):
            view = _view(case)
            game = {}
            for token, said in zip(case.asks, case.game):
                ask = redstone_cases.parse_ask(token)
                if ask.kind == "survives":
                    game[ask.cell or case.center] = said
            if case.sweep in ("update", "item_update"):
                cells = [case.center] if _family(case.cells[case.center]) else []
                centers += len(cells)
            else:
                cells = [cell for cell, state in _ordered_items(case.cells)
                         if _family(state) is not None]
            for cell in cells:
                state = view.state(cell)
                found = survey._check(lambda x, y, z: view.state((x, y, z)), cell, state)
                held = not any(each.kind == "no footing" for each in found)
                with self.subTest(case=f"{case.sweep} {case.index}", cell=cell):
                    self.assertIs(survives(view, cell), held, _shown(case))
                    if cell in game:
                        self.assertEqual(game[cell], "1" if held else "0", _shown(case))
                checked += 1
                asked += cell in game
        self.assertGreaterEqual(asked, centers)
        self.assertGreater(centers, len(_sweep("update")))
        self.assertGreater(checked, asked)


def _fill(count: int, stack: int) -> list:
    """``count`` items of one kind, slot by slot, ``stack`` to a slot, as the
    ``(count, size)`` pairs ``container_strength`` reads."""
    full, left = divmod(count, stack)
    return [(stack, stack)] * full + ([(left, stack)] if left else [])


def _exact(stacks, slots: int) -> int:
    """The container formula in exact rational arithmetic, which is not the
    game's: what a fill would read with no float32 rounding."""
    total = sum(Fraction(count, size) for count, size in stacks) / slots
    return math.floor(total * 14) + (1 if total > 0 else 0)


def _chest_read(cells: dict, cell) -> tuple:
    """The cells whose slots a comparator reads of the chest at ``cell``,
    its first half first, found as ``ChestBlock.combine`` finds them
    (javap, 26.3) and not by the model. A half pairs with the cell on its
    connected side -- its facing turned clockwise for a left half,
    counterclockwise for a right one (``ChestBlock.getConnectedDirection``
    0-35) -- where that holds a chest of its own block, the other half,
    facing alike (``DoubleBlockCombiner.combineWithNeigbour`` 128-181, the
    game's spelling), and the two are one container, the right half's
    slots first (``ChestBlock.getBlockType`` 0-36: the right half is the
    first; ``CompoundContainer.getItem`` 0-44). A single chest, and a half
    that pairs with nothing, is its own cell alone (84-98, 259-268).
    Whether one is blocked is :func:`_conducts_over`'s."""
    state = cells[cell]
    half, facing = state.properties["type"], state.properties["facing"]
    if half == "single":
        return (cell,)
    side = CLOCKWISE[facing] if half == "left" else OPPOSITE[CLOCKWISE[facing]]
    partner = tuple(at + step for at, step in zip(cell, STEP[side]))
    other = cells.get(partner)
    if (other is None or other.name != state.name
            or other.properties["type"] in ("single", half)
            or other.properties["facing"] != facing):
        return (cell,)
    return (cell, partner) if half == "right" else (partner, cell)


def _conducts_over(cells: dict, cell) -> bool:
    """Whether a block that conducts stands over ``cell``, which blocks a
    chest there (``ChestBlock.isBlockedChestByBlock`` 0-17, javap, 26.3):
    a comparator reads 0 of it, and of the half that pairs with it
    (``DoubleBlockCombiner.combineWithNeigbour`` 21-40 for the chest read,
    184-203 for the half it pairs with)."""
    over = cells.get((cell[0], cell[1] + 1, cell[2]))
    return over is not None and facts(over.name, over.properties).conductor


class ContainerStrengthTests(unittest.TestCase):
    """What a comparator reads of a container, and the fewest items that
    read a level: the game's ``AbstractContainerMenu
    .getRedstoneSignalFromContainer`` and ``Mth.lerpDiscrete`` (javap,
    26.3) -- each filled slot's count over its stack's size, summed in slot
    order, over the slots, stepped by ``lerpDiscrete`` (0 to 15 unless a
    stack holds more than its size) -- every operation float32, the slot
    count's conversion among them. The hand values are the game's: every
    fill of :attr:`ANSWERED` and :attr:`PARTED`, and a double chest's two
    orders, was answered by the game's own method in the 26.3 jar on
    2026-11-23, over containers ``BlockEntity.loadStatic`` made from stored
    tags and over ``SimpleContainer`` and ``CompoundContainer`` values; the
    hopper's least counts, and the fills that tell apart the roundings no
    answered fill parts, follow from that bytecode by hand, each worked in
    its docstring."""

    #: Fills the game answered, as ``(stacks, slots, reading)``: each stack
    #: ``(count, size)``, its size its item's or its ``max_stack_size``
    #: component's.
    ANSWERED = (
        # a hopper: 41 of a 64-stack and four singles read 2, 42 read 3
        ([(41, 64)] + [(1, 64)] * 4, 5, 2),
        ([(42, 64)] + [(1, 64)] * 4, 5, 3),
        # 64 ender pearls, a stack of 16, kept in one slot of a chest: 4.0
        ([(64, 16)], 27, 3),
        # one ender pearl, stored with no count
        ([(1, 16)], 27, 1),
        # five stone given a size of 5, and five whose size component is
        # removed, a size of 1
        ([(5, 5)], 27, 1),
        ([(5, 1)], 27, 3),
        # a chest of one stone stored at a count of 120, which the bytecode
        # loads as 1 (``_plan.stored_items``): the game's 1 there shows the
        # entry kept, not its count, since in that chest any count kept from
        # 1 to 123 reads 1 and a dropped entry 0; and a chest of 9 dirt
        ([(1, 64)], 27, 1),
        ([(9, 64)], 27, 1),
        # a copper chest of 64 stone, a barrel of one sword, a dropper of 64
        # stone, a furnace of 64 iron, a brewing stand of 64 blaze powder
        ([(64, 64)], 27, 1),
        ([(1, 1)], 27, 1),
        ([(64, 64)], 9, 2),
        ([(64, 64)], 3, 5),
        ([(64, 64)], 5, 3),
        # a hopper of five swords given a size of 64
        ([(5, 64)], 5, 1),
        # a chest left with nothing it can hold
        ([], 27, 0),
    )

    #: Fills of stone given sizes by a ``max_stack_size`` component, where
    #: float32 and exact arithmetic part: the game read each a level under
    #: what exact arithmetic gives. Three of the game's roundings are told
    #: apart among them: every row reads otherwise with the sum left
    #: unrounded, the first five with the division by the slots left
    #: unrounded, and the last with each slot's share left unrounded. No
    #: fill the game answered parts the other two, the product's and the
    #: slot count's; fills worked by hand from the bytecode do, below.
    PARTED = (
        ([(4, 7), (32, 64)], 3, 5),
        ([(4, 7), (32, 64)], 5, 3),
        ([(1, 7), (6, 12)], 9, 1),
        ([(2, 7), (3, 3)], 9, 2),
        ([(1, 7), (10, 10), (10, 10)], 3, 10),
        ([(6, 12), (7, 12), (5, 12)], 3, 7),
    )

    #: The containers and sizes every least count is held over (a decorated
    #: pot's 1 to a double chest's 54; the three sizes the game's items
    #: have).
    SLOTS = (1, 3, 5, 9, 27, 54)
    SIZES = (1, 16, 64)
    #: Two sizes only a ``max_stack_size`` component gives, whose shares are
    #: no binary fractions: the fill worked without listing its full slots
    #: is held over them too.
    COMPONENT_SIZES = (7, 14)

    def refused(self, function, *args, **kwargs) -> str:
        with self.assertRaises(NBTError) as caught:
            function(*args, **kwargs)
        return str(caught.exception)

    def test_a_hopper_of_64_stacks_reads_2_3_4_and_15_at_23_46_69_and_320(self):
        """By hand from the bytecode: a hopper's 5 slots of 64-stacks hold
        320 items, and ``n`` of them read ``floor(14 n / 320) + 1``. So 2
        needs ``14 n >= 320``, 23 items; 3 needs ``14 n >= 640``, 46; 4
        needs ``14 n >= 960``, 69; and 15 every slot full. Float32 moves
        none of them across a step: the nearest, 23, comes to 1.00625
        before the floor, and 320 is 5.0 over 5 slots, which float32 holds
        exactly."""
        for level, count in ((2, 23), (3, 46), (4, 69), (15, 320)):
            with self.subTest(level=level):
                self.assertEqual(least_count(level, slots=5), count)
                self.assertEqual(least_count(level, slots=5, stack=64), count)
                self.assertEqual(container_strength(_fill(count, 64), 5), level)
                self.assertEqual(container_strength(_fill(count - 1, 64), 5),
                                 level - 1)

    def test_the_reading_is_the_games_on_every_fill_it_answered(self):
        for stacks, slots, reading in self.ANSWERED:
            with self.subTest(stacks=stacks, slots=slots):
                self.assertEqual(container_strength(stacks, slots), reading)
                self.assertEqual(container_strength(iter(stacks), slots), reading)

    def test_every_committed_container_reads_by_the_formula_as_the_game_read_it(self):
        """Over the committed analog sweep: every analog signal the game gave
        of a container a comparator reads by the container formula -- a
        block of a ``"container"`` rule of ``ANALOG_RULES``, or a chest of
        the ``"chest"`` rule -- is ``container_strength`` over its tile as
        the game loads it (``_plan.stored_items``), past 15 where a stack
        holds more than its size: the arithmetic held to the game apart from
        the comparator that reads it. A chest is read as
        ``ChestBlock.getAnalogOutputSignal`` combines it (javap, 26.3),
        its halves found from that bytecode and not by the model
        (:func:`_chest_read`): a half and the half it pairs with as one
        container of 54 slots, the right half's first, and 0 where a block
        that conducts stands over either (:func:`_conducts_over`; a cat
        sitting on one, the other thing that blocks a chest, is an entity,
        and the probe's grid holds none). No double chest of the sweep reads
        otherwise with its left half first: the two orders the game read
        apart are held by
        ``test_float32_reads_a_level_under_exact_arithmetic_where_the_game_does``.
        The probe's gate 3 holds the same of every block of a
        ``"container"`` rule and every single chest nothing blocks before it
        writes (``probe.arithmetic_faults``)."""
        checked, paired = 0, 0
        for case in _sweep("analog"):
            for token, said in zip(case.asks, case.game):
                ask = redstone_cases.parse_ask(token)
                if ask.kind != "analog":
                    continue
                state = case.cells[ask.cell]
                rules = {ANALOG_RULES[name] for name in classes_of(state.name)
                         if name in ANALOG_RULES}
                if rules == {"container"}:
                    read = (ask.cell,)
                elif rules == {"chest"}:
                    read = _chest_read(case.cells, ask.cell)
                else:
                    continue
                with self.subTest(case=case.index, ask=token):
                    if rules == {"chest"} and any(_conducts_over(case.cells, cell)
                                                  for cell in read):
                        self.assertEqual(_unseen(said), "0", _shown(case))
                    else:
                        held = [stored_items((case.tiles or {}).get(cell),
                                             slots=block_entity_of(case.cells[cell].name)[1])
                                for cell in read]
                        self.assertEqual([each.unread for each in held], [()] * len(read),
                                         _shown(case))
                        self.assertEqual(str(container_strength(
                            [(stack.count, stack.size) for each in held
                             for stack in each.stacks], sum(each.slots for each in held))),
                            _unseen(said), _shown(case))
                checked += 1
                paired += len(read) == 2
        self.assertGreater(checked, 10)
        self.assertGreater(paired, 0)
        self.assertEqual(_probe().arithmetic_faults(_sweep("analog")), [])

    def test_float32_reads_a_level_under_exact_arithmetic_where_the_game_does(self):
        """Every operation is rounded to float32, in slot order: exact
        arithmetic reads each fill of :attr:`PARTED` a level higher than
        the game did, and reads a double chest's halves alike in either
        order, where the game read its right half first as 1 and its left
        half first as 2 (stone of size 5 and 7, a ``CompoundContainer`` of
        two 27-slot halves)."""
        for stacks, slots, reading in self.PARTED:
            with self.subTest(stacks=stacks, slots=slots):
                self.assertEqual(container_strength(stacks, slots), reading)
                self.assertEqual(_exact(stacks, slots), reading + 1)
        right, left = [(4, 5), (6, 7), (4, 5)], [(3, 5), (4, 5)]
        self.assertEqual(container_strength(right + left, 54), 1)
        self.assertEqual(container_strength(left + right, 54), 2)
        self.assertEqual(_exact(right + left, 54), 2)
        self.assertEqual(_exact(left + right, 54), 2)

    def test_the_product_is_rounded_to_float32_before_the_floor(self):
        """``Mth.lerpDiscrete`` multiplies in float32 (its ``fmul``) before
        ``Mth.floor``, and that rounding decides a reading. Worked by hand
        from the bytecode: a hopper of 45 stone of size 14 holds three full
        slots and 3. Float32 rounds the share 3/14 up to 0.21428572 and the
        sum 3 + 3/14 down to 3.2142856, which over 5 slots is 0.64285713,
        under 9/14; 14 times that is 8.99999988, 2**-23 under 9, and the
        float32 nearest it is 9.0, since float32's neighbors of 9 lie
        2**-20 away. So the product floors to 9 and the hopper reads 10,
        and 45 is the least count for 10, where 44 floors to 8 and reads 9.
        Left unrounded, the product would floor to 8 and read 9, and the
        least count for 10 would be 46."""
        hopper = [(14, 14)] * 3 + [(3, 14)]
        self.assertEqual(container_strength(hopper, 5), 10)
        self.assertEqual(container_strength(hopper[:3] + [(2, 14)], 5), 9)
        self.assertEqual(least_count(10, slots=5, stack=14), 45)

    def test_a_fill_slot_by_slot_sums_its_partial_slot_last(self):
        """A container filled slot by slot holds its full slots first and
        its partial slot last, and the game sums its slots in slot order,
        which decides a reading where a share is no binary fraction. Worked
        by hand from the bytecode: 45 stone of size 7 in 9 slots are six
        full slots and 3. Float32 rounds the share 3/7 up to 0.42857143 and
        the sum 6 + 3/7 down to 6.4285712, under 45/7, which over 9 slots
        is 0.71428567 and 14 times that 9.9999994, held by float32 as
        10 - 2**-20: it floors to 9 and reads 10, so the least count for 11
        is 46. Summed with the partial slot first, the same 45 come to
        6.4285717, over 45/7, and read 11 -- as exact arithmetic, which is
        not the game's, would."""
        fill = [(7, 7)] * 6 + [(3, 7)]
        self.assertEqual(container_strength(fill, 9), 10)
        self.assertEqual(container_strength(fill[-1:] + fill[:-1], 9), 11)
        self.assertEqual(_exact(fill, 9), 11)
        self.assertEqual(least_count(11, slots=9, stack=7), 46)

    def test_the_slot_count_is_rounded_to_float32_too(self):
        """``(float) getContainerSize()`` is an ``i2f``, which rounds to the
        nearest float32 like every other step: 2**24 + 1 slots divide as
        2**24, a tie, to even. So 2**24 unstackable items, one slot short of
        full, come to 1.0 and read 15. Divided by 2**24 + 1 they would come
        to 1 - 2**-24 and read 14, and since a sum of full slots stands at
        2**24 in float32, no count would read 15."""
        self.assertEqual(least_count(15, slots=2 ** 24 + 1, stack=1), 2 ** 24)

    def test_an_empty_slot_adds_nothing(self):
        """``ItemStack.isEmpty``: a count of 0 or less is no stack."""
        self.assertEqual(container_strength([(0, 64), (-5, 64)], 5), 0)
        self.assertEqual(container_strength([(0, 64), (64, 64), (-1, 16)], 5),
                         container_strength([(64, 64)], 5))

    def test_container_strength_refuses_what_no_container_holds(self):
        for slots in (0, -1, True, 2.5, "27", None):
            with self.subTest(slots=slots):
                self.assertEqual(self.refused(container_strength, [], slots),
                                 f"a container has at least one slot, not "
                                 f"{slots!r}")
        self.assertEqual(self.refused(container_strength, [], 2 ** 31),
                         "a container's size is the game's int, at most "
                         "2147483647 slots, not 2147483648")
        for stacks in (None, 5):
            with self.subTest(stacks=stacks):
                self.assertEqual(self.refused(container_strength, stacks, 5),
                                 f"the stacks are (count, size) pairs in slot "
                                 f"order, not {stacks!r}")
        self.assertEqual(self.refused(container_strength, [(1, 64)] * 6, 5),
                         "more than 5 stacks for 5 slots: a slot holds one stack")
        for stack in ((1,), (1, 64, 0), "ab", {1: 64}, 7):
            with self.subTest(stack=stack):
                self.assertEqual(self.refused(container_strength, [stack], 5),
                                 f"a stack is a (count, size) pair, not "
                                 f"{stack!r}")
        for count in (1.5, True, "1", None):
            with self.subTest(count=count):
                self.assertEqual(self.refused(container_strength, [(count, 64)], 5),
                                 f"a stack's count is a whole number of items, "
                                 f"not {count!r}")
        self.assertEqual(self.refused(container_strength, [(100, 99)], 5),
                         "a stack holds 1 to 99 items, not 100")
        for size in (0, 100, True, 1.5, None):
            with self.subTest(size=size):
                self.assertEqual(self.refused(container_strength, [(1, size)], 5),
                                 f"a stack holds 1 to 99 items, not {size!r}")

    def test_least_count_is_the_fewest_items_that_read_a_level(self):
        """For every level 1 to 15, slots 1, 3, 5, 9, 27 and 54 and stacks of
        1, 16 and 64, filled slot by slot: the least count reads the level
        and one fewer reads less. Where the whole container holds 14 items
        or fewer, its first item alone reads ``floor(14 / items) + 1``, 2
        or more, so some levels no count reads; the refusal says so and
        names exactly the levels the counts read."""
        refused = set()
        for slots in self.SLOTS:
            for stack in self.SIZES:
                readings = None
                for level in range(1, 16):
                    with self.subTest(slots=slots, stack=stack, level=level):
                        try:
                            count = least_count(level, slots=slots, stack=stack)
                        except NBTError as caught:
                            refused.add((slots, stack))
                            if readings is None:
                                readings = sorted({
                                    container_strength(_fill(n, stack), slots)
                                    for n in range(slots * stack + 1)})
                            self.assertNotIn(level, readings)
                            self.assertEqual(
                                str(caught),
                                f"{slots} slots of {stack}-stacks never read "
                                f"{level}: they read "
                                f"{', '.join(map(str, readings[:-1]))} and "
                                f"{readings[-1]}")
                            continue
                        self.assertEqual(
                            container_strength(_fill(count, stack), slots), level)
                        self.assertLess(
                            container_strength(_fill(count - 1, stack), slots), level)
        self.assertEqual(refused, {(1, 1), (3, 1), (5, 1), (9, 1)})

    def test_least_count_refuses_what_no_comparator_reads_in_order(self):
        """The four refusals, each in its own words, in this order: the
        level, the slots, the stack, and a level no count reads, which
        names the levels every count does."""
        for level in (-1, 16, True, 2.0, "3", None):
            with self.subTest(level=level):
                self.assertEqual(self.refused(least_count, level, slots=5),
                                 f"a comparator reads 0..15, not {level!r}")
        for slots in (0, -2, True, 2.5, "5", None):
            with self.subTest(slots=slots):
                self.assertEqual(self.refused(least_count, 3, slots=slots),
                                 f"a container has at least one slot, not "
                                 f"{slots!r}")
        for stack in (0, 100, True, 1.5, "64", None):
            with self.subTest(stack=stack):
                self.assertEqual(self.refused(least_count, 3, slots=5, stack=stack),
                                 f"a stack holds 1 to 99 items, not {stack!r}")
        self.assertEqual(self.refused(least_count, 1, slots=5, stack=1),
                         "5 slots of 1-stacks never read 1: they read 0, 3, 6, "
                         "9, 12 and 15")
        self.assertEqual(self.refused(least_count, 1, slots=9, stack=1),
                         "9 slots of 1-stacks never read 1: they read 0, 2, 4, "
                         "5, 7, 8, 10, 11, 13 and 15")
        self.assertEqual(self.refused(least_count, 4, slots=3, stack=1),
                         "3 slots of 1-stacks never read 4: they read 0, 5, 10 "
                         "and 15")
        self.assertEqual(self.refused(least_count, 7, slots=1, stack=1),
                         "1 slots of 1-stacks never read 7: they read 0 and 15")
        self.assertEqual(self.refused(least_count, 16, slots=0, stack=0),
                         "a comparator reads 0..15, not 16")
        self.assertEqual(self.refused(least_count, 1, slots=0, stack=0),
                         "a container has at least one slot, not 0")
        self.assertEqual(self.refused(least_count, 1, slots=5, stack=0),
                         "a stack holds 1 to 99 items, not 0")
        self.assertEqual(self.refused(least_count, 1, slots=2 ** 31),
                         "a container's size is the game's int, at most "
                         "2147483647 slots, not 2147483648")
        for slots, stack in ((1, 1), (5, 64), (54, 16)):
            self.assertEqual(least_count(0, slots=slots, stack=stack), 0)
        with self.assertRaises(TypeError):
            least_count(3, 5)                       # slots is named

    def test_a_fill_of_one_kind_is_read_without_listing_its_full_slots(self):
        """``least_count`` reads a slot-by-slot fill as ``redstone._filled``
        works it, without listing the full slots: each adds exactly 1.0,
        and float32 counts whole numbers exactly up to ``2 ** 24``, where
        one more rounds back (ties to even). The premise is held to float32
        itself; the reading to ``container_strength`` over the listed fill
        at every slot's edge and every least count of the grid; and it
        never falls as items are added, which the search for a least count
        stands on -- over the sizes items have and two a component gives.
        Its one partial share is rounded before it is added, as the listed
        fill's is: no container the game has tells that apart, but other
        slot counts, which ``least_count`` takes as readily, do -- 13 or
        19, where the share 5/7 added unrounded reads a level under the
        listed fill -- so there it is held at every count. Past ``2 ** 24``
        full slots the sum stands, so a container of ``2 ** 25``
        unstackable slots reads 8 at most."""
        total = float(2 ** 24 - 2)
        sums = []
        for _ in range(4):
            total = redstone._f32(total + redstone._f32(64 / 64))
            sums.append(total)
        self.assertEqual(sums, [2.0 ** 24 - 1, 2.0 ** 24, 2.0 ** 24, 2.0 ** 24])
        for slots in self.SLOTS:
            for stack in self.SIZES + self.COMPONENT_SIZES:
                with self.subTest(slots=slots, stack=stack):
                    most = slots * stack
                    reads = [redstone._filled(n, slots, stack)
                             for n in range(most + 1)]
                    drops = [n for n in range(1, most + 1)
                             if reads[n] < reads[n - 1]]
                    self.assertEqual(drops, [])
                    edges = {min(most, max(0, k * stack + step))
                             for k in range(slots + 1) for step in (-1, 0, 1)}
                    edges.update(reads.index(level) for level in set(reads))
                    for n in sorted(edges):
                        self.assertEqual(reads[n],
                                         container_strength(_fill(n, stack), slots))
        for slots in (13, 19):
            for stack in self.COMPONENT_SIZES:
                with self.subTest(slots=slots, stack=stack, every_count=True):
                    parted = [n for n in range(slots * stack + 1)
                              if redstone._filled(n, slots, stack)
                              != container_strength(_fill(n, stack), slots)]
                    self.assertEqual(parted, [])
        self.assertEqual(self.refused(least_count, 15, slots=2 ** 25, stack=1),
                         "33554432 slots of 1-stacks never read 15: they read "
                         "0, 1, 2, 3, 4, 5, 6, 7 and 8")


class _SceneCase(unittest.TestCase):
    """A flat save of chunk (0, 0), all air, made fresh for every test:
    what a test writes into it stays in memory."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="redstone-items-")
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        make_save(self.dir, [(0, 0)])
        self.save = MinecraftSave.load(self.dir)
        self.dim = self.save.dimension(OVERWORLD)


class AnalogRuleTests(unittest.TestCase):
    """Which blocks a comparator reads by a rule here, held to the generated
    facts (``block_facts``, read off the jar by
    ``tools/probe_block_shapes.py``): every block whose analog reading
    reads the world is ruled or named with the phase that brings a rule,
    and each rule's classes are the jar's (javap, 26.3, each
    ``getAnalogOutputSignal``)."""

    @staticmethod
    def world_readers() -> list:
        """Every block one of whose states a comparator reads by reading
        the world (``analog_of`` is ``WORLD``), sorted."""
        found = []
        for name in sorted(BLOCK_IDS):
            if any(analog_of(name, props) == WORLD for props in _states_of(name)):
                found.append(name)
        return found

    def test_every_block_whose_reading_reads_the_world_has_a_rule_or_a_phase(self):
        """A game update that gives another block a reading that reads the
        world fails here by name, until it is ruled or named with its
        phase; and an unruled block reads as an unknown naming the phase
        every other message names for it."""
        ruled, unruled, strays = [], [], []
        for name in self.world_readers():
            chain = classes_of(name)
            if set(chain) & set(ANALOG_RULES):
                ruled.append(name)
            elif set(chain) & set(redstone._ANALOG_UNRULED):
                unruled.append(name)
            else:
                strays.append(name)
        self.assertEqual(strays, [])
        self.assertIn("minecraft:lectern", ruled)
        self.assertIn("minecraft:decorated_pot", unruled)
        self.assertIn("minecraft:trapped_chest", ruled)
        self.assertIn("minecraft:waxed_copper_bulb", ruled)
        for name in unruled:
            props = next(props for props in _states_of(name)
                         if analog_of(name, props) == WORLD)
            state = BlockState(name, props)
            phase = next(redstone._ANALOG_UNRULED[simple] for simple in classes_of(name)
                         if simple in redstone._ANALOG_UNRULED)
            with self.subTest(block=str(state)):
                self.assertEqual(redstone._phase_of(state), phase)
                answer = analog_signal(view_of({O: state}), O, "south")
                self.assertIsInstance(answer, Unknown)
                self.assertEqual(_phases(answer.reason), {str(phase)})
                self.assertIn("for what a comparator reads of it", answer.reason)
        # Every class named is a class some block has: a stale name fails.
        every = {simple for name in BLOCK_IDS for simple in classes_of(name)}
        self.assertEqual(sorted(set(ANALOG_RULES) - every), [])
        self.assertEqual(sorted(set(redstone._ANALOG_UNRULED) - every), [])

    def test_each_container_rule_reads_a_container(self):
        """A block read by the container formula or the chest rule holds a
        block entity whose slots the generated facts count; a bulb holds
        none, and reads its own light; a lectern holds a block entity whose
        book is no slot of a container (its slots -1), and reads its page.
        The classes a hopper's route runs through are among them."""
        for name in sorted(BLOCK_IDS):
            rule = next((ANALOG_RULES[simple] for simple in classes_of(name)
                         if simple in ANALOG_RULES), None)
            if rule is None:
                continue
            with self.subTest(block=name, rule=rule):
                holds = block_entity_of(name)
                if rule == "bulb":
                    self.assertIsNone(holds)
                elif rule == "lectern":
                    self.assertEqual(holds, ("minecraft:lectern", -1))
                else:
                    self.assertIsNotNone(holds)
                    self.assertGreaterEqual(holds[1], 1)
        self.assertLessEqual(set(ROUTED_CONTAINERS), set(ANALOG_RULES))
        self.assertEqual({ANALOG_RULES[simple] for simple in ROUTED_CONTAINERS},
                         {"container", "chest"})

    def test_every_rule_is_among_the_probes_premises(self):
        """Each ruled class's ``getAnalogOutputSignal`` is digested among
        the probe's premises, so a change to its bytecode is printed at the
        probe's next run."""
        probe = _probe()
        owners = {owner.rpartition(".")[2] for owner, _methods in probe.PREMISES}
        if "ComparatorBlock" not in owners:
            self.skipTest("the probe asks none of the comparator's methods yet, so "
                          "its premises digest none of the analog rules")
        named = {f"{owner.rpartition('.')[2]}.{method}"
                 for owner, methods in probe.PREMISES for method in methods}
        self.assertEqual(sorted(f"{simple}.getAnalogOutputSignal" for simple in ANALOG_RULES
                                if f"{simple}.getAnalogOutputSignal" not in named), [])

    def test_a_reading_the_state_alone_says_is_the_generated_number(self):
        """Where the game's reading needs no world (``analog_of`` a number),
        that number: a cake's bites, a composter's level, a lectern with no
        book."""
        for name in ("minecraft:cake", "minecraft:composter", "minecraft:lectern",
                     "minecraft:respawn_anchor", "minecraft:end_portal_frame"):
            for props in _states_of(name):
                number = analog_of(name, props)
                if number == WORLD:
                    continue
                with self.subTest(block=name, props=props):
                    self.assertEqual(analog_signal(view_of({O: BlockState(name, props)}),
                                                   O, "north"), number)

    def test_a_copper_bulb_reads_its_own_light(self):
        """``a_copper_bulb_reads_its_light``: ``CopperBulbBlock
        .getAnalogOutputSignal`` (javap, 26.3, 0-26) reads its own cell, 15
        where it is lit, every bulb alike."""
        bulbs = [name for name in sorted(BLOCK_IDS)
                 if "CopperBulbBlock" in classes_of(name)]
        self.assertEqual(len(bulbs), 8)
        for name in bulbs:
            for lit, reading in (("true", 15), ("false", 0)):
                state = BlockState(name, {"lit": lit, "powered": "false"})
                with self.subTest(block=name, lit=lit):
                    self.assertEqual(analog_signal(view_of({O: state}), O, "up"), reading)
        cells = floored({O: comparator("north"),
                         (0, 0, -1): "minecraft:waxed_copper_bulb[lit=true,powered=false]"})
        self.assertEqual(diode_input(view_of(cells), O), 15)

    def test_a_container_reads_by_the_formula_over_what_the_game_loads(self):
        """``a_furnace_reads_by_the_formula`` (run: 64 iron in a furnace's
        input slot read 5) and its twin, 32 iron, 3; then the formula over
        what the game loads (a count stored at 120 as 1, which the bytecode
        gives, as ``_plan.stored_items`` reads it, and a stack held past its
        size, 64 ender pearls in one slot, whole, as runs said): a hopper of
        four stacks of 64 iron and that 120, 12, as with a count of 1,
        though the four would read 12 with that entry dropped as well; the
        pearls in a hopper, 12; four stone of size 7 and six of size 12, 3,
        and with seven of size 12, 4. Every reading but the furnace's 5 is
        worked from the formula (``container_strength``, ported from
        ``AbstractContainerMenu.getRedstoneSignalFromContainer``), not
        given by the game, which the probe's hand cases ask for each. Each
        kind of container the formula reads, read through its block entity,
        the fresh one's 0 where none is stored."""
        furnace = "minecraft:furnace[facing=north,lit=false]"
        for count, reading in ((64, 5), (32, 3)):
            view = view_of({O: furnace}, block_entities={
                O: held("furnace", (0, "iron_ingot", count))})
            self.assertEqual(analog_signal(view, O, "south"), reading)
        lenient = held("hopper", *((k, "iron_ingot", 64) for k in range(4)))
        lenient["Items"].append(parse_snbt('{Slot:4b,id:"minecraft:iron_ingot",count:120}'))
        cases = ((lenient, 12),
                 (held("hopper", (0, "ender_pearl", 64)), 12),
                 (held("hopper", (0, "stone", 4, 7), (1, "stone", 6, 12)), 3),
                 (held("hopper", (0, "stone", 4, 7), (1, "stone", 7, 12)), 4))
        for tile, reading in cases:
            with self.subTest(tile=tile):
                self.assertEqual(analog_signal(view_of({O: HOPPER},
                                                       block_entities={O: tile}),
                                               O, "south"), reading)
        for name in ("minecraft:hopper", "minecraft:dropper", "minecraft:barrel",
                     "minecraft:shulker_box", "minecraft:smoker",
                     "minecraft:brewing_stand", "minecraft:chest"):
            with self.subTest(block=name):
                self.assertEqual(analog_signal(view_of({O: name}), O, "north"), 0)


class ComparatorTests(unittest.TestCase):
    """The comparator, read off the jar (javap, 26.3, ``ComparatorBlock``
    and ``DiodeBlock``): its input -- what it reads of the block behind
    it, or past a conductor there -- its side input, its output and when it
    turns on, the output its block entity stores and gives, and its rest
    rule. The values are the probe's hand cases, each worked from that
    bytecode (and the readings of containers the game gave, where marked
    run), each beside its twin; the words a fault or an unknown says them
    in are this library's own text."""

    REAR, BEYOND = (0, 0, -1), (0, 0, -2)

    def scene(self, cells, tiles=None, **kwargs) -> PlanView:
        """A comparator facing north at O on stone, ``cells`` round it."""
        return view_of(floored({O: comparator("north"), **cells}),
                       block_entities=tiles, **kwargs)

    def test_it_reads_a_hopper_by_the_formula(self):
        """``a_comparator_reads_a_hopper_by_the_formula`` (run: 41 iron and
        four stone read 2), and its twin, 42 iron, 3."""
        for iron, reading in ((41, 2), (42, 3)):
            tile = held("hopper", (0, "iron_ingot", iron), *((k, "stone", 1) for k in range(1, 5)))
            view = self.scene({self.REAR: HOPPER}, {self.REAR: tile})
            with self.subTest(iron=iron):
                self.assertEqual(diode_input(view, O), reading)
                self.assertEqual(comparator_output(view, O), reading)
                self.assertIs(turns_on(view, O), True)

    def test_an_analog_rear_replaces_the_signal_it_gives(self):
        """``getInputSignal`` 37-60: where the block behind is analog, its
        reading is the input, whatever signal it gives -- a powered lectern
        with no book gives 15 and reads 0 -- and the repeater's input is
        never read, so a trapped chest's signal, which reads its block
        entity, leaves no unknown in it."""
        lectern = "minecraft:lectern[facing=north,has_book=false,powered=true]"
        self.assertEqual(emission(view_of({O: lectern}), O, "south"), 15)
        self.assertEqual(diode_input(self.scene({self.REAR: lectern}), O), 0)
        self.assertEqual(diode_input(self.scene({self.REAR: "minecraft:composter[level=3]"}),
                                     O), 3)
        trapped = "minecraft:trapped_chest[facing=north,type=single,waterlogged=false]"
        self.assertIsInstance(emission(view_of({O: trapped}), O, "south"), Unknown)
        view = self.scene({self.REAR: trapped, (0, 1, -1): STONE})
        self.assertEqual(diode_input(view, O), 0)
        view = self.scene({self.REAR: trapped},
                          {self.REAR: held("trapped_chest", (0, "stone", 64))})
        self.assertEqual(diode_input(view, O), 1)

    def test_a_conductor_reads_the_block_past_it(self):
        """``a_comparator_reads_a_chest_through_a_block``: stone behind it
        and a chest of 64 stone past that read 1; glass behind it reads
        nothing past it. Under 15 the reading past a conductor replaces
        its signal even where it is less (``getInputSignal`` 155-164); at 15
        the conductor's own stands; with nothing analog past it, the
        repeater's input stands."""
        chest = {self.BEYOND: CHEST}
        tiles = {self.BEYOND: held("chest", (0, "stone", 64))}
        self.assertEqual(diode_input(self.scene({self.REAR: STONE, **chest}, tiles), O), 1)
        self.assertEqual(diode_input(self.scene({self.REAR: GLASS, **chest}, tiles), O), 0)
        # Dust powered 5 pointing into the stone powers it strongly 5; the
        # chest past it, reading 1, is the input.
        powering = {self.REAR: STONE, (1, 0, -1): dust(5, north="none", south="none"),
                    (2, 0, -1): STONE}
        self.assertEqual(diode_input(self.scene({**powering}), O), 5)
        self.assertEqual(diode_input(self.scene({**powering, **chest}, tiles), O), 1)
        # A lever on the stone gives it 15, which no reading past replaces.
        lever = {self.REAR: STONE, (0, 1, -1): LEVER_ON}
        self.assertEqual(diode_input(self.scene({**lever, **chest}, tiles), O), 15)
        self.assertEqual(comparator_reads(self.scene({**lever, **chest}, tiles), O),
                         (self.REAR,))
        self.assertEqual(comparator_reads(self.scene({self.REAR: STONE, **chest}, tiles), O),
                         ((0, 0, -2), (0, 0, -1), (0, 1, -2)))
        self.assertEqual(comparator_reads(self.scene({self.REAR: GLASS, **chest}, tiles), O),
                         (self.REAR,))

    def test_an_entity_where_the_game_looks_for_a_frame_is_unknown(self):
        """``getItemFrame`` (0-81) asks the level for item frames in the
        box of the cell past the conductor: any entity within a block of it
        is a frame nobody can say (``Unknown``, up to the 8 a frame gives,
        ``ItemFrame.getAnalogOutput`` 0-21, or more where the block there
        reads more), and one elsewhere changes nothing. The model asks for
        entities exactly where the game does, telling a view that keeps a
        ``seen`` list."""
        def entity(x, y, z) -> TagCompound:
            return TagCompound({"id": TagString("minecraft:item_frame"),
                                "Pos": TagList([TagDouble(x), TagDouble(y), TagDouble(z)],
                                               element_type=TAG_DOUBLE)})

        near = self.scene({self.REAR: STONE}, entities=[entity(0.5, 0.5, -1.97)])
        answer = diode_input(near, O)
        self.assertIsInstance(answer, Unknown)
        self.assertEqual((answer.low, answer.high, answer.cells), (0, 8, (self.BEYOND,)))
        self.assertIn("where the game looks for an item frame", answer.reason)
        self.assertEqual(diode_input(self.scene({self.REAR: STONE},
                                                entities=[entity(6.5, 0.5, 6.5)]), O), 0)
        # An entity's box reaches the cell the game asks from within a block
        # of it, so one standing in a cell beside it, or across its corner,
        # is as unknown; two blocks off, it is nothing.
        for x, y, z in ((1.5, 0.5, -1.5), (-0.5, 1.5, -2.5), (0.5, -0.5, -2.5)):
            answer = diode_input(self.scene({self.REAR: STONE},
                                            entities=[entity(x, y, z)]), O)
            with self.subTest(at=(x, y, z)):
                self.assertIsInstance(answer, Unknown)
                self.assertEqual((answer.low, answer.high), (0, 8))
        for x, y, z in ((2.5, 0.5, -1.5), (0.5, 2.5, -1.5), (0.5, 0.5, -3.5)):
            with self.subTest(at=(x, y, z)):
                self.assertEqual(diode_input(self.scene({self.REAR: STONE},
                                                        entities=[entity(x, y, z)]), O), 0)
        # Four stacks of 64 iron in a hopper read 12 (4.0 over 5 slots is
        # 0.8, and 14 times that floors to 11); a frame there gives 8 at
        # most, so 12 stands.
        twelve = held("hopper", *((k, "iron_ingot", 64) for k in range(4)))
        self.assertEqual(analog_signal(view_of({O: HOPPER}, block_entities={O: twelve}),
                                       O, "south"), 12)
        view = self.scene({self.REAR: STONE, self.BEYOND: HOPPER}, {self.BEYOND: twelve},
                          entities=[entity(0.5, 0.5, -1.5)])
        self.assertEqual(diode_input(view, O), 12)
        # Under 8 the block there is no bound on what a frame adds: the game
        # takes the larger of the two (``Math.max``, ``getInputSignal``
        # 150), so a hopper of 46 iron, which reads 3, with an unknown frame
        # beside it reads from 3 to 8.
        three = held("hopper", (0, "iron_ingot", 46))
        view = self.scene({self.REAR: STONE, self.BEYOND: HOPPER}, {self.BEYOND: three},
                          entities=[entity(0.5, 0.5, -1.5)])
        answer = diode_input(view, O)
        self.assertIsInstance(answer, Unknown)
        self.assertEqual((answer.low, answer.high), (3, 8))
        self.assertIn("where the game looks for an item frame", answer.reason)
        self.assertEqual(diode_input(self.scene({self.REAR: STONE, self.BEYOND: HOPPER},
                                                {self.BEYOND: three}), O), 3)
        # What the model asked, as the probe's hand case says the game asked.
        seeing = _Seeing(self.scene({self.REAR: STONE, self.BEYOND: CHEST},
                                    {self.BEYOND: held("chest", (0, "stone", 64))}))
        self.assertEqual(diode_input(seeing, O), 1)
        self.assertEqual(sorted(set(seeing.seen)),
                         [("Cat", (0, 1, -2)), ("ItemFrame", (0, 0, -2))])

    def test_a_blocked_chest_reads_nothing_and_asks_for_no_cat(self):
        """``a_blocked_chest_reads_nothing``: a chest of 27 stacks of 64
        stone under stone reads 0 -- the block above conducts, and the
        game's ``||`` asks for no cat (``isChestBlockedAt`` 0-21) -- and
        under glass it reads 15, asking for cats in the cell above it. Any
        entity within a block of that cell is a cat nobody can say, and a
        blocked chest reads 0 whatever block entity it stores."""
        full = held("chest", *((k, "stone", 64) for k in range(27)))
        for above, reading, asked in ((STONE, 0, []), (GLASS, 15, [("Cat", (0, 1, -1))])):
            seeing = _Seeing(self.scene({self.REAR: CHEST, (0, 1, -1): above},
                                        {self.REAR: full}))
            with self.subTest(above=above):
                self.assertEqual(analog_signal(seeing, self.REAR, "south"), reading)
                self.assertEqual(diode_input(seeing, O), reading)
                self.assertEqual(sorted(set(seeing.seen)), asked)
        # A cat sitting there is no cat this model can tell from any entity,
        # nor is one in a cell beside it, whose box reaches the cell above
        # the chest from within a block; two blocks off it changes nothing.
        def cat_at(x) -> TagCompound:
            return TagCompound({"id": TagString("minecraft:cat"),
                                "Pos": TagList([TagDouble(x), TagDouble(1.0),
                                                TagDouble(-0.5)], element_type=TAG_DOUBLE)})

        for x in (0.5, 1.5, -0.5):
            view = self.scene({self.REAR: CHEST}, {self.REAR: full}, entities=[cat_at(x)])
            answer = analog_signal(view, self.REAR, "south")
            with self.subTest(x=x):
                self.assertIsInstance(answer, Unknown)
                self.assertIn("where the game looks for a sitting cat", answer.reason)
        view = self.scene({self.REAR: CHEST}, {self.REAR: full}, entities=[cat_at(2.5)])
        self.assertEqual(analog_signal(view, self.REAR, "south"), 15)
        # Blocked, it reads 0 whatever block entity it stores: the combiner
        # first asks for the chest's own (``combineWithNeigbour`` 0-8, by
        # ``BlockEntityType.getBlockEntity`` 0-23, none for one of another
        # type), and none reads 0 as a blocked chest does (10-40). Open, one
        # of another type is not judged.
        stray = {self.REAR: held("hopper", (0, "stone", 64))}
        seeing = _Seeing(self.scene({self.REAR: CHEST, (0, 1, -1): STONE}, stray))
        self.assertEqual(analog_signal(seeing, self.REAR, "south"), 0)
        self.assertEqual(seeing.seen, [])
        answer = analog_signal(self.scene({self.REAR: CHEST, (0, 1, -1): GLASS}, stray),
                               self.REAR, "south")
        self.assertIsInstance(answer, Unknown)
        self.assertEqual(answer.reasons, (
            "the block entity at (0, 0, -1) is a minecraft:hopper, and a minecraft:chest "
            "holds a minecraft:chest: what the game makes of that is not judged before "
            "phase 4",))
        # Under a cat nobody can say, both are why.
        answer = analog_signal(self.scene({self.REAR: CHEST}, stray, entities=[cat_at(0.5)]),
                               self.REAR, "south")
        self.assertIsInstance(answer, Unknown)
        self.assertEqual(sorted(("sitting cat" in why, "is a minecraft:hopper" in why)
                                for why in answer.reasons), [(False, True), (True, False)])

    def test_a_double_chest_reads_both_halves_its_right_half_first(self):
        """``a_double_chest_reads_both_halves``: a right half facing east of
        27 stacks of 64 and its empty left half north of it read 8, and
        with no left half 15; ``a_double_chest_sums_its_right_half_first``
        (run: the two halves' ``CompoundContainer`` read 1 right half first
        and 2 left half first): the right half is summed first whichever
        cell it stands in."""
        right = "minecraft:chest[facing=east,type=right,waterlogged=false]"
        left = "minecraft:chest[facing=east,type=left,waterlogged=false]"
        full = held("chest", *((k, "stone", 64) for k in range(27)))
        seeing = _Seeing(self.scene({self.REAR: right, self.BEYOND: left},
                                    {self.REAR: full}))
        self.assertEqual(diode_input(seeing, O), 8)
        self.assertEqual(sorted(set(seeing.seen)),
                         [("Cat", (0, 1, -2)), ("Cat", (0, 1, -1))])
        self.assertEqual(diode_input(self.scene({self.REAR: right}, {self.REAR: full}), O),
                         15)
        first = held("chest", (0, "stone", 4, 5), (1, "stone", 6, 7), (2, "stone", 4, 5))
        second = held("chest", (0, "stone", 3, 5), (1, "stone", 4, 5))
        view = self.scene({self.REAR: right, self.BEYOND: left},
                          {self.REAR: first, self.BEYOND: second})
        self.assertEqual(diode_input(view, O), 1)
        view = self.scene({self.REAR: right, self.BEYOND: left},
                          {self.REAR: second, self.BEYOND: first})
        self.assertEqual(diode_input(view, O), 2)
        # Turned round, the right half standing past the left: still first.
        view = self.scene({self.REAR: "minecraft:chest[facing=west,type=left,"
                                      "waterlogged=false]",
                           self.BEYOND: "minecraft:chest[facing=west,type=right,"
                                        "waterlogged=false]"},
                          {self.REAR: second, self.BEYOND: first})
        self.assertEqual(diode_input(view, O), 1)
        # Its partner blocked -- stone over the left half -- the whole chest
        # reads nothing (``combineWithNeigbour`` 184-203), though its own
        # half is open.
        view = self.scene({self.REAR: right, self.BEYOND: left, (0, 1, -2): STONE},
                          {self.REAR: full})
        self.assertEqual(diode_input(view, O), 0)
        # The game asks for no block entity past a blocked partner, so even
        # one of another type there leaves it 0, where open it is unknown.
        stray = {self.REAR: full, self.BEYOND: held("hopper", (0, "stone", 1))}
        view = self.scene({self.REAR: right, self.BEYOND: left, (0, 1, -2): STONE}, stray)
        self.assertEqual(diode_input(view, O), 0)
        view = self.scene({self.REAR: right, self.BEYOND: left}, stray)
        self.assertIsInstance(diode_input(view, O), Unknown)
        # A partner of another block, or facing otherwise, is no partner.
        for beyond in (left.replace("chest", "trapped_chest"),
                       left.replace("east", "west")):
            view = self.scene({self.REAR: right, self.BEYOND: beyond}, {self.REAR: full})
            with self.subTest(beyond=beyond):
                self.assertEqual(diode_input(view, O), 15)
        self.assertEqual(comparator_reads(self.scene({self.REAR: right, self.BEYOND: left}),
                                          O),
                         ((0, 0, -2), (0, 0, -1), (0, 1, -2), (0, 1, -1)))

    def test_its_side_input_subtracts_or_shuts_it_off(self):
        """``a_comparator_subtracts_its_side`` (a hopper of 46 iron reads 3;
        dust of power 2 beside it: subtract 1, compare 3) and
        ``a_side_above_the_rear_turns_it_off`` (a block of redstone beside
        it gives 15: 0 and off; dust of power 3 in compare mode: 3 and
        on). A comparator's side input takes dust and a block of redstone,
        which a repeater's does not (``DiodeBlock.sideInputDiodesOnly``)."""
        hopper = {self.REAR: HOPPER}
        tile = {self.REAR: held("hopper", (0, "iron_ingot", 46))}
        rows = ((dust(2), "subtract", 2, 1, True), (dust(2), "compare", 2, 3, True),
                (BLOCK, "compare", 15, 0, False), (dust(3), "compare", 3, 3, True),
                (dust(3), "subtract", 3, 0, False))
        for side, mode, alt, out, on in rows:
            view = view_of(floored({O: comparator("north", mode=mode), **hopper,
                                    (1, 0, 0): side}), block_entities=tile)
            with self.subTest(side=side, mode=mode):
                self.assertEqual(alternate(view, O), alt)
                self.assertEqual(comparator_output(view, O), out)
                self.assertIs(turns_on(view, O), on)
                self.assertIs(locked(view, O), False)
        view = view_of(floored({O: repeater("north"), (1, 0, 0): dust(9)}))
        self.assertEqual(alternate(view, O), 0)

    def test_it_gives_what_its_block_entity_stores(self):
        """``a_comparator_gives_what_its_block_entity_stores``: powered and
        storing 9, it gives 9 out of the side it faces away from; unpowered,
        nothing. ``ComparatorBlockEntity.loadAdditional`` (0-18) reads
        ``OutputSignal`` with ``getIntOr`` and never clamps it: none stored
        is 0, as the fresh block entity's is; a value outside 0 to 15, one
        that is no int, and a block entity of another type are not judged,
        and say so."""
        powered_ = comparator("north", powered=True)
        self.assertEqual(emission(view_of({O: powered_}, block_entities={O: output(9)}),
                                  O, "south"), 9)
        self.assertEqual(emission(view_of({O: comparator("north")},
                                          block_entities={O: output(9)}), O, "south"), 0)
        self.assertEqual(stored_output(view_of({O: powered_}), O), 0)
        self.assertEqual(stored_output(view_of({O: powered_}, block_entities={
            O: parse_snbt('{id:"minecraft:comparator"}')}), O), 0)
        self.assertEqual(stored_output(view_of({O: powered_}, block_entities={
            O: parse_snbt('{id:"comparator",OutputSignal:4}')}), O), 4)
        cases = (
            (output(20), "the comparator at (0, 0, 0) stores OutputSignal 20, outside "
                         "0 to 15: what reads it is not judged"),
            (parse_snbt('{id:"minecraft:comparator",OutputSignal:5b}'),
             "the comparator at (0, 0, 0) stores OutputSignal as a TAG_Byte, not a "
             "TAG_Int: what reads it is not judged"),
            (parse_snbt('{id:"minecraft:hopper",OutputSignal:5}'),
             "the block entity at (0, 0, 0) is a minecraft:hopper, and a "
             "minecraft:comparator holds a minecraft:comparator: what the game makes "
             "of that is not judged before phase 4"),
        )
        for tile, words in cases:
            view = view_of({O: powered_}, block_entities={O: tile})
            with self.subTest(tile=tile):
                answer = stored_output(view, O)
                self.assertIsInstance(answer, Unknown)
                self.assertEqual(answer.reason, words)
                self.assertEqual(emission(view, O, "south"), answer)

    def test_a_block_entity_in_a_chunk_not_read_is_not_taken_for_none(self):
        """A plan written by a set (``paste=False``) keeps the world's block
        entity under its comparator, so where the chunk there is not
        generated what it stores is not read: unknown, in the words the
        view's ``block_entity_why`` gives, and what it gives with it, never
        the fresh one's 0 -- through the view a settle reads by as much. A
        paste clears the world's block entity wherever it writes, so a
        pasted comparator there holds the fresh one, at 0, wherever it
        stands. In a chunk that was read, none stored is the fresh 0, a set
        keeps the world's own, and a paste clears it."""
        folder = tempfile.mkdtemp(prefix="redstone-comparator-")
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        make_save(folder, [(0, 0)])
        save = MinecraftSave.load(folder)
        powered_ = comparator("north", powered=True)
        far = (17, 64, 5)
        set_far = PlanView.over(save, overlay={far: powered_}, paste=False)
        why = set_far.block_entity_why(far)
        self.assertIn("chunk (1, 0) is not generated", why)
        answer = stored_output(set_far, far)
        self.assertIsInstance(answer, Unknown)
        self.assertEqual((answer.reasons, answer.cells), ((why,), (far,)))
        self.assertEqual(emission(set_far, far, "south"), answer)
        # And so through the view a settle reads by, which forwards the
        # view's reason as it is.
        unsure = redstone._Unsure(set_far, {})
        self.assertEqual(unsure.block_entity_why(far), why)
        self.assertEqual(stored_output(unsure, far), answer)
        pasted_far = PlanView.over(save, overlay={far: powered_})
        self.assertIsNone(pasted_far.block_entity_why(far))
        self.assertEqual(stored_output(pasted_far, far), 0)
        self.assertEqual(stored_output(redstone._Unsure(pasted_far, {}), far), 0)
        self.assertEqual(emission(pasted_far, far, "south"), 0)
        near = (3, 64, 3)
        self.assertEqual(stored_output(PlanView.over(save, overlay={near: powered_},
                                                     paste=False), near), 0)
        tag = output(7)
        tag.update({"x": TagInt(3), "y": TagInt(64), "z": TagInt(3)})
        save.dimension(OVERWORLD).chunk(0, 0).data["block_entities"] = TagList(
            [tag], element_type=TAG_COMPOUND)
        kept = PlanView.over(save, overlay={near: powered_}, paste=False)
        self.assertEqual(stored_output(kept, near), 7)
        self.assertEqual(emission(kept, near, "south"), 7)
        self.assertEqual(stored_output(PlanView.over(save, overlay={near: powered_}),
                                       near), 0)

    def test_a_stale_comparator_ticks_to_its_reading(self):
        """``a_stale_comparator_ticks_to_its_reading``: a hopper of 320 iron
        reads 15, so a comparator unpowered and storing 0 schedules a tick
        of 2 at ``NORMAL`` (``checkTickOnNeighbor`` 0-117) that powers it
        and stores 15 (``refreshOutputState`` 0-164); powered and storing 15
        it is at rest, and its tick would change nothing."""
        tile = held("hopper", *((k, "iron_ingot", 64) for k in range(5)))
        view = self.scene({self.REAR: HOPPER}, {self.REAR: tile, O: output(0)})
        found = next_update(view, O)
        on = BlockState.parse(comparator("north", powered=True))
        self.assertEqual(found, Update(O, BlockState.parse(comparator("north")), (),
                                       ("tick", 2, "NORMAL"), on, (),
                                       (("OutputSignal", 15),)))
        self.assertFalse(found.at_rest)
        self.assertEqual(comparator_tick(view, O), (on, 15))
        fault = rest_state(view, [O]).faults[0]
        self.assertEqual((fault.kind, fault.props, fault.by, fault.delay, fault.block_entity),
                         ("stale", ("powered",), "neighbor", 2, ("OutputSignal",)))
        self.assertEqual(fault.reason, "would set its output to 15 (it stores 0) 2 ticks "
                         "after its next neighbor update; would turn on 2 ticks after "
                         "its next neighbor update: its input is 15, its side 0, in "
                         "compare mode")
        view = view_of(floored({O: on, self.REAR: HOPPER}),
                       block_entities={self.REAR: tile, O: output(15)})
        found = next_update(view, O)
        self.assertEqual((found.shape, found.neighbor, found.block_entity), ((), (), ()))
        self.assertTrue(found.at_rest)
        self.assertEqual(comparator_tick(view, O), (on, 15))
        # Storing its reading but unpowered, in compare mode: its tick
        # powers it, the output unmoved (``refreshOutputState`` 55-65 sets
        # ``powered`` in compare mode whatever the output did).
        view = self.scene({self.REAR: HOPPER}, {self.REAR: tile, O: output(15)})
        found = next_update(view, O)
        self.assertEqual((found.neighbor, found.after, found.block_entity),
                         (("tick", 2, "NORMAL"), on, ()))
        self.assertFalse(found.at_rest)
        self.assertEqual(comparator_tick(view, O), (on, 15))

    def test_a_subtract_comparator_keeps_a_powered_nobody_reads(self):
        """``a_subtract_comparator_keeps_a_powered_nobody_reads``: in
        subtract mode, a hopper of 46 iron (3) against dust of power 3, it
        works out 0 and stores 0, but stands powered where its inputs say
        off, so every neighbor update schedules a tick -- and the tick
        changes nothing, since ``refreshOutputState`` sets ``powered`` only
        where the output moved or the mode is compare (48-65). The game's
        wake finds it at rest, and so does the model. In compare mode the
        same comparator works out 3, and its tick stores it."""
        tile = {self.REAR: held("hopper", (0, "iron_ingot", 46)), O: output(0)}
        cells = {self.REAR: HOPPER, (1, 0, 0): dust(3)}
        quirk = comparator("north", mode="subtract", powered=True)
        view = view_of(floored({O: quirk, **cells}), block_entities=tile)
        found = next_update(view, O)
        self.assertEqual((found.neighbor, found.after, found.block_entity),
                         (("tick", 2, "NORMAL"), BlockState.parse(quirk), ()))
        self.assertTrue(found.at_rest)
        self.assertEqual(comparator_tick(view, O), (BlockState.parse(quirk), 0))
        self.assertEqual(rest_state(view, [O]).faults, ())
        twin = comparator("north", mode="compare", powered=True)
        view = view_of(floored({O: twin, **cells}), block_entities=tile)
        found = next_update(view, O)
        self.assertEqual((found.neighbor, found.after, found.block_entity),
                         (("tick", 2, "NORMAL"), BlockState.parse(twin),
                          (("OutputSignal", 3),)))
        self.assertFalse(found.at_rest)
        self.assertEqual(comparator_tick(view, O), (BlockState.parse(twin), 3))
        fault = rest_state(view, [O]).faults[0]
        self.assertEqual((fault.props, fault.block_entity, fault.derived),
                         ((), ("OutputSignal",), BlockState.parse(twin)))
        self.assertEqual(fault.reason, "would set its output to 3 (it stores 0) 2 "
                         "ticks after its next neighbor update")
        # Whether a subtract tick sets ``powered`` turns on the output it
        # stores, so where that is not read -- an OutputSignal past 15 -- a
        # tick that would turn the comparator is unknown, and one that
        # leaves it as it stands either way is known.
        past = {self.REAR: held("hopper", (0, "iron_ingot", 46)), O: output(20)}
        off = comparator("north", mode="subtract")
        answer = comparator_tick(view_of(floored({O: off, self.REAR: HOPPER}),
                                         block_entities=past), O)
        self.assertIsInstance(answer, Unknown)
        self.assertEqual(answer.reasons, ("the comparator at (0, 0, 0) stores OutputSignal "
                                          "20, outside 0 to 15: what reads it is not "
                                          "judged",))
        on = comparator("north", mode="subtract", powered=True)
        self.assertEqual(comparator_tick(view_of(floored({O: on, self.REAR: HOPPER}),
                                                 block_entities=past), O),
                         (BlockState.parse(on), 3))

    def test_its_tick_goes_first_ahead_of_a_diode_and_it_breaks_off_a_rigid_top(self):
        """``shouldPrioritize`` (``DiodeBlock`` 0-55) gives the tick ``HIGH``
        where it gives into a diode that does not face back at it; and
        ``ComparatorBlock.updateShape`` (0-44) breaks it from below where
        the block under it has no rigid top."""
        tile = {self.REAR: held("hopper", (0, "iron_ingot", 46))}
        view = self.scene({self.REAR: HOPPER, (0, 0, 1): repeater("north")}, tile)
        self.assertEqual(next_update(view, O).neighbor, ("tick", 2, "HIGH"))
        view = self.scene({self.REAR: HOPPER, (0, 0, 1): repeater("south")}, tile)
        self.assertEqual(next_update(view, O).neighbor, ("tick", 2, "NORMAL"))
        view = view_of({O: comparator("north"), (0, -1, 0):
                        "minecraft:smooth_stone_slab[type=bottom,waterlogged=false]"})
        found = next_update(view, O)
        self.assertEqual((found.shape, found.neighbor, found.after),
                         ((("down", None),), ("remove",), None))
        self.assertEqual(rest_state(view, [O]).faults[0].reason, "would break at a "
                         "shape update from down: a comparator needs a rigid top there")
        self.assertIs(ticker(view, O), False)

    def test_an_over_full_container_reads_past_15(self):
        """A stack held past its size counts whole
        (``a_stack_over_its_size_counts_whole``, run: 64 ender pearls kept
        in one slot as 4.0), so five of them in a hopper read past 15,
        and a comparator's input and output with it: the game's own ints,
        unclamped (``getRedstoneSignalFromContainer``, ``calculateOutputSignal``),
        the block entity storing that output."""
        tile = held("hopper", *((k, "ender_pearl", 64) for k in range(5)))
        view = self.scene({self.REAR: HOPPER}, {self.REAR: tile})
        self.assertEqual(diode_input(view, O), 57)
        self.assertEqual(comparator_output(view, O), 57)
        self.assertEqual(next_update(view, O).block_entity, (("OutputSignal", 57),))

    def test_at_rest_is_where_it_comes_to_rest(self):
        """Over drawn neighborhoods of a comparator -- a container, a chest
        or a conductor with a container past it behind it, dust and
        sources round it, any output stored or none: a comparator is at
        rest exactly when its ``after`` is what it stores and its block
        entity is left as it is, and laid at its ``after``, its output
        stored, it is at rest -- its own state and output feed none of its
        inputs. The subtract case of ``refreshOutputState`` is among the
        draws."""
        rng = random.Random(0xC0)
        unrested = quirks = 0
        for _ in range(300):
            cells, tiles, cell = _comparator_scene(rng)
            view = view_of(cells, block_entities=tiles)
            found = next_update(view, cell)
            if not isinstance(found, Update):
                self.fail(f"{found}: every cell here can be read")
            with self.subTest(cells=cells, tiles=tiles, cell=cell):
                self.assertEqual(found.at_rest, found.after == found.stored
                                 and found.block_entity == ())
                if found.after is not None:
                    laid = dict(tiles)
                    if found.block_entity:
                        laid[cell] = output(dict(found.block_entity)["OutputSignal"])
                    again = next_update(view_of({**cells, cell: found.after},
                                                block_entities=laid), cell)
                    self.assertTrue(again.at_rest, again)
            unrested += not found.at_rest
            quirks += found.at_rest and bool(found.neighbor)
        self.assertGreater(unrested, 50)
        self.assertGreater(quirks, 0)


class HopperTests(unittest.TestCase):
    """The hopper's rest rule, read off the jar (javap, 26.3:
    ``HopperBlock.neighborChanged`` 0-7 and ``checkPoweredState`` 0-55, no
    ``updateShape`` and no footing): ``enabled`` is whether nothing powers
    it. Its block entity ticks by itself, and what it moves is not judged.
    The values are the probe's hand cases, worked from that bytecode, each
    beside its twin; the words a fault says are this library's own text."""

    def test_a_hopper_locks_where_something_powers_it(self):
        """``a_hopper_locks_where_something_powers_it``, and its twin with
        the lever off."""
        view = view_of(floored({O: HOPPER, (1, 0, 0): LEVER_ON}))
        self.assertIs(powered(view, O), True)
        locked_ = BlockState.parse("minecraft:hopper[enabled=false,facing=down]")
        self.assertEqual(next_update(view, O),
                         Update(O, BlockState.parse(HOPPER), (), ("set", locked_), locked_))
        fault = rest_state(view, [O]).faults[0]
        self.assertEqual((fault.kind, fault.props, fault.by, fault.delay, fault.block_entity),
                         ("stale", ("enabled",), "neighbor", 0, ()))
        self.assertEqual(fault.reason, "would lock at its next neighbor update: "
                         "something powers it")
        view = view_of(floored({O: HOPPER, (1, 0, 0): LEVER_OFF}))
        self.assertIs(powered(view, O), False)
        self.assertTrue(next_update(view, O).at_rest)

    def test_a_locked_hopper_unlocks_when_nothing_powers_it(self):
        """``a_locked_hopper_unlocks_when_nothing_powers_it``, and its twin
        beside a block of redstone."""
        hopper = "minecraft:hopper[enabled=false,facing=down]"
        found = next_update(view_of(floored({O: hopper})), O)
        self.assertEqual(found.neighbor, ("set", BlockState.parse(HOPPER)))
        self.assertEqual(rest_state(view_of(floored({O: hopper}))).faults[0].reason,
                         "would unlock at its next neighbor update: nothing powers it")
        self.assertTrue(next_update(view_of(floored({O: hopper, (1, 0, 0): BLOCK})),
                                    O).at_rest)

    def test_a_hopper_ticks_on_its_own(self):
        """``a_hopper_ticks_on_its_own``: ``HopperBlock.getTicker`` (0-23)
        gives a server ticker whatever its ``enabled`` says; the
        comparator, its twin, declares none. A report that reads hoppers
        says that what they move is not judged, the exception to rest."""
        for state in (HOPPER, "minecraft:hopper[enabled=false,facing=east]"):
            self.assertIs(ticker(view_of({O: state}), O), True)
        self.assertIs(ticker(view_of({O: comparator("north")}), O), False)
        self.assertIn("1 hopper moves items on its own; what it moves is not "
                      "judged.", rest_state(view_of({O: HOPPER})).text())

    def test_no_shape_update_moves_it_and_it_stands_anywhere(self):
        """No ``updateShape`` and no footing: over air, beside anything, a
        hopper is changed by its neighbor update alone."""
        for facing in ("down", "north", "south", "west", "east"):
            for enabled in ("true", "false"):
                state = f"minecraft:hopper[enabled={enabled},facing={facing}]"
                view = view_of({O: state, (1, 0, 0): LEVER_ON})
                with self.subTest(state=state):
                    found = next_update(view, O)
                    self.assertEqual(found.shape, ())
                    self.assertIs(survives(view, O), True)
                    self.assertEqual(found.after.properties["enabled"], "false")

    def test_at_rest_is_where_it_comes_to_rest(self):
        """Over drawn neighborhoods: a hopper is at rest exactly when its
        ``after`` is what it stores, and laid at its ``after`` it is at
        rest -- its own ``enabled`` feeds nothing it reads."""
        rng = random.Random(0x40)
        unrested = 0
        for _ in range(200):
            cells = _network(rng)
            cell = (rng.randrange(9), rng.randrange(2), rng.randrange(3))
            cells[cell] = (f"minecraft:hopper[enabled={_text(rng.random() < 0.5)},"
                           f"facing={rng.choice(('down',) + HORIZONTAL)}]")
            view = view_of(cells)
            found = next_update(view, cell)
            with self.subTest(cells=cells, cell=cell):
                self.assertIsInstance(found, Update)
                self.assertEqual(found.at_rest, found.after == found.stored)
                again = next_update(view.with_cells({cell: found.after}), cell)
                self.assertTrue(again.at_rest, again)
            unrested += not found.at_rest
        self.assertGreater(unrested, 30)


class DispenserTests(unittest.TestCase):
    """The dispenser's and the dropper's rest rule, read off the jar (javap,
    26.3: ``DispenserBlock.neighborChanged`` 0-113, which ``DropperBlock``
    does not override; no ``updateShape``, no footing): powered at its own
    cell or the cell above it and not triggered, it schedules a tick of 4
    and is set triggered at once; not powered and triggered, it is set
    untriggered. What it fires is not followed. The values are the probe's
    hand cases, worked from that bytecode, each beside its twin; the words
    a fault says are this library's own text."""

    def test_a_dropper_fires_on_the_rising_edge(self):
        """``a_dropper_fires_on_the_rising_edge``: a tick, then a set,
        ``delay`` 4; and its twin, triggered already, at rest."""
        view = view_of(floored({O: "minecraft:dropper[facing=up,triggered=false]",
                                (1, 0, 0): LEVER_ON}))
        fired = BlockState.parse("minecraft:dropper[facing=up,triggered=true]")
        found = next_update(view, O)
        self.assertEqual((found.shape, found.neighbor, found.more, found.after,
                          found.block_entity),
                         ((), ("tick", 4, "NORMAL"), (("set", fired),), fired, ()))
        self.assertFalse(found.at_rest)
        fault = rest_state(view, [O]).faults[0]
        self.assertEqual((fault.kind, fault.props, fault.by, fault.delay),
                         ("stale", ("triggered",), "neighbor", 4))
        self.assertEqual(fault.reason, "would fire 4 ticks after its next neighbor "
                         "update: it is powered; what it fires is not followed")
        view = view_of(floored({O: str(fired), (1, 0, 0): LEVER_ON}))
        self.assertTrue(next_update(view, O).at_rest)
        self.assertIs(ticker(view, O), False)

    def test_a_dispenser_answers_power_at_the_cell_above(self):
        """``a_dispenser_answers_power_at_the_cell_above``: a powered wall
        lever on stone beside the cell above powers that cell and not the
        dispenser's, and the dispenser fires; one block higher it powers
        neither."""
        lever = "minecraft:lever[face=wall,facing=west,powered=true]"
        dispenser = "minecraft:dispenser[facing=north,triggered=false]"
        view = view_of(floored({O: dispenser, (2, 1, 0): STONE, (1, 1, 0): lever}))
        self.assertIs(powered(view, O), False)
        self.assertIs(powered(view, (0, 1, 0)), True)
        found = next_update(view, O)
        self.assertEqual(found.neighbor, ("tick", 4, "NORMAL"))
        self.assertEqual(rest_state(view, [O]).faults[0].reason,
                         "would fire 4 ticks after its next neighbor update: it is "
                         "powered, at the cell above it; what it fires is not followed")
        view = view_of(floored({O: dispenser, (2, 2, 0): STONE, (1, 2, 0): lever}))
        self.assertIs(powered(view, (0, 1, 0)), False)
        self.assertTrue(next_update(view, O).at_rest)

    def test_a_dropper_resets_when_nothing_powers_it(self):
        """``a_dropper_resets_when_nothing_powers_it``, and its twin with a
        powered lever beside it."""
        dropper = "minecraft:dropper[facing=up,triggered=true]"
        view = view_of(floored({O: dropper}))
        reset = BlockState.parse("minecraft:dropper[facing=up,triggered=false]")
        self.assertEqual(next_update(view, O),
                         Update(O, BlockState.parse(dropper), (), ("set", reset), reset))
        self.assertEqual(rest_state(view, [O]).faults[0].reason, "would reset at its "
                         "next neighbor update: nothing powers it or the cell above it")
        self.assertTrue(next_update(view_of(floored({O: dropper, (1, 0, 0): LEVER_ON})),
                                    O).at_rest)

    def test_the_cell_above_is_read_only_where_its_own_is_not_known_powered(self):
        """The game's ``||`` reads the cell above only where the dispenser's
        own is not powered: with nothing round the cell above read, a
        lever beside the dispenser decides it, and with none the answer
        waits on the cells round the cell above."""
        cells = {O: "minecraft:dispenser[facing=north,triggered=false]",
                 (0, -1, 0): STONE, (1, 0, 0): LEVER_ON, (-1, 0, 0): AIR,
                 (0, 0, 1): AIR, (0, 0, -1): AIR, (0, 1, 0): AIR}
        found = next_update(view_of(cells, elsewhere=None), O)
        self.assertIsInstance(found, Update)
        self.assertEqual(found.neighbor, ("tick", 4, "NORMAL"))
        cells[(1, 0, 0)] = LEVER_OFF
        found = next_update(view_of(cells, elsewhere=None), O)
        self.assertIsInstance(found, Unjudged)
        self.assertIn("not in the plan", found.reason)

    def test_at_rest_is_where_it_comes_to_rest(self):
        """Over drawn neighborhoods of a dispenser and a dropper: each is at
        rest exactly when its ``after`` is what it stores, and laid at its
        ``after`` it is at rest."""
        rng = random.Random(0xD15)
        unrested = 0
        seen = {"dispenser": 0, "dropper": 0}
        for _ in range(200):
            cells = _network(rng)
            cell = (rng.randrange(9), rng.randrange(2), rng.randrange(3))
            name = rng.choice(("dispenser", "dropper"))
            cells[cell] = (f"minecraft:{name}[facing={rng.choice(SIDES)},"
                           f"triggered={_text(rng.random() < 0.5)}]")
            view = view_of(cells)
            found = next_update(view, cell)
            with self.subTest(cells=cells, cell=cell):
                self.assertIsInstance(found, Update)
                self.assertEqual(found.at_rest, found.after == found.stored)
                again = next_update(view.with_cells({cell: found.after}), cell)
                self.assertTrue(again.at_rest, again)
            unrested += not found.at_rest
            seen[name] += 1
        self.assertGreater(unrested, 30)
        self.assertTrue(all(seen.values()), seen)


class ContainerRestTests(unittest.TestCase):
    """The five containers judged at rest (``redstone.CONTAINER_RESTS``),
    read off the jar (javap, 26.3): a dry single chest pairs, at a shape
    update, with a half beside it that points back at it
    (``ChestBlock.updateShape`` 0-178), and nothing else changes it; a
    barrel nothing changes; a furnace, a smoker or a blast furnace unlit,
    with its input or its fuel slot empty, its block entity's ticker
    leaves as it is (``AbstractFurnaceBlockEntity.serverTick`` 102-114).
    The words a fault or an unjudged cell says are this library's own
    text."""

    def chest(self, facing="north", kind="single", name="minecraft:chest"):
        return f"{name}[facing={facing},type={kind},waterlogged=false]"

    def test_a_single_chest_pairs_with_a_half_pointing_back_at_it(self):
        """For every facing and every horizontal side: a half of the chest's
        own block on that side, facing its way, whose connected side
        (``getConnectedDirection`` 0-35: a left half's clockwise of its
        facing, else counterclockwise) points back across it, pairs it --
        the chest becoming the other half, by a shape update from that
        side, in the words the fault says it in."""
        paired = 0
        for facing in HORIZONTAL:
            for side in HORIZONTAL:
                for kind in ("left", "right"):
                    half = self.chest(facing, kind)
                    connected = (CLOCKWISE[facing] if kind == "left"
                                 else OPPOSITE[CLOCKWISE[facing]])
                    view = view_of(floored({O: self.chest(facing), STEP[side]: half}))
                    found = next_update(view, O)
                    with self.subTest(facing=facing, side=side, kind=kind):
                        if connected != OPPOSITE[side]:
                            self.assertTrue(found.at_rest)
                            continue
                        other = "right" if kind == "left" else "left"
                        after = BlockState.parse(self.chest(facing, other))
                        self.assertEqual((found.shape, found.neighbor, found.after),
                                         (((side, after),), (), after))
                        fault = rest_state(view, [O]).faults[0]
                        self.assertEqual((fault.props, fault.by, fault.delay),
                                         (("type",), f"shape:{side}", 0))
                        self.assertEqual(fault.reason, f"would pair with the chest at "
                                         f"{STEP[side]} at its next shape update")
                        paired += 1
        self.assertEqual(paired, 8)

    def test_a_near_miss_leaves_it_as_it_is(self):
        """The pairing's twins, each breaking one condition alone: the half
        of another block (a trapped chest), a single chest, a half facing
        otherwise (a left half facing south, whose connected side, west,
        still points back across), a half whose connected side points away;
        and nothing pairs from above or below."""
        pairing = {O: self.chest("north"), (1, 0, 0): self.chest("north", "right")}
        self.assertFalse(next_update(view_of(floored(pairing)), O).at_rest)
        for beside in (self.chest("north", "right", "minecraft:trapped_chest"),
                       self.chest("north"), self.chest("south", "left"),
                       self.chest("north", "left")):
            view = view_of(floored({O: self.chest("north"), (1, 0, 0): beside}))
            with self.subTest(beside=beside):
                self.assertTrue(next_update(view, O).at_rest)
        for above in ((0, 1, 0), (0, -1, 0)):
            view = view_of({O: self.chest("north"), above: self.chest("north", "right")})
            self.assertTrue(next_update(view, O).at_rest)

    def test_a_double_or_a_waterlogged_chest_is_not_judged(self):
        for state, words in (
                (self.chest("north", "left"), "no rest rule for a double chest before "
                                              "phase 4"),
                ("minecraft:chest[facing=north,type=single,waterlogged=true]",
                 "no rest rule for a waterlogged chest before phase 4")):
            found = next_update(view_of(floored({O: state})), O)
            with self.subTest(state=state):
                self.assertEqual(found, Unjudged(O, BlockState.parse(state), words))
        self.assertIs(ticker(view_of({O: CHEST}), O), False)

    def test_a_barrel_is_at_rest_open_or_shut(self):
        """``BarrelBlock`` declares neither ``updateShape`` nor
        ``neighborChanged``; its ``tick`` runs only once a player opened
        it. So whatever powers or stands round it, it is at rest."""
        for facing in SIDES:
            for open_ in ("true", "false"):
                state = f"minecraft:barrel[facing={facing},open={open_}]"
                for cells in ({O: state}, {O: state, (1, 0, 0): LEVER_ON,
                                           (0, 1, 0): CHEST}):
                    found = next_update(view_of(cells), O)
                    with self.subTest(state=state, cells=cells):
                        self.assertEqual(found, Update(O, BlockState.parse(state), (),
                                                       (), BlockState.parse(state)))
        self.assertIs(ticker(view_of({O: "minecraft:barrel"}), O), False)

    def test_a_furnace_unlit_with_an_empty_slot_is_at_rest(self):
        """Unlit, empty; unlit with fuel alone; unlit with input alone: at
        rest -- the burn branch of ``serverTick`` runs only where it is lit
        or holds both (102-114). With both, or lit, or a lit time or a
        cooking time stored to count down (0-37, 411-433), it is not judged
        before phase 4. Each of the three furnaces alike; their block
        entities tick (``createFurnaceTicker``, ``instanceof
        ServerLevel``)."""
        burns = "what its block entity's ticker burns is not followed before phase 4"
        for kind in ("furnace", "smoker", "blast_furnace"):
            unlit = f"minecraft:{kind}[facing=north,lit=false]"
            lit = f"minecraft:{kind}[facing=north,lit=true]"
            rows = (
                (unlit, None, True),
                (unlit, held(kind), True),
                (unlit, held(kind, (1, "coal", 8)), True),
                (unlit, held(kind, (0, "raw_iron", 8)), True),
                (unlit, held(kind, (2, "iron_ingot", 8)), True),
                (unlit, held(kind, (0, "raw_iron", 8), (1, "coal", 8)), False),
                (lit, None, False),
                (lit, held(kind, (0, "raw_iron", 8)), False),
            )
            for state, tile, at_rest in rows:
                tiles = {O: tile} if tile is not None else None
                found = next_update(view_of({O: state}, block_entities=tiles), O)
                with self.subTest(state=state, tile=tile):
                    if at_rest:
                        self.assertIsInstance(found, Update)
                        self.assertTrue(found.at_rest)
                    else:
                        self.assertEqual(found, Unjudged(O, BlockState.parse(state), burns))
            for key in ("lit_time_remaining", "cooking_time_spent"):
                tile = held(kind, (0, "raw_iron", 8))
                tile[key] = TagInt(40)
                found = next_update(view_of({O: unlit}, block_entities={O: tile}), O)
                with self.subTest(kind=kind, key=key):
                    self.assertIsInstance(found, Unjudged)
                tile[key] = TagInt(0)
                self.assertTrue(next_update(view_of({O: unlit}, block_entities={O: tile}),
                                            O).at_rest)
            self.assertIs(ticker(view_of({O: unlit}), O), True)

    def test_a_furnace_time_is_read_as_either_game_reads_it(self):
        """26.2 stores a furnace's times as shorts and reads them with
        ``getShortOr`` (javap, 26.2, ``AbstractFurnaceBlockEntity
        .saveAdditional`` 5-52, ``loadAdditional`` 27-63); 26.3 stores them
        as ints and reads them with ``getIntOr`` (javap, 26.3, 27-63). Both
        read the number any numeric tag holds (``TagValueInput
        .getNumericTag``), narrowed to their width: ``IntTag.shortValue``
        keeps the low 16 bits, so an int of -32769 is 32767 to 26.2 and one
        of -65535 is 1, and ``LongTag.intValue`` keeps the low 32, so a long
        of -4294967295 is 1 to 26.3 (javap, both). So a furnace as 26.2
        saves one, cold and empty, every time a short 0, is at rest as
        26.3's is -- in a chunk 26.2 wrote too; a time of 40 counts down
        either way, and is not judged; and a whole number past a short's
        range, which one game or the other reads as a time above 0, is not
        taken for spent. The two empty block entities are test input,
        shaped as each game's ``saveAdditional`` writes one."""
        burns = "what its block entity's ticker burns is not followed before phase 4"
        shorts = ('{Items:[],RecipesUsed:{},components:{},cooking_time_spent:0s,'
                  'cooking_total_time:0s,id:"minecraft:%s",lit_time_remaining:0s,'
                  'lit_total_time:0s}')
        ints = ('{Items:[],RecipesUsed:{},components:{},cooking_time_spent:0,'
                'cooking_total_time:0,id:"minecraft:%s",lit_time_remaining:0,'
                'lit_total_time:0,speed_multiplier:1.0f}')
        times = ((TagShort(0), True), (TagShort(-1), True), (TagShort(-32768), True),
                 (TagByte(0), True), (TagInt(0), True), (TagLong(0), True),
                 (TagShort(40), False), (TagInt(40), False), (TagInt(-32769), False),
                 (TagInt(-65535), False), (TagLong(-4294967295), False))
        for kind in ("furnace", "smoker", "blast_furnace"):
            unlit = f"minecraft:{kind}[facing=north,lit=false]"
            rest = Update(O, BlockState.parse(unlit), (), (), BlockState.parse(unlit))
            for template in (shorts, ints):
                tile = parse_snbt(template % kind)
                with self.subTest(kind=kind, tile=tile):
                    self.assertEqual(next_update(view_of({O: unlit},
                                                         block_entities={O: tile}), O),
                                     rest)
            for key in ("lit_time_remaining", "cooking_time_spent"):
                for value, spent in times:
                    tile = parse_snbt(shorts % kind)
                    tile[key] = value
                    found = next_update(view_of({O: unlit}, block_entities={O: tile}), O)
                    with self.subTest(kind=kind, key=key, value=(type(value).__name__,
                                                                 int(value))):
                        self.assertEqual(found, rest if spent else
                                         Unjudged(O, BlockState.parse(unlit), burns))
        # In a chunk 26.2 wrote (DataVersion 4903), laid as the writer lays
        # a block entity there, at that chunk's own version.
        folder = tempfile.mkdtemp(prefix="redstone-furnace-")
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        make_save(folder, [(0, 0)])
        save = MinecraftSave.load(folder)
        cell, unlit = (3, 64, 3), "minecraft:furnace[facing=north,lit=false]"
        for tile, spent in ((parse_snbt(shorts % "furnace"), True),
                            (held("furnace", (0, "raw_iron", 8)), True),
                            (held("furnace", (0, "raw_iron", 8), (1, "coal", 8)), False)):
            view = PlanView.over(save, overlay={cell: unlit}, block_entities={cell: tile})
            with self.subTest(tile=tile):
                self.assertEqual(view.chunk_version(cell), 4903)
                found = next_update(view, cell)
                self.assertEqual(found, Update(cell, BlockState.parse(unlit), (), (),
                                               BlockState.parse(unlit))
                                 if spent else Unjudged(cell, BlockState.parse(unlit), burns))

    def test_a_trapped_or_copper_chest_is_named_with_its_phase(self):
        """Whose own class is no key of the table: unjudged, phase 4."""
        for name in ("minecraft:trapped_chest", "minecraft:copper_chest",
                     "minecraft:waxed_oxidized_copper_chest"):
            report = rest_state(view_of({O: self.chest(name=name)}))
            with self.subTest(block=name):
                self.assertEqual(report.judged, 0)
                self.assertEqual(_phases(report.unjudged[0].reason), {"4"})
            with self.assertRaises(NBTError):
                ticker(view_of({O: self.chest(name=name)}), O)

    def test_a_settle_holds_a_container_and_names_what_its_rule_says(self):
        """A settle changes no container: one its rule judges at rest goes
        unnamed, one it cannot judge or finds would change is named, as it
        stands."""
        cells = {O: CHEST, (2, 0, 0): self.chest("north", "left"),
                 (4, 0, 0): CHEST, (5, 0, 0): self.chest("north", "right")}
        found = settle(view_of(floored(cells)), sorted(cells))
        self.assertEqual(found.changed, ())
        self.assertEqual([(each.cell, each.reason) for each in found.unjudged], [
            ((2, 0, 0), "no rest rule for a double chest before phase 4"),
            ((4, 0, 0), "would pair with the chest at (5, 0, 0) at its next shape "
                        "update, which settling does not follow"),
            ((5, 0, 0), "no rest rule for a double chest before phase 4")])


class StoredItemsUseTests(_SceneCase):
    """What a comparator reads of a container whose contents the model
    cannot read: an unknown carrying the words ``_plan.stored_items``
    (``tests/test_plan_view.py``) says why in, all the way to the rest
    rule, never a guess. These words are this library's own text."""

    def comparator_over(self, tile, *, block=HOPPER):
        """A comparator at (3, 64, 3) facing north, reading ``block`` at
        (3, 64, 2), which stores ``tile``, in chunk (0, 0) of the scene."""
        self.save.set_block(3, 63, 3, STONE)
        self.save.set_block(3, 64, 3, comparator("north"))
        self.save.set_block(3, 64, 2, block)
        tag = TagCompound(tile)
        tag.update({"x": TagInt(3), "y": TagInt(64), "z": TagInt(2)})
        self.dim.chunk(0, 0).data["block_entities"] = TagList([tag],
                                                              element_type=TAG_COMPOUND)
        return PlanView.over(self.save)

    def assertReadsUnknown(self, view, words):
        answer = analog_signal(view, (3, 64, 2), "south")
        self.assertIsInstance(answer, Unknown)
        self.assertEqual(answer.reasons, (words,))
        self.assertEqual(diode_input(view, (3, 64, 3)), answer)
        found = next_update(view, (3, 64, 3))
        self.assertIsInstance(found, Unjudged)
        self.assertEqual(found.reason, words)

    def test_a_stack_stored_before_item_components(self):
        tile = parse_snbt('{id:"minecraft:hopper",Items:[{Slot:0b,'
                          'id:"minecraft:stone",Count:5b}]}')
        self.assertReadsUnknown(self.comparator_over(tile), (
            "entry 0 is an item stack stored as before 1.20.5 (Count, tag), which "
            "the game's own fixer reads, not this model"))

    def test_a_loot_table(self):
        tile = parse_snbt('{id:"minecraft:hopper",'
                          'LootTable:"minecraft:chests/simple_dungeon"}')
        self.assertReadsUnknown(self.comparator_over(tile), (
            "it rolls its items from the loot table minecraft:chests/simple_dungeon "
            "the first time anything reads it in the game, which no rule here follows"))

    def test_a_block_entity_of_another_type(self):
        self.assertReadsUnknown(self.comparator_over(held("chest", (0, "stone", 64))), (
            "the block entity at (3, 64, 2) is a minecraft:chest, and a "
            "minecraft:hopper holds a minecraft:hopper: what the game makes of that "
            "is not judged before phase 4"))

    def test_a_chunk_at_a_version_no_item_registry_was_read_at(self):
        """The chunk restamped before anything reads it, the hopper there
        storing iron: what it holds is not read at that version."""
        self.dim.chunk(0, 0).data["DataVersion"] = TagInt(4671)
        view = self.comparator_over(held("hopper", (0, "iron_ingot", 64)))
        self.assertEqual(view.chunk_version((3, 64, 2)), 4671)
        self.assertReadsUnknown(view, (
            "a container in a chunk at DataVersion 4671: stored items are read only "
            "at 4903 (26.2), 5023 (26.3), 5136 (26.4), 5141 (26.4.1)"))

    def test_the_same_container_read_at_its_own_version(self):
        """The twin of each: the hopper read where its chunk's version is one
        the registry was read at, storing iron, reads by the formula."""
        view = self.comparator_over(held("hopper", (0, "iron_ingot", 64)))
        self.assertEqual(view.chunk_version((3, 64, 2)), 4903)
        self.assertEqual(analog_signal(view, (3, 64, 2), "south"), 3)
        self.assertEqual(diode_input(view, (3, 64, 3)), 3)

    def test_a_furnace_whose_contents_cannot_be_read_is_not_judged(self):
        tile = parse_snbt('{id:"minecraft:furnace",Items:[{Slot:0b,'
                          'id:"minecraft:raw_iron",Count:5b}]}')
        view = self.comparator_over(tile, block="minecraft:furnace[facing=north,lit=false]")
        found = next_update(view, (3, 64, 2))
        self.assertIsInstance(found, Unjudged)
        self.assertIn("as before 1.20.5", found.reason)


class UnknownTests(unittest.TestCase):
    """A value the model cannot give, and the rules it combines by."""

    def test_it_refuses_to_be_read_as_a_number(self):
        value = Unknown("chunk (3, -1) is not generated")
        reads = {
            "bool": lambda: bool(value),
            "int": lambda: int(value),
            "float": lambda: float(value),
            "index": lambda: [0, 1][value],
            "<": lambda: value < 3, "<=": lambda: value <= 3,
            ">": lambda: value > 3, ">=": lambda: value >= 3,
            "3 <": lambda: 3 < value,
            "+": lambda: value + 1, "radd": lambda: 1 + value,
            "-": lambda: value - 1, "rsub": lambda: 15 - value,
            "max": lambda: max(value, 3),
            "if": lambda: 1 if value else 0,
        }
        for name, read in reads.items():
            with self.subTest(read=name):
                with self.assertRaises(TypeError) as caught:
                    read()
                self.assertIn("chunk (3, -1) is not generated", str(caught.exception))
                self.assertIn("known()", str(caught.exception))

    def test_it_never_equals_a_number_and_equals_its_twin(self):
        value = Unknown("why", cells=[(1, 2, 3)], low=2, high=9)
        for number in (0, 2, 9, 15, False, True):
            self.assertFalse(value == number)
            self.assertTrue(value != number)
            self.assertFalse(number == value)
        twin = Unknown(("why",), cells=((1, 2, 3),), low=2, high=9)
        self.assertEqual(value, twin)
        self.assertEqual(hash(value), hash(twin))
        for other in (Unknown("why", cells=[(1, 2, 3)], low=1, high=9),
                      Unknown("why", cells=[(1, 2, 3)], low=2, high=8),
                      Unknown("why", low=2, high=9),
                      Unknown("other", cells=[(1, 2, 3)], low=2, high=9)):
            self.assertNotEqual(value, other)
        self.assertEqual(len({value, twin}), 1)

    def test_its_reasons_and_cells_are_sorted_and_kept_once(self):
        value = Unknown(("b", "a", "b"), cells=[(2, 0, 0), [1, 0, 0], (2, 0, 0)])
        self.assertEqual(value.reasons, ("a", "b"))
        self.assertEqual(value.cells, ((1, 0, 0), (2, 0, 0)))
        self.assertEqual(value.reason, "a; b")
        self.assertEqual((value.low, value.high), (0, 15))

    def test_its_bounds_are_a_range_and_never_a_point(self):
        for low, high in ((3, 3), (4, 3), (-1, 5), (0, 16), (True, 5), (0, 2.0)):
            with self.subTest(low=low, high=high):
                with self.assertRaises(ValueError):
                    Unknown("why", low=low, high=high)
        self.assertEqual(Unknown("why", low=0, high=1).high, 1)

    def test_it_says_why_and_where_in_its_own_terms(self):
        with self.assertRaises(ValueError):
            Unknown("")
        with self.assertRaises(ValueError):
            Unknown(())
        with self.assertRaises(TypeError):
            Unknown(("why", 3))
        with self.assertRaises(NBTError):
            Unknown("why", cells=[(1, 2)])

    def test_it_cannot_be_changed(self):
        value = Unknown("why")
        with self.assertRaises(AttributeError):
            value.low = 3
        with self.assertRaises(AttributeError):
            del value.high
        self.assertIs(copy.copy(value), value)
        self.assertIs(copy.deepcopy(value), value)
        again = pickle.loads(pickle.dumps(value))
        self.assertEqual(again, value)
        self.assertIsInstance(again, Unknown)

    def test_its_repr_names_its_bounds_and_its_first_reason(self):
        self.assertEqual(repr(Unknown("chunk (3, -1) is not generated")),
                         "Unknown(0..15: chunk (3, -1) is not generated)")
        self.assertEqual(repr(Unknown(("c", "a", "b"), low=2, high=4)),
                         "Unknown(2..4: a (+2 more))")

    def test_known_is_anything_but_an_unknown(self):
        for value in (0, 15, True, False, BlockState(WIRE), "side"):
            self.assertTrue(known(value), value)
        self.assertFalse(known(Unknown("why")))

    def test_the_largest_keeps_what_it_cannot_say(self):
        self.assertEqual(_top(), 0)
        self.assertEqual(_top(3, 9, 4), 9)
        unsure = Unknown("u", low=3, high=9)
        self.assertEqual(_top(unsure, 15), 15, "a known 15 dominates")
        self.assertEqual(_top(unsure, 5), Unknown("u", low=5, high=9))
        self.assertEqual(_top(unsure, 12), 12, "past its high it decides nothing")
        self.assertEqual(_top(unsure), unsure)
        other = Unknown("v", cells=[(1, 0, 0)], low=0, high=12)
        merged = _top(unsure, other, 4)
        self.assertEqual((merged.low, merged.high, merged.reasons, merged.cells),
                         (4, 12, ("u", "v"), ((1, 0, 0),)))
        # An unknown that cannot reach the low bound adds no reason.
        self.assertEqual(_top(Unknown("low", high=2), Unknown("high", low=5, high=9)),
                         Unknown("high", low=5, high=9))

    def test_one_less_floors_at_nothing(self):
        self.assertEqual(_minus_one(0), 0)
        self.assertEqual(_minus_one(15), 14)
        self.assertEqual(_minus_one(Unknown("u", low=3, high=9)),
                         Unknown("u", low=2, high=8))
        self.assertEqual(_minus_one(Unknown("u", low=0, high=1)), 0)

    def test_above_nothing_is_known_where_the_bounds_say(self):
        self.assertIs(_positive(Unknown("u", low=2)), True)
        self.assertIs(_positive(3), True)
        self.assertIs(_positive(0), False)
        self.assertEqual(_positive(Unknown("u", low=0, high=7)),
                         Unknown("u", low=0, high=1))

    def test_any_above_nothing_stops_at_the_first_known_yes(self):
        asked = []

        def values():
            for value in (Unknown("u"), 0, 4, Unknown("never asked")):
                asked.append(value)
                yield value

        self.assertIs(_any_positive(values()), True)
        self.assertEqual(len(asked), 3)
        self.assertIs(_any_positive([0, 0]), False)
        self.assertEqual(_any_positive([0, Unknown("u", low=0, high=3)]),
                         Unknown("u", low=0, high=1))
        self.assertIs(_any_positive([Unknown("u", low=1, high=3)]), True)

    def test_not_of_an_unknown_stays_unknown(self):
        self.assertIs(_not(True), False)
        self.assertIs(_not(False), True)
        unsure = Unknown("u", low=0, high=1)
        self.assertEqual(_not(unsure), unsure)

    def test_a_lamp_beside_a_comparator_is_judged_by_what_it_stores(self):
        """A powered comparator gives what its block entity stores (javap,
        26.3: ``DiodeBlock.ownSignal`` 0-27 over ``ComparatorBlock
        .getOutputSignal`` 0-31): with none stored, the fresh one's 0, so a
        lamp it points at is dark at rest; storing 2 -- what it reads of a
        hopper of 41 iron and four stone, as the game read that hopper --
        it lights the lamp, and both stand at rest lit. A comparator in a
        chunk nobody generated cannot be read, and neither can the lamp's
        light."""
        cells = floored({O: LAMP, (0, 0, 1): comparator("south", powered=True)})
        found = next_update(view_of(cells), O)
        self.assertIsInstance(found, Update)
        self.assertTrue(found.at_rest)
        self.assertEqual(emission(view_of(cells), (0, 0, 1), "north"), 0)
        hopper = held("hopper", (0, "iron_ingot", 41), *((k, "stone", 1) for k in range(1, 5)))
        cells = floored({**cells, (0, 0, 2): HOPPER})
        view = view_of(cells, block_entities={(0, 0, 1): output(2), (0, 0, 2): hopper})
        self.assertEqual(emission(view, (0, 0, 1), "north"), 2)
        found = next_update(view, O)
        self.assertEqual(found.neighbor, ("set", BlockState.parse(LAMP_LIT)))
        report = rest_state(view)
        self.assertEqual([each.cell for each in report.faults], [O])
        self.assertEqual(report.unjudged, ())
        lit = view.with_cells({O: LAMP_LIT})
        self.assertEqual(rest_state(lit).faults, ())
        # The comparator east of the lamp, in a chunk never generated.
        folder = tempfile.mkdtemp(prefix="redstone-")
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        make_save(folder, [(0, 0)])
        save = MinecraftSave.load(folder)
        save.set_block(15, 63, 5, STONE)
        view = PlanView.over(save, overlay={(15, 64, 5): LAMP})
        found = next_update(view, (15, 64, 5))
        self.assertIsInstance(found, Unjudged)
        self.assertIn("chunk (1, 0) is not generated", found.reason)

    def test_dust_beside_a_chunk_not_generated_is_not_judged_saying_why(self):
        folder = tempfile.mkdtemp(prefix="redstone-")
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        make_save(folder, [(0, 0)])
        save = MinecraftSave.load(folder)
        save.set_block(15, 63, 5, STONE)
        view = PlanView.over(save, overlay={(15, 64, 5): dust(0)})
        why = view.why((16, 64, 5))
        self.assertEqual(why, "chunk (1, 0) is not generated")
        for found in (next_update(view, (15, 64, 5)),
                      rest_state(view).unjudged[0]):
            self.assertIsInstance(found, Unjudged)
            self.assertEqual(found.cell, (15, 64, 5))
            self.assertEqual(found.block, BlockState.parse(dust(0)))
            self.assertIn(why, found.reason)
        report = rest_state(view)
        self.assertEqual((report.read, report.judged, report.faults),
                         (1, 0, ()))
        # A load nobody can read is unjudged, never unreached.
        cells = {(12, 64, 5): LEVER_OFF, (12, 63, 5): STONE, (13, 64, 5): dust(0),
                 (13, 63, 5): STONE, (14, 64, 5): dust(0), (14, 63, 5): STONE}
        load = (16, 64, 5)
        view = PlanView.over(save, overlay=cells)
        report = reach(view, list(cells) + [load],
                       [Trial("edge", (Driver((12, 64, 5), _worked_lever()),), (load,))])
        self.assertEqual([(each.kind, each.cell) for each in report.findings],
                         [("unjudged", load)])
        self.assertIn(why, report.findings[0].reason)
        self.assertIsInstance(report.reaches[0].reached, Unknown)
        self.assertEqual([(each.kind, each.cell) for each in unreached(
            view, [("edge", [(12, 64, 5)], [load])], cells=list(cells) + [load])],
            [("unjudged", load)])
        # Dust two cells in reads nothing of that chunk, and is judged.
        view = PlanView.over(save, overlay={(13, 64, 5): dust(0),
                                            (13, 63, 5): STONE})
        self.assertIsInstance(next_update(view, (13, 64, 5)), Update)


class LocalPowerTests(unittest.TestCase):
    """``SignalGetter``'s defaults over a plan: what each block gives each
    way, what a conductor hands on, and what reaches a cell."""

    def test_a_signal_names_the_side_the_receiver_is_on(self):
        """The game asks with ``OPPOSITE[toward]``: a lit torch gives the
        block it stands on nothing, every other side 15, and strong power
        only up."""
        view = view_of({O: "minecraft:redstone_torch[lit=true]"})
        self.assertEqual([emission(view, O, side) for side in SIDES],
                         [0, 15, 15, 15, 15, 15])
        self.assertEqual([strong(view, O, side) for side in SIDES],
                         [0, 15, 0, 0, 0, 0])
        view = view_of({O: "minecraft:redstone_torch[lit=false]"})
        self.assertEqual({emission(view, O, side) for side in SIDES}, {0})

    def test_attached_blocks_give_by_what_they_hang_on(self):
        # A wall torch facing west hangs on the block east of it.
        view = view_of({O: "minecraft:redstone_wall_torch[facing=west,lit=true]"})
        self.assertEqual(emission(view, O, "east"), 0)
        self.assertEqual(emission(view, O, "west"), 15)
        self.assertEqual(strong(view, O, "up"), 15)
        # A powered wall lever facing east strongly powers the block west of
        # it, which it hangs on, and nothing else; weakly every side.
        view = view_of({O: "minecraft:lever[face=wall,facing=east,powered=true]"})
        self.assertEqual([strong(view, O, side) for side in SIDES],
                         [0, 0, 0, 0, 15, 0])
        self.assertEqual({emission(view, O, side) for side in SIDES}, {15})
        # A powered repeater facing west takes its input from the west and
        # gives out of its east side only.
        view = view_of({O: "minecraft:repeater[facing=west,powered=true]"})
        self.assertEqual([emission(view, O, side) for side in SIDES],
                         [0, 0, 0, 0, 0, 15])
        self.assertEqual([strong(view, O, side) for side in SIDES],
                         [0, 0, 0, 0, 0, 15])

    def test_a_conductor_passes_on_strong_power_and_never_weak(self):
        """``a_lever_strongly_powers_what_it_hangs_on`` and its twin."""
        cells = floored({O: STONE, (1, 0, 0): "minecraft:lever[face=wall,"
                         "facing=east,powered=true]", (-1, 0, 0): LAMP})
        view = view_of(cells)
        self.assertEqual(strong_into(view, O), 15)
        self.assertEqual(signal(view, O, "west"), 15)
        self.assertIs(powered(view, (-1, 0, 0)), True)
        # Hung north, on the stone south of it, the lever gives the stone
        # at O weak power only, which a conductor does not hand on.
        cells = floored({O: STONE, (1, 0, 0): "minecraft:lever[face=wall,"
                         "facing=north,powered=true]", (1, 0, 1): STONE,
                         (-1, 0, 0): LAMP})
        view = view_of(cells)
        self.assertEqual(signal(view, O, "west"), 0)
        self.assertIs(powered(view, (-1, 0, 0)), False)

    def test_a_torch_on_a_strongly_powered_block_is_fed(self):
        """``a_torch_on_a_strongly_powered_block_goes_dark``: what the
        torch's block gives it, up."""
        cells = floored({O: STONE, (0, 1, 0): "minecraft:redstone_torch[lit=true]",
                         (1, 0, 0): "minecraft:lever[face=wall,facing=east,"
                                    "powered=true]"})
        self.assertEqual(signal(view_of(cells), O, "up"), 15)
        cells[O] = GLASS
        self.assertEqual(signal(view_of(cells), O, "up"), 0)

    def test_a_dot_gives_nothing_sideways(self):
        """``dot_gives_nothing_sideways``, run in the game: the stored dot
        bit decides, and a cross gives its power to the side."""
        view = view_of({(0, -1, 0): STONE, O: dot(15), (1, 0, 0): GLASS})
        self.assertEqual(emission(view, O, "east"), 0)     # own:west
        self.assertEqual(emission(view, O, "down"), 15)    # own:up
        self.assertEqual(emission(view, O, "up"), 0)       # own:down
        self.assertEqual(strong(view, O, "east"), 0)
        view = view_of({(0, -1, 0): STONE, O: dust(15), (1, 0, 0): GLASS})
        self.assertEqual(emission(view, O, "east"), 15)    # cross_gives_sideways
        self.assertEqual(strong(view, O, "east"), 15)

    def test_dust_powers_the_block_under_it(self):
        """``dust_powers_the_block_under_it``, run: and not through glass."""
        cells = floored({O: STONE, (0, 1, 0): dust(15), (1, 0, 0): LAMP})
        self.assertIs(powered(view_of(cells), (1, 0, 0)), True)
        cells[O] = GLASS
        self.assertIs(powered(view_of(cells), (1, 0, 0)), False)

    def test_dust_powers_the_block_it_points_into(self):
        """``dust_powers_the_block_it_points_into``: a line ending at a
        block points into it; with two more joins it points elsewhere."""
        line = dust(14, north="none", south="none")
        cells = floored({(-3, 0, 0): LEVER_ON, (-2, 0, 0): dust(15, north="none",
                         south="none"), (-1, 0, 0): line, O: STONE,
                         (1, 0, 0): LAMP})
        self.assertEqual(strong(view_of(cells), (-1, 0, 0), "east"), 14)
        self.assertIs(powered(view_of(cells), (1, 0, 0)), True)
        cells = floored({**cells, (-1, 0, 1): dust(14), (-1, 0, -1): dust(14)})
        self.assertEqual(strong(view_of(cells), (-1, 0, 0), "east"), 0)
        self.assertIs(powered(view_of(cells), (1, 0, 0)), False)

    def test_dust_gives_nothing_up_and_nothing_at_no_power(self):
        view = view_of({(0, -1, 0): STONE, O: dust(9)})
        self.assertEqual(emission(view, O, "up"), 0)
        self.assertEqual(emission(view, O, "down"), 9)
        view = view_of({(0, -1, 0): STONE, O: dust(0)})
        self.assertEqual({emission(view, O, side) for side in SIDES}, {0})

    def test_the_wire_asks_with_every_dust_silenced(self):
        """``a_conductor_hides_dust_from_dust``, run: through a block, dust
        powers what it does not power with the guard down, and a repeater
        powers both ways."""
        cells = floored({(-1, 0, 0): dust(15), O: STONE, (1, 0, 0): dust(0)})
        view = view_of(cells)
        self.assertEqual(power_into(view, (1, 0, 0)), 15)               # best
        self.assertEqual(power_into(view, (1, 0, 0), for_wire=True), 0)  # block
        self.assertEqual(strong(view, (-1, 0, 0), "east"), 15)
        self.assertEqual(strong(view, (-1, 0, 0), "east", for_wire=True), 0)
        self.assertEqual(emission(view, (-1, 0, 0), "down", for_wire=True), 0)
        cells[O] = "minecraft:repeater[facing=west,powered=true]"
        view = view_of(cells)
        self.assertEqual(power_into(view, (1, 0, 0), for_wire=True), 15)
        self.assertEqual(emission(view, O, "east", for_wire=True), 15)

    def test_the_readers_stop_where_the_game_stops(self):
        """``getDirectSignalTo`` and ``getBestNeighborSignal`` return at a
        known 15, ``hasNeighborSignal`` at the first signal: a cell after
        it is never asked, so it is never unknown."""
        # A floor lever on top of O strongly powers O: above is read second.
        cells = {O: STONE, (0, 1, 0): LEVER_ON}
        spy = _Spy(view_of(cells, elsewhere=None))
        self.assertEqual(strong_into(spy, O), 15)
        self.assertEqual(spy.asked, [(0, -1, 0), (0, 1, 0)])
        # Below is unread, and does not decide it.
        spy = _Spy(view_of(cells, elsewhere=None))
        self.assertEqual(power_into(spy, O), 15)
        self.assertNotIn((0, 0, -1), spy.asked)
        spy = _Spy(view_of(cells, elsewhere=None))
        self.assertIs(powered(spy, O), True)
        self.assertNotIn((0, 0, -1), spy.asked)
        # With the lever off, every unread neighbor stays in the answer.
        cells[(0, 1, 0)] = "minecraft:lever[face=floor,facing=north,powered=false]"
        view = view_of(cells, elsewhere=None)
        answer = power_into(view, O)
        self.assertIsInstance(answer, Unknown)
        self.assertEqual((answer.low, answer.high), (0, 15))
        self.assertEqual(answer.cells, tuple(sorted(
            (x, y, z) for x, y, z in (STEP[side] for side in SIDES)
            if (x, y, z) != (0, 1, 0))))
        self.assertIn("not in the plan", answer.reason)
        verdict = powered(view, O)
        self.assertEqual((verdict.low, verdict.high), (0, 1))

    def test_a_diodes_side_input(self):
        """``a_powered_diode_beside_locks_a_repeater``, run: a repeater's
        side input takes a diode's strong signal alone; a comparator's
        takes dust's power, a block of redstone's 15 and a source's strong
        signal too."""
        cells = floored({O: "minecraft:repeater[facing=north]",
                         (1, 0, 0): "minecraft:repeater[facing=east,powered=true]"})
        view = view_of(cells)
        self.assertEqual(control_input(view, (1, 0, 0), "west", diodes_only=True), 15)
        self.assertEqual(control_input(view, (1, 0, 0), "east", diodes_only=True), 0)
        cells[(1, 0, 0)] = dust(15)
        view = view_of(cells)
        self.assertEqual(control_input(view, (1, 0, 0), "west", diodes_only=True), 0)
        self.assertEqual(control_input(view, (1, 0, 0), "west", diodes_only=False), 15)
        cells[(1, 0, 0)] = dust(6)
        self.assertEqual(control_input(view_of(cells), (1, 0, 0), "west",
                                       diodes_only=False), 6)
        cells[(1, 0, 0)] = BLOCK
        view = view_of(cells)
        self.assertEqual(control_input(view, (1, 0, 0), "west", diodes_only=False), 15)
        self.assertEqual(control_input(view, (1, 0, 0), "west", diodes_only=True), 0)
        # A powered wall lever's strong signal goes only to its own block.
        cells[(1, 0, 0)] = "minecraft:lever[face=wall,facing=east,powered=true]"
        view = view_of(cells)
        self.assertEqual(control_input(view, (1, 0, 0), "west", diodes_only=False), 15)
        cells[(1, 0, 0)] = "minecraft:lever[face=wall,facing=north,powered=true]"
        view = view_of(cells)
        self.assertEqual(control_input(view, (1, 0, 0), "west", diodes_only=False), 0)
        cells[(1, 0, 0)] = STONE
        view = view_of(cells)
        self.assertEqual(control_input(view, (1, 0, 0), "west", diodes_only=False), 0)

    def test_a_signal_that_reads_the_world_is_unknown_naming_the_block(self):
        """In 26.3: a trapped chest, a jukebox and the test block read their
        block entity for a signal, and each is named with the phase that
        brings a rule for it (``redstone._RULE_PHASES``), phase 4. The
        comparator's one signal that reads the world, a powered one's
        toward the side it faces away from, is a rule now: what its block
        entity stores (``ComparatorTests``)."""
        cases = (
            ("minecraft:trapped_chest[facing=north,type=single]", "north",
             "a trapped chest", 4),
            ("minecraft:jukebox[has_record=true]", "up", "a jukebox", 4),
            ("minecraft:test_block", "east", "a test block", 4),
        )
        for state, toward, noun, phase in cases:
            with self.subTest(block=state):
                answer = emission(view_of({O: state}), O, toward)
                self.assertIsInstance(answer, Unknown)
                self.assertEqual(answer.cells, (O,))
                self.assertEqual(answer.reason, f"{noun} reads its block entity "
                                 f"for its signal; no rule for it before phase {phase}")
        # A powered comparator facing north gives the cell south of it what
        # it stores, 0 where nothing is stored, and nothing to any other
        # side; an unpowered one gives nothing.
        powered_ = comparator("north", powered=True)
        self.assertEqual(emission(view_of({O: powered_}), O, "south"), 0)
        view = view_of({O: powered_}, block_entities={O: output(7)})
        self.assertEqual([emission(view, O, side) for side in SIDES], [0, 0, 0, 7, 0, 0])
        self.assertEqual([strong(view, O, side) for side in SIDES], [0, 0, 0, 7, 0, 0])
        view = view_of({O: comparator("north")}, block_entities={O: output(7)})
        self.assertEqual(emission(view, O, "south"), 0)
        # A lamp a powered comparator points at is lit by what it stores,
        # and a lever beside the lamp decides it whatever that is.
        cells = floored({O: LAMP, (0, 0, 1): comparator("south", powered=True)})
        self.assertIs(powered(view_of(cells), O), False)
        self.assertIs(powered(view_of(cells, block_entities={(0, 0, 1): output(3)}), O),
                      True)
        stale = view_of(cells, block_entities={(0, 0, 1): output(20)})
        self.assertIsInstance(powered(stale, O), Unknown)
        cells[(1, 0, 0)] = LEVER_ON
        self.assertIs(powered(view_of(cells, block_entities={(0, 0, 1): output(20)}), O),
                      True)
        # Facing north, it gives the lamp nothing.
        cells = floored({O: LAMP, (0, 0, 1): comparator("north", powered=True)})
        self.assertIs(powered(view_of(cells, block_entities={(0, 0, 1): output(9)}), O),
                      False)

    def test_a_cell_not_read_is_unknown_saying_why(self):
        view = view_of({O: STONE}, elsewhere=None)
        for answer in (emission(view, (5, 0, 0), "east"),
                       signal(view, (5, 0, 0), "east"),
                       control_input(view, (5, 0, 0), "east", diodes_only=True)):
            self.assertIsInstance(answer, Unknown)
            self.assertEqual(answer.cells, ((5, 0, 0),))
            self.assertEqual(answer.reason, view.why((5, 0, 0)))

    def test_a_chunk_not_generated_is_named(self):
        """Dust at the edge of the world as generated: what it gives the
        chunk beyond, and what the cells beside it get, wait on a chunk
        nobody generated, and say so."""
        folder = tempfile.mkdtemp(prefix="redstone-")
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        make_save(folder, [(0, 0)])
        save = MinecraftSave.load(folder)
        save.set_block(15, 63, 5, STONE)
        save.set_block(14, 63, 5, STONE)
        view = PlanView.over(save, overlay={(15, 64, 5): dust(9),
                                            (14, 64, 5): LAMP})
        edge, lamp = (15, 64, 5), (14, 64, 5)
        why = "chunk (1, 0) is not generated"
        side = wire_side(view, edge, "east")
        self.assertEqual((side.reason, side.cells), (why, ((16, 64, 5),)))
        self.assertEqual(emission(view, edge, "west"),
                         Unknown(why, cells=[(16, 64, 5)], low=0, high=9))
        self.assertEqual(emission(view, edge, "down"), 9)
        self.assertEqual(powered(view, lamp),
                         Unknown(why, cells=[(16, 64, 5)], low=0, high=1))
        # The stone under the dust hands its strong power back: at least 9.
        # Beside it, and beside the stone, the chunk beyond was not read.
        self.assertEqual(power_into(view, edge),
                         Unknown(why, cells=[(16, 63, 5), (16, 64, 5)], low=9,
                                 high=15))
        # Lit from the other side, the lamp is decided.
        view = PlanView.over(save, overlay={(15, 64, 5): dust(9), lamp: LAMP,
                                            (13, 64, 5): LEVER_ON})
        self.assertIs(powered(view, lamp), True)


class QuasiPowerTests(unittest.TestCase):
    """``quasi_powered``: ``PistonBaseBlock.getNeighborSignal`` (javap,
    26.3, 0-141), each row the game's answer (run, 26.3, over
    ``tools/probe_level.py``'s grid level, whose hand cases ``power_*`` ask
    the same): a piston at the origin with a block of redstone where each
    row puts it."""

    @staticmethod
    def piston(facing):
        return f"minecraft:piston[extended=false,facing={facing}]"

    def ask(self, facing, cells):
        view = view_of({O: self.piston(facing), **cells})
        return redstone.quasi_powered(view, O, facing)

    def test_a_block_at_its_face_never_powers_it(self):
        self.assertIs(self.ask("east", {(1, 0, 0): BLOCK}), False)

    def test_a_block_behind_it_powers_it(self):
        self.assertIs(self.ask("east", {(-1, 0, 0): BLOCK}), True)

    def test_a_block_two_above_it_powers_it(self):
        self.assertIs(self.ask("east", {(0, 2, 0): BLOCK}), True)

    def test_a_block_beside_the_cell_above_it_powers_it(self):
        self.assertIs(self.ask("east", {(0, 1, -1): BLOCK}), True)

    def test_a_block_before_its_face_a_row_up_powers_it(self):
        self.assertIs(self.ask("east", {(1, 1, 0): BLOCK}), True)

    def test_facing_up_the_block_at_its_face_is_no_neighbor_of_the_cell_above(self):
        """Its own cell skips the face, and the cell above is not its own
        neighbor."""
        self.assertIs(self.ask("up", {(0, 1, 0): BLOCK}), False)

    def test_facing_up_a_block_two_above_it_powers_it(self):
        self.assertIs(self.ask("up", {(0, 2, 0): BLOCK}), True)

    def test_a_block_below_it_powers_it_unless_it_faces_down(self):
        """The cell below is read once, as its own neighbor: facing down it
        is the face, and the own-cell read and the cell above's neighbors
        do not reach it."""
        self.assertIs(self.ask("east", {(0, -1, 0): BLOCK}), True)
        self.assertIs(self.ask("down", {(0, -1, 0): BLOCK}), False)

    def test_a_lever_powers_it_through_a_conductor_above(self):
        """A wall lever hung on stone two above strongly powers the stone,
        which hands it on to the cell above the piston's neighbor read; on
        glass, which conducts nothing, the lever reaches nothing it reads."""
        lever = "minecraft:lever[face=wall,facing=south,powered=true]"
        self.assertIs(self.ask("east", {(0, 2, 0): STONE, (0, 2, 1): lever}), True)
        self.assertIs(self.ask("east", {(0, 2, 0): GLASS, (0, 2, 1): lever}), False)

    def test_a_known_signal_beats_an_unknown_elsewhere(self):
        view = view_of({O: self.piston("east"), (-1, 0, 0): BLOCK}, elsewhere=None)
        self.assertIs(redstone.quasi_powered(view, O, "east"), True)

    def test_with_no_known_signal_a_cell_not_read_is_unknown(self):
        view = view_of({O: self.piston("east"), (-1, 0, 0): AIR}, elsewhere=None)
        found = redstone.quasi_powered(view, O, "east")
        self.assertIsInstance(found, Unknown)
        self.assertEqual((found.low, found.high), (0, 1))
        self.assertIn((0, -1, 0), found.cells)
        self.assertNotIn((1, 0, 0), found.cells)    # its face is never read

    def test_it_is_asked_of_any_cell_whatever_stands_there(self):
        view = view_of({O: STONE, (-1, 0, 0): BLOCK})
        self.assertIs(redstone.quasi_powered(view, O, "east"), True)
        view = view_of({O: STONE, (1, 0, 0): BLOCK})
        self.assertIs(redstone.quasi_powered(view, O, "east"), False)

    REPEATER = "minecraft:repeater[delay=1,facing={},locked=false,powered=true]"

    def test_a_repeater_powers_it_only_pointing_at_it(self):
        """A powered repeater behind it gives the side it points to: facing
        west, its input west, it points east at the piston; facing east it
        points away (run, 26.3)."""
        self.assertIs(self.ask("east", {(-1, 0, 0): self.REPEATER.format("west")}), True)
        self.assertIs(self.ask("east", {(-1, 0, 0): self.REPEATER.format("east")}), False)

    def test_a_repeater_at_its_face_powers_a_conductor_standing_there(self):
        """Its own cell is read as its own neighbor below
        (``hasSignal(pos, DOWN)``, 58-72), which is the strong signal into
        that cell where its block conducts (``SignalGetter.getSignal``): a
        piston does not, so a repeater at its face is never read (run,
        26.3), while asked of stone the repeater powers the stone."""
        repeater = {(1, 0, 0): self.REPEATER.format("east")}
        self.assertIs(self.ask("east", repeater), False)
        view = view_of({O: STONE, **repeater})
        self.assertIs(redstone.quasi_powered(view, O, "east"), True)

    def test_what_it_is_given_is_checked(self):
        view = view_of({O: self.piston("east")})
        with self.assertRaises(NBTError):
            redstone.quasi_powered(view, O, "sideways")
        with self.assertRaises(NBTError):
            redstone.quasi_powered(view, (0, 0), "east")

    def test_an_experimental_world_is_refused(self):
        view = view_of({O: self.piston("east")}, flags=EXPERIMENTAL)
        with self.assertRaises(Refused):
            redstone.quasi_powered(view, O, "east")


def _probe_level():
    """``tools/probe_level.py``, for its hand cases, imported as
    :func:`_probe` imports the signal model's probe."""
    sys.path.insert(0, _TOOLS)
    try:
        return importlib.import_module("probe_level")
    finally:
        sys.path.remove(_TOOLS)


class PistonUpdateTests(unittest.TestCase):
    """A piston's next update: ``PistonBaseBlock`` declares no
    ``updateShape``, and its ``neighborChanged`` is ``checkIfExtend``
    (javap, 26.3, 0-223). Each answer is the game's (run, 26.3, over the
    level stage's grid level; the hand cases of ``tools/probe_level.py``
    ask the same)."""

    #: A redstone block behind a piston facing east: it powers it.
    BEHIND = (-1, 0, 0)

    def update(self, cells, cell=O, **kwargs):
        found = next_update(view_of(cells, **kwargs), cell)
        self.assertIsInstance(found, Update, getattr(found, "reason", found))
        return found

    def test_at_rest_both_ways(self):
        """Retracted with nothing powering it, and extended, powered, its
        own arm before it: no update changes either, and nothing is noted."""
        rest = self.update({O: piston_of()})
        self.assertEqual((rest.shape, rest.neighbor, rest.note), ((), (), ()))
        self.assertEqual(rest.after, rest.stored)
        self.assertTrue(rest.at_rest)
        out = self.update({O: piston_of(extended=True), (1, 0, 0): arm_of(),
                           self.BEHIND: BLOCK})
        self.assertEqual((out.shape, out.neighbor, out.note), ((), (), ()))
        self.assertTrue(out.at_rest)
        sticky = self.update({O: piston_of("up", extended=True, sticky=True),
                              (0, 1, 0): arm_of("up", sticky=True), self.BEHIND: BLOCK})
        self.assertTrue(sticky.at_rest)
        self.assertEqual(sticky.note, ())

    def test_powered_and_free_it_extends(self):
        found = self.update({O: piston_of(), self.BEHIND: BLOCK, (1, 0, 0): STONE})
        self.assertEqual(found.neighbor, ("event", 0, "east"))
        self.assertEqual(found.after, BlockState.parse(piston_of(extended=True)))
        self.assertEqual((found.shape, found.note), ((), ()))
        self.assertFalse(found.at_rest)
        # Powered two above it, facing up: the cell above is its face.
        found = self.update({O: piston_of("up"), (0, 2, 0): BLOCK})
        self.assertEqual(found.neighbor, ("event", 0, "up"))
        self.assertEqual(found.after, BlockState.parse(piston_of("up", extended=True)))

    def test_unpowered_and_extended_it_contracts(self):
        found = self.update({O: piston_of(extended=True), (1, 0, 0): arm_of()})
        self.assertEqual(found.neighbor, ("event", 1, "east"))
        self.assertEqual(found.after, BlockState.parse(piston_of()))
        self.assertFalse(found.at_rest)
        # Headless and unpowered, it contracts all the same.
        found = self.update({O: piston_of(extended=True)})
        self.assertEqual((found.neighbor, found.note), (("event", 1, "east"), ()))

    def test_powered_and_held_back_it_is_jammed_and_at_rest(self):
        """The resolver fails at the obsidian, and ``checkIfExtend`` queues
        nothing (43-58): at rest, the note naming the obsidian's cell."""
        cells = {O: piston_of(), self.BEHIND: BLOCK, (1, 0, 0): STONE, (2, 0, 0): OBSIDIAN}
        found = self.update(cells)
        self.assertTrue(found.at_rest)
        self.assertEqual(found.after, found.stored)
        kind, at, words = found.note
        self.assertEqual((kind, at), ("jammed", (2, 0, 0)))
        self.assertEqual(words, "is powered and stays retracted: the line the piston "
                         "at (0, 0, 0) pushes meets minecraft:obsidian at (2, 0, 0): "
                         "it is IMMOVEABLE")
        # At its start, past the count, and against the piston itself.
        cells = {O: piston_of(), self.BEHIND: BLOCK, (1, 0, 0): CHEST}
        self.assertEqual(self.update(cells).note[2], (
            f"is powered and stays retracted: the piston at (0, 0, 0) cannot push "
            f"{BlockState.parse(CHEST)} at (1, 0, 0): it holds a block entity"))
        cells = {O: piston_of(), self.BEHIND: BLOCK,
                 **{(x, 0, 0): STONE for x in range(1, 14)}}
        self.assertEqual(self.update(cells).note, (
            "jammed", (13, 0, 0), "is powered and stays retracted: the piston at "
            "(0, 0, 0) would move more than 12 blocks: the count passes 12 at "
            "(13, 0, 0)"))
        slime = "minecraft:slime_block"
        cells = {O: piston_of(), (0, -1, 0): BLOCK, (1, 0, 0): slime, (1, 1, 0): slime,
                 (0, 1, 0): slime, (-1, 1, 0): slime, self.BEHIND: STONE}
        found = self.update(cells)
        self.assertEqual(found.note[:2], ("jammed", O))
        self.assertTrue(found.note[2].endswith("pushes meets the piston itself"),
                        found.note[2])
        self.assertTrue(found.note[2].startswith("is powered and stays retracted: "
                                                 "the line the piston at (0, 0, 0) "))

    def test_extended_with_no_arm_before_it_is_headless(self):
        """Powered and extended with air, or an arm that is not its own,
        before it: no update of the game's changes it, and the note says
        so."""
        for ahead, shown in ((None, "minecraft:air"),
                             (arm_of(sticky=True), arm_of(sticky=True)),
                             (arm_of("west"), arm_of("west")), (STONE, STONE)):
            cells = {O: piston_of(extended=True), self.BEHIND: BLOCK}
            if ahead is not None:
                cells[(1, 0, 0)] = ahead
            with self.subTest(ahead=shown):
                found = self.update(cells)
                self.assertTrue(found.at_rest)
                self.assertEqual(found.note, (
                    "headless", (1, 0, 0),
                    f"is extended with no arm before it: (1, 0, 0) holds "
                    f"{BlockState.parse(shown)}; no update gives it one, and what "
                    f"its return leaves in that cell is the block's and the "
                    f"piston's to decide"))

    def test_a_moving_piston_two_before_it(self):
        """Unpowered and extended: with no block entity stored there the
        game makes none (``MovingPistonBlock.newBlockEntity`` 0-1) and sends
        event 1; with one, whether it lets go of its block reads a travel
        in progress (117-207), which is not judged; with one that cannot
        be read, neither."""
        cells = {O: piston_of(extended=True), (1, 0, 0): arm_of(), (2, 0, 0): MOVING_EAST}
        self.assertEqual(self.update(cells).neighbor, ("event", 1, "east"))
        view = view_of(cells, block_entities={(2, 0, 0): bare("piston")})
        found = next_update(view, O)
        self.assertIsInstance(found, Unjudged)
        self.assertEqual(found.reason, "the piston at (0, 0, 0) would retract with a "
                         "moving piston two before it at (2, 0, 0): whether it lets "
                         "go of its block reads a travel in progress")
        unread = view_of({}, elsewhere=None).with_cells(
            {O: piston_of(extended=True), (2, 0, 0): MOVING_EAST})
        self.assertIsNotNone(unread.block_entity_why((2, 0, 0)))
        quiet = {cell: AIR for cell in _quasi_cells(O, "east")}
        found = next_update(unread.with_cells({**quiet, (1, 0, 0): arm_of()}), O)
        self.assertIsInstance(found, Unjudged)
        self.assertIn("reads a travel in progress", found.reason)
        # Facing another way, it is no travel of this piston's.
        cells[(2, 0, 0)] = "minecraft:moving_piston[facing=up,type=normal]"
        view = view_of(cells, block_entities={(2, 0, 0): bare("piston")})
        self.assertEqual(next_update(view, O).neighbor, ("event", 1, "east"))

    def test_a_cell_it_reads_that_was_not_read_is_not_judged(self):
        """An arm cell not read, where the piston is powered and extended;
        and the cell two ahead, where it is not."""
        quiet = {cell: AIR for cell in _quasi_cells(O, "east")}
        view = view_of({O: piston_of(extended=True), self.BEHIND: BLOCK}, elsewhere=None)
        found = next_update(view, O)
        self.assertIsInstance(found, Unjudged)
        self.assertEqual(found.reason, view.why((1, 0, 0)))
        view = view_of({**quiet, O: piston_of(extended=True), (1, 0, 0): arm_of()},
                       elsewhere=None)
        found = next_update(view, O)
        self.assertIsInstance(found, Unjudged)
        self.assertEqual(found.reason, view.why((2, 0, 0)))
        # With nothing it reads for its power known, its power is unknown.
        view = view_of({O: piston_of()}, elsewhere=None)
        self.assertIsInstance(next_update(view, O), Unjudged)

    def test_no_shape_update_changes_it_and_it_gives_and_joins_nothing(self):
        """It declares no ``updateShape``, ``getSignal`` or
        ``isSignalSource`` (javap, 26.3, its member list): the generated
        facts give every state of both no signal any way, and no dust
        joins it."""
        for name in redstone.PISTONS:
            for props in _states_of(name):
                with self.subTest(block=name, props=props):
                    record = mechanics(name, props)
                    self.assertFalse(record.source)
                    self.assertEqual((record.weak, record.strong), ((0,) * 6, (0,) * 6))
                    self.assertFalse(any(record.connects))
                    self.assertEqual(footing(name, props), ())
                    state = BlockState(name, props)
                    found = next_update(view_of({O: state}), O)
                    self.assertEqual(found.shape, ())
        self.assertEqual(survives(view_of({O: piston_of()}), O), True)

    def test_a_fault_says_it_would_extend_or_retract(self):
        report = rest_state(view_of({O: piston_of(), self.BEHIND: BLOCK}), [O])
        fault, = report.faults
        self.assertEqual((fault.kind, fault.props, fault.by, fault.delay),
                         ("stale", ("extended",), "neighbor", 0))
        self.assertEqual(fault.reason, "would extend at its next neighbor update: it "
                         "is powered")
        report = rest_state(view_of({O: piston_of(extended=True), (1, 0, 0): arm_of()}),
                            [O])
        self.assertEqual(report.faults[0].reason, "would retract at its next neighbor "
                         "update: nothing powers it")

    def test_the_hand_cases_answers(self):
        """Every ``neighbor``, ``shape`` and ``survives`` question of
        ``tools/probe_level.py``'s hand cases, answered through the level
        stage's one adapter as the game answered it (cases 47 and 48 as
        predicted, which gate L2 holds to the game)."""
        probe = _probe_level()
        from fixtures import level_cases
        asked = 0
        for name, _twin, cells, expected, center in probe._hand_list():
            view = level_cases.view_of(probe.pr._laid(cells))
            for token, said in expected:
                if token.split(":")[0] not in ("neighbor", "shape", "survives"):
                    continue
                with self.subTest(case=name, token=token):
                    self.assertEqual(level_cases.answer(view, token, center), said)
                asked += 1
        self.assertGreaterEqual(asked, 20)


def _quasi_cells(cell, facing) -> list:
    """The cells ``quasi_powered`` reads for a piston at ``cell`` facing
    ``facing``: each neighbor but its face, then each neighbor of the cell
    above but ``cell``."""
    above = (cell[0], cell[1] + 1, cell[2])
    found = [tuple(a + b for a, b in zip(cell, STEP[side])) for side in SIDES
             if side != facing]
    found += [tuple(a + b for a, b in zip(above, STEP[side])) for side in SIDES
              if side != "down"]
    return found


class PistonArmTests(unittest.TestCase):
    """A piston's arm (``PistonHeadBlock``): it breaks at a shape update
    from its base's side unless that base fits it or is a moving piston
    facing its way (``updateShape`` 0-49, ``canSurvive`` 0-69,
    ``isFittingBase`` 0-69, javap, 26.3). What the game was asked of it is
    four hand cases of ``tools/probe_level.py``, whose answers
    ``fixtures/level_stage.json`` keeps: ``a_head_on_its_base_stands``,
    ``a_lone_head_breaks``, ``a_head_of_the_other_type_breaks`` and
    ``a_head_on_a_retracted_base_breaks`` -- on a base of the other type,
    or a retracted one, ``air`` from the base's side and ``same`` from the
    other five. The rows of :meth:`bases` for a moving piston, facing its
    way or another, and for its own piston facing another way are read off
    the bytecode alone (``PistonHeadBlock.canSurvive`` 0-69, which asks a
    moving piston's facing and nothing else of it) and were not asked of
    the game."""

    ARM = (1, 0, 0)

    def bases(self):
        """``(name, base at the origin or None, stands)``."""
        return (("its own extended piston", piston_of(extended=True), True),
                ("a sticky piston, the other type", piston_of(extended=True, sticky=True),
                 False),
                ("its own piston, retracted", piston_of(), False),
                ("its own piston, facing another way", piston_of("up", extended=True),
                 False),
                ("a moving piston facing its way", MOVING_EAST, True),
                ("a moving piston facing another way",
                 "minecraft:moving_piston[facing=west,type=normal]", False),
                ("nothing", None, False),
                ("stone", STONE, False))

    def test_each_base(self):
        for name, base, stands in self.bases():
            cells = {self.ARM: arm_of()}
            if base is not None:
                cells[O] = base
            view = view_of(cells)
            with self.subTest(base=name):
                found = next_update(view, self.ARM)
                self.assertIsInstance(found, Update)
                self.assertEqual(found.neighbor, ())
                self.assertEqual(found.note, ())
                self.assertIs(survives(view, self.ARM), stands)
                if stands:
                    self.assertTrue(found.at_rest)
                    self.assertEqual(found.after, found.stored)
                else:
                    self.assertEqual(found.shape, (("west", None),))
                    self.assertIsNone(found.after)
        # The sticky type on a sticky piston stands, on a plain one not.
        view = view_of({O: piston_of(extended=True, sticky=True),
                        self.ARM: arm_of(sticky=True)})
        self.assertTrue(next_update(view, self.ARM).at_rest)
        view = view_of({O: piston_of(extended=True), self.ARM: arm_of(sticky=True)})
        self.assertFalse(next_update(view, self.ARM).at_rest)

    def test_only_its_bases_side_asks(self):
        """With its base gone, the shape update from its base's side
        breaks it and the other five change nothing, whatever stands
        there; ``short`` changes nothing either."""
        for facing in SIDES:
            back = OPPOSITE[facing]
            arm = arm_of(facing, short=True)
            cells = {O: arm, **{STEP[side]: STONE for side in SIDES if side != back}}
            with self.subTest(facing=facing):
                found = next_update(view_of(cells), O)
                self.assertEqual(found.shape, ((back, None),))
                self.assertEqual(found.neighbor, ())

    def test_its_neighbor_update_does_nothing(self):
        view = view_of({self.ARM: arm_of(), O: piston_of(extended=True),
                        (2, 0, 0): BLOCK, (1, 1, 0): LEVER_ON})
        found = next_update(view, self.ARM)
        self.assertEqual((found.shape, found.neighbor), ((), ()))

    def test_a_base_not_read_is_not_judged(self):
        view = view_of({self.ARM: arm_of()}, elsewhere=None)
        found = next_update(view, self.ARM)
        self.assertIsInstance(found, Unjudged)
        self.assertEqual(found.reason, view.why(O))
        answer = survives(view, self.ARM)
        self.assertIsInstance(answer, Unknown)
        self.assertEqual((answer.low, answer.high, answer.cells), (0, 1, (O,)))

    def test_its_fault_names_what_stands_behind_it(self):
        report = rest_state(view_of({O: piston_of(), self.ARM: arm_of()}))
        fault = next(each for each in report.faults if each.cell == self.ARM)
        self.assertEqual((fault.kind, fault.by, fault.derived), ("breaks", "shape:west", None))
        self.assertEqual(fault.reason, (
            "would break at a shape update from west: a piston arm needs its own "
            f"extended piston behind it, and (0, 0, 0) holds "
            f"{BlockState.parse(piston_of())}"))


class MovingPistonTests(unittest.TestCase):
    """A moving piston: ``MovingPistonBlock`` declares no ``updateShape``
    and no ``neighborChanged`` (javap, 26.3, its member list), so a shape
    update leaves it as it is and a neighbor update does nothing -- read off
    the bytecode, and not asked of the game: ``fixtures/level_stage.json``
    holds a moving piston only ahead of a piston, never as the cell asked
    -- and it is never a machine at rest: a fault though no update changes
    it."""

    def test_with_a_block_entity_it_is_a_travel_in_progress(self):
        view = view_of({O: MOVING_EAST}, block_entities={O: bare("piston")})
        found = next_update(view, O)
        self.assertEqual((found.shape, found.neighbor), ((), ()))
        self.assertTrue(found.at_rest)
        self.assertEqual(found.note, ("moving", O, "is a travel in progress: its block "
                                      "entity sets down what it carries within 2 ticks"))
        fault, = rest_state(view).faults
        self.assertEqual((fault.kind, fault.props, fault.derived, fault.by, fault.delay),
                         ("moving", (), BlockState.parse(MOVING_EAST), "", 0))
        self.assertEqual(str(fault), f"{O} {BlockState.parse(MOVING_EAST)}: is a travel "
                         f"in progress: its block entity sets down what it carries "
                         f"within 2 ticks")

    def test_with_none_stored_the_game_never_clears_it(self):
        view = view_of({O: MOVING_EAST})
        fault, = rest_state(view).faults
        self.assertEqual(fault.kind, "moving")
        self.assertEqual(fault.reason, "is a moving piston with no block entity: the "
                         "game makes it none and never clears it")

    def test_a_block_entity_that_cannot_be_read_is_not_judged(self):
        view = view_of({}, elsewhere=None).with_cells({O: MOVING_EAST})
        found = next_update(view, O)
        self.assertIsInstance(found, Unjudged)
        self.assertEqual(found.reason, view.block_entity_why(O))

    def test_a_block_entity_of_another_type_is_not_judged(self):
        view = view_of({O: MOVING_EAST}, block_entities={O: bare("chest")})
        found = next_update(view, O)
        self.assertIsInstance(found, Unjudged)
        self.assertEqual(found.cell, O)
        self.assertIn("is a minecraft:chest", found.reason)
        self.assertIn("holds a minecraft:piston", found.reason)

    def test_it_is_no_family_and_survives_is_not_asked_of_it(self):
        self.assertIsNone(_family(BlockState.parse(MOVING_EAST)))
        with self.assertRaises(NBTError):
            survives(view_of({O: MOVING_EAST}), O)


class GameWrittenTests(unittest.TestCase):
    """A machine the game generated, in the 26.3 fixture: a lit redstone
    wall torch at (-196, 54, 318), hung west on stone, over a powered rail.
    The game keeps a lit torch only where the block it hangs on gives it
    nothing, and it powered the rail; local power must agree with both."""

    TORCH = (-196, 54, 318)

    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.mkdtemp(prefix="redstone-modern-")
        region = os.path.join(cls.folder, "dimensions", "minecraft", "overworld",
                              "region")
        os.makedirs(region)
        shutil.copyfile(MODERN_REGION, os.path.join(region, "r.-1.0.mca"))
        shutil.copyfile(MODERN_LEVEL_DAT, os.path.join(cls.folder, "level.dat"))
        cls.view = PlanView.over(MinecraftSave.load(cls.folder,
                                                    dimensions=[OVERWORLD]))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.folder, ignore_errors=True)

    def test_the_torch_and_the_rail_it_powers(self):
        x, y, z = self.TORCH
        self.assertEqual(str(self.view.state(self.TORCH)),
                         "minecraft:redstone_wall_torch[facing=west,lit=true]")
        self.assertEqual(str(self.view.state((x, y - 1, z))),
                         "minecraft:powered_rail[powered=true,shape=north_south,"
                         "waterlogged=false]")
        self.assertEqual(signal(self.view, (x + 1, y, z), "west"), 0)
        self.assertIs(powered(self.view, (x, y - 1, z)), True)
        self.assertEqual(emission(self.view, self.TORCH, "down"), 15)
        self.assertEqual(emission(self.view, self.TORCH, "east"), 0)

    def test_the_game_left_the_torch_at_rest(self):
        """The game settled this machine itself: the torch is at rest, and
        so are the powered rail it powers and the two plain rails either
        side of it -- the game's own write of a rail's ``powered``, held."""
        x, y, z = self.TORCH
        found = next_update(self.view, self.TORCH)
        self.assertIsInstance(found, Update)
        self.assertTrue(found.at_rest)
        box = [(x + dx, y + dy, z + dz) for dx in (-1, 0, 1) for dy in (-1, 0, 1)
               for dz in (-1, 0, 1)]
        report = rest_state(self.view, box)
        self.assertEqual((report.read, report.judged, report.faults,
                          report.unjudged), (27, 4, (), ()))
        rail = next_update(self.view, (x, y - 1, z))
        self.assertIsInstance(rail, Update)
        self.assertTrue(rail.at_rest)
        self.assertIn("1 powered or activator rail, 2 rails", report.text())
        self.assertEqual(settle(self.view, box).changed, ())


class WireTests(unittest.TestCase):
    """``RedstoneWireBlock``'s connection rule and its evaluator's power
    rule, held to the game's answers case by case."""

    def test_dust_climbs_onto_glass_and_takes_nothing_back_down(self):
        """``dust_climbs_onto_glass`` and its twins, all run in the game."""
        cells = {(0, -1, 0): STONE, O: dust(15), (1, 0, 0): GLASS,
                 (1, 1, 0): dust(0)}
        self.assertEqual(incoming_wire(view_of(cells), (1, 1, 0)), 14)
        cells.update({O: dust(0), (1, 1, 0): dust(15)})
        self.assertEqual(incoming_wire(view_of(cells), O), 0)
        cells[(1, 0, 0)] = STONE
        self.assertEqual(incoming_wire(view_of(cells), O), 14)

    def test_a_conductor_over_the_dust_cuts_the_climb(self):
        """``a_conductor_over_the_dust_cuts_the_climb``, run."""
        cells = {(0, -1, 0): STONE, O: dust(0), (1, 0, 0): STONE,
                 (1, 1, 0): dust(15), (0, 1, 0): STONE}
        self.assertEqual(incoming_wire(view_of(cells), O), 0)

    def test_the_climb_over_an_unread_cell_is_unknown_up_to_what_it_would_give(self):
        """The game reads the dust on the conductor beside a dust only when
        the cell over that dust is no conductor. With that cell not read,
        the climb gives 0 or the far dust's power less one, so the answer is
        unknown between them, naming the cell; read as air it is the power
        less one, read as stone 0."""
        cells = {O: dust(0), (0, -1, 0): STONE, (1, 0, 0): STONE, (1, 1, 0): dust(9)}
        for side in ("north", "south", "west"):
            dx, _dy, dz = STEP[side]
            cells.update({(dx, 0, dz): AIR, (dx, -1, dz): STONE})
        found = incoming_wire(view_of(cells, elsewhere=None), O)
        self.assertIsInstance(found, Unknown)
        self.assertEqual((found.low, found.high, found.cells), (0, 8, ((0, 1, 0),)))
        self.assertEqual(incoming_wire(view_of({**cells, (0, 1, 0): AIR},
                                               elsewhere=None), O), 8)
        self.assertEqual(incoming_wire(view_of({**cells, (0, 1, 0): STONE},
                                               elsewhere=None), O), 0)

    def test_a_conductor_hides_dust_from_dust(self):
        """``a_conductor_hides_dust_from_dust``, run: the target is 0
        through stone and 15 through a powered repeater."""
        cells = floored({(-1, 0, 0): dust(15), O: STONE, (1, 0, 0): dust(0)})
        self.assertEqual(wire_target(view_of(cells), (1, 0, 0)), 0)
        cells[O] = "minecraft:repeater[facing=west,powered=true]"
        self.assertEqual(wire_target(view_of(cells), (1, 0, 0)), 15)

    def test_a_block_of_redstone_gives_15_with_no_dust(self):
        """``block_power_15_needs_no_dust``."""
        cells = floored({O: dust(3), (1, 0, 0): BLOCK, (-1, 0, 0): dust(15)})
        view = view_of(cells)
        self.assertEqual(wire_target(view, O), 15)
        self.assertEqual(power_into(view, O, for_wire=True), 15)
        self.assertEqual(incoming_wire(view, O), 14)

    def test_dust_climbs_a_trapdoor_side_on(self):
        """``dust_climbs_a_trapdoor_side_on`` and its twins, run."""
        trapdoor = "minecraft:oak_trapdoor[facing=north,half=bottom,open=false]"
        cells = {(0, -1, 0): STONE, O: dust(0), (1, 0, 0): trapdoor,
                 (1, 1, 0): dust(0)}
        self.assertEqual(wire_side(view_of(cells), O, "east"), "side")
        cells[(1, 0, 0)] = GLASS
        self.assertEqual(wire_side(view_of(cells), O, "east"), "up")
        cells.update({(1, 0, 0): trapdoor, (0, 1, 0): STONE})
        self.assertEqual(wire_side(view_of(cells), O, "east"), "none")

    def test_what_dust_climbs_and_what_it_joins(self):
        """Dust climbs what it stands on, ``up`` where the face toward it is
        whole; a bottom slab it neither stands on nor climbs."""
        cases = (
            ("minecraft:soul_sand", "up"),
            ("minecraft:oak_slab[type=top,waterlogged=false]", "side"),
            ("minecraft:hopper[enabled=true,facing=down]", "side"),
            ("minecraft:oak_slab[type=bottom,waterlogged=false]", "none"),
        )
        for beside, expected in cases:
            with self.subTest(beside=beside):
                cells = {(0, -1, 0): STONE, O: dust(0), (1, 0, 0): beside,
                         (1, 1, 0): dust(0)}
                self.assertEqual(wire_side(view_of(cells), O, "east"), expected)
        joins = (
            (BLOCK, "side"), (STONE, "none"), (GLASS, "none"),
            ("minecraft:repeater[facing=east]", "side"),
            ("minecraft:repeater[facing=north]", "none"),
            # An observer joins dust at its back only: facing east, its
            # back is west, toward the dust west of it.
            ("minecraft:observer[facing=east]", "side"),
            ("minecraft:observer[facing=west]", "none"),
        )
        for beside, expected in joins:
            with self.subTest(beside=beside):
                cells = {(0, -1, 0): STONE, O: dust(0), (1, 0, 0): beside}
                self.assertEqual(wire_side(view_of(cells), O, "east"), expected)
        # Dust a step down joins past what does not conduct, and not past
        # what does.
        cells = {(0, -1, 0): STONE, O: dust(0), (1, 0, 0): GLASS,
                 (1, -1, 0): dust(0)}
        self.assertEqual(wire_side(view_of(cells), O, "east"), "side")
        cells[(1, 0, 0)] = STONE
        self.assertEqual(wire_side(view_of(cells), O, "east"), "none")

    def test_the_shape_follows_from_the_joins_and_the_stored_dot(self):
        """Every pattern of the four joins (none by air, side by dust
        beside, up by dust on stone beside), and four stored shapes. The
        rule in words: a stored dot with nothing joining stays a dot;
        anything else with nothing joining is a cross; one join makes a
        line through the dust; two or more leave the joined sides."""
        stored_shapes = {
            "dot": dot(4),
            "cross": dust(4),
            "line": dust(4, east="none", west="none"),
            "odd": dust(4, north="up", south="none", west="none"),
        }
        made = {"none": None, "side": dust(1), "up": None}
        checked = 0
        for pattern in _patterns(HORIZONTAL, ("none", "side", "up")):
            for kind, stored in stored_shapes.items():
                cells = {(0, -1, 0): STONE, O: stored}
                for side, join in pattern.items():
                    x, _, z = STEP[side]
                    if join == "side":
                        cells[(x, 0, z)] = made["side"]
                        cells[(x, -1, z)] = STONE
                    elif join == "up":
                        cells[(x, 0, z)] = STONE
                        cells[(x, 1, z)] = dust(1)
                joined = [side for side in HORIZONTAL if pattern[side] != "none"]
                expected = dict(pattern)
                if not joined:
                    fill = "none" if kind == "dot" else "side"
                    expected = dict.fromkeys(HORIZONTAL, fill)
                elif len(joined) == 1:
                    expected[OPPOSITE[joined[0]]] = "side"
                got = wire_sides(view_of(cells), O)
                with self.subTest(pattern=pattern, stored=kind):
                    self.assertEqual(got, BlockState(WIRE, {
                        **expected, "power": "4"}))
                    self.assertEqual(list(got.properties),
                                     sorted(got.properties), "complete, in order")
                checked += 1
        self.assertEqual(checked, 81 * 4)

    def test_a_dot_beside_a_lever_becomes_a_line_and_takes_15(self):
        """``a_dot_with_nothing_round_it_rests`` and its twin, run: the
        dot's shape from above and its target."""
        cells = {(0, -1, 0): STONE, O: dot(0)}
        self.assertEqual(wire_sides(view_of(cells), O), BlockState.parse(dot(0)))
        self.assertEqual(wire_target(view_of(cells), O), 0)
        cells = floored({O: dot(0), (1, 0, 0): LEVER_ON})
        self.assertEqual(str(wire_sides(view_of(cells), O)),
                         "minecraft:redstone_wire[east=side,north=none,power=0,"
                         "south=none,west=side]")
        self.assertEqual(wire_target(view_of(cells), O), 15)
        # A dot of power 5 with nothing round it falls to 0, still a dot.
        cells = {(0, -1, 0): STONE, O: dot(5)}
        self.assertEqual(wire_target(view_of(cells), O), 0)
        self.assertEqual(wire_sides(view_of(cells), O), BlockState.parse(dot(5)))

    def test_power_plays_no_part_in_the_shape_and_the_shape_none_in_power(self):
        """Dust beside at 9, and dust at 12 on top of stone beside: whatever
        the dust at O stores, it is a corner, east and up the north side,
        and comes to 11. Dust on top of glass beside would give it nothing:
        past a block that does not conduct the game reads a step down."""
        around = floored({(1, 0, 0): dust(9), (0, 0, -1): STONE,
                          (0, 1, -1): dust(12)})
        shapes, targets, incomings = set(), set(), set()
        for stored in (dot(0), dot(7), dust(0), dust(15),
                       dust(3, north="up", east="none")):
            view = view_of(floored({**around, O: stored}))
            shape = wire_sides(view, O)
            shapes.add(str(shape.with_properties(power="0")))
            targets.add(wire_target(view, O))
            incomings.add(incoming_wire(view, O))
        self.assertEqual(shapes, {"minecraft:redstone_wire[east=side,north=up,"
                                  "power=0,south=none,west=none]"})
        self.assertEqual(targets, {11})
        self.assertEqual(incomings, {11})
        around[(0, 0, -1)] = GLASS
        view = view_of(floored({**around, O: dust(0)}))
        self.assertEqual(incoming_wire(view, O), 8)


class SettleWiresTests(unittest.TestCase):
    """The one power every dust of a region comes to."""

    def test_a_line_from_a_lever_loses_one_a_block(self):
        cells = {(x, -1, 0): STONE for x in range(20)}
        cells[O] = LEVER_ON
        wires = [(x, 0, 0) for x in range(1, 20)]
        cells.update(dict.fromkeys(wires, dust(0)))
        settled = settle_wires(view_of(cells), wires)
        self.assertEqual(list(settled), wires)
        self.assertEqual(list(settled.values()), [*range(15, -1, -1), 0, 0, 0])

    def test_it_is_the_one_fixed_point_of_the_target(self):
        """Over networks of dust among blocks that feed it, climb it and cut
        it, the target rule iterated from every dust at 0 and from every dust
        at 15 comes to one answer, and it is settle_wires'."""
        rng = random.Random(0x5EED1D)
        tried = 0
        for _ in range(20):
            cells = _network(rng)
            wires = sorted(c for c, s in cells.items() if s.startswith(WIRE))
            if not wires:
                continue
            view = view_of(cells)
            settled = settle_wires(view, wires)
            from_below = _iterate(self, view, wires, 0)
            from_above = _iterate(self, view, wires, 15)
            self.assertEqual(from_below, from_above, "two fixed points")
            self.assertEqual(settled, from_below)
            tried += 1
        self.assertGreater(tried, 15)

    def test_dust_outside_the_region_keeps_its_stored_power(self):
        cells = {(x, -1, 0): STONE for x in range(8)}
        cells[O] = LEVER_ON
        cells.update({(x, 0, 0): dust(0) for x in range(1, 8)})
        cells[(4, 0, 0)] = dust(2)
        region = [(x, 0, 0) for x in range(5, 8)]
        settled = settle_wires(view_of(cells), region)
        self.assertEqual(settled, {(5, 0, 0): 1, (6, 0, 0): 0, (7, 0, 0): 0})
        cells[(4, 0, 0)] = dust(13)
        self.assertEqual(settle_wires(view_of(cells), region),
                         {(5, 0, 0): 12, (6, 0, 0): 11, (7, 0, 0): 10})

    def test_dust_on_glass_takes_power_up_and_gives_none_down(self):
        """The edges are directed: the lower line climbs to the upper, and
        nothing comes back down off the glass."""
        cells = {(x, -1, 0): STONE for x in range(6)}
        cells[O] = LEVER_ON
        cells.update({(1, 0, 0): dust(0), (2, 0, 0): GLASS, (2, 1, 0): dust(0),
                      (3, 0, 0): GLASS, (3, 1, 0): dust(0)})
        wires = [(1, 0, 0), (2, 1, 0), (3, 1, 0)]
        self.assertEqual(list(settle_wires(view_of(cells), wires).values()),
                         [15, 14, 13])
        cells[O] = AIR
        cells[(4, 1, 0)] = BLOCK
        cells[(4, 0, 0)] = GLASS
        self.assertEqual(list(settle_wires(view_of(cells), wires).values()),
                         [0, 14, 15])

    def test_what_holds_no_dust_is_left_out_and_what_was_not_read_says_why(self):
        cells = {(0, -1, 0): STONE, O: dust(3), (1, 0, 0): STONE}
        view = view_of(cells, elsewhere=None)
        settled = settle_wires(view, [(1, 0, 0), O, (9, 9, 9), O])
        self.assertEqual(list(settled), [O, (9, 9, 9)])
        self.assertEqual(settled[(9, 9, 9)].reason, view.why((9, 9, 9)))
        self.assertIsInstance(settled[O], Unknown, "its neighbors were not read")
        self.assertEqual(settle_wires(view, []), {})

    def test_what_was_not_read_bounds_what_it_reaches(self):
        """One cell beside a line of dust is not read: every dust it can
        reach is an Unknown whose bounds hold whatever stood there, and
        every dust it cannot is known."""
        box = {(x, y, z): AIR for x in range(-2, 11) for y in range(-2, 3)
               for z in range(-2, 3)}
        box.update({(x, -1, 0): STONE for x in range(0, 9)})
        box[O] = "minecraft:lever[face=floor,facing=north,powered=false]"
        wires = [(x, 0, 0) for x in range(1, 9)]
        box.update(dict.fromkeys(wires, dust(0)))
        # A glass block cuts the line after the fourth dust: nothing goes
        # back past it from the unread cell.
        box[(5, 0, 0)] = GLASS
        box[(5, 1, 0)] = AIR
        wires.remove((5, 0, 0))
        hole = (3, 0, 1)
        del box[hole]
        view = view_of(box, elsewhere=None)
        settled = settle_wires(view, wires)
        reached = [cell for cell in wires if isinstance(settled[cell], Unknown)]
        self.assertEqual(reached, [(1, 0, 0), (2, 0, 0), (3, 0, 0), (4, 0, 0)])
        for cell in reached:
            self.assertIn(view.why(hole), settled[cell].reasons)
            self.assertIn(hole, settled[cell].cells)
        for candidate in (AIR, STONE, GLASS, BLOCK, dust(15), dust(4),
                          "minecraft:redstone_torch[lit=true]", LEVER_ON):
            filled = view_of({**box, hole: candidate}, elsewhere=None)
            truth = _iterate(self, filled, wires, 0)
            with self.subTest(candidate=candidate):
                for cell in wires:
                    answer = settled[cell]
                    if isinstance(answer, Unknown):
                        self.assertLessEqual(answer.low, truth[cell])
                        self.assertLessEqual(truth[cell], answer.high)
                    else:
                        self.assertEqual(answer, truth[cell])

    def test_a_circuit_settles_its_dust_sides_first_then_power(self):
        """The recipe a circuit settles its dust by (``Circuit``'s, in
        ``circuit._settle_dust``), over a plan alone: the sides first, then
        the power, every other part as declared."""
        cells = {(x, -1, 0): BlockState.parse(STONE) for x in range(5)}
        cells[O] = BlockState.parse(LEVER_ON)
        cells.update({(x, 0, 0): BlockState.parse(dust(0)) for x in (1, 2, 3)})
        cells[(4, 0, 0)] = BlockState.parse(LAMP)
        wire = sorted((c for c, s in cells.items() if s.name == WIRE),
                      key=lambda c: (c[1], c[2], c[0]))
        view = PlanView.of(cells)
        shaped = {c: wire_sides(view, c) for c in wire}
        self.assertFalse(any(isinstance(s, Unknown) for s in shaped.values()))
        shaped = {c: s.canonical() for c, s in shaped.items()}
        cells = {**cells, **shaped}
        powers = settle_wires(PlanView.of(cells), wire)
        cells = {**cells, **{c: shaped[c].with_properties(power=str(powers[c]))
                             .canonical() for c in wire}}
        self.assertEqual([str(cells[c]) for c in wire], [
            "minecraft:redstone_wire[east=side,north=none,power=15,south=none,west=side]",
            "minecraft:redstone_wire[east=side,north=none,power=14,south=none,west=side]",
            "minecraft:redstone_wire[east=side,north=none,power=13,south=none,west=side]",
        ])
        # Pointing into the lamp, the line at its end lights it.
        self.assertIs(powered(PlanView.of(cells), (4, 0, 0)), True)
        for c in wire:
            self.assertIs(cells[c].canonical(), cells[c])


class FamilyInputTests(unittest.TestCase):
    """What each family reads: a repeater's input, side input and priority,
    a torch's block, and every family's footing -- the hand cases the game
    answered (the probe's, whose answers ``fixtures/redstone.json`` holds),
    each beside its twin."""

    def test_a_repeater_takes_its_input_at_its_facing(self):
        """``a_repeater_takes_its_input_at_its_facing``, run: facing west it
        reads the dust west of it; facing east, the air east of it."""
        cells = floored({(-2, 0, 0): LEVER_ON,
                         (-1, 0, 0): dust(15, north="none", south="none"),
                         O: repeater("west")})
        self.assertEqual(diode_input(view_of(cells), O), 15)
        cells[O] = repeater("east")
        self.assertEqual(diode_input(view_of(cells), O), 0)

    def test_dust_at_the_input_gives_its_power_by_identity(self):
        """``DiodeBlock.getInputSignal``, asked of the game over a grid
        level as the probe's is (``tools/probe_redstone.py``; 26.3,
        2026-11-23), gave 3 from a dot of 3 -- which the repeater joins, so
        it points at it. The game then reads the dust's power by identity,
        which decides the input where its signal cannot be said: the dust's
        other sides wait on cells not read, its power does not."""
        cells = floored({(-1, 0, 0): dot(3), O: repeater("west")})
        view = view_of(cells)
        self.assertEqual(emission(view, (-1, 0, 0), "east"), 3)
        self.assertEqual(diode_input(view, O), 3)
        view = view_of(cells, elsewhere=None)
        given = emission(view, (-1, 0, 0), "east")
        self.assertEqual((given.low, given.high), (0, 3))
        self.assertEqual(diode_input(view, O), 3)
        # A block's 15 is not topped up by the dust read.
        cells[(-1, 0, 0)] = BLOCK
        self.assertEqual(diode_input(view_of(cells), O), 15)

    def test_a_powered_diode_beside_locks_a_repeater(self):
        """``a_powered_diode_beside_locks_a_repeater``, run, and its twin:
        powered dust beside does not."""
        cells = floored({O: repeater("north"), (1, 0, 0): repeater("east", powered=True)})
        view = view_of(cells)
        self.assertEqual(alternate(view, O), 15)
        self.assertIs(locked(view, O), True)
        cells[(1, 0, 0)] = dust(15)
        view = view_of(cells)
        self.assertEqual(alternate(view, O), 0)
        self.assertIs(locked(view, O), False)
        # A diode beside that faces away gives it nothing.
        cells[(1, 0, 0)] = repeater("west", powered=True)
        self.assertIs(locked(view_of(cells), O), False)

    def test_the_side_inputs_are_read_clockwise_first(self):
        cells = floored({O: repeater("north")})
        spy = _Spy(view_of(cells))
        self.assertEqual(alternate(spy, O), 0)
        self.assertEqual(spy.asked[1:], [(1, 0, 0), (-1, 0, 0)])

    def test_a_diode_ahead_facing_on_takes_priority(self):
        """``shouldPrioritize``: the diode a repeater gives into is first
        where it does not face back at it -- a chain, not a pair facing
        each other."""
        cells = floored({O: repeater("west"), (1, 0, 0): repeater("west")})
        self.assertIs(prioritized(view_of(cells), O), True)
        cells[(1, 0, 0)] = repeater("east")
        self.assertIs(prioritized(view_of(cells), O), False)
        cells[(1, 0, 0)] = STONE
        self.assertIs(prioritized(view_of(cells), O), False)
        cells[(1, 0, 0)] = "minecraft:comparator[facing=north,mode=compare,powered=false]"
        self.assertIs(prioritized(view_of(cells), O), True)

    def test_a_torch_reads_the_block_it_stands_or_hangs_on(self):
        """``a_torch_on_a_strongly_powered_block_goes_dark``, run, and its
        twin on glass; a wall torch reads the block behind it alone."""
        cells = floored({O: STONE, (0, 1, 0): TORCH,
                         (1, 0, 0): "minecraft:lever[face=wall,facing=east,powered=true]"})
        self.assertIs(torch_fed(view_of(cells), (0, 1, 0)), True)
        cells[O] = GLASS
        self.assertIs(torch_fed(view_of(cells), (0, 1, 0)), False)
        # A wall torch facing east hangs on the block west of it.
        cells = floored({O: STONE, (1, 0, 0): WALL_TORCH_EAST,
                         (0, 1, 0): "minecraft:lever[face=floor,facing=north,powered=true]"})
        self.assertIs(torch_fed(view_of(cells), (1, 0, 0)), True)
        cells = floored({O: STONE, (1, 0, 0): WALL_TORCH_EAST,
                         (1, 1, 0): STONE,
                         (1, 2, 0): "minecraft:lever[face=floor,facing=north,powered=true]"})
        self.assertIs(torch_fed(view_of(cells), (1, 0, 0)), False)

    def test_what_each_family_stands_on(self):
        """The footing hand cases, run, each with its twin."""
        cases = (
            ("dust_stands_on_a_hopper", dust(0), "minecraft:hopper[enabled=true,facing=down]",
             "minecraft:smooth_stone_slab[type=bottom,waterlogged=false]"),
            ("a_repeater_stands_on_glass", repeater("north"), GLASS,
             "minecraft:smooth_stone_slab[type=bottom,waterlogged=false]"),
            ("a_torch_does_not_stand_on_a_hopper", TORCH,
             "minecraft:oak_slab[type=top,waterlogged=false]",
             "minecraft:hopper[enabled=true,facing=down]"),
        )
        for name, block, holds, fails in cases:
            with self.subTest(case=name):
                self.assertIs(survives(view_of({O: block, (0, -1, 0): holds}), O), True)
                self.assertIs(survives(view_of({O: block, (0, -1, 0): fails}), O), False)
        lever = "minecraft:lever[face=wall,facing=east,powered=false]"
        self.assertIs(survives(view_of({(1, 0, 0): lever}), (1, 0, 0)), False)
        self.assertIs(survives(view_of({(1, 0, 0): lever, O: STONE}), (1, 0, 0)), True)
        self.assertIs(survives(view_of({O: LAMP}), O), True)

    def test_a_support_not_read_is_unknown_naming_it(self):
        view = view_of({O: dust(0)}, elsewhere=None)
        answer = survives(view, O)
        self.assertEqual((answer.low, answer.high, answer.cells), (0, 1, ((0, -1, 0),)))
        self.assertEqual(answer.reason, view.why((0, -1, 0)))


class UpdateTests(unittest.TestCase):
    """One round of updates: the game's answers on the probe's grid level
    (``tools/probe_redstone.py``), the hand cases, and what ``after``
    means."""

    def test_the_grid_levels_answers(self):
        """The grid level's answers, row by row: ``(cells, cell, shape
        sides, neighbor)``."""
        cross = "minecraft:redstone_wire[east=side,north=none,power=0,south=none,west=side]"
        lever_off = "minecraft:lever[face=floor,facing=north,powered=false]"
        rows = (
            (floored({O: LAMP, (1, 0, 0): LEVER_ON}), O, (),
             ("set", BlockState.parse(LAMP_LIT))),
            (floored({O: LAMP_LIT, (1, 0, 0): LEVER_ON}), O, (), ()),
            (floored({O: LAMP_LIT, (1, 0, 0): lever_off}), O, (), ("tick", 4, "NORMAL")),
            (floored({O: TORCH}), O, (), ()),
            (floored({O: STONE, (0, 1, 0): TORCH,
                      (1, 0, 0): "minecraft:lever[face=wall,facing=east,powered=true]"}),
             (0, 1, 0), (), ("tick", 2, "NORMAL")),
            ({(0, -1, 0): STONE, O: dot(5)}, O, (), ("set", BlockState.parse(dot(0)))),
            ({(0, -1, 0): STONE, O: dot(0)}, O, (), ()),
            (floored({O: dot(0), (1, 0, 0): LEVER_ON}), O,
             (("up", cross), ("east", cross)), ("set", BlockState.parse(dot(15)))),
            (floored({O: repeater("north", delay=3), (0, 0, -1): LEVER_ON}), O, (),
             ("tick", 6, "HIGH")),
            ({O: dot(0)}, O, (("down", None),), ("remove",)),
        )
        for index, (cells, cell, shape, neighbor) in enumerate(rows):
            with self.subTest(row=index):
                found = next_update(view_of(cells), cell)
                self.assertIsInstance(found, Update)
                self.assertEqual(found.shape, tuple(
                    (side, None if text is None else BlockState.parse(text))
                    for side, text in shape))
                self.assertEqual(found.neighbor, neighbor)
                self.assertEqual(found.at_rest, not shape and not neighbor)

    def test_at_rest_is_that_nothing_changes(self):
        """``Update.at_rest``, this library's own definition, held on records
        made by hand: no shape update changes the cell, and the neighbor
        update does nothing, or schedules one lone tick whose run leaves
        the state and the block entity as they are -- what the harness's
        wake counts at rest, a comparator in subtract mode keeping a
        ``powered`` nobody reads among them. A further action beside the
        tick, a state the tick moves or a block entity it changes is not
        at rest, whatever else holds."""
        stored = BlockState.parse(comparator("north", mode="subtract", powered=True))
        other = BlockState.parse(comparator("north", mode="subtract"))
        tick = ("tick", 2, "NORMAL")
        rows = (
            (Update(O, stored, (), (), stored), True),
            (Update(O, stored, (), tick, stored), True),
            (Update(O, stored, (("down", None),), (), stored), False),
            (Update(O, stored, (), ("set", other), other), False),
            (Update(O, stored, (), tick, other), False),
            (Update(O, stored, (), tick, stored, (("set", other),)), False),
            (Update(O, stored, (), tick, stored, (), (("OutputSignal", 3),)), False),
        )
        for update, at_rest in rows:
            with self.subTest(update=update):
                self.assertIs(update.at_rest, at_rest)

    def test_a_repeater_ticks_by_its_delay_with_the_games_priority(self):
        """``checkTickOnNeighbor``: two game ticks a delay, ``HIGH`` turning
        on, ``VERY_HIGH`` turning off, ``EXTREMELY_HIGH`` ahead of a chain."""
        for delay in (1, 2, 3, 4):
            cells = floored({(-1, 0, 0): LEVER_ON, O: repeater("west", delay=delay)})
            self.assertEqual(next_update(view_of(cells), O).neighbor,
                             ("tick", 2 * delay, "HIGH"))
        cells = floored({O: repeater("west", powered=True)})
        self.assertEqual(next_update(view_of(cells), O).neighbor, ("tick", 2, "VERY_HIGH"))
        cells[(1, 0, 0)] = repeater("west")
        self.assertEqual(next_update(view_of(cells), O).neighbor,
                         ("tick", 2, "EXTREMELY_HIGH"))

    def test_a_locked_repeater_holds_either_way(self):
        """``a_locked_repeater_holds_either_way``: locked, nothing it reads
        moves it, powered with nothing at its input or unpowered with a
        powered lever there."""
        side = repeater("east", powered=True)
        cells = floored({O: repeater("north", locked=True, powered=True), (1, 0, 0): side})
        found = next_update(view_of(cells), O)
        self.assertEqual((found.shape, found.neighbor), ((), ()))
        cells.update({O: repeater("north", locked=True), (0, 0, -1): LEVER_ON})
        found = next_update(view_of(cells), O)
        self.assertEqual((found.shape, found.neighbor), ((), ()))
        self.assertTrue(found.at_rest)

    def test_a_repeaters_lock_moves_at_every_shape_update_off_its_axis(self):
        """``RepeaterBlock.updateShape``: from below (where it stands), from
        above and from the two sides off its axis it takes the lock the
        world gives it; along its axis nothing."""
        cells = floored({O: repeater("north"), (1, 0, 0): repeater("east", powered=True)})
        found = next_update(view_of(cells), O)
        self.assertEqual([side for side, _ in found.shape], ["down", "up", "west", "east"])
        self.assertEqual({str(result) for _, result in found.shape},
                         {"minecraft:repeater[delay=1,facing=north,locked=true,powered=false]"})
        self.assertEqual(found.after, found.shape[0][1])

    def test_dust_that_cannot_stand_breaks_and_a_hopper_holds_it(self):
        """``dust_stands_on_a_hopper``, run, and its twin on a bottom slab."""
        found = next_update(view_of({O: dot(0), (0, -1, 0):
                                     "minecraft:hopper[enabled=true,facing=down]"}), O)
        self.assertTrue(found.at_rest)
        found = next_update(view_of({O: dot(0), (0, -1, 0):
                                     "minecraft:smooth_stone_slab[type=bottom,waterlogged=false]"}), O)
        self.assertEqual((found.shape, found.neighbor, found.after),
                         ((("down", None),), ("remove",), None))

    def test_a_torch_and_a_lever_break_from_the_side_they_hold_by(self):
        """``a_torch_does_not_stand_on_a_hopper``, ``a_lever_without_its_
        wall_breaks`` and their twins: no neighbor update asks a torch's
        footing, and a lever has no neighbor rule at all."""
        found = next_update(view_of({O: TORCH, (0, -1, 0):
                                     "minecraft:hopper[enabled=true,facing=down]"}), O)
        self.assertEqual((found.shape, found.neighbor, found.after),
                         ((("down", None),), (), None))
        found = next_update(view_of({O: TORCH, (0, -1, 0):
                                     "minecraft:oak_slab[type=top,waterlogged=false]"}), O)
        self.assertTrue(found.at_rest)
        lever = "minecraft:lever[face=wall,facing=east,powered=true]"
        found = next_update(view_of({(1, 0, 0): lever}), (1, 0, 0))
        self.assertEqual((found.shape, found.neighbor), ((("west", None),), ()))
        self.assertTrue(next_update(view_of({(1, 0, 0): lever, O: STONE}), (1, 0, 0)).at_rest)
        found = next_update(view_of({(1, 0, 0): WALL_TORCH_EAST}), (1, 0, 0))
        self.assertEqual(found.shape, (("west", None),))

    def test_a_torch_whose_dust_returns_to_its_block_never_rests(self):
        """The hand case: lit, the dust it feeds powers its block, so it
        goes dark; dark, nothing powers its block, so it lights."""
        loop = {(2, 0, 0): 15, (2, 0, 1): 14, (2, 0, 2): 13, (1, 0, 2): 12,
                (0, 0, 2): 11}
        for lit, powers in ((True, None), (False, 0)):
            cells = {(x, -1, z): STONE for x in range(3) for z in range(3)}
            cells.update({O: STONE, (1, 0, 0): f"minecraft:redstone_wall_torch"
                          f"[facing=east,lit={_text(lit)}]"})
            for cell, power in loop.items():
                cells[cell] = dust(power if powers is None else powers)
            cells[(0, 0, 1)] = dust(10 if powers is None else powers,
                                    east="none", west="none")
            with self.subTest(lit=lit):
                self.assertEqual(next_update(view_of(cells), (1, 0, 0)).neighbor,
                                 ("tick", 2, "NORMAL"))

    def test_the_dust_answers_each_side_as_the_game_does(self):
        """``updateShape`` from a side keeps the stored state but for that
        side where the side is joined as it was (never on a cross), and
        reconnects the whole dust otherwise."""
        # A line north-south with dust joining it from the east: the east
        # side is newly joined, so the game reconnects; from the west,
        # joined neither way before or after, it keeps the line.
        cells = floored({O: dust(0, east="none", west="none"), (1, 0, 0): dust(0),
                         (0, 0, -1): dust(0), (0, 0, 1): dust(0)})
        found = next_update(view_of(cells), O)
        tee = BlockState.parse(dust(0, west="none"))
        self.assertEqual(found.shape, (("up", tee), ("east", tee)))
        self.assertEqual(found.after, tee)
        # A stored cross with one join: every horizontal update reconnects.
        cells = floored({O: dust(0), (1, 0, 0): dust(0)})
        found = next_update(view_of(cells), O)
        line = BlockState.parse(dust(0, north="none", south="none"))
        self.assertEqual(found.shape, tuple((side, line) for side in
                                            ("up", "north", "south", "west", "east")))
        # Where the stored side is joined another way, the side alone moves.
        cells = floored({O: dust(0, north="none", south="none", east="up"),
                         (1, 0, 0): dust(0), (-1, 0, 0): dust(0)})
        found = next_update(view_of(cells), O)
        joined = BlockState.parse(dust(0, north="none", south="none"))
        self.assertEqual(found.shape, (("up", joined), ("east", joined)))

    def test_after_is_where_the_cell_comes_to_rest(self):
        """Over drawn neighborhoods of the five phase 1 families, which
        ``_CENTERS`` draws (the probe's ``PHASE1_FAMILIES``; the four the
        model gained since are held so by ``ComparatorTests``,
        ``HopperTests`` and ``DispenserTests``): a cell is at rest exactly
        when its ``after`` is what it stores, and laid at its ``after`` it
        is at rest -- its own play properties feed none of its inputs."""
        rng = random.Random(0x1D4)
        seen = dict.fromkeys(_probe().PHASE1_FAMILIES.values(), 0)
        unrested = 0
        for _ in range(300):
            cells = _network(rng)
            cell = (rng.randrange(9), rng.randrange(2), rng.randrange(3))
            cells[cell] = rng.choice(_CENTERS)(rng)
            view = view_of(cells)
            found = next_update(view, cell)
            if not isinstance(found, Update):
                self.fail(f"{found}: every cell here can be read")
            seen[_family(found.stored)] += 1
            with self.subTest(cells=cells, cell=cell):
                self.assertEqual(found.at_rest, found.after == found.stored)
                if found.after is not None:
                    again = next_update(view.with_cells({cell: found.after}), cell)
                    self.assertTrue(again.at_rest, again)
            unrested += not found.at_rest
        self.assertTrue(all(seen.values()), seen)
        self.assertGreater(unrested, 50)

    def test_any_other_block_is_not_judged_and_says_why(self):
        """Stone and a stone button are no block a rule here judges; the
        comparator and the hopper beside them are, and stand at rest."""
        cells = floored({O: STONE, (1, 0, 0): comparator("north"),
                         (2, 0, 0): HOPPER, (3, 0, 0): BUTTON})
        view = view_of(cells)
        reasons = {
            O: "no rule here says what an update does to a stone",
            (3, 0, 0): "no rest rule for a stone button before phase 4",
        }
        for cell, words in reasons.items():
            found = next_update(view, cell)
            self.assertIsInstance(found, Unjudged)
            self.assertEqual((found.cell, found.block), (cell, view.state(cell)))
            self.assertIn(words, found.reason)
        self.assertIn("only to dust, a repeater, a redstone torch, a lamp, a lever, "
                      "a comparator, a hopper, a dispenser, a dropper, a chest, a "
                      "barrel, a furnace, a smoker, a blast furnace, a piston, a "
                      "piston arm, a moving piston, an observer, a daylight "
                      "detector, a trapdoor, a lectern, a waxed copper bulb, a "
                      "TNT, a note block, a powered or an activator rail or a rail",
                      next_update(view, O).reason)
        for cell in ((1, 0, 0), (2, 0, 0)):
            found = next_update(view, cell)
            self.assertIsInstance(found, Update)
            self.assertTrue(found.at_rest)
        view = view_of({}, elsewhere=None)
        found = next_update(view, O)
        self.assertEqual(found, Unjudged(O, None, view.why(O)))
        self.assertEqual(str(found), f"{O}: not judged: {view.why(O)}")


class RestReportTests(unittest.TestCase):
    """What ``rest_state`` says, and how it says it (D7: what it read and
    what it did not judge, never that anything is right)."""

    def scene(self):
        """A floor lever with a lamp and a dust stored dark beside it, the
        dust beyond (at rest: it reads the near dust's stored 0), a torch
        on a block a wall lever powers, a comparator reading air and a
        hopper nothing powers (both at rest), a stone button, which no
        rule here judges, stone and air."""
        return floored({
            O: LEVER_ON, (1, 0, 0): dust(0, north="none", south="none"),
            (2, 0, 0): dust(0, north="none", south="none"), (-1, 0, 0): LAMP,
            (0, 0, 2): STONE, (0, 1, 2): TORCH,
            (0, 0, 3): "minecraft:lever[face=wall,facing=south,powered=true]",
            (4, 0, 0): "minecraft:comparator[facing=north,mode=compare,powered=false]",
            (5, 0, 0): BUTTON,
            (6, 0, 0): "minecraft:hopper[enabled=true,facing=down]",
            (7, 0, 0): AIR,
        })

    def test_every_fault_says_what_would_change_and_how(self):
        report = rest_state(view_of(self.scene()))
        found = {fault.cell: fault for fault in report.faults}
        self.assertEqual(sorted(found), [(-1, 0, 0), (0, 1, 2), (1, 0, 0)])
        lamp, torch, near = found[(-1, 0, 0)], found[(0, 1, 2)], found[(1, 0, 0)]
        self.assertTrue(all(isinstance(each, RestFault) for each in report.faults))
        self.assertEqual((lamp.kind, lamp.props, lamp.by, lamp.delay),
                         ("stale", ("lit",), "neighbor", 0))
        self.assertEqual(lamp.reason, "would light at its next neighbor update")
        self.assertEqual(lamp.derived, BlockState.parse(LAMP_LIT))
        self.assertEqual((torch.kind, torch.props, torch.by, torch.delay),
                         ("stale", ("lit",), "neighbor", 2))
        self.assertEqual(torch.reason, "would go dark 2 ticks after its next "
                         "neighbor update: the block it stands on is powered")
        self.assertEqual((near.props, near.by, near.delay), (("power",), "neighbor", 0))
        self.assertEqual(near.reason, "would become power 15 at its next "
                         "neighbor update (it is 0)")
        self.assertEqual(near.derived, BlockState.parse(
            dust(15, north="none", south="none")))
        self.assertEqual(str(lamp), "(-1, 0, 0) minecraft:redstone_lamp[lit=false]: "
                         "would light at its next neighbor update")
        # A break, and a lock and a power together, in the same words.
        report = rest_state(view_of({O: dot(0)}))
        self.assertEqual(report.faults[0][:6], (O, BlockState.parse(dot(0)), "breaks",
                                                (), None, "shape:down"))
        self.assertEqual(report.faults[0].reason, "would break at a shape update "
                         "from down: dust needs a sturdy top or a hopper there")
        cells = floored({O: repeater("north"), (1, 0, 0): repeater("east", powered=True),
                         (0, 0, -1): LEVER_ON})
        fault = rest_state(view_of(cells), [O]).faults[0]
        self.assertEqual((fault.props, fault.by), (("locked",), "shape:down"))
        self.assertEqual(fault.reason, "would lock at a shape update from down: a "
                         "powered diode beside it")
        cells[(1, 0, 0)] = STONE
        fault = rest_state(view_of(cells), [O]).faults[0]
        self.assertEqual((fault.props, fault.by, fault.delay), (("powered",), "neighbor", 2))
        self.assertEqual(fault.reason, "would turn on 2 ticks after its next neighbor "
                         "update: its input is 15")

    def test_what_is_read_and_what_is_not_judged(self):
        cells = self.scene()
        report = rest_state(view_of(cells))
        self.assertEqual(report.read, len(cells))
        self.assertEqual(report.judged, 8)
        self.assertEqual([each.cell for each in report.unjudged], [(5, 0, 0)])
        self.assertEqual([each.reason for each in report.unjudged], [
            "no rest rule for a stone button before phase 4"])
        # Stone and air are read, and nothing else.
        report = rest_state(view_of(cells), [(0, 0, 2), (7, 0, 0), (0, -1, 0)])
        self.assertEqual((report.read, report.judged, report.faults,
                          report.intended, report.unjudged), (3, 0, (), (), ()))

    def test_each_block_not_judged_is_named_with_the_phase_that_judges_it(self):
        """The phase each rest rule comes in is ``redstone._RULE_PHASES``',
        which phase 3 emptied: every block no rule here judges names phase
        4 -- a button, a composter, a double or a waterlogged chest, a
        trapped chest, a lit furnace among them -- and no message names
        phase 3. The piston and the sticky piston, the comparator, the
        dropper and a single dry chest are judged, and sit at rest here. A
        block a comparator reads (``Mechanics.analog``: a composter, a
        chest, a cake) is named though it gives no signal and reads none;
        and a cell not judged is printed with the block it holds."""
        composter = "minecraft:composter[level=3]"
        cells = floored({
            O: "minecraft:piston[extended=false,facing=up]",
            (1, 0, 0): "minecraft:sticky_piston[extended=false,facing=north]",
            (2, 0, 0): composter,
            (16, 0, 0): BUTTON,
            (3, 0, 0): CHEST,
            (4, 0, 0): comparator("north"),
            (5, 0, 0): "minecraft:dropper[facing=up,triggered=false]",
            (6, 0, 0): STONE,
            (8, 0, 0): "minecraft:chest[facing=north,type=left,waterlogged=false]",
            (10, 0, 0): "minecraft:chest[facing=north,type=single,waterlogged=true]",
            (12, 0, 0): "minecraft:trapped_chest[facing=north,type=single,"
                        "waterlogged=false]",
            (14, 0, 0): "minecraft:furnace[facing=north,lit=true]",
        })
        report = rest_state(view_of(cells), sorted(c for c in cells if c[1] == 0))
        self.assertEqual([(each.cell, each.reason) for each in report.unjudged], [
            ((2, 0, 0), "no rest rule for a composter before phase 4"),
            ((8, 0, 0), "no rest rule for a double chest before phase 4"),
            ((10, 0, 0), "no rest rule for a waterlogged chest before phase 4"),
            ((12, 0, 0), "no rest rule for a trapped chest before phase 4"),
            ((14, 0, 0), "what its block entity's ticker burns is not followed "
                         "before phase 4"),
            ((16, 0, 0), "no rest rule for a stone button before phase 4")])
        self.assertEqual((report.read, report.judged, report.faults, report.jammed),
                         (12, 5, (), ()))
        self.assertEqual(str(report.unjudged[0]), f"(2, 0, 0) {composter}: not "
                         f"judged: no rest rule for a composter before phase 4")
        self.assertNotIn("phase 3", report.text())
        self.assertEqual(redstone._RULE_PHASES, ())
        for name in ("minecraft:composter", "minecraft:chest", "minecraft:cake"):
            with self.subTest(block=name):
                self.assertFalse(mechanics(name, {}).source)
                self.assertIsNone(family_of(name))
                self.assertTrue(mechanics(name, {}).analog)
                self.assertIs(considered(name), True)
        self.assertIs(considered(STONE), False)
        self.assertIs(considered("minecraft:piston"), True)

    def test_one_block_is_named_with_one_phase_in_every_message(self):
        """A block whose signal reads the world is named by a cell that
        reads its signal as well as by its own cell, and each names the
        phase that brings its rules (``redstone._RULE_PHASES``): the
        trapped chest's, the jukebox's and the test block's in phase 4. So
        a rest report or a reach report with a lamp beside one names one
        phase for it. Every state of each is asked toward every side, weak
        and strong; the blocks are the fixture's ``world_signal`` less dust
        and the comparator, whose one signal that reads the world is its
        block entity's (``ComparatorTests``) -- judged in every state, it
        gives a number toward every side and no message names a phase for
        it -- so a game that adds one fails here by name."""
        phases = {"minecraft:jukebox": "4", "minecraft:test_block": "4",
                  "minecraft:trapped_chest": "4"}
        self.assertEqual(sorted(machine_facts().world_signal
                                - {WIRE, "minecraft:comparator"}),
                         sorted(phases))
        for props in _states_of("minecraft:comparator"):
            state = BlockState("minecraft:comparator", props)
            view = view_of({O: state})
            with self.subTest(state=str(state)):
                self.assertIsInstance(next_update(view, O), Update)
                for toward in SIDES:
                    self.assertIs(type(emission(view, O, toward)), int)
                    self.assertIs(type(strong(view, O, toward)), int)
        for name, phase in sorted(phases.items()):
            beside = []
            for props in _states_of(name):
                state = BlockState(name, props)
                view = view_of({O: state})
                reasons = [next_update(view, O).reason]
                for toward in SIDES:
                    for answer in (emission(view, O, toward),
                                   strong(view, O, toward)):
                        if isinstance(answer, Unknown):
                            reasons.append(answer.reason)
                            if toward in HORIZONTAL:
                                beside.append((state, toward))
                with self.subTest(state=str(state)):
                    self.assertEqual([_phases(reason) for reason in reasons],
                                     [{phase}] * len(reasons))
            self.assertTrue(beside, f"no state of {name} gives a signal that "
                            f"reads the world toward a side")
            # A lamp on the side the block gives toward, and a lever past it.
            state, toward = beside[0]
            dx, _dy, dz = STEP[toward]
            lamp, lever = (dx, 0, dz), (2 * dx, 0, 2 * dz)
            cells = floored({O: state, lamp: LAMP})
            report = rest_state(view_of(cells), [O, lamp])
            with self.subTest(block=name, report="rest"):
                self.assertEqual([each.cell for each in report.unjudged],
                                 sorted([O, lamp]))
                self.assertEqual(_phases(report.text()), {phase})
            cells = floored({**cells, lever: LEVER_OFF})
            found = unreached(view_of(cells), [("lamp", [lever], [lamp])],
                              cells=[O, lamp, lever])
            with self.subTest(block=name, report="reach"):
                self.assertEqual([(each.kind, each.cell) for each in found],
                                 [("unjudged", lamp)])
                self.assertEqual(_phases(str(found[0])), {phase})

    def test_no_message_over_the_hand_cases_says_a_word_only_a_verdict_may_say(self):
        """D7 over the probe's hand cases: each case's rest
        report, its repr, every line it lists, and every answer the model
        gives to the case's questions."""
        texts = []
        for made in _probe().hand_cases() + _probe().hand_item_cases():
            view = _view(made)
            report = rest_state(view)
            texts += [report.text(), repr(report)]
            texts += [str(each) for each in report.faults + report.unjudged]
            texts += redstone_cases.answers(view, made.asks, made.center)
        self.assertGreater(len(texts), 200)
        for text in texts:
            self.assertEqual(barred_words(text), [], text)

    def test_no_message_over_the_committed_sample_says_a_word_only_a_verdict_may_say(self):
        """D7 over the committed sample: each hand case as the game was
        asked it -- its rest report, the repr, every line the report lists
        and every answer the model gives its questions -- the report on
        each update case's center, which holds every kind of change the
        sweep found for every family it draws (the five phase 1 families,
        the probe's ``PHASE1_FAMILIES``), and each settle twin's, which
        names its lamp."""
        texts, reasons = [], set()
        for case in _sweep("hand"):
            view = _view(case)
            report = rest_state(view)
            texts += [report.text(), repr(report)]
            texts += [str(each) for each in report.faults + report.unjudged]
            texts += redstone_cases.answers(view, case.asks, case.center)
        for case in _sweep("update"):
            report = rest_state(_view(case), [case.center])
            texts += [report.text(), repr(report)]
            texts += [str(each) for each in report.faults + report.unjudged]
            reasons.update((fault.kind, fault.by.split(":")[0], _family(fault.block))
                           for fault in report.faults)
        for case in _sweep("settle"):
            if case.kind == "twin":
                texts.append(rest_state(_view(case)).text())
        # What the reports say is no handful of lines: every family the
        # update sweep draws changes at an update center, and both kinds of
        # change are there, a block that would break and one that would go
        # stale, by a shape update and by a neighbor update.
        self.assertEqual(sorted({family for _kind, _by, family in reasons}),
                         sorted(_probe().PHASE1_FAMILIES.values()))
        self.assertEqual(sorted({kind for kind, _by, _block in reasons}),
                         ["breaks", "stale"])
        self.assertEqual(sorted({by for _kind, by, _block in reasons}),
                         ["neighbor", "shape"])
        for text in texts:
            self.assertEqual(barred_words(text), [], text)

    def test_a_cell_declared_not_at_rest_is_listed_apart(self):
        cells = self.scene()
        report = rest_state(view_of(cells), intended=[(-1, 0, 0), (9, 9, 9)])
        self.assertEqual([each.cell for each in report.intended], [(-1, 0, 0)])
        self.assertNotIn((-1, 0, 0), [each.cell for each in report.faults])
        self.assertEqual(len(report.faults), 2)

    def test_a_cell_not_read_is_named_and_not_counted_as_read(self):
        view = view_of({O: LAMP}, elsewhere=None)
        report = rest_state(view, [O, (5, 5, 5)])
        self.assertEqual(report.read, 1)
        self.assertEqual([each.cell for each in report.unjudged], [O, (5, 5, 5)])
        self.assertEqual(report.unjudged[1], Unjudged((5, 5, 5), None, view.why((5, 5, 5))))
        self.assertIn("1 more could not be read", report.text())

    def test_the_text_says_what_it_read_and_ends_with_the_sentence(self):
        text = rest_state(view_of(self.scene())).text().splitlines()
        self.assertEqual(text[0], "read 21 cells: 2 dust, 1 torch, 1 lamp, 2 levers, "
                         "1 comparator, 1 hopper; 13 others")
        self.assertEqual(text[1], "1 hopper moves items on its own; what it "
                         "moves is not judged.")
        self.assertEqual(text[2], "3 would change:")
        self.assertIn("0 declared not at rest", text)
        self.assertIn("1 not judged:", text)
        self.assertEqual(text[-1], "This says it sits as written. Nothing here has run it.")
        quiet = rest_state(view_of({O: STONE})).text().splitlines()
        self.assertEqual(quiet, ["read 1 cell: no dust, repeater, redstone torch, "
                                 "lamp, lever, comparator, hopper, dispenser, "
                                 "dropper, chest, barrel, furnace, smoker or blast "
                                 "furnace; 1 other", "0 would change",
                                 "0 declared not at rest", "0 not judged",
                                 "This says it sits as written. Nothing here has run it."])
        # Two hoppers, and every kind a rule here judges counted by its own
        # word, the containers' among them.
        cells = floored({O: HOPPER, (2, 0, 0): HOPPER, (4, 0, 0): CHEST,
                         (6, 0, 0): "minecraft:barrel[facing=up,open=false]",
                         (8, 0, 0): "minecraft:blast_furnace[facing=north,lit=false]",
                         (10, 0, 0): "minecraft:dropper[facing=up,triggered=false]"})
        text = rest_state(view_of(cells)).text().splitlines()
        self.assertEqual(text[:2], [
            "read 12 cells: 2 hoppers, 1 dropper, 1 chest, 1 barrel, 1 blast "
            "furnace; 6 others",
            "2 hoppers move items on their own; what they move is not "
            "judged."])

    def test_the_repr_is_counts_alone(self):
        report = rest_state(view_of(self.scene()))
        self.assertIsInstance(report, RestReport)
        self.assertEqual(repr(report), "<RestReport 8 judged, 3 would change, "
                         "1 not judged>")
        self.assertFalse(hasattr(report, "at_rest"))
        self.assertEqual(report, rest_state(view_of(self.scene())))

    def test_no_message_says_a_word_only_a_verdict_may_say(self):
        """D7, over every message a rest report makes here: the scan reads
        the strings of ``redstone.py`` too, and this reads what they make."""
        rng = random.Random(0xD7)
        texts = []
        for _ in range(60):
            cells = _network(rng)
            for cell in list(cells)[:4]:
                cells[cell] = rng.choice(_CENTERS)(rng)
            report = rest_state(view_of(cells))
            texts += [report.text(), repr(report)]
            texts += [str(each) for each in report.faults + report.unjudged]
        texts.append(rest_state(view_of(self.scene())).text())
        for text in texts:
            self.assertEqual(barred_words(text), [], text)

    def pistons(self):
        """A jammed piston (powered, obsidian before it), a headless one
        (powered, extended, air before it), an arm on a retracted piston, a
        moving piston with no block entity, and a piston at rest."""
        return {
            O: piston_of(), (-1, 0, 0): BLOCK, (1, 0, 0): OBSIDIAN,
            (0, 0, 3): piston_of(extended=True), (-1, 0, 3): BLOCK,
            (0, 0, 6): piston_of(), (1, 0, 6): arm_of(),
            (0, 0, 9): MOVING_EAST,
            (0, 0, 12): piston_of(),
        }

    def test_a_jammed_piston_is_listed_and_printed(self):
        cells = self.pistons()
        report = rest_state(view_of(cells))
        jam = Jammed(O, BlockState.parse(piston_of()), (1, 0, 0),
                     "is powered and stays retracted: the piston at (0, 0, 0) cannot "
                     "push minecraft:obsidian at (1, 0, 0): it is IMMOVEABLE")
        self.assertEqual(report.jammed, (jam,))
        self.assertEqual(str(jam), f"(0, 0, 0) {BlockState.parse(piston_of())}: "
                         f"{jam.reason}")
        self.assertEqual([(each.cell, each.kind) for each in report.faults],
                         [((0, 0, 3), "headless"), ((0, 0, 9), "moving"),
                          ((1, 0, 6), "breaks")])
        self.assertEqual([each.cell for each in report.unjudged],
                         [(-1, 0, 0), (-1, 0, 3)])  # the two blocks of redstone
        text = report.text().splitlines()
        self.assertEqual(text[0], "read 9 cells: 4 pistons, 1 piston arm, 1 moving "
                         "piston; 3 others")
        at = text.index("0 declared not at rest")
        self.assertEqual(text[at + 1:at + 3], ["1 jammed:", f"  {jam}"])
        self.assertEqual(text[at + 3], "2 not judged:")
        self.assertEqual(repr(report), "<RestReport 6 judged, 3 would change, 1 jammed, "
                         "2 not judged>")
        headless = report.faults[0]
        self.assertEqual((headless.props, headless.derived, headless.by, headless.delay),
                         ((), BlockState.parse(piston_of(extended=True)), "", 0))
        self.assertEqual(headless.reason, "is extended with no arm before it: (1, 0, 3) "
                         "holds minecraft:air; no update gives it one, and what its "
                         "return leaves in that cell is the block's and the piston's "
                         "to decide")

    def test_a_report_with_no_jam_reads_as_it_did(self):
        """No ``jammed`` line, the repr as it was, and ``jammed`` empty."""
        report = rest_state(view_of(self.scene()))
        self.assertEqual(report.jammed, ())
        self.assertNotIn("jammed", report.text())
        self.assertNotIn("jammed", repr(report))

    def test_a_jam_on_an_intended_cell_stays_jammed(self):
        """It is at rest, whatever the caller declares; a headless piston
        declared not at rest is listed under ``intended``."""
        cells = self.pistons()
        report = rest_state(view_of(cells), intended=[O, (0, 0, 3)])
        self.assertEqual([each.cell for each in report.jammed], [O])
        self.assertEqual([(each.cell, each.kind) for each in report.intended],
                         [((0, 0, 3), "headless")])
        self.assertNotIn((0, 0, 3), [each.cell for each in report.faults])

    def test_equality_and_hash_hold_the_jams(self):
        cells = self.pistons()
        one, two = rest_state(view_of(cells)), rest_state(view_of(cells))
        self.assertEqual(one, two)
        self.assertEqual(hash(one), hash(two))
        freed = rest_state(view_of({**cells, (1, 0, 0): STONE}))
        self.assertEqual(freed.jammed, ())
        self.assertNotEqual(one, freed)
        self.assertEqual([each.cell for each in freed.faults][:1], [O])
        self.assertIn("jammed", RestReport.__slots__)
        bare_report = RestReport(1, 1, (), (), (), one._counts)
        self.assertEqual(bare_report.jammed, ())

    def test_no_message_of_the_pistons_says_a_word_only_a_verdict_may_say(self):
        report = rest_state(view_of(self.pistons()))
        texts = [report.text(), repr(report)]
        texts += [str(each) for each in report.faults + report.jammed]
        for text in texts:
            self.assertEqual(barred_words(text), [], text)


class PhaseWordTests(unittest.TestCase):
    """The phase a message names for a block no rule here judges
    (``redstone._phase_of``): phase 3 brought the piston's, so every such
    block names phase 4, which completes the model."""

    def test_every_block_analog_unruled_names_is_phase_4(self):
        for name in sorted(BLOCK_IDS):
            chain = classes_of(name)
            if set(chain) & set(redstone._ANALOG_UNRULED):
                with self.subTest(block=name):
                    self.assertEqual(redstone._phase_of(BlockState(name, {})), 4)
        self.assertEqual(set(redstone._ANALOG_UNRULED.values()), {4})

    def test_every_considered_block_outside_the_tables_is_phase_4(self):
        """Every block one of whose states a rest report must name, and
        that no table judges -- a button, a trapped chest; the observer and
        the daylight detector are judged now, by a table of their own, and
        the lectern, the waxed copper bulb and the TNT by one each."""
        tables = (set(FAMILIES) | set(CONTAINER_RESTS) | set(ARM_RESTS)
                  | set(SENSOR_RESTS) | set(LECTERN_RESTS) | set(BULB_RESTS)
                  | set(redstone.CHARGE_RESTS))
        named = []
        for name in sorted(BLOCK_IDS):
            chain = classes_of(name)
            if chain and chain[0] in tables:
                continue
            state = _considered_blocks().get(name)
            if state is None:
                continue
            named.append(name)
            with self.subTest(block=name):
                self.assertIs(considered(state), True)
                self.assertEqual(redstone._phase_of(state), 4)
                found = next_update(view_of({O: state}), O)
                self.assertIsInstance(found, Unjudged)
                self.assertNotIn("phase 3", found.reason)
        self.assertIn("minecraft:stone_button", named)
        self.assertNotIn("minecraft:observer", named)
        self.assertNotIn("minecraft:daylight_detector", named)
        self.assertNotIn("minecraft:piston", named)
        self.assertNotIn("minecraft:lectern", named)
        self.assertNotIn("minecraft:waxed_copper_bulb", named)
        self.assertNotIn("minecraft:tnt", named)
        self.assertGreater(len(named), 50)

    def test_the_memo_of_considered_blocks_is_what_considered_finds(self):
        """``_considered_blocks`` held to :func:`considered` walked over every
        state, uncached, for every sixteenth block and every one it names
        among them -- the memo's first state the walk's first."""
        memo = _considered_blocks()
        for name in sorted(BLOCK_IDS)[::16]:
            with self.subTest(block=name):
                walked = next((BlockState(name, props) for props in _states_of(name)
                               if considered(BlockState(name, props))), None)
                self.assertEqual(memo.get(name), walked)
        self.assertIn("minecraft:observer", memo)
        self.assertIn("minecraft:piston", memo)
        self.assertNotIn("minecraft:stone", memo)


class PowerViewTests(unittest.TestCase):
    """The number a power view prints for a cell (``power_level``), and
    the sides a block could give a signal toward."""

    def test_each_kind_of_block_shows_its_own_number(self):
        lever_wall = "minecraft:lever[face=wall,facing=east,powered=true]"
        cells = floored({
            O: dust(7, north="none", south="none"),       # stored 7
            (2, 0, 0): TORCH,                             # a source: 15
            (2, 0, 2): "minecraft:redstone_torch[lit=false]",
            (4, 0, 0): LAMP,                              # a reader
            (5, 0, 0): LEVER_ON,
            (7, 0, 0): STONE, (8, 0, 0): lever_wall,      # strongly powered
            (7, 0, 2): STONE, (8, 0, 2): LEVER_ON,        # weakly, which no one reads
            (10, 0, 0): GLASS,
            (12, 0, 0): "minecraft:comparator[facing=north,mode=compare,powered=true]",
            (14, 0, 0): "minecraft:cave_air",
        })
        view = view_of(cells)
        shown = {cell: power_level(view, cell) for cell in
                 (O, (2, 0, 0), (2, 0, 2), (4, 0, 0), (5, 0, 0), (7, 0, 0),
                  (7, 0, 2), (10, 0, 0), (16, 0, 0), (14, 0, 0))}
        self.assertEqual(shown[O], 7)
        self.assertEqual(shown[(2, 0, 0)], 15, "a lit torch is no unpowered block")
        self.assertEqual(shown[(2, 0, 2)], 0)
        self.assertEqual(shown[(4, 0, 0)], 15, "the lamp is lit by the lever beside it")
        self.assertEqual(shown[(5, 0, 0)], 15)
        self.assertEqual(shown[(7, 0, 0)], 15)
        self.assertEqual(shown[(7, 0, 2)], 0, "a conductor hands on no weak power")
        self.assertEqual(shown[(10, 0, 0)], 0)
        self.assertIsNone(shown[(16, 0, 0)])
        self.assertIsNone(shown[(14, 0, 0)], "every air of the game's is blank")
        # A powered comparator shows what its block entity stores, the
        # fresh one's 0 where none is stored; a hopper shows what reaches
        # it -- each a source and a reader, by the generated facts, with no
        # rule of this function's own.
        self.assertEqual(power_level(view, (12, 0, 0)), 0)
        view = view_of({**cells, (13, 0, 0): HOPPER},
                       block_entities={(12, 0, 0): output(6)})
        self.assertEqual(power_level(view, (12, 0, 0)), 6)
        self.assertEqual(power_level(view, (13, 0, 0)), 0)
        view = view_of({**cells, (13, 0, 0): HOPPER, (13, 0, 1): LEVER_ON})
        self.assertEqual(power_level(view, (13, 0, 0)), 15)

    def test_dust_shows_its_stored_power_or_where_it_is_going(self):
        cells = floored({O: dot(0), (1, 0, 0): LEVER_ON})
        view = view_of(cells)
        self.assertEqual(power_level(view, O), 0)
        self.assertEqual(power_level(view, O, derived=True), 15)

    def test_a_cell_not_read_is_unknown_saying_why(self):
        view = view_of({}, elsewhere=None)
        shown = power_level(view, O)
        self.assertEqual((shown.reason, shown.cells), (view.why(O), (O,)))
        self.assertIsInstance(output_sides(view, O), Unknown)

    def test_the_sides_a_block_could_give_toward(self):
        cases = (
            ("minecraft:redstone_torch[lit=false]",
             ("up", "north", "south", "west", "east"), ("up",)),
            (WALL_TORCH_EAST, ("down", "up", "north", "south", "east"), ("up",)),
            (repeater("west"), ("east",), ("east",)),
            ("minecraft:lever[face=wall,facing=east,powered=false]", SIDES, ("west",)),
            ("minecraft:lever[face=floor,facing=north,powered=false]", SIDES, ("down",)),
            ("minecraft:observer[facing=up,powered=false]", ("down",), ("down",)),
            ("minecraft:comparator[facing=north,mode=compare,powered=false]",
             ("south",), ("south",)),
            (BLOCK, SIDES, ()),
            (LAMP, (), ()), (STONE, (), ()), (AIR, (), ()),
        )
        for state, weak, strong_sides in cases:
            with self.subTest(state=state):
                view = view_of({O: state})
                self.assertEqual(output_sides(view, O), weak)
                self.assertEqual(output_sides(view, O, strong=True), strong_sides)

    def test_dust_gives_down_and_where_its_shape_points(self):
        self.assertEqual(output_sides(view_of(floored({O: dot(3)})), O), ("down",))
        self.assertEqual(output_sides(view_of(floored({O: dust(3)})), O),
                         ("down", "north", "south", "west", "east"))
        # A stored cross beside a repeater's input is a line through it.
        cells = floored({O: dust(0), (1, 0, 0): repeater("west")})
        self.assertEqual(output_sides(view_of(cells), O), ("down", "west", "east"))
        self.assertEqual(output_sides(view_of(cells), O, strong=True),
                         ("down", "west", "east"))

    def test_the_sides_hold_every_signal_a_block_gives(self):
        """Every side a state of the six (and of the sources the model
        reads by record) gives a signal toward is among its output sides,
        weak and strong."""
        names = FAMILY_IDS[1:] + ("minecraft:observer", "minecraft:stone_button",
                                  "minecraft:target", "minecraft:redstone_block")
        for name in names:
            for props in _states_of(name)[:200]:
                state = BlockState(name, props)
                view = view_of({O: state})
                for strong_ in (False, True):
                    sides = output_sides(view, O, strong=strong_)
                    giving = (strong if strong_ else emission)
                    for side in SIDES:
                        if giving(view, O, side) != 0:
                            with self.subTest(state=str(state), side=side, strong=strong_):
                                self.assertIn(side, sides)


class SettleTests(unittest.TestCase):
    """Where the five families come to rest, and where no rest can be
    named."""

    def test_one_circuit_settles_to_one_state_from_any_start(self):
        """An acyclic circuit has one fixed point: from every dust dark and
        every part off, from every part on, and from as written, one
        answer, with the lever thrown and without."""
        cells, lamps = _spine([("dust", 3), ("repeater", 2), ("dust", 2), ("inverter",),
                               ("dust", 4), ("climb", "stone"), ("dust", 1)])
        starts = [cells, _every_part(cells, on=False), _every_part(cells, on=True)]
        for forced in (None, {O: _worked_lever()}):
            answers = [settle(view_of(start), list(start), forced=forced).states
                       for start in starts]
            with self.subTest(forced=forced):
                self.assertEqual(answers[1], answers[0])
                self.assertEqual(answers[2], answers[0])
                self.assertFalse(any(isinstance(each, Unknown)
                                     for each in answers[0].values()))
        rest = settle(view_of(cells), list(cells))
        thrown = settle(view_of(cells), list(cells), forced={O: _worked_lever()})
        # The inverter lights the lamp at rest, and thrown puts it out.
        self.assertEqual(_lit(rest.states[lamps[-1]]), True)
        self.assertEqual(_lit(thrown.states[lamps[-1]]), False)
        self.assertEqual(thrown.states[O], _worked_lever())
        self.assertIn(O, thrown.changed)
        self.assertEqual((rest.loops, rest.outside, rest.unjudged), ((), (), ()))

    def test_a_torch_loop_is_unknown_naming_its_cells(self):
        """The hand case whose torch never rests: its loop, the torch and
        its five dust, is a clock, and no rest is named for it."""
        cells = _torch_loop()
        found = settle(view_of(cells), list(cells))
        self.assertIsInstance(found, Settled)
        loop = ((0, 0, 1), (0, 0, 2), (1, 0, 0), (1, 0, 2), (2, 0, 0), (2, 0, 1),
                (2, 0, 2))
        self.assertEqual(found.loops, (loop,))
        for cell in loop:
            self.assertIsInstance(found.states[cell], Unknown)
            self.assertEqual(found.states[cell].cells, loop)
            self.assertIn("a loop through (0, 0, 1)", found.states[cell].reason)
        self.assertEqual([each.cell for each in found.unjudged], list(loop))
        with self.assertRaises(Refused) as caught:
            rest_states(view_of(cells), list(cells))
        self.assertIn("no rest this model can name", str(caught.exception))
        self.assertEqual([each.cell for each in caught.exception.faults], list(loop))

    def test_a_latch_nothing_disturbs_keeps_its_states(self):
        """Two torches feeding each other through their blocks, at rest as
        written and out of the forcing's reach: a loop, holding still."""
        cells = _latch()
        found = settle(view_of(cells), list(cells))
        self.assertEqual(len(found.loops), 1)
        self.assertEqual(found.changed, ())
        self.assertEqual(found.rounds, 0)
        self.assertEqual(rest_states(view_of(cells), list(cells)),
                         {cell: BlockState.parse(state) for cell, state in
                          sorted(cells.items()) if _family(BlockState.parse(state))})

    def test_a_latch_a_thrown_lever_reaches_is_unknown_though_nothing_in_it_moves(self):
        """A wall lever on the block the latch's dust already powers: thrown,
        it moves no cell of the loop, since that block was powered before,
        but it reaches the loop, and where a latch settles once it is
        reached is a matter of timing, which this model does not follow."""
        lever = (4, 0, 0)
        cells = floored({**_latch(),
                         lever: "minecraft:lever[face=wall,facing=east,powered=false]"})
        thrown = worked(cells[lever])
        at_rest = settle(view_of(cells), list(cells))
        self.assertEqual((at_rest.changed, at_rest.rounds), ((), 0))
        found = settle(view_of(cells), list(cells), forced={lever: thrown})
        (loop,) = found.loops
        self.assertNotIn(lever, loop)
        for cell in loop:
            with self.subTest(cell=cell):
                self.assertIsInstance(found.states[cell], Unknown)
                self.assertIn("a clock or a latch", found.states[cell].reason)
        self.assertEqual(found.states[lever], thrown)
        self.assertEqual(found.changed, tuple(sorted({lever, *loop})))

    def test_a_loop_through_a_repeaters_lock_is_a_loop(self):
        """A repeater whose output locks a second from its side, the
        second's output running round in dust to the first's input: the
        lock is an edge of the loop as much as an input is."""
        cells = floored({O: repeater("west"), (1, 0, 0): repeater("north"),
                         (1, 0, 1): dust(0), (0, 0, 1): dust(0),
                         (-1, 0, 1): dust(0), (-1, 0, 0): dust(0)})
        view = view_of(cells)
        cells.update({cell: wire_sides(view, cell) for cell in
                      ((1, 0, 1), (0, 0, 1), (-1, 0, 1), (-1, 0, 0))})
        found = settle(view_of(cells), list(cells))
        self.assertEqual(found.loops, (((-1, 0, 0), (-1, 0, 1), O, (0, 0, 1),
                                        (1, 0, 0), (1, 0, 1)),))
        self.assertEqual((found.changed, found.unjudged), ((), ()))

    def test_a_repeater_locked_and_fed_at_once_is_unknown(self):
        """One lever feeds a repeater's input and the diode that locks it:
        which moves first is a matter of delays."""
        cells = _lock_race()
        found = settle(view_of(cells), list(cells), forced={O: _worked_lever()})
        repeater_cell = (3, 0, 0)
        self.assertIsInstance(found.states[repeater_cell], Unknown)
        self.assertIn("locks or unlocks as the circuit settles",
                      found.states[repeater_cell].reason)
        self.assertIsInstance(found.states[(4, 0, 0)], Unknown, "the lamp it feeds")
        at_rest = settle(view_of(cells), list(cells))
        self.assertFalse(any(isinstance(each, Unknown) for each in at_rest.states.values()))

    def test_a_lever_on_one_spine_leaves_the_other_alone(self):
        a, a_lamps = _spine([("dust", 2), ("repeater", 1), ("dust", 2)])
        b, b_lamps = _spine([("dust", 2), ("inverter",), ("dust", 2)], z=6)
        cells = {**a, **b}
        rest = settle(view_of(cells), list(cells))
        thrown = settle(view_of(cells), list(cells), forced={O: _worked_lever()})
        spine_b = [cell for cell in rest.states if cell[2] == 6]
        self.assertEqual({cell: thrown.states[cell] for cell in spine_b},
                         {cell: rest.states[cell] for cell in spine_b})
        self.assertEqual(thrown.outside, ())
        self.assertNotEqual(thrown.states[a_lamps[-1]], rest.states[a_lamps[-1]])

    def test_a_lamp_outside_the_cells_is_named_when_the_lever_lights_it(self):
        cells, lamps = _spine([("dust", 3)])
        inner = [cell for cell in cells if cell != lamps[-1]]
        rest = settle(view_of(cells), inner)
        self.assertEqual(rest.outside, ())
        thrown = settle(view_of(cells), inner, forced={O: _worked_lever()})
        self.assertEqual([fault.cell for fault in thrown.outside], [lamps[-1]])
        self.assertEqual(thrown.outside[0].reason, "would light at its next neighbor update")
        self.assertNotIn(lamps[-1], thrown.states)

    def test_a_lamp_two_off_through_the_block_the_dust_powers_is_named(self):
        """The end dust points into a stone, and the lamp past the stone,
        two cells from the dust and outside the cells settled, lights: what
        a change powers through a block is as near as it gets."""
        lamp = (5, 0, 0)
        cells = floored({O: LEVER_OFF, (1, 0, 0): dust(0), (2, 0, 0): dust(0),
                         (3, 0, 0): dust(0), (4, 0, 0): STONE, lamp: LAMP})
        inner = [cell for cell in cells if cell != lamp]
        self.assertEqual(settle(view_of(cells), inner).outside, ())
        thrown = settle(view_of(cells), inner, forced={O: _worked_lever()})
        self.assertEqual(min(sum(abs(a - b) for a, b in zip(cell, lamp))
                             for cell in thrown.changed), 2, "the nearest change")
        self.assertEqual([fault.cell for fault in thrown.outside], [lamp])
        self.assertEqual(thrown.outside[0].reason, "would light at its next neighbor update")

    def test_a_circuit_longer_than_its_rounds_does_not_settle(self):
        cells, lamps = _spine([("dust", 2), ("repeater", 1), ("dust", 2),
                               ("repeater", 1), ("dust", 2)])
        short = settle(view_of(cells), list(cells), forced={O: _worked_lever()}, rounds=1)
        self.assertEqual(short.rounds, 1)
        lamp = short.states[lamps[-1]]
        self.assertIsInstance(lamp, Unknown)
        self.assertTrue(lamp.reason.startswith("does not settle in 1 rounds"))
        full = settle(view_of(cells), list(cells), forced={O: _worked_lever()})
        self.assertEqual(full.rounds, 3)
        self.assertIs(_lit(full.states[lamps[-1]]), True)
        # Asked for no round at all, it says whether the cells stand at rest:
        # laid as they settled, they do.
        settled = {**cells, **full.states}
        again = settle(view_of(settled), list(settled), rounds=0)
        self.assertEqual((again.rounds, again.changed), (0, ()))
        self.assertEqual(again.states, full.states)

    def test_a_cell_that_would_break_is_unknown(self):
        cells, lamps = _spine([("dust", 2)])
        del cells[(1, -1, 0)]
        found = settle(view_of(cells), list(cells))
        self.assertIsInstance(found.states[(1, 0, 0)], Unknown)
        self.assertIn("would break at a shape update from down", found.states[(1, 0, 0)].reason)

    def test_what_settle_cannot_settle_it_names(self):
        cells, lamps = _spine([("dust", 2)])
        cells[(0, 0, 3)] = BUTTON
        cells[(0, -1, 3)] = STONE
        found = settle(view_of(cells), list(cells))
        self.assertEqual(found.unjudged, (Unjudged(
            (0, 0, 3), BlockState.parse(BUTTON),
            "no rest rule for a stone button before phase 4"),))
        view = view_of({O: STONE}, elsewhere=None)
        found = settle(view, [O, (9, 9, 9)])
        self.assertEqual(found.unjudged, (Unjudged((9, 9, 9), None, view.why((9, 9, 9))),))
        # A cell outside, two or fewer from one that changed, that cannot be
        # read is named too: it might be a lamp the change lights.
        view = view_of(cells, elsewhere=None)
        found = settle(view, list(cells))
        unread = [each.cell for each in found.unjudged if each.block is None]
        self.assertTrue(unread)
        for cell in unread:
            self.assertNotIn(cell, cells)
            self.assertTrue(any(sum(abs(a - b) for a, b in zip(cell, near)) <= 2
                                for near in found.changed), cell)
            self.assertEqual(view.why(cell), next(each.reason for each in found.unjudged
                                                  if each.cell == cell))

    #: A piston facing east at the end of a lever's dust, and the cell
    #: before it, which nothing fills.
    PISTON = (3, 0, 0)

    def piston_line(self, **extra):
        """A floor lever at the origin, two dust, and a plain piston facing
        east, retracted, at :attr:`PISTON`, all on a stone floor: the end
        dust points into it, so the lever thrown powers it."""
        return floored({O: LEVER_OFF, (1, 0, 0): dust(0), (2, 0, 0): dust(0),
                        self.PISTON: piston_of(), **extra})

    def test_a_piston_settles_to_its_pose_and_is_named_since_its_travel_is_not_followed(self):
        """A lever, dust and a piston settle with the piston extended and
        named in ``unjudged``, nothing laid before it; at rest it stays as
        laid and is named nowhere; and held back by obsidian it stays
        retracted, jammed, which is a rest by the game."""
        cells = self.piston_line()
        rest = settle(view_of(cells), list(cells))
        self.assertEqual(rest.states[self.PISTON], BlockState.parse(piston_of()))
        self.assertNotIn(self.PISTON, rest.changed, "only the dust's shapes settle")
        self.assertEqual(rest.unjudged, ())
        thrown = settle(view_of(cells), list(cells), forced={O: _worked_lever()})
        self.assertEqual(thrown.states[self.PISTON],
                         BlockState.parse(piston_of(extended=True)))
        self.assertIn(self.PISTON, thrown.changed)
        self.assertNotIn((4, 0, 0), thrown.states, "no arm is laid")
        self.assertEqual(thrown.unjudged, (Unjudged(
            self.PISTON, BlockState.parse(piston_of()),
            "the piston at (3, 0, 0) would extend as the circuit settles: what its "
            "travel moves is not followed here"),))
        # Laid extended with its arm and the lever off, it retracts.
        out = {**cells, self.PISTON: piston_of(extended=True), (4, 0, 0): arm_of()}
        found = settle(view_of(out), list(out))
        self.assertEqual(found.states[self.PISTON], BlockState.parse(piston_of()))
        self.assertEqual([each.reason for each in found.unjudged], [
            "the piston at (3, 0, 0) would retract as the circuit settles: what its "
            "travel moves is not followed here"])
        # Jammed: powered, obsidian before it, held as laid and named nowhere.
        jammed = {**cells, (4, 0, 0): OBSIDIAN}
        found = settle(view_of(jammed), list(jammed), forced={O: _worked_lever()})
        self.assertEqual(found.states[self.PISTON], BlockState.parse(piston_of()))
        self.assertNotIn(self.PISTON, found.changed)
        self.assertNotIn(self.PISTON, [each.cell for each in found.unjudged])
        self.assertEqual(rest_state(view_of({**jammed, **found.states}), list(jammed))
                         .jammed[0].cell, self.PISTON)

    def test_a_piston_outside_the_cells_is_named_where_a_change_moves_it(self):
        """A piston is a family, so one outside the cells settled, within
        two of a change, is named in ``outside`` where the change would move
        it, as a lamp is."""
        cells = self.piston_line()
        inner = [cell for cell in cells if cell != self.PISTON]
        self.assertEqual(settle(view_of(cells), inner).outside, ())
        thrown = settle(view_of(cells), inner, forced={O: _worked_lever()})
        self.assertEqual([(fault.cell, fault.kind, fault.props) for fault in thrown.outside],
                         [(self.PISTON, "stale", ("extended",))])
        self.assertEqual(thrown.outside[0].reason,
                         "would extend at its next neighbor update: it is powered")
        self.assertNotIn(self.PISTON, thrown.states)

    def test_an_arm_or_a_moving_piston_is_held_and_named_where_its_rule_faults(self):
        """An arm and a moving piston are held as they stand, never among
        the settled states, and named as a container is where their rule
        finds a fault: an arm on a retracted piston, which breaks, and a
        moving piston, a travel in progress. An arm on its own extended,
        powered piston is at rest and named nowhere."""
        cells = {O: piston_of(), (1, 0, 0): arm_of(),
                 (0, 0, 3): MOVING_EAST,
                 (0, 0, 6): piston_of(extended=True), (1, 0, 6): arm_of(),
                 (-1, 0, 6): BLOCK}
        found = settle(view_of(cells), list(cells))
        self.assertEqual(sorted(found.states), [O, (0, 0, 6)])
        self.assertEqual(found.changed, ())
        named = {each.cell: each.reason for each in found.unjudged}
        self.assertEqual(sorted(named), [(-1, 0, 6), (0, 0, 3), (1, 0, 0)])
        self.assertEqual(named[(1, 0, 0)], (
            "would break at a shape update from west: a piston arm needs its own "
            f"extended piston behind it, and (0, 0, 0) holds "
            f"{BlockState.parse(piston_of())}, which settling does not follow"))
        self.assertEqual(named[(0, 0, 3)], (
            "is a moving piston with no block entity: the game makes it none and "
            "never clears it, which settling does not follow"))
        with_entity = settle(view_of(cells, block_entities={(0, 0, 3): bare("piston")}),
                             list(cells))
        self.assertEqual(
            next(each.reason for each in with_entity.unjudged if each.cell == (0, 0, 3)),
            "is a travel in progress: its block entity sets down what it carries "
            "within 2 ticks, which settling does not follow")
        # An arm whose base cannot be read is not judged, saying why.
        view = view_of({(1, 0, 0): arm_of()}, elsewhere=None)
        found = settle(view, [(1, 0, 0)])
        self.assertEqual(found.unjudged, (Unjudged(
            (1, 0, 0), BlockState.parse(arm_of()), view.why(O)),))

    def test_a_piston_reads_what_get_neighbor_signal_reads(self):
        """``_inputs`` for a piston: each neighbor but the one it faces,
        then each neighbor of the cell above but the piston itself -- the
        cells ``getNeighborSignal`` reads, and no other."""
        around = {(x, y, z) for x in range(-1, 2) for y in range(-1, 3)
                  for z in range(-1, 2)} - {O}
        lever = "minecraft:lever[face=floor,facing=north,powered=false]"
        for facing in SIDES:
            cells = {O: piston_of(facing), **{cell: lever for cell in around}}
            view = view_of(cells)

            def gives(cell, strong_):
                return redstone._output_sides(view, cell, view.state(cell), strong_)

            found = redstone._inputs(view, O, "piston", set(cells), gives)
            want = {redstone._at(O, side) for side in SIDES if side != facing}
            want |= {redstone._at((0, 1, 0), side) for side in SIDES if side != "down"}
            with self.subTest(facing=facing):
                self.assertEqual(found, want)
                self.assertNotIn(redstone._at(O, facing), found)

    def test_reach_reads_a_piston_extended_or_retracted(self):
        """A piston is a load, read ``"extended"`` or ``"retracted"`` where
        it settles: the lever thrown extends it."""
        cells = self.piston_line()
        trial = Trial("push", (Driver(O, _worked_lever()),), (self.PISTON,))
        report = reach(view_of(cells), list(cells), [trial])
        self.assertEqual(report.findings, ())
        self.assertEqual(report.reaches, (Reach("push", O, self.PISTON, True,
                                                "retracted", "extended"),))
        # Stone is still no load, and the refusal names the piston among them.
        with self.assertRaises(NBTError) as caught:
            reach(view_of(cells), list(cells),
                  [Trial("push", (Driver(O, _worked_lever()),), ((1, -1, 0),))])
        self.assertTrue(str(caught.exception).endswith(
            "a load is dust, a lamp, a redstone torch, a repeater, a comparator, a "
            "hopper, a dispenser, a dropper, a piston, a trapdoor, a note block or "
            "a powered or an activator rail"), str(caught.exception))

    def test_unreached_passes_a_piston_powered_through_the_cell_above_it(self):
        """A lever two above a piston, on glass, which conducts nothing:
        the glass is no neighbor that powers the piston, but the lever is a
        neighbor of the cell above it, so thrown it powers the piston, and
        the net is reached. Its twin, a lever at the piston's face, which
        never powers a piston, is unreached."""
        lever = (0, 2, 0)
        cells = {O: piston_of(), (0, -1, 0): STONE, (0, 1, 0): GLASS,
                 lever: "minecraft:lever[face=floor,facing=east,powered=false]"}
        self.assertEqual(unreached(view_of(cells), [("push", [lever], [O])],
                                   cells=list(cells)), [])
        face = (1, 0, 0)
        cells = {O: piston_of(), (0, -1, 0): STONE, (1, -1, 0): STONE,
                 face: "minecraft:lever[face=floor,facing=east,powered=false]"}
        self.assertEqual(unreached(view_of(cells), [("push", [face], [O])],
                                   cells=list(cells)),
                         [Finding("unreached", "push", O, (
                             "with the lever at (1, 0, 0) thrown the piston at "
                             "(0, 0, 0) stays retracted, as it is at rest"))])

    def test_rest_states_refuses_a_piston_that_would_move_at_rest(self):
        """A machine is written in the pose it rests in: a powered piston
        laid retracted is refused, naming it, and so is an unpowered one
        laid extended; laid in its rest pose with its arm, it is given
        back. With a cell no rest can be named for, both are listed in cell
        order and the words name both."""
        cells = floored({O: piston_of(), (-1, 0, 0): BLOCK})
        with self.assertRaises(Refused) as caught:
            rest_states(view_of(cells), list(cells))
        self.assertEqual(str(caught.exception), (
            f"a machine is written at rest, and 1 of these pistons would move at "
            f"rest, first: (0, 0, 0) {BlockState.parse(piston_of())}: not judged: "
            f"the piston at (0, 0, 0) would extend at rest: a machine is written in "
            f"the pose it rests in, its arm and what it has moved with it"))
        self.assertEqual(caught.exception.faults, [Unjudged(
            O, BlockState.parse(piston_of()),
            "the piston at (0, 0, 0) would extend at rest: a machine is written in "
            "the pose it rests in, its arm and what it has moved with it")])
        laid = {**cells, O: piston_of(extended=True), (1, 0, 0): arm_of()}
        self.assertEqual(rest_states(view_of(laid), list(laid)),
                         {O: BlockState.parse(piston_of(extended=True))})
        out = floored({O: piston_of(extended=True), (1, 0, 0): arm_of()})
        with self.assertRaises(Refused) as caught:
            rest_states(view_of(out), list(out))
        self.assertIn("would retract at rest", caught.exception.faults[0].reason)
        loop = _torch_loop()
        both = {**loop, (0, 0, -3): piston_of(), (-1, 0, -3): BLOCK}
        with self.assertRaises(Refused) as caught:
            rest_states(view_of(both), list(both))
        cells_named = [each.cell for each in caught.exception.faults]
        self.assertEqual(cells_named, sorted(cells_named))
        self.assertIn((0, 0, -3), cells_named)
        self.assertIn("cells have no rest this model can name or are pistons that "
                      "would move at rest", str(caught.exception))

    def test_a_piston_held_back_by_one_that_travels_is_unknown(self):
        """A lever on, three repeaters, and piston A extended with its arm;
        piston B behind A, powered by a block of redstone, held back by A,
        which an extended piston is. With the lever thrown off, A retracts
        and is named; B, which the game extends once A has gone, reads A's
        cell, which A's travel changes and the settle does not follow, so
        it is unknown and named, never a retracted it is not -- and a net
        to B is unjudged, never unreached. Stopped before A settles, B is
        unknown too: its resolver reads A's pose, a pose edge."""
        def link(powered):
            return repeater("west", powered=powered)
        a, b = (4, 0, 0), (4, 0, -1)
        on = "minecraft:lever[face=floor,facing=east,powered=true]"
        cells = floored({O: on, (1, 0, 0): link(True), (2, 0, 0): link(True),
                         (3, 0, 0): link(True), a: piston_of("south", extended=True),
                         (4, 0, 1): arm_of("south"), b: piston_of("south"),
                         (4, 0, -2): BLOCK})
        view = view_of(cells)
        self.assertEqual(rest_state(view, list(cells)).jammed[0].cell, b)
        found = settle(view, list(cells), forced={O: LEVER_OFF})
        self.assertEqual(found.states[a], BlockState.parse(piston_of("south")))
        self.assertIsInstance(found.states[b], Unknown)
        self.assertEqual(found.states[b].reason, (
            "whether the piston at (4, 0, -1) moves reads cells the travel of the "
            "piston at (4, 0, 0) moves, which is not followed here"))
        named = {each.cell: each.reason for each in found.unjudged}
        self.assertEqual(named[a], "the piston at (4, 0, 0) would retract as the "
                                   "circuit settles: what its travel moves is not "
                                   "followed here")
        self.assertEqual(named[b], found.states[b].reason)
        findings = unreached(view, [("free", [O], [b])], cells=list(cells))
        self.assertEqual([(each.kind, each.cell) for each in findings],
                         [("unjudged", b)])
        early = settle(view, list(cells), forced={O: LEVER_OFF}, rounds=2)
        self.assertIsInstance(early.states[a], Unknown)
        self.assertIsInstance(early.states[b], Unknown)
        self.assertIn("does not settle in 2 rounds", early.states[b].reason)
        # The pose edge: B's update reads A, one piston another.
        feeds = redstone._feeds(view, [a, b], {a: "piston", b: "piston"}, {})
        self.assertIn(b, feeds[a])
        self.assertIn(a, feeds[b])

    def test_a_piston_that_would_travel_twice_is_unknown(self):
        """A piston extended at rest by a wall torch, which the lever
        thrown puts out, and two repeaters from the same lever that power
        it again a round later: it retracts and is powered again, and
        reads the arm its retraction would have taken away, so whether it
        extends again is unknown, not a jam on its own arm. A torch's
        glitch beside a plain piston extends it for a round and retracts
        it: a pulse, which pushes its block, unknown and named, and a net
        to it unjudged where it ends as laid."""
        lever = (0, 1, 0)
        piston = (3, 0, -1)
        cells = floored({O: STONE, lever: LEVER_OFF,
                         (0, 0, -1): "minecraft:redstone_wall_torch[facing=north,lit=true]",
                         (1, 0, -1): dust(15), (2, 0, -1): dust(14),
                         (1, 0, 0): repeater("west"), (2, 0, 0): repeater("west"),
                         (3, 0, 0): STONE, piston: piston_of(extended=True),
                         (4, 0, -1): arm_of()})
        view = view_of(cells)
        found = settle(view, list(cells), forced={lever: _worked_lever()})
        self.assertIsInstance(found.states[piston], Unknown)
        self.assertEqual(found.states[piston].reason, (
            "the piston at (3, 0, -1) would extend as the circuit settles once it "
            "has retracted: a second travel reads what the first moved, which is "
            "not followed here"))
        self.assertIn(piston, [each.cell for each in found.unjudged])
        # The pulse: NOT lever, and the lever two repeaters late, into one
        # block, whose wall torch glitches on for a round.
        lever = (-1, 0, 0)
        piston = (5, 0, 0)
        wall_lever = "minecraft:lever[face=wall,facing=west,powered=false]"
        cells = floored({O: STONE, lever: wall_lever,
                         (0, 0, -1): "minecraft:redstone_wall_torch[facing=north,lit=true]",
                         (1, 0, -1): dust(15), (2, 0, -1): dust(14),
                         (3, 0, -1): dust(13), (3, 1, 0): dust(12),
                         (1, 0, 0): repeater("west"), (2, 0, 0): repeater("west"),
                         (3, 0, 0): STONE,
                         (4, 0, 0): "minecraft:redstone_wall_torch[facing=east,lit=false]",
                         piston: piston_of(), (6, 0, 0): STONE})
        cells = {**cells, **settle(view_of(cells), list(cells)).states}
        view = view_of(cells)
        thrown = BlockState.parse("minecraft:lever[face=wall,facing=west,powered=true]")
        found = settle(view, list(cells), forced={lever: thrown})
        self.assertIsInstance(found.states[piston], Unknown)
        self.assertEqual(found.states[piston].reason, (
            "the piston at (5, 0, 0) would retract as the circuit settles once it "
            "has extended: a second travel reads what the first moved, which is "
            "not followed here"))
        report = reach(view, list(cells), [Trial("pulse", (Driver(lever, thrown),),
                                                 (piston,))])
        self.assertEqual([(each.kind, each.cell) for each in report.findings],
                         [("unjudged", piston)])

    def test_two_pistons_whose_travels_meet_in_one_round_are_unknown(self):
        """Two pistons facing each other, each powered by a block of
        redstone behind it: each pushes into the other's cell in the same
        round, and which goes first is the order the game updates them
        in, so both are unknown, and no rest can be named."""
        east, west = (1, 0, 0), (2, 0, 0)
        cells = floored({O: BLOCK, east: piston_of("east"), west: piston_of("west"),
                         (3, 0, 0): BLOCK})
        found = settle(view_of(cells), list(cells))
        for cell, other in ((east, west), (west, east)):
            with self.subTest(cell=cell):
                self.assertIsInstance(found.states[cell], Unknown)
                self.assertEqual(found.states[cell].reason, (
                    f"whether the piston at {cell} moves reads cells the piston at "
                    f"{other} moves in the same round: which moves first is the "
                    f"order the game updates them in, which this model does not "
                    f"follow"))
        with self.assertRaises(Refused):
            rest_states(view_of(cells), list(cells))
        # Side by side, facing one way, each moves only its own line.
        apart = floored({O: BLOCK, (1, 0, 0): piston_of("north"),
                         (2, 0, 0): piston_of("north"), (3, 0, 0): BLOCK})
        found = settle(view_of(apart), list(apart))
        for cell in ((1, 0, 0), (2, 0, 0)):
            self.assertEqual(found.states[cell],
                             BlockState.parse(piston_of("north", extended=True)))

    # -- which cells a travel changes, as the settle counts them ----------
    #
    # The vectors below hold _piston_reads, _piston_moves and _meets: the
    # model's own rule for when a piston that read a cell another piston's
    # travel changes is unknown, not a game answer -- no game run asks a
    # settle with a piston in it. Each is a pair: the second piston where
    # what it reads is a cell the travel changes, and one cell off, where
    # it is not and its state is named.

    def _met(self, cells, cell, mover, forced=None, *, view=None):
        """Assert that ``cell`` settles unknown, naming the travel of the
        piston at ``mover``, as the settle's own words say it."""
        found = settle(view or view_of(cells), list(cells), forced=forced or {})
        self.assertIsInstance(found.states[cell], Unknown)
        self.assertEqual(found.states[cell].reason, (
            f"whether the piston at {cell} moves reads cells the travel of the "
            f"piston at {mover} moves, which is not followed here"))
        self.assertEqual(set(found.states[cell].cells), {cell, mover})
        return found

    def _named(self, cells, cell, state, forced=None, *, view=None):
        """Assert that ``cell`` settles to ``state``."""
        found = settle(view or view_of(cells), list(cells), forced=forced or {})
        self.assertEqual(found.states[cell], BlockState.parse(state))
        return found

    def test_a_piston_whose_power_reads_where_a_pushed_block_lands_is_unknown(self):
        """A lever thrown behind a piston facing east, which pushes a block
        of redstone a cell east; a second piston two cells past the block,
        facing up, reads for its power the cell the block lands in, so it
        is unknown -- the game would extend it -- and one cell further off
        it reads nothing the travel moves and is named retracted."""
        thrown = BlockState.parse("minecraft:lever[face=wall,facing=west,powered=true]")
        for second, met in (((3, 0, 0), True), ((4, 0, 0), False)):
            with self.subTest(second=second):
                cells = {O: piston_of("east"), (1, 0, 0): BLOCK,
                         second: piston_of("up"), (-1, 0, 0): STONE,
                         (-2, 0, 0): "minecraft:lever[face=wall,facing=west,powered=false]"}
                forced = {(-2, 0, 0): thrown}
                if met:
                    found = self._met(cells, second, O, forced)
                else:
                    found = self._named(cells, second, piston_of("up"), forced)
                self.assertEqual(found.states[O], BlockState.parse(piston_of(
                    "east", extended=True)))

    def test_a_piston_whose_power_reads_where_a_block_is_popped_is_unknown(self):
        """A piston extending into a cobweb, which the game pops: the cell
        it is popped in is one the travel changes, so a piston over it,
        whose power reads it, is unknown, and one a cell higher is named."""
        thrown = BlockState.parse("minecraft:lever[face=wall,facing=west,powered=true]")
        for second, met in (((1, 1, 0), True), ((1, 2, 0), False)):
            with self.subTest(second=second):
                cells = {O: piston_of("east"), (1, 0, 0): "minecraft:cobweb",
                         second: piston_of("up"), (-1, 0, 0): STONE,
                         (-2, 0, 0): "minecraft:lever[face=wall,facing=west,powered=false]"}
                forced = {(-2, 0, 0): thrown}
                if met:
                    self._met(cells, second, O, forced)
                else:
                    self._named(cells, second, piston_of("up"), forced)

    def test_a_returning_piston_reads_the_cell_beyond_its_arm(self):
        """A piston extended east, fed through a repeater from a lever
        thrown off, retracts a round after a second piston, powered by a
        block of redstone, pushes stone into the cell beyond its arm: its
        return reads its arm's cell and the one beyond, so it is unknown;
        with the stone pushed a cell further east it is named retracted."""
        for column, met in ((2, True), (3, False)):
            with self.subTest(column=column):
                mover = (column, 0, 7)
                cells = floored({
                    (-2, 0, 5): "minecraft:lever[face=floor,facing=east,powered=true]",
                    (-1, 0, 5): repeater("west", powered=True),
                    (0, 0, 5): piston_of("east", extended=True), (1, 0, 5): arm_of("east"),
                    mover: piston_of("north"), (column, 0, 6): STONE,
                    (column + 1, 0, 7): BLOCK})
                forced = {(-2, 0, 5): BlockState.parse(LEVER_OFF)}
                if met:
                    self._met(cells, (0, 0, 5), mover, forced)
                else:
                    self._named(cells, (0, 0, 5), piston_of("east"), forced)

    def test_an_extended_piston_at_rest_reads_its_arms_cell(self):
        """A piston extended and powered with stone where its arm should
        be, held as laid; a second piston pushes that stone south, so the
        first, whose pose reads its arm's cell, is unknown. With the second
        pushing the stone beside it instead, the first is held as laid."""
        for column, met in ((1, True), (2, False)):
            with self.subTest(column=column):
                mover = (column, 0, -1)
                cells = {O: piston_of("east", extended=True), (-1, 0, 0): BLOCK,
                         (1, 0, 0): STONE, (column, 0, 0): STONE,
                         mover: piston_of("south"), (column, 1, -1): BLOCK}
                if met:
                    self._met(cells, O, mover)
                else:
                    self._named(cells, O, piston_of("east", extended=True))

    def test_a_sticky_return_pulls_over_its_arms_cell_cleared(self):
        """A sticky piston extended east with nothing powering it retracts
        and pulls the stone before its arm into the arm's cell -- resolved
        with the arm taken away, as the game takes it away first -- so a
        piston beside the stone, whose power reads that cell, is unknown;
        a cell further off it is named. A plain piston's return moves no
        block, so the same second piston beside it is named."""
        for sticky, second, met in ((True, (2, 0, 1), True), (True, (2, 0, 2), False),
                                    (False, (2, 0, 1), False)):
            with self.subTest(sticky=sticky, second=second):
                cells = {O: piston_of("east", extended=True, sticky=sticky),
                         (1, 0, 0): arm_of("east", sticky=sticky), (2, 0, 0): STONE,
                         second: piston_of("south")}
                if met:
                    found = self._met(cells, second, O)
                else:
                    found = self._named(cells, second, piston_of("south"))
                self.assertEqual(found.states[O],
                                 BlockState.parse(piston_of("east", sticky=sticky)))

    def test_a_sticky_return_that_pulls_nothing_moves_nothing(self):
        """A sticky piston retracting before obsidian, which it cannot
        pull: its travel's structure does not resolve, so it moves no
        block, and a piston beside the obsidian is named."""
        cells = {O: piston_of("east", extended=True, sticky=True),
                 (1, 0, 0): arm_of("east", sticky=True), (2, 0, 0): "minecraft:obsidian",
                 (2, 0, 1): piston_of("south")}
        found = self._named(cells, (2, 0, 1), piston_of("south"))
        self.assertEqual(found.states[O],
                         BlockState.parse(piston_of("east", sticky=True)))

    def test_a_travel_whose_structure_cannot_be_said_meets_every_piston(self):
        """A sticky piston retracting before a slime block, one of whose
        neighbors is not read: what its travel moves cannot be said, so a
        piston six cells off, reading nothing near it, is unknown. With
        that neighbor read, the same piston is named."""
        for read_all in (False, True):
            with self.subTest(read_all=read_all):
                cells = {(x, y, z): AIR for x in range(-3, 12) for y in range(-2, 4)
                         for z in range(-3, 4)}
                cells.update({O: piston_of("east", extended=True, sticky=True),
                              (1, 0, 0): arm_of("east", sticky=True),
                              (2, 0, 0): "minecraft:slime_block",
                              (8, 0, 0): piston_of("up")})
                if not read_all:
                    del cells[(3, 0, 0)]
                view = view_of(cells, elsewhere=None)
                ask = {O: cells[O], (8, 0, 0): cells[(8, 0, 0)]}
                if read_all:
                    self._named(ask, (8, 0, 0), piston_of("up"), view=view)
                else:
                    self._met(ask, (8, 0, 0), O, view=view)

    def test_a_headless_piston_is_named_and_refused(self):
        """A piston laid extended and powered with no arm before it is
        held as laid -- no update gives it an arm -- and named, and
        ``rest_states`` refuses it. A piston forced to a pose is held there
        and named nowhere, whatever its update would say."""
        cells = floored({O: BLOCK, (1, 0, 0): piston_of(extended=True)})
        found = settle(view_of(cells), list(cells))
        self.assertEqual(found.states[(1, 0, 0)],
                         BlockState.parse(piston_of(extended=True)))
        named = {each.cell: each.reason for each in found.unjudged}
        self.assertEqual(named[(1, 0, 0)], (
            "is extended with no arm before it: (2, 0, 0) holds minecraft:air; no "
            "update gives it one, and what its return leaves in that cell is the "
            "block's and the piston's to decide, which settling does not follow"))
        with self.assertRaises(Refused) as caught:
            rest_states(view_of(cells), list(cells))
        self.assertIn("1 of these pistons stand extended with no arm before them",
                      str(caught.exception))
        self.assertEqual([each.cell for each in caught.exception.faults], [(1, 0, 0)])
        bare_piston = floored({O: piston_of()})
        found = settle(view_of(bare_piston), list(bare_piston),
                       forced={O: BlockState.parse(piston_of(extended=True))})
        self.assertEqual(found.unjudged, ())
        self.assertEqual(found.states[O], BlockState.parse(piston_of(extended=True)))

    def test_a_piston_still_changing_past_the_rounds_is_unknown(self):
        """A piston whose feed is still settling when the rounds run out is
        unknown, saying so."""
        cells = self.piston_line()
        found = settle(view_of(cells), list(cells), forced={O: _worked_lever()},
                       rounds=0)
        self.assertIsInstance(found.states[self.PISTON], Unknown)
        self.assertIn("does not settle in 0 rounds", found.states[self.PISTON].reason)


class SettleItemTests(unittest.TestCase):
    """Where the four families that read and hold items come to rest with
    the others (``settle``): a comparator's output carried from round to
    round as its block entity holds it, so what reads it reads what it
    settled at (``Settled.outputs``, ``rest_outputs``); and contents that
    move as a circuit settles -- a hopper's push or pull, by its block
    entity's own ticker, a dispenser's or a dropper's firing -- which a
    comparator reading them cannot be said to settle on. Each reading of a
    container here is the container formula's (``container_strength``,
    which ``ContainerStrengthTests`` holds to the game), each comparator's
    output and whether it turns on are its block's own rules (javap, 26.3,
    ``ComparatorBlock.calculateOutputSignal`` and ``shouldTurnOn``), and
    each dust's power is the wire rule's; the words an unknown says are
    this library's own text."""

    LINE = tuple((x, 0, 0) for x in (1, 2, 3))

    def chain(self, iron: int):
        """A comparator facing west at O, reading a hopper of ``iron`` iron
        ingots behind it, its output running east through three dust to a
        lamp, all written as if nothing were powered."""
        cells = floored({O: comparator("west"), (-1, 0, 0): HOPPER,
                         **{cell: dust(0, north="none", south="none")
                            for cell in self.LINE},
                         (4, 0, 0): LAMP})
        return view_of(cells, block_entities={
            (-1, 0, 0): held("hopper", (0, "iron_ingot", iron))}), cells

    def pair(self):
        """Comparator A at O facing west, reading a hopper of 46 iron (3);
        comparator B east of it facing north in subtract mode, reading a
        hopper of 92 iron (5), A on its west side. Both written unpowered,
        storing nothing."""
        cells = floored({O: comparator("west"), (-1, 0, 0): HOPPER,
                         (1, 0, 0): comparator("north", mode="subtract"),
                         (1, 0, -1): HOPPER})
        return view_of(cells, block_entities={
            (-1, 0, 0): held("hopper", (0, "iron_ingot", 46)),
            (1, 0, -1): held("hopper", (0, "iron_ingot", 64), (1, "iron_ingot", 28))}), cells

    def fed(self, around, *, rear=(0, 0, -1)):
        """A comparator facing north at O reading a single chest of 64
        stone at ``rear`` (behind it, or past stone behind it), with
        ``around`` laid round them."""
        cells = {O: comparator("north"), rear: CHEST}
        if rear != (0, 0, -1):
            cells[(0, 0, -1)] = STONE
        cells = floored({**cells, **around})
        return view_of(cells, block_entities={rear: held("chest", (0, "stone", 64))}), cells

    def test_a_comparators_output_is_carried_to_the_dust_it_powers(self):
        """46 iron in a hopper reads 3 and 45 reads 2 (``least_count``), so
        the comparator, written unpowered and storing nothing, settles
        powered at that output, and the dust it powers takes 3, 2 and 1
        and lights the lamp -- or 2, 1 and 0 and leaves it dark: the dust
        reads the output the comparator settled at, not the one it was
        written with. Written as it settles, nothing moves."""
        self.assertEqual((least_count(3, slots=5), least_count(2, slots=5)), (46, 23))
        for iron, powers, lit in ((46, ("3", "2", "1"), True), (45, ("2", "1", "0"), False)):
            view, cells = self.chain(iron)
            found = settle(view, list(cells))
            with self.subTest(iron=iron):
                self.assertEqual(found.outputs, ((O, int(powers[0])),))
                self.assertEqual(found.states[O].properties["powered"], "true")
                self.assertEqual(tuple(found.states[cell].properties["power"]
                                       for cell in self.LINE), powers)
                self.assertIs(_lit(found.states[(4, 0, 0)]), lit)
                self.assertEqual((found.unjudged, found.outside), ((), ()))
                self.assertEqual(rest_outputs(view, list(cells)), {O: int(powers[0])})
                settled = view_of({**cells, **found.states}, block_entities={
                    (-1, 0, 0): held("hopper", (0, "iron_ingot", iron)),
                    O: output(int(powers[0]))})
                again = settle(settled, list(cells))
                self.assertEqual((again.changed, again.rounds), ((), 0))
                self.assertEqual(again.outputs, found.outputs)
                self.assertEqual(rest_state(settled).faults, ())

    def test_one_comparator_reads_another_as_its_output_settles(self):
        """B, in subtract mode, reads 5 behind it and A's 3 beside it: 2.
        Written with A storing nothing, B reads A's 0 at first, and would
        rest at 5 if it went on reading what A stores; it rests at 2 on the
        output A settles at, carried from round to round."""
        view, cells = self.pair()
        found = settle(view, list(cells))
        self.assertEqual(found.outputs, ((O, 3), ((1, 0, 0), 2)))
        self.assertEqual({cell: found.states[cell].properties["powered"]
                          for cell in (O, (1, 0, 0))}, {O: "true", (1, 0, 0): "true"})
        self.assertEqual(alternate(view.with_cells(found.states), (1, 0, 0)), 0,
                         "as written, A gives B nothing: its output is carried, "
                         "not stored")
        self.assertEqual(rest_outputs(view, list(cells)), {O: 3, (1, 0, 0): 2})

    def test_rest_outputs_refuses_an_output_it_cannot_name(self):
        """The outputs a rule declares are written as they settle, or not
        at all: a comparator reading a chest a hopper feeds has none this
        model can name, and the refusal names it with why."""
        view, cells = self.fed({(0, 1, -1): HOPPER})
        with self.assertRaises(Refused) as caught:
            rest_outputs(view, list(cells))
        self.assertIn("no output this model can name", str(caught.exception))
        self.assertEqual([(each.cell, each.block) for each in caught.exception.faults],
                         [(O, BlockState.parse(comparator("north")))])
        self.assertIn("moves items into (0, 0, -1)", caught.exception.faults[0].reason)

    def test_a_comparator_reading_contents_a_hopper_moves_is_unknown_naming_it(self):
        """An enabled hopper pushing into the chest, or pulling out of it
        from below, moves what the comparator reads as the circuit
        settles, by its block entity's own ticker, whatever it holds:
        unknown for the rest of the settle, naming the hopper -- through a
        conductor as much as directly. A hopper above facing away, or
        written locked by a block of redstone, moves nothing the comparator
        reads, and the reading is the chest's 1. One update still judges
        the comparator against the contents as they stand, the ticker
        excepted from rest."""
        cases = (
            ({(0, 1, -1): HOPPER}, (0, 0, -1),
             "the hopper at (0, 1, -1) moves items into (0, 0, -1) on its own: "
             "what a comparator reads there changes with time, which this model "
             "does not follow"),
            ({(0, -1, -1): hopper_into("east"), (1, -1, -1): STONE}, (0, 0, -1),
             "the hopper at (0, -1, -1) moves items out of (0, 0, -1) on its own: "
             "what a comparator reads there changes with time, which this model "
             "does not follow"),
            ({(0, 1, -2): HOPPER}, (0, 0, -2),
             "the hopper at (0, 1, -2) moves items into (0, 0, -2) on its own: "
             "what a comparator reads there changes with time, which this model "
             "does not follow"),
        )
        for around, rear, words in cases:
            view, cells = self.fed(around, rear=rear)
            found = settle(view, list(cells))
            with self.subTest(around=around):
                unknown = found.states[O]
                self.assertIsInstance(unknown, Unknown)
                self.assertEqual(unknown.reasons, (words,))
                self.assertIn(rear, unknown.cells)
                self.assertEqual(found.outputs, ((O, Unknown(words, cells=unknown.cells)),))
                self.assertEqual([(each.cell, each.reason) for each in found.unjudged],
                                 [(O, words)])
                self.assertIsInstance(next_update(view, O), Update)
        for around in ({}, {(0, 1, -1): hopper_into("east")},
                       {(0, 1, -1): hopper_into("down", enabled=False), (0, 2, -1): BLOCK}):
            view, cells = self.fed(around)
            found = settle(view, list(cells))
            with self.subTest(around=around):
                self.assertEqual(found.outputs, ((O, 1),))
                self.assertEqual(found.states[O].properties["powered"], "true")

    def test_a_dropper_that_fires_as_the_circuit_settles_is_named(self):
        """A dropper written untriggered beside a powered lever fires as
        the circuit settles (its ``triggered`` rises against the view):
        its state is known, its firing named as not followed, and a
        comparator reading the chest it faces cannot be said to settle.
        Written triggered, it fired before it was written, and the
        comparator reads the chest's 1. A dispenser alike."""
        for name in ("dropper", "dispenser"):
            for triggered in (False, True):
                cells = floored({O: f"minecraft:{name}[facing=east,triggered={_text(triggered)}]",
                                 (0, 0, 1): LEVER_ON, (1, 0, 0): CHEST,
                                 (2, 0, 0): comparator("west")})
                view = view_of(cells, block_entities={(1, 0, 0): held("chest", (0, "stone", 64))})
                found = settle(view, list(cells))
                with self.subTest(block=name, triggered=triggered):
                    self.assertEqual(found.states[O],
                                     BlockState.parse(f"minecraft:{name}[facing=east,"
                                                      f"triggered=true]"))
                    if triggered:
                        self.assertEqual((found.unjudged, found.outputs),
                                         ((), (((2, 0, 0), 1),)))
                        continue
                    words = (f"the {name} at (0, 0, 0) fires as the circuit settles: "
                             f"what it fires is not followed before M3")
                    self.assertEqual(found.unjudged, (
                        Unjudged(O, BlockState.parse(cells[O]), words),
                        Unjudged((2, 0, 0), BlockState.parse(comparator("west")), words)))
                    self.assertIsInstance(found.states[(2, 0, 0)], Unknown)

    def test_a_loop_through_a_comparator_is_named(self):
        """A comparator in subtract mode reads 15 behind it and its own
        output, two dust on, beside it: 15 less what it gives, which no
        output equals -- a clock. Its loop, disturbed as it settles, is
        unknown, and so are its output and the rest of its states; laid
        already at rest in compare mode the loop holds still."""
        loop = (O, (0, 0, 1), (1, 0, 0), (1, 0, 1))
        cells = floored({O: comparator("west", mode="subtract"), (-1, 0, 0): BLOCK,
                         (1, 0, 0): dust(0, north="none", east="none"),
                         (1, 0, 1): dust(0, south="none", east="none"),
                         (0, 0, 1): dust(0, south="none", west="none")})
        view = view_of(cells)
        found = settle(view, list(cells))
        self.assertEqual(found.loops, (loop,))
        for cell in loop:
            with self.subTest(cell=cell):
                self.assertIsInstance(found.states[cell], Unknown)
                self.assertIn("a loop through (0, 0, 0)", found.states[cell].reason)
                self.assertIn("a clock or a latch", found.states[cell].reason)
        (cell, value), = found.outputs
        self.assertEqual((cell, value.low, value.high), (O, 0, 15))
        for function in (rest_states, rest_outputs):
            with self.subTest(function=function.__name__):
                with self.assertRaises(Refused):
                    function(view, list(cells))
        # Compare mode, written as it rests: 15 behind, 13 beside, 15 out.
        cells.update({O: comparator("west", powered=True),
                      (1, 0, 0): dust(15, north="none", east="none"),
                      (1, 0, 1): dust(14, south="none", east="none"),
                      (0, 0, 1): dust(13, south="none", west="none")})
        found = settle(view_of(cells, block_entities={O: output(15)}), list(cells))
        self.assertEqual(found.loops, (loop,))
        self.assertEqual((found.changed, found.outputs), ((), ((O, 15),)))
        # The block of redstone is a source no rest rule here judges.
        self.assertEqual([each.cell for each in found.unjudged], [(-1, 0, 0)])

    def test_an_output_the_view_cannot_read_is_unknown_and_a_held_one_stands(self):
        """A comparator storing ``OutputSignal`` 20, outside 0 to 15, has an
        output nobody can say, as anything at all; a comparator held at a
        state is held with the output it stores."""
        view = view_of(floored({O: comparator("west"), (-1, 0, 0): HOPPER}),
                       block_entities={O: output(20)})
        found = settle(view, [O, (-1, 0, 0)])
        (cell, value), = found.outputs
        self.assertIsInstance(value, Unknown)
        self.assertEqual((cell, value.low, value.high), (O, 0, 15))
        self.assertIn("stores OutputSignal 20", value.reason)
        held_view = view_of(floored({O: comparator("west")}), block_entities={O: output(9)})
        found = settle(held_view, [O], forced={O: comparator("west", powered=True)})
        self.assertEqual(found.outputs, ((O, 9),))

    #: What a comparator reading the hopper at (-1, 0, 0) reads of its 46
    #: iron ingots with nothing moving them: the container formula's 3.
    IRON = MappingProxyType({(-1, 0, 0): held("hopper", (0, "iron_ingot", 46))})

    def test_a_comparator_reading_a_hopper_that_moves_items_is_unknown_naming_it(self):
        """A hopper's own contents move with whatever it moves: its
        block entity's ticker pushes out of it into the container it faces
        and pulls into it out of the container above it
        (``HopperBlockEntity.tryMoveItems``, javap, 26.3, 0-89). So a
        comparator reading a hopper that faces a chest, or stands under
        one, is unknown, naming the hopper, and no rest output is written;
        one reading a hopper that faces stone with air above it reads its
        46 iron's 3 (``least_count``, held to the game by
        ``ContainerStrengthTests``)."""
        self.assertEqual(least_count(3, slots=5), 46)
        tail = ("on its own: what a comparator reads there changes with "
                "time, which this model does not follow")
        cases = (
            ({(-1, 0, 0): hopper_into("west"), (-2, 0, 0): CHEST},
             f"the hopper at (-1, 0, 0) moves items into (-2, 0, 0) {tail}"),
            ({(-1, 0, 0): HOPPER, (-1, 1, 0): CHEST},
             f"the hopper at (-1, 0, 0) moves items out of (-1, 1, 0) {tail}"),
        )
        for around, words in cases:
            cells = floored({O: comparator("west"), **around})
            view = view_of(cells, block_entities=dict(self.IRON))
            found = settle(view, list(cells))
            with self.subTest(around=around):
                unknown = found.states[O]
                self.assertIsInstance(unknown, Unknown)
                self.assertEqual(unknown.reasons, (words,))
                self.assertIn((-1, 0, 0), unknown.cells)
                self.assertEqual([(cell, value.reasons) for cell, value in found.outputs],
                                 [(O, (words,))])
                with self.assertRaises(Refused):
                    rest_outputs(view, list(cells))
        cells = floored({O: comparator("west"), (-1, 0, 0): HOPPER})
        view = view_of(cells, block_entities=dict(self.IRON))
        self.assertEqual(rest_outputs(view, list(cells)), {O: 3})

    def test_a_comparator_reading_a_composter_a_hopper_feeds_is_unknown(self):
        """A composter is a container by itself, the one block a hopper
        finds one in that way (``WorldlyContainerHolder``,
        ``HopperBlockEntity.getBlockContainer`` 0-94, javap, 26.3), and
        what a comparator reads of it is its level (``block_facts``'
        ``analog_of``, from the jar): a hopper pushing into it moves that,
        so the comparator reading it is unknown, naming the hopper; with no
        hopper over it, it reads its level, 3."""
        composter = "minecraft:composter[level=3]"
        self.assertEqual(analog_of("minecraft:composter", {"level": "3"}), 3)
        cells = floored({O: comparator("west"), (-1, 0, 0): composter})
        self.assertEqual(settle(view_of(cells), list(cells)).outputs, ((O, 3),))
        cells[(-1, 1, 0)] = HOPPER
        found = settle(view_of(cells), list(cells))
        self.assertEqual(found.states[O].reasons, (
            "the hopper at (-1, 1, 0) moves items into (-1, 0, 0) on its own: "
            "what a comparator reads there changes with time, which this model does "
            "not follow",))

    def test_a_hopper_by_an_entity_or_a_cell_not_read_may_move_its_own_contents(self):
        """Where no block ahead of an enabled hopper or above it holds a
        container, the game looks in that cell's box for a container
        entity -- a minecart with a chest or a hopper -- and, with none
        above, takes the items lying in its reach there
        (``HopperBlockEntity.getContainerAt`` 0-37 over
        ``getEntityContainer`` 0-90; ``suckInItems`` 103-191 over
        ``getItemsAtAndAbove``, javap, 26.3). An entity standing within a
        block of either cell may be one, and a cell not read may hold one,
        so what the hopper holds may move: a comparator reading it is
        unknown, naming the hopper and why, and no rest output is written,
        where with nothing there it reads its 46 iron's 3. A view that
        keeps a ``seen`` list is told the two boxes the settle looked in.
        The words are this library's own text."""
        cells = {O: comparator("west"), (0, -1, 0): STONE, (-1, 0, 0): HOPPER}
        below, above = (-1, -1, 0), (-1, 1, 0)
        near = ("an entity stands within a block of {cell}, where the game looks "
                "for a container entity: what it is is not judged before phase 4")
        moved = ("the hopper at (-1, 0, 0) may move items {word} {cell} on its own: "
                 "what it finds there cannot be said ({why}), and what a "
                 "comparator reads of the hopper changes with time, which this "
                 "model does not follow")
        cases = (
            ("a chest minecart above it", standing("chest_minecart", -0.5, 1.0, 0.5),
             "out of", above),
            ("an item lying on it", standing("item", -0.5, 1.0, 0.5), "out of", above),
            ("a hopper minecart under it", standing("hopper_minecart", -0.5, -1.0, 0.5),
             "into", below),
        )
        for label, entity, word, cell in cases:
            view = _Seeing(view_of(cells, block_entities=dict(self.IRON),
                                   entities=[entity]))
            found = settle(view, list(cells))
            words = moved.format(word=word, cell=cell, why=near.format(cell=cell))
            with self.subTest(label):
                self.assertEqual(found.states[O].reasons, (words,))
                self.assertEqual([(each.cell, each.reason) for each in found.unjudged],
                                 [(O, words)])
                self.assertEqual(set(view.seen), {("Entity", below), ("Entity", above)})
                with self.assertRaises(Refused) as caught:
                    rest_outputs(view, list(cells))
                self.assertEqual([(each.cell, each.reason)
                                  for each in caught.exception.faults], [(O, words)])
        view = _Seeing(view_of(cells, block_entities=dict(self.IRON)))
        self.assertEqual(settle(view, list(cells)).outputs, ((O, 3),))
        self.assertEqual(set(view.seen), {("Entity", below), ("Entity", above)})
        # Every cell round them read but the one the hopper faces.
        box = {(x, y, z): STONE if y < 0 else AIR
               for x in range(-3, 3) for y in range(-2, 3) for z in range(-2, 3)}
        box.update({O: comparator("west"), (-1, 0, 0): hopper_into("west")})
        del box[(-2, 0, 0)]
        view = view_of(box, block_entities=dict(self.IRON), elsewhere=None)
        found = settle(view, [O, (-1, 0, 0)])
        why = "(-2, 0, 0) is not in the plan, and a view of a plan alone reads nothing else"
        self.assertEqual(found.states[O].reasons,
                         (moved.format(word="into", cell=(-2, 0, 0), why=why),))
        with self.assertRaises(Refused):
            rest_outputs(view, [O, (-1, 0, 0)])

    def test_a_comparator_by_a_change_outside_the_cells_reading_a_fed_chest_is_named(self):
        """A settle judges the families outside its cells within two of a
        cell that changed, against what its cells leave: a comparator there
        reading a chest a hopper of the cells feeds reads contents that
        move, so it is named not judged, naming the hopper, and never
        taken for at rest on the chest's 1. With no hopper over the chest
        it sits at rest. The lamp a lever lights is the change."""
        cells = floored({(0, 1, -1): HOPPER, (0, 0, -1): CHEST,
                         (0, 0, 3): LEVER_ON, (0, 0, 2): LAMP})
        world = {O: comparator("north", powered=True), (0, -1, 0): STONE}
        tiles = {(0, 0, -1): held("chest", (0, "stone", 64)), O: output(1)}
        found = settle(view_of({**cells, **world}, block_entities=tiles), list(cells))
        self.assertIn((0, 0, 2), found.changed)
        words = ("the hopper at (0, 1, -1) moves items into (0, 0, -1) on its own: "
                 "what a comparator reads there changes with time, which this "
                 "model does not follow")
        self.assertEqual([(each.cell, each.reason) for each in found.unjudged],
                         [(O, words)])
        self.assertEqual(found.outside, ())
        del cells[(0, 1, -1)]
        found = settle(view_of({**cells, **world}, block_entities=tiles), list(cells))
        self.assertIn((0, 0, 2), found.changed)
        self.assertEqual((found.unjudged, found.outside), ((), ()))

    def test_a_hopper_or_a_dropper_whose_state_cannot_be_said_may_move_contents(self):
        """A hopper written locked whose lock cannot be said -- a trapped
        chest beside it gives a signal that reads its block entity -- may
        be enabled, and so may push into the chest under it; and a dropper
        written untriggered whose power cannot be said may fire into the
        chest it faces. Either way the comparator reading that chest
        is unknown, naming what may move what it reads. Locked by a block
        of redstone, the hopper moves nothing; with stone beside it, the
        dropper stays untriggered; and the comparator reads the chest's
        1."""
        tiles = {(0, 0, -1): held("chest", (0, "stone", 64))}
        base = floored({O: comparator("north"), (0, 0, -1): CHEST})
        hopper = {(0, 1, -1): hopper_into("down", enabled=False)}
        dropper = {(1, 0, -1): "minecraft:dropper[facing=west,triggered=false]"}
        for around, beside, words in (
                (hopper, (1, 1, -1), ("the hopper at (0, 1, -1) may move items into "
                                      "(0, 0, -1) on its own: what a comparator "
                                      "reads there changes with time, which this "
                                      "model does not follow")),
                (dropper, (2, 0, -1), "whether the dropper at (1, 0, -1) fires as the "
                                      "circuit settles cannot be said (")):
            for there, said in ((TRAPPED, False),
                                (BLOCK if around is hopper else STONE, True)):
                cells = floored({**base, **around, beside: there})
                found = settle(view_of(cells, block_entities=tiles), list(cells))
                with self.subTest(around=around, beside=there):
                    if said:
                        self.assertEqual(found.outputs, ((O, 1),))
                        continue
                    (reason,) = found.states[O].reasons
                    self.assertTrue(reason.startswith(words), reason)
                    self.assertTrue(reason.endswith(
                        "what it fires is not followed before M3" if around is dropper
                        else "which this model does not follow"), reason)

    def test_a_hopper_or_a_dispenser_past_a_circuit_still_changing_is_unknown(self):
        """A settle stopped with its circuit still changing names every cell
        that would change again and every cell reading one: a hopper reads
        power at its six sides (``HopperBlock.checkPoweredState``, javap,
        26.3, 0-55), and a dispenser at those of its own cell and of the
        cell above it (``DispenserBlock.neighborChanged`` 0-113), so a
        hopper beside a repeater a thrown lever has just reached, or a
        dispenser under the cell that repeater powers, is unknown after
        no rounds, never the state it was written in. Settled, the hopper
        locks and the dispenser is triggered."""
        for load, at, after in (
                (HOPPER, (3, 0, 0), "minecraft:hopper[enabled=false,facing=down]"),
                ("minecraft:dispenser[facing=down,triggered=false]", (3, -1, 0),
                 "minecraft:dispenser[facing=down,triggered=true]")):
            cells = floored({O: LEVER_OFF, (1, 0, 0): dust(0, north="none", south="none"),
                             (2, 0, 0): repeater("west"), at: load})
            view = view_of(cells)
            with self.subTest(load=load):
                stopped = settle(view, list(cells), forced={O: LEVER_ON}, rounds=0)
                self.assertIsInstance(stopped.states[at], Unknown)
                self.assertEqual(stopped.states[at].reason, (
                    "does not settle in 0 rounds: a clock, or a chain longer than "
                    "that"))
                settled = settle(view, list(cells), forced={O: LEVER_ON})
                self.assertEqual(settled.states[at], BlockState.parse(after))

    def test_rest_outputs_refuses_an_output_past_15(self):
        """Five stacks of 64 ender pearls, whose stack holds 16, fill a
        hopper four times over, and the container formula reads 57
        (``container_strength``, held to the game by
        ``ContainerStrengthTests``; the game loads a stack past its size
        whole). A comparator reading it settles at 57, as
        ``Settled.outputs`` says; but written so, its ``OutputSignal`` is
        one ``stored_output`` does not judge, so ``rest_outputs`` refuses
        it, saying why in this library's own words."""
        self.assertEqual(container_strength([(64, 16)] * 5, 5), 57)
        tiles = {(-1, 0, 0): held("hopper", *[(slot, "ender_pearl", 64)
                                              for slot in range(5)])}
        cells = floored({O: comparator("west"), (-1, 0, 0): HOPPER})
        view = view_of(cells, block_entities=tiles)
        self.assertEqual(settle(view, list(cells)).outputs, ((O, 57),))
        with self.assertRaises(Refused) as caught:
            rest_outputs(view, list(cells))
        self.assertEqual([(each.cell, each.reason) for each in caught.exception.faults],
                         [(O, "the comparator at (0, 0, 0) would store OutputSignal 57 "
                              "at rest, outside 0 to 15: what reads it is not judged")])
        written = view_of({**cells, O: comparator("west", powered=True)},
                          block_entities={**tiles, O: output(57)})
        self.assertIsInstance(stored_output(written, O), Unknown)

    def test_a_view_that_keeps_a_seen_list_is_told_where_a_settle_asked(self):
        """A comparator reading a chest asks, as the game's chest rule
        does, whether a cat sits on it (``ChestBlock.isCatSittingOnChest``,
        the box above the chest, javap, 26.3). A settle asks it through the
        views it lays its cells with, and the view it was given -- keeping
        a ``seen`` list, as the probe's dispatcher's does -- is told, as it
        is when the comparator is asked alone, forced cells or none."""
        cells = floored({O: comparator("north"), (0, 0, -1): CHEST, (2, 0, 0): LEVER_ON})
        tiles = {(0, 0, -1): held("chest", (0, "stone", 64))}
        alone = _Seeing(view_of(cells, block_entities=tiles))
        self.assertEqual(comparator_output(alone, O), 1)
        self.assertEqual(set(alone.seen), {("Cat", (0, 1, -1))})
        for forced in (None, {(2, 0, 0): LEVER_OFF}):
            view = _Seeing(view_of(cells, block_entities=tiles))
            with self.subTest(forced=forced):
                self.assertEqual(settle(view, list(cells), forced=forced).outputs,
                                 ((O, 1),))
                self.assertEqual(set(view.seen), set(alone.seen))


class ReachTests(unittest.TestCase):
    """Whether a lever reaches its loads, and the twins that must not."""

    def report(self, stages):
        cells, lamps = _spine(stages)
        trial = Trial("switch", (Driver(O, _worked_lever()),), (lamps[-1],))
        return reach(view_of(cells), list(cells), [trial]), lamps[-1]

    def test_a_lever_dust_repeater_and_lamp_reach(self):
        report, lamp = self.report([("dust", 3), ("repeater", 1), ("dust", 2)])
        self.assertEqual(report.findings, ())
        self.assertEqual(report.reaches, (Reach("switch", O, lamp, True, "dark", "lit"),))
        self.assertEqual(repr(report), "<ReachReport 1 net, 1 load, 0 unreached, "
                         "0 not judged>")

    def test_the_repeater_reversed_reaches_nothing(self):
        """LampSwitch's twin: a repeater facing away from the dust takes no
        input (the game's answer to the hand case
        ``a_repeater_takes_its_input_at_its_facing``, in
        ``fixtures/redstone.json``)."""
        report, lamp = self.report([("dust", 3), ("reversed",), ("dust", 2)])
        self.assertIsInstance(report, ReachReport)
        self.assertEqual(report.findings, (Finding("unreached", "switch", lamp,
                                                   report.findings[0].reason),))
        self.assertEqual(report.findings[0].reason,
                         f"with the lever at {O} thrown the redstone lamp at {lamp} "
                         f"stays dark, as it is at rest")
        self.assertEqual(str(report.findings[0]),
                         f"net switch: {lamp}: unreached: {report.findings[0].reason}")

    def test_an_inverted_lamp_that_goes_dark_is_reached(self):
        report, lamp = self.report([("dust", 2), ("inverter",), ("dust", 2)])
        self.assertEqual(report.findings, ())
        self.assertEqual(report.reaches[0][3:], (True, "lit", "dark"))

    def test_dust_up_onto_glass_never_comes_back_down(self):
        report, lamp = self.report([("dust", 2), ("climb", "glass"), ("dust", 2)])
        self.assertEqual([each.kind for each in report.findings], ["unreached"])
        report, lamp = self.report([("dust", 2), ("climb", "stone"), ("dust", 2)])
        self.assertEqual(report.findings, ())

    def test_each_kind_of_load_is_read_by_its_own_reading(self):
        """Dust and a repeater read powered or unpowered, a redstone torch
        and a lamp lit or dark, each at rest and with the lever thrown, and
        a load is reached wherever its reading changes."""
        cells, lamps = _spine([("dust", 2), ("repeater", 1), ("dust", 2),
                               ("inverter",), ("dust", 1)])
        loads = ((1, 0, 0), (3, 0, 0), (7, 0, 0), (8, 0, 0), lamps[-1])
        trial = Trial("switch", (Driver(O, _worked_lever()),), loads)
        report = reach(view_of(cells), list(cells), [trial])
        self.assertEqual(report.findings, ())
        self.assertEqual([each[2:] for each in report.reaches], [
            ((1, 0, 0), True, "unpowered", "powered"),
            ((3, 0, 0), True, "unpowered", "powered"),
            ((7, 0, 0), True, "lit", "dark"),
            ((8, 0, 0), True, "powered", "unpowered"),
            ((9, 0, 0), True, "lit", "dark")])

    def test_a_hand_throws_a_lever_and_nothing_else(self):
        self.assertEqual(worked("minecraft:lever[face=floor,facing=east,powered=false]"),
                         BlockState.parse("minecraft:lever[face=floor,facing=east,"
                                          "powered=true]"))
        self.assertEqual(worked(_worked_lever()), BlockState.parse(LEVER_OFF))
        for block in ("minecraft:stone_button", "minecraft:stone_pressure_plate", STONE):
            with self.subTest(block=block):
                with self.assertRaises(NBTError) as caught:
                    worked(block)
                self.assertIn("only to a lever", str(caught.exception))
        with self.assertRaises(NBTError) as caught:
            worked("minecraft:stone_button")
        self.assertIn("a stone button", str(caught.exception))

    def test_the_twin_is_unreached_in_the_writers_form(self):
        """``unreached``: plain triples of world cells, a lever thrown for
        each source, and what cannot be tried named, never dropped."""
        cells, lamps = _spine([("dust", 3), ("reversed",), ("dust", 2)])
        lamp = lamps[-1]
        view = view_of(cells)
        self.assertEqual([(each.kind, each.cell) for each in
                          unreached(view, [("switch", [O], [lamp])], cells=list(cells))],
                         [("unreached", lamp)])
        cells, lamps = _spine([("dust", 3), ("repeater", 1), ("dust", 2)])
        view = view_of(cells)
        self.assertEqual(unreached(view, [("switch", [O], [lamps[-1]])], cells=list(cells)),
                         [])
        # A button can be pressed by no rule here, and dust can be read but
        # stone cannot: each is named, and nothing is dropped.
        button = "minecraft:stone_button[face=floor,facing=north,powered=false]"
        cells = {**cells, (1, 0, 1): STONE, (1, 1, 1): button}
        found = unreached(view_of(cells), [("switch", [O, (1, 1, 1)], [lamps[-1], (1, 0, 1)])],
                          cells=list(cells))
        self.assertEqual([(each.kind, each.cell) for each in found], [
            ("unjudged", (1, 0, 1)), ("unjudged", (1, 1, 1))])
        self.assertIn("no reading for a stone", found[0].reason)
        self.assertIn("a stone button", found[1].reason)
        # On the twin, the lamp the lever misses is not called unreached
        # while a source that could not be thrown might reach it.
        cells, lamps = _spine([("dust", 3), ("reversed",), ("dust", 2)])
        cells = {**cells, (1, 0, 1): STONE, (1, 1, 1): button}
        found = unreached(view_of(cells), [("switch", [O, (1, 1, 1)], [lamps[-1]])],
                          cells=list(cells))
        self.assertEqual([(each.kind, each.cell) for each in found], [
            ("unjudged", (1, 1, 1)), ("unjudged", lamps[-1])])
        self.assertIn("could not be thrown here", found[1].reason)
        # With no lever at all, every sink is named and none unreached.
        found = unreached(view_of(cells), [("switch", [(1, 1, 1)], [lamps[-1]])],
                          cells=list(cells))
        self.assertEqual([each.kind for each in found], ["unjudged", "unjudged"])

    def test_the_report_says_what_it_found_and_ends_with_the_sentence(self):
        report, lamp = self.report([("dust", 3), ("reversed",), ("dust", 2)])
        text = report.text().splitlines()
        self.assertEqual(text[0], "1 net, 1 driver, 1 load")
        self.assertIn("1 unreached:", text)
        self.assertIn("0 not judged", text)
        self.assertEqual(text[-1], "This says it sits as written. Nothing here has run it.")
        for line in text + [repr(report)] + [str(each) for each in report.findings]:
            self.assertEqual(barred_words(line), [], line)

    def test_a_lever_locking_a_hopper_reaches_it(self):
        """A hopper is read as locked or unlocked (``enabled``): written
        unlocked beside the lever, it locks once the lever is thrown
        (``HopperBlock.checkPoweredState``, javap, 26.3, 0-55)."""
        cells = floored({O: LEVER_OFF, (1, 0, 0): HOPPER})
        trial = Trial("lock", (Driver(O, _worked_lever()),), ((1, 0, 0),))
        report = reach(view_of(cells), list(cells), [trial])
        self.assertEqual(report.reaches, (Reach("lock", O, (1, 0, 0), True, "unlocked",
                                                "locked"),))
        self.assertEqual(report.findings, ())
        self.assertEqual(unreached(view_of(cells), [("lock", [O], [(1, 0, 0)])],
                                   cells=list(cells)), [])

    def test_a_reversed_comparator_reaches_nothing(self):
        """A comparator facing the dust reads it (its facing is its input
        side) and lights the lamp past it at the output it settles at; turned
        round it reads the lamp, which gives it nothing, and neither it nor
        the lamp changes -- unreached, as the reversed repeater is. A
        comparator is read as powered or not."""
        for facing, reached, rest, active in (("west", True, ("unpowered", "dark"),
                                               ("powered", "lit")),
                                              ("east", False, ("unpowered", "dark"),
                                               ("unpowered", "dark"))):
            cells = floored({O: LEVER_OFF, (1, 0, 0): dust(0, north="none", south="none"),
                             (2, 0, 0): dust(0, north="none", south="none"),
                             (3, 0, 0): comparator(facing), (4, 0, 0): LAMP})
            trial = Trial("lamp", (Driver(O, _worked_lever()),), ((3, 0, 0), (4, 0, 0)))
            report = reach(view_of(cells), list(cells), [trial])
            with self.subTest(facing=facing):
                self.assertEqual([each[3:] for each in report.reaches],
                                 [(reached, rest[0], active[0]), (reached, rest[1], active[1])])
                found = unreached(view_of(cells), [("lamp", [O], [(3, 0, 0), (4, 0, 0)])],
                                  cells=list(cells))
                self.assertEqual([(each.kind, each.cell) for each in found],
                                 [] if reached else [("unreached", (3, 0, 0)),
                                                     ("unreached", (4, 0, 0))])
        self.assertEqual(found[0].reason, "with the lever at (0, 0, 0) thrown the "
                         "comparator at (3, 0, 0) stays unpowered, as it is at rest")

    def test_a_dropper_is_read_as_triggered_and_its_firing_is_named(self):
        """A dropper or a dispenser is read as triggered or not: thrown, the
        lever fires it, and what it fires is named as not followed."""
        for name in ("dropper", "dispenser"):
            cells = floored({O: LEVER_OFF,
                             (1, 0, 0): f"minecraft:{name}[facing=up,triggered=false]"})
            trial = Trial("fire", (Driver(O, _worked_lever()),), ((1, 0, 0),))
            report = reach(view_of(cells), list(cells), [trial])
            with self.subTest(block=name):
                self.assertEqual(report.reaches[0][3:], (True, "untriggered", "triggered"))
                self.assertEqual(report.findings, ())
                self.assertEqual([(each.cell, each.reason) for each in report.unjudged], [(
                    (1, 0, 0), f"the {name} at (1, 0, 0) fires as the circuit settles: "
                               f"what it fires is not followed before M3")])


class ItemRouteTests(unittest.TestCase):
    """Where a declared item net's items go (``item_routes``,
    ``unreached_items``): the hoppers at rest, each enabled one pushing
    into the container it faces and pulling from the one above it
    (``HopperBlockEntity.tryMoveItems``, javap, 26.3, 0-89), between the
    containers ``item_container`` finds (``getContainerAt``, 0-37). The
    circuits are built here, a line shaped as ``HopperRun`` is among them;
    which way each hopper carries is the bytecode's, and the words each
    finding says are this library's own text."""

    INTAKE, CORNER, CHEST = (0, 0, 0), (0, 0, 3), (2, 0, 3)
    NET = ("items", [INTAKE], [CHEST])
    SOURCE, HOP, SINK = (0, 0, 0), (1, 0, 0), (2, 0, 0)
    LINE = ("items", [SOURCE], [SINK])

    def run_cells(self, corner="east") -> dict:
        """The line ``HopperRun`` lays, facing south: five hoppers on a
        stone casing, three south from the intake and two east from the
        corner, into a chest."""
        cells = {(0, -1, o): STONE for o in range(4)}
        cells.update({(a, -1, 3): STONE for a in (1, 2)})
        cells.update({(0, 0, o): hopper_into("south") for o in range(3)})
        cells[self.CORNER] = hopper_into(corner)
        cells[(1, 0, 3)] = hopper_into("east")
        cells[self.CHEST] = CHEST
        return cells

    def line(self, more=None) -> dict:
        """A hopper pushing east into a hopper pushing east into a chest,
        with ``more`` laid round them."""
        return {self.SOURCE: hopper_into("east"), self.HOP: hopper_into("east"),
                self.SINK: CHEST, **(more or {})}

    @staticmethod
    def cart(x, y, z) -> TagCompound:
        return TagCompound({"id": TagString("minecraft:chest_minecart"),
                            "Pos": TagList([TagDouble(x), TagDouble(y), TagDouble(z)],
                                           element_type=TAG_DOUBLE)})

    def found(self, cells, net, *, inside=None, **kwargs) -> list:
        """``unreached_items`` over ``cells`` -- or ``inside`` of them, the
        rest standing in the world -- as ``(kind, cell)``, and the
        findings."""
        view = view_of(cells, **kwargs)
        findings = unreached_items(view, [net], cells=list(inside or cells))
        return [(each.kind, each.cell) for each in findings], findings

    def test_a_hopper_run_carries_its_items_to_its_chest(self):
        """One route, through every hopper in order, and nothing found."""
        cells = self.run_cells()
        report = item_routes(view_of(cells), list(cells), [self.NET])
        self.assertEqual(report.routes, (ItemRoute(
            "items", self.INTAKE, self.CHEST, True,
            (self.INTAKE, (0, 0, 1), (0, 0, 2), self.CORNER, (1, 0, 3), self.CHEST)),))
        self.assertEqual((report.findings, report.unjudged), ((), ()))
        self.assertEqual(self.found(cells, self.NET)[0], [])
        self.assertEqual(repr(report), "<RouteReport 1 net, 1 route, 0 unreached, "
                         "0 escapes, 0 joins, 0 stranded, 0 not judged>")

    def test_its_corner_turned_away_is_unreached_naming_it_and_strands_the_rest(self):
        """``HopperRun``'s twin: the corner faces west, where it finds no
        container, so the chest is reached from nowhere, and the four
        hoppers the items do reach hold them, leading neither to a sink nor
        out of the machine."""
        kinds, findings = self.found(self.run_cells("west"), self.NET)
        self.assertEqual(kinds, [("stranded", self.INTAKE), ("stranded", (0, 0, 1)),
                                 ("stranded", (0, 0, 2)), ("stranded", self.CORNER),
                                 ("unreached", self.CHEST)])
        self.assertEqual(findings[-1].reason, (
            "items from (0, 0, 0) reach (0, 0, 0), (0, 0, 1), (0, 0, 2), (0, 0, 3) "
            "and never the chest at (2, 0, 3): the hopper at (0, 0, 3) faces "
            "(-1, 0, 3), where it finds no container"))
        self.assertEqual(findings[3].reason, (
            "the net's items reach the hopper at (0, 0, 3) and can go on from there "
            "neither to a sink nor out of the machine"))
        report = item_routes(view_of(self.run_cells("west")), list(self.run_cells("west")),
                             [self.NET])
        self.assertEqual(report.routes, (ItemRoute("items", self.INTAKE, self.CHEST,
                                                   False, ()),))

    def test_a_lever_locking_a_hopper_of_the_line_is_named(self):
        """A powered lever beside the second hopper locks it at rest: items
        are still pushed into it, and go no further. Off, it locks
        nothing."""
        cells = {**self.run_cells(), (1, 0, 1): LEVER_ON, (1, -1, 1): STONE}
        kinds, findings = self.found(cells, self.NET)
        self.assertEqual(kinds, [("stranded", self.INTAKE), ("stranded", (0, 0, 1)),
                                 ("unreached", self.CHEST)])
        self.assertTrue(findings[-1].reason.endswith(
            "the hopper at (0, 0, 1) would carry items on, but something powers it "
            "at rest"), findings[-1].reason)
        cells[(1, 0, 1)] = "minecraft:lever[face=floor,facing=north,powered=false]"
        self.assertEqual(self.found(cells, self.NET)[0], [])

    def test_items_pushed_out_of_the_machine_escape(self):
        """A hopper under the line's second hopper pulls from it and pushes
        into a chest that is not the machine's: the items leave there."""
        cells = self.line({(1, -1, 0): hopper_into("south"), (1, -1, 1): CHEST})
        kinds, findings = self.found(cells, self.LINE, inside=[
            cell for cell in cells if cell != (1, -1, 1)])
        self.assertEqual(kinds, [("escapes", (1, -1, 0))])
        self.assertEqual(findings[0].reason, (
            "the hopper at (1, -1, 0) pushes the net's items into the chest at "
            "(1, -1, 1), which is not among the machine's cells: they leave the "
            "machine there"))

    def test_items_pulled_into_the_net_from_outside_join(self):
        """The line's second hopper pulls from a chest above it that is not
        the machine's: what it holds joins the net."""
        cells = self.line({(1, 1, 0): CHEST})
        kinds, findings = self.found(cells, self.LINE, inside=[
            cell for cell in cells if cell != (1, 1, 0)])
        self.assertEqual(kinds, [("joins", self.HOP)])
        self.assertIn("pulls items out of the chest at (1, 1, 0) above it, which is "
                      "not among the machine's cells", findings[0].reason)

    def test_a_branch_into_a_chest_of_the_machine_that_leads_nowhere_strands(self):
        """The same branch into a chest of the machine's own: the items that
        take it are held there for good, and the line still reaches its
        sink."""
        cells = self.line({(1, -1, 0): hopper_into("south"), (1, -1, 1): CHEST})
        report = item_routes(view_of(cells), list(cells), [self.LINE])
        self.assertEqual(report.routes[0].reached, True)
        self.assertEqual([(each.kind, each.cell) for each in report.findings],
                         [("stranded", (1, -1, 0)), ("stranded", (1, -1, 1))])

    def test_a_furnace_a_composter_and_an_entity_are_not_judged(self):
        """An edge into or out of a container whose slots take items by
        side, or past an entity where the game looks for a container
        entity, is not judged, and a sink only such an edge might reach is
        unjudged, never unreached -- nothing here is a fault."""
        for block, noun in (("minecraft:furnace[facing=north,lit=false]", "a furnace"),
                            ("minecraft:composter[level=3]", "a composter")):
            cells = {(0, 0, 0): hopper_into("east"), (1, 0, 0): block,
                     (1, -1, 0): hopper_into("east"), (2, -1, 0): CHEST}
            kinds, findings = self.found(cells, ("items", [(0, 0, 0)], [(2, -1, 0)]))
            with self.subTest(block=block):
                self.assertEqual(kinds, [("unjudged", (0, 0, 0)), ("unjudged", (1, -1, 0)),
                                         ("unjudged", (2, -1, 0))])
                self.assertEqual(findings[0].reason, (
                    f"the hopper at (0, 0, 0) pushes items into {noun} at (1, 0, 0), "
                    f"whose slots a route here does not follow before M3"))
                self.assertEqual(findings[1].reason, (
                    f"the hopper at (1, -1, 0) pulls items out of {noun} at (1, 0, 0) "
                    f"above it, whose slots a route here does not follow before M3"))
                self.assertTrue(findings[2].reason.startswith(
                    "whether items from (0, 0, 0) reach the chest at (2, -1, 0) cannot "
                    "be said: "), findings[2].reason)
        cells = {(0, 0, 0): HOPPER, (0, -2, 0): hopper_into("east"), (1, -2, 0): CHEST}
        kinds, findings = self.found(cells, ("items", [(0, 0, 0)], [(1, -2, 0)]),
                                     entities=[self.cart(0.5, -1.0, 0.5)])
        self.assertEqual(kinds, [("unjudged", (0, -2, 0)), ("unjudged", (0, 0, 0)),
                                 ("unjudged", (1, -2, 0))])
        self.assertIn("where the hopper at (0, 0, 0) pushes items cannot be said: an "
                      "entity stands within a block of (0, -1, 0), where the game looks "
                      "for a container entity", findings[1].reason)

    def test_a_double_chest_is_one_container(self):
        """Pushed into one half and pulled out of the other, a double chest
        carries items on, as one container (``ChestBlock.getContainer``
        with no blocked test); its halves facing two ways are two chests,
        and the one the items reach holds them."""
        right = "minecraft:chest[facing=south,type=right,waterlogged=false]"
        left = "minecraft:chest[facing=south,type=left,waterlogged=false]"
        cells = {(0, 0, 0): hopper_into("east"), (1, 0, 0): right, (2, 0, 0): left,
                 (2, -1, 0): hopper_into("east"), (3, -1, 0): CHEST}
        net = ("items", [(0, 0, 0)], [(3, -1, 0)])
        report = item_routes(view_of(cells), list(cells), [net])
        self.assertEqual(report.findings, ())
        self.assertEqual([each.path for each in report.routes],
                         [((0, 0, 0), (1, 0, 0), (2, -1, 0), (3, -1, 0))])
        self.assertEqual(item_container(view_of(cells), (2, 0, 0)),
                         ItemContainer("double", ((1, 0, 0), (2, 0, 0)), "minecraft:chest"))
        # A net whose sink is the half the hopper does not push into.
        alone = {cell: cells[cell] for cell in ((0, 0, 0), (1, 0, 0), (2, 0, 0))}
        report = item_routes(view_of(alone), list(alone), [("half", [(0, 0, 0)],
                                                            [(2, 0, 0)])])
        self.assertEqual((report.findings, [each.path for each in report.routes]),
                         ((), [((0, 0, 0), (2, 0, 0))]))
        cells[(2, 0, 0)] = "minecraft:chest[facing=north,type=left,waterlogged=false]"
        self.assertEqual(self.found(cells, net)[0],
                         [("stranded", (0, 0, 0)), ("stranded", (1, 0, 0)),
                          ("unreached", (3, -1, 0))])

    def test_what_a_hopper_finds_is_the_container_the_game_finds(self):
        """``a_hopper_pushes_into_the_container_it_faces``, worked from the
        bytecode (``getBlockContainer`` 0-94, ``getEntityContainer`` 0-90):
        a chest is a block's container, a composter is one by itself, air
        is none once the game has looked for a container entity in its
        box, and a double chest's right half comes first. A half pairs
        only with a half of its own block, of the other kind, facing its
        way; a block entity of another type, an entity there and a cell
        not read are unknown."""
        hopper = hopper_into("east")
        cases = (
            ({(1, 0, 0): CHEST}, ItemContainer("block", ((1, 0, 0),), "minecraft:chest")),
            ({(1, 0, 0): "minecraft:composter[level=3]"},
             ItemContainer("worldly", ((1, 0, 0),), "minecraft:composter")),
            ({(1, 0, 0): "minecraft:furnace[facing=north,lit=false]"},
             ItemContainer("block", ((1, 0, 0),), "minecraft:furnace")),
            ({(1, 0, 0): AIR}, ItemContainer("none", (), None)),
            ({(1, 0, 0): comparator("north")}, ItemContainer("none", (), None)),
            ({(1, 0, 0): "minecraft:chest[facing=east,type=right,waterlogged=false]",
              (1, 0, -1): "minecraft:chest[facing=east,type=left,waterlogged=false]"},
             ItemContainer("double", ((1, 0, 0), (1, 0, -1)), "minecraft:chest")),
        )
        for cells, answer in cases:
            view = _Seeing(view_of({O: hopper, **cells}))
            with self.subTest(cells=cells):
                self.assertEqual(item_container(view, (1, 0, 0)), answer)
                self.assertEqual(view.seen, [("Entity", (1, 0, 0))]
                                 if answer.kind == "none" else [])
        right = "minecraft:chest[facing=east,type=right,waterlogged=false]"
        misses = ("minecraft:trapped_chest[facing=east,type=left,waterlogged=false]",
                  "minecraft:chest[facing=east,type=single,waterlogged=false]",
                  "minecraft:chest[facing=west,type=left,waterlogged=false]",
                  "minecraft:chest[facing=east,type=right,waterlogged=false]")
        for partner in misses:
            with self.subTest(partner=partner):
                self.assertEqual(item_container(view_of({(1, 0, 0): right,
                                                         (1, 0, -1): partner}), (1, 0, 0)),
                                 ItemContainer("block", ((1, 0, 0),), "minecraft:chest"))
        foreign = item_container(view_of({(1, 0, 0): CHEST}, block_entities={
            (1, 0, 0): held("hopper")}), (1, 0, 0))
        self.assertIsInstance(foreign, Unknown)
        self.assertIn("is a minecraft:hopper", foreign.reason)
        near = item_container(view_of({(1, 0, 0): AIR}, entities=[self.cart(1.5, 0.0, 0.5)]),
                              (1, 0, 0))
        self.assertIsInstance(near, Unknown)
        self.assertIn("where the game looks for a container entity", near.reason)
        self.assertIsInstance(item_container(view_of({}, elsewhere=None), (1, 0, 0)), Unknown)

    def test_a_block_entity_in_a_chunk_not_read_is_not_taken_for_a_fresh_one(self):
        """A plan written by a set (``paste=False``) keeps the world's block
        entity under a container it lays, so where the chunk there is not
        generated what is stored there is not read: what a hopper finds is
        unknown, in the words the view's ``block_entity_why`` gives (this
        library's own text), never the fresh, empty one the game makes where
        none is stored -- and so is a double chest whose other half stands
        so, since the game reads that half's block entity as the chest's own
        (``ChestBlock.getContainer``, javap, 26.3, 0-27). A paste clears the
        world's block entity wherever it writes, so the same chests pasted
        hold fresh ones wherever they stand, and are the containers they
        are: a chest alone, and two halves, the ``RIGHT`` one first."""
        folder = tempfile.mkdtemp(prefix="redstone-routes-")
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        make_save(folder, [(0, 0)])
        save = MinecraftSave.load(folder)
        far = (17, 64, 5)
        set_far = PlanView.over(save, overlay={far: CHEST}, paste=False)
        why = set_far.block_entity_why(far)
        self.assertIn("chunk (1, 0) is not generated", why)
        found = item_container(set_far, far)
        self.assertIsInstance(found, Unknown)
        self.assertEqual((found.reasons, found.cells), ((why,), (far,)))
        self.assertEqual(item_container(PlanView.over(save, overlay={far: CHEST}), far),
                         ItemContainer("block", (far,), "minecraft:chest"))
        # Two halves across the chunk border: the left one in the chunk that
        # was read, the right one -- which comes first -- in the one that
        # was not.
        left, right = (15, 64, 5), (16, 64, 5)
        halves = {left: "minecraft:chest[facing=north,type=left,waterlogged=false]",
                  right: "minecraft:chest[facing=north,type=right,waterlogged=false]"}
        set_both = PlanView.over(save, overlay=halves, paste=False)
        self.assertIsNone(set_both.block_entity_why(left))
        unread = set_both.block_entity_why(right)
        self.assertIn("chunk (1, 0) is not generated", unread)
        pasted_both = PlanView.over(save, overlay=halves)
        for cell in (left, right):
            with self.subTest(cell=cell):
                found = item_container(set_both, cell)
                self.assertIsInstance(found, Unknown)
                self.assertEqual((found.reasons, found.cells), ((unread,), (right,)))
                self.assertEqual(item_container(pasted_both, cell),
                                 ItemContainer("double", (right, left), "minecraft:chest"))

    def test_a_source_or_a_sink_holding_no_container_a_route_runs_through(self):
        """A furnace's slots are sided and stone holds nothing: a net from
        or to either is unreached, saying what it holds."""
        cells = {(0, 0, 0): "minecraft:furnace[facing=north,lit=false]",
                 (0, -1, 0): hopper_into("east"), (1, -1, 0): STONE}
        kinds, findings = self.found(cells, ("items", [(0, 0, 0)], [(1, -1, 0)]))
        self.assertEqual(kinds, [("unreached", (0, 0, 0)), ("unreached", (1, -1, 0))])
        self.assertEqual(findings[0].reason, (
            "the source at (0, 0, 0) holds a furnace, and a route here runs through "
            "a hopper, a chest, a barrel, a dispenser or a dropper alone"))
        self.assertIn("the sink at (1, -1, 0) holds a stone", findings[1].reason)
        cells = {(0, 0, 0): "minecraft:furnace[facing=north,lit=false]", (1, 0, 0): CHEST}
        kinds, findings = self.found(cells, ("items", [(0, 0, 0)], [(1, 0, 0)]))
        self.assertEqual(kinds, [("unreached", (0, 0, 0)), ("unreached", (1, 0, 0))])
        self.assertIn("no source of the net holds a container a route here runs from",
                      findings[1].reason)

    def test_a_net_is_named_triples_among_the_cells(self):
        cells = self.line()
        view = view_of(cells)
        outside = "(9, 9, 9) is not among the cells"
        for nets, words in (([("n", [(9, 9, 9)], [self.SINK])], outside),
                            ([("n", [self.SOURCE], [(9, 9, 9)])], outside),
                            ([("n", [self.SOURCE])], "is not a net"),
                            ([("n", [self.SOURCE], [self.SINK]), ("n", [self.SOURCE], [])],
                             "two nets are named 'n'")):
            for function in (lambda: item_routes(view, list(cells), nets),
                             lambda: unreached_items(view, nets, cells=list(cells))):
                with self.subTest(nets=nets):
                    with self.assertRaises(NBTError) as caught:
                        function()
                    self.assertIn(words, str(caught.exception))
        with self.assertRaises(NBTError):
            item_container(view, (0, 0))

    def test_a_net_with_no_source_or_no_sink_is_named_not_judged(self):
        """With no sink, where the items go is not judged -- nothing is
        called stranded for want of a sink nobody declared; with no
        source, whether any reach the sink is not judged."""
        cells = self.line()
        self.assertEqual(self.found(cells, ("n", [self.SOURCE], []))[0],
                         [("unjudged", self.SOURCE)])
        kinds, findings = self.found(cells, ("n", [], [self.SINK]))
        self.assertEqual(kinds, [("unjudged", self.SINK)])
        self.assertIn("the net has no source", findings[0].reason)

    def test_the_report_says_what_it_found_and_ends_with_the_sentence(self):
        cells = self.run_cells("west")
        report = item_routes(view_of(cells), list(cells), [self.NET])
        self.assertIsInstance(report, RouteReport)
        text = report.text().splitlines()
        self.assertEqual(text[:2], ["1 net, 1 source, 1 sink",
                                    "  net items: from (0, 0, 0) to (2, 0, 3): not reached"])
        for line in ("1 unreached:", "0 escapes", "0 joins", "4 stranded:", "0 not judged"):
            self.assertIn(line, text)
        self.assertEqual(text[-1], "This says it sits as written. Nothing here has run it.")
        self.assertEqual(repr(report), "<RouteReport 1 net, 1 route, 1 unreached, 0 escapes, "
                         "0 joins, 4 stranded, 0 not judged>")
        reached = item_routes(view_of(self.run_cells()), list(self.run_cells()), [self.NET])
        for line in (text + reached.text().splitlines() + [repr(report)]
                     + [str(each) for each in report.findings]):
            self.assertEqual(barred_words(line), [], line)

    def test_a_hopper_off_the_net_neither_escapes_nor_joins(self):
        """Only a hopper the net's items reach carries them out of the
        machine, and only one on the net -- reached, or leading to a sink
        -- lets items into it. Two hoppers of the machine beside the line,
        one pushing into a chest that is not the machine's and one pulling
        out of one above it, are nothing to the line; to a net that starts
        at each, the one escapes and the other joins."""
        cells = self.line({(5, 0, 0): hopper_into("east"), (6, 0, 0): CHEST,
                           (5, 0, 3): HOPPER, (5, 1, 3): CHEST})
        inside = [cell for cell in cells if cell not in ((6, 0, 0), (5, 1, 3))]
        nets = [self.LINE, ("out", [(5, 0, 0)], [self.SINK]),
                ("in", [(5, 0, 3)], [self.SINK])]
        findings = unreached_items(view_of(cells), nets, cells=inside)
        self.assertEqual([(each.net, each.kind, each.cell) for each in findings], [
            ("in", "unreached", self.SINK), ("in", "joins", (5, 0, 3)),
            ("in", "stranded", (5, 0, 3)),
            ("out", "unreached", self.SINK), ("out", "escapes", (5, 0, 0))])

    def test_a_locked_hopper_under_a_container_the_items_reach_is_named(self):
        """Items in the source chest go no further: the hopper under it,
        which would pull them out and push them into the sink, is locked by
        a lever beside it, and the sink's finding names it though the items
        never reach the hopper itself. With the lever off, they reach the
        sink."""
        cells = floored({(0, 1, 0): CHEST, O: hopper_into("east"), (1, 0, 0): CHEST,
                         (-1, 0, 0): LEVER_ON})
        net = ("items", [(0, 1, 0)], [(1, 0, 0)])
        kinds, findings = self.found(cells, net)
        self.assertEqual(kinds, [("stranded", (0, 1, 0)), ("unreached", (1, 0, 0))])
        self.assertEqual(findings[-1].reason, (
            "items from (0, 1, 0) reach (0, 1, 0) and never the chest at (1, 0, 0): "
            "the hopper at (0, 0, 0) would carry items on, but something powers it "
            "at rest"))
        cells[(-1, 0, 0)] = "minecraft:lever[face=floor,facing=north,powered=false]"
        self.assertEqual(self.found(cells, net)[0], [])

    def test_an_edge_not_judged_out_of_a_container_the_items_reach_is_named(self):
        """A hopper under the line's chest whose lock cannot be said -- a
        trapped chest beside it gives a signal that reads its block entity
        -- may pull the net's items out of that chest, though no edge
        judged brings them to the hopper: it is named not judged, and the
        line still reaches its sink."""
        cells = self.line({(2, -1, 0): HOPPER, (3, -1, 0): TRAPPED})
        report = item_routes(view_of(cells), list(cells), [self.LINE])
        self.assertIs(report.routes[0].reached, True)
        self.assertEqual([(each.kind, each.cell) for each in report.findings],
                         [("unjudged", (2, -1, 0))])
        self.assertTrue(report.findings[0].reason.startswith(
            "whether the hopper at (2, -1, 0) is locked at rest cannot be said: "),
            report.findings[0].reason)

    def test_a_sink_only_a_source_not_read_could_reach_is_not_judged(self):
        """Where the one source cannot be read, whether its items reach the
        sink cannot be said either: the sink is named not judged, never
        unreached."""
        view = view_of({self.SINK: CHEST}, elsewhere=None)
        findings = unreached_items(view, [self.LINE], cells=[self.SOURCE, self.SINK])
        self.assertEqual([(each.kind, each.cell) for each in findings],
                         [("unjudged", self.SOURCE), ("unjudged", self.SINK)])
        self.assertEqual(findings[1].reason, (
            "no source of the net holds a container a route here runs from, so no "
            "items reach the chest at (2, 0, 0)"))

    def test_every_source_against_every_sink_is_a_route(self):
        """The report lists a route for every source against every sink, so
        a net it counts is never one it says nothing of: not reached where
        either holds no container a route runs through, and unknown where
        either cannot be read."""
        cells = {(0, 0, 0): "minecraft:furnace[facing=north,lit=false]",
                 (0, -1, 0): hopper_into("east"), (1, -1, 0): CHEST}
        report = item_routes(view_of(cells), list(cells), [("n", [(0, 0, 0)], [(1, -1, 0)])])
        self.assertEqual(report.routes, (ItemRoute("n", (0, 0, 0), (1, -1, 0), False, ()),))
        self.assertEqual(report.text().splitlines()[:2], [
            "1 net, 1 source, 1 sink", "  net n: from (0, 0, 0) to (1, -1, 0): not reached"])
        # A source not read and one holding stone, against a chest and a sink
        # not read.
        view = view_of({(2, 0, 0): CHEST, (5, 0, 0): STONE}, elsewhere=None)
        net = ("n", [(0, 0, 0), (5, 0, 0)], [(2, 0, 0), (7, 0, 0)])
        report = item_routes(view, [(0, 0, 0), (2, 0, 0), (5, 0, 0), (7, 0, 0)], [net])
        source, sink = (
            "what the source at (0, 0, 0) holds cannot be said: (0, 0, 0) is not in the "
            "plan, and a view of a plan alone reads nothing else",
            "what the sink at (7, 0, 0) holds cannot be said: (7, 0, 0) is not in the "
            "plan, and a view of a plan alone reads nothing else")
        self.assertEqual([(each.source, each.sink, each.reached if each.reached is False
                           else each.reached.reasons) for each in report.routes], [
            ((0, 0, 0), (2, 0, 0), (source,)), ((0, 0, 0), (7, 0, 0), (sink, source)),
            ((5, 0, 0), (2, 0, 0), False), ((5, 0, 0), (7, 0, 0), False)])
        self.assertEqual({(each.reached.low, each.reached.high) for each in report.routes
                          if each.reached is not False}, {(0, 1)})
        self.assertTrue(repr(report).startswith("<RouteReport 1 net, 4 routes, "))

    def test_every_block_a_route_runs_through_takes_and_gives_any_item_by_any_slot(self):
        """A route runs through a container with no slot rule only where its
        every slot takes any item a hopper pushes and gives any item a
        hopper pulls (``ROUTED_CONTAINERS``). So the block entity of every
        block whose classes hold one of those is held to what the game made
        of it, as the contents probe read it at every DataVersion
        (``fixtures/contents.json``, its kind's ``routed``): no
        ``WorldlyContainer``, and every slot taking (``canPlaceItem``) and
        giving (``canTakeItem``) each item it was asked of -- an answer the
        game could not give with no level, null, counting as neither. A
        block the game adds under one of those classes whose block entity
        is otherwise, or one the contents probe never read, fails here by
        name: routed on its classes alone, it would let a static proof call
        a broken route reached."""
        fixture = contents_cases.read_contents()
        routed, held, wrong = [], set(), []
        for name in sorted(BLOCK_IDS):
            classes = set(classes_of(name)) & set(ROUTED_CONTAINERS)
            if not classes:
                continue
            routed.append(name)
            held |= classes
            kind = (block_entity_of(name) or (None,))[0]
            answer = fixture.kinds.get(kind)
            if answer is None:
                wrong.append(f"{name}: its block entity, {kind}, is none the contents "
                             f"probe read")
                continue
            if name not in answer.blocks[max(answer.blocks)]:
                wrong.append(f"{name}: the contents probe read {kind} on other blocks")
            if not answer.routed:
                wrong.append(f"{name}: the contents probe read no route of {kind}")
            for version, facts in sorted(answer.routed.items()):
                if facts.worldly is not False or facts.takes is not True \
                        or facts.gives is not True:
                    wrong.append(f"{name} at DataVersion {version}: {facts}")
        self.assertEqual(wrong, [])
        self.assertEqual(sorted(held), sorted(ROUTED_CONTAINERS),
                         "a routed class no block of the game holds")
        self.assertLessEqual({"minecraft:hopper", "minecraft:chest", "minecraft:barrel",
                              "minecraft:dispenser", "minecraft:dropper"}, set(routed))


#: An observer facing ``facing``, stored ``powered``.
def observer(facing="north", *, powered=False):
    """An observer watching the cell on its ``facing`` side; it gives out
    of the opposite one."""
    return f"minecraft:observer[facing={facing},powered={_text(powered)}]"


def detector(power=0, *, inverted=False):
    """A daylight detector stored at ``power``, inverted or not."""
    return (f"minecraft:daylight_detector[inverted={_text(inverted)},"
            f"power={power}]")


#: What a rest report says of a daylight detector, which it names and
#: never judges.
_WORLD_WORDS = ("its power is the sky's and the clock's, read again every 20 "
                "game ticks: what it reads is the world's, which no rule here "
                "follows")


#: Dust east of a floor lever, as it rests there: a line through it, west
#: to the lever and east.
LINE = dust(0, north="none", south="none")


class SensorTests(unittest.TestCase):
    """The observer and the daylight detector at rest (``SENSOR_RESTS``):
    neither reads a signal, so neither is a family; an observer is at rest
    whatever stands round it, but for one stored powered, which nothing
    clears, and a detector's power is the world's, named and never judged.
    In a settle, an observer whose watched cell moves off its rest fires,
    and what it feeds cannot be said; a detector is a source tried at
    power 1, and ticks where its dimension has sky light: the overworld and
    the end, never the nether."""

    def test_a_table_of_their_own(self):
        """Each class the own class of one block, neither a signal reader
        (``family_of`` None, so no family), FAMILIES its fifteen classes,
        the rails' the last two, and no class or word in two of the four
        tables."""
        found = {}
        for name in sorted(BLOCK_IDS):
            chain = classes_of(name)
            if chain and chain[0] in SENSOR_RESTS:
                found.setdefault(chain[0], []).append(name)
        self.assertEqual(found, {"ObserverBlock": ["minecraft:observer"],
                                 "DaylightDetectorBlock": ["minecraft:daylight_detector"]})
        self.assertEqual(dict(SENSOR_RESTS), {"ObserverBlock": "observer",
                                              "DaylightDetectorBlock": "daylight detector"})
        self.assertIsInstance(SENSOR_RESTS, MappingProxyType)
        with self.assertRaises(TypeError):
            SENSOR_RESTS["ObserverBlock"] = "dust"
        for name in ("minecraft:observer", "minecraft:daylight_detector"):
            self.assertIsNone(family_of(name), name)
        self.assertEqual(len(FAMILIES), 15)
        self.assertEqual(len(set(FAMILIES.values())), 15)
        self.assertEqual(list(FAMILIES)[-2:], ["PoweredRailBlock", "RailBlock"])
        tables = (FAMILIES, CONTAINER_RESTS, ARM_RESTS, SENSOR_RESTS)
        classes = [key for table in tables for key in table]
        words = [word for table in tables for word in set(table.values())]
        self.assertEqual(len(classes), len(set(classes)))
        self.assertEqual(len(words), len(set(words)))
        for table in tables[:3]:
            self.assertEqual(set(table) & set(SENSOR_RESTS), set())
            self.assertEqual(set(table.values()) & set(SENSOR_RESTS.values()), set())
        strays = sorted(name for name in BLOCK_IDS
                        if classes_of(name) and classes_of(name)[0] not in SENSOR_RESTS
                        and set(classes_of(name)) & set(SENSOR_RESTS))
        self.assertEqual(strays, [])
        self.assertIn("SENSOR_RESTS", redstone.__all__)
        self.assertIn("other_reading", redstone.__all__)

    def test_both_are_counted_last_and_a_report_of_none_reads_as_it_did(self):
        self.assertEqual(redstone._COUNTED[-2:], (
            ("observer", "observer", "observers"),
            ("daylight detector", "daylight detector", "daylight detectors")))
        self.assertEqual(redstone._NONE_COUNTED,
                         "no dust, repeater, redstone torch, lamp, lever, "
                         "comparator, hopper, dispenser, dropper, chest, barrel, "
                         "furnace, smoker or blast furnace")
        cells = floored({O: observer("up"), (2, 0, 0): observer("east"),
                         (4, 0, 0): detector(3)})
        text = rest_state(view_of(cells)).text().splitlines()
        self.assertEqual(text[0], "read 6 cells: 2 observers, 1 daylight detector; "
                                  "3 others")

    def test_every_observer_unpowered_is_at_rest_and_watches_its_face(self):
        """Every facing: no shape update and no neighbor update changes it,
        whatever stands on each side -- the watched one included, a lit
        torch, dust, a powered lever, a block of redstone, stone and air --
        and its ``watch`` is the pulse a shape update from the watched side
        would schedule, which ``at_rest`` does not read."""
        around = (STONE, AIR, TORCH, dust(15), BLOCK, LEVER_ON, LAMP_LIT,
                  observer("up", powered=True))
        for facing in SIDES:
            for side in SIDES:
                for neighbor in around:
                    with self.subTest(facing=facing, side=side, neighbor=neighbor):
                        cells = {O: observer(facing), redstone.STEP[side]: neighbor}
                        view = view_of(cells)
                        found = next_update(view, O)
                        self.assertIsInstance(found, Update)
                        self.assertEqual(
                            (found.shape, found.neighbor, found.after, found.more,
                             found.block_entity, found.note, found.watch),
                            ((), (), view.state(O), (), (), (), ("tick", 2, "NORMAL")))
                        self.assertTrue(found.at_rest)
                        report = rest_state(view, [O])
                        self.assertEqual((report.judged, report.faults,
                                          report.unjudged), (1, (), ()))

    def test_an_observer_stored_powered_is_stuck(self):
        """Every facing, stored powered with no tick: no update changes it
        and, written into a chunk, nothing ever clears it -- only the game's
        own placing of it over another block does (``onPlace``), and its
        words say so -- so it is a fault no update makes,
        ``"stuck"``, made as ``"headless"`` is, naming the side it gives
        15 toward; it watches nothing while it is powered."""
        for facing in SIDES:
            with self.subTest(facing=facing):
                state = observer(facing, powered=True)
                view = view_of({O: state})
                found = next_update(view, O)
                self.assertEqual((found.shape, found.neighbor, found.after,
                                  found.watch), ((), (), view.state(O), ()))
                self.assertTrue(found.at_rest)
                self.assertEqual(found.note[:2], ("stuck", O))
                words = (f"is stored powered with no tick to clear it: no update "
                         f"turns it off, so, written into a chunk, it gives 15 "
                         f"out of its back toward {OPPOSITE[facing]} for good "
                         f"(only the game's own placing of it over another "
                         f"block clears it, ObserverBlock.onPlace), and starts "
                         f"no pulse while it is powered")
                self.assertEqual(found.note[2], words)
                report = rest_state(view)
                self.assertEqual(report.faults, (RestFault(
                    O, BlockState.parse(state), "stuck", (), BlockState.parse(state),
                    "", 0, words),))
                self.assertEqual(str(report.faults[0]), f"{O} {state}: {words}")
                held = rest_state(view, intended=[O])
                self.assertEqual((held.faults, len(held.intended)), ((), 1))
                # It gives 15 out of its back, strong and weak, and nothing
                # elsewhere: the generated facts, which every signal reads.
                for side in SIDES:
                    given = 15 if side == OPPOSITE[facing] else 0
                    self.assertEqual(emission(view, O, side), given)
                    self.assertEqual(strong(view, O, side), given)

    def test_the_default_watch_is_nothing(self):
        """Every other rule's update watches nothing: the field is
        defaulted last, so every update made before it reads as it did."""
        self.assertEqual(Update._fields[-1], "watch")
        self.assertEqual(Update._field_defaults["watch"], ())
        for state in (LAMP, LEVER_ON, comparator("north"), HOPPER, CHEST,
                      piston_of("east"), detector(4)):
            with self.subTest(state=state):
                found = next_update(view_of(floored({O: state})), O)
                self.assertEqual(found.watch, ())

    def test_every_detector_is_named_never_judged(self):
        """Inverted or not, at every power: no update changes it, and a
        rest report names it under not judged, its power the world's --
        never a fault, never judged, never passed over."""
        for inverted in (False, True):
            for power in range(16):
                state = detector(power, inverted=inverted)
                with self.subTest(state=state):
                    cells = {O: state, (0, 1, 0): dust(15), (1, 0, 0): LEVER_ON,
                             (-1, 0, 0): STONE}
                    view = view_of(cells)
                    found = next_update(view, O)
                    self.assertEqual((found.shape, found.neighbor, found.after,
                                      found.block_entity, found.watch),
                                     ((), (), view.state(O), (), ()))
                    self.assertTrue(found.at_rest)
                    self.assertEqual(found.note, ("world", O, _WORLD_WORDS))
                    report = rest_state(view, [O])
                    self.assertEqual((report.judged, report.faults, report.intended,
                                      report.jammed),
                                     (0, (), (), ()))
                    self.assertEqual(report.unjudged, (Unjudged(
                        O, BlockState.parse(state), _WORLD_WORDS),))
                    self.assertEqual(rest_state(view, [O], intended=[O]).unjudged,
                                     report.unjudged)
                    # Its signal is its power, weak, to all six sides.
                    for side in SIDES:
                        self.assertEqual(emission(view, O, side), power)
                        self.assertEqual(strong(view, O, side), 0)

    def test_both_stand_anywhere(self):
        """``survives`` answers both by their generated footing, ``()``, the
        game's ``canSurvive`` (neither overrides it): every observer, facing
        and powered, and every detector, inverted and at every power, stands
        over air and with nothing read round it."""
        states = [observer(facing, powered=powered)
                  for facing in SIDES for powered in (False, True)]
        states += [detector(power, inverted=inverted)
                   for inverted in (False, True) for power in range(16)]
        for state in states:
            with self.subTest(state=state):
                parsed = BlockState.parse(state)
                self.assertEqual(footing(parsed.name, dict(parsed.properties)), ())
                self.assertIs(survives(view_of({O: state}), O), True)
                self.assertIs(survives(view_of({O: state}, elsewhere=None), O), True)
                self.assertIs(survives(view_of(floored({O: state})), O), True)

    def test_a_detector_ticks_where_its_dimension_has_sky_light(self):
        folder = tempfile.mkdtemp(prefix="redstone-sky-")
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        make_save(folder, [(0, 0)])
        for name in ("the_nether", "the_end"):
            os.makedirs(os.path.join(folder, "dimensions", "minecraft", name,
                                     "region"))
        save = MinecraftSave.load(folder)
        cell = (3, 64, 3)
        plan = {cell: detector(7, inverted=True)}
        for dimension, ticks in (("minecraft:overworld", True),
                                 ("minecraft:the_nether", False),
                                 ("minecraft:the_end", True)):
            with self.subTest(dimension=dimension):
                view = PlanView.over(save, overlay=plan, dimension=dimension)
                self.assertEqual(view.dimension, dimension)
                self.assertIs(ticker(view, cell), ticks)
        # A plan alone reads no dimension.
        answer = ticker(view_of({O: detector()}), O)
        self.assertIsInstance(answer, Unknown)
        self.assertEqual((answer.low, answer.high, answer.cells), (0, 1, (O,)))
        self.assertIn("this view reads no dimension", answer.reason)
        # A dimension a data pack adds has a type of its own, not read.
        view = PlanView.over(save, overlay=plan)
        with mock.patch.object(PlanView, "dimension", new_callable=mock.PropertyMock,
                               return_value="heaton:sky"):
            answer = ticker(view, cell)
        self.assertIsInstance(answer, Unknown)
        self.assertEqual((answer.low, answer.high, answer.cells), (0, 1, (cell,)))
        self.assertIn("heaton:sky is no vanilla dimension", answer.reason)
        # An observer has no block entity, and no ticker to ask of it.
        with self.assertRaises(NBTError) as caught:
            ticker(view_of({O: observer()}), O)
        self.assertIn("or a daylight detector", str(caught.exception))

    def test_a_detector_is_tried_at_its_other_reading(self):
        """At power 0 it is tried at 1, the weakest night, and at any other
        power at 0; inverted or not, as it is. No other block has one."""
        for inverted in (False, True):
            for power in range(16):
                with self.subTest(inverted=inverted, power=power):
                    other = other_reading(detector(power, inverted=inverted))
                    self.assertEqual(other, BlockState.parse(
                        detector(1 if power == 0 else 0, inverted=inverted)))
        self.assertEqual(other_reading(BlockState.parse("minecraft:daylight_detector")),
                         BlockState.parse(detector(1)))
        for state in (LEVER_ON, observer(), STONE):
            with self.subTest(state=state):
                with self.assertRaises(NBTError) as caught:
                    other_reading(state)
                self.assertIn("only of a daylight detector", str(caught.exception))
        with self.assertRaises(NBTError):
            worked(detector(0))

    def test_a_detector_source_reaches_a_load_power_1_reaches(self):
        """A detector at 0 by dust and a lamp: tried at power 1, the dust
        beside it lights the lamp, so the lamp is reached; a lamp two dust
        away is not, power 1 falling to 0 on the way, so it is unreached --
        a rule stands its loads beside the detector or binarizes."""
        near = floored({O: detector(0, inverted=True), (1, 0, 0): dust(0),
                        (2, 0, 0): LAMP})
        self.assertEqual(unreached(view_of(near), [("night", [O], [(2, 0, 0)])],
                                   cells=list(near)), [])
        far = floored({O: detector(0, inverted=True), (1, 0, 0): dust(0),
                       (2, 0, 0): dust(0), (3, 0, 0): LAMP})
        found = unreached(view_of(far), [("night", [O], [(3, 0, 0)])],
                          cells=list(far))
        self.assertEqual([(each.kind, each.cell) for each in found],
                         [("unreached", (3, 0, 0))])
        self.assertIn("the daylight detector at (0, 0, 0)", found[0].reason)
        # Written at 15 it is tried at 0: the lamp beside it goes dark.
        lit = floored({O: detector(15), (1, 0, 0): dust(15), (2, 0, 0): LAMP_LIT})
        self.assertEqual(unreached(view_of(lit), [("day", [O], [(2, 0, 0)])],
                                   cells=list(lit)), [])
        # A button is still no source a rule here throws.
        button = floored({O: BUTTON, (1, 0, 0): dust(0), (2, 0, 0): LAMP})
        found = unreached(view_of(button), [("press", [O], [(2, 0, 0)])],
                          cells=list(button))
        self.assertEqual(found[0].kind, "unjudged")
        self.assertIn("only to a lever, and a daylight detector is tried at its "
                      "other reading", found[0].reason)

    def observer_line(self, watched_cell_state):
        """A floor lever at the origin, dust east of it, an observer at
        ``x = 2`` facing west watching that dust, and a lamp east of the
        observer, behind it: ``watched_cell_state`` in the dust's cell."""
        return floored({O: LEVER_OFF, (1, 0, 0): watched_cell_state,
                        (2, 0, 0): observer("west"), (3, 0, 0): LAMP})

    def test_a_load_an_observer_feeds_is_unjudged_when_what_it_watches_changes(self):
        """The lever thrown, the dust the observer watches changes power: it
        fires, and a pulse is play, so the lamp behind it is unjudged --
        never unreached and never reached -- and the observer is named."""
        cells = self.observer_line(LINE)
        view = view_of(cells)
        self.assertEqual(rest_state(view).faults, ())
        found = unreached(view, [("watch", [O], [(3, 0, 0)])], cells=list(cells))
        self.assertEqual([(each.kind, each.cell) for each in found],
                         [("unjudged", (3, 0, 0))])
        self.assertIn("the observer at (2, 0, 0) watches (1, 0, 0), which changes "
                      "as the circuit settles: it fires, and a pulse is play, "
                      "which nothing here follows", found[0].reason)
        thrown = settle(view, list(cells), forced={O: worked(cells[O])})
        self.assertIsInstance(thrown.states[(3, 0, 0)], Unknown)
        self.assertIn((2, 0, 0), [each.cell for each in thrown.unjudged])
        lamp = thrown.states[(3, 0, 0)]
        self.assertEqual(lamp.cells, ((1, 0, 0), (2, 0, 0)))
        # At rest nothing changes, so nothing fires: the lamp settles dark.
        rest = settle(view, list(cells))
        self.assertEqual(rest.states[(3, 0, 0)], BlockState.parse(LAMP))
        self.assertNotIn((2, 0, 0), [each.cell for each in rest.unjudged])

    def test_an_observer_watching_the_driver_itself_fires(self):
        """Watching the lever, a cell held at a state, the observer fires
        from the first round."""
        cells = floored({O: LEVER_OFF, (1, 0, 0): observer("west"),
                         (2, 0, 0): LAMP})
        found = unreached(view_of(cells), [("watch", [O], [(2, 0, 0)])],
                          cells=list(cells))
        self.assertEqual([(each.kind, each.cell) for each in found],
                         [("unjudged", (2, 0, 0))])
        self.assertIn("the observer at (1, 0, 0) watches (0, 0, 0)", found[0].reason)

    def test_an_observer_whose_watched_cell_stands_feeds_a_known_0(self):
        """Watching stone that nothing changes, the observer gives 0 out of
        its back: a lamp there is unreached by a lever whose dust runs into
        the observer's side -- a known answer, not a guess."""
        cells = floored({O: LEVER_OFF, (1, 0, 0): LINE, (2, 0, 0): observer("north"),
                         (2, 0, -1): STONE, (2, 0, 1): LAMP})
        view = view_of(cells)
        self.assertEqual(rest_state(view).faults, ())
        found = unreached(view, [("watch", [O], [(2, 0, 1)])], cells=list(cells))
        self.assertEqual([(each.kind, each.cell) for each in found],
                         [("unreached", (2, 0, 1))])
        thrown = settle(view, list(cells), forced={O: worked(cells[O])})
        self.assertEqual(thrown.states[(2, 0, 1)], BlockState.parse(LAMP))
        self.assertNotIn((2, 0, 0), [each.cell for each in thrown.unjudged])

    def test_a_watched_cell_whose_state_cannot_be_said_fires_unknown(self):
        """The observer watches dust that would break -- an unknown from
        the first round -- so whether it fires cannot be said."""
        cells = self.observer_line(LINE)
        del cells[(1, -1, 0)]
        found = settle(view_of(cells), list(cells))
        named = {each.cell: each.reason for each in found.unjudged}
        self.assertIn("whose state as the circuit settles cannot be said",
                      named[(2, 0, 0)])
        self.assertIsInstance(found.states[(3, 0, 0)], Unknown)

    def test_an_observer_outside_the_cells_that_watches_a_change_is_named(self):
        cells = self.observer_line(LINE)
        inside = [cell for cell in cells if cell != (2, 0, 0)]
        thrown = settle(view_of(cells), inside, forced={O: worked(cells[O])})
        named = {each.cell: each.reason for each in thrown.unjudged}
        self.assertEqual(named[(2, 0, 0)],
                         "the observer at (2, 0, 0) watches (1, 0, 0), which "
                         "changes as the circuit settles: it fires, and a pulse "
                         "is play, which nothing here follows")

    def test_an_observer_outside_watching_stale_dust_settle_to_its_rest_is_not_named(self):
        """Bare dust among the cells and the observer watching it outside
        them: with nothing forced the dust's settling is its rest, so the
        observer is not named (and the settle does not ask itself for that
        rest again); thrown, the dust's power moves off that rest, and it
        is named."""
        cells = self.observer_line("minecraft:redstone_wire")
        inside = [cell for cell in cells if cell != (2, 0, 0)]
        view = view_of(cells)
        rest = settle(view, inside)
        self.assertIn((1, 0, 0), rest.changed)
        self.assertNotIn((2, 0, 0), [each.cell for each in rest.unjudged])
        thrown = settle(view, inside, forced={O: worked(cells[O])})
        named = {each.cell: each.reason for each in thrown.unjudged}
        self.assertEqual(named[(2, 0, 0)],
                         "the observer at (2, 0, 0) watches (1, 0, 0), which "
                         "changes as the circuit settles: it fires, and a pulse "
                         "is play, which nothing here follows")

    def test_a_stuck_observer_and_a_detector_are_named_by_a_settle(self):
        cells = floored({O: observer("east", powered=True), (-1, 0, 0): LAMP,
                         (2, 0, 0): detector(5)})
        found = settle(view_of(cells), list(cells))
        named = {each.cell: each.reason for each in found.unjudged}
        self.assertTrue(named[O].endswith("which settling does not follow"))
        self.assertTrue(named[O].startswith("is stored powered with no tick"))
        self.assertEqual(named[(2, 0, 0)], _WORLD_WORDS)
        self.assertEqual(found.states[(-1, 0, 0)], BlockState.parse(LAMP_LIT))

    def test_a_stale_watched_cell_settling_to_its_rest_fires_nothing(self):
        """Bare dust between the lever and the observer: with nothing
        forced, settling gives it its sides, which is its rest, the state
        it is written in, so the observer does not fire and the states come
        back; thrown, the dust's power moves off that rest, and it does."""
        cells = self.observer_line("minecraft:redstone_wire")
        view = view_of(cells)
        states = rest_states(view, list(cells))
        self.assertEqual(states[(1, 0, 0)], BlockState.parse(LINE))
        self.assertEqual(states[(3, 0, 0)], BlockState.parse(LAMP))
        rest = settle(view, list(cells))
        self.assertNotIn((2, 0, 0), [each.cell for each in rest.unjudged])
        found = unreached(view, [("watch", [O], [(3, 0, 0)])], cells=list(cells))
        self.assertEqual([(each.kind, each.cell) for each in found],
                         [("unjudged", (3, 0, 0))])
        self.assertIn("the observer at (2, 0, 0) watches (1, 0, 0), which changes",
                      found[0].reason)

    def test_a_trial_judges_a_watched_cell_against_its_rest_not_as_laid(self):
        """Bare dust beside bare dust, an observer watching one, and a lever
        by a lamp nowhere near: throwing the lever moves no watched cell off
        its rest, so the lamp behind the observer is unreached, a known
        answer, though the dust settles otherwise than it was laid."""
        cells = floored({O: LEVER_OFF, (1, 0, 0): LAMP,
                         (5, 0, 0): "minecraft:redstone_wire",
                         (5, 0, 1): "minecraft:redstone_wire",
                         (6, 0, 0): observer("west"), (7, 0, 0): LAMP})
        view = view_of(cells)
        self.assertIn((5, 0, 0), settle(view, list(cells)).changed)
        found = unreached(view, [("lamp", [O], [(1, 0, 0), (7, 0, 0)])],
                          cells=list(cells))
        self.assertEqual([(each.kind, each.cell) for each in found],
                         [("unreached", (7, 0, 0))])
        thrown = settle(view, list(cells), forced={O: worked(cells[O])})
        self.assertEqual(thrown.states[(7, 0, 0)], BlockState.parse(LAMP))
        self.assertNotIn((6, 0, 0), [each.cell for each in thrown.unjudged])

    def test_a_travel_through_the_watched_cell_fires_it(self):
        """A lever-fed piston pushes stone into the air an observer watches:
        the travel is not followed, but it fires the observer, so the lamp
        behind it is unjudged."""
        cells = floored({O: LEVER_OFF, (1, 0, 0): piston_of("east"),
                         (2, 0, 0): STONE, (3, 1, 0): observer("down"),
                         (3, 2, 0): LAMP})
        view = view_of(cells)
        rest = settle(view, list(cells))
        self.assertEqual(rest.states[(3, 2, 0)], BlockState.parse(LAMP))
        thrown = settle(view, list(cells), forced={O: worked(cells[O])})
        self.assertIsInstance(thrown.states[(3, 2, 0)], Unknown)
        named = {each.cell: each.reason for each in thrown.unjudged}
        self.assertEqual(named[(3, 1, 0)],
                         "the observer at (3, 1, 0) watches (3, 0, 0), which "
                         "changes as the circuit settles: it fires, and a pulse "
                         "is play, which nothing here follows")
        found = unreached(view, [("push", [O], [(3, 2, 0)])], cells=list(cells))
        self.assertEqual([(each.kind, each.cell) for each in found],
                         [("unjudged", (3, 2, 0))])

    def test_what_a_fired_observer_feeds_outside_the_cells_is_named(self):
        """The lamp behind the observer left out of the cells: it reads the
        fired observer's unknown, so it is named, never passed as at rest."""
        cells = self.observer_line(LINE)
        inside = [cell for cell in cells if cell != (3, 0, 0)]
        thrown = settle(view_of(cells), inside, forced={O: worked(cells[O])})
        named = {each.cell: each.reason for each in thrown.unjudged}
        self.assertIn("the observer at (2, 0, 0) watches (1, 0, 0), which changes",
                      named[(3, 0, 0)])
        self.assertNotIn((3, 0, 0), [fault.cell for fault in thrown.outside])

    def test_an_observer_watching_a_cell_outside_left_not_at_rest_fires(self):
        """The lamp the observer watches left out of the cells: thrown, the
        lever leaves it to light at its next update, which fires the
        observer, so the lamp the observer feeds is unjudged, never
        unreached."""
        cells = floored({O: LEVER_OFF, (1, 0, 0): LAMP,
                         (1, 1, 0): observer("down"), (1, 2, 0): LAMP})
        inside = [O, (1, 1, 0), (1, 2, 0)]
        view = view_of(cells)
        thrown = settle(view, inside, forced={O: worked(cells[O])})
        self.assertEqual([fault.cell for fault in thrown.outside], [(1, 0, 0)])
        why = ("the observer at (1, 1, 0) watches (1, 0, 0), outside the cells, "
               "which the circuit leaves not at rest: it fires at that cell's "
               "next update, and a pulse is play, which nothing here follows")
        named = {each.cell: each.reason for each in thrown.unjudged}
        self.assertEqual(named[(1, 1, 0)], why)
        self.assertIsInstance(thrown.states[(1, 2, 0)], Unknown)
        found = unreached(view, [("watch", [O], [(1, 2, 0)])], cells=inside)
        self.assertEqual([(each.kind, each.cell) for each in found],
                         [("unjudged", (1, 2, 0))])
        self.assertIn(why, found[0].reason)
        # At rest the lever leaves the lamp dark, as it is laid: no firing.
        rest = settle(view, inside)
        self.assertEqual(rest.states[(1, 2, 0)], BlockState.parse(LAMP))
        self.assertNotIn((1, 1, 0), [each.cell for each in rest.unjudged])

    def test_a_detector_driver_is_read_never_thrown(self):
        """A finding over a detector source says it was read at its other
        reading, in both of its forms; a lever's still says thrown."""
        far = floored({O: detector(0, inverted=True), (1, 0, 0): dust(0),
                       (2, 0, 0): dust(0), (3, 0, 0): LAMP})
        found = unreached(view_of(far), [("night", [O], [(3, 0, 0)])],
                          cells=list(far))
        self.assertEqual(found[0].reason,
                         "with the daylight detector at (0, 0, 0) read at its "
                         "other reading the redstone lamp at (3, 0, 0) stays "
                         "dark, as it is at rest")
        watched = floored({O: detector(0), (1, 0, 0): observer("west"),
                           (2, 0, 0): LAMP})
        found = unreached(view_of(watched), [("night", [O], [(2, 0, 0)])],
                          cells=list(watched))
        self.assertEqual([(each.kind, each.cell) for each in found],
                         [("unjudged", (2, 0, 0))])
        self.assertTrue(found[0].reason.startswith(
            "whether reading the daylight detector at (0, 0, 0) at its other "
            "reading changes the redstone lamp at (2, 0, 0) cannot be said: "
            "the observer at (1, 0, 0) watches (0, 0, 0), which changes"),
            found[0].reason)
        lever = floored({O: LEVER_OFF, (3, 0, 0): LAMP})
        found = unreached(view_of(lever), [("hand", [O], [(3, 0, 0)])],
                          cells=list(lever))
        self.assertEqual(found[0].reason,
                         "with the lever at (0, 0, 0) thrown the redstone lamp "
                         "at (3, 0, 0) stays dark, as it is at rest")


def trapdoor(block="iron", *, facing="north", half="top", open_=False,
             powered=False, waterlogged=False) -> str:
    """A ``minecraft:<block>_trapdoor`` state: top half and dry, shut and
    unpowered unless told otherwise."""
    return (f"minecraft:{block}_trapdoor[facing={facing},half={half},"
            f"open={_text(open_)},powered={_text(powered)},"
            f"waterlogged={_text(waterlogged)}]")


class TrapdoorTests(unittest.TestCase):
    """The trapdoor, the eleventh family (``TrapDoorBlock``, javap, 26.3):
    at rest wherever its ``powered`` is what reaches it
    (``hasNeighborSignal``), whatever its ``open`` says, and otherwise set,
    in the tick of its neighbor update, to ``open`` and ``powered`` both
    what reaches it; a waterlogged one and the copper ones that are not
    waxed not judged. In a settle, what stands on, hangs on or joins a
    trapdoor the settle moves is read again with the trapdoor at its other
    open, and a cell that reads otherwise is unknown, naming it, with all
    it feeds."""

    LEVER = "minecraft:lever[face=floor,facing=north,powered=true]"
    LAMP_AT = (3, 1, 0)
    DOOR = (2, 0, 0)
    ON = (2, 1, 0)

    def judged(self, cells, at=O):
        found = next_update(view_of(cells), at)
        self.assertIsInstance(found, Update)
        return found

    def test_the_states_every_trapdoor_shows_are_the_same_open_and_shut(self):
        """The premise of the settle rule: over every state of every block
        whose classes hold ``TrapDoorBlock``, ``open`` moves no signal, no
        conducting and no join of dust, and no footing -- what moves is what
        stands on it and its faces, which the settle reads again."""
        doors = sorted(name for name in BLOCK_IDS
                       if "TrapDoorBlock" in (classes_of(name) or ()))
        self.assertEqual(len(doors), 22)
        for name in doors:
            for props in _states_of(name):
                if props["open"] != "false":
                    continue
                other = dict(props, open="true")
                shut, opened = mechanics(name, props), mechanics(name, other)
                with self.subTest(block=name, props=props):
                    self.assertEqual(
                        (shut.source, shut.weak, shut.strong, shut.connects,
                         facts(name, props).conductor),
                        (opened.source, opened.weak, opened.strong,
                         opened.connects, facts(name, other).conductor))
                    self.assertEqual((footing(name, props), footing(name, other)),
                                     ((), ()))
        # What it moves: a shut top trapdoor is a top dust stands on, an
        # open one is not.
        self.assertEqual([mechanics("minecraft:iron_trapdoor", {
            "facing": "north", "half": "top", "open": opened, "powered": "false",
            "waterlogged": "false"}).dust & 1 for opened in ("false", "true")],
            [1, 0])

    def test_beside_a_block_a_lever_powers_it_opens(self):
        found = self.judged({(1, 0, 0): STONE, (1, 1, 0): self.LEVER, O: trapdoor()})
        opened = BlockState.parse(trapdoor(open_=True, powered=True))
        self.assertEqual((found.shape, found.neighbor, found.after),
                         ((), ("set", opened), opened))
        self.assertFalse(found.at_rest)
        # Nothing powers the stone: at rest, shut.
        found = self.judged({(1, 0, 0): STONE, O: trapdoor()})
        self.assertTrue(found.at_rest)
        self.assertEqual(found.after, BlockState.parse(trapdoor()))

    def test_dust_beside_it_powers_it_only_pointing_at_it(self):
        line_x = dust(15, north="none", south="none")
        found = self.judged({(1, -1, 0): STONE, (1, 0, 0): line_x, O: trapdoor()})
        self.assertEqual(found.after, BlockState.parse(trapdoor(open_=True,
                                                                powered=True)))
        # A line along z, joined so by dust either side of it, points past it.
        line_z = dust(15, east="none", west="none")
        cells = {(1, -1, -1): STONE, (1, -1, 0): STONE, (1, -1, 1): STONE,
                 (1, 0, -1): line_z, (1, 0, 0): line_z, (1, 0, 1): line_z,
                 O: trapdoor()}
        self.assertTrue(self.judged(cells).at_rest)

    def test_dust_on_it_powers_it_from_above(self):
        found = self.judged({O: trapdoor(), (0, 1, 0): dust(15)})
        self.assertEqual(found.after, BlockState.parse(trapdoor(open_=True,
                                                                powered=True)))
        self.assertTrue(self.judged({O: trapdoor(), (0, 1, 0): dust(0)}).at_rest)

    def test_a_wooden_one_a_hand_opened_rests_open(self):
        for block in ("oak", "spruce"):
            with self.subTest(block=block):
                found = self.judged({O: trapdoor(block, open_=True)})
                self.assertTrue(found.at_rest)
                self.assertEqual(found.after, BlockState.parse(trapdoor(block,
                                                                        open_=True)))
        # Shut by hand beside a powered block, powered: at rest too.
        found = self.judged({(1, 0, 0): BLOCK, O: trapdoor("oak", powered=True)})
        self.assertTrue(found.at_rest)

    def test_powered_and_shut_or_unpowered_and_open_is_not_at_rest(self):
        """Its ``powered`` not what reaches it: set to it, ``open`` with it,
        so each comes to the other's ``open`` only where that differs."""
        found = self.judged({O: trapdoor(powered=True)})
        self.assertEqual(found.after, BlockState.parse(trapdoor()))
        self.assertFalse(found.at_rest)
        report = rest_state(view_of({O: trapdoor(powered=True)}), [O])
        self.assertEqual(report.faults[0].props, ("powered",))
        self.assertEqual(report.faults[0].reason,
                         "would set powered=false at its next neighbor update, "
                         "staying shut: nothing powers it")
        found = self.judged({(1, 0, 0): BLOCK, O: trapdoor(open_=True)})
        self.assertEqual(found.after, BlockState.parse(trapdoor(open_=True,
                                                                powered=True)))
        found = self.judged({(1, 0, 0): BLOCK, O: trapdoor()})
        self.assertEqual(found.after, BlockState.parse(trapdoor(open_=True,
                                                                powered=True)))
        report = rest_state(view_of({(1, 0, 0): BLOCK, O: trapdoor()}), [O])
        self.assertEqual((report.faults[0].props, report.faults[0].reason),
                         (("open", "powered"),
                          "would open at its next neighbor update: it is powered"))
        self.assertEqual(report.text().splitlines()[0],
                         "read 1 cell: 1 trapdoor; 0 others")

    def test_a_waterlogged_one_and_a_weathering_copper_one_are_not_judged(self):
        found = next_update(view_of({(1, 0, 0): BLOCK,
                                     O: trapdoor(waterlogged=True)}), O)
        self.assertIsInstance(found, Unjudged)
        self.assertIn("no rest rule for a waterlogged trapdoor before phase 4",
                      found.reason)
        found = next_update(view_of({O: trapdoor("copper")}), O)
        self.assertIsInstance(found, Unjudged)
        self.assertEqual(found.reason, "no rest rule for a copper trapdoor before "
                                       "phase 4")
        # A waxed one is the family's.
        self.assertTrue(self.judged({O: trapdoor("waxed_copper")}).at_rest)

    def chain(self, top):
        """A floor lever, off, beside dust along x, which points at a shut
        top trapdoor facing north (whose west face is no full face, open or
        shut) and climbs it to ``top`` standing on it where ``top`` is dust,
        a lamp east of that: the lever thrown, the trapdoor opens."""
        return {(0, -1, 0): STONE, (1, -1, 0): STONE, (2, -1, 0): STONE,
                O: LEVER_OFF, (1, 0, 0): dust(0, north="none", south="none"),
                self.DOOR: trapdoor(), self.ON: top, self.LAMP_AT: LAMP}

    def thrown(self, cells):
        return settle(view_of(cells), [cell for cell in cells if cell[1] >= 0],
                      forced={O: _worked_lever()})

    def test_dust_on_a_trapdoor_the_settle_opens_is_unknown_with_what_it_feeds(self):
        """Never power 14 and a lamp lit over an open trapdoor: what the
        game does to dust it no longer holds up is play."""
        cells = self.chain(dust(0, north="none", south="none"))
        found = self.thrown(cells)
        self.assertEqual(found.states[self.DOOR],
                         BlockState.parse(trapdoor(open_=True, powered=True)))
        self.assertEqual(found.states[(1, 0, 0)].properties["power"], "15")
        why = (f"dust at {self.ON} stands on the trapdoor at {self.DOOR}, which "
               f"opens as the circuit settles: what the game does to it then is "
               f"play, which nothing here follows")
        for cell in (self.ON, self.LAMP_AT):
            with self.subTest(cell=cell):
                self.assertIsInstance(found.states[cell], Unknown)
                self.assertEqual(found.states[cell].reason, why)
        self.assertEqual(found.states[self.ON].cells, (self.DOOR, self.ON))
        self.assertEqual(sorted(each.cell for each in found.unjudged),
                         [self.ON, self.LAMP_AT])
        self.assertEqual(barred_words(why), [])
        # The lever off: the trapdoor stays shut, and all settles as laid.
        rest = settle(view_of(cells), [cell for cell in cells if cell[1] >= 0])
        self.assertEqual(rest.unjudged, ())
        self.assertEqual(rest.changed, ())
        self.assertEqual(rest.states[self.LAMP_AT], BlockState.parse(LAMP))

    def test_a_settle_that_moves_no_trapdoor_reads_nothing_again(self):
        """With the lever off, the settle reads each dust's shape and each
        footing as often as it does with the second reading taken out;
        thrown, it reads them again."""
        cells = self.chain(dust(0, north="none", south="none"))
        asked = [cell for cell in cells if cell[1] >= 0]
        moves = []
        real = redstone._trapdoor_moves

        def spy(laid, settled):
            moves.append(real(laid, settled))
            return moves[-1]

        def reads(run, second=True) -> int:
            with mock.patch.object(redstone, "_shaped",
                                   wraps=redstone._shaped) as shaped, \
                    mock.patch.object(redstone, "_survives",
                                      wraps=redstone._survives) as footing_:
                if second:
                    run()
                else:
                    with mock.patch.object(redstone, "_shaken_by",
                                           return_value={}):
                        run()
            return shaped.call_count + footing_.call_count

        def resting():
            return settle(view_of(cells), asked)

        with mock.patch.object(redstone, "_trapdoor_moves", spy):
            self.assertEqual(reads(resting), reads(resting, second=False))
            self.assertEqual(moves, [None])
            del moves[:]
            self.assertGreater(reads(lambda: self.thrown(cells)),
                               reads(lambda: self.thrown(cells), second=False))
        self.assertIn("opens", moves)

    def test_a_repeater_a_torch_or_a_lever_on_a_trapdoor_the_settle_opens(self):
        tops = {
            "a repeater": "minecraft:repeater[delay=1,facing=west,locked=false,"
                          "powered=false]",
            "a redstone torch": TORCH,
            "a lever": "minecraft:lever[face=floor,facing=north,powered=false]",
        }
        for named, top in tops.items():
            with self.subTest(top=named):
                cells = self.chain(top)
                # The torch lights the lamp beside it at rest.
                cells[self.LAMP_AT] = LAMP_LIT if top == TORCH else LAMP
                found = self.thrown(cells)
                why = (f"{named} at {self.ON} stands on the trapdoor at "
                       f"{self.DOOR}, which opens as the circuit settles: what "
                       f"the game does to it then is play, which nothing here "
                       f"follows")
                self.assertEqual(found.states[self.ON].reason, why)
                self.assertIsInstance(found.states[self.LAMP_AT], Unknown)
                self.assertIn(why, found.states[self.LAMP_AT].reasons)
                rest = settle(view_of(cells), [cell for cell in cells if cell[1] >= 0])
                self.assertEqual((rest.unjudged, rest.changed), ((), ()))

    def test_dust_whose_join_reads_the_trapdoor_is_unknown(self):
        """Facing east, an open trapdoor's panel is its west face, whole, so
        the dust west of it climbs it ``up`` open and ``side`` shut: what it
        joins moves, and so does what it powers, the trapdoor itself."""
        cells = self.chain(dust(0, north="none", south="none"))
        cells[self.DOOR] = trapdoor(facing="east")
        found = self.thrown(cells)
        self.assertEqual(found.states[(1, 0, 0)].reason,
                         f"dust at (1, 0, 0) joins the trapdoor at {self.DOOR}, "
                         f"which opens as the circuit settles: what the game does "
                         f"to it then is play, which nothing here follows")
        for cell in (self.DOOR, self.ON, self.LAMP_AT):
            self.assertIsInstance(found.states[cell], Unknown)

    def test_a_lever_held_thrown_on_the_trapdoor_its_throw_opens_gives_unknown(self):
        """Forced on, a floor lever on a top trapdoor opens it, and the game
        drops the lever as its footing goes, however it is held: it keeps
        the state it is held at and is named, and what it gives is unknown
        -- never a lamp beside it lit."""
        lever = (0, 1, 0)
        cells = {O: trapdoor(), lever: LEVER_OFF, (1, 1, 0): LAMP, (1, 0, 0): STONE}
        view = view_of(cells)
        asked = [O, lever, (1, 1, 0)]
        found = settle(view, asked, forced={lever: _worked_lever()})
        why = (f"a lever at {lever} stands on the trapdoor at {O}, which opens "
               f"as the circuit settles: what the game does to it then is play, "
               f"which nothing here follows")
        self.assertEqual(found.states[lever], _worked_lever())
        named = {each.cell: each.reason for each in found.unjudged}
        self.assertEqual(named[lever], why)
        self.assertIsInstance(found.states[(1, 1, 0)], Unknown)
        self.assertIn(why, found.states[(1, 1, 0)].reasons)
        self.assertEqual(barred_words(why), [])
        findings = unreached(view, [("switch", [lever], [(1, 1, 0)])], cells=asked)
        self.assertEqual([(each.kind, each.cell) for each in findings],
                         [("unjudged", (1, 1, 0))])
        self.assertIn(why, findings[0].reason)
        # Not thrown: all settles as laid.
        rest = settle(view, asked)
        self.assertEqual((rest.unjudged, rest.changed), ((), ()))

    def drop_chain(self, west=False):
        """A wall lever at ``(0, -1, 0)`` on stone under dust A at
        ``(1, 0, 0)``, whose only join east is dust B on a shut top trapdoor
        at ``self.DOOR``, a lamp north of A; ``west``: dust C west of A too,
        on stone, so A keeps its line however B goes. The dust laid in the
        shapes its neighbors give it, the lever and the dust."""
        cells = {(1, -1, 0): STONE, (1, -1, -1): STONE,
                 (0, -1, 0): "minecraft:lever[face=wall,facing=west,powered=false]",
                 (1, 0, 0): dust(0, north="none", south="none"),
                 self.DOOR: trapdoor(), self.ON: dust(0, north="none", south="none"),
                 (1, 0, -1): LAMP}
        if west:
            cells[(0, -1, 0)] = STONE
            cells[(-1, -1, 0)] = STONE
            cells[(-1, 0, 0)] = "minecraft:lever[face=floor,facing=north,powered=false]"
            cells[(0, 0, 0)] = dust(0, north="none", south="none")
        lever = (-1, 0, 0) if west else (0, -1, 0)
        return cells, lever

    def test_dust_joined_to_dust_the_trapdoor_drops_is_unknown_and_so_is_its_reach(self):
        """Dust B stands on the trapdoor the lever opens, and goes; dust A,
        whose only join it was, reshapes to a cross, which points at the
        lamp north of it: the model's own rest over the cells with B gone
        says so. So A is unknown, naming B and the trapdoor, and could point
        anywhere: the lamp is unknown, never dark, and ``unreached`` says it
        cannot say rather than that it is not reached."""
        cells, lever = self.drop_chain()
        view = view_of(cells)
        asked = [cell for cell in cells if cells[cell] != STONE]
        thrown = BlockState.parse("minecraft:lever[face=wall,facing=west,powered=true]")
        found = settle(view, asked, forced={lever: thrown})
        why = (f"dust at (1, 0, 0) joins dust at {self.ON}, which stands on the "
               f"trapdoor at {self.DOOR}, which opens as the circuit settles: "
               f"what the game does to it then is play, which nothing here "
               f"follows")
        self.assertEqual(found.states[(1, 0, 0)].reason, why)
        self.assertEqual(found.states[(1, 0, 0)].cells,
                         ((1, 0, 0), self.DOOR, self.ON))
        self.assertIsInstance(found.states[(1, 0, -1)], Unknown)
        self.assertIn(why, found.states[(1, 0, -1)].reasons)
        self.assertEqual(barred_words(why), [])
        findings = unreached(view, [("switch", [lever], [(1, 0, -1)])], cells=asked)
        self.assertEqual([(each.kind, each.cell) for each in findings],
                         [("unjudged", (1, 0, -1))])
        # The premise: with B gone and the trapdoor open, A would reshape to
        # a cross and the lamp would light.
        gone = {**cells, lever: str(thrown), self.ON: "minecraft:air",
                self.DOOR: trapdoor(open_=True, powered=True),
                (1, 0, 0): dust(15, north="none", south="none")}
        report = rest_state(view_of(gone), asked)
        self.assertEqual({fault.cell for fault in report.faults},
                         {(1, 0, 0), (1, 0, -1)})
        # Not thrown: all settles as laid.
        rest = settle(view, asked)
        self.assertEqual((rest.unjudged, rest.changed), ((), ()))

    def test_dust_whose_shape_the_dropped_dust_does_not_move_stays_judged(self):
        """With dust C west of A, A is a line west to east with B or without
        it: it stays judged, and so does the lamp north of it, dark."""
        cells, lever = self.drop_chain(west=True)
        view = view_of(cells)
        asked = [cell for cell in cells if cells[cell] != STONE]
        found = settle(view, asked, forced={
            lever: BlockState.parse("minecraft:lever[face=floor,facing=north,"
                                    "powered=true]")})
        self.assertIsInstance(found.states[self.ON], Unknown)
        self.assertEqual(found.states[(1, 0, 0)].properties["power"], "14")
        self.assertEqual(found.states[(1, 0, -1)], BlockState.parse(LAMP))
        self.assertEqual([each.cell for each in found.unjudged], [self.ON])

    def test_a_trapdoor_whose_signal_cannot_be_said_may_move(self):
        cells = {(0, -1, 0): STONE, O: TRAPPED, (1, 0, 0): trapdoor(),
                 (1, 1, 0): dust(0, north="none", south="none"), (2, 1, 0): LAMP}
        found = settle(view_of(cells), [(1, 0, 0), (1, 1, 0), (2, 1, 0)])
        self.assertIsInstance(found.states[(1, 0, 0)], Unknown)
        self.assertEqual(found.states[(1, 1, 0)].reason,
                         "dust at (1, 1, 0) stands on the trapdoor at (1, 0, 0), "
                         "which may open or shut as the circuit settles: what the "
                         "game does to it then is play, which nothing here follows")
        self.assertIsInstance(found.states[(2, 1, 0)], Unknown)

    def test_an_observer_watching_a_trapdoor_the_settle_moves_fires(self):
        cells = self.chain(dust(0, north="none", south="none"))
        cells[(2, 0, 1)] = "minecraft:observer[facing=north,powered=false]"
        cells[(2, -1, 1)] = STONE
        found = self.thrown(cells)
        named = {each.cell: each.reason for each in found.unjudged}
        self.assertEqual(named[(2, 0, 1)],
                         "the observer at (2, 0, 1) watches (2, 0, 0), which "
                         "changes as the circuit settles: it fires, and a pulse "
                         "is play, which nothing here follows")

    def test_a_trapdoor_a_chain_feeds_is_unknown_where_the_rounds_run_out(self):
        """A trapdoor reads its six neighbors, as a lamp does, so where the
        rounds run out with the repeater before it still changing, the
        trapdoor it feeds is unknown too, never shut as laid."""
        cells = {(0, -1, 0): STONE, O: LEVER_OFF, (1, -1, 0): STONE,
                 (1, 0, 0): repeater("west"), self.DOOR: trapdoor()}
        view = view_of(cells)
        asked = [O, (1, 0, 0), self.DOOR]
        for rounds in (0, 1):
            with self.subTest(rounds=rounds):
                found = settle(view, asked, forced={O: _worked_lever()},
                               rounds=rounds)
                self.assertIsInstance(found.states[self.DOOR], Unknown)
                self.assertEqual(found.states[self.DOOR].reason,
                                 f"does not settle in {rounds} rounds: a clock, "
                                 f"or a chain longer than that")
        found = settle(view, asked, forced={O: _worked_lever()})
        self.assertEqual(found.states[self.DOOR],
                         BlockState.parse(trapdoor(open_=True, powered=True)))

    def test_an_observer_watching_a_lever_held_on_a_trapdoor_its_throw_opens(self):
        """The lever is held thrown, and the game drops it as its throw
        opens the trapdoor under it: whether the observer watching it
        fires cannot be said, rather than that it fires at the throw."""
        lever, watcher = (0, 1, 0), (0, 1, 1)
        cells = {O: trapdoor(), lever: LEVER_OFF, (1, 0, 0): STONE,
                 watcher: "minecraft:observer[facing=north,powered=false]",
                 (0, 0, 1): STONE}
        found = settle(view_of(cells), [O, lever, watcher],
                       forced={lever: _worked_lever()})
        named = {each.cell: each.reason for each in found.unjudged}
        self.assertEqual(named[watcher],
                         f"the observer at {watcher} watches {lever}, whose state "
                         f"as the circuit settles cannot be said: whether it "
                         f"fires cannot be said, and a pulse is play, which "
                         f"nothing here follows")

    def test_dust_a_moving_trapdoor_may_reshape_closes_a_loop(self):
        """A wall torch, dust under it and a repeater power the stone under
        dust A, which climbs to dust B on a shut top trapdoor and so opens
        it at rest. B goes as it opens, and A, a line along x while B
        stands, may reshape to a cross pointing north into the block the
        torch hangs on: what A feeds is then every side, which closes a
        loop through the torch that A's line alone does not."""
        a, wall_torch = (1, 0, 0), (1, 0, -2)
        cells = {(1, -1, 0): STONE, a: dust(15, north="none", south="none"),
                 self.DOOR: trapdoor(), self.ON: dust(14, north="none", south="none"),
                 (1, 0, -1): STONE,
                 wall_torch: "minecraft:redstone_wall_torch[facing=north,lit=true]",
                 (1, -2, -2): STONE, (1, -1, -2): dust(15, east="none", west="none"),
                 (1, -2, -1): STONE, (1, -1, -1): repeater("north", powered=True)}
        view = view_of(cells)
        asked = [cell for cell in cells if cells[cell] != STONE]
        loop = ((1, -1, -2), (1, -1, -1), wall_torch, a)
        found = settle(view, asked)
        self.assertEqual(found.loops, (loop,))
        self.assertEqual(found.states[wall_torch].reason,
                         f"a loop through {redstone._cells_words(loop)}: a clock or a "
                         f"latch, whose state depends on timing this model does "
                         f"not follow")
        # The premise: the loop is not there in A's line.
        self.assertEqual(redstone._loops(
            asked, {cell: _family(BlockState.parse(cells[cell])) for cell in asked},
            redstone._feeds(view, asked, {cell: _family(BlockState.parse(cells[cell]))
                                          for cell in asked}, {})), ())

    def test_dust_held_beside_the_trapdoor_it_opens_is_not_read_again(self):
        """A held dust keeps the state it is held at, so the trapdoor it
        opens moves no shape of its: it is not named, while the dust on
        the trapdoor is."""
        cells = {(1, -1, 0): STONE, self.DOOR: trapdoor(facing="east"),
                 (1, 0, 0): dust(0, north="none", south="none"),
                 self.ON: dust(0, north="none", south="none")}
        held = BlockState.parse(dust(15, north="none", south="none"))
        found = settle(view_of(cells), [(1, 0, 0), self.DOOR, self.ON],
                       forced={(1, 0, 0): held})
        self.assertEqual(found.states[(1, 0, 0)], held)
        self.assertEqual(found.states[self.DOOR],
                         BlockState.parse(trapdoor(facing="east", open_=True,
                                                   powered=True)))
        self.assertEqual([each.cell for each in found.unjudged], [self.ON])

    def test_a_cell_already_unknown_keeps_why_as_well(self):
        """Dust standing on nothing, whose join reads a trapdoor a lever
        opens: unknown for both reasons, neither taking the other's
        place."""
        lever = (3, 0, 0)
        cells = {self.DOOR: trapdoor(facing="east"),
                 (1, 0, 0): dust(0, north="none", south="none"),
                 self.ON: dust(0, north="none", south="none"),
                 (3, -1, 0): STONE, lever: LEVER_OFF}
        found = settle(view_of(cells), [(1, 0, 0), self.DOOR, self.ON, lever],
                       forced={lever: _worked_lever()})
        self.assertEqual(found.states[(1, 0, 0)].reasons, (
            f"dust at (1, 0, 0) joins the trapdoor at {self.DOOR}, which opens "
            f"as the circuit settles: what the game does to it then is play, "
            f"which nothing here follows",
            "would break at a shape update from down: dust needs a sturdy top "
            "or a hopper there"))

    def test_cells_that_may_drop_are_read_each_way_up_to_four(self):
        """No family's footing names two sides, so a cell beside a trapdoor
        either stands with it at its other open or does not; the rule for
        one that may or may not, a side of its footing not read, is held
        here with ``_survives`` made to say so of lamps round the
        trapdoor. Dust beside such a lamp, which joins no lamp, reads the
        same each way and stays judged while there are four; past four,
        each way is not read, and it is unknown."""
        lamps = [(-1, 0, 0), (0, 0, -1), (0, 0, 1), (1, 0, 0), (0, 1, 0)]
        line = (2, 0, 0)
        real = redstone._survives

        def unsure(view, cell, state):
            if cell in lamps and view.state(O).properties["open"] == "true":
                return Unknown("a side of its footing was not read",
                               cells=(cell,), low=0, high=1)
            return real(view, cell, state)

        # The premise: every state of every family's block names one side
        # at most.
        for name in sorted(BLOCK_IDS):
            chain = classes_of(name)
            if not chain or chain[0] not in FAMILIES:
                continue
            if FAMILIES[chain[0]] in ("powered rail", "rail"):
                # A rail stands by its own rule (``shouldBeRemoved``): a
                # rigid top under it and, on a slope, on the side it climbs
                # to -- two cells, of which a trapdoor is one at most, so
                # with the other as it is it stands or it does not.
                continue
            for props in _states_of(name):
                rule = footing(name, props)
                self.assertNotIsInstance(rule, str, (name, props))
                self.assertLessEqual(len({side for side, _kind in rule}), 1,
                                     (name, props))
        for count in (4, 5):
            with self.subTest(lamps=count):
                cells = {O: trapdoor(), (2, -1, 0): STONE, line: dust(0)}
                cells.update((cell, LAMP) for cell in lamps[:count])
                view = view_of(cells)
                kinds = {cell: _family(BlockState.parse(cells[cell]))
                         for cell in cells if cells[cell] != STONE}
                opened = BlockState.parse(trapdoor(open_=True, powered=True))
                with mock.patch.object(redstone, "_survives", unsure):
                    found = redstone._shaken_by(view, [O], {O: opened},
                                                list(kinds), kinds)
                self.assertEqual(sorted(found), sorted(lamps[:count] + [line]
                                                      if count > 4 else lamps[:count]))
                if count > 4:
                    self.assertEqual(found[line].reason,
                                     f"dust at {line} joins a redstone lamp at "
                                     f"(1, 0, 0), which hangs on the trapdoor at "
                                     f"{O}, which opens as the circuit settles: "
                                     f"what the game does to it then is play, "
                                     f"which nothing here follows")

    @staticmethod
    def hatch(width, mount=STONE):
        """``HatchEntrance`` as DESIGN.md 4.1 lays it, the prototype's
        cells: top trapdoors facing south over a ladder shaft, and at width
        1 a floor lever on the block beside the hatch, at width 2 one on the
        rim's end, the rim's dust carrying it along the hatch; ``mount`` the
        block that carries the lever's power, glass in the twin. The lever
        and the trapdoors."""
        columns = range(1 - width, 1)
        cells = {}
        for x in columns:
            cells[(x, -1, 0)] = trapdoor(facing="south")
            for y in (-2, -3):
                cells[(x, y, 0)] = "minecraft:ladder[facing=south,waterlogged=false]"
                cells[(x, y, -1)] = STONE
            cells[(x, -4, 0)] = STONE
            cells[(x, -1, 1)] = STONE
        if width == 1:
            cells[(0, -1, -1)] = STONE
            cells[(1, -1, 0)] = mount
            lever = (1, 0, 0)
        else:
            for x in columns:
                cells[(x, -1, -1)] = mount
                cells[(x, 0, -1)] = dust(0, north="none", south="none")
            cells[(1, -1, -1)] = STONE
            lever = (1, 0, -1)
        cells[lever] = "minecraft:lever[face=floor,facing=north,powered=false]"
        return cells, lever, [(x, -1, 0) for x in columns]

    def test_the_hatchs_rim_dust_reads_nothing_of_its_trapdoors_and_stays_judged(self):
        cells, lever, doors = self.hatch(2)
        view = view_of(cells)
        found = settle(view, list(cells), forced={lever: worked(view.state(lever))})
        self.assertEqual(found.unjudged, ())
        for door in doors:
            self.assertEqual(found.states[door],
                             BlockState.parse(trapdoor(facing="south", open_=True,
                                                       powered=True)))
        for x in (-1, 0):
            self.assertNotEqual(found.states[(x, 0, -1)].properties["power"], "0")

    def test_reach_names_a_trapdoor_reached_and_the_glass_twin_unreached(self):
        for width in (1, 2):
            with self.subTest(width=width):
                cells, lever, doors = self.hatch(width)
                view = view_of(cells)
                self.assertEqual(unreached(view, [("switch", [lever], doors)],
                                           cells=list(cells)), [])
                report = reach(view, list(cells),
                               [Trial("switch", (Driver(lever, worked(view.state(lever))),),
                                      tuple(doors))])
                self.assertEqual({(each.rest, each.active, each.reached)
                                  for each in report.reaches},
                                 {("shut", "open", True)})
                cells, lever, doors = self.hatch(width, GLASS)
                found = unreached(view_of(cells), [("switch", [lever], doors)],
                                  cells=list(cells))
                self.assertEqual([(each.kind, each.cell) for each in found],
                                 [("unreached", door) for door in doors])
                self.assertTrue(all(each.reason.endswith(
                    "stays shut, as it is at rest") for each in found))


class ExampleTests(unittest.TestCase):
    """``examples/redstone_rest.py``, run over a world written to disk."""

    @classmethod
    def setUpClass(cls):
        path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                            "examples", "redstone_rest.py")
        spec = importlib.util.spec_from_file_location("redstone_rest_example", path)
        cls.example = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.example)

    def world(self, *, experimental: bool = False) -> str:
        """A powered lever on a stone floor, dust beside it stored at power
        0, and a lamp on its other side: written to disk."""
        folder = tempfile.mkdtemp(prefix="redstone-rest-")
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        make_save(folder, [(0, 0)])
        save = MinecraftSave.load(folder)
        for x in range(4, 7):
            save.set_block(x, 63, 4, STONE)
        save.set_block(4, 64, 4, dust(0, north="none", south="none"))
        save.set_block(5, 64, 4, LEVER_ON)
        save.set_block(6, 64, 4, LAMP)
        if experimental:
            save.level.root["Data"]["enabled_features"] = TagList(
                [TagString("minecraft:vanilla"), TagString("minecraft:redstone_experiments")],
                element_type=TAG_STRING)
        save.save()
        return folder

    def run_example(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = self.example.main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_it_names_what_would_change_and_ends_saying_what_it_is(self):
        code, out, err = self.run_example([self.world(), "--box", "4", "63", "4",
                                           "6", "64", "4"])
        self.assertEqual((code, err), (0, ""))
        lines = out.splitlines()
        self.assertEqual(lines[0], "minecraft:overworld, the box (4, 63, 4) to (6, 64, 4):")
        self.assertEqual(lines[1], "read 6 cells: 1 dust, 1 lamp, 1 lever; 3 others")
        self.assertIn("(4, 64, 4) minecraft:redstone_wire[east=side,north=none,power=0,"
                      "south=none,west=side]: would become power 15 at its next "
                      "neighbor update (it is 0)", out)
        self.assertIn("(6, 64, 4) minecraft:redstone_lamp[lit=false]: would light at "
                      "its next neighbor update", out)
        self.assertIn("0 not judged", lines)
        self.assertEqual(lines[-1], "This says it sits as written. Nothing here has run it.")
        self.assertEqual(barred_words(out), [])

    def test_the_corners_may_come_either_way_round_and_a_missing_chunk_is_named(self):
        world = self.world()
        code, out, _err = self.run_example([world, "--box", "6", "64", "4", "4", "63", "4"])
        self.assertEqual(code, 0)
        self.assertIn("read 6 cells", out)
        code, out, _err = self.run_example([world, "--box", "15", "64", "0", "16", "64", "0"])
        self.assertEqual(code, 0)
        self.assertIn("(16, 64, 0): not judged: chunk (1, 0) is not generated", out)

    def test_a_tnt_a_lever_reaches_is_named_primed_and_one_beyond_it_rests(self):
        """A TNT is judged by its own rule (``CHARGE_RESTS``): the one beside
        a powered lever is named primed, the one a block further at rest,
        and both counted; the report says the entity is not followed."""
        folder = tempfile.mkdtemp(prefix="redstone-rest-tnt-")
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        make_save(folder, [(0, 0)])
        save = MinecraftSave.load(folder)
        for x in range(4, 8):
            save.set_block(x, 63, 4, STONE)
        save.set_block(4, 64, 4, LEVER_ON)
        save.set_block(5, 64, 4, "minecraft:tnt[unstable=false]")
        save.set_block(7, 64, 4, "minecraft:tnt[unstable=false]")
        save.save()
        code, out, err = self.run_example([folder, "--box", "4", "63", "4",
                                           "7", "64", "4"])
        self.assertEqual((code, err), (0, ""))
        lines = out.splitlines()
        self.assertEqual(lines[1], "read 8 cells: 1 lever, 2 TNTs; 5 others")
        self.assertIn("1 would change:", lines)
        self.assertIn("  (5, 64, 4) minecraft:tnt[unstable=false]: is primed at its "
                      "next neighbor update: a neighbor signal reaches it, so the game "
                      "takes the block away, a primed TNT in its place "
                      "(TntBlock.neighborChanged and prime, where the world's "
                      "tnt_explodes is on), which nothing here follows", lines)
        self.assertFalse(any(line.startswith("  (7, 64, 4)") for line in lines))
        self.assertIn("0 not judged", lines)
        self.assertIn("A TNT is judged by a rule of its own", self.example.__doc__)

    def hopper_world(self, *, enabled: bool) -> str:
        """A powered lever on a stone floor and a hopper beside it facing
        down into the floor, written ``enabled`` as given: on disk."""
        folder = tempfile.mkdtemp(prefix="redstone-rest-hopper-")
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        make_save(folder, [(0, 0)])
        save = MinecraftSave.load(folder)
        for x in (4, 5):
            save.set_block(x, 63, 4, STONE)
        save.set_block(4, 64, 4, LEVER_ON)
        save.set_block(5, 64, 4, hopper_into("down", enabled=enabled))
        save.save()
        return folder

    def test_a_hopper_a_lever_locks_is_judged_and_the_report_says_what_rest_excepts(self):
        """Written unlocked beside a powered lever, the hopper would lock at
        its next neighbor update (``HopperBlock.checkPoweredState``,
        javap, 26.3, 0-55); written locked, it sits at rest. Either way the
        report counts it, says what rest excepts -- what it moves, which is
        not judged -- and the example's docstring names hoppers among what
        it judges."""
        for enabled, fault in ((True, "would lock at its next neighbor update: "
                                      "something powers it"), (False, None)):
            code, out, err = self.run_example([self.hopper_world(enabled=enabled),
                                               "--box", "4", "63", "4", "5", "64", "4"])
            lines = out.splitlines()
            with self.subTest(enabled=enabled):
                self.assertEqual((code, err), (0, ""))
                self.assertEqual(lines[1], "read 4 cells: 1 lever, 1 hopper; 2 others")
                self.assertEqual(lines[2], "1 hopper moves items on its own; what it "
                                           "moves is not judged.")
                if fault is None:
                    self.assertIn("0 would change", lines)
                else:
                    self.assertIn(f"  (5, 64, 4) minecraft:hopper[enabled=true,"
                                  f"facing=down]: {fault}", lines)
                self.assertIn("0 not judged", lines)
                self.assertEqual(barred_words(out), [])
        self.assertIn("hoppers", self.judged())

    def judged(self) -> list:
        """The blocks the example's docstring says it judges by the game's
        rules, as it names them: its sentence that lists them, word by
        word."""
        doc = " ".join(self.example.__doc__.split())
        listed = doc.partition("``craft.redstone.rest_state``. ")[2].partition(
            " are judged by the game's own rules")[0]
        return [word.strip() for word in re.split(r",|\band\b", listed) if word.strip()]

    def test_its_docstring_names_every_family_the_model_judges(self):
        """The docstring keeps up with the model: every family
        ``redstone.FAMILIES`` judges is named among what the example
        judges, each container ``CONTAINER_RESTS`` judges is named, with
        the one update that changes one of them -- the shape update that
        pairs a single chest with a half of its own block, facing its way,
        that points back at it (``ChestBlock.updateShape``, javap, 26.3,
        0-178), where a half pointing away leaves it as it is -- and the
        exception to rest, what a hopper moves, is said."""
        named = [word.lower() for word in self.judged()]
        plurals = {"dust": "dust", "repeater": "repeaters", "torch": "redstone torches",
                   "wall torch": "redstone torches", "lamp": "lamps", "lever": "levers",
                   "comparator": "comparators", "hopper": "hoppers",
                   "dispenser": "dispensers", "dropper": "droppers",
                   "piston": "pistons", "trapdoor": "trapdoors",
                   "note": "note blocks", "powered rail": "powered rails",
                   "rail": "rails"}
        self.assertEqual(sorted(set(FAMILIES.values())), sorted(plurals))
        for family, plural in plurals.items():
            with self.subTest(family=family):
                self.assertIn(plural, named)
        doc = " ".join(self.example.__doc__.split())
        too = next(sentence for sentence in doc.split(". ") if "are judged too" in sentence)
        for word in CONTAINER_RESTS.values():
            with self.subTest(container=word):
                self.assertRegex(too, rf"\b{word}\b")
        self.assertIn("shape update that pairs a single chest", too)
        half = "minecraft:chest[facing=north,type={},waterlogged=false]"
        for kind, at_rest in (("right", False), ("left", True)):
            with self.subTest(half=kind):
                view = view_of(floored({O: CHEST, (1, 0, 0): half.format(kind)}))
                self.assertIs(next_update(view, O).at_rest, at_rest)
        self.assertIn("a hopper's block entity moves items on its own, and what "
                      "it moves is not judged", doc)
        # The arm, the moving piston and the two piston findings, as the
        # report names them.
        self.assertIn("a piston's arm", doc)
        self.assertIn("a moving piston", doc)
        self.assertIn("a piston extended with no arm before it is named as a fault",
                      doc)
        self.assertIn("is named as jammed", doc)

    def test_its_docstring_says_the_observer_is_judged_and_the_detector_named(self):
        """``SENSOR_RESTS``' two blocks, as the model takes them: the
        observer judged, a stored-powered one a fault, and the daylight
        detector named as not judged, its power the world's; neither is
        among the blocks the docstring lists as not judged for want of a
        rule."""
        doc = " ".join(self.example.__doc__.split())
        sentences = doc.split(". ")
        observer = next(each for each in sentences if "An observer" in each)
        self.assertIn("An observer is judged too", observer)
        self.assertIn("stored powered, which nothing clears once written into "
                      "a chunk", observer)
        detector = next(each for each in sentences if "A daylight detector" in each)
        self.assertIn("named as not judged", detector)
        unruled = next(each for each in sentences if "Every other signal source" in each)
        self.assertNotIn("observer", unruled)
        self.assertNotIn("detector", unruled)
        self.assertIn("a button", unruled)
        self.assertEqual(sorted(SENSOR_RESTS.values()), ["daylight detector", "observer"])

    def test_an_observer_and_a_detector_in_a_world(self):
        """Over a world on disk: an observer counted and judged at rest, one
        stored powered named as a fault, a detector counted and named."""
        folder = tempfile.mkdtemp(prefix="redstone-rest-sensors-")
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        make_save(folder, [(0, 0)])
        save = MinecraftSave.load(folder)
        for x in range(4, 7):
            save.set_block(x, 63, 4, STONE)
        save.set_block(4, 64, 4, "minecraft:observer[facing=north,powered=false]")
        save.set_block(5, 64, 4, "minecraft:observer[facing=up,powered=true]")
        save.set_block(6, 64, 4, "minecraft:daylight_detector[inverted=true,power=0]")
        save.save()
        code, out, err = self.run_example([folder, "--box", "4", "63", "4",
                                           "6", "64", "4"])
        lines = out.splitlines()
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(lines[1], "read 6 cells: 2 observers, 1 daylight "
                                   "detector; 3 others")
        self.assertIn("1 would change:", lines)
        self.assertIn("  (5, 64, 4) minecraft:observer[facing=up,powered=true]: is "
                      "stored powered with no tick to clear it: no update turns it "
                      "off, so, written into a chunk, it gives 15 out of its back "
                      "toward down for good (only the game's own placing of it "
                      "over another block clears it, ObserverBlock.onPlace), and "
                      "starts no pulse while it is powered", lines)
        self.assertIn("1 not judged:", lines)
        self.assertIn("  (6, 64, 4) minecraft:daylight_detector[inverted=true,"
                      "power=0]: not judged: " + _WORLD_WORDS, lines)
        self.assertEqual(lines[-1], "This says it sits as written. Nothing here has run it.")
        self.assertEqual(barred_words(out), [])

    def test_an_experimental_world_is_refused(self):
        code, out, err = self.run_example([self.world(experimental=True), "--box",
                                           "4", "63", "4", "6", "64", "4"])
        self.assertEqual((code, out), (3, ""))
        self.assertIn("redstone_experiments", err)
        self.assertIn("nothing here was judged", err)

    def test_a_world_that_cannot_be_read_is_an_error(self):
        folder = tempfile.mkdtemp(prefix="redstone-rest-empty-")
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        code, out, err = self.run_example([folder, "--box", "0", "0", "0", "1", "1", "1"])
        self.assertEqual((code, out), (1, ""))
        self.assertTrue(err.startswith("error: "))


class RefusalTests(unittest.TestCase):
    """What the model will not answer, and how it says so."""

    #: A value for every parameter a public function asks for without a
    #: default: a later function with another parameter adds it here.
    ARGUMENTS = {"cell": O, "toward": "north", "side": "north", "cells": [O],
                 "diodes_only": False, "trials": [], "nets": [], "facing": "north",
                 "forward": True}

    def test_an_experimental_world_is_refused_by_every_public_function(self):
        view = view_of(floored({O: dust(3)}), flags=EXPERIMENTAL)
        self.assertTrue(view.experimental)
        checked = []
        for name in redstone.__all__:
            function = getattr(redstone, name)
            if not inspect.isfunction(function):
                continue
            parameters = list(inspect.signature(function).parameters.values())
            if not parameters or parameters[0].name != "view":
                continue
            args, kwargs = [], {}
            for parameter in parameters[1:]:
                if parameter.default is not inspect.Parameter.empty:
                    continue
                self.assertIn(parameter.name, self.ARGUMENTS,
                              f"{name} asks for {parameter.name}: give this "
                              f"test a value for it")
                if parameter.kind is inspect.Parameter.KEYWORD_ONLY:
                    kwargs[parameter.name] = self.ARGUMENTS[parameter.name]
                else:
                    args.append(self.ARGUMENTS[parameter.name])
            with self.subTest(function=name):
                with self.assertRaises(Refused) as caught:
                    function(view, *args, **kwargs)
                self.assertIn("redstone_experiments", str(caught.exception))
                self.assertIn("nothing here was judged", str(caught.exception))
            checked.append(name)
        self.assertGreaterEqual(len(checked), 12)

    def test_a_malformed_cell_is_refused_naming_it(self):
        view = view_of({O: dust(3)})
        for cell in ((0, 0), (0, 0, 0.5), "0,0,0", (True, 0, 0)):
            with self.subTest(cell=cell):
                for call in (lambda: signal(view, cell, "up"),
                             lambda: power_into(view, cell),
                             lambda: wire_sides(view, cell),
                             lambda: settle_wires(view, [cell])):
                    with self.assertRaises(NBTError) as caught:
                        call()
                    self.assertIn(repr(cell), str(caught.exception))

    def test_an_unknown_side_is_refused_naming_it(self):
        view = view_of({O: dust(3)})
        for side in ("North", "above", None, 2):
            with self.subTest(side=side):
                with self.assertRaises(NBTError) as caught:
                    emission(view, O, side)
                self.assertIn(repr(side), str(caught.exception))
                with self.assertRaises(NBTError):
                    control_input(view, O, side, diodes_only=False)
        for side in ("up", "down"):
            with self.subTest(side=side):
                with self.assertRaises(NBTError) as caught:
                    wire_side(view, O, side)
                self.assertIn("north, south, west, east", str(caught.exception))

    def test_the_wire_rule_is_asked_of_dust_alone(self):
        view = view_of({O: STONE, (1, 0, 0): dust(2)})
        for call in (wire_sides, incoming_wire, wire_target,
                     lambda v, c: wire_side(v, c, "east")):
            with self.assertRaises(NBTError) as caught:
                call(view, O)
            self.assertIn("minecraft:stone", str(caught.exception))
            self.assertIn("(0, 0, 0)", str(caught.exception))
        # A cell nothing could be read at is unknown, not refused.
        view = view_of({}, elsewhere=None)
        self.assertIsInstance(wire_sides(view, O), Unknown)
        self.assertIsInstance(wire_target(view, O), Unknown)

    def test_each_familys_rule_is_asked_of_its_own_blocks(self):
        view = view_of(floored({O: STONE, (1, 0, 0): LAMP, (2, 0, 0): dust(0),
                                (3, 0, 0): repeater("north"), (4, 0, 0): CHEST,
                                (5, 0, 0): MOVING_EAST}))
        diodes = "not a repeater or a comparator"
        cases = ((alternate, O, diodes), (locked, (1, 0, 0), diodes),
                 (diode_input, (2, 0, 0), diodes),
                 (prioritized, O, diodes), (turns_on, (4, 0, 0), diodes),
                 (torch_fed, (1, 0, 0), "not a redstone torch"),
                 (survives, O, "not dust, a repeater, a redstone torch, a lamp, a "
                               "lever, a comparator, a hopper, a dispenser, a "
                               "dropper, a piston, a trapdoor, a note block, a "
                               "powered or an activator rail, a rail, a piston "
                               "arm, an observer or a daylight detector"),
                 (survives, (5, 0, 0), "not dust"),
                 (survives, (4, 0, 0), "not dust"),
                 (comparator_output, (3, 0, 0), "not a comparator"),
                 (stored_output, (3, 0, 0), "not a comparator"),
                 (comparator_tick, (3, 0, 0), "not a comparator"),
                 (comparator_reads, (3, 0, 0), "not a comparator"),
                 (ticker, (3, 0, 0), "not a comparator, a hopper, a dispenser, a "
                                     "dropper, a chest, a barrel, a furnace, a smoker, "
                                     "a blast furnace or a daylight detector"))
        for function, cell, words in cases:
            with self.subTest(function=function.__name__, cell=cell):
                with self.assertRaises(NBTError) as caught:
                    function(view, cell)
                self.assertIn(str(cell), str(caught.exception))
                self.assertIn(str(view.state(cell)), str(caught.exception))
                self.assertIn(words, str(caught.exception))
        # What a comparator reads is asked of a block it reads something of.
        with self.assertRaises(NBTError) as caught:
            analog_signal(view, O, "north")
        self.assertIn("of which a comparator reads nothing", str(caught.exception))
        with self.assertRaises(NBTError):
            analog_signal(view, (4, 0, 0), "up!")
        # A cell nothing could be read at is unknown, a yes or no where the
        # rule answers one.
        view = view_of({}, elsewhere=None)
        for function in (locked, prioritized, torch_fed, survives, turns_on, ticker):
            answer = function(view, O)
            self.assertEqual((answer.low, answer.high, answer.cells), (0, 1, (O,)))
        for function in (alternate, diode_input, comparator_output, stored_output,
                         comparator_tick, comparator_reads):
            self.assertEqual(function(view, O).high, 15)
        self.assertEqual(analog_signal(view, O, "north").cells, (O,))

    def test_a_mix_is_refused_wherever_a_state_is_given(self):
        mix = Mix([("minecraft:stone", 1), ("minecraft:andesite", 1)])
        with self.assertRaises(TypeError):
            view_of({O: mix})
        with self.assertRaises(TypeError):
            considered(mix)

    def test_cells_must_be_cells(self):
        view = view_of({O: dust(3)})
        for cells in ("0,0,0", 3, [(0, 0)]):
            with self.subTest(cells=cells):
                with self.assertRaises(NBTError):
                    rest_state(view, cells)
        with self.assertRaises(NBTError):
            rest_state(view, [O], intended=[(1, 2)])

    def test_a_forced_cell_is_held_among_the_cells_settled(self):
        cells, lamps = _spine([("dust", 2)])
        view = view_of(cells)
        with self.assertRaises(NBTError) as caught:
            settle(view, [O, (1, 0, 0)], forced={(9, 9, 9): _worked_lever()})
        self.assertIn("(9, 9, 9)", str(caught.exception))
        for rounds in (-1, 1.5, True, "64"):
            with self.subTest(rounds=rounds):
                with self.assertRaises(NBTError):
                    settle(view, list(cells), rounds=rounds)
        with self.assertRaises(NBTError):
            settle(view, list(cells), forced=[O])
        with self.assertRaises(TypeError):
            settle(view, list(cells), forced={O: Mix([(STONE, 1), (GLASS, 1)])})

    def test_a_driver_and_a_load_are_among_the_cells_and_a_load_is_readable(self):
        cells, lamps = _spine([("dust", 2)])
        view = view_of(cells)
        lever = Driver(O, _worked_lever())
        cases = {
            "the driver at (9, 9, 9) is not among the cells":
                [Trial("n", (Driver((9, 9, 9), _worked_lever()),), (lamps[-1],))],
            "the load at (9, 9, 9) is not among the cells":
                [Trial("n", (lever,), ((9, 9, 9),))],
            "no reading for a stone at (0, -1, 0)":
                [Trial("n", (lever,), ((0, -1, 0),))],
            "two nets to try are named 'n'":
                [Trial("n", (lever,), ()), Trial("n", (lever,), ())],
            "is not a net to try": [("n", (lever,))],
            "is not a driver": [("n", (O,), ())],
        }
        for words, trials in cases.items():
            with self.subTest(words=words):
                with self.assertRaises(NBTError) as caught:
                    reach(view, list(cells), trials)
                self.assertIn(words, str(caught.exception))
        for nets, words in (([("n", [(9, 9, 9)], [])], "(9, 9, 9) is not among the cells"),
                            ([("n", [O], [(9, 9, 9)])], "(9, 9, 9) is not among the cells"),
                            ([("n", [O])], "is not a net"),
                            ([("n", [O], [], 3)], "is not a net"),
                            ([("n", [O], []), ("n", [O], [])], "two nets are named 'n'")):
            with self.subTest(nets=nets):
                with self.assertRaises(NBTError) as caught:
                    unreached(view, nets, cells=list(cells))
                self.assertIn(words, str(caught.exception))


class CommittedSampleTests(unittest.TestCase):
    """``fixtures/redstone.json``: the sample ``tools/probe_redstone.py``
    vendored once the model agreed with the game on the whole of its ten
    sweeps, held here with no game. What it says it is; every answer of
    every committed case, which the model gives token for token as the game
    gave it, each case read with the block entities the game loaded from
    its tiles; every stratum of each sweep in it, kept by the probe's rule;
    each case made again from its sweep and index; each settle
    configuration settled again from what it was settled from, every
    comparator's output with it; each family of the items changing at an
    update center the game was asked about; each container the sample
    holds read by the contents values as the model reads it, or not at
    all; and its text the probe's own composition of it."""

    def assertSameInputs(self, case, again):
        """``again``, a case the probe made, is the committed ``case``: its
        center, cells, questions and tiles, a hand case's name and stated
        answers, a settle case's circuit, kind, lever, circuit as written
        and load readings."""
        where = f"{case.sweep} {case.index}"
        self.assertIsNotNone(again, f"{where}: the probe makes no such case")
        self.assertEqual((again.sweep, again.index, tuple(again.center)),
                         (case.sweep, case.index, case.center), where)
        _assert_same(self, _ordered_items(again.cells), _ordered_items(case.cells),
                     f"{where}: cells")
        _assert_same(self, again.asks, case.asks, f"{where}: questions")
        _assert_same(self, _tile_texts(again.tiles), _tile_texts(case.tiles),
                     f"{where}: tiles")
        self.assertEqual((again.name, again.expect, again.circuit, again.kind,
                          again.driver),
                         (case.name, case.expect, case.circuit, case.kind,
                          case.driver), where)
        for field in ("written", "loads"):
            one, other = getattr(again, field), getattr(case, field)
            if one is None or other is None:
                self.assertIs(one, other, f"{where}: {field}")
            else:
                _assert_same(self, _ordered_items(one), _ordered_items(other),
                             f"{where}: {field}")

    def assertSettled(self, found, start, case, what, tiles=None):
        """``found``, a :func:`settle` from the cells ``start`` holding the
        block entities ``tiles``, names every cell's state and every
        comparator's output, finds no loop and nothing outside the cells it
        settled, judges every cell but a dispenser or a dropper that fires
        as the circuit settles -- what it fires is not followed -- a
        daylight detector, whose power is the world's, and a mob head
        standing straight over or under a note block, which a
        ``note_settle`` circuit stands there to give the note block its
        instrument and which no rest rule judges (its own family,
        ``AbstractSkullBlock``, is none of ``FAMILIES``), and comes to
        ``case``'s cells, each comparator's output in ``case``'s tiles and
        every other tile as it was."""
        unknown = {cell: value for cell, value in found.states.items()
                   if isinstance(value, Unknown)}
        unknown.update((cell, value) for cell, value in found.outputs
                       if isinstance(value, Unknown))
        self.assertEqual(unknown, {}, what)
        self.assertEqual((found.loops, found.outside), ((), ()), what)
        settled = {**start, **found.states}
        fired = [cell for cell, state in start.items()
                 if _family(state) in ("dispenser", "dropper")
                 and state.properties["triggered"] == "false"
                 and settled[cell].properties["triggered"] == "true"]
        # A daylight detector is never judged: its power is the world's.
        detectors = [cell for cell, state in start.items()
                     if _sensor_rest(state) and "power" in state.properties]
        # A head beside a note block along y is never judged: no rest rule
        # reads a head, and the model says so by name.
        heads = [cell for cell, state in start.items()
                 if family_of(state.name) == "AbstractSkullBlock"
                 and any((cell[0], cell[1] + dy, cell[2]) in start
                         and _family(start[(cell[0], cell[1] + dy, cell[2])]) == "note"
                         for dy in (-1, 1))]
        self.assertEqual(sorted(each.cell for each in found.unjudged),
                         sorted(fired + detectors + heads), what)
        for each in found.unjudged:
            if each.cell in heads:
                self.assertIn("no rest rule for a", str(each), what)
        _assert_same(self, _ordered_items(settled), _ordered_items(case.cells), what)
        laid = {**(tiles or {}), **{cell: output(value) for cell, value in found.outputs}}
        _assert_same(self, _tile_texts(laid), _tile_texts(case.tiles), f"{what}: tiles")

    def test_the_memo_is_the_file_and_the_file_the_probes_composition(self):
        """The module reads the fixture once (``_committed``), as the
        suite's other fixture readers read theirs, and what it holds is the
        file as it is now: its text the file's, and the fixture it read back,
        composed again by the probe's own composer, that text line for line
        -- its keys in their order, its state table the cases' own states
        sorted, a case to a line. So the memo stands for the file, and the
        file's form is the tool's: an edit that moves an order, a space or
        a state the cases no longer use parts from it here."""
        with open(redstone_cases.FIXTURE_REDSTONE, encoding="utf-8") as handle:
            text = handle.read()
        sample = _committed()
        self.assertTrue(text.endswith("\n"))
        _assert_same(self, sample.text.splitlines(), text.splitlines(),
                     "the module's text against the file's")
        _assert_same(self, _probe().compose(sample.document).splitlines(),
                     text.splitlines(), "the fixture composed again, against the file")

    def test_it_names_the_game_it_asked_and_the_stages_that_ran(self):
        """It was asked of the game the generated facts are, and says how:
        the getter stage ran over the grid level -- a ``Level`` that answers
        a case's blocks, the block entities the game's own loader made from
        its tiles and every entity query with none, with no server -- and
        says so in the probe's own words, its why naming the tool that asks
        the committed update, item_update and analog cases again inside the
        test server; the level stage did not run here, and says where it is
        recorded (``tools/probe_level.py``, ``fixtures/level_stage.json``)."""
        document = _committed().document
        probe = _probe()
        self.assertEqual((document.game, document.data_version, document.facts_game),
                         (GAME_VERSION, DATA_VERSION, GAME_VERSION))
        self.assertEqual(sorted(document.stages), ["getter", "level"])
        getter, level = document.stages["getter"], document.stages["level"]
        self.assertEqual(getter, {"ran": True, "level": "grid",
                                  "block_entities": probe.BLOCK_ENTITIES_WHY,
                                  "entities": probe.ENTITIES_WHY,
                                  "why": probe.GETTER_WHY})
        self.assertEqual(level, {"ran": False, "why": probe.LEVEL_WHY})
        self.assertIn("tools/probe_level.py re-asks the committed update, item_update "
                      "and analog cases inside the test server", getter["why"])
        self.assertIn("BlockEntity.loadStatic", getter["block_entities"])
        self.assertIn("recorded where it was asked", getter["entities"])
        self.assertIn("asked by tools/probe_level.py, which records it in "
                      "fixtures/level_stage.json", level["why"])

    def test_the_premises_digest_every_method_the_model_ports(self):
        """``premises`` holds a sha256 of the bytecode of every overload of
        every method the probe names as ported (``PREMISES``), and nothing
        else: what the next run prints as moved, never a gate."""
        document = _committed().document
        premises = document.premises
        named = {f"{owner}.{method}" for owner, methods in _probe().PREMISES
                 for method in methods}
        # A sample vendored before the sensor sweeps digests none of the
        # methods they brought (``SENSOR_PREMISES``); one that holds them,
        # every one.
        if not {"sensor_update", "sensor_settle"} <= set(document.sweeps):
            named -= {f"{owner}.{method}" for owner, methods in _probe().SENSOR_PREMISES
                      for method in methods}
        # And one vendored before the trapdoor sweeps none of theirs
        # (``TRAPDOOR_PREMISES``).
        if not {"trapdoor_update", "trapdoor_settle"} <= set(document.sweeps):
            named -= {f"{owner}.{method}" for owner, methods in _probe().TRAPDOOR_PREMISES
                      for method in methods}
        # And one vendored before the note sweeps none of the note block's
        # (``GROUP8_PREMISES``).
        if not {"note_update", "note_settle"} <= set(document.sweeps):
            named -= {f"{owner}.{method}" for owner, methods in _probe().GROUP8_PREMISES
                      for method in methods}
        # And one vendored before the rail sweeps none of the rails'
        # (``GROUP10_PREMISES``).
        if not {"rail_update", "rail_settle", "rail_turn"} <= set(document.sweeps):
            named -= {f"{owner}.{method}" for owner, methods in _probe().GROUP10_PREMISES
                      for method in methods}
        # And one vendored before the TNT sweep none of the TNT's
        # (``GROUP11_PREMISES``).
        if "tnt_update" not in document.sweeps:
            named -= {f"{owner}.{method}" for owner, methods in _probe().GROUP11_PREMISES
                      for method in methods}
        self.assertEqual(sorted({key.split("(")[0] for key in premises}), sorted(named))
        for key, found in sorted(premises.items()):
            self.assertRegex(found, r"\A[0-9a-f]{64}\Z", key)

    def test_every_committed_case_answers_as_the_game_did(self):
        """The model's answer to every question of every committed case is
        the game's, token for token -- the entity queries an answer ends
        with among them -- through the one dispatcher the probe asked it
        through (``fixtures.redstone_cases.answers``), each case over its
        own cells with air round them and its tiles as their block entities,
        as the game's grid level held it. A failure names the first question
        that parts, its case and the case's cells, and how many more
        part."""
        parted, first, asked = 0, None, 0
        cases = _committed().document.cases
        for case in cases:
            found = redstone_cases.answers(_view(case), case.asks, case.center)
            asked += len(case.asks)
            for token, game, model in itertools.zip_longest(case.asks, case.game, found):
                if game != model:
                    parted += 1
                    first = first or (case, token, game, model)
        # Every sweep the code names, less those of ``NEW_SWEEPS`` the
        # sample does not hold yet (``expected_sweeps``): green before the run
        # that vendors a new sweep and after it, a committed sweep gone red.
        self.assertEqual(sorted({case.sweep for case in cases}),
                         sorted(redstone_cases.expected_sweeps(
                             _committed().document.sweeps)))
        self.assertGreater(sum("+saw:" in answer for case in cases for answer in case.game),
                           0)
        if first is not None:
            case, token, game, model = first
            self.fail(f"{parted} of {asked} answers part from the game's; the first, "
                      f"{token}: the game {game}, the model {model}, in {_shown(case)}")

    def test_every_stratum_of_each_sweep_is_in_the_sample(self):
        """Each sweep records every stratum its whole run had -- a case's
        read off the game's answers (``probe.stratum``), a settle circuit's
        off its stage kinds, its spines and whether a thrown lever left a
        load of its own as it was (``probe.settle_features``) -- and the
        committed cases hold every one: no stratum the game was asked about
        is left out of CI. The settle strata are each grammar's whole: every
        stage kind, a lamp tapped beside a line and one at the end of a
        spur, one spine and two, a load left unreached, and in the items'
        grammar a dropper ending a spine."""
        probe = _probe()
        document = _committed().document
        for sweep in _held(_DRAWN_SWEEPS):
            recorded = document.sweeps[sweep]["strata"]
            found = {probe.stratum(case, case.game) for case in _sweep(sweep)}
            with self.subTest(sweep=sweep):
                self.assertEqual(len(set(recorded)), len(recorded))
                self.assertEqual(sorted(found), sorted(recorded))
        # A sensor circuit throws no lever, so it leaves nothing unreached; it
        # holds a detector at each of its powers and an observer at each of
        # what it watches instead. A trapdoor circuit ends each spine in a
        # trapdoor of each block and half, and stands a dust on one. A
        # lectern circuit is a grammar of its own, one spine, no tap and no
        # branch: each lectern read directly or through stone, or with no
        # book in its state, a line, a core in each mode and a side input.
        grammars = {"settle": (probe.STAGES, ("unreached",)),
                    "item_settle": (probe.ITEM_STAGES, ("unreached", "stage dropper_end")),
                    "sensor_settle": (probe.STAGES, (
                        *(f"stage detector {power}" for power in probe.DETECTOR_POWERS),
                        "stage observer dust", "stage observer lamp")),
                    "trapdoor_settle": (probe.STAGES, (
                        "unreached", "stage stood",
                        *(f"stage trapdoor {block.split(':')[1].split('_')[0]} {half}"
                          for block in probe.TRAPDOOR_BLOCKS
                          for half in probe.TRAPDOOR_HALVES)))}
        expected = {sweep: {f"stage {kind}" for kind, _weight in stages}
                    | {"stage tap", "stage branch", "spines 1", "spines 2", *more}
                    for sweep, (stages, more) in grammars.items()}
        expected["lectern_settle"] = {
            *(f"stage lectern {which} {how}" for which in "AB"
              for how in ("direct", "through stone", "no book in its state")),
            "stage line dust", "stage line relay", "stage line relay turned round",
            "stage core compare", "stage core subtract", "stage side dust",
            "stage side relay", "stage side relay turned round",
            "spines 1", "unreached"}
        # A note circuit is one spine too: a lever beside its repeater or
        # dust before it, the repeater at each delay, each note block under
        # air, a head or a block, standing on each of the twenty instruments'
        # blocks of ``probe.NOTE_UNDER`` or on a head, and the repeater
        # behind it reading it or turned round, which leaves its lamp
        # unreached: 37 features.
        expected["note_settle"] = {
            "stage dust before", "stage lever beside",
            *(f"stage relay {delay}" for delay in range(1, 5)),
            *(f"stage {word} under {what}" for word in ("note", "beside")
              for what in ("air", "a head", "a block")),
            *(f"stage under {probe.instrument_of(block)}" for block in probe.NOTE_UNDER),
            "stage under a head", "stage behind", "stage behind turned round",
            "spines 1", "unreached"}
        # A rail circuit is one spine: a lever and a run of powered or
        # activator rails, each way, one, two to eight, nine or ten to
        # twelve long, unbroken or broken inside by a rail of the other
        # block, a plain rail or a rail across the line, and ``unreached``
        # where the thrown lever leaves a rail of the run dark, past the
        # ninth or past a break: 16 features.
        expected["rail_settle"] = {
            *(f"stage runs {way}" for way, _step, _line in probe.RAIL_WAYS),
            *(f"stage block {block.split(':')[1]}" for block in probe.RAIL_BLOCKS),
            "stage run 1", "stage run 2 to 8", "stage run 9", "stage run 10 to 12",
            "stage unbroken", *(f"stage broken by {kind}" for kind in probe.RAIL_BREAKS),
            "spines 1", "unreached"}
        self.assertEqual(sorted(expected), sorted(redstone_cases.SETTLE_SWEEPS))
        for sweep in _held(expected):
            found = set()
            for cases in _circuits(sweep).values():
                found.update(probe.settle_features(cases))
            recorded = document.sweeps[sweep]["strata"]
            with self.subTest(sweep=sweep):
                self.assertEqual(sorted(found), sorted(recorded))
                self.assertEqual(sorted(recorded), sorted(expected[sweep]))
        for sweep in redstone_cases.HAND_SWEEPS:
            self.assertEqual(document.sweeps[sweep]["strata"], [], sweep)

    def test_the_sample_is_each_stratums_first_case_then_index_order(self):
        """The probe keeps each hand sweep whole; of each drawn sweep the
        lowest-index case of every stratum, then cases in index order up to
        its cap; of each settle sweep the lowest-numbered circuit holding
        each feature no circuit kept holds already, then circuits in number
        order up to its cap -- whole circuits, the cap raised as far as
        ``probe.COVER_MOST`` lets it where the features need more. So every
        committed case past the unbroken run from index 0 is the first of a
        stratum no earlier committed case holds, and every circuit past it
        -- every circuit, where the cap was raised -- holds a feature of its
        own. Each sweep's record counts what it drew and what it kept, and
        every circuit kept has all its configurations: at rest, then each
        spine's lever thrown and its twin."""
        probe = _probe()
        document = _committed().document
        made = {"hand": probe.hand_cases(), "hand_items": probe.hand_item_cases()}
        self.assertEqual(sorted(made), sorted(redstone_cases.HAND_SWEEPS))
        for sweep, cases in made.items():
            committed = _sweep(sweep)
            record = document.sweeps[sweep]
            with self.subTest(sweep=sweep):
                self.assertEqual([case.index for case in committed], list(range(len(cases))))
                self.assertEqual((record["seed"], record["count"], record["sample"]),
                                 (None, len(committed), len(committed)))
        for sweep in _held(_DRAWN_SWEEPS):
            cases = _sweep(sweep)
            indices = [case.index for case in cases]
            record = document.sweeps[sweep]
            with self.subTest(sweep=sweep):
                self.assertEqual(indices, sorted(set(indices)))
                self.assertEqual(len(cases), probe.CAPS[sweep])
                self.assertEqual((record["seed"], record["count"], record["sample"]),
                                 (probe.SWEEP_IDS[sweep], probe.COUNTS[sweep], len(cases)))
                run = next(n for n in itertools.count() if n not in set(indices))
                earlier = set()
                for case in cases:
                    stratum = probe.stratum(case, case.game)
                    if case.index >= run:
                        self.assertNotIn(stratum, earlier, f"{sweep} {case.index}, past "
                                         f"the run from 0 to {run - 1}")
                    earlier.add(stratum)
        for sweep in _held(redstone_cases.SETTLE_SWEEPS):
            circuits = _circuits(sweep)
            record = document.sweeps[sweep]
            cap = probe.CAPS[sweep]
            with self.subTest(sweep=sweep):
                self.assertLessEqual(cap, len(circuits))
                self.assertLessEqual(len(circuits), probe.COVER_MOST.get(sweep, cap))
                self.assertEqual((record["seed"], record["count"], record["sample"]),
                                 (probe.SWEEP_IDS[sweep], probe.COUNTS[sweep],
                                  len(circuits)))
                self.assertGreaterEqual(record["configurations"], len(_sweep(sweep)))
                run = next(n for n in itertools.count() if n not in circuits)
                earlier = set()
                for number, cases in circuits.items():
                    features = set(probe.settle_features(cases))
                    if number >= run or len(circuits) > cap:
                        self.assertTrue(features - earlier, f"{sweep} circuit {number}, "
                                        f"past the run from 0 to {run - 1} or the cap of "
                                        f"{cap}, holds no feature of its own")
                    earlier |= features
                    first = probe.SETTLE_SLOTS * number
                    expected = [(first, "rest")]
                    for spine, laid in enumerate(_circuit_of(sweep, number).spines):
                        if getattr(laid, "stood", None) is not None:
                            expected.append((first + 1 + 2 * spine, "stood"))
                            continue
                        if sweep != "sensor_settle":
                            expected.append((first + 1 + 2 * spine, "worked"))
                        expected.append((first + 2 + 2 * spine, "twin"))
                    self.assertEqual([(case.index, case.kind) for case in cases], expected,
                                     f"{sweep} circuit {number}")

    def test_each_committed_case_is_made_again_from_its_sweep_and_index(self):
        """Each committed case's inputs -- its tiles among them -- come out
        of the probe again from its sweep, its index and the pools the
        fixture stores (a settle case's from its circuit, ``index // 5``,
        the model settling it as it did), and the pools stored, the items'
        three among them, are the pools the probe draws from the generated
        facts and the item registry today: so the sample is the sweeps' own,
        case for case, and a case edited in the fixture, or a draw moved in
        the probe, fails here by name."""
        probe = _probe()
        document = _committed().document
        stored, drawn = document.pools, probe.pools_json(probe.make_pools())
        self.assertEqual(sorted(stored), sorted(drawn))
        self.assertEqual(sorted(stored["footing"]), sorted(drawn["footing"]))
        self.assertLessEqual(set(probe.ITEM_POOLS), set(stored))
        for name, one, other in (("side", stored["side"], drawn["side"]),
                                 ("signal", stored["signal"], drawn["signal"]),
                                 *((f"{kind} footing", stored["footing"][kind],
                                    drawn["footing"][kind]) for kind in sorted(drawn["footing"])),
                                 *((name, stored[name], drawn[name])
                                   for name in probe.ITEM_POOLS)):
            _assert_same(self, one, other, f"the {name} pool stored, against today's")
        pools = probe.pools_from_json(stored)
        for case in document.cases:
            if case.sweep not in redstone_cases.SETTLE_SWEEPS:
                self.assertSameInputs(case, probe.case(case.sweep, case.index, pools))
        configurations = {"settle": probe.settle_cases,
                          "item_settle": probe.item_settle_cases,
                          "sensor_settle": probe.sensor_settle_cases,
                          "trapdoor_settle": probe.trapdoor_settle_cases,
                          "lectern_settle": probe.lectern_settle_cases,
                          "note_settle": probe.note_settle_cases,
                          "rail_settle": probe.rail_settle_cases}
        self.assertEqual(sorted(configurations), sorted(redstone_cases.SETTLE_SWEEPS))
        for sweep in _held(configurations):
            configured = configurations[sweep]
            for number, cases in _circuits(sweep).items():
                made = {each.index: each for each in configured(number)}
                self.assertEqual(sorted(made), [case.index for case in cases],
                                 f"{sweep} circuit {number}")
                for case in cases:
                    self.assertSameInputs(case, made[case.index])

    def test_each_hand_sweep_committed_whole_is_its_own_digests(self):
        """Each hand sweep is committed whole, so its record's digests -- of
        every case's inputs, tiles and all, and of every answer as the probe
        took it from the game -- are taken again over the committed cases:
        a hand case or a game answer edited in the fixture parts from
        them."""
        for sweep in redstone_cases.HAND_SWEEPS:
            hand = sorted(_sweep(sweep), key=lambda case: case.index)
            record = _committed().document.sweeps[sweep]
            with self.subTest(sweep=sweep):
                self.assertEqual(redstone_cases.digest(
                    redstone_cases.inputs_line(case.sweep, case.index, case.center,
                                               case.cells, case.asks, case.tiles)
                    for case in hand), record["inputs"])
                self.assertEqual(redstone_cases.digest(
                    redstone_cases.answers_line(case.sweep, case.index, case.game)
                    for case in hand), record["answers"])

    def test_a_circuit_as_written_settles_to_its_committed_rest(self):
        """``settle`` over each circuit as its grammar wrote it, every cell
        of it settled, comes to the configuration the game found at rest --
        an items circuit's comparators written at an output of 0, as its
        grammar writes them, settling to the outputs its tiles hold."""
        for sweep in _held(redstone_cases.SETTLE_SWEEPS):
            for number, cases in _circuits(sweep).items():
                rest = cases[0]
                where = f"{sweep} circuit {number}"
                self.assertEqual(rest.kind, "rest", where)
                tiles = {cell: (output(0) if rest.cells[cell].name == "minecraft:comparator"
                                else tile) for cell, tile in (rest.tiles or {}).items()}
                found = settle(view_of(rest.written, block_entities=tiles),
                               sorted(rest.written))
                self.assertSettled(found, rest.written, rest, f"{where} at rest", tiles)

    def test_a_thrown_lever_settles_to_its_committed_configuration(self):
        """``settle`` from the rest configuration with a spine's lever forced
        thrown comes to the configuration the game found at rest with it
        thrown, its comparators' outputs with it. A sensor circuit, whose
        driver is a daylight detector that no hand works, has no such
        configuration. A trapdoor circuit whose dust stands on a trapdoor its
        line opens has none either: thrown, the settle gives that dust an
        ``Unknown`` naming the trapdoor, and the game, asked whether the
        dust survives with the trapdoor open, said no (its ``stood``
        case). A lectern circuit's driver is no lever but its first lectern,
        forced as its configuration holds it. A lectern circuit, a note
        circuit and a rail circuit each have one driver, so each is thrown
        exactly once."""
        for sweep in _held(redstone_cases.SETTLE_SWEEPS):
            if sweep == "sensor_settle":
                self.assertEqual([case.index for case in _sweep(sweep)
                                  if case.kind == "worked"], [])
                continue
            thrown = stood = 0
            circuits = _circuits(sweep)
            for number, cases in circuits.items():
                rest = cases[0]
                for case in cases:
                    if case.kind == "stood":
                        spine = next(each for each in _circuit_of(sweep, number).spines
                                     if each.lever == case.driver)
                        found = settle(_view(rest), sorted(rest.cells),
                                       forced={case.driver: case.cells[case.driver]})
                        dust = found.states[spine.stood]
                        self.assertIsInstance(dust, Unknown, f"{sweep} circuit {number}")
                        self.assertIn(spine.floor, dust.cells, f"{sweep} circuit {number}")
                        self.assertEqual(case.game, ("0",), f"{sweep} circuit {number}")
                        stood += 1
                        continue
                    if case.kind != "worked":
                        continue
                    lever = rest.cells[case.driver]
                    if sweep == "lectern_settle":
                        self.assertEqual(redstone._lectern_rest(lever), "lectern")
                        turned = case.cells[case.driver]
                        self.assertEqual(redstone._lectern_rest(turned), "lectern")
                    else:
                        self.assertEqual(_family(lever), "lever")
                        turned = worked(lever)
                    self.assertEqual(case.cells[case.driver], turned)
                    found = settle(_view(rest), sorted(rest.cells),
                                   forced={case.driver: turned})
                    self.assertSettled(found, rest.cells, case, f"{sweep} circuit "
                                       f"{number}, the lever at {case.driver} thrown",
                                       rest.tiles)
                    thrown += 1
            if sweep in ("lectern_settle", "note_settle", "rail_settle"):
                # One driver a circuit, each worked once: a lectern circuit's
                # first lectern, a note circuit's one lever, a rail circuit's
                # one lever beside the first rail of its run.
                self.assertEqual(thrown, len(circuits), sweep)
            else:
                self.assertGreater(thrown, len(circuits) - stood, sweep)
            if sweep == "trapdoor_settle":
                self.assertGreater(stood, 0, sweep)

    def test_a_twin_is_its_thrown_configuration_with_the_end_load_flipped(self):
        """Each twin is the configuration before it -- its lever thrown --
        with that spine's end load alone flipped -- a lamp's light, or a
        dropper's ``triggered`` -- its reading with it and its tiles as they
        were, and ``rest_state`` names that load and nothing else, where
        over the thrown configuration it names nothing. A sensor circuit's
        twin is its rest so flipped, one a spine, its driver the spine's
        detector. A trapdoor circuit's end is a trapdoor, whose twin flips
        ``powered`` alone, ``open`` left as the signal has it, so its
        reading, ``open`` or ``shut``, is the thrown configuration's. A rail
        circuit's end is the last powered or activator rail of its run,
        whose twin flips ``powered``, which is its reading too."""
        for sweep in _held(redstone_cases.SETTLE_SWEEPS):
            twins = expected = 0
            for number, cases in _circuits(sweep).items():
                spines = _circuit_of(sweep, number).spines
                by_index = {case.index: case for case in cases}
                if sweep == "sensor_settle":
                    expected += len(spines)
                for case in cases:
                    if case.kind != "twin":
                        continue
                    if sweep == "sensor_settle":
                        active = cases[0]
                        self.assertEqual(active.kind, "rest")
                        self.assertIn(case.driver, [spine.lever for spine in spines])
                    else:
                        active = by_index[case.index - 1]
                        self.assertEqual((active.kind, active.driver),
                                         ("worked", case.driver))
                    end = next(spine.end for spine in spines if spine.lever == case.driver)
                    where = f"{sweep} circuit {number}, the lever at {case.driver} thrown"
                    self.assertEqual(_parted(case.cells, active.cells), [end], where)
                    was = active.cells[end]
                    self.assertEqual(case.cells[end], _flipped_load(was), where)
                    self.assertEqual(_parted(case.loads, active.loads),
                                     [] if "open" in was.properties else [end], where)
                    _assert_same(self, _tile_texts(case.tiles), _tile_texts(active.tiles),
                                 f"{where}: tiles")
                    faults = rest_state(_view(case)).faults
                    self.assertEqual([(fault.cell, fault.props) for fault in faults],
                                     [(end, (_load_key(was),))], where)
                    self.assertEqual(rest_state(_view(active)).faults, (), where)
                    twins += 1
            if sweep != "sensor_settle":
                expected = sum(case.kind == "worked" for case in _sweep(sweep))
            self.assertEqual(twins, expected, sweep)

    def test_the_game_found_each_configuration_at_rest_and_each_twins_load_not(self):
        """What the probe required of the game beyond agreeing with the
        model, as the committed answers keep it: every cell the model judges
        at rest asked of -- the families, and in an items circuit the
        containers judged at rest beside them -- and in a rest or thrown
        configuration every one at rest (each shape update ``same``, the
        neighbor update ``none``, or for a comparator one lone tick whose run
        changes nothing); in a twin every one but its flipped load, which is
        not -- or the twin would show nothing. A sensor circuit's observers
        and detectors are asked too, the model judging them at rest by a
        table of their own (``SENSOR_RESTS``), an unpowered observer at rest
        where its shape update from the side it faces schedules its pulse
        (``same+tick:2:NORMAL``), which only a change of the cell it watches
        sends; and its twin is its rest with a load flipped. A trapdoor
        circuit's ``stood`` case asks one thing, whether the dust standing on
        the trapdoor its line opens survives with that trapdoor open, and the
        game said no. A rail circuit asks its rails alone, never its lever: a
        powered or activator rail ``has`` and its chain forward and back, at
        rest where its stored ``powered`` is what they give
        (``PoweredRailBlock.updateState``, the probe's
        ``rail_settle_rests``), and a plain rail ``has`` alone, which its
        line, no curve and no slope, leaves at rest whatever it answers."""
        for sweep in _held(redstone_cases.SETTLE_SWEEPS):
            for number, cases in _circuits(sweep).items():
                by_index = {case.index: case for case in cases}
                for case in cases:
                    where = f"{sweep} circuit {number} ({case.kind}, index {case.index})"
                    answers = _game_answers(case)
                    if case.kind == "stood":
                        dust = next(each.stood for each in _circuit_of(sweep, number).spines
                                    if each.lever == case.driver)
                        self.assertEqual(answers, {dust: {"survives": "0"}}, where)
                        continue
                    if sweep == "rail_settle":
                        self.assertEqual(sorted(answers), sorted(
                            cell for cell, state in case.cells.items()
                            if _family(state) in _RAIL_FAMILIES), where)
                        restless = sorted(cell for cell, said in answers.items()
                                          if not _rail_game_rests(said, case.cells[cell]))
                    else:
                        self.assertEqual(sorted(answers), sorted(
                            cell for cell, state in case.cells.items()
                            if _judged(state) or _sensor_rest(state)
                            or _lectern_rest(state) or _bulb_rest(state)), where)
                        restless = sorted(
                            cell for cell, said in answers.items()
                            if not _game_rests(said, _watching(case.cells[cell])))
                    if case.kind == "twin":
                        base = (cases[0] if sweep == "sensor_settle"
                                else by_index[case.index - 1])
                        self.assertEqual(restless, _parted(case.cells, base.cells), where)
                    else:
                        self.assertEqual(restless, [], where)

    def test_each_family_of_the_items_changes_at_an_update_center_in_words_d7_allows(self):
        """Over the committed item_update sweep, the report on each center
        holds each family of the items changing -- the comparator, the
        hopper, the dispenser and the dropper -- the sweep's strata keeping
        every kind of change the game showed: a comparator that would break
        at a shape update from below, and each family going stale at its
        neighbor update. And D7 over every report the items' sweeps make --
        each hand case's, beside every answer the model gives its
        questions, each update center's and each analog comparator's, and
        each item settle configuration's: no message says a word only a
        verdict may say."""
        items = {"comparator", "hopper", "dispenser", "dropper"}
        self.assertLessEqual(items, set(FAMILIES.values()))
        texts, reasons = [], set()
        for case in _sweep("hand_items"):
            view = _view(case)
            report = rest_state(view)
            texts += [report.text(), repr(report)]
            texts += [str(each) for each in report.faults + report.unjudged]
            texts += redstone_cases.answers(view, case.asks, case.center)
        for case in _sweep("item_update") + _sweep("analog"):
            report = rest_state(_view(case), [case.center])
            texts += [report.text(), repr(report)]
            texts += [str(each) for each in report.faults + report.unjudged]
            if case.sweep == "item_update":
                reasons.update((fault.kind, fault.by.split(":")[0], _family(fault.block))
                               for fault in report.faults)
        for case in _sweep("item_settle"):
            report = rest_state(_view(case))
            texts += [report.text(), repr(report)]
            texts += [str(each) for each in report.faults + report.unjudged]
        changed = {family for _kind, _by, family in reasons}
        self.assertEqual(sorted(items - changed), [], "a family of the items no committed "
                         "update center changes")
        self.assertIn(("breaks", "shape", "comparator"), reasons)
        for family in sorted(items):
            self.assertIn(("stale", "neighbor", family), reasons, family)
        for text in texts:
            self.assertEqual(barred_words(text), [], text)

    def test_the_values_read_each_committed_container_as_the_model_does_or_not_at_all(self):
        """The values of ``craft.contents`` and the model read one container
        alike, so the writer and the model never see two contents in one
        cell. Every tile of a container in the committed sample, laid over
        the game's own empty block entity of its kind at each DataVersion
        the contents probe read (``fixtures/contents.json``), as the game
        would save it, is read by ``Contents.read`` either raw -- kept as
        stored, no stack claimed -- or as the stacks ``stored_items`` reads,
        by slot, item and count, nothing dropped and nothing unread. The
        hand cases the two read otherwise on purpose read raw: a count past
        99, which the bytecode loads as 1, and an entry a later one at its
        slot replaces -- where the formula over what ``stored_items`` reads
        gives what the game's comparator read (its ``input``).

        The second case leaves its first entry's ``Slot`` out, which
        ``Contents.read`` refuses before it reaches the entry after it. So
        it is read again with that slot written out as 0, where the game
        loads an entry that names none (the codec's default, as
        ``_plan.stored_items`` says): two entries naming one slot, which
        read raw, and which ``stored_items`` reads as it reads the case
        committed, the first dropped -- while the same two entries at slots
        0 and 1 read as the stacks ``stored_items`` reads, so it is the one
        slot named twice that reads raw."""
        fixture = contents_cases.read_contents()
        # Each tile is read once a DataVersion: the sample repeats many.
        read, raw = {}, set()
        for case in _committed().document.cases:
            for cell, tile in _ordered_items(case.tiles or {}):
                kind = str(tile["id"])
                if kind not in contents.CONTAINERS:
                    continue
                text = to_snbt(tile)
                for version, empty in fixture.kinds[kind].empty.items():
                    if (version, text) not in read:
                        laid = parse_snbt(empty)
                        laid.update(tile)
                        value = contents.Contents.read(laid, version)
                        read[(version, text)] = value.raw
                        if not value.raw:
                            held = stored_items(laid, slots=fixture.kinds[kind].slots,
                                                data_version=version)
                            where = (f"{case.sweep} {case.index} at {cell}, DataVersion "
                                     f"{version}")
                            self.assertEqual((held.dropped, held.unread), ((), ()), where)
                            self.assertEqual([(slot, stack.item, stack.count)
                                              for slot, stack in value.items],
                                             [(stack.slot, stack.item, stack.count)
                                              for stack in held.stacks], where)
                    if read[(version, text)]:
                        raw.add((case.sweep, case.index, cell))
        self.assertGreater(sum(not each for each in read.values()), 50)
        rear = (0, 0, -1)
        for name, dropped in (("the_game_loads_a_lenient_count", 0),
                              ("a_later_entry_at_one_slot_replaces_the_first", 1)):
            case = next(each for each in _sweep("hand_items") if each.name == name)
            with self.subTest(case=name):
                self.assertIn(("hand_items", case.index, rear), raw)
                held = stored_items(case.tiles[rear], slots=5)
                self.assertEqual((len(held.dropped), held.unread), (dropped, ()))
                self.assertEqual(str(container_strength(
                    [(stack.count, stack.size) for stack in held.stacks], held.slots)),
                    case.game[case.asks.index("input")])
        tile = next(each for each in _sweep("hand_items")
                    if each.name == "a_later_entry_at_one_slot_replaces_the_first").tiles[rear]
        self.assertNotIn("Slot", tile["Items"][0])
        slotted = parse_snbt(to_snbt(tile))
        slotted["Items"][0]["Slot"] = TagByte(0)
        apart = parse_snbt(to_snbt(slotted))
        apart["Items"][1]["Slot"] = TagByte(1)
        hopper = fixture.kinds[str(tile["id"])]
        for version, empty in hopper.empty.items():
            committed, twice, once = (parse_snbt(empty) for _ in range(3))
            committed.update(tile)
            twice.update(slotted)
            once.update(apart)
            with self.subTest(version=version):
                self.assertTrue(contents.Contents.read(twice, version).raw)
                held = stored_items(twice, slots=hopper.slots, data_version=version)
                self.assertEqual(held, stored_items(committed, slots=hopper.slots,
                                                    data_version=version))
                self.assertEqual([text.partition(":")[0] for text in held.dropped],
                                 ["entry 0"])
                value = contents.Contents.read(once, version)
                kept = stored_items(once, slots=hopper.slots, data_version=version)
                self.assertFalse(value.raw)
                self.assertEqual((kept.dropped, kept.unread), ((), ()))
                self.assertEqual([(slot, stack.item, stack.count)
                                  for slot, stack in value.items],
                                 [(stack.slot, stack.item, stack.count)
                                  for stack in kept.stacks])
                self.assertEqual(len(kept.stacks), 2)


class HandTests(unittest.TestCase):
    """The probe's hand cases as the game answered them in the
    committed sample, one test a case, named for it: the hand sweep's,
    and the items', whose cases carry the block entities the game loaded
    (their tiles). Each says in words the cells that make the case and
    its tiles (``holds``), what the game answered there and the model
    answers through the probe's dispatcher, the value written out
    (``says``), and each twin as the case with the cells and the tiles it
    names changed (``twin``), answering the other way. The last test holds
    the class to the fixture: every hand case of either sweep named here,
    every answer a person stated for one written out."""

    #: The floor lever the hand cases throw.
    THROWN = "minecraft:lever[face=floor,facing=east,powered=true]"
    #: A thrown lever hung on the block west of it.
    HUNG = "minecraft:lever[face=wall,facing=east,powered=true]"
    HOPPER = "minecraft:hopper[enabled=true,facing=down]"
    BOTTOM_SLAB = "minecraft:smooth_stone_slab[type=bottom,waterlogged=false]"
    TOP_SLAB = "minecraft:smooth_stone_slab[type=top,waterlogged=false]"
    TRAPDOOR = ("minecraft:oak_trapdoor[facing=north,half=bottom,open=false,"
                "powered=false,waterlogged=false]")
    #: The cells round the comparator of the items' hand cases, which faces
    #: north from ``O``: the cell it reads behind it, the one past that,
    #: and the cell east of it, one of its sides.
    REAR, PAST, EAST = (0, 0, -1), (0, 0, -2), (1, 0, 0)
    #: A dropper facing up, as it rests unpowered and as it is once fired.
    DROPPER = "minecraft:dropper[facing=up,triggered=false]"
    TRIGGERED = "minecraft:dropper[facing=up,triggered=true]"
    #: A wall lever, thrown, hung on the block east of it.
    HUNG_WEST = "minecraft:lever[face=wall,facing=west,powered=true]"

    def case(self, name):
        """The committed hand case called ``name``, of either hand sweep."""
        for case in _hand_cases():
            if case.name == name:
                return case
        self.fail(f"no committed hand case is called {name}")

    def holds(self, name, cells, tiles=None):
        """The committed case ``name`` holds each of ``cells`` as the game
        loads it, air meaning that nothing is listed there, and ``tiles``
        (``{cell: tag or SNBT}``) are its block entities, every one, as the
        game was given them: none where none are given."""
        found = self.case(name).cells
        for cell, text in cells.items():
            state = loads_as(text)
            if state.name in AIR_BLOCKS:
                self.assertNotIn(cell, found, f"{name}: {cell}")
            else:
                self.assertEqual(found.get(cell), state, f"{name}: {cell}")
        _assert_same(self, _tile_texts(self.case(name).tiles),
                     _tile_texts({cell: _tag(tag) for cell, tag in (tiles or {}).items()}),
                     f"{name}: tiles")

    def twin(self, name, of, changed, tiles=None):
        """The committed case ``name`` is the case ``of`` with ``changed``
        laid over it, and nothing else (air: the cell left empty), its tiles
        ``of``'s with ``tiles`` laid over them (None: the cell's taken
        away)."""
        laid = dict(self.case(of).cells)
        for cell, text in changed.items():
            state = loads_as(text)
            if state.name in AIR_BLOCKS:
                laid.pop(cell, None)
            else:
                laid[cell] = state
        _assert_same(self, _ordered_items(self.case(name).cells), _ordered_items(laid),
                     f"{name}, against {of} changed at {sorted(changed)}")
        laid_tiles = dict(self.case(of).tiles or {})
        for cell, tag in (tiles or {}).items():
            if tag is None:
                laid_tiles.pop(cell, None)
            else:
                laid_tiles[cell] = _tag(tag)
        _assert_same(self, _tile_texts(self.case(name).tiles), _tile_texts(laid_tiles),
                     f"{name}'s tiles, against {of}'s changed at {sorted(tiles or {})}")

    def says(self, name, token, value):
        """In the committed case ``name`` the game answered ``token`` with
        ``value``, a person's statement of it (``expect``) where there is
        one says the same, and the model answers ``value`` over the case's
        cells and tiles."""
        case = self.case(name)
        self.assertIn(token, case.asks, f"{name} does not ask {token}")
        self.assertEqual(case.game[case.asks.index(token)], value, f"the game: {name}, {token}")
        if token in case.expect:
            self.assertEqual(case.expect[token], value, f"the statement: {name}, {token}")
        self.assertEqual(redstone_cases.answer(_view(case), token, case.center),
                         value, f"the model: {name}, {token}")

    def test_dot_gives_nothing_sideways(self):
        """A dot gives its power to the block under it and nothing beside it
        or over it; a cross gives it beside it too. (``own:<d>`` is what the
        block gives the cell on the side opposite ``d``.)"""
        self.holds("dot_gives_nothing_sideways",
                   {(0, -1, 0): STONE, O: dot(15), (1, 0, 0): GLASS})
        self.says("dot_gives_nothing_sideways", "own:west", "0")
        self.says("dot_gives_nothing_sideways", "own:up", "15")
        self.says("dot_gives_nothing_sideways", "own:down", "0")
        self.twin("cross_gives_sideways", "dot_gives_nothing_sideways", {O: dust(15)})
        self.says("cross_gives_sideways", "own:west", "15")
        self.says("cross_gives_sideways", "own:up", "15")
        self.says("cross_gives_sideways", "own:down", "0")

    def test_dust_powers_the_block_under_it(self):
        """Dust powers the block it stands on strongly, and the block a lamp
        beside it; glass under the dust passes nothing on."""
        self.holds("dust_powers_the_block_under_it",
                   {O: STONE, (0, 1, 0): dust(15), (1, 0, 0): LAMP, (1, -1, 0): STONE})
        self.says("dust_powers_the_block_under_it", "has@1,0,0", "1")
        self.twin("dust_on_glass_powers_nothing_beside_it", "dust_powers_the_block_under_it",
                  {O: GLASS})
        self.says("dust_on_glass_powers_nothing_beside_it", "has@1,0,0", "0")

    def test_dust_powers_the_block_it_points_into(self):
        """A line of dust from a thrown lever points into a stone block and
        powers it, and the block the lamp past it; with dust beside its last
        cell on both sides, that cell points ahead no longer."""
        self.holds("dust_powers_the_block_it_points_into", {
            (-3, 0, 0): self.THROWN, (-2, 0, 0): dust(15, north="none", south="none"),
            (-1, 0, 0): dust(14, north="none", south="none"), O: STONE, (1, 0, 0): LAMP})
        self.says("dust_powers_the_block_it_points_into", "has@1,0,0", "1")
        self.twin("dust_that_turns_aside_powers_nothing_ahead",
                  "dust_powers_the_block_it_points_into",
                  {(-1, 0, 1): dust(14), (-1, 0, -1): dust(14), (-1, -1, 1): STONE,
                   (-1, -1, -1): STONE})
        self.says("dust_that_turns_aside_powers_nothing_ahead", "has@1,0,0", "0")

    def test_dust_climbs_onto_glass(self):
        """Dust reaches the dust on the glass block beside it, one less; the
        dust on the glass does not come down to it, and off stone it does."""
        self.holds("dust_climbs_onto_glass",
                   {(0, -1, 0): STONE, O: dust(15), (1, 0, 0): GLASS, (1, 1, 0): dust(0)})
        self.says("dust_climbs_onto_glass", "incoming@1,1,0", "14")
        self.twin("dust_does_not_come_down_off_glass", "dust_climbs_onto_glass",
                  {O: dust(0), (1, 1, 0): dust(15)})
        self.says("dust_does_not_come_down_off_glass", "incoming@0,0,0", "0")
        self.twin("dust_comes_down_off_stone", "dust_does_not_come_down_off_glass",
                  {(1, 0, 0): STONE})
        self.says("dust_comes_down_off_stone", "incoming@0,0,0", "14")

    def test_a_conductor_over_the_dust_cuts_the_climb(self):
        """A block that conducts, over the low dust, cuts the step down off
        the stone: 0, where without it the dust comes down at 14."""
        self.twin("a_conductor_over_the_dust_cuts_the_climb", "dust_comes_down_off_stone",
                  {(0, 1, 0): STONE})
        self.says("a_conductor_over_the_dust_cuts_the_climb", "incoming@0,0,0", "0")
        self.says("dust_comes_down_off_stone", "incoming@0,0,0", "14")

    def test_a_conductor_hides_dust_from_dust(self):
        """Dust past a stone block that dust powers reads 15 off the block
        (``best``), but the wire's own read (``block``) lowers dust's signal
        while it asks, so the block gives it nothing and its target is 0; a
        powered repeater in the stone's place gives it 15."""
        self.holds("a_conductor_hides_dust_from_dust",
                   {(-1, 0, 0): dust(15), O: STONE, (1, 0, 0): dust(0)})
        self.says("a_conductor_hides_dust_from_dust", "block@1,0,0", "0")
        self.says("a_conductor_hides_dust_from_dust", "best@1,0,0", "15")
        self.says("a_conductor_hides_dust_from_dust", "target@1,0,0", "0")
        self.twin("a_repeater_passes_what_dust_cannot", "a_conductor_hides_dust_from_dust",
                  {O: repeater("west", powered=True)})
        self.says("a_repeater_passes_what_dust_cannot", "block@1,0,0", "15")
        self.says("a_repeater_passes_what_dust_cannot", "best@1,0,0", "15")
        self.says("a_repeater_passes_what_dust_cannot", "target@1,0,0", "15")

    def test_a_torch_on_a_strongly_powered_block_goes_dark(self):
        """A thrown lever hung on a torch's stone powers it strongly: the
        torch is fed, and goes dark two ticks after its next neighbor update;
        hung on glass, which no lever powers, it leaves the torch lit."""
        self.holds("a_torch_on_a_strongly_powered_block_goes_dark",
                   {O: STONE, (0, 1, 0): TORCH, (1, 0, 0): self.HUNG})
        self.says("a_torch_on_a_strongly_powered_block_goes_dark", "fed@0,1,0", "1")
        self.says("a_torch_on_a_strongly_powered_block_goes_dark", "neighbor@0,1,0",
                  "tick:2:NORMAL")
        self.twin("a_torch_on_glass_stays_lit", "a_torch_on_a_strongly_powered_block_goes_dark",
                  {O: GLASS})
        self.says("a_torch_on_glass_stays_lit", "fed@0,1,0", "0")
        self.says("a_torch_on_glass_stays_lit", "neighbor@0,1,0", "none")

    def test_a_repeater_takes_its_input_at_its_facing(self):
        """A repeater facing west takes the dust west of it, 15, and turns on
        two ticks after its next neighbor update, at the priority ``HIGH``;
        facing east it takes nothing and stays as it is."""
        self.holds("a_repeater_takes_its_input_at_its_facing", {
            (-2, 0, 0): self.THROWN, (-1, 0, 0): dust(15, north="none", south="none"),
            O: repeater("west")})
        self.says("a_repeater_takes_its_input_at_its_facing", "input", "15")
        self.says("a_repeater_takes_its_input_at_its_facing", "neighbor", "tick:2:HIGH")
        self.twin("a_repeater_facing_away_takes_nothing",
                  "a_repeater_takes_its_input_at_its_facing", {O: repeater("east")})
        self.says("a_repeater_facing_away_takes_nothing", "input", "0")
        self.says("a_repeater_facing_away_takes_nothing", "neighbor", "none")

    def test_a_powered_diode_beside_locks_a_repeater(self):
        """A powered repeater pointing into a repeater's side locks it, and a
        shape update from that side writes the lock; powered dust there locks
        nothing, a repeater's side reading diodes alone."""
        self.holds("a_powered_diode_beside_locks_a_repeater",
                   {O: repeater("north"), (1, 0, 0): repeater("east", powered=True)})
        self.says("a_powered_diode_beside_locks_a_repeater", "locked", "1")
        self.says("a_powered_diode_beside_locks_a_repeater", "shape:east",
                  "minecraft:repeater[delay=1,facing=north,locked=true,powered=false]")
        self.twin("powered_dust_beside_does_not_lock", "a_powered_diode_beside_locks_a_repeater",
                  {(1, 0, 0): dust(15)})
        self.says("powered_dust_beside_does_not_lock", "locked", "0")
        self.says("powered_dust_beside_does_not_lock", "shape:east", "same")

    def test_a_locked_repeater_holds_either_way(self):
        """A repeater locked by a powered repeater at its side holds:
        powered with nothing at its input, or unpowered with a thrown lever
        feeding it, its neighbor update does nothing."""
        self.holds("a_locked_repeater_holds_either_way", {
            O: repeater("north", locked=True, powered=True),
            (1, 0, 0): repeater("east", powered=True)})
        self.says("a_locked_repeater_holds_either_way", "neighbor", "none")
        self.twin("a_locked_repeater_holds_unpowered", "a_locked_repeater_holds_either_way",
                  {O: repeater("north", locked=True), (0, 0, -1): self.THROWN})
        self.says("a_locked_repeater_holds_unpowered", "neighbor", "none")

    def test_a_lamp_lights_at_once(self):
        """A lamp a thrown lever powers lights at its next neighbor update; a
        lit lamp whose lever is off goes dark four ticks after it."""
        self.holds("a_lamp_lights_at_once", {O: LAMP, (1, 0, 0): self.THROWN})
        self.says("a_lamp_lights_at_once", "neighbor", "set:minecraft:redstone_lamp[lit=true]")
        self.twin("a_lamp_goes_dark_after_4", "a_lamp_lights_at_once",
                  {O: LAMP_LIT, (1, 0, 0): LEVER_OFF})
        self.says("a_lamp_goes_dark_after_4", "neighbor", "tick:4:NORMAL")

    def test_block_power_15_needs_no_dust(self):
        """Dust beside a block of redstone takes 15 from the block itself,
        not 14 from the dust at 15 on its other side."""
        self.holds("block_power_15_needs_no_dust",
                   {O: dust(3), (1, 0, 0): BLOCK, (-1, 0, 0): dust(15)})
        self.says("block_power_15_needs_no_dust", "target", "15")
        self.says("block_power_15_needs_no_dust", "block", "15")

    def test_a_lever_strongly_powers_what_it_hangs_on(self):
        """A thrown lever powers the block it hangs on strongly, and the
        block a lamp beside it; hung on another block beside the stone, it
        gives the stone weak power, which no block hands on."""
        self.holds("a_lever_strongly_powers_what_it_hangs_on",
                   {O: STONE, (1, 0, 0): self.HUNG, (-1, 0, 0): LAMP})
        self.says("a_lever_strongly_powers_what_it_hangs_on", "has@-1,0,0", "1")
        self.twin("a_lever_beside_a_block_powers_it_weakly",
                  "a_lever_strongly_powers_what_it_hangs_on",
                  {(1, 0, 0): "minecraft:lever[face=wall,facing=north,powered=true]",
                   (1, 0, 1): STONE})
        self.says("a_lever_beside_a_block_powers_it_weakly", "has@-1,0,0", "0")

    def test_dust_climbs_a_trapdoor_side_on(self):
        """Dust beside a closed bottom trapdoor with dust on it joins that
        dust to the side, the trapdoor showing it no full face; glass shows
        one, and the dust climbs it; a block that conducts over the low dust
        cuts the join off."""
        self.holds("dust_climbs_a_trapdoor_side_on", {
            (0, -1, 0): STONE, O: dust(0), (1, 0, 0): self.TRAPDOOR, (1, 1, 0): dust(0)})
        self.says("dust_climbs_a_trapdoor_side_on", "side:east", "side")
        self.twin("dust_climbs_glass_up", "dust_climbs_a_trapdoor_side_on", {(1, 0, 0): GLASS})
        self.says("dust_climbs_glass_up", "side:east", "up")
        self.twin("a_conductor_over_the_dust_stops_the_trapdoor_climb",
                  "dust_climbs_a_trapdoor_side_on", {(0, 1, 0): STONE})
        self.says("a_conductor_over_the_dust_stops_the_trapdoor_climb", "side:east", "none")

    def test_dust_stands_on_a_hopper(self):
        """Dust stands on a hopper, and rests; on a bottom slab it cannot,
        and a shape update from below or its neighbor update takes it."""
        self.holds("dust_stands_on_a_hopper", {(0, -1, 0): self.HOPPER, O: dust(0)})
        self.says("dust_stands_on_a_hopper", "survives", "1")
        self.says("dust_stands_on_a_hopper", "shape:down", "same")
        self.says("dust_stands_on_a_hopper", "neighbor", "none")
        self.twin("dust_falls_off_a_bottom_slab", "dust_stands_on_a_hopper",
                  {(0, -1, 0): self.BOTTOM_SLAB})
        self.says("dust_falls_off_a_bottom_slab", "survives", "0")
        self.says("dust_falls_off_a_bottom_slab", "shape:down", "air")
        self.says("dust_falls_off_a_bottom_slab", "neighbor", "remove")

    def test_a_torch_whose_dust_returns_to_its_block_never_rests(self):
        """A wall torch whose dust runs round back into the block it hangs
        on has no rest: lit, the block is powered and the torch would go
        dark, and dark, nothing powers it and it would light, two ticks
        after its next neighbor update either way. ``settle`` finds the
        loop and names no state for it (the model's alone: the game was
        asked one update)."""
        loop = ((2, 0, 0), (2, 0, 1), (2, 0, 2), (1, 0, 2), (0, 0, 2), (0, 0, 1))
        self.holds("a_torch_whose_dust_returns_to_its_block_never_rests", {
            O: STONE, (1, 0, 0): WALL_TORCH_EAST,
            **{cell: dust(power) for cell, power in zip(loop, range(15, 9, -1))}})
        self.says("a_torch_whose_dust_returns_to_its_block_never_rests", "neighbor@1,0,0",
                  "tick:2:NORMAL")
        self.twin("the_torch_loop_unlit_has_no_rest",
                  "a_torch_whose_dust_returns_to_its_block_never_rests", {
                      (1, 0, 0): "minecraft:redstone_wall_torch[facing=east,lit=false]",
                      **{cell: dust(0) for cell in loop}})
        self.says("the_torch_loop_unlit_has_no_rest", "neighbor@1,0,0", "tick:2:NORMAL")
        for name in ("a_torch_whose_dust_returns_to_its_block_never_rests",
                     "the_torch_loop_unlit_has_no_rest"):
            cells = self.case(name).cells
            settled = settle(view_of(cells), sorted(cells))
            with self.subTest(case=name):
                self.assertIsInstance(settled.states[(1, 0, 0)], Unknown)
                self.assertEqual(settled.loops, (tuple(sorted(((1, 0, 0),) + loop)),))

    def test_a_lever_without_its_wall_breaks(self):
        """A wall lever with nothing behind it breaks at a shape update from
        that side; on stone it stays."""
        self.holds("a_lever_without_its_wall_breaks",
                   {O: AIR, (1, 0, 0): "minecraft:lever[face=wall,facing=east,powered=false]"})
        self.says("a_lever_without_its_wall_breaks", "shape:west@1,0,0", "air")
        self.twin("a_lever_on_its_wall_stays", "a_lever_without_its_wall_breaks", {O: STONE})
        self.says("a_lever_on_its_wall_stays", "shape:west@1,0,0", "same")

    def test_a_repeater_stands_on_glass(self):
        """A repeater stands on glass, whose top is rigid; a bottom slab's
        top is not, and a repeater there does not."""
        self.holds("a_repeater_stands_on_glass", {(0, -1, 0): GLASS, O: repeater("north")})
        self.says("a_repeater_stands_on_glass", "survives", "1")
        self.twin("a_repeater_falls_off_a_bottom_slab", "a_repeater_stands_on_glass",
                  {(0, -1, 0): self.BOTTOM_SLAB})
        self.says("a_repeater_falls_off_a_bottom_slab", "survives", "0")

    def test_a_torch_does_not_stand_on_a_hopper(self):
        """A torch needs the middle of the top under it: a hopper's is open,
        and a shape update from below takes the torch; a top slab's is
        whole, and it stands."""
        self.holds("a_torch_does_not_stand_on_a_hopper", {(0, -1, 0): self.HOPPER, O: TORCH})
        self.says("a_torch_does_not_stand_on_a_hopper", "survives", "0")
        self.says("a_torch_does_not_stand_on_a_hopper", "shape:down", "air")
        self.twin("a_torch_stands_on_a_top_slab", "a_torch_does_not_stand_on_a_hopper",
                  {(0, -1, 0): self.TOP_SLAB})
        self.says("a_torch_stands_on_a_top_slab", "survives", "1")
        self.says("a_torch_stands_on_a_top_slab", "shape:down", "same")

    def test_a_dot_with_nothing_round_it_rests(self):
        """A dot on stone with nothing round it rests: no shape update
        changes it and its neighbor update does nothing. Beside a thrown
        lever it would become a line toward the lever at a shape update from
        over it or from the lever's side, and take 15 at its neighbor update,
        a dot as stored still."""
        self.holds("a_dot_with_nothing_round_it_rests", {(0, -1, 0): STONE, O: dot(0)})
        self.says("a_dot_with_nothing_round_it_rests", "shape:down", "same")
        self.says("a_dot_with_nothing_round_it_rests", "shape:up", "same")
        self.says("a_dot_with_nothing_round_it_rests", "shape:north", "same")
        self.says("a_dot_with_nothing_round_it_rests", "shape:south", "same")
        self.says("a_dot_with_nothing_round_it_rests", "shape:west", "same")
        self.says("a_dot_with_nothing_round_it_rests", "shape:east", "same")
        self.says("a_dot_with_nothing_round_it_rests", "neighbor", "none")
        self.twin("a_dot_beside_a_lever_becomes_a_line", "a_dot_with_nothing_round_it_rests",
                  {(1, 0, 0): self.THROWN, (1, -1, 0): STONE})
        self.says("a_dot_beside_a_lever_becomes_a_line", "shape:down", "same")
        self.says("a_dot_beside_a_lever_becomes_a_line", "shape:up",
                  "minecraft:redstone_wire[east=side,north=none,power=0,south=none,west=side]")
        self.says("a_dot_beside_a_lever_becomes_a_line", "shape:north", "same")
        self.says("a_dot_beside_a_lever_becomes_a_line", "shape:south", "same")
        self.says("a_dot_beside_a_lever_becomes_a_line", "shape:west", "same")
        self.says("a_dot_beside_a_lever_becomes_a_line", "shape:east",
                  "minecraft:redstone_wire[east=side,north=none,power=0,south=none,west=side]")
        self.says("a_dot_beside_a_lever_becomes_a_line", "neighbor",
                  "set:minecraft:redstone_wire[east=none,north=none,power=15,south=none,"
                  "west=none]")

    # -- The hand cases of the items ------------------------------------------

    def test_a_hopper_locks_where_something_powers_it(self):
        """A hopper a thrown lever beside it powers locks at its next
        neighbor update, ``enabled`` being that nothing powers it
        (``HopperBlock.checkPoweredState``, javap, 26.3); with the lever
        off nothing does, and the update does nothing."""
        self.holds("a_hopper_locks_where_something_powers_it",
                   {O: HOPPER, self.EAST: self.THROWN}, {O: bare("hopper")})
        self.says("a_hopper_locks_where_something_powers_it", "has", "1")
        self.says("a_hopper_locks_where_something_powers_it", "neighbor",
                  "set:minecraft:hopper[enabled=false,facing=down]")
        self.twin("a_hopper_locks_where_something_powers_it_twin",
                  "a_hopper_locks_where_something_powers_it", {self.EAST: LEVER_OFF})
        self.says("a_hopper_locks_where_something_powers_it_twin", "has", "0")
        self.says("a_hopper_locks_where_something_powers_it_twin", "neighbor", "none")

    def test_a_locked_hopper_unlocks_when_nothing_powers_it(self):
        """A locked hopper nothing powers unlocks at its next neighbor
        update; a block of redstone beside it keeps it locked."""
        self.holds("a_locked_hopper_unlocks_when_nothing_powers_it",
                   {O: hopper_into(enabled=False)}, {O: bare("hopper")})
        self.says("a_locked_hopper_unlocks_when_nothing_powers_it", "neighbor",
                  "set:minecraft:hopper[enabled=true,facing=down]")
        self.twin("a_locked_hopper_unlocks_when_nothing_powers_it_twin",
                  "a_locked_hopper_unlocks_when_nothing_powers_it",
                  {self.EAST: BLOCK, (1, -1, 0): STONE})
        self.says("a_locked_hopper_unlocks_when_nothing_powers_it_twin", "neighbor", "none")

    def test_a_hopper_ticks_on_its_own(self):
        """A hopper's block entity ticks on its own, moving items with no
        update to set it off (``HopperBlock.getTicker``); a comparator's
        does not."""
        self.holds("a_hopper_ticks_on_its_own", {O: HOPPER}, {O: bare("hopper")})
        self.says("a_hopper_ticks_on_its_own", "ticks", "1")
        self.twin("a_hopper_ticks_on_its_own_twin", "a_hopper_ticks_on_its_own",
                  {O: comparator()}, {O: output(0)})
        self.says("a_hopper_ticks_on_its_own_twin", "ticks", "0")

    def test_a_dropper_fires_on_the_rising_edge(self):
        """A dropper a thrown lever powers fires four ticks after its next
        neighbor update, triggered at once (``DispenserBlock.neighborChanged``,
        javap, 26.3: the tick, then the state); triggered already, the
        update does nothing."""
        self.holds("a_dropper_fires_on_the_rising_edge",
                   {O: self.DROPPER, self.EAST: self.THROWN}, {O: bare("dropper")})
        self.says("a_dropper_fires_on_the_rising_edge", "neighbor",
                  "tick:4:NORMAL+set:minecraft:dropper[facing=up,triggered=true]")
        self.twin("a_dropper_fires_on_the_rising_edge_twin",
                  "a_dropper_fires_on_the_rising_edge", {O: self.TRIGGERED})
        self.says("a_dropper_fires_on_the_rising_edge_twin", "neighbor", "none")

    def test_a_dispenser_answers_power_at_the_cell_above(self):
        """A dispenser fires where the cell above it is powered, though
        nothing powers its own: a thrown lever hung on the stone beside that
        cell. Hung one block higher, the lever powers nothing the dispenser
        reads, and the update does nothing."""
        self.holds("a_dispenser_answers_power_at_the_cell_above",
                   {O: "minecraft:dispenser[facing=north,triggered=false]",
                    (1, 1, 0): self.HUNG_WEST, (2, 1, 0): STONE}, {O: bare("dispenser")})
        self.says("a_dispenser_answers_power_at_the_cell_above", "has", "0")
        self.says("a_dispenser_answers_power_at_the_cell_above", "has@0,1,0", "1")
        self.says("a_dispenser_answers_power_at_the_cell_above", "neighbor",
                  "tick:4:NORMAL+set:minecraft:dispenser[facing=north,triggered=true]")
        self.twin("a_dispenser_answers_power_at_the_cell_above_twin",
                  "a_dispenser_answers_power_at_the_cell_above",
                  {(1, 1, 0): AIR, (2, 1, 0): AIR, (1, 2, 0): self.HUNG_WEST,
                   (2, 2, 0): STONE})
        self.says("a_dispenser_answers_power_at_the_cell_above_twin", "has", "0")
        self.says("a_dispenser_answers_power_at_the_cell_above_twin", "has@0,1,0", "0")
        self.says("a_dispenser_answers_power_at_the_cell_above_twin", "neighbor", "none")

    def test_a_dropper_resets_when_nothing_powers_it(self):
        """A triggered dropper nothing powers resets at its next neighbor
        update; a thrown lever beside it keeps it triggered."""
        self.holds("a_dropper_resets_when_nothing_powers_it", {O: self.TRIGGERED},
                   {O: bare("dropper")})
        self.says("a_dropper_resets_when_nothing_powers_it", "neighbor",
                  "set:minecraft:dropper[facing=up,triggered=false]")
        self.twin("a_dropper_resets_when_nothing_powers_it_twin",
                  "a_dropper_resets_when_nothing_powers_it",
                  {self.EAST: self.THROWN, (1, -1, 0): STONE})
        self.says("a_dropper_resets_when_nothing_powers_it_twin", "neighbor", "none")

    def test_a_comparator_reads_a_hopper_by_the_formula(self):
        """A comparator reads the hopper behind it by the container formula
        (``AbstractContainerMenu.getRedstoneSignalFromContainer``): 41 iron
        ingots and four single stones are 2, which it would give and turn
        on at; 42 ingots are 3."""
        singles = [(slot, "stone", 1) for slot in range(1, 5)]
        self.holds("a_comparator_reads_a_hopper_by_the_formula",
                   {O: comparator(), self.REAR: HOPPER},
                   {O: output(0),
                    self.REAR: held("hopper", (0, "iron_ingot", 41), *singles)})
        self.says("a_comparator_reads_a_hopper_by_the_formula", "input", "2")
        self.says("a_comparator_reads_a_hopper_by_the_formula", "cout", "2")
        self.says("a_comparator_reads_a_hopper_by_the_formula", "con", "1")
        self.twin("a_comparator_reads_a_hopper_by_the_formula_twin",
                  "a_comparator_reads_a_hopper_by_the_formula", {},
                  {self.REAR: held("hopper", (0, "iron_ingot", 42), *singles)})
        self.says("a_comparator_reads_a_hopper_by_the_formula_twin", "input", "3")
        self.says("a_comparator_reads_a_hopper_by_the_formula_twin", "cout", "3")
        self.says("a_comparator_reads_a_hopper_by_the_formula_twin", "con", "1")

    def test_a_comparator_reads_a_chest_through_a_block(self):
        """Past a block that conducts, a comparator reads the chest beyond
        it, a stack of stone in 27 slots being 1, and the game looks there
        for a cat sitting on the chest and an item frame in its cell, and
        finds none; past glass, which conducts nothing, it reads the glass,
        0, and looks for nothing."""
        self.holds("a_comparator_reads_a_chest_through_a_block",
                   {O: comparator(), self.REAR: STONE, self.PAST: CHEST},
                   {O: output(0), self.PAST: held("chest", (0, "stone", 64))})
        self.says("a_comparator_reads_a_chest_through_a_block", "input",
                  "1+saw:Cat@0,1,-2+saw:ItemFrame@0,0,-2")
        self.twin("a_comparator_reads_a_chest_through_a_block_twin",
                  "a_comparator_reads_a_chest_through_a_block", {self.REAR: GLASS})
        self.says("a_comparator_reads_a_chest_through_a_block_twin", "input", "0")

    def test_a_comparator_subtracts_its_side(self):
        """In subtract mode a comparator gives its rear less its side: a
        hopper of 46 ingots, 3, less dust at 2 beside it, is 1, and it turns
        on; in compare mode it gives the 3 its side does not pass."""
        self.holds("a_comparator_subtracts_its_side",
                   {O: comparator(mode="subtract"), self.REAR: HOPPER, self.EAST: dust(2)},
                   {O: output(0), self.REAR: held("hopper", (0, "iron_ingot", 46))})
        self.says("a_comparator_subtracts_its_side", "alt", "2")
        self.says("a_comparator_subtracts_its_side", "cout", "1")
        self.says("a_comparator_subtracts_its_side", "con", "1")
        self.twin("a_comparator_subtracts_its_side_twin", "a_comparator_subtracts_its_side",
                  {O: comparator()})
        self.says("a_comparator_subtracts_its_side_twin", "alt", "2")
        self.says("a_comparator_subtracts_its_side_twin", "cout", "3")
        self.says("a_comparator_subtracts_its_side_twin", "con", "1")

    def test_a_side_above_the_rear_turns_it_off(self):
        """A side above the rear shuts a comparator off: a block of redstone
        at 15 beside it against a rear of 3 gives 0, and it stays off; dust
        at 3 beside it, the rear's own, passes the 3 in compare mode, and it
        turns on (``ComparatorBlock.shouldTurnOn``)."""
        self.holds("a_side_above_the_rear_turns_it_off",
                   {O: comparator(), self.REAR: HOPPER, self.EAST: BLOCK},
                   {O: output(0), self.REAR: held("hopper", (0, "iron_ingot", 46))})
        self.says("a_side_above_the_rear_turns_it_off", "cout", "0")
        self.says("a_side_above_the_rear_turns_it_off", "con", "0")
        self.twin("a_side_above_the_rear_turns_it_off_twin",
                  "a_side_above_the_rear_turns_it_off", {self.EAST: dust(3)})
        self.says("a_side_above_the_rear_turns_it_off_twin", "cout", "3")
        self.says("a_side_above_the_rear_turns_it_off_twin", "con", "1")

    def test_a_blocked_chest_reads_nothing(self):
        """A chest under a block that conducts reads 0, full or not, and the
        game looks for no cat on it (``ChestBlock.isChestBlockedAt``: the
        block first); under glass it reads its 27 stacks of stone, 15, and
        the game looks for a cat sitting on it."""
        full = held("chest", *((slot, "stone", 64) for slot in range(27)))
        self.holds("a_blocked_chest_reads_nothing",
                   {O: comparator(), self.REAR: CHEST, (0, 1, -1): STONE},
                   {O: output(0), self.REAR: full})
        self.says("a_blocked_chest_reads_nothing", "analog:south@0,0,-1", "0")
        self.says("a_blocked_chest_reads_nothing", "input", "0")
        self.twin("a_blocked_chest_reads_nothing_twin", "a_blocked_chest_reads_nothing",
                  {(0, 1, -1): GLASS})
        self.says("a_blocked_chest_reads_nothing_twin", "analog:south@0,0,-1",
                  "15+saw:Cat@0,1,-1")
        self.says("a_blocked_chest_reads_nothing_twin", "input", "15+saw:Cat@0,1,-1")

    def test_a_double_chest_reads_both_halves(self):
        """A chest half beside its other half reads the two as one container
        of 54 slots: 27 full stacks against an empty half are 8, and the
        game looks for a cat on each half; the half alone, its other half
        gone, reads its own 27 slots, 15."""
        full = held("chest", *((slot, "stone", 64) for slot in range(27)))
        self.holds("a_double_chest_reads_both_halves",
                   {O: comparator(), self.REAR: chest("east", "right"),
                    self.PAST: chest("east", "left")},
                   {O: output(0), self.REAR: full, self.PAST: bare("chest")})
        self.says("a_double_chest_reads_both_halves", "input",
                  "8+saw:Cat@0,1,-2+saw:Cat@0,1,-1")
        self.twin("a_double_chest_reads_both_halves_twin",
                  "a_double_chest_reads_both_halves",
                  {self.PAST: AIR, (0, -1, -2): AIR}, {self.PAST: None})
        self.says("a_double_chest_reads_both_halves_twin", "input", "15+saw:Cat@0,1,-1")

    def test_a_double_chest_sums_its_right_half_first(self):
        """A double chest sums its slots right half first, in float32
        (``CompoundContainer``, its first container the right half): the
        same two halves read 1 holding these stacks and 2 with the halves'
        contents swapped."""
        right = held("chest", (0, "stone", 4, 5), (1, "stone", 6, 7), (2, "stone", 4, 5))
        left = held("chest", (0, "stone", 3, 5), (1, "stone", 4, 5))
        self.holds("a_double_chest_sums_its_right_half_first",
                   {O: comparator(), self.REAR: chest("east", "right"),
                    self.PAST: chest("east", "left")},
                   {O: output(0), self.REAR: right, self.PAST: left})
        self.says("a_double_chest_sums_its_right_half_first", "input",
                  "1+saw:Cat@0,1,-2+saw:Cat@0,1,-1")
        self.twin("a_double_chest_sums_its_right_half_first_twin",
                  "a_double_chest_sums_its_right_half_first", {},
                  {self.REAR: left, self.PAST: right})
        self.says("a_double_chest_sums_its_right_half_first_twin", "input",
                  "2+saw:Cat@0,1,-2+saw:Cat@0,1,-1")

    def test_a_stale_comparator_ticks_to_its_reading(self):
        """A comparator off, storing 0, behind it a full hopper of ingots,
        schedules a tick two ticks after its next neighbor update, and the
        tick turns it on and stores 15 (``refreshOutputState``); on and
        storing 15 already, the update does nothing and its tick
        nothing."""
        iron = held("hopper", *((slot, "iron_ingot", 64) for slot in range(5)))
        self.holds("a_stale_comparator_ticks_to_its_reading",
                   {O: comparator(), self.REAR: HOPPER}, {O: output(0), self.REAR: iron})
        self.says("a_stale_comparator_ticks_to_its_reading", "neighbor", "tick:2:NORMAL")
        self.says("a_stale_comparator_ticks_to_its_reading", "tick",
                  "set:minecraft:comparator[facing=north,mode=compare,powered=true]+out:15")
        self.twin("a_stale_comparator_ticks_to_its_reading_twin",
                  "a_stale_comparator_ticks_to_its_reading", {O: comparator(powered=True)},
                  {O: output(15)})
        self.says("a_stale_comparator_ticks_to_its_reading_twin", "neighbor", "none")
        self.says("a_stale_comparator_ticks_to_its_reading_twin", "tick", "same")

    def test_a_subtract_comparator_keeps_a_powered_nobody_reads(self):
        """In subtract mode with its inputs equal -- a rear of 3 and dust at
        3 beside it -- a comparator stored on and at 0 schedules a tick at
        its next neighbor update whose run changes nothing: its output does
        not move, and in subtract mode its tick sets ``powered`` only where
        it does (``refreshOutputState``, javap, 26.3, 48-65). In compare mode
        the same comparator's tick stores the 3 it now gives."""
        self.holds("a_subtract_comparator_keeps_a_powered_nobody_reads",
                   {O: comparator(mode="subtract", powered=True), self.REAR: HOPPER,
                    self.EAST: dust(3)},
                   {O: output(0), self.REAR: held("hopper", (0, "iron_ingot", 46))})
        self.says("a_subtract_comparator_keeps_a_powered_nobody_reads", "neighbor",
                  "tick:2:NORMAL")
        self.says("a_subtract_comparator_keeps_a_powered_nobody_reads", "tick", "same")
        self.twin("a_subtract_comparator_keeps_a_powered_nobody_reads_twin",
                  "a_subtract_comparator_keeps_a_powered_nobody_reads",
                  {O: comparator(powered=True)})
        self.says("a_subtract_comparator_keeps_a_powered_nobody_reads_twin", "neighbor",
                  "tick:2:NORMAL")
        self.says("a_subtract_comparator_keeps_a_powered_nobody_reads_twin", "tick", "out:3")

    def test_a_comparator_gives_what_its_block_entity_stores(self):
        """A comparator that is on gives the output its block entity stores,
        9, whatever it reads; off, it gives nothing."""
        self.holds("a_comparator_gives_what_its_block_entity_stores",
                   {O: comparator(powered=True)}, {O: output(9)})
        self.says("a_comparator_gives_what_its_block_entity_stores", "own:north", "9")
        self.twin("a_comparator_gives_what_its_block_entity_stores_twin",
                  "a_comparator_gives_what_its_block_entity_stores", {O: comparator()})
        self.says("a_comparator_gives_what_its_block_entity_stores_twin", "own:north", "0")

    def test_the_game_loads_a_lenient_count(self):
        """The bytecode loads a count past 99 as 1, as ``_plan.stored_items``
        reads it and says why. The game's answer is consistent with that but
        does not single 1 out: four stacks of 64 ingots and one of 120 read
        12, as with a count of 1, but would read 12 with that entry dropped
        as well; five of 64 read 15."""
        self.holds("the_game_loads_a_lenient_count",
                   {O: comparator(), self.REAR: HOPPER},
                   {O: output(0), self.REAR: held(
                       "hopper", *((slot, "iron_ingot", 64) for slot in range(4)),
                       (4, "iron_ingot", 120))})
        self.says("the_game_loads_a_lenient_count", "input", "12")
        self.twin("the_game_loads_a_lenient_count_twin", "the_game_loads_a_lenient_count",
                  {}, {self.REAR: held("hopper", *((slot, "iron_ingot", 64)
                                                    for slot in range(5)))})
        self.says("the_game_loads_a_lenient_count_twin", "input", "15")

    def test_a_later_entry_at_one_slot_replaces_the_first(self):
        """An entry with no ``Slot`` stands in slot 0, and a later entry at
        that slot replaces it: 64 ingots then one stone at slot 0 read 1;
        the stone at slot 1, beside the ingots, 3."""
        self.holds("a_later_entry_at_one_slot_replaces_the_first",
                   {O: comparator(), self.REAR: HOPPER},
                   {O: output(0), self.REAR: '{id:"minecraft:hopper",Items:[{id:'
                    '"minecraft:iron_ingot",count:64},{Slot:0b,id:"minecraft:stone",'
                    'count:1}]}'})
        self.says("a_later_entry_at_one_slot_replaces_the_first", "input", "1")
        self.twin("a_later_entry_at_one_slot_replaces_the_first_twin",
                  "a_later_entry_at_one_slot_replaces_the_first", {},
                  {self.REAR: '{id:"minecraft:hopper",Items:[{id:"minecraft:iron_ingot",'
                   'count:64},{Slot:1b,id:"minecraft:stone",count:1}]}'})
        self.says("a_later_entry_at_one_slot_replaces_the_first_twin", "input", "3")

    def test_an_unknown_item_and_a_slot_past_the_container_are_dropped(self):
        """An item the game lacks, and a stack in a slot past the hopper's
        five, are left out as the game loads them: 0; a stack of stone in
        the first slot instead reads 3."""
        self.holds("an_unknown_item_and_a_slot_past_the_container_are_dropped",
                   {O: comparator(), self.REAR: HOPPER},
                   {O: output(0), self.REAR: held("hopper", (0, "no_such_item", 64),
                                                  (9, "iron_ingot", 64))})
        self.says("an_unknown_item_and_a_slot_past_the_container_are_dropped", "input", "0")
        self.twin("an_unknown_item_and_a_slot_past_the_container_are_dropped_twin",
                  "an_unknown_item_and_a_slot_past_the_container_are_dropped", {},
                  {self.REAR: held("hopper", (0, "stone", 64), (9, "iron_ingot", 64))})
        self.says("an_unknown_item_and_a_slot_past_the_container_are_dropped_twin",
                  "input", "3")

    def test_a_stack_over_its_size_counts_whole(self):
        """64 ender pearls, which stack to 16, are kept in one slot and count
        whole: four slots' worth, 12; 16 of them read 3."""
        self.holds("a_stack_over_its_size_counts_whole",
                   {O: comparator(), self.REAR: HOPPER},
                   {O: output(0), self.REAR: held("hopper", (0, "ender_pearl", 64))})
        self.says("a_stack_over_its_size_counts_whole", "input", "12")
        self.twin("a_stack_over_its_size_counts_whole_twin",
                  "a_stack_over_its_size_counts_whole", {},
                  {self.REAR: held("hopper", (0, "ender_pearl", 16))})
        self.says("a_stack_over_its_size_counts_whole_twin", "input", "3")

    def test_the_stack_size_component_rounds_as_float32(self):
        """A stack's own size counts, and the sum is rounded in float32 at
        every step: 4 stone of size 7 and 6 of size 12 read 3, which exact
        arithmetic would read 4; 7 of size 12 read 4."""
        self.holds("the_stack_size_component_rounds_as_float32",
                   {O: comparator(), self.REAR: HOPPER},
                   {O: output(0), self.REAR: held("hopper", (0, "stone", 4, 7),
                                                  (1, "stone", 6, 12))})
        self.says("the_stack_size_component_rounds_as_float32", "input", "3")
        self.twin("the_stack_size_component_rounds_as_float32_twin",
                  "the_stack_size_component_rounds_as_float32", {},
                  {self.REAR: held("hopper", (0, "stone", 4, 7), (1, "stone", 7, 12))})
        self.says("the_stack_size_component_rounds_as_float32_twin", "input", "4")

    def test_a_removed_stack_size_is_one(self):
        """A stack whose ``max_stack_size`` component is removed holds 1: 5
        stone are five times full, 15; with no component, 5 of 64 read
        1."""
        self.holds("a_removed_stack_size_is_one",
                   {O: comparator(), self.REAR: HOPPER},
                   {O: output(0), self.REAR: '{id:"minecraft:hopper",Items:[{Slot:0b,'
                    'id:"minecraft:stone",count:5,components:{"!minecraft:max_stack_size":'
                    '{}}}]}'})
        self.says("a_removed_stack_size_is_one", "input", "15")
        self.twin("a_removed_stack_size_is_one_twin", "a_removed_stack_size_is_one", {},
                  {self.REAR: held("hopper", (0, "stone", 5))})
        self.says("a_removed_stack_size_is_one_twin", "input", "1")

    def test_a_copper_bulb_reads_its_light(self):
        """A comparator reads a copper bulb by its light: 15 lit, 0 unlit
        (``CopperBulbBlock.getAnalogOutputSignal``)."""
        self.holds("a_copper_bulb_reads_its_light",
                   {O: comparator(),
                    self.REAR: "minecraft:waxed_copper_bulb[lit=true,powered=false]"},
                   {O: output(0)})
        self.says("a_copper_bulb_reads_its_light", "input", "15")
        self.twin("a_copper_bulb_reads_its_light_twin", "a_copper_bulb_reads_its_light",
                  {self.REAR: "minecraft:waxed_copper_bulb[lit=false,powered=false]"})
        self.says("a_copper_bulb_reads_its_light_twin", "input", "0")

    def test_a_furnace_reads_by_the_formula(self):
        """A furnace reads by the container formula over its three slots: a
        stack of 64 ingots is 5, 32 of them 3."""
        self.holds("a_furnace_reads_by_the_formula",
                   {O: comparator(), self.REAR: "minecraft:furnace[facing=north,lit=false]"},
                   {O: output(0), self.REAR: held("furnace", (0, "iron_ingot", 64))})
        self.says("a_furnace_reads_by_the_formula", "input", "5")
        self.twin("a_furnace_reads_by_the_formula_twin", "a_furnace_reads_by_the_formula",
                  {}, {self.REAR: held("furnace", (0, "iron_ingot", 32))})
        self.says("a_furnace_reads_by_the_formula_twin", "input", "3")

    def test_a_hopper_pushes_into_the_container_it_faces(self):
        """The container a hopper facing east finds east of it
        (``HopperBlockEntity.getContainerAt``): a chest's own block entity; a
        composter, a container of itself, at level 3 the one taking what it
        composts; no block, where the game looks for a container entity in
        the cell and finds none; and a chest half beside its other half, the
        two as one, the right half first."""
        self.holds("a_hopper_pushes_into_the_container_it_faces",
                   {O: hopper_into("east"), self.EAST: CHEST},
                   {O: bare("hopper"), self.EAST: bare("chest")})
        self.says("a_hopper_pushes_into_the_container_it_faces", "cont@1,0,0",
                  "block:1,0,0")
        self.twin("a_hopper_pushes_into_the_container_it_faces_composter",
                  "a_hopper_pushes_into_the_container_it_faces",
                  {self.EAST: "minecraft:composter[level=3]"}, {self.EAST: None})
        self.says("a_hopper_pushes_into_the_container_it_faces_composter", "cont@1,0,0",
                  "worldly:InputContainer")
        self.twin("a_hopper_pushes_into_the_container_it_faces_air",
                  "a_hopper_pushes_into_the_container_it_faces",
                  {self.EAST: AIR, (1, -1, 0): AIR}, {self.EAST: None})
        self.says("a_hopper_pushes_into_the_container_it_faces_air", "cont@1,0,0",
                  "none+saw:Entity@1,0,0")
        self.twin("a_hopper_pushes_into_the_container_it_faces_double_chest",
                  "a_hopper_pushes_into_the_container_it_faces",
                  {self.EAST: chest("east", "right"), (1, 0, -1): chest("east", "left"),
                   (1, -1, -1): STONE}, {(1, 0, -1): bare("chest")})
        self.says("a_hopper_pushes_into_the_container_it_faces_double_chest", "cont@1,0,0",
                  "double:1,0,0;1,0,-1")

    def test_the_product_rounds_to_a_float_before_it_is_floored(self):
        """The fill times 14 is rounded to a float before it is floored
        (``Mth.lerpDiscrete``): three full stacks of size 14 and 3 more read
        10, and with 2 more, 9."""
        full = [(slot, "stone", 14, 14) for slot in range(3)]
        self.holds("the_product_rounds_to_a_float_before_it_is_floored",
                   {O: comparator(), self.REAR: HOPPER},
                   {O: output(0), self.REAR: held("hopper", *full, (3, "stone", 3, 14))})
        self.says("the_product_rounds_to_a_float_before_it_is_floored", "input", "10")
        self.twin("the_product_rounds_to_a_float_before_it_is_floored_twin",
                  "the_product_rounds_to_a_float_before_it_is_floored", {},
                  {self.REAR: held("hopper", *full, (3, "stone", 2, 14))})
        self.says("the_product_rounds_to_a_float_before_it_is_floored_twin", "input", "9")

    def test_a_furnace_reads_past_15_where_its_stack_overfills(self):
        """A stack past its own size reads past 15: 27 stone of size 7 in a
        furnace's slot read 19, 26 of them 18."""
        furnace = "minecraft:furnace[facing=north,lit=false]"
        self.holds("a_furnace_reads_past_15_where_its_stack_overfills",
                   {O: comparator(), self.REAR: furnace},
                   {O: output(0), self.REAR: held("furnace", (0, "stone", 27, 7))})
        self.says("a_furnace_reads_past_15_where_its_stack_overfills", "input", "19")
        self.twin("a_furnace_reads_past_15_where_its_stack_overfills_twin",
                  "a_furnace_reads_past_15_where_its_stack_overfills", {},
                  {self.REAR: held("furnace", (0, "stone", 26, 7))})
        self.says("a_furnace_reads_past_15_where_its_stack_overfills_twin", "input", "18")

    def test_a_single_chest_pairs_with_a_half_pointing_at_it_facing_north(self):
        """A single chest facing north pairs, at a shape update from the
        east, with the chest east of it that is a half of its block facing
        north whose other half's side points back west at it: it becomes
        that half's other half, the left (``ChestBlock.updateShape``, javap,
        26.3). Each near miss breaks one condition alone and leaves it as it
        is: a trapped chest's half, a single chest, a half facing south, a
        half whose other half's side points away."""
        self.holds("a_single_chest_pairs_with_a_half_pointing_at_it_facing_north",
                   {O: chest("north"), (1, 0, 0): chest("north", "right")},
                   {O: bare("chest"), (1, 0, 0): bare("chest")})
        self.says("a_single_chest_pairs_with_a_half_pointing_at_it_facing_north",
                  "shape:east", "minecraft:chest[facing=north,type=left,waterlogged=false]")
        self.says("a_single_chest_pairs_with_a_half_pointing_at_it_facing_north",
                  "neighbor", "none")
        self.twin("a_single_chest_facing_north_keeps_beside_a_trapped_half",
                  "a_single_chest_pairs_with_a_half_pointing_at_it_facing_north",
                  {(1, 0, 0): chest("north", "right", block="trapped_chest")},
                  {(1, 0, 0): bare("trapped_chest")})
        self.says("a_single_chest_facing_north_keeps_beside_a_trapped_half", "shape:east",
                  "same")
        self.says("a_single_chest_facing_north_keeps_beside_a_trapped_half", "neighbor",
                  "none")
        self.twin("a_single_chest_facing_north_keeps_beside_a_single_chest",
                  "a_single_chest_pairs_with_a_half_pointing_at_it_facing_north",
                  {(1, 0, 0): chest("north")})
        self.says("a_single_chest_facing_north_keeps_beside_a_single_chest", "shape:east",
                  "same")
        self.says("a_single_chest_facing_north_keeps_beside_a_single_chest", "neighbor",
                  "none")
        self.twin("a_single_chest_facing_north_keeps_beside_a_half_facing_otherwise",
                  "a_single_chest_pairs_with_a_half_pointing_at_it_facing_north",
                  {(1, 0, 0): chest("south", "left")})
        self.says("a_single_chest_facing_north_keeps_beside_a_half_facing_otherwise",
                  "shape:east", "same")
        self.says("a_single_chest_facing_north_keeps_beside_a_half_facing_otherwise",
                  "neighbor", "none")
        self.twin("a_single_chest_facing_north_keeps_beside_a_half_pointing_away",
                  "a_single_chest_pairs_with_a_half_pointing_at_it_facing_north",
                  {(1, 0, 0): chest("north", "left")})
        self.says("a_single_chest_facing_north_keeps_beside_a_half_pointing_away",
                  "shape:east", "same")
        self.says("a_single_chest_facing_north_keeps_beside_a_half_pointing_away",
                  "neighbor", "none")

    def test_a_single_chest_pairs_with_a_half_pointing_at_it_facing_south(self):
        """Facing south, the half west of it pairs with it, and the near
        misses there leave it: a trapped chest's half, a single chest, a
        half facing north, a half pointing away."""
        self.holds("a_single_chest_pairs_with_a_half_pointing_at_it_facing_south",
                   {O: chest("south"), (-1, 0, 0): chest("south", "right")},
                   {O: bare("chest"), (-1, 0, 0): bare("chest")})
        self.says("a_single_chest_pairs_with_a_half_pointing_at_it_facing_south",
                  "shape:west", "minecraft:chest[facing=south,type=left,waterlogged=false]")
        self.says("a_single_chest_pairs_with_a_half_pointing_at_it_facing_south",
                  "neighbor", "none")
        self.twin("a_single_chest_facing_south_keeps_beside_a_trapped_half",
                  "a_single_chest_pairs_with_a_half_pointing_at_it_facing_south",
                  {(-1, 0, 0): chest("south", "right", block="trapped_chest")},
                  {(-1, 0, 0): bare("trapped_chest")})
        self.says("a_single_chest_facing_south_keeps_beside_a_trapped_half", "shape:west",
                  "same")
        self.says("a_single_chest_facing_south_keeps_beside_a_trapped_half", "neighbor",
                  "none")
        self.twin("a_single_chest_facing_south_keeps_beside_a_single_chest",
                  "a_single_chest_pairs_with_a_half_pointing_at_it_facing_south",
                  {(-1, 0, 0): chest("south")})
        self.says("a_single_chest_facing_south_keeps_beside_a_single_chest", "shape:west",
                  "same")
        self.says("a_single_chest_facing_south_keeps_beside_a_single_chest", "neighbor",
                  "none")
        self.twin("a_single_chest_facing_south_keeps_beside_a_half_facing_otherwise",
                  "a_single_chest_pairs_with_a_half_pointing_at_it_facing_south",
                  {(-1, 0, 0): chest("north", "left")})
        self.says("a_single_chest_facing_south_keeps_beside_a_half_facing_otherwise",
                  "shape:west", "same")
        self.says("a_single_chest_facing_south_keeps_beside_a_half_facing_otherwise",
                  "neighbor", "none")
        self.twin("a_single_chest_facing_south_keeps_beside_a_half_pointing_away",
                  "a_single_chest_pairs_with_a_half_pointing_at_it_facing_south",
                  {(-1, 0, 0): chest("south", "left")})
        self.says("a_single_chest_facing_south_keeps_beside_a_half_pointing_away",
                  "shape:west", "same")
        self.says("a_single_chest_facing_south_keeps_beside_a_half_pointing_away",
                  "neighbor", "none")

    def test_a_single_chest_pairs_with_a_half_pointing_at_it_facing_west(self):
        """Facing west, the half north of it pairs with it, and the near
        misses there leave it: a trapped chest's half, a single chest, a
        half facing east, a half pointing away."""
        self.holds("a_single_chest_pairs_with_a_half_pointing_at_it_facing_west",
                   {O: chest("west"), (0, 0, -1): chest("west", "right")},
                   {O: bare("chest"), (0, 0, -1): bare("chest")})
        self.says("a_single_chest_pairs_with_a_half_pointing_at_it_facing_west",
                  "shape:north", "minecraft:chest[facing=west,type=left,waterlogged=false]")
        self.says("a_single_chest_pairs_with_a_half_pointing_at_it_facing_west",
                  "neighbor", "none")
        self.twin("a_single_chest_facing_west_keeps_beside_a_trapped_half",
                  "a_single_chest_pairs_with_a_half_pointing_at_it_facing_west",
                  {(0, 0, -1): chest("west", "right", block="trapped_chest")},
                  {(0, 0, -1): bare("trapped_chest")})
        self.says("a_single_chest_facing_west_keeps_beside_a_trapped_half", "shape:north",
                  "same")
        self.says("a_single_chest_facing_west_keeps_beside_a_trapped_half", "neighbor",
                  "none")
        self.twin("a_single_chest_facing_west_keeps_beside_a_single_chest",
                  "a_single_chest_pairs_with_a_half_pointing_at_it_facing_west",
                  {(0, 0, -1): chest("west")})
        self.says("a_single_chest_facing_west_keeps_beside_a_single_chest", "shape:north",
                  "same")
        self.says("a_single_chest_facing_west_keeps_beside_a_single_chest", "neighbor",
                  "none")
        self.twin("a_single_chest_facing_west_keeps_beside_a_half_facing_otherwise",
                  "a_single_chest_pairs_with_a_half_pointing_at_it_facing_west",
                  {(0, 0, -1): chest("east", "left")})
        self.says("a_single_chest_facing_west_keeps_beside_a_half_facing_otherwise",
                  "shape:north", "same")
        self.says("a_single_chest_facing_west_keeps_beside_a_half_facing_otherwise",
                  "neighbor", "none")
        self.twin("a_single_chest_facing_west_keeps_beside_a_half_pointing_away",
                  "a_single_chest_pairs_with_a_half_pointing_at_it_facing_west",
                  {(0, 0, -1): chest("west", "left")})
        self.says("a_single_chest_facing_west_keeps_beside_a_half_pointing_away",
                  "shape:north", "same")
        self.says("a_single_chest_facing_west_keeps_beside_a_half_pointing_away",
                  "neighbor", "none")

    def test_a_single_chest_pairs_with_a_half_pointing_at_it_facing_east(self):
        """Facing east, the half south of it pairs with it, and the near
        misses there leave it: a trapped chest's half, a single chest, a
        half facing west, a half pointing away."""
        self.holds("a_single_chest_pairs_with_a_half_pointing_at_it_facing_east",
                   {O: chest("east"), (0, 0, 1): chest("east", "right")},
                   {O: bare("chest"), (0, 0, 1): bare("chest")})
        self.says("a_single_chest_pairs_with_a_half_pointing_at_it_facing_east",
                  "shape:south", "minecraft:chest[facing=east,type=left,waterlogged=false]")
        self.says("a_single_chest_pairs_with_a_half_pointing_at_it_facing_east",
                  "neighbor", "none")
        self.twin("a_single_chest_facing_east_keeps_beside_a_trapped_half",
                  "a_single_chest_pairs_with_a_half_pointing_at_it_facing_east",
                  {(0, 0, 1): chest("east", "right", block="trapped_chest")},
                  {(0, 0, 1): bare("trapped_chest")})
        self.says("a_single_chest_facing_east_keeps_beside_a_trapped_half", "shape:south",
                  "same")
        self.says("a_single_chest_facing_east_keeps_beside_a_trapped_half", "neighbor",
                  "none")
        self.twin("a_single_chest_facing_east_keeps_beside_a_single_chest",
                  "a_single_chest_pairs_with_a_half_pointing_at_it_facing_east",
                  {(0, 0, 1): chest("east")})
        self.says("a_single_chest_facing_east_keeps_beside_a_single_chest", "shape:south",
                  "same")
        self.says("a_single_chest_facing_east_keeps_beside_a_single_chest", "neighbor",
                  "none")
        self.twin("a_single_chest_facing_east_keeps_beside_a_half_facing_otherwise",
                  "a_single_chest_pairs_with_a_half_pointing_at_it_facing_east",
                  {(0, 0, 1): chest("west", "left")})
        self.says("a_single_chest_facing_east_keeps_beside_a_half_facing_otherwise",
                  "shape:south", "same")
        self.says("a_single_chest_facing_east_keeps_beside_a_half_facing_otherwise",
                  "neighbor", "none")
        self.twin("a_single_chest_facing_east_keeps_beside_a_half_pointing_away",
                  "a_single_chest_pairs_with_a_half_pointing_at_it_facing_east",
                  {(0, 0, 1): chest("east", "left")})
        self.says("a_single_chest_facing_east_keeps_beside_a_half_pointing_away",
                  "shape:south", "same")
        self.says("a_single_chest_facing_east_keeps_beside_a_half_pointing_away",
                  "neighbor", "none")

    def test_every_hand_case_is_held_here_in_words(self):
        """The class against the fixture: every committed hand case, of
        either hand sweep, is named by a test here, every question one asks
        is asserted with the game's answer written out, every answer a
        person stated among them, and every test is named for a committed
        case, once."""
        with open(__file__, encoding="utf-8") as handle:
            tree = ast.parse(handle.read())
        body = next(node for node in tree.body
                    if isinstance(node, ast.ClassDef) and node.name == "HandTests")
        named, said = set(), set()
        for node in ast.walk(body):
            if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and isinstance(node.func.value, ast.Name) and node.func.value.id == "self"
                    and node.func.attr in ("holds", "twin", "says")):
                continue
            written = [arg.value if isinstance(arg, ast.Constant) else None
                       for arg in node.args]
            named.update(written[:2] if node.func.attr == "twin" else written[:1])
            if node.func.attr == "says":
                said.add(tuple(written))
        self.assertNotIn(None, named, "a case named by its name written out")
        self.assertEqual([each for each in said if None in each], [],
                         "a question and its answer written out")
        cases = {case.name: case for case in _hand_cases()}
        self.assertEqual(len(cases), len(_hand_cases()), "two hand cases of one name")
        self.assertEqual(sorted(named), sorted(cases))
        answered = sorted((name, token, game) for name, case in cases.items()
                          for token, game in zip(case.asks, case.game))
        self.assertEqual([each for each in answered if each not in said], [])
        self.assertEqual(sorted(each for each in said if each not in answered), [])
        stated = sorted((name, token, value) for name, case in cases.items()
                        for token, value in case.expect.items())
        self.assertEqual([each for each in stated if each not in said], [])
        tests = [node.name[len("test_"):] for node in body.body
                 if isinstance(node, ast.FunctionDef) and node.name.startswith("test_")
                 and node.name != "test_every_hand_case_is_held_here_in_words"]
        self.assertEqual([name for name in tests if name not in cases], [])
        self.assertEqual(len(tests), len(set(tests)))


class PerturbationTests(unittest.TestCase):
    """The rest rule from the other side, over the committed sample: what
    the game found at rest stops being at rest once the one play property
    its family's rule constrains is moved, and the update that would
    follow puts it back. So the model's agreement with
    the game over the sample is not a model that finds everything at rest."""

    def test_an_update_case_at_rest_is_not_once_its_play_property_moves(self):
        """Each committed update case the game found at rest: a dust's power
        moved by one, a repeater's lock or a torch's or a lamp's light
        flipped, and ``next_update`` is no longer at rest, coming back to
        the state committed. A lever's ``powered`` is free -- no rule of a
        lever reads it -- so a lever thrown is at rest still, and is left
        out of what is moved."""
        moved, free = {}, 0
        for case in _sweep("update"):
            if not all(_said_at_rest(token, said) for token, said in zip(case.asks, case.game)
                       if token.startswith(("shape:", "neighbor"))):
                continue
            state = case.cells[case.center]
            family = _family(state)
            view = _view(case)
            found = next_update(view, case.center)
            with self.subTest(case=case.index):
                self.assertTrue(isinstance(found, Update) and found.at_rest, _shown(case))
                if family == "lever":
                    self.assertTrue(next_update(view.with_cells({case.center: worked(state)}),
                                                case.center).at_rest, _shown(case))
                    free += 1
                    continue
                changed = _moved(state)
                found = next_update(view.with_cells({case.center: changed}), case.center)
                self.assertIsInstance(found, Update, _shown(case))
                self.assertFalse(found.at_rest, f"{changed}, in {_shown(case)}")
                self.assertEqual(found.after, state, _shown(case))
                moved[family] = moved.get(family, 0) + 1
        self.assertLessEqual({"repeater", "torch", "wall torch", "lamp"}, set(moved))
        self.assertGreater(free, 0)

    def test_a_lamp_flipped_in_a_settled_circuit_is_the_one_cell_that_would_change(self):
        """In every rest configuration, each lamp lit where it was dark or
        dark where it was lit: ``rest_state`` names that lamp, its light,
        and nothing else, since a lamp gives no signal for anything to
        read."""
        flipped = 0
        for number, cases in _circuits().items():
            rest = cases[0]
            view = _view(rest)
            for cell, state in _ordered_items(rest.cells):
                if _family(state) != "lamp":
                    continue
                report = rest_state(view.with_cells({cell: _moved(state)}))
                self.assertEqual([(fault.cell, fault.props) for fault in report.faults],
                                 [(cell, ("lit",))], f"circuit {number}, the lamp at {cell}")
                flipped += 1
        self.assertGreaterEqual(flipped, len(_circuits()))

    def test_a_torch_flipped_in_a_settled_circuit_is_among_what_would_change(self):
        """In every rest configuration, each torch flipped: ``rest_state``
        names it among what would change -- what reads it may be named too,
        since a torch gives a signal."""
        flipped = 0
        for number, cases in _circuits().items():
            rest = cases[0]
            view = _view(rest)
            for cell, state in _ordered_items(rest.cells):
                if _family(state) not in ("torch", "wall torch"):
                    continue
                report = rest_state(view.with_cells({cell: _moved(state)}))
                self.assertIn(cell, [fault.cell for fault in report.faults],
                              f"circuit {number}, the torch at {cell}")
                flipped += 1
        self.assertGreater(flipped, 0)

    def test_every_play_property_of_a_settled_configuration_is_held(self):
        """Every dust, repeater, torch and lamp of every rest and thrown
        configuration, each alone: a dust's power moved by one, a repeater's
        lock, a torch's or a lamp's light flipped, and its next update is no
        longer at rest and puts it back as it was settled -- the dust above
        all, which the update sweep seldom finds at rest."""
        moved = {}
        for number, cases in _circuits().items():
            for case in cases:
                if case.kind == "twin":
                    continue
                view = _view(case)
                for cell, state in _ordered_items(case.cells):
                    family = _family(state)
                    if family in (None, "lever"):
                        continue
                    found = next_update(view.with_cells({cell: _moved(state)}), cell)
                    where = f"circuit {number} ({case.kind}), {state} at {cell}"
                    self.assertIsInstance(found, Update, where)
                    self.assertFalse(found.at_rest, where)
                    self.assertEqual(found.after, state, where)
                    moved[family] = moved.get(family, 0) + 1
        self.assertGreater(moved.get("dust", 0), 100)
        self.assertLessEqual({"dust", "repeater", "wall torch", "lamp"}, set(moved))

    def test_an_item_update_case_at_rest_is_not_once_its_play_property_moves(self):
        """Each committed item_update case the game found at rest -- every
        shape update ``same`` and its neighbor update ``none``, or a
        comparator's one lone tick whose run changes nothing -- with the one
        play property its family's rule constrains moved: a hopper's
        ``enabled``, a dispenser's or a dropper's ``triggered``, a
        comparator's ``powered``, and a comparator's ``OutputSignal`` by
        one. ``next_update`` is then no longer at rest: it puts the state
        back as committed, and a moved output back to the output committed.
        One move stays at rest by the game's own rule: a comparator in
        subtract mode whose stored output is the one it works out keeps
        whatever ``powered`` it is given, since its tick sets ``powered``
        only where its output moved or it is in compare mode
        (``ComparatorBlock.refreshOutputState``, javap, 26.3, 48-65) -- so
        its output is what is moved there. A barrel's ``open`` is free, no
        rule of a barrel reading it, so a barrel opened or shut is at rest
        still. A furnace's, a smoker's or a blast furnace's ``lit`` is play
        too (``machines.standing.played``), and lit, one is no longer
        judged: what its block entity's ticker burns is not followed before
        phase 4, so it is left unjudged, naming that phase. A chest holds no
        property of play."""
        moved, free, unjudged = {}, 0, 0
        keys = {"hopper": "enabled", "dispenser": "triggered", "dropper": "triggered",
                "comparator": "powered"}
        burns = "what its block entity's ticker burns is not followed before phase 4"
        for case in _sweep("item_update"):
            center = case.center
            if not _game_rests(_game_answers(case)[center]):
                continue
            state = case.cells[center]
            family = _family(state)
            view = _view(case)
            with self.subTest(case=case.index):
                found = next_update(view, center)
                self.assertTrue(isinstance(found, Update) and found.at_rest, _shown(case))
                if family is None:
                    rest = CONTAINER_RESTS.get(classes_of(state.name)[0])
                    if rest == "barrel":
                        opened = state.with_properties(
                            open=_text(state.properties["open"] != "true"))
                        self.assertTrue(next_update(view.with_cells({center: opened}),
                                                    center).at_rest, _shown(case))
                        free += 1
                    elif rest in ("furnace", "smoker", "blast furnace"):
                        lit = state.with_properties(
                            lit=_text(state.properties["lit"] != "true"))
                        self.assertEqual(next_update(view.with_cells({center: lit}), center),
                                         Unjudged(center, lit, burns), _shown(case))
                        unjudged += 1
                    continue
                keeps = False
                if family == "comparator":
                    stored = stored_output(view, center)
                    retiled = TagCompound(case.tiles[center])
                    retiled["OutputSignal"] = TagInt(stored + 1 if stored < 15
                                                     else stored - 1)
                    found = next_update(view_of(case.cells, block_entities={
                        **case.tiles, center: retiled}), center)
                    self.assertIsInstance(found, Update, _shown(case))
                    self.assertFalse(found.at_rest, _shown(case))
                    self.assertEqual(found.block_entity, (("OutputSignal", stored),),
                                     _shown(case))
                    moved[family] = moved.get(family, 0) + 1
                    keeps = (state.properties["mode"] == "subtract"
                             and comparator_output(view, center) == stored)
                key = keys[family]
                changed = state.with_properties(
                    **{key: _text(state.properties[key] != "true")})
                found = next_update(view.with_cells({center: changed}), center)
                self.assertIsInstance(found, Update, _shown(case))
                if keeps:
                    self.assertTrue(found.at_rest, f"{changed}, in {_shown(case)}")
                    self.assertEqual(found.after, changed, _shown(case))
                    continue
                self.assertFalse(found.at_rest, f"{changed}, in {_shown(case)}")
                self.assertEqual(found.after, state, _shown(case))
                moved[family] = moved.get(family, 0) + 1
        self.assertLessEqual(set(keys), set(moved))
        self.assertGreater(free, 0)
        self.assertGreater(unjudged, 0)

    def test_every_play_property_of_a_settled_items_configuration_is_held(self):
        """Every cell of every committed item settle configuration, at rest
        or thrown, whose rule holds a property of play, each alone: a dust's
        power moved by one, a repeater's lock, a torch's or a lamp's light,
        a hopper's ``enabled``, a dropper's ``triggered``, and a
        comparator's ``OutputSignal`` by one -- and its next update is no
        longer at rest and puts it back as it was settled."""
        moved = {}
        for number, cases in _circuits("item_settle").items():
            for case in cases:
                if case.kind == "twin":
                    continue
                view = _view(case)
                for cell, state in _ordered_items(case.cells):
                    family = _family(state)
                    where = f"item settle circuit {number} ({case.kind}), {state} at {cell}"
                    if family == "comparator":
                        stored = stored_output(view, cell)
                        retiled = TagCompound(case.tiles[cell])
                        retiled["OutputSignal"] = TagInt(stored + 1 if stored < 15
                                                         else stored - 1)
                        found = next_update(view_of(case.cells, block_entities={
                            **case.tiles, cell: retiled}), cell)
                        self.assertIsInstance(found, Update, where)
                        self.assertFalse(found.at_rest, where)
                        self.assertEqual(found.block_entity, (("OutputSignal", stored),),
                                         where)
                    elif family in ("hopper", "dropper"):
                        key = "enabled" if family == "hopper" else "triggered"
                        found = next_update(view.with_cells({cell: state.with_properties(
                            **{key: _text(state.properties[key] != "true")})}), cell)
                        self.assertIsInstance(found, Update, where)
                        self.assertFalse(found.at_rest, where)
                        self.assertEqual(found.after, state, where)
                    elif family not in (None, "lever"):
                        found = next_update(view.with_cells({cell: _moved(state)}), cell)
                        self.assertIsInstance(found, Update, where)
                        self.assertFalse(found.at_rest, where)
                        self.assertEqual(found.after, state, where)
                    else:
                        continue
                    moved[family] = moved.get(family, 0) + 1
        self.assertLessEqual({"dust", "lamp", "comparator", "hopper", "dropper"}, set(moved))


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------


class _Sample(NamedTuple):
    """``fixtures/redstone.json`` as this module reads it: its text, and the
    fixture read back (``fixtures.redstone_cases.read_redstone``)."""

    text: str
    document: redstone_cases.Redstone


@functools.lru_cache(maxsize=None)
def _committed() -> _Sample:
    """The committed sample, read once for the module, as the suite's other
    fixture readers read theirs (``CommittedSampleTests`` holds it to the
    file read afresh). A test reads what it holds and changes none of it: a
    case's cells are copied, or laid over by ``with_cells``, before anything
    is changed."""
    with open(redstone_cases.FIXTURE_REDSTONE, encoding="utf-8") as handle:
        text = handle.read()
    return _Sample(text, redstone_cases.read_redstone(text=text))


@functools.lru_cache(maxsize=None)
def _sweep(name: str) -> tuple:
    """The committed cases of one sweep, in the fixture's order (gathered
    once a module)."""
    return tuple(case for case in _committed().document.cases if case.sweep == name)


def _circuits(sweep: str = "settle") -> dict:
    """The committed cases of a settle sweep (``settle``, or the items'
    ``item_settle``) by circuit, in circuit order, each circuit's in index
    order: its rest case first."""
    found: dict = {}
    for case in _sweep(sweep):
        found.setdefault(case.circuit, []).append(case)
    return {number: sorted(found[number], key=lambda case: case.index)
            for number in sorted(found)}


def _circuit_of(sweep: str, number: int):
    """Circuit ``number`` of a settle sweep as the probe's grammar lays it:
    ``probe.circuit``, for the items ``probe.item_circuit``, for the
    sensors ``probe.sensor_circuit``."""
    return _probe()._CIRCUITS[sweep](number)


def _held(sweeps) -> tuple:
    """Of ``sweeps``, in their order, those the committed sample is expected
    to hold (``redstone_cases.expected_sweeps``): every one but a sweep of
    ``NEW_SWEEPS`` the sample does not hold yet, so a test reads a new
    sweep from the first sample that records it, and a committed sweep gone
    is still read, and fails."""
    expected = redstone_cases.expected_sweeps(_committed().document.sweeps)
    return tuple(sweep for sweep in sweeps if sweep in expected)


#: The sweeps whose cases are drawn one by one: every sweep a fixture holds
#: but the hand sweeps and the settle sweeps.
_DRAWN_SWEEPS = tuple(sweep for sweep in redstone_cases.SWEEPS
                      if sweep not in redstone_cases.HAND_SWEEPS
                      and sweep not in redstone_cases.SETTLE_SWEEPS)


@functools.lru_cache(maxsize=None)
def _hand_cases() -> tuple:
    """The committed cases of both hand sweeps, each in the fixture's
    order (gathered once a module)."""
    return tuple(case for sweep in redstone_cases.HAND_SWEEPS for case in _sweep(sweep))


def _tag(value) -> TagCompound:
    """A block entity given as a tag or as SNBT, as a tag."""
    return parse_snbt(value) if isinstance(value, str) else value


def _tile_texts(tiles) -> list:
    """A case's tiles (``{cell: TagCompound}``, or None) as ``(cell,
    SNBT)`` pairs in ``(y, z, x)`` order, each tag as the game writes it
    (``to_snbt``): empty for none."""
    return [(cell, to_snbt(tag)) for cell, tag in _ordered_items(tiles or {})]


def _unseen(said: str) -> str:
    """A game answer without the entity queries it ends with
    (``+saw:...``), which say where the game looked and change nothing."""
    return "+".join(part for part in said.split("+") if not part.startswith("saw:"))


def _game_answers(case) -> dict:
    """The game's answers to a committed case by the cell each question was
    asked at, ``{cell: {question: answer}}``: each question without its
    cell, each answer without the entity queries it ends with."""
    found: dict = {}
    for token, answer in zip(case.asks, case.game):
        question, _at, where = token.partition("@")
        cell = (tuple(int(part) for part in where.split(",")) if where
                else tuple(case.center))
        found.setdefault(cell, {})[question] = _unseen(answer)
    return found


def _game_rests(said: dict, watching: str | None = None) -> bool:
    """Whether the game found a cell at rest by its answers there
    (:func:`_game_answers`): every shape update ``same`` -- but, for an
    unpowered observer, the one from the side it faces, ``watching``, which
    schedules its pulse (``same+tick:2:NORMAL``) and is sent only when the
    cell it watches changes -- and its neighbor
    update ``none`` -- or, for a comparator, one lone tick whose run, the
    game's ``tick`` answer, changes nothing (``same``). A comparator
    schedules a tick at a neighbor update only where the output it works
    out is not the one it stores, or its ``powered`` is not what
    ``shouldTurnOn`` gives (``ComparatorBlock.checkTickOnNeighbor``, javap,
    26.3, 57-114), and its tick sets ``powered`` only where its output
    moved or it is in compare mode (``refreshOutputState``, 48-65). In
    subtract mode it turns on just where its output is above 0
    (``shouldTurnOn`` 0-59, ``calculateOutputSignal`` 0-55). So one in
    subtract mode that stores the output it works out, but is powered
    otherwise than that output -- on at 0, as over two equal inputs, or off
    above it -- schedules one tick, which leaves it as it is."""
    if any(answer != "same" for question, answer in said.items()
           if question.startswith("shape:")
           and not (question == f"shape:{watching}" and answer == "same+tick:2:NORMAL")):
        return False
    neighbor = said.get("neighbor")
    if neighbor == "none":
        return True
    return (neighbor is not None and re.fullmatch(r"tick:\d+:[A-Z_]+", neighbor) is not None
            and said.get("tick") == "same")


#: The rail families, by their words in ``FAMILIES``: what a rail settle
#: configuration asks of the game, and nothing else of it.
_RAIL_FAMILIES = ("powered rail", "rail")


def _rail_game_rests(said: dict, state) -> bool:
    """Whether the game found a rail of a rail settle configuration at rest
    by its answers there (:func:`_game_answers`): a powered or activator
    rail where its stored ``powered`` is what ``PoweredRailBlock.updateState``
    computes of it, a neighbor signal or its chain forward or back (``has``,
    ``chain:f``, ``chain:b``); a plain rail, asked ``has`` alone, at rest
    whatever it answers, since a straight one on the flat has no three
    connections for a signal to reshape."""
    if _family(state) != "powered rail":
        return set(said) == {"has"}
    computed = "1" in (said["has"], said["chain:f"], said["chain:b"])
    return computed == (state.properties["powered"] == "true")


def _judged(state) -> bool:
    """Whether the model judges ``state`` at rest, by its block's own class:
    one of the families, or a container judged at rest beside them
    (``CONTAINER_RESTS``)."""
    chain = classes_of(state.name)
    return _family(state) is not None or (bool(chain) and chain[0] in CONTAINER_RESTS)


def _sensor_rest(state) -> bool:
    """Whether ``state``'s block is one the model judges at rest by
    ``SENSOR_RESTS``, by its own class: an observer or a daylight
    detector."""
    chain = classes_of(state.name)
    return bool(chain) and chain[0] in SENSOR_RESTS


def _lectern_rest(state) -> bool:
    """Whether ``state``'s block is one the model judges at rest by
    ``LECTERN_RESTS``, by its own class: a lectern."""
    chain = classes_of(state.name)
    return bool(chain) and chain[0] in LECTERN_RESTS


def _bulb_rest(state) -> bool:
    """Whether ``state``'s block is one the model judges at rest by
    ``BULB_RESTS``, by its own class: a waxed copper bulb."""
    chain = classes_of(state.name)
    return bool(chain) and chain[0] in BULB_RESTS


def _watching(state) -> str | None:
    """The side an unpowered observer watches, its ``facing``; None for any
    other block."""
    chain = classes_of(state.name)
    if (chain and SENSOR_RESTS.get(chain[0]) == "observer"
            and state.properties.get("powered") == "false"):
        return state.properties.get("facing")
    return None


def _load_key(state) -> str:
    """What a load of a settle circuit is flipped by in its twin: a lamp its
    ``lit``, a dropper its ``triggered``, a trapdoor its ``powered``, which
    it reads by ``open``: its twin leaves ``open`` as the signal has it; a
    powered or activator rail its ``powered``, which is its reading too."""
    if "lit" in state.properties:
        return "lit"
    if "open" in state.properties or _family(state) == "powered rail":
        return "powered"
    return "triggered"


def _flipped_load(state) -> BlockState:
    """A load with what it reads by flipped."""
    key = _load_key(state)
    return state.with_properties(**{key: _text(state.properties[key] != "true")})


def _ordered_items(cells: dict) -> list:
    """A mapping keyed by cell, as ``(cell, value)`` pairs in ``(y, z, x)``
    order."""
    return sorted(cells.items(), key=lambda item: (item[0][1], item[0][2], item[0][0]))


def _shown(case) -> str:
    """A committed case in a failure message: which it is, and its cells."""
    named = f" ({case.name})" if case.name else ""
    cells = ", ".join(f"{cell} {state}" for cell, state in _ordered_items(case.cells))
    return f"{case.sweep} {case.index}{named}: {cells}"


def _assert_same(test, first, second, what: str) -> None:
    """``first`` and ``second`` item for item, or ``test`` fails naming the
    first item they part at: ``assertEqual`` on two long sequences that
    differ spends its time on a diff that names nothing."""
    end = object()
    for index, (one, other) in enumerate(itertools.zip_longest(first, second,
                                                               fillvalue=end)):
        if one != other:
            test.fail(f"{what}: they part at item {index}: "
                      f"{'nothing' if one is end else repr(one)} against "
                      f"{'nothing' if other is end else repr(other)}")


def _parted(one: dict, other: dict) -> list:
    """The keys at which two mappings differ, a key one lacks among them,
    sorted."""
    return sorted(key for key in set(one) | set(other) if one.get(key) != other.get(key))


def _said_at_rest(token: str, said: str) -> bool:
    """Whether the answer ``said`` to an update question ``token`` changes
    nothing: ``none`` to a neighbor update, ``same`` to a shape update."""
    return said == ("none" if token.startswith("neighbor") else "same")


def _moved(state) -> BlockState:
    """``state`` with the one play property its family's rest rule
    constrains moved: a dust's power by one (down from 15), a repeater's
    lock, a torch's or a lamp's light. A lever has none: no rule of a lever
    reads its ``powered``."""
    family = _family(state)
    if family == "dust":
        power = int(state.properties["power"])
        return state.with_properties(power=str(power + 1 if power < 15 else power - 1))
    if family == "repeater":
        return state.with_properties(locked=_text(state.properties["locked"] != "true"))
    if family in ("torch", "wall torch", "lamp"):
        return state.with_properties(lit=_text(state.properties["lit"] != "true"))
    raise ValueError(f"{state}: no play property of it is held by a rest rule")


def _states_of(name: str) -> list:
    """Every state of a block, as property mappings."""
    takes = properties_of(name) or {}
    keys = sorted(takes)
    return [dict(zip(keys, combo))
            for combo in itertools.product(*(takes[key] for key in keys))]


@functools.cache
def _considered_blocks() -> MappingProxyType:
    """Each block one of whose states :func:`considered` holds, to the first
    such state, found once a process from the generated facts it reads --
    any state of a block ``family_of`` names, else the first that is a
    source or that a comparator reads -- rather than by loading every state
    of every block."""
    found = {}
    for name in sorted(BLOCK_IDS):
        states = _states_of(name)
        if family_of(name) is not None:
            found[name] = BlockState(name, states[0])
            continue
        for props in states:
            record = mechanics(name, props)
            if record.source or record.analog:
                found[name] = BlockState(name, props)
                break
    return MappingProxyType(found)


def _phases(text: str) -> set:
    """Every phase a message names, "before phase 4", as it spells it."""
    return set(re.findall(r"before phase (\w+)", text))


#: One state of the six for each footing they take: every way each one is
#: held up.
_FOOTED = (
    ("minecraft:redstone_wire", {}),
    ("minecraft:repeater", {}),
    ("minecraft:redstone_torch", {}),
    *(("minecraft:redstone_wall_torch", {"facing": side}) for side in HORIZONTAL),
    ("minecraft:lever", {"face": "floor"}),
    ("minecraft:lever", {"face": "ceiling"}),
    *(("minecraft:lever", {"face": "wall", "facing": side}) for side in HORIZONTAL),
)

#: Neighbors that hold the six up some ways and not others: whole cubes,
#: halves, rims, centers, faces open on one side, a hopper, and air.
_NEIGHBORS = (
    AIR, STONE, GLASS, "minecraft:oak_leaves[persistent=true]", "minecraft:soul_sand",
    "minecraft:dirt_path", "minecraft:farmland", "minecraft:mud", "minecraft:ice",
    "minecraft:oak_slab[type=top]", "minecraft:oak_slab[type=bottom]",
    "minecraft:oak_slab[type=double]", "minecraft:smooth_stone_slab[type=bottom]",
    "minecraft:oak_stairs[facing=east,half=bottom]",
    "minecraft:oak_stairs[facing=west,half=top]",
    "minecraft:oak_stairs[facing=north,half=bottom]",
    "minecraft:oak_stairs[facing=south,half=top]",
    "minecraft:oak_trapdoor[half=top,open=false]",
    "minecraft:oak_trapdoor[half=bottom,open=false]",
    "minecraft:oak_trapdoor[facing=east,open=true]",
    "minecraft:oak_trapdoor[facing=north,open=true]",
    "minecraft:hopper[facing=down]", "minecraft:hopper[facing=east]",
    "minecraft:oak_fence", "minecraft:cobblestone_wall", "minecraft:glass_pane",
    "minecraft:iron_bars", "minecraft:scaffolding", "minecraft:composter",
    "minecraft:cauldron", "minecraft:bell", "minecraft:iron_chain[axis=y]",
    "minecraft:lantern", "minecraft:piston_head[facing=up]",
    "minecraft:piston_head[facing=east]", "minecraft:piston[extended=true,facing=up]",
    "minecraft:sticky_piston[extended=true,facing=west]", "minecraft:snow[layers=1]",
    "minecraft:snow[layers=8]", "minecraft:azalea", "minecraft:end_rod[facing=up]",
    "minecraft:lightning_rod", BLOCK, "minecraft:observer[facing=up]", LAMP,
    "minecraft:repeater[facing=north]", "minecraft:daylight_detector",
    "minecraft:oak_door[half=lower]", "minecraft:white_carpet",
    "minecraft:stone_pressure_plate", "minecraft:honey_block", "minecraft:slime_block",
    "minecraft:barrier", "minecraft:grindstone[face=floor]", "minecraft:anvil",
    "minecraft:enchanting_table", "minecraft:chest",
)


def _drawn_dust(rng):
    return dust(rng.randrange(16), **{side: rng.choice(("none", "side", "up"))
                                      for side in HORIZONTAL})


#: Draw a state of each family, every play property free.
_CENTERS = (
    _drawn_dust,
    lambda rng: repeater(rng.choice(HORIZONTAL), delay=rng.randrange(1, 5),
                         locked=rng.random() < 0.5, powered=rng.random() < 0.5),
    lambda rng: f"minecraft:redstone_torch[lit={_text(rng.random() < 0.5)}]",
    lambda rng: (f"minecraft:redstone_wall_torch[facing={rng.choice(HORIZONTAL)},"
                 f"lit={_text(rng.random() < 0.5)}]"),
    lambda rng: f"minecraft:redstone_lamp[lit={_text(rng.random() < 0.5)}]",
    lambda rng: (f"minecraft:lever[face={rng.choice(('floor', 'wall', 'ceiling'))},"
                 f"facing={rng.choice(HORIZONTAL)},powered={_text(rng.random() < 0.5)}]"),
)


def _worked_lever() -> BlockState:
    """The spines' lever, thrown."""
    return BlockState.parse("minecraft:lever[face=floor,facing=east,powered=true]")


def _lit(state) -> bool:
    return state.properties["lit"] == "true"


def _spine(stages, z: int = 0):
    """A spine of the settle grammar (the probe's ``settle`` sweep) at
    ``z``: a floor lever at ``x = 0``, then each stage in its own run of
    ``x``, then a lamp, all on a stone floor. ``(cells, [the lamp's cell])``."""
    cells = {(0, 0, z): LEVER_OFF}
    x = 1
    for stage in stages:
        kind = stage[0]
        if kind == "dust":
            for _ in range(stage[1]):
                cells[(x, 0, z)] = dust(0)
                x += 1
        elif kind == "repeater":
            cells[(x, 0, z)] = repeater("west", delay=stage[1])
            x += 1
        elif kind == "reversed":
            cells[(x, 0, z)] = repeater("east")
            x += 1
        elif kind == "inverter":
            cells[(x, 0, z)] = STONE
            cells[(x + 1, 0, z)] = WALL_TORCH_EAST
            x += 2
        elif kind == "climb":
            cells[(x, 0, z)] = dust(0)
            cells[(x + 1, 0, z)] = f"minecraft:{stage[1]}"
            cells[(x + 1, 1, z)] = dust(0)
            cells[(x + 2, 0, z)] = dust(0)
            x += 3
    cells[(x, 0, z)] = LAMP
    for floor_x in range(-1, x + 2):
        cells.setdefault((floor_x, -1, z), STONE)
    return cells, [(x, 0, z)]


def _every_part(cells, *, on: bool) -> dict:
    """``cells`` with every dust, repeater, torch and lamp all on or all
    off, every other property as it was."""
    out = {}
    for cell, text in cells.items():
        state = BlockState.parse(text) if isinstance(text, str) else text
        family = _family(state)
        if family == "dust":
            state = state.with_properties(power="15" if on else "0")
        elif family == "repeater":
            state = state.with_properties(powered=_text(on))
        elif family in ("torch", "wall torch", "lamp"):
            state = state.with_properties(lit=_text(on))
        out[cell] = state
    return out


def _torch_loop() -> dict:
    """The hand case ``a_torch_whose_dust_returns_to_its_block_never_rests``:
    a lit wall torch on stone, its dust running round to point back into
    the stone."""
    cells = {(x, -1, z): STONE for x in range(3) for z in range(3)}
    cells.update({O: STONE, (1, 0, 0): WALL_TORCH_EAST})
    for cell, power in {(2, 0, 0): 15, (2, 0, 1): 14, (2, 0, 2): 13, (1, 0, 2): 12,
                        (0, 0, 2): 11}.items():
        cells[cell] = dust(power)
    cells[(0, 0, 1)] = dust(10, east="none", west="none")
    return cells


def _latch() -> dict:
    """Two wall torches, each on a block the other's dust powers: a latch,
    written at rest with the first lit and the second dark."""
    return floored({
        O: STONE, (1, 0, 0): WALL_TORCH_EAST,
        (2, 0, 0): dust(15, north="none", south="none"),
        (3, 0, 0): STONE, (3, 0, 1): "minecraft:redstone_wall_torch[facing=south,lit=false]",
        (3, 0, 2): dust(0, south="none", east="none"),
        (2, 0, 2): dust(0, north="none", south="none"),
        (1, 0, 2): dust(0, north="none", south="none"),
        (0, 0, 2): dust(0, south="none", west="none"),
        (0, 0, 1): dust(0, east="none", west="none"),
    })


def _lock_race() -> dict:
    """One lever feeding a repeater's input through dust, and through more
    dust the repeater beside it that locks it, and a lamp after it."""
    cells = {(x, -1, z): STONE for x in range(-1, 6) for z in range(-1, 4)}
    cells.update({O: LEVER_OFF, (1, 0, 0): dust(0), (2, 0, 0): dust(0),
                  (3, 0, 0): repeater("west"), (3, 0, 1): repeater("south"),
                  (0, 0, 1): dust(0), (0, 0, 2): dust(0), (1, 0, 2): dust(0),
                  (2, 0, 2): dust(0), (3, 0, 2): dust(0), (4, 0, 0): LAMP})
    return cells


def _patterns(keys, values):
    """Every assignment of ``values`` to ``keys``."""
    patterns = [{}]
    for key in keys:
        patterns = [{**pattern, key: value} for pattern in patterns
                    for value in values]
    return patterns


def _network(rng: random.Random) -> dict:
    """Dust among blocks that feed, climb and cut it, two layers on a
    stone floor, drawn by ``rng``: some networks thick with sources, some
    with hardly any, so dust settles anywhere from 15 down to 0."""
    cells = {(x, -1, z): STONE for x in range(-1, 10) for z in range(-1, 4)}
    sources = rng.choice((1, 3, 12))
    choices = (
        ("dust", 80), (AIR, 40), (STONE, 16), (GLASS, 10),
        ("minecraft:redstone_lamp[lit=true]", 4),
        ("minecraft:oak_trapdoor[facing=north,half=bottom,open=false]", 4),
        (BLOCK, sources), (LEVER_ON, sources),
        ("minecraft:redstone_torch[lit=true]", sources), ("repeater", sources),
    )
    total = sum(weight for _, weight in choices)
    for y in (0, 1):
        for z in range(0, 3):
            for x in range(0, 9):
                roll = rng.randrange(total)
                for name, weight in choices:
                    if roll < weight:
                        break
                    roll -= weight
                if name == "dust":
                    name = dust(rng.randrange(16),
                                **{side: rng.choice(("none", "side"))
                                   for side in HORIZONTAL})
                elif name == "repeater":
                    name = (f"minecraft:repeater[facing="
                            f"{rng.choice(HORIZONTAL)},powered=true]")
                cells[(x, y, z)] = name
    return cells


#: The items a drawn fill holds, each with its stack size: no stack is
#: drawn past its size, so a comparator never reads one past 15.
_DRAWN_ITEMS = (("iron_ingot", 64), ("stone", 64), ("ender_pearl", 16),
                ("iron_sword", 1))


def _drawn_fill(rng: random.Random, kind: str, slots: int) -> TagCompound:
    """A container of ``kind`` with ``slots`` slots, each empty or holding a
    drawn stack."""
    stacks = []
    for slot in range(slots):
        if rng.random() < 0.55:
            continue
        item, size = rng.choice(_DRAWN_ITEMS)
        stacks.append((slot, item, rng.randrange(1, size + 1)))
    return held(kind, *stacks)


def _comparator_scene(rng: random.Random):
    """A comparator drawn into a drawn network (:func:`_network`), on its
    stone floor, any mode and ``powered``, an output stored or none, and
    behind it a hopper or a chest of a drawn fill, a conductor with a
    hopper past it, or whatever the network holds there. ``(cells, tiles,
    cell)``."""
    cells = _network(rng)
    tiles: dict = {}
    facing = rng.choice(HORIZONTAL)
    cell = (rng.randrange(1, 8), 0, 1)
    cells[cell] = comparator(facing, mode=rng.choice(("compare", "subtract")),
                             powered=rng.random() < 0.5)
    if rng.random() < 0.8:
        tiles[cell] = output(rng.randrange(16))
    dx, _dy, dz = STEP[facing]
    rear = (cell[0] + dx, 0, cell[2] + dz)
    beyond = (rear[0] + dx, 0, rear[2] + dz)
    roll = rng.random()
    if roll < 0.35:
        cells[rear] = (f"minecraft:hopper[enabled={_text(rng.random() < 0.5)},"
                       f"facing={rng.choice(('down',) + HORIZONTAL)}]")
        tiles[rear] = _drawn_fill(rng, "hopper", 5)
    elif roll < 0.55:
        cells[rear] = CHEST
        tiles[rear] = _drawn_fill(rng, "chest", 27)
    elif roll < 0.7:
        cells[rear] = STONE
        cells[beyond] = HOPPER
        tiles[beyond] = _drawn_fill(rng, "hopper", 5)
    return cells, tiles, cell


def _iterate(test, view, wires, start: int) -> dict:
    """Every dust in ``wires`` set to ``start``, then all set to their
    target at once, round after round, until a round changes nothing."""
    current = view.with_cells({
        cell: view.state(cell).with_properties(power=str(start)) for cell in wires})
    for _ in range(16 * len(wires) + 2):
        targets = {cell: wire_target(current, cell) for cell in wires}
        if all(int(current.state(cell).properties["power"]) == power
               for cell, power in targets.items()):
            return targets
        current = current.with_cells({
            cell: current.state(cell).with_properties(power=str(power))
            for cell, power in targets.items()})
    test.fail(f"the dust of {wires} did not settle")


if __name__ == "__main__":
    unittest.main()
