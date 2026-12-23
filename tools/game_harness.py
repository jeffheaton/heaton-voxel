#!/usr/bin/env python3
"""Run machines in the game's own headless test server and read back what it did.

The 26.3 jar ships the game's test framework: ``net.minecraft.gametest``
starts a real server with no window and no network, places structures from
a data pack, runs a test function on each, and reports. This module is the
Python half of a harness built on it; ``tools/gametest/Bench.java`` is the
game half. A *case* is a structure this library writes (a
:class:`~heaton_voxel.schem.Schematic`, saved as a vanilla structure file)
and a list of *steps* the driver performs on it tick by tick: snapshot the
structure, wake it (one block update everywhere), pull a lever, wait, record
a cell, and so on. The driver writes one result file per execution and
always lets the test pass, so a misbehaving machine is data and only a
missing result is the harness failing.

It is development tooling, like the probes beside it: it needs the game
installed, and nothing in the test suite or the package runs it.

What the test runner does to a structure, read off the 26.3 bytecode and
the reason for the shape of every case:

* the structure's cells are placed as an offline write leaves a chunk -- no
  neighbor update, no shape update, no ``onPlace`` -- and its block
  entities are loaded from the file;
* the runner then fences the structure with barrier blocks (which conduct)
  using full updates, so every cell on the structure's six faces gets a
  neighbor and a shape update; calls ``setChanged`` on every block entity
  (which notifies a comparator beside it); deletes every scheduled tick and
  block event in the box; and starts the function ``setup_ticks + 2`` ticks
  later.

So a case keeps one inert cell on all six sides of what it judges, and its
first step records every state.

Two protocols share the driver. Protocol 1 is phase 0's: a :class:`Case`
is a structure the runner places itself, and one execution performs the
case's steps on it (its ops are listed last). Protocol 2 is the machine
bench's, which ``tools/probe_machines.py`` drives:

* a :class:`CopiesCase` is a *token* test -- its test instance names the
  jar's 1x1x1 ``minecraft:empty`` -- whose structure the driver places
  itself, as many copies as the plan lists, at absolute positions computed
  before the launch. The runner draws its own corner at random each launch,
  so only positions planned here can walk a layout through the hash classes
  that fix the game's update orders. Every repeat (``run``) has its own
  entry of ``runs``: the copies and the mock players that execution stands;
* a :class:`CalibrationCase` forces clusters of fresh chunks, stands mock
  players, and times how long each cluster takes to pass the runner's own
  readiness test, which is what the planner's player spacing is set from;
* a :class:`SweepCase` asks one question of each of its cases, in one
  execution. ``SWEEP_ANSWERS`` lists the kinds there are: ``entities``,
  which ``tools/probe_contents.py`` asks and the driver answers itself,
  placing nothing, and ``asks``, the level stage's, which
  ``tools/probe_level.py`` asks and ``tools/gametest/LevelStage.java``
  answers. The driver hands every kind but ``entities`` to that file's
  ``LevelStage.create``, loaded by name beside ``Bench.java``, so the
  driver compiles alone and a launch that asks no such kind never compiles
  the level stage; a kind it answers with nothing, or where it is not
  there, is refused by name.

A :class:`CopiesCase` may also carry a ``plan``, the driver's four plan
fields (``PLAN_FIELDS``: ``entities``, ``reach``, ``explosive``,
``clock``), written into its input only where each is not the driver's
default, and a ``dimension`` its test instance names only where it is not
the overworld; a case with neither writes the input and instance every
case wrote before them. Its ``environment`` is a batch's id, whose
definition is the bench's own or one of ``ENVIRONMENTS`` (``bench``,
``night_spawn``, ``noon_spawn``, ``turning``, ``ticking``,
``no_conversion``), each the bench's rules with its own on top.

A protocol-2 execution forces every chunk under its copies and each
player's own chunk, stands its players (each move registered with the chunk
map), awaits readiness within ``await_seconds`` of wall clock -- the server
ticks without waiting, so a wait on the world is a condition and its bound
is in seconds -- then places every copy in one tick, as the runner places a
structure but with no barriers and no setup ticks, and performs the steps
on every copy in lockstep. Its steps (``STEP_OPS``; cells relative to the
layout's ``(0, 0, 0)``, which is ``at`` plus ``MARGIN``; a ``label`` is
echoed into the event):

============  =========================================  ==============================
op            parameters                                 does
============  =========================================  ==============================
snapshot      ``name``                                   every state and block entity
wake          ``settle`` (20)                            one update for every cell,
                                                         then ``settle`` ticks watched
record        ``at``                                     the state, and block entity,
                                                         and a container's items
wait_until    ``at`` with any of ``props``, ``block``    holds until the cell holds
              and ``holds``, or ``from`` and ``to``      them, or the box the items,
              with ``loose``; ``timeout``                or ``timeout`` ticks after
                                                         the last stimulus
watch         ``first``, ``then`` (each ``at``,          the first tick each holds,
              ``props``, ``block``), ``timeout``         or the timeout
use           ``at``                                     pull the lever
press         ``at``                                     press the button
pulse         ``at``, ``ticks``                          a redstone block, then back
drop          ``at``, ``item``, ``count`` (1)            an item entity, at rest
time          ``time``                                   the overworld clock
wait          ``ticks``                                  the steps held
sample        ``name``, ``cells``, ``every``, ``ticks``  rows of states, in the
                                                         background
put           ``at``, ``item``, ``count``, ``slot``      a player's put into the
                                                         container there
loose         ``from``, ``to``                           the item entities in the
                                                         box, counted by item
still         ``timeout``                                holds until the box reads
                                                         still twice running, or
                                                         ``timeout`` ticks after the
                                                         last stimulus
random_tick   ``from``, ``to``, ``ticks``, ``until``     the box random-ticked once a
              (``at``, ``block``), optional              tick, in the background
spawn         ``name``, ``type``, ``at``, ``nbt``,       entities made at the cell,
              ``count``, ``finalize``, ``free_will``,    keyed ``spawned:<name>``
              ``rebase``
player        ``at``, or ``remove``                      a mock player stood there,
                                                         or taken away
hurt          a filter, ``amount``, ``by``               each living match hurt by a
                                                         player, a fall or generic
use_item      ``at``, ``item``, ``face``                 the item used as the player
                                                         uses it
ride          ``key``, or ``dismount``                   the player mounts the keyed
                                                         entity, or gets off
effect        ``id``, ``ticks``, ``amplifier``           an effect on the player
raid          ``at``                                     a raid started there by the
                                                         player
place         ``at``, ``state``                          the state written with a
                                                         full update
biome         ``biome``, ``in``                          the biome filled over a box
structure     ``id``, ``in``                             a structure's start over a
                                                         box, for the spawn rules
count         ``name``, ``entities`` (a filter),         the entities a filter takes,
              ``xp``                                     counted, by type and key
discard       a filter                                   each match discarded
============  =========================================  ==============================

A ``holds`` is ``{"item", "count"}``: the container at ``at`` holds exactly
``count`` of ``item``, or of every item together where ``item`` is null. A
``loose`` is the same of the item entities whose boxes meet the box from
``from`` to ``to``. Items are counted by their ids, components aside.

``use``, ``press``, ``pulse``, ``drop``, ``time``, ``put`` and
``random_tick`` are stimuli, and of H1's ops ``spawn``, ``hurt``,
``use_item``, ``ride``, ``raid``, ``place``, ``biome``, ``structure``,
``effect`` and ``discard`` (``player`` and ``count`` are not): each copy's last
stimulus becomes that tick, and a ``wait_until``, ``watch`` or ``still``
counts its window from it, where it names no ``window`` of its own. A use or press that
finds no lever or button, a pulse at a block entity, or a put that finds
no container or one that does not take the stack, is recorded as not done
(a put saying why): the machine's failure, never the harness's. An op not
listed is refused by name. ``RESERVED_OPS`` names the ops a later phase is
to bring, each refused by name until it does, and holds none today: H1
built the two it held.

A ``random_tick`` gives the box random ticks, which the bench's rules
otherwise hold at none (``random_tick_speed`` 0): from the call after the
step's, once a game tick and before the samples, every cell of the box in
``y``, ``z``, ``x`` order whose state ``isRandomlyTicking()`` is handed
``state.randomTick(level, pos, level.getRandom())`` -- a block's tick, never
a fluid's. Each copy's growth ends at the step's tick plus ``ticks`` (1 to
the driver's ``MAX_TICKS``, 240000, which bounds every tick count a step
takes), as a ``wait`` of ``ticks`` ends, so the box takes ``ticks - 1``
random ticks; or sooner, in the tick its ``until`` cell holds that block
(an id the game has, written whole), read after the box was ticked. An
execution does not end while one runs. It runs in the driver's call, after
the level's whole tick, while the game's own random ticks fall between its
scheduled ticks and its block events (``ServerLevel.tick``, javap 26.3), so
a growth and a stroke inside one game tick are never shown in the game's own
order. A windowed step after it is the execution's: it ends when every copy
has met it or run out its window, and the next step begins for all of them
together.

A copy reads *still* when no cell of its box, margin included, holds a
``moving_piston`` and no block or fluid tick is scheduled in the box. A
``still`` takes its first reading in the tick it is performed and one each
tick after, and is satisfied at the first of two still readings running,
if that falls no later than ``timeout`` ticks after the copy's last
stimulus; the copy is then done a tick after it, and otherwise a tick past
the window, unsatisfied (where the first reading already falls past the
window, it is done at once). Two readings, because a block event the
stimulus queues runs at the next level tick and no reading can see the
queue: what it starts shows at the next reading as a moving piston or a
scheduled tick, so a still reading followed by another is a box nothing is
about to move. A lever beside a piston, pulled at tick 20, reads still at
20, moving at 21 and 22, and still at 23 and 24: satisfied at 23. It does
not see what a container holds, an entity in flight (a pushed block of
sand falling among them), or a ``pulse`` still standing; a scenario that
needs those waits for them by their own steps. Its event gives ``since``,
``satisfied`` (the tick, or null) and the ``moving`` pistons and
``pending`` ticks at the copy's last reading.

A protocol-2 result, ``out/<id>#<run>.json``, is compact JSON: a header
(``protocol``, ``id``, ``run``, ``mode``, ``game``, ``data_version``,
``features``, ``disabled``, ``dimension``, ``test_origin``, and
``environment``, the game rules off their defaults and the clock and
weather as the level held them), ``faults`` (every harness fault the
driver met), ``players``, ``await``, and per mode ``copies`` (each with
``label``, ``at``, ``reference``, ``hash``, ``set_order``,
``occupied_before``, ``events``, ``snapshots`` and ``samples``),
``clusters`` (each with ``label``, ``ready_tick``, ``ready_seconds`` --
null when never ready -- and how many of its ``chunks`` were ``ticking``
and had their ``entities`` loaded at the end) or, for a sweep of a kind
the driver answers, ``answers``, one a case in the order asked.
:func:`check_run` holds a launch to all of it.

A copy's events say what each step found. A ``put`` says whether it was
``done``, what it ``found`` and what the slot held ``before``, and why
where it was not done. A ``record`` at a container and a ``holds``
condition give the container's ``items``, and a ``loose`` and a box
condition the box's as ``loose``, each ``{id: count}``. A ``wake`` gives
under ``contents`` every block entity whose saved data changed, and a
copy's ``_placed`` snapshot gives the ``entities`` it placed, each of
those two only where there is one, so a copy that holds neither comes
back as it did before phase 2 brought them.

Protocol 1's steps are phase 0's, and run as they ran then: ``snapshot``,
``wake`` (the structure, or an absolute box where it names ``from`` and
``to``), ``record``, ``pull``, ``press``, ``pulse``, ``set_time``,
``wait`` and ``spawn_watch``, and, at absolute cells, ``await_ticking``
(until the chunks under its box tick), ``read_abs``, ``pull_abs``,
``force_abs``, ``player_abs``, ``place_abs`` and ``snapshot_abs``. Phase 2
added two more at absolute cells, for reading back a world this library
wrote, which ``run(seed=)`` loads, the core set's third group one, for
growing what stands there, and H1 three, for making, taking away and
hurting entities there; none changes the others:

===============  =========================================  ==============================
op               parameters                                 does
===============  =========================================  ==============================
put_abs          ``at``, ``item``, ``count``, ``slot``      protocol 2's ``put`` there,
                                                            recording ``done`` and, where
                                                            it was not, ``why``
entities_abs     ``from``, ``to``                           every entity in the box, as
                                                            a copy's ``_placed`` snapshot
                                                            records its own
random_tick_abs  ``from``, ``to``, ``ticks``, ``until``     protocol 2's ``random_tick``
                 (``at``, ``block``), optional              there; the run does not end
                                                            while it runs
spawn_abs        ``type``, ``at``, ``nbt``, ``count``,      protocol 2's ``spawn`` there,
                 ``finalize``, ``free_will``, ``rebase``    recording the UUIDs made;
                                                            nothing that explodes
discard_abs      ``type``, ``from``, ``to``, ``where``      protocol 2's ``discard`` over
                                                            the box, counted by type
hurt_abs         ``type``, ``from``, ``to``, ``where``,     protocol 2's ``hurt`` over
                 ``amount``, ``by``                         the box, ``by`` a player the
                                                            last ``player_abs``
===============  =========================================  ==============================

Usage::

    python tools/game_harness.py --version 26.3 --smoke

runs the game's own ``minecraft:always_pass`` test and reports how long the
server took to start, which is the first thing to know on a new machine.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
# The only XML read is the game's own report, written moments ago.
import xml.etree.ElementTree as ElementTree  # nosec B405
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import NamedTuple

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)
sys.path.insert(0, os.path.join(REPO_ROOT, "tools"))

from generate_block_defaults import JRE, game_classpath  # noqa: E402

BENCH_JAVA = os.path.join(REPO_ROOT, "tools", "gametest", "Bench.java")
NAMESPACE = "heaton_voxel"
PACK = "heaton_voxel_bench"

#: The protocol of the machine bench's cases; a :class:`Case` speaks 1.
PROTOCOL = 2
#: One inert cell on all six sides of every copy's layout (the structure a
#: :class:`CopiesCase` carries is its layout inside this margin).
MARGIN = 1
#: A token test's structure: the jar's own 1x1x1 air.
TOKEN_STRUCTURE = "minecraft:empty"
#: A token test's ``max_ticks``, the runner's timeout. The driver bounds its
#: own waits in seconds, since the server ticks without waiting and a
#: region's chunks can take tens of thousands of ticks to come ready.
TOKEN_MAX_TICKS = 1_000_000
#: The seconds :func:`run` lets a server run before it stops it, where the
#: caller names no ``timeout``: a bound against a server that hangs, never a
#: measure of a launch. Every small launch fits it -- a family's own run, a
#: calibration, a bench over a world -- but a launch's time grows with what
#: it forces, so a caller that plans a large launch passes a bound worked
#: out from its plan (``probe_machines.launch_bound``): at this bound
#: ``--all`` over the fourteen committed families, 194 batches and 363,402
#: chunks a launch, was stopped twice on 2026-12-01 with about half its
#: cases back.
TIMEOUT = 1800.0
#: The JVM flag every server is started with: it ends the server at its first
#: ``OutOfMemoryError``, with exit code 3. Without it a server whose heap ran
#: out goes on with whatever threads the error met dead, and its exit code
#: need not say so. A launch of 200 cases at 4G on 2026-11-28 lost the
#: threads that save chunks and then its server thread itself, finished no
#: further test, wrote no report and exited 0: the game's test main returns
#: once it has started the server thread (``GameTestMainUtil.runGameTestServer``,
#: javap 26.3), so the JVM's status is 0 however that thread ends.
EXIT_ON_OUT_OF_MEMORY = "-XX:+ExitOnOutOfMemoryError"
#: What the JVM's log holds wherever an ``OutOfMemoryError`` was thrown: the
#: game's own stack traces, or ``Terminating due to
#: java.lang.OutOfMemoryError: ...`` where the flag above ends the server.
OUT_OF_MEMORY = b"java.lang.OutOfMemoryError"
_STAMP = re.compile(r"\[[^\]]*\](?: \[[^\]]*\])?")
#: The steps protocol 2 performs, in the order the module docstring lists them.
STEP_OPS = ("snapshot", "wake", "record", "wait_until", "watch", "use", "press",
            "pulse", "drop", "time", "wait", "sample", "put", "loose", "still",
            "random_tick", "spawn", "player", "hurt", "use_item", "ride", "effect",
            "raid", "place", "biome", "structure", "count", "discard")
#: The ops a later phase brings, each with that phase; the driver refuses
#: them by name until then. H1 built the two it held, so none is.
RESERVED_OPS = {}
#: The sweep kinds the driver answers, each with the keys of every answer it
#: gives: one answer a case, in the order the cases were asked. ``entities``
#: is the driver's own; ``asks`` is the level stage's
#: (``tools/gametest/LevelStage.java``, loaded by name), each answer the
#: level's own floor, top and border, the count of block states the game
#: has, the cases answered, the asks answered through the recorder and of
#: the real level, and what was thrown. It refuses any other kind by name.
SWEEP_ANSWERS = {"entities": ("name", "once", "twice", "saved", "problems", "signal",
                              "error"),
                 "asks": ("name", "dimension", "floor", "top", "border", "states", "cases",
                          "asks", "real", "error")}
#: The game rules of every bench environment, by the game's 26.3 ids. No
#: natural spawning (the sweep's mock players and seed 0's slime chunks would
#: put mobs on machines and pressure plates), no random ticks (a copper bulb
#: weathers, a crop grows: a scenario that wants one asks for it), and the
#: clock and the weather frozen (daylight detectors).
BENCH_RULES = {
    "minecraft:advance_time": False,
    "minecraft:advance_weather": False,
    "minecraft:random_tick_speed": 0,
    "minecraft:spawn_mobs": False,
    "minecraft:spawn_monsters": False,
    "minecraft:spawn_patrols": False,
    "minecraft:spawn_phantoms": False,
    "minecraft:spawn_wandering_traders": False,
    "minecraft:spawn_wardens": False,
}
#: The overworld clock every bench environment pins: noon, which the
#: rules then hold still. The driver records the clock a test ran at, and
#: ``probe_machines.py`` holds it to this.
BENCH_CLOCK = 6000
_ENVIRONMENT_NAME = re.compile(rf"{NAMESPACE}:[a-z0-9_]+")


class Environment(NamedTuple):
    """One named environment: every game rule it sets (the bench's, with its
    own on top), the overworld clock it pins and the weather it sets, the
    three arguments :func:`environment_definition` takes."""

    rules: object
    clock: int
    weather: str


def _over_bench(**changes) -> MappingProxyType:
    # The bench's rules with an environment's own on top: a rule the bench
    # sets keeps its place, and one it does not is appended after them.
    rules = dict(BENCH_RULES)
    rules.update({f"minecraft:{name}": value for name, value in changes.items()})
    return MappingProxyType(rules)


#: The environments a case runs in, by the name its scenario's ``Plan``
#: gives (``scenario.ENVIRONMENT_NAMES``, in the same order), each on top
#: of the bench's own rules: ``bench`` is :func:`environment_definition`'s
#: defaults; ``night_spawn`` turns natural spawning on, mobs and monsters,
#: at 18000, and ``noon_spawn`` the same at noon; ``turning`` lets the
#: clock run, from 12000; ``ticking`` gives random ticks at the game's own
#: speed, 3; ``no_conversion`` turns off the rule that makes a water source
#: between two. Each rule id and its kind are 26.4's own (``GameRules``,
#: javap, 2026-12-13): every rule here but ``random_tick_speed``, an integer
#: of at least 0, is a boolean. The runner batches a launch's tests by
#: environment, so a case in any of these but ``bench`` runs in a batch of
#: its own environment, never beside the bench's cases.
ENVIRONMENTS = MappingProxyType({
    "bench": Environment(_over_bench(), BENCH_CLOCK, "clear"),
    "night_spawn": Environment(_over_bench(spawn_mobs=True, spawn_monsters=True),
                               18000, "clear"),
    "noon_spawn": Environment(_over_bench(spawn_mobs=True, spawn_monsters=True),
                              BENCH_CLOCK, "clear"),
    "turning": Environment(_over_bench(advance_time=True), 12000, "clear"),
    "ticking": Environment(_over_bench(random_tick_speed=3), BENCH_CLOCK, "clear"),
    "no_conversion": Environment(_over_bench(water_source_conversion=False),
                                 BENCH_CLOCK, "clear"),
})
#: The game's own default of every rule an environment here sets (26.4,
#: ``GameRules``, javap, 2026-12-13): the driver records a result's rules
#: only where they are off their defaults, so a rule an environment sets to
#: its default is absent from the record, which is how ``night_spawn``'s
#: spawning and ``turning``'s clock read in a result.
RULE_DEFAULTS = MappingProxyType({
    "minecraft:advance_time": True,
    "minecraft:advance_weather": True,
    "minecraft:random_tick_speed": 3,
    "minecraft:spawn_mobs": True,
    "minecraft:spawn_monsters": True,
    "minecraft:spawn_patrols": True,
    "minecraft:spawn_phantoms": True,
    "minecraft:spawn_wandering_traders": True,
    "minecraft:spawn_wardens": True,
    "minecraft:water_source_conversion": True,
})
#: The fields an input may carry beside its steps for the driver's
#: ``readPlan`` (``tools/gametest/Bench.java``), each with the value the
#: driver reads where it is absent: whether the case makes or reads
#: entities, how far its claim reaches past its box (0 to
#: :data:`MAX_REACH`), whether it holds anything that explodes (which needs
#: ``entities``), and whether it reads the clock.
PLAN_FIELDS = MappingProxyType({"entities": False, "reach": 0, "explosive": False,
                                "clock": False})
#: The most a plan's ``reach`` may be, as the driver bounds it.
MAX_REACH = 192
#: The dimension the runner places a test in where its instance names none.
OVERWORLD = "minecraft:overworld"
_DIMENSION = re.compile(r"[a-z0-9_.-]+:[a-z0-9_./-]+")


def environment_definition(*, rules=BENCH_RULES, clock_time: int = BENCH_CLOCK,
                           weather: str = "clear") -> dict:
    """A test environment, as the jar's ``TestEnvironmentDefinition`` codecs
    read one: the game rules set, the overworld clock at ``clock_time``
    (by default the bench's noon, which its rules hold still) and the
    weather. Every batch the runner
    makes is one environment and one dimension, so a different environment
    is a new name, never an edit of the bench's. The rules are copied, so
    the definition shares nothing with ``BENCH_RULES``."""
    return {"type": "minecraft:all_of", "definitions": [
        {"type": "minecraft:game_rules", "rules": dict(rules)},
        {"type": "minecraft:clock_time", "clock": "minecraft:overworld",
         "time": clock_time},
        {"type": "minecraft:weather", "weather": weather}]}


def named_environment(name: str) -> dict:
    """The definition of the environment :data:`ENVIRONMENTS` names
    ``name``; ``named_environment("bench")`` is :func:`environment_definition`'s
    defaults, the same text. A name it does not hold is refused by name."""
    if name not in ENVIRONMENTS:
        raise ValueError(f"environment {name!r}: one of {', '.join(ENVIRONMENTS)}")
    rules, clock, weather = ENVIRONMENTS[name]
    return environment_definition(rules=rules, clock_time=clock, weather=weather)


def plan_fields(plan, label: str = "plan") -> dict:
    """What an input carries of ``plan``, the driver's fields
    (:data:`PLAN_FIELDS`), in that order: each field whose value is not the
    one the driver reads where it is absent, so a plan of nothing, or of
    every default, adds nothing, and an input stays as it was before the
    fields were. ``entities``, ``explosive`` and ``clock`` are booleans and
    ``reach`` a whole number from 0 to :data:`MAX_REACH`; a field the driver
    does not read, a value of another kind and ``explosive`` without
    ``entities`` (which the driver refuses too: a charge is an entity, and
    only the entity sweep takes it) are each refused by name."""
    if not isinstance(plan, dict):
        raise ValueError(f"{label}: a plan is a dict of {', '.join(PLAN_FIELDS)}, "
                         f"not {plan!r}")
    unread = [key for key in plan if key not in PLAN_FIELDS]
    if unread:
        raise ValueError(f"{label}: the driver reads no plan field {unread[0]!r}, "
                         f"only {', '.join(PLAN_FIELDS)}")
    for key in ("entities", "explosive", "clock"):
        if key in plan and type(plan[key]) is not bool:
            raise ValueError(f"{label}: {key} is true or false, not {plan[key]!r}")
    reach = plan.get("reach", 0)
    if type(reach) is not int or not 0 <= reach <= MAX_REACH:
        raise ValueError(f"{label}: reach is a whole number from 0 to {MAX_REACH}, "
                         f"not {reach!r}")
    if plan.get("explosive") and not plan.get("entities"):
        raise ValueError(f"{label}: explosive is true and entities is not: a charge "
                         f"is an entity, and only the entity sweep takes it")
    return {key: plan[key] for key, absent in PLAN_FIELDS.items()
            if key in plan and plan[key] != absent}


def token_instance(case_id: str, environment: str, dimension: str | None = None) -> dict:
    """A token test's instance: the jar's 1x1x1 air for the runner to place
    and fence, and the function the driver registers under the case's id;
    with ``dimension`` its ``"dimension"`` too, last, written only where it
    is given, so an instance with none is the seven keys it always was and
    the runner places it in the overworld."""
    data = {"type": "minecraft:function", "environment": environment,
            "function": f"{NAMESPACE}:{case_id}", "structure": TOKEN_STRUCTURE,
            "max_ticks": TOKEN_MAX_TICKS, "setup_ticks": 0, "required": True}
    if dimension is not None:
        data["dimension"] = dimension
    return data


@dataclass
class Case:
    """One structure and what to do with it.

    ``id`` names the test function, the structure and the test instance
    (``heaton_voxel:<id>``), so it is lowercase letters, digits and
    underscores. ``steps`` are the driver's, in order (see Bench.java);
    ``max_ticks`` must outlast them, or the test times out and the run is a
    harness failure. ``dimension`` is a dimension id, or None for the
    overworld. ``sky_access`` leaves the barrier ceiling off.
    """

    id: str
    schematic: object
    steps: list
    max_ticks: int = 200
    setup_ticks: int = 0
    dimension: str | None = None
    sky_access: bool = False
    padding: int = 0
    required: bool = True
    environment: str = "minecraft:default"

    def instance(self) -> dict:
        """The test instance, as the jar's own ``always_pass.json`` is shaped."""
        data = {
            "type": "minecraft:function",
            "environment": self.environment,
            "function": f"{NAMESPACE}:{self.id}",
            "structure": f"{NAMESPACE}:{self.id}",
            "max_ticks": self.max_ticks,
            "setup_ticks": self.setup_ticks,
            "required": self.required,
        }
        if self.dimension is not None:
            data["dimension"] = self.dimension
        if self.sky_access:
            data["sky_access"] = True
        if self.padding:
            data["padding"] = self.padding
        return data

    def scenario(self) -> dict:
        width, height, length = self.schematic.size
        return {"id": self.id, "size": [width, height, length],
                "max_ticks": self.max_ticks, "steps": self.steps}


@dataclass
class CopiesCase:
    """One protocol-2 case: a token test whose copies the driver places.

    ``structure`` is the layout inside its ``MARGIN`` of air (a
    :class:`~heaton_voxel.schem.Schematic`, saved as a structure file under
    the case's id). ``steps`` are protocol 2's (the module docstring's
    table). ``runs`` holds one plan a repeat, ``{"copies": [{"label", "at",
    "reference"}, ...], "players": [[x, y, z], ...]}``, every position
    absolute: ``at`` where the structure's ``(0, 0, 0)`` goes, ``reference``
    the low corner of the layout's cells, where the hash is taken. The
    driver's ``run`` counts the case's executions from 1 and takes that
    entry. ``environment`` names the batch the runner puts the test in.
    ``dimension`` is the dimension the runner places it in, None for the
    overworld, which an instance that names none is placed in; naming the
    overworld is refused, so that a case in it keeps its instance's seven
    keys. ``plan`` holds the driver's plan fields (:data:`PLAN_FIELDS`),
    merged into the input after its steps where each is not the driver's
    default (:func:`plan_fields`), so a case with no plan writes the nine
    keys every case wrote before them.
    """

    id: str
    structure: object
    steps: list
    runs: list
    environment: str
    await_seconds: float = 300.0
    dimension: str | None = None
    plan: dict = field(default_factory=dict)

    def __post_init__(self):
        if self.dimension is not None:
            if not isinstance(self.dimension, str) or not _DIMENSION.fullmatch(self.dimension):
                raise ValueError(f"{self.id}: dimension {self.dimension!r} is no "
                                 f"namespaced id")
            if self.dimension == OVERWORLD:
                raise ValueError(f"{self.id}: dimension {OVERWORLD} is the runner's "
                                 f"default: give None, and the instance names none")
        plan_fields(self.plan, self.id)

    def instance(self) -> dict:
        return token_instance(self.id, self.environment, self.dimension)

    def scenario(self) -> dict:
        width, height, length = self.structure.size
        data = {"protocol": PROTOCOL, "id": self.id, "mode": "copies",
                "structure": f"{NAMESPACE}:{self.id}",
                "size": [width, height, length], "margin": MARGIN,
                "await_seconds": self.await_seconds,
                "runs": self.runs, "steps": self.steps}
        data.update(plan_fields(self.plan, self.id))
        return data


@dataclass
class CalibrationCase:
    """A token test that forces clusters of fresh chunks, stands the mock
    players, and times how long each cluster takes to pass the runner's own
    readiness test (``{"label": str, "chunks": [[cx, cz], ...]}`` each,
    absolute; ``players`` absolute cells). A cluster not ready within
    ``await_seconds`` of wall clock comes back with ``ready_tick`` null."""

    id: str
    clusters: list
    players: list
    environment: str
    await_seconds: float = 60.0

    def instance(self) -> dict:
        return token_instance(self.id, self.environment)

    def scenario(self) -> dict:
        return {"protocol": PROTOCOL, "id": self.id, "mode": "calibrate",
                "clusters": self.clusters, "players": self.players,
                "await_seconds": self.await_seconds}


@dataclass
class SweepCase:
    """One protocol-2 sweep: ``kind`` names the question and ``cases`` its
    inputs, all asked in one execution.

    The driver answers the kinds ``SWEEP_ANSWERS`` lists, and any other
    with the fault ``"sweep kind <kind>: no such kind"``: every kind but
    ``entities`` is asked of ``tools/gametest/LevelStage.java`` by name,
    and one it answers with nothing, or asked where the file is not, is
    refused so. Kind ``asks`` is the level stage's, whose cases and answers
    ``tools/probe_level.py`` writes and reads. Kind ``entities`` places
    nothing, and takes cases ``{"name": str, "given": SNBT}``, each an entity as a chunk saves one:
    the driver parses it, loads it as the game loads an entity from a chunk
    (never adding it to the level), saves it, then loads and saves that
    again, with one problem reporter a case. Its ``answers`` are one a
    case, in the order asked, each ``{"name", "once", "twice", "saved",
    "problems", "signal", "error"}``: the two saves as SNBT, whether the
    entity saved at all, what the reporter collected, what a comparator
    reads off an item frame or a container cart, and what was thrown, or
    that the game made no entity of the tag -- ``once``, ``twice``,
    ``signal`` and ``error`` null where there is none.
    """

    id: str
    kind: str
    cases: list
    environment: str

    def instance(self) -> dict:
        return token_instance(self.id, self.environment)

    def scenario(self) -> dict:
        return {"protocol": PROTOCOL, "id": self.id, "mode": "sweep",
                "kind": self.kind, "cases": self.cases}


def case_mode(case) -> str | None:
    """The protocol-2 mode a case runs in; None for a protocol-1 :class:`Case`."""
    if isinstance(case, CopiesCase):
        return "copies"
    if isinstance(case, CalibrationCase):
        return "calibrate"
    if isinstance(case, SweepCase):
        return "sweep"
    if isinstance(case, Case):
        return None
    raise TypeError(f"{case!r} is no harness case")


@dataclass
class TestReport:
    """One test case of the game's JUnit-like report."""

    name: str
    seconds: float
    failure: str | None = None
    skipped: str | None = None


@dataclass
class HarnessRun:
    """What one launch of the test server produced."""

    returncode: int
    seconds: float
    workdir: str
    report: list[TestReport] = field(default_factory=list)
    results: dict[str, list[dict]] = field(default_factory=dict)
    faults: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        """True when the harness itself worked: the server exited cleanly
        and every case left its result files. Says nothing of the machines."""
        return not self.faults

    def log(self) -> str:
        path = os.path.join(self.workdir, "server.log")
        with open(path, encoding="utf-8", errors="replace") as handle:
            return handle.read()


def pack_metadata(version_info: dict) -> dict:
    """``pack.mcmeta`` for the installed game's data pack format: the same
    ``min_format``/``max_format`` pair the jar's own feature packs carry."""
    major = int(version_info["pack_version"]["data_major"])
    return {"pack": {"description": "heaton-voxel machine bench",
                     "min_format": major, "max_format": major}}


def _named_in(name: str) -> str | None:
    # The environment of ENVIRONMENTS, other than the bench, an id's name
    # is a batch of: the name itself, or the name and an underscore before
    # whatever numbers the batch (its dimension, its ordinal).
    local = name.split(":", 1)[1]
    for named in ENVIRONMENTS:
        if named != "bench" and (local == named or local.startswith(named + "_")):
            return named
    return None


def pack_environments(cases, environments=None) -> dict:
    """The test environments a pack defines, by id: every one given, and the
    bench's own (:func:`environment_definition`) for each environment in
    this namespace a case names and nobody defined. An id is
    ``heaton_voxel:<name>``, a lowercase name; the jar's own environments,
    ``minecraft:default`` among them, are the jar's to define.

    A definition given is the definition itself, or the name of one of
    :data:`ENVIRONMENTS` (:func:`named_environment`), so a batch of
    ``night_spawn`` cases is given as ``{"heaton_voxel:night_spawn_3":
    "night_spawn"}``. An id a case names whose name is a batch of one of
    those environments but the bench's -- the name, or the name and an
    underscore before more -- and that nobody defined is refused, never
    given the bench's rules: a case planned to spawn, turn or tick would
    otherwise run quietly at the bench's. For the same reason such an id
    given by name must be given its own environment's name; a definition
    given whole is the caller's own, and is taken as it is."""
    definitions = {}
    for name, definition in sorted((environments or {}).items()):
        if not _ENVIRONMENT_NAME.fullmatch(name):
            raise ValueError(f"environment {name!r}: a pack defines {NAMESPACE}:<name> only")
        if isinstance(definition, str):
            named = _named_in(name) if _ENVIRONMENT_NAME.fullmatch(name) else None
            if named is not None and definition != named:
                raise ValueError(f"environment {name!r} is a batch of {named}, "
                                 f"given as {definition!r}")
            try:
                definition = named_environment(definition)
            except ValueError as error:
                raise ValueError(f"environment {name!r}: {error}") from None
        elif not isinstance(definition, dict):
            raise ValueError(f"environment {name!r}: a definition or the name of one "
                             f"of {', '.join(ENVIRONMENTS)}, not {definition!r}")
        definitions[name] = definition
    for case in cases:
        name = case.environment
        if name.startswith(f"{NAMESPACE}:") and name not in definitions:
            if not _ENVIRONMENT_NAME.fullmatch(name):
                raise ValueError(f"{case.id}: environment {name!r} is no {NAMESPACE}:<name>")
            named = _named_in(name)
            if named is not None:
                raise ValueError(f"{case.id}: environment {name!r} is a batch of "
                                 f"{named}, and nobody defined it: give it as "
                                 f"{{{name!r}: {named!r}}}")
            definitions[name] = environment_definition()
    return definitions


def _write_json(path: str, data) -> None:
    # One newline on every platform: the game reads either, and a pack
    # written twice is the same text wherever it was written.
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, indent=1)


