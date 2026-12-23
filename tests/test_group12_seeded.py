"""Group 12's segment S9: the seeded route over a box holding flowing water,
``--then drop`` and ``--make-streams``.

A stream's box holds flowing water, and ``Circuit.read`` -- and so
``tools/bench_machine.py``'s ``read_box`` -- refuses every cell of it by
its world cell, since a level alone does not say which capture the game
settled it in. So the seeded route (``--seeded``) reads no box as a
machine, before the run or after it: each cell is held to the state the
world stores there and no more, and a box of flows is seeded and judged as
any box is. The bench's read of a world box (``--box`` without
``--seeded``) refuses the same box at the read, naming the flowing cells.

``--then drop X Y Z ITEM COUNT`` sets one item entity at rest at a cell's
floor center through protocol 1's ``spawn_abs``, the driver asked nothing
new; a drop outside every box, past a stack or of an item the game lacks is
refused by name. ``--make-streams DIR`` makes the streams' world -- an item
stream of 3 at ``run`` and of 5 at ``tiled``, a bubble lift of rise 3 at
``run`` and of rise 8 at ``tiled`` -- and prints the ``--seeded`` command
that feeds each sixteen iron ingots and reads its chest, its hopper and
every cell of its water and bubble column its wait after.

Nothing here starts the game: the installed game is patched to the shipped
table's, and the launch is answered by :func:`game_result`, the driver's
protocol-1 result of a run in which the game held the box as the world
stores it.
"""

from __future__ import annotations

import contextlib
import importlib
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

import shlex  # noqa: E402
import shutil  # noqa: E402

from heaton_voxel.blocks import AIR_BLOCKS  # noqa: E402
from heaton_voxel.craft import Builder  # noqa: E402
from heaton_voxel.craft.build.machines import catalog, proven, stock  # noqa: E402
from heaton_voxel.craft.build.machines.bubbles import BubbleLift  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import Circuit  # noqa: E402
from heaton_voxel.craft.build.machines.streams import ItemStream  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.nbt import (NBTError, TAG_COMPOUND, TagByte, TagCompound,  # noqa: E402
                              TagInt, TagList, TagString)
from heaton_voxel.snbt import parse_snbt, to_snbt  # noqa: E402
from heaton_voxel.world import OVERWORLD, MinecraftSave  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase  # noqa: E402

_TOOLS = os.path.join(_ROOT, "tools")


def _load(name: str):
    # The tools import their siblings by bare name, as they do when run as
    # scripts; the directory is on the path only for the import.
    sys.path.insert(0, _TOOLS)
    try:
        return importlib.import_module(name)
    finally:
        sys.path.remove(_TOOLS)


bm = _load("bench_machine")
pm = bm.pm
gh = bm.game_harness

#: The installed game's version.json as the bench reads it: the shipped
#: table's game.
VERSION = {"id": proven.GAME_VERSION, "world_version": proven.DATA_VERSION}

#: The box the flows stand in, over the scene's stone floor.
LOW, HIGH = (8, FLOOR + 1, 8), (12, FLOOR + 2, 10)

#: What the box holds besides air: a source and the flows beside and over
#: it, as the world stores them -- several levels, a falling one among
#: them.
WATER = {
    (9, FLOOR + 1, 9): "minecraft:water",
    (10, FLOOR + 1, 9): "minecraft:water[level=1]",
    (11, FLOOR + 1, 9): "minecraft:water[level=2]",
    (9, FLOOR + 1, 10): "minecraft:water[level=1]",
    (12, FLOOR + 1, 9): "minecraft:water[level=8]",
}

#: The flowing cells of :data:`WATER`, every one ``Circuit.read`` refuses.
FLOWS = sorted(cell for cell, state in WATER.items() if "level=" in state)


def _shot(texts, tick) -> dict:
    palette, cells, seen = [], [], {}
    for text in texts:
        if text not in seen:
            seen[text] = len(palette)
            palette.append(text)
        cells.append(seen[text])
    return {"tick": tick, "palette": palette, "cells": cells, "block_entities": {}}


def game_result(save, boxes) -> dict:
    """A seeded run's protocol-1 result as the driver would write one where
    the game held every box as ``save`` stores it: two snapshots and two
    entity reads of each box, which holds no block entity and no
    entity."""
    dim = save.dimension(None)
    snapshots, first, last = {}, [], []
    for index, (low, high) in enumerate(boxes):
        texts = [str(save.get_block(x, y, z, dimension=dim.name).canonical())
                 for y in range(low[1], high[1] + 1) for z in range(low[2], high[2] + 1)
                 for x in range(low[0], high[0] + 1)]
        for word in ("first", "last"):
            shot = _shot(texts, 0)
            shot.update({"from": list(low), "to": list(high)})
            snapshots[f"{word}_{index}"] = shot
        first.append({"tick": 1, "op": "entities_abs", "from": list(low),
                      "to": list(high), "entities": []})
        last.append({"tick": 30, "op": "entities_abs", "from": list(low),
                     "to": list(high), "entities": []})
    events = [{"tick": 0, "op": "await_ticking", "waited": 648}, *first, *last]
    return {"id": bm.SEEDED_ID, "run": 1, "origin": [9000, 4, 9000], "rotation": "NONE",
            "dimension": dim.name, "events": events, "snapshots": snapshots}


