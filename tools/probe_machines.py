#!/usr/bin/env python3
"""Run machine layouts in the game's own test server and vendor its verdicts.

The game is the oracle for whether a machine behaves: nothing here judges a
machine by its own model. This
is the steward's tool that asks it: it compiles the cases -- the harness's
own self-tests (family ``bench``), the part rigs of
``craft.build.machines.rigs`` (``parts``), its piston rigs (``motion``) and
the sample instances of every rule in ``craft.build.machines.catalog``
(each rule's own family) -- places
every case's copies in the 26.3 test server through ``game_harness.py``
and ``gametest/Bench.java`` (protocol 2), reads every copy back, judges it
against its scenario, holds the whole run to eight gates, and only then
writes the family fixtures ``fixtures/machines/<family>.json`` and the
generated ``heaton_voxel/craft/build/machines/proven.py``. A fault anywhere
stops the run with every other fault listed, and nothing is written.

**Cases.** A layout and a scenario at one turn and hand
(``scenario.Case``), compiled two ways: a layout that is no circuit by
``scenario.compile_cases``, turning the schematic (the self-tests), and a
circuit by :func:`compile_circuit_cases`, turning the circuit itself through
``Circuit.turned`` -- the layout the writer will paste. A rule's verdict is
pinned to its unturned layout's digest and records the turned layout that
ran (``placed``). The rigs run in the identity frame only; a catalog rule
in all eight.

**Where the copies stand** (:func:`plan_sweep`, :func:`plan_launch`). The
default wire evaluator meets its neighbors in a ``HashSet``'s order and a
piston clears its cells in a ``HashMap``'s, and a site's position fixes
both (``scenario.hash_class``). The runner draws its own test corner at
random each launch, so it cannot walk a layout through the classes: each
case is a 1x1x1 token test, and the driver places the copies itself at
positions planned here. A layout holding dust or a piston runs 272 copies an
execution -- one at each of the 256 interior classes, sixteen rows of
sixteen with an odd pitch, and sixteen seamed residues; any other layout
reaches no position-ordered collection and runs one copy an execution, its
verdict holding at every site. Every execution is shifted by ``(250, 0,
2182)`` -- exactly ``2**21`` of hash -- so each class runs at ten places
with one residue. Where the seam rows fall turns on the region's x, so a
second scenario of one layout at one frame stands its seamed copies at the
residues the first's stood at, packed into rows (``plan_sweep(seamed_at=)``):
a verdict holds at the residues every scenario of it ran at, and two
scenarios seamed apart would leave it none. ``fixtures/machines/canes.json``
was vendored before this alignment: its two- and three-column cane farms'
``harvest`` and ``staggered`` stood at disjoint residues, so those sixteen
verdicts name no seamed residue, and a farm at a seamed site is ``static``
until it is shifted onto an interior one. A rerun of ``--family canes``
stands them together, moving the seams of those records and of their
verdicts in ``proven.py`` and nothing of any other family. A run that must stand a copy
at a given seamed residue (the bench's, for the site a layout will stand
at) names it among
``residues``: one more copy an execution at each, labeled ``r00``,
``r01``, ..., in rows of their own after the seams; a vendoring run names
none, so no committed plan moves. The copies stand on the flat test world's sandstone, the
margin layer at y 4; mock players stand on the gap lines between the rows
as :data:`PLAYER_REACH` says the readiness of fresh chunks needs, which
``--calibrate`` measures. Cases are batched by test environment, at most
``50 // repeats`` cases and :data:`CHUNKS_PER_BATCH` forced chunks a batch,
and a case that sets the clock in a batch of its own. The runner runs a
launch's batches in an order new to each launch -- the order of a hash map
whose keys hash by identity (``GameTestBatchFactory.divideIntoBatches``,
javap 26.3) -- so every launch's server is given :data:`SERVER_HEAP`,
measured over the worst order there is: every heavy batch back to back,
or the ``--heap`` a run names, which moves no verdict.

**Judgment** (:func:`evaluate`, :func:`judge`). Each copy's result is
normalized to its trace (:func:`normalize`): what the game did at each
scenario tick, at the layout's cells, its position and the run's identity
left out. A copy holds when every assertion of the scenario holds, every
lever or button it worked was there, and its wake changed exactly the cells
asked. An observation counts from the last stimulus, and one whose step
began after that stimulus's tick and found its condition already holding on
its first reading shows only that it arose by then: its measure is unknown,
an ``Expect`` read past its window fails, and a ``Delay`` fails. A ``Still``
holds where the box came still within its window, and measures the ticks
from the stimulus to the first of its two still readings wherever its
first reading was taken at or before the stimulus or showed the box still
moving; one whose first reading came after the stimulus and was already
still holds with its measure unknown. A put the
game would not take from a player is the case's failure, as a use that met
no lever is; a ``Holds`` holds where the container's items, totaled by id,
give its count (no container there is its failure), and a ``Lying`` the
same of the item entities in its box; and a wake counts, besides every cell
whose state it changed, every block entity whose saved data changed that
the game says is neither a container nor ticked by its block (the driver's
``counted``). A case
**passes** when every copy of every execution held and their traces are
one, or several where the case may differ by chance (a dropped item, an
entity, a dispenser holding anything, a dropper firing at no container, a
daylight detector on the game time's beat, a growth's random ticks,
:func:`deterministic_required`); it
**varies** when every copy held but a case that must be identical split;
it **fails** otherwise. The play table is every property a passing case
changed after its wake, the build's properties (``scenario.NEVER_PLAY``)
left out; a case whose wake records without judging (the bench's own)
never showed its machine at rest, so it teaches the table nothing.

**The gates**, every fault of every gate collected before anything stops:

1. *harness*: a server that ran out of memory, as its log says, or stopped
   with no report written; ``game_harness.check_run`` -- the server's exit,
   one result and one report entry per execution, protocol, mode, game,
   every fault the driver met, the copies as planned -- and the dimension,
   the bench's game rules, the clock and the weather as each test ran, each
   as the driver recorded it (a value it left out is a fault); and every
   copy the plan stood judged, so a verdict's launches, repeats and copies
   are the runs there were;
2. *placement*: every copy's hash, class and wire-set order as the model
   says, and its ``_placed`` snapshot the layout in its margin state for
   state, a structure void read as the air the game leaves there; every
   block entity the layout holds placed there, readable, with every key
   and value but its ``id`` as the layout gives it, compared as parsed NBT
   (a key the game dropped is one it did not read); and every entity the
   layout holds standing in its cell as ``Occupant.read`` reads the
   layout's, and no other entity in the box;
3. *expectations*: a ``bench`` or ``parts`` case whose verdict is not the
   one it expects, ``bench.locational`` not split as
   :func:`predict_locational` says, ``bench.clear_order`` not split as
   :func:`predict_clear` says, a copy of ``bench.ticker_race`` or
   ``bench.ticker_race_2`` whose middle hopper took another item than
   :func:`predict_ticker` names, a ``motion`` rig whose verdict is not the
   one it expects, a ``motion`` twin whose first failure in any copy is not
   the step, cell and finding ``rigs.MOTION_TWIN_FAILS`` names
   (:func:`twin_faults`), and in any family a case expected to
   fail in which any copy held. A catalog case expected to pass that fails
   is no fault: it is vendored as the ``fail`` it is and printed first,
   under "findings";
4. *calibration* (``bench``): the measurement no longer supports
   :data:`PLAYER_REACH`;
5. *same game, same case*: a committed case of the game being run whose
   verdict moved, or whose trace moved where it is no chance
   (:func:`trace_by_chance`: a daylight detector's case or a growth's
   records a trace or None as its copies happened to agree), unless
   ``--replace`` names it;
6. *one game, one driver*: every fixture composed names one game, one
   DataVersion, one set of feature flags, one ``Bench.java`` digest and one
   protocol -- which a run that vendors nothing prints as notes, since it
   writes none of them, as it does what it finds before the launches;
7. *readback*: the composed ``proven.py`` imported answers every composed
   case, its play table is the union of the fixtures', its class table
   the fixtures' classes, its tiling table the fixtures' tilings, and its
   text says none of the words
   ``tests/test_machine_words.py`` bars;
8. *motion* (:func:`motion_faults`), for every case whose scenario has a
   pose -- a ``Snapshot`` taken in the tick a ``Still`` ends: the motion
   model (``heaton_voxel.craft.motion``, imported at the call) replays the
   travels the game showed between each two poses, every piston base whose
   ``extended`` flipped, over the earlier pose, and must leave every cell
   they moved as the game did; it must call no travel the game made
   blocked or unjudged; no block may stand outside the footprint the hash
   classes were taken with or in the margin; a pose's snapshot must be read
   one tick after its ``Still`` was satisfied, or nothing is compared at
   it, which is the fault; every copy must read the same poses and show
   the same travels at each; a ``motion`` rig's travels must be
   ``rigs.MOTION_TRAVELS``'s and a catalog case's declared strokes shown,
   which a case whose scenario reads no pose fails, having shown none;
   and each travel ``rigs.MOTION_HELD`` says the game refused must be
   ``Blocked`` in the model where it is asked of the layout as placed, its
   partner's not; and at a flight pose -- a pose named for a flight the
   case's circuit declares, or for it and ``_`` and a number -- the
   declared flight replayed by ``motion.flight`` over the pose before must
   leave every cell the game moved, and every cell it wrote, as the game
   did, and a case expected to pass must fly the declared cycles whole to
   a stop, each declared flight shown at a pose of its own. A run that
   judged a case with a pose ends ``gate 8: {n} travels of {m} cases
   replayed, {k} still poses with none``, with ``{f} flights, `` before
   the last count where it replayed one. What the gate
   does not hold: whether a piston should have moved, which is the rest
   rule's, and a travel the game refused anywhere ``MOTION_HELD`` does not
   name (nothing flipped, so nothing is replayed), which the level stage
   holds of the resolver.

Every case is built at the running game's DataVersion, so a new game's
first run builds what it runs -- but for a layout holding a block entity,
which only a DataVersion ``tools/probe_contents.py`` has read the game's
block entities at can hold: such a case is refused, naming the probe to run
first. So, before any launch, is a family the run would compose that holds
one, where the run picked only cases holding none: a run that would vendor
refuses, and one that vendors nothing notes it, runs what it picked and
composes the rest, that family's committed fixture standing for it. A run
refuses before any launch a case the
protocol cannot run -- a layout brought in at another DataVersion than the
game's; a layout holding an entity no contents value reads, naming the
phase that brings it; and outside ``bench`` a layout whose hoppers act on
one container in the order the game ticks block entities
(``scenario.ticker_ordered``), which a world sets as it loads a chunk and
no hash class covers -- and a plan that cannot stand: a row of
copies deeper than the players' reach covers.

Each record a fixture keeps also says, where its layout holds a block
entity or an entity, what the game was handed of them (``rendered``,
``scenario.rendering_digest``), and, where its layout is positional, the
reference cell of each seamed copy (``seam_refs``), one for each residue
it names, so a residue is held to the cell it was taken at; where its
scenario has a pose, the travels the game showed at each (``travels``);
where its circuit marks a casing cell, the circuit's class digest and
the placed layout's (``class``, ``placed_class``); and where its circuit
declares tiles, the circuit's tiling digest and the placed tiling's, its
count of units and what each unit holds of the tiles' item class
(``tiling``, ``placed_tiling``, ``tiles``, ``items``). ``proven.py``'s
``CLASSES`` lists each class two or more pins carry, and is not written
where two members of one disagree on a frame's turned class digest, or two
that both passed at a frame did not do the same thing there. Its
``TILINGS`` lists each tiling any record carries -- the layout of each
count, fails included, the placed tiling digest at each frame, and the
distinct unit fillings that passed -- and is not written where two layouts
of one tiling hold one count or turn otherwise at one frame. Each table
is written only where some record carries what it lists, so fixtures
whose records carry no tiling compose the text they did before any did.

**Writing.** Every family fixture whose text changed, then ``proven.py``
last, by :func:`write_files`: each whole to a temporary file beside its
target, flushed, renamed over it in order, the directories flushed. Only a
run of five repeats in each of two launches, a positional case sampling
sixteen seamed residues an execution, vendors; ``--quick`` (one launch, one
repeat, the sixteen classes of the diagonal, no calibration), fewer
launches, fewer repeats or fewer seams (``--seams`` below 16, which would
narrow every positional verdict it wrote) are development runs, which run
and judge as a vendoring run does and write nothing, and ``--dry-run``
prints the plan and runs nothing.

Usage::

    python tools/probe_machines.py --version 26.3 --family bench
    python tools/probe_machines.py --version 26.3 --rule LampSwitch
    python tools/probe_machines.py --version 26.3 --all
    python tools/probe_machines.py --version 26.3 --calibrate
    python tools/probe_machines.py --version 26.3 --canned
    python tools/probe_machines.py --version 26.3 --canned --check
    python tools/probe_machines.py --version 26.3 --family bench --quick
    python tools/probe_machines.py --version 26.3 --all --dry-run
    python tools/probe_machines.py --version 26.3 --all --heap 24G

``--family NAME`` runs a family (``bench``, ``parts``, ``motion``, or a
catalog family); ``--rule NAME`` a catalog rule (all its cases) or every
case whose rule id is NAME (a part or piston rig, ``bench.lamp_line``, a
catalog case id such as ``lamp_switch``), ``--facing`` and ``--mirrored``
narrowing its frames; ``--all`` every family once: ``bench``, ``parts``,
then ``motion`` and the catalog's families in name order. ``--heap SIZE``
gives every launch's server that heap (default :data:`SERVER_HEAP`), and
each launch's server is stopped once it runs past the bound its plan
gives it (:func:`launch_bound`), which the launch line and the dry run
print. ``--calibrate`` measures which fresh chunks come
ready with and without a mock player and writes the table to a temporary
file, never to the repository. ``--canned`` captures one small run for the
parser tests under ``fixtures/machines/canned/``; with ``--check`` it
captures it, writes nothing, and names each canned file the capture would
change. Exit 0 when written (or when a development run met no fault, or
every canned file a check captured stands as it is), 1 when refused.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import math
import os
import re
import shutil
import stat
import sys
import tempfile
import textwrap
import types
from collections.abc import Mapping
from functools import lru_cache, partial
from typing import NamedTuple

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)
sys.path.insert(0, os.path.join(REPO_ROOT, "tools"))

import game_harness  # noqa: E402
from game_harness import (BENCH_CLOCK, BENCH_JAVA, BENCH_RULES, MARGIN,  # noqa: E402
                          NAMESPACE, PROTOCOL, CalibrationCase, CopiesCase)
from generate_block_defaults import game_classpath  # noqa: E402

from heaton_voxel.blocks import AIR_BLOCKS, BlockState  # noqa: E402
from heaton_voxel.craft import contents_facts  # noqa: E402
from heaton_voxel.craft._plan import PlanView, loads_as  # noqa: E402
from heaton_voxel.craft.block_facts import block_entity_of  # noqa: E402
from heaton_voxel.craft.build.machines import proven  # noqa: E402
from heaton_voxel.craft.build.machines.layout import state_text  # noqa: E402
from heaton_voxel.craft.build.machines.proof import unit_fillings  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FACINGS, FRAMES, NEVER_PLAY, Case, Delay, Drop, Expect, Grow, HashClass, Holds,
    Lying, Press, Pulse, Put, Sample, Scenario, SetTime, Snapshot, Still, Unchanged,
    Use, Wait, WaitUntil, Wake, bucket, compile_cases, compile_rig_steps,
    fixture_verdicts, hash_class, layout_block_entities, layout_cells,
    layout_entities, position_hash, rendering_digest, ticker_ordered, verdict_for,
    wire_set_order)
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    _QUARTERS, _SLOT_ONE_TURNER, _TICKER_WHY, _furnace_slot_one, _ranges,
    _residues, _turn_cell, _turn_props)
from heaton_voxel.craft.contents import ENTITY_KINDS, Contents, Occupant, Stack  # noqa: E402
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.nbt import NBTError, TagCompound, _fsync_directory, _replace  # noqa: E402
from heaton_voxel.schem import Schematic  # noqa: E402
from heaton_voxel.schem.structure import STRUCTURE_VOID  # noqa: E402
from heaton_voxel.schem.support import _shift_entity  # noqa: E402
from heaton_voxel.snbt import parse_snbt, to_snbt  # noqa: E402

#: The family fixtures, one a family, and the canned run of the parser tests.
FIXTURES = os.path.join(REPO_ROOT, "fixtures", "machines")
CANNED = os.path.join(FIXTURES, "canned")
#: The generated verdict table, and its path as the word scan names it.
PROVEN = os.path.join(REPO_ROOT, "heaton_voxel", "craft", "build", "machines",
                      "proven.py")
PROVEN_PATH = "heaton_voxel/craft/build/machines/proven.py"

#: How far from a mock player the test server makes forced fresh chunks
#: ready: ``"none"`` (no player is needed), ``"anywhere"`` (one player in
#: the level is enough), or a number of chunks ``R`` (a player every
#: ``2R + 1`` chunks along every row). None means not measured: a run that
#: would vendor refuses, and a development run stands a player in every
#: chunk along each row (R = 0) and says so.
#:
#: Set from ``python tools/probe_machines.py --version 26.3 --calibrate``
#: on 2026-11-23, against 26.3 (DataVersion 5023): every cluster came
#: ready, its chunks ticking and their entities loaded -- with no player
#: in the level, the 2x2 clusters of fresh chunks forced 16, 256 and 4,096
#: chunks along x; with one player, the single chunks 0, 1, 2, 4, 8, 16,
#: 64 and 256 chunks along x from the chunk it stood in -- so no copy
#: needs a player near it. Every ``--family bench`` measures again in its
#: own two calibration launches, and gate 4 refuses a measurement that no
#: longer supports this.
PLAYER_REACH = "none"

#: Every vendored verdict is five repeats in each of two launches.
LAUNCHES = 2
REPEATS = 5
#: Seamed residues sampled a positional case's execution.
SEAMS = 16
#: Forced chunks a batch of concurrent executions may hold.
CHUNKS_PER_BATCH = 6000
#: The heap every launch's test server is given: ``game_harness.run``'s
#: ``memory``, its ``-Xmx``. What a launch needs depends on the order of its
#: batches, which the runner draws afresh each launch. At the harness's
#: default of 4G, the first launch of a ``--all`` run on 2026-11-28 ran out
#: of memory 14 s into its fourteenth batch, straight after six batches of
#: 4,740 to 5,975 forced chunks had run one after another, while its second
#: launch, over the same cases in another order that never ran more than
#: three such batches together, finished every test. The worst order taken
#: whole -- ``--all``'s 55 positional cases alone, one launch of five
#: repeats in 14 batches of 2,391 to 5,979 forced chunks, 68,892 in all,
#: nothing lighter between them -- ran at 16G the same day, once in 484 s
#: and once in 487 s through this tool's own launch, each finishing every
#: test with no harness fault. Their GC logs: twice in the first, as a batch
#: ended, the heap filled to its 16G within two seconds and a full
#: collection left 2.7 GB of it in use; outside those two moments no young
#: collection in either left more than 8.8 GB. A server that runs out all
#: the same ends at once, a harness fault that names its heap
#: (``game_harness.EXIT_ON_OUT_OF_MEMORY``, ``game_harness.log_faults``).
SERVER_HEAP = "16G"
#: What one launch's bound grows by, a forced chunk and a batch at a time
#: (:func:`launch_bound`). A launch's time is mostly its chunks: phase 3's
#: ``--all`` forced 144,246 in 1,183.7 s (0.0082 s a chunk, 2026-11-29),
#: phase 2's 69,797 in 570.1 to 645.2 s (0.0092), and group 3's farms at
#: scale 53,383 in 636.7 s and 41,084 in 529.0 s (0.0119 and 0.0129,
#: 2026-11-30, at a load of other agents' work). Small launches are mostly
#: their batches, each set up, waited on and torn down: 32 batches of 1,258
#: chunks took 79.6 s and 80 of 816 took 61.4 s, under 2 s a batch past
#: their chunks. The first ``--all`` over the fourteen committed families,
#: 194 batches and 363,402 chunks a launch at a load of 6 to 9, was stopped
#: at the harness's fixed 1,800 s in both launches (2026-12-01) with about
#: half its cases back, so it needed about 3,600 s a launch, 0.0099 s a
#: chunk. The rates below are about three times the slowest of those, so a
#: machine two or three times as busy still finishes inside its bound.
LAUNCH_SECONDS_PER_CHUNK = 0.03
LAUNCH_SECONDS_PER_BATCH = 5.0
#: What ``--heap`` takes: a whole number of megabytes or gigabytes, as the
#: JVM's ``-Xmx`` reads it.
_HEAP_SIZE = re.compile(r"[1-9][0-9]*[MG]")
#: Tests the runner puts in one batch.
TESTS_PER_BATCH = 50
#: Scheduled ticks a level drains a game tick
#: (``ServerLevel.MAX_SCHEDULED_TICKS_PER_TICK``); a batch's expected load
#: is kept under half of it, and the driver's guard catches the rest.
TICK_BUDGET = 65536
#: One execution's shift from the one before: exactly 2**21 of hash, so a
#: copy keeps its residue, its class and its seam.
STRIDE = (250, 0, 2182)
#: The first air layer over the flat test world's sandstone, where a
#: structure's margin layer and the players' feet stand.
FLOOR = 4
#: Blocks of x between one case's region and the next.
CASE_GAP = 128
#: How far west of a region the one player of ``"anywhere"`` stands.
PLAYER_OFFSET = 16
#: The rig families: the part rigs of ``rigs.cases()`` and the piston rigs
#: of ``rigs.motion_cases()``, each run in the identity frame alone.
PARTS = "parts"
MOTION = "motion"
RIG_FAMILIES = (PARTS, MOTION)
#: Every phase-1 case runs in the overworld.
OVERWORLD = "minecraft:overworld"
#: The environment of batch ``b``: every bench batch's definition is the
#: same, and a batch is the runner's unit of concurrent tests.
BATCH = f"{NAMESPACE}:bench_{{}}"
CALIBRATE = f"{NAMESPACE}:calibrate"
#: Interior classes a ``--quick`` run takes: the diagonal, low = high.
DIAGONAL = frozenset(17 * k for k in range(16))
#: The blocks whose ticks a copy schedules, counted against the budget.
_TICKING = ("minecraft:repeater", "minecraft:comparator", "minecraft:redstone_torch",
            "minecraft:redstone_wall_torch", "minecraft:observer",
            "minecraft:redstone_lamp", "minecraft:piston", "minecraft:sticky_piston")
_ALL_CLASSES = frozenset(range(256))
_TRACE_HEADER = b"heaton-voxel trace 1\n"
_SOUTH = (("south", False),)
#: The phase that brings an entity no contents value reads into the bench.
#: The bench places only what ``contents.ENTITY_KINDS`` names: phase 2's
#: item frames and minecarts, and the later track's group 5's paintings,
#: one block square, which ``PaintingDoor`` hangs. A painting's layout is
#: judged on its assertions alone (:func:`deterministic_required`), and its
#: trace is no chance (:func:`trace_by_chance`), the rule's and its twin's
#: alike, so gate 5 holds it on a rerun. The twin's paintings drop as
#: items the game gives a random motion (``ItemEntity``'s constructor;
#: javap 26.3), but over the door's floor of five by five every one comes
#: to rest inside the box its ``Lying`` step counts: four development runs
#: of the family at five repeats on 2026-12-09 (``--launches 1 --repeats
#: 5``) left one trace a case, the same in every run, in all 20 copies of
#: each of its sixteen cases, every twin counting both its paintings. Over
#: the door's first floor, three by three, two such runs of the twin had
#: counted one of the two in 26 of 80 copies, their traces differing.
_ENTITY_PHASE = "M4"
#: How far east of a region's west edge a copy at a named residue may stand:
#: one step of z moves the hash 961, so a row within that many blocks of x
#: of the edge holds every residue, and some row within ``2**20 / 961`` of
#: any z holds a given one.
_RESIDUE_REACH = 961
#: A cell beside another, by the side the game names.
_FACE_STEPS = {"down": (0, -1, 0), "up": (0, 1, 0), "north": (0, 0, -1),
               "south": (0, 0, 1), "west": (-1, 0, 0), "east": (1, 0, 0)}
_HOPPER = "minecraft:hopper"
_DISPENSER = "minecraft:dispenser"
_DROPPER = "minecraft:dropper"
_AIR = "minecraft:air"
#: Reads the sky on the beat of the game time, ``getGameTime() % 20``,
#: which is the launch's and no case's (``DaylightDetectorBlock.tickEntity``).
_DAYLIGHT_DETECTOR = "minecraft:daylight_detector"


# --------------------------------------------------------------------------
# Records
# --------------------------------------------------------------------------


class Copy(NamedTuple):
    """One placement of a sweep."""

    #: ``"c137"`` for interior class 137, ``"s04"`` for a seamed sample.
    label: str
    #: The world cell of the low corner of the layout's cells, where the
    #: class is taken.
    reference: tuple
    #: The world cell of the structure's ``(0, 0, 0)``, its margin's corner.
    at: tuple
    #: ``scenario.hash_class(reference, the cells' size)``.
    hash_class: HashClass


class Sweep(NamedTuple):
    """One execution's plan, before the execution's shift."""

    #: The cells' box of the turned layout.
    size: tuple
    #: Blocks of x between one copy of a row and the next: odd, so sixteen
    #: copies take all sixteen values of the low nibble.
    pitch: int
    #: Interior copies in class order, then the seamed ones.
    copies: tuple
    #: The region's extent in x and in z, structures and margins.
    width: int
    depth: int
    #: False where no interior placement exists, so every copy is seamed.
    sweepable: bool


class Failure(NamedTuple):
    """One thing a copy's scenario asked that did not hold."""

    scenario: str
    #: The step's name, ``"expect #i"`` (``"holds #i"``, ``"lying #i"``,
    #: ``"delay #i"``, ``"still #i"``) for an unnamed one, ``"the use"``, ``"the press"``,
    #: ``"the pulse"`` or ``"the put"`` for a stimulus, ``"the wake"``.
    step: str
    #: The cell, local to the scenario as written, or None.
    cell: tuple | None
    #: What the step asked, in words.
    asked: str
    #: What stood there, or None.
    found: str | None
    tick: int | None
    #: ``"assertion"``, ``"stimulus"``, ``"wake"``, ``"unchanged"`` or
    #: ``"still"`` (a :class:`Still` timed out, which names no cell).
    kind: str


class Outcome(NamedTuple):
    """One copy, judged."""

    #: Its trace digest.
    trace: str
    #: Whether every assertion, every stimulus and the wake's count held.
    held: bool
    failures: tuple
    #: Measure name to ticks, or None where it timed out.
    measures: dict
    #: Distinct cells its wakes changed.
    wake_changes: int
    #: ``(block, property)`` pairs changed after the wake.
    played: frozenset
    #: The ``NEVER_PLAY`` ones among them.
    build_changes: frozenset


class Observed(NamedTuple):
    """A copy's outcome, and where it stood."""

    launch: int
    repeat: int
    label: str
    reference: tuple
    outcome: Outcome


class Group(NamedTuple):
    """The copies that left one trace."""

    trace: str
    copies: int
    classes: frozenset
    seams: frozenset
    executions: tuple
    #: Whether its copies held (a trace decides it).
    held: bool


class Judgment(NamedTuple):
    """One case, over every copy of every execution."""

    case: Case
    #: ``"pass"``, ``"fail"`` or ``"varies"``.
    verdict: str
    #: Every trace digest equal.
    deterministic: bool
    #: The one digest, when they are.
    trace: str | None
    groups: tuple
    #: The first eight failures, as the fixture records them.
    failures: tuple
    measures: dict
    #: Measure name to ``[least, most]`` where the copies differ.
    spread: dict | None
    wake_changes: int
    #: ``{block: [property, ...]}`` for a pass, else None.
    played: dict | None
    build_changes: dict | None
    classes: frozenset
    seams: frozenset
    #: How many launches it was observed in, and the fewest repeats any of
    #: them was observed in.
    launches: int
    repeats: int
    copies: int
    #: How many copies held.
    held: int
    #: Every distinct normalized trace, by digest.
    traces: dict
    #: The reference cell of a copy that stood at each of ``seams``, in
    #: residue order: the first execution's of each.
    seam_refs: tuple = ()
    #: The trace digest of each copy that ``failures`` lists a failure
    #: of, each once, in the order first listed (:func:`recorded_groups`).
    failure_traces: tuple = ()


class Planned(NamedTuple):
    """One case as a launch places it."""

    case: Case
    #: The protocol-2 case the harness runs.
    test: CopiesCase
    #: Per repeat, the copies the execution stands.
    runs: tuple
    #: Per repeat, the forced chunks.
    chunks: tuple
    environment: str


# --------------------------------------------------------------------------
# Cases
# --------------------------------------------------------------------------

#: Where each compiled case's local ``(0, 0, 0)`` stands in its turned
#: layout, by case id: a cell of the layout maps back to the scenario's own
#: cells through it and the frame (:func:`local_cell`).
_LOCAL_ORIGINS: dict = {}

#: Each compiled case's casing class digests, ``(class, placed_class)``, by
#: case id, where its circuit marks any casing cell: the record keys of the
#: same names (:func:`case_record`).
_CASING: dict = {}

#: The strokes each compiled case's circuit declares, by case id, where it
#: declares any: what gate 8 holds a catalog case's poses to
#: (:func:`motion_faults`).
_STROKES: dict = {}

#: The flights each compiled case's circuit declares (``Circuit.flights``),
#: by case id, each a ``Flight`` turned as the case runs: every cycle cell
#: the layout cell its piston stands in and the step the layout's own --
#: what gate 8 replays a flight pose with (:func:`_flight_faults`) and asks
#: is shown (fault 8.9).
_FLIGHTS: dict = {}

#: Each compiled case's tiling, ``(tiling, placed_tiling, count,
#: fillings)``, by case id, where its circuit declares tiles: the record
#: keys ``tiling``, ``placed_tiling``, ``tiles`` and ``items``
#: (:func:`case_record`).
_TILING: dict = {}


def _declared_strokes(circuit) -> tuple:
    """The strokes ``circuit`` declares (``Circuit.strokes``), in its own
    order, each with a ``name``, a ``piston`` cell and ``returns``; ``()``
    for a circuit that declares none or has no ``strokes``."""
    found = getattr(circuit, "strokes", None)
    if not found:
        return ()
    if isinstance(found, Mapping):
        found = found.values()
    return tuple(found)


def _declared_flights(circuit) -> tuple:
    """The flights ``circuit`` declares (``Circuit.flights``), in the order
    its chains run, each a ``circuit.Flight`` -- a ``NamedTuple`` with a
    ``name``, a ``cycle`` of ``(cell, travel)`` pairs, a ``step``,
    ``cycles`` and ``carries``, which :func:`_turned_flights` turns by
    ``_replace`` -- as ``Circuit`` and ``Circuit.from_schematic`` both give
    them; ``()`` for a circuit that declares none or has no ``flights``."""
    found = getattr(circuit, "flights", None)
    if not found:
        return ()
    return tuple(found)


def _turned_flights(flights, cell_map) -> tuple:
    """``flights`` with every cycle cell and carried cell ``cell_map`` of
    itself and each step ``cell_map`` of it less ``cell_map`` of ``(0, 0,
    0)``: the flights in a turned layout's cells."""
    zero = cell_map((0, 0, 0))
    turned = []
    for flight in flights:
        moved = cell_map(tuple(flight.step))
        turned.append(flight._replace(
            cycle=tuple((tuple(cell_map(tuple(cell))), word)
                        for cell, word in flight.cycle),
            step=tuple(a - b for a, b in zip(moved, zero)),
            carries=tuple(sorted(tuple(cell_map(tuple(cell)))
                                 for cell in flight.carries))))
    return tuple(turned)


