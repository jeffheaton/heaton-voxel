"""Tests for craft.build.machines.parts: a machine's cells, named by intent.

A part writes one cell with one complete canonical state, and takes its
direction by intent -- ``toward=``, ``on=``, ``handle=`` -- never by the
game's ``facing``, which for a repeater is its input side and for a wall
torch, lever or button the side away from what it hangs on. What each
constructor writes is written out here literally, from the spec's table and
not from the code; what each part's state gives off, which way, what it
stands on and what dust joins it are read from the generated facts, and the
same check made with the intent reversed must fail, so the check is one
that can fail; every part placed by each of the eight frames is the part
the frame's own words name, placed unturned, while the same words left
unturned write another state; and ``Part.block`` takes a block exactly
when none of the spec's reasons applies, decided here for every block the
game has without asking the code.

The rigs that put each part to the game (:mod:`.rigs`) are held here as
far as they can be without it: 54 cases on 54 layouts, every constructor
and every value that decides what the game does among them, each rig at
rest by construction and its steps the spec's table, step for step, in the
vocabulary the harness compiles. What the game answered for them is read
beside these from ``fixtures/machines/parts.json``, through the harness's
two loaders: each case's verdict found by its layout's digest and the
digest its steps compile to, every rig passing in every copy and every
twin failing in every copy, every wake at rest, and every repeater's delay
measured at 2k ticks -- so a rig whose cells or steps change fails here by
name, with the command that would run it again, until its family is run
again.
"""

from __future__ import annotations

import ast
import copy
import functools
import itertools
import os
import pickle
import sys
import unittest
from types import MappingProxyType, SimpleNamespace
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from heaton_voxel.blocks import AIR_BLOCKS, BlockState  # noqa: E402
from heaton_voxel.craft.block_facts import (  # noqa: E402
    block_entity_of,
    classes_of,
    FACES,
    family_of,
    footing,
    holds_fluid,
    mechanics,
    WIRE_SIDES,
    WORLD,
)
from heaton_voxel.craft.block_registry import (  # noqa: E402
    BLOCK_IDS,
    properties_of,
)
from heaton_voxel.craft.build import _common  # noqa: E402
from heaton_voxel.craft.build.machines import parts, proven, rigs  # noqa: E402
from heaton_voxel.craft.build.machines import scenario as sc  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import Circuit  # noqa: E402
from heaton_voxel.craft.build.machines.parts import (  # noqa: E402
    _found,
    _inferred,
    _plain,
    Part,
    PART_KINDS,
)
from heaton_voxel.craft.errors import IllegalBlock  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.style import FROM_PALETTE, Material, Mix  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402

AT = (2, -1, 5)
SIDES = ("north", "south", "east", "west")
SIX = ("down", "up", "north", "south", "east", "west")
OPPOSITE6 = {"down": "up", "up": "down", "north": "south",
             "south": "north", "east": "west", "west": "east"}
FLAGS = (False, True)

#: 3.1's table, written out: a repeater's facing is its input side, the
#: side opposite the one its signal leaves by; a wall torch, a wall lever
#: and a wall button each face away from the block they hang on.
FACING_AWAY = {"north": "south", "south": "north", "east": "west",
               "west": "east"}

BUTTONS = sorted(name for name in BLOCK_IDS
                 if "ButtonBlock" in classes_of(name))
PLATES = sorted(name for name in BLOCK_IDS
                if "BasePressurePlateBlock" in classes_of(name))
WEIGHTED = {name for name in PLATES
            if "WeightedPressurePlateBlock" in classes_of(name)}


def _b(flag: bool) -> str:
    return "true" if flag else "false"


def every_part(at=AT):
    """One part for every value of every intent argument of every
    constructor -- every button and every plate the game has included --
    with the state 3.1's table says it writes, built here from the table's
    words."""
    yield (Part.dust(at),
           "minecraft:redstone_wire[east=side,north=side,power=0,south=side,"
           "west=side]")
    yield (Part.dust(at, dot=True),
           "minecraft:redstone_wire[east=none,north=none,power=0,south=none,"
           "west=none]")
    for toward in SIDES:
        for delay in (1, 2, 3, 4):
            for powered in FLAGS:
                for locked in FLAGS:
                    yield (Part.repeater(at, toward=toward, delay=delay,
                                         powered=powered, locked=locked),
                           f"minecraft:repeater[delay={delay},facing="
                           f"{FACING_AWAY[toward]},locked={_b(locked)},"
                           f"powered={_b(powered)}]")
    for lit in FLAGS:
        yield (Part.torch(at, on="down", lit=lit),
               f"minecraft:redstone_torch[lit={_b(lit)}]")
        for on in SIDES:
            yield (Part.torch(at, on=on, lit=lit),
                   f"minecraft:redstone_wall_torch[facing={FACING_AWAY[on]},"
                   f"lit={_b(lit)}]")
    for powered in FLAGS:
        for on, face in (("down", "floor"), ("up", "ceiling")):
            for handle in (None,) + SIDES:
                yield (Part.lever(at, on=on, handle=handle, powered=powered),
                       f"minecraft:lever[face={face},facing="
                       f"{handle or 'north'},powered={_b(powered)}]")
        for on in SIDES:
            yield (Part.lever(at, on=on, powered=powered),
                   f"minecraft:lever[face=wall,facing={FACING_AWAY[on]},"
                   f"powered={_b(powered)}]")
    for button in BUTTONS:
        for on, face in (("down", "floor"), ("up", "ceiling")):
            for handle in (None,) + SIDES:
                yield (Part.button(at, on=on, block=button, handle=handle),
                       f"{button}[face={face},facing={handle or 'north'},"
                       f"powered=false]")
        for on in SIDES:
            yield (Part.button(at, on=on, block=button),
                   f"{button}[face=wall,facing={FACING_AWAY[on]},"
                   f"powered=false]")
    for plate in PLATES:
        rest = "power=0" if plate in WEIGHTED else "powered=false"
        yield Part.plate(at, block=plate), f"{plate}[{rest}]"
    for lit in FLAGS:
        yield (Part.lamp(at, lit=lit),
               f"minecraft:redstone_lamp[lit={_b(lit)}]")
    for casing in FLAGS:
        yield (Part.block(at, "minecraft:smooth_stone", casing=casing),
               "minecraft:smooth_stone")
    yield Part.block(at, "minecraft:glass"), "minecraft:glass"
    yield (Part.block(at, "minecraft:oak_stairs[facing=east]"),
           "minecraft:oak_stairs[facing=east,half=bottom,shape=straight,"
           "waterlogged=false]")
    yield (Part.block(at, "minecraft:oak_fence"),
           "minecraft:oak_fence[east=false,north=false,south=false,"
           "waterlogged=false,west=false]")
    yield (Part.block(at, "minecraft:smooth_stone_slab[type=top]"),
           "minecraft:smooth_stone_slab[type=top,waterlogged=false]")
    yield (Part.block(at, "minecraft:redstone_block"),
           "minecraft:redstone_block")
    yield Part.block(at, "minecraft:target"), "minecraft:target[power=0]"


