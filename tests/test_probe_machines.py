"""The pure halves of tools/probe_machines.py and of the harness's protocol 2.

The probe runs the game's own test server, so it runs on the steward's
machine and nowhere else. Everything around the launches is plain Python
over values -- the cases a circuit or a layout compiles to, where every
copy stands and who stands near it, the steps the driver is handed, the
answers a sweep comes back with, the trace a copy's result normalizes to,
the verdict over every copy, the eight gates, the fixture and
``proven.py`` it composes, and the write that puts them on disk -- and a
refusal there could quietly become a verdict nobody earned. Each of those
is driven here over inputs built in the test: stub cases, a stub circuit
with the six methods the probe calls, result dicts written by hand in the
driver's format, synthetic judgments. Nothing here starts Java: a test
that reaches ``main()`` patches the version read and makes the launcher
fail the test if it is called.

The other halves read what the game answered, still without starting it.
The canned run (``fixtures/machines/canned/``: one launch of
``bench.lamp_line`` facing south, two copies in each of two repeats) is
read by the harness's own readers and held to gate 1, its pack to what
``write_pack`` writes now, its steps to ``protocol_steps``, its copies'
trace to a golden digest, its copies judged as passing and, edited, as the
hand-built copies they mirror, and held to gate 2 as they came and as
edited. Gate 2's entity half is held over the game's own saves of the
entities it compares, as the entity sweep vendored them in
``fixtures/contents.json``. The shipped fixtures and ``proven.py``
compose again byte for byte, every self-test rebuilt here finds the
verdict ``bench.json`` holds for it, one block changed finds none, every
record of every family fixture is what its traces, judged again, say --
each record judged once a process (``vendored_judgment``), the judgment
``tests/test_item_runs.py`` reads too -- and the play table is the union
of what the passing cases played. A launch whose
server ran out of memory is read from the lines the game and HotSpot
logged when one did, with the server replaced by a script that logs them.
"""

from __future__ import annotations

import contextlib
import dataclasses
import functools
import hashlib
import importlib
import inspect
import io
import itertools
import json
import os
import random
import re
import shutil
import stat
import sys
import tempfile
import unittest
from types import MappingProxyType, SimpleNamespace
from typing import NamedTuple
from unittest import mock

from heaton_voxel.blocks import BlockState
from heaton_voxel.craft import block_facts, contents_facts
from heaton_voxel.craft.build.machines import proven
from heaton_voxel.craft.build.machines import scenario as sc
from heaton_voxel.craft.build.machines.layout import layout_digest
from heaton_voxel.craft.build.machines.scenario import (
    FACINGS, FRAMES, Delay, Drop, Expect, Grow, Holds, Lying, Press, Pulse, Put, Sample,
    Scenario, SetTime, Snapshot, Still, Unchanged, Use, Wait, WaitUntil, Wake)
from heaton_voxel.craft.contents import Contents, Occupant, Stack
from heaton_voxel.craft.errors import Refused
from heaton_voxel.craft.geometry import Frame
from heaton_voxel.nbt import NBTError, TagCompound, TagInt, TagIntArray, TagList, TagString
from heaton_voxel.schem import Schematic
from heaton_voxel.schem.support import _shift_entity
from heaton_voxel.snbt import parse_snbt, to_snbt
from tests.test_machine_words import scan_source, unexcused

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_TOOLS = os.path.join(_ROOT, "tools")


def _load(name: str):
    # The tools import their siblings by bare name, as they do when run as
    # scripts; tools/ is on the path only for that.
    sys.path.insert(0, _TOOLS)
    try:
        return importlib.import_module(name)
    finally:
        sys.path.remove(_TOOLS)


pm = _load("probe_machines")
gh = _load("game_harness")
bench_cases = _load("bench_cases")

DV = 5141
VERSION = {"id": "26.4.1", "world_version": 5141,
           "pack_version": {"data_major": 129, "data_minor": 0}}
#: The game the canned run was captured in, its ``version.json`` as the
#: 26.3 jar has it: ``fixtures/machines/canned/`` is that capture, which no
#: rerun of the families moves, so what reads it is handed that game.
CANNED_VERSION = {"id": "26.3", "world_version": 5023,
                  "pack_version": {"data_major": 121, "data_minor": 0}}
DUST = "minecraft:redstone_wire[east=side,north=side,power=0,south=side,west=side]"
LEVER_OFF = "minecraft:lever[face=floor,facing=east,powered=false]"
LEVER_ON = "minecraft:lever[face=floor,facing=east,powered=true]"
LAMP_OFF = "minecraft:redstone_lamp[lit=false]"
LAMP_ON = "minecraft:redstone_lamp[lit=true]"
HEADER = {"game": "26.4.1", "data_version": 5141,
          "features": ["trade_rebalance", "vanilla"],
          "disabled": ["minecart_improvements", "redstone_experiments"],
          "bench": "b" * 64, "protocol": 2}

SELF_TESTS = pm.self_tests()


def bench(rule: str, facing: str = "south", mirrored: bool = False):
    return next(case for case in SELF_TESTS
                if case.rule == rule and case.facing == facing and case.mirrored == mirrored)


def box_case(size, *, dust=True, family="bench", steps=None, name="rest",
             expect="pass", data_version=DV, block="minecraft:stone"):
    """A case whose layout's cells span ``size``: two corner blocks, and a
    dust cell where ``dust`` (so it is positional)."""
    width, height, length = size
    layout = Schematic(width, height, length, data_version)
    layout.set_block(0, 0, 0, block)
    layout.set_block(width - 1, height - 1, length - 1, "minecraft:stone")
    if dust:
        layout.set_block(0, 0, length - 1, DUST)
    scenario = Scenario(name, steps or (Wake(),))
    return pm.compile_layout_cases("plan.test", family, layout, (scenario,),
                                   expect=expect, frames=(("south", False),))[0]


def snapshot(texts, tick, entities=None) -> dict:
    """A snapshot as the driver writes one: the palette in the order its
    states are first met."""
    palette, cells, seen = [], [], {}
    for text in texts:
        if text not in seen:
            seen[text] = len(palette)
            palette.append(text)
        cells.append(seen[text])
    return {"tick": tick, "palette": palette, "cells": cells,
            "block_entities": dict(entities or {})}


_PLACED: dict = {}


def box(case, changes=None) -> list:
    """Every cell of ``case``'s structure box, as placed, with ``changes``
    ``{layout cell: state}`` over it: a fresh list each call."""
    key = (case.rule, case.facing, case.mirrored, case.placed)
    if key not in _PLACED:
        _PLACED[key] = pm.placement_expectation(case)
    texts = list(_PLACED[key])
    width, _, length = pm._structure_size(case)
    for (x, y, z), text in (changes or {}).items():
        index = (y + 1) * width * length + (z + 1) * width + (x + 1)
        texts[index] = text
    return texts


def stored(case) -> dict:
    """``case``'s block entities as the driver records them in a snapshot,
    ``"x,y,z"`` to ``saveWithoutMetadata``'s text, which holds no ``id``
    (javap 26.3): the layout's own, as placed."""
    return {f"{x},{y},{z}": to_snbt(TagCompound((key, value) for key, value in data.items()
                                                  if key != "id"))
            for (x, y, z), data in sorted(case.layout.block_entities.items())}


def driver_copy(case, reference, label=None, events=(), snapshots=None, samples=None):
    """One copy of ``case`` as the driver writes it, standing at
    ``reference``, placed as the layout says, its block entities among it."""
    site = sc.hash_class(reference, case.size)
    if label is None:
        label = f"c{site.index:03d}" if site.interior else "s00"
    at = [r - c - 1 for r, c in zip(reference, case.reference)]
    shots = {"_placed": snapshot(box(case), 0, stored(case))}
    shots.update(snapshots or {})
    return {"label": label, "at": at, "reference": list(reference),
            "hash": sc.position_hash(*reference),
            "set_order": list(sc.wire_set_order(*reference)), "occupied_before": 0,
            "events": [dict(event) for event in events], "snapshots": shots,
            "samples": dict(samples or {})}


def toggle_events(*, lit=22, dark=28, found=LEVER_OFF, done=True, lamp=(5, 1, 2),
                  lever=(0, 1, 1)):
    """The events of ``toggle`` as the driver records them."""
    return [
        {"tick": 0, "op": "wake", "immediate": [], "settle": [], "pending": 0},
        {"tick": 20, "op": "use", "at": list(lever), "done": done, "found": found},
        {"tick": 20, "op": "wait_until", "label": "lit", "at": list(lamp), "since": 20,
         "satisfied": lit, "state": LAMP_ON if lit is not None else LAMP_OFF},
        {"tick": 22, "op": "use", "at": list(lever), "done": True, "found": LEVER_ON},
        {"tick": 22, "op": "wait_until", "label": "dark", "at": list(lamp), "since": 22,
         "satisfied": dark, "state": LAMP_OFF}]


def interior_reference(case, index=0):
    """The reference of interior class ``index`` in the plan."""
    sweep = pm.plan_sweep(case, (0, 5 + case.reference[1], 0))
    return next(copy.reference for copy in sweep.copies
                if copy.hash_class.index == index)


def seamed_reference(case):
    sweep = pm.plan_sweep(case, (0, 5 + case.reference[1], 0))
    return next(copy.reference for copy in sweep.copies if not copy.hash_class.interior)


def lamp_line_copy(case=None, *, index=0, **toggle):
    case = case or bench("bench.lamp_line")
    reference = interior_reference(case, index)
    end = snapshot(box(case), 28)
    return driver_copy(case, reference, events=toggle_events(**toggle),
                       snapshots={"end": end})


def outcome(trace="a", *, held=True, failures=(), measures=None, wake=0, played=()):
    return pm.Outcome(trace * 64 if len(trace) == 1 else trace, held, tuple(failures),
                      dict(measures or {}), wake, frozenset(played), frozenset())


class StubCircuit:
    """A circuit as the probe reads one, by the six methods it calls: local
    cells and their states, placed by a frame whose origin is the floor
    block under local ``(0, 0, 0)`` (so a cell lands one row up), with a
    volume of air; ``to_schematic`` writes the box of cells and volume,
    structure voids in every other cell of it, and each block entity of
    ``held``, ``{local cell: Contents}``, as ``Contents.nbt`` stores it at
    the schematic's DataVersion -- refused as that refuses it, in the
    contents values' words alone -- which the digests read as the layout
    text's ``block_entity`` lines."""

    def __init__(self, cells, volume=(), frame=None, held=None):
        self.cells = {cell: BlockState.parse(text).canonical()
                      for cell, text in cells.items()}
        self.volume = tuple(volume)
        self.frame = frame
        self.held = dict(held or {})
        self.calls = []

    def turned(self, frame):
        return StubCircuit({cell: str(state) for cell, state in self.cells.items()},
                           self.volume, frame, self.held)

    def world_cell(self, cell):
        x, y, z = self.frame.cell(*cell)
        return (x, y + 1, z)

    def world_cells(self) -> dict:
        return {self.world_cell(cell): self.frame.state(state).canonical()
                for cell, state in self.cells.items()}

    def box(self):
        cells = list(self.world_cells()) + [self.world_cell(c) for c in self.volume]
        return (tuple(min(c[i] for c in cells) for i in range(3)),
                tuple(max(c[i] for c in cells) for i in range(3)))

    def to_schematic(self, data_version):
        low, high = self.box()
        size = [top - bottom + 1 for bottom, top in zip(low, high)]
        layout = Schematic.new(*size, data_version, fill="minecraft:structure_void")
        for cell in self.volume:
            x, y, z = self.world_cell(cell)
            layout.set_block(x - low[0], y - low[1], z - low[2], "minecraft:air")
        for (x, y, z), state in self.world_cells().items():
            layout.set_block(x - low[0], y - low[1], z - low[2], state)
        for cell, held in sorted(self.held.items()):
            x, y, z = self.world_cell(cell)
            layout.set_block_entity(x - low[0], y - low[1], z - low[2],
                                    held.nbt(data_version))
        return layout

    def _tails(self, place) -> dict | None:
        return {place(cell): f"{held.kind} {held.canonical()}"
                for cell, held in self.held.items()} or None

    def layout_digest(self):
        return layout_digest(self.cells, block_entities=self._tails(lambda cell: cell))

    def placed_digest(self):
        return layout_digest(self.world_cells(), block_entities=self._tails(self.world_cell))


def stub_circuit():
    """A lever, two dust and a repeater facing north on a casing course,
    with a cell of volume over the lever: chiral enough that every frame
    lays a different layout."""
    return StubCircuit({
        (0, -1, 0): "minecraft:stone", (1, -1, 0): "minecraft:stone",
        (1, -1, 1): "minecraft:stone", (2, -1, 1): "minecraft:stone",
        (0, 0, 0): LEVER_OFF, (1, 0, 0): DUST, (1, 0, 1): DUST,
        (2, 0, 1): "minecraft:repeater[delay=1,facing=north,locked=false,powered=false]"},
        volume=((0, 1, 0),))


class CasedCircuit(StubCircuit):
    """A stub circuit that marks its stone cells casing, as the probe reads
    one: its class digest the ``klass`` given, and its placed class digest
    a digest of the turn alone (:meth:`turned_digest`), so that layouts of
    one class turn alike."""

    def __init__(self, cells, klass, frame=None):
        super().__init__(cells, frame=frame)
        self.klass = klass
        self.casing = frozenset(cell for cell, state in self.cells.items()
                                if state.name == STONE)

    def turned(self, frame):
        return CasedCircuit({cell: str(state) for cell, state in self.cells.items()},
                            self.klass, frame)

    def class_digest(self):
        return self.klass

    def placed_class_digest(self):
        return self.turned_digest(self.frame.facing, self.frame.mirrored)

    @staticmethod
    def turned_digest(facing, mirrored) -> str:
        return hashlib.sha256(f"{facing} {mirrored}".encode("ascii")).hexdigest()


class TiledCircuit(StubCircuit):
    """A stub circuit that declares tiles, as the probe reads one: ``count``
    copies along x of a lever on stone (or on ``floor``), its tiling digest the ``tiling``
    given at every count and its placed tiling digest a digest of the turn
    alone (:meth:`turned_digest`), so that every count turns alike; each
    unit ``k`` holding ``fillings[k]`` of the tiles' item class as a block
    entity the layout does not write, which is all
    ``proof.unit_fillings`` reads of it."""

    ITEMS = ("minecraft:gold_ingot", "minecraft:iron_ingot")

    def __init__(self, count, fillings=None, tiling="d" * 64, frame=None, floor=None):
        cells = {}
        for k in range(count):
            cells[(k, -1, 0)] = floor or STONE
            cells[(k, 0, 0)] = LEVER_OFF
        super().__init__(cells, frame=frame)
        self.count = count
        self.fillings = tuple(fillings or ((),) * count)
        self.tiling = tiling
        self.floor = floor
        self.tiles = SimpleNamespace(count=count, step=(1, 0, 0),
                                     unit=((0, -1, 0), (0, 0, 0)),
                                     tail=(), items=self.ITEMS)
        self.occupants = {}
        self.block_entities = {
            (k, 0, 0): SimpleNamespace(raw=False, intent=functools.partial(
                lambda held: {"Items": [{"id": item} for item in held]}, held))
            for k, held in enumerate(self.fillings) if held}

    def turned(self, frame):
        return TiledCircuit(self.count, self.fillings, self.tiling, frame, self.floor)

    def tiling_digest(self):
        return self.tiling

    def placed_tiling_digest(self):
        return self.turned_digest(self.frame.facing, self.frame.mirrored)

    @staticmethod
    def turned_digest(facing, mirrored) -> str:
        return hashlib.sha256(f"tiling {facing} {mirrored}".encode("ascii")).hexdigest()


@contextlib.contextmanager
def quiet():
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        yield out


# -- items: the ticker race, and layouts holding contents -------------------

STONE = "minecraft:stone"
DIRT = "minecraft:dirt"
HOPPER = "minecraft:hopper[enabled=true,facing=down]"
CHEST = "minecraft:chest[facing=north,type=single,waterlogged=false]"
COMPARATOR = "minecraft:comparator[facing=north,mode=compare,powered=false]"


def cell_text(case, cell) -> str:
    """The state ``case``'s structure box holds at a layout cell, placed."""
    width, _, length = pm._structure_size(case)
    x, y, z = cell
    return box(case)[(y + 1) * width * length + (z + 1) * width + (x + 1)]


def with_slot(text: str, slot: int, item: str) -> str:
    """A container's saved text with one more stack of ``item`` in
    ``slot``."""
    tag = parse_snbt(text)
    tag["Items"].append(parse_snbt(f'{{Slot:{slot}b,count:1,id:"{item}"}}'))
    return to_snbt(tag)


def race_copy(case, reference, winner, label=None):
    """One copy of ``bench.ticker_race`` as the driver writes it: at rest
    through its wake, both levers pulled at tick 20, the side hoppers
    unlocked, and four ticks later the middle hopper holding ``winner`` in
    its last slot (nothing there where None)."""
    middle, sides = pm._race_hoppers(case)
    levers = [step.at for step in case.scenario.steps if isinstance(step, Use)]
    held = stored(case)
    after = dict(held)
    if winner is not None:
        key = ",".join(str(c) for c in middle)
        after[key] = with_slot(held[key], 4, winner)
    changes = {at: cell_text(case, at).replace("powered=true", "powered=false")
               for at in levers}
    changes.update({cell: cell_text(case, cell).replace("enabled=false", "enabled=true")
                    for cell in sides})
    events = [{"tick": 0, "op": "wake", "immediate": [], "settle": [], "pending": 0}]
    events += [{"tick": 20, "op": "use", "at": list(at), "done": True,
                "found": cell_text(case, at)} for at in levers]
    return driver_copy(case, reference, label=label, events=events, snapshots={
        "rest": snapshot(box(case), 0, held), "_unchanged_2": snapshot(box(case), 20, held),
        "after": snapshot(box(case, changes), 24, after)})


def clear_copy(case, reference, winner, label=None):
    """One copy of ``bench.clear_order`` as the driver writes it: at rest
    through its wake, the lever used, and the cell between the two pistons
    sampled air until a moving piston pushed by ``winner``, ``"down"`` or
    ``"north"``, takes it."""
    raced = [c + 1 for c in pm._CLEAR_RACED]
    moving = f"minecraft:moving_piston[facing={winner},type=normal]"
    events = [{"tick": 0, "op": "wake", "immediate": [], "settle": [], "pending": 0},
              {"tick": 0, "op": "use", "at": list(pm._CLEAR_LEVER), "done": True,
               "found": cell_text(case, pm._CLEAR_LEVER)}]
    return driver_copy(case, reference, label=label, events=events,
                       snapshots={"after": snapshot(box(case), 12)},
                       samples={"x": {"every": 1, "cells": [raced],
                                      "palette": ["minecraft:air", moving],
                                      "rows": [[tick, [0 if tick < 3 else 1]]
                                               for tick in range(14)]}})


def item_case(steps, *, cells=None, block_entities=None, family="stubs", size=(3, 2, 3),
              entities=()):
    """A case on ``pm._layout``'s stone row, south only: a hopper facing down
    at ``(1, 1, 1)``, written at its rest, unless ``cells`` and
    ``block_entities`` say otherwise, and ``entities`` laid in the
    layout."""
    layout = pm._layout(size, {(1, 1, 1): HOPPER} if cells is None else cells, DV,
                        {(1, 1, 1): Contents.hopper(cooldown=0)}
                        if block_entities is None else block_entities)
    layout.entities.extend(entities)
    return pm.compile_layout_cases("items.test", family, layout,
                                   (Scenario("items", steps),),
                                   frames=(("south", False),))[0]


def items_copy(case, events):
    """One copy of ``case`` at its first interior class with ``events``."""
    return driver_copy(case, interior_reference(case), events=events)


WOKEN = {"tick": 0, "op": "wake", "immediate": [], "settle": [], "pending": 0}


@functools.lru_cache(maxsize=None)
def _entity_corpus() -> dict:
    """``fixtures/contents.json``'s entity cases, read once per module:
    each an entity as the 26.4 game itself saved it, having loaded it
    (``tools/probe_contents.py``'s entity sweep), standing at the cell the
    case names."""
    with open(os.path.join(_ROOT, "fixtures", "contents.json"), encoding="utf-8") as handle:
        return json.load(handle)["entities"]["cases"]


def corpus_entity(name: str):
    """Corpus entity case ``name``'s game save, parsed afresh."""
    return parse_snbt(_entity_corpus()[name]["game"])


def game_saved(name: str, origin, cell, uuid) -> dict:
    """An entry of a ``_placed`` snapshot's ``entities`` in the driver's
    form: the game's own save of corpus entity case ``name`` (the entity
    sweep loaded it and saved it), moved to layout cell ``cell`` of a copy
    whose layout's ``(0, 0, 0)`` stands at the world cell ``origin``, as
    the lower tier's paste moves an entity (``_shift_entity``), and holding
    the identity ``uuid``, as a level gives each entity a structure places
    one of its own; its ``pos`` from ``origin``."""
    case = _entity_corpus()[name]
    tag = corpus_entity(name)
    _shift_entity(tag, *(o + c - k for o, c, k in zip(origin, cell, case["cell"])))
    tag["UUID"] = TagIntArray(list(uuid))
    return {"id": case["kind"], "nbt": to_snbt(tag),
            "pos": [float(axis) - o for axis, o in zip(tag["Pos"], origin)]}


# -- what the game answered: the committed fixtures and the canned run -------

#: The committed family fixtures, and the canned run.
MACHINES = os.path.join(_ROOT, "fixtures", "machines")
CANNED = os.path.join(MACHINES, "canned")
#: The trace every copy of ``bench.lamp_line`` facing south left, the
#: 2,720 ``bench.json`` counts and the canned run's four alike, and the
#: hand-built copy too.
GOLDEN = "c630df4ecfebaa42c9ac809e8d79f595b44487d6319b34c693e9906af94f360d"


@functools.lru_cache(maxsize=None)
def committed(path: str) -> bytes:
    """A committed file's bytes, read once per module."""
    with open(path, "rb") as handle:
        return handle.read()


def shipped(*parts: str):
    """``fixtures/machines/<parts...>``, JSON parsed afresh from the bytes
    :func:`committed` read, so a test may change what it is handed."""
    return json.loads(committed(os.path.join(MACHINES, *parts)).decode("utf-8"))


#: The family fixtures committed: the three phase 1 vendored;
#: ``itemways``, HopperRun and its twin, which phase 2 added;
#: ``motion``, the piston rigs of ``rigs.motion_cases()``, and ``pistons``,
#: RetractableBridge and its twin, which phase 3 added; and ``doors``,
#: PistonDoor(2, 2) and its twin, and ``sorters``, ItemSorter's three
#: samples and its one slice's twin, which the first two machines after
#: phase 3 added; and ``sensors``, ObserverTap's three samples and their
#: twins, ``lights``, NightLights' two and SwitchedLights' one and their
#: twins, and ``clocks``, RepeaterClock's two, HopperClock's two and
#: DaylightClock, as it stands by day and at night, and their twins, which
#: the core set's first group added on 2026-11-30; and ``entrances``,
#: HatchEntrance's three samples and HiddenDoor and their twins,
#: ``doors3``, PistonDoor3 and its twin, and ``locks``, CombinationLock's
#: seventeen (dial, key) pairs and its twin, which the core set's second
#: group added the same day; and ``smelters``, SmelterArray's three
#: samples and its twin, ``canes``, CaneFarm's three and its twin, and
#: ``gourds``, GourdFarm's three of pumpkins and three of melons and the
#: pumpkin farm's twin, which the core set's third group added on
#: 2026-12-01; and ``flyers``, FlyingMachine's eighteen samples -- level,
#: up and down, in slime and in honey, at distances 1, 2 and 3 -- and the
#: level slime machine's twin at 3, and ``displays``, SevenSegment on stone
#: and its twin, which the core set's fourth group added, ``flyers`` on
#: 2026-12-01 and ``displays`` on 2026-12-02; and ``jebs``, JebDoor and its
#: twin, ``vaults``, VaultDoor and its twin, ``paintings``, PaintingDoor and
#: its twin, and ``bookkeys``, BookKey's seventeen lamp pairs, the lamp's
#: twin and its door, which the later track's group 5 added; and
#: ``flipflops``, TFlipFlop with its lamp and without and the lamp's twin,
#: ``memories``, MemoryArray's toggle rows of two and three, its latch rows
#: of one, two and three and the latch of one's twin, ``rams``, Ram and its
#: twin, and ``adders``, Calculator and its twin, which the later track's
#: group 6 added; and ``lifts``, PistonElevator at rises 1, 2 and 3 and its
#: twin at 3, ``doors4``, PistonDoor4 and its twin, and ``bolts``,
#: PistonBolt at lengths 8, 12 and 16 and its twin at 8, which the later
#: track's group 7 added; and ``notes``, NoteSequencer's sample tune and its
#: twin, ``shows``, FireworkShow's sample show and its twin, and
#: ``bamboos``, BambooFarm at 1, 2, 3 and 7 units and its twin at 1, which
#: the later track's group 8 added; and ``droppers``, DropperElevator at 1,
#: 2 and 3 units and its twin at 1, and ``harvesters``, PistonHarvester at
#: 1, 2, 3 and 14 plants and its twin at 1, which the later track's group 9
#: added; and ``stations``, CartStation at 1, 2, 3 and 12 units and its twin
#: at 1, and ``halls``, TradingHall's librarian rows of 1, 2, 3 and 8, its
#: mixed three, its twelve and the mixed three's twin, which the later
#: track's group 10 added; and ``unloads``, UnloadStation at 1, 2, 3 and 12
#: units and its twin at 1, ``stores``, StorageHall at 1, 2 and 3 kinds and
#: its twin at 1, and ``bombers``, Bomber at distances 2, 3 and 4 and its
#: twin at 3, which the later track's group 11 added; and ``streams``,
#: ItemStream at 1, 2 and 3 units and its twin at 1, and ``bubbles``,
#: BubbleLift at rises 3, 4 and 5 and its twin at 3, which the later track's
#: group 12 added; and ``elevators``, BubbleElevator at rises 3, 4 and 5
#: and its twin at 3, and ``fields``, WaterHarvestField of wheat, carrots and
#: potatoes and its wheat twin, which the later track's group 13 added; and
#: ``cookers``, ChickenCooker on stone and its twin, ``pens``, CrammingPen
#: and its twin, and ``shears``, ShearStation on stone and its twin, which
#: the later track's group 14 added; and ``apiaries``, HoneyStation on stone
#: and its twin, and ``timbers``, TreeFarm on stone and its twin, which the
#: later track's group 15 added; and ``grinders``, SpawnerGrinder on stone
#: and its twin, and ``towers``, MobTower on stone and its twin, which the
#: later track's group 16 added; and ``ironworks``, IronFarm on stone and its
#: twin, and ``portals``, PortalGoldFarm at 2, 3, 4 and 21 wide and its twin
#: at 2, which the later track's group 17 added. The capture family,
#: ``captures``, is no family of these: its fixture stands in
#: ``fixtures/machines/captured/``, which :func:`shipped_families` does not
#: list. A phase that vendors a family adds it here.
FAMILIES = ("adders", "amenities", "apiaries", "bamboos", "bench", "bolts", "bombers",
            "bookkeys", "bubbles", "canes", "clocks", "cookers", "displays", "doors",
            "doors3", "doors4", "droppers", "elevators", "entrances", "fields",
            "flipflops", "flyers", "gourds", "grinders", "halls", "harvesters",
            "ironworks", "itemways", "jebs", "lifts", "lights", "locks", "memories",
            "motion", "notes", "paintings", "parts", "pens", "pistons", "portals", "rams",
            "sensors", "shears", "shows", "smelters", "sorters", "stations", "stores",
            "streams", "timbers", "towers", "unloads", "vaults")

#: The families the core set's first group vendored, and how many verdicts
#: each added to the shipped table over how many layouts: ObserverTap's
#: three samples and their twins in eight frames; NightLights' two and
#: SwitchedLights' one and their twins; RepeaterClock's two, HopperClock's
#: two, their twins, and DaylightClock's three layouts -- by day, at night
#: and its twin.
GROUP1_FAMILIES = {"sensors": (48, 6), "lights": (48, 6), "clocks": (88, 11)}

#: The families the core set's second group vendored, and how many verdicts
#: each added to the shipped table over how many layouts: HatchEntrance's
#: three samples and HiddenDoor, and their twins, in eight frames (six
#: hatch layouts and the door's two); PistonDoor3 and its twin; and
#: CombinationLock's seventeen (dial, key) pairs and its twin.
GROUP2_FAMILIES = {"entrances": (64, 8), "doors3": (16, 2), "locks": (144, 18)}

#: The shipped table's size once the first group's families were vendored:
#: the 339 verdicts over 220 layouts before them, each as it was, and the
#: group's 184 over 23. What the second group found standing.
BEFORE_GROUP2 = (523, 243)

#: The bench's self-tests the core set's third group added -- a sugar
#: cane grown by the driver's growth step, and its twin on stone -- and
#: how many verdicts they added to the shipped table over how many
#: layouts, one frame each: what the run that vendored every family again
#: on 2026-12-01 found new beside the committed families.
GROUP3_BENCH_RULES = ("bench.random_tick", "bench.random_tick_twin")
GROUP3_BENCH = (2, 2)

#: The shipped table's size once the run that vendored every family again
#: for the third group had written it: the 523 verdicts over 243 layouts
#: before the second group, the second group's 224 over 28, and the
#: bench's two new self-tests, 2 over 2. What the third group's families
#: found standing.
BEFORE_GROUP3 = (749, 273)

#: The families the core set's third group vendored, and how many verdicts
#: each added to the shipped table over how many layouts, in eight frames
#: each: SmelterArray's three samples and its twin; CaneFarm's three and
#: its twin, its two scenarios one verdict a frame; and GourdFarm's three
#: of pumpkins and three of melons, and the pumpkin farm's twin.
GROUP3_FAMILIES = {"smelters": (32, 4), "canes": (32, 4), "gourds": (56, 7)}

#: The shipped table's size once the third group's families were vendored
#: (``--family smelters``, ``canes``, ``gourds`` and ``sorters``, the last
#: adding no verdict): the 749 verdicts over 273 layouts before them, and
#: their 120 over 15. What the fourth group's families found standing.
BEFORE_GROUP4 = (869, 288)

#: The families the core set's fourth group vendored, and how many verdicts
#: each added to the shipped table over how many layouts, in eight frames
#: each: FlyingMachine's eighteen samples and the level slime machine's
#: twin at distance 3; and SevenSegment on stone and its twin.
GROUP4_FAMILIES = {"flyers": (152, 19), "displays": (16, 2)}

#: The shipped table's size once the fourth group's families were vendored
#: (``--family flyers`` on 2026-12-01, then ``--family displays``, finishing
#: on 2026-12-02): the 869 verdicts over 288 layouts before them, and their
#: 168 over 21. What the later track's group 5 found standing.
BEFORE_GROUP5 = (1037, 309)

#: The families the later track's group 5 vendored, and how many verdicts
#: each added to the shipped table over how many layouts, in eight frames
#: each: JebDoor and its twin; VaultDoor and its twin; PaintingDoor and its
#: twin; and BookKey's seventeen lamp pairs, the lamp's twin and its door.
#: ``tests/test_group5_runs.py`` holds each record.
GROUP5_FAMILIES = {"jebs": (16, 2), "vaults": (16, 2), "paintings": (16, 2),
                   "bookkeys": (152, 19)}

#: The shipped table's size once group 5's families were vendored (``--family
#: jebs``, ``vaults``, ``paintings`` and ``bookkeys``): the 1,037 verdicts
#: over 309 layouts before them, and their 200 over 25. What the later
#: track's group 6 found standing.
BEFORE_GROUP6 = (1237, 334)

#: The families the later track's group 6 vendored, and how many verdicts
#: each added to the shipped table over how many layouts, in eight frames
#: each: TFlipFlop with its lamp, without it and the lamp's twin; MemoryArray's
#: toggle rows of two and three, its latch rows of one, two and three and the
#: latch of one's twin -- no toggle row of one, which is the flip-flop's
#: layout; Ram and its twin; and Calculator and its twin.
#: ``tests/test_group6_runs.py`` holds each record.
GROUP6_FAMILIES = {"flipflops": (24, 3), "memories": (48, 6), "rams": (16, 2),
                   "adders": (16, 2)}

#: The families vendored before group 6, written out rather than derived
#: from :data:`FAMILIES`, so that a group's own pins count what stood
#: before it by name and a family vendored later moves none of them: every
#: family of the phases, the first two machines, the core set's four
#: groups and the later track's group 5.
FAMILIES_BEFORE_GROUP6 = frozenset({
    "amenities", "bench", "bookkeys", "canes", "clocks", "displays", "doors",
    "doors3", "entrances", "flyers", "gourds", "itemways", "jebs", "lights",
    "locks", "motion", "paintings", "parts", "pistons", "sensors", "smelters",
    "sorters", "vaults"})

#: The shipped table's size once group 6's families were vendored (``--family
#: flipflops``, ``memories``, ``rams`` and ``adders``): the 1,237 verdicts
#: over 334 layouts before them, and their 104 over 13. Fixed, as each
#: ``BEFORE_GROUP<n>`` is; :data:`SHIPPED_VERDICTS` is the table as it stands
#: and moves with the next group. What the later track's group 7 found
#: standing.
AFTER_GROUP6 = (1341, 347)

#: The families the later track's group 7 vendored, and how many verdicts
#: each added to the shipped table over how many layouts, in eight frames
#: each: PistonElevator at rises 1, 2 and 3 and its twin at 3; PistonDoor4
#: and its twin; and PistonBolt at lengths 8, 12 and 16 -- its tiling's
#: counts 1, 2 and 3, the 8 and the 16 its design asked the game to run
#: among them, so four layouts with the twin at 8 and not the six its
#: design counted. ``tests/test_group7_runs.py`` holds each record.
GROUP7_FAMILIES = {"lifts": (32, 4), "doors4": (16, 2), "bolts": (32, 4)}

#: The families vendored before group 7, written out as
#: :data:`FAMILIES_BEFORE_GROUP6` is: those and group 6's four.
FAMILIES_BEFORE_GROUP7 = frozenset({
    "adders", "amenities", "bench", "bookkeys", "canes", "clocks", "displays",
    "doors", "doors3", "entrances", "flipflops", "flyers", "gourds", "itemways",
    "jebs", "lights", "locks", "memories", "motion", "paintings", "parts",
    "pistons", "rams", "sensors", "smelters", "sorters", "vaults"})

#: The shipped table's size once group 7's families were vendored (``--family
#: lifts``, ``doors4`` and ``bolts``): the 1,341 verdicts over 347 layouts
#: before them, and their 80 over 10. Fixed, as :data:`AFTER_GROUP6` is.
#: What the later track's group 8 found standing.
AFTER_GROUP7 = (1421, 357)

#: The families the later track's group 8 vendored, and how many verdicts
#: each added to the shipped table over how many layouts, in eight frames
#: each: NoteSequencer's sample tune and its twin; FireworkShow's sample
#: show and its twin; and BambooFarm at 1, 2, 3 and 7 units -- its tiling's
#: four counts -- and its twin at 1. ``tests/test_group8_runs.py`` holds
#: each record.
GROUP8_FAMILIES = {"notes": (16, 2), "shows": (16, 2), "bamboos": (40, 5)}

#: The families vendored before group 8, written out as
#: :data:`FAMILIES_BEFORE_GROUP7` is: those and group 7's three.
FAMILIES_BEFORE_GROUP8 = frozenset({
    "adders", "amenities", "bench", "bolts", "bookkeys", "canes", "clocks",
    "displays", "doors", "doors3", "doors4", "entrances", "flipflops", "flyers",
    "gourds", "itemways", "jebs", "lifts", "lights", "locks", "memories", "motion",
    "paintings", "parts", "pistons", "rams", "sensors", "smelters", "sorters",
    "vaults"})

#: The shipped table's size once group 8's families were vendored (``--family
#: notes``, ``shows`` and ``bamboos``): the 1,421 verdicts over 357 layouts
#: before them, and their 72 over 9. Fixed, as :data:`AFTER_GROUP7` is.
AFTER_GROUP8 = (1493, 366)

#: The bench self-tests harness H1 adds (``tools/bench_cases.py``, its
#: DESIGN section 3): 38 rules and 33 twins, each one case run in one frame,
#: so one verdict over one layout apiece. Fixed, as :data:`GROUP3_BENCH` is.
H1_BENCH = (71, 71)

#: The bench's self-tests as the shipped table held them before H1's
#: cascade: the twelve rules ``fixtures/machines/bench.json`` named at
#: ``da829d4``, its 33 records. Every other rule the bench names is one of
#: H1's 71, which the cascade vendored beside them on 2026-12-14.
BENCH_BEFORE_H1 = frozenset({
    "bench.clear_order", "bench.hopper_cooldown", "bench.hopper_cooldown_rest",
    "bench.lamp_line", "bench.lamp_line_twin", "bench.locational",
    "bench.observer_fires", "bench.observer_rest", "bench.random_tick",
    "bench.random_tick_twin", "bench.ticker_race", "bench.ticker_race_2"})


def before_h1(found) -> bool:
    """Whether a pin's verdicts stood in the shipped table before H1's
    cascade: every family's but the self-tests H1 added to the bench. A
    count of what stood before some group leaves those out, as it leaves
    out what any later group vendored -- they came after group 8, though
    the bench is a family every group names before it."""
    return all(verdict.family != "bench" or verdict.rule in BENCH_BEFORE_H1
               for verdict in found)

#: The shipped table's size once H1's cascade has vendored the bench again
#: (``python tools/probe_machines.py --version 26.4 --family bench``): the
#: 1,493 verdicts over 366 layouts after group 8, and H1's 71 over 71. Until
#: that run, ``proven.py`` holds :data:`AFTER_GROUP8`, and every test that
#: holds the table to this is red by design.
AFTER_H1 = (AFTER_GROUP8[0] + H1_BENCH[0], AFTER_GROUP8[1] + H1_BENCH[1])

#: The families the later track's group 9 vendored, and how many verdicts
#: each added to the shipped table over how many layouts, in eight frames
#: each: DropperElevator at 1, 2 and 3 units -- its tiling's three counts --
#: and its twin at 1, the lift of 2 units carrying its ``lift`` and
#: ``restart`` scenarios in one verdict a frame; and PistonHarvester at 1,
#: 2, 3 and 14 plants -- its tiling's four counts -- and its twin at 1.
#: ``tests/test_group9_runs.py`` holds each record.
GROUP9_FAMILIES = {"droppers": (32, 4), "harvesters": (40, 5)}

#: The families vendored before group 9, written out as
#: :data:`FAMILIES_BEFORE_GROUP8` is: those and group 8's three. The bench
#: is among them, H1's self-tests and all: H1's cascade came before the
#: group.
FAMILIES_BEFORE_GROUP9 = frozenset({
    "adders", "amenities", "bamboos", "bench", "bolts", "bookkeys", "canes", "clocks",
    "displays", "doors", "doors3", "doors4", "entrances", "flipflops", "flyers",
    "gourds", "itemways", "jebs", "lifts", "lights", "locks", "memories", "motion",
    "notes", "paintings", "parts", "pistons", "rams", "sensors", "shows", "smelters",
    "sorters", "vaults"})

#: The shipped table's size once group 9's families were vendored (``--family
#: droppers`` and ``harvesters``): the 1,564 verdicts over 437 layouts H1's
#: cascade left, and their 72 over 9. Fixed, as :data:`AFTER_GROUP8` is.
AFTER_GROUP9 = (AFTER_H1[0] + 72, AFTER_H1[1] + 9)


def before_group9(found) -> bool:
    """Whether a pin's verdicts stood in the shipped table before group 9:
    every family's named before it, :data:`FAMILIES_BEFORE_GROUP9`."""
    return {verdict.family for verdict in found} <= FAMILIES_BEFORE_GROUP9

#: The families the later track's group 10 vendored, and how many verdicts
#: each added to the shipped table over how many layouts, in eight frames
#: each: CartStation at 1, 2, 3 and 12 units -- its tiling's four counts --
#: and its twin at 1, the station of 1 and of 2 each carrying ``trips`` and
#: ``ridden`` in one verdict a frame; and TradingHall's librarian rows of
#: 1, 2, 3 and 8 -- its tiling's four counts -- the mixed three, carrying
#: ``stays`` and ``night`` in one verdict a frame, the twelve, and the
#: mixed three's twin. ``tests/test_group10_runs.py`` holds each record.
GROUP10_FAMILIES = {"stations": (40, 5), "halls": (56, 7)}

#: The families vendored before group 10, written out as
#: :data:`FAMILIES_BEFORE_GROUP9` is: those and group 9's two.
FAMILIES_BEFORE_GROUP10 = frozenset({
    "adders", "amenities", "bamboos", "bench", "bolts", "bookkeys", "canes", "clocks",
    "displays", "doors", "doors3", "doors4", "droppers", "entrances", "flipflops",
    "flyers", "gourds", "harvesters", "itemways", "jebs", "lifts", "lights", "locks",
    "memories", "motion", "notes", "paintings", "parts", "pistons", "rams", "sensors",
    "shows", "smelters", "sorters", "vaults"})

#: The shipped table's size once group 10's families were vendored
#: (``--family stations`` and ``halls``): the 1,636 verdicts over 446
#: layouts group 9 left, and their 96 over 12. Fixed, as
#: :data:`AFTER_GROUP9` is.
AFTER_GROUP10 = (AFTER_GROUP9[0] + 96, AFTER_GROUP9[1] + 12)


def before_group10(found) -> bool:
    """Whether a pin's verdicts stood in the shipped table before group 10:
    every family's named before it, :data:`FAMILIES_BEFORE_GROUP10`."""
    return {verdict.family for verdict in found} <= FAMILIES_BEFORE_GROUP10

#: The families the later track's group 11 vendored, and how many verdicts
#: each added to the shipped table over how many layouts, in eight frames
#: each: UnloadStation at 1, 2, 3 and 12 units -- its tiling's four counts --
#: and its twin at 1; StorageHall at 1, 2 and 3 kinds -- its one tiling's
#: three counts -- and its twin at 1; and Bomber at distances 2, 3 and 4 --
#: its tiling's three counts -- and its twin at 3, each case of the bomber
#: its shelled layout. ``tests/test_group11_runs.py`` holds each record.
GROUP11_FAMILIES = {"unloads": (40, 5), "stores": (32, 4), "bombers": (32, 4)}

#: The families vendored before group 11, written out as
#: :data:`FAMILIES_BEFORE_GROUP10` is: those and group 10's two.
FAMILIES_BEFORE_GROUP11 = frozenset({
    "adders", "amenities", "bamboos", "bench", "bolts", "bookkeys", "canes", "clocks",
    "displays", "doors", "doors3", "doors4", "droppers", "entrances", "flipflops",
    "flyers", "gourds", "halls", "harvesters", "itemways", "jebs", "lifts", "lights",
    "locks", "memories", "motion", "notes", "paintings", "parts", "pistons", "rams",
    "sensors", "shows", "smelters", "sorters", "stations", "vaults"})

#: The shipped table's size once group 11's families were vendored
#: (``--family unloads``, ``stores`` and ``bombers``): the 1,732 verdicts
#: over 458 layouts group 10 left, and their 104 over 13. Fixed, as
#: :data:`AFTER_GROUP10` is.
AFTER_GROUP11 = (AFTER_GROUP10[0] + 104, AFTER_GROUP10[1] + 13)


def before_group11(found) -> bool:
    """Whether a pin's verdicts stood in the shipped table before group 11:
    every family's named before it, :data:`FAMILIES_BEFORE_GROUP11`."""
    return {verdict.family for verdict in found} <= FAMILIES_BEFORE_GROUP11

#: The families the later track's group 12 vendored, and how many verdicts
#: each added to the shipped table over how many layouts, in eight frames
#: each: ItemStream at 1, 2 and 3 units -- its tiling's three counts -- and
#: its twin at 1; and BubbleLift at rises 3, 4 and 5 -- its tiling's three
#: counts -- and its twin at 3. The capture family the group's water was
#: read off adds none: no capture layout is a verdict.
#: ``tests/test_group12_runs.py`` holds each record.
GROUP12_FAMILIES = {"streams": (32, 4), "bubbles": (32, 4)}

#: The families vendored before group 12, written out as
#: :data:`FAMILIES_BEFORE_GROUP11` is: those and group 11's three.
FAMILIES_BEFORE_GROUP12 = frozenset({
    "adders", "amenities", "bamboos", "bench", "bolts", "bombers", "bookkeys", "canes",
    "clocks", "displays", "doors", "doors3", "doors4", "droppers", "entrances",
    "flipflops", "flyers", "gourds", "halls", "harvesters", "itemways", "jebs", "lifts",
    "lights", "locks", "memories", "motion", "notes", "paintings", "parts", "pistons",
    "rams", "sensors", "shows", "smelters", "sorters", "stations", "stores", "unloads",
    "vaults"})

#: The shipped table's size once group 12's families were vendored
#: (``--family streams`` and ``bubbles``): the 1,836 verdicts over 471
#: layouts group 11 left, and their 64 over 8. Fixed, as
#: :data:`AFTER_GROUP11` is.
AFTER_GROUP12 = (AFTER_GROUP11[0] + 64, AFTER_GROUP11[1] + 8)


def before_group12(found) -> bool:
    """Whether a pin's verdicts stood in the shipped table before group 12:
    every family's named before it, :data:`FAMILIES_BEFORE_GROUP12`."""
    return {verdict.family for verdict in found} <= FAMILIES_BEFORE_GROUP12

#: The families the later track's group 13 vendored, and how many verdicts
#: each added to the shipped table over how many layouts, in eight frames
#: each: BubbleElevator at rises 3, 4 and 5 -- its tiling's three counts --
#: and its twin at 3; and WaterHarvestField of wheat, carrots and potatoes
#: and its wheat twin, the wheat field's two scenarios, ``harvest`` and
#: ``unconverted``, carried in one verdict a frame.
#: ``tests/test_group13_runs.py`` holds each record.
GROUP13_FAMILIES = {"elevators": (32, 4), "fields": (32, 4)}

#: The families vendored before group 13, written out as
#: :data:`FAMILIES_BEFORE_GROUP12` is: those and group 12's two.
FAMILIES_BEFORE_GROUP13 = frozenset({
    "adders", "amenities", "bamboos", "bench", "bolts", "bombers", "bookkeys", "bubbles",
    "canes", "clocks", "displays", "doors", "doors3", "doors4", "droppers", "entrances",
    "flipflops", "flyers", "gourds", "halls", "harvesters", "itemways", "jebs", "lifts",
    "lights", "locks", "memories", "motion", "notes", "paintings", "parts", "pistons",
    "rams", "sensors", "shows", "smelters", "sorters", "stations", "stores", "streams",
    "unloads", "vaults"})

#: The shipped table's size once group 13's families were vendored
#: (``--family elevators`` and ``fields``): the 1,900 verdicts over 479
#: layouts group 12 left, and their 64 over 8. Fixed, as
#: :data:`AFTER_GROUP12` is.
AFTER_GROUP13 = (AFTER_GROUP12[0] + 64, AFTER_GROUP12[1] + 8)


def before_group13(found) -> bool:
    """Whether a pin's verdicts stood in the shipped table before group 13:
    every family's named before it, :data:`FAMILIES_BEFORE_GROUP13`."""
    return {verdict.family for verdict in found} <= FAMILIES_BEFORE_GROUP13

#: The families the later track's group 14 vendored, and how many verdicts
#: each added to the shipped table over how many layouts, in eight frames
#: each, a rule and its twin a family: ChickenCooker on stone, its six
#: scenarios -- ``fires`` and ``loaded`` and the four stages ``lays``,
#: ``cooks``, ``brood`` and ``boxed`` -- carried in one verdict a frame;
#: CrammingPen; and ShearStation on stone, ``fires`` and its two stages
#: ``shears`` and ``grazes`` in one. ``tests/test_group14_runs.py`` holds
#: each record.
GROUP14_FAMILIES = {"cookers": (16, 2), "pens": (16, 2), "shears": (16, 2)}

#: The families vendored before group 14, written out as
#: :data:`FAMILIES_BEFORE_GROUP13` is: those and group 13's two.
FAMILIES_BEFORE_GROUP14 = frozenset({
    "adders", "amenities", "bamboos", "bench", "bolts", "bombers", "bookkeys", "bubbles",
    "canes", "clocks", "displays", "doors", "doors3", "doors4", "droppers", "elevators",
    "entrances", "fields", "flipflops", "flyers", "gourds", "halls", "harvesters",
    "itemways", "jebs", "lifts", "lights", "locks", "memories", "motion", "notes",
    "paintings", "parts", "pistons", "rams", "sensors", "shows", "smelters", "sorters",
    "stations", "stores", "streams", "unloads", "vaults"})

#: The shipped table's size once group 14's families were vendored
#: (``--family pens``, ``shears`` and ``cookers``): the 1,964 verdicts over
#: 487 layouts group 13 left, and their 48 over 6. Fixed, as
#: :data:`AFTER_GROUP13` is.
AFTER_GROUP14 = (AFTER_GROUP13[0] + 48, AFTER_GROUP13[1] + 6)


def before_group14(found) -> bool:
    """Whether a pin's verdicts stood in the shipped table before group 14:
    every family's named before it, :data:`FAMILIES_BEFORE_GROUP14`."""
    return {verdict.family for verdict in found} <= FAMILIES_BEFORE_GROUP14

#: The families the later track's group 15 vendored, and how many verdicts
#: each added to the shipped table over how many layouts, in eight frames
#: each, a rule and its twin a family: HoneyStation on stone, asked
#: ``fills``; and TreeFarm on stone, its three scenarios -- ``fells``,
#: ``full`` and ``grows`` -- carried in one verdict a frame.
#: ``tests/test_group15_runs.py`` holds each record.
GROUP15_FAMILIES = {"apiaries": (16, 2), "timbers": (16, 2)}

#: The families vendored before group 15, written out as
#: :data:`FAMILIES_BEFORE_GROUP14` is: those and group 14's three.
FAMILIES_BEFORE_GROUP15 = frozenset({
    "adders", "amenities", "bamboos", "bench", "bolts", "bombers", "bookkeys", "bubbles",
    "canes", "clocks", "cookers", "displays", "doors", "doors3", "doors4", "droppers",
    "elevators", "entrances", "fields", "flipflops", "flyers", "gourds", "halls",
    "harvesters", "itemways", "jebs", "lifts", "lights", "locks", "memories", "motion",
    "notes", "paintings", "parts", "pens", "pistons", "rams", "sensors", "shears",
    "shows", "smelters", "sorters", "stations", "stores", "streams", "unloads",
    "vaults"})

#: The shipped table's size once group 15's families were vendored
#: (``--family apiaries`` and ``timbers``): the 2,012 verdicts over 493
#: layouts group 14 left, and their 32 over 4. Fixed, as
#: :data:`AFTER_GROUP14` is.
AFTER_GROUP15 = (AFTER_GROUP14[0] + 32, AFTER_GROUP14[1] + 4)


def before_group15(found) -> bool:
    """Whether a pin's verdicts stood in the shipped table before group 15:
    every family's named before it, :data:`FAMILIES_BEFORE_GROUP15`."""
    return {verdict.family for verdict in found} <= FAMILIES_BEFORE_GROUP15

#: The families the later track's group 16 vendored, and how many verdicts
#: each added to the shipped table over how many layouts, in eight frames
#: each, a rule and its twin a family: SpawnerGrinder on stone, its four
#: scenarios -- ``falls``, ``grinds_zombie``, ``grinds_skeleton`` and
#: ``kept`` -- carried in one verdict a frame; and MobTower on stone, its
#: signal scenario ``flushes`` and its three stages, ``sweeps``, ``noon``
#: and ``midnight``, in one a frame. ``tests/test_group16_runs.py`` holds
#: each record.
GROUP16_FAMILIES = {"grinders": (16, 2), "towers": (16, 2)}

#: The families vendored before group 16, written out as
#: :data:`FAMILIES_BEFORE_GROUP15` is: those and group 15's two.
FAMILIES_BEFORE_GROUP16 = frozenset({
    "adders", "amenities", "apiaries", "bamboos", "bench", "bolts", "bombers",
    "bookkeys", "bubbles", "canes", "clocks", "cookers", "displays", "doors", "doors3",
    "doors4", "droppers", "elevators", "entrances", "fields", "flipflops", "flyers",
    "gourds", "halls", "harvesters", "itemways", "jebs", "lifts", "lights", "locks",
    "memories", "motion", "notes", "paintings", "parts", "pens", "pistons", "rams",
    "sensors", "shears", "shows", "smelters", "sorters", "stations", "stores", "streams",
    "timbers", "unloads", "vaults"})

#: The shipped table's size once group 16's families were vendored
#: (``--family grinders`` and ``towers``): the 2,044 verdicts over 497
#: layouts group 15 left, and their 32 over 4. Fixed, as
#: :data:`AFTER_GROUP15` is.
AFTER_GROUP16 = (AFTER_GROUP15[0] + 32, AFTER_GROUP15[1] + 4)


def before_group16(found) -> bool:
    """Whether a pin's verdicts stood in the shipped table before group 16:
    every family's named before it, :data:`FAMILIES_BEFORE_GROUP16`."""
    return {verdict.family for verdict in found} <= FAMILIES_BEFORE_GROUP16

#: The families the later track's group 17 vendored, and how many verdicts
#: each added to the shipped table over how many layouts, in eight frames
#: each: IronFarm on stone, its ``golems`` and ``nights`` carried in one
#: verdict a frame, and its twin; and PortalGoldFarm on stone at 2 wide,
#: asked ``falls``, ``walks`` and ``spawns``, at 3 and 4, asked ``spawns``,
#: at 21, asked ``walks`` and ``spawns``, and its twin at 2.
#: ``tests/test_group17_runs.py`` holds each record.
GROUP17_FAMILIES = {"ironworks": (16, 2), "portals": (40, 5)}

#: The families vendored before group 17, written out as
#: :data:`FAMILIES_BEFORE_GROUP16` is: those and group 16's two.
FAMILIES_BEFORE_GROUP17 = frozenset({
    "adders", "amenities", "apiaries", "bamboos", "bench", "bolts", "bombers",
    "bookkeys", "bubbles", "canes", "clocks", "cookers", "displays", "doors", "doors3",
    "doors4", "droppers", "elevators", "entrances", "fields", "flipflops", "flyers",
    "gourds", "grinders", "halls", "harvesters", "itemways", "jebs", "lifts", "lights",
    "locks", "memories", "motion", "notes", "paintings", "parts", "pens", "pistons",
    "rams", "sensors", "shears", "shows", "smelters", "sorters", "stations", "stores",
    "streams", "timbers", "towers", "unloads", "vaults"})

#: The shipped table's size once group 17's families were vendored
#: (``--family ironworks`` and ``portals``): the 2,076 verdicts over 501
#: layouts group 16 left, and their 56 over 7. Fixed, as
#: :data:`AFTER_GROUP16` is.
AFTER_GROUP17 = (AFTER_GROUP16[0] + 56, AFTER_GROUP16[1] + 7)


def before_group17(found) -> bool:
    """Whether a pin's verdicts stood in the shipped table before group 17:
    every family's named before it, :data:`FAMILIES_BEFORE_GROUP17`."""
    return {verdict.family for verdict in found} <= FAMILIES_BEFORE_GROUP17

#: The families whose records may say ``"stage": true`` -- a scenario a
#: rule's ``stages()`` declares, stood one copy an execution at the ten
#: interior classes of a layout with no dust though its layout is
#: positional -- the later track's group 14's two staged rules', ChickenCooker
#: and ShearStation, and its group 16's one, MobTower. No other family holds
#: one.
STAGED_FAMILIES = frozenset({"cookers", "shears", "towers"})

#: The shipped table's size as it stands: the whole of ``proven.VERDICTS``.
SHIPPED_VERDICTS, SHIPPED_LAYOUTS = AFTER_GROUP17


def shipped_families() -> dict:
    """``{family: fixture}`` for every committed family fixture, each of
    :data:`FAMILIES` among them: a family gone fails the test that asked,
    never shortens its loop, since nothing reads a fixture's absence as a
    pass (D7)."""
    found = {name[:-len(".json")]: shipped(name) for name in sorted(os.listdir(MACHINES))
             if name.endswith(".json")}
    missing = [family for family in FAMILIES if family not in found]
    if missing:
        raise AssertionError(f"fixtures/machines/ holds no {', '.join(missing)}.json: "
                             f"a committed family fixture is gone")
    return found


def shipped_case(data, rule, facing="south", mirrored=False) -> dict:
    """A family fixture's record of one case."""
    return next(case for case in data["cases"]
                if (case["rule"], case["facing"], case["mirrored"]) == (rule, facing, mirrored))


# -- the vendored records, judged again once a process ----------------------


@functools.lru_cache(maxsize=None)
def compiled_cases():
    """Every case the code compiles now -- the bench's self-tests, the part
    rigs, the piston rigs, and each catalog rule's cases in all eight
    frames -- by ``(rule, facing, mirrored, scenario name)``: compiled once
    a process, since a case is immutable -- every read of its layout is a
    fresh copy, so no reader can change the layout another reads -- and
    read as one by :class:`PinTests`, by ``tests/test_item_runs.py`` and by
    ``tests/test_motion_runs.py``."""
    return MappingProxyType({(case.rule, case.facing, case.mirrored, case.local.name): case
                             for case in SELF_TESTS + pm.rig_cases()
                             + pm.rig_cases(family=pm.MOTION)
                             + pm.catalog_cases(pm.catalog_entries())})


@functools.lru_cache(maxsize=None)
def casing_classes() -> MappingProxyType:
    """``{(rule, facing, mirrored): (class, placed_class) or None}`` for
    every circuit the code compiles now -- the part rigs and the piston
    rigs facing south, each catalog rule's cases in all eight frames --
    worked out here from the circuits themselves and not from what the
    probe kept of them: the unturned circuit's ``class_digest()`` and the
    turned one's ``placed_class_digest()`` where the circuit marks any
    casing cell, and None where it marks none. The bench's self-tests are
    layouts with no circuit, so none of theirs is here, and each reads as
    marking no casing cell."""
    found: dict = {}

    def add(rule, circuit, frames):
        for facing, mirrored in frames:
            if not getattr(circuit, "casing", None):
                found[(rule, facing, mirrored)] = None
                continue
            turned = circuit.turned(Frame((0, 0, 0), facing, mirrored=mirrored))
            found[(rule, facing, mirrored)] = (circuit.class_digest(),
                                               turned.placed_class_digest())

    rigs = pm._module("rigs")
    for rig in rigs.cases() + rigs.motion_cases():
        add(rig.id, rig.circuit, (("south", False),))
    catalog = pm._module("catalog")
    for entry in catalog.RULES:
        for instance in catalog.samples(entry):
            for rule, circuit, _, _ in instance.cases():
                add(rule, circuit, FRAMES)
    return MappingProxyType(found)


@functools.lru_cache(maxsize=None)
def _judged_family(family: str) -> dict:
    """``fixtures/machines/<family>.json`` parsed once a process, for
    :func:`vendored_judgment` alone, which hands none of it out but the
    traces it judged, to be read."""
    return json.loads(committed(os.path.join(MACHINES, f"{family}.json")).decode("utf-8"))


def _measured(outcomes, deterministic: bool) -> tuple:
    """``(measures, spread)`` as a record keeps them of ``outcomes``, one a
    kept trace: the one trace's measures and no spread; or of several, each
    measure every trace gave alike, and every measure's least and most,
    None for a least no trace measured and for a most some trace did not
    (``probe_machines.verdict_of``)."""
    if deterministic:
        return dict(outcomes[0].measures), None
    measures, spread = {}, {}
    for name in sorted({name for outcome in outcomes for name in outcome.measures}):
        values = [outcome.measures.get(name) for outcome in outcomes]
        if all(value == values[0] for value in values):
            measures[name] = values[0]
        whole = [value for value in values if value is not None]
        spread[name] = [min(whole) if whole else None,
                        None if None in values or not whole else max(whole)]
    return measures, spread


class VendoredJudgment(NamedTuple):
    """One record of a family fixture, judged again from the traces it
    keeps (:func:`vendored_judgment`): in the shape
    ``tools/bench_machine.py``'s ``compare`` reads the game's judgment in
    (``groups``, ``traces``), with what each trace, judged, says. A record
    that keeps no trace -- a pass whose copies may differ by chance, which
    left several and kept none -- is judged of nothing: its groups,
    outcomes, digests and traces are empty. :meth:`traced` lets it by, so a
    reader walking every record's outcomes passes over it, and every
    property below refuses it by name, since what such a pass did is in its
    record alone and a count of none would read as a pass that showed
    nothing. Its traces and its outcomes' measures are the memo's, shared
    by every reader: read them, never change them."""

    #: The family the record is of, and its key: ``(rule, facing,
    #: mirrored, scenario name)``.
    family: str
    key: tuple
    #: The case the code compiles now for the record.
    case: object
    #: A ``probe_machines.Group`` for each trace the record keeps, in the
    #: record's order -- its groups, or its one trace standing for every
    #: copy at the sites the record names: the trace's digest as the record
    #: names it, the copies it stands for and the classes and seams they
    #: stood at, as the record says, and whether they held, as the trace
    #: judged again says. Empty where it keeps no trace: a pass that may
    #: differ by chance.
    groups: tuple
    #: Each kept trace judged against the case, a
    #: ``probe_machines.Outcome``, one a group.
    outcomes: tuple
    #: Each kept trace's digest taken again of the trace itself, one a
    #: group, so what was judged is known to be the trace the record names.
    digests: tuple
    #: The kept traces, by the digest the record names each by.
    traces: MappingProxyType
    #: The verdict the record gives, as the fixture holds it.
    recorded: str

    def traced(self) -> VendoredJudgment:
        """Itself, where its record keeps a trace, and where it keeps none
        because it is a pass whose copies may differ by chance -- the
        record a pass and its case one ``probe_machines.deterministic_required``
        lets leave several traces, the one record the probe writes with
        none (DaylightClock's ``dusk`` and ``dawn``, whose detector's beat
        falls where the launch's game time puts it). Such a record is judged
        of nothing: its outcomes are none, so a reader walking every
        record's outcomes passes over it, and what it did is in its record
        alone (``played``, ``measures``, ``spread``), while every property
        below still refuses it by name (:meth:`_kept`). Any other record
        that keeps no trace -- a fail, or a case every copy of which must
        leave one trace -- is an ``AssertionError`` naming the record, since
        the probe writes neither."""
        if self.groups:
            return self
        if self.recorded == "pass" and not pm.deterministic_required(self.case):
            return self
        raise AssertionError(
            f"fixtures/machines/{self.family}.json keeps no trace of {self.key}, "
            f"a {self.recorded} the probe writes with one: only a pass whose copies "
            f"may differ by chance keeps none")

    def _kept(self) -> VendoredJudgment:
        """Itself, where its record keeps a trace. Where it keeps none, an
        ``AssertionError`` naming the record, which every property below
        raises: nothing of it can be judged again of a trace, and a count of
        none or a table of nothing would read as a pass that showed
        nothing."""
        if not self.traced().groups:
            raise AssertionError(
                f"fixtures/machines/{self.family}.json keeps no trace of {self.key}, "
                f"a pass whose copies may differ by chance: what it did is in its "
                f"record alone, and nothing of it can be judged again of a trace")
        return self

    @property
    def deterministic(self) -> bool:
        """Whether its copies left one trace."""
        return len(self._kept().groups) == 1

    @property
    def copies(self) -> int:
        """The copies its kept traces stand for."""
        return sum(group.copies for group in self._kept().groups)

    @property
    def held(self) -> int:
        """How many of its copies held, as their traces judged say."""
        return sum(group.copies for group in self._kept().groups if group.held)

    @property
    def verdict(self) -> str:
        """The verdict its traces give, as ``probe_machines.verdict_of``
        gives one: a fail where some copy did not hold; a pass where every
        copy held and left one trace, or the case may differ by chance;
        ``varies`` otherwise."""
        if not all(outcome.held for outcome in self._kept().outcomes):
            return "fail"
        if self.deterministic or not pm.deterministic_required(self.case):
            return "pass"
        return "varies"

    @property
    def measures(self) -> dict:
        """Its measures as its record keeps them (:func:`_measured`)."""
        return _measured(self._kept().outcomes, self.deterministic)[0]

    @property
    def spread(self) -> dict | None:
        """Its measures' spread as its record keeps it, None for one
        trace (:func:`_measured`)."""
        return _measured(self._kept().outcomes, self.deterministic)[1]

    @property
    def wake_changes(self) -> int:
        """The most cells any of its wakes changed."""
        return max(outcome.wake_changes for outcome in self._kept().outcomes)

    @property
    def played(self) -> dict:
        """``{block: [property, ...]}``: what its traces show changing after
        the wake, the build's own properties left out."""
        return pm._by_block(pair for outcome in self._kept().outcomes
                            for pair in outcome.played)

    @property
    def build_changes(self) -> dict:
        """``{block: [property, ...]}``: the build's own properties its
        traces show changing after the wake."""
        return pm._by_block(pair for outcome in self._kept().outcomes
                            for pair in outcome.build_changes)


@functools.lru_cache(maxsize=None)
def vendored_judgment(family: str, rule: str, facing: str, mirrored: bool,
                      scenario_name: str) -> VendoredJudgment:
    """The record of ``(rule, facing, mirrored, scenario_name)`` in
    ``fixtures/machines/<family>.json``, judged again from the traces it
    keeps against the case the code compiles now for it
    (:func:`compiled_cases`): once a process, so :class:`PinTests` and
    ``tests/test_item_runs.py`` read one judgment of each record. No record
    is taken on the strength of a digest: each trace it names is judged,
    and its digest taken again of what was judged (``digests``), for the
    caller to hold equal. A record that keeps no trace, a pass that may
    differ by chance, comes back judged of nothing, which
    :meth:`VendoredJudgment.traced` lets by and every property that would
    read a trace refuses by name.
    A key the family holds no record of, or two, a record no case the code
    compiles now answers, and a trace the fixture does not hold are each an
    ``AssertionError`` naming it."""
    data = _judged_family(family)
    key = (rule, facing, mirrored, scenario_name)
    found = [record for record in data["cases"]
             if (record["rule"], record["facing"], record["mirrored"],
                 record["scenario_name"]) == key]
    if len(found) != 1:
        raise AssertionError(f"fixtures/machines/{family}.json holds {len(found)} "
                             f"records of {key}, and a case is recorded once")
    record, = found
    case = compiled_cases().get(key)
    if case is None:
        raise AssertionError(f"fixtures/machines/{family}.json records {key}, and no "
                             f"case the code compiles now is it")
    every = frozenset(range(256))

    def sites(classes) -> frozenset:
        return every if classes == "all" else frozenset(classes)

    if record["groups"]:
        kept = [(group["trace"], group["copies"], sites(group["classes"]),
                 frozenset(group["seams"]),
                 tuple(tuple(execution) for execution in group["executions"]))
                for group in record["groups"]]
    elif record["trace"] is not None:
        kept = [(record["trace"], record["runs"]["copies"], sites(record["classes"]),
                 frozenset(record["seams"]), ())]
    else:
        kept = []
    missing = [digest for digest, *_ in kept if digest not in data["traces"]]
    if missing:
        raise AssertionError(f"fixtures/machines/{family}.json records {key} with the "
                             f"trace {missing[0][:12]}..., which the fixture does not hold")
    traces = {digest: data["traces"][digest] for digest, *_ in kept}
    outcomes = tuple(pm._outcome(case, traces[digest], digest, None) for digest, *_ in kept)
    groups = tuple(pm.Group(digest, copies, classes, seams, executions, outcome.held)
                   for (digest, copies, classes, seams, executions), outcome
                   in zip(kept, outcomes))
    digests = tuple(pm.trace_digest(traces[digest]) for digest, *_ in kept)
    return VendoredJudgment(family, key, case, groups, outcomes, digests,
                            MappingProxyType(traces), record["verdict"])


@functools.lru_cache(maxsize=None)
def _canned_read() -> tuple:
    """The canned run's report and results, read once per module by the
    harness's own readers."""
    return (tuple(gh.read_report(os.path.join(CANNED, "report.xml"))),
            gh.read_results(os.path.join(CANNED, "out")))


def canned_results() -> list:
    """The canned run's two results, as the driver wrote them: afresh."""
    return json.loads(json.dumps(_canned_read()[1]["canned"]))


@functools.lru_cache(maxsize=None)
def canned_case():
    """``bench.lamp_line`` facing south as the canned run built it: at the
    DataVersion of the game it was captured in, :data:`CANNED_VERSION`'s,
    its pin, placed layout and scenario those of :func:`bench`'s."""
    return next(case for case in pm.self_tests(CANNED_VERSION["world_version"],
                                                rules={"bench.lamp_line"})
                if (case.facing, case.mirrored) == FRAMES[0])


def canned_test(case_id="canned"):
    """The canned run's protocol-2 case as the harness was handed it:
    ``bench.lamp_line`` facing south in its margin (:func:`canned_case`),
    ``toggle``'s steps, in the bench's first batch, standing the copies
    ``canned/in/canned.json`` planned."""
    case = canned_case()
    return gh.CopiesCase(id=case_id, structure=pm.with_margin(case.layout),
                         steps=pm.protocol_steps(case.scenario),
                         runs=shipped("canned", "in", "canned.json")["runs"],
                         environment=pm.BATCH.format(0))


def canned_run() -> gh.HarnessRun:
    """The canned launch as the harness reads one back, its report and its
    results handed out afresh."""
    return gh.HarnessRun(returncode=0, seconds=0.0, workdir="",
                         report=[dataclasses.replace(entry) for entry in _canned_read()[0]],
                         results={"canned": canned_results()})


def schematic_content(schematic) -> tuple:
    """What a schematic holds, its palette's order aside: its size and
    DataVersion, every cell's state in ``y, z, x`` order, its block
    entities and its entities as SNBT."""
    width, height, length = schematic.size
    return (schematic.size, schematic.data_version,
            [str(schematic.get_block(x, y, z)) for y in range(height)
             for z in range(length) for x in range(width)],
            {cell: to_snbt(data) for cell, data in sorted(schematic.block_entities.items())},
            [to_snbt(entity) for entity in schematic.entities])


class _Sequences(unittest.TestCase):
    """Long sequences held equal, a failure naming where they first differ:
    ``assertEqual`` on two differing lists of a plan's 272 copies spends
    seconds building a diff nobody reads."""

    def assertSequencesEqual(self, actual, expected, msg=""):
        actual, expected = list(actual), list(expected)
        if actual == expected:
            return
        prefix = f"{msg}: " if msg else ""
        for index, (one, other) in enumerate(zip(actual, expected)):
            if one != other:
                self.fail(f"{prefix}first difference at index {index}: {one!r} != {other!r}")
        self.fail(f"{prefix}length {len(actual)} != {len(expected)}")


# --------------------------------------------------------------------------


class CircuitCaseTests(unittest.TestCase):
    def setUp(self):
        self.circuit = stub_circuit()
        self.scenario = Scenario("probe", (
            Wake(), Use((0, 0, 0)),
            Expect((2, 0, 1), {"facing": "north"}, name="kept"),
            Delay(((2, 0, 1), {"facing": "north"}), ((1, 0, 1), {"east": "side"}), 2,
                  timeout=42, name="delay_1")))

    def test_eight_cases_pinned_to_the_unturned_layout(self):
        cases = pm.compile_circuit_cases("stub.rule", "stubs", self.circuit,
                                         (self.scenario,), expect="pass")
        self.assertEqual([(c.facing, c.mirrored) for c in cases], list(FRAMES))
        self.assertEqual({c.pin for c in cases}, {self.circuit.layout_digest()})
        for case in cases:
            placed = self.circuit.turned(Frame((0, 0, 0), case.facing,
                                               mirrored=case.mirrored))
            self.assertEqual(case.placed, placed.placed_digest())
            self.assertEqual(case.placed, sc.schematic_digest(case.layout))
            self.assertEqual(case.family, "stubs")
            self.assertEqual(case.local, self.scenario)
        self.assertEqual(len({c.placed for c in cases}), 8)

    def test_cells_go_through_the_world_cell_less_the_box(self):
        for case in pm.compile_circuit_cases("stub.rule", "stubs", self.circuit,
                                             (self.scenario,), expect="pass"):
            placed = self.circuit.turned(Frame((0, 0, 0), case.facing,
                                               mirrored=case.mirrored))
            low = placed.box()[0]
            wanted = [tuple(w - l for w, l in zip(placed.world_cell(cell), low))
                      for cell in self.scenario.cells()]
            self.assertEqual(list(case.scenario.cells()), wanted)
            for local, turned in zip(self.scenario.cells(), case.scenario.cells()):
                self.assertEqual(pm.local_cell(case, turned), local)

    def test_a_delays_halves_turn_as_an_expects_props_do(self):
        repeater = BlockState.parse(
            "minecraft:repeater[delay=1,facing=north,locked=false,powered=false]")
        dust = BlockState.parse(DUST.replace("east=side", "east=side"))
        for case in pm.compile_circuit_cases("stub.rule", "stubs", self.circuit,
                                             (self.scenario,), expect="pass"):
            frame = Frame((0, 0, 0), case.facing, mirrored=case.mirrored)
            expect, delay = case.scenario.steps[2], case.scenario.steps[3]
            self.assertEqual(delay.first[1], expect.props)
            self.assertEqual(expect.props["facing"],
                             frame.state(repeater).properties["facing"])
            turned_dust = frame.state(BlockState(
                "minecraft:redstone_wire", {"east": "side", "north": "none",
                                            "south": "none", "west": "none",
                                            "power": "0"}))
            side = next(k for k, v in turned_dust.properties.items() if v == "side")
            self.assertEqual(delay.then[1], {side: "side"}, (case.facing, case.mirrored))
        self.assertTrue(dust)

    def test_the_identity_frame_alone(self):
        cases = pm.compile_circuit_cases("stub.rule", "stubs", self.circuit,
                                         self.scenario, expect="fail",
                                         frames=(("south", False),))
        self.assertEqual(len(cases), 1)
        self.assertEqual(cases[0].expect, "fail")

    def test_refusals(self):
        for frames in ((), (("up", False),), (("south", 0),),
                       (("south", False), ("south", False))):
            with self.subTest(frames=frames), self.assertRaises(NBTError):
                pm.compile_circuit_cases("stub.rule", "stubs", self.circuit,
                                         (self.scenario,), expect="pass", frames=frames)
        with self.assertRaises(NBTError):
            pm.compile_circuit_cases("stub.rule", "stubs", self.circuit, (),
                                     expect="pass")
        with self.assertRaises(NBTError):  # a stimulus before the wake
            pm.compile_circuit_cases("stub.rule", "stubs", self.circuit,
                                     Scenario("early", (Use((0, 0, 0)), Wake())),
                                     expect="pass")

    def test_no_catalog_gives_no_cases_and_says_so(self):
        name = "heaton_voxel.craft.build.machines.catalog"
        with mock.patch.dict(sys.modules, {name: None}), quiet() as out:
            self.assertEqual(pm.catalog_cases(), ())
            self.assertIsNone(pm.catalog_entries())
        self.assertIn("no catalog yet", out.getvalue())

    def test_no_rigs_gives_no_cases_and_says_so(self):
        name = "heaton_voxel.craft.build.machines.rigs"
        with mock.patch.dict(sys.modules, {name: None}), quiet() as out:
            self.assertEqual(pm.rig_cases(), ())
        self.assertIn("no part rigs yet", out.getvalue())

    def test_a_rig_compiles_its_steps_in_the_identity_frame(self):
        rig = SimpleNamespace(id="part_stub", circuit=self.circuit, outcome="pass",
                              steps=(("wake", 0), ("use", (0, 0, 0)),
                                     ("delay", (0, 0, 0), {"powered": "true"},
                                      (1, 0, 0), {"power": "15"}, 0)))
        fake = SimpleNamespace(cases=lambda: (rig,))
        with mock.patch.object(pm, "_module", lambda name: fake):
            cases = pm.rig_cases()
        self.assertEqual(len(cases), 1)
        case = cases[0]
        self.assertEqual((case.rule, case.family, case.facing, case.mirrored),
                         ("part_stub", "parts", "south", False))
        self.assertEqual(case.local, sc.compile_rig_steps(rig.steps))
        self.assertEqual(case.local.steps[2].name, "delay_1")


class PlanTests(_Sequences):
    #: The self-tests' sizes and LampSwitch's, in its two turns.
    SIZES = ((6, 2, 3), (3, 2, 6), (3, 2, 3), (3, 4, 3), (11, 2, 12), (12, 2, 11))

    @classmethod
    def setUpClass(cls):
        cls.cases = [box_case(size) for size in cls.SIZES]
        cls.plans = [pm.plan_launch(cls.cases, launch, repeats=5, reach="none")[1]
                     for launch in (1, 2)]

    def executions(self):
        """Every execution's copies of every case, by case."""
        for case in self.cases:
            for plan in self.plans:
                for copies in plan["cases"][case.id].runs:
                    yield case, copies

    def test_every_interior_class_once_an_execution(self):
        for case, copies in self.executions():
            inside = [c for c in copies if c.hash_class.interior]
            self.assertEqual(sorted(c.hash_class.index for c in inside), list(range(256)))
            self.assertEqual(len(copies) - len(inside), pm.SEAMS)

    def test_labels_say_the_site(self):
        for case, copies in self.executions():
            for copy in copies:
                site = sc.hash_class(copy.reference, case.size)
                if copy.label.startswith("c"):
                    self.assertTrue(site.interior, copy)
                    self.assertEqual(copy.label, f"c{site.index:03d}")
                else:
                    self.assertFalse(site.interior, copy)

    def test_a_label_keeps_its_residue_in_every_execution(self):
        for case in self.cases:
            residues = {}
            for plan in self.plans:
                for copies in plan["cases"][case.id].runs:
                    for copy in copies:
                        residues.setdefault(copy.label, set()).add(
                            sc.hash_class(copy.reference, case.size).residue)
            self.assertEqual(len(residues), 256 + pm.SEAMS)
            self.assertTrue(all(len(found) == 1 for found in residues.values()))

    def test_ten_executions_at_ten_places(self):
        for case in self.cases:
            places = {copies[0].reference for plan in self.plans
                      for copies in plan["cases"][case.id].runs}
            self.assertEqual(len(places), 10)

    def test_no_two_structures_within_the_gap(self):
        for plan in self.plans:
            boxes = []
            for case in self.cases:
                width, height, length = pm._structure_size(case)
                for copies in plan["cases"][case.id].runs:
                    for copy in copies:
                        x, y, z = copy.at
                        self.assertEqual(y, pm.FLOOR)
                        boxes.append((x, z, x + width - 1, z + length - 1))
            grid = {}
            for number, (x0, z0, x1, z1) in enumerate(boxes):
                for cx in range(x0 >> 4, (x1 >> 4) + 1):
                    for cz in range(z0 >> 4, (z1 >> 4) + 1):
                        grid.setdefault((cx, cz), []).append(number)
            for members in grid.values():
                for i, a in enumerate(members):
                    for b in members[i + 1:]:
                        ax0, az0, ax1, az1 = boxes[a]
                        bx0, bz0, bx1, bz1 = boxes[b]
                        apart = ax1 + 1 < bx0 or bx1 + 1 < ax0 or az1 + 1 < bz0 \
                            or bz1 + 1 < az0
                        self.assertTrue(apart, (boxes[a], boxes[b]))

    def test_rows_inside_the_stride(self):
        for plan in self.plans:
            stride = plan["stride"][2]
            self.assertEqual(plan["stride"], pm.STRIDE)
            for case in self.cases:
                length = pm._structure_size(case)[2]
                for copies in plan["cases"][case.id].runs:
                    zs = [copy.at[2] for copy in copies]
                    self.assertLess(max(zs) + length - min(zs), stride)

    def test_the_stride_is_whole_powers_of_two_of_hash(self):
        x, _, z = pm.STRIDE
        self.assertEqual(x + 961 * z, 1 << 21)

    def test_a_case_that_reaches_no_ordered_collection_runs_one_copy(self):
        case = box_case((3, 2, 3), dust=False)
        self.assertFalse(case.positional)
        classes = []
        for launch in (1, 2):
            plan = pm.plan_launch([case], launch, repeats=5, reach="none")[1]
            for copies in plan["cases"][case.id].runs:
                self.assertEqual(len(copies), 1)
                classes.append(copies[0].hash_class.index)
        self.assertEqual(classes, [(37 * p + 11) % 256 for p in range(10)])

    def test_the_unsweepable_fallback(self):
        case = box_case((3, 3, 70))
        sweep = pm.plan_sweep(case, (0, 5, 0))
        self.assertFalse(sweep.sweepable)
        self.assertEqual(len(sweep.copies), 64)
        self.assertTrue(all(not c.hash_class.interior for c in sweep.copies))
        self.assertEqual(len({c.hash_class.residue for c in sweep.copies}), 64)
        self.assertEqual(sc.seamed_fraction(case.size), 1.0)

    def test_a_layout_too_wide_in_hash_for_a_row_takes_a_row_a_class(self):
        case = box_case((3, 3, 67))
        sweep = pm.plan_sweep(case, (0, 5, 0))
        self.assertTrue(sweep.sweepable)
        inside = [c for c in sweep.copies if c.hash_class.interior]
        self.assertEqual(sorted(c.hash_class.index for c in inside), list(range(256)))
        self.assertEqual(len({c.reference[2] for c in inside}), 256)

    def test_a_case_that_meets_no_ordered_collection_stands_a_copy_every_execution(self):
        # Too wide in hash for a row of sixteen, its band holds no site of
        # some classes (17 x 4 x 67); no interior site at all (2 x 2 x 70):
        # either way every execution stands one copy, so every repeat a
        # verdict counts placed something.
        for size in ((17, 4, 67), (2, 2, 70)):
            case = box_case(size, dust=False)
            self.assertFalse(case.positional)
            for launch in (1, 2):
                plan = pm.plan_launch([case], launch, repeats=5, reach="none")[1]
                with self.subTest(size=size, launch=launch):
                    self.assertEqual([len(c) for c in plan["cases"][case.id].runs],
                                     [1] * 5)

    def test_an_execution_that_would_stand_no_copy_is_refused(self):
        # 17 x 4 x 67 with dust: too wide in hash for a row of sixteen, its
        # band holds no site of a class whose low nibble is 0. Asked for
        # class 0 alone and no seams, an execution would stand nothing, and
        # a verdict would count a run that placed nothing.
        case = box_case((17, 4, 67))
        self.assertTrue(case.positional)
        sweep = pm.plan_sweep(case, (0, 5 + case.reference[1], 0), seams=0)
        self.assertNotIn(0, {copy.hash_class.index for copy in sweep.copies})
        with self.assertRaises(NBTError) as caught:
            pm.plan_launch([case], 2, repeats=3, reach="none", classes=frozenset({0}),
                           seams=0)
        self.assertIn("plan.test (south): repeat 1 of launch 2 would stand no copy",
                      str(caught.exception))
        # A class its band holds stands that one copy every execution.
        plan = pm.plan_launch([case], 2, repeats=3, reach="none", classes=frozenset({17}),
                              seams=0)[1]
        self.assertEqual([len(copies) for copies in plan["cases"][case.id].runs], [1] * 3)

    def test_three_seams_in_four_carry_and_the_rest_borrow(self):
        for case in self.cases:
            reach = case.size[0] + 31 * case.size[1] + 961 * case.size[2]
            sweep = pm.plan_sweep(case, (0, 5 + case.reference[1], 0))
            words = [sc.position_hash(*copy.reference) & 0xFFFF for copy in sweep.copies
                     if not copy.hash_class.interior]
            with self.subTest(size=case.size):
                self.assertEqual((sum(w + reach > 0xFFFF for w in words),
                                  sum(w < 993 for w in words)), (12, 4))

    def test_a_row_deeper_than_the_players_reach_is_refused(self):
        # A structure 25 deep standing at z 8 spans chunk rows 0, 1 and 2;
        # the free lines beside it are in rows 0 and 2.
        case = box_case((3, 3, 23))
        size = pm._structure_size(case)
        row = [pm._place(case, (1 + 4 * j, 5, 9), "s00") for j in range(2)]
        self.assertEqual({copy.at[2] for copy in row}, {8})
        with self.assertRaises(NBTError) as caught:
            pm._stands(row, size, 0)
        self.assertIn("reaches chunk row 1, more than 0 from either free line",
                      str(caught.exception))
        self.assertTrue(pm._stands(row, size, 1))

    def test_a_batch_is_split_where_its_ticks_would_pass_half_the_budget(self):
        def lamps(name, lit):
            layout = Schematic.new(11, 1, 11, DV)
            for x in range(11):
                for z in range(11):
                    layout.set_block(x, 0, z, "minecraft:redstone_lamp[lit=false]" if lit
                                     else "minecraft:stone")
            layout.set_block(0, 0, 0, DUST)
            return pm.compile_layout_cases(name, "bench", layout,
                                           (Scenario("rest", (Wake(),)),),
                                           frames=(("south", False),))[0]

        heavy = [lamps("plan.heavy_a", True), lamps("plan.heavy_b", True)]
        light = [lamps("plan.light_a", False), lamps("plan.light_b", False)]
        # 120 lamps a copy, 272 copies: 32,640 ticks alone, past half the
        # budget with another such case beside it.
        self.assertEqual(pm._load(heavy[0]) * 272, 32640)
        for cases, batches in ((heavy, 2), (light, 1)):
            plan = pm.plan_launch(cases, 1, repeats=1, reach="none")[1]
            with self.subTest(cases=[c.rule for c in cases]):
                self.assertEqual(len(plan["batches"]), batches)
                self.assertLessEqual(sum(sum(p.chunks) for p in plan["cases"].values()),
                                     pm.CHUNKS_PER_BATCH)

    def test_quick_runs_the_diagonal(self):
        plan = pm.plan_launch(self.cases[:1], 1, repeats=1, reach="none",
                              classes=pm.DIAGONAL)[1]
        copies = plan["cases"][self.cases[0].id].runs[0]
        inside = sorted(c.hash_class.index for c in copies if c.hash_class.interior)
        self.assertEqual(inside, [17 * k for k in range(16)])
        self.assertEqual(sorted(c.hash_class.index % 17 for c in copies
                                if c.hash_class.interior), [0] * 16)

    def test_batches_within_their_chunk_and_case_limits(self):
        # The self-tests of the bench's first kinds, each holding no block
        # entity, whose sizes and loads span what a batch is cut by.
        # tools/bench_cases.py's, which name environments and dimensions of
        # their own, are planned in tests/test_probe_plan_h1.py.
        added = {rule for rule, _, _ in
                 bench_cases.builds(DV, lambda rule, *a, **k: (rule, None, None))}
        cases = [case for case in SELF_TESTS if case.rule not in added and case.rule not in (
            "bench.ticker_race", "bench.hopper_cooldown", "bench.hopper_cooldown_rest")]
        cases += [box_case((11, 2, 12)), box_case((12, 2, 11))]
        clock = box_case((3, 2, 3), steps=(Wake(), SetTime(13000)), name="clock")
        cases.insert(3, clock)
        for repeats in (5, 1):
            plan = pm.plan_launch(cases, 1, repeats=repeats, reach="none")[1]
            for environment, ids in plan["batches"].items():
                self.assertTrue(environment.startswith("heaton_voxel:bench_"))
                chunks = sum(sum(plan["cases"][i].chunks) for i in ids)
                self.assertLessEqual(len(ids), 50 // repeats)
                if len(ids) > 1:
                    self.assertLessEqual(chunks, pm.CHUNKS_PER_BATCH)
            self.assertEqual(plan["batches"][plan["cases"][clock.id].environment],
                             [clock.id])
            for case in cases:
                self.assertEqual(len(plan["cases"][case.id].test.runs), repeats)

    def test_the_tests_carry_the_plan(self):
        tests, plan = pm.plan_launch(self.cases[:2], 2, repeats=5, reach="none")
        for test in tests:
            planned = plan["cases"][test.id]
            self.assertIs(planned.test, test)
            self.assertEqual(test.environment, planned.environment)
            self.assertEqual(test.structure.size, pm._structure_size(planned.case))
            self.assertEqual(test.steps, pm.protocol_steps(planned.case.scenario))
            for run, copies in zip(test.runs, planned.runs):
                self.assertEqual([c["label"] for c in run["copies"]],
                                 [c.label for c in copies])
                self.assertEqual([tuple(c["at"]) for c in run["copies"]],
                                 [c.at for c in copies])

    def test_two_cases_that_are_one_test_are_refused(self):
        case = self.cases[0]
        with self.assertRaises(NBTError):
            pm.plan_launch([case, case], 1, repeats=1, reach="none")

    def test_a_named_residue_stands_a_copy_there_in_every_execution(self):
        """A residue a run names stands one more copy each execution,
        ``r00`` for the first: seamed, at that residue in all ten
        executions, beside the copies the case stands without it -- a
        positional case's every class and seam, any other's one copy --
        given for every case or by case id; a residue no seamed site of the
        size has, or none at all, is refused."""
        def unplanned(case, count):
            """``count`` residues a seamed site of the case's size has and
            its plan stands no copy at: ``(r - 31 * 64, 64, 0)`` hashes to
            ``r``."""
            planned = {copy.hash_class.residue for copy in pm.plan_sweep(
                case, (0, 5 + case.reference[1], 0)).copies}
            return [r for r in range(0, 1 << 20, 4099)
                    if not sc.hash_class((r - 31 * 64, 64, 0), case.size).interior
                    and r not in planned][:count]

        positional = bench("bench.lamp_line")
        quiet_case = bench("bench.observer_rest")
        two, one = unplanned(positional, 2), unplanned(quiet_case, 1)
        for case, residues, given in ((positional, tuple(two), tuple(two)),
                                      (quiet_case, {quiet_case.id: tuple(one)}, tuple(one))):
            with self.subTest(rule=case.rule):
                plain = pm.plan_launch([case], 1, repeats=5, reach="none")[1]
                named = [pm.plan_launch([case], launch, repeats=5, reach="none",
                                        residues=residues)[1] for launch in (1, 2)]
                executions = [copies for plan in named for copies in plan["cases"][case.id].runs]
                self.assertEqual(len(executions), 10)
                for p, right in enumerate(executions):
                    extra = [copy for copy in right if copy.label.startswith("r")]
                    self.assertEqual([copy.label for copy in extra],
                                     [f"r{n:02d}" for n in range(len(given))])
                    for copy, residue in zip(extra, given):
                        site = sc.hash_class(copy.reference, case.size)
                        self.assertEqual((site.interior, site.residue), (False, residue))
                    if p < 5:
                        self.assertSequencesEqual(
                            [(c.label, c.hash_class) for c in right if c not in extra],
                            [(c.label, c.hash_class)
                             for c in plain["cases"][case.id].runs[p]],
                            f"execution {p + 1} but its residue copies")
        interior = sc.hash_class(interior_reference(positional), positional.size).residue
        for residue in (interior, 1 << 20, -1, "0x1"):
            with self.subTest(residue=residue), self.assertRaises(NBTError):
                pm.plan_launch([positional], 1, repeats=1, reach="none", residues=(residue,))

    def test_no_residue_is_the_plan_the_vendored_copies_stood_at(self):
        """With no residue named, the plan is the one ``bench.json``'s hash
        samples record the lamp line's first execution standing at, every
        reference of its 272 copies in order, as the game hashed them; and
        an empty list of residues is the same plan."""
        case = bench("bench.lamp_line")
        samples = shipped("bench.json")["hash_samples"]
        for residues in (None, (), {}):
            with self.subTest(residues=residues):
                copies = pm.plan_launch([case], 1, repeats=5, reach="none",
                                        residues=residues)[1]["cases"][case.id].runs[0]
                self.assertSequencesEqual([list(copy.reference) for copy in copies],
                                          [sample[:3] for sample in samples], "references")
                self.assertSequencesEqual([sc.position_hash(*copy.reference)
                                           for copy in copies],
                                          [sample[3] for sample in samples], "hashes")

    def test_scenarios_of_one_layout_and_frame_stand_at_one_set_of_seams(self):
        """Two scenarios of one positional layout at one frame stand their
        seamed copies at the same residues, ``s00`` at the same residue in
        each, in every execution -- a verdict holds only at the residues
        every scenario of it ran at -- though the second's region lies
        further east, where its own seam rows would have fallen at others;
        each still stands at all 256 classes. A case of another layout
        before them is planned as it is alone, and the first scenario
        planned stands where it stands without the rule."""
        width, height, length = 3, 2, 4
        layout = Schematic(width, height, length, DV)
        layout.set_block(0, 0, 0, "minecraft:stone")
        layout.set_block(width - 1, height - 1, length - 1, "minecraft:stone")
        layout.set_block(0, 0, length - 1, DUST)
        scenarios = (Scenario("again", (Wake(), Wait(1))), Scenario("rest", (Wake(),)))
        frames = (("south", False), ("east", False))
        cases = pm.compile_layout_cases("plan.scenarios", "bench", layout, scenarios,
                                        frames=frames)
        other = box_case((5, 2, 3))
        ordered = [other, *cases]
        alone = pm.plan_launch(ordered[:1], 1, repeats=5, reach="none")[1]
        plans = [pm.plan_launch(ordered, launch, repeats=5, reach="none")[1]
                 for launch in (1, 2)]

        def seams(copies, size):
            return [(copy.label, sc.hash_class(copy.reference, size).residue)
                    for copy in copies if not sc.hash_class(copy.reference, size).interior]

        by_frame: dict = {}
        for case in cases:
            by_frame.setdefault((case.facing, case.mirrored), []).append(case)
        self.assertEqual({len(group) for group in by_frame.values()}, {2})
        for (facing, mirrored), (first, second) in sorted(by_frame.items()):
            with self.subTest(facing=facing, mirrored=mirrored):
                self.assertEqual(first.pin, second.pin)
                for plan in plans:
                    for one, two in zip(plan["cases"][first.id].runs,
                                        plan["cases"][second.id].runs):
                        first_seams = seams(one, first.size)
                        self.assertEqual(len(first_seams), pm.SEAMS)
                        self.assertEqual(seams(two, second.size), first_seams)
                        for case, copies in ((first, one), (second, two)):
                            self.assertEqual(
                                {sc.hash_class(copy.reference, case.size).index
                                 for copy in copies
                                 if sc.hash_class(copy.reference, case.size).interior},
                                set(range(256)))
        # Without the rule the second scenarios' own seam rows fall elsewhere,
        # so the test is not passing by chance.
        plain_sweep = pm.plan_sweep

        def own_seams(case, base, *, seams=pm.SEAMS, residues=(), seamed_at=None):
            return plain_sweep(case, base, seams=seams, residues=residues)

        with mock.patch.object(pm, "plan_sweep", own_seams):
            unruled = pm.plan_launch(ordered, 1, repeats=5, reach="none")[1]
        self.assertTrue(any(
            {r for _, r in seams(unruled["cases"][second.id].runs[0], second.size)}
            != {r for _, r in seams(unruled["cases"][first.id].runs[0], first.size)}
            for first, second in by_frame.values()))
        # The cases before the first second scenario stand where they stand
        # without the rule (a later region's x turns on the widths before it).
        self.assertSequencesEqual(plans[0]["cases"][other.id].runs,
                                  alone["cases"][other.id].runs, "the first case")
        self.assertSequencesEqual(plans[0]["cases"][cases[0].id].runs,
                                  unruled["cases"][cases[0].id].runs, "the first scenario")

    def test_seamed_rows_refuse_what_residue_rows_refuse_and_a_residue_twice(self):
        """``plan_sweep(seamed_at=)`` stands each residue given once, in
        rows, and refuses an interior residue, one that is no residue, and
        one given twice."""
        case = bench("bench.lamp_line")
        given = tuple(sorted({copy.hash_class.residue for copy in pm.plan_sweep(
            case, (0, 5 + case.reference[1], 0)).copies if not copy.hash_class.interior}))
        sweep = pm.plan_sweep(case, (4000, 5 + case.reference[1], 0), seamed_at=given)
        placed = [(copy.label, copy.hash_class.residue) for copy in sweep.copies
                  if not copy.hash_class.interior]
        self.assertEqual(placed, [(f"s{n:02d}", r) for n, r in enumerate(given)])
        interior = sc.hash_class(interior_reference(case), case.size).residue
        for bad in ((interior,), (1 << 20,), ("0x1",), (given[0], given[0])):
            with self.subTest(residues=bad), self.assertRaises(NBTError):
                pm.plan_sweep(case, (0, 5 + case.reference[1], 0), seamed_at=bad)

    def stands(self, reach):
        case = self.cases[4]
        plan = pm.plan_launch([case], 1, repeats=2, reach=reach)[1]
        planned = plan["cases"][case.id]
        return case, planned

    def test_no_player_where_none_is_needed(self):
        _, planned = self.stands("none")
        self.assertEqual([run["players"] for run in planned.test.runs], [[], []])

    def test_one_player_west_of_the_region_where_one_anywhere_is_enough(self):
        case, planned = self.stands("anywhere")
        for run, copies in zip(planned.test.runs, planned.runs):
            self.assertEqual(len(run["players"]), 1)
            x, y, z = run["players"][0]
            self.assertEqual(y, pm.FLOOR)
            self.assertEqual(x, min(c.at[0] for c in copies) - pm.PLAYER_OFFSET)

    def test_players_reach_every_chunk_of_every_row(self):
        for reach in (0, 2, None):
            case, planned = self.stands(reach)
            radius = 0 if reach is None else reach
            width, _, length = pm._structure_size(case)
            for run, copies in zip(planned.test.runs, planned.runs):
                stands = [tuple(p) for p in run["players"]]
                self.assertTrue(stands)
                chunks = {(cx, cz) for c in copies
                          for cx in range(c.at[0] >> 4, ((c.at[0] + width - 1) >> 4) + 1)
                          for cz in range(c.at[2] >> 4, ((c.at[2] + length - 1) >> 4) + 1)}
                for cx, cz in chunks:
                    self.assertTrue(any(max(abs(cx - (x >> 4)), abs(cz - (z >> 4))) <= radius
                                        for x, _, z in stands), (reach, cx, cz))
                for x, y, z in stands:
                    self.assertEqual(y, pm.FLOOR)
                    for c in copies:
                        inside = c.at[0] <= x < c.at[0] + width and \
                            c.at[2] <= z < c.at[2] + length
                        self.assertFalse(inside, (x, z, c))
            if reach is None:
                self.assertGreater(len(planned.test.runs[0]["players"]), 16)

    def test_a_vendoring_run_refuses_until_the_reach_is_measured(self):
        with tempfile.TemporaryDirectory() as scratch, \
                mock.patch.object(pm, "read_version", lambda version: VERSION), \
                mock.patch.object(pm.game_harness, "run", side_effect=AssertionError), \
                mock.patch.object(pm, "FIXTURES", os.path.join(scratch, "machines")), \
                mock.patch.object(pm, "PROVEN", os.path.join(scratch, "proven.py")), \
                mock.patch.object(pm, "PLAYER_REACH", None), quiet() as out:
            self.assertEqual(pm.main(["--version", "26.4.1", "--family", "bench"]), 1)
            self.assertEqual(os.listdir(scratch), [])
        self.assertIn("--calibrate", out.getvalue())

    def test_a_dry_run_plans_and_runs_nothing(self):
        with mock.patch.object(pm, "read_version", lambda version: VERSION), \
                mock.patch.object(pm.game_harness, "run", side_effect=AssertionError), \
                mock.patch.object(pm, "PLAYER_REACH", None), quiet() as out:
            self.assertEqual(pm.main(["--version", "26.4.1", "--rule", "bench.observer_rest",
                                      "--dry-run"]), 0)
        text = out.getvalue()
        self.assertIn("a player stands in every chunk", text)
        self.assertIn("launch 2", text)
        self.assertIn("nothing run, nothing written", text)


class WriterTests(unittest.TestCase):
    def setUp(self):
        self.scratch = tempfile.mkdtemp()
        self.addCleanup(lambda: __import__("shutil").rmtree(self.scratch, True))

    def listing(self):
        found = []
        for folder, _, names in os.walk(self.scratch):
            found += [os.path.relpath(os.path.join(folder, n), self.scratch) for n in names]
        return sorted(found)

    def test_text_and_bytes_into_directories_not_yet_there(self):
        text_path = os.path.join(self.scratch, "a", "b", "fixture.json")
        blob_path = os.path.join(self.scratch, "c", "pack", "case.nbt")
        pm.write_files([(text_path, "{\"x\": \"é\"}\n"), (blob_path, b"\x1f\x8b\x00\xff")])
        with open(text_path, "rb") as handle:
            self.assertEqual(handle.read(), "{\"x\": \"é\"}\n".encode("utf-8"))
        with open(blob_path, "rb") as handle:
            self.assertEqual(handle.read(), b"\x1f\x8b\x00\xff")
        self.assertEqual(self.listing(), [os.path.join("a", "b", "fixture.json"),
                                          os.path.join("c", "pack", "case.nbt")])

    def test_a_replaced_target_keeps_its_mode(self):
        path = os.path.join(self.scratch, "kept.txt")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("old")
        os.chmod(path, 0o640)
        pm.write_files([(path, "new")])
        with open(path, encoding="utf-8") as handle:
            self.assertEqual(handle.read(), "new")
        if os.name != "nt":
            self.assertEqual(stat.S_IMODE(os.stat(path).st_mode), 0o640)

    def test_a_failure_before_the_renames_leaves_every_target(self):
        first = os.path.join(self.scratch, "first.txt")
        second = os.path.join(self.scratch, "second.txt")
        for path in (first, second):
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("as it stood")
        real = os.fsync
        calls = []

        def failing(fd):
            calls.append(fd)
            if len(calls) == 2:
                raise OSError("the disk is full")
            return real(fd)

        with mock.patch.object(pm.os, "fsync", failing), self.assertRaises(OSError):
            pm.write_files([(first, "new"), (second, "new")])
        for path in (first, second):
            with open(path, encoding="utf-8") as handle:
                self.assertEqual(handle.read(), "as it stood")
        self.assertEqual(self.listing(), ["first.txt", "second.txt"])

    def test_a_directory_that_cannot_be_made_writes_nothing(self):
        first = os.path.join(self.scratch, "first.txt")
        blocker = os.path.join(self.scratch, "file")
        with open(blocker, "w", encoding="utf-8") as handle:
            handle.write("a file where a directory would go")
        with self.assertRaises(OSError):
            pm.write_files([(first, "new"), (os.path.join(blocker, "x.json"), "new")])
        self.assertFalse(os.path.exists(first))


class PackTests(unittest.TestCase):
    def layout(self):
        layout = Schematic.new(3, 2, 2, DV)
        layout.set_block(0, 0, 0, "minecraft:stone")
        layout.set_block(1, 0, 0, "minecraft:structure_void")
        layout.set_block(2, 1, 1, "minecraft:chest[facing=north,type=single,waterlogged=false]")
        layout.set_block_entity(2, 1, 1, parse_snbt(
            '{id:"minecraft:chest",Items:[{Slot:0b,id:"minecraft:stick",count:3}]}'))
        return layout

    def test_with_margin_moves_block_entities_and_entities(self):
        """The margin moves every block entity with its cell, and every
        entity with the cell it stands in: an item frame's ``Pos`` and its
        ``block_pos``, an int array still, so the frame reads at its cell
        one along every axis as the same frame; anything else's ``Pos``.
        Each is a copy, the layout untouched; an entity standing nowhere is
        refused, naming it."""
        layout = self.layout()
        frame = Occupant.item_frame(Stack("iron_ingot"), on="south", rotation=3)
        layout.entities.append(frame.nbt(DV, cell=(2, 1, 0), uuid=(1, 2, 3, 4)))
        layout.entities.append(parse_snbt('{id:"minecraft:pig",Pos:[0.5d,0.0d,0.5d]}'))
        before = [to_snbt(tag) for tag in layout.entities]
        structure = pm.with_margin(layout)
        self.assertEqual(structure.size, (5, 4, 4))
        for x in range(5):
            for y in range(4):
                for z in range(4):
                    inner = all(1 <= c <= n for c, n in zip((x, y, z), layout.size))
                    want = (layout.get_block(x - 1, y - 1, z - 1) if inner
                            else BlockState("minecraft:air"))
                    self.assertEqual(structure.get_block(x, y, z), want, (x, y, z))
        self.assertEqual(sorted(structure.block_entities), [(3, 2, 2)])
        self.assertEqual(to_snbt(structure.block_entities[(3, 2, 2)]),
                         to_snbt(layout.block_entities[(2, 1, 1)]))
        self.assertIsNot(structure.block_entities[(3, 2, 2)],
                         layout.block_entities[(2, 1, 1)])
        moved, pig = structure.entities
        self.assertIsInstance(moved["block_pos"], TagIntArray)
        self.assertEqual(list(moved["block_pos"]), [3, 2, 1])
        self.assertEqual([float(v) for v in moved["Pos"]], [3.5, 2.5, 1.96875])
        read = Occupant.read(moved, DV)
        self.assertEqual((read.occupant, read.cell), (frame, (3, 2, 1)))
        self.assertEqual([float(v) for v in pig["Pos"]], [1.5, 1.0, 1.5])
        self.assertEqual([to_snbt(tag) for tag in layout.entities], before)
        layout.entities.append(parse_snbt('{id:"minecraft:pig"}'))
        with self.assertRaises(NBTError) as caught:
            pm.with_margin(layout)
        self.assertIn("entity 2 of the layout stands in no cell", str(caught.exception))

    def test_a_pack_reads_back_as_it_was_written(self):
        structure = pm.with_margin(self.layout())
        test = gh.CopiesCase(id="stub", structure=structure, steps=[], runs=[],
                             environment="heaton_voxel:bench_0")
        with tempfile.TemporaryDirectory() as work:
            packs = gh.write_pack(work, [test], VERSION)
            files = []
            for folder, _, names in os.walk(packs):
                files += [os.path.relpath(os.path.join(folder, n), packs).replace(os.sep, "/")
                          for n in names]
            root = "heaton_voxel_bench"
            self.assertEqual(sorted(files), sorted([
                f"{root}/pack.mcmeta",
                f"{root}/data/heaton_voxel/structure/stub.nbt",
                f"{root}/data/heaton_voxel/test_instance/stub.json",
                f"{root}/data/heaton_voxel/test_environment/bench_0.json"]))

            def read(path):
                with open(os.path.join(packs, *path.split("/")), encoding="utf-8") as handle:
                    return json.load(handle)

            self.assertEqual(read(f"{root}/pack.mcmeta"), {"pack": {
                "description": "heaton-voxel machine bench", "min_format": 129,
                "max_format": 129}})
            self.assertEqual(read(f"{root}/data/heaton_voxel/test_instance/stub.json"), {
                "type": "minecraft:function", "environment": "heaton_voxel:bench_0",
                "function": "heaton_voxel:stub", "structure": "minecraft:empty",
                "max_ticks": 1000000, "setup_ticks": 0, "required": True})
            self.assertEqual(read(f"{root}/data/heaton_voxel/test_environment/bench_0.json"), {
                "type": "minecraft:all_of", "definitions": [
                    {"type": "minecraft:game_rules", "rules": {
                        "minecraft:advance_time": False, "minecraft:advance_weather": False,
                        "minecraft:random_tick_speed": 0, "minecraft:spawn_mobs": False,
                        "minecraft:spawn_monsters": False, "minecraft:spawn_patrols": False,
                        "minecraft:spawn_phantoms": False,
                        "minecraft:spawn_wandering_traders": False,
                        "minecraft:spawn_wardens": False}},
                    {"type": "minecraft:clock_time", "clock": "minecraft:overworld",
                     "time": 6000},
                    {"type": "minecraft:weather", "weather": "clear"}]})
            loaded = Schematic.load(os.path.join(
                packs, root, "data", "heaton_voxel", "structure", "stub.nbt"))
        self.assertEqual(loaded.size, structure.size)
        for x in range(5):
            for y in range(4):
                for z in range(4):
                    self.assertEqual(loaded.get_block(x, y, z).canonical(),
                                     structure.get_block(x, y, z).canonical(), (x, y, z))
        self.assertEqual(loaded.get_block(2, 1, 1).name, "minecraft:structure_void")
        self.assertEqual({k: to_snbt(v) for k, v in loaded.block_entities.items()},
                         {k: to_snbt(v) for k, v in structure.block_entities.items()})

    def test_a_planned_case_writes_its_structure_and_its_input(self):
        tests, _ = pm.plan_launch([bench("bench.observer_rest")], 1, repeats=1,
                                  reach="none")
        test = tests[0]
        scenario = test.scenario()
        self.assertEqual(scenario["protocol"], 2)
        self.assertEqual(scenario["mode"], "copies")
        self.assertEqual(scenario["size"], [5, 4, 5])
        self.assertEqual(scenario["structure"], f"heaton_voxel:{test.id}")
        self.assertEqual(test.instance()["structure"], "minecraft:empty")
        self.assertEqual(json.loads(json.dumps(scenario))["steps"],
                         [{"op": "wake", "settle": 10}])

    def test_the_canned_pack_is_what_write_pack_writes(self):
        """The canned run's pack, by content and never by its bytes,
        which zlib writes differently from one implementation to the next
        (``PORTING.md``): ``write_pack`` for the canned case, handed the
        game it was captured in, writes the same files, every JSON and
        ``.mcmeta`` equal as parsed, the structure loading to the same
        schematic -- the lamp line in its margin at that game's
        DataVersion, block entities and entities included, the layout the
        newest game's lamp line pins."""
        def listing(root):
            return sorted(os.path.relpath(os.path.join(folder, name), root).replace(os.sep, "/")
                          for folder, _, names in os.walk(root) for name in names)

        captured = os.path.join(CANNED, "pack")
        files = listing(captured)
        structure = "heaton_voxel_bench/data/heaton_voxel/structure/canned.nbt"
        self.assertEqual(files, [
            structure,
            "heaton_voxel_bench/data/heaton_voxel/test_environment/bench_0.json",
            "heaton_voxel_bench/data/heaton_voxel/test_instance/canned.json",
            "heaton_voxel_bench/pack.mcmeta"])
        loaded = Schematic.load(os.path.join(captured, *structure.split("/")))
        self.assertEqual(loaded.data_version, CANNED_VERSION["world_version"])
        self.assertEqual(schematic_content(loaded),
                         schematic_content(pm.with_margin(canned_case().layout)))
        self.assertEqual((canned_case().pin, canned_case().placed),
                         (bench("bench.lamp_line").pin, bench("bench.lamp_line").placed))
        with tempfile.TemporaryDirectory() as work:
            packs = gh.write_pack(work, [canned_test()], CANNED_VERSION)
            self.assertEqual(listing(packs), files)
            for name in files:
                written = os.path.join(packs, *name.split("/"))
                with self.subTest(file=name):
                    if name == structure:
                        self.assertEqual(schematic_content(Schematic.load(written)),
                                         schematic_content(loaded))
                        continue
                    with open(written, encoding="utf-8") as handle:
                        self.assertEqual(json.load(handle),
                                         shipped("canned", "pack", *name.split("/")))


def docstring_tables(text: str) -> list:
    """The first column of every row of each simple table in ``text``: a
    table is three rule lines of ``=`` runs, its rows between the second
    and the third, a row's continuation lines blank in the first column."""
    tables: list = []
    rows: list = []
    rules = 0
    for line in text.splitlines():
        if line[:1] == "=" and set(line) <= {"=", " "}:
            rules += 1
            if rules % 3 == 0:
                tables.append(rows)
            rows = []
        elif rules % 3 == 2 and line[:1] not in ("", " "):
            rows.append(line.split()[0])
    return tables


def bench_java_method(name: str) -> str:
    """The text of one method of ``tools/gametest/Bench.java``, from its
    signature (``name`` up to its opening brace, which must be the only
    such line) to its closing brace, by counting braces outside string and
    character literals and comments."""
    with open(gh.BENCH_JAVA, encoding="utf-8") as handle:
        text = handle.read()
    starts = [i for i in range(len(text)) if text.startswith(name, i)
              and text[i:text.find("\n", i)].rstrip().endswith("{")]
    if len(starts) != 1:
        raise AssertionError(f"{name!r} opens {len(starts)} blocks in Bench.java, not one")
    depth, i = 0, text.index("{", starts[0])
    while True:
        if text.startswith("//", i):
            i = text.index("\n", i)
            continue
        char = text[i]
        if char in "\"'":
            end = i + 1
            while text[end] != char:
                end += 2 if text[end] == "\\" else 1
            i = end + 1
            continue
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return text[starts[0]:i + 1]
        i += 1


def java_code(text: str) -> str:
    """Java text with its ``//`` comments taken out, line by line (the
    driver writes no ``//`` inside a string literal that matters here)."""
    return "\n".join(line.split("//", 1)[0] for line in text.splitlines())


class ProtocolTests(unittest.TestCase):
    def test_put_and_loose_are_steps_and_put_is_no_longer_reserved(self):
        """Phase 2's two ops are protocol 2's steps after phase 1's: ``put``,
        a player's put into a container, and ``loose``, the item entities in
        a box; phase 3's ``still``, the box come still, follows them, and
        the core set's third group's ``random_tick``, the growth step, after
        it; then H1's twelve, ``spawn`` and ``player`` among them, so the
        reserved list is empty and no op is both. The module docstring's
        first table lists the steps in ``STEP_OPS`` order, and its second
        names protocol 1's six new ops, H1's three ``_abs`` forms last. This
        pins the harness's own lists and text, which ``Bench.java`` keeps
        alike by hand (held below)."""
        self.assertEqual(gh.STEP_OPS, (
            "snapshot", "wake", "record", "wait_until", "watch", "use", "press", "pulse",
            "drop", "time", "wait", "sample", "put", "loose", "still", "random_tick",
            "spawn", "player", "hurt", "use_item", "ride", "effect", "raid", "place", "biome",
            "structure", "count", "discard"))
        self.assertEqual(gh.RESERVED_OPS, {})
        self.assertFalse(set(gh.STEP_OPS) & set(gh.RESERVED_OPS))
        steps, protocol_one = docstring_tables(gh.__doc__)
        self.assertEqual(tuple(steps), gh.STEP_OPS)
        self.assertEqual(protocol_one, ["put_abs", "entities_abs", "random_tick_abs",
                                        "spawn_abs", "discard_abs", "hurt_abs"])
        with open(gh.BENCH_JAVA, encoding="utf-8") as handle:
            code = java_code(handle.read())
        self.assertIn("static final Map<String, String> RESERVED = Map.of();", code)
        self.assertNotIn('"random_tick", "MC"', code)

    def test_random_tick_grows_the_box_after_the_levels_tick(self):
        """The driver's growth step: checked as a box, its ticks 1 to
        ``MAX_TICKS`` and its until's ``at`` inside the box and its block one the game
        has; each copy's growth its own, an event ``random_tick`` naming the
        box, the ticks and the until, and the copy's last stimulus; ticked
        once a call after the pulses end and before the samples, every cell
        whose state ``isRandomlyTicking`` handed its own ``randomTick`` with
        the level's random, ended at its tick plus ``ticks`` or by its
        until read after the box was ticked; an execution not ended while
        one runs; and protocol 1's ``random_tick_abs`` ticked first in its
        pump, its run not ended while one runs. This pins the driver's own
        text."""
        check = java_code(bench_java_method("void check(JsonObject step)"))
        grow = check[check.index('case "random_tick"'):check.index('case "still"')]
        for words in ("box(step);", 'integer(step.get("ticks"), "ticks", 1, MAX_TICKS);',
                      'inside(until.get("at"));', 'Growth.block(string(until, "block")'):
            self.assertIn(words, grow)
        perform = java_code(bench_java_method("void randomTick(JsonObject step, long now)"))
        for words in ('event(now, "random_tick")', "growths.add(new Growth(",
                      "copy.world(asked.get(\"at\"))", "now + ticks",
                      "copy.lastStimulus = now;", 'event.add("until", asked);'):
            self.assertIn(words, perform)
        tick = java_code(bench_java_method("boolean tick(ServerLevel level, long now)"))
        self.assertIn("if (end <= now) {", tick)
        self.assertIn("state.isRandomlyTicking()", tick)
        self.assertIn("state.randomTick(level, pos, level.getRandom());", tick)
        self.assertLess(tick.index("randomTick("), tick.index("until != null"))
        with open(gh.BENCH_JAVA, encoding="utf-8") as handle:
            code = java_code(handle.read())
        self.assertIn("            endPulses(now);\n            Growth.due(level, growths, now);\n"
                      "            sampleDue(now);\n            advance(now);", code)
        self.assertIn("if (pulses.isEmpty() && samplers.isEmpty() && growths.isEmpty()) {",
                      java_code(bench_java_method("void advance(long now)")))
        pump = java_code(bench_java_method("void pump(long tick)"))
        self.assertLess(pump.index("Growth.due(level, growths, tick);"),
                        pump.index("sampler.at(tick);"))
        self.assertIn("tick >= resumeAt && growths.isEmpty()", pump)
        self.assertIn('case "random_tick_abs" -> {', code)

    def test_the_driver_checks_and_performs_every_step_and_no_other(self):
        """``Bench.java`` keeps ``STEP_OPS`` by hand: the switch that checks
        a step and the one that performs it each name every op of it and no
        other, ``still`` among them. This pins the driver's own text."""
        label = re.compile(r'case\s+((?:"[a-z_]+"\s*,\s*)*"[a-z_]+")\s*->')
        for method in ("void check(JsonObject step)", "Hold perform(JsonObject step, long now)"):
            with self.subTest(method=method):
                ops = set()
                for found in label.findall(java_code(bench_java_method(method))):
                    ops.update(re.findall(r'"([a-z_]+)"', found))
                self.assertEqual(ops, set(gh.STEP_OPS))
                self.assertIn("still", ops)

    def test_still_reads_the_box_twice_running_and_records_its_counts(self):
        """The driver's ``still``: its timeout refused outside 0 to
        ``MAX_TICKS`` in the driver's own words; one event a copy, op ``still``, holding
        its ``since``, then its ``satisfied``, ``moving`` and ``pending``; a
        reading counting the moving pistons in the box and the block and
        fluid ticks scheduled there, the wake's own count of what is
        pending. This pins the driver's own text."""
        check = bench_java_method("void check(JsonObject step)")
        self.assertIn('", not an integer from 0 to " + MAX_TICKS', check)
        still = java_code(bench_java_method("Hold still(JsonObject step, long now)"))
        self.assertIn('event(now, "still")', still)
        self.assertIn("step.get(\"timeout\")", still)
        self.assertIn("copy.lastStimulus", still)
        keys = [still.index(f'"{key}"') for key in ("since", "satisfied", "moving", "pending")]
        self.assertEqual(keys, sorted(keys))
        self.assertIn("copy.moving()", still)
        self.assertIn("copy.pending()", still)
        self.assertIn("Blocks.MOVING_PISTON", java_code(bench_java_method("int moving()")))
        pending = java_code(bench_java_method("int pending()"))
        self.assertIn("getBlockTicks()", pending)
        self.assertIn("getFluidTicks()", pending)
        self.assertIn('copy.wake.addProperty("pending", copy.pending());',
                      java_code(bench_java_method("void endWake()")))

    def test_every_sweep_kind_but_entities_is_the_level_stages_loaded_by_name(self):
        """A sweep of kind ``entities`` is the driver's own; any other is
        handed to ``LevelStage.create(String, Input, GameTestHelper, Path,
        int)``, found by ``Class.forName`` and never named in code anywhere
        else, so ``Bench.java`` compiles alone; a null answer or a
        reflective failure is today's refusal, in its words. ``Execution``
        and ``Input`` stay nested and not private, with the members the
        level stage builds on. This pins the driver's own text."""
        create = java_code(bench_java_method(
            "static Execution create(Input input, GameTestHelper helper, Path out, int run)"))
        self.assertIn('kind.equals("entities") ? new EntitySweep(input, helper, out, run)', create)
        self.assertIn(": levelStage(kind, input, helper, out, run);", create)
        self.assertNotIn("no such kind", create)
        stage = java_code(bench_java_method("static Execution levelStage("))
        self.assertIn('Class.forName("LevelStage")', stage)
        self.assertIn('.getDeclaredMethod("create", String.class, Input.class, '
                      'GameTestHelper.class,', stage)
        self.assertIn("Path.class, int.class)", stage)
        self.assertIn(".invoke(null, kind, input, helper, out, run)", stage)
        self.assertIn("catch (ReflectiveOperationException error)", stage)
        self.assertIn('answered != null ? answered', stage)
        self.assertIn('"sweep kind " + kind + ": no such kind"', stage)
        with open(gh.BENCH_JAVA, encoding="utf-8") as handle:
            code = java_code(handle.read())
        self.assertEqual(code.count("LevelStage"), 1)
        execution = bench_java_method("abstract static class Execution")
        self.assertIn("\n    static final class Input {", code)
        for member in ("final Input input;", "final GameTestHelper helper;",
                       "final ServerLevel level;", "final Path out;", "final int run;",
                       "final JsonObject result =", "void fault(String text) {",
                       "void finish() {", "void acquire(long chunk) {", "abstract void begin();",
                       "abstract void call(long tick);", "abstract void complete();",
                       "static final int PLACE_FLAGS = 818;",
                       "static JsonArray list(JsonObject json, String key) {",
                       "static JsonObject object(JsonElement element, String what) {",
                       "static String string(JsonObject json, String key) {",
                       "static int integer(JsonElement element, String what, long min, long max) {",
                       "static int[] cell(JsonElement element, String what) {"):
            with self.subTest(member=member):
                self.assertIn("\n        " + member, execution)

    def test_each_step(self):
        steps = (Snapshot("rest"), Wake(), Wake(settle=0, changes=None),
                 Expect((1, 2, 3), {"lit": "false"}),
                 Expect((1, 2, 3), {"lit": "true"}, block="minecraft:redstone_lamp",
                        within=4, name="lit_after"),
                 Expect((1, 2, 3), {"lit": "true"}, within=6),
                 WaitUntil((4, 5, 6), {"powered": "true"}, timeout=9, name="fired"),
                 WaitUntil((4, 5, 6), None, timeout=2, name="any",
                           block="minecraft:observer"),
                 Delay(((0, 0, 0), {"powered": "true"}), ((1, 0, 0), {"lit": "true"}), 2,
                       timeout=42, name="delay_1"),
                 Delay(((0, 0, 0), {"powered": "true"}), ((1, 0, 0), {"lit": "true"}), 2,
                       timeout=42),
                 Unchanged("rest"), Use((0, 0, 0)), Press((0, 1, 0)), Pulse((2, 0, 0), 4),
                 Drop((0, 0, 1), "minecraft:stone"), Drop((0, 0, 1), "minecraft:stick", 3),
                 SetTime(13000), Wait(20),
                 Sample([(0, 0, 0), (1, 0, 0)], every=5, ticks=40, name="clock"))
        self.assertEqual(pm.protocol_steps(Scenario("every", steps)), [
            {"op": "snapshot", "name": "rest"},
            {"op": "wake", "settle": 20},
            {"op": "wake", "settle": 0},
            {"op": "record", "label": "_expect_3", "at": [1, 2, 3]},
            {"op": "wait_until", "label": "lit_after", "at": [1, 2, 3],
             "props": {"lit": "true"}, "block": "minecraft:redstone_lamp", "timeout": 4},
            {"op": "wait_until", "label": "_expect_5", "at": [1, 2, 3],
             "props": {"lit": "true"}, "timeout": 6},
            {"op": "wait_until", "label": "fired", "at": [4, 5, 6],
             "props": {"powered": "true"}, "timeout": 9},
            {"op": "wait_until", "label": "any", "at": [4, 5, 6],
             "block": "minecraft:observer", "timeout": 2},
            {"op": "watch", "label": "delay_1",
             "first": {"at": [0, 0, 0], "props": {"powered": "true"}},
             "then": {"at": [1, 0, 0], "props": {"lit": "true"}}, "timeout": 42},
            {"op": "watch", "label": "_delay_9",
             "first": {"at": [0, 0, 0], "props": {"powered": "true"}},
             "then": {"at": [1, 0, 0], "props": {"lit": "true"}}, "timeout": 42},
            {"op": "snapshot", "name": "_unchanged_10"},
            {"op": "use", "at": [0, 0, 0]},
            {"op": "press", "at": [0, 1, 0]},
            {"op": "pulse", "at": [2, 0, 0], "ticks": 4},
            {"op": "drop", "at": [0, 0, 1], "item": "minecraft:stone", "count": 1},
            {"op": "drop", "at": [0, 0, 1], "item": "minecraft:stick", "count": 3},
            {"op": "time", "time": 13000},
            {"op": "wait", "ticks": 20},
            {"op": "sample", "name": "clock", "cells": [[0, 0, 0], [1, 0, 0]],
             "every": 5, "ticks": 40}])

    def test_toggle(self):
        self.assertEqual(pm.protocol_steps(pm.toggle()), [
            {"op": "wake", "settle": 20},
            {"op": "use", "at": [0, 1, 1]},
            {"op": "wait_until", "label": "lit", "at": [5, 1, 2],
             "props": {"lit": "true"}, "timeout": 8},
            {"op": "use", "at": [0, 1, 1]},
            {"op": "wait_until", "label": "dark", "at": [5, 1, 2],
             "props": {"lit": "false"}, "timeout": 12},
            {"op": "snapshot", "name": "end"}])

    def test_toggle_as_the_canned_run_was_handed_it(self):
        """``canned/in/canned.json``, the input the driver read: its steps
        are ``protocol_steps(toggle)``, and the rest of it what the canned
        case writes -- the protocol, the mode, the structure and its size
        in its margin -- but for where the copies stood, which the plan
        decided: classes 0 and 255 in each repeat, each copy one cell in
        from its structure's corner, a repeat's shift moving no class."""
        handed = shipped("canned", "in", "canned.json")
        self.assertEqual(handed["steps"], pm.protocol_steps(pm.toggle()))
        self.assertEqual(json.loads(json.dumps(canned_test().scenario())), handed)
        self.assertEqual((handed["protocol"], handed["mode"], handed["size"], handed["margin"]),
                         (2, "copies", [8, 4, 5], 1))
        case = bench("bench.lamp_line")
        self.assertEqual(len(handed["runs"]), 2)
        for run in handed["runs"]:
            self.assertEqual([copy["label"] for copy in run["copies"]], ["c000", "c255"])
            for copy in run["copies"]:
                site = sc.hash_class(copy["reference"], case.size)
                self.assertEqual(copy["label"], f"c{site.index:03d}")
                self.assertEqual([r - a for r, a in zip(copy["reference"], copy["at"])],
                                 [1, 1, 1])

    def test_every_op_is_one_the_driver_takes(self):
        steps = pm.protocol_steps(Scenario("every", (
            Snapshot("a"), Wake(), Expect((0, 0, 0), {"lit": "true"}), Use((0, 0, 0)),
            Unchanged("a"), Sample([(0, 0, 0)], every=1, ticks=1, name="s"),
            Put((0, 0, 0), STONE), Holds((0, 0, 0), STONE, 1),
            Holds((0, 0, 0), None, 0, within=4, name="h"),
            Lying((0, 0, 0), (1, 1, 1), STONE, 0),
            Lying((0, 0, 0), (1, 1, 1), STONE, 1, within=4, name="l"))))
        self.assertLessEqual({step["op"] for step in steps}, set(gh.STEP_OPS))
        self.assertFalse({step["op"] for step in steps} & set(gh.RESERVED_OPS))
        self.assertLessEqual({"put", "loose"}, {step["op"] for step in steps})

    def test_a_still_compiles_to_its_op_with_its_timeout_and_label(self):
        """A ``Still`` is the driver's ``still``, its timeout as given and
        its label its name, or ``_still_<i>`` unnamed; every op
        ``protocol_steps`` writes for a scenario holding one is one of
        ``STEP_OPS``, and ``still`` is among them."""
        steps = pm.protocol_steps(Scenario("held", (
            Wake(), Use((0, 0, 0)), Still(timeout=20, name="extended"),
            Snapshot("out"), Use((0, 0, 0)), Still(timeout=0))))
        self.assertEqual(steps[2], {"op": "still", "label": "extended", "timeout": 20})
        self.assertEqual(steps[5], {"op": "still", "label": "_still_5", "timeout": 0})
        ops = {step["op"] for step in steps}
        self.assertLessEqual(ops, set(gh.STEP_OPS))
        self.assertIn("still", ops)

    def test_a_put_and_a_count_each_go_to_their_op(self):
        """A ``Put`` is a ``put``, its count and slot always written; a
        ``Holds`` at once a ``record`` at its cell, whose container's items
        are judged here, and with a window a ``wait_until`` asking
        ``holds``; a ``Lying`` at once a ``loose`` over its box, and with a
        window a ``wait_until`` over the box asking ``loose`` -- the item
        null for every item together, and an unnamed count labeled
        ``_holds_<i>`` or ``_lying_<i>`` by its index."""
        steps = (Put((1, 2, 3), STONE), Put((1, 2, 3), "minecraft:iron_ingot", 64, slot=4),
                 Holds((1, 2, 3), STONE, 1), Holds((1, 2, 3), None, 0, name="empty"),
                 Holds((1, 2, 3), "minecraft:iron_ingot", 64, within=640, name="all_in_chest"),
                 Holds((1, 2, 3), None, 5, within=8),
                 Lying((6, 1, 2), (1, 0, -2), STONE, 0),
                 Lying((1, 0, -2), (6, 1, 2), STONE, 1, within=40, name="spilled"),
                 Lying((1, 0, -2), (6, 1, 2), None, 2, within=40))
        self.assertEqual(pm.protocol_steps(Scenario("items", steps)), [
            {"op": "put", "at": [1, 2, 3], "item": STONE, "count": 1, "slot": 0},
            {"op": "put", "at": [1, 2, 3], "item": "minecraft:iron_ingot", "count": 64,
             "slot": 4},
            {"op": "record", "label": "_holds_2", "at": [1, 2, 3]},
            {"op": "record", "label": "empty", "at": [1, 2, 3]},
            {"op": "wait_until", "label": "all_in_chest", "at": [1, 2, 3],
             "holds": {"item": "minecraft:iron_ingot", "count": 64}, "timeout": 640},
            {"op": "wait_until", "label": "_holds_5", "at": [1, 2, 3],
             "holds": {"item": None, "count": 5}, "timeout": 8},
            {"op": "loose", "label": "_lying_6", "from": [1, 0, -2], "to": [6, 1, 2]},
            {"op": "wait_until", "label": "spilled", "from": [1, 0, -2], "to": [6, 1, 2],
             "loose": {"item": STONE, "count": 1}, "timeout": 40},
            {"op": "wait_until", "label": "_lying_8", "from": [1, 0, -2], "to": [6, 1, 2],
             "loose": {"item": None, "count": 2}, "timeout": 40}])
        self.assertEqual(json.loads(json.dumps(pm.protocol_steps(Scenario("items", steps))))[5]
                         ["holds"], {"item": None, "count": 5})

    def test_the_bench_races_and_cooldown_pair_as_handed_to_the_driver(self):
        """The ticker race's steps: a snapshot, the wake, the snapshot its
        ``Unchanged`` compares, both levers used, a wait of four and the
        ``after`` snapshot; the cooldown pair's: a snapshot, the wake and
        the snapshot compared. No label: none of them counts or expects."""
        race = bench("bench.ticker_race")
        self.assertEqual(pm.protocol_steps(race.scenario), [
            {"op": "snapshot", "name": "rest"}, {"op": "wake", "settle": 20},
            {"op": "snapshot", "name": "_unchanged_2"}, {"op": "use", "at": [0, 1, 1]},
            {"op": "use", "at": [4, 1, 1]}, {"op": "wait", "ticks": 4},
            {"op": "snapshot", "name": "after"}])
        for rule in ("bench.hopper_cooldown", "bench.hopper_cooldown_rest"):
            self.assertEqual(pm.protocol_steps(bench(rule).scenario), [
                {"op": "snapshot", "name": "rest"}, {"op": "wake", "settle": 20},
                {"op": "snapshot", "name": "_unchanged_2"}])

    def test_a_port_left_unresolved_is_refused(self):
        with self.assertRaises(NBTError):
            pm.protocol_steps(Scenario("ports", (Wake(), Use("lever"))))


#: An entity sweep's cases as ``tools/probe_contents.py`` hands them to the
#: harness: a name, and an entity's compound as a chunk saves one.
ENTITY_CASES = (
    {"name": "frame.empty", "given": '{Facing:3b,id:"minecraft:item_frame"}'},
    {"name": "frame.item",
     "given": '{Facing:3b,Item:{count:1,id:"minecraft:iron_ingot"},ItemRotation:3b,'
              'id:"minecraft:item_frame"}'},
    {"name": "cart.hopper_items",
     "given": '{Items:[{Slot:0b,count:64,id:"minecraft:iron_ingot"}],'
              'id:"minecraft:hopper_minecart"}'})
#: The keys of every answer the driver gives an entity sweep, as its
#: protocol fixes them.
ENTITY_ANSWER_KEYS = ("name", "once", "twice", "saved", "problems", "signal", "error")
#: The level stage's answer to a case of kind ``asks``, as
#: ``game_harness.SWEEP_ANSWERS`` gives it.
ASKS_ANSWER_KEYS = ("name", "dimension", "floor", "top", "border", "states", "cases", "asks",
                    "real", "error")


class SweepReportTests(unittest.TestCase):
    """Gate 1 over an ``entities`` sweep, the question
    ``tools/probe_contents.py`` asks the driver, its result built here in
    the driver's format: one answer a case, named as the case is, in the
    order asked, each holding the seven keys of an answer, holds, a null
    value a key held; and each way one can be otherwise -- an answer
    missing, one more, two in another order, a key left out -- is found by
    itself alone. Its last two tests hold the level stage's ``asks`` the
    same way."""

    LABEL = "contents_entities#1"

    @staticmethod
    def sweep(kind="entities"):
        return gh.SweepCase(id="contents_entities", kind=kind,
                            cases=[dict(case) for case in ENTITY_CASES],
                            environment="heaton_voxel:contents")

    @staticmethod
    def answers() -> list:
        """An answer for each case, in order: every key held."""
        return [{"name": case["name"], "once": case["given"], "twice": case["given"],
                 "saved": True, "problems": [], "signal": None, "error": None}
                for case in ENTITY_CASES]

    def faults(self, answers, *, faults=(), kind="entities") -> list:
        """Gate 1 over one execution of the sweep that answered ``answers``
        (none written where None) and recorded ``faults``."""
        body = {} if answers is None else {"answers": answers}
        result = FakeHarness().result("contents_entities", 1, "sweep", **body)
        result["faults"] = list(faults)
        run = gh.HarnessRun(returncode=0, seconds=0.1, workdir="",
                            report=[gh.TestReport("heaton_voxel:contents_entities", 0.0)],
                            results={"contents_entities": [result]})
        return gh.check_run(run, [self.sweep(kind)], 1, VERSION)

    def test_one_answer_a_case_in_the_order_asked_holds(self):
        """The input is the sweep the driver reads, and an answer with null
        values, a save that gave nothing and a problem collected, holds
        every key all the same."""
        self.assertEqual(json.loads(json.dumps(self.sweep().scenario())), {
            "protocol": 2, "id": "contents_entities", "mode": "sweep", "kind": "entities",
            "cases": [dict(case) for case in ENTITY_CASES]})
        self.assertEqual(gh.SWEEP_ANSWERS, {"entities": ENTITY_ANSWER_KEYS,
                                            "asks": ASKS_ANSWER_KEYS})
        self.assertEqual(self.faults(self.answers()), [])
        answers = self.answers()
        answers[1].update(once=None, twice=None, saved=False, problems=["no such item"],
                          signal=None, error="thrown")
        self.assertEqual(self.faults(answers), [])

    def test_an_answer_missing_one_more_or_out_of_order_is_found(self):
        empty, item, cart = self.answers()
        glow = dict(empty, name="frame.glow")
        misnamed = dict(item, name="frame.items")
        names = ["frame.empty", "frame.item", "cart.hopper_items"]
        variants = (
            ("the middle answer missing", [empty, cart], ["no answer for 'frame.item'"]),
            ("the last answer missing", [empty, item],
             ["no answer for 'cart.hopper_items'"]),
            ("no answer at all", [], ["no answers, 3 cases asked"]),
            ("no answers written", None, ["no answers, 3 cases asked"]),
            ("one more", [empty, item, cart, glow],
             ["an answer for 'frame.glow', which no case asked"]),
            ("an answer twice", [empty, item, item, cart],
             [f"4 answers for 3 cases: answers for {names[:2] + names[1:]}, cases {names}"]),
            ("two answers swapped", [item, empty, cart],
             ["answer 0 is for 'frame.item' and case 0 is 'frame.empty': answered in "
              "another order than asked"]),
            ("the last two swapped", [empty, cart, item],
             ["answer 1 is for 'cart.hopper_items' and case 1 is 'frame.item': answered in "
              "another order than asked"]),
            ("an answer misnamed", [empty, misnamed, cart],
             ["no answer for 'frame.item'",
              "an answer for 'frame.items', which no case asked"]),
            ("answers in no list", {"frame.empty": 1},
             ["answers {'frame.empty': 1}, not a list of them"]),
            ("an answer that is no object", [empty, "frame.item", cart],
             ["no answer for 'frame.item'", "an answer for None, which no case asked",
              "answer 1 is 'frame.item', not an object"]))
        for name, answers, faults in variants:
            with self.subTest(name):
                self.assertEqual(self.faults(answers),
                                 [f"{self.LABEL}: {fault}" for fault in faults])

    def test_an_answer_lacking_a_key_is_found(self):
        for key in ENTITY_ANSWER_KEYS:
            with self.subTest(key=key):
                answers = self.answers()
                del answers[1][key]
                lacking = [f"answer 1 ({answers[1].get('name')!r}) lacks {key}"]
                if key == "name":
                    lacking = ["no answer for 'frame.item'",
                               "an answer for None, which no case asked"] + lacking
                self.assertEqual(self.faults(answers),
                                 [f"{self.LABEL}: {fault}" for fault in lacking])
        answers = self.answers()
        for answer in answers:
            del answer["signal"], answer["error"]
        self.assertEqual(self.faults(answers), [
            f"{self.LABEL}: answer {index} ({case['name']!r}) lacks signal, error"
            for index, case in enumerate(ENTITY_CASES)])

    def test_a_result_that_faulted_and_answered_nothing_is_its_fault_alone(self):
        """As a copies result that placed nothing is: the driver's fault
        says what happened, and the answers it never gave are not counted
        again. One that answered part of the sweep is held to the rest too.
        A kind nobody answers -- one the level stage does not answer, or any
        kind where it is not beside the driver -- comes back with the fault
        naming it alone."""
        stopped = "an execution stopped before its first case"
        self.assertEqual(self.faults(None, faults=[stopped]), [f"{self.LABEL}: {stopped}"])
        self.assertEqual(self.faults([], faults=[stopped]), [f"{self.LABEL}: {stopped}"])
        refused = "sweep kind level: no such kind"
        self.assertEqual(self.faults(None, faults=[refused], kind="level"),
                         [f"{self.LABEL}: {refused}"])
        self.assertEqual(self.faults(self.answers()[:1], faults=[stopped]), [
            f"{self.LABEL}: {stopped}", f"{self.LABEL}: no answer for 'frame.item'",
            f"{self.LABEL}: no answer for 'cart.hopper_items'"])

    # The level stage's kind, ``asks``: ``tools/probe_level.py`` asks it and
    # ``tools/gametest/LevelStage.java`` answers it through the driver.
    ASKS_LABEL = "level_stage#1"
    ASKS_CASES = ({"name": "overworld", "dir": "x/overworld", "dimension": "minecraft:overworld"},
                  {"name": "nether", "dir": "x/nether", "dimension": "minecraft:the_nether"})

    def asks_sweep(self):
        return gh.SweepCase(id="level_stage", kind="asks",
                            cases=[dict(case) for case in self.ASKS_CASES],
                            environment="heaton_voxel:level")

    def asks_answers(self) -> list:
        """An answer for each case of the ``asks`` sweep, in order: every
        key held."""
        return [{"name": case["name"], "dimension": case["dimension"], "floor": -64,
                 "top": 319, "border": [0.0, 0.0, 59999968.0], "states": 35723, "cases": 3,
                 "asks": 40, "real": 2, "error": None} for case in self.ASKS_CASES]

    def asks_faults(self, answers) -> list:
        result = FakeHarness().result("level_stage", 1, "sweep", answers=answers)
        run = gh.HarnessRun(returncode=0, seconds=0.1, workdir="",
                            report=[gh.TestReport("heaton_voxel:level_stage", 0.0)],
                            results={"level_stage": [result]})
        return gh.check_run(run, [self.asks_sweep()], 1, VERSION)

    def test_an_asks_sweep_answered_a_case_each_with_every_key_holds(self):
        """The level stage's sweep as the driver reads it, and one answer a
        case, in the order asked, holding the ten keys of an answer, holds,
        a null value a key held."""
        self.assertEqual(gh.SWEEP_ANSWERS["asks"], ASKS_ANSWER_KEYS)
        self.assertEqual(json.loads(json.dumps(self.asks_sweep().scenario())), {
            "protocol": 2, "id": "level_stage", "mode": "sweep", "kind": "asks",
            "cases": [dict(case) for case in self.ASKS_CASES]})
        self.assertEqual(self.asks_faults(self.asks_answers()), [])
        answers = self.asks_answers()
        answers[1].update(floor=None, top=None, border=None, error="thrown")
        self.assertEqual(self.asks_faults(answers), [])

    def test_an_asks_answer_short_a_key_or_out_of_order_is_found(self):
        """Each way an ``asks`` answer can be otherwise is found by itself
        alone: a key left out, two answers in another order, one missing."""
        for key in ASKS_ANSWER_KEYS[1:]:
            with self.subTest(key=key):
                answers = self.asks_answers()
                del answers[0][key]
                self.assertEqual(self.asks_faults(answers),
                                 [f"{self.ASKS_LABEL}: answer 0 ('overworld') lacks {key}"])
        overworld, nether = self.asks_answers()
        self.assertEqual(self.asks_faults([nether, overworld]), [
            f"{self.ASKS_LABEL}: answer 0 is for 'nether' and case 0 is 'overworld': "
            f"answered in another order than asked"])
        self.assertEqual(self.asks_faults([overworld]),
                         [f"{self.ASKS_LABEL}: no answer for 'nether'"])


class TraceTests(unittest.TestCase):
    def copy(self):
        case = bench("bench.lamp_line")
        copy = lamp_line_copy(case)
        # A block entity as the driver records it, saveWithoutMetadata's
        # text: no id, which its block's state carries.
        copy["events"].insert(3, {"tick": 21, "op": "record", "label": "x",
                                  "at": [5, 1, 2], "state": LAMP_ON,
                                  "be": '{ Items : [ ] , components : { } }'})
        copy["samples"] = {"clock": {"every": 2, "cells": [[5, 1, 2]],
                                     "palette": [LAMP_OFF, LAMP_ON],
                                     "rows": [[20, [0]], [22, [1]], [24, [1]], [26, [0]]]}}
        return copy

    def test_normalize(self):
        trace = pm.normalize(self.copy())
        self.assertEqual(sorted(trace), ["events", "samples", "snapshots"])
        self.assertEqual(trace["events"][0], [0, "wake", {"immediate": [], "pending": 0,
                                                          "settle": []}])
        self.assertEqual(trace["events"][1], [20, "use", {
            "at": [0, 1, 1], "done": True, "found": LEVER_OFF}])
        self.assertEqual(trace["events"][3][2]["be"], '{Items:[],components:{}}')
        self.assertEqual(list(trace["snapshots"]), ["end"])
        end = trace["snapshots"]["end"]
        self.assertEqual(end["palette"], sorted(end["palette"]))
        self.assertEqual([end["palette"][i] for i in end["cells"]],
                         box(bench("bench.lamp_line")))
        self.assertEqual(trace["samples"]["clock"]["runs"],
                         [[20, 1, [0]], [22, 2, [1]], [26, 1, [0]]])
        self.assertEqual(trace["samples"]["clock"]["palette"], [LAMP_OFF, LAMP_ON])

    def test_a_snapshot_that_records_no_block_entities_is_unread(self):
        copy = self.copy()
        del copy["snapshots"]["end"]["block_entities"]
        with self.assertRaises(ValueError) as caught:
            pm.normalize(copy)
        self.assertIn("no block entities", str(caught.exception))

    def test_where_a_copy_stood_leaves_its_digest(self):
        copy = self.copy()
        digest = pm.trace_digest(pm.normalize(copy))
        for key, value in (("at", [9, 9, 9]), ("reference", [1, 2, 3]), ("label", "s07"),
                           ("hash", 12345), ("set_order", ["self"] * 7),
                           ("occupied_before", 3)):
            other = json.loads(json.dumps(copy))
            other[key] = value
            self.assertEqual(pm.trace_digest(pm.normalize(other)), digest, key)
        other = json.loads(json.dumps(copy))
        other["snapshots"]["_placed"] = snapshot(["minecraft:stone"] * 10, 0)
        self.assertEqual(pm.trace_digest(pm.normalize(other)), digest)

    def test_the_runs_own_identity_is_no_part_of_a_trace(self):
        # Two executions whose results differ in all a run's identity -- the
        # run, the test's origin, the await, the players, the header -- and
        # whose copies are one: judged together, one trace.
        case = bench("bench.lamp_line")
        copy = lamp_line_copy(case)
        results = [{"protocol": 2, "id": case.id, "run": run, "test_origin": origin,
                    "await": {"ticks": ticks, "seconds": ticks / 20}, "players": players,
                    "game": "26.3", "features": features,
                    "copies": [json.loads(json.dumps(copy))]}
                   for run, origin, ticks, players, features in (
                       (1, [1, 2, 3], 5, [], ["minecraft:vanilla"]),
                       (2, [7, 4, -9], 900, [[0, 4, 0]], []))]
        judgment = pm.judge(case, [(1, 1, results[0]), (2, 2, results[1])])
        self.assertEqual((judgment.verdict, judgment.deterministic, judgment.copies),
                         ("pass", True, 2))
        self.assertEqual(list(judgment.traces), [pm.trace_digest(pm.normalize(copy))])
        self.assertEqual(sorted(pm.normalize(copy)), ["events", "samples", "snapshots"])

    def test_a_palette_in_another_order_is_one_trace(self):
        copy = self.copy()
        digest = pm.trace_digest(pm.normalize(copy))
        end = copy["snapshots"]["end"]
        palette = list(reversed(end["palette"]))
        end["cells"] = [palette.index(end["palette"][i]) for i in end["cells"]]
        end["palette"] = palette
        self.assertEqual(pm.trace_digest(pm.normalize(copy)), digest)

    def test_a_state_at_a_tick_moves_it(self):
        copy = self.copy()
        digest = pm.trace_digest(pm.normalize(copy))
        for edit in ("tick", "state", "snapshot", "sample"):
            other = json.loads(json.dumps(copy))
            if edit == "tick":
                other["events"][2]["satisfied"] = 23
            elif edit == "state":
                other["events"][1]["found"] = LEVER_ON
            elif edit == "snapshot":
                other["snapshots"]["end"]["cells"][0] = len(other["snapshots"]["end"]["palette"])
                other["snapshots"]["end"]["palette"].append(LAMP_ON)
            else:
                other["samples"]["clock"]["rows"][1][0] = 23
            self.assertNotEqual(pm.trace_digest(pm.normalize(other)), digest, edit)

    def test_the_digest_is_the_canonical_text_hashed(self):
        trace = {"events": [[0, "wake", {"pending": 0}]], "snapshots": {}, "samples": {}}
        import hashlib
        text = b'heaton-voxel trace 1\n{"events":[[0,"wake",{"pending":0}]],' \
               b'"samples":{},"snapshots":{}}'
        self.assertEqual(pm.trace_digest(trace), hashlib.sha256(text).hexdigest())

    def test_a_canned_copy_normalizes_to_its_golden_digest(self):
        """Every copy of the canned run -- classes 0 and 255, in two
        repeats, each with its own reference, hash and wire-set order --
        leaves one trace, whose digest is pinned: the trace every copy of
        ``bench.lamp_line`` facing south left in the run that vendored
        ``bench.json``, which keeps it key for key, and the trace of the
        hand-built copy above."""
        traces = [pm.normalize(copy) for result in canned_results()
                  for copy in result["copies"]]
        self.assertEqual(len(traces), 4)
        self.assertEqual({pm.trace_digest(trace) for trace in traces}, {GOLDEN})
        data = shipped("bench.json")
        self.assertEqual(shipped_case(data, "bench.lamp_line")["trace"], GOLDEN)
        self.assertEqual(data["traces"][GOLDEN], traces[0])
        self.assertEqual(pm.trace_digest(pm.normalize(lamp_line_copy())), GOLDEN)


class JudgeTests(unittest.TestCase):
    def setUp(self):
        self.case = bench("bench.lamp_line")

    def test_the_runs_a_verdict_records_are_the_fewest_any_launch_had(self):
        copies = [lamp_line_copy(self.case, index=i) for i in (0, 1, 2)]
        judgment = pm.judge(self.case, [(1, 1, {"copies": copies[:1]}),
                                        (1, 2, {"copies": copies[1:2]}),
                                        (2, 1, {"copies": copies[2:]})])
        self.assertEqual((judgment.launches, judgment.repeats, judgment.copies), (2, 1, 3))
        self.assertEqual(pm.count_faults(judgment, 3, 2, 1), [])
        found = pm.count_faults(judgment, 4, 2, 2)
        self.assertEqual(len(found), 1)
        self.assertIn("3 copies came back judged over 2 launches of 1 repeats, and the "
                      "plan stood 4 over 2 of 2", found[0])
        # Each count is held on its own: the copies can come back as many as
        # the plan stood while the launches or the repeats do not.
        for planned, launches, repeats in ((2, 2, 1), (3, 1, 1), (3, 2, 2)):
            with self.subTest(planned=planned, launches=launches, repeats=repeats):
                found = pm.count_faults(judgment, planned, launches, repeats)
                self.assertEqual(len(found), 1)
                self.assertIn(f"and the plan stood {planned} over {launches} of {repeats}",
                              found[0])

    def test_a_pass(self):
        copies = [lamp_line_copy(self.case, index=i) for i in (0, 77, 255)]
        judgment = pm.judge(self.case, [(1, 1, {"copies": copies[:2]}),
                                        (2, 3, {"copies": copies[2:]})])
        self.assertEqual(judgment.verdict, "pass")
        self.assertTrue(judgment.deterministic)
        self.assertEqual(judgment.measures, {"dark": 6, "lit": 2})
        self.assertEqual(judgment.played, {"minecraft:lever": ["powered"],
                                           "minecraft:redstone_lamp": ["lit"]})
        self.assertEqual(judgment.build_changes, {})
        self.assertEqual(judgment.classes, frozenset({0, 77, 255}))
        self.assertEqual((judgment.copies, judgment.held, judgment.launches,
                          judgment.repeats), (3, 3, 2, 1))
        self.assertEqual(list(judgment.traces), [judgment.trace])
        record = pm.case_record(judgment)
        self.assertEqual((record["verdict"], record["groups"], record["failures"],
                          record["spread"]), ("pass", None, None, None))
        self.assertEqual(record["runs"], {"launches": 2, "repeats": 1, "copies": 3})

    def test_traces_that_split_by_class_vary(self):
        early = [lamp_line_copy(self.case, index=i) for i in (0, 1)]
        late = [lamp_line_copy(self.case, index=i, dark=29) for i in (2, 3)]
        for copy in late:
            copy["snapshots"]["end"]["tick"] = 29
        seam = driver_copy(self.case, seamed_reference(self.case),
                           events=toggle_events(dark=29),
                           snapshots={"end": snapshot(box(self.case), 29)})
        judgment = pm.judge(self.case, [(1, 1, {"copies": early + late + [seam]})])
        self.assertEqual(judgment.verdict, "varies")
        self.assertFalse(judgment.deterministic)
        self.assertIsNone(judgment.trace)
        groups = {g.classes: g for g in judgment.groups}
        self.assertEqual(sorted(groups, key=min), [frozenset({0, 1}), frozenset({2, 3})])
        self.assertEqual(groups[frozenset({2, 3})].seams,
                         frozenset({sc.hash_class(seamed_reference(self.case),
                                                  self.case.size).residue}))
        self.assertEqual(judgment.spread["dark"], [6, 7])
        self.assertEqual(judgment.measures, {"lit": 2})
        record = pm.case_record(judgment)
        self.assertEqual(len(record["groups"]), 2)
        self.assertIsNone(record["failures"])
        text = sc.failed_text(record)
        self.assertTrue(text.startswith("toggle: every copy held, and the traces split "
                                        "into 2 groups by site"))

    def test_a_case_that_may_differ_by_chance_passes_split(self):
        case = box_case((3, 2, 3), dust=False, steps=(
            Wake(), Drop((1, 1, 1), "minecraft:stone"),
            WaitUntil((0, 0, 0), {"lit": "true"}, timeout=5, name="seen")),
            family="stubs")
        copies = []
        for number, satisfied in enumerate((3, 4)):
            copies.append(driver_copy(case, interior_reference(case, number), events=[
                {"tick": 0, "op": "wake", "immediate": [], "settle": [], "pending": 0},
                {"tick": 20, "op": "drop", "at": [1, 1, 1], "item": "minecraft:stone",
                 "count": 1, "entity": "minecraft:item"},
                {"tick": 20, "op": "wait_until", "label": "seen", "at": [0, 0, 0],
                 "since": 20, "satisfied": None, "state": "minecraft:stone"}]))
            copies[-1]["events"][2]["satisfied"] = None
            copies[-1]["events"][2]["state"] = f"minecraft:stone_{satisfied}"
        judgment = pm.judge(case, [(1, 1, {"copies": copies})])
        self.assertFalse(pm.deterministic_required(case))
        self.assertEqual(judgment.verdict, "pass")
        self.assertFalse(judgment.deterministic)
        self.assertEqual(judgment.spread, {"seen": [None, None]})

    def test_a_failure_names_its_local_cell(self):
        case = bench("bench.lamp_line", "west", True)
        lamp = case.scenario.steps[2].at
        lever = case.scenario.steps[1].at
        self.assertNotEqual(lamp, (5, 1, 2))
        copy = driver_copy(case, interior_reference(case, 5),
                           events=toggle_events(lit=None, lamp=lamp, lever=lever),
                           snapshots={"end": snapshot(box(case), 28)})
        judgment = pm.judge(case, [(1, 2, {"copies": [copy]})])
        self.assertEqual(judgment.verdict, "fail")
        self.assertEqual(judgment.held, 0)
        first = judgment.failures[0]
        self.assertEqual(first, {"scenario": "toggle", "launch": 1, "repeat": 2,
                                 "copy": "c005", "tick": 28, "observed": LAMP_OFF,
                                 "expect": "lit at (5, 1, 2) asked {lit: true}"})
        record = pm.case_record(judgment)
        self.assertEqual(sc.failed_text(record), "toggle: lit at (5, 1, 2) asked "
                         "{lit: true}, found minecraft:redstone_lamp[lit=false] at tick 28")
        self.assertEqual(record["measures"], {"dark": 6, "lit": None})

    def test_a_use_that_found_no_lever_is_a_failure_not_a_fault(self):
        copy = lamp_line_copy(self.case, found="minecraft:air", done=False, lit=None)
        result = pm.evaluate(self.case, copy)
        self.assertFalse(result.held)
        self.assertEqual(result.failures[0].kind, "stimulus")
        record = pm.failure_record(result.failures[0], 1, 1, "c000")
        self.assertEqual(record["expect"], "the use at (0, 1, 1) found minecraft:air")
        self.assertIsNone(record["observed"])
        self.assertIsNone(record["tick"])
        self.assertEqual(pm.placement_faults(self.case, copy), [])

    def test_the_wake_counts_cells_and_pending_ticks(self):
        copy = lamp_line_copy(self.case)
        copy["events"][0] = {
            "tick": 0, "op": "wake", "pending": 0,
            "immediate": [{"at": [3, 1, 1], "was": "a", "now": "b"}],
            "settle": [{"at": [3, 1, 1], "was": "b", "now": "c", "tick": 2},
                       {"at": [-1, 0, 0], "was": "x", "now": "y", "tick": 4}]}
        result = pm.evaluate(self.case, copy)
        self.assertEqual(result.wake_changes, 2)
        self.assertFalse(result.held)
        record = pm.failure_record(result.failures[0], 1, 1, "c000")
        self.assertEqual(record["expect"], "the wake changed 2 cells, first (3, 1, 1) "
                                           "from a to b")
        copy["events"][0] = {"tick": 0, "op": "wake", "immediate": [], "settle": [],
                             "pending": 3}
        result = pm.evaluate(self.case, copy)
        self.assertEqual(result.wake_changes, 0)
        self.assertEqual(pm.failure_record(result.failures[0], 1, 1, "c")["expect"],
                         "the wake changed 0 cells and left 3 scheduled ticks pending")
        case = bench("bench.observer_fires")
        fired = driver_copy(case, interior_reference(case), events=[
            {"tick": 0, "op": "wake", "pending": 1, "settle": [],
             "immediate": [{"at": [1, 1, 0], "was": "a", "now": "b"}]},
            {"tick": 0, "op": "wait_until", "label": "fired", "at": [1, 1, 1],
             "since": 0, "satisfied": 2,
             "state": "minecraft:observer[facing=north,powered=true]"}])
        result = pm.evaluate(case, fired)
        self.assertTrue(result.held)
        self.assertEqual((result.wake_changes, result.measures), (1, {"fired": 2}))

    def test_measures_count_from_the_last_stimulus(self):
        case = box_case((3, 2, 3), dust=False, family="stubs", steps=(
            Wake(), Use((0, 0, 0)), Wait(5),
            Expect((0, 0, 0), {"powered": "true"}, name="at_once"),
            Pulse((2, 0, 0), 2),
            WaitUntil((1, 1, 1), {"lit": "true"}, timeout=10, name="later"),
            Delay(((0, 0, 0), {"powered": "true"}), ((1, 1, 1), {"lit": "true"}), 2,
                  timeout=40, name="gap")))
        events = [
            {"tick": 0, "op": "wake", "immediate": [], "settle": [], "pending": 0},
            {"tick": 20, "op": "use", "at": [0, 0, 0], "done": True, "found": "minecraft:lever"},
            {"tick": 25, "op": "record", "label": "at_once", "at": [0, 0, 0],
             "state": "minecraft:lever[powered=true]"},
            {"tick": 25, "op": "pulse", "at": [2, 0, 0], "ticks": 2, "was": "minecraft:air",
             "done": True},
            {"tick": 25, "op": "wait_until", "label": "later", "at": [1, 1, 1],
             "since": 25, "satisfied": 26, "state": LAMP_ON},
            {"tick": 27, "op": "pulse_end", "at": [2, 0, 0], "now": "minecraft:air"},
            {"tick": 26, "op": "watch", "label": "gap", "since": 25, "first": 27,
             "then": 29}]

        def judged(first, then):
            events[6].update(first=first, then=then)
            return pm.evaluate(case, driver_copy(case, interior_reference(case),
                                                 events=events))

        result = judged(27, 29)
        self.assertEqual(result.measures, {"at_once": 5, "later": 1, "gap": 2})
        self.assertTrue(result.held)
        result = judged(27, 30)
        self.assertEqual(result.measures["gap"], 3)
        self.assertFalse(result.held)
        self.assertEqual(result.failures[0].found, "3 ticks later")
        result = judged(27, None)
        self.assertIsNone(result.measures["gap"])
        self.assertEqual(result.failures[0].found, "the second never held")
        result = judged(28, 27)
        self.assertIsNone(result.measures["gap"])
        self.assertEqual(result.failures[0].found, "the second held 1 tick before the first")
        # The watch began at 26, a tick after the pulse: a condition its
        # first reading found holding held from some tick of the two.
        for first, then, which in ((26, 28, "first"), (27, 26, "second")):
            with self.subTest(first=first, then=then):
                result = judged(first, then)
                self.assertIsNone(result.measures["gap"])
                self.assertFalse(result.held)
                self.assertEqual(result.failures[0].found,
                                 f"the {which} already holding on the watch's first reading")

    def test_a_window_read_after_it_closed_shows_nothing(self):
        """An ``Expect`` whose step began after its window closed and found
        the cell holding on its first reading shows nothing about the
        window: it fails, and its count is no measure."""
        case = box_case((6, 2, 3), dust=False, family="stubs", steps=(
            Wake(), Use((0, 1, 1)), Wait(20),
            Expect((5, 1, 2), {"lit": "true"}, within=4, name="lit_late")))
        events = [{"tick": 0, "op": "wake", "immediate": [], "settle": [], "pending": 0},
                  {"tick": 20, "op": "use", "at": [0, 1, 1], "done": True,
                   "found": LEVER_OFF},
                  {"tick": 40, "op": "wait_until", "label": "lit_late", "at": [5, 1, 2],
                   "since": 20, "satisfied": 40, "state": LAMP_ON}]
        result = pm.evaluate(case, driver_copy(case, interior_reference(case),
                                               events=events))
        self.assertFalse(result.held)
        self.assertEqual(result.measures, {"lit_late": None})
        record = pm.failure_record(result.failures[0], 1, 1, "c000")
        self.assertEqual(sc.failed_text(dict(
            scenario_name="rest", verdict="fail", failures=[record])),
            "rest: lit_late at (5, 1, 2) asked {lit: true} within 4 ticks of the stimulus "
            "at tick 20, found minecraft:redstone_lamp[lit=true] on the step's first "
            "reading at tick 40")
        self.assertEqual(unexcused(scan_source(f"x = {record['expect']!r}\n"
                                               f"y = {record['observed']!r}\n")), [])
        # Read inside its window and holding at once: it holds, and when it
        # first held is unknown, so no measure.
        case = box_case((6, 2, 3), dust=False, family="stubs", steps=(
            Wake(), Use((0, 1, 1)), Wait(2),
            Expect((5, 1, 2), {"lit": "true"}, within=4, name="lit_late")))
        events[2].update(tick=22, satisfied=22)
        result = pm.evaluate(case, driver_copy(case, interior_reference(case),
                                               events=events))
        self.assertTrue(result.held)
        self.assertEqual(result.measures, {"lit_late": None})
        # At the window's edge: first read on its last tick, 4 after the
        # stimulus, it holds, still with no measure; first read one tick
        # later, it fails.
        for wait, held in ((4, True), (5, False)):
            with self.subTest(wait=wait):
                case = box_case((6, 2, 3), dust=False, family="stubs", steps=(
                    Wake(), Use((0, 1, 1)), Wait(wait),
                    Expect((5, 1, 2), {"lit": "true"}, within=4, name="lit_late")))
                events[2].update(tick=20 + wait, satisfied=20 + wait)
                result = pm.evaluate(case, driver_copy(case, interior_reference(case),
                                                       events=events))
                self.assertEqual(result.held, held)
                self.assertEqual(result.measures, {"lit_late": None})
                self.assertEqual([failure.tick for failure in result.failures],
                                 [] if held else [20 + wait])
        # A WaitUntil is no assertion: read late it holds the steps, and
        # measures nothing.
        case = box_case((6, 2, 3), dust=False, family="stubs", steps=(
            Wake(), Use((0, 1, 1)), Wait(20),
            WaitUntil((5, 1, 2), {"lit": "true"}, timeout=4, name="lit_late")))
        events[2].update(tick=40, satisfied=40)
        result = pm.evaluate(case, driver_copy(case, interior_reference(case),
                                               events=events))
        self.assertTrue(result.held)
        self.assertEqual(result.measures, {"lit_late": None})
        # Begun on the stimulus's own tick, a reading that holds at once is
        # a count of 0.
        case = box_case((6, 2, 3), dust=False, family="stubs", steps=(
            Wake(), Use((0, 1, 1)),
            Expect((5, 1, 2), {"lit": "true"}, within=4, name="lit_late")))
        events[2].update(tick=20, satisfied=20)
        result = pm.evaluate(case, driver_copy(case, interior_reference(case),
                                               events=events))
        self.assertTrue(result.held)
        self.assertEqual(result.measures, {"lit_late": 0})

    def test_a_delay_whose_watch_began_late_is_no_delay(self):
        """A ``Delay`` read from a watch that began a tick after the
        stimulus, its first condition already holding, shows no gap: the
        lever went on at 20, the lamp at 23, three ticks, and the watch's
        first reading at 21 would have called it two."""
        steps = (Wake(), Use((0, 1, 1)), Wait(1),
                 Delay(((0, 1, 1), {"powered": "true"}), ((5, 1, 2), {"lit": "true"}), 2,
                       timeout=40, name="d"))
        case = box_case((6, 2, 3), dust=False, family="stubs", steps=steps)
        events = [{"tick": 0, "op": "wake", "immediate": [], "settle": [], "pending": 0},
                  {"tick": 20, "op": "use", "at": [0, 1, 1], "done": True,
                   "found": LEVER_OFF},
                  {"tick": 21, "op": "watch", "label": "d", "since": 20, "first": 21,
                   "then": 23}]
        result = pm.evaluate(case, driver_copy(case, interior_reference(case),
                                               events=events))
        self.assertFalse(result.held)
        self.assertEqual(result.measures, {"d": None})
        record = pm.failure_record(result.failures[0], 1, 1, "c000")
        self.assertEqual(record["expect"], "d at (0, 1, 1) asked {powered: true}, then "
                                           "(5, 1, 2) {lit: true} 2 ticks later, after "
                                           "the stimulus at tick 20")
        self.assertEqual((record["observed"], record["tick"]),
                         ("the first already holding on the watch's first reading", 21))
        # The same watch begun on the stimulus's tick: the lever's first
        # reading is the stimulus's own, and the gap is the delay.
        case = box_case((6, 2, 3), dust=False, family="stubs",
                        steps=steps[:2] + steps[3:])
        events[2].update(tick=20, first=20, then=22)
        result = pm.evaluate(case, driver_copy(case, interior_reference(case),
                                               events=events))
        self.assertTrue(result.held)
        self.assertEqual(result.measures, {"d": 2})

    def test_what_the_driver_did_not_record_is_the_harnesss(self):
        """A key the driver writes for a step, left out, is no value: the
        wake's changes and pending ticks; a use's or press's ``at``,
        ``found`` and ``done``; a pulse's ``done``, and its ``was`` when a
        block entity kept it from standing; a record's ``state``; a
        window's ``since``, ``satisfied`` and ``state``; a watch's
        ``since``, ``first`` and ``then``. Each is the harness's fault,
        never a default: a record read as some state where none was
        recorded would judge the machine failed at every ``Expect`` read at
        once."""
        copy = lamp_line_copy(self.case)
        self.assertTrue(pm.evaluate(self.case, copy).held)
        for event, key in ((0, "pending"), (0, "immediate"), (0, "settle"), (1, "at"),
                           (1, "done"), (1, "found"), (2, "since"), (2, "satisfied"),
                           (2, "state")):
            with self.subTest(op=copy["events"][event]["op"], key=key):
                broken = json.loads(json.dumps(copy))
                del broken["events"][event][key]
                with self.assertRaises(ValueError) as caught:
                    pm.evaluate(self.case, broken)
                self.assertIn(f"recorded no {key!r}", str(caught.exception))
        case = box_case((3, 2, 3), dust=False, family="stubs", steps=(
            Wake(), Use((0, 0, 0)),
            Expect((0, 0, 0), {"powered": "true"}, name="on"),
            Pulse((2, 0, 0), 2),
            Delay(((0, 0, 0), {"powered": "true"}), ((1, 1, 1), {"lit": "true"}), 2,
                  timeout=40, name="d")))
        events = [{"tick": 0, "op": "wake", "immediate": [], "settle": [], "pending": 0},
                  {"tick": 20, "op": "use", "at": [0, 0, 0], "done": True,
                   "found": "minecraft:lever"},
                  {"tick": 20, "op": "record", "label": "on", "at": [0, 0, 0],
                   "state": "minecraft:lever[powered=true]"},
                  {"tick": 20, "op": "pulse", "at": [2, 0, 0], "ticks": 2,
                   "was": "minecraft:air", "done": True},
                  {"tick": 20, "op": "watch", "label": "d", "since": 20, "first": 20,
                   "then": 22},
                  {"tick": 22, "op": "pulse_end", "at": [2, 0, 0], "now": "minecraft:air"}]

        def evaluated(events):
            return pm.evaluate(case, driver_copy(case, interior_reference(case),
                                                 events=events))

        self.assertTrue(evaluated(events).held)
        # A pulse that met a block entity at its cell did not stand, and
        # then records what stood there, which the failure says.
        chest ="minecraft:chest[facing=north,type=single,waterlogged=false]"
        stopped = [dict(event) for event in events]
        stopped[3].update(done=False, was=chest)
        self.assertEqual([(failure.kind, failure.found)
                          for failure in evaluated(stopped).failures], [("stimulus", chest)])
        for written, event, key in ((events, 2, "state"), (events, 3, "done"),
                                    (stopped, 3, "was"), (events, 4, "since"),
                                    (events, 4, "first"), (events, 4, "then")):
            with self.subTest(op=written[event]["op"], key=key):
                broken = [dict(item) for item in written]
                del broken[event][key]
                with self.assertRaises(ValueError) as caught:
                    evaluated(broken)
                self.assertIn(f"recorded no {key!r}", str(caught.exception))

    def test_a_trace_that_does_not_follow_the_scenario_is_the_harnesss(self):
        copy = lamp_line_copy(self.case)
        del copy["events"][3]
        with self.assertRaises(ValueError):
            pm.evaluate(self.case, copy)
        copy = lamp_line_copy(self.case)
        copy["events"][2]["since"] = 3
        with self.assertRaises(ValueError):
            pm.evaluate(self.case, copy)
        copy = lamp_line_copy(self.case)
        copy["events"][2]["state"] = LAMP_OFF
        with self.assertRaises(ValueError):
            pm.evaluate(self.case, copy)

    def test_an_unchanged_snapshot_is_compared_whole(self):
        case = box_case((3, 2, 3), dust=False, family="stubs", steps=(
            Snapshot("rest"), Wake(), Use((0, 0, 0)), Unchanged("rest")))
        texts = box(case)
        events = [{"tick": 0, "op": "wake", "immediate": [], "settle": [], "pending": 0},
                  {"tick": 20, "op": "use", "at": [0, 0, 0], "done": True,
                   "found": "minecraft:stone"}]
        same = driver_copy(case, interior_reference(case), events=events, snapshots={
            "rest": snapshot(texts, 0), "_unchanged_3": snapshot(texts, 20)})
        self.assertTrue(pm.evaluate(case, same).held)
        moved = box(case, {(1, 1, 1): "minecraft:stone"})
        other = driver_copy(case, interior_reference(case), events=events, snapshots={
            "rest": snapshot(texts, 0), "_unchanged_3": snapshot(moved, 20)})
        result = pm.evaluate(case, other)
        self.assertFalse(result.held)
        record = pm.failure_record(result.failures[0], 1, 1, "c000")
        self.assertEqual(record["expect"], "expect #3 asked every cell as snapshot rest "
                                           "held it")
        self.assertEqual(record["observed"], "minecraft:stone at (1, 1, 1), where it "
                                             "held minecraft:air")

    def test_play_is_what_changes_after_the_wake(self):
        copy = lamp_line_copy(self.case)
        # A correction inside the wake is rest, not play; a repeater's delay
        # changed after it is the build, never play.
        copy["events"][0]["settle"] = [{"at": [5, 1, 2], "was": LAMP_OFF, "now": LAMP_ON,
                                        "tick": 3}]
        copy["events"][0]["settle"].append(
            {"at": [5, 1, 2], "was": LAMP_ON, "now": LAMP_OFF, "tick": 4})
        slower = "minecraft:repeater[delay=2,facing=west,locked=false,powered=false]"
        copy["snapshots"]["end"] = snapshot(box(self.case, {(4, 1, 2): slower}), 28)
        result = pm.evaluate(self.case, copy)
        self.assertEqual(result.played, frozenset({("minecraft:lever", "powered"),
                                                   ("minecraft:redstone_lamp", "lit")}))
        self.assertEqual(result.build_changes, frozenset({("minecraft:repeater", "delay")}))
        self.assertEqual(result.wake_changes, 1)
        self.assertFalse(result.held)

    def test_a_wake_that_records_without_judging_teaches_no_play(self):
        # bench.observer_fires: its wake turns the line next to the observer
        # into a cross, and the observer fires two ticks later. That is the
        # wake's doing, never play, and nothing such a case shows after its
        # wake is the build's either. Read here as firing with its facing
        # turned too, a property the build owns, the same events under a
        # judged wake show the observer's powered as play and its facing as
        # a build change; under the bench's own wake, neither.
        case = bench("bench.observer_fires")
        turned = OBSERVER_ON.replace("facing=north", "facing=south")
        events = [{"tick": 0, "op": "wake", "pending": 1, "settle": [],
                   "immediate": [{"at": [1, 1, 0], "was": DUST_LINE, "now": CROSS}]},
                  {"tick": 0, "op": "wait_until", "label": "fired", "at": [1, 1, 1],
                   "since": 0, "satisfied": 2, "state": turned}]
        result = pm.evaluate(case, driver_copy(case, interior_reference(case),
                                               events=events))
        self.assertTrue(result.held)
        self.assertEqual((result.played, result.build_changes), (frozenset(), frozenset()))
        judged = pm.compile_layout_cases(
            "bench.observer_judged", "bench", case.layout,
            (Scenario("fires", (Wake(settle=0, changes=1),
                                Expect((1, 1, 1), {"powered": "true"}, within=4,
                                       name="fired"))),), frames=(("south", False),))[0]
        result = pm.evaluate(judged, driver_copy(judged, interior_reference(judged),
                                                 events=events))
        self.assertEqual((result.played, result.build_changes),
                         (frozenset({("minecraft:observer", "powered")}),
                          frozenset({("minecraft:observer", "facing")})))

    def test_a_failing_case_plays_nothing(self):
        copy = lamp_line_copy(self.case, lit=None)
        judgment = pm.judge(self.case, [(1, 1, {"copies": [copy]})])
        self.assertEqual(judgment.verdict, "fail")
        self.assertIsNone(judgment.played)
        self.assertIsNone(pm.case_record(judgment)["played"])

    def test_deterministic_required(self):
        # A dropper facing a chest, so its stacks alone decide.
        def dropper(*counts):
            layout = Schematic.new(1, 2, 1, DV)
            layout.set_block(0, 0, 0, "minecraft:dropper[facing=up,triggered=false]")
            layout.set_block(0, 1, 0, CHEST)
            items = TagList([TagCompound({"Slot": TagInt(i), "id": TagString(
                "minecraft:stone"), "count": TagInt(c)}) for i, c in enumerate(counts)], 10)
            layout.set_block_entity(0, 0, 0, TagCompound({
                "id": TagString("minecraft:dropper"), "Items": items}))
            return layout
        quiet_scenario = Scenario("s", (Wake(),))
        self.assertFalse(pm.deterministic_required(
            SimpleNamespace(layout=dropper(1, 2), scenario=quiet_scenario)))
        self.assertTrue(pm.deterministic_required(
            SimpleNamespace(layout=dropper(5), scenario=quiet_scenario)))
        self.assertTrue(pm.deterministic_required(
            SimpleNamespace(layout=dropper(5, 0), scenario=quiet_scenario)))
        self.assertFalse(pm.deterministic_required(SimpleNamespace(
            layout=dropper(), scenario=Scenario("d", (Wake(), Drop((0, 0, 0),
                                                                   "minecraft:stone"))))))
        self.assertTrue(pm.deterministic_required(self.case))

    def test_a_growth_is_a_random_tick_and_its_windows_count_from_it(self):
        """A ``Grow`` is written as the driver's ``random_tick`` -- its box,
        its ticks and its until as ``{at, block}``, none where it has none
        -- and judged as a stimulus: its event is the copy's last stimulus,
        a window after it counts from its tick, and a window counted from
        another is the harness's fault. A case holding one is judged on its
        assertions alone."""
        cane = "minecraft:sugar_cane"
        grow = Grow((1, 1, 1), (1, 1, 0), 40, until=((1, 1, 0), cane))
        case = item_case((Wake(), grow, Expect((1, 1, 0), block=cane, within=36,
                                               name="grown")))
        self.assertEqual(pm.protocol_steps(case.scenario)[1], {
            "op": "random_tick", "from": [1, 1, 0], "to": [1, 1, 1], "ticks": 40,
            "until": {"at": [1, 1, 0], "block": cane}})
        plain = item_case((Wake(), Grow((0, 1, 0), (2, 1, 2), 7)))
        self.assertEqual(pm.protocol_steps(plain.scenario)[1], {
            "op": "random_tick", "from": [0, 1, 0], "to": [2, 1, 2], "ticks": 7})
        self.assertFalse(pm.deterministic_required(case))
        self.assertFalse(pm.deterministic_required(plain))
        self.assertEqual(pm.runnable_faults(case, DV), [])

        def events(since=20):
            return [dict(WOKEN),
                    {"tick": 20, "op": "random_tick", "from": [1, 1, 0], "to": [1, 1, 1],
                     "ticks": 40, "until": {"at": [1, 1, 0], "block": cane}},
                    {"tick": 20, "op": "wait_until", "label": "grown", "at": [1, 1, 0],
                     "since": since, "satisfied": 51, "state": f"{cane}[age=0]"}]

        found = pm.evaluate(case, items_copy(case, events()))
        self.assertEqual((found.held, found.measures), (True, {"grown": 31}))
        with self.assertRaises(ValueError) as caught:
            pm.evaluate(case, items_copy(case, events(since=0)))
        self.assertIn("the last stimulus was at tick 20", str(caught.exception))
        missing = events()[:1] + events()[2:]
        with self.assertRaises(ValueError):
            pm.evaluate(case, items_copy(case, missing))

    def test_the_bench_grows_a_cane_and_a_stem_and_its_twin_misses(self):
        """``bench.random_tick``, facing south, expected to pass, and its
        twin, expected to fail, the cane's half of its layout and its
        scenario alone, a layout of its own (two rules pin no one layout at
        one frame): the cane's first growth covers its column and only
        that, the twin's covers a column where nothing ticks at random, and
        the second growth covers the stem and the witness cane, until the
        stem has attached. Every cell that ticks at random (``block_facts``'
        ``random_ticks``) is one of the three plants or the stem's farmland;
        the waters are boxed in."""
        grown, missed = bench("bench.random_tick"), bench("bench.random_tick_twin")
        self.assertEqual((grown.expect, missed.expect), ("pass", "fail"))
        for rule in ("bench.random_tick", "bench.random_tick_twin"):
            self.assertEqual([(c.facing, c.mirrored) for c in SELF_TESTS if c.rule == rule],
                             [("south", False)])
        self.assertNotEqual(grown.pin, missed.pin)
        cells = sc.layout_cells(grown.layout)
        alone = sc.layout_cells(missed.layout)
        self.assertEqual({c: alone[c] for c in alone if alone[c] != cells.get(c)}, {})
        self.assertEqual(sorted(c for c in cells if cells[c] != alone.get(c)),
                         [(0, 2, 3), (1, 1, 3), (1, 2, 2), (1, 2, 3), (1, 2, 4), (2, 1, 3),
                          (3, 1, 3), (3, 2, 3), (4, 1, 2), (4, 1, 3), (4, 1, 4), (5, 1, 3)])
        ticking = sorted(cell for cell, state in cells.items()
                         if block_facts.mechanics(state.name, state.properties).random_ticks)
        self.assertEqual(ticking, [(1, 1, 3), (1, 2, 1), (1, 2, 3), (3, 2, 3)])

        def inside(step):
            return [cell for cell in ticking
                    if all(lo <= c <= hi for lo, c, hi in zip(step.low, cell, step.high))]

        first, second = (s for s in grown.scenario.steps if isinstance(s, Grow))
        self.assertEqual((inside(first), first.ticks, first.until), ([(1, 2, 1)], 40, None))
        self.assertEqual((inside(second), second.ticks),
                         ([(1, 2, 3), (3, 2, 3)], 600))
        self.assertEqual(second.until, ((1, 2, 3), "minecraft:attached_pumpkin_stem"))
        twin_first, = (s for s in missed.scenario.steps if isinstance(s, Grow))
        self.assertEqual(inside(twin_first), [])
        self.assertEqual(missed.scenario.steps[:3] + missed.scenario.steps[4:],
                         grown.scenario.steps[:3] + grown.scenario.steps[4:9])
        # The cane's top held to the tick: air at 30 after the step, a cane
        # by 31, so a driver ticking the box twice a tick, or late, fails.
        _wait, air, cane = grown.scenario.steps[4:7]
        self.assertEqual((_wait.ticks, air.block, cane.block, cane.within, cane.name),
                         (30, "minecraft:air", "minecraft:sugar_cane", 31, "grown"))
        self.assertEqual(air.at, cane.at)
        for water in ((2, 1, 1), (4, 1, 3)):
            x, y, z = water
            around = [(x + 1, y, z), (x - 1, y, z), (x, y, z + 1), (x, y, z - 1), (x, y - 1, z)]
            self.assertEqual(cells[water].name, "minecraft:water")
            self.assertTrue(all(cells[c].name not in ("minecraft:air", "minecraft:water")
                                for c in around), water)
        self.assertEqual(pm.protocol_steps(grown.scenario)[3]["op"], "random_tick")
        self.assertFalse(pm.deterministic_required(grown))

    def test_a_put_the_game_would_not_take_is_the_cases_failure(self):
        """A put not done is a stimulus failure naming what it found and
        why, and the last stimulus all the same, as a use that met no lever
        is: whatever the slot held before -- nothing to read (null), an
        empty slot (its item null), or another item. A put done holds.
        What the driver records of a put, left out, is the harness's: its
        ``found``, ``done``, ``before``, and ``why`` where it is not
        done."""
        case = item_case((Wake(), Put((1, 1, 1), STONE),
                          Holds((1, 1, 1), STONE, 1, within=2, name="kept")))

        def events(done=True, before=None, why=None, satisfied=21):
            put = {"tick": 20, "op": "put", "at": [1, 1, 1], "slot": 0, "item": STONE,
                   "count": 1, "done": done, "found": HOPPER, "before": before}
            if why is not None:
                put["why"] = why
            return [dict(WOKEN), put,
                    {"tick": 20, "op": "wait_until", "label": "kept", "at": [1, 1, 1],
                     "since": 20, "satisfied": satisfied, "state": HOPPER,
                     "items": {STONE: 1} if satisfied is not None else {}}]

        done = pm.evaluate(case, items_copy(case, events(before={"item": None, "count": 0})))
        self.assertEqual((done.held, done.measures), (True, {"kept": 1}))
        for before, why in ((None, "no container"),
                            ({"item": None, "count": 0}, "the container takes no "
                             "minecraft:stone in that slot"),
                            ({"item": DIRT, "count": 1}, "the slot holds minecraft:dirt")):
            with self.subTest(why=why):
                found = pm.evaluate(case, items_copy(case, events(
                    done=False, before=before, why=why, satisfied=None)))
                self.assertFalse(found.held)
                self.assertEqual([f.kind for f in found.failures], ["stimulus", "assertion"])
                record = pm.failure_record(found.failures[0], 1, 1, "c000")
                self.assertEqual(record["expect"], f"the put at (1, 1, 1) found {HOPPER}: {why}")
                self.assertEqual((record["observed"], record["tick"]), (None, None))
                self.assertEqual(found.measures, {"kept": None})
        for key, written in (("found", {}), ("done", {}), ("before", {}),
                             ("why", {"done": False, "why": "no container"})):
            with self.subTest(left_out=key):
                broken = events(**written)
                del broken[1][key]
                with self.assertRaises(ValueError) as caught:
                    pm.evaluate(case, items_copy(case, broken))
                self.assertIn(f"recorded no {key!r}", str(caught.exception))
        with self.assertRaises(ValueError):
            pm.evaluate(case, items_copy(case, events(before={"item": 1, "count": 0})))

    def test_a_count_at_once_holds_where_its_container_holds_it(self):
        """A ``Holds`` read at once holds where the container's items,
        totaled by id, give exactly its count of its item, or of every item
        together where it names none -- fewer or more, it fails saying what
        it found -- and where no container stood, which the driver says by
        writing no ``items``, it fails saying so. Named, it is a count of
        ticks from the last stimulus."""
        case = item_case((Wake(), Holds((1, 1, 1), STONE, 2, name="two"),
                          Holds((1, 1, 1), None, 7)))

        def judged(items, every=None):
            events = [dict(WOKEN)]
            for label, held in (("two", items), ("_holds_2", items if every is None
                                                 else every)):
                record = {"tick": 0, "op": "record", "label": label, "at": [1, 1, 1],
                          "state": HOPPER}
                if held is not None:
                    record["items"] = held
                events.append(record)
            return pm.evaluate(case, items_copy(case, events))

        found = judged({STONE: 2, DIRT: 5})
        self.assertEqual((found.held, found.measures, found.failures), (True, {"two": 0}, ()))
        found = judged({STONE: 1, DIRT: 5})
        self.assertEqual([pm.failure_record(f, 1, 1, "c")["expect"] for f in found.failures],
                         ["two at (1, 1, 1) asked holds 2 minecraft:stone",
                          "holds #2 at (1, 1, 1) asked holds 7 of any item"])
        self.assertEqual([f.found for f in found.failures],
                         ["holds 1 minecraft:stone", "holds 6 of any item"])
        found = judged({STONE: 3, DIRT: 5})
        self.assertFalse(found.held)
        self.assertEqual([f.found for f in found.failures],
                         ["holds 3 minecraft:stone", "holds 8 of any item"])
        found = judged(None)
        self.assertEqual([f.found for f in found.failures], [f"no container ({HOPPER})"] * 2)
        self.assertEqual(judged({}, every={STONE: 2, DIRT: 5}).failures[0].found,
                         "holds 0 minecraft:stone")
        with self.assertRaises(ValueError):
            judged({STONE: "2"})

    def test_a_count_in_a_window_is_judged_as_an_expect(self):
        """A ``Holds`` with a window holds where the driver met its count by
        then, its measure the ticks from the stimulus; never met, it fails
        with what stood at the window's end, or, where no container stood
        -- the driver writing no ``items`` -- saying so; read first after
        its window closed, it fails and measures nothing; and a reading that
        says it was met by items that do not hold it, or where no container
        stood, or that counted from another tick than the last stimulus's,
        is the harness's."""
        case = item_case((Wake(), Put((1, 1, 1), STONE), Wait(1),
                          Holds((1, 1, 1), STONE, 1, within=4, name="in")))

        def judged(tick, satisfied, items, since=20):
            reading = {"tick": tick, "op": "wait_until", "label": "in", "at": [1, 1, 1],
                       "since": since, "satisfied": satisfied, "state": HOPPER}
            if items is not None:
                reading["items"] = items
            return pm.evaluate(case, items_copy(case, [
                dict(WOKEN),
                {"tick": 20, "op": "put", "at": [1, 1, 1], "slot": 0, "item": STONE,
                 "count": 1, "done": True, "found": HOPPER,
                 "before": {"item": None, "count": 0}},
                reading]))

        found = judged(21, 23, {STONE: 1})
        self.assertEqual((found.held, found.measures), (True, {"in": 3}))
        found = judged(21, None, {})
        self.assertFalse(found.held)
        self.assertEqual(pm.failure_record(found.failures[0], 1, 1, "c")["expect"],
                         "in at (1, 1, 1) asked holds 1 minecraft:stone")
        self.assertEqual((found.failures[0].found, found.failures[0].tick, found.measures),
                         ("holds 0 minecraft:stone", 24, {"in": None}))
        late = judged(25, 25, {STONE: 1})
        self.assertFalse(late.held)
        self.assertEqual(late.measures, {"in": None})
        self.assertEqual(late.failures[0].found,
                         "holds 1 minecraft:stone on the step's first reading")
        self.assertIn("within 4 ticks of the stimulus at tick 20", late.failures[0].asked)
        found = judged(21, None, None)
        self.assertEqual((found.held, found.measures), (False, {"in": None}))
        self.assertEqual((found.failures[0].found, found.failures[0].tick),
                         (f"no container ({HOPPER})", 24))
        for tick, satisfied, items, since, words in (
                (21, 22, {STONE: 2}, 20, "does not hold"),
                (21, 22, None, 20, "does not hold"),
                (21, 23, {STONE: 1}, 19, "counted from tick 19")):
            with self.subTest(items=items, since=since):
                with self.assertRaises(ValueError) as caught:
                    judged(tick, satisfied, items, since)
                self.assertIn(words, str(caught.exception))

    def test_a_count_in_a_window_is_judged_at_its_bounds(self):
        """A count met on the tick its window closes holds, its measure the
        whole window; met a tick later it fails, past its window. A reading
        begun on the stimulus's own tick that finds the count met there saw
        it arise, so it measures 0; one begun a tick later that finds it met
        at once shows only that it was met by then, and measures nothing
        though it holds."""
        case = item_case((Wake(), Put((1, 1, 1), STONE),
                          Holds((1, 1, 1), STONE, 1, within=4, name="in")))

        def judged(tick, satisfied):
            return pm.evaluate(case, items_copy(case, [
                dict(WOKEN),
                {"tick": 20, "op": "put", "at": [1, 1, 1], "slot": 0, "item": STONE,
                 "count": 1, "done": True, "found": HOPPER,
                 "before": {"item": None, "count": 0}},
                {"tick": tick, "op": "wait_until", "label": "in", "at": [1, 1, 1],
                 "since": 20, "satisfied": satisfied, "state": HOPPER,
                 "items": {STONE: 1}}]))

        found = judged(20, 24)
        self.assertEqual((found.held, found.measures, found.failures),
                         (True, {"in": 4}, ()))
        found = judged(20, 25)
        self.assertFalse(found.held)
        self.assertIn("within 4 ticks of the stimulus at tick 20", found.failures[0].asked)
        self.assertEqual(found.failures[0].tick, 25)
        found = judged(20, 20)
        self.assertEqual((found.held, found.measures), (True, {"in": 0}))
        found = judged(21, 21)
        self.assertEqual((found.held, found.measures), (True, {"in": None}))

    def test_what_an_item_step_found_its_cell_standing_in_is_play(self):
        """A put, a count read at once and a count read in a window each
        record the state its cell stood in, and a property changed there
        after the wake is play, as at a lever a use met: a hopper found
        locked where the copy placed it unlocked plays ``enabled``, and
        found as it was placed plays nothing. The locked hopper is the
        copy's, written here."""
        locked = HOPPER.replace("enabled=true", "enabled=false")
        put = {"tick": 20, "op": "put", "at": [1, 1, 1], "slot": 0, "item": STONE,
               "count": 1, "done": True, "before": {"item": None, "count": 0}}
        steps = {
            "put": ((Wake(), Put((1, 1, 1), STONE)),
                    lambda state: [dict(put, found=state)]),
            "count at once": ((Wake(), Holds((1, 1, 1), None, 0)),
                              lambda state: [{"tick": 20, "op": "record",
                                              "label": "_holds_1", "at": [1, 1, 1],
                                              "state": state, "items": {}}]),
            "count in a window": (
                (Wake(), Put((1, 1, 1), STONE),
                 Holds((1, 1, 1), STONE, 1, within=4, name="in")),
                lambda state: [dict(put, found=HOPPER),
                               {"tick": 20, "op": "wait_until", "label": "in",
                                "at": [1, 1, 1], "since": 20, "satisfied": 22,
                                "state": state, "items": {STONE: 1}}]),
        }
        for name, (scenario, events) in steps.items():
            case = item_case(scenario)
            for state, played in ((locked, {("minecraft:hopper", "enabled")}),
                                  (HOPPER, set())):
                with self.subTest(name, state=state):
                    found = pm.evaluate(case, items_copy(case, [dict(WOKEN),
                                                                *events(state)]))
                    self.assertTrue(found.held, found.failures)
                    self.assertEqual(found.played, frozenset(played))

    def test_what_lies_loose_is_counted_as_a_container_is(self):
        """A ``Lying`` reads the items lying loose in its box as a
        ``Holds`` reads a container, at once from a ``loose`` and in a
        window from a ``wait_until`` over the box; a failure names its low
        corner and its far one, as the scenario wrote them; and a window
        that counted from another tick than the last stimulus's is the
        harness's."""
        case = item_case((Wake(), Lying((0, 1, 0), (2, 1, 2), STONE, 0),
                          Use((1, 1, 1)),
                          Lying((2, 1, 2), (0, 1, 0), None, 1, within=40, name="spilled")))

        def judged(now, later, satisfied, since=20):
            return pm.evaluate(case, items_copy(case, [
                dict(WOKEN),
                {"tick": 0, "op": "loose", "label": "_lying_1", "from": [0, 1, 0],
                 "to": [2, 1, 2], "loose": now},
                {"tick": 20, "op": "use", "at": [1, 1, 1], "done": True, "found": HOPPER},
                {"tick": 20, "op": "wait_until", "label": "spilled", "from": [0, 1, 0],
                 "to": [2, 1, 2], "since": since, "satisfied": satisfied, "loose": later}]))

        found = judged({}, {DIRT: 1}, 24)
        self.assertEqual((found.held, found.measures), (True, {"spilled": 4}))
        found = judged({STONE: 1}, {}, None)
        self.assertEqual([pm.failure_record(f, 1, 1, "c")["expect"] for f in found.failures],
                         ["lying #1 at (0, 1, 0) asked 0 minecraft:stone lying loose in the "
                          "box to (2, 1, 2)",
                          "spilled at (0, 1, 0) asked 1 of any item lying loose in the box "
                          "to (2, 1, 2)"])
        self.assertEqual([f.found for f in found.failures],
                         ["1 minecraft:stone lying loose", "0 of any item lying loose"])
        for since in (0, 21):
            with self.subTest(since=since):
                with self.assertRaises(ValueError) as caught:
                    judged({}, {DIRT: 1}, 24, since)
                self.assertIn(f"counted from tick {since}, and the last stimulus was at "
                              f"tick 20", str(caught.exception))
        with self.assertRaises(ValueError) as caught:
            pm.evaluate(case, items_copy(case, [dict(WOKEN), {
                "tick": 0, "op": "loose", "label": "_lying_1", "from": [0, 1, 0],
                "to": [2, 1, 2]}]))
        self.assertIn("recorded no 'loose'", str(caught.exception))

    def test_the_wake_counts_a_block_entity_the_game_counts(self):
        """The wake counts a cell whose block entity's saved data changed
        where the driver says the game counts it -- neither a container
        nor ticked by its block -- and names the first such change where
        no state changed; a container's change, recorded uncounted, moves
        nothing; and a trace from before the driver recorded block
        entities, with no ``contents``, judges as it always did."""
        case = item_case((Wake(),), cells={(1, 1, 1): COMPARATOR},
                         block_entities={(1, 1, 1): Contents.comparator()})
        wake = dict(WOKEN, contents=[{"at": [1, 1, 1], "was": "{ OutputSignal : 0 }",
                                      "now": "{OutputSignal:3}", "counted": True}])
        found = pm.evaluate(case, items_copy(case, [wake]))
        self.assertEqual((found.held, found.wake_changes), (False, 1))
        self.assertEqual(pm.failure_record(found.failures[0], 1, 1, "c")["expect"],
                         "the wake changed 1 cells, first the block entity at (1, 1, 1) "
                         "from {OutputSignal:0} to {OutputSignal:3}")
        uncounted = dict(wake, contents=[dict(wake["contents"][0], counted=False)])
        found = pm.evaluate(case, items_copy(case, [uncounted]))
        self.assertEqual((found.held, found.failures, found.wake_changes), (True, (), 0))
        self.assertTrue(pm.evaluate(case, items_copy(case, [dict(WOKEN)])).held)
        trace = pm.normalize(items_copy(case, [wake]))
        self.assertEqual(trace["events"][0][2]["contents"][0]["was"], "{OutputSignal:0}")
        # A state change is named first, and counted once with its block
        # entity's.
        both = dict(wake, immediate=[{"at": [1, 1, 1], "was": COMPARATOR,
                                      "now": COMPARATOR.replace("powered=false",
                                                                "powered=true")}])
        found = pm.evaluate(case, items_copy(case, [both]))
        self.assertEqual(found.wake_changes, 1)
        self.assertIn("first (1, 1, 1) from", found.failures[0].asked)
        for contents, words in (({"at": [1, 1, 1]}, "recorded no 'was'"),
                                ("none", "a list"),
                                ([dict(wake["contents"][0], counted=1)], "true or false")):
            with self.subTest(contents=contents):
                with self.assertRaises(ValueError) as caught:
                    pm.evaluate(case, items_copy(case, [dict(WOKEN, contents=contents
                                                             if isinstance(contents, (list, str))
                                                             else [contents])]))
                self.assertIn(words, str(caught.exception))

    def test_the_cooldown_pair_judges_as_the_game_is_expected_to_tick_it(self):
        """``bench.hopper_cooldown``'s hopper is placed at the game's fresh
        -1, and its first tick sets 0: a copy whose block entity so moved
        through the wake fails at the ``Unchanged`` after it, naming the
        hopper, while the wake, which counts no container, holds; the
        hopper written at 0 stays 0 and holds."""
        fresh, rest = bench("bench.hopper_cooldown"), bench("bench.hopper_cooldown_rest")
        self.assertEqual((fresh.expect, rest.expect), ("fail", "pass"))
        self.assertEqual(stored(fresh), {"0,1,0": "{Items:[],TransferCooldown:-1,components:{}}"})
        self.assertEqual(stored(rest), {"0,1,0": "{Items:[],TransferCooldown:0,components:{}}"})

        def copy(case, after):
            held = stored(case)
            ticked = {"0,1,0": held["0,1,0"].replace("TransferCooldown:-1",
                                                     "TransferCooldown:0")} if after else held
            wake = dict(WOKEN, contents=[] if ticked == held else [
                {"at": [0, 1, 0], "was": held["0,1,0"], "now": ticked["0,1,0"],
                 "counted": False}])
            return driver_copy(case, interior_reference(case), events=[wake], snapshots={
                "rest": snapshot(box(case), 0, held),
                "_unchanged_2": snapshot(box(case), 20, ticked)})

        found = pm.evaluate(fresh, copy(fresh, True))
        self.assertEqual((found.held, found.wake_changes), (False, 0))
        record = pm.failure_record(found.failures[0], 1, 1, "c000")
        self.assertEqual(record["expect"], "expect #2 asked every cell as snapshot rest held it")
        self.assertEqual(record["observed"],
                         "a block entity {Items:[],TransferCooldown:0,components:{}} at "
                         "(0, 1, 0), where it held a block entity "
                         "{Items:[],TransferCooldown:-1,components:{}}")
        self.assertTrue(pm.evaluate(rest, copy(rest, True)).held)

    def test_a_case_that_is_not_positional_covers_every_site(self):
        case = bench("bench.observer_rest")
        self.assertFalse(case.positional)
        copies = [driver_copy(case, interior_reference(case, i), events=[
            {"tick": 0, "op": "wake", "immediate": [], "settle": [], "pending": 0}])
            for i in (11, 48)]
        judgment = pm.judge(case, [(1, 1, {"copies": copies[:1]}),
                                   (1, 2, {"copies": copies[1:]})])
        self.assertEqual(judgment.verdict, "pass")
        record = pm.case_record(judgment)
        self.assertEqual((record["classes"], record["seams"], record["positional"]),
                         ([11, 48], [], False))
        data = {"format": 1, "family": "bench", **HEADER, "cases": [record],
                "traces": dict(judgment.traces)}
        verdict = sc.fixture_verdicts(data)[case.pin][0]
        self.assertEqual(verdict.classes, proven.ALL_CLASSES)
        for reference in ((0, 0, 0), seamed_reference(case), (123, 45, -678)):
            self.assertTrue(sc.covers(verdict, reference, case.size))

    def test_the_canned_copies_judge_a_pass(self):
        """The canned run judged as a vendoring run judges it: a pass, one
        trace (the golden one), the lamp lit 2 ticks and dark 6 after each
        use, the lever and the lamp played and nothing of the build
        changed, at classes 0 and 255 over one launch of two repeats."""
        judgment = pm.judge(self.case, [(1, result["run"], result)
                                        for result in canned_results()])
        self.assertEqual((judgment.verdict, judgment.deterministic, judgment.trace,
                          list(judgment.traces)), ("pass", True, GOLDEN, [GOLDEN]))
        self.assertEqual(judgment.measures, {"dark": 6, "lit": 2})
        self.assertEqual(judgment.played, {"minecraft:lever": ["powered"],
                                           "minecraft:redstone_lamp": ["lit"]})
        self.assertEqual(judgment.build_changes, {})
        self.assertEqual((judgment.classes, judgment.seams), (frozenset({0, 255}), frozenset()))
        self.assertEqual((judgment.launches, judgment.repeats, judgment.copies, judgment.held,
                          judgment.wake_changes), (1, 2, 4, 4, 0))
        self.assertEqual(pm.count_faults(judgment, 4, 1, 2), [])
        record = pm.case_record(judgment)
        self.assertEqual((record["verdict"], record["classes"], record["seams"], record["runs"],
                          record["groups"], record["failures"]),
                         ("pass", [0, 255], [], {"launches": 1, "repeats": 2, "copies": 4},
                          None, None))
        self.assertIsNone(sc.failed_text(record))

    def test_an_edited_canned_copy_judges_as_the_hand_built_copy_it_mirrors(self):
        """One edit made to a canned copy and to the hand-built copy above
        gives one outcome, trace and all, since the two copies leave one
        trace: the lamp never lit; no lever where the use was, a failure
        and no fault; the lamp dark a tick late, which still holds; the
        wake moving a cell, or leaving ticks pending. A record left out or
        an event missing is the harness's fault in both."""
        canned = canned_results()[0]["copies"][0]
        built = lamp_line_copy(self.case)
        moved = {"at": [3, 1, 1], "was": pm._DUST_WS, "now": pm._DUST_CROSS, "tick": 2}
        for name, edit, first, measures in (
                ("the lamp never lit",
                 lambda c: c["events"][2].update(satisfied=None, state=LAMP_OFF),
                 "lit at (5, 1, 2) asked {lit: true}", {"dark": 6, "lit": None}),
                ("no lever where the use was",
                 lambda c: c["events"][1].update(found="minecraft:air", done=False),
                 "the use at (0, 1, 1) found minecraft:air", {"dark": 6, "lit": 2}),
                ("the lamp dark a tick late",
                 lambda c: (c["events"][4].update(satisfied=29),
                            c["snapshots"]["end"].update(tick=29)),
                 None, {"dark": 7, "lit": 2}),
                ("the wake moved a cell",
                 lambda c: c["events"][0]["settle"].append(dict(moved)),
                 f"the wake changed 1 cells, first (3, 1, 1) from {pm._DUST_WS} to "
                 f"{pm._DUST_CROSS}", {"dark": 6, "lit": 2}),
                ("the wake left ticks pending",
                 lambda c: c["events"][0].update(pending=3),
                 "the wake changed 0 cells and left 3 scheduled ticks pending",
                 {"dark": 6, "lit": 2})):
            with self.subTest(name):
                edited, hand = json.loads(json.dumps(canned)), json.loads(json.dumps(built))
                edit(edited)
                edit(hand)
                found = pm.evaluate(self.case, edited)
                self.assertEqual(found, pm.evaluate(self.case, hand))
                self.assertEqual([pm.failure_record(f, 1, 1, "c000")["expect"]
                                  for f in found.failures], [first] if first else [])
                self.assertEqual((found.held, found.measures), (first is None, measures))
        for name, edit, words in (
                ("an event missing", lambda c: c["events"].pop(3), "is use"),
                ("a window's since left out", lambda c: c["events"][2].pop("since"),
                 "recorded no 'since'"),
                ("a use's found left out", lambda c: c["events"][1].pop("found"),
                 "recorded no 'found'")):
            for source, copy in (("canned", json.loads(json.dumps(canned))),
                                 ("hand-built", json.loads(json.dumps(built)))):
                with self.subTest(name, copy=source):
                    edit(copy)
                    with self.assertRaises(ValueError) as caught:
                        pm.evaluate(self.case, copy)
                    self.assertIn(words, str(caught.exception))

    def test_the_canned_run_edited_judges_as_the_game_judged_the_bench(self):
        """Edits across the whole canned run: the lamp dark a tick late at
        class 255 alone splits the traces by class, and a case that must
        be identical varies; the lamp never lit fails every copy, its line
        the one the game gave ``bench.lamp_line_twin``, as ``proven.py``
        keeps it, and what a failing case played reaches no table."""
        late = canned_results()
        for result in late:
            for copy in result["copies"]:
                if copy["label"] == "c255":
                    copy["events"][4]["satisfied"] = 29
                    copy["snapshots"]["end"]["tick"] = 29
        judgment = pm.judge(self.case, [(1, r["run"], r) for r in late])
        self.assertEqual((judgment.verdict, judgment.deterministic, judgment.trace),
                         ("varies", False, None))
        self.assertEqual(sorted((sorted(g.classes), sorted(g.seams), g.copies, g.held)
                                for g in judgment.groups),
                         [([0], [], 2, True), ([255], [], 2, True)])
        self.assertEqual((judgment.measures, judgment.spread),
                         ({"lit": 2}, {"dark": [6, 7], "lit": [2, 2]}))
        never = canned_results()
        for result in never:
            for copy in result["copies"]:
                copy["events"][2].update(satisfied=None, state=LAMP_OFF)
        judgment = pm.judge(self.case, [(1, r["run"], r) for r in never])
        self.assertEqual((judgment.verdict, judgment.held, judgment.copies, judgment.played),
                         ("fail", 0, 4, None))
        record = pm.case_record(judgment)
        self.assertEqual(len(record["failures"]), 4)
        twin = sc.verdict_for(bench("bench.lamp_line_twin").pin, "south", False)
        self.assertEqual(sc.failed_text(record), twin.failed)


class StillJudgeTests(unittest.TestCase):
    """``_assess`` over a ``Still``'s event as the driver writes it: ``since``
    the last stimulus, ``satisfied`` the first of two still readings or
    null, and the moving pistons and pending ticks of its last reading;
    the event's own tick is its first reading. A named one measures
    ``satisfied - since`` wherever that first reading came at or before
    ``since`` or was not still, and nothing only where it came after
    ``since`` and was itself the first still one. The failure's words
    are this code's own."""

    LEVER = (0, 1, 1)

    def case(self, *steps, name="toggle"):
        layout = pm._layout((3, 2, 3), {
            self.LEVER: LEVER_OFF,
            (1, 1, 1): "minecraft:piston[extended=false,facing=east]"}, DV)
        scenario = Scenario(name, (Wake(), Use(self.LEVER), *steps))
        return pm.compile_layout_cases("still.test", "stubs", layout, (scenario,),
                                       frames=(("south", False),))[0]

    def judged(self, case, still, *, tick=20, snapshots=None):
        """``case`` judged over one copy whose lever is pulled at 20 and
        whose ``Still`` writes ``still`` at ``tick``."""
        lever = list(case.scenario.steps[1].at)
        events = [WOKEN, {"tick": 20, "op": "use", "at": lever, "done": True,
                          "found": LEVER_OFF},
                  {"tick": tick, "op": "still", **still}]
        shots = {name: snapshot(box(case), at) for name, at in (snapshots or {}).items()}
        return pm.evaluate(case, driver_copy(case, interior_reference(case),
                                             events=events, snapshots=shots))

    def held_still(self, label, since, satisfied):
        return {"label": label, "since": since, "satisfied": satisfied, "moving": 0,
                "pending": 0}

    def test_a_first_reading_at_the_stimulus_measures_exactly(self):
        """Read at the lever's own tick, a box already still there -- a
        piston that cannot move -- measures 0, not nothing."""
        case = self.case(Still(timeout=20, name="extended"), Snapshot("out"))
        result = self.judged(case, self.held_still("extended", 20, 20),
                             snapshots={"out": 21})
        self.assertTrue(result.held, result.failures)
        self.assertEqual(result.measures, {"extended": 0})

    def test_a_first_reading_after_the_stimulus_seeing_it_move_measures_exactly(self):
        """``Use, Wait(1), Snapshot, Still``, the bridge's: the first
        reading, at 21, shows the box moving, so the first still reading,
        23, is when it came still: 3."""
        case = self.case(Wait(1), Snapshot("mid"), Still(timeout=20, name="extended"),
                         Snapshot("out"))
        result = self.judged(case, self.held_still("extended", 20, 23), tick=21,
                             snapshots={"mid": 21, "out": 24})
        self.assertTrue(result.held, result.failures)
        self.assertEqual(result.measures, {"extended": 3})

    def test_a_first_reading_after_the_stimulus_already_still_measures_nothing(self):
        """The same scenario, its first reading at 21 already the first
        still one: the box may have come still at 20 or 21, so the measure
        is unknown, and the step still holds."""
        case = self.case(Wait(1), Snapshot("mid"), Still(timeout=20, name="extended"),
                         Snapshot("out"))
        result = self.judged(case, self.held_still("extended", 20, 21), tick=21,
                             snapshots={"mid": 21, "out": 22})
        self.assertTrue(result.held, result.failures)
        self.assertEqual(result.measures, {"extended": None})

    def test_toggle_lever_at_20_moving_21_and_22_still_23_and_24_measures_3(self):
        """A synthetic trace of ``toggle``: the lever at 20, the box read
        still at 20, moving at 21 and 22 and still at 23 and 24, so the
        driver writes ``satisfied`` 23: ``extended`` 3. A pose's snapshot
        is taken a tick on, at 24."""
        case = self.case(Still(timeout=20, name="extended"), Snapshot("out"))
        self.assertEqual(case.scenario.poses(), ((2, 3, "out"),))
        result = self.judged(case, self.held_still("extended", 20, 23),
                             snapshots={"out": 24})
        self.assertTrue(result.held, result.failures)
        self.assertEqual(result.measures, {"extended": 3})
        self.assertEqual(result.failures, ())

    def test_never_still_fails_with_its_counts(self):
        """Satisfied null, the step fails, saying what its window asked and
        the moving pistons and pending ticks of its last reading, a tick
        past the window, as a record renders it; read first past its window,
        at that reading. A
        named one measures nothing, and an unnamed one is ``still #i``."""
        case = self.case(Still(timeout=20, name="extended"), Snapshot("out"))
        result = self.judged(case, {"label": "extended", "since": 20, "satisfied": None,
                                    "moving": 2, "pending": 1}, snapshots={"out": 41})
        self.assertFalse(result.held)
        self.assertEqual(result.measures, {"extended": None})
        self.assertEqual(len(result.failures), 1)
        record = pm.failure_record(result.failures[0], 1, 1, "c000")
        self.assertEqual((record["expect"], record["observed"], record["tick"]), (
            "extended asked the box still within 20 ticks",
            "2 moving pistons and 1 scheduled ticks", 41))
        self.assertEqual(sc.failed_text({"verdict": "fail", "scenario_name": "toggle",
                                         "failures": [record]}),
                         "toggle: extended asked the box still within 20 ticks, found 2 "
                         "moving pistons and 1 scheduled ticks at tick 41")
        late = self.case(Wait(3), Still(timeout=1))
        result = self.judged(late, {"label": "_still_3", "since": 20, "satisfied": None,
                                    "moving": 1, "pending": 0}, tick=23)
        record = pm.failure_record(result.failures[0], 1, 1, "c000")
        self.assertEqual((record["expect"], record["observed"], record["tick"]), (
            "still #3 asked the box still within 1 tick",
            "1 moving pistons and 0 scheduled ticks", 23))

    def test_a_since_that_is_not_the_last_stimulus_is_the_harnesss(self):
        """A ``since`` other than the last stimulus's tick, or a
        ``satisfied`` before the step's first reading or past its window, is
        the trace not following the scenario: ``ValueError``."""
        case = self.case(Still(timeout=20, name="extended"), Snapshot("out"))
        for still, tick in ((self.held_still("extended", 19, 23), 20),
                            (self.held_still("extended", 20, 22), 23),
                            (self.held_still("extended", 20, 41), 20)):
            with self.subTest(still=still, tick=tick), self.assertRaises(ValueError) as caught:
                self.judged(case, still, tick=tick, snapshots={"out": 42})
            if still["since"] == 19:
                self.assertIn("step 2 counted from tick 19, and the last stimulus was "
                              "at tick 20", str(caught.exception))
        with self.assertRaises(ValueError) as caught:
            self.judged(case, {"label": "extended", "since": 20, "satisfied": None},
                        snapshots={"out": 41})
        self.assertIn("recorded no 'moving'", str(caught.exception))



class DeterministicTests(unittest.TestCase):
    """Which cases must leave one trace in every copy: each way a layout's
    item blocks draw on the level's random or spawn an entity makes a case
    judged on its assertions alone -- a dispenser holding anything, a
    dropper facing no container, a hopper feeding a dropper or dispenser, a
    dropper or dispenser whose stacks and puts fill more than one slot --
    while a dropper into a chest, one slot of it filled, must still be
    identical in every copy."""

    DROPPER = "minecraft:dropper[facing=east,triggered=false]"
    DISPENSER = "minecraft:dispenser[facing=east,triggered=false]"

    def required(self, cells, block_entities, steps=(Wake(),), entities=()):
        layout = pm._layout((4, 3, 3), cells, DV, block_entities)
        layout.entities.extend(entities)
        case = pm.compile_layout_cases("items.deterministic", "bench", layout,
                                       (Scenario("s", steps),), frames=(("south", False),))[0]
        return pm.deterministic_required(case)

    def dropper(self, items=(), *, state=None, steps=(Wake(),), block=None):
        """A dropper at (1, 1, 1) holding ``items``, facing east into a chest
        unless ``state`` faces it elsewhere, and ``block`` above it."""
        cells = {(1, 1, 1): state or self.DROPPER, (2, 1, 1): CHEST}
        held = {(1, 1, 1): Contents.dropper(list(items)), (2, 1, 1): Contents.chest()}
        if block is not None:
            cells[(1, 2, 1)], held[(1, 2, 1)] = block
        return self.required(cells, held, steps)

    def test_a_dropper_into_a_chest_is_still_held_to_one_trace(self):
        self.assertTrue(self.dropper([Stack(STONE)]))
        self.assertTrue(self.dropper([Stack(STONE)], steps=(Wake(), Put((1, 1, 1), STONE))))
        self.assertTrue(self.dropper())
        # Its stacks and the puts into it filling two slots: getRandomSlot
        # draws between them.
        self.assertFalse(self.dropper([Stack(STONE), Stack(DIRT)]))
        self.assertFalse(self.dropper([Stack(STONE)],
                                     steps=(Wake(), Put((1, 1, 1), DIRT, slot=1))))
        self.assertFalse(self.dropper(steps=(Wake(), Put((1, 1, 1), STONE),
                                             Put((1, 1, 1), DIRT, slot=2))))

    def test_a_dropper_facing_a_container_of_one_slot_is_held_to_one_trace(self):
        """A container is a block with slots, one or more
        (``block_entity_of``): a dropper holding one stack and facing a
        decorated pot, a container of one slot, hands its stack on and draws
        nothing, so it is held to one trace, as one facing stone, no
        container, is not. No compiled case holds a pot -- no contents case
        reads its block entity, so a layout stores none, and one stored with
        none is refused -- so the case is made here as the check reads one:
        a layout and a scenario."""
        pot = "minecraft:decorated_pot[cracked=false,facing=north,waterlogged=false]"
        layout = pm._layout((4, 3, 3), {(1, 1, 1): self.DROPPER, (2, 1, 1): pot}, DV,
                            {(1, 1, 1): Contents.dropper([Stack(STONE)])})
        case = SimpleNamespace(layout=layout, scenario=Scenario("s", (Wake(),)))
        self.assertTrue(pm.deterministic_required(case))
        layout.set_block(2, 1, 1, STONE)
        self.assertFalse(pm.deterministic_required(case))

    def test_a_dropper_facing_no_container_may_differ(self):
        for facing in ("west", "down", "north"):
            with self.subTest(facing=facing):
                self.assertFalse(self.dropper([Stack(STONE)], state=self.DROPPER.replace(
                    "facing=east", f"facing={facing}")))
        # Its facing left unsaid is the block's default, north: no container.
        self.assertFalse(self.dropper(state="minecraft:dropper"))

    def test_a_dispenser_holding_anything_may_differ(self):
        cells = {(1, 1, 1): self.DISPENSER, (2, 1, 1): CHEST}
        empty = {(1, 1, 1): Contents.dispenser(), (2, 1, 1): Contents.chest()}
        self.assertTrue(self.required(cells, empty))
        self.assertFalse(self.required(cells, {**empty,
                                               (1, 1, 1): Contents.dispenser([Stack(STONE)])}))
        self.assertFalse(self.required(cells, empty, steps=(Wake(), Put((1, 1, 1), STONE))))

    def test_a_hopper_feeding_a_dropper_or_a_dispenser_may_differ(self):
        feeding = (HOPPER, Contents.hopper(cooldown=0))
        self.assertFalse(self.dropper(block=feeding))
        aside = ("minecraft:hopper[enabled=true,facing=east]", Contents.hopper(cooldown=0))
        self.assertTrue(self.dropper(block=aside))
        cells = {(1, 1, 1): self.DISPENSER, (2, 1, 1): CHEST, (1, 2, 1): HOPPER}
        self.assertFalse(self.required(cells, {
            (1, 1, 1): Contents.dispenser(), (2, 1, 1): Contents.chest(),
            (1, 2, 1): Contents.hopper(cooldown=0)}))

    def test_an_entity_or_a_drop_may_differ_as_before(self):
        frame = Occupant.item_frame(Stack(STONE), on="down").nbt(DV, cell=(3, 1, 1))
        cells, held = {(2, 1, 1): CHEST}, {(2, 1, 1): Contents.chest()}
        self.assertTrue(self.required(cells, held))
        self.assertFalse(self.required(cells, held, entities=(frame,)))
        self.assertFalse(self.required(cells, held, steps=(Wake(), Drop((1, 1, 1), STONE))))


class GateTests(unittest.TestCase):
    def setUp(self):
        self.case = bench("bench.lamp_line")
        self.copy = lamp_line_copy(self.case, index=137)

    def test_placement_holds_as_placed(self):
        self.assertEqual(pm.placement_faults(self.case, self.copy), [])
        seam = driver_copy(self.case, seamed_reference(self.case))
        self.assertEqual(pm.placement_faults(self.case, seam), [])

    def test_a_hash_off_by_one(self):
        self.copy["hash"] += 1
        found = pm.placement_faults(self.case, self.copy)
        self.assertEqual(len(found), 1)
        self.assertIn("hashed", found[0])

    def test_a_set_order_permuted(self):
        order = self.copy["set_order"]
        order[0], order[1] = order[1], order[0]
        found = pm.placement_faults(self.case, self.copy)
        self.assertEqual(len(found), 1)
        self.assertIn("wire set", found[0])

    def test_a_label_the_site_is_not(self):
        self.copy["label"] = "c138"
        self.assertIn("planned as c138", pm.placement_faults(self.case, self.copy)[0])
        self.copy["label"] = "s00"
        self.assertIn("planned seamed", pm.placement_faults(self.case, self.copy)[0])

    def test_a_placed_cell_changed(self):
        placed = self.copy["snapshots"]["_placed"]
        placed["palette"].append("minecraft:granite")
        placed["cells"][-1] = len(placed["palette"]) - 1
        found = pm.placement_faults(self.case, self.copy)
        self.assertEqual(len(found), 1)
        self.assertIn("placed minecraft:granite at (6, 2, 3)", found[0])

    def test_a_void_reads_as_air_and_a_block_there_is_refused(self):
        circuit = stub_circuit()
        case = pm.compile_circuit_cases("stub.rule", "stubs", circuit,
                                        Scenario("s", (Wake(),)), expect="pass",
                                        frames=(("east", True),))[0]
        voids = [cell for cell in ((x, y, z) for x in range(case.layout.size[0])
                                   for y in range(case.layout.size[1])
                                   for z in range(case.layout.size[2]))
                 if case.layout.get_block(*cell).name == "minecraft:structure_void"]
        self.assertTrue(voids)
        reference = interior_reference(case)
        copy = driver_copy(case, reference)
        self.assertNotIn("minecraft:structure_void", copy["snapshots"]["_placed"]["palette"])
        self.assertEqual(pm.placement_faults(case, copy), [])
        texts = box(case, {voids[0]: "minecraft:stone"})
        copy["snapshots"]["_placed"] = snapshot(texts, 0)
        found = pm.placement_faults(case, copy)
        self.assertEqual(len(found), 1)
        self.assertIn(f"placed minecraft:stone at {voids[0]}", found[0])
        self.assertIn("leaves it void", found[0])

    def test_a_block_entity_is_held_by_its_place_and_its_state(self):
        """The driver records a block entity as ``saveWithoutMetadata``
        writes it, with no id (javap 26.3): gate 2 holds one to be there,
        and readable, wherever the layout holds one, its type being its
        block's, which the states compared hold."""
        layout = Schematic.new(1, 1, 1, DV)
        layout.set_block(0, 0, 0, "minecraft:chest[facing=north,type=single,waterlogged=false]")
        layout.set_block_entity(0, 0, 0, parse_snbt('{id:"minecraft:chest",Items:[]}'))
        case = SimpleNamespace(rule="stub.chest", facing="south", mirrored=False,
                               layout=layout, size=(1, 1, 1), reference=(0, 0, 0))
        reference = (993 + 37, 0, 0)

        def placed(entities):
            shot = snapshot(pm.placement_expectation(case), 0, entities)
            if entities is None:
                del shot["block_entities"]
            return {"label": f"c{sc.site_class(reference, (1, 1, 1)):03d}",
                    "reference": list(reference), "hash": sc.position_hash(*reference),
                    "set_order": list(sc.wire_set_order(*reference)),
                    "snapshots": {"_placed": shot}}

        self.assertEqual(pm.placement_faults(case, placed({"0,0,0": "{Items:[]}"})), [])
        for entities, words in (({}, "placed none there"),
                                ({"1,0,0": "{Items:[]}"}, "placed none there"),
                                ({"0,0,0": "{Items:["}, "does not read"),
                                (None, "records no block entities")):
            with self.subTest(entities=entities):
                found = pm.placement_faults(case, placed(entities))
                self.assertEqual(len(found), 1)
                self.assertIn(words, found[0])

    def test_a_placed_block_entity_holds_every_key_the_layout_gives(self):
        """Where a layout holds a block entity, the copy must have placed
        every key and value it gives but its ``id``, compared as parsed NBT,
        type and all: a key the game dropped is one it did not read. A key
        the copy holds besides is the game's own, and no fault. Each fault
        names the copy, the block entity and the key."""
        case = bench("bench.ticker_race")
        copy = race_copy(case, interior_reference(case), STONE)
        self.assertEqual(pm.placement_faults(case, copy), [])
        held = stored(case)
        middle = "2,1,1"

        def placed(text):
            edited = json.loads(json.dumps(copy))
            edited["snapshots"]["_placed"]["block_entities"][middle] = text
            return pm.placement_faults(case, edited)

        tag = parse_snbt(held[middle])
        what = f"bench.ticker_race (south), copy {copy['label']}: the layout's minecraft:hopper " \
               f"at (2, 1, 1) gives"
        for name, edit, words in (
                ("dropped", lambda t: t.pop("TransferCooldown"),
                 f"{what} TransferCooldown 0, and the copy placed none"),
                ("moved", lambda t: t.update(TransferCooldown=TagInt(-1)),
                 f"{what} TransferCooldown 0, and the copy placed -1"),
                ("retyped", lambda t: t.update(TransferCooldown=parse_snbt("{a:0b}")["a"]),
                 f"{what} TransferCooldown 0, and the copy placed 0b"),
                ("emptied", lambda t: t["Items"].pop(),
                 f"{what} Items [{{Slot:0b,count:64,id:\"minecraft:cobblestone\"}},")):
            with self.subTest(name):
                edited = parse_snbt(held[middle])
                edit(edited)
                found = placed(to_snbt(edited))
                self.assertEqual(len(found), 1, found)
                self.assertTrue(found[0].startswith(words), found[0])
        tag["Lock"] = TagString("")
        self.assertEqual(placed(to_snbt(tag)), [])
        self.assertIn("is no compound", placed("1")[0])

    def frame_case(self):
        """A bench case whose layout hangs an item frame holding an iron
        ingot, turned 3, on the south side of (1, 1, 1)."""
        frame = Occupant.item_frame(Stack("iron_ingot"), on="south", rotation=3)
        layout = pm._layout((3, 2, 3), {(1, 1, 2): "minecraft:stone"}, DV)
        layout.entities.append(frame.nbt(DV, cell=(1, 1, 1), uuid=(5, 6, 7, 8)))
        case = pm.compile_layout_cases("bench.frame", "bench", layout,
                                       (Scenario("rest", (Wake(),)),),
                                       frames=(("south", False),))[0]
        return case, frame

    def placed_entities(self, case, copy, entries):
        """``copy`` with its ``_placed`` snapshot holding ``entries``, each
        ``(corpus entity case, layout cell)``: the game's own save of that
        entity (``fixtures/contents.json``), moved to that cell of the
        copy's structure and given an identity of its own
        (:func:`game_saved`)."""
        origin = [a + pm.MARGIN for a in copy["at"]]
        edited = json.loads(json.dumps(copy))
        edited["snapshots"]["_placed"]["entities"] = [
            game_saved(name, origin, cell, (1, 2, 3, number))
            for number, (name, cell) in enumerate(entries)]
        return edited

    def test_every_layout_entity_stands_placed_in_its_cell_and_no_other(self):
        """Where a layout holds an entity, the copy placed one of its kind
        that ``Occupant.read`` reads equal, in its cell less the copy's
        origin -- the game gives it world positions and an identity of its
        own -- and no other entity stands in the box: an entity missing,
        moved a cell, holding another item, or one more, is each a fault
        naming it. What the copy placed is the game's own save of each
        entity, vendored by the entity sweep (``fixtures/contents.json``):
        ``frame.item`` the frame the layout hangs, ``frame.named`` a frame
        holding another item, ``cart.plain`` a cart."""
        case, frame = self.frame_case()
        self.assertEqual(Occupant.read(corpus_entity("frame.item"), DV).occupant, frame)
        other = Occupant.read(corpus_entity("frame.named"), DV).occupant
        cart = Occupant.read(corpus_entity("cart.plain"), DV).occupant
        self.assertEqual((other.kind, cart), ("minecraft:item_frame", Occupant.minecart()))
        self.assertNotEqual(other.item, frame.item)
        copy = driver_copy(case, interior_reference(case))
        self.assertEqual(pm.placement_faults(case, self.placed_entities(
            case, copy, [("frame.item", (1, 1, 1))])), [])
        what = f"bench.frame (south), copy {copy['label']}"
        stood = ("item frame hung on the block to its south, holding 1 iron_ingot, "
                 "turned 3")
        for name, entries, words in (
                ("missing", [], f"{what}: the layout's minecraft:item_frame at (1, 1, 1) "
                                f"stood as {stood}, and the copy placed none"),
                ("moved", [("frame.item", (2, 1, 1))],
                 f"{what}: the layout's minecraft:item_frame at (1, 1, 1) stood as "
                 f"{stood}, placed as {stood} at (2, 1, 1)"),
                ("another item", [("frame.named", (1, 1, 1))],
                 f"{what}: the layout's minecraft:item_frame at (1, 1, 1) stood as "
                 f"{stood}, placed as {other.describe()} at (1, 1, 1)"),
                ("one more", [("frame.item", (1, 1, 1)), ("cart.plain", (0, 1, 0))],
                 f"{what}: the copy placed minecart at (0, 1, 0), which the layout does "
                 f"not hold")):
            with self.subTest(name):
                self.assertEqual(pm.placement_faults(case, self.placed_entities(
                    case, copy, entries)), [words])
        unsaved = self.placed_entities(case, copy, [("frame.item", (1, 1, 1))])
        unsaved["snapshots"]["_placed"]["entities"][0]["nbt"] = None
        found = pm.placement_faults(case, unsaved)
        self.assertEqual(found[0], f"{what}: the copy placed a minecraft:item_frame the "
                                   f"game would not save as it stands")
        # A layout holding no entity, and a copy that placed none: phase 1's.
        plain = driver_copy(self.case, interior_reference(self.case))
        self.assertNotIn("entities", plain["snapshots"]["_placed"])
        self.assertEqual(pm.placement_faults(self.case, plain), [])
        self.assertEqual(len(pm.placement_faults(self.case, self.placed_entities(
            self.case, plain, [("frame.item", (1, 1, 1))]))), 1)

    def test_an_entity_is_compared_by_its_side_and_every_entry_is_read(self):
        """A frame is compared by the side it hangs on besides its kind,
        what it holds and its cell: an empty frame the layout hangs on the
        south side of its cell, which the game placed hung on the north side
        of that cell (``frame.empty.north``), is a fault naming both sides.
        An entry whose save does not read, a copy that records no ``at`` or
        an ``at`` of two numbers, and a snapshot whose entities are no list
        are each a fault; and a layout holding a frame and a cart, placed in
        either order, holds. What the copy placed is the game's own save of
        each entity (``fixtures/contents.json``)."""
        hung = Occupant.item_frame(on="south")
        layout = pm._layout((3, 2, 3), {(1, 1, 2): "minecraft:stone"}, DV)
        layout.entities.append(hung.nbt(DV, cell=(1, 1, 1), uuid=(5, 6, 7, 8)))
        case = pm.compile_layout_cases("bench.frame", "bench", layout,
                                       (Scenario("rest", (Wake(),)),),
                                       frames=(("south", False),))[0]
        copy = driver_copy(case, interior_reference(case))
        what = f"bench.frame (south), copy {copy['label']}"
        north = Occupant.read(corpus_entity("frame.empty.north"), DV).occupant
        self.assertEqual((north.on, Occupant.read(corpus_entity("frame.empty.south"),
                                                  DV).occupant), ("north", hung))
        self.assertEqual(pm.placement_faults(case, self.placed_entities(
            case, copy, [("frame.empty.south", (1, 1, 1))])), [])
        self.assertEqual(pm.placement_faults(case, self.placed_entities(
            case, copy, [("frame.empty.north", (1, 1, 1))])), [
            f"{what}: the layout's minecraft:item_frame at (1, 1, 1) stood as "
            f"{hung.describe()}, placed as {north.describe()} at (1, 1, 1)"])
        # Its save read standing in no cell.
        unread = self.placed_entities(case, copy, [("frame.empty.south", (1, 1, 1))])
        entry = unread["snapshots"]["_placed"]["entities"][0]
        tag = parse_snbt(entry["nbt"])
        for key in ("Pos", "block_pos"):
            del tag[key]
        entry["nbt"] = to_snbt(tag)
        found = pm.placement_faults(case, unread)
        self.assertEqual(len(found), 2, found)
        self.assertTrue(found[0].startswith(f"{what}: the copy placed a "
                                            f"minecraft:item_frame that does not read: "),
                        found[0])
        self.assertEqual(found[1], f"{what}: the layout's minecraft:item_frame at "
                                   f"(1, 1, 1) stood as {hung.describe()}, and the copy "
                                   f"placed none")
        # No corner to stand its entities from, and entities that are no list.
        for at in (None, [1, 2]):
            with self.subTest(at=at):
                cornerless = self.placed_entities(case, copy,
                                                  [("frame.empty.south", (1, 1, 1))])
                if at is None:
                    del cornerless["at"]
                else:
                    cornerless["at"] = at
                self.assertEqual(pm.placement_faults(case, cornerless), [
                    f"{what}: no at, the structure's corner its entities stand from"])
        listless = json.loads(json.dumps(copy))
        listless["snapshots"]["_placed"]["entities"] = {"id": "minecraft:item_frame"}
        self.assertEqual(pm.placement_faults(case, listless), [
            f"{what}: the _placed snapshot records {{'id': 'minecraft:item_frame'}} as "
            f"its entities, and they are a list"])
        # Two entities, the layout's and the copy's in either order.
        framed, _ = self.frame_case()
        pair = framed.layout
        pair.entities.append(Occupant.minecart().nbt(DV, cell=(0, 1, 0), uuid=(1, 1, 1, 1)))
        both = pm.compile_layout_cases("bench.pair", "bench", pair,
                                       (Scenario("rest", (Wake(),)),),
                                       frames=(("south", False),))[0]
        held = driver_copy(both, interior_reference(both))
        for entries in ([("frame.item", (1, 1, 1)), ("cart.plain", (0, 1, 0))],
                        [("cart.plain", (0, 1, 0)), ("frame.item", (1, 1, 1))]):
            with self.subTest(order=[name for name, _ in entries]):
                self.assertEqual(pm.placement_faults(both, self.placed_entities(
                    both, held, entries)), [])

    def test_a_ticker_ordered_layout_runs_only_in_the_bench(self):
        """Two hoppers pushing into one chest act in the order the game
        ticks block entities, which no hash class covers: such a case is
        refused before any launch outside the bench, naming the chest and
        the hoppers, and the bench runs it, the ticker race among them; one
        hopper into the chest is no race."""
        cells = {(0, 1, 1): "minecraft:hopper[enabled=true,facing=east]", (1, 1, 1): CHEST,
                 (2, 1, 1): "minecraft:hopper[enabled=true,facing=west]"}
        held = {(0, 1, 1): Contents.hopper(cooldown=0), (1, 1, 1): Contents.chest(),
                (2, 1, 1): Contents.hopper(cooldown=0)}
        for family, faulted in (("parts", True), ("bench", False)):
            with self.subTest(family=family):
                case = item_case((Wake(),), cells=cells, block_entities=held, family=family)
                found = pm.runnable_faults(case, DV)
                self.assertEqual(bool(found), faulted, found)
                if faulted:
                    self.assertEqual(found, [
                        f"items.test (south): {sc.ticker_ordered(case.layout)}"])
                    self.assertIn("two hoppers act on the minecraft:chest at (1, 1, 1) -- "
                                  "(0, 1, 1) pushes into it, (2, 1, 1) pushes into it --",
                                  found[0])
        lone = item_case((Wake(),), cells={k: v for k, v in cells.items() if k[0] < 2},
                         block_entities={k: v for k, v in held.items() if k[0] < 2},
                         family="parts")
        self.assertEqual(pm.runnable_faults(lone, DV), [])
        for case in SELF_TESTS:
            if case.rule == "bench.ticker_race":
                self.assertIsNotNone(sc.ticker_ordered(case.layout))
                self.assertEqual(pm.runnable_faults(case, DV), [])

    def test_a_wet_sponge_brought_to_a_furnace_runs_only_in_the_bench(self):
        """A furnace fed on its three faces is no race for what it smelts
        and burns, but a wet sponge finished over an empty bucket in slot 1
        fills it (``AbstractFurnaceBlockEntity.burn``, javap 26.3), and a
        hopper beside it or under it moves that bucket: so a case that puts,
        drops or stores a wet sponge there is refused outside the bench,
        and one smelting anything else is not."""
        furnace = "minecraft:furnace[facing=south,lit=false]"
        cells = {(1, 1, 1): furnace, (1, 2, 1): HOPPER,
                 (0, 1, 1): "minecraft:hopper[enabled=true,facing=east]"}
        held = {(1, 1, 1): Contents.furnace(), (1, 2, 1): Contents.hopper(cooldown=0),
                (0, 1, 1): Contents.hopper(cooldown=0)}
        sponge = "minecraft:wet_sponge"
        for family, steps, faulted in (
                ("parts", (Wake(), Put((1, 2, 1), sponge)), True),
                ("parts", (Wake(), Drop((1, 2, 1), sponge)), True),
                ("bench", (Wake(), Put((1, 2, 1), sponge)), False),
                ("parts", (Wake(), Put((1, 2, 1), "minecraft:raw_iron"),
                           Put((0, 1, 1), "minecraft:bucket")), False)):
            with self.subTest(family=family, steps=steps):
                case = item_case(steps, cells=cells, block_entities=held,
                                 family=family, size=(3, 3, 3))
                self.assertIsNone(sc.ticker_ordered(case.layout))
                found = pm.runnable_faults(case, DV)
                self.assertEqual(bool(found), faulted, found)
                if faulted:
                    self.assertEqual(found, [
                        "items.test (south): a hopper reaches slot 1 of the furnace at "
                        "(1, 1, 1), and the case puts or drops a wet sponge, which fills "
                        "a bucket there or not -- " + sc._TICKER_WHY])
        stored = dict(held)
        stored[(1, 2, 1)] = Contents.hopper([Stack(sponge)], cooldown=0)
        case = item_case((Wake(),), cells=cells, block_entities=stored,
                         family="parts", size=(3, 3, 3))
        found = pm.runnable_faults(case, DV)
        self.assertEqual(len(found), 1, found)
        self.assertIn("the case stores a wet sponge", found[0])

    def test_an_entity_no_case_here_writes_is_refused_naming_its_phase(self):
        """An entity of a kind no contents value writes is refused before any
        launch, naming the phase that brings it into the bench; one that
        stands in no cell is refused as ``Occupant.read`` refuses it; and
        one of a kind phase 2 writes that reads raw -- a cart carrying a
        key no value writes -- is refused as what no case here reads. The
        layouts are built here, as no case holds any of them. The kind
        no value writes is an armor stand: it was a villager until the
        later track's tenth group made a villager a kind (``Occupant``'s
        villager, ``contents.ENTITY_KINDS``)."""
        from heaton_voxel.craft import contents as written
        self.assertIn("minecraft:villager", written.ENTITY_KINDS)
        self.assertNotIn("minecraft:armor_stand", written.ENTITY_KINDS)
        frame = Occupant.item_frame(Stack(STONE), on="down").nbt(DV, cell=(1, 1, 1))
        cart = Occupant.minecart().nbt(DV, cell=(1, 1, 1))
        raw = TagCompound(cart)
        raw["Unread"] = TagInt(1)
        for entity, words in (
                (parse_snbt('{id:"minecraft:armor_stand",Pos:[0.5d,1.0d,0.5d]}'),
                 "plan.test (south): its layout holds minecraft:armor_stand, which the "
                 "bench places from phase M4"),
                (parse_snbt('{id:"minecraft:armor_stand"}'),
                 "plan.test (south): its layout holds an entity that stands in no cell"),
                (raw, "plan.test (south): its layout holds a minecraft:minecart as stored "
                      "at DataVersion 5141, which no case here reads"),
                (frame, None), (cart, None)):
            with self.subTest(entity=entity.get("id"), raw=entity is raw):
                layout = Schematic.new(2, 2, 2, DV)
                layout.set_block(0, 0, 0, "minecraft:stone")
                layout.entities.append(entity)
                case = SimpleNamespace(rule="plan.test", facing="south", mirrored=False,
                                       family="bench", layout=layout,
                                       scenario=Scenario("rest", (Wake(),)))
                found = pm.runnable_faults(case, DV)
                if words is None:
                    self.assertEqual(found, [])
                else:
                    self.assertEqual(len(found), 1, found)
                    self.assertTrue(found[0].startswith(words), found[0])

    def judgment(self, case, outcomes):
        observed = []
        for number, (reference, result) in enumerate(outcomes):
            label = sc.hash_class(reference, case.size)
            observed.append(pm.Observed(1 + number % 2, 1 + number % 5,
                                        f"c{label.index:03d}" if label.interior else "s00",
                                        reference, result))
        return pm.verdict_of(case, observed, {o.outcome.trace: {"events": []}
                                              for o in observed})

    def references(self, case, count):
        sweep = pm.plan_sweep(case, (0, 5 + case.reference[1], 0))
        return [c.reference for c in sweep.copies[:count]]

    def test_a_twin_that_passes(self):
        twin = bench("bench.lamp_line_twin")
        judgment = self.judgment(twin, [(r, outcome()) for r in self.references(twin, 3)])
        faults, findings = pm.expectation_faults(judgment)
        self.assertEqual(judgment.verdict, "pass")
        self.assertEqual(len(faults), 2)
        self.assertIn("expects fail", faults[0])
        self.assertIn("proves nothing there", faults[1])
        self.assertEqual(findings, [])

    def test_a_twin_failing_at_one_class_and_holding_at_the_rest(self):
        twin = bench("bench.lamp_line_twin")
        failure = pm.Failure("toggle", "lit", (5, 1, 2), "{lit: true}", LAMP_OFF, 28,
                             "assertion")
        references = self.references(twin, 4)
        results = [outcome("f", held=False, failures=[failure])] + [outcome()] * 3
        judgment = self.judgment(twin, list(zip(references, results)))
        self.assertEqual(judgment.verdict, "fail")
        self.assertEqual(judgment.held, 3)
        faults, _ = pm.expectation_faults(judgment)
        self.assertEqual(len(faults), 1)
        held = sorted(sc.hash_class(r, twin.size).index for r in references[1:])
        self.assertIn(f"classes {sc._ranges(held)}", faults[0])
        self.assertIn("the twin held in 3 of 4 copies", faults[0])
        all_failing = self.judgment(twin, [(r, outcome("f", held=False, failures=[failure]))
                                           for r in references])
        self.assertEqual(pm.expectation_faults(all_failing), ([], []))

    def test_a_parts_rig_that_fails(self):
        """A rig of either family, ``parts`` or ``motion``, whose verdict is
        not the one it expects is a fault, never a finding."""
        for family in ("parts", "motion"):
            with self.subTest(family=family):
                rig = box_case((3, 2, 3), family=family)
                failure = pm.Failure("rest", "the wake", None, "the wake changed 1 cells, "
                                     "first (0, 0, 2) from a to b", None, None, "wake")
                judgment = self.judgment(rig, [(r, outcome("f", held=False,
                                                           failures=[failure]))
                                               for r in self.references(rig, 2)])
                self.assertEqual(judgment.verdict, "fail")
                faults, findings = pm.expectation_faults(judgment)
                self.assertEqual(len(faults), 1)
                self.assertIn("the game's verdict is fail, and the case expects pass",
                              faults[0])
                self.assertEqual(findings, [])

    def test_a_catalog_case_that_fails_is_a_finding_not_a_fault(self):
        rule = box_case((3, 2, 3), family="amenities")
        failure = pm.Failure("rest", "the wake", None, "the wake changed 1 cells, first "
                             "(0, 0, 2) from a to b", None, None, "wake")
        judgment = self.judgment(rule, [(r, outcome("f", held=False, failures=[failure]))
                                        for r in self.references(rule, 2)])
        faults, findings = pm.expectation_faults(judgment)
        self.assertEqual(faults, [])
        self.assertEqual(len(findings), 1)
        self.assertIn("the game's verdict is fail", findings[0])
        text = pm.compose_family("amenities", HEADER, [judgment])
        record = json.loads(text)["cases"][0]
        self.assertEqual(record["verdict"], "fail")
        with quiet() as out:
            self.assertEqual(pm.conclude([], [], findings, vendor=False), 0)
        self.assertIn("findings:", out.getvalue())

    def locational(self, flip=(), third=()):
        case = bench("bench.locational")
        sweep = pm.plan_sweep(case, (0, 5, 0))
        size = pm._structure_size(case)
        observed, traces = [], {}
        for number, copy in enumerate(sweep.copies[:40]):
            winner = pm.predict_locational(copy.reference)
            if number in flip:
                winner = {"east": "west", "west": "east"}[winner]
            head = "east" if winner == "west" else "west"
            texts = box(case, {(1, 1, 0): f"minecraft:piston_head[facing={head},"
                                          f"short=false,type=normal]"})
            # A copy of ``third`` leaves the same winner in another trace.
            trace = {"events": [[4, "pulse_end", {}]] if number in third else [],
                     "samples": {}, "snapshots": {"after": pm._snapshot(
                         snapshot(texts, 12))}}
            digest = pm.trace_digest(trace)
            traces[digest] = trace
            observed.append(pm.Observed(1, 1, copy.label, copy.reference,
                                        outcome(digest)))
        self.assertEqual(pm._structure_size(case), size)
        return pm.verdict_of(case, observed, traces), observed

    def test_locational_split_as_predicted(self):
        judgment, observed = self.locational()
        self.assertEqual(judgment.verdict, "varies")
        self.assertEqual(len(judgment.groups), 2)
        self.assertEqual(pm.locational_faults(judgment, observed), [])
        self.assertEqual(pm.expectation_faults(judgment), ([], []))

    def test_locational_in_more_traces_than_the_split(self):
        judgment, observed = self.locational(third=(5,))
        self.assertEqual(len(judgment.groups), 3)
        found = pm.locational_faults(judgment, observed)
        self.assertEqual(len(found), 1)
        self.assertIn("3 traces, where the race splits into exactly 2", found[0])

    def test_locational_split_against_the_prediction(self):
        judgment, observed = self.locational(flip=(3,))
        found = pm.locational_faults(judgment, observed)
        self.assertEqual(len(found), 1)
        self.assertIn("1 copies split against the prediction", found[0])

    def test_locational_sampled_where_one_piston_wins_passes_as_one_trace(self):
        case = bench("bench.locational")
        sweep = pm.plan_sweep(case, (0, 5, 0))
        diagonal = [c for c in sweep.copies if c.hash_class.index in pm.DIAGONAL]
        self.assertEqual({pm.predict_locational(c.reference) for c in diagonal}, {"west"})
        texts = box(case, {(1, 1, 0): "minecraft:piston_head[facing=east,short=false,"
                                      "type=normal]"})
        trace = {"events": [], "samples": {},
                 "snapshots": {"after": pm._snapshot(snapshot(texts, 12))}}
        digest = pm.trace_digest(trace)
        observed = [pm.Observed(1, 1, c.label, c.reference, outcome(digest))
                    for c in diagonal]
        judgment = pm.verdict_of(case, observed, {digest: trace})
        self.assertEqual(judgment.verdict, "pass")
        self.assertEqual(pm.locational_faults(judgment, observed), [])
        self.assertEqual(pm.expectation_faults(judgment), ([], []))
        forced = judgment._replace(verdict="varies")
        self.assertIn("make it pass", pm.locational_faults(forced, observed)[0])

    def test_the_prediction_is_the_wire_sets_order(self):
        for reference in ((0, 5, 0), (17, 5, 999), (-40, 5, 12345)):
            order = sc.wire_set_order(*(c + 1 for c in reference))
            east = order.index("east") < min(order.index("north"), order.index("west"))
            self.assertEqual(pm.predict_locational(reference), "east" if east else "west")
        # At a seam north and west of the dust fall in buckets apart, and
        # east can stand between them, so each half of the rule decides: an
        # east piston needs the east update before both.
        size = bench("bench.locational").size
        for reference, order in (((-1147, 5, 0), "up west self south east down north"),
                                 ((-1132, 5, 0), "self north south east down up west")):
            with self.subTest(reference=reference):
                self.assertFalse(sc.hash_class(reference, size).interior)
                self.assertEqual(" ".join(sc.wire_set_order(*(c + 1 for c in reference))),
                                 order)
                self.assertEqual(pm.predict_locational(reference), "west")

    def test_the_calibration_and_the_reach(self):
        ready = {"without_player": {"16": True, "256": True, "4096": True},
                 "with_player": {str(d): True for d in pm.PLAYER_DISTANCES}}
        self.assertEqual(pm.supported_reach(ready), "none")
        lonely = dict(ready, without_player={"16": False, "256": False, "4096": False})
        self.assertEqual(pm.supported_reach(lonely), "anywhere")
        near = dict(lonely, with_player={str(d): d <= 4 for d in pm.PLAYER_DISTANCES})
        self.assertEqual(pm.supported_reach(near), 4)
        dead = dict(lonely, with_player={str(d): False for d in pm.PLAYER_DISTANCES})
        self.assertIsNone(pm.supported_reach(dead))
        for table, reach, ok in ((ready, "none", True), (ready, "anywhere", True),
                                 (ready, 3, True), (lonely, "none", False),
                                 (lonely, "anywhere", True), (lonely, 16, True),
                                 (near, "anywhere", False), (near, 4, True),
                                 (near, 5, False), (near, 8, False), (dead, 0, False),
                                 (ready, None, False)):
            with self.subTest(table=table, reach=reach):
                self.assertEqual(pm.calibration_faults(table, reach) == [], ok)
        self.assertIn("--calibrate", pm.calibration_faults(near, "none")[0])

    def test_calibration_results_make_the_table(self):
        alone, near = pm.calibration_cases()
        self.assertEqual(alone.players, [])
        self.assertEqual([len(c["chunks"]) for c in alone.clusters], [4, 4, 4])
        self.assertEqual(len(near.players), 1)
        result_alone = {"clusters": [{"label": "d16", "ready_tick": 4, "ready_seconds": 0.5},
                                     {"label": "d256", "ready_tick": None},
                                     {"label": "d4096", "ready_tick": None}]}
        result_near = {"clusters": [{"label": f"d{d}", "ready_tick": 3}
                                    for d in pm.PLAYER_DISTANCES]}
        table = pm.calibration_table(result_alone, result_near)
        self.assertEqual(table["without_player"], {"16": True, "256": False, "4096": False})
        self.assertEqual(pm.supported_reach(table), "anywhere")

    def test_the_environment_a_test_ran_in(self):
        rules = {rule: str(value).lower() for rule, value in gh.BENCH_RULES.items()}
        environment = {"rules": rules, "clock": 6000, "raining": False,
                       "thundering": False}
        result = {"id": "m0", "run": 1, "mode": "copies", "dimension": "minecraft:overworld",
                  "environment": environment}
        self.assertEqual(gh.BENCH_CLOCK, 6000)
        self.assertEqual(pm.environment_faults(result), [])
        self.assertEqual(pm.environment_faults(dict(result, mode="calibrate")), [])
        self.assertEqual(pm.environment_faults(dict(result, mode="sweep", environment=None)),
                         [])

        def without(key):
            return {k: v for k, v in environment.items() if k != key}

        for edit, words in (
                ({"dimension": "minecraft:the_nether"}, "the_nether"),
                ({"environment": dict(environment, rules=dict(rules, **{
                    "minecraft:random_tick_speed": "3"}))}, "random_tick_speed"),
                ({"environment": dict(environment, raining=True)}, "raining stood at True"),
                ({"environment": dict(environment, thundering=True)}, "thundering"),
                ({"environment": dict(environment, clock=13000)}, "clock stood at 13000"),
                # What the driver left out is no value, never the bench's.
                ({"environment": without("clock")}, "clock stood at None"),
                ({"environment": without("raining")}, "raining stood at None"),
                ({"environment": without("thundering")}, "thundering stood at None"),
                ({"environment": without("rules")}, "records no game rules"),
                ({"environment": {"error": "IllegalStateException"}}, "did not read"),
                ({"environment": None}, "records no environment")):
            with self.subTest(edit=edit):
                found = pm.environment_faults(dict(result, **edit))
                self.assertEqual(len(found), 1, found)
                self.assertIn(words, found[0])

    def records(self, verdict="pass", trace="t"):
        judgment = pm.judge(self.case, [(1, 1, {"copies": [lamp_line_copy(self.case)]})])
        record = pm.case_record(judgment)
        record["verdict"] = verdict
        record["trace"] = trace * 64
        return record

    def test_a_same_game_case_whose_verdict_moved(self):
        committed = {"game": "26.3", "cases": [self.records()]}
        moved = self.records(trace="u")
        found = pm.same_case_faults([moved], committed, "26.3")
        self.assertEqual(len(found), 1)
        self.assertIn("--replace bench.lamp_line:south:toggle", found[0])
        allowed = {("bench.lamp_line", "south", False, "toggle")}
        self.assertEqual(pm.same_case_faults([moved], committed, "26.3", allowed), [])
        self.assertEqual(pm.same_case_faults([moved], committed, "26.4.1"), [])
        self.assertEqual(pm.same_case_faults([self.records()], committed, "26.3"), [])
        self.assertEqual(pm._parse_replace(["bench.lamp_line:south:toggle",
                                            "a.b:west:mirrored:rest"]),
                         {("bench.lamp_line", "south", False, "toggle"),
                          ("a.b", "west", True, "rest")})
        for bad in ("bench.lamp_line:toggle", "a:up:s", "a:west:left:s"):
            with self.assertRaises(NBTError):
                pm._parse_replace([bad])

    def chance_cases(self):
        """Cases judged on their assertions alone: a daylight detector,
        which reads the sky on the game time's beat, so where that falls
        is chance (the layout alone, as ``deterministic_required`` reads
        it); and a growth, whose random ticks draw on the level's random."""
        detector = SimpleNamespace(
            layout=pm._layout((3, 2, 3), {(1, 1, 1): "minecraft:daylight_detector"}, DV),
            scenario=Scenario("rest", (Wake(),)))
        grown = pm.compile_layout_cases(
            "stub.grown", "stubs", pm._layout((3, 2, 3), {}, DV),
            (Scenario("grow", (Wake(), Grow((0, 1, 0), (2, 1, 2), 40))),),
            frames=(("south", False),))[0]
        for case in (detector, grown):
            self.assertFalse(pm.deterministic_required(case))
        return detector, grown

    def test_gate_five_holds_a_trace_only_where_a_case_must_leave_one(self):
        """A case judged on its assertions alone records a trace where its
        copies happened to agree and None where they did not, so its trace
        moving is chance: a committed record with a trace against a rerun
        with none, and the other way, is no fault, while either with its
        verdict changed is one. A case that must leave one trace and leaves
        another is a fault, as it always was, and so is a trace moving
        where no case is given."""
        must = self.case
        self.assertTrue(pm.deterministic_required(must))

        def record(verdict="pass", trace="t"):
            found = self.records(verdict=verdict)
            found["trace"] = None if trace is None else trace * 64
            return found

        for chance, (before, after) in itertools.product(
                self.chance_cases(), (("t", None), (None, "t"), ("t", "u"))):
            committed = {"game": "26.3", "cases": [record(trace=before)]}
            with self.subTest(chance=chance.scenario.name, before=before, after=after):
                self.assertEqual(pm.same_case_faults([record(trace=after)], committed, "26.3",
                                                     cases=[chance]), [])
                moved = pm.same_case_faults([record("fail", trace=after)], committed,
                                            "26.3", cases=[chance])
                self.assertEqual(len(moved), 1)
                self.assertIn("pass with trace", moved[0])
                self.assertIn("this run's fail", moved[0])
                self.assertEqual(len(pm.same_case_faults([record(trace=after)], committed,
                                                         "26.3", cases=[must])), 1)
                self.assertEqual(len(pm.same_case_faults([record(trace=after)], committed,
                                                         "26.3")), 1)
        committed = {"game": "26.3", "cases": [record()]}
        self.assertEqual(pm.same_case_faults([record()], committed, "26.3", cases=[must]), [])
        with self.assertRaises(ValueError):
            pm.same_case_faults([record()], committed, "26.3", cases=[])

    def test_gate_five_still_holds_a_trace_judged_on_assertions_for_anything_else(self):
        """Only a detector's or a growth's trace is chance to gate 5
        (``trace_by_chance``; a painting's is held, which
        ``Group5FamilyTests`` checks): a case judged on its assertions alone for a
        dropped item -- as the locks' item frames and the parts' frame and
        plate rigs are for their entities, every one of which has always
        recorded one trace -- keeps its trace held, so a move there is
        refused unless ``--replace`` names it."""
        dropped = SimpleNamespace(layout=pm._layout((3, 2, 3), {}, DV),
                                  scenario=Scenario("d", (Wake(),
                                                          Drop((1, 1, 1), "minecraft:stone"))))
        self.assertFalse(pm.deterministic_required(dropped))
        self.assertFalse(pm.trace_by_chance(dropped))
        self.assertFalse(pm.trace_by_chance(self.case))
        for chance in self.chance_cases():
            self.assertTrue(pm.trace_by_chance(chance))
        # The detector read as the game loads it: no namespace is minecraft's.
        bare = SimpleNamespace(layout=pm._layout((3, 2, 3), {(1, 1, 1): "daylight_detector"},
                                                 DV),
                               scenario=Scenario("rest", (Wake(),)))
        self.assertTrue(pm.trace_by_chance(bare))
        committed = {"game": "26.3", "cases": [dict(self.records(), trace="t" * 64)]}
        for after in (None, "u" * 64):
            with self.subTest(after=after):
                moved = dict(self.records(), trace=after)
                self.assertEqual(len(pm.same_case_faults([moved], committed, "26.3",
                                                         cases=[dropped])), 1)

    def test_fixtures_of_two_games_or_two_drivers(self):
        other = dict(HEADER, bench="c" * 64)
        found = pm.driver_faults({"bench": HEADER, "parts": other})
        self.assertEqual(len(found), 1)
        self.assertIn("bench", found[0])
        self.assertIn("--all", found[0])
        newer = dict(HEADER, game="26.5", data_version=5200)
        self.assertEqual(len(pm.driver_faults({"a": HEADER, "b": newer})), 2)
        self.assertEqual(pm.driver_faults({"a": HEADER, "b": dict(HEADER)}), [])
        self.assertEqual(set(pm._HEADER_KEYS), {"game", "data_version", "features",
                                                "disabled", "bench", "protocol"})
        for key, value in (("game", "26.5"), ("data_version", 5200),
                           ("features", ["vanilla"]),
                           ("disabled", ["redstone_experiments"]),
                           ("bench", "c" * 64), ("protocol", 3)):
            with self.subTest(key=key):
                found = pm.driver_faults({"bench": HEADER, "parts": dict(HEADER, **{key: value})})
                self.assertEqual(len(found), 1)
                self.assertIn(f"disagree on {key}:", found[0])
        early = pm.prelaunch_faults({"parts": other}, "26.4.1", "b" * 64)
        self.assertEqual(len(early), 1)
        self.assertIn("--all", early[0])

    def test_a_committed_fixture_of_another_driver_refuses_before_the_launch(self):
        with tempfile.TemporaryDirectory() as scratch:
            fixtures = os.path.join(scratch, "machines")
            os.makedirs(fixtures)
            with open(os.path.join(fixtures, "parts.json"), "w", encoding="utf-8") as handle:
                json.dump(dict(HEADER, format=1, family="parts", cases=[], traces={}), handle)
            with mock.patch.object(pm, "read_version", lambda version: VERSION), \
                    mock.patch.object(pm.game_harness, "run", side_effect=AssertionError), \
                    mock.patch.object(pm, "FIXTURES", fixtures), \
                    mock.patch.object(pm, "PROVEN", os.path.join(scratch, "proven.py")), \
                    mock.patch.object(pm, "PLAYER_REACH", "none"), quiet() as out:
                self.assertEqual(pm.main(["--version", "26.4.1", "--family", "bench"]), 1)
            self.assertEqual(sorted(os.listdir(fixtures)), ["parts.json"])
            self.assertFalse(os.path.exists(os.path.join(scratch, "proven.py")))
        self.assertIn("rerun every family, --all", out.getvalue())

    def test_gate_six_is_a_note_in_a_run_that_vendors_nothing(self):
        """A committed case kept beside a rerun's, written by another
        driver: a run that would vendor refuses, gate 6 naming the two
        digests, and writes nothing; a development run, which writes nothing
        anyway, prints the same as a note and comes out 0, as it does what
        it finds before the launches."""
        data = shipped("bench.json")
        data["bench"] = "c" * 64
        data["cases"] = [shipped_case(data, "bench.observer_fires")]
        record = data["cases"][0]
        data["traces"] = {record["trace"]: data["traces"][record["trace"]]}
        for argv, code, said in ((("--quick",), 0, "note:"), ((), 1, "fault:")):
            with self.subTest(argv=argv), tempfile.TemporaryDirectory() as scratch:
                fixtures = os.path.join(scratch, "machines")
                os.makedirs(fixtures)
                path = os.path.join(fixtures, "bench.json")
                with open(path, "w", encoding="utf-8") as handle:
                    json.dump(data, handle)
                with open(path, "rb") as handle:
                    before = handle.read()
                with mock.patch.object(pm, "read_version", lambda version: VERSION), \
                        mock.patch.object(pm.game_harness, "run", FakeHarness()), \
                        mock.patch.object(pm, "FIXTURES", fixtures), \
                        mock.patch.object(pm, "PROVEN", os.path.join(scratch, "proven.py")), \
                        mock.patch.object(pm, "PLAYER_REACH", "none"), quiet() as out:
                    self.assertEqual(pm.main(["--version", "26.4.1", "--rule",
                                              "bench.observer_rest", *argv]), code)
                printed = out.getvalue()
                self.assertIn(f"{said} the fixtures disagree on bench: bench (committed) "
                              f"'{'c' * 64}'; bench (this run) '{pm.bench_digest()}'",
                              printed)
                with open(path, "rb") as handle:
                    self.assertEqual(handle.read(), before)
                self.assertFalse(os.path.exists(os.path.join(scratch, "proven.py")))
                if code == 0:
                    self.assertIn("a development run: nothing written", printed)

    def refused_through_main(self, case):
        with tempfile.TemporaryDirectory() as scratch, \
                mock.patch.object(pm, "read_version", lambda version: VERSION), \
                mock.patch.object(pm.game_harness, "run", side_effect=AssertionError), \
                mock.patch.object(pm, "rig_cases", lambda data_version=None: (case,)), \
                mock.patch.object(pm, "FIXTURES", os.path.join(scratch, "machines")), \
                mock.patch.object(pm, "PROVEN", os.path.join(scratch, "proven.py")), \
                quiet() as out:
            self.assertEqual(pm.main(["--version", "26.4.1", "--family", "parts"]), 1)
            self.assertEqual(os.listdir(scratch), [])
        return out.getvalue()

    def test_a_layout_of_another_data_version_is_refused_before_any_launch(self):
        case = box_case((3, 2, 3), family="parts", data_version=4903)
        printed = self.refused_through_main(case)
        self.assertIn("plan.test (south): its layout is at DataVersion 4903", printed)

    def test_the_bench_may_hold_a_piston(self):
        self.assertEqual(pm.runnable_faults(bench("bench.locational"), DV), [])
        self.assertEqual(pm.runnable_faults(self.case, DV), [])

    def test_a_plan_no_player_reaches_is_refused_before_any_launch(self):
        # 23 cells deep, a row of copies spans three rows of chunks, and a
        # player on either line beside it is a chunk from the middle one.
        case = box_case((3, 3, 23), family="parts")
        for reach, argv in ((None, ("--dry-run",)), (0, ())):
            with self.subTest(reach=reach), tempfile.TemporaryDirectory() as scratch, \
                    mock.patch.object(pm, "read_version", lambda version: VERSION), \
                    mock.patch.object(pm.game_harness, "run", side_effect=AssertionError), \
                    mock.patch.object(pm, "rig_cases", lambda data_version=None: (case,)), \
                    mock.patch.object(pm, "FIXTURES", os.path.join(scratch, "machines")), \
                    mock.patch.object(pm, "PROVEN", os.path.join(scratch, "proven.py")), \
                    mock.patch.object(pm, "PLAYER_REACH", reach), quiet() as out:
                self.assertEqual(pm.main(["--version", "26.4.1", "--family", "parts", *argv]),
                                 1)
                self.assertEqual(os.listdir(scratch), [])
                printed = out.getvalue()
                self.assertIn("refused: plan.test (south): a row of copies", printed)
                self.assertIn("refused before any launch", printed)
                self.assertEqual("--calibrate" in printed, reach is None)

    def test_a_new_games_first_run_builds_its_cases_at_its_data_version(self):
        """At a DataVersion no game's block entities were read at -- a new
        game's, before ``tools/probe_contents.py`` has read it -- every
        bench case holding no block entity builds at it, its pin, placed
        layout and test the ones it has at 26.4's, and a dry run of one
        plans, as a circuit holding none builds there. Every case holding a
        hopper is refused: the two ticker races' eight each and the cooldown
        pair's,
        each named, and a circuit's that builds at 26.4's, its refusal the
        circuit's own kept whole, faults and all. Since what the contents
        values say of a hopper they cannot store names only where one was
        read, each refusal names the probe to run first in this tool's own
        words, and so does each family's, before any launch, with the
        probe's command. A run that picks only a case holding none still
        composes its family's fixture, which the bench's hoppers keep from
        being built: a run that would vendor refuses that before any
        launch, naming the probe's command, and one that vendors nothing --
        a dry run, or a ``--quick`` run over the fake harness -- notes it
        with the command, runs what it picked and comes out 0."""
        newer = dict(VERSION, id="26.5", world_version=5200)
        self.assertNotIn(5200, contents_facts.PROBED_VERSIONS)
        self.assertNotIn(5200, contents_facts.ENTITY_VERSIONS)
        plain = {c.rule for c in SELF_TESTS
                 if not c.layout.block_entities and not c.layout.entities}
        holding = {c.rule for c in SELF_TESTS if c.layout.block_entities}
        # tools/bench_cases.py's cases come after the committed twelve; a
        # case of theirs holding a block entity or an entity is refused at
        # 5200 as the committed hoppers are, and held below by name too.
        added = {rule for rule, _, _ in
                 bench_cases.builds(5141, lambda rule, *a, **k: (rule, None, None))}
        self.assertEqual(sorted(holding - added),
                         ["bench.hopper_cooldown", "bench.hopper_cooldown_rest",
                          "bench.ticker_race", "bench.ticker_race_2"])
        entities = sorted({c.rule for c in SELF_TESTS
                           if c.layout.entities and not c.layout.block_entities})
        self.assertTrue(set(entities) <= added)
        self.assertEqual(sum(c.rule == "bench.ticker_race" for c in SELF_TESTS), 8)
        self.assertEqual(sum(c.rule == "bench.ticker_race_2" for c in SELF_TESTS), 8)
        cases = pm.self_tests(5200, rules=plain)
        self.assertEqual({case.layout.data_version for case in cases}, {5200})
        self.assertEqual([(c.pin, c.placed, c.id) for c in cases],
                         [(c.pin, c.placed, c.id) for c in SELF_TESTS if c.rule in plain])
        self.assertEqual(pm.runnable_faults(cases[0], 5200), [])
        with self.assertRaises(Refused) as caught:
            pm.self_tests(5200)
        refused = str(caught.exception)
        for words in ("bench.ticker_race in all eight frames",
                      "bench.ticker_race_2 in all eight frames",
                      "bench.hopper_cooldown facing south",
                      "bench.hopper_cooldown_rest facing south",
                      "hold block entities or entities",
                      "a hopper cannot be stored at DataVersion 5200",
                      "run tools/probe_contents.py with that game first"):
            self.assertIn(words, refused)
        for rule in sorted((holding | set(entities)) & added):
            self.assertIn(f"{rule} facing south", refused)
        for rule in sorted(plain & added):
            self.assertNotIn(f"{rule} facing south", refused)
        circuit = pm.compile_circuit_cases("stub.rule", "stubs", stub_circuit(),
                                           Scenario("s", (Wake(),)), expect="pass",
                                           data_version=5200)
        self.assertEqual({case.layout.data_version for case in circuit}, {5200})
        hopper = StubCircuit({(0, -1, 0): STONE, (0, 0, 0): HOPPER},
                             held={(0, 0, 0): Contents.hopper(cooldown=0)})

        def rigs(data_version=None):
            return pm.compile_circuit_cases("stub.hopper", "parts", hopper,
                                            Scenario("s", (Wake(),)), expect="pass",
                                            frames=(("south", False),),
                                            data_version=data_version)

        self.assertEqual([(case.layout.data_version, sorted(case.layout.block_entities))
                          for case in rigs()], [(DV, [(0, 1, 0)])])
        with self.assertRaises(Refused) as unstored:
            hopper.turned(Frame((0, 0, 0), "south")).to_schematic(5200)
        with self.assertRaises(Refused) as caught:
            rigs(5200)
        refused = str(caught.exception)
        self.assertTrue(refused.startswith(
            f"rule stub.hopper facing south: {unstored.exception}: "), refused)
        self.assertIn("a hopper cannot be stored at DataVersion 5200", refused)
        self.assertIn("run tools/probe_contents.py with that game first", refused)
        self.assertEqual(caught.exception.faults, unstored.exception.faults)
        uncomposed = "fixtures/machines/bench.json cannot be composed at DataVersion 5200"
        for argv, harness, wanted, said in (
                (("--rule", "bench.observer_rest", "--dry-run"), None, 0,
                 (f"note: {uncomposed}", "a dry run: nothing run, nothing written")),
                (("--rule", "bench.observer_rest", "--quick"), FakeHarness(), 0,
                 (f"note: {uncomposed}", "bench.observer_rest south rest: pass",
                  "a development run: nothing written")),
                (("--rule", "bench.observer_rest"), None, 1,
                 (f"refused: {uncomposed}",
                  "refused before any launch: nothing run, nothing written")),
                (("--family", "bench", "--dry-run"), None, 1,
                 ("refused: the bench's cases bench.ticker_race",)),
                (("--family", "parts", "--dry-run"), None, 1,
                 ("refused: rule stub.hopper facing south: ",))):
            launcher = harness or mock.Mock(side_effect=AssertionError)
            with self.subTest(argv=argv), tempfile.TemporaryDirectory() as scratch, \
                    mock.patch.object(pm, "read_version", lambda version: newer), \
                    mock.patch.object(pm.game_harness, "run", launcher), \
                    mock.patch.object(pm, "rig_cases", rigs), \
                    mock.patch.object(pm, "FIXTURES", os.path.join(scratch, "machines")), \
                    mock.patch.object(pm, "PROVEN", os.path.join(scratch, "proven.py")), \
                    mock.patch.object(pm, "PLAYER_REACH", "none"), quiet() as out:
                code = pm.main(["--version", "26.5", *argv])
                printed = out.getvalue()
                self.assertEqual(code, wanted, printed)
                self.assertEqual(os.listdir(scratch), [])
                for words in said:
                    self.assertIn(words, printed)
                self.assertIn("run tools/probe_contents.py with that game first", printed)
                self.assertIn("run python tools/probe_contents.py --version 26.5 --version "
                              "26.4.1 --version 26.4 --version 26.3 --version 26.2 first", printed)
                if wanted == 0:
                    self.assertNotIn("refused", printed)
                    self.assertNotIn("fault:", printed)
                self.assertEqual(bool(harness and harness.calls), harness is not None)

    def test_a_family_a_new_game_cannot_build_stands_as_committed(self):
        """A run that vendors nothing, at a DataVersion no game's block
        entities were read at, composes the table it would write from the
        bench's fixture as committed, the one family it cannot build, and
        writes nothing: the fixture is left byte for byte."""
        newer = dict(VERSION, id="26.5", world_version=5200)
        given = []
        real = pm.compose_proven

        def recording(families, header):
            given.append({family: data.get("game") for family, data in families.items()})
            return real(families, header)

        shipped_bench = committed(os.path.join(MACHINES, "bench.json"))
        with tempfile.TemporaryDirectory() as scratch:
            fixtures = os.path.join(scratch, "machines")
            os.makedirs(fixtures)
            path = os.path.join(fixtures, "bench.json")
            with open(path, "wb") as handle:
                handle.write(shipped_bench)
            with mock.patch.object(pm, "read_version", lambda version: newer), \
                    mock.patch.object(pm.game_harness, "run", FakeHarness()), \
                    mock.patch.object(pm, "compose_proven", recording), \
                    mock.patch.object(pm, "FIXTURES", fixtures), \
                    mock.patch.object(pm, "PROVEN", os.path.join(scratch, "proven.py")), \
                    mock.patch.object(pm, "PLAYER_REACH", "none"), quiet() as out:
                code = pm.main(["--version", "26.5", "--rule", "bench.observer_rest",
                                "--quick"])
            printed = out.getvalue()
            self.assertEqual(code, 0, printed)
            self.assertIn("note: fixtures/machines/bench.json cannot be composed at "
                          "DataVersion 5200", printed)
            self.assertEqual(given, [{"bench": "26.4.1"}])
            self.assertEqual((os.listdir(scratch), os.listdir(fixtures)),
                             (["machines"], ["bench.json"]))
            with open(path, "rb") as handle:
                self.assertTrue(handle.read() == shipped_bench, "bench.json was rewritten")

    def test_the_canned_copies_stand_as_planned(self):
        """Gates 1 and 2 over the canned run as it came: each test ran in
        the overworld under the bench's rules, clock and weather, and each
        copy hashed and ordered its wire set where the model says, at the
        class its label names, its box placed as the layout holds it."""
        expected = pm.placement_expectation(self.case)
        for result in canned_results():
            self.assertEqual(pm.environment_faults(result), [])
            for copy in result["copies"]:
                with self.subTest(run=result["run"], copy=copy["label"]):
                    self.assertEqual(pm.placement_faults(self.case, copy, expected), [])

    def test_a_canned_copy_edited_is_refused_by_gate_two(self):
        """Each canned copy with its hash off by one, its wire set's order
        permuted, its label another class's, or one cell of its ``_placed``
        snapshot changed -- the lamp made granite -- is refused, by that
        alone."""
        width, _, length = pm._structure_size(self.case)
        lamp = 2 * width * length + 3 * width + 6     # layout cell (5, 1, 2)

        def granite(copy):
            placed = copy["snapshots"]["_placed"]
            placed["palette"].append("minecraft:granite")
            placed["cells"][lamp] = len(placed["palette"]) - 1

        for result in canned_results():
            for copy in result["copies"]:
                other = "c001" if copy["label"] == "c000" else "c254"
                for name, edit, words in (
                        ("hash", lambda c: c.update(hash=c["hash"] + 1), "hashed"),
                        ("set order", lambda c: c["set_order"].reverse(), "wire set"),
                        ("label", lambda c: c.update(label=other), f"planned as {other}"),
                        ("placed", granite, "placed minecraft:granite at (5, 1, 2), where "
                                            "the layout holds minecraft:redstone_lamp[lit=false]")):
                    with self.subTest(name, run=result["run"], copy=copy["label"]):
                        edited = json.loads(json.dumps(copy))
                        edit(edited)
                        found = pm.placement_faults(self.case, edited)
                        self.assertEqual(len(found), 1, found)
                        self.assertIn(words, found[0])
                        self.assertIn(f"copy {edited['label']}", found[0])

    def test_gate_two_reads_each_cases_layout_once_however_many_copies(self):
        """A case hands out a copy of its layout at each read, so a run reads
        each case's once for gate 2 and hands that one to every copy:
        ``run_launches`` reads as many layouts over a lamp line's sixteen
        classes three times over, and the ticker race three times, as over
        one copy of each, and the layout gate 2 was handed holds, after it
        judged every copy, what its case's does -- the race's hoppers, items
        and all."""
        cases = [bench("bench.lamp_line"), bench("bench.ticker_race")]
        real_layout, real_gate = sc.Case.layout, pm.placement_faults

        def run(classes, repeats):
            plans = [pm.plan_launch(cases, 1, repeats=repeats, reach="none",
                                    classes=classes, seams=0)]
            # The fake driver reads the layouts it answers from: it answers
            # first, so only the run's own reads are counted.
            answer = FakeHarness()(plans[0][0], "26.4.1", repeat=repeats)
            reads, handed = [], {}

            def counted(case):
                reads.append(case.rule)
                return real_layout.fget(case)

            def gate(case, copy, expected=None, **given):
                handed.setdefault(case.rule, []).append(given.get("layout"))
                return real_gate(case, copy, expected, **given)

            with mock.patch.object(pm.game_harness, "run", lambda *a, **k: answer), \
                    mock.patch.object(sc.Case, "layout", property(counted)), \
                    mock.patch.object(pm, "placement_faults", gate), quiet():
                ran = pm.run_launches(cases, SimpleNamespace(version="26.4.1"), VERSION,
                                      "none", launches=1, repeats=repeats,
                                      classes=classes, seams=0, keep=False, plans=plans)
            self.assertEqual(ran["faults"], [])
            return ([ran["planned"][case.id] for case in cases],
                    {case.rule: reads.count(case.rule) for case in cases}, handed)

        one, one_read, _ = run(frozenset({0}), 1)
        copies, read, handed = run(frozenset(range(0, 256, 16)), 3)
        self.assertEqual((one, copies), ([1, 1], [48, 3]))
        self.assertEqual(read, one_read)
        for case, count in zip(cases, copies):
            with self.subTest(case.rule):
                layouts = handed[case.rule]
                self.assertEqual(len(layouts), count)
                self.assertEqual(len({id(layout) for layout in layouts}), 1)
                self.assertIsNotNone(layouts[0])
                self.assertEqual(sc._content(layouts[0]), sc._content(case.layout))


class ChanceGroupTests(unittest.TestCase):
    """A failing record whose case's trace is chance keeps a bounded sample
    of its groups (``probe_machines.recorded_groups``). GourdFarm's twin is
    why. Its stem fruits on a random tick, so 2,720 copies a frame split
    into 673 to 809 traces, each failing at ``cut0_0``. Kept whole, the
    probe wrote ``gourds.json`` at 72.6 MB, 65.2 MB of it those traces
    (G-gourds, 2026-12-01). These copies are built here, a growth that
    fails in a trace of its own in every copy, and nothing here reads the
    vendored file."""

    #: The size no family fixture reaches: GitHub warns at 50 MB, and the
    #: largest family before the farms was ``clocks.json``, 1.74 MB. It was
    #: 5,000,000 until the later track's group 6, whose ``adders.json``
    #: came out at 6,479,836 bytes: 16 records, each with the one trace a
    #: deterministic case keeps -- none of them chance -- and each trace
    #: its five lamps read at rest and after every step of the calculator's
    #: 256-step Gray walk, 1,285 reads, beside three whole snapshots of its
    #: box. The bound still sits far under 72.6 MB, the
    #: size a record that kept every chance trace made.
    FIXTURE_BOUND = 8_000_000

    def setUp(self):
        self.grown = pm.compile_layout_cases(
            "stub.grown", "stubs", pm._layout((3, 2, 3), {}, DV),
            (Scenario("grow", (Wake(), Grow((0, 1, 0), (2, 1, 2), 40))),),
            frames=(("south", False),))[0]
        self.assertTrue(pm.trace_by_chance(self.grown))

    def observed(self, case, count, *, failures=3):
        """``count`` copies of ``case``, each failing ``failures`` times in
        a trace of its own and each measuring ``grown`` at its index; and
        the traces by digest."""
        sweep = pm.plan_sweep(case, (0, 5 + case.reference[1], 0))
        references = [copy.reference for copy in sweep.copies
                      if copy.hash_class.interior][:count]
        self.assertEqual(len(references), count)
        found, traces = [], {}
        for index, reference in enumerate(references):
            digest = f"{index + 1:064x}"
            traces[digest] = {"events": [{"tick": index}], "samples": [],
                              "snapshots": {}}
            failed = tuple(pm.Failure(case.local.name, f"grown{index}_{n}", (0, 1, 0),
                                      "minecraft:stone", "minecraft:air", 40 + n,
                                      "assertion")
                           for n in range(failures))
            outcome = pm.Outcome(digest, False, failed, {"grown": index}, 0,
                                 frozenset(), frozenset())
            found.append(pm.Observed(1, 1, f"c{index:03d}", reference, outcome))
        return found, traces

    def test_a_chance_failure_past_the_bound_keeps_the_groups_its_failures_name(self):
        """Fifteen copies, fifteen traces, three failures each: the eight
        failures listed are the first three copies', so the record keeps
        those three groups and names ``groups_met`` 15. The fixture
        composed holds those three traces and no other. What the record
        says of every copy is still every copy's: none held, the measure's
        spread 0 to 14 and the classes the fifteen stood at. The family
        reader reads it back."""
        observed, traces = self.observed(self.grown, pm.CHANCE_GROUPS + 5)
        judgment = pm.verdict_of(self.grown, observed, traces)
        self.assertEqual((judgment.verdict, len(judgment.groups)), ("fail", 15))
        kept, met = pm.recorded_groups(judgment)
        firsts = [f"{n:064x}" for n in (1, 2, 3)]
        self.assertEqual(([group.trace for group in kept], met), (firsts, 15))
        self.assertEqual(judgment.failure_traces, tuple(firsts))
        record = pm.case_record(judgment)
        self.assertEqual([group["trace"] for group in record["groups"]], firsts)
        self.assertEqual(record["groups_met"], 15)
        self.assertEqual((record["held"], record["runs"]["copies"], len(record["failures"])),
                         (0, 15, 8))
        self.assertEqual(record["spread"]["grown"], [0, 14])
        self.assertEqual(set(record["classes"]),
                         {c for g in judgment.groups for c in g.classes})
        data = json.loads(pm.compose_family("stubs", HEADER, [judgment]))
        self.assertEqual(sorted(data["traces"]), firsts)
        read, = sc.fixture_cases(data, source="a composed stub")
        self.assertEqual((read.verdict, read.held, read.copies), ("fail", 0, 15))

    def test_at_the_bound_or_where_the_trace_is_no_chance_every_group_is_kept(self):
        """Ten traces of a growth are kept whole, as every chance record
        committed before the farms was (DaylightClock's twin at ``dusk``
        split ten ways at most), and so are fifteen of a case that must
        leave one trace, whose groups are sites, not chance."""
        observed, traces = self.observed(self.grown, pm.CHANCE_GROUPS)
        record = pm.case_record(pm.verdict_of(self.grown, observed, traces))
        self.assertEqual(len(record["groups"]), pm.CHANCE_GROUPS)
        self.assertNotIn("groups_met", record)
        must = box_case((3, 2, 3), dust=False, steps=(Wake(),), family="stubs")
        self.assertFalse(pm.trace_by_chance(must))
        observed, traces = self.observed(must, 15)
        record = pm.case_record(pm.verdict_of(must, observed, traces))
        self.assertEqual(len(record["groups"]), 15)
        self.assertNotIn("groups_met", record)

    def test_a_pass_keeps_no_group_and_names_none_met(self):
        observed, traces = self.observed(self.grown, 15, failures=0)
        observed = [o._replace(outcome=o.outcome._replace(held=True)) for o in observed]
        judgment = pm.verdict_of(self.grown, observed, traces)
        self.assertEqual(judgment.verdict, "pass")
        self.assertEqual(pm.recorded_groups(judgment), ((), None))
        record = pm.case_record(judgment)
        self.assertEqual((record["groups"], record.get("groups_met")), (None, None))

    def test_the_reader_refuses_a_groups_met_that_says_nothing_or_too_much(self):
        """``groups_met`` names how many groups a failure split into where
        it keeps fewer. The reader refuses it on a pass, where it keeps as
        many as it met or more, and where the groups kept and one copy for
        each left out are more copies than ran."""
        observed, traces = self.observed(self.grown, 15)
        data = json.loads(pm.compose_family(
            "stubs", HEADER, [pm.verdict_of(self.grown, observed, traces)]))
        record = data["cases"][0]
        for change, words in (({"groups_met": 3}, "written only where it keeps fewer"),
                              ({"groups_met": 14.5}, "groups_met is a whole number"),
                              ({"groups_met": 20}, "more than its 15 copies"),
                              ({"verdict": "pass", "held": 15, "failures": None},
                               "only a failure keeps fewer groups")):
            with self.subTest(change=change):
                broken = dict(data, cases=[dict(record, **change)])
                with self.assertRaises(NBTError) as raised:
                    sc.fixture_cases(broken, source="a stub")
                self.assertIn(words, str(raised.exception))

    def test_a_development_run_names_what_it_would_write_and_how_big(self):
        printed = io.StringIO()
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "stubs.json")
            with mock.patch("sys.stdout", printed):
                self.assertEqual(pm.conclude([(path, "x" * 1234 + "\n")], [], [],
                                             vendor=False), 0)
            self.assertFalse(os.path.exists(path))
        self.assertIn("a development run: nothing written (1 files would change)",
                      printed.getvalue())
        self.assertIn(": 1,235 bytes", printed.getvalue())

    def test_no_family_fixture_is_past_the_bound(self):
        """Every family fixture under ``fixtures/machines/`` is under
        :attr:`FIXTURE_BOUND`. A record that kept every chance trace of a
        twin made one 72.6 MB."""
        directory = os.path.join(_ROOT, "fixtures", "machines")
        sizes = {name: os.path.getsize(os.path.join(directory, name))
                 for name in sorted(os.listdir(directory)) if name.endswith(".json")}
        self.assertIn("clocks.json", sizes)
        over = {name: size for name, size in sizes.items() if size >= self.FIXTURE_BOUND}
        self.assertEqual(over, {}, "rerun the family past the bound: "
                         "python tools/probe_machines.py --version 26.4.1 --family F")


class RaceTests(unittest.TestCase):
    """``bench.ticker_race``: two locked hoppers that unlock in one tick,
    racing to push into the one free slot of a third. A structure makes the
    block entities it carries in ``(y, x, z)`` order of the turned layout
    (``StructureTemplate.buildInfoList``, javap 26.3), so which pushes first
    follows from the frame: the stone hopper facing south, west, north
    mirrored and east mirrored, the dirt hopper in the other four.

    In every frame the two side hoppers stand apart along one axis alone, x
    facing south or north and z facing west or east, so the race tells the
    order along that axis from its reverse and no more: every order that
    takes each axis ascending -- ``(y, z, x)`` as much as ``(y, x, z)`` --
    names the same winner in all eight frames, and that x comes before z
    is the bytecode's alone. The table below is held to the prediction,
    never to a run."""

    RACES = [case for case in SELF_TESTS if case.rule == "bench.ticker_race"]

    def test_the_prediction_is_the_turned_layouts_order(self):
        """In every frame the race is the layout its gate reads: a middle
        hopper facing down whose first four slots hold cobblestone, and two
        hoppers pushing into it, each holding one stack and standing locked,
        ``enabled=false``, beside a lever that is on -- what keeps the race
        at rest through its wake until the levers are pulled -- each hopper
        written at the ``TransferCooldown`` 0 an idle hopper keeps; and the
        side first in ``(y, x, z)`` order holds the item the prediction
        names."""
        self.assertEqual([(c.facing, c.mirrored) for c in self.RACES], list(FRAMES))
        self.assertEqual({(c.facing, c.mirrored): pm.predict_ticker(c) for c in self.RACES}, {
            ("south", False): STONE, ("west", False): STONE, ("north", False): DIRT,
            ("east", False): DIRT, ("south", True): DIRT, ("west", True): DIRT,
            ("north", True): STONE, ("east", True): STONE})
        for case in self.RACES:
            with self.subTest(frame=(case.facing, case.mirrored)):
                middle, sides = pm._race_hoppers(case)
                held = {cell: Contents.read(data, DV)
                        for cell, data in case.layout.block_entities.items()}
                # Every hopper written at TransferCooldown 0, what an idle
                # hopper keeps once the game has ticked it.
                self.assertEqual({cell: value.cooldown for cell, value in held.items()},
                                 dict.fromkeys(held, 0))
                self.assertEqual(sorted(held), sorted([middle, *sides]))
                self.assertEqual([(slot, stack.item, stack.count)
                                  for slot, stack in held[middle].items],
                                 [(slot, "minecraft:cobblestone", 64) for slot in range(4)])
                for side in sides:
                    beyond = tuple(2 * s - m for s, m in zip(side, middle))
                    locked = case.layout.get_block(*side).canonical()
                    lever = case.layout.get_block(*beyond).canonical()
                    self.assertEqual(len(held[side].items), 1, side)
                    self.assertEqual(locked.properties.get("enabled"), "false", side)
                    self.assertEqual((lever.name, lever.properties.get("powered")),
                                     ("minecraft:lever", "true"), beyond)
                first = min(sides, key=lambda cell: (cell[1], cell[0], cell[2]))
                self.assertEqual(sides[0], first)
                self.assertEqual(held[first].items[0][1].item, pm.predict_ticker(case))

    def test_the_winner_is_what_the_middle_hopper_holds_in_its_last_slot(self):
        case = bench("bench.ticker_race", "north", True)
        for winner in (STONE, DIRT, None):
            with self.subTest(winner=winner):
                trace = pm.normalize(race_copy(case, interior_reference(case), winner))
                self.assertEqual(pm.ticker_winner(trace, case), winner)
        trace = pm.normalize(race_copy(case, interior_reference(case), STONE))
        del trace["snapshots"]["after"]
        self.assertIsNone(pm.ticker_winner(trace, case))
        with self.assertRaises(NBTError):
            pm.predict_ticker(bench("bench.lamp_line"))

    def test_the_race_stands_at_rest_through_its_wake_block_entities_and_all(self):
        """Before its levers are pulled the race is at rest, block entities
        and all, which its ``Unchanged`` after the wake holds: a copy whose
        side hopper's block entity moved in the wake -- set on a cooldown of
        8, or its stone pushed on -- fails there, naming the hopper, though
        every state stood still. The words are this code's own."""
        case = bench("bench.ticker_race")
        _, sides = pm._race_hoppers(case)
        self.assertTrue(pm.evaluate(case, race_copy(case, interior_reference(case),
                                                    STONE)).held)
        key = ",".join(str(c) for c in sides[0])
        for name, change in (("cooled", lambda tag: tag.update(TransferCooldown=TagInt(8))),
                             ("emptied", lambda tag: tag["Items"].clear())):
            with self.subTest(name):
                copy = race_copy(case, interior_reference(case), STONE)
                shot = copy["snapshots"]["_unchanged_2"]
                was = shot["block_entities"][key]
                tag = parse_snbt(was)
                change(tag)
                shot["block_entities"][key] = to_snbt(tag)
                found = pm.evaluate(case, copy)
                self.assertFalse(found.held)
                self.assertEqual(len(found.failures), 1, found.failures)
                record = pm.failure_record(found.failures[0], 1, 1, "c000")
                self.assertEqual(record["expect"],
                                 "expect #2 asked every cell as snapshot rest held it")
                self.assertEqual(record["observed"],
                                 f"a block entity {to_snbt(tag)} at {sides[0]}, where it "
                                 f"held a block entity {was}")

    def judged(self, case, winners):
        judging = pm._Judge(case)
        for number, winner in enumerate(winners):
            judging.add(1 + number // 5, 1 + number % 5,
                        race_copy(case, interior_reference(case, number), winner))
        return judging.judgment(), judging.observed

    def test_ticker_faults_hold_every_copy_to_its_frames_winner(self):
        """A frame whose copies all took the predicted item passes the gate;
        a copy that took another, or nothing, is named, the frame's split
        verdict besides -- said here alone, as gate 3's verdict check leaves
        the race to this gate -- and past four wrong copies the rest are
        counted."""
        case = bench("bench.ticker_race", "west")
        judgment, observed = self.judged(case, [STONE] * 3)
        self.assertEqual(judgment.verdict, "pass")
        self.assertEqual(pm.ticker_faults(judgment, observed), [])
        judgment, observed = self.judged(case, [STONE, DIRT, None])
        self.assertEqual(judgment.verdict, "varies")
        self.assertEqual(pm.expectation_faults(judgment), ([], []))
        found = pm.ticker_faults(judgment, observed)
        labels = [o.label for o in observed]
        self.assertEqual(found, [
            "bench.ticker_race (west): the game's verdict is varies, and the race passes "
            "in every frame, its copies one trace",
            f"bench.ticker_race (west), copy {labels[1]} of 1.2: the middle hopper took "
            f"minecraft:dirt, and template order puts the stone hopper first",
            f"bench.ticker_race (west), copy {labels[2]} of 1.3: the middle hopper took "
            f"nothing, and template order puts the stone hopper first"])
        judgment, observed = self.judged(case, [DIRT] * 6)
        found = pm.ticker_faults(judgment, observed)
        self.assertEqual(len(found), 5)
        self.assertEqual(found[-1], "bench.ticker_race (west): 6 copies in all took another "
                                    "item than template order puts first, the first four "
                                    "named above")
        self.assertEqual(pm.expectation_faults(judgment), ([], []))

    RACES_2 = [case for case in SELF_TESTS if case.rule == "bench.ticker_race_2"]

    def test_the_second_race_tells_x_before_z_in_four_frames(self):
        """``bench.ticker_race_2`` compiles in all eight frames; in each its
        two side hoppers stand apart along x and along z both, so sorting
        them by ``(y, x, z)`` and by ``(y, z, x)`` -- each written out here
        -- names different items in exactly four frames, and the prediction
        is the first of those sorts in every frame: stone facing south,
        west, west mirrored and north mirrored, dirt in the other four. The
        layout is ticker-ordered, which the bench alone runs, and stands at
        rest through its wake as the first race does."""
        self.assertEqual([(c.facing, c.mirrored) for c in self.RACES_2], list(FRAMES))
        differ = []
        for case in self.RACES_2:
            frame = (case.facing, case.mirrored)
            with self.subTest(frame=frame):
                middle, sides = pm._race_hoppers(case)
                a, b = sides
                self.assertNotEqual(a[0], b[0])
                self.assertNotEqual(a[2], b[2])
                held = {cell: Contents.read(case.layout.block_entities[cell], DV)
                        .items[0][1].item for cell in sides}
                by_x = held[min(sides, key=lambda c: (c[1], c[0], c[2]))]
                by_z = held[min(sides, key=lambda c: (c[1], c[2], c[0]))]
                self.assertEqual(pm.predict_ticker(case), by_x)
                if by_x != by_z:
                    differ.append(frame)
                self.assertIsNotNone(sc.ticker_ordered(case.layout))
                self.assertEqual(pm.runnable_faults(case, DV), [])
                self.assertTrue(pm.evaluate(case, race_copy(case, interior_reference(case),
                                                            by_x)).held)
        self.assertEqual(len(differ), 4, differ)
        self.assertEqual({(c.facing, c.mirrored): pm.predict_ticker(c) for c in self.RACES_2}, {
            ("south", False): STONE, ("west", False): STONE, ("west", True): STONE,
            ("north", True): STONE, ("north", False): DIRT, ("east", False): DIRT,
            ("south", True): DIRT, ("east", True): DIRT})

    def test_the_second_races_scenario_step_for_step(self):
        """The box at rest through its wake, block entities and all, then
        the lever by the stone hopper used before the one by the dirt
        hopper, and the box four ticks later; facing south unmirrored the
        compiled case's steps are these, in these cells."""
        written = Scenario("race", (
            Snapshot("rest"), Wake(), Unchanged("rest", block_entities=True),
            Use((0, 1, 2)), Use((2, 1, 0)), Wait(4), Snapshot("after")))
        self.assertEqual(pm.ticker_race_2(), written)
        self.assertEqual(pm.ticker_race_2().steps, written.steps)
        south = next(c for c in self.RACES_2 if (c.facing, c.mirrored) == ("south", False))
        self.assertEqual(south.scenario.steps, written.steps)

    def test_ticker_faults_hold_the_second_race_as_the_first(self):
        """A frame of ``bench.ticker_race_2`` whose copies took the
        predicted item passes the gate; one whose copy took the item
        ``(y, z, x)`` would name is a fault, in the first race's words, and
        gate 3's verdict check leaves both races to this gate."""
        case = next(c for c in self.RACES_2 if (c.facing, c.mirrored) == ("south", False))
        judgment, observed = self.judged(case, [STONE] * 3)
        self.assertEqual(pm.ticker_faults(judgment, observed), [])
        judgment, observed = self.judged(case, [STONE, DIRT, STONE])
        self.assertEqual(judgment.verdict, "varies")
        self.assertEqual(pm.expectation_faults(judgment), ([], []))
        found = pm.ticker_faults(judgment, observed)
        self.assertEqual(found[1], f"bench.ticker_race_2 (south), copy {observed[1].label} "
                                   f"of 1.2: the middle hopper took minecraft:dirt, and "
                                   f"template order puts the stone hopper first")



class ClearOrderTests(unittest.TestCase):
    """``bench.clear_order``: a sticky piston pulls a slime block and the
    two granites on it, and the cells they leave are cleared in the order
    of its ``moveBlocks`` map; two observers watch the granites' cells, and
    the piston behind the one updated first takes the cell between the
    two. The 256 interior classes are counted here from ``scenario.bucket``,
    never from the predictor; the gate's words are this code's own."""

    CASE = bench("bench.clear_order")

    @staticmethod
    def reference(index):
        """A reference of interior class ``index``: the cell ``(x, 0, 0)``
        hashes to ``x``, and 4096 more keeps every cell of the layout from
        carrying out of the low sixteen bits."""
        low, high = index % 16, index // 16
        return (low + 4096 + (high << 16), 0, 0)

    def test_the_layout_and_its_scenario(self):
        """South alone, expecting ``varies``, positional; its two granites
        on the slime, each watched by an observer facing west, a piston
        behind each, facing down and north, into the one cell between them;
        the sticky piston written extended and on; and its scenario samples
        that cell every tick from the wake, pulls the lever and snapshots
        the box twelve ticks later."""
        cases = [c for c in SELF_TESTS if c.rule == "bench.clear_order"]
        self.assertEqual([(c.facing, c.mirrored, c.expect) for c in cases],
                         [("south", False, "varies")])
        case = cases[0]
        self.assertTrue(case.positional)
        self.assertEqual(case.reference, (0, 0, 0))
        cells = sc.layout_cells(case.layout)
        named = {cell: cells[cell].canonical().name for cell in (
            (0, 3, 2), (1, 2, 2), (2, 2, 2), (3, 2, 2), (3, 3, 2), (3, 2, 3), (4, 3, 2),
            (4, 2, 3), (5, 3, 2), (5, 2, 3))}
        self.assertEqual(named, {
            (0, 3, 2): "minecraft:lever", (1, 2, 2): "minecraft:sticky_piston",
            (2, 2, 2): "minecraft:piston_head", (3, 2, 2): "minecraft:slime_block",
            (3, 3, 2): "minecraft:granite", (3, 2, 3): "minecraft:granite",
            (4, 3, 2): "minecraft:observer", (4, 2, 3): "minecraft:observer",
            (5, 3, 2): "minecraft:piston", (5, 2, 3): "minecraft:piston"})
        self.assertNotIn((5, 2, 2), cells)
        facing = {cell: cells[cell].canonical().properties["facing"]
                  for cell in ((4, 3, 2), (4, 2, 3), (5, 3, 2), (5, 2, 3))}
        self.assertEqual(facing, {(4, 3, 2): "west", (4, 2, 3): "west",
                                  (5, 3, 2): "down", (5, 2, 3): "north"})
        self.assertEqual(cells[(1, 2, 2)].canonical().properties["extended"], "true")
        self.assertEqual(cells[(0, 3, 2)].canonical().properties["powered"], "true")
        self.assertEqual(cells[(0, 2, 2)].canonical().name, "minecraft:stone")
        steps = pm.protocol_steps(case.scenario)
        self.assertEqual([step["op"] for step in steps],
                         ["wake", "sample", "use", "wait", "snapshot"])
        self.assertEqual((steps[1]["every"], steps[1]["ticks"], steps[1]["name"]),
                         (1, 14, "x"))
        # Step for step: the raced cell sampled, never a piston's own, and
        # the box read twelve ticks after the pull.
        written = Scenario("clear", (
            Wake(), Sample([(5, 2, 2)], every=1, ticks=14, name="x"), Use((0, 3, 2)),
            Wait(12), Snapshot("after")))
        self.assertEqual(pm.clear_race(), written)
        self.assertEqual(pm.clear_race().steps, written.steps)
        self.assertEqual(case.scenario.steps, written.steps)
        self.assertEqual(pm.runnable_faults(case, DV), [])

    def test_the_256_classes_split_128_each_way_as_the_buckets_say(self):
        """Over the 256 interior classes the upper granite's cell falls in a
        lower bucket than the southern one's at exactly 128, never the same
        one, and the prediction is ``down`` at exactly those -- which is the
        order ``scenario.map_order`` gives the three vacated cells put
        slime, upper, south."""
        size = self.CASE.size
        down = 0
        for index in range(256):
            reference = self.reference(index)
            site = sc.hash_class(reference, size)
            self.assertEqual((site.interior, site.index), (True, index))
            x, y, z = reference
            upper, south = sc.bucket(x + 3, y + 3, z + 2), sc.bucket(x + 3, y + 2, z + 3)
            self.assertNotEqual(upper, south)
            down += upper < south
            self.assertEqual(pm.predict_clear(reference), "down" if upper < south else "north")
            order = sc.map_order([(x + 3, y + 2, z + 2), (x + 3, y + 3, z + 2),
                                  (x + 3, y + 2, z + 3)])
            first = "down" if order.index((x + 3, y + 3, z + 2)) < \
                order.index((x + 3, y + 2, z + 3)) else "north"
            self.assertEqual(pm.predict_clear(reference), first)
        self.assertEqual(down, 128)

    def test_a_tie_goes_to_the_upper_cell(self):
        """Where the two cells share a bucket -- a seamed site alone can --
        the upper one, put first, comes first: ``down``."""
        with mock.patch.object(pm, "bucket", lambda x, y, z: 7):
            self.assertEqual(pm.predict_clear((0, 0, 0)), "down")

    def sample_trace(self, *states):
        """A trace whose sample ``x`` holds ``states`` from tick 0, a tick
        each, as the driver writes it and the trace normalizes it."""
        palette = sorted(set(states))
        return {"events": [], "snapshots": {}, "samples": {"x": pm._sample({
            "every": 1, "cells": [[6, 3, 3]], "palette": palette,
            "rows": [[tick, [palette.index(state)]] for tick, state in enumerate(states)]})}}

    def test_the_winner_is_the_first_moving_piston_in_the_cell(self):
        air = "minecraft:air"
        down = "minecraft:moving_piston[facing=down,type=normal]"
        north = "minecraft:moving_piston[facing=north,type=normal]"
        head = "minecraft:piston_head[facing=north,short=false,type=normal]"
        self.assertEqual(pm.clear_winner(self.sample_trace(air, air, down, down, head)),
                         "down")
        self.assertEqual(pm.clear_winner(self.sample_trace(air, north, head)), "north")
        self.assertIsNone(pm.clear_winner(self.sample_trace(air, air, air)))
        self.assertIsNone(pm.clear_winner(self.sample_trace(air, head, down)))
        self.assertIsNone(pm.clear_winner({"events": [], "snapshots": {}, "samples": {}}))

    def judged(self, winners):
        """``bench.clear_order`` judged over copies at the first classes,
        each leaving the winner ``winners`` gives it: ``"predicted"``, or a
        piston's word."""
        case = self.CASE
        observed, traces = [], {}
        for index, word in enumerate(winners):
            reference = self.reference(index)
            winner = pm.predict_clear(reference) if word == "predicted" else word
            trace = self.sample_trace(
                "minecraft:air", f"minecraft:moving_piston[facing={winner},type=normal]")
            digest = pm.trace_digest(trace)
            traces[digest] = trace
            label = f"c{index:03d}"
            observed.append(pm.Observed(1, 1, label, reference, outcome(digest)))
        return pm.verdict_of(case, observed, traces), observed

    def test_clear_faults_hold_each_copy_to_its_prediction(self):
        """Copies whose winners are the ones their sites predict, over sites
        predicting both, vary in two traces and pass the gate, gate 3's
        verdict check leaving the race to it; a copy against its prediction
        is named, and a run whose sites predicted both and that came out a
        pass is told it should vary, in ``locational_faults``' words."""
        predicted = {pm.predict_clear(self.reference(i)) for i in range(16)}
        self.assertEqual(predicted, {"down", "north"})
        judgment, observed = self.judged(["predicted"] * 16)
        self.assertEqual(judgment.verdict, "varies")
        self.assertEqual(pm.clear_faults(judgment, observed), [])
        self.assertEqual(pm.expectation_faults(judgment), ([], []))
        wrong = {"down": "north", "north": "down"}[pm.predict_clear(self.reference(3))]
        judgment, observed = self.judged(["predicted"] * 3 + [wrong] + ["predicted"] * 12)
        found = pm.clear_faults(judgment, observed)
        self.assertEqual(found, [
            f"bench.clear_order (south): 1 copies split against the prediction, the "
            f"first c003 of 1.1 ({wrong}, predicted {pm.predict_clear(self.reference(3))})"])
        forced = judgment._replace(verdict="pass")
        self.assertIn("bench.clear_order (south): the game's verdict is pass, and sites "
                      "predicting down and north make it varies",
                      pm.clear_faults(forced, observed))


class FamilyTests(unittest.TestCase):
    """The rig families -- ``parts`` from ``rigs.cases()`` and ``motion``
    from ``rigs.motion_cases()`` -- the selectors that reach them, the
    piston no longer refused, and ``--heap``."""

    def setUp(self):
        self.circuit = stub_circuit()

    def rigs(self, parts=("part_stub",), motion=("part_piston_stub",)):
        def rig(name):
            return SimpleNamespace(id=name, circuit=self.circuit, outcome="pass",
                                   steps=(("wake", 0),))
        return SimpleNamespace(cases=lambda: tuple(rig(n) for n in parts),
                               motion_cases=lambda: tuple(rig(n) for n in motion))

    def args(self, **given):
        values = {"all": False, "family": None, "rule": None, "facing": None,
                  "mirrored": False}
        values.update(given)
        return SimpleNamespace(**values)

    def test_the_motion_family_is_the_piston_rigs_in_the_identity_frame(self):
        fake = self.rigs()
        with mock.patch.object(pm, "_module", lambda name: fake):
            motion = pm.family_cases("motion")
            parts = pm.family_cases("parts")
            self.assertEqual(motion, pm.rig_cases(family="motion"))
            with self.assertRaises(NBTError) as caught:
                pm.rig_cases(family="lots")
        self.assertEqual([(c.rule, c.family, c.facing, c.mirrored) for c in motion],
                         [("part_piston_stub", "motion", "south", False)])
        self.assertEqual([(c.rule, c.family) for c in parts], [("part_stub", "parts")])
        self.assertIn("the rig families are parts and motion, not 'lots'",
                      str(caught.exception))

    def test_family_motion_and_a_motion_rigs_id_are_selectors(self):
        """``--family motion`` is a family with no catalog entry naming it;
        with no piston rig yet it picks no case and says so, rather than
        calling it no family; ``--rule`` finds a piston rig by its id."""
        with mock.patch.object(pm, "_module", lambda name: self.rigs()), \
                mock.patch.object(pm, "catalog_entries", lambda: ()):
            cases, families = pm.select(self.args(family="motion"))
            self.assertEqual(([c.rule for c in cases], families),
                             (["part_piston_stub"], ("motion",)))
            cases, families = pm.select(self.args(rule="part_piston_stub"))
            self.assertEqual(([c.family for c in cases], families), (["motion"], ("motion",)))
        with mock.patch.object(pm, "_module", lambda name: self.rigs(motion=())), \
                mock.patch.object(pm, "catalog_entries", lambda: ()), \
                self.assertRaises(NBTError) as caught:
            pm.select(self.args(family="motion"))
        self.assertEqual(str(caught.exception), "--family motion picks no case")
        with mock.patch.object(pm, "catalog_entries", lambda: ()), \
                self.assertRaises(NBTError) as caught:
            pm.select(self.args(family="lots"))
        self.assertIn("the families are bench, parts, motion and those of",
                      str(caught.exception))

    def test_all_runs_every_family_once(self):
        """``--all``: bench and parts, then motion and the catalog's families
        in name order, motion once though a catalog entry names it too."""
        entries = (SimpleNamespace(family="pistons"), SimpleNamespace(family="amenities"),
                   SimpleNamespace(family="motion"))
        asked = []

        def cases(family, data_version=None):
            asked.append(family)
            return (family,)

        with mock.patch.object(pm, "_module", lambda name: object()), \
                mock.patch.object(pm, "catalog_entries", lambda: entries), \
                mock.patch.object(pm, "family_cases", cases):
            _, families = pm.select(self.args(all=True))
        self.assertEqual(families, ("bench", "parts", "amenities", "motion", "pistons"))
        self.assertEqual(asked, list(families))
        # No catalog entry names motion, as none does in the shipped catalog
        # (the bridge's family is pistons): motion is still run, once.
        asked.clear()
        entries = (SimpleNamespace(family="pistons"), SimpleNamespace(family="amenities"))
        with mock.patch.object(pm, "_module", lambda name: object()), \
                mock.patch.object(pm, "catalog_entries", lambda: entries), \
                mock.patch.object(pm, "family_cases", cases):
            _, families = pm.select(self.args(all=True))
        self.assertEqual(families, ("bench", "parts", "amenities", "motion", "pistons"))
        self.assertEqual(asked, list(families))
        self.assertEqual(asked.count("motion"), 1)

    def test_all_with_a_family_of_no_case_says_so_and_will_not_vendor_it(self):
        """``--all`` composes every family once: while ``rigs.motion_cases()``
        is empty, a run that vendors nothing notes that ``motion.json`` would
        be composed empty, and one that would vendor refuses before any
        launch, so no fixture of nothing is written and no family's verdicts
        drop from the table."""
        parts = box_case((3, 2, 3), family="parts")

        def cases(family, data_version=None):
            if family == "bench":
                return (bench("bench.observer_rest"),)
            return (parts,) if family == "parts" else ()

        note = ("--all: the family motion has no case yet, so "
                "fixtures/machines/motion.json would be composed empty and its verdicts "
                "dropped from proven.py")
        for argv, code, said in ((["--dry-run"], 0, f"  note: {note}"),
                                 ([], 1, f"  refused: {note}")):
            with self.subTest(argv=argv), tempfile.TemporaryDirectory() as scratch, \
                    mock.patch.object(pm, "read_version", lambda version: VERSION), \
                    mock.patch.object(pm.game_harness, "run", side_effect=AssertionError), \
                    mock.patch.object(pm, "family_cases", cases), \
                    mock.patch.object(pm, "catalog_entries", lambda: ()), \
                    mock.patch.object(pm, "FIXTURES", os.path.join(scratch, "machines")), \
                    mock.patch.object(pm, "PROVEN", os.path.join(scratch, "proven.py")), \
                    mock.patch.object(pm, "PLAYER_REACH", "none"), quiet() as out:
                found = pm.main(["--version", "26.4.1", "--all", *argv])
            self.assertEqual(found, code, out.getvalue())
            self.assertIn(said, out.getvalue().splitlines())
            self.assertNotIn("family parts", out.getvalue())

    def test_a_piston_runs_outside_the_bench_and_a_ticker_race_still_does_not(self):
        """``runnable_faults`` no longer refuses a piston in any family, so
        a rig holding one plans; two hoppers acting on one chest are still
        refused outside the bench."""
        for family in ("parts", "motion", "amenities"):
            case = box_case((3, 2, 3), family=family,
                            block="minecraft:sticky_piston[extended=false,facing=up]")
            self.assertEqual(pm.runnable_faults(case, DV), [], family)
        case = box_case((3, 2, 3), family="parts",
                        block="minecraft:piston[extended=false,facing=up]")
        with tempfile.TemporaryDirectory() as scratch, \
                mock.patch.object(pm, "read_version", lambda version: VERSION), \
                mock.patch.object(pm.game_harness, "run", side_effect=AssertionError), \
                mock.patch.object(pm, "rig_cases", lambda data_version=None: (case,)), \
                mock.patch.object(pm, "FIXTURES", os.path.join(scratch, "machines")), \
                mock.patch.object(pm, "PROVEN", os.path.join(scratch, "proven.py")), \
                mock.patch.object(pm, "PLAYER_REACH", "none"), quiet() as out:
            code = pm.main(["--version", "26.4.1", "--family", "parts", "--dry-run"])
        self.assertEqual(code, 0, out.getvalue())
        self.assertIn("a dry run: nothing run, nothing written", out.getvalue())
        self.assertNotIn("refused", out.getvalue())
        cells = {(0, 1, 1): "minecraft:hopper[enabled=true,facing=east]", (1, 1, 1): CHEST,
                 (2, 1, 1): "minecraft:hopper[enabled=true,facing=west]"}
        held = {(0, 1, 1): Contents.hopper(cooldown=0), (1, 1, 1): Contents.chest(),
                (2, 1, 1): Contents.hopper(cooldown=0)}
        raced = item_case((Wake(),), cells=cells, block_entities=held, family="motion")
        self.assertEqual(pm.runnable_faults(raced, DV),
                         [f"items.test (south): {sc.ticker_ordered(raced.layout)}"])

    def test_heap_reaches_every_launch_and_a_size_that_is_none_is_refused(self):
        """``--heap 24G`` is the ``memory`` of both calibrations and both
        launches; a heap that is no whole number and M or G is the parser's
        error, before anything runs."""
        heaps = []
        fake = FakeHarness()

        def harness(cases, version="26.4.1", **options):
            heaps.append(options.get("memory"))
            return fake(cases, version, **options)

        with tempfile.TemporaryDirectory() as scratch, \
                mock.patch.object(pm, "read_version", lambda version: VERSION), \
                mock.patch.object(pm.game_harness, "run", harness), \
                mock.patch.object(pm, "FIXTURES", os.path.join(scratch, "machines")), \
                mock.patch.object(pm, "PROVEN", os.path.join(scratch, "proven.py")), \
                mock.patch.object(pm, "PLAYER_REACH", "none"), quiet() as out:
            code = pm.main(["--version", "26.4.1", "--rule", "bench.observer_rest",
                            "--heap", "24G"])
        self.assertEqual(code, 0, out.getvalue())
        self.assertEqual(heaps, ["24G"] * 4)
        # ``--calibrate`` alone, both its launches.
        heaps.clear()
        with mock.patch.object(pm, "read_version", lambda version: VERSION), \
                mock.patch.object(pm.game_harness, "run", harness), quiet() as out:
            code = pm.main(["--version", "26.4.1", "--calibrate", "--heap", "24G"])
        self.assertEqual(code, 0, out.getvalue())
        path = out.getvalue().split("the table is kept at ")[1].splitlines()[0]
        self.addCleanup(os.remove, path)
        self.assertEqual(heaps, ["24G"] * 2)
        # ``--canned --check``'s one launch: a harness that brings nothing
        # back, so the capture is refused and nothing is compared.
        heaps.clear()

        def empty(cases, version="26.4.1", **options):
            heaps.append(options.get("memory"))
            return gh.HarnessRun(returncode=0, seconds=0.1, workdir=tempfile.mkdtemp())

        with tempfile.TemporaryDirectory() as scratch, \
                mock.patch.object(pm, "read_version", lambda version: VERSION), \
                mock.patch.object(pm.game_harness, "run", empty), \
                mock.patch.object(pm, "CANNED", os.path.join(scratch, "canned")), \
                mock.patch.object(pm, "PLAYER_REACH", "none"), quiet() as out:
            code = pm.main(["--version", "26.4.1", "--canned", "--check", "--heap", "24G"])
        self.assertEqual(code, 1, out.getvalue())
        self.assertIn("the canned case: no copy came back", out.getvalue())
        self.assertEqual(heaps, ["24G"])
        self.assertEqual(pm.heap_size("24576M"), "24576M")
        for given in ("lots", "24", "24g", "0G", "1.5G", "24GB"):
            with self.subTest(given=given), \
                    mock.patch.object(pm.game_harness, "run", side_effect=AssertionError), \
                    contextlib.redirect_stderr(io.StringIO()) as err, \
                    self.assertRaises(SystemExit) as caught:
                pm.main(["--version", "26.4.1", "--rule", "bench.observer_rest",
                         "--heap", given])
            self.assertEqual(caught.exception.code, 2)
            self.assertIn(f"a heap is a whole number and M or G, such as 16G, not "
                          f"{given!r}", err.getvalue())


class Group5FamilyTests(unittest.TestCase):
    """The later track's group 5, the rest of the doors: its four families,
    ``jebs``, ``vaults``, ``paintings`` and ``bookkeys``, each picked by
    ``--family`` from the catalog alone and runnable as it stands before
    any launch; and the painting door, the first catalog rule whose layout
    holds paintings, placed by the probe with each painting in the cell it
    hangs in and judged on its assertions alone (its design, section 5)."""

    #: Each family: its cases in eight frames, and each rule id's
    #: positional flag -- dust or a piston in its layout.
    FAMILIES = {
        "jebs": (16, {"jeb_door": True, "jeb_door_twin": True}),
        "vaults": (16, {"vault_door": True, "vault_door_twin": True}),
        "paintings": (16, {"painting_door_tube_kebab_aztec": False,
                           "painting_door_tube_kebab_aztec_twin": False}),
    }

    @classmethod
    def setUpClass(cls):
        args = SimpleNamespace(all=False, family=None, rule=None, facing=None,
                               mirrored=False)
        cls.picked = {}
        for family in ("jebs", "vaults", "paintings", "bookkeys"):
            args.family = family
            cls.picked[family] = pm.select(args, DV)

    def test_each_family_is_a_catalog_family_and_runs_as_it_stands(self):
        """Each family is one ``--family`` picks, every case of it built at
        the running game's DataVersion, none refused before a launch -- no
        entity the bench does not place, no hoppers on one container, every
        scenario one the protocol runs."""
        for family, (cases, families) in self.picked.items():
            with self.subTest(family=family):
                self.assertEqual(tuple(families), (family,))
                self.assertTrue(cases)
                self.assertEqual({case.family for case in cases}, {family})
                self.assertEqual({case.layout.data_version for case in cases}, {DV})
                self.assertEqual([fault for case in cases
                                  for fault in pm.runnable_faults(case, DV)], [])
        for family, (count, positional) in self.FAMILIES.items():
            with self.subTest(family=family):
                cases, _ = self.picked[family]
                self.assertEqual(len(cases), count)
                self.assertEqual({case.rule: case.positional for case in cases},
                                 positional)

    def test_the_book_keys_lamps_are_one_copy_and_its_door_every_site(self):
        """``bookkeys``: the lamp's seventeen pairs and its twin hold no
        dust and no piston, so each is one copy an execution; the door
        holds both, so it is run at every class and seamed residue. 152
        cases in eight frames."""
        cases, _ = self.picked["bookkeys"]
        self.assertEqual(len(cases), 152)
        positional = {case.rule: case.positional for case in cases}
        self.assertEqual(len(positional), 19)
        self.assertEqual({rule for rule, flag in positional.items() if flag},
                         {"book_key_door"})

    def test_a_painting_case_is_judged_on_its_assertions(self):
        """Every painting case's layout holds four paintings, entities, so
        no copy is held to one trace (:func:`deterministic_required`) and
        the record says whether its copies left one. Yet no painting case's
        trace is chance (:func:`trace_by_chance`), the rule's or its
        twin's, so a rerun is held to it: the twin's paintings drop as
        items the game gives a random motion, and over the door's floor of
        five by five every one lies inside the box its ``Lying`` step
        counts -- four development runs of the family at five repeats on
        2026-12-09 left one trace a case, the same in every run, each twin
        counting both its paintings in all 20 of its copies. The bench
        places each painting one cell further along every axis, in the
        margin it stands the structure in, the cell it hangs in moving with
        it."""
        cases, _ = self.picked["paintings"]
        self.assertEqual({case.expect for case in cases}, {"pass", "fail"})
        for case in cases:
            with self.subTest(rule=case.rule, frame=(case.facing, case.mirrored)):
                layout = case.layout
                hung = [Occupant.read(tag, DV) for tag in layout.entities]
                self.assertEqual([found.occupant.kind for found in hung],
                                 ["minecraft:painting"] * 4)
                self.assertFalse(pm.deterministic_required(case))
                self.assertFalse(pm.trace_by_chance(case))
                placed = pm.with_margin(layout)
                self.assertEqual(
                    [Occupant.read(tag, DV).cell for tag in placed.entities],
                    [tuple(a + pm.MARGIN for a in found.cell) for found in hung])
                self.assertEqual(
                    [Occupant.read(tag, DV).occupant for tag in placed.entities],
                    [found.occupant for found in hung])

    def test_the_doors_are_held_to_one_trace(self):
        """The Jeb door, the vault door and the book key, door and lamps,
        hold no entity, drop nothing and grow nothing, so every copy of
        each must leave one trace, and a rerun is held to it."""
        for family in ("jebs", "vaults", "bookkeys"):
            cases, _ = self.picked[family]
            for case in cases:
                with self.subTest(family=family, rule=case.rule):
                    self.assertTrue(pm.deterministic_required(case))
                    self.assertFalse(pm.trace_by_chance(case))


class ComposeTests(unittest.TestCase):
    """What the composer makes of synthetic judgments, and of the shipped
    fixtures: each composed again, and ``proven.py`` from them all, byte
    for byte."""

    def judgments(self, name="toggle"):
        failures = {
            "south": pm.Failure(name, "lit", (5, 1, 2), "{lit: true}", LAMP_OFF, 28,
                                "assertion"),
            "west": pm.Failure(name, "the use", (0, 1, 1), "a lever", "minecraft:air", 20,
                               "stimulus"),
            "north": pm.Failure(name, "the wake", None, "the wake changed 2 cells, first "
                                "(3, 1, 1) from a to b", None, None, "wake"),
            "east": pm.Failure(name, "expect #5", (5, 1, 2), "every cell as snapshot rest "
                               "held it", f"{LAMP_ON} at (5, 1, 2), where it held "
                               f"{LAMP_OFF}", 30, "unchanged")}
        toggle = pm.toggle() if name == "toggle" else Scenario(name, pm.toggle().steps)
        cases = pm.compile_layout_cases("bench.lamp_line", "bench", pm._lamp_line("west"),
                                        (toggle,), frames=FRAMES[:4])
        judgments = []
        for case in cases:
            references = [c.reference for c in pm.plan_sweep(case, (0, 5, 0)).copies[:3]]
            observed = [pm.Observed(1, 1, f"c{n}", r, outcome(
                "f", held=False, failures=[failures[case.facing]])) for n, r in
                enumerate(references)]
            judgments.append(pm.verdict_of(case, observed, {"f" * 64: {"events": []}}))
        varies = bench("bench.locational")
        references = [c.reference for c in pm.plan_sweep(varies, (0, 5, 0)).copies[:4]]
        observed = [pm.Observed(1, 1, "c0", r, outcome("a" if n % 2 else "b"))
                    for n, r in enumerate(references)]
        judgments.append(pm.verdict_of(varies, observed, {"a" * 64: {"events": []},
                                                          "b" * 64: {"events": []}}))
        return judgments

    def compose(self, judgments):
        text = pm.compose_family("bench", dict(HEADER, calibration={}, hash_samples=[]),
                                 judgments)
        data = json.loads(text)
        return text, data, pm.compose_proven({"bench": data}, HEADER)

    def test_a_record_says_what_the_game_was_handed_and_where_its_seams_stood(self):
        """A record whose layout holds a block entity says what the game was
        handed of it, ``rendered``; a positional record names the reference
        cell of each seamed residue's copy, ``seam_refs``, in residue order,
        from the first execution that stood one there, so each recomputes to
        its residue. A record of neither kind holds neither key, as phase 1
        wrote them, and the readers read both back."""
        race = bench("bench.ticker_race")
        judgment = pm.judge(race, [(1, 1, {"copies": [race_copy(
            race, interior_reference(race), STONE)]})])
        record = pm.case_record(judgment)
        self.assertEqual(record["rendered"], sc.rendering_digest(race.layout))
        self.assertIsNotNone(record["rendered"])
        self.assertNotIn("seam_refs", record)
        case = bench("bench.lamp_line")
        seamed = [copy.reference for copy in pm.plan_sweep(case, (0, 5, 0)).copies
                  if not copy.hash_class.interior][:3]

        def copy_at(reference):
            return driver_copy(case, reference, events=toggle_events(),
                               snapshots={"end": snapshot(box(case), 28)})

        later = tuple(a + b for a, b in zip(seamed[0], pm.STRIDE))
        judgment = pm.judge(case, [(2, 1, {"copies": [copy_at(later)]}),
                                   (1, 1, {"copies": [copy_at(r) for r in seamed]
                                           + [lamp_line_copy(case)]})])
        record = pm.case_record(judgment)
        self.assertNotIn("rendered", record)
        residues = [sc.hash_class(reference, case.size).residue for reference in seamed]
        self.assertEqual(record["seams"], sorted(residues))
        self.assertEqual(record["seam_refs"], [list(reference) for _, reference in
                                               sorted(zip(residues, seamed))])
        for reference, residue in zip(record["seam_refs"], record["seams"]):
            site = sc.hash_class(reference, case.size)
            self.assertEqual((site.interior, site.residue), (False, residue))
        quiet_case = bench("bench.observer_rest")
        plain = pm.case_record(pm.judge(quiet_case, [(1, 1, {"copies": [driver_copy(
            quiet_case, interior_reference(quiet_case), events=[dict(WOKEN)])]})]))
        self.assertFalse({"rendered", "seam_refs"} & set(plain))
        data = {"format": 1, "family": "bench", **HEADER, "cases": [record, plain],
                "traces": {}}
        records = sc.fixture_cases(data)
        self.assertEqual(records[0].seam_refs, tuple(tuple(r) for r in record["seam_refs"]))
        self.assertEqual((records[1].rendered, records[1].seam_refs), (None, None))
        raced = sc.fixture_cases(dict(data, cases=[pm.case_record(pm.judge(race, [(
            1, 1, {"copies": [race_copy(race, interior_reference(race), STONE)]})]))]))
        self.assertEqual(raced[0].rendered, sc.rendering_digest(race.layout))

    def test_every_failed_form_passes_the_word_scan(self):
        _, data, text = self.compose(self.judgments())
        failed = {sc.failed_text(case) for case in data["cases"]}
        self.assertEqual(len(failed), 5)
        self.assertIn("toggle: the use at (0, 1, 1) found minecraft:air", failed)
        self.assertIn("toggle: the wake changed 2 cells, first (3, 1, 1) from a to b",
                      failed)
        self.assertIn("toggle: lit at (5, 1, 2) asked {lit: true}, found "
                      "minecraft:redstone_lamp[lit=false] at tick 28", failed)
        self.assertEqual(unexcused(scan_source(text, path=pm.PROVEN_PATH)), [])
        self.assertEqual(pm.readback_faults(text, {"bench": data}), [])
        module = pm._composed(text)
        self.assertEqual(module.Verdict._fields, proven.Verdict._fields)
        verdicts = module.VERDICTS[data["cases"][0]["pin"]]
        self.assertEqual([(v.facing, v.mirrored) for v in verdicts], list(FRAMES[:4]))
        self.assertTrue(all(v.outcome == "fail" for v in verdicts))
        for verdict in verdicts:
            self.assertIn(verdict.failed, failed)
        self.assertEqual(module.GAME_VERSION, "26.4.1")
        self.assertEqual(module.FEATURES, ("trade_rebalance", "vanilla"))
        self.assertEqual(module.PLAYED, {})

    def test_a_barred_name_of_a_passing_case_is_refused(self):
        # A pass composes no failed line, so its names reach the text only
        # as names -- a scenario, a rule id, a family -- and a name holds no
        # space, so the text's own scan reads no word of it. Gate 7 reads
        # each with its dots and underscores as spaces: to the scan, a word
        # after a dot is an attribute (bench.works), and one after an
        # underscore part of a longer word (bench.lamp_ok).
        case = bench("bench.lamp_line")
        for family, rule, name, kind, word in (
                ("bench", "bench.lamp_line", "works", "scenario", "works"),
                ("bench", "bench.lamp_ok", "toggle", "rule", "ok"),
                ("bench", "bench.works", "toggle", "rule", "works"),
                ("bench", "bench.ok", "toggle", "rule", "ok"),
                ("tested", "bench.lamp_line", "toggle", "family", "tested")):
            named = {"family": family, "rule": rule, "scenario": name}[kind]
            with self.subTest(family=family, rule=rule, name=name):
                renamed = pm.compile_layout_cases(
                    rule, family, pm._lamp_line("west"),
                    (Scenario(name, pm.toggle().steps),), frames=(("south", False),))[0]
                judgment = pm.judge(renamed, [(1, 1, {"copies": [lamp_line_copy(case)]})])
                self.assertEqual(judgment.verdict, "pass")
                data = json.loads(pm.compose_family(family, HEADER, [judgment]))
                text = pm.compose_proven({family: data}, HEADER)
                self.assertEqual(unexcused(scan_source(text, path=pm.PROVEN_PATH)), [])
                faults = pm.readback_faults(text, {family: data})
                self.assertEqual(len(faults), 1, faults)
                self.assertIn(f"names the {kind} {named!r}, which says the barred word "
                              f"{word!r}", faults[0])

    def test_a_composed_text_that_answers_otherwise_is_refused(self):
        case = bench("bench.lamp_line")
        judgment = pm.judge(case, [(1, 1, {"copies": [lamp_line_copy(case)]})])
        data = json.loads(pm.compose_family("bench", HEADER, [judgment]))
        text = pm.compose_proven({"bench": data}, HEADER)
        self.assertEqual(pm.readback_faults(text, {"bench": data}), [])
        for old, new in (('outcome="pass"', 'outcome="fail"'),
                         ("seams=frozenset()", "seams=frozenset({17})"),
                         ('    "minecraft:lever": frozenset({"powered"}),\n', ""),
                         ("PLAYED: dict = {", "PLAYED = None\nPLAYED_: dict = {")):
            with self.subTest(old=old):
                self.assertEqual(text.count(old), 1)
                self.assertTrue(pm.readback_faults(text.replace(old, new),
                                                   {"bench": data}))

    def test_the_fixture_and_the_table_are_written_in_their_format(self):
        # Every class of 256: "all" in the fixture, ALL_CLASSES in the
        # table. Four frames: south, west, north, east, whatever order they
        # came in. The hash samples are the header's.
        cases = pm.compile_layout_cases("bench.lamp_line", "bench", pm._lamp_line("west"),
                                        (pm.toggle(),), frames=FRAMES[:4])
        judgments = []
        for case in reversed(cases):
            references = [c.reference for c in pm.plan_sweep(case, (0, 5, 0)).copies]
            observed = [pm.Observed(1, 1, "c", r, outcome()) for r in references]
            judgments.append(pm.verdict_of(case, observed, {"a" * 64: {"events": []}}))
        self.assertEqual(len(judgments[0].classes), 256)
        samples = [[1, 2, 3, 4, "self down up north south west east"]]
        text = pm.compose_family("bench", dict(HEADER, calibration={}, hash_samples=samples),
                                 judgments)
        data = json.loads(text)
        self.assertEqual([c["facing"] for c in data["cases"]],
                         ["south", "west", "north", "east"])
        self.assertTrue(all(c["classes"] == "all" for c in data["cases"]))
        self.assertEqual(data["hash_samples"], samples)
        self.assertEqual(text, json.dumps(data, indent=1, sort_keys=True) + "\n")
        proven_text = pm.compose_proven({"bench": data}, HEADER)
        self.assertEqual(proven_text.count("classes=ALL_CLASSES"), 4)
        self.assertNotIn("frozenset({0, 1, 2", proven_text)

    def test_a_barred_scenario_name_is_refused_and_nothing_written(self):
        _, data, text = self.compose(self.judgments("ran"))
        faults = pm.readback_faults(text, {"bench": data})
        self.assertTrue(faults)
        self.assertTrue(all("'ran'" in fault for fault in faults))
        with tempfile.TemporaryDirectory() as scratch, quiet():
            target = os.path.join(scratch, "machines", "bench.json")
            self.assertEqual(pm.conclude([(target, text)], faults, [], vendor=True), 1)
            self.assertEqual(os.listdir(scratch), [])

    def test_the_text_is_a_function_of_the_fixtures(self):
        judgments = self.judgments()
        first, data, proven_text = self.compose(judgments)
        again, _, _ = self.compose(list(reversed(judgments)))
        self.assertEqual(first, again)
        self.assertEqual(pm.compose_proven({"bench": json.loads(first)}, HEADER), proven_text)
        kept = [(case, {d: data["traces"][d] for d in pm._traces_of(case)})
                for case in data["cases"]]
        self.assertEqual(pm.compose_family("bench", dict(HEADER, calibration={},
                                                         hash_samples=[]), [], kept), first)

    def test_one_layout_at_one_frame_in_two_families_is_refused(self):
        _, data, _ = self.compose(self.judgments())
        other = dict(data, family="parts")
        with self.assertRaises(NBTError):
            pm.compose_proven({"bench": data, "parts": other}, HEADER)

    def test_play_is_the_union_of_passing_cases(self):
        case = bench("bench.lamp_line")
        judgment = pm.judge(case, [(1, 1, {"copies": [lamp_line_copy(case)]})])
        text = pm.compose_family("bench", HEADER, [judgment])
        data = json.loads(text)
        # A failing and a varying case each carry play that would count:
        # a broken machine's changes must not make another's verify laxer.
        # (The failing one held in none of its copies, as a failure must.)
        data["cases"].append(dict(data["cases"][0], verdict="fail", facing="west",
                                  held=0,
                                  played={"minecraft:redstone_torch": ["lit"],
                                          "minecraft:stone": ["axis"]},
                                  failures=[{"scenario": "toggle", "expect": "x",
                                             "launch": 1, "repeat": 1, "copy": "c",
                                             "observed": None, "tick": None}]))
        data["cases"].append(dict(data["cases"][0], verdict="varies", facing="north",
                                  trace=None, played={"minecraft:observer": ["powered"]},
                                  groups=[{"classes": [0], "seams": []},
                                          {"classes": [1], "seams": []}]))
        played = pm.played_union({"bench": data})
        self.assertEqual(played, {"minecraft:lever": frozenset({"powered"}),
                                  "minecraft:redstone_lamp": frozenset({"lit"})})
        proven_text = pm.compose_proven({"bench": data}, HEADER)
        self.assertEqual(pm._composed(proven_text).PLAYED, played)
        self.assertNotIn("redstone_torch", proven_text)
        self.assertNotIn("observer", proven_text)
        self.assertEqual(pm.readback_faults(proven_text, {"bench": data}), [])

    def test_the_composed_table_reads_back_as_the_fixture(self):
        case = bench("bench.lamp_line")
        judgment = pm.judge(case, [(1, 1, {"copies": [lamp_line_copy(case)]})])
        data = json.loads(pm.compose_family("bench", HEADER, [judgment]))
        text = pm.compose_proven({"bench": data}, HEADER)
        self.assertEqual(pm._composed(text).VERDICTS, sc.fixture_verdicts(data))
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False,
                                         encoding="utf-8") as handle:
            handle.write(json.dumps(data))
        self.addCleanup(os.remove, handle.name)
        records = sc.read_cases(handle.name)
        self.assertEqual(records[0].measures, {"dark": 6, "lit": 2})
        self.assertEqual((records[0].held, records[0].copies, records[0].wake_changes),
                         (1, 1, 0))
        broken = text.replace("FORMAT = 1", "FORMAT = 1\nVERDICTS_ = 1\nraise SystemExit")
        self.assertTrue(pm.readback_faults(broken, {"bench": data}))

    def test_a_record_of_a_case_with_poses_carries_its_travels(self):
        """A case whose scenario has a pose records ``travels``: each pose of
        the trace it vendors, with what the game showed since the pose
        before, in local cells; the readers read it back as
        ``CaseRecord.travels``. A record of a case with no pose holds none,
        as every record before phase 3 was written."""
        case = piston_case()
        copy = toggle_copy(case)
        judgment = pm.judge(case, [(1, 1, {"copies": [copy]})])
        self.assertEqual(judgment.verdict, "pass")
        record = pm.case_record(judgment)
        self.assertEqual(record["travels"], [["out", [[1, 1, 1, "extend"]]],
                                             ["back", [[1, 1, 1, "retract"]]]])
        self.assertNotIn("class", record)
        data = {"format": 1, "family": "stubs", **HEADER, "cases": [record],
                "traces": judgment.traces}
        self.assertEqual(sc.fixture_cases(data)[0].travels,
                         (("out", (((1, 1, 1), "extend"),)),
                          ("back", (((1, 1, 1), "retract"),))))
        # Copies that split record the travels of the first trace their
        # groups name, in digest order.
        varied = pm.judge(case, [(1, 1, {"copies": [copy, toggle_copy(case, back=OUT)]})])
        self.assertEqual(varied.verdict, "varies")
        record = pm.case_record(varied)
        first = min(group["trace"] for group in record["groups"])
        self.assertEqual(record["travels"], [
            [pose, [[*cell, word] for cell, word in seen]]
            for pose, seen in pm._trace_travels(case, varied.traces[first])])
        lamp = bench("bench.lamp_line")
        plain = pm.case_record(pm.judge(lamp, [(1, 1, {"copies": [lamp_line_copy(lamp)]})]))
        self.assertFalse({"travels", "class", "placed_class"} & set(plain))

    def cased(self, cells, klass="c" * 64):
        """A stub circuit marking its course casing, its class digest
        ``klass`` and its placed one a digest of the turn alone."""
        return CasedCircuit(cells, klass)

    def cased_judgments(self, circuit, family="parts", rule="part_cased", frames=FRAMES[:2]):
        cases = pm.compile_circuit_cases(rule, family, circuit, (Scenario("rest", (Wake(),)),),
                                         expect="pass", frames=frames)
        return [pm.judge(case, [(1, 1, {"copies": [driver_copy(
            case, (0, 5, 0), label="c000", events=[dict(WOKEN)])]})]) for case in cases]

    def test_a_record_of_a_cased_circuit_carries_its_class_digests(self):
        """Where a circuit marks any casing cell, each record carries the
        circuit's class digest and the placed layout's, which the readers
        read back as ``CaseRecord.klass`` and ``placed_class``; a circuit
        marking none writes neither."""
        circuit = self.cased({(0, -1, 0): STONE, (1, -1, 0): STONE, (0, 0, 0): LEVER_OFF})
        judgments = self.cased_judgments(circuit)
        records = [pm.case_record(j) for j in judgments]
        self.assertEqual([(r["class"], r["placed_class"]) for r in records],
                         [("c" * 64, CasedCircuit.turned_digest(facing, mirrored))
                          for facing, mirrored in FRAMES[:2]])
        data = json.loads(pm.compose_family("parts", HEADER, judgments))
        read = sc.fixture_cases(data)
        self.assertEqual([(r.klass, r.placed_class) for r in read],
                         [(r["class"], r["placed_class"]) for r in records])
        plain = StubCircuit({(0, -1, 0): STONE, (1, -1, 0): STONE, (0, 0, 0): LEVER_OFF})
        record = pm.case_record(self.cased_judgments(plain)[0])
        self.assertFalse({"class", "placed_class"} & set(record))

    def test_a_layout_compiled_after_a_circuit_of_its_id_carries_none_of_its_entries(self):
        """A case id names no casing or stroke, so a layout compiled under
        the id a cased circuit's case had carries neither its class digests
        nor its strokes."""
        circuit = self.cased({(0, -1, 0): STONE, (1, -1, 0): STONE, (0, 0, 0): LEVER_OFF})
        circuit.strokes = (SimpleNamespace(name="arm", piston=(0, 0, 0), returns=True),)
        [case] = pm.compile_circuit_cases("part_cased", "parts", circuit,
                                          (Scenario("rest", (Wake(),)),), expect="pass",
                                          frames=FRAMES[:1])
        self.assertIn(case.id, pm._CASING)
        self.assertIn(case.id, pm._STROKES)
        [again] = pm.compile_layout_cases(case.rule, case.family, case.layout,
                                          (case.local,), frames=FRAMES[:1])
        self.assertEqual(again.id, case.id)
        self.assertNotIn(case.id, pm._CASING)
        self.assertNotIn(case.id, pm._STROKES)
        judgment = pm.judge(again, [(1, 1, {"copies": [driver_copy(
            again, (0, 5, 0), label="c000", events=[dict(WOKEN)])]})])
        self.assertFalse({"class", "placed_class"} & set(pm.case_record(judgment)))

    def classed_fixture(self, frames=FRAMES[:2]):
        """Three cased layouts in two families: two of one class, one of
        another, each placed at ``frames``."""
        first = self.cased({(0, -1, 0): STONE, (1, -1, 0): STONE, (0, 0, 0): LEVER_OFF})
        second = self.cased({(0, -1, 0): STONE, (1, -1, 0): STONE, (1, 0, 0): LEVER_OFF})
        alone = self.cased({(0, -1, 0): STONE, (0, 0, 0): LEVER_OFF}, klass="e" * 64)
        parts = (self.cased_judgments(first, frames=frames)
                 + self.cased_judgments(alone, rule="part_alone", frames=frames))
        other = self.cased_judgments(second, family="others", rule="other_cased",
                                     frames=frames)
        return {"parts": json.loads(pm.compose_family("parts", HEADER, parts)),
                "others": json.loads(pm.compose_family("others", HEADER, other))}

    def test_classes_are_composed_from_two_or_more_pins_and_read_back(self):
        """``CLASSES`` lists each class two or more pins carry, its members
        sorted and its turned class digest at each frame in ``FRAMES``
        order, after ``PLAYED``; gate 7 holds it, and its text passes the
        word scan. Fixtures whose records carry no class compose no class
        table, as before any did."""
        families = self.classed_fixture()
        text = pm.compose_proven(families, HEADER)
        self.assertLess(text.index("PLAYED: dict"), text.index("CLASSES: dict"))
        pins = sorted({r["pin"] for data in families.values() for r in data["cases"]
                       if r["class"] == "c" * 64})
        self.assertEqual(len(pins), 2)
        wanted = {"c" * 64: pm.CasingClass(tuple(pins), tuple(
            (facing, mirrored, CasedCircuit.turned_digest(facing, mirrored))
            for facing, mirrored in FRAMES[:2]))}
        self.assertEqual(pm.class_table(families), wanted)
        # Placed in FRAMES order, which is not the frames' sorted order.
        frames = FRAMES[:4]
        self.assertNotEqual(sorted(frames), list(frames))
        [placed] = [v.placed for v in pm.class_table(self.classed_fixture(frames)).values()]
        self.assertEqual([(facing, mirrored) for facing, mirrored, _ in placed],
                         list(frames))
        module = pm._composed(text)
        self.assertEqual({k: tuple(v) for k, v in module.CLASSES.items()},
                         {k: tuple(v) for k, v in wanted.items()})
        self.assertEqual(module.CasingClass._fields, ("members", "placed"))
        self.assertEqual(pm.readback_faults(text, families), [])
        self.assertEqual(unexcused(scan_source(text, path=pm.PROVEN_PATH)), [])
        bare = {family: dict(data, cases=[{k: v for k, v in r.items()
                                           if k not in ("class", "placed_class")}
                                          for r in data["cases"]])
                for family, data in families.items()}
        plain = pm.compose_proven(bare, HEADER)
        self.assertNotIn("CLASSES: dict", plain)
        self.assertNotIn("CasingClass", plain)
        self.assertTrue(text.startswith(plain))
        self.assertEqual(pm.readback_faults(plain, bare), [])
        # Gate 7 reads the table: a member changed, or the table gone.
        member = f'\n            "{pins[0]}",\n'
        self.assertEqual(text.count(member), 1)
        for broken in (text.replace(member, f'\n            "{"f" * 64}",\n'),
                       text[:text.index("\n\nclass CasingClass")] + "\n"):
            with self.subTest(broken=broken[-60:]):
                self.assertTrue(pm.readback_faults(broken, families))

    def test_a_class_whose_members_turned_otherwise_is_refused(self):
        families = self.classed_fixture()
        record = next(r for r in families["others"]["cases"] if r["facing"] == "west")
        record["placed_class"] = "d" * 64
        with self.assertRaises(NBTError) as caught:
            pm.compose_proven(families, HEADER)
        pins = sorted({r["pin"] for data in families.values() for r in data["cases"]
                       if r["class"] == "c" * 64})
        mine = record["pin"]
        theirs = next(p for p in pins if p != mine)
        self.assertEqual(str(caught.exception), (
            f"class {'c' * 64}: {theirs} and {mine} were placed facing west as "
            f"{CasedCircuit.turned_digest('west', False)} and {'d' * 64}: the layouts of "
            f"one class turn alike, so these are not of one class")
            if theirs < mine else (
            f"class {'c' * 64}: {mine} and {theirs} were placed facing west as "
            f"{'d' * 64} and {CasedCircuit.turned_digest('west', False)}: the layouts of "
            f"one class turn alike, so these are not of one class"))

    def test_two_passing_members_that_did_not_do_the_same_thing_are_refused(self):
        """The members of a class are blocks of one class with the same
        facts, so two that passed at a frame must have done the same thing
        there: a measure that differs, a scenario of another digest, or
        another set of scenarios, refuses the composition, naming both
        pins."""
        for change, what in (
                ({"measures": {"lit": 3}}, "scenario rest measured nothing in the one and "
                                           "lit 3 in the other"),
                ({"scenario": "a" * 64}, None),
                ({"scenario_name": "other"}, "names")):
            with self.subTest(change=change):
                families = self.classed_fixture()
                record = next(r for r in families["others"]["cases"]
                              if r["facing"] == "south")
                before = record["scenario"]
                record.update(change)
                pins = sorted({r["pin"] for data in families.values()
                               for r in data["cases"] if r["class"] == "c" * 64})
                with self.assertRaises(NBTError) as caught:
                    pm.class_table(families)
                if what is None:
                    ours, theirs = ((before, "a" * 64) if pins[1] == record["pin"]
                                    else ("a" * 64, before))
                    what = f"scenario rest is {ours} in the one and {theirs} in the other"
                elif what == "names":
                    ours, theirs = (("rest", "other") if pins[1] == record["pin"]
                                    else ("other", "rest"))
                    what = f"the one holds the scenarios {ours} and the other {theirs}"
                elif pins[0] == record["pin"]:
                    what = ("scenario rest measured lit 3 in the one and nothing in the "
                            "other")
                self.assertEqual(str(caught.exception), (
                    f"class {'c' * 64}: {pins[0]} and {pins[1]} both passed facing south "
                    f"and did not do the same thing: {what}"))
                with self.assertRaises(NBTError):
                    pm.compose_proven(families, HEADER)
        # A member that failed there is not asked: its class is closed by
        # the proof, not refused here.
        families = self.classed_fixture()
        record = next(r for r in families["others"]["cases"] if r["facing"] == "south")
        record.update(measures={"lit": 3}, verdict="fail", held=0, failures=[
            {"scenario": "rest", "expect": "x", "launch": 1, "repeat": 1, "copy": "c",
             "observed": None, "tick": None}])
        self.assertIn("c" * 64, pm.class_table(families))

    def test_each_shipped_fixture_composes_again_from_its_own_cases(self):
        """Every committed family fixture, its cases shuffled first so no
        order leaks in, composes from its own header, cases and traces to
        its own bytes: the bytes the tool wrote in binary mode, compared
        whole."""
        rng = random.Random(29)
        families = shipped_families()
        self.assertIn("bench", families)
        for family, data in families.items():
            with self.subTest(family=family):
                header = {key: value for key, value in data.items()
                          if key not in ("format", "family", "cases", "traces")}
                records = list(data["cases"])
                rng.shuffle(records)
                text = pm.compose_family(family, header, [],
                                         [(record, data["traces"]) for record in records])
                self.assertEqual(text.encode("utf-8"),
                                 committed(os.path.join(MACHINES, f"{family}.json")))

    def test_the_shipped_table_composes_again_from_the_shipped_fixtures(self):
        """``proven.py`` is ``compose_proven`` over every committed fixture
        and the header they share, byte for byte, and the readback gate
        passes on it: the table answers every case, its play is the
        fixtures' union, and it says no barred word."""
        families = shipped_families()
        headers = {family: {key: data[key] for key in ("game", "data_version", "features",
                                                         "disabled", "bench", "protocol")}
                   for family, data in families.items()}
        self.assertEqual(pm.driver_faults(headers), [])
        text = pm.compose_proven(families, headers["bench"])
        self.assertEqual(text.encode("utf-8"), committed(pm.PROVEN))
        self.assertEqual(pm.readback_faults(text, families), [])

    def test_the_shipped_fixtures_name_one_game_and_the_frozen_driver(self):
        """Every committed fixture names the game, flags and protocol the
        shipped table names, and the driver as it stands: every family is
        vendored from one ``Bench.java``, and a change to it is a rerun of
        every family."""
        for family, data in shipped_families().items():
            with self.subTest(family=family):
                self.assertEqual(
                    (data["format"], data["family"], data["game"], data["data_version"],
                     tuple(data["features"]), tuple(data["disabled"]), data["bench"],
                     data["protocol"]),
                    (1, family, proven.GAME_VERSION, proven.DATA_VERSION, proven.FEATURES,
                     proven.DISABLED, proven.BENCH, gh.PROTOCOL))
        self.assertEqual((proven.GAME_VERSION, proven.DATA_VERSION, proven.FORMAT),
                         ("26.4.1", 5141, 1))
        self.assertEqual(proven.BENCH, pm.bench_digest())

    def test_the_shipped_files_are_written_in_their_format(self):
        """The fixtures' format, read off the committed files rather
        than the composer: each fixture is its own JSON at indent 1,
        keys sorted, and a newline; its cases in rule, hand, ``FACINGS``
        and scenario order; ``"all"`` wherever a case ran every class;
        every trace keyed by its own digest and named by a case. The bench
        keeps its hash samples, one execution of 272 copies, and its
        calibration at the distances the tool measures; the table names
        ``ALL_CLASSES`` wherever a verdict ran every class."""
        every = 0
        for family, data in shipped_families().items():
            with self.subTest(family=family):
                self.assertEqual(committed(os.path.join(MACHINES, f"{family}.json")),
                                 (json.dumps(data, indent=1, sort_keys=True) + "\n")
                                 .encode("utf-8"))
                order = [(c["rule"], c["mirrored"], FACINGS.index(c["facing"]),
                          c["scenario_name"]) for c in data["cases"]]
                self.assertEqual(order, sorted(order))
                named = set()
                for case in data["cases"]:
                    if case["classes"] != "all":
                        self.assertLess(len(set(case["classes"])), 256, case["rule"])
                    named.add(case["trace"])
                    named.update(group["trace"] for group in case["groups"] or ())
                named.discard(None)
                self.assertEqual(named, set(data["traces"]))
                wrong = [digest for digest, trace in data["traces"].items()
                         if pm.trace_digest(trace) != digest]
                self.assertEqual(wrong, [])
            every += sum(1 for found in sc.fixture_verdicts(data).values() for verdict in found
                         if verdict.classes == proven.ALL_CLASSES)
        data = shipped("bench.json")
        self.assertEqual(len(data["hash_samples"]), 256 + pm.SEAMS)
        self.assertEqual({key: sorted(table, key=int) for key, table in
                          data["calibration"].items()},
                         {"without_player": [str(d) for d in pm.ALONE_DISTANCES],
                          "with_player": [str(d) for d in pm.PLAYER_DISTANCES]})
        self.assertEqual(committed(pm.PROVEN).decode("utf-8").count("classes=ALL_CLASSES"),
                         every)


# --------------------------------------------------------------------------
# main(), end to end, over a harness that answers as the driver does
# --------------------------------------------------------------------------

OBSERVER_ON = "minecraft:observer[facing=north,powered=true]"
DUST_LINE = "minecraft:redstone_wire[east=none,north=side,power=0,south=side,west=none]"
CROSS = "minecraft:redstone_wire[east=side,north=side,power=0,south=side,west=side]"


class FakeHarness:
    """``game_harness.run``, answered from scripts: each copy of each case
    as the driver would write it, the calibration all ready."""

    def __init__(self, fired=2, extra=None, race_winner=None, clear_against=False):
        self.fired = fired
        self.extra = extra
        # The item either ticker race's middle hopper takes in every copy:
        # where None, the one template order puts first.
        self.race_winner = race_winner
        # Whether every copy of the clear-order race is won by the piston
        # its site does not predict.
        self.clear_against = clear_against
        self.calls = []
        self.cases = {case.id: case for case in SELF_TESTS}

    def result(self, case_id, run, mode, **body):
        rules = {rule: str(value).lower() for rule, value in gh.BENCH_RULES.items()}
        return {"protocol": 2, "id": case_id, "run": run, "mode": mode,
                "game": VERSION["id"], "data_version": VERSION["world_version"],
                "features": ["minecraft:trade_rebalance", "minecraft:vanilla"],
                "disabled": ["minecraft:minecart_improvements",
                             "minecraft:redstone_experiments"],
                "dimension": "minecraft:overworld", "test_origin": [0, 4, 0],
                "environment": {"rules": rules, "clock": 6000, "raining": False,
                                "thundering": False},
                "faults": [], "players": [], "await": {"ticks": 1, "seconds": 0.1},
                **body}

    def copy(self, case, plan):
        reference = tuple(plan["reference"])
        if case.rule in ("bench.ticker_race", "bench.ticker_race_2"):
            return race_copy(case, reference, self.race_winner or pm.predict_ticker(case),
                             label=plan["label"])
        if case.rule == "bench.clear_order":
            winner = pm.predict_clear(reference)
            if self.clear_against:
                winner = {"down": "north", "north": "down"}[winner]
            return clear_copy(case, reference, winner, label=plan["label"])
        if case.rule == "bench.observer_rest":
            events = [{"tick": 0, "op": "wake", "immediate": [], "settle": [],
                       "pending": 0}]
            if self.extra is not None:  # something more the driver recorded
                events[0]["extra"] = self.extra
        elif case.rule == "bench.observer_fires":
            events = [{"tick": 0, "op": "wake", "settle": [], "pending": 1,
                       "immediate": [{"at": [1, 1, 0], "was": DUST_LINE, "now": CROSS}]},
                      {"tick": 0, "op": "wait_until", "label": "fired", "at": [1, 1, 1],
                       "since": 0, "satisfied": self.fired, "state": OBSERVER_ON}]
        elif case.rule == "bench.lamp_line" and (case.facing, case.mirrored) == FRAMES[0]:
            return driver_copy(case, reference, label=plan["label"],
                               events=toggle_events(),
                               snapshots={"end": snapshot(box(case), 28)})
        else:
            raise AssertionError(f"no script for {case.rule}")
        return driver_copy(case, reference, label=plan["label"], events=events)

    def __call__(self, cases, version="26.4.1", *, repeat=1, keep=False, **_):
        self.calls.append([case.id for case in cases])
        results = {}
        for test in cases:
            if isinstance(test, gh.CalibrationCase):
                clusters = [{"label": c["label"], "ready_tick": 3, "ready_seconds": 0.5,
                             "chunks": len(c["chunks"]), "ticking": len(c["chunks"]),
                             "entities": len(c["chunks"])} for c in test.clusters]
                results[test.id] = [self.result(test.id, 1, "calibrate", clusters=clusters)]
                continue
            case = self.cases[test.id]
            results[test.id] = [
                self.result(test.id, run, "copies", copies=[
                    self.copy(case, plan) for plan in test.runs[run - 1]["copies"]])
                for run in range(1, repeat + 1)]
        return gh.HarnessRun(returncode=0, seconds=0.1, workdir="", results=results)


PISTON_OFF = "minecraft:piston[extended=false,facing=east]"
PISTON_ON = "minecraft:piston[extended=true,facing=east]"
HEAD = "minecraft:piston_head[facing=east,short=false,type=normal]"
GRANITE = "minecraft:polished_granite"
AIR = "minecraft:air"


class StubPushSet(NamedTuple):
    """The stub model's travel: the cells its ``apply`` writes."""
    piston: tuple
    cells: tuple
    to_push: tuple = ()


class StubBlocked(NamedTuple):
    piston: tuple
    reason: str
    at: tuple
    block: object = None


class StubUnknown(NamedTuple):
    reasons: tuple


class StubMotion:
    """``heaton_voxel.craft.motion`` as gate 8 calls it, answered from a
    table, ``{(piston, extending): answer}``: a callable answer is asked of
    the view first, a ``{cell: state}`` mapping is a ``StubPushSet`` whose
    ``apply`` writes those cells, anything else is returned as it is. Every ask is recorded with the base's state as the
    view held it."""

    PushSet = StubPushSet
    Blocked = StubBlocked

    def __init__(self, answers):
        self.answers = dict(answers)
        self.asked = []

    def resolve(self, view, piston, *, extending):
        piston = tuple(piston)
        self.asked.append((piston, extending, str(view.state(piston))))
        found = self.answers[(piston, extending)]
        if callable(found):
            found = found(view)
        if isinstance(found, dict):
            return StubPushSet(piston, tuple(sorted(found.items())),
                               tuple(sorted(found))[:1])
        return found

    @staticmethod
    def apply(view, pushset):
        return dict(pushset.cells)


#: The stub model's answers for the plain rig: the piston at (1, 1, 1)
#: pushes the granite at (2, 1, 1) east and leaves it on the way back.
EXTENDS = {(1, 1, 1): PISTON_ON, (2, 1, 1): HEAD, (3, 1, 1): GRANITE}
RETRACTS = {(1, 1, 1): PISTON_OFF, (2, 1, 1): AIR}
#: The game's poses of it, as the cells over the layout as placed.
OUT = {(0, 1, 1): LEVER_ON, (1, 1, 1): PISTON_ON, (2, 1, 1): HEAD, (3, 1, 1): GRANITE}
BACK = {(0, 1, 1): LEVER_OFF, (1, 1, 1): PISTON_OFF, (2, 1, 1): AIR, (3, 1, 1): GRANITE}


def piston_case(*steps, family="stubs", rule="part_test", cells=None, frame=FRAMES[0],
                expect="pass"):
    """A lever at (0, 1, 1) and a piston at (1, 1, 1) facing east before
    polished granite, in a box four rows tall, and by default ``toggle``
    written on ``Still``: out and back, a pose after each."""
    layout = pm._layout((5, 4, 3), cells or {
        (0, 1, 1): LEVER_OFF, (1, 1, 1): PISTON_OFF, (2, 1, 1): GRANITE}, DV)
    steps = steps or (Wake(), Use((0, 1, 1)), Still(timeout=20, name="extended"),
                      Snapshot("out"), Use((0, 1, 1)), Still(timeout=20, name="retracted"),
                      Snapshot("back"))
    return pm.compile_layout_cases(rule, family, layout, (Scenario("toggle", steps),),
                                   expect=expect, frames=(frame,))[0]


#: The events a copy of ``piston_case``'s ``toggle`` records: the lever at
#: 20, the box still at 23, the lever again at 24, still at 27.
TOGGLE_EVENTS = (
    {"tick": 0, "op": "wake", "immediate": [], "settle": [], "pending": 0},
    {"tick": 20, "op": "use", "at": [0, 1, 1], "done": True, "found": LEVER_OFF},
    {"tick": 20, "op": "still", "label": "extended", "since": 20, "satisfied": 23,
     "moving": 0, "pending": 0},
    {"tick": 24, "op": "use", "at": [0, 1, 1], "done": True, "found": LEVER_ON},
    {"tick": 24, "op": "still", "label": "retracted", "since": 24, "satisfied": 27,
     "moving": 0, "pending": 0})


def toggle_copy(case, out=None, back=None):
    """One copy of ``piston_case``'s ``toggle`` as the driver writes it,
    its poses read a tick after each ``Still``."""
    return driver_copy(case, interior_reference(case), events=TOGGLE_EVENTS, snapshots={
        "out": snapshot(box(case, OUT if out is None else out), 24),
        "back": snapshot(box(case, BACK if back is None else back), 28)})


class MotionHarness(FakeHarness):
    """The fake harness, answering one motion case's copies from a script:
    every copy the same events and snapshots."""

    def __init__(self, case, events, snapshots):
        super().__init__()
        self.case, self.events, self.snapshots = case, events, snapshots
        self.cases[case.id] = case

    def copy(self, case, plan):
        if case.id != self.case.id:
            return super().copy(case, plan)
        return driver_copy(case, tuple(plan["reference"]), label=plan["label"],
                           events=self.events, snapshots=self.snapshots)


class TilingComposeTests(unittest.TestCase):
    """The tiling keys of a record of a tiled circuit, and ``TILINGS``
    composed from them (DESIGN G4, the probe's half)."""

    IRON = ("minecraft:iron_ingot",)
    GOLD = ("minecraft:gold_ingot",)

    def judgments(self, circuit, rule, frames=FRAMES[:2], family="tiled"):
        cases = pm.compile_circuit_cases(rule, family, circuit,
                                         (Scenario("rest", (Wake(),)),),
                                         expect="pass", frames=frames)
        return [pm.judge(case, [(1, 1, {"copies": [driver_copy(
            case, (0, 5, 0), label="c000", events=[dict(WOKEN)])]})]) for case in cases]

    def failed(self, record):
        """``record`` as a case that failed in its one copy."""
        record.update(verdict="fail", held=0, failures=[
            {"scenario": "rest", "expect": "the wake", "launch": 1, "repeat": 1,
             "copy": "c000", "observed": None, "tick": None}])

    def tiled_fixture(self, frames=FRAMES[:2]):
        """One tiling at counts 1, 2 and 3 in one family, a fourth layout of
        no tiling beside it: count 1 holding iron, count 2 iron and gold,
        count 3 gold, gold and nothing."""
        circuits = {1: TiledCircuit(1, (self.IRON,)),
                    2: TiledCircuit(2, (self.IRON, self.GOLD)),
                    3: TiledCircuit(3, (self.GOLD, self.GOLD, ()))}
        judgments = []
        for count, circuit in circuits.items():
            judgments += self.judgments(circuit, f"tiled_{count}", frames=frames)
        judgments += self.judgments(stub_circuit(), "untiled", frames=frames)
        data = json.loads(pm.compose_family("tiled", HEADER, judgments))
        pins = {count: circuit.layout_digest() for count, circuit in circuits.items()}
        return data, pins

    def test_a_record_of_a_tiled_circuit_carries_its_tiling(self):
        """Where a circuit declares tiles, each record carries its tiling
        digest, the placed one at its frame, its count of units and each
        unit's filling of the item class, which the readers read back as
        ``CaseRecord.tiling``, ``placed_tiling``, ``tiles`` and ``items``;
        a circuit declaring none writes none of the four, and a layout
        compiled after a tiled circuit under its case id carries none of
        its tiling."""
        circuit = TiledCircuit(3, (self.GOLD, (), self.IRON + self.GOLD))
        judgments = self.judgments(circuit, "tiled_3")
        records = [pm.case_record(j) for j in judgments]
        self.assertEqual(
            [(r["tiling"], r["placed_tiling"], r["tiles"], r["items"]) for r in records],
            [("d" * 64, TiledCircuit.turned_digest(facing, mirrored), 3,
              [["minecraft:gold_ingot"], [],
               ["minecraft:gold_ingot", "minecraft:iron_ingot"]])
             for facing, mirrored in FRAMES[:2]])
        read = sc.fixture_cases(json.loads(pm.compose_family("tiled", HEADER, judgments)))
        self.assertEqual([(r.tiling, r.placed_tiling, r.tiles, r.items) for r in read],
                         [("d" * 64, TiledCircuit.turned_digest(facing, mirrored), 3,
                           (self.GOLD, (), ("minecraft:gold_ingot",
                                            "minecraft:iron_ingot")))
                          for facing, mirrored in FRAMES[:2]])
        plain = pm.case_record(self.judgments(stub_circuit(), "untiled")[0])
        self.assertFalse({"tiling", "placed_tiling", "tiles", "items"} & set(plain))
        self.assertEqual(sc.fixture_cases({"format": 1, "family": "tiled", **HEADER,
                                           "cases": [plain], "traces": {}})[0][-4:],
                         (None, None, None, None))
        [case] = pm.compile_circuit_cases("tiled_3", "tiled", circuit,
                                          (Scenario("rest", (Wake(),)),), expect="pass",
                                          frames=FRAMES[:1])
        self.assertIn(case.id, pm._TILING)
        [again] = pm.compile_layout_cases(case.rule, case.family, case.layout,
                                          (case.local,), frames=FRAMES[:1])
        self.assertNotIn(again.id, pm._TILING)

    def test_the_readers_refuse_tiling_keys_that_are_not_whole(self):
        """The four tiling keys are written together or not at all; the
        digests are digests, the count is 1 or more, and ``items`` holds a
        filling of sorted ids a unit, or none."""
        data, _ = self.tiled_fixture(frames=FRAMES[:1])
        record = next(r for r in data["cases"] if r.get("tiling"))
        sc.fixture_cases(data)
        for change, words in (
                ({"items": None}, "are written together, or none is"),
                ({"placed_tiling": None}, "are written together, or none is"),
                ({"tiling": "d" * 63}, "tiling is a digest"),
                ({"tiles": 0}, "tiles is the count of units"),
                ({"tiles": True}, "tiles is the count of units"),
                ({"items": [["minecraft:iron_ingot"], []]}, "holds 2 fillings"),
                ({"items": [["minecraft:iron_ingot", "minecraft:gold_ingot"]]},
                 "items is a list of fillings"),
                ({"items": [["minecraft:iron_ingot", "minecraft:iron_ingot"]]},
                 "items is a list of fillings"),
                ({"items": [[""]]}, "items is a list of fillings")):
            with self.subTest(change=change):
                broken = json.loads(json.dumps(data))
                target = next(r for r in broken["cases"] if r["pin"] == record["pin"])
                target.update(change)
                with self.assertRaises(NBTError) as caught:
                    sc.fixture_cases(broken)
                self.assertIn(words, str(caught.exception))
        # No filling at all is a tiling whose tiles name no item class.
        broken = json.loads(json.dumps(data))
        next(r for r in broken["cases"] if r["pin"] == record["pin"])["items"] = []
        self.assertEqual(sc.fixture_cases(broken)[0].items, ())

    def test_tilings_are_composed_and_read_back_with_a_failing_count(self):
        """``TILINGS`` lists each tiling any record carries, last in the
        table: each count's pin, fails included; its placed tiling digest
        at each frame, in ``FRAMES`` order; and the distinct fillings of the
        layouts that passed at a frame, so a count that failed everywhere
        adds none. Gate 7 holds it, the tiled proof reads it, and its text
        passes the word scan. Fixtures whose records carry no tiling
        compose the text they did."""
        from heaton_voxel.craft.build.machines import proof

        frames = FRAMES[:4]
        self.assertNotEqual(sorted(frames), list(frames))
        data, pins = self.tiled_fixture(frames=frames)
        for record in data["cases"]:
            if record["pin"] == pins[2]:
                self.failed(record)
        families = {"tiled": data}
        text = pm.compose_proven(families, HEADER)
        self.assertLess(text.index("PLAYED: dict"), text.index("TILINGS: dict"))
        self.assertNotIn("CLASSES: dict", text)
        wanted = {"d" * 64: pm.Tiling(
            ((1, pins[1]), (2, pins[2]), (3, pins[3])),
            tuple((facing, mirrored, TiledCircuit.turned_digest(facing, mirrored))
                  for facing, mirrored in frames),
            ((), self.GOLD, self.IRON))}
        self.assertEqual(pm.tiling_table(families), wanted)
        module = pm._composed(text)
        self.assertEqual(module.Tiling._fields, ("counts", "placed", "fillings"))
        self.assertEqual({k: tuple(v) for k, v in module.TILINGS.items()},
                         {k: tuple(v) for k, v in wanted.items()})
        self.assertEqual(pm.readback_faults(text, families), [])
        self.assertEqual(unexcused(scan_source(text, path=pm.PROVEN_PATH)), [])
        # The tiled proof reads the entry, and finds the failing count's
        # verdict where t1 asks for it.
        counts, placed, fillings = proof._tiling_entry(module.TILINGS["d" * 64], "d" * 64)
        self.assertEqual(counts, {1: pins[1], 2: pins[2], 3: pins[3]})
        self.assertEqual(len(placed), 4)
        self.assertEqual(fillings, ((), self.GOLD, self.IRON))
        self.assertEqual({v.outcome for v in module.VERDICTS[pins[2]]}, {"fail"})
        # A count that passed at one frame and failed at another still
        # adds its fillings; one that failed at every frame adds none.
        data, pins = self.tiled_fixture(frames=frames)
        for record in data["cases"]:
            if record["pin"] == pins[2] and record["facing"] != "south":
                self.failed(record)
            if record["pin"] == pins[3]:
                self.failed(record)
        self.assertEqual(pm.tiling_table({"tiled": data})["d" * 64].fillings,
                         (self.GOLD, self.IRON))
        # The tiling keys stripped, the table is what it was before them.
        bare = {"tiled": dict(families["tiled"], cases=[
            {k: v for k, v in r.items()
             if k not in ("tiling", "placed_tiling", "tiles", "items")}
            for r in families["tiled"]["cases"]])}
        plain = pm.compose_proven(bare, HEADER)
        self.assertNotIn("TILINGS", plain)
        self.assertNotIn("class Tiling", plain)
        self.assertTrue(text.startswith(plain))
        self.assertEqual(pm.readback_faults(plain, bare), [])
        self.assertTrue(pm.readback_faults(plain, families))
        # Gate 7 reads the table: a count's pin changed, a filling
        # dropped, or the table gone.
        entry = f'            (2, "{pins[2]}"),\n'
        filling = '            ("minecraft:gold_ingot",),\n'
        for old, new in ((entry, f'            (2, "{"f" * 64}"),\n'),
                         (filling, ""),
                         (text[text.index("\n\nclass Tiling"):], "\n")):
            with self.subTest(old=old[:40]):
                self.assertEqual(text.count(old), 1)
                self.assertTrue(pm.readback_faults(text.replace(old, new), families))
        # And its fields: every value the same, a field renamed.
        with self.subTest(field="fillings"):
            renamed = text
            for old, new in (("    fillings: tuple\n", "    filling: tuple\n"),
                             ("        fillings=(\n", "        filling=(\n")):
                self.assertIn(old, renamed)
                renamed = renamed.replace(old, new)
            self.assertEqual(pm._composed(renamed).Tiling._fields,
                             ("counts", "placed", "filling"))
            self.assertTrue(pm.readback_faults(renamed, families))

    def test_a_tiling_whose_layouts_disagree_is_refused(self):
        """A tiling holds one layout a count, a layout is recorded at one
        count with one set of fillings, and every count turns alike at a
        frame: otherwise the composition is refused, naming the pins."""
        data, pins = self.tiled_fixture()
        other = TiledCircuit(2, (self.IRON, self.GOLD), floor="minecraft:andesite")
        self.assertNotEqual(other.layout_digest(), pins[2])
        data["cases"] += [pm.case_record(j) for j in self.judgments(other, "tiled_2b")]
        first, second = sorted((pins[2], other.layout_digest()))
        with self.assertRaises(NBTError) as caught:
            pm.compose_proven({"tiled": data}, HEADER)
        self.assertEqual(str(caught.exception), (
            f"tiling {'d' * 64}: {first} and {second} are both its layout at 2 "
            f"units: a tiling holds one layout a count"))
        data, pins = self.tiled_fixture()
        record = next(r for r in data["cases"]
                      if r["pin"] == pins[3] and r["facing"] == "west")
        record["placed_tiling"] = "e" * 64
        with self.assertRaises(NBTError) as caught:
            pm.tiling_table({"tiled": data})
        order = sorted(pins.values())
        turned = TiledCircuit.turned_digest("west", False)
        if order[0] == pins[3]:
            pair, digests = (pins[3], order[1]), ("e" * 64, turned)
        else:
            pair, digests = (order[0], pins[3]), (turned, "e" * 64)
        self.assertEqual(str(caught.exception), (
            f"tiling {'d' * 64}: {pair[0]} and {pair[1]} were placed facing west as "
            f"{digests[0]} and {digests[1]}: the tiling text is one at every count, "
            f"so its layouts turn alike"))
        data, pins = self.tiled_fixture()
        record = next(r for r in data["cases"]
                      if r["pin"] == pins[1] and r["facing"] == "west")
        record.update(tiles=3, items=[[], [], []])
        with self.assertRaises(NBTError) as caught:
            pm.tiling_table({"tiled": data})
        self.assertIn(f"the layout {pins[1]} is recorded at 1 units holding "
                      f"[('minecraft:iron_ingot',)] and at 3 units", str(caught.exception))
        # Gate 7 says a refusal as a fault rather than raising.
        data, pins = self.tiled_fixture()
        text = pm.compose_proven({"tiled": data}, HEADER)
        record = next(r for r in data["cases"] if r["pin"] == pins[3])
        record["placed_tiling"] = "e" * 64
        faults = pm.readback_faults(text, {"tiled": data})
        self.assertTrue(any(f.startswith("the fixtures' tilings do not compose")
                            for f in faults))

    def test_the_shipped_table_holds_a_tiling_table_only_where_a_record_carries_one(self):
        """The committed fixtures compose to the committed ``proven.py``
        (``ComposeTests``), and its ``TILINGS`` is there exactly where a
        committed record carries a tiling: before the tiled rules' runs,
        none does, and the table holds none."""
        families = shipped_families()
        text = committed(pm.PROVEN).decode("utf-8")
        carried = pm._carries_tilings(families)
        self.assertEqual("TILINGS: dict" in text, carried)
        self.assertEqual(hasattr(proven, "TILINGS"), carried)
        if carried:
            self.assertEqual({k: tuple(v) for k, v in proven.TILINGS.items()},
                             {k: tuple(v) for k, v in pm.tiling_table(families).items()})


class MotionGateTests(unittest.TestCase):
    """Gate 8, ``motion_faults``, over synthetic traces with a stub motion
    model patched in by name and stub rig tables: each fault 8.1 to 8.10
    from a trace built to show it, by its words -- this code's own -- the
    travels it hands back, and the account it keeps. A lever at (0, 1, 1)
    throws a piston at (1, 1, 1) facing east, which pushes polished granite
    from (2, 1, 1) to (3, 1, 1) and leaves it there on its return; the box
    is four rows tall, so its top row lies outside the footprint."""

    LEVER = (0, 1, 1)

    def setUp(self):
        from heaton_voxel.craft.build.machines import rigs
        self.rigs = rigs
        self.motion = StubMotion({((1, 1, 1), True): EXTENDS,
                                  ((1, 1, 1), False): RETRACTS})

    def case(self, *steps, **given):
        return piston_case(*steps, **given)

    def trace(self, case, poses=None, *, off=1, shots=None, events=None):
        """One copy's trace: each pose ``(name, label, since, satisfied,
        changes)`` a ``still`` event and a snapshot taken ``off`` ticks
        after its satisfaction (one: as the driver takes a pose), the box as
        placed with ``changes`` over it; ``shots`` other snapshots, ``{name:
        (tick, changes)}``."""
        if poses is None:
            poses = (("out", "extended", 20, 23, OUT), ("back", "retracted", 24, 27, BACK))
        found = [dict(WOKEN)] + list(events or ())
        snapshots = {}
        for name, label, since, satisfied, changes in poses:
            found.append({"tick": since, "op": "still", "label": label, "since": since,
                          "satisfied": satisfied, "moving": 0, "pending": 0})
            if satisfied is not None:
                snapshots[name] = snapshot(box(case, changes), satisfied + off)
        for name, (tick, changes) in (shots or {}).items():
            snapshots[name] = snapshot(box(case, changes), tick)
        return pm.normalize(driver_copy(case, interior_reference(case), events=found,
                                        snapshots=snapshots))

    def gate(self, case, *traces, account=None, motion=None):
        judgment = SimpleNamespace(case=case, traces={pm.trace_digest(t): t for t in traces})
        with mock.patch.dict(sys.modules,
                             {"heaton_voxel.craft.motion": motion or self.motion}):
            return pm.motion_faults(judgment, account)

    def test_poses_the_model_agrees_with_give_no_fault_and_their_travels(self):
        """Each pose read a tick after its ``Still`` was satisfied, replayed
        through the model from the layout as placed: no fault, the travels
        in local cells, and the account counting what was compared."""
        case = self.case()
        account = {}
        faults, travels = self.gate(case, self.trace(case), account=account)
        self.assertEqual(faults, [])
        self.assertEqual(travels, (("out", (((1, 1, 1), "extend"),)),
                                   ("back", (((1, 1, 1), "retract"),))))
        self.assertEqual(account, {"cases": 1, "poses": 2, "pairs": 2, "travels": 2,
                                   "none": 0})
        self.assertEqual(pm.account_line(account),
                         "gate 8: 2 travels of 1 cases replayed, 0 still poses with none")
        # The extension is asked over the layout as placed, the return over
        # the pose before it.
        self.assertEqual(self.motion.asked, [((1, 1, 1), True, PISTON_OFF),
                                             ((1, 1, 1), False, PISTON_ON)])
        self.assertEqual(pm.observed_travels({(1, 1, 1): PISTON_OFF}, {(1, 1, 1): PISTON_ON}),
                         (((1, 1, 1), "extend"),))
        self.assertEqual(pm.observed_travels({(1, 1, 1): PISTON_ON}, {(1, 1, 1): AIR}), ())

    def test_a_case_with_no_pose_is_not_asked(self):
        """No pose, no gate: ``([], None)``, the model never imported."""
        case = self.case(Wake(), Use(self.LEVER), Wait(3), Snapshot("out"))
        self.assertEqual(case.scenario.poses(), ())
        account = {}
        with mock.patch.object(pm.importlib, "import_module",
                               side_effect=AssertionError("imported")):
            judgment = SimpleNamespace(case=case, traces={})
            self.assertEqual(pm.motion_faults(judgment, account), ([], None))
        self.assertEqual(account, {})

    def test_8_1_cells_that_changed_block_with_no_piston_seen(self):
        case = self.case()
        moved = {**OUT, (1, 1, 1): PISTON_OFF, (2, 1, 1): AIR}
        faults, travels = self.gate(case, self.trace(
            case, (("out", "extended", 20, 23, moved), ("back", "retracted", 24, 27, moved))))
        self.assertEqual(faults, [
            "part_test (south), pose out: 2 cells changed block with no piston seen to "
            "travel, the first (2, 1, 1) from minecraft:polished_granite to "
            "minecraft:air: a piston that goes out and back between two poses shows none "
            "-- put a Still and a Snapshot after each travel"])
        self.assertEqual(travels, (("out", ()), ("back", ())))

    def test_8_1_excuses_the_cell_a_pulse_writes(self):
        """A ``Pulse``'s cell changes block by the scenario's own doing."""
        case = self.case(Wake(), Pulse((4, 1, 1), 4), Still(timeout=20, name="settled"),
                         Snapshot("out"))
        pulsed = {(4, 1, 1): "minecraft:redstone_block"}
        faults, travels = self.gate(case, self.trace(
            case, (("out", "settled", 20, 20, pulsed),)))
        self.assertEqual((faults, travels), ([], (("out", ()),)))

    def test_8_2_a_travel_the_model_calls_blocked_or_cannot_judge(self):
        case = self.case()
        blocked = StubMotion({((1, 1, 1), True): StubBlocked((1, 1, 1), "start", (2, 1, 1)),
                              ((1, 1, 1), False): RETRACTS})
        faults, _ = self.gate(case, self.trace(case), motion=blocked)
        self.assertEqual(faults, [
            "part_test (south), pose out: the game moved the piston at (1, 1, 1) (extend), "
            "and the motion model calls it blocked: start"])
        unknown = StubMotion({((1, 1, 1), True): EXTENDS,
                              ((1, 1, 1), False): StubUnknown(("a chunk not read",))})
        faults, _ = self.gate(case, self.trace(case), motion=unknown)
        self.assertEqual(faults, [
            "part_test (south), pose back: the game moved the piston at (1, 1, 1) "
            "(retract), and the motion model cannot judge it: a chunk not read"])

    def test_8_3_a_cell_the_game_and_the_model_leave_otherwise(self):
        """Compared whole where the travel moved, at its own cell and where
        the model wrote; the first in (y, z, x) order, and how many."""
        case = self.case()
        far = StubMotion({((1, 1, 1), True): {(1, 1, 1): PISTON_ON, (2, 1, 1): HEAD,
                                              (4, 1, 1): GRANITE},
                          ((1, 1, 1), False): RETRACTS})
        faults, _ = self.gate(case, self.trace(case), motion=far)
        self.assertEqual(faults, [
            "part_test (south), pose out: at (3, 1, 1) the game left "
            "minecraft:polished_granite and the motion model minecraft:air, after extend "
            "at (1, 1, 1); 2 cells differ in all"])
        # A property the travel set: the base, compared whole.
        short = StubMotion({((1, 1, 1), True): {
            **EXTENDS, (2, 1, 1): "minecraft:piston_head[facing=east,short=true,type=normal]"},
            ((1, 1, 1), False): RETRACTS})
        faults, _ = self.gate(case, self.trace(case), motion=short)
        self.assertEqual(faults, [
            f"part_test (south), pose out: at (2, 1, 1) the game left {HEAD} and the "
            f"motion model minecraft:piston_head[facing=east,short=true,type=normal], "
            f"after extend at (1, 1, 1)"])

    def test_8_4_two_travels_whose_order_decides(self):
        """Two pistons out between one pair of poses, each writing one cell:
        the game's pose agrees with one order, and the other ends
        otherwise."""
        cells = {self.LEVER: LEVER_OFF, (1, 1, 0): PISTON_OFF, (1, 1, 2): PISTON_OFF}
        case = self.case(Wake(), Use(self.LEVER), Still(timeout=20, name="extended"),
                         Snapshot("out"), cells=cells)
        both = StubMotion({
            ((1, 1, 0), True): {(1, 1, 0): PISTON_ON, (3, 1, 1): "minecraft:stone"},
            ((1, 1, 2), True): {(1, 1, 2): PISTON_ON, (3, 1, 1): "minecraft:dirt"}})
        out = {(1, 1, 0): PISTON_ON, (1, 1, 2): PISTON_ON, (3, 1, 1): "minecraft:dirt"}
        faults, travels = self.gate(case, self.trace(
            case, (("out", "extended", 20, 23, out),)), motion=both)
        self.assertEqual(faults, [
            "part_test (south), pose out: the order of extend at (1, 1, 0), extend at "
            "(1, 1, 2) decides what moves, and no order is the rule's until a rule declares "
            "its strokes: pose after each"])
        self.assertEqual(travels, (("out", (((1, 1, 0), "extend"), ((1, 1, 2), "extend"))),))
        self.assertEqual([a[:2] for a in both.asked],
                         [((1, 1, 0), True), ((1, 1, 2), True), ((1, 1, 2), True),
                          ((1, 1, 0), True)])
        # Two travels in one pose are two travels in the account.
        account = {}
        self.gate(case, self.trace(case, (("out", "extended", 20, 23, out),)), motion=both,
                  account=account)
        self.assertEqual(account, {"cases": 1, "poses": 1, "pairs": 1, "travels": 2,
                                   "none": 0})

    def test_8_4_an_order_the_model_blocks_ends_otherwise(self):
        """The order the game's pose agrees with replays whole, and the
        reverse is blocked at its first travel: that order does not end as
        the other did, so the order decides."""
        cells = {self.LEVER: LEVER_OFF, (1, 1, 0): PISTON_OFF, (1, 1, 2): PISTON_OFF}
        case = self.case(Wake(), Use(self.LEVER), Still(timeout=20, name="extended"),
                         Snapshot("out"), cells=cells)

        def after_stone(view):
            if str(view.state((3, 1, 1))) == "minecraft:stone":
                return {(1, 1, 2): PISTON_ON, (3, 1, 1): "minecraft:dirt"}
            return StubBlocked((1, 1, 2), "start", (3, 1, 1))

        ordered = StubMotion({
            ((1, 1, 0), True): {(1, 1, 0): PISTON_ON, (3, 1, 1): "minecraft:stone"},
            ((1, 1, 2), True): after_stone})
        out = {(1, 1, 0): PISTON_ON, (1, 1, 2): PISTON_ON, (3, 1, 1): "minecraft:dirt"}
        faults, _ = self.gate(case, self.trace(case, (("out", "extended", 20, 23, out),)),
                              motion=ordered)
        self.assertEqual(faults, [
            "part_test (south), pose out: the order of extend at (1, 1, 0), extend at "
            "(1, 1, 2) decides what moves, and no order is the rule's until a rule declares "
            "its strokes: pose after each"])
        self.assertEqual([a[:2] for a in ordered.asked],
                         [((1, 1, 0), True), ((1, 1, 2), True), ((1, 1, 2), True)])

    def test_8_5_and_8_6_a_block_outside_the_footprint_or_in_the_margin(self):
        case = self.case(Wake(), Snapshot("start"), Use(self.LEVER),
                         Still(timeout=20, name="extended"), Snapshot("out"))
        self.assertEqual((case.reference, case.size), ((0, 0, 0), (5, 2, 3)))
        faults, _ = self.gate(case, self.trace(
            case, (("out", "extended", 20, 23, OUT),),
            shots={"start": (0, {(2, 3, 1): "minecraft:stone"})}))
        self.assertEqual(faults, [
            "part_test (south), snapshot start: minecraft:stone stands at (2, 3, 1), "
            "outside the footprint the hash classes were taken with"])
        faults, _ = self.gate(case, self.trace(
            case, (("out", "extended", 20, 23, OUT),),
            shots={"start": (0, {(-1, 1, 1): "minecraft:stone"})}))
        self.assertEqual(faults, [
            "part_test (south), snapshot start: minecraft:stone stands at (-1, 1, 1), in "
            "the one cell kept inert round the layout: give the layout that cell as "
            "volume"])

    def test_8_7_two_traces_that_show_different_travels_at_a_pose(self):
        case = self.case()
        stuck = self.trace(case, (("out", "extended", 20, 23, OUT),
                                  ("back", "retracted", 24, 27, OUT)))
        faults, _ = self.gate(case, self.trace(case), stuck)
        self.assertEqual(faults, ["part_test (south): its copies showed different "
                                  "travels at pose back"])

    def test_8_7_a_pose_one_copy_read_and_another_did_not_in_either_order(self):
        """Every copy is held, never the first alone: a copy whose last
        ``Still`` was not satisfied read one pose fewer, which is a
        difference whichever of the two traces sorts first, and what the rig
        declares is asked of each, so the faults are the same in both
        orders."""
        case = self.case(family="motion")
        full = self.trace(case)
        declared = {"part_test": (("out", (((1, 1, 1), "extend"),)),
                                  ("back", (((1, 1, 1), "retract"),)))}
        orders = {}
        for since in range(24, 400):
            short = self.trace(case, (("out", "extended", 20, 23, OUT),
                                      ("back", "retracted", since, None, BACK)))
            orders.setdefault(pm.trace_digest(full) < pm.trace_digest(short), short)
            if len(orders) == 2:
                break
        self.assertEqual(set(orders), {True, False})
        wanted = ["part_test (south): its copies showed different travels at pose back",
                  "part_test (south), pose back: the rig says retract at (1, 1, 1) and the "
                  "game showed no pose read"]
        for full_first, short in sorted(orders.items()):
            with self.subTest(full_first=full_first), \
                    mock.patch.object(self.rigs, "MOTION_TRAVELS", declared):
                faults, _ = self.gate(case, full, short)
                self.assertEqual(faults, wanted)

    def test_8_8_a_judge_one_tick_off_on_every_pose_is_a_fault_never_silence(self):
        """A snapshot read at the tick its ``Still`` was satisfied, or two on,
        is no pose: nothing is compared at it, which is the fault, at every
        pose; no travel is handed back and none counted."""
        case = self.case()
        for off in (0, 2):
            with self.subTest(off=off):
                account = {}
                faults, travels = self.gate(case, self.trace(case, off=off),
                                            account=account)
                self.assertEqual(faults, [
                    f"part_test (south), pose out: its Still was satisfied at tick 23 "
                    f"and its snapshot taken at {23 + off}: a pose is read one tick on, "
                    f"so nothing here was compared",
                    f"part_test (south), pose back: its Still was satisfied at tick 27 "
                    f"and its snapshot taken at {27 + off}: a pose is read one tick on, "
                    f"so nothing here was compared"])
                self.assertEqual(travels, ())
                self.assertEqual(self.motion.asked, [])
                self.assertEqual((account["travels"], account["poses"]), (0, 2))

    def test_a_failed_still_ends_the_poses(self):
        """The first ``Still`` not satisfied ends the poses: a pose after it
        is not read, though the copy left its snapshot."""
        case = self.case(Wake(), Use(self.LEVER), Still(timeout=20, name="extended"),
                         Snapshot("out"), Use(self.LEVER),
                         Still(timeout=20, name="retracted"), Snapshot("back"),
                         Use(self.LEVER), Still(timeout=20, name="again"),
                         Snapshot("again"))
        account = {}
        faults, travels = self.gate(case, self.trace(
            case, (("out", "extended", 20, 23, OUT), ("back", "retracted", 24, None, BACK),
                   ("again", "again", 28, 31, OUT))),
            account=account)
        self.assertEqual((faults, travels), ([], (("out", (((1, 1, 1), "extend"),)),)))
        self.assertEqual(account["poses"], 1)

    def test_8_9_a_motion_rigs_poses_against_its_table(self):
        case = self.case(family="motion")
        declared = {"part_test": (("out", (((1, 1, 1), "extend"),)), ("back", ()))}
        with mock.patch.object(self.rigs, "MOTION_TRAVELS", declared):
            faults, _ = self.gate(case, self.trace(case))
        self.assertEqual(faults, ["part_test (south), pose back: the rig says none and "
                                  "the game showed retract at (1, 1, 1)"])
        declared = {"part_test": (("out", (((1, 1, 1), "extend"),)),
                                  ("back", (((1, 1, 1), "retract"),)))}
        with mock.patch.object(self.rigs, "MOTION_TRAVELS", declared):
            self.assertEqual(self.gate(case, self.trace(case))[0], [])
            faults, _ = self.gate(case, self.trace(
                case, (("out", "extended", 20, 23, OUT), ("back", "retracted", 24, None,
                                                          BACK))))
        self.assertEqual(faults, ["part_test (south), pose back: the rig says retract at "
                                  "(1, 1, 1) and the game showed no pose read"])
        with mock.patch.object(self.rigs, "MOTION_TRAVELS", {}):
            faults, _ = self.gate(case, self.trace(case))
        self.assertEqual(faults, ["part_test (south): rigs.MOTION_TRAVELS lists no poses "
                                  "for it, so nothing says what the game should show"])
        declared = {"part_test": (("out", (((1, 1, 1), "extend"),)),)}
        with mock.patch.object(self.rigs, "MOTION_TRAVELS", declared):
            faults, _ = self.gate(case, self.trace(case))
        self.assertEqual(faults, ["part_test (south), pose back: the rig says no such pose "
                                  "and the game showed retract at (1, 1, 1)"])

    def test_8_9_a_catalog_cases_declared_stroke_shown_out_and_back(self):
        case = self.case(family="stubs")
        stroke = SimpleNamespace(name="arm", piston=(1, 1, 1), returns=True)
        held = (("out", "extended", 20, 23, OUT), ("back", "retracted", 24, 27, OUT))
        with mock.patch.dict(pm._STROKES, {case.id: (stroke,)}):
            self.assertEqual(self.gate(case, self.trace(case))[0], [])
            faults, _ = self.gate(case, self.trace(case, held))
            self.assertEqual(faults, ["part_test (south): stroke 'arm' is declared and no "
                                      "pose shows the piston at (1, 1, 1) retract"])
        one_way = SimpleNamespace(name="arm", piston=(1, 1, 1), returns=False)
        with mock.patch.dict(pm._STROKES, {case.id: (one_way,)}):
            self.assertEqual(self.gate(case, self.trace(case, held))[0], [])
        nowhere = SimpleNamespace(name="other", piston=(4, 1, 1), returns=True)
        with mock.patch.dict(pm._STROKES, {case.id: (nowhere,)}):
            faults, _ = self.gate(case, self.trace(case))
        self.assertEqual(faults, ["part_test (south): stroke 'other' is declared and no "
                                  "pose shows the piston at (4, 1, 1) extend"])
        expected_fail = self.case(family="stubs", expect="fail")
        with mock.patch.dict(pm._STROKES, {expected_fail.id: (nowhere,)}):
            self.assertEqual(self.gate(expected_fail, self.trace(expected_fail))[0], [])

    def test_8_9_a_return_counts_only_after_the_stroke_goes_out(self):
        """A piston placed out comes back at the first pose and goes out at
        the second: its retract came before its extend, so the stroke's
        return is shown at no later pose."""
        cells = {self.LEVER: LEVER_ON, (1, 1, 1): PISTON_ON, (2, 1, 1): HEAD}
        case = self.case(Wake(), Use(self.LEVER), Still(timeout=20, name="retracted"),
                         Snapshot("in"), Use(self.LEVER), Still(timeout=20, name="extended"),
                         Snapshot("out"), family="stubs", cells=cells)
        model = StubMotion({((1, 1, 1), False): {(1, 1, 1): PISTON_OFF, (2, 1, 1): AIR},
                            ((1, 1, 1), True): {(1, 1, 1): PISTON_ON, (2, 1, 1): HEAD}})
        trace = self.trace(case, (
            ("in", "retracted", 20, 23, {self.LEVER: LEVER_OFF, (1, 1, 1): PISTON_OFF,
                                         (2, 1, 1): AIR}),
            ("out", "extended", 24, 27, {self.LEVER: LEVER_ON, (1, 1, 1): PISTON_ON,
                                         (2, 1, 1): HEAD})))
        stroke = SimpleNamespace(name="arm", piston=(1, 1, 1), returns=True)
        with mock.patch.dict(pm._STROKES, {case.id: (stroke,)}):
            faults, travels = self.gate(case, trace, motion=model)
        self.assertEqual(travels, (("in", (((1, 1, 1), "retract"),)),
                                   ("out", (((1, 1, 1), "extend"),))))
        self.assertEqual(faults, ["part_test (south): stroke 'arm' is declared and no "
                                  "pose shows the piston at (1, 1, 1) retract"])

    def test_8_9_a_declaration_is_asked_of_a_case_with_no_pose(self):
        """A scenario that reads no pose shows nothing of what was
        declared, which is the fault, never ``[]``: a catalog case expected
        to pass whose circuit declares a stroke is told no pose shows its
        piston go out, and a ``motion`` rig that no pose shows those
        ``rigs.MOTION_TRAVELS`` lists, each in the words of a case whose
        poses show nothing; the model is never imported and the account is
        not touched. A case expected to fail, and one declaring nothing,
        are no fault, as with poses."""
        steps = (Wake(), Use(self.LEVER), Wait(5), Snapshot("out"))
        case = self.case(*steps, family="stubs")
        self.assertEqual(case.scenario.poses(), ())
        stroke = SimpleNamespace(name="arm", piston=(1, 1, 1), returns=True)
        rig = self.case(*steps, family="motion")
        declared = {"part_test": (("out", (((1, 1, 1), "extend"),)),)}
        account = {}

        def unposed(target):
            with mock.patch.object(pm.importlib, "import_module", wraps=pm.importlib
                                   .import_module) as imported:
                found = pm.motion_faults(SimpleNamespace(case=target, traces={}), account)
            self.assertNotIn(mock.call("heaton_voxel.craft.motion"),
                             imported.call_args_list)
            return found

        with mock.patch.dict(pm._STROKES, {case.id: (stroke,)}):
            self.assertEqual(unposed(case), (
                ["part_test (south): stroke 'arm' is declared and no pose shows the "
                 "piston at (1, 1, 1) extend"], None))
        self.assertEqual(unposed(case), ([], None))
        expected_fail = self.case(*steps, family="stubs", expect="fail")
        with mock.patch.dict(pm._STROKES, {expected_fail.id: (stroke,)}):
            self.assertEqual(unposed(expected_fail), ([], None))
        with mock.patch.object(self.rigs, "MOTION_TRAVELS", declared):
            self.assertEqual(unposed(rig), (
                ["part_test (south), pose out: the rig says extend at (1, 1, 1) and the "
                 "game showed no pose read"], None))
        self.assertEqual(account, {})

    def test_a_trace_whose_poses_do_not_read_is_a_fault(self):
        """A trace that left no event for a pose's ``Still``, or no
        snapshot of its name, does not follow the scenario: the fault says
        so, never compares nothing in silence, and that trace is not
        counted."""
        case = self.case()
        no_still = self.trace(case, (("out", "extended", 20, 23, OUT),))
        no_still["snapshots"]["back"] = snapshot(box(case, BACK), 28)
        no_shot = self.trace(case)
        del no_shot["snapshots"]["back"]
        for trace in (no_still, no_shot):
            with self.subTest(snapshots=sorted(trace["snapshots"])):
                account = {}
                faults, travels = self.gate(case, trace, account=account)
                self.assertEqual(len(faults), 1, faults)
                self.assertTrue(faults[0].startswith(
                    "part_test (south): its poses do not read: "), faults)
                self.assertIsNone(travels)
                self.assertEqual(account, {})
        faults, _ = self.gate(case, no_still)
        self.assertEqual(faults, ["part_test (south): its poses do not read: toggle: "
                                  "step 5, still, left no event"])

    def test_8_10_a_travel_the_game_refused_and_its_partner(self):
        """Asked of the layout as placed, extending: the held rig's answer a
        ``Blocked`` with the table's reason and cell, its partner's a
        travel."""
        case = self.case(Wake(), Use(self.LEVER), Still(timeout=20, name="settled"),
                         Snapshot("held"))
        trace = self.trace(case, (("held", "settled", 20, 20, {self.LEVER: LEVER_ON}),))
        blocked = StubBlocked((1, 1, 1), "start", (2, 1, 1))
        # A pose showing no travel is a still pose with none.
        account = {}
        with mock.patch.object(self.rigs, "MOTION_HELD", {"part_test": ("start", (2, 1, 1))}):
            self.gate(case, trace, motion=StubMotion({((1, 1, 1), True): blocked}),
                      account=account)
        self.assertEqual(account, {"cases": 1, "poses": 1, "pairs": 0, "travels": 0,
                                   "none": 1})
        self.assertEqual(pm.account_line(account),
                         "gate 8: 0 travels of 1 cases replayed, 1 still poses with none")
        for answer, held, words in (
                (blocked, {"part_test": ("start", (2, 1, 1))}, []),
                (EXTENDS, {"part_test": ("start", (2, 1, 1))},
                 ["part_test (south): the game held the piston at (1, 1, 1) back and the "
                  "motion model gives a travel moving 1 block, where the rig says blocked "
                  "(start) at (2, 1, 1)"]),
                (StubBlocked((1, 1, 1), "limit", (2, 1, 1)),
                 {"part_test": ("start", (2, 1, 1))},
                 ["part_test (south): the game held the piston at (1, 1, 1) back and the "
                  "motion model gives blocked (limit) at (2, 1, 1), where the rig says "
                  "blocked (start) at (2, 1, 1)"]),
                (StubBlocked((1, 1, 1), "start", (3, 1, 1)),
                 {"part_test": ("start", (2, 1, 1))},
                 ["part_test (south): the game held the piston at (1, 1, 1) back and the "
                  "motion model gives blocked (start) at (3, 1, 1), where the rig says "
                  "blocked (start) at (2, 1, 1)"]),
                (EXTENDS, {"part_test_twin": ("start", (2, 1, 1))}, []),
                (blocked, {"part_test_twin": ("start", (2, 1, 1))},
                 ["part_test (south): the game let the piston at (1, 1, 1) go and the "
                  "motion model gives blocked (start) at (2, 1, 1)"])):
            with self.subTest(held=held, answer=answer), \
                    mock.patch.object(self.rigs, "MOTION_HELD", held):
                motion = StubMotion({((1, 1, 1), True): answer})
                faults, _ = self.gate(case, trace, motion=motion)
                self.assertEqual(faults, words)
                self.assertEqual(motion.asked, [((1, 1, 1), True, PISTON_OFF)])

    def test_cells_are_named_in_the_scenarios_own_in_a_turned_frame(self):
        """Facing west the layout is turned, and every cell a fault names is
        the one the scenario was written in."""
        case = self.case(Wake(), Use(self.LEVER), Still(timeout=20, name="extended"),
                         Snapshot("out"), frame=("west", False))
        where = {pm.local_cell(case, cell): cell
                 for cell in pm._placed_states(case, None, pm._structure_size(case))}
        piston = where[(1, 1, 1)]
        placed = pm._placed_states(case, None, pm._structure_size(case))
        self.assertNotEqual(where[(2, 1, 1)], (2, 1, 1))
        out = {piston: placed[piston].replace("extended=false", "extended=true"),
               where[(2, 1, 1)]: AIR, where[(3, 1, 1)]: GRANITE}
        blocked = StubMotion({(piston, True): StubBlocked(piston, "start", where[(2, 1, 1)])})
        faults, travels = self.gate(case, self.trace(case, (("out", "extended", 20, 23,
                                                             out),)), motion=blocked)
        self.assertEqual(faults, [
            "part_test (west), pose out: the game moved the piston at (1, 1, 1) (extend), "
            "and the motion model calls it blocked: start"])
        self.assertEqual(travels, (("out", (((1, 1, 1), "extend"),)),))
        moved = {where[(2, 1, 1)]: AIR, where[(3, 1, 1)]: GRANITE}
        faults, _ = self.gate(case, self.trace(case, (("out", "extended", 20, 23, moved),)))
        self.assertIn("pose out: 2 cells changed block with no piston seen to travel, the "
                      "first (2, 1, 1) from", faults[0])

    def run_main(self, case, motion, *argv):
        shots = {"out": snapshot(box(case, OUT), 24), "back": snapshot(box(case, BACK), 28)}
        harness = MotionHarness(case, TOGGLE_EVENTS, shots)
        declared = {"part_test": (("out", (((1, 1, 1), "extend"),)),
                                  ("back", (((1, 1, 1), "retract"),)))}

        def rig_cases(data_version=None, *, family=pm.PARTS):
            return (case,) if family == pm.MOTION else ()

        with tempfile.TemporaryDirectory() as scratch, \
                mock.patch.object(pm, "read_version", lambda version: VERSION), \
                mock.patch.object(pm.game_harness, "run", harness), \
                mock.patch.object(pm, "rig_cases", rig_cases), \
                mock.patch.object(self.rigs, "MOTION_TRAVELS", declared), \
                mock.patch.dict(sys.modules, {"heaton_voxel.craft.motion": motion}), \
                mock.patch.object(pm, "FIXTURES", os.path.join(scratch, "machines")), \
                mock.patch.object(pm, "PROVEN", os.path.join(scratch, "proven.py")), \
                mock.patch.object(pm, "PLAYER_REACH", "none"), quiet() as out:
            code = pm.main(["--version", "26.4.1", "--rule", "part_test", "--quick", *argv])
        return code, out.getvalue()

    def test_a_run_with_poses_ends_with_the_account(self):
        """A development run that judged a case with a pose ends with what
        gate 8 compared; a fault of the gate refuses it, and the account
        still ends it."""
        case = self.case(family="motion")
        code, printed = self.run_main(case, self.motion)
        self.assertEqual(code, 0, printed)
        lines = printed.splitlines()
        self.assertEqual(lines[-4], "a development run: nothing written (2 files would change)")
        self.assertEqual(lines[-1],
                         "gate 8: 2 travels of 1 cases replayed, 0 still poses with none")
        # Each file it would write, named with its size.
        self.assertTrue(all(line.startswith("  would write ") and line.endswith(" bytes")
                            for line in lines[-3:-1]), lines[-3:-1])
        blocked = StubMotion({((1, 1, 1), True): StubBlocked((1, 1, 1), "start", (2, 1, 1)),
                              ((1, 1, 1), False): RETRACTS})
        code, printed = self.run_main(case, blocked)
        self.assertEqual(code, 1, printed)
        self.assertIn("  fault: part_test (south), pose out: the game moved the piston at "
                      "(1, 1, 1) (extend), and the motion model calls it blocked: start",
                      printed)
        self.assertEqual(printed.splitlines()[-2:], [
            "refused: 1 faults, nothing written",
            "gate 8: 2 travels of 1 cases replayed, 0 still poses with none"])

    def test_a_motion_model_without_the_names_is_the_fault(self):
        case = self.case()
        faults, travels = self.gate(case, self.trace(case),
                                    motion=SimpleNamespace(resolve=None))
        self.assertEqual(faults, [
            "part_test (south): heaton_voxel.craft.motion has no apply, PushSet, Blocked "
            "yet, so gate 8 replays none of its poses"])
        self.assertIsNone(travels)


#: What the test flyer's flight from rest carries: its eight engine
#: blocks, two halves of two slime blocks, a sticky piston and an observer.
FLYER_CARRIES = ((1, 1, 0), (1, 1, 1), (2, 1, 0), (2, 1, 1), (3, 1, 0),
                 (3, 1, 1), (4, 1, 0), (4, 1, 1))


def flyer_circuit(d=2, *, back=True):
    """A level flying machine laid out as group 4's design lays one, made
    here from parts and no rule, at distance ``d``: obsidian at each end, a
    lever hung on each, a lamp beside the near lever, the engine's eight
    blocks and ``d`` slices of corridor kept for ``flight``; its flight
    ``out`` along +x and, with ``back``, ``back`` after it."""
    from heaton_voxel.craft.build.machines.circuit import HAND, Circuit, Flight, Port
    from heaton_voxel.craft.build.machines.parts import Part
    flights = [Flight("out", "launch",
                      (((2, 1, 1), "extend"), ((2, 1, 1), "drop"),
                       ((4, 1, 0), "extend"), ((4, 1, 0), "retract")),
                      (1, 0, 0), d, carries=FLYER_CARRIES)]
    if back:
        flights.append(Flight("back", "recall",
                              (((d + 3, 1, 0), "extend"), ((d + 3, 1, 0), "drop"),
                               ((d + 1, 1, 1), "extend"), ((d + 1, 1, 1), "retract")),
                              (-1, 0, 0), d, after="out"))
    parts = [Part.block((0, 1, 0), "minecraft:obsidian"),
             Part.lever((0, 1, 1), on="north"), Part.lamp((-1, 1, 1)),
             Part.slime((1, 1, 0)), Part.slime((2, 1, 0)),
             Part.observer((1, 1, 1), watching="west"),
             Part.piston((2, 1, 1), pushing="east", sticky=True),
             Part.piston((3, 1, 0), pushing="west", sticky=True),
             Part.observer((4, 1, 0), watching="east"),
             Part.slime((3, 1, 1)), Part.slime((4, 1, 1)),
             Part.block((d + 5, 1, 1), "minecraft:obsidian"),
             Part.lever((d + 5, 1, 0), on="south")]
    return Circuit(parts, name="flyer",
                   ports=[Port("launch", (0, 1, 1), "south", HAND, stand=(0, -1, 2)),
                          Port("recall", (d + 5, 1, 0), "north", HAND, walked=False)],
                   volume={(x, 1, z): "flight" for x in range(5, d + 5) for z in (0, 1)},
                   flights=flights)


class FlightGateTests(unittest.TestCase):
    """Gate 8 at a flight pose (group 4's DESIGN G4): the test flyer at
    distance 2, compiled by ``compile_circuit_cases``, its traces canned
    here as the game would leave them -- each flight pose the circuit's own
    ``world_flight_pose`` at the flight's last cycle, the lever just used
    left on and the lamp beside the near lever lit, by play -- and replayed
    by the real motion model, ``motion.flight``: what passes, what is fault
    8.11 and what is 8.9, by this code's own words."""

    D = 2

    def compiled(self, steps, *, frame=FRAMES[0], back=True, expect="pass",
                 circuit=None):
        circuit = circuit or flyer_circuit(self.D, back=back)
        case = pm.compile_circuit_cases("flyer", "flyers", circuit,
                                        (Scenario("trip", steps),), expect=expect,
                                        frames=(frame,))[0]
        placed = circuit.turned(Frame((0, 0, 0), frame[0], mirrored=frame[1]))
        low = placed.box()[0]

        def cell(local):
            world = placed.world_cell(local)
            return tuple(w - b for w, b in zip(world, low))

        rest = {tuple(w - b for w, b in zip(world, low)): state
                for world, state in placed.world_cells().items()}

        def pose(flight, k, played=()):
            """The box's changes from rest at ``k`` cycles along
            ``flight``, each local cell of ``played`` with its play
            property set true."""
            cells = {tuple(w - b for w, b in zip(world, low)): state
                     for world, state in placed.world_flight_pose(flight, k).items()}
            changes = {at: AIR for at in rest if at not in cells}
            changes.update({at: pm.state_text(state) for at, state in cells.items()})
            for local, key in played:
                at = cell(local)
                state = rest[at]
                changes[at] = pm.state_text(BlockState(state.name,
                                                       {**state.properties, key: "true"}))
            return changes

        return case, cell, pose

    @staticmethod
    def trip_steps(*names):
        steps = [Wake(), Use((0, 1, 1))]
        for index, name in enumerate(names):
            if index:
                steps.append(Use((7, 1, 0) if index % 2 else (0, 1, 1)))
            steps += [Still(timeout=200, name=f"still{index}"), Snapshot(name)]
        return tuple(steps)

    @staticmethod
    def trace(case, poses):
        """One copy's trace: each pose ``(name, changes)`` a ``still`` event
        satisfied 30 ticks after the last and a snapshot read one tick
        on."""
        events = [dict(WOKEN)]
        snapshots = {}
        tick = 20
        for index, (name, changes) in enumerate(poses):
            events.append({"tick": tick, "op": "still", "label": f"still{index}",
                           "since": tick, "satisfied": tick + 30, "moving": 0,
                           "pending": 0})
            snapshots[name] = snapshot(box(case, changes), tick + 31)
            tick += 32
        return pm.normalize(driver_copy(case, interior_reference(case), events=events,
                                        snapshots=snapshots))

    @staticmethod
    def gate(case, *traces, account=None):
        judgment = SimpleNamespace(case=case, traces={pm.trace_digest(t): t for t in traces})
        return pm.motion_faults(judgment, account)

    LIT = (((0, 1, 1), "powered"), ((-1, 1, 1), "lit"))

    def test_compiling_keeps_the_flights_in_the_layouts_cells(self):
        """``compile_circuit_cases`` keeps each flight turned as the case
        runs: every first-cycle travel's cell holds a sticky piston in the
        turned layout, the step is the frame's, and a schematic the bench
        reads keeps them too."""
        circuit = flyer_circuit(self.D)
        for frame in FRAMES:
            with self.subTest(frame=frame):
                case, cell, _ = self.compiled(self.trip_steps("out"), frame=frame,
                                              circuit=circuit)
                kept = pm._FLIGHTS[case.id]
                self.assertEqual([flight.name for flight in kept], ["out", "back"])
                out = kept[0]
                self.assertEqual(out.cycle[0][0], cell((2, 1, 1)))
                self.assertEqual(out.cycle[2][0], cell((4, 1, 0)))
                self.assertEqual(case.layout.get_block(*out.cycle[0][0]).name,
                                 "minecraft:sticky_piston")
                self.assertEqual(out.step, tuple(a - b for a, b in
                                                 zip(cell((1, 0, 0)), cell((0, 0, 0)))))
                read = pm.compile_circuit_cases(
                    "flyer", "flyers", type(circuit).from_schematic(
                        circuit.to_schematic(DV)),
                    (Scenario("trip", self.trip_steps("out")),), expect="pass",
                    frames=(frame,))[0]
                self.assertEqual(pm._FLIGHTS[read.id], kept)
        bare = pm.compile_layout_cases("flyer", "flyers", case.layout,
                                       (Scenario("trip", self.trip_steps("out")),),
                                       expect="pass", frames=(FRAMES[0],))[0]
        self.assertNotIn(bare.id, pm._FLIGHTS)

    def test_a_flight_the_model_agrees_with_passes_and_is_counted(self):
        """One flight pose, the lever on and the lamp lit by play: no fault,
        no travel, and the account counting one flight and no still pose
        with none."""
        for frame in (FRAMES[0], ("west", True)):
            with self.subTest(frame=frame):
                case, _, pose = self.compiled(self.trip_steps("out"), frame=frame,
                                              back=False)
                account = {}
                faults, travels = self.gate(
                    case, self.trace(case, [("out", pose("out", self.D, self.LIT))]),
                    account=account)
                self.assertEqual(faults, [])
                self.assertEqual(travels, (("out", ()),))
                self.assertEqual(account, {"cases": 1, "poses": 1, "pairs": 0,
                                           "travels": 0, "none": 0, "flights": 1})
                self.assertEqual(pm.account_line(account),
                                 "gate 8: 0 travels of 1 cases replayed, 1 flights, "
                                 "0 still poses with none")

    def test_a_round_trip_passes_with_a_numbered_pose(self):
        """``back_1`` is a flight pose of ``back``: replayed from the pose
        before, where ``out`` left the engine, and back to rest."""
        case, _, pose = self.compiled(self.trip_steps("out", "back_1"))
        account = {}
        faults, travels = self.gate(case, self.trace(case, [
            ("out", pose("out", self.D, self.LIT)),
            ("back_1", pose("back", self.D, self.LIT + (((7, 1, 0), "powered"),)))]),
            account=account)
        self.assertEqual((faults, travels), ([], (("out", ()), ("back_1", ()))))
        self.assertEqual(account["flights"], 2)

    def test_8_11_one_cell_moved_in_its_pose(self):
        case, cell, pose = self.compiled(self.trip_steps("out"), back=False)
        changes = pose("out", self.D, self.LIT)
        changes[cell((3, 1, 1))] = AIR
        faults, _ = self.gate(case, self.trace(case, [("out", changes)]))
        self.assertEqual(faults, [
            "flyer (south), pose out: at (3, 1, 1) the game left minecraft:air and the "
            "motion model minecraft:observer[facing=west,powered=false], after flight "
            "'out'"])

    def test_8_11_the_model_flying_one_cycle_short(self):
        """Declared three cycles where the stop holds the engine after two:
        the cells agree, and the count is the fault."""
        case, cell, pose = self.compiled(self.trip_steps("out"), back=False)
        out = pm._FLIGHTS[case.id][0]
        trace = self.trace(case, [("out", pose("out", self.D, self.LIT))])
        with mock.patch.dict(pm._FLIGHTS, {case.id: (out._replace(cycles=3),)}):
            faults, _ = self.gate(case, trace)
        # The model's own words, their cells the scenario's: the south
        # layout is shifted from them, so a layout cell would read otherwise.
        self.assertNotEqual(cell((4, 1, 1)), (4, 1, 1))
        self.assertEqual(faults, [
            "flyer (south), pose out: flight 'out' is declared to fly 3 cycles to its "
            "stop, and the motion model flies 2 whole cycles, then stops: the line the "
            "piston at (4, 1, 1) pushes meets minecraft:obsidian at (7, 1, 1): it is "
            "IMMOVEABLE"])
        # A twin is held to its cells alone, never to its count.
        twin, _, pose = self.compiled(self.trip_steps("out"), back=False, expect="fail")
        out = pm._FLIGHTS[twin.id][0]
        trace = self.trace(twin, [("out", pose("out", self.D, self.LIT))])
        with mock.patch.dict(pm._FLIGHTS, {twin.id: (out._replace(cycles=3),)}):
            self.assertEqual(self.gate(twin, trace)[0], [])

    def played(self, case, cell, *, gone=()):
        """The box at rest with only play moved -- the lever on, the lamp
        lit -- and each local cell of ``gone`` air: a game that never
        flew."""
        changes = {}
        for local, key in self.LIT:
            state = case.layout.get_block(*cell(local))
            changes[cell(local)] = pm.state_text(BlockState(
                state.name, {**state.properties, key: "true"}))
        changes.update({cell(local): AIR for local in gone})
        return changes

    def test_8_11_compares_every_cell_the_model_wrote(self):
        """A game that never flew moves no block id, so only the cells the
        model's flight wrote can fault it: twelve, the first named in
        ``(y, z, x)`` order. With the lamp gone too, thirteen, and still
        the first of them so: in the scenario's ``(x, y, z)`` order the
        lamp's cell, ``(-1, 1, 1)``, would come first."""
        case, cell, _ = self.compiled(self.trip_steps("out"), back=False)
        for gone, count in (((), 12), (((-1, 1, 1),), 13)):
            with self.subTest(gone=gone):
                faults, _ = self.gate(case, self.trace(case, [
                    ("out", self.played(case, cell, gone=gone))]))
                self.assertEqual(faults, [
                    f"flyer (south), pose out: at (1, 1, 0) the game left "
                    f"minecraft:slime_block and the motion model minecraft:air, after "
                    f"flight 'out'; {count} cells differ in all"])

    def test_8_11_leaves_out_a_pulses_cell(self):
        """A cell the scenario pulses differs by play wherever it stands, so
        a powered observer the flight carried into it is no fault; the same
        pose with no pulse there is."""
        observer = (4 + self.D, 1, 0)
        pulsed = (Wake(), Use((0, 1, 1)), Pulse(observer, 2),
                  Still(timeout=200, name="still0"), Snapshot("out"))
        for steps, words in ((pulsed, []), (self.trip_steps("out"), [
                "flyer (south), pose out: at (6, 1, 0) the game left "
                "minecraft:observer[facing=east,powered=true] and the motion model "
                "minecraft:observer[facing=east,powered=false], after flight 'out'"])):
            with self.subTest(pulse=steps is pulsed):
                case, cell, pose = self.compiled(steps, back=False)
                changes = pose("out", self.D, self.LIT)
                changes[cell(observer)] = changes[cell(observer)].replace(
                    "powered=false", "powered=true")
                faults, _ = self.gate(case, self.trace(case, [("out", changes)]))
                self.assertEqual(faults, words)

    def test_8_11_a_torn_flight_of_a_case_expected_to_pass(self):
        """A cycle whose third travel names a cell with no piston tears in
        the first cycle: for a case expected to pass that is 8.11 in the
        model's words, their cells the scenario's; a twin is held to its
        cells alone."""
        for expect in ("pass", "fail"):
            with self.subTest(expect=expect):
                case, cell, pose = self.compiled(self.trip_steps("out"), back=False,
                                                 expect=expect)
                out = pm._FLIGHTS[case.id][0]
                cycle = list(out.cycle)
                cycle[2] = (cell((4, 1, 1)), cycle[2][1])
                trace = self.trace(case, [("out", pose("out", self.D, self.LIT))])
                with mock.patch.dict(pm._FLIGHTS,
                                     {case.id: (out._replace(cycle=tuple(cycle)),)}):
                    faults, _ = self.gate(case, trace)
                self.assertEqual(faults[0],
                                 "flyer (south), pose out: at (1, 1, 0) the game left "
                                 "minecraft:air and the motion model minecraft:slime_block, "
                                 "after flight 'out'; 11 cells differ in all")
                self.assertEqual(faults[1:], [] if expect == "fail" else [
                    "flyer (south), pose out: flight 'out' is declared to fly 2 cycles "
                    "to its stop, and the motion model flies 0 whole cycles, then tears, "
                    "cycle 1, travel 3: no piston stands at (4, 1, 1), where the cycle "
                    "names one: it holds minecraft:slime_block"])

    def test_8_9_a_flight_declared_and_never_posed(self):
        case, _, pose = self.compiled(self.trip_steps("out"))
        faults, _ = self.gate(case, self.trace(case, [("out", pose("out", self.D,
                                                                     self.LIT))]))
        self.assertEqual(faults, [
            "flyer (south): flight 'back' is declared and no pose shows it: read a pose "
            "named 'back', or 'back' and _ and a number, after the Still that ends it"])
        # No pose at all: both are said, the motion model never imported.
        bare, _, _ = self.compiled((Wake(), Use((0, 1, 1)), Wait(80), Snapshot("end")))
        with mock.patch.object(pm.importlib, "import_module",
                               side_effect=AssertionError("imported")):
            faults, travels = self.gate(bare)
        self.assertIsNone(travels)
        self.assertEqual([fault.split(":")[1].strip() for fault in faults],
                         ["flight 'out' is declared and no pose shows it",
                          "flight 'back' is declared and no pose shows it"])
        # A twin is not asked.
        twin, _, _ = self.compiled(self.trip_steps("out"), expect="fail")
        self.assertEqual(self.gate(twin, self.trace(twin, [
            ("out", pose("out", self.D, self.LIT))]))[0], [])

    def test_a_pose_named_for_no_declared_flight_is_an_ordinary_pose(self):
        """``outward`` is no flight pose of ``out``: 8.1 is asked of it."""
        case, _, pose = self.compiled(self.trip_steps("outward"), back=False)
        faults, _ = self.gate(case, self.trace(case, [("outward", pose("out", self.D))]))
        self.assertTrue(faults[0].startswith(
            "flyer (south), pose outward: 12 cells changed block with no piston seen"),
            faults)
        self.assertIn("flight 'out' is declared and no pose shows it", faults[-1])


class TwinFailureTests(unittest.TestCase):
    """Gate 3's clause for the motion twins: each copy's first failure is
    the step, cell and finding ``rigs.MOTION_TWIN_FAILS`` names, or the twin
    shows nothing of what it was built to show. The words are this code's
    own."""

    LEVER = (0, 1, 1)

    def setUp(self):
        from heaton_voxel.craft.build.machines import rigs
        self.rigs = rigs
        layout = pm._layout((5, 2, 3), {self.LEVER: LEVER_OFF, (1, 1, 1): PISTON_OFF,
                                        (2, 1, 1): GRANITE}, DV)
        scenario = Scenario("push", (Wake(), Use(self.LEVER),
                                     Expect((3, 1, 1), block=GRANITE, name="pushed")))
        self.case = pm.compile_layout_cases("part_test_twin", "motion", layout,
                                            (scenario,), expect="fail",
                                            frames=(FRAMES[0],))[0]

    def judged(self, *, done=True, found=AIR):
        events = [dict(WOKEN), {"tick": 20, "op": "use", "at": list(self.LEVER),
                                "done": done, "found": LEVER_OFF if done else AIR},
                  {"tick": 20, "op": "record", "label": "pushed", "at": [3, 1, 1],
                   "state": found}]
        copy = driver_copy(self.case, interior_reference(self.case), events=events)
        return pm.judge(self.case, [(1, 1, {"copies": [copy]})])

    def test_a_twin_failing_where_it_was_built_to_is_no_fault(self):
        table = {"part_test_twin": ("pushed", (3, 1, 1), AIR)}
        with mock.patch.object(self.rigs, "MOTION_TWIN_FAILS", table):
            judgment = self.judged()
            self.assertEqual(judgment.verdict, "fail")
            self.assertEqual(pm.expectation_faults(judgment), ([], []))

    #: The wake's failure in :meth:`wake_judged`, in the judge's words.
    WAKE_SAID = "the wake changed 0 cells, where 3 were asked"

    def wake_judged(self):
        """A twin asking ``wake 3`` of a box the wake changes nothing in."""
        layout = pm._layout((5, 2, 3), {self.LEVER: LEVER_OFF, (1, 1, 1): PISTON_OFF}, DV)
        case = pm.compile_layout_cases("part_test_twin", "motion", layout,
                                       (Scenario("rest", (Wake(changes=3),)),),
                                       expect="fail", frames=(FRAMES[0],))[0]
        return pm.judge(case, [(1, 1, {"copies": [driver_copy(
            case, interior_reference(case), events=[dict(WOKEN)])]})])

    def test_a_twin_built_to_fail_at_its_wake_is_held_to_the_wakes_failure(self):
        """A wake's failure names no cell and records nothing found, its
        words in what it asked: the table says ``("the wake", None,
        <those words>)``, as ``rigs.MOTION_TWIN_FAILS`` writes its two wake
        twins, and a twin whose first failure is another step's is
        refused, its words then the wake's own."""
        judgment = self.wake_judged()
        [(digest, trace)] = judgment.traces.items()
        first = pm._outcome(judgment.case, trace, digest, None).failures[0]
        self.assertEqual((first.step, first.cell, first.found, first.asked),
                         ("the wake", None, None, self.WAKE_SAID))
        with mock.patch.object(self.rigs, "MOTION_TWIN_FAILS",
                               {"part_test_twin": ("the wake", None, self.WAKE_SAID)}):
            self.assertEqual(pm.expectation_faults(judgment), ([], []))
        with mock.patch.object(self.rigs, "MOTION_TWIN_FAILS",
                               {"part_test_twin": ("pushed", (3, 1, 1), AIR)}):
            faults, _ = pm.expectation_faults(judgment)
        self.assertEqual(faults, [
            "part_test_twin (south): built to fail at pushed on (3, 1, 1), and its first "
            "failure is the wake on no cell: the wake changed 0 cells, where 3 were "
            "asked"])

    def test_a_wake_twin_is_held_to_its_count(self):
        """A wake twin failing at its wake by another count than the table's
        shows nothing of what it was built to show, and a table naming no
        words for it holds it to nothing a wake records, so both are
        refused."""
        judgment = self.wake_judged()
        said = "the wake changed 3 cells, first (0, 0, 0) from a to b"
        for found in ("the wake changed 1 cells, where 3 were asked", said, None):
            with self.subTest(found=found), mock.patch.object(
                    self.rigs, "MOTION_TWIN_FAILS",
                    {"part_test_twin": ("the wake", None, found)}):
                faults, _ = pm.expectation_faults(judgment)
                self.assertEqual(faults, [
                    "part_test_twin (south): built to fail at the wake on no cell, and "
                    "its first failure is the wake on no cell: the wake changed 0 "
                    "cells, where 3 were asked"])

    def test_a_twin_failing_at_another_step_is_refused(self):
        table = {"part_test_twin": ("pushed", (3, 1, 1), AIR)}
        with mock.patch.object(self.rigs, "MOTION_TWIN_FAILS", table):
            faults, _ = pm.expectation_faults(self.judged(done=False))
            self.assertEqual(faults, [
                "part_test_twin (south): built to fail at pushed on (3, 1, 1), and its "
                "first failure is the use on (0, 1, 1): minecraft:air"])
            faults, _ = pm.expectation_faults(self.judged(found="minecraft:stone"))
            self.assertEqual(faults, [
                "part_test_twin (south): built to fail at pushed on (3, 1, 1), and its "
                "first failure is pushed on (3, 1, 1): minecraft:stone"])
        table = {"part_test_twin": ("the wake", None, self.WAKE_SAID)}
        with mock.patch.object(self.rigs, "MOTION_TWIN_FAILS", table):
            faults, _ = pm.expectation_faults(self.judged())
        self.assertEqual(faults, [
            "part_test_twin (south): built to fail at the wake on no cell, and its first "
            "failure is pushed on (3, 1, 1): minecraft:air"])
        with mock.patch.object(self.rigs, "MOTION_TWIN_FAILS", {}):
            faults, _ = pm.expectation_faults(self.judged())
        self.assertEqual(faults, ["part_test_twin (south): rigs.MOTION_TWIN_FAILS names no "
                                  "failure it is built to show, so its failing shows "
                                  "nothing"])

    def test_every_distinct_trace_is_held_whichever_sorts_first(self):
        """Two copies of one twin, the one failing where it was built to and
        the other at its use: two distinct traces, and the second's first
        failure is refused whichever of the two digests it is filed under,
        so no copy is held to nothing behind another that sorts first."""
        def events(done):
            return [dict(WOKEN), {"tick": 20, "op": "use", "at": list(self.LEVER),
                                  "done": done, "found": LEVER_OFF if done else AIR},
                    {"tick": 20, "op": "record", "label": "pushed", "at": [3, 1, 1],
                     "state": AIR}]
        judgment = pm.judge(self.case, [(1, 1, {"copies": [
            driver_copy(self.case, interior_reference(self.case, index), events=events(done))
            for index, done in ((0, True), (1, False))]})])
        self.assertEqual(len(judgment.traces), 2)
        first, second = sorted(judgment.traces)
        swapped = judgment._replace(traces={first: judgment.traces[second],
                                            second: judgment.traces[first]})
        words = ["part_test_twin (south): built to fail at pushed on (3, 1, 1), and its "
                 "first failure is the use on (0, 1, 1): minecraft:air"]
        with mock.patch.object(self.rigs, "MOTION_TWIN_FAILS",
                               {"part_test_twin": ("pushed", (3, 1, 1), AIR)}):
            for given in (judgment, swapped):
                with self.subTest(first=given.traces[first] is judgment.traces[first]):
                    self.assertEqual(pm.twin_faults(given), words)
                    self.assertEqual(pm.expectation_faults(given)[0], words)

    def test_the_step_and_the_cell_are_each_held_alone(self):
        """The step is held where the cell and the finding agree -- two
        named expectations of one cell, the copy failing the first, where
        the table names the second -- and the cell where the step and the
        finding agree."""
        scenario = Scenario("push", (Wake(), Use(self.LEVER),
                                     Expect((3, 1, 1), block=GRANITE, name="early"),
                                     Expect((3, 1, 1), block=GRANITE, name="pushed")))
        layout = pm._layout((5, 2, 3), {self.LEVER: LEVER_OFF, (1, 1, 1): PISTON_OFF,
                                        (2, 1, 1): GRANITE}, DV)
        case = pm.compile_layout_cases("part_test_twin", "motion", layout, (scenario,),
                                       expect="fail", frames=(FRAMES[0],))[0]
        events = [dict(WOKEN), {"tick": 20, "op": "use", "at": list(self.LEVER),
                                "done": True, "found": LEVER_OFF}]
        events += [{"tick": 20, "op": "record", "label": label, "at": [3, 1, 1],
                    "state": AIR} for label in ("early", "pushed")]
        judgment = pm.judge(case, [(1, 1, {"copies": [driver_copy(
            case, interior_reference(case), events=events)]})])
        for table, words in (
                (("pushed", (3, 1, 1), AIR),
                 "built to fail at pushed on (3, 1, 1), and its first failure is early on "
                 "(3, 1, 1): minecraft:air"),
                (("early", (2, 1, 1), AIR),
                 "built to fail at early on (2, 1, 1), and its first failure is early on "
                 "(3, 1, 1): minecraft:air")):
            with self.subTest(table=table), mock.patch.object(
                    self.rigs, "MOTION_TWIN_FAILS", {"part_test_twin": table}):
                faults, _ = pm.expectation_faults(judgment)
                self.assertEqual(faults, [f"part_test_twin (south): {words}"])
        with mock.patch.object(self.rigs, "MOTION_TWIN_FAILS",
                               {"part_test_twin": ("early", (3, 1, 1), AIR)}):
            self.assertEqual(pm.expectation_faults(judgment), ([], []))


class MainTests(unittest.TestCase):
    """``main()`` over the fake harness: what it composes, keeps and
    writes, and what it refuses, with every target in a temporary tree."""

    def setUp(self):
        scratch = tempfile.mkdtemp()
        self.addCleanup(lambda: __import__("shutil").rmtree(scratch, True))
        self.fixtures = os.path.join(scratch, "machines")
        self.proven = os.path.join(scratch, "proven.py")

    def main(self, harness, *argv):
        with mock.patch.object(pm, "read_version", lambda version: VERSION), \
                mock.patch.object(pm.game_harness, "run", harness), \
                mock.patch.object(pm, "FIXTURES", self.fixtures), \
                mock.patch.object(pm, "PROVEN", self.proven), \
                mock.patch.object(pm, "PLAYER_REACH", "none"), quiet() as out:
            code = pm.main(["--version", "26.4.1", *argv])
        return code, out.getvalue()

    def bench_fixture(self):
        return os.path.join(self.fixtures, "bench.json")

    def test_a_vendoring_run_writes_the_fixture_and_the_table(self):
        harness = FakeHarness()
        code, printed = self.main(harness, "--rule", "bench.observer_rest")
        self.assertEqual(code, 0, printed)
        self.assertEqual(len(harness.calls), 4)  # two calibrations, two launches
        case = bench("bench.observer_rest")
        table = sc.read_verdicts(self.bench_fixture())
        verdict = table[case.pin][0]
        self.assertEqual((verdict.outcome, verdict.launches, verdict.repeats,
                          verdict.positional, verdict.rule),
                         ("pass", 2, 5, False, "bench.observer_rest"))
        record = sc.read_cases(self.bench_fixture())[0]
        self.assertEqual((record.held, record.copies, record.wake_changes), (10, 10, 0))
        with open(self.bench_fixture(), encoding="utf-8") as handle:
            data = json.load(handle)
        self.assertEqual(data["calibration"]["without_player"],
                         {"16": True, "256": True, "4096": True})
        self.assertEqual(data["bench"], pm.bench_digest())
        self.assertEqual((data["features"], data["disabled"]),
                         (HEADER["features"], HEADER["disabled"]))
        with open(self.proven, encoding="utf-8") as handle:
            module = pm._composed(handle.read())
        self.assertEqual(module.VERDICTS, table)
        self.assertEqual(module.BENCH, pm.bench_digest())
        self.assertIn("wrote", printed)
        code, printed = self.main(FakeHarness(), "--rule", "bench.observer_rest")
        self.assertEqual(code, 0, printed)
        self.assertIn("every file already as composed", printed)

    def test_every_launch_gives_the_server_the_benchs_heap(self):
        """Both calibrations and both launches ask the harness for
        ``SERVER_HEAP``, never the harness's own default, which the first
        launch of a ``--all`` run outgrew on 2026-11-28; and it is more than
        that default."""
        heaps = []
        fake = FakeHarness()

        def harness(cases, version="26.4.1", **options):
            heaps.append(options.get("memory"))
            return fake(cases, version, **options)

        code, printed = self.main(harness, "--rule", "bench.observer_rest")
        self.assertEqual(code, 0, printed)
        self.assertEqual(heaps, [pm.SERVER_HEAP] * 4)

        def size(heap):
            return int(heap[:-1]) << {"K": 10, "M": 20, "G": 30}[heap[-1].upper()]

        self.assertGreater(size(pm.SERVER_HEAP), size(gh.run.__kwdefaults__["memory"]))

    def test_a_later_run_keeps_the_cases_it_did_not_rerun(self):
        self.assertEqual(self.main(FakeHarness(), "--rule", "bench.observer_rest")[0], 0)
        code, printed = self.main(FakeHarness(), "--rule", "bench.observer_fires")
        self.assertEqual(code, 0, printed)
        records = sc.read_cases(self.bench_fixture())
        self.assertEqual([r.rule for r in records],
                         ["bench.observer_fires", "bench.observer_rest"])
        fires = records[0]
        self.assertEqual((fires.verdict, fires.copies, fires.measures, fires.wake_changes),
                         ("pass", 2720, {"fired": 2}, 1))
        self.assertIn("unproven: bench.lamp_line (south) toggle", printed)
        with open(self.proven, encoding="utf-8") as handle:
            module = pm._composed(handle.read())
        # The observer fires two ticks after a wake that records without
        # judging: the wake's doing, so no play. A case whose wake only
        # records teaches the play table nothing.
        self.assertEqual(module.PLAYED, {})
        with open(self.bench_fixture(), encoding="utf-8") as handle:
            data = json.load(handle)
        fired = next(c for c in data["cases"] if c["rule"] == "bench.observer_fires")
        self.assertEqual((fired["played"], fired["build_changes"]), ({}, {}))
        self.assertEqual(module.VERDICTS[bench("bench.observer_fires").pin][0].classes,
                         proven.ALL_CLASSES)

    def test_a_moved_trace_of_this_game_is_refused_unless_replaced(self):
        self.assertEqual(self.main(FakeHarness(), "--rule", "bench.observer_rest")[0], 0)
        with open(self.bench_fixture(), encoding="utf-8") as handle:
            before = handle.read()
        code, printed = self.main(FakeHarness(extra=1), "--rule", "bench.observer_rest")
        self.assertEqual(code, 1, printed)
        self.assertIn("--replace bench.observer_rest:south:rest", printed)
        with open(self.bench_fixture(), encoding="utf-8") as handle:
            self.assertEqual(handle.read(), before)
        code, printed = self.main(FakeHarness(extra=1), "--rule", "bench.observer_rest",
                                  "--replace", "bench.observer_rest:south:rest")
        self.assertEqual(code, 0, printed)
        with open(self.bench_fixture(), encoding="utf-8") as handle:
            data = json.load(handle)
        self.assertEqual(data["traces"][data["cases"][0]["trace"]]["events"][0][2]["extra"],
                         1)

    def test_a_copy_that_never_came_back_refuses(self):
        harness = FakeHarness()
        real = harness.__call__

        def short(tests, *args, **kwargs):
            found = real(tests, *args, **kwargs)
            for results in found.results.values():
                for result in results:
                    if result["mode"] == "copies" and result["run"] == 3:
                        result["copies"] = []
            return found

        code, printed = self.main(short, "--rule", "bench.observer_rest")
        self.assertEqual(code, 1, printed)
        self.assertIn("8 copies came back judged over 2 launches of 4 repeats, and the "
                      "plan stood 10 over 2 of 5", printed)
        self.assertFalse(os.path.exists(self.fixtures))

    def test_the_hash_samples_are_the_lamp_lines_first_execution(self):
        """``bench.json``'s ``hash_samples``: every copy of launch 1, repeat 1
        of ``bench.lamp_line`` facing south -- its reference, and the hash
        and set order the driver recorded there."""
        case = bench("bench.lamp_line")
        with mock.patch.object(pm.game_harness, "run", FakeHarness()), quiet():
            ran = pm.run_launches([case], SimpleNamespace(version="26.4.1"), VERSION, "none",
                                  launches=1, repeats=1, classes=None, seams=pm.SEAMS,
                                  keep=False)
        self.assertEqual(ran["faults"], [])
        self.assertEqual(ran["planned"], {case.id: 256 + pm.SEAMS})
        copies = pm.plan_launch([case], 1, repeats=1, reach="none")[1]["cases"][case.id].runs[0]
        self.assertEqual(len(ran["samples"]), 272)
        self.assertEqual(ran["samples"], [
            [*copy.reference, sc.position_hash(*copy.reference),
             " ".join(sc.wire_set_order(*copy.reference))] for copy in copies])

    def test_the_samples_a_run_took_are_its_fixtures_hash_samples(self):
        # run_launches takes them (above); main hands them to bench.json.
        real = pm.run_launches
        samples = [[1, 5, 1, 1147, "self down up north south west east"]]

        def sampled(*args, **kwargs):
            ran = real(*args, **kwargs)
            ran["samples"] = samples
            return ran

        with mock.patch.object(pm, "run_launches", sampled):
            code, printed = self.main(FakeHarness(), "--rule", "bench.observer_rest")
        self.assertEqual(code, 0, printed)
        with open(self.bench_fixture(), encoding="utf-8") as handle:
            self.assertEqual(json.load(handle)["hash_samples"], samples)

    def test_a_development_run_writes_nothing(self):
        # Fewer seams than the vendoring sixteen would narrow every
        # positional verdict it wrote, and nothing else would notice.
        for argv in (("--quick",), ("--launches", "1"), ("--repeats", "2"),
                     ("--seams", "15"), ("--seams", "0")):
            with self.subTest(argv=argv):
                code, printed = self.main(FakeHarness(), "--rule", "bench.observer_rest",
                                          *argv)
                self.assertEqual(code, 0, printed)
                self.assertIn("a development run: nothing written", printed)
                self.assertFalse(os.path.exists(self.fixtures))
                self.assertFalse(os.path.exists(self.proven))

    def test_a_calibration_that_does_not_support_the_reach_refuses(self):
        harness = FakeHarness()
        real = harness.__call__

        def lonely(tests, *args, **kwargs):
            found = real(tests, *args, **kwargs)
            for results in found.results.values():
                for result in results:
                    for cluster in result.get("clusters") or []:
                        cluster["ready_tick"] = None
            return found

        code, printed = self.main(lonely, "--rule", "bench.observer_rest")
        self.assertEqual(code, 1, printed)
        self.assertIn("the calibration supports PLAYER_REACH None", printed)
        self.assertFalse(os.path.exists(self.fixtures))

    def test_a_calibration_fault_stops_a_vendoring_run_before_its_launches(self):
        # Found in the first minutes, a calibration fault refuses the run
        # there: no case is handed to the harness after it.
        harness = FakeHarness()
        real = harness.__call__
        handed = []

        def starved(tests, *args, **kwargs):
            handed.append([type(t).__name__ for t in tests])
            found = real(tests, *args, **kwargs)
            if any(isinstance(t, gh.CalibrationCase) for t in tests):
                found.faults.append("calibrate_alone: 0 result files, expected 1")
            return found

        code, printed = self.main(starved, "--rule", "bench.observer_rest")
        self.assertEqual(code, 1, printed)
        self.assertIn("refused: calibrate_alone: 0 result files, expected 1", printed)
        self.assertIn("refused before any launch: the calibration did not pass", printed)
        self.assertEqual(handed, [["CalibrationCase"], ["CalibrationCase"]])
        self.assertFalse(os.path.exists(self.fixtures))
        self.assertFalse(os.path.exists(self.proven))

    def test_a_calibration_fault_does_not_stop_a_development_run(self):
        # A run that writes nothing still runs its launches and names the
        # fault at the end, as it always did.
        harness = FakeHarness()
        real = harness.__call__
        handed = []

        def starved(tests, *args, **kwargs):
            handed.append(any(isinstance(t, gh.CalibrationCase) for t in tests))
            found = real(tests, *args, **kwargs)
            if handed[-1]:
                found.faults.append("calibrate_alone: 0 result files, expected 1")
            return found

        code, printed = self.main(starved, "--rule", "bench.observer_rest",
                                  "--launches", "1")
        self.assertIn(False, handed, printed)
        self.assertNotIn("refused before any launch", printed)
        self.assertIn("calibrate_alone: 0 result files, expected 1", printed)

    def test_a_harness_fault_refuses(self):
        harness = FakeHarness()
        real = harness.__call__

        def faulty(tests, *args, **kwargs):
            found = real(tests, *args, **kwargs)
            if not any(isinstance(t, gh.CalibrationCase) for t in tests):
                found.faults.append("m0: 4 result files, expected 5")
            return found

        code, printed = self.main(faulty, "--rule", "bench.observer_rest")
        self.assertEqual(code, 1)
        self.assertIn("m0: 4 result files, expected 5", printed)
        self.assertFalse(os.path.exists(self.fixtures))

    def test_the_ticker_race_is_held_to_template_order(self):
        """``main`` holds every copy of ``bench.ticker_race`` to the winner
        :func:`predict_ticker` names for its frame: copies each frame's
        winner took pass the gate, and copies that all took dirt fault in
        exactly the four frames template order gives the stone, each copy
        named."""
        code, printed = self.main(FakeHarness(), "--rule", "bench.ticker_race", "--quick")
        self.assertEqual(code, 0, printed)
        self.assertIn("a development run: nothing written", printed)
        self.assertNotIn("the middle hopper took", printed)
        code, printed = self.main(FakeHarness(race_winner=DIRT), "--rule",
                                  "bench.ticker_race", "--quick")
        self.assertEqual(code, 1, printed)
        faulted = sorted(line.split(", copy ")[0].split("fault: ")[1]
                         for line in printed.splitlines() if "the middle hopper took" in line)
        self.assertEqual(faulted, sorted(["bench.ticker_race (south)", "bench.ticker_race (west)",
                                          "bench.ticker_race (north, mirrored)",
                                          "bench.ticker_race (east, mirrored)"]))
        self.assertIn("the middle hopper took minecraft:dirt, and template order puts the "
                      "stone hopper first", printed)
        self.assertFalse(os.path.exists(self.fixtures))

    def test_the_second_ticker_race_is_held_to_template_order(self):
        """``main`` holds ``bench.ticker_race_2`` by the same gate as the
        first race: copies that took each frame's predicted item pass, and
        copies that all took dirt fault in exactly the four frames whose
        ``(y, x, z)`` order puts the stone hopper first."""
        code, printed = self.main(FakeHarness(), "--rule", "bench.ticker_race_2", "--quick")
        self.assertEqual(code, 0, printed)
        self.assertNotIn("the middle hopper took", printed)
        code, printed = self.main(FakeHarness(race_winner=DIRT), "--rule",
                                  "bench.ticker_race_2", "--quick")
        self.assertEqual(code, 1, printed)
        faulted = sorted({line.split(", copy ")[0].split("fault: ")[1]
                          for line in printed.splitlines()
                          if "the middle hopper took" in line})
        self.assertEqual(faulted, sorted([
            "bench.ticker_race_2 (south)", "bench.ticker_race_2 (west)",
            "bench.ticker_race_2 (west, mirrored)", "bench.ticker_race_2 (north, mirrored)"]))
        self.assertFalse(os.path.exists(self.fixtures))

    def test_the_clear_order_race_is_held_to_its_prediction(self):
        """``main`` holds every copy of ``bench.clear_order`` to the piston
        :func:`predict_clear` names at its site, which no other gate does,
        since gate 3's verdict check leaves the race to it: copies won as
        predicted pass, and copies won by the other piston are refused in
        :func:`clear_faults`' words."""
        code, printed = self.main(FakeHarness(), "--rule", "bench.clear_order", "--quick")
        self.assertEqual(code, 0, printed)
        self.assertNotIn("split against the prediction", printed)
        code, printed = self.main(FakeHarness(clear_against=True), "--rule",
                                  "bench.clear_order", "--quick")
        self.assertEqual(code, 1, printed)
        self.assertIn("fault: bench.clear_order (south): ", printed)
        self.assertIn("copies split against the prediction, the first ", printed)
        self.assertFalse(os.path.exists(self.fixtures))

    def test_calibrate_alone_writes_only_a_temporary_table(self):
        with mock.patch.object(pm, "read_version", lambda version: VERSION), \
                mock.patch.object(pm.game_harness, "run", FakeHarness()), \
                mock.patch.object(pm, "FIXTURES", self.fixtures), \
                mock.patch.object(pm, "PROVEN", self.proven), quiet() as out:
            self.assertEqual(pm.main(["--version", "26.4.1", "--calibrate"]), 0)
        printed = out.getvalue()
        self.assertIn("supports PLAYER_REACH = 'none'", printed)
        path = printed.split("the table is kept at ")[1].splitlines()[0]
        self.addCleanup(os.remove, path)
        with open(path, encoding="utf-8") as handle:
            kept = json.load(handle)
        self.assertEqual(kept["supports"], "none")
        self.assertEqual(kept["table"]["with_player"]["256"], True)
        self.assertFalse(os.path.exists(self.fixtures))
        self.assertFalse(os.path.exists(self.proven))


class CannedCaptureTests(unittest.TestCase):
    """``--canned`` over a harness whose work directory is built here: what
    it zeroes, and where it writes."""

    def test_the_canned_run_is_written_with_its_times_zeroed(self):
        case = bench("bench.lamp_line")
        work = tempfile.mkdtemp()
        canned = os.path.join(tempfile.mkdtemp(), "canned")
        self.addCleanup(lambda: __import__("shutil").rmtree(os.path.dirname(canned), True))

        def run(tests, version="26.4.1", *, repeat=1, keep=False, memory=None, **_):
            test = tests[0]
            self.assertEqual((test.id, repeat, keep, memory),
                             ("canned", 2, True, pm.SERVER_HEAP))
            gh.write_pack(work, tests, VERSION)
            os.makedirs(os.path.join(work, "in"))
            with open(os.path.join(work, "in", "canned.json"), "w", encoding="utf-8",
                      newline="\n") as handle:
                json.dump(test.scenario(), handle)
            os.makedirs(os.path.join(work, "out"))
            results = []
            for number, plan in enumerate(test.runs, 1):
                copies = []
                for copy_plan in plan["copies"]:
                    copy = lamp_line_copy(case)
                    copy.update(driver_copy(case, tuple(copy_plan["reference"]),
                                            label=copy_plan["label"],
                                            events=copy["events"],
                                            snapshots={"end": copy["snapshots"]["end"]}))
                    copies.append(copy)
                result = FakeHarness().result("canned", number, "copies", copies=copies)
                result["await"] = {"ticks": 512, "seconds": 2.25, "chunks": 4}
                result["test_origin"] = [123, 4, -567]
                with open(os.path.join(work, "out", f"canned#{number}.json"), "w",
                          encoding="utf-8") as handle:
                    json.dump(result, handle, separators=(",", ":"))
                results.append(result)
            with open(os.path.join(work, "report.xml"), "w", encoding="utf-8") as handle:
                handle.write('<testsuite time="4.3" timestamp="2026-11-23T10:00:00">'
                             '<testcase name="heaton_voxel:canned" time="0.7"/>'
                             '<testcase name="heaton_voxel:canned" time="0.8"/>'
                             '</testsuite>\n')
            return gh.HarnessRun(returncode=0, seconds=1.0, workdir=work,
                                 results={"canned": results})

        with mock.patch.object(pm, "read_version", lambda version: VERSION), \
                mock.patch.object(pm.game_harness, "run", run), \
                mock.patch.object(pm, "CANNED", canned), \
                mock.patch.object(pm, "PLAYER_REACH", "none"), quiet() as out:
            self.assertEqual(pm.main(["--version", "26.4.1", "--canned"]), 0, out.getvalue())
        self.assertFalse(os.path.exists(work))
        files = sorted(os.path.relpath(os.path.join(folder, name), canned).replace(os.sep, "/")
                       for folder, _, names in os.walk(canned) for name in names)
        self.assertEqual(files, [
            "in/canned.json", "out/canned#1.json", "out/canned#2.json",
            "pack/heaton_voxel_bench/data/heaton_voxel/structure/canned.nbt",
            "pack/heaton_voxel_bench/data/heaton_voxel/test_environment/bench_0.json",
            "pack/heaton_voxel_bench/data/heaton_voxel/test_instance/canned.json",
            "pack/heaton_voxel_bench/pack.mcmeta", "report.xml"])
        with open(os.path.join(canned, "report.xml"), encoding="utf-8") as handle:
            report = handle.read()
        self.assertNotIn("4.3", report)
        self.assertNotIn("2026", report)
        self.assertEqual(report.count('time="0"'), 3)
        with open(os.path.join(canned, "out", "canned#2.json"), encoding="utf-8") as handle:
            result = json.load(handle)
        self.assertEqual(result["test_origin"], [0, 0, 0])
        self.assertEqual(result["await"], {"ticks": 0, "seconds": 0, "chunks": 0})
        self.assertEqual([c["label"] for c in result["copies"]], ["c000", "c255"])
        with open(os.path.join(canned, "in", "canned.json"), encoding="utf-8") as handle:
            steps = json.load(handle)["steps"]
        self.assertEqual(steps, pm.protocol_steps(pm.toggle()))

    def canned_over(self, copies) -> str:
        """``--canned`` over a harness whose every run places what
        ``copies(plan)`` gives; what it printed. It must refuse, writing
        nothing."""
        canned = os.path.join(tempfile.mkdtemp(), "canned")
        self.addCleanup(lambda: __import__("shutil").rmtree(os.path.dirname(canned), True))

        def run(tests, version="26.4.1", *, repeat=1, keep=False, **_):
            results = [FakeHarness().result("canned", number, "copies", copies=copies(plan))
                       for number, plan in enumerate(tests[0].runs, 1)]
            return gh.HarnessRun(returncode=0, seconds=1.0, workdir=tempfile.mkdtemp(),
                                 results={"canned": results})

        with mock.patch.object(pm, "read_version", lambda version: VERSION), \
                mock.patch.object(pm.game_harness, "run", run), \
                mock.patch.object(pm, "CANNED", canned), \
                mock.patch.object(pm, "PLAYER_REACH", "none"), quiet() as out:
            self.assertEqual(pm.main(["--version", "26.4.1", "--canned"]), 1)
        self.assertFalse(os.path.exists(canned))
        self.assertIn("refused: nothing written", out.getvalue())
        return out.getvalue()

    def test_a_canned_run_the_judge_cannot_read_writes_nothing(self):
        case = bench("bench.lamp_line")
        self.assertIn("the canned case: no copy came back", self.canned_over(lambda plan: []))

        def unpending(plan):
            copies = [driver_copy(case, tuple(c["reference"]), label=c["label"],
                                  events=toggle_events(),
                                  snapshots={"end": snapshot(box(case), 28)})
                      for c in plan["copies"]]
            del copies[0]["events"][0]["pending"]
            return copies

        self.assertIn("the canned case, copy c000 of run 1: toggle: step 0, wake, "
                      "recorded no 'pending'", self.canned_over(unpending))

    def test_the_canned_run_refuses_until_the_reach_is_measured(self):
        with mock.patch.object(pm, "read_version", lambda version: VERSION), \
                mock.patch.object(pm.game_harness, "run", side_effect=AssertionError), \
                mock.patch.object(pm, "PLAYER_REACH", None), quiet() as out:
            self.assertEqual(pm.main(["--version", "26.4.1", "--canned"]), 1)
        self.assertIn("--calibrate", out.getvalue())


class CannedTests(unittest.TestCase):
    """``--canned --check`` over a harness that hands back the committed
    canned run itself, its work directory laid out as the harness leaves
    one, the jar the game it was captured in (:data:`CANNED_VERSION`):
    the capture is held to the committed files byte for byte, and
    nothing is written, whatever it finds."""

    @staticmethod
    def harness(tests, version="26.3", *, repeat=1, keep=False, **_):
        work = tempfile.mkdtemp()
        shutil.copytree(os.path.join(CANNED, "pack"), os.path.join(work, "packs"))
        for part in ("in", "out"):
            shutil.copytree(os.path.join(CANNED, part), os.path.join(work, part))
        shutil.copy(os.path.join(CANNED, "report.xml"), os.path.join(work, "report.xml"))
        return gh.HarnessRun(returncode=0, seconds=1.0, workdir=work,
                             results={"canned": canned_results()})

    @staticmethod
    def contents(root) -> dict:
        found = {}
        for folder, _, names in os.walk(root):
            for name in names:
                path = os.path.join(folder, name)
                with open(path, "rb") as handle:
                    found[os.path.relpath(path, root)] = handle.read()
        return found

    def check(self, canned):
        with mock.patch.object(pm, "read_version", lambda version: CANNED_VERSION), \
                mock.patch.object(pm.game_harness, "run", self.harness), \
                mock.patch.object(pm, "CANNED", canned), \
                mock.patch.object(pm, "PLAYER_REACH", "none"), quiet() as out:
            code = pm.main(["--version", "26.3", "--canned", "--check"])
        return code, out.getvalue()

    def test_the_committed_capture_checks_as_it_stands(self):
        with tempfile.TemporaryDirectory() as scratch:
            canned = os.path.join(scratch, "canned")
            shutil.copytree(CANNED, canned)
            before = self.contents(canned)
            code, printed = self.check(canned)
            self.assertEqual(code, 0, printed)
            self.assertIn(f"every canned file as it stands, {len(before)} files: nothing "
                          f"written", printed)
            self.assertEqual(self.contents(canned), before)

    def test_each_canned_file_the_capture_would_change_is_named(self):
        """A committed file edited and one removed are each named as one the
        capture would change, and the check comes out 1 with the canned
        directory as it found it."""
        with tempfile.TemporaryDirectory() as scratch:
            canned = os.path.join(scratch, "canned")
            shutil.copytree(CANNED, canned)
            with open(os.path.join(canned, "report.xml"), "a", encoding="utf-8") as handle:
                handle.write(" ")
            os.remove(os.path.join(canned, "out", "canned#2.json"))
            before = self.contents(canned)
            code, printed = self.check(canned)
            self.assertEqual(code, 1, printed)
            named = sorted(line.rsplit(os.sep, 1)[-1] for line in printed.splitlines()
                           if "would change:" in line)
            self.assertEqual(named, ["canned#2.json", "report.xml"])
            self.assertIn("the capture would change 2 of the 8 canned files: nothing "
                          "written", printed)
            self.assertEqual(self.contents(canned), before)

    def test_check_checks_the_canned_capture_alone(self):
        with mock.patch.object(pm, "read_version", lambda version: VERSION), \
                mock.patch.object(pm.game_harness, "run", side_effect=AssertionError), \
                contextlib.redirect_stderr(io.StringIO()) as err, \
                self.assertRaises(SystemExit):
            pm.main(["--version", "26.4.1", "--family", "bench", "--check"])
        self.assertIn("--check checks the canned capture", err.getvalue())


# --------------------------------------------------------------------------
# The canned run and the shipped fixtures, read with no game
# --------------------------------------------------------------------------

REPEATER = "minecraft:repeater[delay=1,facing=west,locked=false,powered=false]"


class CannedReportTests(unittest.TestCase):
    """The harness's readers and gate 1 over the canned run, one launch
    of two repeats, and over variants of it built in memory, each of
    which gate 1 must find by itself alone."""

    def test_the_files_are_read_once_and_handed_out_afresh(self):
        """The memos the shipped halves read through stand in for the
        files: every JSON file under ``fixtures/machines/`` parsed as
        ``json.load`` parses it, and the canned run's results as each
        result file parses; each handed out afresh, so what one test
        changes the next never sees."""
        for folder, _, names in os.walk(MACHINES):
            for name in names:
                if name.endswith((".json", ".mcmeta")):
                    path = os.path.join(folder, name)
                    with open(path, encoding="utf-8") as handle:
                        self.assertEqual(shipped(*os.path.relpath(path, MACHINES).split(os.sep)),
                                         json.load(handle), path)
        results = []
        for run in (1, 2):
            with open(os.path.join(CANNED, "out", f"canned#{run}.json"),
                      encoding="utf-8") as handle:
                results.append(json.load(handle))
        handed = canned_run()
        self.assertEqual(handed.results, {"canned": results})
        handed.report[0].failure = "changed"
        handed.results["canned"][0]["copies"].clear()
        shipped("bench.json")["cases"].clear()
        again = canned_run()
        self.assertIsNone(again.report[0].failure)
        self.assertEqual(again.results, {"canned": results})
        self.assertTrue(shipped("bench.json")["cases"])

    def test_the_report_and_the_results_read_as_the_run_wrote_them(self):
        """``read_report`` gives one entry an execution, named exactly,
        neither failed nor skipped, its time zeroed for recapture;
        ``read_results`` the two results by id in run order, each in
        protocol 2 from 26.3, faultless, its two copies at classes 0 and
        255, its origin and await zeroed."""
        report, results = _canned_read()
        self.assertEqual(list(report), [gh.TestReport("heaton_voxel:canned", 0.0)] * 2)
        self.assertEqual(list(results), ["canned"])
        self.assertEqual([result["run"] for result in results["canned"]], [1, 2])
        for result in results["canned"]:
            with self.subTest(run=result["run"]):
                self.assertEqual((result["protocol"], result["id"], result["mode"],
                                  result["game"], result["data_version"],
                                  result["dimension"], result["faults"]),
                                 (2, "canned", "copies", "26.3", 5023, "minecraft:overworld",
                                  []))
                self.assertEqual([copy["label"] for copy in result["copies"]],
                                 ["c000", "c255"])
                self.assertEqual((result["test_origin"], result["await"]),
                                 ([0, 0, 0], {"chunks": 0, "seconds": 0, "ticks": 0}))

    def test_gate_one_finds_nothing_in_the_canned_run(self):
        self.assertEqual(gh.check_run(canned_run(), [canned_test()], 2, CANNED_VERSION),
                         [])
        self.assertEqual([pm.environment_faults(r) for r in canned_results()], [[], []])

    def test_gate_one_finds_each_variant_and_nothing_else(self):
        planned = shipped("canned", "in", "canned.json")["runs"][0]["copies"][1]
        moved = [planned["at"][0], planned["at"][1], planned["at"][2] + 1]

        def misplaced(run):
            run.results["canned"][0]["copies"][1]["at"] = list(moved)

        variants = (
            ("the server's exit", lambda run: setattr(run, "returncode", 1),
             ["the server exited 1"]),
            ("a result file missing", lambda run: run.results["canned"].pop(),
             ["canned: 1 result files, expected 2"]),
            ("a report entry missing", lambda run: run.report.pop(),
             ["canned: 1 entries named heaton_voxel:canned in the server's report, "
              "expected 2"]),
            ("an entry failed", lambda run: setattr(run.report[0], "failure", "timed out"),
             ["heaton_voxel:canned: failed: timed out"]),
            ("an entry skipped", lambda run: setattr(run.report[1], "skipped", "not run"),
             ["heaton_voxel:canned: skipped: not run"]),
            ("a driver fault", lambda run: run.results["canned"][0]["faults"].append(
                "copy c255: 3 cells of its box stood occupied"),
             ["canned#1: copy c255: 3 cells of its box stood occupied"]),
            ("another protocol", lambda run: run.results["canned"][1].update(protocol=1),
             ["canned#2: protocol 1, not 2"]),
            ("another game", lambda run: run.results["canned"][0].update(game="26.2"),
             ["canned#1: the driver ran '26.2' at DataVersion 5023, the jar is '26.3' "
              "at 5023"]),
            ("another DataVersion",
             lambda run: run.results["canned"][1].update(data_version=4903),
             ["canned#2: the driver ran '26.3' at DataVersion 4903, the jar is '26.3' "
              "at 5023"]),
            ("another mode", lambda run: run.results["canned"][0].update(mode="calibrate"),
             ["canned#1: mode 'calibrate', not 'copies'"]),
            ("a copy that stood elsewhere", misplaced,
             [f"canned#1: copy 1 stood as {('c255', moved, planned['reference'])}, "
              f"planned as {('c255', planned['at'], planned['reference'])}"]),
            ("a copy missing", lambda run: run.results["canned"][1]["copies"].pop(),
             ["canned#2: 1 copies placed, 2 planned"]),
            ("results of no case", lambda run: run.results.update(stray=[]),
             ["stray: result files, but no such case was run"]),
            ("an entry of no case",
             lambda run: run.report.append(gh.TestReport("heaton_voxel:stray", 0.0)),
             ["heaton_voxel:stray: in the server's report, but no such case was run"]))
        for name, edit, faults in variants:
            with self.subTest(name):
                run = canned_run()
                edit(run)
                self.assertEqual(gh.check_run(run, [canned_test()], 2, CANNED_VERSION),
                                 faults)

    def test_an_id_inside_another_is_not_that_id(self):
        """``canned`` is inside ``canned_1``: gate 1 counts a case's report
        entries by their whole name, so either case's missing entries are
        found though the other's stand in the report."""
        tests = [canned_test(), canned_test("canned_1")]

        def reported(*names):
            run = canned_run()
            twins = canned_results()
            for result in twins:
                result["id"] = "canned_1"
            run.results["canned_1"] = twins
            run.report = [gh.TestReport(f"heaton_voxel:{name}", 0.0) for name in names]
            return gh.check_run(run, tests, 2, CANNED_VERSION)

        missing = "{0}: 0 entries named heaton_voxel:{0} in the server's report, expected 2"
        self.assertEqual(reported("canned", "canned", "canned_1", "canned_1"), [])
        self.assertEqual(reported("canned_1", "canned_1"), [missing.format("canned")])
        self.assertEqual(reported("canned", "canned"), [missing.format("canned_1")])
        self.assertEqual(reported(*["canned_1"] * 4), [
            missing.format("canned"),
            "canned_1: 4 entries named heaton_voxel:canned_1 in the server's report, "
            "expected 2"])

    def test_the_readers_keep_a_failure_and_refuse_a_misnamed_result(self):
        """The canned files as the game would have written them otherwise:
        an entry that failed keeps its message and time, and a result file
        named for another run than it holds is the harness's fault."""
        with tempfile.TemporaryDirectory() as scratch:
            path = os.path.join(scratch, "report.xml")
            text = committed(os.path.join(CANNED, "report.xml")).decode("utf-8")
            self.assertEqual(text.count('time="0"/>'), 2)
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(text.replace('time="0"/>', 'time="1.5"><failure message='
                                          '"the copy timed out"/></testcase>', 1))
            self.assertEqual(gh.read_report(path), [
                gh.TestReport("heaton_voxel:canned", 1.5, "the copy timed out"),
                gh.TestReport("heaton_voxel:canned", 0.0)])
            out = os.path.join(scratch, "out")
            os.makedirs(out)
            with open(os.path.join(out, "canned#2.json"), "wb") as handle:
                handle.write(committed(os.path.join(CANNED, "out", "canned#1.json")))
            with self.assertRaises(ValueError) as caught:
                gh.read_results(out)
            self.assertIn("holds canned#1", str(caught.exception))


class ServerMemoryTests(unittest.TestCase):
    """A server that runs out of memory, as the harness names it: the first
    ``OutOfMemoryError`` its log holds, with the heap it was started with,
    before the report it never wrote and what gate 1 then finds missing,
    whatever its exit code says. The faults held are the harness's own
    words; the log lines they are read from are the game's own, as the
    first launch of a ``--all`` run at 4G wrote them on 2026-11-28 -- that
    server lost its chunk savers, finished no further test and exited 0 --
    and the line HotSpot wrote, exit 3, when ``EXIT_ON_OUT_OF_MEMORY`` ended
    a server started at -Xmx64M on the same day."""

    #: The game's log where its heap ran out, cut to the lines that say so.
    GAME = ("[01:04:13] [Server thread/INFO]: Running test environment "
            "'heaton_voxel:bench_9' batch 0 (50 tests)...",
            "[01:04:27] [IO-Worker-13/ERROR]: Caught exception in thread "
            "Thread[#86,IO-Worker-13,8,main]",
            "java.lang.OutOfMemoryError: Java heap space",
            "\tat java.base/java.util.ArrayList.grow(ArrayList.java:240)",
            "[01:04:42] [Server thread/ERROR]: Failed to save chunk [2238, 142]",
            "java.util.concurrent.CompletionException: java.lang.OutOfMemoryError: "
            "Java heap space")
    #: The flag's end: HotSpot's own line, the last the server writes.
    ENDED = ("[00:57:06] [Server thread/INFO]: Running test environment "
             "'heaton_voxel:bench_12' batch 0 (50 tests)...",
             "Terminating due to java.lang.OutOfMemoryError: Java heap space")
    #: A launch whose every test ended.
    PASSED = ("[01:18:39] [Server thread/INFO]: ========= 1000 GAME TESTS COMPLETE IN "
              "10.58 min ======================",
              "[01:18:39] [Server thread/INFO]: All 1000 required tests passed :)")
    OUT_OF_HEAP = ("the server ran out of memory with -Xmx4G: java.lang.OutOfMemoryError: "
                   "Java heap space, logged after [01:04:27] [IO-Worker-13/ERROR]")
    NO_REPORT = "the server wrote no report (report.xml): it stopped before its tests ended"

    def test_the_log_names_the_first_out_of_memory_error_and_the_heap(self):
        """``log_faults`` names the first ``OutOfMemoryError`` and the heap:
        the game's trace under the last line stamped before it, HotSpot's
        line where the flag ended the server, an error on a stamped line as
        it stands; in either line ending; a log holding none gives nothing,
        and no log at all is named."""
        stamped = ("[01:30:00] [Server thread/ERROR]: driver error: "
                   "java.lang.OutOfMemoryError: Java heap space")
        logs = (
            ("the game's trace", self.GAME, [self.OUT_OF_HEAP]),
            ("HotSpot's line", self.ENDED,
             ["the server ran out of memory with -Xmx4G: Terminating due to "
              "java.lang.OutOfMemoryError: Java heap space, logged after [00:57:06] "
              "[Server thread/INFO]"]),
            ("a stamped line", self.PASSED[:1] + (stamped,),
             [f"the server ran out of memory with -Xmx4G: {stamped}"]),
            ("first, unstamped", self.GAME[2:3] + self.GAME,
             ["the server ran out of memory with -Xmx4G: java.lang.OutOfMemoryError: "
              "Java heap space"]),
            ("none", self.PASSED, []))
        with tempfile.TemporaryDirectory() as scratch:
            path = os.path.join(scratch, "server.log")
            for name, lines, faults in logs:
                for ending in ("\n", "\r\n"):
                    with self.subTest(name, ending=ending):
                        with open(path, "w", encoding="utf-8", newline="") as handle:
                            handle.write("".join(line + ending for line in lines))
                        self.assertEqual(gh.log_faults(path, "4G"), faults)
            gone = os.path.join(scratch, "gone.log")
            self.assertEqual(gh.log_faults(gone, "4G"), [f"{gone}: the server left no log"])

    def launch(self, cases, lines, code, report=None, **options):
        """``game_harness.run`` over ``cases`` with the server replaced: it
        logs ``lines``, writes ``report`` where one is given and exits
        ``code``. The harness's run, and the command it was handed."""
        commands = []

        def server(command, *, cwd, stdout, **_):
            commands.append(list(command))
            stdout.write("".join(line + "\n" for line in lines))
            if report is not None:
                with open(os.path.join(cwd, "report.xml"), "w", encoding="utf-8") as handle:
                    handle.write(report)
            return SimpleNamespace(returncode=code)

        with mock.patch.object(gh, "game_classpath", lambda version: (["game.jar"], VERSION)), \
                mock.patch.object(gh.subprocess, "run", server):
            harness = gh.run(cases, "26.4.1", **options)
        self.assertEqual(len(commands), 1)
        return harness, commands[0]

    def test_a_server_out_of_memory_is_named_before_what_it_left_undone(self):
        """The server is started with the heap asked for and
        ``EXIT_ON_OUT_OF_MEMORY``, both ahead of the class path. A server
        that ran out of memory and stopped of itself is named first, then
        the report it did not write, then gate 1's own faults -- as the
        first launch of that ``--all`` run did, at exit 0, and as the flag
        ends one, at 3; one that stopped with no report and no such error
        is named for the report alone; one whose tests ended, for nothing."""
        harness, command = self.launch([canned_test()], self.GAME, 0, repeat=2)
        self.assertEqual(harness.faults, [
            self.OUT_OF_HEAP, self.NO_REPORT, "canned: 0 result files, expected 2",
            "canned: 0 entries named heaton_voxel:canned in the server's report, "
            "expected 2"])
        self.assertLess(command.index("-Xmx4G"), command.index("-cp"))
        self.assertLess(command.index(gh.EXIT_ON_OUT_OF_MEMORY), command.index("-cp"))
        harness, command = self.launch([], self.ENDED, 3, tests="minecraft:always_pass",
                                       memory="16G")
        self.assertEqual(harness.faults, [
            "the server ran out of memory with -Xmx16G: Terminating due to "
            "java.lang.OutOfMemoryError: Java heap space, logged after [00:57:06] "
            "[Server thread/INFO]", self.NO_REPORT, "the server exited 3"])
        self.assertLess(command.index("-Xmx16G"), command.index("-cp"))
        self.assertNotIn("-Xmx4G", command)
        harness, _ = self.launch([], self.PASSED[:1], 0, tests="minecraft:always_pass")
        self.assertEqual(harness.faults, [self.NO_REPORT])
        report = ('<testsuite><testcase name="minecraft:always_pass" time="0.5"/>'
                  '</testsuite>\n')
        harness, _ = self.launch([], self.PASSED, 0, report, tests="minecraft:always_pass")
        self.assertEqual((harness.faults, harness.report),
                         ([], [gh.TestReport("minecraft:always_pass", 0.5)]))


class LaunchBoundTests(unittest.TestCase):
    """Each launch's server is stopped at a bound its own plan gives it,
    never at the harness's fixed default: the first ``--all`` over the
    fourteen committed families, 194 and 195 batches and about 363,000
    chunks a launch, was stopped at that default's 1,800 s in both launches
    on 2026-12-01 with about half its cases back, so no run of it could
    ever vendor."""

    #: Launches run to the end, and the one that was stopped: ``(what,
    #: chunks, batches, seconds)``, the seconds each took or, for the one
    #: stopped, about what it needed -- about half its cases back at 1,800 s.
    MEASURED = (("phase 3's --all, launch 1", 144_246, 42, 1183.7),
                ("phase 2's --all, launch 1, first try", 69_797, 26, 633.1),
                ("group 3's gourds at scale, launch 2", 53_383, 56, 636.7),
                ("group 3's canes at scale, launch 2", 41_084, 48, 529.0),
                ("a cane prototype, 32 batches", 1_258, 32, 79.6),
                ("ObserverTap's prototype, 80 batches", 816, 80, 61.4),
                ("group 3's --all, launch 1, stopped", 363_402, 194, 3600.0),
                ("group 3's --all, launch 2, stopped", 364_341, 195, 3600.0))

    @staticmethod
    def plan(chunks, batches):
        return {"chunks": chunks, "batches": {f"heaton_voxel:bench_{i}": [] for i in
                                              range(batches)}}

    def test_every_launch_measured_runs_well_inside_its_bound(self):
        """Every launch measured, at a load of other agents' work, took a
        third of its bound or less, so a machine three times as busy
        still finishes; the two that the fixed default stopped needed
        more than it, which is the fault the bound mends."""
        for what, chunks, batches, seconds in self.MEASURED:
            with self.subTest(what):
                self.assertGreaterEqual(pm.launch_bound(self.plan(chunks, batches)),
                                        3 * seconds)
        stopped = [seconds for what, _, _, seconds in self.MEASURED if "stopped" in what]
        self.assertTrue(stopped)
        self.assertTrue(all(seconds > gh.TIMEOUT for seconds in stopped))

    def test_a_small_launch_keeps_the_harness_bound_and_a_larger_one_grows(self):
        """A plan of nothing has the harness's own bound, which every small
        launch has always run inside; a chunk or a batch more never lowers
        it, and it is a whole number of seconds."""
        self.assertEqual(gh.TIMEOUT, 1800.0)
        self.assertEqual(pm.launch_bound(self.plan(0, 0)), gh.TIMEOUT)
        last = gh.TIMEOUT
        for chunks, batches in ((1, 0), (1, 1), (999, 1), (999, 7), (363_402, 194)):
            bound = pm.launch_bound(self.plan(chunks, batches))
            self.assertGreaterEqual(bound, last)
            self.assertEqual(bound, int(bound))
            last = bound
        self.assertGreater(last, 2 * gh.TIMEOUT)
        self.assertEqual(inspect.signature(gh.run).parameters["timeout"].default, gh.TIMEOUT)

    def test_each_launch_hands_the_harness_the_bound_of_its_own_plan(self):
        """``run_launches`` gives ``game_harness.run`` the bound of the
        plan it launches, launch by launch, and says it on the launch
        line; a dry run prints each launch's bound and launches nothing."""
        fake, given, bounds = FakeHarness(), [], []
        bound_of = pm.launch_bound

        def harness(cases, version="26.4.1", **options):
            # The calibration's two launches keep the harness's own bound.
            if not any(isinstance(case, gh.CalibrationCase) for case in cases):
                given.append(options.get("timeout"))
            return fake(cases, version, **options)

        def recorded(plan):
            bounds.append(bound_of(plan))
            return bounds[-1]

        for argv, launcher in (
                (("--launches", "2", "--repeats", "1"), harness),
                (("--dry-run",), mock.Mock(side_effect=AssertionError))):
            given.clear()
            bounds.clear()
            with self.subTest(argv=argv), tempfile.TemporaryDirectory() as scratch:
                fixtures = os.path.join(scratch, "machines")
                os.makedirs(fixtures)
                with mock.patch.object(pm, "read_version", lambda version: VERSION), \
                        mock.patch.object(pm.game_harness, "run", launcher), \
                        mock.patch.object(pm, "launch_bound", recorded), \
                        mock.patch.object(pm, "FIXTURES", fixtures), \
                        mock.patch.object(pm, "PROVEN", os.path.join(scratch, "proven.py")), \
                        mock.patch.object(pm, "PLAYER_REACH", "none"), quiet() as out:
                    self.assertEqual(pm.main(["--version", "26.4.1", "--rule",
                                              "bench.observer_rest", *argv]), 0)
                printed = out.getvalue()
                self.assertEqual(len(bounds), 2)
                self.assertTrue(all(bound >= gh.TIMEOUT for bound in bounds))
                if launcher is harness:
                    self.assertEqual(given, bounds)
                for launch, bound in enumerate(bounds, 1):
                    self.assertRegex(printed, rf"launch {launch}: .*, bound {bound:.0f} s\n")
                self.assertEqual(os.listdir(fixtures), [])


class PinTests(unittest.TestCase):
    """The verdicts, pinned to their layouts: each self-test rebuilt here,
    in pure Python, finds the verdict the shipped ``proven.py`` holds for
    it; every case of every family fixture -- the bench's, the part rigs',
    the piston rigs', LampSwitch's, HopperRun's, RetractableBridge's,
    PistonDoor's and ItemSorter's, the first group's ObserverTap's,
    NightLights', SwitchedLights', RepeaterClock's, HopperClock's and
    DaylightClock's, the second group's HatchEntrance's, HiddenDoor's,
    PistonDoor3's and CombinationLock's, and the third group's
    SmelterArray's, CaneFarm's and GourdFarm's -- is the case the code compiles
    now, and its record is what its traces, judged again, say, at sites the
    planner stands copies at, its casing class its circuit's or none, and
    its travels what its first trace's poses show; the shipped table names
    the two rules after phase 3, PistonDoor and ItemSorter, the first
    group's six, the second group's four and the third group's three,
    SmelterArray, CaneFarm and GourdFarm, at 26.4 in every frame,
    :data:`SHIPPED_VERDICTS` verdicts over :data:`SHIPPED_LAYOUTS` layouts
    in all; one block changed
    finds no verdict, and says so by name; and a record that keeps no trace
    is let by only where it is a pass that may differ by chance, and
    refused by name wherever a trace would be read."""

    def test_every_self_test_finds_the_verdict_the_fixture_holds(self):
        """Each case ``self_tests()`` builds finds, by its pin and frame,
        the verdict for the rule, turned layout and scenario it is: the
        lamp line a pass in all eight frames over every class, its twin a
        fail, the observer pair passes, the race a fail in the table and
        ``varies`` in the fixture, the ticker race a pass in all eight
        frames, the hopper written at -1 a fail and the one at 0 a pass;
        each two launches of five repeats."""
        records = {(r.rule, r.facing, r.mirrored, r.scenario_name): r
                   for r in sc.fixture_cases(shipped("bench.json"))}
        self.assertEqual(sorted(records), sorted((case.rule, case.facing, case.mirrored,
                                                  case.local.name) for case in SELF_TESTS))
        for case in SELF_TESTS:
            with self.subTest(rule=case.rule, frame=(case.facing, case.mirrored)):
                verdict = sc.verdict_for(case.pin, case.facing, case.mirrored)
                self.assertIsNotNone(verdict, sc.pin_message(case))
                self.assertEqual((verdict.rule, verdict.family, verdict.placed,
                                  verdict.scenarios, verdict.scenario_digests,
                                  verdict.positional),
                                 (case.rule, "bench", case.placed, (case.local.name,),
                                  (case.local.digest(),), case.positional))
                record = records[(case.rule, case.facing, case.mirrored, case.local.name)]
                self.assertEqual(record.verdict, case.expect)
                self.assertEqual(verdict.outcome, "pass" if case.expect == "pass" else "fail")
                self.assertEqual((verdict.launches, verdict.repeats, verdict.game,
                                  verdict.data_version), (pm.LAUNCHES, pm.REPEATS, "26.4.1", 5141))
                if case.positional:
                    self.assertEqual((verdict.classes, len(verdict.seams)),
                                     (proven.ALL_CLASSES, pm.SEAMS))
        self.assertEqual([(v.facing, v.mirrored, v.outcome)
                          for v in sc.verdicts(bench("bench.lamp_line").pin)],
                         [(facing, mirrored, "pass") for facing, mirrored in FRAMES])

    def test_the_shipped_table_names_the_door_and_the_sorter_at_26_4_1(self):
        """Every case PistonDoor's and ItemSorter's catalog samples compile,
        in each of the eight frames -- the door and its twin, the sorter of
        one, two and three kinds and its one slice's twin, 48 in all --
        finds, by its pin and frame, the shipped verdict of its rule and
        family (``doors``, ``sorters``), its turned layout placed and its
        one scenario, a pass for a rule and a fail for a twin, positional at
        every class and sixteen seamed residues, two launches of five
        repeats, run in 26.4 at DataVersion 5141: where
        ``Builder.machine``'s run proofs for the two rules come from. A
        case no verdict pins fails naming the command that runs it.

        The door's cases are chosen by their exact rule names, never by the
        prefix ``piston_door``, which the 3x3 door and its twin
        (``piston_door_3x3``, family ``doors3``) share: those are pinned by
        ``tests/test_group2_runs.py``."""
        families = {"piston_door": "doors", "piston_door_twin": "doors"}
        found = {"doors": 0, "sorters": 0}
        for key, case in sorted(compiled_cases().items()):
            family = families.get(case.rule)
            if family is None and case.rule.startswith("item_sorter"):
                family = "sorters"
            if family is None:
                continue
            with self.subTest(rule=case.rule, frame=(case.facing, case.mirrored)):
                verdict = sc.verdict_for(case.pin, case.facing, case.mirrored)
                self.assertIsNotNone(verdict, sc.pin_message(case))
                self.assertEqual(
                    (verdict.rule, verdict.family, verdict.placed, verdict.scenarios,
                     verdict.scenario_digests, verdict.outcome, verdict.positional,
                     verdict.classes, len(verdict.seams), verdict.launches,
                     verdict.repeats, verdict.game, verdict.data_version),
                    (case.rule, family, case.placed, (case.local.name,),
                     (case.local.digest(),), case.expect, True, proven.ALL_CLASSES,
                     pm.SEAMS, pm.LAUNCHES, pm.REPEATS, "26.4.1", 5141),
                    sc.pin_message(case))
                found[family] += 1
        self.assertEqual(found, {"doors": 16, "sorters": 32})
        self.assertEqual((proven.GAME_VERSION, proven.DATA_VERSION), ("26.4.1", 5141))

    def test_the_shipped_table_names_the_first_groups_six_rules_at_26_4_1(self):
        """Every case the first group's catalog samples compile, in each of
        the eight frames -- ObserverTap's three and their twins
        (``sensors``), NightLights' two and SwitchedLights' one and their
        twins (``lights``), RepeaterClock's two, HopperClock's two and
        DaylightClock by day and at night, and their twins (``clocks``) --
        finds, by its pin and frame, the shipped verdict of its rule and
        family, its turned layout placed and its scenario among the
        verdict's, with that scenario's digest; a pass for a rule and a
        fail for a twin; positional at every class and sixteen seamed
        residues where its layout holds dust, and at every class and no
        residue, one copy an execution covering every site, where it holds
        none; two launches of five repeats, run in 26.4 at DataVersion
        5141. So each family adds the verdicts and layouts
        :data:`GROUP1_FAMILIES` counts, and the shipped table held 523
        verdicts over 243 layouts after it: the 339 over 220 before the
        group, and its 184 over 23 -- which the second group's families,
        the third group's bench self-tests and families, the fourth
        group's families and groups 5's, 6's, 7's and 8's leave as they were
        (:data:`BEFORE_GROUP2`), and the whole table now
        :data:`SHIPPED_VERDICTS` over :data:`SHIPPED_LAYOUTS`. A case no
        verdict pins fails naming the command that runs it."""
        found = {family: 0 for family in GROUP1_FAMILIES}
        pins = {family: set() for family in GROUP1_FAMILIES}
        for key, case in sorted(compiled_cases().items()):
            if case.family not in GROUP1_FAMILIES:
                continue
            with self.subTest(rule=case.rule, frame=(case.facing, case.mirrored),
                              scenario=case.local.name):
                verdict = sc.verdict_for(case.pin, case.facing, case.mirrored)
                self.assertIsNotNone(verdict, sc.pin_message(case))
                self.assertIn(case.local.name, verdict.scenarios, sc.pin_message(case))
                digest = verdict.scenario_digests[verdict.scenarios.index(case.local.name)]
                self.assertEqual(
                    (verdict.rule, verdict.family, verdict.placed, digest,
                     verdict.outcome, verdict.positional, verdict.classes,
                     len(verdict.seams), verdict.launches, verdict.repeats,
                     verdict.game, verdict.data_version),
                    (case.rule, case.family, case.placed, case.local.digest(),
                     case.expect, case.positional, proven.ALL_CLASSES,
                     pm.SEAMS if case.positional else 0, pm.LAUNCHES, pm.REPEATS,
                     "26.4.1", 5141),
                    sc.pin_message(case))
                found[case.family] += 1
                pins[case.family].add(case.pin)
        self.assertEqual(found, {"sensors": 48, "lights": 96, "clocks": 104})
        counted = {family: (sum(len(sc.verdicts(pin)) for pin in pins[family]),
                            len(pins[family])) for family in GROUP1_FAMILIES}
        self.assertEqual(counted, GROUP1_FAMILIES)
        self.assertEqual({v.family for vs in proven.VERDICTS.values() for v in vs}
                         & set(GROUP1_FAMILIES), set(GROUP1_FAMILIES))
        earlier = {pin: found for pin, found in proven.VERDICTS.items()
                   if not {v.family for v in found}
                   & (set(GROUP2_FAMILIES) | set(GROUP3_FAMILIES) | set(GROUP4_FAMILIES)
                      | set(GROUP5_FAMILIES) | set(GROUP6_FAMILIES)
                      | set(GROUP7_FAMILIES) | set(GROUP8_FAMILIES)
                      | set(GROUP9_FAMILIES) | set(GROUP10_FAMILIES)
                      | set(GROUP11_FAMILIES) | set(GROUP12_FAMILIES)
                      | set(GROUP13_FAMILIES) | set(GROUP14_FAMILIES)
                      | set(GROUP15_FAMILIES) | set(GROUP16_FAMILIES)
                      | set(GROUP17_FAMILIES))
                   and not {v.rule for v in found} & set(GROUP3_BENCH_RULES)
                   and before_h1(found)}
        self.assertEqual((sum(len(found) for found in earlier.values()), len(earlier)),
                         BEFORE_GROUP2)
        self.assertEqual((sum(len(found) for found in proven.VERDICTS.values()),
                          len(proven.VERDICTS)), (SHIPPED_VERDICTS, SHIPPED_LAYOUTS))
        self.assertEqual((proven.GAME_VERSION, proven.DATA_VERSION), ("26.4.1", 5141))

    def test_the_shipped_table_names_the_second_groups_four_rules_at_26_4_1(self):
        """Every case the second group's catalog samples compile, in each
        of the eight frames -- HatchEntrance's three and HiddenDoor and
        their twins (``entrances``), PistonDoor3 and its twin (``doors3``),
        CombinationLock's seventeen pairs and its twin (``locks``) -- finds,
        by its pin and frame, the shipped verdict of its rule and family,
        its turned layout placed and its one scenario with that scenario's
        digest; a pass for a rule and a fail for a twin; positional at
        every class and sixteen seamed residues where its layout holds dust
        or a piston (the hatch of width 2 and both doors), and at every
        class and no residue, one copy an execution covering every site,
        where it holds neither (the hatches of width 1 and every lock); two
        launches of five repeats, run in 26.4 at DataVersion 5141. So each
        family adds the verdicts and layouts :data:`GROUP2_FAMILIES`
        counts, no layout of the group's shares a pin with one before it,
        and the shipped table holds :data:`SHIPPED_VERDICTS` verdicts over
        :data:`SHIPPED_LAYOUTS` layouts: the 523 over 243 before the group,
        its 224 over 28, and the third group's two bench self-tests,
        :data:`GROUP3_BENCH` -- :data:`BEFORE_GROUP3` -- the third
        group's families, :data:`GROUP3_FAMILIES`, the fourth group's,
        :data:`GROUP4_FAMILIES`, group 5's, :data:`GROUP5_FAMILIES` --
        :data:`BEFORE_GROUP6` -- group 6's, :data:`GROUP6_FAMILIES` --
        :data:`AFTER_GROUP6` -- group 7's, :data:`GROUP7_FAMILIES` --
        :data:`AFTER_GROUP7` -- and group 8's, :data:`GROUP8_FAMILIES`.
        A case no verdict pins fails naming the
        command that runs it."""
        found = {family: 0 for family in GROUP2_FAMILIES}
        pins = {family: set() for family in GROUP2_FAMILIES}
        positional = {family: set() for family in GROUP2_FAMILIES}
        for key, case in sorted(compiled_cases().items()):
            if case.family not in GROUP2_FAMILIES:
                continue
            with self.subTest(rule=case.rule, frame=(case.facing, case.mirrored),
                              scenario=case.local.name):
                verdict = sc.verdict_for(case.pin, case.facing, case.mirrored)
                self.assertIsNotNone(verdict, sc.pin_message(case))
                self.assertEqual(
                    (verdict.rule, verdict.family, verdict.placed, verdict.scenarios,
                     verdict.scenario_digests, verdict.outcome, verdict.positional,
                     verdict.classes, len(verdict.seams), verdict.launches,
                     verdict.repeats, verdict.game, verdict.data_version),
                    (case.rule, case.family, case.placed, (case.local.name,),
                     (case.local.digest(),), case.expect, case.positional,
                     proven.ALL_CLASSES, pm.SEAMS if case.positional else 0,
                     pm.LAUNCHES, pm.REPEATS, "26.4.1", 5141),
                    sc.pin_message(case))
                found[case.family] += 1
                pins[case.family].add(case.pin)
                if case.positional:
                    positional[case.family].add(case.rule)
        self.assertEqual(found, {"entrances": 64, "doors3": 16, "locks": 144})
        self.assertEqual(positional, {
            "entrances": {"hatch_entrance_iron_2", "hatch_entrance_iron_2_twin",
                          "hidden_door", "hidden_door_twin"},
            "doors3": {"piston_door_3x3", "piston_door_3x3_twin"},
            "locks": set()})
        counted = {family: (sum(len(sc.verdicts(pin)) for pin in pins[family]),
                            len(pins[family])) for family in GROUP2_FAMILIES}
        self.assertEqual(counted, GROUP2_FAMILIES)
        for family, family_pins in pins.items():
            with self.subTest(family=family):
                self.assertEqual({v.family for pin in family_pins
                                  for v in sc.verdicts(pin)}, {family})
        self.assertEqual(
            BEFORE_GROUP3,
            (BEFORE_GROUP2[0] + sum(n for n, _ in GROUP2_FAMILIES.values())
             + GROUP3_BENCH[0],
             BEFORE_GROUP2[1] + sum(n for _, n in GROUP2_FAMILIES.values())
             + GROUP3_BENCH[1]))
        self.assertEqual(
            BEFORE_GROUP4,
            (BEFORE_GROUP3[0] + sum(n for n, _ in GROUP3_FAMILIES.values()),
             BEFORE_GROUP3[1] + sum(n for _, n in GROUP3_FAMILIES.values())))
        self.assertEqual(
            BEFORE_GROUP5,
            (BEFORE_GROUP4[0] + sum(n for n, _ in GROUP4_FAMILIES.values()),
             BEFORE_GROUP4[1] + sum(n for _, n in GROUP4_FAMILIES.values())))
        self.assertEqual(
            BEFORE_GROUP6,
            (BEFORE_GROUP5[0] + sum(n for n, _ in GROUP5_FAMILIES.values()),
             BEFORE_GROUP5[1] + sum(n for _, n in GROUP5_FAMILIES.values())))
        self.assertEqual(
            AFTER_GROUP6,
            (BEFORE_GROUP6[0] + sum(n for n, _ in GROUP6_FAMILIES.values()),
             BEFORE_GROUP6[1] + sum(n for _, n in GROUP6_FAMILIES.values())))
        self.assertEqual(
            AFTER_GROUP7,
            (AFTER_GROUP6[0] + sum(n for n, _ in GROUP7_FAMILIES.values()),
             AFTER_GROUP6[1] + sum(n for _, n in GROUP7_FAMILIES.values())))
        self.assertEqual(
            AFTER_GROUP8,
            (AFTER_GROUP7[0] + sum(n for n, _ in GROUP8_FAMILIES.values()),
             AFTER_GROUP7[1] + sum(n for _, n in GROUP8_FAMILIES.values())))
        self.assertEqual(AFTER_GROUP8, (1493, 366))
        self.assertEqual(AFTER_H1,
                         (AFTER_GROUP8[0] + H1_BENCH[0], AFTER_GROUP8[1] + H1_BENCH[1]))
        self.assertEqual(
            AFTER_GROUP9,
            (AFTER_H1[0] + sum(n for n, _ in GROUP9_FAMILIES.values()),
             AFTER_H1[1] + sum(n for _, n in GROUP9_FAMILIES.values())))
        self.assertEqual(AFTER_GROUP9, (1636, 446))
        self.assertEqual(
            AFTER_GROUP10,
            (AFTER_GROUP9[0] + sum(n for n, _ in GROUP10_FAMILIES.values()),
             AFTER_GROUP9[1] + sum(n for _, n in GROUP10_FAMILIES.values())))
        self.assertEqual(AFTER_GROUP10, (1732, 458))
        self.assertEqual(
            AFTER_GROUP11,
            (AFTER_GROUP10[0] + sum(n for n, _ in GROUP11_FAMILIES.values()),
             AFTER_GROUP10[1] + sum(n for _, n in GROUP11_FAMILIES.values())))
        self.assertEqual(AFTER_GROUP11, (1836, 471))
        self.assertEqual(
            AFTER_GROUP12,
            (AFTER_GROUP11[0] + sum(n for n, _ in GROUP12_FAMILIES.values()),
             AFTER_GROUP11[1] + sum(n for _, n in GROUP12_FAMILIES.values())))
        self.assertEqual(AFTER_GROUP12, (1900, 479))
        self.assertEqual(
            AFTER_GROUP13,
            (AFTER_GROUP12[0] + sum(n for n, _ in GROUP13_FAMILIES.values()),
             AFTER_GROUP12[1] + sum(n for _, n in GROUP13_FAMILIES.values())))
        self.assertEqual(AFTER_GROUP13, (1964, 487))
        self.assertEqual(
            AFTER_GROUP14,
            (AFTER_GROUP13[0] + sum(n for n, _ in GROUP14_FAMILIES.values()),
             AFTER_GROUP13[1] + sum(n for _, n in GROUP14_FAMILIES.values())))
        self.assertEqual(AFTER_GROUP14, (2012, 493))
        self.assertEqual(
            AFTER_GROUP15,
            (AFTER_GROUP14[0] + sum(n for n, _ in GROUP15_FAMILIES.values()),
             AFTER_GROUP14[1] + sum(n for _, n in GROUP15_FAMILIES.values())))
        self.assertEqual(AFTER_GROUP15, (2044, 497))
        self.assertEqual(
            AFTER_GROUP16,
            (AFTER_GROUP15[0] + sum(n for n, _ in GROUP16_FAMILIES.values()),
             AFTER_GROUP15[1] + sum(n for _, n in GROUP16_FAMILIES.values())))
        self.assertEqual(AFTER_GROUP16, (2076, 501))
        self.assertEqual(
            AFTER_GROUP17,
            (AFTER_GROUP16[0] + sum(n for n, _ in GROUP17_FAMILIES.values()),
             AFTER_GROUP16[1] + sum(n for _, n in GROUP17_FAMILIES.values())))
        self.assertEqual(AFTER_GROUP17, (2132, 508))
        self.assertEqual(
            (sum(len(found) for found in proven.VERDICTS.values()), len(proven.VERDICTS)),
            AFTER_GROUP17)
        # What stood before group 9 is H1's cascade's table, before group 10
        # group 9's, before group 11 group 10's, before group 12 group 11's,
        # before group 13 group 12's, before group 14 group 13's, before
        # group 15 group 14's, before group 16 group 15's, and before group
        # 17 group 16's.
        before = {pin: found for pin, found in proven.VERDICTS.items()
                  if before_group9(found)}
        self.assertEqual((sum(len(found) for found in before.values()), len(before)),
                         AFTER_H1)
        before = {pin: found for pin, found in proven.VERDICTS.items()
                  if before_group10(found)}
        self.assertEqual((sum(len(found) for found in before.values()), len(before)),
                         AFTER_GROUP9)
        before = {pin: found for pin, found in proven.VERDICTS.items()
                  if before_group11(found)}
        self.assertEqual((sum(len(found) for found in before.values()), len(before)),
                         AFTER_GROUP10)
        before = {pin: found for pin, found in proven.VERDICTS.items()
                  if before_group12(found)}
        self.assertEqual((sum(len(found) for found in before.values()), len(before)),
                         AFTER_GROUP11)
        before = {pin: found for pin, found in proven.VERDICTS.items()
                  if before_group13(found)}
        self.assertEqual((sum(len(found) for found in before.values()), len(before)),
                         AFTER_GROUP12)
        before = {pin: found for pin, found in proven.VERDICTS.items()
                  if before_group14(found)}
        self.assertEqual((sum(len(found) for found in before.values()), len(before)),
                         AFTER_GROUP13)
        before = {pin: found for pin, found in proven.VERDICTS.items()
                  if before_group15(found)}
        self.assertEqual((sum(len(found) for found in before.values()), len(before)),
                         AFTER_GROUP14)
        before = {pin: found for pin, found in proven.VERDICTS.items()
                  if before_group16(found)}
        self.assertEqual((sum(len(found) for found in before.values()), len(before)),
                         AFTER_GROUP15)
        before = {pin: found for pin, found in proven.VERDICTS.items()
                  if before_group17(found)}
        self.assertEqual((sum(len(found) for found in before.values()), len(before)),
                         AFTER_GROUP16)
        self.assertEqual({v.rule for vs in proven.VERDICTS.values() for v in vs
                          if v.rule in GROUP3_BENCH_RULES}, set(GROUP3_BENCH_RULES))
        # H1's self-tests are every bench verdict but the twelve rules
        # before it, one a layout, and what stood before them is group 8's.
        added = {pin: found for pin, found in proven.VERDICTS.items()
                 if not before_h1(found)}
        self.assertEqual((sum(len(found) for found in added.values()), len(added)),
                         H1_BENCH)
        self.assertEqual({v.family for found in added.values() for v in found}, {"bench"})
        self.assertLessEqual(BENCH_BEFORE_H1,
                             {v.rule for vs in proven.VERDICTS.values() for v in vs})
        before = {pin: found for pin, found in proven.VERDICTS.items()
                  if before_h1(found) and before_group9(found)}
        self.assertEqual((sum(len(found) for found in before.values()), len(before)),
                         AFTER_GROUP8)
        self.assertEqual((SHIPPED_VERDICTS, SHIPPED_LAYOUTS), AFTER_GROUP17)
        self.assertEqual((SHIPPED_VERDICTS, SHIPPED_LAYOUTS), (2132, 508))
        self.assertEqual((proven.GAME_VERSION, proven.DATA_VERSION), ("26.4.1", 5141))

    def test_the_shipped_table_names_the_third_groups_three_rules_at_26_4_1(self):
        """Every case the third group's catalog samples compile, in each of
        the eight frames -- SmelterArray's three and its twin
        (``smelters``), CaneFarm's three, ``harvest`` at each and
        ``staggered`` from two, and its twin (``canes``), and GourdFarm's
        three of pumpkins and three of melons and the pumpkin farm's twin
        (``gourds``) -- finds, by its pin and frame, the shipped verdict of
        its rule and family, its turned layout placed, every scenario of
        the case among the verdict's with its digest; a pass for a rule and
        a fail for a twin; positional at every class and sixteen seamed
        residues where its layout holds dust or a piston (both farms), and
        at every class and no residue, one copy an execution covering
        every site, where it holds neither (the smelter); two launches of
        five repeats, run in 26.4 at DataVersion 5141. A verdict's residues
        are those every one of its scenarios ran at. The planner stands a
        second scenario's seamed copies at the first's residues, and the
        committed ``canes.json`` was vendored by it (its first run, before
        that rule, had stood the cane farm's ``harvest`` and ``staggered``
        of two and of three columns at disjoint residues, which left those
        verdicts none): so every cane farm verdict names the sixteen
        residues both its scenarios ran at. So each family adds
        the verdicts and layouts :data:`GROUP3_FAMILIES` counts, no layout
        of the group's shares a pin with one before it, and the shipped
        table holds :data:`SHIPPED_VERDICTS` over :data:`SHIPPED_LAYOUTS`.
        A case no verdict pins fails naming the command that runs it."""
        found = {family: 0 for family in GROUP3_FAMILIES}
        pins = {family: set() for family in GROUP3_FAMILIES}
        positional = {family: set() for family in GROUP3_FAMILIES}
        # The residues each verdict should name, read off its records: those
        # every scenario of its rule ran at in that frame. Derived rather
        # than named, so a rerun that stands a farm's scenarios at one set of
        # residues moves the expectation with it.
        ran_at: dict = {}
        for family in GROUP3_FAMILIES:
            for record in shipped(f"{family}.json")["cases"]:
                key = (record["rule"], record["facing"], record["mirrored"])
                seams = frozenset(record["seams"])
                ran_at[key] = ran_at[key] & seams if key in ran_at else seams
        for key, case in sorted(compiled_cases().items()):
            if case.family not in GROUP3_FAMILIES:
                continue
            with self.subTest(rule=case.rule, frame=(case.facing, case.mirrored),
                              scenario=case.local.name):
                verdict = sc.verdict_for(case.pin, case.facing, case.mirrored)
                self.assertIsNotNone(verdict, sc.pin_message(case))
                self.assertIn(case.local.name, verdict.scenarios, sc.pin_message(case))
                digest = verdict.scenario_digests[verdict.scenarios.index(case.local.name)]
                self.assertEqual(
                    (verdict.rule, verdict.family, verdict.placed, digest,
                     verdict.outcome, verdict.positional, verdict.classes,
                     verdict.seams, verdict.launches, verdict.repeats,
                     verdict.game, verdict.data_version),
                    (case.rule, case.family, case.placed, case.local.digest(),
                     case.expect, case.positional, proven.ALL_CLASSES,
                     ran_at[(case.rule, case.facing, case.mirrored)],
                     pm.LAUNCHES, pm.REPEATS, "26.4.1", 5141),
                    sc.pin_message(case))
                found[case.family] += 1
                pins[case.family].add(case.pin)
                if case.positional:
                    positional[case.family].add(case.rule)
        self.assertEqual(found, {"smelters": 32, "canes": 48, "gourds": 56})
        # Both scenarios of a two-scenario farm ran at one set of sixteen
        # residues, as the planner stands them, so its verdict names all
        # sixteen and a seamed site at one of them is ``run``.
        by_scenario: dict = {}
        for record in shipped("canes.json")["cases"]:
            self.assertEqual(len(record["seams"]), pm.SEAMS)
            by_scenario.setdefault((record["rule"], record["facing"], record["mirrored"]),
                                   []).append(set(record["seams"]))
        for key, seams in by_scenario.items():
            with self.subTest(two_scenarios=key):
                self.assertEqual(len(seams), 1 if key[0] in ("cane_farm_1",
                                                             "cane_farm_1_twin") else 2)
                self.assertEqual(len(set.intersection(*seams)), pm.SEAMS)
        self.assertEqual(positional, {
            "smelters": set(),
            "canes": {"cane_farm_1", "cane_farm_2", "cane_farm_3", "cane_farm_1_twin"},
            "gourds": {f"gourd_farm_{gourd}_{n}" for gourd in ("pumpkin", "melon")
                       for n in (1, 2, 3)} | {"gourd_farm_pumpkin_1_twin"}})
        counted = {family: (sum(len(sc.verdicts(pin)) for pin in pins[family]),
                            len(pins[family])) for family in GROUP3_FAMILIES}
        self.assertEqual(counted, GROUP3_FAMILIES)
        for family, family_pins in pins.items():
            with self.subTest(family=family):
                self.assertEqual({v.family for pin in family_pins
                                  for v in sc.verdicts(pin)}, {family})
        earlier = {pin: found for pin, found in proven.VERDICTS.items()
                   if not {v.family for v in found}
                   & (set(GROUP4_FAMILIES) | set(GROUP5_FAMILIES) | set(GROUP6_FAMILIES)
                      | set(GROUP7_FAMILIES) | set(GROUP8_FAMILIES)
                      | set(GROUP9_FAMILIES) | set(GROUP10_FAMILIES)
                      | set(GROUP11_FAMILIES) | set(GROUP12_FAMILIES)
                      | set(GROUP13_FAMILIES) | set(GROUP14_FAMILIES)
                      | set(GROUP15_FAMILIES) | set(GROUP16_FAMILIES)
                      | set(GROUP17_FAMILIES))
                   and before_h1(found)}
        self.assertEqual((sum(len(found) for found in earlier.values()), len(earlier)),
                         BEFORE_GROUP4)
        self.assertEqual(
            (sum(len(found) for found in proven.VERDICTS.values()), len(proven.VERDICTS)),
            (SHIPPED_VERDICTS, SHIPPED_LAYOUTS))
        self.assertEqual((proven.GAME_VERSION, proven.DATA_VERSION), ("26.4.1", 5141))

    def test_the_shipped_table_names_the_fourth_groups_two_rules_at_26_4_1(self):
        """Every case the fourth group's catalog samples compile, in each of
        the eight frames -- FlyingMachine's eighteen, level, up and down in
        slime and in honey at distances 1, 2 and 3, and the level slime
        machine's twin at 3 (``flyers``), and SevenSegment on stone and its
        twin (``displays``) -- finds, by its pin and frame, the shipped
        verdict of its rule and family, its turned layout placed and its one
        scenario, ``trip`` or ``count``, with that scenario's digest; a pass
        for a rule and a fail for a twin; positional at every class and
        sixteen seamed residues, since every layout of both holds a piston
        or dust; two launches of five repeats, run in 26.4 at DataVersion
        5141. So each family adds the verdicts and layouts
        :data:`GROUP4_FAMILIES` counts, no layout of the group's shares a
        pin with one before it, and the shipped table holds
        :data:`SHIPPED_VERDICTS` over :data:`SHIPPED_LAYOUTS`: the
        :data:`BEFORE_GROUP4` before the group, its 168 over 21, group 5's
        200 over 25 (:data:`GROUP5_FAMILIES`), group 6's 104 over 13
        (:data:`GROUP6_FAMILIES`), group 7's 80 over 10
        (:data:`GROUP7_FAMILIES`) and group 8's 72 over 9
        (:data:`GROUP8_FAMILIES`). A case
        no verdict pins fails naming the command that runs it."""
        found = {family: 0 for family in GROUP4_FAMILIES}
        pins = {family: set() for family in GROUP4_FAMILIES}
        positional = {family: set() for family in GROUP4_FAMILIES}
        for key, case in sorted(compiled_cases().items()):
            if case.family not in GROUP4_FAMILIES:
                continue
            with self.subTest(rule=case.rule, frame=(case.facing, case.mirrored),
                              scenario=case.local.name):
                verdict = sc.verdict_for(case.pin, case.facing, case.mirrored)
                self.assertIsNotNone(verdict, sc.pin_message(case))
                self.assertEqual(
                    (verdict.rule, verdict.family, verdict.placed, verdict.scenarios,
                     verdict.scenario_digests, verdict.outcome, verdict.positional,
                     verdict.classes, len(verdict.seams), verdict.launches,
                     verdict.repeats, verdict.game, verdict.data_version),
                    (case.rule, case.family, case.placed, (case.local.name,),
                     (case.local.digest(),), case.expect, case.positional,
                     proven.ALL_CLASSES, pm.SEAMS if case.positional else 0,
                     pm.LAUNCHES, pm.REPEATS, "26.4.1", 5141),
                    sc.pin_message(case))
                found[case.family] += 1
                pins[case.family].add(case.pin)
                if case.positional:
                    positional[case.family].add(case.rule)
        self.assertEqual(found, {"flyers": 152, "displays": 16})
        self.assertEqual(positional, {
            "flyers": {f"flying_machine_{heading}_{sticky}_{d}"
                       for heading in ("level", "up", "down")
                       for sticky in ("slime", "honey") for d in (1, 2, 3)}
            | {"flying_machine_level_slime_3_twin"},
            "displays": {"seven_segment", "seven_segment_twin"}})
        counted = {family: (sum(len(sc.verdicts(pin)) for pin in pins[family]),
                            len(pins[family])) for family in GROUP4_FAMILIES}
        self.assertEqual(counted, GROUP4_FAMILIES)
        for family, family_pins in pins.items():
            with self.subTest(family=family):
                self.assertEqual({v.family for pin in family_pins
                                  for v in sc.verdicts(pin)}, {family})
        self.assertEqual(
            BEFORE_GROUP5,
            (BEFORE_GROUP4[0] + sum(n for n, _ in GROUP4_FAMILIES.values()),
             BEFORE_GROUP4[1] + sum(n for _, n in GROUP4_FAMILIES.values())))
        earlier = {pin: found for pin, found in proven.VERDICTS.items()
                   if not {v.family for v in found}
                   & (set(GROUP5_FAMILIES) | set(GROUP6_FAMILIES) | set(GROUP7_FAMILIES)
                      | set(GROUP8_FAMILIES) | set(GROUP9_FAMILIES)
                      | set(GROUP10_FAMILIES) | set(GROUP11_FAMILIES)
                      | set(GROUP12_FAMILIES) | set(GROUP13_FAMILIES)
                      | set(GROUP14_FAMILIES) | set(GROUP15_FAMILIES)
                      | set(GROUP16_FAMILIES) | set(GROUP17_FAMILIES))
                   and before_h1(found)}
        self.assertEqual((sum(len(found) for found in earlier.values()), len(earlier)),
                         BEFORE_GROUP5)
        self.assertEqual(
            BEFORE_GROUP6,
            (BEFORE_GROUP5[0] + sum(n for n, _ in GROUP5_FAMILIES.values()),
             BEFORE_GROUP5[1] + sum(n for _, n in GROUP5_FAMILIES.values())))
        # Group 6 counts what stood before it over the families named
        # before it, so a family a later group vendors moves nothing here.
        self.assertEqual(FAMILIES_BEFORE_GROUP6 & set(GROUP6_FAMILIES), set())
        self.assertLessEqual(FAMILIES_BEFORE_GROUP6 | set(GROUP6_FAMILIES), set(FAMILIES))
        earlier = {pin: found for pin, found in proven.VERDICTS.items()
                   if {v.family for v in found} <= FAMILIES_BEFORE_GROUP6
                   and before_h1(found)}
        self.assertEqual((sum(len(found) for found in earlier.values()), len(earlier)),
                         BEFORE_GROUP6)
        self.assertEqual(
            AFTER_GROUP6,
            (BEFORE_GROUP6[0] + sum(n for n, _ in GROUP6_FAMILIES.values()),
             BEFORE_GROUP6[1] + sum(n for _, n in GROUP6_FAMILIES.values())))
        # Group 7 the same way, over the families named before it.
        self.assertEqual(FAMILIES_BEFORE_GROUP7,
                         FAMILIES_BEFORE_GROUP6 | set(GROUP6_FAMILIES))
        self.assertEqual(FAMILIES_BEFORE_GROUP7 & set(GROUP7_FAMILIES), set())
        self.assertLessEqual(FAMILIES_BEFORE_GROUP7 | set(GROUP7_FAMILIES), set(FAMILIES))
        earlier = {pin: found for pin, found in proven.VERDICTS.items()
                   if {v.family for v in found} <= FAMILIES_BEFORE_GROUP7
                   and before_h1(found)}
        self.assertEqual((sum(len(found) for found in earlier.values()), len(earlier)),
                         AFTER_GROUP6)
        self.assertEqual(
            AFTER_GROUP7,
            (AFTER_GROUP6[0] + sum(n for n, _ in GROUP7_FAMILIES.values()),
             AFTER_GROUP6[1] + sum(n for _, n in GROUP7_FAMILIES.values())))
        # Group 8 the same way, over the families named before it.
        self.assertEqual(FAMILIES_BEFORE_GROUP8,
                         FAMILIES_BEFORE_GROUP7 | set(GROUP7_FAMILIES))
        self.assertEqual(FAMILIES_BEFORE_GROUP8 & set(GROUP8_FAMILIES), set())
        self.assertLessEqual(FAMILIES_BEFORE_GROUP8 | set(GROUP8_FAMILIES), set(FAMILIES))
        earlier = {pin: found for pin, found in proven.VERDICTS.items()
                   if {v.family for v in found} <= FAMILIES_BEFORE_GROUP8
                   and before_h1(found)}
        self.assertEqual((sum(len(found) for found in earlier.values()), len(earlier)),
                         AFTER_GROUP7)
        self.assertEqual(
            AFTER_GROUP8,
            (AFTER_GROUP7[0] + sum(n for n, _ in GROUP8_FAMILIES.values()),
             AFTER_GROUP7[1] + sum(n for _, n in GROUP8_FAMILIES.values())))
        # Group 9 the same way, over the families named before it, the
        # bench with H1's self-tests among them.
        self.assertEqual(FAMILIES_BEFORE_GROUP9,
                         FAMILIES_BEFORE_GROUP8 | set(GROUP8_FAMILIES))
        self.assertEqual(FAMILIES_BEFORE_GROUP9 & set(GROUP9_FAMILIES), set())
        self.assertLessEqual(FAMILIES_BEFORE_GROUP9 | set(GROUP9_FAMILIES), set(FAMILIES))
        earlier = {pin: found for pin, found in proven.VERDICTS.items()
                   if before_group9(found)}
        self.assertEqual((sum(len(found) for found in earlier.values()), len(earlier)),
                         AFTER_H1)
        self.assertEqual(
            AFTER_GROUP9,
            (AFTER_H1[0] + sum(n for n, _ in GROUP9_FAMILIES.values()),
             AFTER_H1[1] + sum(n for _, n in GROUP9_FAMILIES.values())))
        # Group 10 the same way, over the families named before it.
        self.assertEqual(FAMILIES_BEFORE_GROUP10,
                         FAMILIES_BEFORE_GROUP9 | set(GROUP9_FAMILIES))
        self.assertEqual(FAMILIES_BEFORE_GROUP10 & set(GROUP10_FAMILIES), set())
        self.assertLessEqual(FAMILIES_BEFORE_GROUP10 | set(GROUP10_FAMILIES), set(FAMILIES))
        earlier = {pin: found for pin, found in proven.VERDICTS.items()
                   if before_group10(found)}
        self.assertEqual((sum(len(found) for found in earlier.values()), len(earlier)),
                         AFTER_GROUP9)
        self.assertEqual(
            AFTER_GROUP10,
            (AFTER_GROUP9[0] + sum(n for n, _ in GROUP10_FAMILIES.values()),
             AFTER_GROUP9[1] + sum(n for _, n in GROUP10_FAMILIES.values())))
        # Group 11 the same way, over the families named before it.
        self.assertEqual(FAMILIES_BEFORE_GROUP11,
                         FAMILIES_BEFORE_GROUP10 | set(GROUP10_FAMILIES))
        self.assertEqual(FAMILIES_BEFORE_GROUP11 & set(GROUP11_FAMILIES), set())
        self.assertLessEqual(FAMILIES_BEFORE_GROUP11 | set(GROUP11_FAMILIES), set(FAMILIES))
        earlier = {pin: found for pin, found in proven.VERDICTS.items()
                   if before_group11(found)}
        self.assertEqual((sum(len(found) for found in earlier.values()), len(earlier)),
                         AFTER_GROUP10)
        self.assertEqual(
            AFTER_GROUP11,
            (AFTER_GROUP10[0] + sum(n for n, _ in GROUP11_FAMILIES.values()),
             AFTER_GROUP10[1] + sum(n for _, n in GROUP11_FAMILIES.values())))
        # Group 12 the same way, over the families named before it. Its
        # capture family is none of them: its fixture stands outside the
        # family directory, and no capture layout is a verdict.
        self.assertEqual(FAMILIES_BEFORE_GROUP12,
                         FAMILIES_BEFORE_GROUP11 | set(GROUP11_FAMILIES))
        self.assertEqual(FAMILIES_BEFORE_GROUP12 & set(GROUP12_FAMILIES), set())
        self.assertLessEqual(FAMILIES_BEFORE_GROUP12 | set(GROUP12_FAMILIES), set(FAMILIES))
        self.assertNotIn(pm.CAPTURES, FAMILIES)
        earlier = {pin: found for pin, found in proven.VERDICTS.items()
                   if before_group12(found)}
        self.assertEqual((sum(len(found) for found in earlier.values()), len(earlier)),
                         AFTER_GROUP11)
        self.assertEqual(
            AFTER_GROUP12,
            (AFTER_GROUP11[0] + sum(n for n, _ in GROUP12_FAMILIES.values()),
             AFTER_GROUP11[1] + sum(n for _, n in GROUP12_FAMILIES.values())))
        # Group 13 the same way, over the families named before it.
        self.assertEqual(FAMILIES_BEFORE_GROUP13,
                         FAMILIES_BEFORE_GROUP12 | set(GROUP12_FAMILIES))
        self.assertEqual(FAMILIES_BEFORE_GROUP13 & set(GROUP13_FAMILIES), set())
        self.assertLessEqual(FAMILIES_BEFORE_GROUP13 | set(GROUP13_FAMILIES), set(FAMILIES))
        earlier = {pin: found for pin, found in proven.VERDICTS.items()
                   if before_group13(found)}
        self.assertEqual((sum(len(found) for found in earlier.values()), len(earlier)),
                         AFTER_GROUP12)
        self.assertEqual(
            AFTER_GROUP13,
            (AFTER_GROUP12[0] + sum(n for n, _ in GROUP13_FAMILIES.values()),
             AFTER_GROUP12[1] + sum(n for _, n in GROUP13_FAMILIES.values())))
        # Group 14 the same way, over the families named before it.
        self.assertEqual(FAMILIES_BEFORE_GROUP14,
                         FAMILIES_BEFORE_GROUP13 | set(GROUP13_FAMILIES))
        self.assertEqual(FAMILIES_BEFORE_GROUP14 & set(GROUP14_FAMILIES), set())
        self.assertLessEqual(FAMILIES_BEFORE_GROUP14 | set(GROUP14_FAMILIES), set(FAMILIES))
        self.assertLessEqual(STAGED_FAMILIES & (FAMILIES_BEFORE_GROUP14
                                                | set(GROUP14_FAMILIES)),
                             set(GROUP14_FAMILIES))
        earlier = {pin: found for pin, found in proven.VERDICTS.items()
                   if before_group14(found)}
        self.assertEqual((sum(len(found) for found in earlier.values()), len(earlier)),
                         AFTER_GROUP13)
        self.assertEqual(
            AFTER_GROUP14,
            (AFTER_GROUP13[0] + sum(n for n, _ in GROUP14_FAMILIES.values()),
             AFTER_GROUP13[1] + sum(n for _, n in GROUP14_FAMILIES.values())))
        # Group 15 the same way, over the families named before it.
        self.assertEqual(FAMILIES_BEFORE_GROUP15,
                         FAMILIES_BEFORE_GROUP14 | set(GROUP14_FAMILIES))
        self.assertEqual(FAMILIES_BEFORE_GROUP15 & set(GROUP15_FAMILIES), set())
        self.assertLessEqual(FAMILIES_BEFORE_GROUP15 | set(GROUP15_FAMILIES), set(FAMILIES))
        earlier = {pin: found for pin, found in proven.VERDICTS.items()
                   if before_group15(found)}
        self.assertEqual((sum(len(found) for found in earlier.values()), len(earlier)),
                         AFTER_GROUP14)
        self.assertEqual(
            AFTER_GROUP15,
            (AFTER_GROUP14[0] + sum(n for n, _ in GROUP15_FAMILIES.values()),
             AFTER_GROUP14[1] + sum(n for _, n in GROUP15_FAMILIES.values())))
        # Group 16 the same way, over the families named before it.
        self.assertEqual(FAMILIES_BEFORE_GROUP16,
                         FAMILIES_BEFORE_GROUP15 | set(GROUP15_FAMILIES))
        self.assertEqual(FAMILIES_BEFORE_GROUP16 & set(GROUP16_FAMILIES), set())
        self.assertLessEqual(FAMILIES_BEFORE_GROUP16 | set(GROUP16_FAMILIES), set(FAMILIES))
        self.assertLessEqual(STAGED_FAMILIES,
                             set(GROUP14_FAMILIES) | set(GROUP16_FAMILIES))
        earlier = {pin: found for pin, found in proven.VERDICTS.items()
                   if before_group16(found)}
        self.assertEqual((sum(len(found) for found in earlier.values()), len(earlier)),
                         AFTER_GROUP15)
        self.assertEqual(
            AFTER_GROUP16,
            (AFTER_GROUP15[0] + sum(n for n, _ in GROUP16_FAMILIES.values()),
             AFTER_GROUP15[1] + sum(n for _, n in GROUP16_FAMILIES.values())))
        # Group 17 the same way, over the families named before it; with
        # its two, every family committed. It stages nothing.
        self.assertEqual(FAMILIES_BEFORE_GROUP17,
                         FAMILIES_BEFORE_GROUP16 | set(GROUP16_FAMILIES))
        self.assertEqual(FAMILIES_BEFORE_GROUP17 & set(GROUP17_FAMILIES), set())
        self.assertEqual(FAMILIES_BEFORE_GROUP17 | set(GROUP17_FAMILIES), set(FAMILIES))
        earlier = {pin: found for pin, found in proven.VERDICTS.items()
                   if before_group17(found)}
        self.assertEqual((sum(len(found) for found in earlier.values()), len(earlier)),
                         AFTER_GROUP16)
        self.assertEqual(
            AFTER_GROUP17,
            (AFTER_GROUP16[0] + sum(n for n, _ in GROUP17_FAMILIES.values()),
             AFTER_GROUP16[1] + sum(n for _, n in GROUP17_FAMILIES.values())))
        self.assertEqual(
            (sum(len(found) for found in proven.VERDICTS.values()), len(proven.VERDICTS)),
            (SHIPPED_VERDICTS, SHIPPED_LAYOUTS))
        self.assertEqual((proven.GAME_VERSION, proven.DATA_VERSION), ("26.4.1", 5141))

    def test_one_changed_block_fails_the_pin_by_name(self):
        """The stone at (5, 0, 0) of ``bench.lamp_line`` made granite:
        nothing the lamp does moves, and still no verdict pins the layout
        at any frame, and the message names the rule, the frame and the
        command that would vendor one."""
        layout = pm._lamp_line("west")
        self.assertEqual(layout.get_block(5, 0, 0), BlockState("minecraft:stone"))
        layout.set_block(5, 0, 0, BlockState("minecraft:granite"))
        cases = sc.compile_cases("bench.lamp_line", "bench", layout, (pm.toggle(),))
        self.assertEqual([(case.facing, case.mirrored) for case in cases], list(FRAMES))
        self.assertNotEqual(cases[0].pin, bench("bench.lamp_line").pin)
        for case in cases:
            self.assertEqual(sc.verdicts(case.pin), ())
            self.assertIsNone(sc.verdict_for(case.pin, case.facing, case.mirrored))
        message = sc.pin_message(cases[0])
        for words in ("bench.lamp_line facing south,", "no verdict pins this layout",
                      "python tools/probe_machines.py --version 26.4.1 --rule bench.lamp_line"):
            self.assertIn(words, message)
        self.assertEqual(sc.verdict_for(bench("bench.lamp_line").pin, "south", False).outcome,
                         "pass")

    def test_every_case_ran_two_launches_of_five_repeats(self):
        """Every case of every family fixture: two launches of five repeats,
        272 copies an execution for a positional layout and one for any
        other -- or for a stage of a positional layout, its record marked
        ``"stage": true``, which the probe stands as a layout with no dust is
        stood, and which only :data:`STAGED_FAMILIES` hold."""
        staged = set()
        for family, data in sorted(shipped_families().items()):
            for record in data["cases"]:
                with self.subTest(family=family, rule=record["rule"],
                                  facing=record["facing"], mirrored=record["mirrored"]):
                    stage = record.get("stage", False)
                    self.assertIn(stage, (False, True))
                    if stage:
                        staged.add(family)
                        self.assertTrue(record["positional"])
                    each = (256 + pm.SEAMS if record["positional"] and not stage
                            else 1)
                    self.assertEqual(record["runs"], {
                        "launches": pm.LAUNCHES, "repeats": pm.REPEATS,
                        "copies": pm.LAUNCHES * pm.REPEATS * each})
        self.assertEqual(staged, STAGED_FAMILIES)

    def test_the_vendored_traces_judge_as_their_records_say(self):
        """Every case of every family fixture -- the bench's self-tests,
        the part rigs, the piston rigs, LampSwitch, HopperRun,
        RetractableBridge, PistonDoor and ItemSorter, the first group's six
        rules and the second group's four, whose records are where
        ``Builder.machine``'s run proofs come from -- is the case the code
        compiles now (its pin, the layout placed, its scenario local and
        compiled, its size, what it was expected to come out as, and
        whether it is positional), and every trace it keeps, its groups'
        included, judged again, says what its record says: its verdict,
        how many of its copies held, its measures and their spread, its
        wake's count, what it played and changed of the build, the sites
        each group stood at, and its failures, the first among them. Each
        trace judged is the one its digest names, that digest taken again
        of the trace: no record is held by a digest in place of being
        judged. The judgment of each record is :func:`vendored_judgment`'s,
        made once a process and read by ``tests/test_item_runs.py`` too. A
        record no case answers, a case no record answers, or a record its
        traces contradict, fails naming the command that runs its rule
        again."""
        compiled = compiled_cases()
        families = shipped_families()
        self.assertEqual(sorted(families), sorted(FAMILIES))
        recorded = {(r["rule"], r["facing"], r["mirrored"], r["scenario_name"])
                    for data in families.values() for r in data["cases"]}
        for family, data in sorted(families.items()):
            for record in data["cases"]:
                with self.subTest(family=family, rule=record["rule"],
                                  frame=(record["facing"], record["mirrored"]),
                                  scenario=record["scenario_name"]):
                    self.assertJudgedAsRecorded(family, record, compiled)
        # Every record judged first, so that a case the code compiles and no
        # fixture records yet leaves every record it has still held.
        unrecorded = sorted(set(compiled) - recorded)
        self.assertEqual(unrecorded, [], sc.pin_message(compiled[unrecorded[0]])
                         if unrecorded else "")

    def test_every_committed_scenario_digests_as_it_did(self):
        """Every record of every family fixture names a scenario, local and
        compiled, that the code's case for it digests to now: scenario
        format 4 added :class:`Grow` and moved no digest, since the header a
        digest is taken after has said ``scenario 1`` since format 1. Held
        apart from the judgment of each record above, so that a case the
        code compiles and no fixture records yet leaves this green."""
        compiled = compiled_cases()
        for family, data in sorted(shipped_families().items()):
            for record in data["cases"]:
                key = (record["rule"], record["facing"], record["mirrored"],
                       record["scenario_name"])
                with self.subTest(family=family, case=key):
                    case = compiled[key]
                    self.assertEqual((case.local.digest(), case.scenario.digest()),
                                     (record["scenario"], record["compiled"]))

    def test_every_record_names_the_casing_class_of_its_circuit_or_none(self):
        """Every record of every family fixture carries ``class`` and
        ``placed_class`` exactly where the circuit it was compiled from
        marks a casing cell, each the digest that circuit gives now --
        its ``class_digest()``, and its turn's ``placed_class_digest()``
        for the record's frame (:func:`casing_classes`, worked out from the
        circuits and not from what the probe kept) -- and neither where it
        marks none: the bench's layouts, the part rigs and the piston rigs
        today, LampSwitch, HopperRun, their cross-runs and twins,
        RetractableBridge, PistonDoor and ItemSorter and their twins each
        carrying both, of the first group's rules every one but
        NightLights and ObserverTap watching up, which mark none, every
        one of the second group's and the third's, and of the fourth's
        SevenSegment and its twin, while no flying machine marks one. A
        class digest
        is what opens a casing class to ``equivalent`` (``proven.CLASSES``),
        so a record whose class is not its circuit's would open a class to
        a layout the game never ran."""
        classes = casing_classes()
        compiled = compiled_cases()
        carried = {True: 0, False: 0}
        for family, data in sorted(shipped_families().items()):
            for record in data["cases"]:
                key = (record["rule"], record["facing"], record["mirrored"])
                with self.subTest(family=family, rule=record["rule"],
                                  frame=key[1:]):
                    case = compiled.get(key + (record["scenario_name"],))
                    self.assertIsNotNone(case, f"no case the code compiles now is {key}")
                    said = sc.pin_message(case)
                    if family == "bench":
                        self.assertNotIn(key, classes, said)
                    else:
                        self.assertIn(key, classes, said)
                    wanted = classes.get(key)
                    found = (record.get("class"), record.get("placed_class"))
                    self.assertEqual(found, (None, None) if wanted is None else wanted,
                                     f"{said}: its class keys are not its circuit's")
                    carried[wanted is not None] += 1
        # Both kinds stand among the records, so neither half of the rule
        # goes unasked: 624 cased records -- the 112 before the first group
        # (phase 3's 64, the door's 16 and the sorter's 32), the first
        # group's 152: ObserverTap watching north and down and their twins,
        # 32, SwitchedLights and its twin, 16, and the 104 of the clocks --
        # and the second group's 224, every record of ``entrances``,
        # ``doors3`` and ``locks``, each rule naming the role of every
        # casing cell, and the third group's 136, every record of
        # ``smelters``, ``canes`` and ``gourds``, each naming the roles of
        # its casing -- and 325 that mark no casing cell: the 229 of the
        # bench and the rigs (the third group's two bench self-tests among
        # them), and the first group's 96, NightLights' 80 and ObserverTap's
        # watching up, 16, whose lever stands on the observer. The fourth
        # group adds 16 cased -- every record of ``displays``, SevenSegment
        # and its twin naming the role ``line`` of its casing -- and 152
        # that mark none: every record of ``flyers``, whose docks are
        # obsidian, fixed, and whose rule has no casing. The later track's
        # group 5 adds 200 cased and none that mark none: every record of
        # ``jebs``, ``vaults``, ``paintings`` and ``bookkeys``, each rule
        # naming the roles of its casing. Its group 6 adds 104 cased and
        # none that mark none: every record of ``flipflops``, ``memories``,
        # ``rams`` and ``adders``, each rule's casing of the role ``line``.
        # Its group 7 adds 80 cased and none that mark none: every record of
        # ``lifts``, the elevator's casing of the roles ``line`` and
        # ``course`` and its deck of ``leaf``, of ``doors4``, the door's
        # casing ``line`` and its leaves ``leaf``, and of ``bolts``, the
        # bolt's casing ``line``. Its group 8 adds 72 cased and none that
        # mark none: every record of ``notes`` and ``shows``, the spine's
        # casing of the role ``course``, and of ``bamboos``, the farm's
        # casing of the roles ``line`` and ``course``. Harness H1's cascade
        # adds 71 that mark none and none cased: its self-tests, the bench's
        # every one. Its group 9 adds 80 cased and none that mark none:
        # every record of ``droppers``, the lift's casing of the roles
        # ``line`` and ``course``, and of ``harvesters``, the row's casing.
        # Its group 10 adds 120 cased and none that mark none: every record
        # of ``stations``, the station's casing of the role ``line``, and of
        # ``halls``, the hall's casing of the role ``course``. Its group 11
        # adds 72 cased and 32 that mark none: every record of ``unloads``,
        # the station's casing of the role ``line``, and of ``stores``, the
        # hall's casing of the role ``line``, cased; and every record of
        # ``bombers``, whose engine's docks and shell are obsidian, fixed,
        # and whose rule has no casing, as ``flyers``' records mark none. Its
        # group 12 adds 32 cased and 32 that mark none: every record of
        # ``streams``, the stream's bed of the role ``course``, cased; and
        # every record of ``bubbles``, whose lift has no casing. Its group
        # 13 adds 40 cased and 32 that mark none: every record of
        # ``fields``, the field's casing of the role ``line``, its wheat
        # sample's two scenarios each a record, cased; and every record of
        # ``elevators``, whose lift has no casing, as ``bubbles``' mark none.
        # Its group 14 adds 88 cased and 16 that mark none: every record of
        # ``cookers`` and of ``shears``, each rule's casing of the role
        # ``line``, its stages each a record, cased; and every record of
        # ``pens``, whose pen has no casing. Its group 15 adds 48 cased and
        # none that mark none: every record of ``apiaries`` and of
        # ``timbers``, each rule's casing of the role ``line``, the tree
        # farm's three scenarios each a record. Its group 16 adds 80 cased
        # and none that mark none: every record of ``grinders``, the
        # grinder's casing of the role ``course``, and of ``towers``, the
        # tower's of the role ``line``, every scenario and stage a record.
        # Its group 17 adds 88 cased and none that mark none: every record
        # of ``ironworks``, the pod's casing of the role ``course``, and of
        # ``portals``, the tower's casing of the same, every scenario a
        # record.
        self.assertEqual((carried[True], carried[False]),
                         (1096 + 80 + 120 + 72 + 32 + 40 + 88 + 48 + 80 + 88,
                          477 + H1_BENCH[0] + 32 + 32 + 32 + 16))

    def test_every_records_travels_are_what_its_first_traces_poses_show(self):
        """Every record of every family fixture whose case's scenario reads
        a pose -- the piston rigs, RetractableBridge, PistonDoor and
        HiddenDoor, and nothing of the families before them, nor
        ItemSorter, nor PistonDoor3, whose scenarios read none -- holds
        ``travels``: the poses of the first
        trace it vendors in digest order, each with the travels its poses
        show since the pose before, read again here from that trace
        (``probe_machines._trace_travels``) and held equal, in the local
        cells its scenario names; and a record whose scenario reads no pose
        holds none. 79 travels over the 50 piston rigs, 32 over the
        bridge's 16 cases, 128 over the door's 16 and 64 over the hidden
        door's 16 in ``entrances``, as each run's gate 8 counted them. The
        flying machine's 152 cases in ``flyers`` read two poses each,
        ``out_1`` and ``back_1``, and hold ``travels`` with none: those are
        flight poses, which gate 8 replays as flights (304 of them, two a
        case), never as travels, so the family counts 0, as its run's gate
        8 did. The later track's group 5 adds 128 travels over JebDoor's 16
        cases in ``jebs`` and 256 over VaultDoor's 16 in ``vaults``, as
        each run's gate 8 counted them; the painting door and the book key
        read no pose. The later track's group 7 adds 416 travels over
        PistonBolt's 32 cases in ``bolts``, as its run's gate 8 counted
        them: every pusher out at ``out`` and home at ``home``, ten at
        length 8, fourteen at 12 and eighteen at 16; and PistonElevator's
        32 in ``lifts`` hold ``travels`` with none, its six poses each a
        flight pose (192 flights, six a case), as ``flyers``' are;
        PistonDoor4, like PistonDoor3, reads no pose. The later track's group
        8's BambooFarm reads six poses a case, ``out_<r>`` and ``home_<r>``,
        and its 32 passing records in ``bamboos`` are the first whose case
        reads a pose and that vendor no trace: its ``Grow`` makes which
        trace a copy leaves chance (``probe_machines.trace_by_chance``), so
        a pass keeps none, and with no trace there are no poses to read
        travels off, so each holds no ``travels``
        (``probe_machines.record_travels``) -- gate 8 replayed each of their
        strokes in the run, every piston out at ``out_<r>`` and home at
        ``home_<r>``, and nothing vendored keeps what it replayed. Its twin
        reads no pose. The sequencer and the show read none. The later
        track's group 9's PistonHarvester is the second: six poses a case,
        ``out_<r>`` and ``home_<r>``, its ``Grow`` making which trace a copy
        leaves chance, so its 32 passing records in ``harvesters`` keep no
        trace and no travels, gate 8 having replayed every stroke; its twin
        reads no pose. DropperElevator reads none. The later track's group
        11's Bomber reads two poses a case, ``out_1`` and ``back_1``, both
        flight poses, so its 32 records in ``bombers`` hold ``travels`` with
        none, as ``flyers``' do -- gate 8 replayed each as a flight, 64 of
        them, two a case -- and the family counts 0; the unload station and
        the storage hall read no pose. The later track's group 15's two
        read none either: the tree farm's pistons go out and back on one
        pulse, so no still pose shows one out. Nor do its group 16's two or
        its group 17's, which hold no piston."""
        compiled = compiled_cases()
        counted: dict = {}
        untraced: dict = {}
        for family, data in sorted(shipped_families().items()):
            for record in data["cases"]:
                key = (record["rule"], record["facing"], record["mirrored"],
                       record["scenario_name"])
                with self.subTest(family=family, rule=record["rule"], frame=key[1:3]):
                    case = compiled.get(key)
                    self.assertIsNotNone(case, f"no case the code compiles now is {key}")
                    said = sc.pin_message(case)
                    if not case.scenario.poses():
                        self.assertNotIn("travels", record, said)
                        continue
                    vendored = sorted(digest for digest in (
                        [record["trace"]] if record["groups"] is None
                        else [group["trace"] for group in record["groups"]])
                        if digest is not None)
                    if not vendored:
                        # A pass whose trace is chance keeps none, and so no
                        # travels; any other record that keeps no trace is
                        # no record the probe writes.
                        self.assertEqual((record["verdict"], record["trace"],
                                          record["groups"], record["deterministic"]),
                                         ("pass", None, None, False), said)
                        self.assertTrue(pm.trace_by_chance(case), said)
                        self.assertNotIn("travels", record, said)
                        untraced[family] = untraced.get(family, 0) + 1
                        continue
                    shown = pm._trace_travels(case, data["traces"][vendored[0]])
                    self.assertEqual(
                        record.get("travels"),
                        [[pose, [[*cell, word] for cell, word in seen]]
                         for pose, seen in shown], said)
                    counted[family] = counted.get(family, 0) + sum(
                        len(seen) for _, seen in shown)
        self.assertEqual(counted, {"bolts": 416, "bombers": 0, "doors": 128,
                                   "entrances": 64, "flyers": 0, "jebs": 128, "lifts": 0,
                                   "motion": 79, "pistons": 32, "vaults": 256})
        self.assertEqual(untraced, {"bamboos": 32, "harvesters": 32})

    def test_a_record_that_keeps_no_trace_is_refused_by_name(self):
        """A pass that may differ by chance and left several traces keeps
        none, as DaylightClock's ``dusk`` and ``dawn`` do. The spill rig's
        record, a dropper firing at no container, is made one here, its
        trace and groups dropped: judged again (:func:`vendored_judgment`,
        its memo left alone), it is judged of nothing -- no groups,
        outcomes, digests or traces -- and ``traced`` lets it by, so a
        reader walking every record's outcomes passes over it, while every
        property that would read a trace refuses it, naming the family and
        the record, where a count of none or a table of nothing would read
        as a pass that showed nothing. A record that keeps no trace and is
        no such pass -- the spill rig's twin, a fail, or the lock rig's
        pass, whose every copy must leave one trace -- is refused by
        ``traced`` itself, since the probe writes neither. A record that
        keeps its trace is its own judgment, and the shipped records that
        keep none are DaylightClock's sixteen, the bench's grown cane and
        the ten of H1's self-tests whose pass is chance, and
        every passing record of the third group's farms -- CaneFarm's
        forty and GourdFarm's forty-eight -- and of the later track's group
        8's BambooFarm, thirty-two, and group 9's PistonHarvester,
        thirty-two, whose growth the level's random times copy by copy, and
        whose popped pieces it moves, and group 13's WaterHarvestField,
        thirty-two -- its wheat's ``harvest`` and ``unconverted``, its
        carrots' and potatoes' ``harvest`` -- whose drops the level's random
        counts and scatters; and of the later track's group 14's animals,
        forty -- CrammingPen's ``crammed``, ShearStation's two stages
        ``shears`` and ``grazes``, and ChickenCooker's ``cooks`` and
        ``brood`` -- whose mobs the game moves and whose drops it counts by
        chance; and of its group 16's monsters, forty-eight --
        SpawnerGrinder's ``falls``, ``grinds_zombie`` and
        ``grinds_skeleton``, whose experience orbs and, in the last two,
        whose spawner are chance, and MobTower's three stages ``sweeps``,
        ``noon`` and ``midnight``; and of its group 17's farms, seventy-two
        -- IronFarm's ``golems`` and ``nights`` and every scenario of
        PortalGoldFarm at 2, 3, 4 and 21 wide -- whose golems and piglins
        come, walk and drop by chance; their twins, a fail each, keep
        theirs."""
        def bare(rule, verdict=None):
            key = (rule, "south", False, "rig")
            record = dict(shipped_case(shipped("parts.json"), *key[:3]),
                          trace=None, groups=None, deterministic=False)
            if verdict is not None:
                record["verdict"] = verdict
            with mock.patch.object(sys.modules[__name__], "_judged_family",
                                   return_value={"cases": [record], "traces": {}}):
                return key, vendored_judgment.__wrapped__("parts", *key)

        key, judged = bare("part_dropper_spills")
        self.assertIs(judged.case, compiled_cases()[key])
        self.assertEqual((judged.groups, judged.outcomes, judged.digests,
                          dict(judged.traces), judged.recorded),
                         ((), (), (), {}, "pass"))
        self.assertFalse(pm.deterministic_required(judged.case))
        self.assertIs(judged.traced(), judged)
        named = f"fixtures/machines/parts.json keeps no trace of {key}"
        for name in ("deterministic", "copies", "held", "verdict", "measures", "spread",
                     "wake_changes", "played", "build_changes"):
            with self.subTest(read=name):
                with self.assertRaises(AssertionError) as raised:
                    getattr(judged, name)
                self.assertIn(named, str(raised.exception))
        for rule, verdict, word in (("part_dropper_spills_twin", None, "a fail"),
                                    ("part_dropper_spills", "fail", "a fail"),
                                    ("part_hopper_locked", None, "a pass")):
            with self.subTest(refused=(rule, verdict)):
                key, judged = bare(rule, verdict)
                with self.assertRaises(AssertionError) as raised:
                    judged.traced()
                said = str(raised.exception)
                self.assertIn(f"fixtures/machines/parts.json keeps no trace of {key}", said)
                self.assertIn(f"{word} the probe writes with one", said)
        self.assertTrue(pm.deterministic_required(
            compiled_cases()[("part_hopper_locked", "south", False, "rig")]))
        twin = vendored_judgment("parts", "part_dropper_spills_twin", "south", False, "rig")
        self.assertIs(twin.traced(), twin)
        untraced = sorted(
            (family, record["rule"], record["scenario_name"])
            for family in FAMILIES for record in _judged_family(family)["cases"]
            if record["trace"] is None and not record["groups"])
        farms = sorted(
            [("canes", f"cane_farm_{n}", "harvest") for n in (1, 2, 3)]
            + [("canes", f"cane_farm_{n}", "staggered") for n in (2, 3)]
            + [("gourds", f"gourd_farm_{gourd}_{n}", "harvest")
               for gourd in ("melon", "pumpkin") for n in (1, 2, 3)]
            + [("bamboos", f"bamboo_farm_{n}", "harvest") for n in (1, 2, 3, 7)]
            + [("harvesters", f"piston_harvester_{n}", "harvest")
               for n in (1, 2, 3, 14)]
            + [("fields", f"water_harvest_field_{plant}", "harvest")
               for plant in ("wheat", "carrots", "potatoes")]
            + [("fields", "water_harvest_field_wheat", "unconverted")]
            + [("pens", "cramming_pen", "crammed")]
            + [("shears", "shear_station", name) for name in ("shears", "grazes")]
            + [("cookers", "chicken_cooker", name) for name in ("cooks", "brood")]
            + [("grinders", "spawner_grinder", name)
               for name in ("falls", "grinds_skeleton", "grinds_zombie")]
            + [("towers", "mob_tower", name) for name in ("midnight", "noon", "sweeps")]
            + [("ironworks", "iron_farm", name) for name in ("golems", "nights")]
            + [("portals", "portal_gold_farm_2", name)
               for name in ("falls", "spawns", "walks")]
            + [("portals", f"portal_gold_farm_{n}", "spawns") for n in (3, 4, 21)]
            + [("portals", "portal_gold_farm_21", "walks")])
        # H1's self-tests whose pass is chance: a growth, a spawn, a
        # sample, a turning clock, a raid and a structure's start.
        h1 = [("bench", f"bench.{rule}", name) for rule, name in (
            ("brain_read", "brain"), ("clock_wait", "clock"), ("count_range", "harvest"),
            ("entity_sample", "sample"), ("env_night_spawn", "night"),
            ("env_turning", "turning"), ("grow_until_state", "grow"),
            ("player_near", "near"), ("raid", "raid"), ("structure", "fortress"))]
        self.assertEqual(untraced, sorted(
            [("bench", "bench.random_tick", "grow")] + h1
            + [("clocks", "daylight_clock", "dusk")] * 8
            + [("clocks", "daylight_clock_night", "dawn")] * 8
            + [farm for farm in farms for _ in range(8)]))

    def assertJudgedAsRecorded(self, family, record, compiled):
        """``record``, a case of ``family``'s fixture, held to the case
        ``compiled`` holds for it and to its traces judged again
        (:func:`vendored_judgment`)."""
        key = (record["rule"], record["facing"], record["mirrored"],
               record["scenario_name"])
        case = compiled.get(key)
        self.assertIsNotNone(case, sc.pin_message(SimpleNamespace(
            rule=record["rule"], facing=record["facing"], mirrored=record["mirrored"],
            pin=record["pin"])) + ": and no case the code compiles now is this one")
        said = sc.pin_message(case)
        self.assertEqual(
            {name: record[name] for name in ("pin", "placed", "scenario", "compiled",
                                             "size", "expect", "positional")},
            {"pin": case.pin, "placed": case.placed, "scenario": case.local.digest(),
             "compiled": case.scenario.digest(), "size": list(case.size),
             "expect": case.expect, "positional": case.positional}, said)
        # What the game was handed of the layout's block entities and
        # entities, as the code renders it now: a pin is taken over what
        # they hold, so a change to how a value renders moves only this.
        self.assertEqual(record.get("rendered"), sc.rendering_digest(case.layout),
                         f"{said}: what the game was handed of its block entities and "
                         f"entities is not what the code hands it now")
        judged = vendored_judgment(family, *key)
        self.assertIs(judged.case, case, said)
        # The traces it keeps, and how many copies each stands for: a
        # failure or a split keeps its groups, a deterministic case its one
        # trace, and a pass that may differ by chance no trace at all.
        kept = [(group.trace, group.copies) for group in judged.groups]
        groups = record["groups"]
        met = record.get("groups_met")
        if met is not None:
            self.assertJudgedAsSampled(record, case, judged, said)
            return
        if groups:
            self.assertEqual(kept, [(group["trace"], group["copies"]) for group in groups],
                             said)
            if record["trace"] is not None:
                self.assertEqual([digest for digest, _ in kept], [record["trace"]], said)
            every = set(range(256))
            ran = [every if group["classes"] == "all" else set(group["classes"])
                   for group in groups]
            classes = every if record["classes"] == "all" else set(record["classes"])
            self.assertEqual(set().union(*ran), classes, said)
            self.assertEqual(sorted({s for group in groups for s in group["seams"]}),
                             record["seams"], said)
        elif record["trace"] is not None:
            self.assertEqual(kept, [(record["trace"], record["runs"]["copies"])], said)
        else:
            self.assertEqual((record["verdict"], record["deterministic"]),
                             ("pass", False), said)
            self.assertEqual(kept, [], said)
            return
        self.assertEqual(list(judged.digests), [digest for digest, _ in kept],
                         f"{said}: a trace it keeps is not the trace its digest names")
        self.assertEqual(record["deterministic"], judged.deterministic, said)
        self.assertEqual(judged.copies, record["runs"]["copies"], said)
        self.assertEqual(judged.held, record["held"], said)
        self.assertEqual(record["verdict"], judged.verdict, said)
        self.assertEqual((record["measures"], record["spread"]),
                         (judged.measures, judged.spread), said)
        self.assertEqual(record["wake_changes"], judged.wake_changes, said)
        if record["verdict"] == "pass":
            self.assertEqual((record["played"], record["build_changes"]),
                             (judged.played, judged.build_changes), said)
        else:
            self.assertEqual((record["played"], record["build_changes"]), (None, None),
                             said)
        if record["verdict"] != "fail":
            self.assertIsNone(record["failures"], said)
            return
        self.assertFailuresListed(record, judged, said)

    def assertJudgedAsSampled(self, record, case, judged, said):
        """``record``, a failure that keeps fewer groups than its copies
        split into (``groups_met``, ``probe_machines.recorded_groups``),
        held to the traces it keeps judged again: a failure whose case's
        trace is chance, which split past ``CHANCE_GROUPS``; its kept
        groups those named, standing for no more copies, held copies,
        classes or seams than it ran; every trace it keeps one its listed
        failures were met in, so each fails, and its failures listed as
        any failure's are; its measures each kept trace's where the record
        names one, and inside its spread; its wake no more than the most
        the record names. What only the copies it left out could show is
        the record's alone."""
        met = record["groups_met"]
        groups = record["groups"]
        self.assertEqual(record["verdict"], "fail", said)
        self.assertTrue(pm.trace_by_chance(case), said)
        self.assertGreater(met, pm.CHANCE_GROUPS, said)
        self.assertFalse(record["deterministic"], said)
        self.assertIsNone(record["trace"], said)
        self.assertEqual([(group.trace, group.copies) for group in judged.groups],
                         [(group["trace"], group["copies"]) for group in groups], said)
        self.assertEqual(list(judged.digests), [group["trace"] for group in groups],
                         f"{said}: a trace it keeps is not the trace its digest names")
        self.assertLessEqual(judged.copies + met - len(groups), record["runs"]["copies"],
                             said)
        self.assertLessEqual(judged.held, record["held"], said)
        every = set(range(256))
        classes = every if record["classes"] == "all" else set(record["classes"])
        for group in groups:
            ran = every if group["classes"] == "all" else set(group["classes"])
            self.assertLessEqual(ran, classes, said)
            self.assertLessEqual(set(group["seams"]), set(record["seams"]), said)
        self.assertTrue(all(not outcome.held for outcome in judged.outcomes), said)
        self.assertEqual(judged.verdict, "fail", said)
        spread = record["spread"] or {}
        for outcome in judged.outcomes:
            for name, value in record["measures"].items():
                self.assertEqual(outcome.measures.get(name), value, f"{said}: {name}")
            for name, (least, most) in spread.items():
                value = outcome.measures.get(name)
                if value is None:
                    self.assertIsNone(most, f"{said}: {name}")
                else:
                    self.assertIsNotNone(least, f"{said}: {name}")
                    self.assertLessEqual(least, value, f"{said}: {name}")
                    self.assertTrue(most is None or value <= most, f"{said}: {name}")
        self.assertLessEqual(judged.wake_changes, record["wake_changes"], said)
        self.assertEqual((record["played"], record["build_changes"]), (None, None), said)
        self.assertFailuresListed(record, judged, said)

    def assertFailuresListed(self, record, judged, said):
        """The failures ``record`` lists, held to the traces it keeps judged
        again (``judged``)."""
        # The failures it lists are the first eight the copies met, each a
        # failure some trace that did not hold meets, and the first of them
        # the first of such a trace's.
        fields = ("scenario", "expect", "observed", "tick")

        def shown(failure) -> tuple:
            made = pm.failure_record(failure, 1, 1, "")
            return tuple(made[name] for name in fields)

        failing = [(outcome, group.copies)
                   for outcome, group in zip(judged.outcomes, judged.groups)
                   if not outcome.held]
        listed = record["failures"]
        self.assertEqual(len(listed), min(8, sum(copies * len(outcome.failures)
                                                for outcome, copies in failing)), said)
        self.assertIn(tuple(listed[0][name] for name in fields),
                      {shown(outcome.failures[0]) for outcome, _ in failing}, said)
        met = {shown(failure) for outcome, _ in failing for failure in outcome.failures}
        for entry in listed:
            self.assertIn(tuple(entry[name] for name in fields), met, said)

    def test_every_record_names_the_sites_the_planner_stands_its_copies_at(self):
        """The sites a record says its copies stood at, which no trace
        keeps, held to the planner: a layout that meets no
        position-ordered collection stands one copy an execution, at the
        classes ``_one_copy`` picks, exactly; a positional one stands the
        interior classes its sweep holds (all 256 for every layout so far)
        and as many seamed residues as the sweep lays, each seamed for the
        layout's size, the carry side's and the borrow side's apart, and
        each side in rows stepping by the sweep's pitch, in the lengths the
        sweep lays them. A positional record's residues themselves follow
        where its launch laid its cases out, which a rerun of one rule
        moves, so their shape is held here, and each residue exactly by
        the reference cell its copy was taken at, which the record names
        among its ``seam_refs``: that cell's hash must give it, as gate 2
        held each copy's own hash when it ran. A record whose sites the
        planner would not stand, or whose residues their cells do not
        give, fails naming the command that runs its rule again; and every
        positional record must name its ``seam_refs``."""
        compiled = compiled_cases()
        # A sweep's sites follow the blocks' box and its reference, and the
        # structure's size, whose width sets the pitch of a row and whose
        # depth the step between rows: a layout's volume can make it wider
        # than its blocks' box (a piston rig's arm and sweep cells do), so
        # two layouts of one blocks' box need not share a sweep, and only
        # records alike in all three share one.
        sweeps: dict = {}
        held = {True: 0, False: 0}
        stages = 0
        unnamed = []
        for family, data in sorted(shipped_families().items()):
            for record in data["cases"]:
                key = (record["rule"], record["facing"], record["mirrored"],
                       record["scenario_name"])
                with self.subTest(family=family, rule=record["rule"],
                                  frame=(record["facing"], record["mirrored"])):
                    case = compiled.get(key)
                    self.assertIsNotNone(case, f"no case the code compiles now is {key}")
                    staged = record.get("stage", False)
                    self.assertEqual(staged, pm.is_stage(case), sc.pin_message(case))
                    shape = (tuple(case.size), tuple(case.reference),
                             pm._structure_size(case), staged)
                    if shape not in sweeps:
                        plan = pm.plan_staged if staged else pm.plan_sweep
                        sweeps[shape] = plan(
                            case, (0, pm.FLOOR + pm.MARGIN + case.reference[1], 0))
                    self.assertSitesAsPlanned(record, case, sweeps[shape])
                    held[record["positional"]] += 1
                    if staged:
                        stages += 1
                        self.assertEqual(record.get("seam_refs"), [], sc.pin_message(case))
                    elif record["positional"] and record.get("seam_refs") is None:
                        unnamed.append(sc.pin_message(case))
                    elif record.get("seam_refs") is not None:
                        self.assertResiduesTheirCellsGive(record, case)
        self.assertTrue(held[True] and held[False], held)
        # The later track's group 14's stages, the cooker's four and the
        # shear station's two, and its group 16's, the mob tower's three, in
        # eight frames each.
        self.assertEqual(stages, 8 * (4 + 2 + 3))
        if unnamed:
            self.fail(f"{len(unnamed)} positional records name no seam_refs, the cell "
                      f"each seamed residue was taken at, so nothing holds those "
                      f"residues but their shape; the first: {unnamed[0]}")

    def assertResiduesTheirCellsGive(self, record, case):
        """Each of ``record``'s seamed residues, recomputed from the cell its
        ``seam_refs`` names for it, in residue order: a seamed site of the
        layout's size at that residue."""
        said = sc.pin_message(case)
        refs, seams = record["seam_refs"], record["seams"]
        self.assertEqual(len(refs), len(seams), said)
        for reference, residue in zip(refs, seams):
            site = sc.hash_class(tuple(reference), case.size)
            self.assertEqual((site.interior, site.residue), (False, residue),
                             f"{said}: its seam_refs name {reference} for residue "
                             f"0x{residue:05x}, whose hash gives {site}")

    def assertSitesAsPlanned(self, record, case, sweep):
        """``record``'s classes and residues, held to where ``sweep``, the
        planner's sweep of ``case``, stands its copies (see the test
        above)."""
        said = sc.pin_message(case)
        self.assertEqual(sweep.size, tuple(case.size), said)
        ran = list(range(256)) if record["classes"] == "all" else record["classes"]
        if not case.positional or pm.is_stage(case):
            standing = [copy for p in range(pm.LAUNCHES * pm.REPEATS)
                        for copy in pm._one_copy(sweep, p)]
            self.assertEqual(
                (ran, record["seams"]),
                (sorted({copy.hash_class.index for copy in standing
                         if copy.hash_class.interior}),
                 sorted({copy.hash_class.residue for copy in standing
                         if not copy.hash_class.interior})), said)
            return
        interior = {copy.hash_class.index for copy in sweep.copies
                    if copy.hash_class.interior}
        self.assertEqual((sorted(interior - set(ran)), sorted(set(ran) - interior),
                          len(ran)), ([], [], len(interior)),
                         f"{said}: the classes it names that the sweep does not "
                         f"stand, and those the sweep stands that it does not name")
        seams = record["seams"]
        for residue in seams:
            # (residue - 31 * 64, 64, 0) hashes to the residue itself.
            site = sc.hash_class((residue - 31 * 64, 64, 0), case.size)
            self.assertEqual((site.interior, site.residue), (False, residue),
                             f"{said}: residue {residue:#07x} is no seamed site "
                             f"of a layout of size {case.size}")

        def side(residue: int) -> str:
            if not sweep.sweepable:
                return "every copy seamed"
            return "borrow" if residue & 0xFFFF <= 992 else "carry"

        planned: dict = {}
        rows: dict = {}
        for copy in sweep.copies:
            if not copy.hash_class.interior:
                rows.setdefault(copy.reference[2], []).append(copy.hash_class.residue)
        for row in rows.values():
            planned.setdefault(side(row[0]), []).append(len(row))
        found: dict = {}
        for residue in seams:
            found.setdefault(side(residue), set()).add(residue)
        self.assertEqual(sorted(found), sorted(planned), said)
        mask = 0xFFFFF
        for name, lengths in sorted(planned.items()):
            # Each row a run of residues ``pitch`` apart, started where the
            # residue before it is no member.
            left, runs = set(found[name]), []
            while left:
                start = min((residue for residue in left
                             if (residue - sweep.pitch) & mask not in left),
                            default=min(left))
                run, step = 0, start
                while step in left and run < max(lengths):
                    left.remove(step)
                    run += 1
                    step = (step + sweep.pitch) & mask
                runs.append(run)
            self.assertEqual(sorted(runs), sorted(lengths),
                             f"{said}: its {name} residues stand in rows of "
                             f"{sorted(runs)}, and the planner lays rows of "
                             f"{sorted(lengths)}, {sweep.pitch} apart")

    def test_the_race_split_where_its_sites_predict(self):
        """``bench.locational`` varied in exactly the two traces the race
        has, each piston winning at the 128 classes and the residues where
        the wire set's order says it wins: every copy as
        ``predict_locational`` names it."""
        data = shipped("bench.json")
        record = shipped_case(data, "bench.locational")
        size = pm._structure_size(bench("bench.locational"))
        groups = record["groups"]
        self.assertEqual((record["verdict"], len(groups)), ("varies", 2))
        winners = [pm.locational_winner(data["traces"][group["trace"]], size)
                   for group in groups]
        self.assertEqual(sorted(winners), ["east", "west"])
        classes, residues = [], []
        for group, winner in zip(groups, winners):
            ran = list(range(256)) if group["classes"] == "all" else group["classes"]
            wrong = [index for index in ran if pm.predict_locational(
                (4096 + 65536 * (index >> 4) + (index & 15), 0, 0)) != winner]
            wrong += [residue for residue in group["seams"]
                      if pm.predict_locational((residue, 0, 0)) != winner]
            self.assertEqual((len(ran), wrong), (128, []), winner)
            classes += ran
            residues += group["seams"]
        self.assertEqual(sorted(classes), list(range(256)))
        self.assertEqual(sorted(residues), record["seams"])
        self.assertEqual(sum(group["copies"] for group in groups), record["runs"]["copies"])

    def test_the_calibration_supports_the_planners_reach(self):
        """The bench's own calibration launches, as ``bench.json`` keeps
        them, at the distances the tool measures, support ``PLAYER_REACH``,
        set from the table ``--calibrate`` printed, as its comment records:
        gate 4 finds nothing."""
        table = shipped("bench.json")["calibration"]
        alone, near = pm.calibration_cases()
        self.assertEqual({key: sorted(found, key=int) for key, found in table.items()},
                         {"without_player": [c["label"][1:] for c in alone.clusters],
                          "with_player": [c["label"][1:] for c in near.clusters]})
        self.assertIsNotNone(pm.PLAYER_REACH)
        self.assertEqual(pm.calibration_faults(table, pm.PLAYER_REACH), [])


class PlayTests(unittest.TestCase):
    """The play table: every property a passing case changed after its
    wake, the build's own properties left out, and nothing from a case
    that failed or varied, whatever its traces show."""

    def test_the_shipped_table_plays_the_union_of_the_shipped_passes(self):
        families = shipped_families()
        union: dict = {}
        for data in families.values():
            for case in data["cases"]:
                if case["verdict"] == "pass":
                    for block, props in (case["played"] or {}).items():
                        union.setdefault(block, set()).update(set(props) - sc.NEVER_PLAY)
        expected = {block: frozenset(props) for block, props in union.items() if props}
        self.assertEqual(proven.PLAYED, expected)
        self.assertEqual(pm.played_union(families), expected)
        # The levers' found states and the lamps' records of the bench's
        # lamp line, whatever later families add: a use's found state is an
        # observation, and a trace shows play at a cell it observes twice
        # after the wake.
        self.assertLessEqual({"powered"}, proven.PLAYED["minecraft:lever"])
        self.assertLessEqual({"lit"}, proven.PLAYED["minecraft:redstone_lamp"])

    def test_what_a_failing_or_varying_case_showed_plays_nothing(self):
        """The twin's copies met the lever off and then on, and the race's
        pistons extended: play their traces show, judged again
        (:func:`vendored_judgment`), and none of it counts, since a broken
        machine's changes must not make another machine's ``verify``
        laxer."""
        data = shipped("bench.json")
        failing = []
        for rule, shown in (("bench.lamp_line_twin", ("minecraft:lever", "powered")),
                            ("bench.locational", ("minecraft:piston", "extended"))):
            record = shipped_case(data, rule)
            self.assertIsNone(record["played"])
            judged = vendored_judgment("bench", rule, "south", False, record["scenario_name"])
            self.assertIs(judged.case, bench(rule))
            self.assertEqual([group.trace for group in judged.groups],
                             [group["trace"] for group in record["groups"]])
            for outcome in judged.outcomes:
                self.assertIn(shown, outcome.played)
            failing.append(record)
        self.assertEqual(pm.played_union({"bench": dict(data, cases=failing)}), {})
        self.assertNotIn("minecraft:piston", pm.played_union({"bench": data}))

    def test_a_use_met_twice_plays_the_levers_powered(self):
        """The canned copies with their end snapshot left out: the lever is
        seen only where the two uses met it, off and then on, which is
        ``lever.powered``; met off by both, it plays nothing."""
        unwatched = pm.compile_layout_cases(
            "bench.lamp_line", "bench", pm._lamp_line("west"),
            (Scenario("toggle", pm.toggle().steps[:-1]),), frames=(("south", False),))[0]
        lever, lamp = ("minecraft:lever", "powered"), ("minecraft:redstone_lamp", "lit")
        for result in canned_results():
            for copy in result["copies"]:
                with self.subTest(run=result["run"], copy=copy["label"]):
                    del copy["snapshots"]["end"]
                    found = pm.evaluate(unwatched, copy)
                    self.assertTrue(found.held)
                    self.assertEqual(found.played, frozenset({lever, lamp}))
                    copy["events"][3]["found"] = LEVER_OFF
                    self.assertEqual(pm.evaluate(unwatched, copy).played, frozenset({lamp}))

    def test_a_wake_corrects_and_a_build_change_is_no_play(self):
        """A canned copy whose wake flickered the repeater teaches no play
        of it -- the wake's change is counted, and the copy fails for it --
        and a canned run whose end snapshot shows the repeater at another
        delay passes with the delay among its build changes, and plays only
        the lever and the lamp."""
        case = bench("bench.lamp_line")
        powered = REPEATER.replace("powered=false", "powered=true")
        flicker = canned_results()[0]["copies"][0]
        flicker["events"][0]["settle"] = [
            {"at": [4, 1, 2], "was": REPEATER, "now": powered, "tick": 2},
            {"at": [4, 1, 2], "was": powered, "now": REPEATER, "tick": 4}]
        found = pm.evaluate(case, flicker)
        self.assertEqual((found.held, found.wake_changes), (False, 1))
        self.assertEqual(found.played, frozenset({("minecraft:lever", "powered"),
                                                  ("minecraft:redstone_lamp", "lit")}))
        slower = canned_results()
        for result in slower:
            for copy in result["copies"]:
                palette = copy["snapshots"]["end"]["palette"]
                palette[palette.index(REPEATER)] = REPEATER.replace("delay=1", "delay=2")
        judgment = pm.judge(case, [(1, r["run"], r) for r in slower])
        self.assertEqual((judgment.verdict, judgment.build_changes, judgment.played),
                         ("pass", {"minecraft:repeater": ["delay"]},
                          {"minecraft:lever": ["powered"], "minecraft:redstone_lamp": ["lit"]}))
        self.assertEqual(pm.played_union({"bench": {"cases": [pm.case_record(judgment)]}}),
                         {"minecraft:lever": frozenset({"powered"}),
                          "minecraft:redstone_lamp": frozenset({"lit"})})


if __name__ == "__main__":
    unittest.main()