def _read_as_a_machine(*_, **__):
    raise AssertionError("the seeded route read a box as a machine")


class FlowingBoxTests(MachineSceneCase):
    """A box of flowing water: refused by the read, seeded and judged as it
    stands by ``--seeded``."""

    def setUp(self):
        self.directory, save = self.scene()
        for cell, state in WATER.items():
            self.assertTrue(save.set_block(*cell, state))
        save.save()
        self.box = [*map(str, LOW), *map(str, HIGH)]

    def main(self, argv, run=None):
        """``(code, out)``: ``bench_machine.main`` over ``argv``, the
        installed game patched to the shipped table's, the launch answered
        by ``run`` (refused where None), and ``Circuit.read`` and
        ``read_box`` refused wherever ``--seeded`` is asked."""
        def launched(*_, **__):
            raise AssertionError("a dry run launched the game")

        with contextlib.ExitStack() as stack:
            stack.enter_context(mock.patch.object(pm, "read_version",
                                                  return_value=dict(VERSION)))
            stack.enter_context(mock.patch.object(gh, "run", run or launched))
            if "--seeded" in argv:
                stack.enter_context(mock.patch.object(Circuit, "read",
                                                      _read_as_a_machine))
                stack.enter_context(mock.patch.object(bm, "read_box",
                                                      _read_as_a_machine))
            out = stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
            stack.enter_context(contextlib.redirect_stderr(io.StringIO()))
            try:
                code = bm.main(argv)
            except SystemExit as stopped:
                code = stopped.code
        return code, out.getvalue()

    def test_the_read_refuses_the_box_naming_every_flowing_cell(self):
        code, out = self.main([self.directory, "--box", *self.box, "--dry-run"])
        self.assertEqual(code, 2, out)
        self.assertIn("flowing water: a level alone does not say which capture "
                      "the game settled it in", out)
        # Every flowing cell a fault, the first in the read's (y, z, x)
        # order named by its world cell.
        self.assertIn(f"{len(FLOWS)} faults", out)
        first = min(FLOWS, key=lambda cell: (cell[1], cell[2], cell[0]))
        self.assertIn(f"first: {first} holds {WATER[first]}", out)
        # The source is a part like any other, and refused by nobody.
        self.assertNotIn(f"{(9, FLOOR + 1, 9)} holds", out)
        self.assertIn("nothing run, nothing written", out)

    def test_a_dry_seeded_run_plans_the_box_without_reading_it_as_a_machine(self):
        code, out = self.main([self.directory, "--seeded", "--box", *self.box,
                               "--dry-run"])
        self.assertEqual(code, 0, out)
        self.assertNotIn("refused", out)
        self.assertIn("a dry run: nothing run, nothing written", out)
        steps = [json.loads(line) for line in out.splitlines()
                 if line.startswith("  {")]
        self.assertIn({"op": "snapshot_abs", "name": "first_0", "from": list(LOW),
                       "to": list(HIGH)}, [{key: step[key] for key in step
                                           if key in ("op", "name", "from", "to")}
                                          for step in steps])

    def test_a_seeded_run_judges_every_flowing_cell_as_the_world_stores_it(self):
        save = MinecraftSave.load(self.directory)
        result = game_result(save, [(LOW, HIGH)])
        handed = {}

        def run(cases, *_, **__):
            (case,) = cases
            handed["id"] = case.id
            return gh.HarnessRun(returncode=0, seconds=0.0, workdir="",
                                 results={case.id: [result]})

        with tempfile.TemporaryDirectory() as scratch:
            vendor = os.path.join(scratch, "streams.json")
            expects = [word for cell in FLOWS
                       for word in ("--expect", "last", *map(str, cell), WATER[cell])]
            code, out = self.main([self.directory, "--seeded", "--box", *self.box,
                                   *expects, "--vendor", vendor], run)
            self.assertEqual(code, 0, out)
            self.assertTrue(os.path.exists(vendor), out)
        self.assertEqual(handed["id"], bm.SEEDED_ID)

        # A flow the game left otherwise than the world stores it is found,
        # by its cell, as any cell is -- the judgment reads states, never a
        # machine.
        moved = json.loads(json.dumps(result))
        shot = moved["snapshots"]["first_0"]
        cell = FLOWS[0]
        index = ((cell[1] - LOW[1]) * (HIGH[2] - LOW[2] + 1) * (HIGH[0] - LOW[0] + 1)
                 + (cell[2] - LOW[2]) * (HIGH[0] - LOW[0] + 1) + (cell[0] - LOW[0]))
        shot["palette"].append("minecraft:water[level=3]")
        shot["cells"][index] = len(shot["palette"]) - 1

        def run_moved(cases, *_, **__):
            (case,) = cases
            return gh.HarnessRun(returncode=0, seconds=0.0, workdir="",
                                 results={case.id: [moved]})

        code, out = self.main([self.directory, "--seeded", "--box", *self.box],
                              run_moved)
        self.assertEqual(code, 1, out)
        self.assertIn(str(cell), out)
        self.assertIn("nothing vendored", out)



