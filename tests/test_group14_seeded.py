"""Group 14's segment S10: the seeded route's two options for a herd,
``--then place`` and ``--entities-in``, and ``--make-herds``.

``--then place X Y Z STATE`` writes a state at a cell with a full update
through protocol 1's ``place_abs``, as a scenario's ``Place`` writes the
shear station's turf; ``--entities-in NAME TYPE LOW HIGH X0 Y0 Z0 X1 Y1 Z1``
holds that LOW to HIGH entities of the type stand in the box at the read
``NAME`` -- the cramming pen's herd of 24. Both are judged in Python off the
events and the entity reads every seeded run takes: the driver, frozen, is
asked nothing new. ``--make-herds DIR`` makes the herds' world -- the
chicken cooker and the shear station at ``run, staged`` at interior hash
classes, the cramming pen at ``run`` -- and prints the ``--seeded`` command
that feeds the cooker three iron ingots and counts them in its chest, cooks
a chick spawned in its flow, stocks the pen with 25 cows and counts 24, and
shears the station's sheep by placing its turf dirt.

Nothing here starts the game: the installed game is patched to the shipped
table's, every launch is refused, and a run is answered by a canned
protocol-1 result.
"""

from __future__ import annotations

import contextlib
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

from heaton_voxel.craft.build.machines import catalog, stock  # noqa: E402
from heaton_voxel.craft.build.machines import scenario as sc  # noqa: E402
from heaton_voxel.craft.build.machines.cooker import ChickenCooker  # noqa: E402
from heaton_voxel.craft.build.machines.pens import CrammingPen  # noqa: E402
from heaton_voxel.craft.build.machines.shears import ShearStation  # noqa: E402
from heaton_voxel.craft.build.machines import proven  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.nbt import (NBTError, TAG_COMPOUND, TagByte, TagCompound,  # noqa: E402
                              TagInt, TagList, TagString)
from heaton_voxel.snbt import parse_snbt, to_snbt  # noqa: E402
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

DIRT = bm.HERDS_BITTEN
GRASS = "minecraft:grass_block[snowy=false]"
COW = stock.COW
SHEEP = stock.SHEEP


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
# --then place: the step
# --------------------------------------------------------------------------


class PlaceStepTests(unittest.TestCase):
    """``--then place`` as the bench reads, writes and plans it: one
    ``place_abs`` of the state at the cell; refused by name where the state
    is none the game has, keeps a block entity, or the cell is no cell."""

    def test_a_place_is_one_place_abs_of_the_state_at_the_cell(self):
        self.assertEqual(bm.place_step(((1, 2, 3), DIRT)),
                         {"op": "place_abs", "at": [1, 2, 3], "state": DIRT})
        self.assertEqual(bm.place_step(((1, 2, 3), GRASS))["state"], GRASS)
        # The verbs before it stand where every earlier seeded run's tests
        # hold them, and the place goes in before the spawn and the discard.
        self.assertEqual(bm.THEN_VERBS[:7], ("use", "wait", "read", "time", "grow",
                                             "press", "drop"))
        self.assertEqual(bm.THEN_VERBS[-3:], ("place", "spawn", "discard"))

    def test_a_state_the_game_lacks_or_one_keeping_a_block_entity_is_refused(self):
        with self.assertRaises(NBTError) as caught:
            bm.place_step(((1, 2, 3), "minecraft:dirtt"))
        self.assertIn("minecraft:dirtt is not a block", str(caught.exception))
        with self.assertRaises(NBTError) as caught:
            bm.place_step(((1, 2, 3), "minecraft:grass_block[snowy=maybe]"))
        with self.assertRaises(NBTError) as caught:
            bm.place_step(((1, 2, 3), "minecraft:chest"))
        self.assertEqual(str(caught.exception),
                         "a seeded run's place of minecraft:chest: it keeps a block "
                         "entity, which the driver's write makes empty, and a place "
                         "writes a block alone")
        for value, words in ((((1, 2), DIRT), "is at a cell, three whole numbers"),
                             (((1, 2, 3), 7), "a block state named by its text"),
                             (((1, 2, 3),), "is (cell, state)")):
            with self.subTest(value=value):
                with self.assertRaises(NBTError) as caught:
                    bm.place_step(value)
                self.assertIn(words, str(caught.exception))

    def test_the_parser_reads_a_place_and_the_words_read_back(self):
        parser = bm._parser()
        then = bm._then([["place", "-477", "75", "12", DIRT],
                         ["place", "-477", "75", "12", GRASS]], parser)
        self.assertEqual(then, [("place", ((-477, 75, 12), DIRT)),
                                ("place", ((-477, 75, 12), GRASS))])
        words = bm._then_words(then)
        self.assertEqual(words, ["--then", "place", -477, 75, 12, DIRT,
                                 "--then", "place", -477, 75, 12, GRASS])
        line = " ".join(shlex.quote(str(word)) for word in words)
        args = parser.parse_args(shlex.split(line))
        self.assertEqual(bm._then(args.then, parser), then)

    def test_a_malformed_place_is_a_parser_error(self):
        self.assertIn("--then place takes X Y Z STATE, the cell and the block state "
                      "written there, not place 1 2 3",
                      _parser_error("place", "1", "2", "3"))
        self.assertIn("--then place takes whole numbers for its cell, not place 1 a 3 "
                      f"{DIRT}", _parser_error("place", "1", "a", "3", DIRT))
        self.assertIn("--then place: a seeded run's place of minecraft:chest: it keeps "
                      "a block entity", _parser_error("place", "1", "2", "3",
                                                      "minecraft:chest"))
        self.assertIn("--then place: a seeded run's place of 'minecraft:stone[': "
                      "cannot parse block state",
                      _parser_error("place", "1", "2", "3", "minecraft:stone["))

    def test_a_text_that_does_not_parse_or_a_charge_is_refused(self):
        with self.assertRaises(NBTError) as caught:
            bm.place_step(((1, 2, 3), "minecraft:stone["))
        self.assertIn("a seeded run's place of 'minecraft:stone[': cannot parse",
                      str(caught.exception))
        for text in ("minecraft:tnt", "minecraft:tnt[unstable=false]"):
            with self.subTest(text=text):
                with self.assertRaises(NBTError) as caught:
                    bm.place_step(((1, 2, 3), text))
                self.assertEqual(str(caught.exception),
                                 "a seeded run's place of minecraft:tnt: it explodes, "
                                 "and protocol 1 has no fuse guard")

    def test_seeded_steps_place_after_the_first_reads(self):
        box = ((0, 0, 0), (4, 4, 4))
        then = [("place", ((1, 1, 1), DIRT)), ("wait", 40), ("read", "shorn"),
                ("place", ((1, 1, 1), GRASS))]
        steps = bm.seeded_steps([box], then=then, wait=0)
        ops = [step["op"] for step in steps]
        first = ops.index("place_abs")
        self.assertLess(ops.index("entities_abs"), first)
        self.assertEqual(steps[first], {"op": "place_abs", "at": [1, 1, 1],
                                        "state": DIRT})
        self.assertEqual(ops[first + 1], "wait")
        self.assertEqual([step for step in steps if step["op"] == "place_abs"][-1],
                         {"op": "place_abs", "at": [1, 1, 1], "state": GRASS})
        with self.assertRaises(NBTError):
            bm.seeded_steps([box], then=[("place", ((1, 1, 1), "minecraft:dirtt"))])


