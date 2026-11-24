"""Tests for craft.build.machines.circuit: a machine's parts as one value.

A circuit gathers parts, declares its ports, nets and volume, settles what
its neighbors decide over itself alone, is placed by a frame as a piece of
furniture is, and carries the digests a verdict is pinned to. What it
settles, where it lays each cell and what each digest's text is are written
out here literally -- the worked digests from the layout format's own
examples, the connection shapes from the game's rule as the lower tier's
generated tables answer it -- never read back from the code under test.

The connection shapes a circuit settles are held to the lower tier's own
pass over a world the same cells are set into, and its dust to the game's
answers written out cell by cell. The construction, settlement and
composition tests build their circuits here; the schematic round trips and
the reads run over ``examples/circuits.py``'s six samples, every one in
every frame where a frame matters.

Over those samples the eight frames are held to the schematic route -- a
turned circuit's schematic is its schematic flipped and rotated, a stamp of
it places exactly what the frame places and reads back as itself, and its
cells alone re-derive its states -- ``finish()`` changes none of their
cells, they say themselves in words and as text with no namespace and none
of a verdict's words, and the example prints and writes them.
"""

from __future__ import annotations

import ast
import contextlib
import copy
import hashlib
import io
import itertools
import os
import pickle
import re
import shutil
import sys
import tempfile
import types
import unittest
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)
sys.path.insert(0, os.path.join(_ROOT, "examples"))

import circuits  # noqa: E402
from circuits import SAMPLES  # noqa: E402
from heaton_voxel.blocks import AIR_BLOCKS, BlockState  # noqa: E402
from heaton_voxel.craft.block_facts import (  # noqa: E402
    block_entity_of,
    classes_of,
)
from heaton_voxel.craft.block_registry import BLOCK_IDS  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    _MOVING_PISTON,
    casing_class,
    casing_members,
    Circuit,
    Found,
    HAND,
    Joined,
    LAYOUT_FORMAT,
    Net,
    Port,
    PORT_KINDS,
    Tiled,
    VOLUMES,
)
from heaton_voxel.craft.build.machines.layout import (  # noqa: E402
    layout_digest,
    layout_text,
)
from heaton_voxel.craft.build.machines.parts import (  # noqa: E402
    _found,
    Part,
    PART_KINDS,
)
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    schematic_digest,
)
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.errors import IllegalBlock, Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.render import MACHINE_MODES  # noqa: E402
from heaton_voxel.craft.style import Mix  # noqa: E402
from heaton_voxel.nbt import (  # noqa: E402
    NBTError,
    TAG_COMPOUND,
    TAG_DOUBLE,
    TAG_END,
    TAG_INT_ARRAY,
    TagCompound,
    TagDouble,
    TagInt,
    TagIntArray,
    TagList,
    TagString,
)
from heaton_voxel.schem import Schematic  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from tests.machine_scene import MachineSceneCase  # noqa: E402
from tests.test_machine_text import GOLDEN, WEST  # noqa: E402
from tests.test_machine_words import barred_words  # noqa: E402

#: The eight frames: the four facings, each mirrored or not.
FACINGS = ("south", "west", "north", "east")
FRAMES = tuple((facing, mirrored) for mirrored in (False, True)
               for facing in FACINGS)

#: A dust's four sides.
SIDES = ("north", "south", "east", "west")

#: The layout format's worked example: smooth stone under a repeater whose
#: signal leaves east, so it faces west, its input side.
WORKED_TEXT = (
    "heaton-voxel circuit layout 1\n"
    "size 1 2 1\n"
    "0 0 0 minecraft:smooth_stone\n"
    "0 1 0 minecraft:repeater[delay=1,facing=west,locked=false,"
    "powered=false]\n")
WORKED_DIGEST = ("d46e703328ff3ad54f9bd2036079043f"
                 "48b39b393cf63512380b3b6156e89427")

#: The same layout placed facing west: the repeater's signal leaves south,
#: so it faces north.
TURNED_TEXT = WORKED_TEXT.replace("facing=west", "facing=north")
TURNED_DIGEST = ("f0611b14f63b66b86bdde14b859081d3"
                 "d32dec396632c404c861923891398574")

#: Stone's facts class, which smooth stone shares; sand (which falls) and
#: glass are apart.
STONE_CLASS = ("69b5b5664ec345b464731aa12420be7c"
               "56560acf103ad8da6cde79299591a2bb")
SAND_CLASS = "08352322"
GLASS_CLASS = "7dfbd14e"


def stone(cell, *, casing: bool = False) -> Part:
    return Part.block(cell, "minecraft:smooth_stone", casing=casing)


def glass(cell) -> Part:
    return Part.block(cell, "minecraft:glass")


def worked(name: str = "d") -> Circuit:
    """The layout format's worked example as a circuit."""
    return Circuit([stone((0, -1, 0)),
                    Part.repeater((0, 0, 0), toward="east")], name=name)


def line_parts(*, delay: int = 1, casing: bool = True) -> list:
    """A floor lever, a repeater and a lamp on a smooth stone course."""
    return ([stone((a, -1, 0), casing=casing) for a in range(3)]
            + [Part.lever((0, 0, 0), on="down"),
               Part.repeater((1, 0, 0), toward="east", delay=delay),
               Part.lamp((2, 0, 0))])


PULL = Port("pull", (0, 0, 0), "north", HAND, stand=(0, -1, -1))
LIGHT = Net("light", ((0, 0, 0),), ((2, 0, 0),))


def lamp_line(**changes) -> Circuit:
    """The lamp line, worked by hand from the north, its access kept
    clear; ``changes`` replaces any of its constructor's arguments."""
    arguments = {"parts": line_parts(), "name": "lamp line",
                 "ports": [PULL], "nets": [LIGHT],
                 "volume": {(0, 0, -1): "access"}}
    arguments.update(changes)
    parts = arguments.pop("parts")
    return Circuit(parts, **arguments)


def chiral() -> Circuit:
    """A circuit no turn or mirror maps onto itself: an L of smooth stone
    under a repeater, a lamp east of it and glass south of it."""
    return Circuit([stone((0, -1, 0)), stone((1, -1, 0)), stone((0, -1, 1)),
                    Part.repeater((0, 0, 0), toward="east"),
                    Part.lamp((1, 0, 0)), glass((0, 0, 1))], name="chiral")


class ConstructionTests(unittest.TestCase):
    """What the constructor takes and refuses, and what it makes of its
    parts: the cells merged, the connection shapes settled, the ports, nets
    and volume held to the settled cells."""

    def refused(self, error, fragments, parts=None, **arguments):
        """Assert that a circuit built from ``parts`` (the lamp line's by
        default) and ``arguments`` raises ``error`` naming each fragment."""
        arguments.setdefault("name", "x")
        with self.assertRaises(error) as caught:
            Circuit(line_parts() if parts is None else parts, **arguments)
        for fragment in fragments:
            self.assertIn(fragment, str(caught.exception))
        return caught.exception

    # -- parts ---------------------------------------------------------------

    def test_a_circuit_is_made_of_part_values(self):
        self.refused(TypeError, ["'minecraft:stone' is not one",
                                 "Part.block(at, block)"],
                     parts="minecraft:stone")
        self.refused(TypeError, ["'minecraft:stone' is not one"],
                     parts=["minecraft:stone"])
        self.refused(TypeError, ["not 5"], parts=5)
        self.refused(TypeError, ["came alone", "pass [Part.lamp"],
                     parts=Part.lamp((0, 0, 0)))
        mix = Mix([("minecraft:stone", 1), ("minecraft:andesite", 1)])
        self.refused(TypeError, ["is not one"], parts=[mix])
        self.refused(TypeError, ["is not one"],
                     parts=[stone((0, -1, 0)), BlockState("minecraft:stone")])

    def test_a_circuit_has_parts(self):
        self.refused(NBTError, ["circuit 'x' has no parts"], parts=[])
        self.refused(NBTError, ["circuit 'x' has no parts"], parts=iter(()))

    def test_a_circuit_is_named_by_one_line_of_text(self):
        for name in ("", "two\nlines", 5, None, b"x"):
            with self.subTest(name=name):
                self.refused(NBTError, ["named by a non-empty string",
                                        repr(name)], name=name)
        self.assertEqual(lamp_line(name="a switch").name, "a switch")

    def test_two_things_in_one_cell_are_refused_naming_both(self):
        self.refused(NBTError, [
            "circuit 'x' puts two things in (1, 0, 0)",
            "Part.repeater((1, 0, 0), toward='east', delay=1)",
            "Part.block((1, 0, 0), 'minecraft:smooth_stone')"],
            parts=line_parts() + [stone((1, 0, 0))])
        self.refused(NBTError, ["puts two things in (0, -1, 0)"],
                     parts=line_parts() + [glass((0, -1, 0))])

    def test_identical_parts_merge_and_casing_needs_every_one(self):
        alone = Circuit([stone((0, 0, 0))], name="one")
        twice = Circuit([stone((0, 0, 0)), stone((0, 0, 0))], name="one")
        self.assertEqual(twice, alone)
        self.assertEqual(twice.parts, (stone((0, 0, 0)),))
        both = Circuit([stone((0, 0, 0), casing=True),
                        stone((0, 0, 0), casing=True)], name="one")
        self.assertEqual(both.casing, frozenset({(0, 0, 0)}))
        self.assertEqual(both.parts, (stone((0, 0, 0), casing=True),))
        for order in ((True, False), (False, True)):
            with self.subTest(casing=order):
                mixed = Circuit([stone((0, 0, 0), casing=flag)
                                 for flag in order], name="one")
                self.assertEqual(mixed.casing, frozenset())
                self.assertEqual(mixed.parts, (stone((0, 0, 0)),))
                self.assertEqual(mixed, alone)

    def test_a_circuit_holds_its_parts_cells_and_marks_in_order(self):
        c = Circuit(list(reversed(line_parts())), name="lamp line",
                    ports=[PULL], nets=[LIGHT],
                    volume={(0, 1, -1): "access", (0, 0, -1): "access"})
        self.assertEqual([(part.kind, part.at) for part in c.parts], [
            ("block", (0, -1, 0)), ("block", (1, -1, 0)),
            ("block", (2, -1, 0)), ("lever", (0, 0, 0)),
            ("repeater", (1, 0, 0)), ("lamp", (2, 0, 0))])
        self.assertEqual(dict(c.blocks), {
            (0, -1, 0): BlockState("minecraft:smooth_stone"),
            (0, 0, 0): BlockState(
                "minecraft:lever",
                {"face": "floor", "facing": "north", "powered": "false"}),
            (1, -1, 0): BlockState("minecraft:smooth_stone"),
            (1, 0, 0): BlockState(
                "minecraft:repeater", {"delay": "1", "facing": "west",
                                       "locked": "false", "powered": "false"}),
            (2, -1, 0): BlockState("minecraft:smooth_stone"),
            (2, 0, 0): BlockState("minecraft:redstone_lamp", {"lit": "false"}),
        })
        self.assertEqual(list(c.blocks), sorted(c.blocks))
        for cell, state in c.blocks.items():
            self.assertEqual(list(state.properties.items()),
                             list(state.canonical().properties.items()), cell)
        with self.assertRaises(TypeError):
            c.blocks[(9, 9, 9)] = BlockState("minecraft:stone")
        self.assertEqual(c.casing, frozenset({(0, -1, 0), (1, -1, 0),
                                              (2, -1, 0)}))
        self.assertEqual(dict(c.ports), {"pull": PULL})
        self.assertEqual(c.nets, (LIGHT,))
        self.assertEqual(list(c.volume.items()), [((0, 0, -1), "access"),
                                                  ((0, 1, -1), "access")])
        self.assertEqual(len(c), 6)
        self.assertIsNone(c.frame)
        self.assertIsNone(c.provenance)
        self.assertEqual(c.wire_cells, ())
        self.assertEqual(c.needs, ())
        self.assertIs(c.destructive, False)

    def test_the_samples_construct(self):
        """``examples/circuits.py``'s six samples, every one a settled,
        unplaced circuit its constructor makes again from its own parts,
        ports, nets and volume; between them every kind of part a session
        types, and a tiled and a joined circuit."""
        self.assertEqual(list(SAMPLES), ["lamp line", "dust shapes",
                                         "garden corner", "torch inverter",
                                         "repeater chain", "switch and lamp"])
        for name, c in SAMPLES.items():
            with self.subTest(name=name):
                self.assertIsInstance(c, Circuit)
                self.assertEqual(c.name, name)
                self.assertIsNone(c.frame)
                again = Circuit(c.parts, name=c.name, ports=c.ports.values(),
                                nets=c.nets, volume=c.volume)
                self.assertEqual(again, c)
                self.assertEqual(again.layout_digest(), c.layout_digest())
        self.assertEqual({part.kind for c in SAMPLES.values()
                          for part in c.parts}, set(PART_KINDS) - {"found"})
        self.assertIsInstance(SAMPLES["repeater chain"].provenance, Tiled)
        self.assertIsInstance(SAMPLES["switch and lamp"].provenance, Joined)
        with self.assertRaises(TypeError):
            SAMPLES["another"] = worked()

    def test_the_lamp_line_sample_is_appendix_bs(self):
        """The lamp line, as the glyph view's illustration draws it: smooth
        stone casing under a floor lever, two dust, a repeater toward east
        and a lamp, the dust lines along x."""
        line = SAMPLES["lamp line"]
        self.assertEqual({cell: str(state) for cell, state in line.blocks.items()},
                         {**{(a, -1, 0): "minecraft:smooth_stone"
                             for a in range(5)},
                          (0, 0, 0): "minecraft:lever[face=floor,facing=north,"
                                     "powered=false]",
                          (1, 0, 0): ALONG_X, (2, 0, 0): ALONG_X,
                          (3, 0, 0): "minecraft:repeater[delay=1,facing=west,"
                                     "locked=false,powered=false]",
                          (4, 0, 0): "minecraft:redstone_lamp[lit=false]"})
        self.assertEqual(line.casing, {(a, -1, 0) for a in range(5)})
        self.assertEqual(dict(line.ports), {"pull": Port(
            "pull", (0, 0, 0), "north", HAND, stand=(0, -1, -1))})
        self.assertEqual(line.nets, (Net("light", ((0, 0, 0),),
                                         ((4, 0, 0),)),))

    def test_the_vocabularies(self):
        self.assertEqual(PORT_KINDS, ("power_in", "power_out", "item_in",
                                      "item_out", "entity_in", "entity_out",
                                      "hand"))
        self.assertEqual(HAND, "hand")
        self.assertIn(HAND, PORT_KINDS)
        self.assertEqual(VOLUMES, ("sweep", "drop", "flight", "flow",
                                   "access", "spawn", "clear"))
        self.assertEqual(LAYOUT_FORMAT, 1)
        self.assertEqual(Port._fields, ("name", "cell", "face", "kind",
                                        "stand"))
        self.assertIsNone(Port("p", (0, 0, 0), "up", "power_in").stand)
        self.assertEqual(Net._fields, ("name", "sources", "sinks", "level"))
        self.assertIsNone(Net("n", ((0, 0, 0),), ((1, 0, 0),)).level)
        self.assertEqual(Joined._fields, ("members", "connect"))
        self.assertEqual(Tiled._fields, ("unit", "count", "step", "chain"))
        self.assertEqual(Found._fields, ("source", "taken"))
        self.assertEqual(Found("a schematic").taken, (),
                         "nothing came with it unless it says what did")

    # -- ports ---------------------------------------------------------------

    def test_a_port_is_held_to_the_circuit(self):
        self.refused(TypeError, ["Port values", "is not one"],
                     ports=[("pull", (0, 0, 0), "north", HAND)])
        self.refused(TypeError, ["the ports of circuit 'x'", "not 5"],
                     ports=5)
        self.refused(NBTError, ["named by a non-empty string"],
                     ports=[PULL._replace(name="")])
        self.refused(NBTError, ["names two ports 'pull'"],
                     ports=[PULL, PULL._replace(cell=(2, 0, 0),
                                                face="east")])
        self.refused(NBTError, ["the kind of port 'pull' is one of",
                                "power_in", "'power'"],
                     ports=[PULL._replace(kind="power")])
        self.refused(NBTError, ["port 'pull' meets the outside by one of the "
                                "six faces", "'sideways'"],
                     ports=[PULL._replace(face="sideways")])
        self.refused(NBTError, ["three whole numbers"],
                     ports=[PULL._replace(cell=(0, 0))])
        self.refused(NBTError, ["port 'pull' names (5, 0, 0), which holds "
                                "nothing of circuit 'x'"],
                     ports=[PULL._replace(cell=(5, 0, 0))])
        self.refused(NBTError, ["port 'pull' faces east into (1, 0, 0), which "
                                "the circuit holds: a port faces out of it"],
                     ports=[PULL._replace(face="east")])
        self.refused(NBTError, ["port 'pull' faces down into (0, -1, 0)"],
                     ports=[PULL._replace(face="down")])
        self.refused(NBTError, ["hand port 'pull' has no stand"],
                     ports=[PULL._replace(stand=None)])
        self.refused(NBTError, ["the stand of port 'pull'",
                                "three whole numbers"],
                     ports=[PULL._replace(stand=(0, True, 0))])

    def test_ports_come_back_whole_and_in_name_order(self):
        out = Port("out", [2, 0, 0], "east", "power_out")
        c = lamp_line(ports=[out, PULL._replace(stand=[0, -1, -1])])
        self.assertEqual(list(c.ports), ["out", "pull"])
        self.assertEqual(c.ports["out"],
                         Port("out", (2, 0, 0), "east", "power_out", None))
        self.assertEqual(c.ports["pull"].stand, (0, -1, -1))
        self.assertIsInstance(c.ports["out"].cell, tuple)

    # -- nets ----------------------------------------------------------------

    def test_a_net_is_held_to_the_circuit(self):
        self.refused(TypeError, ["Net values", "is not one"],
                     nets=[("light", ((0, 0, 0),), ((2, 0, 0),))])
        self.refused(NBTError, ["named by a non-empty string"],
                     nets=[LIGHT._replace(name="")])
        self.refused(NBTError, ["names two nets 'light'"],
                     nets=[LIGHT, LIGHT])
        self.refused(NBTError, ["net 'light' names no source"],
                     nets=[LIGHT._replace(sources=())])
        self.refused(NBTError, ["net 'light' names no sink"],
                     nets=[LIGHT._replace(sinks=[])])
        self.refused(NBTError, ["(0, 0, 0) is one cell: pass ((0, 0, 0),)"],
                     nets=[LIGHT._replace(sources=(0, 0, 0))])
        self.refused(NBTError, ["net 'light' names (9, 9, 9) among its "
                                "sources, which holds nothing of circuit 'x'"],
                     nets=[LIGHT._replace(sources=((9, 9, 9),))])
        self.refused(NBTError, ["net 'light' names (2, 1, 0) among its sinks"],
                     nets=[LIGHT._replace(sinks=((2, 1, 0),))])
        self.refused(NBTError, ["names (2, 0, 0) twice among its sinks"],
                     nets=[LIGHT._replace(sinks=((2, 0, 0), (2, 0, 0)))])
        self.refused(NBTError, ["three whole numbers"],
                     nets=[LIGHT._replace(sinks=((2, 0),))])
        self.refused(NBTError, ["net 'light' starts at (0, -1, 0), which "
                                "holds minecraft:smooth_stone: a source is a "
                                "signal source, or the cell of an in port"],
                     nets=[LIGHT._replace(sources=((0, -1, 0),))])
        self.refused(NBTError, ["starts at (2, 0, 0)",
                                "minecraft:redstone_lamp[lit=false]"],
                     nets=[LIGHT._replace(sources=((2, 0, 0),))])
        for level in (0, 16, True, "3", 1.5):
            with self.subTest(level=level):
                self.refused(NBTError, ["the level of net 'light'",
                                        "1 to 15"],
                             nets=[LIGHT._replace(level=level)])

    def test_an_in_port_is_a_source_and_a_level_is_kept(self):
        feed = Port("feed", (0, -1, 0), "down", "power_in")
        c = lamp_line(ports=[PULL, feed], nets=[
            Net("fed", [(0, -1, 0)], [(2, 0, 0), (1, 0, 0)], level=15),
            LIGHT._replace(level=1)])
        self.assertEqual(c.nets, (
            Net("fed", ((0, -1, 0),), ((1, 0, 0), (2, 0, 0)), 15),
            Net("light", ((0, 0, 0),), ((2, 0, 0),), 1)))
        self.refused(NBTError, ["starts at (0, -1, 0)"],
                     ports=[feed._replace(kind="power_out")],
                     nets=[Net("fed", ((0, -1, 0),), ((2, 0, 0),))])

    # -- volume --------------------------------------------------------------

    def test_a_volume_is_held_to_the_circuit(self):
        self.refused(NBTError, ["the volume of circuit 'x' is a mapping",
                                "list"],
                     volume=[((0, 0, -1), "access")])
        self.refused(NBTError, ["a volume cell of circuit 'x'",
                                "three whole numbers"],
                     volume={(0, 0): "access"})
        self.refused(NBTError, ["circuit 'x' keeps (0, 0, -1) clear for "
                                "'air', which is none of sweep, drop"],
                     volume={(0, 0, -1): "air"})
        self.refused(NBTError, ["circuit 'x' keeps (1, 0, 0) clear for sweep "
                                "and puts a repeater there"],
                     volume={(1, 0, 0): "sweep"})
        self.refused(NBTError, ["keeps (0, -1, 0) clear for drop and puts "
                                "minecraft:smooth_stone there"],
                     volume={(0, -1, 0): "drop"})
        self.assertEqual(dict(lamp_line(volume=None).volume), {})
        self.assertEqual(dict(lamp_line(volume={}).volume), {})

    # -- what the neighbors decide -------------------------------------------

    def settles(self, parts, expected):
        """Assert the circuit of ``parts`` holds ``expected``, cell by
        cell, written out as the game's text."""
        c = Circuit(parts, name="settled")
        self.assertEqual({cell: str(state)
                          for cell, state in c.blocks.items()}, expected)
        return c

    def test_fences_panes_and_bars_join_over_the_circuit_alone(self):
        fence = "minecraft:oak_fence[east={},north=false,south={}," \
                "waterlogged=false,west={}]"
        self.settles([Part.block((0, 0, 0), "minecraft:oak_fence"),
                      Part.block((1, 0, 0), "minecraft:oak_fence"),
                      Part.block((3, 0, 0), "minecraft:oak_fence"),
                      glass((3, 0, 1))], {
            (0, 0, 0): fence.format("true", "false", "false"),
            (1, 0, 0): fence.format("false", "false", "true"),
            (3, 0, 0): fence.format("false", "true", "false"),
            (3, 0, 1): "minecraft:glass",
        })
        self.settles([Part.block((0, 0, 0), "minecraft:glass_pane"),
                      Part.block((1, 0, 0), "minecraft:glass_pane"),
                      Part.block((0, 0, 1), "minecraft:iron_bars"),
                      Part.block((1, 0, 1), "minecraft:iron_bars")], {
            (0, 0, 0): "minecraft:glass_pane[east=true,north=false,south=true,"
                       "waterlogged=false,west=false]",
            (1, 0, 0): "minecraft:glass_pane[east=false,north=false,"
                       "south=true,waterlogged=false,west=true]",
            (0, 0, 1): "minecraft:iron_bars[east=true,north=true,south=false,"
                       "waterlogged=false,west=false]",
            (1, 0, 1): "minecraft:iron_bars[east=false,north=true,south=false,"
                       "waterlogged=false,west=true]",
        })

    def test_walls_run_tall_under_a_block_and_raise_a_post_at_an_end(self):
        wall = "minecraft:cobblestone_wall[east={},north=none,south=none," \
               "up={},waterlogged=false,west={}]"
        self.settles([Part.block((a, 0, 0), "minecraft:cobblestone_wall")
                      for a in range(3)]
                     + [Part.block((1, 1, 0), "minecraft:stone")], {
            (0, 0, 0): wall.format("low", "true", "none"),
            (1, 0, 0): wall.format("tall", "false", "tall"),
            (1, 1, 0): "minecraft:stone",
            (2, 0, 0): wall.format("none", "true", "low"),
        })
        gate = _found((1, 0, 0), "minecraft:oak_fence_gate[facing=south]")
        c = self.settles([Part.block((0, 0, 0), "minecraft:cobblestone_wall"),
                          gate,
                          Part.block((2, 0, 0),
                                     "minecraft:cobblestone_wall")], {
            (0, 0, 0): wall.format("low", "true", "none"),
            (1, 0, 0): "minecraft:oak_fence_gate[facing=south,in_wall=true,"
                       "open=false,powered=false]",
            (2, 0, 0): wall.format("none", "true", "low"),
        })
        self.assertIn(gate, c.parts,
                      "the part keeps the state it was made with")

    def test_stairs_turn_corners_and_a_connector_reads_them_settled(self):
        stairs = "minecraft:oak_stairs[facing={},half=bottom,shape={}," \
                 "waterlogged=false]"

        def stair(cell, facing):
            return Part.block(cell, f"minecraft:oak_stairs[facing={facing}]")

        self.settles([stair((0, 0, 0), "north"), stair((0, 0, -1), "east")], {
            (0, 0, 0): stairs.format("north", "outer_right"),
            (0, 0, -1): stairs.format("east", "straight"),
        })
        # The fence is reached before the stair east of it, which turns an
        # inner corner and so shows it a full west side: the fence joins it
        # only in a second pass, as a second connect_blocks would join it.
        c = self.settles([Part.block((-1, 0, 0), "minecraft:oak_fence"),
                          stair((0, 0, 0), "north"),
                          stair((0, 0, 1), "west")], {
            (-1, 0, 0): "minecraft:oak_fence[east=true,north=false,"
                        "south=false,waterlogged=false,west=false]",
            (0, 0, 0): stairs.format("north", "inner_left"),
            (0, 0, 1): stairs.format("west", "straight"),
        })
        self.assertEqual(c.parts[0].cells[(-1, 0, 0)],
                         BlockState.parse("minecraft:oak_fence[east=false,"
                                          "north=false,south=false,"
                                          "waterlogged=false,west=false]"),
                         "a part keeps what it wrote; the circuit settles it")

    def test_a_shape_reads_only_the_circuit(self):
        # Alone, a fence is a post and a wall a post with no arms, however
        # the world beside it will stand: the world is the writer's to judge.
        self.settles([Part.block((0, 0, 0), "minecraft:oak_fence"),
                      Part.block((0, 0, 3), "minecraft:cobblestone_wall")], {
            (0, 0, 0): "minecraft:oak_fence[east=false,north=false,"
                       "south=false,waterlogged=false,west=false]",
            (0, 0, 3): "minecraft:cobblestone_wall[east=none,north=none,"
                       "south=none,up=true,waterlogged=false,west=none]",
        })


