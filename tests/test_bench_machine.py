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
import shutil
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

from fixtures import MODERN_LEVEL_DAT, MODERN_REGION
from heaton_voxel.blocks import BlockState
from heaton_voxel.craft import Builder, redstone
from heaton_voxel.craft.build.machines import proven
from heaton_voxel.craft.build.machines import scenario as sc
from heaton_voxel.craft.build.machines import stock
from heaton_voxel.craft.build.machines.amenities import LampSwitch
from heaton_voxel.craft.build.machines.circuit import Circuit
from heaton_voxel.craft.build.machines.itemways import HopperRun
from heaton_voxel.craft.build.machines.layout import state_text
from heaton_voxel.craft.build.machines.parts import Part
from heaton_voxel.craft.build.machines.proof import proof_of
from heaton_voxel.craft.build.machines.scenario import (
    FACINGS, FRAMES, LOCAL_FAMILY, Holds, Put, Scenario, Snapshot, Unchanged, Wait,
    Wake, hash_class, position_hash, read_local_verdicts, verdict_for,
    wire_set_order)
from heaton_voxel.craft.contents import Occupant, Stack, kind_of
from heaton_voxel.craft.geometry import Frame
from heaton_voxel.nbt import (NBT, TAG_DOUBLE, TAG_FLOAT, TAG_INT, TAG_STRING, NBTError,
                              TagByte, TagCompound, TagDouble, TagFloat, TagInt, TagList,
                              TagLong, TagString)