def _keep_compiled(case, origin, casing=None, strokes=(), tiling=None,
                   flights=()) -> None:
    """What both compile paths keep of a case they made, by its id: where
    its local ``(0, 0, 0)`` stands, and its casing class digests, declared
    strokes, tiling and declared flights (turned as the case runs), or none
    of them. A case id names no casing, stroke, tiling or flight, so the
    last compile of an id, by either path, is the one its entries are of: a
    layout compiled after a circuit of the same id carries none of the
    circuit's."""
    _LOCAL_ORIGINS[case.id] = origin
    _CASING.pop(case.id, None)
    _STROKES.pop(case.id, None)
    _TILING.pop(case.id, None)
    _FLIGHTS.pop(case.id, None)
    if casing is not None:
        _CASING[case.id] = casing
    if strokes:
        _STROKES[case.id] = tuple(strokes)
    if tiling is not None:
        _TILING[case.id] = tiling
    if flights:
        _FLIGHTS[case.id] = tuple(flights)


def compile_layout_cases(rule, family, layout, scenarios, *, origin=(0, 0, 0),
                         expect="pass", frames=FRAMES) -> tuple:
    """``scenario.compile_cases``, its cases' local origins kept so a
    failure names the cells the scenario was written in."""
    cases = compile_cases(rule, family, layout, scenarios, origin=origin,
                          expect=expect, frames=frames)
    for case in cases:
        turn = _turn_cell(tuple(origin), layout.size, case.mirrored, _QUARTERS[case.facing])
        _keep_compiled(case, turn((0, 0, 0)))
    return cases


def _data_version(data_version) -> int:
    """The DataVersion a case's layout is built at: the running game's
    when given, else the one ``proven.py`` was composed for."""
    return proven.DATA_VERSION if data_version is None else data_version


#: What to run first when a case holding a block entity or an entity is
#: refused at a DataVersion no game's contents were read at: the contents
#: values' own refusal names only the DataVersions they were read at.
_READ_FIRST = ("run tools/probe_contents.py with that game first, which reads what "
               "each block entity and entity holds from it, then this again")


def compile_circuit_cases(rule, family, circuit, scenarios, *, expect,
                          frames=FRAMES, data_version=None) -> tuple:
    """The cases of a circuit: one ``Case`` a frame of ``frames`` and a
    scenario of ``scenarios``, frames first.

    Each frame turns the circuit itself, ``circuit.turned(Frame((0, 0, 0),
    facing, mirrored=m))``, and the layout that runs is that placed
    circuit's ``to_schematic(data_version)`` -- what the writer pastes, at
    the running game's DataVersion (``proven.DATA_VERSION`` when none is
    given). Each local cell ``c`` of a scenario goes to
    ``placed.world_cell(c)`` less ``placed.box()[0]``, and every props
    mapping turns with the frame by ``Scenario.mapped``, as on the schematic
    path. ``pin`` is ``circuit.layout_digest()``; ``placed`` each turn's
    ``placed_digest()``. Duck-typed on those six methods; where the circuit
    marks any casing cell (its ``casing``), its ``class_digest()`` and each
    turn's ``placed_class_digest()`` are kept for the case's record, and
    the strokes and flights it declares (its ``strokes`` and ``flights``,
    each flight turned into the layout's cells) for gate 8; and where it
    declares tiles (its ``tiles``), its ``tiling_digest()``, each turn's
    ``placed_tiling_digest()``, its count of units and what each unit
    holds of the tiles' item class (``proof.unit_fillings``), for the
    record. Raises
    :class:`NBTError` for a frame not in ``FRAMES`` or given twice, no
    scenario, and every rule ``Case`` keeps.

    A circuit holding a block entity or an entity builds only at a
    DataVersion ``tools/probe_contents.py`` read the game's block entities
    at (``contents_facts.PROBED_VERSIONS``). At any other -- a new game's,
    before that probe has read it -- the ``Refused`` of ``to_schematic`` is
    raised again naming the rule, its frames and that probe to run first,
    its ``faults`` kept; at a DataVersion it read, as it came."""
    if isinstance(scenarios, Scenario):
        scenarios = (scenarios,)
    scenarios = tuple(scenarios)
    if not scenarios:
        raise NBTError(f"rule {rule}: a case needs a scenario, and none is given")
    frames = tuple(frames)
    if not frames:
        raise NBTError(f"rule {rule}: no frame is given, so no case would be made")
    seen = set()
    for frame in frames:
        if frame not in FRAMES or not isinstance(frame[1], bool):
            raise NBTError(f"rule {rule}: a frame is a facing of {', '.join(FACINGS)} "
                           f"and mirrored True or False, not {frame!r}")
        if frame in seen:
            raise NBTError(f"rule {rule}: the frame {frame!r} is given twice")
        seen.add(frame)
    version = _data_version(data_version)
    pin = circuit.layout_digest()
    # A circuit marking any casing cell carries its class digests into each
    # record (duck-typed: a circuit with no ``casing`` marks none).
    cased = bool(getattr(circuit, "casing", None))
    klass = circuit.class_digest() if cased else None
    strokes = _declared_strokes(circuit)
    flights = _declared_flights(circuit)
    # A circuit declaring tiles carries its tiling into each record
    # (duck-typed: a circuit with no ``tiles`` declares none).
    tiles = getattr(circuit, "tiles", None)
    tiling = None if tiles is None else (circuit.tiling_digest(), tiles.count,
                                         unit_fillings(circuit))
    cases = []
    for facing, mirrored in frames:
        placed = circuit.turned(Frame((0, 0, 0), facing, mirrored=mirrored))
        try:
            layout = placed.to_schematic(version)
        except Refused as error:
            if version in contents_facts.PROBED_VERSIONS:
                raise
            raise Refused(f"rule {rule} {_frames_text(frames)}: {error}: {_READ_FIRST}",
                          faults=error.faults) from None
        low = tuple(placed.box()[0])

        def cell_map(cell, placed=placed, low=low):
            world = placed.world_cell(cell)
            return (world[0] - low[0], world[1] - low[1], world[2] - low[2])

        turn = _turn_props(mirrored, _QUARTERS[facing])
        digest = placed.placed_digest()
        origin = cell_map((0, 0, 0))
        turned = _turned_flights(flights, cell_map)
        for scenario in scenarios:
            if not isinstance(scenario, Scenario):
                raise NBTError(f"rule {rule}: {scenario!r} is not a Scenario")
            case = Case(rule, family, facing, mirrored, pin, layout, digest, scenario,
                        scenario.mapped(cell_map, turn), expect)
            _keep_compiled(case, origin,
                           (klass, placed.placed_class_digest()) if cased else None,
                           strokes,
                           None if tiling is None else
                           (tiling[0], placed.placed_tiling_digest(), *tiling[1:]),
                           turned)
            cases.append(case)
    return tuple(cases)


def local_cell(case, cell) -> tuple:
    """A cell of ``case``'s turned layout, in the cells its scenario was
    written in: the frame's turn undone about where local ``(0, 0, 0)``
    stands. A case this tool did not compile finds that place from a cell
    its scenario names, and failing that is taken as unturned."""
    origin = _LOCAL_ORIGINS.get(case.id)
    frame = Frame((0, 0, 0), case.facing, mirrored=case.mirrored)
    if origin is None:
        pairs = [(a, b) for a, b in zip(case.local.cells(), case.scenario.cells())]
        if pairs:
            local, turned = pairs[0]
            step = frame.cell(*local)
            origin = tuple(t - s for t, s in zip(turned, step))
        else:
            origin = (0, 0, 0)
    x, y, z = (c - o for c, o in zip(cell, origin))
    return frame.local(x, y, z)


def _layout(size, cells, data_version=None, block_entities=None) -> Schematic:
    """A bench layout: stone under every column of the box at y 0, the
    states given, and each block entity of ``block_entities``, ``{cell:
    Contents}``, as the game stores it at the layout's DataVersion
    (``Contents.nbt``), all at ``data_version`` (:func:`_data_version`). A
    block entity at a DataVersion no game's block entities were read at is
    refused there (``Contents.nbt``'s ``Refused``)."""
    width, height, length = size
    version = _data_version(data_version)
    layout = Schematic.new(width, height, length, version)
    stone = BlockState("minecraft:stone")
    for x in range(width):
        for z in range(length):
            layout.set_block(x, 0, z, stone)
    for cell, text in cells.items():
        layout.set_block(*cell, BlockState.parse(text))
    for cell, held in sorted((block_entities or {}).items()):
        layout.set_block_entity(*cell, held.nbt(version))
    return layout


_LEVER = "minecraft:lever[face=floor,facing=east,powered=false]"
_DUST_X = "minecraft:redstone_wire[east=side,north=none,power=0,south=none,west=side]"
_DUST_WS = "minecraft:redstone_wire[east=none,north=none,power=0,south=side,west=side]"
_DUST_NE = "minecraft:redstone_wire[east=side,north=side,power=0,south=none,west=none]"
_DUST_LINE = "minecraft:redstone_wire[east=none,north=side,power=0,south=side,west=none]"
_DUST_CROSS = "minecraft:redstone_wire[east=side,north=side,power=0,south=side,west=side]"
_LAMP = "minecraft:redstone_lamp[lit=false]"
_OBSERVER = "minecraft:observer[facing=north,powered=false]"


def _lamp_line(facing: str, data_version=None) -> Schematic:
    return _layout((6, 2, 3), {
        (0, 1, 1): _LEVER, (1, 1, 1): _DUST_X, (2, 1, 1): _DUST_X,
        (3, 1, 1): _DUST_WS, (3, 1, 2): _DUST_NE,
        (4, 1, 2): f"minecraft:repeater[delay=1,facing={facing},locked=false,powered=false]",
        (5, 1, 2): _LAMP}, data_version)


def toggle() -> Scenario:
    """``bench.lamp_line``'s scenario: the lever on, the lamp lit within 8
    ticks, the lever off, the lamp dark within 12."""
    return Scenario("toggle", (
        Wake(), Use((0, 1, 1)),
        Expect((5, 1, 2), {"lit": "true"}, within=8, name="lit"),
        Use((0, 1, 1)),
        Expect((5, 1, 2), {"lit": "false"}, within=12, name="dark"),
        Snapshot("end")))


_LEVER_ON = "minecraft:lever[face=floor,facing=east,powered=true]"
_HOPPER_IDLE = "minecraft:hopper[enabled=true,facing=down]"


def _ticker_race(data_version=None) -> Schematic:
    """``bench.ticker_race``'s layout, on its stone row: at y 1 and z 1 a
    powered floor lever at x 0 and at x 4; beside each a hopper the lever
    locks, at x 1 facing east and holding one stone, at x 3 facing west and
    holding one dirt; and between them, at x 2, a hopper facing down into
    the stone, its first four slots holding 64 cobblestone each, so its
    last slot is the one place either side's push can go. Every hopper is
    written at ``TransferCooldown`` 0, what the game leaves an idle hopper
    holding (``HopperBlockEntity.pushItemsTick``, javap, 26.3), so the
    layout stands through its wake."""
    return _layout((5, 2, 3), {
        (0, 1, 1): _LEVER_ON,
        (1, 1, 1): "minecraft:hopper[enabled=false,facing=east]",
        (2, 1, 1): _HOPPER_IDLE,
        (3, 1, 1): "minecraft:hopper[enabled=false,facing=west]",
        (4, 1, 1): _LEVER_ON}, data_version, {
        (1, 1, 1): Contents.hopper([Stack("minecraft:stone")], cooldown=0),
        (2, 1, 1): Contents.hopper([Stack("minecraft:cobblestone", 64)] * 4, cooldown=0),
        (3, 1, 1): Contents.hopper([Stack("minecraft:dirt")], cooldown=0)})


def ticker_race() -> Scenario:
    """``bench.ticker_race``'s scenario: at rest through its wake, block
    entities and all; both levers pulled in one call of the driver's pump,
    so both side hoppers unlock in one tick and push at the next; then the
    box as it stands four ticks later."""
    return _race_scenario((0, 1, 1), (4, 1, 1))


def _race_scenario(first, second) -> Scenario:
    """A ticker race's scenario with its levers at ``first`` and
    ``second`` (:func:`ticker_race`)."""
    return Scenario("race", (
        Snapshot("rest"), Wake(), Unchanged("rest", block_entities=True),
        Use(first), Use(second), Wait(4), Snapshot("after")))


def _ticker_race_2(data_version=None) -> Schematic:
    """``bench.ticker_race_2``'s layout, on its stone row: a hopper facing
    down at (2, 1, 2), its first four slots holding 64 cobblestone each; a
    hopper at (1, 1, 2) facing east into it, locked by a powered floor
    lever at (0, 1, 2) and holding one stone; and a hopper at (2, 1, 1)
    facing south into it, locked by a powered floor lever at (2, 1, 0) and
    holding one dirt; every hopper written at ``TransferCooldown`` 0. The
    two side hoppers stand apart along x and along z both, so the frames
    tell ``(y, x, z)`` from ``(y, z, x)``, as ``bench.ticker_race``'s, apart
    along one axis alone, cannot."""
    return _layout((3, 2, 3), {
        (0, 1, 2): _LEVER_ON,
        (1, 1, 2): "minecraft:hopper[enabled=false,facing=east]",
        (2, 1, 2): _HOPPER_IDLE,
        (2, 1, 1): "minecraft:hopper[enabled=false,facing=south]",
        (2, 1, 0): _LEVER_ON}, data_version, {
        (1, 1, 2): Contents.hopper([Stack("minecraft:stone")], cooldown=0),
        (2, 1, 2): Contents.hopper([Stack("minecraft:cobblestone", 64)] * 4, cooldown=0),
        (2, 1, 1): Contents.hopper([Stack("minecraft:dirt")], cooldown=0)})


def ticker_race_2() -> Scenario:
    """``bench.ticker_race_2``'s scenario: :func:`ticker_race`'s, with its
    two uses at the race's two levers."""
    return _race_scenario((0, 1, 2), (2, 1, 0))


#: ``bench.clear_order``'s layout, by cell (:func:`_clear_order`), and the
#: cells of its two granites, upper first, and of the cell its two pistons
#: race for.
_CLEAR_UPPER = (3, 3, 2)
_CLEAR_SOUTH = (3, 2, 3)
_CLEAR_RACED = (5, 2, 2)
_CLEAR_LEVER = (0, 3, 2)


def _clear_order(data_version=None) -> Schematic:
    """``bench.clear_order``'s layout, on its stone row: stone at (0, 2, 2)
    with a floor lever on it, written on; a sticky piston facing east at
    (1, 2, 2), extended, its head at (2, 2, 2); a slime block at (3, 2, 2)
    with granite on it and granite south of it; an observer facing west
    watching each granite, at (4, 3, 2) and (4, 2, 3); and behind them a
    piston facing down at (5, 3, 2) and one facing north at (5, 2, 3), each
    able to push into (5, 2, 2), the one cell between them."""
    return _layout((7, 5, 5), {
        (0, 2, 2): "minecraft:stone",
        _CLEAR_LEVER: _LEVER_ON,
        (1, 2, 2): "minecraft:sticky_piston[extended=true,facing=east]",
        (2, 2, 2): "minecraft:piston_head[facing=east,short=false,type=sticky]",
        (3, 2, 2): "minecraft:slime_block",
        _CLEAR_UPPER: "minecraft:granite",
        _CLEAR_SOUTH: "minecraft:granite",
        (4, 3, 2): "minecraft:observer[facing=west,powered=false]",
        (4, 2, 3): "minecraft:observer[facing=west,powered=false]",
        (5, 3, 2): "minecraft:piston[extended=false,facing=down]",
        (5, 2, 3): "minecraft:piston[extended=false,facing=north]"}, data_version)


def clear_race() -> Scenario:
    """``bench.clear_order``'s scenario: the wake; the cell between the two
    pistons sampled every tick for 14; the lever off; and the box twelve
    ticks later. The lever off, the sticky piston pulls the slime and both
    granites, and the three cells they leave are the stroke's map, cleared
    and given their shape updates in its order (``scenario.map_order``);
    each observer starts its signal at its granite's update, so the one
    whose cell comes first ticks first, its piston takes the cell between
    the two, and the other's meets a moving piston there."""
    return Scenario("clear", (
        Wake(), Sample([_CLEAR_RACED], every=1, ticks=14, name="x"),
        Use(_CLEAR_LEVER), Wait(12), Snapshot("after")))


def _idle_hopper(held, data_version=None) -> Schematic:
    """One idle hopper facing down into its stone, holding ``held``."""
    return _layout((1, 2, 1), {(0, 1, 0): _HOPPER_IDLE}, data_version,
                   {(0, 1, 0): held})


def at_rest() -> Scenario:
    """The cooldown pair's scenario: the box, block entities and all, the
    same after the wake as it was placed."""
    return Scenario("rest", (Snapshot("rest"), Wake(),
                             Unchanged("rest", block_entities=True)))


#: ``bench.random_tick``'s cells (:func:`_random_tick`): the first cane, the
#: cell its column is three high at, the stem, the cell it fruits into, and
#: the witness cane grown beside the stem.
_CANE = "minecraft:sugar_cane"
_CANE_FOOT = (1, 2, 1)
_CANE_TOP = (1, 4, 1)
_STEM = (1, 2, 3)
_FRUIT = (2, 2, 3)
_WITNESS = (3, 2, 3)
_ATTACHED = "minecraft:attached_pumpkin_stem"


def _random_tick(data_version=None, *, stem=True) -> Schematic:
    """``bench.random_tick``'s layout, on its stone row, 6 x 5 x 5: at z 1 a
    sugar cane at ``age`` 0 on sand at (1, 1, 1), beside it the water that
    lets it stand at (2, 1, 1), boxed in by stone on its three other sides;
    at z 3 a pumpkin stem at ``age`` 7 on farmland at ``moisture`` 7 at
    (1, 1, 3), stone at its own height on three sides and on the fourth,
    east, an open cell over mud, the one side it can fruit into; and east
    of that a second cane, the witness, at ``age`` 0 on sand at (3, 1, 3)
    with its own boxed water at (4, 1, 3). Nothing else ticks at random.
    Without ``stem``, the cane alone: ``bench.random_tick_twin``'s, a layout
    of its own, since two rules pin no one layout at one frame."""
    stone = "minecraft:stone"
    cane = {(1, 1, 1): "minecraft:sand", _CANE_FOOT: f"{_CANE}[age=0]",
            (2, 1, 1): "minecraft:water[level=0]",
            (3, 1, 1): stone, (2, 1, 0): stone, (2, 1, 2): stone}
    if not stem:
        return _layout((6, 5, 5), cane, data_version)
    return _layout((6, 5, 5), {
        **cane,
        (1, 1, 3): "minecraft:farmland[moisture=7]",
        _STEM: "minecraft:pumpkin_stem[age=7]",
        (0, 2, 3): stone, (1, 2, 2): stone, (1, 2, 4): stone,
        (2, 1, 3): "minecraft:mud",
        (3, 1, 3): "minecraft:sand", _WITNESS: f"{_CANE}[age=0]",
        (4, 1, 3): "minecraft:water[level=0]",
        (5, 1, 3): stone, (4, 1, 2): stone, (4, 1, 4): stone}, data_version)


def random_tick(missed: bool = False) -> Scenario:
    """``bench.random_tick``'s scenario: at rest through its wake; the
    cane's column grown 40 ticks (39 random ticks: ``Grow``), its top, the
    third cell, still air 30 ticks after the step and a cane at 31, never
    before and never after -- a cane ages one a tick and at ``age`` 15 sets
    a cane over it, which is ticked in the tick it is set, its box being
    walked bottom up -- and nothing over the third at 40. So the growth's
    arithmetic is held to the tick: a driver that ticked the box twice a
    game tick grows it three high by 16, and one that ticked it late or
    seldom is not three high at 31, and either fails at ``grown``, which
    nothing else would catch, a growth's case being judged on its
    assertions alone. Then the stem and the witness cane grown ``until``
    the stem has attached, its fruit beside it, and nothing in the box
    changing for 40 ticks after. That shows the growth stopped in the tick
    the stem attached wherever the stem attached before the witness, which
    grows as the first cane did, was three high -- in about two copies of
    three, the stem fruiting at 1 in 28 a tick -- and holds trivially
    elsewhere, so only a run of many copies, the vendoring run's ten,
    witnesses the stop; one copy of ``--quick`` may not. ``missed`` grows
    the column beside the cane's instead, which holds nothing that ticks,
    so its cane never grows, and stops there: ``bench.random_tick_twin``'s,
    over the cane alone, which must fail at ``grown``."""
    column = (0, 2, 1), (0, 4, 1)
    if not missed:
        column = _CANE_FOOT, _CANE_TOP
    cane = (Snapshot("rest"), Wake(), Unchanged("rest"),
            Grow(*column, 40),
            Wait(30), Expect(_CANE_TOP, block=_AIR),
            Expect(_CANE_TOP, block=_CANE, within=31, name="grown"),
            Wait(9), Expect((1, 5, 1), block=_AIR))
    if missed:
        return Scenario("grow", cane)
    return Scenario("grow", cane + (
        Grow(_STEM, (3, 4, 3), 600, until=(_STEM, _ATTACHED)),
        Expect(_STEM, block=_ATTACHED, within=600, name="attached"),
        Expect(_FRUIT, block="minecraft:pumpkin"),
        Snapshot("stopped"), Wait(40), Unchanged("stopped", name="still_grown")))


def _self_test_builds(data_version) -> tuple:
    """``(rule, frames, build)`` for each case of the ``bench`` family, in
    its order: ``build()`` compiles the rule's cases at ``data_version``."""
    def plain(rule, layout, scenario, *, expect="pass", frames=FRAMES):
        """``(rule, frames, build)``: ``layout()`` makes the layout, only
        when the rule is built."""
        return (rule, frames, partial(_compiled, rule, layout, scenario, expect, frames))

    return (
        plain("bench.lamp_line", partial(_lamp_line, "west", data_version), toggle()),
        plain("bench.lamp_line_twin", partial(_lamp_line, "east", data_version), toggle(),
              expect="fail", frames=_SOUTH),
        plain("bench.observer_rest",
              partial(_layout, (3, 2, 3), {(1, 1, 0): "minecraft:stone",
                                           (1, 1, 1): _OBSERVER}, data_version),
              Scenario("rest", (Wake(settle=10),)), frames=_SOUTH),
        plain("bench.observer_fires",
              partial(_layout, (3, 2, 3), {(1, 1, 0): _DUST_LINE, (1, 1, 1): _OBSERVER},
                      data_version),
              Scenario("fires", (Wake(settle=0, changes=None),
                                 Expect((1, 1, 1), {"powered": "true"}, within=4,
                                        name="fired"))), frames=_SOUTH),
        plain("bench.locational",
              partial(_layout, (3, 4, 3), {
                  (0, 1, 0): "minecraft:piston[extended=false,facing=east]",
                  (2, 1, 0): "minecraft:piston[extended=false,facing=west]",
                  (1, 1, 1): _DUST_CROSS, (0, 3, 0): "minecraft:redstone_block",
                  (2, 3, 0): "minecraft:redstone_block"}, data_version),
              Scenario("race", (Pulse((1, 1, 2), 4), Wait(8), Snapshot("after"))),
              expect="varies", frames=_SOUTH),
        plain("bench.ticker_race", partial(_ticker_race, data_version), ticker_race()),
        plain("bench.hopper_cooldown",
              partial(_idle_hopper, Contents.hopper(), data_version), at_rest(),
              expect="fail", frames=_SOUTH),
        plain("bench.hopper_cooldown_rest",
              partial(_idle_hopper, Contents.hopper(cooldown=0), data_version), at_rest(),
              frames=_SOUTH),
        plain("bench.ticker_race_2", partial(_ticker_race_2, data_version),
              ticker_race_2()),
        plain("bench.clear_order", partial(_clear_order, data_version), clear_race(),
              expect="varies", frames=_SOUTH),
        plain("bench.random_tick", partial(_random_tick, data_version), random_tick(),
              frames=_SOUTH),
        plain("bench.random_tick_twin", partial(_random_tick, data_version, stem=False),
              random_tick(missed=True), expect="fail", frames=_SOUTH),
    )


def _compiled(rule, layout, scenario, expect, frames) -> tuple:
    """One bench rule's cases: its layout made now, by ``layout()``."""
    return compile_layout_cases(rule, "bench", layout(), (scenario,), expect=expect,
                                frames=frames)


def _frames_text(frames) -> str:
    """Frames in words: ``in all eight frames``, or each one, for a refusal."""
    if tuple(frames) == FRAMES:
        return "in all eight frames"
    return "facing " + ", ".join(f"{facing}{', mirrored' if mirrored else ''}"
                                 for facing, mirrored in frames)


def self_tests(data_version=None, *, rules=None) -> tuple:
    """The ``bench`` family: the harness's own cases, each with what it
    must come out as, built at ``data_version`` (the running game's), every
    rule's or, given ``rules``, only those whose id it holds.

    * ``bench.lamp_line``, in all eight frames, must pass: a floor lever,
      four dust, a repeater facing west and a lamp, on stone;
    * ``bench.lamp_line_twin``, the repeater turned round, must fail;
    * ``bench.observer_rest``, an observer watching stone, must wake with no
      change: the wake leaves an observer out of its shape pass;
    * ``bench.observer_fires``, the same observer watching a line of dust
      the wake makes a cross, must fire: a real change still reaches it;
    * ``bench.locational``, two pistons powered through the cell above
      them racing for the cell between, must vary exactly as
      :func:`predict_locational` says the wire evaluator's set orders them;
    * ``bench.ticker_race``, in all eight frames, must pass, its two side
      hoppers racing to push into the one slot the middle hopper has free,
      each frame's copies taking the item :func:`predict_ticker` names from
      the order a structure places its block entities in;
    * ``bench.hopper_cooldown``, an idle hopper written at the game's own
      fresh ``TransferCooldown`` of -1, must fail: its first tick sets 0,
      so the box no longer holds what was placed once the wake is over;
    * ``bench.hopper_cooldown_rest``, the same hopper written at 0, what an
      idle hopper keeps, must pass: a machine's hopper is written so;
    * ``bench.ticker_race_2``, in all eight frames, must pass: the ticker
      race again with its two side hoppers apart along x and z both, so
      that ``(y, x, z)`` and ``(y, z, x)`` name different winners in four
      frames, each frame's copies taking the item :func:`predict_ticker`
      names;
    * ``bench.clear_order``, facing south, must vary exactly as
      :func:`predict_clear` says: a sticky piston pulling a slime block
      and the two granites on it, and two observers, each watching a
      granite's cell, firing the two pistons that race for one cell in the
      order the stroke's map clears those cells;
    * ``bench.random_tick``, facing south, must pass: the growth step
      (``Grow``) giving a sugar cane random ticks, three high 31 ticks
      after the step and not at 30, and a pumpkin stem random ticks until
      it has attached to its fruit, after which nothing in its box grows
      -- which only a run of many copies is sure to witness, since a copy
      whose stem attached after its witness cane was three high holds it
      trivially (:func:`random_tick`);
    * ``bench.random_tick_twin``, the cane alone, grown a column to one
      side, where nothing ticks, must fail.

    A case holding a block entity is built only at a DataVersion
    ``tools/probe_contents.py`` read the game's block entities at
    (``contents_facts.PROBED_VERSIONS``); at any other, those cases are
    refused, each named, with the probe to run first, and nothing is
    returned. Raises :class:`~heaton_voxel.craft.errors.Refused` so. The
    cases are compiled once a process for each DataVersion and set of
    rules: a case is immutable."""
    return _self_tests(_data_version(data_version),
                       None if rules is None else frozenset(rules))


@lru_cache(maxsize=None)
def _self_tests(version: int, rules) -> tuple:
    cases, refused = [], []
    for rule, frames, build in _self_test_builds(version):
        if rules is not None and rule not in rules:
            continue
        try:
            cases += build()
        except Refused as error:
            if version in contents_facts.PROBED_VERSIONS:
                raise
            refused.append((rule, frames, error))
    if refused:
        listed = "; ".join(f"{rule} {_frames_text(frames)}" for rule, frames, _ in refused)
        raise Refused(f"the bench's cases {listed} hold block entities, and "
                      f"{refused[0][2]}: {_READ_FIRST}")
    return tuple(cases)


def _module(name: str):
    """A module of the machine program, or None where it is not there yet."""
    full = f"heaton_voxel.craft.build.machines.{name}"
    try:
        return importlib.import_module(full)
    except ModuleNotFoundError as error:
        if error.name != full:
            raise
        return None


def rig_cases(data_version=None, *, family=PARTS) -> tuple:
    """A rig family: for ``parts`` each of ``rigs.cases()``, for ``motion``
    each of ``rigs.motion_cases()``, its neutral steps through
    ``scenario.compile_rig_steps``, run in the identity frame only, in that
    family, built at ``data_version`` (the running game's). ``()``, said,
    where ``craft.build.machines.rigs`` is not there yet. Raises
    :class:`NBTError` for a family that is no rig family."""
    if family not in RIG_FAMILIES:
        raise NBTError(f"rig_cases: the rig families are {' and '.join(RIG_FAMILIES)}, "
                       f"not {family!r}")
    rigs = _module("rigs")
    if rigs is None:
        print("no part rigs yet: heaton_voxel.craft.build.machines.rigs is not there")
        return ()
    cases = []
    for rig in (rigs.cases() if family == PARTS else rigs.motion_cases()):
        cases += compile_circuit_cases(rig.id, family, rig.circuit,
                                       (compile_rig_steps(rig.steps),),
                                       expect=rig.outcome, frames=_SOUTH,
                                       data_version=data_version)
    return tuple(cases)


def catalog_entries():
    """``catalog.RULES``, or None where the catalog is not there yet."""
    catalog = _module("catalog")
    return None if catalog is None else tuple(catalog.RULES)


def catalog_cases(entries=None, data_version=None) -> tuple:
    """Every case of the catalog rules ``entries`` (all of ``catalog.RULES``
    when None): for each sample instance of each, every ``(id, circuit,
    scenarios, expect)`` of its ``cases()``, in all eight frames, in the
    entry's own family, built at ``data_version`` (the running game's).
    ``()``, said, where the catalog is not there yet.
    An entry whose module or class is not there raises the catalog's
    :class:`NBTError` naming it: only the entries asked for are imported."""
    catalog = _module("catalog")
    if catalog is None:
        print("no catalog yet: heaton_voxel.craft.build.machines.catalog is not there")
        return ()
    cases = []
    for entry in (catalog.RULES if entries is None else entries):
        for instance in catalog.samples(entry):
            for rule, circuit, scenarios, expect in instance.cases():
                cases += compile_circuit_cases(rule, entry.family, circuit, scenarios,
                                               expect=expect, data_version=data_version)
    return tuple(cases)


def with_margin(layout) -> Schematic:
    """``layout`` inside one cell of air on every side: the structure a copy
    places. Block entities move with their cells, and every entity with the
    cell it stands in -- read where ``Occupant.read`` reads it to stand, a
    frame's ``block_pos`` and anything else's ``Pos`` -- its ``Pos`` and a
    ``block_pos`` stored as an int array (the one form the lower tier's
    paste moves, ``schem.support._shift_entity``) moved by ``MARGIN`` on
    every axis, each a copy keeping every tag's type. Raises
    :class:`NBTError` for an entity that stands nowhere, naming it, as
    ``Occupant.read`` refuses one: no ``id``, no ``Pos`` of three finite
    numbers."""
    width, height, length = layout.size
    structure = Schematic(width + 2 * MARGIN, height + 2 * MARGIN, length + 2 * MARGIN,
                          layout.data_version)
    palette = layout.palette
    indices = layout.indices()
    position = 0
    for y in range(height):
        for z in range(length):
            for x in range(width):
                structure.set_block(x + MARGIN, y + MARGIN, z + MARGIN,
                                    palette[indices[position]])
                position += 1
    for (x, y, z), data in layout_block_entities(layout).items():
        structure.set_block_entity(x + MARGIN, y + MARGIN, z + MARGIN, data)
    for index, tag in enumerate(layout_entities(layout)):
        try:
            anchor = Occupant.read(tag, layout.data_version).cell
        except NBTError as error:
            raise NBTError(f"entity {index} of the layout stands in no cell: "
                           f"{error}") from None
        _shift_entity(tag, MARGIN, MARGIN, MARGIN)
        moved = Occupant.read(tag, layout.data_version).cell
        if moved != tuple(a + MARGIN for a in anchor):
            raise NBTError(f"entity {index} of the layout, a {tag.get('id')} at "
                           f"{anchor}, stood at {moved} once moved {MARGIN} along "
                           f"every axis: the cell it stands in did not move with it")
        structure.entities.append(tag)
    return structure