def _placed(cell, state) -> dict:
    return {"tick": 3, "op": "place_abs", "at": list(cell), "state": state}


def _event_faults(events, then) -> list:
    """What ``seeded_faults`` finds of ``events`` alone: no box, no read."""
    return bm.seeded_faults({"events": events, "snapshots": {}}, mock.Mock(), [],
                            then=then)


class PlaceEventTests(unittest.TestCase):
    """A place's ``place_abs`` event, judged: the state the game holds after
    it, and an event missing where the driver did not stop; a press's own
    placements left to the press."""

    DIRT_AT = ("place", ((1, 2, 3), DIRT))
    GRASS_AT = ("place", ((1, 2, 3), GRASS))

    def test_a_place_the_game_held_as_placed_passes(self):
        self.assertEqual(_event_faults([_placed((1, 2, 3), DIRT),
                                        _placed((1, 2, 3), GRASS)],
                                       [self.DIRT_AT, self.GRASS_AT]), [])
        # What the state leaves out is not asked.
        asked = ("place", ((1, 2, 3), "minecraft:grass_block"))
        self.assertEqual(_event_faults([_placed((1, 2, 3), GRASS)], [asked]), [])

    def test_another_block_or_property_than_placed_is_found(self):
        found = _event_faults([_placed((1, 2, 3), "minecraft:stone"),
                               _placed((1, 2, 3), "minecraft:grass_block[snowy=true]")],
                              [self.DIRT_AT, self.GRASS_AT])
        self.assertEqual(found, [
            f"the place of {DIRT} at (1, 2, 3): the game holds minecraft:stone there "
            f"after it",
            f"the place of {GRASS} at (1, 2, 3): the game holds "
            f"minecraft:grass_block[snowy=true] there after it"])

    def test_a_place_that_left_no_event_is_found_unless_the_driver_stopped(self):
        found = _event_faults([], [self.DIRT_AT])
        self.assertEqual(found, [f"the place of {DIRT} at (1, 2, 3) left no place_abs "
                                 f"event: the driver wrote nothing there"])
        stopped = [{"tick": 3, "op": "error", "error": "a wait too long", "step": 9}]
        found = _event_faults(stopped, [self.DIRT_AT])
        self.assertEqual(len(found), 1, found)
        self.assertIn("a wait too long", found[0])

    def test_a_press_keeps_its_own_placements_beside_a_place(self):
        # A press stands a lever in and puts its button back by place_abs;
        # beside a place elsewhere, the press's are its own and the place's
        # its own. Without a place, every placement is a press's, as before.
        lever = "minecraft:lever[face=floor,facing=north,powered=false]"
        button = "minecraft:stone_button[face=floor,facing=north,powered=false]"
        save = mock.Mock()
        save.get_block.return_value = bm.BlockState.parse(button)
        then = [("press", (5, 5, 5)), self.DIRT_AT]
        events = [_placed((5, 5, 5), lever), _placed((1, 2, 3), DIRT),
                  _placed((5, 5, 5), button)]
        found = bm.seeded_faults({"events": events, "snapshots": {}}, save, [],
                                 then=then)
        self.assertEqual(found, [])
        # Before this segment every placement was read as a press's, and the
        # place's dirt would be the press's button put back.
        self.assertTrue(bm._press_faults(events, save, None))
        self.assertEqual(bm._press_faults(events, save, None, cells={(5, 5, 5)}), [])


# --------------------------------------------------------------------------
# --entities-in
# --------------------------------------------------------------------------


#: The UUIDs the canned entities are given, one each, as the game gives
#: every entity its own: the bench counts an entity read twice, in two boxes'
#: reads, once, by its text.
_UUIDS = iter(range(1, 1 << 30))


