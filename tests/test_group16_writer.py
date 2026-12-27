"""Group 16's segment S2: the writer over a spawner and what a farm catches.

``Builder.machine``'s check 4 reads the world's rules a mob farm works by:
``spawner_blocks_work`` for a circuit that needs a spawner, ``spawn_mobs``
and ``spawn_monsters`` for one that catches monsters and needs none, and for
either ``mob_drops``, ``max_entity_cramming`` -- said, never refused -- and
the difficulty, which peaceful refuses; a rule that is absent is the game's
default, a difficulty ``level.dat`` does not hold is refused, as either that
does not read is, and each read is named in ``unjudged``. Check 5
holds each ``("spawner", cell)`` need to a spawner of a kind the circuit
names, as ``finish()`` and ``verify`` do again, and nothing writes its cell.

For a circuit that catches monsters, and no other, a monster in a catch is
left and counted (``MachineResult.caught``), and an item, an arrow, an orb
or a bat in a cell of its claim that stands already as the rule has it too
(``MachineResult.leavings``); a monster anywhere else, and one of those in a
cell about to be written, is refused as every entity was.

The circuits are this file's own, written at ``proof="static"``, so nothing
of the group's rules is assumed and nothing starts the game.
"""

from __future__ import annotations

import os
import sys
import unittest
from types import SimpleNamespace

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from heaton_voxel import nbt  # noqa: E402
from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft import Builder  # noqa: E402
from heaton_voxel.craft.build.machines import ecology, stock  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    Circuit, Net)
from heaton_voxel.craft.build.machines.mixin import (  # noqa: E402
    _BODY_BORDER_ASPECT,
    _BODY_RIDE_ASPECT,
    _CATCH_ASPECT,
    _RIDE_ASPECT,
    _spawn_rules,
    _spawner_need,
    _water_aspects,
)
from heaton_voxel.craft.build.machines.parts import Part  # noqa: E402
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.nbt import (TagByte, TagCompound, TagInt,  # noqa: E402
                              TagString)
from heaton_voxel.snbt import parse_snbt  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from tests import machine_scene  # noqa: E402
from tests.machine_scene import MachineSceneCase, regions  # noqa: E402
from tests.test_group11_writer import rules_file  # noqa: E402

#: Where every circuit stands: the floor block under its local (0, 0, 0).
AT = (20, machine_scene.FLOOR, 20)

STONE = "minecraft:stone"
ZOMBIE, SKELETON = "minecraft:zombie", "minecraft:skeleton"
ITEM, ARROW = "minecraft:item", "minecraft:arrow"
ORB, BAT = "minecraft:experience_orb", "minecraft:bat"

#: A farm in small: a hopper into a chest, two cells of drop over it, a
#: chamber beside it nothing is brought into, and over the drop the cell a
#: spawner stands in.
HOPPER, CHEST, WALL = (0, 0, 0), (0, 0, 1), (-1, 0, 0)
FOOT, DROP, CHAMBER, SPAWNER = (0, 1, 0), (0, 2, 0), (1, 0, 0), (0, 3, 0)
CATCHES = (HOPPER, FOOT, DROP)

WORKS = "minecraft:spawner_blocks_work"
MOBS = "minecraft:spawn_mobs"
MONSTERS = "minecraft:spawn_monsters"
DROPS = "minecraft:mob_drops"
CRAMMING = "minecraft:max_entity_cramming"

NO_FILE = "no data/minecraft/game_rules.dat"
SHOWN = "data/minecraft/game_rules.dat"


def farm(*, spawners={SPAWNER: (ZOMBIE, SKELETON)}, catches=CATCHES,
         name="farm") -> Circuit:
    return Circuit([Part.hopper(HOPPER, into="south"),
                    Part.chest(CHEST, front="south"),
                    Part.block(WALL, STONE, casing=True)],
                   name=name,
                   volume={cell: "clear" for cell in (FOOT, DROP, CHAMBER)},
                   spawners=spawners, catches=catches)


def tower() -> Circuit:
    """Catches and no spawner: what the dark brings."""
    return farm(spawners=None, name="tower")


def plain() -> Circuit:
    """The same cells, declaring neither."""
    return farm(spawners=None, catches=(), name="plain")


def checks_made(result) -> str:
    (line,) = [line for line in result.describe().splitlines()
               if line.startswith("checks made: ")]
    return line


