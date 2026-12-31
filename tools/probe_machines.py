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
   (:func:`trace_by_chance`: a daylight detector's case, a growth's or an
   entity follow's records a trace or None as its copies happened to
   agree), unless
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
10. *capture*, on every case of the family ``captures``
   (:func:`capture_faults`): it passes with one trace; its ``settled``
   snapshot differs from the layout as placed only in cells the layout
   left air or laid as a source, and no cell of the margin is wet; every
   frame's water is frame 0's, turned; and each count of one tiling
   changes the cells its least count does, tiled by the sources circuit's
   own ``Tiles``. A capture run ends ``gate 10: {n} captures, {u} units``.
11. *staged*, on every pin and frame a case of which is a declared stage
   (:func:`gate11_faults`): every stage case passed, and every signal case
   -- each scenario of that layout and frame that is no stage -- passed
   leaving one trace, since a stage's stimuli are held met by the signal
   scenarios that ran at every class and a split trace there would leave
   it standing for one of several. A run that judged one ends ``gate 11:
   {n} staged frames, {s} stages``.

**Staged proof.** A catalog rule whose mobs no copy stood sixteen a row
at every class could carry declares stages, ``stages()``: ``{scenario
name: (the steps its mobs stand for, ...)}``. :func:`catalog_cases` reads
it off each sample instance, and :func:`compile_circuit_cases` marks the
cases (``stages=``); nothing is derived from a scenario's steps.
:func:`stage_faults` refuses before any launch, by name, a stage that
plans no entities, a stage of a layout that is not positional, a scenario
of a positional layout that is no stage and holds a ``Spawn``, a
``Stand``, a ``Raid`` or a ``Structure``, a stage whose declared stand-ins
or own stimuli no signal scenario of its layout holds
(``scenario.unmet_stand_ins``), a signal scenario that holds an
``AwaitClock`` where its layout and frame has a stage, since the wait's
event would leave gate 11 a trace an execution, and a positional layout
whose passing cases are all stages. A stage is planned one copy an
execution at ten interior classes (:func:`plan_staged`), never through
:func:`plan_sweep`; its record says ``"stage": true``; and
``proven.STAGED`` names each pin and frame that has one
(:func:`staged_table`).

**The capture family.** ``--family captures`` runs alone, and first after
a game update or a driver change: it lays each rule of
:data:`CAPTURE_RULES` as its sources and lets the game make the water,
and writes ``fixtures/machines/captured/captures.json`` -- a fixture of
the family fixtures' shape in a directory of its own, which
:func:`committed_families` does not list -- then
``heaton_voxel/craft/build/machines/captured.py`` (:func:`compose_captured`),
both read back before either is written. It composes no family fixture
and never ``proven.py``, says they stood as they were, and is not asked
the family fixtures' game and driver before its launch; ``--all`` does
not run it. Every run that compiles a rule of :data:`CAPTURE_RULES` is
refused before any launch unless the capture fixture and
``captured.GAME`` name its game, driver and protocol
(:func:`capture_reader_faults`); gate 6 counts the capture fixture, and
gate 5 holds a rerun capture of one game to its committed trace.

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
    python tools/probe_machines.py --version 26.4 --family captures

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
from game_harness import (BENCH_JAVA, MARGIN, NAMESPACE,  # noqa: E402
                          PROTOCOL, CalibrationCase, CopiesCase)
from generate_block_defaults import game_classpath  # noqa: E402

from heaton_voxel.blocks import AIR_BLOCKS, BlockState  # noqa: E402
from heaton_voxel.craft import contents_facts  # noqa: E402
from heaton_voxel.craft._plan import PlanView, loads_as  # noqa: E402
from heaton_voxel.craft.block_facts import (  # noqa: E402
    block_entity_of, holds_fluid, holds_water)
from heaton_voxel.craft.build.machines import proven  # noqa: E402
from heaton_voxel.craft.build.machines.layout import state_text  # noqa: E402
from heaton_voxel.craft.build.machines.proof import unit_fillings  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FACINGS, FRAMES, NEVER_PLAY, AwaitClock, Biome, Case, Delay, Discard, Drop, Effect,
    Entities, Expect, Follow, Grow, HashClass, Holds, Hurt, Lying, Place, Present, Press,
    Pulse, Put, Raid, Read, Ride, Sample, Scenario, SetTime, Snapshot, Spawn, Stand, Still,
    Structure, Unchanged, Use, UseItem, Wait, WaitUntil, Wake, bucket, compile_cases,
    compile_rig_steps,
    fixture_verdicts, hash_class, layout_block_entities, layout_cells,
    layout_entities, position_hash, rendering_digest, ticker_ordered, verdict_for,
    wire_set_order)
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    _QUARTERS, _SLOT_ONE_TURNER, _TICKER_WHY, _furnace_slot_one, _ranges,
    _residues, _turn_cell, _turn_props)
from heaton_voxel.craft.build.machines.scenario import EXPLOSIVES  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import ENTITY_OPS  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    STAGE_ONLY, STAND_INS, unmet_stand_ins)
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
#: The generated table of captured water, and its path as the word scan
#: names it (W3 of group 12's design).
CAPTURED = os.path.join(REPO_ROOT, "heaton_voxel", "craft", "build", "machines",
                        "captured.py")
CAPTURED_PATH = "heaton_voxel/craft/build/machines/captured.py"

#: The capture family: each rule of :data:`CAPTURE_RULES` laid as its
#: sources alone -- what a player lays -- and the game left to make the
#: water. Vendored in ``fixtures/machines/captured/captures.json``
#: (:func:`capture_fixture_path`), a directory of its own that
#: :func:`committed_families` does not list, so no capture is a verdict
#: and none reaches ``proven.py``; and from it :data:`CAPTURED`. Run by
#: ``--family captures`` alone, never by ``--all``.
CAPTURES = "captures"
#: ``(module, class)`` of every rule whose cells hold captured water,
#: imported by module when asked and never through the catalog, so the
#: family runs before the rules' catalog entries can build. Each class's
#: ``captures()`` gives ``(id, sources circuit, scenario, expect)``.
CAPTURE_RULES = (("streams", "ItemStream"), ("bubbles", "BubbleLift"),
                 ("cooker", "ChickenCooker"), ("grinder", "SpawnerGrinder"),
                 ("ironfarm", "IronFarm"), ("goldfarm", "PortalGoldFarm"))
#: The snapshot a capture's scenario takes once its first wake has
#: settled the water: what gate 10 reads and the table is made of.
CAPTURE_SNAPSHOT = "settled"
#: The families whose cases drop an item and are still held to one trace
#: (:func:`deterministic_required`): every judged case of group 12's
#: development runs left one. A family whose case leaves two comes out of
#: this set and is judged on its assertions, as every dropping family
#: before it.
ONE_TRACE_DROPS = frozenset({"streams", "bubbles"})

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
#: What a launch's bound grows by for each serial tick (:func:`launch_bound`):
#: a case that reads the clock (``Scenario.clock``) runs its executions one at
#: a time, the driver handing the turn on as each ends, so its ticks add up
#: rather than overlap. 0.05 s is a server held to 20 ticks a second; the
#: spike measured 470 to 4,100 ticks a second (2026-12-11), so this is an
#: allowance, never an estimate.
LAUNCH_SECONDS_PER_SERIAL_TICK = 0.05
#: The most mock players a batch stands by its cases' ``Stand`` steps, one a
#: copy (DESIGN 2.2). Each is a player in the batch's level, which every
#: monster without ``PersistenceRequired`` in that level is despawned by
#: (``Mob.checkDespawn``), and a batch's cases all stand one or none.
PLAYERS_PER_BATCH = 16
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
#: The entity types of ``MobCategory.MONSTER`` in 26.4, read off the jar
#: (javap of ``EntityTypes.<clinit>``, each ``EntityType.Builder.of`` with
#: the ``EntityTypeIds`` key it is registered under, 2026-12-13): 46 of the
#: game's 163 types. ``Mob.checkDespawn`` removes one of these that is not
#: persistent at once where the nearest player in its level stands more than
#: 128 off (DESIGN 1.3), so a case that stands no player may not keep one in
#: its layout without ``PersistenceRequired`` (:func:`runnable_faults`).
MONSTERS = frozenset("minecraft:" + name for name in (
    "blaze", "bogged", "breeze", "camel_husk", "cave_spider", "creaking", "creeper",
    "drowned", "elder_guardian", "ender_dragon", "enderman", "endermite", "evoker",
    "frostbite", "ghast", "giant", "guardian", "hoglin", "husk", "illusioner",
    "magma_cube", "parched", "phantom", "piglin", "piglin_brute", "pillager",
    "ravager", "shulker", "silverfish", "skeleton", "slime", "spider", "stray",
    "sulfur_cube", "vex", "vindicator", "warden", "witch", "wither",
    "wither_skeleton", "zoglin", "zombie", "zombie_horse", "zombie_nautilus",
    "zombie_villager", "zombified_piglin"))
#: The block an explosive case's layout shells itself in, every cell of its
#: box's six faces (the owner's "behind obsidian", 2026-12-11).
_OBSIDIAN = "minecraft:obsidian"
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
    #: ``"assertion"``, ``"stimulus"``, ``"wake"``, ``"unchanged"``,
    #: ``"still"`` (a :class:`Still` timed out, which names no cell),
    #: ``"pinned"`` (what :data:`BENCH_PINS` holds, read without a cell) or
    #: ``"containment"`` (gate 9's trip, in ``asked``: :func:`copy_trips`).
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
    #: What gate 9 read over every copy, ``{"trips": [...], "swept":
    #: {...}}`` (:meth:`_Judge.containment`), or None where no copy swept
    #: or tripped: a record's ``containment``.
    containment: dict | None = None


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

#: Each compiled case a rule declares a stage (``stages()``), by case id:
#: the steps its rule says its mobs stand for, in the scenario's local
#: cells, ``()`` where it stands for nothing (:func:`is_stage`). A case id
#: not here is a signal case, as every committed case is.
_STAGES: dict = {}

#: Each capture case's rule and tiles, ``(class name, Tiles or None)``,
#: by case id: its class of :data:`CAPTURE_RULES` and the unturned sources
#: circuit's own tiles, what gate 10 tiles a first capture by
#: (:func:`capture_faults`).
_CAPTURE: dict = {}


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
                   flights=(), stage=None) -> None:
    """What both compile paths keep of a case they made, by its id: where
    its local ``(0, 0, 0)`` stands, and its casing class digests, declared
    strokes, tiling and declared flights (turned as the case runs), and
    the stand-ins of a declared stage, or none of them. A case id names no
    casing, stroke, tiling, flight or stage, so the
    last compile of an id, by either path, is the one its entries are of: a
    layout compiled after a circuit of the same id carries none of the
    circuit's."""
    _LOCAL_ORIGINS[case.id] = origin
    _CAPTURE.pop(case.id, None)
    _CASING.pop(case.id, None)
    _STROKES.pop(case.id, None)
    _TILING.pop(case.id, None)
    _FLIGHTS.pop(case.id, None)
    _STAGES.pop(case.id, None)
    if stage is not None:
        _STAGES[case.id] = tuple(stage)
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


def _stages_given(rule, stages, scenarios) -> dict:
    """``stages`` -- ``{scenario name: (stand-in steps, ...)}``, a rule's
    ``stages()`` -- as ``{name: tuple}``, ``{}`` for None. Raises
    :class:`NBTError` naming the rule for one that is no mapping, a name
    that is none of ``scenarios``', and a stand-in that is no step of
    ``scenario.STAND_INS``."""
    if stages is None:
        return {}
    if not isinstance(stages, Mapping):
        raise NBTError(f"rule {rule}: its stages are {{scenario name: (the steps "
                       f"its mobs stand for, ...)}}, not {stages!r}")
    names = [scenario.name for scenario in scenarios
             if isinstance(scenario, Scenario)]
    found = {}
    for name, stand_ins in stages.items():
        if name not in names:
            raise NBTError(f"rule {rule}: it declares the stage {name!r}, which is "
                           f"no scenario of it (its scenarios are "
                           f"{', '.join(names) or 'none'})")
        if isinstance(stand_ins, (str, bytes)) or not isinstance(stand_ins, (tuple, list)):
            raise NBTError(f"rule {rule}: the stage {name!r} stands for a tuple of "
                           f"steps, not {stand_ins!r}")
        for step in stand_ins:
            if not isinstance(step, STAND_INS):
                raise NBTError(f"rule {rule}: the stage {name!r} stands for "
                               f"{step!r}, and a stand-in is a "
                               f"{', '.join(k.__name__ for k in STAND_INS)}")
        found[name] = tuple(stand_ins)
    return found


def is_stage(case) -> bool:
    """Whether ``case`` is of a scenario its rule declares a stage
    (``compile_circuit_cases(..., stages=)``)."""
    return case.id in _STAGES