def _cow(at):
    """An entity read's entry of a cow standing at ``at``, as
    ``_entity_reads`` gives one, its text its own."""
    text = (f'{{id:"{COW}",Pos:[{at[0]}d,{at[1]}d,{at[2]}d],'
            f'Motion:[0.0d,0.0d,0.0d],UUID:[I;{next(_UUIDS)},0,0,0]}}')
    tag = parse_snbt(text)
    return (COW, bm._floor_of(tag), tag, None, text)


class EntitiesInTests(unittest.TestCase):
    """``--entities-in NAME TYPE LOW HIGH X0 Y0 Z0 X1 Y1 Z1``: LOW to HIGH
    entities of the type whose ``Pos`` lies in the box at that read,
    wherever in it, each counted once."""

    BOXES = [((0, 0, 0), (4, 6, 4)), ((10, 0, 0), (14, 6, 4))]
    PEN = ((1, 1, 1), (1, 2, 1))

    def faults(self, entries, asked=None, ends=()):
        reads = {"culled": [entries, []]}
        asked = asked or [("culled", COW, 24, 24, *self.PEN)]
        return bm._entities_counted_faults(reads, self.BOXES, asked, ends)

    def herd(self, count):
        return [_cow((1.5, 1.6 + (i % 3) * 0.3, 1.5)) for i in range(count)]

    def test_a_count_in_its_range_passes_wherever_in_the_box(self):
        self.assertEqual(self.faults(self.herd(24)), [])
        asked = [("culled", COW, 20, 25, *self.PEN)]
        self.assertEqual(self.faults(self.herd(21), asked), [])
        # Another type in the box, and the type outside it, are not counted.
        sheep = (SHEEP, (1, 1, 1), None, None, None)
        self.assertEqual(self.faults(self.herd(24) + [sheep, _cow((3.5, 1.0, 1.5))]),
                         [])
        # An entity in two boxes' reads is counted once.
        herd = self.herd(24)
        reads = {"culled": [herd, herd]}
        self.assertEqual(bm._entities_counted_faults(
            reads, self.BOXES, [("culled", COW, 24, 24, *self.PEN)]), [])
        # None is a count like any other.
        self.assertEqual(self.faults([], [("culled", COW, 0, 0, *self.PEN)]), [])

    def test_a_count_outside_its_range_is_found(self):
        self.assertEqual(self.faults(self.herd(25)), [
            f"(1, 1, 1)..(1, 2, 1): --entities-in asks 24 {COW} in the read culled, "
            f"and the game's culled entity read holds 25 in the box"])
        asked = [("culled", COW, 20, 23, *self.PEN)]
        self.assertEqual(self.faults(self.herd(19), asked), [
            f"(1, 1, 1)..(1, 2, 1): --entities-in asks 20 to 23 {COW} in the read "
            f"culled, and the game's culled entity read holds 19 in the box"])

    def test_one_whose_text_does_not_read_is_found(self):
        unread = (COW, (1, 1, 1), None, "a bad text", "{")
        found = self.faults(self.herd(23) + [unread])
        self.assertEqual(found, [
            f"(1, 1, 1)..(1, 2, 1): --entities-in asks 24 {COW} in the read culled, "
            f"and the game's culled entity read holds one at (1, 1, 1) whose text does "
            f"not read: a bad text"])
        unsaved = (COW, (1, 1, 1), None, None, None)
        self.assertIn("that the game would not save",
                      self.faults(self.herd(23) + [unsaved])[0])

    def test_a_box_inside_no_one_box_the_read_takes_is_found(self):
        across = [("culled", COW, 1, 1, (3, 0, 0), (11, 0, 0))]
        self.assertEqual(self.faults([], asked=across), [
            "(3, 0, 0)..(11, 0, 0): --entities-in asks the read culled of a box that "
            "lies inside no one box it takes"])
        ends = [((20, 0, 0), (24, 4, 4))]
        only = [("culled", COW, 1, 1, (21, 0, 0), (22, 1, 1))]
        self.assertEqual(self.faults([], asked=only, ends=ends), [
            "(21, 0, 0)..(22, 1, 1): --entities-in asks the read culled of a box only "
            "a box read at first and last holds"])

    def test_a_read_the_steps_do_not_take_is_named(self):
        found = bm.seeded_faults({"events": [], "snapshots": {}}, mock.Mock(), [],
                                 entities_counted=[("culled", COW, 24, 24, (0, 0, 0),
                                                    (1, 1, 1))])
        self.assertIn("--entities-in asks the read 'culled', which the run's steps do "
                      "not take: its reads are first, last", found)

    def test_the_parser_reads_it_and_refuses_what_it_cannot_count(self):
        parser = bm._parser()
        args = parser.parse_args(["--entities-in", "culled", "cow", "24", "24", "1", "2",
                                  "1", "1", "1", "1"])
        names = ("first", "culled", "last")
        self.assertEqual(bm._entities_counted(args.entities_in, names, parser),
                         [("culled", COW, 24, 24, (1, 1, 1), (1, 2, 1))])
        with contextlib.redirect_stderr(io.StringIO()) as err, \
                self.assertRaises(SystemExit):
            bm._entities_counted(args.entities_in, ("first", "last"), parser)
        self.assertIn("--entities-in names the read 'culled', which the run does not "
                      "take: its reads are first, last", err.getvalue())
        for words in (["culled", "coww", "1", "1", "0", "0", "0", "1", "1", "1"],
                      ["culled", "cow", "3", "2", "0", "0", "0", "1", "1", "1"],
                      ["culled", "cow", "-1", "2", "0", "0", "0", "1", "1", "1"],
                      ["culled", "cow", "a", "2", "0", "0", "0", "1", "1", "1"],
                      ["culled", "cow", "1", "2", "0", "x", "0", "1", "1", "1"]):
            with self.subTest(words=words), self.assertRaises(NBTError):
                bm._entities_counted([words], names, parser)

    def test_without_seeded_it_is_a_parser_error(self):
        parser = bm._parser()
        args = parser.parse_args(["world", "--box", "-491", "73", "9", "-489", "76",
                                  "11", "--entities-in", "last", "cow", "0", "0",
                                  "-491", "73", "9", "-489", "76", "11"])
        with contextlib.redirect_stderr(io.StringIO()) as err, \
                self.assertRaises(SystemExit):
            bm._check_arguments(args, parser)
        self.assertIn("--entities-in goes with --seeded", err.getvalue())


