"""Scenario format 5 (``craft.build.machines.scenario``): the entities',
the player's, the world's and the clock's steps, the new keywords on old
steps, a scenario's :class:`Plan` and what it derives, the rules a case
keeps of them, and that no committed scenario digests otherwise.

Every test here reads the code and the committed fixtures alone; none
starts the game. The tables the driver mirrors (``ENTITY_OPS``,
``EXPLOSIVES``) are held to ``tools/gametest/Bench.java`` by
``tests/test_bench_driver.py``, not here."""

from __future__ import annotations

import hashlib
import json
import os
import pickle
import unittest

from heaton_voxel.blocks import BlockState
from heaton_voxel.craft.build.machines import HopperRun, LampSwitch
from heaton_voxel.craft.build.machines import scenario as sc
from heaton_voxel.craft.build.machines.canes import CaneFarm
from heaton_voxel.craft.build.machines.pistons import RetractableBridge
from heaton_voxel.craft.build.machines.scenario import (
    FRAMES, AwaitClock, Biome, Discard, Effect, Entities, Expect, Follow, Grow, Holds,
    Hurt, Lying, Place, Plan, Present, Raid, Read, Ride, Sample, Scenario, SetTime,
    Snapshot, Spawn, Stand, Step, Still, Structure, Unchanged, UseItem, Wait,
    WaitUntil, Wake)
from heaton_voxel.craft.errors import IllegalBlock, IllegalItem
from heaton_voxel.nbt import NBTError
from heaton_voxel.schem import Schematic

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MACHINES = os.path.join(ROOT, "fixtures", "machines")
DV = 5136

#: Digests copied from the committed fixtures, each the local scenario's
#: as the game was given it: ``amenities.json``'s ``on_off``,
#: ``itemways.json``'s ``carry``, ``canes.json``'s ``harvest`` of one
#: column (a ``Grow`` with ``until``) and ``pistons.json``'s ``toggle`` (a
#: ``Still``, ``Snapshot``s and ``Unchanged``).
COMMITTED = {
    ("amenities.json", "lamp_switch", "on_off"):
        "e7f30f8e7346833b02e1be398890b9e8b2730d7ac8e17655dfb240b33b1bd408",
    ("itemways.json", "hopper_run", "carry"):
        "91845595bdc6da90684d227a8e4bd383f5744c4d5b4563b6adc562fffe17a704",
    ("canes.json", "cane_farm_1", "harvest"):
        "bde3c480abfa2e1de320b2550db722211ece4b8c2c1b5b013a5e558034bfc022",
    ("pistons.json", "retractable_bridge", "toggle"):
        "27e913320942e8e29ff0bfd690e384ce25fea49c78a14acf1454761b0f28fb05",
}

STONE = "minecraft:stone"
ZOMBIE = '{id:"minecraft:zombie",PersistenceRequired:1b}'
CART_KEY = "placed:1,0,1:minecraft:minecart"


def shipped(name: str):
    with open(os.path.join(MACHINES, name), encoding="utf-8") as handle:
        return json.load(handle)


def committed_scenarios() -> dict:
    """The four committed scenarios, by the keys of :data:`COMMITTED`,
    as the code writes them now."""
    on_off, = LampSwitch(casing=STONE).scenarios()
    carry, = HopperRun(casing=STONE).scenarios()
    harvest, = CaneFarm(1, casing=STONE).scenarios()
    toggle, = RetractableBridge(1, casing=STONE, deck="minecraft:smooth_stone").scenarios()
    return {("amenities.json", "lamp_switch", "on_off"): on_off,
            ("itemways.json", "hopper_run", "carry"): carry,
            ("canes.json", "cane_farm_1", "harvest"): harvest,
            ("pistons.json", "retractable_bridge", "toggle"): toggle}


def platform(width=4, height=2, length=4) -> Schematic:
    """A stone floor under air: a layout no step of these tests disturbs."""
    layout = Schematic.new(width, height, length, DV)
    for x in range(width):
        for z in range(length):
            layout.set_block(x, 0, z, BlockState(STONE))
    return layout


def refused(test, call, *words, kind=NBTError) -> str:
    with test.assertRaises(kind) as caught:
        call()
    message = str(caught.exception)
    for word in words:
        test.assertIn(word, message)
    return message


def stood(*steps, plan=None, name="s") -> Scenario:
    """A scenario standing a player first, then waking, then ``steps``."""
    return Scenario(name, [Stand((0, 1, 0)), Wake(), *steps], plan)


#: Each of format 5's steps, beside the JSON it writes, a field off its
#: default where it has one, and once more at every default.
WRITTEN = (
    (Spawn("z", (1, 1, 1), ZOMBIE),
     ["spawn", {"at": [1, 1, 1], "name": "z",
                "nbt": '{PersistenceRequired:1b,id:"minecraft:zombie"}'}]),
    (Spawn("pigs", "pen", '{id:"pig"}', count=3, free_will=False, finalize=True,
           rebase={"time": ["last_slept"], "pos": ["home"]}),
     ["spawn", {"at": "pen", "count": 3, "finalize": True, "free_will": False,
                "name": "pigs", "nbt": '{id:"minecraft:pig"}',
                "rebase": {"pos": ["home"], "time": ["last_slept"]}}]),
    (Present("zombie", (2, 2, 2), (0, 0, 0), count=1),
     ["present", {"count": 1, "from": [0, 0, 0], "to": [2, 2, 2],
                  "type": "minecraft:zombie"}]),
    (Present("category:monster", (0, 0, 0), (3, 1, 3),
             {"key": "spawned:z", "baby": True, "resting": False,
              "nbt": {"Health": {"at_least": 1}, "IsBaby": {"present": True}}},
             at_least=1, at_most=4, within=40, name="seen"),
     ["present", {"at_least": 1, "at_most": 4, "from": [0, 0, 0], "name": "seen",
                  "to": [3, 1, 3], "type": "category:monster",
                  "where": {"baby": True, "key": "spawned:z",
                            "nbt": {"Health": {"at_least": 1},
                                    "IsBaby": {"present": True}},
                            "resting": False},
                  "within": 40}]),
    (Entities("ents", "#minecraft:raiders", (0, 0, 0), (3, 3, 3)),
     ["entities", {"from": [0, 0, 0], "name": "ents", "to": [3, 3, 3],
                   "type": "#minecraft:raiders"}]),
    (Entities("all", "*", (0, 0, 0), (1, 1, 1), nbt=("Pos",),
              brain=("minecraft:home",)),
     ["entities", {"brain": ["minecraft:home"], "from": [0, 0, 0], "name": "all",
                   "nbt": ["Pos"], "to": [1, 1, 1], "type": "*"}]),
    (Follow("trail", CART_KEY, 2, 100),
     ["follow", {"every": 2, "key": CART_KEY, "name": "trail", "ticks": 100}]),
    (Follow("panic", "spawned:z", 5, 200, moved=True, brain=("minecraft:nearest_hostile",),
            flags=("panic", "sleeping")),
     ["follow", {"brain": ["minecraft:nearest_hostile"], "every": 5,
                 "flags": ["panic", "sleeping"], "key": "spawned:z", "moved": True,
                 "name": "panic", "ticks": 200}]),
    (Follow("watch", "spawned:villager", 5, 100, brain=("minecraft:nearest_hostile",),
            flags=("panic", "sleeping"),
            expect={"panic": True, "minecraft:nearest_hostile": True, "sleeping": False}),
     ["follow", {"brain": ["minecraft:nearest_hostile"], "every": 5,
                 "expect": {"minecraft:nearest_hostile": True, "panic": True,
                            "sleeping": False},
                 "flags": ["panic", "sleeping"], "key": "spawned:villager",
                 "name": "watch", "ticks": 100}]),
    (Discard("minecraft:tnt", (0, 0, 0), (2, 2, 2)),
     ["discard", {"from": [0, 0, 0], "to": [2, 2, 2], "type": "minecraft:tnt"}]),
    (Stand((0, 1, 0)), ["player", {"at": [0, 1, 0]}]),
    (Hurt("zombie", (0, 0, 0), (1, 1, 1), 100),
     ["hurt", {"amount": 100, "from": [0, 0, 0], "to": [1, 1, 1],
               "type": "minecraft:zombie"}]),
    (Hurt("zombie", (0, 0, 0), (1, 1, 1), 2.5, by="fall"),
     ["hurt", {"amount": 2.5, "by": "fall", "from": [0, 0, 0], "to": [1, 1, 1],
               "type": "minecraft:zombie"}]),
    (UseItem((1, 0, 1), "water_bucket"),
     ["use_item", {"at": [1, 0, 1], "item": "minecraft:water_bucket"}]),
    (UseItem((1, 0, 1), "minecraft:oak_sapling", face="up"),
     ["use_item", {"at": [1, 0, 1], "face": "up", "item": "minecraft:oak_sapling"}]),
    (Ride(CART_KEY), ["ride", {"key": CART_KEY}]),
    (Effect("minecraft:speed", 100), ["effect", {"id": "minecraft:speed", "ticks": 100}]),
    (Effect("minecraft:raid_omen", 600, amplifier=2),
     ["effect", {"amplifier": 2, "id": "minecraft:raid_omen", "ticks": 600}]),
    (Raid((2, 1, 2)), ["raid", {"at": [2, 1, 2]}]),
    (Place((1, 1, 1), "minecraft:redstone_block"),
     ["place", {"at": [1, 1, 1], "state": "minecraft:redstone_block"}]),
    (Place((1, 1, 1), "minecraft:observer[facing=north]"),
     ["place", {"at": [1, 1, 1], "state": "minecraft:observer[facing=north]"}]),
    (Biome("minecraft:plains"), ["biome", {"biome": "minecraft:plains"}]),
    (Biome("minecraft:desert", (3, 0, 3), (0, 2, 0)),
     ["biome", {"biome": "minecraft:desert", "from": [0, 0, 0], "to": [3, 2, 3]}]),
    (Biome("minecraft:plains", (0, 0, 0), (3, 2, 3), expect={"set": 0}),
     ["biome", {"biome": "minecraft:plains", "expect": {"set": 0}, "from": [0, 0, 0],
                "to": [3, 2, 3]}]),
    (Biome("minecraft:desert", expect={"set": {"at_least": 1}}),
     ["biome", {"biome": "minecraft:desert", "expect": {"set": {"at_least": 1}}}]),
    (Structure("minecraft:fortress", (0, 0, 0), (3, 2, 3)),
     ["structure", {"from": [0, 0, 0], "id": "minecraft:fortress", "to": [3, 2, 3]}]),
    (AwaitClock(18000, 6000), ["await_clock", {"at_least": 18000, "within": 6000}]),
    (AwaitClock(30000, 20000, name="dusk"),
     ["await_clock", {"at_least": 30000, "name": "dusk", "within": 20000}]),
    (Read("water", (1, 0, 1), fluid=True),
     ["read", {"at": [1, 0, 1], "fluid": True, "name": "water"}]),
    (Read("here", (0, 0, 0), biome=True, expect={"biome": "minecraft:plains"}),
     ["read", {"at": [0, 0, 0], "biome": True, "expect": {"biome": "minecraft:plains"},
               "name": "here"}]),
    (Read("raid", (0, 0, 0), raid=True),
     ["read", {"at": [0, 0, 0], "name": "raid", "raid": True}]),
    (Read("me", player=True, expect={"effects.0.amplifier": {"at_least": 1}}),
     ["read", {"expect": {"effects.0.amplifier": {"at_least": 1}}, "name": "me",
               "player": True}]),
    (Read("spawns", (0, 1, 0), mobs="monster"),
     ["read", {"at": [0, 1, 0], "mobs": "monster", "name": "spawns"}]),
)

