"""Group 10's segment S4: ``Part.rail``, a cart on it, ``Part.villager`` in
its stall, and the claims each makes.

A rail (``Part.rail(at, joins, kind="plain", powered=False)``) is a plain
or a powered rail lying flat and dry, named by the two sides of its cell
it joins -- never a shape word -- each join and its state written out
here; an activator and a detector rail are refused as no rule's yet, a
waterlogged rail by every way in (``waterlogged=`` and a read of one), a
slope and a powered corner by name, and the plain and powered rails sent
to it from ``Part.block``. A minecart standing in a rail part's cell is
the one entity a circuit stands in a cell holding a block of its own, and
it is rendered 0.0625 up there, as the game places one on a rail; beside
a rail it is rendered as before. A villager (``Part.villager(at,
type="plains")``) stands in its cell, two cells tall, on a block of the
circuit's own whose top is full.

What a cart runs on and where a villager stands are derived from the
parts and never declared: a circuit's ``tracks`` -- each the run of rails
joined through its cart's cell, its cart at one of the run's dead ends --
and its ``stalls``. Each claims the cell over it as ``access``: over every
rail of a track, for a rider's head, and over each villager. A missing
claim, a claim kept for something else and a block in a claimed cell are
refused naming the cell; so are a ring with no stop, two carts on one
run and a cart mid-track. Nothing of a track or a stall is written into a
schematic, so one read back derives them again, and every schematic
written before keeps its bytes (``tests/test_circuit.py``'s
``SCHEMATIC_BYTES``, run again here over the samples). Nothing here
starts the game: the rail meets it in ``CartStation`` and the villager in
``TradingHall`` (``SLICE_MET``).
"""

from __future__ import annotations

import copy
import gzip
import hashlib
import os
import pickle
import shutil
import sys
import tempfile
import unittest
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)
sys.path.insert(0, os.path.join(_ROOT, "examples"))

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft.block_facts import FACES, facts  # noqa: E402
from heaton_voxel.craft.block_registry import properties_of  # noqa: E402
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines import circuit as circuit_module  # noqa: E402
from heaton_voxel.craft.build.machines import parts  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    Circuit,
    Tiles,
    Track,
)
from heaton_voxel.craft.build.machines.parts import (  # noqa: E402
    _entity_part,
    _inferred,
    Part,
    PART_KINDS,
)
from heaton_voxel.craft.contents import Occupant  # noqa: E402
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from tests.machine_scene import MachineSceneCase  # noqa: E402

AT = (0, 1, 0)
STONE = "minecraft:smooth_stone"
RAIL = "minecraft:rail"
POWERED = "minecraft:powered_rail"

#: Every flat shape of a plain rail, written out, each with the two sides
#: it joins in the order its name gives them.
PLAIN_SHAPES = {"north_south": ("north", "south"),
                "east_west": ("east", "west"),
                "south_east": ("south", "east"),
                "south_west": ("south", "west"),
                "north_west": ("north", "west"),
                "north_east": ("north", "east")}

#: A powered rail's flat shapes: straight only.
POWERED_SHAPES = {"north_south": ("north", "south"),
                  "east_west": ("east", "west")}

#: The eight frames a circuit is placed by.
FRAMES = tuple(Frame((20, 70, -4), facing, mirrored=mirrored)
               for mirrored in (False, True)
               for facing in ("south", "west", "north", "east"))

DRY = ("a waterlogged rail's updates schedule the water, which nothing here "
       "follows, so no part writes one")
LATER = ("no rule here builds an activator or a detector rail yet, and "
         "Part.rail lays a plain or a powered rail")


def stone(cell) -> Part:
    return Part.block(cell, STONE)


def line(n: int = 4, *, cart: int | None = 0, kind: str = "plain"):
    """A straight east-west track of ``n`` rails on smooth stone, a plain
    minecart at ``x = cart`` (none for None), and the cells over the rails
    claimed as ``access``: its parts and its volume."""
    made = []
    volume = {}
    for x in range(n):
        made += [stone((x, -1, 0)), Part.rail((x, 0, 0), ("east", "west"),
                                              kind=kind)]
        volume[(x, 1, 0)] = "access"
    if cart is not None:
        made.append(Part.cart((cart, 0, 0), kind="plain"))
    return made, volume


def corner():
    """Three rails turning a corner -- east from (1, 0, 0) to the corner at
    (0, 0, 0), then south to (0, 0, 1) -- the cart at the east end."""
    made = [stone((0, -1, 0)), Part.rail((0, 0, 0), ("east", "south")),
            stone((1, -1, 0)), Part.rail((1, 0, 0), ("west", "east")),
            stone((0, -1, 1)), Part.rail((0, 0, 1), ("north", "south")),
            Part.cart((1, 0, 0), kind="chest")]
    volume = {(0, 1, 0): "access", (1, 1, 0): "access",
              (0, 1, 1): "access"}
    return made, volume