def compile_circuit_cases(rule, family, circuit, scenarios, *, expect,
                          frames=FRAMES, data_version=None, stages=None) -> tuple:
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
    its ``faults`` kept; at a DataVersion it read, as it came.

    ``stages`` -- ``{scenario name: (stand-in steps, ...)}``, a rule's
    ``stages()``, each name one of ``scenarios`` and each stand-in a step
    of ``scenario.STAND_INS`` in the scenario's local cells -- marks the
    cases of those scenarios as stages (:func:`is_stage`), each keeping its
    stand-ins for :func:`stage_faults`; None, the default, marks none."""
    if isinstance(scenarios, Scenario):
        scenarios = (scenarios,)
    scenarios = tuple(scenarios)
    if not scenarios:
        raise NBTError(f"rule {rule}: a case needs a scenario, and none is given")
    declared = _stages_given(rule, stages, scenarios)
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
                           turned, declared.get(scenario.name))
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
    its order: ``build()`` compiles the rule's cases at ``data_version``.
    The committed twelve come first, then ``tools/bench_cases.py``'s
    (:func:`bench_cases.builds`, never its held rows)."""
    import bench_cases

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
        *bench_cases.builds(data_version, plain),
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
      side, where nothing ticks, must fail;
    * then the driver's own cases, ``tools/bench_cases.py``'s
      (:func:`bench_cases.builds`): entities, players, mobs, growth to a
      state, windows and containment, each facing south and each rule
      with its twin, as that module's docstrings say; the rows it holds
      back (``bench_cases.HELD``) are not built.

    A case holding a block entity is built only at a DataVersion
    ``tools/probe_contents.py`` read the game's block entities at
    (``contents_facts.PROBED_VERSIONS``), and one holding an entity only at
    one it read the game's entities at (``contents_facts.ENTITY_VERSIONS``);
    at any other, those cases are refused, each named, with the probe to
    run first, and nothing is returned. Raises :class:`~heaton_voxel.craft.errors.Refused` so. The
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
        raise Refused(f"the bench's cases {listed} hold block entities or entities, and "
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
    :class:`NBTError` naming it: only the entries asked for are imported.

    Where a sample instance declares stages (its ``stages()``), each case
    of a scenario it names, among the cases that must pass, is marked a
    stage (``compile_circuit_cases(..., stages=)``); a twin's scenario is
    no stage whatever its name. A declared stage that names no scenario of
    a passing case of the instance raises :class:`NBTError` naming the
    entry."""
    catalog = _module("catalog")
    if catalog is None:
        print("no catalog yet: heaton_voxel.craft.build.machines.catalog is not there")
        return ()
    cases = []
    for entry in (catalog.RULES if entries is None else entries):
        for instance in catalog.samples(entry):
            declared = _declared_stages(entry, instance)
            named = set()
            for rule, circuit, scenarios, expect in instance.cases():
                if isinstance(scenarios, Scenario):
                    scenarios = (scenarios,)
                scenarios = tuple(scenarios)
                own = {}
                if expect == "pass":
                    here = {getattr(s, "name", None) for s in scenarios}
                    own = {name: stand_ins for name, stand_ins in declared.items()
                           if name in here}
                    named |= set(own)
                cases += compile_circuit_cases(rule, entry.family, circuit, scenarios,
                                               expect=expect, data_version=data_version,
                                               stages=own or None)
            missing = sorted(set(declared) - named)
            if missing:
                raise NBTError(f"{entry.rule}: its stages() declares "
                               f"{', '.join(missing)}, which is no scenario of a "
                               f"case of it that must pass")
    return tuple(cases)


def _declared_stages(entry, instance) -> dict:
    """``instance.stages()`` where the rule has one, else ``{}``: the
    stages a sample instance declares, ``{scenario name: (stand-in steps,
    ...)}``. Read off the instance, never derived from its steps. Raises
    :class:`NBTError` naming the entry for one that is no mapping."""
    method = getattr(instance, "stages", None)
    if method is None:
        return {}
    found = method()
    if not isinstance(found, Mapping):
        raise NBTError(f"{entry.rule}: its stages() gives {{scenario name: (the "
                       f"steps its mobs stand for, ...)}}, not {found!r}")
    return dict(found)


def capture_cases(data_version=None) -> tuple:
    """The family ``captures``: for each ``(module, class)`` of
    :data:`CAPTURE_RULES`, every ``(id, sources circuit, scenarios,
    expect)`` of the class's ``captures()`` -- a classmethod, since no
    catalog sample builds the instance -- in all eight frames, family
    :data:`CAPTURES`, built at ``data_version`` (the running game's). A
    sources circuit is the rule's with its captured water left out, so it
    names no captured state and builds with any table, the empty one
    included. A module that is not there yet is said and passed over;
    one whose class is not there, or whose ``captures`` asks an instance,
    raises :class:`NBTError` naming it. Each case keeps its class name and
    the unturned circuit's tiles (``_CAPTURE``) for gate 10."""
    cases = []
    for module_name, class_name in CAPTURE_RULES:
        module = _module(module_name)
        if module is None:
            print(f"no {class_name} yet: heaton_voxel.craft.build.machines."
                  f"{module_name} is not there")
            continue
        rule = getattr(module, class_name, None)
        if rule is None:
            raise NBTError(f"{CAPTURES}: heaton_voxel.craft.build.machines."
                           f"{module_name} has no {class_name}")
        try:
            captures = tuple(rule.captures())
        except TypeError as error:
            raise NBTError(f"{CAPTURES}: {class_name}.captures() is asked of the "
                           f"class, and a classmethod: {error}") from None
        for capture in captures:
            try:
                name, circuit, scenarios, expect = capture
            except (TypeError, ValueError):
                raise NBTError(f"{CAPTURES}: {class_name}.captures() gives (id, "
                               f"circuit, scenario, expect), not {capture!r}") from None
            built = compile_circuit_cases(name, CAPTURES, circuit, scenarios,
                                          expect=expect, data_version=data_version)
            for case in built:
                _CAPTURE[case.id] = (class_name, getattr(circuit, "tiles", None))
            cases += built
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


def _whole_id(value) -> str:
    """An entity's or a block's id as the game reads it: one with no
    namespace is minecraft's."""
    text = str(value)
    return text if ":" in text else "minecraft:" + text


def _entity_tree(tag):
    """``tag`` and every entity riding it, at any depth, in order: what
    ``loadEntityRecursive`` makes of one stored entity."""
    found = [tag]
    riders = tag.get("Passengers") if isinstance(tag, Mapping) else None
    for rider in riders or ():
        if isinstance(rider, Mapping):
            found.extend(_entity_tree(rider))
    return found


def explosive_faults(case) -> list:
    """What of ``case`` explodes (``scenario.EXPLOSIVES``, the driver's three
    lists): each block of its layout of an explosive block, each entity of
    its layout of an explosive type, riders among them, and each step that
    spawns, places or uses one, by name. The driver's ``checkTemplate``
    refuses the first two only under ``"explosive": true`` -- it runs nothing
    for an input that names no plan field (DESIGN 1.1, rule 2) -- so this is
    where an unplanned charge is refused, before any launch."""
    found = []
    for cell, state in sorted(layout_cells(case.layout).items(), key=lambda item: item[0]):
        if loads_as(state).name in EXPLOSIVES["blocks"]:
            found.append(f"{loads_as(state).name} at {cell}")
    for index, tag in enumerate(layout_entities(case.layout)):
        for entity in _entity_tree(tag):
            kind = _whole_id(entity.get("id", "")) if isinstance(entity, Mapping) else ""
            if kind in EXPLOSIVES["types"]:
                found.append(f"{kind} (entity {index} of the layout)")
    for index, step in enumerate(case.scenario.steps):
        made = None
        if isinstance(step, Spawn):
            made = next((kind for kind in step.riders() if kind in EXPLOSIVES["types"]),
                        None)
        elif isinstance(step, Place) and step.block in EXPLOSIVES["blocks"]:
            made = step.block
        elif isinstance(step, UseItem) and step.item in EXPLOSIVES["items"]:
            made = step.item
        if made is not None:
            found.append(f"{made} (step {index})")
    return found


def unshelled(layout):
    """The first cell, in ``(y, z, x)`` order, of the six faces of
    ``layout``'s box that is no obsidian, or None where every one is: an
    explosive case is walled in obsidian on all six sides of its box (the
    owner's "behind obsidian"), so nothing its charge does reaches past it."""
    width, height, length = layout.size
    cells = layout_cells(layout)
    for y in range(height):
        for z in range(length):
            for x in range(width):
                if 0 < x < width - 1 and 0 < y < height - 1 and 0 < z < length - 1:
                    continue
                state = cells.get((x, y, z))
                if state is None or loads_as(state).name != _OBSIDIAN:
                    return (x, y, z)
    return None


def _strictly_inside(cell, size) -> bool:
    """Whether ``cell`` lies inside a box of ``size`` and on none of its six
    faces: ``1 .. size - 2`` on every axis."""
    return all(1 <= value <= length - 2 for value, length in zip(cell, size))


def charges_outside(case) -> list:
    """What of an explosive ``case``'s charge stands outside its shell, by
    name: each explosive entity of its layout (riders among them) whose
    ``Pos`` falls in no cell strictly inside the box, and each step that
    spawns, places or uses an explosive (:data:`EXPLOSIVES`) at a cell not
    strictly inside it -- past the box within the plan's reach, or on a
    face, where it would take the obsidian's place. :func:`unshelled` holds
    the faces to obsidian; this holds the charge behind them, which is the
    owner's condition. A step whose cell is still a port's name is left to
    :func:`protocol_steps`, which refuses it."""
    size = case.layout.size
    found = []
    for index, tag in enumerate(layout_entities(case.layout)):
        for entity in _entity_tree(tag):
            if not isinstance(entity, Mapping):
                continue
            kind = _whole_id(entity.get("id", ""))
            if kind not in EXPLOSIVES["types"]:
                continue
            pos = entity.get("Pos")
            try:
                cell = tuple(math.floor(float(value)) for value in pos)
            except (TypeError, ValueError):
                cell = None
            if cell is None or len(cell) != 3 or not _strictly_inside(cell, size):
                found.append(f"{kind} (entity {index} of the layout) at {pos}")
    for index, step in enumerate(case.scenario.steps):
        made = None
        if isinstance(step, Spawn):
            made = next((kind for kind in step.riders() if kind in EXPLOSIVES["types"]),
                        None)
        elif isinstance(step, Place) and step.block in EXPLOSIVES["blocks"]:
            made = step.block
        elif isinstance(step, UseItem) and step.item in EXPLOSIVES["items"]:
            made = step.item
        if made is None or not isinstance(step.at, tuple):
            continue
        if not _strictly_inside(step.at, size):
            found.append(f"{made} (step {index}) at {step.at}")
    return found


def loose_monsters(layout) -> list:
    """The monsters (:data:`MONSTERS`) ``layout`` stores without
    ``PersistenceRequired``, riders among them, as ``(index, type)``: the
    entity of the layout each stands in or rides, and its type. The game
    discards each at once where a player stands anywhere in its level more
    than 128 off (``Mob.checkDespawn``, DESIGN 1.3)."""
    found = []
    for index, tag in enumerate(layout_entities(layout)):
        for entity in _entity_tree(tag):
            if not isinstance(entity, Mapping):
                continue
            kind = _whole_id(entity.get("id", ""))
            if kind in MONSTERS and not entity.get("PersistenceRequired"):
                found.append((index, kind))
    return found


def _whole_number(value) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) else 0


def serial_ticks(scenario) -> int:
    """The most game ticks one execution of ``scenario`` can take: the sum,
    over its steps, of each step's longest wait -- a ``Wait``'s or a
    ``Pulse``'s, ``Grow``'s, ``Sample``'s and ``Follow``'s ``ticks``, a
    window or a timeout (``within``, ``timeout``), a ``Delay``'s ``ticks``
    and ``timeout`` together, and a ``Wake``'s ``settle``. An ``Effect``'s
    ``ticks`` is how long the effect lasts, which no step waits. What a case
    that reads the clock (``Scenario.clock``) adds to its launch for each of
    its executions, which take turns (DESIGN 2.4)."""
    total = 0
    for step in scenario.steps:
        if isinstance(step, Effect):
            continue
        if isinstance(step, Delay):
            total += _whole_number(step.ticks) + _whole_number(step.timeout)
            continue
        total += max(_whole_number(getattr(step, name, 0))
                     for name in ("ticks", "timeout", "within", "settle"))
    return total


def runnable_faults(case, data_version: int, *, repeats: int = REPEATS) -> list:
    """Why the protocol cannot run ``case`` as it stands, before any launch:
    a layout at another DataVersion than the game's (every case this tool
    builds is at the running game's, so only a layout brought in from
    elsewhere is); an entity no contents value reads (:func:`_entity_fault`),
    naming the phase that brings it; and outside ``bench`` hoppers acting on
    one container in the order the game ticks block entities, which a world
    sets as it loads a chunk and no hash class covers
    (``scenario.ticker_ordered``), or a wet sponge brought to a furnace a
    hopper reaches slot 1 of (:func:`_sponge_over_bucket`), so that only
    the bench runs such a layout. A piston is run in any family.

    And what format 5's plan asks (DESIGN 2.4): an explosive block, entity
    or step (:func:`explosive_faults`) in a case whose plan is not
    ``explosive``; an ``explosive`` case whose layout is not walled in
    obsidian on all six faces of its box (:func:`unshelled`), or whose
    charge stands outside that shell (:func:`charges_outside`); a case that
    stands no player whose layout stores a monster without
    ``PersistenceRequired`` (:func:`loose_monsters`), the one mob a later
    change to the batching would quietly remove; and a case that reads the
    clock whose executions, taking turns, would wait more than half the
    runner's own timeout (``game_harness.TOKEN_MAX_TICKS``): its
    :func:`serial_ticks` times ``repeats``, the executions of one launch."""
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
        protocol_steps(case.scenario, size=layout.size)
    except NBTError as error:
        faults.append(f"{what}: {error}")
    scenario = case.scenario
    plan = scenario.plan
    if not plan.explosive:
        for found in explosive_faults(case):
            faults.append(f"{what}: it holds an explosive, {found}, and its plan is not "
                          f"explosive: give its scenario Plan(explosive=True), and wall "
                          f"its box in obsidian")
    else:
        if unshelled(layout) is not None:
            faults.append(f"{what}: its plan is explosive, and its layout is not walled "
                          f"in obsidian on all six faces of its box: {unshelled(layout)} "
                          f"is no obsidian")
        for found in charges_outside(case):
            faults.append(f"{what}: its plan is explosive, and its charge {found} is not "
                          f"behind its obsidian: every charge stands strictly inside "
                          f"the box, off its faces")
    if not scenario.players:
        for index, kind in loose_monsters(layout):
            faults.append(f"{what}: its layout stores a {kind} (entity {index}) without "
                          f"PersistenceRequired and the case stands no player: a player "
                          f"anywhere in its level would despawn it at once, so store it "
                          f"PersistenceRequired:1b")
    if scenario.clock:
        ticks = serial_ticks(scenario)
        bound = game_harness.TOKEN_MAX_TICKS // 2
        if ticks * repeats > bound:
            faults.append(f"{what}: it reads the clock, so its {repeats} executions take "
                          f"turns, and their steps may take {ticks} ticks each, "
                          f"{ticks * repeats} in all, more than {bound}, half the "
                          f"runner's own timeout every waiting execution counts against")
    return faults


def _words(names) -> str:
    """Names in words: ``a``, ``a and b``, ``a, b and c``."""
    names = list(names)
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


def stage_faults(cases) -> list:
    """What a run refuses before any launch of ``cases`` for its declared
    stages (:func:`is_stage`), each by name: a stage whose scenario plans no
    entities (``Scenario.entities``), since one with none is a signal
    scenario, to be run at every class; a stage of a layout that is not
    positional, which runs one copy an execution already; a scenario of a
    positional layout that is no stage and holds a step of
    ``scenario.STAGE_ONLY`` -- a ``Spawn``, a ``Stand``, a ``Raid`` or a
    ``Structure``, none of which a row of copies at every class can carry,
    and none of which a committed positional case holds; a stage's declared
    stand-in, or a ``Put``, ``Place``, ``Use``, ``Press`` or ``Pulse`` of
    its own, that no step of a signal scenario of the same layout and frame
    matches (``scenario.unmet_stand_ins``: a ``Put`` by its cell and item,
    a ``Place`` by its cell and state, the others by cell, count and slot
    ignored); a signal scenario that holds an ``AwaitClock``, where its
    layout and frame has a stage: the wait's event writes the clock and the
    game time into the trace, so that no two executions leave the same one,
    which gate 11 (:func:`gate11_faults`) would refuse only once every
    launch had run -- a stage may hold one, being held to no one trace, and
    so may any scenario of a layout with no stage; and a positional layout and frame
    whose cases that must pass are all stages, which would leave its verdict
    no class it ran at. Each stage is held to the signal scenarios among
    ``cases``: a run compiles a rule's every scenario at each frame it runs.
    ``[]`` where no case is a stage and no positional scenario holds a step
    of ``STAGE_ONLY``, and for every committed case."""
    cases = list(cases)
    faults = []
    groups: dict = {}
    for case in cases:
        groups.setdefault((case.pin, case.facing, case.mirrored), []).append(case)
    for case in cases:
        what = f"{_what(case)} {case.local.name}"
        if is_stage(case):
            if not case.positional:
                faults.append(f"{what}: its rule declares it a stage, and its layout "
                              f"holds no dust or piston: such a layout runs one copy "
                              f"an execution already, so it declares no stage")
            if not case.scenario.entities:
                faults.append(f"{what}: its rule declares it a stage, and it plans no "
                              f"entities: a stage stands in for what no copy at every "
                              f"class can carry, and one with no entity is a signal "
                              f"scenario, to be run at every class")
        elif case.positional:
            held = sorted({type(step).__name__ for step in case.scenario.steps
                           if isinstance(step, STAGE_ONLY)})
            if held:
                faults.append(f"{what}: a scenario of a layout holding dust or a "
                              f"piston holds a {_words(held)}, which no row of "
                              f"copies at every class can carry, and its rule "
                              f"declares it no stage: declare it in the rule's "
                              f"stages(), with what its mobs stand for")
    for (pin, facing, mirrored), members in groups.items():
        signals = [c.local for c in members if not is_stage(c)]
        for case in members:
            if not is_stage(case):
                continue
            for words in unmet_stand_ins(case.local, _STAGES[case.id], signals):
                faults.append(f"{_what(case)} {case.local.name}: the stage stands for "
                              f"{words}, which no signal scenario of its layout at "
                              f"this frame holds, so nothing run at every class "
                              f"stands in for it")
        if any(is_stage(c) for c in members):
            for case in members:
                if is_stage(case) or not any(isinstance(step, AwaitClock)
                                             for step in case.scenario.steps):
                    continue
                faults.append(f"{_what(case)} {case.local.name}: a signal scenario of "
                              f"a staged frame holds an AwaitClock, whose event writes "
                              f"the clock and the game time into the trace, which no "
                              f"two executions share, and gate 11 holds this case to "
                              f"one trace: wait in ticks here, or await the clock in "
                              f"a stage. To have it stand alone in its batch, its "
                              f"executions in turn, give it Plan(environment="
                              f"'turning')")
        passing = [c for c in members if c.expect == "pass" and c.positional]
        if passing and all(is_stage(c) for c in passing):
            faults.append(f"{_what(passing[0])}: every scenario of its layout at this "
                          f"frame that must pass is a stage "
                          f"({_words(sorted(c.local.name for c in passing))}), and a "
                          f"verdict takes its classes and seams from the scenarios "
                          f"that are no stage")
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
    width, height, length = case.layout_size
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
    the seam rows fall turns on ``base``.

    A positional case whose scenario reaches past its box (``plan.reach``)
    or stands a player (a ``Stand``) is refused: no row of sixteen copies
    survives a reach, and a player a copy, sixteen a row, is past what a
    batch stands (:data:`PLAYERS_PER_BATCH`). No positional case needs
    either yet (DESIGN 2.4)."""
    if case.positional and (case.scenario.plan.reach or case.scenario.players):
        why = (f"reaches {case.scenario.plan.reach} past its box"
               if case.scenario.plan.reach else "stands a player")
        raise NBTError(f"{_what(case)}: a positional case's scenario {why}, and its "
                       f"copies stand sixteen a row at every hash class: run it as "
                       f"one copy an execution, or keep its steps in its box")
    sd = _structure_size(case)[2]
    x0, y0, z0 = base
    pitch = _pitch(case)
    seamed = []
    interior, z, sweepable = _interior_copies(case, x0, y0, z0, pitch)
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
    return _swept(case, tuple(interior) + tuple(seamed) + tuple(named), pitch,
                  sweepable)


def _pitch(case) -> int:
    """How far apart in x a row's copies stand: the structure's width and a
    gap, made odd so the low nibble takes all sixteen values."""
    pitch = _structure_size(case)[0] + 1
    return pitch + 1 if pitch % 2 == 0 else pitch


def _swept(case, copies, pitch, sweepable) -> Sweep:
    """The :class:`Sweep` of ``copies``, each held to its label: a ``c``
    copy at an interior site, any other at a seamed one."""
    sw, _, sd = _structure_size(case)
    for copy in copies:
        interior_now = copy.hash_class.interior
        if interior_now != copy.label.startswith("c"):
            raise NBTError(f"{case.rule}: the plan put {copy.label} at "
                           f"{copy.reference}, which is {copy.hash_class}")
    xs = [copy.at[0] for copy in copies]
    zs = [copy.at[2] for copy in copies]
    return Sweep(tuple(case.size), pitch, copies, max(xs) + sw - min(xs),
                 max(zs) + sd - min(zs), sweepable)


def _interior_copies(case, x0, y0, z0, pitch) -> tuple:
    """``(interior, z, sweepable)``: a copy at each of the 256 interior
    classes the case's size has a site of, from row ``z0`` on, labeled
    ``c<class>`` -- sixteen rows of sixteen ``pitch`` apart, or a row a
    class for a layout too wide in hash for a row of sixteen -- the next
    free row, and whether any interior placement exists at this size."""
    width, height, depth = case.size
    sd = _structure_size(case)[2]
    reach = width + 31 * height + 961 * depth
    interior = []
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
    return interior, z, sweepable


def plan_staged(case, base) -> Sweep:
    """Where one execution may stand a declared stage's copy, before its
    shift: a copy at each interior class, as :func:`plan_sweep` stands a
    positional case's, and no seam, of which :func:`plan_launch` stands one
    an execution (:func:`_one_copy`, ten classes over ten executions), as
    a layout with no dust is stood. :func:`plan_sweep`, which refuses a
    positional case's player or reach -- a row of sixteen standing at once
    -- is never asked of it: one copy an execution stands alone. Raises
    :class:`NBTError` for a case that is no stage, and for one whose size
    has no interior site."""
    if not is_stage(case):
        raise NBTError(f"{_what(case)}: plan_staged plans a declared stage, and "
                       f"{case.local.name} is none")
    x0, y0, z0 = base
    pitch = _pitch(case)
    interior, _, sweepable = _interior_copies(case, x0, y0, z0, pitch)
    if not interior:
        raise NBTError(f"{_what(case)}: the stage {case.local.name} stands at "
                       f"interior classes, and no site of this size is interior")
    interior.sort(key=lambda copy: copy.hash_class.index)
    return _swept(case, tuple(interior), pitch, sweepable)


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


def _box_chunks(copy: Copy, size, reach: int = 0) -> set:
    """The chunks under ``copy``'s structure box of ``size``, grown by
    ``reach`` each way: what the driver forces for it (``Copy.chunks``, and
    under a plan's ``reach`` its ``reachChunks``)."""
    x0, _, z0 = copy.at
    x1, z1 = x0 + size[0] - 1, z0 + size[2] - 1
    x0, z0, x1, z1 = x0 - reach, z0 - reach, x1 + reach, z1 + reach
    return {(cx, cz) for cx in range(x0 >> 4, (x1 >> 4) + 1)
            for cz in range(z0 >> 4, (z1 >> 4) + 1)}


def _claim(copy: Copy, size, reach: int) -> tuple:
    """``copy``'s claim, ``(x0, y0, z0, x1, y1, z1)``: its structure box
    grown by ``reach`` each way and up and ``min(reach, 4)`` down, as the
    driver's ``reachBox`` is."""
    x0, y0, z0 = copy.at
    return (x0 - reach, y0 - min(reach, 4), z0 - reach, x0 + size[0] - 1 + reach,
            y0 + size[1] - 1 + reach, z0 + size[2] - 1 + reach)


def _claims_meet(first, second) -> bool:
    return all(first[axis] <= second[axis + 3] and second[axis] <= first[axis + 3]
               for axis in range(3))


def _meeting_claims(case, copies, size, reach: int) -> None:
    """Refuse, naming both, two of ``copies`` (every copy ``case`` stands in
    one launch, each execution's shifted) whose claims meet: a reach is
    the copy's alone, and an entity one copy keyed would be counted, swept
    or found escaped by the other."""
    claims = [(copy, _claim(copy, size, reach)) for copy in copies]
    for i, (one, first) in enumerate(claims):
        for other, second in claims[i + 1:]:
            if _claims_meet(first, second):
                raise NBTError(f"{_what(case)}: the claims of its copies {one.label} at "
                               f"{one.at} and {other.label} at {other.at} meet, each "
                               f"its box and {reach} past it: they would count, sweep "
                               f"and find escaped each other's entities")


def _crossing_claims(placed) -> None:
    """Refuse, naming both cases and both copies, a claim of a case that
    reaches past its box meeting a claim of another case of the launch, in
    any repeat. ``placed`` is ``(case, size, reach, copies)`` for each case,
    ``copies`` every copy it stands in the launch, each execution's
    shifted. Regions are spaced by their claims and the stride clears the
    widest reach, so the planner meets none; this stands guard where a
    layout of one shape beside a reach of another would. A case that
    reaches nowhere is compared only with one that does, and every case of
    a launch with no reach, every committed one, is compared with none."""
    boxes = []
    for case, size, reach, copies in placed:
        claims = [(copy, _claim(copy, size, reach)) for copy in copies]
        bound = None
        if claims:
            bound = tuple(min(claim[axis] for _, claim in claims) for axis in range(3)) + \
                tuple(max(claim[axis + 3] for _, claim in claims) for axis in range(3))
        boxes.append((case, reach, claims, bound))
    for i, (case, reach, claims, bound) in enumerate(boxes):
        if not reach or bound is None:
            continue
        for j, (other, other_reach, other_claims, other_bound) in enumerate(boxes):
            if j == i or other_bound is None or (other_reach and j < i):
                continue
            if not _claims_meet(bound, other_bound):
                continue
            for copy, first in claims:
                if not _claims_meet(first, other_bound):
                    continue
                for theirs, second in other_claims:
                    if _claims_meet(first, second):
                        raise NBTError(
                            f"{_what(case)}: the claim of its copy {copy.label} at "
                            f"{copy.at}, its box and {reach} past it, meets the claim "
                            f"of {_what(other)}'s copy {theirs.label} at {theirs.at}, "
                            f"its box and {other_reach} past it: they would count, "
                            f"sweep and find escaped each other's entities")


def _shared_forced(placed) -> None:
    """Refuse, naming both, a copy of a case that reaches past its box
    whose forced chunks (:func:`_box_chunks` under its reach: whole chunks,
    so wider than its claim) take in a chunk another copy of the launch
    forces, in any repeat. ``placed`` is :func:`_crossing_claims`'.

    The driver's end sweep takes what stands in a reach copy's forced
    chunks outside its claim as that copy's strays (:func:`strays_of`), so
    those chunks must be its alone: another copy's entities there would
    trip it. Regions are spaced ``CASE_GAP`` apart and the stride clears
    two chunks more than the widest reach, so the planner shares none;
    this stands guard. A launch with no reach, every committed one, asks
    nothing, and two copies that reach nowhere may share a chunk, as they
    always have."""
    if not any(reach for _, _, reach, _ in placed):
        return

    def refuse(case, copy, reach, other, chunk):
        theirs, them, their_reach = other
        raise NBTError(
            f"{_what(case)}: its copy {copy.label} at {copy.at}, reaching {reach} past "
            f"its box, and {_what(theirs)}'s copy {them.label} at {them.at}, reaching "
            f"{their_reach}, both force chunk {chunk}: the end sweep takes what "
            f"stands in a reaching copy's forced chunks outside its claim as its own "
            f"strays")

    # The reaching copies first, each chunk to the copy that forces it; then
    # every other copy's chunks looked up in them, a copy wholly clear of
    # their bounds passed over without its chunks.
    owner: dict = {}
    for case, size, reach, copies in placed:
        if not reach:
            continue
        for copy in copies:
            for chunk in sorted(_box_chunks(copy, size, reach)):
                if chunk in owner:
                    refuse(case, copy, reach, owner[chunk], chunk)
            for chunk in _box_chunks(copy, size, reach):
                owner[chunk] = (case, copy, reach)
    if not owner:
        return
    xs = [cx for cx, _ in owner]
    zs = [cz for _, cz in owner]
    low_x, high_x, low_z, high_z = min(xs), max(xs), min(zs), max(zs)
    for case, size, reach, copies in placed:
        if reach:
            continue
        for copy in copies:
            x0, _, z0 = copy.at
            if ((x0 + size[0] - 1) >> 4 < low_x or x0 >> 4 > high_x
                    or (z0 + size[2] - 1) >> 4 < low_z or z0 >> 4 > high_z):
                continue
            for chunk in sorted(_box_chunks(copy, size)):
                if chunk in owner:
                    other = owner[chunk]
                    refuse(other[0], other[1], other[2], (case, copy, 0), chunk)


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
    ``p * STRIDE`` (doubled until a step exceeds the deepest region and
    twice the widest reach of the launch). A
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
    always was. A declared stage (:func:`is_stage`) is planned by
    :func:`plan_staged`, never :func:`plan_sweep`, and stands one copy an
    execution as a layout with no dust does, at class ``(37 p + 11) mod
    256``: ten interior classes over ten executions, no seam, and no
    residue, which is refused for one; and its seams set no later
    scenario's. Players stand per ``reach`` (:func:`_stands`;
    None stands one every chunk, R = 0). Cases go into numbered
    environments, a new one when the next case would take a batch past
    ``50 // repeats`` cases, :data:`CHUNKS_PER_BATCH` chunks or half the
    tick budget, and a case that sets the clock alone, the cases that set
    none batched first, each in its order (their regions stay in case
    order, so no copy moves). A batch is one environment and one dimension,
    the scenario plan's, named by :func:`batch_environment`; a case in the
    overworld names no dimension (``CopiesCase(dimension=None)``), since
    the harness refuses the overworld named. Raises :class:`NBTError`, naming the case,
    for an execution that would stand no copy, a row no player stand
    within ``reach`` covers, and a residue that is none a seamed site of
    the case's size has.

    Format 5's plan (DESIGN 2.2, 2.4): a case's region is its claim, its
    boxes grown by its ``reach``, so ``CASE_GAP`` is measured between claims
    and two copies whose claims meet, of one case or of two, are refused by
    name (:func:`_meeting_claims`, :func:`_crossing_claims`); the chunks
    under each copy's reach are counted with its own, as the driver
    forces them; the cases that stand a player are batched after those that
    stand none and before those that set the clock, a batch's cases all
    standing one or none, at most :data:`PLAYERS_PER_BATCH` a batch; an
    explosive case and one that fills a biome past its box stand alone in a
    batch, as a case that sets the clock does; and each test is handed its
    scenario's driver plan fields (:func:`driver_plan`), none for a case
    that names none. A list of cases that name no plan is planned exactly
    as it always was.

    ``plan`` holds ``"cases"`` (case id to :class:`Planned`), ``"batches"``
    (environment to case ids), ``"chunks"``, ``"players"`` (those
    ``reach`` stands), ``"stride"``, ``"environments"``, every batch id but
    the bench's own in the overworld to its environment's name, for
    ``game_harness.run``, ``"stood"``, the players the cases' ``Stand``
    steps stand, and ``"serial_ticks"``, the ticks the executions of the
    cases that read the clock may take one after another
    (:func:`launch_bound`)."""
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
        base = (x0, FLOOR + MARGIN + case.reference[1], 0)
        if is_stage(case):
            if _residues_for(residues, case):
                raise NBTError(f"{_what(case)}: the stage {case.local.name} stands "
                               f"at interior classes alone, one copy an execution, "
                               f"and a residue is named for it")
            sweep = plan_staged(case, base)
        else:
            sweep = plan_sweep(case, base, seams=seams,
                               residues=_residues_for(residues, case),
                               seamed_at=first_seams.get(key) if case.positional else None)
        if case.positional and not is_stage(case) and key not in first_seams:
            first_seams[key] = tuple(copy.hash_class.residue for copy in sweep.copies
                                     if not copy.hash_class.interior
                                     and not _at_named_residue(copy))
        sweeps.append(sweep)
        if number + 1 < len(cases):
            # The next region starts CASE_GAP past this one's east edge, each
            # region its claim: its boxes grown by its plan's reach (DESIGN
            # 2.4), which at reach 0, every committed case's, is the boxes.
            right = (max(copy.at[0] for copy in sweep.copies) + sizes[case.id][0] - 1
                     + case.scenario.plan.reach)
            x0 = (right + 1 + CASE_GAP + cases[number + 1].scenario.plan.reach
                  + MARGIN + cases[number + 1].reference[0])
    # A repeat's step in z clears the deepest region with the widest reach
    # of the launch either side of it, since one case's claim in repeat
    # ``p + 1`` must clear every other case's in repeat ``p``, not only its
    # own: at reach 0, every committed case's, it is the deepest region.
    widest = max((case.scenario.plan.reach for case in cases), default=0)
    # And, where anything reaches, two chunks more: a reach forces whole
    # chunks, which the end sweep reads as the copy's alone (_shared_forced).
    depth = max(max(copy.at[2] for copy in sweep.copies) + sizes[case.id][2]
                - min(copy.at[2] for copy in sweep.copies)
                for case, sweep in zip(cases, sweeps)) + 2 * widest if cases else 0
    if widest:
        depth += 32
    scale = 1
    while STRIDE[2] * scale <= depth + 1:
        scale *= 2
    stride = tuple(axis * scale for axis in STRIDE)
    planned = {}
    loads = []
    placed = []
    for case, sweep in zip(cases, sweeps):
        size = sizes[case.id]
        inside = [copy for copy in sweep.copies if copy.hash_class.interior
                  and (classes is None or copy.hash_class.index in classes)]
        seamed = [copy for copy in sweep.copies if not copy.hash_class.interior]
        named = [copy for copy in sweep.copies if _at_named_residue(copy)]
        runs, chunks, copies = [], [], []
        for repeat in range(1, repeats + 1):
            p = repeats * (launch - 1) + (repeat - 1)
            if case.positional and not is_stage(case):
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
            # The chunks under each copy's reach, which the driver forces
            # with its own (DESIGN 1.1): none more at reach 0.
            for copy in moved:
                forced |= _box_chunks(copy, size, case.scenario.plan.reach)
            runs.append({"copies": [{"label": copy.label, "at": list(copy.at),
                                     "reference": list(copy.reference)} for copy in moved],
                         "players": [list(stand) for stand in players]})
            chunks.append(len(forced))
            copies.append(tuple(moved))
        if case.scenario.plan.reach:
            _meeting_claims(case, [copy for run in copies for copy in run], size,
                            case.scenario.plan.reach)
        planned[case.id] = (runs, chunks, copies)
        placed.append((case, size, case.scenario.plan.reach,
                       [copy for run in copies for copy in run]))
        load = _load(case) * sum(len(run["copies"]) for run in runs)
        loads.append(_Load(case, sum(chunks), load,
                           any(isinstance(step, SetTime) for step in case.scenario.steps),
                           case.scenario.players * sum(len(run["copies"]) for run in runs),
                           _alone(case)))
    _crossing_claims(placed)
    _shared_forced(placed)
    environments = {}
    named: dict = {}
    batch, count, forced, ticks, alone, kind, stood = 0, 0, 0, 0, False, None, 0
    per_batch = max(1, TESTS_PER_BATCH // repeats)
    # The cases that set no clock and stand no player are batched first,
    # then those that stand a player, then those that set the clock, each
    # in its order of planning: a case that sets the clock stands alone, so
    # taken in planning order it would cut the cases between two of them
    # into batches of one, and a batch's cases all stand a player or none
    # does (DESIGN 1.3: a player anywhere in a level despawns every monster
    # in it that is not persistent and stands more than 128 off). Only the
    # batching is reordered; every case's region, and so every copy's
    # position, is laid out in planning order above, and a list that sets no
    # clock and stands no player is batched as it always was. Within each,
    # the bench's own cases in the overworld come first and the rest by
    # environment and dimension, a batch being one of each
    # (:func:`batch_environment`), so a list of the bench's cases alone is
    # batched exactly as it always was. A case that sets the clock, an
    # explosive case and one that fills a biome past its box each stand
    # alone in a batch (:func:`_alone`), and a batch stands at most
    # :data:`PLAYERS_PER_BATCH` players.
    for entry in sorted(loads, key=lambda entry: (_batch_group(entry),
                                                  _batch_kind_order(entry.case))):
        case = entry.case
        here = _batch_kind(case)
        if count and (alone or entry.alone or here != kind or count + 1 > per_batch
                      or bool(stood) != bool(entry.players)
                      or stood + entry.players > PLAYERS_PER_BATCH
                      or forced + entry.chunks > CHUNKS_PER_BATCH
                      or ticks + entry.load > TICK_BUDGET // 2):
            batch, count, forced, ticks, stood = batch + 1, 0, 0, 0, 0
        environments[case.id] = batch_environment(*here, batch)
        if here != ("bench", OVERWORLD):
            named[environments[case.id]] = here[0]
        count, forced, ticks, alone, kind, stood = (
            count + 1, forced + entry.chunks, ticks + entry.load, entry.alone, here,
            stood + entry.players)
    tests = []
    cases_planned = {}
    batches: dict = {}
    for case in cases:
        runs, chunks, copies = planned[case.id]
        environment = environments[case.id]
        dimension = case.scenario.plan.dimension
        test = CopiesCase(id=case.id, structure=with_margin(case.layout),
                          steps=protocol_steps(case.scenario, size=case.layout_size),
                          runs=runs,
                          environment=environment,
                          dimension=None if dimension == OVERWORLD else dimension,
                          plan=driver_plan(case.scenario))
        tests.append(test)
        cases_planned[case.id] = Planned(case, test, tuple(copies), tuple(chunks),
                                         environment)
        batches.setdefault(environment, []).append(case.id)
    plan = {"cases": cases_planned, "batches": batches,
            "chunks": sum(sum(p.chunks) for p in cases_planned.values()),
            "players": sum(len(run["players"]) for p in cases_planned.values()
                           for run in p.test.runs),
            "stride": stride, "environments": named,
            "stood": sum(entry.players for entry in loads),
            "serial_ticks": sum(serial_ticks(case.scenario) * repeats for case in cases
                                if case.scenario.clock)}
    return tests, plan


def driver_plan(scenario) -> dict:
    """The driver's plan fields of ``scenario`` (``game_harness.PLAN_FIELDS``),
    each only where it is not the driver's default, so a scenario with no
    format-5 plan and no entity step hands none and its input keeps its nine
    keys: ``entities`` and ``clock`` as the scenario derives them, ``reach``
    and ``explosive`` as its plan states them."""
    plan = scenario.plan
    given = {"entities": scenario.entities, "reach": plan.reach,
             "explosive": plan.explosive, "clock": scenario.clock}
    return {key: value for key, value in given.items()
            if value != game_harness.PLAN_FIELDS[key]}


class _Load(NamedTuple):
    """What the batch pass of :func:`plan_launch` weighs of one case: its
    forced chunks and scheduled ticks over every execution, whether it sets
    the clock, the players its executions stand (a ``Stand`` a copy), and
    whether it stands alone in a batch (:func:`_alone`)."""

    case: object
    chunks: int
    load: int
    clock: bool
    players: int
    alone: bool


def _batch_group(entry) -> int:
    """The batch pass's order: the cases that set no clock and stand no
    player (0), then those that stand a player (1), then those that set the
    clock (2)."""
    if entry.clock:
        return 2
    return 1 if entry.players else 0


def biome_past_box(case) -> bool:
    """Whether a ``Biome`` step of ``case`` fills cells past its layout's box:
    a fill of a box a step names, any corner of it outside ``(0, 0, 0)`` to
    the layout's size less one. A ``Biome`` with no corners fills the
    layout's own box."""
    size = case.layout_size
    for step in case.scenario.steps:
        if isinstance(step, Biome) and step.low is not None:
            for corner in (step.low, step.high):
                if any(not 0 <= value < length for value, length in zip(corner, size)):
                    return True
    return False


def _alone(case) -> bool:
    """Whether ``case`` stands alone in a batch: it sets the clock (a
    ``SetTime``, and so every case in the ``turning`` environment, whose
    executions then take turns), its plan is explosive (one guard meets one
    case's charges), or it fills a biome past its box
    (:func:`biome_past_box`), which no other case's copies should stand
    in."""
    scenario = case.scenario
    return (any(isinstance(step, SetTime) for step in scenario.steps)
            or scenario.plan.environment == "turning" or scenario.plan.explosive
            or biome_past_box(case))


def _batch_kind(case) -> tuple:
    """A case's ``(environment, dimension)`` by its scenario's plan: what
    one batch shares, since the runner makes every batch one environment
    and one dimension."""
    plan = case.scenario.plan
    return plan.environment, plan.dimension


def _batch_kind_order(case) -> tuple:
    # The bench's own environment in the overworld first, then the rest by
    # name: a sort key constant over the bench's cases, so their order of
    # planning stands.
    environment, dimension = _batch_kind(case)
    return (environment != "bench", environment, dimension != OVERWORLD, dimension)


def batch_environment(environment: str, dimension: str, number: int) -> str:
    """The id of batch ``number`` of ``environment`` (one of
    ``game_harness.ENVIRONMENTS``) in ``dimension``: the bench's own in the
    overworld :data:`BATCH`, ``heaton_voxel:bench_<n>`` as it always was;
    any other ``heaton_voxel:<environment>_<n>``, and
    ``heaton_voxel:<environment>_<dimension>_<n>`` outside the overworld,
    the dimension by its path (``the_nether``). Every id but the bench's
    own in the overworld is handed to ``game_harness.run(environments=)``
    as ``{id: environment}`` (``plan_launch``'s ``"environments"``), so
    ``pack_environments`` defines it as its environment, never the
    bench's."""
    if environment == "bench" and dimension == OVERWORLD:
        return BATCH.format(number)
    where = "" if dimension == OVERWORLD else "_" + dimension.split(":", 1)[1]
    return f"{NAMESPACE}:{environment}{where}_{number}"


# --------------------------------------------------------------------------
# The protocol
# --------------------------------------------------------------------------


def _label(step, index: int):
    """The label an observation step's event carries: its name, or
    ``_expect_<i>`` / ``_delay_<i>`` / ``_holds_<i>`` / ``_lying_<i>`` /
    ``_still_<i>`` / ``_present_<i>`` / ``_clock_<i>`` for an unnamed one;
    an :class:`Entities` and a :class:`Read`, always named, by their
    name."""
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
    if isinstance(step, Present):
        return step.name or f"_present_{index}"
    if isinstance(step, AwaitClock):
        return step.name or f"_clock_{index}"
    if isinstance(step, (Entities, Read)):
        return step.name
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
    if isinstance(step, Present):
        return "count" if step.within == 0 else "wait_until"
    if isinstance(step, Entities):
        return "count"
    if isinstance(step, Follow):
        return "sample"
    if isinstance(step, AwaitClock):
        return "wait_until"
    if isinstance(step, Read):
        return "record"
    return step.op


def _counted_as(step) -> dict:
    """What a count or a range asks, as the driver's conditions take it: a
    ``count``, or the bounds a range gives (``at_least``, ``at_most``, one
    or both) and no count."""
    if step.count is not None:
        return {"count": step.count}
    return {bound: getattr(step, bound) for bound in ("at_least", "at_most")
            if getattr(step, bound) is not None}


def _asked_count(step) -> dict:
    """What a ``Holds`` or a ``Lying`` asks the driver to find: its count of
    its item, the item null for every item together; a range in place of
    the count where it asks one."""
    return {"item": step.item, **_counted_as(step)}


def _window(step) -> dict:
    """A windowed step's ``window``: ``"step"`` where it counts from
    itself, and nothing where it counts from the last stimulus, the
    driver's default, so a committed step is written as it was."""
    return {"window": "step"} if step.since == "step" else {}


def _in(low, high) -> list:
    """A box as a format-5 step names one, ``in``: its low corner and its
    high, six whole numbers, layout-relative."""
    return [*low, *high]


def _entity_filter(step) -> dict:
    """The driver's entity filter of a box step: its type, its box as
    ``in``, and a :class:`Present`'s ``where``."""
    found = {"type": step.what, "in": _in(step.low, step.high)}
    where = getattr(step, "where", None)
    if where:
        found["where"] = where
    return found


def _entities_asked(snapshot):
    """What a :class:`Snapshot` taking entities asks of each: ``True``, or
    the ``nbt`` paths and ``brain`` memories it reads."""
    asked = {}
    if snapshot.nbt:
        asked["nbt"] = list(snapshot.nbt)
    if snapshot.brain:
        asked["brain"] = list(snapshot.brain)
    return asked or True


def _condition(at, props, block) -> dict:
    condition = {"at": list(at)}
    if props:
        condition["props"] = dict(sorted(props.items()))
    if block is not None:
        condition["block"] = block
    return condition


def protocol_steps(scenario, size=None) -> list:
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
    ``{"at", "block"}`` where it has one.

    Format 5's keywords, each written only where it is not its default, so
    a committed scenario compiles as it did: ``since="step"`` as
    ``"window": "step"``; a range in place of a count as ``at_least`` and
    ``at_most`` and no ``count``; a ``Holds`` of a keyed entity as a
    ``record`` of ``entity`` at once and a ``wait_until`` naming ``entity``
    with a window; a ``Still``'s ``entities`` as its list of types; a
    ``Snapshot`` of entities as ``entities``, true or the ``nbt`` and
    ``brain`` it reads, and an ``Unchanged`` of entities as a snapshot
    asking what the snapshot it compares with asked; a ``Grow``'s until
    ``props``.

    Format 5's steps (``scenario.py``'s table), each box as ``in``, six
    whole numbers: a ``Spawn`` a ``spawn``, its ``type`` its tag's whole id
    and its ``count``, ``free_will`` and ``finalize`` always written; a
    ``Present`` at once a ``count`` under its label (judged here), and
    with a window a ``wait_until`` of ``entities`` asking its count or
    range, counted from the step (``"window": "step"``); an ``Entities`` a
    ``count`` under its name, recorded; a ``Follow`` an entity ``sample``
    (its ``moved`` judged here); a ``Discard`` a ``discard``; a ``Stand`` a
    ``player``; a ``Hurt`` a ``hurt``, its ``by`` always written, since the
    driver's ``hurt`` requires it while the step's JSON leaves out the
    default ``player``; a ``UseItem`` a ``use_item``; a ``Ride`` a
    ``ride``; an ``Effect`` an ``effect``, its ``amplifier`` always
    written; a ``Raid`` a ``raid``; a ``Place`` a ``place``; a ``Biome`` a
    ``biome`` over its box, or with no corners over the layout's own box,
    ``(0, 0, 0)`` to ``size`` less one, which the caller then gives; a
    ``Structure`` a ``structure``; an ``AwaitClock`` a ``wait_until`` of
    the ``clock``, counted from the step; a ``Read`` a ``record`` naming
    its one read (its ``expect`` judged here).

    Raises :class:`NBTError` for a port left unresolved, a ``Biome`` with
    no corners where no ``size`` is given, an ``Unchanged`` of entities
    whose snapshot took none, and an ``Entities`` reading ``nbt`` or
    ``brain``, which the driver's ``count`` does not read (a ``Snapshot``
    of entities does)."""
    if scenario.ports():
        raise NBTError(f"scenario {scenario.name!r} still names the ports "
                       f"{', '.join(scenario.ports())}")
    out = []
    snapshots = {}
    for index, step in enumerate(scenario.steps):
        label = _label(step, index)
        if isinstance(step, Snapshot):
            snapshots[step.name] = step
            snap = {"op": "snapshot", "name": step.name}
            if step.entities:
                snap["entities"] = _entities_asked(step)
            out.append(snap)
        elif isinstance(step, Unchanged):
            snap = {"op": "snapshot", "name": f"_unchanged_{index}"}
            if step.entities:
                taken = snapshots.get(step.since)
                if taken is None or not taken.entities:
                    raise NBTError(f"scenario {scenario.name!r}: step {index} compares "
                                   f"entities with snapshot {step.since!r}, and no "
                                   f"snapshot before it of that name took them")
                snap["entities"] = _entities_asked(taken)
            out.append(snap)
        elif isinstance(step, Wake):
            out.append({"op": "wake", "settle": step.settle})
        elif isinstance(step, Expect) and step.within == 0:
            out.append({"op": "record", "label": label, "at": list(step.at)})
        elif isinstance(step, (Expect, WaitUntil)):
            timeout = step.within if isinstance(step, Expect) else step.timeout
            out.append({"op": "wait_until", "label": label,
                        **_condition(step.at, step.props, step.block),
                        "timeout": timeout, **_window(step)})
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
            if step.entity is not None:
                out.append({"op": "record", "label": label, "entity": step.entity})
            else:
                out.append({"op": "record", "label": label, "at": list(step.at)})
        elif isinstance(step, Holds):
            where = ({"entity": step.entity} if step.entity is not None
                     else {"at": list(step.at)})
            out.append({"op": "wait_until", "label": label, **where,
                        "holds": _asked_count(step), "timeout": step.within,
                        **_window(step)})
        elif isinstance(step, Lying) and step.within == 0:
            out.append({"op": "loose", "label": label, "from": list(step.low),
                        "to": list(step.high)})
        elif isinstance(step, Lying):
            out.append({"op": "wait_until", "label": label, "from": list(step.low),
                        "to": list(step.high), "loose": _asked_count(step),
                        "timeout": step.within, **_window(step)})
        elif isinstance(step, Still):
            still = {"op": "still", "label": label, "timeout": step.timeout}
            if step.entities:
                still["entities"] = list(step.entities)
            out.append(still)
        elif isinstance(step, Grow):
            grow = {"op": "random_tick", "from": list(step.low), "to": list(step.high),
                    "ticks": step.ticks}
            if step.until is not None:
                grow["until"] = {"at": list(step.until[0]), "block": step.until[1]}
                if len(step.until) == 3:
                    grow["until"]["props"] = dict(sorted(step.until[2].items()))
            out.append(grow)
        elif isinstance(step, Spawn):
            spawn = {"op": "spawn", "name": step.name, "type": step.type,
                     "at": list(step.at), "nbt": step.nbt, "count": step.count,
                     "free_will": step.free_will, "finalize": step.finalize}
            if step.rebase is not None:
                spawn["rebase"] = step.rebase
            out.append(spawn)
        elif isinstance(step, Present) and step.within == 0:
            out.append({"op": "count", "name": label, "label": label,
                        "entities": _entity_filter(step)})
        elif isinstance(step, Present):
            out.append({"op": "wait_until", "label": label,
                        "entities": {**_entity_filter(step), **_counted_as(step)},
                        "timeout": step.within, "window": "step"})
        elif isinstance(step, Entities):
            if step.nbt or step.brain:
                raise NBTError(f"scenario {scenario.name!r}: step {index}, Entities "
                               f"{step.name!r}, reads nbt or brain of what it counts, "
                               f"and the driver's count reads neither: take a "
                               f"Snapshot(entities=True, nbt=, brain=) for those")
            out.append({"op": "count", "name": step.name, "label": label,
                        "entities": _entity_filter(step)})
        elif isinstance(step, Follow):
            follow = {"op": "sample", "name": step.name, "entity": step.key,
                      "every": step.every, "ticks": step.ticks}
            if step.brain:
                follow["brain"] = list(step.brain)
            if step.flags:
                follow["flags"] = list(step.flags)
            out.append(follow)
        elif isinstance(step, Discard):
            out.append({"op": "discard", **_entity_filter(step)})
        elif isinstance(step, Stand):
            out.append({"op": "player", "at": list(step.at)})
        elif isinstance(step, Hurt):
            # "by" always: the driver's hurt requires it (string(step, "by")),
            # while the step's JSON leaves out its default, "player".
            out.append({"op": "hurt", **_entity_filter(step), "amount": step.amount,
                        "by": step.by})
        elif isinstance(step, UseItem):
            use = {"op": "use_item", "at": list(step.at), "item": step.item}
            if step.face is not None:
                use["face"] = step.face
            out.append(use)
        elif isinstance(step, Ride):
            out.append({"op": "ride", "key": step.key})
        elif isinstance(step, Effect):
            out.append({"op": "effect", "id": step.id, "ticks": step.ticks,
                        "amplifier": step.amplifier})
        elif isinstance(step, Raid):
            out.append({"op": "raid", "at": list(step.at)})
        elif isinstance(step, Place):
            out.append({"op": "place", "at": list(step.at), "state": step.state})
        elif isinstance(step, Biome):
            if step.low is not None:
                box = _in(step.low, step.high)
            elif size is not None:
                box = [0, 0, 0, *(length - 1 for length in size)]
            else:
                raise NBTError(f"scenario {scenario.name!r}: step {index}, Biome "
                               f"{step.biome!r}, fills the layout's own box, and no "
                               f"layout size was given to write it with")
            out.append({"op": "biome", "biome": step.biome, "in": box})
        elif isinstance(step, Structure):
            out.append({"op": "structure", "id": step.id,
                        "in": _in(step.low, step.high)})
        elif isinstance(step, AwaitClock):
            out.append({"op": "wait_until", "label": label,
                        "clock": {"at_least": step.at_least}, "timeout": step.within,
                        "window": "step"})
        elif isinstance(step, Read):
            read = {"op": "record", "label": label, "name": step.name,
                    step.read: step.mobs if step.read == "mobs" else True}
            if step.at is not None:
                read["at"] = list(step.at)
            out.append(read)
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
    found = {"tick": snapshot["tick"], "palette": order,
             "cells": [remap[slot] for slot in snapshot["cells"]],
             "block_entities": {key: _snbt(text) for key, text in sorted(entities.items())}}
    if "entities" in snapshot:
        found["entities"] = _snapshot_entities(snapshot["entities"])
    return found


def _undetailed(value):
    """``value`` with every ``detail`` object taken out, at any depth: what
    the driver writes there -- an event's clock and game time, an entity's
    position, motion, footing and UUID -- differs from copy to copy by
    design, and no committed trace holds one."""
    if isinstance(value, dict):
        return {key: _undetailed(item) for key, item in value.items() if key != "detail"}
    if isinstance(value, list):
        return [_undetailed(item) for item in value]
    return value


def _canonical_json(value) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def _entity_order(entity) -> tuple:
    """Where an entity of a snapshot stands in its trace: by ``(key or "",
    type, cell, the canonical JSON of its listed paths)``, then by the
    canonical JSON of the whole entry. An entity the driver bound to no key
    reads ``key: null``, and two such given in the level's order would split
    one trace into two (DESIGN 2.4)."""
    if not isinstance(entity, dict):
        return ("", "", "", "", _canonical_json(entity))
    cell = entity.get("cell")
    return (entity.get("key") or "", str(entity.get("type") or ""),
            _canonical_json(cell), _canonical_json(entity.get("nbt")),
            _canonical_json(entity))


def _snapshot_entities(entities):
    """A snapshot's ``entities`` as its trace keeps them: each entry without
    its ``detail``, sorted by :func:`_entity_order`; what is no list is kept
    as written, for the judgment to refuse."""
    if not isinstance(entities, list):
        return entities
    return sorted((_undetailed(entity) for entity in entities), key=_entity_order)


def _sample(sample) -> dict:
    if "entity" in sample:
        # An entity sample (D16): its rows as the driver wrote them, each
        # [tick, cell, position, speed, bits], every detail object taken out.
        return _undetailed(dict(sample))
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
    the run's own identity is not in a copy at all.

    Under H1's driver (DESIGN 2.4): every ``detail`` object is left out,
    wherever it stands -- an event's (the clock and game time a clock case
    stamps), a snapshot entity's (its position, motion, footing and UUID),
    a sample row's -- and a snapshot's ``entities`` are kept only where the
    snapshot holds the key, sorted by ``(key or "", type, cell, the
    canonical JSON of its listed paths)`` (:func:`_entity_order`), so two
    entities bound to no key give one trace whichever order the level
    listed them in. An entity sample is kept as the driver wrote it, less
    its detail. No committed trace holds any of these, so none moves.

    No ``uuids`` field is dropped, since none reaches here: protocol 2's
    ``count`` and ``discard`` events name what they found by type and key,
    an entity's UUID is in its ``detail``, and the keys a copy bound to
    UUIDs are the copy's; the ``uuids`` lists are protocol 1's, the seeded
    runs'. One an event carried outside ``detail`` would be kept, so its
    copies differ and a case held to one trace -- ``bench.discard``,
    ``bench.fuse_guard``, ``bench.tnt_duplication`` -- fails by it rather
    than passing with it hidden."""
    events = []
    for event in copy.get("events", []):
        payload = {key: _undetailed(value) for key, value in event.items()
                   if key not in ("tick", "op", "detail")}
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