from heaton_voxel.schem import Schematic
from heaton_voxel.schem.structure import STRUCTURE_VOID
from heaton_voxel.snbt import parse_snbt, to_snbt
from heaton_voxel.world import NETHER, OVERWORLD, MinecraftSave
from tests.machine_scene import FLOOR, PLAYER_FILE, MachineSceneCase
from tests.machine_scene import scene as stone_scene

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_TOOLS = os.path.join(_ROOT, "tools")
_EXAMPLES = os.path.join(_ROOT, "examples")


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

    def __call__(self, tests, version="26.3", *, repeat=1, keep=False, **_):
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

    def __call__(self, tests, version="26.3", **kwargs):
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
        """A hopper run laid in a 26.2 chunk of a 26.3 world: its hoppers'
        block entities are stored at 4903, which the running game's fixer
        would upgrade before the run, so the read is refused naming the
        chunk; the same run in a 26.3 chunk reads."""
        directory, save = self.scene(older=[(0, 0)])
        placed = laid(save, RUN.circuit(), ORIGIN, data_version=4903)
        low, high = placed.box()
        versions = bm.box_versions(save, low, high)
        self.assertEqual(versions, {(0, 0): 4903})
        self.assertEqual(bm.box_faults(save, low, high, None, versions), [
            "chunk (0, 0) is at DataVersion 4903 and holds a minecraft:hopper block "
            "entity, which the 26.3 game would upgrade before running: copy the box "
            "into a 26.3 world"])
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
        """A hopper minecart stored in a 26.2 entity chunk of a 26.3 world is
        refused naming the entity chunk, as a block entity is: the running
        game's fixer would upgrade it before the run."""
        directory, save = self.scene(old_entities=[(0, 0)])
        stored = save.dimension().entity_chunk(0, 0)
        cell = (6, FLOOR + 3, 6)
        stored.data["Entities"].append(Occupant.minecart("hopper").nbt(DV, cell=cell))
        low, high = (4, FLOOR + 3, 4), (8, FLOOR + 3, 8)
        self.assertEqual(bm.box_faults(save, low, high, None,
                                       bm.box_versions(save, low, high)), [
            "entity chunk (0, 0) is at DataVersion 4903 and holds a "
            "minecraft:hopper_minecart, which the 26.3 game would upgrade before "
            "running: copy the box into a 26.3 world"])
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
        stored.data["Status"] = TagString("minecraft:features")
        versions = bm.box_versions(save, *AIR_BOX)
        self.assertEqual(bm.box_faults(save, *AIR_BOX, None, versions), [
            "chunk (1, 0) is one the game has not finished generating (its status is "
            "minecraft:features), whose blocks are no machine"])
        stored.data["Status"] = TagString("minecraft:full")
        self.assertEqual(bm.box_faults(save, *AIR_BOX, None, versions), [])

    def test_a_chunk_older_than_26_2_is_refused(self):
        """In a 26.2 world, a chunk 1.21.1 saved (DataVersion 3955, the same
        palette form) is older than any game whose block entities and items
        this library read, and refused naming the game to copy the box into;
        a 26.2 chunk of the same world holding no block entity reads beside
        the 26.3 game."""
        directory, save = self.scene(4903)
        save.dimension().chunk(*AIR_CHUNK).data["DataVersion"] = TagInt(3955)
        versions = bm.box_versions(save, *AIR_BOX)
        self.assertEqual(versions, {AIR_CHUNK: 3955})
        self.assertEqual(bm.box_faults(save, *AIR_BOX, None, versions), [
            "chunk (1, 0) is at DataVersion 3955, older than 26.2's 4903, the oldest "
            "game whose block entities and items this library read: copy the box into "
            "a 26.3 world"])
        self.assertEqual(bm.box_faults(save, *BESIDE_BOX, None,
                                       bm.box_versions(save, *BESIDE_BOX)), [])

    def test_a_chunk_newer_than_the_running_game_is_refused(self):
        """A 26.3 chunk in a 26.2 world, benched with the 26.2 game, is newer
        than that game can load and refused naming it; a 26.2 chunk of the
        same world reads."""
        directory, save = self.scene(4903, newer=(AIR_CHUNK,))
        versions = bm.box_versions(save, *AIR_BOX)
        self.assertEqual(versions, {AIR_CHUNK: DV})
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
        back, results run under other feature flags than the rest, and a
        layout the protocol cannot run -- a piston in the box -- each refuse
        the run with exit 2, and the bench file ``--record`` names is never
        written."""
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
        low, high = self.placed.box()
        piston = BlockState.parse("minecraft:piston[extended=false,facing=up]")
        self.assertTrue(self.save.set_block(high[0], high[1], low[2], piston))
        self.save.save()
        code, out, harness = self.run_main(self.world("--scenario", self.carry,
                                                      "--record", self.out))
        self.assertEqual(code, 2, out)
        self.assertIn("its layout holds minecraft:piston, and a piston's footprint is phase "
                      "3's to compute", out)
        self.assertEqual(harness.calls, [])
        self.assertFalse(os.path.exists(self.out))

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

    def test_a_vendored_result_keeps_no_timing(self):
        record = bm.seeded_record(self.result)
        self.assertNotIn("origin", record)
        self.assertTrue(all("tick" not in event and "waited" not in event
                            for event in record["events"]))
        self.assertTrue(all("tick" not in shot for shot in record["snapshots"].values()))
        self.assertEqual(record["events"][1]["entities"],
                         self.result["events"][1]["entities"])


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

        def run(cases, version="26.3", *, seed=None, keep=False, **_):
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

        def run(cases, version="26.3", *, seed=None, keep=False, **_):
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

        def run(cases, version="26.3", *, seed=None, keep=False, **_):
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


# -- the seeded read-back the game ran -----------------------------------------

#: The seeded results the test server vendored (``bench_machine.py --seeded
#: --vendor``), every one judged here, and the one that holds a hopper run
#: and the frame-and-cart sample.
SEEDED_DIR = os.path.join(_ROOT, "fixtures", "machines", "seeded")
SEEDED_RESULT = os.path.join(SEEDED_DIR, "hopper_run.json")
#: The floor blocks the seeded world's two machines stand on, unturned: a
#: hopper run cased in stone, and the frame-and-cart sample five blocks east
#: of its chest, four blocks of air between them, so no hopper of the run
#: reaches the cart.
#: Both stand in the 26.3 fixture's finished chunk (-30, 0), each casing
#: course laid on its grass, whose top is y=62, so every cell of each box
#: that a machine does not write is air.
SEEDED_RUN_AT = (-474, 63, 9)
SEEDED_PAIR_AT = (-467, 63, 10)
#: The finished air chunks the seeded world is padded with round the
#: fixture's own: x -32..-29, z -1..1.
SEEDED_PADDING = ((-512, 0, -16), (-449, 0, 31))
#: The stack the seeded run put into the hopper run's intake, as a player
#: puts one, after its first reads.
SEEDED_PUT = 64
#: What a chunk stores of a block entity beside what the block entity saves
#: of itself, which is all the driver's snapshot holds of one
#: (``saveWithoutMetadata``): its id and cell, which
#: ``BlockEntity.saveWithFullMetadata`` adds, and the ``keepPacked``
#: ``LevelChunk.getBlockEntityNbtForSaving`` adds after it (javap, 26.3).
_CHUNK_KEYS = ("id", "x", "y", "z", "keepPacked")


def seeded_world(directory) -> tuple:
    """The world the seeded run seeded, made again in ``directory`` as that
    run made it: ``fixtures/modern/``'s ``level.dat`` and region, padded
    with finished air chunks (:data:`SEEDED_PADDING`) and saved; then,
    loaded afresh, a hopper run cased in stone written by
    ``Builder.machine`` on :data:`SEEDED_RUN_AT` at ``run``, from the
    shipped table, and ``examples/circuits.py``'s frame-and-cart sample on
    :data:`SEEDED_PAIR_AT` with ``proof="static"``, since no verdict pins
    it; the session finished, and saved. Gives ``(run, pair, results,
    finished)``: the two placed, their two machine results and what
    ``finish()`` found."""
    region = os.path.join(directory, "dimensions", "minecraft", "overworld", "region")
    os.makedirs(region)
    shutil.copyfile(MODERN_LEVEL_DAT, os.path.join(directory, "level.dat"))
    shutil.copyfile(MODERN_REGION, os.path.join(region, os.path.basename(MODERN_REGION)))
    save = MinecraftSave.load(directory)
    save.create_chunks(*SEEDED_PADDING, dimension=OVERWORLD)
    save.save()
    save = MinecraftSave.load(directory)
    run = RUN.at(*SEEDED_RUN_AT)
    pair = _load("circuits", _EXAMPLES).SAMPLES["frame and cart"].at(*SEEDED_PAIR_AT)
    b = Builder(save, dimension=OVERWORLD)
    results = (b.machine(run, proof="run"), b.machine(pair, proof="static"))
    finished = b.finish()
    save.save()
    return run, pair, results, finished


class SeededTests(MachineSceneCase):
    """The seeded read-back the game ran, judged again. A world this library
    wrote -- a hopper run and the frame-and-cart sample, each written by
    ``Builder.machine`` into a copy of the 26.3 fixture -- was seeded into
    the game's test server and run in place: its chunks awaited until they
    ticked, a snapshot and an entity read of each machine's box, a stack of
    64 iron ingots put into the run's intake as a player puts one, a wait,
    and a snapshot and an entity read again; the result, less its timings,
    is ``fixtures/machines/seeded/hopper_run.json``.

    The oracle is that result, the game's own answer. The world is made
    again here as the run made it (:func:`seeded_world`), its entities given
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
            seeded_world(cls.directory)
        cls.save = MinecraftSave.load(cls.directory)
        cls.placed = (cls.run_placed, cls.pair_placed)
        cls.boxes = [placed.box() for placed in cls.placed]
        cls.intake = cls.run_placed.world_cell(HopperRun.INTAKE)
        cls.chest = cls.run_placed.world_cell(HopperRun.CHEST)
        # What the run asked of its last snapshot: every ingot put in the
        # chest, and none left behind in a hopper.
        cls.holds = [(cls.chest, CARGO, SEEDED_PUT)] + [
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
        unjudged: the run's id and dimension, no timing kept and no corner
        the test server drew for itself; each event the driver recorded the
        step the bench handed it, in order, holding what that step asked --
        the snapshots and the wait record none, and how long the wait was is
        a timing -- the put done into the intake; a first and a last
        snapshot of each box, the whole box, each holding every cell as
        written and air where a machine writes none. The world made again
        is the one that was seeded: the run written at ``run``, the sample
        static, and nothing ``finish()`` found."""
        self.assertEqual(sorted(name for name in os.listdir(SEEDED_DIR)
                                if name.endswith(".json")),
                         [os.path.basename(SEEDED_RESULT)])
        self.assertEqual((self.result["id"], self.result["dimension"]),
                         (bm.SEEDED_ID, OVERWORLD))
        self.assertEqual(bm.seeded_record(self.result), self.result)
        steps = [step for step in bm.seeded_steps(
            self.boxes, puts=[(self.intake, CARGO, SEEDED_PUT, 0)])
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
            f"{SEEDED_PUT}"])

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
            f"{self.chest}: its minecraft:chest holds {Stack(CARGO, SEEDED_PUT).describe()} "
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


if __name__ == "__main__":
    unittest.main()
