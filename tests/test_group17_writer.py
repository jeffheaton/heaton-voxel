"""Group 17's segment S3: the writer over villagers that summon golems and
over a portal.

``Builder.machine``'s check 4 reads what each works by. A circuit with
summons (``Circuit.summons``) asks the difficulty, peaceful refused since
what its villagers fear is taken out of the world, and ``mob_drops``. One
holding a portal (``Part.portal``) asks the difficulty, ``spawn_mobs``,
``spawn_monsters``, ``mob_drops`` and ``mob_griefing``, each refused off;
``random_tick_speed``, refused at 0 and otherwise said with the piglins it
gives; and ``max_entity_cramming``, said. Each read is named in
``unjudged``, a rule that is absent is the game's default, and one that does
not read is refused.

Check 5 holds both to the overworld, and holds the zone round the villagers
-- every floor the game's rule may put a golem on, read over the world with
the plan laid -- to the circuit's own summons, whatever the proof, as
``finish()`` does again: any other floor a fault, none of its own left a
fault, and some of them taken by the world named, each with what stands
over it.

What stands in either: a villager in a villager's pen and a zombie in a
zombie's are left and counted (``MachineResult.livestock``), one of the
circuit's quarry in a catch is counted (``.caught``), a loose item in a cell
that stands is a leaving, and a bed found occupied is the bed that was laid,
by ``proven.PLAYED``, which the tests patch.

The circuits are this file's own, written at ``proof="static"``, so nothing
of the group's rules is assumed and nothing starts the game.
"""

from __future__ import annotations

import os
import shutil
import sys
import unittest
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from heaton_voxel.craft import Builder  # noqa: E402
from heaton_voxel.craft.build.machines import proven, stock  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import Circuit  # noqa: E402
from heaton_voxel.craft.build.machines.mixin import (  # noqa: E402
    _BODY_RIDE_ASPECT,
    _CATCH_ASPECT,
    _KEPT_ASPECT,
    _PENS_ASPECT,
    _PORTAL_ASPECT,
    _QUARRY_ASPECT,
    _SUMMONS_ASPECT,
    _dark_caught,
    _golem_need,
    _spawn_rules,
    _water_aspects,
)
from heaton_voxel.craft.build.machines.parts import Part  # noqa: E402
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.nbt import TagByte, TagInt, TagString  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from tests import machine_scene  # noqa: E402
from tests.machine_scene import MachineSceneCase, regions  # noqa: E402
from tests.test_group11_writer import rules_file  # noqa: E402
from tests.test_group16_writer import (checks_made,  # noqa: E402
                                       level_difficulty)

STONE, GLASS = "minecraft:stone", "minecraft:glass"
OBSIDIAN = "minecraft:obsidian"
RED_BED = "minecraft:red_bed"
VILLAGER, ZOMBIE, GOLEM = stock.VILLAGER, stock.ZOMBIE, stock.IRON_GOLEM
PIGLIN, HEN = stock.ZOMBIFIED_PIGLIN, stock.HEN
ITEM = stock.ITEM_ENTITY

DROPS = "minecraft:mob_drops"
MOBS = "minecraft:spawn_mobs"
MONSTERS = "minecraft:spawn_monsters"
GRIEFING = "minecraft:mob_griefing"
CRAMMING = "minecraft:max_entity_cramming"
SPEED = "minecraft:random_tick_speed"

NO_FILE = "no data/minecraft/game_rules.dat"
SHOWN = "data/minecraft/game_rules.dat"

#: Where every circuit stands: well over the scene's stone, whose own top
#: would else be a floor a golem is summoned onto.
AT = (20, machine_scene.FLOOR + 20, 20)

#: The pod: a room of two columns on glass with a bed in it, a zombie's
#: cell, two blocks of stone a golem is summoned onto, and a hopper into a
#: chest whose bowl is a catch too.
FOOT, HEAD = (0, 1, 1), (0, 1, 0)
ROOM = (HEAD, FOOT, (0, 2, 0), (0, 2, 1))
CELL = ((0, 1, 3), (0, 2, 3))
FLOORS = ((3, 0, 0), (3, 0, 1))
SUMMONS = tuple((x, y + 1, z) for x, y, z in FLOORS)
HOPPER, CHEST, BOWL = (5, 0, 0), (5, 0, 1), (5, 1, 0)
CATCHES = (*SUMMONS, BOWL, HOPPER)


