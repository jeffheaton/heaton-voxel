#!/usr/bin/env python3
"""The level stage: ask the game's own piston code what the motion model
answers, over the grid level and inside the test server, and hold the
model to it.

``heaton_voxel.craft.motion`` ports three things of the game's line by
line -- ``PistonBaseBlock.isPushable``, ``PistonStructureResolver`` and a
piston's quasi-power -- and ``heaton_voxel.craft.redstone`` a piston's and
an arm's updates. Each takes a ``Level``: ``isPushable`` reads of it only
its floor, its top and its world border, the resolver only its blocks and
``isPushable`` (javap, 26.3, ``PistonBaseBlock.isPushable`` 0-205,
``PistonStructureResolver``). So the questions are asked through the
signal model's own Java, ``tools/gametest/RedstoneProbe.java``, over the
grid level it generates, which answers a case's blocks and the floor,
height and border an exchange's ``level.txt`` states
(``probe_redstone.write_exchange``), and records the block event a
piston's ``checkIfExtend`` sends without making it. The model answers each
question through ``fixtures.level_cases.answer``, the one adapter the
tests read the committed sample through too.

**The sweeps**, drawn as the signal model's probe draws them
(``probe_redstone.Dice``, keyed on the sweep's number of
:data:`SWEEP_IDS` and the case's index), so every run asks the same cases:

* ``pushable`` -- every block state the game has, alone at the origin with
  nothing placed, asked :data:`PUSH_ASKS`: six push directions, breaking
  allowed or not, the piston facing the push or its opposite;
* ``rows`` -- one state of each push signature (:func:`representatives`)
  at the overworld's and the nether's floor and top and one cell past
  each, and at the four edges of the default border and of a border five
  wide (:data:`fixtures.level_cases.SMALL`), which only the grid is asked;
* ``resolver`` -- 20,480 configurations round a piston at the origin, in
  four parts (:data:`PARTS`): 5x5x5 cubes filled at random; slime and honey
  blobs grown from the cell the resolver starts at; strips fifteen long,
  so a line reaches the limit of twelve; and U shapes built to walk a line
  into a cell already listed -- a line the piston pushes, a sticky block at
  its end, and a sticky arm that comes back round to push a second line
  into the block over that end (:func:`resolver_case`) -- each asked
  ``resolve`` extending or retracting and compared on the result and on
  both lists in order, whether or not it resolved;
* ``piston`` -- 4,096 pistons and arms among sources of power and the
  motion pool, asked quasi-power, the neighbor update, the six shape
  updates and, of a retracted piston, ``resolve``; of an arm, ``survives``;
* ``hand`` -- 48 cases written down whole with the answers expected, each
  naming a twin that must answer a question they share otherwise:

  a_line_of_twelve_is_pushed, a_line_of_thirteen_is_not,
  twelve_by_branches_are_pushed, thirteen_by_branches_are_not,
  slime_drags_what_stands_beside_it, stone_drags_nothing,
  a_second_sticky_block_adds_its_own_line,
  a_stone_branch_drags_no_further, what_stands_behind_a_branch_comes_too,
  a_branch_that_meets_the_piston_blocks, a_branch_over_the_piston_moves,
  honey_does_not_drag_slime, slime_over_honey_stays, a_chest_blocks,
  a_stone_is_pushed, a_retracted_piston_is_pushed,
  an_extended_piston_blocks, obsidian_blocks_the_line,
  bedrock_blocks_the_line, two_stones_are_pushed, a_torch_is_destroyed,
  a_shulker_box_is_destroyed, glazed_terracotta_is_pushed_in_line,
  glazed_terracotta_is_not_dragged, a_sticky_piston_pulls_what_sticks,
  nothing_two_ahead_pulls_nothing, a_pull_takes_its_branches,
  a_retracted_piston_is_pulled, obsidian_is_not_pulled,
  glazed_terracotta_is_not_pulled, a_chest_is_not_pulled,
  a_torch_is_not_pulled, power_in_front_powers_nothing,
  power_above_and_ahead_extends, power_two_above_extends,
  power_below_extends, a_powered_piston_blocked_stays,
  a_powered_piston_free_extends, an_unpowered_extended_piston_retracts,
  a_powered_extended_piston_stays, a_head_on_its_base_stands,
  a_lone_head_breaks, a_head_of_the_other_type_breaks,
  a_head_on_a_retracted_base_breaks, a_line_that_meets_its_own_list,
  the_same_arm_meeting_nothing_listed,
  a_moving_piston_two_ahead_with_nothing_stored,
  a_moving_piston_ahead_blocks.

  a_line_that_meets_its_own_list is the one hand case whose line meets a
  cell already listed, so the game reorders its list
  (``reorderListAtCollision``); its twin is the same arm with the block it
  meets taken away.

**The reordered stratum.** A resolver case is ``reordered`` where the
pushed list the model gives is not the one it gives with
``redstone._Resolver.reorder`` swapped for a method that leaves the list as
it stands (``fixtures.level_cases.reordered``): the game's reorder is held
by the cases it changes, and a corpus whose U shapes stopped closing would
hold none. The run counts the extending U-shape cases that are reordered,
prints the count, and refuses under :data:`REORDERED_FLOOR`.

**The gates over the grid.** Gate L1: every answer of every case, the
game's over the grid against the model's, token for token; the first 20
disagreements are printed with the case's cells, and nothing is written
(exit 1). Gate L2: each hand case's stated answers are the game's, and a
case and its twin answer a question they share otherwise (exit 1). Then
each sweep's required strata (:data:`REQUIRED`) must hold a case, and the
reordered stratum its floor (exit 1). A refusal of the game side, stale
tables, ``fixtures/redstone.json`` of another game, a placed cell past
:data:`SITE_REACH` or a virtual case asking anything but ``push`` writes
nothing either (exit 2).

**The test server.** Then every case but the ``SMALL`` world's (and any
hand case of :data:`GRID_ALONE`) is asked again inside the game's own test
server, in one launch (:func:`ask_server`): the sweep kind ``asks`` of
``tools/gametest/Bench.java``, which hands it by name to
``tools/gametest/LevelStage.java``, which hands each exchange to the
probe's own Java (``RedstoneProbe.serve``). Each case is placed in the
dimension's own ``ServerLevel`` as an offline write -- a ``pushable`` or
``rows`` case is placed nowhere, ``isPushable`` taking the state as an
argument -- and asked there twice: through the recorder, a ``Level`` that
hands the ``ServerLevel`` its reads and records its writes without making
them, and, for a question that writes nothing, of the ``ServerLevel``
itself. With them go the committed ``update``, ``item_update`` and
``analog`` cases of ``fixtures/redstone.json`` (:func:`reask_cases`),
which the signal model's probe asked of the grid alone: the re-ask phase 1
owed. Gate L3: every answer through the recorder is the grid's (for a
re-asked case, the committed answer) token for token, and every answer of
the ``ServerLevel`` itself is the grid's less its ``+saw:`` parts, which
only a recorder can note (exit 1). Gate L4: the server answered every case
and question sent, its levels' floors, tops and borders are the
exchanges', and the game's count of block states is the ``pushable``
sweep's (exit 2). Not asked: what a stroke moves once it starts, any tick,
any entity: a level that records writes and withholds them would answer
a stroke's later reads with the states it had already replaced.

**The fixture.** The committed sample (every hand case, the lowest index of
every stratum of ``rows``, ``resolver`` and ``piston`` and then index order
to :data:`CAPS`), ``isPushable`` for every state as a table by block, each
sweep's record and the re-ask's are composed (:func:`compose`). Gate L5:
while the fixture the run would replace is of the game asked, every sweep
it holds comes out as committed, its record and its committed cases
(exit 1). Gate L6: the text read back, every committed case answered again
by the model, and composed again byte for byte (exit 1). Then it is
written whole over ``fixtures/level_stage.json``, or, as composed already,
left alone. A driver file that changed while the game was asked refuses
(exit 2).

**An older game** (``--older VERSION``, repeatable). ``isPushable`` reads
three values of a state -- its push reaction, whether it is unbreakable,
whether it holds a block entity -- and an older jar is asked them of every
state it has, with no server, through a few lines of Java kept here
(:data:`OLDER_JAVA`), its constants' names read through
:data:`OLDER_NAMES`. The blocks the older ``isPushable`` refuses by name
are read off that jar's bytecode and must be the ones :data:`OLDER_NAMED`
lists for it (a version with no entry refuses, exit 2). Gate L7: every
state of the older game is a state ``block_registry`` has, and the answer
``isPushable`` takes from its three values is the one the generated facts
give it (exit 1, the first 20 named). The fixture records it under
``older``.

**Premises.** Each piston method's bytecode, rendered symbolically and
digested by the Java (:data:`PREMISES`), is printed where it changed since
the committed fixture: informational, never a gate.

Usage::

    python tools/probe_level.py --version 26.3 [--older 26.2] [--check] [--keep]
    python tools/probe_level.py --version 26.3 --grid [--dump DIR]

``--check`` runs every gate and writes nothing. ``--grid`` asks the grid
and the model alone and writes nothing; it ends "the test server was not
asked: nothing written". ``--dump DIR`` asks the grid alone and compares
nothing: it writes every case and the game's answers, as the exchange's
own files (``states.txt``, ``cases.tsv``, ``answers.tsv``, ...), into a
directory of ``DIR`` a world, so the game's answers exist before the model
does; ``DIR`` must be outside the repository. ``--keep`` keeps the test
server's work directory and the exchanges, and prints where. Exit 0 on
agreement; 1 for a disagreement, a hand fault, a sweep that moved or an
older game that parts from the facts; 2 where the game side refused or
failed, the tables are stale, or the harness faulted.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import shutil
import sys
import tempfile
import time
from typing import NamedTuple

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)

import game_harness  # noqa: E402
import probe_redstone as pr  # noqa: E402
from heaton_voxel.blocks import AIR_BLOCKS  # noqa: E402
from heaton_voxel.craft import redstone  # noqa: E402
from heaton_voxel.craft.block_facts import DATA_VERSION, GAME_VERSION, mechanics  # noqa: E402
from heaton_voxel.craft.block_registry import BLOCK_IDS, properties_of  # noqa: E402
from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.block_defaults import default_properties  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from fixtures import level_cases as lc  # noqa: E402
from fixtures.level_cases import (  # noqa: E402
    FIXTURE_LEVEL_STAGE,
    HAND_SWEEPS,
    NETHER,
    OVERWORLD,
    SMALL,
    SWEEPS,
    VIRTUAL,
    WORLDS,
    WRITING,
    Case,
    LevelStage,
    parse_resolve,
    read_level_stage,
    states_of,
    without_seen,
)
from fixtures.redstone_cases import (  # noqa: E402
    FIXTURE_REDSTONE,
    digest,
    read_redstone,
    state_text,
)
from generate_block_defaults import game_classpath  # noqa: E402

#: The three driver files the level stage names: the test server's driver,
#: the level stage's execution in it, and the probe's Java.
BENCH_JAVA = os.path.join(REPO_ROOT, "tools", "gametest", "Bench.java")
LEVEL_STAGE_JAVA = os.path.join(REPO_ROOT, "tools", "gametest", "LevelStage.java")
PROBE_JAVA = pr.PROBE_JAVA

#: The level stage's id and environment as a sweep of the test server.
SWEEP_ID = "level_stage"
ENVIRONMENT = "heaton_voxel:level"

#: Each sweep's number in its draws: hand cases are written down, never
#: drawn; ``pushable`` and ``rows`` are enumerated and draw nothing.
SWEEP_IDS = {"hand": None, "pushable": 9, "rows": 10, "resolver": 11, "piston": 12}

#: The resolver sweep's parts, in index order, and how many cases each.
PARTS = (("uniform", 8192), ("blob", 6144), ("long", 4096), ("ushape", 2048))

#: How many cases each drawn sweep has; ``pushable`` and ``rows`` are
#: enumerated.
COUNTS = {"resolver": 20480, "piston": 4096}

#: How many cases of each sampled sweep the committed sample keeps.
CAPS = {"rows": 96, "resolver": 256, "piston": 128}

#: The signal model's sweeps whose committed cases the test server asks
#: again.
REASKED = ("update", "item_update", "analog")

#: No cell of a placed case lies further from its center than this, on any
#: axis: the test server places each case at one site.
SITE_REACH = 14

#: Fewer reordered cases among the extending U shapes than this refuses the
#: run: the U shapes would no longer collide.
REORDERED_FLOOR = 256

#: Every block of the game, in the order ``pushable`` asks them: by id.
#: A run may be cut down to some of them (the tests do).
PUSHABLE_BLOCKS: tuple | None = None

O = (0, 0, 0)
SIDES = redstone.SIDES
HORIZONTAL = redstone.HORIZONTAL
STEP = redstone.STEP
OPPOSITE = redstone.OPPOSITE

#: ``isPushable``'s 24 questions of a state, in order: for each push
#: direction, breaking allowed or not, the piston facing the push and then
#: its opposite.
PUSH_ASKS = tuple(f"push:{d}:{b}:{f}" for d in SIDES for b in "01"
                  for f in (d, OPPOSITE[d]))

#: The questions of a state at a floor or a top: pushed down, up and
#: sideways, breaking allowed or not.
ROW_ASKS = tuple(f"push:{d}:{b}:{d}" for d in ("down", "up", "north") for b in "01")

#: The questions of a state at a border's edge.
BORDER_ASKS = ("push:north:0:north", "push:north:1:north")

#: The default border's edges along an axis: the last cell in, the first
#: out, at each end (javap, 26.3, ``WorldBorder.isWithinBounds``: the low
#: wall is in, the high wall out).
DEFAULT_EDGES = (29_999_983, 29_999_984, -29_999_984, -29_999_985)
#: :data:`~fixtures.level_cases.SMALL`'s, whose walls fall at -2.0 and 3.0.
SMALL_EDGES = (-3, -2, 2, 3)

STONE = "minecraft:stone"
SLIME = "minecraft:slime_block"
HONEY = "minecraft:honey_block"
GLAZED = "minecraft:magenta_glazed_terracotta"
OBSIDIAN = "minecraft:obsidian"
BEDROCK = "minecraft:bedrock"
TORCH = "minecraft:torch"
REDSTONE_BLOCK = "minecraft:redstone_block"
CHEST = "minecraft:chest[facing=north,type=single,waterlogged=false]"
SHULKER = "minecraft:white_shulker_box[facing=up]"
PISTON = "minecraft:piston"
STICKY_PISTON = "minecraft:sticky_piston"
HEAD = "minecraft:piston_head"
MOVING = "minecraft:moving_piston"
WIRE = "minecraft:redstone_wire"


def _piston(block: str, facing: str, extended: bool) -> str:
    return f"{block}[extended={str(extended).lower()},facing={facing}]"


def _head(facing: str, kind: str) -> str:
    return f"{HEAD}[facing={facing},short=false,type={kind}]"


def _drawn(word: str, dice) -> str:
    """The state a pool's word stands for, any facing it has drawn."""
    if word == "stone":
        return STONE
    if word == "slime":
        return SLIME
    if word == "honey":
        return HONEY
    if word == "glazed":
        return f"{GLAZED}[facing={dice.pick(HORIZONTAL)}]"
    if word == "obsidian":
        return OBSIDIAN
    if word == "bedrock":
        return BEDROCK
    if word == "torch":
        return TORCH
    if word == "redstone_torch":
        return "minecraft:redstone_torch[lit=true]"
    if word == "shulker":
        return SHULKER
    if word == "chest":
        return CHEST
    if word in ("piston", "piston_extended", "sticky", "sticky_extended"):
        block = PISTON if word.startswith("piston") else STICKY_PISTON
        return _piston(block, dice.pick(SIDES), word.endswith("_extended"))
    if word == "head":
        return _head(dice.pick(SIDES), dice.pick(("normal", "sticky")))
    if word == "redstone_block":
        return REDSTONE_BLOCK
    if word == "observer":
        return f"minecraft:observer[facing={dice.pick(SIDES)},powered=false]"
    if word == "tnt":
        return "minecraft:tnt[unstable=false]"
    if word == "source_lever":
        return str(dice.pick(pr.every_state("minecraft:lever")))
    if word == "source_torch":
        return f"minecraft:redstone_torch[lit={dice.pick(('true', 'false'))}]"
    if word == "source_wall_torch":
        return (f"minecraft:redstone_wall_torch[facing={dice.pick(HORIZONTAL)},"
                f"lit={dice.pick(('true', 'false'))}]")
    if word == "source_dust":
        power = dice.pick((15, 0))
        return (f"{WIRE}[east=side,north=side,power={power},south=side,west=side]")
    if word == "source_repeater":
        return (f"minecraft:repeater[delay=1,facing={dice.pick(HORIZONTAL)},"
                f"locked=false,powered=true]")
    if word == "source_observer":
        return (f"minecraft:observer[facing={dice.pick(SIDES)},"
                f"powered={dice.pick(('true', 'false'))}]")
    raise KeyError(word)