def _entity_fault(tag, data_version):
    """Why the bench cannot place one entity of a layout, or None: one that
    stands nowhere (``Occupant.read`` refuses it), one of a kind no contents
    value writes -- which the bench places from the phase that brings it --
    or one that reads raw, which no case here writes."""
    try:
        occupant = Occupant.read(tag, data_version).occupant
    except (NBTError, TypeError) as error:
        return f"its layout holds an entity that stands in no cell: {error}"
    if occupant.kind not in ENTITY_KINDS:
        return (f"its layout holds {occupant.kind}, which the bench places from "
                f"phase {_ENTITY_PHASE}")
    if occupant.raw:
        return f"its layout holds {occupant.describe()}"
    return None


def _sponge_over_bucket(case):
    """Why ``case`` brings a wet sponge to a furnace a hopper reaches slot 1
    of, or None. A wet sponge finished over an empty bucket in slot 1 fills
    it with water, and where a hopper moves that bucket in or out, whether
    it is there in the tick the sponge finishes can turn on the order the
    game ticks block entities in (``scenario.ticker_ordered``, its
    furnace): so outside ``bench`` a case is refused that puts or drops a
    wet sponge, or whose layout stores one, where
    ``scenario._furnace_slot_one`` names a furnace."""
    furnaces = _furnace_slot_one(case.layout)
    if not furnaces:
        return None
    brought = any(isinstance(step, (Put, Drop)) and step.item == _SLOT_ONE_TURNER
                  for step in case.scenario.steps)
    stored = any(_SLOT_ONE_TURNER in to_snbt(tag)
                 for tag in layout_block_entities(case.layout).values())
    if not (brought or stored):
        return None
    return (f"a hopper reaches slot 1 of the furnace at {furnaces[0]}, and the "
            f"case {'puts or drops' if brought else 'stores'} a wet sponge, which "
            f"fills a bucket there or not -- {_TICKER_WHY}")


def runnable_faults(case, data_version: int) -> list:
    """Why the protocol cannot run ``case`` as it stands, before any launch:
    a layout at another DataVersion than the game's (every case this tool
    builds is at the running game's, so only a layout brought in from
    elsewhere is); an entity no contents value reads (:func:`_entity_fault`),
    naming the phase that brings it; and outside ``bench`` hoppers acting on
    one container in the order the game ticks block entities, which a world
    sets as it loads a chunk and no hash class covers
    (``scenario.ticker_ordered``), or a wet sponge brought to a furnace a
    hopper reaches slot 1 of (:func:`_sponge_over_bucket`), so that only
    the bench runs such a layout. A piston is run in any family."""
    faults = []
    what = f"{case.rule} ({case.facing}{', mirrored' if case.mirrored else ''})"
    layout = case.layout
    if layout.data_version != data_version:
        faults.append(f"{what}: its layout is at DataVersion {layout.data_version}, "
                      f"and the game runs {data_version}: the game would upgrade "
                      f"it first, and the verdict would be of another layout")
    for tag in layout.entities:
        fault = _entity_fault(tag, layout.data_version)
        if fault is not None:
            faults.append(f"{what}: {fault}")
    if case.family != "bench":
        raced = ticker_ordered(layout)
        if raced is not None:
            faults.append(f"{what}: {raced}")
        sponge = _sponge_over_bucket(case)
        if sponge is not None:
            faults.append(f"{what}: {sponge}")
    try:
        protocol_steps(case.scenario)
    except NBTError as error:
        faults.append(f"{what}: {error}")
    return faults


# --------------------------------------------------------------------------
# Where the copies stand
# --------------------------------------------------------------------------


def _hash_word(x: int, y: int, z: int) -> tuple[int, int]:
    """``(L, high)``: the low 16 bits of a cell's hash and bits 16-19 --
    ``scenario.position_hash``'s arithmetic, unchecked, for the planner's
    own whole numbers."""
    h = ((y + 31 * z) * 31 + x) & 0xFFFFFFFF
    return h & 0xFFFF, (h >> 16) & 15


def _structure_size(case) -> tuple:
    """The size of a copy's structure: the case's layout and its margin. A
    case hands out a copy of its layout at each read, so a caller reads
    this once per case, not once per copy."""
    width, height, length = case.layout.size
    return (width + 2 * MARGIN, height + 2 * MARGIN, length + 2 * MARGIN)


def _place(case, reference, label) -> Copy:
    at = tuple(r - c - MARGIN for r, c in zip(reference, case.reference))
    return Copy(label, tuple(reference), at, hash_class(reference, case.size))


#: How far a scan for a row may run before it gives up, in blocks of z.
_SCAN_LIMIT = 1 << 17


def _scan(z: int, what: str):
    if z > _SCAN_LIMIT:
        raise NBTError(f"no {what} within {_SCAN_LIMIT} blocks of z")


def _residue_of(x: int, y: int, z: int) -> int:
    """A cell's hash mod ``2**20``, its residue: ``scenario.hash_class``'s,
    unchecked, for the planner's own whole numbers."""
    return ((y + 31 * z) * 31 + x) & 0xFFFFF


def _check_residue(case, residue, reach) -> None:
    """Raises :class:`NBTError` for a residue that is no whole number from 0
    to ``2**20 - 1``, or none a seamed site of the case's size has (its
    hash's ``reach`` over the box): an interior site's verdict is its
    class's."""
    if isinstance(residue, bool) or not isinstance(residue, int) \
            or not 0 <= residue < 1 << 20:
        raise NBTError(f"{case.rule}: a residue is the hash of a site mod 2**20, "
                       f"a whole number from 0 to {(1 << 20) - 1}, not {residue!r}")
    word = residue & 0xFFFF
    if 993 <= word and word + reach <= 0xFFFF:
        raise NBTError(f"{case.rule}: residue 0x{residue:05x} is no seamed site "
                       f"of a layout of size {tuple(case.size)}: a site there is "
                       f"interior, and its class is what its verdict covers")


def _residue_copy(case, reference, label, residue) -> Copy:
    copy = _place(case, reference, label)
    if copy.hash_class.interior or copy.hash_class.residue != residue:
        raise NBTError(f"{case.rule}: the copy for residue 0x{residue:05x} "
                       f"came out at {copy.reference}, {copy.hash_class}")
    return copy


def _residue_rows(case, out, x0, y0, z, residues) -> int:
    """A row for each residue of ``residues`` after ``z``, appended to
    ``out``: a copy labeled ``r00``, ``r01``, ... in order, its reference
    the first cell of a row at or past ``z`` within :data:`_RESIDUE_REACH`
    blocks east of ``x0`` whose hash is that residue mod ``2**20``. Returns
    the next free z. Raises :class:`NBTError` for a residue that is no
    whole number from 0 to ``2**20 - 1``, or none a seamed site of the
    case's size has: an interior site's verdict is its class's."""
    width, height, depth = case.size
    sd = _structure_size(case)[2]
    reach = width + 31 * height + 961 * depth
    for number, residue in enumerate(residues):
        _check_residue(case, residue, reach)
        start = z
        while True:
            _scan(z - start, f"row for residue 0x{residue:05x}")
            dx = (residue - _residue_of(x0, y0, z)) & 0xFFFFF
            if dx < _RESIDUE_REACH:
                out.append(_residue_copy(case, (x0 + dx, y0, z), f"r{number:02d}", residue))
                z += sd + 1
                break
            z += 1
    return z


def _seamed_rows(case, out, x0, y0, z, residues, pitch) -> int:
    """The seamed copies of a sweep told where they stand, appended to
    ``out``: a copy at each residue of ``residues``, labeled ``s00``,
    ``s01``, ... in that order, packed into rows -- at each z from ``z`` on,
    every residue still to stand whose reference lies within
    :data:`_RESIDUE_REACH` blocks east of ``x0`` and ``pitch`` or more from
    every copy the row already holds, a row taken wherever one stands -- so
    the seams of one sweep, which lie a pitch apart in a few runs, stand in
    a few rows rather than a row each a whole turn of the hash apart.
    Returns the next free z. Raises :class:`NBTError` as
    :func:`_residue_rows` does, and for a residue given twice."""
    width, height, depth = case.size
    sd = _structure_size(case)[2]
    reach = width + 31 * height + 961 * depth
    residues = tuple(residues)
    for residue in residues:
        _check_residue(case, residue, reach)
    if len(set(residues)) != len(residues):
        raise NBTError(f"{case.rule}: the seamed residues {residues} name one twice")
    placed: dict = {}
    start = z
    while len(placed) < len(residues):
        _scan(z - start, "row of seamed copies at the residues given")
        base = _residue_of(x0, y0, z)
        row: list = []
        for number, residue in enumerate(residues):
            if number in placed:
                continue
            dx = (residue - base) & 0xFFFFF
            if dx < _RESIDUE_REACH and all(abs(dx - other) >= pitch for other in row):
                row.append(dx)
                placed[number] = _residue_copy(case, (x0 + dx, y0, z),
                                               f"s{number:02d}", residue)
        z += sd + 1 if row else 1
    out.extend(placed[number] for number in range(len(residues)))
    return z


