"""The parts group 5 brings (L5), held with no game: ``Part.lectern``, a
lectern holding a book open at a page or none, facing the side its reader
stands on; ``Part.bulb``, a waxed copper bulb, lit or not; and
``Part.painting``, a painting one block square hung in a cell of its own,
writing no block, as a frame hangs. Each part and its refusals, its words,
what ``Part.block`` says of its block, the part read back off a state, an
occupant and a schematic, turned and mirrored, and written by
``Builder.machine`` into a scene, read back by ``Circuit.read`` and
verified.

A lectern's and a painting's empty block entity or entity is the game's
own, which ``tools/probe_contents.py`` vendored (run G1); every write and
read of a painting here asks for the vendored template first and fails
naming it if it is ever lost, rather than passing on a guess.

Where a test pins one of this library's own texts -- a refusal's words,
``describe()``, ``repr()`` -- its docstring says so.
"""

from __future__ import annotations

import contextlib
import copy
import os
import pickle
import sys
import unittest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft import contents_facts  # noqa: E402
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines import circuit as circuit_module  # noqa: E402
from heaton_voxel.craft.build.machines import parts  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import Circuit, Net, Port  # noqa: E402
from heaton_voxel.craft.build.machines.parts import PART_KINDS, Part  # noqa: E402
from heaton_voxel.craft.contents import (PAINTING_VARIANTS, Book,  # noqa: E402
                                         Contents, Occupant)
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from tests.machine_scene import MachineSceneCase  # noqa: E402

PAINTING = "minecraft:painting"
LECTERN = "minecraft:lectern"
NEWEST = 5141
STONE = "minecraft:stone"
AT = (0, 0, 0)
SIDES = ("north", "south", "east", "west")
#: The cell a painting in :data:`AT` hangs on, by its side.
BEHIND = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0),
          "west": (-1, 0, 0)}
#: The four waxed copper bulbs, and the four that are not waxed.
WAXED = ("minecraft:waxed_copper_bulb", "minecraft:waxed_exposed_copper_bulb",
         "minecraft:waxed_weathered_copper_bulb",
         "minecraft:waxed_oxidized_copper_bulb")
WEATHERING = tuple(name.replace("waxed_", "") for name in WAXED)
#: A book of 15 pages, every page reading distinct (fact 1), and the
#: lectern holding it open at page 7, which a comparator reads as 8.
BOOK = Book(15, title="Key")
OPEN = Contents.lectern(BOOK, page=7)
EMPTY = Contents.empty(LECTERN)


def stood_in():
    """The painting's template at :data:`NEWEST`, the game's own as the
    probe vendored it (run G1): a ``with`` that does nothing where it is
    there, and an ``AssertionError`` naming it where it is not, so a
    painting is never written or read here on a guess."""
    if contents_facts.entity_empty(PAINTING, NEWEST) is None:
        raise AssertionError(
            f"no vendored template for {PAINTING} at DataVersion {NEWEST}:"
            " rerun tools/probe_contents.py")
    return contextlib.nullcontext()


def gallery(on: str = "south", variant: str = "kebab",
            name: str = "gallery") -> Circuit:
    """A painting hung in :data:`AT` on a stone block, over a stone floor
    course three wide and three deep."""
    return Circuit(
        [Part.block((a, -1, o), STONE, casing=True)
         for a in range(-1, 2) for o in range(-1, 2)]
        + [Part.block(BEHIND[on], STONE),
           Part.painting(AT, variant=variant, on=on)],
        name=name)


def bench(*held, name: str = "bench") -> Circuit:
    """``held`` -- parts standing on a stone floor course at ``across`` -1
    to 4, ``out`` -1 to 1 -- beside a floor lever at (6, 0, 0) and the lamp
    at (7, 0, 0) it lights, declared as the net ``switch``: a circuit that
    holds a signal source must declare a net, or ``proof="static"`` finds
    what reaches what not judged."""
    return Circuit(
        [Part.block((a, -1, o), STONE, casing=True)
         for a in range(-1, 8) for o in range(-1, 2)]
        + list(held)
        + [Part.lever((6, 0, 0), on="down"), Part.lamp((7, 0, 0))],
        name=name,
        ports=[Port("lever", (6, 0, 0), "up", "hand", (6, -1, 1))],
        nets=[Net("switch", ((6, 0, 0),), ((7, 0, 0),))])


def read_by_comparator(contents, reader: str = "north",
                       name: str = "lectern") -> Circuit:
    """A lectern at :data:`AT` holding ``contents``, read through the stone
    at (1, 0, 0) by a comparator at (2, 0, 0) toward a lamp at (3, 0, 0),
    the comparator's output and the lamp's light stored as the lectern
    makes them: the path fact 3 says a reader of a lectern takes."""
    out = contents.signal() if contents.book is not None else 0
    return bench(Part.lectern(AT, contents=contents, reader=reader),
                 Part.block((1, 0, 0), STONE),
                 Part.comparator((2, 0, 0), toward="east", powered=out > 0,
                                 output=out),
                 Part.lamp((3, 0, 0), lit=out > 0), name=name)