#: What a configuration's other cells are drawn from: ``(word, weight)``.
MOTION_POOL = (("stone", 20), ("slime", 14), ("honey", 8), ("glazed", 6),
               ("obsidian", 4), ("bedrock", 2), ("torch", 3), ("redstone_torch", 2),
               ("shulker", 1), ("chest", 3), ("piston", 4), ("piston_extended", 3),
               ("sticky", 3), ("sticky_extended", 2), ("head", 2),
               ("redstone_block", 3), ("observer", 3), ("tnt", 3))
#: What a blob is grown from.
BLOB_POOL = (("slime", 60), ("honey", 20), ("stone", 20))
#: What a strip's line, and a U shape's redrawn cells, are drawn from.
LINE_POOL = (("stone", 60), ("slime", 25), ("honey", 10), ("glazed", 5))
#: What powers a piston, each alike.
SOURCES = (("redstone_block", 1), ("source_lever", 1), ("source_torch", 1),
           ("source_wall_torch", 1), ("source_dust", 1), ("source_repeater", 1),
           ("source_observer", 1))


def _pick(pool, dice):
    """A state drawn from ``pool`` by its weights, as the game loads it."""
    word = pool[dice.weighted([weight for _word, weight in pool])][0]
    return pr._state(_drawn(word, dice))


def _step(cell, side: str, n: int = 1) -> tuple:
    dx, dy, dz = STEP[side]
    return (cell[0] + dx * n, cell[1] + dy * n, cell[2] + dz * n)


def _ordered(cells) -> list:
    return sorted(cells, key=lambda c: (c[1], c[2], c[0]))


class Asked(NamedTuple):
    """A case as the level stage makes it: what
    ``probe_redstone.write_exchange`` reads, its world, and for a hand case
    its name, the answers it states and the twin it names."""

    sweep: str
    index: int
    center: tuple
    cells: dict
    asks: tuple
    world: str = OVERWORLD.name
    name: str | None = None
    expect: dict | None = None
    twin: str | None = None
    tiles: dict | None = None


# --------------------------------------------------------------------------
# pushable and rows: every state, and one of each push signature
# --------------------------------------------------------------------------


def _blocks() -> tuple:
    return tuple(sorted(BLOCK_IDS)) if PUSHABLE_BLOCKS is None else tuple(PUSHABLE_BLOCKS)


def pushable_cases() -> tuple:
    """One case a state of every block the game has (or of
    :data:`PUSHABLE_BLOCKS`), blocks by id and each block's states as
    ``probe_redstone.every_state`` gives them, the state alone at the origin,
    asked :data:`PUSH_ASKS`."""
    out = []
    for block in _blocks():
        for state in states_of(block):
            out.append(Asked("pushable", len(out), O, pr._laid({O: state}), PUSH_ASKS))
    return tuple(out)


def _signature(state) -> tuple:
    found = mechanics(state.name, state.properties)
    piston = state.name in (PISTON, STICKY_PISTON)
    return (found.push, bool(found.unbreakable), bool(found.block_entity),
            state.properties.get("extended") == "true" if piston else None,
            state.name in AIR_BLOCKS)


_REPRESENTATIVES: list = []
_ROWS: list = []


def representatives() -> tuple:
    """The first state, in ``pushable``'s order of every block, of each push
    signature: what ``isPushable`` reads of a state -- its push reaction,
    whether it is unbreakable, whether it holds a block entity, and for a
    piston whether it is extended, which ``isPushable`` asks before the
    push reaction (javap, 26.3, ``PistonBaseBlock.isPushable`` 84-121) --
    and whether it is air. A function of the generated tables alone, so
    made once."""
    if not _REPRESENTATIVES:
        seen = {}
        for block in sorted(BLOCK_IDS):
            for state in states_of(block):
                seen.setdefault(_signature(state), state)
        _REPRESENTATIVES.extend(seen.values())
    return tuple(_REPRESENTATIVES)


def rows_cases() -> tuple:
    """Each representative at the overworld's and the nether's floor and top
    and one cell past each, asked :data:`ROW_ASKS`; then at each edge of the
    default border and of :data:`~fixtures.level_cases.SMALL`'s, along x and
    then along z, asked :data:`BORDER_ASKS`. Made once, as
    :func:`representatives` is."""
    if _ROWS:
        return tuple(_ROWS)
    out: list = []
    reps = representatives()

    def add(world, cell, asks):
        for state in reps:
            out.append(Asked("rows", len(out), cell, pr._laid({cell: state}), asks,
                             world=world.name))

    for world in (OVERWORLD, NETHER):
        for y in (world.floor, world.floor - 1, world.top, world.top + 1):
            add(world, (0, y, 0), ROW_ASKS)
    for world, edges in ((OVERWORLD, DEFAULT_EDGES), (SMALL, SMALL_EDGES)):
        for along_x in (True, False):
            for edge in edges:
                add(world, (edge, 64, 0) if along_x else (0, 64, edge), BORDER_ASKS)
    _ROWS.extend(out)
    return tuple(_ROWS)


# --------------------------------------------------------------------------
# resolver: 20,480 configurations in four parts
# --------------------------------------------------------------------------

#: The 5x5x5 cube round a piston at the origin, in ``(y, z, x)`` order.
_CUBE = tuple(_ordered([(x, y, z) for x in range(-2, 3) for y in range(-2, 3)
                        for z in range(-2, 3)]))


def part_of(index: int) -> str:
    """The resolver part the case ``index`` falls in, by :data:`PARTS`."""
    start = 0
    for name, count in PARTS:
        if index < start + count:
            return name
        start += count
    return PARTS[-1][0]


def _cross(a, b) -> tuple:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


def frame(facing: str) -> tuple:
    """``(along, up, across)``: three unit vectors, ``along`` the facing,
    ``up`` the world's up for a horizontal facing and east for a vertical
    one, ``across`` their cross product. A U shape drawn facing east with
    ``up`` up and ``across`` south is turned through it."""
    along = STEP[facing]
    up = (0, 1, 0) if facing in HORIZONTAL else (1, 0, 0)
    return along, up, _cross(along, up)


def _turned(local, axes, hand: int) -> tuple:
    a, u, w = local
    along, up, across = axes
    w *= hand
    return tuple(a * along[i] + u * up[i] + w * across[i] for i in range(3))


def u_shape(arm: int, line: int) -> dict:
    """The U, drawn facing east before it is turned: ``{(along, up,
    across): word}``. Stone along the piston's line and slime at its end
    ``line`` cells out; stone on that slime (the cell the second line
    meets); slime beside the end, and a row of slime over it running
    ``arm`` cells back toward the piston; and a second line of stone under
    the row, from its far end up to the stone the first line's slime
    holds. The resolver lists the first line, the stone on its end and the
    slime beside it, then the row from its far end, and the second line
    walks forward into the stone already listed (javap, 26.3,
    ``addBlockLine`` 265-281): the collision. ``line + 2 * arm`` at most 9
    keeps every cell within the limit of twelve."""
    cells = {(x, 0, 0): "stone" for x in range(1, line)}
    cells[(line, 0, 0)] = "slime"
    cells[(line, 1, 0)] = "stone"
    cells[(line, 0, -1)] = "slime"
    for x in range(line - arm, line + 1):
        cells[(x, 1, -1)] = "slime"
    for x in range(line - arm, line):
        cells[(x, 1, 0)] = "stone"
    return cells


def resolver_case(index: int) -> Asked:
    """The resolver case ``index``: a piston at the origin, its facing
    drawn, extending five times in eight, sticky one time in two; retracted
    where it extends, and extended with the cell ahead of it air where it
    retracts, since ``moveBlocks`` sets the arm's cell to air before it
    makes its resolver (javap, 26.3, ``moveBlocks`` 7-43), so the game's own
    resolver finds that cell air. The rest by its part (:func:`part_of`)."""
    dice = pr.Dice(SWEEP_IDS["resolver"], index)
    part = part_of(index)
    facing = SIDES[dice.below(6)]
    extending = dice.weighted((5, 3)) == 0
    sticky = dice.below(2) == 1
    ahead = _step(O, facing)
    kept = {O} if extending else {O, ahead}
    cells: dict = {}
    if part == "uniform":
        for cell in _CUBE:
            if cell not in kept and dice.below(100) < 35:
                cells[cell] = _pick(MOTION_POOL, dice)
    elif part == "blob":
        start = ahead if extending else _step(O, facing, 2)
        size = 1 + dice.below(16)
        blob = [start]
        tries = 0
        while len(blob) < size and tries < 64:
            tries += 1
            cell = _step(dice.pick(blob), dice.pick(SIDES))
            if (max(abs(v) for v in cell) <= 2 and cell not in kept
                    and cell not in blob):
                blob.append(cell)
        for cell in blob:
            cells[cell] = _pick(BLOB_POOL, dice)
        for cell in _CUBE:
            if cell not in kept and cell not in cells and dice.below(100) < 20:
                cells[cell] = _pick(MOTION_POOL, dice)
    elif part == "long":
        along, up, across = frame(facing)
        strip = _ordered([_turned((a, u, w), (along, up, across), 1)
                          for a in range(-1, 14) for u in (-1, 0, 1) for w in (-1, 0, 1)])
        line = {_step(O, facing, n) for n in range(1, 14)}
        for cell in strip:
            if cell in kept:
                continue
            if cell in line:
                if dice.below(100) < 85:
                    cells[cell] = _pick(LINE_POOL, dice)
            elif dice.below(100) < 20:
                cells[cell] = _pick(MOTION_POOL, dice)
    else:
        arm = 2 + dice.below(3)
        line = 1 + dice.below(9 - 2 * arm)
        hand = (1, -1)[dice.below(2)]
        axes = frame(facing)
        for local, word in u_shape(arm, line).items():
            cell = _turned(local, axes, hand)
            if cell not in kept:
                cells[cell] = pr._state(_drawn(word, dice))
        for _ in range(dice.below(3)):
            if not cells:
                break
            cell = dice.pick(_ordered(cells))
            cells[cell] = _pick(LINE_POOL, dice)
    block = STICKY_PISTON if sticky else PISTON
    cells[O] = pr._state(_piston(block, facing, not extending))
    token = f"resolve:{facing}:{'e' if extending else 'r'}"
    return Asked("resolver", index, O, pr._laid(cells), (token,))