def pod(*, name="pod", summons=SUMMONS, quarry=(GOLEM,), catches=CATCHES,
        extra=()) -> Circuit:
    parts = [Part.block((0, 0, z), GLASS) for z in (0, 1, 3)]
    parts += [Part.bed(FOOT, head="north"),
              Part.bed(HEAD, head="north", half="head")]
    parts += [Part.block(cell, STONE, casing=True) for cell in FLOORS]
    parts += [Part.hopper(HOPPER, into="south"),
              Part.chest(CHEST, front="south"), *extra]
    pens = {**dict.fromkeys(ROOM, VILLAGER), **dict.fromkeys(CELL, ZOMBIE)}
    clear = (set(ROOM) | set(CELL) | set(catches)) - {FOOT, HEAD, HOPPER}
    return Circuit(parts, name=name, volume=dict.fromkeys(clear, "clear"),
                   pens=pens, catches=catches, quarry=quarry,
                   summons=summons)


#: The gate: the least portal there is in its frame, a hopper beside it.
SHEET = tuple((x, y, 0) for y in (1, 2, 3) for x in (1, 2))
GATE_HOPPER, GATE_CHEST = (1, 0, 2), (1, 0, 3)


def gate(*, name="gate", quarry=(PIGLIN, HEN),
         catches=(*SHEET, GATE_HOPPER)) -> Circuit:
    parts = [Part.block((x, y, 0), OBSIDIAN) for x in range(4)
             for y in range(5) if x in (0, 3) or y in (0, 4)]
    parts += [Part.portal(cell, axis="x") for cell in SHEET]
    parts += [Part.hopper(GATE_HOPPER, into="south"),
              Part.chest(GATE_CHEST, front="south")]
    return Circuit(parts, name=name, catches=catches, quarry=quarry)


def plain() -> Circuit:
    """Neither: a hopper into a chest."""
    return Circuit([Part.hopper(HOPPER, into="south"),
                    Part.chest(CHEST, front="south")], name="plain")


class GroupCase(MachineSceneCase):
    def session(self, *, rules=None, raw=None, difficulty="normal",
                dimension=None):
        """``(directory, save, b)``: a scene with the world's rules and
        difficulty as given, its stone copied into ``dimension`` and the
        Builder made there where one is named."""
        directory, _ = self.scene()
        if rules is not None or raw is not None:
            rules_file(directory, data=rules, raw=raw)
        level_difficulty(directory, difficulty)
        given = {}
        if dimension is not None:
            shutil.copytree(
                os.path.join(directory, machine_scene.REGION_DIR),
                os.path.join(directory, "dimensions", "minecraft",
                             dimension, "region"))
            given["dimension"] = f"minecraft:{dimension}"
        save = MinecraftSave.load(directory)
        return directory, save, Builder(save, **given)

    def cell(self, local) -> tuple:
        return plain().turned(Frame(AT, "south")).world_cell(local)

    def write(self, b, made, *, frame=None, **given):
        given.setdefault("proof", "static")
        return b.machine(made.turned(frame or Frame(AT, "south")), **given)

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


