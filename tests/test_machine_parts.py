"""Tests for craft.build.machines.parts: a machine's cells, named by intent.

A part writes one cell with one complete canonical state, and takes its
direction by intent -- ``toward=``, ``on=``, ``handle=``, ``into=``,
``firing=``, ``front=``, ``lid=`` -- never by the game's ``facing``, which
for a repeater or a comparator is its input side and for a wall torch,
lever or button the side away from what it hangs on. What each constructor
writes is written out here literally, from the words of the parts module's
docstring and not from the code; what each part's state gives off, which
way, what it stands on and what dust joins it are read from the generated
facts, and the same check made with the intent reversed must fail, so the
check is one that can fail; every part placed by each of the eight frames
is the part the frame's own words name, placed unturned, while the same
words left unturned write another state; and ``Part.block`` takes a block
exactly when none of ``_plain``'s reasons applies, decided here for every
block the game has without asking the code.

A part whose block keeps a block entity holds its contents -- a contents
value of the item checks' and the contents table's own module, compared
here as that value, never as this code's text -- and an item frame or a
minecart is an entity part, writing no block and holding its occupant.
What each holds at its defaults is, by name, a case of the contents corpus
the probe gives the game (``fixtures/contents_cases.py``), whose saves it
vendors beside them. Each is written out here literally for every value of
every intent argument, each refusal in its words, and each read back from
its state and its contents as the part it is: a hopper only at
``TransferCooldown`` 0, the value a part writes and every idle hopper holds
once the game has ticked it (``HopperBlockEntity.pushItemsTick``, javap,
26.3), and a double chest, an open barrel or a lit furnace refused by name
rather than kept as found. ``machines/stock.py``, the one hand-written
machine file that names item ids, is held to the game's item registry.

Phase 3's three parts -- a piston, named by the side its arm pushes out
of, and the slime and honey blocks -- are held the same way: each state
written out here from the game's own rule that a piston's arm leaves by
its ``facing`` (``PistonBaseBlock.checkIfExtend``, javap 26.3), every
refusal in its words, each turned by every frame, a retracted piston read
back as its part and a piston with its arm out, or an arm, refused. Their
rigs are the motion family's (``rigs.motion_cases()``), held in
``tests/test_motion_rigs.py``.

Group 1's two parts -- an observer, named by the side it watches, and a
daylight detector, holding its declared power and the empty block entity
its block keeps -- are held the same way: each state written out here from
the game's own rules (an observer's ``facing`` is the side it watches and
its signal leaves by the other, ``ObserverBlock.updateShape`` and
``getSignal``; a detector's ``power`` is its signal, weak, to every side,
``DaylightDetectorBlock.getSignal``; javap 26.3), what each gives off held
to the generated facts, every refusal in its words, each turned by every
frame and against the schematic route, and each read back as its part.
Neither has a rig: they meet the game in the catalog slices built on them
(``SLICE_MET`` in ``tests/test_motion_rigs.py``), so until those families
are vendored nothing here holds either to the game.

Group 2's trapdoor -- named by its block, the side its open panel stands
against and whether it is flush with the top of its cell -- is held the
same way: every trapdoor whose own class is ``TrapDoorBlock``, each state
written out here from the game's own rule (its open shape is
``TrapDoorBlock.SHAPES.get(FACING)``, a panel on the side opposite
``facing``, so ``facing`` is the side opposite ``against``; javap 26.3),
written shut, unpowered and dry; every refusal in its words, the copper
trapdoors that are not waxed by their own class among them; each turned by
every frame; and each read back as its part, a weathering one never. Its
geometry is held to the game's own facts: open, every state it writes has
the collision and sturdy faces of a ladder of the same facing, its one full
side the side ``against`` names. No rig holds its behavior: it meets the
game in ``HatchEntrance`` (``SLICE_MET``), so until the ``entrances``
family is vendored nothing holds what it does to the game.

Group 3's water -- one still source, ``minecraft:water[level=0]``, in a
cell of its own -- is held the same way: its state written out here,
every refusal in its words, turned by every frame, read back as its part
where its state is a source and kept as found where it flows; and
``Part.block`` refuses every fluid, naming it -- still water sent to
``Part.water``, lava, a flow and every other wet state refused. No rig
holds it: it meets the game in the group's farms, CaneFarm and GourdFarm
(``SLICE_MET``).

The rigs that put each part to the game (:mod:`.rigs`) are held here as far
as they can be without it: 146 cases on 146 layouts, every constructor and
every value that decides what the game does among them; each case compiling
as the harness compiles it, its steps written out here by hand, step for
step, in the vocabulary the harness compiles; each of the 92 rigs of the
parts that hold or carry items laid out here by hand as well, part for
part, what every container and every entity holds among them; each rig at
rest by construction, what the static signal model finds of every case and
where the hopper rigs' items go written out here case by case; and each
twin its rig but where it is meant to differ. What the game answered for
all 146 is read beside these from ``fixtures/machines/parts.json``,
through the harness's two loaders: each case's verdict found by its
layout's digest and the digest its steps compile to, every rig passing in
every copy and every twin, and the plain minecart's case, failing in every
copy; every wake at rest, every item frame rig's among them, but the twins
built on a rest value the game does not keep, each of which fails by it;
every repeater's delay measured at 2k ticks and every comparator's at 2
-- so a rig whose cells or steps change fails here by name, with the
command that would run it again, until its family is run again.
"""

from __future__ import annotations

import ast
import copy
import functools
import importlib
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
    facts,
    FULL_FACE,
    family_of,
    footing,
    holds_fluid,
    holds_water,
    mechanics,
    WIRE_SIDES,
    WORLD,
)
from heaton_voxel.craft.block_registry import (  # noqa: E402
    BLOCK_IDS,
    properties_of,
)
from heaton_voxel.craft import item_registry, redstone  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.build import _common  # noqa: E402
from heaton_voxel.craft.build.machines import parts, proven, rigs  # noqa: E402
from heaton_voxel.craft.build.machines import scenario as sc  # noqa: E402
from heaton_voxel.craft.build.machines import stock  # noqa: E402
from heaton_voxel.craft.build.machines import casing as casing_roles  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import Circuit, Net  # noqa: E402
from heaton_voxel.craft.build.machines.parts import (  # noqa: E402
    _entity_part,
    _found,
    _inferred,
    _plain,
    Part,
    PART_KINDS,
)
from heaton_voxel.craft.contents import (  # noqa: E402
    Book,
    Contents,
    MINECART_KINDS,
    Occupant,
    PAINTING_VARIANTS,
    Stack,
)
from heaton_voxel.craft.errors import IllegalBlock, IllegalItem  # noqa: E402
from heaton_voxel.craft.geometry import axis_of, Frame  # noqa: E402
from heaton_voxel.craft.iteminfo import check_entity, check_item  # noqa: E402
from heaton_voxel.craft.style import FROM_PALETTE, Material, Mix  # noqa: E402
from heaton_voxel.nbt import (  # noqa: E402
    NBTError,
    TagCompound,
    TagInt,
    TagIntArray,
    TagString,
)
from tests.test_group12_parts import (  # noqa: E402
    captured_table,
    FLOWS,
    UNIT,
)
from tests.test_motion_rigs import SLICE_MET  # noqa: E402

AT = (2, -1, 5)
COLUMN = "minecraft:bubble_column"
SIDES = ("north", "south", "east", "west")
SIX = ("down", "up", "north", "south", "east", "west")
OPPOSITE6 = {"down": "up", "up": "down", "north": "south",
             "south": "north", "east": "west", "west": "east"}
FLAGS = (False, True)

#: The kinds phase 1 brought, the first nine of PART_KINDS: every_part
#: makes one of each, and the emission table holds them.
PHASE1_KINDS = PART_KINDS[:9]

#: The step to each face, across +x, up +y, out +z.
STEP = {"down": (0, -1, 0), "up": (0, 1, 0), "north": (0, 0, -1),
        "south": (0, 0, 1), "west": (-1, 0, 0), "east": (1, 0, 0)}


def _beside(cell, face: str) -> tuple:
    """The cell one step from ``cell`` toward ``face``."""
    return tuple(a + b for a, b in zip(cell, STEP[face]))

#: The constructors' words in the parts module's docstring, written out: a
#: repeater's and a comparator's facing is its input side, the side
#: opposite the one its signal leaves by; a wall torch, a wall lever and a
#: wall button each face away from the block they hang on.
FACING_AWAY = {"north": "south", "south": "north", "east": "west",
               "west": "east"}

#: Where a hopper sends items: down or one of the four sides, never up.
HOPPER_INTO = ("down", "north", "south", "east", "west")

#: The three blocks Part.furnace's kind= names, by their ids' paths.
FURNACE_KINDS = ("furnace", "smoker", "blast_furnace")

#: The blocks that keep a block entity and that a part writes, by their own
#: class, each to the part that writes it, written out here: every other
#: block that keeps one -- a copper chest, whose chain holds ChestBlock,
#: among them -- is no part's.
CONTENTS_CLASSES = {"HopperBlock": "hopper", "DropperBlock": "dropper",
                    "DispenserBlock": "dispenser", "ChestBlock": "chest",
                    "BarrelBlock": "barrel", "FurnaceBlock": "furnace",
                    "SmokerBlock": "furnace", "BlastFurnaceBlock": "furnace",
                    "ComparatorBlock": "comparator",
                    "DaylightDetectorBlock": "detector",
                    "LecternBlock": "lectern", "BeehiveBlock": "hive"}

#: _plain's third reason, in its words, for the blocks that keep a block
#: entity and that no part writes.
MOVING_PISTON_WORDS = ("a moving piston is a travel in progress, never a "
                       "block a circuit holds")
TRAPPED_CHEST_WORDS = ("a trapped chest is a signal source while it is "
                       "open: a part for it comes with M4")
NO_PART_WORDS = "it holds a block entity, and no part writes one for it yet"

#: The one block a contents part's class names and no part writes: a bee
#: nest, which has the beehive's own class.
BEE_NEST = "minecraft:bee_nest"
BEE_NEST_WORDS = ("no part writes a bee nest: a machine's hive is "
                  "minecraft:beehive, Part.hive")

#: _plain's fourth reason, in its words, for every state that holds fluid
#: and is not still water: lava, a flow, and water in any other block, each
#: naming Part.water, the one part that writes water.
LAVA_WORDS = ("lava, never: the one fluid a circuit holds is still water, "
              "Part.water")
FLOWING_WORDS = ("flowing water runs, which is play: a circuit holds still "
                 "water, a source, with Part.water, and flowing water only "
                 "as the game settled it in a capture, with Part.stream")


def wet_words(name: str) -> str:
    """Why a block holding water that is no water block is refused."""
    return (f"{name.partition(':')[2]} holds water, and no part writes water "
            f"in a block: still water is Part.water, a source in a cell of "
            f"its own")


#: The words a hopper never ticked since it was written is refused in
#: when read back, written out: a part writes TransferCooldown 0.
UNTICKED = ("the hopper at (2, -1, 5) holds TransferCooldown -1: the game "
            "has not ticked it since it was written, and its first tick sets "
            "0 (HopperBlockEntity.pushItemsTick); a part writes 0")

BUTTONS = sorted(name for name in BLOCK_IDS
                 if "ButtonBlock" in classes_of(name))
PLATES = sorted(name for name in BLOCK_IDS
                if "BasePressurePlateBlock" in classes_of(name))
WEIGHTED = {name for name in PLATES
            if "WeightedPressurePlateBlock" in classes_of(name)}


def _b(flag: bool) -> str:
    return "true" if flag else "false"


def every_part(at=AT):
    """One part for every value of every intent argument of every phase-1
    constructor -- every button and every plate the game has included --
    with the state the parts module's docstring says it writes, built here
    from its words."""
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


def every_block_contents_part(at=AT):
    """One part for every value of every intent argument of every
    constructor whose block keeps a block entity, with the state the parts
    module's docstring says it writes and the contents it holds, each built
    here from its words: an empty container is the contents value's empty
    case of its kind, and a part's hopper rests at TransferCooldown 0."""
    for into in HOPPER_INTO:
        for enabled in FLAGS:
            yield (Part.hopper(at, into=into, enabled=enabled),
                   f"minecraft:hopper[enabled={_b(enabled)},facing={into}]",
                   Contents.hopper(cooldown=0))
    for kind in ("dropper", "dispenser"):
        for firing in SIX:
            for triggered in FLAGS:
                yield (getattr(Part, kind)(at, firing=firing,
                                           triggered=triggered),
                       f"minecraft:{kind}[facing={firing},"
                       f"triggered={_b(triggered)}]",
                       Contents.empty(f"minecraft:{kind}"))
    for front in SIDES:
        yield (Part.chest(at, front=front),
               f"minecraft:chest[facing={front},type=single,"
               f"waterlogged=false]", Contents.empty("minecraft:chest"))
    for lid in SIX:
        yield (Part.barrel(at, lid=lid),
               f"minecraft:barrel[facing={lid},open=false]",
               Contents.empty("minecraft:barrel"))
    for kind in FURNACE_KINDS:
        for front in SIDES:
            yield (Part.furnace(at, front=front, kind=kind),
                   f"minecraft:{kind}[facing={front},lit=false]",
                   Contents.empty(f"minecraft:{kind}"))
    for toward in SIDES:
        for mode in ("compare", "subtract"):
            for powered in FLAGS:
                for output in range(16):
                    yield (Part.comparator(at, toward=toward, mode=mode,
                                           powered=powered, output=output),
                           f"minecraft:comparator[facing="
                           f"{FACING_AWAY[toward]},mode={mode},"
                           f"powered={_b(powered)}]",
                           Contents.comparator(output))
    # And each container holding what a rig would put in it.
    yield (Part.hopper(at, into="east", items=[Stack(stock.HELD)]),
           "minecraft:hopper[enabled=true,facing=east]",
           Contents.hopper([Stack(stock.HELD)], cooldown=0))
    yield (Part.dropper(at, firing="up", items={8: Stack(stock.HELD, 2)}),
           "minecraft:dropper[facing=up,triggered=false]",
           Contents.dropper({8: Stack(stock.HELD, 2)}))
    yield (Part.dispenser(at, firing="down",
                          items=[Stack(stock.DISPENSED)]),
           "minecraft:dispenser[facing=down,triggered=false]",
           Contents.dispenser([Stack(stock.DISPENSED)]))
    yield (Part.chest(at, front="west", items=[None, Stack(stock.CARGO, 64)]),
           "minecraft:chest[facing=west,type=single,waterlogged=false]",
           Contents.chest({1: Stack(stock.CARGO, 64)}))
    yield (Part.barrel(at, lid="north", items=[Stack(stock.HELD, 64)] * 3),
           "minecraft:barrel[facing=north,open=false]",
           Contents.barrel([Stack(stock.HELD, 64)] * 3))
    yield (Part.furnace(at, front="south", items=[Stack(stock.SMELTABLE),
                                                  Stack(stock.FUEL)]),
           "minecraft:furnace[facing=south,lit=false]",
           Contents.furnace(input=Stack(stock.SMELTABLE),
                            fuel=Stack(stock.FUEL)))
    yield (Part.furnace(at, front="north", kind="smoker",
                        items={2: Stack(stock.SMELTED)}),
           "minecraft:smoker[facing=north,lit=false]",
           Contents.furnace(output=Stack(stock.SMELTED),
                            kind="minecraft:smoker"))


#: The side a piston's arm pushes out of is its ``facing``: the game
#: resolves an extension from ``pos.relative(FACING)``
#: (``PistonBaseBlock.checkIfExtend``, javap 26.3), and a part writes every
#: piston retracted. Written out here, one row a side.
PISTON_FACINGS = {"down": "down", "up": "up", "north": "north",
                  "south": "south", "east": "east", "west": "west"}


def every_motion_part(at=AT):
    """One part for every value of every intent argument of phase 3's
    three constructors, with the state the parts module's docstring says
    it writes, built here from its words: twelve pistons, plain and
    sticky, each retracted and facing the side its arm pushes out of; a
    slime block; a honey block."""
    for pushing, facing in PISTON_FACINGS.items():
        for sticky in FLAGS:
            block = "sticky_piston" if sticky else "piston"
            yield (Part.piston(at, pushing=pushing, sticky=sticky),
                   f"minecraft:{block}[extended=false,facing={facing}]")
    yield Part.slime(at), "minecraft:slime_block"
    yield Part.honey(at), "minecraft:honey_block"


#: An observer's ``facing`` is the side it watches: the game starts its
#: pulse for a shape update from ``FACING`` alone
#: (``ObserverBlock.updateShape``, javap 26.3), and a part writes it
#: unpowered. Written out here, one row a side.
OBSERVER_FACINGS = {"down": "down", "up": "up", "north": "north",
                    "south": "south", "east": "east", "west": "west"}

DETECTOR = "minecraft:daylight_detector"


def every_sensor_part(at=AT):
    """One part for every value of every intent argument of group 1's two
    constructors, with the state the parts module's docstring says it
    writes and the contents it holds, built here from its words: six
    observers, each unpowered and facing the side it watches, holding
    nothing; and thirty-two daylight detectors, inverted or not at each
    power, each holding the empty block entity its block keeps."""
    for watching, facing in OBSERVER_FACINGS.items():
        yield (Part.observer(at, watching=watching),
               f"minecraft:observer[facing={facing},powered=false]", None)
    for inverted in FLAGS:
        for power in range(16):
            yield (Part.detector(at, inverted=inverted, power=power),
                   f"{DETECTOR}[inverted={_b(inverted)},power={power}]",
                   Contents.empty(DETECTOR))


#: Every trapdoor :meth:`Part.trapdoor` writes, by its own class: iron, the
#: woods and the four waxed coppers.
TRAPDOORS = sorted(name for name in BLOCK_IDS
                   if classes_of(name)[:1] == ("TrapDoorBlock",))

#: The four copper trapdoors that are not waxed, by their own class, with
#: TrapDoorBlock behind it in their chain: no part writes them.
WEATHERING_TRAPDOORS = sorted(
    name for name in BLOCK_IDS
    if classes_of(name)[:1] == ("WeatheringCopperTrapDoorBlock",))


def weathering_words(name: str) -> str:
    """Why a copper trapdoor that is not waxed is no part, written out."""
    path = name.partition(":")[2]
    return ("a copper trapdoor that is not waxed has its own class, "
            "WeatheringCopperTrapDoorBlock, which is none the signal model "
            "judges, and each stage of it but the oxidized one turns into "
            "the next on a random tick: use Part.trapdoor with its waxed "
            f"form, minecraft:waxed_{path}")


def every_trapdoor_part(at=AT):
    """One part for every value of every intent argument of group 2's
    constructor, with the state the parts module's docstring says it
    writes, built here from its words: every trapdoor whose own class is
    TrapDoorBlock, standing against each of the four sides at the top or
    the bottom of its cell, shut, unpowered and dry, its ``facing`` the
    side opposite the one its open panel stands against."""
    for block in TRAPDOORS:
        for against in SIDES:
            for top in FLAGS:
                half = "top" if top else "bottom"
                yield (Part.trapdoor(at, block, against=against, top=top),
                       f"{block}[facing={FACING_AWAY[against]},half={half},"
                       f"open=false,powered=false,waterlogged=false]")


#: Still water, written out here: one source, its ``level`` 0, which the
#: game reads as a source (``LiquidBlock.getFluidState``, javap 26.3).
WATER = "minecraft:water[level=0]"
WATER_STATE = BlockState("minecraft:water", {"level": "0"})


def every_water_part(at=AT):
    """The one part group 3's constructor makes, with the state the parts
    module's docstring says it writes: still water, a source."""
    yield Part.water(at), WATER


#: Every copper bulb :meth:`Part.bulb` writes, by its own class: the four
#: waxed stages.
BULBS = sorted(name for name in BLOCK_IDS
               if classes_of(name)[:1] == ("CopperBulbBlock",))

#: The four copper bulbs that are not waxed, by their own class, with
#: CopperBulbBlock behind it in their chain: no part writes them.
WEATHERING_BULBS = sorted(
    name for name in BLOCK_IDS
    if classes_of(name)[:1] == ("WeatheringCopperBulbBlock",))


def weathering_bulb_words(name: str) -> str:
    """Why a copper bulb that is not waxed is no part, written out."""
    path = name.partition(":")[2]
    return ("a copper bulb that is not waxed has its own class, "
            "WeatheringCopperBulbBlock, which is none the signal model "
            "judges, and each stage of it but the oxidized one turns into "
            "the next on a random tick: use Part.bulb with its waxed form, "
            f"minecraft:waxed_{path}")


LECTERN = "minecraft:lectern"

#: A lectern's two holdings: a book of 15 pages open at page 7, and none.
LECTERN_HOLDS = (Contents.lectern(Book(15, title="Key"), page=7),
                 Contents.empty(LECTERN))


def every_group5_part(at=AT):
    """One part for every value of every intent argument of group 5's two
    block constructors, with the state the parts module's docstring says
    each writes and what it holds: a lectern facing the side its reader
    stands on, ``has_book`` from what it holds and unpowered; and each
    waxed copper bulb, lit or not, unpowered."""
    for reader in SIDES:
        for held in LECTERN_HOLDS:
            has = "true" if held.book is not None else "false"
            yield (Part.lectern(at, contents=held, reader=reader),
                   f"{LECTERN}[facing={reader},has_book={has},"
                   f"powered=false]", held)
    for block in BULBS:
        for lit in FLAGS:
            yield (Part.bulb(at, block, lit=lit),
                   f"{block}[lit={_b(lit)},powered=false]", None)


def every_painting_part(at=AT):
    """One part for every value of every intent argument of group 5's
    entity constructor, with the occupant it hangs in its cell: every
    painting one block square on each of the four sides."""
    for variant in PAINTING_VARIANTS:
        for on in SIDES:
            yield (Part.painting(at, variant=variant, on=on),
                   Occupant.painting(variant, on=on))


#: The note block :meth:`Part.note` writes.
NOTE_BLOCK = "minecraft:note_block"

#: The twenty instruments :meth:`Part.note` takes, written out here: every
#: value of a note block's instrument but the seven a head gives it.
NOTE_INSTRUMENTS = ("banjo", "basedrum", "bass", "bell", "bit", "chime",
                    "cow_bell", "didgeridoo", "flute", "guitar", "harp",
                    "hat", "iron_xylophone", "pling", "snare", "trumpet",
                    "trumpet_exposed", "trumpet_oxidized",
                    "trumpet_weathered", "xylophone")


def every_note_part(at=AT):
    """One part for every value of every intent argument of group 8's
    constructor, with the state the parts module's docstring says it
    writes: every instrument at a pitch of its own, and every pitch at the
    harp, each note block unpowered."""
    for k, instrument in enumerate(NOTE_INSTRUMENTS):
        yield (Part.note(at, pitch=k, instrument=instrument),
               f"{NOTE_BLOCK}[instrument={instrument},note={k},"
               f"powered=false]")
    for pitch in range(25):
        yield (Part.note(at, pitch=pitch, instrument="harp"),
               f"{NOTE_BLOCK}[instrument=harp,note={pitch},powered=false]")


#: The crops :meth:`Part.crop` lays, written out here with each one's
#: last age: nether wart, and tranche C's four field crops.
CROP_AGES = {"minecraft:nether_wart": 3, "minecraft:wheat": 7,
             "minecraft:carrots": 7, "minecraft:potatoes": 7,
             "minecraft:beetroots": 3}


def every_crop_part(at=AT):
    """One part for every value of every intent argument of group 9's
    constructor, with the state the parts module's docstring says it
    writes: every crop at every age, and each ripe with the age left
    out."""
    for plant, ripe in CROP_AGES.items():
        for age in range(ripe + 1):
            yield Part.crop(at, plant, age=age), f"{plant}[age={age}]"
        yield Part.crop(at, plant), f"{plant}[age={ripe}]"


#: The joins :meth:`Part.rail` takes, written out here in the order each
#: shape names its sides: the two straight runs, which a powered rail
#: takes too, and the four corners, a plain rail's alone.
STRAIGHT_JOINS = (("north", "south"), ("east", "west"))
CORNER_JOINS = (("south", "east"), ("south", "west"), ("north", "west"),
                ("north", "east"))


def every_rail_part(at=AT):
    """One part for every value of every intent argument of group 10's
    rail, with the state the parts module's docstring says it writes:
    every flat shape of a plain rail, its joins given in either order, and
    every straight shape of a powered rail, powered and not, each dry."""
    for joins in STRAIGHT_JOINS + CORNER_JOINS:
        state = f"minecraft:rail[shape={'_'.join(joins)},waterlogged=false]"
        yield Part.rail(at, joins), state
        yield Part.rail(at, joins[::-1], kind="plain"), state
    for joins in STRAIGHT_JOINS:
        for powered in FLAGS:
            yield (Part.rail(at, joins, kind="powered", powered=powered),
                   f"minecraft:powered_rail[powered={_b(powered)},"
                   f"shape={'_'.join(joins)},waterlogged=false]")


#: The seven types a villager is, by their bare names, written out here.
VILLAGER_TYPES = ("desert", "jungle", "plains", "savanna", "snow", "swamp",
                  "taiga")


def every_villager_part(at=AT):
    """One part for every type :meth:`Part.villager` takes, by bare name
    and with the type left out, with the occupant it puts in its cell."""
    for word in VILLAGER_TYPES:
        yield Part.villager(at, type=word), Occupant.villager(word)
    yield Part.villager(at), Occupant.villager("plains")


def every_tnt_part(at=AT):
    """The one part :meth:`Part.tnt` makes, which takes no intent, with
    the state the parts module's docstring says it writes: TNT, stable."""
    yield Part.tnt(at), "minecraft:tnt[unstable=false]"


def every_stream_part(at=AT):
    """One part for every cell of group 12's test unit
    (``tests/test_group12_parts.py``'s table, which the caller patches in),
    with the state its capture holds: what :meth:`Part.stream` writes is
    the table's, never an argument."""
    for cell, state in FLOWS.items():
        yield Part.stream(at, unit=UNIT, cell=cell), state


def every_bubbles_part(at=AT):
    """The two columns :meth:`Part.bubbles` writes, pushing up and dragging
    down, with the state the parts module's docstring says."""
    yield Part.bubbles(at), "minecraft:bubble_column[drag=false]"
    yield Part.bubbles(at, drag=True), "minecraft:bubble_column[drag=true]"


def every_lava_part(at=AT):
    """The one part :meth:`Part.lava` makes, which takes no intent, with
    the state the parts module's docstring says it writes: still lava, a
    source."""
    yield Part.lava(at), "minecraft:lava[level=0]"


def every_turf_part(at=AT):
    """The one part :meth:`Part.turf` makes, which takes no intent, with
    the state the parts module's docstring says it writes: a grass block
    with no snow on it."""
    yield Part.turf(at), "minecraft:grass_block[snowy=false]"


#: The saplings a part writes, by id, written out here: every other sapling
#: is a plain block.
SAPLING_IDS = ("minecraft:birch_sapling",)


def every_hive_part(at=AT):
    """A beehive facing each of the four sides, with the state the parts
    module's docstring says it writes, at level 0, and what it holds: the
    empty hive's block entity."""
    for front in SIDES:
        yield (Part.hive(at, front=front),
               f"minecraft:beehive[facing={front},honey_level=0]",
               Contents.empty("minecraft:beehive"))


def every_sapling_part(at=AT):
    """The one tree :meth:`Part.sapling` plants, with the state the parts
    module's docstring says it writes: stage 0."""
    yield (Part.sapling(at, tree="birch"),
           "minecraft:birch_sapling[stage=0]")


def every_bed_part(at=AT):
    """Each half of a red bed with its pillow on each of the four sides of
    its foot's cell, with the state the parts module's docstring says it
    writes: facing that side in both halves, nobody in it."""
    for head in SIDES:
        for half in ("foot", "head"):
            yield (Part.bed(at, head=head, half=half, color="red"),
                   f"minecraft:red_bed[facing={head},occupied=false,"
                   f"part={half}]")


def every_portal_part(at=AT):
    """A portal's cell along each of the two ways its sheet runs, with the
    state the parts module's docstring says it writes."""
    for axis in ("x", "z"):
        yield (Part.portal(at, axis=axis),
               f"minecraft:nether_portal[axis={axis}]")


def every_entity_part(at=AT):
    """One part for every value of every intent argument of the two
    entity parts, with the occupant it puts in its cell, built here from
    the parts module's docstring's words."""
    for on in SIX:
        for turns in range(8):
            for glow in FLAGS:
                for item in (None, Stack(stock.FRAMED)):
                    yield (Part.frame(at, on=on, item=item, turns=turns,
                                      glow=glow),
                           Occupant.item_frame(item, on=on, rotation=turns,
                                               glow=glow))
    for kind in MINECART_KINDS:
        yield Part.cart(at, kind=kind), Occupant.minecart(kind)
    yield (Part.cart(at, kind="hopper", items=[Stack(stock.CARGO, 5)]),
           Occupant.minecart("hopper", [Stack(stock.CARGO, 5)]))
    yield (Part.cart(at, kind="chest", items={26: Stack(stock.HELD)}),
           Occupant.minecart("chest", {26: Stack(stock.HELD)}))