#: What a dotted path of a read's event finds where it names nothing.
_ABSENT = object()

#: A path's index into a list: a whole number written plainly, no sign and
#: no leading zero.
_INDEX = re.compile(r"0|[1-9][0-9]*")


def read_path(event, path: str):
    """The value at ``path``, dot-separated, of a ``Read``'s event, or
    :data:`_ABSENT` where it names nothing. Each part is a key of the
    mapping it is read in, or, read in a list, its index (``mobs.2.0`` is
    the type of the third mob a ``mobs`` read lists, which the driver
    writes ``[type, weight]``); a part read in anything else, a key the
    mapping lacks and an index past the list's end name nothing. A JSON
    null the event holds is returned as None, which no value holds and
    which is not present: the driver writes null for a read that found
    none (no raid at the cell, no player)."""
    at = event
    for part in path.split("."):
        if isinstance(at, Mapping):
            if part not in at:
                return _ABSENT
            at = at[part]
        elif isinstance(at, list) and _INDEX.fullmatch(part):
            index = int(part)
            if index >= len(at):
                return _ABSENT
            at = at[index]
        else:
            return _ABSENT
    return at


def read_holds(value, want) -> bool:
    """Whether ``value`` (:func:`read_path`'s) holds what a ``Read``'s
    ``expect`` asks at its path: ``{"present": b}`` that the path names
    something other than null, or not; ``{"at_least": n, "at_most": n}``
    a number (never True or False) in that range; a value, the same value
    of the same kind -- True or False only a boolean, a number only a
    number equal to it, a str only that str. A path that names nothing, or
    null, holds no value and no range."""
    if isinstance(want, Mapping) and "present" in want:
        return (value is not _ABSENT and value is not None) == want["present"]
    number = isinstance(value, (int, float)) and not isinstance(value, bool)
    if isinstance(want, Mapping):
        return number and want.get("at_least", value) <= value <= want.get("at_most", value)
    if isinstance(want, bool):
        return isinstance(value, bool) and value is want
    if isinstance(want, (int, float)):
        return number and value == want
    return isinstance(value, str) and value == want