# --------------------------------------------------------------------------
# --make-herds
# --------------------------------------------------------------------------


#: The rule each machine of the herds' world is, by label.
HERDS_MACHINES = {"cooker": ChickenCooker(), "pen": CrammingPen(),
                  "station": ShearStation()}

#: The world made once a process, and what made it.
_MADE = {}


def _made():
    """``{"scratch", "world", "made", "out", "code"}``: the herds' world
    made once a process by ``--make-herds`` in a scratch directory, ``made``
    what :func:`bm.herds_world` gave."""
    if not _MADE:
        scratch = tempfile.mkdtemp(prefix="bench-herds-")
        world = os.path.join(scratch, "world")
        given = {}
        real = bm.herds_world

        def making(directory):
            found = real(directory)
            given.update(found)
            return found

        with mock.patch.object(bm, "herds_world", side_effect=making):
            code, out, err = _quiet_main(["--make-herds", world])
        _MADE.update(scratch=scratch, world=world, made=given, out=out + err, code=code)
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


def _mob(kind, pos, more=""):
    return {"id": kind, "pos": list(pos),
            "nbt": f'{{id:"{kind}",Pos:[{pos[0]}d,{pos[1]}d,{pos[2]}d],'
                   f'Motion:[0.0d,0.0d,0.0d],UUID:[I;{next(_UUIDS)},0,0,0]{more}}}'}