def write_pack(directory: str, cases, version_info: dict, environments=None) -> str:
    """Write the data pack the server copies into its test world: the pack's
    metadata, a structure for every case that has one (a :class:`Case`'s
    schematic, a :class:`CopiesCase`'s structure), every case's test
    instance, and the environments :func:`pack_environments` names."""
    cases = list(cases)
    definitions = pack_environments(cases, environments)
    root = os.path.join(directory, "packs", PACK)
    data = os.path.join(root, "data", NAMESPACE)
    os.makedirs(os.path.join(data, "structure"))
    os.makedirs(os.path.join(data, "test_instance"))
    _write_json(os.path.join(root, "pack.mcmeta"), pack_metadata(version_info))
    for case in cases:
        structure = (case.schematic if isinstance(case, Case)
                     else case.structure if isinstance(case, CopiesCase) else None)
        if structure is not None:
            structure.save(os.path.join(data, "structure", f"{case.id}.nbt"),
                           format="structure")
        _write_json(os.path.join(data, "test_instance", f"{case.id}.json"), case.instance())
    if definitions:
        os.makedirs(os.path.join(data, "test_environment"))
        for name, definition in definitions.items():
            _write_json(os.path.join(data, "test_environment",
                                     name.split(":", 1)[1] + ".json"), definition)
    return os.path.join(directory, "packs")