def _read_text(value) -> str:
    """A value of a read's event, or of what it asks, in words."""
    if value is _ABSENT:
        return "nothing"
    if isinstance(value, str):
        return value
    return json.dumps(value, sort_keys=True, separators=(", ", ": "))


def _read_want_text(path: str, want) -> str:
    if isinstance(want, Mapping) and "present" in want:
        return f"{path} {'present' if want['present'] else 'absent'}"
    if isinstance(want, Mapping):
        bounds = [f"at least {_read_text(want['at_least'])}"] if "at_least" in want else []
        bounds += [f"at most {_read_text(want['at_most'])}"] if "at_most" in want else []
        return f"{path} {' and '.join(bounds)}"
    return f"{path} {_read_text(want)}"


def _judge_read(step, written, payload, tick, title, name, failures) -> None:
    """One :class:`Read`'s ``record`` event, its ``expect`` judged into
    ``failures``: every path held to what it asks (:func:`read_path`,
    :func:`read_holds`), and one failure naming every path that did not
    hold and what it found there, at the read's tick and cell (None for
    the player's). A read with no ``expect`` is recorded and never
    judged."""
    expect = step.expect
    if not expect:
        return
    missed = [(path, want, read_path(payload, path)) for path, want in sorted(expect.items())]
    missed = [entry for entry in missed if not read_holds(entry[2], entry[1])]
    if missed:
        failures.append(Failure(
            name, title, written.at,
            ", ".join(_read_want_text(path, want) for path, want in sorted(expect.items())),
            ", ".join(f"{path} {_read_text(value)}" for path, _, value in missed),
            tick, "assertion"))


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


#: The environments whose game draws on its random or the clock as the case
#: runs: natural spawning, a running clock, random ticks.
_CHANCE_ENVIRONMENTS = frozenset({"night_spawn", "noon_spawn", "turning", "ticking"})


def _ranged_step(step) -> bool:
    """Whether ``step`` asks a range (``at_least`` or ``at_most``) where a
    count would be exact, a ``Read``'s ``expect`` among them. An
    ``AwaitClock``'s ``at_least`` is the clock it waits for, never a range,
    so it asks none."""
    if isinstance(step, AwaitClock):
        return False
    if getattr(step, "at_least", None) is not None or \
            getattr(step, "at_most", None) is not None:
        return True
    if isinstance(step, Read) and step.expect:
        return any(isinstance(value, Mapping) and ("at_least" in value or "at_most" in value)
                   for value in step.expect.values())
    return False


def by_chance_plan(scenario) -> bool:
    """Whether format 5 makes ``scenario`` one judged on its assertions alone
    (DESIGN 2.4): it spawns an entity (a ``Spawn``), stands a player (a
    ``Stand``), starts a raid (a ``Raid``) or a structure's spawning (a
    ``Structure``), asks a range (``at_least`` or ``at_most``: a range is
    asked exactly where a count is chance, so naming one is how a scenario
    says so), or runs in an environment that spawns, turns the clock or
    ticks at random. A case that only moves carts is none of these: it is
    judged on its assertions for its layout's entity, and its trace held on
    a rerun, as ``PaintingDoor``'s is."""
    if scenario.plan.environment in _CHANCE_ENVIRONMENTS:
        return True
    return any(isinstance(step, (Spawn, Stand, Raid, Structure)) or _ranged_step(step)
               for step in scenario.steps)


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
    retired name the block it became). Or format 5's plan makes it so
    (:func:`by_chance_plan`): a spawn, a player, a raid, a structure, a
    range, or an environment that spawns, turns or ticks. A scenario cannot
    opt out by itself, and a case so judged may still come out
    deterministic. A drop in a family of :data:`ONE_TRACE_DROPS` frees
    nothing: those cases are held to one trace though they drop."""
    layout = case.layout
    steps = case.scenario.steps
    if layout.entities or any(isinstance(step, Grow) for step in steps):
        return False
    # A drop frees a case of one trace, but in a family of ONE_TRACE_DROPS:
    # an item set at rest in water, whose every judged case left one.
    if any(isinstance(step, Drop) for step in steps) \
            and getattr(case, "family", None) not in ONE_TRACE_DROPS:
        return False
    if by_chance_plan(case.scenario):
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
    game loads it (``loads_as``). And, as :func:`deterministic_required`
    frees them, the cases :func:`by_chance_plan` names: a spawn, a player, a
    raid, a structure, a range, or an environment that spawns, turns or
    ticks.

    And a scenario that follows an entity (a ``Follow``), whose sample's
    rows are kept in the trace as the driver wrote them: the driver writes
    an entity's position as ``Double.toString`` of its absolute coordinate
    less the copy's origin, so its last digits are the roundoff of where
    the plan stood the copy, which moves with the case list. The pilot's
    ``P-bench`` kept ``bench.entity_sample``'s cart at row 3 as
    ``4.422887713722957`` in one copy and ``4.422887713724776`` in four, half
    an ulp apart at those sites, and its record a trace or None as the copies
    happened to agree. Its verdict is held, as every one is; a ``Follow``
    is not on :func:`by_chance_plan`, since nothing it records draws on the
    game's random, and the case is judged on its assertions for its entity
    already (:func:`deterministic_required`)."""
    if any(isinstance(step, (Grow, Follow)) for step in case.scenario.steps):
        return True
    if by_chance_plan(case.scenario):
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
    """``64 minecraft:iron_ingot``, or ``0 of any item`` for every item;
    ``count`` a number or a range in words (:func:`_count_words`)."""
    return f"{count} of any item" if item is None else f"{count} {item}"


def _asked_text(step, written) -> str:
    """What a ``Holds`` or a ``Lying`` asked, in words, its box's far corner
    in the cells ``written`` names: ``holds 64 minecraft:iron_ingot``, ``1
    minecraft:stone lying loose in the box to (6, 1, 2)``; a range as ``2
    to 4``, and an entity's ``holds`` with its key."""
    count = _count_words(step)
    if isinstance(step, Holds):
        whose = f"{step.entity} " if step.entity is not None else ""
        return f"{whose}holds {_items_text(step.item, count)}"
    return (f"{_items_text(step.item, count)} lying loose in the box to "
            f"{_cell_text(written.high)}")


def _found_text(step, tally, state=None) -> str:
    """What a ``Holds`` or a ``Lying`` found, in its own words: ``holds 12
    minecraft:iron_ingot``, ``no container (<state>)``, ``0 minecraft:stone
    lying loose``."""
    if isinstance(step, Holds):
        if tally is None and step.entity is not None:
            return state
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


#: What a bench case claims that no step of its scenario can ask, held in
#: every copy of the case and of its twin (``bench.<x>_twin`` shares
#: ``bench.<x>``'s pins, so a twin fails by the very claim it was built to
#: break). An :class:`AwaitClock` is never an assertion, and a
#: :class:`Biome` asks nothing of what its fill sets, so where
#: ``tools/bench_cases.py`` claims either it is pinned here, by rule:
#:
#: * ``measures`` -- a named measure's count of ticks from its window's
#:   origin, or None for a wait its window closed on. ``bench.clock_wait``
#:   (DESIGN section 3): from 12000, the wait for 18000 is not met at the
#:   step (``at_start``, the fault X2 found, a clock that ran on through the
#:   chunk wait meeting every wait at once) and ends 6,000 ticks on
#:   (``dusk``); its twin's clock stands, so its ``dusk`` runs out;
#: * ``sets`` -- a ``Biome`` step's index in the scenario to the cells its
#:   event's ``set`` must count. ``bench.biome_box``: the second fill, of
#:   the biome the box already holds, sets none (``set: 0``, the driver's
#:   reading of ``ERROR_NO_BIOMES_SET``); its twin's second fill is of
#:   another biome, which sets cells. No other count is pinned: the cells a
#:   fill sets are the game's quart cells the box meets, which move with
#:   the copy's site.
BENCH_PINS: dict = {
    "bench.clock_wait": {"measures": {"at_start": None, "dusk": 6000}},
    "bench.biome_box": {"sets": {3: 0}},
}


def bench_pins(rule) -> dict:
    """The pins :data:`BENCH_PINS` holds ``rule`` to, a twin its rule's;
    ``{}`` for a rule pinned by none."""
    if rule in BENCH_PINS:
        return BENCH_PINS[rule]
    if rule.endswith("_twin"):
        return BENCH_PINS.get(rule[:-len("_twin")], {})
    return {}


def pin_faults(cases) -> list:
    """What is wrong with :data:`BENCH_PINS` against ``cases``: a pinned rule
    none of them is, a pinned measure its scenario does not name, a pinned
    step that is no ``Biome``, or a pinned count that is no whole number
    of 0 or more (a measure's may be None)."""
    faults = []
    rules = {case.rule for case in cases}
    for rule, pins in BENCH_PINS.items():
        if rule not in rules:
            faults.append(f"{rule}: pinned, and no case is the rule")
        for case in (case for case in cases if bench_pins(case.rule) is pins):
            steps = case.scenario.steps
            named = {getattr(step, "measure", None) for step in steps}
            for measure, value in pins.get("measures", {}).items():
                if measure not in named:
                    faults.append(f"{case.rule}: pins measure {measure!r}, which its "
                                  f"scenario does not name")
                if value is not None and (isinstance(value, bool)
                                          or not isinstance(value, int) or value < 0):
                    faults.append(f"{case.rule}: pins measure {measure!r} at {value!r}, "
                                  f"which is no count of ticks")
            for index, value in pins.get("sets", {}).items():
                if not (isinstance(index, int) and 0 <= index < len(steps)
                        and isinstance(steps[index], Biome)):
                    faults.append(f"{case.rule}: pins the set of step {index!r}, which is "
                                  f"no Biome step")
                if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                    faults.append(f"{case.rule}: pins step {index!r}'s set at {value!r}, "
                                  f"which is no count of cells")
    return faults


def _clock_measure(step, tick, payload, context):
    """An :class:`AwaitClock`'s measure from its ``wait_until`` event: the
    ticks from the step itself, its window's origin, to the reading that
    found the clock at ``at_least`` or more, or None where its window
    closed first. Raises ``ValueError`` where the driver counted the window
    from anywhere but the step, or for any other span than the step's, or
    records a satisfaction outside it, or a clock that does not agree with
    it: the driver's fault, never the machine's."""
    satisfied = _recorded(payload, "satisfied", context)
    window = (_recorded(payload, "window_from", context), _recorded(payload, "timeout", context),
              _recorded(payload, "expires", context))
    if window != ("step", step.within, tick + step.within):
        raise ValueError(f"{context} counted its window as {window!r}, where the step's "
                         f"is ('step', {step.within}, {tick + step.within})")
    if satisfied is not None and not tick <= satisfied <= tick + step.within:
        raise ValueError(f"{context} was satisfied at tick {satisfied}, outside its "
                         f"window from tick {tick} to {tick + step.within}")
    clock = payload.get("clock")
    if clock is not None and (clock >= step.at_least) != (satisfied is not None):
        raise ValueError(f"{context} read the clock at {clock}, and was "
                         f"{'not ' if satisfied is None else ''}satisfied for "
                         f"{step.at_least}")
    return None if satisfied is None else satisfied - tick


def _window_origin(step, payload, tick, last, window, context) -> tuple:
    """``(origin, from_step)`` of a windowed step's event: the tick its
    window counts from, the step's own first reading ``tick`` for a
    :class:`Present`, a :class:`AwaitClock` and a step written
    ``since="step"``, and otherwise the last stimulus, ``last``. The event's
    ``since`` is the copy's last stimulus either way, and a window from the
    step records ``window_from``, ``timeout`` and ``expires`` (DESIGN 2.4,
    the driver's ``windowDetail``). Raises ``ValueError`` where the driver
    counted from anything else: the driver's fault, never the machine's."""
    since = _recorded(payload, "since", context)
    if since != last:
        raise ValueError(f"{context} counted from tick {since}, and the last stimulus "
                         f"was at tick {last}")
    from_step = isinstance(step, (Present, AwaitClock)) \
        or getattr(step, "since", "stimulus") == "step"
    if from_step:
        found = (payload.get("window_from"), payload.get("timeout"), payload.get("expires"))
        if found != ("step", window, tick + window):
            raise ValueError(f"{context} counted its window as {found!r}, where the "
                             f"step's is ('step', {window}, {tick + window})")
        return tick, True
    if payload.get("window_from", "stimulus") != "stimulus":
        raise ValueError(f"{context} counted its window from {payload['window_from']!r}, "
                         f"and the step's counts from the stimulus")
    return since, False


def _count_holds(found: int, step) -> bool:
    """Whether ``found`` is the count a step asks: its ``count``, or within
    its ``at_least`` and ``at_most``."""
    if step.count is not None:
        return found == step.count
    return ((step.at_least is None or found >= step.at_least)
            and (step.at_most is None or found <= step.at_most))


def _count_words(step) -> str:
    """A step's count or range in words: ``3``, ``2 to 4``, ``at least 1``,
    ``at most 2``."""
    if step.count is not None:
        return str(step.count)
    if step.at_least is not None and step.at_most is not None:
        return f"{step.at_least} to {step.at_most}"
    if step.at_least is not None:
        return f"at least {step.at_least}"
    return f"at most {step.at_most}"


def _entity_count(payload, context) -> int:
    """The ``count`` of an entities event (``count``, or a ``wait_until``
    that asks entities), held to its ``by_type``: a key the copy never
    bound, or a count that is no whole number or not its types' sum, is the
    driver's fault (``ValueError``)."""
    if "unbound" in payload:
        raise ValueError(f"{context} names the key {payload['unbound']}, which the "
                         f"copy never bound")
    n = _recorded(payload, "count", context)
    by_type = _tally(_recorded(payload, "by_type", context), context)
    if isinstance(n, bool) or not isinstance(n, int) or n < 0 \
            or n != sum(by_type.values()):
        raise ValueError(f"{context} counted {n!r} entities by type {by_type!r}, and a "
                         f"count is its types' sum")
    return n


def _present_asked(step, written) -> str:
    where = f" where {_read_text(step.where)}" if step.where else ""
    return (f"{_count_words(step)} {step.what}{where} in the box to "
            f"{_cell_text(written.high)}")


def _present_found(payload, n) -> str:
    by_type = payload.get("by_type") or {}
    found = f"{n} found" + (": " + ", ".join(f"{count} {kind}" for kind, count
                                            in sorted(by_type.items())) if by_type else "")
    if payload.get("nbt_missing"):
        found += f", no entity of its type having {', '.join(payload['nbt_missing'])}"
    return found


def _entity_state(step, payload, context) -> str:
    """What an entity :class:`Holds` met, in words, from its event's
    ``entity`` and ``found``: the type of the entity its key named, or that
    none was there."""
    if _recorded(payload, "entity", context) != step.entity:
        raise ValueError(f"{context} read the entity {payload['entity']!r}, and the "
                         f"step names {step.entity!r}")
    found = _recorded(payload, "found", context)
    return f"no entity {step.entity}" if found is None else f"{step.entity}, {found}"


def _entities_difference(before, after, since, scenario):
    """The first entity two snapshots taken with ``entities`` disagree on,
    in words, or None where they list the same entities alike. Raises
    ``ValueError`` where either recorded no entities: unread, never a box
    with none in it."""
    lists = []
    for snapshot, which in ((before, since), (after, "the comparison")):
        if not isinstance(snapshot.get("entities"), list):
            raise ValueError(f"{scenario}: snapshot {which} recorded no entities")
        lists.append(snapshot["entities"])
    was, now = lists
    for a, b in zip(was, now):
        if a != b:
            return f"{_canonical_json(b)}, where it held {_canonical_json(a)}"
    if len(was) != len(now):
        return f"{len(now)} entities, where it held {len(was)}"
    return None


