"""Group 13's segment S6: the seeded route's three options for a ridden
entity, ``--then spawn``, ``--then discard`` and ``--entity-in``, and
``--make-floods``.

``--then spawn X Y Z TYPE [NBT] [no-free-will]`` makes one entity at a
cell's floor center through protocol 1's ``spawn_abs``, which takes
``free_will``; ``--then discard TYPE X0 Y0 Z0 X1 Y1 Z1`` takes every entity
of the type meeting a box out of the level through ``discard_abs``; and
``--entity-in NAME TYPE X0 Y0 Z0 X1 Y1 Z1`` holds that one entity of the
type rests in the box at the read ``NAME``. All three are judged in Python
off the events and the entity reads every seeded run takes: the driver,
frozen, is asked nothing new. ``--make-floods DIR`` makes the floods' world
-- the water harvest field in wheat at ``run`` at an interior hash class,
the bubble elevator of rise 3 at ``run`` and of rise 8 at ``tiled`` -- and
prints the ``--seeded`` command that uses the field's lever four times and
counts its chest 3,200 ticks on, and rides each elevator up and down with a
spawned rider of ``stock.RIDER``.

Nothing here starts the game: the installed game is patched to the shipped
table's, every launch is refused, and a run is answered by a canned
protocol-1 result.
"""

from __future__ import annotations

import contextlib
import filecmp
import importlib
import io
import json
import os
import shlex
import shutil
import sys
import tempfile
import unittest
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from heaton_voxel.blocks import AIR_BLOCKS  # noqa: E402
from heaton_voxel.craft import Builder  # noqa: E402
from heaton_voxel.craft.build.machines import catalog, proven, stock  # noqa: E402
from heaton_voxel.craft.build.machines import scenario as sc  # noqa: E402
from heaton_voxel.craft.build.machines.fields import WaterHarvestField  # noqa: E402
from heaton_voxel.craft.build.machines.shafts import BubbleElevator  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.nbt import (NBTError, TAG_COMPOUND, TagByte, TagCompound,  # noqa: E402
                              TagInt, TagList, TagString)
from heaton_voxel.snbt import to_snbt  # noqa: E402
from heaton_voxel.world import OVERWORLD, MinecraftSave  # noqa: E402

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

#: The rider every scenario and run of these rules names, by its id.
RIDER = stock.RIDER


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


def _parser_error(*words) -> str:
    """What ``_then`` says of one malformed ``--then`` step, a parser
    error."""
    with contextlib.redirect_stderr(io.StringIO()) as err, \
            unittest.TestCase().assertRaises(SystemExit) as stopped:
        bm._then([list(words)], bm._parser())
    assert stopped.exception.code == 2
    return err.getvalue()


# --------------------------------------------------------------------------
# --then spawn and --then discard: the steps
# --------------------------------------------------------------------------