def read_report(path: str) -> list[TestReport]:
    """The game's report: one entry per test case, failures and skips kept."""
    if not os.path.exists(path):
        return []
    tree = ElementTree.parse(path)  # nosec B314 - the game's own report
    reports = []
    for case in tree.getroot().iter("testcase"):
        failure = case.find("failure")
        skipped = case.find("skipped")
        reports.append(TestReport(
            name=case.get("name", ""),
            seconds=float(case.get("time", "0") or 0),
            failure=None if failure is None else failure.get("message", ""),
            skipped=None if skipped is None else skipped.get("message", "")))
    return reports


def read_results(directory: str) -> dict[str, list[dict]]:
    """Every result file the driver wrote, by case id, in run order.

    Protocol 1's and protocol 2's alike: each is a JSON object naming its
    ``id`` and its 1-based ``run``, in ``<id>#<run>.json``, written whole and
    moved into place (a ``.partial`` is never read). A file that is not one
    raises ``ValueError`` naming it: a result that cannot be read is the
    harness failing, never a machine's answer.
    """
    results: dict[str, list[dict]] = {}
    if not os.path.isdir(directory):
        return results
    for name in sorted(os.listdir(directory)):
        if not name.endswith(".json"):
            continue
        path = os.path.join(directory, name)
        with open(path, encoding="utf-8") as handle:
            try:
                result = json.load(handle)
            except ValueError as error:
                raise ValueError(f"{path}: not a result file: {error}") from error
        if (not isinstance(result, dict) or not isinstance(result.get("id"), str)
                or type(result.get("run")) is not int):
            raise ValueError(f"{path}: not a result file: no id and run")
        if name != f"{result['id']}#{result['run']}.json":
            raise ValueError(f"{path}: holds {result['id']}#{result['run']}")
        results.setdefault(result["id"], []).append(result)
    for runs in results.values():
        runs.sort(key=lambda r: r["run"])
    return results