class ConstructorTests(unittest.TestCase):
    """Each constructor writes the one cell 3.1's table says, complete and
    canonical, and keeps its intent as given and defaulted."""

    def assertWrites(self, part, kind, state, intent):
        self.assertEqual(part.kind, kind)
        self.assertEqual(part.at, AT)
        self.assertEqual(dict(part.cells), {AT: BlockState.parse(state)})
        written = part.cells[AT]
        self.assertEqual(str(written), state)
        self.assertIs(written.canonical(), written,
                      "complete, in name order, as the game writes it")
        self.assertEqual(dict(part.intent), intent)

    def test_every_constructor_and_intent_writes_its_tables_state(self):
        seen = set()
        for part, state in every_part():
            with self.subTest(part=part):
                seen.add(part.kind)
                self.assertEqual(list(part.cells), [AT])
                self.assertEqual(str(part.cells[AT]), state)
                self.assertIs(part.cells[AT].canonical(), part.cells[AT])
        self.assertEqual(seen, set(PART_KINDS) - {"found"})

    def test_a_repeater_faces_its_input_side(self):
        for toward, facing in (("north", "south"), ("south", "north"),
                               ("east", "west"), ("west", "east")):
            self.assertWrites(
                Part.repeater(AT, toward=toward), "repeater",
                f"minecraft:repeater[delay=1,facing={facing},locked=false,"
                f"powered=false]",
                {"toward": toward, "delay": 1, "powered": False,
                 "locked": False})
        self.assertWrites(
            Part.repeater(AT, toward="east", delay=4, powered=True,
                          locked=True), "repeater",
            "minecraft:repeater[delay=4,facing=west,locked=true,powered=true]",
            {"toward": "east", "delay": 4, "powered": True, "locked": True})
        for delay in (1, 2, 3, 4):
            self.assertEqual(
                str(Part.repeater(AT, toward="east", delay=delay).cells[AT]),
                f"minecraft:repeater[delay={delay},facing=west,locked=false,"
                f"powered=false]")

    def test_a_torch_stands_or_hangs_by_on(self):
        self.assertWrites(Part.torch(AT, on="down"), "torch",
                          "minecraft:redstone_torch[lit=true]",
                          {"on": "down", "lit": True})
        self.assertWrites(Part.torch(AT, on="down", lit=False), "torch",
                          "minecraft:redstone_torch[lit=false]",
                          {"on": "down", "lit": False})
        for on, facing in (("north", "south"), ("south", "north"),
                           ("east", "west"), ("west", "east")):
            self.assertWrites(
                Part.torch(AT, on=on), "torch",
                f"minecraft:redstone_wall_torch[facing={facing},lit=true]",
                {"on": on, "lit": True})

    def test_a_lever_hangs_by_on_and_lies_by_handle(self):
        self.assertWrites(Part.lever(AT, on="down"), "lever",
                          "minecraft:lever[face=floor,facing=north,"
                          "powered=false]",
                          {"on": "down", "handle": "north", "powered": False})
        self.assertWrites(Part.lever(AT, on="up", handle="east",
                                     powered=True), "lever",
                          "minecraft:lever[face=ceiling,facing=east,"
                          "powered=true]",
                          {"on": "up", "handle": "east", "powered": True})
        for handle in SIDES:
            self.assertWrites(
                Part.lever(AT, on="down", handle=handle), "lever",
                f"minecraft:lever[face=floor,facing={handle},powered=false]",
                {"on": "down", "handle": handle, "powered": False})
        for on, facing in (("north", "south"), ("south", "north"),
                           ("east", "west"), ("west", "east")):
            self.assertWrites(
                Part.lever(AT, on=on), "lever",
                f"minecraft:lever[face=wall,facing={facing},powered=false]",
                {"on": on, "powered": False})

    def test_a_button_hangs_as_a_lever_and_is_written_unpressed(self):
        self.assertWrites(
            Part.button(AT, on="down", block="minecraft:stone_button"),
            "button", "minecraft:stone_button[face=floor,facing=north,"
            "powered=false]",
            {"on": "down", "block": "minecraft:stone_button",
             "handle": "north"})
        self.assertWrites(
            Part.button(AT, on="up", block="minecraft:oak_button",
                        handle="west"),
            "button", "minecraft:oak_button[face=ceiling,facing=west,"
            "powered=false]",
            {"on": "up", "block": "minecraft:oak_button", "handle": "west"})
        self.assertWrites(
            Part.button(AT, on="east", block=BlockState(
                "minecraft:polished_blackstone_button")),
            "button", "minecraft:polished_blackstone_button[face=wall,"
            "facing=west,powered=false]",
            {"on": "east", "block": "minecraft:polished_blackstone_button"})

    def test_a_plate_is_its_blocks_defaults(self):
        self.assertWrites(
            Part.plate(AT, block="minecraft:oak_pressure_plate"), "plate",
            "minecraft:oak_pressure_plate[powered=false]",
            {"block": "minecraft:oak_pressure_plate"})
        self.assertWrites(
            Part.plate(AT, block="minecraft:light_weighted_pressure_plate"),
            "plate", "minecraft:light_weighted_pressure_plate[power=0]",
            {"block": "minecraft:light_weighted_pressure_plate"})
        self.assertWrites(
            Part.plate(AT, block=("minecraft:heavy_weighted_pressure_plate",
                                  {})),
            "plate", "minecraft:heavy_weighted_pressure_plate[power=0]",
            {"block": "minecraft:heavy_weighted_pressure_plate"})

    def test_a_lamp_dust_and_a_dot(self):
        self.assertWrites(Part.lamp(AT), "lamp",
                          "minecraft:redstone_lamp[lit=false]", {"lit": False})
        self.assertWrites(Part.lamp(AT, lit=True), "lamp",
                          "minecraft:redstone_lamp[lit=true]", {"lit": True})
        self.assertWrites(Part.dust(AT), "dust",
                          "minecraft:redstone_wire[east=side,north=side,"
                          "power=0,south=side,west=side]", {"dot": False})
        self.assertWrites(Part.dust(AT, dot=True), "dust",
                          "minecraft:redstone_wire[east=none,north=none,"
                          "power=0,south=none,west=none]", {"dot": True})

    def test_a_plain_block_takes_its_defaults_and_leaves_derived_ones(self):
        self.assertWrites(Part.block(AT, "minecraft:smooth_stone"), "block",
                          "minecraft:smooth_stone",
                          {"block": "minecraft:smooth_stone", "casing": False})
        stone = Part.block(AT, "minecraft:smooth_stone", casing=True)
        self.assertTrue(stone.casing)
        self.assertEqual(dict(stone.intent),
                         {"block": "minecraft:smooth_stone", "casing": True})
        self.assertFalse(Part.block(AT, "minecraft:glass").casing)
        self.assertWrites(
            Part.block(AT, "minecraft:oak_stairs[facing=east]"), "block",
            "minecraft:oak_stairs[facing=east,half=bottom,shape=straight,"
            "waterlogged=false]",
            {"block": "minecraft:oak_stairs[facing=east,half=bottom,"
                      "waterlogged=false]", "casing": False})
        self.assertWrites(
            Part.block(AT, "minecraft:oak_fence"), "block",
            "minecraft:oak_fence[east=false,north=false,south=false,"
            "waterlogged=false,west=false]",
            {"block": "minecraft:oak_fence[waterlogged=false]",
             "casing": False})
        # Three spellings of one block are one part.
        spelled = {Part.block(AT, "minecraft:smooth_stone_slab[type=top]"),
                   Part.block(AT, BlockState("minecraft:smooth_stone_slab",
                                             {"type": "top"})),
                   Part.block(AT, ("minecraft:smooth_stone_slab",
                                   {"type": "top", "waterlogged": "false"}))}
        self.assertEqual(len(spelled), 1)

    def test_every_other_kind_is_no_casing(self):
        for part, _ in every_part():
            if part.kind != "block":
                self.assertFalse(part.casing, part)

    def test_the_cell_is_three_whole_numbers_as_given(self):
        self.assertEqual(Part.lamp([1, -2, 3]).at, (1, -2, 3))
        self.assertEqual(list(Part.lamp([1, -2, 3]).cells), [(1, -2, 3)])

    def test_a_handle_is_said_on_a_floor_or_ceiling_and_never_on_a_wall(self):
        for part, _ in every_part():
            if part.kind not in ("lever", "button"):
                continue
            if part.intent["on"] in ("down", "up"):
                self.assertIn(part.intent["handle"], SIDES, part)
            else:
                self.assertNotIn("handle", part.intent, part)