def level_difficulty(directory, name) -> None:
    """The scene's ``level.dat`` given another difficulty, or none."""
    path = os.path.join(directory, "level.dat")
    level = nbt.NBT.load(path)
    settings = level.root["Data"]["difficulty_settings"]
    if name is None:
        del settings["difficulty"]
    else:
        settings["difficulty"] = TagString(name)
    level.save(path)


class FarmCase(MachineSceneCase):
    def session(self, *, mob="zombie", rules=None, raw=None,
                difficulty="normal"):
        """``(directory, save, b)``: a scene with ``mob``'s spawner where
        :func:`farm` needs one -- none where it is None -- and the world's
        rules and difficulty as given."""
        directory, _ = self.scene()
        if rules is not None or raw is not None:
            rules_file(directory, data=rules, raw=raw)
        level_difficulty(directory, difficulty)
        save = MinecraftSave.load(directory)
        if mob is not None:
            self.spawner(save, mob)
        return directory, save, Builder(save)

    def cell(self, local) -> tuple:
        return farm().at(*AT).world_cell(local)

    def spawner(self, save, mob, **more) -> tuple:
        x, y, z = cell = self.cell(SPAWNER)
        save.set_block(x, y, z, "minecraft:spawner")
        tiles = save.dimension(None).chunk(x >> 4, z >> 4).data[
            "block_entities"]
        for index in reversed(range(len(tiles))):
            if tuple(int(tiles[index][k]) for k in "xyz") == cell:
                del tiles[index]
        tag = parse_snbt('{MaxNearbyEntities:6s,RequiredPlayerRange:16s,'
                         'SpawnCount:4s,SpawnData:{entity:{id:'
                         f'"minecraft:{mob}"}}}},MaxSpawnDelay:800s,'
                         'Delay:20s,SpawnRange:4s,MinSpawnDelay:200s,'
                         'SpawnPotentials:[]}')
        tag.update({"id": TagString("minecraft:mob_spawner"),
                    "x": TagInt(x), "y": TagInt(y), "z": TagInt(z),
                    "keepPacked": TagByte(0), **more})
        tiles.append(tag)
        tiles.element_type = TagCompound.ID
        return cell

    def spawner_bytes(self, save) -> tuple:
        """The spawner cell's block, and its stored block entity encoded."""
        x, y, z = cell = self.cell(SPAWNER)
        found = [nbt.encode(tile) for tile
                 in save.dimension(None).chunk(x >> 4, z >> 4).data[
                     "block_entities"]
                 if tuple(int(tile[k]) for k in "xyz") == cell]
        return str(save.get_block(x, y, z)), found

    def write(self, b, made, **given):
        given.setdefault("proof", "static")
        return b.machine(made.at(*AT), **given)

    def refused(self, directory, save, b, made, *pieces, **given):
        """``made`` refused, each of ``pieces`` in its words, and nothing
        written."""
        save.save()
        before = regions(directory)
        drawn = b.rng.getstate()
        with self.assertRaises(Refused) as caught:
            self.write(b, made, **given)
        for piece in pieces:
            self.assertIn(piece, str(caught.exception))
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)
        return caught.exception

    def stand(self, save, kind, local, dy=0.0):
        x, y, z = self.cell(local)
        self.assertTrue(save.spawn_entity(kind, x + 0.5, y + dy, z + 0.5))

    def said(self, result, *words):
        return [entry for entry in result.unjudged
                if all(word in entry for word in words)]