def ring(cart: bool = True):
    """Four corner rails joined round a square, every one joined to two
    others: a ring, which has no stop."""
    joins = {(0, 0): ("east", "south"), (1, 0): ("west", "south"),
             (0, 1): ("north", "east"), (1, 1): ("north", "west")}
    made = []
    volume = {}
    for (x, z), sides in joins.items():
        made += [stone((x, -1, z)), Part.rail((x, 0, z), sides)]
        volume[(x, 1, z)] = "access"
    if cart:
        made.append(Part.cart((0, 0, 0), kind="plain"))
    return made, volume


def stall(kind: str = "plains"):
    """One villager on smooth stone, the cell over it claimed."""
    return ([stone((0, -1, 0)), Part.villager((0, 0, 0), type=kind)],
            {(0, 1, 0): "access"})


def station() -> Circuit:
    """A track of three rails ending in a corner and a villager beside it:
    every thing this segment adds, in one circuit."""
    made, volume = corner()
    made += [stone((2, -1, 1)), Part.villager((2, 0, 1), type="desert")]
    volume[(2, 1, 1)] = "access"
    return Circuit(made, name="station", volume=volume)


class RailPartTests(unittest.TestCase):
    """``Part.rail``: each join written out, its state complete and
    canonical, its intent the two sides in its shape's order, and every
    refusal in its words."""

    def refused(self, error, call, words):
        with self.assertRaises(error) as caught:
            call()
        self.assertEqual(str(caught.exception), words)

    def test_each_join_writes_its_shape(self):
        for shape, joins in PLAIN_SHAPES.items():
            state = f"{RAIL}[shape={shape},waterlogged=false]"
            for given in (joins, joins[::-1], list(joins)):
                with self.subTest(shape=shape, given=given):
                    part = Part.rail(AT, given)
                    self.assertEqual(part.kind, "rail")
                    self.assertEqual(dict(part.cells),
                                     {AT: BlockState.parse(state)})
                    self.assertEqual(str(part.cells[AT]), state)
                    self.assertIs(part.cells[AT].canonical(),
                                  part.cells[AT])
                    self.assertEqual(dict(part.intent),
                                     {"joins": joins, "kind": "plain",
                                      "powered": False})
                    self.assertIsNone(part.occupant)
                    self.assertIsNone(part.contents)
                    self.assertFalse(part.casing)
        for shape, joins in POWERED_SHAPES.items():
            for powered in (False, True):
                flag = "true" if powered else "false"
                state = (f"{POWERED}[powered={flag},shape={shape},"
                         f"waterlogged=false]")
                with self.subTest(shape=shape, powered=powered):
                    part = Part.rail(AT, joins[::-1], kind="powered",
                                     powered=powered)
                    self.assertEqual(str(part.cells[AT]), state)
                    self.assertIs(part.cells[AT].canonical(),
                                  part.cells[AT])
                    self.assertEqual(dict(part.intent),
                                     {"joins": joins, "kind": "powered",
                                      "powered": powered})

    def test_every_flat_dry_shape_is_one_part_writes(self):
        """The shapes the registry gives each rail, less the slopes, are
        exactly the shapes written out here."""
        for block, shapes in ((RAIL, PLAIN_SHAPES),
                              (POWERED, POWERED_SHAPES)):
            flat = {shape for shape in properties_of(block)["shape"]
                    if not shape.startswith("ascending")}
            self.assertEqual(flat, set(shapes), block)

    def test_equal_by_its_joins_whatever_order_they_are_given_in(self):
        self.assertEqual(Part.rail(AT, ("west", "east")),
                         Part.rail(AT, ("east", "west")))
        self.assertEqual(Part.rail(AT, ("east", "west")),
                         Part.rail(AT, ("east", "west"), kind="plain",
                                   powered=False))
        self.assertNotEqual(Part.rail(AT, ("east", "west")),
                            Part.rail(AT, ("east", "west"), kind="powered"))
        self.assertNotEqual(Part.rail(AT, ("east", "west"), kind="powered"),
                            Part.rail(AT, ("east", "west"), kind="powered",
                                      powered=True))

    def test_repr_describe_copy_and_pickle(self):
        part = Part.rail((1, 0, 0), ("west", "east"))
        self.assertEqual(repr(part), "Part.rail((1, 0, 0), ('east', 'west'))")
        self.assertEqual(part.describe(),
                         "rail at (1, 0, 0) joining east and west")
        hot = Part.rail((3, 0, 1), ("north", "south"), kind="powered",
                        powered=True)
        self.assertEqual(repr(hot), "Part.rail((3, 0, 1), ('north', "
                         "'south'), kind='powered', powered=True)")
        self.assertEqual(hot.describe(), "powered rail at (3, 0, 1) joining "
                         "north and south, powered")
        for made in (part, hot, Part.rail(AT, ("south", "west"))):
            self.assertIs(copy.copy(made), made)
            self.assertIs(copy.deepcopy(made), made)
            self.assertEqual(pickle.loads(pickle.dumps(made)), made)

    def test_each_refusal(self):
        self.refused(NBTError, lambda: Part.rail(AT, "east_west"),
                     "Part.rail's joins are the two sides it joins, as "
                     "(\"east\", \"west\"), never a shape word: not "
                     "'east_west'")
        for joins in (("east",), ("east", "west", "north"),
                      ("up", "east"), ("east", "ascending")):
            with self.subTest(joins=joins):
                with self.assertRaises(NBTError) as caught:
                    Part.rail(AT, joins)
                self.assertTrue(str(caught.exception).startswith(
                    "Part.rail's joins are two of north, south, east, west "
                    "-- the sides of its cell it joins, flat, since a "
                    "slope's footing is unmodeled -- not "),
                    str(caught.exception))
        with self.assertRaises(NBTError) as caught:
            Part.rail(AT, ("east", "east"))
        self.assertIn("Part.rail's joins are two different sides",
                      str(caught.exception))
        self.assertIn("names east twice", str(caught.exception))
        for kind in ("activator", "detector"):
            self.refused(NBTError,
                         lambda: Part.rail(AT, ("east", "west"), kind=kind),
                         f"Part.rail's kind is plain or powered, not "
                         f"{kind!r}: {LATER}")
        with self.assertRaises(NBTError) as caught:
            Part.rail(AT, ("east", "west"), kind="golden")
        self.assertIn("Part.rail's kind is plain or powered, not 'golden'",
                      str(caught.exception))
        self.refused(NBTError,
                     lambda: Part.rail(AT, ("east", "west"), powered=True),
                     "a plain rail is never powered: powered= is a powered "
                     "rail's rest value")
        with self.assertRaises(NBTError) as caught:
            Part.rail(AT, ("north", "east"), kind="powered")
        self.assertIn("only a plain rail turns one", str(caught.exception))
        self.refused(TypeError,
                     lambda: Part.rail(AT, ("east", "west"),
                                       waterlogged=True),
                     f"Part.rail writes a rail dry, waterlogged=false, and "
                     f"takes no waterlogged=: {DRY}")
        self.refused(TypeError,
                     lambda: Part.rail(AT, ("east", "west"),
                                       waterlogged=False),
                     f"Part.rail writes a rail dry, waterlogged=false, and "
                     f"takes no waterlogged=: {DRY}")
        for raw in ("shape", "facing"):
            with self.subTest(raw=raw):
                with self.assertRaises(TypeError) as caught:
                    Part.rail(AT, ("east", "west"), **{raw: "east_west"})
                self.assertIn(f"no {raw}=", str(caught.exception))
        with self.assertRaises(TypeError):
            Part.rail(AT)

    def test_part_block_sends_a_rail_to_it(self):
        for state in (RAIL, POWERED, f"{RAIL}[shape=south_west]",
                      f"{POWERED}[powered=true,shape=east_west]"):
            with self.subTest(state=state):
                with self.assertRaises(NBTError) as caught:
                    Part.block(AT, state)
                self.assertTrue(str(caught.exception).endswith(
                    "is not one: use Part.rail"), str(caught.exception))
        for state in ("minecraft:activator_rail", "minecraft:detector_rail"):
            with self.subTest(state=state):
                with self.assertRaises(NBTError) as caught:
                    Part.block(AT, state)
                self.assertTrue(str(caught.exception).endswith(
                    "a block that reads a signal is a part with a rest "
                    f"rule; none for it yet: {LATER}"),
                    str(caught.exception))

    def test_the_planned_row_is_gone(self):
        self.assertNotIn("BaseRailBlock", parts._READERS_PLANNED,
                         "the rails' part has come")
        self.assertEqual(dict(circuit_module._ENTITIES_PLANNED), {},
                         "the villager's part has come")
        self.assertEqual(PART_KINDS[-11:-9], ("rail", "villager"))
        self.assertEqual(PART_KINDS[-9], "tnt", "group 11's, after them")
        self.assertEqual(PART_KINDS[-8:-6], ("stream", "bubbles"),
                         "group 12's, after that")
        self.assertEqual(PART_KINDS[-6:-4], ("lava", "turf"),
                         "group 14's, after those")
        self.assertEqual(PART_KINDS[-4:-2], ("hive", "sapling"),
                         "group 15's, after those")
        self.assertEqual(PART_KINDS[-2:], ("bed", "portal"),
                         "group 17's, after those")

    def test_a_rail_reads_back_as_its_part(self):
        for block, shapes in ((RAIL, PLAIN_SHAPES),
                              (POWERED, POWERED_SHAPES)):
            for shape, joins in shapes.items():
                for powered in ((False,) if block == RAIL
                                else (False, True)):
                    flag = "true" if powered else "false"
                    state = (f"{block}[shape={shape}]" if block == RAIL
                             else f"{block}[powered={flag},shape={shape}]")
                    with self.subTest(state=state):
                        read = _inferred(AT, state)
                        self.assertEqual(read, Part.rail(
                            AT, joins, kind=("plain" if block == RAIL
                                             else "powered"),
                            powered=powered))

    def test_a_slope_and_group_11s_rails_are_kept_as_found(self):
        for state in (f"{RAIL}[shape=ascending_east]",
                      f"{POWERED}[shape=ascending_north]",
                      "minecraft:activator_rail[shape=east_west]",
                      "minecraft:detector_rail"):
            with self.subTest(state=state):
                read = _inferred(AT, state)
                self.assertEqual(read.kind, "found")

    def test_a_waterlogged_rail_is_refused_when_read(self):
        for block in (RAIL, POWERED, "minecraft:activator_rail",
                      "minecraft:detector_rail"):
            state = f"{block}[shape=north_south,waterlogged=true]"
            with self.subTest(block=block):
                self.refused(NBTError, lambda: _inferred(AT, state),
                             f"{AT} holds {BlockState.parse(state).canonical()}"
                             f", a waterlogged rail, which is no part: {DRY}")