class ConstructorTests(unittest.TestCase):
    """Each constructor writes the one cell the parts module's docstring
    says, complete and canonical, holds the contents it says or puts the
    one entity it says in its cell, and keeps its intent as given and
    defaulted."""

    def assertWrites(self, part, kind, state, intent):
        self.assertEqual(part.kind, kind)
        self.assertEqual(part.at, AT)
        self.assertEqual(dict(part.cells), {AT: BlockState.parse(state)})
        written = part.cells[AT]
        self.assertEqual(str(written), state)
        self.assertIs(written.canonical(), written,
                      "complete, in name order, as the game writes it")
        self.assertEqual(dict(part.intent), intent)

    @captured_table()
    def test_every_constructor_and_intent_writes_its_tables_state(self):
        seen = set()
        for part, state in every_part():
            with self.subTest(part=part):
                seen.add(part.kind)
                self.assertEqual(list(part.cells), [AT])
                self.assertEqual(str(part.cells[AT]), state)
                self.assertIs(part.cells[AT].canonical(), part.cells[AT])
                self.assertIsNone(part.contents)
                self.assertIsNone(part.occupant)
        for part, state, contents in every_block_contents_part():
            with self.subTest(part=part):
                seen.add(part.kind)
                self.assertEqual(list(part.cells), [AT])
                self.assertEqual(str(part.cells[AT]), state)
                self.assertIs(part.cells[AT].canonical(), part.cells[AT])
                self.assertEqual(part.contents, contents)
                self.assertIsNone(part.occupant)
        for part, occupant in every_entity_part():
            with self.subTest(part=part):
                seen.add(part.kind)
                self.assertEqual(dict(part.cells), {}, "it writes no block")
                self.assertEqual(part.at, AT)
                self.assertEqual(part.occupant, occupant)
                self.assertIsNone(part.contents)
        for part, state in every_motion_part():
            with self.subTest(part=part):
                seen.add(part.kind)
                self.assertEqual(list(part.cells), [AT])
                self.assertEqual(str(part.cells[AT]), state)
                self.assertIs(part.cells[AT].canonical(), part.cells[AT])
                self.assertIsNone(part.contents)
                self.assertIsNone(part.occupant)
        for part, state, contents in every_sensor_part():
            with self.subTest(part=part):
                seen.add(part.kind)
                self.assertEqual(list(part.cells), [AT])
                self.assertEqual(str(part.cells[AT]), state)
                self.assertIs(part.cells[AT].canonical(), part.cells[AT])
                self.assertEqual(part.contents, contents)
                self.assertIsNone(part.occupant)
        for part, state in every_trapdoor_part():
            with self.subTest(part=part):
                seen.add(part.kind)
                self.assertEqual(list(part.cells), [AT])
                self.assertEqual(str(part.cells[AT]), state)
                self.assertIs(part.cells[AT].canonical(), part.cells[AT])
                self.assertIsNone(part.contents)
                self.assertIsNone(part.occupant)
        for part, state in every_water_part():
            with self.subTest(part=part):
                seen.add(part.kind)
                self.assertEqual(list(part.cells), [AT])
                self.assertEqual(str(part.cells[AT]), state)
                self.assertIs(part.cells[AT].canonical(), part.cells[AT])
                self.assertIsNone(part.contents)
                self.assertIsNone(part.occupant)
                self.assertFalse(part.casing)
                self.assertEqual(dict(part.intent), {})
        for part, state, contents in every_group5_part():
            with self.subTest(part=part):
                seen.add(part.kind)
                self.assertEqual(list(part.cells), [AT])
                self.assertEqual(str(part.cells[AT]), state)
                self.assertIs(part.cells[AT].canonical(), part.cells[AT])
                self.assertEqual(part.contents, contents)
                self.assertIsNone(part.occupant)
                self.assertFalse(part.casing)
        for part, occupant in every_painting_part():
            with self.subTest(part=part):
                seen.add(part.kind)
                self.assertEqual(dict(part.cells), {}, "it writes no block")
                self.assertEqual(part.at, AT)
                self.assertEqual(part.occupant, occupant)
                self.assertIsNone(part.contents)
        for part, state in every_note_part():
            with self.subTest(part=part):
                seen.add(part.kind)
                self.assertEqual(list(part.cells), [AT])
                self.assertEqual(str(part.cells[AT]), state)
                self.assertIs(part.cells[AT].canonical(), part.cells[AT])
                self.assertIsNone(part.contents)
                self.assertIsNone(part.occupant)
                self.assertFalse(part.casing)
        for part, state in every_crop_part():
            with self.subTest(part=part):
                seen.add(part.kind)
                self.assertEqual(list(part.cells), [AT])
                self.assertEqual(str(part.cells[AT]), state)
                self.assertIs(part.cells[AT].canonical(), part.cells[AT])
                self.assertIsNone(part.contents)
                self.assertIsNone(part.occupant)
                self.assertFalse(part.casing)
        for part, state in every_rail_part():
            with self.subTest(part=part):
                seen.add(part.kind)
                self.assertEqual(list(part.cells), [AT])
                self.assertEqual(str(part.cells[AT]), state)
                self.assertIs(part.cells[AT].canonical(), part.cells[AT])
                self.assertIsNone(part.contents)
                self.assertIsNone(part.occupant)
                self.assertFalse(part.casing)
        for part, occupant in every_villager_part():
            with self.subTest(part=part):
                seen.add(part.kind)
                self.assertEqual(dict(part.cells), {}, "it writes no block")
                self.assertEqual(part.at, AT)
                self.assertEqual(part.occupant, occupant)
                self.assertIsNone(part.contents)
        for part, state in every_tnt_part():
            with self.subTest(part=part):
                seen.add(part.kind)
                self.assertEqual(list(part.cells), [AT])
                self.assertEqual(str(part.cells[AT]), state)
                self.assertIs(part.cells[AT].canonical(), part.cells[AT])
                self.assertEqual(dict(part.intent), {})
                self.assertIsNone(part.contents)
                self.assertIsNone(part.occupant)
                self.assertFalse(part.casing)
        for part, state in (*every_stream_part(), *every_bubbles_part()):
            with self.subTest(part=part):
                seen.add(part.kind)
                self.assertEqual(list(part.cells), [AT])
                self.assertEqual(str(part.cells[AT]), state)
                self.assertIs(part.cells[AT].canonical(), part.cells[AT])
                self.assertIsNone(part.contents)
                self.assertIsNone(part.occupant)
                self.assertFalse(part.casing)
        for part, state in (*every_lava_part(), *every_turf_part()):
            with self.subTest(part=part):
                seen.add(part.kind)
                self.assertEqual(list(part.cells), [AT])
                self.assertEqual(str(part.cells[AT]), state)
                self.assertIs(part.cells[AT].canonical(), part.cells[AT])
                self.assertEqual(dict(part.intent), {})
                self.assertIsNone(part.contents)
                self.assertIsNone(part.occupant)
                self.assertFalse(part.casing)
        for part, state, contents in (
                *every_hive_part(),
                *((part, state, None)
                  for part, state in (*every_sapling_part(),
                                      *every_bed_part(),
                                      *every_portal_part()))):
            with self.subTest(part=part):
                seen.add(part.kind)
                self.assertEqual(list(part.cells), [AT])
                self.assertEqual(str(part.cells[AT]), state)
                self.assertIs(part.cells[AT].canonical(), part.cells[AT])
                self.assertEqual(part.contents, contents)
                self.assertIsNone(part.occupant)
                self.assertFalse(part.casing)
        self.assertEqual(seen, set(PART_KINDS) - {"found"})

    def test_a_trapdoor_stands_against_its_side(self):
        """The trapdoors, written out here: eighteen blocks -- iron, the
        woods and the four waxed coppers, never a copper one not waxed
        -- each against the four sides at the top or the bottom of its
        cell, shut, unpowered and dry, its facing the side opposite
        ``against``; every state one the registry has, and each part's
        intent as given and defaulted."""
        self.assertEqual(len(TRAPDOORS), 18)
        self.assertEqual(len(WEATHERING_TRAPDOORS), 4)
        self.assertIn("minecraft:iron_trapdoor", TRAPDOORS)
        self.assertIn("minecraft:waxed_copper_trapdoor", TRAPDOORS)
        self.assertNotIn("minecraft:copper_trapdoor", TRAPDOORS)
        for name in WEATHERING_TRAPDOORS:
            self.assertIn("TrapDoorBlock", classes_of(name))
            self.assertIn(f"minecraft:waxed_{name.partition(':')[2]}",
                          TRAPDOORS)
        self.assertEqual(
            [(dict(part.intent), str(part.cells[AT]))
             for part, _ in every_trapdoor_part()][:2],
            [({"block": "minecraft:acacia_trapdoor", "against": "north",
               "top": False},
              "minecraft:acacia_trapdoor[facing=south,half=bottom,"
              "open=false,powered=false,waterlogged=false]"),
             ({"block": "minecraft:acacia_trapdoor", "against": "north",
               "top": True},
              "minecraft:acacia_trapdoor[facing=south,half=top,open=false,"
              "powered=false,waterlogged=false]")])
        made = list(every_trapdoor_part())
        self.assertEqual(len(made), 18 * 4 * 2)
        self.assertEqual(len({part for part, _ in made}), len(made))
        for part, state in made:
            written = part.cells[AT]
            values = properties_of(written.name)
            self.assertEqual(set(written.properties), set(values), state)
            for key, value in written.properties.items():
                self.assertIn(value, values[key], (state, key))
            self.assertIsNone(block_entity_of(written.name), state)
        iron = "minecraft:iron_trapdoor"
        self.assertEqual(Part.trapdoor(AT, iron, against="east"),
                         Part.trapdoor(AT, block=iron, against="east",
                                       top=True))
        self.assertEqual(Part.trapdoor(AT, (iron, {}), against="east"),
                         Part.trapdoor(AT, BlockState(iron), against="east"))
        self.assertNotEqual(Part.trapdoor(AT, iron, against="east"),
                            Part.trapdoor(AT, iron, against="east",
                                          top=False))
        self.assertNotEqual(Part.trapdoor(AT, iron, against="east"),
                            Part.trapdoor(AT, "minecraft:oak_trapdoor",
                                          against="east"))
        self.assertFalse(Part.trapdoor(AT, iron, against="east").casing)

    def test_an_open_trapdoor_stands_against_its_side_by_the_games_facts(self):
        """What holds ``against`` to the game before any rig does: for
        every state :meth:`Part.trapdoor` writes, the same state opened
        has, by the generated facts (read off the jar), the collision and
        sturdy faces of ``minecraft:ladder`` at the same ``facing`` -- the
        shape the parts module's docstring says it has -- and its one full
        collision face, and its one sturdy face, is the side ``against``
        names. A part that wrote ``facing=against`` would put the panel on
        the other side and fail here, whatever the hand-written states
        above say. Shut, at the top or the bottom, it is no ladder: its
        full face is ``up`` or ``down``."""
        made = list(every_trapdoor_part())
        self.assertEqual(len(made), 18 * 4 * 2)
        for part, _ in made:
            written = part.cells[AT]
            against = part.intent["against"]
            opened = dict(written.properties, open="true")
            got = facts(written.name, opened)
            ladder = facts("minecraft:ladder",
                           {"facing": written.properties["facing"],
                            "waterlogged": "false"})
            self.assertEqual(got.collision, ladder.collision, part)
            self.assertEqual(got.sturdy, ladder.sturdy, part)
            full = [face for face, mask in zip(FACES, got.collision)
                    if mask == FULL_FACE]
            self.assertEqual(full, [against], part)
            self.assertEqual(
                [face for i, face in enumerate(FACES) if got.sturdy >> i & 1],
                [against], part)
            shut = facts(written.name, written.properties)
            self.assertEqual(
                [face for face, mask in zip(FACES, shut.collision)
                 if mask == FULL_FACE],
                ["up" if part.intent["top"] else "down"], part)

    def test_an_observer_watches_and_a_detector_holds_its_power(self):
        """The six observers and the thirty-two detectors, written out
        here: an observer unpowered and facing the side ``watching`` names,
        its intent that side alone; a detector its two properties as given,
        holding the empty block entity of the kind its block keeps; every
        state one the registry has, and each part's intent as given and
        defaulted."""
        self.assertEqual(
            [(dict(part.intent), str(part.cells[AT]))
             for part, _, _ in every_sensor_part()][:2],
            [({"watching": "down"},
              "minecraft:observer[facing=down,powered=false]"),
             ({"watching": "up"},
              "minecraft:observer[facing=up,powered=false]")])
        made = list(every_sensor_part())
        self.assertEqual(len(made), 38)
        self.assertEqual(len({part for part, _, _ in made}), 38)
        for part, state, contents in made:
            written = part.cells[AT]
            values = properties_of(written.name)
            self.assertEqual(set(written.properties), set(values), state)
            for key, value in written.properties.items():
                self.assertIn(value, values[key], (state, key))
            if contents is None:
                self.assertIsNone(block_entity_of(written.name), state)
            else:
                self.assertEqual(contents.kind,
                                 block_entity_of(written.name)[0], state)
        self.assertEqual(dict(Part.detector(AT).intent),
                         {"inverted": False, "power": 0})
        self.assertEqual(Part.detector(AT),
                         Part.detector(AT, inverted=False, power=0))
        self.assertEqual(Part.detector(AT, power=11).cells[AT],
                         BlockState.parse(f"{DETECTOR}[power=11]").canonical())
        self.assertNotEqual(Part.detector(AT, power=11), Part.detector(AT))
        self.assertNotEqual(Part.detector(AT, inverted=True),
                            Part.detector(AT))
        self.assertNotEqual(Part.observer(AT, watching="up"),
                            Part.observer(AT, watching="down"))
        self.assertFalse(Part.observer(AT, watching="up").casing)
        self.assertFalse(Part.detector(AT).casing)

    def test_a_piston_faces_the_side_its_arm_pushes_out_of(self):
        """The twelve pistons, written out here: plain and sticky, each
        retracted and facing the side ``pushing`` names, since the game's
        arm leaves by ``facing``; the slime and the honey block, each its
        block's one state; every state one the registry has, and each
        part's intent as given and defaulted."""
        self.assertEqual(
            [(dict(part.intent), str(part.cells[AT]))
             for part, _ in every_motion_part()][:4],
            [({"pushing": "down", "sticky": False},
              "minecraft:piston[extended=false,facing=down]"),
             ({"pushing": "down", "sticky": True},
              "minecraft:sticky_piston[extended=false,facing=down]"),
             ({"pushing": "up", "sticky": False},
              "minecraft:piston[extended=false,facing=up]"),
             ({"pushing": "up", "sticky": True},
              "minecraft:sticky_piston[extended=false,facing=up]")])
        made = list(every_motion_part())
        self.assertEqual(len(made), 14)
        self.assertEqual(len({part for part, _ in made}), 14)
        for part, state in made:
            written = part.cells[AT]
            values = properties_of(written.name)
            self.assertEqual(set(written.properties), set(values), state)
            for key, value in written.properties.items():
                self.assertIn(value, values[key], (state, key))
        self.assertEqual(Part.piston(AT, pushing="east"),
                         Part.piston(AT, pushing="east", sticky=False))
        self.assertEqual(dict(Part.slime(AT).intent), {})
        self.assertEqual(dict(Part.honey(AT).intent), {})
        self.assertNotEqual(Part.slime(AT), Part.honey(AT))
        self.assertFalse(Part.piston(AT, pushing="up").casing)

    def test_the_kinds_are_in_their_order_appended_never_reordered(self):
        """Every kind of part, written out here in the order a circuit
        counts, describes and sorts its parts by: phase 1's nine as they
        stood, then the parts that hold what a block holds and the entity
        parts, appended after them. A kind is added at the end, never put
        between two, so no circuit's words or order move under it."""
        self.assertEqual(PART_KINDS, (
            "block", "dust", "repeater", "torch", "lever", "button", "plate",
            "lamp", "found",
            "hopper", "dropper", "dispenser", "chest", "barrel", "furnace",
            "comparator", "frame", "cart",
            "piston", "slime", "honey",
            "observer", "detector",
            "trapdoor",
            "water",
            "lectern", "bulb", "painting",
            "note",
            "crop",
            "rail", "villager",
            "tnt",
            "stream", "bubbles",
            "lava", "turf",
            "hive", "sapling",
            "bed", "portal"))
        self.assertEqual(PART_KINDS[-23:-20], ("piston", "slime", "honey"),
                         "phase 3's three, appended")
        self.assertEqual(PART_KINDS[-20:-18], ("observer", "detector"),
                         "group 1's two, appended after them")
        self.assertEqual(PART_KINDS[-18:-17], ("trapdoor",),
                         "group 2's one, appended after those")
        self.assertEqual(PART_KINDS[-17:-16], ("water",),
                         "group 3's one, appended after that")
        self.assertEqual(PART_KINDS[-16:-13], ("lectern", "bulb", "painting"),
                         "group 5's three, appended after that")
        self.assertEqual(PART_KINDS[-13:-12], ("note",),
                         "group 8's one, appended after those")
        self.assertEqual(PART_KINDS[-12:-11], ("crop",),
                         "group 9's one, appended after that")
        self.assertEqual(PART_KINDS[-11:-9], ("rail", "villager"),
                         "group 10's two, appended after that")
        self.assertEqual(PART_KINDS[-9:-8], ("tnt",),
                         "group 11's one, appended after those")
        self.assertEqual(PART_KINDS[-8:-6], ("stream", "bubbles"),
                         "group 12's two, appended after that")
        self.assertEqual(PART_KINDS[-6:-4], ("lava", "turf"),
                         "group 14's two, appended after those")
        self.assertEqual(PART_KINDS[-4:-2], ("hive", "sapling"),
                         "group 15's two, appended after those")
        self.assertEqual(PART_KINDS[-2:], ("bed", "portal"),
                         "group 17's two, appended after those")
        self.assertEqual(PHASE1_KINDS,
                         PART_KINDS[:PART_KINDS.index("found") + 1])

    def test_every_state_written_is_one_the_registry_has(self):
        """Each state a new constructor writes names every property its
        block has, each at a value the game's registry gives it."""
        for part, state, _ in every_block_contents_part():
            written = part.cells[AT]
            values = properties_of(written.name)
            self.assertEqual(set(written.properties), set(values), state)
            for key, value in written.properties.items():
                self.assertIn(value, values[key], (state, key))

    def test_each_block_entity_is_the_one_its_block_keeps(self):
        """A part's contents are of the block entity type the game's
        registry says its block keeps, so no circuit holds a keeping block
        without its contents, nor contents without their block."""
        for part, _, _ in every_block_contents_part():
            (cell, state), = part.cells.items()
            self.assertEqual(part.contents.kind,
                             block_entity_of(state.name)[0], part)
        for part, _ in every_part():
            (cell, state), = part.cells.items()
            self.assertIsNone(block_entity_of(state.name), part)

    def test_a_hopper_sends_items_by_into_and_rests_at_cooldown_0(self):
        for into in HOPPER_INTO:
            self.assertWrites(
                Part.hopper(AT, into=into), "hopper",
                f"minecraft:hopper[enabled=true,facing={into}]",
                {"into": into, "items": (), "enabled": True})
        self.assertWrites(
            Part.hopper(AT, into="south", items=[Stack(stock.CARGO, 64)],
                        enabled=False), "hopper",
            "minecraft:hopper[enabled=false,facing=south]",
            {"into": "south", "items": ((0, Stack(stock.CARGO, 64)),),
             "enabled": False})
        hopper = Part.hopper(AT, into="down")
        self.assertEqual(hopper.contents, Contents.hopper(cooldown=0))
        self.assertEqual(hopper.contents.cooldown, 0,
                         "what every idle hopper holds once ticked")
        self.assertNotEqual(hopper.contents, Contents.hopper(),
                            "never the game's fresh -1")

    def test_a_dropper_and_a_dispenser_fire_by_firing(self):
        for kind in ("dropper", "dispenser"):
            for firing in SIX:
                self.assertWrites(
                    getattr(Part, kind)(AT, firing=firing), kind,
                    f"minecraft:{kind}[facing={firing},triggered=false]",
                    {"firing": firing, "items": (), "triggered": False})
            part = getattr(Part, kind)(AT, firing="up", triggered=True,
                                       items={3: Stack(stock.HELD)})
            self.assertWrites(
                part, kind, f"minecraft:{kind}[facing=up,triggered=true]",
                {"firing": "up", "items": ((3, Stack(stock.HELD)),),
                 "triggered": True})
            self.assertEqual(part.contents,
                             Contents.container(f"minecraft:{kind}",
                                                {3: Stack(stock.HELD)}))

    def test_a_chest_is_single_and_dry_and_faces_by_front(self):
        for front in SIDES:
            self.assertWrites(
                Part.chest(AT, front=front), "chest",
                f"minecraft:chest[facing={front},type=single,"
                f"waterlogged=false]", {"front": front, "items": ()})
        self.assertEqual(Part.chest(AT, front="north").contents,
                         Contents.empty("minecraft:chest"))

    def test_a_barrel_is_closed_and_its_lid_on_any_side(self):
        for lid in SIX:
            self.assertWrites(
                Part.barrel(AT, lid=lid), "barrel",
                f"minecraft:barrel[facing={lid},open=false]",
                {"lid": lid, "items": ()})
        self.assertEqual(Part.barrel(AT, lid="up").contents,
                         Contents.empty("minecraft:barrel"))

    def test_a_furnace_is_its_kind_unlit_and_faces_by_front(self):
        for kind in FURNACE_KINDS:
            for front in SIDES:
                self.assertWrites(
                    Part.furnace(AT, front=front, kind=kind), "furnace",
                    f"minecraft:{kind}[facing={front},lit=false]",
                    {"front": front, "kind": kind, "items": ()})
        self.assertEqual(Part.furnace(AT, front="east").intent["kind"],
                         "furnace", "a furnace unless said")
        smoker = Part.furnace(AT, front="east", kind="smoker",
                              items=[Stack(stock.SMELTABLE)])
        self.assertEqual(smoker.contents,
                         Contents.furnace(input=Stack(stock.SMELTABLE),
                                          kind="minecraft:smoker"))

    def test_a_comparator_faces_its_input_side_and_holds_its_output(self):
        for toward in SIDES:
            self.assertWrites(
                Part.comparator(AT, toward=toward), "comparator",
                f"minecraft:comparator[facing={FACING_AWAY[toward]},"
                f"mode=compare,powered=false]",
                {"toward": toward, "mode": "compare", "powered": False,
                 "output": 0})
        part = Part.comparator(AT, toward="east", mode="subtract",
                               powered=True, output=15)
        self.assertWrites(
            part, "comparator",
            "minecraft:comparator[facing=west,mode=subtract,powered=true]",
            {"toward": "east", "mode": "subtract", "powered": True,
             "output": 15})
        self.assertEqual(part.contents, Contents.comparator(15))
        self.assertEqual(Part.comparator(AT, toward="east").contents,
                         Contents.empty("minecraft:comparator"))

    def test_a_frame_writes_no_block_and_hangs_its_occupant(self):
        for on in SIX:
            frame = Part.frame(AT, on=on)
            self.assertEqual(frame.kind, "frame")
            self.assertEqual(dict(frame.cells), {})
            self.assertEqual(frame.at, AT)
            self.assertEqual(dict(frame.intent), {"on": on, "item": None,
                                                  "turns": 0, "glow": False})
            self.assertEqual(frame.occupant, Occupant.item_frame(on=on))
            self.assertEqual(frame.occupant.on, on)
            self.assertEqual(frame.occupant.facing, OPPOSITE6[on],
                             "a frame faces away from what it hangs on")
        held = Part.frame(AT, on="south", item=Stack(stock.FRAMED), turns=7,
                          glow=True)
        self.assertEqual(dict(held.intent),
                         {"on": "south", "item": Stack(stock.FRAMED),
                          "turns": 7, "glow": True})
        self.assertEqual(held.occupant,
                         Occupant.item_frame(Stack(stock.FRAMED), on="south",
                                             rotation=7, glow=True))
        self.assertNotEqual(held.occupant.kind,
                            Part.frame(AT, on="south").occupant.kind,
                            "a glow frame is another entity")

    def test_a_cart_writes_no_block_and_stands_its_minecart(self):
        for kind in MINECART_KINDS:
            cart = Part.cart(AT, kind=kind)
            self.assertEqual(cart.kind, "cart")
            self.assertEqual(dict(cart.cells), {})
            self.assertEqual(dict(cart.intent), {"kind": kind, "items": ()})
            self.assertEqual(cart.occupant, Occupant.minecart(kind))
            self.assertIsNone(cart.occupant.facing, "a cart faces nothing")
        full = Part.cart(AT, kind="hopper", items=[Stack(stock.CARGO, 5)])
        self.assertEqual(dict(full.intent),
                         {"kind": "hopper",
                          "items": ((0, Stack(stock.CARGO, 5)),)})
        self.assertEqual(full.occupant,
                         Occupant.minecart("hopper", [Stack(stock.CARGO, 5)]))
        self.assertIs(full.occupant.enabled, True)

    def test_items_are_what_a_container_takes_kept_as_slot_pairs(self):
        """A list (slot k the k-th, None an empty slot) and a mapping
        ``{slot: Stack}`` are two spellings of one contents, and one part;
        the intent keeps the ``(slot, Stack)`` pairs in slot order."""
        listed = Part.chest(AT, front="north",
                            items=[None, Stack(stock.HELD), None,
                                   Stack(stock.CARGO, 3)])
        mapped = Part.chest(AT, front="north",
                            items={3: Stack(stock.CARGO, 3),
                                   1: Stack(stock.HELD)})
        self.assertEqual(listed, mapped)
        self.assertEqual(hash(listed), hash(mapped))
        self.assertEqual(listed.intent["items"],
                         ((1, Stack(stock.HELD)), (3, Stack(stock.CARGO, 3))))
        self.assertEqual(listed.contents, mapped.contents)
        self.assertEqual(Part.hopper(AT, into="down", items=[]),
                         Part.hopper(AT, into="down"))
        self.assertNotEqual(Part.hopper(AT, into="down",
                                        items=[Stack(stock.HELD)]),
                            Part.hopper(AT, into="down",
                                        items={1: Stack(stock.HELD)}),
                            "the slot is what it holds")

    def test_what_a_part_holds_is_a_case_the_game_is_asked_about(self):
        """What each part that holds what a block holds writes at its
        defaults, for every value of its other intent arguments, and what
        each entity part puts in its cell, is by name a case of the
        contents corpus (``fixtures/contents_cases.py``): the values the
        probe gives the game, whose saves it vendors in
        ``fixtures/contents.json``, where each value's rendering is held to
        the game's own save case by case. A hopper is ``hopper.rest``, at
        TransferCooldown 0, never the fresh ``empty.hopper`` at -1; every
        other block is its kind's empty case, and a comparator at outputs 5
        and 15 the corpus's two; a frame on each side is that side's empty
        frame, a glow frame the empty glow frame, and each minecart its
        kind's empty case; and the frame and the hopper cart the corpus
        fills -- one ingot turned 3 on south, 64 ingots -- are what
        Part.frame and Part.cart write of them. Compared as values, by
        kind, side and canonical text: no text of this code stands here for
        the game's."""
        from fixtures import contents_cases
        corpus = {case.name: case.make()
                  for case in itertools.chain(
                      contents_cases.BLOCK_ENTITY_CASES,
                      contents_cases.ENTITY_CASES)}
        written = []
        for into in HOPPER_INTO:
            for enabled in FLAGS:
                written.append((Part.hopper(AT, into=into,
                                            enabled=enabled).contents,
                                "hopper.rest"))
        for kind in ("dropper", "dispenser"):
            for firing in SIX:
                for triggered in FLAGS:
                    written.append((getattr(Part, kind)(
                        AT, firing=firing, triggered=triggered).contents,
                        f"empty.{kind}"))
        for front in SIDES:
            written.append((Part.chest(AT, front=front).contents,
                            "empty.chest"))
            for kind in FURNACE_KINDS:
                written.append((Part.furnace(AT, front=front,
                                             kind=kind).contents,
                                f"empty.{kind}"))
            for output, name in ((0, "empty.comparator"),
                                 (5, "comparator.output_5"),
                                 (15, "comparator.output_15")):
                for mode in ("compare", "subtract"):
                    for powered in FLAGS:
                        written.append((Part.comparator(
                            AT, toward=front, mode=mode, powered=powered,
                            output=output).contents, name))
        for lid in SIX:
            written.append((Part.barrel(AT, lid=lid).contents,
                            "empty.barrel"))
        for on in SIX:
            written.append((Part.frame(AT, on=on).occupant,
                            f"frame.empty.{on}"))
        written += [
            (Part.frame(AT, on="north", glow=True).occupant,
             "glow_frame.empty"),
            (Part.cart(AT, kind="plain").occupant, "cart.plain"),
            (Part.cart(AT, kind="chest").occupant, "cart.chest_empty"),
            (Part.cart(AT, kind="hopper").occupant, "cart.hopper_empty"),
            (Part.frame(AT, on="south", item=Stack(stock.CARGO),
                        turns=3).occupant, "frame.item"),
            (Part.cart(AT, kind="hopper",
                       items=[Stack(stock.CARGO, 64)]).occupant,
             "cart.hopper_items"),
        ]
        named = {name for _, name in written} | {"empty.hopper"}
        self.assertEqual(sorted(named - set(corpus)), [],
                         "cases the parts write that the corpus lacks")
        for value, name in written:
            with self.subTest(case=name, value=value):
                self.assertEqual(value, corpus[name])
        self.assertNotEqual(Part.hopper(AT, into="down").contents,
                            corpus["empty.hopper"],
                            "the game's fresh hopper is at -1, a part's at 0")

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
        for part, *_ in itertools.chain(every_block_contents_part(),
                                        every_entity_part()):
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
    """Every refusal of every constructor, and every reason ``_plain``
    gives for what ``Part.block`` refuses, with the words each must
    name."""

    def assertRefused(self, kind, call, *fragments):
        with self.assertRaises(kind) as caught:
            call()
        for fragment in fragments:
            self.assertIn(fragment, str(caught.exception))
        return caught.exception

    def assertRefusedIn(self, kind, call, words):
        """Refused with exactly ``words``."""
        with self.assertRaises(kind) as caught:
            call()
        self.assertEqual(str(caught.exception), words)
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
                             c, block="minecraft:oak_pressure_plate"),
                         lambda c: Part.hopper(c, into="down"),
                         lambda c: Part.dropper(c, firing="up"),
                         lambda c: Part.dispenser(c, firing="up"),
                         lambda c: Part.chest(c, front="north"),
                         lambda c: Part.barrel(c, lid="up"),
                         lambda c: Part.furnace(c, front="north"),
                         lambda c: Part.comparator(c, toward="east"),
                         lambda c: Part.frame(c, on="north"),
                         lambda c: Part.cart(c, kind="plain"),
                         lambda c: Part.piston(c, pushing="up"),
                         lambda c: Part.slime(c),
                         lambda c: Part.honey(c),
                         lambda c: Part.observer(c, watching="up"),
                         lambda c: Part.detector(c),
                         lambda c: Part.trapdoor(
                             c, "minecraft:iron_trapdoor", against="north"),
                         lambda c: Part.water(c)):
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
            "hopper": lambda **k: Part.hopper(AT, into="down", **k),
            "dropper": lambda **k: Part.dropper(AT, firing="up", **k),
            "dispenser": lambda **k: Part.dispenser(AT, firing="up", **k),
            "chest": lambda **k: Part.chest(AT, front="north", **k),
            "barrel": lambda **k: Part.barrel(AT, lid="up", **k),
            "furnace": lambda **k: Part.furnace(AT, front="north", **k),
            "comparator": lambda **k: Part.comparator(AT, toward="east", **k),
            "frame": lambda **k: Part.frame(AT, on="north", **k),
            "cart": lambda **k: Part.cart(AT, kind="plain", **k),
            "piston": lambda **k: Part.piston(AT, pushing="up", **k),
            "slime": lambda **k: Part.slime(AT, **k),
            "honey": lambda **k: Part.honey(AT, **k),
            "observer": lambda **k: Part.observer(AT, watching="up", **k),
            "detector": lambda **k: Part.detector(AT, **k),
            "trapdoor": lambda **k: Part.trapdoor(
                AT, "minecraft:iron_trapdoor", against="north", **k),
            "water": lambda **k: Part.water(AT, **k),
            "lectern": lambda **k: Part.lectern(
                AT, contents=Contents.empty(LECTERN), reader="north", **k),
            "bulb": lambda **k: Part.bulb(AT, **k),
            "painting": lambda **k: Part.painting(AT, variant="kebab",
                                                  on="north", **k),
            "note": lambda **k: Part.note(AT, pitch=0, instrument="harp",
                                          **k),
            "crop": lambda **k: Part.crop(AT, "minecraft:nether_wart", **k),
            "rail": lambda **k: Part.rail(AT, ("east", "west"), **k),
            "villager": lambda **k: Part.villager(AT, **k),
            "tnt": lambda **k: Part.tnt(AT, **k),
            "stream": lambda **k: Part.stream(AT, unit=UNIT, cell=(0, 1, 0),
                                              **k),
            "bubbles": lambda **k: Part.bubbles(AT, **k),
            "lava": lambda **k: Part.lava(AT, **k),
            "turf": lambda **k: Part.turf(AT, **k),
            "hive": lambda **k: Part.hive(AT, front="north", **k),
            "sapling": lambda **k: Part.sapling(AT, **k),
            "bed": lambda **k: Part.bed(AT, head="north", **k),
            "portal": lambda **k: Part.portal(AT, axis="x", **k),
        }
        intent = {"block": "casing=", "dust": "dot=", "repeater": "toward=",
                  "torch": "on=", "lever": "on=", "button": "on=",
                  "plate": "block=", "lamp": "lit=", "hopper": "into=",
                  "dropper": "firing=", "dispenser": "firing=",
                  "chest": "front=", "barrel": "lid=", "furnace": "front=",
                  "comparator": "toward=", "frame": "turns=",
                  "cart": "kind=", "piston": "pushing=",
                  "slime": "its cell alone", "honey": "its cell alone",
                  "observer": "watching=", "detector": "inverted=",
                  "trapdoor": "against=", "water": "its cell alone",
                  "lectern": "reader=", "bulb": "lit=",
                  "painting": "variant=", "note": "pitch=",
                  "crop": "age=", "rail": "kind=", "villager": "type=",
                  "tnt": "its cell alone", "stream": "unit=",
                  "bubbles": "drag=", "lava": "its cell alone",
                  "turf": "its cell alone", "hive": "front=",
                  "sapling": "tree=", "bed": "head=",
                  "portal": "axis="}
        self.assertEqual(set(calls), set(PART_KINDS) - {"found"})
        for kind, call in calls.items():
            for raw in ("facing", "face", "axis", "rotation", "orientation",
                        "shape", "half", "hinge", "type", "attachment",
                        "north", "south", "east", "west", "up", "down"):
                if (kind, raw) in (("villager", "type"), ("bed", "half"),
                                   ("portal", "axis")):
                    # The game's own word for a villager's type, and for
                    # the way a portal's sheet runs, is the intent argument
                    # it is, and so is which half of a bed a part is: what
                    # each refuses is a value.
                    continue
                with self.subTest(kind=kind, raw=raw):
                    self.assertRefused(TypeError,
                                       lambda: call(**{raw: "north"}),
                                       f"Part.{kind} takes", intent[kind],
                                       f"no {raw}=")
            # Any other word is the same refusal, naming the arguments --
            # or, for a part that takes its cell alone, saying so.
            self.assertRefused(TypeError, lambda: call(delays=2),
                               f"Part.{kind} takes", "no delays=",
                               f"Part.{kind}'s one argument is its cell"
                               if kind in ("slime", "honey", "water", "tnt",
                                           "lava", "turf")
                               else f"Part.{kind}'s arguments are")

    def test_a_repeaters_raw_facing_is_named_for_what_it_is(self):
        self.assertRefused(TypeError,
                           lambda: Part.repeater(AT, toward="east",
                                                 facing="west"),
                           "Part.repeater takes toward=, the side its signal "
                           "leaves by, and no facing=: a repeater's facing "
                           "is its input side in the game, which a facing "
                           "given by hand gets backwards")

    def test_the_new_parts_raw_keywords_are_named_for_what_they_are(self):
        """A frame's ``facing=`` and ``rotation=`` -- the game's words for
        which way it faces and a sign's or a banner's turn -- name both
        ``on=`` and ``turns=``; a chest's ``type=`` says a part writes a
        single chest; a comparator's ``facing=`` is its input side, as a
        repeater's is; and a barrel's ``open=``, a furnace's ``lit=`` and a
        chest's ``waterlogged=``, no arguments of theirs, name the ones
        that are."""
        for raw in ("facing", "rotation"):
            self.assertRefused(TypeError,
                               lambda: Part.frame(AT, on="north",
                                                  **{raw: 3}),
                               "Part.frame takes on=, the block it hangs on, "
                               "and turns=, the eighth turns of what it "
                               f"holds, and no {raw}=: an item frame faces "
                               "away from the block it hangs on")
        self.assertRefused(TypeError,
                           lambda: Part.frame(AT, on="north", count=1),
                           "Part.frame's arguments are on=, item=, turns= "
                           "and glow=")
        self.assertRefused(TypeError,
                           lambda: Part.chest(AT, front="north", type="left"),
                           "no type=", "a part writes a single chest, dry")
        self.assertRefused(TypeError,
                           lambda: Part.comparator(AT, toward="east",
                                                   facing="west"),
                           "Part.comparator takes toward=, the side its "
                           "signal leaves by, and no facing=: a comparator's "
                           "facing is its input side in the game")
        for call, words in (
                (lambda: Part.barrel(AT, lid="up", open=True),
                 "Part.barrel's arguments are lid= and items="),
                (lambda: Part.furnace(AT, front="north", lit=True),
                 "Part.furnace's arguments are front=, kind= and items="),
                (lambda: Part.chest(AT, front="north", waterlogged=True),
                 "Part.chest's arguments are front= and items="),
                (lambda: Part.hopper(AT, into="down", cooldown=0),
                 "Part.hopper's arguments are into=, items= and enabled="),
                (lambda: Part.cart(AT, kind="hopper", enabled=False),
                 "Part.cart's arguments are kind= and items=")):
            self.assertRefused(TypeError, call, words)

    def test_a_pistons_slimes_and_honeys_words(self):
        """Phase 3's three constructors' refusals, each in its words,
        written out: ``pushing=`` left out; a raw facing, named for what a
        piston's facing is, and any other word naming the arguments; no
        ``extended=``, since a piston is written retracted; a side that is
        none of the six; a sticky flag that is no flag; and a slime or a
        honey block given a facing, which has no side to aim."""
        self.assertRefusedIn(
            TypeError, lambda: Part.piston(AT),
            "Part.piston needs pushing=, the side its arm pushes out of")
        self.assertRefusedIn(
            TypeError, lambda: Part.piston(AT, pushing="up", facing="up"),
            "Part.piston takes pushing=, the side its arm pushes out of, and "
            "no facing=: a piston's facing is the side its arm pushes out "
            "of, which pushing= names")
        self.assertRefusedIn(
            TypeError, lambda: Part.piston(AT, pushing="up", toward="up"),
            "Part.piston takes pushing=, the side its arm pushes out of, and "
            "no toward=: Part.piston's arguments are pushing= and sticky=")
        for given in ({"extended": False}, {"extended": True},
                      {"extended": True, "facing": "up"}):
            self.assertRefusedIn(
                TypeError, lambda: Part.piston(AT, pushing="up", **given),
                "Part.piston takes no extended=: a piston is written "
                "retracted, at rest, and its arm comes out when it is "
                "powered")
        for pushing in ("forward", "Up", 0, None):
            self.assertRefusedIn(
                NBTError, lambda: Part.piston(AT, pushing=pushing),
                f"Part.piston's pushing is one of down, up, north, south, "
                f"east, west -- the side its arm pushes out of -- not "
                f"{pushing!r}")
        for sticky in (1, 0, "true", None):
            self.assertRefusedIn(
                NBTError,
                lambda: Part.piston(AT, pushing="up", sticky=sticky),
                f"sticky must be True or False, got {sticky!r}")
        for kind, noun in (("slime", "slime block"),
                           ("honey", "honey block")):
            make = getattr(Part, kind)
            self.assertRefusedIn(
                TypeError, lambda: make(AT, facing="up"),
                f"Part.{kind} takes its cell alone, and no facing=: a {noun} "
                f"has no side to aim")
            self.assertRefusedIn(
                TypeError, lambda: make(AT, sticky=True),
                f"Part.{kind} takes its cell alone, and no sticky=: "
                f"Part.{kind}'s one argument is its cell")
            with self.assertRaises(TypeError):
                make(AT, "minecraft:slime_block")

    def test_an_observers_and_a_detectors_words(self):
        """Group 1's two parts' refusals, written out: ``watching=`` left
        out; a raw facing, named for what an observer's facing is, and any
        other word naming the arguments; no ``powered=``, since an observer
        is written unpowered; a side that is none of the six; a detector's
        flag that is no flag and a power outside 0 to 15."""
        self.assertRefusedIn(
            TypeError, lambda: Part.observer(AT),
            "Part.observer needs watching=, the side it watches")
        self.assertRefusedIn(
            TypeError, lambda: Part.observer(AT, watching="up", facing="up"),
            "Part.observer takes watching=, the side it watches, and no "
            "facing=: an observer's facing is the side it watches, and its "
            "signal leaves by the side opposite, which a facing given by "
            "hand gets backwards")
        self.assertRefusedIn(
            TypeError, lambda: Part.observer(AT, watching="up", toward="up"),
            "Part.observer takes watching=, the side it watches, and no "
            "toward=: Part.observer's arguments are watching=")
        for given in ({"powered": False}, {"powered": True}):
            self.assertRefusedIn(
                TypeError, lambda: Part.observer(AT, watching="up", **given),
                "Part.observer takes no powered=: an observer is written "
                "unpowered, and one written into a chunk powered with no "
                "tick scheduled is never cleared, since only its own tick or "
                "the game's own placement clears it")
        for watching in ("forward", "Up", 0, None):
            self.assertRefusedIn(
                NBTError, lambda: Part.observer(AT, watching=watching),
                f"Part.observer's watching is one of down, up, north, south, "
                f"east, west -- the side it watches -- not {watching!r}")
        self.assertRefusedIn(
            TypeError, lambda: Part.detector(AT, facing="up"),
            "Part.detector takes inverted= and power=, its rest value, and no "
            "facing=: a daylight detector has no side to aim")
        self.assertRefusedIn(
            TypeError, lambda: Part.detector(AT, lit=True),
            "Part.detector takes inverted= and power=, its rest value, and no "
            "lit=: Part.detector's arguments are inverted= and power=")
        for inverted in (1, "true", None):
            self.assertRefusedIn(
                NBTError, lambda: Part.detector(AT, inverted=inverted),
                f"inverted must be True or False, got {inverted!r}")
        for power in (-1, 16, True, 3.0, "3", None):
            self.assertRefusedIn(
                NBTError, lambda: Part.detector(AT, power=power),
                f"a daylight detector's power is its rest signal, 0 to 15, "
                f"not {power!r}")

    def test_a_trapdoors_words(self):
        """Group 2's part's refusals, written out: the block or
        ``against=`` left out; a raw facing or half, named for what a
        trapdoor's facing is, and any other word naming the arguments; no
        ``open=``, ``powered=`` or ``waterlogged=``, since a trapdoor is
        written shut, unpowered and dry; a side that is none of the four; a
        ``top`` that is no flag; a block naming what the part sets; a block
        that is no trapdoor; and each copper trapdoor not waxed, turned
        away by its own class, saying why and naming its waxed form."""
        iron = "minecraft:iron_trapdoor"
        self.assertRefusedIn(
            TypeError, lambda: Part.trapdoor(AT, against="north"),
            "Part.trapdoor needs the trapdoor it writes: "
            "Part.trapdoor(at, block, against=...)")
        self.assertRefusedIn(
            TypeError, lambda: Part.trapdoor(AT, iron),
            "Part.trapdoor needs against=, the side its open panel stands "
            "against")
        for raw in ("facing", "half"):
            self.assertRefusedIn(
                TypeError,
                lambda: Part.trapdoor(AT, iron, against="north",
                                      **{raw: "top"}),
                f"Part.trapdoor takes the block, against=, the side its open "
                f"panel stands against, and top=, and no {raw}=: a "
                f"trapdoor's facing is the side opposite the one its open "
                f"panel stands against, which a facing given by hand gets "
                f"backwards, and its half is top=")
        self.assertRefusedIn(
            TypeError,
            lambda: Part.trapdoor(AT, iron, against="north", toward="up"),
            "Part.trapdoor takes the block, against=, the side its open "
            "panel stands against, and top=, and no toward=: "
            "Part.trapdoor's arguments are the block, against= and top=")
        for given, named in (({"open": True}, "open="),
                             ({"powered": False}, "powered="),
                             ({"waterlogged": False}, "waterlogged="),
                             ({"open": False, "powered": True},
                              "open= or powered=")):
            self.assertRefusedIn(
                TypeError,
                lambda: Part.trapdoor(AT, iron, against="north", **given),
                f"Part.trapdoor takes no {named}: a trapdoor is written "
                f"shut, unpowered and dry, at rest, and the game opens it "
                f"when it is powered")
        for against in ("up", "down", "North", 0, None):
            self.assertRefusedIn(
                NBTError, lambda: Part.trapdoor(AT, iron, against=against),
                f"Part.trapdoor's against is one of north, south, east, "
                f"west -- the side its open panel stands against -- not "
                f"{against!r}")
        for top in (1, "true", None):
            self.assertRefusedIn(
                NBTError,
                lambda: Part.trapdoor(AT, iron, against="north", top=top),
                f"top must be True or False, got {top!r}")
        for block in ("minecraft:iron_trapdoor[facing=east]",
                      "minecraft:iron_trapdoor[half=top]",
                      "minecraft:oak_trapdoor[open=true]",
                      "minecraft:oak_trapdoor[powered=false]",
                      "minecraft:oak_trapdoor[waterlogged=true]"):
            self.assertRefused(
                NBTError,
                lambda: Part.trapdoor(AT, block, against="north"),
                f"Part.trapdoor's block {block} names",
                "which the part sets: against= and top= say where it "
                "stands, and a trapdoor is written shut, unpowered and dry")
        for block in ("minecraft:stone", "minecraft:oak_door",
                      "minecraft:iron_bars", "minecraft:oak_fence_gate"):
            self.assertRefusedIn(
                NBTError, lambda: Part.trapdoor(AT, block, against="north"),
                f"Part.trapdoor's block is a trapdoor, and {block} is not "
                f"one")
        self.assertRefused(IllegalBlock,
                           lambda: Part.trapdoor(AT, "minecraft:trapdoor",
                                                 against="north"))
        self.assertRefused(TypeError,
                           lambda: Part.trapdoor(AT, FROM_PALETTE,
                                                 against="north"),
                           "Part.trapdoor's block is named at the call")
        self.assertEqual(WEATHERING_TRAPDOORS, [
            "minecraft:copper_trapdoor", "minecraft:exposed_copper_trapdoor",
            "minecraft:oxidized_copper_trapdoor",
            "minecraft:weathered_copper_trapdoor"])
        for block in WEATHERING_TRAPDOORS:
            for top in FLAGS:
                self.assertRefusedIn(
                    NBTError,
                    lambda: Part.trapdoor(AT, block, against="west", top=top),
                    f"Part.trapdoor's block is a trapdoor whose own class is "
                    f"TrapDoorBlock, and {block} is not one: "
                    f"{weathering_words(block)}")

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
                (lambda: Part.block(AT), "Part.block needs the block"),
                (lambda: Part.hopper(AT),
                 "Part.hopper needs into=, the side it sends items to"),
                (lambda: Part.dropper(AT),
                 "Part.dropper needs firing=, the side it fires out of"),
                (lambda: Part.dispenser(AT),
                 "Part.dispenser needs firing=, the side it fires out of"),
                (lambda: Part.chest(AT),
                 "Part.chest needs front=, the side its front faces"),
                (lambda: Part.barrel(AT),
                 "Part.barrel needs lid=, the side its lid is on"),
                (lambda: Part.furnace(AT),
                 "Part.furnace needs front=, the side its front faces"),
                (lambda: Part.comparator(AT),
                 "Part.comparator needs toward=, the side its signal leaves "
                 "by"),
                (lambda: Part.frame(AT),
                 "Part.frame needs on=, the block it hangs on"),
                (lambda: Part.cart(AT),
                 "Part.cart needs kind=, which minecart it is: plain, chest "
                 "or hopper"),
                (lambda: Part.piston(AT),
                 "Part.piston needs pushing=, the side its arm pushes out "
                 "of"),
                (lambda: Part.observer(AT),
                 "Part.observer needs watching=, the side it watches"),
                (lambda: Part.trapdoor(AT, "minecraft:iron_trapdoor"),
                 "Part.trapdoor needs against=, the side its open panel "
                 "stands against"),
                (lambda: Part.trapdoor(AT, against="north"),
                 "Part.trapdoor needs the trapdoor it writes")):
            self.assertRefused(TypeError, call, words)

    def test_each_new_parts_word_outside_its_list(self):
        """The refusals of the new constructors' words, each in its
        words, written out."""
        self.assertRefusedIn(
            NBTError, lambda: Part.hopper(AT, into="up"),
            "a hopper sends items down or to one side -- into= is down, "
            "north, south, east or west -- and never up: the game's hopper "
            "has no facing up, and a dropper firing up lifts items, not "
            "'up'")
        for into in ("aside", "Down", 4, None):
            self.assertRefusedIn(
                NBTError, lambda: Part.hopper(AT, into=into),
                f"Part.hopper's into is one of down, north, south, east, "
                f"west -- the side it sends items to -- not {into!r}")
        for kind in ("dropper", "dispenser"):
            for firing in ("aside", "Up", 0, None):
                self.assertRefusedIn(
                    NBTError,
                    lambda: getattr(Part, kind)(AT, firing=firing),
                    f"Part.{kind}'s firing is one of down, up, north, south, "
                    f"east, west -- the side it fires out of -- not "
                    f"{firing!r}")
        for front in ("up", "down", "aside", None):
            self.assertRefusedIn(
                NBTError, lambda: Part.chest(AT, front=front),
                f"Part.chest's front is one of north, south, east, west -- "
                f"the side its front faces -- not {front!r}")
            self.assertRefusedIn(
                NBTError, lambda: Part.furnace(AT, front=front),
                f"Part.furnace's front is one of north, south, east, west "
                f"-- the side its front faces -- not {front!r}")
        for lid in ("aside", "North", None):
            self.assertRefusedIn(
                NBTError, lambda: Part.barrel(AT, lid=lid),
                f"Part.barrel's lid is one of down, up, north, south, east, "
                f"west -- the side its lid is on -- not {lid!r}")
        for toward in ("up", "down", "aside", None):
            self.assertRefusedIn(
                NBTError, lambda: Part.comparator(AT, toward=toward),
                f"Part.comparator's toward is one of north, south, east, "
                f"west -- the side its signal leaves by -- not {toward!r}")
        for kind in ("kiln", "minecraft:smoker", "Furnace", None):
            self.assertRefusedIn(
                NBTError, lambda: Part.furnace(AT, front="north", kind=kind),
                f"Part.furnace's kind is furnace, smoker or blast_furnace, "
                f"not {kind!r}")
        for mode in ("add", "Compare", None):
            self.assertRefusedIn(
                NBTError,
                lambda: Part.comparator(AT, toward="east", mode=mode),
                f"a comparator's mode is compare or subtract, not {mode!r}")
        for output in (16, -1, True, 1.0, "3", None):
            self.assertRefusedIn(
                NBTError,
                lambda: Part.comparator(AT, toward="east", output=output),
                f"a comparator's output is its rest signal, 0 to 15, not "
                f"{output!r}")
        for on in ("aside", "North", 2, None):
            self.assertRefusedIn(
                NBTError, lambda: Part.frame(AT, on=on),
                f"an item frame hangs on the block below it, above it or "
                f"beside it, so on= is down, up, north, south, east or west, "
                f"not {on!r}")
        for turns in (8, -1, True, 1.0, "3"):
            self.assertRefusedIn(
                NBTError, lambda: Part.frame(AT, on="north", turns=turns),
                f"an item frame's turns are 0 to 7, eighth turns of what it "
                f"holds, not {turns!r}")
        self.assertRefusedIn(
            TypeError, lambda: Part.frame(AT, on="north", item=stock.FRAMED),
            f"Part.frame's item is a Stack or None, not {stock.FRAMED!r}: "
            f"pass Stack({stock.FRAMED!r})")
        self.assertRefusedIn(
            TypeError, lambda: Part.frame(AT, on="north", item=5),
            "Part.frame's item is a Stack or None, not 5")
        for kind in ("tnt", "minecart", "furnace", "Plain", None):
            self.assertRefusedIn(
                NBTError, lambda: Part.cart(AT, kind=kind),
                f"Part.cart's kind is plain, chest or hopper, not {kind!r}: "
                f"no rule here builds a TNT cart -- a bomber carries a TNT "
                f"block, Part.tnt -- and a furnace cart moves itself (M4)")
        for items in ([Stack(stock.CARGO)], {0: Stack(stock.CARGO)}):
            self.assertRefusedIn(
                NBTError, lambda: Part.cart(AT, kind="plain", items=items),
                "a plain minecart holds nothing: items= is for a chest or a "
                "hopper cart")
        # Nothing in it is no item in it.
        self.assertEqual(Part.cart(AT, kind="plain", items=[None]),
                         Part.cart(AT, kind="plain"))

    def test_what_a_contents_value_refuses_it_refuses_in_its_words(self):
        """Items are what a container takes: what the contents value
        refuses -- items that are no Stack values or no list, tuple or
        mapping, a slot past the container, more stacks than slots, a
        frame's stack of more than one -- the part refuses in that value's
        own words, which name the container."""
        for call in (lambda: Part.hopper(AT, into="down", items="stone"),
                     lambda: Part.chest(AT, front="north",
                                        items=Stack(stock.HELD)),
                     lambda: Part.barrel(AT, lid="up", items=[stock.HELD]),
                     lambda: Part.cart(AT, kind="chest", items=5)):
            self.assertRefused(TypeError, call, "items are Stack values")
        self.assertRefused(NBTError,
                           lambda: Part.hopper(AT, into="down",
                                               items=[Stack(stock.HELD)] * 6),
                           "a hopper has 5 slots, and 6 stacks were given")
        self.assertRefused(NBTError,
                           lambda: Part.dropper(AT, firing="up",
                                                items={9: Stack(stock.HELD)}),
                           "a dropper has 9 slots, 0..8, not 9")
        self.assertRefused(NBTError,
                           lambda: Part.furnace(
                               AT, front="north",
                               items={3: Stack(stock.FUEL)}),
                           "a furnace has 3 slots")
        self.assertRefused(NBTError,
                           lambda: Part.cart(AT, kind="hopper",
                                             items={5: Stack(stock.HELD)}),
                           "a hopper minecart has 5 slots")
        self.assertRefused(NBTError,
                           lambda: Part.frame(AT, on="north",
                                              item=Stack(stock.FRAMED, 2)),
                           "an item frame holds one item, not 2")
        # An item the game lacks is refused where its stack is made, in the
        # item checks' words.
        self.assertRefused(IllegalItem,
                           lambda: Part.chest(AT, front="north",
                                              items=[Stack("iron_ingots")]),
                           "minecraft:iron_ingots")

    def test_a_new_parts_flag_is_true_or_false(self):
        for value in ("true", 1, 0, None):
            for flag, call in (
                    ("enabled", lambda v: Part.hopper(AT, into="down",
                                                      enabled=v)),
                    ("triggered", lambda v: Part.dropper(AT, firing="up",
                                                         triggered=v)),
                    ("triggered", lambda v: Part.dispenser(AT, firing="up",
                                                           triggered=v)),
                    ("powered", lambda v: Part.comparator(AT, toward="east",
                                                          powered=v)),
                    ("glow", lambda v: Part.frame(AT, on="north", glow=v))):
                self.assertRefusedIn(NBTError, lambda: call(value),
                                     f"{flag} must be True or False, got "
                                     f"{value!r}")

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
                if flag == "casing" and isinstance(value, str):
                    # A string is a casing role, refused by the roles' own
                    # words (RoleTests).
                    continue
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

    def test_part_block_sends_a_block_a_part_writes_to_that_part(self):
        """A block that keeps a block entity and that a part writes is
        refused naming the part, in the words written out here; a moving
        piston, a trapped chest and every other keeper in their own."""
        self.assertRefusedIn(
            NBTError, lambda: Part.block(AT, "minecraft:hopper"),
            "Part.block takes a plain block -- casing, a carrier, a floor, "
            "glass -- and minecraft:hopper is not one: use Part.hopper")
        for block, part in (
                ("minecraft:hopper[facing=east]", "hopper"),
                ("minecraft:dropper", "dropper"),
                ("minecraft:dispenser[facing=up]", "dispenser"),
                ("minecraft:chest", "chest"),
                ("minecraft:chest[type=left]", "chest"),
                ("minecraft:chest[waterlogged=true]", "chest"),
                ("minecraft:barrel[open=true]", "barrel"),
                ("minecraft:furnace", "furnace"),
                ("minecraft:smoker[lit=true]", "furnace"),
                ("minecraft:blast_furnace", "furnace"),
                ("minecraft:comparator", "comparator"),
                ("minecraft:daylight_detector", "detector"),
                ("minecraft:daylight_detector[inverted=true,power=9]",
                 "detector"),
                ("minecraft:lectern", "lectern"),
                ("minecraft:lectern[facing=east,has_book=true]", "lectern"),
                ("minecraft:beehive", "hive"),
                ("minecraft:beehive[honey_level=5]", "hive")):
            with self.subTest(block=block):
                self.assertRefusedIn(
                    NBTError, lambda: Part.block(AT, block),
                    f"Part.block takes a plain block -- casing, a carrier, a "
                    f"floor, glass -- and {block} is not one: use "
                    f"Part.{part}")
        for block, words in (
                ("minecraft:moving_piston", MOVING_PISTON_WORDS),
                ("minecraft:moving_piston[type=sticky]", MOVING_PISTON_WORDS),
                ("minecraft:trapped_chest", TRAPPED_CHEST_WORDS),
                ("minecraft:copper_chest", NO_PART_WORDS),
                ("minecraft:waxed_oxidized_copper_chest", NO_PART_WORDS),
                (BEE_NEST, BEE_NEST_WORDS),
                ("minecraft:bee_nest[honey_level=5]", BEE_NEST_WORDS),
                ("minecraft:jukebox", NO_PART_WORDS),
                ("minecraft:crafter", NO_PART_WORDS),
                ("minecraft:spawner", NO_PART_WORDS)):
            with self.subTest(block=block):
                self.assertRefusedIn(
                    NBTError, lambda: Part.block(AT, block),
                    f"Part.block takes a plain block -- casing, a carrier, a "
                    f"floor, glass -- and {block} is not one: {words}")

    def test_part_block_refuses_every_reason_of_plain(self):
        rows = (
            ("minecraft:air", ("a cell kept empty is volume",)),
            ("minecraft:structure_void",
             ("a circuit leaves no cell to the world",)),
            ("minecraft:chest", ("use Part.chest",)),
            ("minecraft:water", ("use Part.water",)),
            ("minecraft:water[level=0]", ("use Part.water",)),
            ("minecraft:water[level=3]", (FLOWING_WORDS,)),
            ("minecraft:water[level=8]", (FLOWING_WORDS,)),
            ("minecraft:lava", (LAVA_WORDS,)),
            ("minecraft:lava[level=4]", (LAVA_WORDS,)),
            ("minecraft:oak_stairs[waterlogged=true]",
             (wet_words("minecraft:oak_stairs"),)),
            ("minecraft:bubble_column", ("use Part.bubbles",)),
            ("minecraft:seagrass", (wet_words("minecraft:seagrass"),)),
            ("minecraft:repeater", ("use Part.repeater",)),
            ("minecraft:comparator", ("use Part.comparator",)),
            ("minecraft:moving_piston", (MOVING_PISTON_WORDS,)),
            ("minecraft:oak_door", ("a block that reads a signal is a part "
                                    "with a rest rule; none for it yet",
                                    "phase M1")),
            ("minecraft:observer", ("use Part.observer",)),
            ("minecraft:observer[powered=true]", ("use Part.observer",)),
            ("minecraft:note_block", ("use Part.note",)),
            ("minecraft:note_block[instrument=zombie,powered=true]",
             ("use Part.note",)),
            ("minecraft:iron_trapdoor", ("use Part.trapdoor",)),
            ("minecraft:oak_trapdoor[open=true,powered=true]",
             ("use Part.trapdoor",)),
            ("minecraft:copper_trapdoor",
             (weathering_words("minecraft:copper_trapdoor"),)),
            ("minecraft:oxidized_copper_trapdoor[half=top]",
             (weathering_words("minecraft:oxidized_copper_trapdoor"),)),
            ("minecraft:lightning_rod", ("a signal source with a facing is "
                                         "named by intent; not a part yet",)),
            ("minecraft:daylight_detector", ("use Part.detector",)),
            ("minecraft:target[power=15]",
             ("a target's power is what a hit leaves it, and with no "
              "scheduled tick it stays powered: write it at power 0",)),
            ("minecraft:target[power=1]", ("write it at power 0",)),
            ("minecraft:slime_block", ("use Part.slime",)),
            ("minecraft:honey_block", ("use Part.honey",)),
            ("minecraft:piston", ("use Part.piston",)),
            ("minecraft:piston_head", ("a piston's arm stands only while its "
                                       "piston is out, and a part writes a "
                                       "piston retracted",)),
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
        # Each phase-1 part _plain sends a block to, by name.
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
        # Phase 3's parts, by name: a retracted piston of either kind, a
        # slime block and a honey block, in the words written out here.
        for block, part in (("minecraft:piston", "piston"),
                            ("minecraft:sticky_piston[facing=up]", "piston"),
                            ("minecraft:slime_block", "slime"),
                            ("minecraft:honey_block", "honey")):
            self.assertRefusedIn(
                NBTError, lambda: Part.block(AT, block),
                f"Part.block takes a plain block -- casing, a carrier, a "
                f"floor, glass -- and {block} is not one: use Part.{part}")
        # A piston with its arm out, of either kind, is told first why
        # Part.piston writes it otherwise.
        for block in ("minecraft:piston[extended=true]",
                      "minecraft:sticky_piston[extended=true,facing=up]"):
            self.assertRefusedIn(
                NBTError, lambda: Part.block(AT, block),
                f"Part.block takes a plain block -- casing, a carrier, a "
                f"floor, glass -- and {block} is not one: a part writes a "
                f"piston retracted, and its arm comes out when it is "
                f"powered: use Part.piston")
        self.assertRefusedIn(
            NBTError,
            lambda: Part.block(AT, "minecraft:piston_head[facing=up]"),
            "Part.block takes a plain block -- casing, a carrier, a floor, "
            "glass -- and minecraft:piston_head[facing=up] is not one: a "
            "piston's arm stands only while its piston is out, and a part "
            "writes a piston retracted")
        # A plain and a powered rail have their part since group 10, and
        # no rule here builds the other two yet.
        for block in ("minecraft:rail", "minecraft:powered_rail",
                      "minecraft:rail[shape=north_east]",
                      "minecraft:powered_rail[powered=true]"):
            self.assertRefused(NBTError, lambda: Part.block(AT, block),
                               "use Part.rail")
        for block in ("minecraft:activator_rail", "minecraft:detector_rail"):
            self.assertRefused(NBTError, lambda: Part.block(AT, block),
                               "reads a signal", "no rule here builds an "
                               "activator or a detector rail yet",
                               "Part.rail lays a plain or a powered rail")
        # TNT has its part since group 11, sent to it by its class.
        for block in ("minecraft:tnt", "minecraft:tnt[unstable=true]"):
            self.assertRefusedIn(
                NBTError, lambda: Part.block(AT, block),
                f"Part.block takes a plain block -- casing, a carrier, a "
                f"floor, glass -- and {block} is not one: use Part.tnt")
        # And the readers a later phase brings a part for.
        for block, words in (("minecraft:oak_door", "doors and gates, "
                              "phase M1"),
                             ("minecraft:oak_fence_gate", "doors and gates, "
                              "phase M1")):
            self.assertRefused(NBTError, lambda: Part.block(AT, block),
                               "reads a signal", words)
        # A copper bulb's part has come: a waxed one is sent to it, and one
        # that is not waxed is told its waxed form.
        for block in BULBS:
            self.assertRefusedIn(
                NBTError, lambda: Part.block(AT, block),
                f"Part.block takes a plain block -- casing, a carrier, a "
                f"floor, glass -- and {block} is not one: use Part.bulb")
        for block in WEATHERING_BULBS:
            self.assertRefusedIn(
                NBTError, lambda: Part.block(AT, block),
                f"Part.block takes a plain block -- casing, a carrier, a "
                f"floor, glass -- and {block} is not one: "
                f"{weathering_bulb_words(block)}")
        self.assertRefused(NBTError,
                           lambda: Part.block(AT, "minecraft:big_dripleaf"),
                           "reads a signal is a part with a rest rule; none "
                           "for it yet")
        for block in ("minecraft:lightning_rod", "minecraft:tripwire_hook"):
            self.assertRefused(NBTError, lambda: Part.block(AT, block),
                               "a signal source with a facing")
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
    """Whether ``_plain``'s reasons refuse the bare state of ``name``,
    decided here from the generated facts and the derived properties
    alone."""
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
        or facts.sticky
        or name in CROP_AGES
        or name in SAPLING_IDS)