class RuleTests(GroupCase):
    """Check 4 over the world's rules and its difficulty."""

    LOST = {DROPS: "what dies in it gives no item and no experience "
                   "(LivingEntity.shouldDropLoot, dropExperience)",
            MOBS: "no monster comes to it (ServerLevel.isSpawningMonsters)",
            MONSTERS: "no monster comes to it "
                      "(ServerLevel.isSpawningMonsters)",
            GRIEFING: "no piglin goes after a turtle egg, and none is drawn "
                      "off its portal (RemoveBlockGoal.canUse)"}
    ASKED = ((pod, (DROPS,)), (gate, (DROPS, MOBS, MONSTERS, GRIEFING)))

    def test_each_rule_off_is_refused(self):
        for made, rules in self.ASKED:
            for rule in rules:
                with self.subTest(made=made.__name__, rule=rule):
                    directory, save, b = self.session(
                        rules={rule: TagByte(0)})
                    error = self.refused(
                        directory, save, b, made(),
                        f"machine {made().name!r} cannot be written: the "
                        f"world's {rule} is off, so {self.LOST[rule]}")
                    self.assertEqual(len(error.faults), 1, error.faults)

    def test_each_rule_absent_is_the_games_default_named(self):
        for made, rules in self.ASKED:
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

    def test_each_rule_on_is_named_as_read(self):
        for made, rules in self.ASKED:
            with self.subTest(made=made.__name__):
                directory, save, b = self.session(
                    rules={rule: TagByte(1) for rule in rules})
                result = self.write(b, made())
                for rule in rules:
                    (line,) = self.said(result, rule)
                    self.assertTrue(line.startswith(
                        f"the world's {rule} is on, read from {SHOWN}"),
                        line)

    def test_each_that_does_not_read_is_refused(self):
        for made, rules in self.ASKED:
            for rule in rules:
                with self.subTest(made=made.__name__, rule=rule):
                    directory, save, b = self.session(rules={rule: TagInt(1)})
                    self.refused(directory, save, b, made(),
                                 f"machine {made().name!r} cannot be "
                                 f"written: {SHOWN}'s {rule} is 1, no byte")
            for raw in (b"no rules here", b"\x1f\x8b\x08\x00cut short"):
                with self.subTest(made=made.__name__, raw=raw):
                    directory, save, b = self.session(raw=raw)
                    self.refused(directory, save, b, made(),
                                 f"cannot be written: {SHOWN} does not read")
        for rule in (SPEED, CRAMMING):
            with self.subTest(rule=rule):
                directory, save, b = self.session(rules={rule: TagByte(3)})
                self.refused(directory, save, b, gate(),
                             f"{SHOWN}'s {rule} is 3b, no int")

    def test_the_pod_asks_nothing_of_natural_spawning(self):
        """Its golems are summoned, by a rule that reads no game rule."""
        directory, save, b = self.session(rules={
            MOBS: TagByte(0), MONSTERS: TagByte(0), GRIEFING: TagByte(0),
            CRAMMING: TagInt(0), SPEED: TagInt(0)})
        result = self.write(b, pod())
        for rule in (MOBS, MONSTERS, GRIEFING, CRAMMING, SPEED):
            self.assertEqual(self.said(result, rule), [])

    def test_monsters_named_beside_golems_still_ask_it(self):
        both = pod(quarry=(GOLEM, ZOMBIE))
        self.assertEqual([_dark_caught(made) for made in (
            pod(), both, pod(quarry=None), pod(quarry=(GOLEM,), summons=None),
            gate(), gate(quarry=None), plain())],
            [False, True, True, True, False, True, False])
        directory, save, b = self.session(rules={MONSTERS: TagByte(0)})
        self.refused(directory, save, b, both,
                     f"the world's {MONSTERS} is off")

    def test_the_tick_speed(self):
        # 4096 x 2000 / (6 cells x speed x the difficulty's id).
        for given, difficulty, words, every in (
                ({}, "normal", f": {SHOWN} keeps no such rule, so the game's "
                               f"default, 3, is taken", "227,556"),
                ({SPEED: TagInt(3)}, "normal", f" is 3, read from {SHOWN}",
                 "227,556"),
                ({SPEED: TagInt(1)}, "normal", f" is 1, read from {SHOWN}",
                 "682,667"),
                ({SPEED: TagInt(3)}, "easy", f" is 3, read from {SHOWN}",
                 "455,111"),
                ({SPEED: TagInt(3)}, "hard", f" is 3, read from {SHOWN}",
                 "151,704")):
            with self.subTest(given=given, difficulty=difficulty):
                directory, save, b = self.session(rules=given,
                                                  difficulty=difficulty)
                (line,) = self.said(self.write(b, gate()), SPEED)
                self.assertTrue(line.startswith(
                    f"the world's {SPEED}{words} -- its 6 portal cells then "
                    f"make about one piglin every {every} ticks at "
                    f"{difficulty}"), line)
                self.assertIn("arithmetic, which nothing here runs", line)
        for value in (0, -1):
            with self.subTest(value=value):
                directory, save, b = self.session(
                    rules={SPEED: TagInt(value)})
                self.refused(directory, save, b, gate(),
                             f"the world's {SPEED} is {value}, so no cell "
                             f"of its portal ever ticks")

    def test_the_rate_is_the_designs_at_21_wide(self):
        directory, save, b = self.session(rules={SPEED: TagInt(1)})
        _, said = _spawn_rules(save, spawners=False, catches=False,
                               portal=441)
        self.assertIn("about one piglin every 9,288 ticks at normal",
                      said[-1])

    def test_cramming_is_said_and_never_refused(self):
        for value, words in ((24, "where more than 24 mobs meet"),
                             (0, "no mob is ever crammed")):
            with self.subTest(value=value):
                directory, save, b = self.session(
                    rules={CRAMMING: TagInt(value)})
                (line,) = self.said(self.write(b, gate()), CRAMMING)
                self.assertIn(words, line)

    def test_the_difficulty(self):
        for made, lost in (
                (pod, "so what its villagers fear is taken away and they "
                      "summon no golem"),
                (gate, "a portal makes no piglin "
                       "(NetherPortalBlock.randomTick)")):
            with self.subTest(made=made.__name__):
                directory, save, b = self.session(difficulty="peaceful")
                error = self.refused(
                    directory, save, b, made(),
                    "the world's difficulty is peaceful, under which no "
                    "monster stays (Mob.checkDespawn), ", lost)
                self.assertNotIn("spawner", str(error))
                directory, save, b = self.session(difficulty="easy")
                (line,) = self.said(self.write(b, made()), "difficulty is")
                self.assertTrue(line.startswith(
                    "the world's difficulty is easy, read from level.dat"),
                    line)
                for name in (None, "nightmare"):
                    directory, save, b = self.session(difficulty=name)
                    self.refused(directory, save, b, made(),
                                 "cannot be written: level.dat difficulty "
                                 "is ")

    def test_every_refusal_is_named_at_once(self):
        off = {rule: TagByte(0) for rule in (DROPS, MOBS, MONSTERS, GRIEFING)}
        for made, count in ((pod, 2), (gate, 6)):
            directory, save, b = self.session(
                rules={**off, SPEED: TagInt(0)}, difficulty="peaceful")
            error = self.refused(directory, save, b, made())
            self.assertEqual(len(error.faults), count, error.faults)

    def test_a_circuit_with_neither_reads_nothing(self):
        directory, save, b = self.session(raw=b"no rules here",
                                          difficulty="peaceful")
        result = self.write(b, plain())
        self.assertEqual(self.said(result, "the world's"), [])
        for aspect in (_SUMMONS_ASPECT, _PORTAL_ASPECT, _KEPT_ASPECT):
            self.assertNotIn(aspect, result.unjudged)