# --------------------------------------------------------------------------
# piston: pistons and arms among sources of power
# --------------------------------------------------------------------------

#: The center of a piston case, by weight.
PISTON_CENTERS = (("piston", 30), ("sticky", 30), ("piston_extended", 15),
                  ("sticky_extended", 10), ("head_on_base", 10), ("lone_head", 5))

#: The cells within two (taxicab) of the center or of the cell above it.
_NEAR = tuple(_ordered({(x, y, z) for x in range(-2, 3) for y in range(-2, 4)
                        for z in range(-2, 3)
                        if min(abs(x) + abs(y) + abs(z),
                               abs(x) + abs(y - 1) + abs(z)) <= 2}))


def piston_case(index: int) -> Asked:
    """The piston case ``index``: a piston or an arm at the origin, its
    facing drawn. An extended base has a fitting arm ahead 85 times in 100,
    else air or an arm of the other type; an arm on a base has a fitting
    extended base behind 60 times in 100, else a retracted one, one of the
    other type, or one facing otherwise. Every other cell within two of the
    center or of the cell above it: from :data:`SOURCES` 30 times in 100,
    from :data:`MOTION_POOL` 25, else air. A base is asked ``quasi``,
    ``neighbor``, the six ``shape`` and, retracted, ``resolve``; an arm
    ``survives``, ``neighbor`` and the six ``shape``."""
    dice = pr.Dice(SWEEP_IDS["piston"], index)
    kind = PISTON_CENTERS[dice.weighted([w for _k, w in PISTON_CENTERS])][0]
    facing = dice.pick(SIDES)
    cells: dict = {}
    kept = {O}
    shapes = tuple(f"shape:{side}" for side in SIDES)
    if kind in ("piston", "sticky", "piston_extended", "sticky_extended"):
        block = PISTON if kind.startswith("piston") else STICKY_PISTON
        extended = kind.endswith("_extended")
        cells[O] = _piston(block, facing, extended)
        if extended:
            ahead = _step(O, facing)
            kept.add(ahead)
            own = "normal" if block == PISTON else "sticky"
            if dice.below(100) < 85:
                cells[ahead] = _head(facing, own)
            elif dice.below(2) == 1:
                cells[ahead] = _head(facing, "sticky" if own == "normal" else "normal")
        asks = (f"quasi:{facing}", "neighbor", *shapes)
        if not extended:
            asks += (f"resolve:{facing}:e",)
    else:
        own = dice.pick(("normal", "sticky"))
        cells[O] = _head(facing, own)
        behind = _step(O, OPPOSITE[facing])
        kept.add(behind)
        if kind == "head_on_base":
            block = PISTON if own == "normal" else STICKY_PISTON
            other = STICKY_PISTON if block == PISTON else PISTON
            if dice.below(100) < 60:
                cells[behind] = _piston(block, facing, True)
            else:
                variant = dice.below(3)
                if variant == 0:
                    cells[behind] = _piston(block, facing, False)
                elif variant == 1:
                    cells[behind] = _piston(other, facing, True)
                else:
                    turned = dice.pick(tuple(s for s in SIDES if s != facing))
                    cells[behind] = _piston(block, turned, True)
        asks = ("survives", "neighbor", *shapes)
    for cell in _NEAR:
        if cell in kept:
            continue
        roll = dice.below(100)
        if roll < 30:
            cells[cell] = _pick(SOURCES, dice)
        elif roll < 55:
            cells[cell] = _pick(MOTION_POOL, dice)
    return Asked("piston", index, O, pr._laid(cells), asks)


# --------------------------------------------------------------------------
# hand: cases written down with the game's answers
# --------------------------------------------------------------------------

_P = {O: _piston(PISTON, "east", False)}
_S = {O: _piston(STICKY_PISTON, "east", False), (0, 1, 0): REDSTONE_BLOCK}
_X = {O: _piston(STICKY_PISTON, "east", True)}
_GT = f"{GLAZED}[facing=north]"
_ARM = _head("east", "normal")


def _line(*cells) -> str:
    return ";".join(",".join(str(v) for v in cell) for cell in cells)


def _along(start: int, end: int, y: int = 0, z: int = 0) -> list:
    return [(x, y, z) for x in range(start, end + 1)]


#: The U itself, facing east, and the same arm with the block it meets
#: taken away.
_U = {**_P, (1, 0, 0): STONE, (2, 0, 0): STONE, (3, 0, 0): SLIME, (3, 1, 0): STONE,
      (3, 0, -1): SLIME, (3, 1, -1): SLIME, (2, 1, -1): SLIME, (1, 1, -1): SLIME,
      (1, 1, 0): STONE, (2, 1, 0): STONE}
_U_OPEN = {cell: state for cell, state in _U.items() if cell != (3, 1, 0)}


def _hand_list() -> list:
    """Every hand case: ``(name, twin, cells, [(token, expected)], center)``.
    The answers are the 26.3 game's; a ``resolve`` answer gives both lists
    whether or not it resolved."""
    E, R = "resolve:east:e", "resolve:east:r"
    pull = "push:west:0:east@2,0,0"
    pull_breaking = "push:west:1:east@2,0,0"
    twelve = _along(1, 12)
    branches = {**_P, **{(1, y, 0): SLIME for y in range(-2, 3)},
                **{(2, y, 0): STONE for y in range(-2, 3)},
                (1, 0, 1): STONE, (1, 0, -1): STONE}
    dragged = {**_S, (1, 0, 0): SLIME, (1, 1, 0): STONE, (1, 0, 1): HONEY,
               (1, -1, 0): _GT, (2, 0, 0): TORCH, (1, 0, -1): SLIME, (0, 0, -1): STONE}
    second = {**_P, (1, 0, 0): SLIME, (2, 0, 0): STONE, (1, 1, 0): SLIME,
              (2, 1, 0): STONE, (3, 1, 0): STONE, (1, 2, 0): STONE}
    over = {**_P, (1, 0, 0): SLIME, (1, 1, 0): SLIME, (0, 1, 0): SLIME,
            (-1, 1, 0): SLIME}
    extended = {O: _piston(PISTON, "east", True), (1, 0, 0): _ARM}
    shapes = ("quasi:east", "neighbor")
    return [
        ("a_line_of_twelve_is_pushed", "a_line_of_thirteen_is_not",
         {**_P, **{cell: STONE for cell in twelve}}, [(E, f"1|{_line(*twelve)}|")], O),
        ("a_line_of_thirteen_is_not", "a_line_of_twelve_is_pushed",
         {**_P, **{cell: STONE for cell in _along(1, 13)}}, [(E, f"0|{_line(*twelve)}|")], O),
        ("twelve_by_branches_are_pushed", "thirteen_by_branches_are_not", branches,
         [(E, "1|1,0,0;2,0,0;1,-1,0;2,-1,0;1,1,0;2,1,0;1,0,-1;1,0,1;1,-2,0;2,-2,0;"
              "1,2,0;2,2,0|")], O),
        ("thirteen_by_branches_are_not", "twelve_by_branches_are_pushed",
         {**branches, (1, 1, 1): STONE},
         [(E, "0|1,0,0;2,0,0;1,-1,0;2,-1,0;1,1,0;2,1,0;1,0,-1;1,0,1;1,-2,0;2,-2,0;"
              "1,2,0;2,2,0|")], O),
        ("slime_drags_what_stands_beside_it", "stone_drags_nothing", dragged,
         [(E, "1|1,0,0;1,1,0;0,0,-1;1,0,-1|2,0,0")], O),
        ("stone_drags_nothing", "slime_drags_what_stands_beside_it",
         {**dragged, (1, 0, 0): STONE}, [(E, "1|1,0,0|2,0,0")], O),
        ("a_second_sticky_block_adds_its_own_line", "a_stone_branch_drags_no_further",
         second, [(E, "1|1,0,0;2,0,0;1,1,0;2,1,0;3,1,0;1,2,0|")], O),
        ("a_stone_branch_drags_no_further", "a_second_sticky_block_adds_its_own_line",
         {**second, (1, 1, 0): STONE}, [(E, "1|1,0,0;2,0,0;1,1,0;2,1,0;3,1,0|")], O),
        ("what_stands_behind_a_branch_comes_too", "a_branch_that_meets_the_piston_blocks",
         {**_P, (1, 0, 0): SLIME, (1, 1, 0): SLIME, (2, 0, 0): SLIME, (0, 1, 0): STONE,
          (2, 1, 0): STONE, (2, -1, 0): STONE},
         [(E, "1|1,0,0;2,0,0;0,1,0;1,1,0;2,1,0;2,-1,0|")], O),
        ("a_branch_that_meets_the_piston_blocks", "a_branch_over_the_piston_moves",
         {**over, (-1, 0, 0): STONE}, [(E, "0|1,0,0;-1,1,0;0,1,0;1,1,0;-1,0,0|")], O),
        ("a_branch_over_the_piston_moves", "a_branch_that_meets_the_piston_blocks",
         over, [(E, "1|1,0,0;-1,1,0;0,1,0;1,1,0|")], O),
        ("honey_does_not_drag_slime", "slime_over_honey_stays",
         {**_P, (1, 0, 0): HONEY, (1, 1, 0): SLIME, (1, -1, 0): STONE, (1, 0, 1): HONEY,
          (1, 1, 1): STONE}, [(E, "1|1,0,0;1,-1,0;1,0,1;1,1,1|")], O),
        ("slime_over_honey_stays", "honey_does_not_drag_slime",
         {**_P, (1, 0, 0): HONEY, (1, 1, 0): HONEY, (1, 2, 0): SLIME, (1, 3, 0): STONE},
         [(E, "1|1,0,0;1,1,0|")], O),
        ("a_chest_blocks", "a_stone_is_pushed", {**_P, (1, 0, 0): CHEST}, [(E, "0||")], O),
        ("a_stone_is_pushed", "a_chest_blocks", {**_P, (1, 0, 0): STONE},
         [(E, "1|1,0,0|")], O),
        ("a_retracted_piston_is_pushed", "an_extended_piston_blocks",
         {**_P, (1, 0, 0): _piston(PISTON, "up", False)}, [(E, "1|1,0,0|")], O),
        ("an_extended_piston_blocks", "a_retracted_piston_is_pushed",
         {**_P, (1, 0, 0): _piston(PISTON, "up", True)}, [(E, "0||")], O),
        ("obsidian_blocks_the_line", "two_stones_are_pushed",
         {**_P, (1, 0, 0): STONE, (2, 0, 0): OBSIDIAN}, [(E, "0|1,0,0|")], O),
        ("bedrock_blocks_the_line", "two_stones_are_pushed",
         {**_P, (1, 0, 0): STONE, (2, 0, 0): BEDROCK}, [(E, "0|1,0,0|")], O),
        ("two_stones_are_pushed", "obsidian_blocks_the_line",
         {**_P, (1, 0, 0): STONE, (2, 0, 0): STONE}, [(E, "1|1,0,0;2,0,0|")], O),
        ("a_torch_is_destroyed", "a_stone_is_pushed", {**_P, (1, 0, 0): TORCH},
         [(E, "1||1,0,0")], O),
        ("a_shulker_box_is_destroyed", "a_chest_blocks", {**_S, (1, 0, 0): SHULKER},
         [(E, "1||1,0,0"), ("push:east:0:east@1,0,0", "0"),
          ("push:east:1:east@1,0,0", "1")], O),
        ("glazed_terracotta_is_pushed_in_line", "glazed_terracotta_is_not_dragged",
         {**_P, (1, 0, 0): _GT, (2, 0, 0): _GT}, [(E, "1|1,0,0;2,0,0|")], O),
        ("glazed_terracotta_is_not_dragged", "glazed_terracotta_is_pushed_in_line",
         {**_P, (1, 0, 0): SLIME, (1, 1, 0): _GT}, [(E, "1|1,0,0|")], O),
        ("a_sticky_piston_pulls_what_sticks", "nothing_two_ahead_pulls_nothing",
         {**_X, (2, 0, 0): SLIME, (2, 1, 0): STONE, (3, 0, 0): STONE, (2, 0, 1): OBSIDIAN},
         [(R, "1|3,0,0;2,0,0;2,1,0|")], O),
        ("nothing_two_ahead_pulls_nothing", "a_sticky_piston_pulls_what_sticks",
         dict(_X), [(R, "1||"), (pull, "1")], O),
        ("a_pull_takes_its_branches", "a_retracted_piston_is_pulled",
         {**_X, (2, 0, 0): SLIME, (3, 0, 0): STONE, (4, 0, 0): STONE, (2, 1, 0): SLIME,
          (3, 1, 0): STONE}, [(R, "1|3,0,0;2,0,0;3,1,0;2,1,0|")], O),
        ("a_retracted_piston_is_pulled", "obsidian_is_not_pulled",
         {**_X, (2, 0, 0): _piston(PISTON, "up", False)}, [(R, "1|2,0,0|"), (pull, "1")],
         O),
        ("obsidian_is_not_pulled", "a_retracted_piston_is_pulled",
         {**_X, (2, 0, 0): OBSIDIAN}, [(R, "0||"), (pull, "0")], O),
        ("glazed_terracotta_is_not_pulled", "a_retracted_piston_is_pulled",
         {**_X, (2, 0, 0): _GT}, [(R, "0||"), (pull, "0")], O),
        ("a_chest_is_not_pulled", "a_retracted_piston_is_pulled",
         {**_X, (2, 0, 0): CHEST}, [(R, "0||"), (pull, "0")], O),
        ("a_torch_is_not_pulled", "a_retracted_piston_is_pulled",
         {**_X, (2, 0, 0): TORCH}, [(R, "0||"), (pull, "0"), (pull_breaking, "1")], O),
        ("power_in_front_powers_nothing", "power_above_and_ahead_extends",
         {**_P, (1, 0, 0): REDSTONE_BLOCK}, [(shapes[0], "0"), (shapes[1], "none")], O),
        ("power_above_and_ahead_extends", "power_in_front_powers_nothing",
         {**_P, (1, 1, 0): REDSTONE_BLOCK},
         [(shapes[0], "1"), (shapes[1], "event:0:east")], O),
        ("power_two_above_extends", "power_in_front_powers_nothing",
         {**_P, (0, 2, 0): REDSTONE_BLOCK},
         [(shapes[0], "1"), (shapes[1], "event:0:east")], O),
        ("power_below_extends", "power_in_front_powers_nothing",
         {**_P, (0, -1, 0): REDSTONE_BLOCK},
         [(shapes[0], "1"), (shapes[1], "event:0:east")], O),
        ("a_powered_piston_blocked_stays", "a_powered_piston_free_extends",
         {**_P, (-1, 0, 0): REDSTONE_BLOCK, (1, 0, 0): OBSIDIAN},
         [(shapes[0], "1"), (shapes[1], "none"), (E, "0||")], O),
        ("a_powered_piston_free_extends", "a_powered_piston_blocked_stays",
         {**_P, (-1, 0, 0): REDSTONE_BLOCK, (1, 0, 0): STONE},
         [(shapes[0], "1"), (shapes[1], "event:0:east"), (E, "1|1,0,0|")], O),
        ("an_unpowered_extended_piston_retracts", "a_powered_extended_piston_stays",
         dict(extended),
         [(shapes[0], "0"), (shapes[1], "event:1:east"), ("shape:east", "same")], O),
        ("a_powered_extended_piston_stays", "an_unpowered_extended_piston_retracts",
         {**extended, (-1, 0, 0): REDSTONE_BLOCK},
         [(shapes[0], "1"), (shapes[1], "none")], O),
        ("a_head_on_its_base_stands", "a_lone_head_breaks", dict(extended),
         [("survives", "1"), ("shape:west", "same"), ("neighbor", "none")], (1, 0, 0)),
        ("a_lone_head_breaks", "a_head_on_its_base_stands", {(1, 0, 0): _ARM},
         [("survives", "0"), ("shape:west", "air"), ("shape:east", "same"),
          ("neighbor", "none")], (1, 0, 0)),
        ("a_head_of_the_other_type_breaks", "a_head_on_its_base_stands",
         {O: _piston(STICKY_PISTON, "east", True), (1, 0, 0): _ARM},
         [("survives", "0"), ("shape:west", "air")], (1, 0, 0)),
        ("a_head_on_a_retracted_base_breaks", "a_head_on_its_base_stands",
         {**_P, (1, 0, 0): _ARM}, [("survives", "0"), ("shape:west", "air")], (1, 0, 0)),
        ("a_line_that_meets_its_own_list", "the_same_arm_meeting_nothing_listed", _U,
         [(E, "1|1,0,0;2,0,0;3,0,0;1,1,0;2,1,0;3,1,0;3,0,-1;1,1,-1;2,1,-1;3,1,-1|")], O),
        ("the_same_arm_meeting_nothing_listed", "a_line_that_meets_its_own_list", _U_OPEN,
         [(E, "1|1,0,0;2,0,0;3,0,0;3,0,-1;1,1,-1;2,1,-1;3,1,-1;1,1,0;2,1,0|")], O),
        ("a_moving_piston_two_ahead_with_nothing_stored", "a_powered_extended_piston_stays",
         {**extended, (2, 0, 0): f"{MOVING}[facing=east,type=normal]"},
         [(shapes[0], "0"), (shapes[1], "event:1:east")], O),
        ("a_moving_piston_ahead_blocks", "a_stone_is_pushed",
         {**_P, (1, 0, 0): f"{MOVING}[facing=east,type=normal]"}, [(E, "0||")], O),
    ]