class LecternPartTests(unittest.TestCase):
    """``Part.lectern``: a block part holding its contents, facing the
    side its reader stands on, ``has_book`` written from the contents and
    ``powered`` false."""

    def test_it_writes_its_state_from_its_reader_and_its_contents(self):
        for reader in SIDES:
            for held, has in ((OPEN, "true"), (EMPTY, "false")):
                with self.subTest(reader=reader, book=has):
                    part = Part.lectern(AT, contents=held, reader=reader)
                    self.assertEqual(part.kind, "lectern")
                    self.assertEqual(
                        dict(part.cells),
                        {AT: BlockState(LECTERN, {
                            "facing": reader, "has_book": has,
                            "powered": "false"}).canonical()})
                    self.assertEqual(part.contents, held)
                    self.assertIsNone(part.occupant)
                    self.assertEqual(dict(part.intent),
                                     {"contents": held, "reader": reader})

    def test_the_kinds_and_the_classes(self):
        start = PART_KINDS.index("lectern")
        self.assertEqual(PART_KINDS[start:start + 3],
                         ("lectern", "bulb", "painting"),
                         "appended after water, in the design's order")
        self.assertEqual(PART_KINDS[start - 1], "water")
        self.assertEqual(PART_KINDS[start + 3:],
                         ("note", "crop", "rail", "villager", "tnt",
                          "stream", "bubbles", "lava", "turf", "hive",
                          "sapling", "bed", "portal"),
                         "group 8's note, group 9's crop, group 10's rail "
                         "and villager, group 11's TNT, group 12's "
                         "stream and bubble column, group 14's lava "
                         "and turf, group 15's hive and sapling and "
                         "group 17's bed and portal, "
                         "appended after them")
        self.assertEqual(parts._CONTENTS_CLASSES["LecternBlock"], "lectern")
        self.assertEqual(parts._PART_CLASSES["CopperBulbBlock"], "bulb")
        self.assertNotIn("CopperBulbBlock", parts._READERS_PLANNED,
                         "a bulb's part has come")

    def test_part_block_names_it(self):
        """``Part.block``'s refusal, this library's words, pinned: a
        lectern keeps a block entity, which Part.lectern writes."""
        with self.assertRaises(NBTError) as caught:
            Part.block(AT, "minecraft:lectern[facing=east]")
        self.assertEqual(
            str(caught.exception),
            "Part.block takes a plain block -- casing, a carrier, a floor, "
            "glass -- and minecraft:lectern[facing=east] is not one: use "
            "Part.lectern")

    def test_refusals(self):
        """What a lectern part refuses, in words of this library's own,
        pinned: a raw facing, ``has_book=`` and ``powered=``, a reader up
        or down, an argument left out, contents that are no ``Contents``,
        and another kind's."""
        with self.assertRaises(TypeError) as caught:
            Part.lectern(AT, contents=OPEN, reader="north", facing="south")
        self.assertEqual(
            str(caught.exception),
            "Part.lectern takes contents=, what it holds, and reader=, the "
            "side its reader stands on, and no facing=: a lectern's facing "
            "is the side its reader stands on, which reader= names")
        for word in ("has_book", "powered"):
            with self.subTest(word=word):
                with self.assertRaises(TypeError) as caught:
                    Part.lectern(AT, contents=OPEN, reader="north",
                                 **{word: False})
                self.assertEqual(
                    str(caught.exception),
                    f"Part.lectern takes no {word}=: its has_book follows "
                    f"from contents=, and a lectern is written unpowered, "
                    f"since one stored powered with no tick scheduled stays "
                    f"powered")
        for reader in ("up", "down", 3):
            with self.subTest(reader=reader):
                with self.assertRaises(NBTError) as caught:
                    Part.lectern(AT, contents=OPEN, reader=reader)
                self.assertEqual(
                    str(caught.exception),
                    f"Part.lectern's reader is one of north, south, east, "
                    f"west -- the side its reader stands on -- not "
                    f"{reader!r}")
        with self.assertRaises(TypeError) as caught:
            Part.lectern(AT, reader="north")
        self.assertEqual(str(caught.exception),
                         "Part.lectern needs contents=, what it holds, "
                         "Contents.lectern(...) or Contents.empty("
                         "\"minecraft:lectern\")")
        with self.assertRaises(TypeError) as caught:
            Part.lectern(AT, contents=OPEN)
        self.assertEqual(str(caught.exception),
                         "Part.lectern needs reader=, the side its reader "
                         "stands on")
        for wrong in (BOOK, 7, None):
            with self.subTest(contents=wrong):
                with self.assertRaises(TypeError):
                    Part.lectern(AT, contents=wrong, reader="north")
        with self.assertRaises(NBTError) as caught:
            Part.lectern(AT, contents=Contents.empty("minecraft:hopper"),
                         reader="north")
        self.assertEqual(
            str(caught.exception),
            "Part.lectern holds a lectern's contents, Contents.lectern(...) "
            "or Contents.empty(\"minecraft:lectern\"), not empty (a hopper)")

    def test_words(self):
        """``repr`` and ``describe``, this library's own words, pinned."""
        part = Part.lectern((1, 2, 3), contents=OPEN, reader="east")
        self.assertEqual(
            repr(part),
            "Part.lectern((1, 2, 3), contents=Contents.lectern(Book(15, "
            "title='Key', author='Heaton Voxel'), page=7), reader='east')")
        self.assertEqual(
            part.describe(),
            "lectern at (1, 2, 3) read from its east, a written book of 15 "
            "pages titled 'Key' by 'Heaton Voxel', at page 7")
        self.assertEqual(
            Part.lectern(AT, contents=EMPTY, reader="west").describe(),
            "lectern at (0, 0, 0) read from its west, empty")

    def test_a_value(self):
        part = Part.lectern(AT, contents=OPEN, reader="north")
        self.assertEqual(part, Part.lectern(AT, contents=OPEN,
                                            reader="north"))
        self.assertNotEqual(part, Part.lectern(AT, contents=OPEN,
                                               reader="south"))
        self.assertNotEqual(part, Part.lectern(
            AT, contents=Contents.lectern(BOOK, page=6), reader="north"))
        self.assertNotEqual(part, Part.lectern(AT, contents=EMPTY,
                                               reader="north"))
        self.assertIs(copy.copy(part), part)
        self.assertIs(copy.deepcopy(part), part)
        self.assertEqual(pickle.loads(pickle.dumps(part)), part)
        self.assertEqual(hash(pickle.loads(pickle.dumps(part))), hash(part))

    def test_read_back_off_its_state_and_contents(self):
        for reader in SIDES:
            for held in (OPEN, EMPTY, Contents.lectern(Book.writable(3),
                                                       page=2)):
                part = Part.lectern(AT, contents=held, reader=reader)
                with self.subTest(reader=reader, held=held):
                    self.assertEqual(
                        parts._inferred(AT, part.cells[AT], held), part)

    def test_what_no_lectern_part_writes_is_refused_on_reading(self):
        """A powered lectern, one whose ``has_book`` disagrees with what it
        holds, and one read with no block entity are refused, never kept
        as found, in words of this library's own, pinned."""
        powered = "minecraft:lectern[facing=north,has_book=true,powered=true]"
        with self.assertRaises(NBTError) as caught:
            parts._inferred(AT, powered, OPEN)
        self.assertEqual(
            str(caught.exception),
            "(0, 0, 0) holds minecraft:lectern[facing=north,has_book=true,"
            "powered=true], which is no part: a powered lectern: a page turn "
            "powers one and schedules the tick that clears it, and one stored "
            "powered with no tick scheduled stays powered; a part writes one "
            "unpowered")
        with self.assertRaises(NBTError) as caught:
            parts._inferred(AT, "minecraft:lectern[facing=north,"
                            "has_book=true]", EMPTY)
        self.assertEqual(
            str(caught.exception),
            "(0, 0, 0) holds minecraft:lectern[facing=north,has_book=true,"
            "powered=false] with empty, which is no part: its state says "
            "has_book=true and its block entity holds no book, so a "
            "comparator reads it at 14, a book it does not hold")
        with self.assertRaises(NBTError) as caught:
            parts._inferred(AT, "minecraft:lectern[facing=north]", OPEN)
        self.assertIn("its state says has_book=false and its block entity "
                      "holds a book", str(caught.exception))
        with self.assertRaises(NBTError):
            parts._inferred(AT, "minecraft:lectern[facing=north]")

    def test_turned_and_mirrored_its_reader_turns_and_its_book_stays(self):
        c = read_by_comparator(OPEN)
        for heading in SIDES:
            for mirrored in (False, True):
                frame = Frame((10, 63, 10), heading, mirrored=mirrored)
                with self.subTest(heading=heading, mirrored=mirrored):
                    placed = c.turned(frame)
                    cell = frame.cell(0, 1, 0)
                    state = placed.world_cells()[cell]
                    self.assertEqual(state.properties["facing"],
                                     frame.heading("north"))
                    self.assertEqual(placed.world_block_entities()[cell],
                                     OPEN)
        flipped = c.mirrored()
        (part,) = [p for p in flipped.parts if p.kind == "lectern"]
        self.assertEqual(part.intent["reader"], "north")
        self.assertEqual(part.contents, OPEN)
        side = read_by_comparator(OPEN, reader="east").mirrored()
        (part,) = [p for p in side.parts if p.kind == "lectern"]
        self.assertEqual(part.intent["reader"], "west")

    def test_a_schematic_gives_the_part_back(self):
        for held in (OPEN, EMPTY):
            c = read_by_comparator(held)
            for given in (True, False):
                with self.subTest(held=held, intent=given):
                    back = Circuit.from_schematic(c.to_schematic(NEWEST),
                                                  intent=given)
                    self.assertIn(Part.lectern(AT, contents=held,
                                               reader="north"), back.parts)
                    self.assertEqual(back.layout_digest(), c.layout_digest())

    def test_it_is_counted_and_said_in_a_circuit(self):
        c = read_by_comparator(OPEN)
        self.assertIn("1 lectern", c.describe())
        self.assertEqual(c._said(AT), "lectern at (0, 0, 0)")