#: A dust written out, its four sides and power as the game's text has them.
def wire(north: str, south: str, east: str, west: str, power: int = 0) -> str:
    return (f"minecraft:redstone_wire[east={east},north={north},"
            f"power={power},south={south},west={west}]")


DOT = wire("none", "none", "none", "none")
CROSS = wire("side", "side", "side", "side")
ALONG_X = wire("none", "none", "side", "side")
ALONG_Z = wire("side", "side", "none", "none")


class SettlementTests(MachineSceneCase):
    """What a circuit settles over itself alone: the connection shapes, held
    to the lower tier's own pass over a world the same cells are set into
    one by one, and the dust, its sides and power written out as the game
    derives them."""

    def settled(self, parts, name="settled") -> dict:
        """The circuit of ``parts``, its cells as the game's text."""
        c = Circuit(parts, name=name)
        return {cell: str(state) for cell, state in c.blocks.items()}

    # -- connection shapes, against the world's own pass ---------------------

    def test_shapes_are_what_connect_blocks_makes_of_the_same_cells(self):
        """A wall course under a block and round a corner, a fence run
        beside glass and a fence of another family, panes and iron bars and
        a wall that joins them, and an L of stairs with fences at its ends:
        every shape the circuit settles is what ``connect_blocks`` writes
        over the same cells set into a world one by one, run until it
        changes nothing."""
        def stair(cell, facing, half="bottom"):
            return Part.block(cell, f"minecraft:oak_stairs[facing={facing},"
                                    f"half={half}]")

        def block(cell, name):
            return Part.block(cell, f"minecraft:{name}")

        parts = (
            [block((a, 0, 0), "cobblestone_wall") for a in range(3)]
            + [block((1, 1, 0), "stone"), block((2, 0, 1), "cobblestone_wall"),
               block((2, 0, 2), "cobblestone_wall")]
            + [block((a, 0, 4), "oak_fence") for a in range(3)]
            + [glass((3, 0, 4)), block((1, 0, 5), "nether_brick_fence"),
               block((1, 0, 6), "nether_brick_fence")]
            + [block((0, 0, 8), "glass_pane"), block((1, 0, 8), "glass_pane"),
               block((2, 0, 8), "iron_bars"), block((3, 0, 8), "iron_bars"),
               block((0, 0, 9), "cobblestone_wall"),
               block((0, 1, 9), "cobblestone_wall")]
            # A run facing north turning south into a leg facing east: an
            # outer corner where a stair stands in front of the run's west
            # end, an inner one where the leg stands behind its east end.
            + [stair((6, 0, -1), "east"), stair((6, 0, 0), "north"),
               stair((7, 0, 0), "north"), stair((8, 0, 0), "north"),
               stair((8, 0, 1), "east"), stair((8, 0, 2), "east"),
               stair((6, 0, 1), "west", "top"),
               block((5, 0, 0), "oak_fence"), block((9, 0, 2), "oak_fence"),
               block((6, 0, 2), "oak_fence")])
        c = Circuit(parts, name="shapes")
        directory, save = self.scene()
        placed = c.at(2, 69, 3)
        for part in c.parts:
            for cell, state in part.cells.items():
                self.assertTrue(save.set_block(*placed.world_cell(cell), state))
        low, high = placed.box()
        low = tuple(value - 1 for value in low)
        high = tuple(value + 1 for value in high)
        for _ in range(4):
            if save.connect_blocks(low, high).total_updated == 0:
                break
        else:
            self.fail("connect_blocks did not settle in four passes")
        expected = placed.world_cells()
        found = {cell: save.get_block(*cell).canonical() for cell in expected}
        self.assertEqual(found, expected)
        # Not vacuous: the pass changed what the parts wrote.
        written = {placed.world_cell(cell): state for part in c.parts
                   for cell, state in part.cells.items()}
        self.assertGreaterEqual(sum(written[cell] != expected[cell]
                                    for cell in expected), 12)
        shapes = {str(state).split("[")[0] for cell, state in expected.items()
                  if written[cell] != state}
        self.assertEqual(shapes, {"minecraft:cobblestone_wall",
                                  "minecraft:oak_fence",
                                  "minecraft:nether_brick_fence",
                                  "minecraft:glass_pane", "minecraft:iron_bars",
                                  "minecraft:oak_stairs"})

    # -- dust: its sides, the game's rule written out ------------------------

    def test_a_lone_dust_is_a_cross_and_a_dot_stays_a_dot(self):
        self.assertEqual(self.settled([stone((0, -1, 0)), Part.dust((0, 0, 0))]),
                         {(0, -1, 0): "minecraft:smooth_stone",
                          (0, 0, 0): CROSS})
        self.assertEqual(
            self.settled([stone((0, -1, 0)), Part.dust((0, 0, 0), dot=True)]),
            {(0, -1, 0): "minecraft:smooth_stone", (0, 0, 0): DOT})
        # A lamp beside it joins nothing: a dot there stays a dot.
        self.assertEqual(
            self.settled([stone((0, -1, 0)), Part.dust((0, 0, 0), dot=True),
                          Part.lamp((1, 0, 0))])[(0, 0, 0)], DOT)

    def test_a_line_a_corner_and_a_t(self):
        floor = [stone((a, -1, o)) for a in range(-1, 2) for o in range(2)]
        line = self.settled(floor + [Part.dust((a, 0, 0)) for a in (-1, 0, 1)])
        for a in (-1, 0, 1):
            self.assertEqual(line[(a, 0, 0)], ALONG_X, a)
        corner = self.settled(floor + [Part.dust((0, 0, 0)),
                                       Part.dust((1, 0, 0)),
                                       Part.dust((0, 0, 1))])
        self.assertEqual(corner[(0, 0, 0)], wire("none", "side", "side",
                                                 "none"))
        self.assertEqual(corner[(1, 0, 0)], ALONG_X)
        self.assertEqual(corner[(0, 0, 1)], ALONG_Z)
        tee = self.settled(floor + [Part.dust((-1, 0, 0)), Part.dust((0, 0, 0)),
                                    Part.dust((1, 0, 0)), Part.dust((0, 0, 1))])
        self.assertEqual(tee[(0, 0, 0)], wire("none", "side", "side", "side"))
        self.assertEqual(tee[(-1, 0, 0)], ALONG_X)
        self.assertEqual(tee[(1, 0, 0)], ALONG_X)
        self.assertEqual(tee[(0, 0, 1)], ALONG_Z)

    def test_dust_joins_a_lever_and_a_repeater_along_its_axis(self):
        found = self.settled([stone((a, -1, 0)) for a in range(4)]
                             + [stone((1, -1, 1))]
                             + [Part.lever((0, 0, 0), on="down"),
                                Part.dust((1, 0, 0)),
                                Part.repeater((2, 0, 0), toward="east"),
                                Part.lamp((3, 0, 0)),
                                Part.dust((1, 0, 1)),
                                Part.lamp((2, 0, 1))])
        self.assertEqual(found[(1, 0, 0)], wire("none", "side", "side",
                                                "side"))
        # Joined north only, it runs straight on: dust joins no lamp, so
        # the lamp beside it is no side of it.
        self.assertEqual(found[(1, 0, 1)], ALONG_Z)

    def test_a_climb_and_a_climb_a_conductor_above_cuts(self):
        climb = self.settled([stone((0, -1, 0)), stone((1, 0, 0)),
                              Part.dust((0, 0, 0)), Part.dust((1, 1, 0))])
        self.assertEqual(climb[(0, 0, 0)], wire("none", "none", "up", "side"))
        self.assertEqual(climb[(1, 1, 0)], ALONG_X,
                         "the dust on top reaches down to the dust below")
        # A climb over glass: glass conducts nothing, so the dust climbs it
        # and the dust on top reaches back down past it.
        glassy = self.settled([stone((0, -1, 0)), glass((1, 0, 0)),
                               Part.dust((0, 0, 0)), Part.dust((1, 1, 0))])
        self.assertEqual(glassy[(0, 0, 0)], climb[(0, 0, 0)])
        self.assertEqual(glassy[(1, 1, 0)], climb[(1, 1, 0)])
        # A conductor over the lower dust cuts the climb: neither dust joins
        # anything, so each stays the cross it was made.
        cut = self.settled([stone((0, -1, 0)), stone((1, 0, 0)),
                            stone((0, 1, 0)), Part.dust((0, 0, 0)),
                            Part.dust((1, 1, 0))])
        self.assertEqual(cut[(0, 0, 0)], CROSS)
        self.assertEqual(cut[(1, 1, 0)], CROSS)

    # -- dust: its power -----------------------------------------------------

    def test_power_runs_down_a_line_from_a_lit_torch(self):
        found = self.settled([stone((a, -1, 0)) for a in range(-1, 5)]
                             + [Part.torch((-1, 0, 0), on="down")]
                             + [Part.dust((a, 0, 0)) for a in range(5)])
        self.assertEqual([found[(a, 0, 0)] for a in range(5)],
                         [wire("none", "none", "side", "side", power)
                          for power in (15, 14, 13, 12, 11)])
        dark = self.settled([stone((a, -1, 0)) for a in range(-1, 2)]
                            + [Part.torch((-1, 0, 0), on="down", lit=False),
                               Part.dust((0, 0, 0)), Part.dust((1, 0, 0))])
        self.assertEqual([dark[(a, 0, 0)] for a in range(2)],
                         [ALONG_X, ALONG_X],
                         "a torch declared unlit gives nothing")

    def test_power_from_a_declared_lever_climbs_onto_glass(self):
        on = self.settled([stone((a, -1, 0)) for a in range(3)]
                          + [Part.lever((0, 0, 0), on="down", powered=True),
                             Part.dust((1, 0, 0)), Part.dust((2, 0, 0)),
                             glass((3, 0, 0)), Part.dust((3, 1, 0)),
                             stone((4, 0, 0)), Part.dust((4, 1, 0))])
        self.assertEqual(on[(0, 0, 0)], "minecraft:lever[face=floor,"
                                        "facing=north,powered=true]",
                         "a rest value stays as declared")
        self.assertEqual(on[(1, 0, 0)], wire("none", "none", "side", "side", 15))
        self.assertEqual(on[(2, 0, 0)], wire("none", "none", "up", "side", 14))
        self.assertEqual(on[(3, 1, 0)], wire("none", "none", "side", "side", 13))
        self.assertEqual(on[(4, 1, 0)], wire("none", "none", "side", "side", 12))

    def test_a_settled_circuit_is_its_own_fixed_point(self):
        """``settle_wires`` keeps the sides ``wire_sides`` gave, and each
        settled dust is what the rule derives again over the settled
        circuit: its four sides from the settled cells, its power as the
        one fixed point."""
        from heaton_voxel.craft._plan import PlanView
        from heaton_voxel.craft.redstone import settle_wires, wire_sides

        c = Circuit([stone((a, -1, o)) for a in range(-1, 4) for o in range(2)]
                    + [Part.torch((-1, 0, 0), on="down"),
                       Part.dust((0, 0, 0)), Part.dust((1, 0, 0)),
                       Part.dust((1, 0, 1)), stone((2, 0, 0)),
                       Part.dust((2, 1, 0)), Part.dust((3, 0, 1),
                                                       dot=True),
                       Part.lamp((3, 0, 0))], name="fixed")
        self.assertEqual(c.wire_cells, ((0, 0, 0), (1, 0, 0), (1, 0, 1),
                                        (2, 1, 0), (3, 0, 1)))
        view = PlanView.of(dict(c.blocks))
        for cell in c.wire_cells:
            again = wire_sides(view, cell)
            self.assertEqual({side: again.properties[side] for side in SIDES},
                             {side: c.blocks[cell].properties[side]
                              for side in SIDES}, cell)
        powers = settle_wires(view, c.wire_cells)
        self.assertEqual(powers, {cell: int(c.blocks[cell].properties["power"])
                                  for cell in c.wire_cells})
        self.assertEqual(powers[(0, 0, 0)], 15)
        self.assertEqual(c.blocks[(3, 0, 1)], BlockState.parse(DOT))

    # -- refusals ------------------------------------------------------------

    def test_a_dot_something_joins_is_refused_naming_the_joins(self):
        with self.assertRaises(NBTError) as caught:
            Circuit([stone((a, -1, 0)) for a in range(3)]
                    + [Part.dust((0, 0, 0)), Part.dust((1, 0, 0), dot=True),
                       Part.dust((2, 0, 0))], name="x")
        self.assertIn("circuit 'x' holds a dot at (1, 0, 0), and the wire rule "
                      "joins it east and west: a dot is a dust nothing joins, "
                      "so drop dot=True", str(caught.exception))
        with self.assertRaises(NBTError) as caught:
            Circuit([stone((0, -1, 0)), stone((1, 0, 0)),
                     Part.dust((0, 0, 0), dot=True), Part.dust((1, 1, 0))],
                    name="x")
        self.assertIn("joins it east, climbing", str(caught.exception))
        with self.assertRaises(NBTError) as caught:
            Circuit([stone((0, -1, 0)), Part.dust((0, 0, 0), dot=True),
                     Part.lever((0, 0, 1), on="down")], name="x")
        self.assertIn("joins it south:", str(caught.exception))

    def test_a_dust_the_rule_cannot_settle_is_refused_with_its_reason(self):
        from heaton_voxel.craft import redstone

        unknown = redstone.Unknown("a cell nobody read")
        parts = [stone((0, -1, 0)), Part.dust((0, 0, 0))]
        with mock.patch.object(redstone, "wire_sides",
                               lambda view, cell: unknown):
            with self.assertRaises(NBTError) as caught:
                Circuit(parts, name="x")
        self.assertIn("circuit 'x' cannot settle the dust at (0, 0, 0): a cell "
                      "nobody read", str(caught.exception))
        with mock.patch.object(redstone, "settle_wires",
                               lambda view, cells: {(0, 0, 0): unknown}):
            with self.assertRaises(NBTError) as caught:
                Circuit(parts, name="x")
        self.assertIn("circuit 'x' cannot settle the power of the dust at "
                      "(0, 0, 0): a cell nobody read", str(caught.exception))

    def test_a_circuit_with_no_dust_never_asks_the_wire_rule(self):
        from heaton_voxel.craft import redstone

        def asked(*_):
            raise AssertionError("the wire rule was asked")

        with mock.patch.object(redstone, "wire_sides", asked), \
                mock.patch.object(redstone, "settle_wires", asked):
            c = Circuit(line_parts(), name="no dust")
        self.assertEqual(c.wire_cells, ())