#: ``_plain``'s fifth reason: the classes a phase-1, a phase-3, a group-1 or
#: a group-2 part writes, anywhere in a block's chain -- a piston of either
#: kind, slime and honey being phase 3's, the observer group 1's and the
#: trapdoor group 2's (a copper trapdoor not waxed turned away first,
#: by its own class) -- and a later group's: the bulb group 5's, the note
#: block group 8's, TNT group 11's and a bed and a portal group 17's.
PART_CLASSES = {"RedstoneWireBlock", "RepeaterBlock", "RedstoneTorchBlock",
                "RedstoneWallTorchBlock", "LeverBlock", "ButtonBlock",
                "BasePressurePlateBlock", "RedstoneLampBlock",
                "PistonBaseBlock", "SlimeBlock", "HoneyBlock",
                "ObserverBlock", "TrapDoorBlock", "CopperBulbBlock",
                "NoteBlock", "TntBlock", "AbstractBedBlock",
                "NetherPortalBlock"}
#: With its third and tenth: the comparator's class, and a piston arm's.
PLAIN_REFUSED_CLASSES = PART_CLASSES | {"ComparatorBlock", "PistonHeadBlock"}


class PlainTests(unittest.TestCase):
    """``Part.block`` takes exactly the blocks none of ``_plain``'s reasons
    applies to, over every block the game has, and says the first that
    does: a block that keeps a block entity is sent to the part that writes
    it, by its own class, or refused as a moving piston, a trapped chest or
    a block no part writes yet."""

    def test_a_default_state_is_plain_exactly_when_no_reason_applies(self):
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

    def test_each_reason_is_the_first_that_applies(self):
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
            elif "MovingPistonBlock" in classes:
                want = MOVING_PISTON_WORDS
            elif block_entity_of(name) is not None:
                if classes[0] == "TrappedChestBlock":
                    want = TRAPPED_CHEST_WORDS
                elif name == BEE_NEST:
                    want = BEE_NEST_WORDS
                elif classes[0] in CONTENTS_CLASSES:
                    want = f"use Part.{CONTENTS_CLASSES[classes[0]]}"
                else:
                    want = NO_PART_WORDS
                if said != want:
                    wrong.append(f"{name}: {said!r} wants {want!r}")
                continue
            elif holds_fluid(name):
                if name == "minecraft:water":
                    want = "use Part.water"
                elif name == "minecraft:bubble_column":
                    want = "use Part.bubbles"
                elif name == "minecraft:lava":
                    want = LAVA_WORDS
                else:
                    want = wet_words(name)
                if said != want:
                    wrong.append(f"{name}: {said!r} wants {want!r}")
                continue
            elif classes[0] == "WeatheringCopperTrapDoorBlock":
                want = weathering_words(name)
            elif classes[0] == "WeatheringCopperBulbBlock":
                want = weathering_bulb_words(name)
            elif name in CROP_AGES or name in SAPLING_IDS:
                want = ("use Part.crop" if name in CROP_AGES
                        else "use Part.sapling")
                if said != want:
                    wrong.append(f"{name}: {said!r} wants {want!r}")
                continue
            elif name in ("minecraft:rail", "minecraft:powered_rail"):
                want = "use Part.rail"
                if said != want:
                    wrong.append(f"{name}: {said!r} wants {want!r}")
                continue
            elif name in ("minecraft:activator_rail",
                          "minecraft:detector_rail"):
                want = ("a block that reads a signal is a part with a rest "
                        "rule; none for it yet: no rule here builds an "
                        "activator or a detector rail yet, and Part.rail "
                        "lays a plain or a powered rail")
                if said != want:
                    wrong.append(f"{name}: {said!r} wants {want!r}")
                continue
            elif set(classes) & PART_CLASSES:
                want = "use Part."
            elif family_of(name) is not None:
                want = "a block that reads a signal"
            elif mechanics(name).source:
                want = "a signal source with a facing"
            elif mechanics(name).sticky:
                want = "a sticky block drags what stands beside it"
            else:
                want = "a piston's arm stands only while its piston is out"
            if want not in said:
                wrong.append(f"{name}: {said!r} wants {want!r}")
        self.assertEqual(wrong, [])

    def test_the_classes_the_reasons_name_are_the_games(self):
        """A class no block of the game has any more is a reason that
        refuses nothing: stale, after a game update."""
        known = {simple for name in BLOCK_IDS for simple in classes_of(name)}
        named = (PLAIN_REFUSED_CLASSES | set(parts._PART_CLASSES)
                 | set(parts._CONTENTS_CLASSES)
                 | set(parts._READERS_PLANNED) | set(parts._SOURCES_PLANNED)
                 | {parts._MOVING_PISTON, parts._TRAPPED_CHEST,
                    parts._PISTON_HEAD, parts._PISTON_BASE, parts._TARGET,
                    parts._TRAPDOOR, parts._WEATHERING_TRAPDOOR,
                    parts._BULB_CLASS, parts._WEATHERING_BULB,
                    parts._BUBBLE_CLASS, parts._HIVE_CLASS})
        self.assertEqual(sorted(named - known), [])
        self.assertEqual(set(parts._PART_CLASSES), PART_CLASSES,
                         "the classes phase 1's, phase 3's, group 1's, "
                         "group 2's, group 5's, group 8's, group 11's and "
                         "group 17's parts write are _plain's fifth reason")
        self.assertNotIn("NoteBlock", parts._READERS_PLANNED,
                         "a note block's part has come")
        self.assertEqual(dict(parts._READERS_PLANNED),
                         {"DoorBlock": "doors and gates, phase M1",
                          "FenceGateBlock": "doors and gates, phase M1"},
                         "the readers a later phase still brings a part "
                         "for: the rails' row went when Part.rail came "
                         "(group 10), and TNT's when Part.tnt came (group "
                         "11)")
        self.assertNotIn("TntBlock", parts._READERS_PLANNED,
                         "TNT's part has come")
        self.assertEqual(dict(parts._RAIL_BLOCKS),
                         {"plain": "minecraft:rail",
                          "powered": "minecraft:powered_rail"})
        self.assertEqual(set(parts._RAILS_LATER.values()),
                         {"minecraft:activator_rail",
                          "minecraft:detector_rail"})
        self.assertEqual(
            {name for name in BLOCK_IDS
             if parts._BASE_RAIL in classes_of(name)},
            set(parts._RAIL_BLOCKS.values())
            | set(parts._RAILS_LATER.values()),
            "the four rails, each either Part.rail's or one no rule "
            "here builds yet")
        self.assertNotIn("CopperBulbBlock", parts._READERS_PLANNED,
                         "a copper bulb's part has come")
        self.assertEqual(parts._WEATHERING_BULB, "WeatheringCopperBulbBlock")
        self.assertEqual(parts._BULB_CLASS, "CopperBulbBlock")
        self.assertNotIn("TrapDoorBlock", parts._READERS_PLANNED,
                         "a trapdoor's part has come")
        self.assertEqual(parts._WEATHERING_TRAPDOOR,
                         "WeatheringCopperTrapDoorBlock")
        self.assertEqual(parts._TRAPDOOR, "TrapDoorBlock")
        self.assertEqual(dict(parts._SOURCES_PLANNED), {},
                         "the observer's part has come, and no other aimed "
                         "source has one planned")
        self.assertNotIn("PistonBaseBlock", parts._READERS_PLANNED,
                         "a piston's part has come")
        self.assertEqual(dict(parts._CONTENTS_CLASSES), CONTENTS_CLASSES,
                         "the contents parts' own classes, written out")
        self.assertEqual(sorted(set(parts._PART_CLASSES.values())
                                | set(parts._CONTENTS_CLASSES.values())),
                         sorted(set(PART_KINDS)
                                - {"block", "found", "frame", "cart",
                                   "painting", "water", "crop", "rail",
                                   "villager", "stream", "bubbles", "lava",
                                   "turf", "sapling"}),
                         "every part that writes a block is sent a block "
                         "by its class: still water is sent to Part.water "
                         "by its state, a source, which no class names, "
                         "a bubble column to Part.bubbles by its class "
                         "among the wet states, which come first, flowing "
                         "water to no part, since no state alone names a "
                         "stream's capture, "
                         "a crop to Part.crop by its id, since "
                         "CropBlock is the torchflower crop's class too, "
                         "and a birch sapling to Part.sapling by its id, "
                         "since SaplingBlock is every sapling's, "
                         "a rail to Part.rail by its id, since "
                         "PoweredRailBlock is the activator rail's class "
                         "too, lava to no part, Part.block refusing it and "
                         "naming Part.lava, and turf to no part, since a "
                         "grass block laid plain is a plain block")

    def test_a_contents_part_writes_exactly_the_blocks_sent_to_it(self):
        """Every block whose own class sends it to a contents part is a
        block that part writes, and keeps a block entity of the kind the
        part's contents are: so "use Part.chest" is never said of a block
        Part.chest cannot write. A copper chest's chain holds ChestBlock,
        and it is sent to no part, and so is a bee nest, whose own class is
        the beehive's."""
        written = {"hopper": {"minecraft:hopper"},
                   "dropper": {"minecraft:dropper"},
                   "dispenser": {"minecraft:dispenser"},
                   "chest": {"minecraft:chest"},
                   "barrel": {"minecraft:barrel"},
                   "furnace": {f"minecraft:{kind}" for kind in FURNACE_KINDS},
                   "comparator": {"minecraft:comparator"},
                   "detector": {DETECTOR},
                   "lectern": {LECTERN},
                   "hive": {"minecraft:beehive"}}
        sent: dict = {part: set() for part in written}
        for name in sorted(BLOCK_IDS):
            # A block of the game's plain Block class names no class.
            own = classes_of(name)[:1]
            part = CONTENTS_CLASSES.get(own[0]) if own else None
            if part is not None and name != BEE_NEST:
                sent[part].add(name)
                self.assertIsNotNone(block_entity_of(name), name)
        self.assertEqual(sent, written)
        for part, blocks in sorted(written.items()):
            for name in sorted(blocks):
                one = {"hopper": lambda: Part.hopper(AT, into="down"),
                       "dropper": lambda: Part.dropper(AT, firing="up"),
                       "dispenser": lambda: Part.dispenser(AT, firing="up"),
                       "chest": lambda: Part.chest(AT, front="north"),
                       "barrel": lambda: Part.barrel(AT, lid="up"),
                       "furnace": lambda: Part.furnace(
                           AT, front="north", kind=name.partition(":")[2]),
                       "comparator": lambda: Part.comparator(
                           AT, toward="east"),
                       "detector": lambda: Part.detector(AT),
                       "lectern": lambda: Part.lectern(
                           AT, contents=Contents.empty(LECTERN),
                           reader="north"),
                       "hive": lambda: Part.hive(AT, front="north")}[part]()
                self.assertEqual(one.cells[AT].name, name)
                self.assertEqual(one.contents.kind, block_entity_of(name)[0])
        # The copper chests by their class, never by a run of their names.
        coppers = sorted(name for name in BLOCK_IDS
                         if "CopperChestBlock" in classes_of(name))
        self.assertTrue(coppers)
        for name in coppers:
            self.assertIn("ChestBlock", classes_of(name))
            self.assertEqual(_plain(BlockState(name)), NO_PART_WORDS, name)

    def test_phase_3s_blocks_are_sent_to_their_parts_and_the_rest_named(self):
        """A piston of either kind, slime and honey are sent to the parts
        that write them, each in every state, a piston with its arm out told
        first that a part writes it retracted; the arm, which stands only
        while its piston is out, and the moving piston, a stroke in
        progress, are each refused in their own words; and the ninth
        reason, a sticky block no part writes, which no block of 26.3
        reaches, says so for slime once its part is taken away."""
        for name, part in (("minecraft:piston", "piston"),
                           ("minecraft:sticky_piston", "piston"),
                           ("minecraft:slime_block", "slime"),
                           ("minecraft:honey_block", "honey")):
            values = properties_of(name)
            keys = sorted(values)
            for combo in itertools.product(*(values[key] for key in keys)):
                state = BlockState(name, dict(zip(keys, combo)))
                words = f"use Part.{part}"
                if state.properties.get("extended") == "true":
                    words = ("a part writes a piston retracted, and its arm "
                             "comes out when it is powered: use Part.piston")
                self.assertEqual(_plain(state), words, state)
        arm = ("a piston's arm stands only while its piston is out, and a "
               "part writes a piston retracted")
        for facing in SIX:
            for kind in ("normal", "sticky"):
                state = BlockState("minecraft:piston_head", {
                    "facing": facing, "short": "false", "type": kind})
                self.assertEqual(_plain(state), arm, state)
                moving = BlockState("minecraft:moving_piston", {
                    "facing": facing, "type": kind})
                self.assertEqual(_plain(moving), MOVING_PISTON_WORDS, moving)
        self.assertEqual(
            sorted(name for name in BLOCK_IDS if mechanics(name).sticky),
            ["minecraft:honey_block", "minecraft:slime_block"],
            "26.3's sticky blocks are the two a part writes")
        less = {key: value for key, value in parts._PART_CLASSES.items()
                if key != "SlimeBlock"}
        with mock.patch.object(parts, "_PART_CLASSES", less):
            self.assertEqual(_plain(BlockState("minecraft:slime_block")),
                             "a sticky block drags what stands beside it, "
                             "and no part writes this one")

    def test_group_1s_blocks_are_sent_to_their_parts(self):
        """An observer, in every state, is sent to Part.observer, a powered
        one included, by its class; a daylight detector, inverted or not at
        every power, to Part.detector, by its own class, since its block
        keeps a block entity; and the two aimed signal sources left, a
        lightning rod and a tripwire hook, are still the seventh reason's,
        with no part planned."""
        for name, part in (("minecraft:observer", "observer"),
                           (DETECTOR, "detector")):
            values = properties_of(name)
            keys = sorted(values)
            states = [BlockState(name, dict(zip(keys, combo)))
                      for combo in itertools.product(*(values[key]
                                                       for key in keys))]
            self.assertEqual(len(states), 12 if part == "observer" else 32)
            for state in states:
                self.assertEqual(_plain(state), f"use Part.{part}", state)
        aimed = ("a signal source with a facing is named by intent; not a "
                 "part yet")
        for name in ("minecraft:lightning_rod", "minecraft:tripwire_hook"):
            self.assertEqual(_plain(BlockState(name)), aimed, name)
        less = {key: value for key, value in parts._PART_CLASSES.items()
                if key != "ObserverBlock"}
        with mock.patch.object(parts, "_PART_CLASSES", less):
            self.assertEqual(_plain(BlockState("minecraft:observer")), aimed,
                             "taken away, its part leaves the seventh reason")

    def test_group_2s_trapdoors_are_sent_to_their_part(self):
        """A trapdoor whose own class is TrapDoorBlock, in every dry state
        -- open, powered, either half, any facing -- is sent to
        Part.trapdoor by its class; a waterlogged one is the fourth
        reason's, as every wet state is; and a copper trapdoor not waxed
        is turned away in every dry state by its own class before the part
        is looked up through its chain, which holds TrapDoorBlock, so it is
        never sent to a part that would refuse it. Taken away, the
        trapdoor's part leaves the sixth reason with no part planned."""
        for name in TRAPDOORS + WEATHERING_TRAPDOORS:
            values = properties_of(name)
            keys = sorted(values)
            states = [BlockState(name, dict(zip(keys, combo)))
                      for combo in itertools.product(*(values[key]
                                                       for key in keys))]
            self.assertEqual(len(states), 64)
            for state in states:
                if state.properties["waterlogged"] == "true":
                    want = wet_words(name)
                elif name in WEATHERING_TRAPDOORS:
                    want = weathering_words(name)
                else:
                    want = "use Part.trapdoor"
                self.assertEqual(_plain(state), want, state)
        less = {key: value for key, value in parts._PART_CLASSES.items()
                if key != "TrapDoorBlock"}
        with mock.patch.object(parts, "_PART_CLASSES", less):
            self.assertEqual(_plain(BlockState("minecraft:iron_trapdoor")),
                             "a block that reads a signal is a part with a "
                             "rest rule; none for it yet")
            self.assertEqual(_plain(BlockState("minecraft:copper_trapdoor")),
                             weathering_words("minecraft:copper_trapdoor"),
                             "turned away by its own class all the same")
        # The own-class gate, not the chain, is what turns them away.
        with mock.patch.object(parts, "_WEATHERING_TRAPDOOR", "NoSuchBlock"):
            self.assertEqual(_plain(BlockState("minecraft:copper_trapdoor")),
                             "use Part.trapdoor")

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
    """What a phase-1 part gives off, written out from its intent:
    ``(source, weak toward, strong toward, footing, joins)`` of its powered
    or lit state."""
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
    """What each phase-1 part gives off, per constructor and intent,
    against the generated facts; and the same check with the intent
    reversed fails, so the check is one that can fail."""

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

    def test_an_observer_and_a_detector_give_off_what_their_intent_says(self):
        """Against the generated facts, written out from the game's words:
        an observer gives nothing at rest and, powered, 15 weak and strong
        out of the side opposite the one it watches alone, stands on
        nothing, and is joined by dust only there, so only where it watches
        a compass side; a detector gives its power weak to all six sides
        and nothing strong, stands on nothing, and is joined by dust on all
        four. The same check with the watched side reversed, or another
        power, fails."""
        none = frozenset()
        for part, _, _ in every_sensor_part():
            state = part.cells[AT]
            with self.subTest(part=part):
                if part.kind == "observer":
                    d = part.intent["watching"]
                    rest = _found_facts(state)
                    self.assertEqual(rest, (True, none, none, (),
                                            frozenset({d}) & set(SIDES)))
                    worked = _found_facts(state.with_properties(
                        powered="true"))

                    def want(side):
                        back = frozenset({OPPOSITE6[side]})
                        return (True, back, back, (),
                                frozenset({side}) & set(SIDES))
                    self.assertEqual(worked, want(d))
                    self.assertNotEqual(worked, want(OPPOSITE6[d]),
                                        "the twin of the check must fail")
                else:
                    power = part.intent["power"]
                    found = mechanics(state.name, state.properties)
                    self.assertEqual(found.weak, (power,) * 6)
                    self.assertEqual(found.strong, (0,) * 6)
                    self.assertNotEqual(found.weak, ((power + 1) % 16,) * 6)
                    self.assertEqual(
                        _found_facts(state),
                        (True, frozenset(SIX) if power else none, none, (),
                         frozenset(SIDES)))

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