#: Old steps with format 5's keywords, beside the JSON each writes.
KEYWORDS = (
    (Holds((0, 0, 0), "iron_ingot", at_least=2, at_most=4),
     ["holds", {"at": [0, 0, 0], "at_least": 2, "at_most": 4,
                "item": "minecraft:iron_ingot"}]),
    (Holds(None, "iron_ingot", 0, entity="spawned:cart"),
     ["holds", {"count": 0, "entity": "spawned:cart", "item": "minecraft:iron_ingot"}]),
    (Holds((2, 0, 3), None, 64, within=60, since="step"),
     ["holds", {"at": [2, 0, 3], "count": 64, "since": "step", "within": 60}]),
    (Lying((0, 0, 0), (1, 1, 1), None, at_most=3),
     ["lying", {"at_most": 3, "from": [0, 0, 0], "to": [1, 1, 1]}]),
    (Lying((0, 0, 0), (1, 1, 1), "minecraft:stone", at_least=1, within=5, since="step"),
     ["lying", {"at_least": 1, "from": [0, 0, 0], "item": "minecraft:stone",
                "since": "step", "to": [1, 1, 1], "within": 5}]),
    (Still(timeout=10, entities=("minecraft:minecart",)),
     ["still", {"entities": ["minecraft:minecart"], "timeout": 10}]),
    (Snapshot("rest", entities=True),
     ["snapshot", {"entities": True, "name": "rest"}]),
    (Snapshot("rest", entities=True, nbt=("Pos", "Motion"), brain=("minecraft:home",)),
     ["snapshot", {"brain": ["minecraft:home"], "entities": True, "name": "rest",
                   "nbt": ["Pos", "Motion"]}]),
    (Unchanged("rest", entities=True),
     ["expect", {"entities": True, "unchanged_since": "rest"}]),
    (Grow((0, 0, 0), (1, 1, 1), 100, until=((0, 0, 0), "minecraft:nether_wart",
                                            {"age": "3"})),
     ["random_tick", {"from": [0, 0, 0], "ticks": 100, "to": [1, 1, 1],
                      "until": {"at": [0, 0, 0], "block": "minecraft:nether_wart",
                                "props": {"age": "3"}}}]),
    (Expect((0, 0, 0), {"lit": "true"}, within=5, since="step"),
     ["expect", {"at": [0, 0, 0], "props": {"lit": "true"}, "since": "step",
                 "within": 5}]),
    (WaitUntil((0, 0, 0), None, block=STONE, timeout=5, name="w", since="step"),
     ["wait_until", {"at": [0, 0, 0], "block": STONE, "name": "w", "since": "step",
                     "timeout": 5}]),
)

#: Old steps with every format 5 keyword at its default, beside the JSON
#: format 4 wrote for them.
FORMAT_FOUR = (
    (Snapshot("rest"), ["snapshot", {"name": "rest"}]),
    (Still(timeout=3), ["still", {"timeout": 3}]),
    (Unchanged("rest", block_entities=True),
     ["expect", {"block_entities": True, "unchanged_since": "rest"}]),
    (Holds((0, 0, 1), None, 0), ["holds", {"at": [0, 0, 1], "count": 0}]),
    (Lying((1, 0, -2), (6, 1, 2), None, 0, within=40, name="spilled"),
     ["lying", {"count": 0, "from": [1, 0, -2], "name": "spilled", "to": [6, 1, 2],
                "within": 40}]),
    (Grow((0, 2, 0), (0, 4, 2), 600, until=((0, 1, 1), "minecraft:attached_pumpkin_stem")),
     ["random_tick", {"from": [0, 2, 0], "ticks": 600, "to": [0, 4, 2],
                      "until": {"at": [0, 1, 1],
                                "block": "minecraft:attached_pumpkin_stem"}}]),
    (Expect((5, 1, 2), {"lit": "false"}, within=12, name="dark"),
     ["expect", {"at": [5, 1, 2], "name": "dark", "props": {"lit": "false"},
                 "within": 12}]),
    (WaitUntil((5, 1, 2), {"lit": "true"}, timeout=8, name="lit_after"),
     ["wait_until", {"at": [5, 1, 2], "name": "lit_after", "props": {"lit": "true"},
                     "timeout": 8}]),
)


class ConstantTests(unittest.TestCase):
    def test_the_format_is_five_with_nothing_reserved_and_one_bound(self):
        self.assertEqual(sc.SCENARIO_FORMAT, 5)
        self.assertEqual(sc._RESERVED, {})
        self.assertEqual(sc._MAX_TICKS, 240000)

    def test_the_mob_categories_are_the_games_eight(self):
        self.assertEqual(sc.MOB_CATEGORIES, (
            "monster", "creature", "ambient", "axolotls", "underground_water_creature",
            "water_creature", "water_ambient", "misc"))

    def test_the_explosives_are_the_drivers_three_lists(self):
        self.assertEqual(set(sc.EXPLOSIVES), {"types", "blocks", "items"})
        self.assertEqual(sc.EXPLOSIVES["types"], frozenset(
            "minecraft:" + name for name in (
                "tnt", "tnt_minecart", "creeper", "end_crystal", "wither", "fireball",
                "wither_skull", "ghast")))
        self.assertEqual(sc.EXPLOSIVES["blocks"], frozenset({"minecraft:tnt"}))
        self.assertEqual(sc.EXPLOSIVES["items"], frozenset(
            "minecraft:" + name for name in (
                "tnt", "tnt_minecart", "end_crystal", "creeper_spawn_egg",
                "ghast_spawn_egg", "wither_spawn_egg", "fire_charge")))
        with self.assertRaises(TypeError):
            sc.EXPLOSIVES["types"] = frozenset()  # type: ignore[index]

    def test_every_explosive_is_one_the_game_has(self):
        """The lists are written as bare names, so the id scan does not
        read them: each is held to the game's registries here."""
        from heaton_voxel.craft import item_registry
        from heaton_voxel.craft.blockinfo import is_block
        for kind in sc.EXPLOSIVES["types"]:
            self.assertIn(kind, item_registry.ENTITY_IDS)
        for item in sc.EXPLOSIVES["items"]:
            self.assertIn(item, item_registry.ITEM_IDS)
        for block in sc.EXPLOSIVES["blocks"]:
            self.assertTrue(is_block(block))

    def test_the_entity_ops_name_each_op_and_the_keywords_that_need_entities(self):
        self.assertEqual(dict(sc.ENTITY_OPS), {
            "count": frozenset(), "discard": frozenset(), "hurt": frozenset(),
            "ride": frozenset(), "spawn": frozenset(), "use_item": frozenset(),
            "player": frozenset(), "raid": frozenset(),
            "sample": frozenset({"entity"}), "snapshot": frozenset({"entities"}),
            "still": frozenset({"entities"}),
            "wait_until": frozenset({"entities", "entity"}),
            "watch": frozenset({"entities"}), "record": frozenset({"entity"})})

    def test_the_new_stimuli_and_their_ops(self):
        new = {Spawn, Discard, Hurt, UseItem, Ride, Effect, Raid, Place}
        self.assertLessEqual(new, set(sc.STIMULI))
        for kind in new:
            with self.subTest(step=kind.__name__):
                self.assertTrue(kind.stimulus)
                self.assertIn(kind.op, sc._STIMULUS_OPS)
        for kind in (Present, Entities, Follow, Stand, Biome, Structure, AwaitClock,
                     Read):
            with self.subTest(step=kind.__name__):
                self.assertFalse(kind.stimulus)
                self.assertNotIn(kind, sc.STIMULI)
        self.assertIn("count", sc._OBSERVATION_OPS)

    def test_every_new_step_is_exported(self):
        for name in ("Spawn", "Present", "Entities", "Follow", "Discard", "Stand",
                     "Hurt", "UseItem", "Ride", "Effect", "Raid", "Place", "Biome",
                     "Structure", "AwaitClock", "Read", "Plan", "ENTITY_OPS",
                     "EXPLOSIVES", "MOB_CATEGORIES"):
            with self.subTest(name=name):
                self.assertIn(name, sc.__all__)