def _copies_planned(case, result, label: str) -> list[str]:
    run_number = result.get("run")
    if type(run_number) is not int or not 1 <= run_number <= len(case.runs):
        return [f"{label}: the plan has no run {run_number}, only {len(case.runs)}"]
    planned = [(copy["label"], list(copy["at"]), list(copy["reference"]))
               for copy in case.runs[run_number - 1]["copies"]]
    placed = [(copy.get("label"), copy.get("at"), copy.get("reference"))
              for copy in result.get("copies") or []]
    if placed == planned or not placed and result.get("faults"):
        return []
    if len(placed) != len(planned):
        return [f"{label}: {len(placed)} copies placed, {len(planned)} planned"]
    first = next(i for i, pair in enumerate(zip(placed, planned)) if pair[0] != pair[1])
    return [f"{label}: copy {first} stood as {placed[first]}, planned as {planned[first]}"]


def _clusters_planned(case, result, label: str) -> list[str]:
    planned = [cluster["label"] for cluster in case.clusters]
    measured = [cluster.get("label") for cluster in result.get("clusters") or []]
    if measured == planned or not measured and result.get("faults"):
        return []
    return [f"{label}: clusters {measured} measured, {planned} planned"]


def _first_of_each(values: list) -> list:
    # In order, each value once; by equality, since a name the driver wrote
    # back may be any JSON value, a list among them.
    firsts: list = []
    for value in values:
        if value not in firsts:
            firsts.append(value)
    return firsts