# --------------------------------------------------------------------------
# --then drop
# --------------------------------------------------------------------------


def _quiet_main(argv):
    """``(code, out, err)`` of ``bench_machine.main(argv)``, the installed
    game the shipped table's and every launch refused."""
    def launched(*_, **__):
        raise AssertionError("the game was launched")

    with mock.patch.object(pm, "read_version", return_value=dict(VERSION)), \
            mock.patch.object(gh, "run", launched), \
            contextlib.redirect_stdout(io.StringIO()) as out, \
            contextlib.redirect_stderr(io.StringIO()) as err:
        try:
            code = bm.main(argv)
        except SystemExit as stopped:
            code = stopped.code
    return code, out.getvalue(), err.getvalue()


class DropStepTests(unittest.TestCase):
    """``--then drop X Y Z ITEM COUNT`` as the bench reads, writes and plans
    it: one ``spawn_abs`` of an item entity holding the stack, at the cell,
    the item by its whole id; refused by name past a stack, of an item the
    game lacks, and malformed."""

    def test_a_drop_is_one_item_entity_holding_the_stack_at_the_cell(self):
        step = bm.drop_step(((1, 2, 3), "minecraft:iron_ingot", 16))
        self.assertEqual(step, {"op": "spawn_abs", "type": "minecraft:item",
                                "at": [1, 2, 3],
                                "nbt": '{Item:{id:"minecraft:iron_ingot",count:16}}'})
        # The driver's own reader of the text: an item stack, its count an int.
        tag = parse_snbt(step["nbt"])
        self.assertEqual(list(tag), ["Item"])
        self.assertEqual(str(tag["Item"]["id"]), "minecraft:iron_ingot")
        self.assertIsInstance(tag["Item"]["count"], TagInt)
        self.assertEqual(int(tag["Item"]["count"]), 16)
        self.assertEqual(bm.DROP_TYPE, "minecraft:item")
        self.assertIn("drop", bm.THEN_VERBS)
        self.assertEqual(bm.THEN_VERBS[:6], ("use", "wait", "read", "time", "grow",
                                             "press"))

    def test_the_parser_reads_a_drop_and_the_words_read_back(self):
        parser = bm._parser()
        then = bm._then([["drop", "-480", "77", "6", "iron_ingot", "16"],
                         ["wait", "5"]], parser)
        self.assertEqual(then, [("drop", ((-480, 77, 6), "minecraft:iron_ingot", 16)),
                                ("wait", 5)])
        words = bm._then_words(then)
        self.assertEqual(words[:7], ["--then", "drop", -480, 77, 6,
                                     "minecraft:iron_ingot", 16])
        args = parser.parse_args([str(word) for word in words])
        self.assertEqual(bm._then(args.then, parser), then)

    def test_seeded_steps_set_the_drop_down_after_the_first_reads(self):
        box = ((0, 0, 0), (2, 2, 2))
        steps = bm.seeded_steps([box], then=[("drop", ((1, 1, 1), "minecraft:stone", 3)),
                                             ("wait", 4)], wait=0)
        ops = [step["op"] for step in steps]
        spawn = ops.index("spawn_abs")
        self.assertLess(ops.index("entities_abs"), spawn)
        self.assertEqual(ops[spawn + 1], "wait")
        self.assertEqual(steps[spawn], bm.drop_step(((1, 1, 1), "minecraft:stone", 3)))
        with self.assertRaises(NBTError) as caught:
            bm.seeded_steps([box], then=[("drop", ((1, 1, 1), "minecraft:stone", 65))])
        self.assertIn("a seeded run's drop of minecraft:stone is 1 to 64",
                      str(caught.exception))

    def refused(self, *words):
        with contextlib.redirect_stderr(io.StringIO()) as err, \
                self.assertRaises(SystemExit) as stopped:
            bm._then([list(words)], bm._parser())
        self.assertEqual(stopped.exception.code, 2)
        return err.getvalue()

    def test_a_count_past_the_items_stack_is_refused_by_name(self):
        err = self.refused("drop", "0", "0", "0", "minecraft:iron_ingot", "65")
        self.assertIn("--then drop: a seeded run's drop of minecraft:iron_ingot is 1 to "
                      "64, a stack of it holding that many, not 65", err)
        err = self.refused("drop", "0", "0", "0", "ender_pearl", "17")
        self.assertIn("a seeded run's drop of minecraft:ender_pearl is 1 to 16", err)
        err = self.refused("drop", "0", "0", "0", "minecraft:iron_ingot", "0")
        self.assertIn("is 1 to 64, a stack of it holding that many, not 0", err)

    def test_an_item_the_game_lacks_is_refused_by_name(self):
        err = self.refused("drop", "0", "0", "0", "minecraft:ironn_ingot", "16")
        self.assertIn("--then drop: minecraft:ironn_ingot is not an item Minecraft", err)
        self.assertIn("nearest: minecraft:iron_ingot", err)
        err = self.refused("drop", "0", "0", "0", "minecraft:air", "1")
        self.assertIn("--then drop: minecraft:air is the item of an empty stack", err)

    def test_a_malformed_drop_is_a_parser_error(self):
        self.assertIn("--then drop takes X Y Z ITEM COUNT, the cell, the item and how "
                      "many, not drop 1 2 3 stone",
                      self.refused("drop", "1", "2", "3", "stone"))
        self.assertIn("--then drop takes whole numbers for its cell and its count, not "
                      "drop 1 2 a stone 3", self.refused("drop", "1", "2", "a", "stone", "3"))
        self.assertIn("'drop X Y Z ITEM COUNT', 'spawn X Y Z TYPE [NBT] [no-free-will]' "
                      "or 'discard TYPE X0 Y0 Z0 X1 Y1 Z1', not jump 1",
                      self.refused("jump", "1"))

    def test_a_drop_that_made_no_item_is_found(self):
        events = [{"tick": 1, "op": "spawn_abs", "at": [1, 2, 3], "type": "minecraft:item",
                   "uuids": [], "failed": ["the game made no entity of it"]},
                  {"tick": 2, "op": "spawn_abs", "at": [4, 5, 6], "type": "minecraft:item",
                   "uuids": ["a", "b"]},
                  {"tick": 3, "op": "spawn_abs", "at": [7, 8, 9], "type": "minecraft:item",
                   "uuids": ["c"]}]
        # No box: only the events are judged.
        save = mock.Mock()
        found = bm.seeded_faults({"events": events, "snapshots": {}}, save, [])
        self.assertIn("the drop at (1, 2, 3) made 0 minecraft:item entities, where it "
                      "makes one: the game made no entity of it", found)
        self.assertIn("the drop at (4, 5, 6) made 2 minecraft:item entities, where it "
                      "makes one", found)
        self.assertFalse(any("(7, 8, 9)" in line for line in found), found)

    def test_a_drop_that_left_no_event_is_found_unless_the_driver_stopped(self):
        then = [("drop", ((1, 2, 3), "minecraft:iron_ingot", 16)), ("wait", 5),
                ("drop", ((4, 5, 6), "minecraft:iron_ingot", 16))]
        events = [{"tick": 1, "op": "spawn_abs", "at": [1, 2, 3], "type": "minecraft:item",
                   "uuids": ["a"]}]
        save = mock.Mock()
        found = bm.seeded_faults({"events": events, "snapshots": {}}, save, [], then=then)
        self.assertIn("the drop at (4, 5, 6) left no spawn_abs event: the driver made "
                      "no item there", found)
        self.assertFalse(any("(1, 2, 3)" in line for line in found), found)
        # Where the driver stopped on an error, the error says it, once.
        stopped = events + [{"tick": 2, "op": "error", "error": "a wait too long",
                             "step": 2}]
        found = bm.seeded_faults({"events": stopped, "snapshots": {}}, save, [], then=then)
        self.assertFalse(any("left no spawn_abs" in line for line in found), found)
        self.assertTrue(any("a wait too long" in line for line in found), found)