class JsonTests(unittest.TestCase):
    def test_each_new_step_writes_its_json_and_reads_it_back(self):
        for step, written in WRITTEN + KEYWORDS:
            with self.subTest(step=step):
                self.assertEqual(step.to_json(), written)
                text = json.loads(json.dumps(step.to_json()))
                self.assertEqual(Step.from_json(text), step)
                self.assertEqual(type(step).from_json(text), step)
                self.assertEqual(eval(repr(step), vars(sc)), step)
                self.assertEqual(pickle.loads(pickle.dumps(step)), step)
                self.assertEqual(hash(Step.from_json(text)), hash(step))

    def test_a_keyword_at_its_default_leaves_format_fours_json(self):
        for step, written in FORMAT_FOUR:
            with self.subTest(step=step):
                self.assertEqual(step.to_json(), written)
                self.assertEqual(Step.from_json(written), step)

    def test_one_step_of_every_op_is_written(self):
        ops = {step.op for step, _ in WRITTEN}
        self.assertEqual(ops, {"spawn", "present", "entities", "follow", "discard",
                               "player", "hurt", "use_item", "ride", "effect", "raid",
                               "place", "biome", "structure", "await_clock", "read"})
        for op in ops:
            with self.subTest(op=op):
                self.assertIn(op, sc._BY_OP)

    def test_a_parameter_a_step_does_not_take_is_refused_naming_format_five(self):
        for data, words in (
                (["spawn", {"at": [0, 0, 0], "name": "z", "nbt": ZOMBIE, "pos": 1}],
                 "step 'spawn' has no parameter 'pos' in scenario format 5"),
                (["read", {"name": "r", "at": [0, 0, 0], "fluid": True, "poi": True}],
                 "no parameter 'poi'"),
                (["read", {"name": "r", "at": [0, 0, 0], "spawning": True}],
                 "no parameter 'spawning'"),
                (["present", {"type": "zombie", "from": [0, 0, 0]}],
                 "step 'present' needs the parameter 'to'"),
                (["holds", {"at": [0, 0, 0]}], "step 'holds' needs the parameter 'count'"),
                (["holds", {"count": 1}], "step 'holds' needs the parameter 'at'"),
                (["lying", {"from": [0, 0, 0], "to": [0, 0, 0]}],
                 "step 'lying' needs the parameter 'count'"),
                (["random_tick", {"from": [0, 0, 0], "to": [0, 0, 0], "ticks": 2,
                                  "until": {"at": [0, 0, 0], "block": STONE,
                                            "state": {}}}], "its until is"),
                (["sweep", {}], "scenario format 5 has no step 'sweep'")):
            with self.subTest(data=data):
                refused(self, lambda: Step.from_json(data), words)


class RefusalTests(unittest.TestCase):
    """Every field of every new step refused by name."""

    def test_each_refusal_names_its_step_and_field(self):
        box = ((0, 0, 0), (1, 1, 1))
        cases = [
            (lambda: Spawn("Z", (0, 0, 0), ZOMBIE), "Spawn: name"),
            (lambda: Spawn("z", (0, 0, 0), ZOMBIE, count=0), "Spawn: count"),
            (lambda: Spawn("z", (0, 0, 0), ZOMBIE, count=65), "Spawn: count"),
            (lambda: Spawn("z", (0, 0, 0), "{Health:1f}"), "Spawn: nbt names no id"),
            (lambda: Spawn("z", (0, 0, 0), "{id:"), "Spawn: nbt is SNBT"),
            (lambda: Spawn("z", (0, 0, 0), "[1,2]"), "Spawn: nbt is a compound"),
            (lambda: Spawn("z", (0, 0, 0), 7), "Spawn: nbt is an entity's SNBT"),
            (lambda: Spawn("z", (0, 0, 0), ZOMBIE, free_will=0), "Spawn: free_will"),
            (lambda: Spawn("z", (0, 0, 0), ZOMBIE, finalize="yes"), "Spawn: finalize"),
            (lambda: Spawn("z", (0, 0, 0), ZOMBIE, rebase={"age": ["x"]}),
             "Spawn: rebase takes time and pos"),
            (lambda: Spawn("z", (0, 0, 0), ZOMBIE, rebase={"time": []}),
             "Spawn: rebase: time names no path"),
            (lambda: Present("zombie", *box), "Present asks nothing"),
            (lambda: Present("zombie", *box, count=1, at_least=1), "never both"),
            (lambda: Present("zombie", *box, at_least=3, at_most=2), "a range nothing is in"),
            (lambda: Present("zombie", *box, count=-1), "Present: count"),
            (lambda: Present("zombie", *box, count=1000001), "Present: count"),
            (lambda: Present("zombie", *box, count=1, within=240001), "Present: within"),
            (lambda: Present("zombie", *box, {"color": 1}, count=1), "Present: where asks"),
            (lambda: Present("zombie", *box, {"key": "pig"}, count=1), "Present: where: key"),
            (lambda: Present("zombie", *box, {"baby": 1}, count=1), "Present: where: baby"),
            (lambda: Present("zombie", *box, {"nbt": {"A": {"most": 1}}}, count=1),
             "Present: where: nbt A asks present"),
            (lambda: Present("zombie", "a", (1, 1, 1, 1), count=1), "Present: high"),
            (lambda: Present("category:boss", *box, count=1),
             "Present: what: category:boss names a mob category the game lacks"),
            (lambda: Present("#raiders", *box, count=1), "Present: what's tag"),
            (lambda: Entities("e", "zombie", *box, brain=("home",)), "Entities: brain"),
            (lambda: Entities("e", "zombie", *box, nbt=("Pos", "Pos")),
             "Entities: nbt names one entry twice"),
            (lambda: Entities("E", "zombie", *box), "Entities: name"),
            (lambda: Follow("f", "cart", 1, 10), "Follow: key"),
            (lambda: Follow("f", CART_KEY, 0, 10), "Follow: every"),
            (lambda: Follow("f", CART_KEY, 1, 240001), "Follow: ticks"),
            (lambda: Follow("f", CART_KEY, 1, 10, moved="yes"), "Follow: moved"),
            (lambda: Follow("f", CART_KEY, 1, 10, flags=("angry",)), "Follow: flags"),
            (lambda: Follow("f", CART_KEY, 1, 10, expect={"panic": True}),
             "Follow: expect names 'panic'", "records no memory and no flag"),
            (lambda: Follow("f", CART_KEY, 1, 10, brain=("minecraft:home",),
                            expect={"minecraft:nearest_hostile": True}),
             "Follow: expect names 'minecraft:nearest_hostile'", "records minecraft:home"),
            (lambda: Follow("f", CART_KEY, 1, 10, flags=("panic",), expect={"panic": 1}),
             "Follow: expect: panic is True or False"),
            (lambda: Follow("f", CART_KEY, 1, 10, flags=("panic",), expect={}),
             "Follow: expect maps a memory or a flag"),
            (lambda: Follow("f", CART_KEY, 1, 10, flags=("panic",), expect=["panic"]),
             "Follow: expect maps a memory or a flag"),
            (lambda: Discard("minecraft:no_such_mob", *box), "Discard: what"),
            (lambda: Hurt("zombie", *box, -1), "Hurt: amount"),
            (lambda: Hurt("zombie", *box, float("nan")), "Hurt: amount"),
            (lambda: Hurt("zombie", *box, 1, by="lava"), "Hurt: by"),
            (lambda: UseItem((0, 0, 0), "water_bucket", face="left"), "UseItem: face"),
            (lambda: UseItem((0, 0, 0), "minecraft:no_such_item"), "UseItem: item"),
            (lambda: Ride("spawned:Z"), "Ride: key"),
            (lambda: Effect("speed", 10), "Effect: id"),
            (lambda: Effect("minecraft:speed", 0), "Effect: ticks"),
            (lambda: Effect("minecraft:speed", 240001), "Effect: ticks"),
            (lambda: Effect("minecraft:speed", 10, amplifier=256), "Effect: amplifier"),
            (lambda: Place((0, 0, 0), "minecraft:observer[facing=sideways]"),
             "Place: state"),
            (lambda: Place((0, 0, 0), "stone"), "Place: state"),
            (lambda: Biome("minecraft:plains", (0, 0, 0)), "Biome: give both corners"),
            (lambda: Biome("plains"), "Biome: biome"),
            (lambda: Biome("minecraft:plains", expect={}), "Biome: expect asks set"),
            (lambda: Biome("minecraft:plains", expect={"pieces": 1}),
             "Biome: expect asks set"),
            (lambda: Biome("minecraft:plains", expect={"set": 0, "pieces": 1}),
             "Biome: expect asks set"),
            (lambda: Biome("minecraft:plains", expect=0), "Biome: expect asks set"),
            (lambda: Biome("minecraft:plains", expect={"set": -1}), "Biome: expect: set"),
            (lambda: Biome("minecraft:plains", expect={"set": True}), "Biome: expect: set"),
            (lambda: Biome("minecraft:plains", expect={"set": 1.0}), "Biome: expect: set"),
            (lambda: Biome("minecraft:plains", expect={"set": 2 ** 31}),
             "Biome: expect: set"),
            (lambda: Biome("minecraft:plains", expect={"set": {}}),
             "Biome: expect: set is a count or a range"),
            (lambda: Biome("minecraft:plains", expect={"set": {"present": True}}),
             "Biome: expect: set is a count or a range"),
            (lambda: Biome("minecraft:plains", expect={"set": {"at_least": -1}}),
             "Biome: expect: set: at_least"),
            (lambda: Biome("minecraft:plains", expect={"set": {"at_least": 3,
                                                                "at_most": 2}}),
             "a range nothing is in"),
            (lambda: Structure("fortress", *box), "Structure: id"),
            (lambda: AwaitClock(-1, 10), "AwaitClock: at_least"),
            (lambda: AwaitClock(10, 240001), "AwaitClock: within"),
            (lambda: Read("r", (0, 0, 0)), "Read names exactly one read", "none"),
            (lambda: Read("r", (0, 0, 0), fluid=True, biome=True),
             "Read names exactly one read", "fluid, biome"),
            (lambda: Read("r", (0, 0, 0), raid=True, mobs="monster"),
             "Read names exactly one read", "raid, mobs"),
            (lambda: Read("r", (0, 0, 0), mobs="boss"), "Read: mobs names a mob category"),
            (lambda: Read("r", (0, 0, 0), mobs="poi"), "Read: mobs names a mob category"),
            (lambda: Read("r", (0, 0, 0), player=True), "Read: the player is read"),
            (lambda: Read("r", fluid=True), "Read: at (fluid is read at a cell)"),
            (lambda: Read("r", (0, 0, 0), fluid=1), "Read: fluid"),
            (lambda: Read("r", (0, 0, 0), fluid=True, expect={}), "Read: expect"),
            (lambda: Holds((0, 0, 0), None, 1, entity=CART_KEY), "names both"),
            (lambda: Holds(None, None, 1, entity="cart"), "Holds: entity"),
            (lambda: Holds((0, 0, 0), None), "Holds asks nothing"),
            (lambda: Holds((0, 0, 0), None, 1, at_most=2), "never both"),
            (lambda: Holds((0, 0, 0), None, 1, since="tick"), "Holds: since"),
            (lambda: Holds((0, 0, 0), None, 1, since="step"),
             "Holds: since='step'", "within=0"),
            (lambda: Lying((0, 0, 0), (1, 1, 1), None, at_least=-1), "Lying: at_least"),
            (lambda: Expect((0, 0, 0), {"lit": "true"}, since="step"),
             "Expect: since='step'"),
            (lambda: WaitUntil((0, 0, 0), None, block=STONE, timeout=1, name="w",
                               since="now"), "WaitUntil: since"),
            (lambda: Still(timeout=1, entities=("category:boss",)), "Still: entities"),
            (lambda: Snapshot("s", nbt=("Pos",)), "Snapshot: nbt and brain",
             "entities=True"),
            (lambda: Snapshot("s", entities=1), "Snapshot: entities"),
            (lambda: Unchanged("s", entities="yes"), "Unchanged: entities"),
            (lambda: Grow((0, 0, 0), (1, 1, 1), 2,
                          until=((0, 0, 0), "minecraft:nether_wart", {})),
             "Grow: until's props ask no property"),
        ]
        for case in cases:
            make, words = case[0], case[1:]
            with self.subTest(words=words):
                refused(self, make, *words)

    def test_an_entity_type_the_game_lacks_or_never_saves_is_refused_by_the_item_checks(self):
        refused(self, lambda: Spawn("z", (0, 0, 0), '{id:"minecraft:zombi"}'),
                "Spawn: nbt: id", kind=IllegalItem)
        refused(self, lambda: Spawn("p", (0, 0, 0), '{id:"minecraft:player"}'),
                "Spawn: nbt: id", "never saves", kind=IllegalItem)
        refused(self, lambda: Present("minecraft:player", (0, 0, 0), (1, 1, 1), count=0),
                "Present: what", kind=IllegalItem)
        refused(self, lambda: Grow((0, 0, 0), (1, 1, 1), 2,
                                   until=((0, 0, 0), "minecraft:nether_wart",
                                          {"age": "9"})),
                "Grow: until's props", kind=IllegalBlock)

    def test_the_longest_step_is_240000_ticks_on_both_sides(self):
        """``bench.long_step``'s parser twin: 240,000 a step may hold, and
        240,001 refused by the constructor and by the parser alike."""
        self.assertEqual(Wait(100000).ticks, 100000)
        self.assertEqual(Wait(240000).to_json(), ["wait", {"ticks": 240000}])
        refused(self, lambda: Wait(240001), "Wait: ticks", "240000", "240001")
        refused(self, lambda: Step.from_json(["wait", {"ticks": 240001}]),
                "Wait: ticks", "240001")
        for make in (lambda: Still(timeout=240001),
                     lambda: Holds((0, 0, 0), None, 0, within=240001),
                     lambda: Grow((0, 0, 0), (0, 0, 0), 240001),
                     lambda: AwaitClock(0, 240001),
                     lambda: Follow("f", CART_KEY, 1, 240001)):
            with self.subTest(make=make):
                refused(self, make, "240000")