class RuleTests(FarmCase):
    """Check 4 over the world's rules and its difficulty."""

    def test_each_rule_off_is_refused(self):
        for made, rule, lost in (
                (farm, WORKS, "its spawner brings nothing "
                              "(BaseSpawner.serverTick)"),
                (tower, MOBS, "no monster comes to it "
                              "(ServerLevel.isSpawningMonsters)"),
                (tower, MONSTERS, "no monster comes to it "
                                  "(ServerLevel.isSpawningMonsters)"),
                (farm, DROPS, "what dies in it gives no item and no "
                              "experience"),
                (tower, DROPS, "what dies in it gives no item and no "
                               "experience")):
            with self.subTest(made=made.__name__, rule=rule):
                directory, save, b = self.session(rules={rule: TagByte(0)})
                error = self.refused(
                    directory, save, b, made(),
                    f"machine {made().name!r} cannot be written: the world's "
                    f"{rule} is off, so {lost}")
                self.assertEqual(len(error.faults), 1, error.faults)

    def test_a_rule_of_the_other_kind_is_not_read(self):
        """A spawner asks nothing of natural spawning, and the dark
        nothing of spawners."""
        for made, rules, silent in (
                (farm, {MOBS: TagByte(0), MONSTERS: TagInt(7)},
                 (MOBS, MONSTERS)),
                (tower, {WORKS: TagByte(0)}, (WORKS,))):
            with self.subTest(made=made.__name__):
                directory, save, b = self.session(rules=rules)
                result = self.write(b, made())
                for rule in silent:
                    self.assertEqual(self.said(result, rule), [])

    def test_absent_is_the_games_default_named(self):
        for made, rules in ((farm, (WORKS, DROPS)),
                            (tower, (MOBS, MONSTERS, DROPS))):
            for given, why in ((None, NO_FILE),
                               ({"minecraft:keep_inventory": TagByte(0)},
                                f"{SHOWN} keeps no such rule")):
                with self.subTest(made=made.__name__, why=why):
                    directory, save, b = self.session(rules=given)
                    result = self.write(b, made())
                    for rule in rules:
                        (line,) = self.said(result, rule)
                        self.assertTrue(line.startswith(
                            f"the world's {rule}: {why}, so the game's "
                            f"default, on, is taken"), line)
                    (line,) = self.said(result, CRAMMING)
                    self.assertTrue(line.startswith(
                        f"the world's {CRAMMING}: {why}, so the game's "
                        f"default, 24, is taken -- where more than 24 mobs "
                        f"meet"), line)

    def test_on_is_named_as_read(self):
        directory, save, b = self.session(rules={
            WORKS: TagByte(1), DROPS: TagByte(1), CRAMMING: TagInt(10)})
        result = self.write(b, farm())
        for rule in (WORKS, DROPS):
            (line,) = self.said(result, rule)
            self.assertTrue(line.startswith(
                f"the world's {rule} is on, read from {SHOWN}"), line)
        (line,) = self.said(result, CRAMMING)
        self.assertIn("is 10, read from", line)
        self.assertIn("more than 10 mobs", line)

    def test_cramming_at_0_is_said_and_never_refused(self):
        for value in (0, -3):
            with self.subTest(value=value):
                directory, save, b = self.session(
                    rules={CRAMMING: TagInt(value)})
                (line,) = self.said(self.write(b, farm()), CRAMMING)
                self.assertIn(f"is {value}, read from {SHOWN} -- so no mob "
                              f"is ever crammed", line)

    def test_what_does_not_read_is_refused(self):
        for made, rules, raw, words in (
                (farm, {WORKS: TagInt(1)}, None,
                 f"{WORKS} is 1, no byte, so whether its spawner tries at "
                 f"all"),
                (tower, {MOBS: TagInt(1)}, None, f"{MOBS} is 1, no byte"),
                (tower, {MONSTERS: TagInt(1)}, None,
                 f"{MONSTERS} is 1, no byte"),
                (farm, {DROPS: TagInt(1)}, None, f"{DROPS} is 1, no byte"),
                (farm, {CRAMMING: TagByte(24)}, None,
                 f"{CRAMMING} is 24b, no int"),
                (farm, None, b"no rules here", "does not read"),
                (tower, None, b"\x1f\x8b\x08\x00cut short",
                 "does not read")):
            with self.subTest(words=words):
                directory, save, b = self.session(rules=rules, raw=raw)
                self.refused(directory, save, b, made(),
                             f"cannot be written: {SHOWN}", words)

    def test_the_difficulty(self):
        for made in (farm, tower):
            with self.subTest(made=made.__name__):
                directory, save, b = self.session(difficulty="peaceful")
                self.refused(directory, save, b, made(),
                             "the world's difficulty is peaceful, under "
                             "which no monster stays (Mob.checkDespawn)")
                for name in ("easy", "hard"):
                    directory, save, b = self.session(difficulty=name)
                    (line,) = self.said(self.write(b, made()),
                                        "difficulty is")
                    self.assertTrue(line.startswith(
                        f"the world's difficulty is {name}, read from "
                        f"level.dat"), line)

    def test_a_difficulty_that_does_not_read_is_refused(self):
        for name in (None, "nightmare"):
            with self.subTest(name=name):
                directory, save, b = self.session(difficulty=name)
                self.refused(directory, save, b, farm(),
                             "machine 'farm' cannot be written: level.dat "
                             "difficulty is ")

        directory, save, b = self.session()
        path = os.path.join(directory, "level.dat")
        level = nbt.NBT.load(path)
        del level.root["Data"]["difficulty_settings"]
        level.save(path)
        save = MinecraftSave.load(directory)
        self.spawner(save, "zombie")
        self.refused(directory, save, Builder(save), farm(),
                     "machine 'farm' cannot be written: level.dat has no "
                     "difficulty_settings compound")

    def test_every_refusal_is_named_at_once(self):
        directory, save, b = self.session(
            rules={MOBS: TagByte(0), MONSTERS: TagByte(0),
                   DROPS: TagByte(0)}, difficulty="peaceful")
        self.assertEqual(
            len(self.refused(directory, save, b, tower()).faults), 4)

    def test_a_circuit_with_neither_reads_nothing(self):
        directory, save, b = self.session(raw=b"no rules here",
                                          difficulty="peaceful")
        result = self.write(b, plain())
        self.assertEqual(self.said(result, "the world's"), [])
        self.assertNotIn(_CATCH_ASPECT, result.unjudged)
        self.assertEqual(
            _spawn_rules(None, spawners=False, catches=False), ([], []))