def feeder(name: str = "a") -> Circuit:
    """A floor lever and a dust east of it, met by an out port facing east:
    its net ends at the port's cell."""
    return Circuit([stone((0, -1, 0)), stone((1, -1, 0)),
                    Part.lever((0, 0, 0), on="down"), Part.dust((1, 0, 0))],
                   name=name,
                   ports=[Port("out", (1, 0, 0), "east", "power_out")],
                   nets=[Net("drive", ((0, 0, 0),), ((1, 0, 0),))])


def fed(name: str = "b", *, dot: bool = False, net: bool = True) -> Circuit:
    """A dust met from the west by an in port, a lamp east of it: its net,
    if it has one, starts at the port's cell."""
    return Circuit([stone((2, -1, 0)), stone((3, -1, 0)),
                    Part.dust((2, 0, 0), dot=dot), Part.lamp((3, 0, 0))],
                   name=name,
                   ports=[Port("in", (2, 0, 0), "west", "power_in")],
                   nets=[Net("light", ((2, 0, 0),), ((3, 0, 0),))]
                   if net else [])


def relay(name: str = "relay") -> Circuit:
    """One repeater on its floor block, met from the west and meeting the
    east, its net from the in port's cell to the out port's."""
    return Circuit([stone((0, -1, 0)),
                    Part.repeater((0, 0, 0), toward="east")], name=name,
                   ports=[Port("in", (0, 0, 0), "west", "power_in"),
                          Port("out", (0, 0, 0), "east", "power_out")],
                   nets=[Net("pass", ((0, 0, 0),), ((0, 0, 0),))])


def handed() -> Circuit:
    """A circuit no mirror maps onto itself, holding what a mirror turns:
    a repeater, a stair corner, a wall torch, a floor lever's handle, a
    wall button, dust that turns a corner and climbs, casing, a hand port
    and its stand, a net and a volume."""
    return Circuit(
        [stone((a, -1, o), casing=True) for a in range(4) for o in range(3)]
        + [Part.lever((0, 0, 0), on="down", handle="east"),
           Part.dust((1, 0, 0)), Part.dust((1, 0, 1)),
           Part.repeater((1, 0, 2), toward="east"), Part.lamp((2, 0, 2)),
           stone((2, 0, 0)), Part.dust((2, 1, 0)),
           Part.torch((3, 0, 0), on="west"),
           Part.button((3, 0, 1), on="south", block="minecraft:oak_button"),
           Part.block((0, 0, 2), "minecraft:oak_stairs[facing=north]"),
           Part.block((0, 0, 1), "minecraft:oak_stairs[facing=east]")],
        name="handed",
        ports=[Port("pull", (0, 0, 0), "west", HAND, stand=(-1, -1, 0)),
               Port("lit", (2, 0, 2), "south", "power_out")],
        nets=[Net("light", ((0, 0, 0),), ((2, 0, 2),), level=3)],
        volume={(-1, 0, 0): "access", (0, 1, 0): "clear"})


class CompositionTests(unittest.TestCase):
    """A circuit composes, unplaced: moved, mirrored, joined, tiled and
    relabeled, each settled afresh."""

    def refused(self, error, call, *fragments):
        with self.assertRaises(error) as caught:
            call()
        for fragment in fragments:
            self.assertIn(fragment, str(caught.exception))
        return caught.exception

    # -- moved ---------------------------------------------------------------

    def test_moved_shifts_every_cell_and_keeps_the_digests(self):
        c = lamp_line()
        moved = c.moved(3, -2, 5)
        self.assertEqual(dict(moved.blocks), {
            (a + 3, u - 2, o + 5): state for (a, u, o), state in c.blocks.items()})
        self.assertEqual(moved.casing, {(a + 3, u - 2, o + 5)
                                        for a, u, o in c.casing})
        self.assertEqual(dict(moved.ports), {"pull": Port(
            "pull", (3, -2, 5), "north", HAND, stand=(3, -3, 4))})
        self.assertEqual(moved.nets, (Net("light", ((3, -2, 5),),
                                          ((5, -2, 5),)),))
        self.assertEqual(dict(moved.volume), {(3, -2, 4): "access"})
        self.assertEqual(moved.layout_digest(), c.layout_digest())
        self.assertEqual(moved.class_digest(), c.class_digest())
        self.assertEqual(moved.name, c.name)
        self.assertEqual(c.moved(), c)
        made = c._copy(provenance=Found("a schematic"))
        self.assertEqual(made.moved(1, 0, 0).provenance, Found("a schematic"))
        for shift in ((1.5, 0, 0), (True, 0, 0), ("1", 0, 0)):
            with self.subTest(shift=shift):
                self.refused(NBTError, lambda: c.moved(*shift),
                             "how far circuit 'lamp line' moves",
                             "three whole numbers")

    # -- mirrored ------------------------------------------------------------

    def test_mirrored_is_the_other_hand_settled(self):
        c = Circuit([stone((0, -1, 0)), stone((1, -1, 0)),
                     Part.repeater((0, 0, 0), toward="east"),
                     Part.lever((1, 0, 0), on="down", handle="east"),
                     Part.block((2, 0, 0), "minecraft:oak_stairs[facing=north]"),
                     Part.block((2, 0, -1), "minecraft:oak_stairs[facing=east]")],
                    name="m", ports=[Port("q", (0, 0, 0), "west", "power_out")],
                    volume={(0, 0, 1): "sweep"})
        m = c.mirrored()
        self.assertEqual({cell: str(state) for cell, state in m.blocks.items()}, {
            (-1, -1, 0): "minecraft:smooth_stone",
            (0, -1, 0): "minecraft:smooth_stone",
            (0, 0, 0): "minecraft:repeater[delay=1,facing=east,locked=false,"
                       "powered=false]",
            (-1, 0, 0): "minecraft:lever[face=floor,facing=west,"
                        "powered=false]",
            (-2, 0, 0): "minecraft:oak_stairs[facing=north,half=bottom,"
                        "shape=outer_left,waterlogged=false]",
            (-2, 0, -1): "minecraft:oak_stairs[facing=west,half=bottom,"
                         "shape=straight,waterlogged=false]",
        })
        self.assertEqual(c.blocks[(2, 0, 0)].properties["shape"], "outer_right")
        self.assertIn(Part.repeater((0, 0, 0), toward="west"), m.parts)
        self.assertIn(Part.lever((-1, 0, 0), on="down", handle="west"), m.parts)
        self.assertEqual(dict(m.ports), {"q": Port("q", (0, 0, 0), "east",
                                                   "power_out")})
        self.assertEqual(dict(m.volume), {(0, 0, 1): "sweep"})
        self.assertEqual(m.mirrored(), c)

    def test_mirrored_and_placed_is_placed_by_the_other_hand(self):
        c = handed()
        m = c.mirrored()
        self.assertEqual(m.casing, {(-a, u, o) for a, u, o in c.casing})
        for facing, mirrored in FRAMES:
            with self.subTest(facing=facing, mirrored=mirrored):
                frame = Frame((5, 60, -7), facing, mirrored=mirrored)
                other = Frame((5, 60, -7), facing, mirrored=not mirrored)
                one, two = m.turned(frame), c.turned(other)
                self.assertEqual(one.world_cells(), two.world_cells())
                self.assertEqual(one.world_ports(), two.world_ports())
                self.assertEqual(one.world_nets(), two.world_nets())
                self.assertEqual(one.world_volume(), two.world_volume())
                self.assertEqual(one.placed_digest(), two.placed_digest())
        self.assertNotEqual(m.layout_digest(), c.layout_digest())
        self.assertEqual(m.mirrored(), c)

    def test_how_it_was_made_is_mirrored_with_it(self):
        found = lamp_line()._copy(provenance=Found("a schematic"))
        self.assertEqual(found.mirrored().provenance, Found("a schematic"))
        self.assertIsNone(lamp_line().mirrored().provenance)
        joined = feeder().joined(fed(), connect={"out": "in"})
        self.assertEqual(joined.mirrored().provenance, Joined(
            (feeder().mirrored(), fed().mirrored()), (("out", "in"),)))
        tiled = relay().tiled(2, (1, 0, 0), chain={"out": "in"})
        self.assertEqual(tiled.mirrored().provenance,
                         Tiled(relay().mirrored(), 2, (-1, 0, 0),
                               (("out", "in"),)))

    # -- joined --------------------------------------------------------------

    def test_joined_meets_ports_and_merges_their_nets(self):
        a, b = feeder(), fed()
        j = a.joined(b, connect={"out": "in"})
        self.assertEqual(j.name, "a + b")
        self.assertEqual(dict(j.ports), {}, "met ports leave")
        self.assertEqual(j.nets, (Net("drive", ((0, 0, 0),),
                                      ((1, 0, 0), (3, 0, 0))),),
                         "one net, from the lever to both sinks")
        self.assertEqual(j.provenance, Joined((a, b), (("out", "in"),)))
        self.assertEqual(set(j.blocks), set(a.blocks) | set(b.blocks))
        # The dust at the seam joins as the game would join it: alone, b's
        # dust joins nothing and is a cross; joined, it runs on from a's.
        self.assertEqual(str(b.blocks[(2, 0, 0)]), CROSS)
        self.assertEqual(str(j.blocks[(1, 0, 0)]), ALONG_X)
        self.assertEqual(str(j.blocks[(2, 0, 0)]), ALONG_X)
        self.assertIn("joined from 2 circuits: 'a' and 'b'", j.describe())
        self.assertEqual(a.joined(b, connect={"out": "in"}, name="lamp").name,
                         "lamp")

    def test_a_net_on_the_out_side_alone_is_kept_and_on_the_in_side_refused(self):
        j = feeder().joined(fed(net=False), connect={"out": "in"})
        self.assertEqual(j.nets, (Net("drive", ((0, 0, 0),), ((1, 0, 0),)),))
        bare = Circuit([stone((0, -1, 0)), Part.dust((1, 0, 0)),
                        stone((1, -1, 0)), Part.lever((0, 0, 0), on="down")],
                       name="bare",
                       ports=[Port("out", (1, 0, 0), "east", "power_out")])
        self.refused(NBTError, lambda: bare.joined(fed(), connect={"out": "in"}),
                     "port 'in' feeds net 'light', and the port 'out' it meets "
                     "is on no net: declare a net on the out side, or connect "
                     "nothing")
        neither = bare.joined(fed(net=False), connect={"out": "in"})
        self.assertEqual(neither.nets, ())
        self.assertEqual(dict(neither.ports), {})

    def test_levels_merge_to_the_larger_and_a_chain_merges_on(self):
        a = feeder()
        a = Circuit(a.parts, name="a", ports=a.ports.values(),
                    nets=[a.nets[0]._replace(level=4)])
        b = fed()
        b = Circuit(b.parts, name="b", ports=b.ports.values(),
                    nets=[b.nets[0]._replace(level=9)])
        self.assertEqual(a.joined(b, connect={"out": "in"}).nets[0].level, 9)
        chained = relay().tiled(3, (1, 0, 0), chain={"out": "in"})
        self.assertEqual(chained.nets, (Net(
            "pass[0]", ((0, 0, 0),), ((0, 0, 0), (1, 0, 0), (2, 0, 0))),))

    def test_volumes_join_and_a_cell_two_keep_clear_keeps_the_earlier_kind(self):
        a = lamp_line(volume={(0, 0, -1): "access", (1, 0, -1): "clear"})
        b = Circuit([stone((5, -1, 0))], name="b",
                    volume={(0, 0, -1): "sweep", (1, 0, -1): "spawn",
                            (5, 0, 0): "drop"})
        j = a.joined(b)
        self.assertEqual(dict(j.volume), {(0, 0, -1): "sweep",
                                          (1, 0, -1): "spawn",
                                          (5, 0, 0): "drop"})
        self.assertEqual(j.ports["pull"], PULL)
        self.assertEqual(j.nets, (LIGHT,))
        # Joined the other way round, the member holding the earlier kind
        # comes first: the kind is the earlier one, not the last member's.
        self.assertEqual(dict(b.joined(a).volume), dict(j.volume))
        # A third member's flow, earlier than spawn and later than sweep,
        # wins one cell wherever it is listed and the other nowhere.
        c = Circuit([stone((7, -1, 0))], name="c",
                    volume={(0, 0, -1): "clear", (1, 0, -1): "flow"})
        three = {(0, 0, -1): "sweep", (1, 0, -1): "flow", (5, 0, 0): "drop"}
        for order in ((a, b, c), (c, b, a), (b, c, a), (c, a, b)):
            with self.subTest(order=[member.name for member in order]):
                self.assertEqual(
                    dict(order[0].joined(*order[1:]).volume), three)
        self.assertEqual(dict(c.joined(a).volume),
                         {(0, 0, -1): "access", (1, 0, -1): "flow"})

    def test_identical_cells_merge_across_members(self):
        a = Circuit([stone((0, -1, 0), casing=True), Part.lamp((0, 0, 0))],
                    name="a")
        b = Circuit([stone((0, -1, 0), casing=True), stone((1, -1, 0))],
                    name="b")
        j = a.joined(b)
        self.assertEqual(len(j), 3)
        self.assertEqual(j.casing, {(0, -1, 0)})
        c = Circuit([stone((0, -1, 0))], name="c")
        self.assertEqual(a.joined(c).casing, frozenset(),
                         "casing only where every part says so")

    def test_joined_refusals(self):
        a, b = feeder(), fed()
        self.refused(TypeError, lambda: a.joined("b"),
                     "joined with other Circuit values", "'b' is not one")
        self.refused(NBTError, lambda: a.joined(b.at(0, 63, 0)),
                     "compose before placing: circuit 'b' is placed by "
                     "Frame((0, 63, 0), 'south')")
        self.refused(NBTError, lambda: a.joined(
            Circuit([glass((1, 0, 0))], name="g")),
            "circuit 'a + g' puts two things in (1, 0, 0): Part.dust((1, 0, 0)) "
            "of 'a' and Part.block((1, 0, 0), 'minecraft:glass') of 'g'")
        self.refused(NBTError, lambda: a.joined(
            Circuit([stone((7, -1, 0))], name="v", volume={(0, 0, 0): "sweep"})),
            "circuit 'a + v' cannot be made: 'a' puts a lever at (0, 0, 0), "
            "which 'v' keeps clear for sweep")
        self.refused(NBTError, lambda: a.joined(feeder("c").moved(0, 0, 4)),
                     "would hold two ports named 'out', of 'a' and of 'c': "
                     "rename one with relabeled()")
        renamed = feeder("c").moved(0, 0, 4).relabeled(ports={"out": "o2"})
        self.refused(NBTError, lambda: a.joined(renamed),
                     "would hold two nets named 'drive', of 'a' and of 'c': "
                     "rename one with relabeled()")
        self.refused(NBTError, lambda: a.joined(b, connect=[("out", "in")]),
                     "connect is a mapping of out ports to the in ports")
        self.refused(NBTError, lambda: a.joined(b, connect={"out": "nope"}),
                     "connect names port 'nope', which no member of circuit "
                     "'a + b' has")
        self.refused(NBTError, lambda: a.joined(b, connect={"in": "out"}),
                     "connect meets port 'in' to port 'out', and 'in' is a "
                     "power_in port")
        items = Circuit(fed().parts, name="b",
                        ports=[Port("in", (2, 0, 0), "west", "item_in")])
        self.refused(NBTError, lambda: a.joined(items, connect={"out": "in"}),
                     "port 'out' gives power_out and port 'in' takes item_in")
        far = fed().moved(0, 0, 1)
        self.refused(NBTError, lambda: a.joined(far, connect={"out": "in"}),
                     "port 'out' is at (1, 0, 0) facing east and port 'in' at "
                     "(2, 0, 1) facing west: ports meet face to face in "
                     "adjacent cells")
        backward = Circuit(fed().parts, name="b",
                           ports=[Port("in", (2, 0, 0), "north", "power_in")])
        self.refused(NBTError, lambda: a.joined(backward, connect={"out": "in"}),
                     "facing north: ports meet face to face")
        twice = Circuit(feeder().parts, name="a",
                        ports=[Port("out", (1, 0, 0), "east", "power_out"),
                               Port("up", (1, 0, 0), "up", "power_out")])
        self.refused(NBTError, lambda: twice.joined(
            fed(), connect={"out": "in", "up": "in"}),
            "port 'in' is met twice, by 'out' and 'up'")

    def test_nets_a_meeting_cannot_tell_apart_are_refused(self):
        two = Circuit(feeder().parts, name="a", ports=feeder().ports.values(),
                      nets=[Net("drive", ((0, 0, 0),), ((1, 0, 0),)),
                            Net("also", ((0, 0, 0),), ((1, 0, 0),))])
        self.refused(NBTError, lambda: two.joined(fed(), connect={"out": "in"}),
                     "nets 'also' and 'drive' all end at (1, 0, 0)",
                     "give each its own port")

    def test_a_dot_a_seam_joins_is_refused(self):
        self.assertEqual(str(fed(dot=True).blocks[(2, 0, 0)]), DOT,
                         "alone, nothing joins it")
        self.refused(NBTError,
                     lambda: feeder().joined(fed(dot=True), connect={"out": "in"}),
                     "circuit 'a + b' holds a dot at (2, 0, 0), and the wire "
                     "rule joins it west: a dot is a dust nothing joins")

    def test_an_unmet_port_facing_into_another_member_is_refused(self):
        self.refused(NBTError, lambda: feeder().joined(fed()),
                     "port 'out' faces east into (2, 0, 0), which the circuit "
                     "holds: a port faces out of it")

    # -- tiled ---------------------------------------------------------------

    def test_tiled_copies_rename_and_chain(self):
        unit = relay()
        t = unit.tiled(3, (1, 0, 0), chain={"out": "in"})
        self.assertEqual(t.name, "relay x3")
        self.assertEqual({cell: str(state) for cell, state in t.blocks.items()},
                         {**{(k, -1, 0): "minecraft:smooth_stone"
                             for k in range(3)},
                          **{(k, 0, 0): "minecraft:repeater[delay=1,"
                                        "facing=west,locked=false,"
                                        "powered=false]" for k in range(3)}})
        self.assertEqual(dict(t.ports), {
            "in[0]": Port("in[0]", (0, 0, 0), "west", "power_in"),
            "out[2]": Port("out[2]", (2, 0, 0), "east", "power_out")})
        self.assertEqual(t.provenance, Tiled(unit, 3, (1, 0, 0),
                                             (("out", "in"),)))
        self.assertIn("'relay' tiled 3 times, step (1, 0, 0)", t.describe())
        self.assertEqual(unit.tiled(3, (1, 0, 0), chain={"out": "in"},
                                    name="row").name, "row")
        loose = unit.tiled(2, (0, 0, 2))
        self.assertEqual(sorted(loose.ports), ["in[0]", "in[1]", "out[0]",
                                               "out[1]"])
        self.assertEqual([net.name for net in loose.nets], ["pass[0]",
                                                            "pass[1]"])
        self.assertEqual(loose.nets[1], Net("pass[1]", ((0, 0, 2),),
                                            ((0, 0, 2),)))

    def test_one_tile_is_the_unit(self):
        unit = relay()
        one = unit.tiled(1, (1, 0, 0), chain={"out": "in"})
        self.assertEqual(one.layout_digest(), unit.layout_digest())
        self.assertEqual(dict(one.blocks), dict(unit.blocks))
        self.assertEqual(sorted(one.ports), ["in[0]", "out[0]"])
        self.assertEqual(one.provenance, Tiled(unit, 1, (1, 0, 0),
                                               (("out", "in"),)))

    def test_tiles_that_overlap_merge_alike_and_refuse_unlike(self):
        floor = Circuit([stone((0, -1, 0)), stone((1, -1, 0)),
                         Part.lamp((0, 0, 0))], name="u")
        self.assertEqual(len(floor.tiled(3, (1, 0, 0))), 7)
        clash = Circuit([Part.repeater((0, 0, 0), toward="east"),
                         Part.lamp((1, 0, 0))], name="u")
        self.refused(NBTError, lambda: clash.tiled(2, (1, 0, 0)),
                     "circuit 'u x2' puts two things in (1, 0, 0): "
                     "Part.lamp((1, 0, 0)) of 'u[0]' and Part.repeater((1, 0, "
                     "0), toward='east', delay=1) of 'u[1]'")

    def test_tiled_refusals(self):
        unit = relay()
        for count in (0, -1, True, 1.5, "2"):
            with self.subTest(count=count):
                self.refused(NBTError, lambda: unit.tiled(count, (1, 0, 0)),
                             "circuit 'relay' is tiled a whole number of "
                             "times, 1 or more")
        self.refused(NBTError, lambda: unit.tiled(2, (0, 0, 0)),
                     "(0, 0, 0) moves none")
        self.refused(NBTError, lambda: unit.tiled(2, (1, 0)),
                     "the step circuit 'relay' is tiled by",
                     "three whole numbers")
        self.refused(NBTError, lambda: unit.tiled(2, (1, 0, 0),
                                                  chain={"out": "nope"}),
                     "the chain names port 'nope', which circuit 'relay' "
                     "does not have")
        self.refused(NBTError, lambda: unit.tiled(1, (1, 0, 0),
                                                  chain={"nope": "in"}),
                     "the chain names port 'nope'")
        self.refused(NBTError, lambda: unit.tiled(2, (1, 0, 0),
                                                  chain=[("out", "in")]),
                     "the chain of circuit 'relay' is a mapping")
        self.refused(NBTError, lambda: unit.tiled(2, (2, 0, 0),
                                                  chain={"out": "in"}),
                     "port 'out[0]' is at (0, 0, 0) facing east and port "
                     "'in[1]' at (2, 0, 0) facing west: ports meet face to "
                     "face in adjacent cells")

    # -- relabeled -----------------------------------------------------------

    def test_relabeled_renames_ports_and_nets(self):
        c = lamp_line()._copy(provenance=Found("a schematic"))
        r = c.relabeled(ports={"pull": "handle"}, nets={"light": "glow"})
        self.assertEqual(dict(r.ports), {"handle": PULL._replace(name="handle")})
        self.assertEqual(r.nets, (LIGHT._replace(name="glow"),))
        self.assertEqual(dict(r.blocks), dict(c.blocks))
        self.assertEqual(r.layout_digest(), c.layout_digest())
        self.assertEqual(r.provenance, Found("a schematic"))
        self.assertEqual(c.relabeled(), c)
        two = lamp_line(ports=[PULL, Port("out", (2, 0, 0), "east",
                                          "power_out")])
        swapped = two.relabeled(ports={"pull": "out", "out": "pull"})
        self.assertEqual(swapped.ports["out"].cell, (0, 0, 0))
        self.assertEqual(swapped.ports["pull"].cell, (2, 0, 0))

    def test_relabeled_refusals(self):
        two = lamp_line(ports=[PULL, Port("out", (2, 0, 0), "east",
                                          "power_out")])
        self.refused(NBTError, lambda: two.relabeled(ports={"nope": "x"}),
                     "circuit 'lamp line' has no port 'nope' to rename: its "
                     "ports are 'out' and 'pull'")
        self.refused(NBTError, lambda: two.relabeled(nets={"nope": "x"}),
                     "has no net 'nope' to rename")
        self.refused(NBTError, lambda: two.relabeled(
            ports={"pull": "x", "out": "x"}),
            "renames ports 'pull' and 'out' both to 'x'")
        self.refused(NBTError, lambda: two.relabeled(ports={"pull": "out"}),
                     "renames port 'pull' to 'out', which another port of it "
                     "is named")
        self.refused(NBTError, lambda: two.relabeled(ports={"pull": ""}),
                     "named by a non-empty string")
        self.refused(NBTError, lambda: two.relabeled(ports=[("pull", "x")]),
                     "the port renames of circuit 'lamp line' are a mapping")

    # -- placed --------------------------------------------------------------

    def test_a_placed_circuit_composes_nothing(self):
        placed = lamp_line().at(4, 63, 4)
        for call in (placed.mirrored, lambda: placed.moved(1, 0, 0),
                     lambda: placed.joined(fed()),
                     lambda: placed.tiled(2, (0, 0, 3)),
                     lambda: placed.relabeled(ports={"pull": "p"})):
            with self.subTest(call=call):
                self.refused(NBTError, call,
                             "compose before placing: circuit 'lamp line' is "
                             "placed by Frame((4, 63, 4), 'south')")