_HAND: list = []


def hand_cases() -> tuple:
    """The hand cases, made once."""
    if not _HAND:
        for index, (name, twin, cells, asked, center) in enumerate(_hand_list()):
            _HAND.append(Asked("hand", index, center, pr._laid(cells),
                               tuple(token for token, _said in asked),
                               name=name, expect=dict(asked), twin=twin))
    return tuple(_HAND)


def sweep_cases(sweep: str) -> tuple:
    """Every case of ``sweep``, in index order."""
    if sweep == "hand":
        return hand_cases()
    if sweep == "pushable":
        return pushable_cases()
    if sweep == "rows":
        return rows_cases()
    if sweep == "resolver":
        return tuple(resolver_case(index) for index in range(COUNTS["resolver"]))
    if sweep == "piston":
        return tuple(piston_case(index) for index in range(COUNTS["piston"]))
    raise SystemExit(f"no sweep {sweep}")


# --------------------------------------------------------------------------
# Asking the game
# --------------------------------------------------------------------------

#: The methods whose bytecode the motion model and the piston's rules port,
#: by class and name, and two the model's reading of a stroke rests on
#: (``triggerEvent``, ``moveBlocks``) though nothing here asks them: every
#: overload of each is digested.
PREMISES = (
    ("net.minecraft.world.level.block.piston.PistonBaseBlock",
     ("isPushable", "checkIfExtend", "getNeighborSignal", "triggerEvent", "moveBlocks",
      "neighborChanged", "onPlace")),
    ("net.minecraft.world.level.block.piston.PistonStructureResolver",
     ("<init>", "resolve", "addBlockLine", "addBranchingBlocks",
      "reorderListAtCollision", "isSticky", "canStickToEachOther")),
    ("net.minecraft.world.level.block.piston.PistonHeadBlock",
     ("canSurvive", "isFittingBase", "updateShape", "neighborChanged")),
    ("net.minecraft.world.level.border.WorldBorder", ("isWithinBounds",)),
    ("net.minecraft.world.level.LevelHeightAccessor", ("getMaxY",)),
)


def ask_grid(cases, classpath, work, world) -> "pr.Asked":
    """Every case put to the game over the grid in ``work``, the level its
    cases are asked in ``world`` (``level.txt``) and the sweeps of
    :data:`~fixtures.level_cases.VIRTUAL` asked with nothing placed
    (``virtual.txt``): ``probe_redstone.ask_game``'s :class:`Asked` -- the
    answers, one tuple a case in order, the premises' digests and how many
    methods the grid overrode -- or its ``GameFailed``."""
    return pr.ask_game(cases, classpath, work, premises=PREMISES, world=world,
                       virtual=VIRTUAL)


def driver_digests() -> dict:
    """``{"bench", "level_stage", "probe"}``: the sha256 of each driver
    file's bytes, None for a file not there."""
    out = {}
    for key, path in (("bench", BENCH_JAVA), ("level_stage", LEVEL_STAGE_JAVA),
                      ("probe", PROBE_JAVA)):
        try:
            with open(path, "rb") as handle:
                out[key] = hashlib.sha256(handle.read()).hexdigest()
        except FileNotFoundError:
            out[key] = None
    return out


# --------------------------------------------------------------------------
# Holding the model to the game
# --------------------------------------------------------------------------


def model_answers(made) -> tuple:
    """The model's answers to ``made``, over its cells in its world, through
    ``fixtures.level_cases.answers``."""
    world = WORLDS[made.world]
    try:
        view = lc.view_of(made.cells, world, getattr(made, "tiles", None))
    except NBTError as refused:
        return tuple(f"refused({refused})" for _token in made.asks)
    return lc.answers(view, made.asks, made.center, world)


class Disagreement(NamedTuple):
    case: Asked
    ask: str
    game: str
    model: str


def compare(cases, game) -> list:
    """Gate L1: every question the model answers otherwise than the game."""
    found = []
    for made, said in zip(cases, game):
        for token, by_game, by_model in zip(made.asks, said, model_answers(made)):
            if by_game != by_model:
                found.append(Disagreement(made, token, by_game, by_model))
    return found


def hand_faults(cases, game) -> list:
    """Gate L2: each hand case's stated answers the game does not give, and
    each case whose twin answers every question they share alike (or shares
    none), in words."""
    faults = []
    by_name = {}
    for made, said in zip(cases, game):
        if made.sweep in HAND_SWEEPS:
            by_name[made.name] = (made, dict(zip(made.asks, said)))
    for name, (made, said) in by_name.items():
        for token, stated in (made.expect or {}).items():
            if said.get(token) != stated:
                faults.append(f"hand case {name}: the game answers {token} "
                              f"{said.get(token)}, and the case states {stated}")
        twin = by_name.get(made.twin)
        if twin is None:
            faults.append(f"hand case {name} names the twin {made.twin}, which is no "
                          f"hand case asked")
            continue
        shared = [token for token in made.asks if token in twin[1]]
        if not any(said[token] != twin[1][token] for token in shared):
            faults.append(f"hand case {name} and its twin {made.twin} answer every "
                          f"question they share alike: the pair shows nothing")
    return faults


def _band(n: int) -> str:
    if n <= 1:
        return str(n)
    if n <= 5:
        return "2-5"
    if n <= 11:
        return "6-11"
    return "12"


def _off_axis(cell, facing: str) -> bool:
    along = STEP[facing]
    return any(v != 0 for v, a in zip(cell, along) if a == 0)


def _row_kind(made) -> str:
    world = WORLDS[made.world]
    y = made.center[1]
    if y == world.floor:
        return "floor"
    if y == world.floor - 1:
        return "below"
    if y == world.top:
        return "top"
    if y == world.top + 1:
        return "above"
    inside = lc.view_of({}, world).in_border(made.center)
    return "inside" if inside else "outside"


def _first_action(said: str) -> str:
    first = said.split("+")[0]
    kind = first.split(":")[0]
    if kind.startswith("event"):
        parts = first.split(":")
        return f"event:{parts[1]}" + ("@" if "@" in kind else "")
    return kind


def stratum(made, said, reordered: bool = False) -> str:
    """A case's stratum, its words joined by ``,``, from the case and the
    game's answers:

    * ``rows`` -- the world, the cell's kind (``floor``, ``below``,
      ``top``, ``above``, ``inside``, ``outside``) and the answers;
    * ``resolver`` -- the part, ``e`` or ``r``, then ``blocked``, or
      ``moved`` with ``pushed:<band>`` (``0``, ``1``, ``2-5``, ``6-11``,
      ``12``) and ``destroyed:<0|1|2+>``, ``bent`` where a pushed cell is off
      the piston's axis, ``sticky`` where one is slime or honey; and
      ``reordered`` where ``reordered`` says so;
    * ``piston`` -- a base's kind (``retracted``, ``extended``),
      ``quasi:<0|1>`` and its neighbor update's first action (``none``,
      ``event:0``, ``event:1``), so a jammed piston is ``retracted,quasi:1,
      none``; an arm's ``head``, ``survives:<0|1>`` and ``behind:`` what the
      update from behind it gives;
    * ``pushable`` -- the 24 answers.
    """
    if made.sweep == "pushable":
        return "".join(said)
    if made.sweep == "rows":
        return ",".join((made.world, _row_kind(made), "".join(said)))
    if made.sweep == "resolver":
        facing, mode = made.asks[0].split(":")[1:3]
        words = [part_of(made.index), mode]
        try:
            resolves, pushed, destroyed = parse_resolve(said[0])
        except NBTError:
            return ",".join(words + ["unread"])
        if not resolves:
            words.append("blocked")
        else:
            words += ["moved", f"pushed:{_band(len(pushed))}",
                      f"destroyed:{min(len(destroyed), 2)}" + ("+" if len(destroyed) > 1
                                                               else "")]
            if any(_off_axis(cell, facing) for cell in pushed):
                words.append("bent")
            if any(made.cells.get(cell) is not None
                   and made.cells[cell].name in (SLIME, HONEY) for cell in pushed):
                words.append("sticky")
        if reordered:
            words.append("reordered")
        return ",".join(words)
    if made.sweep == "piston":
        by_token = dict(zip(made.asks, said))
        if made.asks[0] == "survives":
            facing = made.cells[made.center].properties["facing"]
            behind = by_token[f"shape:{OPPOSITE[facing]}"]
            behind = behind if behind in ("air", "same") else "other"
            return f"head,survives:{by_token['survives']},behind:{behind}"
        state = made.cells[made.center]
        kind = "extended" if state.properties["extended"] == "true" else "retracted"
        return f"{kind},quasi:{said[0]},{_first_action(by_token['neighbor'])}"
    raise SystemExit(f"no strata for the sweep {made.sweep}")


#: The strata each sampled sweep must hold a case of, each as the words a
#: stratum must hold: a resolver blocked, moving twelve, breaking one and
#: bending, each extending and retracting but twelve, which only an
#: extension reaches; a piston jammed, extending, retracting, and an arm
#: that breaks.
REQUIRED = {
    "resolver": (("e", "blocked"), ("r", "blocked"), ("e", "moved", "pushed:12"),
                 ("e", "moved", "destroyed:1"), ("r", "moved", "destroyed:1"),
                 ("e", "moved", "bent"), ("r", "moved", "bent")),
    "piston": (("retracted", "quasi:1", "none"), ("retracted", "quasi:1", "event:0"),
               ("extended", "quasi:0", "event:1"), ("head", "survives:0")),
}