def _judge_follow(step, sample, tick, title, name, failures) -> None:
    """One :class:`Follow`'s sample, judged into ``failures``: every row
    must find its key (a ``gone`` fails at the tick it was found gone), its
    rows must hold more than one cell exactly when ``moved`` is True, and
    each memory or flag its ``expect`` names True must read on in some row
    and each False in none. Raises ``ValueError`` where the sample is not
    the driver's form, follows another key, names a key the copy never
    bound, or holds a bit that is not 0 or 1: the driver's fault."""
    context = f"{name}: sample {step.name},"
    if sample.get("entity") != step.key:
        raise ValueError(f"{context} followed {sample.get('entity')!r}, and the step "
                         f"follows {step.key!r}")
    if "unbound" in sample:
        raise ValueError(f"{context} names the key {sample['unbound']}, which the copy "
                         f"never bound")
    rows = sample.get("rows")
    bits = (*step.brain, *step.flags)
    if not isinstance(rows, list) or not all(
            isinstance(row, list) and len(row) == 8 + len(bits) for row in rows):
        raise ValueError(f"{context} recorded rows {rows!r}, and each is its tick, cell, "
                         f"position, speed and {len(bits)} bits")
    end = rows[-1][0] if rows else tick
    if "gone" in sample:
        failures.append(Failure(name, title, None, f"{step.key} in every row",
                                f"{step.key} gone", sample["gone"], "assertion"))
    elif not rows:
        failures.append(Failure(name, title, None, f"{step.key} in every row",
                                "no row", tick, "assertion"))
    if step.moved is not None and rows:
        cells = {tuple(row[1:4]) for row in rows}
        if (len(cells) > 1) != step.moved:
            failures.append(Failure(
                name, title, None,
                f"{step.key} {'moving' if step.moved else 'in one cell'}",
                f"{len(cells)} cells", end, "assertion"))
    for index, bit in enumerate(bits):
        if any(row[8 + index] not in (0, 1) for row in rows):
            raise ValueError(f"{context} recorded {bit} as something other than 0 or 1")
    for bit, want in (step.expect or {}).items():
        on = any(row[8 + bits.index(bit)] == 1 for row in rows)
        if on != want:
            failures.append(Failure(
                name, title, None, f"{bit} {'on in some row' if want else 'on in no row'}",
                f"{bit} {'on' if on else 'never on'}", end, "assertion"))


def _clock_text(at_least, measure) -> str:
    """A clock wait's measure in words."""
    if measure is None:
        return f"the clock short of {at_least} until its window closed"
    return f"the clock at {at_least} or more {_ticks(measure)} after the step"


#: The ops whose step writes one event a copy, in step order.
_EVENT_OPS = frozenset({
    "wake", "record", "wait_until", "watch", "use", "press", "pulse", "drop", "time",
    "put", "loose", "still", "random_tick", "biome", "count", "discard", "spawn",
    "player", "hurt", "use_item", "ride", "effect", "raid", "place", "structure"})

#: The events a copy holds that no step wrote.
_UNSTEPPED = frozenset({"pulse_end", "escaped", "fuse_guard"})