class SpawnerTests(FarmCase):
    """Check 5's spawner, ``finish()``'s and ``verify``'s."""

    WANTS = "this machine is for a zombie's or a skeleton's"

    def test_one_of_a_kind_it_names_is_written_round(self):
        self.assertTrue(_spawner_need(("spawner", SPAWNER)))
        self.assertFalse(_spawner_need(("sky", SPAWNER)))
        for mob in ("zombie", "skeleton"):
            with self.subTest(mob=mob):
                directory, save, b = self.session(mob=mob)
                before = self.spawner_bytes(save)
                self.assertEqual(len(before[1]), 1)
                result = self.write(b, farm())
                self.assertIn("the spawner", checks_made(result))
                self.assertEqual(self.said(result, "the spawner at"), [
                    f"the spawner at {self.cell(SPAWNER)}: read as a "
                    f"{mob}'s, trying within 4 blocks across of it and 1 up "
                    f"or down -- when it tries, and what it brings, nothing "
                    f"here runs"])
                self.assertIn(_CATCH_ASPECT, result.unjudged)
                done = b.finish()
                self.assertEqual((done.machines, done.machines_not_at_rest),
                                 ([], []))
                self.assertEqual(farm().at(*AT).verify(save, at_rest=True),
                                 [])
                save.save()
                self.assertEqual(
                    self.spawner_bytes(MinecraftSave.load(directory)), before)

    def test_overwrite_leaves_it_too(self):
        directory, save, b = self.session()
        before = self.spawner_bytes(save)
        self.write(b, farm(), overwrite=True, dig=True)
        self.assertEqual(self.spawner_bytes(save), before)

    def test_none_there_is_refused(self):
        cell = self.cell(SPAWNER)
        for block in (None, "minecraft:cobblestone"):
            with self.subTest(block=block):
                directory, save, b = self.session(mob=None)
                if block is not None:
                    save.set_block(*cell, block)
                for flags in ({}, {"overwrite": True, "dig": True}):
                    self.refused(
                        directory, save, b, farm(),
                        f"machine 'farm' cannot be written where it stands: "
                        f"no spawner stands at {cell}: "
                        f"{block or 'minecraft:air'} does -- {self.WANTS}",
                        **flags)

    def test_another_mobs_is_refused(self):
        cell = self.cell(SPAWNER)
        for mob, whose in (("spider", "a spider's"),
                           ("cave_spider", "a cave spider's"),
                           ("enderman", "an enderman's")):
            with self.subTest(mob=mob):
                directory, save, b = self.session(mob=mob)
                self.refused(directory, save, b, farm(),
                             f"the spawner at {cell} is {whose}: "
                             f"{self.WANTS}")

    def test_one_whose_mob_cannot_be_said_is_refused(self):
        directory, save, b = self.session()
        self.spawner(save, "zombie", SpawnPotentials=parse_snbt(
            '[{weight:1,data:{entity:{id:"minecraft:spider"}}}]'))
        self.refused(directory, save, b, farm(), "cannot be read:",
                     "names minecraft:spider", self.WANTS)

    def test_finish_and_verify_name_one_gone(self):
        directory, save, b = self.session()
        self.write(b, farm())
        cell = self.cell(SPAWNER)
        save.set_block(*cell, "minecraft:air")
        gone = (f"no spawner stands at {cell}: minecraft:air does -- "
                f"{self.WANTS}")
        self.assertEqual(b.finish().machines, [f"machine 'farm': {gone}"])
        placed = farm().at(*AT)
        self.assertEqual(placed.verify(save), [gone])
        self.assertEqual(placed.verify(save, at_rest=True), [gone])
        self.spawner(save, "spider")
        turned = f"the spawner at {cell} is a spider's: {self.WANTS}"
        self.assertEqual(b.finish().machines, [f"machine 'farm': {turned}"])
        self.assertEqual(placed.verify(save), [turned])

    def test_verify_holds_a_plan_to_leaving_it(self):
        directory, save, b = self.session()
        placed = farm().at(*AT)
        cell = self.cell(SPAWNER)
        self.write(b, farm())
        wall = {self.cell(WALL): BlockState(STONE)}
        self.assertEqual(placed.verify(save, overlay=wall), [])
        laid = {**wall, cell: BlockState(STONE)}
        self.assertEqual(placed.verify(save, overlay=laid), [
            f"the plan writes {STONE} at {cell}, where the world's own "
            f"spawner must stand: {self.WANTS}"])