class RefusalTests(unittest.TestCase):
    """Every row of 3.1's refusal table, and every reason of 5.2 that
    ``Part.block`` refuses a block for, with the words each must name."""

    def assertRefused(self, kind, call, *fragments):
        with self.assertRaises(kind) as caught:
            call()
        for fragment in fragments:
            self.assertIn(fragment, str(caught.exception))
        return caught.exception

    def test_a_cell_is_three_whole_numbers(self):
        for at in ((1, 2), (1, 2, 3, 4), (1.0, 2, 3), (True, 0, 0), "abc",
                   None, 7):
            for make in (lambda c: Part.lamp(c),
                         lambda c: Part.dust(c),
                         lambda c: Part.block(c, "minecraft:stone"),
                         lambda c: Part.repeater(c, toward="east"),
                         lambda c: Part.torch(c, on="down"),
                         lambda c: Part.lever(c, on="down"),
                         lambda c: Part.button(c, on="down",
                                               block="minecraft:oak_button"),
                         lambda c: Part.plate(
                             c, block="minecraft:oak_pressure_plate")):
                self.assertRefused(NBTError, lambda: make(at),
                                   "a part's cell must be three whole "
                                   "numbers, got")

    def test_no_constructor_takes_a_raw_property(self):
        calls = {
            "block": lambda **k: Part.block(AT, "minecraft:stone", **k),
            "dust": lambda **k: Part.dust(AT, **k),
            "repeater": lambda **k: Part.repeater(AT, toward="east", **k),
            "torch": lambda **k: Part.torch(AT, on="down", **k),
            "lever": lambda **k: Part.lever(AT, on="down", **k),
            "button": lambda **k: Part.button(
                AT, on="down", block="minecraft:oak_button", **k),
            "plate": lambda **k: Part.plate(
                AT, block="minecraft:oak_pressure_plate", **k),
            "lamp": lambda **k: Part.lamp(AT, **k),
        }
        intent = {"block": "casing=", "dust": "dot=", "repeater": "toward=",
                  "torch": "on=", "lever": "on=", "button": "on=",
                  "plate": "block=", "lamp": "lit="}
        for kind, call in calls.items():
            for raw in ("facing", "face", "axis", "rotation", "orientation",
                        "shape", "half", "hinge", "type", "attachment",
                        "north", "south", "east", "west", "up", "down"):
                with self.subTest(kind=kind, raw=raw):
                    self.assertRefused(TypeError,
                                       lambda: call(**{raw: "north"}),
                                       f"Part.{kind} takes", intent[kind],
                                       f"no {raw}=")
            # Any other word is the same refusal, naming the arguments.
            self.assertRefused(TypeError, lambda: call(delays=2),
                               f"Part.{kind} takes", "no delays=",
                               f"Part.{kind}'s arguments are")

    def test_a_repeaters_raw_facing_is_named_for_what_it_is(self):
        self.assertRefused(TypeError,
                           lambda: Part.repeater(AT, toward="east",
                                                 facing="west"),
                           "Part.repeater takes toward=, the side its signal "
                           "leaves by, and no facing=: a repeater's facing "
                           "is its input side in the game, which a facing "
                           "given by hand gets backwards")

    def test_an_intent_argument_left_out(self):
        for call, words in (
                (lambda: Part.repeater(AT),
                 "Part.repeater needs toward=, the side its signal leaves by"),
                (lambda: Part.torch(AT), "Part.torch needs on="),
                (lambda: Part.lever(AT), "Part.lever needs on="),
                (lambda: Part.button(AT, block="minecraft:oak_button"),
                 "Part.button needs on="),
                (lambda: Part.button(AT, on="down"),
                 "Part.button needs block="),
                (lambda: Part.plate(AT), "Part.plate needs block="),
                (lambda: Part.block(AT), "Part.block needs the block")):
            self.assertRefused(TypeError, call, words)

    def test_toward_is_a_compass_word(self):
        for toward in ("up", "down", "North", "", 1, None):
            self.assertRefused(NBTError,
                               lambda: Part.repeater(AT, toward=toward),
                               "Part.repeater's toward is one of north, "
                               "south, east, west -- the side its signal "
                               f"leaves by -- not {toward!r}")

    def test_on_is_one_of_its_words(self):
        self.assertRefused(NBTError, lambda: Part.torch(AT, on="up"),
                           "a redstone torch stands on the block below it or "
                           "hangs on the side of one, so on= is down, north, "
                           "south, east or west, not 'up'")
        for on in ("sideways", "North", 2, None):
            self.assertRefused(NBTError, lambda: Part.torch(AT, on=on),
                               "a redstone torch stands")
            self.assertRefused(NBTError, lambda: Part.lever(AT, on=on),
                               "a lever hangs on", "so on= is down, up, "
                               "north, south, east or west")
            self.assertRefused(NBTError,
                               lambda: Part.button(
                                   AT, on=on, block="minecraft:oak_button"),
                               "a button hangs on")

    def test_a_handle_is_for_a_floor_or_ceiling_only(self):
        for on in SIDES:
            self.assertRefused(NBTError,
                               lambda: Part.lever(AT, on=on, handle="north"),
                               "handle= says which way a lever or button on "
                               "a floor or ceiling lies; one on a wall faces "
                               "away from it, so leave handle out")
            self.assertRefused(NBTError,
                               lambda: Part.button(
                                   AT, on=on, handle="east",
                                   block="minecraft:stone_button"),
                               "leave handle out")

    def test_a_handle_is_a_compass_word(self):
        for handle in ("up", "Down", 3, True):
            self.assertRefused(NBTError,
                               lambda: Part.lever(AT, on="down",
                                                  handle=handle),
                               "handle= is one of north, south, east, west",
                               f"not {handle!r}")
            self.assertRefused(NBTError,
                               lambda: Part.button(
                                   AT, on="up", handle=handle,
                                   block="minecraft:stone_button"),
                               "handle= is one of north, south, east, west")

    def test_a_delay_is_one_to_four(self):
        self.assertRefused(NBTError,
                           lambda: Part.repeater(AT, toward="east", delay=5),
                           "a repeater's delay is 1 to 4 -- two to eight game "
                           "ticks -- not 5")
        for delay in (0, -1, True, 1.0, "2", None):
            self.assertRefused(NBTError,
                               lambda: Part.repeater(AT, toward="east",
                                                     delay=delay),
                               "a repeater's delay is 1 to 4",
                               f"not {delay!r}")

    def test_a_flag_is_true_or_false(self):
        self.assertRefused(NBTError, lambda: Part.lamp(AT, lit="yes"),
                           "lit must be True or False, got 'yes'")
        for value in ("true", 1, 0, None):
            for flag, call in (
                    ("powered", lambda v: Part.repeater(AT, toward="east",
                                                        powered=v)),
                    ("locked", lambda v: Part.repeater(AT, toward="east",
                                                       locked=v)),
                    ("lit", lambda v: Part.torch(AT, on="down", lit=v)),
                    ("lit", lambda v: Part.lamp(AT, lit=v)),
                    ("powered", lambda v: Part.lever(AT, on="down",
                                                     powered=v)),
                    ("dot", lambda v: Part.dust(AT, dot=v)),
                    ("casing", lambda v: Part.block(AT, "minecraft:stone",
                                                    casing=v))):
                self.assertRefused(NBTError, lambda: call(value),
                                   f"{flag} must be True or False, got "
                                   f"{value!r}")

    def test_a_button_is_a_button_and_a_plate_a_plate(self):
        self.assertRefused(NBTError,
                           lambda: Part.button(AT, on="down",
                                               block="minecraft:stone"),
                           "Part.button's block is a button, and "
                           "minecraft:stone is not one")
        self.assertRefused(NBTError,
                           lambda: Part.button(
                               AT, on="down",
                               block="minecraft:oak_pressure_plate"),
                           "is a button", "minecraft:oak_pressure_plate")
        self.assertRefused(NBTError,
                           lambda: Part.plate(AT, block="minecraft:stone"),
                           "Part.plate's block is a pressure plate, and "
                           "minecraft:stone is not one")
        self.assertRefused(NBTError,
                           lambda: Part.plate(AT,
                                              block="minecraft:oak_button"),
                           "is a pressure plate", "minecraft:oak_button")

    def test_a_block_naming_what_the_part_sets(self):
        self.assertRefused(NBTError,
                           lambda: Part.button(
                               AT, on="down",
                               block="minecraft:stone_button[face=floor]"),
                           "Part.button's block "
                           "minecraft:stone_button[face=floor] names face, "
                           "which the part sets: on= says where it hangs")
        for named in ("facing=east", "powered=true"):
            self.assertRefused(NBTError,
                               lambda: Part.button(
                                   AT, on="down",
                                   block=f"minecraft:oak_button[{named}]"),
                               f"names {named.partition('=')[0]}",
                               "which the part sets")
        for block in ("minecraft:oak_pressure_plate[powered=false]",
                      "minecraft:light_weighted_pressure_plate[power=3]"):
            self.assertRefused(NBTError, lambda: Part.plate(AT, block=block),
                               f"Part.plate's block {block} names",
                               "which the part sets",
                               "a plate is written unpressed")

    def test_one_exact_block_named_at_the_call(self):
        mix = Mix([("minecraft:stone", 1), ("minecraft:andesite", 1)])
        material = Material("minecraft:stone_bricks")
        for where, call in (
                ("Part.block's block", lambda b: Part.block(AT, b)),
                ("Part.button's block",
                 lambda b: Part.button(AT, on="down", block=b)),
                ("Part.plate's block", lambda b: Part.plate(AT, block=b))):
            self.assertRefused(TypeError, lambda: call(mix), "is a Mix")
            self.assertRefused(TypeError, lambda: call(material),
                               "is a Material")
            self.assertRefused(TypeError, lambda: call(None),
                               f"{where} is None, which names no block")
            self.assertRefused(TypeError, lambda: call(FROM_PALETTE),
                               f"{where} is named at the call, not read "
                               f"from a Builder's palette")
            self.assertRefused(TypeError, lambda: call(5),
                               f"{where} is a block")

    def test_a_block_the_game_lacks(self):
        error = self.assertRefused(IllegalBlock,
                                   lambda: Part.block(AT,
                                                      "minecraft:quartz_wall"),
                                   "minecraft:quartz_wall")
        self.assertTrue(error.suggestions)
        error = self.assertRefused(IllegalBlock,
                                   lambda: Part.block(AT, "minecraft:chain"))
        self.assertIn("minecraft:iron_chain", error.suggestions)
        self.assertRefused(IllegalBlock,
                           lambda: Part.block(AT,
                                              "minecraft:stone[facing=east]"),
                           "has no property 'facing'")
        self.assertRefused(IllegalBlock,
                           lambda: Part.block(
                               AT, "minecraft:oak_stairs[facing=up]"),
                           "facing is one of")
        self.assertRefused(IllegalBlock,
                           lambda: Part.button(AT, on="down",
                                               block="minecraft:stone_buton"))
        self.assertRefused(IllegalBlock,
                           lambda: Part.plate(AT,
                                              block="stone_pressure_plate"))

    def test_part_block_refuses_every_reason_of_5_2(self):
        rows = (
            ("minecraft:air", ("a cell kept empty is volume",)),
            ("minecraft:structure_void",
             ("a circuit leaves no cell to the world",)),
            ("minecraft:chest", ("block entity", "phase 2")),
            ("minecraft:water", ("water a circuit holds is captured from "
                                 "the game (phase 5, M3); lava, never",)),
            ("minecraft:lava", ("lava, never",)),
            ("minecraft:oak_stairs[waterlogged=true]",
             ("captured from the game",)),
            ("minecraft:repeater", ("use Part.repeater",)),
            ("minecraft:comparator", ("Part.comparator, phase 2",
                                      "block entity")),
            ("minecraft:oak_door", ("a block that reads a signal is a part "
                                    "with a rest rule; none for it yet",
                                    "phase M1")),
            ("minecraft:observer", ("a signal source with a facing is named "
                                    "by intent; not a part yet",
                                    "Part.observer")),
            ("minecraft:target[power=15]",
             ("a target's power is what a hit leaves it, and with no "
              "scheduled tick it stays powered: write it at power 0",)),
            ("minecraft:target[power=1]", ("write it at power 0",)),
            ("minecraft:slime_block", ("Part.slime or Part.honey, phase 3",)),
            ("minecraft:piston_head", ("a piston arm stands with its piston: "
                                       "phase 3",)),
            ("minecraft:oak_fence[north=true]",
             ("names north, which the circuit derives from its neighbors",)),
        )
        for block, words in rows:
            with self.subTest(block=block):
                self.assertRefused(NBTError, lambda: Part.block(AT, block),
                                   "Part.block takes a plain block",
                                   f"{block} is not one", *words)
        for air in sorted(AIR_BLOCKS):
            self.assertRefused(NBTError, lambda: Part.block(AT, air),
                               "a cell kept empty is volume")
        # Each part the spec sends a block to, by name.
        for block, part in (("minecraft:redstone_wire", "dust"),
                            ("minecraft:redstone_torch", "torch"),
                            ("minecraft:redstone_wall_torch", "torch"),
                            ("minecraft:lever", "lever"),
                            ("minecraft:oak_button", "button"),
                            ("minecraft:oak_pressure_plate", "plate"),
                            ("minecraft:light_weighted_pressure_plate",
                             "plate"),
                            ("minecraft:redstone_lamp", "lamp")):
            self.assertRefused(NBTError, lambda: Part.block(AT, block),
                               f"use Part.{part}")
        # And the readers a later phase brings a part for.
        for block, words in (("minecraft:piston", "Part.piston, phase 3"),
                             ("minecraft:sticky_piston",
                              "Part.piston, phase 3"),
                             ("minecraft:tnt", "Part.tnt, phase M6"),
                             ("minecraft:rail", "Part.rails, phase M4"),
                             ("minecraft:powered_rail",
                              "Part.rails, phase M4"),
                             ("minecraft:note_block", "Part.note, phase M1"),
                             ("minecraft:copper_bulb", "Part.bulb, phase M1"),
                             ("minecraft:iron_trapdoor", "phase M1"),
                             ("minecraft:oak_fence_gate", "phase M1")):
            self.assertRefused(NBTError, lambda: Part.block(AT, block),
                               "reads a signal", words)
        self.assertRefused(NBTError,
                           lambda: Part.block(AT, "minecraft:big_dripleaf"),
                           "reads a signal is a part with a rest rule; none "
                           "for it yet")
        for block in ("minecraft:lightning_rod", "minecraft:tripwire_hook"):
            self.assertRefused(NBTError, lambda: Part.block(AT, block),
                               "a signal source with a facing")
        self.assertRefused(NBTError,
                           lambda: Part.block(AT, "minecraft:honey_block"),
                           "Part.slime or Part.honey")
        for block in ("minecraft:oak_stairs[shape=outer_left]",
                      "minecraft:cobblestone_wall[up=false]",
                      "minecraft:glass_pane[east=true,west=true]"):
            self.assertRefused(NBTError, lambda: Part.block(AT, block),
                               "which the circuit derives from its neighbors")

    def test_a_part_is_made_by_what_it_does(self):
        self.assertRefused(TypeError, lambda: Part(),
                           "a part is made by what it does")
        self.assertRefused(TypeError, lambda: Part("block", AT),
                           "Part.block", "Part.lamp")


def _independently_refused(name: str) -> bool:
    """Whether 5.2 refuses the bare state of ``name``, decided here from
    the generated facts and the derived properties alone."""
    classes = set(classes_of(name))
    facts = mechanics(name)
    aimed = {"facing", "face", "axis", "rotation", "orientation"}
    return bool(
        name in AIR_BLOCKS
        or name == "minecraft:structure_void"
        or block_entity_of(name) is not None
        or holds_fluid(name)
        or classes & PLAIN_REFUSED_CLASSES
        or family_of(name) is not None
        or (facts.source and aimed & set(properties_of(name)))
        or facts.sticky)


#: 5.2's row 5: the classes a part here writes.
PART_CLASSES = {"RedstoneWireBlock", "RepeaterBlock", "RedstoneTorchBlock",
                "RedstoneWallTorchBlock", "LeverBlock", "ButtonBlock",
                "BasePressurePlateBlock", "RedstoneLampBlock"}
#: With its rows 6 and 10: the comparator's class, and a piston arm's.
PLAIN_REFUSED_CLASSES = PART_CLASSES | {"ComparatorBlock", "PistonHeadBlock"}