def _canned(save, boxes, then, *, held=(), mobs=(), puts=(), places=None,
            discards=None):
    """A seeded run's protocol-1 result over ``boxes`` of ``save`` as the
    driver would write one where the game held every box as the world stores
    it at every read -- its stored carts among it -- but where told:
    ``held``, ``{(read, cell): stacks}``, the stacks the container there
    holds in that read and every read after; ``mobs``, ``{read: [entry,
    ...]}``, entity entries standing in that read alone. Each put is taken,
    each spawn makes its one entity with the free will it was asked with,
    each place holds the state placed (or ``places[i]``), and each discard
    takes ``discards[i]`` away, one by default."""
    dim = save.dimension(None)
    names = bm.read_names(then)
    held, mobs = dict(held), dict(mobs)
    texts, stored, standing = {}, {}, {}
    for index, (low, high) in enumerate(boxes):
        texts[index] = {(x, y, z): str(save.get_block(x, y, z, dimension=dim.name)
                                       .canonical())
                        for y in range(low[1], high[1] + 1)
                        for z in range(low[2], high[2] + 1)
                        for x in range(low[0], high[0] + 1)}
        tags, entities = {}, []
        for chunk in bm._chunks(low, high):
            placed, unplaced = bm._stored_block_entities(dim, chunk, low, high)
            assert not unplaced, unplaced
            for cell, tag in placed:
                tags[cell] = TagCompound((k, v) for k, v in tag.items()
                                         if k not in ("id", "x", "y", "z"))
            _, found, unread = bm._stored_entities(dim, chunk, low, high)
            assert unread is None, unread
            for _, tag in found:
                pos = [float(v) for v in tag["Pos"]]
                entities.append({"id": str(tag["id"]), "pos": pos, "nbt": to_snbt(tag)})
        stored[index], standing[index] = tags, entities
    snapshots, events = {}, [{"tick": 0, "op": "await_ticking", "waited": 600}]
    now_held = {}

    def read(name):
        for (when, cell), value in held.items():
            if when == name:
                now_held[cell] = value
        for index, (low, high) in enumerate(boxes):
            entities = {}
            for cell, tag in stored[index].items():
                if cell in now_held:
                    tag = _items(tag, now_held[cell])
                entities[",".join(str(c) for c in cell)] = to_snbt(tag)
            order = sorted(texts[index], key=lambda c: (c[1], c[2], c[0]))
            shot = _shot([texts[index][cell] for cell in order], 5)
            shot.update({"from": list(low), "to": list(high), "block_entities": entities})
            snapshots[f"{name}_{index}"] = shot
            found = list(standing[index])
            for entry in mobs.get(name, ()):
                if bm._inside(tuple(int(v // 1) for v in entry["pos"]), low, high):
                    found.append(entry)
            events.append({"tick": 5, "op": "entities_abs", "from": list(low),
                           "to": list(high), "entities": found})

    read("first")
    for at, item, count, slot in puts:
        events.append({"tick": 5, "op": "put_abs", "at": list(at), "done": True})
    taken = placing = 0
    for verb, value in then:
        if verb == "spawn":
            events.append({"tick": 6, "op": "spawn_abs", "at": list(value[0]),
                           "type": value[1], "free_will": value[3], "finalize": False,
                           "uuids": ["u"]})
        elif verb == "discard":
            count = 1 if discards is None else discards[taken]
            taken += 1
            low, high = bm._box(value[1], value[2])
            events.append({"tick": 7, "op": "discard_abs", "from": list(low),
                           "to": list(high), "count": count,
                           "by_type": {value[0]: count} if count else {},
                           "uuids": ["u"] * count})
        elif verb == "place":
            state = value[1] if places is None else places[placing]
            placing += 1
            events.append(_placed(value[0], state))
        elif verb == "read":
            read(value)
    read("last")
    assert set(names) == {key.rsplit("_", 1)[0] for key in snapshots}
    return {"id": bm.SEEDED_ID, "run": 1, "origin": [9000, 4, 9000], "rotation": "NONE",
            "dimension": dim.name, "events": events, "snapshots": snapshots}


class HerdsWorldTests(unittest.TestCase):
    """``herds_world`` and ``--make-herds``, under the shipped tables, which
    hold the cookers', pens' and shears' verdicts: each machine written at
    its proof by a plain Builder in air and apart, the cooker and the
    station at interior hash classes, ``finish()`` finding nothing; and the
    ``--seeded`` command printed, read back by the bench's own readers,
    every wait of it 40 ticks or more, every step compiled, planned with no
    game, and judged over a canned result."""

    @classmethod
    def setUpClass(cls):
        found = _made()
        cls.world, cls.made, cls.out = found["world"], found["made"], found["out"]
        assert found["code"] == 0, found["out"]

    def printed(self):
        line = _printed(self.out)
        measures = bm.herds_measures(self.made)
        self.assertEqual(line, bm.herds_command(self.world, self.made, measures))
        parser = bm._parser()
        args = parser.parse_args(shlex.split(line)[2:])
        return args, bm._then(args.then, parser), measures

    def asked(self, args, then):
        parser = bm._parser()
        names = bm.read_names(then)
        return dict(then=then, counts=bm._holds_at(args.holds_at, names, parser),
                    ranges=bm._holds_between(args.holds_between, names, parser),
                    expects=bm._expects(args.expect, names, parser),
                    entities_at=bm._entities_at(args.entity_at, names, parser),
                    entities_in=bm._entities_in(args.entity_in, names, parser),
                    entities_counted=bm._entities_counted(args.entities_in, names,
                                                          parser))

    def test_each_is_written_at_its_proof_in_air_and_apart(self):
        self.assertEqual(list(self.made), [label for label, _ in bm.HERDS_AT])
        self.assertEqual(list(self.made), list(HERDS_MACHINES))
        save = MinecraftSave.load(self.world)
        boxes = []
        for label, at in bm.HERDS_AT:
            with self.subTest(machine=label):
                made = self.made[label]
                rule = HERDS_MACHINES[label]
                entry = next(e for e in catalog.RULES if e.rule == type(rule).__name__)
                self.assertEqual(made["rule"], rule)
                self.assertIn(made["rule"], catalog.samples(entry))
                self.assertEqual(made["family"], entry.family)
                self.assertEqual(made["placed"], rule.at(*at))
                self.assertEqual(made["result"].proof.level, "run")
                self.assertEqual(bool(made["result"].proof.staged), label != "pen")
                self.assertEqual(made["box"], made["placed"].box())
                for cell, state in made["placed"].world_cells().items():
                    self.assertEqual(save.get_block(*cell).canonical(), state.canonical(),
                                     cell)
                low, high = made["box"]
                plow, phigh = bm.HERDS_PADDING
                self.assertTrue(all(plow[i] + 16 <= low[i] and high[i] <= phigh[i] - 16
                                    for i in (0, 2)))
                self.assertEqual(len(bm._chunks(low, high)), 1, (low, high))
                # finish() left nothing not judged but the machine's own nets.
                self.assertTrue(all(line.startswith(f"machine {label!r}: not judged: "
                                                    f"net ")
                                    for line in made["unjudged"]), made["unjudged"])
                self.assertEqual(bool(made["unjudged"]), label != "pen")
                boxes.append(made["box"])
        for i, (low, high) in enumerate(boxes):
            for other_low, other_high in boxes[i + 1:]:
                self.assertTrue(any(high[a] + 3 <= other_low[a] or other_high[a] + 3 <= low[a]
                                    for a in (0, 1, 2)))
        # The cooker and the station hold dust, and stand at interior classes;
        # the pen holds none.
        for label in ("cooker", "station"):
            made = self.made[label]
            placed = made["placed"]
            low, high = placed.box(volume=False)
            size = tuple(b - a + 1 for a, b in zip(low, high))
            self.assertTrue(made["positional"], label)
            self.assertIsNotNone(sc.site_class(placed.corner(), size), label)
            self.assertEqual(made["site"], sc.site_class(placed.corner(), size))
        self.assertFalse(self.made["pen"]["positional"])
        # No animal is written: the run spawns each. The carts are.
        for label, (low, high) in zip(self.made, boxes):
            kinds = sorted(str(tag["id"]) for chunk in bm._chunks(low, high)
                           for _, tag in bm._stored_entities(
                               save.dimension(None), chunk, low, high)[1])
            self.assertEqual(kinds, [] if label == "pen" else ["minecraft:hopper_minecart"])
        self.assertIn("finish() found nothing, and left 8 nets not judged", self.out)

    def test_every_wait_is_forty_ticks_or_more(self):
        args, then, _ = self.printed()
        waits = [value for verb, value in then if verb == "wait"]
        self.assertTrue(waits)
        self.assertTrue(all(wait >= 40 for wait in waits), waits)
        self.assertEqual(args.wait, bm.HERDS_SETTLE)
        self.assertGreaterEqual(bm.HERDS_SETTLE, 40)
        # 40 covers the lava's fluid tick, as the cooker's own wakes settle.
        settles = [step.settle for scenario in ChickenCooker().scenarios()
                   for step in scenario.steps if isinstance(step, sc.Wake)]
        self.assertTrue(settles)
        self.assertGreaterEqual(bm.HERDS_SETTLE, max(settles))

    def test_the_cooker_is_fed_ingots_and_cooks_a_spawned_chick(self):
        args, then, measures = self.printed()
        cells = self.made["cooker"]["cells"]
        self.assertEqual(args.vendor, "fixtures/machines/seeded/herds.json")
        self.assertEqual([bm._box(box[:3], box[3:]) for box in args.box],
                         bm.herds_boxes(self.made))
        self.assertEqual(bm._puts(args.put),
                         [(cells["hen_hopper"], stock.SORTED_FIRST, 3, 0)])
        # No egg is put, thrown or spawned anywhere in the run.
        self.assertNotIn(stock.EGG, _printed(self.out))
        chick = [value for verb, value in then
                 if verb == "spawn" and value[1] == stock.HEN]
        self.assertEqual(len(chick), 1)
        cell, kind, text, free_will = chick[0]
        self.assertEqual((cell, free_will), (cells["flow"], False))
        self.assertEqual(int(parse_snbt(text)["Age"]), -400)
        self.assertEqual(measures["cooker"]["on_slab_read"], 200)
        self.assertEqual(measures["cooker"]["cooked_read"],
                         max(measures["cooker"]["cooked"],
                             measures["cooker"]["on_slab"] + measures["cooker"]["gone"])
                         + 40)
        names = bm.read_names(then)
        self.assertEqual(names[:4], ("first", "cooker_fed", "cooker_on_slab",
                                     "cooker_cooked"))
        asked = self.asked(args, then)
        self.assertIn(("cooker_fed", cells["chest"], stock.SORTED_FIRST, 3),
                      asked["counts"])
        self.assertIn(("cooker_cooked", cells["chest"], stock.COOKED_CHICKEN, 1),
                      asked["counts"])
        self.assertIn(("cooker_on_slab", stock.HEN, cells["slab"], cells["slab"]),
                      asked["entities_in"])
        self.assertIn(("cooker_cooked", cells["chest"], stock.FEATHER, 0, 2),
                      asked["ranges"])

    def test_the_pen_is_stocked_past_its_count_and_the_station_shears(self):
        args, then, _ = self.printed()
        pen, station = self.made["pen"], self.made["station"]
        cows = [value for verb, value in then if verb == "spawn" and value[1] == COW]
        self.assertEqual(len(cows), 25)
        self.assertTrue(all(cow[0] == pen["cells"]["floor"] and cow[3] is False
                            for cow in cows))
        asked = self.asked(args, then)
        self.assertEqual(asked["entities_counted"],
                         [("pen_culled", COW, 24, 24, *pen["box"])])
        self.assertIn(("discard", (COW, *pen["box"])), then)
        self.assertIn(("pen_culled", pen["cells"]["chest"], stock.BEEF, 1, 3),
                      asked["ranges"])
        places = [value for verb, value in then if verb == "place"]
        self.assertEqual(places, [(station["cells"]["turf"], DIRT),
                                  (station["cells"]["turf"], GRASS)])
        self.assertIn(("station_shorn", station["cells"]["sheep"], SHEEP, False,
                       (("Sheared", "1b"),)), asked["entities_at"])
        self.assertIn(("station_wool", station["cells"]["chest"], stock.WOOL, 1, 3),
                      asked["ranges"])
        self.assertIn(("discard", (SHEEP, *station["box"])), then)

    def test_every_step_compiles_and_the_dry_form_plans_with_no_game(self):
        args, then, _ = self.printed()
        line = _printed(self.out)
        boxes = bm.herds_boxes(self.made)
        puts = bm._puts(args.put)
        steps = bm.seeded_steps(boxes, puts=puts, then=then, wait=args.wait)
        code, out, err = _quiet_main(shlex.split(line)[2:] + ["--dry-run"])
        self.assertEqual(code, 0, out + err)
        printed = [json.loads(text.strip()) for text in out.splitlines()
                   if text.startswith("  {")]
        self.assertEqual(printed, steps)
        ops = [step["op"] for step in printed]
        self.assertEqual(ops.count("put_abs"), 1)
        self.assertEqual(ops.count("spawn_abs"), 27)
        self.assertEqual(ops.count("discard_abs"), 2)
        self.assertEqual(ops.count("place_abs"), 2)
        self.assertTrue(all(step["free_will"] is False
                            for step in printed if step["op"] == "spawn_abs"))
        self.assertIn(f"seeded: 3 boxes in {OVERWORLD}", out)
        self.assertIn("a dry run: nothing run, nothing written", out)

    def refused(self, edit):
        words = shlex.split(_printed(self.out))[2:]
        edit(words)
        code, out, err = _quiet_main(words + ["--dry-run"])
        self.assertEqual(code, 2, out + err)
        self.assertIn("nothing run, nothing written", out)
        self.assertNotIn('"op"', out)
        return out

    def test_a_place_or_a_count_outside_every_box_is_refused_before_it_runs(self):
        def place(words):
            at = words.index("place")
            words[at + 1:at + 4] = ["-400", "80", "10"]

        out = self.refused(place)
        self.assertIn(f"refused: --then place of {DIRT} at (-400, 80, 10): the cell lies "
                      f"in no box", out)

        def counted(words):
            at = words.index("--entities-in")
            words[at + 5:at + 8] = ["-400", "72", "9"]

        out = self.refused(counted)
        self.assertIn("refused: --entities-in pen_culled over", out)
        self.assertIn("the box lies inside no one box the read takes", out)

    def test_the_asks_hold_over_a_run_where_each_machine_worked(self):
        args, then, _ = self.printed()
        save = MinecraftSave.load(self.world)
        boxes = bm.herds_boxes(self.made)
        puts = bm._puts(args.put)
        cooker, pen, station = (self.made[label]["cells"]
                                for label in ("cooker", "pen", "station"))
        ingots = (stock.SORTED_FIRST, 3)
        held = {("cooker_fed", cooker["chest"]): (ingots,),
                ("cooker_cooked", cooker["chest"]): (ingots, (stock.COOKED_CHICKEN, 1),
                                                     (stock.FEATHER, 1)),
                ("pen_culled", pen["chest"]): ((stock.BEEF, 2), (stock.LEATHER, 1)),
                ("station_wool", station["chest"]): ((stock.WOOL, 2),)}
        slab = cooker["slab"]
        floor = pen["floor"]
        sheep = station["sheep"]
        herd = [_mob(COW, (floor[0] + 0.5, floor[1] + 0.625 + (i % 2) * 0.01,
                           floor[2] + 0.5)) for i in range(24)]
        mobs = {"cooker_on_slab": [_mob(stock.HEN, (slab[0] + 0.5, slab[1] + 0.5,
                                                    slab[2] + 0.5))],
                "pen_culled": herd,
                "station_shorn": [_mob(SHEEP, (sheep[0] + 0.5, sheep[1], sheep[2] + 0.5),
                                       ",Sheared:1b")],
                "station_wool": [_mob(SHEEP, (sheep[0] + 0.5, sheep[1], sheep[2] + 0.5),
                                      ",Sheared:1b")]}
        asked = self.asked(args, then)
        result = _canned(save, boxes, then, held=held, mobs=mobs, puts=puts)
        self.assertEqual(bm.seeded_faults(result, save, boxes, **asked), [])

        # Twenty-five cows left standing, no chick on the slab, a turf the game
        # took for stone, a discard that found none, and wool past three: each
        # found, by its words.
        more = dict(mobs)
        more["pen_culled"] = herd + [_mob(COW, (floor[0] + 0.5, floor[1] + 1.2,
                                                floor[2] + 0.5))]
        more["cooker_on_slab"] = []
        woolly = dict(held)
        woolly[("station_wool", station["chest"])] = ((stock.WOOL, 4),)
        result = _canned(save, boxes, then, held=woolly, mobs=more, puts=puts,
                         places=["minecraft:stone", GRASS], discards=[0, 1])
        found = bm.seeded_faults(result, save, boxes, **asked)
        self.assertEqual(len(found), 5, found)
        low, high = self.made["pen"]["box"]
        self.assertIn(f"{low}..{high}: --entities-in asks 24 {COW} in the read "
                      f"pen_culled, and the game's pen_culled entity read holds 25 in "
                      f"the box", found)
        self.assertIn(f"{slab}..{slab}: --entity-in asks one {stock.HEN} in the read "
                      f"cooker_on_slab, and the game's cooker_on_slab entity read holds "
                      f"none in the box", found)
        self.assertIn(f"the place of {DIRT} at {station['turf']}: the game holds "
                      f"minecraft:stone there after it", found)
        self.assertIn(f"the discard of {COW} over {low}..{high} found none there: no "
                      f"{COW} stood in the box to be taken away", found)
        self.assertTrue(any(str(station["chest"]) in line and "4" in line
                            for line in found), found)

        # A cow left in the pen at the last read is what the world does not
        # store, and the standing rule finds it.
        kept = dict(mobs)
        kept["last"] = [_mob(COW, (floor[0] + 0.5, floor[1] + 0.625, floor[2] + 0.5))]
        result = _canned(save, boxes, then, held=held, mobs=kept, puts=puts)
        found = bm.seeded_faults(result, save, boxes, **asked)
        self.assertEqual(found, [f"{floor}: the game's last entity read holds a {COW} "
                                 f"there, which the world does not store"])


class HerdsRefusalTests(unittest.TestCase):
    """What the herds' world refuses, in its own words."""

    def setUp(self):
        self.directory = tempfile.mkdtemp(prefix="bench-herds-refused-")
        self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)

    def test_a_cooker_at_a_seamed_site_is_refused_before_anything_is_written(self):
        world = os.path.join(self.directory, "world")
        seamed = None
        for z in range(0, 512):
            placed = ChickenCooker().at(-508, 72, z)
            low, high = placed.box(volume=False)
            size = tuple(b - a + 1 for a, b in zip(low, high))
            if sc.site_class(placed.corner(), size) is None:
                seamed = (-508, 72, z)
                break
        self.assertIsNotNone(seamed)
        at = tuple((label, seamed if label == "cooker" else where)
                   for label, where in bm.HERDS_AT)
        with mock.patch.object(bm, "HERDS_AT", at), \
                self.assertRaises(NBTError) as caught:
            bm.herds_world(world)
        self.assertIn(f"the cooker machine holds dust or a piston and stands at "
                      f"{seamed}, a seamed site", str(caught.exception))
        # Nothing of any machine is written.
        save = MinecraftSave.load(world)
        for label, where in at:
            placed = HERDS_MACHINES[label].at(*where)
            self.assertTrue(all(save.get_block(*cell).name in bm.AIR_BLOCKS
                                for cell in placed.world_cells()), label)

    def test_what_finish_finds_is_refused(self):
        real = bm.Builder.finish

        def finding(builder, *args, **kwargs):
            found = real(builder, *args, **kwargs)
            found.machines_unjudged.append("machine 'pen': not judged: net drops: x")
            return found

        with mock.patch.object(bm.Builder, "finish", finding), \
                self.assertRaises(NBTError) as caught:
            bm.herds_world(os.path.join(self.directory, "world"))
        self.assertEqual(str(caught.exception),
                         "finish() found what a herds' world must not hold: not "
                         "judged: machine 'pen': not judged: net drops: x")

    def test_a_directory_that_holds_something_is_refused(self):
        with open(os.path.join(self.directory, "there"), "w") as handle:
            handle.write("x")
        code, out, _ = _quiet_main(["--make-herds", self.directory])
        self.assertEqual(code, 2, out)
        self.assertIn("refused: ", out)
        code, _, err = _quiet_main(["--make-herds", self.directory, "--wait", "3"])
        self.assertEqual(code, 2)
        self.assertIn("--make-herds makes a world and goes with nothing else, not "
                      "--wait", err)

    def test_the_steps_refuse_a_turned_machine(self):
        given = dict(_made()["made"])
        measures = bm.herds_measures(given)
        for label in ("cooker", "pen", "station"):
            with self.subTest(machine=label):
                turned = dict(given)
                machine = dict(given[label])
                machine["placed"] = machine["rule"].turned(Frame((-508, 72, 4), "west"))
                turned[label] = machine
                with self.assertRaises(NBTError) as caught:
                    bm.herds_steps(turned, measures)
                self.assertIn(f"the {label}'s steps are its rule's",
                              str(caught.exception))

    def test_a_vendored_measure_its_reads_do_not_cover_is_refused(self):
        given = _made()["made"]
        real = bm._vendored_spans
        for label, measure, span, words in (
                ("cooker", "on_slab", (190, 190), "on the slab at 190 ticks"),
                ("cooker", "on_slab", (9, 170), "on the slab at 9 to 170 ticks"),
                ("cooker", "gone", (150, 150), "gone at 159"),
                ("cooker", "gone", (150, 400), "gone at 159 to 409"),
                ("pen", "culled", (601, 601), "cull at 601 ticks"),
                ("pen", "culled", (11, 601), "cull at 11 to 601 ticks"),
                ("station", "shorn", (41, 41), "shorn at 41 ticks, past the 40"),
                ("station", "shorn", (6, 41), "shorn at 6 to 41 ticks, past the 40")):
            def slow(name, *args, _label=label, _measure=measure, _span=span,
                     **kwargs):
                found = dict(real(name, *args, **kwargs))
                if name == _label:
                    found[_measure] = _span
                return found

            with self.subTest(label=label, measure=measure, span=span), \
                    mock.patch.object(bm, "_vendored_spans", slow), \
                    self.assertRaises(NBTError) as caught:
                bm.herds_measures(given)
            self.assertIn(words, str(caught.exception))

    def test_a_measure_its_copies_gave_apart_is_read_from_the_spread(self):
        # A record keeps a measure in ``measures`` only where every copy gave
        # it alike; the pen's cull falls on a chance tick, so a rerun's
        # record may carry it in its spread alone, as seven of its eight
        # frames do now. The run reads the latest of the spread, and is
        # refused only where it holds no span at all.
        given = _made()["made"]
        real_cases, real_spread = bm._family_cases, bm._record_spread
        family = given["pen"]["family"]

        def stripped(name, *args, **kwargs):
            records = real_cases(name, *args, **kwargs)
            if name != family:
                return records
            return tuple(r._replace(measures={k: v for k, v in r.measures.items()
                                              if k not in ("culled", "beef",
                                                           "leather")})
                         for r in records)

        def spread(name, record, _culled=(11, 13)):
            found = dict(real_spread(name, record))
            if name == family:
                found.pop("culled", None)
                if _culled is not None:
                    found["culled"] = list(_culled)
            return found

        with mock.patch.object(bm, "_family_cases", stripped), \
                mock.patch.object(bm, "_record_spread", spread):
            measures = bm.herds_measures(given)
        self.assertEqual(measures["pen"]["culled"], 13)
        with mock.patch.object(bm, "_family_cases", stripped), \
                mock.patch.object(bm, "_record_spread",
                                  lambda name, record: spread(name, record, None)), \
                self.assertRaises(NBTError) as caught:
            bm.herds_measures(given)
        self.assertIn("measures culled of the pen machine as [None, None]",
                      str(caught.exception))

    def test_the_spread_is_read_off_the_fixtures_own_case(self):
        given = _made()["made"]
        pen = given["pen"]
        (scenario,) = (s for s in pen["rule"].scenarios() if s.name == "crammed")
        record = bm._vendored_record("pen", pen["placed"], scenario, pen["family"])
        spread = bm._record_spread(pen["family"], record)
        low, high = spread["culled"]
        self.assertLessEqual(low, high)
        self.assertEqual(bm._vendored_spans("pen", pen["placed"], scenario,
                                            pen["family"], ("culled",)),
                         {"culled": (low, high)})

if __name__ == "__main__":
    unittest.main()