def _assess(case, trace, placed) -> tuple:
    """``(held, failures, measures, wake_changes, played, build_changes)`` of
    one normalized trace. Raises ``ValueError`` where the trace does not
    follow the scenario, or leaves out what its step records: that is the
    harness's fault, never the machine's."""
    name = case.local.name
    size = _structure_size(case)
    # A pulse's end, and what gate 9 reads -- an escaped key, a charge the
    # fuse guard took -- are no step's: the driver writes them between the
    # steps' events, and containment judges them (``trace["containment"]``).
    events = [event for event in trace["events"] if event[1] not in _UNSTEPPED]
    snapshots = trace["snapshots"]
    samples = trace["samples"]
    position = 0
    last = 0
    failures = []
    measures = {}
    changed = set()
    observations = []
    wakes = []
    pins = bench_pins(case.rule)
    for index, (step, written) in enumerate(zip(case.scenario.steps, case.local.steps)):
        op = _op(step)
        label = _label(step, index)
        title = getattr(step, "name", None) or f"{_op_word(step)} #{index}"
        tick, payload = None, None
        if op in _EVENT_OPS:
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
            before = _named(snapshots, step.since, name)
            difference = _first_difference(before, snapshot, step.block_entities, size)
            if difference is not None:
                cell, was, now = difference
                where = local_cell(case, cell)
                failures.append(Failure(
                    name, title, where, f"every cell as snapshot {step.since} held it",
                    f"{now} at {_cell_text(where)}, where it held {was}",
                    snapshot["tick"], "unchanged"))
            elif step.entities:
                moved = _entities_difference(before, snapshot, step.since, name)
                if moved is not None:
                    failures.append(Failure(
                        name, title, None,
                        f"every entity as snapshot {step.since} held it", moved,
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
        elif isinstance(step, Biome):
            # The driver counts a fill as its copy's last stimulus, so the
            # windows after it count from it as the driver's do.
            last = tick
            filled = _recorded(payload, "set", context)
            if isinstance(filled, bool) or not isinstance(filled, int) or filled < 0:
                raise ValueError(f"{context} recorded set {filled!r}, which is no count "
                                 f"of cells")
            pinned = pins.get("sets", {})
            if index in pinned and filled != pinned[index]:
                failures.append(Failure(name, title, written.low,
                                        f"its fill of {step.biome} setting "
                                        f"{pinned[index]} cells",
                                        f"{filled} cells set", tick, "pinned"))
        elif isinstance(step, (Discard, Raid, Place, Structure, UseItem)):
            # Stimuli the driver records and nothing judges here: a discard's
            # finds, what a raid made, a placed state, a structure's start,
            # an item's answer. What each led to is the steps after it.
            if "unbound" in payload:
                raise ValueError(f"{context} names the key {payload['unbound']}, "
                                 f"which the copy never bound")
            last = tick
        elif isinstance(step, Spawn):
            failed = payload.get("failed") or []
            _recorded(payload, "keys", context)
            if failed:
                failures.append(Failure(name, "the spawn", written.at,
                                        f"{step.name} spawned {step.count} times",
                                        f"{', '.join(failed)} not spawned", tick,
                                        "stimulus"))
            last = tick
        elif isinstance(step, Hurt):
            if "unbound" in payload:
                raise ValueError(f"{context} names the key {payload['unbound']}, "
                                 f"which the copy never bound")
            hits = _recorded(payload, "hits", context)
            if not isinstance(hits, list):
                raise ValueError(f"{context} recorded {hits!r} as its hits, and they are "
                                 f"a list")
            if not hits:
                failures.append(Failure(name, "the hurt", written.low,
                                        f"a living {step.what} to hurt",
                                        "none in the box", tick, "stimulus"))
            last = tick
        elif isinstance(step, Ride):
            if not payload.get("dismount") and not _recorded(payload, "ridden", context):
                failures.append(Failure(
                    name, "the ride", None, f"the player riding {step.key}",
                    f"{step.key} gone" if payload.get("gone") else f"{step.key} not ridden",
                    tick, "stimulus"))
            last = tick
        elif isinstance(step, Effect):
            # A stimulus, as DESIGN 2.1's table and scenario.STIMULI call it,
            # and as the driver counts it (Bench.java's effect() sets the
            # copy's lastStimulus): a window after it counts from its tick,
            # which ``_window_origin`` holds the event's ``since`` to.
            # tests/test_probe_judge_h1.py pins it.
            if not _recorded(payload, "has", context):
                failures.append(Failure(name, "the effect", None,
                                        f"the player given {step.id}",
                                        f"the player without {step.id}", tick,
                                        "stimulus"))
            last = tick
        elif isinstance(step, Present) and step.within == 0:
            n = _entity_count(payload, context)
            if step.measure is not None:
                # Its window's origin is the step itself.
                measures[step.measure] = 0
            if not _count_holds(n, step):
                failures.append(Failure(name, title, written.low,
                                        _present_asked(step, written),
                                        _present_found(payload, n), tick, "assertion"))
        elif isinstance(step, Present):
            origin, _ = _window_origin(step, payload, tick, last, step.within, context)
            satisfied = _recorded(payload, "satisfied", context)
            if _recorded(payload, "asks", context) != "entities":
                raise ValueError(f"{context} asked {payload['asks']!r}, and a Present "
                                 f"asks for entities")
            n = _entity_count(payload, context)
            if satisfied is not None and not (origin <= satisfied <= origin + step.within
                                              and _count_holds(n, step)):
                raise ValueError(f"{context} was satisfied at tick {satisfied} with "
                                 f"{n} found, which its window from tick {origin} and "
                                 f"its count do not hold")
            if step.measure is not None:
                measures[step.measure] = None if satisfied is None else satisfied - origin
            if satisfied is None:
                failures.append(Failure(
                    name, title, written.low,
                    f"{_present_asked(step, written)} within {_ticks(step.within)} of "
                    f"the step at tick {origin}", _present_found(payload, n),
                    max(tick, origin + step.within), "assertion"))
        elif isinstance(step, Entities):
            _entity_count(payload, context)
        elif isinstance(step, Follow):
            _judge_follow(step, _named(samples, step.name, name), tick, title, name,
                          failures)
        elif isinstance(step, AwaitClock):
            # Never an assertion: its count of ticks from the step is a
            # measure, held only where a pin names it.
            measure = _clock_measure(step, tick, payload, context)
            if step.measure is not None:
                measures[step.measure] = measure
            pinned = pins.get("measures", {})
            if step.measure in pinned and measure != pinned[step.measure]:
                failures.append(Failure(
                    name, title, None, _clock_text(step.at_least, pinned[step.measure]),
                    _clock_text(step.at_least, measure),
                    tick + step.within if measure is None else tick + measure, "pinned"))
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
            origin, from_step = _window_origin(step, payload, tick, last, window, context)
            satisfied = _recorded(payload, "satisfied", context)
            state = _recorded(payload, "state", context)
            if satisfied is not None and not _holds(state, step.props, step.block):
                raise ValueError(f"{name}: step {index} was satisfied at tick "
                                 f"{satisfied} by {state}, which does not hold "
                                 f"{_props_text(step.props, step.block)}")
            seen = satisfied if satisfied is not None else max(tick, origin + window)
            observations.append((seen, index, step.at, state))
            # A step that began after the stimulus's own tick and found its
            # condition already holding on its first reading shows only
            # that the condition arose by then, not when: its count from
            # the stimulus is unknown, and it is no measure. A window from
            # the step itself (``since="step"``) begins at that reading.
            late = satisfied is not None and satisfied == tick > origin
            if step.measure is not None:
                measures[step.measure] = (None if satisfied is None or late
                                          else satisfied - origin)
            if isinstance(step, Expect) and satisfied is None:
                failures.append(Failure(name, title, written.at,
                                        _props_text(written.props, written.block),
                                        state, seen, "assertion"))
            elif isinstance(step, Expect) and satisfied - origin > step.within:
                # Read only after its window closed: holding then shows
                # nothing about the window.
                failures.append(Failure(
                    name, title, written.at,
                    f"{_props_text(written.props, written.block)} within "
                    f"{_ticks(step.within)} of the {'step' if from_step else 'stimulus'} "
                    f"at tick {origin}",
                    f"{state} on the step's first reading", satisfied, "assertion"))
        elif isinstance(step, Holds) and step.within == 0:
            if step.entity is not None:
                state = _entity_state(step, payload, context)
            else:
                state = _recorded(payload, "state", context)
                observations.append((tick, index, step.at, state))
            tally = _held_items(payload, context)
            if step.name is not None:
                measures[step.name] = tick - last
            if tally is None or not _count_holds(_counted(tally, step.item), step):
                failures.append(Failure(name, title, written.at,
                                        _asked_text(step, written),
                                        _found_text(step, tally, state), tick, "assertion"))
        elif isinstance(step, Lying) and step.within == 0:
            tally = _tally(_recorded(payload, "loose", context), context)
            if step.name is not None:
                measures[step.name] = tick - last
            if not _count_holds(_counted(tally, step.item), step):
                failures.append(Failure(name, title, written.low,
                                        _asked_text(step, written),
                                        _found_text(step, tally), tick, "assertion"))
        elif isinstance(step, (Holds, Lying)):
            origin, from_step = _window_origin(step, payload, tick, last, step.within,
                                               context)
            satisfied = _recorded(payload, "satisfied", context)
            if isinstance(step, Holds) and step.entity is not None:
                state = _entity_state(step, payload, context)
                tally = _held_items(payload, context)
                cell = None
            elif isinstance(step, Holds):
                state = _recorded(payload, "state", context)
                tally = _held_items(payload, context)
                cell = written.at
            else:
                state, cell = None, written.low
                tally = _tally(_recorded(payload, "loose", context), context)
            asked = _asked_text(step, written)
            found = _found_text(step, tally, state)
            if satisfied is not None and (tally is None or not _count_holds(
                    _counted(tally, step.item), step)):
                raise ValueError(f"{name}: step {index} was satisfied at tick "
                                 f"{satisfied}, and found {found}, which does not "
                                 f"hold {asked}")
            seen = satisfied if satisfied is not None else max(tick, origin + step.within)
            if state is not None and step.at is not None:
                observations.append((seen, index, step.at, state))
            # As an Expect's: a reading that began after the stimulus's own
            # tick and found the count already met shows only that it was
            # met by then, so it is no measure, and past its window a
            # failure. A window from the step begins at that reading.
            late = satisfied is not None and satisfied == tick > origin
            if step.measure is not None:
                measures[step.measure] = (None if satisfied is None or late
                                          else satisfied - origin)
            if satisfied is None:
                failures.append(Failure(name, title, cell, asked, found, seen,
                                        "assertion"))
            elif satisfied - origin > step.within:
                failures.append(Failure(
                    name, title, cell,
                    f"{asked} within {_ticks(step.within)} of the "
                    f"{'step' if from_step else 'stimulus'} at tick {origin}",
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
        elif isinstance(step, Read):
            _judge_read(step, written, payload, tick, title, name, failures)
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
    for trip in trace.get("containment") or ():
        # Gate 9's findings (:func:`copy_trips`): a copy that met one does
        # not hold, whatever its steps found.
        failures.append(Failure(name, "containment", None, trip, None, None,
                                "containment"))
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
    first reading where that already fell past the window. A step naming
    ``entities`` names besides the ``entities_moving`` of that reading, the
    entities of those types in the claim that had not come to rest (the
    driver's ``stillEntities``), which a satisfied event records as 0. Raises
    ``ValueError`` where the event counts from another tick than the last
    stimulus, or was satisfied before its first reading or after its
    window, or where a step naming ``entities`` records no count of moving
    entities, or one satisfied records some moving: the driver's fault,
    never the machine's."""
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
    entities_moving = None
    if step.entities:
        entities_moving = _recorded(payload, "entities_moving", context)
        if isinstance(entities_moving, bool) or not isinstance(entities_moving, int) \
                or entities_moving < 0:
            raise ValueError(f"{name}: step {index} counted {entities_moving!r} "
                             f"entities moving, which is no count")
        if satisfied is not None and entities_moving:
            raise ValueError(f"{name}: step {index} was satisfied at tick {satisfied} "
                             f"with {entities_moving} entities of "
                             f"{', '.join(step.entities)} still moving")
    late = satisfied is not None and satisfied == tick > since
    if step.measure is not None:
        measures[step.measure] = (None if satisfied is None or late
                                  else satisfied - since)
    if satisfied is None:
        moving = _recorded(payload, "moving", context)
        pending = _recorded(payload, "pending", context)
        seen = max(tick, since + step.timeout + 1)
        asked = f"the box still within {_ticks(step.timeout)}"
        found = f"{moving} moving pistons and {pending} scheduled ticks"
        if entities_moving is not None:
            asked = (f"the box and every {', '.join(step.entities)} in its claim "
                     f"still within {_ticks(step.timeout)}")
            found = (f"{moving} moving pistons, {pending} scheduled ticks and "
                     f"{entities_moving} moving entities")
        failures.append(Failure(name, title, None, asked, found, seen, "still"))


def _op_word(step) -> str:
    if isinstance(step, (AwaitClock, Biome)):
        return step.op
    if isinstance(step, Delay):
        return "delay"
    if isinstance(step, Holds):
        return "holds"
    if isinstance(step, Lying):
        return "lying"
    if isinstance(step, Still):
        return "still"
    if isinstance(step, Present):
        return "present"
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
    ``Lying``, and a ``Read``'s ``expect``, each dotted path of its event
    held to what it asks, a path naming nothing holding no value), every
    stimulus (a use or press that met no lever or button,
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
    trace, digest = traced(case, copy)
    return _outcome(case, trace, digest, copy.get("snapshots", {}).get("_placed"))


def traced(case, copy) -> tuple:
    """``(trace, digest)`` of one copy of ``case``: its :func:`normalize`
    trace with, where the copy tripped containment (:func:`copy_trips`),
    its trips under ``containment``, so that a copy's outcome is still its
    trace's and a tripped copy never shares one with a contained copy. A
    copy that trips nothing -- every committed one -- keeps its trace and
    its digest as they were."""
    trace = normalize(copy)
    trips = copy_trips(case, copy, f"{case.rule}: copy {copy.get('label')}")
    if trips:
        trace["containment"] = list(trips)
    return trace, trace_digest(trace)


def _outcome(case, trace, digest, placed) -> Outcome:
    held, failures, measures, wake_changes, played, built = _assess(case, trace, placed)
    return Outcome(digest, held, failures, measures, wake_changes, played, built)


def _failure_parts(failure: Failure) -> tuple:
    """``(expect, observed, tick)`` of a fixture's failure record, the forms
    ``scenario.failed_text`` renders."""
    if failure.kind == "containment":
        return f"containment: {failure.asked}", None, None
    if failure.kind == "stimulus" and failure.cell is None:
        # A stimulus of the player (an effect, a ride), which names no cell.
        return f"{failure.step} found {failure.found}", None, None
    if failure.kind == "stimulus":
        return (f"{failure.step} at {_cell_text(failure.cell)} found {failure.found}",
                None, None)
    if failure.kind == "wake":
        return failure.asked, None, None
    if failure.kind in ("unchanged", "still", "pinned"):
        return f"{failure.step} asked {failure.asked}", failure.found, failure.tick
    if failure.cell is None:
        # A read of the player, which names no cell.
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
        #: Gate 9's faults over the copies added (:func:`containment_faults`).
        self.gate9 = []
        self._trips = set()
        self._swept = None

    def add(self, launch: int, repeat: int, copy) -> Outcome:
        trace, digest = traced(self.case, copy)
        known = self._known.get(digest)
        if known is None:
            known = _outcome(self.case, trace, digest,
                             copy.get("snapshots", {}).get("_placed"))
        where = f"{_what(self.case)}, copy {copy.get('label')} of {launch}.{repeat}"
        trips = tuple(trace.get("containment") or ())
        swept = swept_of(copy, where)
        self.gate9 += containment_faults(self.case, copy, trips, where)
        self._trips.update(trips)
        if swept is not None:
            total = self._swept or {"keyed": {}, "fresh": {}, "alive": 0, "strays": {},
                                    "made": {}}
            for part in ("keyed", "fresh", "strays", "made"):
                for kind, n in swept[part].items():
                    total[part][kind] = total[part].get(kind, 0) + n
            total["alive"] += swept["alive"]
            self._swept = total
        if digest not in self._known:
            self._known[digest] = known
            self.traces[digest] = trace
        self.observed.append(Observed(launch, repeat, copy.get("label"),
                                      tuple(copy.get("reference")), known))
        return known

    def containment(self):
        """``{"trips": [...], "swept": {...}}`` over every copy added: each
        trip any copy met, sorted, and the end sweeps summed type by type
        (``alive`` summed), or None where no copy swept or tripped, so a
        case of the families before H1 records none (DESIGN 2.5)."""
        if self._swept is None and not self._trips:
            return None
        swept = self._swept or {"keyed": {}, "fresh": {}, "alive": 0}
        summed = {"keyed": dict(sorted(swept["keyed"].items())),
                  "fresh": dict(sorted(swept["fresh"].items())),
                  "alive": swept["alive"]}
        # What a sweep found outside a claim (strays_of), written only where
        # any copy found some, so a contained case's record is as it was.
        if swept.get("strays"):
            summed["strays"] = dict(sorted(swept["strays"].items()))
        # What a copy's discards made (made_of), likewise; gate 9 refuses
        # any, so no record that is written carries it.
        if swept.get("made"):
            summed["made"] = dict(sorted(swept["made"].items()))
        return {"trips": sorted(self._trips), "swept": summed}

    def judgment(self) -> Judgment:
        return verdict_of(self.case, self.observed, self.traces)._replace(
            containment=self.containment())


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


def environment_faults(result, environment: str = "bench",
                       dimension: str = OVERWORLD) -> list:
    """Gate 1's own half: the dimension, the game rules, the clock and the
    weather as a test ran, each read as the driver recorded it and held to
    the case's own ``environment`` (one of ``game_harness.ENVIRONMENTS``,
    by default the bench's) and ``dimension`` (by default the overworld),
    its scenario plan's: a value it left out is a fault, never taken for
    the environment's.

    The driver records a rule only where it stands off the game's default
    (``environment()`` in ``tools/gametest/Bench.java``, by
    ``defaultText``), so a rule the environment sets to its default
    (``game_harness.RULE_DEFAULTS``) -- ``night_spawn``'s and
    ``noon_spawn``'s spawning, ``turning``'s clock, ``ticking``'s random
    ticks -- must be absent from the record, and one it sets off its
    default must be there at that value. Where the environment lets the
    clock run, the clock is held to at least the time it pins, since the
    test's setup ticks have passed before the driver reads it; elsewhere
    to that time exactly."""
    label = f"{result.get('id')}#{result.get('run')}"
    if result.get("mode") != "copies" and result.get("mode") != "calibrate":
        return []
    if environment not in game_harness.ENVIRONMENTS:
        return [f"{label}: the environment {environment!r} is none of "
                f"{', '.join(game_harness.ENVIRONMENTS)}"]
    wanted_rules, wanted_clock, weather = game_harness.ENVIRONMENTS[environment]
    faults = []
    if result.get("dimension") != dimension:
        faults.append(f"{label}: ran in {result.get('dimension')!r}, not {dimension}")
    recorded = result.get("environment")
    if not isinstance(recorded, dict):
        return faults + [f"{label}: the result records no environment"]
    if "error" in recorded:
        return faults + [f"{label}: the environment did not read: {recorded['error']}"]
    rules = recorded.get("rules")
    if not isinstance(rules, dict):
        faults.append(f"{label}: the environment records no game rules")
    else:
        for rule, value in sorted(wanted_rules.items()):
            wanted = str(value).lower() if isinstance(value, bool) else str(value)
            if rule in game_harness.RULE_DEFAULTS and \
                    value == game_harness.RULE_DEFAULTS[rule] and \
                    isinstance(value, bool) == isinstance(game_harness.RULE_DEFAULTS[rule], bool):
                if rule in rules:
                    faults.append(f"{label}: the game rule {rule} was recorded at "
                                  f"{rules[rule]!r}, and {environment} sets it to the "
                                  f"game's default, {wanted!r}, which the driver never "
                                  f"records")
            elif rules.get(rule) != wanted:
                faults.append(f"{label}: the game rule {rule} stood at "
                              f"{rules.get(rule)!r}, and {environment} sets it to "
                              f"{wanted!r}")
    clock = recorded.get("clock")
    runs = str(wanted_rules.get("minecraft:advance_time")).lower() == "true"
    if isinstance(clock, bool) or not isinstance(clock, int) \
            or (clock < wanted_clock if runs else clock != wanted_clock):
        faults.append(f"{label}: the overworld clock stood at {clock!r}, and {environment} "
                      + (f"starts it at {wanted_clock} and lets it run" if runs
                         else f"pins it at {wanted_clock}"))
    expected = {"raining": weather in ("rain", "thunder"), "thundering": weather == "thunder"}
    for key, value in expected.items():
        if recorded.get(key) is not value:
            faults.append(f"{label}: {key} stood at {recorded.get(key)!r}, and "
                          f"{environment} sets the weather {weather}")
    return faults


def _seconds(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) \
        and math.isfinite(value) and value >= 0


def await_faults(result, clock: bool = False) -> list:
    """Gate 1's hold on a copies result's ``await``, read as the driver
    writes it under the case's ``clock`` (its scenario's, the plan field
    :func:`driver_plan` hands the driver).

    A ``clock`` case's executions take turns (DESIGN D15): an execution is
    placed only once it holds its input's turn, and its ``await`` then
    carries ``turn_waited``, the tick of the call that took the turn (a
    whole tick, at or before ``ticks``, the tick it was placed at), and
    ``start_seconds``, the whole wait since the execution began, while its
    ``seconds`` counts from the turn alone -- 0.0 where the chunks were
    ready as the turn came. So ``seconds`` is never the whole wait of a
    ``clock`` case: :func:`awaited_seconds` is. A case that is not
    ``clock`` takes no turn, and an ``await`` carrying either field shows a
    driver that did; one with no ``await`` at all shows nothing to judge,
    since its seconds are a time and never a gate, while a ``clock`` case
    with none is faulted, its turn unshown. A result the driver faulted is
    gate 1's already, by its own words, and is not read here."""
    label = f"{result.get('id')}#{result.get('run')}"
    if result.get("mode") != "copies" or result.get("faults"):
        return []
    awaited = result.get("await")
    if awaited is None and not clock:
        # Nothing of a plain case's await is judged: its seconds are a
        # time, never a gate, and a result written without one (the
        # canned results the bench's tests hand in) has no turn to show.
        return []
    if not isinstance(awaited, dict):
        return [f"{label}: the result records no await, and the case reads the clock"
                if awaited is None else
                f"{label}: the result's await is {awaited!r}, no record of one"]
    turned = [key for key in ("turn_waited", "start_seconds") if key in awaited]
    if not clock:
        return [f"{label}: the await records {', '.join(turned)}, and the case reads no "
                f"clock, so it takes no turn"] if turned else []
    faults = []
    missing = [key for key in ("turn_waited", "start_seconds", "ticks", "seconds")
               if key not in awaited]
    if missing:
        return [f"{label}: the case reads the clock, and its await records no "
                f"{', '.join(missing)}"]
    waited, ticks = awaited["turn_waited"], awaited["ticks"]
    whole = [key for key, value in (("turn_waited", waited), ("ticks", ticks))
             if isinstance(value, bool) or not isinstance(value, int) or value < 0]
    if whole:
        faults.append(f"{label}: the await's {' and '.join(whole)} "
                      f"{'are' if len(whole) > 1 else 'is'} no tick: "
                      f"{', '.join(repr(awaited[key]) for key in whole)}")
    elif waited > ticks:
        faults.append(f"{label}: the await took its turn at tick {waited}, after it was "
                      f"placed at tick {ticks}")
    seconds, start = awaited["seconds"], awaited["start_seconds"]
    if not (_seconds(seconds) and _seconds(start)):
        faults.append(f"{label}: the await's seconds {seconds!r} and start_seconds "
                      f"{start!r} are not both a count of seconds")
    elif seconds > start:
        faults.append(f"{label}: the await counted {seconds} s from its turn, more than "
                      f"the {start} s since the execution began")
    return faults


def awaited_seconds(result) -> float:
    """The whole wall-clock wait before a copies result was placed: its
    await's ``start_seconds`` where the case took turns (:func:`await_faults`),
    whose ``seconds`` count from the turn alone, and its ``seconds``
    otherwise."""
    awaited = result.get("await") or {}
    return awaited.get("start_seconds", awaited.get("seconds"))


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
    inner = case.layout_size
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


# -- gate 9: what a copy's sweep found arrive ------------------------------

def spawned_riders(scenario) -> dict:
    """The riders ``scenario``'s own spawns make, by type: every entity a
    :class:`Spawn`'s tag carries in its ``Passengers``, at any depth,
    ``count`` times over (``Spawn.riders`` less the spawned entity itself).

    The driver keys the entity a spawn makes and nothing that rides it
    (``spawnAt`` hands the whole tag to ``loadEntityRecursive`` and binds
    the root alone), so the end sweep tallies a rider the scenario made
    under ``swept.fresh``, beside what arrived. Gate 9 reads ``left:
    <type>`` from :func:`arrived`, which takes these back out; read from
    ``fresh`` itself, a case spawning a mounted mob would trip on its own
    rider. A mount ``finalize=True`` makes by chance (a chicken jockey's
    chicken, a spider jockey's skeleton) is the game's, in no tag, and
    named in ``plan.leaves`` by the case that spawns one."""
    riders: dict = {}
    for step in scenario.steps:
        if isinstance(step, Spawn):
            for kind in step.riders()[1:]:
                riders[kind] = riders.get(kind, 0) + step.count
    return riders


def arrived(scenario, swept, where: str) -> dict:
    """What a copy's end sweep found that ``scenario`` did not make: its
    ``swept["fresh"]``, type by type, less the riders its own spawns made
    (:func:`spawned_riders`), the types left with a count above 0, sorted.
    These, and only these, are what gate 9 holds to ``plan.leaves``, each
    type it does not name the trip ``left: <type>``.

    A rider is taken back out up to the number the spawns made and no
    further, so a rider that died or rode out of the claim before the sweep
    makes no room for an arrival of another type, and one of its own type
    beyond what the spawns made still counts. What it cannot tell apart is
    an arrival of a rider's own type standing in for a rider that went:
    the sweep counts by type, and a spawn's riders carry no key. A key that
    escaped is in ``fresh`` no more than in ``keyed``: :func:`escapes`
    reads it. ``fresh``
    must map each type to a count of at least 1, or it is the harness's
    fault (``ValueError``), as an absent one is."""
    if not isinstance(swept, Mapping) or "fresh" not in swept:
        raise ValueError(f"{where} recorded {swept!r} as its sweep, and it holds "
                         f"fresh, what the sweep found that no step keyed")
    fresh = swept["fresh"]
    if not isinstance(fresh, Mapping) or not all(
            isinstance(kind, str) and isinstance(n, int) and not isinstance(n, bool)
            and n >= 1 for kind, n in fresh.items()):
        raise ValueError(f"{where} recorded {fresh!r} as its sweep's fresh entities, "
                         f"and they map each type to a count of at least 1")
    riders = spawned_riders(scenario)
    left = {kind: n - riders.get(kind, 0) for kind, n in fresh.items()}
    return {kind: left[kind] for kind in sorted(left) if left[kind] > 0}


def _escape_entry(value, where: str, *, event: bool) -> tuple:
    """One entry of a copy's ``escaped``, or one ``escaped`` event, as
    ``(key, cell, tick, riding)``: ``tick`` None for an entry the end sweep
    listed, ``riding`` None where no vehicle took it out. Anything else is
    the harness's fault (``ValueError``)."""
    what = "an escaped event" if event else "an escaped entry"
    allowed = {"key", "cell", "tick", "riding"} | ({"op"} if event else set())
    if not isinstance(value, Mapping) or not set(value) <= allowed:
        raise ValueError(f"{where} recorded {value!r} as {what}, and it holds a key, "
                         f"its cell and, where the per-call guard took it, its tick")
    key, cell = value.get("key"), value.get("cell")
    tick, riding = value.get("tick"), value.get("riding")
    whole = (lambda n: isinstance(n, int) and not isinstance(n, bool))
    if (not isinstance(key, str) or not key
            or not isinstance(cell, list) or len(cell) != 3 or not all(map(whole, cell))
            or (tick is not None and not (whole(tick) and tick >= 0))
            or (event and tick is None)
            or (riding is not None and (not isinstance(riding, str) or tick is None
                                        or riding == key))):
        raise ValueError(f"{where} recorded {value!r} as {what}, and it holds a key, "
                         f"its cell and, where the per-call guard took it, its tick")
    return key, tuple(cell), tick, riding


def escapes(copy, where: str) -> dict:
    """Every key ``copy`` recorded as escaped, sorted, each to the tick the
    per-call guard took it at, or None where the end sweep found it alive
    outside the claim. Gate 9's trip ``escaped`` is this being non-empty.

    It is read from the copy's ``escaped`` and its ``escaped`` events, never
    from ``swept``: the guard discards a key the first time it stands
    outside its claim, with what rides it, and the end sweep lists a key
    still alive outside and discards it too, so an escaped key is counted
    in neither ``swept.keyed`` nor ``swept.fresh``, which count only what
    the sweep discarded inside the claim. A copy that tripped at tick 13
    ends ``swept {keyed: {}, fresh: {}, alive: 0}`` (``s2b_escape#1``); a
    reading of ``swept.keyed`` alone would take its cart for one never made
    or one lost.

    The two records are held to each other: each entry with a tick is one
    ``escaped`` event with the same key, cell and tick (and ``riding``,
    the key of the vehicle that took a keyed rider out, listed at that
    tick), and an entry the end sweep listed has none; the guard's entries
    come first, in tick order; a key is listed once and is one of the
    copy's ``keys``. A copy with no ``escaped`` escaped nothing. Anything
    else is the harness's fault (``ValueError``)."""
    listed = copy.get("escaped")
    if listed is None:
        listed = []
    if not isinstance(listed, list):
        raise ValueError(f"{where} recorded {listed!r} as its escaped keys, and they "
                         f"are a list")
    entries = [_escape_entry(entry, where, event=False) for entry in listed]
    events = [_escape_entry({k: v for k, v in event.items() if k != "op"}, where,
                            event=True)
              for event in copy.get("events") or []
              if isinstance(event, Mapping) and event.get("op") == "escaped"]
    keys = copy.get("keys")
    bound = keys if isinstance(keys, Mapping) else {}
    taken: dict = {}
    swept = False
    last = None
    for key, _cell, tick, _riding in entries:
        if key in taken:
            raise ValueError(f"{where} listed {key} as escaped twice, and the driver "
                             f"discards a key the first time it lists it")
        if key not in bound:
            raise ValueError(f"{where} listed {key} as escaped, and it keyed no such "
                             f"entity")
        if tick is None:
            swept = True
        elif swept or (last is not None and tick < last):
            raise ValueError(f"{where} listed {key} as taken at tick {tick} out of "
                             f"order: the per-call guard's entries come first, in tick "
                             f"order, before what the end sweep found")
        else:
            last = tick
        taken[key] = tick
    guarded = [entry for entry in entries if entry[2] is not None]
    if sorted(guarded, key=repr) != sorted(events, key=repr):
        raise ValueError(f"{where} recorded escaped entries with ticks {guarded!r} and "
                         f"escaped events {events!r}, and the per-call guard writes "
                         f"one of each for every key it takes")
    for key, _cell, tick, riding in guarded:
        if riding is not None and taken.get(riding) != tick:
            raise ValueError(f"{where} listed {key} as taken at tick {tick} riding "
                             f"{riding}, and its vehicle was not taken then")
    return {key: taken[key] for key in sorted(taken)}


#: The event ops gate 9's second clause reads as a new op's whatever they
#: carry: each op ``needsEntities`` in ``tools/gametest/Bench.java`` gates
#: outright (:data:`ENTITY_OPS`' entries with no keyword), and the two the
#: end of a planned execution writes, ``escaped`` (the entity sweep, under
#: ``entities``) and ``fuse_guard`` (under ``explosive``).
#:
#: Not ``place``, ``biome``, ``structure`` or a ``record`` of a fluid, a
#: biome, a raid or the mobs: each of those runs under its own op's
#: ``case``, or a ``has()`` of a field no committed step carries, and
#: under no plan field (DESIGN 1.1), so a case naming none of the plan's
#: fields meets them -- ``bench.place``, ``place_fluid``, ``biome`` and
#: ``env_no_conversion`` and their twins compile to a driver plan of
#: ``{}`` -- and the clause, which is rule 2 held over every family,
#: would fault every run on them.
UNPLANNED_EVENT_OPS = frozenset(
    {op for op, keywords in ENTITY_OPS.items() if not keywords}
    | {"escaped", "fuse_guard"})

#: What an event of an op ``needsEntities`` gates only by a keyword
#: (``record``, ``wait_until``, ``watch``, ``still``) carries only where
#: that keyword asked it: the keyword itself, and what the driver writes of
#: an entities or a clock condition (``asks``, ``unbound``, ``considered``,
#: ``by_type``, ``keys``, ``clock``, ``game_time``) or of entities that
#: must rest (``entities_moving``). An event of such an op carrying none of
#: them is the op as a committed case writes it.
_GATED_MARKS = frozenset({"asks", "unbound", "considered", "by_type", "keys", "clock",
                          "game_time", "entities_moving"})


def unplanned_marks(copy) -> list:
    """What gate 9's second clause faults a copy of a case naming no plan
    field for carrying, in a fixed order, ``[]`` where it carries none:
    each of ``keys``, ``swept`` and ``escaped`` it holds, then, once each in
    the order met, ``event <op>`` for an event of a new op, ``detail`` for
    an event carrying one (the clock's stamp, or an entity's), ``snapshot
    of entities`` for a snapshot but ``_placed`` holding them (``_placed``
    holds the layout's own in every copy, as it always has) and ``entity
    sample``.

    A new op is one the driver's ``needsEntities`` lists or a plan field
    gates, and only that (:data:`UNPLANNED_EVENT_OPS`): an op of
    :data:`ENTITY_OPS` that it gates by a keyword counts where its event
    carries that keyword or what only such a step writes
    (:data:`_GATED_MARKS`). ``place``, ``biome``, ``structure`` and a
    ``record`` of a fluid or a biome are new ops guarded by their own
    ``case`` (DESIGN 1.1), which a case with no plan field may name, so
    their events are never counted here."""
    marks = [field for field in ("keys", "swept", "escaped") if field in copy]
    for event in copy.get("events") or []:
        if not isinstance(event, Mapping):
            continue
        op = event.get("op")
        keywords = ENTITY_OPS.get(op, frozenset()) if isinstance(op, str) else frozenset()
        if op in UNPLANNED_EVENT_OPS or (keywords and (keywords | _GATED_MARKS) & set(event)):
            marks.append(f"event {op}")
        if "detail" in event:
            marks.append("detail")
    for name, snapshot in (copy.get("snapshots") or {}).items():
        # ``_placed`` holds the layout's own entities in every protocol-2
        # copy, as the pristine driver writes it (gate 2 reads them).
        if name != "_placed" and isinstance(snapshot, Mapping) and "entities" in snapshot:
            marks.append("snapshot of entities")
    for sample in (copy.get("samples") or {}).values():
        if isinstance(sample, Mapping) and "entity" in sample:
            marks.append("entity sample")
    return list(dict.fromkeys(marks))


#: What a tag or a category ``plan.leaves`` names stands for, by entity id:
#: the end sweep tallies what it found fresh by type id alone, so gate 9
#: reads a leaf that is no id through this table, and refuses one it does
#: not hold (:func:`left_named`). Read off 26.4's jar on 2026-12-13:
#: ``#minecraft:raiders`` is ``data/minecraft/tags/entity_type/raiders.json``;
#: ``category:monster`` every type ``EntityTypes``' static initializer
#: builds with ``MobCategory.MONSTER``, each by the ``EntityTypeIds`` key it
#: builds it under (javap 26.4). A game update that moves either is a
#: rerun of this reading; the bench cases that name them are
#: ``bench.raid`` and ``bench.env_night_spawn`` and ``bench.structure``.
LEAF_GROUPS = {
    "#minecraft:raiders": frozenset(
        "minecraft:" + name for name in (
            "evoker", "illusioner", "pillager", "ravager", "vindicator", "witch")),
    "category:monster": frozenset(
        "minecraft:" + name for name in (
            "blaze", "bogged", "breeze", "camel_husk", "cave_spider", "creaking",
            "creeper", "drowned", "elder_guardian", "ender_dragon", "enderman",
            "endermite", "evoker", "frostbite", "ghast", "giant", "guardian", "hoglin",
            "husk", "illusioner", "magma_cube", "parched", "phantom", "piglin",
            "piglin_brute", "pillager", "ravager", "shulker", "silverfish", "skeleton",
            "slime", "spider", "stray", "sulfur_cube", "vex", "vindicator", "warden",
            "witch", "wither", "wither_skeleton", "zoglin", "zombie", "zombie_horse",
            "zombie_nautilus", "zombie_villager", "zombified_piglin")),
}


def left_named(kind: str, leaves, where: str) -> bool:
    """Whether ``plan.leaves`` names the entity type ``kind``: a leaf that
    is ``kind`` itself, or a tag or category :data:`LEAF_GROUPS` holds it
    in. A leaf that is neither an id nor a group the table holds cannot be
    read, and is the harness's fault (``ValueError``), never a type let
    through or a trip."""
    for leaf in leaves:
        if leaf == kind:
            return True
        if leaf.startswith(("#", "category:")):
            if leaf not in LEAF_GROUPS:
                raise ValueError(f"{where}: its plan leaves {leaf}, which gate 9 cannot "
                                 f"read: name the types, or add the group to "
                                 f"LEAF_GROUPS from the game's own jar")
            if kind in LEAF_GROUPS[leaf]:
                return True
    return False


def _event_error(event):
    """The error a ``biome`` or ``raid`` event records, or None: its
    ``error``, or the first of its ``errors``."""
    error = event.get("error")
    if error is None and isinstance(event.get("errors"), list) and event["errors"]:
        error = event["errors"][0]
    return None if error is None else str(error)


def copy_trips(case, copy, where: str) -> tuple:
    """The containment findings of one copy of ``case``, sorted, each once
    (gate 9, DESIGN 2.5): ``escaped`` where it recorded an escaped key
    (:func:`escapes`); ``fuse_guard`` for an event of that op, a primed
    charge the guard took inside the copy's claim; ``biome: <error>`` and
    ``raid: <error>`` for such an event carrying an error; and ``left:
    <type>`` for each type its end sweep found arrive (:func:`arrived`)
    that the scenario's ``plan.leaves`` does not name (:func:`left_named`).
    A copy that names none of them -- every committed copy -- trips
    nothing. Raises ``ValueError`` where what it records is not the
    driver's form: the harness's fault.

    ``raid: <error>`` is reserved: the driver's ``raid`` writes ``raid`` (an
    object, or null where ``createOrExtendRaid`` made none) and
    ``is_village``, never ``error`` or ``errors``, and with no player it
    writes no event and faults the copy. So no copy of this driver trips
    it, and a null ``raid`` is no trip -- what the raid led to is the steps
    after it (``bench.raid``'s reads and counts). It is read here so that a
    driver that comes to record a raid's error trips by it, as DESIGN 2.5
    names, rather than passing it over."""
    trips = set()
    if escapes(copy, where):
        trips.add("escaped")
    for event in copy.get("events") or []:
        if not isinstance(event, Mapping):
            continue
        op = event.get("op")
        if op == "fuse_guard":
            trips.add("fuse_guard")
        elif op in ("biome", "raid"):
            error = _event_error(event)
            if error is not None:
                trips.add(f"{op}: {error}")
    swept = copy.get("swept")
    if swept is not None:
        leaves = case.scenario.plan.leaves
        for kind in arrived(case.scenario, swept, where):
            if not left_named(kind, leaves, where):
                trips.add(f"left: {kind}")
        if strays_of(swept, where):
            trips.add("escaped")
    return tuple(sorted(trips))


def strays_of(swept, where: str) -> dict:
    """What a copy's end sweep found standing in its forced chunks outside
    its claim, ``swept["strays"]``, each type to a count of at least 1, or
    ``{}`` where the sweep did not look (a copy at reach 0, whose chunks
    other copies share). Anything else is the harness's fault
    (``ValueError``).

    A reach forces whole chunks, so the chunks a copy forces reach past its
    claim, and every one of them is entity-ticking: where a raid puts its
    wave (``Raid.findRandomSpawnPos`` asks only ``isPositionEntityTicking``
    and ``hasChunksAt``, javap 26.4) and where whatever walks out of the
    claim keeps ticking. Every read of the claim misses it there, so the
    driver's end sweep takes it and counts it here, and
    :func:`copy_trips` reads any as ``escaped``: P-spike's raid, whose
    reach of 96 let its wave be put in that margin, swept two pillagers
    inside its claim and none outside, and gate 9 called it contained.
    The planner gives a copy that reaches its forced chunks alone
    (:func:`_shared_forced`), so a stray is the copy's own.

    A stray stood outside the claim: the margin is swept after the claim,
    and what the claim's own discards make there is the driver's to empty
    or take, counted under ``made`` (:func:`made_of`), never here. Before
    that (P-spike's second attempt), a chest cart of 1,727 ingots swept at
    rest in its claim spilled about 100 item entities into the claim it
    had just swept, the margin's pass counted them here, and gate 9 called
    a cart that never moved an escape."""
    return _counts_of(swept, "strays", where)


def made_of(swept, where: str) -> dict:
    """What a copy's own discards made, ``swept["made"]``, each type to a
    count of at least 1, or ``{}`` where they made nothing, which the
    driver writes as no ``made``. Anything else is the harness's fault
    (``ValueError``).

    ``Entity.discard`` removes an entity as ``DISCARDED``, which destroys
    (javap 26.4): a chest or hopper minecart or a chest boat drops what it
    holds as it goes (``ContainerEntity.chestVehicleRemoved``, under
    ``entity_drops``, which the bench keeps on), a leashed boat its lead,
    and a mob under oozing or infested makes slimes or silverfish. The
    driver empties every container it discards first, so the first of
    these makes nothing, and takes whatever else a discard makes, counting
    it here (``discardWithPassengers``, the end sweep's and the escape
    guard's). Gate 9 refuses any (:func:`containment_faults`): the sweep
    takes what it finds and makes nothing, so what it made is the driver's
    to empty first, never a finding of the machine's."""
    return _counts_of(swept, "made", where)


def _counts_of(swept, part: str, where: str) -> dict:
    """``swept[part]``, each type to a count of at least 1, sorted, or
    ``{}`` where the sweep wrote no ``part``; anything else the harness's
    fault (``ValueError``)."""
    if not isinstance(swept, Mapping) or part not in swept:
        return {}
    counts = swept[part]
    if not isinstance(counts, Mapping) or not all(
            isinstance(kind, str) and isinstance(n, int) and not isinstance(n, bool)
            and n >= 1 for kind, n in counts.items()):
        raise ValueError(f"{where} recorded {counts!r} as its sweep's {part}, and they "
                         f"map each type to a count of at least 1")
    return {kind: counts[kind] for kind in sorted(counts)}


def swept_of(copy, where: str):
    """A copy's end sweep, ``{"keyed", "fresh", "alive", "strays",
    "made"}``, held to the driver's form, or None where it recorded none.
    Each of ``keyed`` and ``fresh`` maps a type to a count of at least 1,
    and ``alive`` is a whole number of 0 or more; ``strays`` is
    :func:`strays_of`'s and ``made`` :func:`made_of`'s, each ``{}`` where
    the driver wrote none. Anything else is the harness's fault
    (``ValueError``). What else the object carries is not read."""
    swept = copy.get("swept")
    if swept is None:
        return None
    whole = (lambda n: isinstance(n, int) and not isinstance(n, bool))
    if not isinstance(swept, Mapping) or not all(
            isinstance(swept.get(part), Mapping) and all(
                isinstance(kind, str) and whole(n) and n >= 1
                for kind, n in swept[part].items())
            for part in ("keyed", "fresh")) \
            or not whole(swept.get("alive")) or swept["alive"] < 0:
        raise ValueError(f"{where} recorded {swept!r} as its sweep, and it holds keyed "
                         f"and fresh, each type to a count, and alive, a whole number")
    return {"keyed": dict(swept["keyed"]), "fresh": dict(swept["fresh"]),
            "alive": swept["alive"], "strays": strays_of(swept, where),
            "made": made_of(swept, where)}


def containment_faults(case, copy, trips, where: str) -> list:
    """Gate 9 over one copy of ``case`` whose trips are ``trips``
    (:func:`copy_trips`), each fault naming the copy at ``where``:

    1. a case whose scenario derives ``entities`` whose trips are not
       exactly ``plan.trips``: a case built to trip must trip in every
       copy, and nothing else may. A case planned no entities that trips (a
       biome's error) fails by the trip, its verdict's to say;
    2. a case naming no driver plan field (:func:`driver_plan` empty) whose
       copy carries ``keys``, ``swept`` or ``escaped`` or any event of a new
       op (:func:`unplanned_marks`): rule 2 as a standing gate over every
       family;
    3. a case whose scenario derives ``entities`` whose copy records no
       sweep, or one whose ``swept.alive`` is not 0: the driver left
       something it had keyed alive in the batch's level (D7). No case is
       built to meet it;
    4. a case whose scenario derives ``entities`` whose copy's discards
       made something (``swept.made``, :func:`made_of`): the sweep takes
       what it finds and makes nothing, so a discard that drops or spawns
       is the driver's to empty first. No case is built to meet it either:
       it is no trip, since it is never the machine's."""
    faults = []
    plan = case.scenario.plan
    if case.scenario.entities and tuple(sorted(trips)) != tuple(sorted(plan.trips)):
        strays = strays_of(copy.get("swept"), where)
        why = ("" if not strays else
               f" (its sweep found {', '.join(f'{n} {kind}' for kind, n in strays.items())} "
               f"in its forced chunks outside its claim)")
        faults.append(f"gate 9: {where} tripped "
                      f"{', '.join(trips) if trips else 'nothing'}{why}, and its plan "
                      f"names {', '.join(plan.trips) if plan.trips else 'no trip'}")
    if not driver_plan(case.scenario):
        marks = unplanned_marks(copy)
        if marks:
            faults.append(f"gate 9: {where} names no plan field, and carries "
                          f"{', '.join(marks)}: rule 2")
    if case.scenario.entities:
        swept = swept_of(copy, where)
        if swept is None:
            faults.append(f"gate 9: {where} is planned entities, and recorded no sweep")
        elif swept["alive"]:
            faults.append(f"gate 9: {where} swept with {swept['alive']} keyed entities "
                          f"still alive, and the sweep takes everything it keyed")
        if swept is not None and swept["made"]:
            faults.append(f"gate 9: {where}'s discards made "
                          f"{', '.join(f'{n} {kind}' for kind, n in swept['made'].items())}, "
                          f"which the driver took, and the sweep makes nothing: empty "
                          f"what drops it before the discard (discardWithPassengers)")
    return faults


def gate9_faults(judging, account) -> list:
    """Gate 9 over every copy one case's judge was handed: its faults, the
    first eight named and the rest counted, and ``account`` counting, of a
    case whose scenario plans entities, ``planned``; ``contained`` where
    gate 9 found nothing; and ``tripped`` where its plan names trips
    besides. A run that judged such a case ends with :func:`gate9_line`; a
    run of the families before H1, which plan none, ends as it did."""
    faults = list(judging.gate9[:8])
    if len(judging.gate9) > 8:
        faults.append(f"gate 9: {_what(judging.case)}: {len(judging.gate9)} faults in "
                      f"all, the first eight named above")
    if judging.case.scenario.entities:
        for key in ("planned", "contained", "tripped"):
            account.setdefault(key, 0)
        account["planned"] += 1
        if not judging.gate9 and judging.observed:
            account["contained"] += 1
            if judging.case.scenario.plan.trips:
                account["tripped"] += 1
    return faults


def gate9_line(account) -> str:
    """The line a run ends with once gate 9 has held its cases: how many
    held it, and of those how many tripped as their plans built them to."""
    return (f"gate 9: {account.get('contained', 0)} cases contained, "
            f"{account.get('tripped', 0)} tripped as built")


# -- gate 11: a stage stands only beside one trace -------------------------


def gate11_faults(judgments) -> tuple:
    """``(faults, frames, stages)``: gate 11 over ``judgments``, each a
    :class:`Judgment`. For each pin and frame a judged case of which is a
    declared stage (:func:`is_stage`): every stage case must have passed,
    and every signal case -- each judged scenario of that layout and frame
    that is no stage -- must have passed leaving one trace, since a stage's
    stimuli are held met by those scenarios (:func:`stage_faults`), which
    ran at every class, and where their copies split into traces the stage
    would stand in for one of several, which PLAN P7's branch -- a stage
    run in each trace group -- would answer and is not built. A fault for
    each case otherwise, naming it; ``frames`` the pins and frames held and
    ``stages`` the stage cases among them. ``([], 0, 0)`` where nothing is
    a stage, as for every committed case."""
    groups: dict = {}
    for judgment in judgments:
        case = judgment.case
        groups.setdefault((case.pin, case.facing, case.mirrored), []).append(judgment)
    faults = []
    frames = stages = 0
    for members in groups.values():
        staged = [j for j in members if is_stage(j.case)]
        if not staged:
            continue
        frames += 1
        stages += len(staged)
        for judgment in members:
            what = f"{_what(judgment.case)} {judgment.case.local.name}"
            if is_stage(judgment.case):
                if judgment.verdict != "pass":
                    faults.append(f"gate 11: {what}, a stage, came out "
                                  f"{judgment.verdict!r}, and a staged frame is "
                                  f"vendored only where every stage of it passed")
            elif judgment.verdict != "pass":
                faults.append(f"gate 11: {what}, a signal scenario of a staged "
                              f"frame, came out {judgment.verdict!r}, and its stages "
                              f"stand on its pass")
            elif not judgment.deterministic:
                faults.append(f"gate 11: {what}, a signal scenario of a staged "
                              f"frame, passed leaving {len(judgment.groups)} "
                              f"traces, and a stage stands beside one: running "
                              f"each stage in each trace group is not built")
    return faults, frames, stages


def gate11_line(frames: int, stages: int) -> str:
    """The line a run that judged a stage ends with."""
    return f"gate 11: {frames} staged frames, {stages} stages"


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
    detector's, a growth's or an entity follow's, which records a trace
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


# -- the capture family -----------------------------------------------------


def capture_fixture_path() -> str:
    """``fixtures/machines/captured/captures.json``: a directory of its own,
    as ``canned/`` and ``seeded/`` are, which :func:`committed_families`
    does not list."""
    return os.path.join(FIXTURES, "captured", f"{CAPTURES}.json")


def read_capture_fixture():
    """The committed capture fixture, parsed, or None."""
    path = capture_fixture_path()
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def _captured_module(text: str, where: str):
    """``captured.py``'s text made a module of its own: it imports nothing."""
    module = types.ModuleType("heaton_voxel._composed_captured")
    exec(compile(text, where, "exec"), module.__dict__)  # nosec B102
    return module


def captured_game():
    """``GAME`` of the table at :data:`CAPTURED` as it stands on disk, read
    from its text rather than the imported module, or None where there is
    no table or it binds none."""
    if not os.path.exists(CAPTURED):
        return None
    with open(CAPTURED, encoding="utf-8") as handle:
        text = handle.read()
    try:
        return getattr(_captured_module(text, _shown(CAPTURED)), "GAME", None)
    except (Exception, SystemExit):  # a table that does not import names no game
        return None


def capture_families(entries=None) -> frozenset:
    """The families whose rules read captured water: the family of each
    catalog entry (``entries``, ``catalog.RULES`` when None) of a rule of
    :data:`CAPTURE_RULES`, its module and class both, since the catalog is
    the one way a run compiles a rule's cases."""
    rules = set(CAPTURE_RULES)
    if entries is None:
        entries = catalog_entries() or ()
    return frozenset(e.family for e in entries if (e.module, e.rule) in rules)


def _capture_first(game: str) -> str:
    return (f"run python tools/probe_machines.py --version {game} --family "
            f"{CAPTURES} first")


def capture_header_faults(game, bench) -> list:
    """The committed capture fixture where it names another game, driver or
    protocol than the run's: what gate 6 counts beside the family fixtures,
    and what a vendoring run refuses before any launch, as it does a
    family fixture (:func:`prelaunch_faults`). None where there is no
    capture fixture."""
    data = read_capture_fixture()
    if data is None:
        return []
    return [f"fixtures/machines/captured/{CAPTURES}.json names {key} "
            f"{data.get(key)!r}, and this run {wanted!r}: {_capture_first(game)}"
            for key, wanted in (("game", game), ("bench", bench), ("protocol", PROTOCOL))
            if data.get(key) != wanted]


def capture_reader_faults(families, game, bench) -> list:
    """Before any launch of a run that compiles a rule of
    :data:`CAPTURE_RULES` -- one of ``families`` is one of
    :func:`capture_families` -- the capture fixture and ``captured.GAME``
    must name the run's game, and the fixture its driver and protocol,
    since every stream cell such a rule lays is read off that table: a
    fault for each that does not, saying to run ``--family captures``
    first. ``[]`` for a run that compiles none of them, and for the capture
    run itself."""
    readers = sorted(set(families) & capture_families())
    if not readers:
        return []
    data = read_capture_fixture()
    faults = []
    what = f"the families {', '.join(readers)} read captured water, and"
    if data is None:
        faults.append(f"{what} fixtures/machines/captured/{CAPTURES}.json is not "
                      f"there: {_capture_first(game)}")
    else:
        faults += [f"{what} {fault}" for fault in capture_header_faults(game, bench)]
    table = captured_game()
    if table != game:
        faults.append(f"{what} {CAPTURED_PATH} names the game {table!r}, and this run "
                      f"{game!r}: {_capture_first(game)}")
    return faults


def capture_missing_faults() -> list:
    """A fault for each rule of :data:`CAPTURE_RULES` whose module is not
    there: what a capture run that vendors refuses before any launch, since
    it composes the capture fixture and ``captured.py`` whole, and would
    drop every unit of a rule it ran no case of. A development run notes
    them, as :func:`capture_cases` says and passes them over."""
    return [f"no {class_name} yet: heaton_voxel.craft.build.machines.{module_name} is "
            f"not there, and a {CAPTURES} run composes the capture fixture and "
            f"captured.py whole, so {class_name}'s units would be dropped"
            for module_name, class_name in CAPTURE_RULES
            if _module(module_name) is None]


def _asked_families(args) -> set:
    """The families a run's selectors name, read off the arguments and the
    catalog before any case is built: ``--all``'s every family of
    :func:`capture_families`, ``--family``'s own, and ``--rule``'s entry's."""
    entries = catalog_entries() or ()
    if args.all:
        return {e.family for e in entries}
    if args.family:
        return {args.family}
    return {e.family for e in entries if e.rule == args.rule}


def _is_margin(cell, size) -> bool:
    """Whether a box cell, layout-relative, is in the margin round
    a layout of ``size``."""
    return any(c < 0 or c >= n for c, n in zip(cell, size))


def _wet(text: str) -> bool:
    state = _state(text)
    return holds_fluid(state.name, state.properties)


def _left_open(text: str) -> bool:
    """Whether a placed state is one a capture may wet: any of the game's
    airs, or a water source."""
    state = _state(text)
    return state.name in AIR_BLOCKS or (
        state.name == "minecraft:water"
        and state.canonical().properties.get("level") == "0")


def capture_cells(case, trace) -> tuple:
    """``(changed, faults)`` of one capture trace: ``changed`` every cell
    of the box whose state the ``settled`` snapshot holds otherwise than
    the layout placed it, ``{local cell: state}`` in the rule's own cells
    (:func:`local_cell`), each state as ``state_text`` writes it; and a
    fault for each margin cell the water reached, and for each cell
    changed that the layout neither left air nor laid as a source."""
    size = _structure_size(case)
    snapshot = trace.get("snapshots", {}).get(CAPTURE_SNAPSHOT)
    what = f"{_what(case)} {case.local.name}"
    if snapshot is None:
        return {}, [f"gate 10: {what} took no {CAPTURE_SNAPSHOT!r} snapshot"]
    settled = _box_states(snapshot, size)
    placed = _placed_states(case, None, size)
    layout = case.layout_size
    changed, faults = {}, []
    for cell in sorted(settled, key=_yzx):
        now = settled[cell]
        was = placed.get(cell, _AIR)
        local = local_cell(case, cell)
        if _is_margin(cell, layout):
            if _wet(now):
                faults.append(f"gate 10: {what}: the margin cell {_cell_text(local)} "
                              f"holds {now}: the water left the layout")
            elif now != was:
                faults.append(f"gate 10: {what}: the margin cell {_cell_text(local)} "
                              f"holds {now}, where the layout left {was}")
            continue
        if now == was:
            continue
        if not _left_open(was):
            faults.append(f"gate 10: {what}: {_cell_text(local)} holds {now}, where the "
                          f"layout laid {was}, which is neither air nor a source")
            continue
        changed[local] = now
    return changed, faults


def _turned_cells(changed, frame) -> dict:
    """Frame 0's changed cells, local, with each state as the frame turns
    it: what the same capture leaves in ``frame``."""
    turn = Frame((0, 0, 0), frame[0], mirrored=frame[1])
    first = Frame((0, 0, 0), FRAMES[0][0], mirrored=FRAMES[0][1])
    return {cell: state_text(turn.state(first.unstate(BlockState.parse(text))))
            for cell, text in changed.items()}


def _first_unlike(found, wanted):
    """The first cell, in ``(y, z, x)`` order, where two ``{cell: state}``
    disagree, with each's state (None where it has none), or None."""
    for cell in sorted(set(found) | set(wanted), key=_yzx):
        if found.get(cell) != wanted.get(cell):
            return cell, found.get(cell), wanted.get(cell)
    return None


def tiled_capture(changed, tiles, count) -> dict:
    """``changed``, the cells a capture of ``tiles.count`` copies changed
    (``{local cell: state}``), as the same tiles at ``count`` copies would
    change them: a head cell where it is, a cell of a copy in every copy at
    ``count`` -- read off copy 0 alone, since the later copies are its own
    cells moved -- and a tail cell moved on with the count. A cell of the
    circuit in no copy and not in the tail is the head's, as ``Tiles``
    says, and so is a cell the circuit holds nothing in."""
    step = tuple(tiles.step)
    unit = set(map(tuple, tiles.unit))
    tail = set(map(tuple, tiles.tail))

    def move(cell, k):
        return tuple(c + k * s for c, s in zip(cell, step))

    copies = {move(cell, k): (cell, k) for cell in unit for k in range(tiles.count)}
    out = {}
    for cell, state in changed.items():
        if cell in tail:
            out[move(cell, count - tiles.count)] = state
        elif cell in copies:
            first, k = copies[cell]
            if k == 0:
                for j in range(count):
                    out[move(first, j)] = state
        else:
            out[cell] = state
    return out


class CaptureUnit(NamedTuple):
    """One captured unit, as ``captured.UNITS`` holds it under its digest."""

    #: The rule's class name, of :data:`CAPTURE_RULES`.
    rule: str
    #: The step of the sources circuit's tiles, or None where it declares
    #: none.
    step: tuple | None
    #: The counts its captures were settled at, least first; ``()`` where
    #: it declares no tiles.
    counts: tuple
    #: ``{local cell: state}``: every cell the water changed at the least
    #: count, frame 0.
    cells: dict


def capture_faults(judgments) -> tuple:
    """Gate 10, over every judgment of the family ``captures``: ``(faults,
    units)``. Each case must pass, leaving one trace, its ``settled``
    snapshot differing from the layout as placed only in cells it left
    air or laid as a source, with no cell of the margin wet
    (:func:`capture_cells`); every frame's changed cells must be frame 0's,
    turned; and, of the frame-0 cases of one tiling -- one rule's sources
    circuits whose own ``Tiles`` have one step and one unit, which must
    name one tiling digest -- each count's changed cells must be the least
    count's tiled to it (:func:`tiled_capture`), the least count's own
    included, since the table keeps its first copy alone.
    ``units`` maps each tiling's least count's pin -- a case with no tiles
    is its own unit -- to its :class:`CaptureUnit`."""
    faults = []
    frame0 = {}
    others = []
    for judgment in judgments:
        case = judgment.case
        what = f"{_what(case)} {case.local.name}"
        if len(judgment.traces) != 1:
            faults.append(f"gate 10: {what} left {len(judgment.traces)} traces, and a "
                          f"capture leaves one")
            continue
        # Its one trace is read whatever the verdict, so a capture that
        # failed its wake's count says where its water went too.
        changed, found = capture_cells(case, next(iter(judgment.traces.values())))
        faults += found
        if judgment.verdict != "pass":
            faults.append(f"gate 10: {what} is {judgment.verdict}, and a capture "
                          f"must pass")
            continue
        if found:
            continue
        key = (case.pin, case.local.digest())
        if (case.facing, case.mirrored) == FRAMES[0]:
            frame0[key] = (case, changed)
        else:
            others.append((key, case, changed))
    for key, case, changed in others:
        what = f"{_what(case)} {case.local.name}"
        if key not in frame0:
            faults.append(f"gate 10: {what} has no {_frame_name_of(FRAMES[0])} case "
                          f"to be turned from")
            continue
        try:
            wanted = _turned_cells(frame0[key][1], (case.facing, case.mirrored))
        except (Refused, NBTError, ValueError) as error:
            faults.append(f"gate 10: {what}: frame 0's water does not turn: {error}")
            continue
        unlike = _first_unlike(changed, wanted)
        if unlike is not None:
            cell, now, then = unlike
            faults.append(f"gate 10: {what} left {now or 'it as laid'} at "
                          f"{_cell_text(cell)}, where frame 0's turned leaves "
                          f"{then or 'it as laid'}")
    # A rule's tilings are grouped by what makes them one tiling -- the
    # rule, its tiles' step and unit cells -- and never by the tiling
    # digest alone: samples whose head or tail says something of their
    # count would each be a group of one, which nothing compares.
    groups: dict = {}
    digests: dict = {}
    for case, changed in frame0.values():
        rule, tiles = _CAPTURE.get(case.id, (case.rule, None))
        tiling = _TILING.get(case.id)
        if tiles is None or tiling is None:
            groups.setdefault(("pin", case.pin), []).append((1, case, changed, rule, None))
        else:
            key = ("tiling", rule, tuple(tiles.step),
                   tuple(sorted(map(tuple, tiles.unit), key=_yzx)))
            groups.setdefault(key, []).append((tiles.count, case, changed, rule, tiles))
            digests.setdefault(key, {}).setdefault(tiling[0], []).append(tiles.count)
    for key, found in sorted(digests.items()):
        if len(found) > 1:
            said = "; ".join(f"{digest[:12]} at {', '.join(map(str, sorted(counts)))}"
                             for digest, counts in sorted(found.items()))
            faults.append(f"gate 10: {key[1]}'s captures of one step and unit name "
                          f"{len(found)} tiling digests ({said}): its head or tail "
                          f"differs by count, and each count must be its first tiled")
    units = {}
    for _, members in sorted(groups.items()):
        members.sort(key=lambda member: member[0])
        count, first, changed, rule, tiles = members[0]
        if tiles is not None:
            # The least capture's own copies past the first must be its
            # first's, since the table keeps copy 0 alone.
            unlike = _first_unlike(changed, tiled_capture(changed, tiles, count))
            if unlike is not None:
                cell, now, then = unlike
                faults.append(f"gate 10: {_what(first)} at {count} left "
                              f"{now or 'it as laid'} at {_cell_text(cell)}, where its "
                              f"first copy, tiled, leaves {then or 'it as laid'}")
        for later, case, found, _, _ in members[1:]:
            if later == count:
                faults.append(f"gate 10: {_what(first)} and {_what(case)} are both its "
                              f"tiling at {count}")
                continue
            wanted = tiled_capture(changed, tiles, later)
            unlike = _first_unlike(found, wanted)
            if unlike is not None:
                cell, now, then = unlike
                faults.append(f"gate 10: {_what(case)} at {later} left "
                              f"{now or 'it as laid'} at {_cell_text(cell)}, where "
                              f"{_what(first)} at {count}, tiled, leaves "
                              f"{then or 'it as laid'}")
        units[first.pin] = CaptureUnit(
            rule, None if tiles is None else tuple(tiles.step),
            () if tiles is None else tuple(m[0] for m in members),
            dict(sorted(changed.items(), key=lambda item: _yzx(item[0]))))
    return faults, dict(sorted(units.items()))


def _frame_name_of(frame) -> str:
    return frame[0] + (", mirrored" if frame[1] else "")


def gate10_line(captures: int, units: int) -> str:
    """The line a capture run ends with."""
    return f"gate 10: {captures} captures, {units} units"


def _unit_cell(digest, cell) -> tuple:
    """A captured unit's cell as ``captured.UNITS`` keys it: a tuple of
    three ints, never a bool, which ``Part.stream`` looks it up by. An
    ``NBTError`` naming the unit and the cell otherwise."""
    if not isinstance(cell, tuple) or len(cell) != 3 or any(
            type(value) is not int for value in cell):
        raise NBTError(f"the captured unit {digest[:12]}'s cell {cell!r} is no tuple "
                       f"of three whole numbers, and captured.py keys its cells by one")
    return cell


def _said_whole(state: str) -> bool:
    """Whether a state's text says every property it has, as
    ``str(BlockState)`` gives a canonical state: water with its level, and
    never a bare id that stands for a default."""
    try:
        return state == state_text(BlockState.parse(state))
    except (NBTError, ValueError):
        return False


def compose_captured(game, units) -> str:
    """The text of ``captured.py``: a docstring, ``GAME`` and ``UNITS``,
    data alone, importing nothing; ``UNITS[digest] = (rule, step, counts,
    {cell: state})``, digests sorted and each unit's cells in ``(y, z, x)``
    order. Each cell is written as a tuple of three ints and each state as
    the text it is given, which :func:`capture_cells` gives as
    ``str(BlockState)`` of the canonical state, a water cell's level said;
    a cell that is no tuple of three ints, or a state that is no text,
    raises ``NBTError``, and a bare id is :func:`captured_readback_faults`'
    to refuse."""
    lines = ['"""The water the game made of the sources each water rule lays.',
             "",
             "Generated by ``python tools/probe_machines.py --version "
             f"{game} --family",
             f"{CAPTURES}`` from ``fixtures/machines/captured/{CAPTURES}.json``: "
             "never edit it",
             "by hand. ``UNITS`` maps the layout digest of each sources-only "
             "layout",
             "the game settled to ``(rule, step, counts, cells)``: the rule's "
             "class",
             "name, its tiles' step (None where it declares none), the counts "
             "its",
             "captures were settled at, and each cell the water changed at "
             "the least",
             "of them, in the rule's own cells, to the state the game left "
             "there. A",
             "leaf: it imports nothing.",
             '"""',
             "",
             "#: The game the table was settled in.",
             f"GAME = {_literal(game)}",
             "",
             "#: Each captured unit by the layout digest of its sources-only "
             "layout:",
             "#: ``(rule, step, counts, {cell: state text})``."]
    if not units:
        lines.append("UNITS = {}")
    else:
        lines.append("UNITS = {")
        for digest, unit in sorted(units.items()):
            lines.append(f"    {_literal(digest)}: (")
            lines.append(f"        {_literal(unit.rule)}, {_literal(unit.step)}, "
                         f"{_literal(tuple(unit.counts))}, {{")
            cells = [(_unit_cell(digest, cell), state) for cell, state in unit.cells.items()]
            for cell, state in sorted(cells, key=lambda item: _yzx(item[0])):
                if not isinstance(state, str):
                    raise NBTError(f"the captured unit {digest[:12]} holds {state!r} at "
                                   f"{cell}, and captured.py holds a state's text")
                lines.append(f"            {_literal(cell)}: {_literal(state)},")
            lines.append("        }),")
        lines.append("}")
    return "\n".join(lines) + "\n"


def captured_readback_faults(text: str, game, units) -> list:
    """The composed ``captured.py`` read back before it is written: it
    parses; its body is its docstring and one binding each of ``GAME`` and
    ``UNITS``, and nothing imported or bound besides; imported, it answers
    ``game`` and ``units`` entry for entry; every cell it keys is a tuple
    of three ints, never a bool, which ``==`` would take for 0 or 1; every
    state it holds is water the game's block list has, written as
    ``state_text`` writes it, so a water cell's level is said and no state
    is a bare id; and its text says no word ``tests/test_machine_words.py``
    bars."""
    import ast
    faults = []
    try:
        tree = ast.parse(text)
    except SyntaxError as error:
        return [f"the composed captured.py does not parse: {error}"]
    body = list(tree.body)
    if body and isinstance(body[0], ast.Expr) and isinstance(
            getattr(body[0], "value", None), ast.Constant) \
            and isinstance(body[0].value.value, str):
        body = body[1:]
    bound = []
    for node in body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 \
                and isinstance(node.targets[0], ast.Name):
            bound.append(node.targets[0].id)
        else:
            faults.append(f"the composed captured.py holds a {type(node).__name__} "
                          f"statement, and it binds GAME and UNITS alone")
    if bound != ["GAME", "UNITS"]:
        faults.append(f"the composed captured.py binds {bound}, and it binds GAME and "
                      f"UNITS once each")
    if any(isinstance(node, (ast.Import, ast.ImportFrom)) for node in ast.walk(tree)):
        faults.append("the composed captured.py imports, and it is a leaf")
    if faults:
        return faults
    try:
        module = _captured_module(text, "<composed captured.py>")
    except (Exception, SystemExit) as error:  # whatever the text raises, said
        return [f"the composed captured.py does not import: {error!r}"]
    if module.GAME != game:
        faults.append(f"the composed captured.py names the game {module.GAME!r}, and "
                      f"the run {game!r}")
    wanted = {digest: (unit.rule, unit.step, tuple(unit.counts), dict(unit.cells))
              for digest, unit in units.items()}
    if module.UNITS != wanted:
        faults.append("the composed captured.py's UNITS is not the capture's units")
    from heaton_voxel.craft.blockinfo import check_state
    for digest, unit in sorted(module.UNITS.items()):
        for cell in unit[3]:
            try:
                _unit_cell(digest, cell)
            except NBTError as error:
                faults.append(f"the composed captured.py: {error}")
        for cell, state in sorted(unit[3].items(), key=lambda item: repr(item[0])):
            if not isinstance(state, str):
                faults.append(f"the composed captured.py's unit {digest[:12]} holds "
                              f"{state!r} at {cell}, which is no state's text")
                continue
            if not _said_whole(state):
                faults.append(f"the composed captured.py's unit {digest[:12]} holds "
                              f"{state} at {cell}, which does not say every property "
                              f"its state has: a water cell's level is said, never "
                              f"left a bare id")
                continue
            try:
                parsed = check_state(state)
            except (Refused, NBTError, ValueError) as error:
                faults.append(f"the composed captured.py's unit {digest[:12]} holds "
                              f"{state} at {cell}, which the game does not have: {error}")
                continue
            if state != state_text(parsed) or not holds_water(parsed.name,
                                                               parsed.properties):
                faults.append(f"the composed captured.py's unit {digest[:12]} holds "
                              f"{state} at {cell}, which is no water state written "
                              f"whole")
    from tests.test_machine_words import scan_source, unexcused
    for finding in unexcused(scan_source(text, path=CAPTURED_PATH)):
        faults.append(f"the composed captured.py says a barred word: {finding}")
    return faults


def capture_fixture_readback_faults(text: str, header, judgments, units) -> list:
    """The composed capture fixture read back before anything is written:
    it parses as the family fixtures do (format 1, family ``captures``, the
    run's header), holds a record for every judgment, and each unit's
    least count's record's trace, read from the text, changes the cells
    the unit holds."""
    try:
        data = json.loads(text)
    except ValueError as error:
        return [f"the composed capture fixture does not parse: {error}"]
    faults = []
    if data.get("format") != 1 or data.get("family") != CAPTURES:
        faults.append(f"the composed capture fixture is format {data.get('format')!r} "
                      f"of {data.get('family')!r}, and it is format 1 of {CAPTURES}")
    for key in _HEADER_KEYS:
        if data.get(key) != header.get(key):
            faults.append(f"the composed capture fixture names {key} "
                          f"{data.get(key)!r}, and the run {header.get(key)!r}")
    records = {(r["pin"], r["facing"], r["mirrored"], r["scenario"]): r
               for r in data.get("cases", [])}
    cases = {}
    for judgment in judgments:
        case = judgment.case
        key = (case.pin, case.facing, case.mirrored, case.local.digest())
        if key not in records:
            faults.append(f"the composed capture fixture holds no record of "
                          f"{_what(case)} {case.local.name}")
        if (case.facing, case.mirrored) == FRAMES[0]:
            cases[case.pin] = (case, records.get(key))
    for digest, unit in sorted(units.items()):
        case, record = cases.get(digest, (None, None))
        if record is None:
            faults.append(f"the composed capture fixture holds no record of the unit "
                          f"{digest[:12]}")
            continue
        trace = data.get("traces", {}).get(record.get("trace"))
        if trace is None:
            faults.append(f"the composed capture fixture holds no trace of the unit "
                          f"{digest[:12]}")
            continue
        changed, found = capture_cells(case, trace)
        if found or changed != dict(unit.cells):
            faults.append(f"the composed capture fixture's trace of the unit "
                          f"{digest[:12]} does not change the cells its table holds")
    return faults


def _stood() -> dict:
    """``{path: sha256 or None}`` of ``proven.py`` and every family
    fixture: what a capture run must leave as they stood."""
    paths = [PROVEN] + [fixture_path(family) for family in committed_families()]
    found = {}
    for path in paths:
        try:
            with open(path, "rb") as handle:
                found[path] = hashlib.sha256(handle.read()).hexdigest()
        except FileNotFoundError:
            found[path] = None
    return found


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
    its circuit declares tiles; ``groups_met`` -- how many groups its
    copies split into -- where it keeps fewer (:func:`recorded_groups`): a
    failing case whose trace is chance, past :data:`CHANCE_GROUPS`; and,
    under H1 (DESIGN 2.5), ``plan`` -- the scenario's plan fields that are
    not their defaults and the three it derives
    (``Scenario.plan_record()``) -- where it names any, and
    ``containment`` -- every trip its copies met and their end sweeps
    summed (:meth:`_Judge.containment`) -- where a copy swept or tripped;
    and ``stage``, true, where the case is of a declared stage
    (:func:`is_stage`), so no record of a signal case moves."""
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
    plan = case.scenario.plan_record()
    if plan is not None:
        record["plan"] = plan
    if judgment.containment is not None:
        record["containment"] = judgment.containment
    if is_stage(case):
        record["stage"] = True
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


def staged_table(families) -> dict:
    """``{pin: ((facing, mirrored, (stage names, ...)), ...)}`` over every
    fixture, ``{family: parsed}``: for each pin and frame a record of which
    says ``"stage": true``, the scenario names of its stage records, sorted,
    the frames in ``FRAMES`` order and the pins sorted -- what
    ``proof.proof_of`` reads as ``staged=`` and says ``run, staged``. ``{}``
    where no record is a stage, as none committed is."""
    found: dict = {}
    for data in families.values():
        for record in data.get("cases", []):
            if record.get("stage") is True:
                found.setdefault(record["pin"], {}).setdefault(
                    (record["facing"], record["mirrored"]), set()).add(
                    record["scenario_name"])
    order = {frame: index for index, frame in enumerate(FRAMES)}
    return {pin: tuple((facing, mirrored, tuple(sorted(names)))
                       for (facing, mirrored), names in sorted(
                           frames.items(), key=lambda item: order[item[0]]))
            for pin, frames in sorted(found.items())}


def compose_proven(families, header) -> str:
    """``proven.py``'s text from every family fixture, ``{family: parsed}``,
    and the header they share (``game``, ``data_version``, ``features``,
    ``disabled``, ``bench``): ``VERDICTS`` aggregated as
    ``scenario.fixture_verdicts`` aggregates each fixture, one verdict a pin
    and frame in ``FRAMES`` order, fails included; ``PLAYED`` the union of
    every passing case's play; after it, where any record carries a class
    digest, ``CLASSES``, :func:`class_table`'s; and last, where any record
    carries a tiling digest, ``TILINGS``, :func:`tiling_table`'s; and after
    that, where any record says ``"stage": true``, ``STAGED``,
    :func:`staged_table`'s. Keys
    sorted and sets written sorted, so the text is a function of the
    fixtures alone, and fixtures whose records carry no tiling or stage
    compose the text they did before any did. Raises :class:`NBTError` for one layout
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
    staged = staged_table(families)
    if staged:
        lines += [
            "",
            "#: Every turn and hand at which a vendored verdict's rule declares",
            "#: stages, by the layout digest it pins: the scenarios of it that",
            "#: bring mobs, run one copy an execution at ten interior classes.",
            "STAGED: dict = {",
        ]
        for pin, frames in staged.items():
            lines.append(f"    {_literal(pin)}: (")
            lines += [f"        {_literal(entry)}," for entry in frames]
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
    (:func:`tiling_table`), field for field, its ``STAGED`` -- there where
    any record says ``"stage": true`` -- the fixtures' stages
    (:func:`staged_table`), and its text must say none of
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
    wanted = staged_table(families)
    found = getattr(module, "STAGED", None)
    if found is None and wanted:
        faults.append("the composed proven.py defines no STAGED table, and the "
                      "fixtures' records mark stages")
    elif found is not None and found != wanted:
        faults.append("the composed proven.py's STAGED is not the fixtures' stages")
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
    if family == CAPTURES:
        return capture_cases(data_version)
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
        if args.family not in ("bench", CAPTURES) + RIG_FAMILIES and not any(
                e.family == args.family for e in catalog_entries() or ()):
            raise NBTError(f"--family {args.family}: no such family; the families are "
                           f"bench, parts, motion and those of "
                           f"craft.build.machines.catalog, and {CAPTURES}, which runs "
                           f"alone")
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
        # The batches of an environment other than the bench's own, each by
        # name, so the pack defines it as its environment; a launch of the
        # bench's own batches alone hands none, and calls as it always did.
        named = plan.get("environments") or {}
        harness = game_harness.run(tests, args.version, repeat=repeats, keep=keep,
                                   memory=_heap(args), timeout=bound,
                                   **({"environments": dict(named)} if named else {}))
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
                faults += environment_faults(result, case.scenario.plan.environment,
                                             case.scenario.plan.dimension)
                faults += await_faults(result, case.scenario.clock)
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
    verdict, since a launch that finishes reads the same at any bound.
    The executions of a case that reads the clock take turns, so its ticks
    add up: :data:`LAUNCH_SECONDS_PER_SERIAL_TICK` more for each of the
    plan's ``"serial_ticks"``, none for a plan with none."""
    seconds = (game_harness.TIMEOUT + LAUNCH_SECONDS_PER_CHUNK * plan["chunks"]
               + LAUNCH_SECONDS_PER_BATCH * len(plan["batches"])
               + LAUNCH_SECONDS_PER_SERIAL_TICK * plan.get("serial_ticks", 0))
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


def _conclude_captures(cases, judgments, faults, findings, account, header, game,
                       replace, stood, *, vendor: bool) -> int:
    """The end of a ``--family captures`` run: gate 10 over its judgments
    (:func:`capture_faults`), gate 5 against the committed capture
    fixture, then the capture fixture and ``captured.py`` composed and both
    read back before either is written, the fixture first. It composes no
    family fixture and never ``proven.py``, and says they stood as they
    were (``stood``, :func:`_stood` before the launches)."""
    judged = [judgments[case.id] for case in cases if case.id in judgments]
    gate10, units = capture_faults(judged)
    faults = list(faults) + gate10
    records = [case_record(judgment) for judgment in judged]
    faults += same_case_faults(records, read_capture_fixture(), game, replace,
                               cases=[judgment.case for judgment in judged])
    outputs = []
    if not faults:
        try:
            text = compose_family(CAPTURES, header, judged)
        except NBTError as error:
            faults.append(str(error))
        else:
            try:
                table = compose_captured(game, units)
            except NBTError as error:
                faults.append(str(error))
            else:
                faults += capture_fixture_readback_faults(text, header, judged, units)
                faults += captured_readback_faults(table, game, units)
                outputs = [(capture_fixture_path(), text), (CAPTURED, table)]
    code = conclude(outputs, faults, findings, vendor=vendor)
    moved = [path for path, digest in _stood().items() if stood.get(path) != digest]
    for path in moved:
        print(f"  fault: {_shown(path)} moved during a capture run, which composes it "
              f"never")
    if moved:
        code = 1
    else:
        print(f"proven.py and {len(stood) - 1} family fixtures stood as they were")
    if account.get("cases"):
        print(account_line(account))
    if account.get("planned"):
        print(gate9_line(account))
    print(gate10_line(len(judged), len(units)))
    return code


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--version", required=True,
                        help="an installed game version, e.g. 26.3")
    chosen = parser.add_mutually_exclusive_group()
    chosen.add_argument("--all", action="store_true", help="every family")
    chosen.add_argument("--family", help="one family: bench, parts, motion, captures "
                                         "(alone, first), or a catalog family")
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
        # A run that compiles a rule reading captured water is refused
        # before its cases are built off a table of another game or driver.
        readers = capture_reader_faults(_asked_families(args), game, bench)
        if not readers:
            cases, families = select(args, data_version)
            readers = capture_reader_faults(
                {case.family for case in cases} | set(families), game, bench)
    except NBTError as error:
        print(f"refused: {error}")
        first = _contents_first(error, data_version, game)
        if first is not None:
            print(f"  {first}")
        return 1
    if readers:
        for fault in readers:
            print(f"  refused: {fault}")
        print("refused before any launch: nothing run, nothing written")
        return 1
    # The capture family runs alone and composes no family fixture.
    capture_run = tuple(families) == (CAPTURES,)
    refusals = [fault for case in cases for fault in runnable_faults(
        case, data_version, repeats=1 if args.quick else args.repeats)]
    refusals += stage_faults(cases)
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
    # A capture run composes none of the family fixtures, so their game and
    # driver are not asked of it; every other run counts the capture
    # fixture among those gate 6 holds to one game and driver.
    untouched = {} if capture_run else {
        family: read_fixture(family) for family in committed_families()
        if family not in ran_families}
    early = prelaunch_faults(untouched, game, bench)
    if capture_run:
        early += capture_missing_faults()
    else:
        early += capture_header_faults(game, bench)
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
                          f"{[len(run['players']) for run in p.test.runs]}"
                          + (f", stands {p.case.scenario.players} a copy"
                             if p.case.scenario.players else "")
                          + (", a stage" if is_stage(p.case) else ""))
        print("a dry run: nothing run, nothing written")
        return 0

    stood = _stood() if capture_run else {}
    table = None
    faults: list = []
    if "bench" in ran_families and not args.quick:
        print(f"calibrating {game}: two launches")
        table, calibration = calibrate(args.version, args.keep, args.heap)
        faults += calibration
        _print_table(table)
        if vendor:
            faults += calibration_faults(table, reach)
        # A run that would vendor cannot pass with a calibration fault, so
        # it stops here rather than after its launches: the 26.4.1 --all of
        # 2026-12-20 found one in its first minutes, on a machine too busy
        # for the lone cluster's chunks to come ready, and ran its 17 hours
        # of launches before refusing on it.
        if faults and vendor:
            for fault in faults:
                print(f"  refused: {fault}")
            print("refused before any launch: the calibration did not pass; "
                  "nothing run, nothing written")
            return 1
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
        faults += gate9_faults(judging, account)
    staged_faults, staged_frames, stage_count = gate11_faults(judgments.values())
    faults += staged_faults
    print("verdicts:")
    for judgment in judgments.values():
        _print_judgment(judgment)
    if capture_run:
        return _conclude_captures(cases, judgments, faults, findings, account, header,
                                  game, replace, stood, vendor=vendor)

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
    headers = {family: {key: data.get(key) for key in _HEADER_KEYS}
               for family, data in every.items()}
    # The capture fixture is held to the same game and driver, and never
    # composed into proven.py.
    captured_fixture = read_capture_fixture()
    if captured_fixture is not None:
        headers[f"captured/{CAPTURES}"] = {key: captured_fixture.get(key)
                                           for key in _HEADER_KEYS}
    driver += driver_faults(headers)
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
    if account.get("planned"):
        print(gate9_line(account))
    if staged_frames:
        print(gate11_line(staged_frames, stage_count))
    return code


if __name__ == "__main__":
    sys.exit(main())