class PlanTests(unittest.TestCase):
    def test_a_plan_keeps_its_fields_and_writes_those_off_their_defaults(self):
        plan = Plan()
        self.assertEqual((plan.environment, plan.dimension, plan.reach, plan.explosive,
                          plan.leaves, plan.trips),
                         ("bench", "minecraft:overworld", 0, False, (), ()))
        self.assertEqual(plan.to_json(), {})
        self.assertFalse(plan)
        given = Plan(environment="night_spawn", dimension="minecraft:the_nether",
                     reach=128, explosive=True,
                     leaves=("category:monster", "#minecraft:raiders"),
                     trips=("fuse_guard", "escaped"))
        self.assertTrue(given)
        self.assertEqual(given.to_json(), {
            "environment": "night_spawn", "dimension": "minecraft:the_nether",
            "reach": 128, "explosive": True,
            "leaves": ["#minecraft:raiders", "category:monster"],
            "trips": ["escaped", "fuse_guard"]})
        self.assertEqual(Plan.from_json(json.loads(json.dumps(given.to_json()))), given)
        self.assertEqual(hash(Plan.from_json(given.to_json())), hash(given))
        self.assertEqual(pickle.loads(pickle.dumps(given)), given)
        self.assertEqual(eval(repr(given), vars(sc)), given)
        self.assertEqual(Plan(leaves=("zombie",)).leaves, ("minecraft:zombie",))
        with self.assertRaises(AttributeError):
            given.reach = 0  # type: ignore[misc]

    def test_every_environment_and_dimension_and_trip_it_takes(self):
        self.assertEqual(sc.ENVIRONMENT_NAMES[0], "bench")
        self.assertEqual(set(sc.ENVIRONMENT_NAMES), {
            "bench", "night_spawn", "noon_spawn", "turning", "ticking", "no_conversion"})
        for environment in sc.ENVIRONMENT_NAMES:
            self.assertEqual(Plan(environment=environment).environment, environment)
        for dimension in sc.DIMENSIONS:
            self.assertEqual(Plan(dimension=dimension).dimension, dimension)
        trips = ("escaped", "fuse_guard", "biome: not loaded", "raid: no village",
                 "left: minecraft:item")
        self.assertEqual(Plan(trips=trips).trips, tuple(sorted(trips)))

    def test_its_refusals_name_its_field(self):
        for make, words in (
                (lambda: Plan(environment="night"), "Plan: environment"),
                (lambda: Plan(dimension="minecraft:the_moon"), "Plan: dimension"),
                (lambda: Plan(reach=193), "Plan: reach"),
                (lambda: Plan(reach=-1), "Plan: reach"),
                (lambda: Plan(reach=True), "Plan: reach"),
                (lambda: Plan(explosive=1), "Plan: explosive"),
                (lambda: Plan(leaves=("*",)), "Plan: leaves"),
                (lambda: Plan(leaves="zombie"), "Plan: leaves is a sequence"),
                (lambda: Plan(leaves=("zombie", "minecraft:zombie")),
                 "Plan: leaves names one entry twice"),
                (lambda: Plan(trips=("escape",)), "Plan: trips"),
                (lambda: Plan(trips=("biome: ",)), "Plan: trips"),
                (lambda: Plan.from_json({"reach": 1, "spawning": True}),
                 "scenario format 5"),
                (lambda: Plan.from_json({"spawning": True}), "not 'spawning'"),
                (lambda: Plan.from_json([]), "a plan is a JSON object")):
            with self.subTest(words=words):
                refused(self, make, words)
        refused(self, lambda: Plan(leaves=("category:boss",)), "mob category")

    def test_a_scenario_carries_its_plan_through_json_turns_and_ports(self):
        plan = Plan(reach=8, leaves=("category:monster",))
        scenario = Scenario("s", [Wake(), Spawn("z", "pen", ZOMBIE),
                                  Present("zombie", "pen", (3, 1, 3), count=1)], plan)
        self.assertEqual(scenario.plan, plan)
        self.assertEqual(scenario.to_json()["plan"],
                         {"reach": 8, "leaves": ["category:monster"]})
        resolved = scenario.resolved({"pen": (1, 1, 1)})
        self.assertEqual(resolved.plan, plan)
        read = Scenario.from_json(json.loads(json.dumps(resolved.to_json())))
        self.assertEqual(read, resolved)
        self.assertEqual(read.digest(), resolved.digest())
        self.assertEqual(pickle.loads(pickle.dumps(resolved)), resolved)
        for quarters in range(4):
            for mirrored in (False, True):
                turned = resolved.mapped(sc._turn_cell((0, 0, 0), (4, 2, 4), mirrored,
                                                       quarters),
                                         sc._turn_props(mirrored, quarters))
                self.assertIs(turned.plan, plan)
        plain = Scenario("s", [Wake()])
        self.assertNotIn("plan", plain.to_json())
        self.assertEqual(plain.plan, Plan())
        self.assertEqual(Scenario("s", [Wake()], Plan()), plain)
        self.assertNotEqual(Scenario("s", [Wake()], Plan(reach=1)), plain)
        refused(self, lambda: Scenario("s", [Wake()], {"reach": 1}), "plan is a Plan",
                kind=TypeError)
        refused(self, lambda: Scenario.from_json({"name": "s", "steps": [["wake", {}]],
                                                  "extra": 1}), "'plan' where it has one")


class FollowExpectTests(unittest.TestCase):
    """``Follow(expect=)``: the brain and flag bits a follow records,
    judged where it is given and left out of the step's JSON where not."""

    WATCH = dict(brain=("minecraft:nearest_hostile",), flags=("panic",))

    def follow(self, key="spawned:villager", **given):
        return Follow("watch", key, 5, 100, **{**self.WATCH, **given})

    def test_no_expect_leaves_the_step_as_it_was(self):
        plain = self.follow()
        self.assertIsNone(plain.expect)
        self.assertNotIn("expect", plain.to_json()[1])
        self.assertEqual(plain.to_json(), ["follow", {
            "brain": ["minecraft:nearest_hostile"], "every": 5, "flags": ["panic"],
            "key": "spawned:villager", "name": "watch", "ticks": 100}])
        self.assertEqual(self.follow(expect=None), plain)

    def test_expect_is_held_in_canonical_order_and_moves_the_digest(self):
        one = self.follow(expect={"panic": True, "minecraft:nearest_hostile": True})
        two = self.follow(expect={"minecraft:nearest_hostile": True, "panic": True})
        self.assertEqual(one, two)
        self.assertEqual(hash(one), hash(two))
        self.assertEqual(one.expect, {"minecraft:nearest_hostile": True, "panic": True})
        given = one.expect
        given["panic"] = False
        self.assertTrue(one.expect["panic"])
        plain = Scenario("s", [Wake(), Spawn("villager", (1, 1, 1), '{id:"villager"}'),
                               self.follow()])
        judged = Scenario("s", [Wake(), Spawn("villager", (1, 1, 1), '{id:"villager"}'),
                                one])
        self.assertNotEqual(plain.digest(), judged.digest())
        self.assertNotEqual(one, self.follow(expect={"panic": False}))
        self.assertNotEqual(one, self.follow())

    def test_a_follow_need_not_judge_every_bit_it_records(self):
        only = self.follow(expect={"panic": True})
        self.assertEqual(only.expect, {"panic": True})
        self.assertEqual(Step.from_json(json.loads(json.dumps(only.to_json()))), only)

    def test_turns_and_mirrors_carry_expect(self):
        placed = "placed:1,0,1:minecraft:villager"
        step = self.follow(key=placed, expect={"panic": False})
        scenario = Scenario("s", [Wake(), step])
        for quarters in range(4):
            for mirrored in (False, True):
                with self.subTest(quarters=quarters, mirrored=mirrored):
                    turned = scenario.mapped(
                        sc._turn_cell((0, 0, 0), (4, 2, 4), mirrored, quarters),
                        sc._turn_props(mirrored, quarters))
                    follow = turned.steps[-1]
                    self.assertEqual(follow.expect, {"panic": False})
                    self.assertEqual(follow.brain, step.brain)
                    self.assertEqual(follow.flags, step.flags)

    def test_a_stored_expect_is_read_back_and_refused_as_the_constructor_refuses(self):
        data = ["follow", {"every": 5, "expect": {"sleeping": True}, "flags": ["panic"],
                           "key": "spawned:villager", "name": "watch", "ticks": 100}]
        refused(self, lambda: Step.from_json(data), "Follow: expect names 'sleeping'",
                "records panic")