class VillagerPartTests(unittest.TestCase):
    """``Part.villager``: an entity part, no block, of the type given by
    whole id or bare name, plains when left out."""

    def test_it_stands_a_villager_and_writes_no_block(self):
        for word in ("desert", "jungle", "plains", "savanna", "snow",
                     "swamp", "taiga"):
            with self.subTest(word=word):
                part = Part.villager(AT, type=word)
                self.assertEqual(part.kind, "villager")
                self.assertEqual(dict(part.cells), {})
                self.assertEqual(part.occupant, Occupant.villager(word))
                self.assertEqual(Part.villager(AT, type=f"minecraft:{word}"),
                                 part)
                self.assertEqual(dict(part.intent),
                                 {"type": f"minecraft:{word}"})
                self.assertEqual(part.describe(),
                                 f"{word} villager at {AT}")
        self.assertEqual(Part.villager(AT), Part.villager(AT, type="plains"))
        self.assertEqual(repr(Part.villager(AT)), f"Part.villager({AT})")
        self.assertEqual(repr(Part.villager(AT, type="swamp")),
                         f"Part.villager({AT}, type='minecraft:swamp')")
        made = Part.villager(AT, type="snow")
        self.assertEqual(pickle.loads(pickle.dumps(made)), made)
        self.assertIs(copy.deepcopy(made), made)

    def test_its_refusals(self):
        with self.assertRaises(NBTError):
            Part.villager(AT, type="tundra")
        for raw in ("profession", "facing", "level"):
            with self.subTest(raw=raw):
                with self.assertRaises(TypeError) as caught:
                    Part.villager(AT, **{raw: "farmer"})
                self.assertIn(f"no {raw}=", str(caught.exception))

    def test_a_villager_read_back_is_its_part(self):
        for word in ("plains", "taiga"):
            with self.subTest(word=word):
                self.assertEqual(_entity_part(AT, Occupant.villager(word)),
                                 Part.villager(AT, type=word))