class SpawnStepTests(unittest.TestCase):
    """``--then spawn`` as the bench reads, writes and plans it: one
    ``spawn_abs`` of the type at the cell, its NBT as given, its free will
    as asked; refused by name where the type is no entity the game saves,
    an item entity, one that explodes, and where its NBT does not read,
    names another id or carries a rider that explodes."""

    def test_a_spawn_is_one_spawn_abs_of_the_type_at_the_cell(self):
        step = bm.spawn_step(((1, 2, 3), "pig", "{Invulnerable:1b}", False))
        self.assertEqual(step, {"op": "spawn_abs", "type": RIDER, "at": [1, 2, 3],
                                "free_will": False, "nbt": "{Invulnerable:1b}"})
        self.assertEqual(bm.spawn_step(((1, 2, 3), RIDER, None, True)),
                         {"op": "spawn_abs", "type": RIDER, "at": [1, 2, 3],
                          "free_will": True})
        # Its id named in its NBT as its own type is taken.
        self.assertEqual(bm.spawn_step(((0, 0, 0), RIDER, f'{{id:"{RIDER}"}}', True))
                         ["nbt"], f'{{id:"{RIDER}"}}')
        self.assertEqual(bm.THEN_VERBS[-2:], ("spawn", "discard"))
        self.assertEqual(bm.THEN_VERBS[:7], ("use", "wait", "read", "time", "grow",
                                             "press", "drop"))
        self.assertEqual(bm.NO_FREE_WILL, "no-free-will")

    def test_the_parser_reads_every_form_and_the_words_read_back(self):
        parser = bm._parser()
        given = [["spawn", "-478", "73", "10", "pig", "{Invulnerable:1b}",
                  "no-free-will"],
                 ["spawn", "1", "2", "3", RIDER],
                 ["spawn", "1", "2", "3", RIDER, "no-free-will"],
                 ["spawn", "1", "2", "3", RIDER, "{Invulnerable:1b}"],
                 ["discard", "pig", "5", "6", "7", "1", "2", "3"]]
        then = bm._then(given, parser)
        self.assertEqual(then, [
            ("spawn", ((-478, 73, 10), RIDER, "{Invulnerable:1b}", False)),
            ("spawn", ((1, 2, 3), RIDER, None, True)),
            ("spawn", ((1, 2, 3), RIDER, None, False)),
            ("spawn", ((1, 2, 3), RIDER, "{Invulnerable:1b}", True)),
            ("discard", (RIDER, (1, 2, 3), (5, 6, 7)))])
        words = bm._then_words(then)
        self.assertEqual(words[:8], ["--then", "spawn", -478, 73, 10, RIDER,
                                     "{Invulnerable:1b}", "no-free-will"])
        self.assertEqual(words[-9:], ["--then", "discard", RIDER, 1, 2, 3, 5, 6, 7])
        args = parser.parse_args([str(word) for word in words])
        self.assertEqual(bm._then(args.then, parser), then)
        # Through a shell, as the printed command is.
        line = " ".join(shlex.quote(str(word)) for word in words)
        args = parser.parse_args(shlex.split(line))
        self.assertEqual(bm._then(args.then, parser), then)

    def test_seeded_steps_spawn_and_discard_after_the_first_reads(self):
        box = ((0, 0, 0), (4, 4, 4))
        then = [("spawn", ((1, 1, 1), RIDER, "{Invulnerable:1b}", False)),
                ("wait", 4), ("read", "risen"), ("discard", (RIDER, (0, 0, 0), (4, 4, 4)))]
        steps = bm.seeded_steps([box], then=then, wait=0)
        ops = [step["op"] for step in steps]
        spawn = ops.index("spawn_abs")
        self.assertLess(ops.index("entities_abs"), spawn)
        self.assertEqual(ops[spawn + 1], "wait")
        self.assertEqual(steps[spawn], bm.spawn_step(then[0][1]))
        self.assertEqual(steps[ops.index("discard_abs")],
                         {"op": "discard_abs", "type": RIDER, "from": [0, 0, 0],
                          "to": [4, 4, 4]})
        self.assertLess(ops.index("snapshot_abs", spawn), ops.index("discard_abs"))
        # A malformed step is refused by the planner too, never sent.
        with self.assertRaises(NBTError) as caught:
            bm.seeded_steps([box], then=[("spawn", ((1, 1, 1), "minecraft:pigg", None,
                                                    True))])
        self.assertIn("minecraft:pigg", str(caught.exception))
        with self.assertRaises(NBTError):
            bm.seeded_steps([box], then=[("discard", (RIDER, (0, 0), (1, 1, 1)))])
        case = bm.seeded_case([box], then=then, wait=0)
        self.assertEqual(case.steps, steps)

    def test_a_type_the_game_does_not_spawn_here_is_refused_by_name(self):
        err = _parser_error("spawn", "0", "0", "0", "minecraft:pigg")
        self.assertIn("--then spawn: minecraft:pigg is not", err)
        self.assertIn("minecraft:pig", err)
        err = _parser_error("spawn", "0", "0", "0", "minecraft:player")
        self.assertIn("--then spawn: minecraft:player is an entity type the game "
                      "never saves in a chunk", err)
        err = _parser_error("spawn", "0", "0", "0", "minecraft:item")
        self.assertIn("--then spawn: a seeded run's spawn of minecraft:item: an item "
                      "entity is set down by drop X Y Z ITEM COUNT", err)
        err = _parser_error("spawn", "0", "0", "0", "creeper")
        self.assertIn("--then spawn: a seeded run's spawn of minecraft:creeper: it "
                      "explodes, and protocol 1 has no fuse guard", err)

    def test_nbt_that_does_not_read_or_names_another_is_refused(self):
        err = _parser_error("spawn", "0", "0", "0", RIDER, "{Invulnerable:1b")
        self.assertIn(f"--then spawn: a seeded run's spawn of {RIDER}: its NBT "
                      f"{{Invulnerable:1b does not read", err)
        err = _parser_error("spawn", "0", "0", "0", RIDER, "[1,2]")
        self.assertIn("its NBT is a compound, {...}, not [1,2]", err)
        err = _parser_error("spawn", "0", "0", "0", RIDER, '{id:"minecraft:cow"}')
        self.assertIn(f"a seeded run's spawn of {RIDER}: its NBT names the id "
                      f"minecraft:cow, and the driver spawns the type the step names",
                      err)
        err = _parser_error("spawn", "0", "0", "0", RIDER,
                            '{Passengers:[{id:"minecraft:creeper"}]}')
        self.assertIn(f"a seeded run's spawn of {RIDER}: its NBT carries "
                      f"minecraft:creeper, which explode", err)

    def test_a_malformed_spawn_or_discard_is_a_parser_error(self):
        self.assertIn("--then spawn takes X Y Z TYPE [NBT] [no-free-will], the cell, "
                      "the entity type, its SNBT and whether it spawns with no free "
                      "will, not spawn 1 2 3",
                      _parser_error("spawn", "1", "2", "3"))
        self.assertIn("not spawn 1 2 3 pig {} {} no-free-will",
                      _parser_error("spawn", "1", "2", "3", "pig", "{}", "{}",
                                    "no-free-will"))
        self.assertIn("--then spawn takes whole numbers for its cell, not spawn 1 a 3 "
                      "pig", _parser_error("spawn", "1", "a", "3", "pig"))
        self.assertIn("--then discard takes TYPE X0 Y0 Z0 X1 Y1 Z1, the entity type "
                      "and the box, not discard pig 1 2 3",
                      _parser_error("discard", "pig", "1", "2", "3"))
        self.assertIn("--then discard takes whole numbers for its box, not discard pig "
                      "1 2 3 4 5 x", _parser_error("discard", "pig", "1", "2", "3", "4",
                                                   "5", "x"))
        self.assertIn("--then discard: minecraft:pigg is not",
                      _parser_error("discard", "pigg", "1", "2", "3", "4", "5", "6"))


# --------------------------------------------------------------------------
# What the events say
# --------------------------------------------------------------------------


def _spawned(cell, kind=RIDER, uuids=("u",), free_will=False, failed=None) -> dict:
    event = {"tick": 1, "op": "spawn_abs", "at": list(cell), "type": kind,
             "free_will": free_will, "finalize": False, "uuids": list(uuids)}
    if failed:
        event["failed"] = list(failed)
    return event


def _discarded(low, high, count=1, kind=RIDER) -> dict:
    return {"tick": 2, "op": "discard_abs", "from": list(low), "to": list(high),
            "count": count, "by_type": {kind: count} if count else {},
            "uuids": ["u"] * count}


def _event_faults(events, then) -> list:
    """What ``seeded_faults`` finds of ``events`` alone: no box, no read."""
    return bm.seeded_faults({"events": events, "snapshots": {}}, mock.Mock(), [],
                            then=then)