AIR = BlockState("minecraft:air")
VOID = BlockState("minecraft:structure_void")


def cells_of(schematic) -> dict:
    """Every cell of a schematic, ``{(x, y, z): BlockState}``."""
    width, height, length = schematic.size
    return {(x, y, z): schematic.get_block(x, y, z) for y in range(height)
            for z in range(length) for x in range(width)}


def stand(identity: str, pos) -> TagCompound:
    """An entity as a schematic holds one, ``pos`` from its low corner."""
    return TagCompound({
        "id": TagString(identity),
        "Pos": TagList([TagDouble(float(v)) for v in pos], TAG_DOUBLE)})


def intent(c: Circuit) -> tuple:
    """Every field of a circuit but how it was made, as one value."""
    return (c.name, dict(c.blocks), c.casing, dict(c.ports), c.nets,
            dict(c.volume), c.frame)


class SchematicTests(MachineSceneCase):
    """A circuit as a schematic: its box, offset, order and volume, and the
    intent its metadata carries."""

    def test_the_box_holds_cells_volume_and_voids(self):
        c = lamp_line()
        s = c.to_schematic(5023)
        self.assertEqual((s.size, s.offset, s.data_version),
                         ((3, 2, 2), (0, 0, -1), 5023))
        expected = {}
        for x in range(3):
            for y in range(2):
                for z in range(2):
                    local = (x, y - 1, z - 1)
                    expected[(x, y, z)] = (c.blocks.get(local)
                                           or (AIR if local in c.volume
                                               else VOID))
        self.assertEqual(cells_of(s), expected)
        self.assertEqual(cells_of(c.to_schematic(5023, void=True)),
                         {**expected, (0, 1, 0): VOID},
                         "void=True leaves the volume a void too")
        # Set in (y, z, x) order: the palette is the layout's alone.
        self.assertEqual(s.palette, [AIR, VOID, c.blocks[(0, -1, 0)],
                                     c.blocks[(0, 0, 0)], c.blocks[(1, 0, 0)],
                                     c.blocks[(2, 0, 0)]])

    def test_two_equal_circuits_are_one_file(self):
        directory = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, directory, ignore_errors=True)
        one = lamp_line()
        two = Circuit(list(reversed(line_parts())), name="lamp line",
                      ports=[PULL], nets=[LIGHT],
                      volume={(0, 0, -1): "access"})
        self.assertEqual(one, two)
        files = []
        for k, c in enumerate((one, two)):
            path = os.path.join(directory, f"{k}.schem")
            c.to_schematic(5023).save(path)
            with open(path, "rb") as handle:
                files.append(handle.read())
        self.assertTrue(files[0] == files[1], "the same bytes, written here")

    def test_the_stamp_route_lands_what_at_places(self):
        directory, save = self.scene()
        for name, at in (("dust shapes", (4, 63, 6)),
                         ("garden corner", (20, 63, 20)),
                         ("torch inverter", (5, 63, 30))):
            with self.subTest(name=name):
                c = SAMPLES[name]
                placed = c.at(*at)
                s = c.to_schematic(5023)
                low = tuple(a + o for a, o in zip(at, s.offset))
                box = [(low[0] + x, low[1] + y, low[2] + z)
                       for (x, y, z) in cells_of(s)]
                before = {cell: save.get_block(*cell) for cell in box}
                Builder(save).stamp(s, at)
                cells, volume = placed.world_cells(), placed.world_volume()
                self.assertTrue(set(cells) | set(volume) <= set(box))
                for cell in box:
                    found = save.get_block(*cell)
                    if cell in cells:
                        self.assertEqual(found.canonical(), cells[cell], cell)
                    elif cell in volume:
                        self.assertEqual(found, AIR, cell)
                    else:
                        self.assertEqual(found, before[cell], cell)

    def test_a_placed_circuits_schematic_is_its_layout_as_placed(self):
        frame = Frame((10, 64, -3), "west", mirrored=True)
        placed = SAMPLES["torch inverter"].turned(frame)
        s = placed.to_schematic(5023)
        (x0, y0, z0), (x1, y1, z1) = placed.box()
        self.assertEqual(s.size, (x1 - x0 + 1, y1 - y0 + 1, z1 - z0 + 1))
        self.assertEqual(s.offset, (x0 - 10, y0 - 64, z0 + 3))
        for cell, state in placed.world_cells().items():
            self.assertEqual(s.get_block(cell[0] - x0, cell[1] - y0,
                                         cell[2] - z0), state, cell)
        h = s.metadata["HeatonVoxel"]
        self.assertEqual(str(h["Layout"]), placed.placed_digest())
        pull = placed.world_ports()["pull"]
        port = next(entry for entry in h["Ports"]
                    if str(entry["Name"]) == "pull")
        self.assertEqual(list(port["Pos"]), [pull.cell[0] - 10,
                                             pull.cell[1] - 65,
                                             pull.cell[2] + 3])
        self.assertEqual(str(port["Face"]), pull.face)
        self.assertEqual(list(port["Stand"]), [pull.stand[0] - 10,
                                               pull.stand[1] - 65,
                                               pull.stand[2] + 3])

    def test_the_metadata_field_by_field(self):
        c = SAMPLES["torch inverter"]
        s = c.to_schematic(5023)
        self.assertEqual(list(s.metadata), ["HeatonVoxel"])
        h = s.metadata["HeatonVoxel"]
        self.assertEqual(list(h), ["Kind", "Format", "Name", "Layout", "Size",
                                   "Offset", "Casing", "Volume", "Ports",
                                   "Nets"])
        self.assertIsInstance(h["Kind"], TagString)
        self.assertEqual(str(h["Kind"]), "circuit")
        self.assertIsInstance(h["Format"], TagInt)
        self.assertEqual(int(h["Format"]), 1)
        self.assertEqual(str(h["Name"]), "torch inverter")
        self.assertEqual(str(h["Layout"]), c.layout_digest())
        for key, value in (("Size", s.size), ("Offset", s.offset)):
            self.assertIsInstance(h[key], TagIntArray)
            self.assertEqual(tuple(h[key]), value)
        self.assertEqual(h["Casing"].element_type, TAG_INT_ARRAY)
        self.assertEqual([tuple(cell) for cell in h["Casing"]],
                         [(a, -1, o) for o in range(2) for a in range(4)])
        self.assertEqual(h["Volume"].element_type, TAG_COMPOUND)
        self.assertEqual([(tuple(entry["Pos"]), str(entry["Kind"]))
                          for entry in h["Volume"]],
                         [((-1, 0, 0), "access"), ((-1, 0, 1), "access"),
                          ((-1, 1, 0), "access"), ((-1, 1, 1), "access")])
        self.assertEqual(
            [(str(entry["Name"]), tuple(entry["Pos"]), str(entry["Face"]),
              str(entry["Kind"]),
              tuple(entry["Stand"]) if "Stand" in entry else None)
             for entry in h["Ports"]],
            [("light", (2, 1, 0), "up", "power_out", None),
             ("plate", (3, 0, 1), "up", "entity_in", None),
             ("press", (0, 1, 1), "west", "hand", (-1, -1, 1)),
             ("pull", (0, 0, 0), "west", "hand", (-1, -1, 0))])
        self.assertEqual(
            [(str(entry["Name"]), [tuple(cell) for cell in entry["Sources"]],
              [tuple(cell) for cell in entry["Sinks"]],
              int(entry["Level"]) if "Level" in entry else None)
             for entry in h["Nets"]],
            [("invert", [(0, 0, 0)], [(1, 0, 0)], 15),
             ("weighed", [(3, 0, 1)], [(3, -1, 1)], None)])
        bare = SAMPLES["garden corner"].to_schematic(5023)
        h = bare.metadata["HeatonVoxel"]
        for key in ("Casing", "Ports", "Nets"):
            self.assertEqual(len(h[key]), 0, key)
            self.assertEqual(h[key].element_type, TAG_END, key)

    def test_within_keeps_a_placed_circuits_share_of_a_box(self):
        placed = SAMPLES["lamp line"].at(14, 63, 3)
        west = placed.to_schematic(5023, within=((15, 0, 15), (14, 100, 0)))
        self.assertEqual((west.size, west.offset, west.metadata),
                         ((2, 2, 1), (0, 0, 0), None))
        self.assertEqual(cells_of(west), {
            (0, 0, 0): placed.world_cells()[(14, 63, 3)],
            (1, 0, 0): placed.world_cells()[(15, 63, 3)],
            (0, 1, 0): placed.world_cells()[(14, 64, 3)],
            (1, 1, 0): placed.world_cells()[(15, 64, 3)]})
        east = placed.to_schematic(5023, within=((16, 0, 0), (31, 100, 15)))
        self.assertEqual((east.size, east.offset), ((3, 2, 1), (2, 0, 0)))
        self.assertEqual(east.get_block(2, 1, 0),
                         BlockState.parse("minecraft:redstone_lamp[lit=false]"))

    def test_to_schematic_refusals(self):
        c = lamp_line()
        for version in ("5023", 5023.0, True, None):
            with self.subTest(version=version):
                with self.assertRaises(NBTError) as caught:
                    c.to_schematic(version)
                self.assertIn("a whole DataVersion", str(caught.exception))
        with self.assertRaises(NBTError) as caught:
            c.to_schematic(2000)
        self.assertIn("predates the current format", str(caught.exception))
        with self.assertRaises(NBTError):
            c.to_schematic(5023, void="yes")
        with self.assertRaises(NBTError) as caught:
            c.to_schematic(5023, within=((0, 0, 0), (9, 9, 9)))
        self.assertIn("circuit 'lamp line' is not placed yet",
                      str(caught.exception))
        placed = c.at(0, 63, 0)
        with self.assertRaises(NBTError) as caught:
            placed.to_schematic(5023, within=((40, 0, 40), (47, 100, 47)))
        self.assertIn("holds nothing of circuit 'lamp line'",
                      str(caught.exception))
        for within in ((0, 0, 0), ((0, 0), (1, 1, 1)), "box"):
            with self.subTest(within=within):
                with self.assertRaises(NBTError):
                    placed.to_schematic(5023, within=within)