#: The eight frames the commutation test places a part by, each at one
#: origin off the axes: the four facings, each mirrored or not.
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
    """Every part :func:`every_part`, :func:`every_block_contents_part` and
    :func:`every_entity_part` make -- every constructor and every intent
    value, every button and every plate the game has among them -- and a
    plain block of each way a state can point, casing and not."""
    for part, _ in every_part():
        yield part
    for part, _, _ in every_block_contents_part():
        yield part
    for part, _ in every_entity_part():
        yield part
    for part, _ in every_motion_part():
        yield part
    for part, _, _ in every_sensor_part():
        yield part
    for part, _ in every_trapdoor_part():
        yield part
    for part, _ in every_water_part():
        yield part
    for part, _, _ in every_group5_part():
        yield part
    for part, _ in every_painting_part():
        yield part
    for part, _ in every_note_part():
        yield part
    for part, _ in every_crop_part():
        yield part
    for part, _ in every_rail_part():
        yield part
    for part, _ in every_villager_part():
        yield part
    for part, _ in every_tnt_part():
        yield part
    for part, _ in (*every_stream_part(), *every_bubbles_part()):
        yield part
    for part, _ in (*every_lava_part(), *every_turf_part()):
        yield part
    for part, _, _ in every_hive_part():
        yield part
    for part, _ in every_sapling_part():
        yield part
    for part, _ in (*every_bed_part(), *every_portal_part()):
        yield part
    for block in TURNING:
        for casing in FLAGS:
            yield Part.block(AT, block, casing=casing)


def _standing(part: Part) -> list:
    """``part`` and what a circuit needs to hold it: a block part alone,
    an item frame with a block of smooth stone on the side it hangs on, and
    a minecart or a villager with one under it, since a circuit refuses an
    entity with nothing of its own to hang or stand on; a half of a bed with
    its other half, and a portal's cell as the middle of the lowest row of a
    sheet three wide and three high in its frame of obsidian, the same
    whichever way it is turned."""
    if part.kind in ("frame", "painting"):
        return [part, Part.block(_beside(part.at, part.intent["on"]),
                                 "minecraft:smooth_stone")]
    if part.kind in ("cart", "villager"):
        return [part, Part.block(_beside(part.at, "down"),
                                 "minecraft:smooth_stone")]
    if part.kind == "bed":
        # The pillow's cell is the one beside the foot's on the side head=.
        foot = part.intent["half"] == "foot"
        side = part.intent["head"] if foot else FACING_AWAY[
            part.intent["head"]]
        return [part, Part.bed(_beside(part.at, side),
                               head=part.intent["head"],
                               half="head" if foot else "foot",
                               color=part.intent["color"])]
    if part.kind == "portal":
        a, u, o = part.at
        along = part.intent["axis"] == "x"
        made = []
        for across in range(-2, 3):
            for up in range(-1, 4):
                cell = ((a + across, u + up, o) if along
                        else (a, u + up, o + across))
                made.append(Part.portal(cell, axis=part.intent["axis"])
                            if abs(across) < 2 and 0 <= up < 3
                            else Part.block(cell, "minecraft:obsidian"))
        return made
    return [part]


def _one(part: Part) -> Circuit:
    """A circuit named ``one`` of ``part`` and what it needs to hold it
    (:func:`_standing`), a villager's stall with the cell over it kept
    clear as ``access``, as a circuit asks."""
    volume = ({_beside(part.at, "up"): "access"}
              if part.kind == "villager" else None)
    return Circuit(_standing(part), name="one", volume=volume)


#: The intent arguments that name a direction, which a frame turns:
#: where a signal leaves, what a part hangs on, how a floor lever lies,
#: where a hopper sends, where a dropper or a dispenser fires, where a
#: chest's, a furnace's or a hive's front faces, where a barrel's lid is,
#: where a piston's arm pushes out, the side an observer watches, the side
#: an open trapdoor stands against, the side a lectern's reader stands on
#: and the side of its foot's cell a bed's pillow lies on.
DIRECTIONS = ("toward", "on", "handle", "into", "firing", "front", "lid",
              "pushing", "watching", "against", "reader", "head")


def _placed_alike(part: Part, frame: Frame, *, turn: bool = True) -> Part:
    """The part the identity frame at ``frame``'s origin places where
    ``frame`` places ``part``: at ``frame.cell(*part.at)`` less the origin,
    and, with ``turn``, every direction of its intent (:data:`DIRECTIONS`),
    as given and defaulted, through ``frame.heading``, and a plain block's
    state through ``frame.state``; every other intent as it is -- what a
    container holds, a comparator's mode and output, a furnace's kind, what
    an item frame holds and how far it is turned, a minecart's kind. What a
    container holds is kept as ``(slot, Stack)`` pairs, and given back as
    the mapping ``{slot: Stack}`` a constructor takes."""
    x, y, z = frame.cell(*part.at)
    ox, oy, oz = frame.origin
    intent = dict(part.intent)
    if "items" in intent:
        intent["items"] = dict(intent["items"])
    if turn:
        for key in DIRECTIONS:
            if key in intent:
                intent[key] = frame.heading(intent[key])
        if part.kind == "block":
            intent["block"] = frame.state(intent["block"])
        if part.kind == "rail":
            intent["joins"] = tuple(frame.heading(side)
                                    for side in intent["joins"])
        if part.kind == "portal":
            intent["axis"] = axis_of(frame.heading(
                {"x": "east", "z": "south"}[intent["axis"]]))
    return getattr(Part, part.kind)((x - ox, y - oy, z - oz), **intent)