class BiomeExpectTests(unittest.TestCase):
    """``Biome(expect=)``: what a fill's event counts as ``set``, judged
    where it is given and left out of the step's JSON where not --
    ``bench.biome_box``'s second fill, of the biome its box holds, expects
    ``{"set": 0}``, and its twin's ``{"set": {"at_least": 1}}``."""

    BOX = ((0, 0, 0), (3, 2, 3))

    def test_no_expect_leaves_the_step_as_it_was(self):
        plain = Biome("minecraft:plains", *self.BOX)
        self.assertIsNone(plain.expect)
        self.assertEqual(plain.to_json(), ["biome", {
            "biome": "minecraft:plains", "from": [0, 0, 0], "to": [3, 2, 3]}])
        self.assertEqual(Biome("minecraft:plains", *self.BOX, expect=None), plain)
        self.assertTrue(plain.holds(0))
        self.assertTrue(plain.holds(4096))

    def test_a_count_holds_only_itself(self):
        none = Biome("minecraft:plains", *self.BOX, expect={"set": 0})
        self.assertEqual(none.expect, {"set": 0})
        self.assertTrue(none.holds(0))
        self.assertFalse(none.holds(1))
        some = Biome("minecraft:plains", *self.BOX, expect={"set": 12})
        self.assertTrue(some.holds(12))
        self.assertFalse(some.holds(11))
        self.assertFalse(some.holds(13))

    def test_a_range_holds_within_its_bounds(self):
        twin = Biome("minecraft:plains", *self.BOX, expect={"set": {"at_least": 1}})
        self.assertFalse(twin.holds(0))
        self.assertTrue(twin.holds(1))
        self.assertTrue(twin.holds(2 ** 31 - 1))
        most = Biome("minecraft:plains", *self.BOX, expect={"set": {"at_most": 4}})
        self.assertTrue(most.holds(0))
        self.assertTrue(most.holds(4))
        self.assertFalse(most.holds(5))
        both = Biome("minecraft:plains", *self.BOX,
                     expect={"set": {"at_most": 8, "at_least": 2}})
        self.assertEqual(both.expect, {"set": {"at_least": 2, "at_most": 8}})
        self.assertEqual([both.holds(n) for n in (1, 2, 8, 9)], [False, True, True, False])

    def test_holds_refuses_what_is_no_count(self):
        step = Biome("minecraft:plains", expect={"set": 0})
        for found in (-1, True, 1.0, "0", None):
            with self.subTest(found=found):
                refused(self, lambda: step.holds(found), "Biome: a fill sets")

    def test_expect_moves_the_digest_and_the_equality(self):
        plain = Scenario("s", [Biome("minecraft:plains", *self.BOX), Wake()])
        judged = Scenario("s", [Biome("minecraft:plains", *self.BOX, expect={"set": 0}),
                                Wake()])
        twin = Scenario("s", [Biome("minecraft:plains", *self.BOX,
                                    expect={"set": {"at_least": 1}}), Wake()])
        self.assertEqual(len({plain.digest(), judged.digest(), twin.digest()}), 3)
        self.assertNotEqual(plain.steps[0], judged.steps[0])
        self.assertEqual(hash(judged.steps[0]),
                         hash(Biome("minecraft:plains", *self.BOX, expect={"set": 0})))
        given = judged.steps[0].expect
        given["set"] = 5
        self.assertEqual(judged.steps[0].expect, {"set": 0})

    def test_turns_and_mirrors_carry_expect(self):
        for step in (Biome("minecraft:plains", *self.BOX, expect={"set": 0}),
                     Biome("minecraft:plains", expect={"set": {"at_least": 1}})):
            scenario = Scenario("s", [step, Wake()])
            for quarters in range(4):
                for mirrored in (False, True):
                    with self.subTest(step=step, quarters=quarters, mirrored=mirrored):
                        turned = scenario.mapped(
                            sc._turn_cell((0, 0, 0), (4, 2, 4), mirrored, quarters),
                            sc._turn_props(mirrored, quarters))
                        self.assertEqual(turned.steps[0].expect, step.expect)
                        self.assertEqual(turned.steps[0].biome, step.biome)

    def test_a_stored_expect_is_read_back_and_refused_as_the_constructor_refuses(self):
        step = Biome("minecraft:plains", *self.BOX, expect={"set": {"at_least": 1}})
        self.assertEqual(Step.from_json(json.loads(json.dumps(step.to_json()))), step)
        data = ["biome", {"biome": "minecraft:plains", "expect": {"set": -2}}]
        refused(self, lambda: Step.from_json(data), "Biome: expect: set")
        data = ["biome", {"biome": "minecraft:plains", "expect": {"biome": "x"}}]
        refused(self, lambda: Step.from_json(data), "Biome: expect asks set")