class CellTests(unittest.TestCase):
    """What a circuit asks of the cells round a cart on a rail and round a
    villager, as it is made."""

    def refused(self, made, volume, words):
        with self.assertRaises(NBTError) as caught:
            Circuit(made, name="c", volume=volume)
        self.assertEqual(str(caught.exception), words)

    def test_a_cart_stands_in_a_rail_parts_cell(self):
        made, volume = line(2)
        c = Circuit(made, name="c", volume=volume)
        self.assertIn((0, 0, 0), c.blocks)
        self.assertEqual(c.occupants[(0, 0, 0)],
                         Occupant.minecart("plain"))
        # In any other block's cell it is refused, as it always was.
        made = [stone((0, -1, 0)), stone((0, 0, 0)),
                Part.cart((0, 0, 0), kind="plain")]
        with self.assertRaises(NBTError):
            Circuit(made, name="c")
        # Off a rail, it rests on a block of the circuit, as before.
        with self.assertRaises(NBTError):
            Circuit([Part.cart((0, 0, 0), kind="plain")], name="c")

    def test_a_villager_stands_on_a_full_top_with_its_head_clear(self):
        made, volume = stall()
        c = Circuit(made, name="c", volume=volume)
        self.assertEqual(c.stalls, ((0, 0, 0),))
        self.refused([Part.villager((0, 0, 0))], {(0, 1, 0): "access"},
                     "circuit 'c' stands a villager at (0, 0, 0) on "
                     "(0, -1, 0), which holds nothing of the circuit: what a "
                     "villager stands on is the circuit's own")
        slab = "minecraft:smooth_stone_slab"
        self.refused([Part.block((0, -1, 0), slab), Part.villager((0, 0, 0))],
                     {(0, 1, 0): "access"},
                     f"circuit 'c' stands a villager at (0, 0, 0) on "
                     f"(0, -1, 0), which holds {slab}[type=bottom,"
                     f"waterlogged=false]: a villager stands on a block "
                     f"whose top is full")
        self.refused([stone((0, -1, 0)), Part.villager((0, 0, 0)),
                      Part.block((0, 1, 0), "minecraft:glass")], None,
                     "circuit 'c' puts minecraft:glass in (0, 1, 0), over "
                     "its villager at (0, 0, 0): a villager stands two "
                     "cells tall")
        self.refused([stone((0, -1, 0)), stone((0, 0, 0)),
                      Part.villager((0, 0, 0))], {(0, 1, 0): "access"},
                     "circuit 'c' puts minecraft:smooth_stone in (0, 0, 0), "
                     "where its villager stands: an entity's cell is kept "
                     "clear")

    def test_a_full_top_is_the_generated_facts(self):
        up = 1 << FACES.index("up")
        for name in (STONE, "minecraft:glass", "minecraft:oak_planks"):
            state = BlockState(name)
            self.assertTrue(facts(state.name, state.properties).sturdy & up)
            self.assertTrue(circuit_module._full_top(state))
        for text in ("minecraft:smooth_stone_slab[type=bottom]",
                     "minecraft:oak_fence"):
            state = BlockState.parse(text)
            self.assertFalse(circuit_module._full_top(state), text)