class SpawnEventTests(unittest.TestCase):
    """A spawn's ``spawn_abs`` event and a discard's ``discard_abs`` event,
    each judged: what it made or took away, its free will, and an event
    that is missing where the driver did not stop."""

    SPAWN = ("spawn", ((1, 2, 3), RIDER, "{Invulnerable:1b}", False))
    DISCARD = ("discard", (RIDER, (0, 0, 0), (4, 4, 4)))

    def test_a_spawn_that_made_its_one_entity_with_no_free_will_passes(self):
        self.assertEqual(_event_faults([_spawned((1, 2, 3)), _discarded((0, 0, 0),
                                                                        (4, 4, 4))],
                                       [self.SPAWN, self.DISCARD]), [])

    def test_a_spawn_that_made_none_or_two_is_found_in_its_words(self):
        found = _event_faults([_spawned((1, 2, 3), uuids=(),
                                        failed=["the game made no entity of it"]),
                               _spawned((4, 5, 6), uuids=("a", "b"))],
                              [self.SPAWN,
                               ("spawn", ((4, 5, 6), RIDER, None, False))])
        self.assertIn(f"the spawn of {RIDER} at (1, 2, 3) made 0 {RIDER} entities, "
                      f"where it makes one: the game made no entity of it", found)
        self.assertIn(f"the spawn of {RIDER} at (4, 5, 6) made 2 {RIDER} entities, "
                      f"where it makes one", found)
        self.assertEqual(len(found), 2, found)
        # A drop is said as a drop still.
        found = _event_faults([_spawned((7, 8, 9), kind=bm.DROP_TYPE, uuids=())], [])
        self.assertEqual(found, [f"the drop at (7, 8, 9) made 0 {bm.DROP_TYPE} "
                                 f"entities, where it makes one"])

    def test_a_spawn_with_another_free_will_than_asked_is_found(self):
        found = _event_faults([_spawned((1, 2, 3), free_will=True)], [self.SPAWN])
        self.assertEqual(found, [f"the spawn of {RIDER} at (1, 2, 3) was asked with no "
                                 f"free will, and the driver spawned it with free will"])
        asked = ("spawn", ((1, 2, 3), RIDER, None, True))
        found = _event_faults([_spawned((1, 2, 3), free_will=False)], [asked])
        self.assertEqual(found, [f"the spawn of {RIDER} at (1, 2, 3) was asked with "
                                 f"free will, and the driver spawned it with no free "
                                 f"will"])

    def test_a_step_that_left_no_event_is_found_unless_the_driver_stopped(self):
        then = [self.SPAWN, self.DISCARD,
                ("spawn", ((7, 7, 7), RIDER, None, False)),
                ("discard", (RIDER, (5, 5, 5), (9, 9, 9)))]
        events = [_spawned((1, 2, 3)), _discarded((0, 0, 0), (4, 4, 4))]
        found = _event_faults(events, then)
        self.assertEqual(found, [
            f"the spawn of {RIDER} at (7, 7, 7) left no spawn_abs event: the driver "
            f"made no {RIDER} there",
            f"the discard of {RIDER} over (5, 5, 5)..(9, 9, 9) left no discard_abs "
            f"event: the driver took nothing away there"])
        # An item dropped at the spawn's cell is no spawn of it.
        found = _event_faults([_spawned((1, 2, 3), kind=bm.DROP_TYPE)], [self.SPAWN])
        self.assertEqual(found, [f"the spawn of {RIDER} at (1, 2, 3) left no spawn_abs "
                                 f"event: the driver made no {RIDER} there"])
        stopped = events + [{"tick": 3, "op": "error", "error": "a wait too long",
                             "step": 9}]
        found = _event_faults(stopped, then)
        self.assertEqual(len(found), 1, found)
        self.assertIn("a wait too long", found[0])

    def test_a_discard_that_took_none_away_is_found(self):
        found = _event_faults([_discarded((0, 0, 0), (4, 4, 4), count=0)],
                              [self.DISCARD])
        self.assertEqual(found, [f"the discard of {RIDER} over (0, 0, 0)..(4, 4, 4) "
                                 f"found none there: no {RIDER} stood in the box to be "
                                 f"taken away"])
        # Two discards over one box are matched in order, each to its own.
        found = _event_faults([_discarded((0, 0, 0), (4, 4, 4)),
                               _discarded((0, 0, 0), (4, 4, 4), count=0)],
                              [self.DISCARD, self.DISCARD])
        self.assertEqual(len(found), 1, found)
        self.assertIn("found none there", found[0])


# --------------------------------------------------------------------------
# --entity-in
# --------------------------------------------------------------------------


def _pig(at, motion=(0.0, 0.0, 0.0)):
    """An entity read's entry of a rider standing at ``at``, as
    ``_entity_reads`` gives one: its id, the cell it stands in, its text
    read, no error and its text."""
    text = (f'{{id:"{RIDER}",Pos:[{at[0]}d,{at[1]}d,{at[2]}d],'
            f'Motion:[{motion[0]}d,{motion[1]}d,{motion[2]}d]}}')
    from heaton_voxel.snbt import parse_snbt
    tag = parse_snbt(text)
    return (RIDER, bm._floor_of(tag), tag, None, text)


