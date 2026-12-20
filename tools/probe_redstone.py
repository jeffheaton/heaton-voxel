#!/usr/bin/env python3
"""Ask the game's own redstone code what craft's static model answers, and
vendor the cases where they agree, or nothing.

``heaton_voxel.craft.redstone`` ports the game's signal code for the
fifteen families of its ``FAMILIES`` -- dust, the repeater, the two
redstone torches, the lamp, the lever, the comparator, the hopper, the
dispenser with the dropper, the piston, the trapdoor, the note block, the
powered rail with the activator rail, and the rail -- and the rest of the
blocks its side tables judge (five containers, a piston's arm and a moving
piston, the observer and the daylight detector, the lectern, the waxed
copper bulb and the TNT), line by line,
with the arithmetic a comparator reads a container by, and a port is only a
reading of the bytecode. This asks the bytecode itself. It runs one Java
source file, ``tools/gametest/RedstoneProbe.java`` (:data:`PROBE_JAVA`),
against the installed jar, through the launcher's own
runtime (a full JDK), with no server: the getter stage, which asks the
game's code over a level holding nothing but the case.

**The grid level.** The questions take a ``Level`` -- the wire's target
strength, a diode's input, a torch's, every ``neighborChanged`` -- and no
server makes one. So the Java generates a subclass of ``Level`` at run time
(``java.lang.classfile``), allocates it without running any constructor,
and overrides every method of ``Level`` it may -- public or protected,
neither static nor final, its own or an interface's -- but the default
methods of ``SignalGetter``, ``BlockGetter`` and ``LevelHeightAccessor``,
which are the game's own code under test: 224 in 26.3, and the run says how
many. Each override hands its name and
arguments to one method that answers blocks out of a grid (air elsewhere),
a few fixed facts -- not the client, the vanilla feature set, a floor of
-64, a height of 384 and the game's default world border (or the floor,
height and border an exchange's ``level.txt`` gives, which this probe never
writes), a tick list that has nothing scheduled -- records the writes an
update makes (``set``, ``tick``, ``remove``, and a block event, ``event``)
without making them, and throws on anything else. A method that reads more
of a world than the grid answers therefore refuses the run, naming itself:
the premise is checked on every question, never assumed.
``fixtures/redstone.json`` records it (``stages.getter.level`` is
``"grid"``), and ``tools/probe_level.py`` re-asks the committed ``update``,
``item_update`` and ``analog`` cases inside the test server, through the
same Java file.

Two answers reach past the blocks. ``getBlockEntity`` answers the block
entity of a case's tile: a case holding block entities carries the tag of
each (its ``tiles``, sent in ``tiles.tsv`` as the game's ``Tag.toString()``
writes them and parsed by its ``TagParser``), and before each question the
Java makes every one afresh with the game's own ``BlockEntity.loadStatic``
and gives it the grid as its level, as ``LevelChunk.setBlockEntity`` does
for a block entity it adds (javap, 26.3), so a question that changes one
leaves the next one's as given, and what a block entity reads of its level
meets the same refusal. A tile ``loadStatic`` makes nothing of refuses the
run, naming the case and the cell. The item components are bound first, as
a server binds them on start, so a stack in a tag loads with its item's
components. And the entity queries -- ``getEntitiesOfClass`` with or without
a predicate, and ``getEntities`` by an entity -- answer no entity and are
recorded: an answer whose question made any ends with ``+saw:<kind>@x,y,z``
for each distinct one, the kind the class's simple name (``Entity`` for
``getEntities``) and the cell the floor of the low corner of the box asked
over, sorted by kind and then by the numbers as numbers, so the model is
held to asking for entities exactly where the game does. A type test is no
read, so the guard cannot see one: the grid is never a ``ServerLevel``, and
where the game's code asks whether its level is one it answers as it would
for any other level. So every question here was read for such tests (javap,
26.3), and what they reach moves no answer asked:

* a dust's, a repeater's or a comparator's ``neighborChanged`` that finds it
  cannot survive calls ``Block.dropResources`` before it removes the block,
  and so does a rail's (``BaseRailBlock.neighborChanged``, javap 26.4, 46,
  then ``Level.removeBlock`` at 53), which ``rail_update`` asks where the
  model reads its center removed; each overload they call makes and spawns
  the block's drops only on a ``ServerLevel``: drops are entities, which no
  answer records, and the ``remove`` recorded follows either way;
* every read of a container's slots passes
  ``RandomizableContainer.unpackLootTable`` (through ``getItem``), whose
  tests of a server stand behind a loot table no tile carries -- and with
  one, it would ask the grid for its server, which refuses the run;
* ``AbstractFurnaceBlock.createFurnaceTicker`` gives no ticker to a level
  that is no ``ServerLevel``, so a furnace, a smoker or a blast furnace is
  never asked ``ticks``: the model's true for them is held by the premises
  (the three ``getTicker`` s and ``createFurnaceTicker``) and by the game's
  test server, never by the grid;
* a copper bulb's ``neighborChanged`` and ``onPlace`` act only on one, and
  no question asks a bulb for an update: a sweep that asks updates asks
  them of its center, a block of the families or the containers, or of
  those cells of a settle circuit, ``bulb_update`` asks its bulb only its
  shape updates, ``hasNeighborSignal`` and what a comparator reads, and no
  hand case asks one; a detector rail's
  updates read only ``isClientSide``, which the grid answers, and a beehive
  tests for one only in ``useItemOn`` and ``playerWillDestroy``, which no
  question calls;
* the wire's ``ExperimentalRedstoneWireEvaluator`` tests for one, and it
  runs only where ``redstone_experiments`` is enabled, which the grid's
  vanilla feature set is not.

**The questions** are tokens (``fixtures/redstone_cases.py``, ``KINDS``):
each local-power method of ``SignalGetter``, a block state's own signals,
the wire's private ``getConnectionState`` and ``getConnectingSide``, its
evaluator's target and incoming strength, a diode's input, side input, lock
and priority, what feeds a torch or a lamp, ``canSurvive``, a shape update
from each side and a neighbor update; and of the items, a comparator's
output, whether it turns on, the output its block entity stores and its
tick (``calculateOutputSignal``, ``shouldTurnOn``, ``getOutputSignal``,
``refreshOutputState``), a block's analog signal, whether a block entity
ticks on its own, and the container a hopper finds there
(``HopperBlockEntity.getContainerAt``); and of the rails, a powered or an
activator rail's chain, ``PoweredRailBlock.findPoweredRailSignal`` asked
forward (``chain:f``) and back (``chain:b``) at depth 0 by reflection, since
it is protected, and a state's turn (``turn:<op>``), ``BlockState.rotate`` by
each of the three ``Rotation`` s and ``BlockState.mirror`` by each of the two
``Mirror`` s, which read no level. The model answers each through
``fixtures.redstone_cases.answer``, the one dispatcher the tests read the
committed sample through too, a question that can make an entity query
(``redstone_cases.SEEING``) over a view that records where it asks.
The same file answers three questions of the piston that no sweep here
asks, for ``tools/probe_level.py``: ``push`` (``PistonBaseBlock.isPushable``),
``resolve`` (``PistonStructureResolver``: whether it resolves and both of its
lists, in the game's order, whether or not it did) and ``quasi`` (the
piston's private ``getNeighborSignal``).
``RedstoneWireBlock.getBlockSignal``, which lowers the wire's
``shouldSignal`` while it asks, is asked as the game asks it, and the guard
is checked after every question and every throw: a guard left down refuses
the run.

**The sweeps**, generated in Python from ``noise.cell_hash`` keyed on the
case, the draw and the sweep (``SEED``), so every run asks the same cases:

* ``hand`` -- 40 cases a person wrote down with the answers expected
  (``_hand_list``), each beside its twin, held to the game as well as to the
  model;
* ``wire_shape`` -- 19,081 dust neighborhoods: every placement of the side
  pool by what lies over and under it and over the dust, every pattern of
  the four sides' joins against every stored pattern, and 4,096 drawn;
* ``signal`` -- 8,192 balls of radius 3 drawn from the signal pool, every
  local-power question asked at the center;
* ``update`` -- 16,384 cells of the five families, each on a footing drawn
  80% of the time from blocks that hold it, every shape and neighbor update
  and its family's inputs asked;
* ``settle`` -- 512 circuits from a grammar that is feed-forward by
  construction (levers, dust runs, repeaters either way, torch inverters,
  climbs onto stone and glass, lamps tapped beside a line and at the end of
  a spur), so each has one fixed point. The model settles each at rest and
  again with each lever thrown, and the game is asked whether every family
  cell of each configuration is at rest; a twin of each thrown
  configuration, its end lamp flipped, must not be.

And five that ask of the items, each case of them carrying a tile for every
block it holds that holds a block entity -- the game's own level makes one
fresh where none is stored, which the grid would answer none, so no case
asks what only the grid would answer:

* ``hand_items`` -- 76 cases written down with the answers expected
  (``_hand_item_list``): the hopper locking and ticking, the dispenser and
  the dropper firing at their cell or the cell above, what the game loads of
  a container's ``Items`` and what a comparator reads of it, float32 and all,
  the chest's rule -- blocked, double, its right half first -- its pairing
  condition by condition at each facing, and the container a hopper finds;
* ``analog`` -- 4,096 comparators, each any of its states and outputs,
  reading a container with a fill, a chest alone, double or blocked, a state
  read by its state alone, a copper bulb, or past a conductor, its sides
  drawn; asked everything a comparator works out, and the analog signal of
  what it reads;
* ``item_update`` -- 4,096 cells of the four families and the containers
  judged at rest, each in a ball drawn from the signal pool with the
  containers and the analog blocks beside it; every shape and neighbor
  update and each one's inputs asked, a chest's neighbors drawn by how they
  stand to it, a furnace never asked ``ticks``;
* ``containers`` -- 2,048 cells of a container, a composter, a chest half
  beside a partner that pairs or fails on one condition, stone or air;
  asked the container a hopper finds there;
* ``item_settle`` -- 256 circuits from the settle grammar with four stages
  more (a comparator in the line, a comparator tapped beside a run of dust
  reading a chest, a run of dust over a hopper, a dropper at the end),
  settled as the settle sweep's are, their comparators' outputs carried in
  their tiles; every cell of the families and the containers judged at rest
  asked its updates and a comparator its tick, where the game must find
  each at rest -- a comparator in subtract mode with equal inputs may
  schedule one lone tick that changes nothing -- and a twin's flipped lamp
  or dropper not.

And two that ask of the observer and the daylight detector, which read no
signal, classified by a table written out here (:data:`GROUP1_FAMILIES`):

* ``sensor_update`` -- 4,096 cells, an observer (six facings, powered or
  not) or a detector (inverted or not, sixteen powers) at the center of a
  ball of radius 2 drawn from the signal pool, each of its six neighbors
  drawn more often than not from dust, a repeater, a comparator and a lamp
  (a comparator with its tile); asked the center's six shape updates, its
  neighbor update, whether it survives and its own signals, and at each
  neighbor what it takes from the center (``into``, ``best``, ``has``),
  what it gives back (``own``, ``owns``), a dust's joins, sides and target,
  a diode's input and a lamp's feed. An unpowered observer's shape update
  from the side it faces schedules its pulse at the asked cell, which the
  grid writes ``same+tick:2:NORMAL`` and the model's ``Update.watch`` says;
* ``sensor_settle`` -- 256 circuits from the settle grammar, each spine's
  lever a detector stored at power 0, 1 or 15, inverted or not, and an
  unpowered observer tapped beside the line watching a dust of it or its end
  lamp. The model settles each with every detector held as stored, and the
  game must find every cell of the families at rest -- an observer's
  watched shape update scheduling its pulse among it, since only a change of
  the cell it watches sends that update -- and each twin, the rest with a
  spine's end lamp flipped, not.

And two that ask of the trapdoor, classified by a table written out here
(:data:`GROUP2_FAMILIES`, with the phase 1 six in a settle circuit):

* ``trapdoor_update`` -- 4,096 cells, 1,024 balls of radius 2 drawn from
  the signal pool as a sensor update ball is, each with an iron or an oak
  trapdoor at its center at one facing and half in all four of ``open``
  and ``powered``; asked of the center its six shape updates, whether it
  survives, and its neighbor update -- but where the model says that
  update would move both ``open`` and ``powered``, where the game plays a
  sound through ``level.getRandom()``, which the grid refuses as a read.
  So of each ball three cases of four are asked it, the two at rest and
  the one that sets ``powered`` alone, and the run prints how many it did
  not ask (:data:`UNASKED`), refusing, asking nothing, where a pose left
  unasked holds ``open`` and ``powered`` unequal or a ball leaves more
  than one (:func:`unasked_faults`);
* ``trapdoor_settle`` -- 256 circuits of the settle grammar, each spine's
  end lamp a trapdoor, settled as the settle sweep's are, each twin its end
  trapdoor's ``powered`` flipped with ``open`` left as the signal has it,
  so the game answers it by setting ``powered`` alone. In one circuit in
  four (:data:`STOOD_EVERY`) a dust of the first spine's line, dark at rest
  and lit thrown, stands on a top trapdoor in place of its stone: asked at
  rest as any other, and thrown, the model must not settle it -- the run
  refuses unless the dust and every cell it feeds come back unknown naming
  that trapdoor (:class:`Unrefused`) -- and the game is asked one thing,
  whether the dust survives over the trapdoor open, which gate 2 holds
  false (:data:`STOOD`).

And three that ask of the lectern and the waxed copper bulb, classified by
a table written out here (:data:`GROUP5_FAMILIES`, with the phase 1 six and
the comparator in a settle circuit, :data:`LECTERN_FAMILIES`), their tiles
written as SNBT and no Java changed:

* ``lectern_analog`` -- 2,208 lecterns, every facing, ``has_book`` and
  ``powered`` with each book of :data:`ANALOG_BOOKS` (none; written books
  of 1 to 100 pages; writable ones of 15 and of none, as
  ``craft.contents.Book`` writes them; and the books of
  :data:`LECTERN_EDGES`, at the codecs' bounds) open at each of
  :data:`LECTERN_PAGES` (the first, the second, the middle and the last
  page, and one past each end, which the game's load clamps); asked of it
  what a comparator reads from each side, its six shape updates and its
  neighbor update, and its own signals toward every side;
* ``lectern_settle`` -- 256 circuits (:func:`lectern_circuit`), each a
  comparator reading a lectern, directly or through a block, down a line of
  dust and relays into the back of a comparator in compare or subtract
  mode, a second lectern's reading into its side and a lamp it lights, at
  three configurations a circuit: at rest, with the first lectern stored
  ``powered=true`` -- a fault no update makes, which the model names
  unjudged and the game finds the rest about it at rest -- and a twin, the
  lamp flipped, which the game does not find at rest;
* ``bulb_update`` -- 4,096 cells, 1,024 balls of radius 2 drawn as a sensor
  update ball is, every other one quiet beside its bulb
  (:data:`BULB_QUIET`) so that the falling pose is drawn as well as the
  rising, each with a waxed copper bulb at its center in all four
  of ``lit`` and ``powered``; asked of the center its six shape updates,
  ``hasNeighborSignal`` and what a comparator reads from each side, and
  never its neighbor update, which the run counts by the pose the model
  gives it -- rising, falling or resting -- and prints
  (:data:`BULB_UNASKED`), refusing where the model cannot say;
* ``note_update`` -- 4,096 cells, 1,024 balls of radius 2 with a note block
  at the center (:func:`note_update_case`), every other one quiet beside it
  (:data:`NOTE_QUIET`), the cell over it a head, air or a block
  (:data:`NOTE_OVER`) and the cell under it an instrument's block, a head
  or air (:data:`NOTE_BELOW`), in all four of its ``powered`` and its
  ``instrument`` the one those give it or another (:data:`NOTE_POSES`);
  asked of the center its six shape updates and ``hasNeighborSignal``,
  and its neighbor update only where the model reads it at rest: where
  ``powered`` would move, ``NoteBlock.neighborChanged`` writes it through
  ``Level.setBlockAndUpdate``, which the grid does not answer, and a rise
  whose stored instrument is a head's, or under air, sounds the note first
  through ``Level.blockEvent``, which it refuses, so neither is asked; the
  run counts the cases at rest,
  rising and falling by the model's reading, prints the three
  (:data:`NOTE_UNASKED`), and refuses before asking anything where they do
  not sum to the cases or match the draw, or where either ``powered`` pose
  rests in fewer than a quarter of that pose's own cells (:func:`note_faults`);
* ``note_settle`` -- 256 circuits (:func:`note_circuit`), each a floor
  lever, dust, and a repeater powering a note block on an instrument's
  block, a second note block beside it reading it, a repeater behind it
  reading it -- one time in five turned round -- and a lamp, at three
  configurations a circuit: at rest, the lever thrown, and a twin, the
  lamp flipped, never a note block, since a note block away from rest is a
  pose the grid does not answer;
* ``rail_update`` -- 4,096 cells, 2,048 balls of radius 2 with a powered or
  an activator rail at the center (:func:`rail_update_case`) in each of the
  six straight shapes, stored unpowered and powered; under it, and on a
  slope's climbing side, a footing that mostly holds it up; at each cell
  its chain looks at, rails of both blocks powered and not, along its line
  and across it, a plain rail, and sources beyond them; the rest of the
  ball from the signal pool -- blocks of redstone, levers on blocks,
  conductors and air -- or, in a quiet neighborhood, mostly stone, glass
  and air (:data:`RAIL_QUIET`); never a waterlogged rail, whose updates
  schedule the water's tick, which the grid refuses. Asked of the center
  its six shape updates, ``hasNeighborSignal``, its chain forward and back
  (``findPoweredRailSignal`` at depth 0) and whether it survives, and its
  neighbor update only where the model reads it at rest or removed: where
  ``powered`` would move, ``PoweredRailBlock.updateState`` writes it
  through ``Level.setBlockAndUpdate``, which the grid does not answer. The
  run counts the cases at rest, removed, rising and falling by the model's
  reading, prints them (:data:`RAIL_UNASKED`), and refuses before asking
  anything where they do not match the draw, where either stored pose
  rests in fewer than a quarter of its own cases, or where a rail is
  waterlogged (:func:`rail_faults`); and gate 2 holds that reading to the
  game's own answers (:func:`rail_update_faults`): a rail left unasked must
  survive with its stored ``powered`` not what ``has`` and its chain give,
  and one asked and answered ``none`` must have it;
* ``rail_settle`` -- 256 circuits (:func:`rail_circuit`), each a floor
  lever beside the first of a run of 1 to 12 powered or activator rails
  on stone, east, west, south or north, a quarter of those three or more
  long broken inside by a rail of the other block, a plain rail or a rail
  across the line, at three configurations a circuit: at rest, the lever
  thrown, and a twin, the run's last rail's ``powered`` flipped. Each rail
  is asked ``hasNeighborSignal`` and, a powered or activator one, its
  chain either way, from which the game's ``powered`` follows; it must be
  the one stored (:func:`rail_settle_rests`), the ninth rail past the one
  the lever feeds unpowered, never waterlogged;
* ``rail_turn`` -- every state of the four rail blocks, counted off the
  registry, 92, the waterlogged among them, each alone at the center asked
  ``BlockState.rotate`` by the three turns and ``mirror`` by the two
  (:data:`~fixtures.redstone_cases.TURN_OPS`), which read no level: the
  game's turn held to the schematic vocabulary a frame turns a rail by;
* ``tnt_update`` -- 4,096 cells, 2,048 balls of radius 2 drawn as a bulb
  update ball is, every other one quiet beside its TNT (:data:`TNT_QUIET`),
  each with a TNT at its center stable and unstable (:func:`tnt_update_case`);
  asked of the center its six shape updates and ``hasNeighborSignal``, and
  its neighbor update only where the model reads it at rest, no neighbor
  signal reaching it: where one does, ``TntBlock.prime`` acts only on a
  ``ServerLevel``, which the grid is not, so the grid would answer ``none``
  where the game takes the block away. The run counts the cases at rest
  and primed by the model's reading, prints them (:data:`TNT_UNASKED`),
  and refuses before asking anything where they do not match the draw or
  either is fewer than a quarter of the cases (:func:`tnt_faults`); which
  cases go unasked follows from ``has`` alone, which gate 1 holds to the
  game at every case.

Never asked, and held instead by the premises and by the game runs of the
rules built on them: a trapdoor's neighbor update where it moves ``open``,
its toggle by hand and its shape open, the ladder's shape and the climb up
an open trapdoor over a ladder (:data:`TRAPDOOR_PREMISES`); a detector's
``ticks`` (``getTicker`` asks the level for
its dimension type, which the grid refuses as a world read) and an
observer's own ``tick`` (it takes a ``ServerLevel``); a lectern's own
``tick``, ``signalPageChange`` and ``changePowered``, the pulse a page
turn sends; and a copper bulb's ``neighborChanged``, ``onPlace`` and
``checkAndFlip`` (:data:`GROUP5_PREMISES`); a note block's neighbor
update where it writes ``powered``, which happens in the tick of the update
with no tick scheduled, its ``playNote`` and its ``triggerEvent``
(:data:`GROUP8_PREMISES`); a powered or activator rail's neighbor update
where it writes ``powered``, in the tick of the update, and the plain
rail's ``updateState``, its reshaping (:data:`GROUP10_PREMISES`); and a
TNT's priming, its ``onPlace``, ``prime`` and ``wasExploded``, and the
primed entity's ``tick`` and ``explode`` (:data:`GROUP11_PREMISES`).

**Agreement or nothing.** Every answer of every case is compared token for
token (gate 1); the first 30 disagreements are printed with the case's
cells, and nothing is written (exit 1). So are (gate 2) a hand case whose
stated answer the game does not give, a configuration the model settled
that the game does not find at rest (a rail settle configuration's rail
whose stored ``powered`` is not the game's), a rail update case whose pose
the game's own signal and chain answers do not bear out, a twin the game
finds at rest,
and a dust standing on a trapdoor its line opens that the game keeps there;
and (gate 3) an analog answer of a committed case, of a container a
comparator reads by the formula alone, that the formula over the case's
tile as the game loads it does not give -- the arithmetic held to the game
apart from the comparator that reads it. A refusal of the game side -- a
read of the world, a lowered guard, a state the game does not have, a tile
its loader makes nothing of -- or a failed run writes nothing either (exit
2). Only after a full agreement is the committed sample composed: the
lowest-index case of every stratum of each sweep, then cases in index order
up to the sweep's cap, read back through
``fixtures.redstone_cases.read_redstone``, answered again and composed
again byte for byte, and written atomically.

**Every sweep stands as committed** (gate 4). While the game asked is the
one the fixture the run would replace was asked of (``--out``,
``fixtures/redstone.json`` unless told), each of the twenty-three sweeps
(:data:`HELD_SWEEPS`) must come out as that fixture holds it -- its record
(seed, counts, the ``inputs`` and ``answers`` digests, strata) and every
committed case read back -- or nothing is written (exit 1), the sweep and
the first thing that parted named. A sweep the fixture holds no record of
is refused so, but one that ``fixtures.redstone_cases.NEW_SWEEPS`` names,
which is said to be new (``gate 4: the sweep <name> is new: the committed
fixture does not hold it yet``) and held as any other from the first
fixture that records it. They classify their cells by tables
written out here, never by the model's growing ``redstone.FAMILIES`` and
``redstone.CONTAINER_RESTS``: the five phase 1 sweeps by
:data:`PHASE1_FAMILIES`, the six classes the model judged when they were
written, the five that ask of the items by :data:`PHASE2_FAMILIES`, the
fifteen it judged when they were, the two that ask of the sensors by
:data:`GROUP1_FAMILIES`, and the two that ask of the trapdoor by
:data:`GROUP2_FAMILIES`, with the phase 1 six in a settle circuit
(:data:`TRAPDOOR_FAMILIES`), and the three that ask of the lectern and the
bulb by :data:`GROUP5_FAMILIES` and :data:`LECTERN_FAMILIES`, what a
comparator reads drawn by :data:`COMMITTED_ANALOG_RULES`, and the two that
ask of the note block by :data:`GROUP8_FAMILIES` and :data:`NOTE_FAMILIES`,
and the three that ask of the rails by :data:`GROUP10_FAMILIES`, and the
one that asks of the TNT by :data:`GROUP11_FAMILIES`; so a family the
model gains moves none of them. A
fixture there of another game holds nothing (a new game may move any
answer), and neither does no fixture; one that cannot be read, or that is
the game's own and does not read back, refuses the run, since a gate that
passed over it would say the sweeps held when nothing was compared.
``--check`` runs every gate and stops before writing (exit 0).

**Premises.** Each ported method's bytecode, rendered symbolically, is
digested and compared with the committed fixture's, and every change is
printed: informational, never a gate -- the sweep is the gate.

Usage::

    python tools/probe_redstone.py --version 26.3 [--check]

The game asked must be the one the generated tables were written from: the
block facts and the item registry, which sizes every stack the sweeps
draw; run ``probe_block_shapes.py`` and ``generate_item_registry.py`` for a
new game first. It writes ``fixtures/redstone.json`` and nothing else; the
game writes its ``logs/`` into the temporary directory it runs in.
"""

from __future__ import annotations

import argparse
import bisect
import functools
import itertools
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from types import MappingProxyType
from typing import NamedTuple

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.nbt import NBTError, TagCompound, atomic_write  # noqa: E402
from heaton_voxel.snbt import parse_snbt  # noqa: E402
from heaton_voxel.craft import item_registry, redstone  # noqa: E402
from heaton_voxel.craft._plan import PlanView, loads_as, stored_items  # noqa: E402
from heaton_voxel.craft.block_facts import (  # noqa: E402
    DATA_VERSION,
    FACES,
    GAME_VERSION,
    WIRE_SIDES,
    block_entity_of,
    classes_of,
    facts,
    footing,
    instrument_of,
    mechanics,
    works_above_note_block,
)
from heaton_voxel.craft.block_registry import properties_of  # noqa: E402
from heaton_voxel.craft.noise import cell_hash  # noqa: E402
from fixtures import block_analog, block_mechanics, block_shapes, machine_facts  # noqa: E402
from fixtures.redstone_cases import (  # noqa: E402
    FIXTURE_REDSTONE,
    HAND_SWEEPS,
    KINDS,
    NEW_SWEEPS,
    SETTLE_SWEEPS,
    SWEEPS,
    TURNS,
    Case,
    Redstone,
    answers,
    answers_line,
    digest,
    inputs_line,
    read_redstone,
    state_text,
    tile_items,
)
from generate_block_defaults import JRE, game_classpath  # noqa: E402

#: The Java half: one source file beside the test server's driver, run by
#: the launcher's own runtime in source mode, which compiles the file it is
#: given and only the files that file refers to -- and it refers to none.
#: ``tools/probe_level.py`` asks through the same file, over the grid and
#: inside the test server.
PROBE_JAVA = os.path.join(REPO_ROOT, "tools", "gametest", "RedstoneProbe.java")

with open(PROBE_JAVA, encoding="utf-8", newline="") as _handle:
    #: The Java's text, as the file holds it.
    PROBE = _handle.read()


# --------------------------------------------------------------------------
# What a case is, and the dice it is drawn with
# --------------------------------------------------------------------------

#: The seed every draw is keyed on, with the case, the draw and the sweep.
SEED = 0x5EED_1D

#: Each sweep's number in its draws, and the fixture's ``seed``: hand cases
#: are written down, never drawn.
SWEEP_IDS = {"hand": None, "wire_shape": 1, "signal": 2, "update": 3, "settle": 4,
             "hand_items": None, "analog": 5, "item_update": 6, "containers": 7,
             "item_settle": 8, "sensor_update": 9, "sensor_settle": 10,
             "trapdoor_update": 11, "trapdoor_settle": 12, "lectern_analog": 13,
             "lectern_settle": 14, "bulb_update": 15, "note_update": 16,
             "note_settle": 17, "rail_update": 18, "rail_settle": 19, "rail_turn": 20,
             "tnt_update": 21}


def _states_of(*names: str) -> int:
    """How many states the blocks ``names`` have between them, counted off
    the registry's properties, never written down."""
    total = 0
    for name in names:
        count = 1
        for values in (properties_of(name) or {}).values():
            count *= len(values)
        total += count
    return total

#: How many cases each drawn sweep has; for a settle sweep, how many
#: circuits.
COUNTS = {"wire_shape": 19081, "signal": 8192, "update": 16384, "settle": 512,
          "analog": 4096, "item_update": 4096, "containers": 2048, "item_settle": 256,
          "sensor_update": 4096, "sensor_settle": 256,
          "trapdoor_update": 4096, "trapdoor_settle": 256,
          "lectern_analog": 2400, "lectern_settle": 256, "bulb_update": 4096,
          "note_update": 4096, "note_settle": 256,
          "rail_update": 4096, "rail_settle": 256,
          "rail_turn": _states_of("minecraft:rail", "minecraft:powered_rail",
                                  "minecraft:activator_rail", "minecraft:detector_rail"),
          "tnt_update": 4096}

#: How many cases of each sweep the committed sample keeps (for a settle
#: sweep, circuits, with all their configurations): tuned to the suite's
#: budget, and never below the sweep's count of strata, which refuses.
CAPS = {"wire_shape": 256, "signal": 256, "update": 512, "settle": 12,
        "analog": 64, "item_update": 96, "containers": 40, "item_settle": 3,
        "sensor_update": 100, "sensor_settle": 30,
        "trapdoor_update": 96, "trapdoor_settle": 12,
        "lectern_analog": 100, "lectern_settle": 60, "bulb_update": 80,
        "note_update": 80, "note_settle": 24,
        "rail_update": 100, "rail_settle": 24, "rail_turn": 92,
        "tnt_update": 64}

#: How many disagreements a refused run lists, the first of each: more than
#: one a sweep, so that a run in which every sweep moved names every one.
LISTED = 30

#: How many circuits a settle sweep may keep where its cap does not cover
#: every feature: ``item_settle``'s three are raised as far as five, and
#: past that the run refuses. A sweep not named covers within its cap.
COVER_MOST = {"item_settle": 5}


#: The center every case is asked about unless a question names a cell.
O = (0, 0, 0)

#: How many configurations a settle circuit may have: at rest, then each
#: spine's lever thrown, and its twin. A settle case's index is ``5 *
#: circuit + slot``, so a case is found from its index alone, and a circuit
#: of one spine leaves its last two slots empty.
SETTLE_SLOTS = 5

#: The stages a settle spine is built from, with their weights.
STAGES = (("dust", 4), ("repeater", 2), ("reversed", 1), ("inverter", 2),
          ("climb_stone", 1), ("climb_glass", 1))
#: The lengths a run of dust is drawn from.
DUST_LENGTHS = (1, 2, 3, 5, 8, 13, 14, 15, 16, 17)

STONE = "minecraft:stone"
GLASS = "minecraft:glass"
AIR = "minecraft:air"
SOUL_SAND = "minecraft:soul_sand"
REDSTONE_BLOCK = "minecraft:redstone_block"
WIRE = "minecraft:redstone_wire"
LAMP = "minecraft:redstone_lamp[lit=false]"
LAMP_LIT = "minecraft:redstone_lamp[lit=true]"
TORCH = "minecraft:redstone_torch[lit=true]"
TOP_SLAB = "minecraft:smooth_stone_slab[type=top,waterlogged=false]"
BOTTOM_SLAB = "minecraft:smooth_stone_slab[type=bottom,waterlogged=false]"
HOPPER = "minecraft:hopper[enabled=true,facing=down]"
LEVER_OFF = "minecraft:lever[face=floor,facing=east,powered=false]"
LEVER_ON = "minecraft:lever[face=floor,facing=east,powered=true]"

HORIZONTAL = redstone.HORIZONTAL
SIDES = redstone.SIDES
STEP = redstone.STEP
OPPOSITE = redstone.OPPOSITE


def _trapdoor(half: str) -> str:
    return (f"minecraft:oak_trapdoor[facing=north,half={half},open=false,"
            f"powered=false,waterlogged=false]")


def _repeater(facing: str, *, delay=1, locked=False, powered=False) -> str:
    return (f"minecraft:repeater[delay={delay},facing={facing},"
            f"locked={str(locked).lower()},powered={str(powered).lower()}]")


def _wall_lever(facing: str, powered: bool) -> str:
    return f"minecraft:lever[face=wall,facing={facing},powered={str(powered).lower()}]"


def _wall_torch(facing: str, lit: bool) -> str:
    return f"minecraft:redstone_wall_torch[facing={facing},lit={str(lit).lower()}]"


class Generated(NamedTuple):
    """A case as the probe makes it: its sweep and index, the cell its
    questions are asked at by default, its cells (``{(x, y, z):
    BlockState}``, every one as the game loads it, air left out, in ``(y,
    z, x)`` order) and its questions. A case of a hand sweep carries its
    ``name`` and ``expect``; a case of a settle sweep its ``circuit``,
    ``kind``, ``driver``, ``written`` (the rest case's alone), the end load
    a twin flipped (``lamp``: a lamp, or a dropper) and every load's reading
    (``loads``). A case holding a block entity carries its ``tiles``
    (``{(x, y, z): TagCompound}``, each at a cell it lists), which the Java
    makes the cell's block entity from before each question; None where it
    holds none, as no case of the five phase 1 sweeps does, while every case
    of the five that ask of items carries one for every block of it that
    holds a block entity, since the game's own level makes one fresh where
    none is stored and the grid would answer none: no case asks what only
    the grid would answer."""

    sweep: str
    index: int
    center: tuple
    cells: dict
    asks: tuple
    name: str | None = None
    expect: dict | None = None
    circuit: int | None = None
    kind: str | None = None
    driver: tuple | None = None
    written: dict | None = None
    lamp: tuple | None = None
    loads: dict | None = None
    tiles: dict | None = None


class Dice:
    """Every draw of one case, in the order it is made: draw ``n`` is
    ``noise.cell_hash(index, n, sweep, SEED)``, so a case is the same in
    every run and no case's draws move another's."""

    __slots__ = ("sweep", "index", "slot")

    def __init__(self, sweep: int, index: int):
        self.sweep = sweep
        self.index = index
        self.slot = 0

    def roll(self) -> int:
        value = cell_hash(self.index, self.slot, self.sweep, SEED)
        self.slot += 1
        return value

    def below(self, n: int) -> int:
        return self.roll() % n

    def pick(self, items):
        return items[self.below(len(items))]

    def weighted(self, weights) -> int:
        """The index of a weighted choice: ``bisect_right`` of the roll, mod
        the total, in the cumulative weights."""
        cumulative = list(itertools.accumulate(weights))
        return bisect.bisect_right(cumulative, self.roll() % cumulative[-1])


def _state(text) -> BlockState:
    """A state as the game loads it, every property spelled out."""
    return loads_as(text)


_EVERY: dict = {}


def every_state(name: str) -> tuple:
    """Every state of a block, its properties in name order and each
    property's values in the registry's order."""
    found = _EVERY.get(name)
    if found is None:
        takes = properties_of(name)
        if takes is None:
            raise SystemExit(f"the game has no block {name}")
        keys = sorted(takes)
        found = _EVERY[name] = tuple(
            _state(BlockState(name, dict(zip(keys, combo))))
            for combo in itertools.product(*(takes[key] for key in keys)))
    return found


def _dust(power: int, *, north="side", south="side", west="side", east="side"):
    return _state(f"{WIRE}[east={east},north={north},power={power},south={south},"
                  f"west={west}]")


def _dot(power: int):
    return _dust(power, north="none", south="none", west="none", east="none")


def _line_ew(power: int):
    return _dust(power, north="none", south="none")


def _ordered(cells) -> list:
    return sorted(cells, key=lambda c: (c[1], c[2], c[0]))


def _laid(cells: dict) -> dict:
    """``cells`` as the game loads them, air left out (a cell not listed is
    air), in ``(y, z, x)`` order."""
    out = {}
    for cell in _ordered(cells):
        state = _state(cells[cell])
        if state_text(state) != AIR:
            out[cell] = state
    return out


# --------------------------------------------------------------------------
# The pools
# --------------------------------------------------------------------------


class Pools(NamedTuple):
    """What cases are drawn from. ``side``: ``(state, side)`` placements
    beside a dust -- the first state of each distinct join signature, on the
    side it was found for, then sixteen named blocks on each side.
    ``signal``: weighted categories ``(name, weight, members)``. ``footing``:
    for each way a family stands (``dust``, ``rigid``, ``center``,
    ``full``), every state of the other two pools that holds one so.

    The sweeps that ask of items draw from three more. ``items``: ``(id,
    size, sizes)`` for each item a container's fill holds, ``size`` the
    stack size its default components give it
    (``item_registry.max_stack_size``) and ``sizes`` the ``max_stack_size``
    components a stack of it may carry besides. ``containers``: every
    container a comparator reads by the container formula or the chest's
    rule, each block over every ``facing`` it takes, its other properties
    as the game sets them by default. ``analogs``: the first state of each
    distinct number a comparator reads of a block by its state alone
    (``analog_of``), block by block in the fixture's order, then the waxed
    copper bulb unlit and lit. A fixture written before these pools were
    drawn holds none of them, and reads back with each empty."""

    side: tuple
    signal: tuple
    footing: dict
    items: tuple = ()
    containers: tuple = ()
    analogs: tuple = ()


#: The signal pool's categories and weights, a member
#: ``<id>[*]`` standing for every state of the block; the emitters follow,
#: the first state of each distinct ``(weak, strong, conductor)`` record of
#: a source whose signals read no world. Air weighs 70 at radius 3, where a
#: ball is mostly air.
SIGNAL_POOL = (
    ("air", 30, (AIR,)),
    ("stone", 8, (STONE,)),
    ("glass", 4, (GLASS,)),
    ("soul sand", 1, (SOUL_SAND,)),
    ("lamp", 3, ("minecraft:redstone_lamp[*]",)),
    ("redstone block", 3, (REDSTONE_BLOCK,)),
    ("target", 2, ("minecraft:target[*]",)),
    ("hopper", 2, ("minecraft:hopper[*]",)),
    ("top slab", 2, (TOP_SLAB,)),
    ("bottom slab", 1, (BOTTOM_SLAB,)),
    ("trapdoors", 2, ("minecraft:oak_trapdoor[*]",)),
    ("dust", 15, (f"{WIRE}[*]",)),
    ("repeater", 8, ("minecraft:repeater[*]",)),
    ("redstone torch", 4, ("minecraft:redstone_torch[*]",)),
    ("wall torch", 4, ("minecraft:redstone_wall_torch[*]",)),
    ("lever", 6, ("minecraft:lever[*]",)),
)
EMITTER_WEIGHT = 5
FAR_AIR = 70