class CommutationTests(unittest.TestCase):
    """A part placed by any of the eight frames is the part named by the
    frame's own words, placed unturned: every constructor, every intent
    value, so an intent turns with the frame exactly as the state it
    writes does -- and an item frame's side with it, while what a block
    holds, how far a frame's item is turned and a minecart stay as they
    were. Each entity part is placed with the block it hangs or stands on,
    which a circuit needs of it. And leaving the intent's directions where
    they were puts another state, or another facing, in the world, so the
    check is one that can fail."""

    def test_a_pistons_pushing_turns_as_the_schematic_turns_its_facing(self):
        """A piston placed by each frame faces where the lower tier's own
        turn of a schematic puts its facing (``properties_rotated_cw`` and
        ``properties_mirrored``, the route a stamp takes): up and down stay
        as they are, and a compass side turns with the frame. Turning
        ``pushing`` by the frame's heading names the same state, so the
        part's words and the schematic route agree."""
        from heaton_voxel.schem.transforms import (properties_mirrored,
                                                   properties_rotated_cw)
        turns = {"south": 0, "west": 1, "north": 2, "east": 3}
        for part, _ in every_motion_part():
            state = part.cells[AT]
            for frame in FRAMES:
                # A frame mirrored flips x first, then turns.
                properties = dict(state.properties)
                if frame.mirrored:
                    properties = properties_mirrored(properties, "x",
                                                     block=state.name)
                for _ in range(turns[frame.facing]):
                    properties = properties_rotated_cw(properties)
                schematic = BlockState(state.name, properties).canonical()
                placed = Circuit([part], name="one").turned(frame)
                (_, written), = placed.world_cells().items()
                self.assertEqual(written, schematic, (part, frame))
                alike = _placed_alike(part, frame)
                self.assertEqual(alike.cells[alike.at], schematic,
                                 (part, frame))

    def test_an_observers_watching_turns_as_the_schematic_turns_it(self):
        """An observer and a detector placed by each frame are what the
        lower tier's own turn of a schematic makes of their states
        (``properties_rotated_cw`` and ``properties_mirrored``, the route a
        stamp takes): an observer watching up or down stays so and one
        watching a compass side turns with the frame, by the frame's
        heading of ``watching``; a detector, inverted or not at any power,
        stays as it is, holding the block entity it held. The part a
        turned circuit reads back as is the observer the frame's heading
        names."""
        from heaton_voxel.schem.transforms import (properties_mirrored,
                                                   properties_rotated_cw)
        turns = {"south": 0, "west": 1, "north": 2, "east": 3}
        for part, _, contents in every_sensor_part():
            state = part.cells[AT]
            for frame in FRAMES:
                with self.subTest(part=part, frame=frame):
                    properties = dict(state.properties)
                    if frame.mirrored:
                        properties = properties_mirrored(properties, "x",
                                                         block=state.name)
                    for _ in range(turns[frame.facing]):
                        properties = properties_rotated_cw(properties)
                    schematic = BlockState(state.name,
                                           properties).canonical()
                    placed = Circuit([part], name="one").turned(frame)
                    (cell, written), = placed.world_cells().items()
                    self.assertEqual(written, schematic)
                    alike = _placed_alike(part, frame)
                    self.assertEqual(alike.cells[alike.at], schematic)
                    self.assertEqual(
                        placed.world_block_entities(),
                        {} if contents is None else {cell: contents})
                    if part.kind == "observer":
                        self.assertEqual(
                            _inferred(AT, written),
                            Part.observer(AT, watching=frame.heading(
                                part.intent["watching"])))
                    else:
                        self.assertEqual(written, state,
                                         "a detector faces nothing")

    @captured_table()
    def test_a_part_turned_is_the_part_its_turned_intent_names(self):
        made = list(_commuting_parts())
        for part in made:
            # Built once, placed by each frame in turn.
            base = _one(part)
            for frame in FRAMES:
                turned = base.turned(frame)
                alike = _one(_placed_alike(part, frame)).at(*frame.origin)
                self.assertEqual(turned.world_cells(), alike.world_cells(),
                                 (part, frame))
                held = turned.world_block_entities()
                self.assertEqual(held, alike.world_block_entities(),
                                 (part, frame))
                standing = turned.world_entities()
                self.assertEqual(standing, alike.world_entities(),
                                 (part, frame))
                # What a block holds turns with no frame, and an entity is
                # the occupant the turned words name: a frame's side turned,
                # its item's turns its own, a minecart as it was.
                self.assertEqual([(type(value), value) for value in
                                  held.values()],
                                 [] if part.contents is None
                                 else [(Contents, part.contents)])
                for occupant in standing.values():
                    self.assertIs(type(occupant), Occupant)
                    if part.kind == "frame":
                        self.assertEqual(
                            (occupant.on, occupant.rotation),
                            (frame.heading(part.intent["on"]),
                             part.intent["turns"]), (part, frame))
                    elif part.kind == "painting":
                        self.assertEqual(
                            (occupant.on, occupant.variant),
                            (frame.heading(part.intent["on"]),
                             part.intent["variant"]), (part, frame))
                    else:
                        self.assertEqual(occupant, part.occupant,
                                         (part, frame))
                self.assertEqual(len(standing),
                                 0 if part.occupant is None else 1)
        self.assertEqual({part.kind for part in made},
                         set(PART_KINDS) - {"found"})
        for kind, blocks in (("button", BUTTONS), ("plate", PLATES),
                             ("trapdoor", TRAPDOORS), ("bulb", BULBS)):
            self.assertEqual(sorted({part.intent["block"] for part in made
                                     if part.kind == kind}), blocks, kind)

    @captured_table()
    def test_an_intent_left_unturned_puts_another_state_there(self):
        """Wherever a frame moves a part's intent -- a repeater's or a
        comparator's toward, a hopper's into, a dropper's or a dispenser's
        firing, a chest's or a furnace's front, a barrel's lid, a torch's,
        a lever's, a button's or an item frame's on, a floor lever's handle
        left out and so north, a plain block's facing or axis, a piston's
        pushing, an observer's watching, a trapdoor's against, a lectern's
        reader, a painting's on, a hive's front, a bed's head and a portal's
        axis -- the same words placed unturned
        write another state, or hang the item frame or the painting another
        way; and every kind with a direction meets such a frame, while a
        minecart, a slime block, a honey block, a daylight detector, a
        copper bulb, a note block, a crop and a sapling, which face
        nothing, never do."""
        moved = set()
        for part in _commuting_parts():
            base = None
            for frame in FRAMES:
                stay = _placed_alike(part, frame, turn=False)
                if stay.intent == _placed_alike(part, frame).intent:
                    continue
                moved.add(part.kind)
                if base is None:
                    base = _one(part)
                turned = base.turned(frame)
                stayed = _one(stay).at(*frame.origin)
                if part.occupant is None:
                    self.assertNotEqual(turned.world_cells(),
                                        stayed.world_cells(), (part, frame))
                else:
                    self.assertNotEqual(turned.world_entities(),
                                        stayed.world_entities(),
                                        (part, frame))
        self.assertEqual(moved, {"block", "repeater", "torch", "lever",
                                 "button", "hopper", "dropper", "dispenser",
                                 "chest", "barrel", "furnace", "comparator",
                                 "frame", "piston", "observer", "trapdoor",
                                 "lectern", "painting", "rail", "hive",
                                 "bed", "portal"})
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
    # The parts that hold what a block holds: a hopper's items said alone,
    # since every part's hopper rests at TransferCooldown 0, and every other
    # container's as the contents value says them.
    (lambda: Part.hopper((0, 0, 0), into="south"),
     "Part.hopper((0, 0, 0), into='south')",
     "hopper at (0, 0, 0) into south, empty"),
    (lambda: Part.hopper((0, 0, 1), into="down",
                         items=[Stack(stock.HELD, 3)], enabled=False),
     "Part.hopper((0, 0, 1), into='down', items={0: "
     "Stack('minecraft:stone', 3)}, enabled=False)",
     "hopper at (0, 0, 1) into down, disabled, 3 stone in slot 0"),
    (lambda: Part.dropper((1, 0, 0), firing="up"),
     "Part.dropper((1, 0, 0), firing='up')",
     "dropper at (1, 0, 0) firing up, empty"),
    (lambda: Part.dispenser((1, 0, 1), firing="east",
                            items={4: Stack(stock.DISPENSED)},
                            triggered=True),
     "Part.dispenser((1, 0, 1), firing='east', items={4: "
     "Stack('minecraft:shulker_box')}, triggered=True)",
     "dispenser at (1, 0, 1) firing east, triggered, 1 shulker_box in "
     "slot 4"),
    (lambda: Part.chest((2, 0, 3), front="north",
                        items=[Stack(stock.CARGO, 64)]),
     "Part.chest((2, 0, 3), front='north', items={0: "
     "Stack('minecraft:iron_ingot', 64)})",
     "chest at (2, 0, 3) front north, 64 iron_ingot in slot 0"),
    (lambda: Part.barrel((3, 0, 0), lid="up"),
     "Part.barrel((3, 0, 0), lid='up')",
     "barrel at (3, 0, 0) lid up, empty"),
    (lambda: Part.furnace((4, 0, 0), front="west"),
     "Part.furnace((4, 0, 0), front='west')",
     "furnace at (4, 0, 0) front west, empty"),
    (lambda: Part.furnace((4, 0, 1), front="east", kind="blast_furnace",
                          items=[Stack(stock.SMELTABLE), Stack(stock.FUEL)]),
     "Part.furnace((4, 0, 1), front='east', kind='blast_furnace', items={0: "
     "Stack('minecraft:raw_iron'), 1: Stack('minecraft:coal')})",
     "blast_furnace at (4, 0, 1) front east, 1 raw_iron in slot 0, 1 coal "
     "in slot 1"),
    (lambda: Part.comparator((1, 0, 0), toward="east"),
     "Part.comparator((1, 0, 0), toward='east')",
     "comparator at (1, 0, 0) toward east, compare, output 0"),
    (lambda: Part.comparator((1, 0, 1), toward="west", mode="subtract",
                             powered=True, output=7),
     "Part.comparator((1, 0, 1), toward='west', mode='subtract', "
     "powered=True, output=7)",
     "comparator at (1, 0, 1) toward west, subtract, powered, output 7"),
    # The entity parts.
    (lambda: Part.frame((0, 0, 0), on="south", item=Stack(stock.FRAMED),
                        turns=3),
     "Part.frame((0, 0, 0), on='south', item=Stack('minecraft:stick'), "
     "turns=3)",
     "item frame at (0, 0, 0) on the block to its south, holding 1 stick, "
     "turned 3"),
    (lambda: Part.frame((0, 1, 0), on="down", glow=True),
     "Part.frame((0, 1, 0), on='down', glow=True)",
     "glow item frame at (0, 1, 0) on the block below it, empty"),
    (lambda: Part.cart((1, 0, 0), kind="hopper",
                       items=[Stack(stock.CARGO, 5)]),
     "Part.cart((1, 0, 0), kind='hopper', items={0: "
     "Stack('minecraft:iron_ingot', 5)})",
     "hopper minecart at (1, 0, 0), holding 5 iron_ingot in slot 0"),
    (lambda: Part.cart((2, 0, 0), kind="plain"),
     "Part.cart((2, 0, 0), kind='plain')",
     "minecart at (2, 0, 0)"),
    (lambda: Part.cart((3, 0, 0), kind="chest"),
     "Part.cart((3, 0, 0), kind='chest')",
     "chest minecart at (3, 0, 0), empty"),
    # Phase 3's three: a piston named by the side its arm pushes out of.
    (lambda: Part.piston((0, -3, 0), pushing="up", sticky=True),
     "Part.piston((0, -3, 0), pushing='up', sticky=True)",
     "sticky piston at (0, -3, 0) pushing up"),
    (lambda: Part.piston((0, 0, 0), pushing="east"),
     "Part.piston((0, 0, 0), pushing='east')",
     "piston at (0, 0, 0) pushing east"),
    (lambda: Part.slime((1, 0, 0)), "Part.slime((1, 0, 0))",
     "slime block at (1, 0, 0)"),
    (lambda: Part.honey((1, 0, 0)), "Part.honey((1, 0, 0))",
     "honey block at (1, 0, 0)"),
    # Group 1's two: an observer named by the side it watches, and a
    # daylight detector by its power, which it always says.
    (lambda: Part.observer((0, 1, 0), watching="down"),
     "Part.observer((0, 1, 0), watching='down')",
     "observer at (0, 1, 0) watching down"),
    (lambda: Part.detector((2, 0, 0)), "Part.detector((2, 0, 0))",
     "daylight detector at (2, 0, 0), power 0"),
    (lambda: Part.detector((2, 0, 1), inverted=True, power=11),
     "Part.detector((2, 0, 1), inverted=True, power=11)",
     "daylight detector at (2, 0, 1), inverted, power 11"),
    # Group 2's trapdoor: its block named first, as Part.block's is, the
    # side its open panel stands against, and its half said always.
    (lambda: Part.trapdoor((0, -1, 0), "minecraft:iron_trapdoor",
                           against="north"),
     "Part.trapdoor((0, -1, 0), 'minecraft:iron_trapdoor', against='north')",
     "iron_trapdoor at (0, -1, 0) against north, top half"),
    (lambda: Part.trapdoor((1, -1, 0), block="minecraft:oak_trapdoor",
                           against="west", top=False),
     "Part.trapdoor((1, -1, 0), 'minecraft:oak_trapdoor', against='west', "
     "top=False)",
     "oak_trapdoor at (1, -1, 0) against west, bottom half"),
    # Group 3's water: still, a source, taking its cell alone.
    (lambda: Part.water((0, 1, 0)), "Part.water((0, 1, 0))",
     "water source at (0, 1, 0)"),
    # Group 5's three: a lectern holding a book and one holding none, a
    # waxed copper bulb at its defaults and one named and lit, and a
    # painting.
    (lambda: Part.lectern((0, 0, 0),
                          contents=Contents.lectern(Book(15, title="Key"),
                                                    page=7),
                          reader="north"),
     "Part.lectern((0, 0, 0), contents=Contents.lectern(Book(15, "
     "title='Key', author='Heaton Voxel'), page=7), reader='north')",
     "lectern at (0, 0, 0) read from its north, a written book of 15 pages "
     "titled 'Key' by 'Heaton Voxel', at page 7"),
    (lambda: Part.lectern((1, 2, 3), contents=Contents.empty(LECTERN),
                          reader="west"),
     "Part.lectern((1, 2, 3), contents=Contents.empty('minecraft:lectern'), "
     "reader='west')",
     "lectern at (1, 2, 3) read from its west, empty"),
    (lambda: Part.bulb((1, 2, 3)), "Part.bulb((1, 2, 3))",
     "waxed_copper_bulb at (1, 2, 3)"),
    (lambda: Part.bulb((0, 0, 0), "minecraft:waxed_oxidized_copper_bulb",
                       lit=True),
     "Part.bulb((0, 0, 0), 'minecraft:waxed_oxidized_copper_bulb', "
     "lit=True)",
     "waxed_oxidized_copper_bulb at (0, 0, 0), lit"),
    (lambda: Part.painting((1, 2, 3), variant="kebab", on="south"),
     "Part.painting((1, 2, 3), variant='minecraft:kebab', on='south')",
     "painting of kebab at (1, 2, 3) on the block to its south"),
    (lambda: Part.note((1, 2, 3), pitch=12, instrument="bell"),
     "Part.note((1, 2, 3), pitch=12, instrument='bell')",
     "note block at (1, 2, 3), bell, pitch 12"),
    (lambda: Part.crop((1, 2, 3), "nether_wart"),
     "Part.crop((1, 2, 3), 'minecraft:nether_wart')",
     "ripe nether wart at (1, 2, 3)"),
    (lambda: Part.crop((0, 1, 0), "minecraft:wheat", age=2),
     "Part.crop((0, 1, 0), 'minecraft:wheat', age=2)",
     "wheat at (0, 1, 0), age 2 of 7"),
    (lambda: Part.rail((1, 0, 0), ("west", "east")),
     "Part.rail((1, 0, 0), ('east', 'west'))",
     "rail at (1, 0, 0) joining east and west"),
    (lambda: Part.rail((2, 0, 0), ("east", "north")),
     "Part.rail((2, 0, 0), ('north', 'east'))",
     "rail at (2, 0, 0) joining north and east"),
    (lambda: Part.rail((3, 0, 1), ("east", "west"), kind="powered",
                       powered=True),
     "Part.rail((3, 0, 1), ('east', 'west'), kind='powered', powered=True)",
     "powered rail at (3, 0, 1) joining east and west, powered"),
    (lambda: Part.villager((0, 1, 2)), "Part.villager((0, 1, 2))",
     "plains villager at (0, 1, 2)"),
    (lambda: Part.villager((0, 1, 3), type="desert"),
     "Part.villager((0, 1, 3), type='minecraft:desert')",
     "desert villager at (0, 1, 3)"),
    (lambda: Part.tnt((4, 0, 1)), "Part.tnt((4, 0, 1))", "TNT at (4, 0, 1)"),
    (lambda: Part.stream((5, 0, 1), unit=UNIT, cell=(1, 1, 0)),
     f"Part.stream((5, 0, 1), unit={UNIT!r}, cell=(1, 1, 0))",
     f"flowing water at (5, 0, 1), level 6, cell (1, 1, 0) of capture "
     f"{UNIT[:12]}"),
    (lambda: Part.bubbles((5, 1, 1)), "Part.bubbles((5, 1, 1))",
     "bubble column at (5, 1, 1), pushing up"),
    (lambda: Part.bubbles((5, 1, 2), drag=True),
     "Part.bubbles((5, 1, 2), drag=True)",
     "bubble column at (5, 1, 2), dragging down"),
    (lambda: Part.lava((6, 0, 1)), "Part.lava((6, 0, 1))",
     "lava source at (6, 0, 1)"),
    (lambda: Part.turf((6, 0, 2)), "Part.turf((6, 0, 2))",
     "turf at (6, 0, 2)"),
    (lambda: Part.hive((6, 0, 3), front="west"),
     "Part.hive((6, 0, 3), front='west')",
     "beehive at (6, 0, 3) front west, empty"),
    (lambda: Part.sapling((6, 0, 4)), "Part.sapling((6, 0, 4))",
     "birch sapling at (6, 0, 4)"),
    (lambda: Part.bed((0, 8, 4), head="north"),
     "Part.bed((0, 8, 4), head='north')",
     "red bed's foot at (0, 8, 4), head north"),
    (lambda: Part.bed((0, 8, 3), head="north", half="head", color="red"),
     "Part.bed((0, 8, 3), head='north', half='head')",
     "red bed's head at (0, 8, 3), head north"),
    (lambda: Part.portal((0, 27, 0), axis="x"),
     "Part.portal((0, 27, 0), axis='x')",
     "portal at (0, 27, 0) along x"),
)


class WaterTests(unittest.TestCase):
    """Group 3's part: one still source, written out here, taking its cell
    alone; placed by each frame as the lower tier's own turn of a
    schematic places it, which turns nothing of it; read back as itself
    from its state, and a flow kept as found; held to the generated facts
    as water the game reads as a source; and ``Part.block`` sending still
    water to it while refusing every other wet state, naming it."""

    def test_it_writes_one_still_source(self):
        part = Part.water(AT)
        self.assertEqual((part.kind, part.at), ("water", AT))
        self.assertEqual({cell: str(state) for cell, state
                          in part.cells.items()}, {AT: WATER})
        self.assertTrue(holds_water(WATER_STATE.name,
                                    WATER_STATE.properties))
        self.assertEqual(dict(part.intent), {})
        self.assertIsNone(part.contents)
        self.assertIsNone(part.occupant)
        self.assertEqual(Part.water(list(AT)), part)
        self.assertEqual(pickle.loads(pickle.dumps(part)), part)
        self.assertIs(copy.deepcopy(part), part)

    def test_it_takes_its_cell_alone(self):
        for key in ("level", "falling", "waterlogged", "facing"):
            with self.subTest(key=key):
                with self.assertRaises(TypeError) as caught:
                    Part.water(AT, **{key: 0})
                self.assertIn(f"Part.water takes its cell alone, and no "
                              f"{key}=", str(caught.exception))
        with self.assertRaises(NBTError) as caught:
            Part.water((1, 2))
        self.assertIn("a part's cell must be three whole numbers",
                      str(caught.exception))

    def test_it_turns_as_the_schematic_turns_its_state(self):
        from heaton_voxel.schem.transforms import (properties_mirrored,
                                                   properties_rotated_cw)
        state = Part.water(AT).cells[AT]
        for frame in FRAMES:
            with self.subTest(frame=frame):
                properties = dict(state.properties)
                if frame.mirrored:
                    properties = properties_mirrored(properties, "x",
                                                     block=state.name)
                for _ in range(frame.quarters):
                    properties = properties_rotated_cw(properties)
                placed = Circuit([Part.water(AT)], name="one").turned(frame)
                (cell, written), = placed.world_cells().items()
                self.assertEqual(written, BlockState(
                    state.name, properties).canonical())
                self.assertEqual(str(written), WATER)
                self.assertEqual(_inferred(cell, written), Part.water(cell))

    def test_it_is_read_back_from_a_source_and_a_flow_is_found(self):
        for given in ("minecraft:water", WATER,
                      BlockState("minecraft:water", {"level": "0"})):
            self.assertEqual(_inferred(AT, given), Part.water(AT))
        for level in range(1, 16):
            found = _inferred(AT, f"minecraft:water[level={level}]")
            self.assertEqual(found.kind, "found")
            self.assertEqual(str(found.cells[AT]),
                             f"minecraft:water[level={level}]")
        self.assertEqual(_inferred(AT, "minecraft:lava").kind, "found")

    def test_part_block_sends_still_water_to_it_and_names_it_always(self):
        # A wet block that keeps a block entity -- a conduit -- is refused
        # by the third reason first.
        wet = sorted(name for name in BLOCK_IDS if holds_fluid(name)
                     and block_entity_of(name) is None)
        self.assertIn("minecraft:water", wet)
        self.assertIn("minecraft:lava", wet)
        for name in wet:
            with self.subTest(name=name):
                with self.assertRaises(NBTError) as caught:
                    Part.block(AT, name)
                # A bubble column is sent to the part that writes it, as
                # still water is (group 12).
                self.assertIn("Part.bubbles" if name == COLUMN
                              else "Part.water", str(caught.exception))
        for level in range(16):
            said = _plain(f"minecraft:lava[level={level}]")
            self.assertEqual(said, LAVA_WORDS)
            said = _plain(f"minecraft:water[level={level}]")
            self.assertEqual(said, "use Part.water" if level == 0
                             else FLOWING_WORDS)


class ValueTests(unittest.TestCase):
    """A part is a value: equal by what it writes and means, hashable,
    immutable, copied as itself, and pickled through its constructor."""

    @captured_table()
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

    def test_a_contents_part_is_equal_by_what_it_writes_and_holds(self):
        """A block part that keeps a block entity is one part exactly when
        it writes one state holding one contents; an entity part exactly
        when it puts one occupant in one cell -- a frame at another cell
        is another part, though it writes no block to tell it by."""
        made = list(every_block_contents_part())
        self.assertEqual(len({part for part, _, _ in made}),
                         len({(state, contents)
                              for _, state, contents in made}))
        entities = list(every_entity_part())
        self.assertEqual(len({part for part, _ in entities}),
                         len({occupant for _, occupant in entities}))
        here = Part.frame(AT, on="south", item=Stack(stock.FRAMED))
        self.assertEqual(here, Part.frame(list(AT), on="south",
                                          item=Stack(stock.FRAMED)))
        self.assertEqual(hash(here), hash(Part.frame(
            AT, on="south", item=Stack(stock.FRAMED))))
        self.assertNotEqual(here, Part.frame((0, 0, 0), on="south",
                                             item=Stack(stock.FRAMED)))
        self.assertNotEqual(Part.cart(AT, kind="plain"),
                            Part.cart((0, 0, 0), kind="plain"))
        self.assertNotEqual(here, Part.frame(AT, on="south"))
        self.assertNotEqual(Part.chest(AT, front="north"),
                            Part.chest(AT, front="north",
                                       items=[Stack(stock.HELD)]))
        self.assertNotEqual(Part.comparator(AT, toward="east"),
                            Part.comparator(AT, toward="east", output=1))

    @captured_table()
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
                self.assertEqual(back.contents, part.contents)
                self.assertEqual(back.occupant, part.occupant)
        for part, _ in every_part():
            self.assertEqual(pickle.loads(pickle.dumps(part)), part)
        for part, *_ in itertools.chain(every_block_contents_part(),
                                        every_entity_part(),
                                        every_motion_part(),
                                        every_sensor_part(),
                                        every_trapdoor_part()):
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
        for part in (Part.chest(AT, front="north"),
                     Part.frame(AT, on="north")):
            for name in ("contents", "occupant", "_contents", "_occupant"):
                with self.assertRaises(AttributeError):
                    setattr(part, name, None)
            with self.assertRaises(TypeError):
                part.intent["items" if part.kind == "chest" else "on"] = 1
        with self.assertRaises(TypeError):
            Part.frame(AT, on="north").cells[AT] = BlockState(
                "minecraft:stone")



class RoleTests(unittest.TestCase):
    """A casing cell may name the role it plays, one of ``casing.ROLES``:
    ``Part.block(casing="line")`` is casing in that role, the
    role kept in its intent only where one is named, so a part marked
    ``casing=True`` or not at all keeps the intent, the repr and the pickle
    it had. The reprs and words pinned here are this library's own text;
    what a role holds a block to is the circuit's (``tests/test_circuit.py``)
    and the casing module's (``tests/test_machine_casing.py``)."""

    def test_a_role_marks_the_cell_casing_and_is_kept_in_its_intent(self):
        for role in casing_roles.ROLES:
            with self.subTest(role=role):
                part = Part.block(AT, "minecraft:stone", casing=role)
                self.assertTrue(part.casing)
                self.assertEqual(part.role, role)
                self.assertEqual(dict(part.intent),
                                 {"block": "minecraft:stone", "casing": True,
                                  "role": role})
                self.assertEqual(dict(part.cells),
                                 {AT: BlockState("minecraft:stone")})
                self.assertEqual(repr(part),
                                 f"Part.block((2, -1, 5), 'minecraft:stone', "
                                 f"casing={role!r})")
                self.assertEqual(part.describe(),
                                 f"stone at (2, -1, 5), casing, {role}")

    def test_casing_true_names_no_role_and_keeps_what_it_had(self):
        marked = Part.block(AT, "minecraft:stone", casing=True)
        self.assertTrue(marked.casing)
        self.assertIsNone(marked.role)
        self.assertEqual(dict(marked.intent),
                         {"block": "minecraft:stone", "casing": True})
        self.assertEqual(repr(marked),
                         "Part.block((2, -1, 5), 'minecraft:stone', "
                         "casing=True)")
        self.assertEqual(marked.describe(), "stone at (2, -1, 5), casing")
        plain = Part.block(AT, "minecraft:stone")
        self.assertIsNone(plain.role)
        self.assertEqual(dict(plain.intent),
                         {"block": "minecraft:stone", "casing": False})
        for part, *_ in itertools.chain(every_part(),
                                        every_block_contents_part(),
                                        every_entity_part()):
            if part.kind != "block":
                self.assertIsNone(part.role, part)

    def test_a_role_outside_the_vocabulary_is_refused(self):
        for role in ("floor", "Line", "", "line ", "casing"):
            with self.subTest(role=role):
                with self.assertRaises(NBTError) as caught:
                    Part.block(AT, "minecraft:stone", casing=role)
                self.assertEqual(str(caught.exception),
                                 f"a casing's role is one of line, course, "
                                 f"leaf, not {role!r}")

    def test_a_role_is_part_of_the_value(self):
        line = Part.block(AT, "minecraft:stone", casing="line")
        self.assertEqual(line, Part.block(list(AT), ("minecraft:stone", {}),
                                          casing="line"))
        self.assertEqual(hash(line), hash(Part.block(AT, "minecraft:stone",
                                                     casing="line")))
        for other in (Part.block(AT, "minecraft:stone", casing="course"),
                      Part.block(AT, "minecraft:stone", casing=True),
                      Part.block(AT, "minecraft:stone")):
            self.assertNotEqual(line, other)
        for role in casing_roles.ROLES:
            part = Part.block(AT, "minecraft:smooth_stone", casing=role)
            for protocol in range(2, pickle.HIGHEST_PROTOCOL + 1):
                back = pickle.loads(pickle.dumps(part, protocol))
                self.assertEqual(back, part)
                self.assertEqual(back.role, role)
                self.assertEqual(dict(back.intent), dict(part.intent))
            self.assertIs(copy.deepcopy(part), part)
        with self.assertRaises(AttributeError):
            line.role = "course"

    def test_a_part_names_a_role_and_the_circuit_holds_the_block_to_it(self):
        """Fitness is the circuit's to judge, over the settled state: a part
        alone takes any plain block in any role, and still refuses a Mix,
        since a part is one exact block."""
        self.assertEqual(Part.block(AT, "minecraft:sand",
                                    casing="course").role, "course")
        mix = Mix([("minecraft:stone", 1), ("minecraft:andesite", 1)])
        with self.assertRaises(TypeError) as caught:
            Part.block(AT, mix, casing="line")
        self.assertIn("is a Mix", str(caught.exception))