class RoundTripTests(unittest.TestCase):
    """A circuit through a file and back: a ``.schem`` gives every field
    back but how it was made, a structure ``.nbt`` its cells alone, and a
    schematic turned or edited since it was written refuses its intent."""

    def setUp(self):
        self.directory = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)

    def through(self, schematic, name="file.schem", **save) -> Schematic:
        """``schematic`` saved and loaded again."""
        path = os.path.join(self.directory, name)
        schematic.save(path, **save)
        return Schematic.load(path)

    #: What of each sample's intent its ``.schem`` gives back, read off the
    #: samples: every one a name, and its casing, volume, ports and nets
    #: where it has them.
    TAKEN = {
        "lamp line": ("name", "casing", "ports", "nets"),
        "dust shapes": ("name", "casing", "ports", "nets"),
        "garden corner": ("name", "volume"),
        "torch inverter": ("name", "casing", "volume", "ports", "nets"),
        "repeater chain": ("name", "casing", "ports", "nets"),
        "switch and lamp": ("name", "casing", "volume", "ports", "nets"),
    }

    def test_a_schem_gives_every_field_back(self):
        self.assertEqual(sorted(self.TAKEN), sorted(SAMPLES))
        for name, c in SAMPLES.items():
            for version in (3, 2):
                with self.subTest(name=name, version=version):
                    back = Circuit.from_schematic(self.through(
                        c.to_schematic(5023), version=version))
                    self.assertEqual(intent(back), intent(c))
                    self.assertEqual(back, c)
                    taken = self.TAKEN[name]
                    self.assertEqual(back.provenance,
                                     Found("a schematic", taken))
                    said = (", ".join(taken[:-1]) + " and " + taken[-1])
                    self.assertIn(f"read from a schematic, its {said} with "
                                  f"it", back.describe().splitlines())
        void = SAMPLES["garden corner"].to_schematic(5023, void=True)
        self.assertEqual(Circuit.from_schematic(self.through(void)),
                         SAMPLES["garden corner"],
                         "a volume written as voids comes back by its intent")

    def test_a_placed_circuits_schem_gives_back_what_it_places(self):
        for name, c in SAMPLES.items():
            for frame in (Frame((5, 60, -7), "west"),
                          Frame((-3, 70, 12), "north", mirrored=True)):
                with self.subTest(name=name, frame=frame):
                    placed = c.turned(frame)
                    back = Circuit.from_schematic(self.through(
                        placed.to_schematic(5023))).at(*frame.origin)
                    for answer in ("world_cells", "world_ports", "world_nets",
                                   "world_volume"):
                        self.assertEqual(getattr(back, answer)(),
                                         getattr(placed, answer)(), answer)
                    self.assertEqual({back.world_cell(cell)
                                      for cell in back.casing},
                                     {placed.world_cell(cell)
                                      for cell in placed.casing})
                    self.assertEqual(back.name, c.name)
                    self.assertEqual(back.layout_digest(),
                                     placed.placed_digest())

    def test_a_structure_file_gives_back_its_cells_alone(self):
        for name, c in SAMPLES.items():
            with self.subTest(name=name):
                back = Circuit.from_schematic(self.through(
                    c.to_schematic(5023), "file.nbt", format="structure"))
                a0, u0, o0 = c.bounds()[0]
                self.assertEqual(dict(back.blocks), {
                    (a - a0, u - u0 - 1, o - o0): state
                    for (a, u, o), state in c.blocks.items()})
                self.assertEqual(dict(back.volume), {
                    (a - a0, u - u0 - 1, o - o0): "clear"
                    for (a, u, o) in c.volume})
                self.assertEqual(back.layout_digest(), c.layout_digest())
                uncased = Circuit(
                    [Part.block(part.at, part.intent["block"])
                     if part.casing else part for part in c.parts],
                    name="uncased")
                self.assertEqual(back.class_digest(), uncased.class_digest())
                self.assertEqual((back.casing, dict(back.ports), back.nets),
                                 (frozenset(), {}, ()))
                self.assertEqual(back.name, "a structure file")
                self.assertEqual(back.provenance, Found("a structure file"))
                self.assertIn("read from a structure file: no ports, nets, "
                              "casing or name came with it", back.describe())
        named = Circuit.from_schematic(self.through(
            lamp_line().to_schematic(5023), "file.nbt", format="structure"),
            name="mine")
        self.assertEqual(named.name, "mine")

    def test_an_edited_schem_refuses_its_intent_naming_both_layouts(self):
        c = SAMPLES["lamp line"]
        s = c.to_schematic(5023)
        s.set_block(4, 1, 0, "minecraft:glass")
        loaded = self.through(s)
        with self.assertRaises(Refused) as caught:
            Circuit.from_schematic(loaded)
        edited = Circuit.from_schematic(loaded, intent=False)
        self.assertIn(f"the schematic's HeatonVoxel metadata names layout "
                      f"{c.layout_digest()} and its cells are layout "
                      f"{edited.layout_digest()}: it was turned or edited "
                      f"after it was written; pass intent=False to read its "
                      f"cells alone", str(caught.exception))
        self.assertEqual(edited.blocks[(4, 0, 0)],
                         BlockState("minecraft:glass"))
        self.assertEqual((edited.name, dict(edited.ports), edited.casing),
                         ("a schematic", {}, frozenset()))

    def test_a_rotated_schem_refuses_its_intent_and_reads_turned(self):
        c = SAMPLES["switch and lamp"]
        turned = c.to_schematic(5023).rotated(90)
        with self.assertRaises(Refused) as caught:
            Circuit.from_schematic(turned)
        self.assertIn("it was turned or edited after it was written",
                      str(caught.exception))
        self.assertIn("offset", str(caught.exception))
        cells = Circuit.from_schematic(turned, intent=False)
        self.assertEqual(cells.at(0, 0, 0).world_cells(),
                         c.turned(Frame((0, 0, 0), "west")).world_cells())

    def test_a_dust_standing_wrong_is_refused_by_the_replay(self):
        s = SAMPLES["lamp line"].to_schematic(5023)
        s.set_block(1, 1, 0, "minecraft:redstone_wire")
        for given in (True, False):
            with self.subTest(intent=given):
                with self.assertRaises(Refused) as caught:
                    Circuit.from_schematic(s, intent=given)
                self.assertIn(
                    "(1, 1, 0) minecraft:redstone_wire stands with north=none, "
                    "east=none, south=none, west=none, where the wire rule "
                    "derives north=none, east=side, south=none, west=side: "
                    "the box cuts a connection, a cell beside it moved, or "
                    "it was written with no block update",
                    str(caught.exception))
                self.assertEqual(len(caught.exception.faults), 1)

    def test_block_entities_and_entities_are_refused(self):
        s = lamp_line().to_schematic(5023)
        s.set_block(2, 0, 1, "minecraft:chest")
        s.set_block_entity(2, 0, 1, TagCompound({
            "id": TagString("minecraft:chest")}))
        s.entities.append(stand("minecraft:item", (0.5, 1.0, 0.5)))
        with self.assertRaises(Refused) as caught:
            Circuit.from_schematic(s)
        self.assertEqual(caught.exception.faults, [
            "a minecraft:chest at (2, 0, 1) holds a block entity, which a "
            "circuit carries from phase 2",
            "a minecraft:item stands at (0.5, 1.0, 0.5), and an entity is "
            "carried by a circuit from phase 2"])

    def test_metadata_its_cells_do_not_bear_out_is_refused(self):
        def edited(change):
            s = SAMPLES["torch inverter"].to_schematic(5023)
            change(s.metadata["HeatonVoxel"], s)
            return s

        cases = (
            (lambda h, s: h.__setitem__("Format", TagInt(2)),
             "is format 2, and this library reads format 1"),
            (lambda h, s: h.pop("Name"), "gives the circuit no Name"),
            (lambda h, s: h["Casing"].append(TagIntArray([0, 0, 0])),
             "marks (0, 0, 0) casing, which holds no plain block"),
            (lambda h, s: h["Volume"].append(TagCompound({
                "Pos": TagIntArray([1, 0, 0]), "Kind": TagString("drop")})),
             "keeps (1, 0, 0) clear, which is no cell of the schematic's air"),
            (lambda h, s: h["Volume"].pop(0),
             "leaves out (-1, 0, 0), which the schematic holds as air"),
            (lambda h, s: h["Ports"][0].__setitem__("Pos", TagIntArray([2])),
             "holds port 'light''s cell that is no three numbers"),
            (lambda h, s: h["Nets"][0].__setitem__("Level", TagString("9")),
             "gives net 'invert' a level that is no number"),
        )
        for change, fragment in cases:
            with self.subTest(fragment=fragment):
                with self.assertRaises(Refused) as caught:
                    Circuit.from_schematic(edited(change))
                self.assertIn(fragment, str(caught.exception))
                self.assertIn("pass intent=False to read its cells alone",
                              str(caught.exception))
                Circuit.from_schematic(edited(change), intent=False)

    def test_metadata_no_circuit_of_its_cells_takes_is_its_own_fault(self):
        """A name, a volume kind, a port or a net the constructor would
        refuse is the metadata's fault, refused as the rest of it is: the
        cells alone still make a circuit."""
        def edited(change):
            s = SAMPLES["torch inverter"].to_schematic(5023)
            change(s.metadata["HeatonVoxel"])
            return s

        cases = (
            (lambda h: h["Volume"][0].__setitem__("Kind",
                                                  TagString("nonsense")),
             "keeps (-1, 0, 0) clear for 'nonsense'"),
            (lambda h: h["Ports"][0].__setitem__("Face",
                                                 TagString("sideways")),
             "port 'light' meets the outside by one of the six faces"),
            (lambda h: h["Ports"][0].__setitem__("Kind", TagString("lid")),
             "the kind of port 'light' is one of"),
            (lambda h: h.__setitem__("Name", TagString("")),
             "a circuit is named by a non-empty string"),
            (lambda h: h["Nets"][0].__setitem__("Sinks", TagList(
                [TagIntArray([9, 9, 9])], TAG_INT_ARRAY)),
             "net 'invert' names (9, 9, 9) among its sinks, which holds "
             "nothing of circuit 'torch inverter'"),
            (lambda h: h["Nets"][0].__setitem__("Level", TagInt(16)),
             "net 'invert'"),
        )
        for change, fragment in cases:
            with self.subTest(fragment=fragment):
                with self.assertRaises(Refused) as caught:
                    Circuit.from_schematic(edited(change))
                self.assertNotIsInstance(caught.exception, IllegalBlock)
                said = str(caught.exception)
                self.assertTrue(said.startswith(
                    "the schematic's HeatonVoxel metadata makes no circuit "
                    "of its cells: "), said)
                self.assertIn(fragment, said)
                self.assertTrue(said.endswith(
                    ": pass intent=False to read its cells alone"), said)
                self.assertEqual(len(caught.exception.faults), 1)
                cells = Circuit.from_schematic(edited(change), intent=False)
                self.assertEqual(dict(cells.blocks),
                                 dict(SAMPLES["torch inverter"].blocks))
        # A name the caller gives is the caller's to get right: no fault of
        # the file's.
        for bad in ("", "two\nlines", 7):
            with self.subTest(name=bad):
                with self.assertRaises(NBTError) as caught:
                    Circuit.from_schematic(
                        SAMPLES["torch inverter"].to_schematic(5023),
                        name=bad)
                self.assertNotIsInstance(caught.exception, Refused)
                self.assertIn("a circuit is named by a non-empty string",
                              str(caught.exception))

    def test_what_came_with_a_schem_is_said_as_it_came(self):
        """A circuit read from a file says what of its intent came with it,
        never what it holds: a name alone came with a lamp on a floor, and
        nothing came where the caller named it, or read the cells alone."""
        solo = Circuit([stone((0, -1, 0)), Part.lamp((0, 0, 0))],
                       name="solo lamp")
        cased = Circuit([stone((0, -1, 0), casing=True),
                         Part.lamp((0, 0, 0))], name="cased lamp")
        nothing = ("read from a schematic: no ports, nets, casing or name "
                   "came with it")
        cases = (
            (solo, {}, ("name",), "read from a schematic, its name with it"),
            (cased, {}, ("name", "casing"),
             "read from a schematic, its name and casing with it"),
            (cased, {"name": "mine"}, ("casing",),
             "read from a schematic, its casing with it"),
            (solo, {"name": "mine"}, (), nothing),
            (cased, {"intent": False}, (), nothing),
        )
        for c, arguments, taken, line in cases:
            with self.subTest(circuit=c.name, arguments=arguments):
                back = Circuit.from_schematic(
                    self.through(c.to_schematic(5023)), **arguments)
                self.assertEqual(back.provenance, Found("a schematic", taken))
                self.assertEqual([said for said in back.describe().splitlines()
                                  if said.startswith("read from")], [line])

    def test_a_block_that_keeps_a_block_entity_is_refused_stored_or_not(self):
        """A chest set as a block, with no block entity stored, is a block
        the game makes one the first time something asks the level for it
        or changes its state -- not on loading its chunk, whose loader puts
        in place only the block entities it stores (javap, 26.3): refused
        by the cell the schematic holds it in and its state there, as a
        stored one is."""
        s = lamp_line().to_schematic(5023)
        s.set_block(2, 0, 1, "minecraft:chest[facing=east]")
        s.set_block(1, 1, 1, "minecraft:hopper")
        for given in (True, False):
            with self.subTest(intent=given):
                with self.assertRaises(Refused) as caught:
                    Circuit.from_schematic(s, intent=given)
                self.assertNotIsInstance(caught.exception, IllegalBlock)
                self.assertEqual(caught.exception.faults, [
                    "(2, 0, 1) holds minecraft:chest[facing=east,type=single,"
                    "waterlogged=false], whose block keeps a block entity, "
                    "which a circuit carries from phase 2; none is stored, "
                    "and the game makes it one the first time something asks "
                    "the level for it or changes its state",
                    "(1, 1, 1) holds minecraft:hopper[enabled=true,"
                    "facing=down], whose block keeps a block entity, which a "
                    "circuit carries from phase 2; none is stored, and the "
                    "game makes it one the first time something asks the "
                    "level for it or changes its state"])
                self.assertIn("a schematic cannot be read as a circuit: 2 "
                              "faults, first: (2, 0, 1) holds",
                              str(caught.exception))
        s.set_block_entity(2, 0, 1, TagCompound({
            "id": TagString("minecraft:chest")}))
        with self.assertRaises(Refused) as caught:
            Circuit.from_schematic(s)
        self.assertEqual(caught.exception.faults[0],
                         "a minecraft:chest at (2, 0, 1) holds a block "
                         "entity, which a circuit carries from phase 2",
                         "a stored one is named once, as stored")
        self.assertEqual(len(caught.exception.faults), 2)

    def test_a_moving_piston_with_no_block_entity_stored(self):
        """A moving piston is the one block the game never makes a block
        entity for where none is stored (javap, 26.3:
        ``MovingPistonBlock.newBlockEntity`` gives none, and only a
        piston's stroke places a moving piston with one), so it is refused in
        words of its own, never told the game makes it one; with its block
        entity stored, a stroke caught midway, it is named as stored. It is
        known by its class, which the generated facts give it alone among
        the blocks that keep one, under the piston type declared for it, so
        a game that moved either fails here by name."""
        s = lamp_line().to_schematic(5023)
        s.set_block(2, 0, 1, "minecraft:moving_piston[facing=up,type=sticky]")
        for given in (True, False):
            with self.subTest(intent=given):
                with self.assertRaises(Refused) as caught:
                    Circuit.from_schematic(s, intent=given)
                self.assertNotIsInstance(caught.exception, IllegalBlock)
                self.assertEqual(caught.exception.faults, [
                    "(2, 0, 1) holds minecraft:moving_piston[facing=up,"
                    "type=sticky], a moving piston with no block entity "
                    "stored, and the game never makes it one -- only a "
                    "piston's stroke places a moving piston with one, holding "
                    "the block the stroke sets down there -- so it moves "
                    "nothing, is invisible and collides with nothing; a "
                    "circuit holds none"])
        s.set_block_entity(2, 0, 1, TagCompound({
            "id": TagString("minecraft:piston")}))
        with self.assertRaises(Refused) as caught:
            Circuit.from_schematic(s)
        self.assertEqual(caught.exception.faults, [
            "a minecraft:piston at (2, 0, 1) holds a block entity, which a "
            "circuit carries from phase 2"])
        self.assertEqual(_MOVING_PISTON, "MovingPistonBlock")
        self.assertEqual([name for name in sorted(BLOCK_IDS)
                          if block_entity_of(name) is not None
                          and _MOVING_PISTON in classes_of(name)],
                         ["minecraft:moving_piston"])
        self.assertEqual(block_entity_of("minecraft:moving_piston"),
                         ("minecraft:piston", -1))

    def test_other_metadata_is_no_intent(self):
        s = lamp_line().to_schematic(5023)
        for metadata in (TagCompound({"Author": TagString("someone")}),
                         TagCompound({"HeatonVoxel": TagCompound({
                             "Kind": TagString("machine")})}), None):
            with self.subTest(metadata=metadata):
                s.metadata = metadata
                back = Circuit.from_schematic(s)
                self.assertEqual((back.name, dict(back.ports), back.casing),
                                 ("a schematic", {}, frozenset()))
                self.assertEqual(dict(back.volume), {(0, 0, -1): "clear"})

    def test_a_name_given_names_it(self):
        s = lamp_line().to_schematic(5023)
        self.assertEqual(Circuit.from_schematic(s, name="mine").name, "mine")
        self.assertEqual(Circuit.from_schematic(s).name, "lamp line")

    def test_what_from_schematic_takes(self):
        with self.assertRaises(TypeError):
            Circuit.from_schematic("lamp.schem")
        with self.assertRaises(NBTError):
            Circuit.from_schematic(lamp_line().to_schematic(5023),
                                   intent="yes")


#: Eight places for a sample's eight frames in one scene, each the floor
#: block under local (0, 0, 0) in the air of a slot sixteen blocks square,
#: so no turned sample reaches past its slot, nor down to the stone.
SLOTS = tuple((x, 70, z) for z in (0, 32) for x in (-8, 8, 24, 40))


def stamping(test, c: Circuit):
    """A fresh scene with ``c`` stamped in each of the eight frames, each
    at its own slot: the scene's directory and save, the Builder that
    stamped them, and the eight placed circuits by frame."""
    directory, save = test.scene()
    b = Builder(save)
    placed = {}
    for origin, (facing, mirrored) in zip(SLOTS, FRAMES):
        frame = Frame(origin, facing, mirrored=mirrored)
        b.stamp(c.to_schematic(5023), origin, rotate=90 * frame.quarters,
                mirror="x" if mirrored else None)
        placed[frame] = c.turned(frame)
    return directory, save, b, placed


def stamped(test, c: Circuit):
    """:func:`stamping`'s scene, its directory and save, and the eight
    placed circuits by frame."""
    directory, save, _, placed = stamping(test, c)
    return directory, save, placed