class BulbPartTests(unittest.TestCase):
    """``Part.bulb``: a waxed copper bulb, ``lit`` its rest value, written
    ``powered=false``."""

    def test_it_writes_each_waxed_bulb(self):
        for block in WAXED:
            for lit in (False, True):
                with self.subTest(block=block, lit=lit):
                    part = Part.bulb(AT, block, lit=lit)
                    self.assertEqual(part.kind, "bulb")
                    self.assertEqual(
                        dict(part.cells),
                        {AT: BlockState(block, {
                            "lit": "true" if lit else "false",
                            "powered": "false"}).canonical()})
                    self.assertIsNone(part.contents)
                    self.assertEqual(dict(part.intent),
                                     {"block": block, "lit": lit})
        self.assertEqual(Part.bulb(AT), Part.bulb(AT, WAXED[0], lit=False),
                         "the waxed copper bulb, unlit, when left out")

    def test_part_block_names_it(self):
        """``Part.block``'s refusals, this library's words, pinned: a waxed
        bulb is Part.bulb's, and one that is not waxed is named by its
        waxed form."""
        for block in WAXED:
            with self.subTest(block=block):
                with self.assertRaises(NBTError) as caught:
                    Part.block(AT, block)
                self.assertEqual(
                    str(caught.exception),
                    f"Part.block takes a plain block -- casing, a carrier, a "
                    f"floor, glass -- and {block} "
                    f"is not one: use Part.bulb")
        for block, waxed in zip(WEATHERING, WAXED):
            with self.subTest(block=block):
                with self.assertRaises(NBTError) as caught:
                    Part.block(AT, block)
                self.assertEqual(
                    str(caught.exception),
                    f"Part.block takes a plain block -- casing, a carrier, a "
                    f"floor, glass -- and {block} "
                    f"is not one: a copper bulb that is not waxed has its "
                    f"own class, WeatheringCopperBulbBlock, which is none "
                    f"the signal model judges, and each stage of it but the "
                    f"oxidized one turns into the next on a random tick: use "
                    f"Part.bulb with its waxed form, {waxed}")

    def test_refusals(self):
        """What a bulb part refuses, in words of this library's own,
        pinned: a bulb that is not waxed, naming its waxed form; a block
        that is no bulb; ``powered=`` and a raw facing; a block naming
        ``lit`` or ``powered``; a ``lit`` that is no flag."""
        for block, waxed in zip(WEATHERING, WAXED):
            with self.subTest(block=block):
                with self.assertRaises(NBTError) as caught:
                    Part.bulb(AT, block)
                said = str(caught.exception)
                self.assertTrue(said.startswith(
                    f"Part.bulb's block is a copper bulb whose own class is "
                    f"CopperBulbBlock, and {block} is not one: "), said)
                self.assertTrue(said.endswith(
                    f"use Part.bulb with its waxed form, {waxed}"), said)
        with self.assertRaises(NBTError) as caught:
            Part.bulb(AT, STONE)
        self.assertEqual(str(caught.exception),
                         "Part.bulb's block is a waxed copper bulb, and "
                         "minecraft:stone is not one")
        with self.assertRaises(TypeError) as caught:
            Part.bulb(AT, powered=True)
        self.assertEqual(str(caught.exception),
                         "Part.bulb takes no powered=: a copper bulb is "
                         "written unpowered, and the game sets powered from "
                         "the signal that reaches it")
        with self.assertRaises(TypeError) as caught:
            Part.bulb(AT, facing="north")
        self.assertEqual(str(caught.exception),
                         "Part.bulb takes the block, a waxed copper bulb, and "
                         "lit=, its rest value, and no facing=: a copper bulb "
                         "has no side to aim")
        for block in (f"{WAXED[0]}[lit=true]", f"{WAXED[0]}[powered=false]"):
            with self.subTest(block=block):
                with self.assertRaises(NBTError) as caught:
                    Part.bulb(AT, block)
                self.assertIn("which the part sets: lit= is its rest value, "
                              "and a bulb is written unpowered",
                              str(caught.exception))
        with self.assertRaises(NBTError):
            Part.bulb(AT, lit=1)

    def test_words(self):
        """``repr`` and ``describe``, this library's own words, pinned."""
        self.assertEqual(repr(Part.bulb((1, 2, 3))), "Part.bulb((1, 2, 3))")
        part = Part.bulb((1, 2, 3), WAXED[2], lit=True)
        self.assertEqual(repr(part), "Part.bulb((1, 2, 3), "
                         "'minecraft:waxed_weathered_copper_bulb', lit=True)")
        self.assertEqual(part.describe(),
                         "waxed_weathered_copper_bulb at (1, 2, 3), lit")
        self.assertEqual(Part.bulb(AT).describe(),
                         "waxed_copper_bulb at (0, 0, 0)")

    def test_a_value(self):
        part = Part.bulb(AT, WAXED[1], lit=True)
        self.assertNotEqual(part, Part.bulb(AT, WAXED[1]))
        self.assertNotEqual(part, Part.bulb(AT, WAXED[2], lit=True))
        self.assertIs(copy.deepcopy(part), part)
        self.assertEqual(pickle.loads(pickle.dumps(part)), part)
        self.assertEqual(pickle.loads(pickle.dumps(Part.bulb(AT))),
                         Part.bulb(AT))

    def test_read_back_off_its_state(self):
        for block in WAXED:
            for lit in (False, True):
                part = Part.bulb(AT, block, lit=lit)
                with self.subTest(block=block, lit=lit):
                    self.assertEqual(parts._inferred(AT, part.cells[AT]),
                                     part)

    def test_a_powered_bulb_and_one_not_waxed_are_kept_as_found(self):
        """Only an unpowered waxed bulb is read as the part; beside it a
        powered one, which the part never writes, and one not waxed, which
        no part writes, are kept as found."""
        self.assertEqual(parts._inferred(AT, WAXED[0]).kind, "bulb")
        for state in (f"{WAXED[0]}[powered=true]",
                      f"{WAXED[3]}[lit=true,powered=true]",
                      WEATHERING[0], f"{WEATHERING[3]}[lit=true]"):
            with self.subTest(state=state):
                part = parts._inferred(AT, state)
                self.assertEqual(part.kind, "found")

    def test_turned_and_mirrored_it_is_the_same_bulb(self):
        c = bench(Part.bulb(AT, WAXED[1], lit=True), name="bulb")
        self.assertIn(Part.bulb(AT, WAXED[1], lit=True), c.mirrored().parts)
        frame = Frame((10, 63, 10), "west", mirrored=True)
        self.assertEqual(c.turned(frame).world_cells()[frame.cell(0, 1, 0)],
                         Part.bulb(AT, WAXED[1], lit=True).cells[AT])
        self.assertIn("1 copper bulb", c.describe())
        self.assertEqual(c._said(AT),
                         "waxed_exposed_copper_bulb at (0, 0, 0)")

    def test_a_schematic_gives_the_part_back(self):
        c = bench(Part.bulb(AT, WAXED[3], lit=True), name="bulb")
        for given in (True, False):
            with self.subTest(intent=given):
                back = Circuit.from_schematic(c.to_schematic(NEWEST),
                                              intent=given)
                self.assertIn(Part.bulb(AT, WAXED[3], lit=True), back.parts)