class TrackTests(unittest.TestCase):
    """Tracks, derived from the parts: a line, a line with a corner, a
    single rail, and the runs that are no track."""

    def refused(self, made, volume, words):
        with self.assertRaises(NBTError) as caught:
            Circuit(made, name="c", volume=volume)
        self.assertEqual(str(caught.exception), words)

    def test_a_line(self):
        made, volume = line(4)
        c = Circuit(made, name="line", volume=volume)
        self.assertEqual(c.tracks, (Track(
            (0, 0, 0), ((0, 0, 0), (1, 0, 0), (2, 0, 0), (3, 0, 0)),
            ((0, 0, 0), (3, 0, 0))),))
        self.assertEqual(c.stalls, ())
        self.assertIn("track: a cart rests at (0, 0, 0); its other stop is "
                      "(3, 0, 0), 4 rails along", c.describe())
        # From the other end, the run is read from there.
        made, volume = line(4, cart=3)
        c = Circuit(made, name="line", volume=volume)
        self.assertEqual(c.tracks[0].rails,
                         ((3, 0, 0), (2, 0, 0), (1, 0, 0), (0, 0, 0)))
        self.assertEqual(c.tracks[0].stops, ((3, 0, 0), (0, 0, 0)))
        # A powered run is a track as a plain one is.
        made, volume = line(3, kind="powered")
        self.assertEqual(len(Circuit(made, name="p", volume=volume).tracks),
                         1)

    def test_a_line_with_a_corner(self):
        made, volume = corner()
        c = Circuit(made, name="corner", volume=volume)
        self.assertEqual(c.tracks, (Track(
            (1, 0, 0), ((1, 0, 0), (0, 0, 0), (0, 0, 1)),
            ((1, 0, 0), (0, 0, 1))),))

    def test_one_rail_is_a_track_of_one_stop(self):
        made, volume = line(1)
        c = Circuit(made, name="one", volume=volume)
        self.assertEqual(c.tracks, (Track((0, 0, 0), ((0, 0, 0),),
                                          ((0, 0, 0),)),))
        self.assertIn("track: a cart rests at (0, 0, 0), its track one rail",
                      c.describe())

    def test_rails_join_only_where_both_name_the_side(self):
        """A rail beside another that does not join back is a run of its
        own: two rails side by side across their run are two tracks."""
        made = [stone((0, -1, 0)), Part.rail((0, 0, 0), ("east", "west")),
                stone((0, -1, 1)), Part.rail((0, 0, 1), ("east", "west")),
                Part.cart((0, 0, 0), kind="plain"),
                Part.cart((0, 0, 1), kind="hopper")]
        c = Circuit(made, name="two", volume={(0, 1, 0): "access",
                                              (0, 1, 1): "access"})
        self.assertEqual([track.rails for track in c.tracks],
                         [((0, 0, 0),), ((0, 0, 1),)])
        # One rail naming the side they share, the other not: an
        # east-west rail beside a north-south one is a track of one rail,
        # its claim the one cell over it.
        made = [stone((0, -1, 0)), Part.rail((0, 0, 0), ("east", "west")),
                stone((1, -1, 0)), Part.rail((1, 0, 0), ("north", "south")),
                Part.cart((0, 0, 0), kind="plain")]
        c = Circuit(made, name="half", volume={(0, 1, 0): "access"})
        self.assertEqual(c.tracks, (Track((0, 0, 0), ((0, 0, 0),),
                                          ((0, 0, 0),)),))

    def test_rails_with_no_cart_are_no_track_and_claim_nothing(self):
        made, _ = line(3, cart=None)
        c = Circuit(made, name="bare")
        self.assertEqual(c.tracks, ())
        self.assertEqual(dict(c.volume), {})

    def test_a_cart_beside_a_rail_is_on_no_track(self):
        made, _ = line(2, cart=None)
        made += [stone((0, -1, 1)), Part.cart((0, 0, 1), kind="plain")]
        c = Circuit(made, name="beside")
        self.assertEqual(c.tracks, ())

    def test_two_carts_on_one_run_are_refused(self):
        made, volume = line(4)
        made.append(Part.cart((3, 0, 0), kind="plain"))
        self.refused(made, volume,
                     "circuit 'c' stands two carts on one run of rails, at "
                     "(0, 0, 0) and (3, 0, 0): a track holds one cart, which "
                     "rests at one of its stops")

    def test_a_ring_with_no_stop_is_refused(self):
        made, volume = ring()
        self.refused(made, volume,
                     "circuit 'c' stands a cart at (0, 0, 0) on a ring of 4 "
                     "rails with no stop: a cart rests at a stop, a dead end "
                     "of its rails, and a ring has none")
        # With no cart on it, a ring is rails and nothing more.
        made, _ = ring(cart=False)
        self.assertEqual(Circuit(made, name="r").tracks, ())

    def test_a_cart_mid_track_is_refused(self):
        made, volume = line(4, cart=1)
        self.refused(made, volume,
                     "circuit 'c' stands a cart at (1, 0, 0), mid-track: a "
                     "cart rests at a stop of its track, a dead end of its "
                     "rails -- here (0, 0, 0) and (3, 0, 0)")

    def test_tracks_and_stalls_in_world_cells_by_every_frame(self):
        c = station()
        for frame in FRAMES:
            with self.subTest(frame=frame):
                placed = c.turned(frame)
                self.assertEqual(placed.tracks, c.tracks)
                (track,) = placed.world_tracks()
                self.assertEqual(track, Track(
                    placed.world_cell(c.tracks[0].cart),
                    tuple(placed.world_cell(cell)
                          for cell in c.tracks[0].rails),
                    tuple(placed.world_cell(cell)
                          for cell in c.tracks[0].stops)))
                self.assertEqual(placed.world_stalls(),
                                 (placed.world_cell((2, 0, 1)),))
                # Its rails joined in the world as the turned states say.
                world = placed.world_cells()
                for a, b in zip(track.rails, track.rails[1:]):
                    self.assertEqual(sum(abs(p - q) for p, q in zip(a, b)),
                                     1)
                    self.assertTrue(world[a].name.endswith("rail"))
        with self.assertRaises(NBTError):
            c.world_tracks()
        with self.assertRaises(NBTError):
            c.world_stalls()

    def test_a_cart_of_one_circuit_joined_onto_the_rails_of_another(self):
        """A cart's member may stand it on another member's rail, the one
        block cell an entity of the join stands in; in any other block's
        cell it is refused, as before."""
        made, volume = line(2, cart=None)
        rails = Circuit(made, name="rails", volume=volume)
        cart = Circuit([stone((0, -1, 0)), Part.cart((0, 0, 0), kind="plain")],
                       name="cart")
        joined = rails.joined(cart, name="joined")
        self.assertEqual(joined.tracks, (Track(
            (0, 0, 0), ((0, 0, 0), (1, 0, 0)), ((0, 0, 0), (1, 0, 0))),))
        block = Circuit([stone((0, -1, 0)), stone((0, 0, 0))], name="block")
        with self.assertRaises(NBTError):
            block.joined(cart, name="joined")

    def test_its_text_draws_a_cart_on_its_rail(self):
        """The view its text is drawn over stands the cart a sixteenth
        up on its rail, as the game places one, and a cart beside the
        rails on its cell's floor."""
        from heaton_voxel.craft._plan import PlanView
        made, volume = line(2)
        made += [stone((0, -1, 2)), Part.cart((0, 0, 2), kind="hopper")]
        volume[(0, 1, 2)] = "clear"
        placed = Circuit(made, name="t", volume=volume).at(0, 64, 0)
        real = PlanView.of
        seen = []

        def spy(*args, **kwargs):
            seen.append(kwargs.get("entities"))
            return real(*args, **kwargs)

        with mock.patch.object(PlanView, "of", spy):
            text = placed.text()
        self.assertIn("y=65", text)
        (standing,) = seen
        heights = {(int(tag["Pos"][0]), int(tag["Pos"][2])):
                   float(tag["Pos"][1]) for tag in standing}
        on = placed.world_cell((0, 0, 0))
        beside = placed.world_cell((0, 0, 2))
        self.assertEqual(heights[(on[0], on[2])], on[1] + 0.0625)
        self.assertEqual(heights[(beside[0], beside[2])], float(beside[1]))

    def test_a_mirrored_circuit_keeps_its_track(self):
        c = station()
        flipped = c.mirrored()
        self.assertEqual(len(flipped.tracks), 1)
        self.assertEqual(len(flipped.tracks[0].rails), 3)
        self.assertEqual(len(flipped.stalls), 1)