class ReadTests(MachineSceneCase):
    """A machine standing in the world, read back as its circuit, and
    refused where a dust does not stand as the wire rule derives it."""

    def test_every_sample_reads_back_in_every_frame(self):
        for name, c in SAMPLES.items():
            _, save, placed = stamped(self, c)
            for frame, p in placed.items():
                with self.subTest(name=name, frame=frame):
                    read = Circuit.read(save, *p.box(), frame=frame)
                    self.assertEqual(dict(read.unplaced().blocks),
                                     dict(c.blocks))
                    self.assertEqual(read.layout_digest(), c.layout_digest())
                    self.assertEqual(read.placed_digest(), p.placed_digest())
                    self.assertEqual(read.world_cells(), p.world_cells())
                    self.assertEqual(read.frame, frame)
                    low, high = p.box()
                    self.assertEqual(read.name, f"read at {low}")
                    self.assertEqual(read.provenance, Found(
                        f"the world box {low}..{high}"))
                    plain = Circuit.read(save, high, low)
                    self.assertEqual(plain.placed_digest(), p.placed_digest())
                    self.assertEqual(plain.frame, Frame((low[0], low[1] - 1,
                                                         low[2])))
                    self.assertIn("read from the world box", read.describe())

    def test_what_a_read_holds(self):
        _, save, placed = stamped(self, SAMPLES["torch inverter"])
        frame, p = next(iter(placed.items()))
        read = Circuit.read(save, *p.box(), frame=frame, name="inverter")
        self.assertEqual(read.name, "inverter")
        self.assertEqual((dict(read.ports), read.nets, read.casing,
                          dict(read.volume)), ({}, (), frozenset(), {}))
        self.assertEqual({part.kind for part in read.parts},
                         {"block", "lever", "torch", "button", "plate",
                          "lamp"})
        self.assertIn(Part.lamp((2, 1, 0), lit=True), read.parts,
                      "a rest value is read as it stands")

    def test_a_moved_dust_is_refused_naming_it_and_its_old_neighbor(self):
        directory, save, placed = stamped(self, SAMPLES["dust shapes"])
        frame, p = next(iter(placed.items()))
        moved = p.world_cell((2, 0, 2))
        save.set_block(*moved, "minecraft:air")
        save.set_block(*p.world_cell((3, 0, 2)), p.world_cells()[moved])
        with self.assertRaises(Refused) as caught:
            Circuit.read(save, *p.box(), frame=frame)
        faults = caught.exception.faults
        self.assertEqual(len(faults), 2, faults)
        self.assertTrue(faults[0].startswith(
            f"{p.world_cell((2, 0, 1))} minecraft:redstone_wire stands with "
            f"north=side, east=none, south=side, west=side, where the wire "
            f"rule derives north=side, east=none, south=none, west=side"),
            faults[0])
        self.assertTrue(faults[1].startswith(
            f"{p.world_cell((3, 0, 2))} minecraft:redstone_wire stands with "
            f"north=side, east=none, south=side, west=none, where the wire "
            f"rule derives north=side, east=side, south=side, west=side"),
            faults[1])
        self.assertIn("the box cuts a connection, a cell beside it moved, or "
                      "it was written with no block update", faults[0])
        self.assertIn("does not stand as its circuit settles: 2 faults, "
                      "first:", str(caught.exception))

    def test_a_block_moved_from_under_a_climb_is_refused(self):
        _, save, placed = stamped(self, SAMPLES["dust shapes"])
        frame, p = next(iter(placed.items()))
        save.set_block(*p.world_cell((4, 0, 0)), "minecraft:air")
        save.set_block(*p.world_cell((4, 0, 1)), "minecraft:smooth_stone")
        with self.assertRaises(Refused) as caught:
            Circuit.read(save, *p.box(), frame=frame)
        self.assertEqual(caught.exception.faults, [
            f"{p.world_cell((3, 0, 0))} minecraft:redstone_wire stands with "
            f"north=none, east=up, south=none, west=side, where the wire rule "
            f"derives north=none, east=side, south=none, west=side: the box "
            f"cuts a connection, a cell beside it moved, or it was written "
            f"with no block update"])

    def test_a_turned_read_names_the_world_sides(self):
        _, save, placed = stamped(self, SAMPLES["dust shapes"])
        frame = Frame(SLOTS[1], "west")
        p = placed[frame]
        save.set_block(*p.world_cell((4, 0, 0)), "minecraft:air")
        with self.assertRaises(Refused) as caught:
            Circuit.read(save, *p.box(), frame=frame)
        # Facing west, local east is world south.
        self.assertIn(f"{p.world_cell((3, 0, 0))} minecraft:redstone_wire "
                      f"stands with north=side, east=none, south=up, "
                      f"west=none, where the wire rule derives north=side, "
                      f"east=none, south=side, west=none",
                      str(caught.exception))

    def test_a_moved_lamp_reads_as_another_layout(self):
        c = SAMPLES["dust shapes"]
        _, save, placed = stamped(self, c)
        frame, p = next(iter(placed.items()))
        lamp = p.world_cell((2, 0, 3))
        save.set_block(*lamp, "minecraft:air")
        save.set_block(*p.world_cell((3, 0, 3)), p.world_cells()[lamp])
        read = Circuit.read(save, *p.box(), frame=frame)
        self.assertNotEqual(read.layout_digest(), c.layout_digest())
        self.assertIn("  lamp at (3, 0, 3), lit", read.describe().splitlines())
        self.assertNotIn("lamp at (2, 0, 3)", read.describe())

    def test_a_block_entity_or_an_entity_in_the_box_is_refused(self):
        directory, save = self.scene()
        hopper = Schematic.new(1, 1, 1, 5023)
        hopper.set_block(0, 0, 0, "minecraft:hopper")
        hopper.set_block_entity(0, 0, 0, TagCompound({
            "id": TagString("minecraft:hopper")}))
        b = Builder(save)
        b.stamp(hopper, (3, 64, 3))
        with self.assertRaises(Refused) as caught:
            Circuit.read(save, (2, 64, 2), (4, 65, 4))
        self.assertEqual(caught.exception.faults, [
            "a minecraft:hopper at (3, 64, 3) holds a block entity, which a "
            "circuit carries from phase 2"])
        item = Schematic.new(1, 1, 1, 5023)
        item.entities.append(TagCompound({
            "id": TagString("minecraft:item"),
            "Pos": TagList([TagDouble(0.5), TagDouble(0.0), TagDouble(0.5)],
                           TAG_DOUBLE),
            "Item": TagCompound({"id": TagString("minecraft:stone"),
                                 "count": TagInt(1)})}))
        b.stamp(item, (20, 64, 20), paste_air=False)
        save.set_block(20, 65, 20, "minecraft:glass")
        with self.assertRaises(Refused) as caught:
            Circuit.read(save, (19, 64, 19), (21, 65, 21))
        self.assertEqual(caught.exception.faults, [
            "a minecraft:item stands at (20.5, 64.0, 20.5), and an entity is "
            "carried by a circuit from phase 2"])

    def test_a_state_left_partly_said_reads_in_every_frame(self):
        """A chunk older than 26.3 keeps a state as it was written, and this
        library writes one with a property left at its default unsaid: the
        game loads it with the default, and a read in any frame turns that
        default with the rest."""
        directory, save = self.scene(4903)
        stored = {(5, 64, 5): "minecraft:repeater[delay=2]",
                  (5, 64, 6): "minecraft:lever[powered=false]",
                  (6, 64, 5): "minecraft:oak_stairs[half=top]",
                  (6, 64, 6): "minecraft:smooth_stone"}
        for cell, state in stored.items():
            save.set_block(*cell, state)
        save.save()
        save = MinecraftSave.load(directory)
        loaded = {cell: BlockState.parse(state).canonical()
                  for cell, state in stored.items()}
        for cell, state in stored.items():
            self.assertEqual(str(save.get_block(*cell)), state,
                             "kept as written, defaults unsaid")
        layout = None
        for facing, mirrored in FRAMES:
            frame = Frame((5, 63, 5), facing, mirrored=mirrored)
            with self.subTest(frame=frame):
                read = Circuit.read(save, (5, 64, 5), (6, 64, 6), frame=frame)
                self.assertEqual(read.world_cells(), dict(sorted(
                    loaded.items())))
                self.assertEqual(read.placed_digest(),
                                 Circuit.read(save, (5, 64, 5),
                                              (6, 64, 6)).placed_digest())
                rule = read.unplaced()
                local = {frame.local(x, y - 1, z):
                         frame.unstate(state).canonical()
                         for (x, y, z), state in loaded.items()}
                self.assertEqual(
                    {cell: str(state) for cell, state in rule.blocks.items()},
                    {cell: str(state) for cell, state in local.items()})
                self.assertEqual(read.layout_digest(), layout_digest(local),
                                 "the layout of the complete states")
                if (facing, mirrored) == ("south", False):
                    layout = read.layout_digest()
                    self.assertEqual(rule.blocks[(0, 0, 0)].properties[
                        "facing"], "north", "the default the game loads")
        self.assertIsNotNone(layout)

    def test_a_block_that_keeps_a_block_entity_with_none_stored(self):
        """A chest a script set as a block holds no block entity, which the
        game makes it the first time something asks the level for it or
        changes its state, never on loading the chunk (javap, 26.3):
        refused by its world cell and the state standing there, never by
        the frame's own terms."""
        directory, save = self.scene()
        save.set_block(20, 64, 20, "minecraft:chest[facing=north]")
        save.set_block(21, 64, 20, "minecraft:glass")
        frame = Frame((25, 63, 25), "west")
        with self.assertRaises(Refused) as caught:
            Circuit.read(save, (20, 64, 20), (21, 64, 20), frame=frame)
        self.assertNotIsInstance(caught.exception, IllegalBlock)
        self.assertEqual(caught.exception.faults, [
            "(20, 64, 20) holds minecraft:chest[facing=north,type=single,"
            "waterlogged=false], whose block keeps a block entity, which a "
            "circuit carries from phase 2; none is stored, and the game makes "
            "it one the first time something asks the level for it or "
            "changes its state"])
        self.assertIn("the world box (20, 64, 20)..(21, 64, 20) cannot be "
                      "read as a circuit: (20, 64, 20) holds",
                      str(caught.exception))

    def test_a_moving_piston_with_no_block_entity_stored(self):
        """A moving piston a script set as a block holds no block entity,
        and the game never makes it one: refused in words of its own, by
        its world cell and the state standing there, never by the frame's
        own terms."""
        directory, save = self.scene()
        save.set_block(20, 64, 20, "minecraft:moving_piston[facing=east]")
        save.set_block(21, 64, 20, "minecraft:glass")
        frame = Frame((25, 63, 25), "west")
        with self.assertRaises(Refused) as caught:
            Circuit.read(save, (20, 64, 20), (21, 64, 20), frame=frame)
        self.assertNotIsInstance(caught.exception, IllegalBlock)
        self.assertEqual(caught.exception.faults, [
            "(20, 64, 20) holds minecraft:moving_piston[facing=east,"
            "type=normal], a moving piston with no block entity stored, and "
            "the game never makes it one -- only a piston's stroke places a "
            "moving piston with one, holding the block the stroke sets down "
            "there -- so it moves nothing, is invisible and collides with "
            "nothing; a circuit holds none"])

    def test_a_structure_void_standing_in_the_world_is_refused(self):
        directory, save = self.scene()
        save.set_block(5, 64, 5, "minecraft:glass")
        save.set_block(6, 64, 5, "minecraft:structure_void")
        with self.assertRaises(Refused) as caught:
            Circuit.read(save, (5, 64, 5), (6, 64, 5))
        self.assertIn("(6, 64, 5) holds minecraft:structure_void, which stands "
                      "in no machine", str(caught.exception))

    def test_a_box_the_world_cannot_give_whole(self):
        directory, save = self.scene()
        save.set_block(46, 64, 5, "minecraft:glass")
        with self.assertRaises(NBTError) as caught:
            Circuit.read(save, (46, 64, 5), (50, 64, 5))
        self.assertIn("has never been generated", str(caught.exception))
        save.dimension().chunk(2, 0).data["Status"] = TagString(
            "minecraft:features")
        with self.assertRaises(NBTError) as caught:
            Circuit.read(save, (40, 64, 5), (47, 64, 5))
        self.assertIn("chunk (2, 0) in the box (40, 64, 5)..(47, 64, 5) is "
                      "one the game has not finished generating",
                      str(caught.exception))
        save.set_block(5, 64, 5, "minecraft:chain")
        with self.assertRaises(IllegalBlock) as caught:
            Circuit.read(save, (5, 64, 5), (5, 64, 5))
        self.assertIn("minecraft:iron_chain", str(caught.exception))
        with self.assertRaises(NBTError):
            Circuit.read(save, (5, 64, 5), (5, 64, 5), frame="south")
        with self.assertRaises(NBTError):
            Circuit.read(save, (5, 64), (5, 64, 5))
        with self.assertRaises(NBTError) as caught:
            Circuit.read(save, (8, 66, 8), (9, 67, 9))
        self.assertIn("has no parts", str(caught.exception),
                      "a box of air holds no machine")


class DigestTests(unittest.TestCase):
    """The texts and digests a verdict is pinned to, written out."""

    def test_the_worked_layout_text_and_its_digest(self):
        c = worked()
        self.assertEqual(c.layout_text(), WORKED_TEXT)
        self.assertEqual(c.layout_digest(), WORKED_DIGEST)
        self.assertEqual(
            hashlib.sha256(WORKED_TEXT.encode("utf-8")).hexdigest(),
            WORKED_DIGEST)
        self.assertEqual(c.placed_text(), WORKED_TEXT, "unplaced: the layout")
        self.assertEqual(c.placed_digest(), WORKED_DIGEST)

    def test_the_layout_as_placed_facing_west(self):
        placed = worked().turned(Frame((40, 70, -12), "west"))
        self.assertEqual(placed.placed_text(), TURNED_TEXT)
        self.assertEqual(
            hashlib.sha256(TURNED_TEXT.encode("utf-8")).hexdigest(),
            TURNED_DIGEST)
        self.assertEqual(placed.placed_digest(), TURNED_DIGEST)
        self.assertEqual(placed.layout_text(), WORKED_TEXT)
        self.assertEqual(placed.layout_digest(), WORKED_DIGEST,
                         "the rule's digest, the same placed or unplaced")

    def test_the_layout_text_takes_cells_of_blocks_and_nothing_else(self):
        """No machine cell holds an air or a structure void, so a layout
        refuses one rather than leave a digest to depend on whether a caller
        passed one; and it refuses a cell that is not three whole numbers, a
        value that is no block state, and no cell at all."""
        repeater = BlockState.parse("minecraft:repeater[facing=west]")
        refused = [{(0, 0, 0): BlockState(air)} for air in sorted(AIR_BLOCKS)]
        refused += [
            {(0, 0, 0): BlockState("minecraft:structure_void")},
            {(0, 0, 0): "minecraft:stone"},
            {(0, 0, 0): None},
            {(0, 0): BlockState("minecraft:stone")},
            {(0, 0, 0.5): BlockState("minecraft:stone")},
            {(0, True, 0): BlockState("minecraft:stone")},
            {},
        ]
        for cells in refused:
            with self.subTest(cells=cells):
                beside = dict(cells)
                if cells:
                    beside[(5, 5, 5)] = repeater
                for given in ({**cells}, beside):
                    for call in (layout_text, layout_digest):
                        with self.assertRaises(NBTError):
                            call(given)
        self.assertGreaterEqual(len(AIR_BLOCKS), 3,
                                "air, cave air and void air, at least")
        self.assertEqual(
            layout_text({(0, 0, 0): BlockState("minecraft:smooth_stone"),
                         (0, 1, 0): repeater}), WORKED_TEXT,
            "a partial state is said whole")

    def test_the_class_text_says_casing_by_its_class(self):
        cased = Circuit([stone((0, -1, 0), casing=True),
                         Part.repeater((0, 0, 0), toward="east")], name="d")
        self.assertEqual(cased.class_text(), (
            "heaton-voxel circuit class 1\n"
            "size 1 2 1\n"
            f"0 0 0 ~{STONE_CLASS}\n"
            "0 1 0 minecraft:repeater[delay=1,facing=west,locked=false,"
            "powered=false]\n"))
        self.assertEqual(cased.class_digest(), hashlib.sha256(
            cased.class_text().encode("utf-8")).hexdigest())
        self.assertEqual(cased.layout_digest(), WORKED_DIGEST,
                         "casing marks are in no layout digest")
        plain = worked()
        self.assertEqual(plain.class_text(), WORKED_TEXT.replace(
            "circuit layout 1", "circuit class 1"))
        self.assertNotEqual(plain.class_digest(), cased.class_digest())

    def test_a_casing_class_is_every_generated_record(self):
        self.assertEqual(casing_class("minecraft:smooth_stone"), STONE_CLASS)
        self.assertEqual(casing_class(BlockState("minecraft:stone")),
                         STONE_CLASS)
        self.assertEqual(casing_class(("minecraft:stone", {})), STONE_CLASS)
        self.assertTrue(casing_class("minecraft:sand").startswith(SAND_CLASS))
        self.assertTrue(
            casing_class("minecraft:glass").startswith(GLASS_CLASS))
        self.assertEqual(len({casing_class(name) for name in (
            "minecraft:stone", "minecraft:sand", "minecraft:glass")}), 3)
        # Defaults left out are the block's own: one state, one class.
        self.assertEqual(
            casing_class("minecraft:oak_stairs"),
            casing_class("minecraft:oak_stairs[facing=north,half=bottom,"
                         "shape=straight,waterlogged=false]"))
        self.assertNotEqual(casing_class("minecraft:oak_stairs[facing=north]"),
                            casing_class("minecraft:oak_stairs[facing=east]"))
        with self.assertRaises(IllegalBlock):
            casing_class("minecraft:quartz_wall")
        with self.assertRaises(IllegalBlock):
            casing_class("minecraft:stone[facing=north]")

    def test_the_members_of_a_casing_class(self):
        members = casing_members("minecraft:smooth_stone")
        self.assertIn(BlockState("minecraft:stone"), members)
        self.assertIn(BlockState("minecraft:smooth_stone"), members)
        self.assertNotIn(BlockState("minecraft:sand"), members)
        self.assertNotIn(BlockState("minecraft:glass"), members)
        self.assertEqual(list(members), sorted(members, key=lambda s: (
            s.name, tuple(s.properties.items()))))
        for member in members:
            self.assertEqual(casing_class(member), STONE_CLASS, member)
            self.assertIsInstance(member, BlockState)
        self.assertEqual(casing_members("minecraft:stone"), members)

    def test_where_a_layout_stands_moves_no_digest(self):
        c = worked()
        for origin in ((0, 0, 0), (1000, -40, -3333), (-17, 300, 9)):
            placed = c.at(*origin)
            self.assertEqual(placed.layout_digest(), WORKED_DIGEST, origin)
            self.assertEqual(placed.placed_digest(), WORKED_DIGEST, origin)
            self.assertEqual(placed.placed_text(), WORKED_TEXT, origin)
        shifted = Circuit([stone((7, 2, -5)),
                           Part.repeater((7, 3, -5), toward="east")], name="d")
        self.assertEqual(shifted.layout_text(), WORKED_TEXT,
                         "a layout's lines are relative to its own corner")

    def test_a_moved_circuit_keeps_every_digest(self):
        c = lamp_line()
        for shift in ((1, 0, 0), (-30, 12, 7), (0, -1, 0)):
            moved = c.moved(*shift)
            self.assertEqual(moved.layout_text(), c.layout_text(), shift)
            self.assertEqual(moved.layout_digest(), c.layout_digest(), shift)
            self.assertEqual(moved.class_digest(), c.class_digest(), shift)
            self.assertEqual(moved.placed_digest(), c.placed_digest(), shift)
            self.assertEqual(moved.at(5, 6, 7).placed_digest(),
                             c.at(5, 6, 7).placed_digest(), shift)

    def test_a_turn_moves_the_placed_digest_and_not_the_layout_one(self):
        c = chiral()
        placed = {}
        for facing, mirrored in FRAMES:
            p = c.turned(Frame((3, 64, 3), facing, mirrored=mirrored))
            self.assertEqual(p.layout_digest(), c.layout_digest())
            self.assertEqual(p.class_digest(), c.class_digest())
            placed[(facing, mirrored)] = p.placed_digest()
        self.assertEqual(len(set(placed.values())), 8, placed)
        self.assertEqual(placed[("south", False)], c.layout_digest())

    def test_one_property_of_one_cell_moves_the_digest(self):
        base = lamp_line().layout_digest()
        for parts in (line_parts(delay=2),
                      line_parts()[:-1] + [Part.lamp((2, 0, 0), lit=True)],
                      line_parts()[:3] + [Part.lever((0, 0, 0), on="down",
                                                     handle="east")]
                      + line_parts()[4:]):
            with self.subTest(parts=parts):
                self.assertNotEqual(lamp_line(parts=parts).layout_digest(),
                                    base)

    def test_a_casing_swap_inside_its_class_keeps_the_class_digest(self):
        def course(block, casing=True):
            return Circuit(
                [Part.block((a, -1, 0), block, casing=casing)
                 for a in range(3)]
                + line_parts()[3:], name="course")

        smooth = course("minecraft:smooth_stone")
        inside = course("minecraft:stone")
        self.assertNotEqual(inside.layout_digest(), smooth.layout_digest())
        self.assertEqual(inside.class_digest(), smooth.class_digest())
        for block in ("minecraft:sand", "minecraft:glass"):
            with self.subTest(block=block):
                outside = course(block)
                self.assertNotEqual(outside.layout_digest(),
                                    smooth.layout_digest())
                self.assertNotEqual(outside.class_digest(),
                                    smooth.class_digest())
        unmarked = course("minecraft:stone", casing=False)
        self.assertNotEqual(unmarked.class_digest(), smooth.class_digest(),
                            "a block not marked casing is said as itself")

    def test_name_ports_nets_volume_and_casing_move_no_layout_digest(self):
        full = lamp_line()
        bare = Circuit(line_parts(casing=False), name="other")
        self.assertEqual(full.layout_digest(), bare.layout_digest())
        self.assertEqual(full.layout_text(), bare.layout_text())
        self.assertNotEqual(full.class_digest(), bare.class_digest())
        flowing = lamp_line(volume={(0, 1, -1): "flow"})
        self.assertEqual(flowing.layout_digest(), full.layout_digest())

    def test_digests_are_kept_once_made(self):
        c = lamp_line()
        self.assertIs(c.layout_text(), c.layout_text())
        self.assertIs(c.class_text(), c.class_text())
        p = c.at(1, 2, 3)
        self.assertEqual(p.layout_text(), c.layout_text())