class DimensionTests(GroupCase):
    """Check 5: both work in the overworld alone."""

    def test_each_is_refused_in_the_nether_and_the_end(self):
        for made, why in ((pod, "nothing but the overworld's day and night "
                                "sends them to bed"),
                          (gate, "nether_portal_spawns_piglin")):
            for dimension in ("the_nether", "the_end"):
                with self.subTest(made=made.__name__, dimension=dimension):
                    directory, save, b = self.session(dimension=dimension)
                    error = self.refused(
                        directory, save, b, made(),
                        f"machine {made().name!r} cannot be written where it "
                        f"stands: ", why,
                        f"it would stand in minecraft:{dimension}, and it is "
                        f"written in minecraft:overworld alone")
                    self.assertEqual(len(error.faults), 1, error.faults)

    def test_any_other_circuit_is_written_there(self):
        directory, save, b = self.session(dimension="the_nether")
        self.assertEqual(self.write(b, plain()).written, 2)


class ZoneTests(GroupCase):
    """Check 5 over the floors a golem may be put on, and ``finish()``."""

    #: A block of the world's within 8 across and 6 down of the room.
    BANK = (-6, -1, 2)

    def test_in_the_open_it_is_written_in_every_frame(self):
        self.assertTrue(_golem_need(("golems", FOOT)))
        self.assertFalse(_golem_need(("sky", FOOT)))
        for facing in ("south", "west", "north", "east"):
            for mirrored in (False, True):
                with self.subTest(facing=facing, mirrored=mirrored):
                    directory, save, b = self.session()
                    result = self.write(
                        b, pod(), frame=Frame(AT, facing, mirrored=mirrored))
                    self.assertIn("where golems are summoned",
                                  checks_made(result))
                    self.assertEqual(b.finish().machines, [])

    def test_a_bank_in_the_zone_is_refused_whatever_the_flags(self):
        x, y, z = self.cell(self.BANK)
        directory, save, b = self.session()
        save.set_block(x, y, z, "minecraft:grass_block")
        for flags in ({}, {"dig": True, "overwrite": True}):
            error = self.refused(
                directory, save, b, pod(),
                f"machine 'pod' cannot be written where it stands: a "
                f"villager in its pens may summon an iron golem into "
                f"{(x, y + 1, z)}, on minecraft:grass_block",
                f"at {(x, y, z)}, which is none of its summons",
                "lay glass or a bottom slab over it", **flags)
            self.assertEqual(len(error.faults), 1, error.faults)

    def test_whatever_the_proof(self):
        """The zone is no question of a verdict's: a layout the game has
        run is refused beside a bank as any is."""
        placed = pod().turned(Frame(AT, "south"))
        with mock.patch.object(proven, "VERDICTS", self.ran(placed)):
            directory, save, b = self.session()
            save.set_block(*self.cell(self.BANK), STONE)
            self.refused(directory, save, b, pod(), "none of its summons",
                         proof="run")

    def ran(self, placed) -> dict:
        """A pass of ``placed``'s layout at its frame, at every site."""
        verdict = proven.Verdict(
            facing=placed.frame.facing, mirrored=placed.frame.mirrored,
            outcome="pass", classes=proven.ALL_CLASSES, seams=frozenset(),
            positional=False, scenarios=("works",),
            scenario_digests=("0" * 64,), failed=None, rule=placed.name,
            family="hand", placed=placed.placed_digest(),
            deterministic=False, launches=2, repeats=5,
            game=proven.GAME_VERSION, data_version=proven.DATA_VERSION)
        return {placed.layout_digest(): (verdict,)}

    def test_below_run_alone_the_summoning_and_the_spawns_are_named(self):
        for made, aspect in ((pod, _SUMMONS_ASPECT), (gate, _PORTAL_ASPECT)):
            with self.subTest(made=made.__name__):
                directory, save, b = self.session()
                result = self.write(b, made())
                self.assertEqual(result.unjudged.count(aspect), 1)
                self.assertEqual(b.finish().machines, [])
                placed = made().turned(Frame(AT, "south"))
                with mock.patch.object(proven, "VERDICTS", self.ran(placed)):
                    directory, save, b = self.session()
                    result = self.write(b, made(), proof="run")
                self.assertEqual(result.proof.level, "run")
                self.assertNotIn(aspect, result.unjudged)

    def test_glass_or_a_bottom_slab_over_the_bank_passes(self):
        x, y, z = self.cell(self.BANK)
        for cover in (GLASS, "minecraft:stone_slab[type=bottom]"):
            with self.subTest(cover=cover):
                directory, save, b = self.session()
                save.set_block(x, y, z, STONE)
                save.set_block(x, y + 1, z, cover)
                self.write(b, pod())
                self.assertEqual(b.finish().machines, [])

    def test_the_zone_is_read_with_the_plan_laid(self):
        """Ground the write itself takes out is no floor of the world's."""
        directory, save, b = self.session()
        save.set_block(*self.cell(BOWL), "minecraft:grass_block")
        result = self.write(b, pod(), dig=True)
        self.assertEqual(result.cleared, 1)
        self.assertEqual(b.finish().machines, [])

    def test_a_block_under_the_plans_own_is_no_floor(self):
        """The world's stone under the hopper, whose own top holds nobody:
        read without the plan's cells, a golem's floor."""
        directory, save, b = self.session()
        save.set_block(*self.cell((5, -1, 0)), STONE)
        self.write(b, pod())
        self.assertEqual(b.finish().machines, [])

    def test_the_zone_is_the_builders_dimensions(self):
        """The player stands in the nether, which a read that names no
        dimension takes, and the pod is written in the overworld: only a
        bank there is in its zone."""
        for where, refused in (("the_nether", False), ("overworld", True)):
            with self.subTest(bank=where):
                directory, save, _ = self.session(dimension="the_nether")
                save._load_player()["Dimension"] = TagString(
                    "minecraft:the_nether")
                self.assertEqual(save.dimension().name,
                                 "minecraft:the_nether")
                b = Builder(save, dimension="minecraft:overworld")
                save.set_block(*self.cell(self.BANK), STONE,
                               dimension=f"minecraft:{where}")
                if refused:
                    self.refused(directory, save, b, pod(),
                                 "none of its summons")
                else:
                    self.write(b, pod())
                    self.assertEqual(b.finish().machines, [])

    #: Over a summons, past the cells the pod keeps clear.
    OVER = tuple((x, y + 1, z) for x, y, z in SUMMONS)

    def test_a_summons_the_world_takes_is_named(self):
        """Whatever the proof, and ``finish()`` names it again: with one of
        its two floors left, a golem still comes."""
        x, y, z = self.cell(SUMMONS[0])
        slab = "minecraft:stone_slab[type=bottom]"
        # Glass where its head would be, and a slab further up, which the
        # game's look down the column stops at.
        for up, block in ((1, GLASS), (4, slab)):
            for proof in ("static", "run"):
                with self.subTest(block=block, proof=proof):
                    placed = pod().turned(Frame(AT, "south"))
                    directory, save, b = self.session()
                    save.set_block(x, y + up, z, block)
                    with mock.patch.object(proven, "VERDICTS",
                                           self.ran(placed)):
                        result = self.write(b, pod(), proof=proof)
                        done = b.finish()
                    self.assertEqual(result.written, 9)
                    (line,) = self.said(result, "how often a golem comes")
                    self.assertIn("takes 1 of the 2 floors it lays for one",
                                  line)
                    self.assertIn(f"{(x, y, z)}, under {block.split('[')[0]}",
                                  line)
                    self.assertTrue(line.endswith(f" at {(x, y + up, z)}"),
                                    line)
                    self.assertEqual(done.machines, [])
                    self.assertIn(f"machine 'pod': not judged: {line}",
                                  done.machines_unjudged)
        directory, save, b = self.session()
        self.assertEqual(self.said(self.write(b, pod()),
                                   "how often a golem comes"), [])

    def test_with_none_of_its_summons_left_it_is_refused(self):
        directory, save, b = self.session()
        for local in self.OVER:
            save.set_block(*self.cell(local), GLASS)
        x, y, z = self.cell(SUMMONS[0])
        error = self.refused(
            directory, save, b, pod(),
            "no golem can be summoned: the world leaves its villagers none "
            "of the 2 floors it lays for one",
            f"{(x, y, z)}, under {GLASS} at {(x, y + 1, z)}; ",
            "take out what stands there")
        self.assertEqual(len(error.faults), 1, error.faults)

    def test_finish_finds_its_summons_covered(self):
        directory, save, b = self.session()
        self.write(b, pod())
        b.set(*self.cell(self.OVER[0]), GLASS)
        done = b.finish()
        self.assertEqual(done.machines, [])
        self.assertEqual(len([line for line in done.machines_unjudged
                              if "how often a golem comes" in line]), 1)
        b.set(*self.cell(self.OVER[1]), GLASS)
        (fault,) = b.finish().machines
        self.assertTrue(fault.startswith(
            "machine 'pod': no golem can be summoned: "), fault)

    def test_a_bank_past_the_zone_is_no_ones(self):
        # The room's columns are 0 across, 0 and 1 out; 9 is past them.
        directory, save, b = self.session()
        save.set_block(*self.cell((-9, 0, 0)), STONE)
        save.set_block(*self.cell((-3, -7, 0)), STONE)
        self.write(b, pod())

    def test_every_floor_is_a_fault(self):
        directory, save, b = self.session()
        for across in (-4, -5, -6):
            save.set_block(*self.cell((across, 0, 0)), STONE)
        error = self.refused(directory, save, b, pod(), "3 faults, first: ")
        self.assertEqual(len(error.faults), 3)

    def test_a_cell_that_cannot_be_read_is_a_fault(self):
        """The scene ends at x 47: a room nearer than 8 to it asks cells of
        a chunk nobody generated."""
        directory, save, b = self.session()
        frame = Frame((41, AT[1], 20), "south")
        self.refused(directory, save, b, pod(),
                     "nothing can be said of (48, ",
                     "where a villager may summon an iron golem", frame=frame)

    def test_finish_asks_the_zone_again(self):
        directory, save, b = self.session()
        self.write(b, pod())
        self.assertEqual(b.finish().machines, [])
        x, y, z = self.cell(self.BANK)
        b.set(x, y, z, STONE)
        (fault,) = b.finish().machines
        self.assertTrue(fault.startswith(
            f"machine 'pod': a villager in its pens may summon an iron "
            f"golem into {(x, y + 1, z)}, on {STONE} at {(x, y, z)}"), fault)
        b.set(x, y + 1, z, GLASS)
        self.assertEqual(b.finish().machines, [])

    def test_a_circuit_with_no_summons_asks_no_zone(self):
        directory, save, b = self.session()
        save.set_block(*self.cell(self.BANK), STONE)
        result = self.write(b, pod(summons=None))
        self.assertNotIn("where golems are summoned", checks_made(result))
        self.assertNotIn(_SUMMONS_ASPECT, result.unjudged)