class ClaimTests(unittest.TestCase):
    """Each claim's refusal: over a rail of a track and over a villager,
    a cell the volume leaves out, keeps for another kind, or a block
    stands in."""

    def refused(self, made, volume, words):
        with self.assertRaises(NBTError) as caught:
            Circuit(made, name="c", volume=volume)
        self.assertEqual(str(caught.exception), words)

    RAIL_WHY = ("over the rail at (1, 0, 0) its cart runs on: the cell over "
                "every rail of a track is kept clear as access, for a "
                "rider's head")
    STALL_WHY = ("over its villager at (0, 0, 0): the cell over a villager "
                 "in its stall is kept clear as access")

    def test_a_tracks_claim(self):
        made, volume = line(3)
        del volume[(1, 1, 0)]
        self.refused(made, volume, f"circuit 'c' leaves (1, 1, 0) out of its "
                     f"volume, {self.RAIL_WHY}")
        made, volume = line(3)
        volume[(1, 1, 0)] = "clear"
        self.refused(made, volume, f"circuit 'c' keeps (1, 1, 0) clear as "
                     f"clear, {self.RAIL_WHY}")
        made, volume = line(3)
        del volume[(1, 1, 0)]
        made.append(Part.block((1, 1, 0), "minecraft:glass"))
        self.refused(made, volume, f"circuit 'c' puts minecraft:glass in "
                     f"(1, 1, 0), {self.RAIL_WHY}")
        made, volume = line(3)
        self.assertEqual(len(Circuit(made, name="c", volume=volume).tracks),
                         1)

    def test_a_stalls_claim(self):
        made, _ = stall()
        self.refused(made, None, f"circuit 'c' leaves (0, 1, 0) out of its "
                     f"volume, {self.STALL_WHY}")
        self.refused(made, {(0, 1, 0): "spawn"}, f"circuit 'c' keeps "
                     f"(0, 1, 0) clear as spawn, {self.STALL_WHY}")