class EntityInTests(unittest.TestCase):
    """``--entity-in NAME TYPE X0 Y0 Z0 X1 Y1 Z1``: exactly one entity of
    the type whose ``Pos`` lies in the box at that read, wherever in it."""

    BOXES = [((0, 0, 0), (4, 6, 4)), ((10, 0, 0), (14, 6, 4))]
    HEAD = ((1, 4, 1), (1, 5, 1))

    def faults(self, entries, asked=None, ends=()):
        reads = {"risen": [entries, []]}
        asked = asked or [("risen", RIDER, *self.HEAD)]
        return bm._entity_in_faults(reads, self.BOXES, asked, ends)

    def test_one_in_the_box_passes_wherever_in_it(self):
        self.assertEqual(self.faults([_pig((1.5, 4.2, 1.5))]), [])
        self.assertEqual(self.faults([_pig((1.1, 5.9, 1.9))]), [])
        # Another type in the box, and the type outside it, are not counted.
        cow = ("minecraft:cow", (1, 4, 1), None, None, None)
        self.assertEqual(self.faults([_pig((1.5, 4.2, 1.5)), cow,
                                      _pig((3.5, 1.0, 1.5))]), [])
        # An entity in two boxes' reads is counted once.
        pig = _pig((1.5, 4.2, 1.5))
        reads = {"risen": [[pig], [pig]]}
        self.assertEqual(bm._entity_in_faults(reads, self.BOXES,
                                              [("risen", RIDER, *self.HEAD)]), [])

    def test_none_or_two_is_found(self):
        self.assertEqual(self.faults([_pig((2.5, 4.2, 1.5))]), [
            f"(1, 4, 1)..(1, 5, 1): --entity-in asks one {RIDER} in the read risen, and "
            f"the game's risen entity read holds none in the box"])
        self.assertEqual(self.faults([_pig((1.5, 4.2, 1.5)), _pig((1.5, 5.1, 1.2))]), [
            f"(1, 4, 1)..(1, 5, 1): --entity-in asks one {RIDER} in the read risen, and "
            f"the game's risen entity read holds 2 in the box"])

    def test_one_whose_text_does_not_read_is_found(self):
        unread = (RIDER, (1, 4, 1), None, "a bad text", "{")
        self.assertEqual(self.faults([unread]), [
            f"(1, 4, 1)..(1, 5, 1): --entity-in asks one {RIDER} in the read risen, and "
            f"the game's risen entity read holds one at (1, 4, 1) whose text does not "
            f"read: a bad text"])
        unsaved = (RIDER, (1, 4, 1), None, None, None)
        self.assertIn("that the game would not save", self.faults([unsaved])[0])

    def test_a_box_inside_no_one_box_the_read_takes_is_found(self):
        across = [("risen", RIDER, (3, 0, 0), (11, 0, 0))]
        self.assertEqual(self.faults([], asked=across), [
            "(3, 0, 0)..(11, 0, 0): --entity-in asks the read risen of a box that lies "
            "inside no one box it takes"])
        ends = [((20, 0, 0), (24, 4, 4))]
        only = [("risen", RIDER, (21, 0, 0), (22, 1, 1))]
        self.assertEqual(self.faults([], asked=only, ends=ends), [
            "(21, 0, 0)..(22, 1, 1): --entity-in asks the read risen of a box only a "
            "box read at first and last holds"])

    def test_a_read_the_steps_do_not_take_is_named(self):
        found = bm.seeded_faults({"events": [], "snapshots": {}}, mock.Mock(), [],
                                 entities_in=[("risen", RIDER, (0, 0, 0), (1, 1, 1))])
        self.assertIn("--entity-in asks the read 'risen', which the run's steps do not "
                      "take: its reads are first, last", found)

    def test_the_parser_reads_it_and_refuses_a_read_not_taken(self):
        parser = bm._parser()
        args = parser.parse_args(["--entity-in", "risen", "pig", "1", "5", "1", "1",
                                  "4", "1"])
        self.assertEqual(bm._entities_in(args.entity_in, ("first", "risen", "last"),
                                         parser),
                         [("risen", RIDER, (1, 4, 1), (1, 5, 1))])
        with contextlib.redirect_stderr(io.StringIO()) as err, \
                self.assertRaises(SystemExit):
            bm._entities_in(args.entity_in, ("first", "last"), parser)
        self.assertIn("--entity-in names the read 'risen', which the run does not "
                      "take: its reads are first, last", err.getvalue())
        with self.assertRaises(NBTError):
            bm._entities_in([["risen", "pigg", "0", "0", "0", "1", "1", "1"]],
                            ("first", "risen", "last"), parser)

    def test_without_seeded_it_is_a_parser_error(self):
        # Like every other seeded-only ask, it is never dropped silently from
        # an ordinary bench run.
        parser = bm._parser()
        args = parser.parse_args(["world", "--box", "-479", "72", "9", "-475", "78",
                                  "13", "--entity-in", "last", "pig", "-478", "76",
                                  "10", "-478", "77", "10"])
        with contextlib.redirect_stderr(io.StringIO()) as err, \
                self.assertRaises(SystemExit):
            bm._check_arguments(args, parser)
        self.assertIn("--entity-in goes with --seeded", err.getvalue())


# --------------------------------------------------------------------------
# --make-floods
# --------------------------------------------------------------------------


#: The rule each machine of the floods' world is, by label, and the proof it
#: is written at.
FLOODS_MACHINES = {"wheat field": (WaterHarvestField("minecraft:wheat"), "run"),
                   "elevator of rise 3": (BubbleElevator(3), "run"),
                   "elevator of rise 8": (BubbleElevator(8), "tiled")}

#: The worlds made once a process, and what made them.
_MADE = {}


def _made():
    """``{"scratch", "worlds", "made", "outs", "codes", "calls"}``: the
    floods' world made twice a process by ``--make-floods``, in two scratch
    directories, ``made`` what :func:`bm.floods_world` gave the first."""
    if not _MADE:
        scratch = tempfile.mkdtemp(prefix="bench-floods-")
        worlds = [os.path.join(scratch, "world"), os.path.join(scratch, "again")]
        given, outs, codes = {}, [], []
        real = bm.floods_world

        def making(directory):
            found = real(directory)
            if not given:
                given.update(found)
            return found

        with mock.patch.object(bm, "floods_world", side_effect=making) as calls:
            for world in worlds:
                code, out, err = _quiet_main(["--make-floods", world])
                outs.append(out + err)
                codes.append(code)
        _MADE.update(scratch=scratch, worlds=worlds, made=given, outs=outs,
                     codes=codes, calls=calls.call_args_list)
    return _MADE


def tearDownModule():
    if _MADE:
        shutil.rmtree(_MADE["scratch"], ignore_errors=True)


def _printed(out: str) -> str:
    (line,) = [line.strip() for line in out.splitlines()
               if line.strip().startswith("python tools/bench_machine.py")]
    return line


def _shot(texts, tick) -> dict:
    palette, cells, seen = [], [], {}
    for text in texts:
        if text not in seen:
            seen[text] = len(palette)
            palette.append(text)
        cells.append(seen[text])
    return {"tick": tick, "palette": palette, "cells": cells, "block_entities": {}}


def _items(tag, stacks):
    return TagCompound([*((k, v) for k, v in tag.items() if k != "Items"),
                        ("Items", TagList([TagCompound([
                            ("Slot", TagByte(slot)), ("id", TagString(item)),
                            ("count", TagInt(count))])
                            for slot, (item, count) in enumerate(stacks)],
                            element_type=TAG_COMPOUND))])


