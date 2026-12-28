"""Tests for craft.build.machines.circuit: a machine's parts as one value.

A circuit gathers parts, declares its ports, nets and volume, settles what
its neighbors decide over itself alone, is placed by a frame as a piece of
furniture is, and carries the digests a verdict is pinned to. What it
settles, where it lays each cell and what each digest's text is are written
out here literally -- the worked digests from the layout format's own
examples, the connection shapes from the game's rule as the lower tier's
generated tables answer it -- never read back from the code under test.

The layout text's format 2, for a layout holding block entities or
entities, is written out over literal tails, which the layout writes as
given: those texts pin this library's own words, never a value's
rendering. Format 1 is held byte for byte with both sections None or
empty, to the worked digests and to every shipped verdict a rig or a
catalog rule pins with no contents.

The connection shapes a circuit settles are held to the lower tier's own
pass over a world the same cells are set into, and its dust to the game's
answers written out cell by cell. The construction, settlement and
composition tests build their circuits here; the schematic round trips and
the reads run over ``examples/circuits.py``'s eight samples, every one in
every frame where a frame matters -- the two last holding what their blocks
hold and the entities that stand in them, so every class that walks the
samples carries contents and occupants too.

Over those samples the eight frames are held to the schematic route -- a
turned circuit's schematic is its schematic flipped and rotated, a stamp of
it places exactly what the frame places and reads back as itself, and its
cells alone re-derive its states -- the digest of each schematic a sample
writes, read as the game reads it, is its layout digest unplaced and its
placed digest in each frame, ``finish()`` changes none of their cells and
nothing their blocks and entities hold, they say themselves in words and
as text with no namespace and none of a verdict's words, and the example
prints and writes them. Every block entity and entity a sample holds is a
case of ``fixtures/contents.json``, read off the game's own save of that
case, so what a sample's schematic stores of each is held to the game's
text for it; a case taken out of the fixture fails that by name.

A circuit holding what its blocks hold and the entities that stand in it
is built in each test that needs one, from the contents values of
``craft.contents``. Where the game keeps an item frame or a cart is held to
the generated facts read off the jar -- what a frame hangs on is solid,
what a cart rests on has a collision reaching the top of its cell, each
premise asserted beside the case -- and what rises into a frame's cell
from below to the collision shapes ``fixtures/block_shapes.json`` vendors,
over every state the game has, and that no two frames of a circuit meet,
as the jar's ``canCoexist`` asks of each, to the boxes it gives a frame;
how a frame turns is held to what the jar's ``HangingEntity.rotate`` and
``mirror`` do: its direction turns, and what it holds and how far that is
turned do not. The canonical text a layout line carries for what each
holds is this library's own, and the tests that write it out say so.

Such a circuit goes through a schematic, a file and a world and comes back
as itself: what its schematic stores of each block entity and entity is
held to the game's own text for that case in ``fixtures/contents.json``,
never to this code's rendering -- though of what places an entity the game
computes only a frame's ``Pos`` and ``Rotation`` as it loads it, and keeps
a cart's ``Pos`` and ``OnGround`` as this library placed it, which shows
only that a cart loads as given; the digest of its schematic, read as the
game reads it, is its layout digest, unplaced and placed in the eight
frames; the frame route and the schematic route agree on every entity as
it is read; and a read off a world takes each block entity at its own
chunk's DataVersion and each entity at its entity chunk's, so a box over a
26.2 and a 26.3 chunk reads both, and refuses what no part holds -- a
block entity read raw, one left stale under a block that keeps none of its
type, a version nothing was read at, a moved hopper, two entities in one
cell, an entity a later phase brings a part for -- naming each, and stops
at entity storage it cannot read, naming the chunk, rather than read a box
with no entities in it. The refusals' words are this library's own, and
the tests that write them out say so.
"""

from __future__ import annotations

import ast
import contextlib
import copy
import functools
import gzip
import hashlib
import io
import itertools
import inspect
import math
import os
import pickle
import re
import shutil
import struct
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
from fixtures.contents_cases import read_contents  # noqa: E402
from heaton_voxel.blocks import (  # noqa: E402
    AIR_BLOCKS,
    BLOCK_BIOMES_DATA_VERSION,
    BlockState,
)
from heaton_voxel.craft.block_facts import (  # noqa: E402
    FACES,
    block_entity_of,
    classes_of,
    facts,
    mechanics,
)
from heaton_voxel.craft.block_registry import BLOCK_IDS  # noqa: E402
from heaton_voxel.craft.build.machines import (  # noqa: E402
    circuit as circuit_module,
)
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    _meets_frame,
    _MOVING_PISTON,
    _rebuilt_circuit,
    casing_class,
    casing_members,
    Circuit,
    Flight,
    Found,
    HAND,
    Joined,
    LAYOUT_FORMAT,
    Net,
    NET_KINDS,
    Port,
    PORT_KINDS,
    Stroke,
    Tiled,
    Tiles,
    VOLUMES,
)
from heaton_voxel.craft.build.machines import (  # noqa: E402
    HopperRun,
    LampSwitch,
    PistonDoor,
    RetractableBridge,
)
from heaton_voxel.craft.build.machines import casing as casing_roles  # noqa: E402
from heaton_voxel.craft.build.machines.layout import (  # noqa: E402
    CONTENTS_FORMAT,
    LAYOUT_HEADER,
    layout_digest,
    layout_format,
    layout_text,
    state_text,
)
from heaton_voxel.craft.build.machines.parts import (  # noqa: E402
    _found,
    _inferred,
    Part,
    PART_KINDS,
)
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    schematic_digest,
)
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.contents import (  # noqa: E402
    Contents,
    Occupant,
    Stack,
)
from heaton_voxel.craft.errors import (  # noqa: E402
    IllegalBlock,
    IllegalItem,
    Refused,
)
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.render import MACHINE_MODES  # noqa: E402
from heaton_voxel.craft.style import Mix  # noqa: E402
from heaton_voxel.nbt import (  # noqa: E402
    NBTError,
    TAG_COMPOUND,
    TAG_DOUBLE,
    TAG_END,
    TAG_INT,
    TAG_INT_ARRAY,
    TagByte,
    TagCompound,
    TagDouble,
    TagInt,
    TagIntArray,
    TagList,
    TagString,
)
from heaton_voxel.schem import Schematic  # noqa: E402
from heaton_voxel.snbt import parse_snbt, to_snbt  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from tests.machine_scene import MachineSceneCase  # noqa: E402
from tests.test_machine_text import GOLDEN, WEST  # noqa: E402
from tests.test_machine_words import barred_words  # noqa: E402
from tests.test_hopper_run import (  # noqa: E402
    LAYOUT_DIGEST as RUN_LAYOUT_DIGEST,
    STONE as RUN_STONE,
)
from tests.test_lamp_switch import (  # noqa: E402
    LAYOUT_DIGEST as SWITCH_LAYOUT_DIGEST,
    STONE as SWITCH_STONE,
)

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

#: The format-2 worked example: a chest on smooth stone, its block entity
#: given the literal tail ``minecraft:chest {}``.
CHEST_TEXT = (
    "heaton-voxel circuit layout 2\n"
    "size 1 2 1\n"
    "0 0 0 minecraft:smooth_stone\n"
    "0 1 0 minecraft:chest[facing=north,type=single,waterlogged=false]\n"
    "block_entity 0 1 0 minecraft:chest {}\n")
CHEST_DIGEST = ("3b724ae2dac4459245854416d7b1047e"
                "ae1ff374bf22fdd57e8203e8c64479ff")

#: Literal tails, shaped as a caller renders them -- a block entity's type
#: and the canonical text of its contents; an entity's type, the side of
#: its cell it hangs on or ``-``, and the canonical text of the occupant.
#: The layout writes a tail as given, so none is read from code that
#: renders one.
INGOTS = '{Items:[{Slot:0b,count:64,id:"minecraft:iron_ingot"}]}'
FRAME = ('minecraft:item_frame south '
         '{Item:{count:1,id:"minecraft:iron_ingot"},ItemRotation:3b}')

#: The text of :func:`store`, wherever it stands: format 1's size and cell
#: lines, then the block entities by their cells' ``(y, z, x)``, then the
#: entities by their anchors' ``(y, z, x)`` and tail -- the two frames
#: north of the chest, at an offset below 0, and the two plain carts alike
#: above the box, past its size.
STORE_TEXT = (
    "heaton-voxel circuit layout 2\n"
    "size 2 2 2\n"
    "0 0 0 minecraft:smooth_stone\n"
    "1 0 0 minecraft:chest[facing=north,type=single,waterlogged=false]\n"
    "1 0 1 minecraft:comparator[facing=north,mode=compare,powered=false]\n"
    "0 1 0 minecraft:hopper[enabled=true,facing=east]\n"
    "1 1 0 minecraft:hopper[enabled=true,facing=down]\n"
    f"block_entity 1 0 0 minecraft:chest {INGOTS}\n"
    "block_entity 1 0 1 minecraft:comparator {OutputSignal:1}\n"
    "block_entity 0 1 0 minecraft:hopper {TransferCooldown:0}\n"
    "block_entity 1 1 0 minecraft:hopper {}\n"
    "entity 1 0 -1 minecraft:item_frame down {}\n"
    f"entity 1 0 -1 {FRAME}\n"
    f"entity 0 0 1 minecraft:hopper_minecart - {INGOTS}\n"
    "entity 1 2 0 minecraft:minecart - {}\n"
    "entity 1 2 0 minecraft:minecart - {}\n")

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


#: The item every circuit holding contents here carries.
INGOT = "minecraft:iron_ingot"

#: The block entities and entities :func:`holding` puts in its cells, as
#: the contents values say them: a hopper of 64 ingots at its rest
#: cooldown, a chest of one, the comparator reading it, an item frame
#: holding an ingot turned three eighths on the hopper's south side, an
#: empty frame lying on the chest, and a hopper cart of five on the hopper.
HELD = {(0, 0, 0): Contents.hopper([Stack(INGOT, 64)], cooldown=0),
        (1, 0, 0): Contents.chest([Stack(INGOT)]),
        (2, 0, 0): Contents.comparator(1)}
STANDING = {(0, 0, 1): Occupant.item_frame(Stack(INGOT), on="north",
                                           rotation=3),
            (0, 1, 0): Occupant.minecart("hopper", [Stack(INGOT, 5)]),
            (1, 1, 0): Occupant.item_frame(on="down")}


def holding_parts(*, floor: bool = True) -> list:
    """:func:`holding`'s parts: with ``floor``, its smooth stone course."""
    return ([stone((a, -1, 0)) for a in range(3)] if floor else []) + [
        Part.hopper((0, 0, 0), into="east", items=[Stack(INGOT, 64)]),
        Part.chest((1, 0, 0), front="north", items=[Stack(INGOT)]),
        Part.comparator((2, 0, 0), toward="east", powered=True, output=1),
        Part.frame((0, 0, 1), on="north", item=Stack(INGOT), turns=3),
        Part.frame((1, 1, 0), on="down"),
        Part.cart((0, 1, 0), kind="hopper", items=[Stack(INGOT, 5)])]


def holding(**changes) -> Circuit:
    """A hopper of ingots facing east into a chest of one, which a
    comparator reads, powered at 1, on a smooth stone course; an item frame
    hung on the hopper's south side holding an ingot turned 3, an empty one
    lying on the chest, and a hopper cart on the hopper; an item_in port
    into the hopper from the west and an items net from it to the chest.
    ``changes`` replaces any of its constructor's arguments."""
    arguments = {"parts": holding_parts(), "name": "holding",
                 "ports": [Port("in", (0, 0, 0), "west", "item_in")],
                 "nets": [Net("carry", ((0, 0, 0),), ((1, 0, 0),),
                              kind="items")]}
    arguments.update(changes)
    parts = arguments.pop("parts")
    return Circuit(parts, **arguments)


#: :func:`holding`'s layout text, written out: format 1's size and cell
#: lines under format 2's header, then each block entity's line by its
#: cell's ``(y, z, x)`` and each entity's by its cell's, the frame on the
#: chest and the cart above the box past its size. The canonical texts are
#: the contents values' own.
HOLDING_TEXT = (
    "heaton-voxel circuit layout 2\n"
    "size 3 2 1\n"
    "0 0 0 minecraft:smooth_stone\n"
    "1 0 0 minecraft:smooth_stone\n"
    "2 0 0 minecraft:smooth_stone\n"
    "0 1 0 minecraft:hopper[enabled=true,facing=east]\n"
    "1 1 0 minecraft:chest[facing=north,type=single,waterlogged=false]\n"
    "2 1 0 minecraft:comparator[facing=west,mode=compare,powered=true]\n"
    'block_entity 0 1 0 minecraft:hopper {Items:[{Slot:0b,count:64,'
    'id:"minecraft:iron_ingot"}],TransferCooldown:0}\n'
    'block_entity 1 1 0 minecraft:chest {Items:[{Slot:0b,count:1,'
    'id:"minecraft:iron_ingot"}]}\n'
    "block_entity 2 1 0 minecraft:comparator {OutputSignal:1}\n"
    'entity 0 1 1 minecraft:item_frame north {Item:{count:1,'
    'id:"minecraft:iron_ingot"},ItemRotation:3b}\n'
    'entity 0 2 0 minecraft:hopper_minecart - {Items:[{Slot:0b,count:5,'
    'id:"minecraft:iron_ingot"}]}\n'
    "entity 1 2 0 minecraft:item_frame down {}\n")

#: :func:`holding` laid facing west from the floor block (10, 60, 10): a
#: quarter turn takes local across to south and out to west, so the course
#: runs south, every facing turns a quarter, and the frame hung on the
#: hopper's south side hangs on its west side, ``on`` the block to the
#: frame's east; the frame lying on the chest still lies on it.
HOLDING_WEST_TEXT = (
    "heaton-voxel circuit layout 2\n"
    "size 1 2 3\n"
    "0 0 0 minecraft:smooth_stone\n"
    "0 0 1 minecraft:smooth_stone\n"
    "0 0 2 minecraft:smooth_stone\n"
    "0 1 0 minecraft:hopper[enabled=true,facing=south]\n"
    "0 1 1 minecraft:chest[facing=east,type=single,waterlogged=false]\n"
    "0 1 2 minecraft:comparator[facing=north,mode=compare,powered=true]\n"
    'block_entity 0 1 0 minecraft:hopper {Items:[{Slot:0b,count:64,'
    'id:"minecraft:iron_ingot"}],TransferCooldown:0}\n'
    'block_entity 0 1 1 minecraft:chest {Items:[{Slot:0b,count:1,'
    'id:"minecraft:iron_ingot"}]}\n'
    "block_entity 0 1 2 minecraft:comparator {OutputSignal:1}\n"
    'entity -1 1 0 minecraft:item_frame east {Item:{count:1,'
    'id:"minecraft:iron_ingot"},ItemRotation:3b}\n'
    'entity 0 2 0 minecraft:hopper_minecart - {Items:[{Slot:0b,count:5,'
    'id:"minecraft:iron_ingot"}]}\n'
    "entity 0 2 1 minecraft:item_frame down {}\n")


def handed_holding() -> Circuit:
    """A circuit holding contents and entities that no mirror maps onto
    itself, with a frame hung on each horizontal axis: a hopper of ingots
    facing east, a comparator holding 4 east of it, a frame holding an
    ingot turned 5 on the comparator's east side, a glow frame on the
    hopper's west side, an empty one on its north side, and a plain cart
    on the hopper."""
    return Circuit([stone((0, -1, 0)), stone((1, -1, 0)),
                    Part.hopper((0, 0, 0), into="east",
                                items=[Stack(INGOT, 64)]),
                    Part.comparator((1, 0, 0), toward="east", output=4),
                    Part.frame((2, 0, 0), on="west", item=Stack(INGOT),
                               turns=5),
                    Part.frame((-1, 0, 0), on="east", glow=True),
                    Part.frame((0, 0, -1), on="south"),
                    Part.cart((0, 1, 0), kind="plain")], name="m")


def stocked() -> Circuit:
    """A circuit each of whose block entities and entities holds what a
    case of ``fixtures/contents.json`` holds (:data:`STOCKED`), so what its
    schematic stores is held to the game's own text for that case: a hopper
    at rest facing east into a chest of 64 ingots, which a comparator
    holding 5 reads, on a smooth stone course; an item frame of one ingot
    turned 3, hung on the south side of its cell on a stone block, and a
    hopper cart of 64 ingots standing on the course."""
    return Circuit(
        [stone((a, -1, o)) for a in range(4) for o in range(2)]
        + [Part.hopper((0, 0, 0), into="east"),
           Part.chest((1, 0, 0), front="north", items=[Stack(INGOT, 64)]),
           Part.comparator((2, 0, 0), toward="east", output=5),
           Part.block((3, 0, 1), "minecraft:stone"),
           Part.frame((3, 0, 0), on="south", item=Stack(INGOT), turns=3),
           Part.cart((2, 0, 1), kind="hopper", items=[Stack(INGOT, 64)])],
        name="stocked")


#: The case of ``fixtures/contents.json`` each local cell of
#: :func:`stocked` holds: its three block entities, then its two entities.
STOCKED = {(0, 0, 0): "hopper.rest", (1, 0, 0): "chest.one_stack",
           (2, 0, 0): "comparator.output_5"}
STOCKED_ENTITIES = {(3, 0, 0): "frame.item", (2, 0, 1): "cart.hopper_items"}


def hopper_line() -> Circuit:
    """HopperRun's shape, built here: five hoppers on a smooth stone casing
    course, three facing south and two facing east round the corner, into
    a chest facing north; 64 ingots in the first, an ``item_in`` port into
    it from above, and an items net from it to the chest."""
    return Circuit(
        [stone((0, -1, o), casing=True) for o in range(4)]
        + [stone((a, -1, 3), casing=True) for a in (1, 2)]
        + [Part.hopper((0, 0, 0), into="south", items=[Stack(INGOT, 64)])]
        + [Part.hopper((0, 0, o), into="south") for o in (1, 2)]
        + [Part.hopper((a, 0, 3), into="east") for a in (0, 1)]
        + [Part.chest((2, 0, 3), front="north")],
        name="hopper line",
        ports=[Port("in", (0, 0, 0), "up", "item_in")],
        nets=[Net("carry", ((0, 0, 0),), ((2, 0, 3),), kind="items")])


def frame_and_cart() -> Circuit:
    """The corpus's ``frame.item`` and ``cart.hopper_items`` standing in a
    circuit: an item frame of one ingot turned 3, hung on the south side of
    its cell on a wall of two stone blocks, and a hopper cart of 64 ingots
    standing east of it, on a smooth stone course. A cell west of the
    frame it hangs on the wall's other block, and the cell south of the
    cart is clear. Built here for the tests that move either, and named
    apart from the sample that stands the same two on a stone casing."""
    return Circuit(
        [stone((a, -1, o)) for a in range(3) for o in range(2)]
        + [Part.block((a, 0, 1), "minecraft:stone") for a in range(2)]
        + [Part.frame((1, 0, 0), on="south", item=Stack(INGOT), turns=3),
           Part.cart((2, 0, 0), kind="hopper", items=[Stack(INGOT, 64)])],
        name="frame on a wall")


def furnaces() -> Circuit:
    """Two empty furnaces facing north side by side on smooth stone: laid
    across a seam between chunks of two versions, one in each."""
    return Circuit([stone((0, -1, 0)), stone((1, -1, 0)),
                    Part.furnace((0, 0, 0), front="north"),
                    Part.furnace((1, 0, 0), front="north")],
                   name="two furnaces")


#: The sides an item frame hangs on.
HANGS_ON = ("down", "up", "north", "south", "east", "west")

#: How far up its own cell an item frame's pop box starts, in sixteenths,
#: by the side the frame hangs on: ``ItemFrame.getPopBox`` is
#: ``createBoundingBox(pos, direction, false)``, a box 0.75 by 0.75 by
#: 0.0625 centered 0.46875 from the cell's center toward what the frame
#: hangs on (javap 26.3) -- a sixteenth deep against that side, and the
#: middle twelve sixteenths, 2 to 13, of each other axis.
POP_FLOOR = {"down": 0, "up": 15, "north": 2, "south": 2, "east": 2,
             "west": 2}

#: The sixteenths 2 to 13 of one row of a face mask.
_MIDDLE = sum(1 << v for v in range(2, 14))

#: The bits of a collision face mask a frame's pop box lies over, by the
#: face of the block under the frame's cell that shows it: a mask's bit
#: ``u * 16 + v`` is the sixteenth ``(u, v)`` -- ``(x, z)`` on a down face,
#: ``(x, y)`` on a north or south one, ``(y, z)`` on a west or east one
#: (``fixtures.BlockShape``) -- so the box's middle twelve sixteenths of
#: ``x`` and ``z`` on the down face, of ``x`` on a north or south one and of
#: ``z`` on a west or east one.
POP_FACES = {"down": sum(_MIDDLE << (16 * u) for u in range(2, 14)),
             "north": sum(0xFFFF << (16 * u) for u in range(2, 14)),
             "south": sum(0xFFFF << (16 * u) for u in range(2, 14)),
             "west": sum(_MIDDLE << (16 * u) for u in range(16)),
             "east": sum(_MIDDLE << (16 * u) for u in range(16))}


def meets_pop_box(shape, on: str) -> bool:
    """Whether a block of the vendored ``shape``, standing in the cell
    under an item frame's own, meets the frame's pop box, ``on`` being the
    side the frame hangs on: its collision rises into the frame's cell
    past the box's lower edge (:data:`POP_FLOOR`) and crosses the box
    there (:data:`POP_FACES`). Where it crosses is read off the layer of
    its collision a face of its own cell shows: for a frame lying on the
    block, or hung under a ceiling over it, its floor, which is its
    footprint all the way up, since a fence, a wall and a shut gate each
    stand from their floor up (javap 26.3: ``CrossCollisionBlock``,
    ``WallBlock`` and ``FenceGateBlock``'s shapes); for a frame hung on a
    side, that side of the block's cell, which shows nothing where the
    block stops short of it."""
    if shape.top - 16 <= POP_FLOOR[on]:
        return False
    face = "down" if on in ("down", "up") else on
    return bool(shape.collision[FACES.index(face)] & POP_FACES[face])


def vendored_shapes(*states) -> dict:
    """``{state text: BlockShape}``: the shape ``fixtures/block_shapes.json``
    vendors for each of ``states``, each a complete state's text."""
    from fixtures import block_shapes

    names = {state.split("[")[0] for state in states}
    found = {}
    for name, properties, shape in block_shapes():
        if name in names:
            text = str(BlockState(name, properties))
            if text in states:
                found[text] = shape
    return found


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
        """``examples/circuits.py``'s eight samples, every one a settled,
        unplaced circuit its constructor makes again from its own parts,
        ports, nets and volume, what its blocks and entities hold with it;
        between them every kind of part a session types -- each but
        ``found``, which only a read makes, phase 3's ``piston``,
        ``slime`` and ``honey``, whose circuits are the motion rigs'
        (``rigs.motion_cases()``) and the retractable bridge's, and group
        1's ``observer`` and ``detector``, group 2's ``trapdoor``, group
        3's ``water``, group 5's ``bulb``, ``lectern`` and ``painting``
        (the jeb door's, the book key's and the painting door's), group
        8's ``note`` (the note sequencer's) and group 9's ``crop`` (the
        piston harvester's), whose
        circuits are the catalog slices built on them, so that no sample's
        layout or schematic moves -- a tiled and a joined circuit,
        an items net, and a circuit holding block entities and one holding
        entities."""
        self.assertEqual(list(SAMPLES), ["lamp line", "dust shapes",
                                         "garden corner", "torch inverter",
                                         "repeater chain", "switch and lamp",
                                         "containers", "frame and cart"])
        for name, c in SAMPLES.items():
            with self.subTest(name=name):
                self.assertIsInstance(c, Circuit)
                self.assertEqual(c.name, name)
                self.assertIsNone(c.frame)
                again = Circuit(c.parts, name=c.name, ports=c.ports.values(),
                                nets=c.nets, volume=c.volume)
                self.assertEqual(again, c)
                self.assertEqual(held(again), held(c))
                self.assertEqual(again.layout_digest(), c.layout_digest())
        self.assertEqual({part.kind for c in SAMPLES.values()
                          for part in c.parts},
                         set(PART_KINDS) - {"found", "piston", "slime",
                                            "honey", "observer", "detector",
                                            "trapdoor", "water", "lectern",
                                            "bulb", "painting", "note",
                                            "crop", "rail", "villager",
                                            "tnt", "stream", "bubbles",
                                            "lava", "turf", "hive",
                                            "sapling", "bed",
                                            "portal"})
        self.assertIsInstance(SAMPLES["repeater chain"].provenance, Tiled)
        self.assertIsInstance(SAMPLES["switch and lamp"].provenance, Joined)
        self.assertEqual([net.kind for net in SAMPLES["containers"].nets],
                         ["items"])
        self.assertEqual(
            {name: (len(c.block_entities), len(c.occupants))
             for name, c in SAMPLES.items()
             if c.block_entities or c.occupants},
            {"containers": (7, 0), "frame and cart": (0, 2)})
        self.assertEqual([c.layout_format for c in SAMPLES.values()],
                         [LAYOUT_FORMAT] * 6 + [CONTENTS_FORMAT] * 2)
        with self.assertRaises(TypeError):
            SAMPLES["another"] = worked()

    def test_the_two_samples_that_hold_hold_what_is_said_of_them(self):
        """The containers, every block part that keeps a block entity, each
        empty and at rest on a smooth stone casing course -- the hopper at
        the cooldown every idle hopper holds once the game has ticked it,
        the comparator's output 0 and the lamp it feeds unlit, every one of
        them judged at rest by the static model and none of them changing
        -- with an items net from the hopper, met from above, to the chest;
        and the frame and cart, an item frame of one iron ingot turned three
        eighths hung on a stone block to its south and a hopper cart of 64
        iron ingots resting on the stone casing beside it, nothing of it
        giving a signal. Each written out here literally; the model's count
        is in this library's own words."""
        ingot = Stack(INGOT)
        boxes = SAMPLES["containers"]
        self.assertEqual(boxes.casing, {(a, -1, o) for a in range(4)
                                        for o in range(2)})
        self.assertEqual({cell: str(state)
                          for cell, state in boxes.blocks.items()
                          if cell[1] == 0}, {
            (0, 0, 0): "minecraft:hopper[enabled=true,facing=east]",
            (1, 0, 0): "minecraft:chest[facing=north,type=single,"
                       "waterlogged=false]",
            (2, 0, 0): "minecraft:comparator[facing=west,mode=compare,"
                       "powered=false]",
            (3, 0, 0): "minecraft:redstone_lamp[lit=false]",
            (0, 0, 1): "minecraft:barrel[facing=up,open=false]",
            (1, 0, 1): "minecraft:furnace[facing=south,lit=false]",
            (2, 0, 1): "minecraft:dropper[facing=up,triggered=false]",
            (3, 0, 1): "minecraft:dispenser[facing=up,triggered=false]"})
        self.assertEqual(dict(boxes.block_entities), {
            (0, 0, 0): Contents.hopper(cooldown=0),
            (1, 0, 0): Contents.empty("minecraft:chest"),
            (2, 0, 0): Contents.comparator(0),
            (0, 0, 1): Contents.empty("minecraft:barrel"),
            (1, 0, 1): Contents.empty("minecraft:furnace"),
            (2, 0, 1): Contents.empty("minecraft:dropper"),
            (3, 0, 1): Contents.empty("minecraft:dispenser")})
        self.assertEqual(dict(boxes.ports), {
            "in": Port("in", (0, 0, 0), "up", "item_in")})
        self.assertEqual(boxes.nets, (
            Net("carry", ((0, 0, 0),), ((1, 0, 0),), kind="items"),))
        self.assertEqual(dict(boxes.occupants), {})
        self.assertIn("8 cells read, 8 judged, 0 would change, 0 not judged",
                      boxes.text(0, mode="fault"))
        standing = SAMPLES["frame and cart"]
        self.assertEqual(standing.casing, {(a, -1, o) for a in range(2)
                                           for o in range(2)})
        self.assertEqual({cell: str(state)
                          for cell, state in standing.blocks.items()},
                         {**{cell: "minecraft:stone"
                             for cell in standing.casing},
                          (0, 0, 1): "minecraft:stone"})
        self.assertEqual(dict(standing.occupants), {
            (0, 0, 0): Occupant.item_frame(ingot, on="south", rotation=3),
            (1, 0, 0): Occupant.minecart("hopper", [Stack(INGOT, 64)])})
        self.assertEqual((dict(standing.block_entities), dict(standing.ports),
                          standing.nets, dict(standing.volume)),
                         ({}, {}, (), {}))
        self.assertTrue(facts("minecraft:stone").solid,
                        "the frame hangs on a solid block")
        self.assertFalse(any(mechanics(state.name, state.properties).source
                             for state in standing.blocks.values()),
                         "nothing of the frame and cart gives a signal")

    def test_the_lamp_line_sample_is_the_one_the_glyph_view_draws(self):
        """The lamp line, as the glyph view's own golden text
        (``tests/test_machine_text.py``) draws it: smooth stone casing under
        a floor lever, two dust, a repeater toward east and a lamp, the
        dust lines along x."""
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
                                        "stand", "walked"))
        self.assertIsNone(Port("p", (0, 0, 0), "up", "power_in").stand)
        self.assertIs(Port("p", (0, 0, 0), "up", "power_in").walked, True,
                      "a port declared with no word on it is walked to")
        self.assertEqual(Net._fields, ("name", "sources", "sinks", "level",
                                       "kind"))
        self.assertIsNone(Net("n", ((0, 0, 0),), ((1, 0, 0),)).level)
        self.assertEqual(NET_KINDS, ("signal", "items"))
        self.assertEqual(Net("n", ((0, 0, 0),), ((1, 0, 0),)).kind, "signal",
                         "a net declared with no kind is a signal net")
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

    # -- what its blocks hold, and what stands in it -------------------------

    def test_a_part_holding_contents_gives_the_circuit_its_block_entity(self):
        """Every block cell whose part holds contents is a block entity of
        the circuit, holding them, in cell order and read-only; the format
        its layout is written in follows."""
        c = holding()
        self.assertEqual(list(c.block_entities.items()), list(HELD.items()))
        self.assertEqual(list(c.occupants.items()), list(STANDING.items()))
        self.assertEqual(c.layout_format, 2)
        with self.assertRaises(TypeError):
            c.block_entities[(0, 0, 0)] = Contents.hopper()
        with self.assertRaises(TypeError):
            c.occupants[(0, 0, 1)] = Occupant.item_frame(on="north")
        self.assertEqual(sorted(c.blocks), sorted(
            [(a, -1, 0) for a in range(3)] + list(HELD)),
            "an entity part writes no block")
        self.assertEqual(len(c), 6)
        self.assertEqual(sorted(part.kind for part in c.parts),
                         ["block"] * 3 + ["cart", "chest", "comparator",
                                          "frame", "frame", "hopper"])
        alone = holding(parts=holding_parts()[:3] + [
            Part.chest((1, 0, 0), front="north")], ports=(), nets=())
        self.assertEqual(dict(alone.block_entities),
                         {(1, 0, 0): Contents.chest()},
                         "an empty container is a block entity too")
        self.assertEqual(dict(alone.occupants), {})
        self.assertEqual(alone.layout_format, 2)
        plain = lamp_line()
        self.assertEqual((dict(plain.block_entities), dict(plain.occupants),
                          plain.layout_format), ({}, {}, 1))

    def test_one_cell_holds_one_thing(self):
        """Two parts alike in one cell merge, an entity part keyed by what
        it puts there; two that differ are refused naming both -- two
        contents under one state, two entities, a frame and a cart --
        where a circuit that kept one would drop the other without a
        word."""
        once = holding()
        twice = holding(parts=holding_parts() + holding_parts(floor=False))
        self.assertEqual(twice, once)
        self.assertEqual(twice.parts, once.parts)
        frame = Part.frame((0, 0, 1), on="north", item=Stack(INGOT), turns=3)
        for other in (Part.frame((0, 0, 1), on="north", item=Stack(INGOT),
                                 turns=4),
                      Part.frame((0, 0, 1), on="north", turns=3),
                      Part.frame((0, 0, 1), on="north", item=Stack(INGOT),
                                 turns=3, glow=True),
                      Part.cart((0, 0, 1), kind="plain")):
            with self.subTest(other=other):
                self.refused(NBTError, [
                    f"circuit 'x' puts two things in (0, 0, 1): {frame!r} and "
                    f"{other!r}"], parts=holding_parts() + [other])
        self.refused(NBTError, [
            "circuit 'x' puts two things in (0, 0, 0): Part.hopper((0, 0, 0), "
            "into='east', items={0: Stack('minecraft:iron_ingot', 64)}) and "
            "Part.hopper((0, 0, 0), into='east')"],
            parts=holding_parts() + [Part.hopper((0, 0, 0), into="east")])
        self.refused(NBTError, [
            "circuit 'x' puts two things in (2, 0, 0)",
            "Part.comparator((2, 0, 0), toward='east', powered=True, "
            "output=2)"],
            parts=holding_parts() + [Part.comparator(
                (2, 0, 0), toward="east", powered=True, output=2)])

    def test_an_entitys_cell_is_kept_clear(self):
        """No block of the circuit stands in a cell an entity of it stands
        or hangs in, and no volume is kept there."""
        self.refused(NBTError, [
            "circuit 'x' puts minecraft:glass in (0, 0, 1), where its item "
            "frame hangs: an entity's cell is kept clear"],
            parts=holding_parts() + [glass((0, 0, 1))])
        self.refused(NBTError, [
            "circuit 'x' puts a hopper in (0, 1, 0), where its hopper "
            "minecart stands: an entity's cell is kept clear"],
            parts=holding_parts() + [Part.hopper((0, 1, 0), into="down")])
        self.refused(NBTError, [
            "circuit 'x' keeps (1, 1, 0) clear for access and puts its item "
            "frame there"], parts=holding_parts(),
            volume={(1, 1, 0): "access"})
        self.refused(NBTError, [
            "circuit 'x' keeps (0, 1, 0) clear for drop and puts its hopper "
            "minecart there"], parts=holding_parts(),
            volume={(0, 1, 0): "drop"})

    def test_a_frame_hangs_where_the_game_keeps_one(self):
        """An item frame stays on a solid block -- the generated facts'
        ``solid``, the game's ``BlockState.isSolid`` -- and, facing a side,
        on a repeater or a comparator behind it (``ItemFrame.survives``,
        javap 26.3); a part writes no fixed frame, which stays anywhere. So
        soul sand, which is solid, holds one and a carpet does not, a frame
        on a comparator's side stays and one lying on a repeater drops, and
        a frame hung on nothing of the circuit is refused, since what it
        hangs on is the circuit's own."""
        for block, solid in (("minecraft:soul_sand", True),
                             ("minecraft:glass", True),
                             ("minecraft:white_carpet", False),
                             ("minecraft:end_rod", False),
                             ("minecraft:repeater", False),
                             ("minecraft:comparator", False)):
            self.assertIs(facts(block).solid, solid, block)
        hung = Part.frame((0, 0, 1), on="north")
        for block in ("minecraft:soul_sand", "minecraft:glass"):
            with self.subTest(block=block):
                c = Circuit([Part.block((0, 0, 0), block), hung], name="x")
                self.assertEqual(dict(c.occupants),
                                 {(0, 0, 1): Occupant.item_frame(on="north")})
        for block in ("minecraft:white_carpet",
                      "minecraft:end_rod[facing=up]"):
            with self.subTest(block=block):
                self.refused(NBTError, [
                    "circuit 'x' hangs a frame at (0, 0, 1) on (0, 0, 0), "
                    f"which holds {BlockState.parse(block).canonical()}: an "
                    "item frame hangs on a solid block, or on the side of a "
                    "repeater or a comparator"],
                    parts=[Part.block((0, 0, 0), block), hung])
        diodes = [stone((0, -1, 0)), stone((1, -1, 0)),
                  Part.repeater((0, 0, 0), toward="east"),
                  Part.comparator((1, 0, 0), toward="east")]
        for frame in (Part.frame((0, 0, 1), on="north"),
                      Part.frame((1, 0, -1), on="south"),
                      Part.frame((-1, 0, 0), on="east"),
                      Part.frame((2, 0, 0), on="west")):
            with self.subTest(frame=frame):
                c = Circuit(diodes + [frame], name="x")
                self.assertEqual(list(c.occupants), [frame.at])
        self.refused(NBTError, [
            "circuit 'x' hangs a frame at (0, 1, 0) on (0, 0, 0), which holds "
            "minecraft:repeater[delay=1,facing=west,locked=false,"
            "powered=false]: an item frame hangs on a solid block"],
            parts=diodes + [Part.frame((0, 1, 0), on="down")])
        self.refused(NBTError, [
            "circuit 'x' hangs a frame at (0, 0, 0) on (0, 1, 0), which "
            "holds minecraft:comparator[facing=west,mode=compare,"
            "powered=false]: an item frame hangs on a solid block"],
            parts=[Part.comparator((0, 1, 0), toward="east"),
                   Part.frame((0, 0, 0), on="up")])
        self.refused(NBTError, [
            "circuit 'x' hangs a frame at (0, 0, 1) on (0, 0, 0), which holds "
            "nothing of the circuit: what a frame hangs on is the circuit's "
            "own"], parts=[hung, stone((0, -1, 1))])

    def test_a_frame_is_dropped_where_a_block_under_it_rises_into_it(self):
        """The game drops an item frame wherever a block's collision meets
        it where it lies -- its pop box, three quarters of a block square and
        a sixteenth deep against the side it hangs on -- before it asks what
        the frame hangs on (``ItemFrame.survives``, javap 26.3). A fence, a
        wall and a shut gate rise half a block into the cell above them (the
        vendored collision top, 24 sixteenths, asserted here), so one under a
        frame lying on it meets the frame, and one under a frame hung on a
        side meets it where its arm reaches that side or the gate is shut
        across it, and nowhere else. An open gate has no collision, and the
        game counts a gate solid whether it is shut or not, so a frame lies
        on an open one; a chest stops short of its cell's top, so a frame
        lies on one, as :func:`holding`'s lies on its chest; and a frame
        hung under a ceiling lies at the top of its cell, which a fence
        under it never reaches. A gate is a part as found: gates come with
        a phase of their own."""
        fence = ("minecraft:oak_fence[east=false,north=true,south=false,"
                 "waterlogged=false,west=false]")
        wall = ("minecraft:cobblestone_wall[east=none,north=low,south=none,"
                "up=true,waterlogged=false,west=none]")
        shut = ("minecraft:oak_fence_gate[facing=north,in_wall=false,"
                "open=false,powered=false]")
        opened = shut.replace("open=false", "open=true")
        chest = "minecraft:chest[facing=north,type=single,waterlogged=false]"
        tops = {state: shape.top for state, shape in vendored_shapes(
            fence, wall, shut, opened, chest).items()}
        self.assertEqual(tops, {fence: 24, wall: 24, shut: 24, opened: -1,
                                chest: 14})
        self.assertIs(facts("minecraft:oak_fence_gate",
                            {"open": "true"}).solid, True,
                      "the game counts a gate solid, open or shut")

        def drops(parts, under: str):
            self.refused(NBTError, [
                f"circuit 'x' hangs a frame at (0, 1, 0) over (0, 0, 0), "
                f"which holds {under}: its collision rises half a block into "
                f"the frame's cell and meets the frame, and the game drops "
                f"an item frame that a block's collision meets"], parts=parts)

        def stays(parts):
            self.assertIn((0, 1, 0), Circuit(parts, name="x").occupants)

        lying = Part.frame((0, 1, 0), on="down")
        drops([Part.block((0, 0, 0), "minecraft:oak_fence"), lying],
              fence.replace("north=true", "north=false"))
        drops([_found((0, 0, 0), shut), lying], shut)
        stays([_found((0, 0, 0), opened), lying])
        north = [stone((0, 1, -1)), Part.frame((0, 1, 0), on="north")]
        drops([Part.block((0, 0, 0), "minecraft:oak_fence"),
               stone((0, 0, -1))] + north, fence)
        stays([Part.block((0, 0, 0), "minecraft:oak_fence"),
               stone((1, 0, 0))] + north)
        drops([Part.block((0, 0, 0), "minecraft:cobblestone_wall"),
               stone((0, 0, -1))] + north, wall)
        stays([Part.block((0, 0, 0), "minecraft:cobblestone_wall"),
               stone((1, 0, 0))] + north)
        drops([_found((0, 0, 0), shut), stone((1, 1, 0)),
               Part.frame((0, 1, 0), on="east")], shut)
        stays([_found((0, 0, 0), shut)] + north)
        stays([Part.block((0, 0, 0), "minecraft:oak_fence"),
               stone((0, 2, 0)), Part.frame((0, 1, 0), on="up")])
        self.assertEqual(holding().blocks[(1, 0, 0)].name, "minecraft:chest")
        self.assertEqual(holding().occupants[(1, 1, 0)],
                         Occupant.item_frame(on="down"))

    def test_what_meets_a_frame_from_below_is_held_to_the_vendored_shapes(
            self):
        """Over every block state ``fixtures/block_shapes.json`` vendors,
        the circuit says a block under an item frame's cell meets the frame
        exactly where the vendored collision does (:func:`meets_pop_box`).
        Every state whose collision rises past the top of its cell is a
        fence, a wall or a shut fence gate, by class, but a piston's arm
        facing down, which ``Part.block`` refuses and which rises only into
        its own piston's cell, never a frame's -- a plate under a rod, no
        upright prism, which :func:`meets_pop_box` takes a riser to be. So
        the three classes are held at every state under a frame hung on
        every side, and every other state, which rises into no cell, under
        a frame lying on it."""
        from fixtures import block_shapes

        risers = ("FenceBlock", "WallBlock", "FenceGateBlock")
        wrong, arms, rising = [], set(), set()
        for name, properties, shape in block_shapes():
            if name == "minecraft:piston_head":
                if shape.top > 16:
                    arms.add((properties["facing"], properties["short"]))
                continue
            classes = classes_of(name)
            riser = any(simple in classes for simple in risers)
            if shape.top > 16:
                rising.add(name)
                if not riser:
                    wrong.append(f"{name} rises past its cell")
            state = BlockState(name, properties)
            for on in HANGS_ON if riser else ("down",):
                if _meets_frame(state, on) != meets_pop_box(shape, on):
                    wrong.append(f"{state} under a frame hung on {on}")
        self.assertEqual(wrong, [])
        self.assertEqual({simple for name in rising for simple in risers
                          if simple in classes_of(name)}, set(risers),
                         "each of the three classes rises")
        self.assertEqual(arms, {("down", "false")})
        with self.assertRaises(NBTError) as caught:
            Part.block((0, 0, 0), "minecraft:piston_head[facing=down]")
        self.assertIn("a piston's arm stands only while its piston is out, "
                      "and a part writes a piston retracted",
                      str(caught.exception))

    def test_no_frame_of_a_circuit_meets_another_facing_its_way(self):
        """Last of all, the game drops an item frame that another hanging
        entity facing its way meets in its pop box (``ItemFrame.survives``
        ends in ``canCoexist(true)``, javap 26.3), and no two frames of a
        circuit can meet so. Each hangs in a cell of its own, two in one
        being refused, and the box the game gives a frame lies inside its
        cell (``ItemFrame.createBoundingBox``, javap 26.3: centered 0.46875
        from the cell's center toward what the frame hangs on, a sixteenth
        deep, and three quarters of a block square -- a whole one round a
        map, which a pop box never is -- its floor the one
        :data:`POP_FLOOR` holds). So a frame's pop box meets a frame facing
        its way in its own cell and in none of the 26 round it, by the
        game's ``AABB.intersects``, strict on every axis; and two frames
        side by side facing one way are one circuit."""
        toward = {"down": (0, -1, 0), "up": (0, 1, 0), "north": (0, 0, -1),
                  "south": (0, 0, 1), "west": (-1, 0, 0), "east": (1, 0, 0)}

        def box(cell, on, mapped=False):
            ends = []
            for axis in range(3):
                step = toward[on][axis]
                center = cell[axis] + 0.5 + 0.46875 * step
                half = (0.0625 if step else 1.0 if mapped else 0.75) / 2
                ends.append((center - half, center + half))
            return ends

        def meets(a, b):
            return all(a[i][0] < b[i][1] and a[i][1] > b[i][0]
                       for i in range(3))

        for on in HANGS_ON:
            pop = box((0, 0, 0), on)
            self.assertEqual(pop[1][0] * 16, POP_FLOOR[on], on)
            for mapped in (False, True):
                own = box((0, 0, 0), on, mapped)
                self.assertTrue(all(0 <= lo and hi <= 1 for lo, hi in own),
                                (on, mapped))
                for cell in itertools.product((-1, 0, 1), repeat=3):
                    self.assertIs(meets(pop, box(cell, on, mapped)),
                                  cell == (0, 0, 0), (on, mapped, cell))
        pair = Circuit([stone((0, 0, -1)), stone((1, 0, -1)),
                        Part.frame((0, 0, 0), on="north"),
                        Part.frame((1, 0, 0), on="north")], name="x")
        self.assertEqual(sorted(pair.occupants), [(0, 0, 0), (1, 0, 0)])

    def test_a_cart_stands_on_a_block_whose_collision_reaches_its_top(self):
        """A cart off a rail comes to rest on the collision below it, so it
        rests where it is written, at the floor of its own cell, only over
        a block whose collision ends at the top of that block's cell: the
        generated facts' up face of its collision not empty -- a hopper's
        rim, a full block, a top slab, an end rod -- where a chest, a bottom
        slab and soul sand stop short of that top and a fence runs past it.
        A cart standing on nothing of the circuit is refused, since what it
        stands on is the circuit's own."""
        up = FACES.index("up")
        for block, reaches in (
                ("minecraft:hopper", True), ("minecraft:smooth_stone", True),
                ("minecraft:smooth_stone_slab[type=top]", True),
                ("minecraft:end_rod", True), ("minecraft:chest", False),
                ("minecraft:smooth_stone_slab", False),
                ("minecraft:oak_fence", False),
                ("minecraft:soul_sand", False)):
            state = BlockState.parse(block).canonical()
            self.assertIs(facts(state.name, state.properties).collision[up]
                          != 0, reaches, block)
        cart = Part.cart((0, 0, 0), kind="chest", items=[Stack(INGOT, 3)])
        for under in (Part.hopper((0, -1, 0), into="down"), stone((0, -1, 0)),
                      Part.block((0, -1, 0),
                                 "minecraft:smooth_stone_slab[type=top]"),
                      Part.block((0, -1, 0), "minecraft:end_rod[facing=up]")):
            with self.subTest(under=under):
                c = Circuit([under, cart], name="x")
                self.assertEqual(dict(c.occupants), {
                    (0, 0, 0): Occupant.minecart("chest", [Stack(INGOT, 3)])})
        for under in (Part.chest((0, -1, 0), front="north"),
                      Part.block((0, -1, 0), "minecraft:smooth_stone_slab"),
                      Part.block((0, -1, 0), "minecraft:oak_fence"),
                      Part.block((0, -1, 0), "minecraft:soul_sand")):
            state = next(iter(under.cells.values()))
            with self.subTest(under=under):
                self.refused(NBTError, [
                    f"circuit 'x' stands a cart at (0, 0, 0) on (0, -1, 0), "
                    f"which holds {state}: a cart rests on a block whose "
                    f"collision reaches the top of its cell, so it stands in "
                    f"its own"], parts=[under, cart])
        self.refused(NBTError, [
            "circuit 'x' stands a cart at (0, 0, 0) on (0, -1, 0), which "
            "holds nothing of the circuit: what a cart stands on is the "
            "circuit's own"], parts=[cart, stone((1, -1, 0))])

    def test_a_port_may_name_an_entitys_cell_and_a_net_may_not(self):
        """A port meets the circuit at any cell of it, a frame's included
        -- a key turned by hand -- and faces out of it, an entity's cell
        being the circuit's; a net's sources and sinks are blocks."""
        key = Port("key", (0, 0, 1), "south", HAND, stand=(0, -1, 2))
        c = holding(ports=[key])
        self.assertEqual(dict(c.ports), {"key": key})
        self.refused(NBTError, [
            "port 'in' faces up into (0, 1, 0), which the circuit holds: a "
            "port faces out of it"], parts=holding_parts(),
            ports=[Port("in", (0, 0, 0), "up", "item_in")])
        self.refused(NBTError, [
            "net 'light' names (0, 0, 1) among its sinks, where circuit 'x' "
            "puts its item frame: a net's cells are blocks of the circuit"],
            parts=holding_parts(),
            nets=[Net("light", ((2, 0, 0),), ((0, 0, 1),))])
        self.refused(NBTError, [
            "net 'carry' names (0, 1, 0) among its sources, where circuit 'x' "
            "puts its hopper minecart"],
            parts=holding_parts(),
            nets=[Net("carry", ((0, 1, 0),), ((1, 0, 0),), kind="items")])

    def test_an_items_net_runs_between_containers_a_hoppers_route_takes(self):
        """An items net starts at a container a hopper's route runs
        through -- a hopper, a chest, a barrel, a dropper or a dispenser --
        or at the cell of an item_in port, and ends at such a container; a
        furnace's slots are sided, so no route into one is judged. It
        carries no strength, so it takes no level; and a net's kind is one
        of the two."""
        floor = [stone((a, -1, 0)) for a in range(6)]
        line = floor + [
            Part.dropper((0, 0, 0), firing="east"),
            Part.hopper((1, 0, 0), into="east"),
            Part.barrel((2, 0, 0), lid="up"),
            Part.dispenser((3, 0, 0), firing="up"),
            Part.furnace((4, 0, 0), front="north"),
            Part.lamp((5, 0, 0))]
        net = Net("carry", ((0, 0, 0), (1, 0, 0)), ((2, 0, 0), (3, 0, 0)),
                  kind="items")
        c = Circuit(line, name="x", nets=[net])
        self.assertEqual(c.nets, (net,))
        self.assertEqual(c.nets[0].kind, "items")
        fed = Circuit(line, name="x",
                      ports=[Port("in", (5, 0, 0), "up", "item_in")],
                      nets=[Net("fed", ((5, 0, 0),), ((2, 0, 0),),
                                kind="items")])
        self.assertEqual(fed.nets[0].sources, ((5, 0, 0),),
                         "an item_in port's cell starts one")
        self.refused(NBTError, [
            "items net 'carry' starts at (5, 0, 0), which holds "
            "minecraft:redstone_lamp[lit=false]: an items net starts at a "
            "container a hopper's route runs through -- a hopper, a chest, a "
            "barrel, a dropper or a dispenser -- or at the cell of an item_in "
            "port"], parts=line,
            nets=[net._replace(sources=((5, 0, 0),))])
        self.refused(NBTError, [
            "items net 'carry' starts at (5, 0, 0)"], parts=line,
            ports=[Port("in", (5, 0, 0), "up", "power_in")],
            nets=[net._replace(sources=((5, 0, 0),))])
        self.refused(NBTError, [
            "items net 'carry' ends at (4, 0, 0), which holds "
            "minecraft:furnace[facing=north,lit=false]: an items net ends at "
            "a container a hopper's route runs through -- a hopper, a chest, "
            "a barrel, a dropper or a dispenser"], parts=line,
            nets=[net._replace(sinks=((4, 0, 0),))])
        self.refused(NBTError, [
            "items net 'carry' has the level 3, and items carry no strength"],
            parts=line, nets=[net._replace(level=3)])
        for kind in ("power", "item", None, 1):
            with self.subTest(kind=kind):
                self.refused(NBTError, [
                    "the kind of net 'carry' is one of signal, items, not "
                    f"{kind!r}"], parts=line, nets=[net._replace(kind=kind)])
        self.refused(NBTError, [
            "net 'carry' starts at (0, 0, 0), which holds minecraft:dropper["
            "facing=east,triggered=false]: a source is a signal source, or "
            "the cell of an in port"],
            parts=line, nets=[net._replace(kind="signal")])

    # -- casing roles ---------------------------------------------------------

    def test_a_role_cell_is_held_to_its_role(self):
        """A casing cell naming a role must hold a settled state that plays
        it, or the circuit is refused naming the cell, the role and why --
        ``Circuit.__init__``'s words around ``casing.unfit``'s reason, this
        library's own text; a state that plays it is taken."""
        why = casing_roles.unfit(BlockState("minecraft:sand"), "course")
        self.assertIsNotNone(why, "sand falls, which a course refuses")
        error = self.refused(NBTError, [], parts=[
            Part.block((0, -1, 0), "minecraft:sand", casing="course"),
            Part.lamp((0, 0, 0))])
        self.assertEqual(str(error), f"circuit 'x' holds minecraft:sand at "
                                     f"(0, -1, 0) as course casing: {why}")
        for role in casing_roles.ROLES:
            with self.subTest(role=role):
                c = Circuit([Part.block((0, -1, 0), "minecraft:stone",
                                        casing=role), Part.lamp((0, 0, 0))],
                            name="x")
                self.assertEqual(c.roles, {(0, -1, 0): role})

    def test_a_cell_marked_casing_alone_is_held_to_nothing(self):
        c = Circuit([Part.block((0, -1, 0), "minecraft:sand", casing=True),
                     Part.lamp((0, 0, 0))], name="x")
        self.assertEqual(c.casing, frozenset({(0, -1, 0)}))
        self.assertEqual(c.roles, {})

    def test_two_roles_for_one_cell_are_refused(self):
        error = self.refused(NBTError, [], parts=[
            Part.block((0, -1, 0), "minecraft:stone", casing="line"),
            Part.block((0, -1, 0), "minecraft:stone", casing="course")])
        self.assertEqual(str(error), "circuit 'x' names (0, -1, 0) casing in "
                                     "two roles, line and course")

    def test_parts_in_one_cell_name_one_role_or_none(self):
        """A role and a bare casing mark in one cell make a casing cell in
        that role, kept as the part naming it; a part not casing makes the
        cell no casing, and so no role."""
        cell = (0, -1, 0)
        line = Part.block(cell, "minecraft:stone", casing="line")
        marked = Part.block(cell, "minecraft:stone", casing=True)
        plain = Part.block(cell, "minecraft:stone")
        for order in itertools.permutations((line, marked, line)):
            with self.subTest(order=order):
                c = Circuit(list(order), name="one")
                self.assertEqual(c.casing, frozenset({cell}))
                self.assertEqual(c.roles, {cell: "line"})
                self.assertEqual(c.parts, (line,))
        for order in itertools.permutations((line, plain)):
            with self.subTest(order=order):
                c = Circuit(list(order), name="one")
                self.assertEqual((c.casing, c.roles, c.parts),
                                 (frozenset(), {}, (plain,)))

    def test_roles_are_the_cells_naming_one_in_cell_order(self):
        c = Circuit([Part.block((2, -1, 0), "minecraft:stone", casing="leaf"),
                     Part.block((1, -1, 0), "minecraft:stone", casing=True),
                     Part.block((0, -1, 0), "minecraft:stone",
                                casing="line")], name="three")
        self.assertEqual(list(c.roles.items()),
                         [((0, -1, 0), "line"), ((2, -1, 0), "leaf")])
        given = c.roles
        given[(1, -1, 0)] = "course"
        self.assertEqual(c.roles, {(0, -1, 0): "line", (2, -1, 0): "leaf"},
                         "a fresh dict each time")
        self.assertEqual(lamp_line().roles, {}, "no part names one")

    def test_roles_are_part_of_the_value_and_compose_as_casing_does(self):
        def unit(role="line"):
            return Circuit([Part.block((0, -1, 0), "minecraft:stone",
                                       casing=role), Part.lamp((0, 0, 0))],
                           name="unit")
        c = unit()
        self.assertEqual(c, unit())
        self.assertEqual(hash(c), hash(unit()))
        for other in (unit("course"), unit(True)):
            self.assertNotEqual(c, other)
            self.assertEqual(c.layout_digest(), other.layout_digest())
            self.assertEqual(c.class_digest(), other.class_digest())
        for protocol in range(2, pickle.HIGHEST_PROTOCOL + 1):
            back = pickle.loads(pickle.dumps(c, protocol))
            self.assertEqual(back, c)
            self.assertEqual(back.roles, c.roles)
        placed = c.turned(Frame((3, 64, 9), "west", mirrored=True))
        self.assertEqual(placed.roles, c.roles, "local cells, as casing")
        self.assertEqual(pickle.loads(pickle.dumps(placed)), placed)
        self.assertEqual(c.mirrored().roles, {(0, -1, 0): "line"})
        shifted = Circuit([Part.block((1, -1, 0), "minecraft:stone",
                                      casing="leaf"), Part.lamp((1, 0, 0))],
                          name="unit")
        self.assertEqual(shifted.mirrored().roles, {(-1, -1, 0): "leaf"})
        self.assertEqual(c.moved(3, -2, 5).roles, {(3, -3, 5): "line"})
        self.assertEqual(c.joined(shifted.relabeled()).roles,
                         {(0, -1, 0): "line", (1, -1, 0): "leaf"})
        self.assertEqual(c.tiled(2, (2, 0, 0)).roles,
                         {(0, -1, 0): "line", (2, -1, 0): "line"})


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

    def test_a_comparator_gives_the_dust_the_output_its_part_declares(self):
        """A comparator's signal is its block entity's ``OutputSignal``
        while it is powered, and nothing while it is not
        (``ComparatorBlock.getOutputSignal`` and ``DiodeBlock.getSignal``,
        javap 26.3), so the dust it feeds settles to the output its part
        declares, one less a dust further on -- the circuit settling over
        its own block entities, with no game's template -- and the text
        view, which reads the same block entities, shows it: its row, read
        here as a hex digit a cell, is this library's own text."""
        def line(**comparator):
            return Circuit([stone((a, -1, 0)) for a in range(4)]
                           + [Part.comparator((0, 0, 0), toward="east",
                                              **comparator),
                              Part.dust((1, 0, 0)), Part.dust((2, 0, 0)),
                              Part.lamp((3, 0, 0))], name="read")

        for output, first, second in ((3, 3, 2), (15, 15, 14), (2, 2, 1)):
            with self.subTest(output=output):
                c = line(powered=True, output=output)
                self.assertEqual(
                    [str(c.blocks[(a, 0, 0)]) for a in (1, 2)],
                    [wire("none", "none", "side", "side", first),
                     wire("none", "none", "side", "side", second)])
                self.assertEqual(c.blocks[(0, 0, 0)], BlockState.parse(
                    "minecraft:comparator[facing=west,mode=compare,"
                    "powered=true]"), "a rest value stays as declared")
                row = c.text(0, mode="power").splitlines()[2]
                self.assertEqual(row.split()[1:4],
                                 [format(level, "x")
                                  for level in (output, first, second)])
        unpowered = line(output=7)
        self.assertEqual([str(unpowered.blocks[(a, 0, 0)]) for a in (1, 2)],
                         [ALONG_X, ALONG_X],
                         "an unpowered comparator gives nothing, whatever "
                         "it holds")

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

    # -- what its blocks hold, and what stands in it -------------------------

    def test_moved_tiled_and_relabeled_carry_what_it_holds(self):
        """Moving, tiling and relabeling make every part again by its own
        constructor, so what each block entity holds and each entity comes
        along at its cell moved, and an items net stays one."""
        c = holding()

        def shifted(cells, by):
            return {(a + by[0], u + by[1], o + by[2]): held
                    for (a, u, o), held in cells.items()}

        moved = c.moved(4, 1, -2)
        self.assertEqual(dict(moved.block_entities),
                         shifted(HELD, (4, 1, -2)))
        self.assertEqual(dict(moved.occupants),
                         shifted(STANDING, (4, 1, -2)))
        self.assertEqual(moved.nets, (Net("carry", ((4, 1, -2),),
                                          ((5, 1, -2),), kind="items"),))
        self.assertEqual(moved.layout_digest(), c.layout_digest())
        self.assertEqual(moved.moved(-4, -1, 2), c)
        relabeled = c.relabeled(ports={"in": "feed"}, nets={"carry": "load"})
        self.assertEqual(dict(relabeled.block_entities), HELD)
        self.assertEqual(dict(relabeled.occupants), STANDING)
        self.assertEqual(relabeled.nets, (Net("load", ((0, 0, 0),),
                                              ((1, 0, 0),), kind="items"),))
        tiled = c.tiled(2, (0, 0, 2))
        self.assertEqual(dict(tiled.block_entities),
                         {**HELD, **shifted(HELD, (0, 0, 2))})
        self.assertEqual(dict(tiled.occupants),
                         {**STANDING, **shifted(STANDING, (0, 0, 2))})
        self.assertEqual(tiled.nets, (
            Net("carry[0]", ((0, 0, 0),), ((1, 0, 0),), kind="items"),
            Net("carry[1]", ((0, 0, 2),), ((1, 0, 2),), kind="items")))

    def test_mirrored_holds_the_same_and_hangs_a_frame_the_other_way(self):
        """The other hand holds what this one held, each block entity at
        its cell mirrored and each entity too, a frame hung on the side the
        mirror heads its own to and what it holds turned as far as it was,
        as the game's ``HangingEntity.mirror`` turns a frame's direction
        and ``ItemFrame`` overrides none of it (javap, 26.3); an items net
        runs between its containers' mirrored cells, an items net still."""
        self.assertEqual(holding().mirrored().nets, (
            Net("carry", ((0, 0, 0),), ((-1, 0, 0),), kind="items"),))
        c = handed_holding()
        m = c.mirrored()
        self.assertEqual(dict(m.block_entities), {
            (0, 0, 0): Contents.hopper([Stack(INGOT, 64)], cooldown=0),
            (-1, 0, 0): Contents.comparator(4)})
        self.assertEqual(dict(m.occupants), {
            (-2, 0, 0): Occupant.item_frame(Stack(INGOT), on="east",
                                            rotation=5),
            (0, 0, -1): Occupant.item_frame(on="south"),
            (0, 1, 0): Occupant.minecart(),
            (1, 0, 0): Occupant.item_frame(on="west", glow=True)})
        self.assertIn(Part.hopper((0, 0, 0), into="west",
                                  items=[Stack(INGOT, 64)]), m.parts)
        self.assertIn(Part.comparator((-1, 0, 0), toward="west", output=4),
                      m.parts)
        self.assertEqual(m.mirrored(), c)

    def test_joined_keeps_one_thing_a_cell_and_an_entitys_cell_clear(self):
        """Members meet as parts do in one circuit: what they put in one
        cell alike merges, a state holding other contents or another entity
        is refused naming both members, and no member's block or volume
        stands in a cell another member's entity takes."""
        a = holding(name="a", ports=(), nets=())
        same = Circuit(holding_parts(floor=False), name="d")
        self.assertEqual(dict(a.joined(same).block_entities), HELD)
        self.assertEqual(dict(a.joined(same).occupants), STANDING)
        empty = Circuit([stone((0, -1, 0)), Part.hopper((0, 0, 0),
                                                        into="east")],
                        name="b")
        self.refused(NBTError, lambda: a.joined(empty),
                     "circuit 'a + b' puts two things in (0, 0, 0): "
                     "Part.hopper((0, 0, 0), into='east', items={0: "
                     "Stack('minecraft:iron_ingot', 64)}) of 'a' and "
                     "Part.hopper((0, 0, 0), into='east') of 'b'")
        turned = Circuit([Part.hopper((0, 0, 0), into="east",
                                      items=[Stack(INGOT, 64)]),
                          Part.frame((0, 0, 1), on="north",
                                     item=Stack(INGOT), turns=5)], name="c")
        self.refused(NBTError, lambda: a.joined(turned),
                     "circuit 'a + c' puts two things in (0, 0, 1): "
                     "Part.frame((0, 0, 1), on='north', item=Stack("
                     "'minecraft:iron_ingot'), turns=3) of 'a' and "
                     "Part.frame((0, 0, 1), on='north', item=Stack("
                     "'minecraft:iron_ingot'), turns=5) of 'c'")
        self.refused(NBTError,
                     lambda: a.joined(Circuit([glass((0, 0, 1))], name="g")),
                     "circuit 'a + g' cannot be made: 'g' puts "
                     "minecraft:glass at (0, 0, 1), where the item frame of "
                     "'a' hangs: an entity's cell is kept clear")
        self.refused(NBTError,
                     lambda: Circuit([glass((0, 1, 0))], name="g").joined(a),
                     "circuit 'g + a' cannot be made: 'g' puts "
                     "minecraft:glass at (0, 1, 0), where the hopper minecart "
                     "of 'a' stands")
        kept = Circuit([stone((5, -1, 0))], name="v",
                       volume={(0, 1, 0): "drop"})
        self.refused(NBTError, lambda: a.joined(kept),
                     "circuit 'a + v' cannot be made: 'a' puts its hopper "
                     "minecart at (0, 1, 0), which 'v' keeps clear for drop")

    def test_a_meeting_joins_the_nets_of_what_goes_through_it(self):
        """Where an item_out port meets an item_in port the items nets
        either side become one; where power goes through, the signal nets
        do, and an items net starting at the in port's cell -- a hopper the
        power locks -- is no part of it."""
        feed = Circuit([stone((0, -1, 0)), stone((1, -1, 0)),
                        Part.hopper((0, 0, 0), into="east"),
                        Part.hopper((1, 0, 0), into="east")], name="feed",
                       ports=[Port("out", (1, 0, 0), "east", "item_out")],
                       nets=[Net("carry", ((0, 0, 0),), ((1, 0, 0),),
                                 kind="items")])
        store = Circuit([stone((2, -1, 0)), stone((3, -1, 0)),
                         Part.hopper((2, 0, 0), into="east"),
                         Part.chest((3, 0, 0), front="north")], name="store",
                        ports=[Port("in", (2, 0, 0), "west", "item_in")],
                        nets=[Net("fill", ((2, 0, 0),), ((3, 0, 0),),
                                  kind="items")])
        line = feed.joined(store, connect={"out": "in"})
        self.assertEqual(line.nets, (Net("carry", ((0, 0, 0),),
                                         ((1, 0, 0), (3, 0, 0)),
                                         kind="items"),))
        self.assertEqual(dict(line.ports), {})
        lock = Circuit([stone((0, -1, 0)), stone((1, -1, 0)),
                        Part.lever((0, 0, 0), on="down"),
                        Part.dust((1, 0, 0))], name="lock",
                       ports=[Port("out", (1, 0, 0), "east", "power_out")],
                       nets=[Net("lock", ((0, 0, 0),), ((1, 0, 0),))])
        locked = Circuit(store.parts, name="locked",
                         ports=[Port("in", (2, 0, 0), "west", "power_in")],
                         nets=store.nets)
        both = lock.joined(locked, connect={"out": "in"})
        self.assertEqual(both.nets, (
            Net("fill", ((2, 0, 0),), ((3, 0, 0),), kind="items"),
            Net("lock", ((0, 0, 0),), ((1, 0, 0),))))
        self.refused(NBTError, lambda: Circuit(
            feed.parts, name="feed",
            ports=[Port("out", (1, 0, 0), "east", "item_out")]).joined(
                store, connect={"out": "in"}),
            "port 'in' feeds net 'fill', and the port 'out' it meets is on "
            "no net")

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


#: The bridge-shaped circuit's cells, local, as a retractable bridge lays
#: them: a sticky piston two below the walkway facing up, the deck block on
#: its arm, a floor lever beside the deck feeding it through one dust kept a
#: dot, and the banks either side of the gap.
BRIDGE_PISTON = (0, -3, 0)
BRIDGE_HOME = (0, -2, 0)
BRIDGE_FEED = (1, -3, 0)
BRIDGE_DUST = (1, -2, 0)
BRIDGE_LEVER = (1, 0, 0)
BRIDGE_STAND = (0, -1, -1)


def bridge_parts(*, sticky: bool = True) -> list:
    """The nine parts of a bridge-shaped circuit, made here from parts and
    no rule: the piston, the deck block, the feed under the dust, the dust,
    the lever's block, the lever and three cells of bank."""
    return [Part.piston(BRIDGE_PISTON, pushing="up", sticky=sticky),
            Part.block(BRIDGE_HOME, "minecraft:oak_planks", casing=True),
            stone(BRIDGE_FEED, casing=True),
            Part.dust(BRIDGE_DUST, dot=True),
            stone((1, -1, 0), casing=True),
            Part.lever(BRIDGE_LEVER, on="down"),
            stone((0, -1, -2), casing=True), stone((0, -1, -1), casing=True),
            stone((0, -1, 1), casing=True)]


BRIDGE_VOLUME = {(0, -1, 0): "sweep", (0, 0, 0): "access",
                 (0, 1, 0): "access"}


def bridge(*, sticky: bool = True, strokes=None, **changes) -> Circuit:
    """A bridge-shaped circuit: :func:`bridge_parts`, its port, its net, its
    volume and the one stroke ``deck``, the piston pushing the deck block
    up into the walkway and bringing it back."""
    arguments = dict(
        name="bridge",
        ports=[Port("switch", BRIDGE_LEVER, "north", HAND,
                    stand=BRIDGE_STAND)],
        nets=[Net("switch", (BRIDGE_LEVER,), (BRIDGE_PISTON,))],
        volume=dict(BRIDGE_VOLUME),
        strokes=([Stroke("deck", BRIDGE_PISTON, (BRIDGE_HOME,))]
                 if strokes is None else strokes))
    arguments.update(changes)
    return Circuit(bridge_parts(sticky=sticky), **arguments)


def pusher_parts() -> list:
    """A plain piston pushing east, the stone before it, and a floor lever
    on a casing block beside it."""
    return [Part.piston((0, 0, 0), pushing="east"), stone((1, 0, 0)),
            Part.lever((-1, 0, 0), on="down"),
            stone((-1, -1, 0), casing=True)]


def pusher(*, strokes=None, **changes) -> Circuit:
    """A plain piston pushing east one stone into a cell it keeps clear for
    its sweep, fed by the lever beside it; its stroke ``shove`` leaves the
    stone out, since a plain piston pulls nothing back."""
    arguments = dict(
        name="pusher", volume={(2, 0, 0): "sweep"},
        nets=[Net("shove", ((-1, 0, 0),), ((0, 0, 0),))],
        strokes=([Stroke("shove", (0, 0, 0), ((1, 0, 0),), returns=False)]
                 if strokes is None else strokes))
    arguments.update(changes)
    return Circuit(pusher_parts(), **arguments)


#: Where each of the eight frames heads a piston pushing east -- the frame
#: south its identity, west a quarter turn clockwise seen from above, and
#: each mirrored frame the other hand first, across flipped -- and the
#: world step of that heading, written out by hand.
EAST_HEADED = {("south", False): "east", ("west", False): "south",
               ("north", False): "west", ("east", False): "north",
               ("south", True): "west", ("west", True): "north",
               ("north", True): "east", ("east", True): "south"}
WORLD_STEP = {"east": (1, 0, 0), "west": (-1, 0, 0), "south": (0, 0, 1),
              "north": (0, 0, -1), "up": (0, 1, 0), "down": (0, -1, 0)}


def stepped(cell, step, times: int = 1) -> tuple:
    """``cell`` moved ``times`` steps of ``step``."""
    return tuple(value + times * delta for value, delta in zip(cell, step))


class StrokeTests(unittest.TestCase):
    """A stroke: what a circuit declares of one of its pistons, held to the
    circuit's own cells as it is made, carried through every composition,
    the geometry of its pose, and part of the value but of no digest. The
    refusals' words are this library's own."""

    def refused(self, error, call, words=None, *fragments):
        with self.assertRaises(error) as caught:
            call()
        if words is not None:
            self.assertEqual(str(caught.exception), words)
        for fragment in fragments:
            self.assertIn(fragment, str(caught.exception))
        return caught.exception

    # -- as it is made -------------------------------------------------------

    def test_a_stroke_is_held_to_the_circuit_as_it_is_made(self):
        c = bridge()
        self.assertEqual(c.strokes, (Stroke("deck", (0, -3, 0),
                                            ((0, -2, 0),), True),))
        self.assertEqual(c.stroke("deck"), c.strokes[0])
        self.assertIn("Stroke", circuit_module.__all__)

    def test_a_piston_with_no_stroke_is_allowed(self):
        c = bridge(strokes=())
        self.assertEqual(c.strokes, ())
        self.assertIn(Part.piston(BRIDGE_PISTON, pushing="up", sticky=True),
                      c.parts)

    def test_strokes_come_in_name_order_each_ones_moves_sorted(self):
        parts = pusher_parts() + [
            Part.piston((0, 0, 3), pushing="west"), stone((-1, 0, 3)),
            stone((-2, 0, 3))]
        c = Circuit(parts, name="two", volume={
            (2, 0, 0): "sweep", (-3, 0, 3): "sweep"}, strokes=[
            Stroke("zed", (0, 0, 3), [(-1, 0, 3), (-2, 0, 3)], False),
            Stroke("alpha", [0, 0, 0], [[1, 0, 0]], False)])
        self.assertEqual(c.strokes, (
            Stroke("alpha", (0, 0, 0), ((1, 0, 0),), False),
            Stroke("zed", (0, 0, 3), ((-2, 0, 3), (-1, 0, 3)), False)))
        self.assertEqual(c.stroke_cells("zed"), (
            (-3, 0, 3), (-2, 0, 3), (-1, 0, 3), (0, 0, 3)))

    def test_every_refusal_of_a_stroke_in_its_words(self):
        here = (2, 0, 0)
        cases = (
            ("twice", NBTError, "circuit 'pusher' names stroke 'shove' twice",
             dict(strokes=[Stroke("shove", (0, 0, 0), ((1, 0, 0),), False),
                           Stroke("shove", (0, 0, 0), ((1, 0, 0),),
                                  False)])),
            ("no piston", NBTError,
             "circuit 'pusher' gives stroke 'deck' the piston at (1, 0, 0), "
             "which holds minecraft:smooth_stone: a stroke is a piston's",
             dict(strokes=[Stroke("deck", (1, 0, 0))])),
            ("no cell", NBTError,
             "circuit 'pusher' gives stroke 'deck' the piston at (5, 5, 5), "
             "which is no cell of the circuit",
             dict(strokes=[Stroke("deck", (5, 5, 5))])),
            ("no block", NBTError,
             f"circuit 'pusher' has stroke 'shove' move {here}, which is no "
             f"block of the circuit: a stroke moves the machine's own blocks",
             dict(strokes=[Stroke("shove", (0, 0, 0), (here,), False)])),
            ("closure", NBTError,
             "circuit 'pusher' has stroke 'shove' push into (2, 0, 0), which "
             "it neither moves nor keeps clear: add it to the volume as "
             "'sweep'",
             dict(volume=None)),
            ("kept for another", NBTError,
             "circuit 'pusher' has stroke 'shove' push into (2, 0, 0), which "
             "it keeps clear for access: make it 'sweep' in the volume",
             dict(volume={here: "access"})),
            ("the arm's own cell", NBTError,
             "circuit 'pusher' has stroke 'shove' push into (1, 0, 0), which "
             "holds minecraft:smooth_stone of the circuit and is none of its "
             "moves: name it among them",
             dict(strokes=[Stroke("shove", (0, 0, 0), (), False)])),
            ("its own piston", NBTError,
             "circuit 'pusher' has stroke 'shove' move (0, 0, 0), its own "
             "piston: a stroke moves what stands before its piston",
             dict(strokes=[Stroke("shove", (0, 0, 0), ((0, 0, 0),))])),
            ("behind its own piston", NBTError,
             "circuit 'pusher' has stroke 'shove' move (-1, 0, 0), which "
             "stands behind its own piston and would be pushed into it: a "
             "stroke moves what stands before its piston",
             dict(strokes=[Stroke("shove", (0, 0, 0),
                                  ((1, 0, 0), (-1, 0, 0)), False)])),
            ("a move twice", NBTError,
             "circuit 'pusher' has stroke 'shove' move (1, 0, 0) twice",
             dict(strokes=[Stroke("shove", (0, 0, 0),
                                  ((1, 0, 0), (1, 0, 0)))])),
            ("one cell", NBTError,
             "the moves of stroke 'shove' are a tuple of cells, and "
             "(1, 0, 0) is one cell: pass ((1, 0, 0),)",
             dict(strokes=[Stroke("shove", (0, 0, 0), (1, 0, 0))])),
            ("returns", NBTError,
             "circuit 'pusher' gives stroke 'shove' returns=1: whether its "
             "retraction brings its blocks back is True or False",
             dict(strokes=[Stroke("shove", (0, 0, 0), ((1, 0, 0),), 1)])),
            ("a name", NBTError,
             "a stroke of circuit 'pusher' is named by a non-empty string "
             "with no newline in it, not ''",
             dict(strokes=[Stroke("", (0, 0, 0), ((1, 0, 0),))])),
            ("no Stroke", TypeError,
             "the strokes of circuit 'pusher' are Stroke values, "
             "Stroke(name, piston, moves), and ('shove', (0, 0, 0)) is not "
             "one",
             dict(strokes=[("shove", (0, 0, 0))])),
        )
        for label, error, words, changes in cases:
            with self.subTest(case=label):
                self.refused(error, lambda: pusher(**changes), words)
        self.refused(TypeError, lambda: pusher(strokes="shove"), None,
                     "the strokes of circuit 'pusher' are given as a list")
        self.refused(NBTError, lambda: pusher(strokes=[
            Stroke("shove", (0, 0), ((1, 0, 0),))]), None,
            "the piston of stroke 'shove'")

    def test_the_spec_closure_words_over_the_bridge(self):
        volume = {(0, 0, 0): "access", (0, 1, 0): "access"}
        self.refused(NBTError, lambda: bridge(volume=volume),
                     "circuit 'bridge' has stroke 'deck' push into "
                     "(0, -1, 0), which it neither moves nor keeps clear: "
                     "add it to the volume as 'sweep'")
        self.refused(NBTError, lambda: bridge(strokes=[
            Stroke("deck", BRIDGE_PISTON, ((0, -2, 1),))]),
            "circuit 'bridge' has stroke 'deck' move (0, -2, 1), which is no "
            "block of the circuit: a stroke moves the machine's own blocks")

    def test_one_piston_has_one_stroke(self):
        self.refused(NBTError, lambda: bridge(strokes=[
            Stroke("b", BRIDGE_PISTON, (BRIDGE_HOME,)),
            Stroke("a", BRIDGE_PISTON, (BRIDGE_HOME,))]),
            "circuit 'bridge' gives the piston at (0, -3, 0) two strokes, "
            "'a' and 'b': a piston has one")

    def test_a_stroke_moves_twelve_blocks_at_most(self):
        """``PistonStructureResolver.MAX_PUSH_DEPTH`` is 12 (javap, 26.3;
        the generated facts' ``MAX_PUSH_DEPTH``): twelve moves are taken,
        thirteen refused."""
        def line(n):
            parts = [Part.piston((0, 0, 0), pushing="east")] + [
                stone((x, 0, 0)) for x in range(1, n + 1)]
            return Circuit(parts, name="long", volume={(n + 1, 0, 0): "sweep"},
                           strokes=[Stroke("long", (0, 0, 0), tuple(
                               (x, 0, 0) for x in range(1, n + 1)), False)])
        self.assertEqual(len(line(12).stroke("long").moves), 12)
        self.refused(NBTError, lambda: line(13),
                     "circuit 'long' has stroke 'long' move 13 blocks, and a "
                     "piston pushes 12 at most "
                     "(PistonStructureResolver.MAX_PUSH_DEPTH)")

    def test_nothing_here_asks_whether_the_game_would_move_it(self):
        """A twin whose stroke cannot happen -- a plain piston declared to
        bring its block back, an obsidian it pushes -- is still a circuit:
        what the game does is the writer's check."""
        twin = bridge(sticky=False)
        self.assertTrue(twin.stroke("deck").returns)
        parts = pusher_parts()
        parts[1] = Part.block((1, 0, 0), "minecraft:obsidian")
        self.assertEqual(len(Circuit(parts, name="o", volume={
            (2, 0, 0): "sweep"}, strokes=[
            Stroke("shove", (0, 0, 0), ((1, 0, 0),))]).strokes), 1)

    def test_a_stroke_named_is_one_the_circuit_has(self):
        self.refused(NBTError, lambda: bridge().stroke("lift"),
                     "circuit 'bridge' has no stroke 'lift': its strokes "
                     "are 'deck'")
        self.refused(NBTError, lambda: bridge(strokes=()).stroke_cells("deck"),
                     "circuit 'bridge' has no stroke 'deck': its strokes "
                     "are none")

    # -- its cells and its pose ----------------------------------------------

    def test_stroke_cells(self):
        self.assertEqual(bridge().stroke_cells("deck"),
                         ((0, -3, 0), (0, -2, 0), (0, -1, 0)))
        self.assertEqual(pusher().stroke_cells("shove"),
                         ((0, 0, 0), (1, 0, 0), (2, 0, 0)))

    def test_the_pose_with_a_stroke_out(self):
        """The base extended, its arm before it facing its way with the
        piston's type, the block it moves one cell on: written out."""
        c = bridge()
        self.assertEqual(c.pose(), dict(c.blocks))
        out = c.pose("deck")
        want = {cell: state for cell, state in c.blocks.items()}
        want[(0, -3, 0)] = BlockState.parse(
            "minecraft:sticky_piston[extended=true,facing=up]")
        want[(0, -2, 0)] = BlockState.parse(
            "minecraft:piston_head[facing=up,short=false,type=sticky]")
        want[(0, -1, 0)] = BlockState("minecraft:oak_planks")
        self.assertEqual(out, want)
        self.assertEqual(list(out), sorted(out))
        shove = pusher().pose("shove")
        self.assertEqual(shove[(0, 0, 0)], BlockState.parse(
            "minecraft:piston[extended=true,facing=east]"))
        self.assertEqual(shove[(1, 0, 0)], BlockState.parse(
            "minecraft:piston_head[facing=east,short=false,type=normal]"))
        self.assertEqual(shove[(2, 0, 0)],
                         BlockState("minecraft:smooth_stone"))

    def test_a_moved_cell_nothing_lands_in_is_empty(self):
        parts = [Part.piston((0, 0, 0), pushing="up"),
                 stone((0, 1, 0)), stone((1, 1, 0))]
        c = Circuit(parts, name="sideways", volume={(0, 2, 0): "sweep"},
                    strokes=[Stroke("lift", (0, 0, 0), ((0, 1, 0),), False)])
        self.assertEqual(c.pose("lift")[(0, 1, 0)].name,
                         "minecraft:piston_head")
        two = Circuit([Part.piston((0, 0, 0), pushing="up"),
                       Part.slime((0, 1, 0)), stone((1, 1, 0))],
                      name="drag", volume={(0, 2, 0): "sweep",
                                           (1, 2, 0): "sweep"},
                      strokes=[Stroke("drag", (0, 0, 0),
                                      ((0, 1, 0), (1, 1, 0)), False)])
        posed = two.pose("drag")
        self.assertNotIn((1, 1, 0), posed)
        self.assertEqual(posed[(1, 2, 0)],
                         BlockState("minecraft:smooth_stone"))
        self.assertEqual(posed[(0, 2, 0)], BlockState("minecraft:slime_block"))

    def test_strokes_whose_cells_meet_cannot_both_be_out(self):
        parts = [Part.piston((0, 0, 0), pushing="east"),
                 Part.piston((4, 0, 0), pushing="west")]
        c = Circuit(parts, name="facing", volume={
            (x, 0, 0): "sweep" for x in (1, 2, 3)}, strokes=[
            Stroke("b", (4, 0, 0)), Stroke("a", (0, 0, 0))])
        self.assertEqual(c.pose("a")[(1, 0, 0)].name, "minecraft:piston_head")
        self.assertEqual(c.pose("a", "b")[(3, 0, 0)].name,
                         "minecraft:piston_head")
        near = Circuit([Part.piston((0, 0, 0), pushing="east"),
                        Part.piston((2, 0, 0), pushing="west")],
                       name="near", volume={(1, 0, 0): "sweep"},
                       strokes=[Stroke("b", (2, 0, 0)),
                                Stroke("a", (0, 0, 0))])
        self.refused(NBTError, lambda: near.pose("b", "a"),
                     "strokes 'a' and 'b' of circuit 'near' move through "
                     "one cell, (1, 0, 0), and cannot both be out")
        self.refused(NBTError, lambda: c.pose("a", "a"),
                     "a pose of circuit 'facing' names stroke 'a' twice")
        self.refused(NBTError, lambda: c.pose("c"), None, "no stroke 'c'")

    def test_the_world_forms_in_all_eight_frames(self):
        """The arm's facing is turned by the frame and its type is the
        piston's: the pusher's arm faces where the hand table heads east,
        a step on from its base, and the bridge's faces up in every
        frame."""
        c, lift = pusher(), bridge()
        for (facing, mirrored), heading in EAST_HEADED.items():
            frame = Frame((10, 64, -7), facing, mirrored=mirrored)
            with self.subTest(facing=facing, mirrored=mirrored):
                placed = c.turned(frame)
                base = (10, 65, -7)
                step = WORLD_STEP[heading]
                arm, lands = stepped(base, step), stepped(base, step, 2)
                self.assertEqual(placed.world_strokes(), (
                    Stroke("shove", base, (arm,), False),))
                self.assertEqual(placed.world_stroke_cells("shove"),
                                 tuple(sorted((base, arm, lands))))
                out = placed.world_pose("shove")
                self.assertEqual(out[base], BlockState.parse(
                    f"minecraft:piston[extended=true,facing={heading}]"))
                self.assertEqual(out[arm], BlockState.parse(
                    f"minecraft:piston_head[facing={heading},short=false,"
                    f"type=normal]"))
                self.assertEqual(out[lands],
                                 BlockState("minecraft:smooth_stone"))
                self.assertEqual(list(out), sorted(out))
                self.assertEqual(placed.world_pose(), placed.world_cells())
                rest = placed.world_cells()
                self.assertEqual({cell for cell in out if out[cell]
                                  != rest.get(cell)}, {base, arm, lands})
                up = lift.turned(frame)
                bottom = up.world_cell(BRIDGE_PISTON)
                self.assertEqual(up.world_pose("deck")[
                    stepped(bottom, (0, 1, 0))], BlockState.parse(
                    "minecraft:piston_head[facing=up,short=false,"
                    "type=sticky]"))
                self.assertEqual(up.world_pose("deck")[
                    stepped(bottom, (0, 2, 0))],
                    BlockState("minecraft:oak_planks"))
        self.refused(NBTError, lambda: c.world_strokes(), None,
                     "is not placed yet")
        self.refused(NBTError, lambda: c.world_pose("shove"), None,
                     "is not placed yet")

    def test_the_world_moves_come_sorted_in_world_terms(self):
        """A stroke moving two blocks in a line gives them in world cell
        order wherever it is laid, which a frame heading the push west or
        north reverses from the order of their local cells."""
        two = Circuit([Part.piston((0, 0, 0), pushing="east"),
                       stone((1, 0, 0)), stone((2, 0, 0))], name="two",
                      volume={(3, 0, 0): "sweep"},
                      strokes=[Stroke("s", (0, 0, 0),
                                      ((1, 0, 0), (2, 0, 0)), False)])
        reversed_by = set()
        for (facing, mirrored), heading in EAST_HEADED.items():
            frame = Frame((10, 64, -7), facing, mirrored=mirrored)
            with self.subTest(facing=facing, mirrored=mirrored):
                placed = two.turned(frame)
                base = (10, 65, -7)
                step = WORLD_STEP[heading]
                near, far = stepped(base, step), stepped(base, step, 2)
                (stroke,) = placed.world_strokes()
                self.assertEqual(stroke.moves, tuple(sorted((near, far))))
                if stroke.moves != (near, far):
                    reversed_by.add((facing, mirrored))
        self.assertIn(("north", False), reversed_by)
        self.assertEqual(len(reversed_by), 4)

    # -- composed ------------------------------------------------------------

    def test_mirrored_and_moved_carry_strokes(self):
        c = pusher()
        mirrored = c.mirrored()
        self.assertEqual(mirrored.strokes, (
            Stroke("shove", (0, 0, 0), ((-1, 0, 0),), False),))
        self.assertEqual(mirrored.blocks[(0, 0, 0)], BlockState.parse(
            "minecraft:piston[extended=false,facing=west]"))
        self.assertEqual(mirrored.mirrored(), c)
        moved = c.moved(3, -2, 5)
        self.assertEqual(moved.strokes, (
            Stroke("shove", (3, -2, 5), ((4, -2, 5),), False),))
        self.assertEqual(moved.layout_digest(), c.layout_digest())

    def test_joined_and_tiled_carry_strokes(self):
        a = pusher()
        b = pusher(name="other", nets=[
            Net("push", ((-1, 0, 0),), ((0, 0, 0),))]).moved(0, 0, 3)
        self.refused(NBTError, lambda: a.joined(b),
                     "circuit 'pusher + other' would hold two strokes named "
                     "'shove', of 'pusher' and of 'other': rename one with "
                     "relabeled()")
        renamed = b.relabeled(strokes={"shove": "push"})
        joined = a.joined(renamed)
        self.assertEqual(joined.strokes, (
            Stroke("push", (0, 0, 3), ((1, 0, 3),), False),
            Stroke("shove", (0, 0, 0), ((1, 0, 0),), False)))
        tiled = a.tiled(3, (0, 0, 2))
        self.assertEqual([stroke.name for stroke in tiled.strokes],
                         ["shove[0]", "shove[1]", "shove[2]"])
        self.assertEqual(tiled.stroke("shove[2]"),
                         Stroke("shove[2]", (0, 0, 4), ((1, 0, 4),), False))

    def test_relabeled_renames_strokes(self):
        c = pusher()
        self.assertEqual(c.relabeled(strokes={"shove": "push"}).strokes,
                         (Stroke("push", (0, 0, 0), ((1, 0, 0),), False),))
        self.assertEqual(c.relabeled(), c)
        self.refused(NBTError, lambda: c.relabeled(strokes={"nope": "x"}),
                     "circuit 'pusher' has no stroke 'nope' to rename: its "
                     "strokes are 'shove'")
        self.refused(NBTError, lambda: c.relabeled(strokes={"shove": ""}),
                     None, "a stroke of circuit 'pusher' is named by a "
                     "non-empty string")

    # -- a value -------------------------------------------------------------

    def test_a_stroke_is_part_of_the_value(self):
        with_stroke, without = bridge(), bridge(strokes=())
        self.assertNotEqual(with_stroke, without)
        self.assertNotEqual(hash(with_stroke), hash(without))
        self.assertEqual(with_stroke, bridge())
        self.assertEqual(hash(with_stroke), hash(bridge()))
        self.assertNotEqual(with_stroke, bridge(strokes=[
            Stroke("deck", BRIDGE_PISTON, (BRIDGE_HOME,), False)]))

    def test_it_pickles_with_its_strokes(self):
        frame = Frame((4, 70, 4), "east", mirrored=True)
        for value in (bridge(), bridge().turned(frame), pusher()):
            for protocol in range(2, pickle.HIGHEST_PROTOCOL + 1):
                with self.subTest(value=value, protocol=protocol):
                    back = pickle.loads(pickle.dumps(value, protocol))
                    self.assertEqual(back, value)
                    self.assertEqual(back.strokes, value.strokes)
        self.assertIs(copy.deepcopy(bridge()).strokes[0].returns, True)

    def test_a_pickle_made_before_strokes_rebuilds_with_none(self):
        """A pickle made before phase 3 holds seven arguments for
        ``_rebuilt_circuit``: it rebuilds its circuit, with no stroke."""
        c = bridge(strokes=())
        made = _rebuilt_circuit(c.parts, c.name, tuple(c.ports.values()),
                                c.nets, dict(c.volume), None, None)
        self.assertEqual(made, c)
        self.assertEqual(made.strokes, ())
        frame = Frame((0, 70, 0), "north")
        placed = _rebuilt_circuit(c.parts, c.name, tuple(c.ports.values()),
                                  c.nets, dict(c.volume), frame, None)
        self.assertEqual(placed, c.turned(frame))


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


def held(c: Circuit) -> tuple:
    """What a circuit holds, as one value: its block entities and its
    entities, each by its local cell."""
    return dict(c.block_entities), dict(c.occupants)


#: The placeholder ``UUID``'s first three words, spelled: ``"hvox"``,
#: ``"elma"`` and ``"ch"`` with two zero bytes, read as big-endian ints.
PLACEHOLDER = struct.unpack(">3i", b"hvoxelmach\x00\x00")


def vendored(name: str, version: int) -> str:
    """The game's text for the block entity case ``name`` of
    ``fixtures/contents.json`` at ``version``, less its position."""
    return read_contents().block_entities[name].game[version]


def rebased(tag, cell) -> str:
    """An entity's text with its ``UUID`` left out and its ``Pos`` and
    ``block_pos`` counted from ``cell``: what of it does not hang on where
    it stands or which one it is."""
    found = TagCompound((key, value) for key, value in tag.items()
                        if key != "UUID")
    found["Pos"] = TagList([TagDouble(float(value) - corner) for value, corner
                            in zip(tag["Pos"], cell)], TAG_DOUBLE)
    if "block_pos" in tag:
        found["block_pos"] = TagIntArray([int(value) - corner for value, corner
                                          in zip(tag["block_pos"], cell)])
    return to_snbt(found)


def vendored_entity(name: str) -> str:
    """The game's text for the entity case ``name`` of
    ``fixtures/contents.json``, :func:`rebased` on the cell the case placed
    it at."""
    answer = read_contents().entities.cases[name]
    return rebased(parse_snbt(answer.game), answer.cell)


def schematic_cells(c: Circuit):
    """The schematic cell of each local cell of ``c`` in its
    ``to_schematic``: the cell where ``c`` -- placed, or unplaced as if at
    ``(0, 0, 0)`` -- lays it, less the low corner of its box."""
    placed = c if c.frame is not None else c.at(0, 0, 0)
    low = placed.box()[0]

    def there(cell) -> tuple:
        x, y, z = placed.world_cell(cell)
        return (x - low[0], y - low[1], z - low[2])

    return there


def occupants_read(schematic) -> dict:
    """Each entity of ``schematic`` as ``Occupant.read`` reads it at the
    schematic's DataVersion, by the cell it stands or hangs in."""
    found = {}
    for tag in schematic.entities:
        placed = Occupant.read(tag, schematic.data_version)
        found[placed.cell] = placed.occupant
    return found


def _status_key(chunk) -> str:
    """The key a chunk's status is stored under: ``status`` from 26.4's
    MoveNoiseBiomesFix (DataVersion 5116) and ``Status`` before it, as the
    reader reads it by the chunk's own DataVersion."""
    return ("status" if int(chunk.data["DataVersion"])
            >= BLOCK_BIOMES_DATA_VERSION else "Status")


class SchematicTests(MachineSceneCase):
    """A circuit as a schematic: its box, offset, order and volume, and the
    intent its metadata carries."""

    def test_the_box_holds_cells_volume_and_voids(self):
        c = lamp_line()
        s = c.to_schematic(5141)
        self.assertEqual((s.size, s.offset, s.data_version),
                         ((3, 2, 2), (0, 0, -1), 5141))
        expected = {}
        for x in range(3):
            for y in range(2):
                for z in range(2):
                    local = (x, y - 1, z - 1)
                    expected[(x, y, z)] = (c.blocks.get(local)
                                           or (AIR if local in c.volume
                                               else VOID))
        self.assertEqual(cells_of(s), expected)
        self.assertEqual(cells_of(c.to_schematic(5141, void=True)),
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
            c.to_schematic(5141).save(path)
            with open(path, "rb") as handle:
                files.append(handle.read())
        self.assertTrue(files[0] == files[1], "the same bytes, written here")

    #: The sha256 of the gunzipped ``.schem`` that ``to_schematic(5141)``
    #: saves for two of ``examples/circuits.py``'s samples: the payload the
    #: checkout at ``1eae6ce`` wrote at 5023, then the newest DataVersion,
    #: before phase 3 touched a part or a circuit, with that DataVersion
    #: 5141, 26.4's, now the newest. It is the one int that differs: set
    #: back to 5023, each payload written here hashes to the pin taken at
    #: ``1eae6ce`` (3d84f0ec... and ec613042..., checked 2026-12-10). This
    #: library's own bytes, pinned, and no game's answer. Neither sample
    #: declares a stroke or names a role, so phase 3's strokes and roles,
    #: which add to a schematic's metadata only where a circuit declares
    #: them, leave both files as they were. The payload is pinned and not
    #: the file, since compressed bytes are not promised equal from one
    #: zlib build to the next.
    PAYLOAD_PINS = {
        "lamp line": (976, "3d03d30e59683233079e4d0942541abc"
                           "496fdf3cf277b728fea59417c2993375"),
        "frame and cart": (1307, "2993bc3a4c46a4f94332e20d99408d2d"
                                 "2ae3a056eb211615fc13a2a71c37ad1c"),
    }

    def test_a_circuit_with_no_stroke_and_no_role_saves_the_bytes_it_did(self):
        """The two samples' saved schematics, gunzipped, are the bytes the
        library wrote before phase 3, at the newest DataVersion
        (:data:`PAYLOAD_PINS`, this library's own bytes): the lamp line,
        five casing cells, ports and a net, and the frame and cart, block
        entities' format with two entities."""
        directory = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, directory, ignore_errors=True)
        for name, (size, digest) in self.PAYLOAD_PINS.items():
            with self.subTest(name=name):
                path = os.path.join(directory, "sample.schem")
                SAMPLES[name].to_schematic(5141).save(path)
                with open(path, "rb") as handle:
                    payload = gzip.decompress(handle.read())
                self.assertEqual(len(payload), size)
                self.assertEqual(hashlib.sha256(payload).hexdigest(), digest)

    def test_the_stamp_route_lands_what_at_places(self):
        directory, save = self.scene()
        for name, at in (("dust shapes", (4, 63, 6)),
                         ("garden corner", (20, 63, 20)),
                         ("torch inverter", (5, 63, 30))):
            with self.subTest(name=name):
                c = SAMPLES[name]
                placed = c.at(*at)
                s = c.to_schematic(5141)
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
        s = placed.to_schematic(5141)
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
        s = c.to_schematic(5141)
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
        bare = SAMPLES["garden corner"].to_schematic(5141)
        h = bare.metadata["HeatonVoxel"]
        for key in ("Casing", "Ports", "Nets"):
            self.assertEqual(len(h[key]), 0, key)
            self.assertEqual(h[key].element_type, TAG_END, key)

    def test_within_keeps_a_placed_circuits_share_of_a_box(self):
        placed = SAMPLES["lamp line"].at(14, 63, 3)
        west = placed.to_schematic(5141, within=((15, 0, 15), (14, 100, 0)))
        self.assertEqual((west.size, west.offset, west.metadata),
                         ((2, 2, 1), (0, 0, 0), None))
        self.assertEqual(cells_of(west), {
            (0, 0, 0): placed.world_cells()[(14, 63, 3)],
            (1, 0, 0): placed.world_cells()[(15, 63, 3)],
            (0, 1, 0): placed.world_cells()[(14, 64, 3)],
            (1, 1, 0): placed.world_cells()[(15, 64, 3)]})
        east = placed.to_schematic(5141, within=((16, 0, 0), (31, 100, 15)))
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
            c.to_schematic(5141, void="yes")
        with self.assertRaises(NBTError) as caught:
            c.to_schematic(5141, within=((0, 0, 0), (9, 9, 9)))
        self.assertIn("circuit 'lamp line' is not placed yet",
                      str(caught.exception))
        placed = c.at(0, 63, 0)
        with self.assertRaises(NBTError) as caught:
            placed.to_schematic(5141, within=((40, 0, 40), (47, 100, 47)))
        self.assertIn("holds nothing of circuit 'lamp line'",
                      str(caught.exception))
        for within in ((0, 0, 0), ((0, 0), (1, 1, 1)), "box"):
            with self.subTest(within=within):
                with self.assertRaises(NBTError):
                    placed.to_schematic(5141, within=within)

    def test_what_it_holds_is_stored_as_the_game_stores_it(self):
        """Each block entity of a circuit's schematic is the game's own text
        for the case of ``fixtures/contents.json`` its contents are, and each
        entity, its ``UUID`` left out and its positions counted from its
        cell, the game's own text for its case, placed or not. Of what
        places an entity there, the game computes a frame's ``Pos`` and
        ``Rotation`` itself as it loads the frame, from its ``Facing`` and
        ``block_pos``; a cart's ``Pos`` and ``OnGround`` are this library's
        placement, which the game's load and save, with no tick, keep as
        given, so for a cart the text shows only that it loads as given --
        the game's own bytes for a cart at rest are what a seeded run of
        ``tools/bench_machine.py`` reads back from a world the game has
        loaded and ticked. Each entity's cell is air, or a void with
        ``void=True``, and its ``UUID`` a placeholder of four ints,
        distinct in the schematic, in the ``(y, z, x)`` order of the cells
        and counted from 1: this library's own words, spelled here."""
        c = stocked()
        for value in (c, c.at(30, 63, -7)):
            with self.subTest(placed=value.frame):
                s = value.to_schematic(5141)
                there = schematic_cells(value)
                self.assertEqual(
                    {cell: to_snbt(tag)
                     for cell, tag in s.block_entities.items()},
                    {there(cell): vendored(name, 5141)
                     for cell, name in STOCKED.items()})
                order = sorted(STOCKED_ENTITIES, key=lambda cell: (
                    there(cell)[1], there(cell)[2], there(cell)[0]))
                self.assertEqual(len(s.entities), len(order))
                for k, (tag, cell) in enumerate(zip(s.entities, order), 1):
                    self.assertIsInstance(tag["UUID"], TagIntArray)
                    self.assertEqual(list(tag["UUID"]), [*PLACEHOLDER, k])
                    self.assertEqual(rebased(tag, there(cell)),
                                     vendored_entity(STOCKED_ENTITIES[cell]))
                voids = cells_of(value.to_schematic(5141, void=True))
                for cell in STOCKED_ENTITIES:
                    self.assertEqual(s.get_block(*there(cell)), AIR)
                    self.assertEqual(voids[there(cell)], VOID)

    def test_within_keeps_a_chunks_block_entities_and_entities(self):
        """``within=`` keeps the share of a placed circuit inside a box: its
        cells there with their block entities, and each entity whose cell
        is inside, keeping the placeholder its place among all the
        circuit's entities gives it; a box over an entity's cell alone is
        that cell, a void with ``void=True``, holding the entity. The block
        entities are the game's own texts; the placeholders are this
        library's own."""
        placed = stocked().at(13, 63, 3)
        west = placed.to_schematic(5141, within=((0, -64, 0), (15, 319, 15)))
        east = placed.to_schematic(5141, within=((16, -64, 0), (31, 319, 15)))
        self.assertEqual((west.size, west.offset, east.size, east.offset),
                         ((3, 2, 2), (0, 0, 0), (1, 2, 2), (3, 0, 0)))
        self.assertEqual(
            {cell: to_snbt(tag) for cell, tag in west.block_entities.items()},
            {(0, 1, 0): vendored("hopper.rest", 5141),
             (1, 1, 0): vendored("chest.one_stack", 5141),
             (2, 1, 0): vendored("comparator.output_5", 5141)})
        self.assertEqual(east.block_entities, {})
        self.assertEqual([(str(tag["id"]), list(tag["UUID"]))
                          for tag in west.entities],
                         [("minecraft:hopper_minecart", [*PLACEHOLDER, 2])])
        self.assertEqual([(str(tag["id"]), list(tag["UUID"]),
                           list(tag["block_pos"])) for tag in east.entities],
                         [("minecraft:item_frame", [*PLACEHOLDER, 1],
                           [0, 1, 0])])
        alone = placed.to_schematic(5141, void=True,
                                    within=((16, 64, 3), (16, 64, 3)))
        self.assertEqual((alone.size, cells_of(alone)),
                         ((1, 1, 1), {(0, 0, 0): VOID}))
        self.assertEqual(occupants_read(alone),
                         {(0, 0, 0): placed.world_entities()[(16, 64, 3)]})

    def test_a_version_that_cannot_store_what_it_holds_is_refused(self):
        """At a DataVersion no block entity was read from the game at, or
        no entity, a schematic is refused before a cell is set, each block
        entity and entity named by its cell -- local unplaced, the world's
        placed -- in the order it would be written, in the contents values'
        words; a circuit holding block entities alone is written at 26.2's
        4903, each in the game's own 4903 text, which is not its 5023 one.
        The frame of each refusal is this library's own words."""
        c = stocked()
        with self.assertRaises(Refused) as caught:
            c.to_schematic(4671)
        faults = caught.exception.faults
        self.assertEqual([fault.split(": ", 1)[0] for fault in faults],
                         ["(0, 0, 0)", "(1, 0, 0)", "(2, 0, 0)", "(3, 0, 0)",
                          "(2, 0, 1)"])
        self.assertEqual(faults[0], (
            "(0, 0, 0): a hopper cannot be stored at DataVersion 4671: what a "
            "hopper holds was read from the game only at DataVersion 4903 "
            "(26.2), 5023 (26.3), 5136 (26.4) and 5141 (26.4.1)"))
        self.assertTrue(str(caught.exception).startswith(
            "circuit 'stocked' cannot be a schematic at DataVersion 4671: 5 "
            "faults, first: (0, 0, 0): a hopper cannot be stored"),
            str(caught.exception))
        with self.assertRaises(Refused) as caught:
            c.at(30, 63, -7).to_schematic(4903)
        self.assertEqual(caught.exception.faults, [
            "(33, 64, -7): an item frame cannot be stored at DataVersion "
            "4903: what an item frame holds was read from the game only at "
            "DataVersion 5141 (26.4.1), inside its test server",
            "(32, 64, -6): a hopper minecart cannot be stored at DataVersion "
            "4903: what a hopper minecart holds was read from the game only "
            "at DataVersion 5141 (26.4.1), inside its test server"])
        older = furnaces().to_schematic(4903)
        self.assertEqual(
            {cell: to_snbt(tag) for cell, tag in older.block_entities.items()},
            {(0, 1, 0): vendored("empty.furnace", 4903),
             (1, 1, 0): vendored("empty.furnace", 4903)})
        self.assertNotEqual(vendored("empty.furnace", 4903),
                            vendored("empty.furnace", 5023))

    def test_the_metadata_says_the_format_and_an_items_nets_kind(self):
        """A circuit holding block entities is written in format 2, and an
        items net with its kind; a signal net says none, as every net did
        before nets had kinds, so a schematic of signal nets keeps its
        bytes. The metadata's form is this library's own."""
        c = hopper_line()
        h = c.to_schematic(5141).metadata["HeatonVoxel"]
        self.assertEqual(int(h["Format"]), CONTENTS_FORMAT)
        self.assertEqual(str(h["Layout"]), c.layout_digest())
        net, = h["Nets"]
        self.assertEqual(list(net), ["Name", "Sources", "Sinks", "Kind"])
        self.assertIsInstance(net["Kind"], TagString)
        self.assertEqual(str(net["Kind"]), "items")
        signal = SAMPLES["torch inverter"].to_schematic(5141).metadata[
            "HeatonVoxel"]["Nets"]
        self.assertEqual([list(entry) for entry in signal],
                         [["Name", "Sources", "Sinks", "Level"],
                          ["Name", "Sources", "Sinks"]])

    # -- roles in the metadata ------------------------------------------------

    def roled(self) -> Circuit:
        """A course of three stone casing cells under a lamp, two of them
        naming a role and one marked casing alone."""
        return Circuit(
            [Part.block((0, -1, 0), "minecraft:stone", casing="line"),
             Part.block((1, -1, 0), "minecraft:stone", casing=True),
             Part.block((2, -1, 0), "minecraft:stone", casing="course"),
             Part.lamp((0, 0, 0))], name="roles")

    def test_roles_go_beside_casing_and_come_back(self):
        directory = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, directory, ignore_errors=True)
        c = self.roled()
        s = c.to_schematic(5141)
        meta = s.metadata["HeatonVoxel"]
        self.assertEqual(list(meta), ["Kind", "Format", "Name", "Layout",
                                      "Size", "Offset", "Casing", "Roles",
                                      "Volume", "Ports", "Nets"])
        self.assertEqual([(tuple(entry["Pos"]), str(entry["Role"]))
                          for entry in meta["Roles"]],
                         [((0, -1, 0), "line"), ((2, -1, 0), "course")])
        path = os.path.join(directory, "roles.schem")
        s.save(path)
        back = Circuit.from_schematic(Schematic.load(path))
        self.assertEqual(back, c)
        self.assertEqual(back.roles, c.roles)
        self.assertEqual(back.provenance,
                         Found("a schematic", ("name", "casing", "roles")))
        self.assertEqual(Circuit.from_schematic(s, intent=False).roles, {},
                         "the cells alone name no role")
        for name, sample in SAMPLES.items():
            self.assertNotIn("Roles", sample.to_schematic(5141).metadata[
                "HeatonVoxel"], f"{name} names no role")
        placed = c.turned(Frame((10, 64, -3), "north", mirrored=True))
        again = Circuit.from_schematic(placed.to_schematic(5141))
        self.assertLessEqual(set(again.roles), again.casing)
        self.assertEqual(sorted(again.roles.values()), ["course", "line"])
        self.assertEqual(again.placed_class_digest(),
                         placed.placed_class_digest())

    def test_a_role_the_metadata_cannot_mean_is_refused(self):
        c = self.roled()

        def refused(edit, words):
            s = c.to_schematic(5141)
            edit(s.metadata["HeatonVoxel"])
            with self.assertRaises(Refused) as caught:
                Circuit.from_schematic(s)
            self.assertEqual(caught.exception.faults, [words])
            return caught.exception

        def onto_the_lamp(meta):
            meta["Roles"][0]["Pos"] = TagIntArray([0, 0, 0])

        def floor(meta):
            meta["Roles"][1]["Role"] = TagString("floor")

        def twice(meta):
            meta["Roles"][1]["Pos"] = TagIntArray([0, -1, 0])

        refused(onto_the_lamp, "marks (0, 0, 0) as line casing, which is no "
                               "casing cell")
        refused(floor, "names the role 'floor', which is none of line, "
                       "course, leaf")
        refused(twice, "names a role for (0, -1, 0) twice")
        sand = Circuit([Part.block((0, -1, 0), "minecraft:sand", casing=True),
                        Part.lamp((0, 0, 0))], name="sand")
        s = sand.to_schematic(5141)
        s.metadata["HeatonVoxel"]["Roles"] = TagList([TagCompound({
            "Pos": TagIntArray([0, -1, 0]), "Role": TagString("course")})],
            TAG_COMPOUND)
        why = casing_roles.unfit(BlockState("minecraft:sand"), "course")
        with self.assertRaises(Refused) as caught:
            Circuit.from_schematic(s)
        self.assertEqual(caught.exception.faults, [
            f"makes no circuit of its cells: circuit 'sand' holds "
            f"minecraft:sand at (0, -1, 0) as course casing: {why}"])

    def test_a_stroke_survives_a_schematic_file(self):
        """Strokes go into the schematic's metadata, under ``Strokes`` --
        each ``{Name, Piston, Moves, Returns}``, this library's own form --
        and come back through ``from_schematic`` from a saved file,
        unplaced and placed, where they are in the schematic's own
        terms."""
        directory = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, directory, ignore_errors=True)
        path = os.path.join(directory, "bridge.schem")
        everything = ("name", "casing", "volume", "ports", "nets", "strokes")
        no_ports = ("name", "casing", "volume", "nets", "strokes")
        for c, taken in ((bridge(), everything), (pusher(), no_ports),
                         (bridge(strokes=[Stroke("deck", BRIDGE_PISTON,
                                                 (BRIDGE_HOME,), False)]),
                          everything)):
            with self.subTest(circuit=c.name, strokes=c.strokes):
                s = c.to_schematic(5141)
                listed = s.metadata["HeatonVoxel"]["Strokes"]
                self.assertEqual(len(listed), len(c.strokes))
                entry = listed[0]
                self.assertEqual(list(entry), ["Name", "Piston", "Moves",
                                               "Returns"])
                stroke = c.strokes[0]
                self.assertEqual(str(entry["Name"]), stroke.name)
                self.assertIsInstance(entry["Piston"], TagIntArray)
                self.assertEqual(tuple(entry["Piston"]),
                                 (stroke.piston[0], stroke.piston[1],
                                  stroke.piston[2]))
                self.assertEqual([tuple(cell) for cell in entry["Moves"]],
                                 list(stroke.moves))
                self.assertIsInstance(entry["Returns"], TagByte)
                self.assertEqual(int(entry["Returns"]), int(stroke.returns))
                s.save(path)
                back = Circuit.from_schematic(Schematic.load(path))
                self.assertEqual(back.strokes, c.strokes)
                self.assertEqual(back, c)
                self.assertEqual(back.provenance.taken, taken)
        # The bridge's piston and move stand on the frame's own axis, where
        # a local cell and a laid one agree; the pusher's move stands off
        # it, and the moved pusher's piston too, so only a stroke written
        # in the schematic's own terms comes back where the frame laid it.
        for c, label in ((bridge(), "deck"), (pusher(), "shove"),
                         (pusher().moved(1, 0, 2), "shove")):
            for facing, mirrored in (("west", True), ("north", False)):
                frame = Frame((20, 70, -4), facing, mirrored=mirrored)
                with self.subTest(circuit=c.name, facing=facing,
                                  mirrored=mirrored):
                    placed = c.turned(frame)
                    back = Circuit.from_schematic(placed.to_schematic(5141))
                    (stroke,), (world,) = back.strokes, placed.world_strokes()
                    origin = frame.origin
                    lifted = (origin[0], origin[1] + 1, origin[2])

                    def less(cell):
                        return tuple(a - b for a, b in zip(cell, lifted))

                    self.assertEqual(stroke, world._replace(
                        piston=less(world.piston),
                        moves=tuple(map(less, world.moves))))
                    self.assertEqual(back.stroke_cells(label), tuple(sorted(
                        map(less, placed.world_stroke_cells(label)))))
                    self.assertEqual(back.pose(label), {
                        less(cell): state for cell, state
                        in placed.world_pose(label).items()})

    def test_a_circuit_with_no_stroke_writes_no_strokes_key(self):
        """A circuit declaring no stroke -- a piston with none among it --
        writes no ``Strokes`` key, and reads back with none."""
        for c in (bridge(strokes=()), lamp_line(), SAMPLES["frame and cart"]):
            with self.subTest(circuit=c.name):
                s = c.to_schematic(5141)
                self.assertNotIn("Strokes", s.metadata["HeatonVoxel"])
                back = Circuit.from_schematic(s)
                self.assertEqual(back.strokes, ())
                self.assertNotIn("strokes", back.provenance.taken)

    def test_a_malformed_stroke_in_the_metadata_is_refused(self):
        def refused(edit, words):
            s = bridge().to_schematic(5141)
            edit(s.metadata["HeatonVoxel"]["Strokes"][0])
            with self.assertRaises(Refused) as caught:
                Circuit.from_schematic(s)
            self.assertEqual(caught.exception.faults, [words])

        def returns(entry):
            entry["Returns"] = TagInt(1)

        def returns_two(entry):
            entry["Returns"] = TagByte(2)

        def moves(entry):
            del entry["Moves"]

        def piston(entry):
            entry["Piston"] = TagIntArray([1, -3, 0])

        def closure(entry):
            entry["Moves"] = TagList([], TAG_END)

        refused(returns, "gives stroke 'deck' a Returns that is no byte, 0 "
                         "or 1")
        refused(returns_two, "gives stroke 'deck' a Returns that is no "
                             "byte, 0 or 1")
        refused(moves, "gives stroke 'deck' no Moves list")
        refused(piston, "makes no circuit of its cells: circuit 'bridge' "
                        "gives stroke 'deck' the piston at (1, -3, 0), which "
                        "holds minecraft:smooth_stone: a stroke is a "
                        "piston's")
        refused(closure, "makes no circuit of its cells: circuit 'bridge' "
                         "has stroke 'deck' push into (0, -2, 0), which "
                         "holds minecraft:oak_planks of the circuit and is "
                         "none of its moves: name it among them")
        self.assertEqual(Circuit.from_schematic(bridge().to_schematic(5141),
                                                intent=False).strokes, ())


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
    #: where it has them. What a sample's blocks and entities hold is no
    #: intent: the file's cells carry it.
    TAKEN = {
        "lamp line": ("name", "casing", "ports", "nets"),
        "dust shapes": ("name", "casing", "ports", "nets"),
        "garden corner": ("name", "volume"),
        "torch inverter": ("name", "casing", "volume", "ports", "nets"),
        "repeater chain": ("name", "casing", "ports", "nets"),
        "switch and lamp": ("name", "casing", "volume", "ports", "nets"),
        "containers": ("name", "casing", "ports", "nets"),
        "frame and cart": ("name", "casing"),
    }

    def test_a_schem_gives_every_field_back(self):
        """Every sample comes back from its ``.schem``, in either container
        version, as itself: every field of its intent, an items net's kind
        among it, what each block entity holds and every entity."""
        self.assertEqual(sorted(self.TAKEN), sorted(SAMPLES))
        for name, c in SAMPLES.items():
            for version in (3, 2):
                with self.subTest(name=name, version=version):
                    back = Circuit.from_schematic(self.through(
                        c.to_schematic(5141), version=version))
                    self.assertEqual(intent(back), intent(c))
                    self.assertEqual(held(back), held(c))
                    self.assertEqual(back, c)
                    taken = self.TAKEN[name]
                    self.assertEqual(back.provenance,
                                     Found("a schematic", taken))
                    said = (", ".join(taken[:-1]) + " and " + taken[-1])
                    self.assertIn(f"read from a schematic, its {said} with "
                                  f"it", back.describe().splitlines())
        void = SAMPLES["garden corner"].to_schematic(5141, void=True)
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
                        placed.to_schematic(5141))).at(*frame.origin)
                    for answer in ("world_cells", "world_ports", "world_nets",
                                   "world_volume", "world_block_entities",
                                   "world_entities"):
                        self.assertEqual(getattr(back, answer)(),
                                         getattr(placed, answer)(), answer)
                    self.assertEqual({back.world_cell(cell)
                                      for cell in back.casing},
                                     {placed.world_cell(cell)
                                      for cell in placed.casing})
                    self.assertEqual(back.name, c.name)
                    self.assertEqual(back.layout_digest(),
                                     placed.placed_digest())

    def test_a_circuit_holding_contents_gives_every_field_back(self):
        """A circuit holding block entities and entities comes back from its
        ``.schem``, in either container version, as itself -- every field
        of its intent, an items net's kind among it, what each block entity
        holds and every entity -- and a placed circuit's ``.schem`` gives
        back what it places, each frame hung on the side its frame turned
        its own to."""
        for c in (holding(), hopper_line(), stocked(), frame_and_cart()):
            for version in (3, 2):
                with self.subTest(name=c.name, version=version):
                    back = Circuit.from_schematic(self.through(
                        c.to_schematic(5141), version=version))
                    self.assertEqual(intent(back), intent(c))
                    self.assertEqual(held(back), held(c))
                    self.assertEqual(back, c)
            for frame in (Frame((5, 60, -7), "west"),
                          Frame((-3, 70, 12), "north", mirrored=True)):
                with self.subTest(name=c.name, frame=frame):
                    placed = c.turned(frame)
                    back = Circuit.from_schematic(self.through(
                        placed.to_schematic(5141))).at(*frame.origin)
                    for answer in ("world_cells", "world_ports", "world_nets",
                                   "world_volume", "world_block_entities",
                                   "world_entities"):
                        self.assertEqual(getattr(back, answer)(),
                                         getattr(placed, answer)(), answer)
                    self.assertEqual(back.layout_digest(),
                                     placed.placed_digest())

    def test_a_structure_file_gives_back_what_it_holds(self):
        """A structure file this library writes -- each block entity as its
        block's ``nbt``, each entity as a ``pos``, a ``blockPos`` and an
        ``nbt`` holding the schematic's own tag, its position counted from
        the structure's corner -- gives back the cells, what each block
        entity holds and every entity, with no intent, so no name, casing,
        port or net; the cells its entities stand or hang in, air in the
        file, are no volume. (The game's structure block saves an entity's
        ``nbt`` as the entity saves itself, at its world position and under
        its own ``UUID``: ``StructureTemplate.fillEntityList``, javap 26.3.
        This file is not that one.)"""
        c = stocked()
        back = Circuit.from_schematic(self.through(
            c.to_schematic(5141), "file.nbt", format="structure"))
        a0, u0, o0 = c.bounds()[0]

        def shifted(mapping) -> dict:
            return {(a - a0, u - u0 - 1, o - o0): value
                    for (a, u, o), value in mapping.items()}

        self.assertEqual(dict(back.blocks), shifted(c.blocks))
        self.assertEqual(held(back), (shifted(c.block_entities),
                                      shifted(c.occupants)))
        self.assertEqual(dict(back.volume), {})
        self.assertEqual(back.layout_digest(), c.layout_digest())
        self.assertEqual((back.name, dict(back.ports), back.nets),
                         ("a structure file", {}, ()))
        self.assertEqual(back.provenance, Found("a structure file"))

    def test_what_no_part_holds_is_refused_naming_each(self):
        """What a schematic holds that no part holds is refused, every fault
        named by its cell in the schematic -- the cells' in ``(y, z, x)``
        order, then the entities' in the schematic's: a block entity stale
        under a block that keeps another, or none; a jukebox's, which no
        part writes; a hopper's read raw, a key the game would not write
        there added, and one never ticked since it was written; a second
        frame in one cell; an item, which no part puts in a circuit; and a
        fixed frame, which no part writes. The words are this library's
        own."""
        s = Schematic.new(4, 2, 2, 5141, fill="minecraft:structure_void")
        for x in range(4):
            for z in range(2):
                s.set_block(x, 0, z, "minecraft:stone")
                s.set_block(x, 1, z, "minecraft:air")
        s.set_block(0, 1, 0, "minecraft:chest")
        s.set_block_entity(0, 1, 0, Contents.hopper(cooldown=0).nbt(5141))
        s.set_block(1, 1, 0, "minecraft:jukebox")
        s.set_block_entity(1, 1, 0, TagCompound({
            "id": TagString("minecraft:jukebox")}))
        s.set_block(2, 1, 0, "minecraft:hopper")
        bogus = Contents.hopper(cooldown=0).nbt(5141)
        bogus["Bogus"] = TagInt(1)
        s.set_block_entity(2, 1, 0, bogus)
        s.set_block(3, 1, 0, "minecraft:hopper")
        s.set_block_entity(3, 1, 0, Contents.hopper().nbt(5141))
        s.set_block_entity(0, 1, 1, Contents.chest().nbt(5141))
        frame = Occupant.item_frame(on="down")
        s.entities += [
            frame.nbt(5141, cell=(1, 1, 1), uuid=(1, 2, 3, 4)),
            frame.nbt(5141, cell=(1, 1, 1), uuid=(1, 2, 3, 5)),
            stand("minecraft:item", (2.5, 1.0, 1.5)),
            Occupant.item_frame(on="down", fixed=True).nbt(
                5141, cell=(3, 1, 1), uuid=(1, 2, 3, 6))]
        for given in (True, False):
            with self.subTest(intent=given):
                with self.assertRaises(Refused) as caught:
                    Circuit.from_schematic(s, intent=given)
                self.assertNotIsInstance(caught.exception, IllegalBlock)
                self.assertEqual(caught.exception.faults, [
                    "(0, 1, 0) holds minecraft:chest[facing=north,type=single,"
                    "waterlogged=false] with a minecraft:hopper block entity "
                    "stored, which only a block of its type keeps",
                    "(1, 1, 0) holds minecraft:jukebox[has_record=false,"
                    "playlist_mode=false] with a minecraft:jukebox block "
                    "entity stored: it holds a block entity, and no part "
                    "writes one for it yet",
                    "(2, 1, 0) holds minecraft:hopper[enabled=true,"
                    "facing=down] with a minecraft:hopper block entity as "
                    "stored at DataVersion 5141, which no case here reads: a "
                    "part holds only what a contents case reads",
                    "the hopper at (3, 1, 0) holds TransferCooldown -1: the "
                    "game has not ticked it since it was written, and its "
                    "first tick sets 0 (HopperBlockEntity.pushItemsTick); a "
                    "part writes 0",
                    "(0, 1, 1) holds minecraft:air with a minecraft:chest "
                    "block entity stored, which only a block of its type "
                    "keeps",
                    "(1, 1, 1) holds an item frame and an item frame: a "
                    "circuit puts one entity in a cell",
                    "(2, 1, 1) holds an item, which no part puts in a "
                    "circuit: a part puts a chest minecart, a glow item "
                    "frame, a hopper minecart, an item frame, a minecart, a "
                    "painting or a villager there",
                    "(3, 1, 1) holds an item frame no part writes (item frame "
                    "hung on the block below it, empty, fixed): Part.frame "
                    "hangs a frame neither fixed nor invisible"])
                self.assertTrue(str(caught.exception).startswith(
                    "a schematic cannot be read as a circuit: 8 faults, "
                    "first: (0, 1, 0) holds"), str(caught.exception))

    def test_an_entity_no_part_puts_or_of_no_type_is_refused(self):
        """An entity no part puts, a pig, or one of another namespace
        whatever its path, is refused as no part's; and one that names no
        type, by the cell its position falls in, or by its entry in the
        schematic's entity list where it falls in none. A painting has its
        part since group 5 (``Part.painting``) and a villager since group
        10 (``Part.villager``), so one stored as no painting or villager
        the game saves -- a bare id and a position -- is refused as what
        no contents case reads, as a frame stored so is. No later phase
        brings a part for an entity now (``_ENTITIES_PLANNED`` is empty),
        and where one did, the refusal named the part and the phase. The
        words are this library's own."""
        self.assertEqual(dict(circuit_module._ENTITIES_PLANNED), {})
        s = Schematic.new(5, 1, 1, 5141, fill="minecraft:air")
        nameless = stand("minecraft:pig", (4.5, 0.0, 0.5))
        del nameless["id"]
        s.entities += [stand("minecraft:villager", (0.5, 0.0, 0.5)),
                       stand("minecraft:painting", (1.5, 0.0, 0.5)),
                       stand("minecraft:pig", (2.5, 0.0, 0.5)),
                       stand("othermod:villager", (3.5, 0.0, 0.5)),
                       nameless, TagCompound()]
        puts = ("which no part puts in a circuit: a part puts a chest "
                "minecart, a glow item frame, a hopper minecart, an item "
                "frame, a minecart, a painting or a villager there")
        unnamed = ("holds an entity stored in the schematic, at DataVersion "
                   "5141, which names no type in its id")
        no_case = ("as stored at DataVersion 5141, which no case here "
                   "reads: an entity part holds only what a contents case "
                   "reads")
        expected = [
            f"(0, 0, 0) holds a minecraft:villager {no_case}",
            f"(1, 0, 0) holds a minecraft:painting {no_case}",
            f"(2, 0, 0) holds a pig, {puts}",
            f"(3, 0, 0) holds a villager, {puts}",
            f"(4, 0, 0) {unnamed}",
            f"entry 6 of the schematic's entity list {unnamed}"]
        with self.assertRaises(Refused) as caught:
            Circuit.from_schematic(s)
        self.assertEqual(caught.exception.faults, expected)
        # The words a planned row gives, held with one put in for the
        # test: the game's pig named with its part and phase, another
        # namespace's never.
        planned = types.MappingProxyType(
            {"pig": ("Part.pig", "a later phase")})
        with mock.patch.object(circuit_module, "_ENTITIES_PLANNED",
                               planned):
            s.entities[3]["id"] = TagString("othermod:pig")
            with self.assertRaises(Refused) as caught:
                Circuit.from_schematic(s)
        expected[2] = (f"(2, 0, 0) holds a pig, {puts}, and Part.pig comes "
                       f"with a later phase")
        expected[3] = f"(3, 0, 0) holds a pig, {puts}"
        self.assertEqual(caught.exception.faults, expected)

    def test_a_version_nothing_was_read_at_is_refused(self):
        """A schematic is read at its own DataVersion: a block entity held
        at one no block entity was read from the game at, or an entity at
        one no entity was read at in its test server, is refused, naming
        each, never read as another version's; and at 26.2's 4903 a furnace
        stored as 26.2 stores it comes back as the part, while one in its
        26.3 form reads raw and is refused. The words are this library's
        own."""
        s = Circuit([stone((0, -1, 0)), Part.hopper((0, 0, 0), into="down")],
                    name="hopper").to_schematic(5141)
        s.data_version = 4671
        with self.assertRaises(Refused) as caught:
            Circuit.from_schematic(s)
        self.assertEqual(caught.exception.faults, [
            "(0, 1, 0) holds a hopper block entity stored in the schematic, "
            "at DataVersion 4671, and what a hopper holds was read from the "
            "game only at DataVersion 4903 (26.2), 5023 (26.3), 5136 (26.4) and "
            "5141 (26.4.1)"])
        s = frame_and_cart().to_schematic(5141)
        s.data_version = 4903
        with self.assertRaises(Refused) as caught:
            Circuit.from_schematic(s)
        self.assertEqual(caught.exception.faults, [
            "(1, 1, 0) holds an item frame stored in the schematic, at "
            "DataVersion 4903, and what an item frame holds was read from "
            "the game only at DataVersion 5141 (26.4.1), inside its test "
            "server",
            "(2, 1, 0) holds a hopper minecart stored in the schematic, at "
            "DataVersion 4903, and what a hopper minecart holds was read "
            "from the game only at DataVersion 5141 (26.4.1), inside its test "
            "server"])
        older = self.through(furnaces().to_schematic(4903))
        self.assertEqual(Circuit.from_schematic(older), furnaces())
        older.set_block_entity(0, 1, 0,
                               parse_snbt(vendored("empty.furnace", 5023)))
        with self.assertRaises(Refused) as caught:
            Circuit.from_schematic(older)
        self.assertEqual(caught.exception.faults, [
            "(0, 1, 0) holds minecraft:furnace[facing=north,lit=false] with "
            "a minecraft:furnace block entity as stored at DataVersion 4903, "
            "which no case here reads: a part holds only what a contents "
            "case reads"])

    def test_a_structure_file_gives_back_its_cells_alone(self):
        for name, c in SAMPLES.items():
            with self.subTest(name=name):
                back = Circuit.from_schematic(self.through(
                    c.to_schematic(5141), "file.nbt", format="structure"))
                a0, u0, o0 = c.bounds()[0]

                def shifted(mapping) -> dict:
                    return {(a - a0, u - u0 - 1, o - o0): value
                            for (a, u, o), value in mapping.items()}

                self.assertEqual(dict(back.blocks), shifted(c.blocks))
                self.assertEqual(held(back), (shifted(c.block_entities),
                                              shifted(c.occupants)))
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
            lamp_line().to_schematic(5141), "file.nbt", format="structure"),
            name="mine")
        self.assertEqual(named.name, "mine")

    def test_an_edited_schem_refuses_its_intent_naming_both_layouts(self):
        c = SAMPLES["lamp line"]
        s = c.to_schematic(5141)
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
        turned = c.to_schematic(5141).rotated(90)
        with self.assertRaises(Refused) as caught:
            Circuit.from_schematic(turned)
        self.assertIn("it was turned or edited after it was written",
                      str(caught.exception))
        self.assertIn("offset", str(caught.exception))
        cells = Circuit.from_schematic(turned, intent=False)
        self.assertEqual(cells.at(0, 0, 0).world_cells(),
                         c.turned(Frame((0, 0, 0), "west")).world_cells())

    def test_a_dust_standing_wrong_is_refused_by_the_replay(self):
        s = SAMPLES["lamp line"].to_schematic(5141)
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

    def test_metadata_its_cells_do_not_bear_out_is_refused(self):
        def edited(change):
            s = SAMPLES["torch inverter"].to_schematic(5141)
            change(s.metadata["HeatonVoxel"], s)
            return s

        cases = (
            (lambda h, s: h.__setitem__("Format", TagInt(3)),
             "is format 3, and this library reads formats 1 and 2"),
            (lambda h, s: h.__setitem__("Format", TagInt(2)),
             "format 2 and its cells are layout"),
            (lambda h, s: h["Nets"][0].__setitem__("Kind", TagInt(1)),
             "gives net 'invert' no Kind"),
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
            s = SAMPLES["torch inverter"].to_schematic(5141)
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
            (lambda h: h["Nets"][0].__setitem__("Kind", TagString("items")),
             "items net 'invert' starts at (0, 0, 0)"),
            (lambda h: h["Nets"][0].__setitem__("Kind", TagString("water")),
             "the kind of net 'invert' is one of signal, items, not 'water'"),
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
                        SAMPLES["torch inverter"].to_schematic(5141),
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
                    self.through(c.to_schematic(5141)), **arguments)
                self.assertEqual(back.provenance, Found("a schematic", taken))
                self.assertEqual([said for said in back.describe().splitlines()
                                  if said.startswith("read from")], [line])

    def test_a_block_that_keeps_a_block_entity_is_refused_stored_or_not(self):
        """A chest set as a block, with no block entity stored, is a block
        the game makes one the first time something asks the level for it
        or changes its state -- not on loading its chunk, whose loader puts
        in place only the block entities it stores (javap, 26.3): refused
        by the cell the schematic holds it in and its state there, since a
        part is read with what its block entity holds. With one stored that
        holds no more than an ``id`` it reads raw, and is refused once, as
        stored. The words are this library's own."""
        s = lamp_line().to_schematic(5141)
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
                    "and none is stored: the game makes it one the first time "
                    "something asks the level for it or changes its state, "
                    "and a part is read with what one holds",
                    "(1, 1, 1) holds minecraft:hopper[enabled=true,"
                    "facing=down], whose block keeps a block entity, and none "
                    "is stored: the game makes it one the first time "
                    "something asks the level for it or changes its state, "
                    "and a part is read with what one holds"])
                self.assertIn("a schematic cannot be read as a circuit: 2 "
                              "faults, first: (2, 0, 1) holds",
                              str(caught.exception))
        s.set_block_entity(2, 0, 1, TagCompound({
            "id": TagString("minecraft:chest")}))
        with self.assertRaises(Refused) as caught:
            Circuit.from_schematic(s)
        self.assertEqual(caught.exception.faults[0],
                         "(2, 0, 1) holds minecraft:chest[facing=east,"
                         "type=single,waterlogged=false] with a "
                         "minecraft:chest block entity as stored at "
                         "DataVersion 5141, which no case here reads: a part "
                         "holds only what a contents case reads",
                         "a stored one is named once, as stored")
        self.assertEqual(len(caught.exception.faults), 2)

    def test_a_moving_piston_with_no_block_entity_stored(self):
        """A moving piston is the one block the game never makes a block
        entity for where none is stored (javap, 26.3:
        ``MovingPistonBlock.newBlockEntity`` gives none, and only a
        piston's stroke places a moving piston with one), so it is refused in
        words of its own, never told the game makes it one; with its block
        entity stored, a stroke caught midway, it is named by the block that
        stands there, a moving piston, and refused as a stroke -- never as
        the piston its block entity's type names. It is known by its class,
        which the generated facts give it alone among the blocks that keep
        one, under the piston type declared for it, so a game that moved
        either fails here by name."""
        s = lamp_line().to_schematic(5141)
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
            "(2, 0, 1) holds minecraft:moving_piston[facing=up,type=sticky] "
            "with a minecraft:piston block entity stored: a moving piston is "
            "a travel in progress, never a block a circuit holds"])
        self.assertEqual(_MOVING_PISTON, "MovingPistonBlock")
        self.assertEqual([name for name in sorted(BLOCK_IDS)
                          if block_entity_of(name) is not None
                          and _MOVING_PISTON in classes_of(name)],
                         ["minecraft:moving_piston"])
        self.assertEqual(block_entity_of("minecraft:moving_piston"),
                         ("minecraft:piston", -1))

    def test_other_metadata_is_no_intent(self):
        s = lamp_line().to_schematic(5141)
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
        s = lamp_line().to_schematic(5141)
        self.assertEqual(Circuit.from_schematic(s, name="mine").name, "mine")
        self.assertEqual(Circuit.from_schematic(s).name, "lamp line")

    def test_what_from_schematic_takes(self):
        with self.assertRaises(TypeError):
            Circuit.from_schematic("lamp.schem")
        with self.assertRaises(NBTError):
            Circuit.from_schematic(lamp_line().to_schematic(5141),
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
        b.stamp(c.to_schematic(5141), origin, rotate=90 * frame.quarters,
                mirror="x" if mirrored else None)
        placed[frame] = c.turned(frame)
    return directory, save, b, placed


def stamped(test, c: Circuit):
    """:func:`stamping`'s scene, its directory and save, and the eight
    placed circuits by frame."""
    directory, save, _, placed = stamping(test, c)
    return directory, save, placed


def shift_entity(save, cell, kind: str, step) -> tuple:
    """Move the entity of ``kind`` stored standing or hanging in the world
    cell ``cell`` by ``step``: its ``Pos``, and a frame's ``block_pos``
    with it, so it stands as one moved there would. Gives the cell it
    stands in then."""
    storage = save.dimension().entity_chunk(cell[0] >> 4, cell[2] >> 4)
    for tag in storage.data["Entities"]:
        if (str(tag["id"]) == kind
                and tuple(math.floor(value) for value in tag["Pos"]) == cell):
            tag["Pos"] = TagList([TagDouble(float(value) + delta)
                                  for value, delta in zip(tag["Pos"], step)],
                                 TAG_DOUBLE)
            if "block_pos" in tag:
                tag["block_pos"] = TagIntArray([
                    int(value) + delta
                    for value, delta in zip(tag["block_pos"], step)])
            return tuple(math.floor(value) for value in tag["Pos"])
    raise AssertionError(f"no {kind} is stored at {cell}")


class ReadTests(MachineSceneCase):
    """A machine standing in the world, read back as its circuit -- what
    each block entity holds and each entity with it -- and refused where a
    dust does not stand as the wire rule derives it, or where what stands
    there is no part's."""

    def test_every_sample_reads_back_in_every_frame(self):
        """Every sample stamped in each of the eight frames reads back as
        itself -- its cells, what each block entity holds and every entity,
        each frame hung on the side its frame turned its own to -- and a box
        read with no frame reads the layout as placed."""
        for name, c in SAMPLES.items():
            _, save, placed = stamped(self, c)
            for frame, p in placed.items():
                with self.subTest(name=name, frame=frame):
                    read = Circuit.read(save, *p.box(), frame=frame)
                    self.assertEqual(dict(read.unplaced().blocks),
                                     dict(c.blocks))
                    self.assertEqual(held(read.unplaced()), held(c))
                    self.assertEqual(read.layout_digest(), c.layout_digest())
                    self.assertEqual(read.placed_digest(), p.placed_digest())
                    self.assertEqual(read.world_cells(), p.world_cells())
                    self.assertEqual(read.world_block_entities(),
                                     p.world_block_entities())
                    self.assertEqual(read.world_entities(),
                                     p.world_entities())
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

    def test_what_no_part_holds_is_refused_in_the_box(self):
        """A block entity left under air where its block was set over --
        ``set`` writes a block and nothing it holds -- is stale, which the
        game drops when it loads the chunk, and an item lying in the box is
        no entity a part puts in a circuit: each refused by its world cell.
        The words are this library's own."""
        directory, save = self.scene()
        hopper = Schematic.new(1, 1, 1, 5141)
        hopper.set_block(0, 0, 0, "minecraft:hopper")
        hopper.set_block_entity(0, 0, 0, Contents.hopper(cooldown=0).nbt(5141))
        b = Builder(save)
        b.stamp(hopper, (3, 64, 3))
        save.set_block(3, 64, 3, "minecraft:air")
        with self.assertRaises(Refused) as caught:
            Circuit.read(save, (2, 64, 2), (4, 65, 4))
        self.assertEqual(caught.exception.faults, [
            "(3, 64, 3) holds minecraft:air with a minecraft:hopper block "
            "entity stored, which the game drops when it loads the chunk"])
        item = Schematic.new(1, 1, 1, 5141)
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
            "(20, 64, 20) holds an item, which no part puts in a circuit: a "
            "part puts a chest minecart, a glow item frame, a hopper "
            "minecart, an item frame, a minecart, a painting or a villager "
            "there"])

    def test_a_hopper_line_reads_back_in_every_frame(self):
        """HopperRun's shape, stamped in each of the eight frames, reads
        back as itself: its cells, what each hopper and the chest hold --
        every hopper at rest, the first with its 64 ingots -- and the
        layout as placed."""
        c = hopper_line()
        _, save, placed = stamped(self, c)
        for frame, p in placed.items():
            with self.subTest(frame=frame):
                read = Circuit.read(save, *p.box(), frame=frame)
                self.assertEqual(dict(read.blocks), dict(c.blocks))
                self.assertEqual(held(read), held(c))
                self.assertEqual(read.world_block_entities(),
                                 p.world_block_entities())
                self.assertEqual(read.layout_digest(), c.layout_digest())
                self.assertEqual(read.placed_digest(), p.placed_digest())

    def test_a_hopper_moved_by_set_is_refused_twice_over(self):
        """A hopper moved a cell by ``set``, which writes a block and
        nothing it holds, leaves its block entity stale under air, which
        the game drops when it loads the chunk, and stands a hopper with
        none stored in the next cell: the read is refused for both, by
        their world cells. The words are this library's own."""
        _, save, placed = stamped(self, hopper_line())
        frame, p = next(iter(placed.items()))
        old, new = p.world_cell((0, 0, 1)), p.world_cell((1, 0, 1))
        state = p.world_cells()[old]
        save.set_block(*old, "minecraft:air")
        save.set_block(*new, state)
        with self.assertRaises(Refused) as caught:
            Circuit.read(save, *p.box(), frame=frame)
        self.assertEqual(caught.exception.faults, [
            f"{old} holds minecraft:air with a minecraft:hopper block entity "
            f"stored, which the game drops when it loads the chunk",
            f"{new} holds {state}, whose block keeps a block entity, and none "
            f"is stored: the game makes it one the first time something asks "
            f"the level for it or changes its state, and a part is read with "
            f"what one holds"])

    def test_a_hopper_set_over_with_stone_leaves_its_block_entity(self):
        """A hopper set over with stone by ``set``, which writes a block and
        nothing it holds, leaves its block entity under a block that keeps
        none, which the game drops when it loads the chunk: its loader asks
        ``BlockEntity.loadStatic``, which makes none for a block the type
        does not take (javap, 26.3). The read is refused by its world cell.
        The words are this library's own."""
        directory, save = self.scene()
        p = hopper_line().at(4, 63, 4)
        Builder(save).stamp(p.to_schematic(5141), p.frame.origin)
        self.assertEqual(held(Circuit.read(save, *p.box(), frame=p.frame)),
                         held(hopper_line()), "the line as laid")
        old = p.world_cell((0, 0, 1))
        self.assertIsNone(block_entity_of("minecraft:stone"),
                          "stone keeps no block entity")
        save.set_block(*old, "minecraft:stone")
        with self.assertRaises(Refused) as caught:
            Circuit.read(save, *p.box(), frame=p.frame)
        self.assertEqual(caught.exception.faults, [
            f"{old} holds minecraft:stone with a minecraft:hopper block "
            f"entity stored, which the game drops when it loads the chunk"])

    def test_only_the_entities_standing_in_the_box_are_read(self):
        """Two frames and carts side by side in one chunk, whose entity
        chunk stores all four: a box over either reads its own two alone,
        each entity taken by the cell its position falls in, as the lower
        tier's export takes one."""
        directory, save = self.scene()
        c = frame_and_cart()
        placed = (c.at(2, 63, 2), c.at(6, 63, 2))
        b = Builder(save)
        for p in placed:
            b.stamp(c.to_schematic(5141), p.frame.origin)
        self.assertEqual(
            len(save.dimension().entity_chunk(0, 0).data["Entities"]), 4,
            "one entity chunk stores all four")
        for p in placed:
            with self.subTest(at=p.frame.origin):
                read = Circuit.read(save, *p.box(), frame=p.frame)
                self.assertEqual(held(read), held(c))
                self.assertEqual(read.world_entities(), p.world_entities())

    def test_entity_storage_that_cannot_be_read_stops_the_read(self):
        """Entity storage that exists and cannot be read may hold the box's
        entities, so the read stops with an ``NBTError`` naming its chunk --
        never a refusal of what stands in the box, nor a circuit read
        without its entities -- whether its bytes do not decode, or its
        ``Entities`` is no list, or holds what is no entity's compound. The
        words are this library's own."""
        directory, save = self.scene()
        p = frame_and_cart().at(4, 63, 4)
        Builder(save).stamp(p.to_schematic(5141), p.frame.origin)
        save.save()
        path = os.path.join(directory, "dimensions", "minecraft",
                            "overworld", "entities", "r.0.0.mca")
        with open(path, "r+b") as handle:
            # The header's first entry is chunk (0, 0)'s: its sector.
            sector = struct.unpack(">I", b"\0" + handle.read(3))[0]
            self.assertGreater(sector, 0, "chunk (0, 0)'s entities are stored")
            handle.seek(sector * 4096 + 5)
            handle.write(b"\xff" * 32)     # the compressed payload, garbled
        with self.assertRaises(NBTError) as caught:
            Circuit.read(MinecraftSave.load(directory), *p.box())
        self.assertNotIsInstance(caught.exception, Refused)
        said = str(caught.exception)
        self.assertTrue(said.startswith("entity storage for chunk (0, 0) "
                                        "cannot be read ("), said)
        self.assertTrue(said.endswith("); entities may be standing there"),
                        said)
        directory, save = self.scene()
        Builder(save).stamp(p.to_schematic(5141), p.frame.origin)
        storage = save.dimension().entity_chunk(0, 0)
        for odd, why in (
                (TagString("two entities"),
                 "its Entities is a TagString, not a list"),
                (TagList([TagInt(1)], TAG_INT),
                 "its Entities holds a TagInt, not an entity's compound")):
            with self.subTest(why=why):
                storage.data["Entities"] = odd
                with self.assertRaises(NBTError) as caught:
                    Circuit.read(save, *p.box())
                self.assertNotIsInstance(caught.exception, Refused)
                self.assertEqual(str(caught.exception), (
                    f"entity storage for chunk (0, 0) cannot be read ({why}); "
                    f"entities may be standing there"))

    def test_a_frame_and_a_cart_read_back_and_read_moved(self):
        """A frame and a cart stamped in each of the eight frames read back
        as themselves, the frame hung on the side its frame turned its own
        to. Moved, each is read as another layout or refused, naming it:
        the frame re-hung a cell west, on the wall's other block, or the
        cart a cell south, is another layout; the cart moved within its
        cell is the cart at rest; and the frame a cell east, or the cart a
        cell west, shares a cell with the other, which no circuit holds.
        The refusal's words are this library's own."""
        c = frame_and_cart()
        _, save, placed = stamped(self, c)
        for frame, p in placed.items():
            with self.subTest(frame=frame):
                read = Circuit.read(save, *p.box(), frame=frame)
                self.assertEqual(held(read), held(c))
                self.assertEqual(read.world_entities(), p.world_entities())
                self.assertEqual(read.layout_digest(), c.layout_digest())
                self.assertEqual(read.placed_digest(), p.placed_digest())
        frame, p = next(iter(placed.items()))
        hung, stood = p.world_cell((1, 0, 0)), p.world_cell((2, 0, 0))
        hanging, standing = c.occupants[(1, 0, 0)], c.occupants[(2, 0, 0)]
        item, cart = "minecraft:item_frame", "minecraft:hopper_minecart"
        for cell, kind, step, expected in (
                (hung, item, (-1, 0, 0),
                 {(0, 0, 0): hanging, (2, 0, 0): standing}),
                (stood, cart, (0, 0, 1),
                 {(1, 0, 0): hanging, (2, 0, 1): standing}),
                (stood, cart, (0.25, 0.0, -0.25), dict(c.occupants))):
            with self.subTest(moved=kind, step=step):
                moved = shift_entity(save, cell, kind, step)
                read = Circuit.read(save, *p.box(), frame=frame)
                self.assertEqual(dict(read.occupants), expected)
                self.assertEqual(read.layout_digest() == c.layout_digest(),
                                 expected == dict(c.occupants))
                shift_entity(save, moved, kind,
                             tuple(-delta for delta in step))
        for cell, kind, step, there in ((hung, item, (1, 0, 0), stood),
                                        (stood, cart, (-1, 0, 0), hung)):
            with self.subTest(moved=kind, step=step):
                shift_entity(save, cell, kind, step)
                with self.assertRaises(Refused) as caught:
                    Circuit.read(save, *p.box(), frame=frame)
                self.assertEqual(caught.exception.faults, [
                    f"{there} holds an item frame and a hopper minecart: a "
                    f"circuit puts one entity in a cell"])
                shift_entity(save, there, kind,
                             tuple(-delta for delta in step))
        self.assertEqual(held(Circuit.read(save, *p.box(), frame=frame)),
                         held(c), "every entity moved back")

    def test_a_box_over_two_versions_reads_each_at_its_own(self):
        """Two furnaces laid across the seam between a 26.2 chunk and a
        26.3 one, each by a paste of its chunk's share at that chunk's
        version, as the writer lays them, store each the game's own text
        for its version -- 26.2's times shorts, with no speed multiplier --
        and the box reads back as the circuit, each block entity read at
        its own chunk's DataVersion, never at the newest of the two, which
        the export stamps over the box. Stored in its 26.3 form, the 26.2
        furnace reads raw and the box is refused; its chunk restamped to a
        version nothing was read at, it is refused naming that version.
        The words are this library's own."""
        directory, save = self.scene(5023, older=[(0, 0)])
        p = furnaces().turned(Frame((15, 63, 5)))
        b = Builder(save)
        for version, low, high in ((4903, (0, -64, 0), (15, 319, 15)),
                                   (5023, (16, -64, 0), (31, 319, 15))):
            b.stamp(p.to_schematic(version, within=(low, high)),
                    p.frame.origin)
        dim = save.dimension()

        def stored(chunk, cell):
            """The block entity chunk ``chunk`` stores at ``cell``, its
            entry in the chunk's list and its text less its position."""
            entries = dim.chunk(*chunk).data["block_entities"]
            for index, entry in enumerate(entries):
                if (int(entry["x"]), int(entry["y"]), int(entry["z"])) == cell:
                    return entries, index, to_snbt(TagCompound(
                        (key, value) for key, value in entry.items()
                        if key not in ("keepPacked", "x", "y", "z")))
            raise AssertionError(f"chunk {chunk} stores nothing at {cell}")

        self.assertEqual(stored((0, 0), (15, 64, 5))[2],
                         vendored("empty.furnace", 4903))
        self.assertEqual(stored((1, 0), (16, 64, 5))[2],
                         vendored("empty.furnace", 5023))
        read = Circuit.read(save, *p.box(), frame=p.frame)
        self.assertEqual(dict(read.blocks), dict(furnaces().blocks))
        self.assertEqual(held(read), held(furnaces()))
        self.assertEqual(read.placed_digest(), p.placed_digest())
        entries, index, _ = stored((0, 0), (15, 64, 5))
        newer = parse_snbt(vendored("empty.furnace", 5023))
        newer.update({"keepPacked": entries[index]["keepPacked"],
                      "x": TagInt(15), "y": TagInt(64), "z": TagInt(5)})
        entries[index] = newer
        with self.assertRaises(Refused) as caught:
            Circuit.read(save, *p.box(), frame=p.frame)
        self.assertEqual(caught.exception.faults, [
            "(15, 64, 5) holds minecraft:furnace[facing=north,lit=false] with "
            "a minecraft:furnace block entity as stored at DataVersion 4903, "
            "which no case here reads: a part holds only what a contents "
            "case reads"])
        dim.chunk(0, 0).data["DataVersion"] = TagInt(4671)
        dim.release(0, 0)
        with self.assertRaises(Refused) as caught:
            Circuit.read(save, *p.box(), frame=p.frame)
        self.assertEqual(caught.exception.faults, [
            "(15, 64, 5) holds a furnace block entity stored in chunk (0, 0), "
            "at DataVersion 4671, and what a furnace holds was read from the "
            "game only at DataVersion 4903 (26.2), 5023 (26.3), 5136 (26.4) and "
            "5141 (26.4.1)"])

    def test_an_entity_at_a_version_nothing_was_read_at_is_refused(self):
        """An entity is read at the DataVersion of the entity chunk that
        stores it: restamped to 26.2's 4903, at which no entity was read
        from the game's test server, or recording none, each entity is
        refused by its world cell. The words are this library's own."""
        directory, save = self.scene()
        p = frame_and_cart().at(4, 63, 4)
        Builder(save).stamp(p.to_schematic(5141), p.frame.origin)
        hung, stood = p.world_cell((1, 0, 0)), p.world_cell((2, 0, 0))
        clause = ("holds was read from the game only at DataVersion 5141 "
                  "(26.4.1), inside its test server")
        save.dimension().entity_chunk(0, 0).data["DataVersion"] = TagInt(4903)
        with self.assertRaises(Refused) as caught:
            Circuit.read(save, *p.box())
        self.assertEqual(caught.exception.faults, [
            f"{hung} holds an item frame stored in the entity chunk (0, 0), "
            f"at DataVersion 4903, and what an item frame {clause}",
            f"{stood} holds a hopper minecart stored in the entity chunk "
            f"(0, 0), at DataVersion 4903, and what a hopper minecart "
            f"{clause}"])
        save.dimension().entity_chunk(0, 0).data.pop("DataVersion")
        with self.assertRaises(Refused) as caught:
            Circuit.read(save, *p.box())
        self.assertEqual(caught.exception.faults[0], (
            f"{hung} holds an item frame stored in the entity chunk (0, 0), "
            f"which records no DataVersion, and what an item frame {clause}"))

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
        the frame's own terms, since a part is read with what its block
        entity holds. The words are this library's own."""
        directory, save = self.scene()
        save.set_block(20, 64, 20, "minecraft:chest[facing=north]")
        save.set_block(21, 64, 20, "minecraft:glass")
        frame = Frame((25, 63, 25), "west")
        with self.assertRaises(Refused) as caught:
            Circuit.read(save, (20, 64, 20), (21, 64, 20), frame=frame)
        self.assertNotIsInstance(caught.exception, IllegalBlock)
        self.assertEqual(caught.exception.faults, [
            "(20, 64, 20) holds minecraft:chest[facing=north,type=single,"
            "waterlogged=false], whose block keeps a block entity, and none "
            "is stored: the game makes it one the first time something asks "
            "the level for it or changes its state, and a part is read with "
            "what one holds"])
        self.assertIn("the world box (20, 64, 20)..(21, 64, 20) cannot be "
                      "read as a circuit: (20, 64, 20) holds",
                      str(caught.exception))

    def test_a_moving_piston_with_no_block_entity_stored(self):
        """A moving piston a script set as a block holds no block entity,
        and the game never makes it one: refused in words of its own, by
        its world cell and the state standing there, never by the frame's
        own terms. With its block entity stored, a stroke caught midway, it
        is named by its world cell and the moving piston standing there,
        refused as a stroke, never as the piston its block entity's type
        names."""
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
        stroke = Schematic.new(1, 1, 1, 5141)
        stroke.set_block(0, 0, 0, "minecraft:moving_piston[facing=up,"
                                  "type=sticky]")
        stroke.set_block_entity(0, 0, 0, TagCompound({
            "id": TagString("minecraft:piston")}))
        Builder(save).stamp(stroke, (3, 64, 3))
        with self.assertRaises(Refused) as caught:
            Circuit.read(save, (2, 64, 2), (4, 65, 4), frame=frame)
        self.assertEqual(caught.exception.faults, [
            "(3, 64, 3) holds minecraft:moving_piston[facing=up,type=sticky] "
            "with a minecraft:piston block entity stored: a moving piston is "
            "a travel in progress, never a block a circuit holds"])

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
        chunk = save.dimension().chunk(2, 0)
        chunk.data[_status_key(chunk)] = TagString("minecraft:features")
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

    # -- where an entity is stored --------------------------------------------

    def test_an_entity_with_no_readable_pos_is_refused_naming_its_chunk(self):
        """An entity in a chunk of the box whose ``Pos`` is not three finite
        numbers may stand in the box, so the read stops, naming the chunk:
        a ``Pos`` of two numbers, one holding a NaN, none at all, and one
        naming no type besides. The words are this library's own."""
        p = frame_and_cart().at(4, 63, 4)
        for pos, kind, said in (
                (TagList([TagDouble(4.5), TagDouble(64.0)], TAG_DOUBLE),
                 "minecraft:item_frame", "an item frame"),
                (TagList([TagDouble(4.5), TagDouble(math.nan),
                          TagDouble(4.5)], TAG_DOUBLE),
                 "minecraft:minecart", "a minecart"),
                (None, "minecraft:item_frame", "an item frame"),
                (None, None, "an entity naming no type")):
            with self.subTest(pos=pos, kind=kind):
                directory, save = self.scene()
                Builder(save).stamp(p.to_schematic(5141), p.frame.origin)
                tag = TagCompound()
                if kind is not None:
                    tag["id"] = TagString(kind)
                if pos is not None:
                    tag["Pos"] = pos
                save.dimension().entity_chunk(0, 0).data["Entities"].append(
                    tag)
                with self.assertRaises(NBTError) as caught:
                    Circuit.read(save, *p.box())
                self.assertNotIsInstance(caught.exception, Refused)
                self.assertEqual(str(caught.exception), (
                    f"entity storage for chunk (0, 0) holds {said} whose Pos "
                    f"is not three finite numbers ({pos!r}), so where it "
                    f"stands cannot be read; it may be standing in the box"))

    def frame_tag(self, save, cell) -> TagCompound:
        """The item frame stored hanging in the world cell ``cell``."""
        storage = save.dimension().entity_chunk(cell[0] >> 4, cell[2] >> 4)
        for tag in storage.data["Entities"]:
            if (str(tag["id"]) == "minecraft:item_frame"
                    and tuple(tag["block_pos"]) == cell):
                return tag
        raise AssertionError(f"no item frame is stored at {cell}")

    def test_a_frame_stored_off_its_face_reads_as_the_frame(self):
        """The game takes a frame's ``block_pos`` within 16 of the cell its
        ``Pos`` falls in and sets ``Pos`` from it
        (``BlockAttachedEntity.readAdditionalSaveData``, javap, 26.3), so a
        frame of the sample stored at its cell's center reads as the sample,
        in every frame."""
        c = SAMPLES["frame and cart"]
        _, save, placed = stamped(self, c)
        for frame, p in placed.items():
            with self.subTest(frame=frame):
                cell, = [spot for spot, held in p.world_entities().items()
                         if held.kind == "minecraft:item_frame"]
                tag = self.frame_tag(save, cell)
                tag["Pos"] = TagList([TagDouble(value + 0.5)
                                      for value in cell], TAG_DOUBLE)
                read = Circuit.read(save, *p.box(), frame=frame)
                self.assertEqual(read.layout_digest(), c.layout_digest())
                self.assertEqual(read.placed_digest(), p.placed_digest())

    def test_a_frame_hung_in_another_cell_than_it_is_stored_in_is_refused(self):
        """A frame whose ``Pos`` lies three cells along from its ``block_pos``,
        both in the box, is hung by the game at its ``block_pos`` as it loads
        it, while a circuit reads it where it is stored: refused, naming
        both cells. The words are this library's own."""
        directory, save = self.scene()
        p = frame_and_cart().at(4, 63, 4)
        Builder(save).stamp(p.to_schematic(5141), p.frame.origin)
        cell = p.world_cell((1, 0, 0))
        tag = self.frame_tag(save, cell)
        tag["Pos"] = TagList([TagDouble(float(value) + step) for value, step
                              in zip(tag["Pos"], (3, 0, 0))], TAG_DOUBLE)
        spot = (cell[0] + 3, cell[1], cell[2])
        low, high = p.box()
        high = (max(high[0], spot[0]), high[1], high[2])
        with self.assertRaises(Refused) as caught:
            Circuit.read(save, low, high)
        self.assertEqual(caught.exception.faults, [
            f"{spot} holds an item frame stored in the entity chunk (0, 0), "
            f"at DataVersion 5141 whose block_pos hangs it at {cell}: the "
            f"game moves it there as it loads it, and a circuit reads an "
            f"entity where it is stored"])

    def test_a_bridge_shaped_circuit_reads_back_with_its_piston_and_no_strokes(
            self):
        """A bridge-shaped circuit, made here from parts and stamped in each
        of the eight frames, reads back as its layout with its piston a
        ``Part.piston(pushing="up", sticky=True)`` and no stroke: a read
        cannot know what a piston was declared to move."""
        c = bridge()
        _, save, placed = stamped(self, c)
        for frame, p in placed.items():
            with self.subTest(frame=frame):
                read = Circuit.read(save, *p.box(), frame=frame)
                self.assertEqual(read.strokes, ())
                self.assertEqual(read.unplaced().strokes, ())
                self.assertIn(Part.piston(BRIDGE_PISTON, pushing="up",
                                          sticky=True), read.unplaced().parts)
                self.assertIn(Part.dust(BRIDGE_DUST, dot=True),
                              read.unplaced().parts)
                self.assertEqual(read.layout_digest(), c.layout_digest())
                self.assertEqual(read.placed_digest(), p.placed_digest())
                self.assertEqual(read.world_cells(), p.world_cells())
                self.assertIn("declares no stroke", read.describe())

    def test_a_bridge_with_one_cell_moved_is_another_layout(self):
        c = bridge()
        _, save, placed = stamped(self, c)
        for frame, p in placed.items():
            with self.subTest(frame=frame):
                bank = p.world_cells()[p.world_cell((0, -1, -2))]
                save.set_block(*p.world_cell((0, -1, -2)), "minecraft:air")
                save.set_block(*p.world_cell((1, -1, -2)), bank)
                read = Circuit.read(save, *p.box(), frame=frame)
                self.assertNotEqual(read.layout_digest(), c.layout_digest())
                self.assertNotEqual(read.placed_digest(), p.placed_digest())
                self.assertIn(Part.piston(BRIDGE_PISTON, pushing="up",
                                          sticky=True), read.unplaced().parts)

    def test_a_bridge_laid_with_its_arm_out_is_refused(self):
        """A bridge laid by hand with its stroke out -- the base extended,
        its arm before it and the deck block in the walkway -- or with an
        arm standing over a retracted base is refused: a circuit is read at
        rest, its pistons retracted (these words are this library's
        own)."""
        directory, save = self.scene()
        c = bridge()
        for origin, (facing, mirrored) in zip(SLOTS, FRAMES):
            frame = Frame(origin, facing, mirrored=mirrored)
            p = c.turned(frame)
            with self.subTest(facing=facing, mirrored=mirrored):
                for cell, state in p.world_pose("deck").items():
                    save.set_block(*cell, state)
                with self.assertRaises(NBTError) as caught:
                    Circuit.read(save, *p.box(), frame=frame)
                self.assertEqual(
                    str(caught.exception),
                    "(0, -3, 0) holds minecraft:sticky_piston[extended=true,"
                    "facing=up], a piston with its arm out: a circuit is read "
                    "at rest, its pistons retracted")
                rest = p.world_cells()
                arm = p.world_cell(BRIDGE_HOME)
                for cell, state in rest.items():
                    save.set_block(*cell, state)
                save.set_block(*p.world_cell((0, -1, 0)), "minecraft:air")
                save.set_block(*arm, p.world_pose("deck")[arm])
                with self.assertRaises(NBTError) as caught:
                    Circuit.read(save, *p.box(), frame=frame)
                self.assertEqual(
                    str(caught.exception),
                    "(0, -2, 0) holds minecraft:piston_head[facing=up,"
                    "short=false,type=sticky], a piston's arm: a circuit is "
                    "read at rest, its pistons retracted")
                save.set_block(*arm, rest[arm])
                self.assertEqual(Circuit.read(save, *p.box(), frame=frame)
                                 .layout_digest(), c.layout_digest())


def worked_cells(facing: str = "west", corner=(0, 0, 0)) -> dict:
    """The worked example's cells with its low corner at ``corner``: smooth
    stone under a repeater facing ``facing``."""
    x, y, z = corner
    return {(x, y, z): BlockState("minecraft:smooth_stone"),
            (x, y + 1, z): BlockState.parse(
                f"minecraft:repeater[facing={facing}]")}


def store(shift=(0, 0, 0)) -> tuple:
    """``(cells, block entities, entities)`` of :data:`STORE_TEXT`, moved
    by ``shift``: two hoppers feeding a chest a comparator reads, two
    frames in the cell north of the chest, a hopper cart beside the
    comparator and two plain carts above the box, the block entities and
    entities each given in an order that is neither ``(y, z, x)`` nor
    ``(x, y, z)``. Literal tails, written as given."""
    dx, dy, dz = shift

    def at(x: int, y: int, z: int) -> tuple:
        return (x + dx, y + dy, z + dz)

    cells = {at(-30, 64, 17): BlockState("minecraft:smooth_stone"),
             at(-29, 64, 17): BlockState("minecraft:chest"),
             at(-29, 64, 18): BlockState.parse(
                 "minecraft:comparator[facing=north]"),
             at(-30, 65, 17): BlockState.parse(
                 "minecraft:hopper[facing=east]"),
             at(-29, 65, 17): BlockState("minecraft:hopper")}
    block_entities = {
        at(-29, 65, 17): "minecraft:hopper {}",
        at(-30, 65, 17): "minecraft:hopper {TransferCooldown:0}",
        at(-29, 64, 18): "minecraft:comparator {OutputSignal:1}",
        at(-29, 64, 17): f"minecraft:chest {INGOTS}"}
    entities = [(at(-29, 66, 17), "minecraft:minecart - {}"),
                (at(-29, 64, 16), FRAME),
                (at(-30, 64, 18), f"minecraft:hopper_minecart - {INGOTS}"),
                (at(-29, 66, 17), "minecraft:minecart - {}"),
                (at(-29, 64, 16), "minecraft:item_frame down {}")]
    return cells, block_entities, entities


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

    # -- block entities and entities: format 2 -------------------------------

    def test_no_block_entity_and_no_entity_is_format_1_byte_for_byte(self):
        """With its block entities and entities None or empty, in any mix,
        a layout's text is format 1's byte for byte -- the header the
        default gives, every line, the digest -- so the worked digests
        hold, unturned and turned. This pins this library's own text."""
        north = worked_cells("north", (40, 70, -12))
        for block_entities in (None, {}):
            for entities in (None, (), []):
                sections = {"block_entities": block_entities,
                            "entities": entities}
                with self.subTest(**sections):
                    self.assertEqual(layout_format(**sections),
                                     LAYOUT_FORMAT)
                    for header in ({}, {"header": None}):
                        self.assertEqual(layout_text(worked_cells(), **header,
                                                     **sections), WORKED_TEXT)
                    self.assertEqual(layout_digest(worked_cells(), **sections),
                                     WORKED_DIGEST)
                    self.assertEqual(layout_text(north, **sections),
                                     TURNED_TEXT)
                    self.assertEqual(layout_digest(north, **sections),
                                     TURNED_DIGEST)
        self.assertEqual(LAYOUT_HEADER, "heaton-voxel circuit layout 1")
        self.assertTrue(WORKED_TEXT.startswith(LAYOUT_HEADER + "\n"))

    def test_a_circuit_with_no_contents_gives_its_shipped_pin(self):
        """Every pin the shipped verdict table holds for a rig's circuit or
        a catalog rule's -- 56 of its 61; the bench's five are laid in the
        probe's own code -- is the digest of that circuit's blocks with
        its block entities and entities None or empty: a layout with no
        contents is written in format 1, so no verdict the game gave
        moves. A circuit holding contents is pinned with them, and is left
        out here. The pins are this library's own digests, vendored with
        the verdicts, so this pins this library's own text."""
        from heaton_voxel.craft.build.machines import catalog, proven, rigs

        pins: dict = {}
        for pin, found in proven.VERDICTS.items():
            for verdict in found:
                pins.setdefault(verdict.rule, set()).add(pin)
        made = [(case.id, case.circuit) for case in rigs.cases()]
        for entry in catalog.RULES:
            for sample in catalog.samples(entry):
                made += [(case[0], case[1]) for case in sample.cases()]
        held = []
        for rule, c in made:
            if (rule not in pins or getattr(c, "block_entities", None)
                    or getattr(c, "occupants", None)):
                continue
            for block_entities in (None, {}):
                for entities in (None, ()):
                    self.assertIn(
                        layout_digest(c.blocks, block_entities=block_entities,
                                      entities=entities), pins[rule], rule)
            held.append(rule)
        self.assertGreaterEqual(len(held), 56, sorted(held))
        self.assertLessEqual({"lamp_switch", "lamp_switch_twin"}, set(held))

    def test_the_format_a_layout_is_written_in(self):
        """``layout_format`` is 1 with both sections None or empty and 2
        with either holding anything, judged by length alone, so a circuit
        may ask with its own values; what has no length is refused rather
        than read through. The default header names the format. This pins
        this library's own text."""
        self.assertEqual((LAYOUT_FORMAT, CONTENTS_FORMAT), (1, 2))
        self.assertEqual(layout_format(), 1)
        tail = "minecraft:chest {}"
        for block_entities, entities in (
                (None, None), ({}, None), (None, []), ({}, ()), ({}, [])):
            self.assertEqual(layout_format(block_entities, entities), 1)
        for block_entities, entities in (
                ({(0, 1, 0): tail}, None), (None, [((0, 2, 0), tail)]),
                ({(0, 1, 0): tail}, [((0, 2, 0), tail)]),
                ({(0, 1, 0): object()}, None),
                (None, {(0, 2, 0): object()})):
            self.assertEqual(layout_format(block_entities, entities), 2)
        for given in (iter(()), (cell for cell in ()), 5):
            for sections in ({"block_entities": given}, {"entities": given}):
                with self.subTest(**sections):
                    with self.assertRaises(NBTError):
                        layout_format(**sections)
        heads = {layout_text(worked_cells(), **sections).splitlines()[0]
                 for sections in ({"block_entities": {(0, 1, 0): tail}},
                                  {"entities": [((0, 2, 0), tail)]})}
        self.assertEqual(heads, {"heaton-voxel circuit layout 2"})

    def test_the_worked_layout_with_a_block_entity_and_its_digest(self):
        """The module docstring's format-2 example: a chest on smooth
        stone, its block entity given the literal tail ``minecraft:chest
        {}``; and the docstring gives both formats' worked digests. Which
        block keeps a block entity is not the text's to judge, so one at
        the stone's cell is written too. This pins this library's own
        text."""
        from heaton_voxel.craft.build.machines import layout

        cells = {(5, 63, -2): BlockState("minecraft:smooth_stone"),
                 (5, 64, -2): BlockState("minecraft:chest")}
        given = {(5, 64, -2): "minecraft:chest {}"}
        self.assertEqual(layout_text(cells, block_entities=given), CHEST_TEXT)
        self.assertEqual(
            hashlib.sha256(CHEST_TEXT.encode("utf-8")).hexdigest(),
            CHEST_DIGEST)
        self.assertEqual(layout_digest(cells, block_entities=given),
                         CHEST_DIGEST)
        self.assertEqual(layout_text(cells), CHEST_TEXT.replace(
            "layout 2", "layout 1").replace(
                "block_entity 0 1 0 minecraft:chest {}\n", ""))
        stray = {(5, 63, -2): "minecraft:chest {}"}
        self.assertEqual(layout_text(cells, block_entities=stray),
                         CHEST_TEXT.replace("block_entity 0 1 0",
                                            "block_entity 0 0 0"))
        self.assertNotEqual(
            layout_digest(cells, block_entities={
                (5, 64, -2): "minecraft:chest {Lock:{}}"}), CHEST_DIGEST)
        if layout.__doc__ is None:
            self.skipTest("docstrings are stripped (-OO)")
        for digest in (WORKED_DIGEST, TURNED_DIGEST, CHEST_DIGEST):
            self.assertIn(f"{digest[:8]}...{digest[-8:]}", layout.__doc__)

    def test_format_2_writes_its_tails_in_order(self):
        """A layout holding a block entity or an entity is format 2: format
        1's size and cell lines under its own header, then each block
        entity at its cell, in the cells' ``(y, z, x)`` order, then each
        entity at its anchor, in the anchors' ``(y, z, x)`` order and then
        by tail, two alike two lines -- in whatever order each was given,
        and wherever the whole stands. The tails are literal and written
        as given, so this pins this library's own text."""
        cells, block_entities, entities = store()
        text = layout_text(cells, block_entities=block_entities,
                           entities=entities)
        self.assertEqual(text, STORE_TEXT)
        self.assertEqual(
            layout_digest(cells, block_entities=block_entities,
                          entities=entities),
            hashlib.sha256(STORE_TEXT.encode("utf-8")).hexdigest())
        self.assertEqual(text.splitlines()[1:7],
                         layout_text(cells).splitlines()[1:],
                         "format 1's size and cell lines")
        backward = dict(reversed(list(block_entities.items())))
        self.assertEqual({layout_text(cells, block_entities=backward,
                                      entities=order)
                          for order in itertools.permutations(entities)},
                         {STORE_TEXT})
        self.assertEqual({layout_text(cells, block_entities=dict(order),
                                      entities=tuple(entities))
                          for order in itertools.permutations(
                              block_entities.items())},
                         {STORE_TEXT})
        for shift in ((1, 0, 0), (-1000, 200, 33), (30, -128, -17)):
            moved_cells, moved_block_entities, moved_entities = store(shift)
            with self.subTest(shift=shift):
                self.assertEqual(
                    layout_text(moved_cells,
                                block_entities=moved_block_entities,
                                entities=moved_entities), STORE_TEXT)
        cart = "entity 1 2 0 minecraft:minecart - {}\n"
        self.assertEqual(
            layout_text(cells, block_entities=block_entities,
                        entities=entities[1:]),
            STORE_TEXT.replace(cart + cart, cart), "one cart, one line")

    def test_z_orders_before_x_and_x_before_the_tail(self):
        """Every key of format 2's order decides where the others would
        order otherwise: two block entities on one y run by z, though
        their x and their tails run the other way, and two entities at one
        ``(y, z)`` by x, though their tails run the other way -- in
        whatever order each is given. This pins this library's own
        text."""
        cells = {(4, 70, -9): BlockState("minecraft:smooth_stone"),
                 (5, 70, -9): BlockState("minecraft:hopper"),
                 (4, 70, -8): BlockState("minecraft:chest")}
        block_entities = {
            (4, 70, -8): "minecraft:chest {}",
            (5, 70, -9): "minecraft:hopper {TransferCooldown:0}"}
        entities = [((5, 71, -9), "minecraft:chest_minecart - {}"),
                    ((4, 71, -9), "minecraft:minecart - {}")]
        expected = (
            "heaton-voxel circuit layout 2\n"
            "size 2 1 2\n"
            "0 0 0 minecraft:smooth_stone\n"
            "1 0 0 minecraft:hopper[enabled=true,facing=down]\n"
            "0 0 1 minecraft:chest[facing=north,type=single,"
            "waterlogged=false]\n"
            "block_entity 1 0 0 minecraft:hopper {TransferCooldown:0}\n"
            "block_entity 0 0 1 minecraft:chest {}\n"
            "entity 0 1 0 minecraft:minecart - {}\n"
            "entity 1 1 0 minecraft:chest_minecart - {}\n")
        self.assertEqual({layout_text(cells, block_entities=dict(given),
                                      entities=order)
                          for given in itertools.permutations(
                              block_entities.items())
                          for order in itertools.permutations(entities)},
                         {expected})
        self.assertEqual(
            layout_digest(cells, block_entities=block_entities,
                          entities=entities),
            hashlib.sha256(expected.encode("utf-8")).hexdigest())

    def test_an_anchor_outside_the_box_is_counted_from_its_low_corner(self):
        """``size`` is the cells' box alone and every offset is from its
        low corner, so an entity anchored below, north and west of the box
        has offsets below 0, one past its high side offsets past its size,
        and the cells' lines stand as they do alone. The tails are
        literal, so this pins this library's own text."""
        expected = (WORKED_TEXT.replace("layout 1", "layout 2")
                    + "entity -1 -2 -3 minecraft:minecart - {}\n"
                    + "entity 0 1 -1 minecraft:item_frame south {}\n"
                    + "entity 2 5 0 minecraft:minecart - {}\n")
        cells = worked_cells(corner=(7, 2, -5))
        entities = [((9, 7, -5), "minecraft:minecart - {}"),
                    ((7, 3, -6), "minecraft:item_frame south {}"),
                    ((6, 0, -8), "minecraft:minecart - {}")]
        self.assertEqual(layout_text(cells, entities=entities), expected)
        self.assertEqual(layout_digest(cells, entities=entities),
                         hashlib.sha256(expected.encode("utf-8")).hexdigest())

    def test_a_derived_text_keeps_its_tails_as_given(self):
        """``header`` and ``text`` change the first line and each cell's
        state part, as a class text asks, and leave every tail as given.
        This pins this library's own text."""
        cells = {(0, 0, 0): BlockState("minecraft:smooth_stone"),
                 (0, 1, 0): BlockState("minecraft:chest")}
        said = layout_text(cells, header="heaton-voxel circuit class 2",
                           text=lambda cell, state: f"~{cell[1]}",
                           block_entities={(0, 1, 0): "minecraft:chest {}"},
                           entities=[((0, 2, 0), "minecraft:minecart - {}")])
        self.assertEqual(said, (
            "heaton-voxel circuit class 2\n"
            "size 1 2 1\n"
            "0 0 0 ~0\n"
            "0 1 0 ~1\n"
            "block_entity 0 1 0 minecraft:chest {}\n"
            "entity 0 2 0 minecraft:minecart - {}\n"))

    def test_a_block_entity_stands_in_a_cell_of_the_layout(self):
        """A block entity is a block's, so one keyed by a cell the layout
        does not hold -- outside its box, in a hole inside it, or by a
        cell that is no three whole numbers, which no equal key may stand
        in for -- is refused by the text and the digest alike, naming the
        cell; and the block entities are a mapping, one a cell. This pins
        this library's own text."""
        cells = {(0, 0, 0): BlockState("minecraft:smooth_stone"),
                 (1, 0, 0): BlockState("minecraft:smooth_stone"),
                 (1, 1, 0): BlockState("minecraft:chest")}
        tail = "minecraft:chest {}"
        for cell in ((0, 1, 0), (5, 5, 5), (1, -1, 0), (1, 1, 1), (1, 1),
                     (1, 1.0, 0), (1, True, 0), (True, 1, 0), "110", None):
            for call in (layout_text, layout_digest):
                with self.subTest(cell=cell, call=call.__name__):
                    with self.assertRaises(NBTError) as caught:
                        call(cells, block_entities={cell: tail})
                    self.assertIn(repr(cell), str(caught.exception))
        for given in ([((1, 1, 0), tail)], (((1, 1, 0), tail),), tail, 5):
            for call in (layout_text, layout_digest):
                with self.subTest(block_entities=given, call=call.__name__):
                    with self.assertRaises(NBTError):
                        call(cells, block_entities=given)
        self.assertEqual(
            layout_text(cells, block_entities={(1, 1, 0): tail}), (
                "heaton-voxel circuit layout 2\n"
                "size 2 2 1\n"
                "0 0 0 minecraft:smooth_stone\n"
                "1 0 0 minecraft:smooth_stone\n"
                "1 1 0 minecraft:chest[facing=north,type=single,"
                "waterlogged=false]\n"
                "block_entity 1 1 0 minecraft:chest {}\n"))

    def test_a_tail_is_one_line_of_text(self):
        """A tail is written as given, so it is held to one line of text: a
        string, not empty, no space at either end, and none of the
        characters that end a line or are no text -- every control
        character, the line and paragraph separators, a lone surrogate --
        among which is each one ``str.splitlines`` breaks a line at. Any
        other text is kept as given, the same under every Python: spaces
        inside, a snowman, a no-break space, a joiner, an ideographic
        space, and a character the oldest Python's Unicode tables do not
        assign. This pins this library's own text."""
        cells = {(0, 0, 0): BlockState("minecraft:smooth_stone"),
                 (0, 1, 0): BlockState("minecraft:chest")}
        tail = "minecraft:chest {}"
        breaks = ("\n\r\x0b\x0c\x1c\x1d\x1e\x85"
                  "\N{LINE SEPARATOR}\N{PARAGRAPH SEPARATOR}")
        for ch in breaks:
            self.assertEqual(len(f"a{ch}b".splitlines()), 2, repr(ch))
        refused = [tail.replace(" ", ch) for ch in breaks]
        refused += [tail + "\n", tail + "\r\n", "\n" + tail,
                    f"{tail}\nentity 0 2 0 {tail}",
                    tail.replace(" ", "\t"), tail.replace(" ", "\x00"),
                    tail.replace(" ", "\x1b"), tail.replace(" ", "\x7f"),
                    tail.replace(" ", "\x9f"), tail + "\ud800",
                    "\udfff" + tail, chr(0xD83D) + chr(0xDE00) + tail,
                    "", " ", " " + tail, tail + " ",
                    None, tail.encode("utf-8"), 5, ("minecraft:chest", "{}")]
        for given in refused:
            for sections in ({"block_entities": {(0, 1, 0): given}},
                             {"entities": [((0, 2, 0), given)]}):
                for call in (layout_text, layout_digest):
                    with self.subTest(tail=given, call=call.__name__,
                                      sections=sorted(sections)):
                        with self.assertRaises(NBTError) as caught:
                            call(cells, **sections)
                        self.assertIn(repr(given), str(caught.exception))
        named = ('minecraft:chest {Items:[{Slot:0b,components:{'
                 '"minecraft:custom_name":"a  b \N{SNOWMAN}\N{NO-BREAK SPACE}'
                 '\N{ZERO WIDTH JOINER}\N{IDEOGRAPHIC SPACE}\U0001fae0"},'
                 'count:1,id:"minecraft:stick"}]}')
        sections = {"block_entities": {(0, 1, 0): named},
                    "entities": [((0, 2, 0), named)]}
        text = layout_text(cells, **sections)
        self.assertEqual(text.splitlines()[-2:],
                         [f"block_entity 0 1 0 {named}",
                          f"entity 0 2 0 {named}"])
        self.assertEqual(text.count("\n"), 6)
        self.assertEqual(layout_digest(cells, **sections),
                         hashlib.sha256(text.encode("utf-8")).hexdigest())

    def test_an_entity_is_an_anchor_and_a_tail(self):
        """Entities are a sequence of ``(anchor, tail)`` pairs -- never a
        mapping, since two may stand at one anchor -- each anchor three
        whole numbers; anything else is refused by the text and the digest
        alike. Any iterable of pairs is read once, so a tuple or an
        iterator gives the list's text. This pins this library's own
        text."""
        tail = "minecraft:minecart - {}"
        refused = [{(0, 2, 0): tail}, [((0, 2, 0), tail, tail)],
                   [((0, 2, 0),)], [tail], [((0, 2), tail)],
                   [((0, 2.0, 0), tail)], [((True, 2, 0), tail)],
                   [(None, tail)], [("020", tail)], 5, tail]
        for given in refused:
            for call in (layout_text, layout_digest):
                with self.subTest(entities=given, call=call.__name__):
                    with self.assertRaises(NBTError):
                        call(worked_cells(), entities=given)
        expected = (WORKED_TEXT.replace("layout 1", "layout 2")
                    + "entity 0 2 0 minecraft:minecart - {}\n")
        for given in ([((0, 2, 0), tail)], (((0, 2, 0), tail),),
                      iter([((0, 2, 0), tail)]),
                      (pair for pair in [((0, 2, 0), tail)])):
            with self.subTest(entities=given):
                self.assertEqual(layout_text(worked_cells(), entities=given),
                                 expected)

    # -- a circuit holding contents and entities -----------------------------

    def test_a_circuit_holding_contents_is_written_in_format_2(self):
        """A circuit with block entities or entities writes its layout in
        format 2: a line for each block entity, its type and the canonical
        text of what it holds, and a line for each entity, its type, the
        side of its cell a frame hangs on or ``-`` for a cart, and the
        canonical text of the occupant -- in the rule's own cells and
        terms, the same placed or unplaced; as placed, at the world's
        cells, a frame's side turned with them. The class text is the same
        under the class header of format 2. This pins this library's own
        text: the canonical texts are the contents values' own."""
        c = holding()
        self.assertEqual(c.layout_text(), HOLDING_TEXT)
        self.assertEqual(c.layout_digest(), hashlib.sha256(
            HOLDING_TEXT.encode("utf-8")).hexdigest())
        self.assertEqual((c.placed_text(), c.placed_digest()),
                         (HOLDING_TEXT, c.layout_digest()))
        west = c.turned(Frame((10, 60, 10), "west"))
        self.assertEqual(west.placed_text(), HOLDING_WEST_TEXT)
        self.assertEqual(west.placed_digest(), hashlib.sha256(
            HOLDING_WEST_TEXT.encode("utf-8")).hexdigest())
        self.assertEqual((west.layout_text(), west.layout_digest()),
                         (HOLDING_TEXT, c.layout_digest()),
                         "the rule's digest, the same placed or unplaced")
        self.assertEqual(c.class_text(), HOLDING_TEXT.replace(
            "circuit layout 2", "circuit class 2"))
        cased = holding(parts=[stone((a, -1, 0), casing=True)
                               for a in range(3)]
                        + holding_parts(floor=False))
        self.assertEqual(cased.layout_digest(), c.layout_digest())
        self.assertEqual(cased.class_text().splitlines()[:5], [
            "heaton-voxel circuit class 2", "size 3 2 1",
            f"0 0 0 ~{STONE_CLASS}", f"1 0 0 ~{STONE_CLASS}",
            f"2 0 0 ~{STONE_CLASS}"])
        self.assertEqual(cased.class_text().splitlines()[5:],
                         HOLDING_TEXT.splitlines()[5:])

    def test_what_it_holds_moves_the_layout_digest(self):
        """Every value a block entity or an entity holds is in the layout:
        another count, another output, another turn of a frame's item, a
        glow frame, another cart, a frame hung on another side of its cell
        -- each moves the layout digest -- while a circuit holding none is
        written in format 1 and its digest moves for none of them. The one
        line written out pins this library's own text."""
        base = holding()
        swaps = {
            "count": (3, Part.hopper((0, 0, 0), into="east",
                                     items=[Stack(INGOT, 63)])),
            "output": (5, Part.comparator((2, 0, 0), toward="east",
                                          powered=True, output=2)),
            "turns": (6, Part.frame((0, 0, 1), on="north", item=Stack(INGOT),
                                    turns=4)),
            "glow": (6, Part.frame((0, 0, 1), on="north", item=Stack(INGOT),
                                   turns=3, glow=True)),
            "cart": (8, Part.cart((0, 1, 0), kind="chest",
                                  items=[Stack(INGOT, 5)])),
        }
        digests = {base.layout_digest()}
        for what, (index, part) in swaps.items():
            with self.subTest(what=what):
                parts = holding_parts()
                parts[index] = part
                digests.add(holding(parts=parts).layout_digest())
        self.assertEqual(len(digests), len(swaps) + 1)
        sides = {on: Circuit([stone((0, 0, 0)), stone((1, -1, 0)),
                              Part.frame((1, 0, 0), on=on)], name="hung")
                 for on in ("west", "down")}
        self.assertNotEqual(sides["west"].layout_digest(),
                            sides["down"].layout_digest())
        self.assertEqual(sides["west"].layout_text().splitlines()[-1],
                         "entity 1 1 0 minecraft:item_frame west {}")
        self.assertEqual(holding(name="other", ports=(), nets=())
                         .layout_digest(), base.layout_digest(),
                         "name, ports and nets are in no layout")
        self.assertEqual(lamp_line().layout_format, 1)
        self.assertTrue(lamp_line().layout_text().startswith(
            "heaton-voxel circuit layout 1\n"))

    # -- the class digest as placed -------------------------------------------

    def test_the_class_digest_as_placed(self):
        """``placed_class_digest`` is the class text of the layout as placed:
        LampSwitch on stone and on andesite, one class, share it in each of
        the eight frames, though their layouts differ, and on glass it is
        another; unplaced it is ``class_digest``; and its text is the class
        text written here over the placed cells."""
        stone_rule = LampSwitch(casing="minecraft:stone").circuit()
        andesite = LampSwitch(casing="minecraft:andesite").circuit()
        glass = LampSwitch(casing="minecraft:glass").circuit()
        self.assertEqual(stone_rule.placed_class_text(),
                         stone_rule.class_text())
        self.assertEqual(stone_rule.placed_class_digest(),
                         stone_rule.class_digest())
        for facing, mirrored in FRAMES:
            with self.subTest(facing=facing, mirrored=mirrored):
                frame = Frame((7, 64, -3), facing, mirrored=mirrored)
                a, b, g = (rule.turned(frame)
                           for rule in (stone_rule, andesite, glass))
                self.assertEqual(a.placed_class_digest(),
                                 b.placed_class_digest())
                self.assertNotEqual(a.placed_digest(), b.placed_digest())
                self.assertNotEqual(a.placed_class_digest(),
                                    g.placed_class_digest())
                self.assertEqual(a.class_digest(), stone_rule.class_digest())
                casing = {a.world_cell(cell) for cell in a.casing}
                self.assertEqual(a.placed_class_text(), layout_text(
                    a.world_cells(),
                    header=f"heaton-voxel circuit class {a.layout_format}",
                    text=lambda cell, state: ("~" + casing_class(state)
                                              if cell in casing
                                              else state_text(state))))
                self.assertEqual(a.placed_class_digest(), hashlib.sha256(
                    a.placed_class_text().encode("utf-8")).hexdigest())
                if (facing, mirrored) != ("south", False):
                    self.assertNotEqual(a.placed_class_text(),
                                        a.class_text())

    def test_a_casing_state_is_said_by_its_class_as_turned(self):
        """A stair's class follows its facing, so the class text as placed
        says the class of the turned stair, not of the rule's."""
        stair = BlockState.parse("minecraft:oak_stairs[facing=north]")
        c = Circuit([Part.block((0, 0, 0), stair, casing=True)], name="s")
        frame = Frame((0, 63, 0), "west")
        placed = c.turned(frame)
        turned = frame.state(c.blocks[(0, 0, 0)]).canonical()
        self.assertIn("~" + casing_class(turned), placed.placed_class_text())
        self.assertNotIn("~" + casing_class(c.blocks[(0, 0, 0)]),
                         placed.placed_class_text())

    def test_the_class_digest_as_placed_is_dropped_when_placed_again(self):
        """The class text as placed is memoized as the placed text is, and
        dropped with it when a placed circuit is placed again: a stair
        casing read at one frame and then placed again inside another says
        the class of the stair as the two frames composed turn it, as the
        rule placed afresh at the composed frame does."""
        stair = BlockState.parse("minecraft:oak_stairs[facing=north]")
        c = Circuit([Part.block((0, 0, 0), stair, casing=True)], name="s")
        inner = Frame((0, 63, 0), "west")
        west = c.turned(inner)
        first = west.placed_class_digest()
        first_text = west.placed_class_text()
        outer = Frame((5, 70, -2), "east", mirrored=True)
        again = west.turned(outer)
        fresh = c.turned(inner.within(outer))
        self.assertEqual(again.placed_class_text(), fresh.placed_class_text())
        self.assertEqual(again.placed_class_digest(),
                         fresh.placed_class_digest())
        self.assertNotEqual(again.placed_class_digest(), first)
        self.assertNotEqual(again.placed_class_text(), first_text)
        self.assertEqual(again.placed_digest(), fresh.placed_digest())

    def test_roles_move_no_digest_of_either_rule(self):
        """A role is in no layout, placed or class text: LampSwitch's and
        HopperRun's casing cells given their roles leave every digest as it
        was, unplaced and in each of the eight frames, while the circuits
        differ as values."""
        for rule, role in ((LampSwitch(casing="minecraft:stone"), "line"),
                           (HopperRun(casing="minecraft:smooth_stone"),
                            "course")):
            made = rule.circuit()

            def marked(casing):
                return Circuit(
                    [Part.block(part.at, part.intent["block"], casing=casing)
                     if part.casing else part for part in made.parts],
                    name=made.name, ports=list(made.ports.values()),
                    nets=made.nets, volume=dict(made.volume))

            # The bare witness marks its casing True alone, whatever roles
            # the rule itself names.
            c, roled = marked(True), marked(role)
            with self.subTest(rule=c.name):
                self.assertEqual(roled.roles,
                                 dict.fromkeys(sorted(c.casing), role))
                self.assertNotEqual(roled, c)
                for one, two in ((roled.layout_digest(), c.layout_digest()),
                                 (roled.class_digest(), c.class_digest())):
                    self.assertEqual(one, two)
                for facing, mirrored in FRAMES:
                    frame = Frame((7, 64, -3), facing, mirrored=mirrored)
                    a, b = roled.turned(frame), c.turned(frame)
                    self.assertEqual(a.placed_digest(), b.placed_digest())
                    self.assertEqual(a.placed_class_digest(),
                                     b.placed_class_digest())

    def test_a_stroke_moves_no_digest(self):
        """A stroke is intent: the pusher's layout, class and placed digests
        and texts are the same with its stroke and without, unplaced and in
        each of the eight frames, and its layout text is format 1, since
        nothing of it keeps a block entity."""
        with_stroke, without = pusher(), pusher(strokes=())
        self.assertNotEqual(with_stroke, without)
        self.assertEqual(with_stroke.layout_text(), without.layout_text())
        self.assertEqual(with_stroke.layout_format, LAYOUT_FORMAT)
        self.assertTrue(with_stroke.layout_text().startswith(
            LAYOUT_HEADER + "\n"))
        self.assertEqual(with_stroke.layout_digest(),
                         without.layout_digest())
        self.assertEqual(with_stroke.class_digest(), without.class_digest())
        for facing, mirrored in FRAMES:
            frame = Frame((7, 64, -3), facing, mirrored=mirrored)
            a, b = with_stroke.turned(frame), without.turned(frame)
            with self.subTest(facing=facing, mirrored=mirrored):
                self.assertEqual(a.placed_digest(), b.placed_digest())
                self.assertEqual(a.placed_class_digest(),
                                 b.placed_class_digest())
        self.assertEqual(bridge().layout_digest(),
                         bridge(strokes=()).layout_digest())

    def test_the_rules_layout_digests_are_the_constants_phase_2_holds(self):
        """LampSwitch's and HopperRun's layout digests are the constants
        their own tests pin, which the vendored verdicts are keyed by:
        nothing of phase 3's strokes moved them."""
        self.assertEqual(LampSwitch(casing=SWITCH_STONE).circuit()
                         .layout_digest(), SWITCH_LAYOUT_DIGEST)
        self.assertEqual(HopperRun(casing=RUN_STONE).circuit()
                         .layout_digest(), RUN_LAYOUT_DIGEST)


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

    def test_what_it_holds_is_part_of_its_value(self):
        """Two circuits alike but for what a block entity holds, or for an
        entity, are two values; one holding contents and entities copies
        as itself and pickles through its constructor, placed or not."""
        c = holding()
        self.assertEqual(c, holding())
        self.assertEqual(hash(c), hash(holding()))
        parts = holding_parts()
        parts[4] = Part.chest((1, 0, 0), front="north")
        others = [holding(parts=parts),
                  holding(parts=holding_parts()[:-1]),
                  holding(parts=holding_parts()[:-1] + [Part.cart(
                      (0, 1, 0), kind="hopper", items=[Stack(INGOT, 6)])])]
        for other in others:
            with self.subTest(other=other.occupants):
                self.assertEqual(dict(other.blocks), dict(c.blocks))
                self.assertNotEqual(other, c)
        self.assertIs(copy.copy(c), c)
        for value in (c, c.turned(Frame((5, 60, -7), "west", mirrored=True))):
            with self.subTest(value=value):
                back = pickle.loads(pickle.dumps(value))
                self.assertEqual(back, value)
                self.assertEqual(dict(back.block_entities),
                                 dict(value.block_entities))
                self.assertEqual(dict(back.occupants), dict(value.occupants))
                if value.frame is not None:
                    self.assertEqual(back.world_entities(),
                                     value.world_entities())
                self.assertEqual(back.layout_digest(), value.layout_digest())

    def test_repr_counts_only(self):
        self.assertEqual(repr(worked()), "<Circuit 'd': 2 blocks, 0 ports, "
                                         "0 nets>")
        self.assertEqual(repr(holding()), "<Circuit 'holding': 6 blocks, "
                                          "1 port, 1 net, 3 entities>")
        self.assertEqual(repr(holding().turned(Frame((5, 60, -7), "west"))),
                         "<Circuit 'holding': 6 blocks, 1 port, 1 net, "
                         "3 entities on Frame((5, 60, -7), 'west')>")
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

    def test_blocks_alone_expect_and_carry_nothing(self):
        placed = lamp_line().at(0, 63, 0)
        self.assertEqual(placed.world_expects(), {})
        self.assertEqual(placed.world_block_entities(), {})
        self.assertEqual(placed.world_entities(), {})
        self.assertEqual(placed.needs, ())
        self.assertIs(placed.destructive, False)

    def test_where_its_entities_stand_is_the_circuits_own(self):
        """A placed circuit holds its block entities and entities at their
        world cells, each call a fresh dict, and its items net at its world
        cells, an items net still; its claim takes the cells its entities
        stand or hang in, and so do its box and its bounds with their
        volume -- while the box of its cells alone, and the corner a hash
        class is taken of, stay its blocks'."""
        placed = holding().turned(self.WEST)
        self.assertEqual(placed.world_block_entities(), {
            (5, 61, -7): HELD[(0, 0, 0)], (5, 61, -6): HELD[(1, 0, 0)],
            (5, 61, -5): HELD[(2, 0, 0)]})
        self.assertEqual(placed.world_nets(), (
            Net("carry", ((5, 61, -7),), ((5, 61, -6),), kind="items"),))
        self.assertEqual(sorted(placed.world_entities()),
                         [(4, 61, -7), (5, 62, -7), (5, 62, -6)])
        found = placed.world_entities()
        found.clear()
        self.assertEqual(len(placed.world_entities()), 3)
        found = placed.world_block_entities()
        found.clear()
        self.assertEqual(len(placed.world_block_entities()), 3)
        self.assertEqual(placed.claim(), frozenset(
            list(placed.world_cells())
            + [(4, 61, -7), (5, 62, -7), (5, 62, -6)]))
        self.assertEqual(placed.box(), ((4, 60, -7), (5, 62, -5)))
        self.assertEqual(placed.box(volume=False),
                         ((5, 60, -7), (5, 61, -5)))
        self.assertEqual(placed.corner(), (5, 60, -7))
        self.assertEqual(placed.footprint(),
                         ((4, -7), (5, -7), (5, -6), (5, -5)))
        self.assertEqual(holding().bounds(), ((0, -1, 0), (2, 1, 1)))
        self.assertEqual(holding().bounds(volume=False),
                         ((0, -1, 0), (2, 0, 0)))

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

    def test_what_it_holds_in_words(self):
        """Each part holding contents and each entity part says itself
        after the rest, with what it holds; a line counts the block
        entities and entities, each count only where there are some; an
        items net says it carries items; a furnace is said by the block it
        is. This pins this library's own words."""
        c = holding()
        self.assertEqual(c.describe(), "\n".join([
            "holding: 6 blocks, 3 across by 2 up by 1 out",
            "  3 smooth_stone, 1 hopper, 1 chest, 1 comparator, 2 frames, "
            "1 cart",
            "  hopper at (0, 0, 0) into east, 64 iron_ingot in slot 0",
            "  chest at (1, 0, 0) front north, 1 iron_ingot in slot 0",
            "  comparator at (2, 0, 0) toward east, compare, powered, "
            "output 1",
            "  item frame at (0, 0, 1) on the block to its north, holding "
            "1 iron_ingot, turned 3",
            "  item frame at (1, 1, 0) on the block below it, empty",
            "  hopper minecart at (0, 1, 0), holding 5 iron_ingot in slot 0",
            "holds: 3 block entities, 3 entities",
            "ports:",
            "  in: item_in at (0, 0, 0), face west",
            "nets:",
            "  carry: items from hopper at (0, 0, 0) to chest at (1, 0, 0)",
            "volume: none",
            f"layout {c.layout_digest()[:12]}, class "
            f"{c.class_digest()[:12]}",
        ]))
        self.assertNotIn("minecraft:", c.describe())
        self.assertEqual(barred_words(c.describe()), [])
        smoking = Circuit([stone((a, -1, 0)) for a in range(3)]
                          + [Part.furnace((0, 0, 0), front="north",
                                          kind="smoker"),
                             Part.hopper((1, 0, 0), into="west"),
                             Part.lever((2, 0, 0), on="down")], name="s",
                          nets=[Net("fed", ((1, 0, 0),), ((1, 0, 0),),
                                    kind="items"),
                                Net("heat", ((2, 0, 0),), ((0, 0, 0),))])
        lines = smoking.describe().splitlines()
        self.assertEqual(lines[1:7], [
            "  3 smooth_stone, 1 lever, 1 hopper, 1 furnace",
            "  lever at (2, 0, 0) on the block below it, handle north, off",
            "  hopper at (1, 0, 0) into west, empty",
            "  smoker at (0, 0, 0) front north, empty",
            "holds: 2 block entities",
            "ports: none"])
        self.assertEqual(lines[7:10], [
            "nets:",
            "  fed: items from hopper at (1, 0, 0) to hopper at (1, 0, 0)",
            "  heat: lever at (2, 0, 0) to smoker at (0, 0, 0)"])
        hung = Circuit([stone((0, 0, 0)), Part.frame((1, 0, 0), on="west")],
                       name="h")
        self.assertIn("holds: 1 entity", hung.describe().splitlines())
        self.assertNotIn("holds:", lamp_line().describe())

    def test_what_stands_in_it_is_drawn_with_it(self):
        """The text view draws over the circuit's own block entities and
        entities, as it draws a world holding them. :func:`holding`'s
        comparator reads its chest, and the game asks whether a cat sits in
        the cell above a chest before it reads one
        (``ChestBlock.isChestBlockedAt``, ``isCatSittingOnChest``), which the
        signal model leaves unjudged wherever an entity stands within a
        block of that cell, as the frame lying on the chest does: so the
        comparator is not judged, where the same blocks with no entity
        among them are judged at rest. This pins this library's own
        text."""
        held = holding().text(0, mode="fault").splitlines()
        self.assertEqual(held[2], "0 H c C?")
        self.assertTrue(held[5].startswith(
            "3 cells read, 2 judged, 0 would change, 1 not judged."),
            held[5])
        bare = holding(parts=holding_parts()[:6]).text(
            0, mode="fault").splitlines()
        self.assertEqual(bare[2], "0 H c C")
        self.assertTrue(bare[4].startswith(
            "3 cells read, 3 judged, 0 would change, 0 not judged."),
            bare[4])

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

    def test_a_role_and_the_motion_parts_in_words(self):
        """A casing cell naming a role is counted ``(casing, line)`` where a
        bare mark is ``(casing)``; the three parts phase 3 brings are
        counted by their own words, one and many."""
        c = Circuit([Part.block((0, -1, 0), "minecraft:stone", casing="line"),
                     Part.block((1, -1, 0), "minecraft:stone", casing="line"),
                     Part.block((2, -1, 0), "minecraft:stone", casing=True),
                     Part.lamp((0, 0, 0))], name="roles")
        self.assertEqual(c.describe().splitlines()[1],
                         "  2 stone (casing, line), 1 stone (casing), 1 lamp")
        one = Circuit([Part.piston((0, 0, 0), pushing="up"),
                       Part.slime((1, 0, 0)), Part.honey((2, 0, 0))],
                      name="one")
        self.assertEqual(one.describe().splitlines()[1],
                         "  1 piston, 1 slime block, 1 honey block")
        many = Circuit([Part.piston((0, 0, 0), pushing="up"),
                        Part.piston((1, 0, 0), pushing="up", sticky=True),
                        Part.slime((0, 1, 0)), Part.slime((1, 1, 0)),
                        Part.honey((2, 0, 0)), Part.honey((3, 0, 0))],
                       name="many")
        self.assertEqual(many.describe().splitlines()[1],
                         "  2 pistons, 2 slime blocks, 2 honey blocks")

    def test_its_strokes_in_words(self):
        """Each stroke a line, and each piston declaring none a line of its
        own; a circuit with no piston says neither (these words are this
        library's own)."""
        lines = bridge().describe().splitlines()
        self.assertIn("stroke deck: the sticky piston at (0, -3, 0) pushes "
                      "up 1 block -- (0, -2, 0) -- and brings it back", lines)
        self.assertIn("stroke shove: the piston at (0, 0, 0) pushes east 1 "
                      "block -- (1, 0, 0) -- and leaves it there",
                      pusher().describe().splitlines())
        self.assertIn("the sticky piston at (0, -3, 0) declares no stroke: "
                      "what it moves is not judged",
                      bridge(strokes=()).describe().splitlines())
        self.assertNotIn("declares no stroke", bridge().describe())
        idle = pusher(strokes=[])
        parts = [Part.piston((0, 0, 0), pushing="east")]
        nothing = Circuit(parts, name="idle", volume={(1, 0, 0): "sweep"},
                          strokes=[Stroke("idle", (0, 0, 0))])
        self.assertIn("stroke idle: the piston at (0, 0, 0) pushes east "
                      "nothing", nothing.describe().splitlines())
        self.assertIn("the piston at (0, 0, 0) declares no stroke: what it "
                      "moves is not judged", idle.describe().splitlines())
        drag = Circuit([Part.piston((0, 0, 0), pushing="up", sticky=True),
                        Part.slime((0, 1, 0)), stone((1, 1, 0))],
                       name="drag", volume={(0, 2, 0): "sweep",
                                            (1, 2, 0): "sweep"},
                       strokes=[Stroke("drag", (0, 0, 0),
                                       ((1, 1, 0), (0, 1, 0)))])
        self.assertIn("stroke drag: the sticky piston at (0, 0, 0) pushes up "
                      "2 blocks -- (0, 1, 0), (1, 1, 0) -- and brings them "
                      "back", drag.describe().splitlines())
        for c in (lamp_line(), SAMPLES["frame and cart"]):
            with self.subTest(circuit=c.name):
                self.assertNotIn("stroke", c.describe())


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
        tiles = {(0, 64, 0): TagCompound({"id": TagString("minecraft:chest")})}
        stood = [TagCompound({"id": TagString("minecraft:minecart")})]
        with mock.patch.dict(sys.modules, {standing.__name__: standing}):
            found = placed.verify("the save", overlay={(0, 64, 0): "stone"},
                                  dimension="minecraft:the_nether",
                                  at_rest=True, signals=True, motion=True)
            plain = placed.verify("the save")
            placed.verify("the save", block_entities=tiles, entities=stood)
            placed.verify("the save", entities=())
            placed.verify("the save", block_entities={})
        self.assertEqual(found, ["a complaint"])
        self.assertEqual(plain, ["a complaint"])
        bare = {"overlay": None, "dimension": None, "at_rest": False,
                "signals": False, "motion": False}
        self.assertEqual(calls, [
            (placed, "the save", {"overlay": {(0, 64, 0): "stone"},
                                  "dimension": "minecraft:the_nether",
                                  "at_rest": True, "signals": True,
                                  "motion": True}),
            (placed, "the save", bare),
            (placed, "the save", {**bare, "block_entities": tiles,
                                  "entities": stood}),
            (placed, "the save", {**bare, "entities": ()}),
            (placed, "the save", {**bare, "block_entities": {}}),
        ], "block_entities= and entities= go on only where given, so a "
           "standing check that takes neither is called as it always was")

    def test_verify_takes_motion_and_judges_motion_now(self):
        """``motion=`` is a keyword of ``Circuit.verify``, False unless
        given, handed on as ``at_rest=`` and ``signals=`` are; and its
        docstring no longer says motion is not judged yet, since a piston
        is read by its stroke's pose and ``motion=True`` asks the motion
        check."""
        parameter = inspect.signature(Circuit.verify).parameters["motion"]
        self.assertIs(parameter.default, False)
        self.assertEqual(parameter.kind, inspect.Parameter.KEYWORD_ONLY)
        words = " ".join(Circuit.verify.__doc__.split())
        self.assertNotIn("motion is not judged yet", words)
        self.assertIn("motion=True", words)


def world_answers(p: Circuit) -> tuple:
    """What a placed circuit answers of the world: its cells, volume, ports
    and nets, what its block entities hold and its entities, each by its
    world cell, and the digest of its layout as placed."""
    return (p.world_cells(), p.world_volume(), p.world_ports(),
            p.world_nets(), p.world_block_entities(), p.world_entities(),
            p.placed_digest())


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
            route = c.to_schematic(5141)
            for facing, mirrored in FRAMES:
                frame = Frame((7, 64, -2), facing, mirrored=mirrored)
                with self.subTest(name=name, frame=frame):
                    own = c.turned(frame).to_schematic(5141)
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
        """A sample's unturned schematic, stamped turned and mirrored as each
        frame lays it into a box of glass, sets exactly the cells the frame
        places, air in its volume and in each cell an entity of it stands or
        hangs in -- a schematic holds those as air -- and leaves the rest of
        the box as it stood; read back, it is the sample as placed, what its
        blocks hold and its entities with it."""
        glass = BlockState("minecraft:glass")
        for name, c in SAMPLES.items():
            _, save = self.scene()
            b = Builder(save)
            for origin, (facing, mirrored) in zip(SLOTS, FRAMES):
                frame = Frame(origin, facing, mirrored=mirrored)
                p = c.turned(frame)
                cells, volume = p.world_cells(), p.world_volume()
                standing = p.world_entities()
                box = box_cells(*p.box())
                for cell in box:
                    save.set_block(*cell, glass)
                b.stamp(c.to_schematic(5141), origin,
                        rotate=90 * frame.quarters,
                        mirror="x" if mirrored else None)
                with self.subTest(name=name, frame=frame):
                    wrong = []
                    for cell in box:
                        found = save.get_block(*cell).canonical()
                        want = cells.get(cell) or (
                            AIR if cell in volume or cell in standing
                            else glass)
                        if found != want:
                            wrong.append((cell, found, want))
                    self.assertEqual(wrong, [], "the box holds the cells, "
                                     "air in the volume and where an entity "
                                     "stands, and nothing else")
                    for cell in box:
                        if cell not in cells and cell not in volume:
                            save.set_block(*cell, AIR)
                    read = Circuit.read(save, *p.box(), frame=frame)
                    self.assertEqual(read.layout_digest(), c.layout_digest())
                    self.assertEqual(read.placed_digest(), p.placed_digest())
                    self.assertEqual(read.world_cells(), cells)
                    self.assertEqual(read.world_block_entities(),
                                     p.world_block_entities())
                    self.assertEqual(read.world_entities(), standing)
                    again = Circuit.from_schematic(
                        p.to_schematic(5141), intent=False)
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

    def test_an_entity_turns_its_side_and_nothing_it_holds(self):
        """Placed by any of the eight frames, each entity stands at the
        world cell its own cell is laid at, a frame hung on the side the
        frame heads its own to -- up and down as they were -- and nothing
        else of it turned: what it holds, how far that is turned, a cart
        and what the cart holds; and each block entity holds, at its
        world cell, what it held. So the game turns a structure's entities:
        ``HangingEntity.rotate`` and ``mirror`` turn a hanging entity's
        direction alone, and ``ItemFrame`` overrides neither, so its
        ``ItemRotation`` never turns (javap, 26.3)."""
        for c, standing, held in (
                (holding(), STANDING, HELD),
                (handed_holding(), dict(handed_holding().occupants),
                 dict(handed_holding().block_entities))):
            for facing, mirrored in FRAMES:
                frame = Frame((10, 60, 10), facing, mirrored=mirrored)
                with self.subTest(circuit=c.name, frame=frame):
                    p = c.turned(frame)
                    found = p.world_entities()
                    self.assertEqual(list(found), sorted(found))
                    self.assertEqual(set(found), {p.world_cell(cell)
                                                  for cell in standing})
                    for cell, want in standing.items():
                        there = found[p.world_cell(cell)]
                        self.assertEqual(
                            there.on, None if want.on is None
                            else frame.heading(want.on))
                        self.assertEqual(
                            (there.kind, there.item, there.rotation,
                             there.items, there.enabled, there.canonical()),
                            (want.kind, want.item, want.rotation, want.items,
                             want.enabled, want.canonical()))
                    self.assertEqual(p.world_block_entities(), {
                        p.world_cell(cell): value
                        for cell, value in held.items()})
                    self.assertEqual(dict(p.occupants), standing,
                                     "the rule keeps its own terms")
        west = holding().turned(Frame((10, 60, 10), "west"))
        self.assertEqual(west.world_entities(), {
            (9, 61, 10): Occupant.item_frame(Stack(INGOT), on="east",
                                             rotation=3),
            (10, 62, 10): Occupant.minecart("hopper", [Stack(INGOT, 5)]),
            (10, 62, 11): Occupant.item_frame(on="down")})
        flipped = handed_holding().turned(Frame((0, 63, 0), mirrored=True))
        self.assertEqual({cell: there.on for cell, there
                          in flipped.world_entities().items()},
                         {(-2, 64, 0): "east", (1, 64, 0): "west",
                          (0, 64, -1): "south", (0, 65, 0): None})

    def test_the_other_hand_holds_and_hangs_as_the_frames_other_hand(self):
        """A circuit holding contents and entities mirrored, then placed,
        places what it placed with its frame's hand toggled: every block
        entity, every entity, every frame's side, the layout as placed."""
        c = handed_holding()
        other = c.mirrored()
        for facing, mirrored in FRAMES:
            frame = Frame((3, 64, 5), facing, mirrored=mirrored)
            toggled = Frame((3, 64, 5), facing, mirrored=not mirrored)
            with self.subTest(frame=frame):
                one, two = other.turned(frame), c.turned(toggled)
                self.assertEqual(one.world_entities(), two.world_entities())
                self.assertEqual(one.world_block_entities(),
                                 two.world_block_entities())
                self.assertEqual(one.placed_digest(), two.placed_digest())
        self.assertNotEqual(other.layout_digest(), c.layout_digest())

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
        """The identity of the layout text over every sample: the digest of
        its schematic -- each block entity and entity read as the game reads
        it, for the two samples that hold them -- is its layout digest
        unplaced and its placed digest in each of the eight frames. Both
        sides are this library's own texts, held to each other."""
        self.assertEqual({name for name, c in SAMPLES.items()
                          if c.layout_format == CONTENTS_FORMAT},
                         {"containers", "frame and cart"},
                         "the identity runs over block entities and entities")
        for name, c in SAMPLES.items():
            with self.subTest(name=name):
                self.assertEqual(schematic_digest(c.to_schematic(5141)),
                                 c.layout_digest())
            for facing, mirrored in FRAMES:
                p = c.turned(Frame((-9, 70, 13), facing, mirrored=mirrored))
                with self.subTest(name=name, frame=p.frame):
                    self.assertEqual(schematic_digest(p.to_schematic(5141)),
                                     p.placed_digest())
                    self.assertEqual(p.layout_digest(), c.layout_digest())
        moved = SAMPLES["lamp line"].to_schematic(5141)
        moved.set_block(4, 1, 0, "minecraft:glass")
        self.assertNotEqual(schematic_digest(moved),
                            SAMPLES["lamp line"].layout_digest(),
                            "one cell changed is another layout")

    def test_a_circuit_holding_contents_digests_as_its_schematic(self):
        """The identity of the layout text over what a circuit holds: the
        digest of its schematic, each block entity and entity read as the
        game reads it, is its layout digest unplaced and its placed digest
        in each of the eight frames -- for circuits holding block entities
        and entities, block entities alone and entities alone. Both sides
        are this library's own texts, held to each other; a cart moved a
        cell is another layout."""
        for c in (holding(), hopper_line(), stocked(), frame_and_cart()):
            with self.subTest(name=c.name):
                self.assertEqual(schematic_digest(c.to_schematic(5141)),
                                 c.layout_digest())
            for facing, mirrored in FRAMES:
                p = c.turned(Frame((-9, 70, 13), facing, mirrored=mirrored))
                with self.subTest(name=c.name, frame=p.frame):
                    self.assertEqual(schematic_digest(p.to_schematic(5141)),
                                     p.placed_digest())
                    self.assertEqual(p.layout_digest(), c.layout_digest())
        moved = frame_and_cart().to_schematic(5141)
        cart, = [tag for tag in moved.entities if "Items" in tag]
        cart["Pos"] = TagList([TagDouble(float(cart["Pos"][0])),
                               TagDouble(float(cart["Pos"][1])),
                               TagDouble(float(cart["Pos"][2]) + 1)],
                              TAG_DOUBLE)
        self.assertNotEqual(schematic_digest(moved),
                            frame_and_cart().layout_digest(),
                            "a cart a cell south is another layout")

    def test_the_two_routes_hold_and_hang_alike(self):
        """In every frame, a turned circuit's schematic and its unturned
        schematic flipped and rotated by the lower tier hold the same block
        entities byte for byte -- no turn changes what one holds -- and the
        same entities as ``Occupant.read`` reads them, each the frame's own
        world entity, at the same cell; never byte for byte, since the lower
        tier turns each entity's stored yaw and wraps it, where the game
        sets a frame's yaw from its ``Facing`` on load
        (``ItemFrame.readAdditionalSaveData``) and a cart's as it ticks
        (``OldMinecartBehavior.tick``; javap, 26.3)."""
        for c in (stocked(), handed_holding()):
            route = c.to_schematic(5141)
            stored_alike = []
            for facing, mirrored in FRAMES:
                frame = Frame((7, 64, -2), facing, mirrored=mirrored)
                with self.subTest(name=c.name, frame=frame):
                    p = c.turned(frame)
                    own = p.to_schematic(5141)
                    turned = turned_route(route, frame)
                    self.assertEqual(
                        {cell: to_snbt(tag)
                         for cell, tag in own.block_entities.items()},
                        {cell: to_snbt(tag)
                         for cell, tag in turned.block_entities.items()})
                    read = occupants_read(own)
                    self.assertEqual(read, occupants_read(turned))
                    low = p.box()[0]
                    self.assertEqual(read, {
                        (x - low[0], y - low[1], z - low[2]): occupant
                        for (x, y, z), occupant
                        in p.world_entities().items()})
                    self.assertFalse(any(found.raw for found in read.values()))

                    def stored(schematic) -> list:
                        return sorted(to_snbt(TagCompound(
                            (key, value) for key, value in tag.items()
                            if key != "UUID")) for tag in schematic.entities)

                    stored_alike.append(stored(own) == stored(turned))
            self.assertIn(False, stored_alike,
                          "the stored entities differ in some frame, so it is "
                          "the reading that holds them alike")


def stored_holdings(save, placed) -> list:
    """What ``save`` stores of the placed circuits ``placed``: each block
    entity standing at a cell one of them holds one in, as
    ``(cell, text)``, then each entity standing or hanging in a cell one
    of them puts one in, as ``(cell, text)`` -- every text the whole
    compound stored, its position and ``UUID`` with it, and a chunk whose
    entities the world does not store holding none -- each list in cell
    order."""
    dim = save.dimension()
    tiles = {cell for p in placed for cell in p.world_block_entities()}
    standing = {cell for p in placed for cell in p.world_entities()}
    found, stood = [], []
    for cx, cz in sorted({(x >> 4, z >> 4) for x, _, z in tiles}):
        for entry in dim.chunk(cx, cz).data["block_entities"]:
            cell = (int(entry["x"]), int(entry["y"]), int(entry["z"]))
            if cell in tiles:
                found.append((cell, to_snbt(entry)))
    for cx, cz in sorted({(x >> 4, z >> 4) for x, _, z in standing}):
        storage = dim.entity_chunk(cx, cz)
        for tag in [] if storage is None else storage.data["Entities"]:
            cell = Occupant.read(tag, 5141).cell
            if cell in standing:
                stood.append((cell, to_snbt(tag)))
    return sorted(found) + sorted(stood)


class FinishTests(MachineSceneCase):
    """A circuit settles what its neighbors decide over itself alone, so
    ``finish()`` has nothing of its own to change: every sample stamped in
    the eight frames comes through the aftercare as it went in, what its
    blocks and entities hold with it."""

    def test_finish_changes_no_circuit_cell(self):
        for name, c in SAMPLES.items():
            with self.subTest(name=name):
                _, save, b, placed = stamping(self, c)
                expected = sorted(itertools.chain.from_iterable(
                    p.world_cells().items() for p in placed.values()))
                before = [(cell, save.get_block(*cell))
                          for cell, _ in expected]
                holdings = stored_holdings(save, placed.values())
                self.assertEqual(len(holdings), 8 * (len(c.block_entities)
                                                     + len(c.occupants)),
                                 "each block entity and entity stored once")
                done = b.finish()
                after = [(cell, save.get_block(*cell))
                         for cell, _ in expected]
                self.assertSequencesEqual(after, before,
                                          "a cell finish() changed")
                self.assertSequencesEqual(
                    [(cell, state.canonical()) for cell, state in after],
                    expected, "every state as placed, play properties too")
                self.assertSequencesEqual(
                    stored_holdings(save, placed.values()), holdings,
                    "what a block entity or an entity holds, finish() "
                    "changed")
                self.assertEqual(done.connections.total_updated, 0)
                self.assertTrue(done.connections.complete)
                self.assertEqual(done.unsupported, [],
                                 "the game keeps every block of the sample")


#: The case of ``fixtures/contents.json`` each block entity and entity a
#: sample holds is, by sample and local cell: each of the containers' block
#: entities its kind's empty one but the hopper's, which is the one every
#: idle hopper holds once the game has ticked it; and the frame and the
#: cart, the corpus's frame of one iron ingot turned three eighths, hung on
#: the block to its south, and its hopper cart of 64 iron ingots. Written
#: out, so a sample that comes to hold another value fails by name.
SAMPLE_CASES = {
    ("containers", (0, 0, 0)): "hopper.rest",
    ("containers", (1, 0, 0)): "empty.chest",
    ("containers", (2, 0, 0)): "empty.comparator",
    ("containers", (0, 0, 1)): "empty.barrel",
    ("containers", (1, 0, 1)): "empty.furnace",
    ("containers", (2, 0, 1)): "empty.dropper",
    ("containers", (3, 0, 1)): "empty.dispenser",
    ("frame and cart", (0, 0, 0)): "frame.item",
    ("frame and cart", (1, 0, 0)): "cart.hopper_items",
}


@functools.lru_cache(maxsize=None)
def _saved_block_entity(text: str, version: int) -> tuple:
    """``(kind, None, canonical)`` of a block entity the game saved as
    ``text`` at ``version``, as ``Contents.read`` reads it there."""
    value = Contents.read(parse_snbt(text), version)
    return value.kind, None, value.canonical()


@functools.lru_cache(maxsize=None)
def _saved_entity(text: str, version: int) -> tuple:
    """``(kind, on, canonical)`` of an entity the game saved as ``text`` at
    ``version``, as ``Occupant.read`` reads it there."""
    value = Occupant.read(parse_snbt(text), version).occupant
    return value.kind, value.on, value.canonical()


def corpus_cases(fixture) -> dict:
    """``{(kind, on, canonical): case}`` over every case of ``fixture``, a
    contents fixture as ``read_contents`` reads one: each block entity case
    by the game's own save of it at every DataVersion it was asked at, read
    back there -- its ``on`` None -- and taken where every version reads
    as one value; each entity case by the game's own save of it in its test
    server, read back at that DataVersion. A save read raw, which no case
    reads, is left out; of two cases alike, the first in the fixture's
    order is named. What a case holds is read off the game's text, never
    off the value built to ask it."""
    found: dict = {}
    for name, answer in fixture.block_entities.items():
        read = {_saved_block_entity(text, version)
                for version, text in answer.game.items()}
        if len(read) == 1:
            key, = read
            if not key[2].startswith("raw "):
                found.setdefault(key, name)
    if fixture.entities is not None:
        version = fixture.entities.data_version
        for name, answer in fixture.entities.cases.items():
            key = _saved_entity(answer.game, version)
            if not key[2].startswith("raw "):
                found.setdefault(key, name)
    return found


#: How a fault of :func:`sample_contents` ends: this test's own words.
NO_CASE = "and no case of fixtures/contents.json is one"


def sample_contents(fixture) -> tuple:
    """``(cases, faults)`` over every block entity and entity the samples
    hold, against ``fixture``'s cases (:func:`corpus_cases`): ``{(sample,
    cell): case}`` for each that is a case by its kind, the side a frame
    hangs on and the canonical text of what it holds; and a fault for each
    that is none, naming its sample, its cell and what it holds -- each
    sample in its order, its block entities by cell, then its entities.
    The faults' words are this test's own around what each holds, which
    they say in this library's own texts, the value's ``describe()`` and
    its ``canonical()``."""
    known = corpus_cases(fixture)
    cases: dict = {}
    faults = []
    for name, c in SAMPLES.items():
        for cell, value in c.block_entities.items():
            key = (value.kind, None, value.canonical())
            if key in known:
                cases[(name, cell)] = known[key]
            else:
                faults.append(f"sample {name!r} holds a {value.kind} block "
                              f"entity at {cell}, {value.describe()} "
                              f"({value.canonical()}), {NO_CASE}")
        for cell, value in c.occupants.items():
            key = (value.kind, value.on, value.canonical())
            if key in known:
                cases[(name, cell)] = known[key]
            else:
                faults.append(f"sample {name!r} puts a {value.kind} at "
                              f"{cell}, {value.describe()} ({value.on or '-'} "
                              f"{value.canonical()}), {NO_CASE}")
    return cases, faults


def patched_out(fixture, case: str):
    """``fixture`` with the case ``case`` taken out of it, as if the game
    had never been asked it."""
    if case in fixture.block_entities:
        return fixture._replace(block_entities=types.MappingProxyType({
            name: answer for name, answer in fixture.block_entities.items()
            if name != case}))
    entities = fixture.entities
    if entities is None or case not in entities.cases:
        raise AssertionError(f"fixtures/contents.json holds no case {case!r}")
    return fixture._replace(entities=entities._replace(
        cases=types.MappingProxyType({
            name: answer for name, answer in entities.cases.items()
            if name != case})))


class SampleContentsTests(unittest.TestCase):
    """Every block entity and every entity a sample holds is a case the
    game was asked about: by its kind, the side a frame hangs on and the
    canonical text of what it holds, a case of ``fixtures/contents.json``,
    read off the game's own save of that case -- the empty ones as much as
    the filled, a hopper at rest among them, and each whether or not a rig
    or a rule the game's test server runs places one alike -- so what a
    sample's schematic, or a writer laying the sample, stores of each has
    the game's text to be held to, never this code's rendering alone. A
    case taken out of the fixture fails it, naming the sample, the cell and
    what is held there."""

    def test_every_sample_holds_only_what_the_game_was_asked(self):
        cases, faults = sample_contents(read_contents())
        self.assertEqual(faults, [])
        self.assertEqual(cases, SAMPLE_CASES)

    def test_a_case_patched_out_fails_by_name(self):
        """Each case a sample holds, taken out of the fixture alone, is one
        fault for each cell of a sample holding it, naming the sample and
        the cell, and every other cell still finds its case. The faults'
        words are this test's own around what each cell holds, which they
        say in this library's own texts, the value's ``describe()`` and its
        ``canonical()``, so the two faults written out pin those texts."""
        fixture = read_contents()
        for case in sorted(set(SAMPLE_CASES.values())):
            with self.subTest(case=case):
                cases, faults = sample_contents(patched_out(fixture, case))
                lost = [key for key, name in SAMPLE_CASES.items()
                        if name == case]
                self.assertEqual(cases, {key: name for key, name
                                         in SAMPLE_CASES.items()
                                         if name != case})
                self.assertEqual(len(faults), len(lost), faults)
                for (sample, cell), fault in zip(lost, faults):
                    self.assertTrue(fault.startswith(f"sample {sample!r} "),
                                    fault)
                    self.assertIn(f" at {cell}, ", fault)
                    self.assertTrue(fault.endswith(NO_CASE), fault)
        _, faults = sample_contents(patched_out(fixture, "hopper.rest"))
        self.assertEqual(faults, [
            "sample 'containers' holds a minecraft:hopper block entity at "
            "(0, 0, 0), empty, cooldown 0 ({TransferCooldown:0}), and no "
            "case of fixtures/contents.json is one"])
        _, faults = sample_contents(patched_out(fixture, "frame.item"))
        self.assertEqual(faults, [
            "sample 'frame and cart' puts a minecraft:item_frame at (0, 0, "
            "0), item frame hung on the block to its south, holding 1 "
            "iron_ingot, turned 3 (south {Item:{count:1,id:"
            "\"minecraft:iron_ingot\"},ItemRotation:3b}), and no case of "
            "fixtures/contents.json is one"])
        with self.assertRaises(AssertionError):
            patched_out(fixture, "no.such_case")

    def test_what_a_sample_stores_is_the_games_text_for_its_case(self):
        """What each sample's schematic stores of each block entity is the
        game's own text for its case at the schematic's DataVersion -- 26.4,
        and 26.3 and 26.2 too for the containers, which hold no entity --
        and of each entity, its ``UUID`` left out and its positions counted
        from its cell, the game's own text for its case; unplaced, and
        placed on a floor block. Of that text, a frame's ``Pos`` and
        ``Rotation`` are what the game computes as it loads the frame, while
        the cart's ``Pos`` and ``OnGround`` are this library's placement,
        which the game's load and save, with no tick, keep as given: for
        the cart it shows only that the game loads it as given, never where
        the game brings a cart to rest."""
        holding = [name for name, c in SAMPLES.items()
                   if c.block_entities or c.occupants]
        self.assertEqual(holding, ["containers", "frame and cart"])
        for name in holding:
            c = SAMPLES[name]
            versions = (5141,) if c.occupants else (5141, 5023, 4903)
            for value in (c, c.at(30, 63, -7)):
                there = schematic_cells(value)
                for version in versions:
                    with self.subTest(name=name, placed=value.frame,
                                      version=version):
                        s = value.to_schematic(version)
                        self.assertEqual(
                            {cell: to_snbt(tag)
                             for cell, tag in s.block_entities.items()},
                            {there(cell): vendored(SAMPLE_CASES[(name, cell)],
                                                   version)
                             for cell in c.block_entities})
                        stored = {}
                        for tag in s.entities:
                            cell = Occupant.read(tag, version).cell
                            stored[cell] = rebased(tag, cell)
                        self.assertEqual(len(s.entities), len(c.occupants))
                        self.assertEqual(stored, {
                            there(cell): vendored_entity(
                                SAMPLE_CASES[(name, cell)])
                            for cell in c.occupants})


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
        "containers": (
            "containers: 16 blocks, 4 across by 2 up by 2 out",
            "  hopper at (0, 0, 0) into east, empty",
            "  chest at (1, 0, 0) front north, empty",
            "  comparator at (2, 0, 0) toward east, compare, output 0",
            "  furnace at (1, 0, 1) front south, empty",
            "holds: 7 block entities",
            "  in: item_in at (0, 0, 0), face up",
            "  carry: items from hopper at (0, 0, 0) to chest at (1, 0, 0)"),
        "frame and cart": (
            "frame and cart: 5 blocks, 2 across by 2 up by 2 out",
            "  4 stone (casing), 1 stone, 1 frame, 1 cart",
            "  item frame at (0, 0, 0) on the block to its south, holding 1 "
            "iron_ingot, turned 3",
            "  hopper minecart at (1, 0, 0), holding 64 iron_ingot in slot 0",
            "holds: 2 entities", "ports: none", "nets: none"),
    }

    def test_each_sample_says_itself(self):
        """A few of each sample's lines, written out: this library's own
        words."""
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
        stone_cased = ("dust shapes", "frame and cart")
        for name in stone_cased:
            self.assertEqual(
                SAMPLES[name].describe().splitlines().count(line), 1, name)
        for name in SAMPLES:
            if name not in stone_cased:
                self.assertNotIn("natural ground", SAMPLES[name].describe(),
                                 name)

    def test_the_lamp_lines_text_is_the_glyph_views_golden_text(self):
        line = SAMPLES["lamp line"]
        for mode in MACHINE_MODES:
            with self.subTest(mode=mode):
                self.assertEqual(line.text(0, mode=mode),
                                 GOLDEN[(mode, "unplaced")])
                self.assertEqual(line.turned(WEST).text(0, mode=mode),
                                 GOLDEN[(mode, "west")])
        self.assertEqual(line.text(-1).splitlines()[2], "0 ##########")

    def test_no_circuit_text_says_what_only_a_verdict_may(self):
        """Beside the scan every machine module is held to, a rule of the
        circuit values' own: no string of the modules that make, lay and
        draw them -- a message, a repr, a legend, a docstring -- says
        works, working, verified, valid, correct or passes."""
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

    def test_a_sample_that_holds_is_written_with_what_it_holds(self):
        """The containers and the frame and cart, each written as a
        ``.schem`` and as a structure ``.nbt``, read back with what their
        blocks hold and the entities standing in them: the ``.schem`` as
        the sample, its intent with it, and the structure as its cells
        alone, its layout the sample's."""
        directory = self.folder()
        schem = os.path.join(directory, "held.schem")
        nbt = os.path.join(directory, "held.nbt")
        for name in ("containers", "frame and cart"):
            with self.subTest(name=name):
                code, out, err = self.run_example(["--sample", name, "--schem",
                                                   schem, "--nbt", nbt])
                self.assertEqual((code, err), (0, ""))
                self.assertEqual(out.splitlines()[-2:], [
                    f"wrote {name!r} to {schem} as a .schem, its intent "
                    f"with it",
                    f"wrote {name!r} to {nbt} as a structure .nbt, its cells "
                    f"alone"])
                c = SAMPLES[name]
                back = Circuit.from_schematic(Schematic.load(schem))
                self.assertEqual(intent(back), intent(c))
                self.assertEqual(held(back), held(c))
                self.assertEqual(back, c)
                cells = Circuit.from_schematic(Schematic.load(nbt))
                self.assertEqual(
                    (len(cells.block_entities), len(cells.occupants)),
                    (len(c.block_entities), len(c.occupants)))
                self.assertEqual(cells.layout_digest(), c.layout_digest())

    def test_a_file_that_cannot_be_written_is_said_and_exits_1(self):
        path = os.path.join(self.folder(), "no such folder", "line.schem")
        code, out, err = self.run_example(["--schem", path])
        self.assertEqual(code, 1)
        self.assertTrue(err.startswith(
            f"error: 'lamp line' could not be written to {path}: "), err)
        self.assertFalse(os.path.exists(path))


#: A circuit holding group 1's two parts, made here from parts and no rule:
#: an inverted daylight detector on stone, dust beside it, an observer
#: watching the dust, and the lamp behind the observer.
SENSOR_DETECTOR = (0, 0, 0)
SENSOR_OBSERVER = (2, 0, 0)


def sensors(*, detectors=(SENSOR_DETECTOR,)) -> Circuit:
    """:data:`SENSOR_DETECTOR`'s detector (or one at each of
    ``detectors``), the dust east of it on stone, the observer east of the
    dust watching it, and a lamp east of the observer, on its back."""
    made = [Part.detector(cell, inverted=True) for cell in detectors]
    made += [stone((0, -1, 0), casing=True), stone((1, -1, 0), casing=True),
             Part.dust((1, 0, 0)),
             Part.observer(SENSOR_OBSERVER, watching="west"),
             Part.lamp((3, 0, 0))]
    return Circuit(made, name="sensors")


class SensorTests(MachineSceneCase):
    """Group 1's two parts in a circuit: what it needs of where it stands
    -- the sky over each daylight detector, local and in the world, which
    no other part needs -- and the two through a ``.schem`` and through a
    world, read back in every frame as themselves, the observer watching
    the side its frame turned its own to and the detector with its block
    entity."""

    def setUp(self):
        self.directory = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)

    def test_a_detector_needs_the_sky_and_nothing_else_needs_anything(self):
        c = sensors()
        self.assertEqual(c.needs, (("sky", SENSOR_DETECTOR),))
        two = sensors(detectors=((0, 0, 1), SENSOR_DETECTOR))
        self.assertEqual(two.needs, (("sky", SENSOR_DETECTOR),
                                     ("sky", (0, 0, 1))), "in cell order")
        for name, sample in SAMPLES.items():
            self.assertEqual(sample.needs, (), name)
        for origin, (facing, mirrored) in zip(SLOTS, FRAMES):
            frame = Frame(origin, facing, mirrored=mirrored)
            with self.subTest(frame=frame):
                placed = two.turned(frame)
                self.assertEqual(placed.needs, two.needs,
                                 "needs are local, placed or not")
                self.assertEqual(
                    placed.world_needs(),
                    tuple(("sky", cell) for cell in
                          sorted(placed.world_cell(local)
                                 for _, local in two.needs)))
                for _, cell in placed.world_needs():
                    self.assertEqual(placed.world_cells()[cell].name,
                                     "minecraft:daylight_detector")
        with self.assertRaises(NBTError) as caught:
            c.world_needs()
        self.assertIn("circuit 'sensors' is not placed yet",
                      str(caught.exception))
        self.assertEqual(lamp_line().at(0, 63, 0).world_needs(), ())

    def test_the_two_are_said_and_counted_by_kind(self):
        c = sensors()
        said = c.describe().splitlines()
        self.assertIn("  observer at (2, 0, 0) watching west", said)
        self.assertIn("  daylight detector at (0, 0, 0), inverted, power 0",
                      said)
        self.assertIn("1 observer, 1 daylight detector", said[1])
        self.assertEqual(c.layout_format, CONTENTS_FORMAT,
                         "a detector keeps a block entity")
        self.assertEqual(dict(c.block_entities),
                         {SENSOR_DETECTOR:
                          Contents.empty("minecraft:daylight_detector")})
        with self.assertRaises(NBTError) as caught:
            Circuit([Part.observer((0, 0, 0), watching="up")], name="kept",
                    volume={(0, 0, 0): "access"})
        self.assertIn("and puts an observer there", str(caught.exception))

    def test_a_schem_gives_the_two_back_in_every_frame(self):
        c = sensors()
        for version in (3, 2):
            with self.subTest(version=version):
                path = os.path.join(self.directory, "sensors.schem")
                c.to_schematic(5141).save(path, version=version)
                back = Circuit.from_schematic(Schematic.load(path))
                self.assertEqual(back, c)
                self.assertEqual(held(back), held(c))
                self.assertEqual(back.needs, c.needs)
        for origin, (facing, mirrored) in zip(SLOTS, FRAMES):
            frame = Frame(origin, facing, mirrored=mirrored)
            with self.subTest(frame=frame):
                placed = c.turned(frame)
                path = os.path.join(self.directory, "placed.schem")
                placed.to_schematic(5141).save(path)
                back = Circuit.from_schematic(
                    Schematic.load(path)).at(*frame.origin)
                for answer in ("world_cells", "world_block_entities",
                               "world_needs"):
                    self.assertEqual(getattr(back, answer)(),
                                     getattr(placed, answer)(), answer)
                self.assertEqual(back.layout_digest(), placed.placed_digest())
                watching = [part.intent["watching"] for part in back.parts
                            if part.kind == "observer"]
                self.assertEqual(watching, [frame.heading("west")])

    def test_the_two_read_back_off_a_world_in_every_frame(self):
        c = sensors()
        _, save, placed = stamped(self, c)
        for frame, p in placed.items():
            with self.subTest(frame=frame):
                read = Circuit.read(save, *p.box(), frame=frame)
                self.assertEqual(dict(read.unplaced().blocks), dict(c.blocks))
                self.assertEqual(held(read.unplaced()), held(c))
                self.assertIn(Part.observer(SENSOR_OBSERVER,
                                            watching="west"),
                              read.unplaced().parts)
                self.assertIn(Part.detector(SENSOR_DETECTOR, inverted=True),
                              read.unplaced().parts)
                self.assertEqual(read.layout_digest(), c.layout_digest())
                self.assertEqual(read.placed_digest(), p.placed_digest())
                self.assertEqual(read.world_block_entities(),
                                 p.world_block_entities())
                self.assertEqual(read.world_needs(), p.world_needs())

    def test_the_dust_an_observer_watches_is_laid_at_its_settled_state(self):
        """The circuit hands the signal model its dust at the sides and
        power the wire rule settles it to, so the model given its cells,
        nothing forced, finds the watched dust at rest: nothing for the
        observer to fire on, no load behind it unjudged, and only the
        detector, whose power is the world's, named."""
        from heaton_voxel.craft import redstone
        from heaton_voxel.craft._plan import PlanView

        c = sensors()
        watched = (1, 0, 0)
        self.assertEqual(c.wire_cells, (watched,))
        view = PlanView.of(dict(c.blocks), block_entities={
            cell: value.tag() for cell, value in c.block_entities.items()})
        again = redstone.wire_sides(view, watched)
        self.assertEqual({side: again.properties[side] for side in SIDES},
                         {side: c.blocks[watched].properties[side]
                          for side in SIDES})
        self.assertEqual(redstone.settle_wires(view, [watched]),
                         {watched: int(c.blocks[watched].properties["power"])})
        cells = sorted(c.blocks)
        settled = redstone.settle(view, cells)
        self.assertEqual(settled.changed, ())
        self.assertEqual([found.cell for found in settled.unjudged],
                         [SENSOR_DETECTOR])
        rest = redstone.rest_states(view, cells)
        self.assertEqual(rest[watched], c.blocks[watched])
        self.assertEqual(rest[(3, 0, 0)], c.blocks[(3, 0, 0)])

    def test_the_mirror_moves_watching_as_it_moves_pushing(self):
        c = sensors()
        mirrored = c.mirrored()
        observers = [part for part in mirrored.parts
                     if part.kind == "observer"]
        self.assertEqual(observers, [Part.observer((-2, 0, 0),
                                                   watching="east")])
        self.assertEqual(mirrored.needs, (("sky", (0, 0, 0)),))
        self.assertEqual(mirrored.mirrored(), c)


#: A circuit holding group 2's part, made here from parts and no rule: an
#: iron trapdoor flush with the top of its cell over a ladder, its open
#: panel against the side the ladder hangs on; an oak one at the bottom of
#: its cell against east; and a waxed copper one against south, each over
#: a block of smooth stone.
HATCH_IRON = (0, -1, 0)
HATCH_LADDER = (0, -2, 0)
HATCH_TRAPDOORS = {HATCH_IRON: ("minecraft:iron_trapdoor", "north", True),
                   (1, -1, 0): ("minecraft:oak_trapdoor", "east", False),
                   (2, -1, 0): ("minecraft:waxed_copper_trapdoor", "south",
                                True)}


def hatches() -> Circuit:
    """:data:`HATCH_TRAPDOORS`' three trapdoors, a ladder under the iron
    one hanging on smooth stone to its north, and smooth stone under the
    other two."""
    made = [stone((0, -2, -1)),
            Part.block(HATCH_LADDER, "minecraft:ladder[facing=south]"),
            stone((1, -2, 0)), stone((2, -2, 0))]
    made += [Part.trapdoor(cell, block, against=against, top=top)
             for cell, (block, against, top) in HATCH_TRAPDOORS.items()]
    return Circuit(made, name="hatches")


def trapdoors_of(c: Circuit) -> dict:
    """``{local cell: (block, against, top)}`` of every trapdoor part of
    ``c``."""
    return {part.at: (part.intent["block"], part.intent["against"],
                      part.intent["top"])
            for part in c.parts if part.kind == "trapdoor"}


class TrapdoorTests(MachineSceneCase):
    """Group 2's part in a circuit: placed by each of the eight frames
    exactly as the schematic route turns its state, its open panel still
    against the side the ladder under it hangs on; through a ``.schem`` and
    through a world, read back in every frame as itself, standing against
    the side its frame turned its own to; mirrored as a piston's pushing
    is; said and counted by kind; and a copper trapdoor that weathers,
    standing in a world, never read back as one. Nothing here holds the
    part to the game: ``HatchEntrance``'s family does that once it is
    vendored."""

    def setUp(self):
        self.directory = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)

    def test_eight_frames_agree_with_the_schematic_route(self):
        """Each frame places every trapdoor at the state the schematic
        route (``Schematic.flipped`` and ``rotated``, the lower tier's own
        turn of a state) puts there, and the part read back from that state
        stands against the side the frame's heading turns its own to, at
        the same half; the iron one's facing is still the ladder's under
        it, so its open panel still stands against the ladder's wall. Left
        unturned, ``against`` names another state in every frame that
        turns, so the check is one that can fail."""
        c = hatches()
        route = c.to_schematic(5141)
        turned_any = 0
        for facing, mirrored in FRAMES:
            frame = Frame((7, 64, -2), facing, mirrored=mirrored)
            with self.subTest(frame=frame):
                placed = c.turned(frame)
                own = placed.to_schematic(5141)
                turned = turned_route(route, frame)
                self.assertEqual((own.size, own.offset),
                                 (turned.size, turned.offset))
                self.assertSequencesEqual(cells_of(own).items(),
                                          cells_of(turned).items())
                cells = placed.world_cells()
                for local, (block, against, top) in HATCH_TRAPDOORS.items():
                    cell = placed.world_cell(local)
                    state = cells[cell]
                    self.assertEqual(state.name, block)
                    back = _inferred(cell, state)
                    self.assertEqual(
                        back, Part.trapdoor(cell, block,
                                            against=frame.heading(against),
                                            top=top))
                    stayed = Part.trapdoor(cell, block, against=against,
                                           top=top)
                    if frame.heading(against) != against:
                        turned_any += 1
                        self.assertNotEqual(stayed.cells[cell], state)
                ladder = cells[placed.world_cell(HATCH_LADDER)]
                iron = cells[placed.world_cell(HATCH_IRON)]
                self.assertEqual(iron.properties["facing"],
                                 ladder.properties["facing"])
        self.assertGreater(turned_any, 0)

    def test_a_schem_gives_them_back_in_every_frame(self):
        c = hatches()
        for version in (3, 2):
            with self.subTest(version=version):
                path = os.path.join(self.directory, "hatches.schem")
                c.to_schematic(5141).save(path, version=version)
                back = Circuit.from_schematic(Schematic.load(path))
                self.assertEqual(back, c)
                self.assertEqual(trapdoors_of(back), HATCH_TRAPDOORS)
                self.assertEqual(back.layout_digest(), c.layout_digest())
        for origin, (facing, mirrored) in zip(SLOTS, FRAMES):
            frame = Frame(origin, facing, mirrored=mirrored)
            with self.subTest(frame=frame):
                placed = c.turned(frame)
                path = os.path.join(self.directory, "placed.schem")
                placed.to_schematic(5141).save(path)
                back = Circuit.from_schematic(
                    Schematic.load(path)).at(*frame.origin)
                self.assertEqual(back.world_cells(), placed.world_cells())
                self.assertEqual(back.layout_digest(), placed.placed_digest())
                self.assertEqual(
                    sorted((against, top) for _, against, top
                           in trapdoors_of(back).values()),
                    sorted((frame.heading(against), top)
                           for _, against, top in HATCH_TRAPDOORS.values()))

    def test_they_read_back_off_a_world_in_every_frame(self):
        c = hatches()
        _, save, placed = stamped(self, c)
        for frame, p in placed.items():
            with self.subTest(frame=frame):
                read = Circuit.read(save, *p.box(), frame=frame)
                self.assertEqual(dict(read.unplaced().blocks), dict(c.blocks))
                self.assertEqual(trapdoors_of(read.unplaced()),
                                 HATCH_TRAPDOORS)
                self.assertEqual(read.layout_digest(), c.layout_digest())
                self.assertEqual(read.placed_digest(), p.placed_digest())

    def test_a_weathering_copper_trapdoor_is_never_read_as_one(self):
        """A copper trapdoor that weathers, standing where the waxed one
        was, is read back as found -- its own class is turned away before
        the part is looked up through its chain -- and the circuit read is
        not the one laid."""
        c = hatches()
        _, save, placed = stamped(self, c)
        frame, p = next(iter(placed.items()))
        cell = p.world_cell((2, -1, 0))
        laid = save.get_block(*cell).canonical()
        self.assertEqual(laid.name, "minecraft:waxed_copper_trapdoor")
        weathering = BlockState("minecraft:copper_trapdoor",
                                dict(laid.properties)).canonical()
        save.set_block(*cell, weathering)
        read = Circuit.read(save, *p.box(), frame=frame).unplaced()
        kinds = {part.at: part.kind for part in read.parts}
        self.assertEqual(kinds[(2, -1, 0)], "found")
        self.assertEqual(read.blocks[(2, -1, 0)].name,
                         "minecraft:copper_trapdoor")
        self.assertEqual(set(trapdoors_of(read)),
                         set(HATCH_TRAPDOORS) - {(2, -1, 0)})
        self.assertNotEqual(read.layout_digest(), c.layout_digest())
        with self.assertRaises(NBTError) as caught:
            Part.trapdoor((2, -1, 0), "minecraft:copper_trapdoor",
                          against="south")
        self.assertIn("WeatheringCopperTrapDoorBlock", str(caught.exception))
        self.assertIn("minecraft:waxed_copper_trapdoor",
                      str(caught.exception))

    def test_the_mirror_moves_against_as_it_moves_pushing(self):
        c = hatches()
        mirrored = c.mirrored()
        self.assertEqual(trapdoors_of(mirrored), {
            (0, -1, 0): ("minecraft:iron_trapdoor", "north", True),
            (-1, -1, 0): ("minecraft:oak_trapdoor", "west", False),
            (-2, -1, 0): ("minecraft:waxed_copper_trapdoor", "south", True)})
        self.assertEqual(mirrored.mirrored(), c)
        piston = Circuit([Part.piston((1, 0, 0), pushing="east")],
                         name="one").mirrored()
        self.assertEqual([part.intent["pushing"] for part in piston.parts],
                         ["west"], "against moves as pushing does")

    def test_they_are_said_and_counted_by_kind(self):
        c = hatches()
        said = c.describe().splitlines()
        self.assertIn("  3 smooth_stone, 1 ladder, 3 trapdoors", said)
        self.assertIn("  iron_trapdoor at (0, -1, 0) against north, top half",
                      said)
        self.assertIn("  oak_trapdoor at (1, -1, 0) against east, bottom half",
                      said)
        self.assertEqual(c.layout_format, 1, "a trapdoor keeps no block "
                         "entity")
        self.assertIn("0 1 1 minecraft:iron_trapdoor[facing=south,half=top,"
                      "open=false,powered=false,waterlogged=false]\n",
                      c.layout_text())
        with self.assertRaises(NBTError) as caught:
            Circuit([Part.trapdoor((0, 0, 0), "minecraft:iron_trapdoor",
                                   against="north")],
                    name="kept", volume={(0, 0, 0): "access"})
        self.assertIn("and puts a trapdoor there", str(caught.exception))


# --------------------------------------------------------------------------
# Group 3: still water, growth and tiles
# --------------------------------------------------------------------------

WATER_STATE = BlockState("minecraft:water", {"level": "0"})
WATER_CELL = (0, 0, 0)


def pond() -> Circuit:
    """One still source boxed in smooth stone below and on its four sides,
    and a repeater on a stone beyond its east wall, so the circuit turns
    with its frame."""
    made = [Part.water(WATER_CELL), stone((0, -1, 0)), stone((-1, 0, 0)),
            stone((1, 0, 0)), stone((0, 0, -1)), stone((0, 0, 1)),
            stone((2, -1, 0)), Part.repeater((2, 0, 0), toward="east")]
    return Circuit(made, name="pond")


class WaterTests(MachineSceneCase):
    """Group 3's part in a circuit: one still source, placed by each of the
    eight frames as the schematic route places it -- water has no side to
    turn, so the same source in every frame -- given back by a ``.schem``
    and by a world in every frame as ``Part.water``, said and counted by
    kind, and a source no rule writes elsewhere: a flow read back is kept
    as found, never made a source."""

    def setUp(self):
        self.directory = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)

    def test_eight_frames_agree_with_the_schematic_route(self):
        c = pond()
        route = c.to_schematic(5141)
        for facing, mirrored in FRAMES:
            frame = Frame((7, 64, -2), facing, mirrored=mirrored)
            with self.subTest(frame=frame):
                placed = c.turned(frame)
                own = placed.to_schematic(5141)
                turned = turned_route(route, frame)
                self.assertEqual((own.size, own.offset),
                                 (turned.size, turned.offset))
                self.assertSequencesEqual(cells_of(own).items(),
                                          cells_of(turned).items())
                cell = placed.world_cell(WATER_CELL)
                self.assertEqual(placed.world_cells()[cell], WATER_STATE)
                self.assertEqual(_inferred(cell, placed.world_cells()[cell]),
                                 Part.water(cell))

    def test_a_schem_gives_it_back_in_every_frame(self):
        c = pond()
        for version in (3, 2):
            with self.subTest(version=version):
                path = os.path.join(self.directory, "pond.schem")
                c.to_schematic(5141).save(path, version=version)
                back = Circuit.from_schematic(Schematic.load(path))
                self.assertEqual(back, c)
                self.assertIn(Part.water(WATER_CELL), back.parts)
                self.assertEqual(back.layout_digest(), c.layout_digest())
        for origin, (facing, mirrored) in zip(SLOTS, FRAMES):
            frame = Frame(origin, facing, mirrored=mirrored)
            with self.subTest(frame=frame):
                placed = c.turned(frame)
                path = os.path.join(self.directory, "placed.schem")
                placed.to_schematic(5141).save(path)
                back = Circuit.from_schematic(
                    Schematic.load(path)).at(*frame.origin)
                self.assertEqual(back.world_cells(), placed.world_cells())
                self.assertEqual(back.layout_digest(), placed.placed_digest())
                self.assertEqual(sum(part.kind == "water"
                                     for part in back.parts), 1)

    def test_it_reads_back_off_a_world_in_every_frame(self):
        c = pond()
        _, save, placed = stamped(self, c)
        for frame, p in placed.items():
            with self.subTest(frame=frame):
                read = Circuit.read(save, *p.box(), frame=frame)
                self.assertEqual(dict(read.unplaced().blocks), dict(c.blocks))
                self.assertIn(Part.water(WATER_CELL), read.unplaced().parts)
                self.assertEqual(read.placed_digest(), p.placed_digest())

    def test_a_flow_is_kept_as_found_and_mirrored_water_is_water(self):
        for level in range(1, 16):
            state = BlockState("minecraft:water", {"level": str(level)})
            found = _inferred(WATER_CELL, state)
            self.assertEqual(found.kind, "found", level)
        self.assertEqual(_inferred(WATER_CELL, "minecraft:water"),
                         Part.water(WATER_CELL))
        mirrored = pond().mirrored()
        self.assertIn(Part.water(WATER_CELL), mirrored.parts)
        self.assertEqual(mirrored.mirrored(), pond())

    def test_it_is_said_and_counted_by_kind(self):
        c = pond()
        said = c.describe().splitlines()
        self.assertIn("  6 smooth_stone, 1 repeater, 1 water source", said)
        self.assertIn("  water source at (0, 0, 0)", said)
        self.assertEqual(c.layout_format, 1, "water keeps no block entity")
        self.assertIn("1 1 1 minecraft:water[level=0]\n", c.layout_text())
        with self.assertRaises(NBTError) as caught:
            Circuit([Part.water((0, 0, 0))], name="kept",
                    volume={(0, 0, 0): "access"})
        self.assertIn("and puts a water source there", str(caught.exception))


# A row of units at across k: a hopper into east holding five of an item,
# a smooth stone course under it, a cross of dust on it and a cell kept
# clear before it, in which sugar cane may grow; a smooth stone head west
# of the row; and a tail of a chest and a still source east of the last
# unit.
ROW_UNIT = ((0, -1, 0), (0, 0, 0), (0, 0, 1), (0, 1, 0))
ROW_ITEMS = ("minecraft:gold_ingot", "minecraft:iron_ingot")
INGOT = "minecraft:iron_ingot"
CANE = "minecraft:sugar_cane"


def row(n: int, *, gap: int = 1, items=None, under="minecraft:smooth_stone",
        held=None, count=None, tiles=True, step=None) -> Circuit:
    """``n`` units ``gap`` apart across, as above. ``items`` gives each
    unit's hopper its item (every one an iron ingot by default) and
    ``held`` the tiles' class (gold and iron ingots); ``count`` and
    ``step`` the tiles' own where they are not the row's."""
    items = items or [INGOT] * n
    parts = [Part.block((-1, 0, 0), "minecraft:smooth_stone")]
    volume, grows = {}, {}
    for k in range(n):
        x = k * gap
        parts += [Part.block((x, -1, 0), under),
                  Part.hopper((x, 0, 0), into="east",
                              items=[Stack(items[k], 5)]),
                  Part.dust((x, 1, 0))]
        volume[(x, 0, 1)] = "clear"
        grows[(x, 0, 1)] = (CANE,)
    end = (n - 1) * gap + 1
    parts += [Part.chest((end, 0, 0), front="south"),
              Part.water((end, 0, 1))]
    made = None
    if tiles:
        made = Tiles(n if count is None else count,
                     (gap, 0, 0) if step is None else step, ROW_UNIT,
                     ((end, 0, 0), (end, 0, 1)),
                     ROW_ITEMS if held is None else held)
    return Circuit(parts, name=f"row {n}", volume=volume, grows=grows,
                   tiles=made)


#: The tiling text of :func:`row` (1), written out from the circuit
#: module's words: every cell less the low corner of the head, the unit
#: and the tail less (count - 1) steps, here (-1, -1, 0); the dust as it
#: was given, a cross; each ingot said as the class's stack size.
ROW_TILING = (
    "heaton-voxel circuit tiling 1\n"
    "step 1 0 0\n"
    "head\n"
    "0 1 0 part block minecraft:smooth_stone\n"
    "unit\n"
    "1 0 0 part block minecraft:smooth_stone\n"
    "1 1 0 part hopper minecraft:hopper[enabled=true,facing=east] "
    "minecraft:hopper {Items:[{Slot:0b,count:5,id:\"~64\"}],"
    "TransferCooldown:0}\n"
    "1 1 1 grows minecraft:sugar_cane\n"
    "1 1 1 volume clear\n"
    "1 2 0 part dust minecraft:redstone_wire[east=side,north=side,power=0,"
    "south=side,west=side]\n"
    "tail\n"
    "2 1 0 part chest minecraft:chest[facing=south,type=single,"
    "waterlogged=false] minecraft:chest {}\n"
    "2 1 1 part water minecraft:water[level=0]\n")


#: The tiling text of :func:`row` (1) mirrored: the row runs west, so its
#: tail is lowest in x and the low corner is the tail's, (-1, -1, 0).
MIRRORED_ROW_TILING = (
    "heaton-voxel circuit tiling 1\n"
    "step -1 0 0\n"
    "head\n"
    "2 1 0 part block minecraft:smooth_stone\n"
    "unit\n"
    "1 0 0 part block minecraft:smooth_stone\n"
    "1 1 0 part hopper minecraft:hopper[enabled=true,facing=west] "
    "minecraft:hopper {Items:[{Slot:0b,count:5,id:\"~64\"}],"
    "TransferCooldown:0}\n"
    "1 1 1 grows minecraft:sugar_cane\n"
    "1 1 1 volume clear\n"
    "1 2 0 part dust minecraft:redstone_wire[east=side,north=side,power=0,"
    "south=side,west=side]\n"
    "tail\n"
    "0 1 0 part chest minecraft:chest[facing=south,type=single,"
    "waterlogged=false] minecraft:chest {}\n"
    "0 1 1 part water minecraft:water[level=0]\n")


def row_holding(n: int, item: str, *, at) -> Circuit:
    """:func:`row` (``n``) with a chest at ``at`` holding seven of
    ``item``: west of the head where ``at`` is (-1, 0, 1), or the tail's
    own chest where ``at`` is the tail's."""
    bare = row(n, tiles=False)
    parts = [part for part in bare.parts if part.at != at]
    parts.append(Part.chest(at, front="south", items=[Stack(item, 7)]))
    return Circuit(parts, name=f"row {n}", volume=bare.volume,
                   grows=bare.grows, tiles=row(n).tiles)


class GrowthTests(unittest.TestCase):
    """What may stand in a cell besides what the rule lays, by block id:
    intent that no digest reads, held to the circuit's own cells, turned
    and moved with it, carried by a join and a tiling, said in words."""

    def test_it_is_kept_sorted_and_read_by_no_digest(self):
        bare = row(2, tiles=False)
        grows = {(1, 0, 1): (CANE, CANE), (0, 0, 1): (CANE,),
                 (0, 0, 0): ("minecraft:stone", "minecraft:dirt")}
        c = Circuit(bare.parts, name=bare.name, volume=bare.volume,
                    grows=grows)
        self.assertEqual(dict(c.grows), {
            (0, 0, 0): ("minecraft:dirt", "minecraft:stone"),
            (0, 0, 1): (CANE,), (1, 0, 1): (CANE,)})
        self.assertEqual(list(c.grows), sorted(c.grows))
        with self.assertRaises(TypeError):
            c.grows[(0, 0, 1)] = ()
        plain = Circuit(bare.parts, name=bare.name, volume=bare.volume)
        self.assertEqual(dict(plain.grows), {})
        for digest in ("layout_digest", "class_digest", "placed_digest"):
            self.assertEqual(getattr(c, digest)(), getattr(plain, digest)())
        self.assertNotEqual(c, plain, "growth is intent, and a value")
        self.assertEqual(pickle.loads(pickle.dumps(c)), c)
        self.assertEqual(pickle.loads(pickle.dumps(c)).grows, c.grows)

    def test_it_is_turned_and_moved_with_the_circuit(self):
        c = row(2, tiles=False)
        for facing, mirrored in FRAMES:
            frame = Frame((7, 64, -2), facing, mirrored=mirrored)
            placed = c.turned(frame)
            self.assertEqual(placed.world_grows(), {
                placed.world_cell(cell): grown
                for cell, grown in c.grows.items()})
            self.assertEqual(list(placed.world_grows()),
                             sorted(placed.world_grows()))
        self.assertEqual(dict(c.moved(3, 1, -2).grows),
                         {(3, 1, -1): (CANE,), (4, 1, -1): (CANE,)})
        self.assertEqual(dict(c.mirrored().grows),
                         {(0, 0, 1): (CANE,), (-1, 0, 1): (CANE,)})
        with self.assertRaises(NBTError) as caught:
            c.world_grows()
        self.assertIn("is not placed yet", str(caught.exception))

    def test_a_join_and_a_tiling_carry_it(self):
        c = row(1, tiles=False)
        tiled = c.tiled(2, (0, 0, 3))
        self.assertEqual(dict(tiled.grows),
                         {(0, 0, 1): (CANE,), (0, 0, 4): (CANE,)})
        other = Circuit([stone((5, 0, 0))], name="other",
                        volume={(5, 1, 0): "clear"},
                        grows={(5, 1, 0): ("minecraft:dandelion",),
                               (5, 0, 0): ("minecraft:dirt",)})
        joined = c.joined(other)
        self.assertEqual(dict(joined.grows), {
            (0, 0, 1): (CANE,), (5, 0, 0): ("minecraft:dirt",),
            (5, 1, 0): ("minecraft:dandelion",)})
        again = c.joined(Circuit([stone((7, 0, 0))], name="cane",
                                 volume={(0, 0, 1): "clear"},
                                 grows={(0, 0, 1): ("minecraft:bamboo",)}))
        self.assertEqual(again.grows[(0, 0, 1)], ("minecraft:bamboo", CANE))

    def test_it_is_said_in_words(self):
        said = row(2, tiles=False).describe().splitlines()
        at = said.index("grows:")
        self.assertEqual(said[at + 1],
                         "  sugar_cane at (0, 0, 1) and (1, 0, 1)")
        self.assertNotIn("grows:", row(2, tiles=False).relabeled()
                         .describe().replace("grows:", "", 1).splitlines())
        self.assertFalse(any(line.startswith("grows")
                             for line in pond().describe().splitlines()),
                         "a circuit where nothing grows says nothing")

    def test_what_it_refuses(self):
        bare = row(1, tiles=False)

        def made(grows):
            return Circuit(bare.parts, name="g", volume=bare.volume,
                           grows=grows)

        rows = (
            ({(9, 9, 9): (CANE,)},
             "circuit 'g' names (9, 9, 9) among the cells a block grows "
             "into, and it is neither a cell it puts a block in nor one it "
             "keeps clear"),
            ({(0, 0, 1): ()},
             "circuit 'g' names (0, 0, 1) among the cells a block grows "
             "into, and names no block"),
            ({(0, 0, 1): ("minecraft:sugar_cane[age=3]",)},
             "a growth is a block by its id, whatever its properties"),
            ({(0, 0, 1): ("minecraft:cave_air",)},
             "nothing grows as air: a cell left empty is volume"),
            ({(0, 0, 1): ("minecraft:chest",)},
             "circuit 'g' names minecraft:chest among the blocks that grow "
             "at (0, 0, 1), which keeps a block entity, and no growth "
             "brings one"),
            ({(0, 0, 1): ("minecraft:lava",)},
             "circuit 'g' names minecraft:lava among the blocks that grow "
             "at (0, 0, 1): lava grows nowhere"),
            ({(0, 0, 1): ("minecraft:structure_void",)},
             "a structure void is a paste's mark for a cell it leaves "
             "alone"),
            ({(0, 0, 1, 2): (CANE,)}, "three whole numbers"),
        )
        for grows, words in rows:
            with self.subTest(grows=grows):
                with self.assertRaises(NBTError) as caught:
                    made(grows)
                self.assertIn(words, str(caught.exception))
        for block in ("minecraft:sugar_canes", "sugar_cane"):
            with self.subTest(block=block):
                with self.assertRaises(IllegalBlock):
                    made({(0, 0, 1): (block,)})
        for grows in ({(0, 0, 1): CANE}, {(0, 0, 1): (7,)}):
            with self.subTest(grows=grows):
                with self.assertRaises(TypeError):
                    made(grows)
        with self.assertRaises(NBTError) as caught:
            made([((0, 0, 1), (CANE,))])
        self.assertIn("is a mapping of local cells", str(caught.exception))


def _plus_x(cell, dx: int) -> tuple:
    """``cell`` moved ``dx`` along x where it is east of the head, as a
    row's tail is; the head's own cells stay."""
    return cell if cell[0] < 0 else (cell[0] + dx, cell[1], cell[2])


class TilesTests(unittest.TestCase):
    """A circuit made of copies of one unit: every copy held to copy 0 as
    it is made, and a tiling text that is one at every count, moved or
    not, and another for another unit, step or item outside the class --
    while no layout text moves."""

    def test_the_text_is_written_out(self):
        c = row(1)
        self.assertEqual(c.tiling_text(), ROW_TILING)
        self.assertEqual(c.tiling_digest(), hashlib.sha256(
            ROW_TILING.encode("utf-8")).hexdigest())
        self.assertEqual(c.tiles, Tiles(1, (1, 0, 0), tuple(sorted(ROW_UNIT)),
                                        ((1, 0, 0), (1, 0, 1)), ROW_ITEMS))

    def test_the_text_is_one_at_counts_1_2_and_3(self):
        made = [row(n) for n in (1, 2, 3)]
        self.assertEqual({c.tiling_text() for c in made}, {ROW_TILING})
        self.assertEqual(len({c.layout_digest() for c in made}), 3)
        # Its tail moves with the count, and its dust settles to the row's
        # ends: what the text says is neither.
        self.assertNotEqual(made[2].blocks[(0, 1, 0)],
                            made[0].blocks[(0, 1, 0)])
        for facing, mirrored in FRAMES:
            frame = Frame((7, 64, -2), facing, mirrored=mirrored)
            with self.subTest(frame=frame):
                placed = {c.turned(frame).placed_tiling_digest()
                          for c in made}
                self.assertEqual(len(placed), 1)
                if frame.quarters or frame.mirrored:
                    self.assertNotIn(made[0].tiling_digest(), placed)
                else:
                    self.assertEqual(placed, {made[0].tiling_digest()})
        self.assertEqual(made[2].moved(4, -1, 2).tiling_digest(),
                         made[2].tiling_digest())
        self.assertEqual(made[1].at(3, 60, 3).tiling_text(), ROW_TILING)

    def test_it_differs_with_a_unit_cell_an_item_or_the_step(self):
        base = row(2).tiling_digest()
        self.assertNotEqual(row(2, under="minecraft:glass").tiling_digest(),
                            base, "one unit cell")
        self.assertNotEqual(row(2, items=["minecraft:stone"] * 2)
                            .tiling_digest(), base,
                            "an item outside the class")
        self.assertNotEqual(row(2, gap=2).tiling_digest(), base, "the step")
        self.assertEqual(row(2, items=["minecraft:gold_ingot"] * 2)
                         .tiling_digest(), base, "an item of the class")
        self.assertEqual(row(2, items=[INGOT, "minecraft:gold_ingot"])
                         .tiling_digest(), base,
                         "units holding two items of the class are one unit")
        self.assertNotEqual(row(2, held=()).tiling_digest(), base,
                            "no class: an ingot is said as itself")

    def test_only_the_unit_says_a_stack_as_its_class(self):
        for at in ((-1, 0, 1), (2, 0, 0)):
            with self.subTest(at=at):
                iron = row_holding(2, INGOT, at=at)
                gold = row_holding(2, "minecraft:gold_ingot", at=at)
                self.assertNotEqual(iron.tiling_digest(),
                                    gold.tiling_digest(),
                                    "a head or a tail holding another item "
                                    "of the class is another tiling")
                self.assertIn('{Items:[{Slot:0b,count:7,'
                              'id:"minecraft:iron_ingot"}]}',
                              iron.tiling_text())
                self.assertEqual(
                    {row_holding(n, INGOT, at=_plus_x(at, n - 2))
                     .tiling_digest() for n in (2, 3)},
                    {iron.tiling_digest()})

    def test_a_tail_lowest_counts_the_corner_from_the_tail(self):
        made = [row(n).mirrored() for n in (1, 2, 3)]
        self.assertEqual({c.tiling_text() for c in made},
                         {MIRRORED_ROW_TILING})

    def test_a_frame_in_the_unit_is_placed_on_its_turned_side(self):
        def framed(n):
            parts = []
            for k in range(n):
                parts += [stone((k, 0, 0)),
                          Part.frame((k, 0, 1), on="north",
                                     item=Stack(INGOT))]
            return Circuit(parts, name=f"frames {n}", tiles=Tiles(
                n, (1, 0, 0), ((0, 0, 0), (0, 0, 1)), (), ROW_ITEMS))

        made = [framed(n) for n in (1, 2, 3)]
        self.assertEqual(len({c.tiling_digest() for c in made}), 1)
        for facing, mirrored in FRAMES:
            frame = Frame((7, 64, -2), facing, mirrored=mirrored)
            with self.subTest(frame=frame):
                placed = [c.turned(frame) for c in made]
                self.assertEqual(
                    len({c.placed_tiling_digest() for c in placed}), 1)
                side = placed[2].world_entities()[
                    placed[2].world_cell((0, 0, 1))].on
                lines = [line for line in
                         placed[2].placed_tiling_text().splitlines()
                         if " entity " in line]
                self.assertEqual(len(lines), 1)
                self.assertEqual(lines[0].split()[6], side)
                self.assertIn('id:"~64"', lines[0])

    def test_units_that_differ_are_refused_naming_the_cell(self):
        with self.assertRaises(NBTError) as caught:
            row(2, items=[INGOT, "minecraft:stone"])
        self.assertEqual(str(caught.exception), (
            "copy 1 of the unit of circuit 'row 2' differs from copy 0 at "
            "(1, 0, 0): copy 0 holds part hopper "
            "minecraft:hopper[enabled=true,facing=east] minecraft:hopper "
            "{Items:[{Slot:0b,count:5,id:\"~64\"}],TransferCooldown:0} at "
            "(0, 0, 0), and copy 1 holds part hopper "
            "minecraft:hopper[enabled=true,facing=east] minecraft:hopper "
            "{Items:[{Slot:0b,count:5,id:\"minecraft:stone\"}],"
            "TransferCooldown:0}"))
        with self.assertRaises(NBTError) as caught:
            row(2, items=[INGOT, "minecraft:ender_pearl"],
                held=ROW_ITEMS + ("minecraft:ender_pearl",))
        self.assertIn('id:"~16"', str(caught.exception),
                      "a class holds one stack size")
        with self.assertRaises(NBTError) as caught:
            row(2, count=3)
        self.assertIn("copy 2 of the unit of circuit 'row 2' stands at "
                      "(2, 0, 0), which is the tail's", str(caught.exception))
        bare = row(3, tiles=False)
        less = [part for part in bare.parts if part.at != (2, 1, 0)]
        with self.assertRaises(NBTError) as caught:
            Circuit(less, name="less", volume=bare.volume, grows=bare.grows,
                    tiles=row(3).tiles)
        self.assertIn("differs from copy 0 at (2, 1, 0)",
                      str(caught.exception))
        self.assertIn("and copy 2 holds nothing", str(caught.exception))

    def test_what_else_it_refuses(self):
        bare = row(2, tiles=False)
        tail = ((2, 0, 0), (2, 0, 1))

        def made(tiles):
            return Circuit(bare.parts, name="t", volume=bare.volume,
                           grows=bare.grows, tiles=tiles)

        rows = (
            (Tiles(0, (1, 0, 0), ROW_UNIT, tail),
             "tiles a whole number of units, 1 or more, not 0"),
            (Tiles(True, (1, 0, 0), ROW_UNIT, tail),
             "tiles a whole number of units"),
            (Tiles(2, (0, 0, 0), ROW_UNIT, tail),
             "(0, 0, 0) moves none"),
            (Tiles(2, (1, 0), ROW_UNIT, tail), "three whole numbers"),
            (Tiles(2, (1, 0, 0), (), tail), "tiles a unit of no cells"),
            (Tiles(1, (1, 0, 0), ROW_UNIT + ((9, 9, 9),), tail),
             "names (9, 9, 9) in the unit of its tiles, and it holds "
             "nothing of the circuit's"),
            (Tiles(2, (1, 0, 0), ROW_UNIT, tail + ((8, 8, 8),)),
             "names (8, 8, 8) in the tail of its tiles"),
            (Tiles(2, (1, 0, 0), ROW_UNIT + ((0, 0, 0),), tail),
             "name (0, 0, 0) twice"),
            (Tiles(1, (1, 0, 0), ROW_UNIT, tail + ((0, 0, 0),)),
             "names (0, 0, 0) in both the unit and the tail"),
            (Tiles(2, (1, 0, 0), ROW_UNIT + ((1, 0, 0),), tail),
             "copy 1 of the unit of circuit 't' stands at (1, 0, 0), which "
             "is copy 0's"),
            (Tiles(3, (1, 0, 0), ROW_UNIT, tail),
             "copy 2 of the unit of circuit 't' stands at (2, 0, 0), which "
             "is the tail's"),
        )
        for tiles, words in rows:
            with self.subTest(tiles=tiles):
                with self.assertRaises(NBTError) as caught:
                    made(tiles)
                self.assertIn(words, str(caught.exception))
        with self.assertRaises(TypeError):
            made((2, (1, 0, 0), ROW_UNIT))
        with self.assertRaises(TypeError):
            made(Tiles(2, (1, 0, 0), ROW_UNIT, tail, INGOT))
        with self.assertRaises(IllegalItem):
            made(Tiles(2, (1, 0, 0), ROW_UNIT, tail, ("minecraft:ingot",)))
        # A count past what the circuit holds is refused at the first copy
        # that holds nothing, not after counting every copy.
        with self.assertRaises(NBTError) as caught:
            Circuit([stone((0, 0, 0))], name="one",
                    tiles=Tiles(10 ** 9, (1, 0, 0), ((0, 0, 0),)))
        self.assertIn("copy 1 of the unit of circuit 'one' differs from "
                      "copy 0 at (1, 0, 0)", str(caught.exception))
        self.assertIn("and copy 1 holds nothing", str(caught.exception))

    def test_it_is_kept_by_at_turned_and_mirrored(self):
        c = row(3)
        frame = Frame((5, 60, -7), "west", mirrored=True)
        self.assertEqual(c.at(1, 2, 3).tiles, c.tiles)
        self.assertEqual(c.turned(frame).tiles, c.tiles)
        self.assertEqual(c.turned(frame).tiling_digest(), c.tiling_digest())
        m = c.mirrored()
        self.assertEqual(m.tiles, Tiles(
            3, (-1, 0, 0), ((0, -1, 0), (0, 0, 0), (0, 0, 1), (0, 1, 0)),
            ((-3, 0, 0), (-3, 0, 1)), ROW_ITEMS))
        self.assertEqual({row(n).mirrored().tiling_digest()
                          for n in (1, 2, 3)}, {m.tiling_digest()})
        self.assertEqual(m.mirrored(), c)
        # The other hand placed by a frame is this hand placed by the frame
        # with its hand toggled.
        for facing, mirrored in FRAMES:
            toggled = Frame((7, 64, -2), facing, mirrored=not mirrored)
            frame = Frame((7, 64, -2), facing, mirrored=mirrored)
            with self.subTest(frame=frame):
                self.assertEqual(m.turned(frame).placed_tiling_text(),
                                 c.turned(toggled).placed_tiling_text())
        self.assertEqual(c.moved(0, 0, 5).tiles.unit,
                         ((0, -1, 5), (0, 0, 5), (0, 0, 6), (0, 1, 5)))
        self.assertEqual(c.relabeled().tiles, c.tiles)
        self.assertEqual(pickle.loads(pickle.dumps(c.turned(frame))),
                         c.turned(frame))

    def test_a_join_and_a_tiling_drop_it(self):
        c = row(2)
        joined = c.joined(Circuit([stone((9, 0, 0))], name="x"))
        self.assertIsNone(joined.tiles)
        self.assertIsNone(joined.tiling_digest())
        tiled = c.tiled(2, (0, 0, 4))
        self.assertIsNone(tiled.tiles)
        self.assertIsNone(tiled.tiling_text())
        self.assertIsNone(tiled.placed_tiling_digest())

    def test_no_layout_text_moves(self):
        for n in (1, 2, 3):
            with self.subTest(n=n):
                c, bare = row(n), row(n, tiles=False)
                self.assertEqual(c.layout_text(), bare.layout_text())
                self.assertEqual(c.class_text(), bare.class_text())
                self.assertIsNone(bare.tiles)
                self.assertIsNone(bare.tiling_digest())
                self.assertIsNone(bare.at(0, 0, 0).placed_tiling_digest())
                self.assertNotEqual(c, bare, "tiles are intent, and a value")

    def test_it_is_said_in_words(self):
        said = row(3).describe().splitlines()
        self.assertIn("tiles: 3 units of 4 cells, step (1, 0, 0), a tail "
                      "of 2 cells; gold_ingot and iron_ingot said as one "
                      "class", said)
        self.assertTrue(said[-1].endswith(
            f", tiling {row(3).tiling_digest()[:12]}"))
        self.assertFalse(any("tiling" in line or line.startswith("tiles")
                             for line in row(3, tiles=False).describe()
                             .splitlines()))



# --------------------------------------------------------------------------
# Flights, and a port nobody walks to
# --------------------------------------------------------------------------

#: What the level flyer's flight from rest carries: its eight engine
#: blocks, two halves of two slime blocks, a sticky piston and an observer.
FLYER_CARRIES = ((1, 1, 0), (1, 1, 1), (2, 1, 0), (2, 1, 1), (3, 1, 0),
                 (3, 1, 1), (4, 1, 0), (4, 1, 1))


def flyer_flights(d: int = 2) -> list:
    """The level flyer's two flights at distance ``d``, as group 4's design
    writes them: ``out`` from rest along +across, the trailing half's
    piston pushing and dropping, then the lead half's reaching back and
    pulling; ``back`` after it, the other way."""
    return [Flight("out", "launch",
                   (((2, 1, 1), "extend"), ((2, 1, 1), "drop"),
                    ((4, 1, 0), "extend"), ((4, 1, 0), "retract")),
                   (1, 0, 0), d, carries=FLYER_CARRIES),
            Flight("back", "recall",
                   (((d + 3, 1, 0), "extend"), ((d + 3, 1, 0), "drop"),
                    ((d + 1, 1, 1), "extend"), ((d + 1, 1, 1), "retract")),
                   (-1, 0, 0), d, after="out")]


def flyer(d: int = 2, *, sticky: str = "slime", **changes) -> Circuit:
    """A level flying machine laid out as group 4's design lays one, made
    here from parts and no rule: obsidian at each end, a lever hung on
    each -- the near one stood at, the far one not walked to, as a test
    of the port -- the engine's eight blocks and ``d`` slices of
    corridor kept for ``flight``."""
    block = getattr(Part, sticky)
    parts = [Part.block((0, 1, 0), "minecraft:obsidian"),
             Part.lever((0, 1, 1), on="north"),
             block((1, 1, 0)), block((2, 1, 0)),
             Part.observer((1, 1, 1), watching="west"),
             Part.piston((2, 1, 1), pushing="east", sticky=True),
             Part.piston((3, 1, 0), pushing="west", sticky=True),
             Part.observer((4, 1, 0), watching="east"),
             block((3, 1, 1)), block((4, 1, 1)),
             Part.block((d + 5, 1, 1), "minecraft:obsidian"),
             Part.lever((d + 5, 1, 0), on="south")]
    arguments = dict(
        name="flyer",
        ports=[Port("launch", (0, 1, 1), "south", HAND, stand=(0, -1, 2)),
               Port("recall", (d + 5, 1, 0), "north", HAND, walked=False)],
        volume={(x, 1, z): "flight" for x in range(5, d + 5)
                for z in (0, 1)},
        flights=flyer_flights(d))
    arguments.update(changes)
    return Circuit(parts, **arguments)


def upright(d: int = 2) -> Circuit:
    """The upright flyer of group 4's design, resting low, at distance
    ``d``: its flights step up and down, which no frame turns."""
    parts = [Part.block((0, 0, 0), "minecraft:obsidian"),
             Part.lever((1, 0, 0), on="west"),
             Part.slime((0, 1, 0)), Part.slime((0, 2, 0)),
             Part.observer((1, 1, 0), watching="down"),
             Part.piston((1, 2, 0), pushing="up", sticky=True),
             Part.piston((0, 3, 0), pushing="down", sticky=True),
             Part.observer((0, 4, 0), watching="up"),
             Part.slime((1, 3, 0)), Part.slime((1, 4, 0)),
             Part.block((1, d + 5, 0), "minecraft:obsidian"),
             Part.lamp((0, d + 5, 0)),
             Part.block((1, d + 6, 0), "minecraft:obsidian"),
             Part.lever((0, d + 6, 0), on="east")]
    carries = ((0, 1, 0), (0, 2, 0), (1, 1, 0), (1, 2, 0), (0, 3, 0),
               (0, 4, 0), (1, 3, 0), (1, 4, 0))
    return Circuit(
        parts, name="upright",
        ports=[Port("launch", (1, 0, 0), "south", HAND, stand=(1, -1, 1)),
               Port("recall", (0, d + 6, 0), "north", HAND, walked=False)],
        volume={(a, y, 0): "flight" for y in range(5, d + 5)
                for a in (0, 1)},
        flights=[Flight("out", "launch",
                        (((1, 2, 0), "extend"), ((1, 2, 0), "drop"),
                         ((0, 4, 0), "extend"), ((0, 4, 0), "retract")),
                        (0, 1, 0), d, carries=carries),
                 Flight("back", "recall",
                        (((0, d + 3, 0), "extend"), ((0, d + 3, 0), "drop"),
                         ((1, d + 1, 0), "extend"),
                         ((1, d + 1, 0), "retract")),
                        (0, -1, 0), d, after="out")])


def pose_of(cells: dict, name: str) -> Circuit:
    """``cells`` as a circuit of their own, each the part its state is:
    a pose, which the schematic route can turn as it turns any circuit."""
    return Circuit([_inferred(cell, state) for cell, state in cells.items()],
                   name=name)


#: The sha256 of each sample's ``.schem`` as ``Schematic.save`` writes
#: it, taken of the uncompressed NBT inside the gzip -- whose header and
#: deflate stream move with the Python version and platform -- unplaced,
#: then placed at (20, 70, -4) by each of the eight frames, at DataVersion
#: 5141, and of each shipped rule's on stone: the payloads the tree at
#: ``9e12c8a`` wrote at 5023, then the newest, before flights and
#: unwalked ports, with that DataVersion 26.4's 5141, the one int of each
#: file that differs -- set back to 5023, every payload written here
#: hashes to the pin read off ``9e12c8a`` (checked 2026-12-10). A circuit
#: declaring neither writes the payload it wrote then.
SCHEMATIC_BYTES = {
    "lamp line": "a8e0caea534e86c50eb4d8102898aa57"
                 "29921404214fbb748906345dff862511",
    "dust shapes": "2a91009745e30eab2f6df0dafd9591dd"
                   "89b11f1fede439ec5b640ac175ba1fb2",
    "garden corner": "896c014aed0997fc916d20214196ff1e"
                     "a58e7f0928d3ca2546c3ca91fa09cd57",
    "torch inverter": "1ea88eca2df53e6b90a332adaac2e98f"
                      "0ab9830be15f2a67e6245a0560bf3781",
    "repeater chain": "6f94473ffba0979e061fb6fe62f03fb5"
                      "ffe6374feef71492dc68ae2120fdd2d3",
    "switch and lamp": "6fe9f8b5f2b395409225372a64c1ead5"
                       "5081b5b0bb3dca5a4fedd169ee7aaf2d",
    "containers": "0345211644173b2dd8a002a496c5c604"
                  "2db569204675beaccce56fdddd68eed1",
    "frame and cart": "3b52fc9040d15a7f85f98a1e05b4cf00"
                      "56b0450788375f956e70aeefb6d9caec",
    "LampSwitch": "0c918f6398821da9ceeaff24948b3736"
                  "14f69e5ec824ccd45697ccca01677834",
    "HopperRun": "4bbe1c5ed481c4378f5523f56e5858a9"
                 "8791cdd0f45af483ab9381dab49ea119",
    "RetractableBridge": "6d902da6246f94459daaee116a57de81"
                         "573fc19e3f932b04c20828530e1d2372",
    "PistonDoor": "4df65df3efc2a3186e340758523fe3d3"
                  "06b4f13a67d0d32be31882abe645a68a",
}


class FlightTests(unittest.TestCase):
    """A flight: what a flying machine declares of its engine, held to the
    circuit's own cells as it is made, the geometry of its poses turned by
    the eight frames as the schematic route turns the cells, carried
    through every composition that keeps a machine whole and refused by
    the two that would not, through a schematic file, and part of the
    value and of whether the circuit is destructive, but of no digest. The
    refusals' words are this library's own."""

    def refused(self, error, call, words=None, *fragments):
        with self.assertRaises(error) as caught:
            call()
        if words is not None:
            self.assertEqual(str(caught.exception), words)
        for fragment in fragments:
            self.assertIn(fragment, str(caught.exception))
        return caught.exception

    def made(self, flights=None, *, ports=None, volume=None):
        """The flyer's parts with ``flights``, ``ports`` or ``volume``
        changed."""
        base = flyer()
        return Circuit(list(base.parts), name="flyer",
                       ports=(list(base.ports.values()) if ports is None
                              else ports),
                       volume=dict(base.volume) if volume is None else volume,
                       flights=flyer_flights() if flights is None
                       else flights)

    # -- as it is made -------------------------------------------------------

    def test_a_flight_is_held_to_the_circuit_as_it_is_made(self):
        c = flyer()
        out, back = flyer_flights()
        self.assertEqual(Flight._fields, ("name", "port", "cycle", "step",
                                          "cycles", "carries", "after",
                                          "spends"),
                         "group 11's spends, appended last")
        self.assertEqual(c.flights, (out, back), "the order given, which is "
                         "the order the chain runs")
        self.assertEqual(c.flight("back"), back)
        self.assertIn("Flight", circuit_module.__all__)
        given = Flight("out", "launch", [[[2, 1, 1], "extend"],
                                         [[2, 1, 1], "drop"]], [1, 0, 0], 2,
                       carries=list(reversed(FLYER_CARRIES)))
        (whole,) = self.made([given]).flights
        self.assertEqual(whole, Flight(
            "out", "launch", (((2, 1, 1), "extend"), ((2, 1, 1), "drop")),
            (1, 0, 0), 2, FLYER_CARRIES, None))
        self.assertIsInstance(whole.cycle[0][0], tuple)
        self.assertEqual(flyer(flights=()).flights, ())
        self.assertEqual(upright().flight("out").step, (0, 1, 0))

    def test_every_refusal_of_a_flight_in_its_words(self):
        out, back = flyer_flights()
        glow = Port("glow", (4, 1, 0), "north", "power_out")
        cases = [
            ([("out",)], TypeError,
             "the flights of circuit 'flyer' are Flight values, "
             "Flight(name, port, cycle, step, cycles, carries=, after=), "
             "and ('out',) is not one"),
            ([out._replace(name="")], NBTError,
             "a flight of circuit 'flyer' is named by a non-empty string "
             "with no newline in it, not ''"),
            ([out._replace(name="rest")], NBTError,
             "circuit 'flyer' names a flight 'rest', one of 'rest', "
             "'moving' and 'neither': those name the engine's other poses, "
             "and no flight takes one"),
            ([out._replace(name="moving")], NBTError,
             "circuit 'flyer' names a flight 'moving', one of 'rest', "
             "'moving' and 'neither': those name the engine's other poses, "
             "and no flight takes one"),
            ([out, back._replace(name="neither")], NBTError,
             "circuit 'flyer' names a flight 'neither', one of 'rest', "
             "'moving' and 'neither': those name the engine's other poses, "
             "and no flight takes one"),
            ([out, out], NBTError,
             "circuit 'flyer' names flight 'out' twice"),
            ([out._replace(port="nope")], NBTError,
             "circuit 'flyer' starts flight 'out' from port 'nope', which "
             "it does not have"),
            ([out._replace(step=(2, 0, 0))], NBTError,
             "circuit 'flyer' gives flight 'out' the step (2, 0, 0), which "
             "is no unit step: one block along one axis, such as "
             "(1, 0, 0)"),
            ([out._replace(step=(1, 1, 0))], NBTError,
             "circuit 'flyer' gives flight 'out' the step (1, 1, 0), which "
             "is no unit step: one block along one axis, such as "
             "(1, 0, 0)"),
            ([out._replace(cycles=0)], NBTError,
             "circuit 'flyer' flies flight 'out' a whole number of cycles, "
             "1 or more, not 0"),
            ([out._replace(cycles=True)], NBTError,
             "circuit 'flyer' flies flight 'out' a whole number of cycles, "
             "1 or more, not True"),
            ([out._replace(cycle=None)], TypeError,
             "the travels of the cycle of flight 'out' are given as a list "
             "or another iterable, not None"),
            ([out._replace(cycle=())], NBTError,
             "circuit 'flyer' gives flight 'out' no travel: its cycle is "
             "the travels its pistons make, in order"),
            ([out._replace(cycle=((2, 1, 1),))], NBTError,
             "a travel of flight 'out' is a pair, (piston cell, one of "
             "extend, drop, retract), not (2, 1, 1)"),
            ([out._replace(cycle=(((2, 1, 1), "push"),))], NBTError,
             "circuit 'flyer' gives flight 'out' the travel 'push' at "
             "(2, 1, 1), which is none of extend, drop and retract"),
            ([back, out], NBTError,
             "circuit 'flyer' starts flight 'back' after 'out', which is no "
             "flight declared before it"),
            ([out, back._replace(after="back")], NBTError,
             "circuit 'flyer' starts flight 'back' after 'back', which is "
             "no flight declared before it"),
            ([out, back._replace(carries=((1, 1, 0),))], NBTError,
             "circuit 'flyer' gives flight 'back' carries and starts it "
             "after 'out': it carries what 'out' carried, from where that "
             "flight ends"),
            ([out._replace(carries=())], NBTError,
             "circuit 'flyer' gives flight 'out' nothing to carry: name the "
             "cells of the blocks it carries, carries=(...)"),
            ([out._replace(carries=(1, 1, 0))], NBTError,
             "the carries of flight 'out' are a tuple of cells, and "
             "(1, 1, 0) is one cell: pass ((1, 1, 0),)"),
            ([out._replace(carries=((5, 1, 0),))], NBTError,
             "circuit 'flyer' has flight 'out' carry (5, 1, 0), which is no "
             "block of the circuit: a flight carries the machine's own "
             "blocks"),
            ([out._replace(carries=((1, 1, 0), (1, 1, 0)))], NBTError,
             "circuit 'flyer' has flight 'out' carry (1, 1, 0) twice"),
            ([out._replace(cycles=3)], NBTError,
             "circuit 'flyer' flies flight 'out' into (7, 1, 0), 3 cycles "
             "along, which holds minecraft:lever[face=wall,facing=north,"
             "powered=false] of the circuit and is none of what it "
             "carries"),
            ([out._replace(cycle=(((4, 1, 0), "extend"),))], NBTError,
             "circuit 'flyer' names (4, 1, 0) in travel 1 of flight 'out', "
             "where no piston it carries stands at the flight's start: a "
             "cycle names each piston where its travel finds it"),
            ([out._replace(cycle=(((2, 1, 1), "extend"),
                                  ((5, 1, 1), "extend")))], NBTError,
             "circuit 'flyer' names (5, 1, 1) in travel 2 of flight 'out', "
             "where no piston it carries stands at the flight's start or a "
             "step on from it: a cycle names each piston where its travel "
             "finds it"),
            ([out._replace(cycle=(((2, 1, 1), "drop"),))], NBTError,
             "travel 1 of flight 'out' of circuit 'flyer' is a drop of the "
             "piston at (2, 1, 1), and no extend of it comes before: a drop "
             "or a retract follows an extend of the same piston"),
            ([out._replace(cycle=(((2, 1, 1), "extend"), ((2, 1, 1), "drop"),
                                  ((2, 1, 1), "retract")))], NBTError,
             "travel 3 of flight 'out' of circuit 'flyer' is a retract of "
             "the piston at (2, 1, 1), and no extend of it comes before: a "
             "drop or a retract follows an extend of the same piston"),
            ([out._replace(cycle=(((2, 1, 1), "extend"),
                                  ((3, 1, 1), "retract")))], NBTError,
             "travel 2 of flight 'out' of circuit 'flyer' is a retract of "
             "the piston at (3, 1, 1), and no extend of it comes before: a "
             "drop or a retract follows an extend of the same piston"),
            ([out._replace(cycle=(((2, 1, 1), "extend"),
                                  ((2, 1, 1), "extend")))], NBTError,
             "travel 2 of flight 'out' of circuit 'flyer' extends the "
             "piston at (2, 1, 1) again, before a drop or a retract of it: "
             "a piston out cannot go out"),
            ([out._replace(cycle=(((2, 1, 1), "extend"),))], NBTError,
             "flight 'out' of circuit 'flyer' ends its cycle with the "
             "piston at (2, 1, 1) still out: a cycle that repeats brings "
             "back every piston it extends, by a drop or a retract"),
        ]
        for flights, error, words in cases:
            with self.subTest(words=words):
                self.refused(error, lambda: self.made(flights), words)
        self.refused(NBTError, lambda: self.made(
            [out._replace(port="glow")],
            ports=list(flyer().ports.values()) + [glow]),
            "circuit 'flyer' starts flight 'out' from port 'glow', a "
            "power_out port: a flight is started by hand")
        clear = dict(flyer().volume)
        clear[(6, 1, 1)] = "clear"
        self.refused(NBTError, lambda: self.made([out], volume=clear),
                     "circuit 'flyer' flies flight 'out' into (6, 1, 1), 2 "
                     "cycles along, which it keeps clear for clear: make it "
                     "'flight' in the volume")
        del clear[(6, 1, 1)]
        self.refused(NBTError, lambda: self.made([out], volume=clear),
                     "circuit 'flyer' flies flight 'out' into (6, 1, 1), 2 "
                     "cycles along, which it neither carries nor keeps "
                     "clear: add it to the volume as 'flight'")

    def test_nothing_here_asks_whether_the_game_would_fly_it(self):
        """Geometry alone: a flight whose cycle the game would never run
        -- one travel, its lead piston never moving -- is taken, and a
        flyer in honey is the same flights as one in slime."""
        out = flyer_flights()[0]
        lone = self.made([out._replace(cycle=(((2, 1, 1), "extend"),
                                              ((2, 1, 1), "retract")))])
        self.assertEqual(len(lone.flight("out").cycle), 2)
        self.assertEqual(flyer(sticky="honey").flights, flyer().flights)

    # -- its poses -----------------------------------------------------------

    def test_the_poses(self):
        """``flight_pose(name, 0)`` of a flight from rest is the blocks as
        laid; at its last cycle the eight carried blocks stand two cells on,
        each in its state, and nothing stands in the two rest columns they
        left; ``back`` starts where ``out`` ends and ends at rest."""
        c = flyer()
        rest = dict(c.blocks)
        self.assertEqual(c.flight_pose("out", 0), rest)
        far = c.flight_pose("out", 2)
        self.assertEqual(list(far), sorted(far))
        slime = BlockState("minecraft:slime_block")
        want = {cell: state for cell, state in rest.items()
                if cell not in FLYER_CARRIES}
        want.update({
            (3, 1, 0): slime, (4, 1, 0): slime,
            (3, 1, 1): BlockState.parse(
                "minecraft:observer[facing=west,powered=false]"),
            (4, 1, 1): BlockState.parse(
                "minecraft:sticky_piston[extended=false,facing=east]"),
            (5, 1, 0): BlockState.parse(
                "minecraft:sticky_piston[extended=false,facing=west]"),
            (6, 1, 0): BlockState.parse(
                "minecraft:observer[facing=east,powered=false]"),
            (5, 1, 1): slime, (6, 1, 1): slime})
        self.assertEqual(far, want)
        for cell in ((1, 1, 0), (1, 1, 1), (2, 1, 0), (2, 1, 1)):
            self.assertNotIn(cell, far)
        one = c.flight_pose("out", 1)
        self.assertEqual(one[(5, 1, 1)], slime)
        self.assertNotIn((1, 1, 0), one)
        self.assertEqual(c.flight_pose("back", 0), far)
        self.assertEqual(c.flight_pose("back", 1), one)
        self.assertEqual(c.flight_pose("back", 2), rest)
        self.assertNotEqual(c.flight_pose("out", 1), rest)
        self.assertEqual(c.pose(), rest, "a pose of no stroke is still the "
                         "blocks as laid")
        top = upright().flight_pose("out", 2)
        self.assertEqual(top[(0, 6, 0)], BlockState.parse(
            "minecraft:observer[facing=up,powered=false]"))
        self.assertNotIn((0, 1, 0), top)

    def test_a_pose_is_of_a_flight_it_has_and_a_cycle_it_flies(self):
        c = flyer()
        for k in (-1, 3, True, 1.0):
            with self.subTest(k=k):
                self.refused(NBTError, lambda: c.flight_pose("out", k),
                             f"flight 'out' of circuit 'flyer' flies 2 "
                             f"cycles, and a pose of it is 0 to 2 cycles "
                             f"along, not {k!r}")
        self.refused(NBTError, lambda: c.flight_pose("x", 0),
                     "circuit 'flyer' has no flight 'x': its flights are "
                     "'out' and 'back'")
        self.refused(NBTError, lambda: c.flight("x"),
                     "circuit 'flyer' has no flight 'x': its flights are "
                     "'out' and 'back'")
        self.refused(NBTError, lambda: flyer(flights=()).flight("out"),
                     "circuit 'flyer' has no flight 'out': its flights are "
                     "none")
        self.refused(NBTError, lambda: c.world_flight_pose("out", 1), None,
                     "is not placed yet")
        self.refused(NBTError, lambda: c.world_flights(), None,
                     "is not placed yet")

    def test_the_poses_turn_as_the_schematic_route_turns_the_cells(self):
        """In each of the eight frames, each pose of each flight laid by
        the frame is the pose's own cells, made a circuit, written as a
        schematic and flipped and rotated by the schematic route -- states
        and all -- and the flights' cells and steps are where the frame
        lays them."""
        for c in (flyer(), upright()):
            for facing, mirrored in FRAMES:
                frame = Frame((10, 64, -7), facing, mirrored=mirrored)
                placed = c.turned(frame)
                origin = frame.origin
                for flight in c.flights:
                    for k in range(flight.cycles + 1):
                        with self.subTest(circuit=c.name, frame=frame,
                                          flight=flight.name, k=k):
                            pose = c.flight_pose(flight.name, k)
                            route = turned_route(pose_of(
                                pose, f"{flight.name} {k}").to_schematic(
                                    5141), frame)
                            want = {
                                tuple(o + s + v for o, s, v
                                      in zip(origin, route.offset, cell)):
                                    state.canonical()
                                for cell, state in cells_of(route).items()
                                if state != VOID}
                            found = placed.world_flight_pose(flight.name, k)
                            self.assertEqual(found, want)
                            self.assertEqual(list(found), sorted(found))
                            self.assertEqual(found, {
                                placed.world_cell(cell):
                                    frame.state(state).canonical()
                                for cell, state in pose.items()})
                self.assertEqual(placed.world_flight_pose("out", 0),
                                 placed.world_cells())
                zero = placed.world_cell((0, 0, 0))
                for local, world in zip(c.flights, placed.world_flights()):
                    with self.subTest(circuit=c.name, frame=frame,
                                      flight=local.name):
                        self.assertEqual(world.step, tuple(
                            a - b for a, b
                            in zip(placed.world_cell(local.step), zero)))
                        self.assertEqual(world.cycle, tuple(
                            (placed.world_cell(cell), travel)
                            for cell, travel in local.cycle))
                        self.assertEqual(world.carries, tuple(sorted(
                            map(placed.world_cell, local.carries))))
                        self.assertEqual(
                            (world.name, world.port, world.cycles,
                             world.after),
                            (local.name, local.port, local.cycles,
                             local.after))
                        if c.name == "upright":
                            self.assertEqual(abs(world.step[1]), 1,
                                             "up and down no frame turns")
        # The comparison is one that can fail: a quarter turn more lays
        # the far pose elsewhere.
        frame = Frame((10, 64, -7), "south")
        route = turned_route(pose_of(flyer().flight_pose("out", 2), "far")
                             .to_schematic(5141), frame).rotated(90)
        more = {tuple(o + s + v for o, s, v in zip(frame.origin, route.offset,
                                                    cell)): state.canonical()
                for cell, state in cells_of(route).items() if state != VOID}
        self.assertNotEqual(flyer().turned(frame).world_flight_pose("out", 2),
                            more)

    # -- what it makes of a circuit ------------------------------------------

    def test_a_circuit_with_a_flight_is_destructive(self):
        self.assertIs(flyer().destructive, True)
        self.assertIs(upright().destructive, True)
        self.assertIs(flyer(flights=()).destructive, False)
        self.assertIs(bridge().destructive, False)
        frame = Frame((3, 64, 3), "west", mirrored=True)
        self.assertIs(flyer().turned(frame).destructive, True)

    def test_it_is_said_in_words(self):
        said = flyer().describe().splitlines()
        self.assertIn("flight out: from port 'launch', 4 travels a cycle, 2 "
                      "cycles of (1, 0, 0), carrying 8 blocks", said)
        self.assertIn("flight back: from port 'recall', 4 travels a cycle, 2 "
                      "cycles of (-1, 0, 0), after 'out', carrying what it "
                      "carried", said)
        self.assertLess(said.index("flight out: from port 'launch', 4 "
                                   "travels a cycle, 2 cycles of (1, 0, 0), "
                                   "carrying 8 blocks"),
                        said.index("flight back: from port 'recall', 4 "
                                   "travels a cycle, 2 cycles of (-1, 0, 0), "
                                   "after 'out', carrying what it carried"))
        self.assertFalse(any("declares no stroke" in line for line in said),
                         "a piston a flight carries is the flight's to say")
        bare = flyer(flights=()).describe().splitlines()
        self.assertFalse(any(line.startswith("flight") for line in bare))
        self.assertIn("the sticky piston at (2, 1, 1) declares no stroke: "
                      "what it moves is not judged", bare)
        self.assertEqual(barred_words(flyer().describe()), [])

    # -- composed ------------------------------------------------------------

    def test_turned_mirrored_moved_and_relabeled_carry_flights(self):
        c = flyer()
        frame = Frame((4, 70, 4), "east")
        self.assertEqual(c.turned(frame).flights, c.flights)
        self.assertEqual(c.turned(frame).unplaced(), c)
        mirrored = c.mirrored()
        out = mirrored.flight("out")
        self.assertEqual(out.step, (-1, 0, 0))
        self.assertEqual(out.cycle[0], ((-2, 1, 1), "extend"))
        self.assertEqual(out.carries, tuple(sorted(
            (-a, u, o) for a, u, o in FLYER_CARRIES)))
        self.assertEqual(mirrored.flight("back").after, "out")
        self.assertEqual(mirrored.mirrored(), c)
        for (a, u, o), state in c.flight_pose("out", 2).items():
            self.assertEqual(mirrored.flight_pose("out", 2)[(-a, u, o)].name,
                             state.name)
        moved = c.moved(3, -2, 5)
        self.assertEqual(moved.flight("out").cycle[0],
                         ((5, -1, 6), "extend"))
        self.assertEqual(moved.flight("out").step, (1, 0, 0))
        self.assertEqual(moved.flight("out").carries, tuple(
            (a + 3, u - 2, o + 5) for a, u, o in FLYER_CARRIES))
        self.assertEqual(moved.flight("back"), c.flight("back")._replace(
            cycle=tuple(((a + 3, u - 2, o + 5), travel)
                        for (a, u, o), travel in c.flight("back").cycle)))
        self.assertEqual(moved.layout_digest(), c.layout_digest())
        renamed = c.relabeled(ports={"launch": "go", "recall": "home"})
        self.assertEqual([flight.port for flight in renamed.flights],
                         ["go", "home"])
        self.assertEqual(renamed.flight("out").cycle, c.flight("out").cycle)
        self.assertEqual(c.relabeled(), c)

    def test_joined_and_tiled_refuse_a_flying_machine(self):
        words = ("circuit 'flyer' declares flights, 'out' and 'back', and a "
                 "flying machine is neither joined nor tiled: lay it alone, "
                 "and fly it further by a longer corridor")
        other = Circuit([stone((0, 9, 0))], name="other")
        self.refused(NBTError, lambda: flyer().joined(other), words)
        self.refused(NBTError, lambda: other.joined(flyer()), words)
        self.refused(NBTError, lambda: flyer().tiled(2, (0, 0, 5)), words)
        one = flyer(flights=flyer_flights()[:1])
        self.refused(NBTError, lambda: one.tiled(2, (0, 0, 5)),
                     "circuit 'flyer' declares a flight, 'out', and a flying "
                     "machine is neither joined nor tiled: lay it alone, and "
                     "fly it further by a longer corridor")
        self.assertEqual(flyer(flights=()).joined(other).flights, ())

    # -- a value -------------------------------------------------------------

    def test_a_flight_is_part_of_the_value_and_of_no_digest(self):
        with_flights, without = flyer(), flyer(flights=())
        self.assertNotEqual(with_flights, without)
        self.assertNotEqual(hash(with_flights), hash(without))
        self.assertEqual(with_flights, flyer())
        self.assertEqual(hash(with_flights), hash(flyer()))
        self.assertNotEqual(with_flights, flyer(flights=[
            flyer_flights()[0]._replace(cycles=1)]))
        frame = Frame((4, 70, 4), "north", mirrored=True)
        for a, b in ((with_flights, without),
                     (with_flights.turned(frame), without.turned(frame))):
            self.assertEqual(a.layout_text(), b.layout_text())
            self.assertEqual(a.layout_digest(), b.layout_digest())
            self.assertEqual(a.class_digest(), b.class_digest())
            if a.frame is not None:
                self.assertEqual(a.placed_digest(), b.placed_digest())
                self.assertEqual(a.placed_class_digest(),
                                 b.placed_class_digest())

    def test_it_pickles_with_its_flights(self):
        frame = Frame((4, 70, 4), "east", mirrored=True)
        for value in (flyer(), flyer().turned(frame), upright()):
            for protocol in range(2, pickle.HIGHEST_PROTOCOL + 1):
                with self.subTest(value=value.name, protocol=protocol):
                    back = pickle.loads(pickle.dumps(value, protocol))
                    self.assertEqual(back, value)
                    self.assertEqual(back.flights, value.flights)
        c = flyer(flights=())
        made = _rebuilt_circuit(c.parts, c.name, tuple(c.ports.values()),
                                c.nets, dict(c.volume), None, None, (), None,
                                None)
        self.assertEqual(made, c, "a pickle made before flights rebuilds "
                         "with none")

    # -- through a schematic -------------------------------------------------

    def test_a_flight_survives_a_schematic_file(self):
        """Flights go into the schematic's metadata, under ``Flights`` --
        each ``{Name, Port, Cycle, Step, Cycles, Carries}`` and ``After``
        where one is started after another, this library's own form -- and
        come back through ``from_schematic`` from a saved file, unplaced and
        placed, in the schematic's own terms, so the circuit read back is
        destructive still."""
        directory = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, directory, ignore_errors=True)
        path = os.path.join(directory, "flyer.schem")
        for c in (flyer(), upright(), flyer(3, sticky="honey")):
            with self.subTest(circuit=c.name):
                s = c.to_schematic(5141)
                out, back = s.metadata["HeatonVoxel"]["Flights"]
                self.assertEqual(list(out), ["Name", "Port", "Cycle", "Step",
                                             "Cycles", "Carries"])
                self.assertEqual(list(back), ["Name", "Port", "Cycle", "Step",
                                              "Cycles", "Carries", "After"])
                flight = c.flight("out")
                self.assertEqual(str(out["Port"]), "launch")
                self.assertEqual([(tuple(entry["Piston"]),
                                   str(entry["Travel"]))
                                  for entry in out["Cycle"]],
                                 list(flight.cycle))
                self.assertEqual(tuple(out["Step"]), flight.step)
                self.assertIsInstance(out["Cycles"], TagInt)
                self.assertEqual(int(out["Cycles"]), flight.cycles)
                self.assertEqual([tuple(cell) for cell in out["Carries"]],
                                 list(flight.carries))
                self.assertEqual(len(back["Carries"]), 0)
                self.assertEqual(str(back["After"]), "out")
                s.save(path)
                read = Circuit.from_schematic(Schematic.load(path))
                self.assertEqual(read.flights, c.flights)
                self.assertEqual(read, c)
                self.assertIs(read.destructive, True)
                self.assertEqual(read.provenance.taken,
                                 ("name", "volume", "ports", "flights"))
        for c in (flyer(), upright(), flyer().moved(1, 0, 2)):
            for facing, mirrored in FRAMES:
                frame = Frame((20, 70, -4), facing, mirrored=mirrored)
                with self.subTest(circuit=c.name, facing=facing,
                                  mirrored=mirrored):
                    placed = c.turned(frame)
                    read = Circuit.from_schematic(placed.to_schematic(5141))
                    lifted = (frame.origin[0], frame.origin[1] + 1,
                              frame.origin[2])

                    def less(cell):
                        return tuple(a - b for a, b in zip(cell, lifted))

                    self.assertEqual(read.flights, tuple(
                        world._replace(
                            cycle=tuple((less(cell), travel)
                                        for cell, travel in world.cycle),
                            carries=tuple(map(less, world.carries)))
                        for world in placed.world_flights()))
                    self.assertIs(read.destructive, True)
                    for flight in c.flights:
                        self.assertEqual(
                            read.flight_pose(flight.name, flight.cycles),
                            {less(cell): state for cell, state in
                             placed.world_flight_pose(
                                 flight.name, flight.cycles).items()})

    def test_a_circuit_with_no_flight_writes_no_flights_key(self):
        for c in (flyer(flights=()), bridge(), SAMPLES["frame and cart"]):
            with self.subTest(circuit=c.name):
                s = c.to_schematic(5141)
                self.assertNotIn("Flights", s.metadata["HeatonVoxel"])
                back = Circuit.from_schematic(s)
                self.assertEqual(back.flights, ())
                self.assertIs(back.destructive, False)
                self.assertNotIn("flights", back.provenance.taken)

    def test_a_schematic_with_neither_keeps_its_bytes(self):
        """A circuit declaring no flight and no port nobody walks to writes
        the ``.schem`` it wrote before either was: each sample and each
        shipped rule on stone, unplaced and in each of the eight frames,
        held to the digest of the NBT the tree before them saved."""
        directory = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, directory, ignore_errors=True)
        path = os.path.join(directory, "c.schem")
        circuits_by_name = dict(SAMPLES)
        circuits_by_name.update({
            "LampSwitch": LampSwitch(casing=SWITCH_STONE).circuit(),
            "HopperRun": HopperRun(casing=RUN_STONE).circuit(),
            "RetractableBridge": RetractableBridge(
                casing="minecraft:stone", deck="minecraft:stone").circuit(),
            "PistonDoor": PistonDoor(2, 2, casing="minecraft:stone",
                                     leaf="minecraft:stone").circuit()})
        self.assertEqual(set(circuits_by_name), set(SCHEMATIC_BYTES))
        for name, c in circuits_by_name.items():
            with self.subTest(name=name):
                digest = hashlib.sha256()
                for placed in [c] + [
                        c.turned(Frame((20, 70, -4), facing,
                                       mirrored=mirrored))
                        for facing, mirrored in FRAMES]:
                    placed.to_schematic(5141).save(path)
                    with open(path, "rb") as handle:
                        digest.update(gzip.decompress(handle.read()))
                self.assertEqual(digest.hexdigest(), SCHEMATIC_BYTES[name])

    def test_a_malformed_flight_in_the_metadata_is_refused(self):
        def refused(edit, words, which=0):
            s = flyer().to_schematic(5141)
            edit(s.metadata["HeatonVoxel"]["Flights"][which])
            with self.assertRaises(Refused) as caught:
                Circuit.from_schematic(s)
            self.assertEqual(caught.exception.faults, [words])

        def cycles(entry):
            entry["Cycles"] = TagByte(2)

        def step(entry):
            del entry["Step"]

        def cycle(entry):
            del entry["Cycle"]

        def travel(entry):
            entry["Cycle"][0]["Travel"] = TagString("push")

        def after(entry):
            entry["After"] = TagInt(1)

        def port(entry):
            entry["Port"] = TagString("nope")

        def carries(entry):
            entry["Carries"] = TagList([], TAG_END)

        refused(cycles, "gives flight 'out' Cycles that are no number")
        refused(step, "holds flight 'out''s step that is no three numbers")
        refused(cycle, "gives flight 'out' no Cycle list")
        refused(travel, "makes no circuit of its cells: circuit 'flyer' "
                        "gives flight 'out' the travel 'push' at (2, 1, 1), "
                        "which is none of extend, drop and retract")
        refused(after, "gives flight 'back' an After that is no text", 1)
        refused(port, "makes no circuit of its cells: circuit 'flyer' "
                      "starts flight 'out' from port 'nope', which it does "
                      "not have")
        refused(carries, "makes no circuit of its cells: circuit 'flyer' "
                         "gives flight 'out' nothing to carry: name the "
                         "cells of the blocks it carries, carries=(...)")
        self.assertEqual(Circuit.from_schematic(flyer().to_schematic(5141),
                                                intent=False).flights, ())


class WalkedPortTests(unittest.TestCase):
    """A hand port nobody walks to: taken only of a hand port with no
    stand, refused otherwise in its words, said in words, and carried by
    every turn and composition and through a schematic file, which says it
    only where it is so."""

    def refused(self, call, words):
        with self.assertRaises(NBTError) as caught:
            call()
        self.assertEqual(str(caught.exception), words)

    def test_a_hand_port_with_no_stand_may_say_nobody_walks_to_it(self):
        c = flyer()
        self.assertEqual(c.ports["recall"], Port("recall", (7, 1, 0), "north",
                                                 HAND, None, False))
        self.assertIs(c.ports["launch"].walked, True)
        self.assertEqual(c.ports["launch"], Port(
            "launch", (0, 1, 1), "south", HAND, (0, -1, 2)))

    def test_every_refusal_in_its_words(self):
        recall = flyer().ports["recall"]
        launch = flyer().ports["launch"]

        def with_ports(*ports):
            return lambda: flyer(ports=list(ports))

        self.refused(with_ports(launch, recall._replace(walked=True)),
                     "hand port 'recall' has no stand: name the floor block "
                     "a player stands on to work it, stand=(a, u, o), or "
                     "say nobody walks to it, walked=False")
        self.refused(with_ports(launch, recall._replace(stand=(7, -1, -1))),
                     "hand port 'recall' names a stand and says "
                     "walked=False: a port nobody walks to has no stand, "
                     "stand=None")
        self.refused(with_ports(launch, recall._replace(walked=0)),
                     "port 'recall' says whether a player walks to it with "
                     "walked=True or walked=False, not 0")
        self.refused(lambda: flyer(flights=(), ports=[
            launch, Port("glow", (4, 1, 0), "north", "power_out",
                         walked=False)]),
                     "port 'glow' is a power_out port and says walked=False: "
                     "only a hand port is walked to, so only a hand port "
                     "says nobody is")
        self.refused(lambda: lamp_line(ports=[PULL._replace(stand=None)]),
                     "hand port 'pull' has no stand: name the floor block a "
                     "player stands on to work it, stand=(a, u, o), or say "
                     "nobody walks to it, walked=False")

    def test_it_is_said_in_words(self):
        said = flyer().describe().splitlines()
        self.assertIn("  recall: hand at (7, 1, 0), face north, not walked "
                      "to", said)
        self.assertIn("  launch: hand at (0, 1, 1), face south, stood at "
                      "(0, -1, 2)", said)

    def test_turns_and_compositions_carry_it(self):
        c = flyer(flights=())
        for facing, mirrored in FRAMES:
            frame = Frame((10, 64, -7), facing, mirrored=mirrored)
            with self.subTest(facing=facing, mirrored=mirrored):
                ports = c.turned(frame).world_ports()
                self.assertIs(ports["recall"].walked, False)
                self.assertIsNone(ports["recall"].stand)
                self.assertIs(ports["launch"].walked, True)
        self.assertIs(c.mirrored().ports["recall"].walked, False)
        self.assertEqual(c.mirrored().mirrored(), c)
        self.assertIs(c.moved(1, 2, 3).ports["recall"].walked, False)
        self.assertIs(c.relabeled(ports={"recall": "home"})
                      .ports["home"].walked, False)
        other = Circuit([stone((0, 9, 0))], name="other")
        self.assertIs(c.joined(other).ports["recall"].walked, False)
        tiled = c.tiled(2, (0, 0, 5))
        self.assertIs(tiled.ports["recall[1]"].walked, False)
        self.assertIs(tiled.ports["launch[1]"].walked, True)
        self.assertNotEqual(c, flyer(flights=(), ports=[
            c.ports["launch"], c.ports["recall"]._replace(
                walked=True, stand=(7, -1, -1))]))

    def test_it_survives_a_schematic_file_said_only_where_so(self):
        directory = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, directory, ignore_errors=True)
        path = os.path.join(directory, "flyer.schem")
        for c in (flyer(), flyer(flights=())):
            with self.subTest(flights=bool(c.flights)):
                s = c.to_schematic(5141)
                entries = {str(entry["Name"]): entry for entry
                           in s.metadata["HeatonVoxel"]["Ports"]}
                self.assertNotIn("Walked", entries["launch"])
                self.assertIsInstance(entries["recall"]["Walked"], TagByte)
                self.assertEqual(int(entries["recall"]["Walked"]), 0)
                self.assertNotIn("Stand", entries["recall"])
                s.save(path)
                read = Circuit.from_schematic(Schematic.load(path))
                self.assertEqual(read.ports, c.ports)
                self.assertIs(read.ports["recall"].walked, False)
            for facing, mirrored in FRAMES:
                frame = Frame((20, 70, -4), facing, mirrored=mirrored)
                with self.subTest(flights=bool(c.flights), facing=facing,
                                  mirrored=mirrored):
                    read = Circuit.from_schematic(
                        c.turned(frame).to_schematic(5141))
                    self.assertIs(read.ports["recall"].walked, False)
                    self.assertIs(read.ports["launch"].walked, True)
        for entry in bridge().to_schematic(5141).metadata[
                "HeatonVoxel"]["Ports"]:
            self.assertNotIn("Walked", entry)

    def test_a_malformed_walked_in_the_metadata_is_refused(self):
        def refused(value, words):
            s = flyer().to_schematic(5141)
            for entry in s.metadata["HeatonVoxel"]["Ports"]:
                if str(entry["Name"]) == "recall":
                    entry["Walked"] = value
            with self.assertRaises(Refused) as caught:
                Circuit.from_schematic(s)
            self.assertEqual(caught.exception.faults, [words])

        refused(TagInt(0), "gives port 'recall' a Walked that is no byte, 0 "
                           "or 1")
        refused(TagByte(2), "gives port 'recall' a Walked that is no byte, 0 "
                            "or 1")
        refused(TagByte(1), "makes no circuit of its cells: hand port "
                            "'recall' has no stand: name the floor block a "
                            "player stands on to work it, stand=(a, u, o), or "
                            "say nobody walks to it, walked=False")


if __name__ == "__main__":
    unittest.main()