def _answers_given(case, result, label: str) -> list[str]:
    """A sweep's answers against the cases it asked: one answer a case,
    named as the case is, in the order asked, each holding every key
    ``SWEEP_ANSWERS`` names for the kind (a null value is a key held). An
    answer missing, one more, two answered in another order and a key
    left out are each a fault; a result that recorded a fault and answered
    nothing is reported by its fault alone."""
    asked = [entry.get("name") if isinstance(entry, dict) else None for entry in case.cases]
    answers = result.get("answers")
    if answers is None:
        answers = []
    elif not isinstance(answers, list):
        return [f"{label}: answers {answers!r}, not a list of them"]
    if not answers:
        if result.get("faults") or not asked:
            return []
        return [f"{label}: no answers, {len(asked)} cases asked"]
    faults = []
    named = [answer.get("name") if isinstance(answer, dict) else None for answer in answers]
    if named != asked:
        unanswered = [name for name in asked if name not in named]
        unasked = [name for name in named if name not in asked]
        faults += [f"{label}: no answer for {name!r}" for name in _first_of_each(unanswered)]
        faults += [f"{label}: an answer for {name!r}, which no case asked"
                   for name in _first_of_each(unasked)]
        if not unanswered and not unasked:
            if len(named) == len(asked):
                first = next(i for i, pair in enumerate(zip(named, asked))
                             if pair[0] != pair[1])
                faults.append(f"{label}: answer {first} is for {named[first]!r} and case "
                              f"{first} is {asked[first]!r}: answered in another order "
                              f"than asked")
            else:
                faults.append(f"{label}: {len(named)} answers for {len(asked)} cases: "
                              f"answers for {named}, cases {asked}")
    keys = SWEEP_ANSWERS[case.kind]
    for index, answer in enumerate(answers):
        if not isinstance(answer, dict):
            faults.append(f"{label}: answer {index} is {answer!r}, not an object")
            continue
        lacking = [key for key in keys if key not in answer]
        if lacking:
            faults.append(f"{label}: answer {index} ({answer.get('name')!r}) lacks "
                          f"{', '.join(lacking)}")
    return faults