class StandingTests(GroupCase):
    """What a pod or a portal at work holds, left and counted."""

    def again(self, save, made):
        """``made`` laid over itself: nothing written, nothing said by
        ``finish()`` or ``verify``."""
        b = Builder(save)
        result = self.write(b, made)
        self.assertEqual((result.written, result.cleared), (0, 0))
        done = b.finish()
        self.assertEqual((done.machines, done.machines_not_at_rest), ([], []))
        placed = made.turned(Frame(AT, "south"))
        self.assertEqual(placed.verify(save, at_rest=True), [])
        return result

    def test_a_villager_and_a_zombie_in_their_pens_are_counted(self):
        directory, save, b = self.session()
        self.stand(save, VILLAGER, (0, 2, 0))
        self.stand(save, ZOMBIE, CELL[0])
        result = self.write(b, pod())
        self.assertEqual((result.livestock, result.caught, result.leavings),
                         (2, 0, 0))
        self.assertIn("livestock, left as they stand: 2 mobs in its pens",
                      result.describe().splitlines())
        self.assertIn(_KEPT_ASPECT, result.unjudged)
        self.assertNotIn(_PENS_ASPECT, result.unjudged)
        self.assertEqual(b.finish().machines, [])
        self.assertEqual(self.again(save, pod()).livestock, 2)

    def test_each_outside_its_own_pen_is_refused(self):
        for kind, local in ((ZOMBIE, FOOT), (ZOMBIE, SUMMONS[0]),
                            (VILLAGER, CELL[0]), (VILLAGER, SUMMONS[1])):
            with self.subTest(kind=kind, local=local):
                directory, save, b = self.session()
                self.stand(save, kind, local, 0.6)
                self.refused(directory, save, b, pod(), f"a {kind} stands "
                             f"at ", "in the machine's claim: nothing here "
                             "removes an entity")

    def test_its_quarry_in_a_catch_is_counted(self):
        for made, standing, words in (
                (pod, ((GOLEM, SUMMONS[0], 0.0), (GOLEM, HOPPER, 0.6875),
                       (GOLEM, BOWL, 0.0)), "3 mobs in its catches"),
                (gate, ((PIGLIN, GATE_HOPPER, 0.6875), (PIGLIN, SHEET[0], 0.0),
                        (HEN, GATE_HOPPER, 0.6875)),
                 "3 mobs in its catches")):
            with self.subTest(made=made.__name__):
                directory, save, b = self.session()
                self.write(b, made())
                for kind, local, dy in standing:
                    self.stand(save, kind, local, dy)
                self.assertEqual(b.finish().machines, [])
                result = self.again(save, made())
                self.assertEqual((result.caught, result.leavings), (3, 0))
                self.assertIn(f"at work, left as they stand: {words}",
                              result.describe().splitlines())

    def test_a_kind_its_quarry_does_not_name_is_refused(self):
        for made, kind, local in ((pod, stock.SKELETON, SUMMONS[0]),
                                  (gate, ZOMBIE, GATE_HOPPER),
                                  (gate, GOLEM, SHEET[0])):
            with self.subTest(made=made.__name__, kind=kind):
                directory, save, b = self.session()
                self.write(b, made())
                self.stand(save, kind, local, 0.6875)
                self.refused(directory, save, Builder(save), made(),
                             f"{kind} stands at ", "in the machine's claim")
                self.assertTrue(b.finish().machines)

    def test_a_golem_that_got_out_of_its_catches_is_refused(self):
        directory, save, b = self.session()
        self.write(b, pod())
        self.stand(save, GOLEM, (0, 2, 1))
        self.refused(directory, save, Builder(save), pod(),
                     f"{GOLEM} stands at ")

    def test_loose_items_are_leavings(self):
        for made, cells in ((pod, (SUMMONS[0], BOWL, CELL[1])),
                            (gate, (SHEET[1], GATE_HOPPER))):
            with self.subTest(made=made.__name__):
                directory, save, b = self.session()
                self.write(b, made())
                for local in cells:
                    self.stand(save, ITEM, local, 0.6875)
                self.assertEqual(self.again(save, made()).leavings,
                                 len(cells))

    def test_what_it_brings_is_named_by_its_quarry(self):
        directory, save, b = self.session()
        result = self.write(b, pod())
        self.assertIn(_QUARRY_ASPECT.format(kinds="iron golem"),
                      result.unjudged)
        self.assertNotIn(_CATCH_ASPECT, result.unjudged)
        directory, save, b = self.session()
        self.assertIn(
            _QUARRY_ASPECT.format(kinds="zombified piglin and chicken"),
            self.write(b, gate()).unjudged)

    def test_the_ride_is_its_quarrys_whatever_its_nets(self):
        from heaton_voxel.craft.build.machines.circuit import Net
        hopper, chest = (4, 0, 0), (4, 0, 1)
        made = Circuit(
            [Part.block((0, 0, 0), "minecraft:soul_sand"),
             Part.bubbles((0, 1, 0), drag=False),
             Part.hopper(hopper, into="south"),
             Part.chest(chest, front="south")],
            name="ride", volume={(0, 2, 0): "clear"}, catches=[(0, 2, 0)],
            quarry=(GOLEM,),
            nets=[Net("haul", (hopper,), (chest,), kind="items")])
        found = mock.Mock(level="static")
        self.assertEqual(_water_aspects(made.at(4, 64, 4), found),
                         [_BODY_RIDE_ASPECT])