class SchematicTests(MachineSceneCase):
    """Through a schematic and back, and read off a world: tracks and
    stalls derived again from the parts, no key of their own written; and
    every earlier schematic keeping its bytes."""

    def test_a_round_trip_keeps_tracks_and_stalls(self):
        c = station()
        for placed in [c] + [c.turned(frame) for frame in FRAMES]:
            with self.subTest(frame=placed.frame):
                schematic = placed.to_schematic(5141)
                # A placed circuit's schematic holds the layout as placed,
                # so what is read back is that layout's own circuit.
                back = Circuit.from_schematic(schematic)
                self.assertEqual([len(t.rails) for t in back.tracks], [3])
                self.assertEqual(len(back.stalls), 1)
                self.assertEqual(back.layout_digest(),
                                 placed.placed_digest())
                bare = Circuit.from_schematic(schematic, intent=False)
                self.assertEqual(len(bare.tracks), 1)
                self.assertEqual(len(bare.stalls), 1)
                self.assertEqual(set(bare.volume.values()), {"access"})
                self.assertEqual(len(bare.volume), 4)
        back = Circuit.from_schematic(c.to_schematic(5141))
        self.assertEqual(back, c)
        self.assertEqual(back.tracks, c.tracks)
        self.assertEqual(back.stalls, c.stalls)

    def test_a_void_round_trip_keeps_them_by_its_intent(self):
        """Written with ``void=True``, each claimed cell a structure void:
        read with its intent, the metadata's volume keeps every claim; read
        by its cells alone, a claim written as a void is refused, saying
        so."""
        made, volume = line(3)
        alone, held = stall()
        for c in (station(), Circuit(made, name="line", volume=volume),
                  Circuit(alone, name="stall", volume=held)):
            for placed in [c] + [c.turned(frame) for frame in FRAMES]:
                with self.subTest(name=c.name, frame=placed.frame):
                    schematic = placed.to_schematic(5141, void=True)
                    back = Circuit.from_schematic(schematic)
                    self.assertEqual(
                        [len(t.rails) for t in back.tracks],
                        [len(t.rails) for t in c.tracks])
                    self.assertEqual(len(back.stalls), len(c.stalls))
                    self.assertEqual(back.layout_digest(),
                                     placed.placed_digest())
                    with self.assertRaises(NBTError) as caught:
                        Circuit.from_schematic(schematic, intent=False)
                    self.assertIn("as minecraft:structure_void, which a "
                                  "circuit read by its cells alone does not "
                                  "keep clear: read it with intent=True",
                                  str(caught.exception))
        back = Circuit.from_schematic(station().to_schematic(5141,
                                                             void=True))
        self.assertEqual(back, station())

    def test_no_key_of_their_own_is_written(self):
        c = station()
        meta = c.to_schematic(5141).metadata["HeatonVoxel"]
        plain = Circuit([stone((0, -1, 0)), Part.lamp((0, 0, 0))],
                        name="lamp", volume={(0, 1, 0): "access"})
        self.assertEqual(set(meta),
                         set(plain.to_schematic(5141).metadata["HeatonVoxel"]))
        text = repr(meta).lower()
        self.assertNotIn("track", text)
        self.assertNotIn("stall", text)

    def test_a_cart_on_a_rail_is_rendered_a_sixteenth_up(self):
        made, volume = line(2)
        made += [stone((0, -1, 2)), Part.cart((0, 0, 2), kind="plain")]
        volume[(0, 1, 2)] = "clear"
        c = Circuit(made, name="c", volume=volume)
        entities = {tuple(int(v) for v in (tag["Pos"][0], tag["Pos"][2])):
                    tag for tag in c.to_schematic(5141).entities}
        on = entities[(0, 0)]
        beside = entities[(0, 2)]
        # The schematic's floor is the circuit's row -1: row 0 is its y 1.
        self.assertEqual(float(on["Pos"][1]), 1.0625)
        self.assertEqual(int(on["OnGround"]), 0)
        self.assertEqual(float(beside["Pos"][1]), 1.0)
        self.assertEqual(int(beside["OnGround"]), 1)
        cart = Occupant.minecart("plain")
        self.assertEqual(
            float(cart.placement((0, 0, 0), on_rail=True)["Pos"][1]), 0.0625)
        self.assertEqual(float(cart.placement((0, 0, 0))["Pos"][1]), 0.0)

    def test_every_earlier_schematic_keeps_its_bytes(self):
        """The hand samples' ``.schem`` NBT, unplaced and in the eight
        frames, as ``tests/test_circuit.py`` pins it: no cart in them stands
        on a rail, so none moved."""
        from circuits import SAMPLES
        from tests.test_circuit import (FRAMES as CIRCUIT_FRAMES,
                                        SCHEMATIC_BYTES)
        directory = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, directory, ignore_errors=True)
        path = os.path.join(directory, "c.schem")
        for name, c in SAMPLES.items():
            with self.subTest(name=name):
                digest = hashlib.sha256()
                for placed in [c] + [
                        c.turned(Frame((20, 70, -4), facing,
                                       mirrored=mirrored))
                        for facing, mirrored in CIRCUIT_FRAMES]:
                    placed.to_schematic(5141).save(path)
                    with open(path, "rb") as handle:
                        digest.update(gzip.decompress(handle.read()))
                self.assertEqual(digest.hexdigest(), SCHEMATIC_BYTES[name])

    def test_read_off_a_world_keeps_tracks_and_stalls(self):
        c = station()
        _, save = self.scene()
        b = Builder(save)
        frame = Frame((8, 70, 8), "west")
        b.stamp(c.to_schematic(5141), frame.origin,
                rotate=90 * frame.quarters)
        placed = c.turned(frame)
        read = Circuit.read(save, *placed.box(), frame=frame)
        self.assertEqual(read.tracks, c.tracks)
        self.assertEqual(read.stalls, c.stalls)
        self.assertEqual(read.world_tracks(), placed.world_tracks())
        self.assertEqual(dict(read.volume),
                         {cell: "access" for cell in
                          ((0, 1, 0), (1, 1, 0), (0, 1, 1), (2, 1, 1))})
        self.assertEqual(read.world_entities(), placed.world_entities())

    def test_a_read_stopping_short_of_a_claim_says_so(self):
        c = station()
        _, save = self.scene()
        b = Builder(save)
        frame = Frame((8, 70, 8))
        b.stamp(c.to_schematic(5141), frame.origin)
        placed = c.turned(frame)
        low, high = placed.box()
        top = (high[0], high[1] - 1, high[2])
        with self.assertRaises(NBTError) as caught:
            Circuit.read(save, low, top, frame=frame)
        words = str(caught.exception)
        self.assertIn(f"the box read, {low} to {top}, stops short of ",
                      words)
        self.assertIn("read a box reaching it, a row taller where the box "
                      "stops at a rail or a villager's feet", words)

    def test_a_waterlogged_rail_in_the_world_is_refused(self):
        c = station()
        _, save = self.scene()
        b = Builder(save)
        frame = Frame((8, 70, 8))
        b.stamp(c.to_schematic(5141), frame.origin)
        placed = c.turned(frame)
        cell = placed.world_cell((1, 0, 0))
        save.set_block(*cell, f"{RAIL}[shape=east_west,waterlogged=true]")
        with self.assertRaises((NBTError, Refused)) as caught:
            Circuit.read(save, *placed.box(), frame=frame)
        self.assertIn("a waterlogged rail, which is no part",
                      str(caught.exception))