class PlainTests(unittest.TestCase):
    """``Part.block`` takes exactly the blocks none of 5.2's reasons
    applies to, over every block the game has."""

    def test_every_blocks_default_state_is_plain_exactly_when_5_2_says(self):
        wrong = []
        plain = 0
        for name in sorted(BLOCK_IDS):
            refused = _independently_refused(name)
            said = _plain(BlockState(name))
            plain += said is None
            if (said is not None) != refused:
                wrong.append(f"{name}: {said!r}")
        self.assertEqual(wrong, [])
        self.assertGreater(plain, 0)
        self.assertLess(plain, len(BLOCK_IDS))

    def test_a_block_naming_its_derived_properties_is_refused_by_name(self):
        """Every block's complete default state names each property the
        game has, so a fence's, a wall's, a pane's and a stair's names the
        ones a block update derives, which the circuit settles."""
        wrong = []
        for name in sorted(BLOCK_IDS):
            derived = _common._derived(name)
            said = _plain(BlockState(name).canonical())
            refused = _independently_refused(name) or bool(derived)
            if (said is not None) != refused:
                wrong.append(f"{name}: {said!r}")
            elif derived and not _independently_refused(name):
                for key in derived:
                    if key not in said:
                        wrong.append(f"{name}: {key} not named in {said!r}")
        self.assertEqual(wrong, [])

    def test_each_reason_is_the_first_of_5_2_that_applies(self):
        wrong = []
        for name in sorted(BLOCK_IDS):
            said = _plain(BlockState(name))
            classes = classes_of(name)
            if said is None:
                continue
            if name in AIR_BLOCKS:
                want = "a cell kept empty is volume"
            elif name == "minecraft:structure_void":
                want = "leaves no cell to the world"
            elif "ComparatorBlock" in classes:
                want = "Part.comparator, phase 2"
            elif block_entity_of(name) is not None:
                want = "it holds a block entity, which a circuit carries"
            elif holds_fluid(name):
                want = "captured from the game"
            elif set(classes) & PART_CLASSES:
                want = "use Part."
            elif family_of(name) is not None:
                want = "a block that reads a signal"
            elif mechanics(name).source:
                want = "a signal source with a facing"
            elif mechanics(name).sticky:
                want = "Part.slime or Part.honey"
            else:
                want = "a piston arm"
            if want not in said:
                wrong.append(f"{name}: {said!r} wants {want!r}")
        self.assertEqual(wrong, [])

    def test_the_classes_5_2_names_are_the_games(self):
        """A class no block of the game has any more is a reason that
        refuses nothing: stale, after a game update."""
        known = {simple for name in BLOCK_IDS for simple in classes_of(name)}
        named = (PLAIN_REFUSED_CLASSES | set(parts._PART_CLASSES)
                 | set(parts._READERS_PLANNED) | set(parts._SOURCES_PLANNED)
                 | {parts._COMPARATOR, parts._PISTON_HEAD, parts._TARGET})
        self.assertEqual(sorted(named - known), [])
        self.assertEqual(set(parts._PART_CLASSES), PART_CLASSES,
                         "the part classes are 5.2's row 5")
        self.assertEqual(sorted(set(parts._PART_CLASSES.values())),
                         sorted(set(PART_KINDS) - {"block", "found"}))

    def test_a_plain_signal_source_and_a_falling_block_are_plain(self):
        for name in ("minecraft:redstone_block", "minecraft:target",
                     "minecraft:target[power=0]",
                     "minecraft:sand", "minecraft:grass_block",
                     "minecraft:oak_stairs", "minecraft:oak_fence",
                     "minecraft:sea_pickle[waterlogged=false]"):
            self.assertIsNone(_plain(BlockState.parse(name)), name)
        self.assertIsNotNone(_plain(BlockState("minecraft:sea_pickle")),
                             "a bare sea pickle is wet")

    def test_a_plain_signal_source_is_taken_at_rest_alone(self):
        """A signal source ``Part.block`` takes gives what its block gives
        at rest, or it stands as a hit left it with no tick to end it, as
        a pressed button would. Over every state of every block the game
        has whose rest state is plain and a source, the states giving
        another signal than that are the target's with power, each refused
        -- and a block that comes to have such a state fails here by
        name."""
        moving = []
        for name in sorted(BLOCK_IDS):
            rest = BlockState(name).canonical()
            if _plain(rest) is not None or not mechanics(name).source:
                continue
            values = properties_of(name)
            keys = sorted(values)
            for combo in itertools.product(*(values[key] for key in keys)):
                state = BlockState(name, dict(zip(keys, combo))).canonical()
                found = mechanics(state.name, state.properties)
                at_rest = mechanics(rest.name, rest.properties)
                if (found.weak, found.strong) == (at_rest.weak,
                                                  at_rest.strong):
                    self.assertIsNone(_plain(state), str(state))
                    continue
                moving.append(str(state))
                self.assertIn("write it at power 0", _plain(state) or "",
                              str(state))
        self.assertEqual(moving, [f"minecraft:target[power={power}]"
                                  for power in range(1, 16)])


def _toward(signals) -> frozenset:
    """The directions a signal goes: the neighbor in direction ``d``
    asks the face opposite ``d`` (``Mechanics.weak``'s docstring)."""
    return frozenset(d for d in FACES
                     if signals[FACES.index(OPPOSITE6[d])] != 0)


def _joins(connects) -> frozenset:
    return frozenset(side for side, joined in zip(WIRE_SIDES, connects)
                     if joined)


def _expected(kind: str, intent: dict) -> tuple:
    """5.1's table: ``(source, weak toward, strong toward, footing,
    joins)`` of a part's powered or lit state, from its intent."""
    four = frozenset(SIDES)
    every = frozenset(SIX)
    if kind == "repeater":
        d = intent["toward"]
        return (True, frozenset({d}), frozenset({d}), (("down", "rigid"),),
                frozenset({d, OPPOSITE6[d]}))
    if kind == "torch":
        on = intent["on"]
        foot = (("down", "center"),) if on == "down" else ((on, "full"),)
        return True, every - {on}, frozenset({"up"}), foot, four
    if kind in ("lever", "button"):
        on = intent["on"]
        return True, every, frozenset({on}), ((on, "full"),), four
    if kind == "plate":
        return (True, every, frozenset({"down"}),
                (("down", "rigid_or_center"),), four)
    if kind == "lamp":
        return False, frozenset(), frozenset(), (), frozenset()
    raise AssertionError(kind)


def _worked(part) -> BlockState:
    """A part's state powered or lit: what it gives off once played."""
    state = part.cells[part.at]
    if part.kind in ("repeater", "lever", "button"):
        return state.with_properties(powered="true")
    if part.kind == "torch":
        return state.with_properties(lit="true")
    if part.kind == "plate":
        if "power" in state.properties:
            return state.with_properties(power="15")
        return state.with_properties(powered="true")
    if part.kind == "dust":
        return state.with_properties(power="15")
    return state


def _found_facts(state: BlockState) -> tuple:
    found = mechanics(state.name, state.properties)
    return (found.source, _toward(found.weak), _toward(found.strong),
            footing(state.name, state.properties), _joins(found.connects))


class EmissionTests(unittest.TestCase):
    """5.1's table, per constructor and intent, against the generated
    facts; and the same check with the intent reversed fails, so the check
    is one that can fail."""

    def test_each_part_gives_off_what_its_intent_says(self):
        checked = 0
        for part, _ in every_part():
            if part.kind in ("block", "dust"):
                continue
            with self.subTest(part=part):
                found = _found_facts(_worked(part))
                self.assertEqual(found, _expected(part.kind,
                                                  dict(part.intent)))
                checked += 1
                if "toward" in part.intent or "on" in part.intent:
                    key = "toward" if "toward" in part.intent else "on"
                    reversed_ = {**part.intent,
                                 key: OPPOSITE6[part.intent[key]]}
                    self.assertNotEqual(found,
                                        _expected(part.kind, reversed_),
                                        "the twin of the check must fail")
        self.assertGreater(checked, 300)

    def test_a_repeater_gives_its_signal_toward_and_reads_behind(self):
        for toward in SIDES:
            state = _worked(Part.repeater(AT, toward=toward))
            found = mechanics(state.name, state.properties)
            self.assertEqual(_toward(found.weak), {toward})
            self.assertNotEqual(_toward(found.weak), {OPPOSITE6[toward]})
            # Unpowered, it gives nothing at all.
            rest = Part.repeater(AT, toward=toward).cells[AT]
            self.assertEqual(_toward(mechanics(rest.name,
                                               rest.properties).weak),
                             frozenset())

    def test_dust_gives_its_power_down_and_reads_its_sides(self):
        for dot in FLAGS:
            state = _worked(Part.dust(AT, dot=dot))
            found = mechanics(state.name, state.properties)
            weak = dict(zip(FACES, found.weak))
            self.assertEqual(weak["up"], 15, "15 to the block below it")
            self.assertEqual(weak["down"], 0, "nothing to the block above")
            for side in SIDES:
                self.assertEqual(weak[side], WORLD,
                                 "a side's signal reads the world")
            self.assertEqual(found.strong, found.weak)
            self.assertEqual(footing(state.name, state.properties),
                             (("down", "dust"),))
            self.assertEqual(found.connects, (True,) * 5,
                             "dust joins dust on every side and a climb")

    def test_a_plain_block_is_its_blocks_own(self):
        for block in ("minecraft:smooth_stone", "minecraft:glass",
                      "minecraft:redstone_block", "minecraft:target",
                      "minecraft:oak_stairs[facing=east,half=top]"):
            part = Part.block(AT, block)
            state = part.cells[AT]
            given = BlockState.parse(block).canonical()
            self.assertEqual(state, given)
            self.assertEqual(mechanics(state.name, state.properties),
                             mechanics(given.name, given.properties))
        stone = mechanics("minecraft:smooth_stone")
        self.assertFalse(stone.source)
        redstone = mechanics("minecraft:redstone_block")
        self.assertEqual(_toward(redstone.weak), frozenset(SIX))
        self.assertEqual(_toward(redstone.strong), frozenset())

    def test_a_floor_or_ceiling_handle_changes_no_signal_and_no_footing(self):
        for kind in ("lever", "button"):
            for on in ("down", "up"):
                seen = set()
                for handle in SIDES:
                    if kind == "lever":
                        part = Part.lever(AT, on=on, handle=handle)
                    else:
                        part = Part.button(AT, on=on, handle=handle,
                                           block="minecraft:oak_button")
                    seen.add(_found_facts(_worked(part)))
                self.assertEqual(len(seen), 1, (kind, on))


#: The eight frames the commutation test places a part by, each at 1c
#: 7.1's origin: the four facings, each mirrored or not.
ORIGIN = (5, 60, -7)
FRAMES = tuple(Frame(ORIGIN, facing, mirrored=mirrored) for mirrored in FLAGS
               for facing in ("south", "west", "north", "east"))

#: Plain blocks a frame turns, beside :func:`every_part`'s: each way a
#: block's own state can point -- a facing on four sides or six, an axis,
#: a face and a facing, the sides of a vine, a lichen and a mushroom block
#: -- and the connectors whose sides the circuit settles.
TURNING = ("minecraft:oak_stairs[facing=north]",
           "minecraft:oak_log[axis=x]", "minecraft:oak_log[axis=z]",
           "minecraft:quartz_pillar[axis=y]", "minecraft:hay_block[axis=x]",
           "minecraft:iron_chain[axis=z]",
           "minecraft:white_glazed_terracotta[facing=west]",
           "minecraft:anvil[facing=south]", "minecraft:carved_pumpkin",
           "minecraft:end_rod[facing=east]", "minecraft:end_rod[facing=up]",
           "minecraft:ladder[facing=east]", "minecraft:wall_torch",
           "minecraft:grindstone[face=wall,facing=east]",
           "minecraft:small_dripleaf[facing=west]",
           "minecraft:pink_petals[facing=east,flower_amount=2]",
           "minecraft:cocoa[facing=east]",
           "minecraft:attached_melon_stem[facing=north]",
           "minecraft:vine[east=true,up=true]",
           "minecraft:glow_lichen[north=true,down=true]",
           "minecraft:brown_mushroom_block[north=false,west=false]",
           "minecraft:cobblestone_wall", "minecraft:glass_pane",
           "minecraft:iron_bars")


def _commuting_parts():
    """Every part :func:`every_part` makes -- every constructor and every
    intent value, every button and every plate the game has among them --
    and a plain block of each way a state can point, casing and not."""
    for part, _ in every_part():
        yield part
    for block in TURNING:
        for casing in FLAGS:
            yield Part.block(AT, block, casing=casing)