def _canned(save, boxes, then, *, held=(), states=(), riders=(), discards=None):
    """A seeded run's protocol-1 result over ``boxes`` of ``save`` as the
    driver would write one where the game held every box as the world stores
    it at every read but where told: ``held``, ``{(read, cell): stacks}``,
    the stacks the container there holds in that read and every read after;
    ``states``, ``{(read, cell): text}``, the state there in that read and
    after; ``riders``, ``{read: [pos, ...]}``, a rider standing at each pos
    in that read alone. Each spawn makes its one rider with the free will it
    was asked with, and each discard takes ``discards[i]`` away, one by
    default."""
    dim = save.dimension(None)
    names = bm.read_names(then)
    held, states, riders = dict(held), dict(states), dict(riders)
    texts, stored = {}, {}
    for index, (low, high) in enumerate(boxes):
        texts[index] = {(x, y, z): str(save.get_block(x, y, z, dimension=dim.name)
                                       .canonical())
                        for y in range(low[1], high[1] + 1)
                        for z in range(low[2], high[2] + 1)
                        for x in range(low[0], high[0] + 1)}
        tags = {}
        for chunk in bm._chunks(low, high):
            placed, unplaced = bm._stored_block_entities(dim, chunk, low, high)
            assert not unplaced, unplaced
            for cell, tag in placed:
                tags[cell] = TagCompound((k, v) for k, v in tag.items()
                                         if k not in ("id", "x", "y", "z"))
        stored[index] = tags
    snapshots, events = {}, [{"tick": 0, "op": "await_ticking", "waited": 600}]
    now_held, now_states = {}, {}

    def read(name):
        for (when, cell), value in held.items():
            if when == name:
                now_held[cell] = value
        for (when, cell), value in states.items():
            if when == name:
                now_states[cell] = value
        for index, (low, high) in enumerate(boxes):
            entities = {}
            for cell, tag in stored[index].items():
                if cell in now_held:
                    tag = _items(tag, now_held[cell])
                entities[",".join(str(c) for c in cell)] = to_snbt(tag)
            order = sorted(texts[index], key=lambda c: (c[1], c[2], c[0]))
            shot = _shot([now_states.get(cell, texts[index][cell]) for cell in order], 5)
            shot.update({"from": list(low), "to": list(high), "block_entities": entities})
            snapshots[f"{name}_{index}"] = shot
            found = []
            for pos in riders.get(name, ()):
                if bm._inside(tuple(int(v // 1) for v in pos), low, high):
                    found.append({"id": RIDER, "pos": list(pos),
                                  "nbt": f'{{id:"{RIDER}",Pos:[{pos[0]}d,{pos[1]}d,'
                                         f'{pos[2]}d],Motion:[0.0d,0.0d,0.0d]}}'})
            events.append({"tick": 5, "op": "entities_abs", "from": list(low),
                           "to": list(high), "entities": found})

    read("first")
    taken = 0
    for verb, value in then:
        if verb == "spawn":
            events.append(_spawned(value[0], free_will=value[3]))
        elif verb == "discard":
            count = 1 if discards is None else discards[taken]
            taken += 1
            events.append(_discarded(value[1], value[2], count=count))
        elif verb == "use":
            events.append({"tick": 6, "op": "pull_abs", "at": list(value),
                           "pulled": True})
        elif verb == "read":
            read(value)
    read("last")
    assert set(names) == {key.rsplit("_", 1)[0] for key in snapshots}
    return {"id": bm.SEEDED_ID, "run": 1, "origin": [9000, 4, 9000], "rotation": "NONE",
            "dimension": dim.name, "events": events, "snapshots": snapshots}


class FloodsWorldTests(unittest.TestCase):
    """``floods_world`` and ``--make-floods``, under the shipped tables,
    which hold the fields and elevators verdicts: each machine written at
    its proof by a plain Builder in air and apart, the field at an interior
    hash class; the world made twice alike; and the ``--seeded`` command
    printed -- the field's lever used four times and its chest read, each
    elevator ridden up and down by a spawned rider read at its bound and
    taken away -- read back by the bench's own readers, every step of it
    compiled, planned with no game, and judged over a canned result."""

    @classmethod
    def setUpClass(cls):
        found = _made()
        cls.world, cls.made = found["worlds"][0], found["made"]
        cls.out = found["outs"][0]
        assert found["codes"] == [0, 0], found["outs"]

    def test_each_is_written_at_its_proof_in_air_and_apart(self):
        self.assertEqual(_made()["calls"], [mock.call(world) for world in _made()["worlds"]])
        self.assertEqual(list(self.made), [label for label, _ in bm.FLOODS_AT])
        self.assertEqual(list(self.made), list(FLOODS_MACHINES))
        save = MinecraftSave.load(self.world)
        boxes = []
        for label, at in bm.FLOODS_AT:
            with self.subTest(machine=label):
                made = self.made[label]
                rule, level = FLOODS_MACHINES[label]
                entry = next(e for e in catalog.RULES if e.rule == type(rule).__name__)
                self.assertEqual(made["rule"], rule)
                self.assertEqual(made["rule"] in catalog.samples(entry), level == "run")
                self.assertEqual(made["family"], entry.family)
                self.assertEqual(made["placed"], rule.at(*at))
                self.assertEqual(made["result"].proof.level, level)
                self.assertEqual(bm.FLOODS_LEVELS[label], level)
                self.assertEqual(made["box"], made["placed"].box())
                for cell, state in made["placed"].world_cells().items():
                    self.assertEqual(save.get_block(*cell).canonical(), state.canonical(),
                                     cell)
                low, high = made["box"]
                plow, phigh = bm.FLOODS_PADDING
                self.assertTrue(all(plow[i] + 16 <= low[i] and high[i] <= phigh[i] - 16
                                    for i in (0, 2)))
                self.assertTrue(-512 <= low[0] and high[0] < 0 and 0 <= low[2]
                                and high[2] < 512)
                # No box crosses a chunk border.
                self.assertEqual(len(bm._chunks(low, high)), 1, (low, high))
                boxes.append(made["box"])
        for i, (low, high) in enumerate(boxes):
            for other_low, other_high in boxes[i + 1:]:
                self.assertTrue(any(high[a] + 3 <= other_low[a] or other_high[a] + 3 <= low[a]
                                    for a in (0, 1, 2)))
        # The field holds dust, and stands at an interior class.
        field = self.made["wheat field"]
        self.assertTrue(field["positional"])
        placed = field["placed"]
        low, high = placed.box(volume=False)
        size = tuple(b - a + 1 for a, b in zip(low, high))
        self.assertIsNotNone(sc.site_class(placed.corner(), size))
        self.assertEqual(field["site"], sc.site_class(placed.corner(), size))
        self.assertFalse(self.made["elevator of rise 3"]["positional"])
        self.assertFalse(self.made["elevator of rise 8"]["positional"])
        # Under open sky: nothing over any crop to the world's top.
        for cell in field["cells"]["crops"]:
            x, y, z = cell
            self.assertTrue(all(save.get_block(x, up, z).name in AIR_BLOCKS
                                for up in range(y + 1, 320)), cell)

    def test_it_is_made_twice_alike(self):
        one, two = _made()["worlds"]
        names = sorted(os.path.relpath(os.path.join(root, name), one)
                       for root, _, files in os.walk(one) for name in files)
        again = sorted(os.path.relpath(os.path.join(root, name), two)
                       for root, _, files in os.walk(two) for name in files)
        self.assertEqual(names, again)
        self.assertIn(os.path.join("dimensions", "minecraft", "overworld", "region",
                                   "r.-1.0.mca"), names)
        match, mismatch, errors = filecmp.cmpfiles(one, two, names, shallow=False)
        self.assertEqual((mismatch, errors), ([], []))
        first, second = (_printed(out) for out in _made()["outs"])
        self.assertEqual(first.replace(one, "DIR"), second.replace(two, "DIR"))

    def printed(self):
        line = _printed(self.out)
        measures = bm.floods_measures(self.made)
        self.assertEqual(line, bm.floods_command(self.world, self.made, measures))
        parser = bm._parser()
        args = parser.parse_args(shlex.split(line)[2:])
        return args, bm._then(args.then, parser), measures

    def test_the_field_is_flooded_drained_and_its_chest_read(self):
        args, then, measures = self.printed()
        names = bm.read_names(then)
        parser = bm._parser()
        self.assertEqual((args.world, args.seeded, args.vendor, args.wait),
                         (self.world, True, bm.FLOODS_VENDOR, bm.SEEDED_WAIT))
        self.assertEqual(args.vendor, "fixtures/machines/seeded/floods.json")
        self.assertEqual([bm._box(box[:3], box[3:]) for box in args.box],
                         bm.floods_boxes(self.made))
        self.assertFalse(args.box_ends)
        field = self.made["wheat field"]
        cells = field["cells"]
        # Four uses of its lever, its scenario's waits after each: the flood's
        # window, the hold between, the drain's window, and the wait before
        # its chest is read.
        self.assertEqual(measures["wheat field"]["waits"], (800, 10, 600, 3200))
        self.assertEqual((measures["wheat field"]["flooded"],
                          measures["wheat field"]["reached"],
                          measures["wheat field"]["taken"],
                          measures["wheat field"]["dry"]), (4, 39, 4, 44))
        lever = cells["lever"]
        self.assertEqual(lever, field["placed"].world_cell(WaterHarvestField.LEVER))
        self.assertEqual(then[:9], [("use", lever), ("wait", 800), ("use", lever),
                                    ("wait", 10), ("use", lever), ("wait", 600),
                                    ("use", lever), ("wait", 3200),
                                    ("read", "field_harvested")])
        counts = bm._holds_at(args.holds_at, names, parser)
        ranges = bm._holds_between(args.holds_between, names, parser)
        expects = bm._expects(args.expect, names, parser)
        read = "field_harvested"
        self.assertIn((read, cells["chest"], stock.WHEAT, 64), counts)
        self.assertEqual(ranges, [(read, cells["chest"], stock.WHEAT_SEEDS, 64, 256)])
        for cell in cells["dispensers"]:
            self.assertIn((read, cell, stock.WATER_BUCKET, 1), counts)
        for cell in cells["hoppers"]:
            self.assertIn((read, cell, None, 0), counts)
        self.assertEqual(len(counts), 1 + 8 + 8)
        wanted = ([(read, cell, "minecraft:air") for cell in cells["crops"]]
                  + [(read, cell, "minecraft:farmland[moisture=7]")
                     for cell in cells["bed"]])
        self.assertEqual(sorted((n, c, str(s)) for n, c, s in expects), sorted(wanted))
        self.assertEqual(len(expects), 128)
        for flag in (args.same, args.mover, args.put, args.holds, args.entity_at,
                     args.emptied):
            self.assertEqual(flag, [])

    def test_each_elevator_is_ridden_up_and_down_by_a_spawned_rider(self):
        args, then, measures = self.printed()
        names = bm.read_names(then)
        parser = bm._parser()
        entities_in = bm._entities_in(args.entity_in, names, parser)
        same_blocks = bm._sames(args.same_blocks, names, parser, "--same-blocks")
        self.assertEqual(RIDER, "minecraft:pig")
        rides, asked = [], []
        for label in ("elevator of rise 3", "elevator of rise 8"):
            made = self.made[label]
            rule, placed = made["rule"], made["placed"]
            rise, bound = rule.rise, rule.bound()
            self.assertEqual(measures[label]["bound"], bound)
            self.assertEqual(bound, 40 + 8 * rise)
            low, high = made["box"]
            prefix = bm.FLOODS_PREFIXES[label]
            up, down = placed.world_cell((0, 0, 0)), placed.world_cell((2, rise, 0))
            rides += [("spawn", (up, RIDER, "{Invulnerable:1b}", False)),
                      ("wait", bound), ("read", f"{prefix}_risen"),
                      ("discard", (RIDER, low, high)),
                      ("spawn", (down, RIDER, "{Invulnerable:1b}", False)),
                      ("wait", bound), ("read", f"{prefix}_sunk"),
                      ("discard", (RIDER, low, high))]
            asked += [(f"{prefix}_risen", RIDER, placed.world_cell((0, rise, 0)),
                       placed.world_cell((0, rise + 1, 0))),
                      (f"{prefix}_sunk", RIDER, placed.world_cell((2, 0, 0)),
                       placed.world_cell((2, 0, 0)))]
            self.assertIn(("first", "last", made["box"]), same_blocks)
        self.assertEqual(then[9:], rides)
        self.assertEqual(entities_in, asked)
        self.assertEqual(len(same_blocks), 2)
        # What the game measured of the run elevator is within its read.
        self.assertEqual((measures["elevator of rise 3"]["risen"],
                          measures["elevator of rise 3"]["sunk"]),
                         BubbleElevator.arithmetic()[3])
        self.assertNotIn("risen", measures["elevator of rise 8"])
        self.assertIn("the elevator of rise 8 at tiled", self.out)
        self.assertIn(f"a rider of {RIDER} spawned at", self.out)
        # The rider's id is spelled by stock alone, in the printed command too.
        self.assertIn(f" {RIDER} ", _printed(self.out))

    def test_every_step_compiles_and_the_dry_form_plans_with_no_game(self):
        args, then, _ = self.printed()
        line = _printed(self.out)
        boxes = bm.floods_boxes(self.made)
        steps = bm.seeded_steps(boxes, then=then, wait=args.wait)
        case = bm.seeded_case(boxes, then=then, wait=args.wait)
        self.assertEqual(case.steps, steps)
        code, out, err = _quiet_main(shlex.split(line)[2:] + ["--dry-run"])
        self.assertEqual(code, 0, out + err)
        printed = [json.loads(text.strip()) for text in out.splitlines()
                   if text.startswith("  {")]
        self.assertEqual(printed, steps)
        ops = [step["op"] for step in printed]
        self.assertEqual(ops.count("pull_abs"), 4)
        self.assertEqual(ops.count("spawn_abs"), 4)
        self.assertEqual(ops.count("discard_abs"), 4)
        self.assertTrue(all(step["free_will"] is False and step["type"] == RIDER
                            for step in printed if step["op"] == "spawn_abs"))
        self.assertIn(f"seeded: 3 boxes in {OVERWORLD}", out)
        self.assertIn("25 steps after them", out)
        self.assertIn("a dry run: nothing run, nothing written", out)

    def refused(self, edit):
        words = shlex.split(_printed(self.out))[2:]
        edit(words)
        code, out, err = _quiet_main(words + ["--dry-run"])
        self.assertEqual(code, 2, out + err)
        self.assertIn("nothing run, nothing written", out)
        self.assertNotIn('"op"', out)
        return out

    def test_a_spawn_at_a_cell_in_no_box_is_refused_before_anything_runs(self):
        outside = (-400, 80, 10)

        def edit(words):
            at = words.index("spawn")
            words[at + 1:at + 4] = [str(v) for v in outside]

        out = self.refused(edit)
        self.assertIn(f"refused: --then spawn of {RIDER} at {outside}: the cell lies in "
                      f"no box", out)

    def test_a_discard_or_an_entity_in_outside_every_box_is_refused(self):
        def discard(words):
            at = words.index("discard")
            words[at + 2:at + 5] = ["-400", "72", "9"]

        out = self.refused(discard)
        self.assertIn(f"refused: --then discard of {RIDER} over", out)
        self.assertIn("the box lies inside no one --box", out)

        def entity_in(words):
            at = words.index("--entity-in")
            words[at + 3:at + 6] = ["-400", "72", "9"]

        out = self.refused(entity_in)
        self.assertIn("refused: --entity-in lift3_risen over", out)
        self.assertIn("the box lies inside no one box the read takes", out)

    def test_the_asks_hold_over_a_run_where_the_field_harvested_and_each_rode(self):
        args, then, _ = self.printed()
        names = bm.read_names(then)
        parser = bm._parser()
        save = MinecraftSave.load(self.world)
        boxes = bm.floods_boxes(self.made)
        field = self.made["wheat field"]["cells"]
        read = "field_harvested"
        held = {(read, field["chest"]): ((stock.WHEAT, 64), (stock.WHEAT_SEEDS, 64),
                                         (stock.WHEAT_SEEDS, 50))}
        states = {(read, cell): "minecraft:air" for cell in field["crops"]}
        riders = {}
        for label in ("elevator of rise 3", "elevator of rise 8"):
            cells, prefix = self.made[label]["cells"], bm.FLOODS_PREFIXES[label]
            head = cells["head"][0]
            foot = cells["foot"][0]
            riders[f"{prefix}_risen"] = [(head[0] + 0.5, head[1] + 0.2, head[2] + 0.5)]
            riders[f"{prefix}_sunk"] = [(foot[0] + 0.5, foot[1] + 0.0, foot[2] + 0.5)]
        asked = dict(then=then, counts=bm._holds_at(args.holds_at, names, parser),
                     ranges=bm._holds_between(args.holds_between, names, parser),
                     expects=bm._expects(args.expect, names, parser),
                     entities_in=bm._entities_in(args.entity_in, names, parser),
                     same_blocks=bm._sames(args.same_blocks, names, parser,
                                           "--same-blocks"))
        result = _canned(save, boxes, then, held=held, states=states, riders=riders)
        self.assertEqual(bm.seeded_faults(result, save, boxes, **asked), [])

        # Too many seeds, a crop the water left standing, a rider that never
        # rose, and a discard that found none: each found, by its words.
        many = dict(held)
        many[(read, field["chest"])] = ((stock.WHEAT, 64), (stock.WHEAT_SEEDS, 64),
                                        (stock.WHEAT_SEEDS, 64), (stock.WHEAT_SEEDS, 64),
                                        (stock.WHEAT_SEEDS, 64), (stock.WHEAT_SEEDS, 1))
        standing = dict(states)
        crop = field["crops"][9]
        standing[(read, crop)] = "minecraft:wheat[age=7]"
        lost = dict(riders)
        lost["lift8_risen"] = []
        result = _canned(save, boxes, then, held=many, states=standing, riders=lost,
                         discards=[1, 1, 0, 1])
        found = bm.seeded_faults(result, save, boxes, **asked)
        self.assertEqual(len(found), 4, found)
        self.assertTrue(any(str(field["chest"]) in line and "257" in line
                            for line in found), found)
        self.assertTrue(any(str(crop) in line and "minecraft:wheat" in line
                            for line in found), found)
        head = self.made["elevator of rise 8"]["cells"]["head"]
        self.assertIn(f"{head[0]}..{head[1]}: --entity-in asks one {RIDER} in the read "
                      f"lift8_risen, and the game's lift8_risen entity read holds none "
                      f"in the box", found)
        low, high = self.made["elevator of rise 8"]["box"]
        self.assertIn(f"the discard of {RIDER} over {low}..{high} found none there: no "
                      f"{RIDER} stood in the box to be taken away", found)

        # A rider left in its box at the last read is what the world does not
        # store, and the standing rule finds it.
        kept = dict(riders)
        cells = self.made["elevator of rise 3"]["cells"]
        kept["last"] = [(cells["foot"][0][0] + 0.5, cells["foot"][0][1],
                         cells["foot"][0][2] + 0.5)]
        result = _canned(save, boxes, then, held=held, states=states, riders=kept)
        found = bm.seeded_faults(result, save, boxes, **asked)
        self.assertEqual(found, [f"{cells['foot'][0]}: the game's last entity read holds "
                                 f"a {RIDER} there, which the world does not store"])


class FloodsRefusalTests(unittest.TestCase):
    """What the floods' world refuses, in its own words."""

    def setUp(self):
        self.directory = tempfile.mkdtemp(prefix="bench-floods-refused-")
        self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)

    def test_a_field_at_a_seamed_site_is_refused_before_anything_is_written(self):
        world = os.path.join(self.directory, "world")
        # A seamed site for the field: its corner's low sixteen bits carry.
        seamed = None
        for z in range(0, 512):
            placed = WaterHarvestField().at(-508, 72, z)
            low, high = placed.box(volume=False)
            size = tuple(b - a + 1 for a, b in zip(low, high))
            if sc.site_class(placed.corner(), size) is None:
                seamed = (-508, 72, z)
                break
        self.assertIsNotNone(seamed)
        at = tuple((label, seamed if label == "wheat field" else where)
                   for label, where in bm.FLOODS_AT)
        with mock.patch.object(bm, "FLOODS_AT", at), \
                self.assertRaises(NBTError) as caught:
            bm.floods_world(world)
        self.assertIn(f"the wheat field stands at {seamed}, a seamed site, and the "
                      f"floods' world writes it at run at an interior hash class: "
                      f"shift it by one of", str(caught.exception))
        self.assertFalse(os.path.exists(world))

    def test_a_machine_written_at_another_proof_is_refused_naming_its_family(self):
        real = Builder.machine

        def lowered(builder, placed, **kwargs):
            result = real(builder, placed, **kwargs)
            if kwargs.get("name") == "elevator of rise 8":
                result.proof = result.proof._replace(level="run")
            return result

        with mock.patch.object(Builder, "machine", lowered), \
                self.assertRaises(NBTError) as caught:
            bm.floods_world(os.path.join(self.directory, "world"))
        self.assertTrue(str(caught.exception).endswith(
            f", and the floods' world's seeded run asks it of the game only written "
            f"at tiled: vendor its family first (python tools/probe_machines.py "
            f"--version {proven.GAME_VERSION} --family elevators)"), str(caught.exception))

    def test_what_finish_finds_is_refused_and_nothing_is_saved(self):
        real = Builder.finish

        def finding(builder, *args, **kwargs):
            found = real(builder, *args, **kwargs)
            found.machines_unjudged.append("machine 'wheat field': not judged: the flood")
            return found

        world = os.path.join(self.directory, "world")
        with mock.patch.object(Builder, "finish", finding), \
                self.assertRaises(NBTError) as caught:
            bm.floods_world(world)
        self.assertEqual(str(caught.exception),
                         "finish() found what a floods' world must not hold: not "
                         "judged: machine 'wheat field': not judged: the flood")
        save = MinecraftSave.load(world)
        for label, at in bm.FLOODS_AT:
            self.assertTrue(all(save.get_block(*cell).name in AIR_BLOCKS
                                for cell in FLOODS_MACHINES[label][0].at(
                                    *at).world_cells()), label)

    def test_a_directory_that_holds_something_is_refused(self):
        with open(os.path.join(self.directory, "there"), "w") as handle:
            handle.write("x")
        code, out, _ = _quiet_main(["--make-floods", self.directory])
        self.assertEqual(code, 2, out)
        self.assertIn("refused: ", out)
        code, _, err = _quiet_main(["--make-floods", self.directory, "--wait", "3"])
        self.assertEqual(code, 2)
        self.assertIn("--make-floods makes a world and goes with nothing else, not "
                      "--wait", err)

    def test_the_steps_refuse_a_turned_machine(self):
        given = dict(_made()["made"])
        measures = bm.floods_measures(given)
        for label in ("wheat field", "elevator of rise 3"):
            with self.subTest(machine=label):
                turned = dict(given)
                machine = dict(given[label])
                machine["placed"] = machine["rule"].turned(Frame((-508, 72, 4), "west"))
                turned[label] = machine
                with self.assertRaises(NBTError) as caught:
                    bm.floods_steps(turned, measures)
                self.assertIn(f"the {label}'s steps are its rule's",
                              str(caught.exception))

    def test_a_vendored_measure_past_its_wait_is_refused(self):
        given = _made()["made"]
        real = bm._vendored_measures

        def slow(label, *args, **kwargs):
            found = dict(real(label, *args, **kwargs))
            if label == "elevator of rise 3":
                found["sunk"] = given[label]["rule"].bound() + 1
            if label == "wheat field":
                found["dry"] = 601
            return found

        with mock.patch.object(bm, "_vendored_measures", slow), \
                self.assertRaises(NBTError) as caught:
            bm.floods_measures(given)
        self.assertEqual(str(caught.exception),
                         f"fixtures/machines/{given['wheat field']['family']}.json "
                         f"measures dry of the wheat field as 601 ticks, past the 600 "
                         f"its run waits after that use")

        def slow_lift(label, *args, **kwargs):
            found = dict(real(label, *args, **kwargs))
            if label == "elevator of rise 3":
                found["sunk"] = given[label]["rule"].bound() + 1
            return found

        with mock.patch.object(bm, "_vendored_measures", slow_lift), \
                self.assertRaises(NBTError) as caught:
            bm.floods_measures(given)
        bound = given["elevator of rise 3"]["rule"].bound()
        self.assertEqual(str(caught.exception),
                         f"fixtures/machines/"
                         f"{given['elevator of rise 3']['family']}.json measures sunk of "
                         f"the elevator of rise 3 as {bound + 1} ticks, past the {bound} "
                         f"its read allows")

    def test_a_field_scenario_of_another_shape_is_refused(self):
        rule = WaterHarvestField()
        (harvest, _) = rule.scenarios()
        fewer = sc.Scenario("harvest", tuple(
            step for i, step in enumerate(harvest.steps)
            if not (isinstance(step, sc.Use)
                    and i == max(j for j, s in enumerate(harvest.steps)
                                 if isinstance(s, sc.Use)))))
        with mock.patch.object(WaterHarvestField, "scenarios", lambda self: (fewer,)), \
                self.assertRaises(NBTError) as caught:
            bm.field_plan(rule)
        self.assertIn("and the floods' run uses its lever (-1, 2, -2) 4 times",
                      str(caught.exception))

    def test_a_window_counted_from_its_own_step_is_refused(self):
        # The run waits from each use, so a window counted from a later step
        # could run past the wait; it is refused rather than under-waited.
        rule = WaterHarvestField()
        (harvest, _) = rule.scenarios()
        steps = list(harvest.steps)
        (i, taken) = next((i, s) for i, s in enumerate(steps)
                          if isinstance(s, sc.Expect) and s.name == "taken")
        steps[i] = sc.Expect(taken.at, dict(taken.props or {}), block=taken.block,
                             within=taken.within, name=taken.name, since="step")
        changed = sc.Scenario("harvest", tuple(steps))
        with mock.patch.object(WaterHarvestField, "scenarios",
                               lambda self: (changed,)), \
                self.assertRaises(NBTError) as caught:
            bm.field_plan(rule)
        self.assertIn("holds a Expect counted from its own step (since='step')",
                      str(caught.exception))


if __name__ == "__main__":
    unittest.main()