class InferredTests(unittest.TestCase):
    """A state read off a world or a schematic is the part that writes it,
    or kept as found -- never forced into a part that would write another
    state. What its block holds, and an entity standing or hanging in a
    cell, are read back the same way, and refused wherever no part would
    write them exactly: never kept as found, and never made into what a
    part writes instead."""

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
                      "minecraft:oak_trapdoor[open=true]",
                      "minecraft:copper_trapdoor",
                      "minecraft:target[power=11]",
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

    def test_a_retracted_piston_slime_and_honey_are_their_parts(self):
        """Each of phase 3's parts is read back from the state it writes
        as itself: a retracted piston by its facing, the sticky one by its
        block; a slime and a honey block their parts -- never kept as
        found."""
        for part, state in every_motion_part():
            with self.subTest(part=part):
                back = _inferred(AT, state)
                self.assertEqual(back, part)
                self.assertEqual(back.kind, part.kind)
                self.assertEqual(str(back.cells[AT]), state)
        self.assertEqual(_inferred(AT, "minecraft:sticky_piston[facing=up]"),
                         Part.piston(AT, pushing="up", sticky=True))
        self.assertEqual(_inferred(AT, "minecraft:piston"),
                         Part.piston(AT, pushing="north"),
                         "a bare piston is its block's default: north")

    def test_an_observer_and_a_detector_are_their_parts(self):
        """Each of group 1's parts is read back from the state it writes as
        itself: an unpowered observer by the side it watches, a detector
        with the empty block entity its block keeps by its two properties.
        A powered observer is kept as found, since Part.observer writes it
        unpowered; a detector read with nothing, or with another block's
        block entity, is refused, never kept as found."""
        for part, state, contents in every_sensor_part():
            with self.subTest(part=part):
                back = _inferred(AT, state, contents)
                self.assertEqual(back, part)
                self.assertEqual(back.kind, part.kind)
                self.assertEqual(back.contents, contents)
                self.assertEqual(str(back.cells[AT]), state)
        self.assertEqual(_inferred(AT, "minecraft:observer"),
                         Part.observer(AT, watching="south"),
                         "a bare observer is its block's default: south")
        for watching in SIX:
            powered = (f"minecraft:observer[facing={watching},"
                       f"powered=true]")
            back = _inferred(AT, powered)
            self.assertEqual(back.kind, "found")
            self.assertEqual(str(back.cells[AT]), powered)
        self.assertEqual(
            _inferred(AT, DETECTOR, Contents.empty(DETECTOR)),
            Part.detector(AT))
        with self.assertRaises(NBTError) as caught:
            _inferred(AT, DETECTOR)
        self.assertIn("whose block keeps a block entity, and nothing was "
                      "read with it", str(caught.exception))
        with self.assertRaises(NBTError) as caught:
            _inferred(AT, DETECTOR, Contents.comparator(3))
        self.assertIn("what was read with it is", str(caught.exception))

    def test_a_trapdoor_is_its_part_and_a_weathering_one_never(self):
        """Group 2's part is read back from the state it writes as itself:
        a shut, unpowered, dry trapdoor by its block, the side opposite its
        facing and its half -- a bare one its block's defaults, facing north
        and at the bottom, so against south. An open, a powered or a
        waterlogged one is kept as found, since Part.trapdoor writes none
        of them; and a copper trapdoor not waxed, in every state, is
        never inferred a trapdoor: its own class turns it away, and it is
        kept as found."""
        for part, state in every_trapdoor_part():
            with self.subTest(part=part):
                back = _inferred(AT, state)
                self.assertEqual(back, part)
                self.assertEqual(back.kind, "trapdoor")
                self.assertEqual(str(back.cells[AT]), state)
        self.assertEqual(_inferred(AT, "minecraft:iron_trapdoor"),
                         Part.trapdoor(AT, "minecraft:iron_trapdoor",
                                       against="south", top=False),
                         "a bare trapdoor faces north at the bottom")
        for state in ("minecraft:oak_trapdoor[open=true]",
                      "minecraft:iron_trapdoor[powered=true]",
                      "minecraft:iron_trapdoor[open=true,powered=true]",
                      "minecraft:waxed_copper_trapdoor[waterlogged=true]"):
            back = _inferred(AT, state)
            self.assertEqual(back.kind, "found", state)
            self.assertEqual(back.cells[AT],
                             BlockState.parse(state).canonical())
        for name in WEATHERING_TRAPDOORS:
            values = properties_of(name)
            keys = sorted(values)
            for combo in itertools.product(*(values[key] for key in keys)):
                state = BlockState(name, dict(zip(keys, combo))).canonical()
                back = _inferred(AT, state)
                self.assertEqual(back.kind, "found", state)
                self.assertEqual(back.cells[AT], state)
        # The own-class gate, not the chain, keeps it from the part: let
        # the part's lookup run through the chain and it would be read as
        # the trapdoor whose state it is not.
        self.assertIsNone(parts._named_part(
            AT, BlockState("minecraft:copper_trapdoor").canonical(),
            classes_of("minecraft:copper_trapdoor")))

    def test_a_piston_with_its_arm_out_and_an_arm_are_refused(self):
        """A circuit is read at rest: a piston base with its arm out, of
        either kind and facing any way, and a piston's arm, in every
        state, are refused in the words written out here, never kept as
        found."""
        for facing in SIX:
            for block in ("minecraft:piston", "minecraft:sticky_piston"):
                state = f"{block}[extended=true,facing={facing}]"
                with self.subTest(state=state):
                    self.assertRefusedIn(
                        NBTError, lambda: _inferred(AT, state),
                        f"(2, -1, 5) holds {state}, a piston with its arm "
                        f"out: a circuit is read at rest, its pistons "
                        f"retracted")
            for kind in ("normal", "sticky"):
                for short in ("false", "true"):
                    state = (f"minecraft:piston_head[facing={facing},"
                             f"short={short},type={kind}]")
                    with self.subTest(state=state):
                        self.assertRefusedIn(
                            NBTError, lambda: _inferred(AT, state),
                            f"(2, -1, 5) holds {state}, a piston's arm: a "
                            f"circuit is read at rest, its pistons "
                            f"retracted")
        with self.assertRaises(IllegalBlock):
            _inferred(AT, "minecraft:piston_head[extended=true]")

    def test_found_keeps_no_piston_arm_out_and_no_arm(self):
        """A piston with its arm out and a piston's arm are refused as
        found in the same words as a read -- an unpickling of a found part
        made before phase 3 among the ways to ask -- while a retracted
        piston, asked for as found, is still kept."""
        out = "minecraft:sticky_piston[extended=true,facing=up]"
        self.assertRefusedIn(
            NBTError, lambda: _found(AT, out),
            f"(2, -1, 5) holds {out}, a piston with its arm out: a circuit "
            f"is read at rest, its pistons retracted")
        arm = "minecraft:piston_head[facing=up,short=false,type=sticky]"
        self.assertRefusedIn(
            NBTError, lambda: _found(AT, arm),
            f"(2, -1, 5) holds {arm}, a piston's arm: a circuit is read at "
            f"rest, its pistons retracted")
        self.assertRefusedIn(
            NBTError, lambda: parts._rebuilt_part(
                "found", AT, {"state": arm}),
            f"(2, -1, 5) holds {arm}, a piston's arm: a circuit is read at "
            f"rest, its pistons retracted")
        kept = _found(AT, "minecraft:piston[facing=up]")
        self.assertEqual(kept.kind, "found")
        self.assertEqual(str(kept.cells[AT]),
                         "minecraft:piston[extended=false,facing=up]")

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
        """An air and a structure void are no part; a block that keeps a
        block entity is no part with nothing read with it, and never one
        as found, which holds no block entity."""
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

    # -- what a block holds, read back ---------------------------------------

    def assertRefusedIn(self, kind, call, words):
        """Refused with exactly ``words``, never kept as found."""
        with self.assertRaises(kind) as caught:
            call()
        self.assertEqual(str(caught.exception), words)

    def test_every_contents_part_is_read_back_with_its_contents(self):
        for part, state, contents in every_block_contents_part():
            with self.subTest(part=part):
                back = _inferred(AT, BlockState.parse(state), contents)
                self.assertEqual(back, part)
                self.assertEqual(back.contents, contents)
                self.assertEqual(back.cells[AT], part.cells[AT])
                self.assertEqual(_inferred(AT, state, part.contents), part)

    def test_a_hopper_is_read_back_only_at_cooldown_0(self):
        """At 0, the value a part writes and every idle hopper holds once
        the game has ticked it, a hopper reads back as its part; at the
        game's fresh -1, never ticked, or on a cooldown, never."""
        state = "minecraft:hopper[enabled=true,facing=south]"
        self.assertEqual(_inferred(AT, state, Contents.hopper(cooldown=0)),
                         Part.hopper(AT, into="south"))
        self.assertEqual(
            _inferred(AT, state, Contents.hopper([Stack(stock.CARGO, 64)],
                                                 cooldown=0)),
            Part.hopper(AT, into="south", items=[Stack(stock.CARGO, 64)]))
        for fresh in (Contents.hopper(), Contents.hopper(cooldown=-1),
                      Contents.empty("minecraft:hopper")):
            self.assertRefusedIn(NBTError,
                                 lambda: _inferred(AT, state, fresh),
                                 UNTICKED)
        self.assertRefusedIn(
            NBTError,
            lambda: _inferred(AT, state, Contents.hopper(cooldown=-3)),
            "the hopper at (2, -1, 5) holds TransferCooldown -3: the game "
            "has not ticked it since it was written, and its first tick sets "
            "0 (HopperBlockEntity.pushItemsTick); a part writes 0")
        for cooldown in (8, 1, 7, 9):
            self.assertRefusedIn(
                NBTError,
                lambda: _inferred(AT, state, Contents.hopper(
                    [Stack(stock.HELD)], cooldown=cooldown)),
                f"the hopper at (2, -1, 5) holds TransferCooldown "
                f"{cooldown}: it is counting down after an item moved "
                f"through it (HopperBlockEntity.tryMoveItems and "
                f"tryMoveInItem), which is play, and an idle hopper holds 0; "
                f"a part writes 0")

    def test_a_double_chest_an_open_barrel_and_a_lit_furnace_by_name(self):
        """A state of a contents part's block that the part does not write
        is refused, saying why, and never kept as found."""
        rows = [("minecraft:chest[facing=north,type=left,waterlogged=false]",
                 "minecraft:chest",
                 "a double chest: a part for one comes with M4"),
                ("minecraft:chest[facing=east,type=right,waterlogged=false]",
                 "minecraft:chest",
                 "a double chest: a part for one comes with M4"),
                ("minecraft:chest[facing=north,type=single,waterlogged=true]",
                 "minecraft:chest",
                 "a waterlogged chest: a part writes a chest dry, and still "
                 "water is Part.water, a source in a cell of its own"),
                ("minecraft:barrel[facing=up,open=true]", "minecraft:barrel",
                 "an open barrel: a barrel stands open while a player has it "
                 "open, and a part writes one closed")]
        rows += [(f"minecraft:{kind}[facing=north,lit=true]",
                  f"minecraft:{kind}",
                  "a lit furnace: what it burns is play, and a part writes "
                  "one unlit") for kind in FURNACE_KINDS]
        for state, kind, why in rows:
            with self.subTest(state=state):
                self.assertRefusedIn(
                    NBTError,
                    lambda: _inferred(AT, state, Contents.empty(kind)),
                    f"(2, -1, 5) holds {state}, which is no part: {why}")

    def test_a_keeper_no_part_writes_is_refused_in_plains_words(self):
        for state, words in (
                ("minecraft:moving_piston[facing=up,type=sticky]",
                 MOVING_PISTON_WORDS),
                ("minecraft:trapped_chest[facing=north,type=single,"
                 "waterlogged=false]", TRAPPED_CHEST_WORDS),
                ("minecraft:copper_chest[facing=north,type=single,"
                 "waterlogged=false]", NO_PART_WORDS),
                ("minecraft:jukebox[has_record=false,playlist_mode=false]",
                 NO_PART_WORDS)):
            with self.subTest(state=state):
                self.assertRefusedIn(
                    NBTError, lambda: _inferred(AT, state),
                    f"(2, -1, 5) holds {state}, which is no part: {words}")
                self.assertRefusedIn(
                    NBTError, lambda: _found(AT, state),
                    f"(2, -1, 5) holds {state}, and a part as found holds no "
                    f"block entity: {words}")
        # What was read with a copper chest -- a chest's block entity --
        # makes it no chest part.
        copper = ("minecraft:copper_chest[facing=north,type=single,"
                  "waterlogged=false]")
        self.assertRefusedIn(
            NBTError,
            lambda: _inferred(AT, copper, Contents.empty("minecraft:chest")),
            f"(2, -1, 5) holds {copper}, which is no part: {NO_PART_WORDS}")

    def test_a_keeper_is_read_with_its_own_typed_contents(self):
        """A keeper with nothing read with it, with another kind's block
        entity, or with a block entity no case reads, is refused; contents
        read with a block that keeps none are refused; and what is read
        with a part is a Contents value."""
        hopper = "minecraft:hopper[enabled=true,facing=down]"
        self.assertRefusedIn(
            NBTError, lambda: _inferred(AT, hopper),
            f"(2, -1, 5) holds {hopper}, whose block keeps a block entity, "
            f"and nothing was read with it: a part for it is read with what "
            f"it holds")
        chest = "minecraft:chest[facing=north,type=single,waterlogged=false]"
        self.assertRefusedIn(
            NBTError,
            lambda: _inferred(AT, chest, Contents.hopper(cooldown=0)),
            f"(2, -1, 5) holds {chest}, which keeps a chest block entity, "
            f"and what was read with it is a hopper's")
        raw = Contents.read(TagCompound({
            "id": TagString("minecraft:chest"), "unread": TagInt(1)}), 4671)
        self.assertTrue(raw.raw)
        self.assertRefusedIn(
            NBTError, lambda: _inferred(AT, chest, raw),
            f"(2, -1, 5) holds {chest} with {raw.describe()}: a part holds "
            f"only what a contents case reads")
        self.assertRefusedIn(
            NBTError,
            lambda: _inferred(AT, "minecraft:stone",
                              Contents.empty("minecraft:chest")),
            "(2, -1, 5) holds minecraft:stone, whose block keeps no block "
            "entity, and a chest block entity was read with it (empty)")
        with self.assertRaises(TypeError) as caught:
            _inferred(AT, chest, {"Items": []})
        self.assertIn("what is read with a part is a Contents value",
                      str(caught.exception))

    def test_a_contents_part_that_would_write_another_is_refused(self):
        """The constructors write back every state and contents they are
        read from, so this guard is reached only by a constructor gone
        wrong: a part that would write another state, hold other contents
        or stand in another cell than the one read is refused, never
        forced and never kept as found, since a part as found holds no
        block entity."""
        chest = "minecraft:chest[facing=north,type=single,waterlogged=false]"
        held = Contents.chest([Stack(stock.HELD)])
        chest_words = (f"(2, -1, 5) holds {chest} with 1 stone in slot 0, "
                       f"which Part.chest does not write as it stands")
        comparator = ("minecraft:comparator[facing=west,mode=compare,"
                      "powered=false]")
        rows = (
            # Other contents: the same chest, empty.
            (chest, held, Part.chest(AT, front="north"), chest_words),
            # Another state: the chest's front turned round.
            (chest, held, Part.chest(AT, front="south",
                                     items=[Stack(stock.HELD)]), chest_words),
            # Another cell: what was read, standing elsewhere.
            (chest, held, Part.chest((0, 0, 0), front="north",
                                     items=[Stack(stock.HELD)]), chest_words),
            # Another output.
            (comparator, Contents.comparator(5),
             Part.comparator(AT, toward="east", output=4),
             f"(2, -1, 5) holds {comparator} with output 5, which "
             f"Part.comparator does not write as it stands"))
        for state, contents, wrong, words in rows:
            with self.subTest(wrong=wrong):
                with mock.patch.object(
                        parts, "_read_back",
                        lambda part, cell, found, read: wrong):
                    self.assertRefusedIn(
                        NBTError, lambda: _inferred(AT, state, contents),
                        words)
        # Unpatched, each is read back as the part it is.
        self.assertEqual(_inferred(AT, chest, held),
                         Part.chest(AT, front="north",
                                    items=[Stack(stock.HELD)]))
        self.assertEqual(_inferred(AT, comparator, Contents.comparator(5)),
                         Part.comparator(AT, toward="east", output=5))

    def test_an_entity_part_is_read_back_from_its_occupant(self):
        for part, occupant in every_entity_part():
            with self.subTest(part=part):
                self.assertEqual(_entity_part(AT, occupant), part)
                self.assertEqual(_entity_part(AT, part.occupant), part)
        frame = Occupant.item_frame(on="north", fixed=True)
        self.assertRefusedIn(
            NBTError, lambda: _entity_part(AT, frame),
            "(2, -1, 5) holds an item frame no part writes (item frame hung "
            "on the block to its north, empty, fixed): Part.frame hangs a "
            "frame neither fixed nor invisible")
        glow = Occupant.item_frame(Stack(stock.FRAMED), on="east", glow=True,
                                   invisible=True)
        self.assertRefusedIn(
            NBTError, lambda: _entity_part(AT, glow),
            "(2, -1, 5) holds a glow item frame no part writes (glow item "
            "frame hung on the block to its east, holding 1 stick, "
            "invisible): Part.frame hangs a frame neither fixed nor "
            "invisible")
        cart = Occupant.minecart("hopper", enabled=False)
        self.assertRefusedIn(
            NBTError, lambda: _entity_part(AT, cart),
            "(2, -1, 5) holds a hopper minecart no part writes (hopper "
            "minecart, empty, disabled): Part.cart stands a hopper cart "
            "enabled")
        stored = TagCompound({
            "id": TagString(Occupant.item_frame(on="north").kind),
            "block_pos": TagIntArray([2, -1, 5])})
        raw = Occupant.read(stored, 4903).occupant
        self.assertTrue(raw.raw)
        self.assertRefusedIn(
            NBTError, lambda: _entity_part(AT, raw),
            f"(2, -1, 5) holds {raw.describe()}: an entity part holds only "
            f"what a contents case reads")
        with self.assertRaises(TypeError):
            _entity_part(AT, "frame")
        with self.assertRaises(NBTError):
            _entity_part((0, 0), frame)

    def test_a_villager_is_its_part_never_taken_for_a_cart(self):
        """A villager stands in its cell, as a cart does, and is no cart:
        read back it is :meth:`Part.villager` of its type (group 10), never
        looked up as a cart's kind -- which raised a bare KeyError, and
        through ``circuit._read_entities`` (``Circuit.read`` and
        ``Circuit.from_schematic`` alike) escaped the faults it gathers --
        and, before its part came, was refused naming the part to come.
        Any other occupant that stands and is no minecart is refused as
        no part's."""
        from heaton_voxel.craft.build.machines import circuit
        for kind in ("plains", "desert", "taiga"):
            villager = Occupant.villager(kind)
            with self.subTest(kind=kind):
                made = _entity_part(AT, villager)
                self.assertEqual(made, Part.villager(AT, type=kind))
                self.assertEqual(made.kind, "villager")
                self.assertEqual(made.occupant, villager)
        villager = Occupant.villager()
        placed = SimpleNamespace(cell=(0, 0, 0), occupant=villager)
        with mock.patch.object(circuit, "_entity_read",
                               return_value=(placed, None)):
            standing, faults = circuit._read_entities(
                [(None, 5136, "in the schematic", (0, 0, 0))])
        self.assertEqual(standing, {(0, 0, 0): villager})
        self.assertEqual(faults, [])
        # A standing occupant of another kind, which no constructor makes
        # yet, is refused as no part's.
        other = copy.copy(Occupant.minecart("chest"))
        object.__setattr__(other, "kind", "minecraft:pig")
        self.assertRefusedIn(
            NBTError, lambda: _entity_part(AT, other),
            "(2, -1, 5) holds a pig, which no part writes: an entity "
            "standing in its cell is a part's only where it is a minecart "
            "or a villager")

    def test_an_entity_part_that_would_write_another_is_refused(self):
        """Part.frame and Part.cart put back every occupant they are read
        from, so this guard is reached only by a constructor gone wrong:
        a part that would put another occupant, or stand in another cell,
        than the one read is refused, never made into the part's -- the
        same guard a part that holds what a block holds is read back
        through."""
        frame = Occupant.item_frame(Stack(stock.FRAMED), on="south",
                                    rotation=3)
        frame_words = ("(2, -1, 5) holds an item frame (item frame hung on "
                       "the block to its south, holding 1 stick, turned 3), "
                       "which Part.frame does not write as it stands")
        cart = Occupant.minecart("hopper", [Stack(stock.CARGO, 5)])
        cart_words = ("(2, -1, 5) holds a hopper minecart (hopper minecart, "
                      "holding 5 iron_ingot in slot 0), which Part.cart does "
                      "not write as it stands")
        rows = (
            # Turned otherwise.
            ("frame", frame, Part.frame(AT, on="south",
                                        item=Stack(stock.FRAMED), turns=2),
             frame_words),
            # A glow frame for a plain one.
            ("frame", frame, Part.frame(AT, on="south",
                                        item=Stack(stock.FRAMED), turns=3,
                                        glow=True), frame_words),
            # What was read, hanging elsewhere.
            ("frame", frame, Part.frame((0, 0, 0), on="south",
                                        item=Stack(stock.FRAMED), turns=3),
             frame_words),
            # Holding nothing.
            ("cart", cart, Part.cart(AT, kind="hopper"), cart_words),
            # What was read, standing elsewhere.
            ("cart", cart, Part.cart((0, 0, 0), kind="hopper",
                                     items=[Stack(stock.CARGO, 5)]),
             cart_words))
        for constructor, occupant, wrong, words in rows:
            with self.subTest(wrong=wrong):
                with mock.patch.object(Part, constructor,
                                       lambda *args, **kwargs: wrong):
                    self.assertRefusedIn(
                        NBTError, lambda: _entity_part(AT, occupant), words)
        # Unpatched, each is read back as the part it is.
        self.assertEqual(_entity_part(AT, frame),
                         Part.frame(AT, on="south", item=Stack(stock.FRAMED),
                                    turns=3))
        self.assertEqual(_entity_part(AT, cart),
                         Part.cart(AT, kind="hopper",
                                   items=[Stack(stock.CARGO, 5)]))


#: Each rig verb and the lengths of its step tuple: the four that may name
#: what they measure are one longer with the name, written last.
VERB_LENGTHS = {"wake": (2,), "use": (2,), "press": (2,), "drop": (4,),
                "delay": (6,), "expect": (4, 5), "put": (5,),
                "holds": (5, 6), "block": (4, 5), "lies": (6, 7),
                "wait": (2,), "snapshot": (2,), "unchanged": (2,)}

#: The block each stimulus must find where it acts.
STIMULATED = {"use": "LeverBlock", "press": "ButtonBlock",
              "drop": "BasePressurePlateBlock"}

#: A lamp's two rest values and a lever pulled, as a state says them.
LIT = {"lit": "true"}
DARK = {"lit": "false"}
PULLED = {"powered": "true"}

#: The items the rigs put, count, fire and hang, written out: stone,
#: which stacks to 64; coal and raw iron, which a furnace burns and smelts
#: into an iron ingot; a shulker box, which a dispenser sets down as a
#: block; and a stick, which an item frame holds.
STONE = "minecraft:stone"
COAL = "minecraft:coal"
RAW_IRON = "minecraft:raw_iron"
INGOT = "minecraft:iron_ingot"
SHULKER_BOX = "minecraft:shulker_box"
STICK = "minecraft:stick"

#: What the rigs of the parts that hold or carry items stand on: smooth
#: stone, a full block.
SMOOTH_STONE = "minecraft:smooth_stone"

#: Where each hopper rig's twin sends what it holds, turned from the chest
#: its rig feeds: the side opposite, and north for one sending down, whose
#: chest stays below it.
TURNED_AWAY = {"down": "north", "north": "south", "south": "north",
               "west": "east", "east": "west"}

#: The side of a dropper or a dispenser its floor lever stands on: a
#: quarter turn clockwise, seen from above, of the side it fires out of,
#: or east of one firing up or down.
LEVER_SIDE = {"down": "east", "up": "east", "north": "east",
              "east": "south", "south": "west", "west": "north"}


def _toward_cell(face: str, count: int) -> tuple:
    """The cell ``count`` steps toward ``face`` from the part under test,
    which stands at ``(0, 0, 0)``."""
    return tuple(count * value for value in STEP[face])


def signal_rig_steps() -> dict:
    """The steps of the rigs of the parts that carry a signal, written out
    here by hand, by case id: what each rig and its twin put to the game,
    every expectation's properties and bound, every delay's ticks, each in
    the order the scenario's digest keeps."""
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
                ("drop", here, STONE, 1),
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


def item_rig_steps() -> dict:
    """The steps of the rigs of the parts that hold or carry items,
    written out here by hand, by case id, as :func:`signal_rig_steps`
    writes the others': each put's item, count and slot, each count asked
    and its bound, each measure's name, in the order the scenario's digest
    keeps."""
    here = (0, 0, 0)
    steps = {}
    # A rig that compares itself with itself at rest opens with a
    # snapshot, its wake and the comparison, and ends with a snapshot.
    opening = (("snapshot", "rest"), ("wake", 0), ("unchanged", "rest"))
    closing = (("snapshot", "after"),)
    # A hopper into each of its sides: one stone put in it, the chest it
    # faces holds it within 16 ticks, twin and all.
    for into in HOPPER_INTO:
        for twin in ("", "_twin"):
            steps[f"part_hopper_into_{into}{twin}"] = (
                ("wake", 0), ("put", here, STONE, 1, 0),
                ("holds", STEP[into], STONE, 1, 16))
    # A hopper under a chest pulls the stone put in it; the twin's chest
    # stands beside it.
    for twin, chest in (("", (0, 1, 0)), ("_twin", (1, 0, 0))):
        steps[f"part_hopper_pulls{twin}"] = opening + (
            ("holds", here, None, 0, 0), ("put", chest, STONE, 1, 0),
            ("holds", here, STONE, 1, 2, "pulled"),
            ("holds", chest, None, 0, 0)) + closing
    # A locked hopper drains into the chest below once its lever is thrown.
    for twin in ("", "_twin"):
        steps[f"part_hopper_locked{twin}"] = opening + (
            ("wait", 16), ("holds", (0, -1, 0), None, 0, 0),
            ("use", (1, 0, 0)),
            ("expect", here, {"enabled": "true"}, 2, "unlocked"),
            ("holds", (0, -1, 0), STONE, 1, 4, "drained"),
            ("holds", here, None, 0, 0)) + closing
    # A dropper and a dispenser firing each of the six sides, the floor
    # lever beside them a quarter turn clockwise, seen from above, of the
    # side they fire out of, or east of one firing up or down; the
    # dropper's chest in front of it, its twin's behind it.
    for firing in SIX:
        lever = STEP[LEVER_SIDE[firing]]
        for twin, chest in (("", STEP[firing]),
                            ("_twin", STEP[OPPOSITE6[firing]])):
            steps[f"part_dropper_firing_{firing}{twin}"] = (
                ("wake", 0), ("use", lever), ("holds", chest, STONE, 1, 10))
            steps[f"part_dispenser_firing_{firing}{twin}"] = (
                ("wake", 0), ("use", lever),
                ("block", STEP[firing], SHULKER_BOX, 10))
    # A dropper firing east over an open floor, the box above it kept clear.
    low, high = (1, 0, -2), (6, 1, 2)
    for twin in ("", "_twin"):
        steps[f"part_dropper_spills{twin}"] = opening + (
            ("lies", low, high, STONE, 0, 0), ("press", (0, 1, 0)),
            ("expect", here, {"triggered": "true"}, 0),
            ("lies", low, high, STONE, 1, 40, "spilled"),
            ("holds", here, None, 0, 0)) + closing
    # A chest and a barrel read by a comparator into a lamp written lit.
    for kind in ("chest", "barrel"):
        for twin in ("", "_twin"):
            steps[f"part_{kind}{twin}"] = (("wake", 0),
                                           ("expect", (2, 0, 0), LIT, 0))
    # A furnace and a blast furnace given coal and raw iron, the ingot
    # carried by a hopper into a chest beside the hopper, or under it.
    for kind, chest in (("furnace", (1, -1, 0)),
                        ("blast_furnace", (0, -2, 0))):
        for twin in ("", "_twin"):
            steps[f"part_{kind}_smelts{twin}"] = (
                ("wake", 0), ("put", here, COAL, 1, 1),
                ("put", here, RAW_IRON, 1, 0),
                ("holds", chest, INGOT, 1, 260, "smelted"))
    # A furnace at rest through a wait past the recipe's 200 ticks.
    for held in ("fuel", "input", "twin"):
        steps[f"part_furnace_rests_{held}"] = (
            ("snapshot", "rest"), ("wake", 0), ("wait", 220),
            ("unchanged", "rest"))
    # A comparator toward each side, the lever behind it, the lamp ahead.
    for side in SIDES:
        lever, lamp = _toward_cell(side, -1), _toward_cell(side, 1)
        for twin in ("", "_twin"):
            steps[f"part_comparator_toward_{side}{twin}"] = (
                ("wake", 0), ("expect", lamp, DARK, 0), ("use", lever),
                ("delay", lever, PULLED, lamp, LIT, 2),
                ("expect", lamp, LIT, 4), ("use", lever),
                ("expect", lamp, DARK, 8))
    for twin in ("", "_twin"):
        steps[f"part_comparator_mode{twin}"] = (
            ("wake", 0), ("expect", (1, 0, 0), DARK, 0), ("use", (-1, 0, 0)),
            ("expect", (1, 0, 0), LIT, 4))
    # The fills: n - 1 stones and n read s0 and s1 of a chest's 27 slots of
    # 64, by the game's float formula; the stone put fills the slot the
    # n-th lands in.
    for n, s0, s1, slot in ((124, 1, 2, 1), (864, 7, 8, 13),
                            (1728, 14, 15, 26)):
        steps[f"part_comparator_fill_{n}"] = opening + (
            ("expect", (2, 0, 0), {"power": str(s0)}, 0),
            ("put", here, STONE, 1, slot),
            ("expect", (2, 0, 0), {"power": str(s1)}, 4, "raised")) + closing
    # An item frame's comparator writes the dust three cells from the frame
    # at its declared output: the turns rigs hang on south, as the empty
    # frame's twin does.
    for turns in range(8):
        for twin in ("", "_twin"):
            steps[f"part_frame_turns_{turns}{twin}"] = (
                ("wake", 0), ("expect", (0, 0, 3), {"power": str(turns + 1)},
                              0))
    for side in ("north", "west", "east"):
        for twin in ("", "_twin"):
            steps[f"part_frame_on_{side}{twin}"] = (
                ("wake", 0), ("expect", _toward_cell(side, 3), {"power": "1"},
                              0))
    steps["part_frame_item_twin"] = (("wake", 0),
                                     ("expect", (0, 0, 3), {"power": "1"}, 0))
    # A minecart on a hopper, which carries its stone into the chest east
    # of it with nothing done.
    for cart in ("part_cart_hopper", "part_cart_hopper_twin",
                 "part_cart_chest", "part_cart_chest_twin",
                 "part_cart_plain"):
        steps[cart] = (("wake", 0), ("holds", (1, -1, 0), STONE, 1, 40))
    return steps


def rig_steps() -> dict:
    """Every case's steps, by case id: :func:`signal_rig_steps` and
    :func:`item_rig_steps` together."""
    return {**signal_rig_steps(), **item_rig_steps()}


def _stone_under(*cells) -> list:
    """A block of smooth stone under each of ``cells``, in that order."""
    return [Part.block(_beside(cell, "down"), SMOOTH_STONE) for cell in cells]