class TilesTests(unittest.TestCase):
    """A row of stalls is copies of one unit, a villager in each."""

    def hall(self, kinds=("desert", "desert", "desert")):
        made = []
        volume = {}
        for k, kind in enumerate(kinds):
            made += [stone((2 * k, -1, 0)),
                     Part.villager((2 * k, 0, 0), type=kind),
                     stone((2 * k + 1, -1, 0)), stone((2 * k + 1, 0, 0))]
            volume[(2 * k, 1, 0)] = "access"
        unit = ((0, -1, 0), (0, 0, 0), (0, 1, 0), (1, -1, 0), (1, 0, 0))
        return Circuit(made, name="hall", volume=volume,
                       tiles=Tiles(len(kinds), (2, 0, 0), unit))

    def test_tiles_holding_a_villager_a_unit(self):
        c = self.hall()
        self.assertEqual(c.tiles.count, 3)
        self.assertEqual(c.stalls, ((0, 0, 0), (2, 0, 0), (4, 0, 0)))
        text = c.tiling_text()
        self.assertIn("0 1 0 entity villager minecraft:villager", text)
        self.assertIn("0 2 0 volume access", text)
        self.assertEqual(self.hall(("desert",) * 5).tiling_digest(),
                         c.tiling_digest())

    def test_a_unit_holding_another_villager_is_refused(self):
        with self.assertRaises(NBTError):
            self.hall(("desert", "taiga", "desert"))


if __name__ == "__main__":
    unittest.main()