def _placed_alike(part: Part, frame: Frame, *, turn: bool = True) -> Part:
    """The part the identity frame at ``frame``'s origin places where
    ``frame`` places ``part``: at ``frame.cell(*part.at)`` less the origin,
    and, with ``turn``, every direction of its intent, as given and
    defaulted -- ``toward``, ``on`` and a floor's or ceiling's ``handle`` --
    through ``frame.heading``, and a plain block's state through
    ``frame.state``; every other intent as it is."""
    x, y, z = frame.cell(*part.at)
    ox, oy, oz = frame.origin
    intent = dict(part.intent)
    if turn:
        for key in ("toward", "on", "handle"):
            if key in intent:
                intent[key] = frame.heading(intent[key])
        if part.kind == "block":
            intent["block"] = frame.state(intent["block"])
    return getattr(Part, part.kind)((x - ox, y - oy, z - oz), **intent)


class CommutationTests(unittest.TestCase):
    """A part placed by any of the eight frames is the part named by the
    frame's own words, placed unturned: every constructor, every intent
    value, so an intent turns with the frame exactly as the state it
    writes does. And leaving the intent's directions where they were puts
    another state in the world, so the check is one that can fail."""

    def test_a_part_turned_is_the_part_its_turned_intent_names(self):
        made = list(_commuting_parts())
        for part in made:
            for frame in FRAMES:
                turned = Circuit([part], name="one").turned(frame)
                alike = Circuit([_placed_alike(part, frame)], name="one")
                self.assertEqual(turned.world_cells(),
                                 alike.at(*frame.origin).world_cells(),
                                 (part, frame))
        self.assertEqual({part.kind for part in made},
                         set(PART_KINDS) - {"found"})
        for kind, blocks in (("button", BUTTONS), ("plate", PLATES)):
            self.assertEqual(sorted({part.intent["block"] for part in made
                                     if part.kind == kind}), blocks, kind)

    def test_an_intent_left_unturned_puts_another_state_there(self):
        """Wherever a frame moves a part's intent -- a repeater's toward,
        a torch's, lever's or button's on, a floor lever's handle left out
        and so north, a plain block's facing or axis -- the same words
        placed unturned write another state; and every kind with a
        direction meets such a frame."""
        moved = set()
        for part in _commuting_parts():
            for frame in FRAMES:
                stay = _placed_alike(part, frame, turn=False)
                if stay.intent == _placed_alike(part, frame).intent:
                    continue
                moved.add(part.kind)
                turned = Circuit([part], name="one").turned(frame)
                stayed = Circuit([stay], name="one").at(*frame.origin)
                self.assertNotEqual(turned.world_cells(),
                                    stayed.world_cells(), (part, frame))
        self.assertEqual(moved, {"block", "repeater", "torch", "lever",
                                 "button"})
        # A floor lever's handle, left out, is the north the frame turns.
        lever = Part.lever(AT, on="down")
        west = FRAMES[1]
        self.assertEqual(west.facing, "west")
        self.assertEqual(_placed_alike(lever, west).intent["handle"],
                         west.heading("north"))
        self.assertNotEqual(west.heading("north"), "north")


ONE_OF_EACH = (
    (lambda: Part.block((0, -1, 0), "minecraft:smooth_stone", casing=True),
     "Part.block((0, -1, 0), 'minecraft:smooth_stone', casing=True)",
     "smooth_stone at (0, -1, 0), casing"),
    (lambda: Part.dust((1, 0, 0)), "Part.dust((1, 0, 0))",
     "dust at (1, 0, 0)"),
    (lambda: Part.dust((1, 0, 1), dot=True), "Part.dust((1, 0, 1), dot=True)",
     "dust at (1, 0, 1), kept a dot"),
    (lambda: Part.repeater((3, 0, 0), toward="east"),
     "Part.repeater((3, 0, 0), toward='east', delay=1)",
     "repeater at (3, 0, 0) toward east, delay 1"),
    (lambda: Part.repeater((3, 0, 1), toward="north", delay=3, powered=True,
                           locked=True),
     "Part.repeater((3, 0, 1), toward='north', delay=3, powered=True, "
     "locked=True)",
     "repeater at (3, 0, 1) toward north, delay 3, powered, locked"),
    (lambda: Part.torch((0, 0, 0), on="down"),
     "Part.torch((0, 0, 0), on='down')",
     "torch at (0, 0, 0) on the block below it"),
    (lambda: Part.torch((0, 0, 1), on="west", lit=False),
     "Part.torch((0, 0, 1), on='west', lit=False)",
     "torch at (0, 0, 1) on the block to its west, unlit"),
    (lambda: Part.lever((0, 0, 0), on="down"),
     "Part.lever((0, 0, 0), on='down', handle='north')",
     "lever at (0, 0, 0) on the block below it, handle north, off"),
    (lambda: Part.lever((0, 1, 0), on="up", handle="east", powered=True),
     "Part.lever((0, 1, 0), on='up', handle='east', powered=True)",
     "lever at (0, 1, 0) on the block above it, handle east, on"),
    (lambda: Part.lever((1, 0, 0), on="south"),
     "Part.lever((1, 0, 0), on='south')",
     "lever at (1, 0, 0) on the block to its south, off"),
    (lambda: Part.button((0, 0, 0), on="east", block="minecraft:oak_button"),
     "Part.button((0, 0, 0), on='east', block='minecraft:oak_button')",
     "oak_button at (0, 0, 0) on the block to its east"),
    (lambda: Part.button((0, 0, 1), on="down",
                         block="minecraft:stone_button"),
     "Part.button((0, 0, 1), on='down', block='minecraft:stone_button', "
     "handle='north')",
     "stone_button at (0, 0, 1) on the block below it, handle north"),
    (lambda: Part.plate((2, 0, 0), block="minecraft:oak_pressure_plate"),
     "Part.plate((2, 0, 0), block='minecraft:oak_pressure_plate')",
     "oak_pressure_plate at (2, 0, 0)"),
    (lambda: Part.lamp((4, 0, 0)), "Part.lamp((4, 0, 0))",
     "lamp at (4, 0, 0)"),
    (lambda: Part.lamp((4, 0, 1), lit=True), "Part.lamp((4, 0, 1), lit=True)",
     "lamp at (4, 0, 1), lit"),
    (lambda: _found((5, 0, 0), "minecraft:observer[facing=up]"),
     "<Part as found at (5, 0, 0): "
     "minecraft:observer[facing=up,powered=false]>",
     "observer[facing=up,powered=false] at (5, 0, 0), as found"),
)


class ValueTests(unittest.TestCase):
    """A part is a value: equal by what it writes and means, hashable,
    immutable, copied as itself, and pickled through its constructor."""

    def test_repr_and_describe(self):
        kinds = set()
        for make, shown, said in ONE_OF_EACH:
            part = make()
            kinds.add(part.kind)
            self.assertEqual(repr(part), shown)
            self.assertEqual(part.describe(), said)
            self.assertNotIn("minecraft:", part.describe())
        self.assertEqual(kinds, set(PART_KINDS))

    def test_equal_by_kind_cells_casing_and_intent(self):
        a = Part.repeater(AT, toward="east")
        self.assertEqual(a, Part.repeater(AT, toward="east", delay=1))
        self.assertEqual(hash(a), hash(Part.repeater(list(AT),
                                                     toward="east")))
        self.assertNotEqual(a, Part.repeater(AT, toward="west"))
        self.assertNotEqual(a, Part.repeater((0, 0, 0), toward="east"))
        self.assertNotEqual(a, Part.repeater(AT, toward="east", delay=2))
        self.assertNotEqual(Part.block(AT, "minecraft:stone"),
                            Part.block(AT, "minecraft:stone", casing=True))
        # A floor lever's handle is intent and a state: two parts.
        self.assertNotEqual(Part.lever(AT, on="down"),
                            Part.lever(AT, on="down", handle="east"))
        self.assertEqual(Part.lever(AT, on="down"),
                         Part.lever(AT, on="down", handle="north"))
        self.assertNotEqual(a, "repeater")
        # Two parts are one exactly when they write one state as one
        # casing: a handle left out is the north it defaults to.
        made = list(every_part())
        self.assertEqual(len({part for part, _ in made}),
                         len({(state, part.casing) for part, state in made}))

    def test_copies_and_pickles(self):
        for make, _, _ in ONE_OF_EACH:
            part = make()
            self.assertIs(copy.copy(part), part)
            self.assertIs(copy.deepcopy(part), part)
            for protocol in range(2, pickle.HIGHEST_PROTOCOL + 1):
                back = pickle.loads(pickle.dumps(part, protocol))
                self.assertEqual(back, part)
                self.assertEqual(hash(back), hash(part))
                self.assertEqual(back.casing, part.casing)
                self.assertEqual(dict(back.intent), dict(part.intent))
        for part, _ in every_part():
            self.assertEqual(pickle.loads(pickle.dumps(part)), part)

    def test_immutable(self):
        part = Part.repeater(AT, toward="east")
        for name in ("kind", "at", "cells", "casing", "intent", "_kind",
                     "_cells", "other"):
            with self.assertRaises(AttributeError):
                setattr(part, name, None)
        with self.assertRaises(AttributeError):
            del part.at
        with self.assertRaises(TypeError):
            part.cells[AT] = BlockState("minecraft:stone")
        with self.assertRaises(TypeError):
            part.intent["delay"] = 2
        self.assertEqual(str(part.cells[AT]),
                         "minecraft:repeater[delay=1,facing=west,"
                         "locked=false,powered=false]")