class DigestTests(unittest.TestCase):
    """No committed digest moves: a scenario with the default plan digests
    as it did, and a plan off its defaults is appended after the steps."""

    def test_the_committed_scenarios_digest_as_the_fixtures_hold(self):
        scenarios = committed_scenarios()
        for (name, rule, scenario_name), digest in COMMITTED.items():
            with self.subTest(fixture=name, rule=rule):
                scenario = scenarios[(name, rule, scenario_name)]
                self.assertEqual(scenario.name, scenario_name)
                self.assertEqual(scenario.plan, Plan())
                self.assertNotIn("plan", scenario.to_json())
                self.assertEqual(scenario.digest(), digest)
                recorded = {record["scenario"] for record in shipped(name)["cases"]
                            if record["rule"] == rule
                            and record["scenario_name"] == scenario_name}
                self.assertEqual(recorded, {digest})

    def test_a_committed_scenarios_json_is_what_it_was(self):
        """The JSON the steps write is what the digest is taken of: written
        again through format 5's reader and writer, each committed scenario
        comes back step for step and digest for digest."""
        for key, scenario in committed_scenarios().items():
            with self.subTest(key=key):
                data = json.loads(json.dumps(scenario.to_json()))
                self.assertEqual(set(data), {"name", "steps"})
                read = Scenario.from_json(data)
                self.assertEqual([step.to_json() for step in read.steps], data["steps"])
                self.assertEqual(read.digest(), COMMITTED[key])

    def test_a_default_plan_digests_as_none_and_another_appends_its_fields(self):
        steps = [Wake(), Wait(5)]
        bare = Scenario("s", steps)
        text = json.dumps({"steps": [step.to_json() for step in steps]},
                          sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        header = b"heaton-voxel scenario 1\n"
        self.assertEqual(bare.digest(),
                         hashlib.sha256(header + text.encode("ascii")).hexdigest())
        self.assertEqual(Scenario("t", steps, Plan()).digest(), bare.digest())
        plan = Plan(environment="ticking", reach=3)
        planned = Scenario("s", steps, plan)
        plan_text = json.dumps(plan.to_json(), sort_keys=True, separators=(",", ":"),
                               ensure_ascii=True)
        self.assertEqual(planned.digest(), hashlib.sha256(
            header + (text + "\nplan " + plan_text).encode("ascii")).hexdigest())
        self.assertNotEqual(planned.digest(), bare.digest())
        self.assertNotEqual(planned.digest(),
                            Scenario("s", steps, Plan(environment="ticking")).digest())

    def test_a_case_holds_no_plan_of_its_own(self):
        plan = Plan(reach=2)
        scenario = Scenario("s", [Wake(), Spawn("z", (5, 1, 0), ZOMBIE)], plan)
        cases = sc.compile_cases("plan.case", "bench", platform(), [scenario],
                                 frames=FRAMES[:2])
        for case in cases:
            with self.subTest(frame=(case.facing, case.mirrored)):
                self.assertIs(case.plan, case.scenario.plan)
                self.assertEqual(case.plan, plan)
                self.assertEqual(case.local.plan, plan)
        case = cases[0]
        fields = dict(rule=case.rule, family=case.family, facing=case.facing,
                      mirrored=case.mirrored, pin=case.pin, layout=case.layout,
                      placed=case.placed, local=case.local, scenario=case.scenario,
                      expect=case.expect)
        self.assertEqual(sc.Case(**fields), case)
        other = Scenario(case.scenario.name, case.scenario.steps, Plan(reach=3))
        refused(self, lambda: sc.Case(**{**fields, "scenario": other}),
                "has another plan than its scenario")
        entity = Scenario("e", [Wake(), Holds(None, None, 0, entity=CART_KEY)])
        self.assertEqual(len(sc.compile_cases("plan.entity", "bench", platform(),
                                              [entity], frames=FRAMES[:1])), 1)
        self.assertEqual(sc.Case.__slots__, (
            "_rule", "_family", "_facing", "_mirrored", "_pin", "_layout", "_placed",
            "_local", "_scenario", "_expect", "_positional", "_reference", "_size"))


class DerivedTests(unittest.TestCase):
    """``entities``, ``clock`` and ``players``, derived and never stated."""

    ENTITY_STEPS = (
        Spawn("z", (0, 1, 0), ZOMBIE),
        Present("zombie", (0, 0, 0), (1, 1, 1), count=0),
        Present("zombie", (0, 0, 0), (1, 1, 1), count=0, within=10),
        Entities("e", "zombie", (0, 0, 0), (1, 1, 1)),
        Follow("f", CART_KEY, 1, 10),
        Discard("zombie", (0, 0, 0), (1, 1, 1)),
        Hurt("zombie", (0, 0, 0), (1, 1, 1), 1, by="generic"),
        Snapshot("ents", entities=True),
        Still(timeout=5, entities=("minecraft:minecart",)),
        Holds(None, None, 0, entity=CART_KEY),
        Holds(None, None, 0, entity=CART_KEY, within=5),
    )

    def test_each_entity_step_derives_entities(self):
        for step in self.ENTITY_STEPS:
            with self.subTest(step=step):
                scenario = Scenario("s", [Wake(), step])
                self.assertTrue(scenario.entities)
                self.assertTrue(any(
                    op in sc.ENTITY_OPS and (not sc.ENTITY_OPS[op]
                                             or sc.ENTITY_OPS[op] & keywords)
                    for op, keywords in step._ops()))
                self.assertEqual(scenario.plan_record(), {"entities": True})

    def test_a_stand_and_the_player_steps_derive_entities(self):
        """``player`` and ``use_item`` are refused by the driver without
        the field, so a Stand and a UseItem derive it, and a Ride and a
        Raid too."""
        self.assertTrue(Scenario("s", [Stand((0, 1, 0)), Wake()]).entities)
        for step in (UseItem((0, 0, 0), "minecraft:water_bucket"), Ride(CART_KEY),
                     Raid((0, 1, 0)), Hurt("zombie", (0, 0, 0), (1, 1, 1), 1)):
            with self.subTest(step=step):
                self.assertTrue(stood(step).entities)
                ops = {op for op, _ in step._ops()}
                self.assertLessEqual(ops, set(sc.ENTITY_OPS))
        unchanged = Scenario("s", [Snapshot("a", entities=True), Wake(),
                                   Unchanged("a", entities=True)])
        self.assertTrue(unchanged.entities)

    def test_an_explosive_plan_derives_entities(self):
        self.assertFalse(Scenario("s", [Wake()]).entities)
        explosive = Scenario("s", [Wake()], Plan(explosive=True))
        self.assertTrue(explosive.entities)
        self.assertEqual(explosive.plan_record(), {"explosive": True, "entities": True})

    def test_no_other_step_derives_entities(self):
        quiet = [SetTime(1000), Biome("minecraft:plains"), Wake(),
                 Snapshot("rest"), Place((0, 1, 0), "minecraft:redstone_block"),
                 Structure("minecraft:fortress", (0, 0, 0), (1, 1, 1)),
                 AwaitClock(2000, 1000), Read("w", (0, 0, 0), fluid=True),
                 Read("b", (0, 0, 0), biome=True), Read("m", (0, 0, 0), mobs="monster"),
                 Read("r", (0, 0, 0), raid=True),
                 Holds((0, 0, 0), None, at_least=1), Lying((0, 0, 0), (1, 1, 1), None, 0),
                 Still(timeout=5), Unchanged("rest", block_entities=True),
                 Sample([(0, 0, 0)], every=1, ticks=2, name="smp"),
                 Grow((0, 0, 0), (1, 1, 1), 2)]
        scenario = Scenario("s", quiet)
        self.assertFalse(scenario.entities)
        self.assertEqual(scenario.players, 0)
        self.assertTrue(scenario.clock)
        self.assertEqual(scenario.plan_record(), {"clock": True})
        self.assertIsNone(Scenario("s", [Wake()]).plan_record())

    def test_clock_and_players(self):
        self.assertTrue(Scenario("s", [SetTime(12000), Wake()],
                                 Plan(environment="turning")).clock)
        self.assertFalse(Scenario("s", [SetTime(12000), Wake()]).clock)
        scenario = Scenario("s", [SetTime(12000), Stand((0, 1, 0)), Wake(),
                                  AwaitClock(18000, 6000, name="dusk")])
        self.assertTrue(scenario.clock)
        self.assertEqual(scenario.players, 1)
        self.assertEqual(scenario.plan_record(),
                         {"entities": True, "clock": True, "players": 1})


class ScenarioRuleTests(unittest.TestCase):
    """What a scenario refuses of format 5's steps, whatever its family."""

    def test_a_player_step_with_no_stand_is_refused(self):
        for step in (Effect("minecraft:speed", 100), Read("me", player=True),
                     UseItem((0, 0, 0), "minecraft:water_bucket"), Ride(CART_KEY),
                     Raid((0, 0, 0)), Hurt("zombie", (0, 0, 0), (1, 1, 1), 1)):
            with self.subTest(step=step):
                refused(self, lambda: Scenario("s", [Wake(), step]),
                        "acts through the copy's player", "no Stand before it")
                refused(self, lambda: Scenario("s", [Wake(), step, Stand((0, 1, 0))]),
                        "no Stand before it")
                self.assertEqual(stood(step).players, 1)
        # A fall or nothing hurts with no player.
        Scenario("s", [Wake(), Hurt("zombie", (0, 0, 0), (1, 1, 1), 1, by="fall")])

    def test_the_clock_is_the_overworlds_alone(self):
        # The driver's op time refuses any level but the overworld (D12).
        nether = Plan(dimension="minecraft:the_nether")
        for plan in (nether, Plan(dimension="minecraft:the_end")):
            with self.subTest(dimension=plan.dimension):
                refused(self, lambda: Scenario("s", [SetTime(1), Wake()], plan),
                        "sets the clock", "the overworld's clock alone")
                refused(self, lambda: Scenario("s", [Wake(), AwaitClock(18000, 100)],
                                               plan),
                        "reads the clock", "could never run")
        refused(self, lambda: Scenario(
            "s", [Wake()], Plan(environment="turning", dimension="minecraft:the_nether")),
                "its environment turns it", "could never run")
        Scenario("s", [Wake()], nether)
        Scenario("s", [SetTime(1), Wake(), AwaitClock(18000, 100)])

    def test_one_player_a_copy(self):
        refused(self, lambda: Scenario("s", [Stand((0, 1, 0)), Stand((1, 1, 0)), Wake()]),
                "stands a second player")

    def test_a_spawn_name_keys_once_and_a_spawned_key_names_an_earlier_spawn(self):
        refused(self, lambda: Scenario("s", [Wake(), Spawn("z", (0, 1, 0), ZOMBIE),
                                             Spawn("z", (1, 1, 0), ZOMBIE)]),
                "spawns twice under the name 'z'")
        refused(self, lambda: Scenario("s", [Wake(), Follow("f", "spawned:z", 1, 10),
                                             Spawn("z", (0, 1, 0), ZOMBIE)]),
                "names the key 'spawned:z'", "no Spawn before it")
        refused(self, lambda: Scenario("s", [Wake(), Spawn("z", (0, 1, 0), ZOMBIE),
                                             Follow("f", "spawned:z:1", 1, 10)]),
                "makes one, keyed spawned:z")
        refused(self, lambda: Scenario("s", [
            Wake(), Spawn("z", (0, 1, 0), ZOMBIE, count=2),
            Present("zombie", (0, 0, 0), (1, 1, 1), {"key": "spawned:z:3"}, count=1)]),
            "makes 2, keyed spawned:z:1 to spawned:z:2")
        refused(self, lambda: Scenario("s", [
            Wake(), Spawn("z", (0, 1, 0), ZOMBIE, count=2),
            Holds(None, None, 0, entity="spawned:z")]), "makes 2")
        Scenario("s", [Wake(), Spawn("z", (0, 1, 0), ZOMBIE, count=2),
                       Follow("f", "spawned:z:2", 1, 10),
                       Present("*", (0, 0, 0), (1, 1, 1),
                               {"key": "used:0,1,0:minecraft:boat#2@40"}, count=1)])
        self.assertEqual(Spawn("z", (0, 0, 0), ZOMBIE, count=3).spawned_keys(),
                         ("spawned:z:1", "spawned:z:2", "spawned:z:3"))

    def test_an_explosive_needs_an_explosive_plan(self):
        creeper = Spawn("c", (0, 1, 0), '{id:"creeper"}')
        rider = Spawn("p", (0, 1, 0),
                      '{id:"minecraft:pig",Passengers:[{id:"minecraft:tnt",fuse:80s}]}')
        tnt = Place((0, 1, 0), "minecraft:tnt")
        charge = UseItem((0, 1, 0), "minecraft:fire_charge")
        for step, found in ((creeper, "minecraft:creeper"), (rider, "minecraft:tnt"),
                            (tnt, "minecraft:tnt"), (charge, "minecraft:fire_charge")):
            with self.subTest(step=step):
                refused(self, lambda: stood(step), f"makes an explosive, {found}",
                        "Plan(explosive=True)")
                self.assertTrue(stood(step, plan=Plan(explosive=True)).plan.explosive)
        self.assertEqual(rider.riders(), ("minecraft:pig", "minecraft:tnt"))
        bare = Spawn("p", (0, 1, 0), '{id:"pig",Passengers:[{id:"cow"},'
                     '{id:":creeper",Passengers:[{id:"tnt_minecart"}]}]}')
        refused(self, lambda: stood(bare), "makes an explosive, minecraft:creeper",
                "Plan(explosive=True)")
        stood(Spawn("p", (0, 1, 0), '{id:"pig",Passengers:[{id:"cow"}]}'))
        stood(Place((0, 1, 0), "minecraft:redstone_block"),
              UseItem((0, 1, 0), "minecraft:water_bucket"))

    def test_a_put_or_a_drop_of_an_explosive_item_needs_an_explosive_plan(self):
        # A dispenser makes an explosive of each item, and a hopper may carry
        # a put or a dropped one into a dispenser, which no step names: the
        # driver's fuse sweep runs only under an explosive plan.
        explosive = Plan(explosive=True)
        for item in sorted(sc.EXPLOSIVES["items"]):
            for step, verb in ((sc.Put((0, 1, 0), item), "puts"),
                               (sc.Drop((0, 1, 0), item), "drops")):
                with self.subTest(step=step):
                    refused(self, lambda: Scenario("s", [Wake(), step]),
                            "step 1", f"{verb} an explosive item, {item}",
                            "which a dispenser makes an explosive",
                            "Plan(explosive=True)")
                    self.assertTrue(Scenario("s", [Wake(), step], explosive).entities)
                    # The parser's twin: the same scenario read back from its
                    # JSON with its plan left out.
                    text = Scenario("s", [Wake(), step], explosive).to_json()
                    self.assertEqual(text["plan"], {"explosive": True})
                    Scenario.from_json(text)
                    refused(self, lambda: Scenario.from_json(
                        {"name": "s", "steps": text["steps"]}),
                        f"{verb} an explosive item, {item}")
        # A bare name is minecraft's, as the item checks give it back.
        refused(self, lambda: Scenario("s", [Wake(), sc.Put((0, 1, 0), "tnt", 64)]),
                "puts an explosive item, minecraft:tnt")
        Scenario("s", [Wake(), sc.Put((0, 1, 0), "minecraft:iron_ingot", 64),
                       sc.Drop((0, 1, 0), "minecraft:firework_rocket"),
                       sc.Drop((0, 1, 0), "minecraft:minecart")])

    def test_a_spawn_writes_every_id_whole_its_riders_at_any_depth(self):
        # The driver refuses an explosive by its whole id, so a bare one
        # in a rider's tag would reach the game unguarded.
        step = Spawn("p", (0, 1, 0), '{id:"pig",Passengers:[{id:"cow"},'
                     '{id:":zombie",Passengers:[{id:"chicken"}]}]}')
        whole = ("minecraft:pig", "minecraft:cow", "minecraft:zombie",
                 "minecraft:chicken")
        self.assertEqual(step.riders(), whole)
        self.assertNotIn('id:"cow"', step.nbt)
        self.assertNotIn('id:":zombie"', step.nbt)
        self.assertIn('id:"minecraft:chicken"', step.nbt)
        self.assertEqual(step.to_json()[1]["nbt"], step.nbt)
        read = Step.from_json(["spawn", {"name": "p", "at": [0, 1, 0],
                                         "nbt": '{id:"pig",Passengers:[{id:"tnt"}]}'}])
        self.assertEqual(read.riders(), ("minecraft:pig", "minecraft:tnt"))
        self.assertIn('id:"minecraft:tnt"', read.to_json()[1]["nbt"])
        for bad, words in (('{id:"pig",Passengers:[{fuse:80s}]}', "Passengers[0] names no id"),
                           ('{id:"pig",Passengers:1b}', "Passengers is a list"),
                           ('{id:"pig",Passengers:[1b]}', "Passengers is a list"),
                           ('{id:"pig",Passengers:[{id:"category:monster"}]}',
                            "Passengers[0]: id is an entity type"),
                           ('{id:"pig",Passengers:[{id:"cow",Passengers:[{id:"tntt"}]}]}',
                            "Passengers[0]: Passengers[0]: id")):
            with self.subTest(nbt=bad):
                refused(self, lambda: Spawn("p", (0, 1, 0), bad), words)

    def test_a_scenario_that_reads_the_clock_sets_it_as_its_step_zero(self):
        refused(self, lambda: Scenario("s", [Wake(), AwaitClock(18000, 6000)]),
                "an AwaitClock awaits it", "does not set it as its step 0")
        refused(self, lambda: Scenario("s", [Wake(), SetTime(12000), AwaitClock(18000, 6000)]),
                "does not set it as its step 0")
        refused(self, lambda: Scenario("s", [Wake()], Plan(environment="turning")),
                "its environment turns it")
        self.assertTrue(Scenario("s", [SetTime(12000), Wake(), AwaitClock(30000, 18000)])
                        .clock)

    def test_an_entity_comparison_needs_a_snapshot_of_entities(self):
        refused(self, lambda: Scenario("s", [Snapshot("a"), Wake(),
                                             Unchanged("a", entities=True)]),
                "compares the entities with the snapshot 'a', which took none")

    def test_leaves_and_trips_need_entities(self):
        for plan in (Plan(leaves=("category:monster",)), Plan(trips=("escaped",))):
            with self.subTest(plan=plan):
                refused(self, lambda: Scenario("s", [Wake()], plan),
                        "holds no entity step")
                self.assertTrue(Scenario("s", [Wake(), Entities("e", "*", (0, 0, 0),
                                                                (1, 1, 1))], plan).entities)

    def test_follow_shares_samples_names_and_reads_share_observations(self):
        refused(self, lambda: Scenario("s", [
            Wake(), Sample([(0, 0, 0)], every=1, ticks=2, name="trail"),
            Follow("trail", CART_KEY, 1, 2)]), "two samples named 'trail'")
        refused(self, lambda: Scenario("s", [
            Wake(), Expect((0, 0, 0), {"lit": "true"}, name="x"),
            Read("x", (0, 0, 0), fluid=True)]), "two observations 'x'")
        refused(self, lambda: Scenario("s", [
            Wake(), Present("zombie", (0, 0, 0), (1, 1, 1), count=0, name="x"),
            Entities("x", "zombie", (0, 0, 0), (1, 1, 1))]), "two observations 'x'")


class AtRestTests(unittest.TestCase):
    """``_at_rest_rule`` over format 5's steps, in a family not the
    bench's."""

    def test_the_stage_is_set_before_the_wake_and_only_there(self):
        setup = [SetTime(13000), Stand((0, 1, 0)), Biome("minecraft:plains"),
                 Structure("minecraft:fortress", (0, 0, 0), (1, 1, 1))]
        sc._at_rest_rule("parts", "pass", Scenario("s", setup + [Wake()]), "case r")
        for step in setup[1:]:
            with self.subTest(step=step):
                refused(self, lambda: sc._at_rest_rule(
                    "parts", "pass", Scenario("s", [Wake(), step]), "case r"),
                    "sets the stage after the machine is awake")
                sc._at_rest_rule("bench", "varies", Scenario("s", [Wake(), step]),
                                 "case r")
        refused(self, lambda: sc._at_rest_rule(
            "parts", "pass", Scenario("s", [Stand((0, 1, 0)), SetTime(1), Wake()]),
            "case r"), "sets the clock after the scenario has begun")

    def test_the_new_stimuli_need_the_wake_before_them(self):
        for step in (Spawn("z", (0, 1, 0), ZOMBIE), Discard("*", (0, 0, 0), (1, 1, 1)),
                     Place((0, 1, 0), "minecraft:redstone_block"),
                     Effect("minecraft:speed", 10)):
            with self.subTest(step=step):
                scenario = Scenario("s", [Stand((0, 1, 0)), step, Wake()])
                refused(self, lambda: sc._at_rest_rule("parts", "pass", scenario,
                                                       "case r"),
                        "is a stimulus before a Wake(changes=0)")
                sc._at_rest_rule("parts", "pass",
                                 Scenario("s", [Stand((0, 1, 0)), Wake(), step]),
                                 "case r")


class ReachTests(unittest.TestCase):
    """A format 5 step's cells within its plan's reach, an old step's
    within the margin; ``bench.discard_reach``'s parser twin."""

    SIZE = (4, 2, 4)

    def compiled(self, steps, reach):
        return sc.compile_cases("reach.case", "bench", platform(),
                                [Scenario("s", steps, Plan(reach=reach))],
                                frames=FRAMES[:1])

    def test_a_discard_past_the_reach_is_refused_on_either_side(self):
        within = [Wake(), Discard("minecraft:minecart", (-9, -5, -9), (12, 10, 12))]
        self.assertEqual(len(self.compiled(within, 8)), 1)
        for low, high in (((-10, 0, 0), (1, 1, 1)), ((0, 0, 0), (12, 1, 13)),
                          ((0, -6, 0), (1, 1, 1)), ((0, 0, 0), (1, 11, 1))):
            with self.subTest(box=(low, high)):
                refused(self, lambda: self.compiled([Wake(), Discard("*", low, high)], 8),
                        "step 1 (Discard)", "past the plan's reach", "8 round")

    def test_down_the_reach_is_four_at_most(self):
        self.compiled([Wake(), Spawn("z", (0, -5, 0), ZOMBIE)], 8)
        refused(self, lambda: self.compiled([Wake(), Spawn("z", (0, -6, 0), ZOMBIE)], 8),
                "past the plan's reach", "4 down")
        refused(self, lambda: self.compiled([Wake(), Spawn("z", (0, -3, 0), ZOMBIE)], 1),
                "past the plan's reach")

    def test_a_biome_past_the_reach_is_refused(self):
        self.compiled([Biome("minecraft:plains", (-3, -3, -3), (6, 4, 6)), Wake()], 2)
        refused(self, lambda: self.compiled(
            [Biome("minecraft:plains", (-4, 0, 0), (5, 1, 5)), Wake()], 2),
            "step 0 (Biome)", "past the plan's reach")

    def test_an_old_step_keeps_to_the_margin_whatever_the_reach(self):
        refused(self, lambda: self.compiled(
            [Wake(), Expect((6, 0, 0), {"lit": "true"})], 8),
            "lies outside the layout's 4x2x4 box and the margin of one cell")
        refused(self, lambda: self.compiled(
            [Wake(), Spawn("z", (5, 1, 0), ZOMBIE)], 0), "past the plan's reach")
        self.compiled([Wake(), Spawn("z", (4, 1, 0), ZOMBIE)], 0)


class LayoutExplosiveTests(unittest.TestCase):
    """An explosive item held in a layout's block entities or entities
    (``scenario.layout_explosives``): a case holding one is planned
    explosive, since neither the driver's ``checkTemplate`` nor its fuse
    sweep looks inside a container."""

    DISPENSER = "minecraft:dispenser[facing=north,triggered=false]"

    def layout(self, held=None, *, entities=()) -> Schematic:
        from heaton_voxel.craft.contents import Contents
        layout = platform()
        if held is not None:
            layout.set_block(1, 1, 1, BlockState.parse(self.DISPENSER))
            layout.block_entities[(1, 1, 1)] = Contents.dispenser(held).nbt(DV)
        for occupant, cell in entities:
            layout.entities.append(occupant.nbt(DV, cell=cell))
        return layout

    def compiled(self, layout, plan=None, frames=FRAMES[:2]):
        return sc.compile_cases("explosive.case", "bench", layout,
                                [Scenario("s", [Wake()], plan)], frames=frames)

    def test_a_dispenser_holding_tnt_needs_an_explosive_plan(self):
        from heaton_voxel.craft.contents import Stack
        layout = self.layout([Stack("tnt", 64)])
        self.assertEqual(sc.layout_explosives(layout),
                         ["minecraft:tnt in the block entity at (1, 1, 1)"])
        refused(self, lambda: self.compiled(layout), "case explosive.case",
                "holds an explosive item, minecraft:tnt in the block entity at",
                "which a dispenser makes an explosive", "Plan(explosive=True)")
        cases = self.compiled(layout, Plan(explosive=True), frames=FRAMES)
        self.assertEqual(len(cases), len(FRAMES))
        for case in cases:
            with self.subTest(frame=(case.facing, case.mirrored)):
                self.assertEqual(len(sc.layout_explosives(case.layout)), 1)

    def test_every_explosive_item_is_found_and_nothing_else(self):
        from heaton_voxel.craft.contents import Stack
        for item in sorted(sc.EXPLOSIVES["items"]):
            with self.subTest(item=item):
                held = [Stack("iron_ingot", 3), None, Stack(item)]
                self.assertEqual(sc.layout_explosives(self.layout(held)),
                                 [f"{item} in the block entity at (1, 1, 1)"])
        quiet = self.layout([Stack("firework_rocket", 16), Stack("minecart")])
        self.assertEqual(sc.layout_explosives(quiet), [])
        self.assertEqual(sc.layout_explosives(platform()), [])
        self.assertEqual(len(self.compiled(quiet)), 2)

    def test_an_entity_holding_an_explosive_item_is_found(self):
        from heaton_voxel.craft.contents import Occupant, Stack
        frame = Occupant.item_frame(Stack("tnt_minecart"), on="north")
        cart = Occupant.minecart("chest", [Stack("iron_ingot"),
                                           Stack("creeper_spawn_egg", 2)])
        layout = self.layout(entities=((frame, (1, 1, 1)), (cart, (2, 1, 2))))
        self.assertEqual(sc.layout_explosives(layout), [
            "minecraft:tnt_minecart in entity 0, at (1, 1, 1)",
            "minecraft:creeper_spawn_egg in entity 1, at (2, 1, 2)"])
        refused(self, lambda: self.compiled(layout),
                "minecraft:tnt_minecart in entity 0", "creeper_spawn_egg in entity 1",
                "Plan(explosive=True)")
        self.compiled(layout, Plan(explosive=True))

    def test_a_case_made_whole_is_refused_the_same(self):
        from heaton_voxel.craft.contents import Stack
        case = self.compiled(self.layout([Stack("tnt")]), Plan(explosive=True))[0]
        bare = Scenario(case.scenario.name, case.scenario.steps)
        fields = dict(rule=case.rule, family=case.family, facing=case.facing,
                      mirrored=case.mirrored, pin=case.pin, layout=case.layout,
                      placed=case.placed, local=bare, scenario=bare,
                      expect=case.expect)
        refused(self, lambda: sc.Case(**fields), "case explosive.case",
                "holds an explosive item, minecraft:tnt")
        refused(self, lambda: sc.layout_explosives("not a layout"), kind=TypeError)


class TurnTests(unittest.TestCase):
    """A turn or a mirror carries the plan untouched and turns every cell,
    key, face and state a format 5 step names."""

    def scenario(self) -> Scenario:
        return Scenario("t", [
            Stand((0, 1, 0)), Wake(),
            Spawn("z", (1, 1, 0), ZOMBIE),
            Present("zombie", (0, 1, 0), (3, 1, 0), {"key": "placed:3,1,1:minecraft:minecart"},
                    count=1),
            UseItem((2, 1, 0), "minecraft:water_bucket", face="east"),
            Place((1, 1, 1), "minecraft:observer[facing=east]"),
            Ride("placed:3,1,1:minecraft:minecart"),
            Grow((0, 0, 0), (3, 1, 3), 40,
                 until=((2, 1, 2), "minecraft:observer", {"facing": "east"}))],
            Plan(reach=2))

    def test_each_frame_turns_its_cells_keys_faces_and_states(self):
        layout = platform()
        cases = sc.compile_cases("turn.case", "bench", layout, [self.scenario()])
        self.assertEqual(len(cases), 8)
        facings = {}
        for case in cases:
            with self.subTest(frame=(case.facing, case.mirrored)):
                steps = case.scenario.steps
                self.assertEqual(case.scenario.plan, Plan(reach=2))
                spawn, present, use, place, ride, grow = steps[2:]
                key_cell = tuple(int(v) for v in
                                 ride.key.split(":")[1].split(","))
                self.assertEqual(present.where["key"], ride.key)
                facings[(case.facing, case.mirrored)] = (
                    use.face, BlockState.parse(place.state).properties["facing"],
                    grow.until[2]["facing"], key_cell, spawn.at)
                self.assertEqual(use.face,
                                 BlockState.parse(place.state).properties["facing"])
                self.assertEqual(use.face, grow.until[2]["facing"])
        self.assertEqual(facings[("south", False)][:3], ("east", "east", "east"))
        self.assertEqual(facings[("south", False)][3:], ((3, 1, 1), (1, 1, 0)))
        self.assertEqual(facings[("south", True)][0], "west")
        self.assertEqual(facings[("west", False)][0], "south")
        self.assertEqual(len({value[0] for value in facings.values()}), 4)
        self.assertEqual(len({value[3] for value in facings.values()}), 8)

    def test_a_turned_scenario_turns_back(self):
        scenario = self.scenario()
        turned = scenario
        for _ in range(4):
            turned = turned.mapped(sc._turn_cell((0, 0, 0), (4, 2, 4), False, 1),
                                   sc._turn_props(False, 1))
        self.assertEqual(turned, scenario)
        mirrored = scenario.mapped(sc._turn_cell((0, 0, 0), (4, 2, 4), True, 0),
                                   sc._turn_props(True, 0))
        back = mirrored.mapped(sc._turn_cell((0, 0, 0), (4, 2, 4), True, 0),
                               sc._turn_props(True, 0))
        self.assertEqual(back, scenario)
        self.assertNotEqual(mirrored, scenario)


class RecordTests(unittest.TestCase):
    """A record's optional ``plan`` and ``containment``."""

    @staticmethod
    def check(case):
        def need(condition, message):
            if not condition:
                raise NBTError(message)
        sc._check_plan_fields(case, need)

    def test_a_committed_record_holds_neither_and_reads_as_none(self):
        """Every record vendored before harness H1 holds neither and reads
        both as none; H1's own self-tests in ``bench.json``, which its
        cascade wrote, are read as written, and some of them hold both."""
        if __package__:
            from tests.test_bench_cases import TABLE
        else:
            from test_bench_cases import TABLE
        h1 = {f"bench.{rule}{suffix}" for rule, twin, _ in TABLE
              for suffix in (("", "_twin") if twin else ("",))}
        self.assertEqual(len(h1), 71)
        for name in ("bench.json", "amenities.json", "canes.json"):
            with self.subTest(fixture=name):
                data = shipped(name)
                records = sc.fixture_cases(data, source=name)
                self.assertEqual(len(records), len(data["cases"]))
                before = [(case, record) for case, record in zip(data["cases"], records)
                          if case["rule"] not in h1]
                self.assertTrue(before)
                self.assertFalse(any("plan" in case or "containment" in case
                                     for case, _ in before))
                for _, record in before:
                    self.assertIsNone(record.plan)
                    self.assertIsNone(record.containment)
                added = [(case, record) for case, record in zip(data["cases"], records)
                         if case["rule"] in h1]
                self.assertEqual(len(added), 71 if name == "bench.json" else 0)
                for case, record in added:
                    self.assertEqual((record.rule, record.plan, record.containment),
                                     (case["rule"], case.get("plan"), case.get("containment")))
                if added:
                    self.assertTrue(any(record.plan for _, record in added))
                    self.assertTrue(any(record.containment for _, record in added))

    def test_a_plan_and_containment_are_read_as_written(self):
        scenario = Scenario("s", [Stand((0, 1, 0)), Wake()],
                            Plan(reach=4, trips=("escaped",)))
        self.check({"plan": scenario.plan_record(),
                    "containment": {"trips": ["escaped"], "swept": {"alive": 0}}})
        self.check({})
        for case, words in (
                ({"plan": {}}, "plan is a non-empty object"),
                ({"plan": {"reach": 0}}, "a record writes a plan's fields that are not"),
                ({"plan": {"spawning": True}}, "which is no plan"),
                ({"plan": {"entities": False}}, "plan's entities is written true"),
                ({"plan": {"players": 2}}, "plan's players is 1"),
                ({"plan": {"players": 1.0, "entities": True}}, "plan's players is 1"),
                ({"plan": {"players": True, "entities": True}}, "plan's players is 1"),
                ({"plan": {"players": 1}}, "plan holds players, which makes"),
                ({"plan": {"explosive": True}}, "plan holds explosive, which makes"),
                ({"plan": {"leaves": ["minecraft:zombie"]}},
                 "plan holds leaves, which makes"),
                ({"plan": {"trips": ["escaped"]}}, "plan holds trips, which makes"),
                ({"plan": {"leaves": ["zombie"], "entities": True}},
                 "a record writes a plan's fields that are not"),
                ({"plan": {"leaves": ["minecraft:zombie", "minecraft:pig"],
                           "entities": True}},
                 "a record writes a plan's fields that are not"),
                ({"plan": {"environment": "turning"}}, "writes no clock: true"),
                ({"containment": {"trips": []}}, "containment is an object of trips"),
                ({"containment": {"trips": ["escape"], "swept": {}}},
                 "a containment finding"),
                ({"containment": {"trips": [], "swept": []}}, "swept is an object")):
            with self.subTest(case=case):
                refused(self, lambda: self.check(case), words)

    def test_every_plan_a_scenario_records_is_read_back(self):
        for scenario in (
                Scenario("s", [Stand((0, 1, 0)), Wake()], Plan(reach=4, trips=("escaped",))),
                Scenario("s", [Wake(), Spawn("z", (0, 1, 0), ZOMBIE)],
                         Plan(leaves=("minecraft:zombie",))),
                Scenario("s", [Wake()], Plan(explosive=True)),
                Scenario("s", [SetTime(6000), Wake()], Plan(environment="turning")),
                Scenario("s", [SetTime(6000), Wake(), AwaitClock(18000, 100)])):
            with self.subTest(plan=scenario.plan):
                self.check({"plan": scenario.plan_record()})

    def test_fixture_cases_reads_and_refuses_a_records_plan(self):
        data = shipped("bench.json")
        data["cases"] = data["cases"][:1]
        given = {"reach": 8, "entities": True, "players": 1}
        data["cases"][0]["plan"] = given
        data["cases"][0]["containment"] = {"trips": ["escaped"], "swept": {"alive": 0}}
        record, = sc.fixture_cases(data, source="bench.json")
        self.assertEqual(record.plan, given)
        self.assertEqual(record.containment, {"trips": ["escaped"], "swept": {"alive": 0}})
        for plan, words in (({"explosive": True}, "plan holds explosive"),
                            ({"players": 1.0, "entities": True}, "plan's players is 1"),
                            ({}, "plan is a non-empty object")):
            with self.subTest(plan=plan):
                data["cases"][0]["plan"] = plan
                refused(self, lambda: sc.fixture_cases(data, source="bench.json"), words)

    def test_a_record_carries_the_two_fields(self):
        self.assertIn("plan", sc.CaseRecord._fields)
        self.assertIn("containment", sc.CaseRecord._fields)
        self.assertEqual((sc.CaseRecord._field_defaults["plan"],
                          sc.CaseRecord._field_defaults["containment"]), (None, None))


if __name__ == "__main__":
    unittest.main()