def item_rig_parts() -> dict:
    """The parts of the rigs of the parts that hold or carry items, written
    out here by hand, by case id: ``(under, others)``, the part the case
    puts to the game and every other part of its circuit, each as the
    public constructor call that makes it -- every block and the way it
    faces, every rest value, what every container holds and in which slot,
    every hopper's side, every comparator's output, every item frame's
    item, side and turns, every minecart's kind and cargo, and the smooth
    stone they stand on. A twin's are its rig's but for the part it turns,
    empties, fills or moves."""
    here = (0, 0, 0)
    one = [Stack(STONE)]
    found = {}
    # A hopper into each of its sides, empty, and the chest it feeds on
    # that side, smooth stone under the two but under the hopper sending
    # down, which stands on its chest; the twin's hopper faces away.
    for into in HOPPER_INTO:
        chest = STEP[into]
        stands = (chest,) if into == "down" else (here, chest)
        for twin, sends in (("", into), ("_twin", TURNED_AWAY[into])):
            found[f"part_hopper_into_{into}{twin}"] = (
                Part.hopper(here, into=sends),
                [Part.chest(chest, front="north")] + _stone_under(*stands))
    # A hopper sending north under the chest it pulls from, standing on
    # nothing; the twin's chest stands beside it.
    for twin, chest in (("", (0, 1, 0)), ("_twin", (1, 0, 0))):
        found[f"part_hopper_pulls{twin}"] = (
            Part.hopper(here, into="north"),
            [Part.chest(chest, front="north")])
    # A hopper holding one stone over the chest it sends down into, and
    # the floor lever east of it on smooth stone, written thrown, the
    # hopper locked; the twin's lever off and its hopper unlocked.
    for twin, locked in (("", True), ("_twin", False)):
        found[f"part_hopper_locked{twin}"] = (
            Part.hopper(here, into="down", items=one, enabled=not locked),
            [Part.chest((0, -1, 0), front="north"),
             Part.lever((1, 0, 0), on="down", powered=locked),
             Part.block((1, -1, 0), SMOOTH_STONE)])
    # A dropper holding one stone and a dispenser holding a shulker box,
    # firing each of the six sides, the floor lever beside each. The
    # dropper's chest stands in front of it and its twin's behind it,
    # smooth stone under the dropper, the lever and the chest, but under a
    # dropper standing on its chest or a chest standing on its dropper. The
    # dispenser's twin fires out of its other side; smooth stone stands
    # under its lever, and under the dispenser but for one firing down,
    # whose front the rig and its twin leave empty.
    for firing in SIX:
        lever = STEP[LEVER_SIDE[firing]]
        for twin, chest in (("", STEP[firing]),
                            ("_twin", STEP[OPPOSITE6[firing]])):
            if chest == (0, -1, 0):
                stands = (lever, chest)
            elif chest == (0, 1, 0):
                stands = (here, lever)
            else:
                stands = (here, lever, chest)
            found[f"part_dropper_firing_{firing}{twin}"] = (
                Part.dropper(here, firing=firing, items=one),
                [Part.lever(lever, on="down"),
                 Part.chest(chest, front="north")] + _stone_under(*stands))
        stands = (lever,) if firing == "down" else (here, lever)
        for twin, fires in (("", firing), ("_twin", OPPOSITE6[firing])):
            found[f"part_dispenser_firing_{firing}{twin}"] = (
                Part.dispenser(here, firing=fires,
                               items=[Stack(SHULKER_BOX)]),
                [Part.lever(lever, on="down")] + _stone_under(*stands))
    # A dropper holding one stone, the stone button on top of it, firing
    # east over a floor of smooth stone six cells long and five wide, the
    # dropper itself on nothing; the twin fires west, away from the floor.
    floor = [Part.block((x, -1, z), SMOOTH_STONE)
             for x in range(1, 7) for z in range(-2, 3)]
    for twin, firing in (("", "east"), ("_twin", "west")):
        found[f"part_dropper_spills{twin}"] = (
            Part.dropper(here, firing=firing, items=one),
            [Part.button((0, 1, 0), on="down",
                         block="minecraft:stone_button")] + floor)
    # A chest and a barrel holding one stone, the comparator east of each
    # written powered at the 1 it reads, the lamp east of that written lit,
    # smooth stone under the three; each twin empty.
    for twin, held in (("", one), ("_twin", ())):
        reading = ([Part.comparator((1, 0, 0), toward="east", powered=True,
                                    output=1),
                    Part.lamp((2, 0, 0), lit=True)]
                   + _stone_under(here, (1, 0, 0), (2, 0, 0)))
        found[f"part_chest{twin}"] = (
            Part.chest(here, front="north", items=held), reading)
        found[f"part_barrel{twin}"] = (
            Part.barrel(here, lid="up", items=held), reading)
    # A furnace, empty, on a hopper sending east into a chest, smooth stone
    # under the hopper and the chest; a blast furnace on a hopper sending
    # down into a chest on smooth stone under it. Each twin's furnace is a
    # smoker.
    for kind, into, chest, stands in (
            ("furnace", "east", (1, -1, 0), ((0, -1, 0), (1, -1, 0))),
            ("blast_furnace", "down", (0, -2, 0), ((0, -2, 0),))):
        for twin, block in (("", kind), ("_twin", "smoker")):
            found[f"part_{kind}_smelts{twin}"] = (
                Part.furnace(here, front="north", kind=block),
                [Part.hopper((0, -1, 0), into=into),
                 Part.chest(chest, front="north")] + _stone_under(*stands))
    # A furnace on smooth stone holding only coal, in its fuel slot, or
    # only raw iron, in its input slot; the twin holds both.
    for held, items in (("fuel", {1: Stack(COAL)}),
                        ("input", {0: Stack(RAW_IRON)}),
                        ("twin", {0: Stack(RAW_IRON), 1: Stack(COAL)})):
        found[f"part_furnace_rests_{held}"] = (
            Part.furnace(here, front="north", items=items),
            _stone_under(here))
    # A comparator toward each side, the floor lever behind it and the lamp
    # in front of it, smooth stone under the three; the twin turned round.
    for side in SIDES:
        lever, lamp = STEP[OPPOSITE6[side]], STEP[side]
        for twin, toward in (("", side), ("_twin", OPPOSITE6[side])):
            found[f"part_comparator_toward_{side}{twin}"] = (
                Part.comparator(here, toward=toward),
                [Part.lever(lever, on="down"), Part.lamp(lamp)]
                + _stone_under(lever, here, lamp))
    # A comparator toward east, the floor lever west of it, the lamp east
    # of it and a redstone block south of it, smooth stone under the four;
    # the twin subtracts.
    for twin, mode in (("", "compare"), ("_twin", "subtract")):
        found[f"part_comparator_mode{twin}"] = (
            Part.comparator(here, toward="east", mode=mode),
            [Part.lever((-1, 0, 0), on="down"), Part.lamp((1, 0, 0)),
             Part.block((0, 0, 1), "minecraft:redstone_block")]
            + _stone_under((-1, 0, 0), here, (1, 0, 0), (0, 0, 1)))
    # The fills: a chest on nothing holding n - 1 stones in stacks of 64,
    # slot by slot, the comparator east of it written powered at what that
    # reads, and the dust east of the comparator, the two on smooth stone.
    for n, stacks, level in ((124, [64, 59], 1),
                             (864, [64] * 13 + [31], 7),
                             (1728, [64] * 26 + [63], 14)):
        found[f"part_comparator_fill_{n}"] = (
            Part.comparator((1, 0, 0), toward="east", powered=True,
                            output=level),
            [Part.chest(here, front="north",
                        items=[Stack(STONE, count) for count in stacks]),
             Part.dust((2, 0, 0))] + _stone_under((1, 0, 0), (2, 0, 0)))

    # An item frame hung on the smooth stone to its side ``on``, the
    # comparator beyond the stone reading toward that side, written
    # powered at ``output``, and the dust beyond the comparator, smooth
    # stone under all four; a twin's frame turned one eighth more, hung on
    # the floor of its cell or empty.
    def framed(on, hung_on, item, turns, output):
        stone, comparator, dust = (_toward_cell(on, 1), _toward_cell(on, 2),
                                   _toward_cell(on, 3))
        return (Part.frame(here, on=hung_on, item=item, turns=turns),
                [Part.block(stone, SMOOTH_STONE),
                 Part.comparator(comparator, toward=on, powered=True,
                                 output=output),
                 Part.dust(dust)]
                + _stone_under(here, stone, comparator, dust))

    stick = Stack(STICK)
    for turns in range(8):
        found[f"part_frame_turns_{turns}"] = framed(
            "south", "south", stick, turns, turns + 1)
        found[f"part_frame_turns_{turns}_twin"] = framed(
            "south", "south", stick, (turns + 1) % 8, turns + 1)
    for side in ("north", "west", "east"):
        found[f"part_frame_on_{side}"] = framed(side, side, stick, 0, 1)
        found[f"part_frame_on_{side}_twin"] = framed(side, "down", stick,
                                                     0, 1)
    found["part_frame_item_twin"] = framed("south", "south", None, 0, 1)
    # A minecart holding one stone on a hopper sending east into a chest,
    # smooth stone under the two and under the cell west of the hopper,
    # where each twin's cart stands; and a plain minecart on the hopper,
    # holding nothing.
    below = ([Part.hopper((0, -1, 0), into="east"),
              Part.chest((1, -1, 0), front="north")]
             + _stone_under((-1, -1, 0), (0, -1, 0), (1, -1, 0)))
    for kind in ("hopper", "chest"):
        found[f"part_cart_{kind}"] = (
            Part.cart(here, kind=kind, items=one), below)
        found[f"part_cart_{kind}_twin"] = (
            Part.cart((-1, -1, 0), kind=kind, items=one), below)
    found["part_cart_plain"] = (Part.cart(here, kind="plain"), below)
    return found


#: The 54 cases of the parts that carry a signal, phase 1's, which come
#: first in ``rigs.cases()`` as they stood; the other 92 are the parts
#: that hold or carry items (:func:`item_rig_parts`).
SIGNAL_RIGS = frozenset(signal_rig_steps())

#: The failing cases whose rig is not the case their id names less
#: ``"_twin"``: the plain block's, whose rig is the lever's on east; the
#: empty item frame's, whose rig is the frame at turns 0; and the furnace's
#: holding fuel and raw iron both, the twin of the two furnaces that hold
#: one each.
TWIN_OF = {"part_block_twin": ("part_lever_on_east",),
           "part_frame_item_twin": ("part_frame_turns_0",),
           "part_furnace_rests_twin": ("part_furnace_rests_fuel",
                                       "part_furnace_rests_input")}

#: The one case that fails with no rig beside it: a plain minecart on the
#: hopper, which holds nothing for the hopper to take, so the chest stays
#: empty, as a twin's does.
NO_RIG = frozenset({"part_cart_plain"})

#: The cases whose wake -- one update to every cell, before anything is
#: worked -- changes cells, and how many, written out here by hand: the
#: twins built on a rest value the game does not keep, each of which fails
#: by it. The lamp twin's lamp, written lit with nothing powering it, goes
#: out; the chest's and the barrel's twins, empty, their comparator and
#: lamp written as their rigs' are, reading one stone -- an output of 1,
#: the lamp lit -- change the comparator and the lamp; the furnace holding
#: fuel and raw iron both lights; and each item frame twin -- its frame
#: turned an eighth further, hung on the floor under it and so facing up,
#: or empty -- changes the comparator reading it, whose output its block
#: entity holds, and the dust in front of that. Every other case's wake
#: changes nothing: so every rig, each item frame rig's among them, is
#: written at rest.
WAKE_CHANGES = {
    "part_lamp_twin": 1,
    "part_chest_twin": 2, "part_barrel_twin": 2,
    "part_furnace_rests_twin": 1,
    **{f"part_frame_turns_{turns}_twin": 2 for turns in range(8)},
    **{f"part_frame_on_{side}_twin": 2 for side in ("north", "west", "east")},
    "part_frame_item_twin": 2,
}

#: The game ticks a comparator takes to pass a signal on:
#: ``ComparatorBlock.getDelay`` returns 2 (javap 26.3).
COMPARATOR_DELAY = 2


def judged_on_its_assertions(case) -> bool:
    """Whether the harness judges ``case`` on its assertions alone, each
    copy free to leave a trace of its own: the rule the harness's
    ``deterministic_required`` states (``tools/probe_machines.py``),
    written out here clause by clause over a rig's own parts and steps.
    Something in the case draws on the level's unseeded random or spawns
    an entity: an item frame or a minecart stands in it; a step drops an
    item, as each plate's does; a dispenser holds an item or a ``put``
    step puts one in it, since a dispense may spawn or draw, and every
    dispenser case's holds one; a dropper fires into a cell holding no
    container -- no block whose block entity has a slot, by the generated
    facts -- and so sends its item out with a random motion, as the
    spilling dropper and its twin and every firing twin, its chest behind
    it, do; a hopper sends its items into a dropper or a dispenser, which
    it can hand a second stack; or a dropper's slots that hold a stack,
    with the slots its ``put`` steps name, number more than one, since
    ``getRandomSlot`` draws among them. Any other case must leave one trace
    in every copy. Every vendored case came out deterministic, so no record
    can tell this copy from a wrong one: it is held to the harness's own
    rule, rig by rig, by
    :meth:`RigTests.test_judged_on_its_assertions_is_the_harness_rule`."""
    if case.circuit.occupants or any(step[0] == "drop"
                                     for step in case.steps):
        return True
    blocks = case.circuit.blocks

    def container(cell) -> bool:
        found = block_entity_of(blocks[cell].name) if cell in blocks else None
        return found is not None and (found[1] or 0) >= 1

    put: dict = {}
    for step in case.steps:
        if step[0] == "put":
            put.setdefault(tuple(step[1]), set()).add(step[4])
    for part in case.circuit.parts:
        if part.kind == "hopper":
            into = blocks.get(_beside(part.at, part.intent["into"]))
            if into is not None and into.name in ("minecraft:dropper",
                                                  "minecraft:dispenser"):
                return True
        elif part.kind in ("dropper", "dispenser"):
            slots = ({slot for slot, _ in part.intent["items"]}
                     | put.get(part.at, set()))
            if part.kind == "dispenser" and slots:
                return True
            if len(slots) > 1:
                return True
            if part.kind == "dropper" and not container(
                    _beside(part.at, part.intent["firing"])):
                return True
    return False


def probe_machines():
    """``tools/probe_machines.py``, the harness that runs the rigs, imported
    as its own tests import it -- ``tools/`` on the path only while it
    imports, since it imports its siblings by bare name, as it does when
    run as a script -- and only by the test that asks for it, so a fault in
    the tool fails that test alone."""
    tools = os.path.join(_ROOT, "tools")
    sys.path.insert(0, tools)
    try:
        return importlib.import_module("probe_machines")
    finally:
        sys.path.remove(tools)


def rigs_of(case_id: str) -> tuple:
    """The rig or rigs a failing case is the twin of, written out: its id
    less ``"_twin"`` but for :data:`TWIN_OF`'s, and none for
    :data:`NO_RIG`'s."""
    if case_id in NO_RIG:
        return ()
    return TWIN_OF.get(case_id, (case_id[:-len("_twin")],))


def twin_changes() -> dict:
    """Where each twin differs from its rig -- by a block, by what a block
    holds, or by an entity -- written out here by hand, by twin: the part
    under test, whose intent it turns or whose contents it empties or
    fills; the chest it moves to the other side of a dropper, with the
    casing under the chest; the hopper's chest moved beside it, and the
    locked hopper's lever; the lamp a plate's twin lowers; the minecart it
    stands a cell beside its hopper; and the plain block, which becomes
    glass."""
    here = (0, 0, 0)
    found = {}
    for face in SIX:
        for kind in ("lever", "button"):
            found[f"part_{kind}_on_{face}_twin"] = {here}
        found[f"part_dispenser_firing_{face}_twin"] = {here}
        if face in ("up", "down"):
            moved = {(0, 1, 0), (0, -1, 0), (0, -2, 0)}
        else:
            front, back = STEP[face], STEP[OPPOSITE6[face]]
            moved = {front, back, _beside(front, "down"),
                     _beside(back, "down")}
        found[f"part_dropper_firing_{face}_twin"] = moved
    for face in ("down",) + SIDES:
        found[f"part_torch_on_{face}_twin"] = {here}
    for side in SIDES:
        found[f"part_repeater_toward_{side}_twin"] = {here}
        found[f"part_comparator_toward_{side}_twin"] = {here}
    for plate in ("oak_pressure_plate", "light_weighted_pressure_plate"):
        found[f"part_plate_{plate}_twin"] = {(0, -2, 0), (0, -3, 0)}
    for into in HOPPER_INTO:
        found[f"part_hopper_into_{into}_twin"] = {here}
    for turns in range(8):
        found[f"part_frame_turns_{turns}_twin"] = {here}
    for side in ("north", "west", "east"):
        found[f"part_frame_on_{side}_twin"] = {here}
    found.update({
        "part_lamp_twin": {here}, "part_dust_twin": {here},
        "part_block_twin": {(1, 0, 0)},
        "part_hopper_pulls_twin": {(0, 1, 0), (1, 0, 0)},
        "part_hopper_locked_twin": {here, (1, 0, 0)},
        "part_dropper_spills_twin": {here},
        "part_chest_twin": {here}, "part_barrel_twin": {here},
        "part_furnace_smelts_twin": {here},
        "part_blast_furnace_smelts_twin": {here},
        "part_furnace_rests_twin": {here},
        "part_comparator_mode_twin": {here},
        "part_frame_item_twin": {here},
        "part_cart_hopper_twin": {here, (-1, -1, 0)},
        "part_cart_chest_twin": {here, (-1, -1, 0)},
    })
    return found


def twin_intents() -> dict:
    """What each twin's part under test names otherwise than its rig's,
    written out here by hand, by twin: ``{argument: the twin's value}``,
    empty where the twin moves another part and keeps the part under test
    as it was. The plain block's twin, whose rig puts a lever to the game,
    is held by
    :meth:`RigTests.test_the_plain_blocks_twin_is_the_lever_rig_on_glass`.
    """
    found = {}
    for face in SIX:
        for kind in ("lever", "button"):
            found[f"part_{kind}_on_{face}_twin"] = {"on": OPPOSITE6[face]}
        found[f"part_dropper_firing_{face}_twin"] = {}
        found[f"part_dispenser_firing_{face}_twin"] = {
            "firing": OPPOSITE6[face]}
    found["part_torch_on_down_twin"] = {"on": "north"}
    for side in SIDES:
        found[f"part_torch_on_{side}_twin"] = {"on": OPPOSITE6[side]}
        found[f"part_repeater_toward_{side}_twin"] = {
            "toward": OPPOSITE6[side]}
        found[f"part_comparator_toward_{side}_twin"] = {
            "toward": OPPOSITE6[side]}
    for plate in ("oak_pressure_plate", "light_weighted_pressure_plate"):
        found[f"part_plate_{plate}_twin"] = {}
    for into in HOPPER_INTO:
        found[f"part_hopper_into_{into}_twin"] = {"into": TURNED_AWAY[into]}
    for turns in range(8):
        found[f"part_frame_turns_{turns}_twin"] = {"turns": (turns + 1) % 8}
    for side in ("north", "west", "east"):
        found[f"part_frame_on_{side}_twin"] = {"on": "down"}
    both = ((0, Stack(RAW_IRON)), (1, Stack(COAL)))
    found.update({
        "part_lamp_twin": {"lit": True}, "part_dust_twin": {"dot": True},
        "part_hopper_pulls_twin": {}, "part_hopper_locked_twin": {
            "enabled": True},
        "part_dropper_spills_twin": {"firing": "west"},
        "part_chest_twin": {"items": ()}, "part_barrel_twin": {"items": ()},
        "part_furnace_smelts_twin": {"kind": "smoker"},
        "part_blast_furnace_smelts_twin": {"kind": "smoker"},
        "part_furnace_rests_twin": {"items": both},
        "part_comparator_mode_twin": {"mode": "subtract"},
        "part_frame_item_twin": {"item": None},
        "part_cart_hopper_twin": {}, "part_cart_chest_twin": {},
    })
    return found


def static_findings() -> dict:
    """What the static signal model finds at rest in each case, written
    out here by hand: ``(faults, unjudged)``, by case id, the cells it says
    the game would change with nothing done and the cells it judges nothing
    of, each sorted. A case not named finds neither. The faults: the lamp
    twin's lamp, lit with nothing powering it, and the comparator of the
    chest's and the barrel's twins, written with an output their empty
    container does not give. The cells not judged: the buttons and the
    plates and the mode rigs' redstone block, signal sources with no rest
    rule; each frame rig's comparator, which reads where the game asks the
    level for an item frame; and the furnace holding fuel and raw iron
    both, whose burning is not followed."""
    here = (0, 0, 0)
    found = {"part_lamp_twin": ((here,), ()),
             "part_chest_twin": (((1, 0, 0),), ()),
             "part_barrel_twin": (((1, 0, 0),), ()),
             "part_furnace_rests_twin": ((), (here,)),
             "part_frame_item_twin": ((), ((0, 0, 2),))}
    for twin in ("", "_twin"):
        for face in SIX:
            found[f"part_button_on_{face}{twin}"] = ((), (here,))
        for plate in ("oak_pressure_plate", "light_weighted_pressure_plate"):
            found[f"part_plate_{plate}{twin}"] = ((), (here,))
        found[f"part_dropper_spills{twin}"] = ((), ((0, 1, 0),))
        found[f"part_comparator_mode{twin}"] = ((), ((0, 0, 1),))
        for turns in range(8):
            found[f"part_frame_turns_{turns}{twin}"] = ((), ((0, 0, 2),))
        for side in ("north", "west", "east"):
            found[f"part_frame_on_{side}{twin}"] = (
                (), (_toward_cell(side, 2),))
    return found


#: Why the static model judges nothing of a cell, by the block there, as
#: its report says it: a signal source with no rest rule; a comparator
#: reading where the game asks the level for an item frame, an entity
#: standing there; and a furnace holding fuel and what to smelt.
UNJUDGED_WHY = {
    "minecraft:stone_button":
        "no rest rule for a stone button before phase 4",
    "minecraft:oak_pressure_plate":
        "no rest rule for an oak pressure plate before phase 4",
    "minecraft:light_weighted_pressure_plate":
        "no rest rule for a light weighted pressure plate before phase 4",
    "minecraft:redstone_block":
        "no rest rule for a redstone block before phase 4",
    "minecraft:comparator":
        "where the game looks for an item frame: what it is is not judged "
        "before phase 4",
    "minecraft:furnace":
        "what its block entity's ticker burns is not followed before phase 4",
}