# --------------------------------------------------------------------------
# --make-streams
# --------------------------------------------------------------------------


#: The rule each machine of the streams' world is, by label, and the proof
#: it is written at.
STREAMS_MACHINES = {"stream of 3": (ItemStream(3), "run"),
                    "stream of 5": (ItemStream(5), "tiled"),
                    "lift of rise 3": (BubbleLift(3), "run"),
                    "lift of rise 8": (BubbleLift(8), "tiled")}

#: The world made once a process, and what made it.
_MADE = {}


def _made():
    """``(directory, made, out, code)``: the streams' world made once a
    process by ``--make-streams`` in a scratch directory, ``made`` what
    :func:`bm.streams_world` gave it, ``out`` what the command printed."""
    if not _MADE:
        scratch = tempfile.mkdtemp(prefix="bench-streams-")
        world = os.path.join(scratch, "world")
        given = {}
        real = bm.streams_world

        def making(directory):
            given.update(real(directory))
            return given

        with mock.patch.object(bm, "streams_world", side_effect=making) as calls:
            code, out, err = _quiet_main(["--make-streams", world])
        _MADE.update(scratch=scratch, world=world, made=given, out=out + err,
                     code=code, calls=calls.call_args_list)
    return _MADE


def tearDownModule():
    if _MADE:
        shutil.rmtree(_MADE["scratch"], ignore_errors=True)