def required_faults(sweep: str, strata) -> list:
    """Each required stratum of ``sweep`` (:data:`REQUIRED`) that no
    stratum of ``strata`` holds, in words."""
    held = [set(found.split(",")) for found in strata]
    return [f"the {sweep} corpus holds no {','.join(words)} case"
            for words in REQUIRED.get(sweep, ())
            if not any(set(words) <= found for found in held)]


def floor_fault(count: int) -> str | None:
    """The refusal for ``count`` reordered extending U shapes under
    :data:`REORDERED_FLOOR`, or None."""
    if count >= REORDERED_FLOOR:
        return None
    return (f"the resolver corpus holds {count} reordered cases among its constructed "
            f"collisions, under {REORDERED_FLOOR}: they do not collide")


def reordered_flags(cases) -> list:
    """For each resolver case, whether the game's reorder changes its pushed
    list (``fixtures.level_cases.reordered``); False for any other case."""
    out = []
    for made in cases:
        if made.sweep != "resolver":
            out.append(False)
            continue
        facing, mode = made.asks[0].split(":")[1:3]
        view = lc.view_of(made.cells, WORLDS[made.world])
        out.append(lc.reordered(view, made.center, facing, mode == "e"))
    return out


def reordered_count(cases, flags) -> int:
    """How many extending U-shape cases ``flags`` calls reordered."""
    return sum(1 for made, flag in zip(cases, flags)
               if flag and part_of(made.index) == "ushape"
               and made.asks[0].endswith(":e"))


def sample(sweep: str, cases, game, strata=None) -> tuple:
    """``(sample, strata)``: the committed sample of ``sweep`` -- every hand
    case; elsewhere the lowest-index case of every stratum, then cases in
    index order up to the sweep's cap -- and every stratum the sweep had,
    as ``probe_redstone.sample`` takes one. ``strata``, one a case, where
    they are worked out already (a resolver's ``reordered`` asks the
    model). A cap below the strata refuses."""
    if sweep in HAND_SWEEPS:
        return tuple(range(len(cases))), ()
    strata_of = (list(strata) if strata is not None
                 else [stratum(made, said) for made, said in zip(cases, game)])
    found = sorted(set(strata_of))
    if len(found) > CAPS[sweep]:
        raise SystemExit(f"{sweep}: {len(found)} strata, past its cap of "
                         f"{CAPS[sweep]}: raise the cap or the suite pays")
    chosen = set()
    seen = set()
    for position, each in enumerate(strata_of):
        if each not in seen:
            seen.add(each)
            chosen.add(position)
    for position in range(len(cases)):
        if len(chosen) >= CAPS[sweep]:
            break
        chosen.add(position)
    return tuple(sorted(chosen)), tuple(found)


# --------------------------------------------------------------------------
# Preconditions
# --------------------------------------------------------------------------

#: The signal model's fixture, whose committed cases the test server asks
#: again: it must be the game's asked.
REDSTONE_PATH = FIXTURE_REDSTONE


def redstone_why(path: str, version: str) -> str | None:
    """Why ``fixtures/redstone.json`` at ``path`` cannot serve a run asking
    ``version`` -- it is another game's, or it does not read back -- or
    None."""
    try:
        document = read_redstone(path)
    except (OSError, NBTError) as broken:
        return (f"fixtures/redstone.json does not read back ({broken}): rerun "
                f"probe_redstone.py --version {version} first")
    if document.game != version:
        return (f"fixtures/redstone.json is {document.game}'s and the game asked is "
                f"{version}: rerun probe_redstone.py --version {version} first")
    return None


def precondition_faults(by_sweep: dict) -> list:
    """Every placed cell past :data:`SITE_REACH` from its center, and every
    question of a virtual case but ``push``, in words."""
    faults = []
    for sweep, cases in by_sweep.items():
        for made in cases:
            if sweep in VIRTUAL:
                for token in made.asks:
                    if token.split("@")[0].split(":")[0] != "push":
                        faults.append(f"{sweep} {made.index}: a virtual case asks "
                                      f"{token}: only push is asked of a state nothing "
                                      f"placed")
                continue
            for cell in made.cells:
                n = max(abs(a - b) for a, b in zip(cell, made.center))
                if n > SITE_REACH:
                    faults.append(f"{sweep} {made.index}: the cell {cell} is {n} from "
                                  f"its center, past the site's reach of {SITE_REACH}")
    return faults


def model_why() -> str | None:
    """Why the model cannot be asked yet -- ``motion`` does not import, or
    a name the adapter calls is not there -- or None."""
    try:
        from heaton_voxel.craft import motion
    except ImportError as missing:
        return f"heaton_voxel.craft.motion does not import ({missing})"
    lacking = [f"motion.{name}" for name in ("pushable", "structure")
               if not hasattr(motion, name)]
    lacking += [f"redstone.{name}" for name in ("quasi_powered", "_Resolver")
                if not hasattr(redstone, name)]
    if not lacking and not hasattr(redstone._Resolver, "reorder"):
        lacking.append("redstone._Resolver.reorder")
    if lacking:
        return f"the model has no {', '.join(lacking)}"
    return None


def _inside_repository(path: str) -> bool:
    """Whether ``path`` is the repository or lies under it, judged by what
    each existing ancestor is and not by how it is spelled: on a file
    system that folds case (macOS's default, Windows) another spelling of
    the checkout's path names the same directory."""
    root = os.path.realpath(REPO_ROOT)
    found = os.path.realpath(path)
    if os.path.normcase(found) == os.path.normcase(root) or os.path.normcase(
            found).startswith(os.path.normcase(root) + os.sep):
        return True
    here = found
    while True:
        if os.path.exists(here):
            try:
                if os.path.samefile(here, root):
                    return True
            except OSError:
                pass
        parent = os.path.dirname(here)
        if parent == here:
            return False
        here = parent


def _show(made) -> str:
    cells = ", ".join(f"{cell} {state}" for cell, state in made.cells.items())
    name = f" ({made.name})" if made.name else ""
    world = f" in {made.world}" if made.world != OVERWORLD.name else ""
    return f"{made.sweep} {made.index}{name}{world}: {cells}"


def _slug(world) -> str:
    return world.name.rsplit(":", 1)[-1]


#: The output files of an exchange that a directory reused for ``--dump``
#: may hold from an earlier run, cleared before the game is asked.
_OUTPUTS = ("answers.tsv", "answers.tsv.failed", "premises.tsv", "overridden.txt")


# --------------------------------------------------------------------------
# The test server
# --------------------------------------------------------------------------

#: Hand cases asked over the grid alone, by name, and never sent to the test
#: server: none. A case the server cannot hold as the grid does (a moving
#: piston placed with no block entity, say) goes here once gate L3 has named
#: it, and the hand sweep's record then lists it under ``grid_alone``.
GRID_ALONE: frozenset = frozenset()

#: The test server's heap and how long its one launch may take, in seconds.
SERVER_MEMORY = "4G"
SERVER_TIMEOUT = 900

#: How the grid was asked, and the test server, in the fixture's own words
#: (``stages``).
GRID_WHY = ("Asked over a Level generated at run time that answers the case's blocks, "
            "the world's floor, height and border as the exchange states them, and "
            "records every write without making it; every other read throws. No server.")
LEVEL_WHY = ("Asked inside the game's test server. Each case placed in a ServerLevel as "
             "an offline write, or for isPushable given as a state with nothing placed, "
             "and asked there: every question through a Level that hands its reads to "
             "the ServerLevel and records its writes without making them, and every "
             "question that writes nothing of the ServerLevel itself. Not asked: what an "
             "update or a stroke sets off. No block moved and no tick passed while a "
             "case stood.")

#: The driver files the fixture names, by the key it names each under.
DRIVER_FILES = (("bench", BENCH_JAVA), ("level_stage", LEVEL_STAGE_JAVA), ("probe", PROBE_JAVA))


def reask_cases(document) -> tuple:
    """Every committed case of :data:`REASKED` that ``document`` (the signal
    model's fixture, read back) holds, as the level stage asks a case:
    its cells, its questions and its tiles, placed. Its committed answers,
    which are the grid's, are :func:`reask_answers`'."""
    return tuple(Asked(case.sweep, case.index, tuple(case.center), case.cells, case.asks,
                       tiles=case.tiles or None)
                 for case in document.cases if case.sweep in REASKED)


def reask_faults(reasked) -> list:
    """:func:`precondition_faults` over the re-asked cases, which the test
    server places at the same site as the level's own: every cell past
    :data:`SITE_REACH` from its center, in the same words."""
    grouped: dict = {}
    for made in reasked:
        grouped.setdefault(made.sweep, []).append(made)
    return precondition_faults(grouped)


def reask_answers(document) -> dict:
    """``{(sweep, index): answers}``: each re-asked case's committed
    answers."""
    return {(case.sweep, case.index): tuple(case.game)
            for case in document.cases if case.sweep in REASKED}


_KINDS: dict = {}


def _kind(token: str) -> str:
    """A question's kind, the token's text before its first ``:`` or
    ``@``; a corpus repeats its questions, so each is read once."""
    found = _KINDS.get(token)
    if found is None:
        found = _KINDS[token] = token.split("@", 1)[0].split(":", 1)[0]
    return found


def _real_asks(asks) -> int:
    """How many of ``asks`` the test server asks of its own level too: the
    questions outside ``WRITING``."""
    return sum(1 for token in asks if _kind(token) not in WRITING)


def reask_record(document) -> dict:
    """The re-ask's record: which fixture and game it re-asked, and for each
    sweep of :data:`REASKED` its committed cases, their questions, those
    asked of the ``ServerLevel`` itself, and the digests of their
    ``inputs_line`` and ``answers_line`` as ``fixtures.level_cases`` writes
    them, so a test recomputes them from the fixture as it stands."""
    sweeps = {}
    for sweep in REASKED:
        cases = [case for case in document.cases if case.sweep == sweep]
        sweeps[sweep] = {"cases": len(cases),
                         "asks": sum(len(case.asks) for case in cases),
                         "real": sum(_real_asks(case.asks) for case in cases),
                         "inputs": digest(lc.inputs_line(case) for case in cases),
                         "answers": digest(lc.answers_line(case) for case in cases)}
    return {"of": "fixtures/redstone.json", "game": document.game, "sweeps": sweeps}


def server_exchanges(by_sweep: dict, reasked) -> list:
    """``[(world, cases)]``, one exchange a world the test server asks: the
    overworld's (every sweep's overworld cases but :data:`GRID_ALONE`'s, and
    the re-asked cases) and the nether's (its rows). ``SMALL``'s cases are
    the grid's alone."""
    overworld = [made for sweep in SWEEPS for made in by_sweep[sweep]
                 if made.world == OVERWORLD.name and made.name not in GRID_ALONE]
    nether = [made for sweep in SWEEPS for made in by_sweep[sweep]
              if made.world == NETHER.name and made.name not in GRID_ALONE]
    return [(OVERWORLD, overworld + list(reasked)), (NETHER, nether)]


def driver_moved(before: dict, after: dict) -> list:
    """The words for each driver file whose digest moved between two
    readings."""
    return [f"tools/gametest/{os.path.basename(path)} changed while the level stage was "
            f"asked, so its answers name no one driver: run again"
            for key, path in DRIVER_FILES if before.get(key) != after.get(key)]


def ask_server(exchanges, version, *, keep=False) -> dict:
    """Every exchange put to the game's test server in one launch, as the
    sweep kind ``asks`` (``game_harness.SweepCase``), each written by
    ``probe_redstone.write_exchange`` with its world and the virtual sweeps
    into a directory of its own: ``{"levels": {world: the level stage's
    answer for it}, "recorder": {(sweep, index): answers}, "real": {...},
    "site", "seconds"}`` -- the answers through the recorder and of the
    ``ServerLevel`` itself, a ``-`` for a question that may write. A fault
    of the harness, which ``game_harness.check_run`` names, an answer file
    short of a case or a question, and a driver file that changed while the
    server was asked are each a ``GameFailed``. The work directories are
    removed after unless ``keep``."""
    root = tempfile.mkdtemp(prefix="heaton-voxel-level-server-")
    try:
        requests = []
        for world, cases in exchanges:
            work = os.path.join(root, _slug(world))
            os.makedirs(work)
            pr.write_exchange(work, cases, premises=(), world=world, virtual=VIRTUAL)
            requests.append({"name": _slug(world), "dir": work, "dimension": world.name})
        sweep = game_harness.SweepCase(id=SWEEP_ID, kind="asks", cases=requests,
                                       environment=ENVIRONMENT)
        before = driver_digests()
        harness = game_harness.run([sweep], version, memory=SERVER_MEMORY,
                                   timeout=SERVER_TIMEOUT, keep=keep)
        if keep:
            print(f"  kept the test server's directory {harness.workdir} and the "
                  f"exchanges in {root}", file=sys.stderr)
        if harness.faults:
            raise pr.GameFailed(f"{version}'s test server: " + "; ".join(harness.faults))
        moved = driver_moved(before, driver_digests())
        if moved:
            raise pr.GameFailed(moved[0])
        result = harness.results[SWEEP_ID][0]
        served = {"levels": {}, "recorder": {}, "real": {}, "site": result.get("site"),
                  "seconds": result.get("seconds")}
        for (world, cases), answer in zip(exchanges, result.get("answers") or []):
            work = os.path.join(root, _slug(world))
            served["levels"][world.name] = answer
            for key, name in (("recorder", "answers.tsv"), ("real", "answers-real.tsv")):
                try:
                    with open(os.path.join(work, name), encoding="utf-8") as handle:
                        found = pr.read_answers(handle.read(), cases)
                except FileNotFoundError:
                    raise pr.GameFailed(f"the test server wrote no {name} for "
                                        f"{world.name}") from None
                for made, said in zip(cases, found):
                    served[key][(made.sweep, made.index)] = said
        return served
    finally:
        if not keep:
            shutil.rmtree(root, ignore_errors=True)