def _plan_view(circuit):
    """``circuit`` as the static model reads a plan alone, as the writer's
    own checks read one: its blocks, and its block entities and entities
    as the game is given them at the shipped table's DataVersion, each
    entity at its cell."""
    version = proven.DATA_VERSION
    return PlanView.of(
        dict(circuit.blocks),
        block_entities={cell: held.nbt(version)
                        for cell, held in circuit.block_entities.items()},
        entities=[occupant.nbt(version, cell=cell)
                  for cell, occupant in circuit.occupants.items()])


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
    """The rigs and twins put to the game: 146 cases on 146 layouts, every
    constructor and every value that decides where a signal goes, where an
    item goes, how long it takes or what stands at rest among them, every
    rig at rest by construction -- what the static signal model finds of
    each, and where the hopper rigs' items go, written out case by case --
    the parts of every rig of the parts that hold or carry items written
    out part for part, what each container and entity holds among them,
    every twin its rig but where it is meant to differ, and steps the
    harness compiles, all held without the game; and what the game answered
    for every one of the 146, read from the family's vendored fixture
    through ``scenario.read_verdicts`` and ``scenario.read_cases``, each
    verdict found by its case's layout digest and the digest its steps
    compile to (:meth:`pinned`)."""

    @classmethod
    def setUpClass(cls):
        cls.cases = rigs.cases()
        cls.by_id = {case.id: case for case in cls.cases}

    def test_a_hundred_and_forty_six_cases_by_id(self):
        self.assertEqual(len(self.cases), 146)
        self.assertEqual(len(self.by_id), 146, "every id once")
        for case in self.cases:
            self.assertRegex(case.id, r"\Apart_[a-z0-9_]+\Z")
            self.assertIsInstance(case, rigs.RigCase)
            failing = case.id.endswith("_twin") or case.id in NO_RIG
            self.assertEqual(case.outcome, "fail" if failing else "pass",
                             case.id)
            for rig in (rigs_of(case.id) if failing else ()):
                self.assertIn(rig, self.by_id, "a twin stands beside its rig")
                self.assertEqual(self.by_id[rig].outcome, "pass", case.id)
        counts: dict = {}
        for case in self.cases:
            kind = ("delay" if case.id.startswith("part_repeater_delay_")
                    else case.part)
            counts[kind] = counts.get(kind, 0) + 1
        self.assertEqual(counts, {"lever": 12, "button": 12, "torch": 10,
                                  "repeater": 8, "delay": 3, "plate": 4,
                                  "lamp": 2, "dust": 2, "block": 1,
                                  "hopper": 14, "dropper": 14,
                                  "dispenser": 12, "chest": 2, "barrel": 2,
                                  "furnace": 7, "comparator": 13,
                                  "frame": 23, "cart": 5})
        self.assertEqual({case.id for case in self.cases[:54]}, SIGNAL_RIGS,
                         "the rigs of the parts that carry a signal come "
                         "first, as they stood")
        self.assertEqual(rigs.RigCase._fields, ("id", "part", "intent",
                                                "circuit", "steps", "outcome"))
        # The verbs the harness compiles, in its own table's order: the two
        # lists cannot drift apart, since the harness never reads this one.
        # The verbs written out are tests/test_scenario.py's.
        self.assertEqual(rigs.STEP_VERBS, tuple(sc._RIG_VERBS))
        self.assertIs(rigs.cases(), self.cases, "built once and kept")

    def test_no_two_cases_share_a_layout(self):
        seen: dict = {}
        for case in self.cases:
            seen.setdefault(case.circuit.layout_digest(), []).append(case.id)
        self.assertEqual([ids for ids in seen.values() if len(ids) > 1], [])
        self.assertEqual(len(seen), 146)

    def test_every_constructor_and_every_deciding_value_meets_the_game(self):
        """Each value an intent argument can take that decides where a
        signal goes, where an item goes, how long it takes or what stands
        at rest is put to the game by a rig or a twin; the values are the
        constructors' own domains, so a value added without a rig fails here
        by name. An item frame hung on the block above it faces down, and a
        comparator, which reads only a frame facing the way it reads, never
        reads one facing down or up: the frame on the floor is a twin, and
        no case hangs one from a ceiling, as none turns a chest's or a
        furnace's front or a barrel's lid, which decide nothing the game
        does."""
        delays = sorted(int(value) for value in
                        properties_of("minecraft:repeater")["delay"])
        domains = {("repeater", "toward"): set(parts.COMPASS),
                   ("repeater", "delay"): set(delays),
                   ("lever", "on"): set(parts._HUNG_ON),
                   ("button", "on"): set(parts._HUNG_ON),
                   ("torch", "on"): set(parts._TORCH_ON),
                   ("dust", "dot"): set(FLAGS),
                   ("lamp", "lit"): set(FLAGS),
                   ("hopper", "into"): set(parts._HOPPER_INTO),
                   ("hopper", "enabled"): set(FLAGS),
                   ("dropper", "firing"): set(parts._SIX),
                   ("dispenser", "firing"): set(parts._SIX),
                   ("furnace", "kind"): set(parts._FURNACE_KINDS),
                   ("comparator", "toward"): set(parts.COMPASS),
                   ("comparator", "mode"): set(parts._MODES),
                   ("frame", "turns"): set(range(8)),
                   ("frame", "on"): set(parts._HUNG_ON) - {"up"},
                   ("cart", "kind"): set(MINECART_KINDS)}
        found: dict = {key: set() for key in domains}
        for case in self.cases:
            for key, value in case.intent:
                if (case.part, key) in found:
                    found[(case.part, key)].add(value)
        self.assertEqual(found, domains)
        # Every kind meets the game here, and every kind but the plain
        # block through a rig of its own: the plain block's rig is the
        # lever's on east. A piston, slime and honey meet it among the
        # motion rigs, rigs.motion_cases(), family motion, which
        # tests/test_motion_rigs.py holds: a family of their own, so that
        # these 146 stand as the game ran them.
        # The observer, the daylight detector, the trapdoor, still water,
        # the lectern, the waxed copper bulb, the painting, the note block,
        # the crop, the rail, the villager, TNT, the stream, the bubble
        # column, lava, turf, the hive, the sapling, the bed and the portal
        # have no rig at all: they meet the game in the catalog rules
        # SLICE_MET names, so that no rig sends these 146 to the game again
        # (core set, groups 1 to 3, and groups 5, 8, 9, 10, 11, 12, 14, 15
        # and 17).
        motion = {"piston", "slime", "honey"}
        sliced = set(SLICE_MET)
        self.assertEqual(sliced, {"observer", "detector", "trapdoor",
                                  "water", "lectern", "bulb", "painting",
                                  "note", "crop", "rail", "villager",
                                  "tnt", "stream", "bubbles", "lava",
                                  "turf", "hive", "sapling", "bed",
                                  "portal"})
        self.assertEqual({case.part for case in self.cases},
                         set(PART_KINDS) - {"found"} - motion - sliced)
        self.assertEqual({case.part for case in self.cases
                          if case.outcome == "pass"},
                         set(PART_KINDS) - {"found", "block"} - motion
                         - sliced,
                         "the plain block's rig is the lever's on east")
        self.assertFalse(sliced & {case.part for case in rigs.motion_cases()},
                         "no motion rig holds any of them")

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

    def test_a_twin_differs_from_its_rig_only_where_it_is_meant_to(self):
        """Each twin differs from the rig or rigs it stands beside -- by a
        block, by what a block holds, or by an entity -- at exactly the
        cells :func:`twin_changes` writes out, holds the same parts, and
        names the part under test otherwise only as :func:`twin_intents`
        writes out: so a twin keeps every lever, button, lamp, container and
        entity its rig works with, turns or empties or moves the one thing
        it is built on, and fails by what it does."""
        changes = twin_changes()
        intents = twin_intents()
        twins = sorted(case.id for case in self.cases
                       if case.outcome == "fail" and case.id not in NO_RIG)
        self.assertEqual(sorted(changes), twins)
        self.assertEqual(sorted(intents), sorted(set(twins)
                                                 - {"part_block_twin"}))
        for twin_id in twins:
            twin = self.by_id[twin_id].circuit
            for rig_id in rigs_of(twin_id):
                with self.subTest(twin=twin_id, rig=rig_id):
                    rig = self.by_id[rig_id].circuit
                    cells = (set(rig.blocks) | set(twin.blocks)
                             | set(rig.occupants) | set(twin.occupants))
                    differ = {cell for cell in cells
                              if rig.blocks.get(cell) != twin.blocks.get(cell)
                              or rig.block_entities.get(cell)
                              != twin.block_entities.get(cell)
                              or rig.occupants.get(cell)
                              != twin.occupants.get(cell)}
                    self.assertEqual(differ, changes[twin_id])
                    self.assertEqual(
                        sorted(part.kind for part in twin.parts),
                        sorted(part.kind for part in rig.parts))
                    if twin_id == "part_block_twin":
                        continue
                    ours = dict(self.by_id[rig_id].intent)
                    self.assertEqual(self.by_id[twin_id].part,
                                     self.by_id[rig_id].part)
                    self.assertEqual(
                        {key: value for key, value in self.by_id[twin_id].intent
                         if ours[key] != value}, intents[twin_id])

    def test_every_rig_is_unplaced_and_at_rest_by_construction(self):
        """Every circuit is unplaced and its dust settled: the wire rule
        over the settled circuit, read with its block entities, so that a
        comparator's declared output reaches the dust in front of it,
        derives every dust's sides and power as they stand. A twin may
        declare a rest value the game will not keep -- the lit lamp nothing
        powers, the output an empty chest or a frame turned otherwise does
        not give -- which is what makes it fail."""
        from heaton_voxel.craft.redstone import settle_wires, wire_sides

        wired = 0
        for case in self.cases:
            circuit = case.circuit
            self.assertIsNone(circuit.frame, case.id)
            self.assertEqual(circuit.name, case.id)
            view = _plan_view(circuit)
            for cell in circuit.wire_cells:
                wired += 1
                self.assertEqual(wire_sides(view, cell), circuit.blocks[cell])
            if circuit.wire_cells:
                self.assertEqual(settle_wires(view, circuit.wire_cells),
                                 {cell: int(circuit.blocks[cell]
                                            .properties["power"])
                                  for cell in circuit.wire_cells})
        self.assertEqual(wired, 28, "the dust rig and its twin, the 23 item "
                                    "frame cases and the 3 fills")

    def test_each_comparator_is_written_with_the_output_its_rig_reads(self):
        """Each comparator of a rig declares, at rest, the output of what it
        reads, written out here: one stone in a chest's or a barrel's 27
        slots reads 1; a chest holding n - 1 stones, filled slot by slot in
        stacks of 64, reads 1, 7 and 14 at the fills of 124, 864 and 1728
        (the game's float formula, ``floor(14 f) + 1`` of the fraction ``f``
        of it filled); an item frame holding a stick turned ``r`` eighths
        gives ``r + 1``; and one a lever feeds rests at 0. Powered exactly
        where its output is not 0. A twin declares what its rig does; and
        each fill's chest holds n - 1 stones."""
        here = (0, 0, 0)
        expected = {}
        for twin in ("", "_twin"):
            for kind in ("chest", "barrel"):
                expected[f"part_{kind}{twin}"] = {(1, 0, 0): 1}
            for turns in range(8):
                expected[f"part_frame_turns_{turns}{twin}"] = {
                    (0, 0, 2): turns + 1}
            for side in ("north", "west", "east"):
                expected[f"part_frame_on_{side}{twin}"] = {
                    _toward_cell(side, 2): 1}
            for side in SIDES:
                expected[f"part_comparator_toward_{side}{twin}"] = {here: 0}
            expected[f"part_comparator_mode{twin}"] = {here: 0}
        expected["part_frame_item_twin"] = {(0, 0, 2): 1}
        for n, level in ((124, 1), (864, 7), (1728, 14)):
            expected[f"part_comparator_fill_{n}"] = {(1, 0, 0): level}
            chest = self.by_id[f"part_comparator_fill_{n}"].circuit
            self.assertEqual(chest.block_entities[here].count(STONE), n - 1)
            self.assertEqual(chest.block_entities[here].count(), n - 1)
        found = {}
        for case in self.cases:
            for part in case.circuit.parts:
                if part.kind != "comparator":
                    continue
                found.setdefault(case.id, {})[part.at] = part.intent["output"]
                self.assertEqual(part.intent["powered"],
                                 part.intent["output"] > 0, case.id)
                self.assertEqual(part.contents,
                                 Contents.comparator(part.intent["output"]))
        self.assertEqual(found, expected)

    def test_steps_are_in_the_neutral_vocabulary(self):
        """Each step a tuple of a verb and its arguments, exactly one of the
        verb's lengths, a name only on a verb that measures, last and never
        None; each case woken first, a wake that changes nothing, after a
        snapshot where it compares itself with one, and every comparison
        with a snapshot it took before; each stimulus finds the block it
        works -- a lever, a button, a plate, a container with the slot it
        puts into -- and each observation what it watches: a block with
        every property it asks, at a value its block takes, a lever and a
        lamp for a delay, a container it counts, a cell left empty for the
        block that is to stand there, a box kept clear for the items that
        are to lie in it. So a twin fails by what it does, never by a
        missing block. Props are read-only maps of property names to
        values."""
        for case in self.cases:
            blocks = case.circuit.blocks
            if case.steps[0] == ("snapshot", "rest"):
                self.assertEqual(case.steps[1], ("wake", 0), case.id)
            else:
                self.assertEqual(case.steps[0], ("wake", 0), case.id)
            taken = set()
            for step in case.steps:
                verb = step[0]
                self.assertIn(verb, rigs.STEP_VERBS, case.id)
                self.assertIn(len(step), VERB_LENGTHS[verb], (case.id, step))
                if len(step) > VERB_LENGTHS[verb][0]:
                    self.assertRegex(step[-1], r"\A[a-z][a-z0-9_]*\Z")
                if verb in STIMULATED:
                    self.assertIn(STIMULATED[verb],
                                  classes_of(blocks[step[1]].name),
                                  (case.id, step))
                if verb == "drop":
                    self.assertEqual(step[2:], (STONE, 1))
                if verb in ("put", "holds"):
                    held = block_entity_of(blocks[step[1]].name)
                    self.assertGreaterEqual(held[1], 1, (case.id, step))
                    if verb == "put":
                        self.assertLess(step[4], held[1], (case.id, step))
                        self.assertEqual(check_item(step[2]), step[2])
                if verb == "expect":
                    values = properties_of(blocks[step[1]].name)
                    for key, value in step[2].items():
                        self.assertIn(value, values[key], (case.id, step))
                    self.assertIsInstance(step[3], int)
                if verb == "delay":
                    self.assertEqual(blocks[step[1]].name, "minecraft:lever")
                    self.assertEqual(blocks[step[3]].name,
                                     "minecraft:redstone_lamp")
                if verb == "block":
                    self.assertNotIn(step[1], blocks, (case.id, step))
                    self.assertNotIn(step[1], case.circuit.occupants)
                    self.assertIn(step[2], BLOCK_IDS)
                if verb == "lies":
                    low, high = step[1], step[2]
                    box = {(x, y, z) for x in range(low[0], high[0] + 1)
                           for y in range(low[1], high[1] + 1)
                           for z in range(low[2], high[2] + 1)}
                    self.assertEqual(
                        {cell: case.circuit.volume.get(cell) for cell in box},
                        dict.fromkeys(box, "drop"), (case.id, step))
                if verb == "snapshot":
                    taken.add(step[1])
                if verb == "unchanged":
                    self.assertIn(step[1], taken, (case.id, step))
                for props in step[2:]:
                    if not hasattr(props, "items"):
                        continue
                    self.assertTrue(all(isinstance(key, str)
                                        and isinstance(value, str)
                                        for key, value in props.items()))
                    with self.assertRaises(TypeError):
                        props["lit"] = "maybe"

    def test_every_cases_steps_are_as_written_out(self):
        """What each case puts to the game, step for step, as
        :func:`rig_steps` writes it out: the expectations' properties and
        bounds, each delay's ticks, each put's item, count and slot, each
        count asked and its bound, each measure's name, a twin's steps its
        rig's but where its chest stands elsewhere, and every rig of a
        control ending on its lamp's other state. A verdict is pinned to
        these steps' digest, so one mistaken here would be run, and
        pinned."""
        written = rig_steps()
        self.assertEqual(len(written), 146)
        self.assertEqual(sorted(self.by_id), sorted(written))
        for case in self.cases:
            with self.subTest(case=case.id):
                self.assertEqual(case.steps, written[case.id])

    def test_every_item_cases_parts_are_as_written_out(self):
        """What each case of the parts that hold or carry items lays before
        the game, part for part, as :func:`item_rig_parts` writes it out:
        the part it puts to the game, which its ``part`` and ``intent``
        name, and every other part of its circuit, each equal to the
        constructor call written there -- every block, the way it faces and
        its rest values, what every container holds and in which slot,
        where every hopper sends, every item frame's item and turns, and
        every minecart's kind and cargo; the block entities and the
        entities it gives the game, exactly its parts'; and the cells it
        keeps clear, the spilling dropper's box and no other. A verdict is
        pinned to this layout, and nothing else here reads what a dropper,
        a dispenser or a cart holds, or where the hopper under a furnace or
        a cart sends what it takes: a rig laid otherwise would be put to
        the game as it stands."""
        written = item_rig_parts()
        self.assertEqual(sorted(written),
                         sorted(set(self.by_id) - SIGNAL_RIGS))
        box = {(x, y, z): "drop" for x in range(1, 7) for y in (0, 1)
               for z in range(-2, 3)}
        for case in self.cases:
            if case.id in SIGNAL_RIGS:
                continue
            with self.subTest(case=case.id):
                under, others = written[case.id]
                laid = [under, *others]
                circuit = case.circuit
                self.assertEqual((case.part, case.intent),
                                 (under.kind, tuple(under.intent.items())))
                self.assertEqual(len(circuit.parts), len(laid))
                self.assertEqual(
                    {(part.at, part.kind): part for part in circuit.parts},
                    {(part.at, part.kind): part for part in laid})
                self.assertEqual(
                    dict(circuit.block_entities),
                    {part.at: part.contents for part in laid
                     if part.contents is not None})
                self.assertEqual(
                    dict(circuit.occupants),
                    {part.at: part.occupant for part in laid
                     if part.occupant is not None})
                self.assertEqual(
                    dict(circuit.volume),
                    box if case.id.startswith("part_dropper_spills") else {})

    def test_every_part_hangs_or_stands_on_a_block_of_its_rig(self):
        """A lever, a button or a torch hangs on a full block of its own
        circuit, the rig's smooth stone or the twin's glass, or the dropper
        a button on it fires; a plate, a repeater, a comparator and dust
        stand on one; an item frame hangs on a block of smooth stone, the
        floor of it for a frame twin hung on the floor; and a minecart
        stands on the hopper it is to be emptied by, or on the smooth stone
        beside it: each case is self-supporting."""
        stone = BlockState("minecraft:smooth_stone")
        for case in self.cases:
            blocks = case.circuit.blocks
            for part in case.circuit.parts:
                held = (stone, BlockState("minecraft:glass"))
                if part.kind in ("lever", "button", "torch", "frame"):
                    on = part.intent["on"]
                    if part.kind == "frame":
                        held = (stone,)
                    elif case.id.startswith("part_dropper_spills"):
                        held = (blocks[(0, 0, 0)],)
                elif part.kind in ("plate", "repeater", "comparator", "dust"):
                    on = "down"
                elif part.kind == "cart":
                    below = blocks.get(_beside(part.at, "down"))
                    self.assertIn(getattr(below, "name", None),
                                  ("minecraft:hopper", stone.name),
                                  (case.id, part))
                    continue
                else:
                    continue
                self.assertIn(blocks.get(_beside(part.at, on)), held,
                              (case.id, part))

    def test_rigs_build_nothing_when_imported_and_import_no_harness(self):
        path = rigs.__file__
        with open(path, encoding="utf-8") as handle:
            tree = ast.parse(handle.read(), filename=path)
        defined = {node.name for node in tree.body
                   if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
        builders = defined | {"Circuit", "Part", "Net", "Stack"}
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

    # -- what the static signal model finds ------------------------------------

    def test_each_case_compiles_as_the_harness_compiles_it(self):
        """Each case, laid as the schematic its circuit writes at the
        shipped table's DataVersion and its steps compiled, is one case the
        harness takes in the frame every rig runs in -- every cell a step
        names in the layout's box or the margin round it, every put and
        count at a container of the layout, every put into a slot it has,
        woken at rest before it is worked -- pinned by the circuit's layout
        digest, which is the schematic's own digest: what the game is
        given, its block entities and entities with it, is what is
        pinned."""
        version = proven.DATA_VERSION
        frame = Frame((0, 0, 0), RIG_FRAME[0], mirrored=RIG_FRAME[1])
        self.assertEqual(sum(1 for case in self.cases
                             if case.circuit.block_entities
                             or case.circuit.occupants), 92,
                         "every case of the parts that hold or carry items")
        for case in self.cases:
            with self.subTest(case=case.id):
                circuit = case.circuit
                placed = circuit.turned(frame)
                layout = placed.to_schematic(version)
                # Where local (0, 0, 0) stands in the layout: a frame's
                # origin is the floor block under it.
                origin = tuple(a - b for a, b in zip(
                    placed.world_cell((0, 0, 0)), placed.box()[0]))
                compiled = sc.compile_cases(
                    case.id, "parts", layout,
                    sc.compile_rig_steps(case.steps), origin=origin,
                    expect=case.outcome, frames=(RIG_FRAME,),
                    pin=circuit.layout_digest())
                self.assertEqual(len(compiled), 1)
                pin = circuit.layout_digest()
                self.assertEqual((compiled[0].pin, compiled[0].placed,
                                  placed.placed_digest()), (pin, pin, pin))
                self.assertEqual(sc.schematic_digest(layout), pin)
                self.assertEqual(len(sc.layout_block_entities(layout)),
                                 len(circuit.block_entities))
                self.assertEqual(len(sc.layout_entities(layout)),
                                 len(circuit.occupants))

    def test_what_the_static_model_finds_at_rest_is_the_hand_tables(self):
        """Each case read as the writer's checks read a plan
        (``redstone.rest_state`` over its blocks, block entities and
        entities) finds what :func:`static_findings` writes out: no fault in
        any rig, and in a twin only the one it is built on; every hopper,
        dropper, dispenser and comparator judged, but a comparator reading
        where the game asks the level for an item frame; every chest,
        barrel and furnace judged at rest, but the furnace holding fuel and
        raw iron both, whose burning is not followed; and nothing else left
        unjudged but the buttons, the plates and the redstone block, which
        have no rest rule. So a rig is written at rest as the game's own
        rules see it, and a twin's fault is the one it was built to
        have."""
        table = static_findings()
        self.assertLessEqual(set(table), set(self.by_id))
        for case in self.cases:
            with self.subTest(case=case.id):
                report = redstone.rest_state(_plan_view(case.circuit))
                faults = tuple(fault.cell for fault in report.faults)
                unjudged = tuple(each.cell for each in report.unjudged)
                self.assertEqual((faults, unjudged),
                                 table.get(case.id, ((), ())))
                for each in report.unjudged:
                    self.assertIn(UNJUDGED_WHY[each.block.name], each.reason)
                for fault in report.faults:
                    if fault.block.name == "minecraft:comparator":
                        self.assertEqual((fault.props, fault.block_entity),
                                         (("powered",), ("OutputSignal",)))
                    else:
                        self.assertEqual(fault.props, ("lit",))

    def test_each_hopper_rig_declares_the_route_its_items_take(self):
        """Each of the five hopper rigs and its twin declares one items net,
        from the hopper to the chest it should feed -- the one the game is
        asked to fill -- and the item routes the static model follows
        reach the chest in every rig and in no twin, whose hopper faces no
        container and strands what is put in it. No other case declares a
        net."""
        judged = 0
        for case in self.cases:
            with self.subTest(case=case.id):
                nets = case.circuit.nets
                if not case.id.startswith("part_hopper_into_"):
                    self.assertEqual(nets, ())
                    continue
                judged += 1
                into = case.id[len("part_hopper_into_"):]
                into = into[:-len("_twin")] if into.endswith("_twin") else into
                chest = STEP[into]
                self.assertEqual(nets, (Net("items", ((0, 0, 0),), (chest,),
                                            kind="items"),))
                found = redstone.unreached_items(
                    _plan_view(case.circuit),
                    [(net.name, net.sources, net.sinks) for net in nets],
                    cells=list(case.circuit.blocks))
                self.assertEqual(
                    sorted((each.kind, each.cell) for each in found),
                    [] if case.outcome == "pass" else
                    sorted([("unreached", chest), ("stranded", (0, 0, 0))]))
        self.assertEqual(judged, 10, "the five hopper rigs and their twins")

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
        """The family's fixture holds each of the 146 cases once, under its
        id, in the frame every rig runs in and as the scenario ``rig``, on
        the 146 layouts the rigs build, no two on one, and for the game the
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
        self.assertEqual(len({record.pin for record in records}), 146,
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
        rig passed, holding in every copy of every run, and every twin, and
        the plain minecart's case, failed in every copy -- by what it does:
        its first failure is an observation of its own cells, never a
        stimulus that met no lever, button, plate or container."""
        table, _ = vendored()
        held = failed = 0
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
                    held += 1
                    continue
                self.assertEqual(record.held, 0, "a twin fails in every copy")
                self.assertRegex(verdict.failed, r"\Arig: ")
                self.assertNotRegex(verdict.failed,
                                    r"\Arig: the (use|press|drop|pulse|put)\b",
                                    "a twin fails by what it does, never by "
                                    "a missing block")
                failed += 1
        self.assertEqual((held, failed), (75, 71),
                         "75 rigs, 70 twins and the plain minecart's case")

    def test_every_wake_changed_nothing_but_the_twins_that_fail_by_it(self):
        """Each case's wake -- one update to every cell, before anything is
        used -- changed no cell, every rig's and every item frame rig's
        among them, so a rig was written at rest and a twin fails by what
        it does; all but the twins built on a rest value the game does not
        keep (:data:`WAKE_CHANGES`), whose wake changed as many cells as is
        written out there, which is how each fails: its failure is its
        wake."""
        table, _ = vendored()
        self.assertLessEqual(set(WAKE_CHANGES), set(self.by_id))
        for case in self.cases:
            with self.subTest(case=case.id):
                changed = WAKE_CHANGES.get(case.id, 0)
                self.assertEqual(self.recorded(case).wake_changes, changed)
                if not changed:
                    continue
                self.assertEqual(case.outcome, "fail", "only a twin")
                verdict = self.pinned(case.id, case.circuit, case.steps, table)
                self.assertTrue(verdict.failed.startswith(
                    f"rig: the wake changed {changed} cells, first "),
                    verdict.failed)

    def test_every_delay_step_measured_two_ticks_a_delay(self):
        """A repeater at delay k lights its lamp 2k game ticks after its
        lever is pulled, and a comparator 2 (:data:`COMPARATOR_DELAY`).
        Each case recorded the measures its compiled scenario names and no
        other; every rig's delay step measured ``delay_1`` = 2 in each
        ``part_repeater_toward_{d}`` and 2k in each
        ``part_repeater_delay_{k}`` -- the ticks its step asked, and twice
        the ``delay`` of the repeater in its layout -- and 2 in each
        ``part_comparator_toward_{d}``, the one comparator between its
        lever and its lamp; and a twin's lamp never lit, so its delay
        measured nothing, as no measure of a failing case did."""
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
                states = case.circuit.blocks.values()
                delays = [2 * int(state.properties["delay"])
                          for state in states
                          if state.name == "minecraft:repeater"]
                delays += [COMPARATOR_DELAY for state in states
                           if state.name == "minecraft:comparator"]
                self.assertEqual(len(delays), 1, "one diode")
                self.assertEqual(record.measures["delay_1"], delays[0])
                measured[case.id] = record.measures["delay_1"]
        expected = {f"part_repeater_toward_{side}": 2 for side in SIDES}
        expected.update({f"part_repeater_delay_{k}": 2 * k for k in (2, 3, 4)})
        expected.update({f"part_comparator_toward_{side}": COMPARATOR_DELAY
                         for side in SIDES})
        self.assertEqual(measured, expected)

    def test_each_case_ran_two_launches_of_five_repeats(self):
        """How far each verdict reaches: every case ran in 2 launches of 5
        repeats, one copy an execution, but the 28 cases holding dust --
        the dust and its twin, the 3 fills and the 23 item frame cases, the
        only positional ones, since none holds a piston -- each of which
        placed a copy at each of the 256 interior hash classes and at 16
        seam residues in every execution: 1,460 executions and 77,340
        copies in all. Every case is deterministic but those the harness
        judges on their assertions alone (:func:`judged_on_its_assertions`),
        whose copies may each leave a trace of their own."""
        table, _ = vendored()
        executions = copies = positional = 0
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
                    positional += 1
                self.assertEqual(record.copies,
                                 verdict.launches * verdict.repeats * each)
                if not judged_on_its_assertions(case):
                    self.assertTrue(record.deterministic)
                    self.assertTrue(verdict.deterministic)
                executions += verdict.launches * verdict.repeats
                copies += record.copies
        self.assertEqual((executions, copies, positional), (1460, 77340, 28))

    def test_judged_on_its_assertions_is_the_harness_rule(self):
        """The hand copy above that lets a case off the determinism check,
        :func:`judged_on_its_assertions`, lets off exactly the cases the
        harness does: for every rig it says the opposite of the harness's
        own ``deterministic_required`` over the case the harness compiles
        to run it (``rig_cases``, in the one frame every rig runs in).
        Every vendored case came out deterministic, so no record can tell a
        right copy from a wrong one, and a copy that let off a case the
        harness holds to one trace would drop that case's check with no
        test failing; for a twin nothing else would catch it, since split
        traces leave a fail a fail, never ``varies``. 52 of the 146 are let
        off: the 28 holding an item frame or a minecart; the 4 plate cases,
        whose steps drop an item; the 12 dispenser cases, each holding an
        item; and the 8 dropper cases that fire into no container, the six
        firing twins and the spill and its twin."""
        pm = probe_machines()
        harness: dict = {}
        for compiled in pm.rig_cases():
            harness.setdefault(compiled.rule, []).append(compiled)
        self.assertEqual(set(harness), set(self.by_id))
        let_off = set()
        for case in self.cases:
            with self.subTest(case=case.id):
                self.assertEqual(len(harness[case.id]), 1, "one frame")
                compiled = harness[case.id][0]
                self.assertEqual((compiled.facing, compiled.mirrored),
                                 RIG_FRAME)
                self.assertEqual(compiled.pin, case.circuit.layout_digest())
                judged = judged_on_its_assertions(case)
                self.assertEqual(judged,
                                 not pm.deterministic_required(compiled))
                if judged:
                    let_off.add(case.id)
        self.assertEqual(len(let_off), 52)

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


class StockTests(unittest.TestCase):
    """``machines/stock.py``, the one hand-written machine file that names
    item ids, and the entity types a machine scenario spawns or a rule's
    pens name: each item id one the game's item registry holds at every game
    it was read at, each entity type one the game saves at each of them but
    the frostbite, which 26.2 and 26.3 lack (:attr:`LACKED`), what each is
    for held to the registry's own facts, and a file that imports nothing."""

    NAMES = ("BAMBOO", "BEEF", "BONE", "BOOK", "BUCKET", "CARGO", "CARROT",
             "COOKED_CHICKEN", "COUNTER", "DISPENSED", "EGG", "FEATHER",
             "FILTER", "FRAMED", "FUEL", "GOLD_NUGGET", "HELD",
             "HONEYCOMB", "IRON", "LEATHER", "PAINTING",
             "POISONOUS_POTATO", "POPPY", "POTATO", "ROCKET",
             "ROTTEN_FLESH", "SHEARS", "SKELETON_SPAWN_EGG", "SMELTABLE",
             "SMELTED", "SMELTS", "SORTED_FIRST", "SORTED_SECOND",
             "SORTED_THIRD", "STRAY", "STRAY_ELSE", "WART", "WATER_BUCKET",
             "WHEAT", "WHEAT_SEEDS", "WOOL", "ZOMBIE_SPAWN_EGG")

    #: The names that are entity types, not items: held by
    #: :func:`check_entity`, never through the item registry.
    ENTITIES = ("ARROW", "BAT", "BEE", "BOGGED", "CAVE_SPIDER", "COW",
                "CREEPER", "DROWNED", "ENDERMAN", "EXPERIENCE_ORB",
                "FROSTBITE", "HEN", "HUSK", "IRON_GOLEM", "ITEM_ENTITY",
                "PARCHED", "RIDER", "SHEEP", "SKELETON", "SLIME", "SPIDER",
                "STRAY_SKELETON", "SULFUR_CUBE", "VILLAGER", "WITCH",
                "ZOMBIE", "ZOMBIE_HORSE", "ZOMBIE_VILLAGER",
                "ZOMBIFIED_PIGLIN")

    #: The entity names whose id an item shares: a hen is
    #: ``minecraft:chicken``, which is raw chicken's item id too, and an
    #: arrow in flight is ``minecraft:arrow``, as the item is. Each is held
    #: as an entity all the same, and no other entity name may be an item's.
    ITEM_TOO = ("ARROW", "HEN")

    #: The entity names some game read lacks, each with the DataVersions
    #: that refuse it: the frostbite is new in 26.4, so 26.2 and 26.3 have
    #: none. Every other name is held at every game.
    LACKED = {"FROSTBITE": (4903, 5023)}

    def test_it_names_these_items_and_nothing_else(self):
        named = sorted(self.NAMES + self.ENTITIES)
        self.assertEqual(sorted(stock.__all__), named)
        self.assertEqual(sorted(name for name in vars(stock)
                                if not name.startswith("_")), named)

    def test_every_entity_is_one_the_game_saves_in_every_game(self):
        # But where LACKED names a game that has none, which must refuse it.
        self.assertLessEqual(set(self.LACKED), set(self.ENTITIES))
        for versions in self.LACKED.values():
            self.assertLess(set(versions), set(item_registry.VERSIONS))
        for name in self.ENTITIES:
            value = getattr(stock, name)
            with self.subTest(name=name, entity=value):
                self.assertIsInstance(value, str)
                self.assertTrue(value.startswith("minecraft:"))
                if name in self.ITEM_TOO:
                    self.assertIn(value, item_registry.ITEM_IDS)
                else:
                    self.assertNotIn(value, item_registry.ITEM_IDS)
                self.assertEqual(check_entity(value), value)
                for version in item_registry.VERSIONS:
                    if version in self.LACKED.get(name, ()):
                        with self.assertRaises(IllegalItem):
                            check_entity(value, data_version=version)
                        continue
                    self.assertEqual(check_entity(value,
                                                  data_version=version),
                                     value)

    def test_every_id_is_an_item_the_game_has_in_both_games(self):
        # SMELTS is pairs, (ore, ingot); every other name one id. Each id of
        # each pair is held to the registry as a lone id is.
        for name in self.NAMES:
            value = getattr(stock, name)
            if name == "SMELTS":
                self.assertIsInstance(value, tuple)
                self.assertTrue(value)
                for pair in value:
                    self.assertIsInstance(pair, tuple)
                    self.assertEqual(len(pair), 2, pair)
                values = [item for pair in value for item in pair]
            else:
                values = [value]
            for item in values:
                with self.subTest(name=name, item=item):
                    self.assertIsInstance(item, str)
                    self.assertTrue(item.startswith("minecraft:"))
                    self.assertIn(item, item_registry.ITEM_IDS)
                    self.assertEqual(check_item(item), item)
                    for version in item_registry.VERSIONS:
                        self.assertEqual(check_item(item,
                                                    data_version=version),
                                         item)
                    self.assertEqual(Stack(item).item, item)

    def test_what_each_item_is_for(self):
        for version in item_registry.VERSIONS:
            self.assertEqual(item_registry.max_stack_size(stock.CARGO,
                                                          version), 64,
                             "the cargo stacks to 64")
        self.assertNotIn(stock.CARGO, BLOCK_IDS,
                         "no block shares the cargo's id")
        for value in (stock.FRAMED, stock.FUEL, stock.SMELTABLE,
                      stock.SMELTED):
            self.assertNotIn(value, BLOCK_IDS, value)
        self.assertIn(stock.DISPENSED, BLOCK_IDS,
                      "what a dispenser places in front of it is a block")
        self.assertEqual(item_registry.item_of(stock.DISPENSED),
                         stock.DISPENSED)
        self.assertIn("ShulkerBoxBlock", classes_of(stock.DISPENSED))
        self.assertEqual(item_registry.max_stack_size(stock.HELD), 64)
        # An item sorter's kinds, its strays and its filter's sticks: each
        # stacks to 64 in both games, as its filter is counted for, and no
        # block shares its id, so a count in a chest is items moved; the
        # kinds and the strays are five different items, none the filter's.
        sorter = (stock.SORTED_FIRST, stock.SORTED_SECOND,
                  stock.SORTED_THIRD, stock.STRAY, stock.STRAY_ELSE)
        for value in sorter + (stock.FILTER,):
            for version in item_registry.VERSIONS:
                self.assertEqual(item_registry.max_stack_size(value, version),
                                 64, value)
            self.assertNotIn(value, BLOCK_IDS, value)
        self.assertEqual(len(set(sorter)), 5)
        self.assertNotIn(stock.FILTER, sorter)
        # What HopperClock passes between its hoppers: up to 64 of it are
        # one slot, so a hopper holding them reads at most 3, and no block
        # shares its id.
        for version in item_registry.VERSIONS:
            self.assertEqual(item_registry.max_stack_size(stock.COUNTER,
                                                          version), 64)
        self.assertNotIn(stock.COUNTER, BLOCK_IDS)
        # Group 5's two: the book a lectern holds is the written book
        # contents.Book writes, and what a painting drops is the painting
        # item; neither is a block.
        self.assertEqual(stock.BOOK, "minecraft:written_book")
        self.assertEqual(Contents.lectern(Book(1), page=0).book.item,
                         stock.BOOK)
        self.assertEqual(stock.PAINTING, "minecraft:painting")
        for value in (stock.BOOK, stock.PAINTING):
            self.assertNotIn(value, BLOCK_IDS, value)
        # Group 8's two: what a firework show's dispensers fire, a rocket
        # stacking to 64 that is no block, and what a bamboo farm's chest
        # gathers, the item a stalk drops, which is the stalk's own id.
        self.assertEqual(stock.ROCKET, "minecraft:firework_rocket")
        self.assertNotIn(stock.ROCKET, BLOCK_IDS)
        self.assertEqual(stock.BAMBOO, "minecraft:bamboo")
        self.assertIn(stock.BAMBOO, BLOCK_IDS)
        self.assertEqual(item_registry.item_of(stock.BAMBOO), stock.BAMBOO)
        for value in (stock.ROCKET, stock.BAMBOO):
            for version in item_registry.VERSIONS:
                self.assertEqual(item_registry.max_stack_size(value, version),
                                 64, value)
        # Group 17's: what a golem drops, an ingot and a poppy, and what a
        # zombified piglin drops beside its flesh, each stacking to 64; the
        # poppy alone is a block too, the flower's own id. And the three it
        # works with, by the ids the game gives them.
        self.assertEqual((stock.IRON, stock.POPPY, stock.GOLD_NUGGET),
                         ("minecraft:iron_ingot", "minecraft:poppy",
                          "minecraft:gold_nugget"))
        for value in (stock.IRON, stock.POPPY, stock.GOLD_NUGGET):
            for version in item_registry.VERSIONS:
                self.assertEqual(item_registry.max_stack_size(value, version),
                                 64, value)
        self.assertNotIn(stock.IRON, BLOCK_IDS)
        self.assertNotIn(stock.GOLD_NUGGET, BLOCK_IDS)
        self.assertEqual(item_registry.item_of(stock.POPPY), stock.POPPY)
        self.assertEqual((stock.VILLAGER, stock.IRON_GOLEM,
                          stock.ZOMBIFIED_PIGLIN),
                         ("minecraft:villager", "minecraft:iron_golem",
                          "minecraft:zombified_piglin"))

    def test_it_imports_nothing(self):
        with open(stock.__file__, encoding="utf-8") as handle:
            tree = ast.parse(handle.read(), filename=stock.__file__)
        self.assertEqual([node.lineno for node in ast.walk(tree)
                          if isinstance(node, (ast.Import, ast.ImportFrom))],
                         [])


if __name__ == "__main__":
    unittest.main()
