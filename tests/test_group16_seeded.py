"""Group 16's segment S7: ``--make-dungeon``.

``--make-dungeon DIR`` makes the dungeon's world -- the mob tower at ``run,
staged`` at an interior hash class, and the spawner grinder at ``run``, dug
into stone round a zombie's spawner the maker sets there -- and prints the
``--seeded`` command that floods the tower over eight zombies, reads it dry,
empty and with their flesh in its chest, and drops six zombies down the
grinder and counts them at its window. It asks nothing the bench had not:
every option of the command is an earlier group's.

Nothing here starts the game: the installed game is patched to the shipped
table's, every launch is refused, and a run is answered by a canned
protocol-1 result.
"""

from __future__ import annotations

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

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft.build.machines import catalog, ecology, proven, stock  # noqa: E402
from heaton_voxel.craft.build.machines import scenario as sc  # noqa: E402
from heaton_voxel.craft.build.machines.grinder import SpawnerGrinder  # noqa: E402
from heaton_voxel.craft.build.machines.mobtower import MobTower  # noqa: E402
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from heaton_voxel.snbt import parse_snbt, to_snbt  # noqa: E402
from heaton_voxel.world import OVERWORLD, MinecraftSave  # noqa: E402
from tests.test_group14_seeded import (  # noqa: E402
    _canned, _mob, _printed, _quiet_main, bm)

ZOMBIE = stock.ZOMBIE
FLESH = stock.ROTTEN_FLESH
AIR = "minecraft:air"

#: The rule each machine of the dungeon's world is, by label.
MACHINES = {"tower": MobTower(), "grinder": SpawnerGrinder()}

#: The world made once a process, and what made it.
_MADE = {}


def _made():
    """``{"scratch", "world", "made", "out", "code"}``: the dungeon's world
    made once a process by ``--make-dungeon`` in a scratch directory,
    ``made`` what :func:`bm.dungeon_world` gave."""
    if not _MADE:
        scratch = tempfile.mkdtemp(prefix="bench-dungeon-")
        world = os.path.join(scratch, "world")
        given = {}
        real = bm.dungeon_world

        def making(directory):
            found = real(directory)
            given.update(found)
            return found

        with mock.patch.object(bm, "dungeon_world", side_effect=making):
            code, out, err = _quiet_main(["--make-dungeon", world])
        _MADE.update(scratch=scratch, world=world, made=given, out=out + err, code=code)
    return _MADE


def _measures():
    """The waits of the world :func:`_made` made, worked out once."""
    if "measures" not in _made():
        _MADE["measures"] = bm.dungeon_measures(_MADE["made"])
    return _MADE["measures"]


def tearDownModule():
    if _MADE:
        shutil.rmtree(_MADE["scratch"], ignore_errors=True)


def _set_states(result, boxes, name, states) -> None:
    """Make the canned ``result`` hold ``states``, ``{cell: state text}``, at
    the read ``name`` alone."""
    for index, (low, high) in enumerate(boxes):
        shot = result["snapshots"][f"{name}_{index}"]
        order = {cell: i for i, cell in enumerate(
            (x, y, z) for y in range(low[1], high[1] + 1)
            for z in range(low[2], high[2] + 1)
            for x in range(low[0], high[0] + 1))}
        for cell, text in states.items():
            if cell in order:
                if text not in shot["palette"]:
                    shot["palette"].append(text)
                shot["cells"][order[cell]] = shot["palette"].index(text)