#: The items a container's fill draws from: two that stack to 64, four to
#: 16 and two to 1, every size read from the item registry, never written
#: here.
ITEMS = ("minecraft:iron_ingot", "minecraft:stone", "minecraft:ender_pearl",
         "minecraft:snowball", "minecraft:bucket", "minecraft:egg",
         "minecraft:iron_sword", "minecraft:totem_of_undying")
#: The ``max_stack_size`` components a stack may carry: sizes where float32
#: and exact arithmetic part, and the largest the game takes.
ITEM_SIZES = (3, 5, 7, 10, 12, 99)

#: The containers a comparator reads by the container formula or the
#: chest's rule: a block of every class ``redstone.ANALOG_RULES`` names
#: ``container`` or ``chest``, and a second block of the chest's and the
#: shulker box's.
CONTAINER_BLOCKS = ("minecraft:hopper", "minecraft:dropper", "minecraft:dispenser",
                    "minecraft:barrel", "minecraft:chest", "minecraft:trapped_chest",
                    "minecraft:waxed_copper_chest", "minecraft:shulker_box",
                    "minecraft:red_shulker_box", "minecraft:furnace", "minecraft:smoker",
                    "minecraft:blast_furnace", "minecraft:brewing_stand")

#: The bulb the analogs pool closes with, unlit and lit: a comparator reads
#: the light at its own cell (``CopperBulbBlock.getAnalogOutputSignal``).
BULB = "minecraft:waxed_copper_bulb"


def _members(members) -> tuple:
    """A category's members as states, ``<id>[*]`` expanded."""
    out = []
    for member in members:
        if member.endswith("[*]"):
            out.extend(every_state(member[:-3]))
        else:
            out.append(_state(member))
    return tuple(out)


def side_signature(state, side: str) -> tuple:
    """What dust on the far side of ``side`` reads of ``state``: whether
    dust stands on it or climbs it (``Mechanics.dust``), whether its face
    toward the dust is sturdy, whether dust joins it there, and whether it
    conducts."""
    state = _state(state)
    m = mechanics(state.name, state.properties)
    f = facts(state.name, state.properties)
    return (m.dust, f.holds(OPPOSITE[side]), m.connects[WIRE_SIDES.index(side)],
            f.conductor)


def named_beside(side: str) -> tuple:
    """The sixteen named blocks the side pool places on ``side`` of a dust:
    air, stone, glass, dust, a block of redstone, an observer facing the
    side (dust joins its back) and one facing up, a repeater along the
    side's axis (dust joins it) and one across it, a top and a bottom slab,
    a hopper, a bottom and a top trapdoor, an unlit lamp and soul sand."""
    return tuple(_state(text) for text in (
        AIR, STONE, GLASS, _dust(0), REDSTONE_BLOCK,
        f"minecraft:observer[facing={side},powered=false]",
        "minecraft:observer[facing=up,powered=false]",
        _repeater(side), _repeater(redstone.CLOCKWISE[side]),
        TOP_SLAB, BOTTOM_SLAB, HOPPER, _trapdoor("bottom"), _trapdoor("top"),
        LAMP, SOUL_SAND))


_POOLS: list = []


def make_pools() -> Pools:
    """The pools, worked out over every state the fixture holds, in its own
    order (kept once made). The facts are read from the fixture's own
    expansions (``block_shapes``, ``block_mechanics``), which the generated
    tables are written from and the suite expands once, rather than asked
    of ``block_facts`` state by state, which is the same answer ten times
    slower; :func:`side_signature` asks the generated tables, and the tests
    hold the two to each other over the pool."""
    if _POOLS:
        return _POOLS[0]
    world = machine_facts().world_signal
    faces = {side: FACES.index(OPPOSITE[side]) for side in HORIZONTAL}
    joins = {side: WIRE_SIDES.index(side) for side in HORIZONTAL}
    signatures: dict = {}
    emitters: dict = {}
    for (name, props, shape), (named, _props, m) in zip(block_shapes(),
                                                        block_mechanics()):
        if name != named:
            raise SystemExit(f"the fixture's states and mechanics part at {name}")
        if name in world:
            continue
        state = None
        for side in HORIZONTAL:
            signature = (m.dust, bool(shape.sturdy >> faces[side] & 1),
                         m.connects[joins[side]], shape.conductor)
            if signature not in signatures:
                state = state or _state(BlockState(name, props))
                signatures[signature] = (state, side)
        if m.source:
            key = (m.weak, m.strong, shape.conductor)
            if key not in emitters:
                emitters[key] = _state(BlockState(name, props))
    side = list(signatures.values())
    for each in HORIZONTAL:
        side.extend((state, each) for state in named_beside(each))
    signal = [(name, weight, _members(members)) for name, weight, members in SIGNAL_POOL]
    signal.append(("emitters", EMITTER_WEIGHT, tuple(emitters.values())))
    items = tuple((item, item_registry.max_stack_size(item), ITEM_SIZES) for item in ITEMS)
    containers = tuple(state for block in CONTAINER_BLOCKS for state in _facings(block))
    pools = Pools(tuple(side), tuple(signal), _footings(side, signal), items, containers,
                  _analog_states())
    _POOLS.append(pools)
    return pools


def _facings(block: str) -> tuple:
    """``block`` over every ``facing`` it takes, in the registry's order,
    its other properties as the game sets them by default; the default
    alone for a block with no facing."""
    default = _state(block)
    takes = properties_of(block) or {}
    if "facing" not in takes:
        return (default,)
    return tuple(default.with_properties(facing=value) for value in takes["facing"])


def _analog_states() -> tuple:
    """The analogs pool: for each block a comparator reads by its state
    alone, the first state, in the fixture's order, of each distinct number
    it reads (``fixtures.block_analog``, the game's own answers that
    ``block_facts.analog_of`` is written from); then the waxed copper bulb
    unlit and lit, which a comparator reads by the light at its cell."""
    found, seen = [], set()
    for name, properties, value in block_analog():
        if value is None or value == -1 or (name, value) in seen:
            continue
        seen.add((name, value))
        found.append(_state(BlockState(name, properties)))
    bulb = _state(BULB)
    return (*found, bulb.with_properties(lit="false"), bulb.with_properties(lit="true"))


def signature_count(pools: Pools) -> int:
    """How many of the side pool's placements are signature
    representatives, the rest being the sixteen named on each side."""
    return len(pools.side) - 16 * len(HORIZONTAL)


def _footings(side, signal) -> dict:
    """For each way a family stands, every state of the side and signal
    pools that holds it so, in text order: ``dust`` a top dust stands on (a
    sturdy top, or a hopper), ``rigid`` a rigid top, ``center`` a top sturdy
    at its middle, ``full`` a block every face of which is sturdy all over,
    which holds a wall torch or a lever whichever way it hangs."""
    seen = {}
    for state, _side in side:
        seen.setdefault(state_text(state), state)
    for _name, _weight, members in signal:
        for state in members:
            seen.setdefault(state_text(state), state)
    found: dict = {"dust": [], "rigid": [], "center": [], "full": []}
    for text in sorted(seen):
        state = seen[text]
        m = mechanics(state.name, state.properties)
        f = facts(state.name, state.properties)
        if m.dust & 1:
            found["dust"].append(state)
        if m.rigid:
            found["rigid"].append(state)
        if f.holds("up", center=True):
            found["center"].append(state)
        if all(f.holds(face) for face in SIDES):
            found["full"].append(state)
    return {kind: tuple(states) for kind, states in found.items()}


#: The item pools, in the order the fixture keeps them after the phase 1
#: three; a fixture written before them holds none.
ITEM_POOLS = ("items", "containers", "analogs")


def pools_json(pools: Pools) -> dict:
    """The pools as the fixture keeps them: each category of the signal
    pool as :data:`SIGNAL_POOL` writes it, the emitters state by state;
    then, where they are drawn, each item as ``[id, size, sizes]`` and the
    containers and the analogs state by state."""
    written = {name: list(members) for name, _weight, members in SIGNAL_POOL}
    found = {
        "side": [[state_text(state), side] for state, side in pools.side],
        "signal": [[name, weight, written.get(name)
                    or [state_text(state) for state in members]]
                   for name, weight, members in pools.signal],
        "footing": {kind: [state_text(state) for state in states]
                    for kind, states in pools.footing.items()},
    }
    if pools.items:
        found["items"] = [[item, size, list(sizes)] for item, size, sizes in pools.items]
    if pools.containers:
        found["containers"] = [state_text(state) for state in pools.containers]
    if pools.analogs:
        found["analogs"] = [state_text(state) for state in pools.analogs]
    return found


def pools_from_json(document: dict) -> Pools:
    """The pools a fixture keeps, read back as :func:`make_pools` makes
    them; an item pool it does not keep is empty."""
    side = tuple((_state(text), each) for text, each in document["side"])
    signal = tuple((name, weight, _members(members))
                   for name, weight, members in document["signal"])
    footing = {kind: tuple(_state(text) for text in states)
               for kind, states in document["footing"].items()}
    items = tuple((item, size, tuple(sizes))
                  for item, size, sizes in document.get("items", ()))
    containers = tuple(_state(text) for text in document.get("containers", ()))
    analogs = tuple(_state(text) for text in document.get("analogs", ()))
    return Pools(side, signal, footing, items, containers, analogs)


def _signal_draw(dice: Dice, pools: Pools, *, far: bool) -> BlockState:
    """One cell drawn from the signal pool: a category by weight (air
    weighing 70 at radius 3), then one of its members."""
    weights = [FAR_AIR if far and name == "air" else weight
               for name, weight, _members_ in pools.signal]
    category = pools.signal[dice.weighted(weights)][2]
    return category[dice.below(len(category))]


# --------------------------------------------------------------------------
# The drawn sweeps
# --------------------------------------------------------------------------

#: Every offset within taxicab 3 of the center (63), in (y, z, x) order.
BALL = tuple(sorted(((dx, dy, dz) for dx in range(-3, 4) for dy in range(-3, 4)
                     for dz in range(-3, 4) if abs(dx) + abs(dy) + abs(dz) <= 3),
                    key=lambda c: (c[1], c[2], c[0])))

WIRE_SHAPE_ASKS = ("conn", *(f"side:{side}" for side in HORIZONTAL),
                   *(f"shape:{side}" for side in SIDES))

SIGNAL_ASKS = (*(f"w:{side}" for side in SIDES), *(f"s:{side}" for side in SIDES),
               *(f"ci:{side}:{flag}" for side in HORIZONTAL for flag in ("t", "f")),
               *(f"own:{side}" for side in SIDES), *(f"owns:{side}" for side in SIDES),
               "into", "best", "has", "block")

_UPDATE_SHARED = (*(f"shape:{side}" for side in SIDES), "neighbor", "survives")
UPDATE_ASKS = {
    "dust": (*_UPDATE_SHARED, "target", "incoming", "block", "conn"),
    "repeater": (*_UPDATE_SHARED, "locked", "input", "alt", "prio"),
    "torch": (*_UPDATE_SHARED, "fed"),
    "wall torch": (*_UPDATE_SHARED, "fed"),
    "lamp": (*_UPDATE_SHARED, "fed"),
    "lever": _UPDATE_SHARED,
}

#: The update sweep's centers: a family, its block and its weight.
UPDATE_CENTERS = (("dust", WIRE, 30), ("repeater", "minecraft:repeater", 25),
                  ("torch", "minecraft:redstone_torch", 8),
                  ("wall torch", "minecraft:redstone_wall_torch", 8),
                  ("lamp", "minecraft:redstone_lamp", 15),
                  ("lever", "minecraft:lever", 14))

#: Wire shape, part A: what lies over a side placement, under it and over
#: the dust, and the dust as stored.
_OVER_SIDE = ("air", "cross3", "stone")
_UNDER_SIDE = ("air", "cross5", "stone")
_OVER_DUST = ("air", "stone", "glass")
_STORED = ("dot0", "cross0", "line7", "climb2")
_JOINED = ("none", "side", "up")
#: Wire shape's part C, drawn whole: every case past parts A and B.
PART_C = 4096


def _named(word: str) -> BlockState:
    return {"air": _state(AIR), "stone": _state(STONE), "glass": _state(GLASS),
            "dot0": _dot(0), "cross0": _dust(0), "cross3": _dust(3),
            "cross5": _dust(5), "line7": _dust(7, west="none", east="none"),
            "climb2": _dust(2, north="up", east="side", south="none", west="none"),
            }[word]


def _parts(pools: Pools) -> tuple:
    """How many cases wire shape's parts A and B hold."""
    return (len(pools.side) * 3 * 3 * 3 * len(_STORED), 81 * 81 + 81 * len(_STORED))


def _pattern(number: int) -> tuple:
    """Four base-3 digits, for north, south, west and east."""
    digits = []
    for _side in HORIZONTAL:
        digits.append(number % 3)
        number //= 3
    return tuple(digits)


def _beside(cells: dict, side: str, outcome: int, dice: Dice) -> None:
    """Make ``side`` of the dust join it ``none`` (air beside), ``side``
    (dust beside) or ``up`` (stone beside, dust on it)."""
    dx, _dy, dz = STEP[side]
    if outcome == 1:
        cells[(dx, 0, dz)] = _dust(dice.below(16))
    elif outcome == 2:
        cells[(dx, 0, dz)] = _state(STONE)
        cells[(dx, 1, dz)] = _dust(dice.below(16))


def wire_shape_case(index: int, pools: Pools) -> Generated:
    """A dust and what its shape rule reads, stone under it. Part A: each
    side placement by what lies over and under it and over the dust, and
    four stored dusts. Part B: every pattern of the four sides' joins
    against every stored pattern, air over the dust, the power drawn; then
    every join pattern against the four stored dusts under stone. Part C:
    every neighbor the rule reads drawn from the pools, the dust any of its
    states, what it stands on drawn 80% of the time from what holds it."""
    dice = Dice(SWEEP_IDS["wire_shape"], index)
    part_a, part_b = _parts(pools)
    cells = {(0, -1, 0): _state(STONE)}
    if index < part_a:
        rest, stored = divmod(index, len(_STORED))
        rest, over_dust = divmod(rest, 3)
        rest, under = divmod(rest, 3)
        placement, over = divmod(rest, 3)
        state, side = pools.side[placement]
        dx, _dy, dz = STEP[side]
        cells[(dx, 0, dz)] = state
        cells[(dx, 1, dz)] = _named(_OVER_SIDE[over])
        cells[(dx, -1, dz)] = _named(_UNDER_SIDE[under])
        cells[(0, 1, 0)] = _named(_OVER_DUST[over_dust])
        cells[O] = _named(_STORED[stored])
    elif index < part_a + part_b:
        n = index - part_a
        if n < 81 * 81:
            joins, stored = divmod(n, 81)
            sides = {side: _JOINED[digit]
                     for side, digit in zip(HORIZONTAL, _pattern(stored))}
            center = _dust(dice.below(16), **sides)
            above = "air"
        else:
            joins, which = divmod(n - 81 * 81, len(_STORED))
            center = _named(_STORED[which])
            above = "stone"
        for side, outcome in zip(HORIZONTAL, _pattern(joins)):
            _beside(cells, side, outcome, dice)
        cells[(0, 1, 0)] = _named(above)
        cells[O] = center
    else:
        cells[O] = dice.pick(every_state(WIRE))
        placed = [state for state, _side in pools.side]
        for side in HORIZONTAL:
            dx, _dy, dz = STEP[side]
            if dice.below(2):
                cells[(dx, 0, dz)] = dice.pick(placed)
            else:
                cells[(dx, 0, dz)] = _signal_draw(dice, pools, far=False)
            cells[(dx, 1, dz)] = _signal_draw(dice, pools, far=False)
            cells[(dx, -1, dz)] = _signal_draw(dice, pools, far=False)
        cells[(0, 1, 0)] = _signal_draw(dice, pools, far=False)
        if dice.below(100) < 80:
            cells[(0, -1, 0)] = dice.pick(pools.footing["dust"])
        else:
            cells[(0, -1, 0)] = _signal_draw(dice, pools, far=False)
    return Generated("wire_shape", index, O, _laid(cells), WIRE_SHAPE_ASKS)


def signal_case(index: int, pools: Pools) -> Generated:
    """A ball of radius 3 drawn from the signal pool, cell by cell in ``(y,
    z, x)`` order, every local-power question asked at its center."""
    dice = Dice(SWEEP_IDS["signal"], index)
    cells = {offset: _signal_draw(dice, pools, far=sum(map(abs, offset)) == 3)
             for offset in BALL}
    return Generated("signal", index, O, _laid(cells), SIGNAL_ASKS)


def update_case(index: int, pools: Pools) -> Generated:
    """A cell of the five families: the family by weight and any of its
    states, then what it stands on, drawn 80% of the time from the blocks
    that hold it so, then the rest of the ball from the signal pool."""
    dice = Dice(SWEEP_IDS["update"], index)
    family, block, _weight = UPDATE_CENTERS[dice.weighted(
        [weight for _family, _block, weight in UPDATE_CENTERS])]
    center = dice.pick(every_state(block))
    cells = {O: center}
    foot = None
    rule = footing(center.name, center.properties)
    if rule:
        side, kind = rule[0]
        foot = STEP[side]
        if dice.below(100) < 80:
            cells[foot] = dice.pick(pools.footing[kind])
        else:
            cells[foot] = _signal_draw(dice, pools, far=False)
    for offset in BALL:
        if offset not in cells:
            cells[offset] = _signal_draw(dice, pools, far=sum(map(abs, offset)) == 3)
    return Generated("update", index, O, _laid(cells), UPDATE_ASKS[family])


# --------------------------------------------------------------------------
# The hand cases
# --------------------------------------------------------------------------


def _floor(cells: dict, xs, zs=(0,)) -> dict:
    """``cells`` with stone at ``y = -1`` under every ``(x, z)`` given,
    where nothing is listed there already."""
    out = dict(cells)
    for x in xs:
        for z in zs:
            out.setdefault((x, -1, z), STONE)
    return out


def _hand_list() -> list:
    """``(name, cells, asks, expect)`` for each hand case, a named case
    then its twins: 40 in all."""
    S, G = STONE, GLASS
    out = []

    def add(name, cells, asks, expect):
        out.append((name, cells, tuple(asks), dict(expect)))

    own = ("own:west", "own:up", "own:down")
    add("dot_gives_nothing_sideways",
        {(0, -1, 0): S, O: _dot(15), (1, 0, 0): G}, own,
        {"own:west": "0", "own:up": "15", "own:down": "0"})
    add("cross_gives_sideways",
        {(0, -1, 0): S, O: _dust(15), (1, 0, 0): G}, own, {"own:west": "15"})

    under = {(0, -1, 0): S, O: S, (0, 1, 0): _dust(15), (1, -1, 0): S, (1, 0, 0): LAMP}
    add("dust_powers_the_block_under_it", under, ("has@1,0,0",), {"has@1,0,0": "1"})
    add("dust_on_glass_powers_nothing_beside_it", {**under, O: G}, ("has@1,0,0",),
        {"has@1,0,0": "0"})

    ahead = _floor({(-3, 0, 0): LEVER_ON, (-2, 0, 0): _line_ew(15),
                    (-1, 0, 0): _line_ew(14), O: S, (1, 0, 0): LAMP}, range(-3, 2))
    add("dust_powers_the_block_it_points_into", ahead, ("has@1,0,0",),
        {"has@1,0,0": "1"})
    add("dust_that_turns_aside_powers_nothing_ahead",
        _floor({**ahead, (-1, 0, 1): _dust(14), (-1, 0, -1): _dust(14)}, (-1,), (-1, 1)),
        ("has@1,0,0",), {"has@1,0,0": "0"})

    climb = {(0, -1, 0): S, O: _dust(15), (1, 0, 0): G, (1, 1, 0): _dust(0)}
    add("dust_climbs_onto_glass", climb, ("incoming@1,1,0",), {"incoming@1,1,0": "14"})
    down = {(0, -1, 0): S, O: _dust(0), (1, 0, 0): G, (1, 1, 0): _dust(15)}
    add("dust_does_not_come_down_off_glass", down, ("incoming@0,0,0",),
        {"incoming@0,0,0": "0"})
    add("dust_comes_down_off_stone", {**down, (1, 0, 0): S}, ("incoming@0,0,0",),
        {"incoming@0,0,0": "14"})
    add("a_conductor_over_the_dust_cuts_the_climb",
        {**down, (1, 0, 0): S, (0, 1, 0): S}, ("incoming@0,0,0",),
        {"incoming@0,0,0": "0"})

    hides = _floor({(-1, 0, 0): _dust(15), O: S, (1, 0, 0): _dust(0)}, range(-1, 2))
    three = ("block@1,0,0", "best@1,0,0", "target@1,0,0")
    add("a_conductor_hides_dust_from_dust", hides, three,
        {"block@1,0,0": "0", "best@1,0,0": "15", "target@1,0,0": "0"})
    add("a_repeater_passes_what_dust_cannot",
        {**hides, O: _repeater("west", powered=True)}, three,
        {"block@1,0,0": "15", "target@1,0,0": "15"})

    dark = _floor({O: S, (0, 1, 0): TORCH, (1, 0, 0): _wall_lever("east", True)},
                  range(0, 2))
    add("a_torch_on_a_strongly_powered_block_goes_dark", dark,
        ("fed@0,1,0", "neighbor@0,1,0"),
        {"fed@0,1,0": "1", "neighbor@0,1,0": "tick:2:NORMAL"})
    add("a_torch_on_glass_stays_lit", {**dark, O: G}, ("fed@0,1,0", "neighbor@0,1,0"),
        {"fed@0,1,0": "0", "neighbor@0,1,0": "none"})

    fed = _floor({(-2, 0, 0): LEVER_ON, (-1, 0, 0): _line_ew(15),
                  O: _repeater("west")}, range(-2, 2))
    add("a_repeater_takes_its_input_at_its_facing", fed, ("input", "neighbor"),
        {"input": "15", "neighbor": "tick:2:HIGH"})
    add("a_repeater_facing_away_takes_nothing", {**fed, O: _repeater("east")},
        ("input", "neighbor"), {"input": "0", "neighbor": "none"})

    lock = _floor({O: _repeater("north"), (1, 0, 0): _repeater("east", powered=True)},
                  range(0, 2))
    add("a_powered_diode_beside_locks_a_repeater", lock, ("locked", "shape:east"),
        {"locked": "1",
         "shape:east": str(_state(_repeater("north", locked=True)))})
    add("powered_dust_beside_does_not_lock", {**lock, (1, 0, 0): _dust(15)},
        ("locked", "shape:east"), {"locked": "0", "shape:east": "same"})

    held = _floor({O: _repeater("north", locked=True, powered=True),
                   (1, 0, 0): _repeater("east", powered=True)}, range(0, 2), (-1, 0))
    add("a_locked_repeater_holds_either_way", held, ("neighbor",),
        {"neighbor": "none"})
    add("a_locked_repeater_holds_unpowered",
        {**held, O: _repeater("north", locked=True), (0, 0, -1): LEVER_ON},
        ("neighbor",), {"neighbor": "none"})

    lamp = _floor({O: LAMP, (1, 0, 0): LEVER_ON}, range(0, 2))
    add("a_lamp_lights_at_once", lamp, ("neighbor",),
        {"neighbor": f"set:{_state(LAMP_LIT)}"})
    add("a_lamp_goes_dark_after_4", {**lamp, O: LAMP_LIT, (1, 0, 0): LEVER_OFF},
        ("neighbor",), {"neighbor": "tick:4:NORMAL"})

    add("block_power_15_needs_no_dust",
        _floor({O: _dust(3), (1, 0, 0): REDSTONE_BLOCK, (-1, 0, 0): _dust(15)},
               range(-1, 2)),
        ("target", "block"), {"target": "15", "block": "15"})

    hangs = _floor({O: S, (1, 0, 0): _wall_lever("east", True), (-1, 0, 0): LAMP},
                   range(-1, 2), (0, 1))
    add("a_lever_strongly_powers_what_it_hangs_on", hangs, ("has@-1,0,0",),
        {"has@-1,0,0": "1"})
    add("a_lever_beside_a_block_powers_it_weakly",
        {**hangs, (1, 0, 0): _wall_lever("north", True), (1, 0, 1): S},
        ("has@-1,0,0",), {"has@-1,0,0": "0"})

    trapdoor = {(0, -1, 0): S, O: _dust(0), (1, 0, 0): _trapdoor("bottom"),
                (1, 1, 0): _dust(0)}
    add("dust_climbs_a_trapdoor_side_on", trapdoor, ("side:east",),
        {"side:east": "side"})
    add("dust_climbs_glass_up", {**trapdoor, (1, 0, 0): G}, ("side:east",),
        {"side:east": "up"})
    add("a_conductor_over_the_dust_stops_the_trapdoor_climb",
        {**trapdoor, (0, 1, 0): S}, ("side:east",), {"side:east": "none"})

    stands = ("survives", "shape:down", "neighbor")
    add("dust_stands_on_a_hopper", {(0, -1, 0): HOPPER, O: _dust(0)}, stands,
        {"survives": "1"})
    add("dust_falls_off_a_bottom_slab", {(0, -1, 0): BOTTOM_SLAB, O: _dust(0)}, stands,
        {"survives": "0", "shape:down": "air", "neighbor": "remove"})

    loop = _floor({O: S, (1, 0, 0): _wall_torch("east", True)}, range(0, 3), range(0, 3))
    path = ((2, 0, 0), (2, 0, 1), (2, 0, 2), (1, 0, 2), (0, 0, 2), (0, 0, 1))
    for power, cell in zip(range(15, 9, -1), path):
        loop[cell] = _dust(power)
    add("a_torch_whose_dust_returns_to_its_block_never_rests", loop,
        ("neighbor@1,0,0",), {"neighbor@1,0,0": "tick:2:NORMAL"})
    unlit = {**loop, (1, 0, 0): _wall_torch("east", False)}
    for cell in path:
        unlit[cell] = _dust(0)
    add("the_torch_loop_unlit_has_no_rest", unlit, ("neighbor@1,0,0",),
        {"neighbor@1,0,0": "tick:2:NORMAL"})

    lever = {(1, 0, 0): _wall_lever("east", False)}
    add("a_lever_without_its_wall_breaks", lever, ("shape:west@1,0,0",),
        {"shape:west@1,0,0": "air"})
    add("a_lever_on_its_wall_stays", {**lever, O: S}, ("shape:west@1,0,0",),
        {"shape:west@1,0,0": "same"})

    add("a_repeater_stands_on_glass", {(0, -1, 0): G, O: _repeater("north")},
        ("survives",), {"survives": "1"})
    add("a_repeater_falls_off_a_bottom_slab",
        {(0, -1, 0): BOTTOM_SLAB, O: _repeater("north")}, ("survives",),
        {"survives": "0"})

    add("a_torch_does_not_stand_on_a_hopper", {(0, -1, 0): HOPPER, O: TORCH},
        ("survives", "shape:down"), {"survives": "0", "shape:down": "air"})
    add("a_torch_stands_on_a_top_slab", {(0, -1, 0): TOP_SLAB, O: TORCH},
        ("survives", "shape:down"), {"survives": "1"})

    every = (*(f"shape:{side}" for side in SIDES), "neighbor")
    alone = {(0, -1, 0): S, O: _dot(0)}
    add("a_dot_with_nothing_round_it_rests", alone, every,
        {**{f"shape:{side}": "same" for side in SIDES}, "neighbor": "none"})
    line = str(_dust(0, north="none", south="none"))
    add("a_dot_beside_a_lever_becomes_a_line",
        {**alone, (1, 0, 0): LEVER_ON, (1, -1, 0): S}, every,
        {"shape:up": line, "shape:east": line, "neighbor": f"set:{_dot(15)}"})
    return out


def hand_cases() -> tuple:
    """The 40 hand cases, as :class:`Generated` cases of the ``hand``
    sweep, in their written order."""
    return tuple(Generated("hand", index, O, _laid(cells), asks, name=name,
                           expect=expect)
                 for index, (name, cells, asks, expect) in enumerate(_hand_list()))


# --------------------------------------------------------------------------
# The settle circuits
# --------------------------------------------------------------------------


class Spine(NamedTuple):
    """One spine of a settle circuit: its lever, its end lamp, its lamps
    (taps, spurs' ends and the end lamp), its cells as written, and the
    stage kinds it holds."""

    lever: tuple
    end: tuple
    lamps: tuple
    cells: dict
    kinds: frozenset


class Circuit(NamedTuple):
    """A settle circuit as written: its number, its spines, and its cells
    with the floor under them."""

    number: int
    spines: tuple
    cells: dict


def _spine(dice: Dice, z: int, away: int, *, first: str | None = None) -> Spine:
    """A spine at ``z``: a floor lever at ``x = 0``, two to six stages each
    in its own run of ``x``, then a lamp, on a stone floor running from ``x =
    -1`` to one past the lamp under the spine and under every tap and spur,
    which turn ``away`` from the other spine. A tap or a spur leaves two
    columns between it and the next, so no two of them meet. ``first``, a
    stage kind, is the first stage whatever its draw says: the draw is still
    made, so every draw after it is the one it would be, and a spine drawn
    without it is the one every committed settle sweep holds."""
    cells = {(0, 0, z): LEVER_OFF}
    kinds = set()
    lamps = []
    beside = []          # (x, length) of every tap and spur: z + away * 1..length
    x = 1
    for stage in range(2 + dice.below(5)):
        kind = STAGES[dice.weighted([weight for _kind, weight in STAGES])][0]
        if stage == 0 and first is not None:
            kind = first
        kinds.add(kind)
        if kind == "dust":
            length = dice.pick(DUST_LENGTHS)
            for step in range(length):
                cells[(x + step, 0, z)] = _dust(0)
            modifier = dice.below(4)
            at = x + dice.below(length)
            if modifier < 2 and all(abs(at - other) >= 2 for other, _n in beside):
                if modifier == 0:
                    kinds.add("tap")
                    cells[(at, 0, z + away)] = LAMP
                    lamps.append((at, 0, z + away))
                    beside.append((at, 1))
                else:
                    kinds.add("branch")
                    spur = 1 + dice.below(3)
                    for step in range(1, spur + 1):
                        cells[(at, 0, z + away * step)] = _dust(0)
                    cells[(at, 0, z + away * (spur + 1))] = LAMP
                    lamps.append((at, 0, z + away * (spur + 1)))
                    beside.append((at, spur + 1))
            x += length
        elif kind == "repeater":
            cells[(x, 0, z)] = _repeater("west", delay=1 + dice.below(4))
            x += 1
        elif kind == "reversed":
            cells[(x, 0, z)] = _repeater("east")
            x += 1
        elif kind == "inverter":
            cells[(x, 0, z)] = STONE
            cells[(x + 1, 0, z)] = _wall_torch("east", True)
            x += 2
        else:
            block = STONE if kind == "climb_stone" else GLASS
            cells[(x, 0, z)] = _dust(0)
            cells[(x + 1, 0, z)] = block
            cells[(x + 1, 1, z)] = _dust(0)
            cells[(x + 2, 0, z)] = _dust(0)
            x += 3
    cells[(x, 0, z)] = LAMP
    lamps.append((x, 0, z))
    for floor_x in range(-1, x + 2):
        cells[(floor_x, -1, z)] = STONE
    for at, length in beside:
        for step in range(1, length + 1):
            cells[(at, -1, z + away * step)] = STONE
    return Spine((0, 0, z), (x, 0, z), tuple(sorted(lamps)), cells, frozenset(kinds))


def circuit(number: int) -> Circuit:
    """Settle circuit ``number``: spine A at ``z = 0``, and one time in
    three spine B at ``z = 6``, the two six apart with every tap and spur
    turned from the other, so five empty rows lie between them."""
    dice = Dice(SWEEP_IDS["settle"], number)
    spines = [_spine(dice, 0, -1)]
    if dice.below(3) == 0:
        spines.append(_spine(dice, 6, 1))
    cells = {}
    for spine in spines:
        cells.update(spine.cells)
    return Circuit(number, tuple(spines), _laid(cells))


#: The six classes of the five phase 1 families and their words, written
#: out here rather than read from the model's ``redstone.FAMILIES``: what
#: the phase 1 sweeps classify their cells by -- the ``signal`` sweep's
#: center (:func:`_center_class`), the ``update`` sweep's stratum and the
#: ``settle`` sweep's questions (:func:`settle_asks`) -- frozen as they were
#: when those sweeps were committed. The model judges more families as it
#: grows, and a class it gains would otherwise move phase 1 strata and asks
#: (a hopper at a ``signal`` center is ``inert`` here, and would be a family
#: of its own), which gate 4 refuses while the game is unchanged.
PHASE1_FAMILIES = MappingProxyType({
    "RedstoneWireBlock": "dust",
    "RepeaterBlock": "repeater",
    "RedstoneTorchBlock": "torch",
    "RedstoneWallTorchBlock": "wall torch",
    "RedstoneLampBlock": "lamp",
    "LeverBlock": "lever",
})


def _family_word(state, families=PHASE1_FAMILIES) -> str | None:
    """The family of ``state``'s block in ``families`` (the phase 1
    families unless another table is given), by its own class, or None."""
    chain = classes_of(state.name)
    return families.get(chain[0]) if chain else None


def _family_cells(cells: dict) -> list:
    """The cells of the five phase 1 families, in ``(y, z, x)`` order."""
    return [cell for cell in _ordered(cells) if _family_word(cells[cell])]


def settle_asks(cells: dict) -> tuple:
    """Every cell of the five phase 1 families (:data:`PHASE1_FAMILIES`):
    its shape update from each side and its neighbor update, cell by cell in
    ``(y, z, x)`` order."""
    asks = []
    for x, y, z in _family_cells(cells):
        at = f"@{x},{y},{z}"
        asks.extend(f"shape:{side}{at}" for side in SIDES)
        asks.append(f"neighbor{at}")
    return tuple(asks)


def _readings(cells: dict, lamps) -> dict:
    return {lamp: ("lit" if cells[lamp].properties["lit"] == "true" else "dark")
            for lamp in lamps}


class Unsettled(Exception):
    """The model could not settle a circuit the grammar makes feed-forward."""


def _settled(view, cells, forced=None) -> dict:
    found = redstone.settle(view, list(cells), forced=forced)
    unknown = {cell: value for cell, value in found.states.items()
               if isinstance(value, redstone.Unknown)}
    if unknown:
        cell = min(unknown)
        raise Unsettled(f"{cell}: {unknown[cell].reason}")
    return {**cells, **found.states}


def settle_cases(number: int) -> tuple:
    """Every configuration of settle circuit ``number``, as cases: at rest
    (the model's settle of the circuit as written), and for each spine its
    lever thrown and settled again from rest, and that with the spine's end
    lamp flipped, which the game must not find at rest."""
    made = circuit(number)
    lamps = tuple(lamp for spine in made.spines for lamp in spine.lamps)
    rest = _settled(PlanView.of(made.cells), made.cells)
    out = [Generated("settle", SETTLE_SLOTS * number, O, _laid(rest),
                     settle_asks(rest), circuit=number, kind="rest",
                     written=made.cells, loads=_readings(rest, lamps))]
    view = PlanView.of(rest)
    for slot, spine in enumerate(made.spines):
        lever = rest[spine.lever]
        thrown = redstone.worked(lever)
        active = _settled(view, rest, forced={spine.lever: thrown})
        out.append(Generated("settle", SETTLE_SLOTS * number + 1 + 2 * slot, O,
                             _laid(active), settle_asks(active), circuit=number,
                             kind="worked", driver=spine.lever,
                             loads=_readings(active, lamps)))
        end = active[spine.end]
        flipped = end.with_properties(lit="false" if end.properties["lit"] == "true"
                                      else "true")
        twin = {**active, spine.end: flipped}
        out.append(Generated("settle", SETTLE_SLOTS * number + 2 + 2 * slot, O,
                             _laid(twin), settle_asks(twin), circuit=number,
                             kind="twin", driver=spine.lever, lamp=spine.end,
                             loads=_readings(twin, lamps)))
    return tuple(out)


# --------------------------------------------------------------------------
# Block entities: the tiles a case of the item sweeps carries
# --------------------------------------------------------------------------

COMPARATOR = "minecraft:comparator"
CHEST = "minecraft:chest"
DROPPER_UP = "minecraft:dropper[facing=up,triggered=false]"

#: A fill's draw for each slot: empty, or a stack from the items pool.
FILL = (55, 45)

#: The blocks of the chest's rule a case draws, by id.
CHESTS = ("minecraft:chest", "minecraft:trapped_chest", "minecraft:waxed_copper_chest")

#: Each copper bulb block, which a comparator reads by its light.
BULBS = ("minecraft:copper_bulb", "minecraft:exposed_copper_bulb",
         "minecraft:weathered_copper_bulb", "minecraft:oxidized_copper_bulb",
         "minecraft:waxed_copper_bulb", "minecraft:waxed_exposed_copper_bulb",
         "minecraft:waxed_weathered_copper_bulb", "minecraft:waxed_oxidized_copper_bulb")


def _at(cell, side: str) -> tuple:
    dx, dy, dz = STEP[side]
    return (cell[0] + dx, cell[1] + dy, cell[2] + dz)


def _where(cell) -> str:
    return f"@{cell[0]},{cell[1]},{cell[2]}"


def _stack_text(slot, item: str, count: int, size=None) -> str:
    """One entry of a container's ``Items`` as SNBT: at ``slot`` (None
    leaves ``Slot`` out), with a ``max_stack_size`` component where
    ``size`` is a number, that component removed where it is ``0``."""
    parts = [] if slot is None else [f"Slot:{slot}b"]
    if size == 0:
        parts.append('components:{"!minecraft:max_stack_size":{}}')
    elif size is not None:
        parts.append(f'components:{{"minecraft:max_stack_size":{size}}}')
    parts += [f"count:{count}", f'id:"{item}"']
    return "{" + ",".join(parts) + "}"


def _tile(kind: str, entries=(), **numbers) -> TagCompound:
    """A block entity as a chunk stores it: of type ``kind``, holding the
    ``Items`` entries given (each :func:`_stack_text`), and an int for each
    of ``numbers``."""
    parts = [f'id:"{kind}"']
    if entries:
        parts.append("Items:[" + ",".join(entries) + "]")
    parts += [f"{key}:{value}" for key, value in numbers.items()]
    return parse_snbt("{" + ",".join(parts) + "}")