class PaintingPartTests(unittest.TestCase):
    """``Part.painting``: an entity part, its intent the variant's whole id
    and the side it hangs on."""

    def test_it_writes_no_block_and_hangs_its_painting(self):
        for on in SIDES:
            with self.subTest(on=on):
                part = Part.painting(AT, variant="kebab", on=on)
                self.assertEqual(part.kind, "painting")
                self.assertEqual(dict(part.cells), {})
                self.assertEqual(part.at, AT)
                self.assertIsNone(part.contents)
                self.assertFalse(part.casing)
                self.assertEqual(dict(part.intent),
                                 {"variant": "minecraft:kebab", "on": on})
                self.assertEqual(part.occupant,
                                 Occupant.painting("kebab", on=on))
                self.assertEqual(part.occupant.on, on)

    def test_every_variant_one_block_square_is_a_part(self):
        for variant in PAINTING_VARIANTS:
            with self.subTest(variant=variant):
                bare = variant.partition(":")[2]
                self.assertEqual(Part.painting(AT, variant=bare, on="north"),
                                 Part.painting(AT, variant=variant,
                                               on="north"),
                                 "a bare name and its id are one part")

    def test_the_kinds_are_appended(self):
        self.assertIn("painting", PART_KINDS)
        self.assertEqual(PART_KINDS[:PART_KINDS.index("water") + 1],
                         ("block", "dust", "repeater", "torch", "lever",
                          "button", "plate", "lamp", "found", "hopper",
                          "dropper", "dispenser", "chest", "barrel",
                          "furnace", "comparator", "frame", "cart",
                          "piston", "slime", "honey", "observer",
                          "detector", "trapdoor", "water"),
                         "no kind before them moved")

    def test_refusals(self):
        """What a painting part refuses, in words of this library's own,
        pinned where they are the part's: a floor or a ceiling, a variant
        or a side left out, a raw facing, and what the contents value
        refuses -- a variant that is no id, one more than a block square --
        in that value's own words."""
        for on in ("up", "down", "sideways", 3):
            with self.subTest(on=on):
                with self.assertRaises(NBTError) as caught:
                    Part.painting(AT, variant="kebab", on=on)
                self.assertEqual(
                    str(caught.exception),
                    f"a painting hangs on the block beside it, never on a "
                    f"floor or a ceiling, so on= is north, south, east or "
                    f"west, not {on!r}")
        with self.assertRaises(TypeError) as caught:
            Part.painting(AT, on="north")
        self.assertEqual(str(caught.exception),
                         "Part.painting needs variant=, what it shows, one "
                         "of the paintings one block square")
        with self.assertRaises(TypeError) as caught:
            Part.painting(AT, variant="kebab")
        self.assertEqual(str(caught.exception),
                         "Part.painting needs on=, the block it hangs on")
        with self.assertRaises(TypeError) as caught:
            Part.painting(AT, variant="kebab", on="north", facing="south")
        self.assertEqual(
            str(caught.exception),
            "Part.painting takes variant=, what it shows, and on=, the block "
            "it hangs on, and no facing=: a painting faces away from the "
            "block it hangs on, which a facing given by hand gets backwards")
        with self.assertRaises(TypeError) as caught:
            Part.painting(AT, variant="kebab", on="north", glow=True)
        self.assertEqual(
            str(caught.exception),
            "Part.painting takes variant=, what it shows, and on=, the block "
            "it hangs on, and no glow=: Part.painting's arguments are "
            "variant= and on=")
        with self.assertRaises(TypeError):
            Part.painting(AT, variant=7, on="north")
        for variant in ("minecraft:pool", "nothing"):
            with self.subTest(variant=variant):
                with self.assertRaises(NBTError) as caught:
                    Part.painting(AT, variant=variant, on="north")
                self.assertIn("a painting here is one block square",
                              str(caught.exception))
        with self.assertRaises(NBTError):
            Part.painting((0, 0), variant="kebab", on="north")

    def test_words(self):
        """``repr`` and ``describe``, this library's own words, pinned."""
        part = Part.painting((1, 2, 3), variant="aztec", on="east")
        self.assertEqual(repr(part), "Part.painting((1, 2, 3), "
                         "variant='minecraft:aztec', on='east')")
        self.assertEqual(part.describe(),
                         "painting of aztec at (1, 2, 3) on the block to its "
                         "east")

    def test_a_value(self):
        part = Part.painting(AT, variant="plant", on="west")
        self.assertEqual(part, Part.painting(AT, variant="minecraft:plant",
                                             on="west"))
        self.assertNotEqual(part, Part.painting(AT, variant="plant",
                                                on="east"))
        self.assertNotEqual(part, Part.painting(AT, variant="bomb",
                                                on="west"))
        self.assertIs(copy.copy(part), part)
        self.assertIs(copy.deepcopy(part), part)
        self.assertEqual(pickle.loads(pickle.dumps(part)), part)
        self.assertEqual(hash(pickle.loads(pickle.dumps(part))), hash(part))

    def test_an_occupant_read_back_is_its_part(self):
        for on in SIDES:
            occupant = Occupant.painting("wasteland", on=on)
            with self.subTest(on=on):
                self.assertEqual(
                    parts._entity_part(AT, occupant),
                    Part.painting(AT, variant="wasteland", on=on))