def level_faults(exchanges, served, states: int) -> list:
    """Gate L4's refusals (exit 2), in words: an exchange the server gave
    no answer for, or answered short of its cases and questions, or with an
    error; a level whose floor, top or border is not the exchange's world's;
    and a count of the game's block states that is not ``states``, the
    ``pushable`` sweep's."""
    faults = []
    for world, cases in exchanges:
        answer = served["levels"].get(world.name)
        if answer is None:
            faults.append(f"the test server gave no answer for {world.name}")
            continue
        if answer.get("error") is not None:
            faults.append(f"the test server refused {world.name}: {answer['error']}")
        asks = sum(len(made.asks) for made in cases)
        real = sum(_real_asks(made.asks) for made in cases)
        for key, sent in (("cases", len(cases)), ("asks", asks), ("real", real)):
            if answer.get(key) != sent:
                faults.append(f"the test server answered {answer.get(key)} {key} of "
                              f"{world.name}, and {sent} were sent")
        border = answer.get("border")
        if (answer.get("floor") != world.floor or answer.get("top") != world.top
                or not isinstance(border, list)
                or [float(v) for v in border] != [float(v) for v in world.border]):
            faults.append(f"the test server's {world.name} is {answer.get('floor')}.."
                          f"{answer.get('top')} bordered {border}, and the exchange's "
                          f"world {world.floor}..{world.top} bordered "
                          f"{list(world.border)}")
        if answer.get("states") != states:
            faults.append(f"the game has {answer.get('states')} block states and the sweep "
                          f"asked {states}: rerun probe_block_shapes.py --version "
                          f"{GAME_VERSION} first")
    return faults


def server_faults(cases, grid: dict, recorder: dict, real: dict) -> list:
    """Gate L3, in words: every question the test server answered through
    the recorder otherwise than ``grid`` (for a re-asked case its committed
    answer), and every question that writes nothing it answered of the
    ``ServerLevel`` itself otherwise than ``grid`` less its ``+saw:`` parts
    (a question that may write is ``-`` there). Each map is ``{(sweep,
    index): answers}``."""
    faults = []
    for made in cases:
        key = (made.sweep, made.index)
        expected, through, itself = grid[key], recorder.get(key, ()), real.get(key, ())
        for n, token in enumerate(made.asks):
            said = through[n] if n < len(through) else None
            if said != expected[n]:
                faults.append(f"{made.sweep} {made.index}, {token}: the grid answers "
                              f"{expected[n]} and the test server {said} (through the "
                              f"recorder)")
            wanted = "-" if _kind(token) in WRITING else without_seen(expected[n])
            said = itself[n] if n < len(itself) else None
            if said != wanted:
                faults.append(f"{made.sweep} {made.index}, {token}: the grid answers "
                              f"{wanted} and the test server {said} (asked of the "
                              f"ServerLevel itself)")
    return faults


# --------------------------------------------------------------------------
# An older game
# --------------------------------------------------------------------------

#: The older games' names of the push reactions, read as 26.3 names them.
OLDER_NAMES = {"NORMAL": "PUSH_PULL", "DESTROY": "POPPED", "BLOCK": "IMMOVEABLE",
               "PUSH_ONLY": "PUSH", "IGNORE": "IGNORE_ENTITY"}

#: The push reactions 26.3 names (the generated facts' words).
REACTIONS = ("PUSH_PULL", "POPPED", "IMMOVEABLE", "PUSH", "IGNORE_ENTITY")

#: The blocks an older game's ``isPushable`` refuses by name, before it
#: reads a push reaction, by game (javap, 26.2,
#: ``PistonBaseBlock.isPushable``): read off the older jar's bytecode on
#: every run and held to this. 26.3's names none but the pistons, whose own
#: branch it reads first (javap, 26.3), as 26.4's does.
OLDER_NAMED = {"26.2": ("minecraft:crying_obsidian", "minecraft:obsidian",
                        "minecraft:reinforced_deepslate", "minecraft:respawn_anchor"),
               "26.3": (), "26.4": ()}

#: The pistons, whose own branch of ``isPushable`` reads ``extended``
#: before anything else of the state.
PISTONS = (PISTON, STICKY_PISTON)

#: What an older jar is asked: for every block state it has, its text, its
#: push reaction by the older game's own name, whether it is unbreakable
#: (``getDestroySpeed`` -1, the field ``isPushable`` reads) and whether it
#: holds a block entity -- the three values ``isPushable`` reads of a
#: state -- and every block ``PistonBaseBlock.isPushable`` names, read off
#: its bytecode. Kept here, as ``tools/generate_item_registry.py`` keeps its
#: own: ``RedstoneProbe.java`` names 26.3's constants and does not compile
#: against an older jar.
OLDER_JAVA = """\
// The three values PistonBaseBlock.isPushable reads of every block state an
// older game has, and the blocks its isPushable names, read off its
// bytecode. One line a fact, written to the file named first.
import java.io.InputStream;
import java.io.PrintWriter;
import java.lang.classfile.ClassFile;
import java.lang.classfile.ClassModel;
import java.lang.classfile.CodeElement;
import java.lang.classfile.MethodModel;
import java.lang.classfile.Opcode;
import java.lang.classfile.instruction.FieldInstruction;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.TreeSet;
import net.minecraft.SharedConstants;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.server.Bootstrap;
import net.minecraft.world.level.EmptyBlockGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.Property;

public class OlderPushProbe {
    @SuppressWarnings({"rawtypes", "unchecked"})
    static String text(BlockState state) {
        String name = String.valueOf(BuiltInRegistries.BLOCK.getKey(state.getBlock()));
        List<Property<?>> properties = new ArrayList<>(state.getProperties());
        if (properties.isEmpty()) return name;
        properties.sort(Comparator.comparing(Property::getName));
        StringBuilder out = new StringBuilder(name).append('[');
        for (int i = 0; i < properties.size(); i++) {
            Property property = properties.get(i);
            if (i > 0) out.append(',');
            out.append(property.getName()).append('=')
               .append(property.getName(state.getValue(property)));
        }
        return out.append(']').toString();
    }

    public static void main(String[] args) throws Exception {
        SharedConstants.tryDetectVersion();
        Bootstrap.bootStrap();
        try (PrintWriter out = new PrintWriter(args[0], StandardCharsets.UTF_8)) {
            for (Block block : BuiltInRegistries.BLOCK) {
                for (BlockState state : block.getStateDefinition().getPossibleStates()) {
                    boolean unbreakable = state.getDestroySpeed(EmptyBlockGetter.INSTANCE,
                                                                BlockPos.ZERO) == -1.0f;
                    out.println("state\\t" + text(state) + "\\t"
                                + state.getPistonPushReaction().name() + "\\t"
                                + (unbreakable ? 1 : 0) + "\\t"
                                + (state.hasBlockEntity() ? 1 : 0));
                }
            }
            byte[] bytes;
            try (InputStream in = Block.class.getClassLoader().getResourceAsStream(
                    "net/minecraft/world/level/block/piston/PistonBaseBlock.class")) {
                bytes = in.readAllBytes();
            }
            ClassModel model = ClassFile.of().parse(bytes);
            TreeSet<String> named = new TreeSet<>();
            int methods = 0;
            for (MethodModel method : model.methods()) {
                if (!method.methodName().stringValue().equals("isPushable")) continue;
                methods++;
                for (CodeElement element : method.code().orElseThrow()) {
                    if (element instanceof FieldInstruction field
                            && field.opcode() == Opcode.GETSTATIC
                            && field.owner().asInternalName()
                                    .equals("net/minecraft/world/level/block/Blocks")) {
                        Object found = Blocks.class.getField(field.name().stringValue()).get(null);
                        named.add(String.valueOf(BuiltInRegistries.BLOCK.getKey((Block) found)));
                    }
                }
            }
            out.println("methods\\t" + methods);
            for (String block : named) out.println("named\\t" + block);
        }
    }
}
"""


class Older(NamedTuple):
    """What an older game answered: the version it was named by, its id
    and DataVersion, every state as ``(text, reaction, unbreakable,
    block_entity)``, the reaction by the older game's own name, and the
    blocks its ``isPushable`` names, the pistons among them."""

    version: str
    game: str
    data_version: int
    states: tuple
    named: tuple


def read_older(version: str, game: str, data_version: int, text: str) -> Older:
    """The table ``OlderPushProbe`` wrote, read; ``GameFailed`` where it is
    not one, or where no ``isPushable`` was found to read."""
    states, named, methods = [], [], None
    for number, line in enumerate(text.split("\n"), 1):
        if not line:
            continue
        fields = line.split("\t")
        if fields[0] == "state" and len(fields) == 5 and fields[3] in "01" \
                and fields[4] in "01" and fields[3] and fields[4]:
            states.append((fields[1], fields[2], fields[3] == "1", fields[4] == "1"))
        elif fields[0] == "named" and len(fields) == 2:
            named.append(fields[1])
        elif fields[0] == "methods" and len(fields) == 2 and fields[1].isdigit():
            methods = int(fields[1])
        else:
            raise pr.GameFailed(f"--older {version}: line {number} of the older game's "
                                f"table is no fact: {line!r}")
    if not methods:
        raise pr.GameFailed(f"--older {version}: the jar's PistonBaseBlock has no "
                            f"isPushable to read")
    return Older(version, game, data_version, tuple(states), tuple(sorted(named)))


def ask_older(version: str) -> Older:
    """The older game ``version`` asked :data:`OLDER_JAVA` with no server,
    through its own jar and the launcher's JDK; ``GameFailed`` where the
    run failed."""
    classpath, info = game_classpath(version)
    work = tempfile.mkdtemp(prefix="heaton-voxel-level-older-")
    try:
        source = os.path.join(work, "OlderPushProbe.java")
        with open(source, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(OLDER_JAVA)
        table = os.path.join(work, "older.tsv")
        done = subprocess.run([pr.JRE, "-Xmx2G", "-cp", os.pathsep.join(classpath), source,
                               table], cwd=work, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True)
        if done.returncode != 0 or not os.path.exists(table):
            raise pr.GameFailed(f"--older {version}: the Java run failed (exit "
                                f"{done.returncode}): it needs a JDK, which the "
                                f"launcher's runtime is:\n{done.stdout[-3000:]}")
        with open(table, encoding="utf-8") as handle:
            return read_older(version, str(info["id"]), int(info["world_version"]),
                              handle.read())
    finally:
        shutil.rmtree(work, ignore_errors=True)


def older_why(version: str) -> str | None:
    """Why ``version`` cannot be asked as an older game -- :data:`OLDER_NAMED`
    has no table of the blocks its ``isPushable`` names -- or None."""
    if version not in OLDER_NAMED:
        return (f"--older {version}: no table of the blocks {version}'s isPushable names; "
                f"read PistonBaseBlock.isPushable off its jar and add one")
    return None


def push_answer(name: str, extended: bool, reaction: str, unbreakable: bool,
                block_entity: bool, named=()) -> str:
    """The branch of ``isPushable`` that answers for a state at a free cell,
    from what it reads of the state, in the order it reads them (javap,
    26.3, ``PistonBaseBlock.isPushable`` 35-205): ``free`` for air; for an
    older game a block it names refuses as ``IMMOVEABLE`` does; ``piston:
    extended`` or ``piston:retracted`` for a piston's own branch;
    ``unbreakable``; the reaction where it decides (``IMMOVEABLE``,
    ``POPPED``, ``PUSH``); ``block entity``; else ``free``. ``reaction`` is
    by 26.3's name."""
    if name in AIR_BLOCKS:
        return "free"
    if name in named:
        return "IMMOVEABLE"
    if name in PISTONS:
        return "piston:extended" if extended else "piston:retracted"
    if unbreakable:
        return "unbreakable"
    if reaction in ("IMMOVEABLE", "POPPED", "PUSH"):
        return reaction
    if block_entity:
        return "block entity"
    return "free"


def _registry_state(text: str):
    """``text`` as a state ``block_registry`` has, every property it takes
    and no other at a value it takes, or None. A property the newer game
    gave its block since -- 26.4's ``playlist_mode`` on the jukebox -- is
    taken at its default, which is how the newer game loads the older
    state; a property the block no longer takes is no state it has."""
    try:
        state = BlockState.parse(text)
    except ValueError:
        return None
    takes = properties_of(state.name)
    if takes is None or not set(state.properties) <= set(takes):
        return None
    if any(value not in takes[key] for key, value in state.properties.items()):
        return None
    missing = set(takes) - set(state.properties)
    if missing:
        defaults = default_properties(state.name)
        if not missing <= set(defaults):
            return None
        filled = dict(defaults)
        filled.update(state.properties)
        state = BlockState(state.name, {key: filled[key] for key in sorted(filled)})
    return state


def older_faults(older: Older) -> tuple:
    """``(exit, faults)`` for an older game: exit 2 where the blocks its
    ``isPushable`` names are not the ones :data:`OLDER_NAMED` lists for it,
    or a push reaction is one :data:`OLDER_NAMES` does not read; exit 1
    (gate L7) for each state that is no state ``block_registry`` has with
    the same properties, and each whose answer from its three values is not
    the one the generated facts give it; ``(0, [])`` where none."""
    v = older.version
    table = tuple(sorted(OLDER_NAMED[v]))
    named = tuple(block for block in older.named if block not in PISTONS)
    if named != table:
        return 2, [f"--older {v}: its isPushable names {', '.join(named) or 'no block'}, "
                   f"and OLDER_NAMED lists {', '.join(table)}: read "
                   f"PistonBaseBlock.isPushable off its jar again"]
    unread = sorted({reaction for _t, reaction, _u, _b in older.states
                     if reaction not in OLDER_NAMES and reaction not in REACTIONS})
    if unread:
        return 2, [f"--older {v}: the push reaction {unread[0]} is one OLDER_NAMES does "
                   f"not read"]
    faults = []
    for text, reaction, unbreakable, block_entity in older.states:
        state = _registry_state(text)
        if state is None:
            faults.append(f"--older {v}: {text} is no state block_registry has with the "
                          f"same properties")
            continue
        extended = state.properties.get("extended") == "true"
        found = mechanics(state.name, state.properties)
        theirs = push_answer(state.name, extended, OLDER_NAMES.get(reaction, reaction),
                             unbreakable, block_entity, table)
        ours = push_answer(state.name, extended, found.push, bool(found.unbreakable),
                           bool(found.block_entity))
        if theirs != ours:
            faults.append(f"--older {v}: {text}: isPushable takes {theirs} from {v}'s "
                          f"three values, and the facts give {ours}")
    return (1 if faults else 0), faults


def older_record(older: Older) -> dict:
    """The fixture's record of an older game: its DataVersion, how many
    states it has, how many of them read otherwise than the facts in the
    three values themselves (``raw_differ``; the blocks it names, whose
    reaction 26.3 made ``IMMOVEABLE``, among them), the blocks its
    ``isPushable`` names, and how many states each push reaction has, by
    26.3's name."""
    reactions: dict = {}
    differ = 0
    for text, reaction, unbreakable, block_entity in older.states:
        ours = OLDER_NAMES.get(reaction, reaction)
        reactions[ours] = reactions.get(ours, 0) + 1
        state = _registry_state(text) or BlockState.parse(text)
        found = mechanics(state.name, state.properties)
        if (ours, unbreakable, block_entity) != (found.push, bool(found.unbreakable),
                                                 bool(found.block_entity)):
            differ += 1
    return {"data_version": older.data_version, "states": len(older.states),
            "raw_differ": differ,
            "blocks": [block for block in older.named if block not in PISTONS],
            "reactions": dict(sorted(reactions.items()))}


# --------------------------------------------------------------------------
# The fixture
# --------------------------------------------------------------------------


def _compact(value) -> str:
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False)