class InferredTests(unittest.TestCase):
    """A state read off a world or a schematic is the part that writes it,
    or kept as found -- never forced into a part that would write another
    state."""

    def test_every_part_is_inferred_back_from_its_state(self):
        for part, _ in every_part():
            with self.subTest(part=part):
                state = part.cells[AT]
                back = _inferred(AT, state)
                if part.kind == "block" and part.casing:
                    # Casing is a rule's word, which no state carries.
                    self.assertEqual(back, Part.block(AT,
                                                      part.intent["block"]))
                else:
                    self.assertEqual(back, part)
                self.assertEqual(back.cells[AT], state)

    def test_a_state_no_constructor_writes_is_found(self):
        for state in ("minecraft:stone_button[face=wall,facing=east,"
                      "powered=true]",
                      "minecraft:oak_pressure_plate[powered=true]",
                      "minecraft:light_weighted_pressure_plate[power=3]",
                      "minecraft:oak_door[half=upper]",
                      "minecraft:observer[facing=down,powered=true]",
                      "minecraft:target[power=11]",
                      "minecraft:piston[facing=up]",
                      "minecraft:lava",
                      "minecraft:water[level=1]",
                      "minecraft:oak_stairs[waterlogged=true]"):
            with self.subTest(state=state):
                back = _inferred(AT, state)
                self.assertEqual(back.kind, "found")
                given = BlockState.parse(state).canonical()
                self.assertEqual(back.cells[AT], given)
                self.assertEqual(dict(back.intent), {"state": str(given)})
                self.assertFalse(back.casing)

    def test_a_part_that_would_write_another_state_is_not_forced(self):
        """The constructors write back every legal state they name, so
        this guard is reached only by a constructor gone wrong: a part that
        would write another state than the one read is kept as found."""
        state = BlockState.parse("minecraft:redstone_lamp[lit=false]")
        wrong = Part.lamp(AT, lit=True)
        with mock.patch.object(parts, "_named_part",
                               lambda cell, found, classes: wrong):
            back = _inferred(AT, state)
        self.assertEqual(back.kind, "found")
        self.assertEqual(back.cells[AT], state)

    def test_a_target_at_rest_is_a_block_and_a_hit_one_as_found(self):
        self.assertEqual(_inferred(AT, "minecraft:target[power=0]"),
                         Part.block(AT, "minecraft:target"))
        hit = _inferred(AT, "minecraft:target[power=15]")
        self.assertEqual(hit, _found(AT, "minecraft:target[power=15]"))
        self.assertEqual(str(hit.cells[AT]), "minecraft:target[power=15]")

    def test_a_derived_shape_is_left_to_the_circuit(self):
        fence = ("minecraft:oak_fence[east=true,north=false,south=false,"
                 "waterlogged=false,west=true]")
        self.assertEqual(_inferred(AT, fence),
                         Part.block(AT, "minecraft:oak_fence"))
        stair = ("minecraft:oak_stairs[facing=east,half=bottom,"
                 "shape=outer_left,waterlogged=false]")
        self.assertEqual(_inferred(AT, stair),
                         Part.block(AT, "minecraft:oak_stairs[facing=east]"))

    def test_settled_dust_is_dust_and_a_dot_a_dot(self):
        line = ("minecraft:redstone_wire[east=side,north=none,power=7,"
                "south=none,west=side]")
        self.assertEqual(_inferred(AT, line), Part.dust(AT))
        dot = ("minecraft:redstone_wire[east=none,north=none,power=0,"
               "south=none,west=none]")
        self.assertEqual(_inferred(AT, dot), Part.dust(AT, dot=True))
        climb = ("minecraft:redstone_wire[east=up,north=none,power=3,"
                 "south=none,west=none]")
        self.assertEqual(_inferred(AT, climb), Part.dust(AT))

    def test_what_is_no_part_at_all(self):
        for state in ("minecraft:air", "minecraft:structure_void",
                      "minecraft:chest", "minecraft:hopper",
                      "minecraft:comparator"):
            with self.assertRaises(NBTError) as caught:
                _inferred(AT, state)
            self.assertNotIsInstance(caught.exception, IllegalBlock)
            with self.assertRaises(NBTError):
                _found(AT, state)
        with self.assertRaises(IllegalBlock):
            _inferred(AT, "minecraft:quartz_wall")
        with self.assertRaises(IllegalBlock):
            _found(AT, "minecraft:stone[facing=east]")
        with self.assertRaises(TypeError):
            _found(AT, Mix([("minecraft:stone", 1)]))
        with self.assertRaises(NBTError):
            _found((0, 0), "minecraft:observer")

    def test_a_found_part_keeps_its_state_whole(self):
        part = _found(AT, BlockState("minecraft:observer"))
        self.assertEqual(part.kind, "found")
        self.assertEqual(str(part.cells[AT]),
                         "minecraft:observer[facing=south,powered=false]")
        self.assertEqual(dict(part.intent),
                         {"state": "minecraft:observer[facing=south,"
                                   "powered=false]"})
        self.assertEqual(part, _found(AT, "minecraft:observer[facing=south]"))


#: The step to each face, across +x, up +y, out +z.
STEP = {"down": (0, -1, 0), "up": (0, 1, 0), "north": (0, 0, -1),
        "south": (0, 0, 1), "west": (-1, 0, 0), "east": (1, 0, 0)}

#: A rig verb and the length of its step tuple.
VERB_LENGTHS = {"wake": 2, "use": 2, "press": 2, "drop": 4, "expect": 4,
                "delay": 6}

#: The block each stimulus and observation must find where it acts.
STIMULATED = {"use": "LeverBlock", "press": "ButtonBlock",
              "drop": "BasePressurePlateBlock"}

#: A lamp's two rest values and a lever pulled, as a state says them.
LIT = {"lit": "true"}
DARK = {"lit": "false"}
PULLED = {"powered": "true"}


def _toward_cell(face: str, count: int) -> tuple:
    """The cell ``count`` steps toward ``face`` from the part under test,
    which stands at ``(0, 0, 0)``."""
    return tuple(count * value for value in STEP[face])


def rig_steps() -> dict:
    """1c 4.5's steps, written out from its table, by case id: what each
    rig and its twin put to the game, every expectation's properties and
    bound, every delay's ticks, each in the order the scenario's digest
    keeps."""
    here = (0, 0, 0)
    steps = {}
    for x in SIX:
        lamp = _toward_cell(x, 2)
        lever = (("wake", 0), ("expect", lamp, DARK, 0), ("use", here),
                 ("expect", lamp, LIT, 2), ("use", here),
                 ("expect", lamp, DARK, 6))
        button = (("wake", 0), ("expect", lamp, DARK, 0), ("press", here),
                  ("expect", lamp, LIT, 2), ("expect", lamp, DARK, 30))
        for twin in ("", "_twin"):
            steps[f"part_lever_on_{x}{twin}"] = lever
            steps[f"part_button_on_{x}{twin}"] = button
    for x in ("down",) + SIDES:
        lever, lamp = _toward_cell(x, 2), (0, 1, 0)
        torch = (("wake", 0), ("expect", lamp, LIT, 0), ("use", lever),
                 ("expect", lamp, DARK, 8), ("use", lever),
                 ("expect", lamp, LIT, 4))
        for twin in ("", "_twin"):
            steps[f"part_torch_on_{x}{twin}"] = torch
    for d in SIDES:
        back = _toward_cell(d, -1)
        lever, lamp = (back[0], back[1] + 1, back[2]), _toward_cell(d, 1)
        repeater = (("wake", 0), ("expect", lamp, DARK, 0), ("use", lever),
                    ("delay", lever, PULLED, lamp, LIT, 2),
                    ("expect", lamp, LIT, 4), ("use", lever),
                    ("expect", lamp, DARK, 8))
        for twin in ("", "_twin"):
            steps[f"part_repeater_toward_{d}{twin}"] = repeater
    for k in (2, 3, 4):
        steps[f"part_repeater_delay_{k}"] = (
            ("wake", 0), ("use", (-1, 1, 0)),
            ("delay", (-1, 1, 0), PULLED, (1, 0, 0), LIT, 2 * k))
    for plate in ("oak_pressure_plate", "light_weighted_pressure_plate"):
        for twin, lamp in (("", (0, -2, 0)), ("_twin", (0, -3, 0))):
            steps[f"part_plate_{plate}{twin}"] = (
                ("wake", 0), ("expect", lamp, DARK, 0),
                ("drop", here, "minecraft:stone", 1),
                ("expect", lamp, LIT, 20))
    for twin in ("", "_twin"):
        steps[f"part_lamp{twin}"] = (("wake", 0), ("use", (1, 0, 0)),
                                     ("expect", here, LIT, 2))
    # The dust's four lamps, in the game's order of the sides.
    lamps = [STEP[side] for side in ("north", "south", "west", "east")]
    for twin in ("", "_twin"):
        steps[f"part_dust{twin}"] = (
            (("wake", 0), ("use", (0, -2, 0)))
            + tuple(("expect", lamp, LIT, 2) for lamp in lamps)
            + (("use", (0, -2, 0)),)
            + tuple(("expect", lamp, DARK, 6) for lamp in lamps))
    steps["part_block_twin"] = steps["part_lever_on_east"]
    return steps


#: Where the game's answers for the rigs are vendored, by
#: ``python tools/probe_machines.py --version 26.3 --family parts``.
PARTS_FIXTURE = os.path.join(_ROOT, "fixtures", "machines", "parts.json")

#: The one frame every rig runs in, ``(facing, mirrored)``: the identity.
RIG_FRAME = ("south", False)


@functools.lru_cache(maxsize=None)
def vendored() -> tuple:
    """``(verdicts, records)``: :data:`PARTS_FIXTURE` read through the
    harness's two loaders -- ``scenario.read_verdicts``, ``{pin: (Verdict,
    ...)}``, and ``scenario.read_cases``, one ``CaseRecord`` a case in the
    fixture's order -- once a module run, and handed out read-only, so no
    test changes what the next one reads. A memo, held to both loaders
    read uncached by ``RigTests``."""
    table = sc.read_verdicts(PARTS_FIXTURE)
    records = sc.read_cases(PARTS_FIXTURE)
    return (MappingProxyType(table),
            tuple(record._replace(measures=MappingProxyType(record.measures))
                  for record in records))