class PaintingCircuitTests(unittest.TestCase):
    """A circuit holds a painting as it holds a frame: on a block of its
    own that bears it, with nothing of its own rising into its cell. The
    refusals' words are this library's own, pinned."""

    def test_it_hangs_on_the_circuits_stone(self):
        for on in SIDES:
            with self.subTest(on=on):
                c = gallery(on)
                self.assertEqual(dict(c.occupants),
                                 {AT: Occupant.painting("kebab", on=on)})
                self.assertIn("1 painting", c.describe())

    def test_with_nothing_of_the_circuit_behind_it_it_is_refused(self):
        with self.assertRaises(NBTError) as caught:
            Circuit([Part.block((0, -1, 0), STONE),
                     Part.painting(AT, variant="kebab", on="south")],
                    name="x")
        self.assertEqual(str(caught.exception),
                         "circuit 'x' hangs a painting at (0, 0, 0) on "
                         "(0, 0, 1), which holds nothing of the circuit: what "
                         "a painting hangs on is the circuit's own")

    def test_on_a_block_that_does_not_bear_it_it_is_refused(self):
        with self.assertRaises(NBTError) as caught:
            Circuit([Part.block((0, -1, 1), STONE),
                     Part.lamp((0, -1, 0)),
                     Part.torch((0, 0, 1), on="down"),
                     Part.painting(AT, variant="kebab", on="south")],
                    name="x")
        self.assertEqual(
            str(caught.exception),
            "circuit 'x' hangs a painting at (0, 0, 0) on (0, 0, 1), which "
            "holds minecraft:redstone_torch[lit=true]: a painting hangs on a "
            "solid block, or on the side of a repeater or a comparator")

    def test_it_hangs_on_the_side_of_a_repeater_or_a_comparator(self):
        """``HangingEntity.survives`` takes a ``DiodeBlock`` in the support
        box as it takes a solid block (javap 26.3), whichever way the diode
        faces; dust standing there, neither, is refused."""
        diodes = {
            "repeater toward north": Part.repeater((1, 0, 0), toward="north"),
            "repeater toward east": Part.repeater((1, 0, 0), toward="east"),
            "comparator toward south": Part.comparator((1, 0, 0),
                                                       toward="south"),
        }
        for said, diode in diodes.items():
            with self.subTest(diode=said):
                c = Circuit([Part.block((0, -1, 0), STONE),
                             Part.block((1, -1, 0), STONE), diode,
                             Part.painting(AT, variant="kebab", on="east")],
                            name="x")
                self.assertEqual(dict(c.occupants),
                                 {AT: Occupant.painting("kebab", on="east")})
        with self.assertRaises(NBTError) as caught:
            Circuit([Part.block((0, -1, 0), STONE),
                     Part.block((1, -1, 0), STONE), Part.dust((1, 0, 0)),
                     Part.painting(AT, variant="kebab", on="east")],
                    name="x")
        self.assertIn("a painting hangs on a solid block, or on the side of "
                      "a repeater or a comparator", str(caught.exception))

    def test_no_entity_planned_is_one_a_part_already_writes(self):
        """The painting left the planned entities when its part came, and
        the villager when its came (group 10): no entity kind a part
        writes is still promised to a later phase, whether the table
        stands empty or is gone."""
        planned = getattr(circuit_module, "_ENTITIES_PLANNED", {})
        for kind in circuit_module.ENTITY_KINDS:
            space, _, path = kind.partition(":")
            with self.subTest(kind=kind):
                self.assertFalse(space == circuit_module._GAME_SPACE
                                 and path in planned)

    def test_a_fence_rising_into_its_cell_meets_it(self):
        with self.assertRaises(NBTError) as caught:
            Circuit([Part.block((0, -1, 0), "minecraft:oak_fence"),
                     Part.block((0, -1, 1), STONE),
                     Part.block((0, 0, 1), STONE),
                     Part.painting(AT, variant="kebab", on="south")],
                    name="x")
        self.assertEqual(
            str(caught.exception),
            "circuit 'x' hangs a painting at (0, 0, 0) over (0, -1, 0), "
            "which holds minecraft:oak_fence[east=false,north=false,"
            "south=true,waterlogged=false,west=false]: its collision rises "
            "half a block into the painting's cell and meets the painting, "
            "and the game drops a painting that a block's collision meets")

    def test_a_frames_words_are_as_they_were_beside_the_paintings(self):
        """The refusal a frame and a painting share keeps a frame's words
        as they stood, and says a painting's in its own."""
        said = {}
        for kind, part in (("frame", Part.frame(AT, on="south")),
                           ("painting", Part.painting(AT, variant="kebab",
                                                      on="south"))):
            with self.assertRaises(NBTError) as caught:
                Circuit([Part.block((0, -1, 0), STONE), part], name="x")
            said[kind] = str(caught.exception)
        self.assertEqual(said, {
            kind: f"circuit 'x' hangs a {kind} at (0, 0, 0) on (0, 0, 1), "
                  f"which holds nothing of the circuit: what a {kind} hangs "
                  f"on is the circuit's own"
            for kind in ("frame", "painting")})

    def test_turned_and_mirrored_it_hangs_on_the_side_its_block_went(self):
        c = gallery("south")
        for heading in SIDES:
            for mirrored in (False, True):
                frame = Frame((10, 63, 10), heading, mirrored=mirrored)
                with self.subTest(heading=heading, mirrored=mirrored):
                    placed = c.turned(frame)
                    ((cell, held),) = placed.world_entities().items()
                    self.assertEqual(cell, frame.cell(0, 1, 0))
                    self.assertEqual(held, Occupant.painting(
                        "kebab", on=frame.heading("south")))
                    behind = frame.cell(*BEHIND["south"])
                    behind = (behind[0], behind[1] + 1, behind[2])
                    self.assertEqual(
                        tuple(b - h for b, h in zip(behind, cell)),
                        circuit_module._STEP[held.on])
        flipped = c.mirrored()
        (part,) = [p for p in flipped.parts if p.kind == "painting"]
        self.assertEqual(part.intent["variant"], "minecraft:kebab")

    def test_a_schematic_gives_the_part_back(self):
        c = gallery("west", "bomb")
        with stood_in():
            for given in (True, False):
                with self.subTest(intent=given):
                    back = Circuit.from_schematic(c.to_schematic(NEWEST),
                                                  intent=given)
                    self.assertEqual(dict(back.occupants), dict(c.occupants))
                    self.assertIn(Part.painting(AT, variant="bomb",
                                                on="west"), back.parts)