def _canned(save, boxes, then, held) -> dict:
    """A seeded run's protocol-1 result over ``boxes`` of ``save`` as the
    driver would write one where the game held every box as the world stores
    it at every read but for ``held``, ``{(read, cell): ((item, count),
    ...)}``, the stacks the container there holds in that read: a snapshot
    and an entity read of each box at each read, none holding an entity,
    and a ``spawn_abs`` event a drop, making its one item."""
    dim = save.dimension(None)
    names = bm.read_names(then)
    shots, stored = {}, {}
    for index, (low, high) in enumerate(boxes):
        texts = [str(save.get_block(x, y, z, dimension=dim.name).canonical())
                 for y in range(low[1], high[1] + 1) for z in range(low[2], high[2] + 1)
                 for x in range(low[0], high[0] + 1)]
        tags = {}
        for chunk in bm._chunks(low, high):
            placed, unplaced = bm._stored_block_entities(dim, chunk, low, high)
            assert not unplaced, unplaced
            for cell, tag in placed:
                tags[cell] = TagCompound((k, v) for k, v in tag.items()
                                         if k not in ("id", "x", "y", "z"))
        shots[index], stored[index] = texts, tags
    snapshots, events = {}, [{"tick": 0, "op": "await_ticking", "waited": 600}]

    def read(name):
        for index, (low, high) in enumerate(boxes):
            entities = {}
            for cell, tag in stored[index].items():
                stacks = held.get((name, cell))
                if stacks is not None:
                    tag = TagCompound([*((k, v) for k, v in tag.items() if k != "Items"),
                                       ("Items", TagList([TagCompound([
                                           ("Slot", TagByte(slot)), ("id", TagString(item)),
                                           ("count", TagInt(count))])
                                           for slot, (item, count) in enumerate(stacks)],
                                           element_type=TAG_COMPOUND))])
                entities[",".join(str(c) for c in cell)] = to_snbt(tag)
            shot = _shot(shots[index], 5)
            shot.update({"from": list(low), "to": list(high), "block_entities": entities})
            snapshots[f"{name}_{index}"] = shot
        events.extend({"tick": 5, "op": "entities_abs", "from": list(low),
                       "to": list(high), "entities": []} for low, high in boxes)

    read("first")
    for verb, value in then:
        if verb == "drop":
            events.append({"tick": 6, "op": "spawn_abs", "at": list(value[0]),
                           "type": bm.DROP_TYPE, "free_will": True, "finalize": False,
                           "uuids": ["00000000-0000-0000-0000-000000000000"]})
        elif verb == "read":
            read(value)
    read("last")
    assert set(names) == {key.rsplit("_", 1)[0] for key in snapshots}
    return {"id": bm.SEEDED_ID, "run": 1, "origin": [9000, 4, 9000], "rotation": "NONE",
            "dimension": dim.name, "events": events, "snapshots": snapshots}


