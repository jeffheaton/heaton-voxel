"""The pure halves of tools/bench_machine.py: the bench a session records
its own verdicts with.

The bench runs the game's own test server, so its launches run on the
steward's machine and nowhere else. Everything round them is plain Python
over values, and each is driven here over inputs built in the test, the
game never started: a box read back from a stone scene
(``tests/machine_scene.py``) that a hopper run was laid in by
``Builder.stamp`` -- never by the machine writer, so the bench is held
apart from it -- the read's refusals, the scenario files, the comparison of
the static model's reading with what a wake moved, the bench file
``--record`` writes and what a Builder and ``proof_of`` make of it, what
refuses a run and the site it stands a copy at, the reproduction a
disagreement leaves, and the seeded read-back's judgment.

The seeded read-back the game itself ran (``fixtures/machines/seeded/``)
is judged again here otherwise: its input is the game's vendored result,
never one built in the test, and what the test server was handed there was
the machine writer's own bytes, so the world it was handed is made again
by ``Builder.machine``, as that run made it, and what it stores now is held
to what the game held of it then.

Where ``main()`` launches, ``game_harness.run`` is a fake that answers every
copy the plan stood: a hopper run's ``carry`` answered as the driver would
answer a copy that held (its measures the bytecode's arithmetic, 29 and
533), or that did not, or with the run itself altered -- a fault of the
harness, a copy lost, other feature flags; and a lamp line's ``toggle``
answered by the game's own copy in the canned run
(``fixtures/machines/canned/``), which is positional. The installed game's
version and ``Bench.java``'s digest are
patched to the shipped table's, so the run is one a bench file may be
recorded of; nothing here starts Java.
"""

from __future__ import annotations

import contextlib
import functools
import importlib
import io
import json
import os
import re
import shlex
import shutil
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

from heaton_voxel.blocks import AIR_BLOCKS as AIR_IDS
from heaton_voxel.blocks import BLOCK_BIOMES_DATA_VERSION, BlockState
from heaton_voxel.craft import Builder, block_registry, redstone
from heaton_voxel.craft import contents as craft_contents
from heaton_voxel.craft.build.machines import catalog, proven
from heaton_voxel.craft.build.machines import scenario as sc
from heaton_voxel.craft.build.machines import stock
from heaton_voxel.craft.build.machines.amenities import (LampSwitch, NightLights,
                                                         SwitchedLights)
from heaton_voxel.craft.build.machines.adders import Calculator
from heaton_voxel.craft.build.machines.adders import shown as adder_shown
from heaton_voxel.craft.build.machines.bamboo import BambooFarm
from heaton_voxel.craft.build.machines.bookkey import BookKey
from heaton_voxel.craft.build.machines.canes import CaneFarm
from heaton_voxel.craft.build.machines.circuit import Circuit
from heaton_voxel.craft.build.machines.displays import SevenSegment
from heaton_voxel.craft.build.machines.droppers import DropperElevator
from heaton_voxel.craft.build.machines.door3 import PistonDoor3
from heaton_voxel.craft.build.machines.door4 import PistonDoor4
from heaton_voxel.craft.build.machines.fireworks import FireworkShow
from heaton_voxel.craft.build.machines.flipflops import TFlipFlop
from heaton_voxel.craft.build.machines.flush import JebDoor
from heaton_voxel.craft.build.machines.flying import FlyingMachine
from heaton_voxel.craft.build.machines.halls import TradingHall
from heaton_voxel.craft.build.machines.gourds import GourdFarm
from heaton_voxel.craft.build.machines.harvester import PistonHarvester
from heaton_voxel.craft.build.machines.hatches import HatchEntrance
from heaton_voxel.craft.build.machines.hidden import HiddenDoor
from heaton_voxel.craft.build.machines.itemways import HopperClock, HopperRun, ItemSorter
from heaton_voxel.craft.build.machines.layout import state_text
from heaton_voxel.craft.build.machines.lifts import PistonElevator
from heaton_voxel.craft.build.machines.locks import CombinationLock
from heaton_voxel.craft.build.machines.memory import MemoryArray
from heaton_voxel.craft.build.machines.music import NoteSequencer
from heaton_voxel.craft.build.machines.parts import Part
from heaton_voxel.craft.build.machines.pistons import PistonDoor
from heaton_voxel.craft.build.machines.proof import proof_of
from heaton_voxel.craft.build.machines.ram import Ram
from heaton_voxel.craft.build.machines.smelters import SmelterArray
from heaton_voxel.craft.build.machines.stations import CartStation
from heaton_voxel.craft.build.machines.storage import StorageHall
from heaton_voxel.craft.build.machines.unload import UnloadStation
from heaton_voxel.craft.build.machines.standing import motion_check
from heaton_voxel.craft.build.machines.scenario import (
    FACINGS, FRAMES, LOCAL_FAMILY, Expect, Grow, Holds, Put, Sample, Scenario, SetTime,
    Snapshot, Still, Unchanged, Use, Wait, Wake, hash_class, position_hash,
    read_local_verdicts, verdict_for, wire_set_order)
from heaton_voxel.craft.build.machines.timing import DaylightClock, RepeaterClock
from heaton_voxel.craft.contents import Occupant, Stack, kind_of
from heaton_voxel.craft.errors import Refused
from heaton_voxel.craft.geometry import Frame
from heaton_voxel.craft.worksite import list_worksites
from heaton_voxel.nbt import (NBT, TAG_COMPOUND, TAG_DOUBLE, TAG_FLOAT, TAG_INT,
                              TAG_STRING, NBTError, TagByte, TagCompound, TagDouble,
                              TagFloat, TagInt, TagList, TagLong, TagString)
from heaton_voxel.schem import Schematic, properties_rotated_cw
from heaton_voxel.schem.structure import STRUCTURE_VOID
from heaton_voxel.snbt import parse_snbt, to_snbt
from heaton_voxel.world import NETHER, OVERWORLD, MinecraftSave
from tests.machine_scene import AFTER, BEFORE, FLOOR, PLAYER_FILE, MachineSceneCase
from tests.machine_scene import scene as stone_scene

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_TOOLS = os.path.join(_ROOT, "tools")


def _load(name: str, directory: str = _TOOLS):
    # The tools import their siblings by bare name, as they do when run as
    # scripts, and the examples are scripts too; the directory is on the
    # path only for the import.
    sys.path.insert(0, directory)
    try:
        return importlib.import_module(name)
    finally:
        sys.path.remove(directory)


bm = _load("bench_machine")
pm = bm.pm
gh = bm.game_harness

DV = proven.DATA_VERSION
#: The installed game's version.json as the bench reads it: the shipped
#: table's game, so a run is one a bench file may be recorded of.
VERSION = {"id": proven.GAME_VERSION, "world_version": proven.DATA_VERSION,
           "pack_version": {"data_major": 121, "data_minor": 0}}
#: What the driver records of every test: the shipped table's flags, the
#: overworld, and the bench's rules, clock and weather.
FEATURES = [f"minecraft:{name}" for name in proven.FEATURES]
DISABLED = [f"minecraft:{name}" for name in proven.DISABLED]
ENVIRONMENT = {"rules": {rule: str(value).lower() if isinstance(value, bool) else str(value)
                         for rule, value in gh.BENCH_RULES.items()},
               "clock": gh.BENCH_CLOCK, "raining": False, "thundering": False}
#: The header a bench file of this run names: the shipped table's.
HEADER = {"game": proven.GAME_VERSION, "data_version": proven.DATA_VERSION,
          "features": list(proven.FEATURES), "disabled": list(proven.DISABLED),
          "bench": proven.BENCH, "protocol": pm.PROTOCOL}
#: The sentence every static reading ends with.
D7 = "This says it sits as written. Nothing here has run it."

RUN = HopperRun(casing="minecraft:stone")
#: The floor block under the hopper run's intake, in a stone scene: two
#: blocks over the scene's stone, so the box round the run holds the run's
#: own cells and air, and no terrain, which a box read pins with the rest.
ORIGIN = (0, FLOOR + 2, 0)
CARGO = stock.CARGO
#: The ticks after the put the bytecode's arithmetic gives a hopper run's
#: first item and its 64th in the chest.
FIRST, ALL = 29, 533
#: A box of air over the stone in the scene's chunk (1, 0), and one in its
#: chunk (0, 0) beside the hopper run: boxes with nothing in them to read,
#: whose chunks alone a read is refused for.
AIR_CHUNK = (1, 0)
AIR_BOX = ((20, FLOOR + 1, 4), (22, FLOOR + 1, 6))
BESIDE_BOX = ((4, FLOOR + 1, 4), (6, FLOOR + 1, 6))


def _status_key(chunk) -> str:
    """The key a chunk's status is stored under: ``status`` from 26.4's
    MoveNoiseBiomesFix (DataVersion 5116) and ``Status`` before it, as the
    reader reads it by the chunk's own DataVersion."""
    return ("status" if int(chunk.data["DataVersion"])
            >= BLOCK_BIOMES_DATA_VERSION else "Status")


def laid(save, circuit, origin, facing="south", data_version=DV):
    """``circuit`` (unplaced) stamped into ``save`` by ``Builder.stamp`` so
    that it stands as ``circuit.turned(Frame(origin, facing))`` stands --
    its schematic's origin the floor block under local ``(0, 0, 0)``,
    turned clockwise a quarter a step from south -- and that placed circuit
    returned."""
    Builder(save).stamp(circuit.to_schematic(data_version), origin,
                        rotate=90 * FACINGS.index(facing))
    return circuit.turned(Frame(origin, facing))


def box_args(placed) -> list:
    low, high = placed.box()
    return ["--box", *(str(v) for v in low), *(str(v) for v in high)]


def frame_args(origin, facing="south") -> list:
    return ["--frame", *(str(v) for v in origin), facing]


def scenario_file(directory, name, scenarios) -> str:
    """A scenario file holding ``scenarios``: one object for one, a list for
    more."""
    path = os.path.join(directory, name)
    data = ([s.to_json() for s in scenarios] if len(scenarios) > 1
            else scenarios[0].to_json())
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(data, handle)
    return path


@contextlib.contextmanager
def quiet():
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        yield out


def read_back_cases(path) -> list:
    """The case records of the bench file at ``path``, once
    ``read_local_verdicts`` has read it whole."""
    read_local_verdicts(path)
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)["cases"]


# -- the driver's answers ----------------------------------------------------


def _box_texts(structure) -> list:
    palette = ["minecraft:air" if state.name == STRUCTURE_VOID else state_text(state)
               for state in structure.palette]
    return [palette[slot] for slot in structure.indices()]


def _shot(texts, held, tick) -> dict:
    palette, cells, seen = [], [], {}
    for text in texts:
        if text not in seen:
            seen[text] = len(palette)
            palette.append(text)
        cells.append(seen[text])
    return {"tick": tick, "palette": palette, "cells": cells, "block_entities": dict(held)}


def answered(test, plan, *, all_in=ALL, wake=()) -> dict:
    """One copy of the protocol-2 case ``test`` as the driver writes one,
    standing where ``plan`` (one of the copies a run's plan lists) stands:
    its box as the structure places it, every block entity with it, and an
    event for each step -- a wake moving ``wake``'s changes, a put done, a
    count in a window met ``FIRST`` ticks after the put for the first and
    ``all_in`` for the second (never, where None), and a count at once of
    nothing -- as a hopper run's ``carry`` and the bench's ``idle`` ask."""
    structure = test.structure
    width, _, length = structure.size
    texts = _box_texts(structure)
    held = {f"{x - 1},{y - 1},{z - 1}": to_snbt(TagCompound(
                (k, v) for k, v in tag.items() if k != "id"))
            for (x, y, z), tag in sorted(structure.block_entities.items())}

    def state(at):
        x, y, z = at
        return texts[(y + 1) * width * length + (z + 1) * width + (x + 1)]

    events, snapshots = [], {"_placed": _shot(texts, held, 0)}
    tick = last = 0
    windows = 0
    for step in test.steps:
        op = step["op"]
        if op == "snapshot":
            snapshots[step["name"]] = _shot(texts, held, tick)
        elif op == "wake":
            events.append({"tick": tick, "op": "wake", "immediate": [dict(c) for c in wake],
                           "settle": [], "pending": 0})
            tick += step["settle"]
        elif op == "wait":
            tick += step["ticks"]
        elif op == "put":
            events.append({"tick": tick, "op": "put", "at": step["at"], "slot": step["slot"],
                           "item": step["item"], "count": step["count"], "done": True,
                           "found": state(step["at"]), "before": {"item": None, "count": 0}})
            last = tick
        elif op == "wait_until":
            asked = step["holds"]
            delay = FIRST if windows == 0 else all_in
            windows += 1
            met = delay is not None
            count = asked["count"] if met else 12
            events.append({"tick": tick, "op": "wait_until", "label": step["label"],
                           "at": step["at"], "since": last,
                           "satisfied": last + delay if met else None,
                           "state": state(step["at"]), "items": {asked["item"]: count}})
            tick = last + delay if met else max(tick, last + step["timeout"])
        elif op == "record":
            events.append({"tick": tick, "op": "record", "label": step["label"],
                           "at": step["at"], "state": state(step["at"]), "items": {}})
        else:
            raise AssertionError(f"no answer written for the op {op}")
    reference = tuple(plan["reference"])
    return {"label": plan["label"], "at": list(plan["at"]), "reference": list(reference),
            "hash": position_hash(*reference), "set_order": list(wire_set_order(*reference)),
            "occupied_before": 0, "events": events, "snapshots": snapshots, "samples": {}}


@functools.lru_cache(maxsize=None)
def _canned_copy() -> dict:
    """The canned run's first copy, read once a process: what the judge
    reads of a copy it never changes, so every answer may share it."""
    with open(os.path.join(_ROOT, "fixtures", "machines", "canned", "out", "canned#1.json"),
              encoding="utf-8") as handle:
        return json.load(handle)["copies"][0]


def canned(test, plan) -> dict:
    """The canned run's first copy of ``bench.lamp_line`` facing south, as
    the game wrote it, standing where ``plan`` stands instead."""
    reference = tuple(plan["reference"])
    return {**_canned_copy(), "label": plan["label"], "at": list(plan["at"]),
            "reference": list(reference), "hash": position_hash(*reference),
            "set_order": list(wire_set_order(*reference))}


class Harness:
    """``game_harness.run`` stood in for: each call's tests answered, copy
    by copy, by ``answer(test, plan)``, every repeat its own result, and
    the calls kept."""

    def __init__(self, answer=answered):
        self.answer = answer
        self.calls = []

    def __call__(self, tests, version="26.4.1", *, repeat=1, keep=False, **_):
        self.calls.append([test.id for test in tests])
        results = {}
        for test in tests:
            runs = []
            for number in range(1, repeat + 1):
                runs.append({
                    "protocol": 2, "id": test.id, "run": number, "mode": "copies",
                    "game": VERSION["id"], "data_version": VERSION["world_version"],
                    "features": FEATURES, "disabled": DISABLED,
                    "dimension": "minecraft:overworld", "environment": ENVIRONMENT,
                    "faults": [],
                    "copies": [self.answer(test, plan)
                               for plan in test.runs[number - 1]["copies"]]})
            results[test.id] = runs
        return gh.HarnessRun(returncode=0, seconds=0.0, workdir="", results=results)


class Altered(Harness):
    """:class:`Harness`, each launch's run then handed to ``alter(launch,
    run)``, which may change it, and returned as it leaves it."""

    def __init__(self, alter, answer=answered):
        super().__init__(answer)
        self.alter = alter

    def __call__(self, tests, version="26.4.1", **kwargs):
        run = super().__call__(tests, version, **kwargs)
        return self.alter(len(self.calls), run) or run


def _with_faults(launch, run):
    """The run as it came, the harness reporting a fault of its own."""
    return gh.HarnessRun(returncode=1, seconds=0.0, workdir="", results=run.results,
                         faults=["the test server exited 1"])


def _one_copy_lost(launch, run):
    """The last launch's last repeat less its last copy."""
    if launch == pm.LAUNCHES:
        for results in run.results.values():
            results[-1]["copies"] = results[-1]["copies"][:-1]


def _other_flags_once(launch, run):
    """The last launch's first result run with ``trade_rebalance`` off."""
    if launch == pm.LAUNCHES:
        for results in run.results.values():
            results[0]["features"] = ["minecraft:vanilla"]


def _other_flags_always(launch, run):
    """Every result run with ``trade_rebalance`` off."""
    for results in run.results.values():
        for result in results:
            result["features"] = ["minecraft:vanilla"]


#: The stone scene with the hopper run laid and saved, as its directories
#: and files -- each relative, each file's bytes -- built by the first
#: :class:`BenchCase` of a process and written out afresh for every one.
_LAID: list = []


def _listing(directory) -> tuple:
    """``(directories, files)`` under ``directory``, each sorted."""
    folders, files = [], []
    for root, names, entries in os.walk(directory):
        folders += [os.path.relpath(os.path.join(root, name), directory) for name in names]
        for name in entries:
            path = os.path.join(root, name)
            with open(path, "rb") as handle:
                files.append((os.path.relpath(path, directory), handle.read()))
    return sorted(folders), sorted(files)


class BenchCase(MachineSceneCase):
    """A stone scene with a hopper run laid facing south at :data:`ORIGIN`,
    a scenario file of its ``carry`` beside it, and ``main`` run with the
    installed game's version and the driver's digest the shipped table's."""

    def setUp(self):
        if not _LAID:
            self.directory, self.save = self.scene()
            laid(self.save, RUN.circuit(), ORIGIN)
            self.save.save()
            _LAID.append(_listing(self.directory))
        else:
            self.directory = tempfile.mkdtemp(prefix="bench-machine-scene-")
            self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)
            folders, files = _LAID[0]
            for folder in folders:
                os.makedirs(os.path.join(self.directory, folder), exist_ok=True)
            for relative, data in files:
                with open(os.path.join(self.directory, relative), "wb") as handle:
                    handle.write(data)
            self.save = MinecraftSave.load(self.directory)
        self.placed = RUN.circuit().turned(Frame(ORIGIN))
        self.files = tempfile.mkdtemp(prefix="bench-machine-")
        self.addCleanup(shutil.rmtree, self.files, ignore_errors=True)
        self.carry = scenario_file(self.files, "carry.json", RUN.scenarios())
        self.out = os.path.join(self.files, "v.json")

    def run_main(self, argv, harness=None):
        harness = harness if harness is not None else Harness()
        with mock.patch.object(pm, "read_version", return_value=dict(VERSION)), \
                mock.patch.object(pm, "bench_digest", return_value=proven.BENCH), \
                mock.patch.object(gh, "run", harness), quiet() as out:
            code = bm.main(argv)
        return code, out.getvalue(), harness

    def world(self, *more, facing="south"):
        return [self.directory, *box_args(self.placed), *frame_args(ORIGIN, facing),
                *more]


# -- reading -----------------------------------------------------------------


class ReadTests(BenchCase):
    """A box read back as the circuit standing in it, and what a read
    refuses before anything is read as a machine. The digests held are
    the rule's own, and the refusals' words this code's own or the case
    compiler's, said so."""

    def test_a_hopper_run_laid_by_stamp_reads_back_to_its_layout_in_its_frame(self):
        """Read in the frame it was laid by, a hopper run stamped facing west
        is the rule's own layout, its pin the digest a Builder looks it up
        by; ``main`` prints that pin, and a dry run launches nothing."""
        directory, save = self.scene()
        placed = laid(save, RUN.circuit(), (20, FLOOR + 2, 4), "west")
        low, high = placed.box()
        read = bm.read_box(save, low, high, frame=Frame((20, FLOOR + 2, 4), "west"))
        self.assertIsNone(read.frame)
        self.assertEqual(read.layout_digest(), RUN.circuit().layout_digest())
        self.assertEqual(bm.box_faults(save, low, high, None,
                                       bm.box_versions(save, low, high)), [])
        save.save()
        code, out, harness = self.run_main(
            [directory, *box_args(placed), *frame_args((20, FLOOR + 2, 4), "west"),
             "--scenario", self.carry, "--dry-run"])
        self.assertEqual(code, 0, out)
        self.assertIn(f"the layout: {RUN.circuit().layout_digest()}", out)
        self.assertEqual(harness.calls, [])
        # Read with no frame, the same blocks are another layout's.
        code, out, _ = self.run_main([directory, *box_args(placed), "--dry-run"])
        self.assertEqual(code, 0, out)
        self.assertNotIn(RUN.circuit().layout_digest(), out)

    def test_what_the_world_round_the_box_changes_is_named_beside_it(self):
        """With nothing round it, the world changes nothing in the model's
        answer. A redstone block set west of the intake, outside the box: the
        box alone stands as the game is handed it, while in the world round
        it the intake is powered and would lock -- named beside the box-alone
        reading, by its local cell."""
        code, out, _ = self.run_main(self.world("--dry-run"))
        self.assertEqual(code, 0, out)
        self.assertIn("the world round it changes nothing in its answer", out)
        intake = self.placed.world_cell(HopperRun.INTAKE)
        self.assertTrue(self.save.set_block(intake[0] - 1, intake[1], intake[2],
                                            BlockState("minecraft:redstone_block")))
        self.save.save()
        code, out, _ = self.run_main(self.world("--dry-run"))
        self.assertEqual(code, 0, out)
        self.assertIn("the model, over the world round the box -- given to no game", out)
        self.assertIn("  (0, 0, 0): in the world round it, ", out)
        self.assertIn("; alone, at rest", out)

    def test_a_world_open_in_the_game_is_refused(self):
        low, high = self.placed.box()
        with mock.patch("heaton_voxel.nbt.world_is_open", return_value=True):
            faults = bm.box_faults(self.save, low, high, None,
                                   bm.box_versions(self.save, low, high))
            code, out, harness = self.run_main(self.world("--scenario", self.carry))
        name = os.path.basename(self.directory)
        self.assertEqual(faults, [f"{name} is open in Minecraft: a read may tear, and the "
                                  f"layout pinned would be one the world never held; "
                                  f"quit to the title screen, or bench a copy"])
        self.assertEqual(code, 2)
        self.assertIn(faults[0], out)
        self.assertEqual(harness.calls, [])

    def test_a_block_entity_in_a_chunk_the_game_would_upgrade_is_refused(self):
        """A hopper run laid in a 26.3 chunk of a 26.4 world: its hoppers'
        block entities are stored at 5023, which the running game's fixer
        would upgrade before the run, so the read is refused naming the
        chunk; the same run in a 26.4 chunk reads."""
        directory, save = self.scene(older=[(0, 0)])
        placed = laid(save, RUN.circuit(), ORIGIN, data_version=BEFORE[DV])
        low, high = placed.box()
        versions = bm.box_versions(save, low, high)
        self.assertEqual(versions, {(0, 0): 5023})
        self.assertEqual(bm.box_faults(save, low, high, None, versions), [
            "chunk (0, 0) is at DataVersion 5023 and holds a minecraft:hopper block "
            "entity, which the 26.4.1 game would upgrade before running: copy the box "
            "into a 26.4.1 world"])
        save.save()
        code, out, _ = self.run_main([directory, *box_args(placed),
                                      *frame_args(ORIGIN), "--dry-run"])
        self.assertEqual(code, 2)
        self.assertIn("would upgrade before running", out)
        low, high = self.placed.box()
        self.assertEqual(bm.box_faults(self.save, low, high, None,
                                       bm.box_versions(self.save, low, high)), [])

    def test_a_structure_void_standing_in_the_box_is_refused(self):
        low, high = self.placed.box()
        void = (high[0], high[1], low[2])
        self.save.set_block(*void, BlockState(STRUCTURE_VOID))
        self.assertEqual(bm.box_faults(self.save, low, high, None,
                                       bm.box_versions(self.save, low, high)), [
            f"a structure void stands at {void}: the bench reads every cell of the "
            f"box as the machine, and a void is a paste's hole, never a block of one"])

    def test_an_entity_in_an_entity_chunk_the_game_would_upgrade_is_refused(self):
        """A hopper minecart stored in a 26.3 entity chunk of a 26.4 world is
        refused naming the entity chunk, as a block entity is: the running
        game's fixer would upgrade it before the run."""
        directory, save = self.scene(old_entities=[(0, 0)])
        stored = save.dimension().entity_chunk(0, 0)
        cell = (6, FLOOR + 3, 6)
        stored.data["Entities"].append(Occupant.minecart("hopper").nbt(DV, cell=cell))
        low, high = (4, FLOOR + 3, 4), (8, FLOOR + 3, 8)
        self.assertEqual(bm.box_faults(save, low, high, None,
                                       bm.box_versions(save, low, high)), [
            "entity chunk (0, 0) is at DataVersion 5023 and holds a "
            "minecraft:hopper_minecart, which the 26.4.1 game would upgrade before "
            "running: copy the box into a 26.4.1 world"])
        # A box beside it, where the entity does not stand, reads.
        self.assertEqual(bm.box_faults(save, (9, FLOOR + 3, 4), (12, FLOOR + 3, 8), None,
                                       bm.box_versions(save, (9, FLOOR + 3, 4),
                                                       (12, FLOOR + 3, 8))), [])

    def test_a_block_entity_no_read_can_place_is_refused(self):
        """A chunk storing a block entity whose ``x``, ``y`` and ``z`` are no
        three whole-number tags in an int's range -- one written as text, as
        a double, as a long past an int, or left out -- or whose cell lies
        outside the chunk is refused naming the chunk, by the box read and by
        the seeded judgment alike, rather than read in a way of this code's
        own: the game reads each by ``CompoundTag.getIntOr`` -- a number as
        its ``intValue``, text and a key left out as 0 -- and moves one
        stored outside its chunk into it (``BlockEntity.getPosFromTag``,
        javap 26.3). A store that is no list, or one of no compounds, is
        refused too. The words are this code's own."""
        low, high = self.placed.box()
        intake = self.placed.world_cell(HopperRun.INTAKE)
        self.assertEqual((intake[0] >> 4, intake[2] >> 4), (0, 0))
        result = game_result(self.save, [(low, high)])
        x, y, z = intake

        def faults(change):
            save = MinecraftSave.load(self.directory)
            data = save.dimension().chunk(0, 0).data
            entry = next(e for e in data["block_entities"]
                         if (e["x"], e["y"], e["z"]) == intake)
            change(data, entry)
            return (bm.box_faults(save, low, high, None, bm.box_versions(save, low, high)),
                    bm.seeded_faults(result, save, [(low, high)]))

        hopper = "a block entity (minecraft:hopper)"
        for name, change, words in (
                ("x as text", lambda d, e: e.update(x=TagString(str(x))),
                 f'chunk (0, 0) stores {hopper} whose x "{x}", y {y}, z {z} are no '
                 f'three whole numbers, which the game reads its own way: what it holds '
                 f'is not read'),
                ("x as a double", lambda d, e: e.update(x=TagDouble(x + 0.5)),
                 f"chunk (0, 0) stores {hopper} whose x {x + 0.5}d, y {y}, z {z} are no "
                 f"three whole numbers"),
                ("z left out", lambda d, e: e.pop("z"),
                 f"chunk (0, 0) stores {hopper} whose x {x}, y {y}, z left out are no "
                 f"three whole numbers"),
                ("x past an int", lambda d, e: e.update(x=TagLong(2 ** 32 + x)),
                 f"chunk (0, 0) stores {hopper} whose x {2 ** 32 + x}L, y {y}, z {z} are "
                 f"no three whole numbers"),
                ("outside its chunk", lambda d, e: e.update(x=TagInt(x + 16)),
                 f"chunk (0, 0) stores {hopper} at {(x + 16, y, z)}, outside it: the game "
                 f"moves it into the chunk as it loads it, so what it holds is not read"),
                ("no list", lambda d, e: d.update(block_entities=TagCompound()),
                 "chunk (0, 0) stores its block entities as a TagCompound, not a list: "
                 "what they hold is not read"),
                ("no compounds", lambda d, e: d.update(
                    block_entities=TagList([TagInt(1)], element_type=TAG_INT)),
                 "chunk (0, 0) stores a TagInt among its block entities, not a block "
                 "entity's compound: what it holds is not read")):
            with self.subTest(name):
                read, seeded = faults(change)
                self.assertEqual(len(read), 1, read)
                self.assertTrue(read[0].startswith(words), read[0])
                self.assertIn(read[0], seeded)

    def test_entity_storage_that_cannot_be_read_is_refused(self):
        """Entity storage that exists and cannot be read is refused naming
        its chunk, never read as a box with nobody in it: bytes that do not
        decode, an ``Entities`` that is no list, and an entity whose ``Pos``
        is no list of three finite numbers -- its numbers written as text,
        or no ``Pos`` at all -- whose cell cannot then be read. The words
        are this code's own."""
        low, high = (4, FLOOR + 3, 4), (8, FLOOR + 3, 8)
        cart = Occupant.minecart("hopper").nbt(DV, cell=(6, FLOOR + 3, 6))
        texts = TagList([TagString(str(float(v))) for v in cart["Pos"]],
                        element_type=TAG_STRING)

        def undecodable(stored):
            stored.release()
            stored._blob = b"not valid zlib data"

        for name, change, words in (
                ("undecodable", undecodable,
                 "entity storage for chunk (0, 0) cannot be read ("),
                ("no list", lambda s: s.data.update(Entities=TagString("none")),
                 "entity storage for chunk (0, 0) cannot be read (its Entities is a "
                 "TagString, not a list); entities may be standing there"),
                ("Pos as text", lambda s: s.data["Entities"].append(TagCompound(
                    {**cart, "Pos": texts})),
                 "entity storage for chunk (0, 0) holds an entity "
                 "(minecraft:hopper_minecart) whose Pos is no three finite numbers, so "
                 "the cell it stands in cannot be read; entities may be standing there"),
                ("no Pos", lambda s: s.data["Entities"].append(TagCompound(
                    (k, v) for k, v in cart.items() if k != "Pos")),
                 "entity storage for chunk (0, 0) holds an entity "
                 "(minecraft:hopper_minecart) whose Pos is no three finite numbers")):
            with self.subTest(name):
                directory, save = self.scene(old_entities=[(0, 0)])
                change(save.dimension().entity_chunk(0, 0))
                found = bm.box_faults(save, low, high, None,
                                      bm.box_versions(save, low, high))
                self.assertEqual(len(found), 1, found)
                self.assertTrue(found[0].startswith(words), found[0])
                self.assertTrue(found[0].endswith("; entities may be standing there"),
                                found[0])

    def test_a_world_is_read_in_one_box(self):
        """Outside ``--seeded`` a world is read in one ``--box``: two are an
        argument error, exit 2, before anything is read or launched."""
        harness = Harness()
        err = io.StringIO()
        with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as caught:
            self.run_main([self.directory, *box_args(self.placed), *box_args(self.placed),
                           "--dry-run"], harness)
        self.assertEqual(caught.exception.code, 2)
        self.assertIn("a world is read in one --box X0 Y0 Z0 X1 Y1 Z1", err.getvalue())
        self.assertEqual(harness.calls, [])

    def test_a_chunk_never_generated_is_refused(self):
        """The scene's chunks end at x 47; a box reaching past them is
        refused naming the chunk."""
        low, high = (40, FLOOR, 0), (50, FLOOR + 1, 2)
        versions = bm.box_versions(self.save, low, high)
        self.assertEqual(versions, {(2, 0): DV, (3, 0): None})
        self.assertEqual(bm.box_faults(self.save, low, high, None, versions), [
            "chunk (3, 0) of the box (40, 63, 0)..(50, 64, 2) was never generated: "
            "no machine stands there to read"])

    def test_a_chunk_the_game_has_not_finished_is_refused(self):
        """A chunk the generator set aside at its features stage is refused
        naming its status, since the game generates over what is written
        there; the same chunk finished reads."""
        save = MinecraftSave.load(self.directory)
        stored = save.dimension().chunk(*AIR_CHUNK)
        stored.data[_status_key(stored)] = TagString("minecraft:features")
        versions = bm.box_versions(save, *AIR_BOX)
        self.assertEqual(bm.box_faults(save, *AIR_BOX, None, versions), [
            "chunk (1, 0) is one the game has not finished generating (its status is "
            "minecraft:features), whose blocks are no machine"])
        stored.data[_status_key(stored)] = TagString("minecraft:full")
        self.assertEqual(bm.box_faults(save, *AIR_BOX, None, versions), [])

    def test_a_chunk_older_than_26_2_is_refused(self):
        """In a 26.2 world, a chunk 1.21.1 saved (DataVersion 3955, the same
        palette form) is older than any game whose block entities and items
        this library read, and refused naming the game to copy the box into;
        a 26.2 chunk of the same world holding no block entity reads beside
        the 26.4 game."""
        directory, save = self.scene(4903)
        save.dimension().chunk(*AIR_CHUNK).data["DataVersion"] = TagInt(3955)
        versions = bm.box_versions(save, *AIR_BOX)
        self.assertEqual(versions, {AIR_CHUNK: 3955})
        self.assertEqual(bm.box_faults(save, *AIR_BOX, None, versions), [
            "chunk (1, 0) is at DataVersion 3955, older than 26.2's 4903, the oldest "
            "game whose block entities and items this library read: copy the box into "
            "a 26.4.1 world"])
        self.assertEqual(bm.box_faults(save, *BESIDE_BOX, None,
                                       bm.box_versions(save, *BESIDE_BOX)), [])

    def test_a_chunk_newer_than_the_running_game_is_refused(self):
        """A 26.3 chunk in a 26.2 world, benched with the 26.2 game, is newer
        than that game can load and refused naming it; a 26.2 chunk of the
        same world reads."""
        directory, save = self.scene(4903, newer=(AIR_CHUNK,))
        versions = bm.box_versions(save, *AIR_BOX)
        self.assertEqual(versions, {AIR_CHUNK: AFTER[4903]})
        self.assertEqual(bm.box_faults(save, *AIR_BOX, None, versions, data_version=4903), [
            "chunk (1, 0) is at DataVersion 5023, newer than the 26.2 game's 4903, which "
            "cannot load it as it stands"])
        self.assertEqual(bm.box_faults(save, *BESIDE_BOX, None,
                                       bm.box_versions(save, *BESIDE_BOX),
                                       data_version=4903), [])

    def test_with_no_frame_the_box_is_read_a_row_over_its_floor(self):
        """Read with no ``--frame``, the box's low corner is local ``(0, 0,
        0)``, a row over the frame's floor block: ``Frame((x0, y0 - 1,
        z0))``, facing south. The hopper run's own floor course is then its
        row 0, so a scenario names the intake a row up; the pin, counted
        from the layout's own corner, is the rule's all the same."""
        low, high = self.placed.box()
        below = bm.read_box(self.save, low, high, frame=Frame((low[0], low[1] - 1, low[2])))
        self.assertEqual(below.blocks[(0, 0, 0)].name, "minecraft:stone")
        self.assertEqual(below.blocks[(0, 1, 0)].name, "minecraft:hopper")
        lifted = RUN.scenarios()[0].mapped(lambda c: (c[0], c[1] + 1, c[2]))
        path = scenario_file(self.files, "lifted.json", (lifted,))
        code, out, _ = self.run_main([self.directory, *box_args(self.placed),
                                      "--scenario", path, "--dry-run"])
        self.assertEqual(code, 0, out)
        self.assertIn(f"the layout: {RUN.circuit().layout_digest()} --", out)
        # The carry as the rule writes it puts into the floor course, which
        # holds no items.
        code, out, _ = self.run_main([self.directory, *box_args(self.placed),
                                      "--scenario", self.carry, "--dry-run"])
        self.assertEqual(code, 2, out)
        self.assertIn("puts into (0, 0, 0), where the layout holds minecraft:stone, "
                      "which holds no items", out)


class ScenarioFileTests(BenchCase):
    """What the bench is asked: scenario files, read against the circuit's
    ports, and its default; the words held are this code's own."""

    def test_one_scenario_or_a_list_of_them(self):
        carry = RUN.scenarios()[0]
        rest = Scenario("rest", (Snapshot("rest"), Wake(), Unchanged("rest")))
        both = scenario_file(self.files, "both.json", (rest, bm.idle()))
        found = bm.load_scenarios([self.carry, both], RUN.circuit())
        self.assertEqual(found, (carry, rest, bm.idle()))
        with self.assertRaises(NBTError) as caught:
            bm.load_scenarios([self.carry, self.carry], RUN.circuit())
        self.assertIn("two scenarios are named 'carry'", str(caught.exception))
        broken = os.path.join(self.files, "broken.json")
        with open(broken, "w", encoding="utf-8") as handle:
            handle.write("{not json")
        with self.assertRaises(NBTError) as caught:
            bm.load_scenarios([broken], RUN.circuit())
        self.assertIn("broken.json: a scenario file is JSON", str(caught.exception))

    def test_a_port_name_is_a_schematics_port_and_no_world_boxs(self):
        """A put into the port ``in`` is the intake where the schematic
        ``to_schematic`` wrote carries the run's ports, and refused for a box
        read from a world, which has none."""
        named = Scenario("fill", (Snapshot("rest"), Wake(), Put("in", CARGO, 1),
                                  Holds("in", CARGO, 1)))
        path = scenario_file(self.files, "fill.json", (named,))
        schem = os.path.join(self.files, "run.schem")
        RUN.circuit().to_schematic(DV).save(schem)
        circuit = bm.read_schematic(schem)
        self.assertEqual(circuit.layout_digest(), RUN.circuit().layout_digest())
        (resolved,) = bm.load_scenarios([path], circuit)
        self.assertEqual(resolved.steps[2], Put(HopperRun.INTAKE, CARGO, 1))
        low, high = self.placed.box()
        read = bm.read_box(self.save, low, high, frame=Frame(ORIGIN))
        with self.assertRaises(NBTError) as caught:
            bm.load_scenarios([path], read)
        self.assertIn("names the port 'in'", str(caught.exception))
        self.assertIn("a box read from a world has no ports", str(caught.exception))

    def test_none_given_is_idle(self):
        """The default: at rest through its wake, block entities and all,
        and still so two hundred ticks on."""
        self.assertEqual(bm.load_scenarios([], RUN.circuit()), (bm.idle(),))
        self.assertEqual(bm.idle().steps, (
            Snapshot("rest"), Wake(), Unchanged("rest", block_entities=True),
            Wait(200), Unchanged("rest", block_entities=True)))
        self.assertFalse(bm.puts_to_work(bm.idle()))
        self.assertTrue(bm.puts_to_work(RUN.scenarios()[0]))


# -- comparing ---------------------------------------------------------------

#: A lever, dust and a lamp in a row on a stone course: small enough that
#: every cell is named below.
LINE = Circuit([Part.block((a, -1, 0), "minecraft:stone", casing=True) for a in range(3)]
               + [Part.lever((0, 0, 0), on="down"), Part.dust((1, 0, 0)),
                  Part.lamp((2, 0, 0))], name="line")
LAMP, DUST, LEVER = (2, 0, 0), (1, 0, 0), (0, 0, 0)


@functools.lru_cache(maxsize=None)
def line_case():
    """``LINE``'s case at rest, facing south, and the model's reading of it
    over the box alone."""
    rest = Scenario("rest", (Snapshot("rest"), Wake(), Unchanged("rest")))
    (case,) = bm.bench_cases(LINE, (rest,), name="line", frames=(("south", False),))
    return case, bm.model_reading(bm.at_layout(LINE, "south", False))


def layout_cell(local) -> tuple:
    return bm.at_layout(LINE, "south", False).world_cell(local)


def judged_wake(moves=(), contents=(), classes=(0,), seams=(), counted=True,
                texts=("{}", "{OutputSignal:3}"), settle=()):
    """A judgment of one trace group whose first wake moved ``moves`` --
    ``(layout cell, was, now)`` -- at once and ``settle`` -- ``(layout cell,
    was, now, tick)`` -- in the ticks after, and changed ``contents``' block
    entities from ``texts[0]`` to ``texts[1]``, each ``counted`` as the
    driver marks it (Bench.java's wake: neither a container nor ticked by
    its block)."""
    payload = {"immediate": [{"at": list(cell), "was": was, "now": now}
                             for cell, was, now in moves],
               "settle": [{"at": list(cell), "was": was, "now": now, "tick": tick}
                          for cell, was, now, tick in settle],
               "pending": 0}
    if contents:
        payload["contents"] = [{"at": list(cell), "was": texts[0], "now": texts[1],
                                "counted": counted} for cell in contents]
    trace = {"events": [[0, "wake", payload]], "snapshots": {}, "samples": {}}
    digest = pm.trace_digest(trace)
    group = pm.Group(digest, 1, frozenset(classes), frozenset(seams), ((1, 1),), True)
    return SimpleNamespace(groups=(group,), traces={digest: trace})


@functools.lru_cache(maxsize=None)
def run_case():
    """The hopper run's ``carry`` facing south, and the model's reading of its
    layout over the box alone: five hoppers and a chest, each judged."""
    (case,) = bm.bench_cases(RUN.circuit(), RUN.scenarios(), name="run",
                             frames=(("south", False),))
    return case, bm.model_reading(bm.at_layout(RUN.circuit(), "south", False))


def run_cell(local) -> tuple:
    return bm.at_layout(RUN.circuit(), "south", False).world_cell(local)


def with_faults(report, *faults):
    return redstone.RestReport(report.read, report.judged, tuple(faults), (),
                               report.unjudged, report._counts)


class CompareTests(unittest.TestCase):
    """The model's reading of a layout over the box alone set beside what a
    wake moved, over synthetic wake groups; this code's own words, said so,
    and the cells and counts the rule gives."""

    def setUp(self):
        self.case, self.model = line_case()
        self.lamp = layout_cell(LAMP)
        self.lamp_state = BlockState.parse("minecraft:redstone_lamp[lit=false]")

    def fault(self, cell, reason="it would light: power reaches it", state=None,
              props=("lit",)):
        state = self.lamp_state if state is None else state
        return redstone.RestFault(cell, state, "stale", props, state, "neighbor", 0, reason)

    def test_agreement(self):
        """At rest and moved by nothing: every judged cell compared, all
        agreeing -- the lever, the dust and the lamp."""
        self.assertEqual((self.model.faults, self.model.unjudged), ((), ()))
        found = bm.compare(self.model, judged_wake(), self.case)
        self.assertEqual(found, bm.Comparison(3, 3, (), (), ()))
        self.assertEqual(self.model.judged, 3)

    def test_a_fault_the_game_left_standing_is_model_moves(self):
        found = bm.compare(with_faults(self.model, self.fault(self.lamp)),
                           judged_wake(seams=(0x12345,)), self.case)
        self.assertEqual(found.disagreements, (bm.Disagreement(
            "model_moves", LAMP, "it would light: power reaches it",
            "stood through the wake", "classes 0 and residues 0x12345"),))
        self.assertEqual((found.compared, found.agree), (3, 2))

    def test_a_cell_at_rest_the_game_moved_is_game_moves(self):
        lit = "minecraft:redstone_lamp[lit=true]"
        found = bm.compare(self.model, judged_wake(
            [(self.lamp, "minecraft:redstone_lamp[lit=false]", lit)]), self.case)
        self.assertEqual(found.disagreements, (bm.Disagreement(
            "game_moves", LAMP, "judged at rest",
            f"minecraft:redstone_lamp[lit=false] to {lit} at tick 0",
            "classes 0 and residues none"),))
        # Moved and faulted both: they agree.
        agreed = bm.compare(with_faults(self.model, self.fault(self.lamp)), judged_wake(
            [(self.lamp, "minecraft:redstone_lamp[lit=false]", lit)]), self.case)
        self.assertEqual((agreed.compared, agreed.agree, agreed.disagreements), (3, 3, ()))

    def test_a_moved_cell_no_rule_judges_is_not_judged(self):
        floor = layout_cell((1, -1, 0))
        found = bm.compare(self.model, judged_wake(
            [(floor, "minecraft:stone", "minecraft:cobblestone")]), self.case)
        self.assertEqual(found.not_judged, (((1, -1, 0), "no rest rule reads "
                                             "minecraft:stone"),))
        self.assertEqual(found.disagreements, ())
        margin = (self.lamp[0] + 1, self.lamp[1], self.lamp[2])
        found = bm.compare(self.model, judged_wake(
            [(margin, "minecraft:air", "minecraft:water[level=1]")]), self.case)
        self.assertEqual(found.not_judged, (((3, 0, 0), "the layout holds no block "
                                                       "there"),))

    def test_a_disagreement_whose_neighbor_moved_is_not_compared(self):
        """The lamp faulted and left standing while the dust beside it moved:
        not compared. The dust, at rest by the model and moved with nothing
        beside it moving, is game_moves; a block entity the game counted
        moves its cell as a state does."""
        dust = layout_cell(DUST)
        found = bm.compare(with_faults(self.model, self.fault(self.lamp)), judged_wake(
            contents=[dust]), self.case)
        self.assertEqual(found.not_compared, ((LAMP, (
            f"the model says it changes, and the game left it while its neighbor "
            f"{DUST} moved in the wake")),))
        self.assertEqual([(d.kind, d.cell) for d in found.disagreements],
                         [("game_moves", DUST)])
        self.assertTrue(found.disagreements[0].game.startswith("a block entity {}"))

    def test_a_cell_at_rest_moved_beside_a_moved_fault_is_not_compared(self):
        """The dust faulted, and the wake moving it and the lamp beside it:
        the fault agrees, and the lamp, judged at rest, moved after its
        neighbor did, which may be all it answered -- a twin's downstream
        lamp -- so it is not compared."""
        dust = layout_cell(DUST)
        wire = "minecraft:redstone_wire[east=side,north=none,power=0,south=none,west=side]"
        fault = self.fault(dust, "its power would rise: the lever powers it",
                           BlockState.parse(wire), ("power",))
        found = bm.compare(with_faults(self.model, fault), judged_wake([
            (dust, wire, wire.replace("power=0", "power=15")),
            (self.lamp, "minecraft:redstone_lamp[lit=false]",
             "minecraft:redstone_lamp[lit=true]")]), self.case)
        self.assertEqual(found, bm.Comparison(2, 2, (), (), ((LAMP, (
            f"the model judged it at rest, and the game moved it after its neighbor "
            f"{DUST} moved in the wake")),)))

    def test_a_moved_cell_the_model_leaves_unjudged_is_not_judged_for_its_reason(self):
        """A lamp the model's reading leaves unjudged, which the wake moved,
        is not judged, for the model's own reason, and compared nowhere;
        the lever and the dust, at rest and unmoved, agree."""
        why = "what powers it reads a block that could not be read"
        unjudged = redstone.RestReport(self.model.read, self.model.judged - 1, (), (),
                                       (redstone.Unjudged(self.lamp, self.lamp_state, why),),
                                       self.model._counts)
        found = bm.compare(unjudged, judged_wake([
            (self.lamp, "minecraft:redstone_lamp[lit=false]",
             "minecraft:redstone_lamp[lit=true]")]), self.case)
        self.assertEqual(found, bm.Comparison(2, 2, (), ((LAMP, why),), ()))

    def test_a_cell_moved_twice_is_its_first_state_to_its_last(self):
        """A cell the wake moves at once and again in its settle is one move,
        from the state that stood to the one it came to, at the tick it
        first moved."""
        (trace,) = judged_wake([(self.lamp, "a", "b")], settle=[(self.lamp, "b", "c", 4)]
                               ).traces.values()
        self.assertEqual(bm.wake_moves(trace), {self.lamp: ("a", "c", 0)})

    def test_a_chest_at_rest_is_judged_and_compared(self):
        """A single dry chest is judged at rest as the hoppers are: with
        nothing moved all six agree, and a wake that pairs the chest,
        nothing beside it moving, is game_moves at its cell."""
        case, model = run_case()
        self.assertEqual((model.judged, model.faults, model.unjudged), (6, (), ()))
        self.assertEqual(bm.compare(model, judged_wake(), case), bm.Comparison(6, 6, (), (), ()))
        chest = run_cell(HopperRun.CHEST)
        was = state_text(case.layout.get_block(*chest))
        now = was.replace("type=single", "type=left")
        self.assertNotEqual(was, now)
        found = bm.compare(model, judged_wake([(chest, was, now)]), case)
        self.assertEqual(found, bm.Comparison(6, 5, (bm.Disagreement(
            "game_moves", HopperRun.CHEST, "judged at rest", f"{was} to {now} at tick 0",
            "classes 0 and residues none"),), (), ()))

    def test_a_container_change_the_driver_does_not_count_moves_nothing(self):
        """The driver counts a block entity's change in the wake only where it
        is neither a container, whose items a ticker may move, nor ticked by
        its block: a hopper's items moving in the wake, uncounted, move no
        cell, and the same entry counted moves the hopper's."""
        case, model = run_case()
        intake = run_cell(HopperRun.INTAKE)
        texts = ("{Items:[],TransferCooldown:0}",
                 '{Items:[{Slot:0b,count:1,id:"%s"}],TransferCooldown:8}' % CARGO)
        wake = judged_wake(contents=[intake], counted=False, texts=texts)
        (trace,) = wake.traces.values()
        self.assertEqual(bm.wake_moves(trace), {})
        self.assertEqual(bm.compare(model, wake, case), bm.Comparison(6, 6, (), (), ()))
        counted = bm.compare(model, judged_wake(contents=[intake], texts=texts), case)
        self.assertEqual([(d.kind, d.cell) for d in counted.disagreements],
                         [("game_moves", HopperRun.INTAKE)])

    def test_a_piston_its_arm_and_a_moving_piston_each_have_a_rest_rule(self):
        """The rest rules a cell is judged by, by its block's own class: the
        piston base by its family, its arm and a moving piston by
        ``redstone.ARM_RESTS``, and an observer and a daylight detector by
        ``redstone.SENSOR_RESTS``, and the TNT by ``redstone.CHARGE_RESTS``,
        beside the families and the containers; a block no rule reads has
        none."""
        for text, kind in (
                ("minecraft:piston[extended=true,facing=up]", "piston"),
                ("minecraft:sticky_piston[extended=false,facing=north]", "piston"),
                ("minecraft:piston_head[facing=up,short=false,type=normal]",
                 redstone.ARM_RESTS["PistonHeadBlock"]),
                ("minecraft:moving_piston[facing=up,type=sticky]",
                 redstone.ARM_RESTS["MovingPistonBlock"]),
                ("minecraft:chest[facing=north,type=single,waterlogged=false]", "chest"),
                ("minecraft:observer[facing=north,powered=false]",
                 redstone.SENSOR_RESTS["ObserverBlock"]),
                ("minecraft:daylight_detector[inverted=true,power=0]",
                 redstone.SENSOR_RESTS["DaylightDetectorBlock"]),
                ("minecraft:tnt[unstable=false]", redstone.CHARGE_RESTS["TntBlock"]),
                ("minecraft:stone", None)):
            with self.subTest(state=text):
                self.assertEqual(bm._rule_kind(BlockState.parse(text)), kind)
                self.assertEqual(bm._rule_kind(BlockState.parse(text)),
                                 redstone._kind_of(BlockState.parse(text)))
        self.assertEqual(sorted(redstone.ARM_RESTS.values()), ["moving piston", "piston arm"])
        self.assertEqual(sorted(redstone.SENSOR_RESTS.values()),
                         ["daylight detector", "observer"])

    def test_the_text_says_the_counts_each_line_and_ends_with_the_d7_sentence(self):
        """This code's own words: the counts first, each disagreement, the
        two lists, and the D7 sentence last."""
        found = bm.compare(with_faults(self.model, self.fault(self.lamp)),
                           judged_wake(), self.case)
        text = found.text()
        self.assertTrue(text.startswith("compared at 3 cells: the model and the game "
                                        "agree at 2; 1 disagreement\n"), text)
        self.assertIn("  model_moves at (2, 0, 0): the model, it would light", text)
        self.assertIn("0 not judged\n0 not compared\n", text)
        self.assertTrue(text.endswith(D7), text)
        self.assertEqual(redstone._D7, D7)
        self.assertTrue(bm.Comparison(0, 0, (), (), ()).text().endswith(D7))


# -- recording ---------------------------------------------------------------


class RecordTests(BenchCase):
    """``--record``: a bench file written only at vendoring strength and only
    of what put the machine to work and passed, merged over the file there,
    read back by a Builder beside the shipped table. The game's answers are
    the canned run's copy, or a hopper run's answered as the bytecode's
    arithmetic gives it; the refusals' words are this code's own."""

    def test_record_with_no_scenario_writes_nothing_and_says_why(self):
        code, out, harness = self.run_main(self.world("--record", self.out))
        self.assertEqual(code, 2)
        self.assertIn("--record with no --scenario records the default scenario idle, "
                      "which puts the machine to no work", out)
        self.assertFalse(os.path.exists(self.out))
        self.assertEqual(harness.calls, [])
        rest = scenario_file(self.files, "rest.json", (bm.idle(),))
        code, out, harness = self.run_main(self.world("--scenario", rest,
                                                      "--record", self.out))
        self.assertEqual(code, 2)
        self.assertIn("its scenario idle puts the machine to no work -- it holds no "
                      "stimulus followed by an observation -- so its pass says nothing "
                      "the machine does: record a scenario that puts it to work", out)
        self.assertFalse(os.path.exists(self.out))
        self.assertEqual(harness.calls, [])

    def test_a_scenario_with_no_observation_after_its_stimulus_is_refused(self):
        """A scenario recorded holds an observation after a stimulus: a put
        and then a comparison with a snapshot, which observes nothing, and a
        count and then a put, its observation before the stimulus, are each
        refused before any launch, naming it. ``carry``, a put and then a
        count, is recorded (below)."""
        settle = Scenario("settle", (Snapshot("rest"), Wake(), Put(HopperRun.INTAKE, CARGO, 1),
                                     Wait(40), Unchanged("rest")))
        early = Scenario("early", (Snapshot("rest"), Wake(), Holds(HopperRun.CHEST, CARGO, 0),
                                   Put(HopperRun.INTAKE, CARGO, 1)))
        for scenario in (settle, early):
            with self.subTest(scenario=scenario.name):
                self.assertFalse(bm.puts_to_work(scenario))
                path = scenario_file(self.files, f"{scenario.name}.json", (scenario,))
                code, out, harness = self.run_main(self.world("--scenario", path,
                                                              "--record", self.out))
                self.assertEqual(code, 2, out)
                self.assertIn(f"its scenario {scenario.name} puts the machine to no work "
                              f"-- it holds no stimulus followed by an observation", out)
                self.assertEqual(harness.calls, [])
                self.assertFalse(os.path.exists(self.out))
        self.assertTrue(bm.puts_to_work(RUN.scenarios()[0]))

    def test_quick_records_nothing(self):
        code, out, harness = self.run_main(self.world("--scenario", self.carry, "--quick",
                                                      "--record", self.out))
        self.assertEqual(code, 2)
        self.assertIn("--record writes only after two launches of five repeats and "
                      "sixteen seams, as every vendored verdict: drop --quick", out)
        self.assertFalse(os.path.exists(self.out))
        self.assertEqual(harness.calls, [])
        # Without --record, a quick run runs, judges and writes nothing.
        code, out, harness = self.run_main(self.world("--scenario", self.carry, "--quick"))
        self.assertEqual(code, 0, out)
        self.assertEqual(len(harness.calls), 1)
        self.assertIn("carry (facing south): pass in 1 of 1 copies; measures "
                      f"all_in_chest {ALL}, first_in_chest {FIRST}", out)

    def test_a_vendoring_run_writes_a_bench_file_a_builder_reads(self):
        code, out, harness = self.run_main(self.world("--scenario", self.carry,
                                                      "--record", self.out))
        self.assertEqual(code, 0, out)
        self.assertEqual(len(harness.calls), pm.LAUNCHES)
        self.assertIn("compared at", out)
        table = read_local_verdicts(self.out)
        pin = RUN.circuit().layout_digest()
        (verdict,) = table[pin]
        placed = RUN.circuit().turned(Frame((0, 0, 0))).placed_digest()
        self.assertEqual((verdict.facing, verdict.mirrored, verdict.outcome, verdict.family,
                          verdict.rule, verdict.placed, verdict.scenarios,
                          verdict.launches, verdict.repeats),
                         ("south", False, "pass", LOCAL_FAMILY, bm.DEFAULT_NAME, placed,
                          ("carry",), pm.LAUNCHES, pm.REPEATS))
        with open(self.out, encoding="utf-8") as handle:
            data = json.load(handle)
        self.assertEqual({key: data[key] for key in HEADER}, HEADER)
        source = data["source"]
        self.assertEqual((source["read"], source["name"], source["box"], source["frame"]),
                         ("world", os.path.basename(self.directory),
                          [list(c) for c in self.placed.box()],
                          {"origin": list(ORIGIN), "facing": "south", "mirrored": False}))
        self.assertEqual(source["chunks"], {"0,0": DV})
        self.assertEqual((source["level_dat"], source["site"]), (DV, None))
        self.assertNotIn(self.files, json.dumps(data))
        self.assertNotIn(os.path.dirname(self.directory), json.dumps(data))
        self.assertIn(f"--scenario carry.json --version {proven.GAME_VERSION} "
                      f"--record v.json", source["command"])
        (record,) = data["cases"]
        self.assertEqual((record["measures"], record["held"], record["runs"]["copies"]),
                         ({"all_in_chest": ALL, "first_in_chest": FIRST}, 10, 10))
        # Beside a shipped table that pins nothing, the Builder holds the
        # file's verdict as it is.
        with mock.patch.object(proven, "VERDICTS", {}):
            b = Builder(self.save, verdicts=self.out)
        self.assertEqual(verdict_for(pin, "south", False, verdicts=b.verdicts), verdict)

    def test_a_second_run_merges_by_pin_and_frame(self):
        """A second run of all eight frames replaces the south case and adds
        seven; a third, of another scenario, keeps all eight beside it."""
        self.assertEqual(self.run_main(self.world("--scenario", self.carry,
                                                  "--record", self.out))[0], 0)
        with open(self.out, encoding="utf-8") as handle:
            first = json.load(handle)
        code, out, _ = self.run_main(self.world("--scenario", self.carry, "--frames", "all",
                                                "--record", self.out))
        self.assertEqual(code, 0, out)
        table = read_local_verdicts(self.out)
        pin = RUN.circuit().layout_digest()
        self.assertEqual([(v.facing, v.mirrored) for v in table[pin]], list(FRAMES))
        with open(self.out, encoding="utf-8") as handle:
            second = json.load(handle)
        self.assertEqual(len(second["cases"]), 8)
        self.assertEqual(second["cases"][0]["scenario"], first["cases"][0]["scenario"])
        again = Scenario("again", RUN.scenarios()[0].steps)
        path = scenario_file(self.files, "again.json", (again,))
        code, out, _ = self.run_main(self.world("--scenario", path, "--record", self.out))
        self.assertEqual(code, 0, out)
        table = read_local_verdicts(self.out)
        south = verdict_for(pin, "south", False, verdicts=table)
        self.assertEqual(south.scenarios, ("again", "carry"))
        self.assertEqual(len(table[pin]), 8)
        # One layout at one frame is one rule's: another --name is refused
        # before anything is launched.
        code, out, harness = self.run_main(self.world("--scenario", self.carry,
                                                      "--name", "other",
                                                      "--record", self.out))
        self.assertEqual(code, 2)
        self.assertIn(f"under the rule {bm.DEFAULT_NAME}, and this run names it other: "
                      f"pass --name {bm.DEFAULT_NAME}", out)
        self.assertEqual(harness.calls, [])

    def test_a_file_of_another_bench_at_the_path_is_refused(self):
        self.assertEqual(self.run_main(self.world("--scenario", self.carry,
                                                  "--record", self.out))[0], 0)
        with open(self.out, encoding="utf-8") as handle:
            data = json.load(handle)
        other = os.path.join(self.files, "other.json")
        with open(other, "w", encoding="utf-8") as handle:
            json.dump({**data, "bench": "0" * 64}, handle)
        # Another protocol is another bench too, refused before any launch.
        older = os.path.join(self.files, "older.json")
        with open(older, "w", encoding="utf-8") as handle:
            json.dump({**data, "protocol": 1}, handle)
        garbage = os.path.join(self.files, "garbage.json")
        with open(garbage, "w", encoding="utf-8") as handle:
            handle.write("[1, 2]")
        for path in (other, older, garbage):
            with self.subTest(path=os.path.basename(path)):
                with open(path, "rb") as handle:
                    before = handle.read()
                code, out, harness = self.run_main(self.world(
                    "--scenario", self.carry, "--record", path))
                self.assertEqual(code, 2)
                self.assertIn(f"{os.path.basename(path)} holds verdicts of another bench "
                              f"(or is no verdict file): name another path", out)
                self.assertEqual(harness.calls, [])
                with open(path, "rb") as handle:
                    self.assertEqual(handle.read(), before)

    def test_a_run_no_builder_could_read_beside_the_shipped_table_is_refused(self):
        """A bench file is read beside the shipped table, so a run of
        another driver than the one the table was vendored with is refused
        before it is launched; and a composed file that does not read back
        is never written."""
        harness = Harness()
        with mock.patch.object(pm, "read_version", return_value=dict(VERSION)), \
                mock.patch.object(pm, "bench_digest", return_value="0" * 64), \
                mock.patch.object(gh, "run", harness), quiet() as out:
            code = bm.main(self.world("--scenario", self.carry, "--record", self.out))
        self.assertEqual(code, 2)
        self.assertIn(f"Bench.java {proven.BENCH[:12]}..., and this run would be of "
                      f"{proven.GAME_VERSION} ({DV}) and Bench.java 000000000000...",
                      out.getvalue())
        self.assertEqual(harness.calls, [])
        self.assertFalse(os.path.exists(self.out))

        def refuse(path):
            raise NBTError("refused as the reader refuses it")

        with mock.patch.object(bm, "read_local_verdicts", refuse):
            code, out, harness = self.run_main(self.world("--scenario", self.carry,
                                                          "--record", self.out))
        self.assertEqual(code, 2, out)
        self.assertIn("the bench file would not read back: refused as the reader "
                      "refuses it; nothing written", out)
        self.assertEqual(len(harness.calls), pm.LAUNCHES)
        self.assertFalse(os.path.exists(self.out))

    def test_a_scenario_that_did_not_hold_is_never_recorded(self):
        """Its 64th item never reaching the chest, ``carry`` fails in every
        copy: reported, exit 1, and no case of it written -- here no file at
        all; beside a scenario that passed, the file holds that one alone."""
        failing = Harness(functools.partial(answered, all_in=None))
        code, out, _ = self.run_main(self.world("--scenario", self.carry,
                                                "--record", self.out), failing)
        self.assertEqual(code, 1)
        self.assertIn("carry (facing south): fail in 0 of 10 copies", out)
        self.assertIn("not recorded: ", out)
        self.assertFalse(os.path.exists(self.out))
        rest = Scenario("rest", (Snapshot("rest"), Wake(), Put(HopperRun.INTAKE, CARGO, 1),
                                 Holds(HopperRun.CHEST, CARGO, 1, within=60, name="in")))
        both = scenario_file(self.files, "both.json", (RUN.scenarios()[0], rest))
        code, out, _ = self.run_main(self.world("--scenario", both, "--record", self.out),
                                     failing)
        self.assertEqual(code, 1, out)
        with open(self.out, encoding="utf-8") as handle:
            data = json.load(handle)
        self.assertEqual([case["scenario_name"] for case in data["cases"]], ["rest"])

    def test_an_earlier_pass_the_game_fails_in_this_run_stands_and_is_said(self):
        """A file holding ``carry``'s pass, and ``carry`` failing in every
        copy of a second run: nothing written, exit 1, and the run says the
        file's earlier pass of that case stands; a failing scenario the file
        holds no pass of is said of nothing. The words are this code's
        own."""
        self.assertEqual(self.run_main(self.world("--scenario", self.carry,
                                                  "--record", self.out))[0], 0)
        with open(self.out, "rb") as handle:
            before = handle.read()
        failing = Harness(functools.partial(answered, all_in=None))
        code, out, _ = self.run_main(self.world("--scenario", self.carry,
                                                "--record", self.out), failing)
        self.assertEqual(code, 1, out)
        self.assertIn(f"  still recorded: v.json still holds an earlier pass of "
                      f"{bm.DEFAULT_NAME} (south) carry, and the game failed it in this "
                      f"run: that pass stands, granting run at the sites it covers, until "
                      f"a pass of this case replaces it", out)
        with open(self.out, "rb") as handle:
            self.assertEqual(handle.read(), before)
        again = Scenario("again", RUN.scenarios()[0].steps)
        path = scenario_file(self.files, "again.json", (again,))
        code, out, _ = self.run_main(self.world("--scenario", path, "--record", self.out),
                                     failing)
        self.assertEqual(code, 1, out)
        self.assertIn(f"not recorded: {bm.DEFAULT_NAME} (south): again: the game's verdict "
                      f"is fail", out)
        self.assertNotIn("still recorded", out)
        # A pass placed otherwise than this run placed the layout stands for
        # no layout a Builder would be granted run for, and is said of
        # nothing either.
        data = json.loads(before)
        data["cases"][0]["placed"] = "f" * 64
        with open(self.out, "w", encoding="utf-8") as handle:
            json.dump(data, handle)
        code, out, _ = self.run_main(self.world("--scenario", self.carry,
                                                "--record", self.out), failing)
        self.assertEqual(code, 1, out)
        self.assertIn("not recorded: ", out)
        self.assertNotIn("still recorded", out)

    def test_a_run_the_same_as_the_file_writes_nothing(self):
        """Recorded again with nothing changed, the composed file is the file
        there, byte for byte, and it is left alone."""
        self.assertEqual(self.run_main(self.world("--scenario", self.carry,
                                                  "--record", self.out))[0], 0)
        os.utime(self.out, (0, 0))
        code, out, _ = self.run_main(self.world("--scenario", self.carry,
                                                "--record", self.out))
        self.assertEqual(code, 0, out)
        self.assertIn("v.json already holds every case as composed: nothing written", out)
        self.assertEqual(os.stat(self.out).st_mtime, 0)

    def test_a_test_server_of_other_flags_than_the_tables_is_never_recorded(self):
        """Every copy run on a test server with ``trade_rebalance`` off, as
        the results record: the run judges, and nothing is written, since no
        Builder reads a file of other flags beside the shipped table."""
        code, out, _ = self.run_main(self.world("--scenario", self.carry,
                                                "--record", self.out),
                                     Altered(_other_flags_always))
        self.assertEqual(code, 2, out)
        self.assertIn("refused: the test server held vanilla on and minecart_improvements, "
                      "redstone_experiments off, and the shipped table's verdicts are of one "
                      "holding trade_rebalance, vanilla on", out)
        self.assertFalse(os.path.exists(self.out))

    def test_a_split_pass_or_a_failure_is_no_bench_case(self):
        """``compose_local`` refuses what ``recordable`` names, and a
        judgment of another family."""
        (case,) = bm.bench_cases(RUN.circuit(), RUN.scenarios(), name="run",
                                 frames=(("south", False),))
        good = lamp_judgment(case, (12, 5, 20))
        self.assertIsNone(bm.recordable(good))
        split = good._replace(trace=None, deterministic=False)
        self.assertIn("a bench file records a pass whose copies give one trace",
                      bm.recordable(split))
        failed = good._replace(verdict="fail", held=3, failures=(
            {"expect": "all_in_chest at (2, 0, 3) asked holds 64 minecraft:iron_ingot"},))
        self.assertIn("fail, held in 3 of 10 copies", bm.recordable(failed))
        for judgment in (split, failed):
            with self.assertRaises(NBTError):
                bm.compose_local([judgment], HEADER, {"command": "x"})

    def test_a_pass_whose_copies_split_is_reported_beside_what_is_written(self):
        """Beside a pass written, a pass whose copies split by chance into
        several traces vendors none to show its machine put to work: it is
        reported and not written, and the recording says 1. (Two cases of
        one run are told apart by their steps, so ``again`` waits on.)"""
        (carry,) = bm.bench_cases(RUN.circuit(), RUN.scenarios(), name="run",
                                  frames=(("south", False),))
        again = Scenario("again", RUN.scenarios()[0].steps + (Wait(20),))
        (later,) = bm.bench_cases(RUN.circuit(), (again,), name="run",
                                  frames=(("south", False),))
        split = lamp_judgment(later, (12, 5, 20))._replace(trace=None, deterministic=False)
        args = SimpleNamespace(record=self.out, schematic="run.schem", world=None, box=None,
                               frame=None, mirrored=False, scenario=[], frames="identity",
                               site=None, name="run", dimension=None,
                               version=proven.GAME_VERSION)
        with quiet() as out:
            code = bm._record(args, [carry, later],
                              {carry.id: lamp_judgment(carry, (12, 5, 20)), later.id: split},
                              dict(HEADER), None, frame=None, chunks={}, level_dat=None,
                              site=None)
        self.assertEqual(code, 1, out.getvalue())
        self.assertIn("not recorded: run (south): again: every copy held, and their traces "
                      "split into", out.getvalue())
        self.assertIn("wrote 1 case to v.json", out.getvalue())
        self.assertEqual([c["scenario_name"] for c in read_back_cases(self.out)], ["carry"])

    def test_compose_local_merges_over_a_bench_file_of_this_bench_alone(self):
        """Merged over a bench file of this game and driver, a case of
        another scenario is added beside the file's; over a file of another
        family or another driver, nothing is composed; and a case the file
        holds at a frame this run placed otherwise is dropped, since it no
        longer stands for the layout. The words are this code's own."""
        source = {"command": "python tools/bench_machine.py --schematic run.schem"}
        (carry,) = bm.bench_cases(RUN.circuit(), RUN.scenarios(), name="run",
                                  frames=(("south", False),))
        again = Scenario("again", RUN.scenarios()[0].steps)
        (later,) = bm.bench_cases(RUN.circuit(), (again,), name="run",
                                  frames=(("south", False),))
        existing = json.loads(bm.compose_local([lamp_judgment(carry, (12, 5, 20))], HEADER,
                                               source))
        merged = json.loads(bm.compose_local([lamp_judgment(later, (12, 5, 20))], HEADER,
                                             source, existing))
        self.assertEqual([c["scenario_name"] for c in merged["cases"]], ["again", "carry"])
        for other, words in (({**existing, "family": "parts"}, "holds no bench file's verdicts"),
                             ({**existing, "bench": "0" * 64},
                              "holds the verdicts of another bench")):
            with self.subTest(words=words), self.assertRaises(NBTError) as caught:
                bm.compose_local([lamp_judgment(later, (12, 5, 20))], HEADER, source, other)
            self.assertIn(words, str(caught.exception))
        stale = json.loads(json.dumps(existing))
        stale["cases"][0]["placed"] = "f" * 64
        merged = json.loads(bm.compose_local([lamp_judgment(later, (12, 5, 20))], HEADER,
                                             source, stale))
        self.assertEqual([c["scenario_name"] for c in merged["cases"]], ["again"])

    def test_a_seamed_sites_residue_is_run_there_and_static_at_another(self):
        """A lamp line, positional, benched from a schematic for the seamed
        site ``--site`` names: every execution stands a copy at that site's
        residue, the game's own canned copy answering every copy, and the
        bench file read back gives ``proof_of`` ``run`` at that residue and
        ``static`` at another seamed one it never stood at."""
        line = pm._lamp_line("west", DV)
        schem = os.path.join(self.files, "line.schem")
        line.save(schem)
        toggle = pm.toggle().mapped(lambda c: (c[0], c[1] - 1, c[2]))
        path = scenario_file(self.files, "toggle.json", (toggle,))
        circuit = bm.read_schematic(schem)
        size = tuple(line.size)
        site, other = seamed_sites(size)
        code, out, harness = self.run_main(
            ["--schematic", schem, "--scenario", path, "--site", *(str(v) for v in site),
             "--record", self.out], Harness(canned))
        self.assertEqual(code, 0, out)
        reference = tuple(circuit.turned(Frame(site)).box(volume=False)[0])
        residue = hash_class(reference, size).residue
        self.assertIn(f"(this site's 0x{residue:05x} among them)", out)
        table = read_local_verdicts(self.out)
        pin = circuit.layout_digest()
        (verdict,) = table[pin]
        self.assertIn(residue, verdict.seams)
        self.assertEqual(len(verdict.classes), 256)
        placed = circuit.turned(Frame(site)).placed_digest()

        def proof(at):
            here = circuit.turned(Frame(at))
            return proof_of(pin, facing="south", mirrored=False, placed=placed,
                            reference=here.box(volume=False)[0], size=size,
                            world_version=DV, chunk_versions={(0, 0): DV}, verdicts=table)

        self.assertEqual(proof(site).level, "run")
        far = proof(other)
        self.assertEqual(far.level, "static")
        self.assertNotIn(hash_class(circuit.turned(Frame(other)).box(volume=False)[0],
                                    size).residue, verdict.seams)
        with open(self.out, encoding="utf-8") as handle:
            source = json.load(handle)["source"]
        self.assertEqual((source["read"], source["name"], source["box"], source["site"],
                          source["frame"], source["chunks"], source["level_dat"]),
                         ("schematic", "line.schem", None, list(site),
                          {"origin": [0, 0, 0], "facing": "south", "mirrored": False},
                          {}, None))

    def test_compose_local_for_lamp_switchs_pin_merges_at_its_pin_and_frame(self):
        """A bench file of LampSwitch's own pin at (south, False), passing at
        a seamed residue its shipped verdict never stood at, read by
        ``Builder(verdicts=)``: one verdict at that frame, the shipped one's
        rule and family, its residues the shipped ones and that one."""
        switch = LampSwitch(casing="minecraft:stone")
        pin = switch.circuit().layout_digest()
        shipped = verdict_for(pin, "south", False)
        self.assertIsNotNone(shipped, "the shipped table pins LampSwitch facing south")
        (case,) = bm.bench_cases(switch.circuit(), switch.scenarios(), name="LampSwitch",
                                 frames=(("south", False),))
        residue = next(r for r in range(1 << 16, 1 << 20)
                       if r not in shipped.seams and not _interior_word(r, case.size))
        judgment = lamp_judgment(case, seamed_reference(case.size, residue))
        source = {"read": "schematic", "name": "switch.schem", "box": None, "frame": None,
                  "chunks": {}, "level_dat": None, "site": None,
                  "command": "python tools/bench_machine.py --schematic switch.schem"}
        text = bm.compose_local([judgment], HEADER, source)
        path = os.path.join(self.files, "switch.json")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        b = Builder(self.save, verdicts=path)
        merged = verdict_for(pin, "south", False, verdicts=b.verdicts)
        self.assertEqual((merged.rule, merged.family), (shipped.rule, shipped.family))
        self.assertEqual(merged.seams, shipped.seams | {residue})
        self.assertEqual(merged.classes, shipped.classes)
        self.assertEqual(len(b.verdicts[pin]), len(proven.VERDICTS[pin]))


def _interior_word(residue, size) -> bool:
    word = residue & 0xFFFF
    width, height, depth = size
    return 993 <= word and word + width + 31 * height + 961 * depth <= 0xFFFF


def seamed_reference(size, residue) -> tuple:
    """A reference cell whose hash is ``residue`` mod 2**20, at y 64."""
    y, z = 64, 0
    x = (residue - position_hash(0, y, z)) & 0xFFFFF
    reference = (x, y, z)
    assert hash_class(reference, size).residue == residue
    return reference


def seamed_sites(size) -> tuple:
    """Two frame origins at which a lamp line read from its schematic stands
    seamed, at two residues: its stone row is local ``up=-1``, so the low
    corner of its cells is the frame's origin itself."""
    found = []
    x = 0
    while len(found) < 2:
        site = hash_class((x, 63, 0), size)
        if not site.interior and all(site.residue != hash_class(other, size).residue
                                     for other in found):
            found.append((x, 63, 0))
        x += 7919
    return tuple(found)


def lamp_judgment(case, reference):
    """A pass of ``case``, as the probe judges one: ten copies over two
    launches of five, each at ``reference`` -- interior or seamed -- one
    trace in which a use is followed by a reading."""
    trace = {"events": [[0, "wake", {"immediate": [], "pending": 0, "settle": []}],
                        [20, "use", {"at": [0, 1, 1], "done": True, "found": "x"}],
                        [20, "wait_until", {"label": "lit", "satisfied": 22}]],
             "snapshots": {}, "samples": {}}
    digest = pm.trace_digest(trace)
    outcome = pm.Outcome(digest, True, (), {"lit_after": 2}, 0, frozenset(), frozenset())
    observed = [pm.Observed(launch, repeat, "s00", tuple(reference), outcome)
                for launch in (1, 2) for repeat in range(1, 6)]
    return pm.verdict_of(case, observed, {digest: trace})


# -- running -----------------------------------------------------------------


class RunTests(BenchCase):
    """``main`` over a fake harness, apart from what it records: a fault of
    the harness refuses the run, a scenario that did not hold exits 1, and a
    positional layout runs at the residue of the site it will stand at. The
    words held are this code's own, or the probe's it prints."""

    def test_a_scenario_that_did_not_hold_exits_1(self):
        """Its 64th item never reaching the chest, ``carry`` fails, and a run
        that records nothing exits 1 for it alone."""
        failing = Harness(functools.partial(answered, all_in=None))
        code, out, _ = self.run_main(self.world("--scenario", self.carry, "--quick"), failing)
        self.assertEqual(code, 1, out)
        self.assertIn("carry (facing south): fail in 0 of 1 copies", out)
        self.assertNotIn("a model fault", out)

    def test_a_fault_of_the_harness_refuses_the_run_and_writes_nothing(self):
        """A fault the harness reports, a copy the plan stood that never came
        back, and results run under other feature flags than the rest each
        refuse the run with exit 2, and the bench file ``--record`` names is
        never written."""
        for name, harness, words in (
                ("harness", Altered(_with_faults), "fault: the test server exited 1"),
                ("count", Altered(_one_copy_lost), "9 copies came back judged"),
                ("flags", Altered(_other_flags_once),
                 "fault: the tests of this run ran with different feature flags")):
            with self.subTest(fault=name):
                code, out, _ = self.run_main(self.world("--scenario", self.carry,
                                                        "--record", self.out), harness)
                self.assertEqual(code, 2, out)
                self.assertIn(words, out)
                self.assertIn("nothing is judged and nothing written", out)
                self.assertEqual(len(harness.calls), pm.LAUNCHES)
                self.assertFalse(os.path.exists(self.out))

    def test_a_piston_in_the_box_is_run_and_held_to_gate_8(self):
        """A piston standing in the box is no longer refused before the
        launches (``runnable_faults`` runs one in any family): the model
        reads it as a piston, the launch is made, and each case judged is
        handed to gate 8 once, with the run's account. ``carry`` reads no
        pose, so gate 8 compares nothing and the run prints no closing line
        of it, saying instead that the motion model was held to nothing;
        the case holds, and the run exits 0. Run ``--quick``: what a clean
        gate 8 records is held by the test after this one."""
        low, high = self.placed.box()
        piston = BlockState.parse("minecraft:piston[extended=false,facing=up]")
        self.assertTrue(self.save.set_block(high[0], high[1], low[2], piston))
        self.save.save()
        with mock.patch.object(pm, "motion_faults", wraps=pm.motion_faults) as gate:
            code, out, harness = self.run_main(self.world("--scenario", self.carry,
                                                          "--quick"))
        self.assertEqual(code, 0, out)
        self.assertNotIn("piston's footprint", out)
        self.assertIn("1 piston", out)
        self.assertEqual(len(harness.calls), 1)
        (call,) = gate.call_args_list
        judgment, account = call.args
        self.assertEqual(judgment.case.local.name, "carry")
        self.assertEqual(account, {})
        self.assertEqual([line for line in out.splitlines() if "gate 8" in line],
                         ["  gate 8: the layout holds a piston and carry reads no pose, "
                          "so the motion model was held to nothing in it"])

    def test_the_real_gate_8_follows_a_piston_through_its_poses(self):
        """A lever, a piston and a block it pushes, read from a schematic,
        under a scenario that snapshots a pose after each throw of the
        lever, answered with the game's poses: the real gate 8 replays the
        motion model between them and closes with what it compared, exit 0.
        With the block left where the push put it after the retraction, the
        gate names the pose and the cell, and the run exits 1."""
        parts = [Part.block((x, -1, 0), "minecraft:stone") for x in range(4)]
        parts += [Part.lever((0, 0, 0), on="down"), Part.piston((1, 0, 0), pushing="east"),
                  Part.block((2, 0, 0), "minecraft:polished_granite")]
        schem = os.path.join(self.files, "shove.schem")
        Circuit(parts, name="shove").to_schematic(DV).save(schem)
        toggle = Scenario("toggle", (Wake(), Use((0, 0, 0)),
                                     Still(timeout=20, name="extended"), Snapshot("out"),
                                     Use((0, 0, 0)),
                                     Still(timeout=20, name="retracted"), Snapshot("back")))
        path = scenario_file(self.files, "toggle.json", (toggle,))

        def answer(test, plan, *, wrong):
            texts = _box_texts(test.structure)
            lever = next(i for i, t in enumerate(texts) if t.startswith("minecraft:lever"))
            base = next(i for i, t in enumerate(texts) if t.startswith("minecraft:piston"))
            block = next(i for i, t in enumerate(texts) if "granite" in t)
            facing = texts[base].split("facing=")[1].rstrip("]")
            ahead = block + (block - base)
            out = list(texts)
            out[lever] = texts[lever].replace("powered=false", "powered=true")
            out[base] = texts[base].replace("extended=false", "extended=true")
            out[block] = f"minecraft:piston_head[facing={facing},short=false,type=normal]"
            out[ahead] = texts[block]
            back = list(out)
            back[lever], back[base], back[block] = texts[lever], texts[base], "minecraft:air"
            if wrong:
                back[block], back[ahead] = texts[block], "minecraft:air"
            poses = iter((out, back))
            events, snapshots = [], {"_placed": _shot(texts, {}, 0)}
            tick = last = 0
            for step in test.steps:
                op = step["op"]
                if op == "wake":
                    events.append({"tick": 0, "op": "wake", "immediate": [], "settle": [],
                                   "pending": 0})
                    tick = 20
                elif op == "use":
                    found = texts if len(snapshots) == 1 else out
                    events.append({"tick": tick, "op": "use", "at": step["at"],
                                   "done": True, "found": found[lever]})
                    last = tick
                elif op == "still":
                    events.append({"tick": tick, "op": "still", "label": step["label"],
                                   "since": last, "satisfied": last + 3, "moving": 0,
                                   "pending": 0})
                    tick = last + 4
                elif op == "snapshot":
                    snapshots[step["name"]] = _shot(next(poses), {}, tick)
                else:
                    raise AssertionError(f"no answer written for the op {op}")
            reference = tuple(plan["reference"])
            return {"label": plan["label"], "at": list(plan["at"]),
                    "reference": list(reference), "hash": position_hash(*reference),
                    "set_order": list(wire_set_order(*reference)), "occupied_before": 0,
                    "events": events, "snapshots": snapshots, "samples": {}}

        argv = ["--schematic", schem, "--scenario", path, "--site", "100", "64", "100",
                "--quick"]
        code, out, _ = self.run_main(argv, Harness(functools.partial(answer, wrong=False)))
        self.assertEqual(code, 0, out)
        self.assertNotIn("  gate 8:", out)
        self.assertEqual(out.splitlines()[-1],
                         "gate 8: 2 travels of 1 cases replayed, 0 still poses with none")
        code, out, _ = self.run_main(argv, Harness(functools.partial(answer, wrong=True)))
        self.assertEqual(code, 1, out)
        (fault,) = [line for line in out.splitlines() if line.startswith("  gate 8:")]
        self.assertIn("pose back: at (2, 0, 0) the game left minecraft:polished_granite "
                      "and the motion model minecraft:air", fault)

    def test_a_fault_gate_8_finds_exits_1_and_refuses_record(self):
        """Gate 8 stood in for, as for a case whose scenario reads poses: a
        fault it finds is printed, the run exits 1, and ``--record`` writes
        nothing, saying why; with none the case is recorded. Either way the
        run ends with the probe's closing line over the account gate 8 kept,
        the case judged handed to it once."""
        def gate(found):
            def motion_faults(judgment, account=None):
                handed.append(judgment.case.local.name)
                account["cases"] = account.get("cases", 0) + 1
                account["travels"] = account.get("travels", 0) + 2
                account["none"] = account.get("none", 0) + 1
                return list(found), ()
            return motion_faults

        fault = "carry: the game let the piston at (1, 0, 0) go and the motion model gives none"
        for found, code_wanted in (((fault,), 1), ((), 0)):
            with self.subTest(found=found):
                handed: list = []
                if os.path.exists(self.out):
                    os.remove(self.out)
                with mock.patch.object(pm, "motion_faults", gate(found)):
                    code, out, harness = self.run_main(self.world(
                        "--scenario", self.carry, "--record", self.out))
                self.assertEqual(code, code_wanted, out)
                self.assertEqual(len(harness.calls), pm.LAUNCHES)
                self.assertEqual(handed, ["carry"])
                self.assertEqual(out.splitlines()[-1], pm.account_line(
                    {"cases": 1, "travels": 2, "none": 1}))
                self.assertEqual(out.splitlines()[-1],
                                 "gate 8: 2 travels of 1 cases replayed, 1 still poses "
                                 "with none")
                if found:
                    self.assertIn(f"  gate 8: {fault}\n", out)
                    self.assertIn("not recorded: gate 8 found 1 fault in this run, and a "
                                  "verdict is recorded only where the motion model "
                                  "follows every pose the game left; v.json left as it "
                                  "stands", out)
                    self.assertFalse(os.path.exists(self.out))
                else:
                    self.assertNotIn("not recorded", out)
                    self.assertEqual(len(read_back_cases(self.out)), 1)

    def test_a_fault_gate_9_finds_exits_1_and_refuses_record(self):
        """Gate 9 stood in for, as for a case whose scenario plans entities:
        a fault it finds -- a copy that recorded no sweep, a keyed entity
        left alive -- is printed, the run exits 1, and ``--record`` writes
        nothing, saying why; with none the case is recorded. Either way each
        case judged is handed to it once, with its own judge and the run's
        account, and a run that judged a planned case ends with the probe's
        gate 9 line."""
        def gate(found):
            def gate9_faults(judging, account):
                handed.append(judging.case.local.name)
                for key in ("planned", "contained", "tripped"):
                    account.setdefault(key, 0)
                account["planned"] += 1
                account["contained"] += not found
                return list(found)
            return gate9_faults

        fault = "gate 9: carry, copy s00 of 1.1 is planned entities, and recorded no sweep"
        for found, code_wanted in (((fault,), 1), ((), 0)):
            with self.subTest(found=found):
                handed: list = []
                if os.path.exists(self.out):
                    os.remove(self.out)
                with mock.patch.object(pm, "gate9_faults", gate(found)):
                    code, out, harness = self.run_main(self.world(
                        "--scenario", self.carry, "--record", self.out))
                self.assertEqual(code, code_wanted, out)
                self.assertEqual(len(harness.calls), pm.LAUNCHES)
                self.assertEqual(handed, ["carry"])
                self.assertEqual(out.splitlines()[-1], pm.gate9_line(
                    {"planned": 1, "contained": int(not found), "tripped": 0}))
                if found:
                    self.assertIn(f"  {fault}\n", out)
                    self.assertIn("not recorded: gate 9 found 1 fault in this run, and a "
                                  "verdict is recorded only where every copy was held "
                                  "contained; v.json left as it stands", out)
                    self.assertFalse(os.path.exists(self.out))
                else:
                    self.assertNotIn("not recorded", out)
                    self.assertEqual(len(read_back_cases(self.out)), 1)

    def test_the_real_gate_9_holds_rule_2_over_a_case_that_plans_nothing(self):
        """The probe's own gate 9, unmocked: ``carry`` plans no entity, so a
        copy that comes back carrying an end sweep is rule 2's fault, the
        run exits 1 and records nothing; answered as before, gate 9 finds
        nothing and the run prints no gate 9 line, since it judged no
        planned case."""
        def swept(test, plan):
            return {**answered(test, plan), "swept": {"keyed": {}, "fresh": {},
                                                       "alive": 0}}
        code, out, _ = self.run_main(self.world("--scenario", self.carry,
                                                "--record", self.out), Harness(swept))
        self.assertEqual(code, 1, out)
        self.assertTrue(any(line.startswith("  gate 9: ") and line.endswith(": rule 2")
                            for line in out.splitlines()), out)
        self.assertIn("not recorded: gate 9 found", out)
        self.assertFalse(os.path.exists(self.out))
        code, out, _ = self.run_main(self.world("--scenario", self.carry,
                                                "--record", self.out))
        self.assertEqual(code, 0, out)
        self.assertNotIn("gate 9", out)
        self.assertEqual(len(read_back_cases(self.out)), 1)

    def test_a_world_box_runs_at_the_residue_of_the_site_it_stands_at(self):
        """A lamp line, positional, stamped where its footprint crosses a hash
        seam and read from the world in its frame with no ``--site``: the
        site is where it stands, and the run stands a copy at that site's
        residue, the game's own canned copy answering each."""
        line = pm._lamp_line("west", DV)
        schem = os.path.join(self.files, "line.schem")
        line.save(schem)
        circuit = bm.read_schematic(schem)
        origin = (4, FLOOR + 1, -2)
        placed = laid(self.save, circuit, origin)
        self.save.save()
        site = hash_class(placed.box(volume=False)[0], tuple(line.size))
        self.assertFalse(site.interior)
        toggle = pm.toggle().mapped(lambda c: (c[0], c[1] - 1, c[2]))
        path = scenario_file(self.files, "toggle.json", (toggle,))
        code, out, _ = self.run_main([self.directory, *box_args(placed), *frame_args(origin),
                                      "--scenario", path, "--quick"], Harness(canned))
        self.assertEqual(code, 0, out)
        self.assertIn(f"the site: the frame origin {origin}, ", out)
        self.assertIn(f"33 copies, at 16 hash classes and 17 residues (this site's "
                      f"0x{site.residue:05x} among them)", out)

    def test_a_layout_with_no_dust_or_piston_needs_no_copy_at_its_site(self):
        """The hopper run holds no dust and no piston, so where it stands
        orders none of its updates: at a seamed ``--site`` it stands no copy
        of its own, and every site is alike to it."""
        at = (0, FLOOR + 1, -2)
        site = hash_class(RUN.circuit().turned(Frame(at)).corner(),
                          tuple(t - b + 1 for b, t in zip(*self.placed.box(volume=False))))
        self.assertFalse(site.interior)
        code, out, _ = self.run_main(self.world("--scenario", self.carry, "--site",
                                                *(str(v) for v in at), "--quick"))
        self.assertEqual(code, 0, out)
        self.assertIn(f"the site: the frame origin {at}, {site}\n", out)
        self.assertIn("the game: 1 launch of 1 repeat, 1 copy, at every site alike, since "
                      "it holds no dust and no piston", out)

    def test_the_site_is_taken_of_the_cells_never_of_a_hung_entity(self):
        """A frame hung west of a lamp line's cells widens the box they stand
        in, never the site: its hash class is taken of the cells' own low
        corner and size, as ``Builder.machine`` takes the one it hands
        ``proof_of``."""
        hung = Circuit(list(LINE.parts) + [Part.frame((-1, -1, 0), on="east",
                                                      item=Stack(CARGO))], name="hung line")
        schem = os.path.join(self.files, "hung.schem")
        hung.to_schematic(DV).save(schem)
        at = (100, FLOOR + 1, 100)
        placed = hung.turned(Frame(at))
        low, high = placed.box(volume=False)
        self.assertNotEqual(placed.box()[0], low)
        site = hash_class(low, tuple(top - bottom + 1 for bottom, top in zip(low, high)))
        code, out, _ = self.run_main(["--schematic", schem, "--site", *(str(v) for v in at),
                                      "--dry-run"])
        self.assertEqual(code, 0, out)
        self.assertIn(f"the site: the frame origin {at}, {site}\n", out)

    def test_an_interior_site_needs_no_copy_of_its_own(self):
        """At an interior ``--site`` a positional layout stands no extra copy:
        its class is among the sixteen a quick run stands at, or is not, and
        the run says which."""
        line = pm._lamp_line("west", DV)
        schem = os.path.join(self.files, "line.schem")
        line.save(schem)
        circuit = bm.read_schematic(schem)
        toggle = pm.toggle().mapped(lambda c: (c[0], c[1] - 1, c[2]))
        path = scenario_file(self.files, "toggle.json", (toggle,))
        at = (100, 64, 100)
        site = hash_class(circuit.turned(Frame(at)).box(volume=False)[0], tuple(line.size))
        self.assertTrue(site.interior)
        code, out, _ = self.run_main(["--schematic", schem, "--scenario", path, "--site",
                                      *(str(v) for v in at), "--quick"], Harness(canned))
        self.assertEqual(code, 0, out)
        among = "among them" if site.index in pm.DIAGONAL else "not among them"
        self.assertIn(f"32 copies, at 16 hash classes and 16 residues (this site's class "
                      f"{site.index} {among})", out)


# -- reproducing -------------------------------------------------------------


class ReproTests(BenchCase):
    """A disagreement leaves the layout, the scenarios and what each side
    said, where it can be run again; the report's keys are this code's
    own."""

    def test_a_disagreement_writes_the_reproduction(self):
        """The game moving the intake hopper, which the model judged at rest,
        at the wake of every copy: exit 1, the directory named, and in it
        the layout, the scenario and the report."""
        repro = os.path.join(self.files, "repro")
        (case,) = bm.bench_cases(RUN.circuit(), RUN.scenarios(), name="run",
                                 frames=(("south", False),))
        intake = bm.at_layout(RUN.circuit(), "south", False).world_cell(HopperRun.INTAKE)
        hopper = state_text(case.layout.get_block(*intake))
        moved = [{"at": list(intake), "was": hopper,
                  "now": hopper.replace("enabled=true", "enabled=false")}]
        code, out, _ = self.run_main(self.world("--scenario", self.carry, "--quick",
                                                "--repro", repro),
                                     Harness(functools.partial(answered, wake=moved)))
        self.assertEqual(code, 1, out)
        self.assertIn(f"a model fault: its reproduction is in {repro}", out)
        self.assertEqual(sorted(os.listdir(repro)),
                         ["layout.schem", "report.json", "scenario-carry.json"])
        with open(os.path.join(repro, "report.json"), encoding="utf-8") as handle:
            report = json.load(handle)
        self.assertEqual(report["disagreements"][0]["kind"], "game_moves")
        self.assertEqual(report["disagreements"][0]["cell"], list(HopperRun.INTAKE))
        self.assertEqual(report["frame"], {"origin": list(ORIGIN), "facing": "south",
                                           "mirrored": False})
        self.assertEqual(report["game"][0]["groups"][0]["moved"][0]["cell"],
                         list(HopperRun.INTAKE))
        with open(os.path.join(repro, "scenario-carry.json"), encoding="utf-8") as handle:
            self.assertEqual(Scenario.from_json(json.load(handle)), RUN.scenarios()[0])
        # With no --repro, a new directory under the system's temporary one.
        code, out, _ = self.run_main(self.world("--scenario", self.carry, "--quick"),
                                     Harness(functools.partial(answered, wake=moved)))
        self.assertEqual(code, 1, out)
        (line,) = [line for line in out.splitlines() if "its reproduction is in" in line]
        made = line.split("its reproduction is in ", 1)[1]
        self.addCleanup(shutil.rmtree, made, ignore_errors=True)
        self.assertEqual(os.path.dirname(os.path.realpath(made)),
                         os.path.realpath(tempfile.gettempdir()))
        self.assertTrue(os.path.basename(made).startswith("heaton-voxel-repro-"))
        self.assertEqual(sorted(os.listdir(made)),
                         ["layout.schem", "report.json", "scenario-carry.json"])

    def test_the_schematic_written_reads_back_to_the_same_layout(self):
        (case,) = bm.bench_cases(RUN.circuit(), RUN.scenarios(), name="run",
                                 frames=(("west", True),))
        judgment = lamp_judgment(case, (12, 5, 20))
        comparison = bm.Comparison(0, 0, (), (), ())
        repro = bm.write_repro(os.path.join(self.files, "again"), RUN.circuit(),
                               RUN.scenarios(), comparison, [judgment])
        written = Schematic.load(os.path.join(repro, "layout.schem"))
        self.assertEqual(sc.schematic_digest(written), case.placed)
        self.assertEqual(Circuit.from_schematic(written, intent=False).layout_digest(),
                         RUN.circuit().turned(Frame((0, 0, 0), "west", mirrored=True))
                         .placed_digest())


# -- seeded ------------------------------------------------------------------

#: An item frame hung on a stone block and a hopper minecart beside it, on a
#: stone course: entities a seeded box holds.
FRAME_AND_CART = Circuit(
    [Part.block((a, -1, o), "minecraft:stone", casing=True) for a in range(2)
     for o in range(2)]
    + [Part.block((0, 0, 1), "minecraft:stone"),
       Part.frame((0, 0, 0), on="south", item=Stack(CARGO), turns=3),
       Part.cart((1, 0, 0), kind="hopper", items=[Stack(CARGO, 64)])],
    name="frame and cart")


def _stored_text(tag) -> str:
    return to_snbt(TagCompound((k, v) for k, v in tag.items()
                               if k not in ("id", "x", "y", "z", "keepPacked")))


def game_result(save, boxes, dimension=None) -> dict:
    """A seeded run's protocol-1 result as the driver would write one where
    the game held every box as ``save`` stores it in ``dimension`` -- the
    save's own choice where None -- and ran its test there: two snapshots
    and two entity reads of each box, the stored block entities and
    entities as they stand."""
    dim = save.dimension(dimension)
    snapshots, first, last = {}, [], []
    for index, (low, high) in enumerate(boxes):
        texts = [str(save.get_block(x, y, z, dimension=dim.name).canonical())
                 for y in range(low[1], high[1] + 1) for z in range(low[2], high[2] + 1)
                 for x in range(low[0], high[0] + 1)]
        held = {}
        entities = []
        for chunk in bm._chunks(low, high):
            placed, unplaced = bm._stored_block_entities(dim, chunk, low, high)
            assert not unplaced, unplaced
            for cell, tag in placed:
                held[",".join(str(c) for c in cell)] = _stored_text(tag)
            for spot, tag in bm._stored_entities(dim, chunk, low, high)[1]:
                entities.append({"id": str(tag["id"]), "pos": [float(v) for v in tag["Pos"]],
                                 "nbt": to_snbt(tag)})
        for word in ("first", "last"):
            shot = _shot(texts, held, 0)
            shot.update({"from": list(low), "to": list(high)})
            snapshots[f"{word}_{index}"] = shot
        first.append({"tick": 1, "op": "entities_abs", "from": list(low), "to": list(high),
                      "entities": entities})
        last.append({"tick": 30, "op": "entities_abs", "from": list(low), "to": list(high),
                     "entities": json.loads(json.dumps(entities))})
    events = [{"tick": 0, "op": "await_ticking", "waited": 648}, *first, *last]
    return {"id": bm.SEEDED_ID, "run": 1, "origin": [9000, 4, 9000], "rotation": "NONE",
            "dimension": dim.name, "events": events, "snapshots": snapshots}


def with_reads(result, count, then, buttons=None) -> dict:
    """``result``, a seeded run's that took only its first and last reads of
    ``count`` boxes, as the driver would write the run that took ``then``
    after its puts as well: a ``pull_abs`` event a use, finding a lever and
    working it; a press the events of its steps (``bm.press_steps``) as
    the driver writes them where each holds, ``buttons`` ``{cell: state}``
    naming each press's button; nothing a wait, which records no event; and
    a read a snapshot ``<name>_<i>`` of each box and an entity read of
    each, every one as the first read found the box -- so a run in which
    nothing moved."""
    found = json.loads(json.dumps(result))
    events = found["events"]
    entity_reads = [index for index, event in enumerate(events)
                    if event["op"] == "entities_abs"]
    assert len(entity_reads) == 2 * count, entity_reads
    split = entity_reads[count]
    firsts = [events[index] for index in entity_reads[:count]]
    middle = []
    for verb, value in then:
        if verb == "use":
            middle.append({"tick": 3, "op": "pull_abs", "at": list(value),
                           "state": "minecraft:lever[face=floor,facing=north,powered=false]",
                           "pulled": True})
        elif verb == "press":
            for step in bm.press_steps(value, buttons[value]):
                if step["op"] == "place_abs":
                    middle.append({"tick": 3, "op": "place_abs", "at": step["at"],
                                   "state": step["state"]})
                elif step["op"] == "pull_abs":
                    middle.append({"tick": 3, "op": "pull_abs", "at": step["at"],
                                   "state": "minecraft:lever", "pulled": True})
        elif verb == "read":
            for index in range(count):
                found["snapshots"][f"{value}_{index}"] = json.loads(json.dumps(
                    found["snapshots"][f"first_{index}"]))
            middle += json.loads(json.dumps(firsts))
    found["events"] = events[:split] + middle + events[split:]
    return found


def with_cell(shot, cell, text) -> None:
    """The snapshot ``shot`` holding ``text`` at ``cell``, in place."""
    cells = list(bm._snapshot_cells(shot))
    palette = shot["palette"]
    if text not in palette:
        palette.append(text)
    shot["cells"][cells.index(tuple(cell))] = palette.index(text)


class SeededJudgeTests(MachineSceneCase):
    """``seeded_faults`` over synthetic results: what the game held of a
    world this library wrote, block entity by block entity and entity by
    entity, and the counts asked. Each result is the world's own storage as
    the driver would report it held, then changed in one thing; the words
    held are this code's own, round each value's own ``describe()``."""

    @classmethod
    def setUpClass(cls):
        cls.run_placed = RUN.circuit().turned(Frame(ORIGIN))
        cls.pair_placed = FRAME_AND_CART.turned(Frame((10, FLOOR, 0)))
        # One scene a class, the two laid in it: every test reads the save
        # and changes only its own copy of the result, made in setUp.
        cls.directory, cls.save = stone_scene(SimpleNamespace(addCleanup=cls.addClassCleanup))
        laid(cls.save, RUN.circuit(), ORIGIN)
        laid(cls.save, FRAME_AND_CART, (10, FLOOR, 0))
        cls.boxes = [cls.run_placed.box(), cls.pair_placed.box()]
        cls.stored = json.dumps(game_result(cls.save, cls.boxes))
        cls.chest = cls.run_placed.world_cell(HopperRun.CHEST)
        cls.holds = [(cls.chest, CARGO, 0)] + [
            (cls.run_placed.world_cell(h), None, 0) for h in HopperRun.HOPPERS]

    def setUp(self):
        self.result = json.loads(self.stored)

    #: Where the frame-and-cart box's entity reads stand among the result's
    #: events: after the await, the first read of each box, then the last.
    PAIR_FIRST, PAIR_LAST = 2, 4

    def faults(self, result=None, holds=None):
        return bm.seeded_faults(result or self.result, self.save, self.boxes,
                                holds=self.holds if holds is None else holds)

    def entity_read(self, index, ident, change):
        """``self.result`` with each ``ident`` of the entity read at event
        ``index`` changed by ``change(tag)``, the rest as it was."""
        changed = json.loads(json.dumps(self.result))
        event = changed["events"][index]
        self.assertEqual(event["op"], "entities_abs")
        hits = 0
        for entry in event["entities"]:
            if entry["id"] == ident:
                tag = parse_snbt(entry["nbt"])
                change(tag)
                entry["nbt"] = to_snbt(tag)
                hits += 1
        self.assertEqual(hits, 1)
        return changed

    def test_a_box_held_as_stored_finds_nothing(self):
        self.assertEqual(len(self.result["events"]), 5)
        self.assertEqual(self.faults(), [])
        self.assertEqual(bm.seeded_faults(bm.seeded_record(self.result), self.save,
                                          self.boxes, holds=self.holds), [])

    def test_a_moved_entity_is_found(self):
        cart = self.pair_placed.world_cell((1, 0, 0))
        moved = json.loads(json.dumps(self.result))
        for entry in moved["events"][4]["entities"]:
            if entry["id"] == "minecraft:hopper_minecart":
                tag = parse_snbt(entry["nbt"])
                tag["Pos"] = TagList([TagDouble(float(tag["Pos"][0]) + 1.0),
                                      tag["Pos"][1], tag["Pos"][2]],
                                     element_type=TAG_DOUBLE)
                entry["nbt"] = to_snbt(tag)
        found = self.faults(moved)
        self.assertIn(f"{cart}: the world stores a minecraft:hopper_minecart there, and "
                      f"the game's last entity read holds none there", found)
        self.assertEqual(len(found), 1, found)

    def test_an_entity_stood_away_is_no_fault_and_one_moved_out_of_its_cell_is(self):
        """A world whose frame and cart ``stand_away`` has stood away from
        rest -- the frame at its cell's center, its yaw turned, the cart
        lifted within its cell and off the ground -- held to a game that
        answers each at rest finds nothing, since each reads as the occupant
        it stored in its own cell; the cart answered in the next cell is
        found, as it is of the world at rest."""
        directory, save = self.scene()
        laid(save, RUN.circuit(), ORIGIN)
        laid(save, FRAME_AND_CART, (10, FLOOR, 0))
        moved = bm.stand_away(save, [self.pair_placed.box()])
        cart = self.pair_placed.world_cell((1, 0, 0))
        frame = self.pair_placed.world_cell((0, 0, 0))
        self.assertEqual([line.split(":")[0] for line in moved], [str(frame), str(cart)])
        self.assertEqual(bm.seeded_faults(self.result, save, self.boxes, holds=self.holds),
                         [])

        def rolled(tag):
            tag["Pos"] = TagList([TagDouble(float(tag["Pos"][0]) + 1.0), tag["Pos"][1],
                                  tag["Pos"][2]], element_type=TAG_DOUBLE)

        self.assertEqual(bm.seeded_faults(
            self.entity_read(self.PAIR_LAST, "minecraft:hopper_minecart", rolled), save,
            self.boxes, holds=self.holds), [
            f"{cart}: the world stores a minecraft:hopper_minecart there, and the game's "
            f"last entity read holds none there"])

    def test_an_entity_that_reads_otherwise_in_its_own_cell_is_found(self):
        """An entity the game holds in its own cell that ``Occupant.read``
        reads otherwise than the world stores it is found, naming the read:
        the cart, still where it stood, holding 63 in the last read; the
        frame, still hung there, its ingot turned 1 in the first."""
        cart = self.pair_placed.world_cell((1, 0, 0))
        frame = self.pair_placed.world_cell((0, 0, 0))

        def unloaded(tag):
            tag["Items"][0]["count"] = TagInt(63)

        def turned(tag):
            tag["ItemRotation"] = TagByte(1)

        self.assertEqual(self.faults(self.entity_read(
            self.PAIR_LAST, "minecraft:hopper_minecart", unloaded)), [
            f"{cart}: the world stores hopper minecart, holding 64 iron_ingot in slot 0, "
            f"and the game's last entity read holds hopper minecart, holding 63 iron_ingot "
            f"in slot 0"])
        self.assertEqual(self.faults(self.entity_read(
            self.PAIR_FIRST, "minecraft:item_frame", turned)), [
            f"{frame}: the world stores item frame hung on the block to its south, holding "
            f"1 iron_ingot, turned 3, and the game's first entity read holds item frame "
            f"hung on the block to its south, holding 1 iron_ingot, turned 1"])

    def test_play_state_the_game_rewrites_is_no_fault(self):
        """What the game rewrites of an entity as it ticks is play state, and
        no fault: the cart's motion, ``OnGround``, ``fall_distance`` and
        where in its cell it stands, in the last read, and the frame's stored
        ``Rotation``, which the game sets from its ``Facing``, in the
        first."""
        def jostled(tag):
            x, y, z = (float(v) for v in tag["Pos"])
            tag["Pos"] = TagList([TagDouble(x + 0.3), TagDouble(y + 0.2), TagDouble(z - 0.3)],
                                 element_type=TAG_DOUBLE)
            tag["Motion"] = TagList([TagDouble(0.1), TagDouble(-0.04), TagDouble(0.0)],
                                    element_type=TAG_DOUBLE)
            tag["OnGround"] = TagByte(0)
            tag["fall_distance"] = TagDouble(0.5)

        def rotated(tag):
            self.assertEqual([float(v) for v in tag["Rotation"]], [180.0, 0.0])
            tag["Rotation"] = TagList([TagFloat(90.0), TagFloat(0.0)], element_type=TAG_FLOAT)

        self.assertEqual(self.faults(self.entity_read(
            self.PAIR_LAST, "minecraft:hopper_minecart", jostled)), [])
        self.assertEqual(self.faults(self.entity_read(
            self.PAIR_FIRST, "minecraft:item_frame", rotated)), [])

    def test_what_the_driver_did_not_do_is_found(self):
        """A wait the driver gave up on, a put the game would not take from a
        player (the same put taken is nothing), a box with no last snapshot,
        an entity read missing, and an entity the game would not save are
        each found."""
        timed_out = json.loads(json.dumps(self.result))
        timed_out["events"][0] = {"tick": 6001, "op": "error", "waited": 6001,
                                  "error": "4 chunks still not ticking after 6000 ticks"}
        self.assertEqual(self.faults(timed_out), [
            "the driver could not perform a step: 4 chunks still not ticking after 6000 "
            "ticks (await_ticking)"])
        refused = json.loads(json.dumps(self.result))
        under = self.run_placed.world_cell((0, -1, 0))
        put = {"tick": 2, "op": "put_abs", "at": list(under), "slot": 0, "item": CARGO,
               "count": 64, "done": False, "found": "minecraft:stone", "why": "no container"}
        refused["events"].insert(3, put)
        self.assertEqual(self.faults(refused), [
            f"the put at {under} found minecraft:stone: no container"])
        intake = self.run_placed.world_cell(HopperRun.INTAKE)
        put.update(at=list(intake), done=True,
                   found="minecraft:hopper[enabled=true,facing=south]")
        del put["why"]
        self.assertEqual(self.faults(refused), [])
        shot = json.loads(json.dumps(self.result))
        del shot["snapshots"]["last_1"]
        low, high = self.boxes[1]
        self.assertEqual(self.faults(shot), [
            f"the run took no last snapshot of the box {low}..{high}"])
        missing = json.loads(json.dumps(self.result))
        del missing["events"][self.PAIR_LAST]
        self.assertEqual(self.faults(missing), [
            "the run made 3 entity reads, and a seeded run makes 4, two a box"])
        unsaved = json.loads(json.dumps(self.result))
        for entry in unsaved["events"][self.PAIR_LAST]["entities"]:
            if entry["id"] == "minecraft:hopper_minecart":
                del entry["nbt"]
        cart = self.pair_placed.world_cell((1, 0, 0))
        self.assertEqual(self.faults(unsaved), [
            f"{cart}: the game would not save the minecraft:hopper_minecart there in its "
            f"last entity read"])

    def test_an_entity_text_that_does_not_read_is_never_one_the_game_would_not_save(self):
        """An entity whose text this code cannot read is found as that,
        naming why, where the driver's own encoding of one the game would
        not save is no text at all; and an entity's ``pos`` is read only as
        three finite numbers, as a ``Pos`` is, so one that neither its text
        nor its ``pos`` places in a cell -- a ``pos`` written as text among
        them -- is found as that, never dropped unsaid, and the stored
        entity it stood for is found missing. The words are this code's
        own."""
        frame = self.pair_placed.world_cell((0, 0, 0))
        low, high = self.boxes[1]

        def framed(change):
            changed = json.loads(json.dumps(self.result))
            hits = 0
            for entry in changed["events"][self.PAIR_LAST]["entities"]:
                if entry["id"] == "minecraft:item_frame":
                    change(entry)
                    hits += 1
            self.assertEqual(hits, 1)
            return changed

        def cut(entry):
            entry["nbt"] = entry["nbt"][:-1] + "@@@"

        broken = framed(cut)
        (text,) = [entry["nbt"] for entry in broken["events"][self.PAIR_LAST]["entities"]
                   if entry["id"] == "minecraft:item_frame"]
        with self.assertRaises(NBTError) as caught:
            parse_snbt(text)
        why = str(caught.exception)
        self.assertEqual(self.faults(broken), [
            f"{frame}: the game's last entity read holds a minecraft:item_frame there "
            f"whose text does not read: {why}"])

        def unsaved(entry):
            entry["nbt"] = None

        self.assertEqual(self.faults(framed(unsaved)), [
            f"{frame}: the game would not save the minecraft:item_frame there in its "
            f"last entity read"])

        def written_as_text(entry):
            entry["nbt"] = None
            entry["pos"] = [str(v) for v in entry["pos"]]

        def nowhere(entry):
            cut(entry)
            entry["pos"] = [entry["pos"][0], entry["pos"][1]]

        self.assertEqual(self.faults(framed(written_as_text)), [
            f"the game's last entity read of the box {low}..{high} holds a "
            f"minecraft:item_frame that neither its text nor its pos places in a cell",
            f"{frame}: the world stores a minecraft:item_frame there, and the game's "
            f"last entity read holds none there"])
        self.assertEqual(self.faults(framed(nowhere)), [
            f"the game's last entity read of the box {low}..{high} holds a "
            f"minecraft:item_frame that neither its text nor its pos places in a cell "
            f"(its text does not read: {why})",
            f"{frame}: the world stores a minecraft:item_frame there, and the game's "
            f"last entity read holds none there"])

    def test_a_count_asked_of_a_block_entity_with_no_slots_finds_no_container(self):
        """A count is of a container, a block whose block entity has slots:
        asked of a comparator, whose block entity keeps no ``Items``, or of
        air the game's last snapshot gives a block entity, it finds no
        container there, whatever count is asked -- never a container
        holding nothing, which a count of none would pass. The words are
        this code's own."""
        cell = self.run_placed.world_cell((2, 0, 0))
        low, high = self.boxes[0]
        self.assertEqual(self.save.get_block(*cell).name, "minecraft:air")
        comparator = "minecraft:comparator[facing=north,mode=compare,powered=false]"
        for state in (comparator, "minecraft:air"):
            changed = json.loads(json.dumps(self.result))
            shot = changed["snapshots"]["last_0"]
            if state not in shot["palette"]:
                shot["palette"].append(state)
            shot["cells"][((cell[1] - low[1]) * (high[2] - low[2] + 1) + cell[2] - low[2])
                          * (high[0] - low[0] + 1) + cell[0] - low[0]] = \
                shot["palette"].index(state)
            shot["block_entities"][",".join(str(c) for c in cell)] = "{OutputSignal:0}"
            self.assertEqual(bm._snapshot_cells(shot)[cell], state)
            for item, count in ((None, 0), (CARGO, 0), (CARGO, 3)):
                asked = f"{count} {'of any item' if item is None else item}"
                with self.subTest(state=state, asked=asked):
                    self.assertEqual(self.faults(changed, holds=[(cell, item, count)]), [
                        f"{cell}: {asked} was asked, and the game's last snapshot holds "
                        f"no container there"])
        # The run's chest, a container, is counted as before.
        self.assertEqual(self.faults(changed, holds=[(self.chest, None, 0)]), [])

    def test_a_changed_block_entity_is_found(self):
        changed = json.loads(json.dumps(self.result))
        intake = self.run_placed.world_cell(HopperRun.INTAKE)
        key = ",".join(str(c) for c in intake)
        held = changed["snapshots"]["first_0"]["block_entities"]
        tag = parse_snbt(held[key])
        tag["TransferCooldown"] = TagInt(-1)
        held[key] = to_snbt(tag)
        found = self.faults(changed)
        # Its cooldown at the game's fresh -1, the template's own, says nothing
        # more than "empty".
        self.assertEqual(found, [f"{intake}: the world stores a minecraft:hopper holding "
                                 f"empty, cooldown 0, and the game's first snapshot "
                                 f"holds empty"])

    def test_a_block_entity_the_world_does_not_store_is_found(self):
        """A block entity in the game's first snapshot at a cell the world
        stores none at -- the stone under the chest -- is found; one the game
        does not hold where the world stores one, too."""
        extra = json.loads(json.dumps(self.result))
        under = (self.chest[0], self.chest[1] - 1, self.chest[2])
        held = extra["snapshots"]["first_0"]["block_entities"]
        held[",".join(str(c) for c in under)] = "{Items:[]}"
        key = ",".join(str(c) for c in self.chest)
        chest = held.pop(key)
        self.assertEqual(self.faults(extra), [
            f"{self.chest}: the world stores a minecraft:chest block entity there, and "
            f"the game's first snapshot holds none",
            f"{under}: the game holds a block entity there, {{Items:[]}}, and the world "
            f"stores none"])
        held[key] = chest
        del held[",".join(str(c) for c in under)]
        self.assertEqual(self.faults(extra), [])

    def test_an_extra_entity_is_found(self):
        extra = json.loads(json.dumps(self.result))
        cell = self.pair_placed.world_cell((0, 0, 1))
        item = {"id": "minecraft:item", "pos": [cell[0] + 0.5, cell[1] + 1.0, cell[2] + 0.5],
                "nbt": '{id:"minecraft:item",Pos:[%.1fd,%.1fd,%.1fd],Item:{id:"%s",count:1}}'
                       % (cell[0] + 0.5, cell[1] + 0.2, cell[2] + 0.5, CARGO)}
        extra["events"][2]["entities"].append(item)
        found = self.faults(extra)
        self.assertEqual(found, [f"{cell}: the game's first entity read holds a "
                                 f"minecraft:item there, which the world does not store"])

    def test_a_short_count_is_found(self):
        short = json.loads(json.dumps(self.result))
        key = ",".join(str(c) for c in self.chest)
        short["snapshots"]["last_0"]["block_entities"][key] = \
            '{Items:[{Slot:0b,count:12,id:"%s"}]}' % CARGO
        found = self.faults(short, holds=[(self.chest, CARGO, 64)])
        self.assertEqual(found, [f"{self.chest}: 64 {CARGO} was asked, and the game's last "
                                 f"snapshot holds 12"])
        self.assertEqual(self.faults(short, holds=[(self.chest, CARGO, 12),
                                                   (self.chest, None, 12)]), [])
        # Beside five dirt, the ingots are counted alone and every item
        # together.
        short["snapshots"]["last_0"]["block_entities"][key] = (
            '{Items:[{Slot:0b,count:12,id:"%s"},{Slot:1b,count:5,id:"minecraft:dirt"}]}'
            % CARGO)
        self.assertEqual(self.faults(short, holds=[(self.chest, CARGO, 12),
                                                   (self.chest, None, 17)]), [])
        self.assertEqual(self.faults(short, holds=[(self.chest, CARGO, 17)]), [
            f"{self.chest}: 17 {CARGO} was asked, and the game's last snapshot holds 12"])
        outside = (self.chest[0] + 40, self.chest[1], self.chest[2])
        self.assertEqual(self.faults(holds=[(outside, CARGO, 0)]),
                         [f"{outside}: a count is asked of a cell in no box"])
        under = (self.chest[0], self.chest[1] - 1, self.chest[2])
        self.assertEqual(self.faults(holds=[(under, None, 0)]), [
            f"{under}: 0 of any item was asked, and the game's last snapshot holds no "
            f"container there"])

    def test_a_count_over_what_was_asked_is_found(self):
        """A count is held both ways: a container holding more than asked is
        found as one holding fewer is -- how a seeded run finds an item
        stranded where it asks for none behind."""
        over = json.loads(json.dumps(self.result))
        key = ",".join(str(c) for c in self.chest)
        over["snapshots"]["last_0"]["block_entities"][key] = \
            '{Items:[{Slot:0b,count:1,id:"%s"}]}' % CARGO
        self.assertEqual(self.faults(over, holds=[(self.chest, CARGO, 0),
                                                  (self.chest, None, 0)]), [
            f"{self.chest}: 0 {CARGO} was asked, and the game's last snapshot holds 1",
            f"{self.chest}: 0 of any item was asked, and the game's last snapshot holds 1"])
        self.assertEqual(self.faults(over, holds=[(self.chest, CARGO, 1),
                                                  (self.chest, None, 1)]), [])

    def test_an_entity_read_of_another_box_is_found(self):
        """An entity read is of the box asked: one whose corners stand
        otherwise is found, naming both, though it holds every entity."""
        moved = json.loads(json.dumps(self.result))
        event = moved["events"][self.PAIR_FIRST]
        low, high = self.boxes[1]
        self.assertEqual((event["from"], event["to"]), (list(low), list(high)))
        event["to"] = [high[0] + 1, high[1], high[2]]
        self.assertEqual(self.faults(moved), [
            f"an entity read of {event['from']}..{event['to']} stands where the box "
            f"{low}..{high} was asked"])

    def test_the_test_servers_own_test_standing_in_a_box_is_found(self):
        near = json.loads(json.dumps(self.result))
        near["origin"] = list(self.chest)
        self.assertEqual(len(self.faults(near)), 1)

    def stepped(self):
        """``(then, result)``: a use at the hopper run's intake, a wait of 2
        and a read named ``lit``, and ``self.result`` as the run that took
        them would come back with nothing moved."""
        then = [("use", self.run_placed.world_cell(HopperRun.INTAKE)), ("wait", 2),
                ("read", "lit")]
        return then, with_reads(self.result, len(self.boxes), then)

    def test_a_named_read_is_counted_and_judged_in_its_place(self):
        """A read named among the steps is a third read of every box, found
        by its place among the entity reads: the run that took it, held as
        stored, finds nothing; judged as though no read were named, or a
        result without it judged as though one were, the count is found, in
        this code's words; and a box with no snapshot of it is found."""
        then, result = self.stepped()
        self.assertEqual(bm.read_names(then), ("first", "lit", "last"))
        self.assertEqual(bm.seeded_faults(result, self.save, self.boxes,
                                          holds=self.holds, then=then), [])
        self.assertEqual(self.faults(result), [
            "the run made 6 entity reads, and a seeded run makes 4, two a box"])
        low, high = self.boxes[1]
        self.assertEqual(bm.seeded_faults(self.result, self.save, self.boxes,
                                          holds=self.holds, then=then), [
            "the run made 4 entity reads, and a seeded run of these steps makes 6, "
            "three a box",
            f"the run took no lit snapshot of the box {self.boxes[0][0]}.."
            f"{self.boxes[0][1]}",
            f"the run took no lit snapshot of the box {low}..{high}"])
        del result["snapshots"]["lit_1"]
        self.assertEqual(bm.seeded_faults(result, self.save, self.boxes,
                                          holds=self.holds, then=then), [
            f"the run took no lit snapshot of the box {low}..{high}"])

    def test_a_use_that_found_no_lever_is_found(self):
        then, result = self.stepped()
        (pull,) = [event for event in result["events"] if event["op"] == "pull_abs"]
        pull.update(state="minecraft:hopper[enabled=true,facing=south]", pulled=False)
        intake = self.run_placed.world_cell(HopperRun.INTAKE)
        self.assertEqual(bm.seeded_faults(result, self.save, self.boxes,
                                          holds=self.holds, then=then), [
            f"the use at {intake} found minecraft:hopper[enabled=true,facing=south], "
            f"which is no lever: nothing was pulled there"])

    def test_a_count_at_a_named_read_is_held_in_that_read(self):
        """``counts``, ``--holds-at``: a container's count in the read it
        names, held as a ``--holds`` count is in the last: as asked, nothing
        found; otherwise, found in this code's words naming the read; a read
        the steps do not take found, naming the reads they do; a cell in no
        box, and one holding no container in that read, found as ``holds``
        finds them. The last read's counts are held as before beside them."""
        then, result = self.stepped()
        key = ",".join(str(c) for c in self.chest)
        result["snapshots"]["lit_0"]["block_entities"][key] = \
            '{Items:[{Slot:0b,count:12,id:"%s"}]}' % CARGO

        def faults(counts):
            return bm.seeded_faults(result, self.save, self.boxes, holds=self.holds,
                                    then=then, counts=counts)

        self.assertEqual(faults([("lit", self.chest, CARGO, 12),
                                 ("lit", self.chest, None, 12),
                                 ("first", self.chest, None, 0)]), [])
        self.assertEqual(faults([("lit", self.chest, CARGO, 13)]), [
            f"{self.chest}: 13 {CARGO} was asked, and the game's lit snapshot holds 12"])
        self.assertEqual(faults([("last", self.chest, CARGO, 12)]), [
            f"{self.chest}: 12 {CARGO} was asked, and the game's last snapshot holds 0"])
        self.assertEqual(faults([("mid", self.chest, CARGO, 12)]), [
            "--holds-at asks the read 'mid', which the run's steps do not take: its "
            "reads are first, lit, last"])
        outside = (self.chest[0] + 40, self.chest[1], self.chest[2])
        under = (self.chest[0], self.chest[1] - 1, self.chest[2])
        self.assertEqual(faults([("lit", outside, CARGO, 0), ("lit", under, None, 0)]), [
            f"{outside}: a count is asked of a cell in no box",
            f"{under}: 0 of any item was asked, and the game's lit snapshot holds no "
            f"container there"])
        # The last read is held by ``holds`` as it always was, beside them.
        self.assertEqual(bm.seeded_faults(result, self.save, self.boxes,
                                          holds=[(self.chest, CARGO, 12)], then=then,
                                          counts=[("lit", self.chest, CARGO, 12)]), [
            f"{self.chest}: 12 {CARGO} was asked, and the game's last snapshot holds 0"])

    def test_a_count_held_to_a_range_is_judged_both_ways(self):
        """``ranges``, ``--holds-between``: a container's count in the read it
        names held to a range, both bounds counted, read off the stored block
        entity as ``--holds-at`` reads it: 12 held to 6..12, 12..24 and
        12..12, of the item and of any, finds nothing; held to 13..20 or to
        0..11, found in this code's words naming the range and the read; a
        read the steps do not take found, naming the reads they do; a cell
        in no box, and one holding no container there, found as a count is
        found."""
        then, result = self.stepped()
        key = ",".join(str(c) for c in self.chest)
        result["snapshots"]["lit_0"]["block_entities"][key] = \
            '{Items:[{Slot:0b,count:5,id:"%s"},{Slot:3b,count:7,id:"%s"}]}' % (
                CARGO, CARGO)

        def faults(ranges):
            return bm.seeded_faults(result, self.save, self.boxes, holds=self.holds,
                                    then=then, ranges=ranges)

        self.assertEqual(faults([("lit", self.chest, CARGO, 6, 12),
                                 ("lit", self.chest, None, 12, 24),
                                 ("lit", self.chest, CARGO, 12, 12),
                                 ("first", self.chest, None, 0, 0)]), [])
        self.assertEqual(faults([("lit", self.chest, CARGO, 13, 20)]), [
            f"{self.chest}: 13 to 20 {CARGO} was asked, and the game's lit snapshot "
            f"holds 12"])
        self.assertEqual(faults([("lit", self.chest, None, 0, 11)]), [
            f"{self.chest}: 0 to 11 of any item was asked, and the game's lit snapshot "
            f"holds 12"])
        self.assertEqual(faults([("last", self.chest, CARGO, 1, 64)]), [
            f"{self.chest}: 1 to 64 {CARGO} was asked, and the game's last snapshot "
            f"holds 0"])
        self.assertEqual(faults([("mid", self.chest, CARGO, 0, 12)]), [
            "--holds-between asks the read 'mid', which the run's steps do not take: "
            "its reads are first, lit, last"])
        outside = (self.chest[0] + 40, self.chest[1], self.chest[2])
        under = (self.chest[0], self.chest[1] - 1, self.chest[2])
        self.assertEqual(faults([("lit", outside, CARGO, 0, 1),
                                 ("lit", under, None, 0, 1)]), [
            f"{outside}: a count is asked of a cell in no box",
            f"{under}: 0 to 1 of any item was asked, and the game's lit snapshot holds "
            f"no container there"])
        # Beside a ``--holds-at`` count of the same read, each is held alone.
        self.assertEqual(bm.seeded_faults(result, self.save, self.boxes,
                                          holds=self.holds, then=then,
                                          counts=[("lit", self.chest, CARGO, 11)],
                                          ranges=[("lit", self.chest, CARGO, 2, 12)]), [
            f"{self.chest}: 11 {CARGO} was asked, and the game's lit snapshot holds 12"])

    def test_a_first_read_state_other_than_the_world_stores_is_found(self):
        """Every cell of the game's first snapshot is held to what the world
        stores, its defaults filled in: one cell of air changed there is
        found, in this code's words; the same change in the last snapshot,
        which play follows, is not held to the world."""
        written = self.run_placed.world_cells()
        cell = next(cell for cell in bm._snapshot_cells(self.result["snapshots"]["first_0"])
                    if cell not in written)
        stored = self.save.get_block(*cell).canonical()
        self.assertEqual(stored.name, "minecraft:air")
        changed = json.loads(json.dumps(self.result))
        with_cell(changed["snapshots"]["first_0"], cell, "minecraft:stone")
        self.assertEqual(self.faults(changed), [
            f"{cell}: the world stores {stored} there, and the game's first snapshot "
            f"holds minecraft:stone"])
        changed = json.loads(json.dumps(self.result))
        with_cell(changed["snapshots"]["last_0"], cell, "minecraft:stone")
        self.assertEqual(self.faults(changed), [])

    def test_an_expect_that_fails_is_found_in_words(self):
        """An ``--expect`` asks the block the named read holds at a cell and
        each property it names, and nothing it leaves out: the chest named
        bare, or with the facing it has, holds; named as another block, or
        with a property at another value, it is found, naming what the game
        held; a cell in no box is found as that."""
        then, result = self.stepped()
        held = bm._snapshot_cells(result["snapshots"]["lit_0"])[self.chest]
        facing = BlockState.parse(held).properties["facing"]

        def found(*expects):
            return bm.seeded_faults(result, self.save, self.boxes, holds=self.holds,
                                    then=then, expects=expects)

        chest = BlockState.parse("minecraft:chest")
        self.assertEqual(found(("lit", self.chest, chest)), [])
        self.assertEqual(found(("lit", self.chest, BlockState.parse(
            f"minecraft:chest[facing={facing}]"))), [])
        for asked in ("minecraft:barrel", "minecraft:chest[type=left]"):
            with self.subTest(asked=asked):
                self.assertEqual(found(("lit", self.chest, BlockState.parse(asked))), [
                    f"{self.chest}: --expect asked {asked} in the read lit, and the "
                    f"game held {BlockState.parse(held)} there"])
        outside = (9000, FLOOR, 9000)
        self.assertEqual(found(("first", outside, chest)), [
            f"{outside}: --expect asks the read first of a cell in no box"])

    def test_a_same_that_differs_is_found_in_words(self):
        """A ``--same`` holds two reads of one box equal cell for cell: as
        taken, nothing; a state changed in the second, a block entity's text
        changed there, and an entity's text changed in its entity read are
        each named, in this code's words; a box the run did not read is
        found as that."""
        then, result = self.stepped()
        run_box, pair_box = self.boxes

        def found(changed, box):
            return bm.seeded_faults(changed, self.save, self.boxes, holds=self.holds,
                                    then=then, same=[("first", "lit", box)])

        self.assertEqual(found(result, run_box), [])
        self.assertEqual(found(result, pair_box), [])
        low, high = run_box
        cell = self.run_placed.world_cell(HopperRun.CORNER)
        was = bm._snapshot_cells(result["snapshots"]["first_0"])[cell]
        changed = json.loads(json.dumps(result))
        with_cell(changed["snapshots"]["lit_0"], cell, "minecraft:stone")
        self.assertEqual(found(changed, run_box), [
            f"the box {low}..{high} in the read lit is not as in the read first: "
            f"{cell} {was} in first, minecraft:stone in lit"])
        changed = json.loads(json.dumps(result))
        key = ",".join(str(c) for c in self.chest)
        one = changed["snapshots"]["lit_0"]["block_entities"][key]
        two = one.replace("}", ",Lock:1b}", 1) if "}" in one else one + "x"
        changed["snapshots"]["lit_0"]["block_entities"][key] = two
        self.assertEqual(found(changed, run_box), [
            f"the box {low}..{high} in the read lit is not as in the read first: "
            f"{self.chest} its block entity {one} in first, {two} in lit"])
        cart = self.pair_placed.world_cell((1, 0, 0))
        lit_reads = [event for event in result["events"]
                     if event["op"] == "entities_abs"][2:4]
        changed = json.loads(json.dumps(result))
        index = changed["events"].index(lit_reads[1])
        for entry in changed["events"][index]["entities"]:
            if entry["id"] == "minecraft:hopper_minecart":
                tag = parse_snbt(entry["nbt"])
                tag["fall_distance"] = TagDouble(0.5)
                entry["nbt"] = to_snbt(tag)
        low, high = pair_box
        self.assertEqual(found(changed, pair_box), [
            f"the box {low}..{high} in the read lit is not as in the read first: "
            f"{cart} a minecraft:hopper_minecart in first that lit does not hold as it "
            f"stood; {cart} a minecraft:hopper_minecart in lit that first does not hold "
            f"as it stands there"])
        elsewhere = ((9000, FLOOR, 9000), (9001, FLOOR, 9001))
        self.assertEqual(found(result, elsewhere), [
            f"--same asks of the box {elsewhere[0]}..{elsewhere[1]}, which the run did "
            f"not read"])

    def test_an_expect_or_same_of_a_read_the_steps_do_not_take_is_found(self):
        """An ``--expect`` or a ``--same`` naming a read the steps do not
        take is found by name, and judged no further, whether or not the
        result happens to hold a snapshot of that name: a read no step
        takes is counted nowhere else, so an expectation nothing judged
        would otherwise pass without a word."""
        then, result = self.stepped()
        chest = BlockState.parse("minecraft:chest")
        run_box = self.boxes[0]
        for steps, taken in (((), "first, last"), (then, "first, lit, last")):
            with self.subTest(then=steps):
                self.assertEqual(bm.seeded_faults(
                    result, self.save, self.boxes, holds=self.holds, then=steps,
                    expects=[("back", self.chest, chest)]
                    + ([] if steps else [("lit", self.chest, chest)])), [
                    *(["the run made 6 entity reads, and a seeded run makes 4, two "
                       "a box"] if not steps else []),
                    f"--expect asks the read 'back', which the run's steps do not "
                    f"take: its reads are {taken}",
                    *([f"--expect asks the read 'lit', which the run's steps do not "
                       f"take: its reads are {taken}"] if not steps else [])])
        self.assertEqual(bm.seeded_faults(
            result, self.save, self.boxes, holds=self.holds, then=then,
            same=[("first", "back", run_box), ("mid", "out", run_box)]), [
            "--same asks the read 'back', which the run's steps do not take: its "
            "reads are first, lit, last",
            "--same asks the read 'mid', which the run's steps do not take: its "
            "reads are first, lit, last",
            "--same asks the read 'out', which the run's steps do not take: its "
            "reads are first, lit, last"])

    def test_a_vendored_result_keeps_no_timing(self):
        record = bm.seeded_record(self.result)
        self.assertNotIn("origin", record)
        self.assertTrue(all("tick" not in event and "waited" not in event
                            for event in record["events"]))
        self.assertTrue(all("tick" not in shot for shot in record["snapshots"].values()))
        self.assertEqual(record["events"][1]["entities"],
                         self.result["events"][1]["entities"])


def with_end_reads(result, boxes, ends, then) -> dict:
    """``result``, a seeded run's that took only its first and last reads of
    ``boxes`` and ``ends`` (``game_result`` over ``boxes + ends``), as the
    driver would write the run that took the reads ``then`` names as well:
    each a snapshot ``<name>_<i>`` and an entity read of each of ``boxes``
    alone, as the first read found it, and none of ``ends``, which a read
    between takes no box of -- so a run in which nothing moved."""
    found = json.loads(json.dumps(result))
    events = found["events"]
    entity_reads = [index for index, event in enumerate(events)
                    if event["op"] == "entities_abs"]
    every = len(boxes) + len(ends)
    assert len(entity_reads) == 2 * every, entity_reads
    split = entity_reads[every]
    firsts = [events[index] for index in entity_reads[:len(boxes)]]
    middle = []
    for verb, value in then:
        if verb == "read":
            for index in range(len(boxes)):
                found["snapshots"][f"{value}_{index}"] = json.loads(json.dumps(
                    found["snapshots"][f"first_{index}"]))
            middle += json.loads(json.dumps(firsts))
    found["events"] = events[:split] + middle + events[split:]
    return found


class BoxEndsTests(MachineSceneCase):
    """``--box-ends``: a box a seeded run reads whole only at ``first`` and
    ``last``, after every ``--box``, each read between it taking the
    ``--box`` boxes alone. Its steps, its judgment over synthetic results,
    the command that names it and the run's refusals before a launch; and
    with no ``--box-ends``, every read as it always was."""

    @classmethod
    def setUpClass(cls):
        cls.placed = RUN.circuit().turned(Frame(ORIGIN))
        cls.directory, cls.save = stone_scene(SimpleNamespace(addCleanup=cls.addClassCleanup))
        laid(cls.save, RUN.circuit(), ORIGIN)
        cls.chest = cls.placed.world_cell(HopperRun.CHEST)
        cls.hopper = cls.placed.world_cell(HopperRun.HOPPERS[0])
        # One box round the chest alone, read at every read, and the run's
        # whole box, read only first and last.
        cls.boxes = [(cls.chest, cls.chest)]
        cls.ends = [cls.placed.box()]
        cls.then = [("wait", 2), ("read", "mid")]
        cls.stored = json.dumps(with_end_reads(
            game_result(cls.save, cls.boxes + cls.ends), cls.boxes, cls.ends, cls.then))

    def setUp(self):
        self.result = json.loads(self.stored)

    def faults(self, result=None, **more):
        return bm.seeded_faults(result or self.result, self.save, self.boxes,
                                then=self.then, ends=self.ends, **more)

    def test_the_steps_read_an_end_box_only_first_and_last(self):
        steps = bm.seeded_steps(self.boxes, then=self.then, wait=20, ends=self.ends)
        every = self.boxes + self.ends
        forced = [(tuple(step["from"]), tuple(step["to"])) for step in steps
                  if step["op"] == "force_abs"]
        awaited = [(tuple(step["from"]), tuple(step["to"])) for step in steps
                   if step["op"] == "await_ticking"]
        self.assertEqual(forced, every)
        self.assertEqual(awaited, every)
        (player,) = [step["at"] for step in steps if step["op"] == "player_abs"]
        self.assertEqual(tuple(player), bm.stand_of(every))
        shots = [step["name"] for step in steps if step["op"] == "snapshot_abs"]
        self.assertEqual(shots, ["first_0", "first_1", "mid_0", "last_0", "last_1"])
        reads = [(tuple(step["from"]), tuple(step["to"])) for step in steps
                 if step["op"] == "entities_abs"]
        self.assertEqual(reads, every + self.boxes + every)
        self.assertEqual(bm.read_boxes(self.boxes, self.ends, "mid"),
                         list(enumerate(self.boxes)))
        self.assertEqual(bm.read_boxes(self.boxes, self.ends, "last"),
                         list(enumerate(every)))
        case = bm.seeded_case(self.boxes, then=self.then, wait=20, ends=self.ends)
        self.assertEqual(case.steps, steps)
        self.assertEqual(case.max_ticks,
                         bm.seeded_case(every, then=self.then, wait=20).max_ticks)

    def test_with_no_end_box_every_read_takes_every_box(self):
        every = self.boxes + self.ends
        self.assertEqual(bm.seeded_steps(every, then=self.then, wait=20, ends=()),
                         bm.seeded_steps(every, then=self.then, wait=20))
        shots = [step["name"] for step in bm.seeded_steps(every, then=self.then, wait=20)
                 if step["op"] == "snapshot_abs"]
        self.assertEqual(shots, ["first_0", "first_1", "mid_0", "mid_1", "last_0",
                                 "last_1"])

    def test_a_run_held_as_stored_finds_nothing_and_the_count_is_its_own(self):
        self.assertEqual(len([event for event in self.result["events"]
                              if event["op"] == "entities_abs"]), 5)
        self.assertEqual(self.faults(), [])
        self.assertEqual(self.faults(bm.seeded_record(self.result)), [])
        reads, faults = bm._entity_reads(self.result, self.boxes,
                                         ("first", "mid", "last"), self.ends)
        self.assertEqual(faults, [])
        self.assertEqual([len(reads[name]) for name in ("first", "mid", "last")], [2, 1, 2])
        # Judged as though the end box were read at every read, or as no end
        # box, the count is found, in this code's words.
        low, high = self.ends[0]
        self.assertEqual(bm.seeded_faults(self.result, self.save, self.boxes + self.ends,
                                          then=self.then), [
            "the run made 5 entity reads, and a seeded run of these steps makes 6, "
            "three a box",
            f"the run took no mid snapshot of the box {low}..{high}"])
        self.assertEqual(bm.seeded_faults(self.result, self.save, self.boxes,
                                          then=self.then, ends=self.ends + self.ends), [
            "the run made 5 entity reads, and a seeded run of these steps makes 7, "
            "three of each of 1 box and two of each of 2 boxes read only first and "
            "last",
            f"the run took no first snapshot of the box {low}..{high}"])

    def test_an_end_box_is_held_to_the_world_and_must_be_read_first_and_last(self):
        """An end box's first snapshot is held to the world cell by cell, as
        every box's is; one the run did not take at ``first`` or at ``last``
        is found."""
        changed = json.loads(self.stored)
        with_cell(changed["snapshots"]["first_1"], self.hopper, "minecraft:stone")
        found = self.faults(changed)
        self.assertEqual(found[0], (
            f"{self.hopper}: the world stores "
            f"{self.save.get_block(*self.hopper).canonical()} there, and the game's "
            f"first snapshot holds minecraft:stone"), found)
        low, high = self.ends[0]
        for word in ("first", "last"):
            with self.subTest(read=word):
                lost = json.loads(self.stored)
                del lost["snapshots"][f"{word}_1"]
                self.assertIn(f"the run took no {word} snapshot of the box {low}..{high}",
                              self.faults(lost))

    def test_an_expect_or_count_of_a_cell_only_an_end_box_holds_is_found_between(self):
        hopper = BlockState.parse("minecraft:hopper")
        self.assertEqual(self.faults(expects=[("mid", self.hopper, hopper)]), [
            f"{self.hopper}: --expect asks the read mid of a cell only a box read at "
            f"first and last holds"])
        self.assertEqual(self.faults(expects=[("first", self.hopper, hopper),
                                              ("last", self.hopper, hopper),
                                              ("mid", self.chest,
                                               BlockState.parse("minecraft:chest"))]), [])
        self.assertEqual(self.faults(counts=[("mid", self.hopper, CARGO, 0)]), [
            f"{self.hopper}: a count is asked in the read mid of a cell only a box "
            f"read at first and last holds"])
        far = (self.chest[0] + 40, self.chest[1], self.chest[2])
        self.assertEqual(self.faults(expects=[("mid", far, hopper)]), [
            f"{far}: --expect asks the read mid of a cell in no box"])

    def test_a_sameness_of_an_end_box_is_asked_only_first_and_last(self):
        end = bm._box(*self.ends[0])
        self.assertEqual(self.faults(same=[("first", "last", end)]), [])
        self.assertEqual(self.faults(same=[("first", "mid", end)]), [
            f"--same asks of the box {end[0]}..{end[1]} in the read mid, and the run "
            f"reads that box only at first and last"])
        changed = json.loads(self.stored)
        with_cell(changed["snapshots"]["last_1"], self.hopper, "minecraft:stone")
        found = self.faults(changed, same=[("first", "last", end)])
        self.assertEqual(found, [
            f"the box {end[0]}..{end[1]} in the read last is not as in the read first: "
            f"{self.hopper} {self.save.get_block(*self.hopper).canonical()} in first, "
            f"minecraft:stone in last"])

    def test_the_command_names_each_end_box_after_every_box(self):
        line = bm._seeded_command("world", self.boxes, "--wait", 20, ends=self.ends)
        args = bm._parser().parse_args(shlex.split(line)[2:])
        self.assertEqual([bm._box(box[:3], box[3:]) for box in args.box], self.boxes)
        self.assertEqual([bm._box(box[:3], box[3:]) for box in args.box_ends],
                         [bm._box(*end) for end in self.ends])
        self.assertLess(line.index("--box "), line.index("--box-ends"))
        self.assertLess(line.index("--box-ends"), line.index("--wait"))
        self.assertEqual(bm._seeded_command("world", self.boxes, "--wait", 20),
                         bm._seeded_command("world", self.boxes, "--wait", 20, ends=()))
        self.assertNotIn("--box-ends", bm._seeded_command("world", self.boxes))

    def seeded(self, *more):
        """``(code, out, err)``: ``main`` over the scene with ``--seeded``,
        the chest's box, the run's whole box as ``--box-ends`` and ``more``,
        dry, the installed game patched to the shipped table's and any
        launch refused."""
        (low, high), = self.boxes
        (end_low, end_high), = self.ends

        def launched(*_, **__):
            raise AssertionError("a dry run launched the game")

        with mock.patch.object(pm, "read_version", return_value=dict(VERSION)), \
                mock.patch.object(gh, "run", launched), quiet() as out, \
                contextlib.redirect_stderr(io.StringIO()) as err:
            try:
                code = bm.main([self.directory, "--seeded", "--box", *map(str, low),
                                *map(str, high), "--box-ends", *map(str, end_low),
                                *map(str, end_high), *more, "--dry-run"])
            except SystemExit as stopped:
                code = stopped.code
        return code, out.getvalue(), err.getvalue()

    def test_a_dry_run_plans_the_end_box_and_refuses_what_it_cannot_ask(self):
        code, out, _ = self.seeded("--then", "wait", "2", "--then", "read", "mid",
                                   "--expect", "mid", *map(str, self.chest),
                                   "minecraft:chest")
        self.assertEqual(code, 0, out)
        printed = [json.loads(text.strip()) for text in out.splitlines()
                   if text.startswith("  {")]
        self.assertEqual(printed, bm.seeded_steps(self.boxes, then=self.then,
                                                  wait=bm.SEEDED_WAIT, ends=self.ends))
        self.assertIn("seeded: 2 boxes (1 read only first and last) in", out)
        hopper = [*map(str, self.hopper)]
        end = bm._box(*self.ends[0])
        for more, words in (
                (["--then", "read", "mid", "--expect", "mid", *hopper, "minecraft:hopper"],
                 f"--expect mid at {self.hopper}: the cell lies only in a --box-ends "
                 f"box, which the run reads only at first and last"),
                (["--then", "read", "mid", "--holds-at", "mid", *hopper, CARGO, "0"],
                 f"--holds-at mid at {self.hopper}: the cell lies only in a --box-ends "
                 f"box, which the run reads only at first and last"),
                (["--then", "read", "mid", "--same", "first", "mid",
                  *map(str, (*end[0], *end[1]))],
                 f"--same first mid: the box {end[0]}..{end[1]} is a --box-ends box, "
                 f"which the run reads only at first and last"),
                (["--box-ends", *map(str, (*end[0], *end[1]))],
                 f"--box-ends {end[0]}..{end[1]}: the box is named twice")):
            with self.subTest(more=more):
                code, out, _ = self.seeded(*more)
                self.assertEqual(code, 2, out)
                self.assertIn(words, out)
        # A use in the end box alone is taken: it is a box of the run.
        code, out, _ = self.seeded("--then", "use", *hopper)
        self.assertEqual(code, 0, out)

    def test_an_end_box_is_held_to_the_world_before_a_launch_as_every_box_is(self):
        """An end box reaching a chunk the world never generated is refused
        before anything is seeded, as a ``--box`` would be."""
        low, high = (200, FLOOR + 1, 200), (201, FLOOR + 2, 201)
        code, out, _ = self.seeded("--box-ends", *map(str, (*low, *high)))
        self.assertEqual(code, 2, out)
        self.assertIn(f"chunk (12, 12) of the box {low}..{high} was never generated",
                      out)

    def test_an_end_box_in_a_region_no_box_touches_is_seeded(self):
        """The region an end box alone lies in is one of the files the run
        seeds: the chest's box and the run's lie in ``r.0.0``, and an end
        box of air in chunk (-1, -1) in ``r.-1.-1``."""
        low, high = (-8, FLOOR + 1, -8), (-6, FLOOR + 2, -6)
        region = os.path.join("dimensions", "minecraft", "overworld", "region")
        self.assertEqual(bm.seed_files(self.save, self.boxes + self.ends),
                         [os.path.join(region, "r.0.0.mca")])
        self.assertEqual(bm.seed_files(self.save, [(low, high)]),
                         [os.path.join(region, "r.-1.-1.mca")])
        code, out, _ = self.seeded("--box-ends", *map(str, (*low, *high)))
        self.assertEqual(code, 0, out)
        self.assertIn("seeded: 3 boxes (2 read only first and last) in", out)
        self.assertIn(", 2 files seeded,", out)

    def test_a_fence_meeting_only_an_end_box_is_found(self):
        """The test server's own token stood where its fence meets the end
        box and no ``--box`` is found, as one meeting a ``--box`` is."""
        (end_low, end_high), = self.ends
        self.assertNotEqual(self.boxes[0][0], end_low)
        origin = [v - size for v, size in zip(end_low, bm.TOKEN)]
        fenced = json.loads(self.stored)
        fenced["origin"] = origin
        self.assertEqual(self.faults(fenced), [
            f"the test server stood its own test at {tuple(origin)}, whose fence "
            f"meets the box {end_low}..{end_high}"])
        self.assertEqual(self.faults(), [])

    def test_box_ends_goes_with_seeded(self):
        (low, high), = self.boxes
        with quiet(), contextlib.redirect_stderr(io.StringIO()) as err, \
                self.assertRaises(SystemExit) as stopped:
            bm.main([self.directory, "--box", *map(str, low), *map(str, high),
                     "--box-ends", *map(str, low), *map(str, high), "--dry-run"])
        self.assertEqual(stopped.exception.code, 2)
        self.assertIn("--box-ends goes with --seeded", err.getvalue())


class SeededRunTests(MachineSceneCase):
    """``main --seeded`` over a fake harness: the world's files seeded, the
    steps handed to the driver, the result judged and vendored less its
    timings."""

    def test_a_seeded_run_vendors_its_result(self):
        directory, save = self.scene()
        placed = laid(save, RUN.circuit(), ORIGIN)
        save.save()
        files = tempfile.mkdtemp(prefix="bench-seeded-")
        self.addCleanup(shutil.rmtree, files, ignore_errors=True)
        vendor = os.path.join(files, "seeded", "run.json")
        handed = {}

        def run(cases, version="26.4.1", *, seed=None, keep=False, **_):
            (case,) = cases
            handed["steps"] = case.steps
            handed["files"] = sorted(os.path.relpath(os.path.join(root, name), seed)
                                     for root, _, names in os.walk(seed) for name in names)
            result = game_result(save, [placed.box()])
            return gh.HarnessRun(returncode=0, seconds=0.0, workdir="",
                                 results={case.id: [result]})

        low, high = placed.box()
        chest = placed.world_cell(HopperRun.CHEST)

        def argv(count):
            return [directory, "--seeded", "--box", *(str(v) for v in low),
                    *(str(v) for v in high), "--holds", *(str(v) for v in chest), CARGO,
                    str(count), "--vendor", vendor]

        with mock.patch.object(pm, "read_version", return_value=dict(VERSION)), \
                mock.patch.object(gh, "run", run), quiet() as out:
            code = bm.main(argv(0))
        self.assertEqual(code, 0, out.getvalue())
        self.assertEqual([step["op"] for step in handed["steps"]], [
            "force_abs", "player_abs", "await_ticking", "snapshot_abs", "entities_abs",
            "wait", "snapshot_abs", "entities_abs"])
        # The wait for the seeded chunks to tick is bounded past the 648
        # ticks a seeded region has taken (CLAUDE.md), where the driver's own
        # bound is 600.
        self.assertEqual(handed["steps"][2], {"op": "await_ticking", "from": list(low),
                                              "to": list(high), "timeout": bm.AWAIT_TICKS})
        self.assertGreater(bm.AWAIT_TICKS, 648)
        self.assertEqual(handed["files"], [os.path.join(
            "dimensions", "minecraft", "overworld", "region", "r.0.0.mca")])
        with open(vendor, encoding="utf-8") as handle:
            written = json.load(handle)
        self.assertEqual(written, json.loads(json.dumps(bm.seeded_record(
            game_result(save, [placed.box()])))))
        # A count the game does not hold vendors nothing.
        os.unlink(vendor)
        with mock.patch.object(pm, "read_version", return_value=dict(VERSION)), \
                mock.patch.object(gh, "run", run), quiet() as out:
            self.assertEqual(bm.main(argv(1)), 1)
        self.assertIn(f"{chest}: 1 {CARGO} was asked, and the game's last snapshot "
                      f"holds 0", out.getvalue())
        self.assertFalse(os.path.exists(vendor))

    def test_a_put_no_player_could_make_is_refused_before_anything_is_seeded(self):
        """A put of more than a stack of its item -- 65 iron ingots, or 17
        ender pearls, which stack to 16 -- and a put into a cell in no box
        are refused before anything is seeded, as is a world open in the
        game; a stack of 64 ingots, no slot named, is handed to the driver as
        a put into slot 0."""
        directory, save = self.scene()
        placed = laid(save, RUN.circuit(), ORIGIN)
        save.save()
        low, high = placed.box()
        intake = placed.world_cell(HopperRun.INTAKE)
        handed = {}

        def run(cases, version="26.4.1", *, seed=None, keep=False, **_):
            (case,) = cases
            handed["steps"] = case.steps
            return gh.HarnessRun(returncode=0, seconds=0.0, workdir="",
                                 results={case.id: [game_result(save, [placed.box()])]})

        def main(at, item, count):
            handed.clear()
            with mock.patch.object(pm, "read_version", return_value=dict(VERSION)), \
                    mock.patch.object(gh, "run", run), quiet() as out:
                code = bm.main([directory, "--seeded", "--box", *(str(v) for v in low),
                                *(str(v) for v in high), "--put", *(str(v) for v in at),
                                item, str(count)])
            return code, out.getvalue()

        for item, count, most in ((CARGO, 65, 64), ("minecraft:ender_pearl", 17, 16)):
            with self.subTest(item=item):
                code, out = main(intake, item, count)
                self.assertEqual(code, 2, out)
                self.assertIn(f"refused: --put: count is 1 to {most} for {item}, a stack of "
                              f"it holding that many, not {count}", out)
                self.assertEqual(handed, {})
        outside = (high[0] + 5, high[1], high[2])
        code, out = main(outside, CARGO, 1)
        self.assertEqual(code, 2, out)
        self.assertIn(f"refused: --put at {outside}: the cell lies in no box", out)
        self.assertEqual(handed, {})
        with mock.patch("heaton_voxel.nbt.world_is_open", return_value=True):
            code, out = main(intake, CARGO, 64)
        self.assertEqual(code, 2, out)
        self.assertIn("is open in Minecraft", out)
        self.assertEqual(handed, {})
        code, out = main(intake, CARGO, 64)
        self.assertEqual(code, 0, out)
        (put,) = [step for step in handed["steps"] if step["op"] == "put_abs"]
        self.assertEqual(put, {"op": "put_abs", "at": list(intake), "item": CARGO,
                               "count": 64, "slot": 0})

    def test_every_box_is_read_seeded_run_and_judged_in_one_dimension(self):
        """A save whose player stands in the nether, a hopper run laid there:
        with no ``--dimension`` every box is read, seeded, run and judged in
        the nether, the one a read of the save chooses, and ``--dimension``
        names the one for all of them alike. The fake harness stands for the
        test server: it opens the seed alone as its world and runs the test
        in the dimension the case's instance names -- the overworld where it
        names none (``TestData.CODEC``'s default, javap 26.3) -- making a
        dimension nothing was seeded into afresh, all air, so a test run
        anywhere but where the boxes were seeded finds every block entity
        they store missing. The summary's words held are this code's own."""
        directory, save = self.scene()
        save.create_chunks((-16, 0, -16), (47, 0, 47), dimension=NETHER)
        Builder(save, dimension=NETHER).stamp(RUN.circuit().to_schematic(DV), ORIGIN)
        save.save()
        path = os.path.join(directory, PLAYER_FILE)
        player = NBT.load(path)
        player.root["Dimension"] = TagString(NETHER)
        player.save()
        save = MinecraftSave.load(directory)
        self.assertEqual(save.dimension().name, NETHER)
        placed = RUN.circuit().turned(Frame(ORIGIN))
        low, high = placed.box()
        chest = placed.world_cell(HopperRun.CHEST)
        handed = {}

        def run(cases, version="26.4.1", *, seed=None, keep=False, **_):
            (case,) = cases
            handed["instance"] = case.instance()
            handed["files"] = sorted(os.path.relpath(os.path.join(root, name), seed)
                                     for root, _, names in os.walk(seed) for name in names)
            world = tempfile.mkdtemp(prefix="bench-test-world-")
            self.addCleanup(shutil.rmtree, world, ignore_errors=True)
            shutil.copytree(seed, world, dirs_exist_ok=True)
            shutil.copyfile(os.path.join(directory, "level.dat"),
                            os.path.join(world, "level.dat"))
            game = MinecraftSave.load(world)
            ran = handed["instance"].get("dimension", OVERWORLD)
            game.create_chunks(low, high, dimension=ran)
            result = game_result(game, [(low, high)], ran)
            return gh.HarnessRun(returncode=0, seconds=0.0, workdir="",
                                 results={case.id: [result]})

        def argv(*more):
            return [directory, "--seeded", "--box", *(str(v) for v in low),
                    *(str(v) for v in high), *more]

        with mock.patch.object(pm, "read_version", return_value=dict(VERSION)), \
                mock.patch.object(gh, "run", run), quiet() as out:
            code = bm.main(argv("--holds", *(str(v) for v in chest), CARGO, "0"))
        self.assertEqual(code, 0, out.getvalue())
        self.assertEqual(handed["instance"].get("dimension"), NETHER)
        self.assertEqual(handed["files"], [os.path.join(
            "dimensions", "minecraft", "the_nether", "region", "r.0.0.mca")])
        self.assertIn(f"seeded: 1 box in {NETHER},", out.getvalue())
        # Named, the overworld is read, seeded, run and judged alike: there
        # the box holds air, and the world stores nothing in it to find.
        with mock.patch.object(pm, "read_version", return_value=dict(VERSION)), \
                mock.patch.object(gh, "run", run), quiet() as out:
            code = bm.main(argv("--dimension", OVERWORLD))
        self.assertEqual(code, 0, out.getvalue())
        self.assertEqual(handed["instance"].get("dimension"), OVERWORLD)
        self.assertEqual(handed["files"], [os.path.join(
            "dimensions", "minecraft", "overworld", "region", "r.0.0.mca")])


class SeededStepTests(MachineSceneCase):
    """A seeded run's steps after its puts (``--then``): each in the order
    given, a read named among them taken of every box as the first reads
    are, the ticks they wait bounded with the rest; on the command line
    kept in order, the run judged by them, ``--expect`` and ``--same``
    held; and a malformed step, a read named twice or as the run's own, and
    an ``--expect`` or ``--same`` of a read not taken, each a parser error,
    nothing seeded."""

    BOXES = [((0, 64, 0), (2, 65, 3)), ((10, 64, 0), (11, 65, 1))]

    def test_the_steps_run_in_the_order_given_after_the_puts(self):
        then = [("use", (0, 65, 0)), ("wait", 2), ("read", "lit"), ("use", (10, 65, 1)),
                ("wait", 1), ("read", "mid")]
        steps = bm.seeded_steps(self.BOXES, puts=[((1, 65, 0), CARGO, 64, 0)], then=then,
                                wait=600)

        def reads(word):
            return ([("snapshot_abs", f"{word}_0"), ("snapshot_abs", f"{word}_1")]
                    + [("entities_abs", None)] * 2)

        self.assertEqual([(step["op"], step.get("name")) for step in steps], [
            ("force_abs", None), ("force_abs", None), ("player_abs", None),
            ("await_ticking", None), ("await_ticking", None), *reads("first"),
            ("put_abs", None), ("pull_abs", None), ("wait", None), *reads("lit"),
            ("pull_abs", None), ("wait", None), *reads("mid"), ("wait", None),
            *reads("last")])
        self.assertEqual([step for step in steps if step["op"] in ("pull_abs", "wait")], [
            {"op": "pull_abs", "at": [0, 65, 0]}, {"op": "wait", "ticks": 2},
            {"op": "pull_abs", "at": [10, 65, 1]}, {"op": "wait", "ticks": 1},
            {"op": "wait", "ticks": 600}])
        for word in ("lit", "mid"):
            for index, (low, high) in enumerate(self.BOXES):
                (shot,) = [step for step in steps if step.get("name") == f"{word}_{index}"]
                self.assertEqual((shot["from"], shot["to"]), (list(low), list(high)))
        self.assertEqual(bm.read_names(then), ("first", "lit", "mid", "last"))
        self.assertEqual(bm.read_names(), ("first", "last"))
        # With no steps the run is what it was.
        self.assertEqual(bm.seeded_steps(self.BOXES, wait=600, then=()),
                         bm.seeded_steps(self.BOXES, wait=600))
        for bad in ([("read", "first")], [("read", "lit"), ("read", "lit")],
                    [("read", "Lit")], [("jump", 1)], [("wait", -3)], [("wait", 0)],
                    [("wait", "x")], [("wait", 2.5)], [("wait", True)],
                    [("use", (1, 2))], [("use", "abc")], [("use", (1, 2, 3.0))],
                    [("use", (1, True, 3))]):
            with self.subTest(then=bad), self.assertRaises(NBTError):
                bm.seeded_steps(self.BOXES, then=bad)
        with self.assertRaisesRegex(NBTError, "a whole number of ticks, 1 or more"):
            bm.seeded_case(self.BOXES, then=[("wait", "x")])
        case = bm.seeded_case(self.BOXES, then=then, wait=600)
        self.assertEqual(case.steps, bm.seeded_steps(self.BOXES, then=then, wait=600))
        self.assertEqual(case.max_ticks, bm.AWAIT_TICKS * 2 + 600 + 3 + 200)

    def run_main(self, directory, low, high, *more, result=None):
        """``main --seeded`` over the box ``low..high`` of ``directory`` and
        ``more``, the harness a fake answering ``result``: ``(code, out,
        err, handed)``, ``handed`` the steps it was given, empty where it
        was not run."""
        handed = {}

        def run(cases, version="26.4.1", *, seed=None, keep=False, **_):
            (case,) = cases
            handed["steps"] = case.steps
            return gh.HarnessRun(returncode=0, seconds=0.0, workdir="",
                                 results={case.id: [result]})

        err = io.StringIO()
        with mock.patch.object(pm, "read_version", return_value=dict(VERSION)), \
                mock.patch.object(gh, "run", run), quiet() as out, \
                contextlib.redirect_stderr(err):
            try:
                code = bm.main([directory, "--seeded", "--box", *(str(v) for v in low),
                                *(str(v) for v in high), *(str(v) for v in more)])
            except SystemExit as stopped:
                code = stopped.code
        return code, out.getvalue(), err.getvalue(), handed

    def test_then_on_the_command_line_is_kept_in_order_and_judged_by(self):
        """``--then`` steps reach the driver in the order given; the result
        of a run that took them is judged by them, ``--expect`` and
        ``--same`` held, and vendored; an ``--expect`` that fails and a
        ``--same`` that differs are found, in this code's words, and
        nothing vendored."""
        directory, save = self.scene()
        placed = laid(save, RUN.circuit(), ORIGIN)
        save.save()
        low, high = placed.box()
        intake = placed.world_cell(HopperRun.INTAKE)
        chest = placed.world_cell(HopperRun.CHEST)
        then = [("use", intake), ("wait", 2), ("read", "lit")]
        result = with_reads(game_result(save, [placed.box()]), 1, then)
        files = tempfile.mkdtemp(prefix="bench-seeded-then-")
        self.addCleanup(shutil.rmtree, files, ignore_errors=True)
        vendor = os.path.join(files, "slices.json")
        steps = ["--then", "use", *intake, "--then", "wait", "2", "--then", "read", "lit"]
        held = bm._snapshot_cells(result["snapshots"]["lit_0"])[chest]
        code, out, err, handed = self.run_main(
            directory, low, high, *steps, "--expect", "lit", *chest, "minecraft:chest",
            "--same", "first", "lit", *low, *high, "--vendor", vendor, result=result)
        self.assertEqual(code, 0, out + err)
        self.assertEqual([step["op"] for step in handed["steps"]
                          if step["op"] in ("pull_abs", "wait", "snapshot_abs")], [
            "snapshot_abs", "pull_abs", "wait", "snapshot_abs", "wait", "snapshot_abs"])
        self.assertIn("1 box in minecraft:overworld, 1 file seeded, 0 puts, 3 steps after "
                      "them, a wait of 20 ticks", out)
        with open(vendor, encoding="utf-8") as handle:
            self.assertEqual(json.load(handle),
                             json.loads(json.dumps(bm.seeded_record(result))))
        os.unlink(vendor)
        changed = json.loads(json.dumps(result))
        corner = placed.world_cell(HopperRun.CORNER)
        was = bm._snapshot_cells(changed["snapshots"]["first_0"])[corner]
        with_cell(changed["snapshots"]["lit_0"], corner, "minecraft:air")
        code, out, err, handed = self.run_main(
            directory, low, high, *steps, "--expect", "lit", *chest, "minecraft:barrel",
            "--same", "first", "lit", *low, *high, "--vendor", vendor, result=changed)
        self.assertEqual(code, 1, out + err)
        self.assertIn(f"  found: {chest}: --expect asked minecraft:barrel in the read lit, "
                      f"and the game held {BlockState.parse(held)} there\n", out)
        self.assertIn(f"  found: the box {low}..{high} in the read lit is not as in the "
                      f"read first: {corner} {was} in first, minecraft:air in lit\n", out)
        self.assertFalse(os.path.exists(vendor))

    def test_a_time_step_sets_the_clock_where_it_stands_among_the_steps(self):
        """``("time", N)``, ``--then time N``: the protocol-1 step
        ``set_time`` that ``Bench.java`` already performs -- the test
        helper's ``setTime``, as a scenario's ``SetTime`` is performed --
        at its place among the other steps, 0 to 24000 taken and anything
        else refused, as a ``SetTime`` refuses it; a time is no tick, so the
        run's bound is what its waits make it."""
        then = [("use", (0, 65, 0)), ("time", 18000), ("wait", 40), ("read", "night"),
                ("time", 6000), ("wait", 40), ("read", "day")]
        steps = bm.seeded_steps(self.BOXES, then=then, wait=20)
        self.assertEqual([step for step in steps
                          if step["op"] in ("pull_abs", "set_time", "wait")], [
            {"op": "pull_abs", "at": [0, 65, 0]}, {"op": "set_time", "time": 18000},
            {"op": "wait", "ticks": 40}, {"op": "set_time", "time": 6000},
            {"op": "wait", "ticks": 40}, {"op": "wait", "ticks": 20}])
        self.assertEqual([step["name"] for step in steps if step["op"] == "snapshot_abs"],
                         [f"{word}_{index}" for word in ("first", "night", "day", "last")
                          for index in range(2)])
        self.assertEqual(bm.read_names(then), ("first", "night", "day", "last"))
        self.assertEqual(bm.seeded_case(self.BOXES, then=then, wait=20).max_ticks,
                         bm.AWAIT_TICKS * 2 + 20 + 80 + 200)
        for bad in (-1, 24001, 2.5, True, "6000", None):
            with self.subTest(time=bad), self.assertRaisesRegex(
                    NBTError, "a seeded run's time is a whole number of game ticks, 0 to "
                              "24000, not "):
                bm.seeded_steps(self.BOXES, then=[("time", bad)])
        parser = bm._parser()
        for clock in (0, 13000, 24000):
            with self.subTest(clock=clock):
                self.assertEqual(bm._then([["time", str(clock)]], parser), [("time", clock)])
                sc.SetTime(clock)
        for clock in (-1, 24001):
            with self.assertRaises(NBTError):
                sc.SetTime(clock)
        # The step is the driver's own, and protocol 1 performs it: no Java
        # changes for it.
        with open(os.path.join(_TOOLS, "gametest", "Bench.java"), encoding="utf-8") as handle:
            java = handle.read()
        self.assertRegex(java, r'case "set_time" -> \{\s*helper\.setTime\(step\.get\("time"\)'
                               r'\.getAsLong\(\)\);')

    def test_a_grow_step_random_ticks_a_box_beside_the_steps_after_it(self):
        """``("grow", (low, high, ticks, until))``, ``--then grow X0 Y0 Z0 X1
        Y1 Z1 TICKS [X Y Z BLOCK]``: the protocol-1 step
        ``random_tick_abs`` that ``Bench.java`` performs, at its place among
        the steps, its box taken either way round, its ``until`` a cell and
        a block's whole id or left out; the run's bound counts its ticks,
        since the run does not end while one runs; anything else refused,
        in this code's words."""
        stem = "minecraft:attached_pumpkin_stem"
        then = [("grow", ((2, 65, 3), (0, 64, 0), 40, None)), ("wait", 31),
                ("read", "grown"),
                ("grow", ((0, 64, 0), (0, 65, 0), 600, ((0, 65, 0), stem))),
                ("wait", 724)]
        steps = bm.seeded_steps(self.BOXES, then=then, wait=20)
        self.assertEqual([step for step in steps
                          if step["op"] in ("random_tick_abs", "wait")], [
            {"op": "random_tick_abs", "from": [0, 64, 0], "to": [2, 65, 3], "ticks": 40},
            {"op": "wait", "ticks": 31},
            {"op": "random_tick_abs", "from": [0, 64, 0], "to": [0, 65, 0], "ticks": 600,
             "until": {"at": [0, 65, 0], "block": stem}},
            {"op": "wait", "ticks": 724}, {"op": "wait", "ticks": 20}])
        named = [step.get("name") or step["op"] for step in steps]
        self.assertLess(named.index("first_1"), named.index("random_tick_abs"))
        self.assertLess(named.index("random_tick_abs"), named.index("grown_0"))
        self.assertEqual(bm.seeded_case(self.BOXES, then=then, wait=20).max_ticks,
                         bm.AWAIT_TICKS * 2 + 20 + 31 + 724 + 40 + 600 + 200)
        for bad, words in (
                ((0, 64, 0), "a seeded run's grow is (low, high, ticks, until), not "),
                (((0, 64), (1, 64, 1), 40, None), "a seeded run's grow is over a box"),
                (((0, 64, 0), (1, 64.0, 1), 40, None), "a seeded run's grow is over a box"),
                (((0, 64, 0), (1, 64, 1), 0, None),
                 "a seeded run's grow runs a whole number of ticks, 1 to 72000, not 0"),
                (((0, 64, 0), (1, 64, 1), 72001, None), "1 to 72000, not 72001"),
                (((0, 64, 0), (1, 64, 1), True, None), "1 to 72000, not True"),
                (((0, 64, 0), (1, 64, 1), 40, (0, 64, 0)),
                 "a seeded run's grow stops at a cell holding a block, (cell, block)"),
                (((0, 64, 0), (1, 64, 1), 40, ((0, 64, 0), "attached_pumpkin_stem")),
                 "by its whole id, as the driver compares it: not 'attached_pumpkin_stem'"),
                (((0, 64, 0), (1, 64, 1), 40, ((0, 64, 0), "minecraft:pumpkin_stem[age=7]")),
                 "not 'minecraft:pumpkin_stem[age=7]'"),
                (((0, 64, 0), (1, 64, 1), 40, ((0, 64, 0), "minecraft:no_such_block")),
                 "not 'minecraft:no_such_block'")):
            with self.subTest(grow=bad), self.assertRaises(NBTError) as caught:
                bm.seeded_steps(self.BOXES, then=[("grow", bad)])
            self.assertIn(words, str(caught.exception))
        parser = bm._parser()
        self.assertEqual(bm._then([["grow", "2", "65", "3", "0", "64", "0", "40"],
                                   ["grow", "0", "64", "0", "0", "65", "0", "600", "0",
                                    "65", "0", stem]], parser),
                         [("grow", ((0, 64, 0), (2, 65, 3), 40, None)),
                          ("grow", ((0, 64, 0), (0, 65, 0), 600, ((0, 65, 0), stem)))])
        # Read back from the words the farms' command writes them in.
        args = parser.parse_args([str(word) for word in bm._then_words(then)])
        self.assertEqual(bm._then(args.then, parser),
                         [("grow", ((0, 64, 0), (2, 65, 3), 40, None)), *then[1:]])
        # The step is the driver's own, and protocol 1 performs it.
        with open(os.path.join(_TOOLS, "gametest", "Bench.java"), encoding="utf-8") as handle:
            java = handle.read()
        self.assertIn('case "random_tick_abs" -> {', java)
        self.assertIn("random_tick_abs", gh.__doc__)

    def test_a_wait_of_one_tick_or_more_is_taken(self):
        """``--then wait N`` is taken from 1 tick on -- the slices' run waits
        a single tick for the bridge's ``mid`` read -- and refused at 0."""
        parser = bm._parser()
        for ticks in (1, 2, 600):
            with self.subTest(ticks=ticks):
                self.assertEqual(bm._then([["wait", str(ticks)]], parser),
                                 [("wait", ticks)])
        with contextlib.redirect_stderr(io.StringIO()) as err, \
                self.assertRaises(SystemExit):
            bm._then([["wait", "0"]], parser)
        self.assertIn("--then wait is 1 tick or more, not 0", err.getvalue())

    def test_holds_between_on_the_command_line_reaches_the_judge(self):
        """``--holds-between NAME X Y Z ITEM LOW HIGH``: taken and handed to
        :func:`bm.seeded_faults` as ``ranges``, ``any`` as None, beside the
        ``--holds-at`` counts and never among them; a read the run does not
        take a parser error, nothing seeded; a bound that is no whole number,
        a range whose high bound is below its low or whose low is below 0,
        an item the game lacks, a cell in no box, and one only in a
        ``--box-ends`` box refused, nothing seeded; and the flag goes with
        ``--seeded`` alone."""
        directory, save = self.scene()
        placed = laid(save, RUN.circuit(), ORIGIN)
        save.save()
        low, high = placed.box()
        box = [*low, *high]
        handed = {}

        def judged(*args, **kwargs):
            handed.update(kwargs)
            return ["held aside"]

        with mock.patch.object(bm, "seeded_faults", judged):
            code, out, err, steps = self.run_main(
                directory, low, high, "--then", "read", "lit",
                "--holds-between", "lit", *low, CARGO, "2", "4",
                "--holds-between", "last", *low, "any", "0", "0",
                "--holds-at", "lit", *low, CARGO, "3", result={})
        self.assertEqual(code, 1, out + err)
        self.assertIn("  found: held aside\n", out)
        self.assertNotEqual(steps, {})
        self.assertEqual(handed["ranges"], [("lit", tuple(low), CARGO, 2, 4),
                                            ("last", tuple(low), None, 0, 0)])
        self.assertEqual(handed["counts"], [("lit", tuple(low), CARGO, 3)])
        code, out, err, steps = self.run_main(
            directory, low, high, "--holds-between", "lit", *low, CARGO, "1", "2")
        self.assertEqual(code, 2, out + err)
        self.assertIn("error: --holds-between names the read 'lit', which the run does "
                      "not take: its reads are first, last\n", err)
        self.assertEqual(steps, {})
        outside = (high[0] + 5, high[1], high[2])
        for more, words in (
                (["first", *low, CARGO, "two", "4"],
                 "--holds-between's low count is a whole number, not 'two'"),
                (["first", *low, CARGO, "2", "1"],
                 "--holds-between: a range is LOW to HIGH, 0 or more and the high one "
                 "no lower than the low, not 2 to 1"),
                (["first", *low, CARGO, "-1", "1"],
                 "--holds-between: a range is LOW to HIGH, 0 or more and the high one "
                 "no lower than the low, not -1 to 1"),
                (["first", *outside, CARGO, "0", "1"],
                 f"--holds-between first at {outside}: the cell lies in no box")):
            with self.subTest(more=more):
                code, out, err, steps = self.run_main(directory, low, high,
                                                      "--holds-between", *more)
                self.assertEqual(code, 2, out + err)
                self.assertIn(f"refused: {words}", out)
                self.assertEqual(steps, {})
        code, out, err, steps = self.run_main(directory, low, high, "--holds-between",
                                              "first", *low, "minecraft:irn", "0", "1")
        self.assertEqual(code, 2, out + err)
        self.assertIn("refused: ", out)
        self.assertIn("minecraft:irn", out)
        self.assertEqual(steps, {})
        end = (low[0] - 4, low[1], low[2])
        code, out, err, steps = self.run_main(
            directory, low, high, "--box-ends", *end, *high, "--then", "read", "mid",
            "--holds-between", "mid", *end, CARGO, "0", "1")
        self.assertEqual(code, 2, out + err)
        self.assertIn(f"refused: --holds-between mid at {end}: the cell lies only in a "
                      f"--box-ends box, which the run reads only at first and last", out)
        self.assertEqual(steps, {})
        with quiet(), contextlib.redirect_stderr(io.StringIO()) as err, \
                self.assertRaises(SystemExit):
            bm.main([directory, "--box", *(str(v) for v in box), "--holds-between",
                     "first", *(str(v) for v in low), CARGO, "0", "1"])
        self.assertIn("--holds-between goes with --seeded", err.getvalue())

    def test_a_malformed_step_is_a_parser_error_and_nothing_is_seeded(self):
        directory, save = self.scene()
        placed = laid(save, RUN.circuit(), ORIGIN)
        save.save()
        low, high = placed.box()
        box = [*low, *high]
        for more, words in (
                (["--then", "jump", "1"],
                 "--then is 'use X Y Z', 'wait N', 'read NAME', 'time N', 'grow X0 Y0 "
                 "Z0 X1 Y1 Z1 TICKS [X Y Z BLOCK]', 'press X Y Z', 'drop X Y Z ITEM "
                 "COUNT', 'spawn X Y Z TYPE [NBT] [no-free-will]' or 'discard TYPE X0 "
                 "Y0 Z0 X1 Y1 Z1', not jump 1"),
                (["--then", "press", "1", "2"],
                 "--then press takes X Y Z, the button's cell, not press 1 2"),
                (["--then", "press", "a", "2", "3"],
                 "--then press takes X Y Z, three whole numbers, not press a 2 3"),
                (["--then", "grow", *low, *high],
                 f"--then grow takes X0 Y0 Z0 X1 Y1 Z1 TICKS [X Y Z BLOCK], the box, its "
                 f"ticks and the cell and block it stops at, not grow "
                 f"{' '.join(str(v) for v in (*low, *high))}"),
                (["--then", "grow", *low, *high, "forty"],
                 f"--then grow takes whole numbers for its box, its ticks and the cell it "
                 f"stops at, not grow {' '.join(str(v) for v in (*low, *high))} forty"),
                (["--then", "grow", *low, *high, "0"],
                 "--then grow: a seeded run's grow runs a whole number of ticks, 1 to "
                 "72000, not 0"),
                (["--then", "grow", *low, *high, "40", *low, "sugar_cane"],
                 "--then grow: a seeded run's grow stops at a block the game has, by its "
                 "whole id, as the driver compares it: not 'sugar_cane'"),
                (["--holds-at", "lit", *low, CARGO, "1"],
                 "--holds-at names the read 'lit', which the run does not take: its "
                 "reads are first, last"),
                (["--then", "time"],
                 "--then time takes N, the clock in game ticks, not time"),
                (["--then", "time", "dusk"],
                 "--then time takes N, a whole number of game ticks, not time dusk"),
                (["--then", "time", "24001"],
                 "--then time is 0 to 24000 game ticks, not 24001"),
                (["--then", "time", "-1"], "--then time is 0 to 24000 game ticks, not -1"),
                (["--then", "use", "1", "2"],
                 "--then use takes X Y Z, the lever's cell, not use 1 2"),
                (["--then", "use", "a", "2", "3"],
                 "--then use takes X Y Z, three whole numbers, not use a 2 3"),
                (["--then", "wait"], "--then wait takes N, a number of ticks, not wait"),
                (["--then", "wait", "x"],
                 "--then wait takes N, a whole number of ticks, not wait x"),
                (["--then", "wait", "0"], "--then wait is 1 tick or more, not 0"),
                (["--then", "read", "Lit"],
                 "--then read: a read's name is a letter, then letters, digits and "
                 "underscores, not 'Lit'"),
                (["--then", "read", "last"],
                 "--then read: first and last are the seeded run's own reads, taken "
                 "whatever the steps; name another, not 'last'"),
                (["--then", "read", "lit", "--then", "read", "lit"],
                 "--then read: the read 'lit' is named twice"),
                (["--expect", "lit", *low, "minecraft:stone"],
                 "--expect names the read 'lit', which the run does not take: its reads "
                 "are first, last"),
                (["--then", "read", "lit", "--same", "first", "out", *box],
                 "--same names the read 'out', which the run does not take: its reads "
                 "are first, lit, last"),
                (["--same", "first", "first", *box],
                 "--same compares two reads, not 'first' with itself")):
            with self.subTest(more=more):
                code, out, err, handed = self.run_main(directory, low, high, *more)
                self.assertEqual(code, 2, out + err)
                self.assertIn(f"error: {words}\n", err)
                self.assertEqual(handed, {})
        outside = (high[0] + 5, high[1], high[2])
        for more, words in (
                (["--then", "use", *outside], f"--then use at {outside}: the cell lies in "
                                              f"no box"),
                (["--then", "press", *outside], f"--then press at {outside}: the cell lies "
                                                f"in no box"),
                (["--expect", "first", *outside, "minecraft:stone"],
                 f"--expect first at {outside}: the cell lies in no box"),
                (["--same", "first", "last", *outside, *outside],
                 f"--same first last: the box {outside}..{outside} is none of the --box "
                 f"boxes"),
                (["--then", "grow", *low, *outside, "40"],
                 f"--then grow over {low}..{outside}: the box lies inside no one --box"),
                (["--then", "grow", *low, *high, "40", *outside, "minecraft:sugar_cane"],
                 f"--then grow until minecraft:sugar_cane at {outside}: the cell lies in "
                 f"no box"),
                (["--holds-at", "first", *outside, CARGO, "1"],
                 f"--holds-at first at {outside}: the cell lies in no box")):
            with self.subTest(more=more):
                code, out, err, handed = self.run_main(directory, low, high, *more)
                self.assertEqual(code, 2, out + err)
                self.assertIn(f"refused: {words}\n", out)
                self.assertEqual(handed, {})
        code, out, err, handed = self.run_main(directory, low, high, "--expect", "first",
                                               *low, "minecraft:stone[lit=true]")
        self.assertEqual(code, 2, out + err)
        self.assertIn("refused: minecraft:stone[lit=true] is not a state Minecraft", out)
        self.assertEqual(handed, {})
        for flag, more in (("--then", ["wait", "2"]), ("--expect", ["first", *low, "a"]),
                           ("--same", ["first", "last", *box]),
                           ("--holds-at", ["first", *low, CARGO, "1"])):
            with self.subTest(flag=flag), quiet(), \
                    contextlib.redirect_stderr(io.StringIO()) as err:
                with self.assertRaises(SystemExit):
                    bm.main([directory, "--box", *(str(v) for v in box), flag,
                             *(str(v) for v in more)])
                self.assertIn(f"{flag} goes with --seeded", err.getvalue())


# -- the seeded read-back the game ran -----------------------------------------

#: The seeded results the test server vendored (``bench_machine.py --seeded
#: --vendor``), every one judged here, and the one that holds a hopper run
#: and the frame-and-cart sample.
SEEDED_DIR = os.path.join(_ROOT, "fixtures", "machines", "seeded")
SEEDED_RESULT = os.path.join(SEEDED_DIR, "hopper_run.json")
#: Every file ``seeded/`` may hold, each judged by a class here:
#: ``hopper_run.json`` by :class:`SeededTests`, ``away.json``, the run of
#: the world ``bm.seeded_world(away=True)`` makes, by
#: :class:`SeededAwayTests`, ``slices.json``, the run of the world
#: ``bm.slices_world`` makes, by :class:`SeededSlicesTests`, and
#: ``machines.json``, the run of the world ``bm.machines_world`` makes, by
#: :class:`SeededMachinesTests`, ``clocks.json``, the run of the world
#: ``bm.clocks_world`` makes, by :class:`SeededClocksTests`, and
#: ``doors.json``, the run of the world ``bm.doors_world`` makes, by
#: :class:`SeededDoorsTests`, ``farms.json``, the run of the world
#: ``bm.farms_world`` makes, by :class:`SeededFarmsTests`, and
#: ``flyers.json``, the run of the world ``bm.flyers_world`` makes, by
#: :class:`SeededFlyersTests`, ``passages.json``, the run of the world
#: ``bm.passages_world`` makes, by :class:`SeededPassagesTests`, and
#: ``memories.json``, the run of the world ``bm.memories_world`` makes, by
#: ``tests/test_group6_runs.py``'s ``SeededTests``, ``lifts.json``, the
#: run of the world ``bm.lifts_world`` makes, by
#: ``tests/test_group7_runs.py``'s ``SeededTests``, ``shows.json``, the
#: run of the world ``bm.shows_world`` makes, by
#: ``tests/test_group8_runs.py``'s ``SeededTests``, ``harvests.json``,
#: the run of the world ``bm.harvests_world`` makes, by
#: ``tests/test_group9_runs.py``'s ``SeededHarvestsTests``, ``stalls.json``,
#: the run of the world ``bm.stalls_world`` makes, by
#: ``tests/test_group10_runs.py``'s ``SeededStallsTests``, and
#: ``cargo.json``, the run of the world ``bm.cargo_world`` makes, by
#: ``tests/test_group11_runs.py``'s ``SeededCargoTests``, and
#: ``streams.json``, the run of the world ``bm.streams_world`` makes, by
#: ``tests/test_group12_runs.py``'s ``SeededStreamsTests``, which compares
#: it whole only through :func:`without_minted_uuids` and asks nothing else
#: of a minted UUID, and by :class:`StreamsUuidTests` here, and
#: ``floods.json`` (``bm.FLOODS_VENDOR``), the run of the world
#: ``bm.floods_world`` makes, by ``tests/test_group13_runs.py``'s
#: ``SeededFloodsTests``, which compares it whole only through its
#: ``masked`` helper, and ``herds.json`` (``bm.HERDS_VENDOR``), the run of
#: the world ``bm.herds_world`` makes, by ``tests/test_group14_runs.py``'s
#: ``SeededHerdsTests``, which compares it whole only through its ``masked``
#: helper, and ``grove.json`` (``bm.GROVE_VENDOR``), the run of the world
#: ``bm.grove_world`` makes, by ``tests/test_group15_runs.py``'s
#: ``SeededGroveTests``, which never compares it whole: a birch's height, its
#: leaves and the tick it grew at are the level's random,
#: ``dungeon.json`` (``bm.DUNGEON_VENDOR``), the run of the world
#: ``bm.dungeon_world`` makes, by ``tests/test_group16_runs.py``'s
#: ``SeededDungeonTests``, which never compares it whole: each zombie's
#: UUID, where it stands and the flesh it leaves are chance,
#: ``foundry.json`` (``bm.FOUNDRY_VENDOR``), the run of the world
#: ``bm.foundry_world`` makes, by ``tests/test_group17_runs.py``'s
#: ``SeededFoundryTests``, which never compares it whole: when a golem is
#: summoned, what each drops and where the villagers stand are chance, and
#: ``alu.json`` (``bm.ALU_VENDOR``), the run of the world ``bm.alu_world``
#: makes, by ``tests/test_group18_seeded.py``'s ``VendoredAluTests``, whose
#: every lamp, lever and comparator is a settled one.
SEEDED_FILES = (os.path.basename(SEEDED_RESULT), os.path.basename(bm.AWAY_VENDOR),
                os.path.basename(bm.SLICES_VENDOR), os.path.basename(bm.MACHINES_VENDOR),
                os.path.basename(bm.CLOCKS_VENDOR), os.path.basename(bm.DOORS_VENDOR),
                os.path.basename(bm.FARMS_VENDOR), os.path.basename(bm.FLYERS_VENDOR),
                os.path.basename(bm.PASSAGES_VENDOR),
                os.path.basename(bm.MEMORIES_VENDOR),
                os.path.basename(bm.LIFTS_VENDOR),
                os.path.basename(bm.SHOWS_VENDOR),
                os.path.basename(bm.HARVESTS_VENDOR),
                os.path.basename(bm.STALLS_VENDOR),
                os.path.basename(bm.CARGO_VENDOR),
                os.path.basename(bm.STREAMS_VENDOR),
                os.path.basename(bm.FLOODS_VENDOR),
                os.path.basename(bm.HERDS_VENDOR),
                os.path.basename(bm.GROVE_VENDOR),
                os.path.basename(bm.DUNGEON_VENDOR),
                os.path.basename(bm.FOUNDRY_VENDOR),
                os.path.basename(bm.ALU_VENDOR))
#: What a chunk stores of a block entity beside what the block entity saves
#: of itself, which is all the driver's snapshot holds of one
#: (``saveWithoutMetadata``): its id and cell, which
#: ``BlockEntity.saveWithFullMetadata`` adds, and the ``keepPacked``
#: ``LevelChunk.getBlockEntityNbtForSaving`` adds after it (javap, 26.3).
_CHUNK_KEYS = ("id", "x", "y", "z", "keepPacked")
#: The run of the world stood away from rest (``bm.AWAY_VENDOR``).
AWAY_RESULT = os.path.join(_ROOT, *bm.AWAY_VENDOR.split("/"))
#: The keys of the cart, stood :data:`bm.AWAY_LIFT` up and off the ground,
#: whose values the game's last entity read holds otherwise than a writer
#: writes a cart at rest: none. None was predicted, with which play-state
#: keys a landing might keep left open -- a ``Rotation`` the fall set, a
#: ``Motion`` y of -0.0 -- and the seeded run vendored as
#: ``fixtures/machines/seeded/away.json`` (2026-11-29) showed none: the cart
#: came to rest on its cell's floor as the writer's own bytes.
AWAY_CART_KEPT = frozenset()
#: The seeded world ``bm.seeded_world`` makes, once a process for each
#: ``away``: ``{away: (listing, given)}``, the directories and files it
#: wrote (:func:`_listing`) and what the call gave.
_SEEDED: dict = {}


def _seeded_made(away) -> tuple:
    """``(listing, given)``: the seeded world ``bm.seeded_world(away=away)``
    makes, made once a process (:data:`_SEEDED`)."""
    if away not in _SEEDED:
        made = tempfile.mkdtemp(prefix="bench-seeded-made-")
        try:
            world = os.path.join(made, "world")
            given = bm.seeded_world(world, away=away)
            _SEEDED[away] = (_listing(world), given)
        finally:
            shutil.rmtree(made, ignore_errors=True)
    return _SEEDED[away]


def seeded_copy(directory, *, away=False) -> tuple:
    """The seeded world, as ``bm.seeded_world(away=away)`` makes it, written
    into ``directory``, and what that call gave. The world is made once a
    process for each ``away`` and its files written out afresh for every
    caller, so a caller that changes its copy changes no other."""
    (folders, files), given = _seeded_made(away)
    for folder in folders:
        os.makedirs(os.path.join(directory, folder), exist_ok=True)
    for relative, data in files:
        with open(os.path.join(directory, relative), "wb") as handle:
            handle.write(data)
    return given


#: The streams' seeded run (``bm.STREAMS_VENDOR``), vendored by G-6.
STREAMS_RESULT = os.path.join(_ROOT, *bm.STREAMS_VENDOR.split("/"))
#: How many drops the streams' seeded run makes (``--then drop``), each one
#: ``spawn_abs`` of one item entity: one into the inlet of each of its two
#: streams and two lifts.
STREAMS_DROPS = 4
#: What :func:`without_minted_uuids` writes in place of each UUID a drop's
#: ``spawn_abs`` event names.
MINTED = "<minted>"
#: A UUID as the driver writes one into an event.
_UUID_TEXT = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")


def without_minted_uuids(result) -> dict:
    """``result``, a seeded run's record, with each UUID its ``spawn_abs``
    events name written as :data:`MINTED`, each list keeping its length, and
    nothing else changed; ``result`` itself is left as it is.

    The game mints a drop's item entity a new UUID every run, so a second
    vendoring of ``fixtures/machines/seeded/streams.json`` writes other bytes
    in those four lists and nowhere else (the two G-5 development records of
    2026-12-20, equal once the four were masked). Every test that holds that
    record holds it through this. The count is kept, never blanked: a drop
    whose event names no UUID made no item, and the bench finds it so."""
    masked = json.loads(json.dumps(result))
    for event in masked.get("events", ()):
        if event.get("op") == "spawn_abs" and "uuids" in event:
            event["uuids"] = [MINTED] * len(event["uuids"])
    return masked


class StreamsUuidTests(unittest.TestCase):
    """The mask the streams' seeded record is held through, and what the
    record, once vendored, says of the UUIDs in it."""

    @staticmethod
    def record(*uuids, read="minecraft:iron_ingot") -> dict:
        events = [{"op": "force_abs", "chunks": [[-31, 0]]}]
        for at, uuid in zip(((-480, 77, 6), (-466, 79, 14), (-490, 74, 30),
                             (-475, 74, 30)), uuids):
            events.append({"at": list(at), "finalize": False, "free_will": True,
                           "op": "spawn_abs", "type": "minecraft:item",
                           "uuids": [uuid]})
        events.append({"op": "entities_abs", "entities": [], "read": read})
        return {"dimension": OVERWORLD, "events": events, "id": "streams",
                "snapshots": {}}

    def test_two_records_differing_only_in_minted_uuids_mask_alike(self):
        one = self.record("8fc90f95-e66e-4221-b6f6-738c64a16070",
                          "d654a246-e47d-4915-a762-83b423eb2b5f")
        two = self.record("927eb7ce-3646-4147-9e09-cf260c153a2b",
                          "a7cd085e-7a89-4692-b33f-8234e37261d0")
        self.assertNotEqual(one, two)
        self.assertEqual(without_minted_uuids(one), without_minted_uuids(two))

    def test_the_mask_moves_nothing_but_the_uuids_and_leaves_its_argument(self):
        one = self.record("8fc90f95-e66e-4221-b6f6-738c64a16070")
        kept = json.loads(json.dumps(one))
        masked = without_minted_uuids(one)
        self.assertEqual(one, kept)
        self.assertEqual(masked["events"][1]["uuids"], [MINTED])
        masked["events"][1]["uuids"] = kept["events"][1]["uuids"]
        self.assertEqual(masked, kept)
        other = self.record("8fc90f95-e66e-4221-b6f6-738c64a16070",
                            read="minecraft:gold_ingot")
        self.assertNotEqual(without_minted_uuids(other), without_minted_uuids(one))

    def test_a_drop_that_made_no_item_stays_one_that_made_none(self):
        one = self.record("8fc90f95-e66e-4221-b6f6-738c64a16070")
        one["events"][1]["uuids"] = []
        self.assertEqual(without_minted_uuids(one)["events"][1]["uuids"], [])
        two = self.record("8fc90f95-e66e-4221-b6f6-738c64a16070")
        self.assertNotEqual(without_minted_uuids(one), without_minted_uuids(two))

    def test_the_vendored_record_mints_one_uuid_a_drop_and_names_none_elsewhere(self):
        """The vendored record: its four drops each made one item, of its
        own UUID, and no other text of the record names a UUID, so its
        masked form is all a second vendoring could match. A record gone
        missing fails here by name, never skips."""
        if not os.path.exists(STREAMS_RESULT):
            self.fail(f"{bm.STREAMS_VENDOR} is not there: the streams' seeded "
                      f"run has not been vendored (python tools/bench_machine.py "
                      f"--make-streams DIR, then the --seeded command it prints)")
        with open(STREAMS_RESULT, encoding="utf-8") as handle:
            result = json.load(handle)
        drops = [event for event in result["events"] if event["op"] == "spawn_abs"]
        self.assertEqual(len(drops), STREAMS_DROPS)
        self.assertEqual([len(event["uuids"]) for event in drops], [1] * STREAMS_DROPS)
        minted = [event["uuids"][0] for event in drops]
        self.assertEqual(len(set(minted)), STREAMS_DROPS)
        for uuid in minted:
            self.assertRegex(uuid, _UUID_TEXT.pattern)
        masked = json.dumps(without_minted_uuids(result))
        self.assertEqual(_UUID_TEXT.findall(masked), [])
        self.assertNotIn("UUID", masked)


class SeededTests(MachineSceneCase):
    """The seeded read-back the game ran, judged again. A world this library
    wrote -- a hopper run and the frame-and-cart sample, each written by
    ``Builder.machine`` into a copy of the 26.4 fixture -- was seeded into
    the game's test server and run in place: its chunks awaited until they
    ticked, a snapshot and an entity read of each machine's box, a stack of
    64 iron ingots put into the run's intake as a player puts one, a wait,
    and a snapshot and an entity read again; the result, less its timings,
    is ``fixtures/machines/seeded/hopper_run.json``.

    The oracle is that result, the game's own answer. The world is made
    again here as the run made it, by the function the run's world was
    made by (``bm.seeded_world``, :func:`seeded_copy`), its entities given
    fresh identities by the paste as they were then, so what the writer
    stores now is held to what the game held of it then: the judge the run
    was held by finds nothing in it again; every block entity and entity
    the writer stores is the game's own text of it, byte for byte, but for
    the identity a paste mints and what the put carried; every entity the
    game ticked reads as the occupant written; and the world storing what
    the game held -- its block entities, its entities -- stands as written
    and reads back as the circuits written. The digests compared are this
    library's own, of a read and of the rule it was written from; no text
    of this library is held as the game's."""

    @classmethod
    def setUpClass(cls):
        with open(SEEDED_RESULT, encoding="utf-8") as handle:
            cls.text = handle.read()
        # One world a class, made once: every test but one only reads it,
        # and that one changes a copy of it.
        cls.directory = tempfile.mkdtemp(prefix="bench-seeded-world-")
        cls.addClassCleanup(shutil.rmtree, cls.directory, ignore_errors=True)
        cls.run_placed, cls.pair_placed, cls.results, cls.finished = \
            seeded_copy(cls.directory)
        cls.save = MinecraftSave.load(cls.directory)
        cls.placed = (cls.run_placed, cls.pair_placed)
        cls.boxes = [placed.box() for placed in cls.placed]
        cls.intake = cls.run_placed.world_cell(HopperRun.INTAKE)
        cls.chest = cls.run_placed.world_cell(HopperRun.CHEST)
        # What the run asked of its last snapshot: every ingot put in the
        # chest, and none left behind in a hopper.
        cls.holds = [(cls.chest, CARGO, bm.SEEDED_PUT)] + [
            (cls.run_placed.world_cell(h), CARGO, 0) for h in HopperRun.HOPPERS]

    def setUp(self):
        self.result = json.loads(self.text)

    def entity_reads(self) -> list:
        """The result's entity reads: one of each box in box order, then
        one of each again after every tick of the run."""
        return [event for event in self.result["events"] if event["op"] == "entities_abs"]

    def test_the_vendored_result_is_the_seeded_run_of_the_two_machines(self):
        """The result is what the bench vendors of a seeded run of the two
        boxes and that put, and nothing else under ``seeded/`` goes
        unjudged but what a class here judges once it is vendored
        (:data:`SEEDED_FILES`): the run's id and dimension, no timing kept and no corner
        the test server drew for itself; each event the driver recorded the
        step the bench handed it, in order, holding what that step asked --
        the snapshots and the wait record none, and how long the wait was is
        a timing -- the put done into the intake; a first and a last
        snapshot of each box, the whole box, each holding every cell as
        written and air where a machine writes none. The world made again
        is the one that was seeded: the run written at ``run``, the sample
        static, and nothing ``finish()`` found."""
        found = sorted(name for name in os.listdir(SEEDED_DIR) if name.endswith(".json"))
        self.assertIn(os.path.basename(SEEDED_RESULT), found)
        self.assertLessEqual(set(found), set(SEEDED_FILES))
        self.assertEqual((self.result["id"], self.result["dimension"]),
                         (bm.SEEDED_ID, OVERWORLD))
        self.assertEqual(bm.seeded_record(self.result), self.result)
        steps = [step for step in bm.seeded_steps(
            self.boxes, puts=[(self.intake, CARGO, bm.SEEDED_PUT, 0)])
            if step["op"] not in ("snapshot_abs", "wait")]
        events = self.result["events"]
        self.assertEqual([event["op"] for event in events], [step["op"] for step in steps])
        for event, step in zip(events, steps):
            with self.subTest(event=event["op"]):
                for key in sorted(set(event) & set(step)):
                    self.assertEqual(event[key], step[key], key)
        forced = [event["chunks"] for event in events if event["op"] == "force_abs"]
        self.assertEqual(forced, [[list(chunk) for chunk in bm._chunks(low, high)]
                                  for low, high in self.boxes])
        (put,) = [event for event in events if event["op"] == "put_abs"]
        self.assertIs(put["done"], True)
        self.assertEqual(sorted(self.result["snapshots"]),
                         sorted(f"{word}_{index}" for index in range(len(self.boxes))
                                for word in ("first", "last")))
        for index, placed in enumerate(self.placed):
            low, high = self.boxes[index]
            written = placed.world_cells()
            for word in ("first", "last"):
                with self.subTest(box=index, snapshot=word):
                    shot = self.result["snapshots"][f"{word}_{index}"]
                    self.assertEqual((shot["from"], shot["to"]), (list(low), list(high)))
                    self.assertEqual(len(shot["cells"]), (high[0] - low[0] + 1)
                                     * (high[1] - low[1] + 1) * (high[2] - low[2] + 1))
                    held = bm._snapshot_cells(shot)
                    self.assertLessEqual(set(written), set(held))
                    for cell, text in sorted(held.items()):
                        want = written.get(cell, BlockState.parse("minecraft:air"))
                        self.assertEqual(BlockState.parse(text).canonical(),
                                         want.canonical(), cell)
        self.assertEqual([result.proof.level for result in self.results], ["run", "static"])
        self.assertEqual((list(self.finished.unsupported), list(self.finished.machines)),
                         ([], []))

    def test_seeded_faults_finds_nothing_in_the_vendored_result_again(self):
        """The judge the run was held by finds nothing in the game's result
        over the world made again: every block entity the writer stores
        typed-equal to the game's first snapshot, taken before the put;
        every entity it stores found by id in its cell, reading equal, in
        the game's first entity read and in its last; nothing extra; and all
        64 ingots in the chest in the last snapshot, none left in a hopper.
        Asked for none in the chest, the same judge finds the 64 the game
        holds there, in words this code's own."""
        self.assertEqual(bm.seeded_faults(self.result, self.save, self.boxes,
                                          holds=self.holds, dimension=OVERWORLD), [])
        self.assertEqual(bm.seeded_faults(self.result, self.save, self.boxes,
                                          holds=[(self.chest, CARGO, 0)],
                                          dimension=OVERWORLD), [
            f"{self.chest}: 0 {CARGO} was asked, and the game's last snapshot holds "
            f"{bm.SEEDED_PUT}"])

    def test_what_the_writer_stores_is_the_games_own_text_of_it(self):
        """What the writer stores is the game's own text of it, byte for
        byte, but for what is no writer's to say. Each block entity stored in
        a box, less the keys a chunk adds (:data:`_CHUNK_KEYS`), is the
        game's text of it in the first snapshot, taken before the put, and
        in the last, after every tick of the run -- the chest's less the
        ``Items`` the put carried into it; and each entity stored in a box,
        less the ``UUID`` a paste mints afresh, is the game's text of it in
        the first entity read and in the last. So the cart, written where a
        cart off rails comes to rest (``Occupant.placement``: the middle of
        its cell's floor, on the ground, still), stands where every tick of
        the run left it, and each hopper, written at ``TransferCooldown`` 0,
        holds the 0 the game keeps in an idle hopper, after the 64 ingots as
        before them; a cart written a rail's height up, or off the ground, or
        a game that comes to rewrite what it keeps, shows here as a
        difference to look at. ``seeded_faults`` and ``Occupant.read`` read a
        cart's motion and footing, and where in its cell it stands, as play,
        and a frame's stored ``Rotation`` as its ``Facing`` says, so no
        reading but this holds those bytes to the game. Each text of the game
        reads back to itself, so what is compared is the game's own bytes;
        what is held to them is the writer's."""
        dim = self.save.dimension(OVERWORLD)
        reads = self.entity_reads()
        compared = {"block entities": 0, "entities": 0}
        for index, (low, high) in enumerate(self.boxes):
            stored = {}
            for chunk in bm._chunks(low, high):
                placed, unplaced = bm._stored_block_entities(dim, chunk, low, high)
                self.assertEqual(unplaced, [])
                stored.update(placed)
            for word in ("first", "last"):
                texts = self.result["snapshots"][f"{word}_{index}"]["block_entities"]
                self.assertEqual(sorted(texts), sorted(
                    ",".join(str(c) for c in cell) for cell in stored))
                for cell, tag in sorted(stored.items()):
                    with self.subTest(snapshot=f"{word}_{index}", cell=cell):
                        game = texts[",".join(str(c) for c in cell)]
                        self.assertEqual(to_snbt(parse_snbt(game)), game)
                        # The put's ingots, in the chest after it, are play.
                        left_out = _CHUNK_KEYS
                        if word == "last" and cell == self.chest:
                            left_out += ("Items",)
                            game = to_snbt(TagCompound(
                                (key, value) for key, value in parse_snbt(game).items()
                                if key != "Items"))
                        self.assertEqual(to_snbt(TagCompound(
                            (key, value) for key, value in tag.items()
                            if key not in left_out)), game)
                        compared["block entities"] += 1
            standing = []
            for chunk in bm._chunks(low, high):
                version, found, unread = bm._stored_entities(dim, chunk, low, high)
                self.assertIsNone(unread)
                self.assertEqual(version, DV)
                standing += [to_snbt(TagCompound(
                    (key, value) for key, value in tag.items() if key != "UUID"))
                    for _, tag in found]
            for word, event in (("first", reads[index]),
                                ("last", reads[len(self.boxes) + index])):
                with self.subTest(read=f"{word}_{index}"):
                    game = []
                    for entry in event["entities"]:
                        self.assertEqual(to_snbt(parse_snbt(entry["nbt"])), entry["nbt"])
                        game.append(to_snbt(TagCompound(
                            (key, value) for key, value in parse_snbt(entry["nbt"]).items()
                            if key != "UUID")))
                    self.assertEqual(sorted(standing), sorted(game))
                    compared["entities"] += len(game)
        # Six block entities, the run's five hoppers and its chest, in both
        # snapshots; the frame and the cart in both entity reads.
        self.assertEqual(compared, {"block entities": 12, "entities": 4})

    def test_every_entity_the_game_ticked_reads_as_the_occupant_written(self):
        """Every entity of the game's two entity reads -- the first once the
        chunks ticked, the last after every tick of the run -- read by
        ``Occupant.read`` at the game's DataVersion is the occupant the
        circuit wrote in its cell, typed, under the id the game saved: the
        frame hung on the block to its south, its ingot turned 3, and the
        hopper minecart holding 64 ingots; one a cell, and in each read
        every occupant of its box."""
        written = {**self.run_placed.world_entities(), **self.pair_placed.world_entities()}
        reads = self.entity_reads()
        self.assertEqual(len(reads), 2 * len(self.boxes))
        compared = 0
        for index, event in enumerate(reads):
            low, high = self.boxes[index % len(self.boxes)]
            found = {}
            for entry in event["entities"]:
                placed = Occupant.read(parse_snbt(entry["nbt"]), DV)
                with self.subTest(read=index, entity=entry["id"], cell=placed.cell):
                    self.assertNotIn(placed.cell, found)
                    self.assertFalse(placed.occupant.raw)
                    self.assertEqual(placed.occupant.kind, entry["id"])
                    found[placed.cell] = placed.occupant
                    compared += 1
            self.assertEqual(found, {cell: occupant for cell, occupant in written.items()
                                     if bm._inside(cell, low, high)})
        self.assertEqual(compared, 2 * len(written))
        self.assertEqual(len(written), 2)

    def test_the_world_holding_what_the_game_held_stands_and_reads_as_written(self):
        """The world made again, its stored block entities then replaced by
        the game's first snapshot's -- before the put, since after it the
        chest holds the 64 put there -- and its entities by the game's last
        entity read, every identity the game's: saved, it stores the game's
        own text of each, and each machine stands as written,
        ``verify(at_rest=True)`` finding nothing, and reads back through
        ``Circuit.read`` as the circuit written, every cell, block entity
        and entity where the frame put it and the pin its rule's. The chest
        as the game's last snapshot holds it, the 64 ingots put there, is
        no longer the rule's chest at rest, in words this code's own."""
        directory = tempfile.mkdtemp(prefix="bench-seeded-held-")
        self.addCleanup(shutil.rmtree, directory, ignore_errors=True)
        shutil.copytree(self.directory, directory, dirs_exist_ok=True)
        save = MinecraftSave.load(directory)
        self.hold_as_the_game_held(save)
        save.save()
        save = MinecraftSave.load(directory)
        dim = save.dimension(OVERWORLD)
        last = self.entity_reads()[len(self.boxes):]
        for index, (low, high) in enumerate(self.boxes):
            texts = self.result["snapshots"][f"first_{index}"]["block_entities"]
            stored = {}
            for chunk in bm._chunks(low, high):
                placed, unplaced = bm._stored_block_entities(dim, chunk, low, high)
                self.assertEqual(unplaced, [])
                stored.update(placed)
            self.assertEqual(sorted(stored), sorted(
                tuple(int(c) for c in key.split(",")) for key in texts))
            for cell, tag in sorted(stored.items()):
                self.assertEqual(to_snbt(TagCompound(
                    (key, value) for key, value in tag.items() if key not in _CHUNK_KEYS)),
                    to_snbt(parse_snbt(texts[",".join(str(c) for c in cell)])), cell)
            standing = []
            for chunk in bm._chunks(low, high):
                version, found, unread = bm._stored_entities(dim, chunk, low, high)
                self.assertIsNone(unread)
                self.assertEqual(version, DV)
                standing += [to_snbt(tag) for _, tag in found]
            self.assertEqual(sorted(standing), sorted(
                to_snbt(parse_snbt(entry["nbt"])) for entry in last[index]["entities"]))
        self.assertEqual(sum(len(event["entities"]) for event in last), 2)
        for placed in self.placed:
            with self.subTest(machine=placed.name):
                self.assertEqual(placed.verify(save, at_rest=True, dimension=OVERWORLD), [])
                read = Circuit.read(save, *placed.box(), frame=placed.frame,
                                    dimension=OVERWORLD)
                self.assertEqual(read.frame, placed.frame)
                self.assertEqual(read.world_cells(), placed.world_cells())
                self.assertEqual(read.world_block_entities(), placed.world_block_entities())
                self.assertEqual(read.world_entities(), placed.world_entities())
                # The pin a verdict is keyed by, the same placed or unplaced.
                self.assertEqual(read.layout_digest(), placed.unplaced().layout_digest())
                self.assertEqual(read.placed_digest(), placed.placed_digest())
        # The chest after the put: what was put there is play, never the
        # rule's empty chest at rest.
        after = self.result["snapshots"]["last_0"]["block_entities"]
        stored = dim.chunk(self.chest[0] >> 4, self.chest[2] >> 4).data["block_entities"]
        (at,) = [k for k, entry in enumerate(stored)
                 if (int(entry["x"]), int(entry["y"]), int(entry["z"])) == self.chest]
        chunk_keys = [(key, stored[at][key]) for key in _CHUNK_KEYS if key in stored[at]]
        stored[at] = TagCompound([*parse_snbt(after[",".join(str(c) for c in self.chest)])
                                  .items(), *chunk_keys])
        self.assertEqual(self.run_placed.verify(save, at_rest=True, dimension=OVERWORLD), [
            f"{self.chest}: its minecraft:chest holds {Stack(CARGO, bm.SEEDED_PUT).describe()} "
            f"in slot 0, where the rule has empty"])

    def hold_as_the_game_held(self, save) -> None:
        """``save`` changed in memory to store what the game held of each
        box: every block entity stored in a box replaced by the game's first
        snapshot's text of it under the keys a chunk adds
        (:data:`_CHUNK_KEYS`, kept as stored), the game holding one of the
        block's type at every cell the world stores one and nowhere else;
        and every entity stored in a box by those of the game's last entity
        read of it, each stored in the entity chunk its ``Pos`` falls in."""
        dim = save.dimension(OVERWORLD)
        last = self.entity_reads()[len(self.boxes):]
        for index, (low, high) in enumerate(self.boxes):
            shot = self.result["snapshots"][f"first_{index}"]
            states = bm._snapshot_cells(shot)
            texts = dict(shot["block_entities"])
            for chunk in bm._chunks(low, high):
                stored = dim.chunk(*chunk).data.get("block_entities") or []
                for at, entry in enumerate(stored):
                    cell = (int(entry["x"]), int(entry["y"]), int(entry["z"]))
                    if not bm._inside(cell, low, high):
                        continue
                    text = texts.pop(",".join(str(c) for c in cell), None)
                    self.assertIsNotNone(text, f"{cell}: the game holds no block entity")
                    self.assertEqual(kind_of(BlockState.parse(states[cell]).name),
                                     str(entry["id"]), cell)
                    stored[at] = TagCompound(
                        [*((key, value) for key, value in parse_snbt(text).items()
                           if key not in _CHUNK_KEYS),
                         *((key, entry[key]) for key in _CHUNK_KEYS if key in entry)])
            self.assertEqual(texts, {}, "the game holds a block entity the world does not store")
            game = [parse_snbt(entry["nbt"]) for entry in last[index]["entities"]]
            for chunk in bm._chunks(low, high):
                here = [tag for tag in game
                        if (bm._floor_of(tag)[0] >> 4, bm._floor_of(tag)[2] >> 4) == chunk]
                storage = dim.entity_chunk(*chunk)
                if storage is None:
                    self.assertEqual(here, [], f"chunk {chunk} stores no entity")
                    continue
                listed = storage.data["Entities"]
                listed[:] = [tag for tag in listed
                             if not bm._inside(bm._floor_of(tag), low, high)] + here



class SeededAwayTests(MachineSceneCase):
    """The seeded run of entities stood away from rest, judged again. The
    world ``bm.seeded_world(away=True)`` makes -- the hopper run and the
    frame-and-cart sample written by ``Builder.machine``, then the sample's
    frame stood at its cell's center with its yaw turned a quarter and its
    cart lifted ``AWAY_LIFT`` within its cell and off the ground
    (``bm.stand_away``) -- was seeded into the game's test server and the
    sample's box read, waited on ``AWAY_WAIT`` ticks, and read again; the
    result, less its timings, is ``fixtures/machines/seeded/away.json``.

    The oracle is that result, the game's own answer to what it makes of an
    occupant stored otherwise than at rest, which ``Occupant.read`` reads as
    play: the frame, rewritten from its ``Facing`` and its cell as the game
    loads it, is in the first entity read byte for byte what a writer
    writes; and the cart, which had not yet fallen at the first read, by the
    last stands on its cell's floor, every key as a writer writes a cart at
    rest but those of :data:`AWAY_CART_KEPT`. The world is made again here
    by the function the run's world was made by, its entities given fresh
    identities by the paste, so each comparison holds the game's text with
    the game's own ``UUID``."""

    FRAME = "minecraft:item_frame"
    CART = "minecraft:hopper_minecart"

    @classmethod
    def setUpClass(cls):
        with open(AWAY_RESULT, encoding="utf-8") as handle:
            cls.text = handle.read()
        cls.directory = tempfile.mkdtemp(prefix="bench-seeded-away-")
        cls.addClassCleanup(shutil.rmtree, cls.directory, ignore_errors=True)
        cls.run_placed, cls.pair_placed, _, _, cls.moved = seeded_copy(
            cls.directory, away=True)
        cls.save = MinecraftSave.load(cls.directory)
        cls.box = cls.pair_placed.box()
        cls.written = cls.pair_placed.world_entities()
        cls.frame = cls.pair_placed.world_cell((0, 0, 0))
        cls.cart = cls.pair_placed.world_cell((1, 0, 0))

    def setUp(self):
        self.result = json.loads(self.text)

    def reads(self) -> tuple:
        """The result's two entity reads of the box: the first once its
        chunk ticked, the last ``AWAY_WAIT`` ticks on."""
        first, last = [event for event in self.result["events"]
                       if event["op"] == "entities_abs"]
        return first, last

    def game_entity(self, event, ident) -> TagCompound:
        """The tag the game read for ``ident`` in ``event``, once its text
        reads back to itself."""
        (entry,) = [entry for entry in event["entities"] if entry["id"] == ident]
        self.assertEqual(to_snbt(parse_snbt(entry["nbt"])), entry["nbt"])
        return parse_snbt(entry["nbt"])

    def at_rest(self, ident, game) -> TagCompound:
        """What a writer writes of the sample's ``ident`` at rest in its
        cell, under the ``UUID`` the game read in ``game``."""
        cell = self.frame if ident == self.FRAME else self.cart
        return self.written[cell].nbt(DV, cell=cell, uuid=Occupant.read(game, DV).uuid)

    def test_the_stored_world_stands_each_away_and_reads_as_the_sample(self):
        """The world made again stores the frame at its cell's center with a
        ``Rotation`` other than the one a writer writes, and the cart
        ``AWAY_LIFT`` over its cell's floor with ``OnGround`` 0b; each reads
        typed, in its own cell, as the sample's occupant. The result is the
        seeded run of that one box: its id and dimension, no timing kept,
        each event the step the bench handed the driver with what that step
        asked, and a first and a last snapshot of the box holding every cell
        as written and air where the sample writes none."""
        self.assertEqual([line.split(": the ")[0] for line in self.moved],
                         [str(self.frame), str(self.cart)])
        stored = {ident: parse_snbt(text) for ident, text in
                  _stored_in(self.save, self.box).items()}
        self.assertEqual(sorted(stored), [self.CART, self.FRAME])
        frame, cart = stored[self.FRAME], stored[self.CART]
        rest_frame = self.at_rest(self.FRAME, frame)
        self.assertEqual([float(v) for v in frame["Pos"]], [v + 0.5 for v in self.frame])
        self.assertNotEqual([float(v) for v in frame["Rotation"]],
                            [float(v) for v in rest_frame["Rotation"]])
        x, y, z = (float(v) for v in cart["Pos"])
        self.assertEqual(y, self.cart[1] + bm.AWAY_LIFT)
        self.assertEqual(int(cart["OnGround"]), 0)
        for cell, tag in ((self.frame, frame), (self.cart, cart)):
            placed = Occupant.read(tag, DV)
            self.assertFalse(placed.occupant.raw)
            self.assertEqual(placed.cell, cell)
            self.assertEqual(placed.occupant, self.written[cell])

        self.assertEqual((self.result["id"], self.result["dimension"]),
                         (bm.SEEDED_ID, OVERWORLD))
        self.assertEqual(bm.seeded_record(self.result), self.result)
        steps = [step for step in bm.seeded_steps([self.box], wait=bm.AWAY_WAIT)
                 if step["op"] not in ("snapshot_abs", "wait")]
        events = self.result["events"]
        self.assertEqual([event["op"] for event in events], [step["op"] for step in steps])
        for event, step in zip(events, steps):
            for key in sorted(set(event) & set(step)):
                self.assertEqual(event[key], step[key], key)
        self.assertEqual(sorted(self.result["snapshots"]), ["first_0", "last_0"])
        low, high = self.box
        cells = self.pair_placed.world_cells()
        for word in ("first", "last"):
            shot = self.result["snapshots"][f"{word}_0"]
            self.assertEqual((shot["from"], shot["to"]), (list(low), list(high)))
            held = bm._snapshot_cells(shot)
            self.assertEqual(len(held), (high[0] - low[0] + 1) * (high[1] - low[1] + 1)
                             * (high[2] - low[2] + 1))
            for cell, text in sorted(held.items()):
                want = cells.get(cell, BlockState.parse("minecraft:air"))
                self.assertEqual(BlockState.parse(text).canonical(), want.canonical(), cell)

    def test_seeded_faults_finds_nothing_in_the_vendored_result(self):
        """The judge the run was held by finds nothing over the world made
        again: both entities found by id in their cells, each reading as
        stored -- typed, its play state apart -- in the first entity read
        and in the last, and nothing extra; though by the last the cart the
        game set down on its floor no longer stands where it was stored."""
        self.assertEqual(bm.seeded_faults(self.result, self.save, [self.box],
                                          dimension=OVERWORLD), [])
        _, last = self.reads()
        self.assertNotEqual(to_snbt(self.game_entity(last, self.CART)["Pos"]),
                            to_snbt(_stored_tag(self.save, self.box, self.CART)["Pos"]))

    def test_the_game_hung_the_frame_as_a_writer_writes_it(self):
        """The frame stored at its cell's center with its yaw turned is, in
        the game's first entity read -- as it loaded it, before any tick
        could move it -- byte for byte what ``Occupant.nbt`` writes of it at
        rest under the game's ``UUID``: ``Pos`` on the face it hangs on and
        ``Rotation`` from its ``Facing``. So is it in the last."""
        stored = _stored_tag(self.save, self.box, self.FRAME)
        for event in self.reads():
            game = self.game_entity(event, self.FRAME)
            rest = self.at_rest(self.FRAME, game)
            self.assertEqual(to_snbt(game), to_snbt(rest))
            for key in ("Pos", "Rotation"):
                self.assertNotEqual(to_snbt(game[key]), to_snbt(stored[key]), key)

    def test_the_cart_came_to_rest_on_its_cells_floor(self):
        """In the first entity read the cart stands as stored, lifted and
        off the ground, but for the game's ``UUID``: it had not yet fallen.
        In the last its ``Pos`` y is its cell's floor and ``OnGround`` 1b,
        and the keys whose values differ from what a writer writes of it at
        rest are among the play-state keys ``Occupant.read`` sets apart and
        are exactly :data:`AWAY_CART_KEPT`."""
        first, last = self.reads()
        stored = _stored_tag(self.save, self.box, self.CART)
        game = self.game_entity(first, self.CART)
        self.assertEqual(to_snbt(TagCompound((k, v) for k, v in game.items() if k != "UUID")),
                         to_snbt(TagCompound((k, v) for k, v in stored.items()
                                             if k != "UUID")))
        game = self.game_entity(last, self.CART)
        self.assertEqual(float(game["Pos"][1]), float(self.cart[1]))
        self.assertEqual(int(game["OnGround"]), 1)
        rest = self.at_rest(self.CART, game)
        self.assertEqual(sorted(game), sorted(rest))
        differ = frozenset(key for key in game if to_snbt(game[key]) != to_snbt(rest[key]))
        self.assertLessEqual(differ, frozenset((*craft_contents._PLAY_STATE, "Pos")))
        self.assertEqual(differ, AWAY_CART_KEPT)


def _stored_tag(save, box, ident) -> TagCompound:
    """The tag ``save`` stores for ``ident`` in ``box``, its one entity of
    that id."""
    (tag,) = [parse_snbt(text) for found, text in _stored_in(save, box).items()
              if found == ident]
    return tag


def _stored_in(save, box, *, uuid=True) -> dict:
    """``{id: text}`` of every entity ``save`` stores in ``box``, one an
    id, each its SNBT text; less its ``UUID``, which a paste mints afresh,
    where ``uuid`` is false."""
    dim = save.dimension(OVERWORLD)
    found = {}
    for chunk in bm._chunks(*box):
        version, listed, unread = bm._stored_entities(dim, chunk, *box)
        assert unread is None, unread
        for _, tag in listed:
            assert str(tag["id"]) not in found
            found[str(tag["id"])] = to_snbt(tag if uuid else TagCompound(
                (key, value) for key, value in tag.items() if key != "UUID"))
    return found


def _numbers(values) -> str:
    return "[" + ", ".join(f"{float(v):g}" for v in values) + "]"


class CaseScenarioTests(unittest.TestCase):
    """``case_scenario``: a scenario picked by name from the cases a rule
    passes, the way the seeded clocks pick theirs, since
    ``DaylightClock.scenarios()`` is a pair and two of its four scenarios
    are asked of its night stand."""

    def test_the_daylight_clock_s_four_scenarios_each_come_with_their_circuit(self):
        from heaton_voxel.craft.build.machines.timing import DaylightClock
        rule = DaylightClock(casing="minecraft:stone")
        with self.assertRaises(ValueError):
            (_,) = rule.scenarios()
        for name, case_id, circuit in (("noon", "daylight_clock", rule.circuit()),
                                       ("dusk", "daylight_clock", rule.circuit()),
                                       ("midnight", "daylight_clock_night", rule.night()),
                                       ("dawn", "daylight_clock_night", rule.night())):
            with self.subTest(scenario=name):
                got_id, got_circuit, scenario = bm.case_scenario(rule, name)
                self.assertEqual(got_id, case_id)
                self.assertEqual(scenario.name, name)
                self.assertEqual(got_circuit.layout_digest(), circuit.layout_digest())

    def test_a_one_scenario_clock_gives_its_own(self):
        from heaton_voxel.craft.build.machines.timing import RepeaterClock
        rule = RepeaterClock((4, 4), casing="minecraft:stone")
        (expected,) = rule.scenarios()
        case_id, circuit, scenario = bm.case_scenario(rule, "run")
        self.assertEqual((case_id, scenario), ("repeater_clock_44", expected))
        self.assertEqual(circuit.layout_digest(), rule.circuit().layout_digest())

    def test_a_name_no_passing_case_asks_and_a_name_two_ask_are_refused(self):
        from heaton_voxel.craft.build.machines.timing import DaylightClock
        with self.assertRaises(NBTError) as caught:
            bm.case_scenario(DaylightClock(casing="minecraft:stone"), "dinner")
        self.assertIn("dawn, dusk, midnight, noon", str(caught.exception))
        with self.assertRaises(NBTError) as caught:
            bm.case_scenario(LampSwitch(casing="minecraft:stone"), "on_off")
        self.assertIn("lamp_switch, lamp_switch_cross", str(caught.exception))


class StandAwayTests(unittest.TestCase):
    """``stand_away`` over the seeded world (``bm.seeded_world``): what it
    moves, cell by cell, each still reading as the occupant written; each
    refusal, with nothing changed; that it saves nothing itself; and
    ``--make-seeded``, which makes the world and prints the ``--seeded``
    command that runs it, refused into a directory that holds a file."""

    FRAME = "minecraft:item_frame"
    CART = "minecraft:hopper_minecart"

    def setUp(self):
        self.directory = tempfile.mkdtemp(prefix="bench-stand-away-")
        self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)
        self.run_placed, self.pair_placed = seeded_copy(self.directory)[:2]
        self.save = MinecraftSave.load(self.directory)
        self.box = self.pair_placed.box()
        self.frame = self.pair_placed.world_cell((0, 0, 0))
        self.cart = self.pair_placed.world_cell((1, 0, 0))
        self.before = _stored_in(self.save, self.box)

    def entity(self, ident):
        """The tag ``self.save`` stores for ``ident`` in the sample's box."""
        dim = self.save.dimension(OVERWORLD)
        for chunk in bm._chunks(*self.box):
            for _, tag in bm._stored_entities(dim, chunk, *self.box)[1]:
                if str(tag["id"]) == ident:
                    return tag
        raise AssertionError(f"no {ident} stored")

    def assertRefused(self, boxes, words):
        with self.assertRaises(NBTError) as caught:
            bm.stand_away(self.save, boxes)
        self.assertEqual(str(caught.exception), words)
        self.assertEqual(_stored_in(self.save, self.box), self.before,
                         "a refusal changed what the save stores")

    def test_what_it_moves_cell_by_cell(self):
        """The frame stood at its cell's center with its yaw turned a
        quarter, wrapped into [-180, 180), and its pitch kept; the cart
        lifted ``AWAY_LIFT`` within its cell, ``OnGround`` 0b; every other
        key of each as it was; one line each, in cell order; and each reads
        as the occupant the sample wrote, typed, in its own cell."""
        frame_before = parse_snbt(self.before[self.FRAME])
        cart_before = parse_snbt(self.before[self.CART])
        yaw, pitch = (float(v) for v in frame_before["Rotation"])
        self.assertEqual((yaw, pitch), (180.0, 0.0))
        center = [value + 0.5 for value in self.frame]
        x, y, z = (float(v) for v in cart_before["Pos"])
        self.assertEqual(y, float(self.cart[1]))
        moved = bm.stand_away(self.save, [self.box])
        self.assertEqual(moved, [
            f"{self.frame}: the {self.FRAME} stood at its cell's center, "
            f"{_numbers(center)}, its Rotation [180, 0] turned to [-90, 0]",
            f"{self.cart}: the {self.CART} lifted 0.5 within its cell, its Pos y "
            f"{y:g} to {y + 0.5:g}, OnGround 0b"])
        self.assertEqual(bm.AWAY_LIFT, 0.5)
        frame, cart = self.entity(self.FRAME), self.entity(self.CART)
        self.assertEqual([float(v) for v in frame["Pos"]], center)
        self.assertEqual([float(v) for v in frame["Rotation"]], [-90.0, 0.0])
        self.assertEqual([float(v) for v in cart["Pos"]], [x, y + bm.AWAY_LIFT, z])
        self.assertEqual(int(cart["OnGround"]), 0)
        for tag, before, changed in ((frame, frame_before, ("Pos", "Rotation")),
                                     (cart, cart_before, ("Pos", "OnGround"))):
            self.assertEqual(list(tag), list(before))
            self.assertEqual({key: to_snbt(value) for key, value in tag.items()
                              if key not in changed},
                             {key: to_snbt(value) for key, value in before.items()
                              if key not in changed})
            self.assertTrue(all(to_snbt(tag[key]) != to_snbt(before[key])
                                for key in changed))
        written = self.pair_placed.world_entities()
        for cell, tag in ((self.frame, frame), (self.cart, cart)):
            placed = Occupant.read(tag, DV)
            self.assertFalse(placed.occupant.raw)
            self.assertEqual(placed.cell, cell)
            self.assertEqual(placed.occupant, written[cell])

    def test_a_yaw_turned_past_a_half_turn_wraps(self):
        """A yaw of 135 turned a quarter is -135, never 225."""
        frame = self.entity(self.FRAME)
        frame["Rotation"] = TagList([TagFloat(135.0), TagFloat(0.0)],
                                    element_type=TAG_FLOAT)
        bm.stand_away(self.save, [self.box])
        self.assertEqual([float(v) for v in self.entity(self.FRAME)["Rotation"]],
                         [-135.0, 0.0])

    def test_it_saves_nothing_itself_and_the_world_stood_away_is_the_one_made(self):
        """Nothing on disk moves until the save is saved; saved, it stores
        what ``seeded_world(away=True)`` makes, which gives what moved."""
        listing = _listing(self.directory)
        moved = bm.stand_away(self.save, [self.box])
        self.assertEqual(_listing(self.directory), listing)
        self.assertEqual(_stored_in(MinecraftSave.load(self.directory), self.box),
                         self.before)
        self.save.save()
        stood = _stored_in(MinecraftSave.load(self.directory), self.box)
        self.assertNotEqual(stood, self.before)
        away = tempfile.mkdtemp(prefix="bench-stand-away-made-")
        self.addCleanup(shutil.rmtree, away, ignore_errors=True)
        given = seeded_copy(away, away=True)
        self.assertEqual(len(given), 5)
        self.assertEqual(given[4], moved)
        self.assertEqual(_stored_in(MinecraftSave.load(away), self.box, uuid=False),
                         _stored_in(MinecraftSave.load(self.directory), self.box,
                                    uuid=False))
        self.assertEqual(_stored_in(MinecraftSave.load(away), self.run_placed.box()), {})

    def test_a_box_holding_no_frame_and_no_cart_is_refused(self):
        low, high = self.run_placed.box()
        words = (f"the box {low}..{high} holds no item frame and no minecart to "
                 f"stand away")
        self.assertRefused([(low, high)], words)
        self.assertRefused([self.box, (low, high)], words)

    def test_a_cart_with_a_block_over_it_is_refused(self):
        above = (self.cart[0], self.cart[1] + 1, self.cart[2])
        self.save.set_block(*above, "minecraft:stone", dimension=OVERWORLD)
        self.assertRefused([self.box], (
            f"the {self.CART} at {self.cart} has minecraft:stone over it, and a cart "
            f"lifted into a block stands inside it, which no play leaves and no "
            f"run here has read"))

    def test_an_entity_that_does_not_read_typed_once_moved_is_refused(self):
        """A cart standing in the top of its cell, lifted, stands in the cell
        over it; a frame holding a key no frame writes reads raw."""
        cart = self.entity(self.CART)
        x, y, z = (float(v) for v in cart["Pos"])
        cart["Pos"] = TagList([TagDouble(x), TagDouble(y + 0.75), TagDouble(z)],
                              element_type=TAG_DOUBLE)
        self.before = _stored_in(self.save, self.box)
        over = (self.cart[0], self.cart[1] + 1, self.cart[2])
        self.assertRefused([self.box], (
            f"the {self.CART} at {self.cart} does not read as an occupant once "
            f"moved: it stands in {over}, not {self.cart}"))
        cart["Pos"] = TagList([TagDouble(x), TagDouble(y), TagDouble(z)],
                              element_type=TAG_DOUBLE)
        self.entity(self.FRAME)["Silent"] = TagByte(1)
        self.before = _stored_in(self.save, self.box)
        self.assertRefused([self.box], (
            f"the {self.FRAME} at {self.frame} does not read as an occupant once "
            f"moved: it reads raw, kept as stored"))
        del self.entity(self.FRAME)["Silent"]
        for rotation in ([float("nan"), 0.0], [0.0, float("inf")]):
            with self.subTest(rotation=rotation):
                self.entity(self.FRAME)["Rotation"] = TagList(
                    [TagFloat(v) for v in rotation], element_type=TAG_FLOAT)
                self.before = _stored_in(self.save, self.box)
                self.assertRefused([self.box], (
                    f"the {self.FRAME} at {self.frame} does not read as an "
                    f"occupant once moved: its Rotation is not two finite numbers, "
                    f"which the game discards as it loads it"))

    def test_an_entity_that_reads_as_another_occupant_once_moved_is_refused(self):
        """Typed and in its own cell, but read as another occupant than the
        one it stored: refused, naming both."""
        stored = {id(self.entity(self.FRAME)), id(self.entity(self.CART))}
        other = Occupant.minecart("plain")
        original = Occupant.read

        def read(tag, data_version, **kw):
            placed = original(tag, data_version, **kw)
            if id(tag) not in stored and str(tag["id"]) == self.FRAME:
                return placed._replace(occupant=other)
            return placed

        written = self.pair_placed.world_entities()[self.frame]
        with mock.patch.object(Occupant, "read", staticmethod(read)):
            self.assertRefused([self.box], (
                f"the {self.FRAME} at {self.frame} does not read as an occupant "
                f"once moved: it reads as {other.describe()}, not "
                f"{written.describe()}"))

    def make_seeded(self, *argv):
        with quiet() as out:
            code = bm.main(["--make-seeded", *argv])
        return code, out.getvalue()

    def test_make_seeded_into_a_directory_that_holds_a_file_is_refused(self):
        held = os.path.join(self.directory, "keep.txt")
        with open(held, "w", encoding="utf-8") as handle:
            handle.write("kept")
        listing = _listing(self.directory)
        for more in ((), ("--away",)):
            with self.subTest(more=more):
                code, out = self.make_seeded(self.directory, *more)
                self.assertEqual(code, 2, out)
                self.assertIn(f"refused: {self.directory} is there and is not empty: a "
                              f"seeded world is made in a new directory", out)
                self.assertEqual(_listing(self.directory), listing)
        with self.assertRaises(NBTError) as caught:
            bm.seeded_world(self.directory)
        self.assertEqual(str(caught.exception), (
            f"{self.directory} is there and is not empty: a seeded world is made in "
            f"a new directory"))

    def test_make_seeded_goes_with_no_other_mode(self):
        new = os.path.join(self.directory, "new")
        for more in (["--seeded"], ["--box", "0", "0", "0", "1", "1", "1"],
                     ["--wait", "100"], [self.directory]):
            with self.subTest(more=more), quiet(), \
                    contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as caught:
                    bm.main(["--make-seeded", new, *more])
                self.assertEqual(caught.exception.code, 2)
        self.assertFalse(os.path.exists(new))
        with quiet(), contextlib.redirect_stderr(io.StringIO()) as err:
            with self.assertRaises(SystemExit):
                bm.main([self.directory, "--seeded", "--box", *(
                    str(v) for v in (*self.box[0], *self.box[1])), "--away"])
        self.assertIn("--away does not go with --seeded", err.getvalue())

    def printed_command(self, out):
        """The ``--seeded`` command ``--make-seeded`` printed, parsed as
        the bench parses its own command line."""
        (line,) = [line.strip() for line in out.splitlines()
                   if line.strip().startswith("python tools/bench_machine.py")]
        words = shlex.split(line)
        self.assertEqual(words[:2], ["python", "tools/bench_machine.py"])
        return bm._parser().parse_args(words[2:])

    def test_make_seeded_prints_the_command_of_each_seeded_run(self):
        """Alone: both boxes, the put, the wait and every count the vendored
        run asked, vendored where ``hopper_run.json`` stands. With
        ``--away``: what moved, and the sample's box alone, waiting 100
        ticks, vendored as ``away.json``; the world it made stores the
        entities stood away."""
        # main makes each world through bm.seeded_world, which seeded_copy
        # memoizes: the world written is the one that call makes, and
        # nothing is built twice.
        for away in (False, True):
            _seeded_made(away)
        patcher = mock.patch.object(bm, "seeded_world", side_effect=(
            lambda directory, *, away=False: seeded_copy(directory, away=away)))
        made = patcher.start()
        self.addCleanup(patcher.stop)
        world = os.path.join(self.directory, "made")
        code, out = self.make_seeded(world)
        self.assertEqual(code, 0, out)
        args = self.printed_command(out)
        run_box = self.run_placed.box()
        self.assertEqual((args.world, args.seeded), (world, True))
        self.assertEqual(args.box, [[*run_box[0], *run_box[1]],
                                    [*self.box[0], *self.box[1]]])
        intake = self.run_placed.world_cell(HopperRun.INTAKE)
        chest = self.run_placed.world_cell(HopperRun.CHEST)
        self.assertEqual(args.put, [[*(str(v) for v in intake), CARGO, "64"]])
        self.assertEqual((args.wait, args.vendor),
                         (600, "fixtures/machines/seeded/hopper_run.json"))
        self.assertEqual(bm._holds(args.holds), [(chest, CARGO, bm.SEEDED_PUT)] + [
            (self.run_placed.world_cell(h), CARGO, 0) for h in HopperRun.HOPPERS])
        self.assertEqual(os.path.normpath(os.path.join(_ROOT, args.vendor)),
                         os.path.normpath(SEEDED_RESULT))
        self.assertEqual(_stored_in(MinecraftSave.load(world), self.box, uuid=False),
                         _stored_in(self.save, self.box, uuid=False))

        away = os.path.join(self.directory, "away")
        code, out = self.make_seeded(away, "--away")
        self.assertEqual(code, 0, out)
        args = self.printed_command(out)
        self.assertEqual((args.world, args.seeded, args.box, args.put, args.holds),
                         (away, True, [[*self.box[0], *self.box[1]]], [], []))
        self.assertEqual((args.wait, args.vendor),
                         (100, "fixtures/machines/seeded/away.json"))
        for line in bm.stand_away(self.save, [self.box]):
            self.assertIn(f"  {line}\n", out)
        self.assertEqual(_stored_in(MinecraftSave.load(away), self.box, uuid=False),
                         _stored_in(self.save, self.box, uuid=False))
        self.assertEqual(made.call_args_list,
                         [mock.call(world, away=False), mock.call(away, away=True)])


# -- the slices' world ---------------------------------------------------------

#: The catalog's samples, by name, as the slices' world writes them.
SLICE_RULES = {entry.rule: catalog.samples(entry)[0] for entry in catalog.RULES}
#: The pistons family's fixture, which holds the bridge's records.
PISTONS = os.path.join(_ROOT, "fixtures", "machines", "pistons.json")


@contextlib.contextmanager
def slice_tables(verdicts=None):
    """The tables the slices' world is written under: the shipped ones,
    nothing patched, as ``--make-slices`` reads them -- the bridge's
    verdicts among them, vendored with the pistons family -- or the
    verdict table patched to ``verdicts``, and the class table patched
    empty beside it, as every test that patches the verdicts does. The
    shipped table is read rather than a stand-in for the bridge, so a run
    of the game that moves the bridge's verdicts moves these tests with
    it, as it moves the command G-slices runs."""
    if verdicts is None:
        yield
        return
    with mock.patch.object(proven, "VERDICTS", verdicts), \
            mock.patch.object(proven, "CLASSES", {}, create=True):
        yield


def bridge_record():
    """The pistons family's record of the slices' bridge in its scenario
    ``toggle`` facing south, as ``fixtures/machines/pistons.json`` holds
    it: what ``slice_measures`` reads its ticks from."""
    pin = SLICE_RULES["RetractableBridge"].circuit().layout_digest()
    (record,) = [record for record in sc.read_cases(PISTONS)
                 if record.pin == pin and record.scenario_name == "toggle"
                 and (record.facing, record.mirrored) == ("south", False)]
    return record


def family_cases(records):
    """``bm._family_cases`` with the pistons family answered by ``records``
    -- the bridge's vendored record changed in one thing -- every other
    family read from its fixture."""
    real = bm._family_cases
    answered = tuple(records)

    def cases(family):
        return answered if family == "pistons" else real(family)
    return cases


#: The slices' world ``bm.slices_world`` makes under :func:`slice_tables`,
#: once a process: ``(listing, given)``.
_SLICES: dict = {}


def _slices_made() -> tuple:
    if not _SLICES:
        made = tempfile.mkdtemp(prefix="bench-slices-made-")
        try:
            world = os.path.join(made, "world")
            with slice_tables():
                given = bm.slices_world(world)
            _SLICES["made"] = (_listing(world), given)
        finally:
            shutil.rmtree(made, ignore_errors=True)
    return _SLICES["made"]


def slices_copy(directory) -> dict:
    """The slices' world, as ``bm.slices_world`` makes it under
    :func:`slice_tables`, written into ``directory``, and what that call
    gave; made once a process and written out afresh for every caller."""
    (folders, files), given = _slices_made()
    for folder in folders:
        os.makedirs(os.path.join(directory, folder), exist_ok=True)
    for relative, data in files:
        with open(os.path.join(directory, relative), "wb") as handle:
            handle.write(data)
    return given


class SlicesWorldTests(unittest.TestCase):
    """``slices_world`` and ``--make-slices``, under the shipped tables, the
    bridge's verdicts vendored with the pistons family among them
    (:func:`slice_tables`): the three slices written at ``run`` where the
    hand test writes them, each box holding its slice and air; ``finish()``
    leaving every machine cell as written; the ``--seeded`` command printed,
    naming each box, lever and tick, the ticks the vendored measures, and
    taken by the bench's own readers of each argument; and over an empty
    table, refused as the writer refuses."""

    def test_the_shipped_table_holds_the_bridges_verdicts(self):
        """The slices are written over the shipped table, which holds the
        game's pass of the slices' bridge in all eight frames, at all 256
        hash classes, and the pistons family's record of it facing south."""
        made = SLICE_RULES["RetractableBridge"].circuit()
        found = proven.VERDICTS.get(made.layout_digest(), ())
        self.assertEqual([(v.facing, v.mirrored) for v in found], list(FRAMES))
        for verdict in found:
            with self.subTest(facing=verdict.facing, mirrored=verdict.mirrored):
                self.assertEqual((verdict.outcome, verdict.family, verdict.classes),
                                 ("pass", "pistons", proven.ALL_CLASSES))
        record = bridge_record()
        self.assertEqual((record.verdict, record.rule),
                         ("pass", "retractable_bridge"))

    def setUp(self):
        self.directory = tempfile.mkdtemp(prefix="bench-slices-")
        self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)

    def test_the_three_are_written_at_run_each_box_its_slice_and_air(self):
        given = slices_copy(self.directory)
        self.assertEqual(list(given), [name for name, _ in bm.SLICES_AT])
        self.assertEqual(list(given), ["HopperRun", "RetractableBridge", "LampSwitch"])
        for name, at in bm.SLICES_AT:
            with self.subTest(slice=name):
                made = given[name]
                self.assertEqual(made["rule"], SLICE_RULES[name])
                self.assertEqual(made["placed"], SLICE_RULES[name].at(*at))
                self.assertEqual(made["result"].proof.level, "run")
                self.assertEqual(made["result"].proof.reason, "")
                self.assertEqual(made["box"], made["placed"].box())
                low, high = made["placed"].box(volume=False)
                size = tuple(b - a + 1 for a, b in zip(low, high))
                self.assertTrue(sc.hash_class(made["placed"].corner(), size).interior)
        cells = {name: given[name]["cells"] for name, _ in bm.SLICES_AT}
        placed = {name: given[name]["placed"] for name, _ in bm.SLICES_AT}
        self.assertEqual(cells["HopperRun"], {
            "intake": placed["HopperRun"].world_cell(HopperRun.INTAKE),
            "chest": placed["HopperRun"].world_cell(HopperRun.CHEST)})
        self.assertEqual(cells["LampSwitch"], {
            "lever": placed["LampSwitch"].world_cell(LampSwitch.LEVER),
            "lamp": placed["LampSwitch"].world_cell(LampSwitch.LAMP)})
        bridge = type(SLICE_RULES["RetractableBridge"])
        self.assertEqual(cells["RetractableBridge"], {
            role: placed["RetractableBridge"].world_cell(getattr(bridge, role.upper()))
            for role in ("lever", "deck", "home", "piston")})
        boxes = [given[name]["box"] for name, _ in bm.SLICES_AT]
        for one in range(len(boxes)):
            for two in range(one + 1, len(boxes)):
                (a0, a1), (b0, b1) = boxes[one], boxes[two]
                self.assertFalse(all(a0[i] <= b1[i] and b0[i] <= a1[i] for i in range(3)))

    def test_finish_leaves_every_machine_cell_as_written(self):
        """Read back from what was saved, every cell of each slice is the
        state the circuit settled, each block entity it declares stands
        there and no other, its volume and every other cell of its box is
        air, and a bench read of the box in the slice's frame pins the
        rule's own layout."""
        given = slices_copy(self.directory)
        save = MinecraftSave.load(self.directory)
        dim = save.dimension(OVERWORLD)
        for name, _ in bm.SLICES_AT:
            placed = given[name]["placed"]
            low, high = given[name]["box"]
            written = placed.world_cells()
            with self.subTest(slice=name):
                for y in range(low[1], high[1] + 1):
                    for z in range(low[2], high[2] + 1):
                        for x in range(low[0], high[0] + 1):
                            standing = save.get_block(x, y, z, dimension=OVERWORLD)
                            want = written.get((x, y, z), BlockState.parse("minecraft:air"))
                            self.assertEqual(standing.canonical(), want.canonical(),
                                             (x, y, z))
                held = set()
                for chunk in bm._chunks(low, high):
                    placed_entities, unplaced = bm._stored_block_entities(dim, chunk,
                                                                          low, high)
                    self.assertEqual(unplaced, [])
                    held |= {cell for cell, _ in placed_entities}
                self.assertEqual(held, set(placed.world_block_entities()))
                read = bm.read_box(save, low, high, frame=placed.frame, dimension=OVERWORLD)
                self.assertEqual(read.layout_digest(), placed.layout_digest())

    def make_slices(self, *more):
        with quiet() as out, slice_tables(), \
                mock.patch.object(bm, "slices_world", side_effect=slices_copy) as made:
            code = bm.main(["--make-slices", *more])
        return code, out.getvalue(), made

    def test_make_slices_prints_the_command_naming_each_box_lever_and_tick(self):
        """The printed command: the three boxes; 64 ingots put into the run's
        intake; the switch's lever used, a wait of its vendored ``lit_after``
        and a read ``lit``; the bridge's lever used, a wait of 1, a read
        ``mid``, a wait to its ``extended``, a read ``out``, its lever used
        again, a wait of its ``retracted`` and a read ``back``; a wait of
        600; every ingot in the chest; the four expects and the one same of
        the slices' run; vendored at ``slices.json``. Each box, lever and measure is
        printed beside it, and the world it made is the one
        ``slices_world`` makes. Every argument is taken by the bench's own
        reader of it (``_then``, ``read_names``, ``_box``, ``_puts``,
        ``_expects``, ``_sames``), and every use, put, expect and same lies
        in a printed box, as ``run_seeded`` asks before it seeds."""
        _slices_made()
        world = os.path.join(self.directory, "made")
        code, out, made = self.make_slices(world)
        self.assertEqual(code, 0, out)
        self.assertEqual(made.call_args_list, [mock.call(world)])
        given = slices_copy(os.path.join(self.directory, "again"))
        (line,) = [line.strip() for line in out.splitlines()
                   if line.strip().startswith("python tools/bench_machine.py")]
        words = shlex.split(line)
        args = bm._parser().parse_args(words[2:])
        boxes = [given[name]["box"] for name, _ in bm.SLICES_AT]
        self.assertEqual((args.world, args.seeded), (world, True))
        self.assertEqual(args.box, [[*low, *high] for low, high in boxes])
        run = given["HopperRun"]["cells"]
        switch = given["LampSwitch"]["cells"]
        bridge = given["RetractableBridge"]["cells"]
        lamps = [record for record in sc.read_cases(
            os.path.join(_ROOT, "fixtures", "machines", "amenities.json"))
            if record.pin == given["LampSwitch"]["placed"].layout_digest()
            and (record.facing, record.mirrored) == ("south", False)]
        (lamp,) = lamps
        lit = lamp.measures["lit_after"]
        measured = bridge_record().measures
        self.assertEqual(args.put, [[*(str(v) for v in run["intake"]), CARGO, "64"]])

        def cell(at):
            return [str(v) for v in at]

        self.assertEqual(args.then, [
            ["use", *cell(switch["lever"])], ["wait", str(lit)], ["read", "lit"],
            ["use", *cell(bridge["lever"])], ["wait", "1"], ["read", "mid"],
            ["wait", str(measured["extended"] - 1)], ["read", "out"],
            ["use", *cell(bridge["lever"])], ["wait", str(measured["retracted"])],
            ["read", "back"]])
        self.assertEqual(args.wait, 600)
        self.assertEqual(bm._holds(args.holds), [(run["chest"], None, 64)])
        deck = str(SLICE_RULES["RetractableBridge"].deck)
        self.assertEqual(args.expect, [
            ["lit", *cell(switch["lamp"]), "minecraft:redstone_lamp[lit=true]"],
            ["mid", *cell(bridge["deck"]), "minecraft:moving_piston"],
            ["out", *cell(bridge["deck"]), deck],
            ["out", *cell(bridge["piston"]), "minecraft:sticky_piston[extended=true]"]])
        low, high = given["RetractableBridge"]["box"]
        self.assertEqual(args.same, [["first", "back", *cell(low), *cell(high)]])
        self.assertEqual(args.vendor, "fixtures/machines/seeded/slices.json")
        self.assertEqual(os.path.normpath(os.path.join(_ROOT, args.vendor)),
                         os.path.normpath(os.path.join(SEEDED_DIR, "slices.json")))
        for name, label in (("HopperRun", "the hopper run"),
                            ("RetractableBridge", "the retractable bridge"),
                            ("LampSwitch", "the lamp switch")):
            low, high = given[name]["box"]
            self.assertIn(f"  {label}: --box {' '.join(str(v) for v in (*low, *high))}; ",
                          out)
        self.assertIn(f"its lever at {switch['lever']}, its lamp at {switch['lamp']}; "
                      f"measured lit_after {lit} ticks", out)
        self.assertIn(f"its lever at {bridge['lever']}, its deck at {bridge['deck']}, "
                      f"its home at {bridge['home']}, its piston at {bridge['piston']}; "
                      f"measured extended {measured['extended']}, retracted "
                      f"{measured['retracted']} ticks", out)
        # The printed command is the one the steward runs: every argument
        # goes through the bench's own reader of it, as run_seeded reads
        # it, and every use, put, expect and same lies in a printed box.
        parser = bm._parser()
        then = bm._then(args.then, parser)
        self.assertEqual(then, [
            ("use", switch["lever"]), ("wait", lit), ("read", "lit"),
            ("use", bridge["lever"]), ("wait", 1), ("read", "mid"),
            ("wait", measured["extended"] - 1), ("read", "out"),
            ("use", bridge["lever"]), ("wait", measured["retracted"]),
            ("read", "back")])
        names = bm.read_names(then)
        self.assertEqual(names, ("first", "lit", "mid", "out", "back", "last"))
        read_boxes = [bm._box(box[:3], box[3:]) for box in args.box]
        self.assertEqual(read_boxes, boxes)
        puts = bm._puts(args.put)
        expects = bm._expects(args.expect, names, parser)
        self.assertEqual([(name, at) for name, at, _ in expects], [
            ("lit", switch["lamp"]), ("mid", bridge["deck"]), ("out", bridge["deck"]),
            ("out", bridge["piston"])])
        same = bm._sames(args.same, names, parser)
        self.assertEqual(same, [("first", "back", given["RetractableBridge"]["box"])])
        for at, *_ in puts:
            self.assertTrue(any(bm._inside(at, lo, hi) for lo, hi in read_boxes), at)
        for verb, at in then:
            if verb == "use":
                self.assertIsNotNone(bm._box_index(read_boxes, at), at)
        for name, at, _ in expects:
            self.assertIsNotNone(bm._box_index(read_boxes, at), (name, at))
        for _, _, box in same:
            self.assertIn(box, read_boxes)
        self.assertIn("HopperRun at run, RetractableBridge at run, LampSwitch at run; "
                      "finish() found nothing", out)

    def test_over_an_empty_table_it_is_refused_as_the_writer_refuses(self):
        """Over an empty verdict table the first slice is refused by the
        writer, in the writer's own words, nothing of it saved; the command
        line says so and exits 2."""
        world = os.path.join(self.directory, "world")
        with slice_tables({}), self.assertRaises(Refused) as caught:
            bm.slices_world(world)
        save = MinecraftSave.load(world)
        name, at = bm.SLICES_AT[0]
        for chunk in bm._chunks(*SLICE_RULES[name].at(*at).box()):
            self.assertIsNotNone(save.dimension(OVERWORLD).blocks(*chunk))
        placed = SLICE_RULES[name].at(*at)
        self.assertTrue(all(save.get_block(*cell).name == "minecraft:air"
                            for cell in placed.world_cells()))
        with slice_tables({}), self.assertRaises(Refused) as writer:
            Builder(save, dimension=OVERWORLD).machine(placed, walk=False)
        self.assertEqual(str(caught.exception), str(writer.exception))
        self.assertIn("has not been run in the game as it would stand here",
                      str(caught.exception))
        again = os.path.join(self.directory, "again")
        with quiet() as out, slice_tables({}):
            code = bm.main(["--make-slices", again])
        self.assertEqual(code, 2, out.getvalue())
        self.assertIn(f"refused: {caught.exception}\n", out.getvalue())
        self.assertIn(f"what was made before the refusal is in {again}", out.getvalue())

    def test_a_slice_written_below_run_is_refused_naming_the_probe(self):
        """A slice the writer wrote at a level the default ``proof=`` takes
        and below ``run`` is refused, in this code's words, naming the run
        that vendors its family; the later slices are not written."""
        real = Builder.machine

        def lowered(builder, placed, **kwargs):
            result = real(builder, placed, **kwargs)
            result.proof = result.proof._replace(level="model")
            return result

        world = os.path.join(self.directory, "world")
        with slice_tables(), mock.patch.object(Builder, "machine", lowered), \
                self.assertRaises(NBTError) as caught:
            bm.slices_world(world)
        name = bm.SLICES_AT[0][0]
        self.assertTrue(str(caught.exception).startswith(f"the {name} slice was written "
                                                         f"at model, "))
        self.assertTrue(str(caught.exception).endswith(
            f"and the slices' seeded run is asked only of a slice written at run: "
            f"vendor its family first (python tools/probe_machines.py --version "
            f"{proven.GAME_VERSION} --all)"))
        save = MinecraftSave.load(world)
        for later, at in bm.SLICES_AT[1:]:
            self.assertTrue(all(save.get_block(*cell).name == "minecraft:air"
                                for cell in SLICE_RULES[later].at(*at).world_cells()))

    def test_what_finish_finds_is_refused_and_nothing_is_saved(self):
        """What ``finish()`` finds -- a block the game will not keep, a
        machine fault, a machine not judged or not at rest -- is refused in
        this code's words, every finding named, and the slices are not
        saved."""
        real = Builder.finish

        def finding(builder, *args, **kwargs):
            found = real(builder, *args, **kwargs)
            found.unsupported.append("a torch on air")
            found.machines.append("a lamp unlit")
            found.machines_unjudged.append("a cell nobody judged")
            found.machines_not_at_rest.append("a dust that moves")
            return found

        world = os.path.join(self.directory, "world")
        with slice_tables(), mock.patch.object(Builder, "finish", finding), \
                self.assertRaises(NBTError) as caught:
            bm.slices_world(world)
        self.assertEqual(str(caught.exception), (
            "finish() found what a slices' world must not hold: the game will not keep "
            "a torch on air; a machine fault: a lamp unlit; not judged: a cell nobody "
            "judged; not at rest: a dust that moves"))
        save = MinecraftSave.load(world)
        for name, at in bm.SLICES_AT:
            self.assertTrue(all(save.get_block(*cell).name == "minecraft:air"
                                for cell in SLICE_RULES[name].at(*at).world_cells()))

    def test_a_directory_that_holds_something_or_another_option_is_refused(self):
        with open(os.path.join(self.directory, "keep.txt"), "w", encoding="utf-8") as handle:
            handle.write("kept")
        listing = _listing(self.directory)
        code, out, made = self.make_slices(self.directory)
        self.assertEqual(code, 2, out)
        self.assertIn(f"refused: {self.directory} is there and is not empty: the slices' "
                      f"world is made in a new directory", out)
        self.assertEqual(made.call_args_list, [])
        self.assertEqual(_listing(self.directory), listing)
        with self.assertRaises(NBTError) as caught:
            bm.slices_world(self.directory)
        self.assertEqual(str(caught.exception), (
            f"{self.directory} is there and is not empty: the slices' world is made in "
            f"a new directory"))
        new = os.path.join(self.directory, "new")
        for more in (["--seeded"], ["--away"], ["--make-seeded", new + "2"],
                     ["--wait", "100"], [self.directory]):
            with self.subTest(more=more), quiet(), \
                    contextlib.redirect_stderr(io.StringIO()) as err:
                with self.assertRaises(SystemExit) as stopped:
                    bm.main(["--make-slices", new, *more])
                self.assertEqual(stopped.exception.code, 2)
            self.assertFalse(os.path.exists(new))

    def test_the_measures_are_the_vendored_records_or_refused(self):
        """Each slice's measures are its family fixture's record of its
        layout facing south; refused, in this code's words: a family not
        vendored, no record of the layout, a measure that timed out, and a
        record that is no pass."""
        given = slices_copy(self.directory)
        measures = bm.slice_measures(given)
        self.assertEqual(sorted(measures), ["LampSwitch", "RetractableBridge"])
        self.assertEqual(measures["RetractableBridge"], bridge_record().measures)
        self.assertEqual(sorted(measures["LampSwitch"]), ["lit_after"])
        empty = os.path.join(self.directory, "fixtures")
        os.makedirs(empty)
        with mock.patch.object(bm, "_FIXTURES", empty), \
                self.assertRaises(NBTError) as caught:
            bm.slice_measures(given)
        self.assertEqual(str(caught.exception), (
            f"fixtures/machines/amenities.json is not there: the family has not been "
            f"vendored, so no measure of it is known (python tools/probe_machines.py "
            f"--version {proven.GAME_VERSION} --all)"))
        pin = given["RetractableBridge"]["placed"].layout_digest()
        with mock.patch.object(bm, "_family_cases", family_cases(records=())), \
                self.assertRaises(NBTError) as caught:
            bm.slice_measures(given)
        self.assertEqual(str(caught.exception), (
            f"fixtures/machines/pistons.json holds no record of the RetractableBridge "
            f"slice's layout {pin[:12]}... facing south in its scenario toggle"))
        timed_out = bridge_record()._replace(measures={"extended": None, "retracted": 3})
        with mock.patch.object(bm, "_family_cases", family_cases(records=[timed_out])), \
                self.assertRaises(NBTError) as caught:
            bm.slice_measures(given)
        self.assertEqual(str(caught.exception), (
            "fixtures/machines/pistons.json measures extended of the RetractableBridge "
            "slice as None, and its run waits a whole number of ticks, 1 or more, by "
            "it"))
        failed = bridge_record()._replace(verdict="fail")
        with mock.patch.object(bm, "_family_cases", family_cases(records=[failed])), \
                self.assertRaises(NBTError) as caught:
            bm.slice_measures(given)
        self.assertEqual(str(caught.exception), (
            "fixtures/machines/pistons.json records the RetractableBridge slice's "
            "scenario toggle as fail, not a pass"))


# -- the slices' seeded run -----------------------------------------------------

#: The slices' seeded run the test server vendored (``bm.SLICES_VENDOR``).
SLICES_RESULT = os.path.join(_ROOT, *bm.SLICES_VENDOR.split("/"))


class SeededSlicesTests(unittest.TestCase):
    """The slices' seeded run the game made, judged again. The world
    ``bm.slices_world`` makes -- a padded copy of the 26.4 fixture into
    which ``Builder.machine`` wrote ``HopperRun``, ``RetractableBridge`` and
    ``LampSwitch`` at the default ``proof=``, ``finish()`` run -- was seeded
    into the game's test server by the command ``--make-slices`` printed and
    worked in place: its three boxes read (``first``), 64 iron ingots put
    into the run's intake, the switch's lever used and the boxes read at
    its measure (``lit``), the bridge's lever used and the boxes read a tick
    on (``mid``) and at its ``extended`` (``out``), its lever used again
    and the boxes read at its ``retracted`` (``back``), a wait, and a last
    read (``last``); the result, less its timings, is
    ``fixtures/machines/seeded/slices.json``.

    The oracle is that file alone. The world is made again here, in pure
    Python, by the function the run's world was made by (:func:`slices_copy`
    over ``bm.slices_world``, under the shipped tables), and the run's
    arguments are those ``bm.slices_command`` prints for it, read by the
    bench's own readers: so the first read is held byte for byte to what
    the writer stores now, and each slice's motion to what the game did
    then -- the lamp lit at its measure, every ingot in the chest, the
    bridge's deck a moving piston one tick after its lever, the deck block
    there with the piston extended at three, and its box, three ticks after
    the second pull, as first read. No text of this library is held as the
    game's."""

    @classmethod
    def setUpClass(cls):
        with open(SLICES_RESULT, encoding="utf-8") as handle:
            cls.text = handle.read()
        cls.directory = tempfile.mkdtemp(prefix="bench-slices-seeded-")
        cls.addClassCleanup(shutil.rmtree, cls.directory, ignore_errors=True)
        cls.given = slices_copy(cls.directory)
        cls.save = MinecraftSave.load(cls.directory)
        cls.measures = bm.slice_measures(cls.given)
        # The run's own arguments: the command --make-slices prints, each
        # read as run_seeded reads it.
        parser = bm._parser()
        command = bm.slices_command(cls.directory, cls.given, cls.measures)
        cls.args = parser.parse_args(shlex.split(command)[2:])
        cls.then = bm._then(cls.args.then, parser)
        cls.names = bm.read_names(cls.then)
        cls.boxes = [bm._box(box[:3], box[3:]) for box in cls.args.box]
        cls.puts = bm._puts(cls.args.put)
        cls.holds = bm._holds(cls.args.holds)
        cls.expects = bm._expects(cls.args.expect, cls.names, parser)
        cls.same = bm._sames(cls.args.same, cls.names, parser)
        cls.index = {name: index for index, (name, _) in enumerate(bm.SLICES_AT)}
        cls.run_cells = cls.given["HopperRun"]["cells"]
        cls.switch = cls.given["LampSwitch"]["cells"]
        cls.bridge = cls.given["RetractableBridge"]["cells"]
        cls.deck = str(cls.given["RetractableBridge"]["rule"].deck)

    def setUp(self):
        self.result = json.loads(self.text)

    def shot(self, name, word) -> dict:
        """The read ``word``'s snapshot of the slice ``name``'s box."""
        return self.result["snapshots"][f"{word}_{self.index[name]}"]

    def cells(self, name, word) -> dict:
        """``{cell: state text}`` the read ``word`` holds of the slice
        ``name``'s box."""
        return bm._snapshot_cells(self.shot(name, word))

    def faults(self, **changed) -> list:
        """``seeded_faults`` over the result and the world made again, with
        the run's own arguments but those ``changed`` names."""
        asked = {"holds": self.holds, "then": self.then, "expects": self.expects,
                 "same": self.same, **changed}
        return bm.seeded_faults(self.result, self.save, self.boxes,
                                dimension=OVERWORLD, **asked)

    def test_the_vendored_result_is_the_seeded_run_the_command_names(self):
        """The result is what the bench vendors of the seeded run of the
        printed command, and the world made again is the one seeded: the
        file is one ``seeded/`` may hold (:data:`SEEDED_FILES`); its id and
        dimension, no timing kept; each event the step the bench handed the
        driver, in order, holding what that step asked -- each box's chunks
        forced, the put done into the intake, each use finding a lever and
        pulling it, off, off and on again -- the snapshots and waits
        recording none; a snapshot of each box at each of the six reads,
        the whole box; and no entity in any box in any read, as the world
        stores none. Each slice was written at ``run`` and ``finish()``
        found nothing, or ``slices_world`` would have refused."""
        self.assertTrue(os.path.exists(SLICES_RESULT))
        self.assertIn(os.path.basename(SLICES_RESULT), SEEDED_FILES)
        self.assertEqual((self.result["id"], self.result["dimension"]),
                         (bm.SEEDED_ID, OVERWORLD))
        self.assertEqual(bm.seeded_record(self.result), self.result)
        self.assertEqual(self.names, ("first", *bm.SLICE_READS, "last"))
        self.assertEqual(self.boxes, [self.given[name]["box"] for name, _ in bm.SLICES_AT])
        self.assertEqual(self.args.wait, bm.SEEDED_RUN_WAIT)
        self.assertEqual(self.puts, [(self.run_cells["intake"], CARGO, bm.SEEDED_PUT, 0)])
        steps = [step for step in bm.seeded_steps(self.boxes, puts=self.puts,
                                                  then=self.then, wait=self.args.wait)
                 if step["op"] not in ("snapshot_abs", "wait")]
        events = self.result["events"]
        self.assertEqual([event["op"] for event in events], [step["op"] for step in steps])
        for order, (event, step) in enumerate(zip(events, steps)):
            with self.subTest(event=order, op=event["op"]):
                for key in sorted(set(event) & set(step)):
                    self.assertEqual(event[key], step[key], key)
        forced = [event["chunks"] for event in events if event["op"] == "force_abs"]
        self.assertEqual(forced, [[list(chunk) for chunk in bm._chunks(low, high)]
                                  for low, high in self.boxes])
        (put,) = [event for event in events if event["op"] == "put_abs"]
        self.assertEqual((put["done"], tuple(put["at"]), put["item"], put["count"]),
                         (True, self.run_cells["intake"], CARGO, bm.SEEDED_PUT))
        pulls = [(tuple(event["at"]), event["pulled"],
                  BlockState.parse(event["state"]).name,
                  BlockState.parse(event["state"]).properties["powered"])
                 for event in events if event["op"] == "pull_abs"]
        self.assertEqual(pulls, [
            (self.switch["lever"], True, "minecraft:lever", "false"),
            (self.bridge["lever"], True, "minecraft:lever", "false"),
            (self.bridge["lever"], True, "minecraft:lever", "true")])
        self.assertEqual(sorted(self.result["snapshots"]),
                         sorted(f"{word}_{index}" for index in range(len(self.boxes))
                                for word in self.names))
        for word in self.names:
            for index, (low, high) in enumerate(self.boxes):
                with self.subTest(snapshot=f"{word}_{index}"):
                    shot = self.result["snapshots"][f"{word}_{index}"]
                    self.assertEqual((shot["from"], shot["to"]), (list(low), list(high)))
                    self.assertEqual(len(shot["cells"]), (high[0] - low[0] + 1)
                                     * (high[1] - low[1] + 1) * (high[2] - low[2] + 1))
        reads = [event for event in events if event["op"] == "entities_abs"]
        self.assertEqual(len(reads), len(self.names) * len(self.boxes))
        self.assertEqual([event["entities"] for event in reads], [[]] * len(reads))
        dim = self.save.dimension(OVERWORLD)
        for low, high in self.boxes:
            for chunk in bm._chunks(low, high):
                version, found, unread = bm._stored_entities(dim, chunk, low, high)
                self.assertIsNone(unread)
                self.assertEqual(found, [])
        self.assertEqual([self.given[name]["result"].proof.level for name, _ in bm.SLICES_AT],
                         ["run"] * 3)

    def test_seeded_faults_finds_nothing_again_and_finds_what_is_asked_otherwise(self):
        """The judge the run was held by finds nothing in the game's result
        over the world made again, with every count, expect and same the
        command asked. Asked otherwise, it finds what the game held, in
        words this code's own: none in the chest where the game holds 64;
        the lamp unlit at ``lit``; and the bridge's box at ``out`` as at
        ``first``."""
        self.assertEqual(self.faults(), [])
        chest = self.run_cells["chest"]
        self.assertEqual(self.faults(holds=[(chest, None, 0)]), [
            f"{chest}: 0 of any item was asked, and the game's last snapshot holds "
            f"{bm.SEEDED_PUT}"])
        lamp = self.switch["lamp"]
        unlit = BlockState.parse("minecraft:redstone_lamp[lit=false]")
        held = BlockState.parse(self.cells("LampSwitch", "lit")[lamp])
        self.assertEqual(self.faults(expects=[("lit", lamp, unlit)]), [
            f"{lamp}: --expect asked {unlit} in the read lit, and the game held {held} "
            f"there"])
        low, high = self.given["RetractableBridge"]["box"]
        (fault,) = self.faults(same=[("first", "out", (low, high))])
        self.assertTrue(fault.startswith(
            f"the box {low}..{high} in the read out is not as in the read first: "), fault)
        self.assertIn(f"{self.bridge['deck']} minecraft:air in first, {self.deck} in out",
                      fault)

    def test_the_first_read_is_byte_for_byte_what_the_writer_stored(self):
        """Before the put or any use, the game held each box as the writer
        stored it, byte for byte: every cell's state the game's own text of
        the state stored there, each property named, and that state the one
        the circuit settled, air where it writes none; every block entity
        stored in a box, less the keys a chunk adds (:data:`_CHUNK_KEYS`),
        the game's text of it, which reads back to itself -- the run's five
        hoppers at ``TransferCooldown`` 0 and its empty chest, the bridge
        and the switch holding none -- and the game holding none the world
        does not store."""
        dim = self.save.dimension(OVERWORLD)
        compared = {"cells": 0, "block entities": 0}
        for name, _ in bm.SLICES_AT:
            low, high = self.given[name]["box"]
            written = self.given[name]["placed"].world_cells()
            first = self.cells(name, "first")
            with self.subTest(slice=name):
                for cell, text in sorted(first.items(), key=lambda item: bm._yzx(item[0])):
                    stored = self.save.get_block(*cell, dimension=OVERWORLD)
                    self.assertEqual(str(stored.canonical()), text, cell)
                    want = written.get(cell, BlockState.parse("minecraft:air"))
                    self.assertEqual(stored.canonical(), want.canonical(), cell)
                    compared["cells"] += 1
                stored = {}
                for chunk in bm._chunks(low, high):
                    placed, unplaced = bm._stored_block_entities(dim, chunk, low, high)
                    self.assertEqual(unplaced, [])
                    stored.update(placed)
                texts = self.shot(name, "first")["block_entities"]
                self.assertEqual(sorted(texts), sorted(
                    ",".join(str(c) for c in cell) for cell in stored))
                for cell, tag in sorted(stored.items()):
                    game = texts[",".join(str(c) for c in cell)]
                    self.assertEqual(to_snbt(parse_snbt(game)), game, cell)
                    self.assertEqual(to_snbt(TagCompound(
                        (key, value) for key, value in tag.items()
                        if key not in _CHUNK_KEYS)), game, cell)
                    compared["block entities"] += 1
        # Every cell of the three boxes; six block entities, the run's five
        # hoppers and its chest.
        self.assertEqual(compared, {"cells": sum(
            len(self.result["snapshots"][f"first_{index}"]["cells"])
            for index in range(len(self.boxes))), "block entities": 6})
        hoppers = sorted(",".join(str(c) for c in
                                  self.given["HopperRun"]["placed"].world_cell(h))
                         for h in HopperRun.HOPPERS)
        texts = self.shot("HopperRun", "first")["block_entities"]
        self.assertEqual([texts[key] for key in hoppers],
                         ["{Items:[],TransferCooldown:0,components:{}}"] * len(hoppers))

    def test_the_lamp_lit_at_its_measure(self):
        """The switch's lever was used and the boxes read ``lit`` its
        vendored ``lit_after`` on, and at that read the game held the lamp
        lit and the lever on, where at the first read it held both off; the
        lamp stays lit at every read after, the lever left on.

        The steps name the wait, and the vendored file keeps no timing, so
        the read is held to the game's own clock as well: the intake
        hopper's. The put and the lever's use are one step after another
        with no wait between, so the driver makes them in one tick; the
        put leaves the hopper at ``TransferCooldown`` 0, and
        ``HopperBlockEntity.pushItemsTick`` (javap, 26.3) counts the
        cooldown down first and then, finding it spent, moves an item on and
        sets it to 8. So on the first tick after the put the intake holds
        63 at 8, and a read ``lit_after`` ticks after the put finds it at
        ``9 - lit_after``: a read made later finds it lower."""
        (lamp_record,) = [record for record in sc.read_cases(
            os.path.join(_ROOT, "fixtures", "machines", "amenities.json"))
            if record.pin == self.given["LampSwitch"]["placed"].layout_digest()
            and (record.facing, record.mirrored) == ("south", False)]
        lit = lamp_record.measures["lit_after"]
        self.assertEqual(self.measures["LampSwitch"], {"lit_after": lit})
        self.assertEqual(self.then[:3], [("use", self.switch["lever"]), ("wait", lit),
                                         ("read", "lit")])
        lamp, lever = self.switch["lamp"], self.switch["lever"]
        first = self.cells("LampSwitch", "first")
        self.assertEqual(first[lamp], "minecraft:redstone_lamp[lit=false]")
        self.assertEqual(BlockState.parse(first[lever]).properties["powered"], "false")
        for word in self.names[1:]:
            with self.subTest(read=word):
                held = self.cells("LampSwitch", word)
                self.assertEqual(held[lamp], "minecraft:redstone_lamp[lit=true]")
                self.assertEqual(BlockState.parse(held[lever]).properties["powered"], "true")
        self.assertEqual(self.then[:1], [("use", self.switch["lever"])])
        self.assertEqual(self.puts, [(self.run_cells["intake"], CARGO, bm.SEEDED_PUT, 0)])
        intake = parse_snbt(self.shot("HopperRun", "lit")["block_entities"][
            ",".join(str(c) for c in self.run_cells["intake"])])
        self.assertEqual(([(str(stack["id"]), int(stack["count"]))
                           for stack in intake.get("Items") or []],
                          int(intake["TransferCooldown"])),
                         ([(CARGO, bm.SEEDED_PUT - 1)], 9 - lit))

    def test_every_ingot_is_in_the_chest_at_the_last_read(self):
        """At the last read the run's chest holds all 64 ingots put into
        its intake, and no hopper holds any; at the first, before the put,
        none held anything."""
        placed = self.given["HopperRun"]["placed"]
        chest = ",".join(str(c) for c in self.run_cells["chest"])
        hoppers = [",".join(str(c) for c in placed.world_cell(h)) for h in HopperRun.HOPPERS]

        def held(word, key):
            stacks = parse_snbt(self.shot("HopperRun", word)["block_entities"][key])
            return [(str(stack["id"]), int(stack["count"]))
                    for stack in stacks.get("Items") or []]

        self.assertEqual(held("last", chest), [(CARGO, bm.SEEDED_PUT)])
        self.assertEqual([held("last", key) for key in hoppers], [[]] * len(hoppers))
        self.assertEqual([held("first", key) for key in [chest, *hoppers]],
                         [[]] * (len(hoppers) + 1))
        self.assertEqual(self.holds, [(self.run_cells["chest"], None, bm.SEEDED_PUT)])

    def test_the_bridge_moves_at_one_tick_is_out_at_three_and_back_three_after(self):
        """The bridge's lever was used and the boxes read a tick on
        (``mid``), at its vendored ``extended`` of 3 (``out``), its lever
        used again and the boxes read at its ``retracted`` of 3
        (``back``). At ``mid`` the game held the deck's cell a moving
        piston carrying the deck block outward; at ``out`` the deck block
        there, the arm's head at home and the piston ``extended=true``, and
        no block entity left in the box; at ``back`` the box as at
        ``first``, cell for cell, block entity and entity. The intake
        hopper, counting its cooldown down a game tick at a time, holds the
        reads those ticks apart: 1 from ``lit`` to ``mid``, 2 to ``out``,
        and 3 to ``back``."""
        measured = bridge_record().measures
        self.assertEqual(self.measures["RetractableBridge"], {
            "extended": measured["extended"], "retracted": measured["retracted"]})
        self.assertEqual((measured["extended"], measured["retracted"]), (3, 3))
        self.assertEqual(self.then[3:], [
            ("use", self.bridge["lever"]), ("wait", 1), ("read", "mid"),
            ("wait", measured["extended"] - 1), ("read", "out"),
            ("use", self.bridge["lever"]), ("wait", measured["retracted"]),
            ("read", "back")])
        deck, home, piston = self.bridge["deck"], self.bridge["home"], self.bridge["piston"]
        first = self.cells("RetractableBridge", "first")
        self.assertEqual((first[deck], first[home]), ("minecraft:air", self.deck))
        self.assertEqual(BlockState.parse(first[piston]).properties["extended"], "false")
        self.assertEqual(self.shot("RetractableBridge", "first")["block_entities"], {})

        mid = self.cells("RetractableBridge", "mid")
        self.assertEqual(BlockState.parse(mid[deck]).name, "minecraft:moving_piston")
        moving = parse_snbt(self.shot("RetractableBridge", "mid")["block_entities"][
            ",".join(str(c) for c in deck)])
        self.assertEqual((to_snbt(moving["blockState"]), int(moving["extending"]),
                          int(moving["source"])),
                         (to_snbt(TagString(self.deck)), 1, 0))

        out = self.cells("RetractableBridge", "out")
        self.assertEqual(out[deck], self.deck)
        self.assertEqual(out[piston], "minecraft:sticky_piston[extended=true,facing=up]")
        self.assertEqual(BlockState.parse(out[home]).name, "minecraft:piston_head")
        self.assertEqual(self.shot("RetractableBridge", "out")["block_entities"], {})

        self.assertEqual(self.cells("RetractableBridge", "back"), first)
        self.assertEqual(self.shot("RetractableBridge", "back")["block_entities"],
                         self.shot("RetractableBridge", "first")["block_entities"])
        reads, faults = bm._entity_reads(self.result, self.boxes, self.names)
        self.assertEqual(faults, [])
        at = self.index["RetractableBridge"]
        self.assertEqual(reads["back"][at], reads["first"][at])

        intake = ",".join(str(c) for c in self.run_cells["intake"])

        def cooldown(word):
            return int(parse_snbt(self.shot("HopperRun", word)["block_entities"][intake])
                       ["TransferCooldown"])

        self.assertEqual([cooldown("lit") - cooldown("mid"), cooldown("mid") - cooldown("out"),
                          cooldown("out") - cooldown("back")],
                         [1, measured["extended"] - 1, measured["retracted"]])


# -- the machines' world -------------------------------------------------------

#: The two machines, by name, as the machines' world writes them: the
#: catalog's sorter of three kinds and its one door.
MACHINE_RULES = {
    "ItemSorter": next(rule for rule in catalog.samples(
        next(entry for entry in catalog.RULES if entry.rule == "ItemSorter"))
        if len(rule.items) == 3),
    "PistonDoor": catalog.samples(
        next(entry for entry in catalog.RULES if entry.rule == "PistonDoor"))[0]}
#: The two families' fixtures, which hold the machines' records.
SORTERS = os.path.join(_ROOT, "fixtures", "machines", "sorters.json")
DOORS = os.path.join(_ROOT, "fixtures", "machines", "doors.json")


def machine_record(name):
    """The family fixture's record of the machines' world's ``name`` in its
    scenario, unturned, as its fixture holds it: what ``machine_measures``
    reads its ticks from."""
    rule = MACHINE_RULES[name]
    (scenario,) = rule.scenarios()
    pin = rule.circuit().layout_digest()
    (record,) = [record for record in sc.read_cases(SORTERS if name == "ItemSorter"
                                                    else DOORS)
                 if record.pin == pin and record.scenario_name == scenario.name
                 and (record.facing, record.mirrored) == ("south", False)]
    return record


def machine_family_cases(family, records):
    """``bm._family_cases`` with ``family`` answered by ``records``, every
    other family read from its fixture."""
    real = bm._family_cases
    answered = tuple(records)

    def cases(name, *rerun):
        return answered if name == family else real(name, *rerun)
    return cases


#: The machines' world ``bm.machines_world`` makes under the shipped tables,
#: once a process: ``(listing, given)``.
_MACHINES: dict = {}


def _machines_made() -> tuple:
    if not _MACHINES:
        made = tempfile.mkdtemp(prefix="bench-machines-made-")
        try:
            world = os.path.join(made, "world")
            given = bm.machines_world(world)
            _MACHINES["made"] = (_listing(world), given)
        finally:
            shutil.rmtree(made, ignore_errors=True)
    return _MACHINES["made"]


def machines_copy(directory) -> dict:
    """The machines' world, as ``bm.machines_world`` makes it under the
    shipped tables, written into ``directory``, and what that call gave;
    made once a process and written out afresh for every caller."""
    (folders, files), given = _machines_made()
    for folder in folders:
        os.makedirs(os.path.join(directory, folder), exist_ok=True)
    for relative, data in files:
        with open(os.path.join(directory, relative), "wb") as handle:
            handle.write(data)
    return given


class MachinesWorldTests(unittest.TestCase):
    """``machines_world`` and ``--make-machines``, under the shipped tables,
    which hold the sorters' and the doors' verdicts: the sorter of three
    kinds and the 2x2 door written at ``run`` at interior sites, each box
    holding its machine and air; ``finish()`` leaving every machine cell as
    written and nothing it refuses, the nets the static checks leave to the
    game kept by machine; the ``--seeded`` command printed, naming each
    box, put, lever and tick, the ticks the vendored measures, and taken by
    the bench's own readers of each argument; and refused as the writer
    refuses, or in this code's words."""

    def setUp(self):
        self.directory = tempfile.mkdtemp(prefix="bench-machines-")
        self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)

    def test_the_two_are_written_at_run_at_interior_sites_each_box_apart(self):
        given = machines_copy(self.directory)
        self.assertEqual(list(given), ["ItemSorter", "PistonDoor"])
        self.assertEqual(list(given), [name for name, _ in bm.MACHINES_AT])
        self.assertEqual(len(MACHINE_RULES["ItemSorter"].items), bm.MACHINES_KINDS)
        for name, at in bm.MACHINES_AT:
            with self.subTest(machine=name):
                made = given[name]
                self.assertEqual(made["rule"], MACHINE_RULES[name])
                self.assertEqual(made["placed"], MACHINE_RULES[name].at(*at))
                self.assertEqual(made["result"].proof.level, "run")
                self.assertEqual(made["result"].proof.reason, "")
                self.assertEqual(made["box"], made["placed"].box())
                low, high = made["placed"].box(volume=False)
                size = tuple(b - a + 1 for a, b in zip(low, high))
                self.assertTrue(sc.hash_class(made["placed"].corner(), size).interior)
                # Every finding finish() left not judged is a net of this
                # machine's, which the static checks leave to the game.
                self.assertTrue(made["unjudged"])
                prefix = f"machine {made['placed'].name!r}: not judged: net "
                for line in made["unjudged"]:
                    self.assertTrue(line.startswith(prefix), line)
        sorter, door = given["ItemSorter"], given["PistonDoor"]
        rule, placed = sorter["rule"], sorter["placed"]
        self.assertEqual(sorter["cells"], {
            "lead": placed.world_cell(ItemSorter.LEAD),
            "streams": tuple(placed.world_cell(c) for c in rule.streams),
            "filters": tuple(placed.world_cell(c) for c in rule.filters),
            "gates": tuple(placed.world_cell(c) for c in rule.gates),
            "chests": tuple(placed.world_cell(c) for c in rule.chests),
            "overflow": placed.world_cell(rule.overflow)})
        placed = door["placed"]
        self.assertEqual(door["cells"], {
            "lever": placed.world_cell(PistonDoor.LEVER),
            "doorway": tuple(placed.world_cell(c) for c in PistonDoor.DOORWAY),
            "pistons": tuple(placed.world_cell(c) for c in PistonDoor.PISTONS.values()),
            "homes": tuple(placed.world_cell(c) for c in PistonDoor.HOMES.values())})
        (a0, a1), (b0, b1) = sorter["box"], door["box"]
        self.assertFalse(all(a0[i] <= b1[i] and b0[i] <= a1[i] for i in range(3)))

    def test_finish_leaves_every_machine_cell_as_written(self):
        """Read back from what was saved, every cell of each machine is the
        state the circuit settled, each block entity it declares stands
        there and no other, its volume and every other cell of its box is
        air, and a bench read of the box in the machine's frame pins the
        rule's own layout."""
        given = machines_copy(self.directory)
        save = MinecraftSave.load(self.directory)
        dim = save.dimension(OVERWORLD)
        for name, _ in bm.MACHINES_AT:
            placed = given[name]["placed"]
            low, high = given[name]["box"]
            written = placed.world_cells()
            with self.subTest(machine=name):
                for y in range(low[1], high[1] + 1):
                    for z in range(low[2], high[2] + 1):
                        for x in range(low[0], high[0] + 1):
                            standing = save.get_block(x, y, z, dimension=OVERWORLD)
                            want = written.get((x, y, z), BlockState.parse("minecraft:air"))
                            self.assertEqual(standing.canonical(), want.canonical(),
                                             (x, y, z))
                held = set()
                for chunk in bm._chunks(low, high):
                    placed_entities, unplaced = bm._stored_block_entities(dim, chunk,
                                                                          low, high)
                    self.assertEqual(unplaced, [])
                    held |= {cell for cell, _ in placed_entities}
                self.assertEqual(held, set(placed.world_block_entities()))
                read = bm.read_box(save, low, high, frame=placed.frame, dimension=OVERWORLD)
                self.assertEqual(read.layout_digest(), placed.layout_digest())

    def test_the_sort_feed_is_the_scenarios_own(self):
        """The puts are the sorter's scenario's, slot by slot; the counts
        every one the scenario asks but the ``first_<i>``, each once; the
        rest wait its last ``Wait``, 40."""
        rule = MACHINE_RULES["ItemSorter"]
        puts, holds, rest = bm.sort_feed(rule)
        stray = rule.stray
        first, second, third = rule.items
        lead = ItemSorter.LEAD
        self.assertEqual(puts, [(lead, stray, 3, 0), (lead, first, 64, 1),
                                (lead, second, 16, 2), (lead, first, 8, 3),
                                (lead, third, 16, 4)])
        self.assertEqual(rest, 40)
        feed = {first: 72, second: 16, third: 16}
        want = [(rule.overflow, None, 3), (rule.chests[1], second, 16),
                (rule.chests[0], first, 72), (rule.chests[2], third, 16)]
        want += [(chest, None, feed[item]) for chest, item in zip(rule.chests, rule.items)]
        for cell, item in zip(rule.filters, rule.items):
            want += [(cell, item, ItemSorter.FILTER_COUNT), (cell, None, 45)]
        want += [(cell, None, 1) for cell in rule.gates]
        want += [(cell, None, 0) for cell in rule.streams]
        want += [(lead, None, 0)]
        self.assertEqual(holds, want)
        self.assertEqual(len(set(holds)), len(holds))

    def make_machines(self, *more):
        with quiet() as out, \
                mock.patch.object(bm, "machines_world", side_effect=machines_copy) as made:
            code = bm.main(["--make-machines", *more])
        return code, out.getvalue(), made

    def test_make_machines_prints_the_command_naming_each_box_put_lever_and_tick(self):
        """The printed command: the two boxes; the sort feed put into the
        lead, slot by slot; the door's lever used, a wait of its vendored
        ``closed`` and a read ``shut``, its lever used again, a wait of its
        ``opened`` and a read ``open``; a wait of the sorter's longest
        measure and 40; every count of the sort feed; the doorway and the
        pistons at ``shut``, the doorway and the homes at ``open``; the
        door's box at ``open`` as at ``first``; vendored at
        ``machines.json``. Every argument is taken by the bench's own
        reader of it, and every put, use, count, expect and same lies in a
        printed box, as ``run_seeded`` asks before it seeds."""
        _machines_made()
        world = os.path.join(self.directory, "made")
        code, out, made = self.make_machines(world)
        self.assertEqual(code, 0, out)
        self.assertEqual(made.call_args_list, [mock.call(world)])
        given = machines_copy(os.path.join(self.directory, "again"))
        (line,) = [line.strip() for line in out.splitlines()
                   if line.strip().startswith("python tools/bench_machine.py")]
        args = bm._parser().parse_args(shlex.split(line)[2:])
        boxes = [given[name]["box"] for name, _ in bm.MACHINES_AT]
        self.assertEqual((args.world, args.seeded), (world, True))
        self.assertEqual(args.box, [[*low, *high] for low, high in boxes])
        sorter, door = given["ItemSorter"], given["PistonDoor"]
        cells = door["cells"]
        sort = machine_record("ItemSorter").measures
        toggle = machine_record("PistonDoor").measures
        self.assertEqual((toggle["closed"], toggle["opened"]), (3, 3))
        parser = bm._parser()
        puts, holds, rest = bm.sort_feed(sorter["rule"])
        self.assertEqual(bm._puts(args.put), [
            (sorter["placed"].world_cell(at), item, count, slot)
            for at, item, count, slot in puts])
        then = bm._then(args.then, parser)
        self.assertEqual(then, [
            ("use", cells["lever"]), ("wait", toggle["closed"]), ("read", "shut"),
            ("use", cells["lever"]), ("wait", toggle["opened"]), ("read", "open")])
        names = bm.read_names(then)
        self.assertEqual(names, ("first", *bm.MACHINE_READS, "last"))
        self.assertEqual(args.wait, max(sort.values()) + rest)
        self.assertEqual(args.wait, 910)
        self.assertEqual(bm._holds(args.holds), [
            (sorter["placed"].world_cell(at), item, count) for at, item, count in holds])
        leaf = BlockState.parse(str(door["rule"].leaf))
        extended = BlockState.parse("minecraft:sticky_piston[extended=true]")
        air = BlockState.parse("minecraft:air")
        expects = bm._expects(args.expect, names, parser)
        self.assertEqual(expects, [
            *(("shut", cell, leaf) for cell in cells["doorway"]),
            *(("shut", cell, extended) for cell in cells["pistons"]),
            *(("open", cell, air) for cell in cells["doorway"]),
            *(("open", cell, leaf) for cell in cells["homes"])])
        same = bm._sames(args.same, names, parser)
        self.assertEqual(same, [("first", "open", door["box"])])
        self.assertEqual(args.vendor, "fixtures/machines/seeded/machines.json")
        self.assertEqual(os.path.normpath(os.path.join(_ROOT, args.vendor)),
                         os.path.normpath(os.path.join(SEEDED_DIR, "machines.json")))
        read_boxes = [bm._box(box[:3], box[3:]) for box in args.box]
        self.assertEqual(read_boxes, boxes)
        for at, *_ in bm._puts(args.put):
            self.assertEqual(bm._box_index(read_boxes, at), 0, at)
        for verb, at in then:
            if verb == "use":
                self.assertEqual(bm._box_index(read_boxes, at), 1, at)
        for at, *_ in bm._holds(args.holds):
            self.assertEqual(bm._box_index(read_boxes, at), 0, at)
        for name, at, _ in expects:
            self.assertEqual(bm._box_index(read_boxes, at), 1, (name, at))
        for low, high in boxes:
            self.assertIn(f"--box {' '.join(str(v) for v in (*low, *high))}; ", out)
        self.assertIn("ItemSorter at run, PistonDoor at run; finish() found nothing it "
                      "refuses, and left ", out)
        self.assertIn(f"its lever at {cells['lever']}, ", out)
        self.assertIn(f"measured closed {toggle['closed']}, opened {toggle['opened']} "
                      f"ticks", out)
        self.assertIn("measured " + ", ".join(f"{k} {v}" for k, v in sorted(
            sort.items(), key=lambda item: (item[1], item[0]))) + " ticks", out)

    def test_the_measures_are_the_vendored_records_or_refused(self):
        """Each machine's measures are its family fixture's record of its
        layout facing south; refused, in this code's words: a family not
        vendored, no record of the layout, a measure that timed out, and a
        record that is no pass."""
        given = machines_copy(self.directory)
        measures = bm.machine_measures(given)
        self.assertEqual(list(measures), ["ItemSorter", "PistonDoor"])
        self.assertEqual(measures["ItemSorter"], machine_record("ItemSorter").measures)
        self.assertEqual(list(measures["ItemSorter"]),
                         list(MACHINE_RULES["ItemSorter"].measures()))
        self.assertEqual(measures["PistonDoor"], {"closed": 3, "opened": 3})
        empty = os.path.join(self.directory, "fixtures")
        os.makedirs(empty)
        with mock.patch.object(bm, "_FIXTURES", empty), \
                self.assertRaises(NBTError) as caught:
            bm.machine_measures(given)
        self.assertEqual(str(caught.exception), (
            f"fixtures/machines/sorters.json is not there: the family has not been "
            f"vendored, so no measure of it is known (python tools/probe_machines.py "
            f"--version {proven.GAME_VERSION} --family sorters)"))
        pin = given["PistonDoor"]["placed"].layout_digest()
        with mock.patch.object(bm, "_family_cases", machine_family_cases("doors", ())), \
                self.assertRaises(NBTError) as caught:
            bm.machine_measures(given)
        self.assertEqual(str(caught.exception), (
            f"fixtures/machines/doors.json holds no record of the PistonDoor machine's "
            f"layout {pin[:12]}... facing south in its scenario toggle"))
        timed_out = machine_record("PistonDoor")._replace(
            measures={"closed": 3, "opened": None})
        with mock.patch.object(bm, "_family_cases",
                               machine_family_cases("doors", [timed_out])), \
                self.assertRaises(NBTError) as caught:
            bm.machine_measures(given)
        self.assertEqual(str(caught.exception), (
            "fixtures/machines/doors.json measures opened of the PistonDoor machine as "
            "None, and its run waits a whole number of ticks, 1 or more, by it"))
        failed = machine_record("ItemSorter")._replace(verdict="fail")
        with mock.patch.object(bm, "_family_cases",
                               machine_family_cases("sorters", [failed])), \
                self.assertRaises(NBTError) as caught:
            bm.machine_measures(given)
        self.assertEqual(str(caught.exception), (
            "fixtures/machines/sorters.json records the ItemSorter machine's scenario "
            "sort as fail, not a pass"))

    def test_over_an_empty_table_it_is_refused_as_the_writer_refuses(self):
        """Over an empty verdict table the sorter is refused by the writer,
        in the writer's own words, nothing of it saved; the command line
        says so and exits 2."""
        world = os.path.join(self.directory, "world")
        with slice_tables({}), self.assertRaises(Refused) as caught:
            bm.machines_world(world)
        save = MinecraftSave.load(world)
        name, at = bm.MACHINES_AT[0]
        placed = MACHINE_RULES[name].at(*at)
        for chunk in bm._chunks(*placed.box()):
            self.assertIsNotNone(save.dimension(OVERWORLD).blocks(*chunk))
        self.assertTrue(all(save.get_block(*cell).name == "minecraft:air"
                            for cell in placed.world_cells()))
        with slice_tables({}), self.assertRaises(Refused) as writer:
            Builder(save, dimension=OVERWORLD).machine(placed, walk=False)
        self.assertEqual(str(caught.exception), str(writer.exception))
        again = os.path.join(self.directory, "again")
        with quiet() as out, slice_tables({}):
            code = bm.main(["--make-machines", again])
        self.assertEqual(code, 2, out.getvalue())
        self.assertIn(f"refused: {caught.exception}\n", out.getvalue())
        self.assertIn(f"what was made before the refusal is in {again}", out.getvalue())

    def test_measures_refused_after_the_world_is_made_say_the_world_is_saved(self):
        """A refusal of the measures comes after the world is saved, both
        machines in it, so the command line says that, and that only the
        command is missing; exit 2."""
        world = os.path.join(self.directory, "world")
        with quiet() as out, mock.patch.object(
                bm, "machine_measures", side_effect=NBTError("no measure")):
            code = bm.main(["--make-machines", world])
        self.assertEqual(code, 2, out.getvalue())
        self.assertIn("refused: no measure\n", out.getvalue())
        self.assertIn(f"the machines' world is made and saved in {world}, both "
                      f"machines in it; only the --seeded command", out.getvalue())
        self.assertNotIn("what was made before the refusal", out.getvalue())
        save = MinecraftSave.load(world)
        for name, at in bm.MACHINES_AT:
            placed = MACHINE_RULES[name].at(*at)
            self.assertTrue(any(save.get_block(*cell).name != "minecraft:air"
                                for cell in placed.world_cells()), name)

    def test_a_machine_written_below_run_is_refused_naming_its_family(self):
        real = Builder.machine

        def lowered(builder, placed, **kwargs):
            result = real(builder, placed, **kwargs)
            result.proof = result.proof._replace(level="model")
            return result

        world = os.path.join(self.directory, "world")
        with mock.patch.object(Builder, "machine", lowered), \
                self.assertRaises(NBTError) as caught:
            bm.machines_world(world)
        self.assertTrue(str(caught.exception).startswith(
            "the ItemSorter machine was written at model, "), str(caught.exception))
        self.assertTrue(str(caught.exception).endswith(
            f"and the machines' seeded run is asked only of a machine written at run: "
            f"vendor its family first (python tools/probe_machines.py --version "
            f"{proven.GAME_VERSION} --family sorters)"))
        save = MinecraftSave.load(world)
        name, at = bm.MACHINES_AT[1]
        self.assertTrue(all(save.get_block(*cell).name == "minecraft:air"
                            for cell in MACHINE_RULES[name].at(*at).world_cells()))

    def test_what_finish_finds_is_refused_and_nothing_is_saved(self):
        """What ``finish()`` finds -- a block the game will not keep, a
        machine fault, a machine not at rest, and a finding not judged that
        is no net of one of the two machines -- is refused in this code's
        words, every finding named, the nets of the two left out of it, and
        the machines are not saved."""
        real = Builder.finish

        def finding(builder, *args, **kwargs):
            found = real(builder, *args, **kwargs)
            found.unsupported.append("a torch on air")
            found.machines.append("a lamp unlit")
            found.machines_unjudged.append("a cell nobody judged")
            found.machines_not_at_rest.append("a dust that moves")
            return found

        world = os.path.join(self.directory, "world")
        with mock.patch.object(Builder, "finish", finding), \
                self.assertRaises(NBTError) as caught:
            bm.machines_world(world)
        self.assertEqual(str(caught.exception), (
            "finish() found what a machines' world must not hold: the game will not keep "
            "a torch on air; a machine fault: a lamp unlit; not at rest: a dust that "
            "moves; not judged: a cell nobody judged"))
        save = MinecraftSave.load(world)
        for name, at in bm.MACHINES_AT:
            self.assertTrue(all(save.get_block(*cell).name == "minecraft:air"
                                for cell in MACHINE_RULES[name].at(*at).world_cells()))

    def test_a_directory_that_holds_something_or_another_option_is_refused(self):
        with open(os.path.join(self.directory, "keep.txt"), "w", encoding="utf-8") as handle:
            handle.write("kept")
        listing = _listing(self.directory)
        code, out, made = self.make_machines(self.directory)
        self.assertEqual(code, 2, out)
        self.assertIn(f"refused: {self.directory} is there and is not empty: the "
                      f"machines' world is made in a new directory", out)
        self.assertEqual(made.call_args_list, [])
        self.assertEqual(_listing(self.directory), listing)
        with self.assertRaises(NBTError) as caught:
            bm.machines_world(self.directory)
        self.assertEqual(str(caught.exception), (
            f"{self.directory} is there and is not empty: the machines' world is made "
            f"in a new directory"))
        new = os.path.join(self.directory, "new")
        for more in (["--seeded"], ["--away"], ["--make-slices", new + "2"],
                     ["--wait", "100"], [self.directory]):
            with self.subTest(more=more), quiet(), \
                    contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as stopped:
                    bm.main(["--make-machines", new, *more])
                self.assertEqual(stopped.exception.code, 2)
            self.assertFalse(os.path.exists(new))
        # --make-slices with --make-machines is refused by whichever runs
        # first, and makes neither world.
        with quiet(), contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                bm.main(["--make-slices", new + "3", "--make-machines", new])
        self.assertFalse(os.path.exists(new))
        self.assertFalse(os.path.exists(new + "3"))


# -- the machines' seeded run ---------------------------------------------------

#: The machines' seeded run the test server vendored (``bm.MACHINES_VENDOR``).
MACHINES_RESULT = os.path.join(_ROOT, *bm.MACHINES_VENDOR.split("/"))


class SeededMachinesTests(unittest.TestCase):
    """The machines' seeded run the game made, judged again. The world
    ``bm.machines_world`` makes -- a padded copy of the 26.4 fixture into
    which ``Builder.machine`` wrote the item sorter of three kinds and the
    2x2 piston door at the default ``proof=``, ``finish()`` run -- was
    seeded into the game's test server by the command ``--make-machines``
    printed and worked in place: its two boxes read (``first``), the sort
    feed put into the sorter's lead, the door's lever used and the boxes
    read at its ``closed`` (``shut``), its lever used again and the boxes
    read at its ``opened`` (``open``), the sort waited out, and a last read
    (``last``); the result, less its timings, is
    ``fixtures/machines/seeded/machines.json``.

    The oracle is that file alone; until it is vendored every test here
    fails, by name, on its absence. The world is made again here by the
    function the run's world was made by (:func:`machines_copy`), and the
    run's arguments are those ``bm.machines_command`` prints for it, read by
    the bench's own readers: so the first read is held byte for byte to
    what the writer stores now, the sort to the counts its scenario holds
    it to, and the door's motion to what the game did then. The run reads
    counts and states, never a tick of the sort, so nothing here says which
    of the sorter's hoppers the game ticked first."""

    @classmethod
    def setUpClass(cls):
        cls.text = None
        if os.path.exists(MACHINES_RESULT):
            with open(MACHINES_RESULT, encoding="utf-8") as handle:
                cls.text = handle.read()
        cls.directory = tempfile.mkdtemp(prefix="bench-machines-seeded-")
        cls.addClassCleanup(shutil.rmtree, cls.directory, ignore_errors=True)
        cls.given = machines_copy(cls.directory)
        cls.save = MinecraftSave.load(cls.directory)
        cls.measures = bm.machine_measures(cls.given)
        parser = bm._parser()
        command = bm.machines_command(cls.directory, cls.given, cls.measures)
        cls.args = parser.parse_args(shlex.split(command)[2:])
        cls.then = bm._then(cls.args.then, parser)
        cls.names = bm.read_names(cls.then)
        cls.boxes = [bm._box(box[:3], box[3:]) for box in cls.args.box]
        cls.puts = bm._puts(cls.args.put)
        cls.holds = bm._holds(cls.args.holds)
        cls.expects = bm._expects(cls.args.expect, cls.names, parser)
        cls.same = bm._sames(cls.args.same, cls.names, parser)
        cls.index = {name: index for index, (name, _) in enumerate(bm.MACHINES_AT)}
        cls.sorter = cls.given["ItemSorter"]["cells"]
        cls.door = cls.given["PistonDoor"]["cells"]
        cls.rule = cls.given["ItemSorter"]["rule"]
        cls.leaf = str(cls.given["PistonDoor"]["rule"].leaf)

    def setUp(self):
        if self.text is None:
            self.fail(f"{bm.MACHINES_VENDOR} is not there: the machines' seeded run "
                      f"has not been vendored (python tools/bench_machine.py "
                      f"--make-machines DIR, then the --seeded command it prints)")
        self.result = json.loads(self.text)

    def shot(self, name, word) -> dict:
        return self.result["snapshots"][f"{word}_{self.index[name]}"]

    def cells(self, name, word) -> dict:
        return bm._snapshot_cells(self.shot(name, word))

    def held(self, word, cell) -> list:
        """``[(item, count, custom name or None)]`` the sorter's container at
        ``cell`` holds in the read ``word``, slot order."""
        tag = parse_snbt(self.shot("ItemSorter", word)["block_entities"][
            ",".join(str(c) for c in cell)])
        found = []
        for stack in tag.get("Items") or []:
            components = stack.get("components") or {}
            name = components.get("minecraft:custom_name")
            found.append((str(stack["id"]), int(stack.get("count", 1)),
                          None if name is None else to_snbt(name)))
        return found

    def faults(self, **changed) -> list:
        asked = {"holds": self.holds, "then": self.then, "expects": self.expects,
                 "same": self.same, **changed}
        return bm.seeded_faults(self.result, self.save, self.boxes,
                                dimension=OVERWORLD, **asked)

    def test_the_vendored_result_is_the_seeded_run_the_command_names(self):
        """The result is what the bench vendors of the seeded run of the
        printed command: a file ``seeded/`` may hold (:data:`SEEDED_FILES`);
        its id and dimension, no timing kept; each event the step the bench
        handed the driver, in order -- each box's chunks forced, the five
        puts done into the lead, each use finding the door's lever and
        pulling it, off and then on -- a snapshot of each box at each of
        the four reads, the whole box; and no entity in any box in any
        read, as the world stores none."""
        self.assertIn(os.path.basename(MACHINES_RESULT), SEEDED_FILES)
        self.assertEqual((self.result["id"], self.result["dimension"]),
                         (bm.SEEDED_ID, OVERWORLD))
        self.assertEqual(bm.seeded_record(self.result), self.result)
        self.assertEqual(self.names, ("first", "shut", "open", "last"))
        self.assertEqual(self.boxes,
                         [self.given[name]["box"] for name, _ in bm.MACHINES_AT])
        steps = [step for step in bm.seeded_steps(self.boxes, puts=self.puts,
                                                  then=self.then, wait=self.args.wait)
                 if step["op"] not in ("snapshot_abs", "wait")]
        events = self.result["events"]
        self.assertEqual([event["op"] for event in events], [step["op"] for step in steps])
        for order, (event, step) in enumerate(zip(events, steps)):
            with self.subTest(event=order, op=event["op"]):
                for key in sorted(set(event) & set(step)):
                    self.assertEqual(event[key], step[key], key)
        puts = [(tuple(event["at"]), event["item"], event["count"], event["done"])
                for event in events if event["op"] == "put_abs"]
        self.assertEqual(puts, [(at, item, count, True)
                                for at, item, count, _ in self.puts])
        self.assertEqual({at for at, *_ in puts}, {self.sorter["lead"]})
        pulls = [(tuple(event["at"]), event["pulled"],
                  BlockState.parse(event["state"]).name,
                  BlockState.parse(event["state"]).properties["powered"])
                 for event in events if event["op"] == "pull_abs"]
        self.assertEqual(pulls, [
            (self.door["lever"], True, "minecraft:lever", "false"),
            (self.door["lever"], True, "minecraft:lever", "true")])
        self.assertEqual(sorted(self.result["snapshots"]),
                         sorted(f"{word}_{index}" for index in range(len(self.boxes))
                                for word in self.names))
        for word in self.names:
            for index, (low, high) in enumerate(self.boxes):
                with self.subTest(snapshot=f"{word}_{index}"):
                    shot = self.result["snapshots"][f"{word}_{index}"]
                    self.assertEqual((shot["from"], shot["to"]), (list(low), list(high)))
                    self.assertEqual(len(shot["cells"]), (high[0] - low[0] + 1)
                                     * (high[1] - low[1] + 1) * (high[2] - low[2] + 1))
        reads = [event for event in events if event["op"] == "entities_abs"]
        self.assertEqual(len(reads), len(self.names) * len(self.boxes))
        self.assertEqual([event["entities"] for event in reads], [[]] * len(reads))

    def test_seeded_faults_finds_nothing_again_and_finds_what_is_asked_otherwise(self):
        """The judge the run was held by finds nothing in the game's result
        over the world made again, with every count, expect and same the
        command asked. Asked otherwise, it finds what the game held, in
        this code's words: none in the first chest where the game holds 72;
        the doorway open at ``shut``; and the door's box at ``shut`` as at
        ``first``."""
        self.assertEqual(self.faults(), [])
        chest = self.sorter["chests"][0]
        self.assertEqual(self.faults(holds=[(chest, None, 0)]), [
            f"{chest}: 0 of any item was asked, and the game's last snapshot holds 72"])
        cell = self.door["doorway"][0]
        air = BlockState.parse("minecraft:air")
        held = BlockState.parse(self.cells("PistonDoor", "shut")[cell])
        self.assertEqual(self.faults(expects=[("shut", cell, air)]), [
            f"{cell}: --expect asked {air} in the read shut, and the game held {held} "
            f"there"])
        low, high = self.given["PistonDoor"]["box"]
        (fault,) = self.faults(same=[("first", "shut", (low, high))])
        self.assertTrue(fault.startswith(
            f"the box {low}..{high} in the read shut is not as in the read first: "), fault)
        self.assertIn(f"{cell} minecraft:air in first, {self.leaf} in shut", fault)

    def test_the_first_read_is_byte_for_byte_what_the_writer_stored(self):
        """Before the puts or any use, the game held each box as the writer
        stored it, byte for byte: every cell's state the game's own text of
        the state stored there, and that state the one the circuit settled,
        air where it writes none; every block entity stored in a box, less
        the keys a chunk adds (:data:`_CHUNK_KEYS`), the game's text of it --
        the sorter's ten hoppers, four chests and three comparators, the
        door holding none."""
        dim = self.save.dimension(OVERWORLD)
        compared = {"cells": 0, "block entities": 0}
        for name, _ in bm.MACHINES_AT:
            low, high = self.given[name]["box"]
            written = self.given[name]["placed"].world_cells()
            with self.subTest(machine=name):
                for cell, text in sorted(self.cells(name, "first").items(),
                                         key=lambda item: bm._yzx(item[0])):
                    stored = self.save.get_block(*cell, dimension=OVERWORLD)
                    self.assertEqual(str(stored.canonical()), text, cell)
                    want = written.get(cell, BlockState.parse("minecraft:air"))
                    self.assertEqual(stored.canonical(), want.canonical(), cell)
                    compared["cells"] += 1
                stored = {}
                for chunk in bm._chunks(low, high):
                    placed, unplaced = bm._stored_block_entities(dim, chunk, low, high)
                    self.assertEqual(unplaced, [])
                    stored.update(placed)
                texts = self.shot(name, "first")["block_entities"]
                self.assertEqual(sorted(texts), sorted(
                    ",".join(str(c) for c in cell) for cell in stored))
                for cell, tag in sorted(stored.items()):
                    game = texts[",".join(str(c) for c in cell)]
                    self.assertEqual(to_snbt(parse_snbt(game)), game, cell)
                    self.assertEqual(to_snbt(TagCompound(
                        (key, value) for key, value in tag.items()
                        if key not in _CHUNK_KEYS)), game, cell)
                    compared["block entities"] += 1
        self.assertEqual(compared, {"cells": sum(
            len(self.result["snapshots"][f"first_{index}"]["cells"])
            for index in range(len(self.boxes))), "block entities": 17})
        self.assertEqual(self.shot("PistonDoor", "first")["block_entities"], {})

    def test_every_item_lands_where_its_kind_goes_and_the_line_comes_to_rest(self):
        """At the first read every chest is empty, each filter holds 41 of
        its kind and four sticks named ``filter``, each gate one of its
        kind, the lead and the stream hoppers nothing. At the last, each
        kind's chest holds its whole feed and nothing else -- 72 of the
        first, 16 of the second and of the third -- the overflow chest the
        three strays, and the line is as it was: each filter 41 and its
        sticks, each gate one, the lead and the stream hoppers empty, and
        every state of the sorter's box as at the first read."""
        rule, cells = self.rule, self.sorter
        first, second, third = rule.items
        sticks = [(stock.FILTER, 1, to_snbt(TagString(ItemSorter.FILTER_NAME)))] * 4
        for word in ("first", "last"):
            with self.subTest(read=word):
                for cell, item in zip(cells["filters"], rule.items):
                    self.assertEqual(self.held(word, cell),
                                     [(item, ItemSorter.FILTER_COUNT, None), *sticks])
                for cell, item in zip(cells["gates"], rule.items):
                    self.assertEqual(self.held(word, cell), [(item, 1, None)])
                for cell in (cells["lead"], *cells["streams"]):
                    self.assertEqual(self.held(word, cell), [])
        for cell in (*cells["chests"], cells["overflow"]):
            self.assertEqual(self.held("first", cell), [])

        def totals(cell):
            found = {}
            for item, count, _ in self.held("last", cell):
                found[item] = found.get(item, 0) + count
            return found

        self.assertEqual([totals(cell) for cell in cells["chests"]],
                         [{first: 72}, {second: 16}, {third: 16}])
        self.assertEqual(totals(cells["overflow"]), {rule.stray: 3})
        self.assertEqual(self.cells("ItemSorter", "last"),
                         self.cells("ItemSorter", "first"))

    def test_the_door_shuts_at_its_closed_and_opens_at_its_opened(self):
        """The door's lever was used and the boxes read at its vendored
        ``closed`` of 3 (``shut``), its lever used again and the boxes read
        at its ``opened`` of 3 (``open``). At ``first`` the doorway was air,
        each leaf at home, each piston retracted and the lever off; at
        ``shut`` each doorway cell the leaf block, each piston extended
        with its head where its leaf rests, the lever on, and no block
        entity left in the box; at ``open`` and at ``last`` the box as at
        ``first``, cell for cell, block entity and entity."""
        toggle = machine_record("PistonDoor").measures
        self.assertEqual(self.measures["PistonDoor"], toggle)
        self.assertEqual(self.then, [
            ("use", self.door["lever"]), ("wait", toggle["closed"]), ("read", "shut"),
            ("use", self.door["lever"]), ("wait", toggle["opened"]), ("read", "open")])
        lever = self.door["lever"]
        first = self.cells("PistonDoor", "first")
        self.assertEqual([first[cell] for cell in self.door["doorway"]],
                         ["minecraft:air"] * 4)
        self.assertEqual([first[cell] for cell in self.door["homes"]], [self.leaf] * 4)
        self.assertEqual([BlockState.parse(first[cell]).properties["extended"]
                          for cell in self.door["pistons"]], ["false"] * 4)
        self.assertEqual(BlockState.parse(first[lever]).properties["powered"], "false")

        shut = self.cells("PistonDoor", "shut")
        self.assertEqual([shut[cell] for cell in self.door["doorway"]], [self.leaf] * 4)
        self.assertEqual([BlockState.parse(shut[cell]).name
                          for cell in self.door["pistons"]],
                         ["minecraft:sticky_piston"] * 4)
        self.assertEqual([BlockState.parse(shut[cell]).properties["extended"]
                          for cell in self.door["pistons"]], ["true"] * 4)
        self.assertEqual([BlockState.parse(shut[cell]).name for cell in self.door["homes"]],
                         ["minecraft:piston_head"] * 4)
        self.assertEqual(BlockState.parse(shut[lever]).properties["powered"], "true")
        self.assertEqual(self.shot("PistonDoor", "shut")["block_entities"], {})

        reads, faults = bm._entity_reads(self.result, self.boxes, self.names)
        self.assertEqual(faults, [])
        at = self.index["PistonDoor"]
        for word in ("open", "last"):
            with self.subTest(read=word):
                self.assertEqual(self.cells("PistonDoor", word), first)
                self.assertEqual(self.shot("PistonDoor", word)["block_entities"],
                                 self.shot("PistonDoor", "first")["block_entities"])
                self.assertEqual(reads[word][at], reads["first"][at])


# --------------------------------------------------------------------------
# The clocks' world
# --------------------------------------------------------------------------

#: The catalog samples the clocks' world writes, by name, each named here
#: rather than read through the code under test.
CLOCK_RULES = {
    "SwitchedLights": SwitchedLights(4, casing="minecraft:stone"),
    "RepeaterClock": RepeaterClock((4, 4), casing="minecraft:stone"),
    "HopperClock": HopperClock(5, casing="minecraft:stone"),
    "NightLights": NightLights(5),
    "DaylightClock": DaylightClock(casing="minecraft:stone")}
#: Where the clocks' seeded run is vendored.
CLOCKS_RESULT = os.path.join(_ROOT, *bm.CLOCKS_VENDOR.split("/"))
#: The clocks' world ``bm.clocks_world`` makes under the shipped tables,
#: once a process: ``(listing, given)``.
_CLOCKS: dict = {}


def _clocks_made() -> tuple:
    if not _CLOCKS:
        made = tempfile.mkdtemp(prefix="bench-clocks-made-")
        try:
            world = os.path.join(made, "world")
            given = bm.clocks_world(world)
            _CLOCKS["made"] = (_listing(world), given)
        finally:
            shutil.rmtree(made, ignore_errors=True)
    return _CLOCKS["made"]


def clocks_copy(directory) -> dict:
    """The clocks' world, as ``bm.clocks_world`` makes it under the shipped
    tables, written into ``directory``, and what that call gave; made once
    a process and written out afresh for every caller."""
    (folders, files), given = _clocks_made()
    for folder in folders:
        os.makedirs(os.path.join(directory, folder), exist_ok=True)
    for relative, data in files:
        with open(os.path.join(directory, relative), "wb") as handle:
            handle.write(data)
    return given


def lamp_waves(then, expects, lever, lamps) -> list:
    """``[(use, tick, cell, lit)]``: each expectation of a clocks' command
    at one of ``lamps``, in order, at the tick after the use of ``lever``
    before its read, those uses counted from 1 -- ``(0, 0)`` for ``first``,
    before any -- the ticks the run reads each lamp at, worked out from the
    steps alone."""
    uses, tick, at = 0, 0, {"first": (0, 0)}
    for verb, value in then:
        if verb == "use" and value == lever:
            uses, tick = uses + 1, 0
        elif verb == "wait":
            tick += value
        elif verb == "read":
            at[value] = (uses, tick)
    return [(*at[name], cell, state.properties["lit"]) for name, cell, state in expects
            if cell in lamps]


class ClockStepsTests(unittest.TestCase):
    """``clock_steps``: a levered machine's own scenario as the steps of a
    seeded run, each at the scenario's tick, over the machine stood
    unturned; and what it refuses."""

    LIGHTS = SwitchedLights(1, casing="minecraft:stone")
    AT = (100, 70, 200)

    def placed(self):
        return self.LIGHTS.at(*self.AT)

    def test_each_step_lands_at_its_tick_and_a_tick_is_read_once(self):
        """A use and a wait are steps of their own; the expectations of one
        tick are one read, ``first`` before any use or wait; a snapshot is
        the read of its tick, and an ``Unchanged`` the read of its tick held
        the same as the snapshot's, never a second read at one tick; a wake
        before anything moves, and a sample, are left out."""
        placed = self.placed()
        lamp, lever = (0, 3, 1), SwitchedLights.LEVER
        world_lamp, world_lever = placed.world_cell(lamp), placed.world_cell(lever)
        scenario = Scenario("on_off", (
            Snapshot("rest"), Wake(), Expect(lamp, {"lit": "false"}), Use(lever),
            Sample([lamp], every=1, ticks=10, name="wave"), Wait(3),
            Expect(lamp, {"lit": "false"}), Wait(1), Expect(lamp, {"lit": "true"}),
            Snapshot("on"), Wait(2), Use(lever), Wait(8),
            Expect(lamp, {"lit": "false"}), Unchanged("rest"), Wait(5)))
        then, expects, same, holds = bm.clock_steps("lights", placed, scenario)
        self.assertEqual(then, [
            ("use", world_lever), ("wait", 3), ("read", "lights_1"), ("wait", 1),
            ("read", "lights_2"), ("wait", 2), ("use", world_lever), ("wait", 8),
            ("read", "lights_3"), ("wait", 5)])
        lamp_off = "minecraft:redstone_lamp[lit=false]"
        self.assertEqual(expects, [
            ("first", world_lamp, lamp_off), ("lights_1", world_lamp, lamp_off),
            ("lights_2", world_lamp, "minecraft:redstone_lamp[lit=true]"),
            ("lights_3", world_lamp, lamp_off)])
        self.assertEqual(same, [("first", "lights_3", placed.box())])
        self.assertEqual(holds, [])

    def test_a_count_after_the_last_use_is_asked_of_the_last_read_and_no_other(self):
        """The hopper clock's own scenario: its counts at the third rise and
        before its lever is pushed back are left out, since the run counts
        only at its last read; those after the last use, A holding every
        item and B none, are asked there, once each; and its box at rest is
        held to ``first``, block entities with it."""
        rule = CLOCK_RULES["HopperClock"]
        placed = rule.at(*self.AT)
        (scenario,) = rule.scenarios()
        then, expects, same, holds = bm.clock_steps("hopper", placed, scenario)
        self.assertEqual(holds, [(placed.world_cell(rule.A), rule.item, rule.items),
                                 (placed.world_cell(rule.B), rule.item, 0)])
        self.assertEqual(len([step for step in scenario.steps if isinstance(step, Holds)]),
                         7)
        reads = [value for verb, value in then if verb == "read"]
        self.assertEqual(same, [("first", reads[-1], placed.box())])
        self.assertEqual([value for verb, value in then if verb == "use"],
                         [placed.world_cell(rule.LEVER)] * 2)
        # Every expectation is the lamp's, at each edge the rule names,
        # and at rest before the lever and after it is pushed back.
        lamp = placed.world_cell(rule.LAMP)
        waves = lamp_waves(then, [(name, cell, BlockState.parse(text))
                                  for name, cell, text in expects],
                           placed.world_cell(rule.LEVER), {lamp})
        self.assertEqual([(use, tick, lit) for use, tick, cell, lit in waves
                          if cell == lamp and use == 1],
                         [(1, tick, str(lit).lower()) for tick, lit in rule.edges()])
        # Pushed back, it is held at rest by its box, not by its lamp.
        self.assertEqual([wave for wave in waves if wave[0] == 2], [])

    def test_what_no_seeded_step_takes_is_refused(self):
        placed = self.placed()
        lamp, lever = (0, 3, 1), SwitchedLights.LEVER
        for steps, words in (
                ((Use(lever), Wait(2), Expect(lamp, {"lit": "true"}, within=4)),
                 "asks a state within 4 ticks, and a seeded read is taken at one tick"),
                ((Use(lever), Wait(2), Wake(changes=1)),
                 "wakes its box after a use or a wait, which no seeded step does"),
                ((SetTime(18000), Wait(2), Expect(lamp, {"lit": "true"})),
                 "takes a SetTime step, which the clocks' seeded run does not take"),
                ((Use("switch"), Wait(2)), "'s use names 'switch', not a cell")):
            with self.subTest(words=words), self.assertRaises(NBTError) as caught:
                bm.clock_steps("lights", placed, Scenario("x", steps))
            self.assertIn(words, str(caught.exception))
        # A scenario refuses this itself; a sequence of steps handed over
        # otherwise is refused here too.
        with self.assertRaises(NBTError) as caught:
            bm.clock_steps("lights", placed, SimpleNamespace(
                name="x", steps=(Use(lever), Wait(2), Unchanged("rest"))))
        self.assertIn("holds its box to the snapshot 'rest', which it has not taken",
                      str(caught.exception))
        # A wake after a use is refused whatever was read at its tick, a
        # wake that asserts changes as much as one that does not.
        woken = "wakes its box after a use or a wait, which no seeded step does"
        for steps in ((Use(lever), Wait(2), Expect(lamp, {"lit": "true"}), Wake()),
                      (Use(lever), Wait(2), Snapshot("a"), Wake(), Unchanged("a")),
                      (Use(lever), Wait(2), Snapshot("a"), Wake(changes=3))):
            with self.subTest(steps=steps), self.assertRaises(NBTError) as caught:
                bm.clock_steps("lights", placed, SimpleNamespace(name="x", steps=steps))
            self.assertIn(woken, str(caught.exception))
        # Two counts of one cell and item after the last use, which the one
        # last read cannot both hold; the same count twice is asked once.
        hopper = (0, 0, 0)
        with self.assertRaises(NBTError) as caught:
            bm.clock_steps("lights", placed, SimpleNamespace(name="x", steps=(
                Use(lever), Wait(2), Holds(hopper, "minecraft:iron_nugget", 2),
                Wait(8), Holds(hopper, "minecraft:iron_nugget", 0))))
        self.assertIn("as 2 and as 0 after its last use", str(caught.exception))
        *_, holds = bm.clock_steps("lights", placed, SimpleNamespace(name="x", steps=(
            Use(lever), Wait(2), Holds(hopper, "minecraft:iron_nugget", 2),
            Wait(8), Holds(hopper, "minecraft:iron_nugget", 2))))
        self.assertEqual(holds, [(placed.world_cell(hopper), "minecraft:iron_nugget", 2)])
        (scenario,) = self.LIGHTS.scenarios()
        turned = self.LIGHTS.turned(Frame(self.AT, "east"))
        with self.assertRaises(NBTError) as caught:
            bm.clock_steps("lights", turned, scenario)
        self.assertIn("in the cells of the unturned machine", str(caught.exception))


class ClocksWorldTests(unittest.TestCase):
    """``clocks_world`` and ``--make-clocks``, under the shipped tables,
    which hold the lights' and the clocks' verdicts: the switched lights,
    the repeater clock, the hopper clock, the night lights and the daylight
    clock written at ``run`` at interior sites, under open sky, each inside
    one chunk and its box apart from the others; ``finish()`` leaving every
    machine cell as written and nothing it refuses, the clocks' nets and the
    detectors' power kept by machine; the ``--seeded`` command printed, each
    lever worked at its own scenario's ticks and the sky's machines read by
    night and by day, taken by the bench's own readers of each argument, and
    its dry form planned with no game; and refused as the writer refuses, or
    in this code's words."""

    def setUp(self):
        self.directory = tempfile.mkdtemp(prefix="bench-clocks-")
        self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)

    def test_the_five_are_written_at_run_under_open_sky_each_inside_one_chunk(self):
        given = clocks_copy(self.directory)
        self.assertEqual(list(given), list(CLOCK_RULES))
        self.assertEqual(list(given), [name for name, _ in bm.CLOCKS_AT])
        save = MinecraftSave.load(self.directory)
        for name, at in bm.CLOCKS_AT:
            with self.subTest(machine=name):
                made = given[name]
                self.assertEqual(made["rule"], CLOCK_RULES[name])
                entry = next(e for e in catalog.RULES if e.rule == name)
                self.assertIn(made["rule"], catalog.samples(entry))
                self.assertEqual(made["placed"], CLOCK_RULES[name].at(*at))
                self.assertEqual(made["result"].proof.level, "run")
                self.assertEqual(made["result"].proof.reason, "")
                self.assertEqual(made["box"], made["placed"].box())
                low, high = made["placed"].box(volume=False)
                size = tuple(b - a + 1 for a, b in zip(low, high))
                self.assertTrue(sc.hash_class(made["placed"].corner(), size).interior)
                # Inside one chunk, so the writer names no border.
                self.assertEqual((low[0] >> 4, low[2] >> 4), (high[0] >> 4, high[2] >> 4))
                self.assertEqual([line for line in made["result"].unjudged
                                  if "chunk border" in line], [])
                # Under open sky: every cell over each detector to the
                # world's top is air.
                for cell, state in made["placed"].world_cells().items():
                    if state.name == "minecraft:daylight_detector":
                        x, y, z = cell
                        self.assertEqual({save.get_block(x, above, z).name
                                          for above in range(y + 1, 320)},
                                         {"minecraft:air"})
                # What finish() left not judged: each clock's own net, a
                # loop, and each detector's power; nothing of the lights.
                prefix = f"machine {made['placed'].name!r}: not judged: "
                kinds = sorted("net" if line[len(prefix):].startswith("net clock: ")
                               else "detector" for line in made["unjudged"])
                for line in made["unjudged"]:
                    self.assertTrue(line.startswith(prefix), line)
                self.assertEqual(kinds, {"SwitchedLights": [], "RepeaterClock": ["net"],
                                         "HopperClock": ["net"],
                                         "NightLights": ["detector"],
                                         "DaylightClock": ["detector"]}[name])
        boxes = [given[name]["placed"].box(volume=False) for name, _ in bm.CLOCKS_AT]
        for i, (a0, a1) in enumerate(boxes):
            for b0, b1 in boxes[i + 1:]:
                apart = max(max(b0[k] - a1[k], a0[k] - b1[k]) - 1 for k in range(3))
                self.assertGreaterEqual(apart, 3, (a0, a1, b0, b1))
        self.assertEqual(given["HopperClock"]["cells"], {
            "lever": given["HopperClock"]["placed"].world_cell(HopperClock.LEVER),
            "lamp": given["HopperClock"]["placed"].world_cell(HopperClock.LAMP),
            "a": given["HopperClock"]["placed"].world_cell(HopperClock.A),
            "b": given["HopperClock"]["placed"].world_cell(HopperClock.B)})

    def test_finish_leaves_every_machine_cell_as_written(self):
        """Read back from what was saved, every cell of each box is the
        state the circuit settled, and air where it writes none."""
        given = clocks_copy(self.directory)
        save = MinecraftSave.load(self.directory)
        air = BlockState.parse("minecraft:air")
        for name, _ in bm.CLOCKS_AT:
            written = given[name]["placed"].world_cells()
            (x0, y0, z0), (x1, y1, z1) = given[name]["box"]
            with self.subTest(machine=name):
                for x in range(x0, x1 + 1):
                    for y in range(y0, y1 + 1):
                        for z in range(z0, z1 + 1):
                            self.assertEqual(save.get_block(x, y, z).canonical(),
                                             written.get((x, y, z), air).canonical(),
                                             (x, y, z))

    def make_clocks(self, *more):
        with quiet() as out, \
                mock.patch.object(bm, "clocks_world", side_effect=clocks_copy) as made:
            code = bm.main(["--make-clocks", *more])
        return code, out.getvalue(), made

    def printed(self):
        """``(world, given, args, then)``: the clocks' world written to a
        directory, and the command ``--make-clocks`` printed for it, read by
        the bench's own parser and ``--then`` reader."""
        world = os.path.join(self.directory, "made")
        code, out, made = self.make_clocks(world)
        self.assertEqual(code, 0, out)
        self.assertEqual(made.call_args_list, [mock.call(world)])
        given = clocks_copy(os.path.join(self.directory, "again"))
        (line,) = [line.strip() for line in out.splitlines()
                   if line.strip().startswith("python tools/bench_machine.py")]
        self.assertEqual(line, bm.clocks_command(world, given))
        parser = bm._parser()
        args = parser.parse_args(shlex.split(line)[2:])
        return world, given, args, bm._then(args.then, parser), out

    def test_make_clocks_works_each_lever_by_its_scenario_and_reads_the_sky_twice(self):
        """The printed command: the five boxes; each levered machine's own
        scenario as ``clock_steps`` gives it, in the order of
        :data:`bm.CLOCKS_LEVERED`, each lamp read at the ticks its rule
        names, each box held at rest to ``first`` and the hopper clock's
        items home; then the clock set to 18000, 40 ticks and a read
        ``night``, set back to 6000, 40 ticks and a read ``day``; every
        night light lit and its detector at 11 by night, the daylight clock
        as its night stand holds it, both dark and at 0 by day and their
        boxes as at ``first``; a wait of 20; vendored at ``clocks.json``.
        Every argument is taken by the bench's own reader of it, and every
        use, count, expect and same lies in a printed box."""
        _clocks_made()
        world, given, args, then, out = self.printed()
        names = bm.read_names(then)
        parser = bm._parser()
        boxes = [bm._box(box[:3], box[3:]) for box in args.box]
        self.assertEqual((args.world, args.seeded, args.vendor, args.wait),
                         (world, True, bm.CLOCKS_VENDOR, bm.SEEDED_WAIT))
        self.assertEqual(boxes, [given[name]["box"] for name, _ in bm.CLOCKS_AT])
        self.assertEqual(args.put, [])
        expects = bm._expects(args.expect, names, parser)
        same = bm._sames(args.same, names, parser)
        holds = bm._holds(args.holds)
        want_then, want_expects, want_same, want_holds = [], [], [], []
        for name, scenario_name, prefix in bm.CLOCKS_LEVERED:
            rule, placed = given[name]["rule"], given[name]["placed"]
            (scenario,) = rule.scenarios()
            self.assertEqual(scenario.name, scenario_name)
            steps = bm.clock_steps(prefix, placed, scenario)
            want_then += steps[0]
            want_expects += steps[1]
            want_same += steps[2]
            want_holds += steps[3]
        self.assertEqual([name for name, _, _ in bm.CLOCKS_LEVERED],
                         ["SwitchedLights", "RepeaterClock", "HopperClock"])
        self.assertEqual(then, want_then + [
            ("time", 18000), ("wait", 40), ("read", "night"),
            ("time", 6000), ("wait", 40), ("read", "day")])
        self.assertEqual((bm.CLOCKS_NIGHT, bm.CLOCKS_DAY, bm.CLOCKS_SKY_WAIT),
                         (18000, 6000, 40))
        self.assertEqual(NightLights.MIDNIGHT, (bm.CLOCKS_NIGHT, DaylightClock.NIGHT_POWER))
        self.assertEqual(gh.BENCH_CLOCK, bm.CLOCKS_DAY)
        self.assertEqual([(name, cell, str(state)) for name, cell, state in expects
                          if not name.startswith(("night", "day"))],
                         [(name, cell, str(BlockState.parse(text)))
                          for name, cell, text in want_expects])
        hopper = given["HopperClock"]
        self.assertEqual(holds, want_holds)
        self.assertEqual(holds, [(hopper["cells"]["a"], stock.COUNTER, 5),
                                 (hopper["cells"]["b"], stock.COUNTER, 0)])
        self.assertEqual(same, want_same + [
            ("first", "day", given["NightLights"]["box"]),
            ("first", "day", given["DaylightClock"]["box"])])
        # Each lever's lamps at its own rule's ticks.
        for name, _, prefix in bm.CLOCKS_LEVERED:
            with self.subTest(machine=name):
                rule, cells = given[name]["rule"], given[name]["cells"]
                lamps = cells.get("lamps") or (cells["lamp"],)
                waves = lamp_waves(then, expects, cells["lever"], set(lamps))
                if name == "SwitchedLights":
                    want = [(use, tick, lamp, lit) for use, tick, lit in (
                        (1, 3, "false"), (1, 4, "true"), (2, 7, "true"), (2, 8, "false"))
                        for lamp in lamps]
                    self.assertEqual(waves, [(0, 0, lamp, "false") for lamp in lamps]
                                     + want)
                else:
                    first = [(use, tick, lit) for use, tick, _, lit in waves if use == 1]
                    self.assertEqual(first, [(1, tick, str(lit).lower())
                                             for tick, lit in rule.edges()])
                    self.assertEqual({cell for _, _, cell, _ in waves}, {cells["lamp"]})
                    # Pushed back, the repeater clock's lamp is read dark
                    # once it has settled; the hopper clock is held at rest
                    # by its box and its counts.
                    self.assertEqual([(use, tick, lit) for use, tick, _, lit in waves
                                      if use == 2],
                                     [(2, rule.settle(), "false")]
                                     if name == "RepeaterClock" else [])
                    self.assertEqual([(use, tick) for use, tick, _, _ in waves
                                      if use == 0], [(0, 0)])
        # By night and by day.
        lights, daylight = given["NightLights"]["cells"], given["DaylightClock"]
        sky = {(name, cell): str(state) for name, cell, state in expects
               if name in ("night", "day")}
        night = CLOCK_RULES["DaylightClock"].night().at(*dict(bm.CLOCKS_AT)["DaylightClock"])
        want = {("night", lights["detector"]):
                "minecraft:daylight_detector[inverted=true,power=11]",
                ("day", lights["detector"]):
                "minecraft:daylight_detector[inverted=true,power=0]",
                ("day", daylight["cells"]["detector"]):
                "minecraft:daylight_detector[inverted=true,power=0]",
                ("day", daylight["cells"]["repeater"]): "minecraft:repeater[powered=false]",
                ("day", daylight["cells"]["lamp"]): "minecraft:redstone_lamp[lit=false]"}
        for lamp in lights["lamps"]:
            want[("night", lamp)] = "minecraft:redstone_lamp[lit=true]"
            want[("day", lamp)] = "minecraft:redstone_lamp[lit=false]"
        for cell, state in night.world_cells().items():
            want[("night", cell)] = str(state)
        self.assertEqual(sky, want)
        self.assertEqual(night.world_cells()[daylight["cells"]["repeater"]].properties[
            "powered"], "true")
        # Each use, count, expect and same lies in a printed box.
        for verb, value in then:
            if verb == "use":
                self.assertIsNotNone(bm._box_index(boxes, value), value)
        for cell, _, _ in holds:
            self.assertIsNotNone(bm._box_index(boxes, cell), cell)
        for _, cell, _ in expects:
            self.assertIsNotNone(bm._box_index(boxes, cell), cell)
        for _, _, box in same:
            self.assertIn(box, boxes)
        self.assertIn("SwitchedLights at run, RepeaterClock at run, HopperClock at run, "
                      "NightLights at run, DaylightClock at run; finish() found nothing "
                      "it refuses, and left 4 findings not judged", out)

    def test_the_dry_form_of_the_printed_command_plans_without_a_game(self):
        """The printed command with ``--dry-run``, the installed game's
        version patched to the shipped table's: exit 0, every step of
        :func:`bm.seeded_steps` printed and nothing launched -- two clock
        settings among them, night then day -- and nothing written."""
        world, given, args, then, _ = self.printed()
        line = bm.clocks_command(world, given)
        listing = _listing(world)

        def launched(*_, **__):
            raise AssertionError("a dry run launched the game")

        with mock.patch.object(pm, "read_version", return_value=dict(VERSION)), \
                mock.patch.object(gh, "run", launched), quiet() as out:
            code = bm.main(shlex.split(line)[2:] + ["--dry-run"])
        self.assertEqual(code, 0, out.getvalue())
        printed = [json.loads(text.strip()) for text in out.getvalue().splitlines()
                   if text.startswith("  {")]
        boxes = [bm._box(box[:3], box[3:]) for box in args.box]
        self.assertEqual(printed, bm.seeded_steps(boxes, then=then, wait=args.wait))
        self.assertEqual([step for step in printed if step["op"] == "set_time"],
                         [{"op": "set_time", "time": 18000}, {"op": "set_time", "time": 6000}])
        self.assertEqual(len([step for step in printed if step["op"] == "snapshot_abs"]),
                         len(bm.read_names(then)) * len(boxes))
        self.assertIn(f"seeded: 5 boxes in {OVERWORLD}, 1 file seeded, 0 puts, "
                      f"{len(then)} steps after them, a wait of 20 ticks", out.getvalue())
        self.assertTrue(out.getvalue().endswith("a dry run: nothing run, nothing written\n"))
        self.assertEqual(_listing(world), listing)

    def test_a_machine_written_below_run_is_refused_naming_its_family(self):
        real = Builder.machine

        def lowered(builder, placed, **kwargs):
            result = real(builder, placed, **kwargs)
            result.proof = result.proof._replace(level="model")
            return result

        world = os.path.join(self.directory, "world")
        with mock.patch.object(Builder, "machine", lowered), \
                self.assertRaises(NBTError) as caught:
            bm.clocks_world(world)
        self.assertTrue(str(caught.exception).startswith(
            "the SwitchedLights machine was written at model, "), str(caught.exception))
        self.assertTrue(str(caught.exception).endswith(
            f"and the clocks' seeded run is asked only of a machine written at run: "
            f"vendor its family first (python tools/probe_machines.py --version "
            f"{proven.GAME_VERSION} --family lights)"))

    def test_a_clock_astride_a_chunk_border_is_refused(self):
        """A machine the writer names as crossing a chunk border is refused:
        the repeater clock stood across x=-480 is written, the writer naming
        the border, and the world refuses it, nothing saved."""
        at = dict(bm.CLOCKS_AT)
        moved = tuple((name, (-482, 72, 6) if name == "RepeaterClock" else at[name])
                      for name, _ in bm.CLOCKS_AT)
        world = os.path.join(self.directory, "world")
        with mock.patch.object(bm, "CLOCKS_AT", moved), \
                self.assertRaises((NBTError, Refused)) as caught:
            bm.clocks_world(world)
        self.assertIn("the RepeaterClock machine stands where the writer names it "
                      "crosses the chunk border x=-480", str(caught.exception))
        self.assertIn("every machine of the clocks' world lies in one chunk",
                      str(caught.exception))
        save = MinecraftSave.load(world)
        self.assertTrue(all(save.get_block(*cell).name == "minecraft:air"
                            for cell in CLOCK_RULES["SwitchedLights"].at(
                                *at["SwitchedLights"]).world_cells()))

    def test_what_finish_finds_is_refused_and_nothing_is_saved(self):
        """What ``finish()`` finds -- a block the game will not keep, a
        machine fault, a machine not at rest, and a finding not judged that
        is neither a net nor a detector of one of the five -- is refused in
        this code's words, the detectors' power left out of it, and nothing
        is saved. Two of the five are written, the switched lights and the
        night lights, which is all the refusal needs."""
        real = Builder.finish

        def finding(builder, *args, **kwargs):
            found = real(builder, *args, **kwargs)
            found.unsupported.append("a torch on air")
            found.machines.append("a lamp unlit")
            found.machines_unjudged.append("a cell nobody judged")
            found.machines_unjudged.append(
                "machine 'night lights': not judged: (0, 0, 0) "
                "minecraft:daylight_detector[inverted=true,power=0]: elsewhere")
            found.machines_not_at_rest.append("a dust that moves")
            return found

        world = os.path.join(self.directory, "world")
        two = (bm.CLOCKS_AT[0], bm.CLOCKS_AT[3])
        with mock.patch.object(Builder, "finish", finding), \
                mock.patch.object(bm, "CLOCKS_AT", two), \
                self.assertRaises(NBTError) as caught:
            bm.clocks_world(world)
        self.assertEqual(str(caught.exception), (
            "finish() found what a clocks' world must not hold: the game will not keep "
            "a torch on air; a machine fault: a lamp unlit; not at rest: a dust that "
            "moves; not judged: a cell nobody judged; not judged: machine 'night "
            "lights': not judged: (0, 0, 0) minecraft:daylight_detector[inverted=true,"
            "power=0]: elsewhere"))
        save = MinecraftSave.load(world)
        for name, at in two:
            self.assertTrue(all(save.get_block(*cell).name == "minecraft:air"
                                for cell in CLOCK_RULES[name].at(*at).world_cells()))

    def test_a_directory_that_holds_something_or_another_option_is_refused(self):
        with open(os.path.join(self.directory, "keep.txt"), "w", encoding="utf-8") as handle:
            handle.write("kept")
        listing = _listing(self.directory)
        code, out, made = self.make_clocks(self.directory)
        self.assertEqual(code, 2, out)
        self.assertIn(f"refused: {self.directory} is there and is not empty: the "
                      f"clocks' world is made in a new directory", out)
        self.assertEqual(made.call_args_list, [])
        self.assertEqual(_listing(self.directory), listing)
        with self.assertRaises(NBTError) as caught:
            bm.clocks_world(self.directory)
        self.assertEqual(str(caught.exception), (
            f"{self.directory} is there and is not empty: the clocks' world is made "
            f"in a new directory"))
        new = os.path.join(self.directory, "new")
        for more in (["--seeded"], ["--away"], ["--wait", "100"], [self.directory],
                     ["--then", "time", "18000"]):
            with self.subTest(more=more), quiet(), \
                    contextlib.redirect_stderr(io.StringIO()) as err:
                with self.assertRaises(SystemExit) as stopped:
                    bm.main(["--make-clocks", new, *more])
                self.assertEqual(stopped.exception.code, 2)
                self.assertIn("--make-clocks makes a world and goes with nothing else",
                              err.getvalue())
            self.assertFalse(os.path.exists(new))


class SeededClocksTests(unittest.TestCase):
    """The clocks' seeded run the game made, judged again. The world
    ``bm.clocks_world`` makes -- a padded copy of the 26.4 fixture into
    which ``Builder.machine`` wrote the switched lights, the repeater clock,
    the hopper clock, the night lights and the daylight clock at the default
    ``proof=``, ``finish()`` run -- was seeded into the game's test server
    by the command ``--make-clocks`` printed and worked in place: its five
    boxes read (``first``); each lever worked through its machine's own
    scenario, read at that scenario's ticks; the clock set to 18000 and the
    boxes read (``night``), set back to 6000 and read again (``day``); and a
    last read (``last``). The result, less its timings, is
    ``fixtures/machines/seeded/clocks.json``, which the steward's run
    G-seeded vendors.

    The oracle is that file alone: wherever it is not there every test here
    is red, by name, naming the command that makes it. The world is made
    again here by the function the run's world was made by
    (:func:`clocks_copy`), and the run's arguments are those
    ``bm.clocks_command`` prints for it, read by the bench's own readers: so
    the first read is held byte for byte to what the writer stores now, and
    every lamp, count and box to what the game did then."""

    @classmethod
    def setUpClass(cls):
        cls.text = None
        if os.path.exists(CLOCKS_RESULT):
            with open(CLOCKS_RESULT, encoding="utf-8") as handle:
                cls.text = handle.read()
        cls.directory = tempfile.mkdtemp(prefix="bench-clocks-seeded-")
        cls.addClassCleanup(shutil.rmtree, cls.directory, ignore_errors=True)
        cls.given = clocks_copy(cls.directory)
        cls.save = MinecraftSave.load(cls.directory)
        parser = bm._parser()
        command = bm.clocks_command(cls.directory, cls.given)
        cls.args = parser.parse_args(shlex.split(command)[2:])
        cls.then = bm._then(cls.args.then, parser)
        cls.names = bm.read_names(cls.then)
        cls.boxes = [bm._box(box[:3], box[3:]) for box in cls.args.box]
        cls.holds = bm._holds(cls.args.holds)
        cls.expects = bm._expects(cls.args.expect, cls.names, parser)
        cls.same = bm._sames(cls.args.same, cls.names, parser)
        cls.index = {name: index for index, (name, _) in enumerate(bm.CLOCKS_AT)}

    def setUp(self):
        if self.text is None:
            self.fail(f"{bm.CLOCKS_VENDOR} is not there: the clocks' seeded run has "
                      f"not been vendored (python tools/bench_machine.py "
                      f"--make-clocks DIR, then the --seeded command it prints)")
        self.result = json.loads(self.text)

    def shot(self, name, word) -> dict:
        return self.result["snapshots"][f"{word}_{self.index[name]}"]

    def cells(self, name, word) -> dict:
        return bm._snapshot_cells(self.shot(name, word))

    def faults(self, **changed) -> list:
        asked = {"holds": self.holds, "then": self.then, "expects": self.expects,
                 "same": self.same, **changed}
        return bm.seeded_faults(self.result, self.save, self.boxes,
                                dimension=OVERWORLD, **asked)

    def test_the_vendored_result_is_the_seeded_run_the_command_names(self):
        """The result is what the bench vendors of the seeded run of the
        printed command: a file ``seeded/`` may hold; its id and dimension,
        no timing kept; each event the step the bench handed the driver, in
        order -- each box's chunks forced, each lever found and pulled off
        and then on, the clock set twice -- a snapshot of each box at each
        read, the whole box; and no entity in any box in any read."""
        self.assertIn(os.path.basename(CLOCKS_RESULT), SEEDED_FILES)
        self.assertEqual((self.result["id"], self.result["dimension"]),
                         (bm.SEEDED_ID, OVERWORLD))
        self.assertEqual(bm.seeded_record(self.result), self.result)
        self.assertEqual(self.boxes, [self.given[name]["box"] for name, _ in bm.CLOCKS_AT])
        steps = [step for step in bm.seeded_steps(self.boxes, then=self.then,
                                                  wait=self.args.wait)
                 if step["op"] not in ("snapshot_abs", "wait")]
        events = self.result["events"]
        self.assertEqual([event["op"] for event in events], [step["op"] for step in steps])
        for order, (event, step) in enumerate(zip(events, steps)):
            with self.subTest(event=order, op=event["op"]):
                for key in sorted(set(event) & set(step)):
                    self.assertEqual(event[key], step[key], key)
        self.assertEqual([event for event in events if event["op"] == "set_time"],
                         [{"op": "set_time"}] * 2)
        pulls = [(tuple(event["at"]), event["pulled"],
                  BlockState.parse(event["state"]).properties["powered"])
                 for event in events if event["op"] == "pull_abs"]
        levers = [self.given[name]["cells"]["lever"] for name, _, _ in bm.CLOCKS_LEVERED]
        self.assertEqual(pulls, [(lever, True, powered) for lever in levers
                                 for powered in ("false", "true")])
        self.assertEqual(sorted(self.result["snapshots"]),
                         sorted(f"{word}_{index}" for index in range(len(self.boxes))
                                for word in self.names))
        for word in self.names:
            for index, (low, high) in enumerate(self.boxes):
                shot = self.result["snapshots"][f"{word}_{index}"]
                self.assertEqual((shot["from"], shot["to"]), (list(low), list(high)))
                self.assertEqual(len(shot["cells"]), (high[0] - low[0] + 1)
                                 * (high[1] - low[1] + 1) * (high[2] - low[2] + 1))
        reads = [event for event in events if event["op"] == "entities_abs"]
        self.assertEqual(len(reads), len(self.names) * len(self.boxes))
        self.assertEqual([event["entities"] for event in reads], [[]] * len(reads))

    def test_seeded_faults_finds_nothing_again_and_finds_what_is_asked_otherwise(self):
        """The judge the run was held by finds nothing in the game's result
        over the world made again. Asked otherwise, it finds what the game
        held, in this code's words: no item in A where the game holds five;
        the daylight clock's lamp lit by night; and the night lights' box by
        night as at ``first``."""
        self.assertEqual(self.faults(), [])
        a = self.given["HopperClock"]["cells"]["a"]
        self.assertEqual(self.faults(holds=[(a, None, 0)]), [
            f"{a}: 0 of any item was asked, and the game's last snapshot holds 5"])
        lamp = self.given["DaylightClock"]["cells"]["lamp"]
        lit = BlockState.parse("minecraft:redstone_lamp[lit=true]")
        held = BlockState.parse(self.cells("DaylightClock", "night")[lamp])
        self.assertEqual(self.faults(expects=[("night", lamp, lit)]), [
            f"{lamp}: --expect asked {lit} in the read night, and the game held {held} "
            f"there"])
        low, high = self.given["NightLights"]["box"]
        (fault,) = self.faults(same=[("first", "night", (low, high))])
        self.assertTrue(fault.startswith(
            f"the box {low}..{high} in the read night is not as in the read first: "),
            fault)

    def test_the_first_read_is_byte_for_byte_what_the_writer_stored(self):
        """Before any use, the game held each box as the writer stored it,
        byte for byte: every cell's state the game's own text of the state
        stored there, and that state the one the circuit settled, air where
        it writes none; every block entity stored, less the keys a chunk
        adds, the game's text of it -- the hopper clock's two hoppers and two
        comparators and each daylight detector."""
        dim = self.save.dimension(OVERWORLD)
        compared = {"cells": 0, "block entities": 0}
        for name, _ in bm.CLOCKS_AT:
            low, high = self.given[name]["box"]
            written = self.given[name]["placed"].world_cells()
            with self.subTest(machine=name):
                for cell, text in self.cells(name, "first").items():
                    stored = self.save.get_block(*cell, dimension=OVERWORLD)
                    self.assertEqual(str(stored.canonical()), text, cell)
                    want = written.get(cell, BlockState.parse("minecraft:air"))
                    self.assertEqual(stored.canonical(), want.canonical(), cell)
                    compared["cells"] += 1
                stored = {}
                for chunk in bm._chunks(low, high):
                    placed, unplaced = bm._stored_block_entities(dim, chunk, low, high)
                    self.assertEqual(unplaced, [])
                    stored.update(placed)
                texts = self.shot(name, "first")["block_entities"]
                self.assertEqual(sorted(texts), sorted(
                    ",".join(str(c) for c in cell) for cell in stored))
                for cell, tag in sorted(stored.items()):
                    game = texts[",".join(str(c) for c in cell)]
                    self.assertEqual(to_snbt(TagCompound(
                        (key, value) for key, value in tag.items()
                        if key not in _CHUNK_KEYS)), game, cell)
                    compared["block entities"] += 1
        self.assertEqual(compared, {"cells": sum(
            len(self.result["snapshots"][f"first_{index}"]["cells"])
            for index in range(len(self.boxes))), "block entities": 6})

    def test_each_lever_s_lamps_light_and_go_dark_at_its_own_ticks(self):
        """Each levered machine's lamps, read at its scenario's ticks: dark
        and lit at the switched lights' 3 and 4 after the lever and lit and
        dark at 7 and 8 after the second pull; each clock's lamp at every
        edge its rule names, both sides of it, and dark once it has settled;
        and each box at its last read as at ``first``."""
        for name, _, prefix in bm.CLOCKS_LEVERED:
            with self.subTest(machine=name):
                reads = {}
                for verb, value in self.then:
                    if verb == "read" and value.startswith(f"{prefix}_"):
                        reads[value] = self.cells(name, value)
                for read, cell, state in self.expects:
                    if read in reads:
                        self.assertEqual(BlockState.parse(reads[read][cell]).properties[
                            "lit"], state.properties["lit"], (read, cell))
                last = list(reads)[-1]
                self.assertEqual(reads[last], self.cells(name, "first"))
                self.assertEqual(self.cells(name, "last"), self.cells(name, "first"))

    def test_the_hopper_clock_s_items_come_home(self):
        """A holds the five items and B none at the first read and at the
        last, the clock run and stopped between: every block entity of the
        box as at the first read."""
        hopper = self.given["HopperClock"]
        for word in ("first", "last"):
            with self.subTest(read=word):
                texts = self.shot("HopperClock", word)["block_entities"]
                held = {cell: parse_snbt(texts[",".join(str(c) for c in cell)])
                        for cell in (hopper["cells"]["a"], hopper["cells"]["b"])}
                self.assertEqual([[(str(stack["id"]), int(stack["count"]))
                                   for stack in held[cell].get("Items") or []]
                                  for cell in (hopper["cells"]["a"], hopper["cells"]["b"])],
                                 [[(stock.COUNTER, 5)], []])
        self.assertEqual(self.shot("HopperClock", "last")["block_entities"],
                         self.shot("HopperClock", "first")["block_entities"])

    def test_by_night_the_lights_are_lit_and_the_clock_stands_as_its_night_stand(self):
        """At ``night``, 40 ticks after the clock is set to 18000, every
        night light is lit and its detector at 11, and the daylight clock's
        box holds its ``night()`` stand cell for cell, air where it writes
        none -- the stand the probe runs it from -- its lamp dark again after
        its pulse. At ``day``, 40 ticks after the clock is set back to 6000,
        both boxes are as at ``first``, and so at ``last``."""
        lights = self.given["NightLights"]["cells"]
        night = self.cells("NightLights", "night")
        self.assertEqual(BlockState.parse(night[lights["detector"]]).properties["power"],
                         str(DaylightClock.NIGHT_POWER))
        self.assertEqual([BlockState.parse(night[lamp]).properties["lit"]
                          for lamp in lights["lamps"]], ["true"] * 5)
        stand = CLOCK_RULES["DaylightClock"].night().at(*dict(bm.CLOCKS_AT)["DaylightClock"])
        cells = self.cells("DaylightClock", "night")
        written = stand.world_cells()
        air = BlockState.parse("minecraft:air")
        self.assertEqual({cell: BlockState.parse(text).canonical()
                          for cell, text in cells.items()},
                         {cell: written.get(cell, air).canonical() for cell in cells})
        for name in bm.CLOCKS_SKY:
            for word in ("day", "last"):
                with self.subTest(machine=name, read=word):
                    self.assertEqual(self.cells(name, word), self.cells(name, "first"))
                    self.assertEqual(self.shot(name, word)["block_entities"],
                                     self.shot(name, "first")["block_entities"])


# --------------------------------------------------------------------------
# The doors' world
# --------------------------------------------------------------------------

#: The catalog samples the doors' world writes, by name, each named here
#: rather than read through the code under test.
DOOR_RULES = {
    "HatchEntrance": HatchEntrance(1, trapdoor="minecraft:iron_trapdoor",
                                   casing="minecraft:stone"),
    "HiddenDoor": HiddenDoor(face="minecraft:bookshelf", leaf="minecraft:bookshelf",
                             casing="minecraft:stone"),
    "PistonDoor3": PistonDoor3(casing="minecraft:stone", leaf="minecraft:smooth_stone"),
    "CombinationLock": CombinationLock(0, 0, casing="minecraft:stone")}
#: Where the doors' seeded run is vendored.
DOORS_RESULT = os.path.join(_ROOT, *bm.DOORS_VENDOR.split("/"))
#: The doors' world ``bm.doors_world`` makes under the shipped tables, once
#: a process: ``(listing, given)``.
_DOORS: dict = {}


def _doors_made() -> tuple:
    if not _DOORS:
        made = tempfile.mkdtemp(prefix="bench-doors-made-")
        try:
            world = os.path.join(made, "world")
            given = bm.doors_world(world)
            _DOORS["made"] = (_listing(world), given)
        finally:
            shutil.rmtree(made, ignore_errors=True)
    return _DOORS["made"]


def doors_copy(directory) -> dict:
    """The doors' world, as ``bm.doors_world`` makes it under the shipped
    tables, written into ``directory``, and what that call gave; made once
    a process and written out afresh for every caller."""
    (folders, files), given = _doors_made()
    for folder in folders:
        os.makedirs(os.path.join(directory, folder), exist_ok=True)
    for relative, data in files:
        with open(os.path.join(directory, relative), "wb") as handle:
            handle.write(data)
    return given


def door_record(name):
    """The family fixture's record of the doors' world's ``name`` in its
    own scenario, unturned: what ``doors_measures`` reads its ticks from."""
    rule = DOOR_RULES[name]
    (scenario,) = rule.scenarios()
    family = {"HiddenDoor": "entrances", "PistonDoor3": "doors3"}[name]
    pin = rule.circuit().layout_digest()
    (record,) = [record for record in sc.read_cases(
        os.path.join(_ROOT, "fixtures", "machines", f"{family}.json"))
        if record.pin == pin and record.scenario_name == scenario.name
        and (record.facing, record.mirrored) == ("south", False)]
    return record


class DoorStepsTests(unittest.TestCase):
    """``clock_steps`` as the doors' run takes a scenario: a ``Still`` a
    wait to its vendored measure, counted from the use before it; a cell's
    block read off a pose the rule lays once that ``Still`` is read; an
    ``Unchanged`` of the read its snapshot is left out; and what it
    refuses."""

    HIDDEN = DOOR_RULES["HiddenDoor"]
    AT = (100, 70, 200)

    def test_a_still_waits_to_its_measure_from_the_use_before_it(self):
        """The hidden door's own scenario: its first ``Unchanged``, of the
        read its snapshot is, asks nothing; ``mid`` a tick after the use;
        the box read at ``closed`` after the use, two ticks on, and at
        ``opened`` after the second, three ticks on, the measures the game
        took; its box at the last read as at ``first``."""
        rule, placed = self.HIDDEN, self.HIDDEN.at(*self.AT)
        (scenario,) = rule.scenarios()
        lever = placed.world_cell(HiddenDoor.LEVER)
        then, expects, same, holds = bm.clock_steps(
            "hidden", placed, scenario, measures={"closed": 3, "opened": 3}, run="doors'")
        self.assertEqual(then, [
            ("use", lever), ("wait", 1), ("read", "hidden_1"), ("wait", 2),
            ("read", "hidden_2"), ("use", lever), ("wait", 3), ("read", "hidden_3")])
        sweep = [placed.world_cell(cell) for cell in HiddenDoor.SWEEP]
        pistons = [placed.world_cell(cell) for cell in HiddenDoor.PISTONS.values()]
        homes = [placed.world_cell(cell) for cell in HiddenDoor.HOMES.values()]
        self.assertEqual(expects, [
            ("hidden_1", sweep[1], "minecraft:moving_piston"),
            *(("hidden_2", cell, "minecraft:bookshelf") for cell in sweep),
            *(("hidden_2", cell, "minecraft:sticky_piston[extended=true]")
              for cell in pistons),
            *(("hidden_3", cell, "minecraft:air") for cell in sweep),
            *(("hidden_3", cell, "minecraft:bookshelf") for cell in homes)])
        self.assertEqual(same, [("first", "hidden_3", placed.box())])
        self.assertEqual(holds, [])
        # Measured at other ticks, the waits move with them.
        then, *_ = bm.clock_steps("hidden", placed, scenario,
                                  measures={"closed": 5, "opened": 2})
        self.assertEqual([value for verb, value in then if verb == "wait"], [1, 4, 2])

    def test_a_block_a_pose_moves_in_is_read_off_the_pose(self):
        """An expectation naming a property and no block takes its block
        from the pose its ``Still`` names, and from what the machine writes
        where there is none: the 3x3 door's front piston, extended at the
        honey's home, where the machine writes the honey; and a property
        the block there does not take is refused, naming both."""
        rule = DOOR_RULES["PistonDoor3"]
        placed = rule.at(*self.AT)
        (scenario,) = rule.scenarios()
        carrier = placed.world_cell(PistonDoor3.CARRIER)
        measures = {"closed": 13, "opened": 14}
        _, expects, _, _ = bm.clock_steps("door3", placed, scenario, measures=measures,
                                          poses={"closed": rule.shut(placed)})
        self.assertIn(("door3_1", carrier, "minecraft:sticky_piston[extended=true]"),
                      expects)
        self.assertIn(("door3_2", carrier, "minecraft:honey_block"), expects)
        with self.assertRaises(NBTError) as caught:
            bm.clock_steps("door3", placed, scenario, measures=measures)
        self.assertEqual(str(caught.exception), (
            f"the door3 scenario toggle expects {{'extended': 'true'}} at {carrier}, "
            f"which minecraft:honey_block, the block the machine holds there, does "
            f"not take"))

    def test_a_use_puts_the_pose_away(self):
        """A pose holds only until the next use: after it, a cell's block
        is the one the machine writes again. The 3x3 door's front piston,
        whose cell the shut pose gives the back piston's arm, is read a
        sticky piston after the second use; asked before it, the arm takes
        no ``extended`` and the step is refused."""
        rule = DOOR_RULES["PistonDoor3"]
        placed = rule.at(*self.AT)
        front = PistonDoor3.PISTONS["front"]
        cell = placed.world_cell(front)
        pose = rule.shut(placed)
        self.assertEqual(pose[cell].name, "minecraft:piston_head")
        ask = Expect(front, {"extended": "false"})
        again = Scenario("again", (Use(PistonDoor3.LEVER), Still(timeout=80, name="closed"),
                                   Use(PistonDoor3.LEVER), ask))
        _, expects, _, _ = bm.clock_steps("door3", placed, again, measures={"closed": 13},
                                          poses={"closed": pose})
        self.assertEqual(expects, [
            ("door3_1", cell, "minecraft:sticky_piston[extended=false]")])
        before = Scenario("before", (Use(PistonDoor3.LEVER),
                                     Still(timeout=80, name="closed"), ask))
        with self.assertRaises(NBTError) as caught:
            bm.clock_steps("door3", placed, before, measures={"closed": 13},
                           poses={"closed": pose})
        self.assertIn("which minecraft:piston_head, the block the machine holds there, "
                      "does not take", str(caught.exception))

    def test_the_doors_run_counts_nothing_and_leaves_only_its_own_readers(self):
        """``doors_steps`` refuses a scenario that counts what a container
        holds, naming it; and ``_door_finding`` calls a comparator line a
        ``reader`` only at one of the lock's own two reader cells."""
        made = {name: {"rule": DOOR_RULES[name], "placed": DOOR_RULES[name].at(*self.AT)}
                for name, _ in bm.DOORS_AT}
        counted = ([], [], [], [((1, 2, 3), "minecraft:stone", 1)])
        with mock.patch.object(bm, "clock_steps", return_value=counted), \
                self.assertRaises(NBTError) as caught:
            bm.doors_steps(made, {})
        self.assertEqual(str(caught.exception), (
            "the HatchEntrance scenario "
            f"{DOOR_RULES['HatchEntrance'].scenarios()[0].name} counts what a "
            f"container holds, which the doors' run does not ask"))
        machine = {"placed": SimpleNamespace(name="lock"),
                   "cells": {"readers": ((1, 2, 3), (4, 5, 6))}}
        prefix = "machine 'lock': not judged: "
        self.assertEqual(bm._door_finding(
            prefix + "(1, 2, 3) minecraft:comparator[facing=north] reads", machine),
            "reader")
        self.assertIsNone(bm._door_finding(
            prefix + "(7, 8, 9) minecraft:comparator[facing=north] reads", machine))
        self.assertIsNone(bm._door_finding(
            "machine 'other': not judged: (1, 2, 3) minecraft:comparator[", machine))

    def test_a_still_it_cannot_time_is_refused(self):
        rule, placed = self.HIDDEN, self.HIDDEN.at(*self.AT)
        (scenario,) = rule.scenarios()
        for measures, words in (
                (None, "takes a Still step, which the doors' seeded run does not take"),
                ({"closed": 3}, "takes a Still step, which the doors' seeded run does "
                                "not take"),
                ({"closed": 0, "opened": 3},
                 "waits 1 ticks after its use before its closed, which the game "
                 "measured at 0")):
            with self.subTest(measures=measures), self.assertRaises(NBTError) as caught:
                bm.clock_steps("hidden", placed, scenario, measures=measures,
                               run="doors'")
            self.assertIn(words, str(caught.exception))
        # Unnamed, the run is the clocks', as it always was.
        with self.assertRaises(NBTError) as caught:
            bm.clock_steps("hidden", placed, scenario)
        self.assertIn("which the clocks' seeded run does not take", str(caught.exception))


class DoorsWorldTests(unittest.TestCase):
    """``doors_world`` and ``--make-doors``, under the shipped tables, which
    hold the entrances', the 3x3 door's and the locks' verdicts: the iron
    hatch of width 1, the hidden door, the 3x3 door and the lock written at
    ``run``, each positional one at an interior site, in air and apart;
    ``finish()`` leaving every machine cell as written, each verifying as
    its rule, and nothing it refuses, what it leaves to the game kept by
    machine; the ``--seeded`` command printed, each machine worked through
    its own scenario at its catalog ticks, taken by the bench's own readers
    of each argument, and its dry form planned with no game; and refused as
    the writer refuses, or in this code's words."""

    def setUp(self):
        self.directory = tempfile.mkdtemp(prefix="bench-doors-")
        self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)

    def test_the_four_are_written_at_run_each_positional_one_at_an_interior_site(self):
        given = doors_copy(self.directory)
        self.assertEqual(list(given), list(DOOR_RULES))
        self.assertEqual(list(given), [name for name, _ in bm.DOORS_AT])
        positional = {"HatchEntrance": False, "HiddenDoor": True, "PistonDoor3": True,
                      "CombinationLock": False}
        left = {"HatchEntrance": [], "HiddenDoor": ["net"] * 2,
                "PistonDoor3": ["net"] * 9 + ["piston"] * 10,
                "CombinationLock": ["nets"] + ["reader"] * 2}
        for name, at in bm.DOORS_AT:
            with self.subTest(machine=name):
                made = given[name]
                self.assertEqual(made["rule"], DOOR_RULES[name])
                entry = next(e for e in catalog.RULES if e.rule == name)
                self.assertIn(made["rule"], catalog.samples(entry))
                self.assertEqual(made["placed"], DOOR_RULES[name].at(*at))
                self.assertEqual(made["result"].proof.level, "run")
                self.assertEqual(made["result"].proof.reason, "")
                self.assertEqual(made["box"], made["placed"].box())
                low, high = made["placed"].box(volume=False)
                size = tuple(b - a + 1 for a, b in zip(low, high))
                site = hash_class(made["placed"].corner(), size)
                cells = made["placed"].world_cells().values()
                self.assertEqual(any(state.name in sc.POSITIONAL_BLOCKS for state in cells),
                                 positional[name])
                self.assertEqual(made["positional"], positional[name])
                self.assertEqual(made["site"], site.index)
                if positional[name]:
                    self.assertTrue(site.interior)
                    self.assertIsNotNone(sc.site_class(made["placed"].corner(), size))
                # Inside the fixture's two chunks of ground.
                (x0, _, z0), (x1, _, z1) = made["box"]
                self.assertEqual({(x0 >> 4, z0 >> 4), (x1 >> 4, z1 >> 4)} - {(-31, 0),
                                                                          (-30, 0)}, set())
                prefix = f"machine {made['placed'].name!r}: not judged: "
                for line in made["unjudged"]:
                    self.assertTrue(line.startswith(prefix), line)
                self.assertEqual(sorted(bm._door_finding(line, made)
                                        for line in made["unjudged"]), left[name])
        boxes = [given[name]["box"] for name, _ in bm.DOORS_AT]
        for i, (a0, a1) in enumerate(boxes):
            for b0, b1 in boxes[i + 1:]:
                apart = max(max(b0[k] - a1[k], a0[k] - b1[k]) - 1 for k in range(3))
                self.assertGreaterEqual(apart, 3, (a0, a1, b0, b1))
        placed = given["PistonDoor3"]["placed"]
        self.assertEqual(given["PistonDoor3"]["cells"], {
            "lever": placed.world_cell(PistonDoor3.LEVER),
            "doorway": tuple(placed.world_cell(c) for c in PistonDoor3.DOORWAY),
            "pistons": tuple(placed.world_cell(c) for c in PistonDoor3.PISTONS.values()),
            "homes": tuple(placed.world_cell(c) for c in PistonDoor3.HOMES.values()),
            "carrier": placed.world_cell(PistonDoor3.CARRIER)})
        placed = given["CombinationLock"]["placed"]
        self.assertEqual(given["CombinationLock"]["cells"], {
            "lamp": placed.world_cell(CombinationLock.LAMP),
            "torch": placed.world_cell(CombinationLock.TORCH),
            "readers": tuple(placed.world_cell(c)
                             for c in CombinationLock.READERS.values()),
            "frames": (placed.world_cell(CombinationLock.DIAL),
                       placed.world_cell(CombinationLock.KEY))})

    def test_each_stands_as_written_and_verifies_as_its_rule(self):
        """Read back from what was saved, every cell of each box is the
        state the circuit settled, air where it writes none; each block
        entity it declares stands there and no other; the lock's two frames
        stand in its box and nothing else in any; a bench read of each box
        in the machine's frame pins the rule's own layout; and each
        verifies as its rule, at rest and as it stands."""
        given = doors_copy(self.directory)
        save = MinecraftSave.load(self.directory)
        dim = save.dimension(OVERWORLD)
        air = BlockState.parse("minecraft:air")
        for name, _ in bm.DOORS_AT:
            placed = given[name]["placed"]
            low, high = given[name]["box"]
            written = placed.world_cells()
            with self.subTest(machine=name):
                for y in range(low[1], high[1] + 1):
                    for z in range(low[2], high[2] + 1):
                        for x in range(low[0], high[0] + 1):
                            standing = save.get_block(x, y, z, dimension=OVERWORLD)
                            self.assertEqual(standing.canonical(),
                                             written.get((x, y, z), air).canonical(),
                                             (x, y, z))
                held = set()
                for chunk in bm._chunks(low, high):
                    found, unplaced = bm._stored_block_entities(dim, chunk, low, high)
                    self.assertEqual(unplaced, [])
                    held |= {cell for cell, _ in found}
                self.assertEqual(held, set(placed.world_block_entities()))
                self.assertEqual(len(held), 12 if name == "CombinationLock" else 0)
                frames = sorted(identity for identity, *_ in save.entities_in(
                    low, high, dimension=OVERWORLD).entities)
                self.assertEqual(frames, ["minecraft:item_frame"] * 2
                                 if name == "CombinationLock" else [])
                read = bm.read_box(save, low, high, frame=placed.frame, dimension=OVERWORLD)
                self.assertEqual(read.layout_digest(), placed.layout_digest())
                self.assertEqual(placed.verify(save, dimension=OVERWORLD, at_rest=True), [])
                self.assertEqual(placed.verify(save, dimension=OVERWORLD), [])

    def make_doors(self, *more):
        with quiet() as out, \
                mock.patch.object(bm, "doors_world", side_effect=doors_copy) as made:
            code = bm.main(["--make-doors", *more])
        return code, out.getvalue(), made

    def printed(self):
        """``(world, given, args, then, out)``: the doors' world written to a
        directory, and the command ``--make-doors`` printed for it, read by
        the bench's own parser and ``--then`` reader."""
        world = os.path.join(self.directory, "made")
        code, out, made = self.make_doors(world)
        self.assertEqual(code, 0, out)
        self.assertEqual(made.call_args_list, [mock.call(world)])
        given = doors_copy(os.path.join(self.directory, "again"))
        (line,) = [line.strip() for line in out.splitlines()
                   if line.strip().startswith("python tools/bench_machine.py")]
        self.assertEqual(line, bm.doors_command(world, given, bm.doors_measures(given)))
        parser = bm._parser()
        args = parser.parse_args(shlex.split(line)[2:])
        return world, given, args, bm._then(args.then, parser), out

    def test_the_measures_are_the_vendored_records_or_refused(self):
        """Each piston door's measures are its family fixture's record of
        its layout facing south, the rule's own arithmetic; the hatch and
        the lock measure nothing; refused, in this code's words, where the
        family is not vendored."""
        given = doors_copy(self.directory)
        measures = bm.doors_measures(given)
        self.assertEqual(measures, {
            "HatchEntrance": {}, "HiddenDoor": {"closed": 3, "opened": 3},
            "PistonDoor3": {"closed": 13, "opened": 14}, "CombinationLock": {}})
        for name in ("HiddenDoor", "PistonDoor3"):
            self.assertEqual(measures[name], door_record(name).measures)
        self.assertEqual(measures["PistonDoor3"],
                         {key: PistonDoor3.arithmetic()[key] for key in ("closed", "opened")})
        empty = os.path.join(self.directory, "fixtures")
        os.makedirs(empty)
        with mock.patch.object(bm, "_FIXTURES", empty), \
                self.assertRaises(NBTError) as caught:
            bm.doors_measures(given)
        self.assertEqual(str(caught.exception), (
            f"fixtures/machines/entrances.json is not there: the family has not been "
            f"vendored, so no measure of it is known (python tools/probe_machines.py "
            f"--version {proven.GAME_VERSION} --family entrances)"))

    def test_make_doors_works_each_machine_at_its_catalog_ticks(self):
        """The printed command: the four boxes; the hatch's lever used and
        its trapdoor read open in that tick, four ticks on used again and
        read shut in that tick, four more and its box as at ``first``; the
        hidden door's lever used, a tick on its upper sweep cell a moving
        piston, at its ``closed`` of 3 both leaves in the sweep and both
        pistons extended, used again and at its ``opened`` of 3 the sweep
        air and the leaves home, its box as at ``first``; the 3x3 door's
        lever used and at its ``closed`` of 13 the honey and the eight
        leaves in the doorway and every piston extended, used again and at
        its ``opened`` of 14 the doorway air, the leaves and the honey home,
        its box as at ``first``; the lock's lamp and torch lit 30 ticks on --
        as stored, since no seeded step makes its comparators read its frames
        again -- its box as at ``first``; a wait of 20, every box at ``last`` as at
        ``first``; vendored at ``doors.json``. Every argument is taken by
        the bench's own reader of it, and every use, expect and same lies
        in a printed box, its own machine's."""
        _doors_made()
        world, given, args, then, out = self.printed()
        names = bm.read_names(then)
        parser = bm._parser()
        boxes = [bm._box(box[:3], box[3:]) for box in args.box]
        self.assertEqual((args.world, args.seeded, args.vendor, args.wait),
                         (world, True, bm.DOORS_VENDOR, bm.SEEDED_WAIT))
        self.assertEqual(args.vendor, "fixtures/machines/seeded/doors.json")
        self.assertEqual(os.path.normpath(os.path.join(_ROOT, args.vendor)),
                         os.path.normpath(os.path.join(SEEDED_DIR, "doors.json")))
        self.assertEqual(boxes, [given[name]["box"] for name, _ in bm.DOORS_AT])
        self.assertEqual((args.put, args.holds), ([], []))
        hatch, hidden = given["HatchEntrance"], given["HiddenDoor"]
        door, lock = given["PistonDoor3"], given["CombinationLock"]
        hidden_times = door_record("HiddenDoor").measures
        door_times = door_record("PistonDoor3").measures
        self.assertEqual((hidden_times["closed"], hidden_times["opened"],
                          door_times["closed"], door_times["opened"]), (3, 3, 13, 14))
        self.assertEqual(then, [
            ("use", hatch["cells"]["lever"]), ("read", "hatch_1"), ("wait", 4),
            ("read", "hatch_2"), ("use", hatch["cells"]["lever"]), ("read", "hatch_3"),
            ("wait", 4), ("read", "hatch_4"),
            ("use", hidden["cells"]["lever"]), ("wait", 1), ("read", "hidden_1"),
            ("wait", hidden_times["closed"] - 1), ("read", "hidden_2"),
            ("use", hidden["cells"]["lever"]), ("wait", hidden_times["opened"]),
            ("read", "hidden_3"),
            ("use", door["cells"]["lever"]), ("wait", door_times["closed"]),
            ("read", "door3_1"),
            ("use", door["cells"]["lever"]), ("wait", door_times["opened"]),
            ("read", "door3_2"),
            ("wait", 30), ("read", "lock_1")])
        expects = [(name, cell, str(state))
                   for name, cell, state in bm._expects(args.expect, names, parser)]
        leaf = "minecraft:smooth_stone"
        extended = "minecraft:sticky_piston[extended=true]"
        doorway = door["cells"]["doorway"]
        carried = door["placed"].world_cell(PistonDoor3.CARRIED)
        trapdoor = hatch["cells"]["trapdoors"][0]
        self.assertEqual(expects, [
            ("hatch_1", trapdoor, "minecraft:iron_trapdoor[open=true,powered=true]"),
            ("hatch_3", trapdoor, "minecraft:iron_trapdoor[open=false,powered=false]"),
            ("hidden_1", hidden["cells"]["sweep"][1], "minecraft:moving_piston"),
            *(("hidden_2", cell, "minecraft:bookshelf") for cell in hidden["cells"]["sweep"]),
            *(("hidden_2", cell, extended) for cell in hidden["cells"]["pistons"]),
            *(("hidden_3", cell, "minecraft:air") for cell in hidden["cells"]["sweep"]),
            *(("hidden_3", cell, "minecraft:bookshelf") for cell in hidden["cells"]["homes"]),
            ("door3_1", carried, "minecraft:honey_block"),
            *(("door3_1", cell, leaf) for cell in doorway if cell != carried),
            *(("door3_1", cell, extended) for cell in door["cells"]["pistons"]
              if cell != door["placed"].world_cell(PistonDoor3.PISTONS["front"])),
            ("door3_1", door["cells"]["carrier"], extended),
            *(("door3_2", cell, "minecraft:air") for cell in doorway),
            *(("door3_2", cell, leaf) for cell in door["cells"]["homes"]),
            ("door3_2", door["cells"]["carrier"], "minecraft:honey_block"),
            ("lock_1", lock["cells"]["lamp"], "minecraft:redstone_lamp[lit=true]"),
            ("lock_1", lock["cells"]["torch"], "minecraft:redstone_torch[lit=true]")])
        same = bm._sames(args.same, names, parser)
        self.assertEqual(same, [
            ("first", "hatch_4", hatch["box"]), ("first", "hidden_3", hidden["box"]),
            ("first", "door3_2", door["box"]), ("first", "lock_1", lock["box"]),
            *(("first", "last", box) for box in boxes)])
        # Each use, expect and same lies in its own machine's box.
        index = {bm.DOORS_PREFIXES[name]: at for at, (name, _) in enumerate(bm.DOORS_AT)}
        uses = [value for verb, value in then if verb == "use"]
        self.assertEqual([bm._box_index(boxes, cell) for cell in uses], [0, 0, 1, 1, 2, 2])
        for name, cell, _ in expects:
            self.assertEqual(bm._box_index(boxes, cell), index[name.rsplit("_", 1)[0]],
                             (name, cell))
        self.assertIn("HatchEntrance at run, HiddenDoor at run, PistonDoor3 at run, "
                      "CombinationLock at run; finish() found nothing it refuses, and "
                      "left 24 findings not judged", out)
        # The lock's readers are left to locks.json: no seeded step makes a
        # comparator read a frame again, and the summary says so.
        self.assertIn("a reader of the lock's frames, which it does not, since no "
                      "seeded step makes a comparator read a frame again", out)
        self.assertNotIn("frames, which the seeded run asks", out)
        self.assertIn(f"hash class {door['site']}; measured closed 13, opened 14 ticks; "
                      f"19 findings not judged", out)
        self.assertIn("any site, holding no dust and no piston; 0 findings not judged", out)

    def test_the_dry_form_of_the_printed_command_plans_without_a_game(self):
        """The printed command with ``--dry-run``, the installed game's
        version patched to the shipped table's: exit 0, every step of
        :func:`bm.seeded_steps` printed and nothing launched, six pulls
        among them, and nothing written."""
        world, given, args, then, _ = self.printed()
        line = bm.doors_command(world, given, bm.doors_measures(given))
        listing = _listing(world)

        def launched(*_, **__):
            raise AssertionError("a dry run launched the game")

        with mock.patch.object(pm, "read_version", return_value=dict(VERSION)), \
                mock.patch.object(gh, "run", launched), quiet() as out:
            code = bm.main(shlex.split(line)[2:] + ["--dry-run"])
        self.assertEqual(code, 0, out.getvalue())
        printed = [json.loads(text.strip()) for text in out.getvalue().splitlines()
                   if text.startswith("  {")]
        boxes = [bm._box(box[:3], box[3:]) for box in args.box]
        self.assertEqual(printed, bm.seeded_steps(boxes, then=then, wait=args.wait))
        self.assertEqual(len([step for step in printed if step["op"] == "pull_abs"]), 6)
        self.assertEqual(len([step for step in printed if step["op"] == "snapshot_abs"]),
                         len(bm.read_names(then)) * len(boxes))
        # The lock's frames are entities, so the entities' region is seeded
        # beside the blocks'.
        self.assertIn(f"seeded: 4 boxes in {OVERWORLD}, 2 files seeded, 0 puts, "
                      f"{len(then)} steps after them, a wait of 20 ticks", out.getvalue())
        self.assertTrue(out.getvalue().endswith("a dry run: nothing run, nothing written\n"))
        self.assertEqual(_listing(world), listing)

    def test_a_machine_written_below_run_is_refused_naming_its_family(self):
        real = Builder.machine

        def lowered(builder, placed, **kwargs):
            result = real(builder, placed, **kwargs)
            result.proof = result.proof._replace(level="model")
            return result

        world = os.path.join(self.directory, "world")
        with mock.patch.object(Builder, "machine", lowered), \
                self.assertRaises(NBTError) as caught:
            bm.doors_world(world)
        self.assertTrue(str(caught.exception).startswith(
            "the HatchEntrance machine was written at model, "), str(caught.exception))
        self.assertTrue(str(caught.exception).endswith(
            f"and the doors' seeded run is asked only of a machine written at run: "
            f"vendor its family first (python tools/probe_machines.py --version "
            f"{proven.GAME_VERSION} --family entrances)"))

    def test_a_site_that_is_seamed_taken_or_not_in_air_is_refused_before_a_write(self):
        """Before any machine is written: the 3x3 door at a seamed site,
        naming the shifts onto an interior one; the hatch's box over the
        hidden door's; the hatch dug into the fixture's ground; and a box
        reaching a chunk the copy does not store. Nothing of any machine is
        written."""
        at = dict(bm.DOORS_AT)
        seamed = (-489, 72, 64)
        placed = DOOR_RULES["PistonDoor3"].at(*seamed)
        low, high = placed.box(volume=False)
        size = tuple(b - a + 1 for a, b in zip(low, high))
        self.assertIsNone(sc.site_class(placed.corner(), size))
        shifts = ", ".join(str(shift) for shift in
                           sc.nearest_interior(placed.corner(), size)[:3])
        cases = (
            ({"PistonDoor3": seamed},
             (f"the PistonDoor3 machine holds dust or a piston and stands at {seamed}, "
              f"a seamed site, and every such machine of the doors' world stands at an "
              f"interior hash class: shift it by one of {shifts}",)),
            ({"HiddenDoor": (-475, 72, 3)},
             ("the HiddenDoor machine's box (-477, 72, 2)..(-474, 75, 5) overlaps the "
              "HatchEntrance machine's, (-475, 69, 1)..(-474, 74, 3)",)),
            ({"HatchEntrance": (-475, 64, 2)},
             ("the HatchEntrance machine's box (-475, 61, 1)..(-474, 66, 3) holds "
              "minecraft:", "in the copy, and every machine of the doors' world stands "
              "in air")),
            ({"CombinationLock": (-468, 72, 40)},
             ("the CombinationLock machine's box (-470, 73, 35)..(-466, 76, 45) reaches "
              "(-470, 73, 35), in a chunk the copy does not store",)))
        for count, (moved, words) in enumerate(cases):
            sites = tuple((name, moved.get(name, at[name])) for name, _ in bm.DOORS_AT)
            world = os.path.join(self.directory, f"world{count}")
            with self.subTest(moved=moved):
                with mock.patch.object(bm, "DOORS_AT", sites), \
                        self.assertRaises(NBTError) as caught:
                    bm.doors_world(world)
                for word in words:
                    self.assertIn(word, str(caught.exception))
                save = MinecraftSave.load(world)
                for name, site in bm.DOORS_AT:
                    self.assertTrue(all(
                        save.get_block(*cell, dimension=OVERWORLD).name == "minecraft:air"
                        for cell in DOOR_RULES[name].at(*site).world_cells()), name)

    def test_what_finish_finds_is_refused_and_nothing_is_saved(self):
        """What ``finish()`` finds -- a block the game will not keep, a
        machine fault, a machine not at rest, a finding not judged of no
        machine's, and one of a machine's of a kind it may not leave (a net
        of the hatch's, which the static checks judge) -- is refused in
        this code's words, what each may leave to the game left out of it,
        and nothing is saved."""
        real = Builder.finish

        def finding(builder, *args, **kwargs):
            found = real(builder, *args, **kwargs)
            found.unsupported.append("a torch on air")
            found.machines.append("a lamp unlit")
            found.machines_unjudged.append("a cell nobody judged")
            found.machines_unjudged.append(
                "machine 'hatch entrance': not judged: net switch: elsewhere")
            found.machines_not_at_rest.append("a dust that moves")
            return found

        world = os.path.join(self.directory, "world")
        with mock.patch.object(Builder, "finish", finding), \
                self.assertRaises(NBTError) as caught:
            bm.doors_world(world)
        self.assertEqual(str(caught.exception), (
            "finish() found what a doors' world must not hold: the game will not keep "
            "a torch on air; a machine fault: a lamp unlit; not at rest: a dust that "
            "moves; not judged: a cell nobody judged; not judged: machine 'hatch "
            "entrance': not judged: net switch: elsewhere"))
        save = MinecraftSave.load(world)
        for name, at in bm.DOORS_AT:
            self.assertTrue(all(save.get_block(*cell).name == "minecraft:air"
                                for cell in DOOR_RULES[name].at(*at).world_cells()), name)

    def test_a_directory_that_holds_something_or_another_option_is_refused(self):
        with open(os.path.join(self.directory, "keep.txt"), "w", encoding="utf-8") as handle:
            handle.write("kept")
        listing = _listing(self.directory)
        code, out, made = self.make_doors(self.directory)
        self.assertEqual(code, 2, out)
        self.assertIn(f"refused: {self.directory} is there and is not empty: the "
                      f"doors' world is made in a new directory", out)
        self.assertEqual(made.call_args_list, [])
        self.assertEqual(_listing(self.directory), listing)
        new = os.path.join(self.directory, "new")
        for more in (["--seeded"], ["--away"], ["--wait", "100"], [self.directory],
                     ["--then", "time", "18000"]):
            with self.subTest(more=more), quiet(), \
                    contextlib.redirect_stderr(io.StringIO()) as err:
                with self.assertRaises(SystemExit) as stopped:
                    bm.main(["--make-doors", new, *more])
                self.assertEqual(stopped.exception.code, 2)
                self.assertIn("--make-doors makes a world and goes with nothing else",
                              err.getvalue())
            self.assertFalse(os.path.exists(new))


class SeededDoorsTests(unittest.TestCase):
    """The doors' seeded run the game made, judged again. The world
    ``bm.doors_world`` makes -- a padded copy of the 26.4 fixture into which
    ``Builder.machine`` wrote the iron hatch of width 1, the hidden door,
    the 3x3 piston door and the combination lock at dial 0 and key 0 at the
    default ``proof=``, ``finish()`` run -- was seeded into the game's test
    server by the command ``--make-doors`` printed and worked in place: its
    four boxes read (``first``); each machine worked through its own
    scenario and read at that scenario's ticks, each piston door at its
    vendored measures; and a last read (``last``). The result, less its
    timings, is ``fixtures/machines/seeded/doors.json``, which the steward's
    run G-seeded vendors.

    The oracle is that file alone: wherever it is not there every test here
    is red, by name, naming the command that makes it. The world is made
    again here by the function the run's world was made by
    (:func:`doors_copy`), and the run's arguments are those
    ``bm.doors_command`` prints for it, read by the bench's own readers: so
    the first read is held byte for byte to what the writer stores now, and
    every trapdoor, door, lamp and box to what the game did then.

    The lock is read as it is stored. Its scenario's wake is left out, and
    no seeded step -- a lever, a wait, a read, the clock -- makes a
    comparator read a frame again, so its lamp, torch, comparators and
    frames stand as written for the run's length, and would with a wrong
    key too: what this file shows of the lock is that the game keeps it as
    written. That it reads its key is ``fixtures/machines/locks.json``'s,
    whose scenario wakes it."""

    @classmethod
    def setUpClass(cls):
        cls.text = None
        if os.path.exists(DOORS_RESULT):
            with open(DOORS_RESULT, encoding="utf-8") as handle:
                cls.text = handle.read()
        cls.directory = tempfile.mkdtemp(prefix="bench-doors-seeded-")
        cls.addClassCleanup(shutil.rmtree, cls.directory, ignore_errors=True)
        cls.given = doors_copy(cls.directory)
        cls.save = MinecraftSave.load(cls.directory)
        cls.measures = bm.doors_measures(cls.given)
        parser = bm._parser()
        command = bm.doors_command(cls.directory, cls.given, cls.measures)
        cls.args = parser.parse_args(shlex.split(command)[2:])
        cls.then = bm._then(cls.args.then, parser)
        cls.names = bm.read_names(cls.then)
        cls.boxes = [bm._box(box[:3], box[3:]) for box in cls.args.box]
        cls.holds = bm._holds(cls.args.holds)
        cls.expects = bm._expects(cls.args.expect, cls.names, parser)
        cls.same = bm._sames(cls.args.same, cls.names, parser)
        cls.index = {name: index for index, (name, _) in enumerate(bm.DOORS_AT)}

    def setUp(self):
        if self.text is None:
            self.fail(f"{bm.DOORS_VENDOR} is not there: the doors' seeded run has not "
                      f"been vendored (python tools/bench_machine.py --make-doors DIR, "
                      f"then the --seeded command it prints)")
        self.result = json.loads(self.text)

    def shot(self, name, word) -> dict:
        return self.result["snapshots"][f"{word}_{self.index[name]}"]

    def cells(self, name, word) -> dict:
        return bm._snapshot_cells(self.shot(name, word))

    def faults(self, **changed) -> list:
        asked = {"holds": self.holds, "then": self.then, "expects": self.expects,
                 "same": self.same, **changed}
        return bm.seeded_faults(self.result, self.save, self.boxes,
                                dimension=OVERWORLD, **asked)

    def test_the_vendored_result_is_the_seeded_run_the_command_names(self):
        """The result is what the bench vendors of the seeded run of the
        printed command: a file ``seeded/`` may hold; its id and dimension,
        no timing kept; each event the step the bench handed the driver, in
        order -- each box's chunks forced, each lever found and pulled off
        and then on, the hatch's, the hidden door's and the 3x3 door's -- a
        snapshot of each box at each read, the whole box; and in every read
        the lock's two frames in its box and no entity in any other."""
        self.assertIn(os.path.basename(DOORS_RESULT), SEEDED_FILES)
        self.assertEqual((self.result["id"], self.result["dimension"]),
                         (bm.SEEDED_ID, OVERWORLD))
        self.assertEqual(bm.seeded_record(self.result), self.result)
        self.assertEqual(self.boxes, [self.given[name]["box"] for name, _ in bm.DOORS_AT])
        steps = [step for step in bm.seeded_steps(self.boxes, then=self.then,
                                                  wait=self.args.wait)
                 if step["op"] not in ("snapshot_abs", "wait")]
        events = self.result["events"]
        self.assertEqual([event["op"] for event in events], [step["op"] for step in steps])
        for order, (event, step) in enumerate(zip(events, steps)):
            with self.subTest(event=order, op=event["op"]):
                for key in sorted(set(event) & set(step)):
                    self.assertEqual(event[key], step[key], key)
        pulls = [(tuple(event["at"]), event["pulled"],
                  BlockState.parse(event["state"]).properties["powered"])
                 for event in events if event["op"] == "pull_abs"]
        levers = [self.given[name]["cells"]["lever"]
                  for name in ("HatchEntrance", "HiddenDoor", "PistonDoor3")]
        self.assertEqual(pulls, [(lever, True, powered) for lever in levers
                                 for powered in ("false", "true")])
        self.assertEqual(sorted(self.result["snapshots"]),
                         sorted(f"{word}_{index}" for index in range(len(self.boxes))
                                for word in self.names))
        for word in self.names:
            for index, (low, high) in enumerate(self.boxes):
                shot = self.result["snapshots"][f"{word}_{index}"]
                self.assertEqual((shot["from"], shot["to"]), (list(low), list(high)))
                self.assertEqual(len(shot["cells"]), (high[0] - low[0] + 1)
                                 * (high[1] - low[1] + 1) * (high[2] - low[2] + 1))
        reads = [event for event in events if event["op"] == "entities_abs"]
        self.assertEqual(len(reads), len(self.names) * len(self.boxes))
        lock = self.index["CombinationLock"]
        self.assertEqual([sorted(entity["id"] for entity in event["entities"])
                          for event in reads],
                         [["minecraft:item_frame"] * 2 if at % len(self.boxes) == lock
                          else [] for at in range(len(reads))])

    def test_seeded_faults_finds_nothing_again_and_finds_what_is_asked_otherwise(self):
        """The judge the run was held by finds nothing in the game's result
        over the world made again. Asked otherwise, it finds what the game
        held, in this code's words: the lock's lamp dark where the game held
        it lit; the hatch's trapdoor shut in the tick of its lever; and the
        3x3 door's box at ``door3_1`` as at ``first``."""
        self.assertEqual(self.faults(), [])
        lamp = self.given["CombinationLock"]["cells"]["lamp"]
        dark = BlockState.parse("minecraft:redstone_lamp[lit=false]")
        held = BlockState.parse(self.cells("CombinationLock", "lock_1")[lamp])
        self.assertEqual(self.faults(expects=[("lock_1", lamp, dark)]), [
            f"{lamp}: --expect asked {dark} in the read lock_1, and the game held {held} "
            f"there"])
        trapdoor = self.given["HatchEntrance"]["cells"]["trapdoors"][0]
        shut = BlockState.parse("minecraft:iron_trapdoor[open=false]")
        held = BlockState.parse(self.cells("HatchEntrance", "hatch_1")[trapdoor])
        self.assertEqual(self.faults(expects=[("hatch_1", trapdoor, shut)]), [
            f"{trapdoor}: --expect asked {shut} in the read hatch_1, and the game held "
            f"{held} there"])
        low, high = self.given["PistonDoor3"]["box"]
        (fault,) = self.faults(same=[("first", "door3_1", (low, high))])
        self.assertTrue(fault.startswith(
            f"the box {low}..{high} in the read door3_1 is not as in the read first: "),
            fault)

    def test_the_first_read_is_byte_for_byte_what_the_writer_stored(self):
        """Before any use, the game held each box as the writer stored it,
        byte for byte: every cell's state the game's own text of the state
        stored there, and that state the one the circuit settled, air where
        it writes none; every block entity stored, less the keys a chunk
        adds, the game's text of it -- the lock's twelve comparators, the
        doors and the hatch holding none."""
        dim = self.save.dimension(OVERWORLD)
        compared = {"cells": 0, "block entities": 0}
        for name, _ in bm.DOORS_AT:
            low, high = self.given[name]["box"]
            written = self.given[name]["placed"].world_cells()
            with self.subTest(machine=name):
                for cell, text in self.cells(name, "first").items():
                    stored = self.save.get_block(*cell, dimension=OVERWORLD)
                    self.assertEqual(str(stored.canonical()), text, cell)
                    want = written.get(cell, BlockState.parse("minecraft:air"))
                    self.assertEqual(stored.canonical(), want.canonical(), cell)
                    compared["cells"] += 1
                stored = {}
                for chunk in bm._chunks(low, high):
                    placed, unplaced = bm._stored_block_entities(dim, chunk, low, high)
                    self.assertEqual(unplaced, [])
                    stored.update(placed)
                texts = self.shot(name, "first")["block_entities"]
                self.assertEqual(sorted(texts), sorted(
                    ",".join(str(c) for c in cell) for cell in stored))
                for cell, tag in sorted(stored.items()):
                    game = texts[",".join(str(c) for c in cell)]
                    self.assertEqual(to_snbt(TagCompound(
                        (key, value) for key, value in tag.items()
                        if key not in _CHUNK_KEYS)), game, cell)
                    compared["block entities"] += 1
        self.assertEqual(compared, {"cells": sum(
            len(self.result["snapshots"][f"first_{index}"]["cells"])
            for index in range(len(self.boxes))), "block entities": 12})

    def test_the_hatch_opens_in_the_tick_of_its_lever_and_shuts_in_the_second(self):
        """The hatch's trapdoor open and powered in the tick of the lever's
        pull and still four ticks on, shut and unpowered in the tick of the
        push back, and its box four ticks on and at ``last`` as at
        ``first``; the other three boxes untouched by it."""
        trapdoor = self.given["HatchEntrance"]["cells"]["trapdoors"][0]
        reads = {word: BlockState.parse(self.cells("HatchEntrance", word)[trapdoor])
                 for word in ("first", "hatch_1", "hatch_2", "hatch_3", "hatch_4")}
        self.assertEqual({word: (state.name, state.properties["open"],
                                 state.properties["powered"])
                          for word, state in reads.items()},
                         {"first": ("minecraft:iron_trapdoor", "false", "false"),
                          "hatch_1": ("minecraft:iron_trapdoor", "true", "true"),
                          "hatch_2": ("minecraft:iron_trapdoor", "true", "true"),
                          "hatch_3": ("minecraft:iron_trapdoor", "false", "false"),
                          "hatch_4": ("minecraft:iron_trapdoor", "false", "false")})
        for word in ("hatch_4", "last"):
            self.assertEqual(self.cells("HatchEntrance", word),
                             self.cells("HatchEntrance", "first"))
        for name in ("HiddenDoor", "PistonDoor3", "CombinationLock"):
            self.assertEqual(self.cells(name, "hatch_4"), self.cells(name, "first"))

    def test_each_door_shuts_at_its_closed_and_opens_at_its_opened(self):
        """The hidden door a tick after its lever moving, at its ``closed``
        of 3 both leaves behind the opening and both pistons extended, at
        its ``opened`` of 3 as at ``first``; the 3x3 door at its ``closed``
        of 13 holding the shut pose the rule lays (``PistonDoor3.shut``) in
        every cell of it, and every other cell the block it holds at rest
        -- the lever, dust and repeaters powered -- with no block entity
        left in its box, at its ``opened`` of 14 as at ``first``; each at
        ``last`` as at ``first``."""
        hidden = self.given["HiddenDoor"]["cells"]
        mid = self.cells("HiddenDoor", "hidden_1")
        self.assertEqual(BlockState.parse(mid[hidden["sweep"][1]]).name,
                         "minecraft:moving_piston")
        shut = self.cells("HiddenDoor", "hidden_2")
        self.assertEqual([shut[cell] for cell in hidden["sweep"]],
                         ["minecraft:bookshelf"] * 2)
        self.assertEqual([BlockState.parse(shut[cell]).properties["extended"]
                          for cell in hidden["pistons"]], ["true"] * 2)
        self.assertEqual(self.shot("HiddenDoor", "hidden_2")["block_entities"], {})
        for word in ("hidden_3", "last"):
            self.assertEqual(self.cells("HiddenDoor", word), self.cells("HiddenDoor", "first"))
        door = self.given["PistonDoor3"]
        pose = DOOR_RULES["PistonDoor3"].shut(door["placed"])
        first = self.cells("PistonDoor3", "first")
        closed = self.cells("PistonDoor3", "door3_1")
        self.assertEqual({cell: BlockState.parse(closed[cell]).canonical() for cell in pose},
                         {cell: state.canonical() for cell, state in pose.items()})
        self.assertEqual({cell: BlockState.parse(text).name for cell, text in closed.items()
                          if cell not in pose},
                         {cell: BlockState.parse(text).name for cell, text in first.items()
                          if cell not in pose})
        self.assertEqual(self.shot("PistonDoor3", "door3_1")["block_entities"], {})
        for word in ("door3_2", "last"):
            self.assertEqual(self.cells("PistonDoor3", word), first)

    def test_the_lock_s_lamp_is_lit_in_every_read(self):
        """The lock's torch and lamp, stored lit, are lit in every read, and
        its box, its twelve comparators' outputs and its two frames are in
        every read as at ``first``: the game keeps it as written. Nothing in
        the run makes a comparator read a frame again, so this says nothing
        of whether its dial and key agree, which ``locks.json`` holds."""
        cells = self.given["CombinationLock"]["cells"]
        reads, faults = bm._entity_reads(self.result, self.boxes, self.names)
        self.assertEqual(faults, [])
        lock = self.index["CombinationLock"]
        for word in self.names:
            with self.subTest(read=word):
                held = self.cells("CombinationLock", word)
                for cell in (cells["lamp"], cells["torch"]):
                    self.assertEqual(BlockState.parse(held[cell]).properties["lit"], "true")
                self.assertEqual(held, self.cells("CombinationLock", "first"))
                self.assertEqual(self.shot("CombinationLock", word)["block_entities"],
                                 self.shot("CombinationLock", "first")["block_entities"])
                self.assertEqual(reads[word][lock], reads["first"][lock])
                self.assertEqual(sorted(spot for _, spot, *_ in reads[word][lock]),
                                 sorted(cells["frames"]))


# --------------------------------------------------------------------------
# The farms' world
# --------------------------------------------------------------------------

#: The catalog samples the farms' world writes, by name, each named here
#: rather than read through the code under test.
FARM_RULES = {
    "SmelterArray": SmelterArray(3, casing="minecraft:stone"),
    "CaneFarm": CaneFarm(3, casing="minecraft:stone"),
    "GourdFarm": GourdFarm(1, gourd="pumpkin", casing="minecraft:stone")}
#: Where the farms' seeded run is vendored.
FARMS_RESULT = os.path.join(_ROOT, *bm.FARMS_VENDOR.split("/"))
#: The farms' world ``bm.farms_world`` makes under the shipped tables, once
#: a process: ``(listing, given)``.
_FARMS: dict = {}


def _farms_made() -> tuple:
    if not _FARMS:
        made = tempfile.mkdtemp(prefix="bench-farms-made-")
        try:
            world = os.path.join(made, "world")
            given = bm.farms_world(world)
            _FARMS["made"] = (_listing(world), given)
        finally:
            shutil.rmtree(made, ignore_errors=True)
    return _FARMS["made"]


def farms_copy(directory) -> dict:
    """The farms' world, as ``bm.farms_world`` makes it under the shipped
    tables, written into ``directory``, and what that call gave; made once
    a process and written out afresh for every caller."""
    (folders, files), given = _farms_made()
    for folder in folders:
        os.makedirs(os.path.join(directory, folder), exist_ok=True)
    for relative, data in files:
        with open(os.path.join(directory, relative), "wb") as handle:
            handle.write(data)
    return given


def farm_record(name, scenario_name):
    """The family fixture's record of the farms' world's ``name`` in its
    scenario ``scenario_name``, unturned: what ``farms_measures`` reads its
    ticks from."""
    rule = FARM_RULES[name]
    family = {"SmelterArray": "smelters", "CaneFarm": "canes", "GourdFarm": "gourds"}[name]
    pin = rule.circuit().layout_digest()
    (record,) = [record for record in sc.read_cases(
        os.path.join(_ROOT, "fixtures", "machines", f"{family}.json"))
        if record.pin == pin and record.scenario_name == scenario_name
        and (record.facing, record.mirrored) == ("south", False)]
    return record


#: The blocks of the farms' world's machines no ground of the fixture holds:
#: a cell holding one is a machine written.
_MACHINE_BLOCKS = ("minecraft:hopper", "minecraft:furnace", "minecraft:chest",
                   "minecraft:piston", "minecraft:observer", "minecraft:redstone_wire",
                   "minecraft:sugar_cane", "minecraft:pumpkin_stem", "minecraft:mud",
                   "minecraft:farmland", "minecraft:glowstone", "minecraft:glass")


def _world(placed, cells) -> tuple:
    return tuple(placed.world_cell(cell) for cell in cells)


class FarmsWorldTests(unittest.TestCase):
    """``farms_world`` and ``--make-farms``, under the shipped tables, which
    hold the smelters', the canes' and the gourds' verdicts: the smelter
    array of three units, the cane farm of three columns and the pumpkin
    farm of one unit written at ``run``, each farm at an interior site, in
    air and apart; ``finish()`` leaving every machine cell as written, each
    verifying as its rule, and nothing it refuses, what it leaves to the
    game kept by machine; the ``--seeded`` command printed -- the smelter
    fed and read at its vendored measures, the cane grown and cut twice,
    the pumpkin grown until its stem attaches and cut -- taken by the
    bench's own readers of each argument, and its dry form planned with no
    game; and refused as the writer refuses, or in this code's words."""

    def setUp(self):
        self.directory = tempfile.mkdtemp(prefix="bench-farms-")
        self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)

    def test_the_three_are_written_at_run_each_farm_at_an_interior_site(self):
        given = farms_copy(self.directory)
        self.assertEqual(list(given), list(FARM_RULES))
        self.assertEqual(list(given), [name for name, _ in bm.FARMS_AT])
        positional = {"SmelterArray": False, "CaneFarm": True, "GourdFarm": True}
        left = {"SmelterArray": [], "CaneFarm": ["nets"] + ["piston"] * 3,
                "GourdFarm": ["nets", "piston"]}
        for name, at in bm.FARMS_AT:
            with self.subTest(machine=name):
                made = given[name]
                self.assertEqual(made["rule"], FARM_RULES[name])
                entry = next(e for e in catalog.RULES if e.rule == name)
                self.assertIn(made["rule"], catalog.samples(entry))
                self.assertEqual(made["placed"], FARM_RULES[name].at(*at))
                self.assertEqual(made["result"].proof.level, "run")
                self.assertEqual(made["result"].proof.reason, "")
                self.assertEqual(made["box"], made["placed"].box())
                low, high = made["placed"].box(volume=False)
                size = tuple(b - a + 1 for a, b in zip(low, high))
                site = hash_class(made["placed"].corner(), size)
                cells = made["placed"].world_cells().values()
                self.assertEqual(any(state.name in sc.POSITIONAL_BLOCKS for state in cells),
                                 positional[name])
                self.assertEqual(made["positional"], positional[name])
                self.assertEqual(made["site"], site.index)
                if positional[name]:
                    self.assertTrue(site.interior)
                    self.assertIsNotNone(sc.site_class(made["placed"].corner(), size))
                # Inside one of the fixture's two chunks of ground.
                (x0, _, z0), (x1, _, z1) = made["box"]
                self.assertEqual(len({(x0 >> 4, z0 >> 4), (x1 >> 4, z1 >> 4)}), 1)
                self.assertIn((x0 >> 4, z0 >> 4), {(-31, 0), (-30, 0)})
                prefix = f"machine {made['placed'].name!r}: not judged: "
                for line in made["unjudged"]:
                    self.assertTrue(line.startswith(prefix), line)
                self.assertEqual(sorted(bm._door_finding(line, made)
                                        for line in made["unjudged"]), left[name])
        boxes = [given[name]["box"] for name, _ in bm.FARMS_AT]
        for i, (a0, a1) in enumerate(boxes):
            for b0, b1 in boxes[i + 1:]:
                apart = max(max(b0[k] - a1[k], a0[k] - b1[k]) - 1 for k in range(3))
                self.assertGreaterEqual(apart, 3, (a0, a1, b0, b1))
        smelter = given["SmelterArray"]
        rule, placed = smelter["rule"], smelter["placed"]
        self.assertEqual(smelter["cells"], {
            "ore_hoppers": _world(placed, rule.ore_hoppers),
            "fuel_hoppers": _world(placed, rule.fuel_hoppers),
            "furnaces": _world(placed, rule.furnaces), "line": _world(placed, rule.line),
            "chest": placed.world_cell(rule.chest)})
        cane = given["CaneFarm"]
        placed = cane["placed"]
        self.assertEqual(cane["cells"], {
            "canes": _world(placed, ((0, 2, k) for k in range(3))),
            "seconds": _world(placed, ((0, 3, k) for k in range(3))),
            "tops": _world(placed, ((0, 4, k) for k in range(3))),
            "chest": placed.world_cell((0, 0, 4))})
        gourd = given["GourdFarm"]
        placed = gourd["placed"]
        self.assertEqual(gourd["cells"], {
            "stems": (placed.world_cell((0, 2, 0)),),
            "fruits": (placed.world_cell((1, 2, 0)),),
            "soils": (placed.world_cell((0, 1, 0)),),
            "hoppers": _world(placed, ((a, 0, 0) for a in range(3))),
            "chest": placed.world_cell((3, 0, 0))})

    def test_each_stands_as_written_and_verifies_as_its_rule(self):
        """Read back from what was saved, every cell of each box is the
        state the circuit settled, air where it writes none -- the cane at
        ``age`` 0, the stem at 7 and the farmland moist; each block entity
        it declares stands there and no other, every one empty; no entity
        in any box; a bench read of each box in the machine's frame pins the
        rule's own layout; and each verifies as its rule, at rest and as it
        stands."""
        given = farms_copy(self.directory)
        save = MinecraftSave.load(self.directory)
        dim = save.dimension(OVERWORLD)
        air = BlockState.parse("minecraft:air")
        counts = {"SmelterArray": 13, "CaneFarm": 6, "GourdFarm": 4}
        for name, _ in bm.FARMS_AT:
            placed = given[name]["placed"]
            low, high = given[name]["box"]
            written = placed.world_cells()
            with self.subTest(machine=name):
                for y in range(low[1], high[1] + 1):
                    for z in range(low[2], high[2] + 1):
                        for x in range(low[0], high[0] + 1):
                            standing = save.get_block(x, y, z, dimension=OVERWORLD)
                            self.assertEqual(standing.canonical(),
                                             written.get((x, y, z), air).canonical(),
                                             (x, y, z))
                held = {}
                for chunk in bm._chunks(low, high):
                    found, unplaced = bm._stored_block_entities(dim, chunk, low, high)
                    self.assertEqual(unplaced, [])
                    held.update(found)
                self.assertEqual(set(held), set(placed.world_block_entities()))
                self.assertEqual(len(held), counts[name])
                for tag in held.values():
                    self.assertEqual(list(tag.get("Items") or ()), [])
                self.assertEqual(save.entities_in(low, high, dimension=OVERWORLD).entities,
                                 [])
                read = bm.read_box(save, low, high, frame=placed.frame, dimension=OVERWORLD)
                self.assertEqual(read.layout_digest(), placed.layout_digest())
                self.assertEqual(placed.verify(save, dimension=OVERWORLD, at_rest=True), [])
                self.assertEqual(placed.verify(save, dimension=OVERWORLD), [])
        cells = given["CaneFarm"]["cells"]
        for cell in cells["canes"]:
            self.assertEqual(str(save.get_block(*cell).canonical()),
                             "minecraft:sugar_cane[age=0]")
        cells = given["GourdFarm"]["cells"]
        self.assertEqual(str(save.get_block(*cells["stems"][0]).canonical()),
                         "minecraft:pumpkin_stem[age=7]")
        self.assertEqual(str(save.get_block(*cells["soils"][0]).canonical()),
                         "minecraft:farmland[moisture=7]")

    def make_farms(self, *more):
        # The world is made before ``farms_world`` is patched, or the mock's
        # ``farms_copy`` would call the mock again from ``_farms_made`` and
        # recurse whenever this test ran before any other filled ``_FARMS``.
        _farms_made()
        with quiet() as out, \
                mock.patch.object(bm, "farms_world", side_effect=farms_copy) as made:
            code = bm.main(["--make-farms", *more])
        return code, out.getvalue(), made

    def printed(self):
        """``(world, given, args, then, out)``: the farms' world written to a
        directory, and the command ``--make-farms`` printed for it, read by
        the bench's own parser and ``--then`` reader."""
        world = os.path.join(self.directory, "made")
        code, out, made = self.make_farms(world)
        self.assertEqual(code, 0, out)
        self.assertEqual(made.call_args_list, [mock.call(world)])
        given = farms_copy(os.path.join(self.directory, "again"))
        (line,) = [line.strip() for line in out.splitlines()
                   if line.strip().startswith("python tools/bench_machine.py")]
        self.assertEqual(line, bm.farms_command(world, given, bm.farms_measures(given)))
        parser = bm._parser()
        args = parser.parse_args(shlex.split(line)[2:])
        return world, given, args, bm._then(args.then, parser), out

    def test_the_measures_are_the_vendored_records_or_refused(self):
        """The smelter's ``first`` and ``all`` and the cane's ``grown`` are
        their family fixtures' records of their layouts facing south, each
        its rule's own arithmetic; the pumpkin farm measures nothing;
        refused, in this code's words, where the family is not vendored."""
        given = farms_copy(self.directory)
        measures = bm.farms_measures(given)
        self.assertEqual(measures, {"SmelterArray": {"first": 210, "all": 626},
                                    "CaneFarm": {"grown": 31}, "GourdFarm": {}})
        self.assertEqual(measures["SmelterArray"],
                         farm_record("SmelterArray", "smelt").measures)
        self.assertEqual(measures["SmelterArray"], FARM_RULES["SmelterArray"].measures())
        self.assertEqual(measures["CaneFarm"], farm_record("CaneFarm", "harvest").measures)
        self.assertEqual(measures["CaneFarm"], FARM_RULES["CaneFarm"].measures()["harvest"])
        empty = os.path.join(self.directory, "fixtures")
        os.makedirs(empty)
        with mock.patch.object(bm, "_FIXTURES", empty), \
                self.assertRaises(NBTError) as caught:
            bm.farms_measures(given)
        self.assertEqual(str(caught.exception), (
            f"fixtures/machines/smelters.json is not there: the family has not been "
            f"vendored, so no measure of it is known (python tools/probe_machines.py "
            f"--version {proven.GAME_VERSION} --family smelters)"))

    def test_make_farms_feeds_and_grows_each_at_its_scenario_ticks(self):
        """The printed command: the three boxes; the smelter's own puts, a
        coal and three of each ore into its three units; its chest read
        holding one ingot at its ``first`` of 210 and nine at its ``all`` of
        626; the cane's three cells of every column grown for 40 ticks, read
        three high at its ``grown`` of 31 and cut at the end of its window,
        ``220 + 24 n``, with six canes in the chest, then grown again and
        cut with twelve; the pumpkin's farmland and stem grown until the
        stem attaches, for at most 600, and read cut at the end of its
        window of 724, the stem at ``age`` 7, the fruit's cell air, the
        farmland moist and one pumpkin in the chest; at ``last``, taken no
        sooner than every coal has burned out, three of each ingot and
        nothing else in the smelter's chest, every hopper and furnace empty
        and every furnace unlit, twelve canes and one pumpkin in their
        chests and nothing else, and every hopper of the pumpkin farm
        empty; vendored at ``farms.json``. Every argument is taken by the
        bench's own reader of it, and every put, growth, count and
        expectation lies in a printed box, its own machine's."""
        world, given, args, then, out = self.printed()
        names = bm.read_names(then)
        parser = bm._parser()
        boxes = [bm._box(box[:3], box[3:]) for box in args.box]
        self.assertEqual((args.world, args.seeded, args.vendor),
                         (world, True, bm.FARMS_VENDOR))
        self.assertEqual(args.vendor, "fixtures/machines/seeded/farms.json")
        self.assertEqual(os.path.normpath(os.path.join(_ROOT, args.vendor)),
                         os.path.normpath(os.path.join(SEEDED_DIR, "farms.json")))
        self.assertEqual(boxes, [given[name]["box"] for name, _ in bm.FARMS_AT])
        smelter, cane, gourd = (given[name] for name in FARM_RULES)
        s, c, g = smelter["cells"], cane["cells"], gourd["cells"]
        ores = [ore for ore, _ in stock.SMELTS]
        self.assertEqual(bm._puts(args.put), [
            put for k in range(3)
            for put in ((s["fuel_hoppers"][k], stock.FUEL, 1, 0),
                        (s["ore_hoppers"][k], ores[k], 3, 0))])
        stem = "minecraft:attached_pumpkin_stem"
        self.assertEqual(then, [
            ("wait", 210), ("read", "smelter_first"), ("wait", 416),
            ("read", "smelter_all"),
            ("grow", (c["canes"][0], c["tops"][2], 40, None)), ("wait", 31),
            ("read", "cane_grown"), ("wait", 220 + 24 * 3 - 31), ("read", "cane_cut_1"),
            ("grow", (c["canes"][0], c["tops"][2], 40, None)), ("wait", 220 + 24 * 3),
            ("read", "cane_cut_2"),
            ("grow", (g["soils"][0], g["stems"][0], 600, (g["stems"][0], stem))),
            ("wait", 724), ("read", "gourd_cut")])
        elapsed = sum(value for verb, value in then if verb == "wait")
        self.assertEqual(args.wait, 626 + 1700 - elapsed)
        self.assertEqual(bm._holds_at(args.holds_at, names, parser), [
            ("smelter_first", s["chest"], None, 1), ("smelter_all", s["chest"], None, 9),
            ("cane_cut_1", c["chest"], "minecraft:sugar_cane", 6),
            ("cane_cut_2", c["chest"], "minecraft:sugar_cane", 12),
            ("gourd_cut", g["chest"], "minecraft:pumpkin", 1)])
        empty = [(cell, None, 0) for k in range(3)
                 for cell in (s["furnaces"][k], s["ore_hoppers"][k], s["fuel_hoppers"][k],
                              s["line"][k])]
        self.assertEqual(bm._holds(args.holds), [
            (s["chest"], "minecraft:iron_ingot", 3), (s["chest"], "minecraft:gold_ingot", 3),
            (s["chest"], "minecraft:copper_ingot", 3), (s["chest"], None, 9), *empty,
            (c["chest"], None, 12), (c["chest"], "minecraft:sugar_cane", 12),
            (g["chest"], "minecraft:pumpkin", 1), (g["chest"], None, 1),
            *((cell, None, 0) for cell in g["hoppers"])])
        expects = [(name, cell, str(state))
                   for name, cell, state in bm._expects(args.expect, names, parser)]
        cut = [*((cell, "minecraft:air") for cell in c["seconds"]),
               *((cell, "minecraft:sugar_cane") for cell in c["canes"])]
        self.assertEqual(expects, [
            *(("last", cell, "minecraft:furnace[lit=false]") for cell in s["furnaces"]),
            *(("cane_grown", cell, "minecraft:sugar_cane") for cell in c["tops"]),
            *(("cane_cut_1", cell, text) for cell, text in cut),
            *(("cane_cut_2", cell, text) for cell, text in cut),
            ("gourd_cut", g["stems"][0], "minecraft:pumpkin_stem[age=7]"),
            ("gourd_cut", g["fruits"][0], "minecraft:air"),
            ("gourd_cut", g["soils"][0], "minecraft:farmland[moisture=7]")])
        self.assertEqual(bm._sames(args.same, names, parser), [])
        # Each put, growth, count and expectation lies in its own machine's box.
        index = {"smelter": 0, "cane": 1, "gourd": 2}
        for cell, *_ in bm._puts(args.put):
            self.assertEqual(bm._box_index(boxes, cell), 0)
        grows = [value for verb, value in then if verb == "grow"]
        for (low, high, _, until), at in zip(grows, (1, 1, 2)):
            self.assertTrue(bm._inside(low, *boxes[at]) and bm._inside(high, *boxes[at]))
            if until is not None:
                self.assertEqual(bm._box_index(boxes, until[0]), at)
        for name, cell, *_ in bm._holds_at(args.holds_at, names, parser):
            self.assertEqual(bm._box_index(boxes, cell), index[name.split("_")[0]])
        for name, cell, _ in expects:
            if name != "last":
                self.assertEqual(bm._box_index(boxes, cell), index[name.split("_")[0]])
        self.assertIn("SmelterArray at run, CaneFarm at run, GourdFarm at run; finish() "
                      "found nothing it refuses, and left 6 findings not judged", out)
        self.assertIn("any site, holding no dust and no piston; measured first 210, all "
                      "626 ticks; 0 findings not judged", out)
        self.assertIn(f"hash class {cane['site']}; measured grown 31 ticks; 4 findings "
                      f"not judged", out)
        self.assertIn(f"hash class {gourd['site']}; 2 findings not judged", out)

    def test_the_dry_form_of_the_printed_command_plans_without_a_game(self):
        """The printed command with ``--dry-run``, the installed game's
        version patched to the shipped table's: exit 0, every step of
        :func:`bm.seeded_steps` printed and nothing launched, six puts and
        three growths among them, and nothing written."""
        world, given, args, then, _ = self.printed()
        line = bm.farms_command(world, given, bm.farms_measures(given))
        listing = _listing(world)

        def launched(*_, **__):
            raise AssertionError("a dry run launched the game")

        with mock.patch.object(pm, "read_version", return_value=dict(VERSION)), \
                mock.patch.object(gh, "run", launched), quiet() as out:
            code = bm.main(shlex.split(line)[2:] + ["--dry-run"])
        self.assertEqual(code, 0, out.getvalue())
        printed = [json.loads(text.strip()) for text in out.getvalue().splitlines()
                   if text.startswith("  {")]
        boxes = [bm._box(box[:3], box[3:]) for box in args.box]
        self.assertEqual(printed, bm.seeded_steps(boxes, puts=bm._puts(args.put),
                                                  then=then, wait=args.wait))
        self.assertEqual(len([step for step in printed if step["op"] == "put_abs"]), 6)
        self.assertEqual(len([step for step in printed
                              if step["op"] == "random_tick_abs"]), 3)
        self.assertIn(f"seeded: 3 boxes in {OVERWORLD}, 1 file seeded, 6 puts, "
                      f"{len(then)} steps after them, a wait of {args.wait} ticks",
                      out.getvalue())
        self.assertTrue(out.getvalue().endswith("a dry run: nothing run, nothing written\n"))
        self.assertEqual(_listing(world), listing)

    def test_a_machine_written_below_run_is_refused_naming_its_family(self):
        real = Builder.machine

        def lowered(builder, placed, **kwargs):
            result = real(builder, placed, **kwargs)
            result.proof = result.proof._replace(level="model")
            return result

        world = os.path.join(self.directory, "world")
        with mock.patch.object(Builder, "machine", lowered), \
                self.assertRaises(NBTError) as caught:
            bm.farms_world(world)
        self.assertTrue(str(caught.exception).startswith(
            "the SmelterArray machine was written at model, "), str(caught.exception))
        self.assertTrue(str(caught.exception).endswith(
            f"and the farms' seeded run is asked only of a machine written at run: "
            f"vendor its family first (python tools/probe_machines.py --version "
            f"{proven.GAME_VERSION} --family smelters)"))

    def test_a_site_that_is_seamed_taken_or_not_in_air_is_refused_before_a_write(self):
        """Before any machine is written: the cane farm at a seamed site,
        naming the shifts onto an interior one; the pumpkin farm's box over
        the cane farm's; the smelter dug into the fixture's ground; and a box
        reaching a chunk the copy does not store. Nothing of any machine is
        written."""
        at = dict(bm.FARMS_AT)
        seamed = (-491, 66, -6)
        placed = FARM_RULES["CaneFarm"].at(*seamed)
        low, high = placed.box(volume=False)
        size = tuple(b - a + 1 for a, b in zip(low, high))
        self.assertIsNone(sc.site_class(placed.corner(), size))
        shifts = ", ".join(str(shift) for shift in
                           sc.nearest_interior(placed.corner(), size)[:3])
        cases = (
            ({"CaneFarm": seamed},
             (f"the CaneFarm machine holds dust or a piston and stands at {seamed}, a "
              f"seamed site, and every such machine of the farms' world stands at an "
              f"interior hash class: shift it by one of {shifts}",)),
            ({"GourdFarm": (-490, 72, 3)},
             ("the GourdFarm machine's box (-491, 73, 2)..(-487, 77, 5) overlaps the "
              "CaneFarm machine's, (-493, 73, 2)..(-490, 78, 8)",)),
            ({"SmelterArray": (-474, 58, 3)},
             ("the SmelterArray machine's box (-474, 59, 2)..(-471, 62, 4) holds "
              "minecraft:", "in the copy, and every machine of the farms' world stands "
              "in air")),
            ({"SmelterArray": (-474, 72, 40)},
             ("the SmelterArray machine's box (-474, 73, 39)..(-471, 76, 41) reaches "
              "(-474, 73, 39), in a chunk the copy does not store",)))
        for count, (moved, words) in enumerate(cases):
            sites = tuple((name, moved.get(name, at[name])) for name, _ in bm.FARMS_AT)
            world = os.path.join(self.directory, f"world{count}")
            with self.subTest(moved=moved):
                with mock.patch.object(bm, "FARMS_AT", sites), \
                        self.assertRaises(NBTError) as caught:
                    bm.farms_world(world)
                for word in words:
                    self.assertIn(word, str(caught.exception))
                save = MinecraftSave.load(world)
                for name, site in bm.FARMS_AT:
                    for cell in FARM_RULES[name].at(*site).world_cells():
                        standing = save.get_block(*cell, dimension=OVERWORLD)
                        self.assertNotIn(None if standing is None else standing.name,
                                         _MACHINE_BLOCKS, (name, cell))

    def test_what_finish_finds_is_refused_and_nothing_is_saved(self):
        """What ``finish()`` finds -- a block the game will not keep, a
        machine fault, a machine not at rest (a farm found grown among
        them), a finding not judged of no machine's, and one of a machine's
        of a kind it may not leave (a net of the smelter's) -- is refused in
        this code's words, what each may leave to the game left out of it,
        and nothing is saved."""
        real = Builder.finish

        def finding(builder, *args, **kwargs):
            found = real(builder, *args, **kwargs)
            found.unsupported.append("a torch on air")
            found.machines.append("a lamp unlit")
            found.machines_unjudged.append("a cell nobody judged")
            found.machines_unjudged.append(
                "machine 'smelter array': not judged: net ore: elsewhere")
            found.machines_not_at_rest.append("machine 'cane farm': grown")
            return found

        world = os.path.join(self.directory, "world")
        with mock.patch.object(Builder, "finish", finding), \
                self.assertRaises(NBTError) as caught:
            bm.farms_world(world)
        self.assertEqual(str(caught.exception), (
            "finish() found what a farms' world must not hold: the game will not keep "
            "a torch on air; a machine fault: a lamp unlit; not at rest: machine 'cane "
            "farm': grown; not judged: a cell nobody judged; not judged: machine "
            "'smelter array': not judged: net ore: elsewhere"))
        save = MinecraftSave.load(world)
        for name, at in bm.FARMS_AT:
            self.assertTrue(all(save.get_block(*cell).name == "minecraft:air"
                                for cell in FARM_RULES[name].at(*at).world_cells()), name)

    def test_a_directory_that_holds_something_or_another_option_is_refused(self):
        with open(os.path.join(self.directory, "keep.txt"), "w", encoding="utf-8") as handle:
            handle.write("kept")
        listing = _listing(self.directory)
        code, out, made = self.make_farms(self.directory)
        self.assertEqual(code, 2, out)
        self.assertIn(f"refused: {self.directory} is there and is not empty: the "
                      f"farms' world is made in a new directory", out)
        self.assertEqual(made.call_args_list, [])
        self.assertEqual(_listing(self.directory), listing)
        new = os.path.join(self.directory, "new")
        for more in (["--seeded"], ["--away"], ["--wait", "100"], [self.directory],
                     ["--then", "time", "18000"],
                     ["--holds-at", "last", "1", "2", "3", "any", "0"]):
            with self.subTest(more=more), quiet(), \
                    contextlib.redirect_stderr(io.StringIO()) as err:
                with self.assertRaises(SystemExit) as stopped:
                    bm.main(["--make-farms", new, *more])
                self.assertEqual(stopped.exception.code, 2)
                self.assertIn("--make-farms makes a world and goes with nothing else",
                              err.getvalue())
            self.assertFalse(os.path.exists(new))


class SeededFarmsTests(unittest.TestCase):
    """The farms' seeded run the game made, judged again. The world
    ``bm.farms_world`` makes -- a padded copy of the 26.4 fixture into which
    ``Builder.machine`` wrote the smelter array of three units, the cane
    farm of three columns and the pumpkin farm of one unit at the default
    ``proof=``, ``finish()`` run -- was seeded into the game's test server by
    the command ``--make-farms`` printed and worked in place: its three
    boxes read (``first``); the smelter fed and read at its vendored
    ``first`` and ``all``; the cane grown by ``--then grow``, read grown and
    cut, twice; the pumpkin's stem grown until it attached, then read cut;
    and a last read (``last``), once every coal had burned out. The result,
    less its timings, is ``fixtures/machines/seeded/farms.json``, which the
    steward's run G-seeded vendors.

    The oracle is that file alone: wherever it is not there every test here
    is red, by name, naming the command that makes it. The world is made
    again here by the function the run's world was made by
    (:func:`farms_copy`), and the run's arguments are those
    ``bm.farms_command`` prints for it, read by the bench's own readers: so
    the first read is held byte for byte to what the writer stores now, and
    every count, block and harvest to what the game did then. When a stem
    fruits and where each cane's item goes are the level's random, so
    nothing here holds the file to a tick the game chose: only to what the
    command asked, and to what the rules say of every read."""

    @classmethod
    def setUpClass(cls):
        cls.text = None
        if os.path.exists(FARMS_RESULT):
            with open(FARMS_RESULT, encoding="utf-8") as handle:
                cls.text = handle.read()
        cls.directory = tempfile.mkdtemp(prefix="bench-farms-seeded-")
        cls.addClassCleanup(shutil.rmtree, cls.directory, ignore_errors=True)
        cls.given = farms_copy(cls.directory)
        cls.save = MinecraftSave.load(cls.directory)
        cls.measures = bm.farms_measures(cls.given)
        parser = bm._parser()
        command = bm.farms_command(cls.directory, cls.given, cls.measures)
        cls.args = parser.parse_args(shlex.split(command)[2:])
        cls.then = bm._then(cls.args.then, parser)
        cls.names = bm.read_names(cls.then)
        cls.boxes = [bm._box(box[:3], box[3:]) for box in cls.args.box]
        cls.puts = bm._puts(cls.args.put)
        cls.holds = bm._holds(cls.args.holds)
        cls.counts = bm._holds_at(cls.args.holds_at, cls.names, parser)
        cls.expects = bm._expects(cls.args.expect, cls.names, parser)
        cls.index = {name: index for index, (name, _) in enumerate(bm.FARMS_AT)}

    def setUp(self):
        if self.text is None:
            self.fail(f"{bm.FARMS_VENDOR} is not there: the farms' seeded run has not "
                      f"been vendored (python tools/bench_machine.py --make-farms DIR, "
                      f"then the --seeded command it prints)")
        self.result = json.loads(self.text)

    def shot(self, name, word) -> dict:
        return self.result["snapshots"][f"{word}_{self.index[name]}"]

    def cells(self, name, word) -> dict:
        return bm._snapshot_cells(self.shot(name, word))

    def held(self, name, word, cell) -> dict:
        """``{item: count}`` the container at ``cell`` holds in the read
        ``word`` of ``name``'s box."""
        text = self.shot(name, word)["block_entities"][",".join(str(c) for c in cell)]
        found = {}
        for stack in parse_snbt(text).get("Items") or ():
            found[str(stack["id"])] = found.get(str(stack["id"]), 0) + int(stack["count"])
        return found

    def faults(self, **changed) -> list:
        asked = {"holds": self.holds, "then": self.then, "expects": self.expects,
                 "counts": self.counts, **changed}
        return bm.seeded_faults(self.result, self.save, self.boxes,
                                dimension=OVERWORLD, **asked)

    def test_the_vendored_result_is_the_seeded_run_the_command_names(self):
        """The result is what the bench vendors of the seeded run of the
        printed command: a file ``seeded/`` may hold; its id and dimension,
        no timing kept; each event the step the bench handed the driver, in
        order -- each box's chunks forced, each put made, each growth begun
        over its box, the pumpkin's with its stop -- a snapshot of each box
        at each read, the whole box; and no entity in any box in any read:
        every item the harvests dropped was picked up."""
        self.assertIn(os.path.basename(FARMS_RESULT), SEEDED_FILES)
        self.assertEqual((self.result["id"], self.result["dimension"]),
                         (bm.SEEDED_ID, OVERWORLD))
        self.assertEqual(bm.seeded_record(self.result), self.result)
        self.assertEqual(self.boxes, [self.given[name]["box"] for name, _ in bm.FARMS_AT])
        steps = [step for step in bm.seeded_steps(self.boxes, puts=self.puts,
                                                  then=self.then, wait=self.args.wait)
                 if step["op"] not in ("snapshot_abs", "wait")]
        events = self.result["events"]
        self.assertEqual([event["op"] for event in events], [step["op"] for step in steps])
        for order, (event, step) in enumerate(zip(events, steps)):
            with self.subTest(event=order, op=event["op"]):
                for key in sorted(set(event) & set(step)):
                    self.assertEqual(event[key], step[key], key)
        puts = [event for event in events if event["op"] == "put_abs"]
        self.assertEqual([(tuple(event["at"]), event["item"], event["count"], event["done"])
                          for event in puts],
                         [(cell, item, count, True) for cell, item, count, _ in self.puts])
        grows = [event for event in events if event["op"] == "random_tick_abs"]
        self.assertEqual([(tuple(event["from"]), tuple(event["to"]), event["ticks"],
                           event.get("until")) for event in grows],
                         [(low, high, ticks, None if until is None else
                           {"at": list(until[0]), "block": until[1]})
                          for verb, (low, high, ticks, until) in
                          ((verb, value) for verb, value in self.then if verb == "grow")])
        self.assertEqual(sorted(self.result["snapshots"]),
                         sorted(f"{word}_{index}" for index in range(len(self.boxes))
                                for word in self.names))
        for word in self.names:
            for index, (low, high) in enumerate(self.boxes):
                shot = self.result["snapshots"][f"{word}_{index}"]
                self.assertEqual((shot["from"], shot["to"]), (list(low), list(high)))
                self.assertEqual(len(shot["cells"]), (high[0] - low[0] + 1)
                                 * (high[1] - low[1] + 1) * (high[2] - low[2] + 1))
        reads = [event for event in events if event["op"] == "entities_abs"]
        self.assertEqual(len(reads), len(self.names) * len(self.boxes))
        self.assertEqual([event["entities"] for event in reads], [[]] * len(reads))

    def test_seeded_faults_finds_nothing_again_and_finds_what_is_asked_otherwise(self):
        """The judge the run was held by finds nothing in the game's result
        over the world made again. Asked otherwise, it finds what the game
        held, in this code's words: seven canes at the first cut where the
        game held six, and a third cane standing where the game held air."""
        self.assertEqual(self.faults(), [])
        chest = self.given["CaneFarm"]["cells"]["chest"]
        self.assertEqual(self.faults(counts=[("cane_cut_1", chest, "minecraft:sugar_cane",
                                              7)]), [
            f"{chest}: 7 minecraft:sugar_cane was asked, and the game's cane_cut_1 "
            f"snapshot holds 6"])
        top = self.given["CaneFarm"]["cells"]["tops"][0]
        cane = BlockState.parse("minecraft:sugar_cane")
        held = BlockState.parse(self.cells("CaneFarm", "cane_cut_1")[top])
        self.assertEqual(self.faults(expects=[("cane_cut_1", top, cane)]), [
            f"{top}: --expect asked {cane} in the read cane_cut_1, and the game held "
            f"{held} there"])

    def test_the_first_read_is_byte_for_byte_what_the_writer_stored(self):
        """Before any put or growth, the game held each box as the writer
        stored it, byte for byte: every cell's state the game's own text of
        the state stored there, and that state the one the circuit settled,
        air where it writes none; every block entity stored, less the keys a
        chunk adds, the game's text of it -- the smelter's nine hoppers,
        three furnaces and chest, each farm's hoppers and chest, all
        empty."""
        dim = self.save.dimension(OVERWORLD)
        compared = {"cells": 0, "block entities": 0}
        for name, _ in bm.FARMS_AT:
            low, high = self.given[name]["box"]
            written = self.given[name]["placed"].world_cells()
            with self.subTest(machine=name):
                for cell, text in self.cells(name, "first").items():
                    stored = self.save.get_block(*cell, dimension=OVERWORLD)
                    self.assertEqual(str(stored.canonical()), text, cell)
                    want = written.get(cell, BlockState.parse("minecraft:air"))
                    self.assertEqual(stored.canonical(), want.canonical(), cell)
                    compared["cells"] += 1
                stored = {}
                for chunk in bm._chunks(low, high):
                    placed, unplaced = bm._stored_block_entities(dim, chunk, low, high)
                    self.assertEqual(unplaced, [])
                    stored.update(placed)
                texts = self.shot(name, "first")["block_entities"]
                self.assertEqual(sorted(texts), sorted(
                    ",".join(str(c) for c in cell) for cell in stored))
                for cell, tag in sorted(stored.items()):
                    game = texts[",".join(str(c) for c in cell)]
                    self.assertEqual(to_snbt(TagCompound(
                        (key, value) for key, value in tag.items()
                        if key not in _CHUNK_KEYS)), game, cell)
                    compared["block entities"] += 1
        self.assertEqual(compared, {"cells": sum(
            len(self.result["snapshots"][f"first_{index}"]["cells"])
            for index in range(len(self.boxes))), "block entities": 13 + 6 + 4})

    def test_the_smelter_holds_one_ingot_at_its_first_and_nine_at_its_all(self):
        """The smelter's chest holds one ingot at its vendored ``first`` and
        three of each ingot at its ``all``, and at ``last`` the same, every
        hopper and furnace empty and every furnace unlit; the farms' boxes
        stand as at ``first`` until their growths begin."""
        cells = self.given["SmelterArray"]["cells"]
        chest = cells["chest"]
        self.assertEqual(sum(self.held("SmelterArray", "smelter_first", chest).values()), 1)
        nine = {"minecraft:iron_ingot": 3, "minecraft:gold_ingot": 3,
                "minecraft:copper_ingot": 3}
        for word in ("smelter_all", "last"):
            self.assertEqual(self.held("SmelterArray", word, chest), nine)
        for cell in (*cells["ore_hoppers"], *cells["fuel_hoppers"], *cells["line"],
                     *cells["furnaces"]):
            self.assertEqual(self.held("SmelterArray", "last", cell), {}, cell)
        last = self.cells("SmelterArray", "last")
        self.assertEqual([BlockState.parse(last[cell]).properties["lit"]
                          for cell in cells["furnaces"]], ["false"] * 3)
        for name in ("CaneFarm", "GourdFarm"):
            for word in ("smelter_first", "smelter_all"):
                self.assertEqual(self.cells(name, word), self.cells(name, "first"))

    def test_the_cane_grows_three_high_and_is_cut_twice(self):
        """Each column three canes high at the cane's vendored ``grown``,
        nothing cut yet; at each cut its second and third cells air and its
        first cane, two canes a column more in the chest each time --
        nothing was replanted -- and the chest holding canes alone."""
        cells = self.given["CaneFarm"]["cells"]
        grown = self.cells("CaneFarm", "cane_grown")
        for cell in (*cells["canes"], *cells["seconds"], *cells["tops"]):
            self.assertEqual(BlockState.parse(grown[cell]).name, "minecraft:sugar_cane",
                             cell)
        self.assertEqual(self.held("CaneFarm", "cane_grown", cells["chest"]), {})
        for word, count in (("cane_cut_1", 6), ("cane_cut_2", 12), ("last", 12)):
            with self.subTest(read=word):
                held = self.cells("CaneFarm", word)
                self.assertEqual([BlockState.parse(held[cell]).name
                                  for cell in (*cells["seconds"], *cells["tops"])],
                                 ["minecraft:air"] * 6)
                self.assertEqual([BlockState.parse(held[cell]).name
                                  for cell in cells["canes"]], ["minecraft:sugar_cane"] * 3)
                self.assertEqual(self.held("CaneFarm", word, cells["chest"]),
                                 {"minecraft:sugar_cane": count})

    def test_the_pumpkin_is_grown_cut_and_collected(self):
        """The stem at ``age`` 7 and no fruit at ``first``; at the cut the
        stem at ``age`` 7 again, its fruit's cell air, its farmland moist,
        and one pumpkin in the chest, every hopper empty, as at ``last``;
        the smelter and the cane untouched by the pumpkin's growth."""
        cells = self.given["GourdFarm"]["cells"]
        stem, fruit, soil = cells["stems"][0], cells["fruits"][0], cells["soils"][0]
        for word in ("first", "gourd_cut", "last"):
            with self.subTest(read=word):
                held = self.cells("GourdFarm", word)
                self.assertEqual(held[stem], "minecraft:pumpkin_stem[age=7]")
                self.assertEqual(held[fruit], "minecraft:air")
                self.assertEqual(held[soil], "minecraft:farmland[moisture=7]")
        self.assertEqual(self.held("GourdFarm", "first", cells["chest"]), {})
        for word in ("gourd_cut", "last"):
            self.assertEqual(self.held("GourdFarm", word, cells["chest"]),
                             {"minecraft:pumpkin": 1})
            for cell in cells["hoppers"]:
                self.assertEqual(self.held("GourdFarm", word, cell), {}, cell)
        for name in ("SmelterArray", "CaneFarm"):
            self.assertEqual(self.cells(name, "gourd_cut"), self.cells(name, "last"))



# --------------------------------------------------------------------------
# The flyers' world
# --------------------------------------------------------------------------

#: The catalog samples the flyers' world writes, by the label each is written
#: under, each named here rather than read through the code under test.
FLYER_RULES = {
    "level flyer": FlyingMachine(3, heading="level", sticky="slime"),
    "upright flyer": FlyingMachine(3, heading="up", sticky="honey"),
    "seven-segment display": SevenSegment(casing="minecraft:stone")}
#: The codes the display is set to, in order, named here: the Gray path's
#: first eight after 0, then 8 and back at 0.
DISPLAY_CODES = (0, 1, 3, 2, 6, 7, 5, 4, 12, 8, 0)
#: Each lever of the display by the value it stands for.
DISPLAY_LEVERS = {8: "d", 4: "c", 2: "b", 1: "a"}
#: Where the flyers' seeded run is vendored.
FLYERS_RESULT = os.path.join(_ROOT, *bm.FLYERS_VENDOR.split("/"))
#: The flyers' world ``bm.flyers_world`` makes under the shipped tables, once
#: a process: ``(listing, given)``.
_FLYERS: dict = {}
_AIR = BlockState.parse("minecraft:air")
#: The blocks of the flyers' world's machines no ground of the fixture holds:
#: a cell holding one is a machine written.
_FLYER_BLOCKS = ("minecraft:obsidian", "minecraft:slime_block", "minecraft:honey_block",
                 "minecraft:observer", "minecraft:sticky_piston", "minecraft:lever",
                 "minecraft:redstone_lamp", "minecraft:redstone_wire",
                 "minecraft:redstone_torch", "minecraft:redstone_wall_torch",
                 "minecraft:repeater")


def _flyers_made() -> tuple:
    """``(listing, given)``, made once a process, with ``_FLYERS["calls"]``
    what each ``Builder.machine`` call of the making was handed: whether
    its Builder has a worksite's guard, and its ``name=``,
    ``allow_destruction=`` and ``walk=``."""
    if not _FLYERS:
        made = tempfile.mkdtemp(prefix="bench-flyers-made-")
        calls = []
        real = Builder.machine

        def recorded(builder, placed, **kwargs):
            calls.append((builder.guard is not None, kwargs.get("name"),
                          kwargs.get("allow_destruction"), kwargs.get("walk")))
            return real(builder, placed, **kwargs)

        try:
            world = os.path.join(made, "world")
            with mock.patch.object(Builder, "machine", recorded):
                given = bm.flyers_world(world)
            _FLYERS["made"] = (_listing(world), given)
            _FLYERS["calls"] = tuple(calls)
        finally:
            shutil.rmtree(made, ignore_errors=True)
    return _FLYERS["made"]


def flyers_copy(directory) -> dict:
    """The flyers' world, as ``bm.flyers_world`` makes it under the shipped
    tables, worksite and all, written into ``directory``, and what that call
    gave; made once a process and written out afresh for every caller."""
    (folders, files), given = _flyers_made()
    for folder in folders:
        os.makedirs(os.path.join(directory, folder), exist_ok=True)
    for relative, data in files:
        with open(os.path.join(directory, relative), "wb") as handle:
            handle.write(data)
    return given


def _flyer_legs(rule) -> tuple:
    """``(lever, Still name)`` of each leg of a flyer's ``trip``, in order."""
    return (("launch", "out_1"), ("recall", "back_1"), ("launch", "out_2"),
            ("recall", "back_2"))


def _far(rule) -> int:
    """Where a flyer's engine stands at its other dock, as ``engine``
    counts."""
    return rule.distance - rule.rest


class FlyersWorldTests(unittest.TestCase):
    """``flyers_world`` and ``--make-flyers``, under the shipped tables, which
    hold the flyers' and the displays' verdicts: the level flyer of distance
    3 in slime, the upright one of distance 3 in honey and the seven-segment
    display on stone written at ``run`` through a worksite's builder -- each
    flyer with ``allow_destruction=True`` -- at interior sites, in air and
    apart, the worksite accepted; ``finish()`` leaving every machine cell as
    written, each verifying clean as its rule; the ``--seeded`` command
    printed -- each flyer out and back twice, read at its far dock and at
    rest at its vendored measures, the display set along the Gray path and
    back at 0 -- taken by the bench's own readers of each argument, and its
    dry form planned with no game; and refused as the writer refuses, or in
    this code's words."""

    def setUp(self):
        self.directory = tempfile.mkdtemp(prefix="bench-flyers-")
        self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)

    def test_the_three_are_written_at_run_through_a_worksites_builder(self):
        """Each machine is written by ``Builder.machine`` from the builder of
        a worksite over the copy -- a Builder with a guard -- under its
        label, the flyers with ``allow_destruction=True`` and the display
        without it, each at ``run`` at an interior hash class; the boxes
        three cells apart or more, each flyer inside one chunk; what
        ``finish()`` left of each kept by machine; and the worksite accepted,
        its snapshot under ``worksites/``, which no seeded file is."""
        world = os.path.join(self.directory, "world")
        given = flyers_copy(world)
        self.assertEqual(_FLYERS["calls"], ((True, "level flyer", True, False),
                                            (True, "upright flyer", True, False),
                                            (True, "seven-segment display", False, False)))
        self.assertEqual(list(given), list(FLYER_RULES))
        self.assertEqual(list(given), [label for label, _ in bm.FLYERS_AT])
        left = {"level flyer": ["nets"], "upright flyer": ["nets"],
                "seven-segment display": []}
        for label, at in bm.FLYERS_AT:
            with self.subTest(machine=label):
                made = given[label]
                self.assertEqual(made["label"], label)
                self.assertEqual(made["rule"], FLYER_RULES[label])
                entry = next(e for e in catalog.RULES
                             if e.rule == type(FLYER_RULES[label]).__name__)
                self.assertIn(made["rule"], catalog.samples(entry))
                self.assertEqual(made["family"], entry.family)
                self.assertEqual(made["placed"], FLYER_RULES[label].at(*at))
                self.assertEqual(made["placed"].destructive, label != "seven-segment display")
                self.assertEqual(made["result"].proof.level, "run")
                self.assertEqual(made["result"].proof.reason, "")
                self.assertEqual(made["box"], made["placed"].box())
                low, high = made["placed"].box(volume=False)
                size = tuple(b - a + 1 for a, b in zip(low, high))
                site = hash_class(made["placed"].corner(), size)
                self.assertTrue(made["positional"])
                self.assertTrue(site.interior)
                self.assertEqual(made["site"], site.index)
                prefix = f"machine {label!r}: not judged: "
                for line in made["unjudged"]:
                    self.assertTrue(line.startswith(prefix), line)
                self.assertEqual(sorted(bm._door_finding(line, made)
                                        for line in made["unjudged"]), left[label])
                if label != "seven-segment display":
                    (x0, _, z0), (x1, _, z1) = made["box"]
                    self.assertEqual(len({(x0 >> 4, z0 >> 4), (x1 >> 4, z1 >> 4)}), 1)
                    self.assertTrue(made["placed"].flights)
        boxes = [given[label]["box"] for label, _ in bm.FLYERS_AT]
        for i, (a0, a1) in enumerate(boxes):
            for b0, b1 in boxes[i + 1:]:
                apart = max(max(b0[k] - a1[k], a0[k] - b1[k]) - 1 for k in range(3))
                self.assertGreaterEqual(apart, 3, (a0, a1, b0, b1))
        (summary,) = list_worksites(world)
        self.assertEqual(summary.name, bm.FLYERS_WORKSITE)
        self.assertIsNone(summary.problem)
        self.assertTrue(summary.accepted)
        save = MinecraftSave.load(world)
        self.assertEqual(bm.seed_files(save, boxes, OVERWORLD),
                         [os.path.join("dimensions", "minecraft", "overworld", "region",
                                       "r.-1.0.mca")])
        level = given["level flyer"]
        rule, placed = level["rule"], level["placed"]
        ports = rule.circuit().ports
        self.assertEqual(level["cells"], {
            "launch": placed.world_cell(ports["launch"].cell),
            "recall": placed.world_cell(ports["recall"].cell),
            "rest": tuple(placed.world_cell(cell) for cell in rule.engine(0)),
            "far": tuple(placed.world_cell(cell) for cell in rule.engine(3))})
        display = given["seven-segment display"]
        rule, placed = display["rule"], display["placed"]
        self.assertEqual(display["cells"], {
            "levers": tuple(placed.world_cell(rule.LEVERS[n]) for n in "dcba"),
            "lamps": tuple(placed.world_cell(rule.LAMPS[s]) for s in "abcdefg")})

    def test_each_stands_as_written_and_verifies_clean(self):
        """Read back from what was saved, every cell of each box is the state
        the circuit settled, air where it writes none; no block entity and
        no entity in any box; a bench read of each box in the machine's
        frame pins the rule's own layout; and each verifies clean as its
        rule, at rest, as it stands and with its motion asked."""
        given = flyers_copy(self.directory)
        save = MinecraftSave.load(self.directory)
        dim = save.dimension(OVERWORLD)
        for label, _ in bm.FLYERS_AT:
            placed = given[label]["placed"]
            low, high = given[label]["box"]
            written = placed.world_cells()
            with self.subTest(machine=label):
                for y in range(low[1], high[1] + 1):
                    for z in range(low[2], high[2] + 1):
                        for x in range(low[0], high[0] + 1):
                            standing = save.get_block(x, y, z, dimension=OVERWORLD)
                            self.assertEqual(standing.canonical(),
                                             written.get((x, y, z), _AIR).canonical(),
                                             (x, y, z))
                for chunk in bm._chunks(low, high):
                    found, unplaced = bm._stored_block_entities(dim, chunk, low, high)
                    self.assertEqual((len(found), unplaced), (0, []))
                self.assertEqual(save.entities_in(low, high, dimension=OVERWORLD).entities,
                                 [])
                read = bm.read_box(save, low, high, frame=placed.frame, dimension=OVERWORLD)
                self.assertEqual(read.layout_digest(), placed.layout_digest())
                self.assertEqual(placed.verify(save, dimension=OVERWORLD, at_rest=True), [])
                self.assertEqual(placed.verify(save, dimension=OVERWORLD), [])
                self.assertEqual(placed.verify(save, dimension=OVERWORLD, at_rest=True,
                                               motion=True), [])

    def test_the_display_is_set_along_the_gray_path_and_back_at_0(self):
        """``display_scenario``: the display's own ``count`` up to code 12,
        step for step, then the four lever thrown back to 8 and the eight
        lever to 0, each a ``Wait`` of ``SETTLE`` and seven reads of its
        code, then the box held to rest; refused where a step is no one
        lever's throw."""
        rule = FLYER_RULES["seven-segment display"]
        self.assertEqual(bm.DISPLAY_CODES, DISPLAY_CODES)
        scenario = bm.display_scenario(rule)
        (count,) = rule.scenarios()
        self.assertEqual(scenario.steps[:10 + 8 * 9], count.steps[:10 + 8 * 9])
        rest = scenario.steps[10 + 8 * 9:]
        self.assertEqual(len(rest), 2 * 9 + 1)
        for k, (code, lever) in enumerate(((8, "c"), (0, "d"))):
            steps = rest[9 * k:9 * (k + 1)]
            self.assertEqual(steps[:2], (Use(rule.LEVERS[lever]), Wait(rule.SETTLE)))
            self.assertEqual(steps[2:], tuple(
                Expect(rule.LAMPS[seg], {"lit": "true" if seg in rule.TABLE[code]
                                         else "false"}) for seg in "abcdefg"))
        self.assertEqual(rest[-1], Unchanged("rest", name="restored"))
        with mock.patch.object(bm, "DISPLAY_CODES", (0, 3)), \
                self.assertRaises(NBTError) as caught:
            bm.display_scenario(rule)
        self.assertEqual(str(caught.exception), "the display's seeded codes go from 0 to "
                                                "3, which is no one lever's throw")

    def test_the_measures_are_the_vendored_records_or_refused(self):
        """Each flyer's four legs are the flyers fixture's record of its layout
        facing south, each its rule's own arithmetic -- 34 ticks a leg, the
        upright one's ``back_2`` 38, started by pushing its top lever back;
        the display measures nothing; refused, in this code's words, where
        the family is not vendored."""
        given = flyers_copy(self.directory)
        measures = bm.flyers_measures(given)
        legs = {"out_1": 34, "back_1": 34, "out_2": 34}
        self.assertEqual(measures, {"level flyer": {**legs, "back_2": 34},
                                    "upright flyer": {**legs, "back_2": 38},
                                    "seven-segment display": {}})
        for label in ("level flyer", "upright flyer"):
            rule = FLYER_RULES[label]
            pin = rule.circuit().layout_digest()
            (record,) = [record for record in sc.read_cases(
                os.path.join(_ROOT, "fixtures", "machines", "flyers.json"))
                if record.pin == pin and record.scenario_name == "trip"
                and (record.facing, record.mirrored) == ("south", False)]
            self.assertEqual(measures[label], record.measures)
            self.assertEqual(measures[label], dict(rule.arithmetic()))
        empty = os.path.join(self.directory, "fixtures")
        os.makedirs(empty)
        with mock.patch.object(bm, "_FIXTURES", empty), \
                self.assertRaises(NBTError) as caught:
            bm.flyers_measures(given)
        self.assertEqual(str(caught.exception), (
            f"fixtures/machines/flyers.json is not there: the family has not been "
            f"vendored, so no measure of it is known (python tools/probe_machines.py "
            f"--version {proven.GAME_VERSION} --family flyers)"))

    def make_flyers(self, *more):
        # The world is made before ``flyers_world`` is patched, or the mock's
        # ``flyers_copy`` would call the mock again from ``_flyers_made``.
        _flyers_made()
        with quiet() as out, \
                mock.patch.object(bm, "flyers_world", side_effect=flyers_copy) as made:
            code = bm.main(["--make-flyers", *more])
        return code, out.getvalue(), made

    def printed(self):
        """``(world, given, args, then, out)``: the flyers' world written to a
        directory, and the command ``--make-flyers`` printed for it, read by
        the bench's own parser and ``--then`` reader."""
        world = os.path.join(self.directory, "made")
        code, out, made = self.make_flyers(world)
        self.assertEqual(code, 0, out)
        self.assertEqual(made.call_args_list, [mock.call(world)])
        given = flyers_copy(os.path.join(self.directory, "again"))
        (line,) = [line.strip() for line in out.splitlines()
                   if line.strip().startswith("python tools/bench_machine.py")]
        self.assertEqual(line, bm.flyers_command(world, given, bm.flyers_measures(given)))
        parser = bm._parser()
        args = parser.parse_args(shlex.split(line)[2:])
        return world, given, args, bm._then(args.then, parser), out

    def test_make_flyers_flies_each_twice_and_sets_the_display(self):
        """The printed command: the three boxes; each flyer's launch lever
        used and the flyer read at its ``out`` measure, its recall lever used
        and read at its ``back``, twice -- the upright one's top lever used
        where it hangs; the display's lever for each step of the codes used
        and read ``SETTLE`` ticks on; every read it expects named: each
        flyer's engine whole at its far dock with the rest cells it left air
        after each launch, and at rest after each recall; the display's seven
        lamps at rest at ``first`` and as its table shows each code; each
        box at its last read as at ``first``, and every box at ``last`` as
        at ``first``; vendored at ``flyers.json``; no put, count or growth.
        Every argument is taken by the bench's own reader of it, and every
        use and expectation lies in its own machine's box."""
        world, given, args, then, out = self.printed()
        names = bm.read_names(then)
        parser = bm._parser()
        boxes = [bm._box(box[:3], box[3:]) for box in args.box]
        self.assertEqual((args.world, args.seeded, args.vendor),
                         (world, True, bm.FLYERS_VENDOR))
        self.assertEqual(args.vendor, "fixtures/machines/seeded/flyers.json")
        self.assertEqual(os.path.normpath(os.path.join(_ROOT, args.vendor)),
                         os.path.normpath(os.path.join(SEEDED_DIR, "flyers.json")))
        self.assertEqual(boxes, [given[label]["box"] for label, _ in bm.FLYERS_AT])
        self.assertEqual((args.put, args.holds, args.holds_at, args.wait),
                         ([], [], [], bm.SEEDED_WAIT))
        want_then, want_expects, want_same = [], [], []
        for label, prefix in (("level flyer", "level"), ("upright flyer", "upright")):
            rule = FLYER_RULES[label]
            placed = given[label]["placed"]
            ports = rule.circuit().ports
            arithmetic = rule.arithmetic()
            far, home = (rule.circuit().flight_pose(name, 3) for name in ("out", "back"))
            for k, (lever, leg) in enumerate(_flyer_legs(rule), 1):
                read = f"{prefix}_{k}"
                want_then += [("use", placed.world_cell(ports[lever].cell)),
                              ("wait", arithmetic[leg]), ("read", read)]
                if lever == "launch":
                    cells = rule.engine(_far(rule))
                    want_expects += [(read, placed.world_cell(cell), far[cell].canonical())
                                     for cell in cells]
                    want_expects += [(read, placed.world_cell(cell), _AIR)
                                     for cell in rule.engine(rule.rest) if cell not in cells]
                else:
                    want_expects += [(read, placed.world_cell(cell), home[cell].canonical())
                                     for cell in rule.engine(rule.rest)]
            want_same.append(("first", f"{prefix}_4", given[label]["box"]))
        rule = FLYER_RULES["seven-segment display"]
        placed = given["seven-segment display"]["placed"]

        def lamps(read, code):
            return [(read, placed.world_cell(rule.LAMPS[seg]), BlockState.parse(
                f"minecraft:redstone_lamp[lit={'true' if seg in rule.TABLE[code] else 'false'}]"))
                for seg in "abcdefg"]

        want_expects += lamps("first", 0)
        for k, (before, after) in enumerate(zip(DISPLAY_CODES, DISPLAY_CODES[1:]), 1):
            lever = DISPLAY_LEVERS[before ^ after]
            want_then += [("use", placed.world_cell(rule.LEVERS[lever])),
                          ("wait", rule.SETTLE), ("read", f"display_{k}")]
            want_expects += lamps(f"display_{k}", after)
        want_same.append(("first", "display_10", given["seven-segment display"]["box"]))
        want_same += [("first", "last", box) for box in boxes]
        self.assertEqual(then, want_then)
        self.assertEqual(rule.SETTLE, 20)
        self.assertEqual(names, ("first", *(f"level_{k}" for k in range(1, 5)),
                                 *(f"upright_{k}" for k in range(1, 5)),
                                 *(f"display_{k}" for k in range(1, 11)), "last"))
        expects = [(name, cell, state.canonical())
                   for name, cell, state in bm._expects(args.expect, names, parser)]
        self.assertEqual(expects, [(name, cell, state.canonical())
                                   for name, cell, state in want_expects])
        self.assertEqual(bm._sames(args.same, names, parser), want_same)
        # Each use and expectation lies in its own machine's box.
        index = {"level": 0, "upright": 1, "display": 2, "first": 2}
        for verb, value in then:
            if verb == "use":
                self.assertIn(bm._box_index(boxes, value), (0, 1, 2))
        for name, cell, _ in expects:
            self.assertEqual(bm._box_index(boxes, cell), index[name.split("_")[0]])
        self.assertIn(f"through worksite {bm.FLYERS_WORKSITE!r}, accepted: the level flyer "
                      f"at run, the upright flyer at run, the seven-segment display at "
                      f"run; finish() found nothing it refuses, and left 2 findings not "
                      f"judged", out)
        self.assertIn(f"hash class {given['level flyer']['site']}; measured out_1 34, "
                      f"back_1 34, out_2 34, back_2 34 ticks; 1 finding not judged", out)
        self.assertIn(f"hash class {given['upright flyer']['site']}; measured out_1 34, "
                      f"back_1 34, out_2 34, back_2 38 ticks; 1 finding not judged", out)
        self.assertIn(f"hash class {given['seven-segment display']['site']}; 0 findings "
                      f"not judged", out)

    def test_the_dry_form_of_the_printed_command_plans_without_a_game(self):
        """The printed command with ``--dry-run``, the installed game's
        version patched to the shipped table's: exit 0, every step of
        :func:`bm.seeded_steps` printed and nothing launched, one region file
        seeded -- not the worksite's snapshot -- and nothing written."""
        world, given, args, then, _ = self.printed()
        line = bm.flyers_command(world, given, bm.flyers_measures(given))
        listing = _listing(world)

        def launched(*_, **__):
            raise AssertionError("a dry run launched the game")

        with mock.patch.object(pm, "read_version", return_value=dict(VERSION)), \
                mock.patch.object(gh, "run", launched), quiet() as out:
            code = bm.main(shlex.split(line)[2:] + ["--dry-run"])
        self.assertEqual(code, 0, out.getvalue())
        printed = [json.loads(text.strip()) for text in out.getvalue().splitlines()
                   if text.startswith("  {")]
        boxes = [bm._box(box[:3], box[3:]) for box in args.box]
        self.assertEqual(printed, bm.seeded_steps(boxes, then=then, wait=args.wait))
        self.assertEqual(len([step for step in printed if step["op"] == "pull_abs"]), 18)
        self.assertIn(f"seeded: 3 boxes in {OVERWORLD}, 1 file seeded, 0 puts, "
                      f"{len(then)} steps after them, a wait of {args.wait} ticks",
                      out.getvalue())
        self.assertTrue(out.getvalue().endswith("a dry run: nothing run, nothing written\n"))
        self.assertEqual(_listing(world), listing)

    def test_a_flyer_from_a_builder_no_worksite_made_is_refused(self):
        """What the worksite is for: written as the farms' world writes, by
        a plain Builder over the copy, the level flyer is refused by the
        writer, and nothing is written."""
        world = os.path.join(self.directory, "world")
        with mock.patch.object(bm.Worksite, "builder",
                               lambda site: Builder(site.save, dimension=OVERWORLD)), \
                self.assertRaises(Refused) as caught:
            bm.flyers_world(world)
        self.assertIn("a destructive machine is built only from a worksite's "
                      "site.builder(), so restore() can take it back", str(caught.exception))
        save = MinecraftSave.load(world)
        for label, at in bm.FLYERS_AT:
            self.assertTrue(all(save.get_block(*cell).name == "minecraft:air"
                                for cell in FLYER_RULES[label].at(*at).world_cells()), label)

    def test_a_machine_written_below_run_is_refused_naming_its_family(self):
        real = Builder.machine

        def lowered(builder, placed, **kwargs):
            result = real(builder, placed, **kwargs)
            result.proof = result.proof._replace(level="tiled")
            return result

        world = os.path.join(self.directory, "world")
        with mock.patch.object(Builder, "machine", lowered), \
                self.assertRaises(NBTError) as caught:
            bm.flyers_world(world)
        self.assertTrue(str(caught.exception).startswith(
            "the level flyer machine was written at tiled, "), str(caught.exception))
        self.assertTrue(str(caught.exception).endswith(
            f"and the flyers' seeded run is asked only of a machine written at run: "
            f"vendor its family first (python tools/probe_machines.py --version "
            f"{proven.GAME_VERSION} --family flyers)"))

    def test_a_site_that_is_seamed_taken_or_not_in_air_is_refused_before_a_write(self):
        """Before any machine is written: the display at a seamed site,
        naming the shifts onto an interior one; the upright flyer's box over
        the level flyer's; and a flyer dug into the fixture's ground. Nothing
        of any machine is written, and the worksite is not accepted."""
        at = dict(bm.FLYERS_AT)
        seamed = (-476, 60, 0)
        corner, size = self._corner_size("seven-segment display", seamed)
        self.assertIsNone(sc.site_class(corner, size))
        shifts = ", ".join(str(shift) for shift in sc.nearest_interior(corner, size)[:3])
        cases = (
            ({"seven-segment display": seamed},
             (f"the seven-segment display machine holds dust or a piston and stands at "
              f"{seamed}, a seamed site, and every such machine of the flyers' world "
              f"stands at an interior hash class: shift it by one of {shifts}",)),
            ({"upright flyer": (-487, 72, 40)},
             ("the upright flyer machine's box", "overlaps the level flyer machine's")),
            ({"level flyer": (-490, 58, 8)},
             ("the level flyer machine's box", "holds minecraft:",
              "in the copy, and every machine of the flyers' world stands in air")))
        for count, (moved, words) in enumerate(cases):
            sites = tuple((label, moved.get(label, at[label])) for label, _ in bm.FLYERS_AT)
            world = os.path.join(self.directory, f"world{count}")
            with self.subTest(moved=moved):
                with mock.patch.object(bm, "FLYERS_AT", sites), \
                        self.assertRaises(NBTError) as caught:
                    bm.flyers_world(world)
                for word in words:
                    self.assertIn(word, str(caught.exception))
                save = MinecraftSave.load(world)
                for label, site in bm.FLYERS_AT:
                    for cell in FLYER_RULES[label].at(*site).world_cells():
                        standing = save.get_block(*cell, dimension=OVERWORLD)
                        self.assertNotIn(None if standing is None else standing.name,
                                         _FLYER_BLOCKS, (label, cell))
                (summary,) = list_worksites(world)
                self.assertFalse(summary.accepted)

    @staticmethod
    def _corner_size(label, at) -> tuple:
        placed = FLYER_RULES[label].at(*at)
        low, high = placed.box(volume=False)
        return placed.corner(), tuple(b - a + 1 for a, b in zip(low, high))

    def test_what_finish_finds_is_refused_nothing_is_saved_or_accepted(self):
        """What ``finish()`` finds -- a block the game will not keep, a
        machine fault, a flyer away from its rest dock, a finding not judged
        of no machine's, and one of a machine's of a kind it may not leave
        (a net of the flyer's) -- is refused in this code's words, what each
        may leave to the game left out of it; nothing is saved and the
        worksite is not accepted. The level flyer alone is written, which
        is all the refusal needs."""
        real = Builder.finish

        def finding(builder, *args, **kwargs):
            found = real(builder, *args, **kwargs)
            found.unsupported.append("a torch on air")
            found.machines.append("a lamp unlit")
            found.machines_unjudged.append("a cell nobody judged")
            found.machines_unjudged.append(
                "machine 'level flyer': not judged: net out: elsewhere")
            found.machines_not_at_rest.append("machine 'level flyer': 3 blocks out")
            return found

        world = os.path.join(self.directory, "world")
        with mock.patch.object(Builder, "finish", finding), \
                mock.patch.object(bm, "FLYERS_AT", bm.FLYERS_AT[:1]), \
                self.assertRaises(NBTError) as caught:
            bm.flyers_world(world)
        self.assertEqual(str(caught.exception), (
            "finish() found what a flyers' world must not hold: the game will not keep "
            "a torch on air; a machine fault: a lamp unlit; not at rest: machine 'level "
            "flyer': 3 blocks out; not judged: a cell nobody judged; not judged: machine "
            "'level flyer': not judged: net out: elsewhere"))
        save = MinecraftSave.load(world)
        for label, at in bm.FLYERS_AT:
            self.assertTrue(all(save.get_block(*cell).name == "minecraft:air"
                                for cell in FLYER_RULES[label].at(*at).world_cells()), label)
        (summary,) = list_worksites(world)
        self.assertFalse(summary.accepted)

    def test_a_directory_that_holds_something_or_another_option_is_refused(self):
        with open(os.path.join(self.directory, "keep.txt"), "w", encoding="utf-8") as handle:
            handle.write("kept")
        listing = _listing(self.directory)
        code, out, made = self.make_flyers(self.directory)
        self.assertEqual(code, 2, out)
        self.assertIn(f"refused: {self.directory} is there and is not empty: the "
                      f"flyers' world is made in a new directory", out)
        self.assertEqual(made.call_args_list, [])
        self.assertEqual(_listing(self.directory), listing)
        new = os.path.join(self.directory, "new")
        for more in (["--seeded"], ["--away"], ["--wait", "100"], [self.directory],
                     ["--make-farms", os.path.join(self.directory, "other")],
                     ["--then", "use", "1", "2", "3"]):
            with self.subTest(more=more), quiet(), \
                    contextlib.redirect_stderr(io.StringIO()) as err:
                with self.assertRaises(SystemExit) as stopped:
                    bm.main(["--make-flyers", new, *more])
                self.assertEqual(stopped.exception.code, 2)
            self.assertFalse(os.path.exists(new))


class FlyerSchematicTests(unittest.TestCase):
    """The route group 4's design (G5) names past a seamed site, as far as it
    goes without the game: a level flyer of distance 70, which no catalog
    sample is, written as a schematic by ``Circuit.to_schematic``, read by
    the bench's schematic reader with both its flights and both its ports,
    its rule's ``trip`` read from a scenario file, and compiled by
    ``bench_cases`` into one case a frame whose circuit declares both
    flights, turned with the frame; its dry run at a site planned with no
    game."""

    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.mkdtemp(prefix="bench-flyer-schematic-")
        cls.addClassCleanup(shutil.rmtree, cls.directory, ignore_errors=True)
        cls.rule = FlyingMachine(70)
        cls.circuit = cls.rule.circuit()
        cls.schem = os.path.join(cls.directory, "flyer70.schem")
        cls.circuit.to_schematic(proven.DATA_VERSION).save(cls.schem)
        (cls.trip,) = cls.rule.scenarios()
        cls.path = scenario_file(cls.directory, "trip.json", (cls.trip,))

    def test_the_schematic_reads_back_with_both_flights_and_both_ports(self):
        read = bm.read_schematic(self.schem)
        self.assertEqual(read.layout_digest(), self.circuit.layout_digest())
        self.assertEqual(read.flights, self.circuit.flights)
        self.assertEqual([(flight.name, flight.port, flight.cycles, flight.after)
                          for flight in read.flights],
                         [("out", "launch", 70, None), ("back", "recall", 70, "out")])
        self.assertEqual(read.ports, self.circuit.ports)
        self.assertEqual(sorted(read.ports), ["launch", "recall"])
        self.assertTrue(read.destructive)
        (scenario,) = bm.load_scenarios([self.path], read)
        self.assertEqual(scenario, self.trip)

    def test_bench_cases_compile_a_case_a_frame_declaring_both_flights(self):
        """At every frame one case, its scenario the trip, runnable by the
        protocol; the flights gate 8 is handed for it (``_FLIGHTS``) both of
        the circuit's, each cycle cell the layout cell its piston stands in
        as that frame turns the circuit, and each step the frame's turn of
        the rule's."""
        read = bm.read_schematic(self.schem)
        scenarios = bm.load_scenarios([self.path], read)
        cases = bm.bench_cases(read, scenarios, name=bm.DEFAULT_NAME, frames=FRAMES)
        self.assertEqual([(case.facing, case.mirrored) for case in cases], list(FRAMES))
        for case in cases:
            with self.subTest(facing=case.facing, mirrored=case.mirrored):
                self.assertEqual(case.local, self.trip)
                self.assertEqual(case.pin, self.circuit.layout_digest())
                self.assertTrue(case.positional)
                self.assertEqual(pm.runnable_faults(case, proven.DATA_VERSION), [])
                placed = bm.at_layout(read, case.facing, case.mirrored)
                zero = placed.world_cell((0, 0, 0))
                flights = pm._FLIGHTS[case.id]
                self.assertEqual([flight.name for flight in flights], ["out", "back"])
                for flight, declared in zip(flights, self.circuit.flights):
                    self.assertEqual((flight.port, flight.cycles, flight.after),
                                     (declared.port, declared.cycles, declared.after))
                    self.assertEqual(flight.cycle, tuple(
                        (placed.world_cell(cell), word) for cell, word in declared.cycle))
                    self.assertEqual(flight.step, tuple(
                        a - b for a, b in zip(placed.world_cell(declared.step), zero)))
                    self.assertEqual(sorted(flight.carries), sorted(
                        placed.world_cell(cell) for cell in declared.carries))

    def test_a_dry_run_at_a_site_plans_without_a_game(self):
        def launched(*_, **__):
            raise AssertionError("a dry run launched the game")

        at = (100, 64, 100)
        placed = self.circuit.turned(Frame(at))
        low, high = placed.box(volume=False)
        site = hash_class(low, tuple(b - a + 1 for a, b in zip(low, high)))
        with mock.patch.object(pm, "read_version", return_value=dict(VERSION)), \
                mock.patch.object(pm, "bench_digest", return_value=proven.BENCH), \
                mock.patch.object(gh, "run", launched), quiet() as out:
            code = bm.main(["--schematic", self.schem, "--scenario", self.path, "--site",
                            *(str(v) for v in at), "--dry-run"])
        self.assertEqual(code, 0, out.getvalue())
        self.assertIn(f"the layout: {self.circuit.layout_digest()}", out.getvalue())
        self.assertIn(f"the site: the frame origin {at}, {site}", out.getvalue())
        self.assertIn("bench (south) trip: ", out.getvalue())
        self.assertTrue(out.getvalue().endswith("a dry run: nothing run, nothing written\n"))

    def test_a_flight_along_z_at_a_seamed_site_is_benched_as_placed(self):
        """The route past a seamed site for a flight the schematic's own
        frame does not fly: the rule placed at the site in the frame it will
        fly in, west, so it flies south, and that placed circuit written as a
        schematic. The bench reads it, in its own frame, as a circuit whose
        flights run along z, its layout digest the placed circuit's own, and
        standing at the site it is the rule placed west cell for cell, which
        the motion model replays clean. The trip mapped through the same
        frame (``Scenario.mapped``, props a quarter turn) loads against it,
        and the dry run at the site plans the copy at the site's own seamed
        residue. Nothing in the tool is widened for it: whether the trip
        passes there is the game's to say, and the session then writes the
        circuit read back, whose digest the verdict is pinned to."""
        def launched(*_, **__):
            raise AssertionError("a dry run launched the game")

        at = (100, 64, 100)
        placed = self.circuit.turned(Frame(at, facing="west"))
        low, high = placed.box(volume=False)
        site = hash_class(low, tuple(b - a + 1 for a, b in zip(low, high)))
        self.assertFalse(site.interior, site)
        schem = os.path.join(self.directory, "flyer70_west.schem")
        placed.to_schematic(proven.DATA_VERSION).save(schem)
        read = bm.read_schematic(schem)
        self.assertEqual(read.layout_digest(), placed.placed_digest())
        self.assertEqual([(flight.name, flight.port, flight.cycles, flight.step)
                          for flight in read.flights],
                         [("out", "launch", 70, (0, 0, 1)),
                          ("back", "recall", 70, (0, 0, -1))])
        self.assertEqual(sorted(read.ports), ["launch", "recall"])
        self.assertTrue(read.destructive)
        standing = read.turned(Frame(at))
        self.assertEqual(standing.world_cells(), placed.world_cells())
        self.assertEqual(motion_check(standing).faults, ())

        origin = standing.world_cell((0, 0, 0))

        def cell(local):
            return tuple(a - b for a, b in zip(placed.world_cell(local), origin))

        trip = self.trip.mapped(cell, lambda props, block: properties_rotated_cw(props))
        path = scenario_file(self.directory, "trip_west.json", (trip,))
        (loaded,) = bm.load_scenarios([path], read)
        self.assertEqual(loaded, trip)
        (case,) = bm.bench_cases(read, [loaded], name=bm.DEFAULT_NAME,
                                 frames=(("south", False),))
        self.assertEqual(pm.runnable_faults(case, proven.DATA_VERSION), [])
        self.assertEqual([tuple(flight.step) for flight in pm._FLIGHTS[case.id]],
                         [(0, 0, 1), (0, 0, -1)])
        with mock.patch.object(pm, "read_version", return_value=dict(VERSION)), \
                mock.patch.object(pm, "bench_digest", return_value=proven.BENCH), \
                mock.patch.object(gh, "run", launched), quiet() as out:
            code = bm.main(["--schematic", schem, "--scenario", path, "--site",
                            *(str(v) for v in at), "--dry-run"])
        self.assertEqual(code, 0, out.getvalue())
        self.assertIn(f"the layout: {placed.placed_digest()}", out.getvalue())
        self.assertIn(f"the site: the frame origin {at}, {site}, a residue every "
                      f"execution stands one more copy at", out.getvalue())
        self.assertIn("bench (south) trip: ", out.getvalue())


class SeededFlyersTests(unittest.TestCase):
    """The flyers' seeded run the game made, judged again. The world
    ``bm.flyers_world`` makes -- a padded copy of the 26.4 fixture into
    which, through the builder of a worksite opened over it,
    ``Builder.machine`` wrote the level flyer of distance 3 in slime, the
    upright flyer of distance 3 in honey and the seven-segment display at
    the default ``proof=``, ``finish()`` run and the worksite accepted --
    was seeded into the game's test server by the command ``--make-flyers``
    printed and worked in place: its three boxes read (``first``); each
    flyer out and back twice, read at each of its vendored measures; the
    display set to each code of its path and read ``SETTLE`` ticks on; and
    a last read (``last``). The result, less its timings, is
    ``fixtures/machines/seeded/flyers.json``, which the steward's run
    G-seeded vendors.

    The oracle is that file alone: wherever it is not there every test here
    is red, by name, naming the command that makes it. The world is made
    again here by the function the run's world was made by
    (:func:`flyers_copy`), and the run's arguments are those
    ``bm.flyers_command`` prints for it, read by the bench's own readers."""

    @classmethod
    def setUpClass(cls):
        cls.text = None
        if os.path.exists(FLYERS_RESULT):
            with open(FLYERS_RESULT, encoding="utf-8") as handle:
                cls.text = handle.read()
        cls.directory = tempfile.mkdtemp(prefix="bench-flyers-seeded-")
        cls.addClassCleanup(shutil.rmtree, cls.directory, ignore_errors=True)
        cls.given = flyers_copy(cls.directory)
        cls.save = MinecraftSave.load(cls.directory)
        cls.measures = bm.flyers_measures(cls.given)
        parser = bm._parser()
        command = bm.flyers_command(cls.directory, cls.given, cls.measures)
        cls.args = parser.parse_args(shlex.split(command)[2:])
        cls.then = bm._then(cls.args.then, parser)
        cls.names = bm.read_names(cls.then)
        cls.boxes = [bm._box(box[:3], box[3:]) for box in cls.args.box]
        cls.expects = bm._expects(cls.args.expect, cls.names, parser)
        cls.sames = bm._sames(cls.args.same, cls.names, parser)
        cls.index = {label: index for index, (label, _) in enumerate(bm.FLYERS_AT)}

    def setUp(self):
        if self.text is None:
            self.fail(f"{bm.FLYERS_VENDOR} is not there: the flyers' seeded run has not "
                      f"been vendored (python tools/bench_machine.py --make-flyers DIR, "
                      f"then the --seeded command it prints)")
        self.result = json.loads(self.text)

    def cells(self, label, word) -> dict:
        return bm._snapshot_cells(self.result["snapshots"][f"{word}_{self.index[label]}"])

    def state(self, label, word, cell) -> BlockState:
        return BlockState.parse(self.cells(label, word)[cell]).canonical()

    def faults(self, **changed) -> list:
        asked = {"then": self.then, "expects": self.expects, "same": self.sames,
                 **changed}
        return bm.seeded_faults(self.result, self.save, self.boxes,
                                dimension=OVERWORLD, **asked)

    def test_the_vendored_result_is_the_seeded_run_the_command_names(self):
        """The result is what the bench vendors of the seeded run of the
        printed command: a file ``seeded/`` may hold; its id and dimension,
        no timing kept; each event the step the bench handed the driver, in
        order -- each box's chunks forced, each lever used, every lever
        found -- a snapshot of each box at each read, the whole box, no
        block entity in any; and no entity in any box in any read."""
        self.assertIn(os.path.basename(FLYERS_RESULT), SEEDED_FILES)
        self.assertEqual((self.result["id"], self.result["dimension"]),
                         (bm.SEEDED_ID, OVERWORLD))
        self.assertEqual(bm.seeded_record(self.result), self.result)
        self.assertEqual(self.boxes, [self.given[label]["box"] for label, _ in bm.FLYERS_AT])
        steps = [step for step in bm.seeded_steps(self.boxes, then=self.then,
                                                  wait=self.args.wait)
                 if step["op"] not in ("snapshot_abs", "wait")]
        events = self.result["events"]
        self.assertEqual([event["op"] for event in events], [step["op"] for step in steps])
        for order, (event, step) in enumerate(zip(events, steps)):
            with self.subTest(event=order, op=event["op"]):
                for key in sorted(set(event) & set(step)):
                    self.assertEqual(event[key], step[key], key)
        uses = [value for verb, value in self.then if verb == "use"]
        self.assertEqual(len(uses), 18)
        self.assertEqual(sorted(self.result["snapshots"]),
                         sorted(f"{word}_{index}" for index in range(len(self.boxes))
                                for word in self.names))
        for word in self.names:
            for index, (low, high) in enumerate(self.boxes):
                shot = self.result["snapshots"][f"{word}_{index}"]
                self.assertEqual((shot["from"], shot["to"]), (list(low), list(high)))
                self.assertEqual(len(shot["cells"]), (high[0] - low[0] + 1)
                                 * (high[1] - low[1] + 1) * (high[2] - low[2] + 1))
                self.assertEqual(shot["block_entities"], {})
        reads = [event for event in events if event["op"] == "entities_abs"]
        self.assertEqual(len(reads), len(self.names) * len(self.boxes))
        self.assertEqual([event["entities"] for event in reads], [[]] * len(reads))

    def test_seeded_faults_finds_nothing_again_and_finds_what_is_asked_otherwise(self):
        """The judge the run was held by finds nothing in the game's result
        over the world made again: every ``--expect`` and ``--same`` holds.
        Asked otherwise, it finds what the game held, in this code's words:
        the level flyer's engine at rest after its first launch, and its box
        the same after that launch as at ``first``."""
        self.assertEqual(self.faults(), [])
        level = self.given["level flyer"]
        cell = level["cells"]["rest"][0]
        slime = BlockState.parse("minecraft:slime_block")
        held = BlockState.parse(self.cells("level flyer", "level_1")[cell])
        self.assertEqual(self.faults(expects=[("level_1", cell, slime)]), [
            f"{cell}: --expect asked {slime} in the read level_1, and the game held "
            f"{held} there"])
        found = self.faults(same=[("first", "level_1", level["box"])])
        self.assertEqual(len(found), 1, found)
        self.assertIn("first", found[0])
        self.assertIn("level_1", found[0])

    def test_the_first_read_is_byte_for_byte_what_the_writer_stored(self):
        """Before any lever, the game held each box as the writer stored it,
        byte for byte: every cell's state the game's own text of the state
        stored there, and that state the one the circuit settled, air where
        it writes none -- the display's lamps and torches as code 0 leaves
        them."""
        compared = 0
        for label, _ in bm.FLYERS_AT:
            written = self.given[label]["placed"].world_cells()
            with self.subTest(machine=label):
                for cell, text in self.cells(label, "first").items():
                    stored = self.save.get_block(*cell, dimension=OVERWORLD)
                    self.assertEqual(str(stored.canonical()), text, cell)
                    self.assertEqual(stored.canonical(), written.get(cell, _AIR).canonical(),
                                     cell)
                    compared += 1
        self.assertEqual(compared, sum(
            len(self.result["snapshots"][f"first_{index}"]["cells"])
            for index in range(len(self.boxes))))

    def test_each_flyer_docks_far_at_each_launch_and_home_at_each_recall(self):
        """After each launch every cell of a flyer's engine at its far dock
        holds its flight pose's state and the rest cells it left are air;
        after each recall the engine stands at rest as written; its levers
        as they were last thrown; its box at its last read as at ``first``;
        and while one machine is worked, the other boxes stand as at
        ``first``."""
        for label, prefix in (("level flyer", "level"), ("upright flyer", "upright")):
            rule = FLYER_RULES[label]
            placed = self.given[label]["placed"]
            cells = self.given[label]["cells"]
            far = rule.circuit().flight_pose("out", rule.distance)
            local_far = rule.engine(_far(rule))
            levers = {"launch": False, "recall": False}
            for k, (lever, _) in enumerate(_flyer_legs(rule), 1):
                read = f"{prefix}_{k}"
                levers[lever] = not levers[lever]
                with self.subTest(machine=label, read=read):
                    if lever == "launch":
                        for cell in local_far:
                            self.assertEqual(self.state(label, read, placed.world_cell(cell)),
                                             far[cell].canonical(), cell)
                        for cell in rule.engine(rule.rest):
                            if cell not in local_far:
                                self.assertEqual(self.state(label, read,
                                                            placed.world_cell(cell)), _AIR)
                    else:
                        for cell in cells["rest"]:
                            self.assertEqual(self.state(label, read, cell),
                                             self.state(label, "first", cell))
                    for name, on in levers.items():
                        self.assertEqual(self.state(label, read, cells[name])
                                         .properties["powered"], str(on).lower())
                    for other, _ in bm.FLYERS_AT:
                        if other != label:
                            self.assertEqual(self.cells(other, read),
                                             self.cells(other, "first"))
            self.assertEqual(self.cells(label, f"{prefix}_4"), self.cells(label, "first"))
            self.assertEqual(self.cells(label, "last"), self.cells(label, "first"))

    def test_the_display_shows_each_code_as_its_table_says(self):
        """At ``first`` and at each read the display's seven lamps are lit as
        its table shows the code its levers set, and its levers stand as
        that code's bits; at its last read, code 0 again, and at ``last``
        its box is as at ``first``; the flyers stand as at ``first``
        throughout."""
        label = "seven-segment display"
        rule = FLYER_RULES[label]
        cells = self.given[label]["cells"]
        reads = ("first", *(f"display_{k}" for k in range(1, 11)))
        for read, code in zip(reads, DISPLAY_CODES):
            with self.subTest(read=read, code=code):
                lit = [self.state(label, read, cell).properties["lit"]
                       for cell in cells["lamps"]]
                self.assertEqual(lit, ["true" if seg in rule.TABLE[code] else "false"
                                       for seg in "abcdefg"])
                powered = [self.state(label, read, cell).properties["powered"]
                           for cell in cells["levers"]]
                self.assertEqual(powered, [str(bool(code & value)).lower()
                                           for value in (8, 4, 2, 1)])
                for other in ("level flyer", "upright flyer"):
                    self.assertEqual(self.cells(other, read), self.cells(other, "first"))
        self.assertEqual(self.cells(label, "display_10"), self.cells(label, "first"))
        self.assertEqual(self.cells(label, "last"), self.cells(label, "first"))


# -- a press, and the passages' world -----------------------------------------

#: A stone button hung on the east face of a block of stone, and that block,
#: two blocks over the stone scene's own stone, so the box round them holds
#: them and air.
PRESS_MOUNT = (4, FLOOR + 2, 4)
PRESS_CELL = (5, FLOOR + 2, 4)
PRESS_BUTTON = BlockState.parse("minecraft:stone_button[face=wall,facing=east,powered=false]")
PRESS_BOX = ((3, FLOOR + 1, 3), (6, FLOOR + 3, 5))


class PressStepTests(MachineSceneCase):
    """A seeded run's ``("press", cell)``, ``--then press X Y Z``: the
    button the world stores there pressed through a lever stood in its
    place, pulled on and, after the button's hold, off, and the button put
    back -- the protocol-1 steps ``place_abs`` and ``pull_abs`` the driver
    already performs, since its ``press`` is the test helper's, counted from
    the test's own origin; each press made of the button the world stores,
    its hold the game's for that button, the run's bound counting it; a
    placement found otherwise than it was put, a cell holding no button and
    a button already pressed refused or found, in this code's words."""

    BOXES = [((0, 64, 0), (2, 65, 3)), ((10, 64, 0), (11, 65, 1))]

    def test_a_press_is_a_lever_stood_in_the_buttons_place_for_its_hold(self):
        cell = (0, 65, 1)
        button = BlockState.parse("minecraft:oak_button[face=floor,facing=south,"
                                  "powered=false]")
        then = [("press", cell), ("read", "pressed"), ("use", (10, 65, 1))]
        steps = bm.seeded_steps(self.BOXES, then=then, wait=20, buttons={cell: button})
        self.assertEqual([step for step in steps
                          if step["op"] in ("place_abs", "pull_abs", "wait")], [
            {"op": "place_abs", "at": [0, 65, 1],
             "state": "minecraft:lever[face=floor,facing=south,powered=false]"},
            {"op": "pull_abs", "at": [0, 65, 1]},
            {"op": "wait", "ticks": 30},
            {"op": "pull_abs", "at": [0, 65, 1]},
            {"op": "place_abs", "at": [0, 65, 1],
             "state": "minecraft:oak_button[face=floor,facing=south,powered=false]"},
            {"op": "pull_abs", "at": [10, 65, 1]},
            {"op": "wait", "ticks": 20}])
        self.assertEqual(steps, bm.seeded_steps(self.BOXES, then=then, wait=20,
                                                buttons={cell: button, (9, 9, 9): button}))
        self.assertEqual(bm.read_names(then), ("first", "pressed", "last"))
        case = bm.seeded_case(self.BOXES, then=then, wait=20, buttons={cell: button})
        self.assertEqual(case.steps, steps)
        self.assertEqual(case.max_ticks, bm.AWAIT_TICKS * 2 + 20 + 30 + 200)
        self.assertEqual(bm._then([["press", "0", "65", "1"]], bm._parser()),
                         [("press", cell)])
        words = bm._then_words(then)
        self.assertEqual(words[:5], ["--then", "press", 0, 65, 1])
        args = bm._parser().parse_args([str(word) for word in words])
        self.assertEqual(bm._then(args.then, bm._parser()), then)
        self.assertIn("press", bm.THEN_VERBS)
        for bad, words in (
                ([("press", (0, 65))], "a seeded run's press is at a cell, three whole "
                                       "numbers, not (0, 65)"),
                ([("press", (0, 65, 1.0))], "a seeded run's press is at a cell"),
                ([("press", (0, 65, 2))], "a seeded run's press at (0, 65, 2) is made of "
                                          "the button the world stores there, and none "
                                          "is named at that cell (buttons=)")):
            with self.subTest(then=bad), self.assertRaises(NBTError) as caught:
                bm.seeded_steps(self.BOXES, then=bad, buttons={cell: button})
            self.assertIn(words, str(caught.exception))
        with self.assertRaises(NBTError) as caught:
            bm.seeded_steps(self.BOXES, then=[("press", cell)])
        self.assertIn("none is named at that cell", str(caught.exception))

    def test_a_buttons_hold_is_the_games_and_only_a_button_unpressed_is_pressed(self):
        """Every button the game has holds 20 ticks or 30: the two of
        ``BlockSetType.STONE`` 20 and the thirteen wooden ones 30 (javap
        26.3); a press finds a cell holding no button, a button pressed, and
        one with no face or facing, each in words, and refuses it."""
        buttons = sorted(name for name in block_registry.BLOCK_IDS
                         if name.endswith("_button"))
        self.assertEqual(len(buttons), 15)
        holds = {name: bm.button_hold(BlockState.parse(name)) for name in buttons}
        self.assertEqual({name for name, ticks in holds.items() if ticks == 20},
                         {"minecraft:stone_button", "minecraft:polished_blackstone_button"})
        self.assertEqual({ticks for ticks in holds.values()}, {20, 30})
        self.assertIsNone(bm.press_fault(PRESS_BUTTON))
        for state, words in (
                (None, "no block that can be read"),
                ("minecraft:stone", "minecraft:stone, which is no button"),
                ("minecraft:lever[face=wall,facing=east,powered=false]",
                 "which is no button"),
                ("minecraft:stone_button[face=wall,facing=east,powered=true]",
                 "a button already pressed"),
                ("minecraft:stone_button[powered=false]",
                 "a button that names no face or no facing")):
            parsed = None if state is None else BlockState.parse(state)
            with self.subTest(state=state):
                self.assertIn(words, bm.press_fault(parsed))
                with self.assertRaises(NBTError) as caught:
                    bm.press_steps((1, 2, 3), parsed)
                self.assertIn(f"a seeded run's press at (1, 2, 3) finds {words}"
                              if state is None else words, str(caught.exception))

    def test_the_driver_performs_both_steps_and_presses_only_at_its_own_origin(self):
        """The premise: ``Bench.java``'s ``press`` presses at a cell counted
        from the test's origin, which the server draws anew each launch, and
        its ``place_abs`` and ``pull_abs`` work at absolute cells -- a state
        written with a full update and a lever pulled as ``LeverBlock.pull``
        pulls it -- so a press is made of those, and no Java changes."""
        with open(os.path.join(_TOOLS, "gametest", "Bench.java"), encoding="utf-8") as handle:
            java = handle.read()
        self.assertRegex(java, r'case "press" -> \{\s*helper\.pressButton\(relative\(step, '
                               r'"at"\)\);')
        self.assertNotIn('"press_abs"', java)
        place = java[java.index('case "place_abs" -> {'):]
        self.assertIn("level.setBlock(absolute, placed, Block.UPDATE_ALL);",
                      place[:place.index("events.add(event);")])
        self.assertIn("lever.pull(found, level, absolute, null);", java)

    def scene_with_button(self):
        directory, save = self.scene()
        save.set_block(*PRESS_MOUNT, BlockState.parse("minecraft:stone"))
        save.set_block(*PRESS_CELL, PRESS_BUTTON)
        save.save()
        return directory, MinecraftSave.load(directory)

    def run_main(self, directory, *more, result=None):
        low, high = PRESS_BOX
        return SeededStepTests.run_main(self, directory, low, high, *more, result=result)

    def test_press_on_the_command_line_is_made_of_the_stored_button_and_judged(self):
        """``--then press X Y Z`` over a box holding a stone button: the
        driver handed the lever stood in its place, its two pulls 20 ticks
        apart and the button put back as the world stores it; a result
        whose placements hold as put judged clean, and one where the lever
        or the button put back is found otherwise found, in this code's
        words, and nothing vendored. A press at a cell holding no button,
        or a button pressed, is refused before anything is seeded."""
        directory, save = self.scene_with_button()
        then = [("press", PRESS_CELL), ("read", "pressed")]
        buttons = {PRESS_CELL: PRESS_BUTTON}
        result = with_reads(game_result(save, [PRESS_BOX]), 1, then, buttons)
        words = ["--then", "press", *PRESS_CELL, "--then", "read", "pressed",
                 "--same", "first", "pressed", *PRESS_BOX[0], *PRESS_BOX[1]]
        code, out, err, handed = self.run_main(directory, *words, result=result)
        self.assertEqual(code, 0, out + err)
        self.assertEqual([step for step in handed["steps"]
                          if step["op"] in ("place_abs", "pull_abs")],
                         [step for step in bm.press_steps(PRESS_CELL, PRESS_BUTTON)
                          if step["op"] != "wait"])
        self.assertEqual([step["ticks"] for step in handed["steps"]
                          if step["op"] == "wait"], [20, bm.SEEDED_WAIT])
        for order, text, found in (
                (0, "minecraft:stone_button[face=wall,facing=east,powered=false]",
                 f"the press at {PRESS_CELL} stood a lever, off, in the button's place, "
                 f"and the game holds minecraft:stone_button[face=wall,facing=east,"
                 f"powered=false] there"),
                (0, "minecraft:lever[face=wall,facing=east,powered=true]",
                 f"the press at {PRESS_CELL} stood a lever, off, in the button's place, "
                 f"and the game holds minecraft:lever[face=wall,facing=east,"
                 f"powered=true] there"),
                (1, "minecraft:stone_button[face=wall,facing=west,powered=false]",
                 f"the press at {PRESS_CELL} put the button back as the world stores it, "
                 f"{PRESS_BUTTON.canonical()}, and the game holds minecraft:stone_button"
                 f"[face=wall,facing=west,powered=false] there")):
            changed = json.loads(json.dumps(result))
            placements = [event for event in changed["events"]
                          if event["op"] == "place_abs"]
            placements[order]["state"] = text
            with self.subTest(order=order, text=text):
                code, out, err, _ = self.run_main(directory, *words, result=changed)
                self.assertEqual(code, 1, out + err)
                self.assertIn(f"  found: {found}\n", out)
                self.assertEqual(bm.seeded_faults(changed, save, [PRESS_BOX], then=then),
                                 [found])
        self.assertEqual(bm.seeded_faults(result, save, [PRESS_BOX], then=then), [])
        for cell, words_found in (
                (PRESS_MOUNT, f"--then press at {PRESS_MOUNT}: the world stores "
                              f"minecraft:stone, which is no button there"),):
            code, out, err, handed = self.run_main(directory, "--then", "press", *cell)
            self.assertEqual(code, 2, out + err)
            self.assertIn(f"refused: {words_found}\n", out)
            self.assertEqual(handed, {})
        save.set_block(*PRESS_CELL, BlockState.parse(
            "minecraft:stone_button[face=wall,facing=east,powered=true]"))
        save.save()
        code, out, err, handed = self.run_main(directory, "--then", "press", *PRESS_CELL)
        self.assertEqual(code, 2, out + err)
        self.assertIn(f"refused: --then press at {PRESS_CELL}: the world stores "
                      f"minecraft:stone_button[face=wall,facing=east,powered=true], a "
                      f"button already pressed there\n", out)
        self.assertEqual(handed, {})

    def test_a_press_whose_cell_an_observer_watches_is_refused(self):
        """The stand-in lever changes the button's cell four times where a
        press changes it twice, so an observer watching that cell would
        pulse on the two more: a press there is refused before anything is
        seeded, naming the observer, and one beside the cell watching
        elsewhere is no matter."""
        directory, save = self.scene_with_button()
        beside = (PRESS_CELL[0], PRESS_CELL[1], PRESS_CELL[2] + 1)
        save.set_block(*beside, BlockState.parse("minecraft:observer[facing=south]"))
        save.save()
        save = MinecraftSave.load(directory)
        self.assertEqual(bm.press_watchers(save, PRESS_CELL), [])
        save.set_block(*beside, BlockState.parse("minecraft:observer[facing=north]"))
        save.save()
        save = MinecraftSave.load(directory)
        self.assertEqual(bm.press_watchers(save, PRESS_CELL), [beside])
        code, out, err, handed = self.run_main(directory, "--then", "press", *PRESS_CELL)
        self.assertEqual(code, 2, out + err)
        self.assertIn(f"refused: --then press at {PRESS_CELL}: the observer at {beside} "
                      f"watches the button's cell, and the press's stand-in lever "
                      f"changes it more often than a press would\n", out)
        self.assertEqual(handed, {})


#: The rule each label of the passages' world writes, as the catalog has
#: it: its one sample, and the lamp the book key's lamp one page before its
#: key.
def _passage_rules() -> dict:
    entries = {entry.rule: entry for entry in catalog.RULES}
    found = {}
    for label, name in (("jeb door", "JebDoor"), ("vault door", "VaultDoor"),
                        ("painting door", "PaintingDoor"), ("book key door", "BookKey")):
        (found[label],) = catalog.samples(entries[name])
    door = found["book key door"]
    found["wrong-page lamp"] = BookKey("lamp", pages=15, key=7, page=6,
                                       casing=door.casing, face=door.face)
    return found


PASSAGE_RULES = _passage_rules()
#: Measures made here for the command's tests -- the Jeb door's and the
#: vault door's own arithmetic, and a ``closed`` of the vault door's two
#: ticks after its ``outer_shut`` -- standing in for the vendored records,
#: which ``passages_measures`` reads and its own test holds.
PASSAGE_MEASURES = {
    "jeb door": dict(JebDoor.arithmetic()["measures"]),
    "vault door": {"inner_shut": 4, "outer_shut": 10, "closed": 12, "outer_open": 10,
                   "inner_open": 18},
    "painting door": {}, "book key door": {}, "wrong-page lamp": {}}
_PASSAGES: dict = {}


def passage_verdicts() -> dict:
    """A pass of each passages' machine's own scenario at its one frame,
    facing south, over every class, pinned to its layout as placed -- a
    verdict table made here, standing in for the families' vendored runs.
    No number of the game's is in it."""
    found = {}
    for rule in PASSAGE_RULES.values():
        circuit = rule.circuit()
        (scenario,) = rule.scenarios()
        turned = circuit.turned(Frame((0, 0, 0), "south"))
        found[circuit.layout_digest()] = (proven.Verdict(
            facing="south", mirrored=False, outcome="pass", classes=proven.ALL_CLASSES,
            seams=frozenset(), positional=True, scenarios=(scenario.name,),
            scenario_digests=(scenario.digest(),), failed=None, rule="passages",
            family="passages", placed=turned.placed_digest(), deterministic=True,
            launches=2, repeats=5, game=proven.GAME_VERSION,
            data_version=proven.DATA_VERSION),)
    return found


def _with_passage_verdicts():
    return mock.patch.dict(proven.VERDICTS, passage_verdicts())


def _passages_made() -> tuple:
    """``(listing, given)``, the passages' world made once a process under
    :func:`passage_verdicts`."""
    if not _PASSAGES:
        made = tempfile.mkdtemp(prefix="bench-passages-made-")
        try:
            world = os.path.join(made, "world")
            with _with_passage_verdicts():
                given = bm.passages_world(world)
            _PASSAGES["made"] = (_listing(world), given)
        finally:
            shutil.rmtree(made, ignore_errors=True)
    return _PASSAGES["made"]


def passages_copy(directory) -> dict:
    """The passages' world, as ``bm.passages_world`` makes it, written into
    ``directory``, and what that call gave; made once a process and written
    out afresh for every caller."""
    (folders, files), given = _passages_made()
    for folder in folders:
        os.makedirs(os.path.join(directory, folder), exist_ok=True)
    for relative, data in files:
        with open(os.path.join(directory, relative), "wb") as handle:
            handle.write(data)
    return given


class PassagesWorldTests(unittest.TestCase):
    """``passages_world`` and ``--make-passages``, under a verdict table made
    here (:func:`passage_verdicts`), the families' runs standing in for:
    the Jeb door, the vault door, the painting door and the book key's
    door, each its catalog sample, and the book key's lamp a page before its
    key, written at ``run`` at their sites, in air and apart; ``finish()``
    leaving every machine cell as written, each lectern's book and each
    painting stored, each verifying as its rule; the ``--seeded`` command
    printed -- the Jeb door pressed shut and open, the vault door read at
    each of its measures, the painting door read 300 ticks on, the book
    key's door read open and the lamp dark -- taken by the bench's own
    readers of each argument, and its dry form planned with no game; the
    measures read off the vendored records, or refused; and refused as the
    writer refuses, or in this code's words."""

    def setUp(self):
        self.directory = tempfile.mkdtemp(prefix="bench-passages-")
        self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)

    def test_the_five_are_written_at_run_each_at_its_site(self):
        """Each machine is written by ``Builder.machine`` under its label at
        ``run``, those holding dust or a piston at an interior hash class --
        the Jeb door, the vault door and the book key's door -- the painting
        door and the lamp holding neither; the boxes three cells apart or
        more; what ``finish()`` left of each kept by machine, of the kinds
        its row of ``PASSAGES_LEFT`` names; one region file and one entity
        file seeded."""
        given = passages_copy(self.directory)
        self.assertEqual(list(given), [label for label, _ in bm.PASSAGES_AT])
        self.assertEqual(list(given), list(PASSAGE_RULES))
        left = {"jeb door": ["button", "button", "net", "net", "net", "net", "net",
                             "net"],
                "vault door": ["net"] * 8, "painting door": [],
                "book key door": ["net", "net", "piston", "piston"],
                "wrong-page lamp": []}
        positional = {"jeb door": True, "vault door": True, "painting door": False,
                      "book key door": True, "wrong-page lamp": False}
        for label, at in bm.PASSAGES_AT:
            with self.subTest(machine=label):
                made = given[label]
                rule = PASSAGE_RULES[label]
                self.assertEqual(made["label"], label)
                self.assertEqual(made["rule"], rule)
                self.assertEqual(bm.passage_rule(label)[1], rule)
                entry = next(e for e in catalog.RULES if e.rule == type(rule).__name__)
                self.assertEqual(made["family"], entry.family)
                self.assertEqual(made["placed"], rule.at(*at))
                self.assertEqual(made["result"].proof.level, "run")
                self.assertEqual(made["box"], made["placed"].box())
                low, high = made["placed"].box(volume=False)
                size = tuple(b - a + 1 for a, b in zip(low, high))
                site = hash_class(made["placed"].corner(), size)
                self.assertEqual(made["positional"], positional[label])
                if positional[label]:
                    self.assertTrue(site.interior)
                self.assertEqual(made["site"], site.index if site.interior else None)
                prefix = f"machine {label!r}: not judged: "
                for line in made["unjudged"]:
                    self.assertTrue(line.startswith(prefix), line)
                self.assertEqual(sorted(bm._passage_finding(line, made)
                                        for line in made["unjudged"]), left[label])
        self.assertEqual([given[label]["family"] for label, _ in bm.PASSAGES_AT],
                         ["jebs", "vaults", "paintings", "bookkeys", "bookkeys"])
        boxes = [given[label]["box"] for label, _ in bm.PASSAGES_AT]
        for i, (a0, a1) in enumerate(boxes):
            for b0, b1 in boxes[i + 1:]:
                apart = max(max(b0[k] - a1[k], a0[k] - b1[k]) - 1 for k in range(3))
                self.assertGreaterEqual(apart, 3, (a0, a1, b0, b1))
        save = MinecraftSave.load(self.directory)
        overworld = os.path.join("dimensions", "minecraft", "overworld")
        self.assertEqual(bm.seed_files(save, boxes, OVERWORLD),
                         [os.path.join(overworld, "entities", "r.-1.0.mca"),
                          os.path.join(overworld, "region", "r.-1.0.mca")])
        jeb = given["jeb door"]
        rule, placed = jeb["rule"], jeb["placed"]
        self.assertEqual(jeb["cells"]["buttons"],
                         (placed.world_cell(rule.BUTTONS["near"]),
                          placed.world_cell(rule.BUTTONS["far"])))
        lamp = given["wrong-page lamp"]
        self.assertEqual(lamp["cells"]["lamp"], lamp["placed"].world_cell(BookKey.LAMP))

    def test_each_stands_as_written_with_its_books_and_paintings_and_verifies(self):
        """Read back from what was saved, every cell of each box is the state
        the circuit settled, air where it writes none; each lectern holds the
        book its rule wrote, open at its page; the painting door's four
        paintings are stored in its box, and no other box holds an entity;
        and each verifies as its rule, at rest."""
        given = passages_copy(self.directory)
        save = MinecraftSave.load(self.directory)
        dim = save.dimension(OVERWORLD)
        for label, _ in bm.PASSAGES_AT:
            placed = given[label]["placed"]
            low, high = given[label]["box"]
            written = placed.world_cells()
            with self.subTest(machine=label):
                for y in range(low[1], high[1] + 1):
                    for z in range(low[2], high[2] + 1):
                        for x in range(low[0], high[0] + 1):
                            standing = save.get_block(x, y, z, dimension=OVERWORLD)
                            self.assertEqual(standing.canonical(),
                                             written.get((x, y, z), _AIR).canonical(),
                                             (x, y, z))
                stored = {}
                for chunk in bm._chunks(low, high):
                    found, unplaced = bm._stored_block_entities(dim, chunk, low, high)
                    self.assertEqual(unplaced, [])
                    stored.update(found)
                for cell, held in placed.world_block_entities().items():
                    self.assertIn(cell, stored)
                    self.assertEqual(craft_contents.Contents.read(stored[cell], DV), held)
                entities = save.entities_in(low, high, dimension=OVERWORLD).entities
                self.assertEqual(len(entities), 4 if label == "painting door" else 0)
                self.assertEqual(placed.verify(save, dimension=OVERWORLD, at_rest=True), [])
        rule = PASSAGE_RULES["book key door"]
        placed = given["book key door"]["placed"]
        held = placed.world_block_entities()
        self.assertEqual(held[placed.world_cell(rule.DIAL)],
                         craft_contents.Contents.lectern(rule.book, page=7))
        lamp = given["wrong-page lamp"]["placed"]
        self.assertEqual(lamp.world_block_entities()[lamp.world_cell(BookKey.DIAL)],
                         craft_contents.Contents.lectern(rule.book, page=6))

    def test_the_lamp_is_a_wrong_page_of_a_pair_the_game_runs(self):
        """The lamp's dial lectern is open at page 6 and its key at 7, the
        pair ``book_key_p6_k7`` the rule's cases run and expect to pass, at
        the layout written; a lamp page that is the key, or makes no pair of
        ``BookKey.PAIRS``, is refused."""
        _, lamp = bm.passage_rule("wrong-page lamp")
        self.assertEqual((lamp.opens, lamp.page, lamp.key, lamp.pages), ("lamp", 6, 7, 15))
        self.assertFalse(lamp.unlocked)
        (case,) = [case for case in PASSAGE_RULES["book key door"].cases()
                   if case[0] == "book_key_p6_k7"]
        self.assertEqual(case[3], "pass")
        self.assertEqual(case[1].layout_digest(), lamp.circuit().layout_digest())
        self.assertEqual([scenario.name for scenario in lamp.scenarios()], ["refuses"])
        for page, words in ((7, "page 7 with key 7 is the key"),
                            (5, "page 5 with key 7 is no pair of BookKey.PAIRS")):
            with self.subTest(page=page), mock.patch.object(bm, "PASSAGES_LAMP_PAGE", page), \
                    self.assertRaises(NBTError) as caught:
                bm.passage_rule("wrong-page lamp")
            self.assertTrue(str(caught.exception).endswith(words), str(caught.exception))

    def test_the_measures_are_the_vendored_records_or_refused(self):
        """The Jeb door's ``shut``, ``opened`` and ``home`` and the vault
        door's ``inner_shut``, ``outer_shut``, ``closed``, ``outer_open`` and
        ``inner_open`` are what the record of each layout facing south, in
        its own scenario, measured -- read through the families' records,
        here records made for the test; the other three measure nothing;
        refused, in this code's words, where a family is not vendored."""
        given = passages_copy(self.directory)
        records = {}
        for label, family in (("jeb door", "jebs"), ("vault door", "vaults")):
            placed = given[label]["placed"]
            (scenario,) = PASSAGE_RULES[label].scenarios()
            records[family] = (
                SimpleNamespace(pin=placed.layout_digest(), facing="west", mirrored=False,
                                scenario_name=scenario.name, verdict="pass", measures={}),
                SimpleNamespace(pin=placed.layout_digest(), facing="south", mirrored=False,
                                scenario_name=scenario.name, verdict="pass",
                                measures={**PASSAGE_MEASURES[label], "mid": 3}))
        with mock.patch.object(bm, "_family_cases",
                               lambda family, rerun="--all": records[family]):
            self.assertEqual(bm.passages_measures(given), PASSAGE_MEASURES)
        empty = os.path.join(self.directory, "fixtures")
        os.makedirs(empty)
        with mock.patch.object(bm, "_FIXTURES", empty), \
                self.assertRaises(NBTError) as caught:
            bm.passages_measures(given)
        self.assertEqual(str(caught.exception), (
            f"fixtures/machines/jebs.json is not there: the family has not been "
            f"vendored, so no measure of it is known (python tools/probe_machines.py "
            f"--version {proven.GAME_VERSION} --family jebs)"))

    def test_the_vault_doors_measures_must_come_in_the_order_its_reads_ask(self):
        given = passages_copy(self.directory)
        for measures in ({**PASSAGE_MEASURES["vault door"], "outer_shut": 4},
                         {**PASSAGE_MEASURES["vault door"], "closed": 9},
                         {**PASSAGE_MEASURES["vault door"], "inner_open": 10}):
            with self.subTest(measures=measures), self.assertRaises(NBTError) as caught:
                bm.passages_steps(given, {**PASSAGE_MEASURES, "vault door": measures})
            self.assertTrue(str(caught.exception).startswith(
                "the vault door's measures are inner_shut, outer_shut and closed in that "
                "order, and outer_open before inner_open"), str(caught.exception))

    def make_passages(self, *more):
        _passages_made()
        with quiet() as out, \
                mock.patch.object(bm, "passages_world", side_effect=passages_copy) as made, \
                mock.patch.object(bm, "passages_measures", return_value=PASSAGE_MEASURES):
            code = bm.main(["--make-passages", *more])
        return code, out.getvalue(), made

    def printed(self):
        """``(world, given, args, then, out)``: the passages' world written
        to a directory, and the command ``--make-passages`` printed for it,
        read by the bench's own parser and ``--then`` reader."""
        world = os.path.join(self.directory, "made")
        code, out, made = self.make_passages(world)
        self.assertEqual(code, 0, out)
        self.assertEqual(made.call_args_list, [mock.call(world)])
        given = passages_copy(os.path.join(self.directory, "again"))
        (line,) = [line.strip() for line in out.splitlines()
                   if line.strip().startswith("python tools/bench_machine.py")]
        self.assertEqual(line, bm.passages_command(world, given, PASSAGE_MEASURES))
        parser = bm._parser()
        args = parser.parse_args(shlex.split(line)[2:])
        return world, given, args, bm._then(args.then, parser), out

    def test_make_passages_presses_uses_and_reads_each_door_in_turn(self):
        """The printed command: the five boxes; the Jeb door's near button
        pressed and the door read shut -- every doorway cell the leaf, every
        piston extended -- its far one pressed and read open -- every
        doorway cell air, every home the leaf -- and its box as at
        ``first``, each read straight after its press, whose hold of 20
        ticks is past every measure; the vault door's lever used and read
        at 4, 10 and 12 ticks, used again and read at 10 and 18; the
        painting door read 300 ticks on; the book key's door read open 40
        on and the lamp dark 30 on, each box as at ``first``; every box at
        ``last`` as at ``first``; vendored at ``passages.json``. Every
        argument is taken by the bench's own reader of it, and every press,
        use and expectation lies in its own machine's box."""
        world, given, args, then, out = self.printed()
        parser = bm._parser()
        names = bm.read_names(then)
        boxes = [bm._box(box[:3], box[3:]) for box in args.box]
        self.assertEqual((args.world, args.seeded, args.vendor),
                         (world, True, bm.PASSAGES_VENDOR))
        self.assertEqual(args.vendor, "fixtures/machines/seeded/passages.json")
        self.assertEqual(boxes, [given[label]["box"] for label, _ in bm.PASSAGES_AT])
        self.assertEqual((args.put, args.holds, args.holds_at, args.wait),
                         ([], [], [], bm.SEEDED_WAIT))
        cells = {label: given[label]["cells"] for label in given}
        jeb, vault = cells["jeb door"], cells["vault door"]
        self.assertEqual(then, [
            ("press", jeb["buttons"][0]), ("read", "jeb_1"),
            ("press", jeb["buttons"][1]), ("read", "jeb_2"),
            ("use", vault["lever"]), ("wait", 4), ("read", "vault_1"), ("wait", 6),
            ("read", "vault_2"), ("wait", 2), ("read", "vault_3"),
            ("use", vault["lever"]), ("wait", 10), ("read", "vault_4"), ("wait", 8),
            ("read", "vault_5"),
            ("wait", 300), ("read", "painting_1"),
            ("wait", 40), ("read", "book_1"),
            ("wait", 30), ("read", "lamp_1")])
        leaf, air = "minecraft:smooth_stone", "minecraft:air"
        piston = "minecraft:sticky_piston[extended=true]"
        rule = PASSAGE_RULES["vault door"]
        homes = dict(zip(rule.HOMES, vault["homes"]))
        want = [
            *(("jeb_1", cell, leaf) for cell in jeb["doorway"]),
            *(("jeb_1", cell, piston) for cell in jeb["pistons"]),
            *(("jeb_2", cell, air) for cell in jeb["doorway"]),
            *(("jeb_2", cell, leaf) for cell in jeb["homes"]),
            *(("vault_1", cell, leaf) for cell in vault["inner"]),
            *(("vault_1", cell, air) for cell in vault["outer"]),
            *(("vault_2", cell, leaf) for cell in vault["outer"]),
            *(("vault_3", cell, piston) for cell in vault["pistons"]),
            *(("vault_4", cell, leaf) for stroke, cell in homes.items()
              if stroke.startswith("outer")),
            *(("vault_4", cell, air) for cell in vault["outer"]),
            *(("vault_4", cell, leaf) for cell in vault["inner"]),
            *(("vault_5", cell, leaf) for stroke, cell in homes.items()
              if stroke.startswith("inner")),
            *(("vault_5", cell, air) for cell in vault["inner"]),
            *(("book_1", cell, air) for cell in cells["book key door"]["opening"]),
            ("lamp_1", cells["wrong-page lamp"]["lamp"],
             "minecraft:redstone_lamp[lit=false]"),
            ("lamp_1", cells["wrong-page lamp"]["torch"],
             "minecraft:redstone_torch[lit=false]")]
        expects = [(name, cell, state.canonical())
                   for name, cell, state in bm._expects(args.expect, names, parser)]
        self.assertEqual(expects, [(name, cell, BlockState.parse(text).canonical())
                                   for name, cell, text in want])
        self.assertEqual(bm._sames(args.same, names, parser), [
            ("first", "jeb_2", boxes[0]), ("first", "painting_1", boxes[2]),
            ("first", "book_1", boxes[3]), ("first", "lamp_1", boxes[4]),
            *(("first", "last", box) for box in boxes)])
        index = {"jeb": 0, "vault": 1, "painting": 2, "book": 3, "lamp": 4}
        for verb, value in then:
            if verb in ("use", "press"):
                self.assertIsNotNone(bm._box_index(boxes, value))
        for name, cell, _ in expects:
            self.assertEqual(bm._box_index(boxes, cell), index[name.split("_")[0]])
        self.assertIn("the jeb door at run, the vault door at run, the painting door at "
                      "run, the book key door at run, the wrong-page lamp at run; finish() "
                      "found nothing it refuses, and left 20 findings not judged", out)
        self.assertIn(f"hash class {given['jeb door']['site']}; measured shut 6, opened 4, "
                      f"home 6 ticks; 8 findings not judged", out)
        self.assertIn("the painting door: --box", out)
        self.assertIn("any site, holding no dust and no piston; 0 findings not judged", out)

    def test_the_dry_form_of_the_printed_command_plans_without_a_game(self):
        """The printed command with ``--dry-run``: exit 0, every step of
        :func:`bm.seeded_steps` printed, each press made of the button the
        world stores, and nothing launched; two files seeded -- the region
        and the entities the paintings stand in -- and nothing written."""
        world, given, args, then, _ = self.printed()
        line = bm.passages_command(world, given, PASSAGE_MEASURES)
        listing = _listing(world)

        def launched(*_, **__):
            raise AssertionError("a dry run launched the game")

        with mock.patch.object(pm, "read_version", return_value=dict(VERSION)), \
                mock.patch.object(gh, "run", launched), quiet() as out:
            code = bm.main(shlex.split(line)[2:] + ["--dry-run"])
        self.assertEqual(code, 0, out.getvalue())
        printed = [json.loads(text.strip()) for text in out.getvalue().splitlines()
                   if text.startswith("  {")]
        boxes = [bm._box(box[:3], box[3:]) for box in args.box]
        rule = PASSAGE_RULES["jeb door"]
        placed = given["jeb door"]["placed"]
        buttons = {cell: placed.world_cells()[cell]
                   for cell in given["jeb door"]["cells"]["buttons"]}
        self.assertEqual({str(button) for button in buttons.values()},
                         {f"{rule.BUTTON}[face=wall,facing=east,powered=false]"})
        self.assertEqual(printed, bm.seeded_steps(boxes, then=then, wait=args.wait,
                                                  buttons=buttons))
        self.assertEqual(len([step for step in printed if step["op"] == "place_abs"]), 4)
        self.assertEqual(len([step for step in printed if step["op"] == "pull_abs"]), 6)
        self.assertIn(f"seeded: 5 boxes in {OVERWORLD}, 2 files seeded, 0 puts, "
                      f"{len(then)} steps after them, a wait of {args.wait} ticks",
                      out.getvalue())
        self.assertTrue(out.getvalue().endswith("a dry run: nothing run, nothing written\n"))
        self.assertEqual(_listing(world), listing)

    def test_under_the_shipped_table_each_is_written_at_run_or_refused(self):
        """With no verdict made here: where the shipped table holds a pass of
        every layout the world is made at ``run``; where it does not -- until
        the families are vendored -- the writer refuses the first machine
        it lacks, and nothing of it is written."""
        world = os.path.join(self.directory, "world")
        held = all(rule.circuit().layout_digest() in proven.VERDICTS
                   for rule in PASSAGE_RULES.values())
        if held:
            given = bm.passages_world(world)
            self.assertEqual({machine["result"].proof.level for machine in given.values()},
                             {"run"})
            return
        lacking = next(label for label, _ in bm.PASSAGES_AT
                       if PASSAGE_RULES[label].circuit().layout_digest()
                       not in proven.VERDICTS)
        with self.assertRaises(Refused) as caught:
            bm.passages_world(world)
        self.assertTrue(str(caught.exception).startswith(
            f"machine '{lacking}' has not been run in the game"), str(caught.exception))
        save = MinecraftSave.load(world)
        for label, at in bm.PASSAGES_AT:
            with self.subTest(label=label):
                self.assertTrue(all(save.get_block(*cell).name == "minecraft:air"
                                    for cell in PASSAGE_RULES[label].at(*at).world_cells()))

    def test_a_machine_written_below_run_is_refused_naming_its_family(self):
        real = Builder.machine

        def lowered(builder, placed, **kwargs):
            result = real(builder, placed, **kwargs)
            result.proof = result.proof._replace(level="tiled")
            return result

        world = os.path.join(self.directory, "world")
        with _with_passage_verdicts(), mock.patch.object(Builder, "machine", lowered), \
                self.assertRaises(NBTError) as caught:
            bm.passages_world(world)
        self.assertTrue(str(caught.exception).startswith(
            "the jeb door machine was written at tiled, "), str(caught.exception))
        self.assertTrue(str(caught.exception).endswith(
            f"and the passages' seeded run is asked only of a machine written at run: "
            f"vendor its family first (python tools/probe_machines.py --version "
            f"{proven.GAME_VERSION} --family jebs)"))

    def test_a_site_that_is_seamed_taken_or_not_in_air_is_refused_before_a_write(self):
        at = dict(bm.PASSAGES_AT)
        seamed = (-467, 72, 0)
        placed = PASSAGE_RULES["jeb door"].at(*seamed)
        low, high = placed.box(volume=False)
        size = tuple(b - a + 1 for a, b in zip(low, high))
        self.assertIsNone(sc.site_class(placed.corner(), size))
        shifts = ", ".join(str(shift)
                           for shift in sc.nearest_interior(placed.corner(), size)[:3])
        cases = (
            ({"jeb door": seamed},
             (f"the jeb door machine holds dust or a piston and stands at {seamed}, a "
              f"seamed site, and every such machine of the passages' world stands at an "
              f"interior hash class: shift it by one of {shifts}",)),
            ({"vault door": (-470, 72, 6)},
             ("the vault door machine's box", "overlaps the jeb door machine's")),
            ({"painting door": (-477, 64, 6)},
             ("the painting door machine's box", "holds minecraft:",
              "in the copy, and every machine of the passages' world stands in air")))
        for count, (moved, words) in enumerate(cases):
            sites = tuple((label, moved.get(label, at[label])) for label, _ in bm.PASSAGES_AT)
            world = os.path.join(self.directory, f"world{count}")
            with self.subTest(moved=moved):
                with _with_passage_verdicts(), mock.patch.object(bm, "PASSAGES_AT", sites), \
                        self.assertRaises(NBTError) as caught:
                    bm.passages_world(world)
                for word in words:
                    self.assertIn(word, str(caught.exception))
                save = MinecraftSave.load(world)
                for label, site in bm.PASSAGES_AT:
                    for cell in PASSAGE_RULES[label].at(*site).world_cells():
                        standing = save.get_block(*cell, dimension=OVERWORLD)
                        self.assertNotIn(None if standing is None else standing.name,
                                         ("minecraft:sticky_piston", "minecraft:lectern",
                                          "minecraft:smooth_stone", "minecraft:bookshelf",
                                          "minecraft:dead_tube_coral_wall_fan"),
                                         (label, cell))

    def test_what_finish_finds_is_refused_and_nothing_is_saved(self):
        """What ``finish()`` finds -- a block the game will not keep, a
        machine fault, one not at rest, a finding not judged of no machine's,
        and one of a machine's of a kind it may not leave (a button of the
        vault door's, which has none) -- is refused in this code's words,
        what each may leave to the game left out of it, and nothing is
        saved."""
        real = Builder.finish

        def finding(builder, *args, **kwargs):
            found = real(builder, *args, **kwargs)
            found.unsupported.append("a torch on air")
            found.machines.append("a lamp unlit")
            found.machines_not_at_rest.append("machine 'vault door': 3 blocks out")
            found.machines_unjudged.append("a cell nobody judged")
            found.machines_unjudged.append(
                "machine 'painting door': not judged: net out: elsewhere")
            return found

        world = os.path.join(self.directory, "world")
        with _with_passage_verdicts(), mock.patch.object(Builder, "finish", finding), \
                self.assertRaises(NBTError) as caught:
            bm.passages_world(world)
        self.assertEqual(str(caught.exception), (
            "finish() found what a passages' world must not hold: the game will not keep "
            "a torch on air; a machine fault: a lamp unlit; not at rest: machine 'vault "
            "door': 3 blocks out; not judged: a cell nobody judged; not judged: machine "
            "'painting door': not judged: net out: elsewhere"))
        save = MinecraftSave.load(world)
        for label, at in bm.PASSAGES_AT:
            self.assertTrue(all(save.get_block(*cell).name == "minecraft:air"
                                for cell in PASSAGE_RULES[label].at(*at).world_cells()),
                            label)

    def test_a_directory_that_holds_something_or_another_option_is_refused(self):
        with open(os.path.join(self.directory, "keep.txt"), "w", encoding="utf-8") as handle:
            handle.write("kept")
        listing = _listing(self.directory)
        code, out, made = self.make_passages(self.directory)
        self.assertEqual(code, 2, out)
        self.assertIn(f"refused: {self.directory} is there and is not empty: the "
                      f"passages' world is made in a new directory", out)
        self.assertEqual(made.call_args_list, [])
        self.assertEqual(_listing(self.directory), listing)
        new = os.path.join(self.directory, "new")
        for more in (["--seeded"], ["--wait", "100"], [self.directory],
                     ["--make-flyers", os.path.join(self.directory, "other")],
                     ["--then", "press", "1", "2", "3"]):
            with self.subTest(more=more), quiet(), \
                    contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as stopped:
                    bm.main(["--make-passages", new, *more])
                self.assertEqual(stopped.exception.code, 2)
            self.assertFalse(os.path.exists(new))


#: Where the passages' seeded run is vendored.
PASSAGES_RESULT = os.path.join(_ROOT, *bm.PASSAGES_VENDOR.split("/"))
#: The passages' world ``bm.passages_world`` makes under the shipped tables,
#: the families' own vendored verdicts, once a process: ``(listing,
#: given)``. :func:`passages_copy` makes it under a table made here instead,
#: for the tests that run before the families are vendored.
_PASSAGES_SHIPPED: dict = {}
#: The four paintings of the passages' painting door, by the cell each is
#: hung from (its ``block_pos``), as ``(facing, variant)``, written out here
#: from the rule -- kebab under aztec, the near pair facing north, out of
#: the doorway's south side, the far pair south, a painting's ``facing`` the
#: game's horizontal data value, 2 north and 0 south -- and never read from
#: the code or the run.
PASSAGE_PAINTINGS = {(-477, 85, 5): (2, "minecraft:kebab"),
                     (-477, 85, 7): (0, "minecraft:kebab"),
                     (-477, 86, 5): (2, "minecraft:aztec"),
                     (-477, 86, 7): (0, "minecraft:aztec")}
#: The pages the two lecterns of each book key are open at, ``(dial, key)``:
#: the door at its key, 7, and the lamp a page before it.
PASSAGE_PAGES = {"book key door": (7, 7), "wrong-page lamp": (6, 7)}
#: The book every lectern of the passages' world holds.
PASSAGE_BOOK = craft_contents.Book(15, title="Key")


def _passages_shipped() -> tuple:
    if not _PASSAGES_SHIPPED:
        made = tempfile.mkdtemp(prefix="bench-passages-shipped-")
        try:
            world = os.path.join(made, "world")
            given = bm.passages_world(world)
            _PASSAGES_SHIPPED["made"] = (_listing(world), given)
        finally:
            shutil.rmtree(made, ignore_errors=True)
    return _PASSAGES_SHIPPED["made"]


def passages_shipped_copy(directory) -> dict:
    """The passages' world, as ``bm.passages_world`` makes it under the
    shipped tables, written into ``directory``, and what that call gave;
    made once a process and written out afresh for every caller."""
    (folders, files), given = _passages_shipped()
    for folder in folders:
        os.makedirs(os.path.join(directory, folder), exist_ok=True)
    for relative, data in files:
        with open(os.path.join(directory, relative), "wb") as handle:
            handle.write(data)
    return given


def _without_uuid(tag) -> str:
    """``tag``'s text less its ``UUID``, which every paste mints afresh."""
    return to_snbt(TagCompound((key, value) for key, value in tag.items()
                               if key != "UUID"))


class SeededPassagesTests(unittest.TestCase):
    """The passages' seeded run the game made, judged again. The world
    ``bm.passages_world`` makes -- a copy of the 26.4 fixture into which
    ``Builder.machine`` wrote the Jeb door, the vault door, the painting
    door, the book key's door and the book key's lamp a page before its
    key, each its catalog sample, at the default ``proof=``, ``finish()``
    run -- was seeded into the game's test server by the command
    ``--make-passages`` printed and worked in place: its five boxes read
    (``first``); the Jeb door pressed near and read shut (``jeb_1``), then
    pressed far and read open (``jeb_2``); the vault door's lever pulled and
    its stages read at the vendored measures (``vault_1`` to ``vault_3``),
    then pulled back and read again (``vault_4``, ``vault_5``); the painting
    door read after 300 ticks (``painting_1``), the book key's door at rest
    (``book_1``) and its lamp dark (``lamp_1``); and a last read
    (``last``). The result, less its timings, is
    ``fixtures/machines/seeded/passages.json``, which the steward's run G8
    vendors.

    The oracle is that file alone: wherever it is not there every test here
    is red, by name, naming the command that makes it. The world is made
    again here under the shipped tables (:func:`passages_shipped_copy`),
    and the run's arguments are those ``bm.passages_command`` prints for it
    with the measures ``bm.passages_measures`` reads off the vendored
    families, read by the bench's own readers: so the first read is held
    byte for byte to what the writer stores now, and every leaf, painting,
    book and lamp to what the game did then. A painting's ``UUID`` is
    minted afresh by every paste, so a painting is held to what is stored
    less it."""

    @classmethod
    def setUpClass(cls):
        cls.text = None
        if os.path.exists(PASSAGES_RESULT):
            with open(PASSAGES_RESULT, encoding="utf-8") as handle:
                cls.text = handle.read()
        cls.directory = tempfile.mkdtemp(prefix="bench-passages-seeded-")
        cls.addClassCleanup(shutil.rmtree, cls.directory, ignore_errors=True)
        cls.given = passages_shipped_copy(cls.directory)
        cls.save = MinecraftSave.load(cls.directory)
        cls.measures = bm.passages_measures(cls.given)
        parser = bm._parser()
        command = bm.passages_command(cls.directory, cls.given, cls.measures)
        cls.args = parser.parse_args(shlex.split(command)[2:])
        cls.then = bm._then(cls.args.then, parser)
        cls.names = bm.read_names(cls.then)
        cls.boxes = [bm._box(box[:3], box[3:]) for box in cls.args.box]
        cls.expects = bm._expects(cls.args.expect, cls.names, parser)
        cls.same = bm._sames(cls.args.same, cls.names, parser)
        cls.index = {label: index for index, (label, _) in enumerate(bm.PASSAGES_AT)}
        jeb = cls.given["jeb door"]
        cls.buttons = {cell: jeb["placed"].world_cells()[cell]
                       for cell in jeb["cells"]["buttons"]}

    def setUp(self):
        if self.text is None:
            self.fail(f"{bm.PASSAGES_VENDOR} is not there: the passages' seeded run has "
                      f"not been vendored (python tools/bench_machine.py --make-passages "
                      f"DIR, then the --seeded command it prints)")
        self.result = json.loads(self.text)

    def shot(self, label, word) -> dict:
        return self.result["snapshots"][f"{word}_{self.index[label]}"]

    def cells(self, label, word) -> dict:
        return bm._snapshot_cells(self.shot(label, word))

    def states(self, label, word, role) -> list:
        """The names of the cells of ``label``'s ``role`` in the read
        ``word``, in the role's order."""
        found = self.given[label]["cells"][role]
        found = found if isinstance(found[0], tuple) else (found,)
        held = self.cells(label, word)
        return [BlockState.parse(held[cell]) for cell in found]

    def faults(self, **changed) -> list:
        asked = {"then": self.then, "expects": self.expects, "same": self.same,
                 **changed}
        return bm.seeded_faults(self.result, self.save, self.boxes,
                                dimension=OVERWORLD, **asked)

    def stored(self, label, entities=False) -> dict:
        """``{cell: tag}``: every block entity, or every entity by the cell
        it is hung from, the world stores in ``label``'s box."""
        low, high = self.given[label]["box"]
        dim = self.save.dimension(OVERWORLD)
        found = {}
        for chunk in bm._chunks(low, high):
            if entities:
                version, tags, unread = bm._stored_entities(dim, chunk, low, high)
                self.assertIsNone(unread)
                self.assertEqual(version, proven.DATA_VERSION)
                for _, tag in tags:
                    cell = craft_contents.Occupant.read(tag, version).cell
                    self.assertNotIn(cell, found)
                    found[cell] = tag
            else:
                placed, unplaced = bm._stored_block_entities(dim, chunk, low, high)
                self.assertEqual(unplaced, [])
                found.update(placed)
        return found

    def entity_reads(self, label) -> list:
        """The game's entity reads of ``label``'s box, one a read, in the
        order the run took them: ``[[tag, ...], ...]``."""
        reads = [event for event in self.result["events"] if event["op"] == "entities_abs"]
        count = len(self.boxes)
        return [[parse_snbt(entity["nbt"]) for entity in event["entities"]]
                for at, event in enumerate(reads) if at % count == self.index[label]]

    def test_the_vendored_result_is_the_seeded_run_the_command_names(self):
        """The result is what the bench vendors of the seeded run of the
        printed command: a file ``seeded/`` may hold; its id and dimension,
        no timing kept; each event the step the bench handed the driver, in
        order -- each box's chunks forced, the player stood, each of the Jeb
        door's two presses a lever stood in its button's place, pulled on
        and off and the button put back, and the vault door's lever pulled
        on and off -- a snapshot of each box at each read, the whole box;
        and in every read the painting door's four paintings in its box and
        no entity in any other."""
        self.assertIn(os.path.basename(PASSAGES_RESULT), SEEDED_FILES)
        self.assertEqual((self.result["id"], self.result["dimension"]),
                         (bm.SEEDED_ID, OVERWORLD))
        self.assertEqual(bm.seeded_record(self.result), self.result)
        self.assertEqual(self.boxes, [self.given[label]["box"]
                                      for label, _ in bm.PASSAGES_AT])
        self.assertEqual(self.names, ("first", "jeb_1", "jeb_2", "vault_1", "vault_2",
                                      "vault_3", "vault_4", "vault_5", "painting_1",
                                      "book_1", "lamp_1", "last"))
        steps = [step for step in bm.seeded_steps(self.boxes, then=self.then,
                                                  wait=self.args.wait,
                                                  buttons=self.buttons)
                 if step["op"] not in ("snapshot_abs", "wait")]
        events = self.result["events"]
        self.assertEqual([event["op"] for event in events], [step["op"] for step in steps])
        for order, (event, step) in enumerate(zip(events, steps)):
            with self.subTest(event=order, op=event["op"]):
                for key in sorted(set(event) & set(step)):
                    self.assertEqual(event[key], step[key], key)
        pulls = [(tuple(event["at"]), event["pulled"],
                  BlockState.parse(event["state"]).properties["powered"])
                 for event in events if event["op"] == "pull_abs"]
        lever = self.given["vault door"]["cells"]["lever"]
        self.assertEqual(pulls, [(cell, True, powered)
                                 for cell in (*self.buttons, lever)
                                 for powered in ("false", "true")])
        places = [(tuple(event["at"]), BlockState.parse(event["state"]).name)
                  for event in events if event["op"] == "place_abs"]
        self.assertEqual(places, [(cell, name) for cell in self.buttons
                                  for name in ("minecraft:lever", "minecraft:stone_button")])
        self.assertEqual(sorted(self.result["snapshots"]),
                         sorted(f"{word}_{index}" for index in range(len(self.boxes))
                                for word in self.names))
        for word in self.names:
            for index, (low, high) in enumerate(self.boxes):
                shot = self.result["snapshots"][f"{word}_{index}"]
                self.assertEqual((shot["from"], shot["to"]), (list(low), list(high)))
                self.assertEqual(len(shot["cells"]), (high[0] - low[0] + 1)
                                 * (high[1] - low[1] + 1) * (high[2] - low[2] + 1))
        reads = [event for event in events if event["op"] == "entities_abs"]
        self.assertEqual(len(reads), len(self.names) * len(self.boxes))
        painting = self.index["painting door"]
        self.assertEqual([sorted(entity["id"] for entity in event["entities"])
                          for event in reads],
                         [["minecraft:painting"] * 4 if at % len(self.boxes) == painting
                          else [] for at in range(len(reads))])

    def test_seeded_faults_finds_nothing_again_and_finds_what_is_asked_otherwise(self):
        """The judge the run was held by finds nothing in the game's result
        over the world made again. Asked otherwise, it finds what the game
        held, in this code's words: the wrong-page lamp lit where the game
        held it dark; the Jeb door's doorway shut after the far press; and
        the vault door's box at ``vault_2`` as at ``first``."""
        self.assertEqual(self.faults(), [])
        lamp = self.given["wrong-page lamp"]["cells"]["lamp"]
        lit = BlockState.parse("minecraft:redstone_lamp[lit=true]")
        held = BlockState.parse(self.cells("wrong-page lamp", "lamp_1")[lamp])
        self.assertEqual(self.faults(expects=[("lamp_1", lamp, lit)]), [
            f"{lamp}: --expect asked {lit} in the read lamp_1, and the game held {held} "
            f"there"])
        cell = self.given["jeb door"]["cells"]["doorway"][0]
        leaf = BlockState.parse("minecraft:smooth_stone")
        held = BlockState.parse(self.cells("jeb door", "jeb_2")[cell])
        self.assertEqual(self.faults(expects=[("jeb_2", cell, leaf)]), [
            f"{cell}: --expect asked {leaf} in the read jeb_2, and the game held {held} "
            f"there"])
        low, high = self.given["vault door"]["box"]
        (fault,) = self.faults(same=[("first", "vault_2", (low, high))])
        self.assertTrue(fault.startswith(
            f"the box {low}..{high} in the read vault_2 is not as in the read first: "),
            fault)

    def test_the_first_read_is_byte_for_byte_what_the_writer_stored(self):
        """Before any use, the game held each box as the writer stored it,
        byte for byte: every cell's state the game's own text of the state
        stored there, and that state the one the circuit settled, air where
        it writes none; every block entity stored, less the keys a chunk
        adds, the game's text of it -- the Jeb door's two comparators, and
        each book key's twelve comparators and two lecterns, the vault door
        and the painting door holding none."""
        compared = {"cells": 0, "block entities": 0}
        for label, _ in bm.PASSAGES_AT:
            written = self.given[label]["placed"].world_cells()
            with self.subTest(machine=label):
                for cell, text in self.cells(label, "first").items():
                    stored = self.save.get_block(*cell, dimension=OVERWORLD)
                    self.assertEqual(str(stored.canonical()), text, cell)
                    want = written.get(cell, BlockState.parse("minecraft:air"))
                    self.assertEqual(stored.canonical(), want.canonical(), cell)
                    compared["cells"] += 1
                stored = self.stored(label)
                texts = self.shot(label, "first")["block_entities"]
                self.assertEqual(sorted(texts), sorted(
                    ",".join(str(c) for c in cell) for cell in stored))
                for cell, tag in sorted(stored.items()):
                    game = texts[",".join(str(c) for c in cell)]
                    self.assertEqual(to_snbt(TagCompound(
                        (key, value) for key, value in tag.items()
                        if key not in _CHUNK_KEYS)), game, cell)
                    compared["block entities"] += 1
        self.assertEqual(compared, {"cells": sum(
            len(self.result["snapshots"][f"first_{index}"]["cells"])
            for index in range(len(self.boxes))), "block entities": 2 + 14 + 14})

    def test_the_paintings_hang_as_written_in_every_read(self):
        """The painting door's four paintings, in every read of the run --
        the first, after 300 ticks at ``painting_1``, and the last -- each
        the ``block_pos``, ``facing`` and ``variant`` written out in
        :data:`PASSAGE_PAINTINGS`, which the world stores; read by
        ``Occupant.read``, each the painting the placed circuit puts at that
        cell; and its whole text, less its ``UUID``, the text the world
        stores. Nothing dropped them, and the game rewrote nothing of
        them."""
        stored = self.stored("painting door", entities=True)
        self.assertEqual({cell: (int(tag["facing"]), str(tag["variant"]))
                          for cell, tag in stored.items()}, PASSAGE_PAINTINGS)
        self.assertEqual(set(stored), set(self.given["painting door"]["cells"]["paintings"]))
        written = self.given["painting door"]["placed"].world_entities()
        reads = self.entity_reads("painting door")
        self.assertEqual(len(reads), len(self.names))
        for word, read in zip(self.names, reads):
            with self.subTest(read=word):
                found = {tuple(int(c) for c in tag["block_pos"]): tag for tag in read}
                self.assertEqual(len(found), 4)
                self.assertEqual({cell: (int(tag["facing"]), str(tag["variant"]))
                                  for cell, tag in found.items()}, PASSAGE_PAINTINGS)
                for cell, tag in found.items():
                    placed = craft_contents.Occupant.read(tag, proven.DATA_VERSION)
                    self.assertEqual((placed.cell, placed.occupant), (cell, written[cell]))
                    self.assertEqual(_without_uuid(tag), _without_uuid(stored[cell]), cell)

    def test_each_lectern_holds_its_book_as_written_in_every_read(self):
        """In every read, each book key's two lecterns hold
        :data:`PASSAGE_BOOK` open at the pages :data:`PASSAGE_PAGES` writes
        out -- the door's dial and key at 7, the lamp's dial at 6 and its
        key at 7 -- read by ``Contents.read``, each the lectern the placed
        circuit writes there, and its text the text the world stores, less
        the keys a chunk adds."""
        for label, pages in PASSAGE_PAGES.items():
            cells = self.given[label]["cells"]
            written = self.given[label]["placed"].world_block_entities()
            stored = self.stored(label)
            want = {cells["dial"]: craft_contents.Contents.lectern(PASSAGE_BOOK,
                                                                   page=pages[0]),
                    cells["key"]: craft_contents.Contents.lectern(PASSAGE_BOOK,
                                                                  page=pages[1])}
            self.assertEqual({cell: written[cell] for cell in want}, want)
            for word in self.names:
                with self.subTest(machine=label, read=word):
                    texts = self.shot(label, word)["block_entities"]
                    for cell, lectern in want.items():
                        text = texts[",".join(str(c) for c in cell)]
                        tag = parse_snbt(text)
                        self.assertEqual(int(tag["Page"]), lectern.page)
                        typed = TagCompound([("id", stored[cell]["id"]), *tag.items()])
                        self.assertEqual(craft_contents.Contents.read(
                            typed, proven.DATA_VERSION), lectern)
                        self.assertEqual(text, to_snbt(TagCompound(
                            (key, value) for key, value in stored[cell].items()
                            if key not in _CHUNK_KEYS)))

    def test_the_jeb_door_shuts_at_the_near_press_and_opens_at_the_far(self):
        """The Jeb door open at first; at ``jeb_1``, after the near press and
        its measures, every doorway cell a leaf and every piston out; at
        ``jeb_2``, after the far press, every doorway cell air and every
        leaf home, every piston back; and so to the last read."""
        leaf, air = "minecraft:smooth_stone", "minecraft:air"
        for word in self.names:
            shut = word == "jeb_1"
            with self.subTest(read=word):
                self.assertEqual([state.name for state in
                                  self.states("jeb door", word, "doorway")],
                                 [leaf if shut else air] * 4)
                self.assertEqual([state.name for state in
                                  self.states("jeb door", word, "homes")],
                                 ["minecraft:piston_head" if shut else leaf] * 4)
                self.assertEqual([state.properties["extended"] for state in
                                  self.states("jeb door", word, "pistons")],
                                 ["true" if shut else "false"] * 4)

    def test_the_vault_door_shuts_inner_first_and_opens_outer_first(self):
        """The vault door's two layers at each read: open at first; the
        inner layer alone shut at ``vault_1``, both at ``vault_2`` and at
        ``vault_3``, its pistons all out; once the lever is back, the outer
        layer alone open at ``vault_4``, its leaves home while the inner
        layer stands; both open from ``vault_5`` to the last read."""
        leaf, air = "minecraft:smooth_stone", "minecraft:air"
        layers = {"vault_1": (air, leaf), "vault_2": (leaf, leaf),
                  "vault_3": (leaf, leaf), "vault_4": (air, leaf)}
        for word in self.names:
            outer, inner = layers.get(word, (air, air))
            with self.subTest(read=word):
                self.assertEqual([state.name for state in
                                  self.states("vault door", word, "outer")], [outer] * 4)
                self.assertEqual([state.name for state in
                                  self.states("vault door", word, "inner")], [inner] * 4)
                lever = self.states("vault door", word, "lever")[0]
                self.assertEqual(lever.properties["powered"],
                                 "true" if word in ("vault_1", "vault_2", "vault_3")
                                 else "false")
        self.assertEqual({state.properties["extended"] for state in
                          self.states("vault door", "vault_3", "pistons")}, {"true"})

    def test_the_painting_door_the_book_door_and_the_lamp_stand_as_written(self):
        """The painting door's two fans in its doorway in every read, the
        book key's door's opening air with its pistons back, and the
        wrong-page lamp and its torch dark: none of the three has a lever,
        and each stands at rest as written the whole run."""
        fan = "minecraft:dead_tube_coral_wall_fan"
        for word in self.names:
            with self.subTest(read=word):
                self.assertEqual([state.name for state in
                                  self.states("painting door", word, "doorway")], [fan] * 2)
                self.assertEqual([state.name for state in
                                  self.states("book key door", word, "opening")],
                                 ["minecraft:air"] * 2)
                self.assertEqual([state.properties["extended"] for state in
                                  self.states("book key door", word, "pistons")],
                                 ["false"] * 2)
                self.assertEqual(
                    [(state.name, state.properties["lit"]) for state in
                     self.states("wrong-page lamp", word, "lamp")
                     + self.states("wrong-page lamp", word, "torch")],
                    [("minecraft:redstone_lamp", "false"),
                     ("minecraft:redstone_torch", "false")])


_MEMORIES: dict = {}


def _memories_made() -> tuple:
    if not _MEMORIES:
        made = tempfile.mkdtemp(prefix="bench-memories-made-")
        try:
            world = os.path.join(made, "world")
            given = bm.memories_world(world)
            _MEMORIES["made"] = (_listing(world), given)
        finally:
            shutil.rmtree(made, ignore_errors=True)
    return _MEMORIES["made"]


def memories_copy(directory) -> dict:
    """The memories' world, as ``bm.memories_world`` makes it under the
    shipped tables, written into ``directory``, and what that call gave;
    made once a process and written out afresh for every caller."""
    (folders, files), given = _memories_made()
    for folder in folders:
        os.makedirs(os.path.join(directory, folder), exist_ok=True)
    for relative, data in files:
        with open(os.path.join(directory, relative), "wb") as handle:
            handle.write(data)
    return given


#: The rule each machine of the memories' world is, by label.
MEMORY_RULES = {"flip-flop": TFlipFlop("minecraft:stone", lamp=True),
                "latch row": MemoryArray(3, "minecraft:stone", cell="latch"),
                "ram": Ram(casing="minecraft:stone"),
                "calculator": Calculator(casing="minecraft:stone")}


class MemoriesWorldTests(unittest.TestCase):
    """``memories_world`` and ``--make-memories``, under the shipped
    tables, which hold the flip-flops', the memories', the RAMs' and the
    adders' verdicts: the flip-flop with its lamp, a latch row of three,
    the RAM and the calculator written at ``run``, the RAM and the
    calculator at interior sites, in air and apart; ``finish()`` leaving
    every machine cell as written, each verifying as its rule, and nothing
    it refuses, what it leaves to the game kept by machine; the
    ``--seeded`` command printed -- the flip-flop pressed twice, the latch
    row set and reset, the RAM written at 0 and 3, read back and cleared,
    the calculator set to 7 + 9 and 15 + 15 and back a lever at a time,
    the RAM's and the calculator's whole boxes read only first and last --
    taken by the bench's own readers of each argument, and its dry form
    planned with no game; and refused as the writer refuses, or in this
    code's words."""

    def setUp(self):
        self.directory = tempfile.mkdtemp(prefix="bench-memories-")
        self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)

    def test_the_four_are_written_at_run_the_ram_and_calculator_at_interior_sites(self):
        given = memories_copy(self.directory)
        self.assertEqual(list(given), list(MEMORY_RULES))
        self.assertEqual(list(given), [label for label, _ in bm.MEMORIES_AT])
        positional = {"flip-flop": False, "latch row": False, "ram": True,
                      "calculator": True}
        left = {"flip-flop": ["button", "net", "net"],
                "latch row": ["button"] * 6 + ["net"] * 12,
                "ram": ["button", "net", "net", "net", "net", "net"], "calculator": []}
        families = {"flip-flop": "flipflops", "latch row": "memories", "ram": "rams",
                    "calculator": "adders"}
        for label, at in bm.MEMORIES_AT:
            with self.subTest(machine=label):
                made = given[label]
                self.assertEqual(made["rule"], MEMORY_RULES[label])
                entry = next(e for e in catalog.RULES if e.rule == bm.MEMORY_RULES[label])
                self.assertIn(made["rule"], catalog.samples(entry))
                self.assertEqual((made["family"], entry.family),
                                 (families[label], families[label]))
                self.assertEqual(made["placed"], MEMORY_RULES[label].at(*at))
                self.assertEqual(made["result"].proof.level, "run")
                self.assertEqual(made["result"].proof.reason, "")
                self.assertEqual(made["box"], made["placed"].box())
                low, high = made["placed"].box(volume=False)
                size = tuple(b - a + 1 for a, b in zip(low, high))
                site = hash_class(made["placed"].corner(), size)
                cells = made["placed"].world_cells().values()
                self.assertEqual(any(state.name in sc.POSITIONAL_BLOCKS for state in cells),
                                 positional[label])
                self.assertEqual(made["positional"], positional[label])
                self.assertEqual(made["site"], site.index)
                if positional[label]:
                    self.assertTrue(site.interior)
                    self.assertIsNotNone(sc.site_class(made["placed"].corner(), size))
                # Every box in the one region file a run seeds, and inside the
                # chunks the copy stores with a chunk of them round it.
                (x0, _, z0), (x1, _, z1) = made["box"]
                (px0, _, pz0), (px1, _, pz1) = bm.MEMORIES_PADDING
                self.assertEqual((x0 >> 9, x1 >> 9, z0 >> 9, z1 >> 9), (-1, -1, 0, 0))
                self.assertGreaterEqual((x0 >> 4) - 1, px0 >> 4)
                self.assertLessEqual((x1 >> 4) + 1, px1 >> 4)
                self.assertGreaterEqual((z0 >> 4) - 1, pz0 >> 4)
                self.assertLessEqual((z1 >> 4) + 1, pz1 >> 4)
                prefix = f"machine {label!r}: not judged: "
                for line in made["unjudged"]:
                    self.assertTrue(line.startswith(prefix), line)
                self.assertEqual(sorted(bm._passage_finding(line, made)
                                        for line in made["unjudged"]), left[label])
                # The box read between first and last: the whole box, or for
                # the RAM and the calculator the box round their lamps.
                lamps = made["cells"]["lamps"] if label != "flip-flop" \
                    else (made["cells"]["lamp"],)
                if label in bm.MEMORIES_ENDS:
                    self.assertEqual(made["read"], (
                        tuple(min(cell[k] for cell in lamps) for k in range(3)),
                        tuple(max(cell[k] for cell in lamps) for k in range(3))))
                else:
                    self.assertEqual(made["read"], made["box"])
                read_low, read_high = made["read"]
                box_low, box_high = made["box"]
                self.assertTrue(all(box_low[k] <= read_low[k] <= read_high[k] <= box_high[k]
                                    for k in range(3)))
        self.assertEqual(bm.MEMORIES_ENDS, ("ram", "calculator"))
        boxes = [given[label]["box"] for label, _ in bm.MEMORIES_AT]
        for i, (a0, a1) in enumerate(boxes):
            for b0, b1 in boxes[i + 1:]:
                apart = max(max(b0[k] - a1[k], a0[k] - b1[k]) - 1 for k in range(3))
                self.assertGreaterEqual(apart, 3, (a0, a1, b0, b1))
        ram, calc = given["ram"]["placed"], given["calculator"]["placed"]
        self.assertEqual(given["ram"]["cells"], {
            "buttons": (ram.world_cell(Ram.PORTS["write"]),),
            "address": (ram.world_cell(Ram.PORTS["a0"]), ram.world_cell(Ram.PORTS["a1"])),
            "data": tuple(ram.world_cell(Ram.PORTS[f"d{i}"]) for i in range(4)),
            "lamps": tuple(ram.world_cell(Ram.LAMPS[f"q{i}"]) for i in range(4))})
        self.assertEqual(given["calculator"]["cells"], {
            "a": tuple(calc.world_cell(Calculator.LEVERS[f"a{k}"]) for k in range(4)),
            "b": tuple(calc.world_cell(Calculator.LEVERS[f"b{k}"]) for k in range(4)),
            "lamps": tuple(calc.world_cell(Calculator.LAMPS[name])
                           for name in ("s0", "s1", "s2", "s3", "c"))})
        flip = given["flip-flop"]["placed"]
        self.assertEqual(given["flip-flop"]["cells"], {
            "buttons": (flip.world_cell(TFlipFlop.BUTTON),),
            "bulb": flip.world_cell(TFlipFlop.BULB), "lamp": flip.world_cell(TFlipFlop.LAMP)})
        latch = given["latch row"]["placed"]
        rule = MEMORY_RULES["latch row"]
        ports = dict(rule.buttons)
        self.assertEqual(given["latch row"]["cells"]["set"],
                         tuple(latch.world_cell(ports[f"set_{k}"]) for k in range(3)))
        self.assertEqual(given["latch row"]["cells"]["reset"],
                         tuple(latch.world_cell(ports[f"reset_{k}"]) for k in range(3)))
        self.assertEqual(given["latch row"]["cells"]["lamps"],
                         tuple(latch.world_cell(cell) for cell in rule.lamps))

    def test_each_stands_as_written_and_verifies_as_its_rule(self):
        """Read back from what was saved, every cell of each box is the
        state the circuit settled, air where it writes none; each block
        entity it declares stands there and no other, and no entity; and
        each verifies as its rule, at rest and as it stands."""
        given = memories_copy(self.directory)
        save = MinecraftSave.load(self.directory)
        dim = save.dimension(OVERWORLD)
        air = BlockState.parse("minecraft:air")
        for label, _ in bm.MEMORIES_AT:
            placed = given[label]["placed"]
            low, high = given[label]["box"]
            written = placed.world_cells()
            with self.subTest(machine=label):
                for y in range(low[1], high[1] + 1):
                    for z in range(low[2], high[2] + 1):
                        for x in range(low[0], high[0] + 1):
                            standing = save.get_block(x, y, z, dimension=OVERWORLD)
                            self.assertEqual(standing.canonical(),
                                             written.get((x, y, z), air).canonical(),
                                             (x, y, z))
                held = set()
                for chunk in bm._chunks(low, high):
                    found, unplaced = bm._stored_block_entities(dim, chunk, low, high)
                    self.assertEqual(unplaced, [])
                    held |= {cell for cell, _ in found}
                self.assertEqual(held, set(placed.world_block_entities()))
                self.assertEqual(save.entities_in(low, high,
                                                  dimension=OVERWORLD).entities, [])
                self.assertEqual(placed.verify(save, dimension=OVERWORLD, at_rest=True), [])
                self.assertEqual(placed.verify(save, dimension=OVERWORLD), [])

    def make_memories(self, *more):
        with quiet() as out, \
                mock.patch.object(bm, "memories_world", side_effect=memories_copy) as made:
            code = bm.main(["--make-memories", *more])
        return code, out.getvalue(), made

    def printed(self):
        """``(world, given, args, then, out)``: the memories' world written to
        a directory, and the command ``--make-memories`` printed for it,
        read by the bench's own parser and ``--then`` reader."""
        world = os.path.join(self.directory, "made")
        code, out, made = self.make_memories(world)
        self.assertEqual(code, 0, out)
        self.assertEqual(made.call_args_list, [mock.call(world)])
        given = memories_copy(os.path.join(self.directory, "again"))
        (line,) = [line.strip() for line in out.splitlines()
                   if line.strip().startswith("python tools/bench_machine.py")]
        self.assertEqual(line, bm.memories_command(world, given))
        parser = bm._parser()
        args = parser.parse_args(shlex.split(line)[2:])
        return world, given, args, bm._then(args.then, parser), out

    def test_make_memories_works_each_machine_as_section_six_says(self):
        """The printed command: the flip-flop's, the latch row's and the
        two lamp boxes at every read, the RAM's and the calculator's whole
        boxes as ``--box-ends``; the flip-flop pressed and read 25 ticks on,
        its bulb lit and its lamp lit, pressed again and read off, its box
        as at ``first``; each latch set and every lamp read, then each
        reset; the RAM's data set to 0101 and read 0000, written and read
        0101, its address moved to 3, a1 then a0, its data to 1100 and read
        0000, written and read 1100, its data moved to 1001 and 1100 read
        back, its address to 0 and 0101 read back, then 0 written at 0 and
        at 3 and its address returned, every lamp dark; the calculator's
        levers moved one at a time to 7 + 9, then 15 + 15, then 0 + 0, its
        lamps read ``SETTLE`` after each; a wait of 20, every box at
        ``last`` as at ``first``; vendored at ``memories.json``. Every
        expectation of the RAM and the calculator between ``first`` and
        ``last`` lies in a box the read takes."""
        _memories_made()
        world, given, args, then, out = self.printed()
        names = bm.read_names(then)
        parser = bm._parser()
        boxes = [bm._box(box[:3], box[3:]) for box in args.box]
        ends = [bm._box(box[:3], box[3:]) for box in args.box_ends]
        self.assertEqual((args.world, args.seeded, args.vendor, args.wait),
                         (world, True, bm.MEMORIES_VENDOR, bm.SEEDED_WAIT))
        self.assertEqual(args.vendor, "fixtures/machines/seeded/memories.json")
        self.assertEqual(os.path.normpath(os.path.join(_ROOT, args.vendor)),
                         os.path.normpath(os.path.join(SEEDED_DIR, "memories.json")))
        flip, latch = given["flip-flop"], given["latch row"]
        ram, calc = given["ram"], given["calculator"]
        self.assertEqual(boxes, [flip["box"], latch["box"], ram["read"], calc["read"]])
        self.assertEqual(ends, [ram["box"], calc["box"]])
        self.assertEqual((args.put, args.holds, args.holds_at), ([], [], []))
        (button,) = flip["cells"]["buttons"]
        a0, a1 = ram["cells"]["address"]
        d0, d1, d2, d3 = ram["cells"]["data"]
        (write,) = ram["cells"]["buttons"]
        self.assertEqual((Ram.SETTLE, Ram.WRITE, Calculator.SETTLE), (24, 40, 66))
        ram_then = [
            ("use", d2), ("use", d0), ("wait", 24), ("read", "ram_1"),
            ("press", write), ("wait", 20), ("read", "ram_2"),
            ("use", a1), ("wait", 24), ("use", a0), ("wait", 24),
            ("use", d3), ("use", d0), ("wait", 24), ("read", "ram_3"),
            ("press", write), ("wait", 20), ("read", "ram_4"),
            ("use", d2), ("use", d0), ("wait", 24), ("read", "ram_5"),
            ("use", a1), ("wait", 24), ("use", a0), ("wait", 24), ("read", "ram_6"),
            ("use", d3), ("use", d0), ("wait", 24), ("read", "ram_7"),
            ("press", write), ("wait", 20), ("read", "ram_8"),
            ("use", a1), ("wait", 24), ("use", a0), ("wait", 24), ("read", "ram_9"),
            ("press", write), ("wait", 20), ("read", "ram_10"),
            ("use", a1), ("wait", 24), ("use", a0), ("wait", 24), ("read", "ram_11")]
        levers = calc["cells"]["a"] + calc["cells"]["b"]
        order = [0, 1, 2, 4, 7, 3, 5, 6, 0, 1, 2, 3, 4, 5, 6, 7]
        calc_then = [step for count, k in enumerate(order, 1)
                     for step in (("use", levers[k]), ("wait", 66),
                                  ("read", f"calc_{count}"))]
        self.assertEqual(then, [
            ("press", button), ("wait", 5), ("read", "flip_1"),
            ("press", button), ("wait", 5), ("read", "flip_2"),
            *(step for count, press in enumerate(
                latch["cells"]["set"] + latch["cells"]["reset"], 1)
              for step in (("press", press), ("wait", 5), ("read", f"latch_{count}"))),
            *ram_then, *calc_then])
        expects = [(name, cell, str(state))
                   for name, cell, state in bm._expects(args.expect, names, parser)]

        def lamp(lit):
            return f"minecraft:redstone_lamp[lit={'true' if lit else 'false'}]"

        bulb = "minecraft:waxed_copper_bulb"
        lamps = latch["cells"]["lamps"]
        latch_lit = [(1, 0, 0), (1, 1, 0), (1, 1, 1), (0, 1, 1), (0, 0, 1), (0, 0, 0)]
        words = [0b0000, 0b0101, 0b0000, 0b1100, 0b1100, 0b0101, 0b0101, 0b0000,
                 0b1100, 0b0000, 0b0000]
        word = 0
        sums = []
        for k in order:
            word ^= 1 << k
            sums.append((word & 15, word >> 4))
        self.assertEqual((sums[4], sums[7], sums[15]), ((7, 9), (15, 15), (0, 0)))
        self.assertEqual(adder_shown(7, 9), {"c": True, "s3": False, "s2": False,
                                             "s1": False, "s0": False})
        self.assertEqual(adder_shown(15, 15), {"c": True, "s3": True, "s2": True,
                                               "s1": True, "s0": False})
        names_of = ("s0", "s1", "s2", "s3", "c")
        self.assertEqual(expects, [
            ("flip_1", flip["cells"]["bulb"], f"{bulb}[lit=true,powered=false]"),
            ("flip_1", flip["cells"]["lamp"], lamp(True)),
            ("flip_2", flip["cells"]["bulb"], f"{bulb}[lit=false,powered=false]"),
            ("flip_2", flip["cells"]["lamp"], lamp(False)),
            *((f"latch_{count}", cell, lamp(lit[j]))
              for count, lit in enumerate(latch_lit, 1) for j, cell in enumerate(lamps)),
            *((f"ram_{count}", cell, lamp(value >> i & 1))
              for count, value in enumerate(words, 1)
              for i, cell in enumerate(ram["cells"]["lamps"])),
            *((f"calc_{count}", cell, lamp(adder_shown(*pair)[name]))
              for count, pair in enumerate(sums, 1)
              for name, cell in zip(names_of, calc["cells"]["lamps"]))])
        same = bm._sames(args.same, names, parser)
        self.assertEqual(same, [
            ("first", "flip_2", flip["box"]), ("first", "latch_6", latch["box"]),
            *(("first", "last", box) for box in boxes + ends)])
        # Each expect lies in its own machine's box among those the read
        # takes, and no read between takes a whole box of the RAM's or the
        # calculator's.
        index = {bm.MEMORIES_PREFIXES[label]: at
                 for at, (label, _) in enumerate(bm.MEMORIES_AT)}
        for name, cell, _ in expects:
            self.assertEqual(bm._read_index(boxes, ends, name, cell),
                             index[name.rsplit("_", 1)[0]], (name, cell))
        uses = [value for verb, value in then if verb in ("use", "press")]
        self.assertTrue(all(bm._box_index(boxes + ends, cell) is not None
                            for cell in uses))
        self.assertIn("the flip-flop at run, the latch row at run, the ram at run, the "
                      "calculator at run; finish() found nothing it refuses, and left 27 "
                      "findings not judged", out)
        self.assertIn(f"hash class {ram['site']}; 6 findings not judged", out)
        self.assertIn(f"hash class {calc['site']}; 0 findings not judged", out)
        self.assertIn("any site, holding no dust and no piston; 18 findings not judged", out)

    def test_the_rams_and_the_calculators_rules_say_what_the_run_expects(self):
        """The RAM's run is its scenario's order -- an address bit at a time,
        a1 before a0, the data levers d3 first, a write ``WRITE`` after its
        press -- at two of its four addresses; and each word it writes is
        its scenario's, the word it reads back between neither: so what the
        run expects is what the rule's own scenario expects of the same
        steps. The calculator's lamps are the sum the levers stand at."""
        (store,) = Ram(casing="minecraft:stone").scenarios()
        self.assertEqual(bm.MEMORIES_RAM_WORDS, {0: 0b0101, 3: 0b1100})
        self.assertEqual(bm.MEMORIES_RAM_WORDS,
                         {0: Ram.PATTERNS[0], 3: Ram.PATTERNS[3]})
        self.assertNotIn(bm.MEMORIES_RAM_RECALL, Ram.PATTERNS)
        uses = [step.at for step in store.steps if isinstance(step, Use)]
        # The scenario's first write: data d2 then d0 at address 0.
        self.assertEqual(uses[:2], [Ram.PORTS["d2"], Ram.PORTS["d0"]])
        self.assertEqual(bm.MEMORIES_SUMS, ((7, 9), (15, 15), (0, 0)))
        for a, b in bm.MEMORIES_SUMS:
            total = a + b
            shown = adder_shown(a, b)
            self.assertEqual(shown["c"], bool(total >> 4 & 1))
            for k in range(4):
                self.assertEqual(shown[f"s{k}"], bool(total >> k & 1))

    def test_the_dry_form_of_the_printed_command_plans_without_a_game(self):
        """The printed command with ``--dry-run``, the installed game's
        version patched to the shipped table's: exit 0, every step of
        :func:`bm.seeded_steps` printed with the two end boxes, and nothing
        launched or written; every read between ``first`` and ``last``
        snapshots the four small boxes alone."""
        world, given, args, then, _ = self.printed()
        line = bm.memories_command(world, given)
        listing = _listing(world)

        def launched(*_, **__):
            raise AssertionError("a dry run launched the game")

        with mock.patch.object(pm, "read_version", return_value=dict(VERSION)), \
                mock.patch.object(gh, "run", launched), quiet() as out:
            code = bm.main(shlex.split(line)[2:] + ["--dry-run"])
        self.assertEqual(code, 0, out.getvalue())
        printed = [json.loads(text.strip()) for text in out.getvalue().splitlines()
                   if text.startswith("  {")]
        boxes = [bm._box(box[:3], box[3:]) for box in args.box]
        ends = [bm._box(box[:3], box[3:]) for box in args.box_ends]
        self.assertEqual(printed, bm.seeded_steps(boxes, then=then, wait=args.wait,
                                                  ends=ends,
                                                  buttons=_memories_buttons(given)))
        shots = [step["name"] for step in printed if step["op"] == "snapshot_abs"]
        reads = len(bm.read_names(then))
        self.assertEqual(len(shots), reads * len(boxes) + 2 * len(ends))
        self.assertEqual([name for name in shots if name.endswith(("_4", "_5"))],
                         ["first_4", "first_5", "last_4", "last_5"])
        self.assertIn(f"seeded: 6 boxes (2 read only first and last) in {OVERWORLD}, "
                      f"1 file seeded, 0 puts, {len(then)} steps after them, a wait of "
                      f"20 ticks", out.getvalue())
        self.assertTrue(out.getvalue().endswith("a dry run: nothing run, nothing written\n"))
        self.assertEqual(_listing(world), listing)

    def test_a_machine_written_below_run_is_refused_naming_its_family(self):
        real = Builder.machine

        def lowered(builder, placed, **kwargs):
            result = real(builder, placed, **kwargs)
            result.proof = result.proof._replace(level="model")
            return result

        world = os.path.join(self.directory, "world")
        with mock.patch.object(Builder, "machine", lowered), \
                self.assertRaises(NBTError) as caught:
            bm.memories_world(world)
        self.assertTrue(str(caught.exception).startswith(
            "the flip-flop machine was written at model, "), str(caught.exception))
        self.assertTrue(str(caught.exception).endswith(
            f"and the memories' seeded run is asked only of a machine written at run: "
            f"vendor its family first (python tools/probe_machines.py --version "
            f"{proven.GAME_VERSION} --family flipflops)"))

    def test_a_site_that_is_seamed_taken_or_not_in_air_is_refused_before_a_write(self):
        """Before any machine is written: the RAM at a seamed site, naming the
        shifts onto an interior one; the flip-flop's box over the latch
        row's; the flip-flop dug into the fixture's ground; and the
        calculator reaching a chunk the copy does not store. Nothing of any
        machine is written."""
        at = dict(bm.MEMORIES_AT)
        seamed = (-487, 72, 0)
        placed = MEMORY_RULES["ram"].at(*seamed)
        low, high = placed.box(volume=False)
        size = tuple(b - a + 1 for a, b in zip(low, high))
        self.assertIsNone(sc.site_class(placed.corner(), size))
        shifts = ", ".join(str(shift) for shift in
                           sc.nearest_interior(placed.corner(), size)[:3])
        cases = (
            ({"ram": seamed},
             (f"the ram machine holds dust or a piston and stands at {seamed}, a seamed "
              f"site, and every such machine of the memories' world stands at an "
              f"interior hash class: shift it by one of {shifts}",)),
            ({"flip-flop": (-495, 82, 24)},
             ("the latch row machine's box (-503, 82, 22)..(-484, 83, 25) overlaps the "
              "flip-flop machine's, (-495, 82, 23)..(-492, 83, 24)",)),
            ({"flip-flop": (-478, 63, 8)},
             ("the flip-flop machine's box (-478, 63, 7)..(-475, 64, 8) holds "
              "minecraft:", "in the copy, and every machine of the memories' world "
              "stands in air")),
            ({"calculator": (-496, 82, 50)},
             ("the calculator machine's box (-496, 82, 50)..(-455, 84, 64) reaches "
              "(-496, 82, 64), in a chunk the copy does not store",)))
        for count, (moved, words) in enumerate(cases):
            sites = tuple((label, moved.get(label, at[label]))
                          for label, _ in bm.MEMORIES_AT)
            world = os.path.join(self.directory, f"world{count}")
            with self.subTest(moved=moved):
                with mock.patch.object(bm, "MEMORIES_AT", sites), \
                        self.assertRaises(NBTError) as caught:
                    bm.memories_world(world)
                for word in words:
                    self.assertIn(word, str(caught.exception))
                save = MinecraftSave.load(world)
                for label, site in bm.MEMORIES_AT:
                    self.assertTrue(all(
                        save.get_block(*cell, dimension=OVERWORLD).name == "minecraft:air"
                        for cell in MEMORY_RULES[label].at(*site).world_cells()), label)

    def test_what_finish_finds_is_refused_and_nothing_is_saved(self):
        """What ``finish()`` finds -- a block the game will not keep, a
        machine fault, a machine not at rest, a finding not judged of no
        machine's, and one of the calculator's, which may leave none -- is
        refused in this code's words, what each may leave to the game left
        out of it, and nothing is saved."""
        real = Builder.finish

        def finding(builder, *args, **kwargs):
            found = real(builder, *args, **kwargs)
            found.unsupported.append("a torch on air")
            found.machines.append("a lamp unlit")
            found.machines_unjudged.append("a cell nobody judged")
            found.machines_unjudged.append(
                "machine 'calculator': not judged: net s0: elsewhere")
            found.machines_not_at_rest.append("a dust that moves")
            return found

        world = os.path.join(self.directory, "world")
        with mock.patch.object(Builder, "finish", finding), \
                self.assertRaises(NBTError) as caught:
            bm.memories_world(world)
        self.assertEqual(str(caught.exception), (
            "finish() found what a memories' world must not hold: the game will not "
            "keep a torch on air; a machine fault: a lamp unlit; not at rest: a dust "
            "that moves; not judged: a cell nobody judged; not judged: machine "
            "'calculator': not judged: net s0: elsewhere"))
        save = MinecraftSave.load(world)
        for label, at in bm.MEMORIES_AT:
            self.assertTrue(all(save.get_block(*cell).name == "minecraft:air"
                                for cell in MEMORY_RULES[label].at(*at).world_cells()),
                            label)

    def test_a_directory_that_holds_something_or_another_option_is_refused(self):
        with open(os.path.join(self.directory, "keep.txt"), "w", encoding="utf-8") as handle:
            handle.write("kept")
        listing = _listing(self.directory)
        code, out, made = self.make_memories(self.directory)
        self.assertEqual(code, 2, out)
        self.assertIn(f"refused: {self.directory} is there and is not empty: the "
                      f"memories' world is made in a new directory", out)
        self.assertEqual(made.call_args_list, [])
        self.assertEqual(_listing(self.directory), listing)
        new = os.path.join(self.directory, "new")
        for more in (["--seeded"], ["--away"], ["--wait", "100"], [self.directory],
                     ["--box-ends", "0", "0", "0", "1", "1", "1"],
                     ["--make-passages", new]):
            with self.subTest(more=more), quiet(), \
                    contextlib.redirect_stderr(io.StringIO()) as err:
                with self.assertRaises(SystemExit) as stopped:
                    bm.main(["--make-memories", new, *more])
                self.assertEqual(stopped.exception.code, 2)
                self.assertIn("makes a world and goes with nothing else",
                              err.getvalue())
            self.assertFalse(os.path.exists(new))


def _memories_buttons(given) -> dict:
    """``{cell: state}`` of every button the memories' world stores, as
    ``run_seeded`` reads them off the save."""
    return {cell: given[label]["placed"].world_cells()[cell]
            for label, _ in bm.MEMORIES_AT
            for cell in given[label]["cells"].get("buttons", ())}


_LIFTS: dict = {}


def _lifts_made() -> tuple:
    """``(listing, given)``, made once a process, with ``_LIFTS["calls"]``
    what each ``Builder.machine`` call of the making was handed: whether
    its Builder has a worksite's guard, and its ``name=``,
    ``allow_destruction=`` and ``walk=``."""
    if not _LIFTS:
        made = tempfile.mkdtemp(prefix="bench-lifts-made-")
        calls = []
        real = Builder.machine

        def recorded(builder, placed, **kwargs):
            calls.append((builder.guard is not None, kwargs.get("name"),
                          kwargs.get("allow_destruction"), kwargs.get("walk")))
            return real(builder, placed, **kwargs)

        try:
            world = os.path.join(made, "world")
            with mock.patch.object(Builder, "machine", recorded):
                given = bm.lifts_world(world)
            _LIFTS["made"] = (_listing(world), given)
            _LIFTS["calls"] = tuple(calls)
        finally:
            shutil.rmtree(made, ignore_errors=True)
    return _LIFTS["made"]


def lifts_copy(directory) -> dict:
    """The lifts' world, as ``bm.lifts_world`` makes it under the shipped
    tables, worksite and all, written into ``directory``, and what that
    call gave; made once a process and written out afresh for every
    caller."""
    (folders, files), given = _lifts_made()
    for folder in folders:
        os.makedirs(os.path.join(directory, folder), exist_ok=True)
    for relative, data in files:
        with open(os.path.join(directory, relative), "wb") as handle:
            handle.write(data)
    return given


#: The rule each machine of the lifts' world is, by label.
LIFT_RULES = {
    "lift of rise 3": PistonElevator(3, casing="minecraft:stone",
                                     deck="minecraft:smooth_stone"),
    "lift of rise 8": PistonElevator(8, casing="minecraft:stone",
                                     deck="minecraft:smooth_stone"),
    "4x4 door": PistonDoor4(casing="minecraft:stone", leaf="minecraft:smooth_stone")}
#: Each lift's legs in its ``trip``, in order: the button pressed and the
#: ``Still`` that ends the leg, and whether the leg leaves the engine at the
#: upper floor.
LIFT_LEGS = (("go_low", "go_up", True), ("go_high", "go_down", False),
             ("call_low", "idle_low", False), ("go_low", "go_up_2", True),
             ("call_high", "idle_high", True), ("call_low", "called_down", False),
             ("call_high", "called_up", True), ("call_low", "called_down_2", False))


def _lift_buttons(rule) -> dict:
    """A lift's four buttons' local cells, by port name."""
    return {"go_low": rule.GO_LOW, "call_low": rule.CALL_LOW,
            "go_high": rule.go_high(), "call_high": rule.call_high()}


class LiftsWorldTests(unittest.TestCase):
    """``lifts_world`` and ``--make-lifts``, under the shipped tables, which
    hold the lifts' and the doors4 verdicts: the piston elevator of rise 3
    written at ``run``, the one of rise 8 at ``tiled`` and the 4x4 piston
    door at ``run``, through a worksite's builder -- each lift with
    ``allow_destruction=True`` -- at interior sites, in air and apart, the
    worksite accepted, and no piston bolt; ``finish()`` leaving every
    machine cell as written, each verifying clean as its rule; the
    ``--seeded`` command printed -- each lift's four buttons pressed through
    its ``trip`` and the lift read whole at the floor each leg leaves it at,
    at its measure, the door shut and opened by its lever and read at its
    ``closed`` and ``opened`` -- taken by the bench's own readers of each
    argument, and its dry form planned with no game; and refused as the
    writer refuses, or in this code's words."""

    def setUp(self):
        self.directory = tempfile.mkdtemp(prefix="bench-lifts-")
        self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)

    def test_the_three_are_written_through_a_worksites_builder_at_interior_sites(self):
        """Each machine is written by ``Builder.machine`` from the builder of a
        worksite over the copy -- a Builder with a guard -- under its label,
        the lifts with ``allow_destruction=True`` and the door without it,
        the lift of rise 3 and the door at ``run`` and the lift of rise 8 at
        ``tiled``, each at an interior hash class; the boxes three cells
        apart or more, each inside one chunk and the one region file a run
        seeds, 16 blocks or more inside the padding; what ``finish()`` left
        of each kept by machine; the worksite accepted; and no bolt among
        them, the reason said."""
        world = os.path.join(self.directory, "world")
        given = lifts_copy(world)
        self.assertEqual(_LIFTS["calls"], ((True, "lift of rise 3", True, False),
                                           (True, "lift of rise 8", True, False),
                                           (True, "4x4 door", False, False)))
        self.assertEqual(list(given), list(LIFT_RULES))
        self.assertEqual(list(given), [label for label, _ in bm.LIFTS_AT])
        self.assertNotIn("PistonBolt", {rule for rule, _ in bm.LIFT_RULES.values()})
        self.assertIn("its cart leaves the cell it stands in", bm.LIFTS_NO_BOLT)
        levels = {"lift of rise 3": "run", "lift of rise 8": "tiled", "4x4 door": "run"}
        self.assertEqual(bm.LIFTS_LEVELS, levels)
        families = {"lift of rise 3": "lifts", "lift of rise 8": "lifts",
                    "4x4 door": "doors4"}
        left = {"lift of rise 3": ["button"] * 4 + ["nets"],
                "lift of rise 8": ["button"] * 4 + ["nets"],
                "4x4 door": ["net"] * 16 + ["piston"] * 23}
        sample = next(rule for rule in catalog.samples(
            next(e for e in catalog.RULES if e.rule == "PistonElevator"))
            if rule.rise == 3)
        for label, at in bm.LIFTS_AT:
            with self.subTest(machine=label):
                made = given[label]
                self.assertEqual(made["label"], label)
                self.assertEqual(made["rule"], LIFT_RULES[label])
                self.assertEqual(made["family"], families[label])
                if label != "lift of rise 8":
                    entry = next(e for e in catalog.RULES
                                 if e.rule == type(LIFT_RULES[label]).__name__)
                    self.assertIn(made["rule"], catalog.samples(entry))
                else:
                    self.assertEqual((made["rule"].casing, made["rule"].deck),
                                     (sample.casing, sample.deck))
                self.assertEqual(made["placed"], LIFT_RULES[label].at(*at))
                self.assertEqual(made["placed"].destructive, label != "4x4 door")
                self.assertEqual(made["result"].proof.level, levels[label])
                self.assertEqual(made["result"].proof.reason, "")
                self.assertEqual(made["box"], made["placed"].box())
                low, high = made["placed"].box(volume=False)
                size = tuple(b - a + 1 for a, b in zip(low, high))
                site = hash_class(made["placed"].corner(), size)
                self.assertTrue(made["positional"])
                self.assertTrue(site.interior)
                self.assertEqual(made["site"], site.index)
                prefix = f"machine {label!r}: not judged: "
                for line in made["unjudged"]:
                    self.assertTrue(line.startswith(prefix), line)
                self.assertEqual(sorted(bm._passage_finding(line, made)
                                        for line in made["unjudged"]), left[label])
                (x0, _, z0), (x1, _, z1) = made["box"]
                self.assertEqual(len({(x0 >> 4, z0 >> 4), (x1 >> 4, z1 >> 4)}), 1)
                self.assertEqual((x0 >> 9, x1 >> 9, z0 >> 9, z1 >> 9), (-1, -1, 0, 0))
                (px0, _, pz0), (px1, _, pz1) = bm.LIFTS_PADDING
                self.assertGreaterEqual(x0 - 16, px0)
                self.assertLessEqual(x1 + 16, px1)
                self.assertGreaterEqual(z0 - 16, pz0)
                self.assertLessEqual(z1 + 16, pz1)
        boxes = [given[label]["box"] for label, _ in bm.LIFTS_AT]
        for i, (a0, a1) in enumerate(boxes):
            for b0, b1 in boxes[i + 1:]:
                apart = max(max(b0[k] - a1[k], a0[k] - b1[k]) - 1 for k in range(3))
                self.assertGreaterEqual(apart, 3, (a0, a1, b0, b1))
        (summary,) = list_worksites(world)
        self.assertEqual(summary.name, bm.LIFTS_WORKSITE)
        self.assertIsNone(summary.problem)
        self.assertTrue(summary.accepted)
        save = MinecraftSave.load(world)
        self.assertEqual(bm.seed_files(save, boxes, OVERWORLD),
                         [os.path.join("dimensions", "minecraft", "overworld", "region",
                                       "r.-1.0.mca")])
        for label in ("lift of rise 3", "lift of rise 8"):
            rule, placed = LIFT_RULES[label], given[label]["placed"]
            buttons = _lift_buttons(rule)
            self.assertEqual(given[label]["cells"], {
                "buttons": tuple(placed.world_cell(buttons[name]) for name in
                                 ("go_low", "call_low", "go_high", "call_high")),
                "rest": tuple(placed.world_cell(cell)
                              for cell in rule.engine(0) + (rule.DECK,)),
                "top": tuple(placed.world_cell(cell) for cell in
                             rule.engine(rule.rise) + (rule.deck_at(rule.rise),))})
            # Every button is one a seeded press can stand a lever in for:
            # a stone button no observer watches.
            for cell in given[label]["cells"]["buttons"]:
                state = save.get_block(*cell, dimension=OVERWORLD)
                self.assertIsNone(bm.press_fault(state), cell)
                self.assertEqual(state.name, "minecraft:stone_button")
                self.assertEqual(bm.press_watchers(save, cell, OVERWORLD), [], cell)
        door, placed = LIFT_RULES["4x4 door"], given["4x4 door"]["placed"]
        self.assertEqual(given["4x4 door"]["cells"], {
            "lever": placed.world_cell(door.LEVER),
            "doorway": tuple(placed.world_cell(cell) for cell in door.DOORWAY),
            "pistons": tuple(placed.world_cell(cell) for cell in door.PISTONS.values()),
            "homes": tuple(placed.world_cell(cell) for cell in door.HOMES.values())})

    def test_each_stands_as_written_and_verifies_clean(self):
        """Read back from what was saved, every cell of each box is the state
        the circuit settled, air where it writes none; no block entity and
        no entity in any box; and each verifies clean as its rule, at rest
        and as it stands."""
        given = lifts_copy(self.directory)
        save = MinecraftSave.load(self.directory)
        dim = save.dimension(OVERWORLD)
        for label, _ in bm.LIFTS_AT:
            placed = given[label]["placed"]
            low, high = given[label]["box"]
            written = placed.world_cells()
            with self.subTest(machine=label):
                for y in range(low[1], high[1] + 1):
                    for z in range(low[2], high[2] + 1):
                        for x in range(low[0], high[0] + 1):
                            standing = save.get_block(x, y, z, dimension=OVERWORLD)
                            self.assertEqual(standing.canonical(),
                                             written.get((x, y, z), _AIR).canonical(),
                                             (x, y, z))
                for chunk in bm._chunks(low, high):
                    found, unplaced = bm._stored_block_entities(dim, chunk, low, high)
                    self.assertEqual((len(found), unplaced), (0, []))
                self.assertEqual(save.entities_in(low, high, dimension=OVERWORLD).entities,
                                 [])
                self.assertEqual(placed.verify(save, dimension=OVERWORLD, at_rest=True), [])
                self.assertEqual(placed.verify(save, dimension=OVERWORLD), [])

    def test_the_measures_are_the_vendored_records_or_the_rules_arithmetic(self):
        """The lift of rise 3's eight legs and the door's ``closed`` and
        ``opened`` are the vendored records of their layouts facing south --
        the lift's its rule's arithmetic, 36 to 48 ticks a leg, and the
        door's 15 and 16; the lift of rise 8, which no record holds, its
        rule's arithmetic, 86 ticks up from its floor button; refused, in
        this code's words, where a family is not vendored."""
        given = lifts_copy(self.directory)
        measures = bm.lifts_measures(given)
        three, eight = LIFT_RULES["lift of rise 3"], LIFT_RULES["lift of rise 8"]
        self.assertEqual(measures["lift of rise 3"], {
            "go_up": 36, "go_down": 38, "idle_low": 36, "go_up_2": 36, "idle_high": 34,
            "called_down": 48, "called_up": 46, "called_down_2": 48})
        self.assertEqual(measures["lift of rise 3"], dict(three.arithmetic()))
        self.assertEqual(measures["lift of rise 8"], dict(eight.arithmetic()))
        self.assertEqual(measures["lift of rise 8"]["go_up"], 86)
        self.assertEqual(measures["4x4 door"], {"closed": 15, "opened": 16})
        for label, family, name in (("lift of rise 3", "lifts", "trip"),
                                    ("4x4 door", "doors4", "toggle")):
            pin = LIFT_RULES[label].circuit().layout_digest()
            (record,) = [record for record in sc.read_cases(
                os.path.join(_ROOT, "fixtures", "machines", f"{family}.json"))
                if record.pin == pin and record.scenario_name == name
                and (record.facing, record.mirrored) == ("south", False)]
            self.assertEqual(measures[label],
                             {key: record.measures[key] for key in measures[label]})
        empty = os.path.join(self.directory, "fixtures")
        os.makedirs(empty)
        with mock.patch.object(bm, "_FIXTURES", empty), \
                self.assertRaises(NBTError) as caught:
            bm.lifts_measures(given)
        self.assertEqual(str(caught.exception), (
            f"fixtures/machines/lifts.json is not there: the family has not been "
            f"vendored, so no measure of it is known (python tools/probe_machines.py "
            f"--version {proven.GAME_VERSION} --family lifts)"))

    def make_lifts(self, *more):
        # The world is made before ``lifts_world`` is patched, or the mock's
        # ``lifts_copy`` would call the mock again from ``_lifts_made``.
        _lifts_made()
        with quiet() as out, \
                mock.patch.object(bm, "lifts_world", side_effect=lifts_copy) as made:
            code = bm.main(["--make-lifts", *more])
        return code, out.getvalue(), made

    def printed(self):
        """``(world, given, args, then, out)``: the lifts' world written to a
        directory, and the command ``--make-lifts`` printed for it, read by
        the bench's own parser and ``--then`` reader."""
        world = os.path.join(self.directory, "made")
        code, out, made = self.make_lifts(world)
        self.assertEqual(code, 0, out)
        self.assertEqual(made.call_args_list, [mock.call(world)])
        given = lifts_copy(os.path.join(self.directory, "again"))
        (line,) = [line.strip() for line in out.splitlines()
                   if line.strip().startswith("python tools/bench_machine.py")]
        self.assertEqual(line, bm.lifts_command(world, given, bm.lifts_measures(given)))
        parser = bm._parser()
        args = parser.parse_args(shlex.split(line)[2:])
        return world, given, args, bm._then(args.then, parser), out

    def test_make_lifts_presses_each_button_and_reads_each_floor(self):
        """The printed command: the three boxes; each lift's buttons pressed
        in its ``trip``'s order -- go_low, go_high, call_low, go_low,
        call_high, call_low, call_high, call_low -- each by ``--then press``
        and read at its leg's measure, the press's 20 ticks counted in it;
        every read it expects named: the engine's eight cells and the deck
        as the rule's pose at the floor the leg leaves them at, each state's
        properties as the pose holds them, and the other floor's cells air;
        each lift's box at its last read as at ``first``; the door's lever
        used, read at 15 in its shut pose -- each doorway cell the leaf or
        the carrier the rule lays there -- and used again and read at 16,
        the doorway air and every leaf home, its box as at ``first``; a
        wait of 20 and every box at ``last`` as at ``first``; vendored at
        ``lifts.json``. Every press and use lies in a box the run reads."""
        world, given, args, then, out = self.printed()
        names = bm.read_names(then)
        parser = bm._parser()
        boxes = [bm._box(box[:3], box[3:]) for box in args.box]
        self.assertEqual((args.world, args.seeded, args.vendor, args.wait),
                         (world, True, bm.LIFTS_VENDOR, bm.SEEDED_WAIT))
        self.assertEqual(args.vendor, "fixtures/machines/seeded/lifts.json")
        self.assertEqual(os.path.normpath(os.path.join(_ROOT, args.vendor)),
                         os.path.normpath(os.path.join(SEEDED_DIR, "lifts.json")))
        self.assertEqual(boxes, [given[label]["box"] for label, _ in bm.LIFTS_AT])
        self.assertEqual((args.put, args.holds, args.holds_at), ([], [], []))
        self.assertFalse(args.box_ends)
        measures = bm.lifts_measures(given)
        wanted_then = []
        wanted = {}
        for label, prefix in (("lift of rise 3", "lift3"), ("lift of rise 8", "lift8")):
            rule, placed = LIFT_RULES[label], given[label]["placed"]
            buttons = _lift_buttons(rule)
            d = rule.rise
            rest = set(rule.engine(0)) | {rule.DECK}
            top = set(rule.engine(d)) | {rule.deck_at(d)}
            pose = rule.circuit().flight_pose("up", d)
            for k, (button, still, high) in enumerate(LIFT_LEGS, 1):
                wait = measures[label][still] - 20
                self.assertGreater(wait, 0)
                wanted_then += [("press", placed.world_cell(buttons[button])),
                                ("wait", wait), ("read", f"{prefix}_{k}")]
                cells = {}
                for cell in (top if high else rest):
                    state = (pose if high else rule.circuit().blocks)[cell]
                    cells[placed.world_cell(cell)] = state
                for cell in (rest - top if high else top - rest):
                    cells[placed.world_cell(cell)] = _AIR
                wanted[f"{prefix}_{k}"] = cells
        door, placed = LIFT_RULES["4x4 door"], given["4x4 door"]["placed"]
        lever = placed.world_cell(door.LEVER)
        wanted_then += [("use", lever), ("wait", 15), ("read", "door_1"),
                        ("use", lever), ("wait", 16), ("read", "door_2")]
        self.assertEqual(then, wanted_then)
        shut = door.shut(placed)
        found = {}
        for name, cell, state in bm._expects(args.expect, names, parser):
            found.setdefault(name, {})[cell] = state
        for name, cells in wanted.items():
            with self.subTest(read=name):
                self.assertEqual(set(found[name]), set(cells))
                for cell, state in cells.items():
                    got = found[name][cell]
                    self.assertEqual(got.name, state.name, cell)
                    self.assertTrue(all(state.properties.get(key) == value
                                        for key, value in got.properties.items()),
                                    (cell, got, state))
                    self.assertEqual(set(got.properties),
                                     set(state.properties) - {"waterlogged"}, cell)
        doorway = [placed.world_cell(cell) for cell in door.DOORWAY]
        self.assertEqual({cell: found["door_1"][cell].name for cell in doorway},
                         {cell: shut[cell].name for cell in doorway})
        self.assertEqual(set(found["door_1"]), set(doorway))
        self.assertEqual({found["door_2"][cell].name for cell in doorway},
                         {"minecraft:air"})
        for cell in door.HOMES.values():
            self.assertEqual(found["door_2"][placed.world_cell(cell)].name,
                             "minecraft:smooth_stone")
        same = bm._sames(args.same, names, parser)
        self.assertEqual(same, [
            ("first", "lift3_8", boxes[0]), ("first", "lift8_8", boxes[1]),
            ("first", "door_2", boxes[2]),
            *(("first", "last", box) for box in boxes)])
        uses = [value for verb, value in then if verb in ("use", "press")]
        self.assertTrue(all(bm._box_index(boxes, cell) is not None for cell in uses))
        for name, cell, _ in bm._expects(args.expect, names, parser):
            self.assertIsNotNone(bm._box_index(boxes, cell), (name, cell))
        self.assertIn("the lift of rise 3 at run, the lift of rise 8 at tiled, the 4x4 "
                      "door at run; finish() found nothing it refuses, and left 49 "
                      "findings not judged", out)
        self.assertIn(bm.LIFTS_NO_BOLT, out)
        self.assertIn(f"hash class {given['lift of rise 8']['site']}; its rule's "
                      f"arithmetic go_up 86, ", out)
        self.assertIn(f"hash class {given['4x4 door']['site']}; measured closed 15, "
                      f"opened 16 ticks; 39 findings not judged", out)

    def test_the_dry_form_of_the_printed_command_plans_without_a_game(self):
        """The printed command with ``--dry-run``, the installed game's
        version patched to the shipped table's: exit 0, every step of
        :func:`bm.seeded_steps` printed, each press a stand-in lever of the
        button's face and facing, and nothing launched or written."""
        world, given, args, then, _ = self.printed()
        line = bm.lifts_command(world, given, bm.lifts_measures(given))
        listing = _listing(world)

        def launched(*_, **__):
            raise AssertionError("a dry run launched the game")

        with mock.patch.object(pm, "read_version", return_value=dict(VERSION)), \
                mock.patch.object(gh, "run", launched), quiet() as out:
            code = bm.main(shlex.split(line)[2:] + ["--dry-run"])
        self.assertEqual(code, 0, out.getvalue())
        printed = [json.loads(text.strip()) for text in out.getvalue().splitlines()
                   if text.startswith("  {")]
        boxes = [bm._box(box[:3], box[3:]) for box in args.box]
        buttons = {cell: given[label]["placed"].world_cells()[cell]
                   for label in ("lift of rise 3", "lift of rise 8")
                   for cell in given[label]["cells"]["buttons"]}
        self.assertEqual(printed, bm.seeded_steps(boxes, then=then, wait=args.wait,
                                                  buttons=buttons))
        presses = sum(1 for verb, _ in then if verb == "press")
        self.assertEqual(presses, 16)
        self.assertEqual(sum(1 for step in printed if step["op"] == "place_abs"),
                         2 * presses)
        self.assertIn(f"seeded: 3 boxes in {OVERWORLD}, 1 file seeded, 0 puts, "
                      f"{len(then)} steps after them, a wait of 20 ticks", out.getvalue())
        self.assertTrue(out.getvalue().endswith("a dry run: nothing run, nothing written\n"))
        self.assertEqual(_listing(world), listing)

    def test_the_lifts_steps_refuse_what_the_run_cannot_take(self):
        """``_lift_steps`` refuses, in this code's words: a lift turned; a
        ``Still`` its measures do not name; and a step no seeded verb takes."""
        given = lifts_copy(self.directory)
        machine = dict(given["lift of rise 3"])
        measures = bm.lifts_measures(given)["lift of rise 3"]
        turned = dict(machine, placed=LIFT_RULES["lift of rise 3"].turned(
            Frame((-500, 72, 20), "east")))
        with self.assertRaises(NBTError) as caught:
            bm._lift_steps(turned, measures, "lift3", [], [], [])
        self.assertIn("a lift's steps are its scenario's, in the cells of the unturned "
                      "lift", str(caught.exception))
        short = {key: value for key, value in measures.items() if key != "idle_low"}
        with self.assertRaises(NBTError) as caught:
            bm._lift_steps(machine, short, "lift3", [], [], [])
        self.assertIn("the lift3 scenario trip's still 'idle_low' is no measure the run "
                      "waits by", str(caught.exception))
        (trip,) = machine["rule"].scenarios()
        odd = Scenario("trip", trip.steps + (Holds((0, 0, 0), "minecraft:iron_ingot", 0),))
        with mock.patch.object(PistonElevator, "scenarios", lambda self: (odd,)), \
                self.assertRaises(NBTError) as caught:
            bm._lift_steps(machine, measures, "lift3", [], [], [])
        self.assertEqual(str(caught.exception), "the lift3 scenario trip takes a Holds "
                                                "step, which the lifts' seeded run does "
                                                "not take")

    def test_a_lift_from_a_builder_no_worksite_made_is_refused(self):
        """What the worksite is for: written by a plain Builder over the copy,
        the lift of rise 3 is refused by the writer, and nothing is written."""
        world = os.path.join(self.directory, "world")
        with mock.patch.object(bm.Worksite, "builder",
                               lambda site: Builder(site.save, dimension=OVERWORLD)), \
                self.assertRaises(Refused) as caught:
            bm.lifts_world(world)
        self.assertIn("a destructive machine is built only from a worksite's "
                      "site.builder(), so restore() can take it back", str(caught.exception))
        save = MinecraftSave.load(world)
        for label, at in bm.LIFTS_AT:
            self.assertTrue(all(save.get_block(*cell).name == "minecraft:air"
                                for cell in LIFT_RULES[label].at(*at).world_cells()), label)

    def test_a_machine_written_at_another_level_is_refused_naming_its_family(self):
        real = Builder.machine

        def lowered(builder, placed, **kwargs):
            result = real(builder, placed, **kwargs)
            result.proof = result.proof._replace(level="static")
            return result

        world = os.path.join(self.directory, "world")
        with mock.patch.object(Builder, "machine", lowered), \
                self.assertRaises(NBTError) as caught:
            bm.lifts_world(world)
        self.assertTrue(str(caught.exception).startswith(
            "the lift of rise 3 machine was written at static, "), str(caught.exception))
        self.assertTrue(str(caught.exception).endswith(
            f"and the lifts' seeded run asks it of the game only written at run: vendor "
            f"its family first (python tools/probe_machines.py --version "
            f"{proven.GAME_VERSION} --family lifts)"))
        (summary,) = list_worksites(world)
        self.assertFalse(summary.accepted)

    def test_a_site_that_is_seamed_or_taken_is_refused_before_a_write(self):
        """Before any machine is written: the lift of rise 3 at a seamed site,
        naming the shifts onto an interior one, and the door's box over the
        lift of rise 8's. Nothing of any machine is written, and the
        worksite is not accepted."""
        at = dict(bm.LIFTS_AT)
        seamed = (-500, 72, 0)
        placed = LIFT_RULES["lift of rise 3"].at(*seamed)
        low, high = placed.box(volume=False)
        size = tuple(b - a + 1 for a, b in zip(low, high))
        self.assertIsNone(sc.site_class(placed.corner(), size))
        shifts = ", ".join(str(shift)
                           for shift in sc.nearest_interior(placed.corner(), size)[:3])
        cases = (
            ({"lift of rise 3": seamed},
             (f"the lift of rise 3 machine holds dust or a piston and stands at "
              f"{seamed}, a seamed site, and every such machine of the lifts' world "
              f"stands at an interior hash class: shift it by one of {shifts}",)),
            ({"4x4 door": (-486, 72, 22)},
             ("the 4x4 door machine's box", "overlaps the lift of rise 8 machine's")))
        for count, (moved, words) in enumerate(cases):
            sites = tuple((label, moved.get(label, at[label])) for label, _ in bm.LIFTS_AT)
            world = os.path.join(self.directory, f"world{count}")
            with self.subTest(moved=moved):
                with mock.patch.object(bm, "LIFTS_AT", sites), \
                        self.assertRaises(NBTError) as caught:
                    bm.lifts_world(world)
                for word in words:
                    self.assertIn(word, str(caught.exception))
                save = MinecraftSave.load(world)
                for label, site in bm.LIFTS_AT:
                    self.assertTrue(all(
                        save.get_block(*cell, dimension=OVERWORLD).name in AIR_IDS
                        for cell in LIFT_RULES[label].at(*site).world_cells()), label)
                (summary,) = list_worksites(world)
                self.assertFalse(summary.accepted)

    def test_what_finish_finds_is_refused_nothing_is_saved_or_accepted(self):
        """What ``finish()`` finds -- a block the game will not keep, a
        machine fault, a lift away from its lower floor, a finding not judged
        of no machine's, and one of a lift's of a kind it may not leave (a
        net) -- is refused in this code's words; nothing is saved and the
        worksite is not accepted."""
        real = Builder.finish

        def finding(builder, *args, **kwargs):
            found = real(builder, *args, **kwargs)
            found.unsupported.append("a torch on air")
            found.machines.append("a lamp unlit")
            found.machines_unjudged.append("a cell nobody judged")
            found.machines_unjudged.append(
                "machine 'lift of rise 3': not judged: net up: elsewhere")
            found.machines_not_at_rest.append("machine 'lift of rise 3': 3 blocks up")
            return found

        world = os.path.join(self.directory, "world")
        with mock.patch.object(Builder, "finish", finding), \
                mock.patch.object(bm, "LIFTS_AT", bm.LIFTS_AT[:1]), \
                self.assertRaises(NBTError) as caught:
            bm.lifts_world(world)
        self.assertEqual(str(caught.exception), (
            "finish() found what a lifts' world must not hold: the game will not keep "
            "a torch on air; a machine fault: a lamp unlit; not at rest: machine 'lift "
            "of rise 3': 3 blocks up; not judged: a cell nobody judged; not judged: "
            "machine 'lift of rise 3': not judged: net up: elsewhere"))
        save = MinecraftSave.load(world)
        for label, at in bm.LIFTS_AT:
            self.assertTrue(all(save.get_block(*cell).name == "minecraft:air"
                                for cell in LIFT_RULES[label].at(*at).world_cells()), label)
        (summary,) = list_worksites(world)
        self.assertFalse(summary.accepted)

    def test_a_directory_that_holds_something_or_another_option_is_refused(self):
        with open(os.path.join(self.directory, "keep.txt"), "w", encoding="utf-8") as handle:
            handle.write("kept")
        listing = _listing(self.directory)
        code, out, made = self.make_lifts(self.directory)
        self.assertEqual(code, 2, out)
        self.assertIn(f"refused: {self.directory} is there and is not empty: the "
                      f"lifts' world is made in a new directory", out)
        self.assertEqual(made.call_args_list, [])
        self.assertEqual(_listing(self.directory), listing)
        new = os.path.join(self.directory, "new")
        for more in (["--seeded"], ["--wait", "100"], [self.directory],
                     ["--make-memories", new]):
            with self.subTest(more=more), quiet(), \
                    contextlib.redirect_stderr(io.StringIO()) as err:
                with self.assertRaises(SystemExit) as stopped:
                    bm.main(["--make-lifts", new, *more])
                self.assertEqual(stopped.exception.code, 2)
                self.assertIn("makes a world and goes with nothing else",
                              err.getvalue())
            self.assertFalse(os.path.exists(new))



_SHOWS: dict = {}


def _shows_made() -> tuple:
    """``(listing, given)``, made once a process, with ``_SHOWS["calls"]``
    what each ``Builder.machine`` call of the making was handed: whether
    its Builder has a worksite's guard, and its ``name=``,
    ``allow_destruction=`` and ``walk=``."""
    if not _SHOWS:
        made = tempfile.mkdtemp(prefix="bench-shows-made-")
        calls = []
        real = Builder.machine

        def recorded(builder, placed, **kwargs):
            calls.append((builder.guard is not None, kwargs.get("name"),
                          kwargs.get("allow_destruction"), kwargs.get("walk")))
            return real(builder, placed, **kwargs)

        try:
            world = os.path.join(made, "world")
            with mock.patch.object(Builder, "machine", recorded):
                given = bm.shows_world(world)
            _SHOWS["made"] = (_listing(world), given)
            _SHOWS["calls"] = tuple(calls)
        finally:
            shutil.rmtree(made, ignore_errors=True)
    return _SHOWS["made"]


def shows_copy(directory) -> dict:
    """The shows' world, as ``bm.shows_world`` makes it under the shipped
    tables, written into ``directory``, and what that call gave; made once
    a process and written out afresh for every caller."""
    (folders, files), given = _shows_made()
    for folder in folders:
        os.makedirs(os.path.join(directory, folder), exist_ok=True)
    for relative, data in files:
        with open(os.path.join(directory, relative), "wb") as handle:
            handle.write(data)
    return given


#: The rule each machine of the shows' world is, by label.
SHOW_RULES = {"note sequencer": NoteSequencer(NoteSequencer.SAMPLE),
              "firework show": FireworkShow(FireworkShow.SAMPLE),
              "bamboo farm": BambooFarm(3)}


class ShowsWorldTests(unittest.TestCase):
    """``shows_world`` and ``--make-shows``, under the shipped tables, which
    hold the notes, shows and bamboos verdicts: the note sequencer's sample
    tune, the firework show's sample show and the bamboo farm of three
    units, each written at ``run`` by a plain Builder, the farm at an
    interior site checked before anything is written, in air and apart;
    ``finish()`` leaving every machine cell as written, each verifying
    clean as its rule; the ``--seeded`` command printed -- the sequencer
    played and silenced, the show pulled twice, the farm grown, cut and
    counted twice, every tick a vendored measure or the scenario's own --
    taken by the bench's own readers of each argument, and its dry form
    planned with no game; and refused as the writer refuses, or in this
    code's words."""

    def setUp(self):
        self.directory = tempfile.mkdtemp(prefix="bench-shows-")
        self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)

    def test_the_three_are_written_at_run_the_farm_at_an_interior_site(self):
        """Each machine is written by ``Builder.machine`` from a plain Builder
        under its label, its walk left out, at ``run``; the sequencer and
        the show at any site, holding no dust and no piston, the farm at an
        interior hash class; the boxes three cells apart or more, in the one
        region file a run seeds, 16 blocks or more inside the padding, and
        nothing of another box over the show; only the farm's three nets
        left not judged; the cells each run works named."""
        world = os.path.join(self.directory, "world")
        given = shows_copy(world)
        self.assertEqual(_SHOWS["calls"], ((False, "note sequencer", None, False),
                                           (False, "firework show", None, False),
                                           (False, "bamboo farm", None, False)))
        self.assertEqual(list(given), list(SHOW_RULES))
        self.assertEqual(list(given), [label for label, _ in bm.SHOWS_AT])
        families = {"note sequencer": "notes", "firework show": "shows",
                    "bamboo farm": "bamboos"}
        left = {"note sequencer": [], "firework show": [], "bamboo farm": ["net"] * 3}
        for label, at in bm.SHOWS_AT:
            with self.subTest(machine=label):
                made = given[label]
                rule = SHOW_RULES[label]
                entry = next(e for e in catalog.RULES if e.rule == type(rule).__name__)
                self.assertEqual(made["label"], label)
                self.assertEqual(made["rule"], rule)
                self.assertIn(made["rule"], catalog.samples(entry))
                self.assertEqual(made["family"], families[label])
                self.assertEqual(entry.family, families[label])
                self.assertEqual(made["placed"], rule.at(*at))
                self.assertFalse(made["placed"].destructive)
                self.assertEqual(made["result"].proof.level, "run")
                self.assertEqual(made["result"].proof.reason, "")
                self.assertEqual(made["box"], made["placed"].box())
                low, high = made["placed"].box(volume=False)
                size = tuple(b - a + 1 for a, b in zip(low, high))
                site = hash_class(made["placed"].corner(), size)
                self.assertEqual(made["positional"], label == "bamboo farm")
                if label == "bamboo farm":
                    self.assertTrue(site.interior)
                    self.assertEqual(made["site"], site.index)
                    self.assertEqual(made["site"], 7)
                prefix = f"machine {label!r}: not judged: "
                for line in made["unjudged"]:
                    self.assertTrue(line.startswith(prefix), line)
                self.assertEqual(sorted(bm._passage_finding(line, made)
                                        for line in made["unjudged"]), left[label])
                (x0, _, z0), (x1, _, z1) = made["box"]
                self.assertEqual((x0 >> 9, x1 >> 9, z0 >> 9, z1 >> 9), (-1, -1, 0, 0))
                (px0, _, pz0), (px1, _, pz1) = bm.SHOWS_PADDING
                self.assertGreaterEqual(x0 - 16, px0)
                self.assertLessEqual(x1 + 16, px1)
                self.assertGreaterEqual(z0 - 16, pz0)
                self.assertLessEqual(z1 + 16, pz1)
        boxes = [given[label]["box"] for label, _ in bm.SHOWS_AT]
        for i, (a0, a1) in enumerate(boxes):
            for b0, b1 in boxes[i + 1:]:
                apart = max(max(b0[k] - a1[k], a0[k] - b1[k]) - 1 for k in range(3))
                self.assertGreaterEqual(apart, 3, (a0, a1, b0, b1))
        # Nothing of another box stands over the show, whose rockets fly up.
        (s0, s1) = given["firework show"]["box"]
        for label in ("note sequencer", "bamboo farm"):
            (o0, o1) = given[label]["box"]
            self.assertFalse(o0[0] <= s1[0] and s0[0] <= o1[0]
                             and o0[2] <= s1[2] and s0[2] <= o1[2], label)
        self.assertEqual(list_worksites(world), [])
        save = MinecraftSave.load(world)
        self.assertEqual(bm.seed_files(save, boxes, OVERWORLD),
                         [os.path.join("dimensions", "minecraft", "overworld", "region",
                                       "r.-1.0.mca")])
        tune, show, farm = (SHOW_RULES[label] for label in SHOW_RULES)
        placed = given["note sequencer"]["placed"]
        self.assertEqual(given["note sequencer"]["cells"], {
            "lever": placed.world_cell(tune.LEVER),
            "notes": tuple(placed.world_cell(cell) for cells in tune.notes
                           for cell in cells)})
        self.assertEqual(len(given["note sequencer"]["cells"]["notes"]), 11)
        placed = given["firework show"]["placed"]
        self.assertEqual(given["firework show"]["cells"], {
            "lever": placed.world_cell(show.LEVER),
            "dispensers": tuple(placed.world_cell(cell) for cells in show.dispensers
                                for cell in cells)})
        self.assertEqual(len(given["firework show"]["cells"]["dispensers"]), 10)
        placed = given["bamboo farm"]["placed"]
        self.assertEqual(given["bamboo farm"]["cells"], {
            "lever": placed.world_cell(farm.lever),
            "bases": tuple(placed.world_cell(cell) for cell in farm.bases),
            "cuts": tuple(placed.world_cell(cell) for cell in farm.cuts),
            "pistons": tuple(placed.world_cell(cell) for cell in farm.pistons),
            "hoppers": tuple(placed.world_cell(cell) for cell in farm.hoppers),
            "chest": placed.world_cell(farm.chest)})

    def test_each_stands_as_written_and_verifies_clean(self):
        """Read back from what was saved, every cell of each box is the state
        the circuit settled, air where it writes none; each dispenser holds
        its sixteen rockets and the farm's chest and hoppers nothing; no
        entity in any box; and each verifies clean as its rule, at rest and
        as it stands."""
        given = shows_copy(self.directory)
        save = MinecraftSave.load(self.directory)
        dim = save.dimension(OVERWORLD)
        for label, _ in bm.SHOWS_AT:
            placed = given[label]["placed"]
            low, high = given[label]["box"]
            written = placed.world_cells()
            with self.subTest(machine=label):
                for y in range(low[1], high[1] + 1):
                    for z in range(low[2], high[2] + 1):
                        for x in range(low[0], high[0] + 1):
                            standing = save.get_block(x, y, z, dimension=OVERWORLD)
                            self.assertEqual(standing.canonical(),
                                             written.get((x, y, z), _AIR).canonical(),
                                             (x, y, z))
                stored = {}
                for chunk in bm._chunks(low, high):
                    found, unplaced = bm._stored_block_entities(dim, chunk, low, high)
                    self.assertEqual(unplaced, [])
                    stored.update(found)
                if label == "note sequencer":
                    self.assertEqual(stored, {})
                elif label == "firework show":
                    self.assertEqual(set(stored),
                                     set(given[label]["cells"]["dispensers"]))
                    for cell, tag in stored.items():
                        (stack,) = tag["Items"]
                        self.assertEqual((str(stack["id"]), int(stack["count"])),
                                         (stock.ROCKET, 16), cell)
                else:
                    cells = given[label]["cells"]
                    self.assertEqual(set(stored), {*cells["hoppers"], cells["chest"]})
                    for cell, tag in stored.items():
                        self.assertEqual(list(tag.get("Items") or []), [], cell)
                self.assertEqual(save.entities_in(low, high, dimension=OVERWORLD).entities,
                                 [])
                self.assertEqual(placed.verify(save, dimension=OVERWORLD, at_rest=True), [])
                self.assertEqual(placed.verify(save, dimension=OVERWORLD), [])

    def test_the_measures_are_the_vendored_records(self):
        """The sequencer's last beat at 60 and its silence at 60; the show's
        last volley firing at 46 and clearing at 42 on both pulls; the farm
        still 3 ticks after each throw of its first two harvests -- each the
        vendored record of its layout facing south; refused, in this code's
        words, where a family is not vendored."""
        given = shows_copy(self.directory)
        measures = bm.shows_measures(given)
        self.assertEqual(measures, {
            "note sequencer": {"beat_7": 60, "off_7": 60},
            "firework show": {"shot_4": 46, "off_4": 42, "shot2_4": 46, "off2_4": 42},
            "bamboo farm": {"cut_0": 3, "back_0": 3, "cut_1": 3, "back_1": 3}})
        for label, family, name in (("note sequencer", "notes", "play"),
                                    ("firework show", "shows", "show"),
                                    ("bamboo farm", "bamboos", "harvest")):
            pin = SHOW_RULES[label].circuit().layout_digest()
            (record,) = [record for record in sc.read_cases(
                os.path.join(_ROOT, "fixtures", "machines", f"{family}.json"))
                if record.pin == pin and record.scenario_name == name
                and (record.facing, record.mirrored) == ("south", False)]
            self.assertEqual(measures[label],
                             {key: record.measures[key] for key in measures[label]})
        self.assertEqual(measures["note sequencer"]["beat_7"],
                         SHOW_RULES["note sequencer"].ticks[-1])
        self.assertEqual(measures["firework show"]["shot_4"],
                         SHOW_RULES["firework show"].ticks[-1] + 4)
        empty = os.path.join(self.directory, "fixtures")
        os.makedirs(empty)
        with mock.patch.object(bm, "_FIXTURES", empty), \
                self.assertRaises(NBTError) as caught:
            bm.shows_measures(given)
        self.assertEqual(str(caught.exception), (
            f"fixtures/machines/notes.json is not there: the family has not been "
            f"vendored, so no measure of it is known (python tools/probe_machines.py "
            f"--version {proven.GAME_VERSION} --family notes)"))

    def make_shows(self, *more):
        # The world is made before ``shows_world`` is patched, or the mock's
        # ``shows_copy`` would call the mock again from ``_shows_made``.
        _shows_made()
        with quiet() as out, \
                mock.patch.object(bm, "shows_world", side_effect=shows_copy) as made:
            code = bm.main(["--make-shows", *more])
        return code, out.getvalue(), made

    def printed(self):
        """``(world, given, args, then, out)``: the shows' world written to a
        directory, and the command ``--make-shows`` printed for it, read by
        the bench's own parser and ``--then`` reader."""
        world = os.path.join(self.directory, "made")
        code, out, made = self.make_shows(world)
        self.assertEqual(code, 0, out)
        self.assertEqual(made.call_args_list, [mock.call(world)])
        given = shows_copy(os.path.join(self.directory, "again"))
        (line,) = [line.strip() for line in out.splitlines()
                   if line.strip().startswith("python tools/bench_machine.py")]
        self.assertEqual(line, bm.shows_command(world, given, bm.shows_measures(given)))
        parser = bm._parser()
        args = parser.parse_args(shlex.split(line)[2:])
        return world, given, args, bm._then(args.then, parser), out

    def test_make_shows_plays_fires_and_harvests_in_place(self):
        """The printed command: the three boxes; the sequencer's lever used,
        every note block read powered at 60, the lever used again 10 ticks
        on and every note block read unpowered at 60, its box as at
        ``first``; the show's lever used and read at 56, its last volley's
        46 and the hold's 10, every dispenser triggered and 15 rockets, used
        again in that tick and read at 42, no dispenser triggered -- then
        the same with 14 rockets; the farm grown
        over its bases and cut cells for 120 and read after 120 more with
        every cut cell bamboo, its lever used and read at 3 with every piston
        extended, used again and read at 3 with every cut cell air, and read
        156 ticks on with 3 bamboo in the chest and nothing else and every
        hopper empty -- then again with 6; at ``last`` every dispenser 14
        rockets and nothing else, the chest 6 bamboo and nothing else, every
        hopper empty, and the sequencer's box as at ``first``; a wait of 20;
        vendored at ``shows.json``. No verb but use, wait, read and grow, no
        put, and every use, growth, count and expectation in a box the run
        reads."""
        world, given, args, then, out = self.printed()
        names = bm.read_names(then)
        parser = bm._parser()
        boxes = [bm._box(box[:3], box[3:]) for box in args.box]
        self.assertEqual((args.world, args.seeded, args.vendor, args.wait),
                         (world, True, bm.SHOWS_VENDOR, bm.SEEDED_WAIT))
        self.assertEqual(args.vendor, "fixtures/machines/seeded/shows.json")
        self.assertEqual(os.path.normpath(os.path.join(_ROOT, args.vendor)),
                         os.path.normpath(os.path.join(SEEDED_DIR, "shows.json")))
        self.assertEqual(boxes, [given[label]["box"] for label, _ in bm.SHOWS_AT])
        self.assertEqual(args.put, [])
        self.assertFalse(args.box_ends)
        self.assertEqual({verb for verb, _ in then}, {"use", "wait", "read", "grow"})
        tune, show, farm = (given[label]["cells"] for label in SHOW_RULES)
        farm_placed = given["bamboo farm"]["placed"]
        grow = (farm_placed.world_cell((0, 2, 0)), farm_placed.world_cell((0, 3, 4)),
                120, None)
        wanted_then = [("use", tune["lever"]), ("wait", 60), ("read", "notes_1"),
                       ("wait", 10), ("use", tune["lever"]), ("wait", 60),
                       ("read", "notes_2")]
        for k in (1, 3):
            wanted_then += [("use", show["lever"]), ("wait", 56), ("read", f"show_{k}"),
                            ("use", show["lever"]), ("wait", 42),
                            ("read", f"show_{k + 1}")]
        for k in (1, 5):
            wanted_then += [("grow", grow), ("wait", 120), ("read", f"farm_{k}"),
                            ("use", farm["lever"]), ("wait", 3), ("read", f"farm_{k + 1}"),
                            ("use", farm["lever"]), ("wait", 3), ("read", f"farm_{k + 2}"),
                            ("wait", 156), ("read", f"farm_{k + 3}")]
        self.assertEqual(then, wanted_then)
        found = {}
        for name, cell, state in bm._expects(args.expect, names, parser):
            found.setdefault(name, {})[cell] = str(state)
        note = "minecraft:note_block[powered={}]"
        dispenser = "minecraft:dispenser[triggered={}]"
        wanted = {"notes_1": {cell: note.format("true") for cell in tune["notes"]},
                  "notes_2": {cell: note.format("false") for cell in tune["notes"]}}
        for k, triggered in ((1, "true"), (2, "false"), (3, "true"), (4, "false")):
            wanted[f"show_{k}"] = {cell: dispenser.format(triggered)
                                   for cell in show["dispensers"]}
        for k in (1, 5):
            wanted[f"farm_{k}"] = {cell: "minecraft:bamboo" for cell in farm["cuts"]}
            wanted[f"farm_{k + 1}"] = {cell: "minecraft:piston[extended=true]"
                                       for cell in farm["pistons"]}
            wanted[f"farm_{k + 2}"] = {cell: "minecraft:air" for cell in farm["cuts"]}
        self.assertEqual(found, wanted)
        rocket, bamboo = stock.ROCKET, stock.BAMBOO
        counts = bm._holds_at(args.holds_at, names, parser)
        wanted_counts = [("show_1", cell, rocket, 15) for cell in show["dispensers"]]
        wanted_counts += [("show_3", cell, rocket, 14) for cell in show["dispensers"]]
        for read, pieces in (("farm_4", 3), ("farm_8", 6)):
            wanted_counts += [(read, farm["chest"], bamboo, pieces),
                              (read, farm["chest"], None, pieces)]
            wanted_counts += [(read, cell, None, 0) for cell in farm["hoppers"]]
        self.assertEqual(counts, wanted_counts)
        holds = bm._holds(args.holds)
        wanted_holds = []
        for cell in show["dispensers"]:
            wanted_holds += [(cell, rocket, 14), (cell, None, 14)]
        wanted_holds += [(farm["chest"], bamboo, 6), (farm["chest"], None, 6)]
        wanted_holds += [(cell, None, 0) for cell in farm["hoppers"]]
        self.assertEqual(holds, wanted_holds)
        same = bm._sames(args.same, names, parser)
        self.assertEqual(same, [("first", "notes_2", boxes[0]),
                                ("first", "last", boxes[0])])
        uses = [value for verb, value in then if verb == "use"]
        self.assertTrue(all(bm._box_index(boxes, cell) is not None for cell in uses))
        for value in (value for verb, value in then if verb == "grow"):
            self.assertEqual(bm._box_index(boxes, value[0]), 2)
            self.assertEqual(bm._box_index(boxes, value[1]), 2)
        for name, cell, _ in bm._expects(args.expect, names, parser):
            self.assertIsNotNone(bm._box_index(boxes, cell), (name, cell))
        for name, cell, _, _ in counts:
            self.assertIsNotNone(bm._box_index(boxes, cell), (name, cell))
        self.assertIn("the note sequencer at run, the firework show at run, the bamboo "
                      "farm at run; finish() found nothing it refuses, and left 3 "
                      "findings not judged", out)
        self.assertIn("any site, holding no dust and no piston; measured beat_7 60, "
                      "off_7 60 ticks; 0 findings not judged", out)
        self.assertIn("hash class 7; measured cut_0 3, back_0 3, cut_1 3, back_1 3 "
                      "ticks; 3 findings not judged", out)

    def test_the_dry_form_of_the_printed_command_plans_without_a_game(self):
        """The printed command with ``--dry-run``, the installed game's
        version patched to the shipped table's: exit 0, every step of
        :func:`bm.seeded_steps` printed, two growths among them, and nothing
        launched or written."""
        world, given, args, then, _ = self.printed()
        line = bm.shows_command(world, given, bm.shows_measures(given))
        listing = _listing(world)

        def launched(*_, **__):
            raise AssertionError("a dry run launched the game")

        with mock.patch.object(pm, "read_version", return_value=dict(VERSION)), \
                mock.patch.object(gh, "run", launched), quiet() as out:
            code = bm.main(shlex.split(line)[2:] + ["--dry-run"])
        self.assertEqual(code, 0, out.getvalue())
        printed = [json.loads(text.strip()) for text in out.getvalue().splitlines()
                   if text.startswith("  {")]
        boxes = [bm._box(box[:3], box[3:]) for box in args.box]
        self.assertEqual(printed, bm.seeded_steps(boxes, then=then, wait=args.wait))
        self.assertEqual(sum(1 for step in printed if step["op"] == "random_tick_abs"), 2)
        self.assertIn(f"seeded: 3 boxes in {OVERWORLD}, 1 file seeded, 0 puts, "
                      f"{len(then)} steps after them, a wait of 20 ticks", out.getvalue())
        self.assertTrue(out.getvalue().endswith("a dry run: nothing run, nothing written\n"))
        self.assertEqual(_listing(world), listing)

    def test_the_shows_steps_refuse_what_the_run_cannot_take(self):
        """In this code's words: a machine turned; a show holding fewer
        rockets in a dispenser than the run fires from it; a farm scenario
        with no growth followed by a wait for a harvest the run reads; and
        a scenario with no single hold between a pull and the push back."""
        given = shows_copy(self.directory)
        measures = bm.shows_measures(given)
        turned = dict(given["note sequencer"], placed=SHOW_RULES["note sequencer"].turned(
            Frame((-490, 72, 22), "east")))
        with self.assertRaises(NBTError) as caught:
            bm._sequencer_steps(turned, measures["note sequencer"], [], [], [])
        self.assertIn("the note sequencer's steps are its rule's, in the cells of the "
                      "unturned machine", str(caught.exception))
        with mock.patch.object(bm, "SHOWS_PULLS", 17), \
                self.assertRaises(NBTError) as caught:
            bm._show_steps(given["firework show"], {key: 1 for key in (
                "shot_4", "off_4", *(f"{w}{p}_4" for p in range(2, 18)
                                     for w in ("shot", "off")))}, [], [], [], [])
        self.assertEqual(str(caught.exception), "the firework show fires 17 rockets from "
                                                "every dispenser, and one holds 16")
        (harvest,) = SHOW_RULES["bamboo farm"].scenarios()
        bare = Scenario("harvest", tuple(step for step in harvest.steps
                                         if not isinstance(step, Grow)))
        with mock.patch.object(BambooFarm, "scenarios", lambda self: (bare,)), \
                self.assertRaises(NBTError) as caught:
            bm._farm_steps(given["bamboo farm"], measures["bamboo farm"], [], [], [], [])
        self.assertEqual(str(caught.exception), (
            "the bamboo farm scenario harvest has no growth followed by a wait, or no "
            "chest count with a window, for each of the 2 harvests the shows' run reads"))
        (play,) = SHOW_RULES["note sequencer"].scenarios()
        held = Scenario("play", play.steps + (Wait(11),))
        with mock.patch.object(NoteSequencer, "scenarios", lambda self: (held,)), \
                self.assertRaises(NBTError) as caught:
            bm._sequencer_steps(given["note sequencer"], measures["note sequencer"],
                                [], [], [])
        self.assertEqual(str(caught.exception), (
            "the note sequencer scenario play waits [10, 11] between a pull and the "
            "push back, and the shows' run holds its lever one length of ticks"))

    def test_a_machine_written_below_run_is_refused_naming_its_family(self):
        real = Builder.machine

        def lowered(builder, placed, **kwargs):
            result = real(builder, placed, **kwargs)
            result.proof = result.proof._replace(level="static")
            return result

        world = os.path.join(self.directory, "world")
        with mock.patch.object(Builder, "machine", lowered), \
                self.assertRaises(NBTError) as caught:
            bm.shows_world(world)
        self.assertTrue(str(caught.exception).startswith(
            "the note sequencer machine was written at static, "), str(caught.exception))
        self.assertTrue(str(caught.exception).endswith(
            f"and the shows' seeded run is asked only of a machine written at run: vendor "
            f"its family first (python tools/probe_machines.py --version "
            f"{proven.GAME_VERSION} --family notes)"))

    def test_a_farm_at_a_seamed_site_or_a_taken_one_is_refused_before_a_write(self):
        """Before any machine is written: the farm at a seamed site, its
        origin checked by ``scenario.site_class``, naming the shifts onto an
        interior one; and the show's box over the sequencer's. Nothing of
        any machine is written."""
        at = dict(bm.SHOWS_AT)
        seamed = (-500, 71, 0)
        placed = SHOW_RULES["bamboo farm"].at(*seamed)
        low, high = placed.box(volume=False)
        size = tuple(b - a + 1 for a, b in zip(low, high))
        self.assertIsNone(sc.site_class(placed.corner(), size))
        self.assertIsNotNone(sc.site_class(SHOW_RULES["bamboo farm"].at(
            *at["bamboo farm"]).corner(), size))
        shifts = ", ".join(str(shift)
                           for shift in sc.nearest_interior(placed.corner(), size)[:3])
        cases = (
            ({"bamboo farm": seamed},
             (f"the bamboo farm machine holds dust or a piston and stands at "
              f"{seamed}, a seamed site, and every such machine of the shows' world "
              f"stands at an interior hash class: shift it by one of {shifts}",)),
            ({"firework show": (-485, 72, 22)},
             ("the firework show machine's box", "overlaps the note sequencer machine's")))
        for count, (moved, words) in enumerate(cases):
            sites = tuple((label, moved.get(label, at[label])) for label, _ in bm.SHOWS_AT)
            world = os.path.join(self.directory, f"world{count}")
            with self.subTest(moved=moved):
                with mock.patch.object(bm, "SHOWS_AT", sites), \
                        self.assertRaises(NBTError) as caught:
                    bm.shows_world(world)
                for word in words:
                    self.assertIn(word, str(caught.exception))
                save = MinecraftSave.load(world)
                for label, site in bm.SHOWS_AT:
                    self.assertTrue(all(
                        save.get_block(*cell, dimension=OVERWORLD).name in AIR_IDS
                        for cell in SHOW_RULES[label].at(*site).world_cells()), label)

    def test_what_finish_finds_is_refused_and_nothing_is_saved(self):
        """What ``finish()`` finds -- a block the game will not keep, a
        machine fault, a farm not at rest, a finding not judged of no
        machine's, and one of the sequencer's, which may leave none -- is
        refused in this code's words, and nothing is saved."""
        real = Builder.finish

        def finding(builder, *args, **kwargs):
            found = real(builder, *args, **kwargs)
            found.unsupported.append("a torch on air")
            found.machines.append("a lamp unlit")
            found.machines_unjudged.append("a cell nobody judged")
            found.machines_unjudged.append(
                "machine 'note sequencer': not judged: net start: elsewhere")
            found.machines_not_at_rest.append("machine 'bamboo farm': a stroke out")
            return found

        world = os.path.join(self.directory, "world")
        with mock.patch.object(Builder, "finish", finding), \
                self.assertRaises(NBTError) as caught:
            bm.shows_world(world)
        self.assertTrue(str(caught.exception).startswith(
            "finish() found what a shows' world must not hold: the game will not keep "
            "a torch on air; a machine fault: a lamp unlit; not at rest: machine "
            "'bamboo farm': a stroke out; not judged: a cell nobody judged; not judged: "
            "machine 'note sequencer': not judged: net start: elsewhere"),
            str(caught.exception))
        save = MinecraftSave.load(world)
        for label, at in bm.SHOWS_AT:
            self.assertTrue(all(save.get_block(*cell).name == "minecraft:air"
                                for cell in SHOW_RULES[label].at(*at).world_cells()), label)

    def test_a_directory_that_holds_something_or_another_option_is_refused(self):
        with open(os.path.join(self.directory, "keep.txt"), "w", encoding="utf-8") as handle:
            handle.write("kept")
        listing = _listing(self.directory)
        code, out, made = self.make_shows(self.directory)
        self.assertEqual(code, 2, out)
        self.assertIn(f"refused: {self.directory} is there and is not empty: the "
                      f"shows' world is made in a new directory", out)
        self.assertEqual(made.call_args_list, [])
        self.assertEqual(_listing(self.directory), listing)
        new = os.path.join(self.directory, "new")
        for more in (["--seeded"], ["--wait", "100"], [self.directory],
                     ["--make-lifts", new]):
            with self.subTest(more=more), quiet(), \
                    contextlib.redirect_stderr(io.StringIO()) as err:
                with self.assertRaises(SystemExit) as stopped:
                    bm.main(["--make-shows", new, *more])
                self.assertEqual(stopped.exception.code, 2)
                self.assertIn("makes a world and goes with nothing else",
                              err.getvalue())
            self.assertFalse(os.path.exists(new))


_HARVESTS: dict = {}


def _harvests_made() -> tuple:
    """``(listing, given)``, made once a process, with
    ``_HARVESTS["calls"]`` what each ``Builder.machine`` call of the making
    was handed: whether its Builder has a worksite's guard, and its
    ``name=``, ``allow_destruction=`` and ``walk=``."""
    if not _HARVESTS:
        made = tempfile.mkdtemp(prefix="bench-harvests-made-")
        calls = []
        real = Builder.machine

        def recorded(builder, placed, **kwargs):
            calls.append((builder.guard is not None, kwargs.get("name"),
                          kwargs.get("allow_destruction"), kwargs.get("walk")))
            return real(builder, placed, **kwargs)

        try:
            world = os.path.join(made, "world")
            with mock.patch.object(Builder, "machine", recorded):
                given = bm.harvests_world(world)
            _HARVESTS["made"] = (_listing(world), given)
            _HARVESTS["calls"] = tuple(calls)
        finally:
            shutil.rmtree(made, ignore_errors=True)
    return _HARVESTS["made"]


def harvests_copy(directory) -> dict:
    """The harvests' world, as ``bm.harvests_world`` makes it under the
    shipped tables, written into ``directory``, and what that call gave;
    made once a process and written out afresh for every caller."""
    (folders, files), given = _harvests_made()
    for folder in folders:
        os.makedirs(os.path.join(directory, folder), exist_ok=True)
    for relative, data in files:
        with open(os.path.join(directory, relative), "wb") as handle:
            handle.write(data)
    return given


#: The rule each machine of the harvests' world is, by label, and the
#: proof it is written at and the hash class it stands at.
HARVEST_MACHINES = {"lift of 2": (DropperElevator(2), "run", 1),
                    "lift of 5": (DropperElevator(5), "tiled", 5),
                    "row of 3": (PistonHarvester(3), "run", 4),
                    "row of 6": (PistonHarvester(6), "tiled", 3)}


def _within(cell, box) -> bool:
    low, high = box
    return all(low[k] <= cell[k] <= high[k] for k in range(3))


class HarvestsWorldTests(unittest.TestCase):
    """``harvests_world`` and ``--make-harvests``, under the shipped tables,
    which hold the droppers and harvesters verdicts: the dropper elevator
    of 2 units at ``run`` and of 5 at ``tiled``, the piston harvester of 3
    plants at ``run`` and of 6 at ``tiled``, each written by a plain
    Builder at an interior site checked before anything is written, in air
    and apart; ``finish()`` leaving every machine cell as written, each
    verifying clean as its rule; each lift read as three boxes, its whole
    box at ``first`` and ``last`` alone; the ``--seeded`` command printed --
    each lift fed 16 ingots, its chest read holding 15 and then 16 a tick
    apart at its rule's arithmetic, then stopped, every dropper read
    untriggered and empty and its clock's box the same as at ``first``;
    each row cut as written, read out and cut, and its chest held to ``2 n``
    to ``4 n`` wart by ``--holds-between`` -- taken by the bench's own
    readers of each argument, and its dry form planned with no game; and
    refused as the writer refuses, or in this code's words."""

    def setUp(self):
        self.directory = tempfile.mkdtemp(prefix="bench-harvests-")
        self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)

    def test_each_is_written_at_its_proof_at_an_interior_site(self):
        """Each machine is written by ``Builder.machine`` from a plain
        Builder under its label, its walk left out, the lift of 2 units and
        the row of 3 at ``run``, the lift of 5 and the row of 6 at
        ``tiled``, each catalog sample or the same rule in its casing; each
        at an interior hash class, 1, 5, 4 and 3; the boxes three cells
        apart or more, in the one region file a run seeds, 16 blocks or
        more inside the padding; only the machines' nets left not judged;
        the cells each run works named; and each lift read at every read as
        its clock's box, which holds the clock's 27 cells and no other cell
        of the lift, and its column, its whole box read only at the ends."""
        world = os.path.join(self.directory, "world")
        given = harvests_copy(world)
        self.assertEqual(_HARVESTS["calls"], tuple(
            (False, label, None, False) for label in HARVEST_MACHINES))
        self.assertEqual(list(given), list(HARVEST_MACHINES))
        self.assertEqual(list(given), [label for label, _ in bm.HARVESTS_AT])
        families = {"lift of 2": "droppers", "lift of 5": "droppers",
                    "row of 3": "harvesters", "row of 6": "harvesters"}
        left = {"lift of 2": 8, "lift of 5": 17, "row of 3": 3, "row of 6": 6}
        for label, at in bm.HARVESTS_AT:
            with self.subTest(machine=label):
                made = given[label]
                rule, level, index = HARVEST_MACHINES[label]
                entry = next(e for e in catalog.RULES if e.rule == type(rule).__name__)
                self.assertEqual(made["label"], label)
                self.assertEqual(made["rule"], rule)
                self.assertEqual(made["rule"] in catalog.samples(entry), level == "run")
                self.assertEqual(made["family"], families[label])
                self.assertEqual(entry.family, families[label])
                self.assertEqual(made["placed"], rule.at(*at))
                self.assertFalse(made["placed"].destructive)
                self.assertEqual(made["result"].proof.level, level)
                self.assertEqual(bm.HARVESTS_LEVELS[label], level)
                self.assertEqual(made["box"], made["placed"].box())
                low, high = made["placed"].box(volume=False)
                size = tuple(b - a + 1 for a, b in zip(low, high))
                site = hash_class(made["placed"].corner(), size)
                self.assertTrue(made["positional"])
                self.assertTrue(site.interior)
                self.assertEqual(made["site"], site.index)
                self.assertEqual(made["site"], index)
                prefix = f"machine {label!r}: not judged: net "
                for line in made["unjudged"]:
                    self.assertTrue(line.startswith(prefix), line)
                self.assertEqual(sorted(bm._passage_finding(line, made)
                                        for line in made["unjudged"]),
                                 ["net"] * left[label])
                (x0, _, z0), (x1, _, z1) = made["box"]
                self.assertEqual((x0 >> 9, x1 >> 9, z0 >> 9, z1 >> 9), (-1, -1, 0, 0))
                (px0, _, pz0), (px1, _, pz1) = bm.HARVESTS_PADDING
                self.assertGreaterEqual(x0 - 16, px0)
                self.assertLessEqual(x1 + 16, px1)
                self.assertGreaterEqual(z0 - 16, pz0)
                self.assertLessEqual(z1 + 16, pz1)
                placed = made["placed"]
                if isinstance(rule, DropperElevator):
                    self.assertEqual(made["cells"], {
                        "lever": placed.world_cell(rule.LEVER),
                        "bottom": placed.world_cell(rule.BOTTOM),
                        "droppers": tuple(placed.world_cell(c) for c in rule.droppers),
                        "chest": placed.world_cell(rule.chest)})
                    self.assertEqual(len(made["cells"]["droppers"]), rule.height)
                    clock, column = made["read"]
                    self.assertEqual(column, (made["cells"]["bottom"],
                                              made["cells"]["chest"]))
                    cells = placed.world_cells()
                    inside = {cell for cell in cells if _within(cell, clock)}
                    self.assertEqual(len(inside), 27)
                    self.assertEqual((tuple(min(c[k] for c in inside) for k in range(3)),
                                      tuple(max(c[k] for c in inside) for k in range(3))),
                                     clock)
                    self.assertTrue(_within(made["cells"]["lever"], clock))
                    self.assertTrue(all(_within(cell, made["box"])
                                        for box in made["read"] for cell in box))
                    self.assertEqual([cell for cell in cells if _within(cell, column)],
                                     [*made["cells"]["droppers"], made["cells"]["chest"]])
                else:
                    self.assertEqual(made["cells"], {
                        "lever": placed.world_cell(rule.lever),
                        "plants": tuple(placed.world_cell(c) for c in rule.plants),
                        "pistons": tuple(placed.world_cell(c) for c in rule.pistons),
                        "hoppers": tuple(placed.world_cell(c) for c in rule.hoppers),
                        "chest": placed.world_cell(rule.chest)})
                    self.assertEqual(len(made["cells"]["plants"]), rule.count)
                    self.assertEqual(made["read"], (made["box"],))
        boxes = [given[label]["box"] for label, _ in bm.HARVESTS_AT]
        for i, (a0, a1) in enumerate(boxes):
            for b0, b1 in boxes[i + 1:]:
                apart = max(max(b0[k] - a1[k], a0[k] - b1[k]) - 1 for k in range(3))
                self.assertGreaterEqual(apart, 3, (a0, a1, b0, b1))
        self.assertEqual(bm.harvests_boxes(given), (
            [box for label, _ in bm.HARVESTS_AT for box in given[label]["read"]],
            [given["lift of 2"]["box"], given["lift of 5"]["box"]]))
        self.assertEqual(list_worksites(world), [])
        save = MinecraftSave.load(world)
        self.assertEqual(bm.seed_files(save, boxes, OVERWORLD),
                         [os.path.join("dimensions", "minecraft", "overworld", "region",
                                       "r.-1.0.mca")])

    def test_each_stands_as_written_and_verifies_clean(self):
        """Read back from what was saved, every cell of each box is the state
        the circuit settled, air where it writes none; every dropper, chest
        and hopper holds nothing, and the row's plants stand ripe; no entity
        in any box; and each verifies clean as its rule, at rest and as it
        stands."""
        given = harvests_copy(self.directory)
        save = MinecraftSave.load(self.directory)
        dim = save.dimension(OVERWORLD)
        for label, _ in bm.HARVESTS_AT:
            placed = given[label]["placed"]
            low, high = given[label]["box"]
            written = placed.world_cells()
            cells = given[label]["cells"]
            with self.subTest(machine=label):
                for y in range(low[1], high[1] + 1):
                    for z in range(low[2], high[2] + 1):
                        for x in range(low[0], high[0] + 1):
                            standing = save.get_block(x, y, z, dimension=OVERWORLD)
                            self.assertEqual(standing.canonical(),
                                             written.get((x, y, z), _AIR).canonical(),
                                             (x, y, z))
                stored = {}
                for chunk in bm._chunks(low, high):
                    found, unplaced = bm._stored_block_entities(dim, chunk, low, high)
                    self.assertEqual(unplaced, [])
                    stored.update(found)
                if "droppers" in cells:
                    self.assertEqual(set(stored), {*cells["droppers"], cells["chest"]})
                else:
                    self.assertEqual(set(stored), {*cells["hoppers"], cells["chest"]})
                    for cell in cells["plants"]:
                        self.assertEqual(str(save.get_block(*cell, dimension=OVERWORLD)),
                                         f"{stock.WART}[age=3]")
                for cell, tag in stored.items():
                    self.assertEqual(list(tag.get("Items") or []), [], cell)
                self.assertEqual(save.entities_in(low, high, dimension=OVERWORLD).entities,
                                 [])
                self.assertEqual(placed.verify(save, dimension=OVERWORLD, at_rest=True), [])
                self.assertEqual(placed.verify(save, dimension=OVERWORLD), [])

    def test_the_measures_are_the_arithmetic_and_the_vendored_records(self):
        """Each lift's measures are its rule's ``arithmetic()``, the lift of 2
        units' the vendored record of its layout facing south to the tick;
        the row of 3 plants' ripe round still 3 ticks after each throw, its
        vendored record's, and the row of 6's its rule's own; refused, in
        this code's words, where the row's family is not vendored."""
        given = harvests_copy(self.directory)
        measures = bm.harvests_measures(given)
        self.assertEqual(measures, {
            "lift of 2": {"first": 56, "all": 236, "stopped": 54},
            "lift of 5": {"first": 128, "all": 308, "stopped": 126},
            "row of 3": {"cut_2": 3, "back_2": 3},
            "row of 6": {"cut_2": 3, "back_2": 3}})
        for label in ("lift of 2", "lift of 5"):
            height = HARVEST_MACHINES[label][0].height
            self.assertEqual(measures[label]["all"], 8 * height + 188)
        for label, family, name in (("lift of 2", "droppers", "lift"),
                                    ("row of 3", "harvesters", "harvest")):
            pin = HARVEST_MACHINES[label][0].circuit().layout_digest()
            (record,) = [record for record in sc.read_cases(
                os.path.join(_ROOT, "fixtures", "machines", f"{family}.json"))
                if record.pin == pin and record.scenario_name == name
                and (record.facing, record.mirrored) == ("south", False)]
            self.assertEqual(measures[label],
                             {key: record.measures[key] for key in measures[label]})
        empty = os.path.join(self.directory, "fixtures")
        os.makedirs(empty)
        with mock.patch.object(bm, "_FIXTURES", empty), \
                self.assertRaises(NBTError) as caught:
            bm.harvests_measures(given)
        self.assertEqual(str(caught.exception), (
            f"fixtures/machines/harvesters.json is not there: the family has not been "
            f"vendored, so no measure of it is known (python tools/probe_machines.py "
            f"--version {proven.GAME_VERSION} --family harvesters)"))

    def make_harvests(self, *more):
        # The world is made before ``harvests_world`` is patched, or the
        # mock's ``harvests_copy`` would call the mock again.
        _harvests_made()
        with quiet() as out, mock.patch.object(bm, "harvests_world",
                                               side_effect=harvests_copy) as made:
            code = bm.main(["--make-harvests", *more])
        return code, out.getvalue(), made

    def printed(self):
        """``(world, given, args, then, out)``: the harvests' world written
        to a directory, and the command ``--make-harvests`` printed for it,
        read by the bench's own parser and ``--then`` reader."""
        world = os.path.join(self.directory, "made")
        code, out, made = self.make_harvests(world)
        self.assertEqual(code, 0, out)
        self.assertEqual(made.call_args_list, [mock.call(world)])
        given = harvests_copy(os.path.join(self.directory, "again"))
        (line,) = [line.strip() for line in out.splitlines()
                   if line.strip().startswith("python tools/bench_machine.py")]
        self.assertEqual(line, bm.harvests_command(world, given,
                                                   bm.harvests_measures(given)))
        parser = bm._parser()
        args = parser.parse_args(shlex.split(line)[2:])
        return world, given, args, bm._then(args.then, parser), out

    def test_make_harvests_lifts_and_cuts_in_place(self):
        """The printed command: each lift's clock and column a ``--box`` and
        its whole box a ``--box-ends``, each row's box a ``--box``; 16 iron
        ingots put in each lift's bottom dropper's first slot; each lift's
        lever used, its chest read holding 15 of the ingots and of any at
        ``8 H + 188 - 1`` and 16 a tick later, the lever used again and the
        lift read after its ``stopped`` window, ``8 H + 26``, every dropper
        untriggered and empty and the clock's box as at ``first``, and as
        at ``last``; each row's lever used and the row read at 3, every
        piston extended, used again and read at 3, every plant cell air,
        then read after the scenario's wait, ``60 + 40 n``, its chest
        holding ``2 n`` to ``4 n`` wart and of any, every hopper empty; at
        ``last`` each lift's chest 16 ingots and every dropper and hopper
        empty; a wait of 20; vendored at ``harvests.json``. No verb but
        use, wait and read; every use, count, range and expectation in a
        box the run reads at that read."""
        world, given, args, then, out = self.printed()
        names = bm.read_names(then)
        parser = bm._parser()
        boxes = [bm._box(box[:3], box[3:]) for box in args.box]
        ends = [bm._box(box[:3], box[3:]) for box in args.box_ends]
        self.assertEqual((args.world, args.seeded, args.vendor, args.wait),
                         (world, True, bm.HARVESTS_VENDOR, bm.SEEDED_WAIT))
        self.assertEqual(args.vendor, "fixtures/machines/seeded/harvests.json")
        self.assertEqual(os.path.normpath(os.path.join(_ROOT, args.vendor)),
                         os.path.normpath(os.path.join(SEEDED_DIR, "harvests.json")))
        self.assertEqual((boxes, ends), bm.harvests_boxes(given))
        self.assertEqual(len(boxes), 6)
        self.assertEqual(ends, [given["lift of 2"]["box"], given["lift of 5"]["box"]])
        self.assertEqual({verb for verb, _ in then}, {"use", "wait", "read"})
        ingot, wart = stock.SORTED_FIRST, stock.WART
        self.assertEqual(bm._puts(args.put), [
            (given[label]["cells"]["bottom"], ingot, 16, 0)
            for label in ("lift of 2", "lift of 5")])
        self.assertEqual(bm.HARVESTS_OFFSET, 0)
        wanted_then = []
        for label, prefix in (("lift of 2", "lift2"), ("lift of 5", "lift5")):
            height = HARVEST_MACHINES[label][0].height
            lever = given[label]["cells"]["lever"]
            wanted_then += [("use", lever), ("wait", 8 * height + 187),
                            ("read", f"{prefix}_1"), ("wait", 1), ("read", f"{prefix}_2"),
                            ("use", lever), ("wait", 8 * height + 26),
                            ("read", f"{prefix}_3")]
        for label, prefix in (("row of 3", "row3"), ("row of 6", "row6")):
            count = HARVEST_MACHINES[label][0].count
            lever = given[label]["cells"]["lever"]
            wanted_then += [("use", lever), ("wait", 3), ("read", f"{prefix}_1"),
                            ("use", lever), ("wait", 3), ("read", f"{prefix}_2"),
                            ("wait", 60 + 40 * count), ("read", f"{prefix}_3")]
        self.assertEqual(then, wanted_then)
        found = {}
        for name, cell, state in bm._expects(args.expect, names, parser):
            found.setdefault(name, {})[cell] = str(state)
        wanted = {}
        for label, prefix in (("lift of 2", "lift2"), ("lift of 5", "lift5")):
            wanted[f"{prefix}_3"] = {cell: "minecraft:dropper[triggered=false]"
                                     for cell in given[label]["cells"]["droppers"]}
        for label, prefix in (("row of 3", "row3"), ("row of 6", "row6")):
            cells = given[label]["cells"]
            wanted[f"{prefix}_1"] = {cell: "minecraft:piston[extended=true]"
                                     for cell in cells["pistons"]}
            wanted[f"{prefix}_2"] = {cell: "minecraft:air" for cell in cells["plants"]}
        self.assertEqual(found, wanted)
        counts = bm._holds_at(args.holds_at, names, parser)
        wanted_counts = []
        for label, prefix in (("lift of 2", "lift2"), ("lift of 5", "lift5")):
            chest = given[label]["cells"]["chest"]
            wanted_counts += [(f"{prefix}_1", chest, ingot, 15),
                              (f"{prefix}_1", chest, None, 15),
                              (f"{prefix}_2", chest, ingot, 16),
                              (f"{prefix}_2", chest, None, 16)]
            wanted_counts += [(f"{prefix}_3", cell, None, 0)
                              for cell in given[label]["cells"]["droppers"]]
        for label, prefix in (("row of 3", "row3"), ("row of 6", "row6")):
            wanted_counts += [(f"{prefix}_3", cell, None, 0)
                              for cell in given[label]["cells"]["hoppers"]]
        self.assertEqual(counts, wanted_counts)
        ranges = bm._holds_between(args.holds_between, names, parser)
        wanted_ranges = []
        for label, prefix in (("row of 3", "row3"), ("row of 6", "row6")):
            count = HARVEST_MACHINES[label][0].count
            chest = given[label]["cells"]["chest"]
            wanted_ranges += [(f"{prefix}_3", chest, wart, 2 * count, 4 * count),
                              (f"{prefix}_3", chest, None, 2 * count, 4 * count)]
        self.assertEqual(ranges, wanted_ranges)
        holds = bm._holds(args.holds)
        wanted_holds = []
        for label in ("lift of 2", "lift of 5"):
            cells = given[label]["cells"]
            wanted_holds += [(cells["chest"], ingot, 16), (cells["chest"], None, 16)]
            wanted_holds += [(cell, None, 0) for cell in cells["droppers"]]
        for label in ("row of 3", "row of 6"):
            wanted_holds += [(cell, None, 0) for cell in given[label]["cells"]["hoppers"]]
        self.assertEqual(holds, wanted_holds)
        same = bm._sames(args.same, names, parser)
        self.assertEqual(same, [("first", "lift2_3", boxes[0]),
                                ("first", "last", boxes[0]),
                                ("first", "lift5_3", boxes[2]),
                                ("first", "last", boxes[2])])
        uses = [value for verb, value in then if verb == "use"]
        self.assertTrue(all(bm._box_index(boxes, cell) is not None for cell in uses))
        for name, cell, _ in bm._expects(args.expect, names, parser):
            self.assertIsNotNone(bm._read_index(boxes, ends, name, cell), (name, cell))
        for name, cell, *_ in (*counts, *ranges):
            self.assertIsNotNone(bm._read_index(boxes, ends, name, cell), (name, cell))
        for cell, *_ in holds:
            self.assertIsNotNone(bm._read_index(boxes, ends, "last", cell), cell)
        self.assertIn("the lift of 2 at run, the lift of 5 at tiled, the row of 3 at "
                      "run, the row of 6 at tiled; finish() found nothing it refuses, and "
                      "left 34 findings not judged", out)
        self.assertIn("hash class 1; its rule's arithmetic first 56, all 236, stopped "
                      "54 ticks; 8 findings not judged", out)
        self.assertIn("hash class 3; its rule's own cut_2 3, back_2 3 ticks; 6 findings "
                      "not judged", out)
        self.assertNotIn("HARVESTS_OFFSET", out)

    def test_the_offset_moves_both_lifts_reads_and_nothing_else(self):
        """:data:`bm.HARVESTS_OFFSET` moves each lift's two chest reads by
        its ticks, the wait between them a tick, and nothing of the rows;
        the printed command says so; a read it would move to the pull or
        before it is refused, naming the lift."""
        given = harvests_copy(self.directory)
        measures = bm.harvests_measures(given)
        (_, then, *rest) = bm.harvests_steps(given, measures)
        with mock.patch.object(bm, "HARVESTS_OFFSET", 2):
            (_, moved, *still) = bm.harvests_steps(given, measures)
        self.assertEqual(still, rest)
        changed = [(a, b) for a, b in zip(then, moved) if a != b]
        self.assertEqual(changed, [(("wait", 235), ("wait", 237)),
                                   (("wait", 307), ("wait", 309))])
        with mock.patch.object(bm, "HARVESTS_OFFSET", -235), \
                self.assertRaises(NBTError) as caught:
            bm.harvests_steps(given, measures)
        self.assertEqual(str(caught.exception), (
            "the lift of 2's chest would be read 0 ticks after the pull, and a read "
            "comes 1 tick after it or later"))
        _harvests_made()
        world = os.path.join(self.directory, "offset")
        with quiet() as out, mock.patch.object(bm, "harvests_world",
                                               side_effect=harvests_copy), \
                mock.patch.object(bm, "HARVESTS_OFFSET", 1):
            code = bm.main(["--make-harvests", world])
        self.assertEqual(code, 0, out.getvalue())
        self.assertIn("each lift's chest is read +1 ticks from its arithmetic "
                      "(HARVESTS_OFFSET)", out.getvalue())

    def test_the_dry_form_of_the_printed_command_plans_without_a_game(self):
        """The printed command with ``--dry-run``, the installed game's
        version patched to the shipped table's: exit 0, every step of
        :func:`bm.seeded_steps` printed, the two lifts' whole boxes read
        only at the ends, and nothing launched or written."""
        world, given, args, then, _ = self.printed()
        line = bm.harvests_command(world, given, bm.harvests_measures(given))
        listing = _listing(world)

        def launched(*_, **__):
            raise AssertionError("a dry run launched the game")

        with mock.patch.object(pm, "read_version", return_value=dict(VERSION)), \
                mock.patch.object(gh, "run", launched), quiet() as out:
            code = bm.main(shlex.split(line)[2:] + ["--dry-run"])
        self.assertEqual(code, 0, out.getvalue())
        printed = [json.loads(text.strip()) for text in out.getvalue().splitlines()
                   if text.startswith("  {")]
        boxes, ends = bm.harvests_boxes(given)
        self.assertEqual(printed, bm.seeded_steps(boxes, then=then, wait=args.wait,
                                                  puts=bm._puts(args.put), ends=ends))
        self.assertIn(f"seeded: 8 boxes (2 read only first and last) in {OVERWORLD}, "
                      f"1 file seeded, 2 puts, {len(then)} steps after them, a wait of "
                      f"20 ticks", out.getvalue())
        self.assertTrue(out.getvalue().endswith("a dry run: nothing run, nothing written\n"))
        self.assertEqual(_listing(world), listing)

    def test_the_harvests_steps_refuse_what_the_run_cannot_take(self):
        """In this code's words: a lift or a row turned; a lift's scenario
        with no stopped window; a row's scenario with no ripe range."""
        given = harvests_copy(self.directory)
        measures = bm.harvests_measures(given)
        for label in ("lift of 2", "row of 3"):
            rule = HARVEST_MACHINES[label][0]
            turned = dict(given[label], placed=rule.turned(Frame((-495, 72, 22), "east")))
            with self.subTest(label=label), self.assertRaises(NBTError) as caught:
                bm.harvests_steps(dict(given, **{label: turned}), measures)
            self.assertIn(f"the {label}'s steps are its rule's, in the cells of the "
                          f"unturned machine", str(caught.exception))
        lift = next(scenario for scenario in HARVEST_MACHINES["lift of 2"][0].scenarios()
                    if scenario.name == "lift")
        bare = Scenario("lift", tuple(step for step in lift.steps
                                      if not isinstance(step, Still)))
        with mock.patch.object(DropperElevator, "scenarios", lambda self: (bare,)), \
                self.assertRaises(NBTError) as caught:
            bm.harvests_steps(given, measures)
        self.assertEqual(str(caught.exception), (
            "the lift of 2 scenario lift has no one put, no all count of the whole put "
            "or no stopped window for the harvests' run to ask"))
        (harvest,) = HARVEST_MACHINES["row of 3"][0].scenarios()
        bare = Scenario("harvest", tuple(step for step in harvest.steps
                                         if not (isinstance(step, Holds)
                                                 and step.name == "ripe")))
        with mock.patch.object(PistonHarvester, "scenarios", lambda self: (bare,)), \
                self.assertRaises(NBTError) as caught:
            bm.harvests_steps(given, measures)
        self.assertEqual(str(caught.exception), (
            "the row of 3 scenario harvest has no counted count, no ripe range or no "
            "wait before it for the harvests' run to ask"))

    def test_a_machine_written_at_another_proof_is_refused_naming_its_family(self):
        real = Builder.machine

        def lowered(builder, placed, **kwargs):
            result = real(builder, placed, **kwargs)
            if kwargs.get("name") == "lift of 5":
                result.proof = result.proof._replace(level="run")
            return result

        world = os.path.join(self.directory, "world")
        with mock.patch.object(Builder, "machine", lowered), \
                self.assertRaises(NBTError) as caught:
            bm.harvests_world(world)
        self.assertTrue(str(caught.exception).startswith(
            "the lift of 5 machine was written at run, "), str(caught.exception))
        self.assertTrue(str(caught.exception).endswith(
            f", and the harvests' seeded run asks it of the game only written at tiled: "
            f"vendor its family first (python tools/probe_machines.py --version "
            f"{proven.GAME_VERSION} --family droppers)"), str(caught.exception))
        # Nothing of the lift of 5 or after it is written.
        save = MinecraftSave.load(world)
        for label, at in bm.HARVESTS_AT[1:]:
            self.assertTrue(all(save.get_block(*cell).name in AIR_IDS
                                for cell in HARVEST_MACHINES[label][0].at(
                                    *at).world_cells()), label)

    def test_a_seamed_site_or_a_taken_one_is_refused_before_a_write(self):
        """Before any machine is written: the lift of 5 at a seamed site,
        its origin checked by ``scenario.site_class``, naming the shifts onto
        an interior one; and the row of 6's box over the row of 3's. Nothing
        of any machine is written."""
        at = dict(bm.HARVESTS_AT)
        rule = HARVEST_MACHINES["lift of 5"][0]
        # A seamed origin for the lift of 5: its box's low corner carries
        # across a multiple of 2^16 in the hash's low bits.
        size = tuple(b - a + 1 for a, b in zip(*rule.at(0, 0, 0).box(volume=False)))
        seamed = next((x, 72, z) for z in range(0, 64) for x in range(-480, -470)
                      if sc.site_class(rule.at(x, 72, z).corner(), size) is None)
        placed = rule.at(*seamed)
        shifts = ", ".join(str(shift)
                           for shift in sc.nearest_interior(placed.corner(), size)[:3])
        cases = (
            ({"lift of 5": seamed},
             (f"the lift of 5 machine holds dust or a piston and stands at {seamed}, a "
              f"seamed site, and every such machine of the harvests' world stands at an "
              f"interior hash class: shift it by one of {shifts}",)),
            ({"row of 6": (-499, 72, 36)},
             ("the row of 6 machine's box", "overlaps the row of 3 machine's")))
        for count, (moved, words) in enumerate(cases):
            sites = tuple((label, moved.get(label, at[label]))
                          for label, _ in bm.HARVESTS_AT)
            world = os.path.join(self.directory, f"world{count}")
            with self.subTest(moved=moved):
                with mock.patch.object(bm, "HARVESTS_AT", sites), \
                        self.assertRaises(NBTError) as caught:
                    bm.harvests_world(world)
                for word in words:
                    self.assertIn(word, str(caught.exception))
                save = MinecraftSave.load(world)
                for label, site in bm.HARVESTS_AT:
                    self.assertTrue(all(
                        save.get_block(*cell, dimension=OVERWORLD).name in AIR_IDS
                        for cell in HARVEST_MACHINES[label][0].at(*site).world_cells()),
                        label)

    def test_what_finish_finds_is_refused_and_nothing_is_saved(self):
        """What ``finish()`` finds -- a block the game will not keep, a
        machine fault, one not at rest, a finding not judged of no
        machine's, and one of a lift's that is no net -- is refused in this
        code's words, and nothing is saved."""
        real = Builder.finish

        def finding(builder, *args, **kwargs):
            found = real(builder, *args, **kwargs)
            found.unsupported.append("a torch on air")
            found.machines.append("a lamp unlit")
            found.machines_unjudged.append("a cell nobody judged")
            found.machines_unjudged.append(
                "machine 'lift of 2': not judged: the walk from its stand")
            found.machines_not_at_rest.append("machine 'row of 3': a stroke out")
            return found

        world = os.path.join(self.directory, "world")
        with mock.patch.object(Builder, "finish", finding), \
                self.assertRaises(NBTError) as caught:
            bm.harvests_world(world)
        self.assertTrue(str(caught.exception).startswith(
            "finish() found what a harvests' world must not hold: the game will not "
            "keep a torch on air; a machine fault: a lamp unlit; not at rest: machine "
            "'row of 3': a stroke out; not judged: a cell nobody judged; not judged: "
            "machine 'lift of 2': not judged: the walk from its stand"),
            str(caught.exception))
        save = MinecraftSave.load(world)
        for label, at in bm.HARVESTS_AT:
            self.assertTrue(all(save.get_block(*cell).name in AIR_IDS
                                for cell in HARVEST_MACHINES[label][0].at(
                                    *at).world_cells()), label)

    def test_a_rule_the_catalog_lacks_is_refused_by_name(self):
        """``harvest_rule`` refuses a rule with no catalog entry as an
        ``NBTError`` naming it, never a bare ``StopIteration``."""
        with mock.patch.object(catalog, "RULES", ()):
            with self.assertRaises(NBTError) as caught:
                bm.harvest_rule("lift of 2")
        self.assertIn("the catalog has no entry for DropperElevator", str(caught.exception))

    def test_a_directory_that_holds_something_or_another_option_is_refused(self):
        with open(os.path.join(self.directory, "keep.txt"), "w", encoding="utf-8") as handle:
            handle.write("kept")
        listing = _listing(self.directory)
        code, out, made = self.make_harvests(self.directory)
        self.assertEqual(code, 2, out)
        self.assertIn(f"refused: {self.directory} is there and is not empty: the "
                      f"harvests' world is made in a new directory", out)
        self.assertEqual(made.call_args_list, [])
        self.assertEqual(_listing(self.directory), listing)
        new = os.path.join(self.directory, "new")
        for more in (["--seeded"], ["--wait", "100"], [self.directory],
                     ["--away"],
                     ["--holds-between", "last", "1", "2", "3", "any", "0", "1"]):
            with self.subTest(more=more), quiet(), \
                    contextlib.redirect_stderr(io.StringIO()) as err:
                with self.assertRaises(SystemExit) as stopped:
                    bm.main(["--make-harvests", new, *more])
                self.assertEqual(stopped.exception.code, 2)
                self.assertIn("--make-harvests makes a world and goes with nothing else",
                              err.getvalue())
            self.assertFalse(os.path.exists(new))


# -- --entity-at, --mover and --same-blocks (group 10's G6) -------------------


#: A cart station of 1 unit and a librarian stall laid in a stone scene, the
#: home stop of the one and the villager's cell of the other, local.
ASK_STATION = CartStation(1)
ASK_HALL = TradingHall(("librarian",))
ASK_STATION_AT = (0, FLOOR + 1, 0)
ASK_HALL_AT = (0, FLOOR + 1, 8)


class EntityAskTests(MachineSceneCase):
    """``--entity-at``, ``--mover`` and ``--same-blocks`` judged by
    ``seeded_faults`` over canned entity reads: a stone scene with a cart
    station of 1 unit and a librarian stall laid in it by ``Builder.stamp``,
    the cart at its home stop and the villager unemployed in its stall, and
    the driver's result where the game held both as stored, a read named
    ``back`` among its steps; each test changes only its own copy. What is
    asked is read off the entity reads every seeded run takes: the driver
    is asked nothing new."""

    @classmethod
    def setUpClass(cls):
        cls.directory, cls.save = stone_scene(
            SimpleNamespace(addCleanup=cls.addClassCleanup))
        cls.station = laid(cls.save, ASK_STATION.circuit(), ASK_STATION_AT)
        cls.hall = laid(cls.save, ASK_HALL.circuit(), ASK_HALL_AT)
        cls.boxes = [cls.station.box(), cls.hall.box()]
        cls.then = [("read", "back")]
        cls.stored = json.dumps(with_reads(game_result(cls.save, cls.boxes), 2,
                                           cls.then))
        cls.home = cls.station.world_cell(ASK_STATION.HOME)
        cls.away = cls.station.world_cell(ASK_STATION.away)
        (cls.stall,) = (cls.hall.world_cell(cell) for cell in ASK_HALL.stalls)
        cls.cart = ASK_STATION.cart
        cls.villager = craft_contents.Occupant.villager("plains").kind

    def setUp(self):
        self.result = json.loads(self.stored)

    def faults(self, result=None, **asked):
        return bm.seeded_faults(result or self.result, self.save, self.boxes,
                                then=self.then, **asked)

    def changed(self, read, ident, change, result=None):
        """``result`` (``self.result``) with the one ``ident`` of each entity
        read of the read ``read`` changed by ``change(tag, entry, entities)``,
        the rest as it was: ``first`` the entity reads at events 1 and 2,
        ``back`` at 3 and 4, ``last`` at 5 and 6."""
        found = json.loads(json.dumps(result or self.result))
        events = {"first": (1, 2), "back": (3, 4), "last": (5, 6)}[read]
        hits = 0
        for index in events:
            event = found["events"][index]
            self.assertEqual(event["op"], "entities_abs")
            for entry in list(event["entities"]):
                if entry["id"] == ident:
                    tag = parse_snbt(entry["nbt"])
                    change(tag, entry, event["entities"])
                    if entry.get("nbt") is not None:
                        entry["nbt"] = to_snbt(tag)
                    hits += 1
        self.assertEqual(hits, 1)
        return found

    @staticmethod
    def shifted(dx, dy=0.0, dz=0.0):
        def change(tag, entry, entities):
            x, y, z = (float(v) for v in tag["Pos"])
            tag["Pos"] = TagList([TagDouble(x + dx), TagDouble(y + dy), TagDouble(z + dz)],
                                 element_type=TAG_DOUBLE)
            entry["pos"] = [x + dx, y + dy, z + dz]
        return change

    @staticmethod
    def employed(word):
        def change(tag, entry, entities):
            tag["VillagerData"]["profession"] = TagString(
                craft_contents.profession_id(word))
        return change

    def at(self, cell, kind, *, read="back", resting=False, paths=()):
        return [(read, cell, kind, resting, tuple(paths))]

    def test_one_entity_in_its_cell_is_found_and_asked(self):
        """One cart resting at home and one villager in its stall, in the
        read named among the steps and in the run's own first and last: each
        asked finds nothing, the villager's profession asked at the path the
        game saves it at; the scene as stored finds nothing unasked."""
        self.assertEqual(self.faults(), [])
        none = (("VillagerData.profession", craft_contents.profession_id("none")),)
        asked = [*self.at(self.home, self.cart, resting=True),
                 *self.at(self.stall, self.villager, paths=none),
                 *self.at(self.home, self.cart, read="first", resting=True),
                 *self.at(self.stall, self.villager, read="last",
                          paths=(("VillagerData.level", "1"),))]
        self.assertEqual(self.faults(entities_at=asked), [])

    def test_a_cell_holding_none_is_found(self):
        """A cart asked at the away stop, where none stands, and the villager
        asked at its stall in a read that holds it no more, are each found;
        so is a kind the cell does not hold."""
        def gone(tag, entry, entities):
            entities.remove(entry)
            entry["nbt"] = None

        result = self.changed("back", self.villager, gone)
        self.assertEqual(self.faults(result, entities_at=[
            *self.at(self.away, self.cart, resting=True),
            *self.at(self.stall, self.villager),
            *self.at(self.home, self.villager)]), [
            f"{self.away}: --entity-at asks one {self.cart} in the read back, and the "
            f"game's back entity read holds none there",
            f"{self.stall}: --entity-at asks one {self.villager} in the read back, and "
            f"the game's back entity read holds none there",
            f"{self.home}: --entity-at asks one {self.villager} in the read back, and "
            f"the game's back entity read holds none there"])

    def test_two_in_the_cell_are_found(self):
        """A second cart in the home stop's cell, another entity, is found
        as two; the one read twice, as an entity whose box meets two boxes
        is, is counted once."""
        def doubled(tag, entry, entities):
            other = parse_snbt(entry["nbt"])
            other["CustomName"] = TagString("second")
            entities.append({"id": entry["id"], "pos": entry["pos"],
                             "nbt": to_snbt(other)})

        asked = self.at(self.home, self.cart, resting=True)
        result = self.changed("back", self.cart, doubled)
        self.assertEqual(self.faults(result, entities_at=asked), [
            f"{self.home}: --entity-at asks one {self.cart} in the read back, and the "
            f"game's back entity read holds 2 there"])
        result = json.loads(json.dumps(self.result))
        cart_read = result["events"][3]
        result["events"][4]["entities"] += json.loads(json.dumps(cart_read["entities"]))
        self.assertEqual(bm._entity_at_faults(
            bm._entity_reads(result, self.boxes, bm.read_names(self.then))[0],
            self.boxes, asked), [])

    def test_a_moving_one_is_found_where_resting_is_asked(self):
        """A cart whose horizontal ``Motion`` is not nothing is found moving
        where ``resting`` is asked, and not where it is not; a fall alone,
        the ``Motion`` every standing mob carries, is resting, as the
        driver's own rule has it."""
        def rolling(tag, entry, entities):
            tag["Motion"] = TagList([TagDouble(0.2), TagDouble(0.0), TagDouble(0.0)],
                                    element_type=TAG_DOUBLE)

        def falling(tag, entry, entities):
            tag["Motion"] = TagList([TagDouble(0.0), TagDouble(-0.0784), TagDouble(0.0)],
                                    element_type=TAG_DOUBLE)

        result = self.changed("back", self.cart, rolling)
        self.assertEqual(self.faults(result, entities_at=self.at(
            self.home, self.cart, resting=True)), [
            f"{self.home}: --entity-at asks one {self.cart} in the read back, resting, "
            f"and the game's back entity read holds one there moving, its Motion "
            f"[0.2d,0.0d,0.0d]"])
        self.assertEqual(self.faults(result, entities_at=self.at(self.home, self.cart)),
                         [])
        self.assertEqual(self.faults(self.changed("back", self.cart, falling),
                                     entities_at=self.at(self.home, self.cart,
                                                         resting=True)), [])

    def test_a_wrong_profession_is_found_and_the_right_one_holds(self):
        """The villager asked to be a librarian while it holds none is found,
        naming what it holds; once the read holds it a librarian, nothing is
        found; a path it holds nothing at is found as that."""
        librarian = (("VillagerData.profession",
                      craft_contents.profession_id("librarian")),)
        self.assertEqual(self.faults(entities_at=self.at(
            self.stall, self.villager, paths=librarian)), [
            f"{self.stall}: --entity-at asks one {self.villager} in the read back with "
            f"VillagerData.profession {craft_contents.profession_id('librarian')}, and "
            f"the game's back entity read holds one there with VillagerData.profession "
            f"{craft_contents.profession_id('none')}"])
        result = self.changed("back", self.villager, self.employed("librarian"))
        self.assertEqual(self.faults(result, entities_at=self.at(
            self.stall, self.villager, paths=librarian)), [])
        self.assertEqual(self.faults(result, entities_at=self.at(
            self.stall, self.villager, paths=(("VillagerData.trade", "x"),))), [
            f"{self.stall}: --entity-at asks one {self.villager} in the read back with "
            f"VillagerData.trade x, and the game's back entity read holds one there "
            f"with nothing at VillagerData.trade"])
        # A first read where it was already employed is no fault of the
        # first and last reads' rule: its profession is play.
        self.assertEqual(self.faults(self.changed("first", self.villager,
                                                  self.employed("librarian"))), [])

    def test_one_off_center_in_its_cell_is_in_it(self):
        """A cart resting 0.45 east of its cell's center, or 0.49 west of it
        -- short of its end block, or off-center after a late press -- is in
        its stop; one a whole block east is not, and is found."""
        asked = self.at(self.home, self.cart, resting=True)
        for dx in (0.45, -0.49):
            with self.subTest(dx=dx):
                self.assertEqual(self.faults(self.changed("back", self.cart,
                                                          self.shifted(dx)),
                                             entities_at=asked), [])
        self.assertEqual(self.faults(self.changed("back", self.cart, self.shifted(1.0)),
                                     entities_at=asked), [
            f"{self.home}: --entity-at asks one {self.cart} in the read back, and the "
            f"game's back entity read holds none there"])

    def test_one_the_game_would_not_save_or_whose_text_does_not_read_is_found(self):
        def unsaved(tag, entry, entities):
            entry["nbt"] = None

        def torn(tag, entry, entities):
            entry["nbt"] = None
            entry["torn"] = True

        result = self.changed("back", self.cart, unsaved)
        self.assertEqual(self.faults(result, entities_at=self.at(self.home, self.cart)), [
            f"{self.home}: --entity-at asks one {self.cart} in the read back, and the "
            f"game's back entity read holds one there that the game would not save"])
        result = self.changed("back", self.cart, torn)
        for entry in result["events"][3]["entities"]:
            if entry.pop("torn", False):
                entry["nbt"] = "{Pos:[1.5d"
        found = self.faults(result, entities_at=self.at(self.home, self.cart))
        self.assertEqual(len(found), 1, found)
        self.assertTrue(found[0].startswith(
            f"{self.home}: --entity-at asks one {self.cart} in the read back, and the "
            f"game's back entity read holds one there whose text does not read: "), found)

    def test_a_read_not_taken_or_a_cell_in_no_box_is_found(self):
        outside = (9000, FLOOR, 9000)
        self.assertEqual(self.faults(entities_at=[
            ("never", self.home, self.cart, False, ()),
            ("back", outside, self.cart, False, ())]), [
            "--entity-at asks the read 'never', which the run's steps do not take: its "
            "reads are first, back, last",
            f"{outside}: --entity-at asks the read back of a cell in no box"])

    def test_a_mover_found_at_its_second_cell_holds(self):
        """The cart the world stores at home, found in the last read resting
        short of its block in the away stop's cell: without ``--mover`` it is
        found gone from home, and the cart at away found unstored; with it,
        nothing, its first read still asked at home."""
        moved = self.changed("last", self.cart, self.shifted(
            self.away[0] - self.home[0] - 0.14))
        mover = [(self.cart, self.home, self.away)]
        self.assertEqual(self.faults(moved), [
            f"{self.home}: the world stores a {self.cart} there, and the game's last "
            f"entity read holds none there",
            f"{self.away}: the game's last entity read holds a {self.cart} there, which "
            f"the world does not store"])
        self.assertEqual(self.faults(moved, movers=mover), [])
        # The first read is held to the cell it was stored in, mover or not.
        first_away = self.changed("first", self.cart, self.shifted(
            self.away[0] - self.home[0]), moved)
        self.assertIn(f"{self.home}: the world stores a {self.cart} there, and the "
                      f"game's first entity read holds none there",
                      self.faults(first_away, movers=mover))

    def test_a_mover_at_neither_cell_or_left_home_is_found(self):
        """The cart found in the last read at a rail between the stops, or
        still at home, where ``--mover`` asks it at away, is found as missing
        at away, and the cart where it stands as unstored."""
        mover = [(self.cart, self.home, self.away)]
        between = (self.home[0] + 3, self.home[1], self.home[2])
        moved = self.changed("last", self.cart, self.shifted(3.0))
        self.assertEqual(self.faults(moved, movers=mover), [
            f"{self.home}: the world stores a {self.cart} there, which --mover asks at "
            f"{self.away} in the last read, and the game's last entity read holds none "
            f"at {self.away}",
            f"{between}: the game's last entity read holds a {self.cart} there, which "
            f"the world does not store"])
        self.assertEqual(self.faults(movers=mover), [
            f"{self.home}: the world stores a {self.cart} there, which --mover asks at "
            f"{self.away} in the last read, and the game's last entity read holds none "
            f"at {self.away}",
            f"{self.home}: the game's last entity read holds a {self.cart} there, which "
            f"the world does not store"])

    def test_a_mover_with_other_contents_is_found(self):
        """The cart found at away reading otherwise than it was stored -- a
        name given it, which no cart is written with -- is found, naming
        both readings; a mover asked of a cell the world stores none of its
        kind in is found as that."""
        def renamed(tag, entry, entities):
            tag["CustomName"] = TagString("away")

        moved = self.changed("last", self.cart, lambda tag, entry, entities: (
            self.shifted(self.away[0] - self.home[0])(tag, entry, entities),
            renamed(tag, entry, entities)))
        stored = craft_contents.Occupant.minecart("plain")
        found_tag = None
        for entry in moved["events"][5]["entities"]:
            found_tag = parse_snbt(entry["nbt"])
        found = craft_contents.Occupant.read(found_tag, DV).occupant
        self.assertNotEqual(found, stored)
        self.assertEqual(self.faults(moved, movers=[(self.cart, self.home, self.away)]), [
            f"{self.away}: the world stores {stored.describe()} at {self.home}, which "
            f"--mover asks here in the last read, and the game's last entity read holds "
            f"{found.describe()} here"])
        self.assertEqual(self.faults(movers=[(self.villager, self.home, self.away)]), [
            f"--mover asks the {self.villager} the world stores at {self.home} at "
            f"{self.away} in the last read, and the world stores none at {self.home} in "
            f"a box the run read"])

    def test_a_mover_is_refused_before_a_run_where_it_cannot_be_asked(self):
        """``mover_faults``, asked before anything is seeded: the cart from
        home to away is askable; the two cells one, a second cell outside
        the box that holds the first, a first cell in no box, a kind the
        world does not store there and a cell named twice are refused, in
        words; and so is a second box, overlapping the station's, that
        holds one of the two cells and not the other, either way round,
        since its own last read would find a trip made as asked a fault."""
        station_box = self.boxes[0]
        low, high = station_box
        outside = (high[0] + 5, high[1], high[2])
        self.assertEqual(bm.mover_faults(self.save, self.boxes,
                                         [(self.cart, self.home, self.away)]), [])
        nowhere = (9000, FLOOR, 9000)
        self.assertEqual(bm.mover_faults(self.save, self.boxes, [
            (self.cart, self.home, self.home),
            (self.cart, nowhere, self.away)]), [
            f"--mover {self.cart} from {self.home} to {self.home}: the two cells are "
            f"one, and an entity that stays in its cell is the rule without --mover",
            f"--mover {self.cart} from {nowhere} to {self.away}: {nowhere} lies in no "
            f"box"])
        self.assertEqual(bm.mover_faults(self.save, self.boxes,
                                         [(self.cart, self.home, outside)]), [
            f"--mover {self.cart} from {self.home} to {outside}: {outside} lies outside "
            f"the box {low}..{high} that holds {self.home}, where the entity is read"])
        self.assertEqual(bm.mover_faults(self.save, self.boxes,
                                         [(self.villager, self.home, self.away)]), [
            f"--mover {self.villager} from {self.home} to {self.away}: the world stores "
            f"none of {self.villager} there, and --mover asks one"])
        twice = [(self.cart, self.home, self.away),
                 (self.cart, self.home, (self.away[0] - 1, *self.away[1:]))]
        self.assertEqual(len(bm.mover_faults(self.save, self.boxes, twice)), 2)
        for end in (self.home, self.away):
            with self.subTest(second_box_round=end):
                small = (tuple(c - 1 for c in end), tuple(c + 1 for c in end))
                other = self.away if end == self.home else self.home
                if end == self.home:
                    words = (f"{self.away} lies outside the box {small[0]}..{small[1]} "
                             f"that holds {self.home}, where the entity is read")
                else:
                    words = (f"{self.home} lies outside the box {small[0]}..{small[1]} "
                             f"that holds {self.away}, which would read the entity "
                             f"there as one the world does not store")
                self.assertFalse(bm._inside(other, *small))
                self.assertEqual(bm.mover_faults(self.save, [station_box, small],
                                                 [(self.cart, self.home, self.away)]), [
                    f"--mover {self.cart} from {self.home} to {self.away}: {words}"])

    def test_same_blocks_leaves_the_entities_to_their_own_rules(self):
        """A cart back home 0.01 short of where it was written: ``--same``
        finds the box otherwise, its text moved; ``--same-blocks`` finds
        nothing; a rail powered in the last read is found by both, the
        second in its own name."""
        moved = self.changed("last", self.cart, self.shifted(-0.01))
        station_box = self.boxes[0]
        low, high = station_box
        self.assertEqual(self.faults(moved), [])
        found = self.faults(moved, same=[("first", "last", station_box)])
        self.assertEqual(len(found), 1)
        self.assertIn(f"a {self.cart} in first that last does not hold as it stood",
                      found[0])
        self.assertEqual(self.faults(moved, same_blocks=[("first", "last", station_box)]),
                         [])
        powered = json.loads(json.dumps(moved))
        was = bm._snapshot_cells(powered["snapshots"]["last_0"])[self.away]
        now = was.replace("powered=false", "powered=true")
        self.assertNotEqual(now, was)
        with_cell(powered["snapshots"]["last_0"], self.away, now)
        self.assertEqual(self.faults(powered, same_blocks=[("first", "last", station_box)]),
                         [f"the box {low}..{high} in the read last is not as in the read "
                          f"first: {self.away} {was} in first, {now} in last"])
        elsewhere = ((9000, FLOOR, 9000), (9001, FLOOR, 9001))
        self.assertEqual(self.faults(same_blocks=[("first", "last", elsewhere)]), [
            f"--same-blocks asks of the box {elsewhere[0]}..{elsewhere[1]}, which the "
            f"run did not read"])
        self.assertEqual(self.faults(same_blocks=[("first", "nope", station_box)]), [
            "--same-blocks asks the read 'nope', which the run's steps do not take: its "
            "reads are first, back, last"])


class EntityAskArgumentTests(MachineSceneCase):
    """The three options as the command line reads them, and ``main
    --seeded`` over a fake harness with them: what each reader takes and
    refuses, what is refused before anything is seeded, and a run held by
    them."""

    def parse(self, *argv):
        parser = bm._parser()
        return parser, parser.parse_args(list(argv))

    def test_the_entity_at_reader_takes_resting_and_paths(self):
        parser, args = self.parse(
            "world", "--seeded", "--entity-at", "back", "1", "2", "3", "minecraft:minecart",
            "resting", "--entity-at", "last", "4", "5", "6", "villager",
            "VillagerData.profession=minecraft:librarian", "VillagerData.level=1")
        self.assertEqual(bm._entities_at(args.entity_at, ("first", "back", "last"), parser), [
            ("back", (1, 2, 3), "minecraft:minecart", True, ()),
            ("last", (4, 5, 6), "minecraft:villager", False,
             (("VillagerData.profession", "minecraft:librarian"),
              ("VillagerData.level", "1")))])
        parser, args = self.parse("world", "--seeded", "--mover", "minecart",
                                  "1", "2", "3", "7", "2", "3")
        self.assertEqual(bm._movers(args.mover),
                         [("minecraft:minecart", (1, 2, 3), (7, 2, 3))])

    def test_the_readers_refuse_what_they_cannot_take(self):
        names = ("first", "last")
        for given, words in (
                (["never", "1", "2", "3", "minecart"], "names the read 'never'"),
                (["last", "1", "2", "3"], "takes NAME X Y Z TYPE"),
                (["last", "1", "2", "3", "minecart", "still"], "comes resting or PATH=VALUE"),
                (["last", "1", "2", "3", "minecart", "a..b=1"], "comes resting or PATH=VALUE"),
                (["last", "1", "2", "3", "minecart", "resting", "resting"],
                 "names resting twice"),
                (["last", "1", "2", "3", "minecart", "a=1", "a=2"], "names the path a twice")):
            with self.subTest(given=given), \
                    contextlib.redirect_stderr(io.StringIO()) as err, \
                    self.assertRaises(SystemExit):
                parser, args = self.parse("world", "--seeded", "--entity-at", *given)
                bm._entities_at(args.entity_at, names, parser)
            self.assertIn(words, err.getvalue())
        parser, args = self.parse("world", "--seeded", "--entity-at", "last", "1", "2",
                                  "3", "minecraft:villagr")
        with self.assertRaises(NBTError):
            bm._entities_at(args.entity_at, names, parser)
        parser, args = self.parse("world", "--seeded", "--mover", "minecraft:villagr",
                                  "1", "2", "3", "4", "5", "6")
        with self.assertRaises(NBTError):
            bm._movers(args.mover)
        for flag, more in (("--entity-at", ["last", "1", "2", "3", "minecart"]),
                           ("--mover", ["minecart", "1", "2", "3", "4", "5", "6"]),
                           ("--same-blocks", ["first", "last", "1", "2", "3", "4", "5",
                                              "6"])):
            with self.subTest(flag=flag), \
                    contextlib.redirect_stderr(io.StringIO()) as err, \
                    self.assertRaises(SystemExit):
                bm.main(["--schematic", "x.schem", flag, *more])
            self.assertIn(f"{flag} goes with --seeded", err.getvalue())

    def test_a_seeded_run_asks_them_and_refuses_what_it_cannot_ask(self):
        """``main --seeded`` with an ``--entity-at`` and a ``--mover`` over a
        station whose cart the fake game sends away: held, it says every
        entity asked is where it stands; an ``--entity-at`` of a cell in no
        box, and a ``--mover`` from a cell holding none of its kind, are
        refused before anything is seeded."""
        directory, save = self.scene()
        station = laid(save, ASK_STATION.circuit(), ASK_STATION_AT)
        save.save()
        home = station.world_cell(ASK_STATION.HOME)
        away = station.world_cell(ASK_STATION.away)
        cart = ASK_STATION.cart
        low, high = station.box()
        handed = []

        def run(cases, version="26.4.1", *, seed=None, keep=False, **_):
            (case,) = cases
            handed.append(case.steps)
            result = game_result(save, [station.box()])
            last = result["events"][2]
            for entry in last["entities"]:
                tag = parse_snbt(entry["nbt"])
                x, y, z = (float(v) for v in tag["Pos"])
                x += away[0] - home[0] - 0.14
                tag["Pos"] = TagList([TagDouble(x), TagDouble(y), TagDouble(z)],
                                     element_type=TAG_DOUBLE)
                entry["nbt"], entry["pos"] = to_snbt(tag), [x, y, z]
            return gh.HarnessRun(returncode=0, seconds=0.0, workdir="",
                                 results={case.id: [result]})

        def main(*more):
            with mock.patch.object(pm, "read_version", return_value=dict(VERSION)), \
                    mock.patch.object(gh, "run", run), quiet() as out:
                code = bm.main([directory, "--seeded", "--box", *(str(v) for v in low),
                                *(str(v) for v in high), *more])
            return code, out.getvalue()

        code, out = main("--entity-at", "last", *(str(v) for v in away), cart, "resting",
                         "--mover", cart, *(str(v) for v in home), *(str(v) for v in away),
                         "--same-blocks", "first", "last", *(str(v) for v in low),
                         *(str(v) for v in high))
        self.assertEqual(code, 0, out)
        self.assertIn("every count, block and sameness asked is held, and every entity "
                      "asked where it stands", out)
        # The driver is asked nothing new: the steps are a run's with none.
        self.assertEqual([step["op"] for step in handed[-1]], [
            "force_abs", "player_abs", "await_ticking", "snapshot_abs", "entities_abs",
            "wait", "snapshot_abs", "entities_abs"])
        code, out = main("--entity-at", "last", *(str(v) for v in away), cart)
        self.assertEqual(code, 1, out)
        self.assertIn(f"{home}: the world stores a {cart} there, and the game's last "
                      f"entity read holds none there", out)
        before = len(handed)
        code, out = main("--entity-at", "last", "9000", str(FLOOR), "9000", cart)
        self.assertEqual(code, 2, out)
        self.assertIn(f"refused: --entity-at last at (9000, {FLOOR}, 9000): the cell "
                      f"lies in no box", out)
        code, out = main("--mover", cart, *(str(v) for v in away), *(str(v) for v in home))
        self.assertEqual(code, 2, out)
        self.assertIn(f"refused: --mover {cart} from {away} to {home}: the world stores "
                      f"none of {cart} there, and --mover asks one", out)
        self.assertEqual(len(handed), before)


_STALLS: dict = {}


def _stalls_made() -> tuple:
    """``(listing, given)``, made once a process, with ``_STALLS["calls"]``
    what each ``Builder.machine`` call of the making was handed: whether its
    Builder has a worksite's guard, and its ``name=``,
    ``allow_destruction=`` and ``walk=``."""
    if not _STALLS:
        made = tempfile.mkdtemp(prefix="bench-stalls-made-")
        calls = []
        real = Builder.machine

        def recorded(builder, placed, **kwargs):
            calls.append((builder.guard is not None, kwargs.get("name"),
                          kwargs.get("allow_destruction"), kwargs.get("walk")))
            return real(builder, placed, **kwargs)

        try:
            world = os.path.join(made, "world")
            with mock.patch.object(Builder, "machine", recorded):
                given = bm.stalls_world(world)
            _STALLS["made"] = (_listing(world), given)
            _STALLS["calls"] = tuple(calls)
        finally:
            shutil.rmtree(made, ignore_errors=True)
    return _STALLS["made"]


def stalls_copy(directory) -> dict:
    """The stalls' world, as ``bm.stalls_world`` makes it under the shipped
    tables, written into ``directory``, and what that call gave; made once a
    process and written out afresh for every caller."""
    (folders, files), given = _stalls_made()
    for folder in folders:
        os.makedirs(os.path.join(directory, folder), exist_ok=True)
    for relative, data in files:
        with open(os.path.join(directory, relative), "wb") as handle:
            handle.write(data)
    return given


#: The rule each machine of the stalls' world is, by label, and the proof
#: it is written at.
STALL_MACHINES = {
    "station of 3": (CartStation(3), "run"),
    "station of 6": (CartStation(6), "tiled"),
    "hall of twelve": (TradingHall(TradingHall.TWELVE), "run"),
    "row of 5": (TradingHall(("librarian",) * 5), "tiled")}


class StallsWorldTests(unittest.TestCase):
    """``stalls_world`` and ``--make-stalls``, under the shipped tables,
    which hold the stations and halls verdicts: the cart station of 3 at
    ``run`` and of 6 at ``tiled``, the hall of the twelve at ``run`` and a
    librarian row of 5 at ``tiled``, each written by a plain Builder in air
    and apart, its cart at home and its villagers unemployed; the
    ``--seeded`` command printed -- the halls waited and read twice, every
    stall asked its villager and its profession by ``--entity-at``, each
    station's home button pressed and its cart asked resting at away, the
    station of 3's away button pressed and its cart asked resting at home,
    the station of 6's left at away by ``--mover``, every box's blocks the
    same at ``last`` as at ``first`` by ``--same-blocks`` -- read by the
    bench's own readers, and its dry form planned with no game; and refused
    as the writer refuses, or in this code's words."""

    def setUp(self):
        self.directory = tempfile.mkdtemp(prefix="bench-stalls-")
        self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)

    def test_each_is_written_at_its_proof_apart_with_what_finish_leaves(self):
        """Each machine is written by ``Builder.machine`` from a plain
        Builder under its label, its walk left out, at the proof of
        :data:`STALL_MACHINES`, the catalog's own sample where it is
        ``run``; none positional; its cart written at its home stop; the
        boxes three cells or more apart in the one region file, 16 blocks or
        more inside the padding; and only what :data:`bm.STALLS_LEFT` names
        left not judged."""
        world = os.path.join(self.directory, "world")
        given = stalls_copy(world)
        self.assertEqual(_STALLS["calls"], tuple(
            (False, label, None, False) for label in STALL_MACHINES))
        self.assertEqual(list(given), [label for label, _ in bm.STALLS_AT])
        self.assertEqual(list(given), list(STALL_MACHINES))
        boxes = []
        for label, at in bm.STALLS_AT:
            with self.subTest(machine=label):
                made = given[label]
                rule, level = STALL_MACHINES[label]
                entry = next(e for e in catalog.RULES if e.rule == type(rule).__name__)
                self.assertEqual(made["rule"], rule)
                self.assertEqual(made["rule"] in catalog.samples(entry), level == "run")
                self.assertEqual(made["family"], entry.family)
                self.assertEqual(made["placed"], rule.at(*at))
                self.assertEqual(made["result"].proof.level, level)
                self.assertEqual(bm.STALLS_LEVELS[label], level)
                self.assertEqual(made["box"], made["placed"].box())
                self.assertFalse(made["positional"])
                if isinstance(rule, CartStation):
                    self.assertEqual(made["result"].carts,
                                     ((made["cells"]["home"], "written"),))
                    self.assertEqual(made["cells"]["home"],
                                     made["placed"].world_cell(rule.HOME))
                    self.assertEqual(made["cells"]["away"],
                                     made["placed"].world_cell(rule.away))
                else:
                    self.assertEqual(len(made["cells"]["stalls"]), len(rule.professions))
                kinds = {bm._stall_finding(line, made) for line in made["unjudged"]}
                self.assertEqual(kinds, set(bm.STALLS_LEFT[label]))
                low, high = made["box"]
                plow, phigh = bm.STALLS_PADDING
                self.assertTrue(all(plow[i] + 16 <= low[i] and high[i] <= phigh[i] - 16
                                    for i in (0, 2)))
                self.assertTrue(-512 <= low[0] and high[0] < 0 and 0 <= low[2]
                                and high[2] < 512)
                boxes.append(made["box"])
        for i, (low, high) in enumerate(boxes):
            for other_low, other_high in boxes[i + 1:]:
                self.assertTrue(any(high[a] + 3 <= other_low[a] or other_high[a] + 3 <= low[a]
                                    for a in (0, 1, 2)))
        save = MinecraftSave.load(world)
        for label in ("station of 3", "station of 6"):
            home = given[label]["cells"]["home"]
            carts = save.entities_in(home, home, ids="minecart")
            self.assertEqual(len(carts), 1, label)

    def make_stalls(self, *more):
        _stalls_made()
        with quiet() as out, mock.patch.object(bm, "stalls_world",
                                               side_effect=stalls_copy) as made:
            code = bm.main(["--make-stalls", *more])
        return code, out.getvalue(), made

    def printed(self):
        world = os.path.join(self.directory, "made")
        code, out, made = self.make_stalls(world)
        self.assertEqual(code, 0, out)
        self.assertEqual(made.call_args_list, [mock.call(world)])
        given = stalls_copy(os.path.join(self.directory, "again"))
        (line,) = [line.strip() for line in out.splitlines()
                   if line.strip().startswith("python tools/bench_machine.py")]
        self.assertEqual(line, bm.stalls_command(world, given, bm.stalls_measures(given)))
        parser = bm._parser()
        args = parser.parse_args(shlex.split(line)[2:])
        return world, given, args, bm._then(args.then, parser), out

    def test_make_stalls_sends_the_carts_and_asks_the_villagers(self):
        """The printed command: each machine's box a ``--box``; the halls'
        two waits, 400 and 600, their scenario's, each followed by a read;
        the station of 3's home button pressed, a wait of its bound less the
        button's hold, the cart asked resting at away, its away button
        pressed and the cart asked resting at home; the station of 6's home
        button pressed and the cart asked resting at away, there at
        ``last`` too, and found there by ``--mover``; every stall of both
        halls asked its villager of its profession at both reads; every box
        ``--same-blocks`` first to last; a wait of 20; vendored at
        ``stalls.json``. No verb but press, wait and read."""
        world, given, args, then, out = self.printed()
        names = bm.read_names(then)
        parser = bm._parser()
        boxes = [bm._box(box[:3], box[3:]) for box in args.box]
        self.assertEqual((args.world, args.seeded, args.vendor, args.wait),
                         (world, True, bm.STALLS_VENDOR, bm.SEEDED_WAIT))
        self.assertEqual(args.vendor, "fixtures/machines/seeded/stalls.json")
        self.assertEqual(boxes, bm.stalls_boxes(given))
        self.assertFalse(args.box_ends)
        self.assertEqual({verb for verb, _ in then}, {"press", "wait", "read"})
        st3, st6 = (given[label] for label in ("station of 3", "station of 6"))
        bound3, bound6 = st3["rule"].bound, st6["rule"].bound
        self.assertEqual((bound3, bound6), (40 + 6 * 17, 40 + 6 * 32))
        self.assertEqual(then, [
            ("wait", 400), ("read", "halls_1"), ("wait", 600), ("read", "halls_2"),
            ("press", st3["cells"]["home_button"]), ("wait", bound3 - 20),
            ("read", "st3_away"),
            ("press", st3["cells"]["away_button"]), ("wait", bound3 - 20),
            ("read", "st3_home"),
            ("press", st6["cells"]["home_button"]), ("wait", bound6 - 20),
            ("read", "st6_away")])
        measures = bm.stalls_measures(given)
        self.assertLessEqual(measures["station of 3"]["away_0"], bound3)
        self.assertLessEqual(measures["station of 3"]["home_0"], bound3)
        cart = st3["rule"].cart
        asked = bm._entities_at(args.entity_at, names, parser)
        wanted = []
        for label in ("hall of twelve", "row of 5"):
            hall = given[label]
            for read in ("halls_1", "halls_2"):
                for cell, word in zip(hall["cells"]["stalls"], hall["rule"].professions):
                    wanted.append((read, cell, "minecraft:villager", False, (
                        ("VillagerData.profession",
                         craft_contents.profession_id(word)),)))
        wanted += [("st3_away", st3["cells"]["away"], cart, True, ()),
                   ("st3_home", st3["cells"]["home"], cart, True, ()),
                   ("st6_away", st6["cells"]["away"], cart, True, ()),
                   ("last", st6["cells"]["away"], cart, True, ())]
        self.assertEqual(sorted(asked), sorted(wanted))
        self.assertEqual(len(asked), 2 * (12 + 5) + 4)
        self.assertEqual(bm._movers(args.mover),
                         [(cart, st6["cells"]["home"], st6["cells"]["away"])])
        self.assertEqual(sorted(bm._sames(args.same_blocks, names, parser,
                                          "--same-blocks")),
                         sorted(("first", "last", box) for box in boxes))
        for flag in (args.same, args.expect, args.holds_at, args.holds_between,
                     args.put):
            self.assertEqual(flag, [])
        self.assertIn("the station of 3: --box", out)
        self.assertIn("its rule's and its record's bound 142, away_0 ", out)

    def test_the_dry_form_of_the_printed_command_plans_without_a_game(self):
        world, given, args, then, _ = self.printed()
        line = bm.stalls_command(world, given, bm.stalls_measures(given))
        stalls_copy(world)
        listing = _listing(world)

        def launched(*_, **__):
            raise AssertionError("a dry run launched the game")

        with mock.patch.object(pm, "read_version", return_value=dict(VERSION)), \
                mock.patch.object(gh, "run", launched), quiet() as out:
            code = bm.main(shlex.split(line)[2:] + ["--dry-run"])
        self.assertEqual(code, 0, out.getvalue())
        printed = [json.loads(text.strip()) for text in out.getvalue().splitlines()
                   if text.startswith("  {")]
        save = MinecraftSave.load(world)
        buttons = {value: save.get_block(*value, dimension=OVERWORLD)
                   for verb, value in then if verb == "press"}
        self.assertEqual(len(buttons), 3)
        self.assertEqual(printed, bm.seeded_steps(bm.stalls_boxes(given), then=then,
                                                  wait=args.wait, buttons=buttons))
        self.assertIn(f"seeded: 4 boxes in {OVERWORLD}", out.getvalue())
        self.assertIn("a dry run: nothing run, nothing written", out.getvalue())
        self.assertEqual(_listing(world), listing)

    def test_the_stalls_steps_refuse_a_turned_machine(self):
        _, given = _stalls_made()
        turned = dict(given)
        machine = dict(given["station of 3"])
        machine["placed"] = machine["rule"].turned(Frame((-500, 72, 22), "west"))
        turned["station of 3"] = machine
        with self.assertRaises(NBTError) as caught:
            bm.stalls_steps(turned, bm.stalls_measures(given))
        self.assertIn("the station of 3's steps are its rule's", str(caught.exception))

    def test_a_machine_written_at_another_proof_is_refused_naming_its_family(self):
        real = Builder.machine

        def lowered(builder, placed, **kwargs):
            result = real(builder, placed, **kwargs)
            if kwargs.get("name") == "row of 5":
                result.proof = result.proof._replace(level="run")
            return result

        world = os.path.join(self.directory, "world")
        with mock.patch.object(Builder, "machine", lowered), \
                self.assertRaises(NBTError) as caught:
            bm.stalls_world(world)
        self.assertTrue(str(caught.exception).endswith(
            f", and the stalls' seeded run asks it of the game only written at tiled: "
            f"vendor its family first (python tools/probe_machines.py --version "
            f"{proven.GAME_VERSION} --family halls)"), str(caught.exception))

    def test_what_finish_finds_is_refused_and_nothing_is_saved(self):
        real = Builder.finish

        def finding(builder, *args, **kwargs):
            found = real(builder, *args, **kwargs)
            found.machines_unjudged.append(
                "machine 'row of 5': not judged: the walk along its aisle")
            return found

        world = os.path.join(self.directory, "world")
        with mock.patch.object(Builder, "finish", finding), \
                self.assertRaises(NBTError) as caught:
            bm.stalls_world(world)
        self.assertEqual(str(caught.exception),
                         "finish() found what a stalls' world must not hold: not "
                         "judged: machine 'row of 5': not judged: the walk along its "
                         "aisle")
        save = MinecraftSave.load(world)
        for label, at in bm.STALLS_AT:
            self.assertTrue(all(save.get_block(*cell).name in AIR_IDS
                                for cell in STALL_MACHINES[label][0].at(
                                    *at).world_cells()), label)

    def test_a_station_whose_cart_is_not_written_at_home_is_refused(self):
        """The writer saying anything of the station of 6's cart but that it
        wrote it at its home stop refuses the world, naming the stop and
        what the writer said."""
        real = Builder.machine
        said = {}

        def elsewhere(builder, placed, **kwargs):
            result = real(builder, placed, **kwargs)
            if kwargs.get("name") == "station of 6":
                ((home, word),) = result.carts
                said["home"] = home
                result.carts = (((home[0] + 1, *home[1:]), word),)
                said["carts"] = result.carts
            return result

        world = os.path.join(self.directory, "world")
        with mock.patch.object(Builder, "machine", elsewhere), \
                self.assertRaises(NBTError) as caught:
            bm.stalls_world(world)
        self.assertEqual(str(caught.exception),
                         f"the station of 6 machine's cart was to be written at its "
                         f"home stop {said['home']}, and the writer says "
                         f"{said['carts']!r}")

    def test_a_vendored_trip_past_the_bound_is_refused(self):
        """A record of the station of 3 that measures either first trip
        past the rule's bound refuses the measures, naming the trip, its
        ticks and the bound; at the bound itself it is taken."""
        _, given = _stalls_made()
        bound = given["station of 3"]["rule"].bound
        family = given["station of 3"]["family"]
        for late in ("away_0", "home_0"):
            for ticks, refused in ((bound + 1, True), (bound, False)):
                with self.subTest(measure=late, ticks=ticks):
                    measured = {"away_0": 56, "home_0": 57, late: ticks}
                    with mock.patch.object(bm, "_vendored_measures",
                                           return_value=dict(measured)):
                        if not refused:
                            self.assertEqual(
                                bm.stalls_measures(given)["station of 3"][late], ticks)
                            continue
                        with self.assertRaises(NBTError) as caught:
                            bm.stalls_measures(given)
                    self.assertEqual(str(caught.exception),
                                     f"fixtures/machines/{family}.json measures {late} "
                                     f"of the station of 3 as {ticks} ticks, past its "
                                     f"bound of {bound}, which its run reads at")

    def test_a_directory_that_holds_something_or_another_option_is_refused(self):
        with open(os.path.join(self.directory, "keep.txt"), "w", encoding="utf-8") as handle:
            handle.write("kept")
        code, out, made = self.make_stalls(self.directory)
        self.assertEqual(code, 2, out)
        self.assertIn(f"refused: {self.directory} is there and is not empty: the "
                      f"stalls' world is made in a new directory", out)
        self.assertEqual(made.call_args_list, [])
        new = os.path.join(self.directory, "new")
        for more in (["--seeded"], ["--wait", "100"],
                     ["--mover", "minecart", "1", "2", "3", "4", "5", "6"]):
            with self.subTest(more=more), quiet(), \
                    contextlib.redirect_stderr(io.StringIO()) as err:
                with self.assertRaises(SystemExit) as stopped:
                    bm.main(["--make-stalls", new, *more])
                self.assertEqual(stopped.exception.code, 2)
                self.assertIn("--make-stalls makes a world and goes with nothing else",
                              err.getvalue())
            self.assertFalse(os.path.exists(new))


#: The unload station ``--emptied`` is asked of, and the floor block it is
#: laid on in a stone scene: its chest cart written loaded at its home stop.
EMPTY_STATION = UnloadStation(1)
EMPTY_STATION_AT = (0, FLOOR + 1, 6)


class EmptiedTests(MachineSceneCase):
    """``--emptied`` judged by ``seeded_faults`` over canned entity reads: a
    stone scene with an unload station of 1 unit laid in it by
    ``Builder.stamp``, its chest cart loaded at its home stop, and the
    driver's result where the game held it as stored; each test changes
    only its own copy. The cart is held at ``first`` as every stored entity
    is, and at ``last`` by its kind and its place holding nothing; what is
    asked is read off the entity reads every seeded run takes."""

    @classmethod
    def setUpClass(cls):
        cls.directory, cls.save = stone_scene(
            SimpleNamespace(addCleanup=cls.addClassCleanup))
        cls.station = laid(cls.save, EMPTY_STATION.circuit(), EMPTY_STATION_AT)
        cls.boxes = [cls.station.box()]
        cls.stored = json.dumps(game_result(cls.save, cls.boxes))
        cls.home = cls.station.world_cell(EMPTY_STATION.HOME)
        cls.away = cls.station.world_cell(EMPTY_STATION.away)
        cls.cart = EMPTY_STATION.cart
        cls.loaded = craft_contents.Occupant.minecart("chest", EMPTY_STATION.SAMPLE)
        cls.save.save()

    def setUp(self):
        self.result = json.loads(self.stored)

    def faults(self, result=None, **asked):
        return bm.seeded_faults(result or self.result, self.save, self.boxes, **asked)

    def changed(self, read, change, result=None):
        """``result`` (``self.result``) with the cart of the entity read
        ``read`` -- ``first``, event 1, or ``last``, event 2 -- changed by
        ``change(tag, entry)``."""
        found = json.loads(json.dumps(result or self.result))
        event = found["events"][{"first": 1, "last": 2}[read]]
        self.assertEqual(event["op"], "entities_abs")
        (entry,) = [entry for entry in event["entities"] if entry["id"] == self.cart]
        tag = parse_snbt(entry["nbt"])
        change(tag, entry)
        entry["nbt"] = to_snbt(tag)
        return found

    @staticmethod
    def emptied(tag, entry):
        # As the game writes a chest minecart that holds nothing: an empty
        # Items list (seen in the cargo world's development run).
        tag["Items"] = TagList([])

    @staticmethod
    def kept(count):
        def change(tag, entry):
            items = tag["Items"]
            first = items[0]
            first["count"] = TagInt(count)
            tag["Items"] = TagList([first], element_type=items.element_type)
        return change

    @staticmethod
    def moved_by(dx):
        def change(tag, entry):
            x, y, z = (float(v) for v in tag["Pos"])
            tag["Pos"] = TagList([TagDouble(x + dx), TagDouble(y), TagDouble(z)],
                                 element_type=TAG_DOUBLE)
            entry["pos"] = [x + dx, y, z]
        return change

    def test_the_scene_holds_the_cart_loaded_and_unchanged_finds_nothing(self):
        self.assertEqual(craft_contents.Occupant.read(
            parse_snbt(self.result["events"][1]["entities"][0]["nbt"]), DV).occupant,
            self.loaded)
        self.assertEqual(self.faults(), [])

    def test_a_cart_come_home_emptied_is_taken(self):
        """The cart found at ``last`` in its own cell holding nothing: with
        ``--emptied`` nothing is found; without it, the standing rule finds
        it otherwise than stored, as it always has."""
        result = self.changed("last", self.emptied)
        empty = craft_contents.Occupant.minecart("chest")
        self.assertEqual(self.faults(result, emptied=[(self.cart, self.home)]), [])
        self.assertEqual(self.faults(result), [
            f"{self.home}: the world stores {self.loaded.describe()}, and the game's "
            f"last entity read holds {empty.describe()}"])

    def test_one_emptied_and_moved_is_taken_with_mover(self):
        """The cart found at ``last`` at its far stop holding nothing, asked
        there by ``--mover`` and empty by ``--emptied``: nothing found; by
        ``--mover`` alone, found holding otherwise than stored."""
        result = self.changed("last", lambda tag, entry: (
            self.emptied(tag, entry),
            self.moved_by(self.away[0] - self.home[0] - 0.14)(tag, entry)))
        mover = [(self.cart, self.home, self.away)]
        self.assertEqual(self.faults(result, movers=mover,
                                     emptied=[(self.cart, self.home)]), [])
        found = self.faults(result, movers=mover)
        self.assertEqual(len(found), 1, found)
        self.assertTrue(found[0].startswith(
            f"{self.away}: the world stores {self.loaded.describe()} at {self.home}, "
            f"which --mover asks here in the last read"), found)

    def test_one_still_holding_an_item_is_found(self):
        """The cart at home at ``last`` still holding one iron ingot, or its
        whole load: ``--emptied`` finds it, naming what it holds."""
        for count in (1, 16):
            with self.subTest(count=count):
                result = self.changed("last", self.kept(count))
                held = craft_contents.Occupant.minecart(
                    "chest", [craft_contents.Stack(stock.SORTED_FIRST, count)])
                self.assertEqual(self.faults(result, emptied=[(self.cart, self.home)]), [
                    f"{self.home}: --emptied asks the {self.cart} the world stores at "
                    f"{self.home} empty in the last read, and the game's last entity "
                    f"read holds {held.describe()} at {self.home}"])
        self.assertEqual(self.faults(emptied=[(self.cart, self.home)]), [
            f"{self.home}: --emptied asks the {self.cart} the world stores at "
            f"{self.home} empty in the last read, and the game's last entity read "
            f"holds {self.loaded.describe()} at {self.home}"])

    def test_the_first_read_keeps_the_standing_rule(self):
        """A cart found empty already at ``first`` is found as the standing
        rule finds it, ``--emptied`` or not: it holds only at ``last``."""
        result = self.changed("first", self.emptied, self.changed("last", self.emptied))
        found = self.faults(result, emptied=[(self.cart, self.home)])
        self.assertEqual(len(found), 1, found)
        self.assertIn("the game's first entity read holds", found[0])

    def test_one_away_from_its_place_or_unreadable_is_found(self):
        """The cart found empty a block from home with no ``--mover``: found
        gone from home and unstored where it stands. One whose text reads as
        no entity a case here reads -- given a name, which no cart is
        written with -- is found, since what it holds is not counted."""
        result = self.changed("last", lambda tag, entry: (
            self.emptied(tag, entry), self.moved_by(1.0)(tag, entry)))
        beside = (self.home[0] + 1, *self.home[1:])
        self.assertEqual(self.faults(result, emptied=[(self.cart, self.home)]), [
            f"{self.home}: the world stores a {self.cart} there, and the game's last "
            f"entity read holds none there",
            f"{beside}: the game's last entity read holds a {self.cart} there, which "
            f"the world does not store"])

        def named(tag, entry):
            self.emptied(tag, entry)
            tag["CustomName"] = TagString("home")

        result = self.changed("last", named)
        self.assertEqual(self.faults(result, emptied=[(self.cart, self.home)]), [
            f"{self.home}: --emptied asks the {self.cart} the world stores at "
            f"{self.home} empty in the last read, and the game's last entity read "
            f"holds one at {self.home} that reads as no entity a case here reads, so "
            f"what it holds is not counted"])

    def test_a_cell_the_world_stores_none_in_is_found(self):
        self.assertEqual(self.faults(emptied=[(self.cart, self.away)]), [
            f"--emptied asks the {self.cart} the world stores at {self.away} empty in "
            f"the last read, and the world stores none at {self.away} in a box the run "
            f"read"])

    def test_what_cannot_be_asked_is_refused_before_a_run(self):
        """``emptied_faults``, asked before anything is seeded: the loaded
        cart at home is askable; a cell in no box, one holding none of the
        type, a cell named twice, and a cart stored holding nothing are
        refused, in words, a cell named twice once."""
        self.assertEqual(bm.emptied_faults(self.save, self.boxes,
                                           [(self.cart, self.home)]), [])
        nowhere = (9000, FLOOR, 9000)
        hopper_cart = craft_contents.Occupant.minecart("hopper").kind
        self.assertEqual(bm.emptied_faults(self.save, self.boxes, [
            (self.cart, nowhere), (hopper_cart, self.home)]), [
            f"--emptied {self.cart} at {nowhere}: {nowhere} lies in no box",
            f"--emptied {hopper_cart} at {self.home}: the world stores none of "
            f"{hopper_cart} there, and --emptied asks one"])
        self.assertEqual(bm.emptied_faults(self.save, self.boxes, [
            (self.cart, self.home), (self.cart, self.home)]), [
            f"--emptied at {self.home}: {self.home} is named by more than one "
            f"--emptied"])
        directory, save = self.scene()
        empty = craft_contents.Occupant.minecart("chest")
        station = laid(save, Circuit([Part.block((0, -1, 0), "minecraft:stone"),
                                      Part.rail((0, 0, 0), ("east", "west")),
                                      Part.cart((0, 0, 0), kind="chest")],
                                     name="an empty cart", volume={(0, 1, 0): "access"}),
                       EMPTY_STATION_AT)
        cell = station.world_cell((0, 0, 0))
        ((ident, *_, tag),) = save.entities_in(cell, cell, ids=empty.kind).entities
        self.assertEqual(craft_contents.Occupant.read(tag, DV).occupant, empty)
        self.assertEqual(bm.emptied_faults(save, [station.box()], [(self.cart, cell)]), [
            f"--emptied {self.cart} at {cell}: the world stores it holding nothing, "
            f"and an entity that comes back as it is stored is the rule without "
            f"--emptied"])

    def test_the_reader_takes_a_container_cart_and_refuses_any_other(self):
        """``_emptied`` takes a chest and a hopper minecart, by a short name
        too; a plain minecart, a villager and an item frame, which hold no
        items, are refused naming the two that do; a type the game lacks and
        a cell that is no whole number are refused."""
        parser = bm._parser()
        args = parser.parse_args(["world", "--seeded", "--emptied", "chest_minecart",
                                  "1", "2", "3", "--emptied", "minecraft:hopper_minecart",
                                  "4", "5", "6"])
        self.assertEqual(bm._emptied(args.emptied), [
            ("minecraft:chest_minecart", (1, 2, 3)),
            ("minecraft:hopper_minecart", (4, 5, 6))])
        self.assertEqual(bm._CONTAINER_CARTS, ("minecraft:chest_minecart",
                                               "minecraft:hopper_minecart"))
        for kind in ("minecraft:minecart", "minecraft:villager", "minecraft:item_frame"):
            with self.subTest(kind=kind), self.assertRaises(NBTError) as caught:
                bm._emptied([[kind, "1", "2", "3"]])
            self.assertEqual(str(caught.exception),
                             f"--emptied {kind}: an entity of that type holds no "
                             f"items, and --emptied asks a container entity back "
                             f"empty: minecraft:chest_minecart or "
                             f"minecraft:hopper_minecart")
        for given in (["minecraft:chest_minecat", "1", "2", "3"],
                      ["minecraft:chest_minecart", "1", "x", "3"]):
            with self.subTest(given=given), self.assertRaises(NBTError):
                bm._emptied([given])
        with contextlib.redirect_stderr(io.StringIO()) as err, \
                self.assertRaises(SystemExit):
            bm.main(["--schematic", "x.schem", "--emptied", "chest_minecart", "1", "2",
                     "3"])
        self.assertIn("--emptied goes with --seeded", err.getvalue())

    def test_a_seeded_run_asks_it_and_refuses_what_it_cannot_ask(self):
        """``main --seeded`` over a station whose cart the fake game empties
        at home: with ``--emptied``, held, saying every entity asked is
        where it stands; without it, found; with a type that holds no items,
        or of a cart stored at no cell, refused before anything is
        seeded."""
        directory, save = self.scene()
        station = laid(save, EMPTY_STATION.circuit(), EMPTY_STATION_AT)
        save.save()
        home = station.world_cell(EMPTY_STATION.HOME)
        away = station.world_cell(EMPTY_STATION.away)
        low, high = station.box()
        handed = []

        def run(cases, version="26.4.1", *, seed=None, keep=False, **_):
            (case,) = cases
            handed.append(case.steps)
            result = game_result(save, [station.box()])
            for entry in result["events"][2]["entities"]:
                tag = parse_snbt(entry["nbt"])
                tag["Items"] = TagList([])
                entry["nbt"] = to_snbt(tag)
            return gh.HarnessRun(returncode=0, seconds=0.0, workdir="",
                                 results={case.id: [result]})

        def main(*more):
            with mock.patch.object(pm, "read_version", return_value=dict(VERSION)), \
                    mock.patch.object(gh, "run", run), quiet() as out:
                code = bm.main([directory, "--seeded", "--box", *(str(v) for v in low),
                                *(str(v) for v in high), *more])
            return code, out.getvalue()

        cell = [str(v) for v in home]
        code, out = main("--emptied", self.cart, *cell)
        self.assertEqual(code, 0, out)
        self.assertIn("every count, block and sameness asked is held, and every entity "
                      "asked where it stands", out)
        self.assertEqual([step["op"] for step in handed[-1]], [
            "force_abs", "player_abs", "await_ticking", "snapshot_abs", "entities_abs",
            "wait", "snapshot_abs", "entities_abs"])
        code, out = main()
        self.assertEqual(code, 1, out)
        self.assertIn(f"{home}: the world stores {self.loaded.describe()}, and the "
                      f"game's last entity read holds", out)
        before = len(handed)
        code, out = main("--emptied", "minecraft:minecart", *cell)
        self.assertEqual(code, 2, out)
        self.assertIn("refused: --emptied minecraft:minecart: an entity of that type "
                      "holds no items", out)
        code, out = main("--emptied", self.cart, *(str(v) for v in away))
        self.assertEqual(code, 2, out)
        self.assertIn(f"refused: --emptied {self.cart} at {away}: the world stores none "
                      f"of {self.cart} there, and --emptied asks one", out)
        self.assertEqual(len(handed), before)


_CARGO: dict = {}


def _cargo_made() -> tuple:
    """``(listing, given)``, made once a process, with ``_CARGO["calls"]``
    what each ``Builder.machine`` call of the making was handed: whether its
    Builder has a worksite's guard, and its ``name=``,
    ``allow_destruction=`` and ``walk=``."""
    if not _CARGO:
        made = tempfile.mkdtemp(prefix="bench-cargo-made-")
        calls = []
        real = Builder.machine

        def recorded(builder, placed, **kwargs):
            calls.append((builder.guard is not None, kwargs.get("name"),
                          kwargs.get("allow_destruction"), kwargs.get("walk")))
            return real(builder, placed, **kwargs)

        try:
            world = os.path.join(made, "world")
            with mock.patch.object(Builder, "machine", recorded):
                given = bm.cargo_world(world)
            _CARGO["made"] = (_listing(world), given)
            _CARGO["calls"] = tuple(calls)
        finally:
            shutil.rmtree(made, ignore_errors=True)
    return _CARGO["made"]


def cargo_copy(directory) -> dict:
    """The cargo world, as ``bm.cargo_world`` makes it under the shipped
    tables, written into ``directory``, and what that call gave; made once a
    process and written out afresh for every caller."""
    (folders, files), given = _cargo_made()
    for folder in folders:
        os.makedirs(os.path.join(directory, folder), exist_ok=True)
    for relative, data in files:
        with open(os.path.join(directory, relative), "wb") as handle:
            handle.write(data)
    return given


#: The rule each machine of the cargo world is, by label, and the proof it
#: is written at.
CARGO_MACHINES = {
    "station of 3": (UnloadStation(3), "run"),
    "station of 6": (UnloadStation(6), "tiled"),
    "hall of 3": (StorageHall(ItemSorter.SAMPLE), "run"),
    "hall of 5": (StorageHall((*ItemSorter.SAMPLE, stock.STRAY_ELSE, stock.COUNTER)),
                  "tiled")}


class CargoWorldTests(unittest.TestCase):
    """``cargo_world`` and ``--make-cargo``, under the shipped tables, which
    hold the unloads and stores verdicts: the unload station of 3 at ``run``
    and of 6 at ``tiled``, the storage hall of the sorter's three sample
    kinds at ``run`` and of five at ``tiled``, each written by a plain
    Builder in air and apart, its chest cart loaded at home, each hall at
    an interior class, and no bomber; the ``--seeded`` command printed --
    each home button pressed, a wait of the rule's bound less the button's
    hold and a read, each chest, filter, gate and stop's hopper counted, the
    cart asked resting at home and, at ``last``, empty, U dark, the far stop
    unpowered and the stop's hopper enabled, and no sameness -- read by the
    bench's own readers, and its dry form planned with no game; and refused
    as the writer refuses, or in this code's words."""

    def setUp(self):
        self.directory = tempfile.mkdtemp(prefix="bench-cargo-")
        self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)

    def test_each_is_written_at_its_proof_apart_with_what_finish_leaves(self):
        """Each machine is written by ``Builder.machine`` from a plain
        Builder under its label, its walk left out, at the proof of
        :data:`CARGO_MACHINES`, the catalog's own sample where it is
        ``run``; a hall positional and at an interior class, a station not
        positional; its cart written at its home stop holding its load; the
        boxes three cells or more apart in the one region file, 16 blocks
        or more inside the padding; and only what :data:`bm.CARGO_LEFT`
        names left not judged."""
        world = os.path.join(self.directory, "world")
        given = cargo_copy(world)
        self.assertEqual(_CARGO["calls"], tuple(
            (False, label, None, False) for label in CARGO_MACHINES))
        self.assertEqual(list(given), [label for label, _ in bm.CARGO_AT])
        self.assertEqual(list(given), list(CARGO_MACHINES))
        save = MinecraftSave.load(world)
        boxes = []
        for label, at in bm.CARGO_AT:
            with self.subTest(machine=label):
                made = given[label]
                rule, level = CARGO_MACHINES[label]
                entry = next(e for e in catalog.RULES if e.rule == type(rule).__name__)
                self.assertEqual(made["rule"], rule)
                self.assertEqual(made["rule"] in catalog.samples(entry), level == "run")
                self.assertEqual(made["family"], entry.family)
                self.assertEqual(made["placed"], rule.at(*at))
                self.assertEqual(made["result"].proof.level, level)
                self.assertEqual(bm.CARGO_LEVELS[label], level)
                self.assertEqual(made["box"], made["placed"].box())
                hall = isinstance(rule, StorageHall)
                self.assertEqual(made["positional"], hall)
                if hall:
                    self.assertIsNotNone(made["site"])
                home = made["cells"]["home"]
                self.assertEqual(home, made["placed"].world_cell(rule.HOME))
                self.assertEqual(made["result"].carts, ((home, "written"),))
                ((_, *_, cart),) = save.entities_in(home, home, ids=rule.cart).entities
                load = rule.LOAD if hall else rule.SAMPLE
                self.assertEqual(craft_contents.Occupant.read(cart, DV).occupant,
                                 craft_contents.Occupant.minecart("chest", load))
                kinds = {bm._stall_finding(line, made) for line in made["unjudged"]}
                self.assertEqual(kinds, set(bm.CARGO_LEFT[label]))
                redstones = made["cells"]["redstones"]
                self.assertTrue(redstones)
                self.assertTrue(all(save.get_block(*cell).name
                                    == "minecraft:redstone_block" for cell in redstones))
                low, high = made["box"]
                plow, phigh = bm.CARGO_PADDING
                self.assertTrue(all(plow[i] + 16 <= low[i] and high[i] <= phigh[i] - 16
                                    for i in (0, 2)))
                self.assertTrue(-512 <= low[0] and high[0] < 0 and 0 <= low[2]
                                and high[2] < 512)
                boxes.append(made["box"])
        for i, (low, high) in enumerate(boxes):
            for other_low, other_high in boxes[i + 1:]:
                self.assertTrue(any(high[a] + 3 <= other_low[a] or other_high[a] + 3 <= low[a]
                                    for a in (0, 1, 2)))
        self.assertNotIn("Bomber", {rule for rule, _ in bm.CARGO_RULES.values()})

    def make_cargo(self, *more):
        _cargo_made()
        with quiet() as out, mock.patch.object(bm, "cargo_world",
                                               side_effect=cargo_copy) as made:
            code = bm.main(["--make-cargo", *more])
        return code, out.getvalue(), made

    def printed(self):
        world = os.path.join(self.directory, "made")
        code, out, made = self.make_cargo(world)
        self.assertEqual(code, 0, out)
        self.assertEqual(made.call_args_list, [mock.call(world)])
        given = cargo_copy(os.path.join(self.directory, "again"))
        (line,) = [line.strip() for line in out.splitlines()
                   if line.strip().startswith("python tools/bench_machine.py")]
        self.assertEqual(line, bm.cargo_command(world, given, bm.cargo_measures(given)))
        parser = bm._parser()
        args = parser.parse_args(shlex.split(line)[2:])
        return world, given, args, bm._then(args.then, parser), out

    def test_make_cargo_sends_each_cart_and_asks_it_home_empty(self):
        """The printed command: each machine's box a ``--box``; each home
        button pressed, a wait of the rule's bound less the button's hold,
        and a read; in each read every chest counted with what the load
        sends it, a hall's empty bays and every filter and gate counted,
        and the stop's hopper empty; U dark, the far stop's rail unpowered
        and the stop's hopper enabled; the cart asked resting at home, and
        empty at ``last``; a wait of 20; vendored at ``cargo.json``. No verb
        but press, wait and read, and no sameness, mover or put; the bomber
        said not seeded."""
        world, given, args, then, out = self.printed()
        names = bm.read_names(then)
        parser = bm._parser()
        boxes = [bm._box(box[:3], box[3:]) for box in args.box]
        self.assertEqual((args.world, args.seeded, args.vendor, args.wait),
                         (world, True, bm.CARGO_VENDOR, bm.SEEDED_WAIT))
        self.assertEqual(args.vendor, "fixtures/machines/seeded/cargo.json")
        self.assertEqual(boxes, bm.cargo_boxes(given))
        self.assertFalse(args.box_ends)
        self.assertEqual({verb for verb, _ in then}, {"press", "wait", "read"})
        bounds = {label: given[label]["rule"].bound() for label in CARGO_MACHINES}
        self.assertEqual(bounds["station of 3"], UnloadStation.arithmetic()[3]["home"] + 20)
        self.assertEqual(bounds["station of 6"],
                         UnloadStation.arithmetic()[12]["home"] + 20)
        wanted_then = []
        for label in CARGO_MACHINES:
            wanted_then += [("press", given[label]["cells"]["home_button"]),
                            ("wait", bounds[label] - 20),
                            ("read", f"{bm.CARGO_PREFIXES[label]}_home")]
        self.assertEqual(then, wanted_then)
        measures = bm.cargo_measures(given)
        for label in ("station of 3", "hall of 3"):
            self.assertLessEqual(measures[label]["home"], bounds[label])
        counts = bm._holds_at(args.holds_at, names, parser)
        cart = UnloadStation(1).cart
        wanted_counts, wanted_expects, wanted_at, wanted_empty = [], [], [], []
        for label, (rule, _) in CARGO_MACHINES.items():
            made = given[label]
            cells, placed = made["cells"], made["placed"]
            read = f"{bm.CARGO_PREFIXES[label]}_home"
            if isinstance(rule, UnloadStation):
                wanted_counts += [(read, cells["chest"], stack.item, stack.count)
                                  for stack in rule.SAMPLE]
            else:
                bays = dict(zip(rule.kinds, cells["chests"]))
                for stack in rule.LOAD:
                    where = bays.get(stack.item, cells["overflow"])
                    wanted_counts.append((read, where, stack.item, stack.count))
                wanted_counts += [(read, chest, None, 0)
                                  for kind, chest in zip(rule.kinds, cells["chests"])
                                  if kind in (stock.STRAY_ELSE, stock.COUNTER)]
                wanted_counts += [(read, cell, kind, 41)
                                  for kind, cell in zip(rule.kinds, cells["filters"])]
                wanted_counts += [(read, cell, kind, 1)
                                  for kind, cell in zip(rule.kinds, cells["gates"])]
            wanted_counts.append((read, cells["hopper"], None, 0))
            states = placed.world_cells()
            for role, key, value in (("torch", "lit", "false"),
                                     ("away", "powered", "false"),
                                     ("hopper", "enabled", "true")):
                wanted_expects.append(
                    (read, cells[role], BlockState(states[cells[role]].name,
                                                   {key: value})))
            wanted_at.append((read, cells["home"], cart, True, ()))
            wanted_empty.append((cart, cells["home"]))
        self.assertEqual(sorted(counts, key=repr), sorted(wanted_counts, key=repr))
        self.assertEqual(len(counts), 4 + 4 + (4 + 3 + 3 + 1) + (4 + 2 + 5 + 5 + 1))
        expects = bm._expects(args.expect, names, parser)
        self.assertEqual([(name, cell, str(state)) for name, cell, state in expects],
                         [(name, cell, str(state)) for name, cell, state in wanted_expects])
        self.assertEqual({state.name for _, _, state in expects}, {
            "minecraft:redstone_wall_torch", "minecraft:powered_rail", "minecraft:hopper"})
        self.assertEqual(bm._entities_at(args.entity_at, names, parser), wanted_at)
        self.assertEqual(bm._emptied(args.emptied), wanted_empty)
        for flag in (args.same, args.same_blocks, args.mover, args.holds_between,
                     args.put, args.holds):
            self.assertEqual(flag, [])
        self.assertIn(f"no bomber: {bm.CARGO_NO_BOMBER}", out)
        self.assertIn("the bomber is not seeded", bm.CARGO_NO_BOMBER)
        self.assertIn("the station of 3: --box", out)
        self.assertIn("its rule's and its record's bound 337, home ", out)

    def test_the_dry_form_of_the_printed_command_plans_without_a_game(self):
        world, given, args, then, _ = self.printed()
        line = bm.cargo_command(world, given, bm.cargo_measures(given))
        cargo_copy(world)
        listing = _listing(world)

        def launched(*_, **__):
            raise AssertionError("a dry run launched the game")

        with mock.patch.object(pm, "read_version", return_value=dict(VERSION)), \
                mock.patch.object(gh, "run", launched), quiet() as out:
            code = bm.main(shlex.split(line)[2:] + ["--dry-run"])
        self.assertEqual(code, 0, out.getvalue())
        printed = [json.loads(text.strip()) for text in out.getvalue().splitlines()
                   if text.startswith("  {")]
        save = MinecraftSave.load(world)
        buttons = {value: save.get_block(*value, dimension=OVERWORLD)
                   for verb, value in then if verb == "press"}
        self.assertEqual(len(buttons), 4)
        self.assertEqual(printed, bm.seeded_steps(bm.cargo_boxes(given), then=then,
                                                  wait=args.wait, buttons=buttons))
        self.assertIn(f"seeded: 4 boxes in {OVERWORLD}", out.getvalue())
        self.assertIn("a dry run: nothing run, nothing written", out.getvalue())
        self.assertEqual(_listing(world), listing)

    def test_the_printed_command_holds_a_run_where_every_cart_comes_home_empty(self):
        """The printed command's asks over a canned result in which the
        game held every box as the world stores it but each cart, found at
        ``last`` and at its read at home holding nothing, and each chest,
        filter, gate and hopper as the load leaves it: nothing found; the
        same result with one cart still holding its load is found."""
        world, given, args, then, _ = self.printed()
        names = bm.read_names(then)
        parser = bm._parser()
        save = MinecraftSave.load(world)
        boxes = bm.cargo_boxes(given)
        buttons = {value: save.get_block(*value, dimension=OVERWORLD)
                   for verb, value in then if verb == "press"}
        result = with_reads(game_result(save, boxes), len(boxes), then, buttons)
        counts = bm._holds_at(args.holds_at, names, parser)
        held = {}
        for name, cell, item, count in counts:
            stacks = held.setdefault((name, cell), [])
            if count:
                stacks.append((item, count))
        for (name, cell), stacks in held.items():
            index = bm._box_index(boxes, cell)
            shot = result["snapshots"][f"{name}_{index}"]
            key = ",".join(str(c) for c in cell)
            stored = parse_snbt(shot["block_entities"][key])
            stored["Items"] = TagList([TagCompound([
                ("Slot", TagByte(slot)), ("id", TagString(item)), ("count", TagInt(count))])
                for slot, (item, count) in enumerate(stacks)], element_type=TAG_COMPOUND)
            shot["block_entities"][key] = to_snbt(stored)
        carts = {cell for _, cell in bm._emptied(args.emptied)}
        for event in result["events"][-len(boxes):]:
            for entry in event["entities"]:
                tag = parse_snbt(entry["nbt"])
                if tuple(int(v // 1) for v in entry["pos"]) in carts:
                    tag["Items"] = TagList([])
                    entry["nbt"] = to_snbt(tag)
        asked = dict(then=then, counts=counts,
                     expects=bm._expects(args.expect, names, parser),
                     entities_at=bm._entities_at(args.entity_at, names, parser))
        emptied = bm._emptied(args.emptied)
        self.assertEqual(bm.seeded_faults(result, save, boxes, emptied=emptied,
                                          **asked), [])
        found = bm.seeded_faults(result, save, boxes, **asked)
        self.assertEqual(len(found), 4, found)
        self.assertTrue(all("the game's last entity read holds chest minecart, empty"
                            in line for line in found), found)

    def test_the_cargo_steps_refuse_a_turned_machine(self):
        _, given = _cargo_made()
        turned = dict(given)
        machine = dict(given["hall of 3"])
        machine["placed"] = machine["rule"].turned(Frame((-490, 72, 30), "west"))
        turned["hall of 3"] = machine
        with self.assertRaises(NBTError) as caught:
            bm.cargo_steps(turned, bm.cargo_measures(given))
        self.assertIn("the hall of 3's steps are its rule's", str(caught.exception))

    def test_a_machine_written_at_another_proof_is_refused_naming_its_family(self):
        real = Builder.machine

        def lowered(builder, placed, **kwargs):
            result = real(builder, placed, **kwargs)
            if kwargs.get("name") == "hall of 5":
                result.proof = result.proof._replace(level="run")
            return result

        world = os.path.join(self.directory, "world")
        with mock.patch.object(Builder, "machine", lowered), \
                self.assertRaises(NBTError) as caught:
            bm.cargo_world(world)
        self.assertTrue(str(caught.exception).endswith(
            f", and the cargo world's seeded run asks it of the game only written at "
            f"tiled: vendor its family first (python tools/probe_machines.py --version "
            f"{proven.GAME_VERSION} --family stores)"), str(caught.exception))

    def test_what_finish_finds_is_refused_and_nothing_is_saved(self):
        real = Builder.finish

        def finding(builder, *args, **kwargs):
            found = real(builder, *args, **kwargs)
            found.machines_unjudged.append(
                "machine 'hall of 5': not judged: the walk to its chests")
            return found

        world = os.path.join(self.directory, "world")
        with mock.patch.object(Builder, "finish", finding), \
                self.assertRaises(NBTError) as caught:
            bm.cargo_world(world)
        self.assertEqual(str(caught.exception),
                         "finish() found what a cargo world must not hold: not "
                         "judged: machine 'hall of 5': not judged: the walk to its "
                         "chests")
        save = MinecraftSave.load(world)
        for label, at in bm.CARGO_AT:
            self.assertTrue(all(save.get_block(*cell).name in AIR_IDS
                                for cell in CARGO_MACHINES[label][0].at(
                                    *at).world_cells()), label)

    def test_a_machine_whose_cart_is_not_written_at_home_is_refused(self):
        real = Builder.machine
        said = {}

        def elsewhere(builder, placed, **kwargs):
            result = real(builder, placed, **kwargs)
            if kwargs.get("name") == "station of 6":
                ((home, word),) = result.carts
                said["home"] = home
                result.carts = (((home[0] + 1, *home[1:]), word),)
                said["carts"] = result.carts
            return result

        world = os.path.join(self.directory, "world")
        with mock.patch.object(Builder, "machine", elsewhere), \
                self.assertRaises(NBTError) as caught:
            bm.cargo_world(world)
        self.assertEqual(str(caught.exception),
                         f"the station of 6 machine's cart was to be written at its "
                         f"home stop {said['home']}, and the writer says "
                         f"{said['carts']!r}")

    def test_a_vendored_home_past_the_bound_is_refused(self):
        _, given = _cargo_made()
        for label in ("station of 3", "hall of 3"):
            bound = given[label]["rule"].bound()
            family = given[label]["family"]
            for ticks, refused in ((bound + 1, True), (bound, False)):
                def measured(name, placed, scenario, family, wanted, label=label,
                             ticks=ticks):
                    return {"home": ticks if name == label else 1}

                with self.subTest(machine=label, ticks=ticks), \
                        mock.patch.object(bm, "_vendored_measures", measured):
                    if not refused:
                        self.assertEqual(bm.cargo_measures(given)[label]["home"], ticks)
                        continue
                    with self.assertRaises(NBTError) as caught:
                        bm.cargo_measures(given)
                    self.assertEqual(str(caught.exception),
                                     f"fixtures/machines/{family}.json measures home "
                                     f"of the {label} as {ticks} ticks, past its bound "
                                     f"of {bound}, which its run reads at")

    def test_a_directory_that_holds_something_or_another_option_is_refused(self):
        with open(os.path.join(self.directory, "keep.txt"), "w", encoding="utf-8") as handle:
            handle.write("kept")
        code, out, made = self.make_cargo(self.directory)
        self.assertEqual(code, 2, out)
        self.assertIn(f"refused: {self.directory} is there and is not empty: the "
                      f"cargo world is made in a new directory", out)
        self.assertEqual(made.call_args_list, [])
        new = os.path.join(self.directory, "new")
        for more in (["--seeded"], ["--wait", "100"],
                     ["--emptied", "chest_minecart", "1", "2", "3"]):
            with self.subTest(more=more), quiet(), \
                    contextlib.redirect_stderr(io.StringIO()) as err:
                with self.assertRaises(SystemExit) as stopped:
                    bm.main(["--make-cargo", new, *more])
                self.assertEqual(stopped.exception.code, 2)
                self.assertIn("--make-cargo makes a world and goes with nothing else",
                              err.getvalue())
            self.assertFalse(os.path.exists(new))


if __name__ == "__main__":
    unittest.main()