class WriterTests(MachineSceneCase):
    """Each part written by ``Builder.machine`` into a scene, read back by
    ``Circuit.read`` as the part it is, and verified."""

    def write(self, circuit: Circuit, at=(20, 63, 20), **given):
        """``circuit`` placed at ``at`` and written into a fresh 26.4 scene
        at ``proof="static"``: ``(save, placed, result, read)``, ``read``
        the circuit ``Circuit.read`` finds in its box."""
        _, save = self.scene()
        placed = circuit.at(*at)
        result = Builder(save).machine(placed, proof="static", **given)
        low, high = placed.box(volume=False)
        return save, placed, result, Circuit.read(save, low, high)

    def test_a_lectern_written_read_back_and_verified(self):
        """A lectern with its book, read through stone by a comparator whose
        stored output is the book's reading at its page -- which the rest
        check holds to the book the lectern holds -- and a lectern with no
        book, each facing each way."""
        for held in (OPEN, EMPTY):
            for reader in SIDES:
                with self.subTest(held=held, reader=reader):
                    save, placed, result, read = self.write(
                        read_by_comparator(held, reader), walk=False)
                    self.assertEqual(result.block_entities, 2)
                    self.assertEqual(placed.verify(save, at_rest=True), [])
                    cell = (20, 64, 20)
                    self.assertEqual(read.world_cells()[cell],
                                     placed.world_cells()[cell])
                    self.assertEqual(read.world_block_entities()[cell], held)
                    (part,) = [p for p in read.parts if p.kind == "lectern"]
                    self.assertEqual(part.contents, held)
                    self.assertEqual(part.intent["reader"], reader)
                    self.assertEqual(read.layout_digest(),
                                     placed.layout_digest())
                    self.assertEqual(read.verify(save, at_rest=True), [])

    def test_the_book_it_holds_is_what_verify_holds_it_to(self):
        """A lectern written open at page 7 is not the rule of the same
        lectern open at page 6, and ``verify`` says so of the cell; nor is
        a comparator storing the reading of another page at rest."""
        save, placed, _, _ = self.write(
            bench(Part.lectern(AT, contents=OPEN, reader="north")),
            walk=False)
        other = bench(Part.lectern(AT, contents=Contents.lectern(BOOK, page=6),
                                   reader="north")).at(20, 63, 20)
        said = other.verify(save, at_rest=True)
        self.assertTrue(said, "the book's page is held")
        self.assertTrue(any("(20, 64, 20)" in each for each in said), said)
        wrong = bench(Part.lectern(AT, contents=OPEN, reader="north"),
                      Part.block((1, 0, 0), STONE),
                      Part.comparator((2, 0, 0), toward="east",
                                      powered=True, output=7),
                      Part.lamp((3, 0, 0), lit=True))
        _, save = self.scene()
        with self.assertRaises(Refused) as caught:
            Builder(save).machine(wrong.at(20, 63, 20), proof="static",
                                  walk=False)
        self.assertIn("would set its output to 8 (it stores 7)",
                      str(caught.exception))

    def test_a_bulb_written_read_back_and_verified(self):
        """Each waxed bulb, lit and read by a comparator storing 15, and
        unlit, written, read back with its light and verified."""
        for block in WAXED:
            for lit in (False, True):
                with self.subTest(block=block, lit=lit):
                    held = [Part.bulb(AT, block, lit=lit),
                            Part.comparator((1, 0, 0), toward="east",
                                            powered=lit,
                                            output=15 if lit else 0),
                            Part.lamp((2, 0, 0), lit=lit)]
                    save, placed, _, read = self.write(bench(*held),
                                                       walk=False)
                    self.assertEqual(placed.verify(save, at_rest=True), [])
                    (part,) = [p for p in read.parts if p.kind == "bulb"]
                    self.assertEqual(part, Part.bulb((1, 1, 1), block,
                                                     lit=lit))
                    self.assertEqual(read.layout_digest(),
                                     placed.layout_digest())
                    self.assertEqual(read.verify(save, at_rest=True), [])

    def test_a_painting_written_read_back_and_verified(self):
        for on in SIDES:
            with self.subTest(on=on), stood_in():
                save, placed, result, read = self.write(gallery(on))
                self.assertEqual(result.entities, 1)
                self.assertEqual(placed.verify(save, at_rest=True), [])
                hung = Occupant.painting("kebab", on=on)
                self.assertEqual(dict(read.world_entities()),
                                 {(20, 64, 20): hung})
                (part,) = [p for p in read.parts if p.kind == "painting"]
                self.assertEqual(part.occupant, hung)
                self.assertEqual(read.verify(save, at_rest=True), [])

    def test_the_three_together(self):
        """A lectern, a bulb and a painting in one machine, written, read
        back as the three parts they are and verified, turned a quarter
        and mirrored."""
        c = bench(Part.lectern(AT, contents=OPEN, reader="south"),
                  Part.bulb((2, 0, 0), WAXED[2], lit=True),
                  Part.block((4, 0, 1), STONE),
                  Part.painting((4, 0, 0), variant="plant", on="south"),
                  name="three")
        frame = Frame((20, 63, 20), "east", mirrored=True)
        with stood_in():
            _, save = self.scene()
            placed = c.turned(frame)
            Builder(save).machine(placed, proof="static", walk=False)
            self.assertEqual(placed.verify(save, at_rest=True), [])
            low, high = placed.box(volume=False)
            read = Circuit.read(save, low, high)
            kinds = sorted(p.kind for p in read.parts
                           if p.kind in ("lectern", "bulb", "painting"))
            self.assertEqual(kinds, ["bulb", "lectern", "painting"])
            (lectern,) = [p for p in read.parts if p.kind == "lectern"]
            self.assertEqual(lectern.contents, OPEN)
            self.assertEqual(lectern.intent["reader"],
                             frame.heading("south"))
            self.assertEqual(read.verify(save, at_rest=True), [])


if __name__ == "__main__":
    unittest.main()