class BedTests(GroupCase):
    """A bed somebody sleeps in is the bed laid, by the play table."""

    def asleep(self):
        directory, save, b = self.session()
        self.write(b, pod())
        for local in (FOOT, HEAD):
            stored = str(save.get_block(*self.cell(local)))
            self.assertIn("occupied=false", stored)
            save.set_block(*self.cell(local),
                           stored.replace("occupied=false", "occupied=true"))
        self.stand(save, VILLAGER, HEAD, 0.6875)
        return directory, save

    def played(self, table):
        kept = {name: props for name, props in proven.PLAYED.items()
                if name != RED_BED}
        return mock.patch.object(proven, "PLAYED", {**kept, **table})

    def test_with_the_table_taught_it_is_left(self):
        directory, save = self.asleep()
        with self.played({RED_BED: frozenset({"occupied"})}):
            b = Builder(save)
            result = self.write(b, pod())
            self.assertEqual((result.written, result.cleared,
                              result.livestock), (0, 0, 1))
            self.assertEqual(b.finish().machines, [])
            self.assertEqual(pod().turned(Frame(AT, "south")).verify(save),
                             [])
        self.assertIn("occupied=true",
                      str(save.get_block(*self.cell(HEAD))))

    def test_it_is_the_table_that_says_so(self):
        directory, save = self.asleep()
        with self.played({}):
            self.refused(directory, save, Builder(save), pod(),
                         "occupied=true", "where the machine needs")


if __name__ == "__main__":
    unittest.main()