def pushable_table(cases, game) -> dict:
    """``isPushable`` for every state the ``pushable`` cases asked, as the
    fixture holds it: the 24 questions, each distinct answer pattern once
    (sorted), every block whose states all answer alike by its pattern's
    number (``blocks``), and every block whose states part with each of its
    states listed (``split``). Refused where it does not expand
    (``fixtures.level_cases.expand_pushable``) to the answers it was made
    from."""
    by_state = {}
    for made, said in zip(cases, game):
        state = made.cells.get(O)
        by_state[state_text(state) if state is not None else pr.AIR] = "".join(said)
    patterns = sorted(set(by_state.values()))
    number = {pattern: n for n, pattern in enumerate(patterns)}
    blocks, split = {}, {}
    seen = []
    for made in cases:
        state = made.cells.get(O)
        name = state.name if state is not None else pr.AIR
        if not seen or seen[-1] != name:
            seen.append(name)
    for block in sorted(set(seen)):
        texts = [state_text(state) for state in states_of(block)]
        found = {by_state.get(text) for text in texts}
        if len(found) == 1 and None not in found:
            blocks[block] = number[found.pop()]
        else:
            split[block] = {text: number[by_state[text]] for text in texts
                            if text in by_state}
    table = {"asks": list(PUSH_ASKS), "patterns": patterns, "blocks": blocks,
             "split": split}
    if lc.expand_pushable(table) != by_state:
        raise SystemExit("the pushable table does not expand to the answers it was made "
                         "from: nothing written")
    return table


def _cells_json(cells, numbers) -> list:
    return [[x, y, z, numbers[state_text(state)]]
            for (x, y, z), state in sorted(cells.items(),
                                           key=lambda item: (item[0][1], item[0][2],
                                                             item[0][0]))]


def _case_json(made, numbers) -> dict:
    out = {"sweep": made.sweep, "index": made.index}
    if made.sweep in HAND_SWEEPS:
        out["name"] = made.name
        out["twin"] = made.twin
    if made.world != OVERWORLD.name:
        out["world"] = made.world
    out["center"] = list(made.center)
    out["cells"] = _cells_json(made.cells, numbers)
    out["asks"] = list(made.asks)
    out["game"] = list(made.game)
    if made.sweep in HAND_SWEEPS:
        out["expect"] = dict(made.expect)
    return out


def _mapping_lines(lines: list, key: str, mapping: dict, indent: str, last: bool) -> None:
    lines.append(f"{indent}{_compact(key)}: {{")
    items = list(mapping.items())
    for n, (name, value) in enumerate(items):
        comma = "," if n < len(items) - 1 else ""
        lines.append(f"{indent}  {_compact(name)}: {_compact(value)}{comma}")
    lines.append(f"{indent}}}" + ("" if last else ","))


def compose(document: LevelStage) -> str:
    """The fixture's text: its keys in a fixed order, and the premises, the
    pools, the state table, the sweeps, the ``pushable`` table's patterns
    and blocks, the older games and the cases one to a line, so a
    regeneration diffs by line. The state table is the committed cases'
    own states, sorted. Nothing a launch draws (a site, a time, a path) is
    in it."""
    states = sorted({state_text(state) for made in document.cases
                     for state in made.cells.values()})
    numbers = {text: n for n, text in enumerate(states)}
    lines = ["{"]
    lines.append('  "generated_by": "tools/probe_level.py",')
    lines.append(f'  "game": {_compact(document.game)},')
    lines.append(f'  "data_version": {_compact(document.data_version)},')
    lines.append(f'  "facts_game": {_compact(document.facts_game)},')
    lines.append(f'  "drivers": {_compact(document.drivers)},')
    lines.append(f'  "stages": {_compact(document.stages)},')
    _mapping_lines(lines, "premises", dict(sorted(document.premises.items())), "  ", False)
    _mapping_lines(lines, "pool", document.pool, "  ", False)
    lines.append('  "states": [')
    for n, text in enumerate(states):
        comma = "," if n < len(states) - 1 else ""
        lines.append(f"    {_compact(text)}{comma}")
    lines.append("  ],")
    _mapping_lines(lines, "sweeps", {name: document.sweeps[name] for name in SWEEPS
                                     if name in document.sweeps}, "  ", False)
    table = document.pushable
    lines.append('  "pushable": {')
    lines.append(f'    "asks": {_compact(table["asks"])},')
    lines.append('    "patterns": [')
    for n, pattern in enumerate(table["patterns"]):
        comma = "," if n < len(table["patterns"]) - 1 else ""
        lines.append(f"      {_compact(pattern)}{comma}")
    lines.append("    ],")
    _mapping_lines(lines, "blocks", dict(sorted(table["blocks"].items())), "    ", False)
    _mapping_lines(lines, "split", dict(sorted(table["split"].items())), "    ", True)
    lines.append("  },")
    lines.append(f'  "reask": {_compact(document.reask)},')
    _mapping_lines(lines, "older", dict(sorted(document.older.items())), "  ", False)
    lines.append('  "cases": [')
    for n, made in enumerate(document.cases):
        comma = "," if n < len(document.cases) - 1 else ""
        lines.append(f"    {_compact(_case_json(made, numbers))}{comma}")
    lines.append("  ]")
    lines.append("}")
    return "\n".join(lines) + "\n"


class ReadBack(Exception):
    """Gate L6: the composed text does not come back as it went in."""


def read_back(text: str) -> LevelStage:
    """Gate L6: the composed text read back through
    ``fixtures.level_cases.read_level_stage``, every committed case answered
    again by the model, and the text composed again: :class:`ReadBack`
    unless all of it comes out as it went in."""
    try:
        document = read_level_stage(text=text)
    except NBTError as broken:
        raise ReadBack(f"read back, the fixture does not read: {broken}") from None
    for made in document.cases:
        model = model_answers(made)
        if tuple(model) != tuple(made.game):
            token = next(t for t, g, m in zip(made.asks, made.game, model) if g != m)
            raise ReadBack(f"read back, {made.sweep} {made.index} answers {token} "
                           f"otherwise than it was composed with")
    if compose(document) != text:
        raise ReadBack("the fixture read back composes to another text")
    return document


class Unheld(Exception):
    """Gate L5 cannot hold the sweeps to the fixture the run would replace:
    it is the game's own and cannot be read back, or which game's it is
    cannot be told. Nothing is written."""


def held_fixture(path: str, version: str):
    """``(fixture, note)`` for gate L5: the fixture at ``path`` read back
    where it is ``version``'s, with no note; ``(None, note)`` where there is
    no file there or it is another game's, which holds nothing.
    :class:`Unheld` where it cannot be read or is ``version``'s and does not
    read back."""
    shown = pr._shown(path)
    if not os.path.exists(path):
        return None, f"gate L5: no fixture at {shown}, so nothing holds the sweeps"
    try:
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        game = json.loads(text).get("game")
    except (OSError, UnicodeDecodeError, ValueError, AttributeError) as broken:
        raise Unheld(f"gate L5: the fixture at {shown} cannot be read ({broken}), so the "
                     f"sweeps cannot be held to it: restore it or move it aside; nothing "
                     f"written") from None
    if not isinstance(game, str):
        raise Unheld(f"gate L5: the fixture at {shown} names no game it was asked of, so "
                     f"the sweeps cannot be held to it: restore it or move it aside; "
                     f"nothing written")
    if game != version:
        return None, (f"gate L5: the fixture at {shown} is {game}'s, not {version}'s: the "
                      f"sweeps are held only to a fixture of the game asked")
    try:
        return read_level_stage(text=text), None
    except (NBTError, ValueError) as broken:
        raise Unheld(f"gate L5: the fixture at {shown} is {version}'s and does not read "
                     f"back ({broken}), so the sweeps cannot be held to it: restore it or "
                     f"move it aside; nothing written") from None


def _case_parting(now: tuple, then: tuple) -> str | None:
    indices, held = [case.index for case in now], [case.index for case in then]
    if indices != held:
        first = next((n for n, (one, other) in enumerate(zip(indices, held))
                      if one != other), min(len(indices), len(held)))
        return (f"its committed cases: {len(held)} committed, {len(indices)} now, "
                f"parting at the sample's case {first}")
    for one, other in zip(now, then):
        if one != other:
            field = next(f for f in Case._fields if getattr(one, f) != getattr(other, f))
            return f"its committed case {one.index}: its {field}"
    return None


def moved(document: LevelStage, committed: LevelStage) -> list:
    """Gate L5: ``(sweep, where)`` for each sweep ``committed`` holds whose
    record, or whose committed cases read back as
    :class:`~fixtures.level_cases.Case` values, part from what ``document``
    holds of it, in that order."""
    found = []
    for name in SWEEPS:
        if name not in committed.sweeps:
            continue
        if name not in document.sweeps:
            found.append((name, "this run made no record of it"))
            continue
        where = pr._record_parting(document.sweeps[name], committed.sweeps[name])
        if where is None:
            where = _case_parting(
                tuple(case for case in document.cases if case.sweep == name),
                tuple(case for case in committed.cases if case.sweep == name))
        if where is not None:
            found.append((name, where))
    return found


def sweep_record(sweep, cases, game, chosen, strata, asked_cases, grid_alone=(),
                 reordered=None) -> dict:
    """A sweep's record: its seed, how many cases, how many committed, how
    many questions the test server asked through the recorder and of the
    ``ServerLevel`` itself (``asked_cases``, the cases it was sent), the
    digests of every case's inputs and answers (not only the sample's), its
    strata, and how it was asked -- with what was asked of the grid alone,
    and for the resolver how many extending U shapes are reordered."""
    record = {"seed": SWEEP_IDS[sweep], "count": len(cases), "sample": len(chosen),
              "asks": sum(len(made.asks) for made in asked_cases),
              "real": sum(_real_asks(made.asks) for made in asked_cases),
              "inputs": digest(lc.inputs_line(made) for made in cases),
              "answers": digest(lc.answers_line(made, said)
                                for made, said in zip(cases, game)),
              "strata": list(strata), "asked": ["grid", "level"]}
    if grid_alone:
        record["grid_alone"] = list(grid_alone)
    if reordered is not None:
        record["reordered"] = reordered
    return record


def pools_json() -> dict:
    """The probe's pools as the fixture holds them: each ``[word, weight]``,
    and the representatives as state texts."""
    return {"motion": [list(item) for item in MOTION_POOL],
            "blob": [list(item) for item in BLOB_POOL],
            "line": [list(item) for item in LINE_POOL],
            "sources": [list(item) for item in SOURCES],
            "representatives": [state_text(state) for state in representatives()]}


def _committed(made, said) -> Case:
    return Case(made.sweep, made.index, tuple(made.center), dict(made.cells),
                tuple(made.asks), tuple(said), world=made.world, name=made.name,
                expect=None if made.expect is None else dict(made.expect), twin=made.twin)