def _filled(kind: str, item: str, count: int, *, size=None) -> TagCompound:
    """A container of type ``kind`` holding ``count`` of one item, filled
    slot by slot, each slot up to its stack size (``size``, or the item's
    own)."""
    full = size if size is not None else item_registry.max_stack_size(item)
    entries, slot = [], 0
    while count > 0:
        entries.append(_stack_text(slot, item, min(full, count), size))
        count -= full
        slot += 1
    return _tile(kind, entries)


def _type_of(name: str):
    """The block entity type ``name`` holds, or None."""
    holds = block_entity_of(name)
    return None if holds is None else holds[0]


#: The block entity types whose ``Items`` the game loads, among the
#: containers the item sweeps draw: what a fill is written for.
_LOADS_ITEMS = frozenset(_type_of(block) for block in CONTAINER_BLOCKS)


def _fill(dice: Dice, pools: Pools, slots: int, *, skip=()) -> list:
    """A container's ``Items``, slot by slot: each slot empty by
    :data:`FILL`'s weight, else a stack of an item from the items pool,
    one draw in four carrying a stack-size component, and one in twenty
    holding more than its size, up to 99. ``skip`` are slots left empty."""
    entries = []
    for slot in range(slots):
        if dice.weighted(FILL) == 0 or slot in skip:
            continue
        item, size, sizes = dice.pick(pools.items)
        component = None
        if dice.below(4) == 0:
            component = size = dice.pick(sizes)
        if size < 99 and dice.below(20) == 0:
            count = size + 1 + dice.below(99 - size)
        else:
            count = 1 + dice.below(size)
        entries.append(_stack_text(slot, item, count, component))
    return entries


def _comparator_tile(dice: Dice) -> TagCompound:
    """A comparator's block entity: its ``OutputSignal`` from 0 to 15, or
    left out (one draw in seventeen), which the game reads as 0."""
    output = dice.below(17)
    if output == 16:
        return _tile(_type_of(COMPARATOR))
    return _tile(_type_of(COMPARATOR), OutputSignal=output)


def _tiles_for(dice: Dice, pools: Pools, cells: dict, given: dict, *,
               fill: bool = True) -> dict:
    """A tile for every cell of ``cells`` whose block holds a block entity,
    in ``(y, z, x)`` order: the one ``given`` where there is one; else a
    comparator's drawn output, a container's fill (where ``fill``), or the
    bare type, which the game's loader fills with its defaults."""
    tiles = {}
    for cell in _ordered(cells):
        if cell in given:
            tiles[cell] = given[cell]
            continue
        state = _state(cells[cell])
        holds = block_entity_of(state.name)
        if holds is None or state_text(state) == AIR:
            continue
        kind, slots = holds
        if state.name == COMPARATOR:
            tiles[cell] = _comparator_tile(dice)
        elif fill and kind in _LOADS_ITEMS and slots and slots > 0:
            tiles[cell] = _tile(kind, _fill(dice, pools, slots))
        else:
            tiles[cell] = _tile(kind)
    return tiles


def _floored(cells: dict) -> dict:
    """``cells`` with stone at ``y = -1`` under every block at ``y = 0``,
    where nothing is listed there already."""
    out = dict(cells)
    for (x, y, z), state in cells.items():
        if y == 0 and state_text(_state(state)) != AIR:
            out.setdefault((x, -1, z), STONE)
    return out


def _connected(facing: str, kind: str) -> str:
    """The side a chest half's other half stands on
    (``ChestBlock.getConnectedDirection``, javap, 26.3, 0-35): clockwise of
    its facing for a left half, counterclockwise otherwise."""
    clockwise = redstone.CLOCKWISE[facing]
    return clockwise if kind == "left" else OPPOSITE[clockwise]


def _chest(name: str = CHEST, facing: str = "north", kind: str = "single") -> str:
    return f"{name}[facing={facing},type={kind},waterlogged=false]"


def _comparator(facing: str = "north", mode: str = "compare", powered: bool = False) -> str:
    return (f"{COMPARATOR}[facing={facing},mode={mode},"
            f"powered={str(powered).lower()}]")


# --------------------------------------------------------------------------
# The hand cases of the items
# --------------------------------------------------------------------------

#: A hand case's comparator faces north from ``O``: the cell behind it, the
#: cell past that, and the cell east of it, one of its sides.
P1, P2, EAST = (0, 0, -1), (0, 0, -2), (1, 0, 0)

#: The items the hand cases name.
IRON, STONE_ITEM, PEARL = "minecraft:iron_ingot", "minecraft:stone", "minecraft:ender_pearl"


def _hand_item_list() -> list:
    """``(name, cells, asks, expect, tiles)`` for each hand case of the
    items, a named case then its twin (or its variants): the comparator,
    the hopper, the dispenser and the dropper, what the game loads of a
    container's ``Items`` and what a comparator reads of it, the chest's
    rule and its pairing, and the container a hopper finds."""
    out = []
    hopper = "minecraft:hopper[enabled=true,facing=down]"
    furnace = "minecraft:furnace[facing=north,lit=false]"
    comparator = _tile(_type_of(COMPARATOR), OutputSignal=0)

    def add(name, cells, asks, expect, tiles=None, *, twin=None):
        out.append((name if twin is None else f"{name}_{twin}", _floored(cells),
                    tuple(asks), dict(expect), dict(tiles or {})))

    def hopper_of(*entries):
        return _tile("minecraft:hopper", entries)

    # The hopper locks and unlocks by power alone, and ticks on its own.
    name = "a_hopper_locks_where_something_powers_it"
    locks = {O: hopper, EAST: LEVER_ON}
    tiles = {O: _tile("minecraft:hopper")}
    add(name, locks, ("has", "neighbor"),
        {"has": "1", "neighbor": "set:minecraft:hopper[enabled=false,facing=down]"}, tiles)
    add(name, {**locks, EAST: LEVER_OFF}, ("has", "neighbor"),
        {"has": "0", "neighbor": "none"}, tiles, twin="twin")
    name = "a_locked_hopper_unlocks_when_nothing_powers_it"
    locked = {O: "minecraft:hopper[enabled=false,facing=down]"}
    add(name, locked, ("neighbor",),
        {"neighbor": "set:minecraft:hopper[enabled=true,facing=down]"}, tiles)
    add(name, {**locked, EAST: REDSTONE_BLOCK}, ("neighbor",), {"neighbor": "none"}, tiles,
        twin="twin")
    name = "a_hopper_ticks_on_its_own"
    add(name, {O: hopper}, ("ticks",), {"ticks": "1"}, tiles)
    add(name, {O: _comparator()}, ("ticks",), {"ticks": "0"}, {O: comparator}, twin="twin")

    # The dispenser and the dropper fire on the rising edge, at their own
    # cell or the cell above, and reset when nothing powers them.
    dropper = {O: _tile("minecraft:dropper")}
    name = "a_dropper_fires_on_the_rising_edge"
    fires = {O: DROPPER_UP, EAST: LEVER_ON}
    add(name, fires, ("neighbor",),
        {"neighbor": "tick:4:NORMAL+set:minecraft:dropper[facing=up,triggered=true]"},
        dropper)
    add(name, {**fires, O: "minecraft:dropper[facing=up,triggered=true]"}, ("neighbor",),
        {"neighbor": "none"}, dropper, twin="twin")
    name = "a_dispenser_answers_power_at_the_cell_above"
    above = {O: "minecraft:dispenser[facing=north,triggered=false]", (2, 1, 0): STONE,
             (1, 1, 0): _wall_lever("west", True)}
    dispenser = {O: _tile("minecraft:dispenser")}
    add(name, above, ("has", "has@0,1,0", "neighbor"),
        {"has": "0", "has@0,1,0": "1",
         "neighbor": "tick:4:NORMAL+set:minecraft:dispenser[facing=north,triggered=true]"},
        dispenser)
    add(name, {O: above[O], (2, 2, 0): STONE, (1, 2, 0): _wall_lever("west", True)},
        ("has", "has@0,1,0", "neighbor"), {"has@0,1,0": "0", "neighbor": "none"},
        dispenser, twin="twin")
    name = "a_dropper_resets_when_nothing_powers_it"
    resets = {O: "minecraft:dropper[facing=up,triggered=true]"}
    add(name, resets, ("neighbor",),
        {"neighbor": "set:minecraft:dropper[facing=up,triggered=false]"}, dropper)
    add(name, {**resets, EAST: LEVER_ON}, ("neighbor",), {"neighbor": "none"}, dropper,
        twin="twin")

    # What a comparator reads of the block behind it, and past a conductor.
    singles = [_stack_text(slot, STONE_ITEM, 1) for slot in range(1, 5)]
    name = "a_comparator_reads_a_hopper_by_the_formula"
    reads = {O: _comparator(), P1: hopper}
    add(name, reads, ("input", "cout", "con"), {"input": "2", "cout": "2", "con": "1"},
        {O: comparator, P1: hopper_of(_stack_text(0, IRON, 41), *singles)})
    add(name, reads, ("input", "cout", "con"), {"input": "3"},
        {O: comparator, P1: hopper_of(_stack_text(0, IRON, 42), *singles)}, twin="twin")
    name = "a_comparator_reads_a_chest_through_a_block"
    through = {O: _comparator(), P1: STONE, P2: _chest()}
    stacked = {O: comparator, P2: _filled("minecraft:chest", STONE_ITEM, 64)}
    add(name, through, ("input",), {"input": "1+saw:Cat@0,1,-2+saw:ItemFrame@0,0,-2"},
        stacked)
    add(name, {**through, P1: GLASS}, ("input",), {"input": "0"}, stacked, twin="twin")
    iron46 = hopper_of(_stack_text(0, IRON, 46))
    name = "a_comparator_subtracts_its_side"
    subtracts = {O: _comparator(mode="subtract"), P1: hopper, EAST: _dust(2)}
    add(name, subtracts, ("alt", "cout", "con"), {"alt": "2", "cout": "1", "con": "1"},
        {O: comparator, P1: iron46})
    add(name, {**subtracts, O: _comparator()}, ("alt", "cout", "con"), {"cout": "3"},
        {O: comparator, P1: iron46}, twin="twin")
    name = "a_side_above_the_rear_turns_it_off"
    turned = {O: _comparator(), P1: hopper, EAST: REDSTONE_BLOCK}
    add(name, turned, ("cout", "con"), {"cout": "0", "con": "0"},
        {O: comparator, P1: iron46})
    add(name, {**turned, EAST: _dust(3)}, ("cout", "con"), {"cout": "3", "con": "1"},
        {O: comparator, P1: iron46}, twin="twin")

    # The chest's rule: blocked, double, its right half first.
    full = _filled("minecraft:chest", STONE_ITEM, 27 * 64)
    name = "a_blocked_chest_reads_nothing"
    blocked = {O: _comparator(), P1: _chest(), (0, 1, -1): STONE}
    add(name, blocked, ("analog:south@0,0,-1", "input"),
        {"analog:south@0,0,-1": "0", "input": "0"}, {O: comparator, P1: full})
    add(name, {**blocked, (0, 1, -1): GLASS}, ("analog:south@0,0,-1", "input"),
        {"analog:south@0,0,-1": "15+saw:Cat@0,1,-1"}, {O: comparator, P1: full},
        twin="twin")
    right, left = _chest(facing="east", kind="right"), _chest(facing="east", kind="left")
    halves = {O: _comparator(), P1: right, P2: left}
    both = "+saw:Cat@0,1,-2+saw:Cat@0,1,-1"
    name = "a_double_chest_reads_both_halves"
    add(name, halves, ("input",), {"input": "8" + both},
        {O: comparator, P1: full, P2: _tile("minecraft:chest")})
    add(name, {O: _comparator(), P1: right}, ("input",), {"input": "15+saw:Cat@0,1,-1"},
        {O: comparator, P1: full}, twin="twin")
    first = _tile("minecraft:chest", [_stack_text(0, STONE_ITEM, 4, 5),
                                      _stack_text(1, STONE_ITEM, 6, 7),
                                      _stack_text(2, STONE_ITEM, 4, 5)])
    second = _tile("minecraft:chest", [_stack_text(0, STONE_ITEM, 3, 5),
                                       _stack_text(1, STONE_ITEM, 4, 5)])
    name = "a_double_chest_sums_its_right_half_first"
    add(name, halves, ("input",), {"input": "1" + both},
        {O: comparator, P1: first, P2: second})
    add(name, halves, ("input",), {"input": "2" + both},
        {O: comparator, P1: second, P2: first}, twin="twin")

    # The comparator's tick and its block entity.
    name = "a_stale_comparator_ticks_to_its_reading"
    stale = {O: _comparator(), P1: hopper}
    iron320 = _filled("minecraft:hopper", IRON, 320)
    add(name, stale, ("neighbor", "tick"),
        {"neighbor": "tick:2:NORMAL",
         "tick": "set:minecraft:comparator[facing=north,mode=compare,powered=true]+out:15"},
        {O: comparator, P1: iron320})
    add(name, {**stale, O: _comparator(powered=True)}, ("neighbor", "tick"),
        {"neighbor": "none", "tick": "same"},
        {O: _tile(_type_of(COMPARATOR), OutputSignal=15), P1: iron320}, twin="twin")
    name = "a_subtract_comparator_keeps_a_powered_nobody_reads"
    kept = {O: _comparator(mode="subtract", powered=True), P1: hopper, EAST: _dust(3)}
    add(name, kept, ("neighbor", "tick"), {"neighbor": "tick:2:NORMAL", "tick": "same"},
        {O: comparator, P1: iron46})
    add(name, {**kept, O: _comparator(powered=True)}, ("neighbor", "tick"),
        {"tick": "out:3"}, {O: comparator, P1: iron46}, twin="twin")
    name = "a_comparator_gives_what_its_block_entity_stores"
    nine = {O: _tile(_type_of(COMPARATOR), OutputSignal=9)}
    add(name, {O: _comparator(powered=True)}, ("own:north",), {"own:north": "9"}, nine)
    add(name, {O: _comparator()}, ("own:north",), {"own:north": "0"}, nine, twin="twin")

    # What the game loads of a container's Items.
    def reading(name, entries, expect, twin_entries, twin_expect, block=hopper,
                kind="minecraft:hopper"):
        cells = {O: _comparator(), P1: block}
        add(name, cells, ("input",), {"input": expect},
            {O: comparator, P1: _tile(kind, entries)})
        add(name, cells, ("input",), {"input": twin_expect},
            {O: comparator, P1: _tile(kind, twin_entries)}, twin="twin")

    stacks = [_stack_text(slot, IRON, 64) for slot in range(4)]
    reading("the_game_loads_a_lenient_count", [*stacks, _stack_text(4, IRON, 120)], "12",
            [*stacks, _stack_text(4, IRON, 64)], "15")
    reading("a_later_entry_at_one_slot_replaces_the_first",
            [_stack_text(None, IRON, 64), _stack_text(0, STONE_ITEM, 1)], "1",
            [_stack_text(None, IRON, 64), _stack_text(1, STONE_ITEM, 1)], "3")
    reading("an_unknown_item_and_a_slot_past_the_container_are_dropped",
            [_stack_text(0, "minecraft:no_such_item", 64), _stack_text(9, IRON, 64)], "0",
            [_stack_text(0, STONE_ITEM, 64), _stack_text(9, IRON, 64)], "3")
    reading("a_stack_over_its_size_counts_whole", [_stack_text(0, PEARL, 64)], "12",
            [_stack_text(0, PEARL, 16)], "3")
    reading("the_stack_size_component_rounds_as_float32",
            [_stack_text(0, STONE_ITEM, 4, 7), _stack_text(1, STONE_ITEM, 6, 12)], "3",
            [_stack_text(0, STONE_ITEM, 4, 7), _stack_text(1, STONE_ITEM, 7, 12)], "4")
    reading("a_removed_stack_size_is_one", [_stack_text(0, STONE_ITEM, 5, 0)], "15",
            [_stack_text(0, STONE_ITEM, 5)], "1")
    name = "a_copper_bulb_reads_its_light"
    lit = {O: _comparator(), P1: f"{BULB}[lit=true,powered=false]"}
    add(name, lit, ("input",), {"input": "15"}, {O: comparator})
    add(name, {**lit, P1: f"{BULB}[lit=false,powered=false]"}, ("input",), {"input": "0"},
        {O: comparator}, twin="twin")
    reading("a_furnace_reads_by_the_formula", [_stack_text(0, IRON, 64)], "5",
            [_stack_text(0, IRON, 32)], "3", block=furnace, kind="minecraft:furnace")

    # The container a hopper finds where it pushes.
    name = "a_hopper_pushes_into_the_container_it_faces"
    pushes = {O: "minecraft:hopper[enabled=true,facing=east]"}
    into = {O: _tile("minecraft:hopper"), EAST: _tile("minecraft:chest")}
    add(name, {**pushes, EAST: _chest()}, ("cont@1,0,0",), {"cont@1,0,0": "block:1,0,0"},
        into)
    add(name, {**pushes, EAST: "minecraft:composter[level=3]"}, ("cont@1,0,0",),
        {"cont@1,0,0": "worldly:InputContainer"}, {O: into[O]}, twin="composter")
    add(name, pushes, ("cont@1,0,0",), {"cont@1,0,0": "none+saw:Entity@1,0,0"},
        {O: into[O]}, twin="air")
    add(name, {**pushes, EAST: right, (1, 0, -1): left}, ("cont@1,0,0",),
        {"cont@1,0,0": "double:1,0,0;1,0,-1"},
        {**into, (1, 0, -1): _tile("minecraft:chest")}, twin="double_chest")

    # The float32 product: the sum over the slots times 14 is rounded to a
    # float before it is floored, which the sums above do not decide.
    reading("the_product_rounds_to_a_float_before_it_is_floored",
            [_stack_text(slot, STONE_ITEM, 14, 14) for slot in range(3)]
            + [_stack_text(3, STONE_ITEM, 3, 14)], "10",
            [_stack_text(slot, STONE_ITEM, 14, 14) for slot in range(3)]
            + [_stack_text(3, STONE_ITEM, 2, 14)], "9")
    reading("a_furnace_reads_past_15_where_its_stack_overfills",
            [_stack_text(0, STONE_ITEM, 27, 7)], "19",
            [_stack_text(0, STONE_ITEM, 26, 7)], "18", block=furnace,
            kind="minecraft:furnace")

    # A single chest pairs with a half beside it only where every condition
    # holds: the same block, a half, its facing, and its other half's side
    # pointing back. Each near miss breaks one condition alone.
    for facing in HORIZONTAL:
        side = redstone.CLOCKWISE[facing]
        beside = STEP[side]
        cells = {O: _chest(facing=facing)}
        chests = {O: _tile("minecraft:chest"), beside: _tile("minecraft:chest")}
        asks = (f"shape:{side}", "neighbor")
        add(f"a_single_chest_pairs_with_a_half_pointing_at_it_facing_{facing}",
            {**cells, beside: _chest(facing=facing, kind="right")}, asks,
            {f"shape:{side}": str(_state(_chest(facing=facing, kind="left"))),
             "neighbor": "none"}, chests)
        misses = (("trapped_half", _chest("minecraft:trapped_chest", facing, "right"),
                   {**chests, beside: _tile("minecraft:trapped_chest")}),
                  ("single_chest", _chest(facing=facing), chests),
                  ("half_facing_otherwise", _chest(facing=OPPOSITE[facing], kind="left"),
                   chests),
                  ("half_pointing_away", _chest(facing=facing, kind="left"), chests))
        for miss, neighbor, tiles in misses:
            add(f"a_single_chest_facing_{facing}_keeps_beside_a_{miss}",
                {**cells, beside: neighbor}, asks,
                {f"shape:{side}": "same", "neighbor": "none"}, tiles)
    return out


_HAND_ITEMS: list = []


def hand_item_cases() -> tuple:
    """The hand cases of the items, as :class:`Generated` cases of the
    ``hand_items`` sweep, in their written order, each block of a case that
    holds a block entity given its tile (made once a process)."""
    if _HAND_ITEMS:
        return _HAND_ITEMS[0]
    out = []
    for index, (name, cells, asks, expect, tiles) in enumerate(_hand_item_list()):
        laid = _laid(cells)
        made = {cell: tiles[cell] for cell in _ordered(tiles)}
        for cell in _ordered(laid):
            kind = _type_of(laid[cell].name)
            if kind is not None and cell not in made:
                made[cell] = _tile(kind)
        out.append(Generated("hand_items", index, O, laid, asks, name=name, expect=expect,
                             tiles={cell: made[cell] for cell in _ordered(made)}))
    _HAND_ITEMS.append(tuple(out))
    return _HAND_ITEMS[0]


# --------------------------------------------------------------------------
# The analog sweep: a comparator and what it reads
# --------------------------------------------------------------------------

#: What stands behind an analog sweep's comparator, by weight: a container
#: with a fill, a state a comparator reads by its state alone, a copper
#: bulb, a conductor with the cell past it drawn as this one is, or another
#: block a diode's input reads.
REARS = (("container", 45), ("analog", 15), ("bulb", 8), ("conductor", 20), ("other", 12))
#: The other blocks, alike: dust of any state, glass, air, a powered
#: repeater facing into the comparator, a lever.
OTHER_REARS = ("dust", "glass", "air", "repeater", "lever")
#: The conductors a rear is drawn from.
CONDUCTORS = (STONE, SOUL_SAND, LAMP)
#: What stands at each side of the comparator.
ANALOG_SIDES = (("dust", 3), ("diode", 3), ("redstone block", 2), ("air", 3))
#: How often, in a hundred, a chest behind the comparator is double, and
#: what stands over a chest: stone (blocking it), glass, or nothing.
DOUBLE_CHEST = 40
OVER_CHEST = (("stone", 15), ("glass", 15), ("air", 70))


def _chest_family(name: str) -> bool:
    return "ChestBlock" in classes_of(name)


def _diode_facing_in(dice: Dice, side: str):
    """A repeater or a comparator, any of its states, whose output points
    back across ``side`` into the cell beside it: its ``facing``, the side
    it takes its input from, is ``side``."""
    block = dice.pick(("minecraft:repeater", COMPARATOR))
    return dice.pick([state for state in every_state(block)
                      if state.properties["facing"] == side])


def _draw_rear(dice: Dice, pools: Pools, cells: dict, given: dict, cell, facing: str, *,
               deep: bool) -> None:
    """Draw what stands at ``cell``, behind a comparator facing ``facing``
    or past the conductor behind it (``deep`` False): by :data:`REARS`. A
    container is filled; a chest is double with its partner
    :data:`DOUBLE_CHEST` in a hundred, its partner never on the
    comparator's side, and stone or glass stands over each half by
    :data:`OVER_CHEST`. A conductor behind the comparator has the cell past
    it drawn the same way, and three times in ten a powered wall lever on it
    or a lit torch beside it."""
    kind = REARS[dice.weighted([weight for _kind, weight in REARS])][0]
    if kind == "container":
        state = dice.pick(pools.containers)
        halves = [cell]
        if _chest_family(state.name) and dice.below(100) < DOUBLE_CHEST:
            own = dice.pick(("left", "right"))
            if _connected(state.properties["facing"], own) == OPPOSITE[facing]:
                own = {"left": "right", "right": "left"}[own]
            state = state.with_properties(type=own)
            partner = _at(cell, _connected(state.properties["facing"], own))
            other = {"left": "right", "right": "left"}[own]
            cells[partner] = state.with_properties(type=other)
            halves.append(partner)
        cells[cell] = state
        for half in halves:
            kind_ = _type_of(cells[half].name)
            given[half] = _tile(kind_, _fill(dice, pools, block_entity_of(cells[half].name)[1]))
            if _chest_family(state.name):
                over = OVER_CHEST[dice.weighted([w for _o, w in OVER_CHEST])][0]
                if over != "air":
                    cells[_at(half, "up")] = STONE if over == "stone" else GLASS
    elif kind == "analog":
        cells[cell] = dice.pick(pools.analogs)
    elif kind == "bulb":
        cells[cell] = dice.pick(every_state(dice.pick(BULBS)))
    elif kind == "conductor":
        cells[cell] = dice.pick(CONDUCTORS)
        if deep:
            _draw_rear(dice, pools, cells, given, _at(cell, facing), facing, deep=False)
            if dice.below(10) < 3:
                side = dice.pick((redstone.CLOCKWISE[facing],
                                  OPPOSITE[redstone.CLOCKWISE[facing]]))
                if dice.below(2):
                    cells[_at(cell, side)] = _wall_lever(side, True)
                else:
                    cells[_at(cell, side)] = TORCH
    else:
        other = dice.pick(OTHER_REARS)
        if other == "dust":
            cells[cell] = dice.pick(every_state(WIRE))
        elif other == "glass":
            cells[cell] = GLASS
        elif other == "repeater":
            cells[cell] = _repeater(facing, delay=1 + dice.below(4), powered=True)
        elif other == "lever":
            cells[cell] = dice.pick(every_state("minecraft:lever"))


def analog_case(index: int, pools: Pools) -> Generated:
    """A comparator at ``O`` -- any of its sixteen states, its output any
    from 0 to 15 or left out -- on stone, the cell it gives into air or,
    three times in ten, a repeater or a comparator facing any way (which
    decides its tick's priority); behind it a block drawn by
    :data:`REARS`; at each side dust, a diode facing in, a block of
    redstone or air. Asked everything a comparator works out, and what it
    reads of each analog block behind it."""
    dice = Dice(SWEEP_IDS["analog"], index)
    comparator = dice.pick(every_state(COMPARATOR))
    facing = comparator.properties["facing"]
    cells = {O: comparator}
    given = {O: _comparator_tile(dice)}
    front = _at(O, OPPOSITE[facing])
    if dice.below(10) < 3:
        cells[front] = dice.pick(every_state(dice.pick(("minecraft:repeater", COMPARATOR))))
    rear = _at(O, facing)
    _draw_rear(dice, pools, cells, given, rear, facing, deep=True)
    for side in (redstone.CLOCKWISE[facing], OPPOSITE[redstone.CLOCKWISE[facing]]):
        kind = ANALOG_SIDES[dice.weighted([weight for _kind, weight in ANALOG_SIDES])][0]
        if kind == "dust":
            cells[_at(O, side)] = dice.pick(every_state(WIRE))
        elif kind == "diode":
            cells[_at(O, side)] = _diode_facing_in(dice, side)
        elif kind == "redstone block":
            cells[_at(O, side)] = REDSTONE_BLOCK
    laid = _laid(_floored(cells))
    asks = ["input", "alt", "cout", "con", "out", "prio", "neighbor", "tick",
            f"own:{facing}"]
    for cell in (rear, _at(rear, facing)):
        state = laid.get(cell)
        if state is not None and mechanics(state.name, state.properties).analog:
            asks.append(f"analog:{OPPOSITE[facing]}{_where(cell)}")
    tiles = _tiles_for(dice, pools, laid, given)
    return Generated("analog", index, O, laid, tuple(asks), tiles=tiles)


# --------------------------------------------------------------------------
# The item update sweep: the four families and the containers at rest
# --------------------------------------------------------------------------

#: The item update sweep's centers: a family of the model's or a container
#: it judges at rest, its block and its weight.
ITEM_CENTERS = (("hopper", "minecraft:hopper", 35), ("dispenser", "minecraft:dispenser", 20),
                ("dropper", "minecraft:dropper", 15), ("comparator", COMPARATOR, 30),
                ("chest", CHEST, 12), ("barrel", "minecraft:barrel", 6),
                ("furnace", "minecraft:furnace", 4), ("smoker", "minecraft:smoker", 4),
                ("blast furnace", "minecraft:blast_furnace", 4))

#: The containers and the analog blocks beside the signal pool in an item
#: update ball, by weight.
CONTAINER_WEIGHT, ANALOG_WEIGHT = 5, 3

#: What a chest center's one drawn neighbor is to it, by weight: none of
#: the chest's blocks, another block's chest, a single chest of its block,
#: or a half of its block whose other half's side points back across that
#: side or away, facing as it does or otherwise.
CHEST_RELATIONS = (("none", 3), ("another block's", 3), ("single", 3),
                   ("pointing back, facing alike", 6), ("pointing back, facing otherwise", 3),
                   ("pointing away, facing alike", 3), ("pointing away, facing otherwise", 3))

#: How often, in a hundred, a barrel or a furnace center has a container
#: drawn over it, and beside it.
NEAR_CONTAINER = 35


def _item_draw(dice: Dice, pools: Pools, *, far: bool) -> BlockState:
    """One cell of an item update ball: the signal pool's categories, the
    containers and the analog blocks beside them, drawn again until the
    block is one whose every signal and analog reading the model reads
    (:func:`_read_whole`): a trapped chest beside a hopper, or a calibrated
    sculk sensor behind a comparator, is a question the model answers
    unknown and the game does not, which asks nothing of either."""
    categories = [*pools.signal, ("containers", CONTAINER_WEIGHT, pools.containers),
                  ("analogs", ANALOG_WEIGHT, pools.analogs)]
    weights = [FAR_AIR if far and name == "air" else weight
               for name, weight, _members_ in categories]
    while True:
        members = categories[dice.weighted(weights)][2]
        drawn = members[dice.below(len(members))]
        if _read_whole(drawn):
            return drawn


_WORLD_SIGNAL: list = []


def _read_whole(state) -> bool:
    """Whether the model reads every signal ``state`` gives and every analog
    reading a comparator takes of it: its block is none of those whose
    signal reads the world (``fixtures.machine_facts``), and its analog
    reading, where it has one, is a number or a rule of the model's."""
    if not _WORLD_SIGNAL:
        _WORLD_SIGNAL.append(machine_facts().world_signal)
    return state.name not in _WORLD_SIGNAL[0] and _analog_word(state) != "world"


def _relation(center, side: str, neighbor) -> str:
    """What the block on ``side`` of the single chest ``center`` is to it,
    in :data:`CHEST_RELATIONS`' words."""
    if neighbor is None or not _chest_family(neighbor.name):
        return "none"
    if neighbor.name != center.name:
        return "another block's"
    props = neighbor.properties
    if props["type"] == "single":
        return "single"
    back = _connected(props["facing"], props["type"]) == OPPOSITE[side]
    alike = props["facing"] == center.properties["facing"]
    return (f"pointing {'back' if back else 'away'}, facing "
            f"{'alike' if alike else 'otherwise'}")


def _chest_neighbor(dice: Dice, center, side: str, relation: str):
    """A chest of the relation drawn to ``center``, for the cell on
    ``side`` of it, or None where none of the relation can stand there."""
    facing = center.properties["facing"]
    if relation == "another block's":
        block = dice.pick(CHESTS[1:])
        return _state(_chest(block, dice.pick(HORIZONTAL),
                             dice.pick(("single", "left", "right"))))
    if relation == "single":
        return _state(_chest(facing=dice.pick(HORIZONTAL)))
    back = relation.startswith("pointing back")
    alike = relation.endswith("alike")
    found = [(each, kind) for each in HORIZONTAL for kind in ("left", "right")
             if (each == facing) == alike
             and (_connected(each, kind) == OPPOSITE[side]) == back]
    if not found:
        return None
    each, kind = dice.pick(found)
    return _state(_chest(facing=each, kind=kind))


def item_update_case(index: int, pools: Pools) -> Generated:
    """A cell of the four families, or a container judged at rest, by
    weight (:data:`ITEM_CENTERS`): a family any of its states, a chest
    single and dry, a barrel any, a furnace, smoker or blast furnace unlit
    with its input or its fuel slot empty. What it stands on drawn 80% of
    the time from the blocks that hold it so (the comparator's rigid top);
    a chest has one horizontal neighbor drawn by its relation to it, and no
    other chest beside it; a barrel or a furnace a container over it and
    beside it, each :data:`NEAR_CONTAINER` in a hundred; then the rest of
    the ball from the signal pool with the containers and the analog blocks
    beside it. Every block that holds a block entity is given its tile: the
    center's filled, and a comparator center's what it reads; any other
    container in the ball its bare type, since nothing asked reads what it
    holds."""
    dice = Dice(SWEEP_IDS["item_update"], index)
    kind, block, _weight = ITEM_CENTERS[dice.weighted(
        [weight for _kind, _block, weight in ITEM_CENTERS])]
    states = every_state(block)
    if kind == "chest":
        states = [state for state in states if state.properties["type"] == "single"
                  and state.properties["waterlogged"] == "false"]
    elif kind in ("furnace", "smoker", "blast furnace"):
        states = [state for state in states if state.properties["lit"] == "false"]
    center = dice.pick(states)
    cells = {O: center}
    given = {}
    holds = block_entity_of(center.name)
    if kind == "comparator":
        given[O] = _comparator_tile(dice)
    elif kind in ("furnace", "smoker", "blast furnace"):
        given[O] = _tile(holds[0], _fill(dice, pools, holds[1],
                                         skip=(dice.pick((0, 1)),)))
    else:
        given[O] = _tile(holds[0], _fill(dice, pools, holds[1]))
    rule = footing(center.name, center.properties)
    if rule:
        side, footed = rule[0]
        if dice.below(100) < 80:
            cells[STEP[side]] = dice.pick(pools.footing[footed])
        else:
            cells[STEP[side]] = _signal_draw(dice, pools, far=False)
    if kind == "chest":
        side = dice.pick(HORIZONTAL)
        relation = CHEST_RELATIONS[dice.weighted([w for _r, w in CHEST_RELATIONS])][0]
        if relation.startswith("pointing back, facing alike"):
            side = dice.pick((redstone.CLOCKWISE[center.properties["facing"]],
                              OPPOSITE[redstone.CLOCKWISE[center.properties["facing"]]]))
        if relation != "none":
            neighbor = _chest_neighbor(dice, center, side, relation)
            if neighbor is not None:
                cells[STEP[side]] = neighbor
    elif kind in ("barrel", "furnace", "smoker", "blast furnace"):
        if dice.below(100) < NEAR_CONTAINER:
            cells[STEP["up"]] = dice.pick(pools.containers)
        if dice.below(100) < NEAR_CONTAINER:
            cells[STEP[dice.pick(HORIZONTAL)]] = dice.pick(pools.containers)
    for offset in BALL:
        if offset in cells:
            continue
        far = sum(map(abs, offset)) == 3
        drawn = _item_draw(dice, pools, far=far)
        if kind == "chest" and offset in {STEP[side] for side in HORIZONTAL}:
            while _chest_family(drawn.name):
                drawn = _item_draw(dice, pools, far=far)
        cells[offset] = drawn
    laid = _laid(cells)
    asks = [*(f"shape:{side}" for side in SIDES), "neighbor"]
    if kind in ("hopper", "dispenser", "dropper", "comparator"):
        asks += ["survives", "ticks"]
    elif kind in ("chest", "barrel"):
        asks.append("ticks")
    if kind == "hopper":
        asks.append("has")
    elif kind in ("dispenser", "dropper"):
        asks += ["has", "has@0,1,0"]
    elif kind == "comparator":
        asks += ["input", "alt", "prio", "cout", "con", "out", "tick"]
        # What a comparator reads is filled: the container behind it, and
        # the one past a conductor there.
        rear = STEP[center.properties["facing"]]
        for cell in (rear, _at(rear, center.properties["facing"])):
            state = laid.get(cell)
            holds = None if state is None else block_entity_of(state.name)
            if holds is not None and holds[0] in _LOADS_ITEMS:
                given[cell] = _tile(holds[0], _fill(dice, pools, holds[1]))
    tiles = _tiles_for(dice, pools, laid, given, fill=False)
    return Generated("item_update", index, O, laid, tuple(asks), tiles=tiles)


# --------------------------------------------------------------------------
# The containers sweep: the container a hopper finds
# --------------------------------------------------------------------------

#: What a containers case's cell holds, by weight: a container, a
#: composter at any level, a chest half beside a partner drawn by
#: :data:`PARTNERS`, stone, or air. Its neighbors are drawn the same way.
CONTAINER_CENTERS = (("container", 50), ("composter", 10), ("chest half", 25),
                     ("stone", 8), ("air", 7))
#: How a chest half's partner stands: pairing with it, or failing on its
#: type (single, or the same half), its facing, or its block.
PARTNERS = (("pairs", 40), ("type", 20), ("facing", 20), ("block", 20))


def _container_draw(dice: Dice, pools: Pools):
    """One cell of a containers case, and the chest half's partner where
    the draw is one: ``(kind, state, partner or None)``."""
    kind = CONTAINER_CENTERS[dice.weighted([w for _k, w in CONTAINER_CENTERS])][0]
    if kind == "container":
        return kind, dice.pick(pools.containers), None
    if kind == "composter":
        return kind, dice.pick(every_state("minecraft:composter")), None
    if kind == "stone":
        return kind, _state(STONE), None
    if kind == "air":
        return kind, None, None
    block, facing = dice.pick(CHESTS), dice.pick(HORIZONTAL)
    own = dice.pick(("left", "right"))
    other = {"left": "right", "right": "left"}[own]
    fails = PARTNERS[dice.weighted([w for _p, w in PARTNERS])][0]
    partner_block, partner_facing, partner_kind = block, facing, other
    if fails == "type":
        partner_kind = dice.pick(("single", own))
    elif fails == "facing":
        partner_facing = dice.pick([each for each in HORIZONTAL if each != facing])
    elif fails == "block":
        partner_block = dice.pick([each for each in CHESTS if each != block])
    return (kind, _state(_chest(block, facing, own)),
            _state(_chest(partner_block, partner_facing, partner_kind)))


def containers_case(index: int, pools: Pools) -> Generated:
    """A cell drawn by :data:`CONTAINER_CENTERS` and its six neighbors drawn
    the same way, a chest half's partner standing at the side its other
    half would; asked the container a hopper finds there."""
    dice = Dice(SWEEP_IDS["containers"], index)
    _kind, state, partner = _container_draw(dice, pools)
    cells = {} if state is None else {O: state}
    if partner is not None:
        props = state.properties
        cells[_at(O, _connected(props["facing"], props["type"]))] = partner
    for side in SIDES:
        cell = _at(O, side)
        if cell in cells:
            continue
        _kind, drawn, _partner = _container_draw(dice, pools)
        if drawn is not None:
            cells[cell] = drawn
    laid = _laid(cells)
    tiles = _tiles_for(dice, pools, laid, {}, fill=False)
    return Generated("containers", index, O, laid, ("cont",), tiles=tiles)


# --------------------------------------------------------------------------
# The item settle circuits
# --------------------------------------------------------------------------