def _result_faults(case, result, game, data_version) -> list[str]:
    label = f"{case.id}#{result.get('run')}"
    mode = case_mode(case)
    if mode is None:
        if "protocol" in result:
            return [f"{label}: a protocol-1 case answered in protocol {result['protocol']!r}"]
        return []
    faults = []
    if result.get("protocol") != PROTOCOL:
        faults.append(f"{label}: protocol {result.get('protocol')!r}, not {PROTOCOL}")
    if result.get("mode") != mode:
        faults.append(f"{label}: mode {result.get('mode')!r}, not {mode!r}")
    if result.get("game") != game or result.get("data_version") != data_version:
        faults.append(f"{label}: the driver ran {result.get('game')!r} at DataVersion "
                      f"{result.get('data_version')!r}, the jar is {game!r} at {data_version!r}")
    for fault in result.get("faults") or []:
        faults.append(f"{label}: {fault}")
    if mode == "copies":
        faults += _copies_planned(case, result, label)
    elif mode == "calibrate":
        faults += _clusters_planned(case, result, label)
    elif case.kind in SWEEP_ANSWERS:
        faults += _answers_given(case, result, label)
    return faults


def check_run(harness, cases, repeat: int, version_info: dict) -> list[str]:
    """Every harness fault of one launch over ``cases``, none of them a
    machine's; an empty list says the harness itself held, nothing about
    the machines.

    The server's exit code; for every case, exactly ``repeat`` result files
    numbered 1 to ``repeat`` and ``repeat`` report entries named exactly
    ``heaton_voxel:<id>`` (a name containing another, ``case_1`` in
    ``case_10``, is not it); every entry of the report that failed or was
    skipped; result files or report entries in this namespace for no case;
    and for a protocol-2 case, each result's protocol, its mode, the game
    and DataVersion the driver ran against ``version_info`` (the jar's
    ``version.json``), every fault the driver recorded, and the copies (or
    the clusters) it placed against the plan, label for label and cell for
    cell, or a sweep's answers against the cases it asked, where the driver
    answers its kind: one answer a case, named as the case is, in the order
    asked, each holding every key ``SWEEP_ANSWERS`` names. A result that
    recorded a fault and placed or answered nothing is reported by its
    fault alone.
    """
    faults = []
    if harness.returncode != 0:
        faults.append(f"the server exited {harness.returncode}")
    game = version_info.get("id")
    data_version = version_info.get("world_version")
    reported: dict[str, int] = {}
    for entry in harness.report:
        reported[entry.name] = reported.get(entry.name, 0) + 1
    ids = set()
    for case in cases:
        ids.add(case.id)
        name = f"{NAMESPACE}:{case.id}"
        results = harness.results.get(case.id, [])
        if len(results) != repeat:
            faults.append(f"{case.id}: {len(results)} result files, expected {repeat}")
        numbers = [result.get("run") for result in results]
        whole = sorted(number for number in numbers if type(number) is int)
        if whole != list(range(1, len(results) + 1)):
            faults.append(f"{case.id}: runs numbered {numbers}, not 1 to {len(results)}")
        if reported.get(name, 0) != repeat:
            faults.append(f"{case.id}: {reported.get(name, 0)} entries named {name} "
                          f"in the server's report, expected {repeat}")
        for result in results:
            faults += _result_faults(case, result, game, data_version)
    for entry in harness.report:
        if entry.failure is not None:
            faults.append(f"{entry.name}: failed: {entry.failure}")
        if entry.skipped is not None:
            faults.append(f"{entry.name}: skipped: {entry.skipped}")
    for case_id in sorted(set(harness.results) - ids):
        faults.append(f"{case_id}: result files, but no such case was run")
    prefix = f"{NAMESPACE}:"
    for name in sorted(reported):
        if name.startswith(prefix) and name[len(prefix):] not in ids:
            faults.append(f"{name}: in the server's report, but no such case was run")
    return faults