class DungeonWorldTests(unittest.TestCase):
    """``dungeon_world`` and ``--make-dungeon``, under the shipped table,
    which holds the towers' and grinders' verdicts: both machines written at
    ``run``, the tower in air at an interior hash class and the grinder in
    stone round a zombie's spawner; and the ``--seeded`` command printed,
    read back by the bench's own readers, planned with no game, and judged
    over a canned result both ways."""

    @classmethod
    def setUpClass(cls):
        found = _made()
        cls.world, cls.made, cls.out = found["world"], found["made"], found["out"]
        assert found["code"] == 0, found["out"]
        cls.save = MinecraftSave.load(cls.world)
        cls.measures = _measures()
        cls.whole = None

    def stored(self, cell, **moved) -> str:
        """The state the world stores at ``cell``, its properties ``moved``."""
        state = self.save.get_block(*cell)
        self.assertLessEqual(set(moved), set(state.properties))
        return str(BlockState(state.name, {**state.properties, **moved}).canonical())

    def printed(self):
        line = _printed(self.out)
        self.assertEqual(line, bm.dungeon_command(self.world, self.made, self.measures))
        parser = bm._parser()
        args = parser.parse_args(shlex.split(line)[2:])
        then = bm._then(args.then, parser)
        names = bm.read_names(then)
        asked = dict(then=then, counts=bm._holds_at(args.holds_at, names, parser),
                     ranges=bm._holds_between(args.holds_between, names, parser),
                     expects=bm._expects(args.expect, names, parser),
                     same_blocks=bm._sames(args.same_blocks, names, parser,
                                           "--same-blocks"),
                     entities_counted=bm._entities_counted(args.entities_in, names,
                                                           parser))
        return args, then, asked

    # -- the world -----------------------------------------------------------

    def test_both_are_written_at_run_and_apart(self):
        self.assertEqual(list(self.made), list(MACHINES))
        save = MinecraftSave.load(self.world)
        boxes = []
        for label, at in bm.DUNGEON_AT:
            with self.subTest(machine=label):
                made, rule = self.made[label], MACHINES[label]
                entry = next(e for e in catalog.RULES if e.rule == type(rule).__name__)
                self.assertEqual(made["rule"], rule)
                self.assertIn(rule, catalog.samples(entry))
                self.assertEqual(made["family"], entry.family)
                self.assertEqual(made["placed"], rule.at(*at))
                proof = made["result"].proof
                self.assertEqual(proof.level, "run")
                self.assertEqual(bool(proof.staged), label == "tower")
                self.assertIn(proven.GAME_VERSION, str(proof).split(":")[0])
                for cell, state in made["placed"].world_cells().items():
                    self.assertEqual(save.get_block(*cell).canonical(),
                                     state.canonical(), cell)
                for cell in made["placed"].world_volume():
                    if cell not in made["placed"].world_cells():
                        self.assertIn(save.get_block(*cell).name, bm.AIR_BLOCKS)
                low, high = made["box"]
                plow, phigh = bm.DUNGEON_PADDING
                self.assertTrue(all(plow[i] + 16 <= low[i] and high[i] <= phigh[i] - 16
                                    for i in (0, 2)))
                boxes.append(made["box"])
        (_, high), (other_low, _) = boxes
        self.assertLessEqual(high[0] + 3 + bm.DUNGEON_MARGIN, other_low[0])
        self.assertIn("the tower at run, staged, the grinder at run; finish() found "
                      "nothing, and left 1 finding not judged", self.out)

    def test_the_tower_is_at_an_interior_class_and_the_grinder_at_any(self):
        tower, grinder = self.made["tower"], self.made["grinder"]
        low, high = tower["placed"].box(volume=False)
        size = tuple(b - a + 1 for a, b in zip(low, high))
        self.assertTrue(tower["positional"])
        self.assertIsNotNone(tower["site"])
        self.assertEqual(tower["site"], sc.site_class(tower["placed"].corner(), size))
        self.assertFalse(grinder["positional"])
        self.assertEqual(len(bm._chunks(*grinder["box"])), 1)
        self.assertEqual([bm._door_finding(line, tower) for line in tower["unjudged"]],
                         ["nets"])
        self.assertEqual(grinder["unjudged"], ())

    def test_a_zombies_spawner_stands_in_stone_as_the_game_stores_one(self):
        save = MinecraftSave.load(self.world)
        cells, box = self.made["grinder"]["cells"], self.made["grinder"]["box"]
        cell = cells["spawner"]
        found = ecology.spawner_at(save, cell)
        self.assertEqual((found.mob, found.why), (ZOMBIE, None))
        chunk = (cell[0] >> 4, cell[2] >> 4)
        stored, faults = bm._stored_block_entities(save.dimension(None), chunk, cell,
                                                   cell)
        self.assertEqual(faults, [])
        ((_, tag),) = stored
        self.assertEqual(to_snbt(parse_snbt(bm.DUNGEON_SPAWNER_NBT)),
                         to_snbt(type(tag)((k, v) for k, v in tag.items()
                                           if k not in ("id", "x", "y", "z",
                                                        "keepPacked"))))
        low, high = box
        for axis in range(3):
            for edge in (low[axis] - bm.DUNGEON_MARGIN, high[axis] + bm.DUNGEON_MARGIN):
                beside = [low[0], low[1], low[2]]
                beside[axis] = edge
                self.assertEqual(save.get_block(*beside).name, "minecraft:stone")
        # The alcove off the landing is the owner's: still stone.
        for local in SpawnerGrinder.ALCOVE:
            self.assertEqual(save.get_block(
                *self.made["grinder"]["placed"].world_cell(local)).name,
                "minecraft:stone")
        # No monster is written.
        for low, high in bm.dungeon_boxes(self.made):
            for chunk in bm._chunks(low, high):
                _, entities, unread = bm._stored_entities(save.dimension(None), chunk,
                                                          low, high)
                self.assertEqual((entities, unread), ([], None))

    # -- the command ---------------------------------------------------------

    def test_the_tower_is_flooded_over_eight_zombies_and_stopped(self):
        args, then, asked = self.printed()
        cells = self.made["tower"]["cells"]
        placed = self.made["tower"]["placed"]
        self.assertEqual(args.vendor, "fixtures/machines/seeded/dungeon.json")
        self.assertEqual([bm._box(box[:3], box[3:]) for box in args.box],
                         bm.dungeon_boxes(self.made))
        spawns, rest = then[:8], then[8:]
        self.assertEqual([verb for verb, _ in spawns], ["spawn"] * 8)
        stood = {cell for _, (cell, *_) in spawns}
        self.assertEqual(len(stood), 8)
        may = {placed.world_cell(cell) for cell in MobTower().spawn_cells}
        self.assertLessEqual(stood, may)
        self.assertEqual({cell[1] for cell in stood}, {cell[1] for cell in may})
        for _, (_, kind, text, free_will) in spawns:
            self.assertEqual((kind, free_will), (ZOMBIE, False))
            self.assertEqual(int(parse_snbt(text)["PersistenceRequired"]), 1)
        # Far 59, dry 571, and 200 ticks into the flood of 1,052, as the
        # vendored scenario stops it.
        self.assertEqual(rest[:7], [
            ("use", cells["lever"]), ("wait", 99), ("read", "tower_flooded"),
            ("wait", 512), ("read", "tower_dry"),
            ("wait", 641), ("use", cells["lever"])])
        flooded = {cell: state for name, cell, state in asked["expects"]
                   if name == "tower_flooded"}
        self.assertEqual({cell: state.properties["level"]
                          for cell, state in flooded.items()},
                         {**dict.fromkeys(cells["heads"], "0"),
                          **dict.fromkeys(cells["ends"], "7")})
        self.assertEqual(len(cells["heads"]), 12)
        self.assertEqual(len(set(cells["heads"]) | set(cells["ends"])), 24)
        for name, item in (("tower_flooded", stock.BUCKET),
                           ("tower_dry", stock.WATER_BUCKET),
                           ("last", stock.WATER_BUCKET)):
            self.assertEqual({row[1] for row in asked["counts"]
                              if row[0] == name and row[2:] == (item, 1)},
                             set(cells["dispensers"]), name)
        self.assertIn(("tower_dry", cells["chest"], FLESH, 1, 16), asked["ranges"])
        self.assertIn(("last", cells["clock"], stock.COUNTER, 64), asked["counts"])
        self.assertIn(("tower_dry", ZOMBIE, 0, 0, *self.made["tower"]["box"]),
                      asked["entities_counted"])

    def test_six_zombies_are_dropped_and_counted_at_the_window(self):
        args, then, asked = self.printed()
        made = self.made["grinder"]
        cells, placed = made["cells"], made["placed"]
        dropped = then[15:]
        self.assertEqual([verb for verb, _ in dropped],
                         ["spawn"] * 6 + ["wait", "read", "discard"])
        falls = {placed.world_cell(step.at) for step in bm._spawned(MACHINES["grinder"],
                                                                   "falls")}
        cells_of = [value[0] for verb, value in dropped if verb == "spawn"]
        self.assertEqual(len(set(cells_of)), 6)
        self.assertLessEqual(set(cells_of), falls)
        self.assertTrue(all(value[1] == ZOMBIE and value[3] is False
                            for verb, value in dropped if verb == "spawn"))
        self.assertEqual(dropped[6:], [("wait", 300), ("read", "grinder_landed"),
                                       ("discard", (ZOMBIE, *made["box"]))])
        # A range, since a spawner that woke would add its own.
        self.assertIn(("grinder_landed", ZOMBIE, 6, 24, *cells["window"]),
                      asked["entities_counted"])
        x, y, z = cells["hopper"]
        self.assertEqual(cells["window"], ((x, y, z), (x, y + 2, z)))
        self.assertEqual(asked["same_blocks"], [("first", "last", made["box"])])
        self.assertGreater(args.wait, 6000)

    def test_the_command_asks_this_and_nothing_else(self):
        """Every ask of the command, whole, so that one dropped is found."""
        _, _, asked = self.printed()
        tower, grinder = self.made["tower"]["cells"], self.made["grinder"]["cells"]
        lanes = (*tower["heads"], *tower["ends"])
        self.assertEqual((len(lanes), len(tower["dispensers"])), (24, 12))
        self.assertEqual(set(tower["hoppers"]), {
            self.made["tower"]["placed"].world_cell(cell)
            for cell in MobTower().hoppers})

        self.assertEqual(
            sorted((name, cell, str(state))
                   for name, cell, state in asked["expects"]),
            sorted([("tower_flooded", cell, "minecraft:water[level=0]")
                    for cell in tower["heads"]]
                   + [("tower_flooded", cell, "minecraft:water[level=7]")
                      for cell in tower["ends"]]
                   + [(name, cell, AIR) for name in ("tower_dry", "last")
                      for cell in lanes]
                   + [(name, cell, "minecraft:dispenser[triggered=false]")
                      for name in ("tower_dry", "last")
                      for cell in tower["dispensers"]]
                   + [("last", tower["lever"], "minecraft:lever[powered=false]"),
                      ("grinder_landed", grinder["spawner"], "minecraft:spawner")]))
        self.assertEqual(
            sorted(asked["counts"], key=str),
            sorted([("tower_flooded", cell, stock.BUCKET, 1)
                    for cell in tower["dispensers"]]
                   + [(name, cell, stock.WATER_BUCKET, 1)
                      for name in ("tower_dry", "last")
                      for cell in tower["dispensers"]]
                   + [("last", tower["clock"], stock.COUNTER, 64)]
                   + [("last", cell, None, 0) for cell in tower["hoppers"]]
                   + [("last", grinder["hopper"], None, 0),
                      ("last", grinder["chest"], None, 0)], key=str))
        self.assertEqual(
            sorted(asked["ranges"], key=str),
            sorted([("tower_dry", tower["chest"], FLESH, 1, 16),
                    ("last", tower["chest"], FLESH, 1, 16),
                    ("last", tower["chest"], None, 1, 16)], key=str))
        self.assertEqual(asked["entities_counted"], [
            ("tower_dry", ZOMBIE, 0, 0, *self.made["tower"]["box"]),
            ("grinder_landed", ZOMBIE, 6, 24, *grinder["window"])])
        self.assertEqual(asked["same_blocks"],
                         [("first", "last", self.made["grinder"]["box"])])

    def test_the_player_stands_too_far_to_wake_the_spawner(self):
        player = bm.stand_of(bm.dungeon_boxes(self.made))
        spawner = self.made["grinder"]["cells"]["spawner"]
        reach = int(parse_snbt(bm.DUNGEON_SPAWNER_NBT)["RequiredPlayerRange"])
        self.assertEqual(bm.DUNGEON_WAKES, reach)
        self.assertGreater(sum((a - b) ** 2 for a, b in zip(player, spawner)),
                           (reach + 1) ** 2)
        with mock.patch.object(bm, "DUNGEON_WAKES", 60), \
                self.assertRaises(NBTError) as caught:
            bm.dungeon_command(self.world, self.made, self.measures)
        self.assertIn(f"the run's player would stand at {player}, within 60 blocks",
                      str(caught.exception))

    def test_the_dry_form_plans_the_steps_with_no_game(self):
        args, then, _ = self.printed()
        code, out, err = _quiet_main(shlex.split(_printed(self.out))[2:] + ["--dry-run"])
        self.assertEqual(code, 0, out + err)
        printed = [json.loads(text.strip()) for text in out.splitlines()
                   if text.startswith("  {")]
        self.assertEqual(printed, bm.seeded_steps(bm.dungeon_boxes(self.made), then=then,
                                                  wait=args.wait))
        ops = [step["op"] for step in printed]
        self.assertEqual((ops.count("spawn_abs"), ops.count("pull_abs"),
                          ops.count("discard_abs")), (14, 2, 1))
        self.assertIn(f"seeded: 2 boxes in {OVERWORLD}", out)
        self.assertIn("a dry run: nothing run, nothing written", out)

    # -- canned reads --------------------------------------------------------

    def canned(self, then, *, flooded=True, dried=True, survivor=False, flesh=7,
               waiting=6, stopped=True, last=(), states=(), items=()):
        """The result of a run where both machines worked, or as told:
        whether the tower's water was laid, and taken back; a zombie alive
        in it at the dry read; its chest's flesh; how many zombies wait at
        the grinder's window; whether the tower came to rest once its lever
        was back; what stands in the last read; the ``states``, ``(read,
        cell, state)``, a read holds in place of the world's; and the
        ``items``, ``(cell, item, count)``, a container holds in the last."""
        boxes = bm.dungeon_boxes(self.made)
        tower, grinder = self.made["tower"]["cells"], self.made["grinder"]["cells"]
        if self.whole is None:
            # The world as it stands at every read, made once: a run is this
            # with what it changed laid over it.
            type(self).whole = _canned(self.save, boxes, then)
        result = {**self.whole, "events": [dict(e) for e in self.whole["events"]],
                  "snapshots": {
                      name: {**shot, "palette": list(shot["palette"]),
                             "cells": list(shot["cells"]),
                             "block_entities": dict(shot["block_entities"])}
                      for name, shot in self.whole["snapshots"].items()}}
        names = bm.read_names(then)

        def holds(name, cell, item, count):
            key = ",".join(str(v) for v in cell)
            stacks = (f'{{Slot:0b,id:"{item}",count:{count}}}' if count else "")
            for read in names[names.index(name):]:
                index = bm._read_index(boxes, (), read, cell)
                entities = result["snapshots"][f"{read}_{index}"]["block_entities"]
                tag = parse_snbt(entities[key])
                tag["Items"] = parse_snbt(f"{{Items:[{stacks}]}}")["Items"]
                entities[key] = to_snbt(tag)

        def stands(name, index, entry):
            reads = [e for e in result["events"] if e["op"] == "entities_abs"]
            read = reads[names.index(name) * len(boxes) + index]
            read["entities"] = [*read["entities"], entry]

        for cell in tower["dispensers"]:
            for name, there in (("tower_flooded", not flooded), ("tower_dry", dried),
                                ("last", stopped)):
                holds(name, cell, stock.WATER_BUCKET if there else stock.BUCKET, 1)
        holds("tower_dry", tower["chest"], FLESH, flesh)
        x, y, z = grinder["hopper"]
        for _ in range(waiting):
            stands("grinder_landed", 1, _mob(ZOMBIE, (x + 0.5, y + 1.0, z + 0.5)))
        for entry in last:
            stands("last", 1, entry)
        if survivor:
            a, b, c = tower["hoppers"][3]
            stands("tower_dry", 0, _mob(ZOMBIE, (a + 0.5, b + 0.7, c + 0.5)))
        water = {**dict.fromkeys(tower["heads"], "minecraft:water[level=0]"),
                 **dict.fromkeys(tower["ends"], "minecraft:water[level=7]")}
        for name, wet in (("tower_flooded", flooded), ("tower_dry", not dried),
                          ("last", not stopped)):
            if wet:
                _set_states(result, boxes, name, water)
        for name, cell, text in states:
            _set_states(result, boxes, name, {cell: text})
        for cell, item, count in items:
            holds("last", cell, item, count)
        return result, boxes

    def judged(self, **told):
        _, then, asked = self.printed()
        result, boxes = self.canned(then, **told)
        return bm.seeded_faults(result, self.save, boxes, **asked)

    def test_the_asks_hold_over_a_run_where_both_worked(self):
        self.assertEqual(self.judged(), [])
        # More at the window, a spawner's own among them, and the least and
        # the most flesh, are chance.
        for told in (dict(waiting=24), dict(flesh=1), dict(flesh=16)):
            with self.subTest(**told):
                self.assertEqual(self.judged(**told), [])

    def test_a_tower_that_never_floods_or_never_dries_is_found(self):
        tower = self.made["tower"]["cells"]
        found = self.judged(flooded=False)
        self.assertEqual(len(found), 24 + 12, found)
        for cell in (*tower["heads"], *tower["ends"], *tower["dispensers"]):
            self.assertTrue(any(str(cell) in line for line in found), cell)
        # The twin's way: the water laid and not taken back.
        found = self.judged(dried=False)
        self.assertEqual(len(found), 24 + 12, found)
        self.assertTrue(all("tower_dry" in line for line in found), found)
        # Dry once and left flooded: the last read alone says it.
        found = self.judged(stopped=False)
        self.assertEqual(len(found), 24 + 12, found)
        self.assertTrue(all("last" in line for line in found), found)

    def test_a_zombie_left_or_no_flesh_is_found(self):
        low, high = self.made["tower"]["box"]
        self.assertEqual(self.judged(survivor=True), [
            f"{low}..{high}: --entities-in asks 0 {ZOMBIE} in the read tower_dry, and "
            f"the game's tower_dry entity read holds 1 in the box"])
        chest = self.made["tower"]["cells"]["chest"]
        for flesh in (0, 17):
            with self.subTest(flesh=flesh):
                found = self.judged(flesh=flesh)
                self.assertEqual(len(found), 3, found)
                self.assertTrue(all(str(chest) in line for line in found), found)

    def test_a_machine_not_come_to_rest_is_found(self):
        tower, grinder = self.made["tower"]["cells"], self.made["grinder"]["cells"]
        dispenser = tower["dispensers"][0]
        # A state the world does not hold, at the one read that asks it.
        for name, cell, text in (
                ("last", tower["lever"], self.stored(tower["lever"], powered="true")),
                ("tower_dry", dispenser, self.stored(dispenser, triggered="true")),
                ("last", dispenser, self.stored(dispenser, triggered="true")),
                ("grinder_landed", grinder["spawner"], AIR)):
            with self.subTest(read=name, cell=cell):
                found = self.judged(states=[(name, cell, text)])
                asks = [line for line in found if "--expect asked" in line]
                self.assertEqual(len(asks), 1, found)
                self.assertTrue(asks[0].startswith(f"{cell}: "), asks)
                self.assertIn(f"in the read {name}, and the game held {text}", asks[0])
        # An item left on its way, in any hopper of the line or the grinder.
        for cell in (*tower["hoppers"], grinder["hopper"], grinder["chest"]):
            with self.subTest(cell=cell):
                found = self.judged(items=[(cell, FLESH, 1)])
                self.assertIn(f"{cell}: 0 of any item was asked, and the game's last "
                              f"snapshot holds 1", found)

    def test_a_window_short_of_six_or_past_the_crowding_is_found(self):
        low, high = self.made["grinder"]["cells"]["window"]
        for waiting in (5, 25):
            with self.subTest(waiting=waiting):
                self.assertEqual(self.judged(waiting=waiting), [
                    f"{low}..{high}: --entities-in asks 6 to 24 {ZOMBIE} in the read "
                    f"grinder_landed, and the game's grinder_landed entity read holds "
                    f"{waiting} in the box"])

    def test_what_is_left_at_the_last_read_is_found(self):
        x, y, z = self.made["grinder"]["cells"]["hopper"]
        left = _mob(ZOMBIE, (x + 0.5, y + 1.0, z + 0.5))
        self.assertEqual(self.judged(last=[left]), [
            f"{(x, y + 1, z)}: the game's last entity read holds a {ZOMBIE} there, "
            f"which the world does not store"])
        # A spawner that woke: its delay counted down.
        _, then, asked = self.printed()
        result, boxes = self.canned(then)
        spawner = self.made["grinder"]["cells"]["spawner"]
        held = result["snapshots"]["last_1"]["block_entities"]
        key = ",".join(str(v) for v in spawner)
        self.assertIn("Delay:20s", held[key])
        held[key] = held[key].replace("Delay:20s", "Delay:3s")
        found = bm.seeded_faults(result, self.save, boxes, **asked)
        self.assertEqual(len(found), 1, found)
        self.assertIn(str(spawner), found[0])