class RigTests(unittest.TestCase):
    """The rigs and twins put to the game: 54 cases on 54 layouts, every
    constructor and every value that decides where a signal goes, how long
    it takes or what stands at rest among them, every rig at rest by
    construction, and steps the harness can compile, all held without the
    game; and what the game answered for each, read from the family's
    vendored fixture through ``scenario.read_verdicts`` and
    ``scenario.read_cases``, each verdict found by its case's layout digest
    and the digest its steps compile to (:meth:`pinned`)."""

    @classmethod
    def setUpClass(cls):
        cls.cases = rigs.cases()
        cls.by_id = {case.id: case for case in cls.cases}

    def test_fifty_four_cases_by_id(self):
        self.assertEqual(len(self.cases), 54)
        self.assertEqual(len(self.by_id), 54, "every id once")
        for case in self.cases:
            self.assertRegex(case.id, r"\Apart_[a-z0-9_]+\Z")
            self.assertIsInstance(case, rigs.RigCase)
            twin = case.id.endswith("_twin")
            self.assertEqual(case.outcome, "fail" if twin else "pass", case.id)
            if twin and case.id != "part_block_twin":
                self.assertIn(case.id[:-len("_twin")], self.by_id,
                              "a twin stands beside its rig")
        counts: dict = {}
        for case in self.cases:
            kind = ("delay" if case.id.startswith("part_repeater_delay_")
                    else case.part)
            counts[kind] = counts.get(kind, 0) + 1
        self.assertEqual(counts, {"lever": 12, "button": 12, "torch": 10,
                                  "repeater": 8, "delay": 3, "plate": 4,
                                  "lamp": 2, "dust": 2, "block": 1})
        self.assertEqual(rigs.RigCase._fields, ("id", "part", "intent",
                                                "circuit", "steps", "outcome"))
        self.assertEqual(rigs.STEP_VERBS, ("wake", "use", "press", "drop",
                                           "expect", "delay"))
        self.assertIs(rigs.cases(), self.cases, "built once and kept")

    def test_no_two_cases_share_a_layout(self):
        seen: dict = {}
        for case in self.cases:
            seen.setdefault(case.circuit.layout_digest(), []).append(case.id)
        self.assertEqual([ids for ids in seen.values() if len(ids) > 1], [])

    def test_every_constructor_and_every_deciding_value_meets_the_game(self):
        """Each value an intent argument can take that decides where a
        signal goes, how long it takes or what stands at rest is put to the
        game by a rig or a twin; the values are the constructors' own
        domains, so a value added without a rig fails here by name."""
        delays = sorted(int(value) for value in
                        properties_of("minecraft:repeater")["delay"])
        domains = {("repeater", "toward"): set(parts.COMPASS),
                   ("repeater", "delay"): set(delays),
                   ("lever", "on"): set(parts._HUNG_ON),
                   ("button", "on"): set(parts._HUNG_ON),
                   ("torch", "on"): set(parts._TORCH_ON),
                   ("dust", "dot"): set(FLAGS),
                   ("lamp", "lit"): set(FLAGS)}
        found: dict = {key: set() for key in domains}
        for case in self.cases:
            for key, value in case.intent:
                if (case.part, key) in found:
                    found[(case.part, key)].add(value)
        self.assertEqual(found, domains)
        self.assertEqual({case.part for case in self.cases},
                         set(PART_KINDS) - {"found"})
        self.assertEqual({case.part for case in self.cases
                          if case.outcome == "pass"},
                         set(PART_KINDS) - {"found", "block"},
                         "the plain block's rig is the lever's on east")

    def test_the_plain_blocks_twin_is_the_lever_rig_on_glass(self):
        rig = self.by_id["part_lever_on_east"].circuit.blocks
        twin = self.by_id["part_block_twin"].circuit.blocks
        self.assertEqual(set(rig), set(twin))
        self.assertEqual({cell for cell in rig if rig[cell] != twin[cell]},
                         {(1, 0, 0)})
        self.assertEqual(rig[(1, 0, 0)], BlockState("minecraft:smooth_stone"))
        self.assertEqual(twin[(1, 0, 0)], BlockState("minecraft:glass"))
        self.assertEqual(self.by_id["part_block_twin"].steps,
                         self.by_id["part_lever_on_east"].steps)

    def test_a_rig_for_each_plate_class_and_a_button_class(self):
        plates = {classes_of(name)[0] for name in BLOCK_IDS
                  if "BasePressurePlateBlock" in classes_of(name)}
        self.assertEqual(plates, {"PressurePlateBlock",
                                  "WeightedPressurePlateBlock"})
        rigged = {classes_of(dict(case.intent)["block"])[0]
                  for case in self.cases
                  if case.part == "plate" and case.outcome == "pass"}
        self.assertEqual(rigged, plates)
        self.assertTrue(all("ButtonBlock" in classes_of(dict(case.intent)
                                                        ["block"])
                            for case in self.cases if case.part == "button"))

    def test_the_delay_rigs_are_toward_east_but_for_their_delay(self):
        east = self.by_id["part_repeater_toward_east"]
        for delay in (2, 3, 4):
            case = self.by_id[f"part_repeater_delay_{delay}"]
            self.assertEqual(set(case.circuit.blocks), set(east.circuit.blocks))
            for cell, state in case.circuit.blocks.items():
                other = east.circuit.blocks[cell]
                if state.name == "minecraft:repeater":
                    self.assertEqual(state.with_properties(delay="1"), other)
                    self.assertEqual(state.properties["delay"], str(delay))
                else:
                    self.assertEqual(state, other, cell)
            self.assertEqual(case.steps[-1][0], "delay")
            self.assertEqual(case.steps[-1][-1], 2 * delay,
                             "a delay of k is 2k game ticks")
        self.assertIn(("delay", (-1, 1, 0), {"powered": "true"}, (1, 0, 0),
                       {"lit": "true"}, 2), east.steps,
                      "delay 1 is measured in every toward rig")

    def test_every_rig_is_unplaced_and_at_rest_by_construction(self):
        """Every circuit is unplaced and its dust settled: the wire rule
        over the settled circuit derives every dust's sides and power as
        they stand. A twin may declare a rest value the game will not keep
        -- the lit lamp nothing powers -- which is what makes it fail."""
        from heaton_voxel.craft._plan import PlanView
        from heaton_voxel.craft.redstone import settle_wires, wire_sides

        wired = 0
        for case in self.cases:
            circuit = case.circuit
            self.assertIsNone(circuit.frame, case.id)
            self.assertEqual(circuit.name, case.id)
            view = PlanView.of(dict(circuit.blocks))
            for cell in circuit.wire_cells:
                wired += 1
                self.assertEqual(wire_sides(view, cell), circuit.blocks[cell])
            if circuit.wire_cells:
                self.assertEqual(settle_wires(view, circuit.wire_cells),
                                 {cell: int(circuit.blocks[cell]
                                            .properties["power"])
                                  for cell in circuit.wire_cells})
        self.assertEqual(wired, 2, "the dust rig and its twin")

    def test_steps_are_in_the_neutral_vocabulary(self):
        """Each step a tuple of a verb and its arguments, the first a wake
        that changes nothing; each stimulus finds the block it works and
        each observation a lamp or the lever it watches, so a twin fails by
        what it does, never by a missing block; props are read-only maps of
        property names to values."""
        for case in self.cases:
            blocks = case.circuit.blocks
            self.assertEqual(case.steps[0], ("wake", 0), case.id)
            for step in case.steps:
                verb = step[0]
                self.assertIn(verb, rigs.STEP_VERBS, case.id)
                self.assertEqual(len(step), VERB_LENGTHS[verb], (case.id, step))
                if verb in STIMULATED:
                    self.assertIn(STIMULATED[verb],
                                  classes_of(blocks[step[1]].name),
                                  (case.id, step))
                if verb == "drop":
                    self.assertEqual(step[2:], ("minecraft:stone", 1))
                if verb == "expect":
                    self.assertEqual(blocks[step[1]].name,
                                     "minecraft:redstone_lamp", case.id)
                    self.assertIsInstance(step[3], int)
                if verb == "delay":
                    self.assertEqual(blocks[step[1]].name, "minecraft:lever")
                    self.assertEqual(blocks[step[3]].name,
                                     "minecraft:redstone_lamp")
                for props in step[2:]:
                    if not hasattr(props, "items"):
                        continue
                    self.assertTrue(all(isinstance(key, str)
                                        and isinstance(value, str)
                                        for key, value in props.items()))
                    with self.assertRaises(TypeError):
                        props["lit"] = "maybe"

    def test_every_cases_steps_are_4_5s(self):
        """What each case puts to the game, step for step, as 4.5's table
        says it: the expectations' properties and bounds, each delay's
        ticks, a twin's steps its rig's, and every rig of a control
        ending on its lamp's other state. A verdict is pinned to these
        steps' digest, so one mistaken here would be run, and pinned."""
        written = rig_steps()
        self.assertEqual(len(written), 54)
        self.assertEqual(sorted(self.by_id), sorted(written))
        for case in self.cases:
            with self.subTest(case=case.id):
                self.assertEqual(case.steps, written[case.id])

    def test_every_part_hangs_or_stands_on_a_block_of_its_rig(self):
        """A lever, a button or a torch hangs on a full block of its own
        circuit, the rig's smooth stone or the twin's glass, and a plate
        and a repeater stand on one: each case is self-supporting."""
        for case in self.cases:
            blocks = case.circuit.blocks
            for part in case.circuit.parts:
                if part.kind in ("lever", "button", "torch"):
                    on = part.intent["on"]
                elif part.kind in ("plate", "repeater"):
                    on = "down"
                else:
                    continue
                below = tuple(a + b for a, b in zip(part.at, STEP[on]))
                self.assertIn(blocks.get(below),
                              (BlockState("minecraft:smooth_stone"),
                               BlockState("minecraft:glass")),
                              (case.id, part))

    def test_rigs_build_nothing_when_imported_and_import_no_harness(self):
        path = rigs.__file__
        with open(path, encoding="utf-8") as handle:
            tree = ast.parse(handle.read(), filename=path)
        defined = {node.name for node in tree.body
                   if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
        builders = defined | {"Circuit", "Part"}
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                continue
            for inner in ast.walk(node):
                if isinstance(inner, ast.Call):
                    func = inner.func
                    name = func.id if isinstance(func, ast.Name) else (
                        func.value.id if isinstance(func, ast.Attribute)
                        and isinstance(func.value, ast.Name) else None)
                    self.assertNotIn(name, builders,
                                     "rigs.py builds a case when imported")
        imported = {node.module for node in ast.walk(tree)
                    if isinstance(node, ast.ImportFrom) and node.module}
        self.assertFalse(imported & {"scenario", "proven", ".scenario",
                                     ".proven"}, imported)
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                self.assertNotIn(node.module, ("scenario", "proven"))
                for alias in node.names:
                    self.assertNotIn(alias.name, ("scenario", "proven"))

    # -- what the game answered ----------------------------------------------

    def fail_pin(self, case_id: str, pin: str, problem=None):
        """Fail, naming the case, its frame, its layout and the command that
        would run it again (``scenario.pin_message``), and ``problem``."""
        facing, mirrored = RIG_FRAME
        message = sc.pin_message(SimpleNamespace(
            rule=case_id, facing=facing, mirrored=mirrored, pin=pin))
        self.fail(message if problem is None else f"{message} ({problem})")

    def pinned(self, case_id: str, circuit, steps, table):
        """The verdict ``table`` holds for ``circuit`` in the frame every
        rig runs in: found by the circuit's layout digest, and held to be
        ``case_id``'s and to name the one scenario ``steps`` compile to
        (``scenario.compile_rig_steps``). Anything else fails by name
        (:meth:`fail_pin`), so a rig whose cells or steps have changed since
        its family was run fails here, with the command to run it again."""
        pin = circuit.layout_digest()
        verdict = sc.verdict_for(pin, *RIG_FRAME, verdicts=table)
        if verdict is None:
            self.fail_pin(case_id, pin)
        if verdict.rule != case_id:
            self.fail_pin(case_id, pin,
                          f"the verdict for this layout is {verdict.rule}'s")
        compiled = sc.compile_rig_steps(steps).digest()
        if verdict.scenario_digests != (compiled,):
            ran = ", ".join(f"{digest[:12]}..."
                            for digest in verdict.scenario_digests)
            self.fail_pin(case_id, pin,
                          f"the game ran the scenario {ran} there, and its "
                          f"steps compile to {compiled[:12]}...")
        return verdict

    def recorded(self, case):
        """The vendored record of ``case`` -- what its verdict does not keep
        -- found as :meth:`pinned` finds the verdict: by the case's layout
        digest in the frame every rig runs in, and held to be the case's
        one record, of the scenario its steps compile to. Anything else
        fails by name, with the command to run it again."""
        pin = case.circuit.layout_digest()
        found = [record for record in vendored()[1]
                 if (record.pin, (record.facing, record.mirrored))
                 == (pin, RIG_FRAME)]
        if not found:
            self.fail_pin(case.id, pin, "the vendored fixture holds no "
                          "record of this layout")
        if len(found) > 1 or found[0].rule != case.id:
            held = ", ".join(f"{record.rule} ({record.scenario_name})"
                             for record in found)
            self.fail_pin(case.id, pin, f"the vendored fixture's records of "
                          f"this layout are {held}")
        compiled = sc.compile_rig_steps(case.steps).digest()
        if found[0].scenario != compiled:
            self.fail_pin(case.id, pin, f"the game ran the scenario "
                          f"{found[0].scenario[:12]}... there, and its steps "
                          f"compile to {compiled[:12]}...")
        return found[0]

    def test_the_fixture_is_read_once_as_its_loaders_read_it(self):
        """The module reads the vendored fixture once, and what it keeps is
        what ``scenario.read_verdicts`` and ``scenario.read_cases`` read
        from it uncached, handed out read-only."""
        table, records = vendored()
        with mock.patch.object(sc, "read_verdicts",
                               side_effect=AssertionError("read again")), \
                mock.patch.object(sc, "read_cases",
                                  side_effect=AssertionError("read again")):
            again = vendored()
        self.assertIs(again[0], table)
        self.assertIs(again[1], records)
        self.assertEqual(dict(table), sc.read_verdicts(PARTS_FIXTURE))
        self.assertEqual(records, sc.read_cases(PARTS_FIXTURE))
        with self.assertRaises(TypeError):
            table["0" * 64] = ()
        for record in records:
            with self.assertRaises(TypeError):
                record.measures["delay_1"] = 0

    def test_the_fixture_holds_every_case_once_and_nothing_else(self):
        """The family's fixture holds each of the 54 cases once, under its
        id, in the frame every rig runs in and as the scenario ``rig``, on
        the 54 layouts the rigs build, no two on one, and for the game the
        shipped table names; a case renamed, dropped or added since its
        family was run fails here by name."""
        table, records = vendored()
        again = (f"to run the family again: python tools/probe_machines.py "
                 f"--version {proven.GAME_VERSION} --family parts")
        rules = [record.rule for record in records]
        self.assertEqual(set(rules), set(self.by_id), again)
        self.assertEqual(len(rules), len(set(rules)), "each case once")
        self.assertEqual(set(table), {case.circuit.layout_digest()
                                      for case in self.cases}, again)
        self.assertEqual(len({record.pin for record in records}), 54,
                         "no two cases on one layout")
        for record in records:
            with self.subTest(case=record.rule):
                self.assertEqual((record.facing, record.mirrored), RIG_FRAME)
                self.assertEqual(record.scenario_name, "rig")
                self.assertEqual(record.game, proven.GAME_VERSION)

    def test_each_case_is_pinned_by_its_layout_and_compiled_scenario(self):
        """Each case's verdict is found by its circuit's layout digest and
        names its id and the digest its steps compile to, as the record
        beside it does; it ran in one frame alone, placed as that frame
        places the circuit, for the game and DataVersion the shipped table
        names; and the shipped ``proven.py``, composed from every vendored
        family, answers for it alike."""
        table, _ = vendored()
        frame = Frame((0, 0, 0), RIG_FRAME[0], mirrored=RIG_FRAME[1])
        for case in self.cases:
            with self.subTest(case=case.id):
                verdict = self.pinned(case.id, case.circuit, case.steps, table)
                pin = case.circuit.layout_digest()
                record = self.recorded(case)
                placed = case.circuit.turned(frame).placed_digest()
                self.assertEqual(table[pin], (verdict,), "one frame alone")
                self.assertEqual((verdict.family, verdict.scenarios),
                                 ("parts", ("rig",)))
                self.assertEqual((verdict.placed, record.placed),
                                 (placed, placed))
                self.assertEqual((verdict.game, verdict.data_version),
                                 (proven.GAME_VERSION, proven.DATA_VERSION))
                self.assertEqual(sc.verdict_for(pin, *RIG_FRAME), verdict,
                                 "the shipped proven.py answers as the "
                                 "fixture does")

    def test_every_rig_held_in_every_copy_and_every_twin_in_none(self):
        """What a verdict does not keep, read through ``read_cases``: every
        rig passed, holding in every copy of every run, and every twin
        failed in every copy -- by what it does: its first failure is an
        observation of its own cells, never a stimulus that met no lever,
        button or plate."""
        table, _ = vendored()
        for case in self.cases:
            with self.subTest(case=case.id):
                verdict = self.pinned(case.id, case.circuit, case.steps, table)
                record = self.recorded(case)
                self.assertEqual((verdict.outcome, record.verdict),
                                 (case.outcome, case.outcome))
                self.assertGreaterEqual(record.copies, 1)
                if case.outcome == "pass":
                    self.assertEqual(record.held, record.copies,
                                     "a rig holds in every copy")
                    self.assertIsNone(verdict.failed)
                    continue
                self.assertEqual(record.held, 0, "a twin fails in every copy")
                self.assertRegex(verdict.failed, r"\Arig: ")
                self.assertNotRegex(verdict.failed,
                                    r"\Arig: the (use|press|drop|pulse)\b",
                                    "a twin fails by what it does, never by "
                                    "a missing block")

    def test_every_wake_changed_nothing_but_the_lit_lamp_twins(self):
        """Each case's wake -- one update to every cell, before anything is
        used -- changed no cell, every rig's and every twin's, so a twin
        fails by its stimulus and never by its rest; all but the lamp's
        twin, written lit with nothing powering it, whose wake changed that
        one lamp, which is how it fails."""
        for case in self.cases:
            with self.subTest(case=case.id):
                self.assertEqual(self.recorded(case).wake_changes,
                                 1 if case.id == "part_lamp_twin" else 0)

    def test_every_delay_step_measured_two_ticks_a_delay(self):
        """A repeater at delay k lights its lamp 2k game ticks after its
        lever is pulled. Each case recorded the measures its compiled
        scenario names and no other; every rig's delay step measured
        ``delay_1`` = 2 in each ``part_repeater_toward_{d}`` and 2k in each
        ``part_repeater_delay_{k}`` -- the ticks its step asked, and twice
        the ``delay`` of the repeater in its layout -- and a twin's lamp
        never lit, so its delay measured nothing."""
        measured = {}
        for case in self.cases:
            with self.subTest(case=case.id):
                record = self.recorded(case)
                compiled = sc.compile_rig_steps(case.steps)
                names = [step.measure for step in compiled.steps
                         if step.measure is not None]
                self.assertEqual(sorted(record.measures), sorted(names))
                if case.outcome == "fail":
                    self.assertEqual(dict(record.measures),
                                     dict.fromkeys(names))
                    continue
                asked = [step[-1] for step in case.steps if step[0] == "delay"]
                self.assertEqual([record.measures[f"delay_{index}"]
                                  for index in range(1, len(asked) + 1)],
                                 asked)
                if not asked:
                    continue
                delays = {int(state.properties["delay"])
                          for state in case.circuit.blocks.values()
                          if state.name == "minecraft:repeater"}
                self.assertEqual(len(delays), 1, "one repeater")
                self.assertEqual(record.measures["delay_1"], 2 * delays.pop())
                measured[case.id] = record.measures["delay_1"]
        expected = {f"part_repeater_toward_{side}": 2 for side in SIDES}
        expected.update({f"part_repeater_delay_{k}": 2 * k for k in (2, 3, 4)})
        self.assertEqual(measured, expected)

    def test_each_case_ran_two_launches_of_five_repeats(self):
        """How far each verdict reaches: every case ran in 2 launches of 5
        repeats, one copy an execution, but the dust and its twin -- the
        only cases holding dust, and so the only positional ones -- which
        placed a copy at each of the 256 interior hash classes and at 16
        seam residues in every execution: 540 executions and 5,960 copies
        in all. Every case is deterministic but those a dropped item lets
        be judged on their expectations alone (the plates)."""
        table, _ = vendored()
        executions = copies = 0
        for case in self.cases:
            with self.subTest(case=case.id):
                verdict = self.pinned(case.id, case.circuit, case.steps, table)
                record = self.recorded(case)
                wired = bool(case.circuit.wire_cells)
                self.assertEqual(verdict.positional, wired)
                self.assertEqual((verdict.launches, verdict.repeats), (2, 5))
                self.assertEqual(verdict.classes, proven.ALL_CLASSES)
                self.assertEqual(len(verdict.seams), 16 if wired else 0)
                each = 1
                if wired:
                    each = len(verdict.classes) + len(verdict.seams)
                self.assertEqual(record.copies,
                                 verdict.launches * verdict.repeats * each)
                if not any(step[0] == "drop" for step in case.steps):
                    self.assertTrue(record.deterministic)
                    self.assertTrue(verdict.deterministic)
                executions += verdict.launches * verdict.repeats
                copies += record.copies
        self.assertEqual((executions, copies), (540, 5960))

    def test_a_rig_with_its_lamp_moved_one_cell_has_no_verdict(self):
        """A verdict answers for the cells and the steps that ran, and no
        others. The lever rig on east with its lamp a cell further east is
        a layout the game never ran: neither the fixture nor the shipped
        table holds a verdict for it, and its pin fails naming the rig, its
        frame, its layout and the command that would run it. Its steps with
        one bound changed are a scenario the game never ran, and fail the
        same way. And a cell moved can land on another case: the plate rig
        with its lamp a cell lower is its twin, cell for cell, whose verdict
        -- a fail -- is never the rig's."""
        table, _ = vendored()
        rig = self.by_id["part_lever_on_east"]
        command = (f"python tools/probe_machines.py --version "
                   f"{proven.GAME_VERSION} --rule {rig.id}")
        self.assertEqual(self.pinned(rig.id, rig.circuit, rig.steps,
                                     table).outcome, "pass")

        moved = Circuit([Part.lamp((3, 0, 0)) if part.kind == "lamp" else part
                         for part in rig.circuit.parts], name=rig.id)
        kept = set(moved.blocks) & set(rig.circuit.blocks)
        self.assertEqual(set(moved.blocks) ^ set(rig.circuit.blocks),
                         {(2, 0, 0), (3, 0, 0)})
        self.assertEqual({cell: moved.blocks[cell] for cell in kept},
                         {cell: rig.circuit.blocks[cell] for cell in kept})
        pin = moved.layout_digest()
        self.assertNotIn(pin, table)
        self.assertEqual(sc.verdicts(pin), ())
        with self.assertRaises(self.failureException) as caught:
            self.pinned(rig.id, moved, rig.steps, table)
        for words in (rig.id, "facing south", pin[:12],
                      "no verdict pins this layout", command):
            self.assertIn(words, str(caught.exception))

        bound = list(rig.steps)
        self.assertEqual(bound[3], ("expect", (2, 0, 0), LIT, 2))
        bound[3] = ("expect", (2, 0, 0), LIT, 3)
        changed = sc.compile_rig_steps(tuple(bound)).digest()
        with self.assertRaises(self.failureException) as caught:
            self.pinned(rig.id, rig.circuit, tuple(bound), table)
        for words in (rig.id, "facing south", rig.circuit.layout_digest()[:12],
                      f"compile to {changed[:12]}...", command):
            self.assertIn(words, str(caught.exception))

        plate = self.by_id["part_plate_oak_pressure_plate"]
        twin = self.by_id["part_plate_oak_pressure_plate_twin"]
        lowered = Circuit([Part.lamp((0, -3, 0)) if part.kind == "lamp"
                           else part for part in plate.circuit.parts],
                          name=plate.id)
        self.assertEqual(lowered.layout_digest(), twin.circuit.layout_digest())
        self.assertEqual(sc.verdict_for(lowered.layout_digest(), *RIG_FRAME,
                                        verdicts=table).outcome, "fail")
        with self.assertRaises(self.failureException) as caught:
            self.pinned(plate.id, lowered, plate.steps, table)
        for words in (plate.id, f"is {twin.id}'s", f"--rule {plate.id}"):
            self.assertIn(words, str(caught.exception))


if __name__ == "__main__":
    unittest.main()