class CaughtTests(FarmCase):
    """What stands in a farm that has been worked."""

    def test_the_types_are_the_ecologys(self):
        self.assertIn(stock.ZOMBIE, ecology.MONSTERS)
        self.assertEqual({ITEM, ARROW, ORB, BAT}, set(ecology.LEAVINGS))

    def test_monsters_in_a_catch_are_left_and_counted(self):
        for made in (farm, tower):
            with self.subTest(made=made.__name__):
                directory, save, b = self.session()
                self.stand(save, ZOMBIE, HOPPER, 0.6875)
                self.stand(save, SKELETON, FOOT)
                self.stand(save, "minecraft:chicken", DROP, 0.25)
                result = self.write(b, made())
                self.assertEqual((result.caught, result.leavings,
                                  result.livestock), (3, 0, 0))
                self.assertIn("at work, left as they stand: 3 monsters in "
                              "its catches", result.describe().splitlines())
                done = b.finish()
                self.assertEqual((done.machines, done.machines_not_at_rest),
                                 ([], []))
                self.assertEqual(made().at(*AT).verify(save, at_rest=True),
                                 [])
                self.assertEqual(len(save.entities_in(
                    self.cell(HOPPER), self.cell(DROP)).entities), 3)

    def test_an_empty_farm_counts_none_and_says_nothing(self):
        directory, save, b = self.session()
        result = self.write(b, farm())
        self.assertEqual((result.caught, result.leavings), (0, 0))
        self.assertNotIn("at work", result.describe())

    def test_a_monster_in_any_other_cell_is_refused(self):
        x, y, z = self.cell(CHAMBER)
        directory, save, b = self.session()
        self.stand(save, ZOMBIE, CHAMBER)
        self.refused(directory, save, b, farm(),
                     f"a {ZOMBIE} stands at ({x + 0.5}, {y}, {z + 0.5}), in "
                     f"the machine's claim: nothing here removes an entity")

    def test_what_is_no_monster_is_refused_in_a_catch(self):
        for kind in ("minecraft:cow", "minecraft:villager"):
            with self.subTest(kind=kind):
                directory, save, b = self.session()
                self.stand(save, kind, FOOT)
                self.refused(directory, save, b, farm(),
                             f"a {kind} stands at ", "in the machine's claim")

    def test_leavings_in_cells_that_stand_are_left(self):
        """A farm laid over itself with an arrow in its drop, a bat there,
        an orb on its chest and an item in the chamber."""
        directory, save, b = self.session()
        self.write(b, farm())
        self.stand(save, ARROW, DROP)
        self.stand(save, BAT, FOOT)
        self.stand(save, ORB, CHEST, 0.875)
        self.stand(save, ITEM, CHAMBER)
        self.stand(save, ZOMBIE, FOOT)
        done = b.finish()
        self.assertEqual((done.machines, done.machines_not_at_rest), ([], []))
        self.assertEqual(farm().at(*AT).verify(save, at_rest=True), [])
        again = Builder(save)
        result = self.write(again, farm())
        self.assertEqual((result.written, result.cleared), (0, 0))
        self.assertEqual((result.caught, result.leavings), (1, 4))
        self.assertIn("at work, left as they stand: 1 monster in its catches "
                      "and 4 leavings -- items, arrows, orbs or bats -- in "
                      "its claim", result.describe().splitlines())
        self.assertEqual(again.finish().machines, [])
        self.assertEqual(len(save.entities_in(
            self.cell(WALL), self.cell((1, 3, 1))).entities), 5)

    def test_leavings_in_cells_in_play_are_left(self):
        """A cell stands as the rule has it with its play thrown: a lever
        pulled, and the lamp it lights lit."""
        block, lever, lamp = (3, 0, 0), (3, 1, 0), (4, 0, 0)
        made = Circuit([*farm().parts, Part.block(block, STONE),
                        Part.lever(lever, on="down"), Part.lamp(lamp)],
                       name="played", volume=dict(farm().volume),
                       catches=CATCHES, nets=[Net("light", (lever,),
                                                  (lamp,))])
        directory, save, b = self.session()
        self.write(b, made)
        for local, off, on in ((lever, "powered=false", "powered=true"),
                               (lamp, "lit=false", "lit=true")):
            stored = str(save.get_block(*self.cell(local)))
            self.assertIn(off, stored)
            save.set_block(*self.cell(local), stored.replace(off, on))
        self.stand(save, ORB, lever)
        self.stand(save, ARROW, lamp, 0.5)
        placed = made.at(*AT)
        self.assertEqual(placed.verify(save), [])
        # Away from rest, its lever and its lamp are named, and only they.
        said = placed.verify(save, at_rest=True)
        self.assertEqual(len(said), 2, said)
        self.assertFalse([line for line in said if " stands in " in line])
        again = Builder(save)
        result = self.write(again, made)
        self.assertEqual((result.written, result.cleared), (0, 0))
        self.assertEqual((result.caught, result.leavings), (0, 2))
        self.assertEqual(again.finish().machines, [])

    def test_a_leaving_where_its_rule_grows_something_is_left(self):
        """A cell its rule lets grow stands with what grows there in it,
        and with anything else in it does not."""
        log = "minecraft:birch_log"
        made = Circuit(farm().parts, name="grown",
                       volume=dict(farm().volume), catches=CATCHES,
                       grows={CHAMBER: (log,)})
        directory, save, b = self.session()
        self.write(b, made)
        save.set_block(*self.cell(CHAMBER), log)
        self.stand(save, ITEM, CHAMBER)
        placed = made.at(*AT)
        self.assertEqual(placed.verify(save), [])
        (said,) = placed.verify(save, at_rest=True)
        self.assertTrue(said.startswith("grown: "), said)
        again = Builder(save)
        result = self.write(again, made)
        self.assertEqual((result.written, result.cleared, result.leavings),
                         (0, 0, 1))
        self.assertEqual(again.finish().machines, [])
        save.set_block(*self.cell(CHAMBER), STONE)
        self.refused(directory, save, Builder(save), made,
                     f"a {ITEM} stands at ", "in the machine's claim",
                     dig=True)

    def test_each_leaving_over_the_hopper_is_the_farms(self):
        """Within a hopper's reach, where the surroundings rule names every
        entity the machine does not own."""
        for kind in (ITEM, ARROW, ORB, BAT):
            with self.subTest(kind=kind):
                directory, save, b = self.session()
                self.write(b, farm())
                self.stand(save, kind, FOOT)
                again = Builder(save)
                self.assertEqual(self.write(again, farm()).leavings, 1)

    def test_an_item_in_a_cell_about_to_be_written_is_refused(self):
        # The wall taken out, an item lying where it stood; then the drop's
        # foot filled, an item in it.
        for local, block, given in ((WALL, "minecraft:air", {}),
                                    (FOOT, STONE, {"dig": True})):
            with self.subTest(local=local):
                directory, save, b = self.session()
                self.write(b, farm())
                save.set_block(*self.cell(local), block)
                self.stand(save, ITEM, local)
                x, y, z = self.cell(local)
                self.refused(directory, save, Builder(save), farm(),
                             f"a {ITEM} stands at ({x + 0.5}, {y}, "
                             f"{z + 0.5}), in the machine's claim", **given)

    def test_a_cell_that_stands_and_is_written_again_is_about_to_be(self):
        """Its block standing as the rule has it, a cell is written all the
        same where ``overwrite=True`` writes the rule's contents over the
        chest's own, and where an entity of the rule's is to stand in it."""
        directory, save, b = self.session()
        self.write(b, farm())
        x, y, z = cell = self.cell(CHEST)
        tile, = [tile for tile in save.dimension(None).chunk(
                     x >> 4, z >> 4).data["block_entities"]
                 if tuple(int(tile[k]) for k in "xyz") == cell]
        tile.update(parse_snbt('{Items:[{Slot:0b,id:"minecraft:bone",'
                               'count:3}]}'))
        self.stand(save, ORB, CHEST, 0.875)
        self.assertEqual(self.write(Builder(save), farm()).leavings, 1,
                         "its loot kept, the chest is no cell to write")
        self.refused(directory, save, Builder(save), farm(),
                     f"a {ORB} stands at ({x + 0.5}, {y + 0.875}, "
                     f"{z + 0.5}), in the machine's claim", overwrite=True)

        cart = (3, 1, 0)
        carted = Circuit([*farm().parts, Part.block((3, 0, 0), STONE),
                          Part.cart(cart, kind="plain")], name="carted",
                         volume=dict(farm().volume), catches=CATCHES)
        directory, save, b = self.session()
        self.stand(save, ITEM, cart)
        self.refused(directory, save, b, carted, f"a {ITEM} stands at ",
                     "where the machine puts its minecart")

    def test_an_item_where_a_cell_is_broken_is_still_named(self):
        """``finish()`` and ``verify`` read the same rule: what lies in a
        cell that no longer stands is not passed over."""
        directory, save, b = self.session()
        self.write(b, farm())
        save.set_block(*self.cell(WALL), "minecraft:air")
        self.stand(save, ITEM, WALL)
        said = [line for line in b.finish().machines
                if f"a {ITEM} stands in the machine's claim" in line]
        self.assertEqual(len(said), 1, said)
        said = [line for line in farm().at(*AT).verify(save, at_rest=True)
                if f"a {ITEM} stands in the machine's claim" in line]
        self.assertEqual(len(said), 1, said)

    def test_a_circuit_that_catches_nothing_refuses_each_as_before(self):
        for kind in (ZOMBIE, ITEM, ARROW, ORB, BAT):
            for made in (plain, lambda: farm(catches=())):
                with self.subTest(kind=kind, spawners=bool(made().spawners)):
                    directory, save, b = self.session()
                    self.write(b, made())
                    self.stand(save, kind, FOOT)
                    self.refused(directory, save, Builder(save), made(),
                                 f"a {kind} stands at ",
                                 "in the machine's claim: nothing here "
                                 "removes an entity")
                    self.assertTrue(b.finish().machines)
                    self.assertTrue(
                        made().at(*AT).verify(save, at_rest=True))

    def test_a_monster_come_after_the_write_is_the_machine_at_work(self):
        directory, save, b = self.session()
        self.write(b, tower())
        self.stand(save, SKELETON, DROP)
        self.assertEqual(b.finish().machines, [])
        self.stand(save, SKELETON, CHAMBER)
        (fault, *_) = b.finish().machines
        self.assertIn(f"a {SKELETON} stands in the machine's claim", fault)


class RideTests(unittest.TestCase):
    """The ride of a machine that catches is a body's, not an item's."""

    def ride(self, x=4, **given) -> list:
        made = Circuit([part for at in (0, 1) for part in (
                            Part.block((at, 0, 0), "minecraft:soul_sand"),
                            Part.bubbles((at, 1, 0), drag=False))],
                       name="ride", volume={(0, 2, 0): "clear"}, **given)
        return _water_aspects(made.at(x, 64, 4),
                              SimpleNamespace(level="static"))

    def test_the_words(self):
        self.assertEqual(self.ride(), [_RIDE_ASPECT])
        self.assertEqual(self.ride(catches=[(0, 2, 0)]), [_BODY_RIDE_ASPECT])
        self.assertEqual(
            self.ride(x=15, catches=[(0, 2, 0)]),
            [_BODY_RIDE_ASPECT, _BODY_BORDER_ASPECT.format(axis="x", at=16)])


if __name__ == "__main__":
    unittest.main()