class ValueTests(unittest.TestCase):
    """A circuit is a value: equal, hashed, copied and pickled as one."""

    def test_equal_by_name_cells_casing_volume_ports_nets_and_frame(self):
        c = lamp_line()
        same = Circuit(list(reversed(line_parts())), name="lamp line",
                       ports=[PULL], nets=[LIGHT],
                       volume={(0, 0, -1): "access"})
        self.assertEqual(c, same)
        self.assertEqual(hash(c), hash(same))
        for other in (lamp_line(name="other"),
                      lamp_line(parts=line_parts(casing=False)),
                      lamp_line(volume={(0, 0, -1): "sweep"}),
                      lamp_line(volume=None),
                      lamp_line(ports=[PULL._replace(stand=(0, -1, -2))]),
                      lamp_line(nets=[LIGHT._replace(level=3)]),
                      lamp_line(nets=()),
                      lamp_line(parts=line_parts(delay=3)),
                      c.at(0, 0, 0)):
            with self.subTest(other=other):
                self.assertNotEqual(c, other)
        self.assertEqual(c.at(4, 5, 6), same.at(4, 5, 6))
        self.assertNotEqual(c.at(4, 5, 6), c.at(4, 5, 7))
        self.assertNotEqual(c.at(4, 5, 6),
                            c.turned(Frame((4, 5, 6), "south", mirrored=True)))
        self.assertNotEqual(c, "lamp line")

    def test_how_it_was_made_is_history_not_value(self):
        c = lamp_line()
        found = c._copy(provenance=Found("a schematic"))
        self.assertEqual(found.provenance, Found("a schematic"))
        self.assertEqual(found, c)
        self.assertEqual(hash(found), hash(c))
        self.assertEqual(found.at(1, 2, 3).provenance, Found("a schematic"))
        self.assertEqual(found.at(1, 2, 3).unplaced().provenance,
                         Found("a schematic"))

    def test_copies_and_pickles(self):
        c = lamp_line()
        self.assertIs(copy.copy(c), c)
        self.assertIs(copy.deepcopy(c), c)
        for value in (c, c.turned(Frame((5, 60, -7), "west", mirrored=True)),
                      c._copy(provenance=Found("a schematic")).at(1, 2, 3)):
            with self.subTest(value=value):
                back = pickle.loads(pickle.dumps(value))
                self.assertEqual(back, value)
                self.assertEqual(hash(back), hash(value))
                self.assertEqual(back.frame, value.frame)
                self.assertEqual(back.provenance, value.provenance)
                self.assertEqual(back.parts, value.parts)
                if value.frame is not None:
                    self.assertEqual(back.world_cells(), value.world_cells())
                self.assertEqual(back.layout_digest(), value.layout_digest())

    def test_joined_and_tiled_pickle_with_how_they_were_made(self):
        joined = feeder().joined(fed(), connect={"out": "in"})
        tiled = relay().tiled(3, (1, 0, 0), chain={"out": "in"})
        for value in (joined, tiled, joined.mirrored(),
                      tiled.turned(Frame((1, 64, 1), "east"))):
            with self.subTest(value=value):
                back = pickle.loads(pickle.dumps(value))
                self.assertEqual(back, value)
                self.assertEqual(back.provenance, value.provenance)
                self.assertIsInstance(back.provenance, type(value.provenance))
                self.assertEqual(back.frame, value.frame)
        self.assertEqual(pickle.loads(pickle.dumps(joined)).provenance.members,
                         (feeder(), fed()))
        self.assertEqual(pickle.loads(pickle.dumps(tiled)).provenance.unit,
                         relay())

    def test_immutable(self):
        c = lamp_line()
        for name in ("name", "_name", "blocks", "anything"):
            with self.assertRaises(AttributeError) as caught:
                setattr(c, name, None)
            self.assertIn("a Circuit is immutable", str(caught.exception))
        with self.assertRaises(AttributeError):
            del c.name
        with self.assertRaises(TypeError):
            c.ports["pull"] = PULL
        with self.assertRaises(TypeError):
            c.volume[(0, 1, -1)] = "access"

    def test_repr_counts_only(self):
        self.assertEqual(repr(worked()), "<Circuit 'd': 2 blocks, 0 ports, "
                                         "0 nets>")
        self.assertEqual(repr(lamp_line()), "<Circuit 'lamp line': 6 blocks, "
                                            "1 port, 1 net>")
        self.assertEqual(repr(Circuit([stone((0, 0, 0))], name="one")),
                         "<Circuit 'one': 1 block, 0 ports, 0 nets>")
        self.assertEqual(repr(lamp_line().turned(Frame((5, 60, -7), "west"))),
                         "<Circuit 'lamp line': 6 blocks, 1 port, 1 net on "
                         "Frame((5, 60, -7), 'west')>")


class PlacingTests(unittest.TestCase):
    """Placed by a frame whose origin is the floor block under local
    ``(0, 0, 0)``, a circuit answers in world cells."""

    #: The lamp line laid facing west from the floor block (5, 60, -7): a
    #: quarter turn takes local across (+x) to south and out (+z) to west,
    #: and a cell lands one row above where the frame puts it.
    WEST = Frame((5, 60, -7), "west")

    def test_at_stands_it_on_a_floor_block_unturned(self):
        c = lamp_line()
        placed = c.at(10, 63, -4)
        self.assertEqual(placed, c.turned(Frame((10, 63, -4))))
        self.assertEqual(placed.frame, Frame((10, 63, -4)))
        self.assertEqual(placed.world_cells(), {
            (a + 10, u + 64, o - 4): state
            for (a, u, o), state in c.blocks.items()})
        self.assertEqual(placed.world_cell((0, -1, 0)), (10, 63, -4),
                         "the floor course is the floor block itself")

    def test_a_frame_lays_cells_turns_states_ports_and_nets(self):
        placed = lamp_line().turned(self.WEST)
        self.assertEqual(placed.world_cells(), {
            (5, 60, -7): BlockState("minecraft:smooth_stone"),
            (5, 60, -6): BlockState("minecraft:smooth_stone"),
            (5, 60, -5): BlockState("minecraft:smooth_stone"),
            (5, 61, -7): BlockState(
                "minecraft:lever",
                {"face": "floor", "facing": "east", "powered": "false"}),
            (5, 61, -6): BlockState(
                "minecraft:repeater", {"delay": "1", "facing": "north",
                                       "locked": "false", "powered": "false"}),
            (5, 61, -5): BlockState("minecraft:redstone_lamp",
                                    {"lit": "false"}),
        })
        self.assertEqual(list(placed.world_cells()),
                         sorted(placed.world_cells()))
        self.assertEqual(placed.world_volume(), {(6, 61, -7): "access"})
        self.assertEqual(placed.world_ports(), {
            "pull": Port("pull", (5, 61, -7), "east", HAND,
                         stand=(6, 60, -7))})
        self.assertEqual(placed.world_nets(), (
            Net("light", ((5, 61, -7),), ((5, 61, -5),)),))
        self.assertEqual(placed.world_cell((0, 0, 0)), (5, 61, -7))
        self.assertEqual(placed.world_cell((9, 9, 9)), (-4, 70, 2),
                         "any local cell, not only the circuit's own")
        self.assertEqual(
            [placed.world_face(face) for face in
             ("down", "up", "north", "south", "west", "east")],
            ["down", "up", "east", "west", "north", "south"])
        self.assertEqual(placed.claim(), frozenset(
            list(placed.world_cells()) + [(6, 61, -7)]))
        self.assertEqual(placed.box(), ((5, 60, -7), (6, 61, -5)))
        self.assertEqual(placed.box(volume=False), ((5, 60, -7), (5, 61, -5)))
        self.assertEqual(placed.corner(), (5, 60, -7))
        self.assertEqual(placed.footprint(),
                         ((5, -7), (5, -6), (5, -5), (6, -7)))

    def test_a_mirror_swaps_the_hands(self):
        placed = lamp_line().turned(Frame((0, 63, 0), "south", mirrored=True))
        self.assertEqual(placed.world_cells()[(-1, 64, 0)], BlockState(
            "minecraft:repeater", {"delay": "1", "facing": "east",
                                   "locked": "false", "powered": "false"}))
        self.assertEqual(placed.world_face("east"), "west")
        self.assertEqual(placed.world_cell((2, 0, 0)), (-2, 64, 0))

    def test_a_placed_circuit_placed_again_composes(self):
        c = lamp_line()
        first = Frame((2, 0, 3), "east", mirrored=True)
        second = Frame((-9, 64, 11), "north")
        self.assertEqual(c.turned(first).turned(second),
                         c.turned(first.within(second)))
        self.assertEqual(c.at(1, 2, 3).at(10, 20, 30), c.at(11, 22, 33))

    def test_unplaced_is_the_rule_alone(self):
        c = lamp_line()
        placed = c.turned(self.WEST)
        self.assertEqual(placed.unplaced(), c)
        self.assertIsNone(placed.unplaced().frame)
        self.assertEqual(c.unplaced(), c)

    def test_world_answers_need_a_placed_circuit(self):
        c = lamp_line()
        calls = (lambda: c.world_cell((0, 0, 0)), lambda: c.world_face("up"),
                 c.world_cells, c.world_volume, c.world_expects,
                 c.world_block_entities, c.world_entities, c.world_ports,
                 c.world_nets, c.claim, c.box, c.corner, c.footprint)
        for call in calls:
            with self.assertRaises(NBTError) as caught:
                call()
            self.assertIn("circuit 'lamp line' is not placed yet: put it on "
                          "a floor with .at(x, y, z)", str(caught.exception))

    def test_nothing_is_expected_or_carried_yet(self):
        placed = lamp_line().at(0, 63, 0)
        self.assertEqual(placed.world_expects(), {})
        self.assertEqual(placed.world_block_entities(), {})
        self.assertEqual(placed.world_entities(), ())
        self.assertEqual(placed.needs, ())
        self.assertIs(placed.destructive, False)

    def test_bounds_are_local_placed_or_not(self):
        c = lamp_line()
        self.assertEqual(c.bounds(), ((0, -1, -1), (2, 0, 0)))
        self.assertEqual(c.bounds(volume=False), ((0, -1, 0), (2, 0, 0)))
        self.assertEqual(c.turned(self.WEST).bounds(), c.bounds())

    def test_a_frame_places_it_and_nothing_else_does(self):
        c = lamp_line()
        for frame in ("south", (0, 0, 0), None):
            with self.subTest(frame=frame):
                with self.assertRaises(NBTError) as caught:
                    c.turned(frame)
                self.assertIn("placed by a craft.geometry.Frame",
                              str(caught.exception))
        for origin in ((1.5, 0, 0), (True, 0, 0)):
            with self.assertRaises(NBTError):
                c.at(*origin)
        placed = c.at(0, 0, 0)
        for cell in ((0, 0), (0, 0, 0.5), "up"):
            with self.assertRaises(NBTError):
                placed.world_cell(cell)
        for face in ("sideways", None, "North"):
            with self.assertRaises(NBTError):
                placed.world_face(face)

    def test_world_answers_are_fresh_each_call(self):
        placed = lamp_line().at(0, 63, 0)
        cells = placed.world_cells()
        cells.clear()
        self.assertEqual(len(placed.world_cells()), 6)
        ports = placed.world_ports()
        ports.clear()
        self.assertEqual(list(placed.world_ports()), ["pull"])


class DescribeTests(unittest.TestCase):
    """A circuit in words, one fact a line, no namespace."""

    def test_the_lamp_line_in_words(self):
        c = lamp_line()
        self.assertEqual(c.describe(), "\n".join([
            "lamp line: 6 blocks, 3 across by 2 up by 1 out",
            "  3 smooth_stone (casing), 1 repeater, 1 lever, 1 lamp",
            "  repeater at (1, 0, 0) toward east, delay 1",
            "  lever at (0, 0, 0) on the block below it, handle north, off",
            "  lamp at (2, 0, 0)",
            "ports:",
            "  pull: hand at (0, 0, 0), face north, stood at (0, -1, -1)",
            "nets:",
            "  light: lever at (0, 0, 0) to lamp at (2, 0, 0)",
            "volume: 1 cell kept clear: 1 access",
            f"layout {c.layout_digest()[:12]}, class {c.class_digest()[:12]}",
        ]))
        self.assertNotIn("minecraft:", c.describe())

    def test_none_is_said_as_none(self):
        self.assertEqual(worked().describe(), "\n".join([
            "d: 2 blocks, 1 across by 2 up by 1 out",
            "  1 smooth_stone, 1 repeater",
            "  repeater at (0, 0, 0) toward east, delay 1",
            "ports: none",
            "nets: none",
            "volume: none",
            f"layout {WORKED_DIGEST[:12]}, class "
            f"{worked().class_digest()[:12]}",
        ]))

    def test_placed_it_says_its_frame_and_turned_its_placed_digest(self):
        c = worked()
        south = c.at(1, 2, 3).describe().splitlines()
        self.assertEqual(south[0], "d: 2 blocks, 1 across by 2 up by 1 out, "
                                   "placed by Frame((1, 2, 3), 'south')")
        self.assertNotIn("as placed", south[-1])
        west = c.turned(Frame((1, 2, 3), "west")).describe().splitlines()
        self.assertEqual(west[-1], f"layout {WORKED_DIGEST[:12]}, class "
                                   f"{c.class_digest()[:12]}, as placed "
                                   f"{TURNED_DIGEST[:12]}")
        self.assertEqual(west[1:-1], south[1:-1],
                         "the rule is said in its own terms")

    def test_counts_in_kind_order_and_parts_by_kind_then_place(self):
        c = Circuit([glass((0, -1, 0)), stone((1, -1, 0)), glass((2, -1, 0)),
                     Part.lamp((2, 0, 0), lit=True),
                     Part.torch((1, 0, 0), on="down", lit=False),
                     Part.torch((0, 0, 0), on="down"),
                     Part.plate((0, 0, 2),
                                block="minecraft:oak_pressure_plate"),
                     Part.button((1, 0, 2), on="down", handle="west",
                                 block="minecraft:stone_button"),
                     _found((2, 0, 2), "minecraft:observer[facing=north]")],
                    name="kinds",
                    nets=[Net("t", ((1, 0, 2), (0, 0, 2), (2, 0, 2)),
                              ((2, 0, 0),), level=7)])
        lines = c.describe().splitlines()
        self.assertEqual(lines[1], "  2 glass, 1 smooth_stone, 2 torches, "
                                   "1 button, 1 plate, 1 lamp, 1 as found")
        self.assertEqual(lines[2:8], [
            "  torch at (0, 0, 0) on the block below it",
            "  torch at (1, 0, 0) on the block below it, unlit",
            "  stone_button at (1, 0, 2) on the block below it, handle west",
            "  oak_pressure_plate at (0, 0, 2)",
            "  lamp at (2, 0, 0), lit",
            "  observer[facing=north,powered=false] at (2, 0, 2), as found",
        ])
        self.assertIn("  t: oak_pressure_plate at (0, 0, 2), stone_button at "
                      "(1, 0, 2) and observer at (2, 0, 2) to lamp at "
                      "(2, 0, 0), at least 7", lines)
        self.assertNotIn("minecraft:", c.describe())

    def test_casing_a_later_earthwork_takes_is_named(self):
        line = ("  stone is natural ground, which a later grade, road or cut "
                "takes without being told")
        cased = Circuit([Part.block((a, -1, 0), "minecraft:stone",
                                    casing=True) for a in range(2)]
                        + [Part.lamp((0, 0, 0))], name="ground")
        self.assertEqual(cased.describe().splitlines().count(line), 1)
        self.assertNotIn("natural ground", lamp_line().describe(),
                         "smooth stone is somebody's")
        loose = Circuit([Part.block((0, -1, 0), "minecraft:stone"),
                         Part.lamp((0, 0, 0))], name="loose")
        self.assertNotIn("natural ground", loose.describe(),
                         "a block not marked casing is the rule's own")

    def test_how_it_was_made(self):
        bare = worked()
        self.assertIn("read from a schematic: no ports, nets, casing or "
                      "name came with it",
                      bare._copy(provenance=Found("a schematic")).describe())
        self.assertIn("read from a schematic: no ports, nets, casing or "
                      "name came with it",
                      lamp_line()._copy(provenance=Found("a schematic"))
                      .describe(),
                      "what a circuit holds is not what came with it")
        self.assertIn("read from a schematic, its name, ports and nets with "
                      "it", lamp_line()._copy(provenance=Found(
                          "a schematic", ("name", "ports", "nets")))
                      .describe().splitlines())
        self.assertIn("read from a schematic, its name with it",
                      bare._copy(provenance=Found("a schematic", ("name",)))
                      .describe().splitlines())
        joined = bare._copy(provenance=Joined((worked("a"), worked("b")), ()))
        self.assertIn("joined from 2 circuits: 'a' and 'b'; a join is a "
                      "layout of its own, and its members' verdicts are not "
                      "its own", joined.describe())
        tiled = bare._copy(provenance=Tiled(worked("unit"), 3, (1, 0, 0), ()))
        self.assertIn("'unit' tiled 3 times, step (1, 0, 0)",
                      tiled.describe())
        self.assertNotIn("read from", bare.describe())