def log_faults(path: str, memory: str) -> list[str]:
    """What the server's log at ``path`` shows that its exit code and its
    report need not: the first ``OutOfMemoryError`` in it, named with the
    heap the server was started with (``memory``, its ``-Xmx``) and the
    stamp of the last line logged before it. A server that ran out of
    memory lost whatever threads the error met, so no result it left is
    the harness holding, whatever else it wrote. The log is read a line at
    a time: a launch of a thousand tests logs some hundreds of megabytes."""
    try:
        handle = open(path, "rb")
    except FileNotFoundError:
        return [f"{path}: the server left no log"]
    stamped = None
    with handle:
        for line in handle:
            if OUT_OF_MEMORY in line:
                text = line.decode("utf-8", "replace").strip()
                after = ""
                if stamped is not None and not line.startswith(b"["):
                    stamp = _STAMP.match(stamped.decode("utf-8", "replace"))
                    after = f", logged after {stamp.group(0)}" if stamp else ""
                return [f"the server ran out of memory with -Xmx{memory}: {text}{after}"]
            if line.startswith(b"["):
                stamped = line
    return []


def run(cases, version: str = "26.4.1", *, tests: str | None = None,
        repeat: int = 1, seed: str | None = None, keep: bool = False,
        timeout: float = TIMEOUT, memory: str = "4G",
        environments: dict | None = None) -> HarnessRun:
    """Launch the test server once over ``cases`` and read back what it did.

    ``cases`` may mix protocol 1's :class:`Case` with protocol 2's
    :class:`CopiesCase`, :class:`CalibrationCase` and :class:`SweepCase`.
    ``tests`` selects which test instances run (the server's own selector,
    wildcards allowed); by default every case here. ``repeat`` runs each that
    many times. ``seed`` is a directory of world files copied into the test
    world before it opens -- region files under ``dimensions/...`` -- so the
    game loads chunks this library wrote. ``environments`` are test
    environment definitions by id, each a definition or the name of one of
    :data:`ENVIRONMENTS`, for the pack (:func:`pack_environments`).
    The work directory is a fresh temporary one, also the server's working
    directory (the game writes ``logs/`` into its working directory and
    deletes and recreates the universe it is given), and is removed
    afterwards unless ``keep``. The server's heap is ``memory`` (its
    ``-Xmx``), and :data:`EXIT_ON_OUT_OF_MEMORY` ends it at the first
    ``OutOfMemoryError``. ``timeout`` is the seconds the server may run
    (:data:`TIMEOUT` by default) before it is stopped. The run's faults
    are, in order: a server that ran past ``timeout`` seconds and was
    stopped; an ``OutOfMemoryError`` its
    log shows (:func:`log_faults`); a server that stopped of itself with no
    report written, which it writes only once its tests have ended; a report
    or a result file that cannot be read; and :func:`check_run`'s over the
    cases the selector names.
    """
    cases = list(cases)
    ids = [case.id for case in cases]
    if len(set(ids)) != len(ids):
        raise ValueError("two cases share an id")
    classpath, version_info = game_classpath(version)
    workdir = tempfile.mkdtemp(prefix="heaton-voxel-gametest-")
    try:
        packs = write_pack(workdir, cases, version_info, environments)
        scenarios = os.path.join(workdir, "in")
        os.makedirs(scenarios)
        for case in cases:
            with open(os.path.join(scenarios, f"{case.id}.json"), "w",
                      encoding="utf-8", newline="\n") as handle:
                json.dump(case.scenario(), handle)
        out = os.path.join(workdir, "out")
        report = os.path.join(workdir, "report.xml")
        command = [JRE, f"-Xmx{memory}", EXIT_ON_OUT_OF_MEMORY, "-Djava.awt.headless=true",
                   f"-Dheaton.bench.in={scenarios}",
                   f"-Dheaton.bench.out={out}"]
        if seed is not None:
            command.append(f"-Dheaton.bench.seed={os.path.abspath(seed)}")
        command += ["-cp", os.pathsep.join(classpath), BENCH_JAVA,
                    "--universe", os.path.join(workdir, "universe"),
                    "--packs", packs, "--report", report,
                    "--tests", tests or f"{NAMESPACE}:*"]
        if repeat != 1:
            command += ["--repeatCount", str(repeat)]
        started = time.monotonic()
        returncode = None
        server_log = os.path.join(workdir, "server.log")
        with open(server_log, "w", encoding="utf-8") as log:
            try:
                completed = subprocess.run(command, cwd=workdir, stdout=log,
                                           stderr=subprocess.STDOUT,
                                           timeout=timeout, check=False)
                returncode = completed.returncode
            except subprocess.TimeoutExpired:
                pass  # the server was killed; the fault below says so
        seconds = time.monotonic() - started
        harness = HarnessRun(returncode=-1 if returncode is None else returncode,
                             seconds=seconds, workdir=workdir)
        if returncode is None:
            harness.faults.append(f"the server ran past {timeout:.0f} s and was stopped")
        harness.faults += log_faults(server_log, memory)
        if returncode is not None and not os.path.exists(report):
            harness.faults.append(f"the server wrote no report ({os.path.basename(report)}): "
                                  f"it stopped before its tests ended")
        try:
            harness.report = read_report(report)
        except ElementTree.ParseError as error:
            harness.faults.append(f"{report}: the server's report does not read: {error}")
        try:
            harness.results = read_results(out)
        except ValueError as error:
            harness.faults.append(str(error))
        selected = cases if tests is None else [
            case for case in cases if fnmatch.fnmatchcase(f"{NAMESPACE}:{case.id}", tests)]
        harness.faults += check_run(harness, selected, repeat, version_info)
        return harness
    finally:
        if not keep:
            shutil.rmtree(workdir, ignore_errors=True)


def smoke(version: str) -> int:
    """Run the game's own always-passing test and say how long it took."""
    harness = run([], version, tests="minecraft:always_pass", keep=True)
    print(f"server exit {harness.returncode} after {harness.seconds:.1f} s")
    for entry in harness.report:
        state = ("failed: " + entry.failure if entry.failure is not None
                 else "skipped" if entry.skipped is not None else "passed")
        print(f"  {entry.name}: {state}")
    print(f"work directory kept: {harness.workdir}")
    return 0 if harness.returncode == 0 and harness.report else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--version", required=True,
                        help="an installed game version, e.g. 26.3")
    parser.add_argument("--smoke", action="store_true",
                        help="run the game's own always_pass test")
    args = parser.parse_args()
    if args.smoke:
        return smoke(args.version)
    parser.error("nothing to do: pass --smoke")
    return 2


if __name__ == "__main__":
    sys.exit(main())