class StreamsWorldTests(unittest.TestCase):
    """``streams_world`` and ``--make-streams``, under the shipped tables,
    which hold the streams and bubbles verdicts and the captured water:
    each machine written at its proof by a plain Builder in air and apart;
    the ``--seeded`` command printed -- each machine fed sixteen iron ingots
    by ``--then drop``, a wait and a read, its chest counted sixteen, its
    hopper empty and every cell of its water and bubble column as the world
    stores it, and no sameness -- read back by the bench's own readers,
    planned with no game, and judged over a canned result."""

    @classmethod
    def setUpClass(cls):
        found = _made()
        cls.world, cls.made, cls.out = found["world"], found["made"], found["out"]
        assert found["code"] == 0, cls.out

    def test_each_is_written_at_its_proof_in_air_and_apart(self):
        self.assertEqual(_made()["calls"], [mock.call(self.world)])
        self.assertEqual(list(self.made), [label for label, _ in bm.STREAMS_AT])
        self.assertEqual(list(self.made), list(STREAMS_MACHINES))
        save = MinecraftSave.load(self.world)
        boxes = []
        for label, at in bm.STREAMS_AT:
            with self.subTest(machine=label):
                made = self.made[label]
                rule, level = STREAMS_MACHINES[label]
                entry = next(e for e in catalog.RULES if e.rule == type(rule).__name__)
                self.assertEqual(made["rule"], rule)
                self.assertEqual(made["rule"] in catalog.samples(entry), level == "run")
                self.assertEqual(made["family"], entry.family)
                self.assertEqual(made["placed"], rule.at(*at))
                self.assertEqual(made["result"].proof.level, level)
                self.assertEqual(bm.STREAMS_LEVELS[label], level)
                self.assertEqual(made["box"], made["placed"].box())
                self.assertFalse(made["positional"])
                placed = made["placed"]
                for cell, state in placed.world_cells().items():
                    self.assertEqual(save.get_block(*cell).canonical(), state.canonical(),
                                     cell)
                cells = made["cells"]
                if isinstance(rule, ItemStream):
                    self.assertEqual(cells["drop"], placed.world_cell(rule.first_flow))
                    self.assertEqual(cells["hopper"], placed.world_cell(rule.HOPPER))
                    self.assertEqual(cells["chest"], placed.world_cell(rule.CHEST))
                    self.assertEqual(len(cells["water"]), 8 * rule.count + 1)
                else:
                    self.assertEqual(cells["drop"], placed.world_cell(rule.FOOT))
                    self.assertEqual(cells["hopper"], placed.world_cell(rule.hopper))
                    self.assertEqual(cells["chest"], placed.world_cell(rule.chest))
                    self.assertEqual(len(cells["water"]), rule.rise + 2)
                    self.assertEqual(sum(save.get_block(*cell).name
                                         == "minecraft:bubble_column"
                                         for cell in cells["water"]), rule.rise)
                self.assertTrue(save.get_block(*cells["drop"]).name.startswith(
                    ("minecraft:water", "minecraft:bubble_column")))
                low, high = made["box"]
                plow, phigh = bm.STREAMS_PADDING
                self.assertTrue(all(plow[i] + 16 <= low[i] and high[i] <= phigh[i] - 16
                                    for i in (0, 2)))
                self.assertTrue(-512 <= low[0] and high[0] < 0 and 0 <= low[2]
                                and high[2] < 512)
                boxes.append(made["box"])
        for i, (low, high) in enumerate(boxes):
            for other_low, other_high in boxes[i + 1:]:
                self.assertTrue(any(high[a] + 3 <= other_low[a] or other_high[a] + 3 <= low[a]
                                    for a in (0, 1, 2)))

    def printed(self):
        (line,) = [line.strip() for line in self.out.splitlines()
                   if line.strip().startswith("python tools/bench_machine.py")]
        measures = bm.streams_measures(self.made)
        self.assertEqual(line, bm.streams_command(self.world, self.made, measures))
        parser = bm._parser()
        args = parser.parse_args(shlex.split(line)[2:])
        return args, bm._then(args.then, parser), measures

    def test_make_streams_feeds_each_a_stack_and_reads_it_its_wait_after(self):
        args, then, measures = self.printed()
        names = bm.read_names(then)
        parser = bm._parser()
        self.assertEqual((args.world, args.seeded, args.vendor, args.wait),
                         (self.world, True, bm.STREAMS_VENDOR, bm.SEEDED_WAIT))
        self.assertEqual(args.vendor, "fixtures/machines/seeded/streams.json")
        self.assertEqual([bm._box(box[:3], box[3:]) for box in args.box],
                         bm.streams_boxes(self.made))
        self.assertFalse(args.box_ends)
        ingot = stock.SORTED_FIRST
        self.assertEqual(ingot, "minecraft:iron_ingot")
        # The waits: a stream's bound, 20 n + 20, and a lift's 60, each and
        # a hopper beat of 8 for each of the 16 items.
        waits = {"stream of 3": 80 + 128, "stream of 5": 120 + 128,
                 "lift of rise 3": 60 + 128, "lift of rise 8": 60 + 128}
        wanted_then, wanted_counts, wanted_expects = [], [], []
        save = MinecraftSave.load(self.world)
        for label, (rule, _) in STREAMS_MACHINES.items():
            cells = self.made[label]["cells"]
            read = f"{bm.STREAMS_PREFIXES[label]}_fed"
            self.assertEqual(measures[label]["wait"], waits[label])
            wanted_then += [("drop", (cells["drop"], ingot, 16)), ("wait", waits[label]),
                            ("read", read)]
            wanted_counts += [(read, cells["chest"], ingot, 16),
                              (read, cells["hopper"], None, 0)]
            wanted_expects += [(read, cell, str(save.get_block(*cell).canonical()))
                               for cell in cells["water"]]
        self.assertEqual(then, wanted_then)
        self.assertEqual(bm._holds_at(args.holds_at, names, parser), wanted_counts)
        self.assertEqual([(name, cell, str(state)) for name, cell, state
                          in bm._expects(args.expect, names, parser)], wanted_expects)
        self.assertEqual(len(wanted_expects), 25 + 41 + 5 + 10)
        self.assertEqual({text.split("[")[0] for _, _, text in wanted_expects},
                         {"minecraft:water", "minecraft:bubble_column"})
        for flag in (args.same, args.same_blocks, args.mover, args.holds_between,
                     args.put, args.holds, args.entity_at, args.emptied):
            self.assertEqual(flag, [])
        # What the game measured of the two run samples is within their reads.
        self.assertEqual(measures["stream of 3"]["measured"],
                         ItemStream.arithmetic()[3]["first"])
        self.assertEqual(measures["lift of rise 3"]["measured"],
                         BubbleLift.arithmetic()[3]["first"])
        self.assertNotIn("measured", measures["stream of 5"])
        self.assertNotIn("measured", measures["lift of rise 8"])
        self.assertIn("the stream of 3: --box ", self.out)
        self.assertIn("the lift of rise 8 at tiled", self.out)

    def test_the_dry_form_plans_every_drop_with_no_game(self):
        args, then, _ = self.printed()
        line = bm.streams_command(self.world, self.made, bm.streams_measures(self.made))
        code, out, err = _quiet_main(shlex.split(line)[2:] + ["--dry-run"])
        self.assertEqual(code, 0, out + err)
        printed = [json.loads(text.strip()) for text in out.splitlines()
                   if text.startswith("  {")]
        self.assertEqual(printed, bm.seeded_steps(bm.streams_boxes(self.made), then=then,
                                                  wait=args.wait))
        spawns = [step for step in printed if step["op"] == "spawn_abs"]
        self.assertEqual([tuple(step["at"]) for step in spawns],
                         [self.made[label]["cells"]["drop"] for label in STREAMS_MACHINES])
        self.assertTrue(all(step["nbt"] == '{Item:{id:"minecraft:iron_ingot",count:16}}'
                            for step in spawns))
        self.assertIn(f"seeded: 4 boxes in {OVERWORLD}", out)
        self.assertIn("12 steps after them", out)
        self.assertIn("a dry run: nothing run, nothing written", out)

    def test_a_drop_outside_every_box_is_refused_and_nothing_is_run(self):
        line = bm.streams_command(self.world, self.made, bm.streams_measures(self.made))
        words = shlex.split(line)[2:]
        at = words.index("drop")
        outside = (-400, 73, 6)
        words[at + 1:at + 4] = [str(v) for v in outside]
        code, out, err = _quiet_main(words + ["--dry-run"])
        self.assertEqual(code, 2, out + err)
        self.assertIn(f"refused: --then drop of 16 minecraft:iron_ingot at {outside}: "
                      f"the cell lies in no box", out)
        self.assertIn("nothing run, nothing written", out)
        self.assertNotIn("spawn_abs", out)

    def test_the_asks_hold_over_a_run_where_every_stack_reached_its_chest(self):
        args, then, _ = self.printed()
        names = bm.read_names(then)
        parser = bm._parser()
        save = MinecraftSave.load(self.world)
        boxes = bm.streams_boxes(self.made)
        ingot = stock.SORTED_FIRST
        held = {}
        for index, label in enumerate(STREAMS_MACHINES):
            chest = self.made[label]["cells"]["chest"]
            fed = names.index(f"{bm.STREAMS_PREFIXES[label]}_fed")
            for name in names[fed:]:
                held[(name, chest)] = ((ingot, 16),)
        asked = dict(then=then, counts=bm._holds_at(args.holds_at, names, parser),
                     expects=bm._expects(args.expect, names, parser))
        self.assertEqual(bm.seeded_faults(_canned(save, boxes, then, held), save, boxes,
                                          **asked), [])
        # A stack that rode short, and a cell of water the game left another
        # way, are each found.
        short = dict(held)
        chest = self.made["stream of 5"]["cells"]["chest"]
        short[("stream5_fed", chest)] = ((ingot, 15),)
        result = _canned(save, boxes, then, short)
        cell = self.made["lift of rise 8"]["cells"]["water"][0]
        index = 3
        low, high = boxes[index]
        shot = result["snapshots"]["lift8_fed_3"]
        offset = ((cell[1] - low[1]) * (high[2] - low[2] + 1) * (high[0] - low[0] + 1)
                  + (cell[2] - low[2]) * (high[0] - low[0] + 1) + (cell[0] - low[0]))
        shot["palette"].append("minecraft:air")
        shot["cells"][offset] = len(shot["palette"]) - 1
        found = bm.seeded_faults(result, save, boxes, **asked)
        self.assertEqual(len(found), 2, found)
        self.assertTrue(any(f"{chest}: 16 minecraft:iron_ingot was asked, and the game's "
                            f"stream5_fed snapshot holds 15" in line for line in found),
                        found)
        self.assertTrue(any(str(cell) in line and "minecraft:air" in line
                            for line in found), found)