class VerifyTests(unittest.TestCase):
    """``Circuit.verify`` is the standing check's, handed every argument."""

    def test_verify_hands_everything_to_the_standing_check(self):
        calls = []
        standing = types.ModuleType(
            "heaton_voxel.craft.build.machines.standing")

        def verify(circuit, save, **arguments):
            calls.append((circuit, save, arguments))
            return ["a complaint"]

        standing.verify = verify
        placed = lamp_line().at(0, 63, 0)
        with mock.patch.dict(sys.modules, {standing.__name__: standing}):
            found = placed.verify("the save", overlay={(0, 64, 0): "stone"},
                                  dimension="minecraft:the_nether",
                                  at_rest=True, signals=True)
            plain = placed.verify("the save")
        self.assertEqual(found, ["a complaint"])
        self.assertEqual(plain, ["a complaint"])
        self.assertEqual(calls, [
            (placed, "the save", {"overlay": {(0, 64, 0): "stone"},
                                  "dimension": "minecraft:the_nether",
                                  "at_rest": True, "signals": True}),
            (placed, "the save", {"overlay": None, "dimension": None,
                                  "at_rest": False, "signals": False}),
        ])


def world_answers(p: Circuit) -> tuple:
    """What a placed circuit answers of the world: its cells, volume, ports
    and nets, and the digest of its layout as placed."""
    return (p.world_cells(), p.world_volume(), p.world_ports(),
            p.world_nets(), p.placed_digest())


def turned_route(schematic, frame: Frame):
    """``schematic`` turned as ``frame`` turns a circuit, by the schematic
    route: flipped along x when the frame is mirrored, then rotated its
    quarter turns."""
    if frame.mirrored:
        schematic = schematic.flipped("x")
    return schematic.rotated(90 * frame.quarters)


def box_cells(low, high):
    """Every cell of the box from ``low`` to ``high``, in (y, z, x)
    order."""
    return [(x, y, z) for y in range(low[1], high[1] + 1)
            for z in range(low[2], high[2] + 1)
            for x in range(low[0], high[0] + 1)]


class FrameTests(MachineSceneCase):
    """Eight frames agree with the schematic route: every sample turned by
    each of the eight, its schematic the unturned one flipped and rotated,
    stamped into a world as exactly what it places, read back as itself and
    re-derived from its cells alone to the same states; its other hand the
    same as the other hand of its frame; and the digest of each schematic
    it writes the digest it carries."""

    def test_a_turned_circuits_schematic_is_its_schematic_turned(self):
        for name, c in SAMPLES.items():
            route = c.to_schematic(5023)
            for facing, mirrored in FRAMES:
                frame = Frame((7, 64, -2), facing, mirrored=mirrored)
                with self.subTest(name=name, frame=frame):
                    own = c.turned(frame).to_schematic(5023)
                    turned = turned_route(route, frame)
                    self.assertEqual((own.size, own.offset),
                                     (turned.size, turned.offset))
                    self.assertSequencesEqual(cells_of(own).items(),
                                              cells_of(turned).items())
                    further = turned.rotated(90)
                    self.assertNotEqual(
                        (further.size, further.offset, cells_of(further)),
                        (own.size, own.offset, cells_of(own)),
                        "a quarter turn more disagrees: the comparison is "
                        "one that can fail")

    def test_a_stamp_places_what_the_frame_places_and_reads_back(self):
        glass = BlockState("minecraft:glass")
        for name, c in SAMPLES.items():
            _, save = self.scene()
            b = Builder(save)
            for origin, (facing, mirrored) in zip(SLOTS, FRAMES):
                frame = Frame(origin, facing, mirrored=mirrored)
                p = c.turned(frame)
                cells, volume = p.world_cells(), p.world_volume()
                box = box_cells(*p.box())
                for cell in box:
                    save.set_block(*cell, glass)
                b.stamp(c.to_schematic(5023), origin,
                        rotate=90 * frame.quarters,
                        mirror="x" if mirrored else None)
                with self.subTest(name=name, frame=frame):
                    wrong = []
                    for cell in box:
                        found = save.get_block(*cell).canonical()
                        want = cells.get(cell) or (AIR if cell in volume
                                                   else glass)
                        if found != want:
                            wrong.append((cell, found, want))
                    self.assertEqual(wrong, [], "the box holds the cells, "
                                     "air in the volume and nothing else")
                    for cell in box:
                        if cell not in cells and cell not in volume:
                            save.set_block(*cell, AIR)
                    read = Circuit.read(save, *p.box(), frame=frame)
                    self.assertEqual(read.layout_digest(), c.layout_digest())
                    self.assertEqual(read.placed_digest(), p.placed_digest())
                    self.assertEqual(read.world_cells(), cells)
                    again = Circuit.from_schematic(
                        p.to_schematic(5023), intent=False)
                    self.assertEqual(again.at(*frame.origin).world_cells(),
                                     cells, "the wire rule and the "
                                            "connection rule commute with "
                                            "the frame")

    def test_the_other_hand_is_the_frames_other_hand(self):
        for name, c in SAMPLES.items():
            other = c.mirrored()
            for facing, mirrored in FRAMES:
                frame = Frame((3, 64, 5), facing, mirrored=mirrored)
                toggled = Frame((3, 64, 5), facing, mirrored=not mirrored)
                with self.subTest(name=name, frame=frame):
                    self.assertEqual(world_answers(other.turned(frame)),
                                     world_answers(c.turned(toggled)))

    def test_ports_face_where_the_frame_heads_their_faces(self):
        for name, c in SAMPLES.items():
            for facing, mirrored in FRAMES:
                frame = Frame((3, 64, 5), facing, mirrored=mirrored)
                ports = c.turned(frame).world_ports()
                for port in c.ports.values():
                    with self.subTest(name=name, frame=frame, port=port.name):
                        self.assertEqual(ports[port.name].face,
                                         frame.heading(port.face))

    def test_a_placed_circuit_placed_again_is_placed_by_both_frames(self):
        for name, c in SAMPLES.items():
            for (f1, m1), (f2, m2) in itertools.product(FRAMES, repeat=2):
                inner = Frame((2, 5, -1), f1, mirrored=m1)
                outer = Frame((-6, 60, 9), f2, mirrored=m2)
                with self.subTest(name=name, inner=inner, outer=outer):
                    twice = c.turned(inner).turned(outer)
                    self.assertEqual(twice, c.turned(inner.within(outer)))
                    expected = {}
                    for cell in c.blocks:
                        x, y, z = outer.cell(*inner.cell(*cell))
                        expected[(x, y + 1, z)] = cell
                    self.assertEqual(sorted(twice.world_cells()),
                                     sorted(expected))

    def test_every_schematic_a_circuit_writes_digests_as_the_circuit(self):
        for name, c in SAMPLES.items():
            with self.subTest(name=name):
                self.assertEqual(schematic_digest(c.to_schematic(5023)),
                                 c.layout_digest())
            for facing, mirrored in FRAMES:
                p = c.turned(Frame((-9, 70, 13), facing, mirrored=mirrored))
                with self.subTest(name=name, frame=p.frame):
                    self.assertEqual(schematic_digest(p.to_schematic(5023)),
                                     p.placed_digest())
                    self.assertEqual(p.layout_digest(), c.layout_digest())
        moved = SAMPLES["lamp line"].to_schematic(5023)
        moved.set_block(4, 1, 0, "minecraft:glass")
        self.assertNotEqual(schematic_digest(moved),
                            SAMPLES["lamp line"].layout_digest(),
                            "one cell changed is another layout")


class FinishTests(MachineSceneCase):
    """A circuit settles what its neighbors decide over itself alone, so
    ``finish()`` has nothing of its own to change: every sample stamped in
    the eight frames comes through the aftercare as it went in."""

    def test_finish_changes_no_circuit_cell(self):
        for name, c in SAMPLES.items():
            with self.subTest(name=name):
                _, save, b, placed = stamping(self, c)
                expected = sorted(itertools.chain.from_iterable(
                    p.world_cells().items() for p in placed.values()))
                before = [(cell, save.get_block(*cell))
                          for cell, _ in expected]
                done = b.finish()
                after = [(cell, save.get_block(*cell))
                         for cell, _ in expected]
                self.assertSequencesEqual(after, before,
                                          "a cell finish() changed")
                self.assertSequencesEqual(
                    [(cell, state.canonical()) for cell, state in after],
                    expected, "every state as placed, play properties too")
                self.assertEqual(done.connections.total_updated, 0)
                self.assertTrue(done.connections.complete)
                self.assertEqual(done.unsupported, [],
                                 "the game keeps every block of the sample")


class WordTests(unittest.TestCase):
    """Each sample says itself in words, and its picture as text, with no
    namespace and none of the words only a verdict may say."""

    #: A few of each sample's lines, written out.
    PHRASES = {
        "lamp line": (
            "lamp line: 10 blocks, 5 across by 2 up by 1 out",
            "  5 smooth_stone (casing), 2 dust, 1 repeater, 1 lever, 1 lamp",
            "  repeater at (3, 0, 0) toward east, delay 1",
            "ports:",
            "  light: lever at (0, 0, 0) to lamp at (4, 0, 0)"),
        "dust shapes": (
            "  20 stone (casing), 1 smooth_stone, 8 dust, 1 torch, 1 lamp",
            "  lamp at (2, 0, 3), lit",
            "  glow: torch at (0, 0, 1) to lamp at (2, 0, 3), at least 10"),
        "garden corner": (
            "ports: none", "nets: none",
            "volume: 3 cells kept clear: 2 access, 1 clear"),
        "torch inverter": (
            "  lever at (0, 0, 0) on the block to its east, off",
            "  oak_button at (0, 1, 1) on the block above it, handle south",
            "  press: hand at (0, 1, 1), face west, stood at (-1, -1, 1)"),
        "repeater chain": (
            "  repeater at (5, 0, 0) toward east, delay 2",
            "'link' tiled 3 times, step (2, 0, 0)"),
        "switch and lamp": (
            "joined from 2 circuits: 'switch' and 'lamp'; a join is a layout "
            "of its own, and its members' verdicts are not its own",),
    }

    def test_each_sample_says_itself(self):
        self.assertEqual(sorted(self.PHRASES), sorted(SAMPLES))
        for name, c in SAMPLES.items():
            with self.subTest(name=name):
                lines = c.describe().splitlines()
                for phrase in self.PHRASES[name]:
                    self.assertIn(phrase, lines)
                self.assertTrue(lines[-1].startswith(
                    f"layout {c.layout_digest()[:12]}, class "
                    f"{c.class_digest()[:12]}"))

    def test_a_stone_casing_is_named_as_natural_ground(self):
        line = ("  stone is natural ground, which a later grade, road or cut "
                "takes without being told")
        self.assertEqual(
            SAMPLES["dust shapes"].describe().splitlines().count(line), 1)
        for name in SAMPLES:
            if name != "dust shapes":
                self.assertNotIn("natural ground", SAMPLES[name].describe(),
                                 name)

    def test_the_lamp_lines_text_is_appendix_bs(self):
        line = SAMPLES["lamp line"]
        for mode in MACHINE_MODES:
            with self.subTest(mode=mode):
                self.assertEqual(line.text(0, mode=mode),
                                 GOLDEN[(mode, "unplaced")])
                self.assertEqual(line.turned(WEST).text(0, mode=mode),
                                 GOLDEN[(mode, "west")])
        self.assertEqual(line.text(-1).splitlines()[2], "0 ##########")

    def test_no_text_of_1c_says_what_only_a_verdict_may(self):
        """Beside the scan every machine module is held to, 1c's own rule
        (its spec, 1.3): no string of a module of its -- a message, a repr,
        a legend, a docstring -- says works, working, verified, valid,
        correct or passes."""
        words = re.compile(r"(?<![\w./])(works|working|verified|valid|"
                           r"correct|passes)(?!\w)(?!\.[A-Za-z])",
                           re.IGNORECASE)
        files = [os.path.join("heaton_voxel", "craft", "build", "machines",
                              name)
                 for name in ("layout.py", "parts.py", "circuit.py",
                              "catalog.py", "rigs.py")]
        files += [os.path.join("heaton_voxel", "craft", "render.py"),
                  os.path.join("examples", "circuits.py")]
        found = []
        for path in files:
            with open(os.path.join(_ROOT, path), encoding="utf-8") as handle:
                tree = ast.parse(handle.read(), filename=path)
            for node in ast.walk(tree):
                if isinstance(node, ast.Constant) and isinstance(node.value,
                                                                  str):
                    found += [f"{path}:{node.lineno}: {match.group(1)!r}"
                              for match in words.finditer(node.value)]
        self.assertEqual(found, [])

    def test_no_sample_says_a_namespace_or_a_verdicts_word(self):
        for name, c in SAMPLES.items():
            (_, low, _), (_, high, _) = c.bounds()
            said = [c.describe(), c.turned(WEST).describe()] + [
                c.text(up, mode=mode, legend=True)
                for up in range(low, high + 1) for mode in MACHINE_MODES]
            for text in said:
                with self.subTest(name=name, text=text.splitlines()[-1]):
                    self.assertNotIn("minecraft:", text)
                    self.assertEqual(barred_words(text), [])


class ExampleTests(unittest.TestCase):
    """``examples/circuits.py``: every sample in words and as text, and one
    written as a ``.schem`` and a structure ``.nbt`` that read back."""

    def run_example(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = circuits.main(argv)
        return code, out.getvalue(), err.getvalue()

    def folder(self) -> str:
        directory = tempfile.mkdtemp(prefix="circuits-example-")
        self.addCleanup(shutil.rmtree, directory, ignore_errors=True)
        return directory

    def test_every_sample_in_words_and_as_text(self):
        code, out, err = self.run_example([])
        self.assertEqual((code, err), (0, ""))
        for name, c in SAMPLES.items():
            with self.subTest(name=name):
                self.assertIn(c.describe() + "\n", out)
                self.assertIn("\n" + c.text() + "\n", out)
                self.assertIn("\n" + c.text(-1) + "\n", out)
        self.assertEqual(out, "\n\n\n".join(
            circuits.show(c) for c in SAMPLES.values()) + "\n")
        self.assertTrue(out.startswith(
            "lamp line: 10 blocks, 5 across by 2 up by 1 out\n"))
        # Each sample's words, then every row of its blocks, the floor
        # course first and the top row last, and the next sample after.
        start = 0
        for name, c in SAMPLES.items():
            with self.subTest(name=name):
                start = out.index(c.describe() + "\n\n", start)
                ups = [u for _, u, _ in c.blocks]
                for up in range(min(ups), max(ups) + 1):
                    row = "\n" + c.text(up) + "\n"
                    found = out.find(row, start)
                    self.assertGreater(found, start, (name, up))
                    start = found
        rows = 0
        for c in SAMPLES.values():
            ups = [u for _, u, _ in c.blocks]
            rows += max(ups) - min(ups) + 1
        self.assertEqual(out.count("\ny="), rows,
                         "one text a row of each sample, and no more")
        self.assertIn(GOLDEN[("kind", "unplaced")], out)
        self.assertNotIn("minecraft:", out)
        self.assertEqual(barred_words(out), [])

    def test_one_sample_in_another_view(self):
        code, out, err = self.run_example(
            ["--sample", "torch inverter", "--mode", "fault", "--legend"])
        self.assertEqual((code, err), (0, ""))
        inverter = SAMPLES["torch inverter"]
        self.assertEqual(out, circuits.show(inverter, mode="fault",
                                            legend=True) + "\n")
        self.assertIn(inverter.text(0, mode="fault", legend=True), out)
        self.assertIn("(3, 0, 1) light_weighted_pressure_plate: not judged "
                      "(no rest rule for a light weighted pressure plate "
                      "before phase 4)", out.splitlines())
        self.assertNotIn("lamp line", out)
        self.assertEqual(barred_words(out), [])
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                circuits.main(["--sample", "no such sample"])
            with self.assertRaises(SystemExit):
                circuits.main(["--mode", "pictures"])

    def test_a_sample_written_reads_back(self):
        directory = self.folder()
        schem = os.path.join(directory, "line.schem")
        nbt = os.path.join(directory, "line.nbt")
        code, out, err = self.run_example(["--schem", schem, "--nbt", nbt])
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out.splitlines()[-2:], [
            f"wrote 'lamp line' to {schem} as a .schem, its intent with it",
            f"wrote 'lamp line' to {nbt} as a structure .nbt, its cells "
            f"alone"])
        line = SAMPLES["lamp line"]
        back = Circuit.from_schematic(Schematic.load(schem))
        self.assertEqual(intent(back), intent(line))
        self.assertEqual(back, line)
        cells = Circuit.from_schematic(Schematic.load(nbt))
        self.assertEqual(cells.layout_digest(), line.layout_digest())
        self.assertEqual((dict(cells.ports), cells.nets, cells.casing),
                         ({}, (), frozenset()))
        self.assertIn("read from a structure file: no ports, nets, casing or "
                      "name came with it", cells.describe())
        code, _, err = self.run_example(["--sample", "dust shapes",
                                         "--schem", schem])
        self.assertEqual((code, err), (0, ""))
        shapes = Circuit.from_schematic(Schematic.load(schem))
        self.assertEqual(intent(shapes), intent(SAMPLES["dust shapes"]))

    def test_a_file_that_cannot_be_written_is_said_and_exits_1(self):
        path = os.path.join(self.folder(), "no such folder", "line.schem")
        code, out, err = self.run_example(["--schem", path])
        self.assertEqual(code, 1)
        self.assertTrue(err.startswith(
            f"error: 'lamp line' could not be written to {path}: "), err)
        self.assertFalse(os.path.exists(path))


if __name__ == "__main__":
    unittest.main()