#: The stages an item settle spine is built from, with their weights: the
#: settle sweep's, then a comparator in the line, a comparator tapped
#: beside a run of dust reading a chest, and a run of dust over a hopper.
ITEM_STAGES = (*STAGES, ("comparator", 2), ("comparator_tap", 2), ("hopper_floor", 2))
#: The stages whose last cell on the spine is dust, which a comparator
#: stage and a comparator tap follow; any other draws a run of dust in
#: their place.
DUST_ENDED = ("dust", "hopper_floor", "climb_stone", "climb_glass")
#: The stages that start with dust, which never follow a comparator tap: the
#: tap's lamp stands beside the spine's next cell, its comparator powers it
#: strongly, and dust there would take that power back along the line to
#: the dust the comparator reads at its side -- a loop, whose rest no
#: settle can name. A repeater stands there in their place.
DUST_STARTED = ("dust", "hopper_floor", "climb_stone", "climb_glass", "comparator_tap")
#: How many stone a tapped comparator's chest holds, filled slot by slot:
#: none, one, 23, a stack, a full chest.
TAP_CHESTS = (0, 1, 23, 64, 1728)
#: One spine in three ends in a dropper facing up rather than a lamp.
DROPPER_END = 3
#: The families and the container rests the five phase 2 sweeps classify
#: their cells by, each by its block's own class, written out here rather
#: than read from the model's ``redstone.FAMILIES`` and
#: ``redstone.CONTAINER_RESTS``, as :data:`PHASE1_FAMILIES` is: what an item
#: settle configuration asks of (:func:`item_settle_asks`) and how an item
#: update case is named (:func:`_item_stratum`), frozen as they were when
#: those sweeps were committed. A family the model gains -- the piston --
#: moves none of them, which gate 4 would refuse while the game is
#: unchanged.
PHASE2_FAMILIES = MappingProxyType({
    "RedstoneWireBlock": "dust",
    "RepeaterBlock": "repeater",
    "RedstoneTorchBlock": "torch",
    "RedstoneWallTorchBlock": "wall torch",
    "RedstoneLampBlock": "lamp",
    "LeverBlock": "lever",
    "ComparatorBlock": "comparator",
    "HopperBlock": "hopper",
    "DispenserBlock": "dispenser",
    "DropperBlock": "dropper",
    "ChestBlock": "chest",
    "BarrelBlock": "barrel",
    "FurnaceBlock": "furnace",
    "SmokerBlock": "smoker",
    "BlastFurnaceBlock": "blast furnace",
})
#: The classes of :data:`PHASE2_FAMILIES` that are container rests, judged
#: at rest beside the families.
PHASE2_CONTAINERS = ("ChestBlock", "BarrelBlock", "FurnaceBlock", "SmokerBlock",
                     "BlastFurnaceBlock")
#: The families an item settle configuration asks of, and the containers
#: judged at rest beside them.
ITEM_FAMILIES = PHASE2_FAMILIES


class ItemSpine(NamedTuple):
    """One spine of an item settle circuit: its lever, its end (a lamp or a
    dropper), its loads (lamps, hoppers and the end dropper), its cells and
    their tiles as written, and the stage kinds it holds."""

    lever: tuple
    end: tuple
    lamps: tuple
    cells: dict
    kinds: frozenset
    tiles: dict


class ItemCircuit(NamedTuple):
    """An item settle circuit as written: its number, its spines, its cells
    with the floor under them, and its tiles."""

    number: int
    spines: tuple
    cells: dict
    tiles: dict


def _fits(beside: list, low: int, high: int) -> bool:
    """Whether what is beside a spine from ``low`` to ``high`` leaves a
    column between it and everything else beside it."""
    return all(low - other_high >= 2 or other_low - high >= 2
               for other_low, other_high, _length in beside)


def _item_spine(dice: Dice, z: int, away: int) -> ItemSpine:
    """A spine at ``z`` as :func:`_spine` builds one, drawn from
    :data:`ITEM_STAGES`: a ``comparator`` stage (one cell, facing west, mode
    drawn) and a ``comparator_tap`` (beside the last cell of the run of dust
    before it, turned ``away``: a chest of a drawn count of stone, then a
    comparator facing west that reads it, its side that dust, then a lamp)
    follow a stage that ends in dust; a ``hopper_floor`` is a run of dust
    one cell of which stands on a hopper facing down. One spine in
    :data:`DROPPER_END` ends in a dropper facing up. Comparators are written
    at an output of 0, the chests, hoppers and the dropper with what they
    hold."""
    cells = {(0, 0, z): LEVER_OFF}
    tiles = {}
    kinds, loads, hoppers = set(), [], []
    beside = []          # (low x, high x, cells away from the spine)
    x, last, tapped = 1, None, False
    for _stage in range(2 + dice.below(5)):
        kind = ITEM_STAGES[dice.weighted([weight for _kind, weight in ITEM_STAGES])][0]
        if kind in ("comparator", "comparator_tap") and last not in DUST_ENDED:
            kind = "dust"
        if tapped and kind in DUST_STARTED:
            kind = "repeater"
        tapped = False
        if kind == "comparator_tap":
            low, high = x - 2, x
            if last not in ("dust", "hopper_floor") or not _fits(beside, low, high):
                kind = "dust"
            else:
                kinds.add(kind)
                count, mode = dice.pick(TAP_CHESTS), dice.pick(("compare", "subtract"))
                chest, reader, lamp = (low, 0, z + away), (x - 1, 0, z + away), (high, 0, z + away)
                cells[chest] = _chest()
                tiles[chest] = (_filled("minecraft:chest", STONE_ITEM, count) if count
                                else _tile("minecraft:chest"))
                cells[reader] = _comparator("west", mode)
                tiles[reader] = _tile(_type_of(COMPARATOR), OutputSignal=0)
                cells[lamp] = LAMP
                loads.append(lamp)
                beside.append((low, high, 1))
                tapped = True
                continue
        kinds.add(kind)
        if kind in ("dust", "hopper_floor"):
            length = dice.pick(DUST_LENGTHS)
            for step in range(length):
                cells[(x + step, 0, z)] = _dust(0)
            if kind == "hopper_floor":
                hoppers.append((x + dice.below(length), -1, z))
            else:
                modifier = dice.below(4)
                at = x + dice.below(length)
                if modifier < 2 and _fits(beside, at, at):
                    if modifier == 0:
                        kinds.add("tap")
                        cells[(at, 0, z + away)] = LAMP
                        loads.append((at, 0, z + away))
                        beside.append((at, at, 1))
                    else:
                        kinds.add("branch")
                        spur = 1 + dice.below(3)
                        for step in range(1, spur + 1):
                            cells[(at, 0, z + away * step)] = _dust(0)
                        cells[(at, 0, z + away * (spur + 1))] = LAMP
                        loads.append((at, 0, z + away * (spur + 1)))
                        beside.append((at, at, spur + 1))
            x += length
        elif kind == "repeater":
            cells[(x, 0, z)] = _repeater("west", delay=1 + dice.below(4))
            x += 1
        elif kind == "reversed":
            cells[(x, 0, z)] = _repeater("east")
            x += 1
        elif kind == "inverter":
            cells[(x, 0, z)] = STONE
            cells[(x + 1, 0, z)] = _wall_torch("east", True)
            x += 2
        elif kind == "comparator":
            cells[(x, 0, z)] = _comparator("west", dice.pick(("compare", "subtract")))
            tiles[(x, 0, z)] = _tile(_type_of(COMPARATOR), OutputSignal=0)
            x += 1
        else:
            block = STONE if kind == "climb_stone" else GLASS
            cells[(x, 0, z)] = _dust(0)
            cells[(x + 1, 0, z)] = block
            cells[(x + 1, 1, z)] = _dust(0)
            cells[(x + 2, 0, z)] = _dust(0)
            x += 3
        last = kind
    if dice.below(DROPPER_END) == 0:
        kinds.add("dropper_end")
        cells[(x, 0, z)] = DROPPER_UP
        tiles[(x, 0, z)] = _tile("minecraft:dropper")
    else:
        cells[(x, 0, z)] = LAMP
    loads.append((x, 0, z))
    for floor_x in range(-1, x + 2):
        cells[(floor_x, -1, z)] = STONE
    for low, high, length in beside:
        for at in range(low, high + 1):
            for step in range(1, length + 1):
                cells[(at, -1, z + away * step)] = STONE
    for hopper in hoppers:
        cells[hopper] = HOPPER
        tiles[hopper] = _tile("minecraft:hopper")
        loads.append(hopper)
    return ItemSpine((0, 0, z), (x, 0, z), tuple(sorted(loads)), cells, frozenset(kinds),
                     tiles)


def item_circuit(number: int) -> ItemCircuit:
    """Item settle circuit ``number``: spine A at ``z = 0``, and one time in
    three spine B at ``z = 6``, as :func:`circuit` lays them."""
    dice = Dice(SWEEP_IDS["item_settle"], number)
    spines = [_item_spine(dice, 0, -1)]
    if dice.below(3) == 0:
        spines.append(_item_spine(dice, 6, 1))
    cells, tiles = {}, {}
    for spine in spines:
        cells.update(spine.cells)
        tiles.update(spine.tiles)
    laid = _laid(cells)
    return ItemCircuit(number, tuple(spines), laid,
                       {cell: tiles[cell] for cell in _ordered(tiles)})


def item_settle_asks(cells: dict) -> tuple:
    """Every cell of the families and the containers judged at rest
    (:data:`ITEM_FAMILIES`): its shape update from each side and its
    neighbor update, and a comparator's tick, cell by cell in ``(y, z, x)``
    order."""
    asks = []
    for cell in _ordered(cells):
        word = _family_word(cells[cell], ITEM_FAMILIES)
        if word is None:
            continue
        at = _where(cell)
        asks.extend(f"shape:{side}{at}" for side in SIDES)
        asks.append(f"neighbor{at}")
        if word == "comparator":
            asks.append(f"tick{at}")
    return tuple(asks)


def _load_reading(state) -> str:
    """What a load reads: a lamp ``lit`` or ``dark``, a hopper ``locked``
    (its ``enabled`` false) or ``unlocked``, a dropper ``triggered`` or
    ``untriggered``."""
    props = state.properties
    if "lit" in props:
        return "lit" if props["lit"] == "true" else "dark"
    if "enabled" in props:
        return "unlocked" if props["enabled"] == "true" else "locked"
    return "triggered" if props["triggered"] == "true" else "untriggered"


def _flipped(state):
    """A load with its reading flipped: a lamp's ``lit``, a dropper's
    ``triggered``."""
    key = "lit" if "lit" in state.properties else "triggered"
    return state.with_properties(**{key: "false" if state.properties[key] == "true"
                                    else "true"})


def _settled_items(view, cells: dict, tiles: dict, forced=None) -> tuple:
    """``(cells, tiles)`` once the model settles ``cells`` over ``view``:
    every family's state, and every comparator's tile at the output it
    settles to. :class:`Unsettled` where a state or an output is unknown."""
    found = redstone.settle(view, list(cells), forced=forced)
    unknown = {cell: value for cell, value in found.states.items()
               if isinstance(value, redstone.Unknown)}
    unknown.update((cell, value) for cell, value in found.outputs
                   if isinstance(value, redstone.Unknown))
    if unknown:
        cell = min(unknown)
        raise Unsettled(f"{cell}: {unknown[cell].reason}")
    settled = dict(tiles)
    for cell, output in found.outputs:
        settled[cell] = _tile(_type_of(COMPARATOR), OutputSignal=output)
    return {**cells, **found.states}, {cell: settled[cell] for cell in _ordered(settled)}


def written_tiles(made) -> dict:
    """The tiles an item settle rest case's ``written`` cells were written
    with: its own, every comparator's at an output of 0, as the grammar
    writes them."""
    return {cell: (_tile(_type_of(COMPARATOR), OutputSignal=0)
                   if made.cells[cell].name == COMPARATOR else tile)
            for cell, tile in (made.tiles or {}).items()}


@functools.lru_cache(maxsize=32)
def item_settle_cases(number: int) -> tuple:
    """Every configuration of item settle circuit ``number``, as cases, as
    :func:`settle_cases` makes them: at rest, then each spine's lever
    thrown, and that with the spine's end load flipped, each with the tiles
    its comparators settle to (the last few circuits asked kept, since a
    case is found by its index alone)."""
    made = item_circuit(number)
    loads = tuple(load for spine in made.spines for load in spine.lamps)
    view = PlanView.of(made.cells, block_entities=made.tiles)
    rest, rest_tiles = _settled_items(view, made.cells, made.tiles)
    out = [Generated("item_settle", SETTLE_SLOTS * number, O, _laid(rest),
                     item_settle_asks(rest), circuit=number, kind="rest",
                     written=made.cells,
                     loads={load: _load_reading(rest[load]) for load in loads},
                     tiles=rest_tiles)]
    view = PlanView.of(rest, block_entities=rest_tiles)
    for slot, spine in enumerate(made.spines):
        thrown = redstone.worked(rest[spine.lever])
        active, active_tiles = _settled_items(view, rest, rest_tiles,
                                              forced={spine.lever: thrown})
        out.append(Generated("item_settle", SETTLE_SLOTS * number + 1 + 2 * slot, O,
                             _laid(active), item_settle_asks(active), circuit=number,
                             kind="worked", driver=spine.lever,
                             loads={load: _load_reading(active[load]) for load in loads},
                             tiles=active_tiles))
        twin = {**active, spine.end: _flipped(active[spine.end])}
        out.append(Generated("item_settle", SETTLE_SLOTS * number + 2 + 2 * slot, O,
                             _laid(twin), item_settle_asks(twin), circuit=number,
                             kind="twin", driver=spine.lever, lamp=spine.end,
                             loads={load: _load_reading(twin[load]) for load in loads},
                             tiles=active_tiles))
    return tuple(out)


# --------------------------------------------------------------------------
# The sensor sweeps: the observer and the daylight detector
# --------------------------------------------------------------------------

#: The classes the two sensor sweeps classify their cells by and their
#: words, written out here as :data:`PHASE1_FAMILIES` and
#: :data:`PHASE2_FAMILIES` are, never read from the model's tables: the six
#: of phase 1, the comparator, and the two sensors, which read no signal
#: and so stand in a table of the model's own (``redstone.SENSOR_RESTS``).
#: What a ``sensor_update`` case asks of its neighbors
#: (:func:`sensor_update_case`) and how it is named (:func:`stratum`), and
#: what a ``sensor_settle`` configuration asks of (:func:`sensor_settle_asks`),
#: frozen as they are when those sweeps are first committed.
GROUP1_FAMILIES = MappingProxyType({
    "RedstoneWireBlock": "dust",
    "RepeaterBlock": "repeater",
    "RedstoneTorchBlock": "torch",
    "RedstoneWallTorchBlock": "wall torch",
    "RedstoneLampBlock": "lamp",
    "LeverBlock": "lever",
    "ComparatorBlock": "comparator",
    "ObserverBlock": "observer",
    "DaylightDetectorBlock": "daylight detector",
})

OBSERVER = "minecraft:observer"
DETECTOR = "minecraft:daylight_detector"

#: The sensor update sweep's centers: a word, its block and its weight --
#: an observer any of its twelve states, a detector any of its thirty-two.
SENSOR_CENTERS = (("observer", OBSERVER, 1), ("daylight detector", DETECTOR, 1))

#: What stands beside a sensor update case's center, each of its six
#: neighbors drawn from here :data:`SENSOR_BESIDE` times in a hundred and
#: otherwise from the signal pool: the blocks that read it, each any of
#: its states.
SENSOR_READERS = (WIRE, "minecraft:repeater", COMPARATOR, "minecraft:redstone_lamp")
SENSOR_BESIDE = 60

#: Every offset within taxicab 2 of the center (25), in (y, z, x) order: the
#: ball a sensor update case is drawn over.
BALL2 = tuple(offset for offset in BALL if sum(map(abs, offset)) <= 2)


def _sensor_draw(dice: Dice, pools: Pools, *, far: bool) -> BlockState:
    """One cell of a sensor update ball, drawn from the signal pool again
    until the model reads every signal it gives and every analog reading a
    comparator takes of it (:func:`_read_whole`), as an item update ball's
    is."""
    while True:
        drawn = _signal_draw(dice, pools, far=far)
        if _read_whole(drawn):
            return drawn


def _reader_draw(dice: Dice) -> BlockState:
    """A block that reads what is beside it: dust, a repeater, a comparator
    or a lamp, any of its states."""
    return dice.pick(every_state(dice.pick(SENSOR_READERS)))


def _sensor_neighbor_asks(cells: dict, side: str) -> list:
    """What a sensor update case asks at the neighbor on ``side`` of its
    center: what it takes from the center -- ``into``, ``best`` and ``has``
    there, and the signal it gives back, ``own`` and ``owns`` toward the
    center -- then what its family reads: a dust's joins, its side toward
    each horizontal and its target strength, a diode's input, a lamp's
    feed."""
    cell = STEP[side]
    at = _where(cell)
    asks = [f"into{at}", f"best{at}", f"has{at}", f"own:{side}{at}", f"owns:{side}{at}"]
    state = cells.get(cell)
    word = None if state is None else _family_word(state, GROUP1_FAMILIES)
    if word == "dust":
        asks += [f"conn{at}", *(f"side:{each}{at}" for each in HORIZONTAL), f"target{at}"]
    elif word in ("repeater", "comparator"):
        asks.append(f"input{at}")
    elif word == "lamp":
        asks.append(f"fed{at}")
    return asks


def sensor_update_case(index: int, pools: Pools) -> Generated:
    """An observer (six facings, powered or not) or a daylight detector
    (inverted or not, sixteen powers) at the center of a ball of radius 2:
    each of its six neighbors drawn :data:`SENSOR_BESIDE` times in a hundred
    from the blocks that read it (:data:`SENSOR_READERS`), the rest of the
    ball from the signal pool. Asked of the center: its six shape updates,
    its neighbor update, whether it survives and its own signals each way,
    weak and strong; of each neighbor :func:`_sensor_neighbor_asks`. Every
    block that holds a block entity is given its tile -- a comparator its
    drawn output, any other its bare type (the detector's) -- since the
    game's level makes one where none is stored and the grid would answer
    none."""
    dice = Dice(SWEEP_IDS["sensor_update"], index)
    _word, block, _weight = SENSOR_CENTERS[dice.weighted(
        [weight for _word_, _block, weight in SENSOR_CENTERS])]
    cells = {O: dice.pick(every_state(block))}
    for side in SIDES:
        if dice.below(100) < SENSOR_BESIDE:
            cells[STEP[side]] = _reader_draw(dice)
        else:
            cells[STEP[side]] = _sensor_draw(dice, pools, far=False)
    for offset in BALL2:
        if offset not in cells:
            cells[offset] = _sensor_draw(dice, pools, far=sum(map(abs, offset)) == 2)
    laid = _laid(cells)
    asks = [*(f"shape:{side}" for side in SIDES), "neighbor", "survives",
            *(f"own:{side}" for side in SIDES), *(f"owns:{side}" for side in SIDES)]
    for side in SIDES:
        asks += _sensor_neighbor_asks(laid, side)
    tiles = _tiles_for(dice, pools, laid, {}, fill=False)
    return Generated("sensor_update", index, O, laid, tuple(asks), tiles=tiles or None)


def _sensor_class(state) -> str:
    """What stands behind an observer, as a sensor update stratum names it:
    air, a family of :data:`GROUP1_FAMILIES` (a wall torch a torch), another
    source, a conductor, or an inert block."""
    if state is None or state_text(state) == AIR:
        return "air"
    family = _family_word(state, GROUP1_FAMILIES)
    if family is not None:
        return {"wall torch": "torch"}.get(family, family)
    if mechanics(state.name, state.properties).source:
        return "other source"
    if facts(state.name, state.properties).conductor:
        return "conductor"
    return "inert"


def _sensor_stratum(made: Generated, by_token: dict) -> str:
    """A sensor update case's stratum: an observer by whether it is stored
    powered and what stands behind it, a detector by whether it is
    inverted and its power's band; and either by whether the game finds a
    neighbor of it powered."""
    center = made.cells[O]
    props = center.properties
    if _family_word(center, GROUP1_FAMILIES) == "observer":
        back = made.cells.get(STEP[OPPOSITE[props["facing"]]])
        head = (f"observer, {'powered' if props['powered'] == 'true' else 'unpowered'}, "
                f"back {_sensor_class(back)}")
    else:
        head = (f"daylight detector, {'inverted' if props['inverted'] == 'true' else 'plain'}"
                f", power {_band(props['power'])}")
    powered = any(said == "1" for token, said in by_token.items()
                  if token.startswith("has@"))
    return f"{head}, {'a neighbor powered' if powered else 'no neighbor powered'}"


#: The powers a sensor settle circuit's detector is stored at: none, the
#: weakest night, and the brightest.
DETECTOR_POWERS = (0, 1, 15)


def _detector(power: int, inverted: bool) -> str:
    return f"{DETECTOR}[inverted={str(inverted).lower()},power={power}]"


def _observer(facing: str) -> str:
    return f"{OBSERVER}[facing={facing},powered=false]"


def _sensor_spine(dice: Dice, z: int, away: int) -> Spine:
    """A spine at ``z`` as :func:`_spine` draws one, then its lever made a
    daylight detector stored at a power of :data:`DETECTOR_POWERS`,
    inverted or not, and an unpowered observer tapped beside it, a row
    ``away`` from the line, facing the cell it watches: half the time its
    end lamp, else a dust of its line at the row's own height, with a
    column clear of every tap and spur either side of it, on the floor; and
    the end lamp where no dust of the line has room. Its kinds gain
    ``detector <power>`` and ``observer dust`` or ``observer lamp``."""
    spine = _spine(dice, z, away)
    cells = dict(spine.cells)
    kinds = set(spine.kinds)
    power = dice.pick(DETECTOR_POWERS)
    cells[spine.lever] = _detector(power, bool(dice.below(2)))
    kinds.add(f"detector {power}")
    taken = {x for (x, y, at) in cells if y == 0 and at == z + away}

    def clear(x) -> bool:
        return all(abs(x - other) >= 2 for other in taken)

    dust = [x for (x, y, at), state in sorted(cells.items())
            if y == 0 and at == z and x > 0 and _state(state).name == WIRE and clear(x)]
    end = spine.end[0] if clear(spine.end[0]) else None
    watch_lamp = dice.below(2) == 0
    if end is not None and (watch_lamp or not dust):
        x, kind = end, "observer lamp"
    elif dust:
        x, kind = dice.pick(dust), "observer dust"
    else:
        x, kind = None, None
    if x is not None:
        facing = "north" if away > 0 else "south"
        cells[(x, 0, z + away)] = _observer(facing)
        cells[(x, -1, z + away)] = STONE
        kinds.add(kind)
    return Spine(spine.lever, spine.end, spine.lamps, cells, frozenset(kinds))


def sensor_circuit(number: int) -> Circuit:
    """Sensor settle circuit ``number``: spine A at ``z = 0``, and one time
    in three spine B at ``z = 6``, as :func:`circuit` lays them, each spine
    a :func:`_sensor_spine`."""
    dice = Dice(SWEEP_IDS["sensor_settle"], number)
    spines = [_sensor_spine(dice, 0, -1)]
    if dice.below(3) == 0:
        spines.append(_sensor_spine(dice, 6, 1))
    cells = {}
    for spine in spines:
        cells.update(spine.cells)
    return Circuit(number, tuple(spines), _laid(cells))


def sensor_settle_asks(cells: dict) -> tuple:
    """Every cell of :data:`GROUP1_FAMILIES`: its shape update from each
    side and its neighbor update, cell by cell in ``(y, z, x)`` order."""
    asks = []
    for cell in _ordered(cells):
        if _family_word(cells[cell], GROUP1_FAMILIES) is None:
            continue
        at = _where(cell)
        asks.extend(f"shape:{side}{at}" for side in SIDES)
        asks.append(f"neighbor{at}")
    return tuple(asks)


def _sensor_tiles(cells: dict) -> dict | None:
    """A sensor settle configuration's tiles: each detector's bare block
    entity, which the game's level would make where none is stored."""
    tiles = {cell: _tile(_type_of(DETECTOR)) for cell in _ordered(cells)
             if cells[cell].name == DETECTOR}
    return tiles or None


@functools.lru_cache(maxsize=32)
def sensor_settle_cases(number: int) -> tuple:
    """Every configuration of sensor settle circuit ``number``, as cases: at
    rest, the model's settle of the circuit as written with every detector
    held as stored, and for each spine that with its end lamp flipped,
    which the game must not find at rest, its driver the spine's detector.
    No detector is worked, since the sky and the clock set its power and
    the game is asked of a grid neither touches; so a twin follows its rest
    and the worked slots are left empty (a twin of spine ``s`` at index ``5
    * number + 2 + 2 * s``, as :func:`settle_cases` numbers them)."""
    made = sensor_circuit(number)
    lamps = tuple(lamp for spine in made.spines for lamp in spine.lamps)
    tiles = _sensor_tiles(made.cells)
    rest = _settled(PlanView.of(made.cells, block_entities=tiles), made.cells)
    out = [Generated("sensor_settle", SETTLE_SLOTS * number, O, _laid(rest),
                     sensor_settle_asks(rest), circuit=number, kind="rest",
                     written=made.cells, loads=_readings(rest, lamps), tiles=tiles)]
    for slot, spine in enumerate(made.spines):
        twin = {**rest, spine.end: _flipped(rest[spine.end])}
        out.append(Generated("sensor_settle", SETTLE_SLOTS * number + 2 + 2 * slot, O,
                             _laid(twin), sensor_settle_asks(twin), circuit=number,
                             kind="twin", driver=spine.lever, lamp=spine.end,
                             loads=_readings(twin, lamps), tiles=tiles))
    return tuple(out)


#: What a sensor settle configuration's watched shape update answers: the
#: tick an unpowered observer schedules from the side it faces
#: (``ObserverBlock.startSignal``), which is no change at rest, since only a
#: change of the cell it watches sends that update.
WATCHED = "same+tick:2:NORMAL"


def _watched_tokens(cells: dict) -> frozenset:
    """The shape questions of a configuration asked of an unpowered
    observer from the side it faces."""
    return frozenset(
        f"shape:{state.properties['facing']}{_where(cell)}"
        for cell, state in cells.items()
        if _family_word(state, GROUP1_FAMILIES) == "observer"
        and state.properties["powered"] == "false")


# --------------------------------------------------------------------------
# The trapdoor sweeps
# --------------------------------------------------------------------------

#: The class the two trapdoor sweeps add to what they classify their cells
#: by, and its word, written out here as :data:`PHASE1_FAMILIES`,
#: :data:`PHASE2_FAMILIES` and :data:`GROUP1_FAMILIES` are, never read from
#: the model's table: the trapdoor, which reads a signal and gives none.
#: What a ``trapdoor_update`` case is named by (:func:`stratum`) and, with
#: the six classes of phase 1 (:data:`TRAPDOOR_FAMILIES`), what a
#: ``trapdoor_settle`` configuration asks of (:func:`trapdoor_settle_asks`),
#: frozen as they are when those sweeps are first committed.
GROUP2_FAMILIES = MappingProxyType({"TrapDoorBlock": "trapdoor"})

#: What a ``trapdoor_settle`` configuration asks of: the six classes of
#: phase 1, whose blocks the settle grammar lays, and the trapdoor.
TRAPDOOR_FAMILIES = MappingProxyType({**PHASE1_FAMILIES, **GROUP2_FAMILIES})

#: The trapdoors the two sweeps draw: one that only a signal opens and one
#: a hand opens too, each by its own class a ``TrapDoorBlock``.
TRAPDOOR_BLOCKS = ("minecraft:iron_trapdoor", "minecraft:oak_trapdoor")
#: A trapdoor's halves, and the ``(open, powered)`` of the four cases a
#: ``trapdoor_update`` neighborhood is asked in, in index order.
TRAPDOOR_HALVES = ("bottom", "top")
TRAPDOOR_POSES = ((False, False), (False, True), (True, False), (True, True))

#: What a run prints of the neighbor updates the trapdoor update sweep
#: leaves unasked, with how many: the game's ``TrapDoorBlock
#: .neighborChanged`` plays a sound wherever it moves ``open`` (javap, 26.3,
#: 33-73), and ``playSound`` reads ``level.getRandom()``, which the grid
#: refuses as a read of the world.
UNASKED = ("trapdoor_update: {count} of {cases} neighbor updates not asked, where "
           "the model says both open and powered would change: the game plays a "
           "sound there, through level.getRandom(), which the grid refuses as a read; "
           "held by the premises and by the hatch's game runs")


#: Gate 2's words for the stood-on stratum of ``trapdoor_settle``, once
#: every stood case has passed it.
STOOD = ("trapdoor_settle: {count} stood-on circuits of {circuits}: with the lever "
         "thrown the model refuses each, its dust and all the dust feeds unknown "
         "naming the trapdoor its line opens, and the game's survives of that dust "
         "over the trapdoor open is false for each")


def _trapdoor_of(block: str, facing: str, half: str, opened: bool, powered: bool):
    """A dry trapdoor of ``block``, as the game loads it."""
    return _state(f"{block}[facing={facing},half={half},open={str(opened).lower()},"
                  f"powered={str(powered).lower()},waterlogged=false]")


def _sounds(cells: dict, tiles) -> bool:
    """Whether the model says the trapdoor at the center of ``cells`` would
    move both ``open`` and ``powered`` at its neighbor update, where the
    game plays a sound the grid cannot answer. An update the model cannot
    give is asked, so the game says what it is."""
    found = redstone.next_update(PlanView.of(cells, block_entities=tiles), O)
    if (not isinstance(found, redstone.Update) or not found.neighbor
            or found.neighbor[0] != "set"):
        return False
    stored, after = cells[O].properties, found.neighbor[1].properties
    return stored["open"] != after["open"] and stored["powered"] != after["powered"]