class StreamsRefusalTests(unittest.TestCase):
    """What the streams' world refuses, in its own words."""

    def setUp(self):
        self.directory = tempfile.mkdtemp(prefix="bench-streams-refused-")
        self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)

    def test_a_machine_written_at_another_proof_is_refused_naming_its_family(self):
        real = Builder.machine

        def lowered(builder, placed, **kwargs):
            result = real(builder, placed, **kwargs)
            if kwargs.get("name") == "lift of rise 8":
                result.proof = result.proof._replace(level="run")
            return result

        with mock.patch.object(Builder, "machine", lowered), \
                self.assertRaises(NBTError) as caught:
            bm.streams_world(os.path.join(self.directory, "world"))
        self.assertTrue(str(caught.exception).endswith(
            f", and the streams' world's seeded run asks it of the game only written "
            f"at tiled: vendor its family first (python tools/probe_machines.py "
            f"--version {proven.GAME_VERSION} --family bubbles)"), str(caught.exception))

    def test_what_finish_finds_is_refused_and_nothing_is_saved(self):
        real = Builder.finish

        def finding(builder, *args, **kwargs):
            found = real(builder, *args, **kwargs)
            found.machines_unjudged.append("machine 'stream of 5': not judged: the ride")
            return found

        world = os.path.join(self.directory, "world")
        with mock.patch.object(Builder, "finish", finding), \
                self.assertRaises(NBTError) as caught:
            bm.streams_world(world)
        self.assertEqual(str(caught.exception),
                         "finish() found what a streams' world must not hold: not "
                         "judged: machine 'stream of 5': not judged: the ride")
        save = MinecraftSave.load(world)
        for label, at in bm.STREAMS_AT:
            self.assertTrue(all(save.get_block(*cell).name in AIR_BLOCKS
                                for cell in STREAMS_MACHINES[label][0].at(
                                    *at).world_cells()), label)

    def test_a_directory_that_holds_something_is_refused(self):
        with open(os.path.join(self.directory, "there"), "w") as handle:
            handle.write("x")
        code, out, _ = _quiet_main(["--make-streams", self.directory])
        self.assertEqual(code, 2, out)
        self.assertIn("refused: ", out)
        code, _, err = _quiet_main(["--make-streams", self.directory, "--wait", "3"])
        self.assertEqual(code, 2)
        self.assertIn("--make-streams makes a world and goes with nothing else, not "
                      "--wait", err)

    def test_the_steps_refuse_a_turned_machine(self):
        given = dict(_made()["made"])
        machine = dict(given["stream of 3"])
        machine["placed"] = machine["rule"].turned(Frame((-500, 72, 6), "west"))
        given["stream of 3"] = machine
        with self.assertRaises(NBTError) as caught:
            bm.streams_steps(given, bm.streams_measures(_made()["made"]))
        self.assertIn("the stream of 3's steps are its rule's", str(caught.exception))

    def test_a_lift_bound_past_its_read_is_refused(self):
        given = _made()["made"]
        with mock.patch.object(bm, "STREAMS_LIFT_FIRST", 20), \
                self.assertRaises(NBTError) as caught:
            bm.streams_measures(given)
        self.assertEqual(str(caught.exception),
                         "the lift of rise 3's rule bounds its first item at 22 ticks, "
                         "past the 20 its read allows")

    def test_a_vendored_first_past_its_read_is_refused(self):
        given = _made()["made"]
        real = bm._vendored_measures

        def slow(label, *args, **kwargs):
            found = dict(real(label, *args, **kwargs))
            if label == "stream of 3":
                found["first"] = given[label]["rule"].bound() + 1
            return found

        with mock.patch.object(bm, "_vendored_measures", slow), \
                self.assertRaises(NBTError) as caught:
            bm.streams_measures(given)
        bound = given["stream of 3"]["rule"].bound()
        self.assertEqual(str(caught.exception),
                         f"fixtures/machines/{given['stream of 3']['family']}.json "
                         f"measures first of the stream of 3 as {bound + 1} ticks, past "
                         f"the {bound} its read allows")


if __name__ == "__main__":
    unittest.main()