def plan_sweep(case, base, *, seams=SEAMS, residues=(), seamed_at=None) -> Sweep:
    """Where one execution stands ``case``'s copies, before its shift.

    ``base`` is ``(X0, Y0, Z0)``, the first copy's reference, ``Y0`` five
    above the margin layer plus the layout's own reference height so the
    margin stands at y 4. Sixteen rows, one for each high nibble, each of
    sixteen copies ``pitch`` apart in x -- the structure's width and a gap,
    made odd so the low nibble takes all sixteen values -- whose first
    reference's low 16 bits keep the whole row interior; a row is taken at
    the first z where its high nibble is new, and the scan jumps the
    structure's depth and a gap. Then ``seams`` seamed copies: three in four
    on the carry side and the rest on the borrow side, rows found by z and,
    where a step of z skips the window, x offsets 0 to 63. A layout too
    wide in hash for a row of sixteen takes rows of one; one with no
    interior placement at all is unsweepable, and runs 64 seamed copies in
    sixteen rows of four. Last, a copy at each of ``residues``, seamed
    residues a run names, in rows of their own (:func:`_residue_rows`):
    none by default, so a plan with none is the plan it always was.

    ``seamed_at``, where given, is where the seamed copies stand instead:
    a tuple of seamed residues, ``s00``, ``s01``, ... one at each in that
    order in rows of their own, in place of the seam rows above (``seams``
    unread) -- how :func:`plan_launch` stands a second scenario of one
    layout at one frame at the residues the first stood at, since where
    the seam rows fall turns on ``base``."""
    width, height, depth = case.size
    sw, _, sd = _structure_size(case)
    x0, y0, z0 = base
    pitch = sw + 1
    if pitch % 2 == 0:
        pitch += 1
    reach = width + 31 * height + 961 * depth
    interior = []
    seamed = []
    sweepable = True
    z = z0
    if 65535 - reach - 15 * pitch >= 993:
        top = 65535 - reach - 15 * pitch
        taken = set()
        while len(taken) < 16:
            _scan(z - z0, "row of interior copies")
            word, high = _hash_word(x0, y0, z)
            # An offset east of x0 raises the low bits without carrying
            # (the band ends far below 65535): the least that reaches it.
            dx = max(0, 993 - word)
            if high not in taken and dx < 64 and word + dx <= top:
                taken.add(high)
                for j in range(16):
                    reference = (x0 + dx + j * pitch, y0, z)
                    site = hash_class(reference, case.size)
                    interior.append(_place(case, reference, f"c{site.index:03d}"))
                z += sd + 1
            else:
                z += 1
    elif 65535 - reach >= 993:
        # Too wide in hash for a row of sixteen: a row a class, each copy's
        # x chosen so its hash is the class's, the low 16 bits the band's
        # first value with the class's low nibble. A class the band holds
        # no such value for has no interior site at this size.
        top = 65535 - reach
        for index in range(256):
            low, high = index & 15, index >> 4
            word = 993 + (low - 993) % 16
            if word > top:
                continue
            origin = position_hash(x0, y0, z) & 0xFFFFF
            dx = (high * 65536 + word - origin) % (1 << 20)
            reference = (x0 + dx, y0, z)
            interior.append(_place(case, reference, f"c{index:03d}"))
            z += sd + 1
    else:
        sweepable = False
    if seamed_at is not None:
        z = _seamed_rows(case, seamed, x0, y0, z, seamed_at, pitch)
    elif sweepable:
        borrow = min(seams // 4, 992 // pitch + 1)
        carry = seams - borrow
        z = _seam_rows(case, seamed, x0, y0, z, carry, pitch, side="carry")
        z = _seam_rows(case, seamed, x0, y0, z, borrow, pitch, side="borrow")
    else:
        taken = set()
        while len(taken) < 16:
            _scan(z - z0, "row of seamed copies")
            high = _hash_word(x0, y0, z)[1]
            if high not in taken:
                taken.add(high)
                for j in range(4):
                    seamed.append(_place(case, (x0 + j * pitch, y0, z),
                                         f"s{len(seamed):02d}"))
                z += sd + 1
            else:
                z += 1
    named: list = []
    _residue_rows(case, named, x0, y0, z, tuple(residues))
    interior.sort(key=lambda copy: copy.hash_class.index)
    copies = tuple(interior) + tuple(seamed) + tuple(named)
    for copy in copies:
        interior_now = copy.hash_class.interior
        if interior_now != copy.label.startswith("c"):
            raise NBTError(f"{case.rule}: the plan put {copy.label} at "
                           f"{copy.reference}, which is {copy.hash_class}")
    xs = [copy.at[0] for copy in copies]
    zs = [copy.at[2] for copy in copies]
    return Sweep(tuple(case.size), pitch, copies, max(xs) + sw - min(xs),
                 max(zs) + sd - min(zs), sweepable)


def _seam_rows(case, out, x0, y0, z, count, pitch, *, side) -> int:
    """Rows of seamed copies after ``z``, ``count`` in all, appended to
    ``out``: on the carry side, references whose low 16 bits lie where the
    footprint runs past 65535; on the borrow side, below 993. Returns the
    next free z."""
    width, height, depth = case.size
    sd = _structure_size(case)[2]
    reach = width + 31 * height + 961 * depth
    start = z
    while count > 0:
        _scan(z - start, f"row of seamed copies on the {side} side")
        if side == "carry":
            most = min(count, (reach - 1) // pitch + 1)
            low, high = 65536 - reach, 65535 - (most - 1) * pitch
        else:
            most = min(count, 992 // pitch + 1)
            low, high = 0, 992 - (most - 1) * pitch
        for dx in range(64):
            word = _hash_word(x0 + dx, y0, z)[0]
            if low <= word <= high:
                for j in range(most):
                    copy = _place(case, (x0 + dx + j * pitch, y0, z), f"s{len(out):02d}")
                    if copy.hash_class.interior:
                        raise NBTError(f"{case.rule}: a {side} copy at "
                                       f"{copy.reference} came out interior")
                    out.append(copy)
                count -= most
                z += sd + 1
                break
        else:
            z += 1
    return z


def _shifted(copy: Copy, shift) -> Copy:
    """``copy`` moved by an execution's shift: a whole multiple of ``2**21``
    of hash, which moves no bit below 20, so its class and residue stay."""
    reference = tuple(a + b for a, b in zip(copy.reference, shift))
    at = tuple(a + b for a, b in zip(copy.at, shift))
    return Copy(copy.label, reference, at, copy.hash_class)


def _box_chunks(copy: Copy, size) -> set:
    x0, _, z0 = copy.at
    x1, z1 = x0 + size[0] - 1, z0 + size[2] - 1
    return {(cx, cz) for cx in range(x0 >> 4, (x1 >> 4) + 1)
            for cz in range(z0 >> 4, (z1 >> 4) + 1)}


def _stands(copies, size, reach) -> list:
    """Where the mock players of one execution stand, per ``reach``:
    ``"none"`` nobody; ``"anywhere"`` one, west of the region; ``R`` (a
    number) enough on the free lines just north and south of each row that
    every chunk under the row is within ``R`` chunks of one. Raises
    :class:`NBTError` for a row with a chunk farther than ``R`` from both
    lines, which no stand there covers (a layout deep enough that its row
    spans three rows of chunks, at ``R`` 0)."""
    if reach == "none" or not copies:
        return []
    if reach == "anywhere":
        first = min(copies, key=lambda copy: (copy.reference[2], copy.reference[0]))
        west = min(copy.at[0] for copy in copies)
        return [(west - PLAYER_OFFSET, FLOOR, first.reference[2])]
    stands = []
    rows: dict = {}
    for copy in copies:
        rows.setdefault(copy.at[2], []).append(copy)
    for row_z, row in sorted(rows.items()):
        chunks = set()
        for copy in row:
            chunks |= _box_chunks(copy, size)
        lines = (row_z - 1, row_z + size[2])
        right = max(cx for cx, _ in chunks)
        uncovered = sorted(chunks)
        while uncovered:
            cx, cz = uncovered[0]
            line = min(lines, key=lambda z: (abs((z >> 4) - cz), z))
            if abs((line >> 4) - cz) > reach:
                raise NBTError(f"a row of copies at z {row_z} reaches chunk row {cz}, "
                               f"more than {reach} from either free line beside it: "
                               f"no stand covers it")
            px = min(cx + reach, right)
            stands.append((px * 16 + 8, FLOOR, line))
            pz = line >> 4
            uncovered = [(x, z) for x, z in uncovered
                         if max(abs(x - px), abs(z - pz)) > reach]
    return stands


def _one_copy(sweep, p) -> list:
    """The copy execution ``p`` of a case that meets no position-ordered
    collection stands: interior class ``(37 p + 11) mod 256`` where the
    sweep holds it, else one of the sweep's interior copies, or where it has
    none any of its copies, taken in turn -- never one at a residue a run
    named, which stands beside it. Its verdict holds at every site,
    so the sites only spread it over the executions; what matters is that
    every execution stands one."""
    wanted = (37 * p + 11) % 256
    for copy in sweep.copies:
        if copy.hash_class.index == wanted:
            return [copy]
    swept = [copy for copy in sweep.copies if not _at_named_residue(copy)]
    pool = [copy for copy in swept if copy.hash_class.interior] or swept
    return [pool[wanted % len(pool)]] if pool else []


def _at_named_residue(copy) -> bool:
    """Whether ``copy`` stands at a residue a run named (``r00``, ...)."""
    return copy.label.startswith("r")


def _load(case) -> int:
    """The scheduled ticks one copy of ``case`` may hold at once: its
    repeaters, comparators, torches, observers, lamps, buttons and pistons."""
    count = 0
    layout = case.layout
    palette = layout.palette
    for slot in layout.indices():
        name = palette[slot].name
        if name in _TICKING or name.endswith("_button"):
            count += 1
    return count


def _residues_for(residues, case) -> tuple:
    """The residues a run names for ``case``: ``residues`` itself where it
    is a tuple or list, its entry for the case's id where it is a mapping,
    none where it is None."""
    if residues is None:
        return ()
    if isinstance(residues, dict):
        return tuple(residues.get(case.id, ()))
    if isinstance(residues, (tuple, list)):
        return tuple(residues)
    raise NBTError(f"residues are a tuple of residues, or a mapping of case id to "
                   f"one, not {residues!r}")


def plan_launch(cases, launch, *, repeats, reach, classes=None, seams=SEAMS,
                residues=None):
    """``(tests, plan)``: the protocol-2 cases one launch runs, and where.

    Each case's region is laid out in x, ``CASE_GAP`` past the last, its
    sweep planned by :func:`plan_sweep`. Repeat ``r`` of launch ``l`` is
    execution ``p = repeats (l - 1) + (r - 1)``, every copy shifted by
    ``p * STRIDE`` (doubled until a step exceeds the deepest region). A
    positional case stands its interior copies -- those of ``classes`` when
    given, a ``--quick`` run's diagonal -- and its seams; any other one copy
    an execution (:func:`_one_copy`), at class ``(37 p + 11) mod 256`` where
    its sweep holds that class. A positional case whose layout and frame
    an earlier case of the launch already planned -- another scenario of
    one rule at one frame -- stands its seamed copies at the residues that
    first case's seams stood at (:func:`plan_sweep`'s ``seamed_at``), since
    a verdict holds at the residues every scenario of it ran at and where
    the seam rows fall turns on the region's x; its interior copies stand
    at every class as any case's do. ``residues`` -- seamed residues, a tuple
    for every case or ``{case id: tuple}`` -- stands one more copy an
    execution at each, labeled ``r00``, ``r01``, ..., whatever the case's
    other copies; a vendoring run names none, so its plan is the one it
    always was. Players stand per ``reach`` (:func:`_stands`;
    None stands one every chunk, R = 0). Cases go into numbered
    environments, a new one when the next case would take a batch past
    ``50 // repeats`` cases, :data:`CHUNKS_PER_BATCH` chunks or half the
    tick budget, and a case that sets the clock alone, the cases that set
    none batched first, each in its order (their regions stay in case
    order, so no copy moves). Raises :class:`NBTError`, naming the case,
    for an execution that would stand no copy, a row no player stand
    within ``reach`` covers, and a residue that is none a seamed site of
    the case's size has.

    ``plan`` holds ``"cases"`` (case id to :class:`Planned`), ``"batches"``
    (environment to case ids), ``"chunks"``, ``"players"`` and
    ``"stride"``."""
    cases = list(cases)
    ids = [case.id for case in cases]
    if len(set(ids)) != len(ids):
        seen = set()
        twice = next(i for i in ids if i in seen or seen.add(i))
        raise NBTError(f"two cases are one test, {twice}: one rule, frame, layout "
                       f"and scenario given twice")
    radius = 0 if reach is None else reach
    sizes = {case.id: _structure_size(case) for case in cases}
    sweeps = []
    # The seamed residues the first positional case of each layout at each
    # frame stood at, by (pin, facing, mirrored): a verdict is aggregated
    # over its scenarios at the residues every one of them ran at
    # (``scenario.fixture_verdicts``), and where the seam rows fall turns
    # on the region's x, so each later scenario of that layout and frame
    # stands its seamed copies at the first's residues.
    first_seams: dict = {}
    x0 = 0
    for number, case in enumerate(cases):
        key = (case.pin, case.facing, case.mirrored)
        sweep = plan_sweep(case, (x0, FLOOR + MARGIN + case.reference[1], 0), seams=seams,
                           residues=_residues_for(residues, case),
                           seamed_at=first_seams.get(key) if case.positional else None)
        if case.positional and key not in first_seams:
            first_seams[key] = tuple(copy.hash_class.residue for copy in sweep.copies
                                     if not copy.hash_class.interior
                                     and not _at_named_residue(copy))
        sweeps.append(sweep)
        if number + 1 < len(cases):
            # The next region starts CASE_GAP past this one's east edge.
            right = max(copy.at[0] for copy in sweep.copies) + sizes[case.id][0] - 1
            x0 = right + 1 + CASE_GAP + MARGIN + cases[number + 1].reference[0]
    depth = max(max(copy.at[2] for copy in sweep.copies) + sizes[case.id][2]
                - min(copy.at[2] for copy in sweep.copies)
                for case, sweep in zip(cases, sweeps)) if cases else 0
    scale = 1
    while STRIDE[2] * scale <= depth + 1:
        scale *= 2
    stride = tuple(axis * scale for axis in STRIDE)
    planned = {}
    loads = []
    for case, sweep in zip(cases, sweeps):
        size = sizes[case.id]
        inside = [copy for copy in sweep.copies if copy.hash_class.interior
                  and (classes is None or copy.hash_class.index in classes)]
        seamed = [copy for copy in sweep.copies if not copy.hash_class.interior]
        named = [copy for copy in sweep.copies if _at_named_residue(copy)]
        runs, chunks, copies = [], [], []
        for repeat in range(1, repeats + 1):
            p = repeats * (launch - 1) + (repeat - 1)
            if case.positional:
                standing = inside + seamed
            else:
                standing = _one_copy(sweep, p) + named
            if not standing:
                raise NBTError(f"{_what(case)}: repeat {repeat} of launch {launch} would "
                               f"stand no copy, and its verdict would count a run "
                               f"that placed nothing")
            shift = tuple(axis * p for axis in stride)
            moved = [_shifted(copy, shift) for copy in standing]
            try:
                players = _stands(moved, size, radius)
            except NBTError as error:
                hint = ("; PLAYER_REACH is not measured yet, so a player is asked in "
                        "every chunk: --calibrate measures it" if reach is None else "")
                raise NBTError(f"{_what(case)}: {error}{hint}") from None
            forced = set()
            for copy in moved:
                forced |= _box_chunks(copy, size)
            for x, _, z in players:
                forced.add((x >> 4, z >> 4))
            runs.append({"copies": [{"label": copy.label, "at": list(copy.at),
                                     "reference": list(copy.reference)} for copy in moved],
                         "players": [list(stand) for stand in players]})
            chunks.append(len(forced))
            copies.append(tuple(moved))
        planned[case.id] = (runs, chunks, copies)
        load = _load(case) * sum(len(run["copies"]) for run in runs)
        clock = any(isinstance(step, SetTime) for step in case.scenario.steps)
        loads.append((case, sum(chunks), load, clock))
    environments = {}
    batch, count, forced, ticks, alone = 0, 0, 0, 0, False
    per_batch = max(1, TESTS_PER_BATCH // repeats)
    # The cases that set no clock are batched first and those that set one
    # after them, each in its order of planning: a case that sets the clock
    # stands alone, so taken in planning order it would cut the cases
    # between two of them into batches of one. Only the batching is
    # reordered; every case's region, and so every copy's position, is
    # laid out in planning order above, and a family that sets no clock is
    # batched as it always was.
    for case, chunks, load, clock in sorted(loads, key=lambda entry: entry[3]):
        if count and (alone or clock or count + 1 > per_batch
                      or forced + chunks > CHUNKS_PER_BATCH
                      or ticks + load > TICK_BUDGET // 2):
            batch, count, forced, ticks = batch + 1, 0, 0, 0
        environments[case.id] = BATCH.format(batch)
        count, forced, ticks, alone = count + 1, forced + chunks, ticks + load, clock
    tests = []
    cases_planned = {}
    batches: dict = {}
    for case in cases:
        runs, chunks, copies = planned[case.id]
        environment = environments[case.id]
        test = CopiesCase(id=case.id, structure=with_margin(case.layout),
                          steps=protocol_steps(case.scenario), runs=runs,
                          environment=environment)
        tests.append(test)
        cases_planned[case.id] = Planned(case, test, tuple(copies), tuple(chunks),
                                         environment)
        batches.setdefault(environment, []).append(case.id)
    plan = {"cases": cases_planned, "batches": batches,
            "chunks": sum(sum(p.chunks) for p in cases_planned.values()),
            "players": sum(len(run["players"]) for p in cases_planned.values()
                           for run in p.test.runs),
            "stride": stride}
    return tests, plan


# --------------------------------------------------------------------------
# The protocol
# --------------------------------------------------------------------------


def _label(step, index: int):
    """The label an observation step's event carries: its name, or
    ``_expect_<i>`` / ``_delay_<i>`` / ``_holds_<i>`` / ``_lying_<i>`` /
    ``_still_<i>`` for an unnamed one."""
    if isinstance(step, Expect):
        return step.name or f"_expect_{index}"
    if isinstance(step, WaitUntil):
        return step.name
    if isinstance(step, Delay):
        return step.name or f"_delay_{index}"
    if isinstance(step, Holds):
        return step.name or f"_holds_{index}"
    if isinstance(step, Lying):
        return step.name or f"_lying_{index}"
    if isinstance(step, Still):
        return step.name or f"_still_{index}"
    return None


def _op(step) -> str:
    """The protocol op a step compiles to."""
    if isinstance(step, Expect):
        return "record" if step.within == 0 else "wait_until"
    if isinstance(step, Unchanged):
        return "snapshot"
    if isinstance(step, WaitUntil):
        return "wait_until"
    if isinstance(step, Delay):
        return "watch"
    if isinstance(step, Holds):
        return "record" if step.within == 0 else "wait_until"
    if isinstance(step, Lying):
        return "loose" if step.within == 0 else "wait_until"
    return step.op


def _asked_count(step) -> dict:
    """What a ``Holds`` or a ``Lying`` asks the driver to find: its count of
    its item, the item null for every item together."""
    return {"item": step.item, "count": step.count}


def _condition(at, props, block) -> dict:
    condition = {"at": list(at)}
    if props:
        condition["props"] = dict(sorted(props.items()))
    if block is not None:
        condition["block"] = block
    return condition


def protocol_steps(scenario) -> list:
    """``scenario``'s steps as the driver takes them (protocol 2), its cells
    already the layout's: an ``Expect`` at once is a ``record`` (judged here,
    from the scenario), one with a window and a ``WaitUntil`` a
    ``wait_until`` with that window as its ``timeout``, a ``Delay`` a
    ``watch`` of its two conditions, an ``Unchanged`` a ``snapshot`` named
    ``_unchanged_<i>``; a ``Put`` a ``put``, its count and slot always
    written; a ``Holds`` at once a ``record`` (its container's items judged
    here), and with a window a ``wait_until`` at its cell asking ``holds``;
    a ``Lying`` at once a ``loose`` over its box, and with a window a
    ``wait_until`` over the box asking ``loose`` -- a ``holds`` or ``loose``
    naming its item, null for every item together, and its count; a
    ``Still`` a ``still`` with its ``timeout``; every observation labeled by
    its name or by ``_expect_<i>`` / ``_delay_<i>`` / ``_holds_<i>`` /
    ``_lying_<i>`` / ``_still_<i>``, ``i`` its index; a ``Grow`` a
    ``random_tick`` over its box with its ``ticks``, and its ``until`` as
    ``{"at", "block"}`` where it has one. Raises :class:`NBTError` for a
    port left unresolved."""
    if scenario.ports():
        raise NBTError(f"scenario {scenario.name!r} still names the ports "
                       f"{', '.join(scenario.ports())}")
    out = []
    for index, step in enumerate(scenario.steps):
        label = _label(step, index)
        if isinstance(step, Snapshot):
            out.append({"op": "snapshot", "name": step.name})
        elif isinstance(step, Unchanged):
            out.append({"op": "snapshot", "name": f"_unchanged_{index}"})
        elif isinstance(step, Wake):
            out.append({"op": "wake", "settle": step.settle})
        elif isinstance(step, Expect) and step.within == 0:
            out.append({"op": "record", "label": label, "at": list(step.at)})
        elif isinstance(step, (Expect, WaitUntil)):
            timeout = step.within if isinstance(step, Expect) else step.timeout
            out.append({"op": "wait_until", "label": label,
                        **_condition(step.at, step.props, step.block),
                        "timeout": timeout})
        elif isinstance(step, Delay):
            (a, pa), (b, pb) = step.first, step.then
            out.append({"op": "watch", "label": label, "first": _condition(a, pa, None),
                        "then": _condition(b, pb, None), "timeout": step.timeout})
        elif isinstance(step, (Use, Press)):
            out.append({"op": step.op, "at": list(step.at)})
        elif isinstance(step, Pulse):
            out.append({"op": "pulse", "at": list(step.at), "ticks": step.ticks})
        elif isinstance(step, Drop):
            out.append({"op": "drop", "at": list(step.at), "item": step.item,
                        "count": step.count})
        elif isinstance(step, SetTime):
            out.append({"op": "time", "time": step.time})
        elif isinstance(step, Wait):
            out.append({"op": "wait", "ticks": step.ticks})
        elif isinstance(step, Sample):
            out.append({"op": "sample", "name": step.name,
                        "cells": [list(cell) for cell in step.cells()],
                        "every": step.every, "ticks": step.ticks})
        elif isinstance(step, Put):
            out.append({"op": "put", "at": list(step.at), "item": step.item,
                        "count": step.count, "slot": step.slot})
        elif isinstance(step, Holds) and step.within == 0:
            out.append({"op": "record", "label": label, "at": list(step.at)})
        elif isinstance(step, Holds):
            out.append({"op": "wait_until", "label": label, "at": list(step.at),
                        "holds": _asked_count(step), "timeout": step.within})
        elif isinstance(step, Lying) and step.within == 0:
            out.append({"op": "loose", "label": label, "from": list(step.low),
                        "to": list(step.high)})
        elif isinstance(step, Lying):
            out.append({"op": "wait_until", "label": label, "from": list(step.low),
                        "to": list(step.high), "loose": _asked_count(step),
                        "timeout": step.within})
        elif isinstance(step, Still):
            out.append({"op": "still", "label": label, "timeout": step.timeout})
        elif isinstance(step, Grow):
            grow = {"op": "random_tick", "from": list(step.low), "to": list(step.high),
                    "ticks": step.ticks}
            if step.until is not None:
                grow["until"] = {"at": list(step.until[0]), "block": step.until[1]}
            out.append(grow)
        else:
            raise NBTError(f"scenario {scenario.name!r}: step {index}, {step!r}, has "
                           f"no op in protocol {PROTOCOL}")
    return out


# --------------------------------------------------------------------------
# Traces
# --------------------------------------------------------------------------


@lru_cache(maxsize=None)
def _snbt(text: str) -> str:
    return to_snbt(parse_snbt(text))


def _snapshot(snapshot) -> dict:
    palette = list(snapshot["palette"])
    order = sorted(palette)
    remap = [order.index(name) for name in palette]
    entities = snapshot.get("block_entities")
    if not isinstance(entities, dict):
        # Left out, it is unread, never a box with none in it.
        raise ValueError("a snapshot recorded no block entities")
    return {"tick": snapshot["tick"], "palette": order,
            "cells": [remap[slot] for slot in snapshot["cells"]],
            "block_entities": {key: _snbt(text) for key, text in sorted(entities.items())}}


def _sample(sample) -> dict:
    palette = list(sample["palette"])
    order = sorted(palette)
    remap = [order.index(name) for name in palette]
    runs = []
    for tick, slots in sample["rows"]:
        slots = [remap[slot] for slot in slots]
        if runs and runs[-1][2] == slots and tick == runs[-1][0] + runs[-1][1] * sample["every"]:
            runs[-1][1] += 1
        else:
            runs.append([tick, 1, slots])
    return {"every": sample["every"], "cells": sample["cells"], "palette": order,
            "runs": runs}


def _content_change(change):
    """One entry of a wake's ``contents``, its block entity's text before
    and after (each null where there was none) through ``parse_snbt`` and
    ``to_snbt``; what is no object is kept as written, for the judgment to
    refuse."""
    if not isinstance(change, dict):
        return change
    found = dict(change)
    for key in ("was", "now"):
        if isinstance(found.get(key), str):
            found[key] = _snbt(found[key])
    return found


def normalize(copy) -> dict:
    """One copy's trace: what the game did at each scenario tick, seen at
    the layout's cells.

    Kept: every event in order, ``[tick, op, payload]``, its label among
    the payload (a block entity's text through ``parse_snbt`` and
    ``to_snbt``, and each block entity's text a wake's ``contents`` names
    before and after the same way, in the order the driver met them, its
    box's ``y``, ``z``, ``x``; a container's ``items``, a box's ``loose``
    and what a put found ``before`` as written, an absent one being none);
    every snapshot but ``_placed``, its palette sorted and its
    cells indexed into it; every sample, its rows run-length encoded
    (``[first tick, rows, states]``). Left out: the copy's label, ``at``,
    ``reference``, ``hash``, ``set_order`` and ``occupied_before``, which
    differ by design and are held by the gates, and the ``_placed``
    snapshot, the entities it placed with it, held to the layout by gate 2;
    the run's own identity is not in a copy at all."""
    events = []
    for event in copy.get("events", []):
        payload = {key: value for key, value in event.items() if key not in ("tick", "op")}
        if isinstance(payload.get("be"), str):
            payload["be"] = _snbt(payload["be"])
        if isinstance(payload.get("contents"), list):
            payload["contents"] = [_content_change(change) for change in payload["contents"]]
        events.append([event["tick"], event["op"], payload])
    snapshots = {name: _snapshot(snapshot) for name, snapshot in
                 sorted(copy.get("snapshots", {}).items()) if name != "_placed"}
    samples = {name: _sample(sample) for name, sample in
               sorted(copy.get("samples", {}).items())}
    return {"events": events, "snapshots": snapshots, "samples": samples}


def trace_digest(trace) -> str:
    """The hex sha256 of ``heaton-voxel trace 1`` and the trace as canonical
    JSON (keys sorted, no spaces, ASCII)."""
    text = json.dumps(trace, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(_TRACE_HEADER + text.encode("ascii")).hexdigest()


# --------------------------------------------------------------------------
# Judgment
# --------------------------------------------------------------------------


@lru_cache(maxsize=None)
def _state(text: str) -> BlockState:
    return BlockState.parse(text)


@lru_cache(maxsize=None)
def _canonical_text(text: str) -> str:
    return state_text(BlockState.parse(text))


def _holds(text: str, props, block) -> bool:
    state = _state(text)
    if block is not None and state.name != block:
        return False
    found = state.properties
    return all(found.get(key) == value for key, value in (props or {}).items())


def _cell_text(cell) -> str:
    return "(" + ", ".join(str(c) for c in cell) + ")"


def _props_text(props, block=None) -> str:
    parts = []
    if block is not None:
        parts.append(block)
    if props:
        parts.append("{" + ", ".join(f"{k}: {v}" for k, v in sorted(props.items())) + "}")
    return " ".join(parts)


def _box_cell(index: int, size) -> tuple:
    """The layout-relative cell of an index of a structure box (y, z, x)."""
    width, _, length = size
    return (index % width - MARGIN, index // (width * length) - MARGIN,
            (index // width) % length - MARGIN)


def _decoded(snapshot) -> list:
    palette = snapshot["palette"]
    return [palette[slot] for slot in snapshot["cells"]]


def _facing_cell(cell, state) -> tuple:
    """The cell beside ``cell`` that ``state`` faces, its ``facing`` as the
    game loads it: the block's default where the state says none."""
    dx, dy, dz = _FACE_STEPS.get(state.canonical().properties.get("facing"), (0, 0, 0))
    return (cell[0] + dx, cell[1] + dy, cell[2] + dz)


def _has_slots(state) -> bool:
    """Whether ``state``'s block holds a container (``block_facts``' slots,
    one or more): what a dropper or a hopper hands an item into."""
    found = None if state is None else block_entity_of(state.name)
    slots = None if found is None else found[1]
    return isinstance(slots, int) and not isinstance(slots, bool) and slots >= 1


def _filled_slots(data) -> set:
    """The slots of a block entity's ``Items`` that hold a stack; an entry
    naming no slot counted on its own."""
    filled = set()
    for index, item in enumerate((data or {}).get("Items") or []):
        if str(item.get("id", _AIR)) != _AIR and int(item.get("count", 1)) > 0:
            filled.add(int(item["Slot"]) if "Slot" in item else ("entry", index))
    return filled


def deterministic_required(case) -> bool:
    """Whether every copy of ``case`` must leave one trace: unless something
    in it draws on the level's unseeded random, spawns an entity or reads
    the game time, so that the case is judged on its assertions alone --
    its layout holds an entity; its scenario drops an item; a dispenser
    holds any item, or is put one (a dispense may spawn or draw); a dropper
    faces a cell holding no container (it spawns its item with a random
    motion); a hopper pushes into a dropper or a dispenser (it can hand it
    a second stack); a dropper's or dispenser's filled slots, and the slots
    the scenario's puts name in it, number more than one (``getRandomSlot``
    draws among them); or the layout holds a daylight detector, which
    reads the sky only on a game tick that is a multiple of 20, so where
    that beat falls against a case's ticks is the launch's game time and a
    measure from a clock's change is a spread, never one tick -- such a
    case holds its arithmetic exactly by a ``Delay`` counted from the
    detector's own change; or its scenario grows the box (a ``Grow``), whose
    random ticks draw on the level's random. Each state is read as the game
    loads it (``loads_as``: an id with no namespace is minecraft's, a
    retired name the block it became). A scenario cannot opt out by itself,
    and a case so judged may still come out deterministic."""
    layout = case.layout
    steps = case.scenario.steps
    if layout.entities or any(isinstance(step, (Drop, Grow)) for step in steps):
        return False
    states = {cell: loads_as(state) for cell, state in layout_cells(layout).items()}
    if any(state.name == _DAYLIGHT_DETECTOR for state in states.values()):
        return False
    puts: dict = {}
    for step in steps:
        if isinstance(step, Put):
            puts.setdefault(tuple(step.at), set()).add(step.slot)
    for cell, state in states.items():
        if state.name == _HOPPER:
            into = states.get(_facing_cell(cell, state))
            if into is not None and into.name in (_DISPENSER, _DROPPER):
                return False
        elif state.name in (_DISPENSER, _DROPPER):
            filled = _filled_slots(layout.block_entities.get(cell)) | puts.get(cell, set())
            if len(filled) > 1 or (state.name == _DISPENSER and filled):
                return False
            if state.name == _DROPPER and not _has_slots(states.get(_facing_cell(cell, state))):
                return False
    return True


def trace_by_chance(case) -> bool:
    """Whether which trace ``case`` records -- one, or None where its copies
    differed -- is chance from run to run, so that gate 5 holds its verdict
    and not its trace: its layout holds a daylight detector, which reads
    the sky on a beat of 20 game ticks that falls where the launch's game
    time puts it, or its scenario grows the box (a ``Grow``), whose random
    ticks draw on the level's random. Narrower than ``not``
    :func:`deterministic_required`: a case judged on its assertions alone
    for any other entity, a drop or a dispenser is not exempt, since
    nothing yet has shown its trace to move (see :func:`same_case_faults`).
    A painting is among them: ``PaintingDoor``'s twin drops its paintings
    as items the game gives a random motion, yet over the door's floor
    every one lies where its ``Lying`` step counts it, and four runs left
    one trace a case (:data:`_ENTITY_PHASE`). Each state is read as the
    game loads it (``loads_as``)."""
    if any(isinstance(step, Grow) for step in case.scenario.steps):
        return True
    return any(loads_as(state).name == _DAYLIGHT_DETECTOR
               for state in layout_cells(case.layout).values())


#: The most groups a failing record keeps whole where its case's trace is
#: chance (:func:`trace_by_chance`). Past it the record keeps only the
#: groups its listed failures were met in (:func:`recorded_groups`). Every
#: such record committed before the gourd farm split into ten or fewer
#: (DaylightClock's twin at ``dusk`` ten, at 10 copies), so each keeps
#: every group it had. GourdFarm's twin is the case past it: its stem
#: fruits on a random tick, so 2,720 copies a frame left 673 to 809
#: traces, every one failing at ``cut0_0``. Kept whole, they made
#: ``gourds.json`` 72.6 MB, 65.2 MB of it traces that say only when a stem
#: happened to fruit (G-gourds, 2026-12-01).
CHANCE_GROUPS = 10


def recorded_groups(judgment) -> tuple:
    """``(groups, met)``: the groups a record of ``judgment`` keeps, and how
    many its copies split into where it keeps fewer, else None. A pass
    keeps none (``case_record`` writes ``groups`` null). A ``fail`` or a
    ``varies`` keeps every group. The one exception is a failing case whose
    trace is chance (:func:`trace_by_chance`) and which split into more
    than :data:`CHANCE_GROUPS` groups. That case keeps the groups its
    listed failures were met in (``Judgment.failure_traces``), in digest
    order. Which traces those are, past the first eight failures, says
    nothing but when the level's random fell. What the record says of
    every copy -- held, the classes and seams, the measures and their
    spread, the failures -- is the judgment's, over all of them."""
    groups = tuple(judgment.groups)
    if judgment.verdict == "pass":
        return (), None
    if judgment.verdict != "fail" or len(groups) <= CHANCE_GROUPS \
            or not trace_by_chance(judgment.case):
        return groups, None
    wanted = frozenset(judgment.failure_traces)
    kept = tuple(group for group in groups if group.trace in wanted)
    if not kept:
        raise NBTError(f"{_what(judgment.case)}: it failed in {len(groups)} traces and "
                       f"none of its listed failures names one, so no trace of it "
                       f"could be kept")
    return kept, len(groups)


def _text_or_none(text) -> str:
    return "none" if text is None else str(text)


def _wake_failure(case, name, count, asked, pending, changes, contents=()) -> Failure:
    """The wake's failure: how many cells it changed against how many were
    asked, naming the first -- a cell whose state changed, or where none
    did, the first block entity it counted -- and the ticks it left
    pending."""
    if count != asked:
        if count and changes:
            first = changes[0]
            text = (f"the wake changed {count} cells, first "
                    f"{_cell_text(local_cell(case, tuple(first['at'])))} from "
                    f"{first['was']} to {first['now']}")
        elif count:
            first = contents[0]
            text = (f"the wake changed {count} cells, first the block entity at "
                    f"{_cell_text(local_cell(case, tuple(first['at'])))} from "
                    f"{_text_or_none(first['was'])} to {_text_or_none(first['now'])}")
        else:
            text = f"the wake changed 0 cells, where {asked} were asked"
        if count and asked:
            text += f", where {asked} were asked"
        if pending:
            text += f", and left {pending} scheduled ticks pending"
    else:
        text = (f"the wake changed {count} cells and left {pending} scheduled "
                f"ticks pending")
    return Failure(name, "the wake", None, text, None, None, "wake")


def _snapshot_observations(snapshot, size, index) -> list:
    tick = snapshot["tick"]
    return [(tick, index, _box_cell(i, size), state)
            for i, state in enumerate(_decoded(snapshot))]


def _first_difference(before, after, entities: bool, size):
    """``(cell, was, now)`` of the first cell two snapshots disagree on, or
    None; with ``entities``, a block entity's text counts."""
    was, now = _decoded(before), _decoded(after)
    for i, (a, b) in enumerate(zip(was, now)):
        if a != b:
            return _box_cell(i, size), a, b
    if entities:
        keys = sorted(set(before["block_entities"]) | set(after["block_entities"]))
        for key in keys:
            a = before["block_entities"].get(key)
            b = after["block_entities"].get(key)
            if a != b:
                cell = tuple(int(c) for c in key.split(","))
                return cell, f"a block entity {a}", f"a block entity {b}"
    return None


def _ticks(count: int) -> str:
    return f"{count} tick" if count == 1 else f"{count} ticks"


def _recorded(payload, key: str, where: str):
    """``payload[key]``, the driver's record of a step: a key it left out is
    the harness's fault (``ValueError``), never a value read as nothing."""
    if key not in payload:
        raise ValueError(f"{where} recorded no {key!r}")
    return payload[key]


def _tally(value, where: str) -> dict:
    """A container's ``items`` or a box's ``loose`` as the driver writes
    them, ``{item id: count}``; anything else is the harness's fault
    (``ValueError``)."""
    if not isinstance(value, dict) or not all(
            isinstance(key, str) and isinstance(count, int) and not isinstance(count, bool)
            for key, count in value.items()):
        raise ValueError(f"{where} recorded {value!r} as what it counted, and a count "
                         f"is an object of item ids to whole numbers")
    return value


def _held_items(payload, where: str):
    """What a container a ``record`` or a cell's ``wait_until`` met holds,
    or None where no container stood there: the driver writes ``items``
    only where one does, so its absence is the protocol's own word for
    none."""
    return _tally(payload["items"], where) if "items" in payload else None


def _counted(tally, item) -> int:
    """How many of ``item`` a tally holds; of every item together for None."""
    return sum(tally.values()) if item is None else tally.get(item, 0)


def _items_text(item, count) -> str:
    """``64 minecraft:iron_ingot``, or ``0 of any item`` for every item."""
    return f"{count} of any item" if item is None else f"{count} {item}"


def _asked_text(step, written) -> str:
    """What a ``Holds`` or a ``Lying`` asked, in words, its box's far corner
    in the cells ``written`` names: ``holds 64 minecraft:iron_ingot``, ``1
    minecraft:stone lying loose in the box to (6, 1, 2)``."""
    if isinstance(step, Holds):
        return f"holds {_items_text(step.item, step.count)}"
    return (f"{_items_text(step.item, step.count)} lying loose in the box to "
            f"{_cell_text(written.high)}")


def _found_text(step, tally, state=None) -> str:
    """What a ``Holds`` or a ``Lying`` found, in its own words: ``holds 12
    minecraft:iron_ingot``, ``no container (<state>)``, ``0 minecraft:stone
    lying loose``."""
    if isinstance(step, Holds):
        if tally is None:
            return f"no container ({state})"
        return f"holds {_items_text(step.item, _counted(tally, step.item))}"
    return f"{_items_text(step.item, _counted(tally, step.item))} lying loose"


def _put_before(value, where: str):
    """What a put found in its slot as the driver writes it: null where no
    slot was read (no container, or a slot past its size), else ``{"item",
    "count"}``, the item null for an empty slot; anything else is the
    harness's fault (``ValueError``)."""
    if value is None:
        return None
    if not isinstance(value, dict) or set(value) != {"item", "count"} \
            or not (value["item"] is None or isinstance(value["item"], str)) \
            or not isinstance(value["count"], int) or isinstance(value["count"], bool):
        raise ValueError(f"{where} recorded {value!r} as what the slot held, and that "
                         f"is null or an object of its item, or null, and its count")
    return value


def _content_changes(payload, where: str) -> list:
    """A wake's ``contents``, every block entity whose saved data changed,
    each held to its four keys; an absent one is the protocol's word for
    none."""
    changes = payload.get("contents", [])
    if not isinstance(changes, list):
        raise ValueError(f"{where} recorded {changes!r} as its contents, and they are "
                         f"a list")
    for change in changes:
        if not isinstance(change, dict):
            raise ValueError(f"{where} recorded {change!r} among its contents, and each "
                             f"is an object")
        for key in ("at", "was", "now", "counted"):
            _recorded(change, key, f"{where} a contents entry")
        if not isinstance(change["counted"], bool):
            raise ValueError(f"{where} recorded counted {change['counted']!r}, and it "
                             f"is true or false")
    return changes


def _assess(case, trace, placed) -> tuple:
    """``(held, failures, measures, wake_changes, played, build_changes)`` of
    one normalized trace. Raises ``ValueError`` where the trace does not
    follow the scenario, or leaves out what its step records: that is the
    harness's fault, never the machine's."""
    name = case.local.name
    size = _structure_size(case)
    events = [event for event in trace["events"] if event[1] != "pulse_end"]
    snapshots = trace["snapshots"]
    samples = trace["samples"]
    position = 0
    last = 0
    failures = []
    measures = {}
    changed = set()
    observations = []
    wakes = []
    for index, (step, written) in enumerate(zip(case.scenario.steps, case.local.steps)):
        op = _op(step)
        label = _label(step, index)
        title = getattr(step, "name", None) or f"{_op_word(step)} #{index}"
        tick, payload = None, None
        if op in ("wake", "record", "wait_until", "watch", "use", "press", "pulse",
                  "drop", "time", "put", "loose", "still", "random_tick"):
            if position >= len(events):
                raise ValueError(f"{name}: step {index}, {op}, left no event")
            tick, found, payload = events[position]
            position += 1
            if found != op or (label is not None and payload.get("label") != label):
                raise ValueError(f"{name}: step {index} is {op} {label or ''}, and its "
                                 f"event is {found} {payload.get('label') or ''}")
        context = f"{name}: step {index}, {op},"
        if isinstance(step, Snapshot):
            snapshot = _named(snapshots, step.name, name)
            observations += _snapshot_observations(snapshot, size, index)
        elif isinstance(step, Unchanged):
            snapshot = _named(snapshots, f"_unchanged_{index}", name)
            observations += _snapshot_observations(snapshot, size, index)
            difference = _first_difference(_named(snapshots, step.since, name), snapshot,
                                           step.block_entities, size)
            if difference is not None:
                cell, was, now = difference
                where = local_cell(case, cell)
                failures.append(Failure(
                    name, title, where, f"every cell as snapshot {step.since} held it",
                    f"{now} at {_cell_text(where)}, where it held {was}",
                    snapshot["tick"], "unchanged"))
        elif isinstance(step, Wake):
            moved = list(_recorded(payload, "immediate", context)) + \
                list(_recorded(payload, "settle", context))
            # A block entity whose saved data changed counts where the game
            # said it is neither a container nor ticked by its block.
            counted = [change for change in _content_changes(payload, context)
                       if change["counted"]]
            cells = {tuple(change["at"]) for change in moved}
            cells |= {tuple(change["at"]) for change in counted}
            changed |= cells
            pending = _recorded(payload, "pending", context)
            wakes.append((index, tick, tick + step.settle, moved))
            if step.changes is not None and (len(cells) != step.changes or pending):
                failures.append(_wake_failure(case, name, len(cells), step.changes,
                                              pending, moved, counted))
        elif isinstance(step, Put):
            found_state = _recorded(payload, "found", context)
            observations.append((tick, index, tuple(_recorded(payload, "at", context)),
                                 found_state))
            _put_before(_recorded(payload, "before", context), context)
            if not _recorded(payload, "done", context):
                failures.append(Failure(name, "the put", written.at,
                                        "a put a player could make",
                                        f"{found_state}: {_recorded(payload, 'why', context)}",
                                        tick, "stimulus"))
            last = tick
        elif isinstance(step, (Use, Press)):
            found_state = _recorded(payload, "found", context)
            observations.append((tick, index, tuple(_recorded(payload, "at", context)),
                                 found_state))
            if not _recorded(payload, "done", context):
                failures.append(Failure(name, f"the {step.op}", written.at,
                                        f"a {'lever' if step.op == 'use' else 'button'}",
                                        found_state, tick, "stimulus"))
            last = tick
        elif isinstance(step, Pulse):
            if not _recorded(payload, "done", context):
                failures.append(Failure(name, "the pulse", written.at,
                                        "no block entity", _recorded(payload, "was", context),
                                        tick, "stimulus"))
            last = tick
        elif isinstance(step, (Drop, SetTime, Grow)):
            last = tick
        elif isinstance(step, Expect) and step.within == 0:
            state = _recorded(payload, "state", context)
            observations.append((tick, index, step.at, state))
            if step.name is not None:
                measures[step.name] = tick - last
            if not _holds(state, step.props, step.block):
                failures.append(Failure(name, title, written.at,
                                        _props_text(written.props, written.block),
                                        state, tick, "assertion"))
        elif isinstance(step, (Expect, WaitUntil)):
            window = step.within if isinstance(step, Expect) else step.timeout
            since = _recorded(payload, "since", context)
            satisfied = _recorded(payload, "satisfied", context)
            state = _recorded(payload, "state", context)
            if since != last:
                raise ValueError(f"{name}: step {index} counted from tick {since}, and "
                                 f"the last stimulus was at tick {last}")
            if satisfied is not None and not _holds(state, step.props, step.block):
                raise ValueError(f"{name}: step {index} was satisfied at tick "
                                 f"{satisfied} by {state}, which does not hold "
                                 f"{_props_text(step.props, step.block)}")
            seen = satisfied if satisfied is not None else max(tick, since + window)
            observations.append((seen, index, step.at, state))
            # A step that began after the stimulus's own tick and found its
            # condition already holding on its first reading shows only
            # that the condition arose by then, not when: its count from
            # the stimulus is unknown, and it is no measure.
            late = satisfied is not None and satisfied == tick > since
            if step.measure is not None:
                measures[step.measure] = (None if satisfied is None or late
                                          else satisfied - since)
            if isinstance(step, Expect) and satisfied is None:
                failures.append(Failure(name, title, written.at,
                                        _props_text(written.props, written.block),
                                        state, seen, "assertion"))
            elif isinstance(step, Expect) and satisfied - since > step.within:
                # Read only after its window closed: holding then shows
                # nothing about the window.
                failures.append(Failure(
                    name, title, written.at,
                    f"{_props_text(written.props, written.block)} within "
                    f"{_ticks(step.within)} of the stimulus at tick {since}",
                    f"{state} on the step's first reading", satisfied, "assertion"))
        elif isinstance(step, Holds) and step.within == 0:
            state = _recorded(payload, "state", context)
            observations.append((tick, index, step.at, state))
            tally = _held_items(payload, context)
            if step.name is not None:
                measures[step.name] = tick - last
            if tally is None or _counted(tally, step.item) != step.count:
                failures.append(Failure(name, title, written.at,
                                        _asked_text(step, written),
                                        _found_text(step, tally, state), tick, "assertion"))
        elif isinstance(step, Lying) and step.within == 0:
            tally = _tally(_recorded(payload, "loose", context), context)
            if step.name is not None:
                measures[step.name] = tick - last
            if _counted(tally, step.item) != step.count:
                failures.append(Failure(name, title, written.low,
                                        _asked_text(step, written),
                                        _found_text(step, tally), tick, "assertion"))
        elif isinstance(step, (Holds, Lying)):
            since = _recorded(payload, "since", context)
            satisfied = _recorded(payload, "satisfied", context)
            if isinstance(step, Holds):
                state = _recorded(payload, "state", context)
                tally = _held_items(payload, context)
                cell = written.at
            else:
                state, cell = None, written.low
                tally = _tally(_recorded(payload, "loose", context), context)
            if since != last:
                raise ValueError(f"{name}: step {index} counted from tick {since}, and "
                                 f"the last stimulus was at tick {last}")
            asked = _asked_text(step, written)
            found = _found_text(step, tally, state)
            if satisfied is not None and (tally is None
                                          or _counted(tally, step.item) != step.count):
                raise ValueError(f"{name}: step {index} was satisfied at tick "
                                 f"{satisfied}, and found {found}, which does not "
                                 f"hold {asked}")
            seen = satisfied if satisfied is not None else max(tick, since + step.within)
            if state is not None:
                observations.append((seen, index, step.at, state))
            # As an Expect's: a reading that began after the stimulus's own
            # tick and found the count already met shows only that it was
            # met by then, so it is no measure, and past its window a
            # failure.
            late = satisfied is not None and satisfied == tick > since
            if step.measure is not None:
                measures[step.measure] = (None if satisfied is None or late
                                          else satisfied - since)
            if satisfied is None:
                failures.append(Failure(name, title, cell, asked, found, seen,
                                        "assertion"))
            elif satisfied - since > step.within:
                failures.append(Failure(
                    name, title, cell,
                    f"{asked} within {_ticks(step.within)} of the stimulus at tick {since}",
                    f"{found} on the step's first reading", satisfied, "assertion"))
        elif isinstance(step, Delay):
            since = _recorded(payload, "since", context)
            first = _recorded(payload, "first", context)
            then = _recorded(payload, "then", context)
            if since != last:
                raise ValueError(f"{name}: step {index} counted from tick {since}, and "
                                 f"the last stimulus was at tick {last}")
            (a, pa), (b, pb) = written.first, written.then
            asked = (f"{_props_text(pa)}, then {_cell_text(b)} {_props_text(pb)} "
                     f"{_ticks(step.ticks)} later")
            # A condition the watch's own first reading found holding, taken
            # after the stimulus's tick, first held somewhere between the
            # two, so no gap from it is the delay: a failure, said, and no
            # measure. So is a second condition that held before the first,
            # since a measure is a count of ticks, 0 or more.
            early = next((which for which, held_at in (("first", first), ("second", then))
                          if held_at is not None and held_at == tick > since), None)
            gap = then - first if first is not None and then is not None else None
            measure = gap if early is None and gap is not None and gap >= 0 else None
            if step.name is not None:
                measures[step.name] = measure
            if early is not None:
                failures.append(Failure(
                    name, title, a, f"{asked}, after the stimulus at tick {since}",
                    f"the {early} already holding on the watch's first reading", tick,
                    "assertion"))
            elif gap != step.ticks:
                found = (f"{_ticks(gap)} later" if measure is not None
                         else f"the second held {_ticks(-gap)} before the first"
                         if gap is not None
                         else "the first never held" if first is None
                         else "the second never held")
                failures.append(Failure(
                    name, title, a, asked, found,
                    then if then is not None else since + step.timeout, "assertion"))
        elif isinstance(step, Still):
            _judge_still(step, payload, tick, last, index, title, name, measures,
                         failures)
        elif isinstance(step, Sample):
            sample = _named(samples, step.name, name)
            cells = [tuple(cell) for cell in sample["cells"]]
            for first_tick, rows, slots in sample["runs"]:
                for row in range(rows):
                    row_tick = first_tick + row * sample["every"]
                    for cell, slot in zip(cells, slots):
                        observations.append((row_tick, index, cell, sample["palette"][slot]))
    if position != len(events):
        raise ValueError(f"{name}: {len(events) - position} events past the last step "
                         f"the scenario makes")
    if any(isinstance(step, Wake) and step.changes is None for step in case.scenario.steps):
        # A wake that records without judging (the bench's own) never
        # showed the copy at rest, so what changed after it may be the
        # wake's own doing still running, and what a wake causes is rest,
        # never play: such a case teaches the play table nothing.
        played, built = frozenset(), frozenset()
    else:
        played, built = _play(case, observations, wakes, placed, size)
    held = not failures
    return held, tuple(failures), measures, len(changed), played, built


def _judge_still(step, payload, tick, last, index, title, name, measures,
                 failures) -> None:
    """One :class:`Still`'s event, judged into ``measures`` and
    ``failures``: ``tick`` the step's first reading, ``last`` the tick of
    the last stimulus before it.

    Satisfied at ``s``, it holds, and named, its measure is ``s - since``
    wherever its first reading was taken at or before ``since`` or was not
    itself still -- ``s`` past that reading, so the box was seen moving
    after the stimulus and the first of its two still readings is the tick
    it came still -- and unknown, None, only where that first reading came
    after ``since`` and was itself the first still one, ``s`` equal to it,
    since the box may have come still before anybody looked.
    Satisfied null, it fails, naming the moving pistons and the pending
    ticks of its last reading, at that reading's tick (the failure's own,
    which a record renders ``at tick <t>``): since + timeout + 1, or its
    first reading where that already fell past the window. Raises
    ``ValueError`` where the event counts from another tick than the last
    stimulus, or was satisfied before its first reading or after its
    window: the driver's fault, never the machine's."""
    context = f"{name}: step {index}, still,"
    since = _recorded(payload, "since", context)
    satisfied = _recorded(payload, "satisfied", context)
    if since != last:
        raise ValueError(f"{name}: step {index} counted from tick {since}, and "
                         f"the last stimulus was at tick {last}")
    if satisfied is not None and not tick <= satisfied <= since + step.timeout:
        raise ValueError(f"{name}: step {index} was satisfied at tick {satisfied}, "
                         f"outside its readings from tick {tick} to "
                         f"{since + step.timeout}")
    late = satisfied is not None and satisfied == tick > since
    if step.measure is not None:
        measures[step.measure] = (None if satisfied is None or late
                                  else satisfied - since)
    if satisfied is None:
        moving = _recorded(payload, "moving", context)
        pending = _recorded(payload, "pending", context)
        seen = max(tick, since + step.timeout + 1)
        failures.append(Failure(name, title, None,
                                f"the box still within {_ticks(step.timeout)}",
                                f"{moving} moving pistons and {pending} scheduled "
                                f"ticks", seen, "still"))


def _op_word(step) -> str:
    if isinstance(step, Delay):
        return "delay"
    if isinstance(step, Holds):
        return "holds"
    if isinstance(step, Lying):
        return "lying"
    if isinstance(step, Still):
        return "still"
    return "expect"


def _named(table, key, scenario):
    if key not in table:
        raise ValueError(f"{scenario}: the trace holds no {key!r}")
    return table[key]


def _placed_states(case, placed, size) -> dict:
    """``{cell: state}`` of the box as placed: the copy's own ``_placed``
    snapshot, or the layout in its margin where a copy has none."""
    if placed is not None:
        return {_box_cell(i, size): state for i, state in enumerate(_decoded(placed))}
    structure = with_margin(case.layout)
    palette = ["minecraft:air" if state.name == STRUCTURE_VOID else state_text(state)
               for state in structure.palette]
    return {_box_cell(i, size): palette[slot]
            for i, slot in enumerate(structure.indices())}


def _play(case, observations, wakes, placed, size) -> tuple:
    """``(played, build_changes)``: every ``(block, property)`` a cell seen
    twice with one block changed, from the end of the first wake (or from
    ``_placed`` with none). A wake's own changes are rest corrections,
    never play."""
    seen = _placed_states(case, placed, size)
    if wakes:
        index, tick, end, moved = wakes[0]
        for change in moved:
            seen[tuple(change["at"])] = change["now"]
        start = (end, index)
    else:
        start = (0, -1)
    later = []
    for index, tick, end, moved in wakes[1:]:
        for change in moved:
            later.append((change.get("tick", tick), index, tuple(change["at"]),
                          change["now"], True))
    windows = [(tick, end, index) for index, tick, end, _ in wakes]
    entries = [(t, i, c, s, False) for t, i, c, s in observations
               if (t, i) > start and not any(i < w and a < t <= b for a, b, w in windows)]
    played, built = set(), set()
    for tick, index, cell, state, silent in sorted(entries + later, key=lambda e: (e[0], e[1])):
        previous = seen.get(cell)
        seen[cell] = state
        if silent or previous is None or previous == state:
            continue
        a, b = _state(previous), _state(state)
        if a.name != b.name:
            continue
        was, now = a.properties, b.properties
        for prop in sorted(set(was) | set(now)):
            if was.get(prop) != now.get(prop):
                (built if prop in NEVER_PLAY else played).add((a.name, prop))
    return frozenset(played), frozenset(built)


def evaluate(case, copy) -> Outcome:
    """One copy of ``case`` as the driver wrote it, judged: every assertion
    of its scenario (``Expect``, ``Unchanged``, ``Delay``, ``Holds``,
    ``Lying``), every stimulus (a use or press that met no lever or button,
    a pulse at a block entity, a put the game would not take from a
    player), and each wake's count of distinct cells changed -- a cell for
    its state, or for a block entity the game counts -- with no scheduled
    tick left pending; its measures counted from the last stimulus before each,
    a ``Delay``'s the difference of its two first ticks; and what it played
    after its wake. A step that began after the stimulus's tick and found
    its condition already holding on its first reading measures nothing: an
    ``Expect`` read so past its window fails, and a ``Delay`` so read fails
    whatever its gap. A case whose wake records without judging plays
    nothing. Every cell a failure names is local to the scenario as
    written. Raises ``ValueError`` where the copy does not follow the
    scenario or leaves out what a step records."""
    trace = normalize(copy)
    digest = trace_digest(trace)
    return _outcome(case, trace, digest, copy.get("snapshots", {}).get("_placed"))


def _outcome(case, trace, digest, placed) -> Outcome:
    held, failures, measures, wake_changes, played, built = _assess(case, trace, placed)
    return Outcome(digest, held, failures, measures, wake_changes, played, built)


def _failure_parts(failure: Failure) -> tuple:
    """``(expect, observed, tick)`` of a fixture's failure record, the forms
    ``scenario.failed_text`` renders."""
    if failure.kind == "stimulus":
        return (f"{failure.step} at {_cell_text(failure.cell)} found {failure.found}",
                None, None)
    if failure.kind == "wake":
        return failure.asked, None, None
    if failure.kind in ("unchanged", "still"):
        return f"{failure.step} asked {failure.asked}", failure.found, failure.tick
    return (f"{failure.step} at {_cell_text(failure.cell)} asked {failure.asked}",
            failure.found, failure.tick)


def failure_record(failure: Failure, launch: int, repeat: int, label: str) -> dict:
    """A failure as a fixture records it."""
    expect, observed, tick = _failure_parts(failure)
    return {"scenario": failure.scenario, "expect": expect, "launch": launch,
            "repeat": repeat, "copy": label, "observed": observed, "tick": tick}


class _Judge:
    """Every copy of one case, judged as it arrives: a trace once judged is
    not judged again, since a copy's outcome is its trace's."""

    def __init__(self, case):
        self.case = case
        self.observed = []
        self.traces = {}
        self._known = {}

    def add(self, launch: int, repeat: int, copy) -> Outcome:
        trace = normalize(copy)
        digest = trace_digest(trace)
        known = self._known.get(digest)
        if known is None:
            known = _outcome(self.case, trace, digest,
                             copy.get("snapshots", {}).get("_placed"))
            self._known[digest] = known
            self.traces[digest] = trace
        self.observed.append(Observed(launch, repeat, copy.get("label"),
                                      tuple(copy.get("reference")), known))
        return known

    def judgment(self) -> Judgment:
        return verdict_of(self.case, self.observed, self.traces)


def judge(case, executions) -> Judgment:
    """``case``'s verdict over every copy of every execution, each
    ``(launch, repeat, result)`` as the driver wrote it."""
    judging = _Judge(case)
    for launch, repeat, result in executions:
        for copy in result.get("copies") or []:
            judging.add(launch, repeat, copy)
    return judging.judgment()


def verdict_of(case, observed, traces) -> Judgment:
    """The verdict of every observed copy of ``case``: a pass when every
    copy held and left one trace, or several where the case may differ by
    chance (:func:`deterministic_required`); ``varies`` when every copy held
    and a case that must be identical left several; ``fail`` otherwise."""
    if not observed:
        raise ValueError(f"{case.rule}: no copy was observed")
    outcomes = [o.outcome for o in observed]
    digests = sorted({o.trace for o in outcomes})
    every = all(o.held for o in outcomes)
    if not every:
        verdict = "fail"
    elif len(digests) == 1 or not deterministic_required(case):
        verdict = "pass"
    else:
        verdict = "varies"
    deterministic = len(digests) == 1
    classes, seams = set(), set()
    by_trace: dict = {}
    # Each seamed residue's reference cell, from the first execution that
    # stood a copy there: the cell a record names it by.
    refs: dict = {}
    for o in observed:
        site = hash_class(o.reference, case.size)
        entry = by_trace.setdefault(o.outcome.trace, [0, set(), set(), set(), o.outcome.held])
        entry[0] += 1
        entry[3].add((o.launch, o.repeat))
        if site.interior:
            classes.add(site.index)
            entry[1].add(site.index)
        else:
            seams.add(site.residue)
            entry[2].add(site.residue)
            first = ((o.launch, o.repeat), tuple(o.reference))
            if site.residue not in refs or first < refs[site.residue]:
                refs[site.residue] = first
    groups = tuple(Group(digest, entry[0], frozenset(entry[1]), frozenset(entry[2]),
                         tuple(sorted(entry[3])), entry[4])
                   for digest, entry in sorted(by_trace.items()))
    failures, failure_traces = [], {}
    for o in observed:
        for failure in o.outcome.failures:
            if len(failures) < 8:
                failures.append(failure_record(failure, o.launch, o.repeat, o.label))
                failure_traces.setdefault(o.outcome.trace, None)
    names = sorted({name for o in outcomes for name in o.measures})
    if deterministic:
        measures, spread = dict(outcomes[0].measures), None
    else:
        measures, spread = {}, {}
        for name in names:
            values = [o.measures.get(name) for o in outcomes]
            if all(v == values[0] for v in values):
                measures[name] = values[0]
            whole = [v for v in values if v is not None]
            spread[name] = [min(whole) if whole else None,
                            None if None in values or not whole else max(whole)]
    played = built = None
    if verdict == "pass":
        played = _by_block(p for o in outcomes for p in o.played)
        built = _by_block(p for o in outcomes for p in o.build_changes)
    launches = sorted({o.launch for o in observed})
    repeats = min(len({o.repeat for o in observed if o.launch == launch})
                  for launch in launches)
    return Judgment(
        case=case, verdict=verdict, deterministic=deterministic,
        trace=digests[0] if deterministic else None, groups=groups,
        failures=tuple(failures), measures=measures, spread=spread,
        wake_changes=max(o.wake_changes for o in outcomes), played=played,
        build_changes=built, classes=frozenset(classes), seams=frozenset(seams),
        launches=len(launches), repeats=repeats, copies=len(observed),
        held=sum(1 for o in outcomes if o.held),
        traces={digest: traces[digest] for digest in digests if digest in traces},
        seam_refs=tuple(refs[residue][1] for residue in sorted(refs)),
        failure_traces=tuple(failure_traces))


def _by_block(pairs) -> dict:
    table: dict = {}
    for block, prop in pairs:
        table.setdefault(block, set()).add(prop)
    return {block: sorted(props) for block, props in sorted(table.items())}


def predict_locational(reference) -> str:
    """Which piston of ``bench.locational`` wins at a site: ``"east"`` when
    the dust's evaluator set, at ``reference + (1, 1, 1)``, meets its east
    neighbor before both its north and its west, else ``"west"``."""
    x, y, z = reference
    order = wire_set_order(x + 1, y + 1, z + 1)
    east = order.index("east")
    return "east" if east < order.index("north") and east < order.index("west") else "west"


def locational_winner(trace, size) -> str | None:
    """Which piston of ``bench.locational`` extended, read off its ``after``
    snapshot: the head in the cell between them faces the way it was
    pushed. None where no head stands there."""
    snapshot = trace["snapshots"].get("after")
    if snapshot is None:
        return None
    states = _decoded(snapshot)
    width, _, length = size
    index = (1 + MARGIN) * width * length + (0 + MARGIN) * width + (1 + MARGIN)
    state = _state(states[index])
    if state.name != "minecraft:piston_head":
        return None
    return {"east": "west", "west": "east"}.get(state.properties.get("facing"))


def predict_clear(reference) -> str:
    """Which piston of ``bench.clear_order`` wins at a site whose reference
    cell is ``reference``: ``"down"``, the piston behind the observer
    watching the upper granite, where that granite's cell, ``reference +
    (3, 3, 2)``, falls in a bucket no later than the southern one's,
    ``reference + (3, 2, 3)``; else ``"north"``. The sticky piston's
    ``moveBlocks`` clears the cells its travel vacates in its map's order
    (``scenario.map_order``: buckets ascending, a bucket's chain in the
    order put, javap 26.3), and each cleared cell's shape update starts the
    observer watching it; the one updated first fires first, its piston's
    block event runs first and takes the cell between the two, and the
    other's resolver then meets a moving piston there. Up moves a hash by
    31 and south by 961, 15 and 1 mod 16, so at an interior site the two
    cells never share a bucket and the 256 classes split 128 to 128. A
    tie, which only a seamed site can give, goes to the upper cell, which
    the resolver lists first (``addBranchingBlocks`` walks
    ``Direction.values()``, javap 26.3), so it is put in the map first."""
    x, y, z = reference
    upper = bucket(x + _CLEAR_UPPER[0], y + _CLEAR_UPPER[1], z + _CLEAR_UPPER[2])
    south = bucket(x + _CLEAR_SOUTH[0], y + _CLEAR_SOUTH[1], z + _CLEAR_SOUTH[2])
    return "down" if upper <= south else "north"


def clear_winner(trace) -> str | None:
    """Which piston of ``bench.clear_order`` took the cell between the two,
    read off its sample ``x`` of that cell: the first state sampled there
    that is no air, a moving piston facing ``"down"`` or ``"north"``, the
    way its piston pushed. None where the trace holds no such sample, the
    cell stayed air, or the first thing in it was anything else."""
    sample = trace["samples"].get("x")
    if sample is None:
        return None
    for _, _, slots in sample["runs"]:
        state = _state(sample["palette"][slots[0]])
        if state.name in AIR_BLOCKS:
            continue
        facing = state.properties.get("facing")
        if state.name == "minecraft:moving_piston" and facing in ("down", "north"):
            return facing
        return None
    return None


def _race_hoppers(case) -> tuple:
    """``(middle, sides)`` of ``bench.ticker_race``'s turned layout: the cell
    of the hopper facing down, and the two hoppers that push into it, in
    ``(y, x, z)`` order -- the order a structure makes its block entities
    in, each run of blocks carrying one sorted by ``y``, then ``x``, then
    ``z`` (``StructureTemplate.buildInfoList``, javap, 26.3). Raises
    :class:`NBTError` for a layout that is no such race."""
    hoppers = {cell: state.canonical() for cell, state in layout_cells(case.layout).items()
               if state.name == _HOPPER}
    middle = [cell for cell, state in hoppers.items()
              if state.properties.get("facing") == "down"]
    sides = sorted((cell for cell, state in hoppers.items()
                    if len(middle) == 1 and _facing_cell(cell, state) == middle[0]),
                   key=lambda cell: (cell[1], cell[0], cell[2]))
    if len(middle) != 1 or len(sides) != 2:
        raise NBTError(f"{_what(case)}: a ticker race is a hopper facing down and two "
                       f"hoppers pushing into it, and this layout holds "
                       f"{len(hoppers)} hoppers")
    return middle[0], tuple(sides)


def predict_ticker(case) -> str:
    """Which item a ticker race's middle hopper (``bench.ticker_race``'s,
    ``bench.ticker_race_2``'s) takes into its one free slot: the one the
    side hopper first in ``(y, x, z)`` order of the case's turned layout
    holds. Every block of the race that carries a block entity is stored
    with one, so a copy's are made, and their tickers registered, in that
    order; both side hoppers unlock in one tick, and at the next the first
    to tick fills the slot, which then takes nothing else.
    ``bench.ticker_race``: stone in the frames south, west, north mirrored
    and east mirrored, dirt in the other four. ``bench.ticker_race_2``:
    stone facing south, west, west mirrored and north mirrored, dirt facing
    north, east, south mirrored and east mirrored.

    In every frame of ``bench.ticker_race`` the two side hoppers stand apart
    along one axis alone, x facing south or north and z facing west or
    east, so its run bears out that the one lower along that axis ticks
    first, and no more: ``(y, z, x)`` names the same winner as ``(y, x,
    z)`` in all eight frames. ``bench.ticker_race_2``'s side hoppers stand
    apart along x and z both, and in four of its frames ``(y, z, x)`` names
    the other item, so its run is what says the sort takes x before z."""
    layout = case.layout
    _, sides = _race_hoppers(case)
    held = Contents.read(layout.block_entities[sides[0]], layout.data_version)
    if len(held.items) != 1:
        raise NBTError(f"{_what(case)}: a side hopper of the race holds one stack, and "
                       f"the one at {sides[0]} holds {held.describe()}")
    return held.items[0][1].item


def ticker_winner(trace, case) -> str | None:
    """Which item the middle hopper of ``bench.ticker_race`` took, read off
    its ``after`` snapshot: the item in its last slot, slot 4, where the
    first four hold cobblestone; None where the slot is empty, or the trace
    holds no ``after`` or no block entity there."""
    return _winner_at(trace, _race_hoppers(case)[0])


def _winner_at(trace, middle):
    """The item in slot 4 of the hopper at ``middle`` in ``trace``'s
    ``after`` snapshot, or None (:func:`ticker_winner`)."""
    snapshot = trace["snapshots"].get("after")
    if snapshot is None:
        return None
    text = snapshot["block_entities"].get(",".join(str(c) for c in middle))
    if text is None:
        return None
    for item in parse_snbt(text).get("Items") or []:
        if int(item.get("Slot", -1)) == 4:
            return str(item.get("id"))
    return None


def ticker_faults(judgment, observed) -> list:
    """Gate 3 for ``bench.ticker_race`` and ``bench.ticker_race_2``: the
    frame's verdict a pass, and in
    every copy the middle hopper holding in its last slot the item
    :func:`predict_ticker` names -- a copy whose winner is another said by
    name, the first four of them, and how many there were."""
    case = judgment.case
    faults = []
    if judgment.verdict != "pass":
        faults.append(f"{_what(case)}: the game's verdict is {judgment.verdict}, and the "
                      f"race passes in every frame, its copies one trace")
    predicted = predict_ticker(case)
    middle = _race_hoppers(case)[0]
    wrong = []
    for o in observed:
        trace = judgment.traces.get(o.outcome.trace)
        winner = None if trace is None else _winner_at(trace, middle)
        if winner != predicted:
            wrong.append(f"{_what(case)}, copy {o.label} of {o.launch}.{o.repeat}: the "
                         f"middle hopper took {winner or 'nothing'}, and template order "
                         f"puts the {predicted.rpartition(':')[2]} hopper first")
    faults += wrong[:4]
    if len(wrong) > 4:
        faults.append(f"{_what(case)}: {len(wrong)} copies in all took another item than "
                      f"template order puts first, the first four named above")
    return faults


# --------------------------------------------------------------------------
# The gates
# --------------------------------------------------------------------------


def _what(case) -> str:
    return f"{case.rule} ({case.facing}{', mirrored' if case.mirrored else ''})"


def environment_faults(result) -> list:
    """Gate 1's own half: the dimension, the bench's game rules, the clock
    and the weather as a test ran, each read as the driver recorded it: a
    value it left out is a fault, never taken for the bench's."""
    label = f"{result.get('id')}#{result.get('run')}"
    if result.get("mode") != "copies" and result.get("mode") != "calibrate":
        return []
    faults = []
    if result.get("dimension") != OVERWORLD:
        faults.append(f"{label}: ran in {result.get('dimension')!r}, not {OVERWORLD}")
    environment = result.get("environment")
    if not isinstance(environment, dict):
        return faults + [f"{label}: the result records no environment"]
    if "error" in environment:
        return faults + [f"{label}: the environment did not read: {environment['error']}"]
    rules = environment.get("rules")
    if not isinstance(rules, dict):
        faults.append(f"{label}: the environment records no game rules")
    else:
        for rule, value in sorted(BENCH_RULES.items()):
            wanted = str(value).lower() if isinstance(value, bool) else str(value)
            if rules.get(rule) != wanted:
                faults.append(f"{label}: the game rule {rule} stood at "
                              f"{rules.get(rule)!r}, and the bench sets it to {wanted!r}")
    clock = environment.get("clock")
    if clock != BENCH_CLOCK or isinstance(clock, bool):
        faults.append(f"{label}: the overworld clock stood at {clock!r}, and the bench "
                      f"pins it at {BENCH_CLOCK}")
    for weather in ("raining", "thundering"):
        if environment.get(weather) is not False:
            faults.append(f"{label}: {weather} stood at {environment.get(weather)!r}, "
                          f"and the bench clears the weather")
    return faults


def placement_expectation(case) -> list:
    """What gate 2 holds a ``_placed`` snapshot to, cell by cell over the
    structure box: the layout in its margin, each state as ``state_text``
    writes it and a structure void as the air the game leaves there."""
    structure = with_margin(case.layout)
    palette = ["minecraft:air" if state.name == STRUCTURE_VOID else state_text(state)
               for state in structure.palette]
    return [palette[slot] for slot in structure.indices()]


def placement_faults(case, copy, expected=None, *, layout=None) -> list:
    """Gate 2 over one copy: its hash, its class or seam and its wire-set
    order as the model computes them at its reference, its ``_placed``
    snapshot the layout state for state (``expected``, from
    :func:`placement_expectation`), and a block entity, readable, wherever
    the layout holds one, holding every key and value the layout's gives
    but its ``id``, each compared as parsed NBT, its type and all -- a key
    the game dropped is one it did not read. The driver records a block
    entity as ``BlockEntity.saveWithoutMetadata`` writes it, which holds no
    ``id`` (javap 26.3: ``saveAdditional`` and the components, nothing
    else): its type is its block's, which the state for state comparison
    holds. Where the layout holds an entity, or the copy placed one, every
    entity it holds stands in its cell as the layout's reads, and no other
    (:func:`_placed_entity_faults`).

    ``layout`` is ``case.layout``, read here where it is not given. A case
    hands out a copy of its layout at each read, so a caller judging many
    copies of one case reads it once and hands it to each, as it does
    ``expected``; gate 2 only reads it."""
    label = copy.get("label")
    what = f"{_what(case)}, copy {label}"
    reference = tuple(copy.get("reference") or ())
    faults = []
    if len(reference) != 3:
        return [f"{what}: no reference"]
    if copy.get("hash") != position_hash(*reference):
        faults.append(f"{what}: the game hashed {reference} to {copy.get('hash')}, "
                      f"and the model to {position_hash(*reference)}")
    site = hash_class(reference, case.size)
    if isinstance(label, str) and label.startswith("c"):
        if not site.interior or f"c{site.index:03d}" != label:
            faults.append(f"{what}: planned as {label}, and its reference {reference} "
                          f"is {site}")
    elif site.interior:
        faults.append(f"{what}: planned seamed, and its reference {reference} is {site}")
    order = tuple(copy.get("set_order") or ())
    if order != wire_set_order(*reference):
        faults.append(f"{what}: the game's wire set at {reference} iterates "
                      f"{' '.join(order)}, the model's {' '.join(wire_set_order(*reference))}")
    placed = (copy.get("snapshots") or {}).get("_placed")
    if placed is None:
        return faults + [f"{what}: no _placed snapshot"]
    if expected is None:
        expected = placement_expectation(case)
    if layout is None:
        layout = case.layout
    size = tuple(n + 2 * MARGIN for n in layout.size)
    try:
        texts = [_canonical_text(name) for name in placed["palette"]]
        found = [texts[slot] for slot in placed["cells"]]
    except (ValueError, IndexError, TypeError) as error:
        return faults + [f"{what}: the _placed snapshot does not read: {error}"]
    if found != expected:
        if len(found) != len(expected):
            faults.append(f"{what}: _placed holds {len(found)} cells, the structure "
                          f"{len(expected)}")
        else:
            index = next(i for i, (a, b) in enumerate(zip(found, expected)) if a != b)
            cell = _box_cell(index, size)
            void = layout.get_block(*cell).name == STRUCTURE_VOID \
                if all(0 <= c < n for c, n in zip(cell, layout.size)) else False
            held = ("the layout leaves it void, so the air of the fresh box stands"
                    if void else f"the layout holds {expected[index]}")
            faults.append(f"{what}: placed {found[index]} at {cell}, where {held}")
    entities = placed.get("block_entities")
    if not isinstance(entities, dict):
        return faults + [f"{what}: the _placed snapshot records no block entities"]
    for (x, y, z), data in sorted(layout.block_entities.items()):
        text = entities.get(f"{x},{y},{z}")
        held = f"the layout holds a block entity ({data.get('id')}) at {(x, y, z)}"
        if text is None:
            faults.append(f"{what}: {held}, and the copy placed none there")
            continue
        try:
            stood = parse_snbt(text)
        except NBTError as error:
            faults.append(f"{what}: {held}, and what the copy placed there does not "
                          f"read: {error}")
            continue
        if not isinstance(stood, TagCompound):
            faults.append(f"{what}: {held}, and what the copy placed there is no "
                          f"compound: {text}")
            continue
        # The game kept what it read: every key the layout gives, but the
        # id its block names, there and equal, type and all.
        for key, value in sorted(data.items()):
            if key == "id":
                continue
            given = to_snbt(value)
            if key not in stood:
                faults.append(f"{what}: the layout's {data.get('id')} at {(x, y, z)} "
                              f"gives {key} {given}, and the copy placed none")
            elif to_snbt(stood[key]) != given:
                faults.append(f"{what}: the layout's {data.get('id')} at {(x, y, z)} "
                              f"gives {key} {given}, and the copy placed "
                              f"{to_snbt(stood[key])}")
    if layout.entities or "entities" in placed:
        faults += _placed_entity_faults(layout, copy, placed, what)
    return faults


def _entity_reading(occupant, cell) -> tuple:
    """What two entities are compared by: kind, side, canonical text and
    cell."""
    return (occupant.kind, occupant.on or "-", occupant.canonical(), tuple(cell))


def _placed_entity_faults(layout, copy, placed, what) -> list:
    """Gate 2's entity half over one copy: every entity ``layout`` holds
    standing, as ``Occupant.read`` reads it at the layout's DataVersion, in
    its cell -- the one the copy placed read the same way, its cell less the
    copy's origin (its structure's corner and the margin), since the game
    gives a placed entity world positions and a fresh ``UUID`` -- matched in
    sorted order, and no other entity in the box."""
    version = layout.data_version
    wanted = []
    for tag in layout.entities:
        read = Occupant.read(tag, version)
        wanted.append((_entity_reading(read.occupant, read.cell), read.occupant))
    stood = placed.get("entities", [])
    if not isinstance(stood, list):
        return [f"{what}: the _placed snapshot records {stood!r} as its entities, "
                f"and they are a list"]
    at = copy.get("at")
    if not (isinstance(at, list) and len(at) == 3):
        return [f"{what}: no at, the structure's corner its entities stand from"]
    origin = tuple(int(a) + MARGIN for a in at)
    faults, found = [], []
    for entry in stood:
        kind = entry.get("id") if isinstance(entry, dict) else None
        text = entry.get("nbt") if isinstance(entry, dict) else None
        if not isinstance(text, str):
            faults.append(f"{what}: the copy placed a {kind} the game would not save "
                          f"as it stands")
            continue
        try:
            read = Occupant.read(parse_snbt(text), version)
        except NBTError as error:
            faults.append(f"{what}: the copy placed a {kind} that does not read: {error}")
            continue
        cell = tuple(c - o for c, o in zip(read.cell, origin))
        found.append((_entity_reading(read.occupant, cell), read.occupant))
    wanted.sort(key=lambda pair: pair[0])
    found.sort(key=lambda pair: pair[0])
    left = []
    for reading, occupant in wanted:
        match = next((i for i, (other, _) in enumerate(found) if other == reading), None)
        if match is None:
            left.append((reading, occupant))
        else:
            found.pop(match)
    for reading, occupant in left:
        kind, cell = reading[0], reading[3]
        other = next((i for i, (seen, _) in enumerate(found) if seen[0] == kind), None)
        if other is None:
            faults.append(f"{what}: the layout's {kind} at {cell} stood as "
                          f"{occupant.describe()}, and the copy placed none")
            continue
        seen, placed_as = found.pop(other)
        faults.append(f"{what}: the layout's {kind} at {cell} stood as "
                      f"{occupant.describe()}, placed as {placed_as.describe()} at "
                      f"{seen[3]}")
    for seen, placed_as in found:
        faults.append(f"{what}: the copy placed {placed_as.describe()} at {seen[3]}, "
                      f"which the layout does not hold")
    return faults


#: The bench's races, whose verdicts gate 3 holds by their own predictors
#: (:func:`locational_faults`, :func:`clear_faults`, :func:`ticker_faults`)
#: rather than by the verdict each case expects.
_RACES = frozenset({"bench.locational", "bench.clear_order", "bench.ticker_race",
                    "bench.ticker_race_2"})


def expectation_faults(judgment) -> tuple:
    """Gate 3: ``(faults, findings)``. A fault: a ``bench`` case or a rig's
    (``parts``, ``motion``) whose verdict is not its ``expect``, but for the
    four races, which :func:`locational_faults`, :func:`clear_faults` and
    :func:`ticker_faults` hold to what they predict; in any family a
    case expected to
    fail in which any copy held, since one failing copy makes the verdict
    while the copies that held are sites where rig and twin agree; and a
    ``motion`` twin whose first failure, in any copy, is not the one it was
    built to show (:func:`twin_faults`). A
    finding: a catalog case expected to pass that came out otherwise,
    vendored as it came out."""
    case = judgment.case
    what = _what(case)
    faults, findings = [], []
    # The races' own verdicts are held by locational_faults and
    # clear_faults, to the split its copies' sites predict, and
    # ticker_faults, beside each copy's winner.
    if case.family in ("bench",) + RIG_FAMILIES and case.rule not in _RACES \
            and judgment.verdict != case.expect:
        faults.append(f"{what}: the game's verdict is {judgment.verdict}, and the "
                      f"case expects {case.expect}")
    if case.expect == "fail" and judgment.held:
        held = [g for g in judgment.groups if g.held]
        classes = frozenset().union(*(g.classes for g in held))
        seams = frozenset().union(*(g.seams for g in held))
        executions = sorted({e for g in held for e in g.executions})
        faults.append(
            f"{what}: the twin held in {judgment.held} of {judgment.copies} copies, at "
            f"classes {_ranges(sorted(classes))} and seams {_residues(sorted(seams))}, "
            f"executions {', '.join(f'{a}.{b}' for a, b in executions)}: the rig proves "
            f"nothing there")
    if case.family == MOTION and case.expect == "fail":
        faults += twin_faults(judgment)
    if case.family not in ("bench",) + RIG_FAMILIES and case.expect == "pass" \
            and judgment.verdict != "pass":
        line = judgment.failures[0] if judgment.failures else None
        findings.append(f"{what}: the game's verdict is {judgment.verdict}"
                        + (f"; first, {line['expect']}" if line else ""))
    return faults, findings


def locational_faults(judgment, observed) -> list:
    """Gate 3 for ``bench.locational``: every copy's trace the one
    :func:`predict_locational` names at its reference, and as many traces as
    the copies' sites predict winners -- two over the 256 classes, which
    split 128 each way, so the race must vary there; one, and a pass, where
    every site a run sampled predicts the same piston (a ``--quick`` run's
    diagonal does)."""
    size = _structure_size(judgment.case)
    return _split_faults(judgment, observed, predict_locational,
                         lambda trace: locational_winner(trace, size), "no head")


def clear_faults(judgment, observed) -> list:
    """Gate 3 for ``bench.clear_order``: :func:`locational_faults`' rule
    with :func:`predict_clear` and :func:`clear_winner` -- every copy's
    winner the one its reference predicts, and as many traces as the
    copies' sites predict winners: two over the 256 classes, which split
    128 each way, so the race must vary there."""
    return _split_faults(judgment, observed, predict_clear, clear_winner,
                         "no moving piston")


def _split_faults(judgment, observed, predict, winner_of, nothing) -> list:
    """A race's gate 3 (:func:`locational_faults`, :func:`clear_faults`):
    the verdict ``varies`` where the copies' sites predict two winners and
    ``pass`` where one, as many traces as winners predicted, and each copy
    whose winner, ``winner_of(trace)``, is not ``predict(reference)``, the
    first four named, ``nothing`` standing for no winner."""
    case = judgment.case
    faults = []
    predicted = {predict(o.reference) for o in observed}
    wanted = "varies" if len(predicted) == 2 else "pass"
    if judgment.verdict != wanted:
        faults.append(f"{_what(case)}: the game's verdict is {judgment.verdict}, and "
                      f"sites predicting {' and '.join(sorted(predicted))} make it "
                      f"{wanted}")
    if len(judgment.groups) != len(predicted):
        faults.append(f"{_what(case)}: {len(judgment.groups)} traces, where the race "
                      f"splits into exactly {len(predicted)}")
    wrong = []
    for o in observed:
        trace = judgment.traces.get(o.outcome.trace)
        winner = None if trace is None else winner_of(trace)
        predicted = predict(o.reference)
        if winner != predicted:
            wrong.append(f"{o.label} of {o.launch}.{o.repeat} ({winner or nothing}, "
                         f"predicted {predicted})")
    if wrong:
        faults.append(f"{_what(case)}: {len(wrong)} copies split against the "
                      f"prediction, the first {', '.join(wrong[:4])}")
    return faults


def _twin_cell(cell) -> str:
    return "no cell" if cell is None else _cell_text(cell)


def _twin_said(failure) -> str | None:
    """What a failure found, in the judge's words: its ``found``, or where
    it records none -- a wake's, whose words, ``the wake changed {n}
    cells``, are in what it asked -- its ``asked``."""
    return failure.found if failure.found is not None else failure.asked


def twin_faults(judgment) -> list:
    """Gate 3 for a ``motion`` twin: its first failure in every copy is the
    step, cell and finding ``rigs.MOTION_TWIN_FAILS`` names for it, ``(step,
    local cell, found)`` -- each in the judge's own words for that failure
    (:func:`_twin_said`): the step as it names it (its name, or ``the
    wake``), the cell None where the step names none, and what it found --
    for a wake, which records nothing found and names no cell, the
    sentence it puts in what it asked, how many cells the wake changed
    against how many were asked, so a wake twin is held to its count and
    not merely to failing at a wake. Each copy's first failure
    is the first of its trace's, judged again here, in step order. A twin
    that fails for another reason -- a lever that popped, a ``Still`` that
    timed out, a piston never powered -- shows nothing of what it was built
    to show, and one the table names nothing for is held to nothing, so
    each is a fault; a copy that held is gate 3's other fault, and is not
    asked here."""
    case = judgment.case
    what = _what(case)
    rigs = _module("rigs")
    table = getattr(rigs, "MOTION_TWIN_FAILS", None) or {}
    wanted = table.get(case.rule)
    if wanted is None:
        return [f"{what}: rigs.MOTION_TWIN_FAILS names no failure it is built to "
                f"show, so its failing shows nothing"]
    step, cell, found = wanted
    cell = None if cell is None else tuple(cell)
    faults = []
    for digest in sorted(judgment.traces):
        outcome = _outcome(case, judgment.traces[digest], digest, None)
        if not outcome.failures:
            continue
        first = outcome.failures[0]
        said = _twin_said(first)
        if (first.step, first.cell, said) != (step, cell, found):
            faults.append(f"{what}: built to fail at {step} on {_twin_cell(cell)}, and "
                          f"its first failure is {first.step} on "
                          f"{_twin_cell(first.cell)}: {said}")
    return list(dict.fromkeys(faults))


# --------------------------------------------------------------------------
# Gate 8: the motion model against the poses
# --------------------------------------------------------------------------

#: The piston bases, whose ``extended`` a travel flips.
_PISTON_BASES = ("minecraft:piston", "minecraft:sticky_piston")

#: What gate 8 needs of the motion model.
_MOTION_NAMES = ("resolve", "apply", "PushSet", "Blocked")

#: A pose one trace read and another did not (fault 8.7).
_NO_POSE = object()


class Pose(NamedTuple):
    """One pose of a trace (:func:`pose_states`): a ``Snapshot`` taken in
    the tick its ``Still`` ended."""

    #: The snapshot's name.
    name: str
    #: The tick the snapshot was taken.
    tick: int
    #: ``{cell: state text}``: every cell of the structure box, the
    #: layout's own cells, its margin included, each state canonical.
    cells: dict
    #: The tick its ``Still`` was satisfied: the first of its two still
    #: readings, so the snapshot is read one tick on.
    satisfied: int
    #: ``{cell: TagCompound}``: the block entities the snapshot holds.
    block_entities: dict


def _yzx(cell) -> tuple:
    return (cell[1], cell[2], cell[0])


def _box_states(snapshot, size) -> dict:
    return {_box_cell(i, size): _canonical_text(text)
            for i, text in enumerate(_decoded(snapshot))}


@lru_cache(maxsize=None)
def _loaded_text(text: str) -> str:
    """A state's text as the game loads it, every property spelled out."""
    return state_text(loads_as(text))


def pose_states(case, trace) -> list:
    """Every pose of ``case``'s compiled scenario (``Scenario.poses``) that
    ``trace`` reached, in step order, each a :class:`Pose`: its name, its
    snapshot's tick and cells, and the tick its ``Still`` was satisfied.
    The first pose whose ``Still`` was not satisfied ends the list: the
    case's own failure says so, and the copy took no snapshot after it.
    Raises ``ValueError`` where the trace holds no event for a pose's
    ``Still`` or no snapshot of its name: the trace not following the
    scenario."""
    size = _structure_size(case)
    events = trace["events"]
    poses = []
    for still, _, name in case.scenario.poses():
        label = _label(case.scenario.steps[still], still)
        payload = next((payload for _, op, payload in events
                        if op == "still" and payload.get("label") == label), None)
        if payload is None:
            raise ValueError(f"{case.local.name}: step {still}, still, left no event")
        satisfied = payload.get("satisfied")
        if satisfied is None:
            break
        snapshot = _named(trace["snapshots"], name, case.local.name)
        tiles = {tuple(int(c) for c in key.split(",")): parse_snbt(text)
                 for key, text in sorted(snapshot["block_entities"].items())}
        poses.append(Pose(name, snapshot["tick"], _box_states(snapshot, size),
                          satisfied, tiles))
    return poses


def observed_travels(before, after) -> tuple:
    """``(((x, y, z), word), ...)`` in ``(y, z, x)`` order: each cell that
    holds a piston base in both ``before`` and ``after`` (``{cell: state
    text}``) whose ``extended`` differs, ``"extend"`` where ``after`` says
    true and ``"retract"`` where it says false."""
    found = []
    for cell in sorted(set(before) & set(after), key=_yzx):
        was, now = _state(before[cell]), _state(after[cell])
        if was.name not in _PISTON_BASES or now.name not in _PISTON_BASES:
            continue
        a = was.canonical().properties.get("extended")
        b = now.canonical().properties.get("extended")
        if a != b:
            found.append((cell, "extend" if b == "true" else "retract"))
    return tuple(found)


def _placed_pose(case, size, layout) -> Pose:
    """The layout as placed, in its margin, as gate 2 holds every copy's
    ``_placed`` snapshot to it: the pose before the first."""
    return Pose("placed", 0, _placed_states(case, None, size), -1,
                dict(layout_block_entities(layout)))


def _pose_pairs(case, trace, start) -> tuple:
    """``(pairs, off)`` of one trace: ``pairs`` each ``(previous, pose,
    travels, moved)`` for every pose read one tick after its ``Still`` was
    satisfied, ``previous`` the last such pose before it (or ``start``, the
    layout as placed), ``travels`` :func:`observed_travels` between them
    and ``moved`` every cell whose block id differs, in ``(y, z, x)``
    order, but the cell of a ``Pulse`` of the scenario; and ``off`` every
    pose read at any other tick, which nothing is compared at (fault
    8.8)."""
    pulses = {tuple(step.at) for step in case.scenario.steps if isinstance(step, Pulse)}
    pairs, off = [], []
    previous = start
    for pose in pose_states(case, trace):
        if pose.tick != pose.satisfied + 1:
            off.append(pose)
            continue
        moved = [cell for cell in sorted(set(previous.cells) | set(pose.cells), key=_yzx)
                 if cell not in pulses
                 and _state(previous.cells.get(cell, _AIR)).name
                 != _state(pose.cells.get(cell, _AIR)).name]
        pairs.append((previous, pose, observed_travels(previous.cells, pose.cells),
                      moved))
        previous = pose
    return pairs, off


def _local_travels(case, travels) -> tuple:
    """``travels`` in the scenario's local cells, in their ``(y, z, x)``
    order."""
    return tuple(sorted(((local_cell(case, cell), word) for cell, word in travels),
                        key=lambda entry: _yzx(entry[0])))


def _travels_text(travels) -> str:
    """Local travels said: ``extend at (0, 0, 0), retract at (1, 0, 0)``, or
    ``none``."""
    return ", ".join(f"{word} at {_cell_text(cell)}" for cell, word in travels) or "none"


def _trace_travels(case, trace) -> tuple:
    """``((pose, local travels), ...)`` of one trace: what a record's
    ``travels`` holds."""
    start = _placed_pose(case, _structure_size(case), case.layout)
    pairs, _ = _pose_pairs(case, trace, start)
    return tuple((pose.name, _local_travels(case, travels))
                 for _, pose, travels, _ in pairs)


def record_travels(judgment):
    """What a record of ``judgment`` holds as ``travels``: the poses of the
    first, in digest order, of the traces the record vendors -- its one
    trace, or its groups' -- each with the travels the game showed since
    the pose before, in the scenario's local cells. None where the case's
    scenario has no pose, or the record vendors no trace (a pass whose
    copies may differ by chance), since travels are what a vendored trace's
    poses show (``scenario.read_cases``)."""
    case = judgment.case
    if not case.scenario.poses():
        return None
    if judgment.verdict == "pass":
        vendored = [judgment.trace] if judgment.trace is not None else []
    else:
        vendored = [group.trace for group in recorded_groups(judgment)[0]]
    vendored = sorted(digest for digest in vendored if digest in judgment.traces)
    if not vendored:
        return None
    return _trace_travels(case, judgment.traces[vendored[0]])


def _answer_text(motion, case, found) -> str:
    """What the motion model answered for a travel, said."""
    if isinstance(found, motion.PushSet):
        moved = len(getattr(found, "to_push", ()))
        return f"a travel moving {moved} {'block' if moved == 1 else 'blocks'}"
    if isinstance(found, motion.Blocked):
        at = getattr(found, "at", None)
        where = f" at {_cell_text(local_cell(case, at))}" if at is not None else ""
        return f"blocked ({found.reason}){where}"
    reasons = "; ".join(getattr(found, "reasons", ()) or ()) or repr(found)
    return f"no answer: {reasons}"


def _replay(motion, view, travels) -> tuple:
    """``("blocked", cell, word, found)`` for the first of ``travels`` the
    model does not resolve to a ``PushSet``, else ``("done", view,
    changed)``: ``view`` with every travel's cells laid over it in turn and
    ``changed`` every cell any of them wrote."""
    changed = set()
    for cell, word in travels:
        found = motion.resolve(view, cell, extending=word == "extend")
        if not isinstance(found, motion.PushSet):
            return ("blocked", cell, word, found)
        cells = motion.apply(view, found)
        changed.update(tuple(c) for c in cells)
        view = view.with_cells(cells)
    return ("done", view, changed)


def _model_text(view, cell) -> str:
    state = view.state(cell)
    return "nothing it can read" if state is None else state_text(state)


def _game_text(pose, cell) -> str:
    text = pose.cells.get(cell)
    return "nothing: the cell lies outside the box" if text is None else _loaded_text(text)


def _pair_faults(motion, case, what, previous, pose, travels, moved) -> list:
    """Faults 8.1 to 8.4 of one pair of poses."""
    name = pose.name
    if not travels:
        if not moved:
            return []
        cell = moved[0]
        return [f"{what}, pose {name}: {len(moved)} cells changed block with no piston "
                f"seen to travel, the first {_cell_text(local_cell(case, cell))} from "
                f"{previous.cells.get(cell, _AIR)} to {pose.cells.get(cell, _AIR)}: a "
                f"piston that goes out and back between two poses shows none -- put a "
                f"Still and a Snapshot after each travel"]
    said = _travels_text(_local_travels(case, travels))
    view = PlanView.of(previous.cells, block_entities=previous.block_entities)
    forward = _replay(motion, view, travels)
    if forward[0] == "blocked":
        _, cell, word, found = forward
        where = _cell_text(local_cell(case, cell))
        if isinstance(found, motion.Blocked):
            return [f"{what}, pose {name}: the game moved the piston at {where} ({word}), "
                    f"and the motion model calls it blocked: {found.reason}"]
        reasons = "; ".join(getattr(found, "reasons", ()) or ()) or repr(found)
        return [f"{what}, pose {name}: the game moved the piston at {where} ({word}), "
                f"and the motion model cannot judge it: {reasons}"]
    _, model, changed = forward
    pulses = {tuple(step.at) for step in case.scenario.steps if isinstance(step, Pulse)}
    compared = sorted((set(moved) | {cell for cell, _ in travels} | changed) - pulses,
                      key=_yzx)
    differ = [cell for cell in compared
              if _model_text(model, cell) != _game_text(pose, cell)]
    faults = []
    if differ:
        cell = differ[0]
        faults.append(f"{what}, pose {name}: at {_cell_text(local_cell(case, cell))} the "
                      f"game left {_game_text(pose, cell)} and the motion model "
                      f"{_model_text(model, cell)}, after {said}"
                      + (f"; {len(differ)} cells differ in all" if len(differ) > 1 else ""))
    if len(travels) > 1:
        backward = _replay(motion, view, tuple(reversed(travels)))
        same = backward[0] == "done" and all(
            _model_text(model, cell) == _model_text(backward[1], cell)
            for cell in sorted(changed | backward[2], key=_yzx))
        if not same:
            faults.append(f"{what}, pose {name}: the order of {said} decides what moves, "
                          f"and no order is the rule's until a rule declares its strokes: "
                          f"pose after each")
    return faults


def _flight_of(flights, name):
    """The flight of ``flights`` a pose named ``name`` shows -- one named
    ``<flight>`` or ``<flight>_<digits>`` -- or None: a pose of that name
    is a flight pose."""
    for flight in flights:
        if name == flight.name:
            return flight
    for flight in flights:
        if re.fullmatch(re.escape(flight.name) + r"_\d+", name):
            return flight
    return None


#: A declared flight's travel words as the motion model's ``(extending,
#: dropping)``.
_FLIGHT_TRAVELS = {"extend": (True, False), "drop": (False, True),
                   "retract": (False, False)}


#: A cell as the motion model's words write one, ``(x, y, z)``.
_WORDS_CELL = re.compile(r"\((-?\d+), (-?\d+), (-?\d+)\)")


def _local_words(case, words) -> str:
    """The motion model's ``words`` with every cell in them -- each a cell
    of the view it was asked over, the case's turned layout, written
    ``(x, y, z)`` -- named in the cells the scenario was written in
    (:func:`local_cell`), as every other gate-8 fault names a cell."""
    return _WORDS_CELL.sub(
        lambda found: _cell_text(local_cell(case, tuple(int(v) for v in found.groups()))),
        words)


def _flown_ending(case, flown) -> str:
    """How a ``motion.Flown`` ended, said: stopped, torn or neither, the
    model's words with their cells in the scenario's own
    (:func:`_local_words`)."""
    if flown.torn:
        return f"then tears, {_local_words(case, flown.torn)}"
    if flown.stop is not None:
        return f"then stops: {_local_words(case, str(flown.stop))}"
    return "and nothing stops it"


def _flight_faults(motion, case, what, previous, pose, moved, flight) -> list:
    """Fault 8.11 of one pair of poses whose later pose is a flight pose:
    ``motion.flight`` over a ``PlanView`` of ``previous``, the declared
    cycle and step, ``limit`` its cycles and one more. Compared, state for
    state, are what 8.3 compares -- the cells whose block id differs
    between the two poses (``moved``) and every cell the model's flight
    wrote, less the scenario's ``Pulse`` cells -- and never the whole box,
    where a lever just used and a lamp it lit differ by play; the first
    that differs, in ``(y, z, x)`` order, is named with the game's state
    and the model's. For a case expected to pass, the model not flying
    exactly the declared cycles whole to a stop is 8.11 too; a twin's torn
    flight is compared over the same cells and no more."""
    name = pose.name
    fly = getattr(motion, "flight", None)
    if fly is None:
        return [f"{what}, pose {name}: heaton_voxel.craft.motion has no flight yet, so "
                f"flight {flight.name!r} is not replayed"]
    view = PlanView.of(previous.cells, block_entities=previous.block_entities)
    cycle = tuple((tuple(cell), *_FLIGHT_TRAVELS[word]) for cell, word in flight.cycle)
    try:
        flown = fly(view, cycle, tuple(flight.step), limit=flight.cycles + 1)
    except NBTError as error:
        return [f"{what}, pose {name}: the motion model refuses flight {flight.name!r}: "
                f"{error}"]
    written = set()
    for done in flown.replayed:
        written.update(tuple(cell) for cell in done.cells)
    pulses = {tuple(step.at) for step in case.scenario.steps if isinstance(step, Pulse)}
    compared = sorted((set(moved) | written) - pulses, key=_yzx)
    model = flown.view
    differ = [cell for cell in compared
              if _model_text(model, cell) != _game_text(pose, cell)]
    faults = []
    if differ:
        cell = differ[0]
        faults.append(f"{what}, pose {name}: at {_cell_text(local_cell(case, cell))} the "
                      f"game left {_game_text(pose, cell)} and the motion model "
                      f"{_model_text(model, cell)}, after flight {flight.name!r}"
                      + (f"; {len(differ)} cells differ in all" if len(differ) > 1 else ""))
    if case.expect == "pass" and (flown.torn or flown.stop is None
                                  or flown.cycles != flight.cycles):
        cycles = f"{flight.cycles} {'cycle' if flight.cycles == 1 else 'cycles'}"
        whole = f"{flown.cycles} whole {'cycle' if flown.cycles == 1 else 'cycles'}"
        faults.append(f"{what}, pose {name}: flight {flight.name!r} is declared to fly "
                      f"{cycles} to its stop, and the motion model flies {whole}, "
                      f"{_flown_ending(case, flown)}")
    return faults


def _footprint_faults(case, what, trace, size) -> list:
    """Faults 8.5 and 8.6: in every named snapshot of ``trace``, the first
    block that is no air outside the case's footprint -- its blocks' box
    grown by one cell, as ``scenario.hash_class`` takes it -- and the first
    in the structure's margin layer, each in ``(y, z, x)`` order."""
    low = tuple(r - 1 for r in case.reference)
    high = tuple(r + n for r, n in zip(case.reference, case.size))
    inner = case.layout.size
    names = [step.name for step in case.scenario.steps if isinstance(step, Snapshot)]
    faults = []
    for name in names:
        snapshot = trace["snapshots"].get(name)
        if snapshot is None:
            continue
        cells = _box_states(snapshot, size)
        outside = margin = None
        for cell in sorted(cells, key=_yzx):
            if _state(cells[cell]).name in AIR_BLOCKS:
                continue
            if outside is None and not all(a <= c <= b for a, c, b in zip(low, cell, high)):
                outside = cell
            if margin is None and not all(0 <= c < n for c, n in zip(cell, inner)):
                margin = cell
        if outside is not None:
            faults.append(f"{what}, snapshot {name}: {cells[outside]} stands at "
                          f"{_cell_text(local_cell(case, outside))}, outside the footprint "
                          f"the hash classes were taken with")
        if margin is not None:
            faults.append(f"{what}, snapshot {name}: {cells[margin]} stands at "
                          f"{_cell_text(local_cell(case, margin))}, in the one cell kept "
                          f"inert round the layout: give the layout that cell as volume")
    return faults


def _declared_faults(case, what, travels, rigs) -> list:
    """Fault 8.9: what was declared against what the game showed, over one
    trace's travels (``((pose, local travels), ...)``), asked of every
    distinct trace. A ``motion``
    rig's poses, each exactly as ``rigs.MOTION_TRAVELS`` lists it, every
    pose among them; a catalog case expected to pass, each stroke its
    circuit declares shown going out at some pose and, where it returns,
    coming back at a later one, and each flight it declares shown at a
    flight pose of its own (:func:`_flight_of`)."""
    seen = dict(travels)
    faults = []
    if case.family == MOTION:
        table = getattr(rigs, "MOTION_TRAVELS", None) or {}
        declared = table.get(case.rule)
        if declared is None:
            return [f"{what}: rigs.MOTION_TRAVELS lists no poses for it, so nothing "
                    f"says what the game should show"]
        named = []
        for pose, cells in declared:
            named.append(pose)
            wanted = tuple(sorted(((tuple(cell), word) for cell, word in cells),
                                  key=lambda entry: _yzx(entry[0])))
            got = seen.get(pose)
            if got != wanted:
                shown = "no pose read" if got is None else _travels_text(got)
                faults.append(f"{what}, pose {pose}: the rig says {_travels_text(wanted)} "
                              f"and the game showed {shown}")
        for pose, got in travels:
            if pose not in named:
                faults.append(f"{what}, pose {pose}: the rig says no such pose and the "
                              f"game showed {_travels_text(got)}")
        return faults
    if case.family in ("bench",) + RIG_FAMILIES or case.expect != "pass":
        return faults
    for stroke in _STROKES.get(case.id, ()):
        cell = tuple(stroke.piston)
        out = next((i for i, (_, got) in enumerate(travels)
                    if (cell, "extend") in got), None)
        word = None
        if out is None:
            word = "extend"
        elif getattr(stroke, "returns", True) and not any(
                (cell, "retract") in got for _, got in travels[out + 1:]):
            word = "retract"
        if word is not None:
            faults.append(f"{what}: stroke {stroke.name!r} is declared and no pose shows "
                          f"the piston at {_cell_text(cell)} {word}")
    flights = _FLIGHTS.get(case.id, ())
    for flight in flights:
        if not any(_flight_of(flights, pose) is flight for pose, _ in travels):
            faults.append(f"{what}: flight {flight.name!r} is declared and no pose shows "
                          f"it: read a pose named {flight.name!r}, or {flight.name!r} "
                          f"and _ and a number, after the Still that ends it")
    return faults


def _held_faults(motion, case, what, start, rigs) -> list:
    """Fault 8.10: for a rig ``rigs.MOTION_HELD`` names, ``motion.resolve``
    over the layout as placed, extending, is a ``Blocked`` with the reason
    and cell the table gives; for that rig's partner (the twin of a rig,
    the rig of a twin), asked the same way, a ``PushSet``. The layout as
    placed is asked, never a later pose, where the partner's piston is out
    already."""
    table = getattr(rigs, "MOTION_HELD", None) or {}
    partner = case.rule[:-len("_twin")] if case.rule.endswith("_twin") \
        else case.rule + "_twin"
    if case.rule not in table and partner not in table:
        return []
    bases = [cell for cell in sorted(start.cells, key=_yzx)
             if _state(start.cells[cell]).name in _PISTON_BASES]
    if len(bases) != 1:
        return [f"{what}: rigs.MOTION_HELD speaks of one piston, and the layout holds "
                f"{len(bases)}"]
    base = bases[0]
    view = PlanView.of(start.cells, block_entities=start.block_entities)
    found = motion.resolve(view, base, extending=True)
    where = _cell_text(local_cell(case, base))
    if case.rule in table:
        reason, cell = table[case.rule]
        if not (isinstance(found, motion.Blocked) and found.reason == reason
                and found.at is not None
                and local_cell(case, tuple(found.at)) == tuple(cell)):
            return [f"{what}: the game held the piston at {where} back and the motion "
                    f"model gives {_answer_text(motion, case, found)}, where the rig says "
                    f"blocked ({reason}) at {_cell_text(tuple(cell))}"]
        return []
    if not isinstance(found, motion.PushSet):
        return [f"{what}: the game let the piston at {where} go and the motion model "
                f"gives {_answer_text(motion, case, found)}"]
    return []


def _unposed_faults(case) -> list:
    """Fault 8.9 for a case whose scenario reads no pose, which is no
    fault where nothing was declared: what was declared is still asked,
    over no travels, so a catalog case expected to pass whose circuit
    declares a stroke is told that no pose shows its piston go out, and a
    ``motion`` rig that no pose shows any of ``rigs.MOTION_TRAVELS``'s,
    each in the words of a case whose poses show it nothing. A declaration
    nothing was compared with is never passed in silence; the motion model
    is not imported, since nothing is replayed."""
    rigs = _module("rigs") if case.family == MOTION else None
    return _declared_faults(case, _what(case), (), rigs)


def motion_faults(judgment, account=None) -> tuple:
    """Gate 8: ``(faults, travels)``, the motion model held to the poses of
    every distinct trace of a judged case whose compiled scenario has one,
    and ``travels`` its first trace's (``((pose, (((x, y, z), word), ...)),
    ...)``, local cells), or ``(faults, None)`` for a case with no pose.

    The poses (:func:`pose_states`) follow the layout as placed, the state
    gate 2 holds every copy's ``_placed`` snapshot to. Between each two the
    travels are the piston bases whose ``extended`` flipped
    (:func:`observed_travels`), and ``motion.resolve`` and ``motion.apply``
    replay them over a ``PlanView`` of the earlier pose, in that order and,
    with two or more, in the reverse. Faults, each naming the case and its
    cells in the scenario's local ones:

    * 8.1 cells changed block where no piston was seen to travel;
    * 8.2 a travel the game made that the model calls blocked, or cannot
      judge (an ``Unknown``);
    * 8.3 a cell the travels moved, a travel's own cell or a cell the model
      wrote, whose whole state the game and the model leave otherwise;
    * 8.4 two orders of one pair's travels that end otherwise;
    * 8.5 and 8.6 a block outside the footprint the hash classes were taken
      with, or in the margin, in any named snapshot;
    * 8.7 two traces showing different travels at a pose, or a pose one
      read and the other did not, whichever sorts first;
    * 8.8 a pose whose snapshot was not taken one tick after its ``Still``
      was satisfied, at which nothing is compared;
    * 8.9 what was declared against what was seen (``rigs.MOTION_TRAVELS``
      for a ``motion`` rig, a catalog case's declared strokes), asked of a
      case with no pose too, over no travels (:func:`_unposed_faults`);
    * 8.10 the travels the game refused (``rigs.MOTION_HELD``), and their
      partners', asked of the layout as placed;
    * 8.11 at a flight pose -- a pose named ``<flight>`` or
      ``<flight>_<digits>`` of a flight the case's circuit declares, where
      8.1 to 8.4 are not asked -- the declared flight replayed by
      ``motion.flight`` over the pose before, a cell it moved or the model
      wrote left otherwise by the game and the model, and for a case
      expected to pass the model not flying the declared cycles whole to a
      stop (:func:`_flight_faults`).

    Where the motion model lacks a name the gate asks it for, that is the
    fault, never silence. ``account``, a dict, is added to: ``cases``
    (each with a pose), and of each first trace ``poses`` read, ``pairs``
    replayed, ``travels`` compared and ``none``, poses showing no travel
    and no flight, and ``flights``, flight poses replayed, only where there
    is one.
    It imports ``heaton_voxel.craft.motion`` here, by name, at the call."""
    case = judgment.case
    if not case.scenario.poses():
        return _unposed_faults(case), None
    what = _what(case)
    motion = importlib.import_module("heaton_voxel.craft.motion")
    missing = [name for name in _MOTION_NAMES if not hasattr(motion, name)]
    if missing:
        return ([f"{what}: heaton_voxel.craft.motion has no {', '.join(missing)} yet, "
                 f"so gate 8 replays none of its poses"], None)
    rigs = _module("rigs")
    size = _structure_size(case)
    layout = case.layout
    start = _placed_pose(case, size, layout)
    flights = _FLIGHTS.get(case.id, ())
    faults = []
    first = None
    by_trace = []
    for digest in sorted(judgment.traces):
        trace = judgment.traces[digest]
        try:
            pairs, off = _pose_pairs(case, trace, start)
        except (ValueError, KeyError, TypeError) as error:
            faults.append(f"{what}: its poses do not read: {error}")
            continue
        for pose in off:
            faults.append(f"{what}, pose {pose.name}: its Still was satisfied at tick "
                          f"{pose.satisfied} and its snapshot taken at {pose.tick}: a "
                          f"pose is read one tick on, so nothing here was compared")
        flown = []
        for previous, pose, travels, moved in pairs:
            flight = _flight_of(flights, pose.name)
            flown.append(flight is not None)
            if flight is not None:
                faults += _flight_faults(motion, case, what, previous, pose, moved, flight)
            else:
                faults += _pair_faults(motion, case, what, previous, pose, travels, moved)
        faults += _footprint_faults(case, what, trace, size)
        travels = tuple((pose.name, _local_travels(case, found))
                        for _, pose, found, _ in pairs)
        by_trace.append(travels)
        if first is None:
            first = travels
            if account is not None:
                account["cases"] = account.get("cases", 0) + 1
                account["poses"] = account.get("poses", 0) + len(pairs) + len(off)
                account["pairs"] = account.get("pairs", 0) + sum(
                    1 for (_, _, found, _), at_flight in zip(pairs, flown)
                    if found and not at_flight)
                account["travels"] = account.get("travels", 0) + sum(
                    len(found) for (_, found), at_flight in zip(travels, flown)
                    if not at_flight)
                account["none"] = account.get("none", 0) + sum(
                    1 for (_, found), at_flight in zip(travels, flown)
                    if not found and not at_flight)
                if any(flown):
                    account["flights"] = account.get("flights", 0) + sum(flown)
    if first is not None:
        # Every trace is held, never the first alone: a pose one copy read
        # and another did not is a difference as much as two travels are,
        # and what was declared is asked of each, so no copy's poses go
        # compared with nothing whatever order the digests sort in.
        known = dict(first)
        order = [pose for pose, _ in first]
        for travels in by_trace[1:]:
            found = dict(travels)
            for pose, _ in travels:
                if pose not in order:
                    order.append(pose)
            for pose in order:
                if known.get(pose, _NO_POSE) != found.get(pose, _NO_POSE):
                    faults.append(f"{what}: its copies showed different travels at "
                                  f"pose {pose}")
        for travels in dict.fromkeys(by_trace):
            faults += _declared_faults(case, what, travels, rigs)
    faults += _held_faults(motion, case, what, start, rigs)
    return list(dict.fromkeys(faults)), first


def account_line(account) -> str:
    """The line a run that judged a case with a pose ends with: what gate 8
    compared, so a run that ends without it has not run the gate. The
    flights it replayed are counted only where it judged one, so a run
    with none prints the line it always has."""
    flights = account.get("flights", 0)
    flown = f"{flights} flights, " if flights else ""
    return (f"gate 8: {account.get('travels', 0)} travels of {account.get('cases', 0)} "
            f"cases replayed, {flown}{account.get('none', 0)} still poses with none")


# -- calibration -----------------------------------------------------------

#: The chunk the clusters without a player are counted from, and the one a
#: player stands in: far from every sweep, which runs east of x 0.
CALIBRATION_ALONE = (-40000, -40000)
CALIBRATION_PLAYER = (-80000, -80000)
ALONE_DISTANCES = (16, 256, 4096)
PLAYER_DISTANCES = (0, 1, 2, 4, 8, 16, 64, 256)


def calibration_cases() -> tuple:
    """The two calibration launches' cases: clusters of 2x2 fresh chunks
    16, 256 and 4,096 chunks along x from a base with no player in the
    level; and single chunks 0 to 256 chunks along x from one player."""
    cx, cz = CALIBRATION_ALONE
    alone = CalibrationCase(
        id="calibrate_alone", players=[], environment=CALIBRATE,
        clusters=[{"label": f"d{d}", "chunks": [[cx + d + i, cz + j] for i in (0, 1)
                                                for j in (0, 1)]}
                  for d in ALONE_DISTANCES])
    px, pz = CALIBRATION_PLAYER
    near = CalibrationCase(
        id="calibrate_player", environment=CALIBRATE,
        players=[[px * 16 + 8, FLOOR, pz * 16 + 8]],
        clusters=[{"label": f"d{d}", "chunks": [[px + d, pz]]} for d in PLAYER_DISTANCES])
    return alone, near


def calibration_table(alone, near) -> dict:
    """The readiness table from the two calibration results: per distance,
    whether its cluster came ready."""
    def ready(result, distances):
        found = {cluster.get("label"): cluster.get("ready_tick") is not None
                 for cluster in result.get("clusters") or []}
        return {str(d): found.get(f"d{d}", False) for d in distances}
    return {"without_player": ready(alone, ALONE_DISTANCES),
            "with_player": ready(near, PLAYER_DISTANCES)}


def supported_reach(table):
    """The ``PLAYER_REACH`` a readiness table supports: ``"none"`` when every
    cluster came ready with no player, ``"anywhere"`` when every one did with
    one, else the largest distance up to which all did; None when not even
    the player's own chunk did."""
    if all(table["without_player"].values()):
        return "none"
    near = table["with_player"]
    if all(near.values()):
        return "anywhere"
    reach = None
    for distance in sorted(int(d) for d in near):
        if not near[str(distance)]:
            break
        reach = distance
    return reach


def supports(measured, reach) -> bool:
    """Whether a measured reach supports the planner's: no player needed
    supports every plan, one player anywhere every plan that stands one,
    and a measured distance any constant no farther."""
    if reach is None or measured is None:
        return False
    if measured == "none":
        return True
    if measured == "anywhere":
        return reach != "none"
    return isinstance(reach, int) and not isinstance(reach, bool) and reach <= measured


def calibration_faults(table, reach) -> list:
    """Gate 4."""
    measured = supported_reach(table)
    if supports(measured, reach):
        return []
    return [f"the calibration supports PLAYER_REACH {measured!r}, and the planner's "
            f"constant is {reach!r}: set it from python tools/probe_machines.py "
            f"--version {proven.GAME_VERSION} --calibrate"]


# -- the committed fixtures ------------------------------------------------


def fixture_path(family: str) -> str:
    return os.path.join(FIXTURES, f"{family}.json")


def read_fixture(family: str):
    """The committed fixture of ``family``, parsed, or None."""
    path = fixture_path(family)
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def committed_families() -> list:
    """Every family with a committed fixture, sorted."""
    if not os.path.isdir(FIXTURES):
        return []
    return sorted(name[:-5] for name in os.listdir(FIXTURES)
                  if name.endswith(".json") and os.path.isfile(os.path.join(FIXTURES, name)))


_HEADER_KEYS = ("game", "data_version", "features", "disabled", "bench", "protocol")


def same_case_faults(records, committed, game, replace=(), *, cases=None) -> list:
    """Gate 5: where ``committed`` (a fixture, parsed) was written by the
    game being run, a case of ``records`` with the same pin, frame, local
    scenario and placed layout whose verdict moved, or whose trace moved
    where that is no chance -- unless ``replace`` names it ``(rule, facing,
    mirrored, scenario_name)``.

    ``cases``, where given, is the :class:`Case` each record ran, in the
    records' order. The verdict is held always; the trace unless
    :func:`trace_by_chance` is true of the case that ran -- a daylight
    detector's or a growth's, which records a trace
    where its copies happened to agree and None where they did not
    (:func:`verdict_of`), so its trace moving is chance by this tool's own
    account: the NightLights twins' ``midnight`` records were committed 4
    with a trace and 12 without, as the detector's beat fell. Every other
    trace is held, those of the cases :func:`deterministic_required`
    judges on their assertions for an entity, a drop or a dispenser among
    them: of the 316 committed records whose case it so judges
    (2026-12-01), 280 recorded one trace -- all of ``locks`` and of
    ``parts``' frame and plate rigs, and ``lights``' and ``clocks``'
    detector cases that came out so -- and the locks' and the rigs' have
    never moved, so a move there is news, which ``--replace`` vendors where
    it is meant. Without ``cases`` every trace is held."""
    if not committed or committed.get("game") != game:
        return []
    if cases is not None:
        cases = list(cases)
        if len(cases) != len(records):
            raise ValueError(f"gate 5 was given {len(cases)} cases for "
                             f"{len(records)} records")
    else:
        cases = [None] * len(records)
    old = {(c["pin"], c["facing"], c["mirrored"], c["scenario"], c["placed"]): c
           for c in committed.get("cases", [])}
    faults = []
    for record, case in zip(records, cases):
        key = (record["pin"], record["facing"], record["mirrored"], record["scenario"],
               record["placed"])
        before = old.get(key)
        if before is None:
            continue
        name = (record["rule"], record["facing"], record["mirrored"], record["scenario_name"])
        if name in replace:
            continue
        held = case is None or not trace_by_chance(case)
        if before["verdict"] != record["verdict"] or (held and before["trace"] != record["trace"]):
            hand = ":mirrored" if record["mirrored"] else ""
            frame = record["facing"] + (", mirrored" if record["mirrored"] else "")
            faults.append(
                f"{record['rule']} ({frame}), "
                f"scenario {record['scenario_name']}: the committed verdict of {game} is "
                f"{before['verdict']} with trace {str(before['trace'])[:12]}, and this run's "
                f"{record['verdict']} with {str(record['trace'])[:12]}; pass --replace "
                f"{record['rule']}:{record['facing']}{hand}:{record['scenario_name']} "
                f"to vendor the change")
    return faults


def driver_faults(headers) -> list:
    """Gate 6: every fixture to be composed, ``{family: header}``, names one
    game, DataVersion, feature set, Bench.java digest and protocol."""
    faults = []
    families = sorted(headers)
    for key in _HEADER_KEYS:
        values = {family: headers[family].get(key) for family in families}
        if len({json.dumps(v, sort_keys=True) for v in values.values()}) > 1:
            faults.append(f"the fixtures disagree on {key}: " + "; ".join(
                f"{family} {values[family]!r}" for family in families)
                + ": rerun every family, --all")
    return faults


def prelaunch_faults(untouched, game, bench) -> list:
    """Before any launch: every committed fixture the run will compose and
    not rerun must already name the game, the Bench.java digest and the
    protocol about to run, or gate 6 would refuse it after the launches."""
    faults = []
    for family, data in sorted(untouched.items()):
        for key, wanted in (("game", game), ("bench", bench), ("protocol", PROTOCOL)):
            if data.get(key) != wanted:
                faults.append(f"fixtures/machines/{family}.json names {key} "
                              f"{data.get(key)!r}, and this run {wanted!r}: rerun "
                              f"every family, --all")
    return faults


# --------------------------------------------------------------------------
# Composition
# --------------------------------------------------------------------------


def _classes_json(classes):
    return "all" if frozenset(classes) == _ALL_CLASSES else sorted(classes)


def case_record(judgment) -> dict:
    """A judgment as its family fixture records it (``scenario.CaseRecord``
    reads it back): and, only where there is something to say, so a record
    of phase 1's kind is written as it always was, ``rendered`` -- what the
    game was handed of the layout's block entities and entities,
    ``scenario.rendering_digest`` -- where the layout holds either, and
    ``seam_refs`` -- the reference cell of each seamed residue's copy, in
    residue order -- where the layout is positional; ``travels`` -- each
    pose of the first trace the record vendors, with the travels the game
    showed since the pose before, in local cells (:func:`record_travels`)
    -- where the case's scenario has a pose; ``class`` and
    ``placed_class`` -- the circuit's ``class_digest()`` and the placed
    layout's ``placed_class_digest()`` -- where its circuit marks any
    casing cell; and ``tiling``, ``placed_tiling``, ``tiles`` and ``items``
    -- the circuit's ``tiling_digest()``, the placed one, its count of
    units and each unit's filling of the tiles' item class, a list of
    sorted item ids a unit or none where the tiles name no class -- where
    its circuit declares tiles; and ``groups_met`` -- how many groups its
    copies split into -- where it keeps fewer (:func:`recorded_groups`): a
    failing case whose trace is chance, past :data:`CHANCE_GROUPS`."""
    case = judgment.case
    groups = None
    kept, met = recorded_groups(judgment)
    if judgment.verdict != "pass":
        groups = [{"trace": g.trace, "copies": g.copies, "classes": _classes_json(g.classes),
                   "seams": sorted(g.seams), "executions": [list(e) for e in g.executions]}
                  for g in kept]
    record = _base_record(judgment, case, groups)
    if met is not None:
        record["groups_met"] = met
    rendered = rendering_digest(case.layout)
    if rendered is not None:
        record["rendered"] = rendered
    if case.positional:
        record["seam_refs"] = [list(reference) for reference in judgment.seam_refs]
    travels = record_travels(judgment)
    if travels is not None:
        record["travels"] = [[pose, [[*cell, word] for cell, word in seen]]
                             for pose, seen in travels]
    casing = _CASING.get(case.id)
    if casing is not None:
        record["class"], record["placed_class"] = casing
    tiling = _TILING.get(case.id)
    if tiling is not None:
        digest, placed_tiling, count, fillings = tiling
        record.update(tiling=digest, placed_tiling=placed_tiling, tiles=count,
                      items=[sorted(filling) for filling in fillings])
    return record


def _base_record(judgment, case, groups) -> dict:
    """The fields every record holds, in format 1."""
    return {
        "rule": case.rule, "facing": case.facing, "mirrored": case.mirrored,
        "scenario_name": case.local.name, "pin": case.pin, "placed": case.placed,
        "scenario": case.local.digest(), "compiled": case.scenario.digest(),
        "size": list(case.size), "expect": case.expect, "verdict": judgment.verdict,
        "deterministic": judgment.deterministic, "positional": case.positional,
        "classes": _classes_json(judgment.classes), "seams": sorted(judgment.seams),
        "runs": {"launches": judgment.launches, "repeats": judgment.repeats,
                 "copies": judgment.copies},
        "held": judgment.held, "trace": judgment.trace,
        "wake_changes": judgment.wake_changes, "measures": judgment.measures,
        "played": judgment.played, "build_changes": judgment.build_changes,
        "groups": groups,
        "failures": list(judgment.failures) if judgment.verdict == "fail" else None,
        "spread": judgment.spread}


def _case_order(record):
    return (record["rule"], record["mirrored"], FACINGS.index(record["facing"]),
            record["scenario_name"], record["pin"])


def _traces_of(record) -> list:
    found = [record["trace"]] if record.get("trace") else []
    found += [group["trace"] for group in record.get("groups") or []]
    return found


def compose_family(family, header, judgments, kept=()) -> str:
    """The text of ``fixtures/machines/<family>.json``: its header -- the
    game, DataVersion, feature flags, ``Bench.java`` digest and protocol,
    and for ``bench`` the calibration and hash samples -- the cases, each
    judgment's and each kept committed case as it stood (``kept`` holds
    ``(record, traces)`` pairs), sorted by rule, hand, facing and scenario,
    and every trace they name, once. ``json.dumps(..., indent=1,
    sort_keys=True)`` and a newline."""
    records = []
    traces = {}
    for judgment in judgments:
        records.append(case_record(judgment))
        traces.update(judgment.traces)
    for record, kept_traces in kept:
        records.append(record)
        traces.update(kept_traces)
    records.sort(key=_case_order)
    named = sorted({digest for record in records for digest in _traces_of(record)})
    missing = [digest for digest in named if digest not in traces]
    if missing:
        raise NBTError(f"{family}: a case names the trace {missing[0][:12]}..., which "
                       f"no run kept")
    data = {"format": 1, "family": family, **header, "cases": records,
            "traces": {digest: traces[digest] for digest in named}}
    return json.dumps(data, indent=1, sort_keys=True) + "\n"


def played_union(families) -> dict:
    """``{block: frozenset(properties)}``: every property a passing case of
    any fixture changed after its wake, ``NEVER_PLAY`` left out."""
    table: dict = {}
    for data in families.values():
        for case in data.get("cases", []):
            if case.get("verdict") != "pass":
                continue
            for block, props in (case.get("played") or {}).items():
                table.setdefault(block, set()).update(
                    p for p in props if p not in NEVER_PLAY)
    return {block: frozenset(props) for block, props in sorted(table.items()) if props}


def verdict_table(families) -> dict:
    """``{pin: (Verdict, ...)}`` over every fixture, each aggregated as
    ``scenario.fixture_verdicts`` aggregates it, in ``FRAMES`` order.
    Raises :class:`NBTError` for one pin at one frame in two families."""
    table: dict = {}
    owners: dict = {}
    for family in sorted(families):
        found = fixture_verdicts(families[family], source=f"fixtures/machines/{family}.json")
        for pin, verdicts in found.items():
            for verdict in verdicts:
                key = (pin, verdict.facing, verdict.mirrored)
                if key in owners:
                    raise NBTError(f"the layout {pin[:12]}... at facing {verdict.facing}"
                                   f"{', mirrored' if verdict.mirrored else ''} is pinned "
                                   f"by {owners[key].rule} of {owners[key].family} and "
                                   f"by {verdict.rule} of {verdict.family}")
                owners[key] = verdict
            table.setdefault(pin, []).extend(verdicts)
    order = {frame: index for index, frame in enumerate(FRAMES)}
    return {pin: tuple(sorted(found, key=lambda v: order[(v.facing, v.mirrored)]))
            for pin, found in sorted(table.items())}


def _literal(value) -> str:
    """A Python literal, written the one way: strings in double quotes."""
    if value is None or isinstance(value, bool):
        return repr(value)
    if isinstance(value, int):
        return str(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=True)
    if isinstance(value, tuple):
        inner = ", ".join(_literal(v) for v in value)
        return f"({inner},)" if len(value) == 1 else f"({inner})"
    if isinstance(value, frozenset):
        if value == _ALL_CLASSES:
            return "ALL_CLASSES"
        if not value:
            return "frozenset()"
        return "frozenset({" + ", ".join(_literal(v) for v in sorted(value)) + "})"
    raise TypeError(f"no literal for {value!r}")


def _wrapped(head: str, items, indent: str, tail: str = ")") -> list:
    """``head`` and ``items`` joined by commas, filled to 79 columns, each
    continuation line under the first item; an item longer than a line
    stands on a line of its own."""
    first = indent + head
    pad = " " * len(first)
    lines = []
    line = first
    for i, item in enumerate(items):
        text = item + ("," if i + 1 < len(items) else tail)
        if line == first:
            line += text
        elif len(line) + 1 + len(text) <= 79:
            line += " " + text
        else:
            lines.append(line)
            line = pad + text
    lines.append(line)
    return lines


_VERDICT_CLASS = '''class Verdict(NamedTuple):
    """One rule's scenarios at one turn and hand, as the game judged them."""

    #: The turn it ran at: "south", "west", "north" or "east".
    facing: str
    #: Whether it ran mirrored.
    mirrored: bool
    #: "pass" or "fail".
    outcome: str
    #: The interior hash classes (low + 16 * high) every scenario ran at.
    classes: frozenset
    #: The seamed residues (the hash mod 2**20) every scenario ran at.
    seams: frozenset
    #: False where the layout reaches no position-ordered collection, so
    #: the verdict holds at every site, seamed ones included.
    positional: bool
    #: The scenario names, in name order: the one order a fixture keeps.
    scenarios: tuple
    #: Their digests (``Scenario.digest``, local cells), in the same order.
    scenario_digests: tuple
    #: None for a pass; else one line: the scenario and the first
    #: observation that did not hold, in local cells.
    failed: str | None
    #: The case's rule id.
    rule: str
    #: Its family: ``fixtures/machines/<family>.json``.
    family: str
    #: The layout digest of the turned layout that ran.
    placed: str
    #: Whether every trace was the same.
    deterministic: bool
    #: How many launches it ran in, and the repeats in each.
    launches: int
    repeats: int
    #: The game that ran it, and its DataVersion.
    game: str
    data_version: int
'''


class CasingClass(NamedTuple):
    """One casing class as ``proven.CLASSES`` holds it."""

    #: The pins of the layouts of the class the game judged, sorted.
    members: tuple
    #: ``(facing, mirrored, turned class digest)`` at each turn and hand
    #: they were placed in, in ``FRAMES`` order.
    placed: tuple


def _frame_words(frame) -> str:
    facing, mirrored = frame
    return f"{facing} mirrored" if mirrored else facing


def _measures_words(measures) -> str:
    return ", ".join(f"{name} {value}" for name, value in sorted(measures.items())) \
        or "nothing"


def _same_thing(digest, records) -> None:
    """The second refusal of :func:`class_table`: at each frame, every two
    members whose every record there passed hold the same scenarios, of
    the same digests, measured alike, or :class:`NBTError` names both
    pins and what differs."""
    for frame in FRAMES:
        runs: dict = {}
        passed: dict = {}
        for record in records:
            if (record["facing"], record["mirrored"]) != frame:
                continue
            pin = record["pin"]
            runs.setdefault(pin, {})[record["scenario_name"]] = (
                record["scenario"], record.get("measures") or {})
            passed[pin] = passed.get(pin, True) and record["verdict"] == "pass"
        members = sorted(pin for pin, ok in passed.items() if ok)
        for other in members[1:]:
            first, ours, theirs = members[0], runs[members[0]], runs[other]
            what = None
            if sorted(ours) != sorted(theirs):
                what = (f"the one holds the scenarios {', '.join(sorted(ours))} and the "
                        f"other {', '.join(sorted(theirs))}")
            else:
                for name in sorted(ours):
                    (a, ma), (b, mb) = ours[name], theirs[name]
                    if a != b:
                        what = f"scenario {name} is {a} in the one and {b} in the other"
                    elif ma != mb:
                        what = (f"scenario {name} measured {_measures_words(ma)} in the "
                                f"one and {_measures_words(mb)} in the other")
                    if what is not None:
                        break
            if what is not None:
                raise NBTError(f"class {digest}: {first} and {other} both passed facing "
                               f"{_frame_words(frame)} and did not do the same thing: "
                               f"{what}")


def class_table(families) -> dict:
    """``{class digest: CasingClass}`` over every fixture, ``{family:
    parsed}``: each class digest two or more pins' records carry (a record's
    ``class``), its members those pins, sorted, and its turned class digest
    at each frame a member was placed in, in ``FRAMES`` order. Raises
    :class:`NBTError` naming both pins where two members of a class were
    placed at one frame as different turned class digests, and where two
    members that both passed at a frame differ there in a scenario's digest
    or in any measure (:func:`_same_thing`): the members of a class are
    blocks of one class of code with the same generated facts, so the one
    thing a run can show of them is that they did the same thing."""
    by_class: dict = {}
    for family in sorted(families):
        for record in families[family].get("cases", []):
            if record.get("class") is not None:
                by_class.setdefault(record["class"], []).append(record)
    order = {frame: index for index, frame in enumerate(FRAMES)}
    table = {}
    for digest, records in sorted(by_class.items()):
        pins = sorted({record["pin"] for record in records})
        if len(pins) < 2:
            continue
        placed: dict = {}
        for record in sorted(records, key=lambda r: (r["pin"],
                                                     order[(r["facing"], r["mirrored"])],
                                                     r["scenario_name"])):
            frame = (record["facing"], record["mirrored"])
            turned = record.get("placed_class")
            if frame in placed and placed[frame][0] != turned:
                raise NBTError(f"class {digest}: {placed[frame][1]} and {record['pin']} "
                               f"were placed facing {_frame_words(frame)} as "
                               f"{placed[frame][0]} and {turned}: the layouts of one "
                               f"class turn alike, so these are not of one class")
            placed.setdefault(frame, (turned, record["pin"]))
        _same_thing(digest, records)
        table[digest] = CasingClass(tuple(pins), tuple(
            (facing, mirrored, placed[(facing, mirrored)][0])
            for facing, mirrored in FRAMES if (facing, mirrored) in placed))
    return table


def _carries_classes(families) -> bool:
    """Whether any record of any fixture carries a class digest: where none
    does, ``proven.py`` holds no class table, as before any did."""
    return any(record.get("class") is not None for data in families.values()
               for record in data.get("cases", []))


_CASING_CLASS = '''class CasingClass(NamedTuple):
    """The layouts of one casing class the game has judged: alike in every
    generated record but their casing."""

    #: The layout digests of the unturned layouts of the class, sorted.
    members: tuple
    #: ``(facing, mirrored, class digest)`` at each turn and hand they were
    #: placed in, in FRAMES order: the class as it stood in the game.
    placed: tuple
'''


class Tiling(NamedTuple):
    """One tiling as ``proven.TILINGS`` holds it."""

    #: ``(count, layout digest)`` of each count of units the game judged a
    #: layout of the tiling at, sorted by count, fails included.
    counts: tuple
    #: ``(facing, mirrored, placed tiling digest)`` at each turn and hand
    #: its layouts were placed in, in ``FRAMES`` order.
    placed: tuple
    #: The distinct unit fillings of its layouts that passed at a turn and
    #: hand, each a sorted tuple of item ids of the tiles' item class,
    #: sorted.
    fillings: tuple


def tiling_table(families) -> dict:
    """``{tiling digest: Tiling}`` over every fixture, ``{family: parsed}``:
    each tiling digest any record carries (a record's ``tiling``), its
    counts each count of units a record of it gives (``tiles``) with the
    pin of that count's layout, whatever its verdict, since a count that
    failed closes the tiling at its frame; its placed tiling digest at
    each frame a layout of it was placed in, in ``FRAMES`` order; and the
    distinct fillings (``items``) of every layout of it whose records at
    some frame all passed. Raises :class:`NBTError` naming both pins where
    two layouts of one tiling hold one count, since a tiling holds one
    layout a count; naming the pin where one layout is recorded at two
    counts or holding two sets of fillings, which are its own; and naming
    both pins where two layouts were placed at one frame as different
    placed tiling digests: the tiling text is one at every count, so
    every count of it turns alike."""
    by_tiling: dict = {}
    for family in sorted(families):
        for record in families[family].get("cases", []):
            if record.get("tiling") is not None:
                by_tiling.setdefault(record["tiling"], []).append(record)
    order = {frame: index for index, frame in enumerate(FRAMES)}
    table = {}
    for digest, records in sorted(by_tiling.items()):
        counts: dict = {}
        held: dict = {}
        placed: dict = {}
        passed: dict = {}
        for record in sorted(records, key=lambda r: (r["pin"],
                                                     order[(r["facing"], r["mirrored"])],
                                                     r["scenario_name"])):
            pin = record["pin"]
            frame = (record["facing"], record["mirrored"])
            count = record["tiles"]
            fillings = tuple(tuple(filling) for filling in record["items"])
            if pin in held and held[pin] != (count, fillings):
                raise NBTError(f"tiling {digest}: the layout {pin} is recorded at "
                               f"{held[pin][0]} units holding {list(held[pin][1])} and "
                               f"at {count} units holding {list(fillings)}: a "
                               f"layout's count and fillings are its own")
            held.setdefault(pin, (count, fillings))
            if count in counts and counts[count] != pin:
                raise NBTError(f"tiling {digest}: {counts[count]} and {pin} are both "
                               f"its layout at {count} units: a tiling holds one "
                               f"layout a count")
            counts.setdefault(count, pin)
            turned = record["placed_tiling"]
            if frame in placed and placed[frame][0] != turned:
                raise NBTError(f"tiling {digest}: {placed[frame][1]} and {pin} were "
                               f"placed facing {_frame_words(frame)} as "
                               f"{placed[frame][0]} and {turned}: the tiling text is "
                               f"one at every count, so its layouts turn alike")
            placed.setdefault(frame, (turned, pin))
            key = (pin, frame)
            passed[key] = passed.get(key, True) and record["verdict"] == "pass"
        # The fillings are kept for the tiling, not per frame: a layout
        # adds its own where it passed at any frame. With one layout a
        # count, a count that failed at the frame proof asks is closed
        # there by t1 before t6 reads the fillings, so this changes no
        # answer. A tiling run with two fillings at one count would want
        # them keyed by frame.
        fillings = sorted({filling for (pin, _), ok in passed.items() if ok
                           for filling in held[pin][1]})
        table[digest] = Tiling(
            tuple(sorted(counts.items())),
            tuple((facing, mirrored, placed[(facing, mirrored)][0])
                  for facing, mirrored in FRAMES if (facing, mirrored) in placed),
            tuple(fillings))
    return table


def _carries_tilings(families) -> bool:
    """Whether any record of any fixture carries a tiling digest: where
    none does, ``proven.py`` holds no tiling table, as before any did."""
    return any(record.get("tiling") is not None for data in families.values()
               for record in data.get("cases", []))


_TILING_CLASS = '''class Tiling(NamedTuple):
    """The layouts of one tiling the game has judged: copies of one unit
    between a head and a tail, the same tiling text at every count."""

    #: ``(count, layout digest)`` of each count of units the game judged,
    #: sorted by count, fails included.
    counts: tuple
    #: ``(facing, mirrored, placed tiling digest)`` at each turn and hand
    #: they were placed in, in FRAMES order: the tiling as it stood in the
    #: game.
    placed: tuple
    #: The distinct unit fillings of the item class of its layouts that
    #: passed, each a sorted tuple of item ids, sorted.
    fillings: tuple
'''


def compose_proven(families, header) -> str:
    """``proven.py``'s text from every family fixture, ``{family: parsed}``,
    and the header they share (``game``, ``data_version``, ``features``,
    ``disabled``, ``bench``): ``VERDICTS`` aggregated as
    ``scenario.fixture_verdicts`` aggregates each fixture, one verdict a pin
    and frame in ``FRAMES`` order, fails included; ``PLAYED`` the union of
    every passing case's play; after it, where any record carries a class
    digest, ``CLASSES``, :func:`class_table`'s; and last, where any record
    carries a tiling digest, ``TILINGS``, :func:`tiling_table`'s. Keys
    sorted and sets written sorted, so the text is a function of the
    fixtures alone, and fixtures whose records carry no tiling compose the
    text they did before any did. Raises :class:`NBTError` for one layout
    pinned at one frame by two families, and for each of
    :func:`class_table`'s and :func:`tiling_table`'s refusals, before
    anything is composed."""
    table = verdict_table(families)
    played = played_union(families)
    classes = class_table(families)
    tilings = tiling_table(families)
    names = ", ".join(sorted(families)) or "none"
    written = textwrap.wrap(
        f"Written by tools/probe_machines.py from Minecraft {header['game']} "
        f"(DataVersion {header['data_version']}) and the verdict fixtures under "
        f"fixtures/machines/ ({names}). Regenerate rather than edit:", 74)
    lines = [
        '"""Which machine layouts the game has run, and what play changes. GENERATED.',
        "",
        *written,
        f"python tools/probe_machines.py --version {header['game']} --all",
        "",
        "A verdict is the game's answer for one rule's scenarios at one turn and",
        "hand, keyed by the layout digest of the unturned layout (``layout.py``)",
        "and holding the digest of the turned layout the game placed. A layout",
        "holding dust or a piston was placed at the 256 interior hash classes",
        "(``ALL_CLASSES``) and at the seamed residues its verdict lists; any other",
        "meets no position-ordered collection, so its verdict holds at every site.",
        "A verdict whose outcome is fail says why in ``failed``, in the cells the",
        "scenario was written in. ``PLAYED`` is every property the game changed",
        "after a passing case's wake, the build's own properties",
        "(``scenario.NEVER_PLAY``) left out, and nothing from a case whose wake",
        "records without judging, which never showed its machine at rest.",
        "``FEATURES`` and ``DISABLED`` are the test server's feature flags.",
        '"""',
        "",
        "from __future__ import annotations",
        "",
        "from typing import NamedTuple",
        "",
        f"GAME_VERSION = {_literal(header['game'])}",
        f"DATA_VERSION = {header['data_version']}",
        "FORMAT = 1",
        "#: sha256 of tools/gametest/Bench.java as it ran.",
        f"BENCH = {_literal(header['bench'])}",
        "#: The test server's feature flags, on and off, by the game's names",
        "#: without their namespace.",
        f"FEATURES = {_literal(tuple(header['features']))}",
        f"DISABLED = {_literal(tuple(header['disabled']))}",
        "",
        "",
    ]
    lines += _VERDICT_CLASS.splitlines()
    lines += [
        "",
        "",
        "#: The 256 interior hash classes, low + 16 * high.",
        "ALL_CLASSES = frozenset(range(256))",
        "",
        "#: Every vendored verdict, by the layout digest of the unturned layout it",
        "#: pins, one a turn and hand, in FRAMES order.",
        "VERDICTS: dict = {",
    ]
    for pin, verdicts in table.items():
        lines.append(f"    {_literal(pin)}: (")
        for verdict in verdicts:
            items = [f"{field}={_literal(getattr(verdict, field))}"
                     for field in verdict._fields]
            lines += _wrapped("Verdict(", items, " " * 8, tail="),")
        lines.append("    ),")
    lines.append("}")
    lines += [
        "",
        "#: Every property the game changed after the wake in a vendored passing",
        "#: case, by block, NEVER_PLAY left out.",
        "PLAYED: dict = {",
    ]
    for block, props in played.items():
        lines.append(f"    {_literal(block)}: {_literal(frozenset(props))},")
    lines.append("}")
    if _carries_classes(families):
        lines += ["", ""]
        lines += _CASING_CLASS.splitlines()
        lines += [
            "",
            "",
            "#: Every casing class the layouts of two or more vendored verdicts",
            "#: share, by its class digest (``Circuit.class_digest``): its layouts",
            "#: and its turned class digest at each turn and hand they stood at.",
            "CLASSES: dict = {",
        ]
        for digest, kind in classes.items():
            lines.append(f"    {_literal(digest)}: CasingClass(")
            lines.append("        members=(")
            lines += [f"            {_literal(pin)}," for pin in kind.members]
            lines.append("        ),")
            lines.append("        placed=(")
            lines += [f"            {_literal(entry)}," for entry in kind.placed]
            lines.append("        ),")
            lines.append("    ),")
        lines.append("}")
    if _carries_tilings(families):
        lines += ["", ""]
        lines += _TILING_CLASS.splitlines()
        lines += [
            "",
            "",
            "#: Every tiling a vendored verdict's layout declares, by its tiling",
            "#: digest (``Circuit.tiling_digest``): the layout of each count, its",
            "#: placed tiling digest at each turn and hand, and the unit fillings",
            "#: that passed.",
            "TILINGS: dict = {",
        ]
        for digest, tiling in tilings.items():
            lines.append(f"    {_literal(digest)}: Tiling(")
            for field in Tiling._fields:
                lines.append(f"        {field}=(")
                lines += [f"            {_literal(entry)},"
                          for entry in getattr(tiling, field)]
                lines.append("        ),")
            lines.append("    ),")
        lines.append("}")
    return "\n".join(lines) + "\n"


def _composed(text: str):
    """``proven.py`` made from its composed text, as a module of its own:
    it imports nothing of the package."""
    module = types.ModuleType("heaton_voxel._composed_proven")
    exec(compile(text, "<composed proven.py>", "exec"), module.__dict__)  # nosec B102
    return module


def readback_faults(text: str, families) -> list:
    """Gate 7: the composed ``proven.py`` imported must answer every case of
    every fixture with the verdict its fixture aggregates to, its
    ``PLAYED`` must be the fixtures' union, its ``CLASSES`` -- there where
    any record carries a class digest -- the fixtures' classes
    (:func:`class_table`), field for field, its ``TILINGS`` -- there where
    any record carries a tiling digest -- the fixtures' tilings
    (:func:`tiling_table`), field for field, and its text must say none of
    the words ``tests/test_machine_words.py`` bars -- its own scanner,
    imported -- nor any name it holds: a rule id, a family or a scenario
    name read with its dots and underscores as spaces, as the scan reads a
    record's field names. Each finding is named."""
    faults = []
    try:
        module = _composed(text)
    except (Exception, SystemExit) as error:  # whatever the text raises, said
        return [f"the composed proven.py does not import: {error!r}"]
    for table in ("VERDICTS", "PLAYED"):
        if not isinstance(getattr(module, table, None), dict):
            return [f"the composed proven.py defines no {table} table"]
    expected = verdict_table(families)
    for family, data in sorted(families.items()):
        for case in data.get("cases", []):
            found = verdict_for(case["pin"], case["facing"], case["mirrored"],
                                verdicts=module.VERDICTS)
            wanted = verdict_for(case["pin"], case["facing"], case["mirrored"],
                                 verdicts=expected)
            if found is None or tuple(found) != tuple(wanted) \
                    or found._fields != wanted._fields:
                faults.append(f"the composed proven.py answers {case['rule']} "
                              f"({case['facing']}) with {found!r}, and "
                              f"fixtures/machines/{family}.json with {wanted!r}")
    if module.PLAYED != played_union(families):
        faults.append("the composed proven.py's PLAYED is not the fixtures' union")
    try:
        wanted = class_table(families)
    except NBTError as error:
        faults.append(f"the fixtures' classes do not compose: {error}")
    else:
        found = getattr(module, "CLASSES", None)
        if found is None and _carries_classes(families):
            faults.append("the composed proven.py defines no CLASSES table, and the "
                          "fixtures' records carry class digests")
        elif found is not None and not isinstance(found, dict):
            faults.append("the composed proven.py's CLASSES is no table")
        elif found is not None and (
                {digest: (tuple(kind), getattr(kind, "_fields", None))
                 for digest, kind in found.items()}
                != {digest: (tuple(kind), CasingClass._fields)
                    for digest, kind in wanted.items()}):
            faults.append("the composed proven.py's CLASSES is not the fixtures' "
                          "classes")
    try:
        wanted = tiling_table(families)
    except NBTError as error:
        faults.append(f"the fixtures' tilings do not compose: {error}")
    else:
        found = getattr(module, "TILINGS", None)
        if found is None and _carries_tilings(families):
            faults.append("the composed proven.py defines no TILINGS table, and the "
                          "fixtures' records carry tiling digests")
        elif found is not None and not isinstance(found, dict):
            faults.append("the composed proven.py's TILINGS is no table")
        elif found is not None and (
                {digest: (tuple(tiling), getattr(tiling, "_fields", None))
                 for digest, tiling in found.items()}
                != {digest: (tuple(tiling), Tiling._fields)
                    for digest, tiling in wanted.items()}):
            faults.append("the composed proven.py's TILINGS is not the fixtures' "
                          "tilings")
    from tests.test_machine_words import barred_words, scan_source, unexcused
    for finding in unexcused(scan_source(text, path=PROVEN_PATH)):
        faults.append(f"the composed proven.py says a barred word: {finding}")
    names = set()
    for verdicts in module.VERDICTS.values():
        for verdict in verdicts:
            names.update({("rule", verdict.rule), ("family", verdict.family)})
            names.update(("scenario", scenario) for scenario in verdict.scenarios)
    for kind, name in sorted(names, key=str):
        for word in barred_words(re.sub(r"[._]", " ", str(name))):
            faults.append(f"the composed proven.py names the {kind} {name!r}, which "
                          f"says the barred word {word!r}")
    return faults


# --------------------------------------------------------------------------
# Writing
# --------------------------------------------------------------------------


def _new_file_mode() -> int:
    """The mode ``open()`` gives a file it creates: ``0o666`` less the
    process's umask (read by setting it and putting it back)."""
    mask = os.umask(0)
    os.umask(mask)
    return 0o666 & ~mask


def write_files(outputs) -> None:
    """Write every ``(path, data)`` of ``outputs``, ``data`` a ``str``
    (encoded UTF-8) or ``bytes``, with ``probe_block_shapes.write_all``'s
    discipline: every target's directory made first; each whole to a
    temporary file beside its target, flushed to disk and given the mode of
    the file it replaces (a new file the mode ``open()`` gives one); and
    only once every one is written, each renamed over its target in the
    order given (``heaton_voxel.nbt``'s ``_replace``, which waits out
    another process's hold on Windows), then the directories flushed. A
    failure before the renames leaves every target as it stood and no
    temporary file behind."""
    outputs = [(os.path.abspath(path), data) for path, data in outputs]
    for path, _ in outputs:
        os.makedirs(os.path.dirname(path), exist_ok=True)
    pending: list = []
    try:
        for path, data in outputs:
            blob = data.encode("utf-8") if isinstance(data, str) else bytes(data)
            handle, temporary = tempfile.mkstemp(
                dir=os.path.dirname(path), prefix=f".{os.path.basename(path)}.",
                suffix=".tmp")
            pending.append((temporary, path))
            with os.fdopen(handle, "wb") as out:
                out.write(blob)
                out.flush()
                os.fsync(out.fileno())
            os.chmod(temporary, stat.S_IMODE(os.stat(path).st_mode)
                     if os.path.exists(path) else _new_file_mode())
        directories = list(dict.fromkeys(os.path.dirname(path) for _, path in pending))
        while pending:
            temporary, path = pending[0]
            _replace(temporary, path)
            pending.pop(0)
        for directory in directories:
            _fsync_directory(directory)
    finally:
        for temporary, _ in pending:
            try:
                os.unlink(temporary)
            except OSError:
                pass


# --------------------------------------------------------------------------
# Running
# --------------------------------------------------------------------------


def read_version(version: str) -> dict:
    """The installed game's ``version.json``."""
    return game_classpath(version)[1]


def _shown(path: str) -> str:
    """``path`` from the repository's root, or whole where it lies on another
    drive, which no relative path reaches."""
    try:
        return os.path.relpath(path, REPO_ROOT)
    except ValueError:
        return path


def bench_digest() -> str:
    """The sha256 of ``tools/gametest/Bench.java`` as it stands."""
    with open(BENCH_JAVA, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def contents_rerun(game: str) -> str:
    """The command that reads what each block entity holds from ``game``,
    beside every game it was read from already, newest first
    (``contents_facts.GAMES``, read now): what runs before this tool after a
    game update, so that a case holding a block entity builds at the new
    game's DataVersion."""
    games = [game] + [known for _, known in sorted(contents_facts.GAMES, reverse=True)
                      if known != game]
    return "python tools/probe_contents.py " + " ".join(f"--version {g}" for g in games)


def _contents_first(error, data_version: int, game: str) -> str | None:
    """Where ``error`` refused a case for the block entity it holds at a
    DataVersion no game's block entities were read at -- a new game's,
    before ``tools/probe_contents.py`` has read it -- the line naming that
    probe's whole command (:func:`contents_rerun`) to run first; None for
    any other refusal."""
    if isinstance(error, Refused) and data_version not in contents_facts.PROBED_VERSIONS:
        return (f"no game's block entities were read at DataVersion {data_version}: "
                f"run {contents_rerun(game)} first, then this again")
    return None


def _strip(names) -> list:
    return sorted({str(name).split(":")[-1] for name in names})


def run_header(results, version_info, bench) -> tuple:
    """``(header, faults)``: what every fixture of this run names -- the
    game and DataVersion, the feature flags each test ran with, on and off,
    without their namespace, the ``Bench.java`` digest and the protocol --
    and a fault for results that disagree on the flags."""
    features = {json.dumps(_strip(r.get("features") or [])) for r in results}
    disabled = {json.dumps(_strip(r.get("disabled") or [])) for r in results}
    faults = []
    if len(features) > 1 or len(disabled) > 1:
        faults.append("the tests of this run ran with different feature flags")
    header = {"game": str(version_info["id"]),
              "data_version": int(version_info["world_version"]),
              "features": json.loads(min(features)) if features else [],
              "disabled": json.loads(min(disabled)) if disabled else [],
              "bench": bench, "protocol": PROTOCOL}
    return header, faults


def _parse_replace(texts) -> set:
    names = set()
    for text in texts or ():
        parts = text.split(":")
        if len(parts) == 3 and parts[1] in FACINGS:
            names.add((parts[0], parts[1], False, parts[2]))
        elif len(parts) == 4 and parts[1] in FACINGS and parts[2] == "mirrored":
            names.add((parts[0], parts[1], True, parts[3]))
        else:
            raise NBTError(f"--replace takes RULE:FACING[:mirrored]:SCENARIO, not {text!r}")
    return names


def family_cases(family: str, data_version=None) -> tuple:
    """Every case of ``family`` as the code stands now, built at
    ``data_version`` (the running game's): the self-tests for ``bench``,
    the rigs for a rig family (``parts``, ``motion``), and otherwise every
    catalog entry's of that family."""
    if family == "bench":
        return self_tests(data_version)
    if family == PARTS:
        return rig_cases(data_version)
    if family == MOTION:
        return rig_cases(data_version, family=MOTION)
    entries = catalog_entries() or ()
    return catalog_cases([entry for entry in entries if entry.family == family],
                         data_version)


def select(args, data_version=None) -> tuple:
    """``(cases, families)``: the cases the selectors pick, frames narrowed,
    and every family they touch, built at ``data_version`` (the running
    game's). Raises :class:`NBTError` naming a selector that picks nothing,
    or a catalog entry that is not there."""
    if args.all:
        for name in ("rigs", "catalog"):
            if _module(name) is None:
                raise NBTError(f"--all: heaton_voxel.craft.build.machines.{name} is not "
                               f"there, and a family composed without it would drop "
                               f"its verdicts")
        # bench and parts first, as ever; motion among the catalog's
        # families in name order, each family once.
        families = ["bench", PARTS] + sorted(
            ({MOTION} | {e.family for e in catalog_entries() or ()}) - {"bench", PARTS})
        cases = [case for family in families for case in family_cases(family, data_version)]
    elif args.family:
        cases = list(family_cases(args.family, data_version))
        families = [args.family]
        if args.family not in ("bench",) + RIG_FAMILIES and not any(
                e.family == args.family for e in catalog_entries() or ()):
            raise NBTError(f"--family {args.family}: no such family; the families are "
                           f"bench, parts, motion and those of "
                           f"craft.build.machines.catalog")
    else:
        entries = [e for e in catalog_entries() or () if e.rule == args.rule]
        if entries:
            cases = list(catalog_cases(entries, data_version))
        elif args.rule.startswith("bench."):
            cases = list(self_tests(data_version, rules={args.rule}))
        else:
            cases = [case for case in rig_cases(data_version) if case.rule == args.rule]
            if not cases:
                cases = [case for case in rig_cases(data_version, family=MOTION)
                         if case.rule == args.rule]
            if not cases:
                cases = [case for case in catalog_cases(data_version=data_version)
                         if case.rule == args.rule]
        families = sorted({case.family for case in cases})
    if args.facing or args.mirrored:
        cases = [case for case in cases
                 if (args.facing is None or case.facing == args.facing)
                 and (case.mirrored if args.mirrored else not case.mirrored
                      if args.facing else True)]
    if not cases:
        chosen = ("--all" if args.all else f"--family {args.family}" if args.family
                  else f"--rule {args.rule}")
        raise NBTError(f"{chosen} picks no case")
    return tuple(cases), tuple(families)


def _hash_samples(result) -> list:
    return [[*copy["reference"], copy["hash"], " ".join(copy["set_order"])]
            for copy in result.get("copies") or []]


def run_launches(cases, args, version_info, reach, *, launches, repeats, classes,
                 seams, keep, plans=None) -> dict:
    """Every launch over ``cases``: planned (``plans``, one ``plan_launch``
    answer a launch, when they were made before any launch), run, held to
    gates 1 and 2, every copy judged as it is read. ``{"judges", "faults",
    "results", "samples", "planned"}``, ``planned`` each case's copies over
    every execution of the plans."""
    judges = {case.id: _Judge(case) for case in cases}
    faults: list = []
    every_result: list = []
    samples: list = []
    expectations = {case.id: placement_expectation(case) for case in cases}
    # A case copies its layout at each read: gate 2 is handed each case's
    # once, here, rather than reading it again for every copy.
    layouts = {case.id: case.layout for case in cases}
    misplaced = {case.id: 0 for case in cases}
    planned = {case.id: 0 for case in cases}
    for launch in range(1, launches + 1):
        if plans is None:
            tests, plan = plan_launch(cases, launch, repeats=repeats, reach=reach,
                                      classes=classes, seams=seams)
        else:
            tests, plan = plans[launch - 1]
        for case in cases:
            planned[case.id] += sum(len(copies) for copies in plan["cases"][case.id].runs)
        bound = launch_bound(plan)
        print(f"launch {launch}: {len(tests)} cases in {len(plan['batches'])} batches, "
              f"{plan['chunks']} chunks, {plan['players']} players, bound {bound:.0f} s")
        harness = game_harness.run(tests, args.version, repeat=repeats, keep=keep,
                                   memory=_heap(args), timeout=bound)
        print(f"  {harness.seconds:.1f} s, server exit {harness.returncode}"
              + (f", work directory {harness.workdir}" if keep else ""))
        faults += harness.faults
        for case in cases:
            key = case.id
            judging, expected, layout = judges[key], expectations[key], layouts[key]
            results = harness.results.pop(key, [])
            for result in results:
                every_result.append({name: result.get(name) for name in
                                     ("id", "run", "features", "disabled")})
                faults += environment_faults(result)
                if case.rule == "bench.lamp_line" and case.facing == "south" \
                        and not case.mirrored and launch == 1 and result.get("run") == 1:
                    samples = _hash_samples(result)
                for copy in result.get("copies") or []:
                    found = placement_faults(case, copy, expected, layout=layout)
                    if found:
                        misplaced[key] += 1
                        if misplaced[key] <= 8:
                            faults += found
                    try:
                        judging.add(launch, result.get("run"), copy)
                    except (ValueError, KeyError, TypeError) as error:
                        faults.append(f"{_what(case)}, copy {copy.get('label')} of "
                                      f"{launch}.{result.get('run')}: {error}")
    for case in cases:
        if misplaced[case.id] > 8:
            faults.append(f"{_what(case)}: {misplaced[case.id]} copies in all stood "
                          f"otherwise than planned, the first eight named above")
    return {"judges": judges, "faults": faults, "results": every_result,
            "samples": samples, "planned": planned}


def count_faults(judgment, planned: int, launches: int, repeats: int) -> list:
    """Every copy the plan stood came back judged: the runs a verdict
    records -- its launches, repeats and copies -- are the runs there were,
    never more than came back."""
    ran = (judgment.copies, judgment.launches, judgment.repeats)
    if ran == (planned, launches, repeats):
        return []
    return [f"{_what(judgment.case)}: {judgment.copies} copies came back judged over "
            f"{judgment.launches} launches of {judgment.repeats} repeats, and the plan "
            f"stood {planned} over {launches} of {repeats}"]


def launch_bound(plan) -> float:
    """The seconds one launch's server may run before the harness stops
    it, from ``plan`` (a :func:`plan_launch` answer): the harness's own
    :data:`game_harness.TIMEOUT`, which every small launch has always run
    inside, and :data:`LAUNCH_SECONDS_PER_CHUNK` for every chunk it forces
    and :data:`LAUNCH_SECONDS_PER_BATCH` for every batch, rounded up to a
    whole second. It bounds a server that hangs; it never decides a
    verdict, since a launch that finishes reads the same at any bound."""
    seconds = (game_harness.TIMEOUT + LAUNCH_SECONDS_PER_CHUNK * plan["chunks"]
               + LAUNCH_SECONDS_PER_BATCH * len(plan["batches"]))
    return float(math.ceil(seconds))


def _heap(args) -> str:
    """The heap a launch's server is given: ``--heap``, or
    :data:`SERVER_HEAP` where the arguments name none."""
    return getattr(args, "heap", None) or SERVER_HEAP


def heap_size(text: str) -> str:
    """``--heap``'s value as given, a whole number of megabytes or
    gigabytes (``16G``, ``24576M``); anything else is refused, as the
    parser's own error. It moves no verdict, so any size vendors."""
    if not isinstance(text, str) or not _HEAP_SIZE.fullmatch(text):
        raise argparse.ArgumentTypeError(
            f"a heap is a whole number and M or G, such as {SERVER_HEAP}, not {text!r}")
    return text


def calibrate(version: str, keep: bool, heap: str = SERVER_HEAP) -> tuple:
    """``(table, faults)``: the two calibration launches, each held to
    gate 1, each server given ``heap``."""
    alone, near = calibration_cases()
    found = {}
    faults: list = []
    for case in (alone, near):
        harness = game_harness.run([case], version, keep=keep, memory=heap)
        faults += harness.faults
        results = harness.results.get(case.id) or []
        for result in results:
            faults += environment_faults(result)
            origin = result.get("test_origin")
            if origin:
                print(f"  {case.id}: the test's origin stood at {origin}")
        found[case.id] = results[0] if results else {}
    return calibration_table(found[alone.id], found[near.id]), faults


def _print_table(table) -> None:
    for key in ("without_player", "with_player"):
        cells = ", ".join(f"{d}: {'ready' if ok else 'not ready'}"
                          for d, ok in table[key].items())
        print(f"  {key.replace('_', ' ')} (chunks away): {cells}")


def _print_judgment(judgment) -> None:
    case = judgment.case
    classes = _ranges(sorted(judgment.classes)) if judgment.classes != _ALL_CLASSES else "all"
    measures = ", ".join(f"{k} {v}" for k, v in sorted(judgment.measures.items()))
    print(f"  {case.rule} {case.facing}{' mirrored' if case.mirrored else ''} "
          f"{case.local.name}: {judgment.verdict}"
          f"{'' if judgment.deterministic else ', traces differ'}; classes {classes}, "
          f"{len(judgment.seams)} seams, {judgment.copies} copies, {judgment.held} held, "
          f"wake {judgment.wake_changes}" + (f"; {measures}" if measures else ""))


def canned(args, version_info, reach) -> int:
    """``--canned``: ``bench.lamp_line`` facing south and ``toggle``, one
    launch of two repeats, two copies a run (classes 0 and 255), held to
    gates 1 and 2 and judged a pass, written under
    ``fixtures/machines/canned/`` as the game and the tool wrote it, but
    for the report's times, the results' await and the test's origin,
    zeroed so a recapture is the same text. With ``--check`` (``args.check``)
    the same capture writes nothing: each canned file it would change, byte
    for byte, is named, and the exit is 1 where there is one."""
    case = next(c for c in self_tests(int(version_info["world_version"]),
                                      rules={"bench.lamp_line"})
                if c.facing == "south" and not c.mirrored)
    try:
        tests, plan = plan_launch([case], 1, repeats=2, reach=reach,
                                  classes=frozenset({0, 255}), seams=0)
    except NBTError as error:
        print(f"refused: {error}: nothing run, nothing written")
        return 1
    test = tests[0]
    test = CopiesCase(id="canned", structure=test.structure, steps=test.steps,
                      runs=test.runs, environment=test.environment)
    harness = game_harness.run([test], args.version, repeat=2, keep=True,
                               memory=_heap(args))
    print(f"  {harness.seconds:.1f} s, server exit {harness.returncode}")
    try:
        faults = list(harness.faults)
        judging = _Judge(case)
        for result in harness.results.get("canned", []):
            faults += environment_faults(result)
            for copy in result.get("copies") or []:
                faults += placement_faults(case, copy)
                try:
                    judging.add(1, result.get("run"), copy)
                except (ValueError, KeyError, TypeError) as error:
                    faults.append(f"the canned case, copy {copy.get('label')} of run "
                                  f"{result.get('run')}: {error}")
        if not faults and not judging.observed:
            faults.append("the canned case: no copy came back")
        if not faults:
            judgment = judging.judgment()
            if judgment.verdict != "pass":
                faults.append(f"the canned case came out {judgment.verdict}")
        if faults:
            for fault in faults:
                print(f"  fault: {fault}")
            print("refused: nothing written")
            return 1
        outputs = []
        work = harness.workdir
        with open(os.path.join(work, "report.xml"), encoding="utf-8") as handle:
            report = re.sub(r'\b(time|timestamp)="[^"]*"', r'\1="0"', handle.read())
        outputs.append((os.path.join(CANNED, "report.xml"), report))
        with open(os.path.join(work, "in", "canned.json"), "rb") as handle:
            outputs.append((os.path.join(CANNED, "in", "canned.json"), handle.read()))
        for name in sorted(os.listdir(os.path.join(work, "out"))):
            with open(os.path.join(work, "out", name), encoding="utf-8") as handle:
                result = json.load(handle)
            result["test_origin"] = [0, 0, 0]
            result["await"] = {key: 0 for key in result.get("await") or {}}
            text = json.dumps(result, separators=(",", ":"), ensure_ascii=False)
            outputs.append((os.path.join(CANNED, "out", name), text))
        packs = os.path.join(work, "packs")
        for folder, dirs, names in os.walk(packs):
            dirs.sort()
            for name in sorted(names):
                source = os.path.join(folder, name)
                with open(source, "rb") as handle:
                    outputs.append((os.path.join(CANNED, "pack",
                                                 os.path.relpath(source, packs)),
                                    handle.read()))
        if getattr(args, "check", False):
            return _check_canned(outputs)
        write_files(outputs)
        print(f"wrote {len(outputs)} files under "
              f"{_shown(CANNED)}")
        return 0
    finally:
        if not args.keep:
            shutil.rmtree(harness.workdir, ignore_errors=True)


def _check_canned(outputs) -> int:
    """``--canned --check``'s end: each ``(path, data)`` the capture would
    write held to the file as it stands, byte for byte, as
    :func:`write_files` would write it; every one that would change named,
    a file not there among them. Writes nothing. 0 where every canned file
    stands as captured, 1 otherwise."""
    changed = []
    for path, data in outputs:
        blob = data.encode("utf-8") if isinstance(data, str) else bytes(data)
        try:
            with open(path, "rb") as handle:
                same = handle.read() == blob
        except FileNotFoundError:
            same = False
        if not same:
            changed.append(path)
    for path in changed:
        print(f"  would change: {_shown(path)}")
    if changed:
        print(f"refused: the capture would change {len(changed)} of the "
              f"{len(outputs)} canned files: nothing written")
        return 1
    print(f"every canned file as it stands, {len(outputs)} files: nothing written")
    return 0


def conclude(outputs, faults, findings, *, vendor: bool) -> int:
    """Print the findings and the faults, and write ``outputs`` -- only when
    there is no fault and the run vendors. ``outputs`` are ``(path, text)``
    pairs; a target already holding its text is left alone."""
    if findings:
        print("findings:")
        for finding in findings:
            print(f"  {finding}")
    if faults:
        for fault in faults:
            print(f"  fault: {fault}")
        print(f"refused: {len(faults)} faults, nothing written")
        return 1
    changed = []
    for path, text in outputs:
        try:
            with open(path, encoding="utf-8") as handle:
                if handle.read() == text:
                    continue
        except FileNotFoundError:
            pass
        changed.append((path, text))
    if not vendor:
        print("a development run: nothing written"
              + (f" ({len(changed)} files would change)" if changed else ""))
        # What a vendoring run would write, and how big: a family fixture
        # that grows past what its design expects shows here first.
        for path, text in changed:
            print(f"  would write {_shown(path)}: {len(text.encode('utf-8')):,} bytes")
        return 0
    if changed:
        write_files(changed)
    for path, _ in changed:
        print(f"wrote {_shown(path)}")
    if not changed:
        print("every file already as composed: nothing written")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--version", required=True,
                        help="an installed game version, e.g. 26.3")
    chosen = parser.add_mutually_exclusive_group()
    chosen.add_argument("--all", action="store_true", help="every family")
    chosen.add_argument("--family", help="one family: bench, parts, or a catalog family")
    chosen.add_argument("--rule", help="a catalog rule, or every case of one rule id")
    parser.add_argument("--facing", choices=FACINGS, help="only this facing (with --rule)")
    parser.add_argument("--mirrored", action="store_true",
                        help="only the mirrored frames (with --rule)")
    parser.add_argument("--launches", type=int, default=LAUNCHES,
                        help=f"launches; fewer than {LAUNCHES} is a development run")
    parser.add_argument("--repeats", type=int, default=REPEATS,
                        help=f"repeats a launch; fewer than {REPEATS} is a development run")
    parser.add_argument("--seams", type=int, default=SEAMS,
                        help=f"seamed residues a positional case samples an "
                             f"execution; fewer than {SEAMS} is a development run")
    parser.add_argument("--keep", action="store_true",
                        help="keep the harness's work directories")
    parser.add_argument("--replace", nargs="+", default=[],
                        metavar="RULE:FACING[:mirrored]:SCENARIO",
                        help="a committed case of this game whose verdict may move")
    parser.add_argument("--calibrate", action="store_true",
                        help="measure where fresh chunks come ready, and write nothing")
    parser.add_argument("--canned", action="store_true",
                        help="capture the parser tests' canned run")
    parser.add_argument("--check", action="store_true",
                        help="with --canned: capture it, write nothing, and name each "
                             "canned file the capture would change")
    parser.add_argument("--quick", action="store_true",
                        help="one launch, one repeat, sixteen classes; writes nothing")
    parser.add_argument("--dry-run", action="store_true",
                        help="print the plan, run nothing, write nothing")
    parser.add_argument("--heap", type=heap_size, default=SERVER_HEAP, metavar="SIZE",
                        help=f"every launch's server heap, its -Xmx (default "
                             f"{SERVER_HEAP}); it moves no verdict")
    args = parser.parse_args(argv)
    if (args.facing or args.mirrored) and not args.rule:
        parser.error("--facing and --mirrored narrow a --rule")
    if args.check and not args.canned:
        parser.error("--check checks the canned capture: pass it with --canned")
    if not (args.calibrate or args.canned) and not (args.all or args.family or args.rule):
        parser.error("nothing to run: pass --all, --family, --rule, --calibrate or --canned")
    if args.launches < 1 or args.repeats < 1 or args.seams < 0:
        parser.error("--launches and --repeats are 1 or more, --seams 0 or more")

    version_info = read_version(args.version)
    game = str(version_info["id"])
    data_version = int(version_info["world_version"])
    bench = bench_digest()

    if args.calibrate:
        print(f"calibrating {game}: two launches")
        table, faults = calibrate(args.version, args.keep, args.heap)
        _print_table(table)
        measured = supported_reach(table)
        print(f"  the measurement supports PLAYER_REACH = {measured!r}")
        handle, path = tempfile.mkstemp(prefix="heaton-voxel-calibration-", suffix=".json")
        with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as out:
            json.dump({"game": game, "table": table, "supports": measured,
                       "faults": faults}, out, indent=1, sort_keys=True)
            out.write("\n")
        print(f"  the table is kept at {path}")
        for fault in faults:
            print(f"  fault: {fault}")
        return 1 if faults else 0

    vendor = (not args.quick and not args.dry_run and args.launches >= LAUNCHES
              and args.repeats >= REPEATS and args.seams >= SEAMS)
    reach = PLAYER_REACH
    unmeasured = ("refused: PLAYER_REACH is not set yet; measure it first with "
                  f"python tools/probe_machines.py --version {game} --calibrate")
    if args.canned:
        if reach is None:
            print(unmeasured)
            return 1
        return canned(args, version_info, reach)

    try:
        replace = _parse_replace(args.replace)
        cases, families = select(args, data_version)
    except NBTError as error:
        print(f"refused: {error}")
        first = _contents_first(error, data_version, game)
        if first is not None:
            print(f"  {first}")
        return 1
    refusals = [fault for case in cases for fault in runnable_faults(case, data_version)]
    if refusals:
        for fault in refusals:
            print(f"  refused: {fault}")
        print("refused before any launch: nothing run, nothing written")
        return 1
    if reach is None and vendor:
        print(unmeasured)
        return 1
    if reach is None:
        print("PLAYER_REACH is not set: a player stands in every chunk along each row "
              "(R = 0), as a development run may")
    launches = 1 if args.quick else args.launches
    repeats = 1 if args.quick else args.repeats
    classes = DIAGONAL if args.quick else None

    ran_families = set(families)
    untouched = {family: read_fixture(family) for family in committed_families()
                 if family not in ran_families}
    early = prelaunch_faults(untouched, game, bench)
    # Every family the run composes, built now at the running game's
    # DataVersion, as the composition after the launches builds it. One that
    # cannot be -- a family holding a block entity at a DataVersion no game's
    # block entities were read at, where the run picked only cases holding
    # none -- would refuse that composition after every launch: a run that
    # would vendor refuses it here, and one that vendors nothing, which
    # writes no fixture anyway, notes it and composes the rest.
    built: dict = {}
    uncomposed: dict = {}
    for family in sorted(ran_families):
        try:
            built[family] = family_cases(family, data_version)
        except NBTError as error:
            uncomposed[family] = error
            early.append(f"fixtures/machines/{family}.json cannot be composed at "
                         f"DataVersion {data_version}: {error}")
            first = _contents_first(error, data_version, game)
            if first is not None:
                early.append(first)
    # --all composes every family once, motion among them: one with no case
    # would be written as a fixture of nothing, its verdicts lost from the
    # table, so a run that would vendor refuses it, and any other says so.
    if args.all:
        for family in sorted(ran_families):
            if family in built and not built[family]:
                early.append(f"--all: the family {family} has no case yet, so "
                             f"fixtures/machines/{family}.json would be composed "
                             f"empty and its verdicts dropped from proven.py")
    if early and vendor:
        for fault in early:
            print(f"  refused: {fault}")
        print("refused before any launch: nothing run, nothing written")
        return 1
    for fault in early:
        print(f"  note: {fault}")
    try:
        plans = [plan_launch(cases, launch, repeats=repeats, reach=reach, classes=classes,
                             seams=args.seams) for launch in range(1, launches + 1)]
    except NBTError as error:
        print(f"  refused: {error}")
        print("refused before any launch: nothing run, nothing written")
        return 1

    if args.dry_run:
        for launch, (tests, plan) in enumerate(plans, 1):
            print(f"launch {launch}: {len(tests)} cases, stride {plan['stride']}, "
                  f"{len(plan['batches'])} batches, {plan['chunks']} chunks, "
                  f"bound {launch_bound(plan):.0f} s")
            for environment, ids in sorted(plan["batches"].items()):
                planned = [plan["cases"][i] for i in ids]
                print(f"  {environment}: {len(ids)} cases, "
                      f"{sum(sum(p.chunks) for p in planned)} chunks")
                for p in planned:
                    print(f"    {_what(p.case)} {p.case.local.name}: "
                          f"{len(p.runs[0])} copies an execution, chunks "
                          f"{list(p.chunks)}, players "
                          f"{[len(run['players']) for run in p.test.runs]}")
        print("a dry run: nothing run, nothing written")
        return 0

    table = None
    faults: list = []
    if "bench" in ran_families and not args.quick:
        print(f"calibrating {game}: two launches")
        table, calibration = calibrate(args.version, args.keep, args.heap)
        faults += calibration
        _print_table(table)
        if vendor:
            faults += calibration_faults(table, reach)
    ran = run_launches(cases, args, version_info, reach, launches=launches,
                       repeats=repeats, classes=classes, seams=args.seams,
                       keep=args.keep, plans=plans)
    faults += ran["faults"]
    header, header_faults = run_header(ran["results"], version_info, bench)
    faults += header_faults
    judgments = {}
    findings: list = []
    account: dict = {}
    for case in cases:
        judging = ran["judges"][case.id]
        if not judging.observed:
            faults.append(f"{_what(case)}: no copy came back")
            continue
        judgment = judging.judgment()
        judgments[case.id] = judgment
        faults += count_faults(judgment, ran["planned"][case.id], launches, repeats)
        found, finding = expectation_faults(judgment)
        faults += found
        findings += finding
        if case.rule == "bench.locational":
            faults += locational_faults(judgment, judging.observed)
        elif case.rule == "bench.clear_order":
            faults += clear_faults(judgment, judging.observed)
        elif case.rule in ("bench.ticker_race", "bench.ticker_race_2"):
            faults += ticker_faults(judgment, judging.observed)
        faults += motion_faults(judgment, account)[0]
    print("verdicts:")
    for judgment in judgments.values():
        _print_judgment(judgment)

    composed: dict = {}
    outputs = []
    # Gate 6's findings, which a run that vendors nothing prints as notes,
    # as it does what it finds before the launches: it writes none of the
    # fixtures they are about.
    driver: list = []
    for family in sorted(ran_families):
        if family in uncomposed:
            # Noted before the launches, in a run that vendors nothing: its
            # committed fixture stands for it below.
            continue
        current = built[family]
        produced = {(c.pin, c.facing, c.mirrored, c.local.digest(), c.placed) for c in current}
        rerun = {(c.pin, c.facing, c.mirrored, c.local.digest(), c.placed)
                 for c in cases if c.family == family}
        committed = read_fixture(family)
        kept = []
        if committed:
            old_traces = committed.get("traces", {})
            for record in committed.get("cases", []):
                key = (record["pin"], record["facing"], record["mirrored"],
                       record["scenario"], record["placed"])
                if key in rerun:
                    continue
                if key in produced:
                    kept.append((record, {d: old_traces[d] for d in _traces_of(record)
                                          if d in old_traces}))
                else:
                    print(f"  dropped: {record['rule']} {record['facing']} "
                          f"{record['scenario_name']}, a case no longer made")
            if kept:
                driver += driver_faults({
                    f"{family} (this run)": header,
                    f"{family} (committed)": {key: committed.get(key)
                                              for key in _HEADER_KEYS}})
        done = {(r["pin"], r["facing"], r["mirrored"], r["scenario"], r["placed"])
                for r, _ in kept} | rerun
        for c in current:
            if (c.pin, c.facing, c.mirrored, c.local.digest(), c.placed) not in done:
                print(f"  unproven: {_what(c)} {c.local.name}, no verdict yet")
        family_header = dict(header)
        if family == "bench":
            family_header["calibration"] = table if table is not None else (
                (committed or {}).get("calibration") or {})
            family_header["hash_samples"] = ran["samples"] or (
                (committed or {}).get("hash_samples") or [])
        ran_judgments = [judgments[c.id] for c in cases
                         if c.family == family and c.id in judgments]
        records = [case_record(j) for j in ran_judgments]
        faults += same_case_faults(records, committed, game, replace,
                                   cases=[j.case for j in ran_judgments])
        try:
            text = compose_family(family, family_header, ran_judgments, kept)
        except NBTError as error:
            faults.append(str(error))
            continue
        composed[family] = json.loads(text)
        outputs.append((fixture_path(family), text))
    every = dict(untouched)
    every.update({family: read_fixture(family) for family in uncomposed})
    every.update(composed)
    every = {family: data for family, data in every.items() if data is not None}
    driver += driver_faults({family: {key: data.get(key) for key in _HEADER_KEYS}
                             for family, data in every.items()})
    if vendor:
        faults += driver
    for note in driver if not vendor else ():
        print(f"  note: {note}")
    if not faults:
        try:
            proven_text = compose_proven(every, header)
        except NBTError as error:
            faults.append(str(error))
        else:
            faults += readback_faults(proven_text, every)
            outputs.append((PROVEN, proven_text))
    code = conclude(outputs, faults, findings, vendor=vendor)
    if account.get("cases"):
        print(account_line(account))
    return code


if __name__ == "__main__":
    sys.exit(main())