def unasked_faults(updates) -> list:
    """What is wrong with the neighbor updates the trapdoor update sweep
    leaves unasked, one line each: the game plays its sound only where a
    trapdoor's ``open`` and ``powered`` both differ from its signal, which
    is a yes or no, so a pose left unasked holds the two equal, and of a
    neighborhood's four poses (:data:`TRAPDOOR_POSES`) one at most is
    left. A run refuses on any line, asking nothing, rather than let a
    model that says "both change" too often leave updates unasked with
    only a count to show for it."""
    faults = []
    by_ball = {}
    for made in updates:
        if "neighbor" in made.asks:
            continue
        props = made.cells[O].properties
        by_ball.setdefault(made.index // len(TRAPDOOR_POSES), []).append(made.index)
        if props["open"] != props["powered"]:
            faults.append(
                f"trapdoor_update {made.index}: its neighbor update is left unasked "
                f"with open={props['open']} and powered={props['powered']}, where the "
                f"game plays its sound only for a trapdoor whose open and powered are "
                f"equal")
    for ball, indices in sorted(by_ball.items()):
        if len(indices) > 1:
            faults.append(
                f"trapdoor_update neighborhood {ball}: {len(indices)} of its "
                f"{len(TRAPDOOR_POSES)} poses leave the neighbor update unasked "
                f"({', '.join(map(str, indices))}), where one at most moves both open "
                f"and powered")
    return faults


def trapdoor_update_case(index: int, pools: Pools) -> Generated:
    """A trapdoor at the center of a ball of radius 2 drawn from the signal
    pool, as a sensor update ball is drawn (:func:`_sensor_draw`): the
    neighborhood ``index // 4``, its block (:data:`TRAPDOOR_BLOCKS`), facing
    and half drawn with it, so the four cases of a neighborhood hold the
    same cells but for the center, which is in each of
    :data:`TRAPDOOR_POSES` by ``index % 4``, dry. Asked of the center: its
    six shape updates, whether it survives, and its neighbor update -- but
    where the model says that update would move both ``open`` and
    ``powered`` (:func:`_sounds`), where the game plays a sound through
    ``level.getRandom()``, which the grid refuses: so of each neighborhood
    the two cases at rest and the one that sets ``powered`` alone are asked
    it. Every block that holds a block entity is given its bare tile."""
    neighborhood, pose = divmod(index, len(TRAPDOOR_POSES))
    dice = Dice(SWEEP_IDS["trapdoor_update"], neighborhood)
    block = dice.pick(TRAPDOOR_BLOCKS)
    facing = dice.pick(HORIZONTAL)
    half = dice.pick(TRAPDOOR_HALVES)
    cells = {O: _trapdoor_of(block, facing, half, *TRAPDOOR_POSES[pose])}
    for offset in BALL2:
        if offset not in cells:
            cells[offset] = _sensor_draw(dice, pools, far=sum(map(abs, offset)) == 2)
    laid = _laid(cells)
    tiles = _tiles_for(dice, pools, laid, {}, fill=False) or None
    asks = [*(f"shape:{side}" for side in SIDES), "survives"]
    if not _sounds(laid, tiles):
        asks.append("neighbor")
    return Generated("trapdoor_update", index, O, laid, tuple(asks), tiles=tiles)


def _trapdoor_stratum(made: Generated, by_token: dict) -> str:
    """A trapdoor update case's stratum: its block, its half, its ``open``
    and ``powered``, and the kind of its neighbor update as the game
    answered it, or ``not asked``."""
    center = made.cells[O]
    props = center.properties
    word = center.name.split(":")[1].split("_")[0]
    neighbor = by_token.get("neighbor")
    kind = "not asked" if neighbor is None else _neighbor_kind(neighbor)
    return (f"{word} trapdoor, {props['half']}, "
            f"{'open' if props['open'] == 'true' else 'shut'}, "
            f"{'powered' if props['powered'] == 'true' else 'unpowered'}, neighbor {kind}")


class TrapdoorSpine(NamedTuple):
    """One spine of a trapdoor settle circuit, as :class:`Spine` is, its
    end a trapdoor; and, where its line stands a dust on a top trapdoor, that
    dust (``stood``) and the trapdoor under it (``floor``), else None."""

    lever: tuple
    end: tuple
    lamps: tuple
    cells: dict
    kinds: frozenset
    stood: tuple | None = None
    floor: tuple | None = None


#: One trapdoor settle circuit in this many stands a dust of its first
#: spine's line on a top trapdoor: 64 of the 256.
STOOD_EVERY = 4


def _trapdoor_end(dice: Dice, spine: Spine) -> TrapdoorSpine:
    """``spine`` with a trapdoor drawn for its end lamp -- its block, facing
    and half -- shut and unpowered; its kinds gain ``trapdoor <word>
    <half>``."""
    block = dice.pick(TRAPDOOR_BLOCKS)
    facing = dice.pick(HORIZONTAL)
    half = dice.pick(TRAPDOOR_HALVES)
    cells = {**spine.cells, spine.end: state_text(_trapdoor_of(block, facing, half, False,
                                                            False))}
    word = block.split(":")[1].split("_")[0]
    return TrapdoorSpine(spine.lever, spine.end, spine.lamps, cells,
                         frozenset({*spine.kinds, f"trapdoor {word} {half}"}))


def _line_power(cells: dict, lever, thrown: bool) -> dict:
    """``{cell: power}`` of every dust of ``cells`` once the model settles
    them, the lever at ``lever`` thrown or not."""
    forced = {lever: redstone.worked(_state(cells[lever]))} if thrown else None
    laid = _laid(cells)
    settled = _settled(PlanView.of(laid), laid, forced)
    return {cell: int(state.properties["power"]) for cell, state in settled.items()
            if state.name == WIRE}


def _stand(dice: Dice, circuit_cells: dict, spine: TrapdoorSpine) -> TrapdoorSpine:
    """``spine`` with one dust of its line, at its own height on the stone
    floor, standing on a top trapdoor in place of its stone -- a dust dark
    at rest and lit with the lever thrown, as the model settles the circuit
    with stone there, so its line opens the trapdoor under itself; the
    dust, the trapdoor's block and its facing drawn. Its kinds gain
    ``stood``. Left as it is where no dust of its line is so."""
    z = spine.lever[2]
    rest = _line_power(circuit_cells, spine.lever, False)
    thrown = _line_power(circuit_cells, spine.lever, True)
    candidates = [cell for cell in sorted(rest)
                  if cell[1] == 0 and cell[2] == z and cell[0] > 0
                  and state_text(_state(circuit_cells.get((cell[0], -1, z), AIR))) == STONE
                  and rest[cell] == 0 and thrown.get(cell, 0) > 0]
    if not candidates:
        return spine
    dust = dice.pick(candidates)
    floor = (dust[0], -1, z)
    block = dice.pick(TRAPDOOR_BLOCKS)
    facing = dice.pick(HORIZONTAL)
    cells = {**spine.cells, floor: state_text(_trapdoor_of(block, facing, "top", False,
                                                        False))}
    return spine._replace(cells=cells, kinds=frozenset({*spine.kinds, "stood"}),
                          stood=dust, floor=floor)


def trapdoor_circuit(number: int) -> Circuit:
    """Trapdoor settle circuit ``number``: spine A at ``z = 0``, and one
    time in three spine B at ``z = 6``, as :func:`circuit` lays them, each
    spine's end lamp a trapdoor (:func:`_trapdoor_end`). In one circuit in
    :data:`STOOD_EVERY` spine A's first stage is a run of dust whatever its
    draw says, and one dust of its line stands on a top trapdoor
    (:func:`_stand`)."""
    dice = Dice(SWEEP_IDS["trapdoor_settle"], number)
    stood = number % STOOD_EVERY == 0
    spines = [_trapdoor_end(dice, _spine(dice, 0, -1, first="dust" if stood else None))]
    if dice.below(3) == 0:
        spines.append(_trapdoor_end(dice, _spine(dice, 6, 1)))
    if stood:
        every = {cell: state for spine in spines for cell, state in spine.cells.items()}
        spines[0] = _stand(dice, every, spines[0])
    cells = {}
    for spine in spines:
        cells.update(spine.cells)
    return Circuit(number, tuple(spines), _laid(cells))


def trapdoor_settle_asks(cells: dict) -> tuple:
    """Every cell of :data:`TRAPDOOR_FAMILIES`: its shape update from each
    side and its neighbor update, cell by cell in ``(y, z, x)`` order."""
    asks = []
    for cell in _ordered(cells):
        if _family_word(cells[cell], TRAPDOOR_FAMILIES) is None:
            continue
        at = _where(cell)
        asks.extend(f"shape:{side}{at}" for side in SIDES)
        asks.append(f"neighbor{at}")
    return tuple(asks)


def _load_of(state) -> str:
    """What a trapdoor settle load reads: a lamp ``lit`` or ``dark``, a
    trapdoor ``open`` or ``shut``."""
    props = state.properties
    if "lit" in props:
        return "lit" if props["lit"] == "true" else "dark"
    return "open" if props["open"] == "true" else "shut"


def _trapdoor_twin(state):
    """A trapdoor settle twin's end: a trapdoor with ``powered`` flipped and
    ``open`` left as the signal has it, so the game answers its neighbor
    update by setting ``powered`` alone, which plays no sound."""
    return state.with_properties(powered="false" if state.properties["powered"] == "true"
                                 else "true")


class Unrefused(Exception):
    """The model settled a thrown circuit whose dust stands on a trapdoor its
    line opens, or left a cell that dust feeds judged: nothing is asked."""


def _names(value, door) -> bool:
    """Whether ``value`` is an :class:`~heaton_voxel.craft.redstone.Unknown`
    naming the trapdoor at ``door``, by its cells or in its words."""
    return isinstance(value, redstone.Unknown) and (
        door in value.cells or str(door) in value.reason)


def _fed_by(rest: dict, spine: TrapdoorSpine, thrown) -> list:
    """The cells of :data:`TRAPDOOR_FAMILIES` the stood dust of ``spine``
    feeds: with stone in place of its trapdoor and its lever thrown, every
    one but the dust whose settled state the model gives otherwise with the
    dust gone, in cell order."""
    held = {**rest, spine.floor: _state(STONE)}
    gone = {cell: state for cell, state in held.items() if cell != spine.stood}
    forced = {spine.lever: thrown}
    standing = _settled(PlanView.of(held), held, forced)
    without = _settled(PlanView.of(gone), gone, forced)
    return [cell for cell in sorted(standing)
            if cell != spine.stood and _family_word(standing[cell], TRAPDOOR_FAMILIES)
            and standing[cell] != without.get(cell)]


def _stood_case(number: int, slot: int, spine: TrapdoorSpine, rest: dict) -> Generated:
    """The configuration of a stood spine with its lever thrown, which the
    model must not settle: :class:`Unrefused` unless the settle gives the
    stood dust, and every cell it feeds (:func:`_fed_by`), an
    :class:`~heaton_voxel.craft.redstone.Unknown` naming the trapdoor under
    it. The case asks the game one thing, whether that dust survives over
    the rest with the lever thrown and the trapdoor open, which gate 2 holds
    false; its kind is ``stood``, at a worked configuration's index, with no
    twin and no load read."""
    thrown = redstone.worked(rest[spine.lever])
    found = redstone.settle(PlanView.of(rest), list(rest), forced={spine.lever: thrown})
    fed = _fed_by(rest, spine, thrown)
    judged = [cell for cell in (spine.stood, *fed)
              if not _names(found.states.get(cell), spine.floor)]
    if judged:
        cell = judged[0]
        raise Unrefused(
            f"trapdoor settle circuit {number}: with its lever at {spine.lever} thrown, "
            f"the dust at {spine.stood} stands on the trapdoor at {spine.floor}, which "
            f"its line opens, and the model gives {cell} as "
            f"{found.states.get(cell)!r}, not unknown naming the trapdoor"
            + (f" ({len(judged)} cells so)" if len(judged) > 1 else ""))
    door = rest[spine.floor]
    cells = {**rest, spine.lever: thrown,
             spine.floor: door.with_properties(open="true", powered="true")}
    return Generated("trapdoor_settle", SETTLE_SLOTS * number + 1 + 2 * slot, O,
                     _laid(cells), (f"survives{_where(spine.stood)}",), circuit=number,
                     kind="stood", driver=spine.lever, loads={})


@functools.lru_cache(maxsize=32)
def trapdoor_settle_cases(number: int) -> tuple:
    """Every configuration of trapdoor settle circuit ``number``, as cases,
    as :func:`settle_cases` makes them, each load read ``lit`` or ``dark``,
    ``open`` or ``shut``: at rest, then each spine's lever thrown, and that
    with the spine's end trapdoor's ``powered`` flipped (:func:`_trapdoor_twin`),
    which the game must not find at rest -- but for a stood spine, whose
    thrown configuration the model must not settle, and whose one case asks
    whether its dust survives (:func:`_stood_case`)."""
    made = trapdoor_circuit(number)
    loads = tuple(load for spine in made.spines for load in spine.lamps)

    def read(cells):
        return {load: _load_of(cells[load]) for load in loads}

    rest = _settled(PlanView.of(made.cells), made.cells)
    out = [Generated("trapdoor_settle", SETTLE_SLOTS * number, O, _laid(rest),
                     trapdoor_settle_asks(rest), circuit=number, kind="rest",
                     written=made.cells, loads=read(rest))]
    view = PlanView.of(rest)
    for slot, spine in enumerate(made.spines):
        if spine.stood is not None:
            out.append(_stood_case(number, slot, spine, rest))
            continue
        thrown = redstone.worked(rest[spine.lever])
        active = _settled(view, rest, forced={spine.lever: thrown})
        out.append(Generated("trapdoor_settle", SETTLE_SLOTS * number + 1 + 2 * slot, O,
                             _laid(active), trapdoor_settle_asks(active), circuit=number,
                             kind="worked", driver=spine.lever, loads=read(active)))
        twin = {**active, spine.end: _trapdoor_twin(active[spine.end])}
        out.append(Generated("trapdoor_settle", SETTLE_SLOTS * number + 2 + 2 * slot, O,
                             _laid(twin), trapdoor_settle_asks(twin), circuit=number,
                             kind="twin", driver=spine.lever, lamp=spine.end,
                             loads=read(twin)))
    return tuple(out)


# --------------------------------------------------------------------------
# Every case, by sweep and index
# --------------------------------------------------------------------------


# --------------------------------------------------------------------------
# The lectern and bulb sweeps
# --------------------------------------------------------------------------

#: The classes the three lectern and bulb sweeps add to what they classify
#: their cells by, written out here as the other sweeps' tables are, never
#: read from the model's: the lectern and the waxed copper bulb, which read
#: no signal and stand in tables of the model's own
#: (``redstone.LECTERN_RESTS``, ``redstone.BULB_RESTS``).
GROUP5_FAMILIES = MappingProxyType({"LecternBlock": "lectern",
                                    "CopperBulbBlock": "bulb"})

#: What a ``lectern_settle`` configuration asks of: the six classes of phase
#: 1, the comparator, and the lectern.
LECTERN_FAMILIES = MappingProxyType({**PHASE1_FAMILIES,
                                     "ComparatorBlock": "comparator",
                                     "LecternBlock": "lectern"})

LECTERN = "minecraft:lectern"

#: The books a lectern sweep stores: none (no ``Book`` at all), written
#: books of 1, 2, 3, 8, 14, 15, 16, 17, 30 and 100 pages, and writable ones
#: of 15 and of none, each as ``craft.contents.Book`` writes it.
LECTERN_BOOKS = (("none", 0), ("written", 1), ("written", 2), ("written", 3),
                 ("written", 8), ("written", 14), ("written", 15), ("written", 16),
                 ("written", 17), ("written", 30), ("written", 100),
                 ("writable", 15), ("writable", 0))

#: The books ``lectern_analog`` stores besides :data:`LECTERN_BOOKS`, at
#: the codecs' edges (``WrittenBookContent``, ``WritableBookContent``;
#: javap, 26.3), each ``(kind, pages, edge)``: a written book's ``raw``
#: title of 32 units, which its codec takes, and of 33, which it refuses
#: with no partial, so the game loads no book; a ``filtered`` title of 33,
#: which is dropped; generation 3, and 4 past ``intRange(0, 3)``, whose
#: partial keeps the book; a written book of 150 pages, which its codec
#: takes with no limit; a writable book of 100, 101 and 115 pages, the last
#: two cut to their first 100 by ``sizeLimitedListOf(100)``'s partial (115
#: open at its middle tells 100 from 115); and a writable book of three
#: pages, its first 1,024 units long, taken, and 1,025, left out by
#: ``string(0, 1024)``'s partial, and a first page whose ``filtered`` text
#: alone is 1,025, kept without it -- what ``redstone._book_pages`` says
#: of each, and what a development run of 2026-12-03 found the game load.
LECTERN_EDGES = (("written", 3, "title 32"), ("written", 3, "title 33"),
                 ("written", 3, "filtered title 33"), ("written", 3, "generation 3"),
                 ("written", 3, "generation 4"), ("written", 150, None),
                 ("writable", 100, None), ("writable", 101, None), ("writable", 115, None),
                 ("writable", 3, "page 1024"), ("writable", 3, "page 1025"),
                 ("writable", 3, "filtered page 1025"))

#: Every book ``lectern_analog`` stores, in its order: :data:`LECTERN_BOOKS`
#: with no edge, then :data:`LECTERN_EDGES`.
ANALOG_BOOKS = (*((kind, pages, None) for kind, pages in LECTERN_BOOKS), *LECTERN_EDGES)

#: Where a lectern sweep opens its book: its first page, its second, its
#: middle, its last, one past its last and one before its first -- the two
#: the game's load clamps.
LECTERN_PAGES = ("first", "second", "middle", "last", "past", "before")


def _page_at(slot: str, pages: int) -> int:
    """The ``Page`` a lectern stores at ``slot`` of a book of ``pages``."""
    return {"first": 0, "second": 1, "middle": pages // 2, "last": pages - 1,
            "past": pages, "before": -1}[slot]


def _book_snbt(kind: str, pages: int, edge: str | None = None) -> str:
    """A book as ``craft.contents.Book._tag`` writes it, as SNBT: a written
    book resolved, titled and signed, or a writable one, its pages their
    own numbers; ``edge`` one of :data:`LECTERN_EDGES`' -- a title of
    ``title N`` units, bare or ``filtered``, a ``generation N``, or a first
    page ``page N`` units long."""
    texts = [f'{{raw:"{n}"}}' for n in range(1, pages + 1)]
    title, generation = '{raw:"Book"}', ""
    if edge is not None:
        what, _, units = edge.rpartition(" ")
        if what == "page":
            texts[0] = f'{{raw:"{"p" * int(units)}"}}'
        elif what == "filtered page":
            texts[0] = f'{{filtered:"{"p" * int(units)}",raw:"1"}}'
        elif what == "title":
            title = f'{{raw:"{"t" * int(units)}"}}'
        elif what == "filtered title":
            title = f'{{filtered:"{"t" * int(units)}",raw:"Book"}}'
        elif what == "generation":
            generation = f"generation:{int(units)},"
        else:  # pragma: no cover - the table names no other
            raise ValueError(edge)
    listed = ",".join(texts)
    if kind == "writable":
        return (f'{{components:{{"minecraft:writable_book_content":{{pages:[{listed}]}}}},'
                f'count:1,id:"minecraft:writable_book"}}')
    return (f'{{components:{{"minecraft:written_book_content":{{author:"Heaton Voxel",'
            f'{generation}pages:[{listed}],resolved:1b,title:{title}}}}},count:1,'
            f'id:"minecraft:written_book"}}')


def _lectern_tile(book: tuple, page: int) -> TagCompound:
    """A lectern's block entity holding ``book`` (``(kind, pages)`` or
    ``(kind, pages, edge)``, none for kind ``none``) open at ``page``."""
    kind, pages = book[:2]
    parts = [f'id:"{_type_of(LECTERN)}"', f"Page:{page}"]
    if kind != "none":
        parts.insert(0, f"Book:{_book_snbt(kind, pages, *book[2:])}")
    return parse_snbt("{" + ",".join(parts) + "}")


def _lectern(facing: str, has_book: bool, powered: bool):
    return _state(f"{LECTERN}[facing={facing},has_book={str(has_book).lower()},"
                  f"powered={str(powered).lower()}]")


def lectern_analog_case(index: int, pools: Pools) -> Generated:
    """A lectern alone on stone, its state and its block entity fixed by
    ``index`` in mixed radix -- its page slot (:data:`LECTERN_PAGES`), its
    book (:data:`ANALOG_BOOKS`), ``powered``, ``has_book`` and its
    facing, the page slot fastest -- every case carrying its tile, since the
    grid answers no block entity where the game's level makes a fresh one.
    Asked what a comparator reads of it from each side one can stand on,
    its six shape updates, its neighbor update and its own signals each
    way, weak and strong; never whether it survives, which the model asks
    of the families alone."""
    rest, slot = divmod(index, len(LECTERN_PAGES))
    rest, book = divmod(rest, len(ANALOG_BOOKS))
    rest, powered = divmod(rest, 2)
    facing, has_book = divmod(rest, 2)
    made = ANALOG_BOOKS[book]
    cells = {O: _lectern(HORIZONTAL[facing % len(HORIZONTAL)], bool(has_book),
                         bool(powered)),
             (0, -1, 0): _state(STONE)}
    laid = _laid(cells)
    tiles = {O: _lectern_tile(made, _page_at(LECTERN_PAGES[slot], made[1]))}
    asks = (*(f"analog:{side}" for side in HORIZONTAL),
            *(f"shape:{side}" for side in SIDES), "neighbor",
            *(f"own:{side}" for side in SIDES), *(f"owns:{side}" for side in SIDES))
    return Generated("lectern_analog", index, O, laid, asks, tiles=tiles)


def _lectern_stratum(made: Generated, by_token: dict) -> str:
    """A lectern analog case's stratum: a lectern whose state holds no book,
    by whether it is powered; else its book and where it is open, a book of
    :data:`LECTERN_EDGES` by itself alone."""
    rest, slot = divmod(made.index, len(LECTERN_PAGES))
    rest, book = divmod(rest, len(ANALOG_BOOKS))
    props = made.cells[O].properties
    if props["has_book"] != "true":
        return f"no book in its state, {'powered' if props['powered'] == 'true' else 'unpowered'}"
    kind, pages, edge = ANALOG_BOOKS[book]
    held = "no book" if kind == "none" else f"{kind} {pages}"
    if book >= len(LECTERN_BOOKS):
        return held if edge is None else f"{held}, {edge}"
    return f"{held}, page {LECTERN_PAGES[slot]}"


#: The blocks a bulb update case draws beside its bulb: dust, a lever, a
#: block of redstone, a torch and a repeater, each any of its states.
BULB_BESIDE_BLOCKS = (WIRE, "minecraft:lever", REDSTONE_BLOCK, "minecraft:redstone_torch",
                      "minecraft:redstone_wall_torch", "minecraft:repeater")

#: The four waxed bulbs, by their own class ``CopperBulbBlock``.
WAXED_BULBS = ("minecraft:waxed_copper_bulb", "minecraft:waxed_exposed_copper_bulb",
               "minecraft:waxed_weathered_copper_bulb",
               "minecraft:waxed_oxidized_copper_bulb")

#: A bulb's ``(lit, powered)`` in the four cases of a neighborhood, by
#: ``index % 4``.
BULB_POSES = ((False, False), (False, True), (True, False), (True, True))

#: What a run prints of the bulb update sweep's neighbor updates, none of
#: which it asks: ``CopperBulbBlock.neighborChanged`` and ``onPlace`` act
#: only where the level is a ``ServerLevel`` (javap, 26.3), which the grid
#: is not, so the grid's answer would be no change whatever the bulb, and a
#: rising signal's flip plays a sound through ``level.getRandom()``, which
#: the grid refuses as a read. The rule reads ``hasNeighborSignal`` alone,
#: which every case asks of its center.
BULB_UNASKED = ("bulb_update: {cases} cases, no neighbor update asked: "
                "CopperBulbBlock.neighborChanged acts only on a ServerLevel, which the "
                "grid is not; its one read, hasNeighborSignal, is asked at every center. "
                "{rising} of the cases rise (stored unpowered, a signal now) and would "
                "flip, {falling} fall and would only clear powered, {resting} rest")


#: The blocks a quiet bulb neighborhood stands beside its bulb, none a
#: signal source: stone, which a source past it may power, glass and air.
BULB_QUIET_BLOCKS = (STONE, GLASS, AIR)

#: How many times in a hundred a quiet neighborhood -- every odd one --
#: puts one of :data:`BULB_QUIET_BLOCKS` beside its bulb rather than drawing
#: as the others do, so that a fair share of the sweep finds its bulb
#: unpowered and the falling pose is drawn as often as the rising one.
BULB_QUIET = 85


def _bulb_beside(dice: Dice) -> BlockState:
    return dice.pick(every_state(dice.pick(BULB_BESIDE_BLOCKS)))


def bulb_update_case(index: int, pools: Pools) -> Generated:
    """A waxed copper bulb at the center of a ball of radius 2: the
    neighborhood ``index // 4`` drawn as a sensor update ball is, each of
    its six neighbors from :data:`BULB_BESIDE_BLOCKS` 60 times in a hundred
    and from the signal pool otherwise, the rest of the ball from the
    signal pool (:func:`_sensor_draw`) -- but in every odd neighborhood each
    neighbor is first, :data:`BULB_QUIET` times in a hundred, one of
    :data:`BULB_QUIET_BLOCKS`, which gives no signal; the bulb's block
    drawn with it, in
    each of :data:`BULB_POSES` by ``index % 4``. Asked of the center its
    six shape updates, ``hasNeighborSignal`` and what a
    comparator reads of it from each side one can stand on; never its
    neighbor update (:data:`BULB_UNASKED`). Every block that holds a block
    entity is given its tile."""
    neighborhood, pose = divmod(index, len(BULB_POSES))
    dice = Dice(SWEEP_IDS["bulb_update"], neighborhood)
    block = dice.pick(WAXED_BULBS)
    lit, powered = BULB_POSES[pose]
    cells = {O: _state(f"{block}[lit={str(lit).lower()},powered={str(powered).lower()}]")}
    quiet = neighborhood % 2 == 1
    for side in SIDES:
        if quiet and dice.below(100) < BULB_QUIET:
            cells[STEP[side]] = _state(dice.pick(BULB_QUIET_BLOCKS))
        elif dice.below(100) < SENSOR_BESIDE:
            cells[STEP[side]] = _bulb_beside(dice)
        else:
            cells[STEP[side]] = _sensor_draw(dice, pools, far=False)
    for offset in BALL2:
        if offset not in cells:
            cells[offset] = _sensor_draw(dice, pools, far=sum(map(abs, offset)) == 2)
    laid = _laid(cells)
    tiles = _tiles_for(dice, pools, laid, {}, fill=False) or None
    asks = (*(f"shape:{side}" for side in SIDES), "has",
            *(f"analog:{side}" for side in HORIZONTAL))
    return Generated("bulb_update", index, O, laid, asks, tiles=tiles)


def bulb_poses(updates) -> dict:
    """How many bulb update cases the model says rise, fall and rest:
    ``{"rising": n, "falling": n, "resting": n, "unknown": n}``."""
    found = {"rising": 0, "falling": 0, "resting": 0, "unknown": 0}
    for made in updates:
        signal = redstone.powered(PlanView.of(made.cells, block_entities=made.tiles), O)
        stored = made.cells[O].properties["powered"] == "true"
        if isinstance(signal, redstone.Unknown):
            found["unknown"] += 1
        elif signal == stored:
            found["resting"] += 1
        else:
            found["rising" if signal else "falling"] += 1
    return found


def _bulb_stratum(made: Generated, by_token: dict) -> str:
    """A bulb update case's stratum: its ``lit``, its ``powered`` and
    whether the game finds it powered."""
    props = made.cells[O].properties
    return (f"{'lit' if props['lit'] == 'true' else 'unlit'}, "
            f"{'powered' if props['powered'] == 'true' else 'unpowered'}, "
            f"has {by_token['has']}")


class LecternLine(NamedTuple):
    """How a lectern of a settle circuit is read: its cell, the comparator
    that reads it and whether a conductor stands between them."""

    lectern: tuple
    reader: tuple
    through: bool


def _reading(dice: Dice, cells: dict, tiles: dict, lectern, conductor, reader,
             facing: str, kinds: set, word: str) -> None:
    """A lectern at ``lectern`` read by a comparator at ``reader`` facing
    ``facing`` (its input side), through a block of stone at ``conductor``
    one time in three (the lectern then one cell further, at ``lectern``,
    else at ``conductor``), the lectern holding a drawn book open at a drawn
    page, ``has_book`` false one time in eight."""
    book = LECTERN_BOOKS[1 + dice.below(len(LECTERN_BOOKS) - 1)]
    page = _page_at(dice.pick(LECTERN_PAGES), book[1])
    has_book = dice.below(8) != 0
    through = dice.below(3) == 0
    at = lectern if through else conductor
    if through:
        cells[conductor] = STONE
        kinds.add(f"{word} through stone")
    else:
        kinds.add(f"{word} direct")
    if not has_book:
        kinds.add(f"{word} no book in its state")
    cells[at] = _lectern(dice.pick(HORIZONTAL), has_book, False)
    tiles[at] = _lectern_tile(book, page)
    cells[reader] = _comparator(facing)
    return at


def lectern_circuit(number: int):
    """Lectern settle circuit ``number``: two lecterns read by comparators
    into a subtracting core, the lock's. Lectern A, read at ``x = 1`` facing
    west, feeds a line east along ``z = 0`` -- one to three stages of dust
    (one to five) or a relay, a repeater turned round one time in four --
    into the core comparator's rear, its mode compare or subtract, a lamp
    past it; lectern B, read facing south at ``z = 3`` under the core's
    column, feeds north through a relay or a dust, turned round one time in
    four, and a dust into the core's south side. Every block stands on
    stone. ``(Circuit, tiles)``, the comparators' tiles at an output of 0,
    as the grammar writes them."""
    dice = Dice(SWEEP_IDS["lectern_settle"], number)
    cells: dict = {}
    tiles: dict = {}
    kinds: set = set()
    a = _reading(dice, cells, tiles, (-1, 0, 0), (0, 0, 0), (1, 0, 0), "west", kinds,
                 "lectern A")
    x = 2
    for _stage in range(1 + dice.below(3)):
        roll = dice.below(8)
        if roll < 5:
            length = 1 + dice.below(5)
            for step in range(length):
                cells[(x + step, 0, 0)] = _dust(0)
            x += length
            kinds.add("line dust")
        elif roll < 7:
            cells[(x, 0, 0)] = _repeater("west", delay=1 + dice.below(4))
            x += 1
            kinds.add("line relay")
        else:
            cells[(x, 0, 0)] = _repeater("east")
            x += 1
            kinds.add("line relay turned round")
    mode = dice.pick(("compare", "subtract"))
    core = (x, 0, 0)
    cells[core] = _comparator("west", mode)
    kinds.add(f"core {mode}")
    lamp = (x + 1, 0, 0)
    cells[lamp] = LAMP
    _reading(dice, cells, tiles, (x, 0, 5), (x, 0, 4), (x, 0, 3), "south", kinds,
             "lectern B")
    roll = dice.below(4)
    if roll == 0:
        cells[(x, 0, 2)] = _repeater("north")
        kinds.add("side relay turned round")
    elif roll == 1:
        cells[(x, 0, 2)] = _repeater("south", delay=1 + dice.below(4))
        kinds.add("side relay")
    else:
        cells[(x, 0, 2)] = _dust(0)
        kinds.add("side dust")
    cells[(x, 0, 1)] = _dust(0)
    laid = _laid(_floored(cells))
    for cell in _ordered(laid):
        if laid[cell].name == COMPARATOR:
            tiles[cell] = _tile(_type_of(COMPARATOR), OutputSignal=0)
    spine = Spine(a, lamp, (lamp,), laid, frozenset(kinds))
    ordered = {cell: tiles[cell] for cell in _ordered(tiles)}
    return Circuit(number, (spine,), laid), ordered


def lectern_settle_asks(cells: dict) -> tuple:
    """Every cell of :data:`LECTERN_FAMILIES`: its shape update from each
    side and its neighbor update, and a comparator's tick, cell by cell in
    ``(y, z, x)`` order."""
    asks = []
    for cell in _ordered(cells):
        word = _family_word(cells[cell], LECTERN_FAMILIES)
        if word is None:
            continue
        at = _where(cell)
        asks.extend(f"shape:{side}{at}" for side in SIDES)
        asks.append(f"neighbor{at}")
        if word == "comparator":
            asks.append(f"tick{at}")
    return tuple(asks)


@functools.lru_cache(maxsize=32)
def lectern_settle_cases(number: int) -> tuple:
    """Every configuration of lectern settle circuit ``number``, as cases:
    at rest, the model's settle of the circuit as written; lectern A held
    powered, as a page turned leaves it for two ticks, settled again from
    rest (the game holds it there, no update clearing it); and that with
    the end lamp flipped, which the game must not find at rest -- each with
    the tiles its comparators settle to (:func:`_settled_items`)."""
    made, tiles = lectern_circuit(number)
    spine = made.spines[0]
    view = PlanView.of(made.cells, block_entities=tiles)
    rest, rest_tiles = _settled_items(view, made.cells, tiles)
    out = [Generated("lectern_settle", SETTLE_SLOTS * number, O, _laid(rest),
                     lectern_settle_asks(rest), circuit=number, kind="rest",
                     written=made.cells, loads=_readings(rest, spine.lamps),
                     tiles=rest_tiles)]
    view = PlanView.of(rest, block_entities=rest_tiles)
    lectern = rest[spine.lever]
    turned = lectern.with_properties(powered="true")
    active, active_tiles = _settled_items(view, rest, rest_tiles,
                                          forced={spine.lever: turned})
    out.append(Generated("lectern_settle", SETTLE_SLOTS * number + 1, O, _laid(active),
                         lectern_settle_asks(active), circuit=number, kind="worked",
                         driver=spine.lever, loads=_readings(active, spine.lamps),
                         tiles=active_tiles))
    twin = {**active, spine.end: _flipped(active[spine.end])}
    out.append(Generated("lectern_settle", SETTLE_SLOTS * number + 2, O, _laid(twin),
                         lectern_settle_asks(twin), circuit=number, kind="twin",
                         driver=spine.lever, lamp=spine.end,
                         loads=_readings(twin, spine.lamps), tiles=active_tiles))
    return tuple(out)


# --------------------------------------------------------------------------
# The note block sweeps
# --------------------------------------------------------------------------

#: The class the two note block sweeps add to what they classify their
#: cells by, written out here as the other sweeps' tables are, never read
#: from the model's: the note block, which reads a signal and gives none,
#: a conductor all the same.
GROUP8_FAMILIES = MappingProxyType({"NoteBlock": "note"})

#: What a ``note_settle`` configuration asks of: the six classes of phase
#: 1, whose blocks its line lays, and the note block.
NOTE_FAMILIES = MappingProxyType({**PHASE1_FAMILIES, **GROUP8_FAMILIES})

NOTE = "minecraft:note_block"

#: One block of each instrument a note block takes from the block under it
#: (``NoteBlock.setInstrument``; javap, 26.4), in the design's order: the
#: twenty that do not work above a note block, each read by
#: ``block_facts.instrument_of`` -- dirt harp, stone basedrum, oak planks
#: bass, sand snare, glass hat, gold bell, clay flute, packed ice chime,
#: white wool guitar, bone block xylophone, iron iron_xylophone, soul sand
#: cow_bell, pumpkin didgeridoo, emerald bit, hay banjo, glowstone pling,
#: and the four waxed coppers the four trumpets.
NOTE_UNDER = ("minecraft:dirt", "minecraft:stone", "minecraft:oak_planks",
              "minecraft:sand", "minecraft:glass", "minecraft:gold_block",
              "minecraft:clay", "minecraft:packed_ice", "minecraft:white_wool",
              "minecraft:bone_block", "minecraft:iron_block", "minecraft:soul_sand",
              "minecraft:pumpkin", "minecraft:emerald_block", "minecraft:hay_block",
              "minecraft:glowstone", "minecraft:waxed_copper_block",
              "minecraft:waxed_exposed_copper", "minecraft:waxed_weathered_copper",
              "minecraft:waxed_oxidized_copper")

#: The seven heads, each a block whose instrument works above a note block
#: (``worksAboveNoteBlock``): over one, it gives the note block its own;
#: under one, the harp.
NOTE_HEADS = ("minecraft:skeleton_skull", "minecraft:wither_skeleton_skull",
              "minecraft:zombie_head", "minecraft:creeper_head", "minecraft:dragon_head",
              "minecraft:piglin_head", "minecraft:player_head")

#: The blocks a note settle circuit stands over a note block besides air
#: and a head: none gives an instrument from above.
NOTE_LIDS = (STONE, GLASS, "minecraft:white_wool", "minecraft:oak_planks")

#: A note update case's ``(powered, tuned)`` by ``index % 4``: its
#: ``powered`` stored false or true, its ``instrument`` the one the blocks
#: above and below give it or another.
NOTE_POSES = ((False, True), (True, True), (False, False), (True, False))

#: What stands over a note update case's note block, by weight: air, a
#: head, a block of :data:`NOTE_UNDER`, or a cell of the signal pool.
NOTE_OVER = (("air", 35), ("head", 25), ("block", 20), ("pool", 20))
#: What stands under it, by weight: a block of :data:`NOTE_UNDER`, a head,
#: air, or a cell of the signal pool.
NOTE_BELOW = (("block", 55), ("head", 15), ("air", 10), ("pool", 20))

#: How many times in a hundred a quiet note neighborhood -- every odd one --
#: puts one of :data:`BULB_QUIET_BLOCKS` beside its note block on each of
#: its four sides rather than drawing as the others do, as a quiet bulb
#: neighborhood does, so that its note block rests unpowered in a fair share
#: of the sweep as well as powered.
NOTE_QUIET = 85

#: What a run prints of the note update sweep's neighbor updates: asked
#: only where the model reads the note block at rest, its stored
#: ``powered`` what reaches it. Where it is not, ``NoteBlock.neighborChanged``
#: (javap, 26.4, 0-59) writes ``powered`` through ``Level.setBlockAndUpdate``,
#: which the grid does not answer, and a rise whose stored instrument is a
#: head's, or under air, sounds the note first (``playNote`` 0-37: the
#: stored ``instrument``'s ``worksAboveNoteBlock``, else the cell over it
#: ``isAir``), through ``Level.blockEvent``, which the grid refuses a line
#: earlier; so neither is asked, and the write is held by the premises and
#: by the ``notes`` family's game run.
NOTE_UNASKED = ("note_update: {cases} cases, {resting} asked their neighbor update, "
                "where the model reads them at rest; {rising} rise and {falling} fall, "
                "left unasked: NoteBlock.neighborChanged writes powered through "
                "Level.setBlockAndUpdate, which the grid does not answer, and a rise "
                "whose stored instrument is a head's, or under air, is refused a line "
                "earlier, at blockEvent; held by "
                "the premises and by the notes game run")

#: The share of a ``powered`` pose's cells a note update sweep must find at
#: rest, below which a run refuses (:func:`note_faults`): a quarter of that
#: pose's own cells, 512 of the 2,048 each, not of the whole sweep -- half the
#: sweep always rests, so a quarter of every cell would ask the two poses to
#: rest exactly half and half.
NOTE_REST_SHARE = 4


def _given_instrument(over, under) -> str:
    """The instrument the blocks over and under a note block give it, read
    from the generated facts as ``NoteBlock.setInstrument`` reads them
    (javap, 26.4, 0-81): the block over it's where that works above a note
    block (a head), else the block under it's, or the harp where that one
    works above. A cell that is None is air. Written here, not read from
    the model, so the cases a sweep draws do not move with the model."""
    over = _state(AIR) if over is None else over
    under = _state(AIR) if under is None else under
    if works_above_note_block(over.name):
        return instrument_of(over.name)
    if works_above_note_block(under.name):
        return "harp"
    return instrument_of(under.name)


def _note(instrument: str, note: int, powered: bool) -> BlockState:
    return _state(f"{NOTE}[instrument={instrument},note={note},"
                  f"powered={str(powered).lower()}]")


def _note_cell(dice: Dice, pools: Pools, weights) -> BlockState:
    """The cell over or under a note update case's note block, by
    ``weights`` (:data:`NOTE_OVER` or :data:`NOTE_BELOW`)."""
    kind = weights[dice.weighted([weight for _kind, weight in weights])][0]
    if kind == "air":
        return _state(AIR)
    if kind == "head":
        return dice.pick(every_state(dice.pick(NOTE_HEADS)))
    if kind == "block":
        return dice.pick(every_state(dice.pick(NOTE_UNDER)))
    return _sensor_draw(dice, pools, far=False)


def _note_rests(cells: dict, tiles) -> bool | None:
    """Whether the model reads the note block at the center of ``cells`` at
    rest: what reaches it (``redstone.powered``) its stored ``powered``.
    None where the model cannot say."""
    signal = redstone.powered(PlanView.of(cells, block_entities=tiles), O)
    if isinstance(signal, redstone.Unknown):
        return None
    return signal == (cells[O].properties["powered"] == "true")


def note_update_case(index: int, pools: Pools) -> Generated:
    """A note block at the center of a ball of radius 2: the neighborhood
    ``index // 4`` drawn as a bulb update ball is, its four horizontal
    neighbors from :data:`BULB_BESIDE_BLOCKS` 60 times in a hundred and from
    the signal pool otherwise -- in every odd neighborhood each first,
    :data:`NOTE_QUIET` times in a hundred, one of :data:`BULB_QUIET_BLOCKS`
    -- the cell over it by :data:`NOTE_OVER` and the cell under it by
    :data:`NOTE_BELOW`, the rest of the ball from the signal pool; its
    ``note`` drawn, and in each of :data:`NOTE_POSES` by ``index % 4``: its
    ``powered``, and its ``instrument`` the one the blocks above and below
    give it (:func:`_given_instrument`) or another drawn. Asked of the
    center its six shape updates and ``hasNeighborSignal`` at every cell,
    and its neighbor update only where the model reads it at rest
    (:func:`_note_rests`): the grid answers no other (:data:`NOTE_UNASKED`).
    Every block that holds a block entity -- a head's skull among them --
    is given its bare tile."""
    neighborhood, pose = divmod(index, len(NOTE_POSES))
    dice = Dice(SWEEP_IDS["note_update"], neighborhood)
    powered, tuned = NOTE_POSES[pose]
    note = dice.below(25)
    over = _note_cell(dice, pools, NOTE_OVER)
    under = _note_cell(dice, pools, NOTE_BELOW)
    cells = {STEP["up"]: over, STEP["down"]: under}
    quiet = neighborhood % 2 == 1
    for side in HORIZONTAL:
        if quiet and dice.below(100) < NOTE_QUIET:
            cells[STEP[side]] = _state(dice.pick(BULB_QUIET_BLOCKS))
        elif dice.below(100) < SENSOR_BESIDE:
            cells[STEP[side]] = _bulb_beside(dice)
        else:
            cells[STEP[side]] = _sensor_draw(dice, pools, far=False)
    for offset in BALL2:
        if offset != O and offset not in cells:
            cells[offset] = _sensor_draw(dice, pools, far=sum(map(abs, offset)) == 2)
    given = _given_instrument(over, under)
    stale = dice.pick(tuple(value for value in properties_of(NOTE)["instrument"]
                            if value != given))
    cells[O] = _note(given if tuned else stale, note, powered)
    laid = _laid(cells)
    tiles = _tiles_for(dice, pools, laid, {}, fill=False) or None
    asks = [*(f"shape:{side}" for side in SIDES), "has"]
    if _note_rests(laid, tiles):
        asks.append("neighbor")
    return Generated("note_update", index, O, laid, tuple(asks), tiles=tiles)


def note_poses(updates) -> dict:
    """How many note update cases the model reads at rest, rising and
    falling: ``{"resting": n, "rising": n, "falling": n, "unknown": n}``."""
    found = {"resting": 0, "rising": 0, "falling": 0, "unknown": 0}
    for made in updates:
        signal = redstone.powered(PlanView.of(made.cells, block_entities=made.tiles), O)
        stored = made.cells[O].properties["powered"] == "true"
        if isinstance(signal, redstone.Unknown):
            found["unknown"] += 1
        elif signal == stored:
            found["resting"] += 1
        else:
            found["rising" if signal else "falling"] += 1
    return found


def note_faults(updates) -> list:
    """What is wrong with a note update sweep's draw, one line each, which
    refuses a run before the game is asked: a case whose center the model
    cannot read; a case asking its neighbor update where the model reads it
    changing, or not asking it where the model reads it at rest; the
    rising, falling and resting counts (:func:`note_poses`) not summing to
    the cases, or not matching the draw -- every rise stored unpowered,
    every fall stored powered, the two ``powered`` poses half the cases
    each; and either pose found at rest in fewer than a quarter of that
    pose's own cells (:data:`NOTE_REST_SHARE`)."""
    faults = []
    stored = {False: 0, True: 0}
    resting = {False: 0, True: 0}
    counted = {"resting": 0, "rising": 0, "falling": 0, "unknown": 0}
    for made in updates:
        pose = made.cells[O].properties["powered"] == "true"
        stored[pose] += 1
        rests = _note_rests(made.cells, made.tiles)
        if rests is None:
            counted["unknown"] += 1
            faults.append(f"note_update {made.index}: the model cannot say whether its "
                          f"note block is powered")
            continue
        if rests:
            counted["resting"] += 1
            resting[pose] += 1
        else:
            counted["falling" if pose else "rising"] += 1
        if rests != ("neighbor" in made.asks):
            faults.append(
                f"note_update {made.index}: its neighbor update is "
                f"{'asked' if 'neighbor' in made.asks else 'left unasked'}, where the "
                f"model reads it {'at rest' if rests else 'changing'}")
    if counted != note_poses(updates):
        faults.append(f"note_update: the poses counted case by case, {counted}, are not "
                      f"the poses note_poses counts, {note_poses(updates)}")
    if sum(counted.values()) != len(updates):
        faults.append(f"note_update: {sum(counted.values())} poses counted of "
                      f"{len(updates)} cases")
    if stored[False] != stored[True]:
        faults.append(f"note_update: {stored[False]} cases stored unpowered and "
                      f"{stored[True]} powered, where the draw stores each in half")
    for pose, word in ((False, "unpowered"), (True, "powered")):
        if resting[pose] * NOTE_REST_SHARE < stored[pose]:
            faults.append(f"note_update: {resting[pose]} of its {stored[pose]} cases "
                          f"stored {word} rest, fewer than a quarter of them")
    return faults


def _note_stratum(made: Generated, by_token: dict) -> str:
    """A note update case's stratum: its ``powered``, whether a shape update
    from below leaves its instrument, whether the game finds it powered,
    and what stands over it and under it."""
    props = made.cells[O].properties

    def kind(cell) -> str:
        state = made.cells.get(cell)
        if state is None:
            return "air"
        return "a head" if works_above_note_block(state.name) else "a block"

    return (f"{'powered' if props['powered'] == 'true' else 'unpowered'}, instrument "
            f"{'as given' if by_token['shape:down'] == 'same' else 'stale'}, "
            f"has {by_token['has']}, over it {kind(STEP['up'])}, under it "
            f"{kind(STEP['down'])}")


def _station(dice: Dice, cells: dict, tiles: dict, cell, kinds: set, word: str) -> None:
    """A note block at ``cell`` of a note settle circuit, unpowered, its
    ``note`` drawn: under it a block of :data:`NOTE_UNDER` or, one time in
    seven, a head; over it air, a head or a block of :data:`NOTE_LIDS`; its
    ``instrument`` the one they give it (:func:`_given_instrument`). A head
    is given its bare tile. ``kinds`` gains what stands under it and over
    it."""
    x, y, z = cell
    if dice.below(7) == 0:
        under = dice.pick(every_state(dice.pick(NOTE_HEADS)))
        kinds.add("under a head")
    else:
        under = _state(dice.pick(NOTE_UNDER))
        kinds.add(f"under {instrument_of(under.name)}")
    roll = dice.below(20)
    if roll < 8:
        over = None
        kinds.add(f"{word} under air")
    elif roll < 13:
        over = dice.pick(every_state(dice.pick(NOTE_HEADS)))
        kinds.add(f"{word} under a head")
    else:
        over = _state(dice.pick(NOTE_LIDS))
        kinds.add(f"{word} under a block")
    cells[(x, y - 1, z)] = under
    if over is not None:
        cells[(x, y + 1, z)] = over
    for at, state in (((x, y - 1, z), under), ((x, y + 1, z), over)):
        if state is not None and block_entity_of(state.name) is not None:
            tiles[at] = _tile(_type_of(state.name))
    cells[cell] = _note(_given_instrument(over, under), dice.below(25), False)


def note_circuit(number: int):
    """Note settle circuit ``number``, one line east along ``z = 0``: a
    floor lever at ``x = 0``, none to three dust, a repeater facing the line's
    way into a note block (:func:`_station`), which it powers strongly; a
    second note block beside that one, north or south, which reads it; a
    repeater behind the first reading it -- turned round one time in five,
    so the lamp past it is never lit -- and a lamp. Every block stands on
    stone but a note block, which stands on what gives its instrument.
    ``(Circuit, tiles)``: each head's bare tile, or none."""
    dice = Dice(SWEEP_IDS["note_settle"], number)
    cells: dict = {(0, 0, 0): LEVER_OFF}
    tiles: dict = {}
    kinds: set = set()
    x = 1
    run = dice.below(4)
    for step in range(run):
        cells[(x + step, 0, 0)] = _dust(0)
    x += run
    kinds.add("dust before" if run else "lever beside")
    delay = 1 + dice.below(4)
    cells[(x, 0, 0)] = _repeater("west", delay=delay)
    kinds.add(f"relay {delay}")
    x += 1
    _station(dice, cells, tiles, (x, 0, 0), kinds, "note")
    _station(dice, cells, tiles, (x, 0, dice.pick((-1, 1))), kinds, "beside")
    if dice.below(5) == 0:
        cells[(x + 1, 0, 0)] = _repeater("east")
        kinds.add("behind turned round")
    else:
        cells[(x + 1, 0, 0)] = _repeater("west", delay=1 + dice.below(4))
        kinds.add("behind")
    lamp = (x + 2, 0, 0)
    cells[lamp] = LAMP
    laid = _laid(_floored(cells))
    spine = Spine((0, 0, 0), lamp, (lamp,), laid, frozenset(kinds))
    ordered = {cell: tiles[cell] for cell in _ordered(tiles)}
    return Circuit(number, (spine,), laid), ordered


def note_settle_asks(cells: dict) -> tuple:
    """Every cell of :data:`NOTE_FAMILIES`: its shape update from each side
    and its neighbor update, cell by cell in ``(y, z, x)`` order."""
    asks = []
    for cell in _ordered(cells):
        if _family_word(cells[cell], NOTE_FAMILIES) is None:
            continue
        at = _where(cell)
        asks.extend(f"shape:{side}{at}" for side in SIDES)
        asks.append(f"neighbor{at}")
    return tuple(asks)


@functools.lru_cache(maxsize=32)
def note_settle_cases(number: int) -> tuple:
    """Every configuration of note settle circuit ``number``, as cases, as
    :func:`settle_cases` makes them: at rest, the model's settle of the
    circuit as written; its lever thrown and settled again from rest, each
    note block powered or not as the settle leaves it, at rest; and that
    with the end lamp flipped, which the game must not find at rest -- the
    lamp, never a note block, since a note block flipped away from rest is
    a changing pose the grid does not answer."""
    made, tiles = note_circuit(number)
    spine = made.spines[0]
    tiles = tiles or None
    rest = _settled(PlanView.of(made.cells, block_entities=tiles), made.cells)
    out = [Generated("note_settle", SETTLE_SLOTS * number, O, _laid(rest),
                     note_settle_asks(rest), circuit=number, kind="rest",
                     written=made.cells, loads=_readings(rest, spine.lamps), tiles=tiles)]
    view = PlanView.of(rest, block_entities=tiles)
    thrown = redstone.worked(rest[spine.lever])
    active = _settled(view, rest, forced={spine.lever: thrown})
    out.append(Generated("note_settle", SETTLE_SLOTS * number + 1, O, _laid(active),
                         note_settle_asks(active), circuit=number, kind="worked",
                         driver=spine.lever, loads=_readings(active, spine.lamps),
                         tiles=tiles))
    twin = {**active, spine.end: _flipped(active[spine.end])}
    out.append(Generated("note_settle", SETTLE_SLOTS * number + 2, O, _laid(twin),
                         note_settle_asks(twin), circuit=number, kind="twin",
                         driver=spine.lever, lamp=spine.end,
                         loads=_readings(twin, spine.lamps), tiles=tiles))
    return tuple(out)


def case(sweep: str, index: int, pools: Pools | None = None):
    """The case ``index`` of ``sweep``, made again from its index and the
    pools (:func:`make_pools`' where none are given): a :class:`Generated`,
    or None for a settle slot its circuit leaves empty."""
    pools = make_pools() if pools is None else pools
    if sweep == "hand":
        return hand_cases()[index]
    if sweep == "hand_items":
        return hand_item_cases()[index]
    if sweep in _DRAWN:
        return _DRAWN[sweep](index, pools)
    if sweep in SETTLE_SWEEPS:
        for made in _CONFIGURATIONS[sweep](index // SETTLE_SLOTS):
            if made.index == index:
                return made
        return None
    raise SystemExit(f"no sweep {sweep}")


# --------------------------------------------------------------------------
# The rails: the three sweeps of the later track's tenth group
# --------------------------------------------------------------------------

#: The two classes the rail sweeps add to what they classify their cells
#: by, written out here as the other sweeps' tables are, never read from
#: the model's: ``PoweredRailBlock``, the powered and the activator rail,
#: and ``RailBlock``, the plain rail. A rail gives no signal and conducts
#: none; a powered one reads its neighbors and the rails of its own block
#: in line.
GROUP10_FAMILIES = MappingProxyType({"PoweredRailBlock": "powered rail",
                                     "RailBlock": "rail"})

POWERED_RAIL = "minecraft:powered_rail"
ACTIVATOR_RAIL = "minecraft:activator_rail"
PLAIN_RAIL = "minecraft:rail"
DETECTOR_RAIL = "minecraft:detector_rail"

#: The two blocks a rail update case stands at its center and a rail settle
#: circuit lays its run of: the powered rail and the activator rail, one
#: class, each chaining through rails of its own block alone.
RAIL_BLOCKS = (POWERED_RAIL, ACTIVATOR_RAIL)

#: The four rail blocks, every state of which ``rail_turn`` asks.
RAIL_TURN_BLOCKS = (PLAIN_RAIL, POWERED_RAIL, ACTIVATOR_RAIL, DETECTOR_RAIL)

#: The six straight shapes, which the powered and the activator rail take
#: (``RailShape``, ``SHAPE_STRAIGHT``).
RAIL_SHAPES = ("north_south", "east_west", "ascending_east", "ascending_west",
               "ascending_north", "ascending_south")

#: ``findPoweredRailSignal``'s step for each straight shape (javap, 26.4,
#: 51-229), written out here apart from the model's table, so that what the
#: sweep draws is not read off what it tests: ``(forward, back)``, each
#: ``(dx, dy, dz, flat)`` -- the cell the walk looks at, and whether it
#: looks at the cell under that one too -- and the line it tests the rail
#: there against.
RAIL_LOOKS = MappingProxyType({
    "north_south": (((0, 0, 1, True), (0, 0, -1, True)), "north_south"),
    "east_west": (((-1, 0, 0, True), (1, 0, 0, True)), "east_west"),
    "ascending_east": (((-1, 0, 0, True), (1, 1, 0, False)), "east_west"),
    "ascending_west": (((-1, 1, 0, False), (1, 0, 0, True)), "east_west"),
    "ascending_north": (((0, 0, 1, True), (0, 1, -1, False)), "north_south"),
    "ascending_south": (((0, 1, 1, False), (0, 0, -1, True)), "north_south"),
})

#: The shapes lying along each line and across it
#: (``isSameRailWithPower``, javap, 26.4, 31-98): flat, and climbing
#: either way.
RAIL_ALONG = MappingProxyType({
    "east_west": ("east_west", "ascending_east", "ascending_west"),
    "north_south": ("north_south", "ascending_north", "ascending_south"),
})
RAIL_ACROSS = MappingProxyType({
    "east_west": RAIL_ALONG["north_south"],
    "north_south": RAIL_ALONG["east_west"],
})

#: Each slope's climb, as a step: ``shouldBeRemoved`` (javap, 26.4, 13-129)
#: wants a rigid top on that side as well as under the rail.
RAIL_CLIMBS = MappingProxyType({
    "ascending_east": (1, 0, 0), "ascending_west": (-1, 0, 0),
    "ascending_north": (0, 0, -1), "ascending_south": (0, 0, 1),
})

#: What a rail update case's center stands on, by weight: stone, a block of
#: redstone (a booster on redstone, its own neighbor signal), glass, or a
#: cell of the signal pool, which may hold it up or not.
RAIL_FOOTING = (("stone", 60), ("redstone block", 10), ("glass", 20), ("pool", 10))
#: What stands on a slope's climbing side, by the same words.
RAIL_CLIMB_SIDE = (("stone", 65), ("redstone block", 10), ("glass", 15), ("pool", 10))
#: What a rail drawn round the center stands on: stone, glass or a block of
#: redstone, which gives it a signal of its own.
RAIL_UNDER = ((STONE, 55), (GLASS, 25), (REDSTONE_BLOCK, 20))

#: What a rail update case's center chain finds at each cell it looks at,
#: by weight: a rail of the center's block along its line, one lying
#: across it, a rail of the other block along it, a plain rail along it, a
#: rail of the center's block a level down (on the flat, where the walk
#: looks under its step too), air, or a cell of the signal pool.
RAIL_LOOK_KINDS = (("line", 30), ("across", 14), ("other", 10), ("plain", 6),
                   ("below", 10), ("air", 15), ("pool", 15))

#: How many times in a hundred a rail drawn round the center is stored
#: powered, and how many times in a hundred one with nothing under it of
#: its own is given a signal source beyond it or the line carried one rail
#: further.
RAIL_POWERED = 70
RAIL_SOURCE = 25
RAIL_DEEPER = 20

#: The blocks a quiet rail neighborhood -- every one whose
#: ``neighborhood // 12`` is odd, so that each block and shape has quiet
#: ones -- fills the rest of its ball with, :data:`RAIL_QUIET` times in a
#: hundred, rather than drawing from the signal pool: none a signal source,
#: so that a fair share of the sweep finds its center unpowered and at rest.
RAIL_QUIET_BLOCKS = (STONE, GLASS, AIR)
RAIL_QUIET = 85

#: The signal sources a rail drawn round the center is given beyond it, by
#: weight: a block of redstone, a floor lever thrown on (a block under it),
#: a lit redstone torch (a block under it).
RAIL_SOURCES = ((REDSTONE_BLOCK, 3), ("minecraft:lever[face=floor,facing=east,powered=true]", 2),
                (TORCH, 1))

#: What a run prints of the rail update sweep's neighbor updates: asked
#: where the model reads the center at rest, and where it reads it removed
#: (``BaseRailBlock.neighborChanged`` drops it through ``dropResources``,
#: which makes drops only on a ``ServerLevel``, and ``Level.removeBlock``,
#: which the grid records). Where its ``powered`` would move,
#: ``PoweredRailBlock.updateState`` (javap, 26.4, 54-116) writes it through
#: ``Level.setBlockAndUpdate``, which the grid does not answer, so neither a
#: rise nor a fall is asked: the write is held by the premises and by the
#: ``stations`` game run, where a stop's ``powered`` is read in the tick of
#: the press.
RAIL_UNASKED = ("rail_update: {cases} cases, {asked} asked their neighbor update, "
                "{resting} where the model reads them at rest and {removed} removed; "
                "{rising} rise and {falling} fall, left unasked: "
                "PoweredRailBlock.updateState writes powered through "
                "Level.setBlockAndUpdate, which the grid does not answer; held by the "
                "premises and by the stations game run")

#: The share of a stored ``powered`` pose's cases a rail update sweep must
#: find at rest, below which a run refuses (:func:`rail_faults`): a quarter
#: of that pose's own cases.
RAIL_REST_SHARE = 4


def _rail(block: str, shape: str, powered: bool = False) -> BlockState:
    """A dry rail of ``block`` and ``shape``: a powered or activator rail
    stored ``powered``, or a plain rail, which has no ``powered``."""
    if block == PLAIN_RAIL:
        return _state(f"{PLAIN_RAIL}[shape={shape},waterlogged=false]")
    return _state(f"{block}[powered={str(powered).lower()},shape={shape},"
                  f"waterlogged=false]")


def _wet_rail(state) -> bool:
    """Whether ``state`` is a rail stored waterlogged, which neither rail
    sweep that reads a level draws: its updates schedule the water's tick,
    ``ScheduledTickAccess.scheduleTick(BlockPos, Fluid, int)``, which the
    grid refuses as a read of the world."""
    chain = classes_of(state.name)
    return ("BaseRailBlock" in chain
            and state.properties.get("waterlogged") == "true")


def _rail_footing(dice: Dice, pools: Pools, weights) -> BlockState:
    """A cell a rail update case's center stands on, or its slope climbs to,
    by ``weights`` (:data:`RAIL_FOOTING`, :data:`RAIL_CLIMB_SIDE`)."""
    kind = weights[dice.weighted([weight for _kind, weight in weights])][0]
    if kind == "pool":
        return _sensor_draw(dice, pools, far=False)
    return _state({"stone": STONE, "redstone block": REDSTONE_BLOCK,
                   "glass": GLASS}[kind])


def _plus(cell, step) -> tuple:
    return (cell[0] + step[0], cell[1] + step[1], cell[2] + step[2])


def _rail_beside(dice: Dice, cells: dict, at, block: str, shape: str,
                 powered: bool, ahead) -> None:
    """A rail of ``block`` and ``shape`` at ``at``, stored ``powered``, on
    what :data:`RAIL_UNDER` draws where nothing is under it yet; and,
    :data:`RAIL_SOURCE` times in a hundred, a source of
    :data:`RAIL_SOURCES` beyond it on its level, ``ahead`` being the way
    away from the center -- a lever or a torch on a block -- where the cell
    is free."""
    cells[at] = _rail(block, shape, powered)
    under = _plus(at, (0, -1, 0))
    if under not in cells:
        cells[under] = _state(RAIL_UNDER[dice.weighted([w for _s, w in RAIL_UNDER])][0])
    if dice.below(100) < RAIL_SOURCE:
        beyond = _plus(at, ahead)
        source = RAIL_SOURCES[dice.weighted([w for _s, w in RAIL_SOURCES])][0]
        if beyond not in cells:
            cells[beyond] = _state(source)
            footing = _plus(beyond, (0, -1, 0))
            if source != REDSTONE_BLOCK and footing not in cells:
                cells[footing] = _state(STONE)


def _rail_looks(dice: Dice, pools: Pools, cells: dict, block: str, shape: str) -> None:
    """What the center's chain finds at each cell it looks at, forward then
    back, drawn by :data:`RAIL_LOOK_KINDS`: a rail of each kind lies along
    or across the line the center's shape walks, on what
    :data:`RAIL_UNDER` draws, with a source beyond it :data:`RAIL_SOURCE`
    times in a hundred; a rail of the center's block along its line goes
    one rail further, with a block of redstone under that one,
    :data:`RAIL_DEEPER` times in a hundred."""
    other = ACTIVATOR_RAIL if block == POWERED_RAIL else POWERED_RAIL
    looks, line = RAIL_LOOKS[shape]
    for dx, dy, dz, flat in looks:
        at = (dx, dy, dz)
        ahead = (dx, 0, dz)
        kinds = RAIL_LOOK_KINDS if flat else tuple(
            (kind, weight) for kind, weight in RAIL_LOOK_KINDS if kind != "below")
        kind = kinds[dice.weighted([weight for _kind, weight in kinds])][0]
        powered = dice.below(100) < RAIL_POWERED
        if kind == "air":
            cells.setdefault(at, _state(AIR))
            continue
        if kind == "pool":
            continue
        if at in cells:
            continue
        if kind == "line":
            along = dice.pick(RAIL_ALONG[line])
            _rail_beside(dice, cells, at, block, along, powered, ahead)
            further = _plus(at, ahead)
            if dice.below(100) < RAIL_DEEPER and further not in cells:
                cells[further] = _rail(block, line, True)
                cells.setdefault(_plus(further, (0, -1, 0)), _state(REDSTONE_BLOCK))
        elif kind == "across":
            _rail_beside(dice, cells, at, block, dice.pick(RAIL_ACROSS[line]),
                         powered, ahead)
        elif kind == "other":
            _rail_beside(dice, cells, at, other, dice.pick(RAIL_ALONG[line]),
                         powered, ahead)
        elif kind == "plain":
            _rail_beside(dice, cells, at, PLAIN_RAIL, line, False, ahead)
        else:
            below = _plus(at, (0, -1, 0))
            cells[at] = _state(AIR)
            if below not in cells:
                _rail_beside(dice, cells, below, block, dice.pick(RAIL_ALONG[line]),
                             powered, ahead)


def rail_update_case(index: int, pools: Pools) -> Generated:
    """A powered or an activator rail at the center of a ball of radius 2,
    drawn whole by the neighborhood ``index // 2`` and stored unpowered at an
    even index, powered at an odd one: its block and its shape the
    neighborhood's, every one of the twelve in turn; under it what
    :data:`RAIL_FOOTING` draws, and on a slope's climbing side what
    :data:`RAIL_CLIMB_SIDE` draws; at each cell its chain looks at, forward
    then back, what :func:`_rail_looks` draws -- rails of both blocks
    powered and not, along its line and across it, a plain rail, and
    sources beyond them -- and the rest of the ball from the signal pool
    (:func:`_sensor_draw`), which holds blocks of redstone, levers on
    blocks, conductors and air -- in a quiet neighborhood mostly from
    :data:`RAIL_QUIET_BLOCKS` instead. Never a waterlogged rail. Asked of the
    center its six shape updates, ``hasNeighborSignal``, its chain forward
    and back and whether it survives; and its neighbor update only where
    the model reads it at rest or removed (:func:`rail_pose`), never where
    its ``powered`` would move (:data:`RAIL_UNASKED`). Every block that
    holds a block entity is given its bare tile."""
    neighborhood, stored = divmod(index, 2)
    dice = Dice(SWEEP_IDS["rail_update"], neighborhood)
    shape = RAIL_SHAPES[neighborhood % len(RAIL_SHAPES)]
    block = RAIL_BLOCKS[(neighborhood // len(RAIL_SHAPES)) % len(RAIL_BLOCKS)]
    cells = {(0, -1, 0): _rail_footing(dice, pools, RAIL_FOOTING)}
    climb = RAIL_CLIMBS.get(shape)
    if climb is not None:
        cells[climb] = _rail_footing(dice, pools, RAIL_CLIMB_SIDE)
    _rail_looks(dice, pools, cells, block, shape)
    quiet = (neighborhood // (len(RAIL_SHAPES) * len(RAIL_BLOCKS))) % 2 == 1
    for offset in BALL2:
        if offset != O and offset not in cells:
            if quiet and dice.below(100) < RAIL_QUIET:
                cells[offset] = _state(dice.pick(RAIL_QUIET_BLOCKS))
            else:
                cells[offset] = _sensor_draw(dice, pools,
                                             far=sum(map(abs, offset)) == 2)
    cells[O] = _rail(block, shape, bool(stored))
    laid = _laid(cells)
    tiles = _tiles_for(dice, pools, laid, {}, fill=False) or None
    asks = [*(f"shape:{side}" for side in SIDES), "has", "chain:f", "chain:b", "survives"]
    if _rail_asks_neighbor(laid, tiles):
        asks.append("neighbor")
    return Generated("rail_update", index, O, laid, tuple(asks), tiles=tiles)


def _rail_asks_neighbor(cells: dict, tiles) -> bool:
    """Whether a rail update case asks its center's neighbor update: where
    the model reads it at rest or removed (:func:`rail_pose`), the two the
    grid answers."""
    return rail_pose(cells, tiles) in ("resting", "removed")


def rail_pose(cells: dict, tiles) -> str:
    """What the model reads of the powered or activator rail at the center
    of ``cells``: ``resting`` (no update changes it), ``rising`` or
    ``falling`` (its neighbor update would set ``powered`` on or off),
    ``removed`` (its neighbor update takes it away: no rigid top under it,
    or on a slope none on the side it climbs to), or ``unknown`` where the
    model cannot say."""
    found = redstone.next_update(PlanView.of(cells, block_entities=tiles), O)
    if not isinstance(found, redstone.Update):
        return "unknown"
    if found.neighbor == ("remove",):
        return "removed"
    if found.neighbor and found.neighbor[0] == "set":
        return ("rising" if found.neighbor[1].properties["powered"] == "true"
                else "falling")
    if found.neighbor or found.shape or found.more:
        return "unknown"
    return "resting"


def rail_poses(updates) -> dict:
    """How many rail update cases the model reads at rest, rising, falling,
    removed and unknown (:func:`rail_pose`)."""
    found = {"resting": 0, "rising": 0, "falling": 0, "removed": 0, "unknown": 0}
    for made in updates:
        found[rail_pose(made.cells, made.tiles)] += 1
    return found


def wet_rails(cases) -> list:
    """Each case of ``rail_update`` or ``rail_settle`` among ``cases`` that
    holds a waterlogged rail, one line each (:func:`_wet_rail`)."""
    return [f"{made.sweep} {made.index}: a waterlogged rail at {cell}, "
            f"{state_text(state)}"
            for made in cases if made.sweep in ("rail_update", "rail_settle")
            for cell, state in sorted(made.cells.items()) if _wet_rail(state)]


def rail_faults(updates) -> list:
    """What is wrong with a rail update sweep's draw, one line each, which
    refuses a run before the game is asked: a case whose center is no
    powered or activator rail, or the model cannot read; a case asking its
    neighbor update where the model reads it rising or falling, or not
    asking it where the model reads it at rest or removed; a waterlogged
    rail anywhere in a case; the poses counted case by case not those
    :func:`rail_poses` counts, or not summing to the cases; the two stored
    ``powered`` poses not half the cases each; and either found at rest in
    fewer than a quarter of its own cases (:data:`RAIL_REST_SHARE`)."""
    faults = list(wet_rails(updates))
    stored = {False: 0, True: 0}
    resting = {False: 0, True: 0}
    counted = {"resting": 0, "rising": 0, "falling": 0, "removed": 0, "unknown": 0}
    for made in updates:
        center = made.cells.get(O)
        if center is None or center.name not in RAIL_BLOCKS:
            faults.append(f"rail_update {made.index}: its center is no powered or "
                          f"activator rail")
            continue
        pose = center.properties["powered"] == "true"
        stored[pose] += 1
        found = rail_pose(made.cells, made.tiles)
        counted[found] += 1
        if found == "unknown":
            faults.append(f"rail_update {made.index}: the model cannot say what its "
                          f"rail's updates do")
            continue
        if found == "resting":
            resting[pose] += 1
        asks = found in ("resting", "removed")
        if asks != ("neighbor" in made.asks):
            faults.append(
                f"rail_update {made.index}: its neighbor update is "
                f"{'asked' if 'neighbor' in made.asks else 'left unasked'}, where the "
                f"model reads it {found}")
    if counted != rail_poses(updates):
        faults.append(f"rail_update: the poses counted case by case, {counted}, are not "
                      f"the poses rail_poses counts, {rail_poses(updates)}")
    if sum(counted.values()) != sum(stored.values()):
        faults.append(f"rail_update: {sum(counted.values())} poses counted of "
                      f"{sum(stored.values())} cases")
    if stored[False] != stored[True]:
        faults.append(f"rail_update: {stored[False]} cases stored unpowered and "
                      f"{stored[True]} powered, where the draw stores each in half")
    for pose, word in ((False, "unpowered"), (True, "powered")):
        if resting[pose] * RAIL_REST_SHARE < stored[pose]:
            faults.append(f"rail_update: {resting[pose]} of its {stored[pose]} cases "
                          f"stored {word} rest, fewer than a quarter of them")
    return faults


def _rail_stratum(made: Generated, by_token: dict) -> str:
    """A rail update case's stratum: its center's block, flat or a slope, its
    stored ``powered``, and what the game says of it -- a neighbor signal,
    a chain either way, whether it survives."""
    center = made.cells[O]
    props = center.properties
    carried = "1" if "1" in (by_token["chain:f"], by_token["chain:b"]) else "0"
    return (f"{center.name.split(':')[1]}, "
            f"{'a slope' if props['shape'] in RAIL_CLIMBS else 'flat'}, stored "
            f"{'powered' if props['powered'] == 'true' else 'unpowered'}, has "
            f"{by_token['has']}, carried {carried}, survives {by_token['survives']}")


#: The four ways a rail settle circuit's run goes from its lever, each a
#: step and the shape its rails lie in.
RAIL_WAYS = (("east", (1, 0, 0), "east_west"), ("west", (-1, 0, 0), "east_west"),
             ("south", (0, 0, 1), "north_south"), ("north", (0, 0, -1), "north_south"))

#: The longest run a rail settle circuit lays: past the nine the lever's
#: rail and its chain of eight carry.
RAIL_RUN = 12

#: One circuit in this many breaks its run inside -- with a rail of the
#: other block, a plain rail or a rail of its own block lying across the
#: line -- where the run is three or more long.
RAIL_BREAK_EVERY = 4

#: What breaks a rail settle circuit's run.
RAIL_BREAKS = ("other", "plain", "across")


def _run_word(length: int) -> str:
    if length == 1:
        return "run 1"
    if length < 9:
        return "run 2 to 8"
    if length == 9:
        return "run 9"
    return "run 10 to 12"


def rail_circuit(number: int) -> Circuit:
    """Rail settle circuit ``number``: a floor lever at the origin and a run
    of 1 to :data:`RAIL_RUN` powered or activator rails from it, east,
    west, south or north, every one on stone; in one circuit in
    :data:`RAIL_BREAK_EVERY` of three or more rails one rail inside the run
    -- neither its first nor its last -- is a rail of the other block, a
    plain rail or a rail of its own block lying across the line. Never a
    waterlogged rail. Its loads are the run's rails of its own block, its
    end the last."""
    dice = Dice(SWEEP_IDS["rail_settle"], number)
    length = 1 + dice.below(RAIL_RUN)
    way, (dx, dy, dz), line = dice.pick(RAIL_WAYS)
    block = dice.pick(RAIL_BLOCKS)
    other = ACTIVATOR_RAIL if block == POWERED_RAIL else POWERED_RAIL
    rails = [(k * dx, k * dy, k * dz) for k in range(1, length + 1)]
    cells = {O: LEVER_OFF}
    for cell in rails:
        cells[cell] = _rail(block, line)
    kinds = {f"runs {way}", f"block {block.split(':')[1]}", _run_word(length)}
    broken = None
    if length >= 3 and dice.below(RAIL_BREAK_EVERY) == 0:
        broken = rails[1 + dice.below(length - 2)]
        kind = dice.pick(RAIL_BREAKS)
        if kind == "other":
            cells[broken] = _rail(other, line)
        elif kind == "plain":
            cells[broken] = _rail(PLAIN_RAIL, line)
        else:
            cells[broken] = _rail(block, RAIL_ACROSS[line][0])
        kinds.add(f"broken by {kind}")
    else:
        kinds.add("unbroken")
    laid = _laid(_floored(cells))
    loads = tuple(cell for cell in rails if cell != broken)
    spine = Spine(O, rails[-1], loads, laid, frozenset(kinds))
    return Circuit(number, (spine,), laid)


def rail_settle_asks(cells: dict) -> tuple:
    """Every rail of :data:`GROUP10_FAMILIES`, cell by cell in ``(y, z, x)``
    order: a powered or activator rail ``hasNeighborSignal`` and its chain
    forward and back, from which its ``powered`` at rest follows; a plain
    rail ``hasNeighborSignal``."""
    asks = []
    for cell in _ordered(cells):
        word = _family_word(cells[cell], GROUP10_FAMILIES)
        if word is None:
            continue
        at = _where(cell)
        asks.append(f"has{at}")
        if word == "powered rail":
            asks.extend((f"chain:f{at}", f"chain:b{at}"))
    return tuple(asks)


def _rail_readings(cells: dict, loads) -> dict:
    return {load: ("powered" if cells[load].properties["powered"] == "true"
                   else "unpowered") for load in loads}


def _rail_flipped(state):
    return state.with_properties(powered="false" if state.properties["powered"] == "true"
                                 else "true")


@functools.lru_cache(maxsize=32)
def rail_settle_cases(number: int) -> tuple:
    """Every configuration of rail settle circuit ``number``, as cases, as
    :func:`settle_cases` makes them: at rest, the model's settle of the
    circuit as written; its lever thrown and settled again from rest, the
    rail it feeds and the eight beyond it in line powered and the ninth
    beyond not, the run cut at a break; and that with the run's last rail's
    ``powered`` flipped, which the game must not find at rest."""
    made = rail_circuit(number)
    spine = made.spines[0]
    rest = _settled(PlanView.of(made.cells), made.cells)
    out = [Generated("rail_settle", SETTLE_SLOTS * number, O, _laid(rest),
                     rail_settle_asks(rest), circuit=number, kind="rest",
                     written=made.cells, loads=_rail_readings(rest, spine.lamps))]
    view = PlanView.of(rest)
    thrown = redstone.worked(rest[spine.lever])
    active = _settled(view, rest, forced={spine.lever: thrown})
    out.append(Generated("rail_settle", SETTLE_SLOTS * number + 1, O, _laid(active),
                         rail_settle_asks(active), circuit=number, kind="worked",
                         driver=spine.lever, loads=_rail_readings(active, spine.lamps)))
    twin = {**active, spine.end: _rail_flipped(active[spine.end])}
    out.append(Generated("rail_settle", SETTLE_SLOTS * number + 2, O, _laid(twin),
                         rail_settle_asks(twin), circuit=number, kind="twin",
                         driver=spine.lever, lamp=spine.end,
                         loads=_rail_readings(twin, spine.lamps)))
    return tuple(out)


def rail_settle_rests(by_token: dict, cell: str, stored: bool) -> bool:
    """Whether the game finds the powered or activator rail at ``cell``
    (``x,y,z``) of a rail settle configuration at rest: its stored
    ``powered`` what ``PoweredRailBlock.updateState`` computes of it, a
    neighbor signal or its chain either way."""
    at = "@" + cell
    found = "1" in (by_token["has" + at], by_token["chain:f" + at],
                    by_token["chain:b" + at])
    return found == stored


def rail_update_faults(made, by_token: dict) -> list:
    """What the game's own answers say against the pose the model read of
    a rail update case's center (gate 2), one line each. Which poses are
    left unasked is :func:`rail_pose`'s reading alone, so it is held to what
    every case does ask: ``PoweredRailBlock.updateState`` sets ``powered``
    to a neighbor signal or the chain either way (``has``, ``chain:f``,
    ``chain:b``). Left unasked, the rail must survive (``survives`` 1) and
    its stored ``powered`` must not be what the game computes, or the model
    read a change where there is none and an answer the grid gives went
    unasked; asked and answered ``none``, it must be. An update answered
    ``remove`` is held by gate 1 alone: a slope's removal reads its climb
    side, which ``survives`` does not."""
    stored = made.cells[O].properties["powered"] == "true"
    computed = "1" in (by_token["has"], by_token["chain:f"], by_token["chain:b"])
    where = (f"rail update {made.index}: stored powered={str(stored).lower()}, the "
             f"game computes {str(computed).lower()}")
    if "neighbor" not in made.asks:
        if by_token["survives"] != "1":
            return [f"{where}, and it does not survive there: the model left an "
                    f"update unasked that removes it"]
        if computed == stored:
            return [f"{where}: at rest in the game, where the model read its powered "
                    f"moving and left its neighbor update unasked"]
    elif by_token["neighbor"] == "none" and computed != stored:
        return [f"{where}, and its neighbor update answered none: the grid's answer "
                f"and the chain disagree"]
    return []


#: Every turn ``rail_turn`` asks of a state, in :data:`~fixtures.redstone_cases.TURNS`
#: order.
RAIL_TURN_ASKS = tuple(f"turn:{turn}" for turn in TURNS)


@functools.lru_cache(maxsize=1)
def rail_turn_states() -> tuple:
    """Every state of the four rail blocks (:data:`RAIL_TURN_BLOCKS`), block
    by block, each block's states as :func:`every_state` orders them -- the
    waterlogged ones among them, since ``rotate`` and ``mirror`` read no
    level and schedule nothing: counted by the registry, never written
    down."""
    return tuple(state for block in RAIL_TURN_BLOCKS for state in every_state(block))


def rail_turn_case(index: int, pools: Pools) -> Generated:
    """The state ``index`` of :func:`rail_turn_states` alone at the center,
    asked each of its five turns (:data:`RAIL_TURN_ASKS`): the game's
    ``BlockState.rotate`` and ``mirror`` against the schematic vocabulary,
    which a frame's turn of a rail rests on."""
    return Generated("rail_turn", index, O, {O: rail_turn_states()[index]},
                     RAIL_TURN_ASKS)


def _rail_turn_stratum(made: Generated) -> str:
    """A rail turn case's stratum: its block, its shape flat, a slope or a
    curve, and whether it is waterlogged."""
    state = made.cells[O]
    shape = state.properties["shape"]
    kind = ("a slope" if shape.startswith("ascending_")
            else "flat" if shape in RAIL_SHAPES else "a curve")
    return (f"{state.name.split(':')[1]}, {kind}, "
            f"{'waterlogged' if state.properties['waterlogged'] == 'true' else 'dry'}")


# --------------------------------------------------------------------------
# The TNT: the sweep of the later track's eleventh group
# --------------------------------------------------------------------------

#: The class the TNT sweep adds to what it classifies its cells by, written
#: out here as the other sweeps' tables are, never read from the model's:
#: ``TntBlock``, the TNT, which reads a signal and gives none, and which
#: the model judges at rest in a table of its own
#: (``redstone.CHARGE_RESTS``), never among its fifteen families.
GROUP11_FAMILIES = MappingProxyType({"TntBlock": "tnt"})

TNT = "minecraft:tnt"

#: A TNT update case's ``unstable`` by ``index % 2``: false, then true. It
#: changes only what a player breaking the block does
#: (``TntBlock.playerWillDestroy``), so a neighborhood's two cases answer
#: alike, which :func:`tnt_faults` holds.
TNT_POSES = (False, True)

#: How many times in a hundred a quiet TNT neighborhood -- every odd one --
#: puts one of :data:`BULB_QUIET_BLOCKS` beside its TNT on each of its six
#: sides rather than drawing as the others do, as a quiet bulb
#: neighborhood does, so that a fair share of the sweep finds its TNT with
#: no signal and asks its neighbor update.
TNT_QUIET = 85

#: What a run prints of the TNT update sweep's neighbor updates: asked only
#: where the model reads the TNT at rest, no neighbor signal reaching it.
#: Where one does, ``TntBlock.neighborChanged`` (javap, 26.4, 0-23) calls
#: ``prime``, which acts only on a ``ServerLevel`` -- it reads the game rule
#: ``tnt_explodes`` there and answers false on any other level (``prime``
#: 0-34) -- and then removes the block through ``Level.removeBlock`` and
#: adds a primed entity through ``Level.addFreshEntity``. The grid is no
#: ``ServerLevel``, so it would answer ``none`` where the game takes the
#: block away: those are left unasked, and held by the premises and by the
#: ``bombers`` family's game run.
TNT_UNASKED = ("tnt_update: {cases} cases, {resting} asked their neighbor update, "
               "where the model reads them at rest; {primed} a neighbor signal "
               "reaches, left unasked: TntBlock.prime acts only on a ServerLevel, "
               "which the grid is not, and takes the block away through "
               "Level.removeBlock; held by the premises and by the bombers game run")

#: The share of the sweep a TNT update sweep must find in each pose, below
#: which a run refuses (:func:`tnt_faults`): a quarter of its cases at rest,
#: and a quarter primed.
TNT_REST_SHARE = 4


def _tnt_rests(cells: dict, tiles) -> bool | None:
    """Whether the model reads the TNT at the center of ``cells`` at rest:
    no neighbor signal reaching it (``redstone.has_neighbor_signal``). None
    where the model cannot say."""
    signal = redstone.has_neighbor_signal(PlanView.of(cells, block_entities=tiles), O)
    if isinstance(signal, redstone.Unknown):
        return None
    return not signal


def _tnt_rule_fault(made: Generated, rests: bool) -> str:
    """Where the TNT's rest rule (``redstone.next_update``) reads the case
    otherwise than :func:`_tnt_rests` does, why, and otherwise ``""``. The
    grid answers ``none`` to every TNT neighbor update (:data:`TNT_UNASKED`),
    so the game never holds the rule's priming; this holds it to the signal
    the game is asked, before the game is asked: at rest, an :class:`Update`
    that changes nothing and names nothing; where a signal reaches it, one
    whose neighbor update takes the block away (``("remove",)``), leaves
    nothing after it and is named ``"primed"``."""
    found = redstone.next_update(PlanView.of(made.cells, block_entities=made.tiles), O)
    if not isinstance(found, redstone.Update):
        return f"the TNT's rest rule gives no update: {found}"
    if rests:
        if not found.at_rest or found.note:
            return ("the TNT's rest rule reads it otherwise than at rest, where no "
                    "neighbor signal reaches it")
    elif not (found.neighbor == ("remove",) and found.after is None
              and found.note[:1] == ("primed",)):
        return ("the TNT's rest rule does not prime it, where a neighbor signal "
                "reaches it")
    return ""


def tnt_update_case(index: int, pools: Pools) -> Generated:
    """A TNT at the center of a ball of radius 2: the neighborhood
    ``index // 2`` drawn as a bulb update ball is, each of its six
    neighbors from :data:`BULB_BESIDE_BLOCKS` 60 times in a hundred and
    from the signal pool otherwise (:func:`_sensor_draw`) -- in every odd
    neighborhood each first, :data:`TNT_QUIET` times in a hundred, one of
    :data:`BULB_QUIET_BLOCKS`, which gives no signal -- the rest of the ball
    from the signal pool; its ``unstable`` each of :data:`TNT_POSES` by
    ``index % 2``. Asked of the center its six shape updates and
    ``hasNeighborSignal`` at every cell, and its neighbor update only where
    the model reads it at rest (:func:`_tnt_rests`): the grid answers no
    other as the game does (:data:`TNT_UNASKED`). Every block that holds a
    block entity is given its tile."""
    neighborhood, pose = divmod(index, len(TNT_POSES))
    dice = Dice(SWEEP_IDS["tnt_update"], neighborhood)
    cells = {O: _state(f"{TNT}[unstable={str(TNT_POSES[pose]).lower()}]")}
    quiet = neighborhood % 2 == 1
    for side in SIDES:
        if quiet and dice.below(100) < TNT_QUIET:
            cells[STEP[side]] = _state(dice.pick(BULB_QUIET_BLOCKS))
        elif dice.below(100) < SENSOR_BESIDE:
            cells[STEP[side]] = _bulb_beside(dice)
        else:
            cells[STEP[side]] = _sensor_draw(dice, pools, far=False)
    for offset in BALL2:
        if offset not in cells:
            cells[offset] = _sensor_draw(dice, pools, far=sum(map(abs, offset)) == 2)
    laid = _laid(cells)
    tiles = _tiles_for(dice, pools, laid, {}, fill=False) or None
    asks = [*(f"shape:{side}" for side in SIDES), "has"]
    if _tnt_rests(laid, tiles):
        asks.append("neighbor")
    return Generated("tnt_update", index, O, laid, tuple(asks), tiles=tiles)


def tnt_poses(updates) -> dict:
    """How many TNT update cases the model reads at rest and primed:
    ``{"resting": n, "primed": n, "unknown": n}``."""
    found = {"resting": 0, "primed": 0, "unknown": 0}
    for made in updates:
        rests = _tnt_rests(made.cells, made.tiles)
        found["unknown" if rests is None else "resting" if rests else "primed"] += 1
    return found


def tnt_faults(updates) -> list:
    """What is wrong with a TNT update sweep's draw, one line each, which
    refuses a run before the game is asked: a case whose center is no TNT
    (:data:`GROUP11_FAMILIES`) or whose signal the model cannot read; a case
    whose TNT the rest rule reads otherwise than that signal says
    (:func:`_tnt_rule_fault`), which the game cannot hold, since the grid
    answers none of its primings; a case asking its neighbor update where the model reads it primed, or not
    asking it where the model reads it at rest; the two cases of a
    neighborhood resting otherwise, or drawn otherwise but for their
    ``unstable``; the counts (:func:`tnt_poses`) not summing to the cases;
    the two ``unstable`` poses not half the cases each; and either pose,
    at rest or primed, fewer than a quarter of the cases
    (:data:`TNT_REST_SHARE`)."""
    faults = []
    stored = {False: 0, True: 0}
    counted = {"resting": 0, "primed": 0, "unknown": 0}
    by_neighborhood: dict = {}
    for made in updates:
        center = made.cells.get(O)
        if center is None or _family_word(center, GROUP11_FAMILIES) != "tnt":
            faults.append(f"tnt_update {made.index}: its center is no TNT")
            continue
        stored[center.properties["unstable"] == "true"] += 1
        rests = _tnt_rests(made.cells, made.tiles)
        if rests is None:
            counted["unknown"] += 1
            faults.append(f"tnt_update {made.index}: the model cannot say whether a "
                          f"neighbor signal reaches its TNT")
            continue
        counted["resting" if rests else "primed"] += 1
        rule = _tnt_rule_fault(made, rests)
        if rule:
            faults.append(f"tnt_update {made.index}: {rule}")
        if rests != ("neighbor" in made.asks):
            faults.append(
                f"tnt_update {made.index}: its neighbor update is "
                f"{'asked' if 'neighbor' in made.asks else 'left unasked'}, where the "
                f"model reads it {'at rest' if rests else 'primed'}")
        rest_of = {cell: state for cell, state in made.cells.items() if cell != O}
        neighborhood = made.index // len(TNT_POSES)
        first = by_neighborhood.setdefault(neighborhood, (made.index, rests, rest_of))
        if first[0] != made.index and (first[1], first[2]) != (rests, rest_of):
            faults.append(f"tnt_update {made.index}: its neighborhood is drawn or rests "
                          f"otherwise than tnt_update {first[0]}'s, which differs from "
                          f"it in its unstable alone")
    if counted != tnt_poses(updates) and not any("no TNT" in each for each in faults):
        faults.append(f"tnt_update: the poses counted case by case, {counted}, are not "
                      f"the poses tnt_poses counts, {tnt_poses(updates)}")
    if sum(counted.values()) != len(updates):
        faults.append(f"tnt_update: {sum(counted.values())} poses counted of "
                      f"{len(updates)} cases")
    if stored[False] != stored[True]:
        faults.append(f"tnt_update: {stored[False]} cases stored stable and "
                      f"{stored[True]} unstable, where the draw stores each in half")
    for pose in ("resting", "primed"):
        if counted[pose] * TNT_REST_SHARE < len(updates):
            faults.append(f"tnt_update: {counted[pose]} of its {len(updates)} cases "
                          f"{'rest' if pose == 'resting' else 'are primed'}, fewer than "
                          f"a quarter of them")
    return faults


def _tnt_stratum(made: Generated, by_token: dict) -> str:
    """A TNT update case's stratum: its ``unstable``, whether the game finds
    a neighbor signal reaching it, and whether its neighborhood is quiet."""
    unstable = made.cells[O].properties["unstable"] == "true"
    quiet = (made.index // len(TNT_POSES)) % 2 == 1
    return (f"{'unstable' if unstable else 'stable'}, has {by_token['has']}, "
            f"{'quiet' if quiet else 'loud'}")


#: How each drawn sweep makes a case from its index and the pools, and
#: each settle sweep a circuit's configurations from its number.
_DRAWN = {"wire_shape": wire_shape_case, "signal": signal_case, "update": update_case,
          "analog": analog_case, "item_update": item_update_case,
          "containers": containers_case, "sensor_update": sensor_update_case,
          "trapdoor_update": trapdoor_update_case, "lectern_analog": lectern_analog_case,
          "bulb_update": bulb_update_case, "note_update": note_update_case,
          "rail_update": rail_update_case, "rail_turn": rail_turn_case,
          "tnt_update": tnt_update_case}
_CONFIGURATIONS = {"settle": settle_cases, "item_settle": item_settle_cases,
                   "sensor_settle": sensor_settle_cases,
                   "trapdoor_settle": trapdoor_settle_cases,
                   "lectern_settle": lectern_settle_cases,
                   "note_settle": note_settle_cases,
                   "rail_settle": rail_settle_cases}
#: Each settle sweep's circuit, as its grammar writes it, by number.
_CIRCUITS = {"settle": circuit, "item_settle": item_circuit,
             "sensor_settle": sensor_circuit, "trapdoor_settle": trapdoor_circuit,
             "lectern_settle": lambda number: lectern_circuit(number)[0],
             "note_settle": lambda number: note_circuit(number)[0],
             "rail_settle": rail_circuit}


def sweep_cases(sweep: str, pools: Pools) -> tuple:
    """Every case of ``sweep``, in index order."""
    if sweep == "hand":
        return hand_cases()
    if sweep == "hand_items":
        return hand_item_cases()
    if sweep in SETTLE_SWEEPS:
        return tuple(made for number in range(COUNTS[sweep])
                     for made in _CONFIGURATIONS[sweep](number))
    return tuple(_DRAWN[sweep](index, pools) for index in range(COUNTS[sweep]))


def asked_kinds(cases) -> set:
    """Every kind of question ``cases`` ask."""
    return {token.split("@")[0].split(":")[0] for made in cases for token in made.asks}


# --------------------------------------------------------------------------
# Asking the game
# --------------------------------------------------------------------------

#: The observer's and the daylight detector's methods among
#: :data:`PREMISES`, which a fixture vendored before the two sensor sweeps
#: does not digest. Neither a detector's ticks nor an observer's own tick
#: is ever asked of the grid: ``getTicker`` asks the level for its
#: dimension type, which the grid refuses as a world read, and
#: ``ObserverBlock.tick`` takes a ``ServerLevel``. So they are held here, by
#: their bytecode, and by the game runs of the rules built on them.
SENSOR_PREMISES = (
    ("net.minecraft.world.level.block.ObserverBlock",
     ("updateShape", "startSignal", "tick", "getSignal", "getDirectSignal", "ownSignal",
      "onPlace")),
    ("net.minecraft.world.level.block.DaylightDetectorBlock",
     ("ownSignal", "updateSignalStrength", "tickEntity", "getTicker")),
)

#: The trapdoor's methods among :data:`PREMISES`, which a fixture vendored
#: before the two trapdoor sweeps does not digest: its neighbor update and
#: its shape update, which the trapdoor update sweep asks -- but the
#: neighbor update that moves ``open``, whose sound reads
#: ``level.getRandom()``, which the grid refuses -- and what no sweep asks:
#: a hand's toggle (``useWithoutItem``, ``toggle``), the shape an open one
#: has, the ladder's shape it stands in for, and the rule that lets a body
#: climb an open trapdoor over a ladder (``LivingEntity
#: .trapdoorUsableAsLadder``), which the hatch's walk is built on. So a game
#: update that moves any of them is named, and the unasked ones are held by
#: the hatch's game runs and by reading the bytecode again.
TRAPDOOR_PREMISES = (
    ("net.minecraft.world.level.block.TrapDoorBlock",
     ("neighborChanged", "updateShape", "useWithoutItem", "toggle", "getShape")),
    ("net.minecraft.world.level.block.LadderBlock", ("getShape",)),
    ("net.minecraft.world.entity.LivingEntity", ("trapdoorUsableAsLadder",)),
)

#: The lectern's and the copper bulb's methods among :data:`PREMISES`, which
#: a fixture vendored before the lectern and bulb sweeps does not digest:
#: what a comparator reads of a lectern (``getAnalogOutputSignal`` and the
#: block entity's ``getRedstoneSignal``, ``getPageCount``, ``hasBook`` and
#: ``loadAdditional``), which ``lectern_analog`` asks, and its signal
#: (``isSignalSource``, ``ownSignal`` and ``getDirectSignal``: 26.3's
#: ``LecternBlock`` declares no ``getSignal``, its weak signal coming
#: through the ``ownSignal`` that ``BlockBehaviour.getSignal`` calls); the
#: page turn that powers it and the tick that clears it, which no sweep
#: asks; and the bulb's ``neighborChanged``, ``onPlace`` and
#: ``checkAndFlip``, which act only on a ``ServerLevel``, so no sweep asks
#: them of the grid (:data:`BULB_UNASKED`). So a game update that moves any
#: of them is named.
GROUP5_PREMISES = (
    ("net.minecraft.world.level.block.LecternBlock",
     ("getAnalogOutputSignal", "isSignalSource", "ownSignal", "getDirectSignal",
      "tick", "signalPageChange", "changePowered")),
    ("net.minecraft.world.level.block.entity.LecternBlockEntity",
     ("getRedstoneSignal", "loadAdditional", "getPageCount", "hasBook")),
    ("net.minecraft.world.level.block.CopperBulbBlock",
     ("neighborChanged", "onPlace", "checkAndFlip")),
)

#: The note block's methods among :data:`PREMISES`, which a fixture vendored
#: before the two note sweeps does not digest: its neighbor update, which
#: ``note_update`` asks only where it is at rest -- where ``powered`` moves,
#: the update writes it through ``Level.setBlockAndUpdate``, in the tick of
#: the update and with no tick scheduled, and a rise sounds the note first
#: (``playNote``) through ``Level.blockEvent``, neither of which the grid
#: answers (:data:`NOTE_UNASKED`); its shape update and ``setInstrument``,
#: which both sweeps ask; and ``triggerEvent``, the sound's block event,
#: which no sweep asks. So the write rests on these digests and on the
#: ``notes`` family's game run, and a game update that moves any of them is
#: named.
GROUP8_PREMISES = (
    ("net.minecraft.world.level.block.NoteBlock",
     ("neighborChanged", "playNote", "updateShape", "setInstrument", "triggerEvent")),
)

#: The rails' methods among :data:`PREMISES`, which a fixture vendored
#: before the three rail sweeps does not digest: the powered and activator
#: rail's ``updateState``, which ``rail_update`` asks only where the rail
#: rests or is removed -- where ``powered`` moves, the update writes it
#: through ``Level.setBlockAndUpdate``, which the grid does not answer
#: (:data:`RAIL_UNASKED`) -- its chain, ``findPoweredRailSignal`` and
#: ``isSameRailWithPower``, which both level-reading sweeps ask; the base
#: rail's ``neighborChanged``, ``shouldBeRemoved`` and ``canSurvive``,
#: asked by ``rail_update``'s neighbor updates and ``survives``, and its
#: ``updateShape``, by its shape updates; the plain rail's ``updateState``,
#: whose reshaping no sweep asks; and every rail class's ``rotate`` and
#: ``mirror``, which ``rail_turn`` asks of every state. So a game update
#: that moves any of them is named.
GROUP10_PREMISES = (
    ("net.minecraft.world.level.block.PoweredRailBlock",
     ("updateState", "findPoweredRailSignal", "isSameRailWithPower", "rotate",
      "mirror")),
    ("net.minecraft.world.level.block.BaseRailBlock",
     ("neighborChanged", "shouldBeRemoved", "canSurvive", "updateShape", "rotate",
      "mirror")),
    ("net.minecraft.world.level.block.RailBlock", ("updateState", "rotate", "mirror")),
    ("net.minecraft.world.level.block.DetectorRailBlock", ("rotate", "mirror")),
)

#: The TNT's methods among :data:`PREMISES`, which a fixture vendored before
#: the TNT sweep does not digest: its neighbor update, which ``tnt_update``
#: asks only where no neighbor signal reaches it -- where one does,
#: ``prime`` acts only on a ``ServerLevel``, which the grid is not, and the
#: block is taken away through ``Level.removeBlock`` (:data:`TNT_UNASKED`)
#: -- its ``onPlace``, which asks the same of a block set down, a moving
#: piston's landing among them, and which no sweep asks; ``prime`` and
#: ``wasExploded``, which make the primed entity; and that entity's own
#: ``tick`` and ``explode``, its fall and its blast. So the priming rests on
#: these digests and on the ``bombers`` family's game run, and a game update
#: that moves any of them is named.
GROUP11_PREMISES = (
    ("net.minecraft.world.level.block.TntBlock",
     ("onPlace", "neighborChanged", "prime", "wasExploded")),
    ("net.minecraft.world.entity.item.PrimedTnt", ("tick", "explode")),
)

#: The methods whose bytecode ``heaton_voxel.craft.redstone`` ports, by
#: class and name: every overload of each is digested.
PREMISES = (
    ("net.minecraft.world.level.SignalGetter",
     ("getSignal", "getDirectSignal", "getDirectSignalTo", "hasSignal",
      "hasNeighborSignal", "getBestNeighborSignal", "getControlInputSignal")),
    ("net.minecraft.world.level.block.RedstoneWireBlock",
     ("getConnectionState", "getMissingConnections", "getConnectingSide", "isCross",
      "isDot", "updateShape", "canSurvive", "canSurviveOn", "getBlockSignal",
      "neighborChanged", "getSignal", "getDirectSignal", "shouldConnectTo",
      "isSignalSource")),
    ("net.minecraft.world.level.redstone.RedstoneWireEvaluator",
     ("getIncomingWireSignal", "getWireSignal", "getBlockSignal")),
    ("net.minecraft.world.level.redstone.DefaultRedstoneWireEvaluator",
     ("calculateTargetStrength", "updatePowerStrength")),
    ("net.minecraft.world.level.block.DiodeBlock",
     ("canSurvive", "canSurviveOn", "neighborChanged", "checkTickOnNeighbor",
      "isLocked", "shouldTurnOn", "getInputSignal", "getAlternateSignal",
      "getSignal", "getDirectSignal", "getOutputSignal", "shouldPrioritize",
      "isDiode", "tick")),
    ("net.minecraft.world.level.block.RepeaterBlock",
     ("isLocked", "updateShape", "getDelay", "sideInputDiodesOnly",
      "shouldRedstoneWireConnectTo")),
    ("net.minecraft.world.level.block.RedstoneTorchBlock",
     ("hasNeighborSignal", "neighborChanged", "tick", "getSignal",
      "getDirectSignal")),
    ("net.minecraft.world.level.block.RedstoneWallTorchBlock",
     ("hasNeighborSignal", "getSignal", "updateShape", "canSurvive")),
    ("net.minecraft.world.level.block.BaseTorchBlock", ("updateShape", "canSurvive")),
    ("net.minecraft.world.level.block.RedstoneLampBlock", ("neighborChanged", "tick")),
    ("net.minecraft.world.level.block.LeverBlock",
     ("getDirectSignal", "ownSignal", "isSignalSource")),
    ("net.minecraft.world.level.block.FaceAttachedHorizontalDirectionalBlock",
     ("updateShape", "canSurvive", "canAttach", "getConnectedDirection")),
    ("net.minecraft.world.level.block.state.BlockBehaviour",
     ("getSignal", "getDirectSignal", "neighborChanged", "updateShape",
      "shouldRedstoneWireConnectTo")),
    ("net.minecraft.world.level.block.state.BlockBehaviour$BlockStateBase",
     ("handleNeighborChanged", "updateShape", "canSurvive", "getSignal",
      "getDirectSignal")),
    # The comparator, the hopper, the dispenser and the dropper, the analog
    # signals of the containers and the copper bulb, and the containers at
    # rest -- the chest's pairing, the furnaces' ticker, which answers on a
    # server alone and so is never asked of the grid.
    ("net.minecraft.world.level.block.ComparatorBlock",
     ("getInputSignal", "calculateOutputSignal", "shouldTurnOn", "checkTickOnNeighbor",
      "refreshOutputState", "updateShape", "getOutputSignal", "getItemFrame")),
    ("net.minecraft.world.level.block.HopperBlock",
     ("neighborChanged", "checkPoweredState", "getTicker", "getAnalogOutputSignal")),
    ("net.minecraft.world.level.block.DispenserBlock",
     ("neighborChanged", "getAnalogOutputSignal")),
    ("net.minecraft.world.level.block.BarrelBlock", ("getAnalogOutputSignal",)),
    ("net.minecraft.world.level.block.ShulkerBoxBlock", ("getAnalogOutputSignal",)),
    ("net.minecraft.world.level.block.AbstractFurnaceBlock",
     ("getAnalogOutputSignal", "createFurnaceTicker")),
    ("net.minecraft.world.level.block.FurnaceBlock", ("getTicker",)),
    ("net.minecraft.world.level.block.SmokerBlock", ("getTicker",)),
    ("net.minecraft.world.level.block.BlastFurnaceBlock", ("getTicker",)),
    ("net.minecraft.world.level.block.BrewingStandBlock", ("getAnalogOutputSignal",)),
    ("net.minecraft.world.level.block.ChestBlock",
     ("getAnalogOutputSignal", "getContainer", "combine", "isChestBlockedAt",
      "isBlockedChestByBlock", "isCatSittingOnChest", "getBlockType",
      "getConnectedDirection", "updateShape", "getTicker")),
    ("net.minecraft.world.level.block.DoubleBlockCombiner", ("combineWithNeigbour",)),
    ("net.minecraft.world.level.block.CopperBulbBlock", ("getAnalogOutputSignal",)),
    ("net.minecraft.world.level.block.ComposterBlock", ("getContainer",)),
    ("net.minecraft.world.inventory.AbstractContainerMenu",
     ("getRedstoneSignalFromBlockEntity", "getRedstoneSignalFromContainer")),
    ("net.minecraft.world.Container", ("getMaxStackSize",)),
    ("net.minecraft.util.Mth", ("lerpDiscrete",)),
    ("net.minecraft.world.ContainerHelper", ("loadAllItems",)),
    ("net.minecraft.world.level.block.entity.HopperBlockEntity",
     ("getContainerAt", "getBlockContainer", "getEntityContainer", "tryMoveItems")),
    *SENSOR_PREMISES,
    *TRAPDOOR_PREMISES,
    *GROUP5_PREMISES,
    *GROUP8_PREMISES,
    *GROUP10_PREMISES,
    *GROUP11_PREMISES,
)


class GameFailed(Exception):
    """The game side refused, or the run failed: nothing is written."""


class Asked(NamedTuple):
    """What the game answered: one tuple of tokens a case, in the cases'
    order; each ported method's bytecode digest; and how many methods of
    ``Level`` the grid level overrode."""

    answers: list
    premises: dict
    overrides: int


def level_line(world) -> str:
    """``level.txt``'s one line for ``world`` -- anything with a ``floor``, a
    ``top`` and a ``border`` of ``(center_x, center_z, size)``: ``floor
    height center_x center_z size``, the height the rows from the floor to
    the top, the border's three figures as Python writes a float and the
    Java's ``Double.parseDouble`` reads one. A world whose floor or top is
    no whole number, whose top is under its floor, or whose border is not
    three finite numbers with a size above 0 refuses -- a whole number too
    large for a float among them."""
    floor, top, border = world.floor, world.top, tuple(world.border)
    figures = []
    for value in border:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            break
        try:
            figure = float(value)
        except OverflowError:
            break
        if figure != figure or figure in (float("inf"), float("-inf")):
            break
        figures.append(figure)
    if (type(floor) is not int or type(top) is not int or top < floor
            or len(border) != 3 or len(figures) != 3 or not figures[2] > 0):
        raise SystemExit(f"a world of floor {floor!r}, top {top!r} and border {border!r}: "
                         f"give whole numbers for the floor and a top no lower, and the "
                         f"border's center x, center z and size, three numbers, the size "
                         f"above 0")
    return f"{floor} {top - floor + 1} " + " ".join(repr(figure) for figure in figures)


def write_exchange(work: str, cases, *, premises=PREMISES, world=None,
                   virtual=()) -> None:
    """The questions, as the Java reads them: ``states.txt`` (a state's
    line is its number), ``cases.tsv`` (``sweep, index, center, cells,
    asks``, a cell ``x,y,z,n``, a cell not listed air), ``tiles.tsv``
    (``sweep, index, x,y,z, tag`` for each tile of a case, the tag as the
    game's ``Tag.toString()`` writes it, which its ``TagParser`` reads; empty
    where no case holds one) and ``premises.txt`` (``owner name`` a line,
    from ``premises``, :data:`PREMISES` unless told). A tile at a cell its
    case does not list refuses: the Java would make it over air.

    Beside them, for a run that states the level its cases are asked in:
    ``level.txt``, :func:`level_line` of ``world``, and ``virtual.txt``,
    the sweeps of ``virtual`` a line -- sweeps whose cases are asked of a
    state at a cell with nothing placed, which may ask ``push`` alone (a
    virtual case asking anything else refuses here, before any launch, as
    does a ``virtual`` that is one string, or holds anything but sweep
    names). With no world and no virtual sweep neither is written, and one
    an earlier exchange left in ``work`` is removed -- with no world no
    ``level.txt``, and with neither no ``virtual.txt`` -- so the Java keeps
    a floor of -64, a height of 384 and the game's default border: the
    getter stage's exchange is as it always was."""
    if isinstance(virtual, (str, bytes)):
        raise SystemExit(f"virtual sweeps {virtual!r}: give the sweeps' names, not one "
                         f"string")
    virtual = tuple(virtual)
    for sweep in virtual:
        if (not isinstance(sweep, str) or not sweep
                or any(mark in sweep for mark in "\t\n\r")):
            raise SystemExit(f"virtual sweeps {virtual!r}: a sweep is named by a word, "
                             f"which {sweep!r} is not")
    level = None if world is None else level_line(world)
    for made in cases:
        if made.sweep in virtual:
            for token in made.asks:
                if token.split("@")[0].split(":")[0] != "push":
                    raise SystemExit(f"{made.sweep} {made.index}: a virtual case asks "
                                     f"{token}: only push is asked of a state nothing "
                                     f"placed")
    numbers: dict = {}
    lines = []
    tiles = []
    for made in cases:
        cells = []
        for (x, y, z), state in made.cells.items():
            text = state_text(state)
            number = numbers.setdefault(text, len(numbers))
            cells.append(f"{x},{y},{z},{number}")
        center = ",".join(str(v) for v in made.center)
        lines.append("\t".join([made.sweep, str(made.index), center, ";".join(cells),
                                ";".join(made.asks)]))
        for x, y, z, snbt in tile_items(made.tiles):
            if (x, y, z) not in made.cells:
                raise SystemExit(f"{made.sweep} {made.index}: a tile at {(x, y, z)}, a "
                                 f"cell the case does not list")
            tiles.append("\t".join([made.sweep, str(made.index), f"{x},{y},{z}", snbt]))
    with open(os.path.join(work, "states.txt"), "w", encoding="utf-8",
              newline="\n") as handle:
        handle.write("".join(f"{text}\n" for text in numbers))
    with open(os.path.join(work, "cases.tsv"), "w", encoding="utf-8",
              newline="\n") as handle:
        handle.write("".join(f"{line}\n" for line in lines))
    with open(os.path.join(work, "tiles.tsv"), "w", encoding="utf-8",
              newline="\n") as handle:
        handle.write("".join(f"{line}\n" for line in tiles))
    with open(os.path.join(work, "premises.txt"), "w", encoding="utf-8",
              newline="\n") as handle:
        handle.write("".join(f"{owner} {name}\n" for owner, names in premises
                             for name in names))
    for name, text in (("level.txt", None if level is None else f"{level}\n"),
                       ("virtual.txt", "".join(f"{sweep}\n" for sweep in virtual)
                        if level is not None or virtual else None)):
        path = os.path.join(work, name)
        if text is not None:
            with open(path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(text)
        elif os.path.lexists(path):
            os.remove(path)


def read_answers(text: str, cases) -> list:
    """The game's answers, one tuple a case in the cases' order; a line
    missing, out of order or short of its questions is a
    :class:`GameFailed`."""
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    if len(lines) != len(cases):
        raise GameFailed(f"the game answered {len(lines)} cases of {len(cases)}")
    out = []
    for line, made in zip(lines, cases):
        fields = line.split("\t")
        if fields[:2] != [made.sweep, str(made.index)]:
            raise GameFailed(f"the game's answer {fields[:2]} stands where "
                             f"{made.sweep} {made.index} belongs")
        if len(fields) - 2 != len(made.asks):
            raise GameFailed(f"{made.sweep} {made.index}: {len(fields) - 2} answers "
                             f"to {len(made.asks)} questions")
        out.append(tuple(fields[2:]))
    return out


def read_premises(text: str) -> dict:
    """``{method: sha256 or why it is missing}``, as the Java digested them."""
    out = {}
    for line in text.split("\n"):
        if line:
            method, _tab, found = line.partition("\t")
            out[method] = found
    return out


def ask_game(cases, classpath: list, work: str, **exchange) -> Asked:
    """Every case put to the game in ``work``, as :class:`Asked`, or
    :class:`GameFailed` with the game's own words where it refused. The
    exchange is written by :func:`write_exchange`, ``exchange`` (its
    ``premises``, ``world`` and ``virtual``) passed through, and the Java
    run is :data:`PROBE_JAVA` itself, the work directory its own."""
    write_exchange(work, cases, **exchange)
    run = subprocess.run(
        [JRE, "-Xmx2G", "-XX:-OmitStackTraceInFastThrow",
         "-XX:+ShowCodeDetailsInExceptionMessages", "-cp", os.pathsep.join(classpath),
         PROBE_JAVA, work],
        cwd=work, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    failed = os.path.join(work, "answers.tsv.failed")
    if os.path.exists(failed):
        with open(failed, encoding="utf-8") as handle:
            raise GameFailed(f"the game side refused: {handle.read().strip()}")
    if run.returncode != 0:
        raise GameFailed(f"the Java run failed (exit {run.returncode}): it needs "
                         f"a JDK, which the launcher's runtime is:\n"
                         f"{run.stdout[-3000:]}")
    with open(os.path.join(work, "answers.tsv"), encoding="utf-8") as handle:
        found = read_answers(handle.read(), cases)
    with open(os.path.join(work, "premises.tsv"), encoding="utf-8") as handle:
        premises = read_premises(handle.read())
    with open(os.path.join(work, "overridden.txt"), encoding="utf-8") as handle:
        overrides = sum(1 for line in handle if line.strip())
    return Asked(found, premises, overrides)


# --------------------------------------------------------------------------
# Holding the model to the game
# --------------------------------------------------------------------------


class Disagreement(NamedTuple):
    case: Generated
    ask: str
    game: str
    model: str


def compare(cases, game) -> list:
    """Every question the model answers otherwise than the game."""
    found = []
    for made, said in zip(cases, game):
        model = answers(PlanView.of(made.cells, block_entities=made.tiles), made.asks,
                        made.center)
        for token, by_game, by_model in zip(made.asks, said, model):
            if by_game != by_model:
                found.append(Disagreement(made, token, by_game, by_model))
    return found


def _at_rest(token: str, said: str) -> bool:
    return said == ("none" if token.startswith("neighbor") else "same")


def _unseen(said: str) -> str:
    """An answer without the entity queries it made (``+saw:...``)."""
    return "+".join(part for part in said.split("+") if not part.startswith("saw:"))


def _rests(by_token: dict, cell: str) -> bool:
    """Whether the game finds the cell ``x,y,z`` of an item settle
    configuration at rest: every shape update ``same`` and its neighbor
    update ``none`` -- or, for a comparator, one lone tick whose run the
    game's tick answers ``same`` (a comparator in subtract mode with equal
    inputs schedules one at every neighbor update and changes nothing)."""
    at = "@" + cell
    for token, said in by_token.items():
        if not token.endswith(at):
            continue
        kind = token.split(":")[0].split("@")[0]
        if kind == "shape" and said != "same":
            return False
        if kind == "neighbor":
            neighbor = _unseen(said)
            if neighbor == "none":
                continue
            tick = by_token.get("tick" + at)
            if (tick is None or "+" in neighbor or not neighbor.startswith("tick:")
                    or _unseen(tick) != "same"):
                return False
    return True


def check_cases(cases, game) -> list:
    """What the game must say beyond agreeing with the model (gate 2): each
    hand case's stated answers; every family cell of a settle configuration
    at rest, but a twin's flipped load, which must not be -- an unpowered
    observer of a sensor settle configuration at rest where its shape update
    from the side it faces schedules its pulse (:data:`WATCHED`), since only
    a change of the cell it watches sends that update; and a trapdoor settle
    configuration of kind ``stood`` answered ``0``: the dust standing on a
    trapdoor its line opens does not survive it open; and every powered or
    activator rail of a rail settle configuration stored as the game
    computes it, a neighbor signal or its chain either way
    (:func:`rail_settle_rests`), but a twin's flipped rail, which must not
    be; and each rail update case's pose held to the game's own answers
    (:func:`rail_update_faults`), since which poses go unasked is the
    model's reading alone."""
    faults = []
    for made, said in zip(cases, game):
        by_token = dict(zip(made.asks, said))
        if made.sweep == "rail_update":
            faults.extend(rail_update_faults(made, by_token))
            continue
        if made.sweep in ("item_settle", "lectern_settle"):
            words = made.sweep.replace("_", " ")
            flipped = None if made.lamp is None else ",".join(map(str, made.lamp))
            cells = sorted({token.partition("@")[2] for token in made.asks})
            for cell in cells:
                rests = _rests(by_token, cell)
                if made.kind == "twin" and cell == flipped:
                    if rests:
                        faults.append(
                            f"{words} circuit {made.circuit}: the twin's flipped load "
                            f"at {made.lamp} is at rest in the game, so the twin proves "
                            f"nothing")
                elif not rests:
                    found = "; ".join(f"{token} = {answer_}"
                                      for token, answer_ in by_token.items()
                                      if token.endswith("@" + cell))
                    faults.append(f"{words} circuit {made.circuit} ({made.kind}): the "
                                  f"game does not find @{cell} at rest: {found}")
            continue
        if made.sweep == "rail_settle":
            flipped = None if made.lamp is None else ",".join(map(str, made.lamp))
            for token in made.asks:
                if not token.startswith("chain:f@"):
                    continue
                cell = token.partition("@")[2]
                stored = made.cells[tuple(map(int, cell.split(",")))]
                rests = rail_settle_rests(by_token, cell,
                                          stored.properties["powered"] == "true")
                if made.kind == "twin" and cell == flipped:
                    if rests:
                        faults.append(
                            f"rail settle circuit {made.circuit}: the twin's flipped rail "
                            f"at {made.lamp} is at rest in the game, so the twin proves "
                            f"nothing")
                elif not rests:
                    found = "; ".join(f"{token_} = {by_token[token_]}"
                                      for token_ in made.asks
                                      if token_.endswith("@" + cell))
                    faults.append(f"rail settle circuit {made.circuit} ({made.kind}): the "
                                  f"game does not find the rail @{cell} at rest, stored "
                                  f"powered={stored.properties['powered']}: {found}")
            continue
        if made.sweep in HAND_SWEEPS:
            for token, wanted in made.expect.items():
                if by_token[token] != wanted:
                    faults.append(
                        f"the hand case {made.name} expected {token} = {wanted}, the "
                        f"game answered {by_token[token]}: the expectation or the "
                        f"game changed; read the bytecode again")
        elif made.sweep in ("settle", "sensor_settle", "trapdoor_settle", "note_settle"):
            words = made.sweep.replace("_", " ")
            if made.kind == "stood":
                for token, answer_ in by_token.items():
                    if answer_ != "0":
                        faults.append(
                            f"{words} circuit {made.circuit} (stood): the game keeps the "
                            f"dust @{token.partition('@')[2]} on the trapdoor its line "
                            f"opens: {token} = {answer_}, where it must drop it")
                continue
            lamp = None if made.lamp is None else ",".join(map(str, made.lamp))
            watched = (_watched_tokens(made.cells) if made.sweep == "sensor_settle"
                       else frozenset())

            def rests(token, said):
                return _at_rest(token, said) or (token in watched and said == WATCHED)

            for token, answer_ in by_token.items():
                at = token.partition("@")[2]
                if made.kind == "twin" and at == lamp:
                    continue
                if not rests(token, answer_):
                    faults.append(
                        f"{words} circuit {made.circuit} ({made.kind}): the game does "
                        f"not find @{at} at rest: {token} = {answer_}")
            if made.kind == "twin":
                tokens = [token for token in made.asks
                          if token.partition("@")[2] == lamp]
                if all(rests(token, by_token[token]) for token in tokens):
                    faults.append(
                        f"{words} circuit {made.circuit}: the twin's flipped lamp at "
                        f"{made.lamp} is at rest in the game, so the twin proves "
                        f"nothing")
    return faults


def _formula_read(state) -> bool:
    """Whether a comparator reads ``state`` by the container formula alone:
    its block's rule is the plain one, or it is a single chest, which reads
    itself (``redstone.ANALOG_RULES``)."""
    rules = {redstone.ANALOG_RULES[simple] for simple in classes_of(state.name)
             if simple in redstone.ANALOG_RULES}
    return rules == {"container"} or (
        rules == {"chest"} and state.properties.get("type") == "single")


def arithmetic_faults(cases) -> list:
    """Gate 3, the model's own reading held apart from the comparator: for
    every ``analog:`` answer a committed ``analog`` case holds of a
    container a comparator reads by the formula alone, the formula
    (``redstone.container_strength``) over what the case's tile holds as
    the game loads it (``_plan.stored_items``) must be the game's answer --
    a single chest's only where nothing conducts over it, which blocks it."""
    faults = []
    for made in cases:
        if made.sweep != "analog":
            continue
        for token, said in zip(made.asks, made.game):
            if not token.startswith("analog:"):
                continue
            cell = tuple(int(part) for part in token.partition("@")[2].split(","))
            state = made.cells.get(cell)
            if state is None or not _formula_read(state):
                continue
            over = made.cells.get(_at(cell, "up"))
            if (_chest_family(state.name) and over is not None
                    and facts(over.name, over.properties).conductor):
                continue
            held = stored_items((made.tiles or {}).get(cell),
                                slots=block_entity_of(state.name)[1])
            if held.unread:
                faults.append(f"gate 3: analog {made.index}, {token}: the tile is not read "
                              f"({'; '.join(held.unread)})")
                continue
            found = redstone.container_strength(
                [(stack.count, stack.size) for stack in held.stacks], held.slots)
            if str(found) != _unseen(said):
                faults.append(f"gate 3: analog {made.index}, {token}: the game read "
                              f"{_unseen(said)}, the container formula over the tile "
                              f"{found}")
    return faults


# --------------------------------------------------------------------------
# Strata and the sample
# --------------------------------------------------------------------------


def _form(text: str) -> str:
    """The shape of a dust state's text: dot, cross, line, corner or other."""
    state = BlockState.parse(text)
    joined = [side for side in HORIZONTAL
              if state.properties.get(side, "none") != "none"]
    if not joined:
        return "dot"
    if len(joined) == 4:
        return "cross"
    if len(joined) == 2:
        return "line" if OPPOSITE[joined[0]] == joined[1] else "corner"
    return "other"


def _center_class(state) -> str:
    if state is None or state_text(state) == AIR:
        return "air"
    family = _family_word(state)
    if family is not None:
        return {"wall torch": "torch"}.get(family, family)
    if mechanics(state.name, state.properties).source:
        return "other source"
    if facts(state.name, state.properties).conductor:
        return "conductor"
    return "inert"


def _band(text: str) -> str:
    value = int(text)
    return "0" if value == 0 else "15" if value == 15 else "1-14"


def _neighbor_kind(text: str) -> str:
    return "+".join(part.split(":")[0].split("@")[0] for part in text.split("+"))


def stratum(made: Generated, said) -> str:
    """The case's stratum, from the game's answers: for a settle case, the
    features its circuit has (its stage kinds, its spine count, and whether
    a thrown lever leaves a lamp of its spine unchanged)."""
    by_token = dict(zip(made.asks, said))
    if made.sweep == "wire_shape":
        stored = made.cells[O]
        kind = _form(str(stored))
        stored_kind = kind if kind in ("dot", "cross") else "other"
        changed = any(answer_ != "same" for token, answer_ in by_token.items()
                      if token.startswith("shape:"))
        return (f"stored {stored_kind}, conn {_form(by_token['conn'])}, "
                f"shape {'changes' if changed else 'same'}")
    if made.sweep == "signal":
        return (f"center {_center_class(made.cells.get(O))}, best "
                f"{_band(by_token['best'])}, block "
                f"{'equals best' if by_token['block'] == by_token['best'] else 'apart'}")
    if made.sweep == "update":
        family = _family_word(made.cells[O])
        shapes = [answer_ for token, answer_ in by_token.items()
                  if token.startswith("shape:")]
        neighbor = by_token["neighbor"]
        rest = all(answer_ == "same" for answer_ in shapes) and neighbor == "none"
        return (f"{family}, {'at rest' if rest else 'changes'}, neighbor "
                f"{_neighbor_kind(neighbor)}, shape "
                f"{'same' if all(a == 'same' for a in shapes) else 'changes'}")
    if made.sweep == "analog":
        facing = made.cells[O].properties["facing"]
        return (f"rear {_rear_kind(made.cells, facing)}, cout "
                f"{_band_past(_unseen(by_token['cout']))}, neighbor "
                f"{_neighbor_kind(_unseen(by_token['neighbor']))}")
    if made.sweep == "item_update":
        return _item_stratum(made, by_token)
    if made.sweep == "sensor_update":
        return _sensor_stratum(made, by_token)
    if made.sweep == "trapdoor_update":
        return _trapdoor_stratum(made, by_token)
    if made.sweep == "lectern_analog":
        return _lectern_stratum(made, by_token)
    if made.sweep == "bulb_update":
        return _bulb_stratum(made, by_token)
    if made.sweep == "note_update":
        return _note_stratum(made, by_token)
    if made.sweep == "rail_update":
        return _rail_stratum(made, by_token)
    if made.sweep == "rail_turn":
        return _rail_turn_stratum(made)
    if made.sweep == "tnt_update":
        return _tnt_stratum(made, by_token)
    if made.sweep == "containers":
        center = made.cells.get(O)
        chain = classes_of(center.name) if center is not None else ()
        found = _unseen(by_token["cont"])
        kind = found if found.startswith("worldly:") else found.split(":")[0]
        return f"{chain[0] if chain else 'no class' if center else 'air'}, {kind}"
    return ""


def _band_past(text: str) -> str:
    """A comparator's output by band: ``0``, ``1-14``, ``15``, or past 15,
    which only a container whose stacks hold past their size gives."""
    value = int(text)
    return "past 15" if value > 15 else _band(text)


#: The model's analog rules as they stood when the fourteen sweeps before
#: the lectern's were committed, written out here as the families are, never
#: read from the model's growing ``redstone.ANALOG_RULES``: what
#: :func:`_read_whole` draws a ball's cells by, so a rule the model gains --
#: the lectern's -- moves no committed draw. The lectern's own sweeps draw
#: no ball.
COMMITTED_ANALOG_RULES = MappingProxyType({
    "HopperBlock": "container",
    "DispenserBlock": "container",
    "BarrelBlock": "container",
    "ShulkerBoxBlock": "container",
    "AbstractFurnaceBlock": "container",
    "BrewingStandBlock": "container",
    "ChestBlock": "chest",
    "CopperBulbBlock": "bulb",
})


def _analog_word(state) -> str | None:
    """How a comparator reads ``state``: ``state`` where the block's state
    alone says, the rule of :data:`COMMITTED_ANALOG_RULES` its classes
    name, ``world`` for any other analog block, None for a block with no
    analog signal."""
    if not mechanics(state.name, state.properties).analog:
        return None
    rules = [COMMITTED_ANALOG_RULES[simple] for simple in classes_of(state.name)
             if simple in COMMITTED_ANALOG_RULES]
    if rules:
        return rules[0]
    return "state" if _analog_number(state) else "world"


_ANALOG_NUMBERS: dict = {}


def _analog_number(state) -> bool:
    """Whether a comparator reads ``state`` by its state alone (a number in
    the game's own answers, ``fixtures.block_analog``)."""
    if not _ANALOG_NUMBERS:
        for name, properties, value in block_analog():
            if value is not None and value != -1:
                _ANALOG_NUMBERS[str(_state(BlockState(name, properties)))] = value
    return str(state) in _ANALOG_NUMBERS


def _pairs(cells: dict, cell, state) -> tuple | None:
    """The partner a chest half at ``cell`` reads with, where the cell its
    other half's side points at holds a half of its block facing its way
    and of the other kind; None where it reads alone."""
    props = state.properties
    if props.get("type", "single") == "single":
        return None
    at = _at(cell, _connected(props["facing"], props["type"]))
    partner = cells.get(at)
    if (partner is None or partner.name != state.name
            or partner.properties["type"] in ("single", props["type"])
            or partner.properties["facing"] != props["facing"]):
        return None
    return at


def _blocked(cells: dict, cell) -> bool:
    """Whether a conductor stands over the chest at ``cell``."""
    over = cells.get(_at(cell, "up"))
    return over is not None and facts(over.name, over.properties).conductor


def _rear_kind(cells: dict, facing: str) -> str:
    """What stands behind an analog case's comparator, as its stratum names
    it: a container, a double chest, a blocked chest (or one whose other
    half is), a state a comparator reads by its state alone, a bulb, a
    conductor with or without an analog block past it, or another block."""
    rear = _at(O, facing)
    state = cells.get(rear)
    if state is None:
        return "other"
    word = _analog_word(state)
    if word == "chest":
        partner = _pairs(cells, rear, state)
        if _blocked(cells, rear) or (partner is not None and _blocked(cells, partner)):
            return "blocked chest"
        return "container" if partner is None else "double chest"
    if word is not None:
        return {"container": "container", "bulb": "bulb", "state": "state"}.get(word, "other")
    if facts(state.name, state.properties).conductor:
        beyond = cells.get(_at(rear, facing))
        analog = beyond is not None and _analog_word(beyond) is not None
        return f"conductor {'with an analog block past it' if analog else 'without'}"
    return "other"


def _item_stratum(made, by_token: dict) -> str:
    """An item update case's stratum: a family's by the update sweep's rule;
    a chest's by what its horizontal neighbors are to it; a barrel's or a
    furnace's by whether a block entity stands over it and beside it."""
    center = made.cells[O]
    word = _family_word(center, ITEM_FAMILIES)
    shapes = [answer_ for token, answer_ in by_token.items() if token.startswith("shape:")]
    neighbor = _unseen(by_token["neighbor"])
    rest = all(answer_ == "same" for answer_ in shapes) and neighbor == "none"
    head = f"{word}, {'at rest' if rest else 'changes'}"
    if word in {PHASE2_FAMILIES[name] for name in PHASE2_CONTAINERS} and word != "chest":
        above = block_entity_of(made.cells[STEP['up']].name) if STEP["up"] in made.cells \
            else None
        beside = any(block_entity_of(made.cells[STEP[side]].name)
                     for side in HORIZONTAL if STEP[side] in made.cells)
        return (f"{head}, block entity over it {'yes' if above else 'no'}, beside it "
                f"{'yes' if beside else 'no'}")
    if word == "chest":
        found = sorted({_relation(center, side, made.cells.get(STEP[side]))
                        for side in HORIZONTAL} - {"none"})
        return f"{head}, beside it {'; '.join(found) or 'none'}"
    return (f"{head}, neighbor {_neighbor_kind(neighbor)}, shape "
            f"{'same' if all(a == 'same' for a in shapes) else 'changes'}")


def settle_features(circuit_cases) -> tuple:
    """The settle strata a circuit's configurations hold: every stage kind
    of its spines, its spine count, and ``unreached`` where a thrown lever
    leaves a lamp of its own spine as it is at rest."""
    rest = next(made for made in circuit_cases if made.kind == "rest")
    made = _CIRCUITS[rest.sweep](rest.circuit)
    features = {f"stage {kind}" for spine in made.spines for kind in spine.kinds}
    features.add(f"spines {len(made.spines)}")
    for active in circuit_cases:
        if active.kind != "worked":
            continue
        spine = next(s for s in made.spines if s.lever == active.driver)
        if any(active.loads[lamp] == rest.loads[lamp] for lamp in spine.lamps):
            features.add("unreached")
    return tuple(sorted(features))


def sample(sweep: str, cases, game) -> tuple:
    """``(sample, strata)``: the committed sample of ``sweep`` -- every hand
    case; elsewhere the lowest-index case of every stratum, then cases in
    index order up to the sweep's cap (for a settle sweep, whole circuits,
    the cap raised as far as :data:`COVER_MOST` allows where it does not
    cover every feature) -- and every stratum the sweep had. A cap below
    the strata refuses."""
    if sweep in HAND_SWEEPS:
        return tuple(range(len(cases))), ()
    if sweep in SETTLE_SWEEPS:
        by_circuit: dict = {}
        for position, made in enumerate(cases):
            by_circuit.setdefault(made.circuit, []).append(position)
        features = {number: settle_features([cases[p] for p in positions])
                    for number, positions in by_circuit.items()}
        strata = sorted({feature for found in features.values() for feature in found})
        chosen = set()
        for feature in strata:
            if not any(feature in features[number] for number in chosen):
                chosen.add(min(n for n in features if feature in features[n]))
        most = COVER_MOST.get(sweep, CAPS[sweep])
        if len(chosen) > most:
            raised = f", raised as far as {most}" if most != CAPS[sweep] else ""
            raise SystemExit(f"{sweep}: {len(chosen)} circuits cover its {len(strata)} "
                             f"strata, past its cap of {CAPS[sweep]}{raised}")
        for number in sorted(features):
            if len(chosen) >= CAPS[sweep]:
                break
            chosen.add(number)
        positions = [p for number in sorted(chosen) for p in by_circuit[number]]
        return tuple(positions), tuple(strata)
    strata_of = [stratum(made, said) for made, said in zip(cases, game)]
    strata = sorted(set(strata_of))
    if len(strata) > CAPS[sweep]:
        raise SystemExit(f"{sweep}: {len(strata)} strata, past its cap of "
                         f"{CAPS[sweep]}: raise the cap or the suite pays")
    chosen = set()
    seen = set()
    for position, found in enumerate(strata_of):
        if found not in seen:
            seen.add(found)
            chosen.add(position)
    for position in range(len(cases)):
        if len(chosen) >= CAPS[sweep]:
            break
        chosen.add(position)
    return tuple(sorted(chosen)), tuple(strata)


# --------------------------------------------------------------------------
# The fixture
# --------------------------------------------------------------------------

GETTER_WHY = ("Level-taking methods asked over a Level generated at run time that "
              "answers the case's blocks, block entities the game loaded from the "
              "case's tags, and every entity query with none, recording where each "
              "was asked; every other read throws. No server. tools/probe_level.py "
              "re-asks the committed update, item_update and analog cases inside the "
              "test server.")
#: Why the level stage did not run here, and where it is recorded.
LEVEL_WHY = ("asked by tools/probe_level.py, which records it in "
             "fixtures/level_stage.json: the motion questions, and this fixture's "
             "committed update, item_update and analog cases asked again inside the "
             "test server")
#: What the grid answers for a block entity, and for an entity query, in the
#: fixture's own words (``stages.getter``).
BLOCK_ENTITIES_WHY = ("loaded by the game's BlockEntity.loadStatic from each case's "
                      "tags, item components bound as a server binds them")
ENTITIES_WHY = ("none: every entity query answers an empty list, recorded where it "
                "was asked")

#: The sweeps phase 1 vendored, in their order.
PHASE1_SWEEPS = ("hand", "wire_shape", "signal", "update", "settle")

#: The sweeps gate 4 holds, in their order: all twenty-three, each as the
#: fixture holds it while the game asked is the fixture's -- but a sweep of
#: :data:`~fixtures.redstone_cases.NEW_SWEEPS` the fixture does not hold
#: yet, which is said to be new. Each classifies its cells by a table
#: written out here (:data:`PHASE1_FAMILIES`, :data:`PHASE2_FAMILIES`,
#: :data:`GROUP1_FAMILIES`, :data:`GROUP2_FAMILIES`, :data:`GROUP5_FAMILIES`,
#: :data:`GROUP8_FAMILIES`, :data:`GROUP10_FAMILIES`,
#: :data:`GROUP11_FAMILIES`),
#: so a family the model gains moves none of them.
HELD_SWEEPS = SWEEPS

#: Gate 4's words for a sweep of :data:`~fixtures.redstone_cases.NEW_SWEEPS`
#: the fixture it would replace does not hold.
NEW = "gate 4: the sweep {name} is new: the committed fixture does not hold it yet"

#: Gate 4's words for a sweep that moved.
MOVED = "the sweep {name} came out otherwise than committed: find why before writing"


def _cells_json(cells: dict, numbers: dict) -> list:
    return [[x, y, z, numbers[state_text(state)]]
            for (x, y, z), state in sorted(cells.items(),
                                           key=lambda item: (item[0][1], item[0][2],
                                                             item[0][0]))]


def _case_json(made: Case, numbers: dict) -> dict:
    out = {"sweep": made.sweep, "index": made.index}
    if made.sweep in HAND_SWEEPS:
        out["name"] = made.name
    if made.sweep in SETTLE_SWEEPS:
        out["circuit"] = made.circuit
        out["kind"] = made.kind
        out["driver"] = None if made.driver is None else list(made.driver)
    out["center"] = list(made.center)
    out["cells"] = _cells_json(made.cells, numbers)
    if made.tiles:
        out["tiles"] = tile_items(made.tiles)
    if made.sweep in SETTLE_SWEEPS:
        out["written"] = (None if made.written is None
                          else _cells_json(made.written, numbers))
    out["asks"] = list(made.asks)
    out["game"] = list(made.game)
    if made.sweep in HAND_SWEEPS:
        out["expect"] = dict(made.expect)
    if made.sweep in SETTLE_SWEEPS:
        out["loads"] = {",".join(map(str, cell)): made.loads[cell]
                        for cell in _ordered(made.loads)}
    return out


def _states_of(cases) -> list:
    found = set()
    for made in cases:
        for cells in (made.cells, made.written or {}):
            found.update(state_text(state) for state in cells.values())
    return sorted(found)


def _compact(value) -> str:
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False)


def compose(document: Redstone) -> str:
    """The fixture's text: its keys in a fixed order, the premises, the
    state table and the cases one to a line, so a regeneration diffs by
    case. The state table is the cases' own states, sorted."""
    states = _states_of(document.cases)
    numbers = {text: number for number, text in enumerate(states)}
    lines = ["{"]
    lines.append('  "generated_by": "tools/probe_redstone.py",')
    lines.append(f'  "game": {_compact(document.game)},')
    lines.append(f'  "data_version": {_compact(document.data_version)},')
    lines.append(f'  "facts_game": {_compact(document.facts_game)},')
    lines.append(f'  "stages": {_compact(document.stages)},')
    lines.append('  "premises": {')
    items = sorted(document.premises.items())
    for n, (method, found) in enumerate(items):
        comma = "," if n < len(items) - 1 else ""
        lines.append(f"    {_compact(method)}: {_compact(found)}{comma}")
    lines.append("  },")
    pools = document.pools
    lines.append('  "pools": {')
    keys = ["side", "signal", "footing", *(key for key in ITEM_POOLS if key in pools)]
    for n, key in enumerate(keys):
        comma = "," if n < len(keys) - 1 else ""
        lines.append(f"    {_compact(key)}: {_compact(pools[key])}{comma}")
    lines.append("  },")
    lines.append('  "states": [')
    for n, text in enumerate(states):
        comma = "," if n < len(states) - 1 else ""
        lines.append(f"    {_compact(text)}{comma}")
    lines.append("  ],")
    lines.append('  "sweeps": {')
    names = [name for name in SWEEPS if name in document.sweeps]
    for n, name in enumerate(names):
        comma = "," if n < len(names) - 1 else ""
        lines.append(f"    {_compact(name)}: {_compact(document.sweeps[name])}{comma}")
    lines.append("  },")
    lines.append('  "cases": [')
    for n, made in enumerate(document.cases):
        comma = "," if n < len(document.cases) - 1 else ""
        lines.append(f"    {_compact(_case_json(made, numbers))}{comma}")
    lines.append("  ]")
    lines.append("}")
    return "\n".join(lines) + "\n"


def _committed(made: Generated, said) -> Case:
    return Case(made.sweep, made.index, made.center, made.cells, made.asks, tuple(said),
                name=made.name, expect=made.expect, circuit=made.circuit,
                kind=made.kind, driver=made.driver, written=made.written,
                loads=made.loads, tiles=made.tiles or None)


def sweep_record(sweep: str, cases, game, chosen, strata) -> dict:
    """A sweep's entry: its seed, its count, the sample's size, the digests
    of every case's inputs and answers, and its strata."""
    record = {"seed": SWEEP_IDS[sweep]}
    if sweep in SETTLE_SWEEPS:
        record["count"] = len({made.circuit for made in cases})
        record["sample"] = len({cases[p].circuit for p in chosen})
        record["configurations"] = len(cases)
    else:
        record["count"] = len(cases)
        record["sample"] = len(chosen)
    record["inputs"] = digest(inputs_line(made.sweep, made.index, made.center,
                                          made.cells, made.asks, made.tiles)
                              for made in cases)
    record["answers"] = digest(answers_line(made.sweep, made.index, said)
                               for made, said in zip(cases, game))
    record["strata"] = list(strata)
    return record


def read_back(text: str) -> Redstone:
    """The composed text read back, every case answered again by the model
    and the text composed again: refused unless all of it comes out as
    it went in."""
    document = read_redstone(text=text)
    for made in document.cases:
        model = answers(PlanView.of(made.cells, block_entities=made.tiles), made.asks,
                        made.center)
        if tuple(model) != made.game:
            token = next(t for t, g, m in zip(made.asks, made.game, model) if g != m)
            raise SystemExit(f"read back, {made.sweep} {made.index} answers {token} "
                             f"otherwise than it was composed with")
    if compose(document) != text:
        raise SystemExit("the fixture read back composes to another text")
    return document


#: The :data:`SENSOR_PREMISES`, :data:`TRAPDOOR_PREMISES` and
#: :data:`GROUP5_PREMISES` methods no sweep asks the grid, even through
#: another: an observer's own tick and its ``onPlace``, the daylight
#: detector's ticker and what it runs, a trapdoor's toggle by hand, its
#: shape, the ladder's and the climb over one, a lectern's page turn and the
#: tick that clears it, and the copper bulb's update, which acts only on a
#: ``ServerLevel`` (:data:`BULB_UNASKED`), and a note block's ``playNote`` and
#: ``triggerEvent``, the sound a rise plays (:data:`NOTE_UNASKED`), the plain
#: rail's ``updateState``, and the TNT's ``onPlace``, ``prime`` and
#: ``wasExploded`` and the primed entity's ``tick`` and ``explode``
#: (:data:`GROUP11_PREMISES`). A digest
#: of one that moves is held by no answer here, so
#: :func:`premise_changes` says the rules' game runs decide it, a prompt to
#: read the bytecode again.
UNASKED_PREMISES = frozenset({
    ("net.minecraft.world.level.block.ObserverBlock", "tick"),
    ("net.minecraft.world.level.block.ObserverBlock", "onPlace"),
    ("net.minecraft.world.level.block.DaylightDetectorBlock", "updateSignalStrength"),
    ("net.minecraft.world.level.block.DaylightDetectorBlock", "tickEntity"),
    ("net.minecraft.world.level.block.DaylightDetectorBlock", "getTicker"),
    ("net.minecraft.world.level.block.TrapDoorBlock", "useWithoutItem"),
    ("net.minecraft.world.level.block.TrapDoorBlock", "toggle"),
    ("net.minecraft.world.level.block.TrapDoorBlock", "getShape"),
    ("net.minecraft.world.level.block.LadderBlock", "getShape"),
    ("net.minecraft.world.entity.LivingEntity", "trapdoorUsableAsLadder"),
    ("net.minecraft.world.level.block.LecternBlock", "tick"),
    ("net.minecraft.world.level.block.LecternBlock", "signalPageChange"),
    ("net.minecraft.world.level.block.LecternBlock", "changePowered"),
    ("net.minecraft.world.level.block.CopperBulbBlock", "neighborChanged"),
    ("net.minecraft.world.level.block.CopperBulbBlock", "onPlace"),
    ("net.minecraft.world.level.block.CopperBulbBlock", "checkAndFlip"),
    ("net.minecraft.world.level.block.NoteBlock", "playNote"),
    ("net.minecraft.world.level.block.NoteBlock", "triggerEvent"),
    ("net.minecraft.world.level.block.RailBlock", "updateState"),
    ("net.minecraft.world.level.block.TntBlock", "onPlace"),
    ("net.minecraft.world.level.block.TntBlock", "prime"),
    ("net.minecraft.world.level.block.TntBlock", "wasExploded"),
    ("net.minecraft.world.entity.item.PrimedTnt", "tick"),
    ("net.minecraft.world.entity.item.PrimedTnt", "explode"),
})


#: The ported methods a sweep asks only in part, so that a digest of one that
#: moves may have moved in the half no answer here holds: the note block's
#: ``neighborChanged``, whose neighbor update ``note_update`` asks only where
#: the note block rests, never the write of ``powered`` a change makes
#: (:data:`NOTE_UNASKED`); and the powered rail's ``updateState`` and the
#: base rail's ``neighborChanged``, which ``rail_update`` asks only where
#: the rail rests or is removed, never where its ``powered`` moves
#: (:data:`RAIL_UNASKED`); and the TNT's ``neighborChanged``, which
#: ``tnt_update`` asks only where no neighbor signal reaches it, never the
#: priming (:data:`TNT_UNASKED`). :func:`premise_changes` says the sweep and the
#: rules' game runs decide it, a prompt to read the bytecode again.
PARTLY_ASKED_PREMISES = frozenset({
    ("net.minecraft.world.level.block.NoteBlock", "neighborChanged"),
    ("net.minecraft.world.level.block.PoweredRailBlock", "updateState"),
    ("net.minecraft.world.level.block.BaseRailBlock", "neighborChanged"),
    ("net.minecraft.world.level.block.TntBlock", "neighborChanged"),
})


def premise_changes(found: dict, path: str) -> list:
    """Every ported method whose bytecode digest differs from the committed
    fixture's, in words: informational, never a gate. A method the fixture
    does not digest is new to it, and one the run did not digest is gone;
    a method of :data:`UNASKED_PREMISES` is decided by the rules' game runs,
    since no sweep asks it, one of :data:`PARTLY_ASKED_PREMISES` by the
    sweep and the game runs both, and every other by the sweeps."""
    try:
        with open(path, encoding="utf-8") as handle:
            committed = json.load(handle).get("premises", {})
    except (OSError, ValueError):
        return []
    lines = []
    for method in sorted(set(found) | set(committed)):
        if found.get(method) != committed.get(method):
            owner, _, short_name = method.split("(")[0].rpartition(".")
            short = f"{owner.rsplit('.', 1)[-1]}.{short_name}"
            if method not in committed:
                what = "is new to the fixture"
            elif method not in found:
                what = "is gone since the fixture"
            else:
                what = "changed since the fixture"
            if (owner, short_name) in UNASKED_PREMISES:
                lines.append(f"{short} {what}: no sweep asks it, so the rules' "
                             f"game runs decide; read its bytecode again")
            elif (owner, short_name) in PARTLY_ASKED_PREMISES:
                lines.append(f"{short} {what}: the sweep asks it only in part, so "
                             f"the sweep and the rules' game runs decide; read its "
                             f"bytecode again")
            else:
                lines.append(f"{short} {what}: the sweep decides")
    return lines


class Unheld(Exception):
    """Gate 4 cannot hold the sweeps to the fixture a run would
    replace: it is the game's own and cannot be read back, or which game's
    it is cannot be told. Nothing is written."""


def held_fixture(path: str, version: str):
    """``(fixture, note)`` for gate 4: the fixture at ``path`` read back
    (:func:`~fixtures.redstone_cases.read_redstone`) where it is
    ``version``'s, with no note; ``(None, note)`` where there is no file
    there or it is another game's, since a new game may move any answer.
    :class:`Unheld` where which game's it is cannot be read, or where it is
    ``version``'s and does not read back: a gate that passed over a file it
    could not read would say the sweeps held when nothing was
    compared."""
    shown = _shown(path)
    if not os.path.exists(path):
        return None, f"gate 4: no fixture at {shown}, so nothing holds the sweeps"
    try:
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        game = json.loads(text).get("game")
    except (OSError, UnicodeDecodeError, ValueError, AttributeError) as broken:
        raise Unheld(f"gate 4: the fixture at {shown} cannot be read ({broken}), so "
                     f"the sweeps cannot be held to it: restore it or move it "
                     f"aside; nothing written") from None
    if not isinstance(game, str):
        raise Unheld(f"gate 4: the fixture at {shown} names no game it was asked of, so "
                     f"the sweeps cannot be held to it: restore it or move it "
                     f"aside; nothing written")
    if game != version:
        return None, (f"gate 4: the fixture at {shown} is {game}'s, not {version}'s: "
                      f"the sweeps are held only to a fixture of the game asked")
    try:
        return read_redstone(text=text), None
    except (NBTError, ValueError) as broken:
        raise Unheld(f"gate 4: the fixture at {shown} is {version}'s and does not read "
                     f"back ({broken}), so the sweeps cannot be held to it: "
                     f"restore it or move it aside; nothing written") from None


#: A sweep record's keys, in the order a difference is named.
_RECORD_KEYS = ("seed", "count", "sample", "configurations", "inputs", "answers",
                "strata")


def _record_parting(now: dict, then: dict) -> str | None:
    """Where a sweep's record parts from the committed one, in words."""
    keys = [*_RECORD_KEYS, *sorted((set(now) | set(then)) - set(_RECORD_KEYS))]
    for key in keys:
        one, other = now.get(key, "nothing"), then.get(key, "nothing")
        if one == other:
            continue
        if key == "strata" and isinstance(one, list) and isinstance(other, list):
            gained = sorted(set(one) - set(other))
            lost = sorted(set(other) - set(one))
            return (f"its strata: {len(other)} committed, {len(one)} now; new "
                    f"{gained[:3]}, gone {lost[:3]}")
        return f"its record's {key}: {other!r} committed, {one!r} now"
    return None


def _case_parting(now: tuple, then: tuple) -> str | None:
    """Where a sweep's committed cases part from the fixture's, in words."""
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


def new_sweeps(committed: Redstone) -> tuple:
    """The sweeps of :data:`HELD_SWEEPS` that ``committed`` does not hold
    and :data:`~fixtures.redstone_cases.NEW_SWEEPS` names: the only sweeps
    gate 4 lets be absent from it."""
    return tuple(name for name in HELD_SWEEPS
                 if name not in committed.sweeps and name in NEW_SWEEPS)


def sweeps_moved(document: Redstone, committed: Redstone) -> list:
    """Gate 4: ``(sweep, where)`` for each sweep of :data:`HELD_SWEEPS`
    whose record -- its seed, counts, digests and strata -- or whose
    committed cases, read back as :class:`~fixtures.redstone_cases.Case`
    values, part from what ``committed`` holds of it, in that order; and
    for each that ``committed`` holds no record of, but one of
    :data:`~fixtures.redstone_cases.NEW_SWEEPS` (:func:`new_sweeps`), which
    is held as any other from the first fixture that records it. The state
    table may be numbered otherwise: a case holds states, not their
    numbers, so the comparison is by content."""
    moved = []
    for name in HELD_SWEEPS:
        if name not in committed.sweeps:
            if name not in NEW_SWEEPS:
                moved.append((name, "the committed fixture holds no record of it"))
            continue
        if name not in document.sweeps:
            moved.append((name, "this run made no record of it"))
            continue
        where = _record_parting(document.sweeps[name], committed.sweeps[name])
        if where is None:
            where = _case_parting(
                tuple(case for case in document.cases if case.sweep == name),
                tuple(case for case in committed.cases if case.sweep == name))
        if where is not None:
            moved.append((name, where))
    return moved


def _new_file_mode() -> int:
    """The mode ``open()`` gives a file it creates: ``0o666`` less the
    process's umask (read by setting it and putting it back)."""
    mask = os.umask(0)
    os.umask(mask)
    return 0o666 & ~mask


def write_fixture(path: str, text: str) -> None:
    """``text`` written whole over ``path`` by ``atomic_write``, which keeps
    the mode of a file it replaces; a file it creates is given the mode a
    new file is given, where ``mkstemp`` alone would leave ``0o600``."""
    existed = os.path.exists(path)
    atomic_write(path, text.encode("utf-8"))
    if not existed:
        os.chmod(path, _new_file_mode())


def _show(made: Generated) -> str:
    cells = ", ".join(f"{cell} {state}" for cell, state in made.cells.items())
    return f"{made.sweep} {made.index}" + (f" ({made.name})" if made.name else "") + \
        f": {cells}"


def _shown(path: str) -> str:
    """``path`` as the run prints it: from the repository's root where it
    has a way there, as given where it has none -- on Windows a path on
    another drive than the checkout (a temporary directory on ``C:``, the
    checkout on ``D:``), where ``relpath`` raises ``ValueError``, after the
    fixture is already written."""
    try:
        return os.path.relpath(path, REPO_ROOT)
    except ValueError:
        return path


def stale_tables(version: str) -> str | None:
    """Why the generated tables the probe reads are not ``version``'s --
    the block facts (``block_facts``, ``block_registry``) and the item
    registry, which sizes every stack -- or None where they are."""
    stale = [f"the generated facts are {GAME_VERSION}'s"] if GAME_VERSION != version else []
    if item_registry.GAME_VERSION != version:
        stale.append(f"the item registry is {item_registry.GAME_VERSION}'s")
    if not stale:
        return None
    return (f"{' and '.join(stale)}, not {version}'s: rerun probe_block_shapes.py "
            f"--version {version} and generate_item_registry.py --version {version} "
            f"first")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--version", required=True,
                        help="an installed game version, e.g. 26.3")
    parser.add_argument("--check", action="store_true",
                        help="compare and compose, and write nothing")
    parser.add_argument("--out", default=FIXTURE_REDSTONE, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)

    stale = stale_tables(args.version)
    if stale:
        print(stale, file=sys.stderr)
        return 2
    classpath, version_info = game_classpath(args.version)
    game_id, data_version = str(version_info["id"]), int(version_info["world_version"])
    if (game_id != GAME_VERSION or data_version != DATA_VERSION
            or data_version != item_registry.DATA_VERSION):
        print(f"the jar is {game_id} (DataVersion {data_version}) and the generated "
              f"facts are {GAME_VERSION}'s ({DATA_VERSION}), the item registry "
              f"{item_registry.GAME_VERSION}'s ({item_registry.DATA_VERSION}): rerun "
              f"probe_block_shapes.py and generate_item_registry.py first",
              file=sys.stderr)
        return 2

    started = time.monotonic()
    pools = make_pools()
    by_sweep = {}
    for sweep in SWEEPS:
        made_at = time.monotonic()
        try:
            by_sweep[sweep] = sweep_cases(sweep, pools)
        except Unsettled as unsettled:
            print(f"the model could not settle a settle circuit, which the grammar "
                  f"makes feed-forward: {unsettled}", file=sys.stderr)
            return 1
        except Unrefused as unrefused:
            print(f"the model judged what a trapdoor its circuit opens drops: "
                  f"{unrefused}; nothing asked", file=sys.stderr)
            return 1
        print(f"  {sweep}: {len(by_sweep[sweep])} cases made in "
              f"{time.monotonic() - made_at:.1f} s", file=sys.stderr)
    every = [made for sweep in SWEEPS for made in by_sweep[sweep]]
    updates = by_sweep["trapdoor_update"]
    print(UNASKED.format(count=sum("neighbor" not in made.asks for made in updates),
                         cases=len(updates)))
    bulbs = bulb_poses(by_sweep["bulb_update"])
    print(BULB_UNASKED.format(cases=len(by_sweep["bulb_update"]), **bulbs))
    if bulbs["unknown"]:
        print(f"the model cannot say whether {bulbs['unknown']} bulb update centers are "
              f"powered, which the sweep draws so that it can; nothing asked",
              file=sys.stderr)
        return 1
    notes = by_sweep["note_update"]
    poses = note_poses(notes)
    print(NOTE_UNASKED.format(cases=len(notes), **poses))
    noted = note_faults(notes)
    if noted:
        print(f"the note update sweep's draw is not what it must be, {len(noted)} "
              f"faults; nothing asked", file=sys.stderr)
        for fault in noted[:20]:
            print(f"  {fault}", file=sys.stderr)
        return 1
    rails = by_sweep["rail_update"]
    rail_counts = rail_poses(rails)
    print(RAIL_UNASKED.format(cases=len(rails),
                              asked=sum("neighbor" in made.asks for made in rails),
                              **rail_counts))
    railed = rail_faults(rails) + wet_rails(by_sweep["rail_settle"])
    if railed:
        print(f"the rail sweeps' draw is not what it must be, {len(railed)} faults; "
              f"nothing asked", file=sys.stderr)
        for fault in railed[:20]:
            print(f"  {fault}", file=sys.stderr)
        return 1
    charges = by_sweep["tnt_update"]
    print(TNT_UNASKED.format(cases=len(charges), **{
        key: value for key, value in tnt_poses(charges).items() if key != "unknown"}))
    primed = tnt_faults(charges)
    if primed:
        print(f"the TNT update sweep's draw is not what it must be, {len(primed)} "
              f"faults; nothing asked", file=sys.stderr)
        for fault in primed[:20]:
            print(f"  {fault}", file=sys.stderr)
        return 1
    unasked = unasked_faults(updates)
    if unasked:
        print(f"the model leaves {len(unasked)} trapdoor updates unasked that the game "
              f"would answer without a sound; nothing asked", file=sys.stderr)
        for fault in unasked[:20]:
            print(f"  {fault}", file=sys.stderr)
        return 1
    missing = asked_kinds(every) - set(KINDS)
    if missing:
        print(f"the probe asks {sorted(missing)}, which no dispatcher answers",
              file=sys.stderr)
        return 1

    work = tempfile.mkdtemp(prefix="heaton-voxel-redstone-")
    try:
        asked_at = time.monotonic()
        print(f"asking {args.version} {len(every)} cases ...", file=sys.stderr)
        try:
            said, premises, overrides = ask_game(every, classpath, work)
        except GameFailed as failed:
            print(failed, file=sys.stderr)
            return 2
        print(f"  the game answered in {time.monotonic() - asked_at:.1f} s, over a "
              f"grid level overriding {overrides} methods of Level", file=sys.stderr)
    finally:
        shutil.rmtree(work, ignore_errors=True)

    game = {}
    at = 0
    for sweep in SWEEPS:
        game[sweep] = said[at:at + len(by_sweep[sweep])]
        at += len(by_sweep[sweep])

    disagreements = []
    for sweep in SWEEPS:
        compared_at = time.monotonic()
        disagreements.extend(compare(by_sweep[sweep], game[sweep]))
        print(f"  {sweep}: the model answered {len(by_sweep[sweep])} cases in "
              f"{time.monotonic() - compared_at:.1f} s", file=sys.stderr)
    faults = check_cases(every, said)
    for line in premise_changes(premises, args.out):
        print(line)
    if disagreements or faults:
        print(f"{len(disagreements)} answers disagree with the game, and "
              f"{len(faults)} of the game's answers are not what the cases need; "
              f"nothing written")
        for each in disagreements[:LISTED]:
            print(f"  {_show(each.case)}\n    {each.ask}: the game {each.game}, the "
                  f"model {each.model}")
        for fault in faults[:20]:
            print(f"  {fault}")
        return 1

    stood = [made for made in by_sweep["trapdoor_settle"] if made.kind == "stood"]
    print(STOOD.format(count=len(stood), circuits=len(
        {made.circuit for made in by_sweep["trapdoor_settle"]})))
    sweeps = {}
    committed = []
    for sweep in SWEEPS:
        chosen, strata = sample(sweep, by_sweep[sweep], game[sweep])
        sweeps[sweep] = sweep_record(sweep, by_sweep[sweep], game[sweep], chosen, strata)
        committed.extend(_committed(by_sweep[sweep][p], game[sweep][p]) for p in chosen)
    document = Redstone(
        GAME_VERSION, DATA_VERSION, GAME_VERSION,
        {"getter": {"ran": True, "level": "grid", "block_entities": BLOCK_ENTITIES_WHY,
                    "entities": ENTITIES_WHY, "why": GETTER_WHY},
         "level": {"ran": False, "why": LEVEL_WHY}},
        premises, pools_json(pools), (), sweeps, tuple(committed))
    text = compose(document)
    composed = read_back(text)
    for sweep in SWEEPS:
        record = sweeps[sweep]
        print(f"  {sweep}: {record.get('configurations', record['count'])} cases, "
              f"{record['sample']} kept, {len(record['strata'])} strata")
    arithmetic = arithmetic_faults(composed.cases)
    if arithmetic:
        print(f"{len(arithmetic)} committed analog answers are not the container formula "
              f"over their tiles; nothing written")
        for fault in arithmetic[:20]:
            print(f"  {fault}")
        return 1
    try:
        held, unheld = held_fixture(args.out, args.version)
    except Unheld as refused:
        print(refused)
        return 1
    if held is None:
        print(unheld)
    else:
        moved = sweeps_moved(composed, held)
        if moved:
            for name, where in moved:
                print(MOVED.format(name=name))
                print(f"  {where}")
            print("nothing written")
            return 1
        new = new_sweeps(held)
        for name in HELD_SWEEPS:
            if name in new:
                print(NEW.format(name=name))
            else:
                print(f"gate 4: the sweep {name} came out as committed")
    size = len(text.encode("utf-8"))
    if args.check:
        print(f"the model agrees with {args.version} on every case; --check: "
              f"nothing written ({size} bytes composed, "
              f"{time.monotonic() - started:.0f} s)")
        return 0
    write_fixture(args.out, text)
    print(f"the model agrees with {args.version} on every case; wrote "
          f"{_shown(args.out)} ({size} bytes, "
          f"{time.monotonic() - started:.0f} s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