class DungeonRefusalTests(unittest.TestCase):
    """What the dungeon's world refuses, in its own words."""

    def setUp(self):
        self.directory = tempfile.mkdtemp(prefix="bench-dungeon-refused-")
        self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)
        self.world = os.path.join(self.directory, "world")

    def test_a_tower_at_a_seamed_site_is_refused_before_anything_is_written(self):
        seamed = next((-508, 72, z) for z in range(512)
                      if bm._site_of(MobTower().at(-508, 72, z))[1] is None)
        at = tuple((label, seamed if label == "tower" else where)
                   for label, where in bm.DUNGEON_AT)
        with mock.patch.object(bm, "DUNGEON_AT", at), \
                self.assertRaises(NBTError) as caught:
            bm.dungeon_world(self.world)
        self.assertIn(f"the tower machine holds dust or a piston and stands at {seamed}, "
                      f"a seamed site", str(caught.exception))
        save = MinecraftSave.load(self.world)
        grinder = SpawnerGrinder().at(*dict(at)["grinder"])
        self.assertTrue(all(save.get_block(*cell).name in bm.AIR_BLOCKS
                            for cell in grinder.world_cells()))

    def test_another_mobs_spawner_is_refused_by_the_writer(self):
        spider = bm.DUNGEON_SPAWNER_NBT.replace(ZOMBIE, stock.SPIDER)
        self.assertNotEqual(spider, bm.DUNGEON_SPAWNER_NBT)
        with mock.patch.object(bm, "DUNGEON_SPAWNER_NBT", spider), \
                self.assertRaises((NBTError, Refused)) as caught:
            bm.dungeon_world(self.world)
        self.assertIn("is a spider's: this machine is for a zombie's or a skeleton's",
                      str(caught.exception))
        # The tower was laid in memory, and nothing of either is saved.
        save = MinecraftSave.load(self.world)
        self.assertIn(save.get_block(*MobTower().at(*bm.DUNGEON_AT[0][1])
                                     .world_cell(MobTower.CHEST)).name, bm.AIR_BLOCKS)

    def test_what_finish_finds_is_refused(self):
        real = bm.Builder.finish
        # The tower may say it declares no net, and the grinder nothing.
        line = ("machine 'grinder': not judged: declared nets: none, so what reaches "
                "what is not judged")

        def finding(builder, *args, **kwargs):
            found = real(builder, *args, **kwargs)
            found.machines_unjudged.append(line)
            return found

        with mock.patch.object(bm.Builder, "finish", finding), \
                self.assertRaises(NBTError) as caught:
            bm.dungeon_world(self.world)
        self.assertEqual(str(caught.exception),
                         f"finish() found what a dungeon's world must not hold: not "
                         f"judged: {line}")

    def test_a_directory_that_holds_something_or_another_option_is_refused(self):
        with open(os.path.join(self.directory, "there"), "w") as handle:
            handle.write("x")
        code, out, _ = _quiet_main(["--make-dungeon", self.directory])
        self.assertEqual(code, 2, out)
        self.assertIn("the dungeon's world is made in a new directory", out)
        code, _, err = _quiet_main(["--make-dungeon", self.directory, "--wait", "3"])
        self.assertEqual(code, 2)
        self.assertIn("--make-dungeon makes a world and goes with nothing else, not "
                      "--wait", err)

    def test_the_steps_refuse_a_turned_machine(self):
        given, measures = _made()["made"], _measures()
        for label in MACHINES:
            with self.subTest(machine=label):
                machine = {**given[label],
                           "placed": MACHINES[label].turned(Frame((-479, 72, 17),
                                                                  "west"))}
                with self.assertRaises(NBTError) as caught:
                    bm.dungeon_steps({**given, label: machine}, measures)
                self.assertIn(f"the {label}'s steps are its rule's",
                              str(caught.exception))

    def test_the_waits_are_the_vendored_records(self):
        given = _made()["made"]
        self.assertEqual(_measures(), {
            "tower": {"flooded_read": 99, "dry_read": 611, "stop": 1252},
            "grinder": {"landed_read": 300}})
        real = bm._vendored_spans

        def spans(**moved):
            def read(name, placed, scenario, family, wanted):
                found = real(name, placed, scenario, family, wanted)
                return {k: moved.get(k, v) for k, v in found.items()}
            return mock.patch.object(bm, "_vendored_spans", read)

        # The latest copy decides a wait, the death as much as the drying.
        with spans(dead=(177, 700), landed=(250, 290)):
            found = bm.dungeon_measures(given)
        self.assertEqual((found["tower"]["dry_read"], found["grinder"]["landed_read"]),
                         (740, 330))
        # A read too near the water's going, or the next flood, is refused.
        for moved, words in ((dict(back=(120, 536)), "the tower's back at 120 to 536"),
                             (dict(again=(640, 640)), "the tower's again at 640")):
            with self.subTest(moved=moved), spans(**moved), \
                    self.assertRaises(NBTError) as caught:
                bm.dungeon_measures(given)
            self.assertIn(words, str(caught.exception))


if __name__ == "__main__":
    unittest.main()