def _say(lines, stream=None):
    for line in lines:
        print(line, file=stream)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--version", required=True,
                        help="an installed game version, e.g. 26.3")
    parser.add_argument("--check", action="store_true",
                        help="every gate, and write nothing")
    parser.add_argument("--grid", action="store_true",
                        help="ask the grid and the model alone, and write nothing")
    parser.add_argument("--dump", metavar="DIR",
                        help="with --grid: write every case and the game's answers "
                             "into DIR, outside the repository, and compare nothing")
    parser.add_argument("--older", metavar="VERSION", action="append", default=[],
                        help="also ask an older installed game the three values "
                             "isPushable reads of every state (repeatable)")
    parser.add_argument("--keep", action="store_true",
                        help="keep the test server's work directory, and say where")
    parser.add_argument("--out", default=FIXTURE_LEVEL_STAGE, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)

    if args.dump is not None and not args.grid:
        print("--dump is a --grid run's: give --grid with it", file=sys.stderr)
        return 2
    if args.dump is not None and _inside_repository(args.dump):
        print(f"--dump {args.dump} is inside the repository: name a scratch directory",
              file=sys.stderr)
        return 2
    for older in args.older:
        why = older_why(older)
        if why:
            print(why, file=sys.stderr)
            return 2
    stale = pr.stale_tables(args.version)
    if stale:
        print(stale, file=sys.stderr)
        return 2
    classpath, version_info = game_classpath(args.version)
    game_id, data_version = str(version_info["id"]), int(version_info["world_version"])
    if game_id != GAME_VERSION or data_version != DATA_VERSION:
        print(f"the jar is {game_id} (DataVersion {data_version}) and the generated "
              f"facts are {GAME_VERSION}'s ({DATA_VERSION}): rerun "
              f"probe_block_shapes.py first", file=sys.stderr)
        return 2
    why = redstone_why(REDSTONE_PATH, args.version)
    if why:
        print(why, file=sys.stderr)
        return 2
    unready = None if args.dump is not None else model_why()
    if unready:
        print(f"{unready}: the model cannot be compared yet, and --dump asks the "
              f"game alone; nothing written", file=sys.stderr)
        return 2

    started = time.monotonic()
    by_sweep = {}
    for sweep in SWEEPS:
        made_at = time.monotonic()
        by_sweep[sweep] = sweep_cases(sweep)
        print(f"  {sweep}: {len(by_sweep[sweep])} cases made in "
              f"{time.monotonic() - made_at:.1f} s", file=sys.stderr)
    faults = precondition_faults(by_sweep)
    if faults:
        for fault in faults[:20]:
            print(fault, file=sys.stderr)
        print(f"{len(faults)} cases cannot be asked as made; nothing written",
              file=sys.stderr)
        return 2
    drivers = driver_digests()

    every = [made for sweep in SWEEPS for made in by_sweep[sweep]]
    by_world: dict = {}
    for made in every:
        by_world.setdefault(made.world, []).append(made)
    said: dict = {}
    premises: dict = {}
    for name, cases in by_world.items():
        world = WORLDS[name]
        if args.dump is not None:
            work = os.path.join(args.dump, _slug(world))
            os.makedirs(work, exist_ok=True)
            for output in _OUTPUTS:
                if os.path.lexists(os.path.join(work, output)):
                    os.remove(os.path.join(work, output))
        else:
            work = tempfile.mkdtemp(prefix="heaton-voxel-level-")
        asked_at = time.monotonic()
        print(f"asking {args.version} {len(cases)} cases over the grid, in {name} ...",
              file=sys.stderr)
        try:
            found = ask_grid(cases, classpath, work, world)
        except pr.GameFailed as failed:
            print(failed, file=sys.stderr)
            return 2
        finally:
            if args.dump is None:
                shutil.rmtree(work, ignore_errors=True)
        print(f"  the game answered in {time.monotonic() - asked_at:.1f} s, over a grid "
              f"level overriding {found.overrides} methods of Level", file=sys.stderr)
        premises.update(found.premises)
        for made, answers in zip(cases, found.answers):
            said[(made.sweep, made.index)] = answers
    game = {sweep: [said[(made.sweep, made.index)] for made in by_sweep[sweep]]
            for sweep in SWEEPS}
    asked = sum(len(made.asks) for made in every)

    if args.dump is not None:
        for name in by_world:
            print(f"  {name}: {len(by_world[name])} cases and the game's answers in "
                  f"{os.path.join(args.dump, _slug(WORLDS[name]))}")
        unready = model_why()
        if unready:
            print(f"the reordered stratum was not counted: {unready}; nothing refused "
                  f"for it")
        else:
            count = reordered_count(by_sweep["resolver"],
                                    reordered_flags(by_sweep["resolver"]))
            print(f"the resolver corpus holds {count} reordered cases among its "
                  f"extending constructed collisions")
        print(f"--dump: {asked} answers of {len(every)} cases asked over the grid and "
              f"compared with nothing; nothing written in the repository "
              f"({time.monotonic() - started:.0f} s)")
        return 0

    for line in pr.premise_changes(premises, args.out):
        print(line)
    disagreements = []
    for sweep in SWEEPS:
        compared_at = time.monotonic()
        disagreements.extend(compare(by_sweep[sweep], game[sweep]))
        print(f"  {sweep}: the model answered {len(by_sweep[sweep])} cases in "
              f"{time.monotonic() - compared_at:.1f} s", file=sys.stderr)
    if disagreements:
        print(f"{len(disagreements)} answers disagree with the game; nothing written")
        for each in disagreements[:20]:
            name = f" {each.case.name}" if each.case.name else ""
            print(f"  {each.case.sweep} {each.case.index}{name} {each.ask}: the game "
                  f"{each.game}, the model {each.model}\n    {_show(each.case)}")
        return 1
    faults = hand_faults(by_sweep["hand"], game["hand"])
    if faults:
        for fault in faults:
            print(fault)
        print(f"{len(faults)} hand faults; nothing written")
        return 1

    flags = reordered_flags(by_sweep["resolver"])
    count = reordered_count(by_sweep["resolver"], flags)
    print(f"the resolver corpus holds {count} reordered cases among its extending "
          f"constructed collisions")
    refusals = []
    strata_of = {}
    for sweep in CAPS:
        cases = by_sweep[sweep]
        strata_of[sweep] = [stratum(made, answers, flag) for made, answers, flag
                            in zip(cases, game[sweep], flags if sweep == "resolver"
                                   else [False] * len(cases))]
        refusals.extend(required_faults(sweep, strata_of[sweep]))
        print(f"  {sweep}: {len(cases)} cases, {len(set(strata_of[sweep]))} strata")
    fault = floor_fault(count)
    if fault:
        refusals.append(fault)
    if refusals:
        for refusal in refusals:
            print(refusal)
        print("nothing written")
        return 1

    olders = {}
    for version in args.older:
        print(f"asking {version} the three values isPushable reads of every state ...",
              file=sys.stderr)
        try:
            older = ask_older(version)
        except pr.GameFailed as failed:
            print(failed, file=sys.stderr)
            return 2
        if older.data_version >= DATA_VERSION:
            print(f"--older {version} is DataVersion {older.data_version}, no older than "
                  f"{GAME_VERSION}'s {DATA_VERSION}", file=sys.stderr)
            return 2
        code, faults = older_faults(older)
        if faults:
            for fault in faults[:20]:
                print(fault, file=sys.stderr if code == 2 else None)
            if code == 1:
                print(f"{len(faults)} states of {version} part from the generated facts; "
                      f"nothing written")
            return code
        olders[older.game] = older_record(older)
        record = olders[older.game]
        print(f"  {version}: {record['states']} states, each answered as the facts "
              f"answer it; {record['raw_differ']} differ in the three values themselves, "
              f"in {len(record['blocks'])} blocks its isPushable names")

    if args.grid:
        print(f"the model agrees with {args.version} on every case asked over the grid: "
              f"{asked} answers of {len(every)} cases; the test server was not asked: "
              f"nothing written ({time.monotonic() - started:.0f} s)")
        return 0

    redstone_document = read_redstone(REDSTONE_PATH)
    reasked = reask_cases(redstone_document)
    faults = reask_faults(reasked)
    if faults:
        for fault in faults[:20]:
            print(fault, file=sys.stderr)
        print(f"{len(faults)} cases cannot be asked as made; nothing written",
              file=sys.stderr)
        return 2
    exchanges = server_exchanges(by_sweep, reasked)
    asked_at = time.monotonic()
    print(f"asking {args.version} {sum(len(cases) for _w, cases in exchanges)} cases "
          f"inside the test server ...", file=sys.stderr)
    try:
        served = ask_server(exchanges, args.version, keep=args.keep)
    except pr.GameFailed as failed:
        print(failed, file=sys.stderr)
        return 2
    print(f"  the test server answered in {time.monotonic() - asked_at:.1f} s",
          file=sys.stderr)
    moved_drivers = driver_moved(drivers, driver_digests())
    if moved_drivers:
        print(moved_drivers[0], file=sys.stderr)
        return 2
    faults = level_faults(exchanges, served, len(by_sweep["pushable"]))
    if faults:
        for fault in faults:
            print(fault, file=sys.stderr)
        return 2
    grid = dict(said)
    grid.update(reask_answers(redstone_document))
    sent = [made for _world, cases in exchanges for made in cases]
    faults = server_faults(sent, grid, served["recorder"], served["real"])
    if faults:
        for fault in faults[:20]:
            print(fault)
        print(f"the grid and the test server part on {len(faults)} answers; nothing "
              f"written")
        return 1
    through = sum(len(made.asks) for made in sent)
    itself = sum(_real_asks(made.asks) for made in sent)
    pushable_asks = sum(len(made.asks) for made in by_sweep["pushable"])
    print(f"  pushable: {len(by_sweep['pushable']):,} states and {pushable_asks:,} push "
          f"answers agreed three ways")
    print(f"  resolver: {len(by_sweep['resolver']):,} configurations agreed on the result "
          f"and on both lists in order")
    print(f"  piston: {len(by_sweep['piston']):,} cases; hand: {len(by_sweep['hand'])} "
          f"cases; rows: {len(by_sweep['rows'])} cases")
    print(f"  re-asked: {len(reasked)} cases of fixtures/redstone.json, every answer as "
          f"committed")

    sent_keys = {(made.sweep, made.index) for made in sent}
    sweeps = {}
    committed = []
    for sweep in SWEEPS:
        cases = by_sweep[sweep]
        if sweep == "pushable":
            chosen, strata = (), tuple(sorted({"".join(answers) for answers in game[sweep]}))
        elif sweep in HAND_SWEEPS:
            chosen, strata = sample(sweep, cases, game[sweep])
        else:
            chosen, strata = sample(sweep, cases, game[sweep], strata_of[sweep])
        alone = []
        if sweep == "rows":
            alone = sorted({made.world for made in cases
                            if (made.sweep, made.index) not in sent_keys})
        elif sweep in HAND_SWEEPS:
            alone = [made.name for made in cases if (made.sweep, made.index) not in sent_keys]
        sweeps[sweep] = sweep_record(
            sweep, cases, game[sweep], chosen, strata,
            [made for made in cases if (made.sweep, made.index) in sent_keys], alone,
            count if sweep == "resolver" else None)
        committed.extend(_committed(cases[p], game[sweep][p]) for p in chosen)
    levels = {name: {"floor": answer["floor"], "top": answer["top"],
                     "border": answer["border"]}
              for name, answer in served["levels"].items()}
    document = LevelStage(
        GAME_VERSION, DATA_VERSION, GAME_VERSION,
        {**{key: drivers[key] for key, _path in DRIVER_FILES},
         "protocol": game_harness.PROTOCOL},
        {"grid": {"ran": True, "why": GRID_WHY},
         "level": {"ran": True, "worlds": levels, "why": LEVEL_WHY}},
        premises, pools_json(), (), sweeps,
        pushable_table(by_sweep["pushable"], game["pushable"]),
        reask_record(redstone_document), olders, tuple(committed))
    text = compose(document)
    try:
        held, unheld = held_fixture(args.out, args.version)
    except Unheld as refused:
        print(refused)
        return 1
    if held is None:
        print(unheld)
    else:
        try:
            composed = read_level_stage(text=text)
        except NBTError as broken:
            print(f"read back, the fixture does not read: {broken}")
            return 1
        parted = moved(composed, held)
        if parted:
            for name, where in parted:
                print(f"the sweep {name} came out otherwise than committed for "
                      f"{args.version}: {where}; nothing written")
            return 1
        for name in SWEEPS:
            if name in held.sweeps:
                print(f"gate L5: the sweep {name} came out as committed")
        dropped = sorted(set(held.older) - set(olders))
        if dropped and not args.check:
            print(f"the committed fixture holds what {', '.join(dropped)} was asked, and "
                  f"this run does not ask it: give --older {dropped[0]}; nothing written")
            return 1
    try:
        read_back(text)
    except ReadBack as fault:
        print(fault)
        return 1
    size = len(text.encode("utf-8"))
    closing = (f"the model agrees with {args.version} on every case asked: {asked} "
               f"answers over the grid, {through} inside the test server, {itself} of "
               f"them of the ServerLevel itself; not asked: what a stroke moves once it "
               f"starts, any tick, any entity")
    seconds = time.monotonic() - started
    if args.check:
        print(f"{closing}; --check: nothing written ({size} bytes composed, "
              f"{seconds:.0f} s)")
        return 0
    try:
        with open(args.out, encoding="utf-8", newline="") as handle:
            standing = handle.read()
    except (OSError, UnicodeDecodeError):
        standing = None
    if standing == text:
        print(f"{closing}; {pr._shown(args.out)} already as composed: nothing written "
              f"({seconds:.0f} s)")
        return 0
    pr.write_fixture(args.out, text)
    print(f"{closing}; wrote {pr._shown(args.out)} ({size} bytes, {seconds:.0f} s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
